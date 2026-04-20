"""Goals service — CRUD + progress recompute."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFound
from app.db.models import KeyResult, Objective


def list_goals(db: Session, tenant_id: int) -> list[Objective]:
    objs = db.execute(
        select(Objective).where(Objective.tenant_id == tenant_id)
        .order_by(Objective.priority.asc(), Objective.id.asc())
    ).scalars().all()
    return list(objs)


def create_objective(db: Session, tenant_id: int, data: dict) -> Objective:
    o = Objective(
        tenant_id=tenant_id,
        year=int(data.get("year", 2026)),
        title=data["title"],
        description=data.get("description"),
        category=data.get("category"),
        priority=int(data.get("priority", 2)),
    )
    db.add(o)
    db.commit()
    db.refresh(o)
    return o


def update_objective(db: Session, tenant_id: int, obj_id: int, data: dict) -> Objective:
    o = db.get(Objective, obj_id)
    if not o or o.tenant_id != tenant_id:
        raise NotFound("Objective not found")
    for k in ("title", "description", "category"):
        if k in data:
            setattr(o, k, data[k])
    if "priority" in data:
        o.priority = int(data["priority"])
    db.commit()
    db.refresh(o)
    return o


def delete_objective(db: Session, tenant_id: int, obj_id: int) -> None:
    o = db.get(Objective, obj_id)
    if not o or o.tenant_id != tenant_id:
        raise NotFound("Objective not found")
    db.delete(o)
    db.commit()


def add_kr(db: Session, tenant_id: int, obj_id: int, data: dict) -> KeyResult:
    o = db.get(Objective, obj_id)
    if not o or o.tenant_id != tenant_id:
        raise NotFound("Objective not found")
    kr = KeyResult(
        tenant_id=tenant_id,
        objective_id=obj_id,
        title=data["title"],
        metric_type=data.get("metric_type", "percent"),
        start_value=float(data.get("start_value", 0.0)),
        target_value=float(data.get("target_value", 100.0)),
        current_value=float(data.get("current_value", 0.0)),
        unit=data.get("unit"),
    )
    span = kr.target_value - kr.start_value
    if span > 0:
        kr.progress = max(0.0, min(1.0, (kr.current_value - kr.start_value) / span))
    db.add(kr)
    db.commit()
    db.refresh(kr)
    return kr


def update_kr(db: Session, tenant_id: int, kr_id: int, data: dict) -> KeyResult:
    kr = db.get(KeyResult, kr_id)
    if not kr or kr.tenant_id != tenant_id:
        raise NotFound("KR not found")
    for k in ("title", "metric_type", "unit"):
        if k in data:
            setattr(kr, k, data[k])
    for k in ("start_value", "target_value", "current_value"):
        if k in data and data[k] is not None:
            setattr(kr, k, float(data[k]))
    span = kr.target_value - kr.start_value
    if span > 0:
        kr.progress = max(0.0, min(1.0, (kr.current_value - kr.start_value) / span))
    kr.status = ("done" if kr.progress >= 1.0
                 else "on_track" if kr.progress >= 0.5
                 else "at_risk" if kr.progress >= 0.2
                 else "off_track")
    db.commit()
    db.refresh(kr)
    return kr


def delete_kr(db: Session, tenant_id: int, kr_id: int) -> None:
    kr = db.get(KeyResult, kr_id)
    if not kr or kr.tenant_id != tenant_id:
        raise NotFound("KR not found")
    db.delete(kr)
    db.commit()
