# AGENTS.md

Instructions for AI coding agents working in `ai-agent-harness`.

## Project Overview

`ai-agent-harness` is a minimal, zero-dependency polyglot AI Agent Harness implemented in **Python (3.10+)**, **Go (1.22+)**, and **Java (17+)** around five shared primitives: **MCP**, **Skills**, **Guardrails**, **Hooks**, and **Plugins**.

## Repository Map

- `spec/architecture.md` — Cross-language contract for MCP, Skills, Guardrails, Hooks, and Plugins.
- `docs/CONVENTIONS.md` — Best-practice conventions for `AGENTS.md`, `SKILL.md`, and MCP tools.
- `examples/mcp/` — Runnable software-engineering MCP stdio server (`dev_tools_server.py`) and `mcp.json`.
- `examples/skills/` — Reusable `SKILL.md` packs following progressive-disclosure conventions.
- `python/` — Python 3.10+ SDK, quickstart, and `unittest` suite.
- `go/` — Go 1.22+ SDK, quickstart CLI, and `testing` suite.
- `java/` — Java 17+ SDK, `pom.xml`, quickstart, and zero-dependency test runner.

## Verification Commands

Always run the relevant checks after editing code:

```bash
# Python
make test-python && make demo-python

# Go
make test-go && make demo-go

# Java
make test-java && make demo-java
```

## Engineering Conventions

1. **Zero external dependencies:** Keep core Python, Go, and Java SDKs pure standard library so every runtime builds and tests offline in seconds.
2. **Cross-language parity:** When adding a primitive or changing the harness lifecycle, keep `python/`, `go/`, `java/`, and `spec/architecture.md` aligned.
3. **Safe file & tool boundaries:** MCP tools operating on local files MUST validate paths against the configured workspace root and reject path traversal (`..`).
4. **Skills follow progressive disclosure:** Keep each `SKILL.md` concise and place long checklists or templates in `references/`.
5. **Never commit secrets or build outputs:** Keep `.env`, keys, `__pycache__/`, and `java/out/` untracked.
