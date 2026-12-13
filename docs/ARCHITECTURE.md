# JARVIS architecture

JARVIS is a local-first Windows agent with a FastAPI core. The MVP keeps the
API, persistence, planning placeholder, model adapter, and tool registry in one
Python process. SQLite is the development store; SQLModel is the persistence
boundary for a future PostgreSQL deployment.

Tasks persist proposed work. Approval records bind an action name and canonical
arguments to a SHA-256 fingerprint. The current MVP executes no tools; future
execution must revalidate this snapshot and use only registered tools.
