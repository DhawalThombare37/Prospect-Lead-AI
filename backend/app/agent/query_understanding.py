"""Step 1: Query Understanding — convert natural language into validated SearchFilters."""

from app.ai.base import LLMClient
from app.logging_config import get_logger
from app.schemas.search import QueryParseResponse

logger = get_logger(__name__)


async def understand_query(
    llm: LLMClient, query: str, limit: int = 25
) -> QueryParseResponse:
    """Parse free-text lead query into structured filters and ambiguity hints."""
    logger.info("agent_step_query_understanding_start", llm=llm.name, query=query)
    result = await llm.parse_query(query=query, default_limit=limit)
    result.filters.limit = limit
    logger.info(
        "agent_step_query_understanding_done",
        is_ambiguous=result.is_ambiguous,
        titles=result.filters.job_titles,
        locations=result.filters.locations,
        industries=result.filters.industries,
    )
    return result
