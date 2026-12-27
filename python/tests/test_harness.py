"""Unit tests for the Python agent-harness."""

from __future__ import annotations

from pathlib import Path
import unittest

from agent_harness import (
    AgentHarness,
    AuditPlugin,
    MaxLengthGuardrail,
    McpRegistry,
    ModelReply,
    SecretLeakGuardrail,
    ToolAllowlistGuardrail,
    ToolCall,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


class _ForcedToolModel:
    def __init__(self, tool_name: str, output_text: str = "done") -> None:
        self.tool_name = tool_name
        self.output_text = output_text

    def generate(self, prompt, skills, tools, tool_results) -> ModelReply:
        if not tool_results:
            return ModelReply(text="", tool_calls=(ToolCall(name=self.tool_name, arguments={}),))
        return ModelReply(text=self.output_text)


class TestAgentHarness(unittest.TestCase):
    def test_mcp_json_rpc_list_and_call(self) -> None:
        mcp = McpRegistry()
        mcp.register("add_one", "Adds 1", lambda args: str(int(args["x"]) + 1))

        list_resp = mcp.handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertEqual(list_resp["result"]["tools"][0]["name"], "add_one")

        call_resp = mcp.handle_rpc(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "add_one", "arguments": {"x": 41}},
            }
        )
        self.assertFalse(call_resp["result"]["is_error"])
        self.assertEqual(call_resp["result"]["content"], "42")

    def test_end_to_end_skills_mcp_plugin_and_hooks(self) -> None:
        audit = AuditPlugin()
        harness = (
            AgentHarness()
            .use(audit)
            .add_input_guardrail(MaxLengthGuardrail(200))
            .add_input_guardrail(SecretLeakGuardrail())
            .add_tool_guardrail(ToolAllowlistGuardrail(["ping"]))
            .add_output_guardrail(SecretLeakGuardrail())
        )
        loaded = harness.skills.load_directory(REPO_ROOT / "examples" / "skills")
        self.assertGreaterEqual(len(loaded), 2)

        resp = harness.run("Please review my SQL query and ping the server")
        self.assertFalse(resp.blocked)
        self.assertIn("code-review", resp.matched_skills)
        self.assertIn("sql-safety", resp.matched_skills)
        self.assertEqual(len(resp.tool_results), 1)
        self.assertEqual(resp.tool_results[0].name, "ping")
        self.assertEqual(resp.events, ["before_run", "before_tool", "after_tool", "after_run"])
        self.assertEqual(len(audit.audit_log), 4)

    def test_input_secret_guardrail_blocks(self) -> None:
        harness = AgentHarness().add_input_guardrail(SecretLeakGuardrail())
        resp = harness.run("Here is my key sk-secretvalue12345678")
        self.assertTrue(resp.blocked)
        self.assertEqual(resp.blocked_rule, "secret_leak")
        self.assertIn("on_guardrail_block", resp.events)

    def test_tool_allowlist_guardrail_blocks(self) -> None:
        harness = AgentHarness(model=_ForcedToolModel("rm_rf")).add_tool_guardrail(
            ToolAllowlistGuardrail(["ping"])
        )
        resp = harness.run("delete everything")
        self.assertTrue(resp.blocked)
        self.assertEqual(resp.blocked_rule, "tool_allowlist")

    def test_output_secret_guardrail_blocks(self) -> None:
        harness = (
            AgentHarness(model=_ForcedToolModel("ping", output_text="leaked ghp_1234567890abcdef"))
            .use(AuditPlugin())
            .add_output_guardrail(SecretLeakGuardrail())
        )
        resp = harness.run("ping")
        self.assertTrue(resp.blocked)
        self.assertEqual(resp.blocked_rule, "secret_leak")


if __name__ == "__main__":
    unittest.main()
