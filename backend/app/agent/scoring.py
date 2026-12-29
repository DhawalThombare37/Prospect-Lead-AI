"""Step 4: Batched AI lead scoring against the user's original query."""

import re
from typing import Dict, List, Tuple

from app.ai.base import LeadScoreResult, LLMClient
from app.logging_config import get_logger
from app.providers.base import RawLead

logger = get_logger(__name__)


_LEADERSHIP_QUERY = re.compile(
    r"\b(?:ctos?|chief technology officer|cios?|chief information officer|"
    r"ceos?|chief executive officer|founders?|co[\s-]?founders?|"
    r"executives?|leadership|leaders?|vice[- ]presidents?|evps?|"
    r"directors?|heads?)\b",
    re.IGNORECASE,
)
_EXACT_CTO_ROLE = re.compile(
    r"\b(?:ctos?|chief technology officer)\b",
    re.IGNORECASE,
)
_EXACT_FOUNDER_ROLE = re.compile(
    r"\b(?:founders?|co[\s-]?founders?)\b",
    re.IGNORECASE,
)
_TECHNICAL_LEADER = re.compile(
    r"\b(?:ctos?|chief technology officer|cios?|chief information officer|"
    r"(?:evp|vp|vice[- ]president|director|head|chief|executive)\b.{0,30}"
    r"\b(?:engineering|technology|technical|information technology|it)\b|"
    r"(?:engineering|technology|technical)\b.{0,20}"
    r"\b(?:evp|vp|vice[- ]president|director|head|chief|executive)\b)",
    re.IGNORECASE,
)
_TOP_LEADER = re.compile(
    r"\b(?:founders?|co[\s-]?founders?|ceo|chief executive officer|"
    r"owner|president|chair(?:man|person)?|c[- ]suite|managing director|"
    r"chief\s+\w+\s+officer)\b",
    re.IGNORECASE,
)
_SENIOR_LEADER = re.compile(
    r"\b(?:vice[- ]president|evp|vp|director|head|executive|partner|chief)\b",
    re.IGNORECASE,
)
_EXPLICIT_DISQUALIFIER = re.compile(
    r"\b(?:excluded keyword|explicit(?:ly)? disqualifier|"
    r"explicitly excluded|suppressed|opt[- ]out)\b",
    re.IGNORECASE,
)


def _leadership_score_floor(query: str, lead: RawLead, reason: str) -> int | None:
    """Keep relevant leadership roles from being scored as wholly irrelevant."""
    title = lead.job_title or ""
    if (
        not title
        or not _LEADERSHIP_QUERY.search(query)
        or _EXPLICIT_DISQUALIFIER.search(reason)
    ):
        return None

    if _EXACT_CTO_ROLE.search(query) and _EXACT_CTO_ROLE.search(title):
        return 80
    if _EXACT_FOUNDER_ROLE.search(query) and _EXACT_FOUNDER_ROLE.search(title):
        return 80
    if _TECHNICAL_LEADER.search(query) and _TECHNICAL_LEADER.search(title):
        return 70
    if _TOP_LEADER.search(title):
        return 65
    if _SENIOR_LEADER.search(title):
        return 60
    return None


async def score_leads_batch(
    llm: LLMClient,
    original_query: str,
    leads: List[RawLead],
    batch_size: int | None = None,
) -> List[Tuple[RawLead, int, str]]:
    """Score leads in batches using structured LLM JSON output."""
    if not leads:
        return []

    effective_batch_size = llm.score_batch_size if batch_size is None else batch_size
    if effective_batch_size < 1:
        raise ValueError("Scoring batch size must be at least 1.")

    logger.info("agent_step_scoring_start", lead_count=len(leads), llm=llm.name)
    scored: List[Tuple[RawLead, int, str]] = []

    for start in range(0, len(leads), effective_batch_size):
        chunk = leads[start : start + effective_batch_size]
        payload = [item.model_dump() for item in chunk]
        results = await llm.score_leads(original_query=original_query, leads=payload)

        by_idx: Dict[int, LeadScoreResult] = {r.index: r for r in results}
        for idx, raw in enumerate(chunk):
            res = by_idx.get(idx)
            if res is not None:
                score_floor = _leadership_score_floor(
                    original_query,
                    raw,
                    res.reason,
                )
                if score_floor is not None and res.score < score_floor:
                    reason = res.reason.strip()
                    reason = f"{reason.rstrip('.')} " if reason else ""
                    scored.append(
                        (
                            raw,
                            score_floor,
                            f"{reason}Leadership relevance floor applied.",
                        )
                    )
                else:
                    scored.append((raw, res.score, res.reason))
            else:
                scored.append(
                    (
                        raw,
                        50,
                        "Default score assigned due to partial batch output.",
                    )
                )

    logger.info("agent_step_scoring_done", scored_count=len(scored))
    return scored
