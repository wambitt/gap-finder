# API design gaps

## Contract
- OpenAPI/Swagger, GraphQL schema docs, or equivalent; examples for each endpoint
- Consistent naming, HTTP verbs, status codes
- Versioning strategy (path/header) and deprecation policy
- Consistent error format with codes, messages, request IDs
- Idempotency keys on POST for payments/creates
- Request/response validation against a schema

## Behavior
- Pagination (cursor preferred), filtering, sorting, field selection
- Rate limiting with clear headers (Retry-After, X-RateLimit-*)
- Authentication and scopes; API keys management (create/rotate/revoke)
- Conditional requests/ETags and caching headers where useful
- Bulk operations, partial updates (PATCH), batch endpoints
- Long-running operations: async job + status endpoint or webhook
- Timeouts and payload size limits
- CORS configuration

## Webhooks (sending)
- Signing, retries with backoff, delivery logs, replay, endpoint management
## Webhooks (receiving)
- Signature verification, idempotent handling, quick 2xx then async processing

## Developer experience
- Health/readiness endpoints; status page
- SDKs or snippets, Postman/Insomnia collection, sandbox environment
- Changelog and migration guides
- Request logging with correlation IDs
