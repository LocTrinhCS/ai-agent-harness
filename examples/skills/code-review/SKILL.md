---
name: code-review
description: Structured code review workflow for pull requests, diffs, and refactorings.
triggers: review, diff, pr, bug, refactor
version: 1.0.0
allowed-tools: git_status, git_diff_summary, search_code, read_snippet
---

# Code Review Skill

## When to Use

Activate when asked to review a pull request, inspect a local diff, audit code quality, or spot bugs before merging.

## Workflow

1. Inspect changed files via `git_status` and `git_diff_summary`.
2. Read the surrounding context of modified functions using `read_snippet`.
3. Evaluate in strict priority order:
   - **Correctness & Edge Cases:** null/empty inputs, boundary conditions, race conditions, error handling.
   - **Security:** secrets, injection vectors, path traversal, unsafe deserialization (see `references/security-checklist.md`).
   - **Maintainability:** clear naming, small cohesive functions, test coverage.
4. Separate **Blocking Issues** from optional **Suggestions**.

## Rules & Guardrails

- Never invent line numbers or symbols you did not inspect.
- Anchor every finding to an exact `path:line` reference and concrete fix.
- Do not suggest style-only rewrites unrelated to the diff.

## Output Format

```markdown
### Summary
<1-2 sentence assessment>

### Blocking Issues
- `path/to/file:line` — <issue and concrete fix>

### Suggestions
- `path/to/file:line` — <optional improvement>
```

## References

- Detailed security rubric: `references/security-checklist.md`
