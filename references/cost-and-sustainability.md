# Cost control and sustainability

## Spend visibility and limits
- Budgets and alerts on cloud, API, email/SMS, and LLM spend; per-user and per-tenant cost visibility
- Hard caps or circuit breakers on pay-per-use services so a loop or an abuser cannot run up a bill
- Quotas and rate limits on expensive operations; caching of costly calls
- Free-tier and trial abuse protection; fraud controls on signups
- Tagging resources for cost allocation; an owner for each account or project

## Infrastructure
- Right-sized resources; autoscaling with upper bounds; idle dev and staging environments shut down
- Log, metric, trace, and storage retention policies; lifecycle rules for old data and orphaned snapshots
- Data transfer and egress costs considered (cross-region traffic, large downloads, CDN offload)
- Reserved or committed capacity reviewed where usage is steady

## Efficiency
- Efficient queries and payloads; image and video optimization (also saves bandwidth and energy)
- Dependency and bundle weight; unnecessary polling or chatty clients; batch jobs scheduled off-peak
- LLM usage: smaller models where they suffice, prompt caching, token limits, retries that do not multiply cost

## Business view
- Estimated unit economics documented for pricing decisions (cost per user, per request, per tenant)
- Cost review cadence, with a named person who acts on the alerts
- Sustainability: region choice, carbon-aware scheduling where relevant, and e-waste or device-lifecycle policy for hardware projects
