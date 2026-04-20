"""Deterministic fallback parser. Good-enough structure from pasted Slack text.

Heuristics:
- Each non-empty line becomes a candidate item (merged if it wraps to next line with indent)
- Bullet prefixes stripped: -, *, •, –, —, 1), 1., etc.
- Owners detected via @mention or "Name:" prefix
- Status keywords: done/shipped → done; blocked/stuck → blocked; WIP/in progress → in_progress;
  risk/at risk → risk item_type; decided → decision; need/asking/help → ask
"""
from __future__ import annotations

import re
from typing import Any

BULLET_RE = re.compile(r"^\s*(?:[-*•–—]|\d+[.)])\s+")
MENTION_RE = re.compile(r"@([A-Za-z][A-Za-z0-9._-]{1,40})")
NAME_PREFIX_RE = re.compile(r"^\s*([A-Z][A-Za-z]{1,20}(?:\s[A-Z][A-Za-z]{1,20})?)\s*[:\-–]\s*")
PROJECT_RE = re.compile(r"\[([A-Z][A-Z0-9_-]{1,20})\]")


STATUS_KEYWORDS = {
    "done": ["done", "shipped", "launched", "delivered", "completed", "merged", "released"],
    "blocked": ["blocked", "stuck", "can't proceed", "cannot proceed", "waiting on"],
    "in_progress": ["wip", "in progress", "working on", "ongoing"],
    "planned": ["planning", "planned", "to do", "starting", "kicking off"],
}
TYPE_KEYWORDS = {
    "blocker": ["blocked", "blocker", "stuck"],
    "risk": ["risk", "at risk", "slipping", "behind schedule", "may miss", "might miss"],
    "win": ["win", "shipped", "launched", "milestone", "celebrat"],
    "ask": ["need help", "asking", "who can", "can someone", "request"],
    "decision": ["decided", "decision:", "we'll go with"],
}


def _classify_status(low: str) -> str | None:
    for k, words in STATUS_KEYWORDS.items():
        if any(w in low for w in words):
            return k
    return None


def _classify_type(low: str) -> str:
    for k, words in TYPE_KEYWORDS.items():
        if any(w in low for w in words):
            return k
    return "update"


def _sentiment(low: str) -> float:
    pos = any(w in low for w in ["shipped", "launched", "great", "win", "milestone", "delivered"])
    neg = any(w in low for w in ["blocked", "slipping", "at risk", "missed", "delay", "incident"])
    if pos and not neg:
        return 0.6
    if neg and not pos:
        return -0.5
    return 0.0


def parse(raw_text: str) -> list[dict[str, Any]]:
    if not raw_text.strip():
        return []

    lines = raw_text.splitlines()
    items: list[dict[str, Any]] = []
    cursor = 0

    # Track a running owner context for Slack-style updates where a name heads a block
    current_owner: str | None = None

    for line in lines:
        span_start = cursor
        span_end = cursor + len(line)
        cursor = span_end + 1  # newline

        stripped = line.strip()
        if not stripped:
            current_owner = None
            continue

        # Detect "Name:" header lines — set context, don't emit an item for them alone
        m = NAME_PREFIX_RE.match(stripped)
        heading_only = False
        if m and len(stripped) - m.end() < 2:
            current_owner = m.group(1)
            heading_only = True
        if heading_only:
            continue

        # Strip bullets for body
        body = BULLET_RE.sub("", stripped)

        # Owner detection
        owner = current_owner
        m2 = MENTION_RE.search(body)
        if m2:
            owner = m2.group(1)
        else:
            mN = NAME_PREFIX_RE.match(body)
            if mN:
                owner = mN.group(1)
                body = body[mN.end():]

        # Project detection
        project = None
        mP = PROJECT_RE.search(body)
        if mP:
            project = mP.group(1)

        low = body.lower()
        item_type = _classify_type(low)
        status = _classify_status(low)
        sentiment = _sentiment(low)

        # Title: first clause (up to : or em-dash), capped
        title = re.split(r"[:\-–—]\s", body, maxsplit=1)[0].strip()
        title = (title or body)[:140]

        items.append({
            "item_type": item_type,
            "title": title,
            "body": body if body != title else None,
            "owner": owner,
            "team": None,
            "project": project,
            "status": status,
            "priority": None,
            "sentiment": sentiment,
            "raw_span_start": span_start,
            "raw_span_end": span_end,
            "confidence": 0.6,
        })

    return items


def analyze(items: list[dict]) -> dict:
    risks = []
    blockers = []
    wins = []
    sent_total, sent_n = 0.0, 0
    for idx, it in enumerate(items):
        if it["item_type"] == "blocker" or it["status"] == "blocked":
            blockers.append({"title": it["title"], "item_ids": [idx], "owner": it.get("owner"),
                             "age_hint": "unknown"})
        if it["item_type"] == "risk":
            risks.append({"title": it["title"], "severity": "med", "item_ids": [idx],
                          "reason": "keyword-matched as risk"})
        if it["item_type"] == "win":
            wins.append({"title": it["title"], "item_ids": [idx]})
        if it.get("sentiment") is not None:
            sent_total += it["sentiment"]; sent_n += 1

    overall = (sent_total / sent_n) if sent_n else 0.0
    health = int(max(0, min(100, 60 + overall * 40 - 10 * len(blockers) - 5 * len(risks))))
    return {
        "risks": risks,
        "blockers": blockers,
        "wins": wins,
        "sentiment_overall": round(overall, 2),
        "team_health_score": health,
        "kpi_deltas": [],
    }


def link_goals(items: list[dict], goals: list[dict]) -> list[dict]:
    """Keyword overlap linker — splits on word boundaries, Jaccard-ish scoring."""
    links: list[dict] = []
    for i_idx, item in enumerate(items):
        title_words = set(re.findall(r"[a-z0-9]{4,}", (item["title"] or "").lower()))
        body_words = set(re.findall(r"[a-z0-9]{4,}", (item.get("body") or "").lower()))
        words = title_words | body_words
        if not words:
            continue
        for obj in goals:
            for kr in obj.get("key_results", []):
                kr_words = set(re.findall(r"[a-z0-9]{4,}",
                                          ((kr["title"] or "") + " " + (obj["title"] or "")).lower()))
                overlap = words & kr_words
                if len(overlap) >= 2:
                    conf = min(0.9, 0.3 + 0.15 * len(overlap))
                    links.append({
                        "item_id": i_idx,
                        "key_result_id": kr["id"],
                        "contribution": 0.1,
                        "confidence": round(conf, 2),
                        "rationale": f"shared terms: {', '.join(sorted(overlap)[:4])}",
                    })
    return links
