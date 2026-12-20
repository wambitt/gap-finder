# Disaster recovery and resilience

- Defined recovery objectives (RPO/RTO), even informally ("we can lose X hours of data")
- Automated backups of every stateful thing (DB, uploads, config, secrets inventory); off-site/cross-region copy
- Restore actually tested on a schedule; documented steps and owners
- Single points of failure identified (one server, one DB, one person, one API key, one DNS provider)
- Multi-AZ/replica or documented failover; health checks and auto-restart
- Dependency outage plan (payment, email, auth, LLM provider): timeouts, fallbacks, queue-and-retry, status messaging
- Data-corruption plan: soft deletes, point-in-time recovery, audit log to reconstruct changes
- Secret/key compromise procedure: rotation steps and blast radius
- Incident response: roles, communication template, post-incident review process
- Chaos/failure testing or at least game-day checklists
- Infrastructure recreatable from code
