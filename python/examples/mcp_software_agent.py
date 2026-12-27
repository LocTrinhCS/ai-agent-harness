"""Example: connect Python AgentHarness to the stdio software-engineering MCP server."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from agent_harness import (
    AgentHarness,
    AuditPlugin,
    ModelReply,
    SecretLeakGuardrail,
    ToolAllowlistGuardrail,
    ToolCall,
)


class StdioMcpClient:
    """Minimal line-delimited JSON-RPC 2.0 client for a local stdio MCP server."""

    def __init__(self, command: list[str]) -> None:
        self._proc = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        self._next_id = 1
        self.request("initialize", {"protocolVersion": "2024-11-05"})

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self._proc.stdin is not None and self._proc.stdout is not None
        payload: dict[str, Any] = {"jsonrpc": "2.0", "id": self._next_id, "method": method}
        self._next_id += 1
        if params is not None:
            payload["params"] = params
        self._proc.stdin.write(json.dumps(payload) + "\n")
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()
        return json.loads(line)

    def register_into(self, harness: AgentHarness) -> list[str]:
        listed = self.request("tools/list")["result"]["tools"]
        names: list[str] = []
        for tool in listed:
            tool_name = tool["name"]
            tool_desc = tool.get("description", "")

            def _make_handler(t_name: str):
                def _call(args: dict[str, Any]) -> str:
                    res = self.request("tools/call", {"name": t_name, "arguments": args})["result"]
                    items = res.get("content", [])
                    return items[0]["text"] if items else ""

                return _call

            harness.mcp.register(tool_name, tool_desc, _make_handler(tool_name))
            names.append(tool_name)
        return names

    def close(self) -> None:
        if self._proc.stdin:
            self._proc.stdin.close()
        self._proc.wait(timeout=5)


class SoftwareReviewDemoModel:
    """Demonstrates calling real software-engineering MCP tools during a code review."""

    def generate(self, prompt, skills, tools, tool_results) -> ModelReply:
        if not tool_results:
            return ModelReply(
                text="",
                tool_calls=(
                    ToolCall(name="git_status", arguments={}),
                    ToolCall(name="search_code", arguments={"query": "GuardrailVerdict", "max_results": 3}),
                ),
            )
        skill_names = ", ".join(s.name for s in skills) or "none"
        summary = "\n".join(f"- {r.name}:\n  {r.content.replace(chr(10), chr(10) + '  ')}" for r in tool_results)
        return ModelReply(text=f"Matched skills: [{skill_names}]\nMCP tool findings:\n{summary}")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    server_script = repo_root / "examples" / "mcp" / "dev_tools_server.py"
    client = StdioMcpClient([sys.executable, str(server_script), "--root", str(repo_root)])
    try:
        audit = AuditPlugin()
        harness = (
            AgentHarness(model=SoftwareReviewDemoModel())
            .use(audit)
            .add_input_guardrail(SecretLeakGuardrail())
            .add_tool_guardrail(
                ToolAllowlistGuardrail(["git_status", "git_diff_summary", "search_code", "read_snippet"])
            )
            .add_output_guardrail(SecretLeakGuardrail())
        )
        registered = client.register_into(harness)
        harness.skills.load_directory(repo_root / "examples" / "skills")

        print(f"Connected to dev-tools MCP server. Tools: {registered}")
        resp = harness.run("Please review GuardrailVerdict usage and check git status")
        print(resp.output)
        print(f"Lifecycle events: {resp.events}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
