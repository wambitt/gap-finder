# Testing and quality gaps

## Tests
- Unit tests for core logic and edge cases
- Integration tests for DB/API boundaries
- End-to-end test for the main user journey
- Failure-path tests (timeouts, bad input, permission denied)
- Regression tests for fixed bugs
- Tests actually run in CI; not skipped/disabled; not flaky
- Test data/fixtures; no dependence on production services
- Coverage tracked (as a signal, not a goal); critical modules covered
- Contract tests for external APIs; snapshot tests used sparingly
- Property/fuzz tests for parsers and security-sensitive code

## Static quality
- Linter and formatter configured and enforced (pre-commit or CI)
- Type checking (TypeScript strict, mypy, etc.)
- Dead code and unused dependency detection
- Complexity hot spots with no tests
- Consistent project structure and naming

## Process
- CI pipeline: build, lint, test, security scan
- Pull request template, code review expectations
- Release process, versioning, changelog
- Pre-release/staging environment
