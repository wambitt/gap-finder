# Error handling and resilience gaps

## Where errors hide
- Network calls with no timeout, retry, or backoff
- Parsing (JSON, dates, numbers, CSV) with no try/catch or validation
- File I/O: missing file, permissions, disk full, partial writes, encoding
- DB calls: connection loss, constraint violations, deadlocks, transactions not rolled back
- Third-party APIs: 4xx/5xx, rate limits (429), schema changes, slow responses
- Async code: unhandled promise rejections, fire-and-forget tasks, lost exceptions in threads/workers
- Startup: missing env vars or config failing late instead of fast with a clear message

## Quality of handling
- Swallowed errors (`except: pass`, `catch {}`), or logged-and-ignored when caller needs to know
- Generic "Something went wrong" with no actionable detail or request ID
- Raw stack traces or internal details leaked to users
- Inconsistent error format across endpoints/modules
- No distinction between user errors (fix your input), transient errors (retry), and bugs (alert)
- Errors that leave data half-written (no transaction, no cleanup, no compensation)

## Resilience patterns
- Timeouts everywhere, with sane defaults
- Retries with exponential backoff and jitter; capped attempts
- Idempotency keys for operations that may repeat
- Circuit breaker or fallback when a dependency is down
- Graceful degradation (feature off, cached data) vs total failure
- Queue/dead-letter handling for failed background jobs
- Resource cleanup: close files, sockets, DB connections, clear timers, remove listeners
- Graceful shutdown: finish in-flight work on SIGTERM
- Global error boundary / top-level handler (React error boundary, Express error middleware, process-level handlers)

## Input boundaries
- null/undefined/empty string/empty list/zero/negative values
- Very large input, deep nesting, long strings, unicode/emoji, mixed encodings
- Duplicate submissions, double clicks, race conditions
- Clock issues: timezones, DST, leap days, clock skew
