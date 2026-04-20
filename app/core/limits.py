"""Tier-based rate/usage limits. Inert in 'solo' tier — enforced per tier in SaaS.

Call assert_can_ingest(user, db) before every AI-triggering operation.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.deps import CurrentUser


TIER_LIMITS = {
    "solo": {"ingests_per_day": None, "tokens_per_month": None},
    "team": {"ingests_per_day": 200, "tokens_per_month": 5_000_000},
    "business": {"ingests_per_day": None, "tokens_per_month": 50_000_000},
}


class LimitExceeded(Exception):
    pass


def assert_can_ingest(user: CurrentUser, db: Session) -> None:
    # Inert today — always passes for 'solo'. Implement when auth lands.
    limits = TIER_LIMITS.get(user.tier, TIER_LIMITS["solo"])
    if limits["ingests_per_day"] is None:
        return
    # Future: count today's ingests and raise LimitExceeded if over.
    return


def assert_tokens_ok(user: CurrentUser, db: Session, requested: int = 0) -> None:
    limits = TIER_LIMITS.get(user.tier, TIER_LIMITS["solo"])
    if limits["tokens_per_month"] is None:
        return
    return
