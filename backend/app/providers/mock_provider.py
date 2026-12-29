"""Free synthetic B2B lead provider for development, demos, and testing."""

from typing import List

from app.providers.base import LeadSourceProvider, RawLead
from app.providers.registry import register_provider
from app.schemas.search import SearchFilters

MOCK_PROFILES: List[dict] = [
    {
        "full_name": "Aarav Kulkarni",
        "job_title": "CTO",
        "company": "CloudPulse SaaS",
        "company_size": "80-150",
        "industry": "SaaS",
        "location": "Pune, India",
        "linkedin_url": "https://example.com/profiles/aarav-kulkarni",
        "email": "aarav@cloudpulsesaas.example.com",
        "phone": "+91-20-5550-0101",
        "company_summary": "CloudPulse SaaS builds B2B observability and FinOps tools for mid-market cloud teams.",
    },
    {
        "full_name": "Meera Deshmukh",
        "job_title": "Chief Technology Officer",
        "company": "StackFlow India",
        "company_size": "50-120",
        "industry": "SaaS",
        "location": "Pune, India",
        "linkedin_url": "https://example.com/profiles/meera-deshmukh",
        "email": "meera@stackflow.example.com",
        "phone": "+91-20-5550-0102",
        "company_summary": "StackFlow India automates developer workflow analytics for engineering-first SaaS startups.",
    },
    {
        "full_name": "Rohan Joshi",
        "job_title": "Co-Founder & CTO",
        "company": "MetricNest",
        "company_size": "60-180",
        "industry": "SaaS",
        "location": "Pune, India",
        "linkedin_url": "https://example.com/profiles/rohan-joshi",
        "email": "rohan@metricnest.example.com",
        "phone": "+91-20-5550-0103",
        "company_summary": "MetricNest offers real-time revenue and churn intelligence for subscription SaaS companies.",
    },
    {
        "full_name": "Sneha Patil",
        "job_title": "VP of Engineering",
        "company": "Kinetix AI",
        "company_size": "90-200",
        "industry": "AI",
        "location": "Pune, India",
        "linkedin_url": "https://example.com/profiles/sneha-patil",
        "email": "sneha@kinetixai.example.com",
        "phone": "+91-20-5550-0104",
        "company_summary": "Kinetix AI delivers enterprise copilot orchestration and RAG evaluation infrastructure.",
    },
    {
        "full_name": "Vikramaditya Rao",
        "job_title": "CTO",
        "company": "FinLedger Technologies",
        "company_size": "120-200",
        "industry": "FinTech",
        "location": "Bengaluru, India",
        "linkedin_url": "https://example.com/profiles/vikram-rao",
        "email": "vikram@finledger.example.com",
        "phone": "+91-80-5550-0105",
        "company_summary": "FinLedger builds automated treasury and GST reconciliation APIs for Indian SMEs.",
    },
    {
        "full_name": "Ananya Nair",
        "job_title": "Head of Engineering",
        "company": "PayOrbit",
        "company_size": "50-100",
        "industry": "FinTech",
        "location": "Bengaluru, India",
        "linkedin_url": "https://example.com/profiles/ananya-nair",
        "email": "ananya@payorbit.example.com",
        "phone": "+91-80-5550-0106",
        "company_summary": "PayOrbit powers cross-border B2B settlements for export-oriented SaaS vendors.",
    },
    {
        "full_name": "Siddharth Gokhale",
        "job_title": "CTO",
        "company": "SecureMesh Labs",
        "company_size": "40-90",
        "industry": "Cybersecurity",
        "location": "Pune, India",
        "linkedin_url": "https://example.com/profiles/siddharth-gokhale",
        "email": "siddharth@securemesh.example.com",
        "phone": "+91-20-5550-0107",
        "company_summary": "SecureMesh Labs provides zero-trust API posture management for cloud-native SaaS.",
    },
    {
        "full_name": "Elena Vance",
        "job_title": "CTO",
        "company": "Northstar DevTools",
        "company_size": "75-180",
        "industry": "DevTools",
        "location": "San Francisco, USA",
        "linkedin_url": "https://example.com/profiles/elena-vance",
        "email": "elena@northstardev.example.com",
        "phone": "+1-415-555-0108",
        "company_summary": "Northstar DevTools creates distributed CI caching and ephemeral preview environments.",
    },
    {
        "full_name": "Marcus Chen",
        "job_title": "VP Engineering",
        "company": "RelayOps SaaS",
        "company_size": "110-190",
        "industry": "SaaS",
        "location": "New York, USA",
        "linkedin_url": "https://example.com/profiles/marcus-chen",
        "email": "marcus@relayops.example.com",
        "phone": "+1-212-555-0109",
        "company_summary": "RelayOps builds automated incident response and on-call analytics for SaaS teams.",
    },
    {
        "full_name": "Priya Subramanian",
        "job_title": "Founder & CEO",
        "company": "DocuFlow SaaS",
        "company_size": "30-70",
        "industry": "SaaS",
        "location": "Pune, India",
        "linkedin_url": "https://example.com/profiles/priya-subramanian",
        "email": "priya@docuflow.example.com",
        "phone": "+91-20-5550-0110",
        "company_summary": "DocuFlow automates compliance workflows and SOC2 evidence collection for SaaS startups.",
    },
    {
        "full_name": "Kabir Malhotra",
        "job_title": "CTO",
        "company": "ShipSwift Logistics",
        "company_size": "150-300",
        "industry": "Logistics",
        "location": "Mumbai, India",
        "linkedin_url": "https://example.com/profiles/kabir-malhotra",
        "email": "kabir@shipswift.example.com",
        "phone": "+91-22-5550-0111",
        "company_summary": "ShipSwift builds route optimization and cold-chain telemetry SaaS for freight fleets.",
    },
    {
        "full_name": "Hannah Weber",
        "job_title": "Chief Technology Officer",
        "company": "GreenGrid Cloud",
        "company_size": "60-140",
        "industry": "CleanTech",
        "location": "Berlin, Germany",
        "linkedin_url": "https://example.com/profiles/hannah-weber",
        "email": "hannah@greengrid.example.com",
        "phone": "+49-30-5550-0112",
        "company_summary": "GreenGrid Cloud builds carbon-aware Kubernetes scheduling SaaS for European enterprises.",
    },
]


@register_provider
class MockProvider(LeadSourceProvider):
    """Free synthetic B2B lead provider with filter-aware matching."""

    name = "mock"
    display_name = "Mock Provider (Free Demo Data)"
    description = "Free built-in synthetic B2B profiles for testing and MVP evaluation."
    requires_api_key = False
    is_free = True

    async def search(
        self, filters: SearchFilters, page: int = 1, page_size: int = 25
    ) -> List[RawLead]:
        scored_matches: List[tuple[int, dict]] = []

        for item in MOCK_PROFILES:
            relevance = 0
            title_l = item["job_title"].lower()
            ind_l = item["industry"].lower()
            loc_l = item["location"].lower()
            summary_l = item["company_summary"].lower()

            if filters.exclude_keywords and any(
                ex.lower() in f"{title_l} {ind_l} {summary_l}"
                for ex in filters.exclude_keywords
            ):
                continue

            if filters.job_titles:
                if any(jt.lower() in title_l for jt in filters.job_titles):
                    relevance += 3
            if filters.industries:
                if any(ind.lower() in f"{ind_l} {summary_l}" for ind in filters.industries):
                    relevance += 2
            if filters.locations:
                if any(loc.lower() in loc_l for loc in filters.locations):
                    relevance += 2
            if filters.keywords:
                if any(
                    kw.lower() in f"{title_l} {ind_l} {summary_l} {item['company'].lower()}"
                    for kw in filters.keywords
                ):
                    relevance += 1

            # Include exact/partial matches first, or all items when query has no strict filters
            has_filters = bool(
                filters.job_titles
                or filters.industries
                or filters.locations
                or filters.keywords
            )
            if not has_filters or relevance > 0:
                scored_matches.append((relevance, item))

        scored_matches.sort(key=lambda pair: pair[0], reverse=True)
        start = (page - 1) * page_size
        end = start + page_size
        slice_items = [pair[1] for pair in scored_matches[start:end]]
        return [RawLead(**row, source=self.name) for row in slice_items]
