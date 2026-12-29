"""Step 2: Search — paginated provider calls with retries and rate limiting."""

import asyncio
from typing import List

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.logging_config import get_logger
from app.providers.base import LeadSourceProvider, ProviderRateLimitError, RawLead
from app.schemas.search import SearchFilters

logger = get_logger(__name__)


@retry(
    retry=retry_if_exception_type((ProviderRateLimitError, httpx.HTTPError)),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    stop=stop_after_attempt(3),
    reraise=True,
)
async def _fetch_page_with_retry(
    provider: LeadSourceProvider,
    filters: SearchFilters,
    page: int,
    page_size: int,
) -> List[RawLead]:
    return await provider.search(filters=filters, page=page, page_size=page_size)


async def execute_search(
    provider: LeadSourceProvider,
    filters: SearchFilters,
    page_size: int = 25,
    rate_limit_delay_s: float = 0.25,
) -> List[RawLead]:
    """Fetch up to filters.limit leads across pages with backoff retries and pacing."""
    logger.info(
        "agent_step_search_start",
        provider=provider.name,
        limit=filters.limit,
    )
    collected: List[RawLead] = []
    page = 1
    max_pages = max(1, (filters.limit + page_size - 1) // page_size)

    while len(collected) < filters.limit and page <= max_pages:
        remaining = filters.limit - len(collected)
        batch_size = min(page_size, remaining)
        batch = await _fetch_page_with_retry(provider, filters, page, batch_size)
        if not batch:
            break
        collected.extend(batch)
        if len(batch) < batch_size:
            break
        page += 1
        if page <= max_pages:
            await asyncio.sleep(rate_limit_delay_s)

    trimmed = collected[: filters.limit]
    logger.info(
        "agent_step_search_done",
        provider=provider.name,
        fetched_count=len(trimmed),
    )
    return trimmed
