# Security baseline

The MVP never executes arbitrary shell commands and has no unrestricted file
access. Tools must be explicitly registered. Approval records contain an
immutable action snapshot and fingerprint; changing the action requires a new
approval. Task creation, approval requests, and decisions are audited.

Project context is limited to a user-selected folder after explicit consent.
The reader skips known dependency/build/cache folders and secret-like filenames,
ignores binary files, limits each file to 32 KB, and stops after 20 files or
12,000 characters. It is read-only. Project text is marked as untrusted reference
content in the model prompt; this prompt guidance is not a hard security boundary.

Still required before real execution: authenticated transport, secret storage,
finer per-project permissions, robust prompt-injection defenses, resource limits,
running-operation cancellation, and independently validated tool handlers.
