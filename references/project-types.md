# Project types and what they usually need

Identify the type, then load the matching references. Projects can be several types at once.

| Type | Signals | Expect to see | Load |
|---|---|---|---|
| Web app (full stack) | routes + views/components + DB | auth, CRUD, validation, error pages, tests, deploy config | core-functionality, security, data-and-storage, frontend-ux, accessibility, testing-quality, operations-observability |
| Static site / landing page | HTML/CSS, few scripts | meta/SEO, responsive layout, a11y, analytics opt-in, 404, forms with a backend | frontend-ux, accessibility, performance, docs-onboarding |
| REST/GraphQL API | route handlers, no UI | auth, validation, pagination, versioning, rate limits, OpenAPI, error format | api-design, security, error-handling, data-and-storage, testing-quality |
| SPA / frontend only | React/Vue/Svelte, API calls | loading/error/empty states, routing guards, form validation, a11y | frontend-ux, accessibility, performance, i18n-l10n |
| Mobile app | iOS/Android/RN/Flutter | permissions flow, offline handling, deep links, push, store assets, crash reporting | mobile-and-desktop, accessibility, privacy-compliance |
| Desktop app | Electron/Tauri/Qt | auto-update, settings persistence, installers, crash logs, signing | mobile-and-desktop, security |
| CLI tool | argv parsing, bin entry | --help, exit codes, config file, completions, error messages, piping | libraries-and-cli, docs-onboarding, testing-quality |
| Library / SDK | exports, package manifest | stable public API, types, docs, examples, semver, changelog | libraries-and-cli, docs-onboarding, testing-quality, dependencies-supply-chain |
| Bot / automation | Discord/Slack/Telegram, cron, scrapers | rate-limit handling, retries, idempotency, secrets, logging, kill switch | bots-and-integrations, error-handling, operations-observability |
| Data pipeline / ML | notebooks, ETL, training scripts | reproducibility, data validation, lineage, monitoring, checkpointing | data-pipelines, testing-quality, operations-observability |
| LLM / AI app | model API calls, prompts, RAG | token/cost limits, retries, eval set, prompt-injection defenses, fallbacks, logging | ai-llm-apps, security, error-handling |
| Game | game loop, assets, input | save/load, pause, settings, input remapping, audio, difficulty, accessibility | games, accessibility, performance |
| E-commerce / SaaS billing | cart, checkout, subscriptions | taxes, refunds, webhooks, receipts, dunning, idempotency | ecommerce-and-payments, security, privacy-compliance |
| Social / collaborative | users interacting | moderation, reporting, blocking, notifications, permissions | collaboration-and-social, privacy-compliance, security |
| Infra / IaC | Terraform, k8s, Docker, CI | least privilege, state mgmt, secrets, rollback, monitoring | infra-and-deployment, security, operations-observability |
| Browser extension / plugin | manifest.json, content scripts, plugin APIs | minimal permissions, options page, store assets, privacy disclosure | browser-extensions-and-plugins, security, privacy-compliance |
| Multi-tenant SaaS | orgs/teams, plans, billing | tenant isolation, roles, entitlements, billing, audit logs, SSO | multi-tenancy-and-saas, authentication-deep-dive, ecommerce-and-payments, admin-and-support |
| Serverless / cloud-native | lambdas, functions, k8s manifests | idempotent handlers, least-privilege IAM, cost guards, observability | serverless-and-cloud-native, infra-and-deployment, cost-and-sustainability |
| Embedded / IoT | firmware, sensors, MQTT/BLE | watchdog, OTA with rollback, secure provisioning, offline buffering | embedded-iot-hardware, security, operations-observability |
| Smart contracts / web3 | .sol, hardhat, foundry | access control, reentrancy guards, audits, wallet UX | blockchain-and-smart-contracts, security, testing-quality |
| Research / scientific code | notebooks, analysis scripts | reproducibility, validation, provenance, citations | scientific-and-research-code, data-pipelines |
| Monorepo | workspaces, multiple packages | boundaries, affected-only CI, shared config | monorepos-and-large-codebases, maintainability-and-architecture |
| Skill / prompt / agent config | SKILL.md, system prompts, agent or GPT config, prompt files | cited files exist, triggers and non-triggers, failure paths, evals that run from the package, injection stance | skills-and-prompts, testing-quality, docs-onboarding |
| Business / marketing website (content) | pasted page list or URL, no source | missing pages, unanswered customer questions, buyer facts (pricing, case studies, why us) | website-content-gaps, seo-and-discoverability, live-site-audit |
| Research paper / thesis / proposal draft | long-form prose, bibliography | uncited claims, thin evidence, missing counterarguments, cross-section inconsistencies | manuscripts-and-research-writing, scientific-and-research-code |
| Internal tool / script | one team, small scope | works, documented, safe on bad input; most enterprise items are NOT gaps | core-functionality, error-handling, docs-onboarding |

## Stage modifiers

- **Prototype / hackathon**: only flag gaps that block the demo or would be dangerous if shared (secrets, data loss).
- **Internal tool**: auth and audit trail matter; i18n, SEO, and scale mostly don't.
- **Beta**: error handling, observability, backups, onboarding, feedback channel.
- **Production**: everything relevant, especially security, monitoring, recovery, support, legal.
- **Mature / maintenance**: dependency freshness, deprecation paths, migration tooling, docs drift, bus factor.

## Always combine with
- **Stack notes**: when the stack is identified, also load the matching `stack-*` file (JS/React/Next, Node backend, Python web, Ruby/PHP web, Go/Rust/JVM/.NET).
- **Cross-cutting**: `maintainability-and-architecture` for Deep audits; `lenses` for anything where the user asks about missing *features*.
