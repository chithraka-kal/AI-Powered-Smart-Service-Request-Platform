from __future__ import annotations

import json
import os
from typing import Any

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CHANNEL = "service_events"


class EventPublisher:
    def __init__(self) -> None:
        self.client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

    def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        message = {
            "event_type": event_type,
            "payload": payload,
        }
        self.client.publish(CHANNEL, json.dumps(message))
