from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models import RequestStatus


class CreateRequestIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=4000)
    category: str = Field(default="general", max_length=100)
    reporter: str = Field(default="unknown", max_length=200)


class UpdateStatusIn(BaseModel):
    status: RequestStatus


class ServiceRequestOut(BaseModel):
    id: str
    title: str
    description: str
    category: str
    reporter: str
    status: str
    priority: int
    confidence: int
    assigned_team: str
    labels: list[str]
    ai_rationale: str
    escalate: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, obj) -> "ServiceRequestOut":
        return cls(
            id=obj.id,
            title=obj.title,
            description=obj.description,
            category=obj.category,
            reporter=obj.reporter,
            status=obj.status,
            priority=obj.priority,
            confidence=obj.confidence,
            assigned_team=obj.assigned_team,
            labels=[item for item in obj.labels.split(",") if item],
            ai_rationale=obj.ai_rationale,
            escalate=obj.escalate.lower() == "true",
            created_at=obj.created_at,
            updated_at=obj.updated_at,
        )


class ResponseDraftOut(BaseModel):
    channel: str
    response: str
