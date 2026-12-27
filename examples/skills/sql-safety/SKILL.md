---
name: sql-safety
description: Safe SQL migration and query review guidelines
triggers: sql, query, migration, database, table
---
# SQL Safety Skill

When generating or reviewing SQL:
1. Always use parameterized queries; never concatenate untrusted user input.
2. Check migrations for blocking table locks and missing indexes.
3. Require explicit WHERE clauses on UPDATE and DELETE statements.
