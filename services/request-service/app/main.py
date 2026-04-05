from __future__ import annotations

import os

import httpx
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.events import EventPublisher
from app.models import RequestStatus, ServiceRequest
from app.schemas import CreateRequestIn, ResponseDraftOut, ServiceRequestOut, UpdateStatusIn

AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://localhost:8002")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Request Service", version="1.0.0")
publisher = EventPublisher()


async def _triage(payload: CreateRequestIn) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            f"{AI_SERVICE_URL}/triage",
            json={
                "title": payload.title,
                "description": payload.description,
                "category": payload.category,
            },
        )
        response.raise_for_status()
        return response.json()


async def _generate_response(obj: ServiceRequest) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            f"{AI_SERVICE_URL}/generate-response",
            json={
                "title": obj.title,
                "description": obj.description,
                "status": obj.status,
                "assigned_team": obj.assigned_team,
                "priority": obj.priority,
            },
        )
        response.raise_for_status()
        return response.json()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/requests", response_model=ServiceRequestOut)
async def create_request(payload: CreateRequestIn, db: Session = Depends(get_db)) -> ServiceRequestOut:
    triage = await _triage(payload)

    req = ServiceRequest(
        title=payload.title,
        description=payload.description,
        category=payload.category,
        reporter=payload.reporter,
        status=RequestStatus.TRIAGED.value,
        priority=triage["priority"],
        confidence=int(triage["confidence"] * 100),
        assigned_team=triage["assigned_team"],
        labels=",".join(triage["labels"]),
        ai_rationale=triage["rationale"],
        escalate="true" if triage["escalate"] else "false",
    )

    db.add(req)
    db.commit()
    db.refresh(req)

    publisher.publish(
        event_type="request.created",
        payload={
            "id": req.id,
            "title": req.title,
            "status": req.status,
            "priority": req.priority,
            "assigned_team": req.assigned_team,
            "escalate": req.escalate == "true",
        },
    )

    return ServiceRequestOut.from_model(req)


@app.get("/requests", response_model=list[ServiceRequestOut])
async def list_requests(db: Session = Depends(get_db)) -> list[ServiceRequestOut]:
    rows = db.query(ServiceRequest).order_by(ServiceRequest.created_at.desc()).all()
    return [ServiceRequestOut.from_model(row) for row in rows]


@app.get("/requests/{request_id}", response_model=ServiceRequestOut)
async def get_request(request_id: str, db: Session = Depends(get_db)) -> ServiceRequestOut:
    row = db.query(ServiceRequest).filter(ServiceRequest.id == request_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Request not found")
    return ServiceRequestOut.from_model(row)


@app.patch("/requests/{request_id}/status", response_model=ServiceRequestOut)
async def update_status(
    request_id: str,
    payload: UpdateStatusIn,
    db: Session = Depends(get_db),
) -> ServiceRequestOut:
    row = db.query(ServiceRequest).filter(ServiceRequest.id == request_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Request not found")

    row.status = payload.status.value
    db.add(row)
    db.commit()
    db.refresh(row)

    publisher.publish(
        event_type="request.status_changed",
        payload={
            "id": row.id,
            "status": row.status,
            "assigned_team": row.assigned_team,
        },
    )

    return ServiceRequestOut.from_model(row)


@app.post("/requests/{request_id}/generate-response", response_model=ResponseDraftOut)
async def generate_response(request_id: str, db: Session = Depends(get_db)) -> ResponseDraftOut:
    row = db.query(ServiceRequest).filter(ServiceRequest.id == request_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Request not found")

    draft = await _generate_response(row)

    publisher.publish(
        event_type="request.response_generated",
        payload={
            "id": row.id,
            "channel": draft["channel"],
        },
    )

    return ResponseDraftOut(**draft)
