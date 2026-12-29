"""Link existing leads to additional search jobs.

Revision ID: 0002_search_job_leads
Revises: 0001_initial_schema
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0002_search_job_leads"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "search_job_leads",
        sa.Column("search_job_id", sa.Integer(), nullable=False),
        sa.Column("lead_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["search_job_id"], ["search_jobs.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("search_job_id", "lead_id"),
    )


def downgrade() -> None:
    op.drop_table("search_job_leads")
