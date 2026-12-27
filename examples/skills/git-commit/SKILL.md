---
name: git-commit
description: Draft accurate Conventional Commit messages grounded in the actual staged diff.
triggers: commit, changelog, release, conventional
version: 1.0.0
allowed-tools: git_status, git_diff_summary
---

# Git Commit Skill

## When to Use

Activate when preparing a commit message, reviewing staged changes, or summarizing commits for a release.

## Workflow

1. Inspect workspace state via `git_status` and staged changes via `git_diff_summary(staged=true)`.
2. Choose the Conventional Commit type (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`).
3. Write an imperative, <=72-character subject line summarizing *why* the change exists.
4. Ensure no secrets, temporary files, or build outputs are staged.

## Rules & Guardrails

- Never commit `.env`, API tokens, `*:Zone.Identifier`, or compiled artifacts.
- Base the commit message strictly on the inspected diff—never invent unverified changes.

## Output Format

```text
<type>(<optional-scope>): <short imperative summary>

- <concise bullet of key change>
```
