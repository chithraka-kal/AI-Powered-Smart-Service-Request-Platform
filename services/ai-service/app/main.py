from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.logic import generate_response, triage_request

app = FastAPI(title="AI Service", version="1.0.0")


class TriageRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=4000)
    category: str = Field(default="general", max_length=100)


class TriageResponse(BaseModel):
    priority: int
    confidence: float
    assigned_team: str
    labels: list[str]
    escalate: bool
    rationale: str


class ResponseGenerationRequest(BaseModel):
    title: str
    description: str
    status: str
    assigned_team: str
    priority: int


class ResponseGenerationResponse(BaseModel):
    channel: str
    response: str


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/triage", response_model=TriageResponse)
async def triage(payload: TriageRequest) -> TriageResponse:
    return TriageResponse(**triage_request(payload.model_dump()))


@app.post("/generate-response", response_model=ResponseGenerationResponse)
async def generate(payload: ResponseGenerationRequest) -> ResponseGenerationResponse:
    return ResponseGenerationResponse(**generate_response(payload.model_dump()))
