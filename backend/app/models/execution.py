from sqlalchemy import Boolean, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class ExecutionLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted execution trace including retries and provider fallbacks."""

    __tablename__ = "execution_logs"
    __table_args__ = (
        Index("ix_execution_logs_request_id", "request_id", unique=True),
        Index("ix_execution_logs_created_at", "created_at"),
    )

    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    original_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    final_provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    attempted_providers: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    fallback_occurred: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fallback_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    final_status: Mapped[str] = mapped_column(String(32), nullable=False)
    failure_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    total_duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    attempts: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
