import hashlib
import json
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select

from jarvis.agent.planner import Planner
from jarvis.ai.ollama import OllamaClient, OllamaError
from jarvis.ai.router import ModelRouter
from jarvis.config import settings
from jarvis.db import create_db_and_tables, get_session
from jarvis.models import Approval, AuditEvent, Task, TaskStatus
from jarvis.schemas import (
    ApprovalDecision,
    ApprovalRead,
    ChatRequest,
    ChatResponse,
    TaskCreate,
    TaskRead,
)

ollama = OllamaClient()
model_router = ModelRouter({ollama.name: ollama}, default_provider=ollama.name)
planner = Planner()

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "jarvis-api"}

@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(body: ChatRequest):
    try:
        reply = await model_router.chat(body.message)
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ChatResponse(reply=reply, model=model_router.get().model)

@app.post("/api/v1/tasks", response_model=TaskRead)
def create_task(body: TaskCreate, session: Session = Depends(get_session)):
    task_id = str(uuid4())
    task = Task(
        id=task_id,
        description=body.description,
        plan=body.plan or planner.draft(body.description).steps,
        status=TaskStatus.planned,
    )
    session.add(task)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="task_created", task_id=task_id,
        details={"description": body.description, "plan": task.plan},
    ))
    session.commit()
    session.refresh(task)
    return task

@app.get("/api/v1/tasks", response_model=list[TaskRead])
def list_tasks(session: Session = Depends(get_session)):
    return session.exec(select(Task).order_by(Task.created_at.desc())).all()

@app.post("/api/v1/tasks/{task_id}/request-approval", response_model=ApprovalRead)
def request_approval(task_id: str, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    action_args = {"plan": task.plan}
    fingerprint = hashlib.sha256(json.dumps(
        {"action_name": "review_task_plan", "action_args": action_args},
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()
    approval = Approval(
        id=str(uuid4()),
        task_id=task_id,
        action_name="review_task_plan",
        action_args=action_args,
        action_fingerprint=fingerprint,
    )
    task.status = TaskStatus.awaiting_approval
    task.updated_at = datetime.now(UTC)
    session.add(approval)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="approval_requested", task_id=task_id,
        approval_id=approval.id, details={"action_fingerprint": fingerprint},
    ))
    session.add(task)
    session.commit()
    session.refresh(approval)
    return approval

@app.post("/api/v1/approvals/{approval_id}/decision", response_model=ApprovalRead)
def decide_approval(
    approval_id: str,
    body: ApprovalDecision,
    session: Session = Depends(get_session),
):
    approval = session.get(Approval, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    if approval.status != "pending":
        raise HTTPException(status_code=409, detail="Approval already decided")

    approval.status = "approved" if body.approved else "rejected"
    approval.decided_at = datetime.now(UTC)
    task = session.get(Task, approval.task_id)
    if task:
        task.status = TaskStatus.approved if body.approved else TaskStatus.rejected
        task.updated_at = datetime.now(UTC)
        session.add(task)

    session.add(approval)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="approval_decided", task_id=approval.task_id,
        approval_id=approval.id, details={"approved": body.approved},
    ))
    session.commit()
    session.refresh(approval)
    return approval
