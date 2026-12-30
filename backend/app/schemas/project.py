from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    description: Optional[str] = Field(default=None, max_length=2000)
    domain: Optional[str] = Field(default=None, max_length=120)
    year_from: Optional[int] = Field(default=None, ge=1900, le=2100)
    year_to: Optional[int] = Field(default=None, ge=1900, le=2100)
    keywords: List[str] = Field(default_factory=list)
    inclusion_criteria: Optional[str] = Field(default=None, max_length=2000)


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=240)
    description: Optional[str] = Field(default=None, max_length=2000)
    domain: Optional[str] = Field(default=None, max_length=120)
    status: Optional[str] = Field(default=None, max_length=40)
    year_from: Optional[int] = Field(default=None, ge=1900, le=2100)
    year_to: Optional[int] = Field(default=None, ge=1900, le=2100)
    keywords: Optional[List[str]] = None
    inclusion_criteria: Optional[str] = Field(default=None, max_length=2000)
    human_approved: Optional[bool] = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: Optional[str] = None
    domain: Optional[str] = None
    status: str
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    keywords: List[str] = Field(default_factory=list)
    inclusion_criteria: Optional[str] = None
    human_approved: bool
    paper_count: int = 0
    gap_count: int = 0
    run_count: int = 0
    created_at: datetime
    updated_at: datetime


class ActivityItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str] = None
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    message: str
    created_at: datetime


class DashboardResponse(BaseModel):
    total_projects: int
    total_papers: int
    total_sessions: int
    total_gaps: int
    active_runs: int
    llm_configured: bool
    active_llm_provider: Optional[str] = None
    recent_projects: List[ProjectResponse]
    recent_activity: List[ActivityItem]
    recent_runs: list
