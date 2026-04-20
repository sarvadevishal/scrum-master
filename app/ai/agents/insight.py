"""Agent 5 — Insight. Cross-period pattern spotter. Runs async."""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.ai.client import call_json
from app.ai.prompts import INSIGHT_SCHEMA, INSIGHT_SYSTEM
from app.config import settings


def run(kpi_history: list[dict], goal_deltas: list[dict], blockers_history: list[dict],
        *, db: Session, tenant_id: int, user_id: int) -> list[dict]:
    cached = INSIGHT_SCHEMA
    payload = {
        "kpi_history": kpi_history,
        "goal_deltas": goal_deltas,
        "blockers_history": blockers_history,
    }
    result = call_json(
        model=settings.model_opus,
        system=INSIGHT_SYSTEM,
        cached_context=cached,
        user_prompt="Surface executive insights:\n\n" + json.dumps(payload, default=str),
        db=db, tenant_id=tenant_id, user_id=user_id, event="ai.insight",
        max_tokens=2000,
    )
    return result.data.get("insights", []) or []
