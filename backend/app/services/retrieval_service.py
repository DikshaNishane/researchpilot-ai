import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.integrations.academic_base import AcademicPaperDTO, AcademicSourceAdapter
from app.integrations.arxiv import ArxivAdapter
from app.integrations.crossref import CrossrefAdapter
from app.integrations.openalex import OpenAlexAdapter
from app.integrations.semantic_scholar import SemanticScholarAdapter
from app.models.paper import Paper, PaperAuthor, PaperSource, ProjectPaper
from app.models.project import SearchHistory, SearchResult
from app.rag.retriever import index_paper_abstract_if_needed
from app.utils.text import normalize_doi, normalize_title, title_similarity

ADAPTER_REGISTRY: Dict[str, AcademicSourceAdapter] = {
    "openalex": OpenAlexAdapter(),
    "crossref": CrossrefAdapter(),
    "arxiv": ArxivAdapter(),
    "semanticscholar": SemanticScholarAdapter(),
}


def deduplicate_dtos(items: List[AcademicPaperDTO]) -> Tuple[List[AcademicPaperDTO], int]:
    unique: List[AcademicPaperDTO] = []
    seen_dois = set()
    seen_titles: List[str] = []
    dedup_count = 0

    for dto in items:
        doi = normalize_doi(dto.doi)
        norm_title = normalize_title(dto.title)
        if not norm_title:
            dedup_count += 1
            continue

        if doi and doi in seen_dois:
            dedup_count += 1
            continue
        if any(title_similarity(norm_title, existing) >= 0.92 for existing in seen_titles):
            dedup_count += 1
            continue

        if doi:
            seen_dois.add(doi)
        seen_titles.append(norm_title)
        dto.doi = doi
        unique.append(dto)
    return unique, dedup_count


async def search_academic_sources(
    query: str,
    *,
    sources: List[str],
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    max_per_source: int = 10,
) -> Tuple[List[AcademicPaperDTO], Dict[str, int], Dict[str, str], int]:
    selected = [s.lower() for s in sources if s.lower() in ADAPTER_REGISTRY]
    if not selected:
        selected = ["openalex", "crossref", "arxiv"]

    async def _run_one(src: str):
        adapter = ADAPTER_REGISTRY[src]
        try:
            res = await adapter.search(
                query,
                year_from=year_from,
                year_to=year_to,
                max_results=max_per_source,
            )
            return src, res, None
        except Exception as exc:
            return src, [], str(exc)

    outcomes = await asyncio.gather(*[_run_one(s) for s in selected])
    raw_items: List[AcademicPaperDTO] = []
    source_counts: Dict[str, int] = {}
    source_errors: Dict[str, str] = {}

    for src, res, err in outcomes:
        source_counts[src] = len(res)
        if err:
            source_errors[src] = err
        raw_items.extend(res)

    # Sort items WITH abstracts first so deduplication preserves richer records over abstractless Crossref stubs
    raw_items.sort(key=lambda d: (0 if (d.abstract and len(d.abstract) > 30) else 1, 0 if d.doi else 1))
    unique_items, dedup_count = deduplicate_dtos(raw_items)
    return unique_items, source_counts, source_errors, dedup_count


async def save_dtos_to_db(
    db: Session,
    *,
    owner_id: str,
    dtos: List[AcademicPaperDTO],
    project_id: Optional[str] = None,
    query: Optional[str] = None,
    sources: Optional[List[str]] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    source_errors: Optional[Dict[str, str]] = None,
) -> Tuple[List[Paper], int]:
    saved_papers: List[Paper] = []
    new_count = 0

    for dto in dtos:
        norm_title = normalize_title(dto.title)
        doi = normalize_doi(dto.doi)

        existing: Optional[Paper] = None
        if doi:
            existing = db.query(Paper).filter(Paper.owner_id == owner_id, Paper.doi == doi).first()
        if not existing:
            existing = (
                db.query(Paper)
                .filter(Paper.owner_id == owner_id, Paper.normalized_title == norm_title)
                .first()
            )

        if existing:
            # Enrich missing fields without inventing anything
            if not existing.abstract and dto.abstract:
                existing.abstract = dto.abstract
            if not existing.pdf_url and dto.pdf_url:
                existing.pdf_url = dto.pdf_url
            if existing.is_open_access is None and dto.is_open_access is not None:
                existing.is_open_access = dto.is_open_access
            if existing.citation_count is None and dto.citation_count is not None:
                existing.citation_count = dto.citation_count
            paper = existing
        else:
            paper = Paper(
                owner_id=owner_id,
                title=dto.title[:600],
                normalized_title=norm_title,
                abstract=dto.abstract,
                publication_year=dto.publication_year,
                doi=doi,
                arxiv_id=dto.arxiv_id,
                venue=(dto.venue or "")[:300] or None,
                source=dto.source,
                source_url=dto.source_url,
                pdf_url=dto.pdf_url,
                is_open_access=dto.is_open_access,
                has_full_text=False,
                record_type="metadata",
                citation_count=dto.citation_count,
                keywords=dto.keywords or [],
                raw_metadata=dto.raw_metadata or {},
            )
            db.add(paper)
            db.flush()
            for idx, auth in enumerate(dto.authors):
                db.add(
                    PaperAuthor(
                        paper_id=paper.id,
                        name=(auth.get("name") or "Unknown")[:240],
                        affiliation=(auth.get("affiliation") or "")[:300] or None,
                        orcid=(auth.get("orcid") or "")[:80] or None,
                        position=idx,
                    )
                )
            new_count += 1

        if project_id:
            link = (
                db.query(ProjectPaper)
                .filter(ProjectPaper.project_id == project_id, ProjectPaper.paper_id == paper.id)
                .first()
            )
            if not link:
                db.add(ProjectPaper(project_id=project_id, paper_id=paper.id))

        # Record multi-source provenance (idempotent per paper + source_name)
        existing_src = (
            db.query(PaperSource)
            .filter(PaperSource.paper_id == paper.id, PaperSource.source_name == dto.source)
            .first()
        )
        ext_id = (
            dto.raw_metadata.get("openalex_id")
            or dto.raw_metadata.get("semantic_scholar_id")
            or dto.arxiv_id
            or dto.doi
        )
        if not existing_src:
            db.add(
                PaperSource(
                    paper_id=paper.id,
                    source_name=dto.source,
                    external_id=str(ext_id)[:240] if ext_id else None,
                    source_url=dto.source_url,
                    citation_count_snapshot=dto.citation_count,
                    retrieved_at=datetime.now(timezone.utc),
                )
            )
        saved_papers.append(paper)

    if project_id and query:
        hist = SearchHistory(
            project_id=project_id,
            user_id=owner_id,
            query=query,
            sources=sources or [],
            year_from=year_from,
            year_to=year_to,
            results_count=len(saved_papers),
            source_errors=source_errors or {},
        )
        db.add(hist)
        db.flush()
        for rank_idx, p in enumerate(saved_papers, start=1):
            db.add(
                SearchResult(
                    search_history_id=hist.id,
                    paper_id=p.id,
                    source_name=p.source,
                    rank_position=rank_idx,
                )
            )

    db.commit()
    for p in saved_papers:
        db.refresh(p)
        try:
            await index_paper_abstract_if_needed(db, p)
        except Exception:
            pass
    return saved_papers, new_count
