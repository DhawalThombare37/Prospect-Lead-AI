"""Unit tests for Query Understanding / natural-language filter parser."""

import pytest

from app.ai.local_rules_client import LocalRuleLLMClient


@pytest.mark.asyncio
async def test_parse_specific_cto_saas_pune_query() -> None:
    llm = LocalRuleLLMClient()
    res = await llm.parse_query(
        "Find CTOs at SaaS startups in Pune with 50-200 employees excluding agency",
        default_limit=20,
    )
    assert "CTO" in res.filters.job_titles
    assert "C-Level" in res.filters.seniority
    assert "SaaS" in res.filters.industries
    assert "Pune" in res.filters.locations
    assert res.filters.company_size_min == 50
    assert res.filters.company_size_max == 200
    assert "agency" in res.filters.exclude_keywords
    assert res.filters.limit == 20
    assert res.is_ambiguous is False
    assert res.clarifying_questions == []


@pytest.mark.asyncio
async def test_parse_ambiguous_query_returns_clarifying_questions() -> None:
    llm = LocalRuleLLMClient()
    res = await llm.parse_query("Find leads")
    assert res.is_ambiguous is True
    assert len(res.clarifying_questions) >= 2


@pytest.mark.asyncio
async def test_parse_company_size_under_and_plus() -> None:
    llm = LocalRuleLLMClient()
    under_res = await llm.parse_query("Founders at AI companies under 50 employees in Bengaluru")
    assert under_res.filters.company_size_min == 1
    assert under_res.filters.company_size_max == 50
    assert "Bengaluru" in under_res.filters.locations

    plus_res = await llm.parse_query("VP of Engineering at FinTech 100+ employees in Mumbai")
    assert plus_res.filters.company_size_min == 100
    assert plus_res.filters.company_size_max is None
    assert "Mumbai" in plus_res.filters.locations
