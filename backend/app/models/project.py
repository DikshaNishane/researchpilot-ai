from datetime import datetime
from typing import List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, new_id


class ResearchProject(Base, TimestampMixin):
    __tablename__ = "research_projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    domain: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    year_from: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    year_to: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    keywords: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    inclusion_criteria: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    human_approved: Mapped[bool] = mapped_column(default=False, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    owner = relationship("User", back_populates="projects")
    topics = relationship("ResearchTopic", back_populates="project", cascade="all, delete-orphan")
    project_papers = relationship("ProjectPaper", back_populates="project", cascade="all, delete-orphan")
    search_histories = relationship("SearchHistory", back_populates="project", cascade="all, delete-orphan")
    sessions = relationship("ResearchSession", back_populates="project", cascade="all, delete-orphan")
    workflow_runs = relationship("AgentWorkflowRun", back_populates="project", cascade="all, delete-orphan")
    comparisons = relationship("PaperComparison", back_populates="project", cascade="all, delete-orphan")
    gaps = relationship("ResearchGapSuggestion", back_populates="project", cascade="all, delete-orphan")
    reviews = relationship("LiteratureReview", back_populates="project", cascade="all, delete-orphan")
    reports = relationship("GeneratedReport", back_populates="project", cascade="all, delete-orphan")


class ResearchTopic(Base, TimestampMixin):
    __tablename__ = "research_topics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    raw_topic: Mapped[str] = mapped_column(Text, nullable=False)
    refined_scope: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    objectives: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    expanded_keywords: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    search_queries: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    research_questions: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    project = relationship("ResearchProject", back_populates="topics")


class SearchHistory(Base, TimestampMixin):
    __tablename__ = "search_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    query: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    year_from: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    year_to: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    results_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    source_errors: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    project = relationship("ResearchProject", back_populates="search_histories")
    results = relationship("SearchResult", back_populates="search_history", cascade="all, delete-orphan")


class SearchResult(Base, TimestampMixin):
    """Links each reproducible search query snapshot to the exact ranked papers returned."""
    __tablename__ = "search_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    search_history_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("search_history.id", ondelete="CASCADE"), index=True, nullable=False
    )
    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_name: Mapped[str] = mapped_column(String(60), nullable=False)
    rank_position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    search_history = relationship("SearchHistory", back_populates="results")

    __table_args__ = (UniqueConstraint("search_history_id", "paper_id", name="uq_search_result_paper"),)
