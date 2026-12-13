# Architecture decisions

## ADR-001: one-process MVP

Keep the initial backend modular but single-process to reduce operational
complexity while preserving interfaces for future services.

## ADR-002: approval snapshots

Store canonical action arguments and a SHA-256 fingerprint. Material changes
require a fresh approval instead of reusing an old decision.
