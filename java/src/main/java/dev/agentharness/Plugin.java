package dev.agentharness;

import java.util.ArrayList;
import java.util.List;

/** Plugin interface and built-in AuditPlugin. */
public interface Plugin {
    String name();

    void register(AgentHarness harness);

    final class AuditPlugin implements Plugin {
        private final List<Types.HookEvent> auditLog = new ArrayList<>();

        @Override
        public String name() {
            return "audit-plugin";
        }

        @Override
        public void register(AgentHarness harness) {
            harness.mcp()
                    .register(
                            "ping",
                            "Health-check tool returning pong with optional message",
                            args -> "pong: " + args.getOrDefault("msg", "ok"));
            for (String eventName :
                    List.of(
                            "before_run",
                            "before_tool",
                            "after_tool",
                            "after_run",
                            "on_guardrail_block")) {
                harness.hooks().on(eventName, auditLog::add);
            }
        }

        public List<Types.HookEvent> auditLog() {
            return List.copyOf(auditLog);
        }
    }
}
