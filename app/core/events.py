"""In-process event bus. Paid webhook delivery slots in here later."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

_subscribers: dict[str, list[Callable[[dict[str, Any]], None]]] = defaultdict(list)


def subscribe(event: str, handler: Callable[[dict[str, Any]], None]) -> None:
    _subscribers[event].append(handler)


def publish(event: str, payload: dict[str, Any]) -> None:
    for h in _subscribers.get(event, []):
        try:
            h(payload)
        except Exception:
            # Events are fire-and-forget; don't crash the request.
            pass
