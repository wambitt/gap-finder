# Realtime features and WebSockets

- Authentication on connection and per-message authorization; origin checks
- Reconnect with exponential backoff and jitter; resume from last event ID
- Heartbeats/ping-pong; detection of dead connections; server-side timeouts
- Message ordering, deduplication, and acknowledgment where needed
- Backpressure and rate limiting per connection; payload size limits
- Fallback transport (SSE/long-polling) if needed
- Presence and typing signals expire correctly
- Horizontal scaling: pub/sub backplane, sticky sessions or shared state
- Graceful degradation when realtime is down (polling/refresh)
- Cleanup of subscriptions/listeners on disconnect and component unmount
- Conflict resolution for collaborative editing (OT/CRDT or last-write-wins documented)
- Monitoring: connection counts, message rates, error rates
