"""Settings route — API key status, tier, usage, theme."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.deps import CurrentUser, get_current_user, get_db
from app.services.usage_service import summary as usage_summary

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def get_settings(db: Session = Depends(get_db),
                 user: CurrentUser = Depends(get_current_user)) -> dict:
    return {
        "api_key_set": settings.ai_mode,
        "tier": user.tier,
        "models": {"haiku": settings.model_haiku, "opus": settings.model_opus},
        "redact_sensitive": settings.redact_sensitive,
        "usage_30d": usage_summary(db, user.tenant_id, days=30),
    }
