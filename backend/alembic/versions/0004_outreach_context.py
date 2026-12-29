"""Add per-search offer context and conversation angle.

Revision ID: 0004_outreach_context
Revises: 0003_lead_research_insights
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0004_outreach_context"
down_revision: Union[str, None] = "0003_lead_research_insights"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("search_jobs", sa.Column("offer_context", sa.Text(), nullable=True))
    op.add_column("leads", sa.Column("conversation_angle", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("leads", "conversation_angle")
    op.drop_column("search_jobs", "offer_context")
