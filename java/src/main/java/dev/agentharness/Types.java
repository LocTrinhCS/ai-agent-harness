package dev.agentharness;

import java.util.List;
import java.util.Map;

/** Core immutable value types shared across the Java agent harness. */
public final class Types {
    private Types() {}

    public record ToolDefinition(String name, String description) {}

    public record ToolCall(String name, Map<String, Object> arguments) {}

    public record ToolResult(String name, String content, boolean isError) {}

    public record Skill(
            String name,
            String description,
            List<String> triggers,
            String body,
            String sourcePath) {}

    public record GuardrailVerdict(boolean allowed, String rule, String reason) {
        public static GuardrailVerdict ok(String rule) {
            return new GuardrailVerdict(true, rule, "");
        }

        public static GuardrailVerdict block(String rule, String reason) {
            return new GuardrailVerdict(false, rule, reason);
        }
    }

    public record HookEvent(String name, Map<String, Object> payload) {}

    public record ModelReply(String text, List<ToolCall> toolCalls) {
        public static ModelReply textOnly(String text) {
            return new ModelReply(text, List.of());
        }
    }

    public record AgentRequest(String prompt, Map<String, Object> metadata) {
        public static AgentRequest of(String prompt) {
            return new AgentRequest(prompt, Map.of());
        }
    }

    public record AgentResponse(
            String output,
            boolean blocked,
            String blockedRule,
            String blockedReason,
            List<String> matchedSkills,
            List<ToolResult> toolResults,
            List<String> events) {}
}
