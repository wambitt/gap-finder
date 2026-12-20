# Audit lenses

Checklists find known gaps. Lenses find the ones nobody wrote a checklist for. Pick 3-5 that suit the project and walk the code through each. For every lens, write the question down, then look for the answer in the code.

## 1. First-run user
Pretend you just installed or signed up. What do you see with zero data? Is there a path from "empty" to "useful"? Sample data, onboarding, an obvious first action, a working default config?

## 2. Day-30 power user
Same user a month later with 10x the data and habits formed. What do they now wish for? Search, filters, bulk edit, shortcuts, export, saved views, archive, reports?

## 3. The failure walk
Follow one core action (checkout, upload, post, deploy) and at EVERY step ask "what if this fails or is slow?" Is the failure visible, recoverable, and non-destructive?

## 4. The 3 a.m. on-call
Production is broken. Can someone find out what happened (logs, IDs, metrics), stop the bleeding (flag, kill switch, rollback), and fix data safely (admin tools, scripts)?

## 5. The new maintainer
A stranger clones the repo. Can they run, test, and change it in under an hour? Where would they get stuck: setup, undocumented env vars, tribal knowledge, missing tests?

## 6. The attacker
What is the cheapest thing a malicious user could do? Guess IDs, spam endpoints, upload a nasty file, inject markup, abuse free tiers, scrape everything, replay requests?

## 7. The careless user
Someone who double-clicks, pastes weird input, closes the tab mid-save, uses the back button, or deletes the wrong thing. What protects them?

## 8. The excluded user
Keyboard-only, screen reader, slow connection, old phone, small screen, non-native speaker, color-blind, different timezone, large or tiny dataset. Who can't use this?

## 9. The admin / support person
A customer writes in: "it's broken". Can support look up the account, see what happened, fix or refund, and leave an audit trail without a developer?

## 10. The auditor / regulator
Where is personal data stored, who can see it, how long is it kept, can it be deleted, and is there a record of access? Can you prove it?

## 11. The scale jump
10x users, 100x data, 1000x requests. What falls over first: queries, memory, rate limits, single points of failure, manual processes, costs?

## 12. The competitor comparison
Name 2-3 similar products. What do users of those expect that this lacks? (If web search is available, look at their feature pages; otherwise use domain knowledge and say so.) See `feature-ideas-by-domain.md`.

## 13. The upgrade path
A year from now: how do you ship a breaking change, migrate data, deprecate an endpoint, or rotate a secret without downtime or angry users?

## 14. The pre-mortem
"It's six months later and this project failed. Why?" List the three most plausible causes, then check whether the code has any defense against each.

## 15. The money lens
Where does this cost money per user or per request (APIs, storage, compute, email, LLM tokens)? Is there a cap, alert, or quota before it becomes a surprise bill?

## 16. The data-out lens
If the user or company wanted to leave, could they take their data? If a bug corrupted data, could you restore it?
