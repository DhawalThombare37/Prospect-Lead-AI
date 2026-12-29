"""Search filter, query parsing, and search job schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.search_job import SearchJobStatus


class SearchFilters(BaseModel):
    """Structured lead search filters extracted from natural language."""

    job_titles: List[str] = Field(default_factory=list)
    seniority: List[str] = Field(default_factory=list)
    industries: List[str] = Field(default_factory=list)
    company_size_min: Optional[int] = Field(default=None, ge=1)
    company_size_max: Optional[int] = Field(default=None, ge=1)
    locations: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    exclude_keywords: List[str] = Field(default_factory=list)
    limit: int = Field(default=25, ge=1, le=200)

    @model_validator(mode="after")
    def validate_company_size_range(self) -> "SearchFilters":
        """Ensure company_size_min <= company_size_max when both are set."""
        if (
            self.company_size_min is not None
            and self.company_size_max is not None
            and self.company_size_min > self.company_size_max
        ):
            self.company_size_min, self.company_size_max = (
                self.company_size_max,
                self.company_size_min,
            )
        return self


class QueryParseRequest(BaseModel):
    """Request to preview parsed filters before launching a search job."""

    query: str = Field(min_length=2, max_length=1000)
    limit: int = Field(default=25, ge=1, le=200)


class QueryParseResponse(BaseModel):
    """Result of Query Understanding step including optional clarifying questions."""

    filters: SearchFilters
    is_ambiguous: bool = False
    clarifying_questions: List[str] = Field(default_factory=list)


class SearchJobCreateRequest(BaseModel):
    """Payload to start a background lead generation search."""

    query: str = Field(min_length=2, max_length=1000)
    offer_context: Optional[str] = Field(default=None, max_length=500)
    provider: str = Field(default="github", min_length=1, max_length=64)
    limit: int = Field(default=25, ge=1, le=200)
    parsed_filters: Optional[SearchFilters] = None
    enrich: bool = True


class SearchJobOut(BaseModel):
    """Serialized search job status and progress."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    raw_query: str
    parsed_filters: Optional[SearchFilters] = None
    provider: str
    status: SearchJobStatus
    progress_pct: int
    current_step: str
    total_found: int
    clarifying_questions: Optional[List[str]] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
