# Mobile and desktop app gaps

## Mobile
- Runtime permission requests with rationale and graceful denial
- Offline mode, sync conflict handling, retry queue
- Deep links/universal links; share targets
- Push notifications: opt-in flow, channels/categories, token refresh
- Background tasks and battery/data impact
- App lifecycle: save state on background/kill, restore
- Screen sizes, orientation, notches/safe areas, tablets
- Crash reporting and analytics (with consent)
- Store requirements: privacy labels, screenshots, age rating, review notes, account deletion in-app
- Biometric/secure storage for credentials
- In-app update prompts; minimum supported OS versions

## Desktop
- Auto-update and signed/notarized installers
- Settings persisted in the right OS location
- Single-instance handling, file associations, drag-and-drop, native menus, shortcuts
- Crash logs and a way to send them
- Secure IPC; disable node integration in untrusted content (Electron)
- Uninstall cleanup; multi-monitor and HiDPI support
