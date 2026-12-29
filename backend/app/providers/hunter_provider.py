"""Hunter.io company discovery and public professional email provider."""

import os
from typing import Any

import httpx

from app.config import get_settings
from app.providers.base import (
    LeadSourceProvider,
    ProviderConfigurationError,
    ProviderRateLimitError,
    RawLead,
)
from app.providers.registry import register_provider
from app.schemas.search import SearchFilters

_API_BASE = "https://api.hunter.io/v2"
_HEADCOUNT_RANGES = [
    ("1-10", 1, 10),
    ("11-50", 11, 50),
    ("51-200", 51, 200),
    ("201-500", 201, 500),
    ("501-1000", 501, 1000),
    ("1001-5000", 1001, 5000),
    ("5001-10000", 5001, 10000),
    ("10001+", 10001, None),
]
_COUNTRY_CODES = {
    "australia": "AU",
    "canada": "CA",
    "france": "FR",
    "germany": "DE",
    "india": "IN",
    "ireland": "IE",
    "singapore": "SG",
    "united kingdom": "GB",
    "uk": "GB",
    "united states": "US",
    "usa": "US",
    "us": "US",
}
_CITY_COUNTRIES = {
    "bengaluru": "IN",
    "bangalore": "IN",
    "delhi": "IN",
    "hyderabad": "IN",
    "mumbai": "IN",
    "pune": "IN",
    "london": "GB",
    "toronto": "CA",
    "sydney": "AU",
}


def _headcount_ranges(filters: SearchFilters) -> list[str]:
    if filters.company_size_min is None and filters.company_size_max is None:
        return []
    minimum = filters.company_size_min or 1
    maximum = filters.company_size_max
    return [
        label
        for label, lower, upper in _HEADCOUNT_RANGES
        if (maximum is None or lower <= maximum) and (upper is None or upper >= minimum)
    ]


def _location_filter(location: str) -> dict[str, Any] | None:
    parts = [part.strip() for part in location.split(",") if part.strip()]
    if not parts:
        return None

    country_name = parts[-1].lower()
    country = _COUNTRY_CODES.get(country_name)
    if not country and len(country_name) == 2:
        country = country_name.upper()
    inferred_city_country = _CITY_COUNTRIES.get(parts[0].lower()) if len(parts) == 1 else None
    if not country and inferred_city_country:
        country = inferred_city_country
    if not country:
        return None

    location_filter: dict[str, str] = {"country": country}
    city = parts[0]
    if (len(parts) > 1 or inferred_city_country) and country != "US":
        location_filter["city"] = city
    return location_filter


def _discover_payload(filters: SearchFilters) -> dict[str, Any]:
    payload: dict[str, Any] = {"limit": min(100, max(10, filters.limit))}
    keywords = list(dict.fromkeys(filters.keywords + filters.industries))
    if keywords or filters.exclude_keywords:
        payload["keywords"] = {}
        if keywords:
            payload["keywords"]["include"] = keywords
        if filters.exclude_keywords:
            payload["keywords"]["exclude"] = filters.exclude_keywords
    headcount = _headcount_ranges(filters)
    if headcount:
        payload["headcount"] = headcount
    locations = [
        location_filter
        for location in filters.locations
        if (location_filter := _location_filter(location)) is not None
    ]
    if locations:
        payload["headquarters_location"] = {"include": locations}
    if len(payload) == 1:
        raise ValueError(
            "Hunter needs company context such as an industry, keyword, company size, "
            "or recognized country/location filter, in addition to job titles."
        )
    return payload


@register_provider
class HunterProvider(LeadSourceProvider):
    """Discover companies for free and find sourced, personal emails using Hunter credits."""

    name = "hunter"
    display_name = "Hunter.io (API Key; free credits may apply)"
    description = (
        "Discovers matching companies for free, then finds publicly sourced personal "
        "emails; email lookups use your Hunter account credits."
    )
    requires_api_key = True
    is_free = False

    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(
            api_key=api_key or get_settings().hunter_api_key or os.getenv("HUNTER_API_KEY")
        )
        self._filters_key: str | None = None
        self._companies: list[dict[str, Any]] = []
        self._leads: list[RawLead] = []
        self._next_company = 0

    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> list[RawLead]:
        if not self.is_configured():
            raise ProviderConfigurationError("Hunter requires an API key.")
        if page < 1 or page_size < 1:
            return []

        filters_key = filters.model_dump_json()
        if filters_key != self._filters_key:
            companies = await self._discover_companies(filters)
            self._filters_key = filters_key
            self._companies = companies
            self._leads = []
            self._next_company = 0

        target = min(filters.limit, page * page_size)
        await self._load_leads_until(filters, target)
        start = (page - 1) * page_size
        return self._leads[start:target]

    async def _discover_companies(self, filters: SearchFilters) -> list[dict[str, Any]]:
        payload = _discover_payload(filters)
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                f"{_API_BASE}/discover/people",
                headers={"X-API-KEY": self.api_key or ""},
                json=payload,
            )
            if response.status_code == 429:
                raise ProviderRateLimitError("Hunter API credit or rate limit reached.")
            response.raise_for_status()
            return response.json().get("data", [])

    async def _load_leads_until(self, filters: SearchFilters, target: int) -> None:
        headers = {"X-API-KEY": self.api_key or ""}
        async with httpx.AsyncClient(timeout=20.0) as client:
            while len(self._leads) < target and self._next_company < len(self._companies):
                company = self._companies[self._next_company]
                domain = company.get("domain")
                if not domain:
                    self._next_company += 1
                    continue

                remaining = min(10, target - len(self._leads))
                params: dict[str, Any] = {
                    "domain": domain,
                    "limit": remaining,
                    "provenance": "found",
                    "type": "personal",
                }
                if filters.job_titles:
                    params["job_titles"] = ",".join(filters.job_titles)

                response = await client.get(
                    f"{_API_BASE}/domain-search",
                    params=params,
                    headers=headers,
                )
                if response.status_code == 429:
                    raise ProviderRateLimitError("Hunter API credit or rate limit reached.")
                response.raise_for_status()
                people = response.json().get("data", {}).get("emails", [])
                self._next_company += 1
                for person in people:
                    email = person.get("value")
                    if not email:
                        continue
                    full_name = " ".join(
                        part
                        for part in (person.get("first_name"), person.get("last_name"))
                        if part
                    )
                    self._leads.append(
                        RawLead(
                            full_name=full_name or email,
                            job_title=person.get("position"),
                            company=company.get("organization"),
                            industry=company.get("industry")
                            or (filters.industries[0] if filters.industries else None),
                            location=", ".join(
                                part
                                for part in (company.get("city"), company.get("country"))
                                if part
                            )
                            or None,
                            linkedin_url=person.get("linkedin"),
                            email=email,
                            phone=person.get("phone_number"),
                            company_summary=company.get("description"),
                            source=self.name,
                        )
                    )
