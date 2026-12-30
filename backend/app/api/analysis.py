from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.agents.research_agents import (
    run_comparison_agent,
    run_gap_discovery_agent,
    run_literature_review_agent,
)
from app.api.deps import get_current_user, get_owned_project
from app.core.database import get_db
from app.integrations.llm.providers import generate_with_failover
from app.utils.audit import record_api_usage
from app.models.analysis import (
    Citation,
    GeneratedReport,
    LiteratureReview,
    PaperComparison,
    ResearchGapSuggestion,
    ReviewVersion,
)
from app.models.paper import Paper
from app.models.user import User, UserFeedback
from app.schemas.analysis import (
    AnalyticsResponse,
    CitationResponse,
    CitationVerifyRequest,
    ComparisonCreateRequest,
    ComparisonResponse,
    ExportRequest,
    FeedbackCreateRequest,
    GapAnalyzeRequest,
    GapResponse,
    GapUpdateRequest,
    RegenerateParagraphRequest,
    ReportResponse,
    ReviewGenerateRequest,
    ReviewResponse,
    ReviewUpdateRequest,
)
from app.services.analytics_service import compute_analytics
from app.services.citation_service import verify_paper_citation
from app.services.export_service import generate_export_file
from app.utils.activity import log_activity

router = APIRouter(tags=["Synthesis, Analytics & Exports"])


# --- Comparisons ---
@router.post("/comparisons", response_model=ComparisonResponse)
async def create_comparison(
    payload: ComparisonCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, payload.project_id, user)
    comp, _ = await run_comparison_agent(
        db,
        payload.project_id,
        paper_ids=payload.paper_ids,
        title=payload.title,
        use_llm=payload.use_llm,
    )
    log_activity(
        db,
        user_id=user.id,
        project_id=payload.project_id,
        action="comparison_created",
        entity_type="comparison",
        entity_id=comp.id,
        message=f"Generated comparison matrix across {len(comp.paper_ids)} papers.",
    )
    return ComparisonResponse.model_validate(comp)


@router.get("/projects/{project_id}/comparisons", response_model=List[ComparisonResponse])
def list_comparisons(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    rows = (
        db.query(PaperComparison)
        .filter(PaperComparison.project_id == project_id)
        .order_by(PaperComparison.created_at.desc())
        .all()
    )
    return [ComparisonResponse.model_validate(r) for r in rows]


# --- Research Gaps ---
@router.post("/gaps/analyze", response_model=List[GapResponse])
async def analyze_gaps(
    payload: GapAnalyzeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, payload.project_id, user)
    gaps, _ = await run_gap_discovery_agent(db, user.id, project, focus_area=payload.focus_area)
    log_activity(
        db,
        user_id=user.id,
        project_id=project.id,
        action="gaps_analyzed",
        entity_type="gap",
        message=f"Suggested {len(gaps)} evidence-backed research gap(s) for review.",
    )
    return [GapResponse.model_validate(g) for g in gaps]


@router.get("/projects/{project_id}/gaps", response_model=List[GapResponse])
def list_gaps(
    project_id: str,
    category: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    q = db.query(ResearchGapSuggestion).filter(ResearchGapSuggestion.project_id == project_id)
    if category:
        q = q.filter(ResearchGapSuggestion.category == category)
    rows = q.order_by(ResearchGapSuggestion.created_at.desc()).all()
    return [GapResponse.model_validate(r) for r in rows]


@router.patch("/gaps/{gap_id}", response_model=GapResponse)
def update_gap(
    gap_id: str,
    payload: GapUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    gap = db.query(ResearchGapSuggestion).filter(ResearchGapSuggestion.id == gap_id).first()
    if not gap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research gap not found.")
    get_owned_project(db, gap.project_id, user)
    for field in ("title", "category", "explanation", "proposed_direction", "review_status", "user_notes"):
        val = getattr(payload, field)
        if val is not None:
            setattr(gap, field, val)
    db.commit()
    db.refresh(gap)
    return GapResponse.model_validate(gap)


# --- Citations ---
@router.post("/citations/verify", response_model=CitationResponse)
def verify_citation(
    payload: CitationVerifyRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, payload.project_id, user)
    paper = db.query(Paper).filter(Paper.id == payload.paper_id, Paper.owner_id == user.id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")
    citation = verify_paper_citation(
        db,
        project_id=payload.project_id,
        paper=paper,
        claim_text=payload.claim_text,
        check_accessibility=payload.check_accessibility,
    )
    return CitationResponse.model_validate(citation)


@router.get("/projects/{project_id}/citations", response_model=List[CitationResponse])
def list_citations(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    rows = (
        db.query(Citation)
        .filter(Citation.project_id == project_id)
        .order_by(Citation.created_at.desc())
        .all()
    )
    return [CitationResponse.model_validate(r) for r in rows]


# --- Literature Reviews ---
@router.post("/reviews/generate", response_model=ReviewResponse)
async def generate_review(
    payload: ReviewGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, payload.project_id, user)
    review, _ = await run_literature_review_agent(
        db, project, title=payload.title, citation_style=payload.citation_style
    )
    log_activity(
        db,
        user_id=user.id,
        project_id=project.id,
        action="review_generated",
        entity_type="review",
        entity_id=review.id,
        message=f"Generated literature review draft '{review.title}'.",
    )
    return ReviewResponse.model_validate(review)


@router.get("/projects/{project_id}/reviews", response_model=List[ReviewResponse])
def list_reviews(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    rows = (
        db.query(LiteratureReview)
        .filter(LiteratureReview.project_id == project_id)
        .order_by(LiteratureReview.updated_at.desc())
        .all()
    )
    return [ReviewResponse.model_validate(r) for r in rows]


@router.patch("/reviews/{review_id}", response_model=ReviewResponse)
def update_review(
    review_id: str,
    payload: ReviewUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    review = db.query(LiteratureReview).filter(LiteratureReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Literature review not found.")
    get_owned_project(db, review.project_id, user)

    if payload.title is not None:
        review.title = payload.title
    if payload.citation_style is not None:
        review.citation_style = payload.citation_style
    if payload.research_questions is not None:
        review.research_questions = payload.research_questions
    if payload.research_objectives is not None:
        review.research_objectives = payload.research_objectives
    if payload.human_approved is not None:
        review.human_approved = payload.human_approved
    if payload.sections is not None:
        new_sections = [s.model_dump() for s in payload.sections]
        review.sections = new_sections
        review.version_number += 1
        db.add(
            ReviewVersion(
                review_id=review.id,
                version_number=review.version_number,
                note=payload.version_note or f"Manual edit v{review.version_number}",
                sections_snapshot=new_sections,
            )
        )
    db.commit()
    db.refresh(review)
    return ReviewResponse.model_validate(review)


@router.post("/reviews/{review_id}/regenerate-paragraph")
async def regenerate_paragraph(
    review_id: str,
    payload: RegenerateParagraphRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    review = db.query(LiteratureReview).filter(LiteratureReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Literature review not found.")
    get_owned_project(db, review.project_id, user)

    import time
    t0 = time.monotonic()
    prompt = (
        f"Revise ONLY the paragraph below according to the instruction. "
        f"Preserve academic tone and do not fabricate citations or numbers.\n"
        f"Instruction: {payload.instruction}\n\nParagraph:\n{payload.selected_text}"
    )
    resp, _attempts, used_fb = await generate_with_failover(prompt, task="review", temperature=0.3, max_tokens=800)
    record_api_usage(
        db,
        provider=resp.provider,
        model_name=resp.model,
        operation="regenerate_paragraph",
        prompt_tokens=resp.prompt_tokens,
        completion_tokens=resp.completion_tokens,
        total_tokens=resp.total_tokens,
        latency_ms=int((time.monotonic() - t0) * 1000),
        status="fallback" if used_fb else "success",
        user_id=user.id,
        project_id=review.project_id,
    )
    return {"revised_text": resp.content.strip(), "provider": resp.provider, "model": resp.model}


# --- Analytics ---
@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(
    project_id: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if project_id:
        get_owned_project(db, project_id, user)
    data = compute_analytics(db, owner_id=user.id, project_id=project_id)
    return AnalyticsResponse(**data)


# --- Reports & Exports ---
@router.post("/reports/export", response_model=ReportResponse)
def export_report(
    payload: ExportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_owned_project(db, payload.project_id, user)
    report, _ = generate_export_file(
        db,
        project=project,
        owner_id=user.id,
        report_type=payload.report_type,
        export_format=payload.export_format,
        human_approved=payload.human_approved,
    )
    log_activity(
        db,
        user_id=user.id,
        project_id=project.id,
        action="report_exported",
        entity_type="report",
        entity_id=report.id,
        message=f"Exported {report.report_type} as {report.export_format.upper()}.",
    )
    return ReportResponse.model_validate(report)


@router.get("/projects/{project_id}/reports", response_model=List[ReportResponse])
def list_reports(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    rows = (
        db.query(GeneratedReport)
        .filter(GeneratedReport.project_id == project_id, GeneratedReport.owner_id == user.id)
        .order_by(GeneratedReport.created_at.desc())
        .all()
    )
    return [ReportResponse.model_validate(r) for r in rows]


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(GeneratedReport)
        .filter(GeneratedReport.id == report_id, GeneratedReport.owner_id == user.id)
        .first()
    )
    if not report or not report.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file not found.")
    file_path = Path(report.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file no longer exists.")

    media_types = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "bibtex": "application/x-bibtex",
        "ris": "application/x-research-info-systems",
        "csv": "text/csv",
    }
    return FileResponse(
        path=str(file_path),
        media_type=media_types.get(report.export_format, "application/octet-stream"),
        filename=file_path.name,
    )


# --- Feedback ---
@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fb = UserFeedback(
        user_id=user.id,
        project_id=payload.project_id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(fb)
    db.commit()
    return {"id": fb.id, "message": "Feedback recorded."}
