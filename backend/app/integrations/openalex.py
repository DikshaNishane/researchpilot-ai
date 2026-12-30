from typing import Dict, List, Optional

import httpx

from app.core.config import settings
from app.integrations.academic_base import AcademicPaperDTO, AcademicSourceAdapter
from app.utils.text import normalize_doi


def _reconstruct_abstract(inverted_index: Optional[Dict[str, List[int]]]) -> Optional[str]:
    if not inverted_index or not isinstance(inverted_index, dict):
        return None
    positions: Dict[int, str] = {}
    for word, idxs in inverted_index.items():
        if isinstance(idxs, list):
            for idx in idxs:
                positions[int(idx)] = word
    if not positions:
        return None
    return " ".join(positions[i] for i in sorted(positions.keys()))


class OpenAlexAdapter(AcademicSourceAdapter):
    source_name = "openalex"
    base_url = "https://api.openalex.org/works"

    async def search(
        self,
        query: str,
        *,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        max_results: int = 10,
    ) -> List[AcademicPaperDTO]:
        params: Dict[str, str | int] = {
            "search": query,
            "per-page": min(max(max_results, 1), 25),
            "sort": "relevance_score:desc",
        }
        filters: List[str] = []
        if year_from:
            filters.append(f"from_publication_date:{year_from}-01-01")
        if year_to:
            filters.append(f"to_publication_date:{year_to}-12-31")
        if filters:
            params["filter"] = ",".join(filters)
        if settings.academic_contact_email:
            params["mailto"] = settings.academic_contact_email
        if settings.openalex_api_key:
            params["api_key"] = settings.openalex_api_key

        headers = {"User-Agent": f"ResearchPilotAI/1.0 ({settings.academic_contact_email or 'academic-research-app'})"}
        async with httpx.AsyncClient(timeout=settings.academic_request_timeout_seconds) as client:
            resp = await client.get(self.base_url, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        results: List[AcademicPaperDTO] = []
        for item in data.get("results", []):
            title = (item.get("display_name") or item.get("title") or "").strip()
            if not title:
                continue

            authors: List[Dict[str, Optional[str]]] = []
            for authorship in item.get("authorships", [])[:25]:
                author = authorship.get("author") or {}
                name = (author.get("display_name") or "").strip()
                if not name:
                    continue
                insts = authorship.get("institutions") or []
                affiliation = insts[0].get("display_name") if insts else None
                authors.append(
                    {
                        "name": name,
                        "affiliation": affiliation,
                        "orcid": author.get("orcid"),
                    }
                )

            primary_loc = item.get("primary_location") or {}
            source_obj = primary_loc.get("source") or {}
            venue = source_obj.get("display_name")
            oa = item.get("open_access") or {}
            is_oa = oa.get("is_oa")
            pdf_url = oa.get("oa_url") or primary_loc.get("pdf_url")
            source_url = primary_loc.get("landing_page_url") or item.get("id")
            doi = normalize_doi(item.get("doi"))

            concepts = [
                c.get("display_name")
                for c in (item.get("concepts") or [])[:6]
                if c.get("display_name")
            ]

            results.append(
                AcademicPaperDTO(
                    title=title,
                    source=self.source_name,
                    authors=authors,
                    abstract=_reconstruct_abstract(item.get("abstract_inverted_index")),
                    publication_year=item.get("publication_year"),
                    doi=doi,
                    venue=venue,
                    source_url=source_url,
                    pdf_url=pdf_url,
                    is_open_access=is_oa if isinstance(is_oa, bool) else None,
                    citation_count=item.get("cited_by_count"),
                    keywords=concepts,
                    raw_metadata={"openalex_id": item.get("id"), "type": item.get("type")},
                )
            )
        return results
