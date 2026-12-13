# API

- `GET /health` — service health.
- `POST /api/v1/chat` — send a message to the configured local provider.
- `POST /api/v1/tasks` — persist a planned task.
- If `plan` is omitted, the API asks the local Ollama model for a JSON-schema
  validated plan and returns `503` if the model is unavailable.
- `GET /api/v1/tasks` — list tasks, newest first.
- `GET /api/v1/tasks/{task_id}/approvals` — list approval records for a task.
- `POST /api/v1/tasks/{task_id}/request-approval` — snapshot a plan for approval.
- `POST /api/v1/approvals/{approval_id}/decision` — approve or reject once.

Approval records do not start tool execution; execution is not yet enabled.

OpenAPI documentation is available at `/docs` when running the API.
