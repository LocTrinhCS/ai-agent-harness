# ai-agent-harness

[![CI](https://github.com/LocTrinhCS/ai-agent-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/LocTrinhCS/ai-agent-harness/actions/workflows/ci.yml)

A minimal, zero-dependency **AI Agent Harness** for developers implemented idiomatically in **Python**, **Go**, and **Java** with one unified architecture.

Designed to be simple to read, easy to extend, and runnable out-of-the-box without heavy frameworks.

## Core Primitives

Every language implementation provides the exact same 5 building blocks:

| Primitive | Purpose | Built-in Example |
|---|---|---|
| **MCP** | JSON-RPC 2.0 tool registry (`tools/list`, `tools/call`) for external/local tool servers | In-memory MCP server + `echo` / `repo_info` tools |
| **Skills** | Markdown (`SKILL.md`) instruction packs with frontmatter triggers injected dynamically into context | [`examples/skills/code-review/SKILL.md`](examples/skills/code-review/SKILL.md), [`sql-safety/SKILL.md`](examples/skills/sql-safety/SKILL.md) |
| **Guardrails** | Composable input, tool, and output safety checks returning `{allowed, rule, reason}` | Secret leak blocker, max-length check, tool allowlist |
| **Hooks** | Lifecycle event bus (`before_run`, `before_tool`, `after_tool`, `after_run`, `on_guardrail_block`) | Audit logger & execution latency tracker |
| **Plugins** | Modular bundles (`register(harness)`) packaging tools, skills, guardrails, and hooks together | `AuditPlugin` / `DevToolsPlugin` |

## Execution Lifecycle

```text
User Input
  │
  ├─► [Hook: before_run]
  ├─► [Input Guardrails] ──(blocked)──► [Hook: on_guardrail_block] ──► Safe Refusal
  ├─► [Skill Loader] (matches SKILL.md triggers -> system context)
  ├─► [Model Provider] ──► optional Tool Calls
  │        │
  │        ├─► [Tool Guardrails] (allowlist check)
  │        ├─► [Hook: before_tool]
  │        ├─► [MCP Bridge: tools/call]
  │        └─► [Hook: after_tool]
  ├─► [Output Guardrails] ──(blocked)──► [Hook: on_guardrail_block] ──► Safe Refusal
  └─► [Hook: after_run] ──► AgentResponse
```

See [spec/architecture.md](spec/architecture.md) for the full cross-language contract.

## Repository Layout

```text
.
├── spec/
│   └── architecture.md        # Shared cross-language harness & MCP contract
├── examples/
│   └── skills/                # Shared SKILL.md bundles loaded by Python, Go & Java
│       ├── code-review/SKILL.md
│       └── sql-safety/SKILL.md
├── python/                    # Python 3.10+ (zero external deps)
├── go/                        # Go 1.22+ (zero external deps)
├── java/                      # Java 17+ (zero external deps + pom.xml)
├── .github/workflows/ci.yml   # 3-language CI (Python + Go + Java)
└── Makefile
```

## Quick Start

### Python (3.10+)

```bash
PYTHONPATH=python/src python3 python/examples/quickstart.py
PYTHONPATH=python/src python3 -m unittest discover -s python/tests -v
```

### Go (1.22+)

```bash
cd go
go run ./cmd/quickstart
go test -v ./...
```

### Java (17+)

```bash
# Zero-dependency javac build & test
mkdir -p java/out
javac -d java/out $(find java/src/main/java java/src/test/java -name "*.java")
java -ea -cp java/out dev.agentharness.AgentHarnessTest
java -cp java/out dev.agentharness.QuickstartMain

# Or with Maven (if installed):
# cd java && mvn test
```

Or use the root `Makefile`:

```bash
make test-python
make test-go
make test-java
```
