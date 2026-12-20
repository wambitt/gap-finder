# Dependencies and supply-chain gaps

Run `python3 scripts/audit_deps.py <project>` for known vulnerabilities. It needs the audit tools and network access, and prints NOT CHECKED when it cannot run. Never read a missing result as "clean".

## Inventory and hygiene
- Lockfile committed and respected in CI (`npm ci`, `pip install --require-hashes`, `cargo --locked`), not regenerated on every build
- Automated update PRs (Dependabot/Renovate) and vulnerability alerts turned on, with an owner who reads them
- Abandoned, deprecated, or very old pinned packages; last release or maintainer activity checked for critical ones
- Duplicated libraries doing the same job (two HTTP clients, two date libraries)
- Unused dependencies; dev dependencies shipped in production images or bundles
- Overly broad version ranges (`*`, `latest`) for critical packages; transitive overrides documented
- Runtime and language versions pinned and documented (`.nvmrc`, `.python-version`, `engines`, `rust-toolchain`)

## Supply-chain risk
- Install and postinstall scripts reviewed for unfamiliar packages; typosquat-prone names checked
- Dependencies pulled from git URLs, tarballs, or private registries without integrity hashes
- CI and build tooling pinned: GitHub Actions by commit SHA, Docker base images by digest
- Build is reproducible enough to detect tampering; artifacts signed or checksummed where users download them
- Secrets not exposed to dependency install steps or to pull-request builds from forks
- Vendored code has its origin, version, and license noted

## Legal and governance
- License compatibility across dependencies and a project license file; third-party notices shipped where required
- SBOM or at least a dependency inventory for regulated or enterprise customers
- A documented process for emergency upgrades (a critical CVE in a core dependency)
