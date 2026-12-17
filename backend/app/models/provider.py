from sqlalchemy import Boolean, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Provider(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents a configured LLM provider (e.g., OpenAI, Anthropic, Google)."""

    __tablename__ = "providers"
    __table_args__ = (
        Index("ix_providers_name", "name", unique=True),
        Index("ix_providers_is_active", "is_active"),
    )

    name: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    base_url: Mapped[str] = mapped_column(String(512), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=100, nullable=False)

    request_logs = relationship("RequestLog", back_populates="provider", lazy="selectin")
    usage_records = relationship("UsageRecord", back_populates="provider", lazy="selectin")
