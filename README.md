# gap-finder

A [Claude skill](https://code.claude.com/docs/en/skills) that finds what your project is **missing**, not what is broken.

A normal code review reads what is written. gap-finder looks for what should be there and isn't: features with no counterpart (create without delete, login without password reset), unhandled error and edge cases, missing validation, auth, tests, docs and config, and work that was started and never finished. It returns a short, prioritized list where every gap cites evidence (a file and line, or exactly what was searched for and not found).

It also works on a **live URL**, on the content of a **business website** ("what pages am I missing?"), and on **draft manuscripts** ("what is this paper not engaging with?").

## What you get

- **A guided audit workflow** (`SKILL.md`): pick a depth (Quick, Standard, Deep, Focused, Roadmap), understand the project's purpose and stage, collect evidence of unfinished work, compare against expectations, verify before claiming, prioritize, report.
- **Offline scanners** (Python 3.8+, standard library only):
  - `inventory.py` extracts routes, models, CLI commands, jobs, and UI files for about two dozen frameworks, then checks missing counterparts and spec drift (OpenAPI, GraphQL, `.proto`).
  - `scan_gaps.py` finds secrets, stubs, swallowed errors, TODO markers, skipped tests, dead handlers, undocumented env vars, and missing standard files. It supports JSON, Markdown, and SARIF output, plus `--fail-on` and baselines for CI.
  - `audit_deps.py` (optional) runs `npm audit`, `pip-audit`, `cargo audit`, or `bundle-audit` when installed. It says **NOT CHECKED** when it cannot run; it never reports "clean" for a check that did not happen.
  - `make_report.py` drafts a report skeleton with every item marked UNVERIFIED.
- **65 reference files** that load only when relevant: security, auth, privacy, accessibility, performance, data, APIs, jobs, payments, multi-tenancy, mobile, games, IoT, smart contracts, LLM apps, skills and prompts, website content gaps, research manuscripts, five stack notes, and more.
- **Report templates** for reports, GitHub-style issues, and checklists.

## Principles it follows

- **Leads are not findings.** Scanner output is checked against the code before it is reported.
- **Evidence over speculation.** Unconfirmed gaps are labeled unconfirmed.
- **Fit the stage.** A weekend CLI doesn't need rate limiting; a public API does.
- **Secrets are never printed.** Reports cite file, line, and kind, and recommend rotation.
- **Nothing specific from memory.** No invented CVE numbers, package versions, line numbers, or paper titles.
- **Honest numbers.** A coverage score says what it is measured against.
- **Audit, don't build.** It reports by default and changes things only when asked.

## Install

**Claude Code.** The folder is the skill, so clone this repo straight into your skills directory:

```bash
# available in every project
git clone https://github.com/wambitt/gap-finder.git ~/.claude/skills/gap-finder

# or for one repository only (commit it to share with your team)
git clone https://github.com/wambitt/gap-finder.git .claude/skills/gap-finder
```

Skills added under these folders are picked up in the current session. Check the [Claude Code skills docs](https://code.claude.com/docs/en/skills) for current details.

**Claude.ai and the Claude apps.** Download `gap-finder.skill` (a zip of this folder) from the releases page and upload it where Claude lets you add skills. Menu names change, so see Anthropic's current skills documentation for the exact path.

The scanners need `python3` (3.8 or newer) and a shell. Without a shell, the skill falls back to reading and searching the code by hand.

## Use it

Just ask. Examples that trigger the skill:

- "What's missing from this app before I launch it?"
- "Do a gap analysis on this repo, focused on auth and tests."
- "What features should my v1 have that I haven't built?"
- "Is this ready to ship?"
- "What pages is my website missing?" (paste your page list if Claude can't fetch the site)
- "What gaps are there in the discussion section of this draft?"

You can also run the scripts yourself:

```bash
python3 scripts/inventory.py path/to/project
python3 scripts/scan_gaps.py path/to/project --min-severity medium
python3 scripts/scan_gaps.py path/to/project --sarif > gaps.sarif
python3 scripts/scan_gaps.py path/to/project --fail-on high --baseline .gapfinder-baseline.json   # CI gate
python3 scripts/audit_deps.py path/to/project
```

Suppress confirmed noise with `gapfinder: ignore` comments or a `.gapfinderignore` file. Full flags and limits are in `references/script-reference.md`.

## Limits

- The scanners are **regex-based and offline**. They miss dynamic or config-driven routes and unsupported frameworks (hapi, Sanic, Starlette, Symfony, Micronaut, and others). Those produce an inventory **WARNING** instead of a falsely empty result.
- Route prefixes are resolved for common mount styles. Rust `.nest` and `web::scope` are resolved when the prefix is a string literal; deeply nested or computed prefixes produce a warning.
- Files over 800 KB are skipped, and only the root `.gitignore` is read.
- Dependency vulnerability checks need the audit tools and network access.
- A live-site audit only sees what a visitor sees; it can't judge backend logic.
- Website content gaps are based on *likely* searches built from the business description, not measured demand. Confirm them in Search Console or a keyword tool.

## Repository layout

```
SKILL.md          entry point (frontmatter + workflow)
references/       focused checklists, loaded on demand
scripts/          inventory.py, scan_gaps.py, audit_deps.py, make_report.py
assets/           report, issue, and checklist templates
tests/            unit tests (python3 -m unittest discover -s tests)
.github/          CI: tests on Python 3.8, 3.10, 3.12
```

## Contributing

Issues and pull requests are welcome.

1. Run `python3 -m unittest discover -s tests` before opening a PR. The tests also check that every reference file is listed in the `SKILL.md` index, that every documented flag exists, and that the scanner reports nothing on this repo.
2. To add a reference: create `references/<name>.md`, add it to the index in `SKILL.md`, and add a row to `references/project-types.md` if it matches a project shape.
3. To add framework support: extend `inventory.py`, add a fixture-based test, and update the limits in `references/script-reference.md`.
4. Keep `SKILL.md` lean. Put detail in references.
5. The `evals/` folder is optional; its test skips when absent.

## Acknowledgments

Some of the method (asking for a focus before a broad scan, anchoring every finding in evidence, declaring areas with no findings, never inventing specifics, and labeling "likely" versus "measured" data) was inspired by two other gap-finding skills: the manuscript gap-finder in scriptorium and a website-gap-finder skill. No text was copied from either.

## License

[MIT](LICENSE)
