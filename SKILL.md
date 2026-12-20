---
name: gap-finder
description: Audits a codebase or project for what is MISSING rather than what is broken - absent features, unhandled cases, missing error handling, validation, auth, tests, docs, config, accessibility, performance, security, privacy, observability, i18n, deployment, and half-finished work. Make sure to use this skill whenever the user asks what's missing from their code, app, API, library, game, bot, extension, pipeline, or project; wants a gap analysis, feature audit, completeness review, missing-features list, roadmap suggestions, MVP-to-v1 checklist, "what am I forgetting", "what else does this need", "what should I add next", or a production/launch-readiness check; or shares code, a repo, or a live URL and asks what should be added or improved, even if they never say "gap" or "audit". Also use for TODO sweeps, unfinished-work hunts, spec-versus-implementation drift checks, and "is this ready to ship" questions. Also covers missing pages on a business website and gaps in draft papers.
---

# Gap Finder

Find what the code *should* have but doesn't. A normal code review examines what is written; this skill examines what is absent: missing features, missing edge-case handling, missing safeguards, missing tests and docs, and work that was started but never finished.

The goal is a short, prioritized, evidence-backed list the user can act on, not an exhaustive wall of generic advice.

## Quick start

```bash
S=/path/to/gap-finder/scripts           # adjust to where this skill lives
python3 $S/inventory.py <project-dir>    # what exists, missing counterparts, spec drift
python3 $S/scan_gaps.py <project-dir>    # unfinished/risky patterns, secrets, missing files
python3 $S/make_report.py <project-dir>  # optional: draft report skeleton (all items UNVERIFIED)
python3 $S/audit_deps.py <project-dir>   # optional: known-vulnerability check (needs audit tools + network; says NOT CHECKED if it cannot run)
```
Both main scripts print leads, not conclusions. Read the code behind every lead before reporting it. A path may be a directory or a single file. If there's no shell, or the code only exists in chat, do the equivalent by reading and searching manually. Flags and limits: `references/script-reference.md`.

## Step 0: Know what you were given and what's wanted

| Input | How to proceed |
|---|---|
| Repo/folder on disk (uploads, mounted dir) | Full workflow; run the scripts |
| Zip/archive | Extract first, then full workflow |
| One file or a pasted snippet | Quick mode; say what you couldn't assess without the rest |
| A description only ("my app does X") | Use `feature-ideas-by-domain.md` and `lenses.md`; label everything as expectations, not findings |
| A URL / live site | Follow `references/live-site-audit.md`; don't claim backend gaps. For "what pages should we add?", use `references/website-content-gaps.md` (works from a pasted page list if you cannot fetch) |
| Draft prose (paper, thesis, proposal, long report) | Follow `references/manuscripts-and-research-writing.md`; audit existing prose only, never invent citations or write the missing sections |
| Very large repo (thousands of files) | Run scripts with `--max-files`/`--fast`/`--exclude`, audit the main app first, and say what you sampled |

Pick a depth. If unclear, use **Standard** and say so in one line.

| Mode | Triggers | What you do |
|---|---|---|
| **Quick** | "quick look", snippet, single file | Steps 1, 4, 7. Top ~5 gaps. |
| **Standard** | "what's missing", typical repo | Steps 1-7. ~10-15 gaps, prioritized. |
| **Deep** | "full audit", "production ready?", "be thorough" | All steps, relevant references, lenses, scorecard. |
| **Focused** | "what's missing in auth/tests/UI/docs" | Only matching references; skip unrelated areas. |
| **Roadmap** | "what should I build next", "v1 checklist" | Standard audit, then output as a sequenced plan. |

Ask at most ONE clarifying question, and only if the answer changes the audit (e.g. "Is this internal or public-facing?"). Otherwise state your assumption and proceed.

### Scope, known gaps, and overrides
- **Read what the team already knows**: a roadmap, TODO list, open issues, "known limitations" in the README, or a list the user gives you. Don't re-report those as discoveries. Mention them under "Already known" and flag one only if it is handled worse than the project assumes.
- **The user's exclusions win.** If they say "skip i18n" or "internal tool, ignore scaling", leave that out and record it in a **Scope applied** line. Not overridable: never print a secret value, and never state a specific you haven't seen (see Principles).
- **Report by default; don't build.** Write code, prose, or fixes only when asked. If asked to fill a gap, do it from what the project already declares and mark anything you assumed.
- **Focus beats volume.** If the request is broad and the project is large, you may ask the single clarifying question about which area matters most; otherwise run Standard.

## Workflow

### 1. Understand what the project is trying to be
Read the README, manifests (package.json, pyproject.toml, Cargo.toml, go.mod...), entry points, routes, and directory layout. Write down (privately, or in one line of the report): what it is, who uses it, and its stage (prototype / internal / beta / production). Gaps only make sense relative to purpose: a weekend CLI doesn't need rate limiting; a public API does.

Then read `references/project-types.md` to pick the relevant reference files, plus the matching `stack-*` note.

### 2. Run the scripts (when you have a shell and files on disk)
- **`inventory.py`** extracts routes (with mount prefixes resolved) for Express/Fastify/Koa/Hono, NestJS, Flask/FastAPI/Django/DRF/Flask-RESTful, Spring, ASP.NET, Laravel, Rails/Sinatra, Phoenix, Go, axum/actix/Rocket, and Ktor, plus models, CLI commands, jobs, and UI files. **If it prints a WARNING (framework detected but no routes extracted, or an unsupported framework), say so in the report and fall back to reading the routes yourself; never treat an empty inventory as clean.** It then checks "other halves" (create without update/delete, login without logout or reset, webhook without signature check, no auth code anywhere, frontend calls to routes that don't exist, models never used, routes never mentioned in tests) and **spec drift** (OpenAPI vs routes, GraphQL fields never referenced, `.proto` RPCs never referenced).
- **`scan_gaps.py`** finds secrets (including unquoted `.env` values, provider key formats, and secret files tracked by git), risky patterns, stubs, swallowed errors, TODO/FIXME markers, skipped tests, dead links/handlers, undocumented env vars, HTML/Dockerfile/package.json hygiene, large files, orphan modules, unmerged git branches, and missing standard files. Useful flags: `--only secrets,stubs`, `--min-severity medium`, `--exclude legacy`, `--fast`, `--max-files N`, `--json`, `--markdown`, `--sarif`, and for CI `--fail-on high` plus `--write-baseline`/`--baseline` (report only new leads). It skips minified/generated files (still checking them for leaked keys) and ignores code-like text inside docstrings and comments.
- Before trusting any lead, read `references/false-positives.md`. Suppress confirmed noise with `gapfinder: ignore` comments or a `.gapfinderignore` file, and tell the user you did.

### 3. Map what exists
Build your own inventory of the real surface area: features, endpoints, screens, commands, data models, jobs, integrations, roles. The inventory script gives a start; fill in what it can't see (dynamic routes, config-driven features, UI flows). This is the baseline you compare against expectations.

### 4. Collect evidence of unfinished work
Explicit evidence is the least speculative, so gather it first. See `references/unfinished-work-signals.md`: markers, stubs, dead routes, orphaned code, half-wired config, disabled tests, placeholder text, naming mismatches between layers, git hints.

### 5. Compare against expectations
Load only the references that fit (index below). For every feature that exists, ask what its "other half" is (`references/feature-pairs.md`) and which unhappy paths are unhandled (`references/edge-cases.md`). For Deep mode and for "what features is it missing?" requests, also walk 3-5 lenses from `references/lenses.md` and compare against `references/feature-ideas-by-domain.md`.

### 6. Verify before claiming
A gap is only a gap if you looked and it isn't there. Search under alternate names; check middleware, decorators, framework defaults, config, and infra files. If you can't tell, mark it **unconfirmed** and say what you checked. Never invent files, features, or line numbers you haven't seen.

### 7. Prioritize and report
Score with `references/prioritization.md`, merge duplicates, and write the report with `assets/report-template.md`. List the areas you checked and found no gap in, so a short list is never mistaken for "didn't look" (variants in `references/report-templates.md`). `references/example-report.md` shows the target tone and density.

**Delivery:** write the report in the reply by default. For a Deep audit, a list longer than ~15 gaps, or when the user asks to keep or share it, offer to save it as a document or markdown file; produce issues or a checklist as files only when asked.

### 8. Offer next steps
End with a short offer: implement the top gaps, turn the list into issues (`assets/issue-template.md`), or produce a checklist (`assets/checklist-template.md`). Name a follow-on tool when one fits (for example a dependency audit or a test-coverage run). Suggest it; never run it or start building unasked.

## Reference index

Load **only what fits the project**. Each file is a focused checklist.

**Always (Standard/Deep)**
`project-types` · `core-functionality` · `error-handling` · `testing-quality` · `docs-onboarding` · `feature-pairs` · `edge-cases` · `unfinished-work-signals` · `false-positives` · `prioritization` · `report-templates`

**Discovery lenses, ideas, and tooling**
`lenses` · `feature-ideas-by-domain` · `example-report` · `script-reference` · `live-site-audit`

**Security, privacy, legal**
`security` · `authentication-deep-dive` · `privacy-compliance` · `legal-licensing-and-policies` · `dependencies-supply-chain`

**Data and backend**
`data-and-storage` · `api-design` · `background-jobs-and-scheduling` · `realtime-and-websockets` · `file-uploads-and-media` · `search-and-discovery` · `email-and-notifications` · `multi-tenancy-and-saas` · `ecommerce-and-payments` · `collaboration-and-social` · `admin-and-support`

**Frontend and experience**
`frontend-ux` · `accessibility` · `i18n-l10n` · `performance` · `seo-and-discoverability` · `user-research-and-analytics`

**Operations and delivery**
`operations-observability` · `infra-and-deployment` · `disaster-recovery-and-resilience` · `feature-flags-config-releases` · `serverless-and-cloud-native` · `cost-and-sustainability`

**Project shapes**
`libraries-and-cli` · `mobile-and-desktop` · `browser-extensions-and-plugins` · `ai-llm-apps` · `bots-and-integrations` · `data-pipelines` · `scientific-and-research-code` · `games` · `embedded-iot-hardware` · `blockchain-and-smart-contracts` · `internal-tools-and-scripts` · `monorepos-and-large-codebases` · `maintainability-and-architecture` · `skills-and-prompts` · `website-content-gaps` · `manuscripts-and-research-writing`

**Stack notes** (load when the stack matches)
`stack-javascript-react-next` · `stack-node-backend` · `stack-python-web` · `stack-ruby-php-web` · `stack-go-rust-jvm-dotnet`

All files live in `references/` and end in `.md`.

## How to write a good gap entry

Every gap gets: **what's missing**, **evidence**, **why it matters**, **fix**, and **confidence** (confirmed / unconfirmed).

Good:
> **No server-side validation on `POST /orders`** (confirmed). `routes/orders.js:14` passes `req.body` straight to `Order.create`; no schema library appears in package.json. A malformed or oversized body will 500 or store junk. Add a zod schema and return 400 with field errors.

Weak (don't write these):
> "Consider adding more tests." / "Security could be improved." / "Add logging."

Rules of thumb:
- Cite file and line, or state exactly what you searched for and didn't find.
- One gap per entry; group repeated instances under it (e.g. "6 endpoints lack validation: ...").
- Tie each gap to this project's purpose and stage. Drop generic advice that doesn't fit.
- Put bugs in "Also noticed", not in the gap list.
- Say what you did NOT examine.

## Handling secrets

- **Never print a secret value** in a reply, report, issue, or file: cite the file, line, and kind ("Stripe live key in `.env:1`"). If you must show a shape, redact it (`sk_live_****`).
- Always recommend rotation, moving the value to env/secret storage, and `.gitignore`. Note that git history may still hold it.
- A secret file tracked by git is Critical even when the code never reads it. See `references/security.md`.

## Principles

- **Evidence over speculation.** Leads from scripts are not findings until you've read the code.
- **Fit the stage.** Don't demand enterprise features from a prototype; do flag what blocks the next stage.
- **Gaps, not preferences.** "No server-side validation on a public endpoint" is a gap. "Doesn't use my favorite library" is not.
- **Depth over length.** Twelve well-evidenced gaps beat forty shallow ones.
- **Be fair about uncertainty.** Use "unconfirmed" freely; wrong confident claims destroy trust.
- **Respect the user's time.** Lead with the summary and the biggest risks; keep formatting scannable.
- **Stay in scope.** Audit; don't refactor or fix unless asked.
- **Nothing specific from memory.** Don't state CVE numbers, package versions, standards clause numbers, file paths, or line numbers you haven't seen. Vulnerability claims come from `audit_deps.py` or advisory data the user supplies. A suggested fix may name a library only as an example that fits the detected stack. Offer a command or search the user can run (`npm audit`, a PubMed query) over a recalled specific.
- **Honest numbers.** A score or percentage must say what it is measured against ("12 of 40 topics on my own list", not "30% coverage"). Don't imply precision you don't have.
- **Collaborative, not adversarial.** Present gaps as chances to strengthen the work, not faults to defend.

## Common mistakes to avoid

1. Dumping a generic checklist instead of looking at this code.
2. Reporting scanner output verbatim (it contains false positives).
3. Calling something missing without checking middleware, config, framework defaults, or infra.
4. Flagging production-grade concerns on a toy project (or ignoring them on a public one).
5. Burying the one critical issue in a long list.
6. Presenting a security finding as exploitable without having verified it.
7. Mixing bugs with gaps so the report loses focus.
8. Forgetting to say what wasn't checked.
9. Quoting a secret value anywhere.
10. Treating "not detected" (auth, rate limiting, validation) as "not present" without checking gateways, middleware, and infra.
11. Reporting the gaps that are easy to detect instead of the ones that matter for this project's purpose.
12. Drifting into a general code review: bugs and style go in "Also noticed".
13. Inventing specifics (CVE IDs, package versions, paper titles) to make a finding sound solid.

## Limits of the tooling

The scripts are regex-based and offline: they miss dynamic or config-driven routes and unsupported frameworks (hapi, Sanic, Starlette, Symfony, Micronaut and others, which trigger an inventory WARNING), don't follow deeply nested mounts (axum `.nest`, Rails `member`/`collection` blocks, Laravel controller-group prefixes), read only the root `.gitignore`, skip files over 800 KB, and can't check dependency freshness or known vulnerabilities (use `npm audit` / `pip-audit` when a network is available). Say so in the report's "Not checked" section when it matters. Maintainers: run `python3 -m unittest discover -s tests` from this folder after any change to scripts or docs; see `references/script-reference.md` for how to extend.
