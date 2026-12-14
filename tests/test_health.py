from fastapi.testclient import TestClient
from sqlmodel import Session, select

from jarvis.ai.ollama import OllamaError
from jarvis.api.main import app
from jarvis.models import AuditEvent


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_task_approval_is_bound_and_audited(isolated_database):
    with TestClient(app) as client:
        created = client.post("/api/v1/tasks", json={
            "description": "Review the project", "plan": ["Inspect the project"]
        })
        assert created.status_code == 200
        task = created.json()

        requested = client.post(f"/api/v1/tasks/{task['id']}/request-approval")
        assert requested.status_code == 200
        approval = requested.json()
        assert len(approval["action_fingerprint"]) == 64
        listed = client.get(f"/api/v1/tasks/{task['id']}/approvals")
        assert listed.status_code == 200
        assert listed.json()[0]["id"] == approval["id"]
        duplicate = client.post(f"/api/v1/tasks/{task['id']}/request-approval")
        assert duplicate.status_code == 409

        decided = client.post(
            f"/api/v1/approvals/{approval['id']}/decision", json={"approved": False}
        )
        assert decided.status_code == 200
        assert decided.json()["status"] == "rejected"

    with Session(isolated_database) as session:
        events = session.exec(select(AuditEvent)).all()
        assert {event.event_type for event in events} >= {
            "task_created", "approval_requested", "approval_decided"
        }


def test_task_without_manual_plan_uses_local_model(monkeypatch):
    import jarvis.api.main as api

    async def fake_plan(_description: str) -> str:
        return '{"summary":"Review repository","steps":["Inspect source","Review tests"]}'

    monkeypatch.setattr(api.ollama, "create_plan", fake_plan)
    with TestClient(app) as client:
        response = client.post("/api/v1/tasks", json={"description": "Review the project"})
    assert response.status_code == 200
    assert response.json()["plan"] == ["Inspect source", "Review tests"]


def test_task_without_model_or_manual_plan_returns_service_error(monkeypatch):
    import jarvis.api.main as api

    async def unavailable(_description: str) -> str:
        raise OllamaError("Local model unavailable")

    monkeypatch.setattr(api.ollama, "create_plan", unavailable)
    with TestClient(app) as client:
        response = client.post("/api/v1/tasks", json={"description": "Plan a task"})
    assert response.status_code == 503


def test_memory_requires_confirmation_and_can_be_deleted():
    with TestClient(app) as client:
        refused = client.post("/api/v1/memory", json={
            "category": "preference", "content": "Short answers", "consent_confirmed": False
        })
        assert refused.status_code == 400

        saved = client.post("/api/v1/memory", json={
            "category": "preference", "content": "Short answers", "consent_confirmed": True
        })
        assert saved.status_code == 201
        memory = saved.json()

        listed = client.get("/api/v1/memory")
        assert any(item["id"] == memory["id"] for item in listed.json())
        deleted = client.delete(f"/api/v1/memory/{memory['id']}")
        assert deleted.status_code == 200
        assert deleted.json()["status"] == "deleted"


def test_saved_memory_is_passed_as_reference_context(monkeypatch):
    import jarvis.api.main as api

    received: dict[str, str | None] = {}

    async def fake_chat(message: str, provider_name=None, *, context=None) -> str:
        received["context"] = context
        return f"reply:{message}"

    monkeypatch.setattr(api.model_router, "chat", fake_chat)
    with TestClient(app) as client:
        saved = client.post("/api/v1/memory", json={
            "category": "preference", "content": "Keep it concise", "consent_confirmed": True
        })
        assert saved.status_code == 201
        reply = client.post("/api/v1/chat", json={"message": "Hello"})
        assert reply.status_code == 200
        assert reply.json()["reply"] == "reply:Hello"
        assert client.delete(f"/api/v1/memory/{saved.json()['id']}").status_code == 200
    assert "Keep it concise" in (received["context"] or "")


def test_deleting_task_removes_approvals_and_keeps_audit(isolated_database):
    with TestClient(app) as client:
        created = client.post("/api/v1/tasks", json={
            "description": "Remove test task", "plan": ["Review"]
        })
        task_id = created.json()["id"]
        approval = client.post(f"/api/v1/tasks/{task_id}/request-approval")
        assert approval.status_code == 200
        deleted = client.delete(f"/api/v1/tasks/{task_id}")
        assert deleted.json()["status"] == "deleted"
        assert client.get(f"/api/v1/tasks/{task_id}/approvals").status_code == 404

    with Session(isolated_database) as session:
        event_types = {event.event_type for event in session.exec(select(AuditEvent)).all()}
    assert "task_deleted" in event_types


def test_dashboard_status_and_activity_are_real(monkeypatch):
    import jarvis.api.main as api

    async def fake_health() -> dict[str, object]:
        return {"available": True, "model": "test-model", "model_installed": True}

    monkeypatch.setattr(api.ollama, "health", fake_health)
    with TestClient(app) as client:
        task = client.post("/api/v1/tasks", json={
            "description": "Dashboard task", "plan": ["Check"]
        })
        assert task.status_code == 200
        status = client.get("/api/v1/system/status")
        activity = client.get("/api/v1/activity")
    assert status.json()["ollama"]["model_installed"] is True
    assert activity.json()[0]["event_type"] == "task_created"


def test_cancelling_task_closes_pending_approval_and_is_audited(isolated_database):
    from jarvis.models import Approval, Task

    with TestClient(app) as client:
        created = client.post("/api/v1/tasks", json={
            "description": "Cancel this plan", "plan": ["Review only"],
        })
        task_id = created.json()["id"]
        approval = client.post(f"/api/v1/tasks/{task_id}/request-approval").json()
        cancelled = client.post(f"/api/v1/tasks/{task_id}/cancel")
        duplicate = client.post(f"/api/v1/tasks/{task_id}/cancel")
        approvals = client.get(f"/api/v1/tasks/{task_id}/approvals")

    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert duplicate.status_code == 409
    assert approvals.json()[0]["status"] == "cancelled"
    with Session(isolated_database) as session:
        assert session.get(Task, task_id).status.value == "cancelled"
        assert session.get(Approval, approval["id"]).decided_at is not None
        event_types = {event.event_type for event in session.exec(select(AuditEvent)).all()}
    assert "task_cancelled" in event_types
