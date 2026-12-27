---
name: debugging
description: Systematic root-cause debugging workflow with minimal, test-verified fixes.
triggers: debug, error, traceback, exception, failing, crash
version: 1.0.0
allowed-tools: git_status, search_code, read_snippet, list_todos
---

# Debugging Skill

## When to Use

Activate when diagnosing test failures, runtime exceptions, regressions, or unexpected behavior.

## Workflow

1. **Reproduce first:** identify the exact failing command, stack trace, or input before editing code.
2. **Isolate the root cause:** locate the failing symbol with `search_code` and inspect the implementation via `read_snippet`.
3. **Form a falsifiable hypothesis:** explain *why* the current code produces the observed failure.
4. **Apply the minimal fix:** change only what addresses the root cause; avoid unrelated refactoring.
5. **Verify:** re-run the failing test and the broader test suite to confirm no regressions.

## Rules & Guardrails

- Never silence errors with bare `except: pass` or empty `catch` blocks.
- Do not guess at fixes without reading the failing code path first.
- Add or update a regression test covering the failure mode.

## Output Format

Summarize: **Root Cause** → **Fix Applied (`file:line`)** → **Verification Command & Result**.
