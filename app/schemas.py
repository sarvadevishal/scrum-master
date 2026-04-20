"""Pydantic I/O schemas — request/response models for the API."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------- Ingest ----------

class IngestCreate(BaseModel):
    raw_text: str = Field(min_length=1, max_length=200_000)
    period_hint: Optional[str] = None  # daily|weekly|monthly


class ParsedItemOut(BaseModel):
    id: int
    item_type: str
    title: str
    body: Optional[str] = None
    owner: Optional[str] = None
    project: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    sentiment: Optional[float] = None
    raw_span_start: Optional[int] = None
    raw_span_end: Optional[int] = None
    confidence: float = 1.0

    model_config = {"from_attributes": True}


class IngestOut(BaseModel):
    id: int
    raw_text: str
    ingested_at: datetime
    period_hint: Optional[str] = None
    processing_status: str
    processing_mode: str
    summary: Optional[str] = None
    items: list[ParsedItemOut] = []

    model_config = {"from_attributes": True}


class IngestResult(BaseModel):
    ingest_id: int
    items_count: int
    report_id: int
    links_count: int
    insights_count: int
    mode: str


# ---------- Goals ----------

class KRIn(BaseModel):
    title: str
    metric_type: str = "percent"
    start_value: float = 0.0
    target_value: float = 100.0
    current_value: float = 0.0
    unit: Optional[str] = None


class KROut(BaseModel):
    id: int
    objective_id: int
    title: str
    metric_type: str
    start_value: float
    target_value: float
    current_value: float
    unit: Optional[str] = None
    progress: float
    status: str

    model_config = {"from_attributes": True}


class ObjectiveIn(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    priority: int = 2
    year: int = 2026


class ObjectiveOut(BaseModel):
    id: int
    year: int
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    priority: int
    progress: float
    status: str
    key_results: list[KROut] = []

    model_config = {"from_attributes": True}


# ---------- Reports ----------

class ReportOut(BaseModel):
    id: int
    period: str
    period_start: date
    period_end: date
    title: str
    body_md: str
    body_json: Optional[str] = None
    generated_at: datetime
    generation_mode: str

    model_config = {"from_attributes": True}


# ---------- Dashboard / Insights / Settings ----------

class KPI(BaseModel):
    key: str
    value: float
    delta: float
    taken_at: str


class DashboardOut(BaseModel):
    kpis: list[KPI] = []
    blockers: list[dict[str, Any]] = []
    risks: list[dict[str, Any]] = []
    goal_progress: list[dict[str, Any]] = []
    last_ingest_at: Optional[str] = None
    last_summary: Optional[str] = None
    time_saved_minutes: int = 0
    ingest_count: int = 0


class InsightOut(BaseModel):
    id: int
    kind: str
    severity: str
    title: str
    body_md: str
    dismissed: bool = False

    model_config = {"from_attributes": True}


class HealthOut(BaseModel):
    ok: bool = True
    mode: str
    version: str
