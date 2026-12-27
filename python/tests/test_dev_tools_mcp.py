"""Integration tests for the stdio software-engineering MCP server and best-practice skills."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

from agent_harness import SkillLoader

REPO_ROOT = Path(__file__).resolve().parents[2]
MCP_SERVER = REPO_ROOT / "examples" / "mcp" / "dev_tools_server.py"


def _send_rpc_batch(requests: list[dict]) -> list[dict]:
    stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    proc = subprocess.run(
        [sys.executable, str(MCP_SERVER), "--root", str(REPO_ROOT)],
        input=stdin_payload,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"MCP server failed ({proc.returncode}): {proc.stderr}")
    return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]


class TestDevToolsMcpAndSkills(unittest.TestCase):
    def test_mcp_stdio_initialize_list_and_software_tools(self) -> None:
        responses = _send_rpc_batch(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "search_code", "arguments": {"query": "GuardrailVerdict", "max_results": 3}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "read_snippet", "arguments": {"path": "AGENTS.md", "start_line": 1, "end_line": 5}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {"name": "read_snippet", "arguments": {"path": "../../etc/passwd"}},
                },
            ]
        )

        # Notification produces no response, so 5 responses total.
        self.assertEqual(len(responses), 5)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "dev-tools-mcp")

        tool_names = {t["name"] for t in responses[1]["result"]["tools"]}
        self.assertTrue({"git_status", "git_diff_summary", "search_code", "read_snippet", "list_todos"}.issubset(tool_names))

        search_res = responses[2]["result"]
        self.assertFalse(search_res["isError"])
        self.assertIn("GuardrailVerdict", search_res["content"][0]["text"])

        snippet_res = responses[3]["result"]
        self.assertFalse(snippet_res["isError"])
        self.assertIn("# AGENTS.md", snippet_res["content"][0]["text"])

        # Path traversal must be blocked cleanly.
        traversal_res = responses[4]["result"]
        self.assertTrue(traversal_res["isError"])
        self.assertIn("escapes workspace root", traversal_res["content"][0]["text"])

    def test_best_practice_skills_load_and_trigger(self) -> None:
        loader = SkillLoader()
        loaded = loader.load_directory(REPO_ROOT / "examples" / "skills")
        names = {s.name for s in loaded}
        self.assertEqual(names, {"code-review", "sql-safety", "debugging", "git-commit"})

        debug_matches = [s.name for s in loader.match("Help me debug this failing traceback")]
        self.assertIn("debugging", debug_matches)

        commit_matches = [s.name for s in loader.match("Write a conventional commit message")]
        self.assertIn("git-commit", commit_matches)


if __name__ == "__main__":
    unittest.main()
