"""Scrum Master launcher.

Usage:
    python run.py                  # Start on default port, open browser
    python run.py --port 9000      # Custom port
    python run.py --no-browser     # Don't auto-open browser
    python run.py --reset-db       # Wipe data/app.db and recreate
"""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time
import webbrowser
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Scrum Master Executive Intelligence")
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--host", type=str, default=None)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--reset-db", action="store_true")
    parser.add_argument("--reload", action="store_true", help="Dev autoreload")
    args = parser.parse_args()

    # Load .env before importing app
    try:
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).parent / ".env")
    except Exception:
        pass

    # Ensure data dir exists
    (Path(__file__).parent / "data").mkdir(exist_ok=True)

    if args.reset_db:
        db_path = Path(__file__).parent / "data" / "app.db"
        if db_path.exists():
            db_path.unlink()
            print(f"[reset-db] removed {db_path}")

    from app.config import settings
    host = args.host or settings.host
    port = args.port or settings.port

    # Initialize schema (creates tables on first run)
    from app.db.base import init_db
    init_db()
    print(f"[init] DB ready at {settings.db_url}")

    url = f"http://{host}:{port}"
    mode = "AI" if settings.anthropic_api_key else "FALLBACK"
    print(f"[mode] {mode}")
    print(f"[serve] {url}")

    if not args.no_browser:
        def _open():
            time.sleep(1.2)
            try:
                webbrowser.open(url)
            except Exception:
                pass
        threading.Thread(target=_open, daemon=True).start()

    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=args.reload,
        log_level="info",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
