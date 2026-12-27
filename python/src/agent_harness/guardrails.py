"""Composable input, tool, and output guardrails."""

from __future__ import annotations

import re
from typing import Protocol

from .types import GuardrailVerdict, ToolCall


class TextGuardrail(Protocol):
    def check(self, text: str) -> GuardrailVerdict: ...


class ToolGuardrail(Protocol):
    def check_tool(self, call: ToolCall) -> GuardrailVerdict: ...


class MaxLengthGuardrail:
    """Rejects prompts or outputs exceeding a character budget."""

    def __init__(self, max_chars: int = 4000) -> None:
        self.max_chars = max_chars

    def check(self, text: str) -> GuardrailVerdict:
        if len(text) > self.max_chars:
            return GuardrailVerdict(
                allowed=False,
                rule="max_length",
                reason=f"Length {len(text)} exceeds limit of {self.max_chars} characters.",
            )
        return GuardrailVerdict(allowed=True, rule="max_length")


class SecretLeakGuardrail:
    """Blocks common API keys and private key markers in inputs or outputs."""

    _PATTERNS = (
        re.compile(r"sk-[A-Za-z0-9]{12,}"),
        re.compile(r"ghp_[A-Za-z0-9]{12,}"),
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"),
    )

    def check(self, text: str) -> GuardrailVerdict:
        for pattern in self._PATTERNS:
            if pattern.search(text):
                return GuardrailVerdict(
                    allowed=False,
                    rule="secret_leak",
                    reason="Potential secret or credential detected.",
                )
        return GuardrailVerdict(allowed=True, rule="secret_leak")


class ToolAllowlistGuardrail:
    """Ensures the agent can invoke only explicitly approved MCP tool names."""

    def __init__(self, allowed_tools: set[str] | list[str]) -> None:
        self.allowed_tools = set(allowed_tools)

    def check_tool(self, call: ToolCall) -> GuardrailVerdict:
        if call.name not in self.allowed_tools:
            return GuardrailVerdict(
                allowed=False,
                rule="tool_allowlist",
                reason=f"Tool '{call.name}' is not in the allowlist.",
            )
        return GuardrailVerdict(allowed=True, rule="tool_allowlist")
