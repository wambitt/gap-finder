# Signals of unfinished work

Search for these, then read context. The scanner script covers many automatically.

## Markers and placeholders
- `TODO`, `FIXME`, `HACK`, `XXX`, `TBD`, `WIP`, `temporary`, `for now`, `quick fix`
- Placeholder text: "Lorem ipsum", "example.com", "foo/bar", "changeme", "your-api-key-here", "coming soon"
- Hardcoded sample data in production paths

## Stubs
- Python: `pass`-only functions, `raise NotImplementedError`, `...` bodies
- JS/TS: `throw new Error("not implemented")`, empty function bodies, `return null` placeholders
- Rust/Go/Java: `todo!()`, `unimplemented!()`, `panic("not implemented")`, empty interface implementations
- Handlers that only `console.log`/`print`

## Disconnected pieces
- Routes/pages not linked from anywhere; links (`href="#"`) and buttons with empty handlers
- Functions, components, endpoints, or models defined but never referenced
- Config keys or env vars read but never defined/documented, or defined but never read
- Feature flags always on/off; dead branches
- Frontend calling endpoints that don't exist (or vice versa)
- Database columns/models never used; migrations without matching code
- Event emitted with no listener; listener for an event never emitted

## Quality debt flags
- Commented-out code blocks; disabled/skipped tests (`skip`, `xit`, `@Ignore`, `t.Skip`)
- `console.log`/`print` debugging left behind; `debugger` statements
- Swallowed exceptions; `catch {}` blocks; `except: pass`
- Very large files/functions with no tests; copy-pasted blocks
- Names or docs referencing features that no longer exist (README/code mismatch)
- Version numbers or dates stuck at initial values; empty CHANGELOG

## Git hints (if history available)
- Branches/PRs unmerged with substantial work
- Files recently added but never modified or tested
- Reverted commits hinting at abandoned approaches
