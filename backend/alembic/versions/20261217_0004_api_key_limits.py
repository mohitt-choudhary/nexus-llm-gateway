"""api key limits and metadata

Revision ID: 0004_api_key_limits
Revises: 0003_execution_logs
Create Date: 2026-12-17 00:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_api_key_limits"
down_revision: str | None = "0003_execution_logs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("api_keys", sa.Column("description", sa.Text(), nullable=True))
    op.add_column(
        "api_keys",
        sa.Column("rate_limit_rpm", sa.Integer(), server_default="60", nullable=False),
    )
    op.add_column(
        "api_keys",
        sa.Column("daily_quota", sa.Integer(), server_default="1000", nullable=False),
    )
    op.add_column(
        "api_keys",
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("api_keys", "revoked_at")
    op.drop_column("api_keys", "daily_quota")
    op.drop_column("api_keys", "rate_limit_rpm")
    op.drop_column("api_keys", "description")
