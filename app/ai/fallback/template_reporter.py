"""Deterministic fallback reporter. Templated markdown from structured items + analysis."""
from __future__ import annotations

from datetime import date


def _bullets(xs: list[str]) -> str:
    return "\n".join(f"- {x}" for x in xs) if xs else "- _(none)_"


def render(items: list[dict], analysis: dict, *, period: str,
           period_start: date, period_end: date) -> dict:
    wins = [w["title"] for w in analysis.get("wins", [])]
    risks = [r["title"] for r in analysis.get("risks", [])]
    blockers = [b["title"] + (f" ({b['owner']})" if b.get("owner") else "")
                for b in analysis.get("blockers", [])]
    asks = [i["title"] for i in items if i.get("item_type") == "ask"]
    decisions = [i["title"] for i in items if i.get("item_type") == "decision"]
    next_up = [i["title"] for i in items
               if i.get("status") in ("in_progress", "planned")][:8]

    period_label = {"daily": "Daily", "weekly": "Weekly", "monthly": "Monthly"}.get(period, "Status")
    title = f"{period_label} Report — {period_start.isoformat()} → {period_end.isoformat()}"

    health = analysis.get("team_health_score", 0)
    sentiment = analysis.get("sentiment_overall", 0.0)

    summary = (
        f"{len(wins)} wins, {len(blockers)} blockers, {len(risks)} risks tracked. "
        f"Team health {health}/100. Sentiment {sentiment:+.2f}."
    )

    body_md = f"""# {title}

**Summary:** {summary}

## Wins
{_bullets(wins)}

## Risks
{_bullets(risks)}

## Blockers
{_bullets(blockers)}

## Decisions Made
{_bullets(decisions)}

## Asks
{_bullets(asks)}

## Next
{_bullets(next_up)}
"""
    return {
        "title": title,
        "executive_summary": summary,
        "body_md": body_md,
        "sections": {
            "wins": wins, "risks": risks, "blockers": blockers,
            "asks": asks, "decisions": decisions, "next": next_up,
        },
    }
