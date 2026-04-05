# AI-Powered Smart Service Request Platform

A production-style starter platform for handling high-volume service requests with AI-driven triage, GenAI response generation, and real-time operational updates.

## What This Demonstrates

- AI-assisted prioritization and team routing
- Real-time event streaming for request lifecycle updates
- Microservice architecture with independent deployable services
- Optional GenAI integration (OpenAI) with local fallback logic
- Docker-first local deployment workflow

## Architecture

- `request-service` (FastAPI + SQLite):
  - Receives and stores service requests
  - Calls AI service for triage decisions
  - Publishes lifecycle events to Redis Pub/Sub
- `ai-service` (FastAPI):
  - Calculates priority, confidence, routing team, and labels
  - Generates customer-facing draft responses
  - Uses OpenAI when API key is configured, otherwise deterministic fallback
- `notification-service` (FastAPI + WebSocket):
  - Subscribes to Redis events
  - Pushes events to connected WebSocket clients in real time
- `redis`:
  - Event bus for inter-service communication

## Quick Start (Docker)

1. Copy environment file:
   - `cp .env.example .env`
2. (Optional) set `OPENAI_API_KEY` in `.env`
3. Start all services:
   - `docker compose up --build`

## Service Endpoints

- Request Service: `http://localhost:8001`
  - `POST /requests`
  - `GET /requests`
  - `GET /requests/{request_id}`
  - `PATCH /requests/{request_id}/status`
  - `POST /requests/{request_id}/generate-response`
- AI Service: `http://localhost:8002`
  - `POST /triage`
  - `POST /generate-response`
- Notification Service: `http://localhost:8003`
  - `GET /events/latest`
  - `WS /ws`

## Sample Request Flow

### 1) Create a request

```bash
curl -X POST http://localhost:8001/requests \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Production payment failures",
    "description": "Customers cannot complete card checkout for the last 15 minutes.",
    "category": "payments",
    "reporter": "ops@company.com"
  }'
```

### 2) Subscribe to real-time updates

Use any WebSocket client to connect:

- `ws://localhost:8003/ws`

### 3) Update status

```bash
curl -X PATCH http://localhost:8001/requests/<REQUEST_ID>/status \
  -H "Content-Type: application/json" \
  -d '{"status": "IN_PROGRESS"}'
```

### 4) Generate AI response draft

```bash
curl -X POST http://localhost:8001/requests/<REQUEST_ID>/generate-response
```

## Local Development (without Docker)

Run each service in separate terminals:

- `cd services/ai-service && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8002`
- `cd services/request-service && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8001`
- `cd services/notification-service && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8003`
- Redis: `docker run --rm -p 6379:6379 redis:7-alpine`

## Agentic Behavior Included

The AI triage pipeline applies agent-like decision steps:

1. Parse request signals (keywords, urgency hints, category)
2. Determine priority score and confidence
3. Route to an owning team
4. Produce structured rationale and actionable labels
5. Escalate automatically when critical patterns are detected

## Next Enhancements

- Add authentication and role-based access
- Persist events in Kafka/PostgreSQL for analytics
- Add policy-based LLM guardrails and observability
- Integrate with Slack/Email/ITSM systems
