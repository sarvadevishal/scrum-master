"""Ingest service — saves raw, kicks off pipeline, returns ingest with results."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.events import publish
from app.db.models import Ingest
from app.deps import CurrentUser
from app.services.pipeline import run_pipeline


def create_ingest(db: Session, user: CurrentUser, raw_text: str,
                  period_hint: str | None = None) -> tuple[Ingest, dict]:
    ing = Ingest(
        tenant_id=user.tenant_id,
        reporter_user_id=user.user_id,
        raw_text=raw_text,
        period_hint=period_hint,
        token_count=len(raw_text.split()),
        processing_status="pending",
    )
    db.add(ing)
    db.flush()

    summary = run_pipeline(ing, db=db, tenant_id=user.tenant_id, user_id=user.user_id)
    publish("ingest.created", {"ingest_id": ing.id, "tenant_id": user.tenant_id})
    return ing, summary
