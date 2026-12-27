package dev.agentharness;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Core AgentHarness orchestrating MCP, Skills, Guardrails, Hooks, and Plugins. */
public class AgentHarness {
    private final ModelProvider model;
    private final McpRegistry mcp = new McpRegistry();
    private final SkillLoader skills = new SkillLoader();
    private final HookBus hooks = new HookBus();
    private final List<Guardrail.TextGuardrail> inputGuardrails = new ArrayList<>();
    private final List<Guardrail.ToolGuardrail> toolGuardrails = new ArrayList<>();
    private final List<Guardrail.TextGuardrail> outputGuardrails = new ArrayList<>();
    private final List<String> plugins = new ArrayList<>();

    public AgentHarness() {
        this(ModelProvider.echoDemo());
    }

    public AgentHarness(ModelProvider model) {
        this.model = model != null ? model : ModelProvider.echoDemo();
    }

    public McpRegistry mcp() {
        return mcp;
    }

    public SkillLoader skills() {
        return skills;
    }

    public HookBus hooks() {
        return hooks;
    }

    public List<String> plugins() {
        return List.copyOf(plugins);
    }

    public AgentHarness use(Plugin plugin) {
        plugin.register(this);
        plugins.add(plugin.name());
        return this;
    }

    public AgentHarness addInputGuardrail(Guardrail.TextGuardrail guardrail) {
        inputGuardrails.add(guardrail);
        return this;
    }

    public AgentHarness addToolGuardrail(Guardrail.ToolGuardrail guardrail) {
        toolGuardrails.add(guardrail);
        return this;
    }

    public AgentHarness addOutputGuardrail(Guardrail.TextGuardrail guardrail) {
        outputGuardrails.add(guardrail);
        return this;
    }

    public Types.AgentResponse run(String prompt) {
        return run(Types.AgentRequest.of(prompt));
    }

    @SuppressWarnings("unchecked")
    public Types.AgentResponse run(Types.AgentRequest req) {
        List<String> events = new ArrayList<>();
        hooks.emit("before_run", Map.of("prompt", req.prompt()));
        events.add("before_run");

        // 1. Input guardrails
        for (Guardrail.TextGuardrail g : inputGuardrails) {
            Types.GuardrailVerdict v = g.check(req.prompt());
            if (!v.allowed()) {
                hooks.emit(
                        "on_guardrail_block",
                        Map.of("stage", "input", "rule", v.rule(), "reason", v.reason()));
                events.add("on_guardrail_block");
                return new Types.AgentResponse(
                        "Blocked by input guardrail (" + v.rule() + "): " + v.reason(),
                        true,
                        v.rule(),
                        v.reason(),
                        List.of(),
                        List.of(),
                        List.copyOf(events));
            }
        }

        // 2. Match SKILL.md skills & list MCP tools
        List<Types.Skill> matched = skills.match(req.prompt());
        List<String> matchedNames = matched.stream().map(Types.Skill::name).toList();
        List<Types.ToolDefinition> tools = mcp.listTools();

        // 3. Model generation + optional MCP tool call round
        List<Types.ToolResult> toolResults = new ArrayList<>();
        Types.ModelReply reply = model.generate(req.prompt(), matched, tools, toolResults);

        if (!reply.toolCalls().isEmpty()) {
            for (Types.ToolCall call : reply.toolCalls()) {
                for (Guardrail.ToolGuardrail tg : toolGuardrails) {
                    Types.GuardrailVerdict v = tg.checkTool(call);
                    if (!v.allowed()) {
                        hooks.emit(
                                "on_guardrail_block",
                                Map.of("stage", "tool", "rule", v.rule(), "reason", v.reason()));
                        events.add("on_guardrail_block");
                        return new Types.AgentResponse(
                                "Blocked by tool guardrail (" + v.rule() + "): " + v.reason(),
                                true,
                                v.rule(),
                                v.reason(),
                                matchedNames,
                                List.of(),
                                List.copyOf(events));
                    }
                }

                hooks.emit("before_tool", Map.of("tool", call.name(), "arguments", call.arguments()));
                events.add("before_tool");

                Map<String, Object> rpcResp =
                        mcp.handleRpc(
                                Map.of(
                                        "jsonrpc", "2.0",
                                        "id", 1,
                                        "method", "tools/call",
                                        "params",
                                                Map.of(
                                                        "name", call.name(),
                                                        "arguments", call.arguments())));
                Map<String, Object> resPayload =
                        (Map<String, Object>) rpcResp.getOrDefault("result", Map.of());
                Types.ToolResult tr =
                        new Types.ToolResult(
                                call.name(),
                                String.valueOf(resPayload.getOrDefault("content", "")),
                                Boolean.TRUE.equals(resPayload.get("is_error")));
                toolResults.add(tr);

                hooks.emit("after_tool", Map.of("tool", call.name(), "is_error", tr.isError()));
                events.add("after_tool");
            }
            reply = model.generate(req.prompt(), matched, tools, toolResults);
        }

        // 4. Output guardrails
        for (Guardrail.TextGuardrail g : outputGuardrails) {
            Types.GuardrailVerdict v = g.check(reply.text());
            if (!v.allowed()) {
                hooks.emit(
                        "on_guardrail_block",
                        Map.of("stage", "output", "rule", v.rule(), "reason", v.reason()));
                events.add("on_guardrail_block");
                return new Types.AgentResponse(
                        "Blocked by output guardrail (" + v.rule() + "): " + v.reason(),
                        true,
                        v.rule(),
                        v.reason(),
                        matchedNames,
                        List.copyOf(toolResults),
                        List.copyOf(events));
            }
        }

        hooks.emit("after_run", Map.of("output_length", reply.text().length()));
        events.add("after_run");

        return new Types.AgentResponse(
                reply.text(),
                false,
                "",
                "",
                matchedNames,
                List.copyOf(toolResults),
                List.copyOf(events));
    }
}
