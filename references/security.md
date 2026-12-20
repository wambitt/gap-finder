# Security gaps

## Reporting secrets safely (read first)
- Treat every credential-looking value as real until proven otherwise, but **never copy the value** into a report,
  chat reply, issue, or file. Cite the file, line, and kind ("Stripe live key", "DB password in URL").
- Always recommend: rotate the secret, move it to env/secret manager, add the file to `.gitignore`, and note that
  git history may still contain it (a history scrub or key rotation is needed, not just deleting the line).
- A secret file that is **tracked by git** (`.env`, `*.pem`, `id_rsa`, `credentials.json`) is a Critical gap even if the
  code never reads it.
- The scanner prints labels, not values. When you read the code yourself, redact before quoting (`sk_live_****`).

Report as gaps only what you can see evidence for. Don't claim exploitability you haven't verified; say "no evidence of X".

## Authentication and sessions
- Password hashing with a modern algorithm (argon2/bcrypt/scrypt), never plain/MD5/SHA1
- Brute-force protection: lockout, rate limiting, CAPTCHA on login/reset
- Secure session/cookie flags (HttpOnly, Secure, SameSite), expiry, rotation, invalidation on logout/password change
- Token handling: short-lived access tokens, refresh flow, revocation, no tokens in URLs or localStorage when avoidable
- MFA option, secure password reset (single-use, expiring tokens)

## Authorization
- Checks on the SERVER for every protected route, not just hidden UI
- Object-level checks (user A can't read user B's record by changing an ID)
- Role/permission model; least privilege for service accounts
- Admin routes separated and protected

## Input and output
- Server-side validation and sanitization of all external input
- Parameterized queries / ORM (no string-built SQL or shell commands)
- Output escaping to prevent XSS; Content-Security-Policy
- CSRF protection on state-changing requests using cookies
- Safe file handling: type/size checks, no path traversal, storage outside webroot, malware scan if relevant
- SSRF protection where the server fetches user-supplied URLs
- Safe deserialization; no `eval` on user data
- Open-redirect protection

## Secrets and config
- No secrets in code or git history; `.env` ignored; `.env.example` present
- Secrets from env/secret manager; rotation story
- Different keys per environment
- Debug mode off in production; verbose errors off

## Transport and headers
- HTTPS enforced, HSTS
- Security headers: CSP, X-Content-Type-Options, X-Frame-Options/frame-ancestors, Referrer-Policy
- CORS restricted to known origins (not `*` with credentials)

## Abuse and availability
- Rate limiting and quotas on public or expensive endpoints
- Request size limits, pagination caps, timeouts
- Bot/spam protection on signup, comments, contact forms
- Logging of security events (failed logins, permission denials, admin actions)

## Dependencies and build
- Known-vulnerability scanning (npm audit, pip-audit, Dependabot/Renovate)
- Lockfile committed; pinned versions for critical packages
- Minimal container images, non-root user
