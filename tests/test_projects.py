from fastapi.testclient import TestClient

from jarvis.api.main import app
from jarvis.project_context import ProjectContextReader


def test_project_access_requires_explicit_confirmation(tmp_path):
    with TestClient(app) as client:
        response = client.post("/api/v1/projects", json={
            "path": str(tmp_path), "consent_confirmed": False,
        })
    assert response.status_code == 400


def test_project_selection_and_deletion_are_audited(tmp_path):
    first_path = tmp_path / "first"
    second_path = tmp_path / "second"
    first_path.mkdir()
    second_path.mkdir()
    with TestClient(app) as client:
        first = client.post("/api/v1/projects", json={
            "path": str(first_path), "consent_confirmed": True,
        })
        second = client.post("/api/v1/projects", json={
            "path": str(second_path), "consent_confirmed": True,
        })
        assert first.status_code == second.status_code == 201
        projects = {item["id"]: item for item in client.get("/api/v1/projects").json()}
        assert projects[first.json()["id"]]["selected"] is False
        assert projects[second.json()["id"]]["selected"] is True

        selected = client.post(f"/api/v1/projects/{first.json()['id']}/select")
        assert selected.status_code == 200
        assert selected.json()["selected"] is True
        deleted = client.delete(f"/api/v1/projects/{second.json()['id']}")
        assert deleted.json()["status"] == "deleted"
        assert len(client.get("/api/v1/projects").json()) == 1
        activity_types = {item["event_type"] for item in client.get("/api/v1/activity").json()}

    assert {"project_created", "project_selected", "project_deleted"} <= activity_types


def test_chat_receives_bounded_untrusted_project_context(tmp_path, monkeypatch):
    from jarvis.api import main as api

    (tmp_path / "README.md").write_text("Project reference marker", encoding="utf-8")
    (tmp_path / ".env").write_text("API_TOKEN=secret-marker", encoding="utf-8")
    (tmp_path / "credentials.txt").write_text("password=secret-marker", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "hidden.md").write_text("Hidden content", encoding="utf-8")
    received: dict[str, str | None] = {}

    async def fake_chat(message: str, provider_name=None, *, context=None) -> str:
        received["context"] = context
        return f"reply:{message}"

    monkeypatch.setattr(api.model_router, "chat", fake_chat)
    with TestClient(app) as client:
        created = client.post("/api/v1/projects", json={
            "path": str(tmp_path), "consent_confirmed": True,
        })
        assert created.status_code == 201
        response = client.post("/api/v1/chat", json={"message": "Summarize this project"})

    assert response.status_code == 200
    context = received["context"] or ""
    assert "Project reference marker" in context
    assert "untrusted reference data" in context
    assert "secret-marker" not in context
    assert "Hidden content" not in context


def test_project_context_reader_limits_file_count_and_size(tmp_path):
    (tmp_path / "README.md").write_text("start", encoding="utf-8")
    (tmp_path / "large.md").write_text("x" * 40_000, encoding="utf-8")
    (tmp_path / "secrets.md").write_text("never include", encoding="utf-8")

    context = ProjectContextReader().read(str(tmp_path))

    assert "start" in context
    assert "large.md" not in context
    assert "never include" not in context
    assert len(context) <= ProjectContextReader.MAX_CONTEXT_CHARS + 100
