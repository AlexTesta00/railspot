# ADR-0005: Versioning and release process

- Status: Accepted (rules approved in the master development brief)
- Date: 2026-11-28

## Context

The first version must be exactly `0.0.1`, tagged `0.0.1` without a `v` prefix. Releases happen in
a weekly window, are generated from Conventional Commits, and never publish packages. semantic-release
cannot produce `0.0.1` as its first automatic release (it always starts at `1.0.0`).

## Decision

- **Tags are the only source of released versions.** Manifest versions (`0.0.0` in `pyproject.toml`,
  `0.0.0-development` in `package.json`) are placeholders, never bumped by hand. Build metadata such
  as the version reported by `/health` is injected at build time (`RAILSPOT_RELEASE_VERSION`).
- **Bootstrap**: after every quality gate passes, the validated commit on main is tagged by hand
  with an annotated tag `0.0.1`, pushed, and a GitHub Release is created for it. From then on
  semantic-release finds `0.0.1` and computes the next versions. An existing tag is never recreated
  or moved; if earlier versions had existed, the bootstrap would have stopped for a migration plan.
- **SemVer rules** (standard, unchanged during 0.x unless the Project Owner approves otherwise):
  `fix` and `perf` → patch, `feat` → minor, `BREAKING CHANGE` → major. From 0.0.1: a fix gives
  0.0.2, a feature 0.1.0, a breaking change 1.0.0. Renovate's production-dependency updates use
  `fix(deps)` and therefore produce patch releases.
- **semantic-release configuration** (`release.config.mjs`): branch `main`, tag format
  `${version}`, plugins `commit-analyzer` and `release-notes-generator` (preset
  `conventionalcommits`) and `github`. No npm or PyPI plugin, no changelog commit, no push to main,
  so it is compatible with branch protection.
- **Weekly window**: `release.yml` runs every Sunday at 18:17 Europe/Rome through the native
  `timezone` field of the schedule (daylight saving time handled by GitHub), and on manual dispatch
  for hotfixes. It runs only on main, reuses the CI workflow (including macOS and Windows checks)
  on the commit being released, serializes runs, and gives write permissions to the release job
  only. When nothing justifies a release, none is created.
- **Chaining deployments**: a tag or release created with `GITHUB_TOKEN` does not trigger other
  workflows (only `workflow_dispatch` and `repository_dispatch` are exempt). Deployment jobs will be
  added to `release.yml` after the release job, using its `published` and `version` outputs, rather
  than listening for release events.

## Consequences

- Sprint numbers and versions are unrelated; a sprint may produce several releases or none.
- The release notes depend on commit quality, which commitlint enforces locally and in CI.
- Tag protection (no deletion or update of tags) depends on the repository plan; see the sprint
  report for its status.

## Alternatives considered

- Manual versioning in manifests: drifts from tags and adds noise to every pull request.
- `@semantic-release/git` and `@semantic-release/changelog`: they push commits to main, which
  conflicts with branch protection; release notes live in GitHub Releases instead.
- Two UTC cron entries with a daylight-saving guard: unnecessary now that schedules accept an IANA
  time zone.
