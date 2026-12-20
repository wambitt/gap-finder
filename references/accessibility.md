# Accessibility gaps (WCAG-oriented)

## Perceivable
- Alt text on meaningful images (empty alt on decorative)
- Captions/transcripts for audio and video
- Color contrast >= 4.5:1 for text (3:1 large); info not conveyed by color alone
- Text resizable to 200% without breakage; no fixed tiny fonts
- Content reflows at narrow widths (no horizontal scroll at 320px)

## Operable
- Everything usable by keyboard; logical tab order; visible focus indicator
- No keyboard traps; skip-to-content link
- Touch targets at least ~44px
- No time limits without extension; pause/stop for moving content
- Avoid flashing content; honor prefers-reduced-motion
- Gestures/drag have simple alternatives

## Understandable
- `lang` attribute set; clear labels and instructions
- Form fields have associated labels; errors identified in text and linked to fields
- Consistent navigation and naming
- Confirmations for legal/financial actions

## Robust
- Semantic HTML (headings in order, landmarks, lists, buttons vs divs)
- ARIA only where needed, used correctly; live regions for dynamic updates
- Modals manage focus and trap it; return focus on close
- Custom widgets (tabs, menus, comboboxes) follow ARIA patterns
- Tested with a screen reader and automated tools (axe, Lighthouse)

## Non-web
- Native platform accessibility APIs (labels, traits, dynamic type, VoiceOver/TalkBack)
- Games: remappable controls, subtitles, colorblind modes, difficulty options
