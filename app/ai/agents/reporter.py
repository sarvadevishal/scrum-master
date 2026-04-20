"""Agent 4 — Reporter. Items + analysis → narrative report for a period."""
from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.ai.client import call_json
from app.ai.prompts import REPORTER_SCHEMA, REPORTER_SYSTEM
from app.config import settings


def run(items: list[dict], analysis: dict, *, period: str, previous_report_md: str | None,
        db: Session, tenant_id: int, user_id: int) -> dict:
    cached = REPORTER_SCHEMA + (
        "\n\nPrevious report (for voice consistency):\n" + (previous_report_md or "(none)")
    )
    payload = {"items": items, "analysis": analysis, "period": period}
    result = call_json(
        model=settings.model_haiku,
        system=REPORTER_SYSTEM,
        cached_context=cached,
        user_prompt=f"Write the {period} exec report:\n\n" + json.dumps(payload, default=str),
        db=db, tenant_id=tenant_id, user_id=user_id, event="ai.reporter",
        max_tokens=3000,
    )
    return result.data
