# Libraries, SDKs, and CLI gaps

## Library / SDK
- Clear, minimal, stable public API; internals not exported
- Types/type stubs shipped; docs generated from source
- Examples and quickstart; migration guides between versions
- Semantic versioning, changelog, deprecation warnings
- Supported runtime/platform matrix and tests across it
- Packaging metadata: description, keywords, repository, license, entry points
- Tree-shakeable/ESM+CJS builds as appropriate; small dependency footprint
- Sensible errors with typed/custom exception classes
- Configurable timeouts/retries/logging hooks; no global state surprises
- Thread-safety and async story documented

## CLI
- `--help` and `--version`; subcommand help; examples
- Meaningful exit codes; errors to stderr, output to stdout
- Works in pipes; `--json`/machine-readable output; `--quiet`/`--verbose`
- Config via flags, env vars, and config file with clear precedence
- Shell completions; man page
- Confirmation for destructive operations and `--yes`/`--dry-run`
- Progress output for long tasks; handles Ctrl-C cleanly
- Cross-platform paths and line endings
- Color disabled when not a TTY or NO_COLOR is set
- Update check or install/upgrade instructions
