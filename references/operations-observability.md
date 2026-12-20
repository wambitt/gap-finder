# Operations and observability gaps

## Logging
- Structured logs with levels, timestamps, request/correlation IDs
- No secrets or PII in logs
- Errors logged with context; no silent failures
- Log retention and search

## Monitoring and alerting
- Health/readiness endpoints
- Error tracking (Sentry-like) wired in client and server
- Metrics: latency, error rate, throughput, saturation, queue depth
- Alerts with owners and runbooks; uptime checks
- Business metrics (signups, conversions, failed payments)

## Reliability
- Backups and tested restore; disaster recovery plan
- Graceful shutdown and zero-downtime deploys
- Rollback procedure; feature flags / kill switches
- Rate limiting and backpressure
- Scheduled jobs: monitoring, overlap protection, failure alerts
- Dependency outage plan

## Configuration
- Per-environment config; validated at startup
- Secrets management and rotation
- Documented required env vars

## Maintenance
- Runbooks, on-call or ownership notes
- Dependency update cadence
- Data retention jobs
- Status page / incident communication
