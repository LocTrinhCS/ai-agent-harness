# Best-Practice Conventions for Agent Markdown, Skills, and MCP

This guide documents the Markdown and tooling conventions used throughout `ai-agent-harness`.

## 1. Repository-Level Instructions (`AGENTS.md`)

Place a single `AGENTS.md` at the repository root as the entry point for any AI coding agent (Antigravity, Claude Code, Codex, Cursor, etc.):

- **Keep it short and scannable** (under ~100 lines): map directories, exact build/test commands, and non-negotiable engineering rules.
- **Avoid duplicating code:** Point to source files and specs instead of pasting large code blocks that drift out of date.
- **Use imperative rules:** State exact commands and verification gates (`make test-python`, `make test-java`, `make test-go`).

## 2. Modular Agent Skills (`SKILL.md`)

Skills follow the open `SKILL.md` folder convention:

```text
examples/skills/
└── <skill-name>/
    ├── SKILL.md                # YAML frontmatter + concise procedural steps
    └── references/             # Optional detailed checklists/specs (loaded on demand)
        └── checklist.md
```

### Frontmatter Contract

```yaml
---
name: code-review
description: Review pull requests and diffs for correctness, security, and maintainability.
triggers: review, diff, pr, bug, refactor
version: 1.0.0
allowed-tools: git_status, git_diff_summary, search_code, read_snippet
---
```

### Skill Authoring Best Practices

1. **Clear trigger boundary:** Write `description` and `triggers` so the harness loads the skill only when relevant.
2. **Consistent section structure:**
   - `## When to Use`
   - `## Workflow` (numbered, concrete steps)
   - `## Rules & Guardrails` (explicit "must" / "never" constraints)
   - `## Output Format` (predictable response template)
   - `## References` (links to deeper docs in `references/`)
3. **Progressive disclosure:** Keep `SKILL.md` focused on the core procedure (~40–120 lines) and move exhaustive checklists or rubrics into `references/`.
4. **Least-privilege tool list:** Declare `allowed-tools` so tool guardrails can enforce what the skill is permitted to invoke.

## 3. Software-Engineering MCP Tools

When designing MCP tools for developer agents:

- **Small, composable read-only primitives first:** `git_status`, `git_diff_summary`, `search_code`, `read_snippet`, `list_todos`.
- **Workspace sandboxing:** Resolve every file path relative to a configured `--root` directory and reject any path escaping that root.
- **Deterministic, bounded output:** Cap line counts and match limits so tool outputs never flood the model context window.
- **Standard JSON-RPC 2.0 envelope:** Implement `initialize`, `tools/list`, and `tools/call` over stdio so any MCP-compatible client or harness can connect directly.
