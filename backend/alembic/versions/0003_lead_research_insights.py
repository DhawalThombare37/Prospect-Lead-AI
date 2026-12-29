"""Store lead fit and timing research with source evidence.

Revision ID: 0003_lead_research_insights
Revises: 0002_search_job_leads
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0003_lead_research_insights"
down_revision: Union[str, None] = "0002_search_job_leads"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("fit_analysis", sa.Text(), nullable=True))
    op.add_column("leads", sa.Column("timing_signal", sa.Text(), nullable=True))
    op.add_column("leads", sa.Column("evidence", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("leads", "evidence")
    op.drop_column("leads", "timing_signal")
    op.drop_column("leads", "fit_analysis")
