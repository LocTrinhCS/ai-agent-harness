"""Minimal JSON-RPC 2.0 Model Context Protocol (MCP) tool registry."""

from __future__ import annotations

from typing import Any, Callable

from .types import ToolDefinition, ToolResult

ToolHandler = Callable[[dict[str, Any]], str]


class McpRegistry:
    """In-memory MCP tool bridge supporting `tools/list` and `tools/call`."""

    def __init__(self) -> None:
        self._definitions: dict[str, ToolDefinition] = {}
        self._handlers: dict[str, ToolHandler] = {}

    def register(self, name: str, description: str, handler: ToolHandler) -> None:
        self._definitions[name] = ToolDefinition(name=name, description=description)
        self._handlers[name] = handler

    def list_tools(self) -> list[ToolDefinition]:
        return [self._definitions[k] for k in sorted(self._definitions)]

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> ToolResult:
        if name not in self._handlers:
            return ToolResult(name=name, content=f"Unknown MCP tool: {name}", is_error=True)
        try:
            output = self._handlers[name](arguments or {})
            return ToolResult(name=name, content=str(output), is_error=False)
        except Exception as exc:
            return ToolResult(name=name, content=f"Tool error: {exc}", is_error=True)

    def handle_rpc(self, request: dict[str, Any]) -> dict[str, Any]:
        """Handle a JSON-RPC 2.0 MCP envelope (`tools/list` or `tools/call`)."""
        req_id = request.get("id", 1)
        method = request.get("method", "")
        params = request.get("params") or {}

        if method == "tools/list":
            tools = [{"name": t.name, "description": t.description} for t in self.list_tools()]
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            args = params.get("arguments") or {}
            res = self.call_tool(tool_name, args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": res.content, "is_error": res.is_error},
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
