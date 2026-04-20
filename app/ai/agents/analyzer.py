"""Agent 2 — Analyzer. Items → risks, blockers, wins, health score."""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.ai.client import call_json
from app.ai.prompts import ANALYZER_SCHEMA, ANALYZER_SYSTEM
from app.config import settings


def run(items: list[dict], *, recent_kpis: list[dict],
        db: Session, tenant_id: int, user_id: int) -> dict:
    cached = ANALYZER_SCHEMA
    payload = {"items": items, "recent_kpis": recent_kpis}
    result = call_json(
        model=settings.model_opus,
        system=ANALYZER_SYSTEM,
        cached_context=cached,
        user_prompt="Analyze these parsed items:\n\n" + json.dumps(payload, default=str),
        db=db, tenant_id=tenant_id, user_id=user_id, event="ai.analyzer",
    )
    return result.data
