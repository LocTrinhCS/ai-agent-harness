package dev.agentharness;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;

/** Zero-dependency test suite for the Java agent-harness (run with `java -ea`). */
public final class AgentHarnessTest {
    private static Path resolveSkillsDir() {
        Path fromRoot = Path.of("examples", "skills");
        if (Files.isDirectory(fromRoot)) {
            return fromRoot;
        }
        return Path.of("..", "examples", "skills");
    }

    private static void check(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError("Test failed: " + message);
        }
    }

    @SuppressWarnings("unchecked")
    private static void testMcpJsonRpc() {
        McpRegistry mcp = new McpRegistry();
        mcp.register("echo", "Echoes text", args -> "echo:" + args.getOrDefault("text", ""));

        Map<String, Object> listResp =
                mcp.handleRpc(Map.of("jsonrpc", "2.0", "id", 1, "method", "tools/list"));
        Map<String, Object> listResult = (Map<String, Object>) listResp.get("result");
        List<Map<String, String>> tools = (List<Map<String, String>>) listResult.get("tools");
        check(tools.size() == 1 && "echo".equals(tools.get(0).get("name")), "tools/list mismatch");

        Map<String, Object> callResp =
                mcp.handleRpc(
                        Map.of(
                                "jsonrpc", "2.0",
                                "id", 2,
                                "method", "tools/call",
                                "params", Map.of("name", "echo", "arguments", Map.of("text", "hi"))));
        Map<String, Object> callResult = (Map<String, Object>) callResp.get("result");
        check("echo:hi".equals(callResult.get("content")), "tools/call content mismatch");
        check(Boolean.FALSE.equals(callResult.get("is_error")), "tools/call unexpected error");
    }

    private static void testEndToEndFlow() throws IOException {
        Plugin.AuditPlugin audit = new Plugin.AuditPlugin();
        AgentHarness harness =
                new AgentHarness()
                        .use(audit)
                        .addInputGuardrail(Guardrail.maxLength(200))
                        .addInputGuardrail(Guardrail.secretLeak())
                        .addToolGuardrail(Guardrail.toolAllowlist("ping"))
                        .addOutputGuardrail(Guardrail.secretLeak());

        List<Types.Skill> loaded = harness.skills().loadDirectory(resolveSkillsDir());
        check(loaded.size() >= 2, "expected at least 2 SKILL.md files");

        Types.AgentResponse resp = harness.run("Please review my SQL query and ping the server");
        check(!resp.blocked(), "expected safe prompt to succeed");
        check(resp.matchedSkills().contains("code-review"), "expected code-review skill");
        check(resp.matchedSkills().contains("sql-safety"), "expected sql-safety skill");
        check(resp.toolResults().size() == 1, "expected 1 MCP tool result");
        check("ping".equals(resp.toolResults().get(0).name()), "expected ping tool call");
        check(
                resp.events().equals(List.of("before_run", "before_tool", "after_tool", "after_run")),
                "unexpected hook event sequence: " + resp.events());
        check(audit.auditLog().size() == 4, "expected 4 audit log events");
    }

    private static void testGuardrailsBlock() {
        AgentHarness h1 = new AgentHarness().addInputGuardrail(Guardrail.secretLeak());
        Types.AgentResponse r1 = h1.run("my key is sk-secretvalue12345678");
        check(r1.blocked() && "secret_leak".equals(r1.blockedRule()), "input secret_leak should block");

        ModelProvider forcedDanger =
                (prompt, skills, tools, toolResults) ->
                        toolResults.isEmpty()
                                ? new Types.ModelReply("", List.of(new Types.ToolCall("rm_rf", Map.of())))
                                : Types.ModelReply.textOnly("done");
        AgentHarness h2 =
                new AgentHarness(forcedDanger).addToolGuardrail(Guardrail.toolAllowlist("ping"));
        Types.AgentResponse r2 = h2.run("cleanup");
        check(r2.blocked() && "tool_allowlist".equals(r2.blockedRule()), "tool_allowlist should block");

        ModelProvider forcedLeak =
                (prompt, skills, tools, toolResults) ->
                        Types.ModelReply.textOnly("leaked ghp_1234567890abcdef");
        AgentHarness h3 =
                new AgentHarness(forcedLeak).addOutputGuardrail(Guardrail.secretLeak());
        Types.AgentResponse r3 = h3.run("hello");
        check(r3.blocked() && "secret_leak".equals(r3.blockedRule()), "output secret_leak should block");
    }

    public static void main(String[] args) throws IOException {
        testMcpJsonRpc();
        testEndToEndFlow();
        testGuardrailsBlock();
        System.out.println("Java AgentHarnessTest: ALL PASSED (3/3)");
    }
}
