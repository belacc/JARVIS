# API

- `GET /health` — service health.
- `POST /api/v1/chat` — send a message to the configured local provider.
- `POST /api/v1/tasks` — persist a planned task.
- `GET /api/v1/tasks` — list tasks, newest first.
- `POST /api/v1/tasks/{task_id}/request-approval` — snapshot a plan for approval.
- `POST /api/v1/approvals/{approval_id}/decision` — approve or reject once.

OpenAPI documentation is available at `/docs` when running the API.
