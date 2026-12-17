"""routing tables

Revision ID: 0002_routing_tables
Revises: 0001_initial_schema
Create Date: 2026-12-17 00:10:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_routing_tables"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "routing_configs",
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
        sa.Column("strategy", sa.String(length=32), nullable=False),
        sa.Column("default_provider", sa.String(length=64), nullable=False),
        sa.Column("provider_configs", postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "routing_decisions",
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
        sa.Column("selected_provider", sa.String(length=64), nullable=False),
        sa.Column("selected_model", sa.String(length=128), nullable=False),
        sa.Column("strategy", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "routed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_routing_decisions_request_id",
        "routing_decisions",
        ["request_id"],
        unique=True,
    )
    op.create_index(
        "ix_routing_decisions_routed_at",
        "routing_decisions",
        ["routed_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_routing_decisions_routed_at", table_name="routing_decisions")
    op.drop_index("ix_routing_decisions_request_id", table_name="routing_decisions")
    op.drop_table("routing_decisions")
    op.drop_table("routing_configs")
