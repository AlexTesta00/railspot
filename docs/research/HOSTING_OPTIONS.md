# Hosting options for the private beta

Comparison for the Project Owner's decision (S10-C03, [ADR-0021](../architecture/adr/0021-hosting-for-the-private-beta.md)).
Every price was read on **2026-11-30** on the providers' official pages (sources at the end) and is
quoted as the page shows it; sums marked _(calc)_ were computed here; "not stated" means the pages
read do not give the figure. No account was created and nothing was ordered.

**Status:** on 2026-11-30 the Project Owner deferred the decision until the application is
complete, after its design (D-0071). Prices change: read them again before deciding.

## What RailSpot needs

- **Two containers built by CI**: the API (Python, one process, always on: it deletes expired
  reports every six hours and keeps the limits per client in memory, ADR-0019) and the web server
  (NGINX: the static application and a same-origin proxy to the API).
- **PostgreSQL 18 with PostGIS**: the tests run on PostgreSQL 18 and PostGIS 3.7. The data are
  small: reference data, one regional timetable, station layouts and the reports, far below 10 GB.
- **A job before each start** (migrations and reference data), and a way for the operator to run
  the command-line imports of timetables and station layouts from files a person downloaded.
- **No client address in any log** (AGENTS.md §9, D-0061, D-0068), including the platform's own.
- **TLS with a host name, database backups, data in the European Union**, preferably in Italy.

## Virtual servers running the tested Compose stack

| Provider and plan            | Resources                                         | Price shown                                                                                                                                           | Location                                                                                                                 | Backups                                                                                                  |
| ---------------------------- | ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| Aruba Cloud, Cloud VPS H.2-4 | 2 vCPU, 4 GB, 40 GB SSD, 25 TB/month, 1 IPv4      | € 5.49 + VAT/month; € 3.00 for the first 3 months (new activations until 12 January 2027 per the marketing page, 4 January 2027 per the configurator) | IT3 Bergamo, Italy, or CZ1, Czech Republic; the configurator warns that the cost may vary by data centre: IT3 not priced | None included; one free snapshot, deleted after 48 hours; Cloud Backup from € 6.99 + VAT/month for 50 GB |
| Hetzner Cloud, CPX22         | 2 vCPU, 4 GB, 80 GB NVMe, 20 TB, IPv4 included    | € 16.99/month excl. VAT in Helsinki; € 19.99 in Nuremberg                                                                                             | Finland or Germany; no Italian location                                                                                  | 20% of the server price, seven daily slots: € 3.40 or € 4.00 _(calc)_                                    |
| OVHcloud, VPS-1              | 2 vCores, 4 GB, 40 GB NVMe, unlimited at 500 Mbps | "Da 3,81 € + IVA/mese" with a 12-month commitment                                                                                                     | Today only Zurich (outside the EU, Docker not supported); the order API lists Milan out of stock                         | Daily backup included                                                                                    |
| OVHcloud Public Cloud, c3-4  | 2 vCores, 4 GB; storage and IPv4 extra            | 0.0457 €/hour, about 33.36 €/month; block storage about 0.043 €/GB/month; IPv4 about 1.97 €/month                                                     | Milan, three availability zones                                                                                          | Instance backup about 0.014 €/GB/month                                                                   |

On a virtual server RailSpot itself must provide: operating-system and Docker updates, a firewall,
a TLS proxy in front of NGINX, database backups kept off the server, and monitoring. TLS needs a
host name: a domain the Project Owner owns or buys (prices not researched).

## Platforms with managed containers and database

| Platform     | API and web                                                                 | PostgreSQL with PostGIS                                                                                                                  | Sum                                                                                                                        | Region                       | Client addresses in the platform's logs                                                   |
| ------------ | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- | ---------------------------- | ----------------------------------------------------------------------------------------- |
| Render       | $7/month per 512 MB service; static sites free but served from a global CDN | $6/month (256 MB) plus $0.30/GB, sizes of 1 GB or multiples of 5 GB; PostgreSQL 13 to 18; PostGIS supported; recovery to the past 3 days | $16 to $23/month _(calc)_; VAT not stated; Hobby workspace "for personal projects and prototypes", Pro $25/month + compute | Frankfurt                    | An HTTP request log with the client IP on Pro and above, no way to turn it off documented |
| Clever Cloud | Docker nano € 6.00 and static pico € 4.50 per 30 days                       | XXS Giant Space (512 MiB, 10 GiB) € 12.00 per 30 days; PostgreSQL 14 to 18; PostGIS listed; daily backup kept 7 days                     | € 22.50 per 30 days excl. tax _(calc)_                                                                                     | Paris (and other EU regions) | Access logs with source IP and geolocation, kept 7 days                                   |
| Scalingo     | M container € 14.40 and S € 7.20 per 30 days                                | Starter 512M (10 GB) € 7.20 per 30 days; PostgreSQL 14 to 18; PostGIS supported                                                          | € 28.80 per 30 days excl. VAT _(calc)_                                                                                     | Paris                        | Connection metadata archived privately for one year                                       |
| Fly.io       | Machines of 512 MB $4.26 and 256 MB $2.53 per 30 days (Frankfurt)           | Managed Postgres Basic $38.00 plus $0.28/GB; PostgreSQL 16 or 17 only                                                                    | $47.59 per 30 days _(calc)_; taxes not stated                                                                              | Frankfurt, Amsterdam         | Not stated                                                                                |

Scalingo deploys from buildpacks, not from the images RailSpot builds; Fly.io offers no
PostgreSQL 18. None of the four has a region in Italy.

## Large clouds in their Italian regions

| Cloud and region                 | Configuration priced                                                    | Sum per month _(calc, 730 hours)_                                       | Caveats from the documentation                                                                         |
| -------------------------------- | ----------------------------------------------------------------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| AWS, eu-south-1 (Milan)          | ECS on Fargate 0.5 vCPU / 1 GB, a public IPv4, RDS db.t4g.micro, 20 GB  | $41.06 ($36.75 on ARM); a load balancer for TLS adds $19.345 plus usage | Milan must be enabled in the account; App Runner is not available there                                |
| Azure, Italy North               | Container Apps 0.5 vCPU / 1 GiB, PostgreSQL Flexible B1ms, 32 GiB       | $32.52 if idle to $66.54 if always active                               | The documentation does not confirm the Burstable tier in Italy North; "Not recommended for production" |
| Google Cloud, europe-west8 Milan | Cloud Run 1 vCPU / 512 MiB with instance billing, Cloud SQL db-f1-micro | $55.59                                                                  | Shared-core databases are meant "for test and development instances only"                              |

All three offer PostgreSQL 18 with PostGIS in these regions; prices are in US dollars.

## Assessment

- **Fit with what exists.** The Compose stack is tested by CI exactly as it would run on a virtual
  server; a platform needs its own settings for the client address header, a pre-deploy job and a
  way to run imports, and the large clouds need networking and permissions set up as well.
- **Privacy.** On a virtual server every log is RailSpot's own, and none holds a client address.
  Clever Cloud and Scalingo keep client connection data of their own; Render does from its Pro plan.
- **Location.** Italy is offered by Aruba (Bergamo), OVHcloud Public Cloud and the large clouds;
  the platforms are in France or Germany; all options are in the European Union except the OVHcloud
  VPS available today.
- **Cost.** A virtual server costs € 5 to € 20 a month, a platform $16 to $48, a large cloud $33 to
  $66 and more with a load balancer.
- **Work.** A virtual server leaves updates, TLS, backups and monitoring to RailSpot; the others
  manage the database, its backups and TLS.

## Recommendation

**Aruba Cloud VPS H.2-4 in Bergamo (IT3)** for the private beta: the lowest cost, data in Italy,
the tested Compose stack unchanged, and full control of the logs. The work it leaves is scripted in
the repository: a TLS proxy, nightly database dumps kept off the server, automatic security
updates, and a deployment workflow started by hand. The price for IT3 must be confirmed at order
time. **Hetzner CPX22** is the alternative if simpler automatic backups and tooling matter more than
the Italian location.

## Sources

Read on 2026-11-30.

- Aruba: arubacloud.com/vps/, cloud.it/vps/,
  arubacloud.com/pricing/bare-metale-vps/vps-server-virtuali-privati,
  arubacloud.com/pricing/bare-metale-vps/cloud-backup, the order configurator at cart.aruba.it
  (read only), and kb.arubacloud.com pages on data centres, public IPs, snapshots and traffic.
- Hetzner: hetzner.com/cloud/, hetzner.com/cloud/regular-performance/,
  hetzner.com/cloud/cost-optimized/, docs.hetzner.com pages on primary IPs, billing and backups.
- OVHcloud: ovhcloud.com/it/vps/, ovhcloud.com/it/vps/vps-italia/, the VPS configurator,
  ovhcloud.com/it/public-cloud/prices/, ovhcloud.com/en/about-us/global-infrastructure/regions/, and
  the public order catalogue API (eu.api.ovh.com/v1/order/catalog/public/vps).
- Render: render.com/pricing and the documentation on compute plans, Docker, regions, PostgreSQL
  (creation, extensions, backups), logging and static sites.
- Clever Cloud: clever.cloud/pricing/, the product pages for Docker, PostgreSQL, static and Node.js
  applications, and the documentation on Docker, static sites, PostgreSQL, scaling, regions, logs
  and billing.
- Scalingo: scalingo.com/pricing and doc.scalingo.com on deployment, stacks, container sizes,
  PostgreSQL and PostGIS, backups, regions, logs, routing, static files and the free trial.
- Fly.io: fly.io/pricing/ and docs.fly.io on pricing, billing, Postgres, regions, deployment,
  autostop, logging and request headers.
- Google Cloud: cloud.google.com/run/pricing, cloud.google.com/sql/pricing and the documentation on
  locations, CPU and billing settings, PostgreSQL versions, extensions and instance settings.
- Azure: the pricing pages of Container Apps and PostgreSQL Flexible Server, the Retail Prices API
  (as a cross-check) and learn.microsoft.com pages on Container Apps, PostgreSQL compute, storage,
  versions and extensions.
- AWS: the pricing pages of Fargate, RDS for PostgreSQL, Elastic Load Balancing and VPC, the App
  Runner page, and docs.aws.amazon.com pages on regions, opt-in regions, instance classes, the
  PostgreSQL release calendar and PostGIS.
