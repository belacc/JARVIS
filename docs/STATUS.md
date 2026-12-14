# Status

## Completed

- M0 repository inspection and architecture baseline.
- M1 validated settings, SQLite initialization, task/approval API, and audit
  events for lifecycle mutations.
- M2 provider interface and model router, with Ollama as the initial provider.
- M3 structured local-model plan generation and validation; task approval
  requests, decisions, and audit trail are available in the desktop UI.
- M4 task cancellation for non-executing tasks, including pending approval
  closure and audit events.
- M5 approved persistent preference/project-context memory with list, delete,
  audit events, and bounded chat context injection.
- M5 selected project folders with explicit consent, bounded read-only source
  context, active-project selection, and audit events.

## Known limitations

- No real tool execution is enabled.
- Authentication, migrations, and production PostgreSQL setup are pending.

## Verification

- Python 3.11.9: `pytest` passed (20 tests); Ruff passed.
- PyInstaller folder build and Inno Setup installer build passed.
- Installed executable health endpoint returned `{"status":"ok","service":"jarvis-api"}`.

## Desktop updater

The Windows desktop app has a dark chat-first interface and starts the local API.
The GitHub Actions workflow builds a folder-based application and packages it
as `JARVIS-Setup.exe` with Inno Setup. Each push to `main` publishes that setup
file as a GitHub Release asset. The app checks releases on startup and every
five minutes. The installer is per-user and does not need administrator access.

## Desktop dashboard

- Dashboard displays API availability and the saved-task count.
- Dashboard checks Ollama and selected-model availability and shows recent audit activity.
- Projects screen registers an explicitly selected folder and limits chat context
  to a bounded set of text/source files.
- Tasks can be created and listed from the desktop app through the local API.
- Task creation generates a structured local-model plan and stores it; it does
  not execute actions.
- Users can review plans, request approval, and record approval or rejection.
- Users can delete a selected task and its approval rows; deletion is audited.
- Task manager can browse all persisted tasks, inspect plans, and remove tasks.
- Approval currently confirms the plan snapshot only; tool execution remains
  disabled.
- Per-project permission rules beyond the selected-folder read-only context are
  pending; memory entries must be added manually.
- Local API startup errors are logged under `%LOCALAPPDATA%\JARVIS\logs`.
- Tools navigation remains disabled until registered tools are implemented.
- Memory navigation now opens the manager; users can explicitly save, inspect,
  and delete memory entries.
- Automated update checks are disabled for development builds so they do not
  repeatedly offer a CI release over a locally installed development package.
