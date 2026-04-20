"""Report query service — fetch and list reports."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Report


def list_reports(db: Session, tenant_id: int, period: str | None = None,
                 limit: int = 50) -> list[Report]:
    q = select(Report).where(Report.tenant_id == tenant_id)
    if period:
        q = q.where(Report.period == period)
    q = q.order_by(Report.generated_at.desc()).limit(limit)
    return list(db.execute(q).scalars().all())


def get_report(db: Session, tenant_id: int, report_id: int) -> Report | None:
    r = db.get(Report, report_id)
    if r and r.tenant_id == tenant_id:
        return r
    return None
