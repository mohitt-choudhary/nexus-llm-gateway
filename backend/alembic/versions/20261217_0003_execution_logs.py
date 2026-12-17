"""execution logs table

Revision ID: 0003_execution_logs
Revises: 0002_routing_tables
Create Date: 2026-12-17 00:20:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_execution_logs"
down_revision: str | None = "0002_routing_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "execution_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("original_provider", sa.String(length=64), nullable=False),
        sa.Column("final_provider", sa.String(length=64), nullable=True),
        sa.Column("attempted_providers", postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("fallback_occurred", sa.Boolean(), nullable=False),
        sa.Column("fallback_reason", sa.Text(), nullable=True),
        sa.Column("final_status", sa.String(length=32), nullable=False),
        sa.Column("failure_category", sa.String(length=64), nullable=True),
        sa.Column("total_duration_ms", sa.Integer(), nullable=False),
        sa.Column("attempts", postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_execution_logs_request_id",
        "execution_logs",
        ["request_id"],
        unique=True,
    )
    op.create_index(
        "ix_execution_logs_created_at",
        "execution_logs",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_execution_logs_created_at", table_name="execution_logs")
    op.drop_index("ix_execution_logs_request_id", table_name="execution_logs")
    op.drop_table("execution_logs")
