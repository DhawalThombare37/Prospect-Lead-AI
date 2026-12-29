"""Orchestrates the 6-step AI Lead Generation Agent pipeline with progress tracking."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.agent.deduplication import deduplicate_and_filter_suppressed
from app.agent.enrichment import enrich_leads
from app.agent.persist import persist_leads_and_complete_job
from app.agent.query_understanding import understand_query
from app.agent.scoring import score_leads_batch
from app.agent.search_step import execute_search
from app.ai.factory import get_llm_client
from app.logging_config import get_logger
from app.models.search_job import SearchJob, SearchJobStatus
from app.models.search_job_lead import SearchJobLead
from app.models.user import UserProviderKey
from app.providers.registry import get_provider
from app.schemas.search import SearchFilters
from app.security import decrypt_secret

logger = get_logger(__name__)


def _update_progress(db: Session, job: SearchJob, pct: int, step: str) -> None:
    job.progress_pct = pct
    job.current_step = step
    db.commit()


def _load_user_provider_key(db: Session, user_id: int, provider_name: str) -> Optional[str]:
    record = (
        db.query(UserProviderKey)
        .filter(
            UserProviderKey.user_id == user_id,
            UserProviderKey.provider_name == provider_name.lower(),
        )
        .first()
    )
    if not record:
        return None
    return decrypt_secret(record.encrypted_api_key)


async def run_lead_pipeline(
    db: Session,
    job_id: int,
    enrich: bool = True,
) -> None:
    """Execute the full AI Lead Generation pipeline for a queued SearchJob."""
    job = db.query(SearchJob).filter(SearchJob.id == job_id).first()
    if not job:
        logger.error("pipeline_job_not_found", job_id=job_id)
        return

    try:
        job.status = SearchJobStatus.RUNNING
        _update_progress(db, job, 10, "query_understanding")

        llm = get_llm_client()

        # Step 1: Query Understanding (use user-edited parsed_filters if provided)
        if job.parsed_filters:
            filters = SearchFilters.model_validate(job.parsed_filters)
        else:
            parsed = await understand_query(llm=llm, query=job.raw_query)
            filters = parsed.filters
            job.parsed_filters = filters.model_dump()
            if parsed.is_ambiguous and parsed.clarifying_questions:
                job.clarifying_questions = parsed.clarifying_questions
            db.commit()

        # Step 2: Search Lead Source Provider
        _update_progress(db, job, 30, "searching_provider")
        user_api_key = _load_user_provider_key(db, job.user_id, job.provider)
        provider = get_provider(job.provider, api_key=user_api_key)
        raw_leads = await execute_search(provider=provider, filters=filters)

        # Step 3: Deduplication & Suppression check
        _update_progress(db, job, 55, "deduplicating")
        unique_leads = deduplicate_and_filter_suppressed(
            db=db,
            user_id=job.user_id,
            candidates=raw_leads,
            search_job_id=job.id,
        )
        matched_existing_count = (
            db.query(SearchJobLead)
            .filter(SearchJobLead.search_job_id == job.id)
            .count()
        )

        # Step 4: Scoring
        _update_progress(db, job, 75, "scoring_leads")
        scored_leads = await score_leads_batch(
            llm=llm, original_query=job.raw_query, leads=unique_leads
        )

        # Step 5: Enrichment
        _update_progress(db, job, 90, "enriching_leads")
        enriched_leads = await enrich_leads(
            llm=llm,
            original_query=job.raw_query,
            scored_leads=scored_leads,
            enabled=enrich,
            offer_context=job.offer_context,
        )

        # Step 6: Persist
        persist_leads_and_complete_job(
            db=db,
            job=job,
            enriched_leads=enriched_leads,
            matched_existing_count=matched_existing_count,
        )

    except Exception as exc:
        error_message = str(exc).strip() or type(exc).__name__
        logger.exception(
            "pipeline_execution_failed", job_id=job_id, error=error_message
        )
        job.status = SearchJobStatus.FAILED
        job.current_step = "failed"
        job.error_message = error_message
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
