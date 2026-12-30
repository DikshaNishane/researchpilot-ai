from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, new_id


class Paper(Base, TimestampMixin):
    __tablename__ = "papers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_title: Mapped[str] = mapped_column(String(500), index=True, nullable=False)
    abstract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    publication_year: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    doi: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    arxiv_id: Mapped[Optional[str]] = mapped_column(String(120), index=True, nullable=True)
    venue: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    source: Mapped[str] = mapped_column(String(60), index=True, nullable=False)  # openalex, crossref, arxiv, upload
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pdf_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_open_access: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    has_full_text: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    record_type: Mapped[str] = mapped_column(String(40), default="metadata", nullable=False)  # metadata | full_text
    citation_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    keywords: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    raw_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    authors = relationship("PaperAuthor", back_populates="paper", cascade="all, delete-orphan", order_by="PaperAuthor.position")
    sources = relationship("PaperSource", back_populates="paper", cascade="all, delete-orphan")
    project_links = relationship("ProjectPaper", back_populates="paper", cascade="all, delete-orphan")
    documents = relationship("UploadedDocument", back_populates="paper", cascade="all, delete-orphan")
    sections = relationship("ExtractedSection", back_populates="paper", cascade="all, delete-orphan")
    chunks = relationship("DocumentChunk", back_populates="paper", cascade="all, delete-orphan")
    summaries = relationship("ResearchSummary", back_populates="paper", cascade="all, delete-orphan")
    citations = relationship("Citation", back_populates="paper", cascade="all, delete-orphan")


class PaperAuthor(Base, TimestampMixin):
    __tablename__ = "paper_authors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    affiliation: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    orcid: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    paper = relationship("Paper", back_populates="authors")


class PaperSource(Base, TimestampMixin):
    """Multi-source provenance record when a paper is retrieved from one or more academic APIs."""
    __tablename__ = "paper_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_name: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    external_id: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citation_count_snapshot: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    paper = relationship("Paper", back_populates="sources")

    __table_args__ = (UniqueConstraint("paper_id", "source_name", name="uq_paper_source_name"),)


class ProjectPaper(Base, TimestampMixin):
    __tablename__ = "project_papers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    reading_status: Mapped[str] = mapped_column(String(40), default="unread", nullable=False)  # unread, reading, reviewed
    screening_status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)  # pending, included, excluded
    screening_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tags: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    relevance_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    project = relationship("ResearchProject", back_populates="project_papers")
    paper = relationship("Paper", back_populates="project_links")

    __table_args__ = (UniqueConstraint("project_id", "paper_id", name="uq_project_paper"),)


class UploadedDocument(Base, TimestampMixin):
    __tablename__ = "uploaded_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="SET NULL"), index=True, nullable=True
    )
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(260), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(260), nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)  # pending, completed, needs_ocr, failed
    extraction_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    detected_tables_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    needs_ocr: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    paper = relationship("Paper", back_populates="documents")
    sections = relationship("ExtractedSection", back_populates="document", cascade="all, delete-orphan")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

    __table_args__ = (Index("ix_doc_owner_sha", "owner_id", "sha256_hash"),)


class ExtractedSection(Base, TimestampMixin):
    __tablename__ = "extracted_sections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("uploaded_documents.id", ondelete="CASCADE"), index=True, nullable=True
    )
    section_title: Mapped[str] = mapped_column(String(240), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    page_start: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    page_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    paper = relationship("Paper", back_populates="sections")
    document = relationship("UploadedDocument", back_populates="sections")


class DocumentChunk(Base, TimestampMixin):
    __tablename__ = "document_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("uploaded_documents.id", ondelete="CASCADE"), index=True, nullable=True
    )
    chunk_identifier: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    section_title: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_estimate: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    paper = relationship("Paper", back_populates="chunks")
    document = relationship("UploadedDocument", back_populates="chunks")
    embedding = relationship("EmbeddingRecord", back_populates="chunk", uselist=False, cascade="all, delete-orphan")


class EmbeddingRecord(Base, TimestampMixin):
    __tablename__ = "embedding_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    chunk_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("document_chunks.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(80), nullable=False)  # gemini | local-hashed-tfidf
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    dimensions: Mapped[int] = mapped_column(Integer, nullable=False)
    vector_json: Mapped[List[float]] = mapped_column(JSON, nullable=False)

    chunk = relationship("DocumentChunk", back_populates="embedding")
