"""History search — parsed items across all ingests."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import ParsedItem
from app.deps import CurrentUser, get_current_user, get_db
from app.schemas import ParsedItemOut

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[ParsedItemOut])
def history(q: str | None = Query(default=None),
            types: list[str] = Query(default=[]),
            limit: int = Query(100, ge=1, le=500),
            db: Session = Depends(get_db),
            user: CurrentUser = Depends(get_current_user)) -> list[ParsedItemOut]:
    query = select(ParsedItem).where(ParsedItem.tenant_id == user.tenant_id)
    if q:
        like = f"%{q}%"
        query = query.where(or_(ParsedItem.title.ilike(like),
                                ParsedItem.body.ilike(like),
                                ParsedItem.owner.ilike(like)))
    if types:
        query = query.where(ParsedItem.item_type.in_(types))
    query = query.order_by(ParsedItem.created_at.desc()).limit(limit)
    rows = db.execute(query).scalars().all()
    return [ParsedItemOut.model_validate(r) for r in rows]
