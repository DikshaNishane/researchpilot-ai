from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class AcademicPaperDTO:
    title: str
    source: str
    authors: List[Dict[str, Optional[str]]] = field(default_factory=list)
    abstract: Optional[str] = None
    publication_year: Optional[int] = None
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    venue: Optional[str] = None
    source_url: Optional[str] = None
    pdf_url: Optional[str] = None
    is_open_access: Optional[bool] = None
    citation_count: Optional[int] = None
    keywords: List[str] = field(default_factory=list)
    raw_metadata: Dict = field(default_factory=dict)


class AcademicSourceAdapter(ABC):
    """Provider-independent interface for academic metadata search adapters."""

    source_name: str

    @abstractmethod
    async def search(
        self,
        query: str,
        *,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        max_results: int = 10,
    ) -> List[AcademicPaperDTO]:
        raise NotImplementedError
