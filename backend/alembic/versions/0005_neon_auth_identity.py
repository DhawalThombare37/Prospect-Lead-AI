"""Link local application users to Neon Auth identities.

Revision ID: 0005_neon_auth_identity
Revises: 0004_outreach_context
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0005_neon_auth_identity"
down_revision: Union[str, None] = "0004_outreach_context"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("neon_auth_user_id", sa.String(length=255), nullable=True),
    )
    op.create_index(
        "ix_users_neon_auth_user_id",
        "users",
        ["neon_auth_user_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_users_neon_auth_user_id", table_name="users")
    op.drop_column("users", "neon_auth_user_id")
