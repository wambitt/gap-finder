# Multi-tenancy and SaaS

- Tenant/org model: creation, membership, invitations, roles, ownership transfer, leaving/removal
- Tenant isolation on EVERY query (row-level security, scoped repositories); tests that prove isolation
- Per-tenant settings, branding, domains, limits
- Plans and entitlements: feature gating, usage metering, quotas, overage handling, upgrade prompts
- Billing: trials, proration, invoices, failed payments, cancellations, tax/VAT, customer portal
- Usage and audit logs per tenant; data export; tenant deletion with retention rules
- Noisy-neighbor protection (rate limits per tenant)
- SSO/SAML/SCIM for enterprise; admin console; support impersonation with audit
- Onboarding checklist, sample data, activation tracking
- Status/SLA communication; in-app announcements
- Environments: sandbox/test mode vs live
