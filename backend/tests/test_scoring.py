"""Unit tests for batched lead scoring and enrichment."""

from typing import Any, Dict, List

import pytest

from app.agent.scoring import score_leads_batch
from app.ai.base import LeadScoreResult
from app.ai.local_rules_client import LocalRuleLLMClient
from app.providers.base import RawLead


@pytest.mark.asyncio
async def test_scoring_ranks_relevant_lead_higher_than_mismatch() -> None:
    llm = LocalRuleLLMClient()
    query = "Find CTOs at SaaS startups in Pune with 50-200 employees"

    leads = [
        RawLead(
            full_name="Exact Match CTO",
            job_title="CTO",
            company="PuneCloud",
            company_size="80-150",
            industry="SaaS",
            location="Pune, India",
            email="cto@punecloud.io",
            linkedin_url="https://example.com/profiles/exact",
            source="mock",
        ),
        RawLead(
            full_name="Mismatch Intern",
            job_title="Marketing Intern",
            company="Global Agency",
            company_size="2000",
            industry="Media",
            location="London, UK",
            source="mock",
        ),
    ]

    scored = await score_leads_batch(
        llm=llm,
        original_query=query,
        leads=leads,
        batch_size=1,
    )
    assert len(scored) == 2

    match_score = scored[0][1]
    mismatch_score = scored[1][1]
    assert match_score >= 85
    assert mismatch_score < 40
    assert match_score > mismatch_score
    assert scored[0][2]  # non-empty score reason


@pytest.mark.asyncio
async def test_zero_model_scores_are_calibrated_for_relevant_leadership_roles() -> None:
    class ZeroScoreLLM(LocalRuleLLMClient):
        async def score_leads(
            self,
            original_query: str,
            leads: List[Dict[str, Any]],
        ) -> List[LeadScoreResult]:
            return [
                LeadScoreResult(
                    index=index,
                    score=0,
                    reason=(
                        "Excluded keyword matched: agency"
                        if lead.get("company") == "Excluded Agency"
                        else "Title does not exactly match CTO"
                    ),
                )
                for index, lead in enumerate(leads)
            ]

    candidates = [
        RawLead(
            full_name="Co-founder CTO",
            job_title="Co-Founder & CTO",
            company="Target",
            source="mock",
        ),
        RawLead(
            full_name="Founder CEO",
            job_title="Founder & CEO",
            company="Target",
            source="mock",
        ),
        RawLead(
            full_name="VP Engineering",
            job_title="Vice President of Engineering",
            company="Target",
            source="mock",
        ),
        RawLead(
            full_name="Engineering Director",
            job_title="Director of Engineering",
            company="Target",
            source="mock",
        ),
        RawLead(
            full_name="VP Sales",
            job_title="VP of Sales",
            company="Target",
            source="mock",
        ),
        RawLead(
            full_name="Individual Contributor",
            job_title="Software Engineer",
            company="Target",
            source="mock",
        ),
        RawLead(
            full_name="Excluded CTO",
            job_title="CTO",
            company="Excluded Agency",
            source="mock",
        ),
    ]

    scored = await score_leads_batch(
        llm=ZeroScoreLLM(),
        original_query="Find CTOs at SaaS startups in Pune",
        leads=candidates,
        batch_size=10,
    )

    assert [score for _, score, _ in scored] == [80, 65, 70, 70, 60, 0, 0]
    assert all(
        "Leadership relevance floor applied" in reason
        for _, _, reason in scored[:5]
    )
