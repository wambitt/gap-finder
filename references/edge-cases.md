# Commonly unhandled edge cases

Probe the code for each; many "missing features" are really missing edge-case handling.

## Data shape
- Empty, null, missing field, wrong type, extra fields
- Very long text, very large numbers, negative/zero, NaN/Infinity, floating-point money
- Unicode, emoji, RTL text, combining characters, leading/trailing whitespace
- Duplicate entries, case-variant duplicates, near-duplicates
- Huge collections; deep nesting; circular references

## Time
- Timezones, DST changes, leap years/seconds, end-of-month math, week-start differences
- Past dates, far-future dates, expired tokens, clock skew between services
- Scheduled jobs running twice or missing a run

## Concurrency and repetition
- Double-click/double-submit, retries, simultaneous edits, race conditions
- Stale tabs, stale caches, out-of-order events
- Partial failure in multi-step operations

## Environment
- Offline/slow/flaky network, interrupted uploads, low disk, low memory
- Different OS paths, line endings, case-sensitive file systems, permissions
- Missing env vars/config, older/newer dependency versions, blocked third-party scripts

## Users
- Brand-new user with no data; user with huge data; deleted user referenced elsewhere
- User without permission; suspended/banned user; user mid-flow when roles change
- Malicious input; automated bots; users with assistive tech
- Name/address/phone formats outside one country

## State
- Browser back/forward/refresh mid-flow; deep link to a page requiring state
- App killed mid-operation; process restart with in-memory state lost
- Resource exhaustion: connection pool, file handles, rate limits
