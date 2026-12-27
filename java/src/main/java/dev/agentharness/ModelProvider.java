package dev.agentharness;

import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/** Pluggable LLM provider contract + zero-dependency demo provider. */
@FunctionalInterface
public interface ModelProvider {
    Types.ModelReply generate(
            String prompt,
            List<Types.Skill> skills,
            List<Types.ToolDefinition> tools,
            List<Types.ToolResult> toolResults);

    static ModelProvider echoDemo() {
        return (prompt, skills, tools, toolResults) -> {
            String lowered = prompt.toLowerCase(Locale.ROOT);
            if (toolResults.isEmpty()) {
                Set<String> available =
                        tools.stream().map(Types.ToolDefinition::name).collect(Collectors.toSet());
                if (lowered.contains("ping") && available.contains("ping")) {
                    return new Types.ModelReply(
                            "", List.of(new Types.ToolCall("ping", Map.of("msg", "hello from java"))));
                }
                if (lowered.contains("repo") && available.contains("repo_info")) {
                    return new Types.ModelReply(
                            "", List.of(new Types.ToolCall("repo_info", Map.of("name", "agent-harness"))));
                }
            }

            String skillStr =
                    skills.isEmpty()
                            ? "none"
                            : skills.stream().map(Types.Skill::name).collect(Collectors.joining(", "));
            String toolStr =
                    toolResults.isEmpty()
                            ? "none"
                            : toolResults.stream()
                                    .map(r -> r.name() + "=" + r.content())
                                    .collect(Collectors.joining("; "));
            return Types.ModelReply.textOnly(
                    "[DemoModel] prompt='"
                            + prompt
                            + "' | skills=["
                            + skillStr
                            + "] | tools=["
                            + toolStr
                            + "]");
        };
    }
}
