# Software-Engineering MCP Server Example

This directory provides a runnable, zero-dependency **Model Context Protocol (MCP)** server (`dev_tools_server.py`) speaking **JSON-RPC 2.0 over stdio**, exposing read-only software-engineering tools bounded to a workspace root.

## Exposed Tools

| Tool | Purpose | Arguments |
|---|---|---|
| `git_status` | Short git status (`branch` + modified/untracked files) | *(none)* |
| `git_diff_summary` | Diff stat summary (`git diff --stat`) | `staged` (bool, optional) |
| `search_code` | Case-insensitive text/regex search across source files | `query` (required), `max_results` (int, default `20`) |
| `read_snippet` | Read a bounded line range from a workspace file | `path` (required), `start_line` (int, default `1`), `end_line` (int, default `40`) |
| `list_todos` | Scan repository files for `TODO`, `FIXME`, or `HACK` notes | `max_results` (int, default `20`) |

All file operations enforce **workspace-root containment** (any path traversal outside `--root` returns an error).

## Quick Test via Stdio

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_code","arguments":{"query":"GuardrailVerdict","max_results":5}}}' \
  | python3 examples/mcp/dev_tools_server.py --root .
```

## Client Configuration (`mcp.json`)

See [`mcp.json`](mcp.json) for a drop-in MCP client config compatible with Claude Desktop, Cursor, Antigravity, or custom harnesses.
