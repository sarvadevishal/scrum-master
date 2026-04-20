"""Agent 3 — Goal Linker. Items + OKR catalog → {item_id, kr_id, confidence, rationale}."""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.ai.client import call_json
from app.ai.prompts import LINKER_SCHEMA, LINKER_SYSTEM
from app.config import settings


def run(items: list[dict], goals_catalog: list[dict], *,
        db: Session, tenant_id: int, user_id: int) -> list[dict]:
    cached = LINKER_SCHEMA + "\n\nGoals catalog (2026):\n" + json.dumps(goals_catalog, default=str)
    result = call_json(
        model=settings.model_haiku,
        system=LINKER_SYSTEM,
        cached_context=cached,
        user_prompt="Link these items to KRs:\n\n" + json.dumps(items, default=str),
        db=db, tenant_id=tenant_id, user_id=user_id, event="ai.linker",
    )
    return result.data.get("links", []) or []
