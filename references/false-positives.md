# Avoiding false positives

Before reporting a scanner finding or a "missing" item, check:

- **Alternate location**: auth in middleware/decorators; validation in a schema library; CORS/headers in a reverse proxy or framework config; rate limiting at a gateway/CDN; logging via a framework default.
- **Framework provides it**: Django/Rails/Laravel/Next ship CSRF, ORM escaping, auth scaffolding, etc. Verify it's enabled rather than assuming it's absent.
- **Infra handles it**: backups, TLS, WAF, monitoring may live in Terraform, Docker, or the cloud console. Mention "not visible in repo" instead of "missing".
- **Generated/vendored code**: ignore `node_modules`, `vendor`, `dist`, `build`, migrations, generated clients, lockfiles.
- **Scope**: a library doesn't need login; a CLI doesn't need responsive CSS; a prototype doesn't need SOC2.
- **Intentional design**: a TODO may be a deliberate, tracked decision. A skipped test may have a documented reason.
- **Test/example files**: `pass` and `NotImplementedError` are normal in abstract base classes, interfaces, and test doubles.
- **Documented elsewhere**: docs folder, wiki, issue tracker, ADRs.
- **Secret-like strings**: example values, hashes, public keys, and test fixtures are not secrets. Describe as "possible" and let the user confirm.

If still unsure, label the gap **unconfirmed** and say what you checked.

## Scanner-specific noise
- **Tools that contain patterns**: linters, scanners, security tests, and docs legitimately contain strings like `eval(`, `verify=False`, `TODO`, or fake secrets. Check whether the match is code that *runs* or text that *describes*.
- **Test fixtures and examples**: skip hits under `tests/`, `fixtures/`, `examples/`, `docs/`.
- **Orphan/duplicate leads** are the weakest signals: dynamic imports, plugin loaders, framework conventions (file-based routing, auto-discovery), and codegen all hide real usage. Report them only as "worth checking".
- **Inventory heuristics**: route extraction is regex-based. Routes registered dynamically, via config, or in unsupported frameworks will be missed; absence from the inventory is not proof of absence in the app.
- **"No X detected anywhere"** findings (auth, rate limiting, validation) only mean the patterns weren't found. Gateways, middleware packages with unusual names, or infra may supply them.

## Suppressing known false positives (scripts)
Once you've confirmed a lead is noise, suppress it so it doesn't come back:
- **One line**: add `gapfinder: ignore` in a comment on that line.
- **Whole file**: put `gapfinder: ignore-file` in the first 30 lines (used for rule/pattern files and fixtures).
- **Paths or categories**: list globs in a `.gapfinderignore` file at the project root: `legacy/` skips a folder;
  `scripts/seed.py secrets,insecure` skips only those categories for that file.
- A root `.gitignore` is honored automatically (`--no-gitignore` turns that off).
Mention in the report when you added suppressions, so the user knows what was hidden.

## What the scanner already filters (so don't re-add it by hand)
- `raise NotImplementedError` is reported as **low** (abstract/base-class hooks); real stubs (`throw new Error('not implemented')`, Rust `todo!()`, bare `pass` defs) stay higher.
- Code-like text inside **docstrings and comments** is ignored for risky-pattern checks, so `DEBUG = True` in a docs example is not flagged.
- **Minified/generated files** are skipped (but still checked for leaked provider keys).
- Credentials need a plausible *shape*: plain words, camelCase identifiers, URLs, file paths, and private-key header strings without a body are not reported.
- `hashlib.md5(..., usedforsecurity=False)` is not flagged.
Still apply judgment: library code often legitimately uses `eval`/`exec`, and environment variables read by a library may be documented outside the repo.
