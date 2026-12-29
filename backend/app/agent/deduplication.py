"""Step 3: Deduplication & GDPR/DPDP suppression filtering."""

from typing import List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.logging_config import get_logger
from app.models.lead import Lead
from app.models.search_job_lead import SearchJobLead
from app.models.suppression import SuppressionEntry
from app.providers.base import RawLead

logger = get_logger(__name__)


def _norm_email(email: Optional[str]) -> Optional[str]:
    if not email:
        return None
    cleaned = email.strip().lower()
    return cleaned or None


def _norm_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    cleaned = url.strip().rstrip("/").lower()
    return cleaned or None


def _norm_name_company(
    full_name: Optional[str], company: Optional[str]
) -> Optional[Tuple[str, str]]:
    name_clean = (full_name or "").strip().lower()
    comp_clean = (company or "").strip().lower()
    if not name_clean or not comp_clean:
        return None
    return (name_clean, comp_clean)


def deduplicate_and_filter_suppressed(
    db: Session,
    user_id: int,
    candidates: List[RawLead],
    search_job_id: Optional[int] = None,
) -> List[RawLead]:
    """Remove duplicates, link existing matches to a search, and apply suppression."""
    logger.info(
        "agent_step_dedup_start",
        user_id=user_id,
        candidate_count=len(candidates),
    )

    suppressed_rows = (
        db.query(SuppressionEntry)
        .filter(SuppressionEntry.user_id == user_id)
        .all()
    )
    suppressed_emails: Set[str] = {
        e for row in suppressed_rows if (e := _norm_email(row.email))
    }
    suppressed_urls: Set[str] = {
        u for row in suppressed_rows if (u := _norm_url(row.linkedin_url))
    }

    existing_leads = (
        db.query(Lead.id, Lead.email, Lead.linkedin_url, Lead.full_name, Lead.company)
        .filter(Lead.user_id == user_id)
        .all()
    )
    seen_emails: Set[str] = set()
    seen_urls: Set[str] = set()
    seen_name_company: Set[Tuple[str, str]] = set()
    leads_by_email: dict[str, int] = {}
    leads_by_url: dict[str, int] = {}
    leads_by_name_company: dict[Tuple[str, str], int] = {}

    for lead_id, email, url, name, company in existing_leads:
        if e := _norm_email(email):
            seen_emails.add(e)
            leads_by_email.setdefault(e, lead_id)
        if u := _norm_url(url):
            seen_urls.add(u)
            leads_by_url.setdefault(u, lead_id)
        if nc := _norm_name_company(name, company):
            seen_name_company.add(nc)
            leads_by_name_company.setdefault(nc, lead_id)

    linked_lead_ids: Set[int] = set()
    if search_job_id is not None:
        linked_lead_ids = {
            lead_id
            for (lead_id,) in db.query(SearchJobLead.lead_id)
            .filter(SearchJobLead.search_job_id == search_job_id)
            .all()
        }

    unique_leads: List[RawLead] = []
    skipped_suppressed = 0
    skipped_duplicates = 0

    for raw in candidates:
        email_n = _norm_email(raw.email)
        url_n = _norm_url(raw.linkedin_url)
        nc_n = _norm_name_company(raw.full_name, raw.company)

        # Normalize blank fields to None so DB unique constraints never collide on ""
        raw.email = email_n
        raw.linkedin_url = (
            raw.linkedin_url.strip()
            if raw.linkedin_url and raw.linkedin_url.strip()
            else None
        )

        if (email_n and email_n in suppressed_emails) or (
            url_n and url_n in suppressed_urls
        ):
            skipped_suppressed += 1
            continue

        if (
            (email_n and email_n in seen_emails)
            or (url_n and url_n in seen_urls)
            or (nc_n and nc_n in seen_name_company)
        ):
            existing_lead_id = leads_by_url.get(url_n) if url_n else None
            if existing_lead_id is None and email_n:
                existing_lead_id = leads_by_email.get(email_n)
            if existing_lead_id is None and nc_n:
                existing_lead_id = leads_by_name_company.get(nc_n)
            if (
                search_job_id is not None
                and existing_lead_id is not None
                and existing_lead_id not in linked_lead_ids
            ):
                db.add(
                    SearchJobLead(
                        search_job_id=search_job_id,
                        lead_id=existing_lead_id,
                    )
                )
                linked_lead_ids.add(existing_lead_id)
            skipped_duplicates += 1
            continue

        if email_n:
            seen_emails.add(email_n)
        if url_n:
            seen_urls.add(url_n)
        if nc_n:
            seen_name_company.add(nc_n)

        unique_leads.append(raw)

    logger.info(
        "agent_step_dedup_done",
        kept=len(unique_leads),
        skipped_suppressed=skipped_suppressed,
        skipped_duplicates=skipped_duplicates,
        linked_existing_leads=len(linked_lead_ids),
    )
    if search_job_id is not None:
        db.flush()
    return unique_leads
