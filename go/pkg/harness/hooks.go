package harness

// HookCallback handles an emitted lifecycle event.
type HookCallback func(event HookEvent)

// HookBus is a synchronous pub/sub bus for harness lifecycle events.
type HookBus struct {
	listeners map[string][]HookCallback
}

// NewHookBus creates an empty HookBus.
func NewHookBus() *HookBus {
	return &HookBus{listeners: make(map[string][]HookCallback)}
}

// On subscribes a callback to eventName.
func (b *HookBus) On(eventName string, cb HookCallback) {
	b.listeners[eventName] = append(b.listeners[eventName], cb)
}

// Emit publishes an event to all registered listeners.
func (b *HookBus) Emit(eventName string, payload map[string]any) HookEvent {
	if payload == nil {
		payload = map[string]any{}
	}
	event := HookEvent{Name: eventName, Payload: payload}
	for _, cb := range b.listeners[eventName] {
		cb(event)
	}
	return event
}
