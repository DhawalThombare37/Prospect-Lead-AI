"""Tests for personalized lead enrichment."""

import pytest

from app.agent.enrichment import enrich_leads
from app.agent.persist import persist_leads_and_complete_job
from app.ai.base import LeadEnrichmentResult
from app.ai.local_rules_client import LocalRuleLLMClient
from app.models.lead import Lead
from app.models.search_job import SearchJob
from app.providers.base import RawLead


@pytest.mark.asyncio
async def test_enrichment_personalizes_offer_and_persists_conversation_guidance(
    db_session, sample_user
) -> None:
    lead = RawLead(
        full_name="Riya Sharma",
        job_title="CTO",
        company="Example Labs",
        profile_context="Open roles: Backend Engineer",
        source="prospeo",
    )

    class FakeLLM:
        async def enrich_leads_batch(self, **kwargs: object) -> list[LeadEnrichmentResult]:
            assert kwargs["leads"][0]["offer_context"] == (
                "An AI platform for engineering workflow analytics"
            )
            return [
                LeadEnrichmentResult(
                    company_summary="Software company",
                    fit_analysis="Matches: CTO role; Unknown: verify current company priorities.",
                    conversation_angle="Ask how the engineering team is approaching current priorities.",
                    outreach_opener=(
                        "Hi Riya, I noticed you're CTO at Example Labs. "
                        "Our platform helps engineering teams analyze workflow bottlenecks. "
                        "Would that be useful to your team?"
                    ),
                )
            ]

    enriched = await enrich_leads(
        llm=FakeLLM(),  # type: ignore[arg-type]
        original_query="Find CTOs at software companies",
        scored_leads=[(lead, 82, "CTO title matches target")],
        offer_context="An AI platform for engineering workflow analytics",
    )

    assert "engineering team" in enriched[0].conversation_angle
    assert enriched[0].outreach_opener.count(".") >= 2

    job = SearchJob(
        user_id=sample_user.id,
        raw_query="Find CTOs at software companies",
        provider="prospeo",
    )
    db_session.add(job)
    db_session.commit()
    persist_leads_and_complete_job(db_session, job, enriched)

    saved = db_session.query(Lead).filter_by(search_job_id=job.id).one()
    assert saved.fit_analysis == enriched[0].fit_analysis
    assert saved.conversation_angle == enriched[0].conversation_angle
    assert saved.company_summary == "Software company"


@pytest.mark.asyncio
async def test_local_rules_generate_a_multi_sentence_offer_aware_draft() -> None:
    result = await LocalRuleLLMClient().enrich_lead(
        "Find CTOs at SaaS companies",
        {
            "full_name": "Riya Sharma",
            "job_title": "CTO",
            "company": "Example Labs",
            "industry": "SaaS",
            "match_score": 82,
            "score_reason": "CTO title matches target",
            "offer_context": "an AI platform for engineering workflow analytics",
        },
    )

    assert "Matches:" in result.fit_analysis
    assert "CTO" in result.conversation_angle
    assert "AI platform" in result.outreach_opener
    assert result.outreach_opener.count(".") >= 2
