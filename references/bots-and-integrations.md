# Bots, automations, scrapers, and integration gaps

- Rate-limit handling per platform; backoff on 429
- Retries and idempotency so duplicates don't spam
- Token/secret storage and rotation; least-privilege scopes/intents
- Reconnect logic for websockets/gateways; heartbeat monitoring
- Command help, error replies, and permission checks per role/channel
- Guardrails: max actions per run, dry-run mode, kill switch
- State persistence across restarts; dedupe of processed events
- Webhook signature verification and replay protection
- Logging, alerting on failure; cron overlap protection and timezone clarity
- Scrapers: robots.txt/ToS check, polite delays, user agent, selector-change detection, schema validation of scraped data
- Handling of deleted/edited/removed upstream data
- Opt-out for users; privacy of stored messages
- Hosting: process manager, auto-restart, resource limits
