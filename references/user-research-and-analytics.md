# Analytics and feedback loops

## Measurement
- Key events tracked (signup, activation, core action, conversion, churn) with a documented event schema and owners
- Success metric defined for each major feature, and a baseline before launch
- Funnels and retention visible; error rates tied to user impact, not just server counts
- Data quality: duplicate events, missing identifiers, bot traffic, and time-zone handling checked

## Privacy and consent
- Consent-respecting analytics (opt-in where the law requires it); no PII in event payloads; retention limits
- Ad-blocker resilience only where the metric truly matters, and never by bypassing consent
- Session replay and heatmaps only with clear privacy handling and masking of sensitive fields
- Analytics tools listed in the privacy policy

## Feedback loops
- In-app feedback widget, NPS/CSAT prompts at sensible moments, and a visible support link
- Feedback triage: who reads it, how it is tagged, and how users hear back
- Public roadmap or changelog; feature-request channel; release announcements
- User research cadence: interviews, usability tests, and a way to recruit participants

## Experimentation
- A/B testing or staged rollouts for risky UX changes, with guardrail metrics and a stop rule
- Sample size and duration decided before the test starts; results recorded either way
- Admin or team dashboard for the metrics that drive decisions
