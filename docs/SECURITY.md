# Security baseline

The MVP never executes arbitrary shell commands and has no unrestricted file
access. Tools must be explicitly registered. Approval records contain an
immutable action snapshot and fingerprint; changing the action requires a new
approval. Task creation, approval requests, and decisions are audited.

Still required before real execution: authenticated transport, secret storage,
per-project permissions, prompt-injection handling, resource limits,
cancellation, and independently validated tool handlers.
