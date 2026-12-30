from typing import Dict, List, Optional

import httpx

from app.core.config import settings
from app.integrations.academic_base import AcademicPaperDTO, AcademicSourceAdapter
from app.utils.text import normalize_doi


class SemanticScholarAdapter(AcademicSourceAdapter):
    """Official Semantic Scholar Graph API adapter (free tier; optional API key improves rate limits)."""

    source_name = "semanticscholar"
    base_url = "https://api.semanticscholar.org/graph/v1/paper/search"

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
            "limit": min(max(max_results, 1), 25),
            "fields": "paperId,title,abstract,year,authors,venue,externalIds,url,openAccessPdf,citationCount,fieldsOfStudy",
        }
        if year_from and year_to:
            params["year"] = f"{year_from}-{year_to}"
        elif year_from:
            params["year"] = f"{year_from}-"
        elif year_to:
            params["year"] = f"-{year_to}"

        headers = {"User-Agent": "ResearchPilotAI/1.0 (academic-research-app)"}
        if settings.semantic_scholar_api_key:
            headers["x-api-key"] = settings.semantic_scholar_api_key

        async with httpx.AsyncClient(timeout=settings.academic_request_timeout_seconds) as client:
            resp = await client.get(self.base_url, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        results: List[AcademicPaperDTO] = []
        for item in data.get("data", []):
            title = (item.get("title") or "").strip()
            if not title:
                continue

            ext_ids = item.get("externalIds") or {}
            doi = normalize_doi(ext_ids.get("DOI"))
            arxiv_id = ext_ids.get("ArXiv")

            authors = [
                {"name": (a.get("name") or "").strip(), "affiliation": None, "orcid": None}
                for a in (item.get("authors") or [])[:25]
                if (a.get("name") or "").strip()
            ]
            oa_pdf = item.get("openAccessPdf") or {}
            pdf_url = oa_pdf.get("url") if isinstance(oa_pdf, dict) else None
            is_oa = True if pdf_url else None

            results.append(
                AcademicPaperDTO(
                    title=title,
                    source=self.source_name,
                    authors=authors,
                    abstract=(item.get("abstract") or "").strip() or None,
                    publication_year=item.get("year"),
                    doi=doi,
                    arxiv_id=arxiv_id,
                    venue=(item.get("venue") or "").strip() or None,
                    source_url=item.get("url"),
                    pdf_url=pdf_url,
                    is_open_access=is_oa,
                    citation_count=item.get("citationCount"),
                    keywords=(item.get("fieldsOfStudy") or [])[:6],
                    raw_metadata={"semantic_scholar_id": item.get("paperId")},
                )
            )
        return results
