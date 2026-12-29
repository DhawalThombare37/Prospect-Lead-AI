"""Unit tests for deduplication and GDPR/DPDP suppression filtering."""

from sqlalchemy.orm import Session

from app.agent.deduplication import deduplicate_and_filter_suppressed
from app.models.lead import Lead, LeadStatus
from app.models.suppression import SuppressionEntry
from app.models.user import User
from app.providers.base import RawLead


def test_deduplicates_across_email_url_and_name_company(
    db_session: Session, sample_user: User
) -> None:
    existing = Lead(
        user_id=sample_user.id,
        full_name="Aarav Kulkarni",
        job_title="CTO",
        company="CloudPulse SaaS",
        email="aarav@cloudpulse.io",
        linkedin_url="https://example.com/profiles/aarav",
        source="mock",
        status=LeadStatus.NEW,
    )
    db_session.add(existing)
    db_session.commit()

    candidates = [
        # Duplicate by email (case-insensitive)
        RawLead(
            full_name="A. Kulkarni",
            company="Other Co",
            email="AARAV@cloudpulse.io",
            source="mock",
        ),
        # Duplicate by URL (trailing slash variant)
        RawLead(
            full_name="Someone Else",
            company="Other Co",
            linkedin_url="https://example.com/profiles/aarav/",
            source="mock",
        ),
        # Duplicate by name + company
        RawLead(
            full_name="aarav kulkarni",
            company="CloudPulse SaaS",
            email="newemail@cloudpulse.io",
            source="mock",
        ),
        # In-batch duplicate (same email twice)
        RawLead(
            full_name="Meera Deshmukh",
            company="StackFlow",
            email="meera@stackflow.io",
            source="mock",
        ),
        RawLead(
            full_name="Meera D.",
            company="StackFlow",
            email="meera@stackflow.io",
            source="mock",
        ),
    ]

    kept = deduplicate_and_filter_suppressed(db_session, sample_user.id, candidates)
    assert len(kept) == 1
    assert kept[0].full_name == "Meera Deshmukh"


def test_skips_suppressed_contacts(db_session: Session, sample_user: User) -> None:
    db_session.add_all(
        [
            SuppressionEntry(user_id=sample_user.id, email="blocked@company.com"),
            SuppressionEntry(
                user_id=sample_user.id,
                linkedin_url="https://example.com/profiles/optout",
            ),
        ]
    )
    db_session.commit()

    candidates = [
        RawLead(
            full_name="Blocked Email",
            email="BLOCKED@company.com",
            source="mock",
        ),
        RawLead(
            full_name="Blocked URL",
            linkedin_url="https://example.com/profiles/optout/",
            source="mock",
        ),
        RawLead(
            full_name="Allowed Lead",
            email="allowed@company.com",
            linkedin_url="https://example.com/profiles/allowed",
            source="mock",
        ),
    ]

    kept = deduplicate_and_filter_suppressed(db_session, sample_user.id, candidates)
    assert len(kept) == 1
    assert kept[0].full_name == "Allowed Lead"
