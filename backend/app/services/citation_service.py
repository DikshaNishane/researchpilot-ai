from datetime import datetime, timezone
import re
from typing import Dict, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.models.analysis import Citation
from app.models.paper import DocumentChunk, Paper
from app.utils.text import token_overlap_ratio


def _first_author_surname(paper: Paper) -> str:
    if not paper.authors:
        return "Unknown"
    parts = paper.authors[0].name.strip().split()
    return parts[-1] if parts else "Unknown"


def _cite_key(paper: Paper) -> str:
    surname = re.sub(r"[^a-zA-Z]", "", _first_author_surname(paper)).lower() or "ref"
    year = paper.publication_year or "nd"
    word = re.sub(r"[^a-zA-Z]", "", (paper.title or "work").split()[0]).lower()
    return f"{surname}{year}{word}"


def format_ieee(paper: Paper, index: int = 1) -> str:
    authors = [a.name for a in paper.authors]
    if not authors:
        author_str = "Author(s) unlisted"
    elif len(authors) > 3:
        author_str = f"{authors[0]} et al."
    else:
        author_str = ", ".join(authors)
    venue = f", {paper.venue}" if paper.venue else ""
    year = f", {paper.publication_year}" if paper.publication_year else ""
    doi = f", doi: {paper.doi}" if paper.doi else ""
    return f"[{index}] {author_str}, \"{paper.title}\"{venue}{year}{doi}."


def format_apa(paper: Paper) -> str:
    authors = [a.name for a in paper.authors]
    if not authors:
        author_str = "Author unlisted"
    elif len(authors) == 1:
        author_str = authors[0]
    elif len(authors) == 2:
        author_str = f"{authors[0]} & {authors[1]}"
    else:
        author_str = f"{', '.join(authors[:3])}, et al."
    year = f"({paper.publication_year})" if paper.publication_year else "(n.d.)"
    venue = f" {paper.venue}." if paper.venue else ""
    doi = f" https://doi.org/{paper.doi}" if paper.doi else (f" {paper.source_url}" if paper.source_url else "")
    return f"{author_str} {year}. {paper.title}.{venue}{doi}"


def format_bibtex(paper: Paper) -> str:
    key = _cite_key(paper)
    authors = " and ".join(a.name for a in paper.authors) if paper.authors else "Unknown"
    lines = [
        f"@article{{{key},",
        f"  title = {{{paper.title}}},",
        f"  author = {{{authors}}},",
    ]
    if paper.publication_year:
        lines.append(f"  year = {{{paper.publication_year}}},")
    if paper.venue:
        lines.append(f"  journal = {{{paper.venue}}},")
    if paper.doi:
        lines.append(f"  doi = {{{paper.doi}}},")
    if paper.source_url:
        lines.append(f"  url = {{{paper.source_url}}},")
    lines.append("}")
    return "\n".join(lines)


def format_ris(paper: Paper) -> str:
    lines = ["TY  - JOUR", f"TI  - {paper.title}"]
    for a in paper.authors:
        lines.append(f"AU  - {a.name}")
    if paper.publication_year:
        lines.append(f"PY  - {paper.publication_year}")
    if paper.venue:
        lines.append(f"JO  - {paper.venue}")
    if paper.doi:
        lines.append(f"DO  - {paper.doi}")
    if paper.source_url:
        lines.append(f"UR  - {paper.source_url}")
    if paper.abstract:
        lines.append(f"AB  - {paper.abstract[:1000]}")
    lines.append("ER  - ")
    return "\n".join(lines)


def format_all_citations(paper: Paper, index: int = 1) -> Dict[str, str]:
    return {
        "ieee": format_ieee(paper, index),
        "apa": format_apa(paper),
        "bibtex": format_bibtex(paper),
        "ris": format_ris(paper),
    }


def _check_source_accessibility(url: Optional[str]) -> Tuple[Optional[bool], Optional[int]]:
    if not url or not url.startswith(("http://", "https://")):
        return None, None
    try:
        with httpx.Client(timeout=4.0, follow_redirects=True) as client:
            resp = client.head(url)
            if resp.status_code == 405:
                resp = client.get(url)
            return resp.status_code < 400, resp.status_code
    except Exception:
        return None, None


def verify_paper_citation(
    db: Session,
    *,
    project_id: str,
    paper: Paper,
    claim_text: Optional[str] = None,
    check_accessibility: bool = False,
) -> Citation:
    """
    6-state citation verification (never marks a citation supported just because a DOI exists):
    - metadata_verified: DOI/arXiv/URL + authors + year complete (no claim evaluated)
    - source_accessible: metadata complete AND source URL confirmed reachable (no claim evaluated)
    - claim_supported: claim overlap >= 0.40 with stored source text / page anchor
    - claim_partially_supported: claim overlap between 0.20 and 0.40
    - claim_unsupported: claim evaluated with overlap < 0.20
    - verification_unavailable: missing source metadata OR no extractable text to evaluate
    """
    has_identifier = bool(paper.doi or paper.arxiv_id or paper.source_url)
    has_authors = len(paper.authors) > 0 and "verify metadata" not in (paper.authors[0].name or "").lower()
    has_year = bool(paper.publication_year)
    metadata_verified = has_identifier and has_authors and has_year

    notes = []
    if has_identifier:
        notes.append("Source identifier present (DOI/arXiv/URL).")
    else:
        notes.append("Missing DOI/arXiv/source URL identifier.")
    if has_authors:
        notes.append(f"{len(paper.authors)} author(s) recorded.")
    else:
        notes.append("Author metadata incomplete.")
    if has_year:
        notes.append(f"Publication year: {paper.publication_year}.")
    else:
        notes.append("Publication year missing.")

    target_url = f"https://doi.org/{paper.doi}" if paper.doi else paper.source_url
    accessible: Optional[bool] = None
    http_code: Optional[int] = None
    if check_accessibility:
        accessible, http_code = _check_source_accessibility(target_url)
        if accessible is True:
            notes.append(f"Source URL reachable (HTTP {http_code}).")
        elif accessible is False:
            notes.append(f"Source URL returned HTTP {http_code}.")
        else:
            notes.append("Live URL accessibility check unavailable.")

    best_excerpt: Optional[str] = None
    best_page: Optional[int] = None
    best_section: Optional[str] = None
    best_overlap: Optional[float] = None

    has_claim = bool(claim_text and claim_text.strip())
    if has_claim:
        chunks = db.query(DocumentChunk).filter(DocumentChunk.paper_id == paper.id).limit(200).all()
        candidates: list[Tuple[float, str, Optional[int], Optional[str]]] = []
        for ch in chunks:
            ratio = token_overlap_ratio(claim_text or "", ch.content)
            candidates.append((ratio, ch.content[:420], ch.page_number, ch.section_title))
        if not candidates and paper.abstract:
            ratio = token_overlap_ratio(claim_text or "", paper.abstract)
            candidates.append((ratio, paper.abstract[:420], None, "Abstract"))
        if candidates:
            candidates.sort(key=lambda t: t[0], reverse=True)
            best_overlap, best_excerpt, best_page, best_section = candidates[0]
            if best_overlap >= 0.4:
                notes.append(f"Claim supported by stored passage ({best_overlap:.0%} lexical overlap).")
                status = "claim_supported"
            elif best_overlap >= 0.2:
                notes.append(f"Claim partially supported ({best_overlap:.0%} lexical overlap); manual review advised.")
                status = "claim_partially_supported"
            else:
                notes.append(f"Claim unsupported by stored passage ({best_overlap:.0%} lexical overlap).")
                status = "claim_unsupported"
        else:
            notes.append("No abstract or extracted full text available to check claim.")
            status = "verification_unavailable"
    else:
        if accessible is True and metadata_verified:
            status = "source_accessible"
        elif metadata_verified:
            status = "metadata_verified"
        else:
            status = "verification_unavailable"

    fmts = format_all_citations(paper)
    citation = Citation(
        project_id=project_id,
        paper_id=paper.id,
        claim_text=claim_text,
        evidence_excerpt=best_excerpt,
        page_number=best_page,
        section_title=best_section,
        ieee_formatted=fmts["ieee"],
        apa_formatted=fmts["apa"],
        bibtex_formatted=fmts["bibtex"],
        ris_formatted=fmts["ris"],
        verification_status=status,
        metadata_verified=metadata_verified,
        source_accessible=accessible,
        http_status_code=http_code,
        last_checked_at=datetime.now(timezone.utc),
        verification_notes=" ".join(notes),
        overlap_score=best_overlap,
    )
    db.add(citation)
    db.commit()
    db.refresh(citation)
    return citation
