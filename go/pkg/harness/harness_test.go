package harness_test

import (
	"path/filepath"
	"slices"
	"testing"

	"github.com/LocTrinhCS/ai-agent-harness/go/pkg/harness"
)

type forcedToolModel struct {
	toolName   string
	outputText string
}

func (m forcedToolModel) Generate(prompt string, skills []harness.Skill, tools []harness.ToolDefinition, toolResults []harness.ToolResult) harness.ModelReply {
	if len(toolResults) == 0 {
		return harness.ModelReply{
			ToolCalls: []harness.ToolCall{{Name: m.toolName, Arguments: map[string]any{}}},
		}
	}
	return harness.ModelReply{Text: m.outputText}
}

func TestMcpJsonRpcListAndCall(t *testing.T) {
	mcp := harness.NewMcpRegistry()
	mcp.Register("echo", "Echoes text", func(args map[string]any) (string, error) {
		val, _ := args["text"].(string)
		return "echo:" + val, nil
	})

	listResp := mcp.HandleRPC(harness.RPCRequest{JSONRPC: "2.0", ID: 1, Method: "tools/list"})
	tools, ok := listResp.Result["tools"].([]harness.ToolDefinition)
	if !ok || len(tools) != 1 || tools[0].Name != "echo" {
		t.Fatalf("unexpected tools/list result: %#v", listResp)
	}

	callResp := mcp.HandleRPC(harness.RPCRequest{
		JSONRPC: "2.0",
		ID:      2,
		Method:  "tools/call",
		Params:  map[string]any{"name": "echo", "arguments": map[string]any{"text": "hi"}},
	})
	if callResp.Result["content"] != "echo:hi" || callResp.Result["is_error"] != false {
		t.Fatalf("unexpected tools/call result: %#v", callResp)
	}
}

func TestEndToEndSkillsMcpPluginAndHooks(t *testing.T) {
	audit := harness.NewAuditPlugin()
	h := harness.New(nil).
		Use(audit).
		AddInputGuardrail(harness.MaxLengthGuardrail{MaxChars: 200}).
		AddInputGuardrail(harness.NewSecretLeakGuardrail()).
		AddToolGuardrail(harness.NewToolAllowlistGuardrail("ping")).
		AddOutputGuardrail(harness.NewSecretLeakGuardrail())

	skillsDir := filepath.Join("..", "..", "..", "examples", "skills")
	loaded, err := h.Skills.LoadDirectory(skillsDir)
	if err != nil {
		t.Fatalf("failed to load skills from %s: %v", skillsDir, err)
	}
	if len(loaded) < 2 {
		t.Fatalf("expected at least 2 skills, got %d", len(loaded))
	}

	resp := h.Run(harness.AgentRequest{Prompt: "Please review my SQL query and ping the server"})
	if resp.Blocked {
		t.Fatalf("expected safe prompt to succeed, got blocked: %s", resp.Output)
	}
	if !slices.Contains(resp.MatchedSkills, "code-review") || !slices.Contains(resp.MatchedSkills, "sql-safety") {
		t.Fatalf("expected both code-review and sql-safety skills, got %v", resp.MatchedSkills)
	}
	if len(resp.ToolResults) != 1 || resp.ToolResults[0].Name != "ping" {
		t.Fatalf("expected 1 ping tool result, got %#v", resp.ToolResults)
	}
	if len(audit.AuditLog) != 4 {
		t.Fatalf("expected 4 audit events, got %d", len(audit.AuditLog))
	}
}

func TestGuardrailsBlockInputToolAndOutput(t *testing.T) {
	h1 := harness.New(nil).AddInputGuardrail(harness.NewSecretLeakGuardrail())
	r1 := h1.Run(harness.AgentRequest{Prompt: "my key is sk-secretvalue12345678"})
	if !r1.Blocked || r1.BlockedRule != "secret_leak" {
		t.Fatalf("expected input secret_leak block, got %#v", r1)
	}

	h2 := harness.New(forcedToolModel{toolName: "rm_rf", outputText: "ok"}).
		AddToolGuardrail(harness.NewToolAllowlistGuardrail("ping"))
	r2 := h2.Run(harness.AgentRequest{Prompt: "cleanup"})
	if !r2.Blocked || r2.BlockedRule != "tool_allowlist" {
		t.Fatalf("expected tool_allowlist block, got %#v", r2)
	}

	h3 := harness.New(forcedToolModel{toolName: "ping", outputText: "leaked ghp_1234567890abcdef"}).
		Use(harness.NewAuditPlugin()).
		AddOutputGuardrail(harness.NewSecretLeakGuardrail())
	r3 := h3.Run(harness.AgentRequest{Prompt: "ping"})
	if !r3.Blocked || r3.BlockedRule != "secret_leak" {
		t.Fatalf("expected output secret_leak block, got %#v", r3)
	}
}
