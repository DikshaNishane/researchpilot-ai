from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class WorkflowStartRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=600)
    domain: Optional[str] = Field(default=None, max_length=120)
    keywords: List[str] = Field(default_factory=list)
    sources: List[str] = Field(default_factory=lambda: ["openalex", "crossref", "arxiv"])
    year_from: Optional[int] = Field(default=None, ge=1900, le=2100)
    year_to: Optional[int] = Field(default=None, ge=1900, le=2100)
    inclusion_criteria: Optional[str] = Field(default=None, max_length=1500)
    max_per_source: int = Field(default=8, ge=1, le=25)
    use_existing_papers: bool = True


class AgentStepResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    agent_name: str
    step_order: int
    status: str
    summary: Optional[str] = None
    output_json: Dict[str, Any] = Field(default_factory=dict)
    tokens_used: int
    duration_ms: int
    retry_count: int = 0
    model_provider: Optional[str] = None
    model_identifier: Optional[str] = None
    human_approval_status: str = "not_required"
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    error_message: Optional[str] = None


class WorkflowRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    status: str
    current_stage: Optional[str] = None
    llm_provider_used: Optional[str] = None
    llm_model_used: Optional[str] = None
    total_tokens_used: int
    input_payload: Dict[str, Any] = Field(default_factory=dict)
    output_summary: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    human_approved: bool
    approved_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    steps: List[AgentStepResponse] = Field(default_factory=list)
    created_at: datetime


class ComparisonCreateRequest(BaseModel):
    project_id: str
    paper_ids: List[str] = Field(min_length=2, max_length=12)
    title: Optional[str] = None
    use_llm: bool = True


class ComparisonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: str
    paper_ids: List[str]
    criteria: List[str]
    matrix_rows: List[Dict[str, Any]]
    synthesis_notes: Optional[str] = None
    generated_by: Optional[str] = None
    created_at: datetime


class EvidenceItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    paper_id: str
    chunk_id: Optional[str] = None
    claim_text: str
    excerpt: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    source_url: Optional[str] = None
    support_label: str
    similarity_score: Optional[float] = None


class GapResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: str
    category: str
    explanation: str
    existing_methods: Optional[str] = None
    literature_limitations: Optional[str] = None
    contradicting_evidence: Optional[str] = None
    proposed_direction: Optional[str] = None
    supporting_paper_ids: List[str] = Field(default_factory=list)
    confidence_level: str
    evidence_coverage_score: float
    coverage_caveat: str
    review_status: str
    user_notes: Optional[str] = None
    generated_by: Optional[str] = None
    evidence_records: List[EvidenceItemResponse] = Field(default_factory=list)
    created_at: datetime


class GapUpdateRequest(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    explanation: Optional[str] = None
    proposed_direction: Optional[str] = None
    review_status: Optional[str] = None
    user_notes: Optional[str] = None


class GapAnalyzeRequest(BaseModel):
    project_id: str
    focus_area: Optional[str] = None


class CitationVerifyRequest(BaseModel):
    project_id: str
    paper_id: str
    claim_text: Optional[str] = None
    check_accessibility: bool = False


class CitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    paper_id: str
    claim_text: Optional[str] = None
    evidence_excerpt: Optional[str] = None
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    ieee_formatted: Optional[str] = None
    apa_formatted: Optional[str] = None
    bibtex_formatted: Optional[str] = None
    ris_formatted: Optional[str] = None
    verification_status: str
    metadata_verified: bool = False
    source_accessible: Optional[bool] = None
    http_status_code: Optional[int] = None
    last_checked_at: Optional[datetime] = None
    verification_notes: Optional[str] = None
    overlap_score: Optional[float] = None
    created_at: datetime


class ReviewSection(BaseModel):
    id: str
    heading: str
    content: str
    cited_paper_ids: List[str] = Field(default_factory=list)


class ReviewGenerateRequest(BaseModel):
    project_id: str
    title: Optional[str] = None
    citation_style: str = "APA"


class ReviewUpdateRequest(BaseModel):
    title: Optional[str] = None
    sections: Optional[List[ReviewSection]] = None
    research_questions: Optional[List[str]] = None
    research_objectives: Optional[List[str]] = None
    citation_style: Optional[str] = None
    human_approved: Optional[bool] = None
    version_note: Optional[str] = None


class RegenerateParagraphRequest(BaseModel):
    section_id: str
    instruction: str = Field(min_length=3, max_length=600)
    selected_text: str = Field(min_length=10, max_length=4000)


class ReviewVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version_number: int
    note: Optional[str] = None
    sections_snapshot: List[Dict[str, Any]]
    created_at: datetime


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: str
    sections: List[Dict[str, Any]]
    research_questions: List[str]
    research_objectives: List[str]
    quality_notes: List[str]
    citation_style: str
    version_number: int
    human_approved: bool
    versions: List[ReviewVersionResponse] = Field(default_factory=list)
    updated_at: datetime


class ExportRequest(BaseModel):
    project_id: str
    report_type: str = Field(default="literature_review")  # literature_review, comparison_matrix, research_gaps, questions_objectives
    export_format: str = Field(default="pdf")  # pdf, docx, bibtex, ris, csv
    human_approved: bool = False


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    report_type: str
    export_format: str
    title: str
    file_size_bytes: int
    human_approved: bool
    created_at: datetime


class FeedbackCreateRequest(BaseModel):
    project_id: Optional[str] = None
    target_type: str
    target_id: str
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=1500)


class AnalyticsResponse(BaseModel):
    project_id: Optional[str] = None
    total_papers: int
    full_text_papers: int
    metadata_only_papers: int
    open_access_papers: int
    papers_by_year: List[Dict[str, Any]]
    source_distribution: List[Dict[str, Any]]
    reading_status_distribution: List[Dict[str, Any]]
    screening_status_distribution: List[Dict[str, Any]]
    top_keywords: List[Dict[str, Any]]
    gap_category_distribution: List[Dict[str, Any]]
    methods_distribution: List[Dict[str, Any]]
    trend_timeline: List[Dict[str, Any]]
