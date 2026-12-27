package harness

import "fmt"

// Plugin bundles MCP tools, skills, guardrails, and hooks into one reusable module.
type Plugin interface {
	Name() string
	Register(h *AgentHarness)
}

// AuditPlugin logs lifecycle events and registers a built-in `ping` MCP tool.
type AuditPlugin struct {
	AuditLog []HookEvent
}

// NewAuditPlugin creates a new AuditPlugin instance.
func NewAuditPlugin() *AuditPlugin {
	return &AuditPlugin{}
}

// Name returns the plugin identifier.
func (p *AuditPlugin) Name() string {
	return "audit-plugin"
}

// Register wires the `ping` tool and lifecycle event listeners onto the harness.
func (p *AuditPlugin) Register(h *AgentHarness) {
	h.MCP.Register("ping", "Health-check tool returning pong with optional message", func(args map[string]any) (string, error) {
		msg, ok := args["msg"].(string)
		if !ok || msg == "" {
			msg = "ok"
		}
		return fmt.Sprintf("pong: %s", msg), nil
	})
	for _, eventName := range []string{"before_run", "before_tool", "after_tool", "after_run", "on_guardrail_block"} {
		h.Hooks.On(eventName, func(e HookEvent) {
			p.AuditLog = append(p.AuditLog, e)
		})
	}
}
