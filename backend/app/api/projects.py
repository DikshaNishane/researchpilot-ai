from typing import List

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.config import settings
from app.core.database import get_db
from app.models.analysis import AgentWorkflowRun, ResearchGapSuggestion, ResearchSession
from app.models.paper import Paper, ProjectPaper
from app.models.project import ResearchProject, SearchHistory
from app.models.user import ActivityLog, User
from app.schemas.paper import SearchHistoryItem
from app.schemas.project import (
    ActivityItem,
    DashboardResponse,
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.utils.activity import log_activity

router = APIRouter(tags=["Projects & Dashboard"])


def _serialize_project(db: Session, project: ResearchProject) -> ProjectResponse:
    paper_count = db.query(ProjectPaper).filter(ProjectPaper.project_id == project.id).count()
    gap_count = db.query(ResearchGapSuggestion).filter(ResearchGapSuggestion.project_id == project.id).count()
    run_count = db.query(AgentWorkflowRun).filter(AgentWorkflowRun.project_id == project.id).count()
    return ProjectResponse(
        id=project.id,
        title=project.title,
        description=project.description,
        domain=project.domain,
        status=project.status,
        year_from=project.year_from,
        year_to=project.year_to,
        keywords=project.keywords or [],
        inclusion_criteria=project.inclusion_criteria,
        human_approved=project.human_approved,
        paper_count=paper_count,
        gap_count=gap_count,
        run_count=run_count,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    projects = (
        db.query(ResearchProject)
        .filter(ResearchProject.owner_id == user.id)
        .order_by(ResearchProject.updated_at.desc())
        .all()
    )
    project_ids = [p.id for p in projects]
    total_papers = db.query(Paper).filter(Paper.owner_id == user.id).count()
    total_sessions = db.query(ResearchSession).filter(ResearchSession.owner_id == user.id).count()
    total_gaps = (
        db.query(ResearchGapSuggestion).filter(ResearchGapSuggestion.project_id.in_(project_ids)).count()
        if project_ids
        else 0
    )
    active_runs = (
        db.query(AgentWorkflowRun)
        .filter(AgentWorkflowRun.owner_id == user.id, AgentWorkflowRun.status.in_(["queued", "running"]))
        .count()
    )
    activities = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == user.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(12)
        .all()
    )
    runs = (
        db.query(AgentWorkflowRun)
        .filter(AgentWorkflowRun.owner_id == user.id)
        .order_by(AgentWorkflowRun.created_at.desc())
        .limit(8)
        .all()
    )

    return DashboardResponse(
        total_projects=len(projects),
        total_papers=total_papers,
        total_sessions=total_sessions,
        total_gaps=total_gaps,
        active_runs=active_runs,
        llm_configured=settings.is_llm_configured(),
        active_llm_provider=settings.get_active_llm_provider(),
        recent_projects=[_serialize_project(db, p) for p in projects[:6]],
        recent_activity=[ActivityItem.model_validate(a) for a in activities],
        recent_runs=[
            {
                "id": r.id,
                "project_id": r.project_id,
                "status": r.status,
                "current_stage": r.current_stage,
                "error_message": r.error_message,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ],
    )


@router.get("/projects", response_model=List[ProjectResponse])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    projects = (
        db.query(ResearchProject)
        .filter(ResearchProject.owner_id == user.id)
        .order_by(ResearchProject.updated_at.desc())
        .all()
    )
    return [_serialize_project(db, p) for p in projects]


@router.post("/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = ResearchProject(
        owner_id=user.id,
        title=payload.title.strip(),
        description=payload.description,
        domain=payload.domain,
        year_from=payload.year_from,
        year_to=payload.year_to,
        keywords=payload.keywords or [],
        inclusion_criteria=payload.inclusion_criteria,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    log_activity(
        db,
        user_id=user.id,
        project_id=project.id,
        action="project_created",
        entity_type="project",
        entity_id=project.id,
        message=f"Created research project '{project.title}'.",
    )
    return _serialize_project(db, project)


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, project_id, user)
    return _serialize_project(db, project)


@router.patch("/projects/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, project_id, user)
    for field in (
        "title",
        "description",
        "domain",
        "status",
        "year_from",
        "year_to",
        "keywords",
        "inclusion_criteria",
        "human_approved",
    ):
        value = getattr(payload, field)
        if value is not None:
            setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return _serialize_project(db, project)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, project_id, user)
    db.delete(project)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/projects/{project_id}/search-history", response_model=List[SearchHistoryItem])
def get_search_history(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    rows = (
        db.query(SearchHistory)
        .filter(SearchHistory.project_id == project_id, SearchHistory.user_id == user.id)
        .order_by(SearchHistory.created_at.desc())
        .limit(30)
        .all()
    )
    return [SearchHistoryItem.model_validate(r) for r in rows]
