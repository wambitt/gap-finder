# Browser extensions, plugins, and add-ons

- Minimal permissions requested, each justified; optional permissions requested at use time
- Manifest V3 compliance; service worker lifecycle handled (state persistence)
- Content Security Policy; no remote code execution; sanitized DOM insertion
- Options/settings page; storage sync; defaults; import/export
- Handling of sites where the page structure changes or the script can't run
- Privacy policy and data-use disclosure; no unnecessary data collection
- Update/migration of stored data between versions
- Store listing assets: icons, screenshots, description; support link
- Cross-browser compatibility notes; keyboard shortcuts; accessibility of injected UI
- Error handling when host app APIs change; feature detection; telemetry opt-in
- Host-platform plugins (WordPress, VS Code, Figma, Shopify): follow platform review guidelines, uninstall cleanup, version compatibility
