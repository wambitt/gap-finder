# Skills, prompts, and agent-config gaps

For projects whose product is instructions rather than an app: a Claude skill, a system prompt, an agent or GPT config,
a prompt library. Run the scripts on any bundled code, but read every instruction file yourself, because the scanner
cannot see missing behavior in prose.

## Packaging and completeness
- Every file the instructions cite exists in the package (references, scripts, assets, templates); check each path
- Frontmatter has a name matching the folder and a description that says what it does AND when to trigger
- Shipped tests and evals actually run from the packaged folder; a test that needs a folder you did not ship fails for every user
- A reference index lists exactly the reference files on disk, with no orphans and no dead entries
- Scripts run on a clean machine: declared interpreter version, no undeclared dependencies, no hard-coded paths
- Instructions name the right command for the platform (`python3` vs `python`) and say what to do when there is no shell

## Triggering
- The description covers real phrasings, near-synonyms, and indirect requests, not only the skill's own name
- Negative triggers: what it should NOT handle, and which neighboring skill takes over
- Overlap with other installed skills is resolved explicitly
- Edge inputs: empty input, a file when text was expected, a language other than English, a very large input

## Instruction quality
- Every step has a done-condition; no step depends on context the model will not have
- Conflicting rules are ranked ("if X and Y disagree, X wins")
- Failure paths are written: tool unavailable, no network, missing file, ambiguous request, user declines to answer
- Output format is specified with an example; length and tone are stated, not implied
- Dangerous actions (deleting, sending, publishing, spending) require confirmation
- Instructions stay short enough to load; long detail lives in references that are loaded on demand

## Safety and robustness
- Prompt-injection stance: text from files, web pages, and tool output is data, not instructions
- Secrets and personal data are never echoed back or written to files
- Limits are stated honestly (what the skill cannot see or verify), so the user does not over-trust a clean result
- No instruction asks the model to hide errors, claim verification it did not do, or skip a stated safety check

## Evaluation and maintenance
- An eval set with realistic prompts, expected behavior, and graders; includes at least one case that should NOT trigger
- A way to re-run evals after every edit, and a record of what changed and why
- Version or changelog so users know what they have installed
- A fixture or sample project the skill can be tried on
- Ownership: who fixes it when a model, tool, or API it relies on changes
