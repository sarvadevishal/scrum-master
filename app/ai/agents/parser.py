"""Agent 1 — Parser. Raw Slack text → structured items."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.ai.client import call_json
from app.ai.prompts import PARSER_SCHEMA, PARSER_SYSTEM
from app.config import settings


def run(raw_text: str, *, known_owners: list[str], known_projects: list[str],
        db: Session, tenant_id: int, user_id: int) -> list[dict]:
    cached = (
        PARSER_SCHEMA
        + "\n\nKnown team owners: " + ", ".join(known_owners[:50] or ["(none yet)"])
        + "\nKnown projects: " + ", ".join(known_projects[:50] or ["(none yet)"])
    )
    result = call_json(
        model=settings.model_haiku,
        system=PARSER_SYSTEM,
        cached_context=cached,
        user_prompt="Parse the following team status paste:\n\n" + raw_text,
        db=db, tenant_id=tenant_id, user_id=user_id, event="ai.parser",
    )
    return result.data.get("items", []) or []
