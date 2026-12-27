"""Quickstart demo for the Python agent-harness."""

from __future__ import annotations

from pathlib import Path

from agent_harness import (
    AgentHarness,
    AuditPlugin,
    MaxLengthGuardrail,
    SecretLeakGuardrail,
    ToolAllowlistGuardrail,
)


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    audit = AuditPlugin()

    harness = (
        AgentHarness()
        .use(audit)
        .add_input_guardrail(MaxLengthGuardrail(max_chars=500))
        .add_input_guardrail(SecretLeakGuardrail())
        .add_tool_guardrail(ToolAllowlistGuardrail(["ping", "repo_info"]))
        .add_output_guardrail(SecretLeakGuardrail())
    )

    harness.mcp.register(
        name="repo_info",
        description="Return basic metadata for a repository",
        handler=lambda args: f"repo={args.get('name', 'unknown')} (status=active)",
    )
    harness.skills.load_directory(repo_root / "examples" / "skills")

    print("=== 1. Safe Developer Query (Skill + MCP Tool + Hooks) ===")
    res1 = harness.run("Please review this repo and check for bugs")
    print(f"Output:         {res1.output}")
    print(f"Matched skills: {res1.matched_skills}")
    print(f"Events:         {res1.events}")

    print("\n=== 2. Secret-Leak Query (Blocked by Input Guardrail) ===")
    res2 = harness.run("Use my token ghp_1234567890abcdef to push")
    print(f"Blocked:        {res2.blocked} ({res2.blocked_rule})")
    print(f"Output:         {res2.output}")
    print(f"Audit log size: {len(audit.audit_log)} events")


if __name__ == "__main__":
    main()
