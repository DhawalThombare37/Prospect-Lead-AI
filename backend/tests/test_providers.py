"""Unit tests for LeadSourceProvider interface, registry, MockProvider, and CSVImportProvider."""

from types import SimpleNamespace
from typing import Self

import pytest

from app.providers import (
    apollo_provider,
    github_provider,
    hunter_provider,
    prospeo_provider,
)
from app.providers.apollo_provider import ApolloProvider
from app.providers.base import LeadSourceProvider, ProviderConfigurationError
from app.providers.csv_provider import CSVImportProvider, parse_csv_leads
from app.providers.github_provider import GitHubProvider
from app.providers.hunter_provider import HunterProvider, _discover_payload
from app.providers.mock_provider import MockProvider
from app.providers.registry import get_provider, list_providers
from app.schemas.search import SearchFilters


def test_registry_lists_free_and_paid_providers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        prospeo_provider,
        "get_settings",
        lambda: SimpleNamespace(prospeo_api_key=""),
    )
    providers = list_providers()
    names = {p.name for p in providers}
    assert {
        "mock",
        "csv",
        "github",
        "hunter",
        "apollo",
        "prospeo",
        "pdl",
    }.issubset(names)
    assert "wikidata" not in names

    mock_meta = next(p for p in providers if p.name == "mock")
    assert mock_meta.is_free is True
    assert mock_meta.configured is True

    apollo_meta = next(p for p in providers if p.name == "apollo")
    assert apollo_meta.requires_api_key is True
    assert apollo_meta.configured is False
    hunter_meta = next(p for p in providers if p.name == "hunter")
    assert hunter_meta.requires_api_key is True
    assert hunter_meta.configured is False
    prospeo_meta = next(p for p in providers if p.name == "prospeo")
    assert prospeo_meta.requires_api_key is True
    assert prospeo_meta.configured is False


def test_unconfigured_paid_provider_raises_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        prospeo_provider,
        "get_settings",
        lambda: SimpleNamespace(prospeo_api_key=""),
    )
    with pytest.raises(ProviderConfigurationError):
        get_provider("apollo", api_key="")
    with pytest.raises(ProviderConfigurationError):
        get_provider("prospeo", api_key="")


def test_apollo_requires_a_user_supplied_key_not_a_global_environment_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APOLLO_API_KEY", "shared-apollo-key")

    with pytest.raises(ProviderConfigurationError):
        get_provider("apollo")


@pytest.mark.asyncio
async def test_mock_provider_implements_abc_and_filters_leads() -> None:
    provider = get_provider("mock")
    assert isinstance(provider, LeadSourceProvider)
    assert isinstance(provider, MockProvider)

    filters = SearchFilters(
        job_titles=["CTO"],
        industries=["SaaS"],
        locations=["Pune"],
        limit=10,
    )
    results = await provider.search(filters=filters, page=1, page_size=10)
    assert len(results) >= 2
    assert all(r.source == "mock" for r in results)
    assert any("Pune" in (r.location or "") for r in results)


@pytest.mark.asyncio
async def test_csv_import_provider_parses_sales_navigator_headers() -> None:
    csv_data = (
        "First Name,Last Name,Job Title,Company Name,Location,Email,Profile URL\n"
        "Riya,Sharma,CTO,Acme SaaS,Pune,riya@acmesaas.io,https://example.com/in/riya\n"
        "Dev,Patel,VP Engineering,FinCore,Bengaluru,dev@fincore.io,https://example.com/in/dev\n"
    )
    parsed = parse_csv_leads(csv_data)
    assert len(parsed) == 2
    assert parsed[0].full_name == "Riya Sharma"
    assert parsed[0].company == "Acme SaaS"

    provider = CSVImportProvider(csv_content=csv_data)
    results = await provider.search(SearchFilters(limit=1))
    assert len(results) == 1


def test_hunter_discover_payload_translates_filters() -> None:
    payload = _discover_payload(
        SearchFilters(
            job_titles=["CTO"],
            industries=["Software Development"],
            locations=["Pune"],
            company_size_min=50,
            company_size_max=200,
            limit=12,
        )
    )

    assert payload["limit"] == 12
    assert payload["keywords"]["include"] == ["Software Development"]
    assert payload["headcount"] == ["11-50", "51-200"]
    assert payload["headquarters_location"]["include"] == [
        {"country": "IN", "city": "Pune"}
    ]


@pytest.mark.asyncio
async def test_hunter_search_finds_sourced_emails_and_pages_cached_results(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[tuple[str, dict]] = []

    class FakeResponse:
        status_code = 200

        def __init__(self, payload: dict) -> None:
            self.payload = payload

        def json(self) -> dict:
            return self.payload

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
            requests.append((url, dict(kwargs)))
            return FakeResponse(
                {
                    "data": [
                        {"domain": "one.example", "organization": "One"},
                        {"domain": "two.example", "organization": "Two"},
                    ]
                }
            )

        async def get(self, url: str, **kwargs: object) -> FakeResponse:
            requests.append((url, dict(kwargs)))
            params = kwargs.get("params")
            assert isinstance(params, dict)
            domain = params["domain"]
            name = "Riya Sharma" if domain == "one.example" else "Dev Patel"
            return FakeResponse(
                {
                    "data": {
                        "emails": [
                            {
                                "value": f"{name.split()[0].lower()}@{domain}",
                                "first_name": name.split()[0],
                                "last_name": name.split()[1],
                                "position": "CTO",
                                "linkedin": None,
                            }
                        ]
                    }
                }
            )

    monkeypatch.setattr(hunter_provider.httpx, "AsyncClient", FakeClient)
    provider = HunterProvider(api_key="hunter-test-key")
    filters = SearchFilters(
        job_titles=["CTO"],
        industries=["Software Development"],
        locations=["Pune"],
        limit=2,
    )

    first_page = await provider.search(filters, page=1, page_size=1)
    second_page = await provider.search(filters, page=2, page_size=1)

    assert first_page[0].full_name == "Riya Sharma"
    assert first_page[0].email == "riya@one.example"
    assert first_page[0].source == "hunter"
    assert second_page[0].full_name == "Dev Patel"
    assert len([url for url, _ in requests if url.endswith("/discover/people")]) == 1


@pytest.mark.asyncio
async def test_apollo_search_uses_current_people_search_api_and_maps_masked_results(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[tuple[str, dict]] = []

    class FakeResponse:
        status_code = 200

        def json(self) -> dict:
            return {
                "people": [
                    {
                        "first_name": "Avery",
                        "last_name_obfuscated": "Jo***s",
                        "title": "CTO",
                        "has_email": True,
                        "organization": {"name": "Example Labs"},
                    }
                ]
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
            requests.append((url, dict(kwargs)))
            return FakeResponse()

    monkeypatch.setattr(apollo_provider.httpx, "AsyncClient", FakeClient)
    provider = ApolloProvider(api_key="apollo-test-key")
    leads = await provider.search(
        SearchFilters(
            job_titles=["CTO"],
            industries=["Software Development"],
            locations=["Pune"],
            company_size_min=50,
            company_size_max=200,
            limit=1,
        ),
        page_size=1,
    )

    assert requests[0][0] == "https://api.apollo.io/api/v1/mixed_people/api_search"
    params = requests[0][1]["params"]
    assert params["person_titles[]"] == ["CTO"]
    assert params["organization_industries[]"] == ["software development"]
    assert params["person_locations[]"] == ["Pune"]
    assert params["organization_num_employees_ranges[]"] == ["50,200"]
    assert leads[0].full_name == "Avery Jo***s"
    assert leads[0].email is None
    assert leads[0].phone is None
    assert leads[0].company == "Example Labs"
    assert leads[0].source == "apollo"


@pytest.mark.asyncio
async def test_apollo_search_explains_plan_access_denial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeResponse:
        status_code = 403

        def json(self) -> dict:
            return {
                "error": "This endpoint is not included in your Free plan.",
                "error_details": {
                    "message": "This endpoint is not included in your Free plan."
                },
            }

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> FakeResponse:
            return FakeResponse()

    monkeypatch.setattr(apollo_provider.httpx, "AsyncClient", FakeClient)
    provider = ApolloProvider(api_key="apollo-test-key")

    with pytest.raises(
        ProviderConfigurationError, match="not included in your Free plan"
    ):
        await provider.search(SearchFilters(job_titles=["CTO"], limit=1))


@pytest.mark.asyncio
async def test_prospeo_search_resolves_filters_and_maps_search_results(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[tuple[str, dict]] = []

    class FakeResponse:
        status_code = 200
        is_error = False

        def __init__(self, payload: dict) -> None:
            self.payload = payload

        def json(self) -> dict:
            return self.payload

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
            requests.append((url, dict(kwargs)))
            body = kwargs.get("json")
            assert isinstance(body, dict)
            if url.endswith("/search-suggestions"):
                if "location_search" in body:
                    return FakeResponse(
                        {
                            "error": False,
                            "location_suggestions": [{"name": "Pune, India"}],
                        }
                    )
                return FakeResponse(
                    {
                        "error": False,
                        "industry_suggestions": ["Software Development"],
                    }
                )
            return FakeResponse(
                {
                    "error": False,
                    "results": [
                        {
                            "person": {
                                "full_name": "Riya Sharma",
                                "current_job_title": "CTO",
                                "headline": "CTO building cloud software teams",
                                "skills": ["Cloud", "SaaS", "Python"],
                                "job_history": [
                                    {
                                        "current": True,
                                        "seniority": "C-Suite",
                                        "departments": ["Engineering"],
                                        "start_year": 2021,
                                    },
                                    {
                                        "current": False,
                                        "title": "Engineering Director",
                                        "company_name": "Previous Systems",
                                    },
                                ],
                                "linkedin_url": "https://linkedin.com/in/riya",
                                "location": {
                                    "city": "Pune",
                                    "state": "Maharashtra",
                                    "country": "India",
                                },
                                "email": {"revealed": False, "email": None},
                                "mobile": {"revealed": False, "mobile": None},
                            },
                            "company": {
                                "name": "Example Labs",
                                "domain": "example.test",
                                "employee_count": 120,
                                "industry": "Software Development",
                                "description_ai": "Software company",
                                "keywords": ["B2B SaaS", "cloud platform"],
                                "technology": {"technology_names": ["Python", "AWS"]},
                                "founded": 2018,
                                "revenue_range_printed": "$10M-$20M",
                                "funding": {
                                    "latest_funding_stage": "Series A",
                                    "total_funding_printed": "$12M",
                                },
                                "job_postings": {"active_titles": ["Backend Engineer"]},
                            },
                        }
                    ],
                }
            )

    monkeypatch.setattr(prospeo_provider.httpx, "AsyncClient", FakeClient)
    provider = prospeo_provider.ProspeoProvider(api_key="prospeo-test-key")
    leads = await provider.search(
        SearchFilters(
            job_titles=["CTO"],
            seniority=["c_suite"],
            industries=["Software Development"],
            locations=["Pune"],
            keywords=["startup"],
            exclude_keywords=["agency"],
            company_size_min=50,
            company_size_max=200,
            limit=1,
        ),
        page=2,
        page_size=25,
    )

    search_url, search_request = next(
        (url, request) for url, request in requests if url.endswith("/search-person")
    )
    assert search_url == "https://api.prospeo.io/search-person"
    assert search_request["headers"]["X-KEY"] == "prospeo-test-key"
    assert search_request["json"] == {
        "page": 2,
        "filters": {
            "person_job_title": {"include": ["CTO"], "match_mode": "CONTAINS"},
            "person_seniority": {"include": ["C-Suite"]},
            "person_location_search": {"include": ["Pune, India"]},
            "company_industry": {"include": ["Software Development"]},
            "company_headcount_custom": {"min": 50, "max": 200},
            "company_keywords": {
                "include": ["startup"],
                "include_all": False,
                "search_everywhere": True,
                "exclude": ["agency"],
            },
        },
    }
    assert leads[0].full_name == "Riya Sharma"
    assert leads[0].email is None
    assert leads[0].phone is None
    assert leads[0].company == "Example Labs"
    assert leads[0].company_size == "120"
    assert leads[0].location == "Pune, Maharashtra, India"
    assert leads[0].source == "prospeo"
    assert "C-Suite" in leads[0].profile_context
    assert "cloud" in leads[0].profile_context
    assert "B2B SaaS" in leads[0].profile_context
    assert "Series A" in leads[0].profile_context


def test_prospeo_normalizes_ai_and_ignores_other_short_company_keywords() -> None:
    payload = prospeo_provider._build_search_filters(
        SearchFilters(
            job_titles=["CTO"],
            keywords=["AI", "ML", "SaaS"],
            exclude_keywords=["AI", "IT"],
        ),
        locations=[],
        industries=[],
        keyword_fallbacks=["ai"],
    )

    assert payload["company_keywords"]["include"] == [
        "artificial intelligence",
        "SaaS",
    ]
    assert payload["company_keywords"]["exclude"] == ["artificial intelligence"]


@pytest.mark.asyncio
async def test_prospeo_treats_empty_results_and_reports_credit_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    responses = [
        (400, {"error": True, "error_code": "NO_RESULTS"}),
        (402, {"error": True, "error_code": "INSUFFICIENT_CREDITS"}),
    ]

    class FakeResponse:
        def __init__(self, status_code: int, payload: dict) -> None:
            self.status_code = status_code
            self.is_error = status_code >= 400
            self.payload = payload

        def json(self) -> dict:
            return self.payload

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> FakeResponse:
            status_code, payload = responses.pop(0)
            return FakeResponse(status_code, payload)

    monkeypatch.setattr(prospeo_provider.httpx, "AsyncClient", FakeClient)
    provider = prospeo_provider.ProspeoProvider(api_key="prospeo-test-key")
    filters = SearchFilters(job_titles=["CTO"], limit=1)

    assert await provider.search(filters) == []
    with pytest.raises(RuntimeError, match="insufficient search credits"):
        await provider.search(filters)


@pytest.mark.asyncio
async def test_github_search_tries_terms_separately_and_merges_profiles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[tuple[str, dict]] = []

    class FakeResponse:
        status_code = 200

        def __init__(self, payload: dict) -> None:
            self.payload = payload

        def json(self) -> dict:
            return self.payload

        def raise_for_status(self) -> None:
            return None

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def get(self, url: str, **kwargs: object) -> FakeResponse:
            requests.append((url, dict(kwargs)))
            if "/search/users" in url:
                query = kwargs["params"]["q"]
                if "CTO" in query:
                    users = [{"login": "cto-user"}]
                elif "Founder" in query:
                    users = [{"login": "founder-user"}, {"login": "cto-user"}]
                else:
                    users = []
                return FakeResponse({"items": users})
            username = url.rsplit("/", 1)[-1]
            return FakeResponse(
                {
                    "name": username.title(),
                    "bio": "CTO and founder at a SaaS startup",
                    "company": "Example SaaS",
                    "location": "Pune, India",
                    "html_url": f"https://github.com/{username}",
                }
            )

    monkeypatch.setattr(github_provider.httpx, "AsyncClient", FakeClient)
    provider = GitHubProvider()
    leads = await provider.search(
        SearchFilters(
            job_titles=["CTO", "Founder"],
            industries=["SaaS"],
            keywords=["startup"],
            locations=["Pune, India"],
            limit=5,
        ),
        page_size=5,
    )

    search_queries = [
        request["params"]["q"]
        for url, request in requests
        if "/search/users" in url
    ]
    assert len(search_queries) == 3
    assert all('location:"Pune"' in query for query in search_queries)
    assert any(query.startswith("CTO ") for query in search_queries)
    assert any(query.startswith("Founder ") for query in search_queries)
    assert any(query.startswith("startup ") for query in search_queries)
    assert all("CTO Founder" not in query for query in search_queries)
    assert len(leads) == 2
    assert {lead.full_name for lead in leads} == {"Cto-User", "Founder-User"}


