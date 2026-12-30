from collections import Counter
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.config import settings
from app.core.database import get_db
from app.models.analysis import ResearchGapSuggestion
from app.models.paper import Paper, PaperAuthor, PaperSource, ProjectPaper
from app.models.project import ResearchProject, SearchHistory
from app.models.user import APIUsageLog, AuditLog, User
from app.utils.audit import get_monthly_spend_usd

router = APIRouter(tags=["Intelligence & Observability"])


@router.get("/knowledge-graph")
def get_knowledge_graph(
    project_id: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Build a real DB-backed Knowledge Graph linking Papers, Authors, Keywords, and Gap Suggestions."""
    if project_id:
        get_owned_project(db, project_id, user)
        papers = (
            db.query(Paper)
            .join(ProjectPaper, ProjectPaper.paper_id == Paper.id)
            .filter(ProjectPaper.project_id == project_id, Paper.owner_id == user.id)
            .limit(40)
            .all()
        )
        gaps = db.query(ResearchGapSuggestion).filter(ResearchGapSuggestion.project_id == project_id).all()
    else:
        papers = db.query(Paper).filter(Paper.owner_id == user.id).limit(40).all()
        proj_ids = [p.id for p in db.query(ResearchProject.id).filter(ResearchProject.owner_id == user.id).all()]
        gaps = (
            db.query(ResearchGapSuggestion).filter(ResearchGapSuggestion.project_id.in_(proj_ids)).all()
            if proj_ids
            else []
        )

    nodes: List[Dict] = []
    edges: List[Dict] = []
    seen_nodes = set()

    def add_node(nid: str, label: str, ntype: str, meta: Optional[Dict] = None):
        if nid not in seen_nodes:
            seen_nodes.add(nid)
            nodes.append({"id": nid, "label": label[:60], "type": ntype, "meta": meta or {}})

    for p in papers:
        pid = f"paper:{p.id}"
        add_node(pid, p.title, "paper", {"year": p.publication_year, "source": p.source, "paper_id": p.id})
        for a in p.authors[:3]:
            aid = f"author:{a.name.lower()}"
            add_node(aid, a.name, "author", {"affiliation": a.affiliation})
            edges.append({"source": aid, "target": pid, "relation": "authored"})
        for kw in (p.keywords or [])[:3]:
            k_norm = str(kw).strip().lower()
            if not k_norm:
                continue
            kid = f"keyword:{k_norm}"
            add_node(kid, str(kw), "keyword")
            edges.append({"source": pid, "target": kid, "relation": "tagged"})

    for g in gaps:
        gid = f"gap:{g.id}"
        add_node(gid, g.title, "gap", {"category": g.category, "status": g.review_status})
        for sup_pid in (g.supporting_paper_ids or []):
            target = f"paper:{sup_pid}"
            if target in seen_nodes:
                edges.append({"source": target, "target": gid, "relation": "supports_gap"})

    return {
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "paper_nodes": sum(1 for n in nodes if n["type"] == "paper"),
            "author_nodes": sum(1 for n in nodes if n["type"] == "author"),
            "keyword_nodes": sum(1 for n in nodes if n["type"] == "keyword"),
            "gap_nodes": sum(1 for n in nodes if n["type"] == "gap"),
            "edge_count": len(edges),
        },
    }


@router.get("/analytics/authors")
def get_author_institution_analytics(
    project_id: Optional[str] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if project_id:
        get_owned_project(db, project_id, user)
        paper_ids = [r[0] for r in db.query(ProjectPaper.paper_id).filter(ProjectPaper.project_id == project_id).all()]
    else:
        paper_ids = [r[0] for r in db.query(Paper.id).filter(Paper.owner_id == user.id).all()]

    if not paper_ids:
        return {"top_authors": [], "top_institutions": [], "total_unique_authors": 0}

    authors = db.query(PaperAuthor).filter(PaperAuthor.paper_id.in_(paper_ids)).all()
    author_counter = Counter(a.name.strip() for a in authors if a.name and "verify metadata" not in a.name.lower())
    inst_counter = Counter(a.affiliation.strip() for a in authors if a.affiliation and a.affiliation.strip())

    return {
        "top_authors": [{"name": k, "papers": v} for k, v in author_counter.most_common(12)],
        "top_institutions": [{"name": k, "papers": v} for k, v in inst_counter.most_common(12)],
        "total_unique_authors": len(author_counter),
    }


@router.get("/projects/{project_id}/source-coverage")
def get_source_coverage_report(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Transparency report on academic source coverage, date bounds, OA ratio, and search reproducibility."""
    project = get_owned_project(db, project_id, user)
    papers = (
        db.query(Paper)
        .join(ProjectPaper, ProjectPaper.paper_id == Paper.id)
        .filter(ProjectPaper.project_id == project_id)
        .all()
    )
    paper_ids = [p.id for p in papers]
    sources = db.query(PaperSource).filter(PaperSource.paper_id.in_(paper_ids)).all() if paper_ids else []
    searches = (
        db.query(SearchHistory)
        .filter(SearchHistory.project_id == project_id, SearchHistory.user_id == user.id)
        .order_by(SearchHistory.created_at.desc())
        .all()
    )
    years = [p.publication_year for p in papers if p.publication_year]
    src_counts = Counter(s.source_name for s in sources) or Counter(p.source for p in papers)

    return {
        "project_id": project.id,
        "total_papers": len(papers),
        "with_doi": sum(1 for p in papers if p.doi),
        "with_abstract": sum(1 for p in papers if p.abstract),
        "with_full_text": sum(1 for p in papers if p.has_full_text),
        "open_access": sum(1 for p in papers if p.is_open_access is True),
        "year_range_actual": {"min": min(years) if years else None, "max": max(years) if years else None},
        "source_breakdown": [{"source": k, "count": v} for k, v in src_counts.most_common()],
        "reproducible_searches": [
            {
                "id": sh.id,
                "query": sh.query,
                "sources": sh.sources,
                "year_from": sh.year_from,
                "year_to": sh.year_to,
                "results_count": sh.results_count,
                "source_errors": sh.source_errors,
                "executed_at": sh.created_at.isoformat(),
            }
            for sh in searches[:20]
        ],
        "coverage_notice": (
            "Coverage is limited strictly to the sources queried, publication date filters, "
            "and accessible metadata/PDF text saved in this project."
        ),
    }


@router.get("/system/usage")
def get_usage_summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(APIUsageLog)
        .filter(APIUsageLog.user_id == user.id)
        .order_by(APIUsageLog.created_at.desc())
        .limit(50)
        .all()
    )
    monthly_spend = get_monthly_spend_usd(db, user_id=user.id)
    total_tokens = sum(r.total_tokens for r in rows)
    return {
        "monthly_estimated_cost_usd": round(monthly_spend, 6),
        "monthly_budget_cap_usd": settings.monthly_api_budget_usd,
        "recent_calls": len(rows),
        "recent_total_tokens": total_tokens,
        "by_provider": dict(Counter(r.provider for r in rows)),
        "credentials_configured": settings.get_credential_presence(),
    }


@router.get("/system/audit-logs")
def get_audit_logs(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "outcome": r.outcome,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
