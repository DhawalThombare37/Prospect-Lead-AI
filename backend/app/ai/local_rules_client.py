"""100% free, zero-dependency rule-based/NLP LLM fallback implementation."""

import re
from typing import Any, Dict, List, Optional, Tuple

from app.ai.base import LeadEnrichmentResult, LeadScoreResult, LLMClient
from app.schemas.search import QueryParseResponse, SearchFilters

KNOWN_TITLES = [
    "Chief Technology Officer",
    "Chief Executive Officer",
    "Chief Information Officer",
    "Chief Product Officer",
    "Chief Revenue Officer",
    "Chief Marketing Officer",
    "Chief Financial Officer",
    "Chief Operating Officer",
    "VP of Engineering",
    "VP Engineering",
    "VP of Product",
    "VP of Sales",
    "Vice President",
    "Head of Engineering",
    "Head of Product",
    "Head of Growth",
    "Head of AI",
    "Director of Engineering",
    "Engineering Manager",
    "Technical Co-Founder",
    "Co-Founder",
    "Founder",
    "Architect",
    "CTO",
    "CEO",
    "CISO",
    "CPO",
    "CFO",
    "CMO",
    "COO",
    "CRO",
    "Tech Lead",
    "Product Manager",
]

SENIORITY_MAP = {
    "cto": "C-Level",
    "ceo": "C-Level",
    "ciso": "C-Level",
    "cpo": "C-Level",
    "cfo": "C-Level",
    "cmo": "C-Level",
    "coo": "C-Level",
    "cro": "C-Level",
    "chief": "C-Level",
    "founder": "Founder",
    "co-founder": "Founder",
    "vp": "VP",
    "vice president": "VP",
    "head": "Head",
    "director": "Director",
    "manager": "Manager",
    "lead": "Lead",
    "senior": "Senior",
}

KNOWN_INDUSTRIES = [
    "SaaS",
    "FinTech",
    "HealthTech",
    "EdTech",
    "AI",
    "Machine Learning",
    "DevTools",
    "Cybersecurity",
    "E-commerce",
    "Cloud",
    "B2B",
    "Logistics",
    "CleanTech",
    "Biotech",
    "MarTech",
    "HRTech",
    "InsurTech",
    "PropTech",
    "Robotics",
    "Gaming",
    "Web3",
    "Software",
]

KNOWN_LOCATIONS = [
    "Pune",
    "Bengaluru",
    "Bangalore",
    "Mumbai",
    "Delhi",
    "Hyderabad",
    "Chennai",
    "Gurugram",
    "Noida",
    "India",
    "San Francisco",
    "New York",
    "Austin",
    "Seattle",
    "Boston",
    "London",
    "Berlin",
    "Singapore",
    "Toronto",
    "Remote",
    "USA",
    "UK",
    "Europe",
]

STOPWORDS = {
    "find",
    "me",
    "get",
    "search",
    "for",
    "at",
    "in",
    "with",
    "from",
    "and",
    "or",
    "the",
    "a",
    "an",
    "of",
    "to",
    "who",
    "are",
    "working",
    "companies",
    "company",
    "employees",
    "people",
    "staff",
    "leads",
    "profiles",
    "based",
    "around",
    "between",
    "under",
    "over",
    "not",
    "excluding",
    "without",
    "no",
}


def _parse_company_size(query: str) -> Tuple[Optional[int], Optional[int]]:
    """Extract employee headcount min/max from natural language."""
    range_match = re.search(
        r"(\d{1,6})\s*(?:-|to|–)\s*(\d{1,6})\s*(?:employees|people|staff|headcount|size)?",
        query,
        re.IGNORECASE,
    )
    if range_match:
        low, high = int(range_match.group(1)), int(range_match.group(2))
        return min(low, high), max(low, high)

    plus_match = re.search(
        r"(\d{1,6})\s*\+\s*(?:employees|people|staff)?", query, re.IGNORECASE
    )
    if plus_match:
        return int(plus_match.group(1)), None

    under_match = re.search(
        r"(?:under|less than|below|<)\s*(\d{1,6})\s*(?:employees|people|staff)?",
        query,
        re.IGNORECASE,
    )
    if under_match:
        return 1, int(under_match.group(1))

    over_match = re.search(
        r"(?:over|more than|above|>)\s*(\d{1,6})\s*(?:employees|people|staff)?",
        query,
        re.IGNORECASE,
    )
    if over_match:
        return int(over_match.group(1)), None

    q_lower = query.lower()
    if "startup" in q_lower and "enterprise" not in q_lower:
        return 1, 200
    if "enterprise" in q_lower:
        return 1000, None
    return None, None


def _parse_size_string(size_str: Optional[str]) -> Optional[Tuple[int, int]]:
    """Convert stored company_size like '50-200' or '120' into (min, max)."""
    if not size_str:
        return None
    range_m = re.search(r"(\d+)\s*[-–]\s*(\d+)", size_str)
    if range_m:
        return int(range_m.group(1)), int(range_m.group(2))
    num_m = re.search(r"(\d+)", size_str)
    if num_m:
        val = int(num_m.group(1))
        return val, val
    return None


class LocalRuleLLMClient(LLMClient):
    """Free, offline deterministic parser, scorer, and outreach generator."""

    name = "local_rules"

    async def parse_query(self, query: str, default_limit: int = 25) -> QueryParseResponse:
        q_clean = query.strip()
        q_lower = q_clean.lower()

        # 1. Extract job titles (longest matches first, avoid duplicate substrings)
        job_titles: List[str] = []
        for title in KNOWN_TITLES:
            pattern = rf"\b{re.escape(title.lower())}s?\b"
            if re.search(pattern, q_lower):
                if not any(title.lower() in existing.lower() for existing in job_titles):
                    job_titles.append(title)

        # 2. Extract seniority
        seniority: List[str] = []
        for token, level in SENIORITY_MAP.items():
            if re.search(rf"\b{re.escape(token)}s?\b", q_lower) and level not in seniority:
                seniority.append(level)

        # 3. Extract industries
        industries: List[str] = []
        for ind in KNOWN_INDUSTRIES:
            if re.search(rf"\b{re.escape(ind.lower())}\b", q_lower):
                industries.append(ind)

        # 4. Extract locations (explicit known cities + "in <City>" heuristic)
        locations: List[str] = []
        for loc in KNOWN_LOCATIONS:
            if re.search(rf"\b{re.escape(loc.lower())}\b", q_lower):
                canonical = "Bengaluru" if loc.lower() == "bangalore" else loc
                if canonical not in locations:
                    locations.append(canonical)

        in_loc_matches = re.findall(
            r"\b(?:in|from|near|at)\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)",
            q_clean,
        )
        for candidate in in_loc_matches:
            if (
                candidate not in KNOWN_INDUSTRIES
                and candidate not in KNOWN_TITLES
                and candidate not in locations
                and len(candidate) > 2
            ):
                locations.append(candidate)

        # 5. Company size min/max
        size_min, size_max = _parse_company_size(q_clean)

        # 6. Exclude keywords
        exclude_keywords: List[str] = []
        for ex_match in re.findall(
            r"(?:excluding|without|not|no)\s+([a-zA-Z0-9_-]+)", q_lower
        ):
            if ex_match not in STOPWORDS and ex_match not in exclude_keywords:
                exclude_keywords.append(ex_match)

        # 7. Limit override if specified like "top 10" or "20 leads"
        limit = default_limit
        lim_match = re.search(r"\b(?:top|first|limit)\s+(\d{1,3})\b", q_lower)
        if lim_match:
            limit = max(1, min(200, int(lim_match.group(1))))

        # 8. Remaining keywords
        keywords: List[str] = []
        if "startup" in q_lower or "startups" in q_lower:
            keywords.append("startup")
        if "b2b" in q_lower and "B2B" not in industries:
            keywords.append("B2B")

        tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+-]{2,}", q_clean)
        used_lower = {
            x.lower()
            for x in (job_titles + industries + locations + exclude_keywords)
        }
        for tok in tokens:
            t_low = tok.lower()
            if (
                t_low not in STOPWORDS
                and t_low not in used_lower
                and not any(t_low in u for u in used_lower)
                and tok not in keywords
                and t_low not in {"startups", "startup"}
            ):
                keywords.append(tok)

        filters = SearchFilters(
            job_titles=job_titles,
            seniority=seniority,
            industries=industries,
            company_size_min=size_min,
            company_size_max=size_max,
            locations=locations,
            keywords=keywords[:6],
            exclude_keywords=exclude_keywords,
            limit=limit,
        )

        clarifying: List[str] = []
        if not filters.job_titles and not filters.seniority:
            clarifying.append(
                "Which job titles or seniority levels should I target (e.g., CTO, VP Engineering, Founder)?"
            )
        if not filters.industries and not filters.keywords:
            clarifying.append(
                "Which industry or sector are you focusing on (e.g., SaaS, FinTech, AI)?"
            )
        if not filters.locations:
            clarifying.append(
                "Do you have a preferred city, country, or remote region?"
            )

        is_ambiguous = len(clarifying) >= 2 or len(q_clean.split()) < 3
        return QueryParseResponse(
            filters=filters,
            is_ambiguous=is_ambiguous,
            clarifying_questions=clarifying if is_ambiguous else [],
        )

    async def score_leads(
        self, original_query: str, leads: List[Dict[str, Any]]
    ) -> List[LeadScoreResult]:
        parsed = (await self.parse_query(original_query)).filters
        results: List[LeadScoreResult] = []

        for idx, lead in enumerate(leads):
            score = 20  # Base relevance
            reasons: List[str] = []

            title = (lead.get("job_title") or "").lower()
            industry = (lead.get("industry") or "").lower()
            location = (lead.get("location") or "").lower()
            company = (lead.get("company") or "").lower()
            summary = (lead.get("company_summary") or "").lower()
            combined = f"{title} {industry} {location} {company} {summary}"

            # Exclude keyword penalty
            excluded_hit = [
                ex for ex in parsed.exclude_keywords if ex.lower() in combined
            ]
            if excluded_hit:
                results.append(
                    LeadScoreResult(
                        index=idx,
                        score=5,
                        reason=f"Excluded keyword matched: {', '.join(excluded_hit)}.",
                    )
                )
                continue

            # Job title match (up to +35)
            if parsed.job_titles:
                if any(jt.lower() in title for jt in parsed.job_titles):
                    score += 35
                    reasons.append("Exact target title match")
                elif any(
                    tok in title
                    for jt in parsed.job_titles
                    for tok in jt.lower().split()
                    if len(tok) > 2
                ):
                    score += 20
                    reasons.append("Partial role match")
            elif title:
                score += 15

            # Industry / keywords match (up to +20)
            if parsed.industries:
                if any(ind.lower() in combined for ind in parsed.industries):
                    score += 20
                    reasons.append("Industry aligned")
            elif parsed.keywords:
                hits = sum(1 for kw in parsed.keywords if kw.lower() in combined)
                if hits:
                    score += min(20, hits * 8)
                    reasons.append("Keyword aligned")

            # Location match (up to +15)
            if parsed.locations:
                if any(loc.lower() in location for loc in parsed.locations):
                    score += 15
                    reasons.append("Target location match")
            elif location:
                score += 5

            # Company size match (up to +10)
            parsed_size = _parse_size_string(lead.get("company_size"))
            if parsed_size and (
                parsed.company_size_min is not None or parsed.company_size_max is not None
            ):
                c_min, c_max = parsed_size
                q_min = parsed.company_size_min or 0
                q_max = parsed.company_size_max or 10_000_000
                if c_max >= q_min and c_min <= q_max:
                    score += 10
                    reasons.append("Company size fits target range")
            elif lead.get("company_size"):
                score += 4

            # Contactability bonus (up to +5)
            if lead.get("email"):
                score += 3
            if lead.get("linkedin_url"):
                score += 2

            final_score = max(0, min(100, score))
            reason_text = (
                "; ".join(reasons) + "."
                if reasons
                else "General profile match based on available professional metadata."
            )
            results.append(
                LeadScoreResult(index=idx, score=final_score, reason=reason_text)
            )

        return results

    async def enrich_lead(
        self, original_query: str, lead: Dict[str, Any]
    ) -> LeadEnrichmentResult:
        name = lead.get("full_name") or "there"
        first_name = name.split()[0]
        company = lead.get("company") or "your team"
        title = lead.get("job_title") or "technical leader"
        industry = lead.get("industry") or "technology"
        location = lead.get("location")
        size = lead.get("company_size")

        existing_summary = (lead.get("company_summary") or "").strip()
        if existing_summary:
            company_summary = existing_summary
        else:
            size_part = f" (~{size} employees)" if size else ""
            loc_part = f" based in {location}" if location else ""
            company_summary = (
                f"{company} operates in the {industry} space{size_part}{loc_part}."
            )

        offer_context = (lead.get("offer_context") or "").strip()
        greeting = f"Hi {first_name}, I noticed you're {title} at {company}."
        if offer_context:
            opener = (
                f"{greeting} Our offering: {offer_context}. "
                "Is that something your team is prioritizing right now? "
                "If so, would you be open to a brief conversation?"
            )
        else:
            opener = (
                f"{greeting} I'm reaching out to learn how your team is approaching "
                f"priorities in the {industry} space. What is the main focus for your "
                "team right now? If useful, would you be open to a brief conversation?"
            )
        match_reason = (lead.get("score_reason") or "").strip()
        match_score = lead.get("match_score")
        fit_analysis = (
            f"Matches: {match_reason}; Unknown: verify missing company and profile details."
            if match_reason and isinstance(match_score, int)
            else match_reason
            or "Potential fit based on the available role and company details."
        )
        conversation_angle = (
            f"Ask how the {title} is approaching {industry} priorities before pitching."
        )
        return LeadEnrichmentResult(
            company_summary=company_summary,
            outreach_opener=opener,
            fit_analysis=fit_analysis,
            conversation_angle=conversation_angle,
        )
