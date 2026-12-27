package dev.agentharness;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

/** In-memory JSON-RPC 2.0 MCP tool registry supporting tools/list and tools/call. */
public class McpRegistry {
    private final Map<String, Types.ToolDefinition> definitions = new HashMap<>();
    private final Map<String, Function<Map<String, Object>, String>> handlers = new HashMap<>();

    public void register(
            String name, String description, Function<Map<String, Object>, String> handler) {
        definitions.put(name, new Types.ToolDefinition(name, description));
        handlers.put(name, handler);
    }

    public List<Types.ToolDefinition> listTools() {
        List<Types.ToolDefinition> list = new ArrayList<>(definitions.values());
        list.sort(Comparator.comparing(Types.ToolDefinition::name));
        return list;
    }

    public Types.ToolResult callTool(String name, Map<String, Object> arguments) {
        Function<Map<String, Object>, String> handler = handlers.get(name);
        if (handler == null) {
            return new Types.ToolResult(name, "Unknown MCP tool: " + name, true);
        }
        try {
            String out = handler.apply(arguments != null ? arguments : Map.of());
            return new Types.ToolResult(name, out != null ? out : "", false);
        } catch (Exception ex) {
            return new Types.ToolResult(name, "Tool error: " + ex.getMessage(), true);
        }
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> handleRpc(Map<String, Object> request) {
        Object id = request.getOrDefault("id", 1);
        String method = String.valueOf(request.getOrDefault("method", ""));
        Map<String, Object> params =
                request.get("params") instanceof Map<?, ?> m
                        ? (Map<String, Object>) m
                        : Map.of();

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("jsonrpc", "2.0");
        response.put("id", id);

        if ("tools/list".equals(method)) {
            List<Map<String, String>> tools = new ArrayList<>();
            for (Types.ToolDefinition def : listTools()) {
                tools.add(Map.of("name", def.name(), "description", def.description()));
            }
            response.put("result", Map.of("tools", tools));
            return response;
        }

        if ("tools/call".equals(method)) {
            String toolName = String.valueOf(params.getOrDefault("name", ""));
            Map<String, Object> args =
                    params.get("arguments") instanceof Map<?, ?> a
                            ? (Map<String, Object>) a
                            : Map.of();
            Types.ToolResult res = callTool(toolName, args);
            response.put("result", Map.of("content", res.content(), "is_error", res.isError()));
            return response;
        }

        response.put("error", Map.of("code", -32601, "message", "Method not found: " + method));
        return response;
    }
}
