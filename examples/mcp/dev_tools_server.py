#!/usr/bin/env python3
"""Minimal zero-dependency JSON-RPC 2.0 MCP stdio server for software-engineering tools.

Implements:
- initialize
- tools/list
- tools/call (git_status, git_diff_summary, search_code, read_snippet, list_todos)

All file operations are sandboxed to `--root` to prevent path traversal.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "out", "target", "build", "dist"}
TEXT_SUFFIXES = {
    ".py", ".go", ".java", ".md", ".yaml", ".yml", ".json", ".toml", ".xml", ".txt", ".sh", ""
}
TODO_RE = re.compile(r"\b(TODO|FIXME|HACK)\b")


class DevToolsMcpServer:
    """Read-only software-engineering MCP tool server rooted at a workspace directory."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def tool_definitions(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "git_status",
                "description": "Return short git status (branch and modified/untracked files).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "git_diff_summary",
                "description": "Return git diff --stat summary for unstaged or staged changes.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"staged": {"type": "boolean", "default": False}},
                },
            },
            {
                "name": "search_code",
                "description": "Search workspace source files for a case-insensitive substring or regex.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "max_results": {"type": "integer", "default": 20},
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "read_snippet",
                "description": "Read a bounded line range from a file inside the workspace root.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "start_line": {"type": "integer", "default": 1},
                        "end_line": {"type": "integer", "default": 40},
                    },
                    "required": ["path"],
                },
            },
            {
                "name": "list_todos",
                "description": "Scan workspace files for TODO, FIXME, and HACK markers.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"max_results": {"type": "integer", "default": 20}},
                },
            },
        ]

    def _resolve_safe_path(self, rel_path: str) -> Path:
        candidate = (self.root / rel_path).resolve()
        if not candidate.is_relative_to(self.root):
            raise ValueError(f"Path escapes workspace root: {rel_path}")
        if not candidate.is_file():
            raise FileNotFoundError(f"File not found: {rel_path}")
        return candidate

    def _iter_source_files(self):
        for path in sorted(self.root.rglob("*")):
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if path.is_file() and (path.suffix.lower() in TEXT_SUFFIXES or path.name == "Makefile"):
                yield path

    def _run_git(self, *git_args: str) -> str:
        proc = subprocess.run(
            ["git", *git_args],
            cwd=str(self.root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or f"git exited with code {proc.returncode}")
        return proc.stdout.strip() or "(clean)"

    def call_tool(self, name: str, arguments: dict[str, Any]) -> tuple[str, bool]:
        try:
            if name == "git_status":
                return self._run_git("status", "--short", "--branch"), False

            if name == "git_diff_summary":
                staged = bool(arguments.get("staged", False))
                args = ("diff", "--cached", "--stat") if staged else ("diff", "--stat")
                return self._run_git(*args), False

            if name == "search_code":
                query = str(arguments.get("query", "")).strip()
                if not query:
                    return "Argument 'query' is required.", True
                max_results = max(1, min(int(arguments.get("max_results", 20)), 100))
                pattern = re.compile(query, re.IGNORECASE)
                hits: list[str] = []
                for file_path in self._iter_source_files():
                    try:
                        text = file_path.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
                    rel = file_path.relative_to(self.root)
                    for idx, line in enumerate(text.splitlines(), start=1):
                        if pattern.search(line):
                            hits.append(f"{rel}:{idx}: {line.strip()[:120]}")
                            if len(hits) >= max_results:
                                return "\n".join(hits), False
                return "\n".join(hits) if hits else "(no matches)", False

            if name == "read_snippet":
                rel_path = str(arguments.get("path", "")).strip()
                if not rel_path:
                    return "Argument 'path' is required.", True
                target = self._resolve_safe_path(rel_path)
                start = max(1, int(arguments.get("start_line", 1)))
                end = max(start, min(int(arguments.get("end_line", start + 39)), start + 199))
                lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
                selected = [
                    f"{ln}: {lines[ln - 1]}"
                    for ln in range(start, min(end, len(lines)) + 1)
                ]
                return "\n".join(selected) if selected else "(empty range)", False

            if name == "list_todos":
                max_results = max(1, min(int(arguments.get("max_results", 20)), 100))
                hits = []
                for file_path in self._iter_source_files():
                    if file_path.name == "dev_tools_server.py":
                        continue
                    try:
                        text = file_path.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
                    rel = file_path.relative_to(self.root)
                    for idx, line in enumerate(text.splitlines(), start=1):
                        if TODO_RE.search(line):
                            hits.append(f"{rel}:{idx}: {line.strip()[:120]}")
                            if len(hits) >= max_results:
                                return "\n".join(hits), False
                return "\n".join(hits) if hits else "(no TODO/FIXME/HACK markers found)", False

            return f"Unknown MCP tool: {name}", True
        except Exception as exc:
            return f"Tool error: {exc}", True

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        method = str(req.get("method", ""))
        req_id = req.get("id")
        # JSON-RPC notifications omit `id` and expect no reply.
        if req_id is None and method.startswith("notifications/"):
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "dev-tools-mcp", "version": "0.1.0"},
                },
            }

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": self.tool_definitions()},
            }

        if method == "tools/call":
            params = req.get("params") or {}
            name = str(params.get("name", ""))
            arguments = params.get("arguments") or {}
            content, is_error = self.call_tool(name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": content}],
                    "isError": is_error,
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Software-engineering JSON-RPC 2.0 MCP stdio server.")
    parser.add_argument("--root", type=Path, default=Path("."), help="Workspace root directory")
    args = parser.parse_args()

    server = DevToolsMcpServer(args.root)
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
        else:
            resp = server.handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
