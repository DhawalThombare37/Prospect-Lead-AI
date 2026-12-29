"""Lead management routes: list, filter, sort, export, status update, notes, delete."""

import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.lead import Lead, LeadNote, LeadStatus
from app.models.search_job_lead import SearchJobLead
from app.models.user import User
from app.schemas.lead import (
    LeadBulkDeleteRequest,
    LeadBulkStatusUpdate,
    LeadDetailOut,
    LeadListResponse,
    LeadNoteOut,
    LeadOut,
    LeadUpdateRequest,
    NoteCreateRequest,
)
from app.services.export_service import leads_to_csv_bytes, leads_to_xlsx_bytes

router = APIRouter(prefix="/leads", tags=["Leads"])


def _delete_leads(
    db: Session,
    user_id: int,
    lead_ids: list[int] | None = None,
) -> int:
    """Delete leads, notes, and search links without creating suppressions."""
    owned_ids = select(Lead.id).where(Lead.user_id == user_id)
    if lead_ids is not None:
        owned_ids = owned_ids.where(Lead.id.in_(lead_ids))

    db.query(LeadNote).filter(LeadNote.lead_id.in_(owned_ids)).delete(
        synchronize_session=False
    )
    db.query(SearchJobLead).filter(SearchJobLead.lead_id.in_(owned_ids)).delete(
        synchronize_session=False
    )
    deleted = (
        db.query(Lead)
        .filter(Lead.user_id == user_id, Lead.id.in_(owned_ids))
        .delete(synchronize_session=False)
    )
    db.commit()
    return deleted


def _apply_lead_filters(
    query,
    user_id: int,
    lead_status: Optional[LeadStatus],
    min_score: Optional[int],
    search: Optional[str],
    search_job_id: Optional[int],
    source: Optional[str],
):
    q = query.filter(Lead.user_id == user_id)
    if lead_status is not None:
        q = q.filter(Lead.status == lead_status)
    if min_score is not None:
        q = q.filter(Lead.score >= min_score)
    if source and source.strip():
        q = q.filter(func.lower(Lead.source) == source.strip().lower())
    if search_job_id is not None:
        matched_search_job = exists().where(
            SearchJobLead.search_job_id == search_job_id,
            SearchJobLead.lead_id == Lead.id,
        )
        q = q.filter(or_(Lead.search_job_id == search_job_id, matched_search_job))
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Lead.full_name.ilike(term),
                Lead.job_title.ilike(term),
                Lead.company.ilike(term),
                Lead.industry.ilike(term),
                Lead.location.ilike(term),
                Lead.email.ilike(term),
            )
        )
    return q


def _apply_sort(query, sort: str):
    mapping = {
        "score_desc": Lead.score.desc(),
        "score_asc": Lead.score.asc(),
        "created_desc": Lead.created_at.desc(),
        "created_asc": Lead.created_at.asc(),
        "name_asc": Lead.full_name.asc(),
        "company_asc": Lead.company.asc(),
    }
    return query.order_by(mapping.get(sort, Lead.score.desc()), Lead.id.desc())


@router.get("/sources", response_model=list[str])
def list_lead_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[str]:
    """List distinct lead sources for the authenticated user."""
    rows = (
        db.query(Lead.source)
        .filter(Lead.user_id == current_user.id)
        .distinct()
        .order_by(Lead.source.asc())
        .all()
    )
    return [source for (source,) in rows]


@router.get("", response_model=LeadListResponse)
def list_leads(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[LeadStatus] = Query(default=None, alias="status"),
    min_score: Optional[int] = Query(default=None, ge=0, le=100),
    search: Optional[str] = Query(default=None),
    search_job_id: Optional[int] = Query(default=None),
    source: Optional[str] = Query(default=None, min_length=1, max_length=64),
    sort: str = Query(default="score_desc"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LeadListResponse:
    """List paginated leads with filtering and sorting."""
    base_q = _apply_lead_filters(
        db.query(Lead),
        user_id=current_user.id,
        lead_status=status_filter,
        min_score=min_score,
        search=search,
        search_job_id=search_job_id,
        source=source,
    )
    total = base_q.count()
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    items = (
        _apply_sort(base_q, sort)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return LeadListResponse(
        items=[LeadOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/export")
def export_leads(
    format: str = Query(default="csv", pattern="^(csv|xlsx)$"),
    status_filter: Optional[LeadStatus] = Query(default=None, alias="status"),
    min_score: Optional[int] = Query(default=None, ge=0, le=100),
    search: Optional[str] = Query(default=None),
    search_job_id: Optional[int] = Query(default=None),
    source: Optional[str] = Query(default=None, min_length=1, max_length=64),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Export filtered leads as CSV or XLSX."""
    q = _apply_lead_filters(
        db.query(Lead),
        user_id=current_user.id,
        lead_status=status_filter,
        min_score=min_score,
        search=search,
        search_job_id=search_job_id,
        source=source,
    )
    leads = _apply_sort(q, "score_desc").all()

    if format == "xlsx":
        content = leads_to_xlsx_bytes(leads)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="leads.xlsx"'},
        )

    content = leads_to_csv_bytes(leads)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="leads.csv"'},
    )


@router.patch("/bulk-status", response_model=dict)
def bulk_update_lead_status(
    payload: LeadBulkStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Update status for multiple selected leads belonging to the user."""
    updated = (
        db.query(Lead)
        .filter(Lead.user_id == current_user.id, Lead.id.in_(payload.lead_ids))
        .update({"status": payload.status}, synchronize_session=False)
    )
    db.commit()
    return {"updated": updated}


@router.post("/bulk-delete", response_model=dict)
def bulk_delete_leads(
    payload: LeadBulkDeleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Permanently delete selected leads owned by the authenticated user."""
    deleted = _delete_leads(db, current_user.id, payload.lead_ids)
    return {"deleted": deleted}


@router.delete("", response_model=dict)
def delete_all_leads(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Permanently delete all leads owned by the authenticated user."""
    deleted = _delete_leads(db, current_user.id)
    return {"deleted": deleted}


@router.get("/{lead_id}", response_model=LeadDetailOut)
def get_lead_detail(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LeadDetailOut:
    """Retrieve full details and notes for a single lead."""
    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.user_id == current_user.id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    return LeadDetailOut.model_validate(lead)


@router.patch("/{lead_id}", response_model=LeadOut)
def update_lead_status(
    lead_id: int,
    payload: LeadUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LeadOut:
    """Update the workflow status of a lead."""
    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.user_id == current_user.id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    lead.status = payload.status
    db.commit()
    db.refresh(lead)
    return LeadOut.model_validate(lead)


@router.post("/{lead_id}/notes", response_model=LeadNoteOut, status_code=status.HTTP_201_CREATED)
def add_lead_note(
    lead_id: int,
    payload: NoteCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LeadNoteOut:
    """Attach a note to a lead."""
    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.user_id == current_user.id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    note = LeadNote(lead_id=lead.id, note=payload.note.strip())
    db.add(note)
    db.commit()
    db.refresh(note)
    return LeadNoteOut.model_validate(note)


@router.delete("/{lead_id}/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead_note(
    lead_id: int,
    note_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Delete one note attached to a lead owned by the authenticated user."""
    note = (
        db.query(LeadNote)
        .join(Lead, Lead.id == LeadNote.lead_id)
        .filter(
            Lead.id == lead_id,
            Lead.user_id == current_user.id,
            LeadNote.id == note_id,
        )
        .first()
    )
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")
    db.delete(note)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Delete a lead permanently without adding it to the suppression list."""
    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.user_id == current_user.id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    db.query(SearchJobLead).filter(SearchJobLead.lead_id == lead.id).delete(
        synchronize_session=False
    )
    db.delete(lead)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
