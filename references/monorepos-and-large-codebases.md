# Monorepos and large codebases

- Workspace tooling configured (npm/pnpm/yarn workspaces, Nx, Turborepo, Bazel, Cargo workspaces) with cached builds
- Clear package boundaries; dependency direction rules enforced (no circular imports); lint for boundary violations
- Shared config for lint/format/tsconfig; shared tooling versions
- Affected-only CI (build/test only what changed); path-based ownership (CODEOWNERS)
- Versioning/publishing strategy for internal packages (changesets)
- Consistent scripts (`build`, `test`, `lint`) at every package; root README mapping the layout
- Architecture docs: module map, data flow, key decisions
- Dead packages/apps and duplicated utilities; unused exports
- Generated code is reproducible and not hand-edited
- Onboarding: one command bootstraps the dev environment
