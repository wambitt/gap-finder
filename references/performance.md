# Performance gaps

## Backend
- N+1 queries, missing indexes, unbounded queries (no LIMIT), SELECT *
- Synchronous work in request path that should be a background job
- No caching for expensive or repeated reads
- Large payloads without compression or pagination
- Connection pooling; resource limits
- Load testing or at least a known capacity estimate

## Frontend
- Bundle size, code splitting, tree shaking, lazy routes
- Image optimization (modern formats, responsive sizes, lazy loading)
- Render-blocking scripts/styles; font loading strategy
- Excessive re-renders, unvirtualized long lists
- Core Web Vitals measured (LCP, CLS, INP)
- CDN and cache headers for static assets

## General
- Performance budget or monitoring
- Profiling done on hot paths
- Memory leaks: listeners, timers, caches that grow forever
- Startup time for CLI/serverless (cold starts)
