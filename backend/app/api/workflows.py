from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.database import SessionLocal, get_db
from app.models.analysis import AgentWorkflowRun, ResearchSession
from app.models.project import ResearchProject
from app.models.user import User
from app.schemas.analysis import WorkflowRunResponse, WorkflowStartRequest
from app.utils.activity import log_activity
from app.workflows.langgraph_workflow import execute_research_workflow

router = APIRouter(tags=["Agent Workflows"])


async def _run_workflow_bg(run_id: str, project_id: str, session_id: str, user_id: str, payload: dict):
    db = SessionLocal()
    try:
        run = db.query(AgentWorkflowRun).filter(AgentWorkflowRun.id == run_id).first()
        project = db.query(ResearchProject).filter(ResearchProject.id == project_id).first()
        session = db.query(ResearchSession).filter(ResearchSession.id == session_id).first()
        if not run or not project:
            return
        run = await execute_research_workflow(db, run, project, payload)
        if session:
            session.status = run.status
            db.commit()
        log_activity(
            db,
            user_id=user_id,
            project_id=project_id,
            action="workflow_executed",
            entity_type="workflow_run",
            entity_id=run.id,
            message=f"Multi-agent workflow finished with status '{run.status}' for topic '{payload.get('topic', '')}'.",
        )
    finally:
        db.close()


@router.post("/projects/{project_id}/workflows/run-async", response_model=WorkflowRunResponse, status_code=status.HTTP_202_ACCEPTED)
def start_workflow_async(
    project_id: str,
    payload: WorkflowStartRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, project_id, user)
    session = ResearchSession(project_id=project.id, owner_id=user.id, topic=payload.topic, status="queued")
    db.add(session)
    db.flush()
    run = AgentWorkflowRun(
        project_id=project.id,
        session_id=session.id,
        owner_id=user.id,
        status="queued",
        input_payload=payload.model_dump(),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    background_tasks.add_task(_run_workflow_bg, run.id, project.id, session.id, user.id, payload.model_dump())
    return WorkflowRunResponse.model_validate(run)


@router.post("/projects/{project_id}/workflows/run", response_model=WorkflowRunResponse)
async def start_workflow(
    project_id: str,
    payload: WorkflowStartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, project_id, user)
    session = ResearchSession(
        project_id=project.id,
        owner_id=user.id,
        topic=payload.topic,
        status="running",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    run = AgentWorkflowRun(
        project_id=project.id,
        session_id=session.id,
        owner_id=user.id,
        status="queued",
        input_payload=payload.model_dump(),
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    run = await execute_research_workflow(db, run, project, payload.model_dump())
    session.status = run.status
    db.commit()

    log_activity(
        db,
        user_id=user.id,
        project_id=project.id,
        action="workflow_executed",
        entity_type="workflow_run",
        entity_id=run.id,
        message=f"Multi-agent workflow finished with status '{run.status}' for topic '{payload.topic}'.",
    )
    return WorkflowRunResponse.model_validate(run)


@router.get("/projects/{project_id}/workflows", response_model=List[WorkflowRunResponse])
def list_workflows(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    runs = (
        db.query(AgentWorkflowRun)
        .filter(AgentWorkflowRun.project_id == project_id, AgentWorkflowRun.owner_id == user.id)
        .order_by(AgentWorkflowRun.created_at.desc())
        .all()
    )
    return [WorkflowRunResponse.model_validate(r) for r in runs]


@router.get("/workflows/{run_id}", response_model=WorkflowRunResponse)
def get_workflow(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    run = (
        db.query(AgentWorkflowRun)
        .filter(AgentWorkflowRun.id == run_id, AgentWorkflowRun.owner_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found.")
    return WorkflowRunResponse.model_validate(run)


@router.post("/workflows/{run_id}/approve", response_model=WorkflowRunResponse)
def approve_workflow(
    run_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    run = (
        db.query(AgentWorkflowRun)
        .filter(AgentWorkflowRun.id == run_id, AgentWorkflowRun.owner_id == user.id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found.")
    run.human_approved = True
    run.approved_at = datetime.now(timezone.utc)
    if run.status == "awaiting_approval":
        run.status = "completed"
    for step in run.steps:
        if step.agent_name == "Report Generation Agent" and step.status == "pending":
            step.status = "completed"
            step.summary = "Human approval granted. Conclusions ready for export."
    db.commit()
    db.refresh(run)
    log_activity(
        db,
        user_id=user.id,
        project_id=run.project_id,
        action="workflow_approved",
        entity_type="workflow_run",
        entity_id=run.id,
        message="Approved multi-agent research run conclusions for final export.",
    )
    return WorkflowRunResponse.model_validate(run)
