# ADR-0007: Dependency and supply-chain policy

- Status: Accepted (reversible; adopted by the coding agent and documented). The vulnerability
  exceptions listed below are Proposed until the Project Owner acknowledges them. The statements
  about unavailable GitHub-native security features are superseded by
  [ADR-0008](0008-public-repository-visibility.md).
- Date: 2026-11-28

## Context

RailSpot depends on several hundred open-source packages, container images and CI actions.
Compromised releases are usually detected and removed within hours or days. GitHub's native secret
scanning, dependency review and code scanning are not available for user-owned private repositories
on the current plan.

## Decision

**Pinning and reproducibility**

- One lockfile per ecosystem (`pnpm-lock.yaml`, `uv.lock`), installed with `--frozen-lockfile` and
  `--locked` in CI. Direct dependencies use exact versions.
- GitHub Actions are pinned to full commit SHAs; container images to tag plus digest; tool versions
  used in workflows carry `# renovate:` annotations so that Renovate updates them.

**Admission rules**

- Minimum release age of **3 days** for every dependency: `minimumReleaseAge: 4320` in pnpm (strict
  mode), `exclude-newer = "3 days"` in uv, `minimumReleaseAge: "3 days"` in Renovate. Security
  fixes are exempt in Renovate.
- pnpm `trustPolicy: no-downgrade` fails installs when a package's publishing trust evidence
  weakens; `blockExoticSubdeps` (default) keeps transitive dependencies on the registry.
- Dependency install scripts are denied unless reviewed and listed in `allowBuilds`.
- Packages that download executables at build or install time are rejected when an alternative
  exists (for example `actionlint-py`).

**Updates**

- Renovate (`config:best-practices`) is the only update bot: Monday-morning schedule ahead of the
  Sunday release, weekly lockfile maintenance, coherent groups, majors separated and labelled,
  runtimes grouped across `.nvmrc`, `.python-version` and base images, no automerge. Automerge for
  low-risk updates (for example lockfile maintenance) can be proposed once branch protection and
  test quality have been verified.

**Vulnerability management**

- `security.yml` runs gitleaks over the Git history and OSV-Scanner over both lockfiles on pull
  requests, on main, weekly and on demand.
- A vulnerability is fixed by updating, or by a scoped override when the fix is compatible (for
  example `@hey-api/json-schema-ref-parser>js-yaml` → 4.3.2). When no compatible fix exists, a
  time-boxed exception is recorded in `osv-scanner.toml` with a reason, a removal condition and an
  expiry date; expired exceptions fail the scan again.

Exceptions in force (Proposed, expire 2027-01-31):

| Advisory            | Package and path                                             | Why not fixed now                                                        |
| ------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------ |
| GHSA-3g3m-2fjr-6pw4 | glob 13.0.7 ← js-beautify 2.0.3 ← @vue/test-utils (dev)      | Fix only in glob 14, not accepted by js-beautify; never in the web build |
| GHSA-g3hv-75wg-m249 | minimatch 10.2.6 ← js-beautify 2.0.3 ← @vue/test-utils (dev) | Fix only in minimatch 11; never in the web build, no untrusted patterns  |

## Consequences

- New releases reach the project with a delay of at least three days; urgent security fixes are
  handled through Renovate's vulnerability alerts or by hand.
- Renovate must be installed on the repository as a GitHub App by the Project Owner; the
  configuration file alone does nothing.

## Alternatives considered

- Dependabot: fewer grouping and scheduling options; running both bots would duplicate updates.
- GitHub Advanced Security features: not available on the current plan for private user-owned
  repositories.
- Overriding transitive majors (glob 14, minimatch 11) under js-beautify: hidden coupling with an
  unknown blast radius for development-only exposure.
