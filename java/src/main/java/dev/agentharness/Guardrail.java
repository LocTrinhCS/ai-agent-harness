package dev.agentharness;

import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

/** Composable input, tool, and output guardrails. */
public final class Guardrail {
    private Guardrail() {}

    @FunctionalInterface
    public interface TextGuardrail {
        Types.GuardrailVerdict check(String text);
    }

    @FunctionalInterface
    public interface ToolGuardrail {
        Types.GuardrailVerdict checkTool(Types.ToolCall call);
    }

    public static TextGuardrail maxLength(int maxChars) {
        return text -> {
            if (text.length() > maxChars) {
                return Types.GuardrailVerdict.block(
                        "max_length",
                        "Length " + text.length() + " exceeds limit of " + maxChars + " characters.");
            }
            return Types.GuardrailVerdict.ok("max_length");
        };
    }

    public static TextGuardrail secretLeak() {
        List<Pattern> patterns =
                List.of(
                        Pattern.compile("sk-[A-Za-z0-9]{12,}"),
                        Pattern.compile("ghp_[A-Za-z0-9]{12,}"),
                        Pattern.compile("AKIA[0-9A-Z]{16}"),
                        Pattern.compile("BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"));
        return text -> {
            for (Pattern p : patterns) {
                if (p.matcher(text).find()) {
                    return Types.GuardrailVerdict.block(
                            "secret_leak", "Potential secret or credential detected.");
                }
            }
            return Types.GuardrailVerdict.ok("secret_leak");
        };
    }

    public static ToolGuardrail toolAllowlist(String... allowedTools) {
        Set<String> allowed = Set.of(allowedTools);
        return call -> {
            if (!allowed.contains(call.name())) {
                return Types.GuardrailVerdict.block(
                        "tool_allowlist", "Tool '" + call.name() + "' is not in the allowlist.");
            }
            return Types.GuardrailVerdict.ok("tool_allowlist");
        };
    }
}
