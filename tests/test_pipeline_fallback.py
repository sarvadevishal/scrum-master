"""End-to-end fallback ingest → report → dashboard smoke test.

Runs without an API key. Verifies the regex/template path creates parsed items,
a report row, KPI snapshots, and a populated dashboard response.
"""
from __future__ import annotations

SAMPLE = """
Weekly status - Data Platform
- @alice: Shipped Redshift RA3 resize. Cost/TB down to $11. [RA3]
- @bob: CDC pipeline is blocked on DMS permissions ticket (INFRA-412). Risk: slips Q3 launch.
- @carol: Delivered internal tech talk on Iceberg. Win.
- Decision: adopt Spot for EMR batch after cost review.
- Ask: need approval to increase Airflow worker count.
"""


def test_ingest_creates_items_and_report(client):
    r = client.post("/api/ingest", json={"raw_text": SAMPLE, "period_hint": "weekly"})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["mode"] == "fallback"
    assert data["items_count"] >= 3
    assert data["report_id"]

    ing_id = data["ingest_id"]
    full = client.get(f"/api/ingest/{ing_id}").json()
    # At least one blocker and one win parsed from keywords
    types = {i["item_type"] for i in full["items"]}
    assert "blocker" in types or "risk" in types
    assert any(i["item_type"] == "win" for i in full["items"])


def test_dashboard_populates_after_ingest(client):
    client.post("/api/ingest", json={"raw_text": SAMPLE, "period_hint": "weekly"})
    r = client.get("/api/dashboard")
    assert r.status_code == 200
    d = r.json()
    assert d["ingest_count"] >= 1
    # time saved counts 20 minutes per ingest
    assert d["time_saved_minutes"] >= 20
    # KPI snapshots exist for the ingest
    keys = {k["key"] for k in d["kpis"]}
    assert "items_parsed" in keys
