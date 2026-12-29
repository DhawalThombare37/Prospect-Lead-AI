"""LLM factory with automatic free fallback support."""

from typing import Any, Dict, List

from app.ai.anthropic_client import AnthropicLLMClient
from app.ai.base import LeadEnrichmentResult, LeadScoreResult, LLMClient
from app.ai.groq_client import GroqLLMClient
from app.ai.local_rules_client import LocalRuleLLMClient
from app.ai.ollama_client import OllamaLLMClient
from app.config import get_settings
from app.logging_config import get_logger
from app.schemas.search import QueryParseResponse

logger = get_logger(__name__)


class FallbackLLMClient(LLMClient):
    """Wraps a primary LLM client and transparently falls back to free LocalRuleLLMClient."""

    def __init__(self, primary: LLMClient, fallback: LLMClient) -> None:
        self.primary = primary
        self.fallback = fallback
        self.name = f"{primary.name}_with_fallback"

    async def parse_query(self, query: str, default_limit: int = 25) -> QueryParseResponse:
        try:
            return await self.primary.parse_query(query, default_limit=default_limit)
        except Exception as exc:
            logger.warning("llm_primary_failed_using_fallback", step="parse_query", error=str(exc))
            return await self.fallback.parse_query(query, default_limit=default_limit)

    async def score_leads(
        self, original_query: str, leads: List[Dict[str, Any]]
    ) -> List[LeadScoreResult]:
        try:
            res = await self.primary.score_leads(original_query, leads)
            if len(res) == len(leads):
                return res
        except Exception as exc:
            logger.warning("llm_primary_failed_using_fallback", step="score_leads", error=str(exc))
        return await self.fallback.score_leads(original_query, leads)

    async def enrich_lead(
        self, original_query: str, lead: Dict[str, Any]
    ) -> LeadEnrichmentResult:
        try:
            return await self.primary.enrich_lead(original_query, lead)
        except Exception as exc:
            logger.warning("llm_primary_failed_using_fallback", step="enrich_lead", error=str(exc))
            return await self.fallback.enrich_lead(original_query, lead)


def get_llm_client() -> LLMClient:
    """Instantiate the configured LLM client."""
    settings = get_settings()
    provider = settings.llm_provider.lower().strip()
    local_rules = LocalRuleLLMClient()

    if provider == "local_rules":
        return local_rules
    if provider == "ollama":
        return OllamaLLMClient()
    if provider == "ollama_with_fallback":
        return FallbackLLMClient(OllamaLLMClient(), local_rules)
    if provider == "groq":
        return GroqLLMClient()
    if provider == "anthropic":
        return FallbackLLMClient(AnthropicLLMClient(), local_rules)

    logger.warning("unknown_llm_provider_defaulting_to_local_rules", provider=provider)
    return local_rules
