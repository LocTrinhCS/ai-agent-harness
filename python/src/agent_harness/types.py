"""Core data structures shared across the Python agent harness."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolResult:
    name: str
    content: str
    is_error: bool = False


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    triggers: tuple[str, ...]
    body: str
    source_path: str = ""


@dataclass(frozen=True)
class GuardrailVerdict:
    allowed: bool
    rule: str
    reason: str = ""


@dataclass(frozen=True)
class HookEvent:
    name: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelReply:
    text: str
    tool_calls: tuple[ToolCall, ...] = ()


@dataclass(frozen=True)
class AgentRequest:
    prompt: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResponse:
    output: str
    blocked: bool = False
    blocked_rule: str = ""
    blocked_reason: str = ""
    matched_skills: list[str] = field(default_factory=list)
    tool_results: list[ToolResult] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
