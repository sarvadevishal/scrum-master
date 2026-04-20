"""Dashboard assembler — KPIs, risks, diffs, goal health."""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Ingest, KeyResult, KPISnapshot, Objective, ParsedItem


def build_dashboard(db: Session, tenant_id: int) -> dict:
    # Latest snapshot per KPI key
    kpi_rows = db.execute(
        select(KPISnapshot).where(KPISnapshot.tenant_id == tenant_id)
        .order_by(KPISnapshot.taken_at.desc()).limit(200)
    ).scalars().all()
    latest_by_key: dict[str, KPISnapshot] = {}
    for r in kpi_rows:
        if r.kpi_key not in latest_by_key:
            latest_by_key[r.kpi_key] = r

    # Previous (24h-older) value per key for delta
    prev_by_key: dict[str, float] = {}
    day_ago = datetime.utcnow() - timedelta(hours=24)
    for k, latest in latest_by_key.items():
        prev = db.execute(
            select(KPISnapshot.value).where(
                KPISnapshot.tenant_id == tenant_id,
                KPISnapshot.kpi_key == k,
                KPISnapshot.taken_at < day_ago,
            ).order_by(KPISnapshot.taken_at.desc()).limit(1)
        ).scalar()
        if prev is not None:
            prev_by_key[k] = prev

    kpis = []
    for k, r in latest_by_key.items():
        delta = r.value - prev_by_key.get(k, r.value)
        kpis.append({
            "key": k, "value": r.value,
            "delta": round(delta, 2),
            "taken_at": r.taken_at.isoformat(),
        })

    # Open blockers/risks from most recent ingest
    last = db.execute(
        select(Ingest).where(Ingest.tenant_id == tenant_id)
        .order_by(Ingest.ingested_at.desc()).limit(1)
    ).scalar_one_or_none()
    blockers = []
    risks = []
    if last:
        items = db.execute(
            select(ParsedItem).where(ParsedItem.ingest_id == last.id)
        ).scalars().all()
        for it in items:
            if it.item_type == "blocker" or it.status == "blocked":
                blockers.append({"id": it.id, "title": it.title, "owner": it.owner})
            if it.item_type == "risk":
                risks.append({"id": it.id, "title": it.title, "owner": it.owner})

    # Goals health
    goals = db.execute(
        select(Objective).where(Objective.tenant_id == tenant_id, Objective.year == 2026)
    ).scalars().all()
    goal_progress = [
        {
            "id": o.id, "title": o.title, "progress": round(o.progress, 3),
            "status": o.status,
            "krs": [{"id": kr.id, "title": kr.title, "progress": round(kr.progress, 3),
                     "status": kr.status} for kr in o.key_results],
        }
        for o in goals
    ]

    # Time-saved estimate (crude): 20 min per ingest × count
    ingest_count = db.execute(
        select(Ingest.id).where(Ingest.tenant_id == tenant_id)
    ).all()
    time_saved_min = 20 * len(ingest_count)

    return {
        "kpis": kpis,
        "blockers": blockers,
        "risks": risks,
        "goal_progress": goal_progress,
        "last_ingest_at": last.ingested_at.isoformat() if last else None,
        "last_summary": last.summary if last else None,
        "time_saved_minutes": time_saved_min,
        "ingest_count": len(ingest_count),
    }
