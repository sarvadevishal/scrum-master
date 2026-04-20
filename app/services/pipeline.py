"""The pipeline orchestrator — runs either AI (5 agents) or fallback (regex+templates).

Called by ingest_service after persisting raw text. Writes parsed_items, report,
insights, links, and kpi_snapshots into the DB for one ingest.
"""
from __future__ import annotations

import json
import logging
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.fallback import regex_parser, template_reporter
from app.config import settings
from app.db.models import (
    Ingest,
    Insight,
    ItemKRLink,
    KeyResult,
    KPISnapshot,
    Objective,
    ParsedItem,
    Report,
)

log = logging.getLogger("pipeline")


def _goals_catalog(db: Session, tenant_id: int) -> list[dict]:
    objs = db.execute(
        select(Objective).where(Objective.tenant_id == tenant_id, Objective.year == 2026)
    ).scalars().all()
    out = []
    for o in objs:
        out.append({
            "id": o.id,
            "title": o.title,
            "description": o.description,
            "category": o.category,
            "key_results": [
                {"id": kr.id, "title": kr.title, "metric_type": kr.metric_type,
                 "current_value": kr.current_value, "target_value": kr.target_value,
                 "unit": kr.unit}
                for kr in o.key_results
            ],
        })
    return out


def _known_owners(db: Session, tenant_id: int) -> list[str]:
    rows = db.execute(
        select(ParsedItem.owner).where(
            ParsedItem.tenant_id == tenant_id, ParsedItem.owner.is_not(None)
        ).distinct().limit(100)
    ).all()
    return [r[0] for r in rows if r[0]]


def _known_projects(db: Session, tenant_id: int) -> list[str]:
    rows = db.execute(
        select(ParsedItem.project).where(
            ParsedItem.tenant_id == tenant_id, ParsedItem.project.is_not(None)
        ).distinct().limit(100)
    ).all()
    return [r[0] for r in rows if r[0]]


def _recent_kpis(db: Session, tenant_id: int, days: int = 7) -> list[dict]:
    since = datetime.utcnow() - timedelta(days=days)
    rows = db.execute(
        select(KPISnapshot).where(
            KPISnapshot.tenant_id == tenant_id, KPISnapshot.taken_at >= since
        ).order_by(KPISnapshot.taken_at.desc()).limit(200)
    ).scalars().all()
    return [
        {"kpi_key": r.kpi_key, "value": r.value, "taken_at": r.taken_at.isoformat()}
        for r in rows
    ]


def _period_bounds(period: str, today: date | None = None) -> tuple[date, date]:
    today = today or date.today()
    if period == "daily":
        return today, today
    if period == "weekly":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=6)
    if period == "monthly":
        start = today.replace(day=1)
        # last day of month via next-month day-1 - 1
        nxt = (start + timedelta(days=32)).replace(day=1)
        return start, nxt - timedelta(days=1)
    return today, today


def _apply_links_and_progress(db: Session, tenant_id: int,
                              items_by_idx: list[ParsedItem],
                              links: list[dict]) -> list[ItemKRLink]:
    """Commit auto-links (confidence >= 0.6), update KR current_value/progress."""
    committed: list[ItemKRLink] = []
    kr_bumps: dict[int, float] = {}
    for link in links:
        conf = float(link.get("confidence", 0.0))
        if conf < 0.6:
            continue
        idx = int(link["item_id"])
        if idx < 0 or idx >= len(items_by_idx):
            continue
        item = items_by_idx[idx]
        kr_id = int(link["key_result_id"])
        kr = db.get(KeyResult, kr_id)
        if not kr or kr.tenant_id != tenant_id:
            continue
        l = ItemKRLink(
            tenant_id=tenant_id,
            parsed_item_id=item.id,
            key_result_id=kr_id,
            contribution=float(link.get("contribution", 0.05)),
            confidence=conf,
            auto_linked=True,
            rationale=link.get("rationale"),
        )
        db.add(l)
        committed.append(l)
        kr_bumps[kr_id] = kr_bumps.get(kr_id, 0.0) + l.contribution

    # Bump KR progress (bounded by target)
    for kr_id, bump in kr_bumps.items():
        kr = db.get(KeyResult, kr_id)
        if not kr:
            continue
        span = kr.target_value - kr.start_value
        if span <= 0:
            continue
        kr.current_value = min(kr.target_value, kr.current_value + bump * span)
        kr.progress = max(0.0, min(1.0,
                                   (kr.current_value - kr.start_value) / span if span else 0.0))
        kr.status = ("done" if kr.progress >= 1.0
                     else "on_track" if kr.progress >= 0.5
                     else "at_risk" if kr.progress >= 0.2
                     else "off_track")
    # Recompute objective progress = mean of KRs
    obj_ids = set()
    for kr_id in kr_bumps:
        kr = db.get(KeyResult, kr_id)
        if kr:
            obj_ids.add(kr.objective_id)
    for oid in obj_ids:
        obj = db.get(Objective, oid)
        if not obj or not obj.key_results:
            continue
        obj.progress = sum(k.progress for k in obj.key_results) / len(obj.key_results)
        obj.status = ("done" if obj.progress >= 1.0
                      else "on_track" if obj.progress >= 0.5
                      else "at_risk" if obj.progress >= 0.2
                      else "off_track")
    return committed


def _snapshot_kpis(db: Session, tenant_id: int, analysis: dict, items_count: int) -> None:
    taken_at = datetime.utcnow()
    kpis = {
        "items_parsed": float(items_count),
        "blockers_open": float(len(analysis.get("blockers", []))),
        "risks_open": float(len(analysis.get("risks", []))),
        "wins": float(len(analysis.get("wins", []))),
        "team_health": float(analysis.get("team_health_score", 0)),
        "sentiment": float(analysis.get("sentiment_overall", 0.0)),
    }
    for k, v in kpis.items():
        db.add(KPISnapshot(tenant_id=tenant_id, kpi_key=k, value=v, taken_at=taken_at))


def run_pipeline(ingest: Ingest, *, db: Session, tenant_id: int, user_id: int,
                 progress_cb=None) -> dict[str, Any]:
    """Execute the pipeline for a single ingest. Returns summary dict.

    `progress_cb(stage, detail)` gets called after each stage — used by SSE streaming.
    """
    progress_cb = progress_cb or (lambda *a, **kw: None)

    use_ai = settings.ai_mode
    ingest.processing_mode = "ai" if use_ai else "fallback"

    # --- 1. Parse ---
    progress_cb("parsing", {"mode": ingest.processing_mode})
    items_raw: list[dict]
    if use_ai:
        try:
            from app.ai.agents import parser as ai_parser
            items_raw = ai_parser.run(
                ingest.raw_text,
                known_owners=_known_owners(db, tenant_id),
                known_projects=_known_projects(db, tenant_id),
                db=db, tenant_id=tenant_id, user_id=user_id,
            )
        except Exception as e:
            log.warning("AI parser failed, falling back: %s", e)
            items_raw = regex_parser.parse(ingest.raw_text)
            ingest.processing_mode = "fallback"
    else:
        items_raw = regex_parser.parse(ingest.raw_text)

    # Persist items
    persisted: list[ParsedItem] = []
    for r in items_raw:
        tags = r.get("tags")
        p = ParsedItem(
            tenant_id=tenant_id,
            ingest_id=ingest.id,
            item_type=r.get("item_type", "update")[:16],
            title=(r.get("title") or "")[:400] or "(untitled)",
            body=r.get("body"),
            owner=(r.get("owner") or None),
            team=(r.get("team") or None),
            project=(r.get("project") or None),
            status=r.get("status"),
            priority=r.get("priority"),
            sentiment=r.get("sentiment"),
            raw_span_start=r.get("raw_span_start"),
            raw_span_end=r.get("raw_span_end"),
            confidence=float(r.get("confidence") or 0.6),
            tags_json=json.dumps(tags) if tags else None,
        )
        db.add(p)
        persisted.append(p)
    db.flush()
    progress_cb("parsed", {"count": len(persisted)})

    # Build a serializable items view for downstream agents (keyed by array index)
    items_view = [
        {
            "id": p.id, "index": idx,
            "item_type": p.item_type, "title": p.title, "body": p.body,
            "owner": p.owner, "project": p.project, "status": p.status,
            "priority": p.priority, "sentiment": p.sentiment,
        }
        for idx, p in enumerate(persisted)
    ]

    # --- 2. Analyze ---
    progress_cb("analyzing", {})
    if use_ai:
        try:
            from app.ai.agents import analyzer as ai_analyzer
            analysis = ai_analyzer.run(
                items_view,
                recent_kpis=_recent_kpis(db, tenant_id),
                db=db, tenant_id=tenant_id, user_id=user_id,
            )
        except Exception as e:
            log.warning("AI analyzer failed, falling back: %s", e)
            analysis = regex_parser.analyze(items_view)
    else:
        analysis = regex_parser.analyze(items_view)
    progress_cb("analyzed", {"health": analysis.get("team_health_score")})

    # --- 3. Goal link ---
    progress_cb("linking", {})
    goals = _goals_catalog(db, tenant_id)
    if use_ai and goals:
        try:
            from app.ai.agents import goal_linker as ai_linker
            links = ai_linker.run(items_view, goals,
                                  db=db, tenant_id=tenant_id, user_id=user_id)
        except Exception as e:
            log.warning("AI linker failed, falling back: %s", e)
            links = regex_parser.link_goals(items_view, goals)
    else:
        links = regex_parser.link_goals(items_view, goals) if goals else []
    committed_links = _apply_links_and_progress(db, tenant_id, persisted, links)
    progress_cb("linked", {"count": len(committed_links)})

    # --- 4. Report ---
    progress_cb("reporting", {})
    period = ingest.period_hint or "daily"
    pstart, pend = _period_bounds(period)
    if use_ai:
        try:
            from app.ai.agents import reporter as ai_reporter
            # Previous report for voice continuity
            prev = db.execute(
                select(Report).where(
                    Report.tenant_id == tenant_id, Report.period == period
                ).order_by(Report.generated_at.desc()).limit(1)
            ).scalar_one_or_none()
            rep = ai_reporter.run(
                items_view, analysis, period=period,
                previous_report_md=(prev.body_md if prev else None),
                db=db, tenant_id=tenant_id, user_id=user_id,
            )
        except Exception as e:
            log.warning("AI reporter failed, falling back: %s", e)
            rep = template_reporter.render(items_view, analysis, period=period,
                                           period_start=pstart, period_end=pend)
    else:
        rep = template_reporter.render(items_view, analysis, period=period,
                                       period_start=pstart, period_end=pend)

    report = Report(
        tenant_id=tenant_id, period=period,
        period_start=pstart, period_end=pend,
        title=rep.get("title", f"{period.title()} Report"),
        body_md=rep.get("body_md", ""),
        body_json=json.dumps(rep),
        source_ingest_ids_json=json.dumps([ingest.id]),
        generation_mode=ingest.processing_mode,
    )
    db.add(report)
    db.flush()
    ingest.summary = rep.get("executive_summary")
    progress_cb("reported", {"report_id": report.id})

    # --- 5. Insight (AI only, non-critical) ---
    insights_out: list[dict] = []
    if use_ai:
        try:
            from app.ai.agents import insight as ai_insight
            kpi_history = _recent_kpis(db, tenant_id, days=30)
            raw_insights = ai_insight.run(
                kpi_history=kpi_history, goal_deltas=[], blockers_history=[],
                db=db, tenant_id=tenant_id, user_id=user_id,
            )
            for it in raw_insights[:5]:
                ins = Insight(
                    tenant_id=tenant_id,
                    kind=it.get("kind", "trend")[:32],
                    severity=it.get("severity", "info")[:16],
                    title=(it.get("title") or "")[:400],
                    body_md=it.get("body_md", ""),
                    related_item_ids_json=json.dumps(it.get("related_item_ids", [])),
                    related_kr_ids_json=json.dumps(it.get("related_kr_ids", [])),
                )
                db.add(ins)
                insights_out.append(it)
        except Exception as e:
            log.warning("AI insight failed: %s", e)

    # --- KPI snapshot for diffing ---
    _snapshot_kpis(db, tenant_id, analysis, len(persisted))

    ingest.processing_status = "parsed"
    db.commit()

    progress_cb("done", {"report_id": report.id, "items": len(persisted),
                         "links": len(committed_links), "insights": len(insights_out)})

    return {
        "ingest_id": ingest.id,
        "items_count": len(persisted),
        "report_id": report.id,
        "links_count": len(committed_links),
        "insights_count": len(insights_out),
        "mode": ingest.processing_mode,
        "analysis": analysis,
    }
