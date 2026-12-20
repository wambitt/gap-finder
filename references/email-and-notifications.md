# Email and notifications

- Transactional email provider with retry; queued, not sent in request path
- SPF, DKIM, DMARC configured (check infra/docs); dedicated sending domain
- Bounce and complaint handling; suppression list
- Unsubscribe link and preference center for non-transactional mail; List-Unsubscribe header
- Plain-text alternative; responsive templates tested in common clients; template variables escaped
- Reply-to and from addresses sensible; support inbox monitored
- Idempotency: the same event doesn't send twice; rate limits per user
- Localization and timezone in messages
- Email verification, welcome, receipt, security-alert, and password-reset templates exist
- Push: permission prompt timing, token refresh and cleanup, quiet hours, deep links, categories
- SMS: opt-in/out (STOP), regional compliance, cost controls
- In-app notification center: read/unread, mark all read, pagination, retention
- Digest/batching to avoid notification floods; per-channel and per-type user controls
- Delivery logs for debugging "I never got the email"
