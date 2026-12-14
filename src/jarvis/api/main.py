import asyncio
import hashlib
import json
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select

from jarvis.agent.planner import Planner
from jarvis.ai.ollama import OllamaClient, OllamaError
from jarvis.ai.router import ModelRouter
from jarvis.config import settings
from jarvis.db import create_db_and_tables, get_session
from jarvis.models import Approval, AuditEvent, Memory, Project, Task, TaskStatus
from jarvis.project_context import ProjectContextReader
from jarvis.schemas import (
    ApprovalDecision,
    ApprovalRead,
    ChatRequest,
    ChatResponse,
    MemoryCreate,
    MemoryRead,
    ProjectCreate,
    ProjectRead,
    TaskCreate,
    TaskRead,
)

ollama = OllamaClient()
model_router = ModelRouter({ollama.name: ollama}, default_provider=ollama.name)
planner = Planner()
project_context_reader = ProjectContextReader()

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "jarvis-api"}

@app.get("/api/v1/system/status")
async def system_status():
    return {"api": "online", "ollama": await ollama.health()}

@app.get("/api/v1/activity")
def recent_activity(session: Session = Depends(get_session)):
    events = session.exec(
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(8)
    ).all()
    return [
        {"id": event.id, "event_type": event.event_type, "created_at": event.created_at}
        for event in events
    ]

@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, session: Session = Depends(get_session)):
    memories = session.exec(select(Memory).order_by(Memory.created_at.desc()).limit(20)).all()
    context_sections = []
    if memories:
        memory_context = "\n".join(
            f"[{item.category}] {item.content}" for item in memories
        )[:8000]
        context_sections.append("Saved memory:\n" + memory_context)
    project = session.exec(select(Project).where(Project.selected.is_(True))).first()
    if project:
        try:
            project_context = await asyncio.to_thread(
                project_context_reader.read, project.root_path
            )
        except (OSError, RuntimeError):
            project_context = ""
        if project_context:
            context_sections.append("Selected project context:\n" + project_context)
    context = "\n\n".join(context_sections)
    try:
        reply = await model_router.chat(body.message, context=context or None)
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ChatResponse(reply=reply, model=model_router.get().model)

@app.get("/api/v1/memory", response_model=list[MemoryRead])
def list_memory(session: Session = Depends(get_session)):
    return session.exec(select(Memory).order_by(Memory.created_at.desc()).limit(100)).all()

@app.post("/api/v1/memory", response_model=MemoryRead, status_code=201)
def create_memory(body: MemoryCreate, session: Session = Depends(get_session)):
    if not body.consent_confirmed:
        raise HTTPException(status_code=400, detail="Explicit confirmation is required")
    memory = Memory(id=str(uuid4()), category=body.category, content=body.content.strip())
    if not memory.content:
        raise HTTPException(status_code=422, detail="Memory content cannot be blank")
    session.add(memory)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="memory_created",
        details={"memory_id": memory.id, "category": memory.category},
    ))
    session.commit()
    session.refresh(memory)
    return memory

@app.delete("/api/v1/memory/{memory_id}")
def delete_memory(memory_id: str, session: Session = Depends(get_session)):
    memory = session.get(Memory, memory_id)
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    session.add(AuditEvent(
        id=str(uuid4()), event_type="memory_deleted",
        details={"memory_id": memory.id, "category": memory.category},
    ))
    session.delete(memory)
    session.commit()
    return {"status": "deleted"}

@app.get("/api/v1/projects", response_model=list[ProjectRead])
def list_projects(session: Session = Depends(get_session)):
    return session.exec(select(Project).order_by(Project.created_at.desc())).all()

@app.post("/api/v1/projects", response_model=ProjectRead, status_code=201)
def create_project(body: ProjectCreate, session: Session = Depends(get_session)):
    if not body.consent_confirmed:
        raise HTTPException(status_code=400, detail="Explicit folder access confirmation is required")
    try:
        root = Path(body.path).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail="Project folder does not exist") from exc
    if not root.is_dir():
        raise HTTPException(status_code=422, detail="Project path must be a folder")
    existing = session.exec(select(Project).where(Project.root_path == str(root))).first()
    if existing:
        raise HTTPException(status_code=409, detail="Project folder is already registered")

    projects = session.exec(select(Project)).all()
    for project in projects:
        project.selected = False
        session.add(project)
    project = Project(
        id=str(uuid4()), name=(body.name or "").strip() or root.name or str(root),
        root_path=str(root), selected=True,
    )
    session.add(project)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="project_created",
        details={"project_id": project.id, "name": project.name},
    ))
    session.commit()
    session.refresh(project)
    return project

@app.post("/api/v1/projects/{project_id}/select", response_model=ProjectRead)
def select_project(project_id: str, session: Session = Depends(get_session)):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    projects = session.exec(select(Project)).all()
    for item in projects:
        item.selected = item.id == project_id
        session.add(item)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="project_selected",
        details={"project_id": project_id, "name": project.name},
    ))
    session.commit()
    session.refresh(project)
    return project

@app.delete("/api/v1/projects/{project_id}")
def delete_project(project_id: str, session: Session = Depends(get_session)):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    session.add(AuditEvent(
        id=str(uuid4()), event_type="project_deleted",
        details={"project_id": project.id, "name": project.name},
    ))
    session.delete(project)
    session.commit()
    return {"status": "deleted"}

@app.post("/api/v1/tasks", response_model=TaskRead)
async def create_task(body: TaskCreate, session: Session = Depends(get_session)):
    if body.plan:
        plan = body.plan
    else:
        try:
            raw_plan = await ollama.create_plan(body.description)
            plan = planner.parse_plan(raw_plan).steps
        except OllamaError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=502, detail="Model returned an invalid plan") from exc
    task_id = str(uuid4())
    task = Task(
        id=task_id,
        description=body.description,
        plan=plan,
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

@app.get("/api/v1/tasks/{task_id}/approvals", response_model=list[ApprovalRead])
def list_task_approvals(task_id: str, session: Session = Depends(get_session)):
    if not session.get(Task, task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return session.exec(
        select(Approval).where(Approval.task_id == task_id).order_by(Approval.created_at.desc())
    ).all()

@app.delete("/api/v1/tasks/{task_id}")
def delete_task(task_id: str, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    approvals = session.exec(select(Approval).where(Approval.task_id == task_id)).all()
    for approval in approvals:
        session.delete(approval)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="task_deleted", task_id=task_id,
        details={"approval_count": len(approvals)},
    ))
    session.delete(task)
    session.commit()
    return {"status": "deleted"}

@app.post("/api/v1/tasks/{task_id}/cancel", response_model=TaskRead)
def cancel_task(task_id: str, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status in {
        TaskStatus.completed, TaskStatus.failed, TaskStatus.rejected, TaskStatus.cancelled,
    }:
        raise HTTPException(status_code=409, detail="Task is already in a final state")
    if task.status in {TaskStatus.executing, TaskStatus.verifying}:
        raise HTTPException(
            status_code=409,
            detail="Cancellation of an executing task requires an execution worker",
        )

    pending = session.exec(
        select(Approval).where(Approval.task_id == task_id, Approval.status == "pending")
    ).all()
    now = datetime.now(UTC)
    for approval in pending:
        approval.status = "cancelled"
        approval.decided_at = now
        session.add(approval)
    task.status = TaskStatus.cancelled
    task.updated_at = now
    session.add(task)
    session.add(AuditEvent(
        id=str(uuid4()), event_type="task_cancelled", task_id=task_id,
        details={"cancelled_approvals": len(pending)},
    ))
    session.commit()
    session.refresh(task)
    return task

@app.post("/api/v1/tasks/{task_id}/request-approval", response_model=ApprovalRead)
def request_approval(task_id: str, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status == TaskStatus.awaiting_approval:
        raise HTTPException(status_code=409, detail="Task already has a pending approval")
    if task.status in {TaskStatus.approved, TaskStatus.rejected, TaskStatus.completed}:
        raise HTTPException(status_code=409, detail="Task is already decided")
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
