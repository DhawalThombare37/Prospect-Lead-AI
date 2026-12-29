"""Prospeo people search provider adapter."""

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

_API_BASE = "https://api.prospeo.io"
_SEARCH_URL = f"{_API_BASE}/search-person"
_SUGGESTIONS_URL = f"{_API_BASE}/search-suggestions"
_SENIORITY_VALUES = {
    "founder": "Founder/Owner",
    "founder/owner": "Founder/Owner",
    "owner": "Founder/Owner",
    "c-suite": "C-Suite",
    "c suite": "C-Suite",
    "c_level": "C-Suite",
    "c-level": "C-Suite",
    "partner": "Partner",
    "vp": "Vice President",
    "vice president": "Vice President",
    "head": "Head",
    "director": "Director",
    "manager": "Manager",
    "senior": "Senior",
    "entry": "Entry",
    "intern": "Intern",
}


def _suggestion_names(payload: dict[str, Any], field: str) -> list[str]:
    suggestions = payload.get(field) or []
    return [
        item if isinstance(item, str) else item.get("name", "")
        for item in suggestions
        if isinstance(item, (str, dict))
    ]


def _text_values(values: Any, limit: int = 3) -> list[str]:
    if not isinstance(values, list):
        return []
    result = []
    for value in values:
        if isinstance(value, str) and value.strip():
            result.append(value.strip())
        elif isinstance(value, dict) and isinstance(value.get("name"), str):
            result.append(value["name"].strip())
        if len(result) == limit:
            break
    return result


def _build_profile_context(
    person: dict[str, Any], company: dict[str, Any]
) -> str | None:
    details: list[str] = []
    jobs = person.get("job_history")
    current = None
    previous = None
    if isinstance(jobs, list):
        current = next(
            (job for job in jobs if isinstance(job, dict) and job.get("current")),
            None,
        )
        if current:
            role_facts = [
                current.get("seniority"),
                ", ".join(_text_values(current.get("departments"), limit=3)),
            ]
            role_facts = [fact for fact in role_facts if fact]
            if current.get("start_year"):
                role_facts.append(f"since {current['start_year']}")
            if role_facts:
                details.append("Role: " + "/".join(role_facts))
        previous = next(
            (job for job in jobs if isinstance(job, dict) and not job.get("current")),
            None,
        )

    skills = _text_values(person.get("skills"), limit=3)
    if skills:
        details.append(f"Skills: {', '.join(skills)}")

    keywords = _text_values(company.get("keywords"), limit=3)
    if keywords:
        details.append(f"Keywords: {', '.join(keywords)}")

    technology = company.get("technology") or {}
    if isinstance(technology, dict):
        technologies = _text_values(
            technology.get("technology_names") or technology.get("technology_list"),
            limit=3,
        )
        if technologies:
            details.append(f"Tech: {', '.join(technologies)}")

    company_facts = []
    domain = company.get("domain") or company.get("website")
    if domain:
        company_facts.append(str(domain))
    revenue = company.get("revenue_range_printed")
    if revenue:
        company_facts.append(revenue)
    funding = company.get("funding") or {}
    if isinstance(funding, dict):
        funding_facts = [
            funding.get("latest_funding_stage"),
            funding.get("total_funding_printed"),
        ]
        company_facts.extend(str(value) for value in funding_facts if value)
    if company.get("founded"):
        company_facts.append(f"founded {company['founded']}")
    attributes = company.get("attributes") or {}
    if isinstance(attributes, dict) and attributes.get("is_b2b") is not None:
        company_facts.append("B2B" if attributes["is_b2b"] else "not B2B")
    if company_facts:
        details.append("Company: " + ", ".join(company_facts))

    postings = company.get("job_postings") or {}
    if isinstance(postings, dict):
        titles = _text_values(postings.get("active_titles"), limit=3)
        if titles:
            details.append(f"Open roles: {', '.join(titles)}")

    if previous and (previous.get("title") or previous.get("company_name")):
        details.append(
            "Prior: "
            + " at ".join(
                value
                for value in (previous.get("title"), previous.get("company_name"))
                if value
            )
        )

    headline = person.get("headline")
    if headline:
        details.append(f"Headline: {headline}")

    location = company.get("location") or {}
    if isinstance(location, dict):
        hq = [
            location.get("city"),
            location.get("state"),
            location.get("country"),
        ]
        hq_text = ", ".join(str(value) for value in hq if value)
        if hq_text:
            details.append(f"Company HQ: {hq_text}")

    return "; ".join(details)[:1200] or None


def _suggestions_payload(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        data = {}
    if isinstance(data, dict) and data.get("error_code") == "NO_RESULTS":
        return {}
    if response.is_error or (isinstance(data, dict) and data.get("error")):
        raise RuntimeError(_extract_api_error(response, data))
    return data if isinstance(data, dict) else {}


async def _resolve_location(client: httpx.AsyncClient, api_key: str, query: str) -> str:
    response = await client.post(
        _SUGGESTIONS_URL,
        headers={"X-KEY": api_key, "Content-Type": "application/json"},
        json={"location_search": query},
    )
    if response.status_code == 429:
        raise ProviderRateLimitError("Prospeo API rate limit reached.")
    data = _suggestions_payload(response)
    suggestions = _suggestion_names(data, "location_suggestions")
    normalized_query = query.strip().casefold()
    exact = [name for name in suggestions if name.casefold() == normalized_query]
    if len(exact) == 1:
        return exact[0]
    starts_with_query = [
        name
        for name in suggestions
        if name.casefold().startswith(f"{normalized_query},")
    ]
    if len(starts_with_query) == 1:
        return starts_with_query[0]
    if len(suggestions) == 1:
        return suggestions[0]
    raise ValueError(
        f"Prospeo could not resolve location '{query}' unambiguously. "
        "Use a more specific city, state, or country."
    )


async def _resolve_industry(
    client: httpx.AsyncClient, api_key: str, query: str
) -> str | None:
    response = await client.post(
        _SUGGESTIONS_URL,
        headers={"X-KEY": api_key, "Content-Type": "application/json"},
        json={"industry_search": query},
    )
    if response.status_code == 429:
        raise ProviderRateLimitError("Prospeo API rate limit reached.")
    data = _suggestions_payload(response)
    suggestions = _suggestion_names(data, "industry_suggestions")
    normalized_query = query.strip().casefold()
    return next(
        (name for name in suggestions if name.casefold() == normalized_query),
        None,
    )


def _normalize_company_keywords(values: list[str]) -> list[str]:
    normalized: list[str] = []
    for value in values:
        keyword = value.strip()
        if keyword.casefold() == "ai":
            keyword = "artificial intelligence"
        if len(keyword) >= 3:
            normalized.append(keyword)
    return list(dict.fromkeys(normalized))


def _build_search_filters(
    filters: SearchFilters,
    locations: list[str],
    industries: list[str],
    keyword_fallbacks: list[str],
) -> dict[str, Any]:
    payload: dict[str, Any] = {}

    if filters.job_titles:
        payload["person_job_title"] = {
            "include": filters.job_titles,
            "match_mode": "CONTAINS",
        }
    if filters.seniority:
        seniority_values = []
        for value in filters.seniority:
            normalized = value.strip().casefold().replace("_", " ")
            if normalized not in _SENIORITY_VALUES:
                raise ValueError(
                    f"Prospeo does not recognize seniority '{value}'. "
                    "Use Founder/Owner, C-Suite, Partner, Vice President, Head, "
                    "Director, Manager, Senior, Entry, or Intern."
                )
            seniority_values.append(_SENIORITY_VALUES[normalized])
        payload["person_seniority"] = {"include": seniority_values}
    if locations:
        payload["person_location_search"] = {"include": locations}
    if industries:
        payload["company_industry"] = {"include": industries}
    if filters.company_size_min is not None or filters.company_size_max is not None:
        payload["company_headcount_custom"] = {
            "min": filters.company_size_min or 1,
            "max": filters.company_size_max or 999_999,
        }

    keywords = _normalize_company_keywords(filters.keywords + keyword_fallbacks)
    exclude_keywords = _normalize_company_keywords(
        filters.exclude_keywords
    )
    if exclude_keywords and not keywords:
        raise ValueError(
            "Prospeo requires at least one included company keyword when excluding "
            "keywords. Add an included keyword or remove the exclusions."
        )
    if keywords:
        invalid_keywords = [
            keyword
            for keyword in keywords + exclude_keywords
            if not 3 <= len(keyword) <= 100
        ]
        if invalid_keywords:
            raise ValueError(
                "Prospeo company keywords must be 3 to 100 characters: "
                + ", ".join(invalid_keywords)
            )
        if len(keywords) > 20 or len(exclude_keywords) > 20:
            raise ValueError(
                "Prospeo accepts at most 20 included and 20 excluded keywords."
            )
        payload["company_keywords"] = {
            "include": keywords,
            "include_all": False,
            "search_everywhere": True,
        }
        if exclude_keywords:
            payload["company_keywords"]["exclude"] = exclude_keywords

    if not payload:
        raise ValueError(
            "Prospeo requires at least one title, seniority, location, industry, "
            "company-size, or keyword filter."
        )
    return payload


def _extract_api_error(response: httpx.Response, data: Any) -> str:
    if not isinstance(data, dict):
        return f"Prospeo API returned HTTP {response.status_code}."
    code = data.get("error_code")
    details = data.get("filter_error") or data.get("message")
    if code == "INVALID_API_KEY":
        raise ProviderConfigurationError(
            "Prospeo rejected the API key. Check PROSPEO_API_KEY in .env.local."
        )
    if code == "INSUFFICIENT_CREDITS":
        details = details or "Your Prospeo account has insufficient search credits."
    if code == "PLAN_REQUIRED":
        details = details or "One or more Prospeo search filters require a higher plan."
    return f"Prospeo API error{f' ({code})' if code else ''}: {details or 'request failed.'}"


@register_provider
class ProspeoProvider(LeadSourceProvider):
    """Prospeo People Search API adapter; search results do not reveal contact details."""

    name = "prospeo"
    display_name = "Prospeo (API key; credits apply)"
    description = (
        "People search costs 1 credit per non-empty page (up to 25 leads). "
        "Search results do not reveal email or mobile; enrichment is separate."
    )
    requires_api_key = True
    is_free = False

    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(api_key=api_key or get_settings().prospeo_api_key)
        self._filters_signature: str | None = None
        self._search_filters: dict[str, Any] | None = None

    async def _get_search_filters(self, filters: SearchFilters) -> dict[str, Any]:
        signature = filters.model_dump_json()
        if signature == self._filters_signature and self._search_filters is not None:
            return self._search_filters

        api_key = self.api_key or ""
        async with httpx.AsyncClient(timeout=20.0) as client:
            locations = [
                await _resolve_location(client, api_key, location)
                for location in filters.locations
            ]
            industries: list[str] = []
            keyword_fallbacks: list[str] = []
            for industry in filters.industries:
                canonical = await _resolve_industry(client, api_key, industry)
                if canonical:
                    industries.append(canonical)
                else:
                    keyword_fallbacks.append(industry)

        search_filters = _build_search_filters(
            filters, locations, industries, keyword_fallbacks
        )
        self._filters_signature = signature
        self._search_filters = search_filters
        return search_filters

    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> list[RawLead]:
        if not self.is_configured():
            raise ProviderConfigurationError("Prospeo requires an API key.")
        if page < 1:
            return []

        search_filters = await self._get_search_filters(filters)
        headers = {"X-KEY": self.api_key or "", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                _SEARCH_URL,
                headers=headers,
                json={"page": page, "filters": search_filters},
            )
            if response.status_code == 429:
                raise ProviderRateLimitError("Prospeo API rate limit reached.")
            try:
                data = response.json()
            except ValueError:
                data = {}
            error_code = data.get("error_code") if isinstance(data, dict) else None
            if error_code == "NO_RESULTS":
                return []
            if response.is_error or (isinstance(data, dict) and data.get("error")):
                raise RuntimeError(_extract_api_error(response, data))

        results = data.get("results", []) if isinstance(data, dict) else []
        leads: list[RawLead] = []
        for result in results:
            person = result.get("person") or {}
            company = result.get("company") or {}
            location = person.get("location") or {}
            email_details = person.get("email") or {}
            mobile_details = person.get("mobile") or {}
            location_parts = [
                location.get("city"),
                location.get("state"),
                location.get("country"),
            ]
            leads.append(
                RawLead(
                    full_name=person.get("full_name")
                    or " ".join(
                        part
                        for part in (person.get("first_name"), person.get("last_name"))
                        if part
                    )
                    or "Unknown",
                    job_title=person.get("current_job_title"),
                    company=company.get("name"),
                    company_size=str(company.get("employee_count"))
                    if company.get("employee_count") is not None
                    else company.get("employee_range"),
                    industry=company.get("industry"),
                    location=", ".join(part for part in location_parts if part) or None,
                    linkedin_url=person.get("linkedin_url"),
                    email=email_details.get("email")
                    if email_details.get("revealed")
                    else None,
                    phone=mobile_details.get("mobile")
                    if mobile_details.get("revealed")
                    else None,
                    company_summary=company.get("description_ai")
                    or company.get("description_seo")
                    or company.get("description"),
                    profile_context=_build_profile_context(person, company),
                    source=self.name,
                )
            )
        return leads
