# Status

## Completed

- M0 repository inspection and architecture baseline.
- M1 validated settings, SQLite initialization, task/approval API, and audit
  events for lifecycle mutations.
- M2 provider interface and model router, with Ollama as the initial provider.

## Known limitations

- No real tool execution is enabled.
- Authentication, migrations, and production PostgreSQL setup are pending.

## Verification

- Python syntax compilation: passed with the available Blender Python runtime.
- pytest and ruff: not run because a usable Python 3.11 runtime is not
  installed/available on this machine.

## Desktop updater

The Windows desktop shell and GitHub Actions release workflow are implemented.
Each push to `main` creates a release containing `JARVIS.exe`; the app checks
published releases on startup and every five minutes, and can install a
verified update after user confirmation. The repository must be configured through
`JARVIS_GITHUB_REPOSITORY` before release checks can succeed.
