# Prioritizing gaps

Score each gap 1-3 on three factors.

- **Impact** (what happens if it stays missing): 3 = data loss, security breach, legal exposure, or core flow broken; 2 = frequent user pain, support burden, or blocks growth; 1 = polish or minor inconvenience.
- **Likelihood** (how soon someone hits it): 3 = will happen in normal use or immediately on launch; 2 = plausible within months or at moderate scale; 1 = rare or only at large scale.
- **Effort** (cost to fix): 1 = under an hour or a small change; 2 = a day or two; 3 = a week or more / architectural.

**Priority score = Impact x Likelihood**, then break ties by lower effort first.

| Score | Label |
|---|---|
| 7-9 | Critical |
| 4-6 | Important |
| 1-3 | Nice to have |

## Adjustments
- Anything involving secrets in code, missing authorization, or irrecoverable data loss is Critical regardless of score.
- Raise priority for gaps that block other work (e.g. no tests blocks safe refactoring).
- Lower priority for gaps that don't fit the project's stage or purpose.
- Group related gaps into one item (e.g. "no input validation" across 6 endpoints is one gap with 6 locations).

## Quick wins
Flag gaps with Impact >= 2 and Effort = 1 as **Quick wins**; list them separately so the user can knock them out fast.
