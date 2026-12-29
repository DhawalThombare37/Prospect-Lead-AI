"""Settings schemas for providers, encrypted API keys, and suppression list."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProviderInfoOut(BaseModel):
    """Metadata describing a registered lead source provider."""

    name: str
    display_name: str
    description: str
    requires_api_key: bool
    is_free: bool
    configured: bool


class ProviderKeyUpsertRequest(BaseModel):
    """Store or update an encrypted API key for a provider."""

    provider_name: str = Field(min_length=1, max_length=64)
    api_key: str = Field(min_length=1, max_length=512)


class ProviderKeyOut(BaseModel):
    """Masked representation of a stored provider API key."""

    provider_name: str
    masked_key: str
    updated_at: datetime


class SuppressionCreateRequest(BaseModel):
    """Add an email or profile URL to the GDPR/DPDP suppression list."""

    email: Optional[str] = Field(default=None, max_length=255)
    linkedin_url: Optional[str] = Field(default=None, max_length=512)

    @model_validator(mode="after")
    def require_at_least_one_identifier(self) -> "SuppressionCreateRequest":
        if not (self.email and self.email.strip()) and not (
            self.linkedin_url and self.linkedin_url.strip()
        ):
            raise ValueError("Provide at least an email or a profile/LinkedIn URL.")
        if self.email:
            self.email = self.email.strip().lower()
        if self.linkedin_url:
            self.linkedin_url = self.linkedin_url.strip().rstrip("/").lower()
        return self


class SuppressionOut(BaseModel):
    """Serialized suppression list entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: Optional[str] = None
    linkedin_url: Optional[str] = None
    created_at: datetime
