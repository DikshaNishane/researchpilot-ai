import re
from typing import Dict, List, Optional

import httpx

from app.core.config import settings
from app.integrations.academic_base import AcademicPaperDTO, AcademicSourceAdapter
from app.utils.text import normalize_doi


def _strip_jats(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or None


class CrossrefAdapter(AcademicSourceAdapter):
    source_name = "crossref"
    base_url = "https://api.crossref.org/works"

    async def search(
        self,
        query: str,
        *,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        max_results: int = 10,
    ) -> List[AcademicPaperDTO]:
        params: Dict[str, str | int] = {
            "query": query,
            "rows": min(max(max_results, 1), 25),
            "sort": "relevance",
        }
        filters: List[str] = []
        if year_from:
            filters.append(f"from-pub-date:{year_from}")
        if year_to:
            filters.append(f"until-pub-date:{year_to}")
        if filters:
            params["filter"] = ",".join(filters)
        if settings.academic_contact_email:
            params["mailto"] = settings.academic_contact_email

        headers = {"User-Agent": f"ResearchPilotAI/1.0 (mailto:{settings.academic_contact_email or 'dev@localhost'})"}
        async with httpx.AsyncClient(timeout=settings.academic_request_timeout_seconds) as client:
            resp = await client.get(self.base_url, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        items = (data.get("message") or {}).get("items", [])
        results: List[AcademicPaperDTO] = []
        for item in items:
            titles = item.get("title") or []
            title = (titles[0] if titles else "").strip()
            if not title:
                continue

            authors: List[Dict[str, Optional[str]]] = []
            for a in (item.get("author") or [])[:25]:
                given = (a.get("given") or "").strip()
                family = (a.get("family") or "").strip()
                name = f"{given} {family}".strip() or (a.get("name") or "").strip()
                if not name:
                    continue
                affs = a.get("affiliation") or []
                affiliation = affs[0].get("name") if affs and isinstance(affs[0], dict) else None
                authors.append({"name": name, "affiliation": affiliation, "orcid": a.get("ORCID")})

            year: Optional[int] = None
            for date_key in ("published-print", "published-online", "issued", "created"):
                parts = (item.get(date_key) or {}).get("date-parts") or []
                if parts and parts[0] and isinstance(parts[0][0], int):
                    year = parts[0][0]
                    break

            container = item.get("container-title") or []
            venue = container[0] if container else None
            doi = normalize_doi(item.get("DOI"))
            source_url = item.get("URL") or (f"https://doi.org/{doi}" if doi else None)

            pdf_url = None
            for link in item.get("link") or []:
                if (link.get("content-type") or "").lower() == "application/pdf":
                    pdf_url = link.get("URL")
                    break

            results.append(
                AcademicPaperDTO(
                    title=title,
                    source=self.source_name,
                    authors=authors,
                    abstract=_strip_jats(item.get("abstract")),
                    publication_year=year,
                    doi=doi,
                    venue=venue,
                    source_url=source_url,
                    pdf_url=pdf_url,
                    is_open_access=None,  # Crossref does not guarantee OA status
                    citation_count=item.get("is-referenced-by-count"),
                    keywords=(item.get("subject") or [])[:6],
                    raw_metadata={"type": item.get("type"), "publisher": item.get("publisher")},
                )
            )
        return results
