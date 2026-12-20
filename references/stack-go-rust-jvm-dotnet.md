# Stack notes: Go, Rust, Java/Kotlin, C#/.NET

## Go
- Errors wrapped with context and checked (`errcheck`); contexts with timeouts/cancellation passed through; graceful shutdown with `http.Server.Shutdown`
- `go vet`, `staticcheck`/`golangci-lint`; race detector in tests (`-race`); table-driven tests; benchmarks for hot paths
- HTTP server timeouts set (Read/Write/Idle); request body limits; goroutine leak checks; DB pool config
- Modules tidy; `go.sum` committed; build tags/versions embedded

## Rust
- No `unwrap()`/`expect()` in non-test paths without justification; error types (thiserror/anyhow) with context
- `clippy` and `rustfmt` in CI; `cargo audit`/`cargo deny`; feature flags documented; MSRV stated
- Async runtime configured (timeouts, cancellation safety); logging via `tracing`; unsafe blocks documented and minimized
- Tests: unit, integration, doc tests, property tests (proptest)

## Java / Kotlin (Spring etc.)
- Bean validation on DTOs; global exception handler (`@ControllerAdvice`); security config (method security, CSRF, CORS)
- Actuator health/metrics; config profiles; Flyway/Liquibase migrations; connection pool tuning
- Transaction boundaries; N+1 (JPA fetch strategies); pagination in repositories
- Unit + slice + integration tests (Testcontainers); static analysis (SpotBugs, detekt); dependency check

## C# / .NET
- Model validation attributes/FluentValidation; global exception middleware (ProblemDetails); authorization policies
- Options pattern with validation; secrets via user-secrets/Key Vault; EF Core migrations, `AsNoTracking`, N+1 includes
- Health checks, logging (Serilog), OpenTelemetry; HttpClient via factory with Polly retries
- xUnit/NUnit tests; analyzers/nullable reference types enabled; NuGet audit
