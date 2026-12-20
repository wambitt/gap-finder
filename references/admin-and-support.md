# Admin and support gaps

## Internal tooling
- Admin panel to view, search, edit, and suspend users and content, with permissions and audit logging of every admin action
- Impersonation ("view as user") with consent, a visible banner, time limits, and logging
- Feature flags and config UI so changes do not need a deploy
- Manual retry and replay of failed jobs and webhooks; a dead-letter queue someone actually reviews
- Bulk operations and data fixes through reviewed scripts, not ad-hoc production database edits
- Content moderation tooling: queue, decisions, appeals, and reviewer permissions
- Billing tools: refunds, credits, plan changes, invoice resend, with approval limits for support staff

## Support flow
- Support contact, in-app feedback, and a status page; a way to reach support when the user cannot log in
- Error IDs shown to users so support can find the matching logs
- Canned diagnostics: account state, recent errors, plan, last login, shown to support without database access
- Ticket linkage: user, session, and request IDs attach to the ticket automatically
- Data subject requests (export, delete) handled through a tracked process, with a deadline

## Team operations
- Runbooks for common incidents, and onboarding for new maintainers
- Least-privilege admin roles; separate production access from daily accounts; access reviews when staff leave
- Metrics dashboard for the team: signups, errors, queue depth, support volume
- On-call or ownership defined for alerts and for customer-facing outages
