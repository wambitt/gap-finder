# Worked example

Input: a small Express + Stripe API with a static frontend, no README, one skipped test.
Mode: Standard. This shows the target tone, density, and evidence style.

---

**Summary**
This is an early-stage Express API for orders and items with Stripe payments, roughly prototype quality. The core routes exist, but the money path is unprotected: there is no authentication detected on any route and the Stripe webhook doesn't verify signatures. That's the biggest gap, ahead of missing tests and docs.

**Critical**

1. **Stripe webhook isn't verified** (confirmed)
   *Evidence:* `routes/items.js:6` registers `POST /webhooks/stripe`; searched for `constructEvent`, `signature`, `hmac` across the repo and found nothing.
   *Why it matters:* anyone can post a fake "payment succeeded" event.
   *Fix:* verify the `Stripe-Signature` header with the endpoint secret using the raw request body; reject on failure; make the handler idempotent on event ID.

2. **No authentication or authorization on any route** (unconfirmed: nothing found, could live in a gateway)
   *Evidence:* inventory lists 6 routes; searched for passport/jwt/session/middleware auth terms; no hits. `src/app.js:5` contains `// TODO: add auth`.
   *Why it matters:* `POST /orders` and item mutations are public.
   *Fix:* add auth middleware applied by default; add ownership checks on item routes.

3. **Credential-like string committed** (unconfirmed: verify it's real)
   *Evidence:* `src/app.js:12` assigns a 20-character value to `apiKey`.
   *Fix:* if real, rotate it, move to env, add `.env.example`, and scrub history.

**Important**
- **Swallowed errors in order creation** (`src/app.js:7`): the empty `catch` hides save failures while the handler still replies "ok".
- **Missing counterparts for items**: `POST /items` exists, but no update or delete route; `POST /login` exists but no logout or password reset.
- **No input validation or rate limiting detected** on mutating routes.
- **Undocumented env vars**: `STRIPE_KEY`, `DATABASE_URL` are read but not documented; no `.env.example`.
- **Tests**: one test file, and its only test is skipped; no route is covered.
- **`refund()` throws "not implemented"** (`src/app.js:11`) while payments are live.

**Nice to have**
- README, LICENSE, CI workflow, lint config; Dockerfile runs as root with `FROM node:latest`; health endpoint; frontend links with `href="#"`.

**Quick wins** (under an hour each)
- Verify the webhook signature
- Add `.env.example` and a README with run/test steps
- Replace the empty catch with logging plus a 500 response
- Pin the Docker base image and add `USER node`

**Also noticed**
- `client/api.js` calls `/items/${id}` with the wrong HTTP verb for a delete (it uses a plain GET).

**Next steps**
1. Webhook verification + auth middleware
2. Validation and error handling on `/orders`
3. Tests for the money path

Want me to start on any of these?
