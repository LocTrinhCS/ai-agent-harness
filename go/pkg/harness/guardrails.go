package harness

import (
	"fmt"
	"regexp"
)

// TextGuardrail validates prompts or model outputs.
type TextGuardrail interface {
	Check(text string) GuardrailVerdict
}

// ToolGuardrail validates tool calls prior to MCP execution.
type ToolGuardrail interface {
	CheckTool(call ToolCall) GuardrailVerdict
}

// MaxLengthGuardrail rejects text longer than MaxChars.
type MaxLengthGuardrail struct {
	MaxChars int
}

// Check validates text length.
func (g MaxLengthGuardrail) Check(text string) GuardrailVerdict {
	if len(text) > g.MaxChars {
		return GuardrailVerdict{
			Allowed: false,
			Rule:    "max_length",
			Reason:  fmt.Sprintf("Length %d exceeds limit of %d characters.", len(text), g.MaxChars),
		}
	}
	return GuardrailVerdict{Allowed: true, Rule: "max_length"}
}

// SecretLeakGuardrail blocks common API key and private key patterns.
type SecretLeakGuardrail struct {
	patterns []*regexp.Regexp
}

// NewSecretLeakGuardrail returns a SecretLeakGuardrail with default patterns.
func NewSecretLeakGuardrail() SecretLeakGuardrail {
	return SecretLeakGuardrail{
		patterns: []*regexp.Regexp{
			regexp.MustCompile(`sk-[A-Za-z0-9]{12,}`),
			regexp.MustCompile(`ghp_[A-Za-z0-9]{12,}`),
			regexp.MustCompile(`AKIA[0-9A-Z]{16}`),
			regexp.MustCompile(`BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY`),
		},
	}
}

// Check inspects text for secret markers.
func (g SecretLeakGuardrail) Check(text string) GuardrailVerdict {
	for _, re := range g.patterns {
		if re.MatchString(text) {
			return GuardrailVerdict{
				Allowed: false,
				Rule:    "secret_leak",
				Reason:  "Potential secret or credential detected.",
			}
		}
	}
	return GuardrailVerdict{Allowed: true, Rule: "secret_leak"}
}

// ToolAllowlistGuardrail restricts MCP calls to an explicit allowlist.
type ToolAllowlistGuardrail struct {
	allowed map[string]bool
}

// NewToolAllowlistGuardrail constructs a ToolAllowlistGuardrail for the given tool names.
func NewToolAllowlistGuardrail(names ...string) ToolAllowlistGuardrail {
	m := make(map[string]bool, len(names))
	for _, name := range names {
		m[name] = true
	}
	return ToolAllowlistGuardrail{allowed: m}
}

// CheckTool verifies that call.Name is allowlisted.
func (g ToolAllowlistGuardrail) CheckTool(call ToolCall) GuardrailVerdict {
	if !g.allowed[call.Name] {
		return GuardrailVerdict{
			Allowed: false,
			Rule:    "tool_allowlist",
			Reason:  fmt.Sprintf("Tool '%s' is not in the allowlist.", call.Name),
		}
	}
	return GuardrailVerdict{Allowed: true, Rule: "tool_allowlist"}
}
