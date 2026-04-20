"""FastAPI dependencies.

`get_current_user` is the monetization seam — today returns a stub user_id=1, tenant_id=1.
Tomorrow: decode JWT, look up user, return actual record. Every route uses this dependency,
so swapping it switches the app to multi-tenant with zero route changes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Generator

from fastapi import Header
from sqlalchemy.orm import Session

from app.db.base import SessionLocal


@dataclass
class CurrentUser:
    user_id: int
    tenant_id: int
    tier: str
    role: str


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    """Stub auth: single-user local mode. Returns tenant_id=1, user_id=1.

    In production this parses the Bearer token and resolves the user.
    """
    # authorization header is accepted but ignored in single-user mode
    _ = authorization
    return CurrentUser(user_id=1, tenant_id=1, tier="solo", role="owner")
