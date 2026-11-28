# ADR-0008: Public repository visibility

- Status: Accepted (decided by the Project Owner)
- Date: 2026-11-28
- Supersedes: the cross-platform cadence of [ADR-0006](0006-ci-and-quality-gates.md) and the
  statements about GitHub-native security features in
  [ADR-0007](0007-dependency-and-supply-chain-policy.md)

## Context

The brief asked for an initially private repository. Right after the first push, GitHub Actions
refused to start any job on the private repository because of the account's billing state (failed
payment or spending limit for private-repository minutes). Standard GitHub-hosted runners are free
for public repositories, and several GitHub security features are free there too.

## Decision

The Project Owner made `AlexTesta00/railspot` **public** on 2026-11-28. As a consequence:

- **Portability checks run on every pull request and every push to main** (and in every release
  run), instead of only before releases: macOS and Windows minutes no longer have a cost.
- **GitHub secret scanning with push protection** and **private vulnerability reporting** are
  enabled (approved by the Project Owner); gitleaks and OSV-Scanner stay in CI because they gate
  pull requests and remain portable to any platform.
- Workflows keep the `pull_request` trigger only, a read-only default token and no secrets in pull
  request jobs; workflows from first-time contributors need maintainer approval (repository
  setting `first_time_contributors`).
- Public visibility is **not a licence**: no open-source licence is granted, all rights stay
  reserved, and the README says so.

## Consequences

- Source code, documentation (including business hypotheses) and the full Git history — commit
  author names and e-mail addresses included — are publicly visible and cannot be made private
  retroactively in practice.
- Branch and tag rulesets are available on the free plan for public repositories.
- Contributions from forks are possible; the review protocol and required checks apply to them.
- CodeQL code scanning and the dependency-review action become available at no cost; adopting them
  is a follow-up decision.

## Alternatives considered

- Keeping the repository private and fixing the billing state: preserves confidentiality, requires
  a payment action by the account owner, and keeps the cost-driven reduced CI cadence.
- Self-hosted runners for the private repository: maintenance and security burden on a personal
  machine.
