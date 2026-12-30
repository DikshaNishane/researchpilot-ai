import re
from typing import Dict, List, Optional
import xml.etree.ElementTree as ET

import httpx

from app.core.config import settings
from app.integrations.academic_base import AcademicPaperDTO, AcademicSourceAdapter

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


class ArxivAdapter(AcademicSourceAdapter):
    source_name = "arxiv"
    base_url = "https://export.arxiv.org/api/query"

    async def search(
        self,
        query: str,
        *,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        max_results: int = 10,
    ) -> List[AcademicPaperDTO]:
        search_query = f"all:{query}"
        params = {
            "search_query": search_query,
            "start": 0,
            "max_results": min(max(max_results, 1), 25),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        headers = {"User-Agent": "ResearchPilotAI/1.0 (academic-literature-review)"}
        async with httpx.AsyncClient(
            timeout=max(settings.academic_request_timeout_seconds, 30), follow_redirects=True
        ) as client:
            resp = await client.get(self.base_url, params=params, headers=headers)
            resp.raise_for_status()
            xml_text = resp.text

        root = ET.fromstring(xml_text)
        results: List[AcademicPaperDTO] = []

        for entry in root.findall("atom:entry", ATOM_NS):
            raw_title = entry.findtext("atom:title", default="", namespaces=ATOM_NS)
            title = re.sub(r"\s+", " ", raw_title).strip()
            if not title:
                continue

            published = entry.findtext("atom:published", default="", namespaces=ATOM_NS)
            year: Optional[int] = None
            if len(published) >= 4 and published[:4].isdigit():
                year = int(published[:4])

            if year_from and year and year < year_from:
                continue
            if year_to and year and year > year_to:
                continue

            raw_summary = entry.findtext("atom:summary", default="", namespaces=ATOM_NS)
            abstract = re.sub(r"\s+", " ", raw_summary).strip() or None

            authors: List[Dict[str, Optional[str]]] = []
            for author_el in entry.findall("atom:author", ATOM_NS)[:25]:
                name = (author_el.findtext("atom:name", default="", namespaces=ATOM_NS) or "").strip()
                if name:
                    authors.append({"name": name, "affiliation": None, "orcid": None})

            entry_id = (entry.findtext("atom:id", default="", namespaces=ATOM_NS) or "").strip()
            arxiv_id = entry_id.split("/abs/")[-1] if "/abs/" in entry_id else None

            pdf_url = None
            source_url = entry_id or None
            for link_el in entry.findall("atom:link", ATOM_NS):
                if link_el.attrib.get("title") == "pdf" or link_el.attrib.get("type") == "application/pdf":
                    pdf_url = link_el.attrib.get("href")
                    break

            doi_el = entry.find("arxiv:doi", ATOM_NS)
            doi = doi_el.text.strip().lower() if doi_el is not None and doi_el.text else None

            categories = [
                cat.attrib.get("term")
                for cat in entry.findall("atom:category", ATOM_NS)
                if cat.attrib.get("term")
            ][:6]

            results.append(
                AcademicPaperDTO(
                    title=title,
                    source=self.source_name,
                    authors=authors,
                    abstract=abstract,
                    publication_year=year,
                    doi=doi,
                    arxiv_id=arxiv_id,
                    venue="arXiv preprint",
                    source_url=source_url,
                    pdf_url=pdf_url,
                    is_open_access=True,  # arXiv preprints are open access
                    citation_count=None,
                    keywords=categories,
                    raw_metadata={"published": published, "categories": categories},
                )
            )
        return results
