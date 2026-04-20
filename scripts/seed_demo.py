"""Seed demo data: 3 tailored 2026 objectives + one realistic Slack-style ingest.

Run: python scripts/seed_demo.py
Safe to re-run (checks for empty state before inserting).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlalchemy import select  # noqa: E402

from app.db.base import SessionLocal, init_db  # noqa: E402
from app.db.models import Ingest, KeyResult, Objective  # noqa: E402
from app.deps import CurrentUser  # noqa: E402
from app.services.ingest_service import create_ingest  # noqa: E402

TENANT_ID = 1
USER_ID = 1

OBJECTIVES = [
    {
        "title": "Cut ingest-pipeline cost per TB by 40%",
        "description": "Data platform efficiency — biggest infra line item.",
        "category": "technical", "priority": 1,
        "krs": [
            {"title": "Redshift RA3 cost/TB ≤ $8", "metric_type": "currency",
             "start_value": 13, "target_value": 8, "current_value": 13, "unit": "$/TB"},
            {"title": "Spot-instance coverage for EMR jobs", "metric_type": "percent",
             "start_value": 20, "target_value": 80, "current_value": 20, "unit": "%"},
        ],
    },
    {
        "title": "Ship real-time CDC lake with < 60s lag",
        "description": "Finance + Product need sub-minute data for Q3 launch.",
        "category": "technical", "priority": 1,
        "krs": [
            {"title": "p95 end-to-end lag (source → queryable)", "metric_type": "number",
             "start_value": 900, "target_value": 60, "current_value": 900, "unit": "sec"},
            {"title": "Tables in CDC pipeline", "metric_type": "number",
             "start_value": 3, "target_value": 25, "current_value": 3, "unit": "tables"},
        ],
    },
    {
        "title": "Level-up team on data-engineering best practice",
        "description": "Build bench strength; reduce lead dependency.",
        "category": "leadership", "priority": 2,
        "krs": [
            {"title": "Engineers running their own design reviews", "metric_type": "number",
             "start_value": 1, "target_value": 5, "current_value": 1, "unit": "eng"},
            {"title": "Internal tech talks delivered", "metric_type": "number",
             "start_value": 0, "target_value": 8, "current_value": 0, "unit": "talks"},
        ],
    },
]

SAMPLE_SLACK = """\
Weekly team status — Data Platform
- @alice: Shipped Redshift RA3 resize. Cost/TB down to $11 (from $13). Next: reservation coverage.
- @bob: CDC pipeline is blocked on DMS IAM ticket (INFRA-412). Risk: slips Q3 launch by 2 weeks.
- @carol: Delivered internal tech talk on Iceberg partitioning — 14 attendees. Win.
- @dan: Airflow worker queue saturated during 3am window. Investigating.
- Decision: adopt Spot for EMR batch after cost review signed by Finance.
- Ask: need exec sign-off to increase Airflow worker count from 8 → 16.
- p95 ingest lag now 420s (target 60s).
"""


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        # Seed objectives (only if none exist for tenant)
        existing = db.execute(
            select(Objective).where(Objective.tenant_id == TENANT_ID).limit(1)
        ).scalar_one_or_none()
        if existing is None:
            for o in OBJECTIVES:
                obj = Objective(
                    tenant_id=TENANT_ID, year=2026,
                    title=o["title"], description=o["description"],
                    category=o["category"], priority=o["priority"],
                    owner_user_id=USER_ID,
                )
                db.add(obj)
                db.flush()
                for kr in o["krs"]:
                    db.add(KeyResult(
                        tenant_id=TENANT_ID, objective_id=obj.id,
                        title=kr["title"], metric_type=kr["metric_type"],
                        start_value=kr["start_value"], target_value=kr["target_value"],
                        current_value=kr["current_value"], unit=kr["unit"],
                    ))
            db.commit()
            print(f"Seeded {len(OBJECTIVES)} objectives.")
        else:
            print("Objectives already exist — skipping objective seed.")

        # Seed a sample ingest if none exist
        has_ingest = db.execute(
            select(Ingest).where(Ingest.tenant_id == TENANT_ID).limit(1)
        ).scalar_one_or_none()
        if has_ingest is None:
            user = CurrentUser(user_id=USER_ID, tenant_id=TENANT_ID, tier="solo", role="owner")
            ing, summary = create_ingest(db, user, SAMPLE_SLACK, period_hint="weekly")
            print(f"Seeded ingest #{ing.id}: {summary['items_count']} items parsed, "
                  f"mode={summary['mode']}, report #{summary['report_id']}")
        else:
            print("Ingest already exists — skipping ingest seed.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
