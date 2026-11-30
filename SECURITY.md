# Security policy

## Supported versions

RailSpot is pre-release software (0.x). Only the latest release published from `main` receives
security fixes.

## Reporting a vulnerability

Report suspected vulnerabilities **privately** through GitHub's private vulnerability reporting:
[Security → Report a vulnerability](https://github.com/AlexTesta00/railspot/security/advisories/new).
Never disclose them in a public issue, pull request, discussion or commit message.

Please include the affected component and version (tag or commit SHA), the steps to reproduce, the
impact you observed and, if possible, a suggested fix. While investigating, do not access data that
is not yours, do not degrade any running service, and do not run automated scanners against hosted
environments without written permission.

Response times are handled on a best-effort basis during the pre-release phase; formal targets will
be published before the commercial beta.

## How the repository protects itself

- GitHub secret scanning with push protection, plus secret scanning of the whole Git history
  (gitleaks), vulnerability scanning of both lockfiles (OSV-Scanner) and of the container images
  (Grype) on every pull request, on `main` and weekly — see
  [`.github/workflows/security.yml`](.github/workflows/security.yml) and
  [ADR-0020](docs/architecture/adr/0020-container-image-scanning.md).
- Exact dependency versions, a 3-day minimum release age, a no-downgrade trust policy, denied
  install scripts, actions pinned to commit SHAs and images pinned to digests
  ([ADR-0007](docs/architecture/adr/0007-dependency-and-supply-chain-policy.md)).
- Least-privilege CI tokens, no secrets in pull request jobs, write access only for the release job.
- No secrets in the repository: configuration comes from environment variables
  ([`.env.example`](.env.example)).

Known gaps and planned controls are listed in the
[threat model](docs/security/THREAT_MODEL.md).
