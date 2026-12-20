# Auditing a live site or URL (no source code)

Use when the user gives a URL instead of code. You can only judge what the browser and network show; say so.
Fetch with `web_fetch` (or `curl -sI` / `curl -s` if a shell with network exists).

## If you cannot fetch pages
Say so, and don't guess what is on the site. Ask the user to paste (1) the page titles from the menu, footer, or sitemap and (2) a short description of the business and its customers. Then audit what they gave you, label every finding "from the pasted list", and ask what a vague page title covers instead of assuming. For missing-page analysis continue with `website-content-gaps.md`.

## Procedure
1. **Fetch** the home page, then `/robots.txt`, `/sitemap.xml`, `/favicon.ico`, `/manifest.json`, `/.well-known/security.txt`, and a deliberately missing page (e.g. `/gf-404-check`) to see the 404 behavior.
2. **Read the HTML** for the checks below; sample 2-4 key pages (pricing, signup/login, contact, a content page).
3. **Check response headers** where possible (`curl -sI https://host/`).
4. **Report** with the same format as a code audit, but label every finding "observed on the live site", and list backend concerns as "cannot assess without code".

## What to look for
**Transport and headers:** HTTPS enforced (http redirects), HSTS, `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, frame protection, secure cookie flags (`Secure`, `HttpOnly`, `SameSite`) in `Set-Cookie`, no server/version leakage, mixed content.

**Discoverability:** unique `<title>` and meta description, canonical URL, Open Graph/Twitter tags, `lang` attribute, viewport meta, favicon, structured data, `robots.txt` and `sitemap.xml` present and sane, custom 404 page with a way back, redirects for `www`/non-`www`.

**Content and trust:** working contact method, privacy policy and terms linked (and cookie notice where tracking exists), pricing/about pages, no lorem ipsum or placeholder text, no broken internal links (spot-check ~10), working footer links, dates/copyright not stale.

**Forms:** labels tied to inputs, correct input types/autocomplete, required-field marking, visible error handling, spam protection, HTTPS action, confirmation after submit (look for a success/thank-you path), unsubscribe for newsletters.

**Accessibility (HTML-visible):** alt text, heading order, landmarks (`main`, `nav`), link text meaning, button vs link semantics, contrast hints in inline styles, focus styles not removed (`outline: none`), skip link, captions for media.

**Performance hints:** page weight, uncompressed or oversized images, render-blocking scripts, no lazy loading, many third-party scripts, no caching headers on static assets.

**Email deliverability (if a domain is given and `dig` is available):** SPF, DKIM selector hints, DMARC record at `_dmarc.domain`.

## What you cannot conclude
Authentication logic, authorization, data handling, validation on the server, rate limiting behind the edge, backups, monitoring, test coverage, or anything that depends on source code. Recommend a code-level audit for those.

## Etiquette
Only fetch public pages; no brute-forcing paths, no form submission, no load testing, no probing for vulnerabilities. If the user doesn't own the site, keep to observation of what any visitor sees.
