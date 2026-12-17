from datetime import datetime

from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class RoutingConfig(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted gateway routing configuration."""

    __tablename__ = "routing_configs"

    strategy: Mapped[str] = mapped_column(String(32), default="priority", nullable=False)
    default_provider: Mapped[str] = mapped_column(String(64), default="gemini", nullable=False)
    provider_configs: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class RoutingDecision(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Audit record of a routing decision for a request."""

    __tablename__ = "routing_decisions"
    __table_args__ = (
        Index("ix_routing_decisions_request_id", "request_id", unique=True),
        Index("ix_routing_decisions_routed_at", "routed_at"),
    )

    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    selected_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    selected_model: Mapped[str] = mapped_column(String(128), nullable=False)
    strategy: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    routed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
