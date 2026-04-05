from __future__ import annotations

import os
from typing import Any

from openai import OpenAI

CRITICAL_TERMS = {
    "outage",
    "down",
    "breach",
    "security",
    "payment failure",
    "cannot login",
    "data loss",
    "production",
}

HIGH_TERMS = {
    "slow",
    "timeout",
    "error",
    "failed",
    "unavailable",
}

TEAM_ROUTING = {
    "payments": "payments-ops",
    "security": "security-response",
    "network": "network-sre",
    "auth": "identity-platform",
    "infrastructure": "platform-sre",
}


def _text_blob(title: str, description: str, category: str) -> str:
    return f"{title} {description} {category}".lower()


def _score_priority(text: str) -> int:
    score = 30

    for token in HIGH_TERMS:
        if token in text:
            score += 10

    for token in CRITICAL_TERMS:
        if token in text:
            score += 20

    if "customer" in text or "customers" in text:
        score += 8

    return max(1, min(score, 100))


def _determine_team(category: str, text: str) -> str:
    normalized = category.lower().strip()
    if normalized in TEAM_ROUTING:
        return TEAM_ROUTING[normalized]

    if "payment" in text:
        return "payments-ops"
    if "security" in text or "breach" in text:
        return "security-response"
    if "login" in text or "auth" in text:
        return "identity-platform"
    return "service-desk"


def _labels_from_text(text: str) -> list[str]:
    labels: list[str] = []
    if "customer" in text or "customers" in text:
        labels.append("customer-impact")
    if any(term in text for term in CRITICAL_TERMS):
        labels.append("critical-signal")
    if "security" in text or "breach" in text:
        labels.append("security")
    if "payment" in text:
        labels.append("payments")
    if not labels:
        labels.append("general")
    return labels


def triage_request(payload: dict[str, Any]) -> dict[str, Any]:
    title = payload.get("title", "")
    description = payload.get("description", "")
    category = payload.get("category", "general")

    text = _text_blob(title, description, category)
    priority = _score_priority(text)
    team = _determine_team(category, text)
    labels = _labels_from_text(text)

    escalation = priority >= 85
    confidence = round(min(0.98, 0.55 + (priority / 200)), 2)

    rationale = (
        f"Priority {priority} derived from detected risk signals in request text. "
        f"Routed to {team} based on category/keyword analysis."
    )

    return {
        "priority": priority,
        "confidence": confidence,
        "assigned_team": team,
        "labels": labels,
        "escalate": escalation,
        "rationale": rationale,
    }


def generate_local_response(payload: dict[str, Any]) -> str:
    title = payload.get("title", "Service issue")
    status = payload.get("status", "NEW")
    team = payload.get("assigned_team", "service-desk")
    eta = payload.get("eta", "within 60 minutes")

    return (
        f"Thanks for reporting '{title}'. "
        f"Current status is {status}. The issue is owned by {team}, "
        f"and our next update will be provided {eta}. "
        "If the impact increases, please reply with additional details and affected users."
    )


def generate_response(payload: dict[str, Any]) -> dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    if not api_key:
        return {
            "channel": "local-fallback",
            "response": generate_local_response(payload),
        }

    client = OpenAI(api_key=api_key)

    prompt = (
        "You are an enterprise incident communication assistant. "
        "Write a concise, professional customer update in 2-3 sentences. "
        "Avoid hallucinations and only use provided facts."
    )

    content = (
        f"Request title: {payload.get('title', '')}\n"
        f"Description: {payload.get('description', '')}\n"
        f"Status: {payload.get('status', 'NEW')}\n"
        f"Assigned team: {payload.get('assigned_team', 'service-desk')}\n"
        f"Priority: {payload.get('priority', 50)}"
    )

    completion = client.chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": content},
        ],
    )

    response_text = completion.choices[0].message.content or generate_local_response(payload)
    return {
        "channel": "openai",
        "response": response_text.strip(),
    }
