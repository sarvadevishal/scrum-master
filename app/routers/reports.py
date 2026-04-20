"""Reports routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from sqlalchemy.orm import Session

from app.core.errors import NotFound
from app.deps import CurrentUser, get_current_user, get_db
from app.schemas import ReportOut
from app.services.report_service import get_report, list_reports

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("", response_model=list[ReportOut])
def list_all(period: str | None = Query(default=None),
             limit: int = Query(50, ge=1, le=200),
             db: Session = Depends(get_db),
             user: CurrentUser = Depends(get_current_user)) -> list[ReportOut]:
    rows = list_reports(db, user.tenant_id, period=period, limit=limit)
    return [ReportOut.model_validate(r) for r in rows]


@router.get("/{report_id}", response_model=ReportOut)
def get_one(report_id: int,
            db: Session = Depends(get_db),
            user: CurrentUser = Depends(get_current_user)) -> ReportOut:
    r = get_report(db, user.tenant_id, report_id)
    if not r:
        raise NotFound("Report not found")
    return ReportOut.model_validate(r)
