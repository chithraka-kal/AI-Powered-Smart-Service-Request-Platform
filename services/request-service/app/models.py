from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class RequestStatus(str, enum.Enum):
    NEW = "NEW"
    TRIAGED = "TRIAGED"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"


class ServiceRequest(Base):
    __tablename__ = "service_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(100), default="general")
    reporter: Mapped[str] = mapped_column(String(200), default="unknown")
    status: Mapped[str] = mapped_column(String(32), default=RequestStatus.NEW.value)

    priority: Mapped[int] = mapped_column(Integer, default=50)
    confidence: Mapped[int] = mapped_column(Integer, default=0)
    assigned_team: Mapped[str] = mapped_column(String(120), default="service-desk")
    labels: Mapped[str] = mapped_column(Text, default="general")
    ai_rationale: Mapped[str] = mapped_column(Text, default="")
    escalate: Mapped[str] = mapped_column(String(5), default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
