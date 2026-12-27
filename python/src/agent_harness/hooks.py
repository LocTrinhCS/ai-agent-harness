"""Lifecycle hook event bus."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

from .types import HookEvent

HookCallback = Callable[[HookEvent], None]


class HookBus:
    """Synchronous pub/sub bus for agent lifecycle events."""

    def __init__(self) -> None:
        self._listeners: dict[str, list[HookCallback]] = defaultdict(list)

    def on(self, event_name: str, callback: HookCallback) -> None:
        self._listeners[event_name].append(callback)

    def emit(self, event_name: str, payload: dict[str, Any] | None = None) -> HookEvent:
        event = HookEvent(name=event_name, payload=payload or {})
        for callback in self._listeners.get(event_name, ()):
            callback(event)
        return event
