---
name: sql-safety
description: Safe SQL query authoring and zero-downtime migration review guidelines.
triggers: sql, query, migration, database, table
version: 1.0.0
allowed-tools: search_code, read_snippet
---

# SQL Safety Skill

## When to Use

Activate when writing SQL queries, auditing database migrations, or reviewing ORM code that generates raw SQL.

## Workflow

1. Locate all raw SQL strings and migration scripts using `search_code`.
2. Inspect each query in context with `read_snippet`.
3. Verify parameterization, indexing, and locking behavior before approving.

## Rules & Guardrails

- **Always parameterize user inputs** (`$1`, `?`, `:param`); never interpolate untrusted strings into SQL.
- **Require explicit `WHERE` clauses** on every `UPDATE` and `DELETE` statement.
- **Flag blocking DDL locks:** adding non-null columns with volatile defaults, dropping columns in use, or creating indexes without `CONCURRENTLY` on large tables.
- **Verify rollback safety:** every schema migration should specify a safe forward/backward path.

## Output Format

Report findings grouped as **Injection Risks**, **Locking / Migration Risks**, and **Indexing Recommendations**.
