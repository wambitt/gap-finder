# Script reference

All scripts are stdlib-only Python 3 and live in `scripts/`. They print **leads**, never proof, and never print secret values.

## scan_gaps.py
```
python3 scripts/scan_gaps.py PATH [options]       # PATH = directory or a single file
```
| Option | Effect |
|---|---|
| `--json` / `--markdown` | machine-readable / markdown lead list |
| `--only a,b` | limit to categories (see `--list-categories`) |
| `--min-severity low\|medium\|high` | drop lower-severity leads |
| `--exclude p1,p2` | skip relative path prefixes |
| `--max-per-category N` | examples per category in text output (default 15) |
| `--max-files N` | stop after N files (marks results partial) |
| `--progress` | progress messages on stderr |
| `--fast` | skip the orphan-module check |
| `--duplicates` | enable duplicate-block detection (slower, low confidence) |
| `--no-gitignore` / `--no-git` | ignore the root .gitignore / never call git |
| `--sarif` | SARIF 2.1.0 output for code-scanning dashboards |
| `--fail-on low\|medium\|high` | exit code 1 if any remaining lead is at/above that severity (CI gate) |
| `--write-baseline FILE` / `--baseline FILE` | accept today's leads, then report only NEW ones (fingerprints hash category, file, detail, and line text; they do not contain the secret) |

Categories (default severity): `secrets` (high), `insecure` (high), `stubs` (high; `NotImplementedError` raises are low because they are usually abstract methods, bare `pass` defs are medium), `swallowed`, `markers`, `skipped-tests`, `dead-ui`, `env-undocumented`, `html`, `docker`, `package` (medium), `placeholder`, `debug`, `large-files`, `orphans`, `duplicates`, `git` (low).

Notable behavior:
- **Secrets**: provider key formats (AWS, Stripe, GitHub, GitLab, Slack, Google, SendGrid, npm, Shopify, Anthropic/OpenAI-style `sk-`), JWTs, private-key blocks, DB URLs with passwords, quoted credentials in code/config, and unquoted `KEY=value` pairs in real `.env*` files. Also covered: notebooks (`.ipynb` code cells and outputs), `.tfvars`, `.properties`, `.conf`, YAML/TOML/INI settings with unquoted secret-like keys, .NET `Password=...;` connection strings, and hardcoded fallbacks such as `os.environ.get("X", "literal")`. Placeholder-looking values, plain words, camelCase identifiers, URLs, and file paths are skipped, as are private-key *header strings* without a key body.
- **Sensitive files** (`.env*`, `*.pem`, `id_rsa`, `credentials.json`, service-account JSON, token-bearing `.npmrc`): flagged as *tracked by git* (uses `git ls-files`, even if .gitignore lists them) or *present and not git-ignored*.
- **Git**: unmerged branches are reported when the root is a git repo and `git` is installed.
- **Generated/minified files** (`*.min.js`, bundles, `.pb.go`, "DO NOT EDIT" headers, very long lines) are skipped except for a leaked-provider-key check; the count is reported.
- **Docstrings and comments** (Python via `tokenize`, C-like block/line comments) are ignored for risky-pattern, stub, swallowed-error, placeholder, and dead-UI checks.
- **Skipped by default**: `node_modules`, `venv`, `dist`, `build`, `migrations`, `fixtures`, lockfiles, and anything matched by the root `.gitignore` or `.gapfinderignore`.

## inventory.py
```
python3 scripts/inventory.py PATH [--json] [--exclude a,b] [--no-gitignore]
```
Extracts routes with prefixes resolved for: Express/Koa/Fastify/Hono (`app.use`, `.route().get().post()`), NestJS (`@Controller`, global prefix), Flask blueprints, FastAPI `include_router`, Django `include` and DRF `router.register`, Flask-RESTful, Spring class `@RequestMapping`, ASP.NET controllers and minimal APIs, Laravel (`prefix`, `Route::group`, `resource ->only/except`), Rails/Sinatra (`namespace`, `scope`, nested and `only:`/`except:` resources), Phoenix (`scope`, `resources`), Go `Group`, axum/actix/Rocket, Ktor (`route { }`), and Next.js file routes; models; CLI commands; jobs; UI files; frontend API calls.
**Warnings:** when a backend framework is detected in the manifests but no routes are extracted, or the framework is unsupported, the output starts with a WARNING and the counterpart section says "not assessed".
UI/CLI checks: forms without an action or submit handler, argparse subcommands without help text.
Checks: missing counterparts (create without update/delete, login without logout/reset, webhook without signature check, no auth code anywhere, no validation, no rate limiting, no health endpoint), **spec drift** (OpenAPI paths vs routes; GraphQL schema fields never referenced; `.proto` RPCs never referenced), routes never mentioned in tests, frontend calls with no backend route, and models never referenced.

## make_report.py
```
python3 scripts/make_report.py PROJECT_DIR [--out draft.md]
python3 scripts/make_report.py --scan scan.json --inventory inv.json
```
Produces a draft report with every entry marked UNVERIFIED (`--max-locations N` caps evidence lines per entry; inventory warnings and UI/CLI gaps are carried over). You still verify each item and write the "why" and "fix".

## Using the scanner in CI
```
python3 scripts/scan_gaps.py . --write-baseline .gapfinder-baseline.json   # once: accept today's leads
python3 scripts/scan_gaps.py . --baseline .gapfinder-baseline.json --fail-on high   # on every PR
python3 scripts/scan_gaps.py . --sarif > gap-finder.sarif                  # optional: code-scanning upload
```
Commit the baseline file. JSON output carries `schema_version` (currently 2).

## Known limitations
- Regex-based extraction: dynamic routes, routes registered from config, decorators on unusual owner names, and unsupported frameworks are missed. Absence from the inventory is not proof of absence in the app.
- Prefix resolution handles common patterns (same-file and one-hop imports, nested Rails/Laravel/Phoenix/Ktor blocks); axum `.nest`, Rails `member`/`collection` blocks, and Laravel controller-group prefixes are not followed.
- Unsupported route frameworks (e.g. hapi, Sanic, Starlette, Symfony, Micronaut, warp) are detected from manifests or import statements and produce a warning instead of results.
- Only the root `.gitignore` is read (not nested ones). Patterns are approximated with `fnmatch`.
- The orphan check matches file names against identifiers; dynamic imports, plugin loaders, and codegen cause false positives. It is low confidence.
- No network: dependency freshness and known-vulnerability checks are not performed (use `npm audit`, `pip-audit`, etc. when a network is available).
- Files over 800 KB are skipped.

## Extending
- **New secret format**: append `(regex, "label")` to `PROVIDER_SECRETS` in `scan_gaps.py`; add a test in `tests/test_scripts.py`.
- **New route framework**: add a regex and an `extract_file` branch in `inventory.py` (use `ctx.add_route`, and `ctx.mounts` / `ctx.own_prefix` for prefixes); add a fixture-style test.
- **New category**: add it to `CATEGORIES` (severity + description) and emit with `em("category", pos, "detail")`.
- Run the suite from the skill folder: `python3 -m unittest discover -s tests`. It also checks that docs and the reference index stay consistent and that the scanner is clean on its own folder.

## audit_deps.py (optional)
`python3 scripts/audit_deps.py <project-dir> [--timeout N] [--json]` runs `npm audit`, `pip-audit`, `cargo audit`, or `bundle-audit` when the lockfile exists and the tool is installed. It needs network access to advisory databases. Every ecosystem is reported as CLEAN, VULNERABILITIES REPORTED, or NOT CHECKED with a reason. Report NOT CHECKED as "dependency vulnerabilities were not checked", never as clean.

## Detection fallbacks and prefix resolution
- Frameworks are detected from manifests first, then from import statements, so a missing or unusual manifest still triggers the unsupported-framework WARNING.
- When there are 5+ source files, no framework, and no routes, the inventory prints a general "0 routes" warning. Ignore it for libraries, CLIs, and frontend-only projects.
- axum `.nest("/p", ...)` and actix `web::scope("/p")` prefixes are resolved when the prefix is a string literal. A non-literal prefix produces a WARNING listing the files; treat those route paths as unverified.

## Requirements
Python 3.8 or newer. Use `python3`; plain `python` does not exist on many systems.
