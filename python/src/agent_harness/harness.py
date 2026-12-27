"""Core AgentHarness orchestrator wiring MCP, Skills, Guardrails, Hooks, and Plugins."""

from __future__ import annotations

from typing import Protocol

from .guardrails import TextGuardrail, ToolGuardrail
from .hooks import HookBus
from .mcp import McpRegistry
from .plugins import Plugin
from .skills import SkillLoader
from .types import (
    AgentRequest,
    AgentResponse,
    ModelReply,
    Skill,
    ToolCall,
    ToolDefinition,
    ToolResult,
)


class ModelProvider(Protocol):
    def generate(
        self,
        prompt: str,
        skills: list[Skill],
        tools: list[ToolDefinition],
        tool_results: list[ToolResult],
    ) -> ModelReply: ...


class EchoDemoModel:
    """Zero-dependency local model provider for tests and quickstart demos."""

    def generate(
        self,
        prompt: str,
        skills: list[Skill],
        tools: list[ToolDefinition],
        tool_results: list[ToolResult],
    ) -> ModelReply:
        lowered = prompt.lower()
        # Request an MCP tool call on the first turn if the prompt mentions `ping` or `repo`.
        if not tool_results:
            available = {t.name for t in tools}
            if "ping" in lowered and "ping" in available:
                return ModelReply(
                    text="",
                    tool_calls=(ToolCall(name="ping", arguments={"msg": "hello from python"}),),
                )
            if "repo" in lowered and "repo_info" in available:
                return ModelReply(
                    text="",
                    tool_calls=(ToolCall(name="repo_info", arguments={"name": "agent-harness"}),),
                )

        skill_names = ", ".join(s.name for s in skills) or "none"
        tool_summary = "; ".join(f"{r.name}={r.content}" for r in tool_results) or "none"
        return ModelReply(
            text=f"[DemoModel] prompt='{prompt}' | skills=[{skill_names}] | tools=[{tool_summary}]"
        )


class AgentHarness:
    """Lightweight developer agent runtime coordinating all 5 harness primitives."""

    def __init__(self, model: ModelProvider | None = None) -> None:
        self.model: ModelProvider = model or EchoDemoModel()
        self.mcp = McpRegistry()
        self.skills = SkillLoader()
        self.hooks = HookBus()
        self.input_guardrails: list[TextGuardrail] = []
        self.tool_guardrails: list[ToolGuardrail] = []
        self.output_guardrails: list[TextGuardrail] = []
        self.plugins: list[str] = []

    def use(self, plugin: Plugin) -> "AgentHarness":
        plugin.register(self)
        self.plugins.append(plugin.name)
        return self

    def add_input_guardrail(self, guardrail: TextGuardrail) -> "AgentHarness":
        self.input_guardrails.append(guardrail)
        return self

    def add_tool_guardrail(self, guardrail: ToolGuardrail) -> "AgentHarness":
        self.tool_guardrails.append(guardrail)
        return self

    def add_output_guardrail(self, guardrail: TextGuardrail) -> "AgentHarness":
        self.output_guardrails.append(guardrail)
        return self

    def run(self, request: AgentRequest | str) -> AgentResponse:
        req = AgentRequest(prompt=request) if isinstance(request, str) else request
        events: list[str] = []

        self.hooks.emit("before_run", {"prompt": req.prompt})
        events.append("before_run")

        # 1. Input guardrails
        for guardrail in self.input_guardrails:
            verdict = guardrail.check(req.prompt)
            if not verdict.allowed:
                self.hooks.emit(
                    "on_guardrail_block",
                    {"stage": "input", "rule": verdict.rule, "reason": verdict.reason},
                )
                events.append("on_guardrail_block")
                return AgentResponse(
                    output=f"Blocked by input guardrail ({verdict.rule}): {verdict.reason}",
                    blocked=True,
                    blocked_rule=verdict.rule,
                    blocked_reason=verdict.reason,
                    events=events,
                )

        # 2. Match SKILL.md skills
        matched = self.skills.match(req.prompt)
        tools = self.mcp.list_tools()

        # 3. Model call + optional single-round MCP tool execution
        tool_results: list[ToolResult] = []
        reply = self.model.generate(req.prompt, matched, tools, tool_results)

        if reply.tool_calls:
            for call in reply.tool_calls:
                for tg in self.tool_guardrails:
                    verdict = tg.check_tool(call)
                    if not verdict.allowed:
                        self.hooks.emit(
                            "on_guardrail_block",
                            {"stage": "tool", "rule": verdict.rule, "reason": verdict.reason},
                        )
                        events.append("on_guardrail_block")
                        return AgentResponse(
                            output=f"Blocked by tool guardrail ({verdict.rule}): {verdict.reason}",
                            blocked=True,
                            blocked_rule=verdict.rule,
                            blocked_reason=verdict.reason,
                            matched_skills=[s.name for s in matched],
                            events=events,
                        )

                self.hooks.emit("before_tool", {"tool": call.name, "arguments": call.arguments})
                events.append("before_tool")

                rpc_resp = self.mcp.handle_rpc(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": call.name, "arguments": call.arguments},
                    }
                )
                res_payload = rpc_resp.get("result", {})
                tr = ToolResult(
                    name=call.name,
                    content=str(res_payload.get("content", "")),
                    is_error=bool(res_payload.get("is_error", False)),
                )
                tool_results.append(tr)

                self.hooks.emit("after_tool", {"tool": call.name, "is_error": tr.is_error})
                events.append("after_tool")

            reply = self.model.generate(req.prompt, matched, tools, tool_results)

        # 4. Output guardrails
        for guardrail in self.output_guardrails:
            verdict = guardrail.check(reply.text)
            if not verdict.allowed:
                self.hooks.emit(
                    "on_guardrail_block",
                    {"stage": "output", "rule": verdict.rule, "reason": verdict.reason},
                )
                events.append("on_guardrail_block")
                return AgentResponse(
                    output=f"Blocked by output guardrail ({verdict.rule}): {verdict.reason}",
                    blocked=True,
                    blocked_rule=verdict.rule,
                    blocked_reason=verdict.reason,
                    matched_skills=[s.name for s in matched],
                    tool_results=tool_results,
                    events=events,
                )

        self.hooks.emit("after_run", {"output_length": len(reply.text)})
        events.append("after_run")

        return AgentResponse(
            output=reply.text,
            blocked=False,
            matched_skills=[s.name for s in matched],
            tool_results=tool_results,
            events=events,
        )
