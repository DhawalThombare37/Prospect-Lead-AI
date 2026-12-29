"""Association between a search job and leads returned by that search."""

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SearchJobLead(Base):
    """Link a search result to an existing lead without creating a duplicate."""

    __tablename__ = "search_job_leads"

    search_job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("search_jobs.id", ondelete="CASCADE"), primary_key=True
    )
    lead_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("leads.id", ondelete="CASCADE"), primary_key=True
    )
