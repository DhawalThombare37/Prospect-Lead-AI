"""Apollo.io People Search API provider adapter."""

from typing import Any

import httpx

from app.providers.base import (
    LeadSourceProvider,
    ProviderConfigurationError,
    ProviderRateLimitError,
    RawLead,
)
from app.providers.registry import register_provider
from app.schemas.search import SearchFilters

_API_URL = "https://api.apollo.io/api/v1/mixed_people/api_search"


@register_provider
class ApolloProvider(LeadSourceProvider):
    """Apollo People Search REST API adapter."""

    name = "apollo"
    display_name = "Apollo.io (API Key Required)"
    description = (
        "Searches Apollo prospects with no search-credit charge. Requires an eligible "
        "Apollo API key; last names are masked and email/phone details are not returned."
    )
    requires_api_key = True
    is_free = False

    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(api_key=api_key)

    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> list[RawLead]:
        if filters.exclude_keywords:
            raise ValueError(
                "Apollo People Search does not support excluded keywords. "
                "Remove them from the filters to search with Apollo."
            )

        params: dict[str, Any] = {
            "page": page,
            "per_page": min(page_size, 100),
        }
        if filters.job_titles:
            params["person_titles[]"] = filters.job_titles
        if filters.seniority:
            params["person_seniorities[]"] = [
                value.strip().lower().replace("-", "_").replace(" ", "_")
                for value in filters.seniority
            ]
        if filters.locations:
            params["person_locations[]"] = filters.locations
        if filters.industries:
            params["organization_industries[]"] = [
                value.strip().lower() for value in filters.industries
            ]
        if filters.keywords:
            params["q_keywords"] = " ".join(filters.keywords)

        if filters.company_size_min or filters.company_size_max:
            lo = filters.company_size_min or 1
            hi = filters.company_size_max or 1_000_000
            params["organization_num_employees_ranges[]"] = [f"{lo},{hi}"]

        if not any(
            key.endswith("[]") or key == "q_keywords"
            for key in params
        ):
            raise ValueError(
                "Apollo requires at least one job title, seniority, location, industry, "
                "keyword, or company-size filter."
            )

        headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "X-Api-Key": self.api_key or "",
        }

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                _API_URL,
                params=params,
                headers=headers,
            )
            if resp.status_code == 429:
                raise ProviderRateLimitError("Apollo API rate limit reached")
            if resp.status_code in {401, 403}:
                try:
                    error_body = resp.json()
                except ValueError:
                    error_body = {}
                details = (
                    error_body.get("error_details")
                    if isinstance(error_body, dict)
                    else None
                )
                message = (
                    details.get("message")
                    if isinstance(details, dict)
                    else None
                ) or (
                    error_body.get("error")
                    if isinstance(error_body, dict)
                    else None
                )
                raise ProviderConfigurationError(
                    f"Apollo API access denied: {message or 'check the API key and plan access.'}"
                )
            resp.raise_for_status()
            people = resp.json().get("people") or []

        leads: list[RawLead] = []
        for p in people:
            org = p.get("organization") or {}
            loc_parts = [p.get("city"), p.get("state"), p.get("country")]
            full_name = " ".join(
                part
                for part in (p.get("first_name"), p.get("last_name_obfuscated"))
                if part
            )
            leads.append(
                RawLead(
                    full_name=full_name or "Unknown",
                    job_title=p.get("title"),
                    company=org.get("name"),
                    company_size=str(org.get("estimated_num_employees"))
                    if org.get("estimated_num_employees")
                    else None,
                    industry=org.get("industry"),
                    location=", ".join([x for x in loc_parts if x]) or None,
                    linkedin_url=p.get("linkedin_url"),
                    email=p.get("email"),
                    phone=p.get("phone_number"),
                    company_summary=org.get("short_description"),
                    source=self.name,
                )
            )
        return leads
