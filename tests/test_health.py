from fastapi.testclient import TestClient
from sqlmodel import Session, select

from jarvis.ai.ollama import OllamaError
from jarvis.api.main import app
from jarvis.db import engine
from jarvis.models import AuditEvent


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_task_approval_is_bound_and_audited():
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

    with Session(engine) as session:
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
