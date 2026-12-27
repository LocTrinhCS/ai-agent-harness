"""Plugin protocol and a built-in audit/developer plugin."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from .types import HookEvent

if TYPE_CHECKING:
    from .harness import AgentHarness


class Plugin(Protocol):
    @property
    def name(self) -> str: ...

    def register(self, harness: "AgentHarness") -> None: ...


class AuditPlugin:
    """Built-in plugin that records lifecycle events and registers a `ping` MCP tool."""

    def __init__(self) -> None:
        self.audit_log: list[HookEvent] = []

    @property
    def name(self) -> str:
        return "audit-plugin"

    def register(self, harness: "AgentHarness") -> None:
        harness.mcp.register(
            name="ping",
            description="Health-check tool returning pong with optional message",
            handler=lambda args: f"pong: {args.get('msg', 'ok')}",
        )
        for event_name in (
            "before_run",
            "before_tool",
            "after_tool",
            "after_run",
            "on_guardrail_block",
        ):
            harness.hooks.on(event_name, self._record)

    def _record(self, event: HookEvent) -> None:
        self.audit_log.append(event)
