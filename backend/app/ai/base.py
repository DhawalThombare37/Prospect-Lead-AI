"""Abstract base class and DTOs for LLM providers."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List

from pydantic import BaseModel, Field

from app.schemas.search import QueryParseResponse


class LeadScoreResult(BaseModel):
    """Structured score output from the LLM for a single lead."""

    index: int
    score: int = Field(ge=0, le=100)
    reason: str


class LeadEnrichmentResult(BaseModel):
    """Structured enrichment output for a single lead."""

    company_summary: str
    outreach_opener: str
    fit_analysis: str = Field(default="", max_length=500)
    conversation_angle: str = Field(default="", max_length=500)


class LLMClient(ABC):
    """Interface hiding concrete LLM implementations (Ollama, LocalRules, Groq, Anthropic)."""

    name: str = "base"
    score_batch_size: int = 10

    @abstractmethod
    async def parse_query(self, query: str, default_limit: int = 25) -> QueryParseResponse:
        """Convert free-text lead search query into SearchFilters + clarifying questions."""

    @abstractmethod
    async def score_leads(
        self, original_query: str, leads: List[Dict[str, Any]]
    ) -> List[LeadScoreResult]:
        """Score a batch of candidate leads 0-100 against the original query."""

    @abstractmethod
    async def enrich_lead(
        self, original_query: str, lead: Dict[str, Any]
    ) -> LeadEnrichmentResult:
        """Explain lead fit, suggest a conversation angle, and draft outreach."""

    async def enrich_leads_batch(
        self, original_query: str, leads: List[Dict[str, Any]]
    ) -> List[LeadEnrichmentResult]:
        """Enrich a batch; providers may override this to use a single request."""
        return [
            await self.enrich_lead(original_query=original_query, lead=lead)
            for lead in leads
        ]
