# Serverless and cloud-native

- Cold-start impact measured; bundle size minimized; provisioned concurrency where needed
- Timeouts and memory sized deliberately; retries and DLQs on async triggers; idempotent handlers
- Least-privilege IAM per function; no wildcard permissions; secrets from secret manager
- Concurrency limits and throttling to protect downstream databases; connection pooling/proxy for DBs
- Observability: structured logs, traces, metrics, alarms on errors/throttles/duration
- Local development and testing story (emulators, integration tests in the cloud)
- Cost guardrails: budgets, alarms, log retention, avoiding infinite trigger loops
- Infrastructure as code; environment parity; deployment pipelines with rollbacks
- Event schemas versioned; ordering and exactly-once assumptions documented
- Kubernetes: resource requests/limits, probes, PodDisruptionBudgets, network policies, RBAC, image scanning
