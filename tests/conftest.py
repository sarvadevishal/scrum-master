"""Shared test fixtures: in-memory SQLite DB + FastAPI TestClient."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

# Ensure the app starts in fallback mode for deterministic tests, and points
# at a throwaway sqlite file. Must be set BEFORE importing app modules.
_tmp_dir = Path(tempfile.mkdtemp(prefix="scrum-tests-"))
os.environ.setdefault("DB_URL", f"sqlite:///{(_tmp_dir / 'test.db').as_posix()}")
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

from app.db.base import SessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _init_db() -> None:
    init_db()


@pytest.fixture()
def db():
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)
