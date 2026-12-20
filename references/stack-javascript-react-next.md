# Stack notes: JavaScript / TypeScript, React, Next.js, Vue, Svelte

## Language and build
- TypeScript strict mode (or JSDoc types); `any` and `@ts-ignore` hot spots
- ESLint + Prettier with CI enforcement; import-boundary and hooks rules (`react-hooks/exhaustive-deps`)
- Node/engine version pinned; lockfile committed; scripts: build, test, lint, typecheck

## React / components
- Error boundaries (and Next.js `error.tsx`/`not-found.tsx`/`loading.tsx`)
- Loading, empty, and error states for every fetch; request cancellation on unmount; race protection
- Keys on lists; memoization only where measured; virtualization for long lists
- Controlled forms with validation library (zod/yup) shared with the server
- Accessible components (labels, roles, focus); a design system or consistent component set
- State management proportional (server-state library for fetching, not hand-rolled effects)
- Cleanup of effects, timers, listeners, subscriptions

## Next.js specifics
- Route protection in middleware AND on the server (not only client redirects)
- Server vs client component boundaries; no secrets in client bundles (`NEXT_PUBLIC_*` audit)
- Metadata API per page; `sitemap`/`robots`; image optimization; caching/revalidation strategy explicit
- API routes/Server Actions: validation, auth, rate limiting, CSRF consideration, error format
- Environment variable validation at build/startup; `.env.example`

## Testing
- Component tests (Testing Library), API/mocking (MSW), e2e (Playwright/Cypress) for key journeys
- Accessibility tests (axe); visual regression optional
