from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.database import get_db
from app.models.analysis import ResearchSummary
from app.models.paper import DocumentChunk, ExtractedSection, Paper, ProjectPaper, UploadedDocument
from app.models.user import User
from app.rag.retriever import hybrid_retrieve
from app.schemas.paper import (
    AddPaperToProjectRequest,
    DocumentBrief,
    EvidenceChunkResult,
    ExtractedSectionSchema,
    PaperDetailResponse,
    PaperResponse,
    PaperSearchRequest,
    PaperSearchResponse,
    PaperSummaryBrief,
    ProjectPaperUpdate,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from app.services.citation_service import format_all_citations
from app.services.pdf_service import process_pdf_upload
from app.services.retrieval_service import save_dtos_to_db, search_academic_sources
from app.utils.activity import log_activity
from app.utils.text import title_similarity

router = APIRouter(tags=["Papers & RAG"])


def serialize_paper(db: Session, paper: Paper, project_id: Optional[str] = None) -> PaperResponse:
    links = db.query(ProjectPaper).filter(ProjectPaper.paper_id == paper.id).all()
    active_link = None
    if project_id:
        active_link = next((l for l in links if l.project_id == project_id), None)
    elif links:
        active_link = links[0]

    summary_q = db.query(ResearchSummary).filter(ResearchSummary.paper_id == paper.id)
    if project_id:
        summary_q = summary_q.filter(ResearchSummary.project_id == project_id)
    summary = summary_q.order_by(ResearchSummary.updated_at.desc()).first()

    return PaperResponse(
        id=paper.id,
        title=paper.title,
        abstract=paper.abstract,
        publication_year=paper.publication_year,
        doi=paper.doi,
        arxiv_id=paper.arxiv_id,
        venue=paper.venue,
        source=paper.source,
        source_url=paper.source_url,
        pdf_url=paper.pdf_url,
        is_open_access=paper.is_open_access,
        has_full_text=paper.has_full_text,
        record_type=paper.record_type,
        citation_count=paper.citation_count,
        keywords=paper.keywords or [],
        authors=[
            {"name": a.name, "affiliation": a.affiliation, "orcid": a.orcid, "position": a.position}
            for a in paper.authors
        ],
        reading_status=active_link.reading_status if active_link else "unread",
        screening_status=active_link.screening_status if active_link else "pending",
        screening_reason=active_link.screening_reason if active_link else None,
        tags=active_link.tags if active_link else [],
        notes=active_link.notes if active_link else None,
        relevance_score=active_link.relevance_score if active_link else None,
        project_ids=[l.project_id for l in links],
        latest_summary=PaperSummaryBrief.model_validate(summary) if summary else None,
        created_at=paper.created_at,
    )


@router.post("/papers/search", response_model=PaperSearchResponse)
async def search_papers(
    payload: PaperSearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.project_id:
        get_owned_project(db, payload.project_id, user)

    dtos, source_counts, source_errors, dedup_count = await search_academic_sources(
        payload.query,
        sources=payload.sources,
        year_from=payload.year_from,
        year_to=payload.year_to,
        max_per_source=payload.max_per_source,
    )
    saved_papers: List[Paper] = []
    new_count = 0
    if payload.auto_save and dtos:
        saved_papers, new_count = await save_dtos_to_db(
            db,
            owner_id=user.id,
            dtos=dtos,
            project_id=payload.project_id,
            query=payload.query,
            sources=payload.sources,
            year_from=payload.year_from,
            year_to=payload.year_to,
            source_errors=source_errors,
        )
        log_activity(
            db,
            user_id=user.id,
            project_id=payload.project_id,
            action="paper_search",
            entity_type="paper",
            message=f"Searched '{payload.query}' across {', '.join(payload.sources)}: {len(saved_papers)} unique papers ({new_count} newly saved).",
        )

    return PaperSearchResponse(
        query=payload.query,
        total_found=len(dtos),
        total_saved=new_count,
        deduplicated_count=dedup_count,
        source_counts=source_counts,
        source_errors=source_errors,
        papers=[serialize_paper(db, p, payload.project_id) for p in saved_papers],
    )


@router.get("/papers", response_model=List[PaperResponse])
def list_papers(
    project_id: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    source: Optional[str] = Query(default=None),
    reading_status: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Paper).filter(Paper.owner_id == user.id)
    if project_id:
        get_owned_project(db, project_id, user)
        q = q.join(ProjectPaper, ProjectPaper.paper_id == Paper.id).filter(ProjectPaper.project_id == project_id)
        if reading_status:
            q = q.filter(ProjectPaper.reading_status == reading_status)
    if source:
        q = q.filter(Paper.source == source)
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter(Paper.title.ilike(pattern) | Paper.abstract.ilike(pattern) | Paper.doi.ilike(pattern))

    papers = q.order_by(Paper.created_at.desc()).limit(250).all()
    results = [serialize_paper(db, p, project_id) for p in papers]
    if reading_status and not project_id:
        results = [r for r in results if r.reading_status == reading_status]
    return results


@router.get("/papers/{paper_id}", response_model=PaperDetailResponse)
def get_paper_detail(
    paper_id: str,
    project_id: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == user.id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")

    base = serialize_paper(db, paper, project_id)
    sections = (
        db.query(ExtractedSection)
        .filter(ExtractedSection.paper_id == paper.id)
        .order_by(ExtractedSection.order_index.asc())
        .all()
    )
    docs = (
        db.query(UploadedDocument)
        .filter(UploadedDocument.paper_id == paper.id)
        .order_by(UploadedDocument.created_at.desc())
        .all()
    )
    chunk_count = db.query(DocumentChunk).filter(DocumentChunk.paper_id == paper.id).count()
    fmts = format_all_citations(paper)

    # Find related papers by title/keyword similarity within user's library
    others = (
        db.query(Paper)
        .filter(Paper.owner_id == user.id, Paper.id != paper.id)
        .limit(80)
        .all()
    )
    scored = []
    kw_set = {k.lower() for k in (paper.keywords or [])}
    for other in others:
        sim = title_similarity(paper.title, other.title)
        other_kws = {k.lower() for k in (other.keywords or [])}
        if kw_set and other_kws:
            sim += 0.35 * (len(kw_set & other_kws) / len(kw_set | other_kws))
        if sim > 0.08:
            scored.append((sim, other))
    scored.sort(key=lambda t: t[0], reverse=True)
    related = [serialize_paper(db, p, project_id) for _, p in scored[:4]]

    return PaperDetailResponse(
        **base.model_dump(),
        sections=[ExtractedSectionSchema.model_validate(s) for s in sections],
        documents=[DocumentBrief.model_validate(d) for d in docs],
        chunk_count=chunk_count,
        citation_ieee=fmts["ieee"],
        citation_apa=fmts["apa"],
        citation_bibtex=fmts["bibtex"],
        citation_ris=fmts["ris"],
        related_papers=related,
    )


@router.post("/papers/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    project_id: Optional[str] = Form(default=None),
    paper_id: Optional[str] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if project_id:
        get_owned_project(db, project_id, user)
    doc, paper, is_duplicate = await process_pdf_upload(
        db,
        owner_id=user.id,
        upload=file,
        project_id=project_id,
        existing_paper_id=paper_id,
    )
    log_activity(
        db,
        user_id=user.id,
        project_id=project_id,
        action="pdf_uploaded",
        entity_type="document",
        entity_id=doc.id,
        message=(
            f"Duplicate PDF detected: '{doc.original_filename}'."
            if is_duplicate
            else f"Uploaded & processed PDF '{doc.original_filename}' ({doc.page_count} pages, {doc.word_count} words)."
        ),
    )
    return {
        "duplicate": is_duplicate,
        "document": DocumentBrief.model_validate(doc),
        "paper": serialize_paper(db, paper, project_id),
    }


@router.post("/projects/{project_id}/papers", response_model=PaperResponse)
def add_paper_to_project(
    project_id: str,
    payload: AddPaperToProjectRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    paper = db.query(Paper).filter(Paper.id == payload.paper_id, Paper.owner_id == user.id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")
    existing = (
        db.query(ProjectPaper)
        .filter(ProjectPaper.project_id == project_id, ProjectPaper.paper_id == paper.id)
        .first()
    )
    if not existing:
        db.add(ProjectPaper(project_id=project_id, paper_id=paper.id))
        db.commit()
    return serialize_paper(db, paper, project_id)


@router.patch("/projects/{project_id}/papers/{paper_id}", response_model=PaperResponse)
def update_project_paper(
    project_id: str,
    paper_id: str,
    payload: ProjectPaperUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned_project(db, project_id, user)
    link = (
        db.query(ProjectPaper)
        .filter(ProjectPaper.project_id == project_id, ProjectPaper.paper_id == paper_id)
        .first()
    )
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not linked to this project.")
    for field in ("reading_status", "screening_status", "tags", "notes"):
        val = getattr(payload, field)
        if val is not None:
            setattr(link, field, val)
    db.commit()
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    return serialize_paper(db, paper, project_id)


@router.delete("/papers/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_paper(
    paper_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    paper = db.query(Paper).filter(Paper.id == paper_id, Paper.owner_id == user.id).first()
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")
    db.delete(paper)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/rag/search", response_model=SemanticSearchResponse)
async def semantic_search(
    payload: SemanticSearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.project_id:
        get_owned_project(db, payload.project_id, user)
    results, provider = await hybrid_retrieve(
        db,
        owner_id=user.id,
        query=payload.query,
        project_id=payload.project_id,
        paper_ids=payload.paper_ids,
        top_k=payload.top_k,
        hybrid=payload.hybrid,
    )
    note = None
    if provider == "local-hashed-tfidf":
        note = "Using lightweight local hybrid lexical/vector index (set GEMINI_API_KEY to enable dense neural embeddings)."
    elif provider == "none":
        note = "No indexed passages yet. Search academic papers or upload a PDF first."
    return SemanticSearchResponse(
        query=payload.query,
        results=[EvidenceChunkResult(**r) for r in results],
        embedding_provider=provider,
        note=note,
    )
