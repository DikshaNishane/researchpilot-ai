from collections import Counter
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.analysis import ResearchGapSuggestion, ResearchSummary
from app.models.paper import Paper, ProjectPaper


def compute_analytics(
    db: Session,
    *,
    owner_id: str,
    project_id: Optional[str] = None,
) -> Dict:
    q = db.query(Paper, ProjectPaper).outerjoin(
        ProjectPaper, ProjectPaper.paper_id == Paper.id
    ).filter(Paper.owner_id == owner_id)

    if project_id:
        q = q.filter(ProjectPaper.project_id == project_id)

    rows = q.all()
    # Deduplicate by paper.id when no project_id is specified
    seen_papers: Dict[str, tuple[Paper, Optional[ProjectPaper]]] = {}
    for paper, link in rows:
        if paper.id not in seen_papers:
            seen_papers[paper.id] = (paper, link)

    pairs = list(seen_papers.values())
    total_papers = len(pairs)
    full_text_papers = sum(1 for p, _ in pairs if p.has_full_text)
    metadata_only_papers = total_papers - full_text_papers
    open_access_papers = sum(1 for p, _ in pairs if p.is_open_access is True)

    year_counter = Counter(p.publication_year for p, _ in pairs if p.publication_year)
    papers_by_year = [
        {"year": str(year), "count": count}
        for year, count in sorted(year_counter.items())
    ]

    source_counter = Counter(p.source for p, _ in pairs)
    source_distribution = [
        {"name": src, "value": count}
        for src, count in source_counter.most_common()
    ]

    reading_counter = Counter((link.reading_status if link else "unread") for _, link in pairs)
    reading_status_distribution = [
        {"name": status, "value": count}
        for status, count in reading_counter.most_common()
    ]

    screening_counter = Counter((link.screening_status if link else "pending") for _, link in pairs)
    screening_status_distribution = [
        {"name": status, "value": count}
        for status, count in screening_counter.most_common()
    ]

    kw_counter: Counter = Counter()
    for p, _ in pairs:
        for kw in (p.keywords or []):
            norm = str(kw).strip().lower()
            if norm:
                kw_counter[norm] += 1
    top_keywords = [
        {"keyword": kw, "count": count}
        for kw, count in kw_counter.most_common(12)
    ]

    gap_q = db.query(ResearchGapSuggestion).join(
        Paper, Paper.id == Paper.id, isouter=True  # placeholder not used
    )
    del gap_q
    gaps_query = db.query(ResearchGapSuggestion)
    if project_id:
        gaps_query = gaps_query.filter(ResearchGapSuggestion.project_id == project_id)
    else:
        from app.models.project import ResearchProject
        user_project_ids = [
            pid for (pid,) in db.query(ResearchProject.id).filter(ResearchProject.owner_id == owner_id).all()
        ]
        gaps_query = gaps_query.filter(ResearchGapSuggestion.project_id.in_(user_project_ids)) if user_project_ids else gaps_query.filter(False)
    gaps = gaps_query.all()
    gap_cat_counter = Counter(g.category for g in gaps)
    gap_category_distribution = [
        {"name": cat, "value": count}
        for cat, count in gap_cat_counter.most_common()
    ]

    # Methods distribution from generated ResearchSummary rows
    paper_ids = [p.id for p, _ in pairs]
    methods_counter: Counter = Counter()
    if paper_ids:
        summaries_q = db.query(ResearchSummary).filter(ResearchSummary.paper_id.in_(paper_ids))
        if project_id:
            summaries_q = summaries_q.filter(ResearchSummary.project_id == project_id)
        for s in summaries_q.all():
            for model in (s.models_used or []):
                norm = str(model).strip()
                if norm:
                    methods_counter[norm] += 1
    methods_distribution = [
        {"name": name, "value": count}
        for name, count in methods_counter.most_common(10)
    ]

    # Trend timeline combining year count + open access count
    trend_timeline: List[Dict] = []
    for year in sorted(year_counter.keys()):
        oa_count = sum(1 for p, _ in pairs if p.publication_year == year and p.is_open_access is True)
        ft_count = sum(1 for p, _ in pairs if p.publication_year == year and p.has_full_text)
        trend_timeline.append(
            {
                "year": str(year),
                "total": year_counter[year],
                "open_access": oa_count,
                "full_text": ft_count,
            }
        )

    return {
        "project_id": project_id,
        "total_papers": total_papers,
        "full_text_papers": full_text_papers,
        "metadata_only_papers": metadata_only_papers,
        "open_access_papers": open_access_papers,
        "papers_by_year": papers_by_year,
        "source_distribution": source_distribution,
        "reading_status_distribution": reading_status_distribution,
        "screening_status_distribution": screening_status_distribution,
        "top_keywords": top_keywords,
        "gap_category_distribution": gap_category_distribution,
        "methods_distribution": methods_distribution,
        "trend_timeline": trend_timeline,
    }
