"""Nuke the local SQLite DB and re-create schema. Dev only."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import settings  # noqa: E402
from app.db.base import init_db  # noqa: E402


def main() -> None:
    url = settings.db_url
    if url.startswith("sqlite:///"):
        path = Path(url.replace("sqlite:///", "", 1))
        if path.exists():
            path.unlink()
            print(f"Deleted {path}")
        else:
            print(f"No DB file at {path}")
    else:
        print(f"Refusing to reset non-sqlite DB: {url}")
        return
    init_db()
    print("Schema re-created.")


if __name__ == "__main__":
    main()
