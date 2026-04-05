from __future__ import annotations

import asyncio
import json
import os
from collections import deque

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from redis import asyncio as redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CHANNEL = "service_events"

app = FastAPI(title="Notification Service", version="1.0.0")
latest_events: deque[dict] = deque(maxlen=100)


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.connections:
            self.connections.remove(websocket)

    async def broadcast(self, message: dict) -> None:
        stale_connections: list[WebSocket] = []
        for ws in self.connections:
            try:
                await ws.send_json(message)
            except Exception:
                stale_connections.append(ws)

        for ws in stale_connections:
            self.disconnect(ws)


manager = ConnectionManager()
subscriber_task: asyncio.Task | None = None


async def _redis_listener() -> None:
    client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    pubsub = client.pubsub(ignore_subscribe_messages=True)
    await pubsub.subscribe(CHANNEL)

    try:
        async for raw in pubsub.listen():
            if raw.get("type") != "message":
                continue
            try:
                payload = json.loads(raw.get("data", "{}"))
            except json.JSONDecodeError:
                continue

            latest_events.appendleft(payload)
            await manager.broadcast(payload)
    finally:
        await pubsub.unsubscribe(CHANNEL)
        await pubsub.close()
        await client.aclose()


@app.on_event("startup")
async def startup() -> None:
    global subscriber_task
    subscriber_task = asyncio.create_task(_redis_listener())


@app.on_event("shutdown")
async def shutdown() -> None:
    global subscriber_task
    if subscriber_task:
        subscriber_task.cancel()
        try:
            await subscriber_task
        except asyncio.CancelledError:
            pass


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/events/latest")
async def get_latest_events() -> list[dict]:
    return list(latest_events)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
