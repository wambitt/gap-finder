# Report templates

Keep reports scannable. Lead with the summary and biggest risks.

## Standard report

Use `assets/report-template.md` (the single source of truth for the standard layout). Fill it in order:
summary, Critical, Important, Nice to have, Quick wins, Also noticed, Not checked, next steps.
`scripts/make_report.py` can pre-fill a draft from the scanner and inventory output; every pre-filled
entry is UNVERIFIED until you have read the code.

**Never include secret values** in a report. Cite file, line, and type ("Stripe live key in `.env:1`") and
recommend rotation.

## Deep audit scorecard

Add a table after the summary, rating each relevant category:

| Category | Status | Top gap |
|---|---|---|
| Core functionality | Solid / Partial / Thin / Absent | ... |
| Error handling | ... | ... |
| Security | ... | ... |
| Testing | ... | ... |
| Docs | ... | ... |
| Operations | ... | ... |

Only include categories you actually examined. Use "Not assessed" rather than guessing.

## Roadmap format

Reframe gaps as a sequenced plan:

1. **Now (before anyone else uses it)**: critical gaps and quick wins
2. **Next (before launch / v1)**: important gaps, grouped into themes
3. **Later (post-launch)**: nice-to-haves and scaling concerns

For each item give a rough size (S/M/L) and dependencies ("needs X first").

## Focused report

When the user asked about one area, skip the scorecard and list gaps for that area only, with a short "what good looks like" paragraph at the top.

## Checklist output (when asked for a to-do list)

Output a Markdown checklist grouped by priority, one line each, with file hints:
- [ ] Add server-side validation to POST /orders (routes/orders.js)

## If the user shared only a snippet

Give 5-8 gaps: missing cases, error handling, input checks, tests. Say what you couldn't assess without seeing the rest of the project.
