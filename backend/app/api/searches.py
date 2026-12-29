"""Search job routes: query filter preview, job creation, status, and history."""

from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.agent.query_understanding import understand_query
from app.ai.factory import get_llm_client
from app.api.deps import get_current_user
from app.database import get_db
from app.models.lead import Lead
from app.models.search_job import SearchJob, SearchJobStatus
from app.models.search_job_lead import SearchJobLead
from app.models.user import User, UserProviderKey
from app.providers.base import ProviderConfigurationError
from app.providers.registry import get_provider
from app.schemas.search import (
    QueryParseRequest,
    QueryParseResponse,
    SearchJobCreateRequest,
    SearchJobOut,
)
from app.security import decrypt_secret
from app.worker import dispatch_search_job

router = APIRouter(prefix="/searches", tags=["Searches"])


@router.post("/parse", response_model=QueryParseResponse)
async def parse_query_preview(
    payload: QueryParseRequest,
    current_user: User = Depends(get_current_user),
) -> QueryParseResponse:
    """Convert natural language into editable structured filters before running search."""
    llm = get_llm_client()
    return await understand_query(llm=llm, query=payload.query, limit=payload.limit)


@router.post("", response_model=dict, status_code=status.HTTP_202_ACCEPTED)
def create_search_job(
    payload: SearchJobCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Validate provider configuration, create a search job, and dispatch execution."""
    key_row = (
        db.query(UserProviderKey)
        .filter(
            UserProviderKey.user_id == current_user.id,
            UserProviderKey.provider_name == payload.provider.lower(),
        )
        .first()
    )
    user_key = decrypt_secret(key_row.encrypted_api_key) if key_row else None

    try:
        get_provider(payload.provider, api_key=user_key)
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    filters_json = None
    if payload.parsed_filters is not None:
        filters_copy = payload.parsed_filters.model_copy(update={"limit": payload.limit})
        filters_json = filters_copy.model_dump()

    job = SearchJob(
        user_id=current_user.id,
        raw_query=payload.query.strip(),
        offer_context=(payload.offer_context or "").strip() or None,
        parsed_filters=filters_json,
        provider=payload.provider.lower().strip(),
        status=SearchJobStatus.PENDING,
        progress_pct=0,
        current_step="queued",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    dispatch_search_job(background_tasks, job_id=job.id, enrich=payload.enrich)

    return {
        "job_id": job.id,
        "job": SearchJobOut.model_validate(job),
    }


@router.get("", response_model=List[SearchJobOut])
def list_search_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[SearchJobOut]:
    """List search history for the authenticated user (newest first)."""
    jobs = (
        db.query(SearchJob)
        .filter(SearchJob.user_id == current_user.id)
        .order_by(SearchJob.created_at.desc())
        .limit(100)
        .all()
    )
    return [SearchJobOut.model_validate(j) for j in jobs]


@router.get("/{job_id}", response_model=SearchJobOut)
def get_search_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SearchJobOut:
    """Get status, progress, and parsed filters for a specific search job."""
    job = (
        db.query(SearchJob)
        .filter(SearchJob.id == job_id, SearchJob.user_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Search job not found.")
    return SearchJobOut.model_validate(job)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_search_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Delete one search-history record while preserving its saved leads."""
    job = (
        db.query(SearchJob)
        .filter(SearchJob.id == job_id, SearchJob.user_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Search job not found.",
        )
    if job.status in {SearchJobStatus.PENDING, SearchJobStatus.RUNNING}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A pending or running search cannot be deleted yet.",
        )
    db.query(SearchJobLead).filter(
        SearchJobLead.search_job_id == job.id
    ).delete(synchronize_session=False)
    db.query(Lead).filter(Lead.search_job_id == job.id).update(
        {Lead.search_job_id: None},
        synchronize_session=False,
    )
    db.delete(job)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
