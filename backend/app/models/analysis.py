from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, new_id


class ResearchSession(Base, TimestampMixin):
    __tablename__ = "research_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="created", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    project = relationship("ResearchProject", back_populates="sessions")
    runs = relationship("AgentWorkflowRun", back_populates="session", cascade="all, delete-orphan")


class AgentWorkflowRun(Base, TimestampMixin):
    __tablename__ = "agent_workflow_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("research_sessions.id", ondelete="SET NULL"), nullable=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(40), default="queued", nullable=False)  # queued, running, awaiting_approval, completed, partial, failed
    current_stage: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    llm_provider_used: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    llm_model_used: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    total_tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    input_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    output_summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    human_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    project = relationship("ResearchProject", back_populates="workflow_runs")
    session = relationship("ResearchSession", back_populates="runs")
    steps = relationship("AgentStepLog", back_populates="run", cascade="all, delete-orphan", order_by="AgentStepLog.step_order")


class AgentStepLog(Base, TimestampMixin):
    __tablename__ = "agent_step_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    run_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agent_workflow_runs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    step_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)  # pending, running, completed, skipped, failed
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    model_provider: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    model_identifier: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    input_metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    human_approval_status: Mapped[str] = mapped_column(String(30), default="not_required", nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    run = relationship("AgentWorkflowRun", back_populates="steps")


class ResearchSummary(Base, TimestampMixin):
    __tablename__ = "research_summaries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    methodology: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    datasets: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    models_used: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    key_findings: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    limitations: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    contributions: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    future_work: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    evidence_basis: Mapped[str] = mapped_column(String(40), default="metadata_abstract", nullable=False)  # metadata_abstract | full_text
    generated_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    paper = relationship("Paper", back_populates="summaries")


class PaperComparison(Base, TimestampMixin):
    __tablename__ = "paper_comparisons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    paper_ids: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    criteria: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    matrix_rows: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    synthesis_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    generated_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    project = relationship("ResearchProject", back_populates="comparisons")


class ResearchGapSuggestion(Base, TimestampMixin):
    __tablename__ = "research_gap_suggestions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(280), nullable=False)
    category: Mapped[str] = mapped_column(String(60), index=True, nullable=False)  # methodological, empirical, theoretical, contextual, evaluation
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    existing_methods: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    literature_limitations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    contradicting_evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    proposed_direction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    supporting_paper_ids: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)  # low, medium, high
    evidence_coverage_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    coverage_caveat: Mapped[str] = mapped_column(
        Text,
        default="AI-suggested gap based only on retrieved sources, date range, and available text; not a proven novel discovery.",
        nullable=False,
    )
    review_status: Mapped[str] = mapped_column(String(40), default="suggested", nullable=False)  # suggested, approved, rejected, edited
    user_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    generated_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    project = relationship("ResearchProject", back_populates="gaps")
    evidence_records = relationship("EvidenceRecord", back_populates="gap", cascade="all, delete-orphan")


class EvidenceRecord(Base, TimestampMixin):
    __tablename__ = "evidence_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    chunk_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("document_chunks.id", ondelete="SET NULL"), nullable=True
    )
    gap_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("research_gap_suggestions.id", ondelete="CASCADE"), index=True, nullable=True
    )
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    section_title: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    support_label: Mapped[str] = mapped_column(String(40), default="supporting", nullable=False)  # supporting, contradicting, partial, unverified
    similarity_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    gap = relationship("ResearchGapSuggestion", back_populates="evidence_records")


class Citation(Base, TimestampMixin):
    __tablename__ = "citations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    claim_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_excerpt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    section_title: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    ieee_formatted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    apa_formatted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bibtex_formatted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ris_formatted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # 6-state taxonomy: metadata_verified | source_accessible | claim_supported | claim_partially_supported | claim_unsupported | verification_unavailable
    verification_status: Mapped[str] = mapped_column(String(40), default="verification_unavailable", nullable=False)
    metadata_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_accessible: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    http_status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    overlap_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    paper = relationship("Paper", back_populates="citations")


class LiteratureReview(Base, TimestampMixin):
    __tablename__ = "literature_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(280), nullable=False)
    sections: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # [{id, heading, content, cited_paper_ids}]
    research_questions: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    research_objectives: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    quality_notes: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    citation_style: Mapped[str] = mapped_column(String(20), default="APA", nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    human_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    project = relationship("ResearchProject", back_populates="reviews")
    versions = relationship("ReviewVersion", back_populates="review", cascade="all, delete-orphan", order_by="ReviewVersion.version_number.desc()")


class ReviewVersion(Base, TimestampMixin):
    __tablename__ = "review_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("literature_reviews.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    sections_snapshot: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    review = relationship("LiteratureReview", back_populates="versions")


class GeneratedReport(Base, TimestampMixin):
    __tablename__ = "generated_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    report_type: Mapped[str] = mapped_column(String(60), nullable=False)  # literature_review, comparison_matrix, research_gaps, questions_objectives
    export_format: Mapped[str] = mapped_column(String(20), nullable=False)  # pdf, docx, bibtex, ris, csv
    title: Mapped[str] = mapped_column(String(280), nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    human_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    project = relationship("ResearchProject", back_populates="reports")
