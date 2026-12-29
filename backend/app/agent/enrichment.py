"""Step 5: Evidence-grounded fit, conversation, and outreach research."""

from typing import List, NamedTuple, Tuple

from app.ai.base import LLMClient
from app.logging_config import get_logger
from app.providers.base import RawLead

logger = get_logger(__name__)


class EnrichedLead(NamedTuple):
    """A scored lead with AI-generated fit, conversation, and outreach details."""

    raw: RawLead
    score: int
    score_reason: str
    outreach_opener: str
    fit_analysis: str = ""
    conversation_angle: str = ""


def _fallback_conversation_angle(raw: RawLead) -> str:
    role = raw.job_title or "their role"
    company = raw.company or "their company"
    return (
        f"Ask about current priorities for their {role} role at {company} "
        "before introducing an offer."
    )

async def enrich_leads(
    llm: LLMClient,
    original_query: str,
    scored_leads: List[Tuple[RawLead, int, str]],
    enabled: bool = True,
    offer_context: str | None = None,
) -> List[EnrichedLead]:
    """Generate explainable fit, conversation angles, and outreach drafts."""
    if not scored_leads:
        return []

    logger.info("agent_step_enrichment_start", count=len(scored_leads), enabled=enabled)
    if not enabled:
        return [
            EnrichedLead(
                raw,
                score,
                reason,
                "",
                fit_analysis=reason,
                conversation_angle=_fallback_conversation_angle(raw),
            )
            for raw, score, reason in scored_leads
        ]

    enrichment_results = await llm.enrich_leads_batch(
        original_query=original_query,
        leads=[
            {
                **raw.model_dump(),
                "match_score": score,
                "score_reason": reason,
                "offer_context": offer_context,
            }
            for raw, score, reason in scored_leads
        ],
    )
    if len(enrichment_results) != len(scored_leads):
        raise ValueError("LLM returned an incomplete lead enrichment batch.")

    enriched: List[EnrichedLead] = []
    for (raw, score, reason), res in zip(scored_leads, enrichment_results):
        if not raw.company_summary:
            raw.company_summary = res.company_summary
        enriched.append(
            EnrichedLead(
                raw=raw,
                score=score,
                score_reason=reason,
                outreach_opener=res.outreach_opener,
                fit_analysis=res.fit_analysis.strip(),
                conversation_angle=res.conversation_angle.strip()
                or _fallback_conversation_angle(raw),
            )
        )

    logger.info("agent_step_enrichment_done", count=len(enriched))
    return enriched
