# Threat model

Threat model of the repository, CI/CD, containers, API and web application, revised in Sprint 2
for the database, the data importers and the first `/api/v1` resources. It is updated whenever a
sprint adds a new asset, data flow or trust boundary — the next major revisions are due with live
data providers (Sprint 7), geolocation and observations (Sprints 8–9), accounts (Sprint 10) and
billing (Sprint 11).

## Assets

| Asset                                                | Why it matters                                               |
| ---------------------------------------------------- | ------------------------------------------------------------ |
| Source code and history                              | Commercial value; integrity of everything built from it      |
| Release tags and artifacts                           | Users and partners trust that a version is what CI validated |
| CI credentials and tokens                            | Write access to the repository and releases                  |
| Railway reference data, timetables and future models | Core value; licence obligations towards data providers       |
| Database credentials                                 | Read and write access to every stored datum                  |
| Future personal data                                 | Accounts, trips, locations, tickets: GDPR obligations        |

## Trust boundaries

1. Developer machines and AI agents → GitHub repository.
2. GitHub repository → GitHub Actions runners (third-party actions, images and packages run here).
3. Public registries (npm, PyPI, Docker Hub, GHCR) → lockfiles, images and CI.
4. Internet → web container (NGINX) → API container.
5. Browser → static application and same-origin API.
6. API and migrate containers → PostgreSQL/PostGIS database.
7. Third-party data files (GTFS, reference files) → importers run by an operator.

## Threats and mitigations

| Threat (STRIDE)                                      | Mitigation in place                                                                                                                                                                                                                                                           | Residual risk / next step                                                                |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Malicious or compromised dependency (T, E)           | Lockfiles, exact versions, 3-day minimum release age, pnpm trust policy, install scripts denied, OSV-Scanner, Renovate review                                                                                                                                                 | Malicious code older than 3 days and not yet reported; add SBOM and licence register     |
| Compromised GitHub Action or CI image (T, E)         | Full commit SHAs and digests, read-only token by default, `persist-credentials: false`                                                                                                                                                                                        | Reviewed Renovate updates remain the control                                             |
| Secret committed to the repository (I)               | No secrets needed today; gitleaks on every pull request and on main; GitHub secret scanning with push protection; `.env` ignored                                                                                                                                              | Push protection covers known token formats only; generic secrets rely on gitleaks        |
| Untrusted pull request abusing CI (E)                | `pull_request` trigger only (no `pull_request_target`), read-only token, no secrets in PR jobs, timeouts; first-time contributors need approval                                                                                                                               | The repository is public: review workflow changes from forks before approving their runs |
| Tampering with released versions (T, R)              | Tags created only by the release job or the documented bootstrap; signed commits (GPG) by the maintainer; release job isolated with minimal permissions                                                                                                                       | Branch and tag rulesets depend on the plan (see the sprint report)                       |
| Cross-site scripting in the web app (T, I)           | Vue escaping, no `v-html`, CSP `script-src 'self'` without inline code, `nosniff`, `frame-ancestors 'none'`                                                                                                                                                                   | Re-assess when user-generated content or third-party maps are added                      |
| Information disclosure by the API (I)                | Interactive docs and raw OpenAPI disabled in production, version string validated; errors are RFC 9457 problem details without stack traces or SQL; database failures answer "the database is unavailable"                                                                    | Rate limiting before public deployment                                                   |
| SQL injection (T, I)                                 | SQLAlchemy Core with bound parameters everywhere; `LIKE` wildcards escaped in name searches; migrations contain constant SQL only                                                                                                                                             | Review raw SQL in every new migration                                                    |
| Malicious or corrupt data files (T, D)               | GTFS archives read without extraction, with size limits per archive and per file; every row validated with the domain rules; the whole file is rejected on any problem; imports run in one transaction                                                                        | Very large feeds are bounded by memory; stream the largest tables if feeds grow          |
| Database credentials disclosed (I)                   | `RAILSPOT_DATABASE_URL` is a secret setting, never logged or printed; the Compose password is required from `.env` and generated at run time in CI                                                                                                                            | Secret management and rotation with the hosting decision                                 |
| Database exposed or abused (E, I)                    | Port bound to 127.0.0.1 in Compose; database container read-only, unprivileged, no capabilities; the CI database accepts connections without a password but exists only inside one job                                                                                        | Separate least-privilege roles for migrations and for the API with the hosting decision  |
| Unlicensed or unverified data shown to users (legal) | Importers read only enabled sources; values of sources not authorized for display are withheld (D-0033); responses carry the attributions licences require; platforms and formations are never returned until an authorized source exists; every value carries its provenance | Legal review before the commercial beta (D-0025)                                         |
| Personal data in logs (I)                            | JSON logs without request bodies; uvicorn access log suppressed because it records IP addresses                                                                                                                                                                               | Privacy-reviewed request logging and retention policy before accounts exist              |
| Container breakout or privilege escalation (E)       | Non-root users, read-only file systems, all capabilities dropped, `no-new-privileges`, minimal base images                                                                                                                                                                    | Image vulnerability scanning to be added with the hosting decision                       |
| Denial of service (D)                                | Bounded queries (name ≤ 100 characters, radius ≤ 50 km, at most 50 results), 5 s statement and connection timeouts, 503 with `Retry-After` when the database is down; timeouts in the web client                                                                              | Rate limiting, caching and quotas with public endpoints                                  |
| Server-side request forgery via providers (T, I)     | Not applicable yet: no outbound integration exists                                                                                                                                                                                                                            | Allow-listed hosts and timeouts in every provider adapter (Sprint 7)                     |

## Development-only exceptions

Two advisories (glob and minimatch through `@vue/test-utils`) are accepted until 2027-01-31 because
the affected packages never reach the web build and never handle untrusted input; see
[`osv-scanner.toml`](../../osv-scanner.toml) and
[ADR-0007](../architecture/adr/0007-dependency-and-supply-chain-policy.md).

## Not claimed

No compliance with GDPR, accessibility law, consumer or e-commerce law is claimed at this stage.
Each requires a dedicated assessment before the features that trigger it are released.
