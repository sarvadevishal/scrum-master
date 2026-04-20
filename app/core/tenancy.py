"""Tenancy helpers — single source of truth for tenant scoping.

Every DB query in services should filter by get_tenant_id(user). Today it returns
user.tenant_id (hardcoded to 1). Tomorrow, nothing changes — JWT middleware populates
the same attribute.
"""
from __future__ import annotations

from app.deps import CurrentUser


def get_tenant_id(user: CurrentUser) -> int:
    return user.tenant_id
