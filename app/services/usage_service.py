"""Usage aggregator — for Settings dashboard + SaaS billing."""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import UsageEvent


def summary(db: Session, tenant_id: int, days: int = 30) -> dict:
    since = datetime.utcnow() - timedelta(days=days)
    row = db.execute(
        select(
            func.coalesce(func.sum(UsageEvent.tokens_in), 0),
            func.coalesce(func.sum(UsageEvent.tokens_out), 0),
            func.coalesce(func.sum(UsageEvent.cost_cents), 0),
            func.count(UsageEvent.id),
        ).where(UsageEvent.tenant_id == tenant_id, UsageEvent.created_at >= since)
    ).one()
    tin, tout, cents, n = row
    return {
        "period_days": days,
        "tokens_in": int(tin or 0),
        "tokens_out": int(tout or 0),
        "cost_cents": int(cents or 0),
        "calls": int(n or 0),
    }
