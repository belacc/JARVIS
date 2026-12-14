from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from jarvis.models import TaskStatus


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)

class ChatResponse(BaseModel):
    reply: str
    model: str
    local: bool = True

class MemoryCreate(BaseModel):
    category: Literal["preference", "project_context"]
    content: str = Field(min_length=1, max_length=500)
    consent_confirmed: bool

class MemoryRead(BaseModel):
    id: str
    category: str
    content: str
    created_at: datetime

class ProjectCreate(BaseModel):
    path: str = Field(min_length=1, max_length=4096)
    name: str | None = Field(default=None, max_length=120)
    consent_confirmed: bool

class ProjectRead(BaseModel):
    id: str
    name: str
    root_path: str
    selected: bool
    created_at: datetime

class TaskCreate(BaseModel):
    description: str = Field(min_length=1, max_length=4000)
    plan: list[Annotated[str, Field(min_length=1, max_length=500)]] = Field(
        default_factory=list, max_length=12
    )

class TaskRead(BaseModel):
    id: str
    description: str
    plan: list[str]
    status: TaskStatus
    created_at: datetime
    updated_at: datetime

class ApprovalDecision(BaseModel):
    approved: bool

class ApprovalRead(BaseModel):
    id: str
    task_id: str
    action_name: str
    action_args: dict[str, Any]
    status: str
    action_fingerprint: str
    created_at: datetime
    decided_at: datetime | None
