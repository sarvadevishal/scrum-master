"""Anthropic client wrapper — prompt caching, retry, usage logging.

All agents call `call_json()` — it handles caching, JSON extraction, retries, cost accounting.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import UsageEvent


@dataclass
class AICallResult:
    data: dict[str, Any]
    tokens_in: int
    tokens_out: int
    cached_in: int
    cost_cents: int
    model: str


def _client():
    from anthropic import Anthropic
    return Anthropic(api_key=settings.anthropic_api_key)


def _extract_json(text: str) -> dict[str, Any]:
    """Tolerant JSON extractor — looks for first {...} block."""
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        raise ValueError(f"No JSON object in model output: {text[:200]}")
    return json.loads(m.group(0))


def _cost_cents(model: str, tokens_in: int, cached_in: int, tokens_out: int) -> int:
    """Rough cost in cents based on configured rates + cache discount."""
    s = settings
    is_opus = "opus" in model.lower()
    in_rate = s.opus_cost_in_per_mtok if is_opus else s.haiku_cost_in_per_mtok
    out_rate = s.opus_cost_out_per_mtok if is_opus else s.haiku_cost_out_per_mtok
    non_cached_in = max(0, tokens_in - cached_in)
    cost_millicents = (
        non_cached_in * in_rate
        + cached_in * in_rate * s.cache_discount
        + tokens_out * out_rate
    ) / 1000  # per-M-tok → per-tok, and rates are in cents
    return max(0, int(cost_millicents / 1000))


def call_json(
    *,
    model: str,
    system: str,
    cached_context: str,
    user_prompt: str,
    db: Session,
    tenant_id: int,
    user_id: int,
    event: str,
    max_tokens: int = 4096,
    temperature: float = 0.2,
) -> AICallResult:
    """Call Claude with prompt caching. Retries once on JSON parse failure.

    `system` is the tiny stable system prompt.
    `cached_context` is the large reusable block (schema, goals catalog) — cached.
    `user_prompt` is the per-request payload (the paste, the items, etc.) — NOT cached.
    """
    if not settings.anthropic_api_key:
        raise RuntimeError("AI mode not configured (ANTHROPIC_API_KEY missing)")

    client = _client()

    def _once(extra_user: str = "") -> AICallResult:
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": cached_context,
                        "cache_control": {"type": "ephemeral"},
                    },
                    {
                        "type": "text",
                        "text": user_prompt + ("\n\n" + extra_user if extra_user else ""),
                    },
                ],
            }
        ]
        resp = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
            messages=messages,
        )
        # Usage
        usage = resp.usage
        tin = getattr(usage, "input_tokens", 0) or 0
        tout = getattr(usage, "output_tokens", 0) or 0
        cached_in = (
            getattr(usage, "cache_read_input_tokens", 0) or 0
        ) + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
        text = "".join(block.text for block in resp.content if block.type == "text")
        data = _extract_json(text)
        cost = _cost_cents(model, tin, cached_in, tout)
        return AICallResult(
            data=data, tokens_in=tin, tokens_out=tout, cached_in=cached_in,
            cost_cents=cost, model=model,
        )

    try:
        result = _once()
    except ValueError:
        # One retry with a nudge
        result = _once("Respond with valid JSON only. No prose, no code fences.")

    # Log usage
    db.add(UsageEvent(
        tenant_id=tenant_id, user_id=user_id, event=event,
        tokens_in=result.tokens_in, tokens_out=result.tokens_out,
        model=result.model, cost_cents=result.cost_cents,
    ))
    db.flush()
    return result
