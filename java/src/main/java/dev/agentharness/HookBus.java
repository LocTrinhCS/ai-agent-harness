package dev.agentharness;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/** Synchronous pub/sub bus for agent lifecycle events. */
public class HookBus {
    private final Map<String, List<Consumer<Types.HookEvent>>> listeners = new HashMap<>();

    public void on(String eventName, Consumer<Types.HookEvent> listener) {
        listeners.computeIfAbsent(eventName, k -> new ArrayList<>()).add(listener);
    }

    public Types.HookEvent emit(String eventName, Map<String, Object> payload) {
        Types.HookEvent event =
                new Types.HookEvent(eventName, payload != null ? payload : Map.of());
        for (Consumer<Types.HookEvent> cb : listeners.getOrDefault(eventName, List.of())) {
            cb.accept(event);
        }
        return event;
    }
}
