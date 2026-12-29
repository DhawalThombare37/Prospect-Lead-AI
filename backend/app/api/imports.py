"""Compliant CSV import endpoint (Sales Navigator / LinkedIn / spreadsheet exports)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.agent.deduplication import deduplicate_and_filter_suppressed
from app.agent.enrichment import enrich_leads
from app.agent.persist import persist_leads_and_complete_job
from app.agent.scoring import score_leads_batch
from app.ai.factory import get_llm_client
from app.api.deps import get_current_user
from app.database import get_db
from app.models.search_job import SearchJob, SearchJobStatus
from app.models.user import User
from app.providers.csv_provider import parse_csv_leads
from app.schemas.search import SearchJobOut

router = APIRouter(prefix="/import", tags=["Imports"])


@router.post("/csv", response_model=dict, status_code=status.HTTP_201_CREATED)
async def import_csv_leads(
    file: UploadFile = File(...),
    target_query: str = Form(default="B2B decision makers"),
    enrich: bool = Form(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Import, deduplicate, score, and optionally enrich leads from an uploaded CSV."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a valid .csv file.",
        )

    raw_bytes = await file.read()
    try:
        csv_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        csv_text = raw_bytes.decode("latin-1")

    raw_leads = parse_csv_leads(csv_text, source_name="csv")
    if not raw_leads:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid leads found in the uploaded CSV. Ensure a Full Name (or First/Last Name) column is present.",
        )

    job = SearchJob(
        user_id=current_user.id,
        raw_query=f"CSV Import ({file.filename}): {target_query}",
        parsed_filters=None,
        provider="csv",
        status=SearchJobStatus.RUNNING,
        progress_pct=20,
        current_step="deduplicating",
        created_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    unique_leads = deduplicate_and_filter_suppressed(
        db=db, user_id=current_user.id, candidates=raw_leads
    )
    llm = get_llm_client()
    scored = await score_leads_batch(llm=llm, original_query=target_query, leads=unique_leads)
    enriched = await enrich_leads(
        llm=llm, original_query=target_query, scored_leads=scored, enabled=enrich
    )
    saved_count = persist_leads_and_complete_job(db=db, job=job, enriched_leads=enriched)
    db.refresh(job)

    return {
        "imported_count": saved_count,
        "skipped_count": len(raw_leads) - saved_count,
        "job": SearchJobOut.model_validate(job),
    }
