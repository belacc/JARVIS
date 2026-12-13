# Status

## Completed

- M0 repository inspection and architecture baseline.
- M1 validated settings, SQLite initialization, task/approval API, and audit
  events for lifecycle mutations.
- M2 provider interface and model router, with Ollama as the initial provider.
- M3 structured local-model plan generation and validation; task approval
  requests, decisions, and audit trail are available in the desktop UI.

## Known limitations

- No real tool execution is enabled.
- Authentication, migrations, and production PostgreSQL setup are pending.

## Verification

- Python syntax compilation: passed with the available Blender Python runtime.
- Python 3.11.9: `pytest` passed (11 tests); Ruff passed.

## Desktop updater

The Windows desktop app has a dark chat-first interface and starts the local API.
The GitHub Actions workflow builds a folder-based application and packages it
as `JARVIS-Setup.exe` with Inno Setup. Each push to `main` publishes that setup
file as a GitHub Release asset. The app checks releases on startup and every
five minutes. The installer is per-user and does not need administrator access.

## Desktop dashboard

- Dashboard displays API availability and the saved-task count.
- Tasks can be created and listed from the desktop app through the local API.
- Task creation generates a structured local-model plan and stores it; it does
  not execute actions.
- Users can review plans, request approval, and record approval or rejection.
- Approval currently confirms the plan snapshot only; tool execution remains
  disabled.
- Project, memory, and tools navigation remains disabled until implemented.
