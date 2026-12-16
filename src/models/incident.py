from typing import Any
from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Text, DateTime, func, Index, text
from sqlalchemy.dialects.postgresql import JSONB

from src.core.database import Base


class Incident(Base):
    __tablename__ = 'incidents'
    __table_args__= (
        Index("uq_active_incident_fingerprint", "fingerprint", unique=True, postgresql_where=text("status != 'closed'"))
    ,)
    id: Mapped[int] = mapped_column(primary_key=True)
    fingerprint: Mapped[str] = mapped_column(index=True)
    service_name: Mapped[str] = mapped_column(String(255), nullable=False)
    environment: Mapped[str] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(255))
    severity: Mapped[str] = mapped_column(String(50))
    raw_log: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(default="open")
    occurrences_count: Mapped[int] = mapped_column(default=1)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now())
    review: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

class OutboxEvent(Base):
    __tablename__ = 'outbox_events'
    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str] = mapped_column(String(255), nullable=False)
    payload: Mapped[dict[str,Any]] = mapped_column(JSONB, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())