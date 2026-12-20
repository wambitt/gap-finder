# Data and storage gaps

## Schema and migrations
- Migrations exist, are versioned, and are reversible; no manual schema edits
- Constraints in the DB (NOT NULL, UNIQUE, foreign keys, CHECK), not only in app code
- Sensible types (money not as float; timestamps with timezone)
- Indexes for common queries and foreign keys; no obvious N+1 patterns
- Soft-delete vs hard-delete decided; cascade behavior intentional

## Integrity
- Transactions around multi-step writes
- Concurrency control: optimistic locking, unique constraints, idempotency
- Validation at both app and DB layers
- Orphaned records cleanup; referential integrity

## Lifecycle
- Backups, tested restores, point-in-time recovery
- Retention and archival policy; purge of stale data
- Seed data and fixtures for dev/test
- Data export and import paths
- Environment separation (dev/staging/prod databases)

## Files and blobs
- Upload storage outside the app server; CDN for serving
- Cleanup of orphaned files; size and type limits
- Signed URLs / access control for private files

## Caching
- Cache invalidation strategy; TTLs; cache stampede protection
- Safe behavior when cache is down

## Search and analytics
- Full-text search if users search text
- Event/usage tracking where product decisions need it
