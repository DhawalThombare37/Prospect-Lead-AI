"""Lead, note, and pagination schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.lead import LeadStatus


class LeadNoteOut(BaseModel):
    """Serialized note attached to a lead."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    note: str
    created_at: datetime


class LeadOut(BaseModel):
    """Lead summary for table view."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    search_job_id: Optional[int] = None
    full_name: str
    job_title: Optional[str] = None
    company: Optional[str] = None
    company_size: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company_summary: Optional[str] = None
    score: int
    score_reason: Optional[str] = None
    outreach_opener: Optional[str] = None
    source: str
    status: LeadStatus
    created_at: datetime


class LeadDetailOut(LeadOut):
    """Lead detail including notes."""

    notes: List[LeadNoteOut] = Field(default_factory=list)
    fit_analysis: Optional[str] = None
    conversation_angle: Optional[str] = None


class LeadListResponse(BaseModel):
    """Paginated leads list response."""

    items: List[LeadOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class LeadUpdateRequest(BaseModel):
    """Update a lead's workflow status."""

    status: LeadStatus


class LeadBulkStatusUpdate(BaseModel):
    """Bulk update status for multiple leads."""

    lead_ids: List[int] = Field(min_length=1)
    status: LeadStatus


class LeadBulkDeleteRequest(BaseModel):
    """Permanently delete selected leads belonging to the current user."""

    lead_ids: List[int] = Field(min_length=1)


class NoteCreateRequest(BaseModel):
    """Create a note on a lead."""

    note: str = Field(min_length=1, max_length=2000)
