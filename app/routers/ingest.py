"""Ingest routes — paste Slack text, get structured parse + report."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFound
from app.core.limits import assert_can_ingest
from app.db.models import Ingest
from app.deps import CurrentUser, get_current_user, get_db
from app.schemas import IngestCreate, IngestOut, IngestResult
from app.services.ingest_service import create_ingest

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


@router.post("", response_model=IngestResult)
def ingest(body: IngestCreate,
           db: Session = Depends(get_db),
           user: CurrentUser = Depends(get_current_user)) -> IngestResult:
    assert_can_ingest(user, db)
    _, result = create_ingest(db, user, body.raw_text, body.period_hint)
    return IngestResult(**result)


@router.get("/{ingest_id}", response_model=IngestOut)
def get_ingest(ingest_id: int,
               db: Session = Depends(get_db),
               user: CurrentUser = Depends(get_current_user)) -> IngestOut:
    ing = db.get(Ingest, ingest_id)
    if not ing or ing.tenant_id != user.tenant_id:
        raise NotFound("Ingest not found")
    return IngestOut.model_validate(ing)


@router.get("", response_model=list[IngestOut])
def list_ingests(limit: int = Query(50, ge=1, le=200),
                 offset: int = Query(0, ge=0),
                 db: Session = Depends(get_db),
                 user: CurrentUser = Depends(get_current_user)) -> list[IngestOut]:
    rows = db.execute(
        select(Ingest).where(Ingest.tenant_id == user.tenant_id)
        .order_by(Ingest.ingested_at.desc()).offset(offset).limit(limit)
    ).scalars().all()
    return [IngestOut.model_validate(r) for r in rows]
