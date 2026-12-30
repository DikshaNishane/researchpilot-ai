from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class PaperAuthorSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    affiliation: Optional[str] = None
    orcid: Optional[str] = None
    position: int = 0


class PaperSummaryBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    objective: Optional[str] = None
    methodology: Optional[str] = None
    datasets: List[str] = Field(default_factory=list)
    models_used: List[str] = Field(default_factory=list)
    key_findings: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    contributions: List[str] = Field(default_factory=list)
    future_work: List[str] = Field(default_factory=list)
    evidence_basis: str
    generated_by: Optional[str] = None
    updated_at: datetime


class ExtractedSectionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    section_title: str
    content: str
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    order_index: int


class DocumentBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    file_size_bytes: int
    page_count: int
    word_count: int
    extraction_status: str
    extraction_error: Optional[str] = None
    detected_tables_count: int
    needs_ocr: bool
    created_at: datetime


class PaperResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    abstract: Optional[str] = None
    publication_year: Optional[int] = None
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    venue: Optional[str] = None
    source: str
    source_url: Optional[str] = None
    pdf_url: Optional[str] = None
    is_open_access: Optional[bool] = None
    has_full_text: bool
    record_type: str
    citation_count: Optional[int] = None
    keywords: List[str] = Field(default_factory=list)
    authors: List[PaperAuthorSchema] = Field(default_factory=list)
    reading_status: Optional[str] = None
    screening_status: Optional[str] = None
    screening_reason: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    relevance_score: Optional[float] = None
    project_ids: List[str] = Field(default_factory=list)
    latest_summary: Optional[PaperSummaryBrief] = None
    created_at: datetime


class PaperDetailResponse(PaperResponse):
    sections: List[ExtractedSectionSchema] = Field(default_factory=list)
    documents: List[DocumentBrief] = Field(default_factory=list)
    chunk_count: int = 0
    citation_ieee: Optional[str] = None
    citation_apa: Optional[str] = None
    citation_bibtex: Optional[str] = None
    citation_ris: Optional[str] = None
    related_papers: List[PaperResponse] = Field(default_factory=list)


class PaperSearchRequest(BaseModel):
    project_id: Optional[str] = None
    query: str = Field(min_length=2, max_length=500)
    sources: List[str] = Field(default_factory=lambda: ["openalex", "crossref", "arxiv"])
    year_from: Optional[int] = Field(default=None, ge=1900, le=2100)
    year_to: Optional[int] = Field(default=None, ge=1900, le=2100)
    max_per_source: int = Field(default=10, ge=1, le=30)
    auto_save: bool = True


class PaperSearchResponse(BaseModel):
    query: str
    total_found: int
    total_saved: int
    deduplicated_count: int
    source_counts: Dict[str, int]
    source_errors: Dict[str, str]
    papers: List[PaperResponse]


class ProjectPaperUpdate(BaseModel):
    reading_status: Optional[str] = None
    screening_status: Optional[str] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None


class AddPaperToProjectRequest(BaseModel):
    paper_id: str


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=600)
    project_id: Optional[str] = None
    paper_ids: Optional[List[str]] = None
    top_k: int = Field(default=8, ge=1, le=30)
    hybrid: bool = True


class EvidenceChunkResult(BaseModel):
    chunk_id: str
    chunk_identifier: str
    paper_id: str
    paper_title: str
    document_id: Optional[str] = None
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    source_url: Optional[str] = None
    content: str
    vector_score: float
    keyword_score: float
    combined_score: float
    embedding_provider: str


class SemanticSearchResponse(BaseModel):
    query: str
    results: List[EvidenceChunkResult]
    embedding_provider: str
    note: Optional[str] = None


class SearchHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    query: str
    sources: List[str]
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    results_count: int
    source_errors: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
