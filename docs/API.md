# API

- `GET /health` — service health.
- `POST /api/v1/chat` — send a message to the configured local provider.
- `POST /api/v1/tasks` — persist a planned task.
- If `plan` is omitted, the API asks the local Ollama model for a JSON-schema
  validated plan and returns `503` if the model is unavailable.
- `GET /api/v1/tasks` — list tasks, newest first.
- `DELETE /api/v1/tasks/{task_id}` — delete a task and its approval records.
- `POST /api/v1/tasks/{task_id}/cancel` — cancel a task before execution and
  close its pending approval requests.
- `GET /api/v1/system/status` — report local API and Ollama/model availability.
- `GET /api/v1/activity` — return recent audit event types and timestamps.
- `GET /api/v1/tasks/{task_id}/approvals` — list approval records for a task.
- `POST /api/v1/tasks/{task_id}/request-approval` — snapshot a plan for approval.
- `POST /api/v1/approvals/{approval_id}/decision` — approve or reject once.
- `GET /api/v1/memory` — list up to 100 saved memory entries.
- `POST /api/v1/memory` — save a user-confirmed preference or project context.
- `DELETE /api/v1/memory/{memory_id}` — delete a saved memory entry.
- `GET /api/v1/projects` — list registered project folders.
- `POST /api/v1/projects` — register a folder after explicit consent.
- `POST /api/v1/projects/{project_id}/select` — select the folder whose bounded
  text/source context is included in chat.
- `DELETE /api/v1/projects/{project_id}` — remove a folder registration.

Approval records do not start tool execution; execution is not yet enabled.

OpenAPI documentation is available at `/docs` when running the API.
