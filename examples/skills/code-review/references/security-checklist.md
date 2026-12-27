# Security Review Checklist (Progressive Disclosure Reference)

Load this reference during code reviews touching authentication, file I/O, networking, SQL, or shell execution.

## 1. Secrets & Credentials
- No hardcoded API keys (`sk-*`, `ghp_*`, `AKIA*`), passwords, or private key blocks in code or tests.
- Sensitive values come from environment variables or secret managers and are excluded from logs.

## 2. Input & Path Validation
- File paths resolved relative to an allowlisted root (`Path.resolve()` + containment check) to prevent `../` path traversal.
- External inputs validated for type, length, and allowed character sets before use.

## 3. Injection & Execution Safety
- SQL queries use parameterized placeholders (`?`, `$1`), never string interpolation.
- Subprocess invocations pass explicit argument lists (`shell=False`) rather than interpolated shell strings.

## 4. Least Privilege
- MCP tools and plugins expose the minimum permissions required (read-only by default unless mutation is explicitly authorized).
