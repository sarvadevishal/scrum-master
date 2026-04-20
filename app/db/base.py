"""SQLAlchemy engine + session + WAL pragma. Postgres-migration ready."""
from __future__ import annotations

from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def _make_engine():
    # SQLite-only tweaks; Postgres migration = just change DB_URL
    from sqlalchemy import create_engine
    is_sqlite = settings.db_url.startswith("sqlite")
    kwargs = {}
    if is_sqlite:
        kwargs["connect_args"] = {"check_same_thread": False}
        # Ensure parent dir exists
        if ":///" in settings.db_url:
            db_path = settings.db_url.split(":///", 1)[1]
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(settings.db_url, future=True, **kwargs)


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


@event.listens_for(Engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, connection_record):
    try:
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()
    except Exception:
        # Non-SQLite engines won't support these pragmas; ignore.
        pass


def init_db() -> None:
    """Create tables if they don't exist. Also seed the default tenant."""
    # Import models so metadata is populated
    from app.db import models  # noqa: F401

    Base.metadata.create_all(engine)

    # Seed default tenant + user if empty
    from app.db.models import Tenant, User
    with SessionLocal() as s:
        t = s.get(Tenant, 1)
        if t is None:
            s.add(Tenant(id=1, name="Default", tier=settings.default_tier))
            s.flush()
            s.add(User(id=1, tenant_id=1, email="owner@local", role="owner"))
            s.commit()
