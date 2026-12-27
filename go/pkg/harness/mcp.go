package harness

import (
	"fmt"
	"sort"
)

// ToolHandler executes an MCP tool with string-keyed arguments.
type ToolHandler func(args map[string]any) (string, error)

// RPCRequest is a minimal JSON-RPC 2.0 MCP request envelope.
type RPCRequest struct {
	JSONRPC string         `json:"jsonrpc"`
	ID      int            `json:"id"`
	Method  string         `json:"method"`
	Params  map[string]any `json:"params,omitempty"`
}

// RPCError represents a JSON-RPC 2.0 error object.
type RPCError struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
}

// RPCResponse is a minimal JSON-RPC 2.0 MCP response envelope.
type RPCResponse struct {
	JSONRPC string         `json:"jsonrpc"`
	ID      int            `json:"id"`
	Result  map[string]any `json:"result,omitempty"`
	Error   *RPCError      `json:"error,omitempty"`
}

// McpRegistry is an in-memory MCP tool bridge supporting tools/list and tools/call.
type McpRegistry struct {
	definitions map[string]ToolDefinition
	handlers    map[string]ToolHandler
}

// NewMcpRegistry creates an empty MCP tool registry.
func NewMcpRegistry() *McpRegistry {
	return &McpRegistry{
		definitions: make(map[string]ToolDefinition),
		handlers:    make(map[string]ToolHandler),
	}
}

// Register adds or replaces an MCP tool handler.
func (r *McpRegistry) Register(name, description string, handler ToolHandler) {
	r.definitions[name] = ToolDefinition{Name: name, Description: description}
	r.handlers[name] = handler
}

// ListTools returns all registered tools sorted by name.
func (r *McpRegistry) ListTools() []ToolDefinition {
	names := make([]string, 0, len(r.definitions))
	for name := range r.definitions {
		names = append(names, name)
	}
	sort.Strings(names)
	out := make([]ToolDefinition, 0, len(names))
	for _, name := range names {
		out = append(out, r.definitions[name])
	}
	return out
}

// CallTool invokes a named tool directly.
func (r *McpRegistry) CallTool(name string, args map[string]any) ToolResult {
	handler, ok := r.handlers[name]
	if !ok {
		return ToolResult{
			Name:    name,
			Content: fmt.Sprintf("Unknown MCP tool: %s", name),
			IsError: true,
		}
	}
	if args == nil {
		args = map[string]any{}
	}
	out, err := handler(args)
	if err != nil {
		return ToolResult{
			Name:    name,
			Content: fmt.Sprintf("Tool error: %v", err),
			IsError: true,
		}
	}
	return ToolResult{Name: name, Content: out, IsError: false}
}

// HandleRPC processes a JSON-RPC 2.0 request for tools/list or tools/call.
func (r *McpRegistry) HandleRPC(req RPCRequest) RPCResponse {
	switch req.Method {
	case "tools/list":
		return RPCResponse{
			JSONRPC: "2.0",
			ID:      req.ID,
			Result:  map[string]any{"tools": r.ListTools()},
		}
	case "tools/call":
		toolName, _ := req.Params["name"].(string)
		args, _ := req.Params["arguments"].(map[string]any)
		res := r.CallTool(toolName, args)
		return RPCResponse{
			JSONRPC: "2.0",
			ID:      req.ID,
			Result: map[string]any{
				"content":  res.Content,
				"is_error": res.IsError,
			},
		}
	default:
		return RPCResponse{
			JSONRPC: "2.0",
			ID:      req.ID,
			Error: &RPCError{
				Code:    -32601,
				Message: fmt.Sprintf("Method not found: %s", req.Method),
			},
		}
	}
}
