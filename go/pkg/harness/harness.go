package harness

import (
	"fmt"
	"strings"
)

// ModelProvider generates text replies or MCP tool calls.
type ModelProvider interface {
	Generate(prompt string, skills []Skill, tools []ToolDefinition, toolResults []ToolResult) ModelReply
}

// EchoDemoModel is a zero-dependency model provider for local demos and tests.
type EchoDemoModel struct{}

// Generate returns a tool call if prompt mentions ping/repo, otherwise a summary reply.
func (EchoDemoModel) Generate(prompt string, skills []Skill, tools []ToolDefinition, toolResults []ToolResult) ModelReply {
	lowered := strings.ToLower(prompt)
	if len(toolResults) == 0 {
		available := make(map[string]bool, len(tools))
		for _, t := range tools {
			available[t.Name] = true
		}
		if strings.Contains(lowered, "ping") && available["ping"] {
			return ModelReply{
				ToolCalls: []ToolCall{{Name: "ping", Arguments: map[string]any{"msg": "hello from go"}}},
			}
		}
		if strings.Contains(lowered, "repo") && available["repo_info"] {
			return ModelReply{
				ToolCalls: []ToolCall{{Name: "repo_info", Arguments: map[string]any{"name": "agent-harness"}}},
			}
		}
	}

	skillNames := make([]string, 0, len(skills))
	for _, s := range skills {
		skillNames = append(skillNames, s.Name)
	}
	skillStr := "none"
	if len(skillNames) > 0 {
		skillStr = strings.Join(skillNames, ", ")
	}

	toolParts := make([]string, 0, len(toolResults))
	for _, r := range toolResults {
		toolParts = append(toolParts, fmt.Sprintf("%s=%s", r.Name, r.Content))
	}
	toolStr := "none"
	if len(toolParts) > 0 {
		toolStr = strings.Join(toolParts, "; ")
	}

	return ModelReply{
		Text: fmt.Sprintf("[DemoModel] prompt='%s' | skills=[%s] | tools=[%s]", prompt, skillStr, toolStr),
	}
}

// AgentHarness orchestrates MCP, Skills, Guardrails, Hooks, and Plugins.
type AgentHarness struct {
	Model            ModelProvider
	MCP              *McpRegistry
	Skills           *SkillLoader
	Hooks            *HookBus
	InputGuardrails  []TextGuardrail
	ToolGuardrails   []ToolGuardrail
	OutputGuardrails []TextGuardrail
	Plugins          []string
}

// New creates an AgentHarness with the given model (defaults to EchoDemoModel when nil).
func New(model ModelProvider) *AgentHarness {
	if model == nil {
		model = EchoDemoModel{}
	}
	return &AgentHarness{
		Model:  model,
		MCP:    NewMcpRegistry(),
		Skills: NewSkillLoader(),
		Hooks:  NewHookBus(),
	}
}

// Use registers a Plugin on the harness.
func (h *AgentHarness) Use(plugin Plugin) *AgentHarness {
	plugin.Register(h)
	h.Plugins = append(h.Plugins, plugin.Name())
	return h
}

// AddInputGuardrail appends an input guardrail.
func (h *AgentHarness) AddInputGuardrail(g TextGuardrail) *AgentHarness {
	h.InputGuardrails = append(h.InputGuardrails, g)
	return h
}

// AddToolGuardrail appends a tool guardrail.
func (h *AgentHarness) AddToolGuardrail(g ToolGuardrail) *AgentHarness {
	h.ToolGuardrails = append(h.ToolGuardrails, g)
	return h
}

// AddOutputGuardrail appends an output guardrail.
func (h *AgentHarness) AddOutputGuardrail(g TextGuardrail) *AgentHarness {
	h.OutputGuardrails = append(h.OutputGuardrails, g)
	return h
}

// Run executes the full harness lifecycle for an AgentRequest.
func (h *AgentHarness) Run(req AgentRequest) AgentResponse {
	events := []string{"before_run"}
	h.Hooks.Emit("before_run", map[string]any{"prompt": req.Prompt})

	// 1. Input guardrails
	for _, g := range h.InputGuardrails {
		v := g.Check(req.Prompt)
		if !v.Allowed {
			h.Hooks.Emit("on_guardrail_block", map[string]any{"stage": "input", "rule": v.Rule, "reason": v.Reason})
			events = append(events, "on_guardrail_block")
			return AgentResponse{
				Output:        fmt.Sprintf("Blocked by input guardrail (%s): %s", v.Rule, v.Reason),
				Blocked:       true,
				BlockedRule:   v.Rule,
				BlockedReason: v.Reason,
				Events:        events,
			}
		}
	}

	// 2. Skill matching & tool discovery
	matched := h.Skills.Match(req.Prompt)
	matchedNames := make([]string, 0, len(matched))
	for _, s := range matched {
		matchedNames = append(matchedNames, s.Name)
	}
	tools := h.MCP.ListTools()

	// 3. Model generation + optional MCP tool call round
	var toolResults []ToolResult
	reply := h.Model.Generate(req.Prompt, matched, tools, toolResults)

	if len(reply.ToolCalls) > 0 {
		for _, call := range reply.ToolCalls {
			for _, tg := range h.ToolGuardrails {
				v := tg.CheckTool(call)
				if !v.Allowed {
					h.Hooks.Emit("on_guardrail_block", map[string]any{"stage": "tool", "rule": v.Rule, "reason": v.Reason})
					events = append(events, "on_guardrail_block")
					return AgentResponse{
						Output:        fmt.Sprintf("Blocked by tool guardrail (%s): %s", v.Rule, v.Reason),
						Blocked:       true,
						BlockedRule:   v.Rule,
						BlockedReason: v.Reason,
						MatchedSkills: matchedNames,
						Events:        events,
					}
				}
			}

			h.Hooks.Emit("before_tool", map[string]any{"tool": call.Name, "arguments": call.Arguments})
			events = append(events, "before_tool")

			rpcResp := h.MCP.HandleRPC(RPCRequest{
				JSONRPC: "2.0",
				ID:      1,
				Method:  "tools/call",
				Params:  map[string]any{"name": call.Name, "arguments": call.Arguments},
			})
			content, _ := rpcResp.Result["content"].(string)
			isErr, _ := rpcResp.Result["is_error"].(bool)
			tr := ToolResult{Name: call.Name, Content: content, IsError: isErr}
			toolResults = append(toolResults, tr)

			h.Hooks.Emit("after_tool", map[string]any{"tool": call.Name, "is_error": tr.IsError})
			events = append(events, "after_tool")
		}
		reply = h.Model.Generate(req.Prompt, matched, tools, toolResults)
	}

	// 4. Output guardrails
	for _, g := range h.OutputGuardrails {
		v := g.Check(reply.Text)
		if !v.Allowed {
			h.Hooks.Emit("on_guardrail_block", map[string]any{"stage": "output", "rule": v.Rule, "reason": v.Reason})
			events = append(events, "on_guardrail_block")
			return AgentResponse{
				Output:        fmt.Sprintf("Blocked by output guardrail (%s): %s", v.Rule, v.Reason),
				Blocked:       true,
				BlockedRule:   v.Rule,
				BlockedReason: v.Reason,
				MatchedSkills: matchedNames,
				ToolResults:   toolResults,
				Events:        events,
			}
		}
	}

	h.Hooks.Emit("after_run", map[string]any{"output_length": len(reply.Text)})
	events = append(events, "after_run")

	return AgentResponse{
		Output:        reply.Text,
		Blocked:       false,
		MatchedSkills: matchedNames,
		ToolResults:   toolResults,
		Events:        events,
	}
}
