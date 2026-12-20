# Stack notes: Node.js backends (Express, Fastify, Koa, NestJS)

- Central error-handling middleware; async errors caught (Express 4 needs wrappers); process-level `unhandledRejection` policy
- Input validation per route (zod/joi/class-validator); response shaping (no leaking internal fields like password hashes)
- Security middleware: helmet, CORS allowlist, rate limiting, body-size limits, cookie flags, CSRF where cookies used
- Auth middleware applied by default (opt-out for public routes), not opt-in per route
- Structured logging (pino/winston) with request IDs; graceful shutdown (close server, DB, queues)
- Database layer: migrations (Prisma/Knex/TypeORM), connection pooling, transaction use, N+1 checks
- Config module that validates env at startup
- Health/readiness endpoints; metrics endpoint; OpenAPI docs
- Background work via queue (BullMQ etc.) rather than in-request timers
- Tests: unit + supertest-style API tests; test DB isolation
- No blocking CPU work on the event loop; streaming for large payloads
