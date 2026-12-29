import json
from types import SimpleNamespace
from typing import Self

import pytest

from app.agent.enrichment import enrich_leads
from app.agent.scoring import score_leads_batch
from app.ai import groq_client
from app.ai.groq_client import GroqLLMClient
from app.providers.base import RawLead


@pytest.mark.asyncio
async def test_groq_scores_and_enriches_25_leads_in_two_compact_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[dict] = []

    class FakeResponse:
        status_code = 200

        def __init__(self, content: dict) -> None:
            self.content = content
            self.headers: dict[str, str] = {}

        def json(self) -> dict:
            return {
                "choices": [{"message": {"content": json.dumps(self.content)}}],
            }

        def raise_for_status(self) -> None:
            return None

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> FakeResponse:
            payload = kwargs["json"]
            assert isinstance(payload, dict)
            requests.append(payload)
            messages = payload["messages"]
            system_prompt = messages[0]["content"]
            user_payload = json.loads(messages[1]["content"])
            if "Score how well each lead" in system_prompt:
                return FakeResponse(
                    {
                        "scores": [
                            {"index": index, "score": 80, "reason": "Strong role match"}
                            for index in range(len(user_payload["leads"]))
                        ]
                    }
                )
            return FakeResponse(
                {
                    "enrichments": [
                        {
                            "index": lead["index"],
                            "company_summary": "A software company serving businesses.",
                            "fit_analysis": "Strong CTO match; company and location align with the query.",
                            "conversation_angle": "Ask how the CTO is prioritizing team growth.",
                            "outreach_opener": (
                                "Hi Lead, I noticed your CTO role at Company. "
                                "Our platform helps teams improve engineering workflows. "
                                "Would that be worth a brief conversation?"
                            ),
                        }
                        for lead in user_payload["leads"]
                    ]
                }
            )

    monkeypatch.setattr(
        groq_client,
        "get_settings",
        lambda: SimpleNamespace(
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-20b",
            llm_timeout_seconds=5,
        ),
    )
    monkeypatch.setattr(groq_client.httpx, "AsyncClient", FakeClient)
    llm = GroqLLMClient()
    leads = [
        RawLead(
            full_name=f"Lead {index}",
            job_title="Chief Technology Officer",
            company=f"Company {index}",
            company_size="50-200",
            industry="Software Development",
            location="Pune, India",
            email=f"lead{index}@example.com",
            company_summary="x" * 500 if index == 0 else None,
            profile_context=(
                "Seniority: C-Suite; skills: cloud, SaaS; keywords: B2B startups"
                if index == 0
                else None
            ),
            source="prospeo",
        )
        for index in range(25)
    ]

    scores = await score_leads_batch(
        llm=llm,
        original_query="Find CTOs at SaaS startups in Pune",
        leads=leads,
    )
    enriched = await enrich_leads(
        llm=llm,
        original_query="Find CTOs at SaaS startups in Pune",
        scored_leads=scores,
        offer_context="An AI platform for engineering workflow analytics",
    )

    assert len(requests) == 2
    assert [request["max_completion_tokens"] for request in requests] == [700, 3200]
    assert all(request["reasoning_effort"] == "low" for request in requests)
    assert len(enriched) == 25
    assert enriched[0][0].company_summary == "x" * 500
    assert enriched[1][0].company_summary == "A software company serving businesses."
    assert enriched[0][3].startswith("Hi Lead, I noticed your CTO role")
    assert enriched[0][3].count(".") >= 2
    assert enriched[0].fit_analysis.startswith("Strong CTO match")
    assert "Ask how the CTO" in enriched[0].conversation_angle

    scoring_input = json.loads(requests[0]["messages"][1]["content"])
    assert len(scoring_input["leads"]) == 25
    assert len(scoring_input["leads"][0]["description"]) == 60
    assert scoring_input["leads"][0]["profile"].startswith("Seniority")
    assert "Missing fields are unknown" in requests[0]["messages"][0]["content"]
    assert '"score":0' not in requests[0]["messages"][0]["content"]
    assert "email" not in requests[0]["messages"][1]["content"]

    enrichment_input = json.loads(requests[1]["messages"][1]["content"])
    assert enrichment_input["leads"][0]["match_score"] == 80
    assert enrichment_input["leads"][0]["match_reason"] == "Strong role match"
    assert enrichment_input["offer_context"] == (
        "An AI platform for engineering workflow analytics"
    )
    assert "3-sentence message" in requests[1]["messages"][0]["content"]


@pytest.mark.asyncio
async def test_groq_retries_once_after_rate_limit_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests = 0
    waits: list[float] = []

    class FakeResponse:
        def __init__(self, status_code: int, content: dict, headers: dict[str, str]) -> None:
            self.status_code = status_code
            self.content = content
            self.headers = headers

        def json(self) -> dict:
            if self.status_code == 429:
                return self.content
            return {"choices": [{"message": {"content": json.dumps(self.content)}}]}

        def raise_for_status(self) -> None:
            return None

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> FakeResponse:
            nonlocal requests
            requests += 1
            if requests == 1:
                return FakeResponse(
                    429,
                    {"error": {"message": "Please try again in 7 seconds."}},
                    {"retry-after": "7"},
                )
            return FakeResponse(
                200,
                {"filters": {"job_titles": [], "limit": 25}},
                {},
            )

    monkeypatch.setattr(
        groq_client,
        "get_settings",
        lambda: SimpleNamespace(
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-20b",
            llm_timeout_seconds=5,
        ),
    )
    monkeypatch.setattr(groq_client.httpx, "AsyncClient", FakeClient)
    async def fake_sleep(delay: float) -> None:
        waits.append(delay)

    monkeypatch.setattr(groq_client.asyncio, "sleep", fake_sleep)
    llm = GroqLLMClient()

    result = await llm.parse_query("Find CTOs in Pune")

    assert result.filters.limit == 25
    assert requests == 2
    assert waits == [7.0]


@pytest.mark.asyncio
async def test_groq_rate_limit_after_retry_returns_friendly_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests = 0

    class FakeResponse:
        def __init__(self) -> None:
            self.status_code = 429
            self.headers = {"retry-after": "1"}

        def json(self) -> dict:
            return {
                "error": {
                    "message": "TPM limit reached for org_very_private; try again in 1s."
                }
            }

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> FakeResponse:
            nonlocal requests
            requests += 1
            return FakeResponse()

    monkeypatch.setattr(
        groq_client,
        "get_settings",
        lambda: SimpleNamespace(
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-20b",
            llm_timeout_seconds=5,
        ),
    )
    monkeypatch.setattr(groq_client.httpx, "AsyncClient", FakeClient)

    async def fake_sleep(delay: float) -> None:
        return None

    monkeypatch.setattr(groq_client.asyncio, "sleep", fake_sleep)
    llm = GroqLLMClient()

    with pytest.raises(
        groq_client.GroqRateLimitError,
        match="still rate-limited after one automatic retry",
    ) as error:
        await llm.parse_query("Find CTOs in Pune")

    assert requests == 2
    assert "org_very_private" not in str(error.value)


@pytest.mark.asyncio
async def test_groq_skips_retry_when_provider_window_exceeds_bound(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests = 0

    class FakeResponse:
        def __init__(self) -> None:
            self.status_code = 429
            self.headers = {"retry-after": "90"}

        def json(self) -> dict:
            return {"error": {"message": "Rate limit reached."}}

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> FakeResponse:
            nonlocal requests
            requests += 1
            return FakeResponse()

    monkeypatch.setattr(
        groq_client,
        "get_settings",
        lambda: SimpleNamespace(
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-20b",
            llm_timeout_seconds=5,
        ),
    )
    monkeypatch.setattr(groq_client.httpx, "AsyncClient", FakeClient)

    async def unexpected_sleep(delay: float) -> None:
        pytest.fail("Should not wait longer than the retry bound.")

    monkeypatch.setattr(groq_client.asyncio, "sleep", unexpected_sleep)
    llm = GroqLLMClient()

    with pytest.raises(groq_client.GroqRateLimitError):
        await llm.parse_query("Find CTOs in Pune")

    assert requests == 1
