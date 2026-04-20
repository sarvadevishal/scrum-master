"""Dashboard route."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import CurrentUser, get_current_user, get_db
from app.schemas import DashboardOut
from app.services.dashboard_service import build_dashboard

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db),
              user: CurrentUser = Depends(get_current_user)) -> DashboardOut:
    return DashboardOut(**build_dashboard(db, user.tenant_id))
