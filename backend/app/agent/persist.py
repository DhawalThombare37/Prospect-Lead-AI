"""Step 6: Persist scored & enriched leads to the database and finalize SearchJob."""

from datetime import datetime, timezone
from typing import List

from sqlalchemy.orm import Session

from app.agent.enrichment import EnrichedLead
from app.logging_config import get_logger
from app.models.lead import Lead, LeadStatus
from app.models.search_job import SearchJob, SearchJobStatus

logger = get_logger(__name__)

def persist_leads_and_complete_job(
    db: Session,
    job: SearchJob,
    enriched_leads: List[EnrichedLead],
    matched_existing_count: int = 0,
) -> int:
    """Save leads to MySQL/DB and mark the search job completed."""
    logger.info("agent_step_persist_start", job_id=job.id, count=len(enriched_leads))
    saved_count = 0

    for enriched in enriched_leads:
        raw = enriched.raw
        lead = Lead(
            user_id=job.user_id,
            search_job_id=job.id,
            full_name=raw.full_name,
            job_title=raw.job_title,
            company=raw.company,
            company_size=raw.company_size,
            industry=raw.industry,
            location=raw.location,
            linkedin_url=raw.linkedin_url,
            email=raw.email,
            phone=raw.phone,
            company_summary=raw.company_summary,
            score=enriched.score,
            score_reason=enriched.score_reason,
            fit_analysis=enriched.fit_analysis or None,
            conversation_angle=enriched.conversation_angle or None,
            outreach_opener=enriched.outreach_opener or None,
            source=raw.source,
            status=LeadStatus.NEW,
        )
        db.add(lead)
        saved_count += 1

    job.total_found = saved_count + matched_existing_count
    job.progress_pct = 100
    job.current_step = "completed"
    job.status = SearchJobStatus.COMPLETED
    job.completed_at = datetime.now(timezone.utc)
    db.commit()

    logger.info(
        "agent_step_persist_done",
        job_id=job.id,
        saved_count=saved_count,
        matched_existing_count=matched_existing_count,
    )
    return saved_count
