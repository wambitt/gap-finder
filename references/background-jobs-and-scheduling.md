# Background jobs, queues, and scheduling

- Long or flaky work moved out of the request path
- Job retries with backoff and a max; dead-letter queue and a way to inspect and replay
- Idempotent handlers (safe to run twice); deduplication keys
- Visibility timeouts/acks set sensibly; poison-message handling
- Concurrency limits and priorities; backpressure on producers
- Scheduled tasks: overlap protection (locks), timezone explicit, missed-run behavior, manual trigger, alert on failure or silence
- Persistent job state so restarts don't lose work; graceful shutdown finishes in-flight jobs
- Job observability: queue depth, age of oldest job, failure rate, duration
- Cancellation and progress reporting for user-visible jobs
- Cleanup jobs: expired tokens, stale sessions, temp files, soft-deleted data, old logs
- Secrets and config available to workers; same code version as web tier
- Tests for job logic and for retry/failure behavior
