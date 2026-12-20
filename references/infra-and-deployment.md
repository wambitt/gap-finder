# Infrastructure and deployment gaps

- Reproducible builds; Dockerfile with pinned base image, multi-stage, non-root user, .dockerignore
- docker-compose or equivalent for local dev
- CI/CD: build, test, scan, deploy; protected main branch; environment promotion
- Infrastructure as code for all resources; remote state with locking (Terraform)
- Secrets not in repo or CI logs; least-privilege IAM; separate prod credentials
- Resource limits/requests, autoscaling, health probes (k8s)
- Network: private subnets, security groups, WAF where public
- TLS certificates automated and monitored
- Database and storage backups, versioning, lifecycle rules
- Cost controls: budgets, alerts, tagging
- Rollback strategy, blue/green or canary where risk justifies
- Staging environment mirroring prod
- Drift detection, policy checks (tfsec, checkov)
- Documentation of architecture and runbooks
