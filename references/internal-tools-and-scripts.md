# Internal tools and one-off scripts

Keep expectations proportional. The goal is "safe and understandable", not "enterprise".

- Safe on bad input; clear error messages; non-zero exit on failure
- `--dry-run` and confirmation before destructive actions (deletes, bulk updates, production writes)
- Idempotent or resumable so a rerun doesn't duplicate or corrupt
- Credentials from env/secret store, never hardcoded; least privilege; separate prod vs test targets, clearly labeled
- Logging of what was changed; backups or exportable "before" state for data fixes
- README/usage comment at the top: purpose, inputs, outputs, examples
- Pinned dependencies and runtime version
- Rate limiting/batching for large operations; progress output
- Owner and last-reviewed note; tests for the risky logic only
- Access control: who can run it; audit trail for sensitive operations
