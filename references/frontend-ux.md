# Frontend and UX gaps

## States for every data-driven view
- Loading (skeleton/spinner), empty, error with retry, offline, partial data, stale data
- Optimistic updates with rollback on failure

## Navigation and structure
- 404 and error pages; route guards for authed pages; redirect after login
- Breadcrumbs/back behavior; deep-linkable state in URLs
- Page titles, meta description, Open Graph/Twitter cards, favicon, manifest
- Sitemap and robots.txt (public sites); canonical URLs

## Forms
- Inline validation with clear messages, preserved input on error
- Disabled/submitting state to prevent double submit
- Correct input types, autocomplete attributes, mobile keyboards
- Confirmation/success feedback

## Responsiveness and polish
- Mobile, tablet, desktop layouts; touch target sizes
- Dark mode / prefers-color-scheme; reduced motion
- Print styles where relevant
- Consistent design tokens/components; no one-off styles everywhere
- Focus management after route change or modal open

## Frontend robustness
- Error boundaries; handling API failures globally
- Client-side validation duplicated on the server (not replaced)
- Large lists virtualized; images lazy-loaded and sized
- Service worker/PWA if offline matters
- Browser support policy stated

## Trust and conversion
- Clear calls to action, pricing/contact info, social proof where relevant
- Cookie banner only if needed; analytics respecting consent
- Feedback widget or support link
