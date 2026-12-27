# Agent Harness Architecture Specification

All three language runtimes (`python/`, `go/`, `java/`) implement the same minimal contract so developers can switch languages without re-learning concepts.

## 1. MCP (Model Context Protocol) Bridge

Tools are exposed via a minimal JSON-RPC 2.0 request/response envelope:

- `tools/list` → returns registered tool descriptors (`name`, `description`).
- `tools/call` → invokes a named tool with `arguments` (string-keyed map) and returns `{content, is_error}`.

Each SDK provides an in-memory MCP registry implementing `handle_rpc(request)` so developers can test locally with zero network dependencies and swap in stdio/HTTP transports for real MCP servers.

## 2. Skills (`SKILL.md`)

Skills are Markdown directories containing a `SKILL.md` file with lightweight frontmatter:

```markdown
---
name: code-review
description: Structured code review checklist for pull requests
triggers: review, diff, pr, bug
---
# Code Review Instructions
...
```

When a user prompt contains any trigger keyword (case-insensitive substring match), the harness injects the matching skill body into the model's context and records which skills were activated in `AgentResponse.matched_skills`.

## 3. Guardrails

Three enforcement checkpoints return a `GuardrailVerdict(allowed, rule, reason)`:

1. **Input guardrails** — run before skill loading or model inference (e.g., `MaxLengthGuardrail`, `SecretLeakGuardrail`).
2. **Tool guardrails** — run before every MCP `tools/call` invocation (e.g., `ToolAllowlistGuardrail`).
3. **Output guardrails** — run before returning model output to the caller (e.g., preventing secrets from leaking in responses).

Any `allowed = false` verdict aborts execution cleanly, emits an `on_guardrail_block` hook event, and returns a structured blocked `AgentResponse`.

## 4. Hooks

A synchronous lifecycle event bus supports subscribing callbacks to:

- `before_run`
- `before_tool`
- `after_tool`
- `after_run`
- `on_guardrail_block`

Hooks receive a typed `HookEvent(name, payload)` for structured logging, tracing, or metrics.

## 5. Plugins

A plugin is a self-contained module implementing `name()` and `register(harness)`. Calling `harness.use(plugin)` installs any combination of MCP tools, skills, guardrails, and hooks in one step.
