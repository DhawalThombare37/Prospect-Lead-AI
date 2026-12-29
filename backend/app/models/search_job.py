"""SearchJob ORM model tracking AI lead generation pipeline execution."""

import enum
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SearchJobStatus(str, enum.Enum):
    """Execution states for a background lead search job."""

    PENDING = "pending"
    RUNNING = "running"
    NEEDS_CLARIFICATION = "needs_clarification"
    COMPLETED = "completed"
    FAILED = "failed"


class SearchJob(Base):
    """Represents a user's lead generation search run and progress."""

    __tablename__ = "search_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    raw_query: Mapped[str] = mapped_column(Text, nullable=False)
    offer_context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsed_filters: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[SearchJobStatus] = mapped_column(
        Enum(SearchJobStatus, values_callable=lambda e: [m.value for m in e]),
        default=SearchJobStatus.PENDING,
        nullable=False,
        index=True,
    )
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_step: Mapped[str] = mapped_column(String(100), default="queued", nullable=False)
    total_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    clarifying_questions: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user = relationship("User", back_populates="search_jobs")
    leads = relationship("Lead", back_populates="search_job")
