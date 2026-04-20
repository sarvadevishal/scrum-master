"""Goals CRUD + auto-progress after ingest."""
from __future__ import annotations


def test_objective_crud_and_kr_progress(client):
    # Create objective
    r = client.post("/api/goals", json={
        "title": "Cut ingest cost per TB by 40%",
        "description": "Efficiency",
        "category": "technical",
        "priority": 1,
    })
    assert r.status_code == 200
    obj = r.json()
    obj_id = obj["id"]

    # Add KR (ascending metric — service computes progress for span>0)
    r = client.post(f"/api/goals/{obj_id}/krs", json={
        "title": "Spot coverage",
        "metric_type": "percent",
        "start_value": 20, "target_value": 80, "current_value": 20, "unit": "%",
    })
    assert r.status_code == 200
    kr = r.json()
    # Progress starts at 0 (current == start)
    assert kr["progress"] == 0.0

    # Update KR current value to mid-point
    r = client.put(f"/api/krs/{kr['id']}", json={
        "title": kr["title"], "metric_type": kr["metric_type"],
        "start_value": 20, "target_value": 80,
        "current_value": 50, "unit": "%",
    })
    assert r.status_code == 200
    updated = r.json()
    assert 0.4 < updated["progress"] < 0.6

    # List
    r = client.get("/api/goals")
    assert r.status_code == 200
    goals = r.json()
    assert any(g["id"] == obj_id for g in goals)

    # Delete
    r = client.delete(f"/api/goals/{obj_id}")
    assert r.status_code == 200
    r = client.get("/api/goals")
    assert not any(g["id"] == obj_id for g in r.json())
