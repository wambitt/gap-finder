# Feature "other halves"

If the left side exists, look for the right side.

| Exists | Look for |
|---|---|
| Sign up | Email verification, welcome flow, duplicate-account handling, terms acceptance |
| Login | Logout, password reset, remember me, lockout, session expiry, 2FA |
| Create | Edit, delete, validation, duplicate check, success feedback |
| Delete | Confirmation, undo/soft delete, cascade rules, permissions, audit trail |
| Edit | Validation, concurrency conflict handling, history, permissions |
| List | Pagination, search, filter, sort, empty state, count |
| Upload | Size/type limits, progress, virus scan, delete, storage cleanup, preview |
| Download/export | Permissions, large-file handling, format options, expiry of links |
| Import | Validation report, dry-run, rollback, duplicates, template file |
| Payment | Receipts, refunds, failed-payment handling, webhooks, taxes |
| Subscription | Cancel, change plan, proration, dunning, invoices |
| Notification | Preferences, unsubscribe, dedupe, quiet hours, delivery failure handling |
| Email sending | Bounce handling, unsubscribe, templates, rate limits, plain-text fallback |
| Background job | Retries, dead-letter queue, monitoring, overlap protection, cancellation |
| Cron/schedule | Failure alert, timezone clarity, locking, manual trigger |
| Cache | Invalidation, TTL, fallback when down, warm-up |
| Feature flag | Cleanup of old flags, default state, targeting, audit |
| Role/permission | UI reflects permissions, server enforces, admin UI to assign, least privilege defaults |
| Search | Typo tolerance, ranking, filters, empty results, indexing on updates/deletes |
| Settings | Persistence, defaults, reset, validation, sync across devices |
| API endpoint | Auth, validation, pagination, error format, docs, tests, rate limits |
| Webhook | Signature check, retries, idempotency, logging, replay |
| External API call | Timeout, retry, circuit breaker, error mapping, mock in tests |
| Database table | Migration, indexes, constraints, seed data, backup, retention |
| Config option | Validation, default, documentation, example, restart/reload behavior |
| Logging | Levels, correlation IDs, redaction, retention, alerts |
| Dark mode | Persistence, system preference, images/charts adapted, contrast checked |
| Translation | Fallback, pluralization, missing-key detection, RTL |
| Share link | Expiry, revoke, permissions, preview/OG tags |
| Comment/message | Edit, delete, report, notifications, spam/abuse limits |
| Onboarding | Skip, resume, sample data, analytics on drop-off |
| Admin action | Audit log, confirmation, permission, undo |
| Version 1 of an API | Deprecation plan, v2 migration path, changelog |
