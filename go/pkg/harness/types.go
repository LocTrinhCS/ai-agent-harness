package harness

// ToolDefinition describes a registered MCP tool.
type ToolDefinition struct {
	Name        string `json:"name"`
	Description string `json:"description"`
}

// ToolCall represents a model request to invoke an MCP tool.
type ToolCall struct {
	Name      string
	Arguments map[string]any
}

// ToolResult holds the output of an MCP tool execution.
type ToolResult struct {
	Name    string `json:"name"`
	Content string `json:"content"`
	IsError bool   `json:"is_error"`
}

// Skill represents a parsed SKILL.md instruction pack.
type Skill struct {
	Name        string
	Description string
	Triggers    []string
	Body        string
	SourcePath  string
}

// GuardrailVerdict is the outcome of a safety check.
type GuardrailVerdict struct {
	Allowed bool
	Rule    string
	Reason  string
}

// HookEvent is emitted on the agent lifecycle event bus.
type HookEvent struct {
	Name    string
	Payload map[string]any
}

// ModelReply is returned by a ModelProvider.
type ModelReply struct {
	Text      string
	ToolCalls []ToolCall
}

// AgentRequest encapsulates an incoming developer prompt.
type AgentRequest struct {
	Prompt   string
	Metadata map[string]any
}

// AgentResponse captures the final output, matched skills, tools, and events.
type AgentResponse struct {
	Output        string
	Blocked       bool
	BlockedRule   string
	BlockedReason string
	MatchedSkills []string
	ToolResults   []ToolResult
	Events        []string
}
