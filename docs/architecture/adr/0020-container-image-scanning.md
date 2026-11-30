# ADR-0020: Container image scanning

- Status: Accepted (technical rules adopted by the coding agent under D-0066, to be reviewed in the
  architectural supervision)
- Date: 2026-11-30

## Context

OSV-Scanner checks both lockfiles on every pull request (ADR-0007), but the images also carry the
packages of their base images (Debian for the API, Alpine for the web server) and the Python
interpreter. Before RailSpot runs anywhere reachable, its images must be checked too. The first
scan, on 2026-11-30, found critical and high vulnerabilities in the web image (NGINX 1.30.6, zlib,
musl and OpenSSL) that later packages fix.

## Decision

- **Scanner.** Grype (Anchore, Apache-2.0), run from its official image pinned by digest, scans
  the API and web images built from the commit under test, exported as archives, on every pull
  request, on `main`, every week and on demand (`security.yml`).
- **Gate.** The job fails on vulnerabilities of high or critical severity that have a fix
  (`--only-fixed --fail-on high`): they are removed by rebuilding on an updated base image, by
  upgrading the package in the image, or by updating the dependency. Vulnerabilities without a fix,
  and lower severities, are listed in the job's output without failing it.
- **Exceptions.** They go in `.grype.yaml`, each with a reason that states why and until when.
  Grype does not expire a rule by itself, so the weekly triage removes the rules past their date.
  There is none today.
- **Scope.** The database image (`postgis/postgis`) is not built by RailSpot and is not gated: it
  is pinned by digest and updated like the other images.

## Consequences

- A newly published advisory can turn the weekly run red without any change in the repository; a
  rebuild on updated bases fixes it, and Renovate, once installed, proposes those updates.
- The web image moved to the official NGINX 1.30.8 image run as its unprivileged user, with zlib
  upgraded until the base image includes the fix (D-0068).

## Alternatives considered

- **Trivy**: widely used, but its GitHub Actions and a release were compromised in March 2026
  (GHSA-69fq-xp46-6x23, CVE-2026-33634); Grype covers the same need.
- **OSV-Scanner in image mode**: already trusted for the lockfiles, but its documentation describes
  no filter for vulnerabilities with a fix or for severity, so advisories that Debian has not fixed
  would fail every run.
- **Docker Scout or a hosted scanner**: they need an account with a third party.
