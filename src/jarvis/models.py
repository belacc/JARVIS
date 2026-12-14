from datetime import UTC, datetime
from enum import Enum
from typing import Any

from sqlmodel import JSON, Column, Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(UTC)

class TaskStatus(str, Enum):
    received = "received"
    understood = "understood"
    planned = "planned"
    validated = "validated"
    awaiting_approval = "awaiting_approval"
    approved = "approved"
    executing = "executing"
    verifying = "verifying"
    rejected = "rejected"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"

class Task(SQLModel, table=True):
    id: str = Field(primary_key=True)
    description: str
    plan: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    status: TaskStatus = Field(default=TaskStatus.planned)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class Approval(SQLModel, table=True):
    id: str = Field(primary_key=True)
    task_id: str = Field(index=True)
    action_name: str
    action_args: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    action_fingerprint: str
    status: str = "pending"
    created_at: datetime = Field(default_factory=utc_now)
    decided_at: datetime | None = None

class AuditEvent(SQLModel, table=True):
    id: str = Field(primary_key=True)
    event_type: str = Field(index=True)
    task_id: str | None = Field(default=None, index=True)
    approval_id: str | None = Field(default=None, index=True)
    details: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utc_now, index=True)

class Memory(SQLModel, table=True):
    id: str = Field(primary_key=True)
    category: str = Field(index=True)
    content: str
    created_at: datetime = Field(default_factory=utc_now, index=True)

class Project(SQLModel, table=True):
    id: str = Field(primary_key=True)
    name: str
    root_path: str = Field(index=True, unique=True)
    selected: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=utc_now, index=True)
