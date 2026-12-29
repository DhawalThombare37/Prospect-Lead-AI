"""Abstract base class and DTO for compliant B2B lead source providers."""

from abc import ABC, abstractmethod
from typing import List, Optional

from pydantic import BaseModel

from app.schemas.search import SearchFilters


class RawLead(BaseModel):
    """Normalized lead payload returned by any LeadSourceProvider."""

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
    profile_context: Optional[str] = None
    source: str


class ProviderRateLimitError(Exception):
    """Raised when an upstream provider signals HTTP 429 rate limiting."""


class ProviderConfigurationError(Exception):
    """Raised when a provider requires credentials that are not configured."""


class LeadSourceProvider(ABC):
    """Abstract base class for all compliant lead data providers."""

    name: str = "base"
    display_name: str = "Base Provider"
    description: str = ""
    requires_api_key: bool = False
    is_free: bool = True

    def __init__(self, api_key: Optional[str] = None) -> None:
        self.api_key = api_key

    def is_configured(self) -> bool:
        """Return True if the provider has everything needed to execute searches."""
        if not self.requires_api_key:
            return True
        return bool(self.api_key and self.api_key.strip())

    @abstractmethod
    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> List[RawLead]:
        """Search for business leads matching structured filters."""
