"""Free public GitHub REST API provider (no paid API key required)."""

import os
from typing import Any, Dict, List, Optional

import httpx

from app.logging_config import get_logger
from app.providers.base import LeadSourceProvider, ProviderRateLimitError, RawLead
from app.providers.registry import register_provider
from app.schemas.search import SearchFilters

logger = get_logger(__name__)


@register_provider
class GitHubProvider(LeadSourceProvider):
    """Searches public GitHub user profiles & engineering leaders via official REST API."""

    name = "github"
    display_name = "GitHub Public Profiles (Free)"
    description = (
        "Free official GitHub REST API for discovering CTOs, Founders, and engineering leaders."
    )
    requires_api_key = False
    is_free = True

    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> List[RawLead]:
        token = self.api_key or os.getenv("GITHUB_TOKEN", "")
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "ai-lead-gen-agent-mvp",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        requested_terms = (
            filters.job_titles[:2] + filters.keywords[:1]
            if filters.job_titles
            else filters.keywords[:2] + filters.industries[:1]
        )
        search_terms = list(
            dict.fromkeys(term.strip() for term in requested_terms if term.strip())
        )
        if not search_terms:
            search_terms = ["CTO"]
        location = filters.locations[0].split(",")[0].strip() if filters.locations else ""
        query_strings = []
        for term in search_terms:
            query = f'{term} type:user'
            if location:
                query += f' location:"{location}"'
            query_strings.append(query)

        per_page = min(max(page_size, 1), 25)
        profile_stubs: dict[str, dict[str, Any]] = {}

        async with httpx.AsyncClient(timeout=15.0) as client:
            for query in query_strings:
                search_resp = await client.get(
                    "https://api.github.com/search/users",
                    params={"q": query, "page": page, "per_page": per_page},
                    headers=headers,
                )
                if search_resp.status_code in {403, 429}:
                    if profile_stubs:
                        logger.warning(
                            "github_search_rate_limit_partial_return",
                            count=len(profile_stubs),
                        )
                        break
                    raise ProviderRateLimitError(
                        "GitHub public API rate limit reached"
                    )
                search_resp.raise_for_status()
                for user_stub in search_resp.json().get("items", []):
                    username = user_stub.get("login")
                    if username:
                        profile_stubs.setdefault(username, user_stub)
                if len(profile_stubs) >= per_page:
                    break

            leads: List[RawLead] = []
            detail_cap = min(len(profile_stubs), 12 if not token else per_page)
            for username in list(profile_stubs)[:detail_cap]:
                profile_resp = await client.get(
                    f"https://api.github.com/users/{username}",
                    headers=headers,
                )
                if profile_resp.status_code in {403, 429}:
                    logger.warning("github_profile_rate_limit_partial_return", count=len(leads))
                    break
                if profile_resp.status_code != 200:
                    continue

                profile: Dict[str, Any] = profile_resp.json()
                full_name = (profile.get("name") or username).strip()
                bio: str = (profile.get("bio") or "").strip()
                company: Optional[str] = (profile.get("company") or "").lstrip("@").strip() or None
                location: Optional[str] = (profile.get("location") or "").strip() or None
                email: Optional[str] = (profile.get("email") or "").strip() or None
                html_url: Optional[str] = profile.get("html_url")

                inferred_title = _infer_title_from_bio(bio, filters.job_titles)
                leads.append(
                    RawLead(
                        full_name=full_name,
                        job_title=inferred_title,
                        company=company,
                        industry=filters.industries[0] if filters.industries else "Technology",
                        location=location,
                        linkedin_url=html_url,
                        email=email,
                        company_summary=bio or None,
                        source=self.name,
                    )
                )

            return leads


def _infer_title_from_bio(bio: str, requested_titles: List[str]) -> Optional[str]:
    """Extract a role label from GitHub bio or fall back gracefully."""
    if not bio:
        return requested_titles[0] if requested_titles else "Engineering Leader"
    bio_lower = bio.lower()
    for title in ["CTO", "Chief Technology Officer", "Co-Founder", "Founder", "VP Engineering", "CEO"]:
        if title.lower() in bio_lower:
            return title
    return bio[:80] if len(bio) <= 80 else bio[:77] + "..."
