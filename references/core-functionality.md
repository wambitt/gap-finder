# Core functionality gaps

For each entity or feature the app has, ask these questions.

## Lifecycle (per entity)
- Create, read, update, delete, list, restore (soft delete / trash)?
- Duplicate/clone, archive, bulk actions, reorder?
- Status/state transitions defined, with illegal transitions blocked?
- Ownership and sharing: who owns it, can it be transferred or shared?
- History: created/updated timestamps, who changed it, audit trail, versioning?

## Lists and discovery
- Pagination or infinite scroll, with stable ordering?
- Search (including typos, partial match), filter, sort, saved views?
- Empty-state and "no results" state with a next action?
- Counts, totals, summaries where users would expect them?

## User account lifecycle
- Sign up, email verification, login, logout, remember me
- Password reset, change password, change email, 2FA/MFA
- Profile editing, avatar, preferences, notification settings
- Account deletion and data export
- Roles/permissions, invite/remove team members, org switching
- Session management: view/revoke devices, expiry

## Input and forms
- Required vs optional clearly marked; inline validation; helpful messages
- Draft saving / unsaved-changes warning
- File upload: progress, size/type limits, retry, preview, removal
- Autosave, undo/redo, copy/paste, drag-and-drop where natural
- Defaults and sensible prefill

## Feedback and state
- Loading, success, error, empty, offline, and partial-failure states
- Confirmation before destructive actions
- Toasts/notifications for async completion
- Progress indicators for long operations; ability to cancel

## Integration and movement of data
- Import/export (CSV, JSON, PDF), backup/restore
- Webhooks, API access, integrations users would expect
- Email/SMS notifications with unsubscribe and preferences
- Sharing links, embeds, print views

## Settings and control
- User-level settings persisted; sensible reset-to-default
- Admin-level settings, feature flags, maintenance mode
- Timezone, locale, units, theme (dark mode) where relevant

## Product completeness
- Onboarding / first-run experience, sample data, tooltips
- Help, feedback, contact, changelog
- Legal pages: terms, privacy, cookie notice (if applicable)
- Analytics or usage insight (respecting privacy)
