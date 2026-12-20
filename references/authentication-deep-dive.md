# Authentication and identity deep dive

Use when the project has accounts. Complements `security.md`.

## Registration
- Email uniqueness and case normalization; duplicate-signup response that doesn't leak account existence
- Email verification with expiring single-use token; resend flow; unverified-account limits
- Password rules aligned with current guidance (length over complexity; check against breached lists)
- Terms/privacy acceptance recorded; age gate if required
- Bot protection on signup

## Login and session
- Generic error messages; timing-safe comparison; throttling per account and per IP
- Session storage: HttpOnly secure cookies or well-managed tokens; rotation on privilege change; idle and absolute timeouts
- "Log out everywhere", device/session list, revoke
- Remember-me done safely
- Redirect-after-login validated (no open redirect)

## Recovery
- Password reset: single-use, short-lived, invalidates old sessions, doesn't reveal if account exists
- Account recovery when 2FA device lost; backup codes
- Email change requires confirmation of new and notice to old

## MFA and strong auth
- TOTP/WebAuthn/passkeys option; enforced for admins; recovery codes
- Step-up auth for sensitive actions (change email, delete account, payments)

## SSO / OAuth / OIDC
- State and PKCE validated; redirect URIs allowlisted; token storage and refresh
- Account linking/unlinking and conflict handling (same email, different provider)
- SAML/SCIM for enterprise; JIT provisioning; deprovisioning

## Authorization model
- Roles and permissions defined in one place; default deny
- Resource ownership checks (IDOR protection); tenant scoping on every query
- Admin/impersonation actions audited
- API keys: scoped, hashed at rest, shown once, rotatable, last-used shown

## Account lifecycle
- Profile management, email/password change, deletion with grace period, data export
- Inactive account policy; suspended/banned states honored everywhere
- Audit log of security-relevant events visible to the user ("new login from…")
