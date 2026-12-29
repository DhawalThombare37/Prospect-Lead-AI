"""People Data Labs REST API provider adapter (requires PDL_API_KEY)."""

import os
from typing import Any, Dict, List

import httpx

from app.providers.base import LeadSourceProvider, ProviderRateLimitError, RawLead
from app.providers.registry import register_provider
from app.schemas.search import SearchFilters


@register_provider
class PeopleDataLabsProvider(LeadSourceProvider):
    """People Data Labs Person Search API adapter (optional key from env or Settings)."""

    name = "pdl"
    display_name = "People Data Labs (API Key Required)"
    description = (
        "People Data Labs Person Search REST API. Requires a PDL API key in Settings or .env."
    )
    requires_api_key = True
    is_free = False

    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(api_key=api_key or os.getenv("PDL_API_KEY"))

    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> List[RawLead]:
        must_clauses: List[Dict[str, Any]] = []
        if filters.job_titles:
            must_clauses.append({"terms": {"job_title": [t.lower() for t in filters.job_titles]}})
        if filters.locations:
            must_clauses.append(
                {"terms": {"location_name": [l.lower() for l in filters.locations]}}
            )
        if filters.industries:
            must_clauses.append(
                {"terms": {"job_company_industry": [i.lower() for i in filters.industries]}}
            )

        body = {
            "query": {"bool": {"must": must_clauses or [{"match_all": {}}]}},
            "size": min(page_size, 25),
            "from": (page - 1) * min(page_size, 25),
        }
        headers = {"X-Api-Key": self.api_key or "", "Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.peopledatalabs.com/v5/person/search",
                json=body,
                headers=headers,
            )
            if resp.status_code == 429:
                raise ProviderRateLimitError("PDL API rate limit reached")
            resp.raise_for_status()
            records = resp.json().get("data", [])

        leads: List[RawLead] = []
        for rec in records:
            leads.append(
                RawLead(
                    full_name=rec.get("full_name") or "Unknown",
                    job_title=rec.get("job_title"),
                    company=rec.get("job_company_name"),
                    company_size=rec.get("job_company_size"),
                    industry=rec.get("job_company_industry"),
                    location=rec.get("location_name"),
                    linkedin_url=rec.get("linkedin_url"),
                    email=rec.get("work_email"),
                    source=self.name,
                )
            )
        return leads
