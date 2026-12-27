package main

import (
	"fmt"
	"os"
	"path/filepath"

	"github.com/LocTrinhCS/ai-agent-harness/go/pkg/harness"
)

func resolveSkillsDir() string {
	candidates := []string{
		filepath.Join("..", "examples", "skills"),
		filepath.Join("examples", "skills"),
	}
	for _, p := range candidates {
		if info, err := os.Stat(p); err == nil && info.IsDir() {
			return p
		}
	}
	return candidates[0]
}

func main() {
	audit := harness.NewAuditPlugin()
	h := harness.New(nil).
		Use(audit).
		AddInputGuardrail(harness.MaxLengthGuardrail{MaxChars: 500}).
		AddInputGuardrail(harness.NewSecretLeakGuardrail()).
		AddToolGuardrail(harness.NewToolAllowlistGuardrail("ping", "repo_info")).
		AddOutputGuardrail(harness.NewSecretLeakGuardrail())

	h.MCP.Register("repo_info", "Return basic metadata for a repository", func(args map[string]any) (string, error) {
		name, _ := args["name"].(string)
		if name == "" {
			name = "unknown"
		}
		return fmt.Sprintf("repo=%s (status=active)", name), nil
	})
	_, _ = h.Skills.LoadDirectory(resolveSkillsDir())

	fmt.Println("=== 1. Safe Developer Query (Skill + MCP Tool + Hooks) ===")
	res1 := h.Run(harness.AgentRequest{Prompt: "Please review this repo and check for bugs"})
	fmt.Printf("Output:         %s\n", res1.Output)
	fmt.Printf("Matched skills: %v\n", res1.MatchedSkills)
	fmt.Printf("Events:         %v\n", res1.Events)

	fmt.Println("\n=== 2. Secret-Leak Query (Blocked by Input Guardrail) ===")
	res2 := h.Run(harness.AgentRequest{Prompt: "Use my token ghp_1234567890abcdef to push"})
	fmt.Printf("Blocked:        %v (%s)\n", res2.Blocked, res2.BlockedRule)
	fmt.Printf("Output:         %s\n", res2.Output)
	fmt.Printf("Audit log size: %d events\n", len(audit.AuditLog))
}
