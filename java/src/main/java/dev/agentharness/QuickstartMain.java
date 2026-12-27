package dev.agentharness;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

/** Quickstart demo for the Java agent-harness. */
public final class QuickstartMain {
    private static Path resolveSkillsDir() {
        Path fromRoot = Path.of("examples", "skills");
        if (Files.isDirectory(fromRoot)) {
            return fromRoot;
        }
        return Path.of("..", "examples", "skills");
    }

    public static void main(String[] args) throws IOException {
        Plugin.AuditPlugin audit = new Plugin.AuditPlugin();

        AgentHarness harness =
                new AgentHarness()
                        .use(audit)
                        .addInputGuardrail(Guardrail.maxLength(500))
                        .addInputGuardrail(Guardrail.secretLeak())
                        .addToolGuardrail(Guardrail.toolAllowlist("ping", "repo_info"))
                        .addOutputGuardrail(Guardrail.secretLeak());

        harness.mcp()
                .register(
                        "repo_info",
                        "Return basic metadata for a repository",
                        toolArgs ->
                                "repo=" + toolArgs.getOrDefault("name", "unknown") + " (status=active)");
        harness.skills().loadDirectory(resolveSkillsDir());

        System.out.println("=== 1. Safe Developer Query (Skill + MCP Tool + Hooks) ===");
        Types.AgentResponse res1 = harness.run("Please review this repo and check for bugs");
        System.out.println("Output:         " + res1.output());
        System.out.println("Matched skills: " + res1.matchedSkills());
        System.out.println("Events:         " + res1.events());

        System.out.println("\n=== 2. Secret-Leak Query (Blocked by Input Guardrail) ===");
        Types.AgentResponse res2 = harness.run("Use my token ghp_1234567890abcdef to push");
        System.out.println("Blocked:        " + res2.blocked() + " (" + res2.blockedRule() + ")");
        System.out.println("Output:         " + res2.output());
        System.out.println("Audit log size: " + audit.auditLog().size() + " events");
    }
}
