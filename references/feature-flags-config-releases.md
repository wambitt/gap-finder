# Feature flags, configuration, and release management

- Flag system with defaults, targeting, and a kill switch for risky features; stale-flag cleanup
- Config validated at startup (fail fast, clear message); typed config; documented keys
- Environment separation; secrets separate from config; no environment-specific logic scattered in code
- Versioning scheme and release process; tags; automated changelog/release notes
- Database migrations safe for rolling deploys (expand/contract); rollback plan
- Canary/staged rollout for risky changes; smoke tests after deploy
- Deprecation policy and warnings; compatibility matrix
- Build metadata (version/commit) exposed in UI or health endpoint for debugging
- Reproducible builds; artifacts stored and signed
- Post-release monitoring and a rollback trigger
