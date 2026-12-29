"""AI / LLM abstraction package."""

from app.ai.base import LeadEnrichmentResult, LeadScoreResult, LLMClient
from app.ai.factory import get_llm_client

__all__ = [
    "LLMClient",
    "LeadScoreResult",
    "LeadEnrichmentResult",
    "get_llm_client",
]
