# JARVIS

Local-first personal AI agent with a hybrid gateway architecture.

## Current milestone
MVP foundation:
- FastAPI backend
- Ollama local-model adapter
- Task records and approval workflow
- Explicit allow-list tool registry (no arbitrary shell execution)
- SQLite development database

## Requirements
- Python 3.11+
- Ollama installed and running locally
- A chat model pulled in Ollama

## Run on Windows
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
ollama pull qwen2.5:7b
uvicorn jarvis.api.main:app --reload
```

## Windows installer

Download `JARVIS-Setup.exe` from the latest GitHub Release, run it, then launch
JARVIS from the Start menu. The app and local API are bundled; Ollama and a
downloaded model are still required for AI replies.

The app can create structured task plans with the local model, review and
record plan approvals, and save user-confirmed preferences or project notes.
Saved memory is included as reference context in chat and can be inspected or
deleted from the Memory screen. Approving a plan does not execute tools yet.
Tasks can be deleted from the dashboard after confirmation.
The Projects screen can register one user-selected folder as the active chat
context. JARVIS reads a bounded set of text and source files without changing
them; selected file content is treated as untrusted reference data.
The Command Center checks whether Ollama and the selected model are available,
and shows recent audit activity for tasks, approvals, and memory changes.

Open http://127.0.0.1:8000/docs

Set `OLLAMA_MODEL` in `.env` to a model available on your machine.
Model choice depends on available RAM/VRAM; do not assume 7B is optimal.

## Safety boundary
This MVP does not execute arbitrary commands, modify files, send messages, or control the desktop.
It can create plans and approval requests. Real tools must be added individually,
with schemas, allow-lists, validation, audit logs, and approval checks.

## Planned milestones
1. Core API, local model, tasks, approvals
2. Memory and project workspaces
3. Restricted file tools and test runner
4. Windows desktop UI and local agent
5. Secure cloud relay
6. WhatsApp messaging integration
7. Voice interface and supported WhatsApp calling integration
8. SDK and plugin ecosystem
