# Railway data source feasibility study

- Consulted on: 2026-11-28 (all URLs below, unless stated otherwise).
- Task: S01-C03 ([sprint plan](../product/sprints/SPRINT_01.md)). Machine-readable summary:
  [`data/reference/sources.json`](../../data/reference/sources.json), one entry per record below,
  with the record heading as anchor. Both are updated in the same commit.
- Licence register: [`LICENSING.md`](LICENSING.md).
- **This is an engineering assessment, not legal advice.** Conclusions that matter for commercial
  use are flagged for review by a lawyer before the commercial beta.

## Method and limits

Desk research on official public documentation, carried out by research sub-agents in parallel
and synthesized by the coding agent, which re-read the primary documents behind every licence and
commercial-reuse conclusion it could reach. Labels used below:

- _(verified)_: re-read by the coding agent on the owner's own document;
- _(excerpt)_: seen only as a search-engine excerpt, because automated access to the page was
  refused; to be confirmed by a person before relying on it;
- _(secondary source)_: not published by the owner;
- everything else was read by a research sub-agent on the owner's documents.

Rules followed: no account was created, no login, CAPTCHA or rate limit was bypassed, no terms
were accepted, no undocumented endpoint was called and nothing was scraped. What was accessed:

1. One RFI departure board (Rimini) and the board station list, viewed once.
2. Two queries on ERA's public RINF SPARQL endpoint: platform edges of the pilot stations, and the
   operational points used by the [station catalogue](../../data/reference/stations.json).
3. Queries on the public Overpass API, within its usage policy: platforms, elevators and indoor
   features around the pilot stations, and one query for the seven station nodes of the catalogue.
4. Files downloaded once for inspection and not redistributed: the Trenord and Tuscany GTFS feeds
   (open licences) and NeTEx files of the National Access Point (no licence stated).
5. One `HEAD` request to `https://www.viaggiatreno.it/` to confirm its HTTPS address (it answered
   HTTP 403).

Disclosure for the reviewer: pages on trenord.it, sbb.ch and opendata.swiss refused automated
fetching (HTTP 403); a research sub-agent then read each of them once in an ordinary browser, as
any visitor would. No login, CAPTCHA or paywall was involved. Automated access to these sites is
not planned without the owner's agreement.

## Summary

| Record                                                                    | Owner                      | Access                | Commercial reuse        | Verdict                                 |
| ------------------------------------------------------------------------- | -------------------------- | --------------------- | ----------------------- | --------------------------------------- |
| [rfi-live-boards](#rfi-live-boards)                                       | RFI                        | Public web page       | Not allowed             | Blocked: written consent needed         |
| [rfi-passenger-information-services](#rfi-passenger-information-services) | RFI                        | Partner service       | Unclear                 | Needs an agreement; offered to RUs only |
| [rfi-epir](#rfi-epir)                                                     | RFI                        | Registration          | Unclear                 | Needs an account and terms              |
| [rfi-website](#rfi-website)                                               | RFI                        | Public web page       | Not allowed             | Blocked: written consent needed         |
| [rfi-fs-open-data](#rfi-fs-open-data)                                     | RFI, FS Italiane           | Not available         | Not applicable          | No open data published                  |
| [era-rinf](#era-rinf)                                                     | ERA, data owned by RFI     | Documented public API | Unclear                 | Best geometry source; confirm reuse     |
| [era-eratv](#era-eratv)                                                   | ERA                        | Public web page       | Unclear                 | Not examined in depth                   |
| [viaggiatreno](#viaggiatreno)                                             | Trenitalia                 | Public web page       | Not allowed             | Blocked                                 |
| [trenitalia-website](#trenitalia-website)                                 | Trenitalia                 | Public web page       | Not allowed             | Blocked                                 |
| [trenitalia-partner-api](#trenitalia-partner-api)                         | Trenitalia                 | Partner service       | Unclear                 | Commercial route; scope unknown         |
| [italo-website](#italo-website)                                           | Italo                      | Public web page       | Not allowed             | Blocked                                 |
| [nap-trenitalia-netex](#nap-trenitalia-netex)                             | Trenitalia via NAP         | Public download       | Unclear                 | National timetable; licence to clarify  |
| [nap-italo-netex](#nap-italo-netex)                                       | Italo via NAP              | Public download       | Unclear                 | Licence to clarify                      |
| [nap-regional-netex](#nap-regional-netex)                                 | Regions via NAP            | Public download       | Unclear                 | Licence to clarify                      |
| [trenord-gtfs](#trenord-gtfs)                                             | Trenord                    | Open-data download    | Allowed with conditions | **Usable** with attribution             |
| [trenord-e015](#trenord-e015)                                             | Trenord, E015              | Partner service       | Unclear                 | Restrictive terms                       |
| [toscana-trenitalia-gtfs](#toscana-trenitalia-gtfs)                       | Trenitalia via Tuscany     | Open-data download    | Allowed with conditions | **Usable** with attribution             |
| [busone-community-feeds](#busone-community-feeds)                         | Community project          | Public download       | Not allowed             | Not used: unofficial, non-commercial    |
| [openstreetmap](#openstreetmap)                                           | OpenStreetMap contributors | Open-data download    | Allowed with conditions | **Usable** under ODbL                   |
| [wikidata](#wikidata)                                                     | Wikidata contributors      | Documented public API | Allowed                 | **Usable** (CC0)                        |
| [wikipedia](#wikipedia)                                                   | Wikipedia contributors     | Public web page       | Allowed with conditions | Secondary source; share-alike           |
| [rolling-stock-manufacturers](#rolling-stock-manufacturers)               | Manufacturers, operators   | Public web page       | Unclear                 | Facts only, rights reserved             |
| [swiss-formation-open-data](#swiss-formation-open-data)                   | Swiss open data            | Open-data download    | Allowed with conditions | Reference model, not Italian data       |
| [passenger-observations](#passenger-observations)                         | RailSpot users (future)    | Internal              | Not applicable          | Future fallback; needs consent design   |
| [railspot-project-owner](#railspot-project-owner)                         | Project Owner              | Internal              | Not applicable          | Scenario facts only                     |

### What RailSpot needs, and what exists

| Need                | Lawful candidate today                                                                 | Gap                                                                                                                   |
| ------------------- | -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Timetable           | Regional GTFS for Lombardy (Trenord) and Tuscany (Trenitalia) under CC BY              | High-speed services (Frecciarossa, Italo) only in NAP NeTEx files without a licence; regional files expire 2026-12-12 |
| Real-time status    | None                                                                                   | RFI boards and ViaggiaTreno forbid reuse; RFI's feeds are offered to railway undertakings; no SIRI on the NAP         |
| Platform assignment | None                                                                                   | NAP NeTEx has one quay per station; live platforms only on RFI boards (not reusable)                                  |
| Train formation     | None                                                                                   | RFI receives actual compositions from railway undertakings; no public or licensable channel is documented             |
| Platform geometry   | OpenStreetMap (ODbL); RINF lengths and heights (reuse to confirm)                      | No source publishes platform sectors, stopping marks or coach stopping positions                                      |
| Station navigation  | OpenStreetMap, unevenly mapped                                                         | Elevators and indoor paths missing at several pilot stations; RFI accessibility data not reusable                     |
| Station identity    | OpenStreetMap, RINF, NAP stop places                                                   | UIC codes only from community mapping; one conflict (Rimini)                                                          |
| Rolling stock       | Overall lengths and car counts from manufacturers and operators (facts only); Wikidata | Door positions for no model; per-car lengths from a primary source only for the ETR 1000                              |

## Legal framework

- **Regulation (EU) 2021/782** (rail passengers' rights), Art. 10 _(verified)_: infrastructure
  managers "shall distribute real-time data relating to the arrival and the departure of trains to
  railway undertakings, ticket vendors, tour operators and station managers"; access may require a
  contract, whose terms "shall not unnecessarily restrict possibilities for its reuse"; data are
  provided by technical means such as APIs; obligations met under Delegated Regulation 2017/1926
  count as compliance (Art. 10(5)). Art. 2(5) lets Member States exempt Art. 10 until 7 June 2030
  where distribution is not technically feasible. **A pure information service is not among the
  recipients**: RailSpot would need to become a ticket vendor or tour operator, or work through
  one. <https://eur-lex.europa.eu/eli/reg/2021/782/oj>
- **Delegated Regulation (EU) 2017/1926** (multimodal travel information), as amended by
  **2024/490** _(verified)_: data holders, including infrastructure managers and operators, publish
  through the National Access Point (NAP). Static data include "facilities of access nodes
  (including platform information, … lifts/stairs …)" and their accessibility (Annex
  1.1(d)(viii) and (x)), due by 1 December 2019 on the comprehensive TEN-T network and by
  1 December 2023 elsewhere; dynamic data include real-time status and "dynamic platform
  information" (Annex 2.1), due by 1 December 2025 on the comprehensive TEN-T network and by
  1 December 2028 elsewhere. Licences "shall impose as few restrictions on reuse as possible"
  (Art. 8(4)); the source must be indicated if the data holder requires it (Art. 8(3)). Coach order
  is not a listed category.
  <https://eur-lex.europa.eu/eli/reg_del/2017/1926/oj>,
  <https://eur-lex.europa.eu/eli/reg_del/2024/490/oj>
- **Implementing Regulation (EU) 2019/777** (RINF): infrastructure managers submit infrastructure
  data, which ERA makes publicly available. <https://eur-lex.europa.eu/eli/reg_impl/2019/777/oj>
- **Italian law** (to be assessed by counsel): copyright and the database maker's right
  (Law 633/1941, art. 102-bis) protect the operators' websites and databases; art. 52(2) of the
  Digital Administration Code (CAD, Legislative Decree 82/2005) treats data published by public
  administrations without a licence as open by default, which may matter for state-owned operators
  but hardly for private ones.

## Records

### rfi-live-boards

RFI "Monitor Arrivi/Partenze live" departure and arrival boards, fed by RFI's passenger-information
system.

- **URLs:**
  <https://www.rfi.it/it/stazioni/pagine-stazioni/servizi-di-qualita/informazioni-al-pubblico/monitor-arrivi-partenze-live.html>,
  which embeds <https://iechub.rfi.it/arrivipartenze>.
- **Owner:** Rete Ferroviaria Italiana S.p.A. (FS Italiane group).
- **Access:** public web page; no official API.
- **Formats:** HTML. Columns: carrier, category, train number, destination, time, delay,
  platform, info. The info field holds next stops and free text such as "PRIMA CLASSE AL CENTRO".
- **Update frequency:** real time; RFI states the web boards may lag the station displays by up to
  three minutes.
- **Coverage:** 2,436 locations. Board ids of the pilot stations: Riccione 2350, Rimini 2358,
  Bologna Centrale 683 (high-speed station 942), Firenze Santa Maria Novella 1325, Roma Termini
  2416, Napoli Centrale 1888. **Milano Centrale is not listed.** Only the next few trains are shown.
- **Authentication and rate limits:** none; no usage policy and no `robots.txt`.
- **Licence:** none stated; the rfi.it terms and conditions apply _(verified)_:
  <https://www.rfi.it/it/misc/termini-e-condizioni.html>.
- **Commercial reuse: not allowed.** Content may not be reproduced, published or distributed
  without RFI's prior express consent; extracts only for personal, non-commercial use.
- **Retention:** no right to store or redistribute.
- **Reliability:** up to three minutes late; undocumented HTML that can change without notice.
- **Alternatives:** [rfi-passenger-information-services](#rfi-passenger-information-services); the
  NAP once RFI publishes dynamic data there (Delegated Regulation 2024/490).
- **RailSpot needs:** real-time status, live platform assignment, hints on formation.
- **Evidence:** the pages above; RFI's description of its passenger-information system,
  <https://www.rfi.it/it/Sicurezza-e-tecnologie/tecnologie/i-c.html>.
- **Open questions (RFI):** written consent and terms for display and caching; whether the rfi.it
  terms also govern `iechub.rfi.it`; why Milano Centrale is absent.

### rfi-passenger-information-services

Real-time services RFI offers to railway undertakings: "Servizio Monitor A/P Live" with the
"Stazione Virtuale" interface and the PICWEB modules (Network Statement 2027, §5.3.1).

- **URLs:** Network Statement (PIR) 2027, June 2026 edition:
  <https://www.rfi.it/content/dam/rfi/offerta/offertaaccessorete/prospetto-informativo-della-rete/pir_2027/giugno-2026/PIR_2027_edizione_giugno_2026.pdf>.
- **Owner:** RFI.
- **Access:** partner service under a usage contract ("contratto di utilizzo").
- **Formats, update frequency, authentication, rate limits:** not documented publicly.
- **Coverage:** the RFI network.
- **Licence:** contract with RFI; terms not public.
- **Commercial reuse: unclear.** As written, the services are for railway undertakings. Under
  Regulation 2021/782 Art. 10, RFI must distribute real-time data to ticket vendors and tour
  operators too, under terms that do not unnecessarily restrict reuse.
- **Retention:** unknown.
- **Reliability:** operational systems of the infrastructure manager; service levels unknown.
- **Formation data:** railway undertakings send actual train compositions to RFI ("Back End
  Comunicazione composizioni reali", PIR §5.3.1), and the PIR glossary says station boards show the
  composition of high-speed trains. RFI therefore holds formation data; no access for third parties
  is documented.
- **Alternatives:** the NAP (dynamic data due under Delegated Regulation 2024/490).
- **RailSpot needs:** real-time status, platform assignment, formation.
- **Open questions (RFI):** can a company that is not a railway undertaking subscribe, directly or
  as a ticket vendor; at what cost; can composition data be included; on what reuse terms.

### rfi-epir

The Network Statement (PIR) and its map portal ePIR.

- **URLs:** <https://www.rfi.it/it/Offerta/accesso-alla-rete/prospetto-informativo-della-rete.html>,
  the PIR PDF above, <https://epir.rfi.it/arcgis/apps/sites/#/epir>.
- **Owner:** RFI (contacts listed in the PIR).
- **Access:** the PIR PDF is public; ePIR pages with station data, the download area and the
  2026-2027 data export require an account ("Autenticazione richiesta"), aimed at capacity
  applicants.
- **Formats:** PDF (290 pages); ArcGIS maps and exports (format not visible without an account).
- **Update frequency:** yearly Network Statement cycle with extraordinary updates; the 2026-2027
  ePIR data were released on 30 June 2026.
- **Coverage:** national. Per PIR §2.3.3 and §7.3.2.3, ePIR gives per station the usable track and
  platform lengths, which platforms are 55 cm high, underpasses, accessibility for passengers with
  reduced mobility and ticket gates. Coverage of the pilot stations cannot be checked without an
  account.
- **Authentication:** ArcGIS login or RFI application-portal credentials. **Rate limits:** unknown.
- **Licence:** none stated; the rfi.it terms apply to the PIR; ePIR's terms sit behind the login.
- **Commercial reuse: unclear.**
- **Retention:** unknown.
- **Reliability:** the PIR is a contractual document for railway undertakings; ePIR is its
  official companion.
- **Alternatives:** [era-rinf](#era-rinf) for platform lengths and heights;
  [openstreetmap](#openstreetmap) for geometry.
- **RailSpot needs:** platform geometry, station navigation (accessibility).
- **Open questions (RFI):** can a commercial company that is not a capacity applicant register;
  ePIR terms and export format; whether station plans with platform sectors or stopping marks exist.

### rfi-website

Other public RFI content: station pages, Infomobilità RSS feeds and e-PODweb.

- **URLs:** station pages such as <https://www.rfi.it/it/stazioni/rimini.html>; RSS feeds at
  <https://www.rfi.it/it/news-e-media/feed---rss.html>; <https://epodweb.rfi.it/>.
- **Owner:** RFI.
- **Access:** public web pages; e-PODweb shows a click-through terms screen (not accepted).
- **Formats:** HTML, RSS 2.0 (free-text disruption news), PDF.
- **Update frequency:** RSS as disruptions are announced; station pages unknown.
- **Coverage:** national. Station pages give the number of passenger tracks (Riccione 2, Rimini 9,
  Milano Centrale 24) and per-platform accessibility (step-free route, lift, tactile path, raised
  platform), but no lengths or heights.
- **Authentication and rate limits:** none published.
- **Licence:** rfi.it terms _(verified)_; e-PODweb terms (October 2024): the database is RFI's
  property and documents may be reproduced only for non-commercial use.
- **Commercial reuse: not allowed** without consent.
- **Retention:** e-PODweb asks users to download documents when needed rather than archive them.
- **Reliability:** official, but free text and HTML without a stable structure.
- **Alternatives:** [openstreetmap](#openstreetmap) for accessibility features; the NAP for static
  station facilities, which data holders were due to publish by 2019–2023.
- **RailSpot needs:** station navigation; disruption news (real time).
- **Open questions (RFI):** licence for station accessibility data; machine-readable disruption
  feeds.

### rfi-fs-open-data

Open data published by RFI or the FS Italiane group.

- **URLs checked:** `https://www.rfi.it/rfi/LINEE-STAZIONI-E-TERRITORIO/Open-Data` (now redirects
  to the home page); the national catalogue <https://www.dati.gov.it/>.
- **Owner:** RFI, Ferrovie dello Stato Italiane S.p.A.
- **Access: not available.** None of the 466 publishers on dati.gov.it is RFI or FS; a search for
  "Rete Ferroviaria Italiana" returned three datasets by other bodies (two by the transport
  regulator ART under CC BY 4.0, one GTFS feed by Regione Piemonte).
- **Formats, update frequency, coverage, authentication, rate limits, licence, retention:** not
  applicable.
- **Commercial reuse:** not applicable.
- **Reliability:** not applicable.
- **Alternatives:** [era-rinf](#era-rinf); the NAP records.
- **RailSpot needs:** none today.
- **Open questions (counsel):** whether the Open Data Directive (EU) 2019/1024, which can cover
  documents of public undertakings in the rail sector, or the CAD gives a basis for requesting
  RFI data.

### era-rinf

The EU Register of Infrastructure, queried through the ERA knowledge graph.

- **URLs:** <https://rinf.data.era.europa.eu/>; public SPARQL page
  <https://rinf.data.era.europa.eu/endpoint> (queries go to `/api/v1/sparql/rinf`);
  <https://www.era.europa.eu/domains/registers/rinf_en>.
- **Owner:** operated by the European Union Agency for Railways (ERA); data submitted and owned by
  the infrastructure managers, RFI for Italy.
- **Access:** documented public query endpoint (RINF User Manual v2.2.1 §5.2) and open downloads of
  the submitted files (RFI's file is 91 MiB; not downloaded).
- **Formats:** SPARQL results (JSON, CSV); RDF (Turtle, N-Triples).
- **Update frequency:** infrastructure managers submit changes as soon as data are available
  (Regulation 2019/777, Art. 4); RFI's latest file was published on 18 November 2026.
- **Coverage:** all seven pilot stations are operational points with platform edges, each with
  usable length and height (codes 10 = 250 mm, 30 = 550 mm, Technical Annex v4.0.0):

  | Station                     | Operational point | Platform edges | Usable length (m) | Heights (mm) |
  | --------------------------- | ----------------- | -------------- | ----------------- | ------------ |
  | Riccione                    | IT07101           | 2              | 400               | 550          |
  | Rimini                      | IT05071           | 9              | 234–780           | 250, 550     |
  | Milano Centrale             | IT01700           | 24             | 156–418           | 550          |
  | Bologna Centrale            | IT05043           | 25             | 140–475           | 250, 550     |
  | Bologna Centrale AV         | IT05046           | 4              | 380               | 550          |
  | Firenze Santa Maria Novella | IT06421           | 20             | 130–498           | 250, 550     |
  | Roma Termini                | IT08409           | 58             | 30–551            | 250, 550     |
  | Napoli Centrale             | IT09218           | 23             | 143–511           | 250, 550     |

  No platform sectors, stopping marks or coach positions. Source: ERA RINF, data submitted by RFI.

- **Authentication:** none for the SPARQL page. **Rate limits:** not published.
- **Licence:** RINF Terms of Use v1.0 _(verified)_
  (<https://www.era.europa.eu/system/files/2022-11/rinf_terms_of_use_en.pdf>): ERA has no ownership
  rights; the data are the intellectual property of the entity that submitted them. ERA's copyright
  notice _(verified)_ (<https://www.era.europa.eu/content/disclaimer-and-copyright-notice>)
  authorises reproduction provided the source is acknowledged, "save where otherwise stated". The
  ontology and Technical Annex are under EUPL 1.2, which does not cover the data.
- **Commercial reuse: unclear.** The data are public by law and reproduction with attribution is
  authorised, but RFI owns them and has stated no reuse terms.
- **Retention:** no limit stated for users.
- **Reliability:** official register, but ERA accepts no liability for content; two values to
  check (Roma Termini 30 m, Rimini 780 m); `data-interop.era.europa.eu`, still cited by RFI, no
  longer resolves.
- **Alternatives:** [rfi-epir](#rfi-epir); [openstreetmap](#openstreetmap).
- **RailSpot needs:** platform geometry, station identity.
- **Evidence:** RINF User Manual v2.2.1, <https://rinf.data.era.europa.eu/RINF-User%20Manual%20v2.2.1.pdf>.
- **Open questions (ERA, RFI):** commercial reuse and attribution text; endpoint rate limits and
  service levels; the two outlier values.

### era-eratv

The European Register of Authorised Types of Vehicles.

- **URLs:** <https://eratv.era.europa.eu/>.
- **Owner:** ERA.
- **Access:** public web register.
- **Formats, update frequency, coverage:** not examined in this sprint; whether it publishes
  lengths and door counts of the Italian fleets is unknown.
- **Authentication and rate limits:** none observed; no policy found.
- **Licence:** ERA's copyright notice (reproduction with acknowledgement, save where otherwise
  stated); ERATV-specific terms not checked.
- **Commercial reuse: unclear.**
- **Retention:** unknown.
- **Reliability:** official register of authorised types; it describes types, not individual runs.
- **Alternatives:** [rolling-stock-manufacturers](#rolling-stock-manufacturers),
  [wikidata](#wikidata).
- **RailSpot needs:** rolling stock.
- **Open questions:** which parameters it publishes for ETR 1000, ETR 500, ETR 700, ETR 675,
  AGV 575, Rock, Pop and Caravaggio types; terms of reuse.

### viaggiatreno

Trenitalia's train-status website.

- **URLs:** <https://www.viaggiatreno.it/>; legal notes at
  `http://www.viaggiatreno.it/infomobilitamobile/pages/noteLegali/noteLegali.jsp` _(excerpt)_.
- **Owner:** Trenitalia S.p.A.
- **Access:** public web page. The JSON endpoints used by community projects are undocumented and
  are not used by RailSpot.
- **Formats:** HTML.
- **Update frequency:** real time.
- **Coverage:** trains on the RFI network; the exact operator coverage was not checked.
- **Authentication:** none for visitors; automated clients receive HTTP 403.
- **Rate limits:** not published.
- **Licence:** legal notes reserving the content _(excerpt)_; Trenitalia's website terms
  _(verified)_ allow personal, non-commercial use only.
- **Commercial reuse: not allowed.** A secondary source reports litigation in 2019 between
  Trenitalia and the developer of the Trenìt app over reuse of train data; the outcome was not
  verified _(secondary source)_.
- **Retention:** no right granted.
- **Reliability:** official, undocumented, actively protected against automated access.
- **Alternatives:** the NAP;
  [rfi-passenger-information-services](#rfi-passenger-information-services).
- **RailSpot needs:** real-time status, platform assignment.
- **Open questions (Trenitalia):** licensing of real-time data to information services.

### trenitalia-website

Trenitalia's public website: fleet pages and seat maps in the booking flow.

- **URLs:** terms at
  <https://www.trenitalia.com/it/informazioni/termini-e-condizioni-di-utilizzo-sito-trenitalia.html>.
- **Owner:** Trenitalia S.p.A.
- **Access:** public web pages; seat maps only inside the booking flow.
- **Formats:** HTML.
- **Update frequency:** unknown.
- **Coverage:** Trenitalia fleets. Fleet pages describe which class each coach of a train type
  offers (for example the ETR 500); seat maps let buyers move carriage by carriage on a booked
  train.
- **Authentication and rate limits:** none for fleet pages; none published.
- **Licence:** website terms _(verified)_: personal, non-commercial use only.
- **Commercial reuse: not allowed.**
- **Retention:** no right granted.
- **Reliability:** fleet pages describe types, not the formation of a given run.
- **Alternatives:** [trenitalia-partner-api](#trenitalia-partner-api); a data agreement.
- **RailSpot needs:** formation, rolling stock.
- **Open questions (Trenitalia):** a licence for coach order per run and coach layouts.

### trenitalia-partner-api

Trenitalia's partner-agency programme, the sales integration for travel agencies.

- **URLs:** <https://www.trenitalia.com/it/informazioni/diventa-agenzia-partner.html>.
- **Owner:** Trenitalia S.p.A.
- **Access:** partner service under contract, with a financial guarantee; agencies earn
  commissions on sales.
- **Formats, update frequency, authentication, rate limits:** not documented publicly.
- **Coverage:** Trenitalia services.
- **Licence:** partner contract; terms not public.
- **Commercial reuse: unclear.** Commercial use is the purpose of the programme, but whether it
  includes coach numbers, seat maps or real-time data, and under which terms, is not public.
- **Retention:** unknown.
- **Reliability:** official sales channel.
- **Why it matters:** a ticket vendor is a recipient of real-time data under Regulation 2021/782
  Art. 10. Becoming one is a commercial decision for the Project Owner.
- **Alternatives:** a data-only agreement with Trenitalia.
- **RailSpot needs:** timetable, formation.
- **Open questions (Trenitalia):** programme scope (coach and seat data), costs, obligations.

### italo-website

Italo's public website: fleet pages and seat maps.

- **URLs:** <https://www.italotreno.com/en/copyright-legal-notes>,
  <https://www.italotreno.com/it/il-treno/scelta-posto-italo>,
  <https://www.italotreno.com/it/il-treno/italo-evo>.
- **Owner:** Italo – Nuovo Trasporto Viaggiatori S.p.A.
- **Access:** public web pages.
- **Formats:** HTML.
- **Update frequency:** unknown.
- **Coverage:** Italo fleets: ETR 675 "Italo EVO" (187 m, seven cars) and AGV 575 (202 m, eleven
  cars).
- **Authentication and rate limits:** none; none published.
- **Licence:** copyright and legal notes _(verified)_: §7 allows personal, non-commercial use
  only; §13 makes links to the site subject to Italo's consent.
- **Commercial reuse: not allowed.**
- **Retention:** no right granted.
- **Reliability:** official, describes types, not runs.
- **Alternatives:** a data agreement with Italo; [nap-italo-netex](#nap-italo-netex).
- **RailSpot needs:** formation, rolling stock.
- **Open questions (Italo):** a licence for coach order per run and coach layouts; whether Italo
  allows links.

### nap-trenitalia-netex

Trenitalia's national timetable in NeTEx on the Italian National Access Point.

- **URLs:** <https://www.cciss.it/nap/mmtis/public/en/static/multimodal> (dataset 1077621, asset
  1080596).
- **Owner:** Trenitalia S.p.A. (data holder); the NAP is run by CCISS for the Ministry of
  Infrastructure and Transport.
- **Access:** public download without registration. The NAP lists 52 datasets from 21 suppliers,
  all NeTEx (Italian profile); no SIRI, no GTFS and no RFI dataset.
- **Formats:** NeTEx (XML), Italian profile
  (<https://github.com/5Tsrl/netex-italian-profile>, v5.0.1 of 2026-04-20; no licence declared).
- **Update frequency:** published 2026-11-20, valid until 2027-12-11.
- **Coverage:** 1,940 stop places, including all seven pilot stations, each with a single quay at
  the station centre: **no platform-level data**.
- **Authentication and rate limits:** none; none published.
- **Licence:** none stated; the portal footer reads "CCiSS © 2022 - All rights reserved"
  _(verified)_.
- **Commercial reuse: unclear.** Delegated Regulation 2017/1926 Art. 8(4) requires licences with
  as few restrictions as possible, and CAD art. 52(2) may make the data open by default for a
  state-owned operator; both need a legal opinion.
- **Retention:** not stated.
- **Reliability:** official; scheduled data only.
- **Alternatives:** [toscana-trenitalia-gtfs](#toscana-trenitalia-gtfs) and
  [nap-regional-netex](#nap-regional-netex) for regional services.
- **RailSpot needs:** timetable (including the Frecciarossa trains of AS-001), station identity.
- **Open questions (MIT/CCISS, Trenitalia):** the licence; when dynamic data (SIRI) and platform
  data will be published, as Delegated Regulation 2024/490 requires.

### nap-italo-netex

Italo's NeTEx data on the National Access Point.

- **URLs:** <https://www.cciss.it/nap/mmtis/public/en/static/multimodal> (datasets 1813935, level
  of service 1, and 1813963, level of service 2).
- **Owner:** Italo – Nuovo Trasporto Viaggiatori S.p.A. (data holder); CCISS (access point).
- **Access:** public download without registration.
- **Formats:** NeTEx (XML), Italian profile.
- **Update frequency:** the level 1 file is valid until 2027-06-12.
- **Coverage:** the level 2 file has 63 stop places and no vehicle elements; Riccione and Rimini
  were not seen.
- **Authentication and rate limits:** none; none published.
- **Licence:** none stated; same portal footer.
- **Commercial reuse: unclear.** The CAD argument hardly applies to a private operator.
- **Retention:** not stated.
- **Reliability:** official; scheduled data only.
- **Alternatives:** a data agreement with Italo.
- **RailSpot needs:** timetable, station identity.
- **Open questions (MIT/CCISS, Italo):** the licence; vehicle and accessibility data.

### nap-regional-netex

Regional NeTEx files on the National Access Point, mostly Trenitalia regional services.

- **URLs:** <https://www.cciss.it/nap/mmtis/public/en/static/multimodal>.
- **Owner:** regions and operators (data holders); CCISS (access point).
- **Access:** public download without registration.
- **Formats:** NeTEx (XML), Italian profile.
- **Update frequency:** the files seen are valid until 2026-12-12, the end of the current timetable
  period.
- **Coverage:** Emilia-Romagna: Trenitalia regional services, levels of service 1 to 3, including
  Riccione, Rimini and Bologna Centrale. Lombardy: Trenord and Trenitalia files. Campania:
  Trenitalia, EAV and ANM. Tuscany: 65 files with numeric names only. Lazio: no rail file found.
  Trenitalia Tper (Emilia-Romagna's regional operator) appears only under Liguria.
- **Authentication and rate limits:** none; none published.
- **Licence:** none stated.
- **Commercial reuse: unclear.**
- **Retention:** not stated.
- **Reliability:** official; uneven naming and coverage between regions.
- **Alternatives:** [trenord-gtfs](#trenord-gtfs),
  [toscana-trenitalia-gtfs](#toscana-trenitalia-gtfs).
- **RailSpot needs:** timetable, station identity.
- **Open questions (MIT/CCISS, regions):** the licence; publication of the timetable starting on
  2026-12-13.

### trenord-gtfs

Trenord's regional timetable on the Lombardy open-data portal.

- **URLs:**
  <https://www.dati.lombardia.it/Mobilit-e-trasporti/Orario-Ferroviario-Regionale-Gtfs/3z4k-mxz9>,
  download <https://www.dati.lombardia.it/download/3z4k-mxz9/application%2Fzip>.
- **Owner:** Trenord S.r.l., published by Regione Lombardia.
- **Access:** open-data download.
- **Formats:** GTFS (ZIP, 1.66 MB).
- **Update frequency:** last modified 2026-11-21; the file covers 2026-07-26 to 2026-12-12.
- **Coverage:** 566 stops of the Trenord network, including Milano Centrale (stop `S01700`); no
  `platform_code` values.
- **Authentication and rate limits:** none; none published.
- **Licence:** Creative Commons Attribution 4.0 _(verified)_, attribution "Trenord".
- **Commercial reuse: allowed with conditions** (attribution and indication of changes).
- **Retention:** no limit.
- **Reliability:** official; scheduled data only.
- **Alternatives:** [nap-regional-netex](#nap-regional-netex).
- **RailSpot needs:** timetable, station identity.
- **Evidence:** feed catalogues: Mobility Database `mdb-855` (<https://mobilitydatabase.org/>),
  Transitland Atlas `f-u0n-trenord` (<https://github.com/transitland/transitland-atlas>).
- **Open questions (Trenord):** platform codes; when the next timetable file is published.
- **Numbering** (observed in the file of 2026-11-21): `trip_short_name` holds
  `<line> - <train number>` for trains (`RE_80 - 25510`, `R23 - 1012A`) and a bare code for
  replacement buses (`1001A`). The same number can belong to trips of two lines on one date
  (2153 on 2026-12-01, lines RE11 and R17), so a lookup by number can return several runs.
- **RailSpot status:** enabled on 2026-11-29 for the regional timetable importer (Sprint 2): a
  person downloads the file from the portal and imports it; API responses carry the attribution
  recorded in the registry.

### trenord-e015

Trenord's real-time feed (GTFS-Realtime) through the E015 digital ecosystem of Regione Lombardia.

- **URLs:** <https://www.e015.regione.lombardia.it/site/api-detail?id=347>.
- **Owner:** Trenord S.r.l.; E015 (Regione Lombardia).
- **Access:** partner service after signing the E015 adhesion contract.
- **Formats:** GTFS-Realtime.
- **Update frequency:** real time.
- **Coverage:** Trenord network.
- **Authentication:** E015 credentials. **Rate limits:** not checked.
- **Licence:** E015 terms _(excerpt)_: no modification of the data, the Trenord logo must be shown,
  use limited to E015-certified services.
- **Commercial reuse: unclear.**
- **Retention:** unknown.
- **Reliability:** official real-time feed.
- **Alternatives:** none for Trenord real time.
- **RailSpot needs:** real-time status.
- **Open questions (Trenord, Regione Lombardia):** full terms; certification process; whether
  derived information (connection margins) counts as modification; the authentication scheme;
  whether its trip ids are those of the open Trenord GTFS timetable.
- **RailSpot status:** not enabled. A GTFS-Realtime adapter exists since Sprint 7 (ADR-0017) and
  was validated on synthetic feeds only; connecting it needs the E015 contract, the registry entry
  enabled and the feed configured with the interval its terms allow.

### toscana-trenitalia-gtfs

Trenitalia's regional timetable for Tuscany on the Tuscany open-data portal.

- **URLs:** <https://dati.toscana.it/dataset/8bb8f8fe-fe7d-41d0-90dc-49f2456180d1>.
- **Owner:** Trenitalia S.p.A., published by Regione Toscana.
- **Access:** open-data download.
- **Formats:** GTFS (6.1 MB).
- **Update frequency:** last modified 2026-01-15; valid until 2026-12-12.
- **Coverage:** 313 stops of Trenitalia's regional services in Tuscany, including Firenze Santa
  Maria Novella.
- **Authentication and rate limits:** none; none published.
- **Licence:** "CC-BY" without a version number.
- **Commercial reuse: allowed with conditions** (attribution); the licence version and attribution
  text are to be confirmed.
- **Retention:** no limit stated.
- **Reliability:** official; scheduled data only; the current file expires on 2026-12-12.
- **Alternatives:** [nap-regional-netex](#nap-regional-netex).
- **RailSpot needs:** timetable, station identity.
- **Numbering** (observed in the file of 2026-01-15): numbers are zero-padded (`04042`), and the
  64 trains that change number on the way are published as two numbers joined by `*`
  (`18389*18390`).
- **Evidence:** feed catalogues: Mobility Database `mdb-1319`, Transitland Atlas
  `f-sp-trenitaliaspa`.
- **Open questions (Regione Toscana):** licence version; publication of the next timetable.

### busone-community-feeds

Unofficial GTFS and GTFS-Realtime feeds for Trenitalia and Italo published by the BusOne community
project.

- **URLs:** <https://proxy.busone.app/trenitalia/readme>, <https://proxy.busone.app/italo/readme>.
- **Owner:** BusOne, a community project not affiliated with the operators.
- **Access:** public download.
- **Formats:** GTFS and GTFS-Realtime trip updates.
- **Update frequency:** real time for the trip updates.
- **Coverage:** national Trenitalia and Italo services.
- **Authentication:** none. **Rate limits:** about one request per minute.
- **Licence:** the Trenitalia feed is offered for non-commercial use; the upstream rights of either
  feed are not documented.
- **Commercial reuse: not allowed.**
- **Retention:** not stated.
- **Reliability:** unofficial derivative; may stop at any time.
- **Alternatives:** official sources above.
- **RailSpot needs:** none; not used, not even for prototypes, because of its unclear origin.
- **Evidence:** Mobility Database entries `mdb-3569`, `mdb-3570`, `mdb-3571`, `mdb-3572`.

### openstreetmap

OpenStreetMap, the collaborative world map.

- **URLs:** <https://www.openstreetmap.org/copyright>; extracts at
  <https://download.geofabrik.de/europe/italy.html>; public Overpass API
  <https://wiki.openstreetmap.org/wiki/Overpass_API>.
- **Owner:** OpenStreetMap contributors (OpenStreetMap Foundation).
- **Access:** open-data download; public query services for small volumes.
- **Formats:** OSM PBF and XML; Overpass JSON.
- **Update frequency:** continuous edits; the Geofabrik Italy extract (about 2.1 GB) is rebuilt
  daily.
- **Coverage at the pilot stations:** platforms are mapped at all seven, with platform references
  at six (at Napoli only the 24 platform edges carry them); platform edges are mapped at five (none
  at Riccione and Firenze); some platforms lack references at Milano Centrale, Bologna, Roma and
  Firenze. Elevators mapped: Riccione 2, Rimini 4, Milano Centrale 1, Bologna Centrale 15, Roma
  Termini 2, Firenze 1, Napoli 0. Indoor mapping is rich at Bologna and absent at Riccione and
  Rimini.
- **Station layer (2026-11-29):** enabled for the station digital twin in a separate layer
  (D-0041, [ADR-0015](../architecture/adr/0015-station-layer-from-openstreetmap.md)). One Overpass
  extract per pilot station (eight, with Brescia), 4.9 MB in all; the public server refused many
  requests with 502 or 504 before answering. The layer holds 152 platform edges, 134 with the side
  of their track, and walkway graphs with 41 lifts; walks connect every pair of tracks at six
  stations, 465 of 496 pairs at Roma Termini and 279 of 406 at Bologna Centrale.
- **Authentication:** none. **Rate limits:** public Overpass instances allow about 10,000 requests a
  day and expect commercial users to run their own instance; Nominatim allows one request per
  second and no bulk geocoding
  (<https://operations.osmfoundation.org/policies/nominatim/>); the standard tiles may be withdrawn
  at any time (<https://operations.osmfoundation.org/policies/tiles/>).
- **Licence:** Open Database License 1.0 (<https://opendatacommons.org/licenses/odbl/1-0/>).
- **Commercial reuse: allowed with conditions.** Attribution "© OpenStreetMap contributors" with a
  link to the copyright page. A derivative database used publicly must be offered under ODbL; a
  produced work (a map, a route shown to a user) may carry other terms. Extracting fewer than 100
  features once is insubstantial
  (<https://wiki.osmfoundation.org/wiki/Licence/Community_Guidelines/Substantial_-_Guideline>).
- **Retention:** no limit.
- **Reliability:** community-maintained, uneven; every value needs validation before guidance
  depends on it.
- **Alternatives:** [era-rinf](#era-rinf), [rfi-epir](#rfi-epir), on-site surveys.
- **RailSpot needs:** station identity, platform geometry, station navigation.
- **Open questions (counsel):** how to keep a station navigation graph built from OpenStreetMap
  separate from proprietary data so that share-alike does not extend to the latter.

### wikidata

Wikidata, the structured knowledge base of the Wikimedia projects.

- **URLs:** <https://www.wikidata.org/wiki/Wikidata:Licensing>.
- **Owner:** Wikidata contributors (Wikimedia Foundation).
- **Access:** documented public API and SPARQL query service.
- **Formats:** JSON, RDF.
- **Update frequency:** continuous.
- **Coverage:** OpenStreetMap links each pilot station to a Wikidata item. The items of the main
  Italian rolling-stock types (checked on 2026-11-29) state almost no geometry: only the ETR.610
  has a length (187.4 m, without a reference); none states a car count, car lengths or door
  positions.
- **Authentication:** none. **Rate limits:** per the Wikimedia query-service policy (not examined).
- **Licence:** CC0 1.0 for structured data.
- **Commercial reuse: allowed.** RailSpot still records the source.
- **Retention:** no limit.
- **Reliability:** community-maintained; a cross-reference, not an authority.
- **Alternatives:** [openstreetmap](#openstreetmap).
- **RailSpot needs:** station identity, rolling stock.

### wikipedia

Wikipedia articles on Italian rolling stock.

- **URLs:** <https://en.wikipedia.org/wiki/Wikipedia:Copyrights>.
- **Owner:** Wikipedia contributors (Wikimedia Foundation).
- **Access:** public web pages and API.
- **Formats:** HTML, wikitext.
- **Update frequency:** continuous.
- **Coverage:** coach lengths of some types (for example ETR 500 coaches 26,100 mm, UIC-Z1 coaches
  26,400 mm).
- **Authentication and rate limits:** none for reading; API etiquette applies.
- **Licence:** Creative Commons Attribution-ShareAlike 4.0.
- **Commercial reuse: allowed with conditions.** Attribution and share-alike; whether share-alike
  reaches a database of figures taken from articles is a question for counsel.
- **Retention:** no limit.
- **Reliability:** secondary source; figures must be confirmed by a primary source.
- **Alternatives:** [rolling-stock-manufacturers](#rolling-stock-manufacturers),
  [era-eratv](#era-eratv).
- **RailSpot needs:** rolling stock.

### rolling-stock-manufacturers

Technical documents and press material of manufacturers and operators.

- **URLs:** example of a primary document: the Bombardier presentation of the ETR 1000 hosted by
  CIFI, <https://www.cifi.it/UplDocumenti/AV_Freccia1000/BOMBARDIER%20ETR1000.pdf>; manufacturer
  terms such as <https://www.alstom.com/legal-notice>.
- **Owner:** manufacturers (Alstom, Hitachi Rail) and operators (Trenitalia, Italo, FS Italiane,
  SBB).
- **Access:** public web pages and PDFs.
- **Formats:** HTML, PDF.
- **Update frequency:** irregular.
- **Coverage:** overall lengths and car counts for most fleets (ETR 1000, ETR 500, ETR 700, ETR 610,
  ETR 675, AGV 575, Rock, Pop, Caravaggio); per-car lengths from a primary source only for the
  ETR 1000 (end cars 26,300 mm, intermediate cars 24,900 mm); **door positions for no model**.
  Official sources disagree on some figures (door counts of the ETR 1000, seat counts of the
  ETR 675 and of the Caravaggio), and fleets change over time (new ETR 1000 deliveries).
- **Authentication and rate limits:** none.
- **Licence:** all rights reserved by each publisher.
- **Commercial reuse: unclear.** Documents are protected; whether isolated technical figures may be
  recorded as facts with their source needs a legal opinion.
- **Retention:** not stated.
- **Reliability:** primary for type data; never describes a given run.
- **Alternatives:** [era-eratv](#era-eratv); agreements with operators.
- **RailSpot needs:** rolling stock.
- **Open questions (operators, manufacturers):** door offsets along each car; coach numbering and
  orientation conventions.

### swiss-formation-open-data

Train formation data published as Swiss open data.

- **URLs:** <https://opendata.swiss/en/dataset/formationsdaten>.
- **Owner:** the Swiss open-data platform for mobility.
- **Access:** open-data download.
- **Formats and update frequency:** not examined.
- **Coverage:** the Swiss network; cross-border trains to Italy not checked.
- **Authentication and rate limits:** not examined.
- **Licence:** open use, commercial use allowed (terms of opendata.swiss).
- **Commercial reuse: allowed with conditions** (attribution terms to confirm).
- **Retention:** not examined.
- **Reliability:** official.
- **Why it matters:** it shows that formation data can be published openly; a reference model for
  the formation data RailSpot needs from Italian operators.
- **RailSpot needs:** formation (as a model only).

### passenger-observations

Observations contributed by RailSpot users (for example the coach position seen on a platform),
planned as a fallback where no source exists.

- **URLs:** none. **Owner:** RailSpot users, under future terms of service.
- **Access:** internal; not designed yet.
- **Formats, update frequency, coverage, authentication, rate limits:** not applicable until the
  feature exists.
- **Licence:** terms of service and consent, not drafted.
- **Commercial reuse:** not applicable (RailSpot's own data, subject to GDPR).
- **Retention:** to be defined by a privacy assessment (risk R-07).
- **Reliability:** low per observation; needs aggregation, outlier detection and validation
  (roadmap Sprint 9).
- **RailSpot needs:** formation, platform assignment, platform geometry, station navigation.

### railspot-project-owner

Facts reported by the Project Owner, such as the trip of acceptance scenario AS-001.

- **URLs:** none. **Owner:** the Project Owner.
- **Access:** internal (the master development brief).
- **Formats:** text.
- **Update frequency:** once.
- **Coverage:** one trip: Frecciarossa 8810 coach 9 from Riccione to Milano Centrale, platform 16;
  Frecciarossa 9727 coach 6 from Milano Centrale, platform 13, towards Brescia; 15 minutes of
  theoretical interchange time.
- **Licence and commercial reuse:** not applicable.
- **Retention:** kept as the simulated fixture
  [`as-001.json`](../../data/fixtures/scenarios/as-001.json).
- **Reliability:** reported, unverified; date and times not recorded.
- **RailSpot needs:** none (scenario facts).

### railspot-geometric-engine

The source named by the provenance of positions RailSpot computes: where the cars and doors of a
train are along a platform ([ADR-0014](../architecture/adr/0014-placement-along-a-platform.md)).

- **URLs:** none. **Owner:** RailSpot.
- **Access:** internal: computed for each request, never stored.
- **Coverage:** the calls for which a formation, a platform and a stopping position are known;
  none on 2026-11-29.
- **Licence and commercial reuse:** not applicable; the licences of the inputs apply to them, and
  their attributions travel with every answer.
- **Reliability:** inferred; as exact as its inputs, with no probability attached
  ([validation note](../architecture/GEOMETRIC_ENGINE.md)).

### railspot-passenger-observations

The source named by the provenance of passengers' reports
([Sprint 9](../product/sprints/SPRINT_09.md)): the track a train used at a station, and the platform
sector where its front or a numbered coach stopped.

- **URLs:** none. **Owner:** RailSpot.
- **Access:** internal: reports sent through the web application after the passenger confirms the
  notice; anonymous, with nothing about the person (D-0058).
- **Retention:** twelve calendar months from the minute a report arrives, then deleted by RailSpot
  itself (D-0059).
- **Licence and commercial reuse:** not applicable; the legal opinion of D-0025 is asked to confirm
  that anonymous reports are not personal data and which notice they need.
- **Reliability:** reported, not verified; used in no answer until a later sprint validates them.

### fhwa-mutcd

The U.S. Manual on Uniform Traffic Control Devices, 2009 edition, read on 2026-11-29 at
<https://mutcd.fhwa.dot.gov/htm/2009/part4/part4e.htm>. Section 4E.06 times pedestrian crossings
with a walking speed of 3.5 feet per second, of 3 feet per second for slower pedestrians (paragraph
14), and allows up to 4 feet per second where slower pedestrians can request more time (paragraph
08).

- **Use in RailSpot:** the range from 3 to 4 feet per second (0.9144 to 1.2192 m/s) is the walking
  speed assumed for walking on the level in a connection (Sprint 6). It is a documented
  assumption, not a model validated for Italian stations.
- **Licence and commercial reuse:** a work of the U.S. federal government, not protected by
  copyright in the United States (17 U.S.C. §105); two figures are used with their citation.
- **Reliability:** official design values for signal timing; they say nothing about stairs, lifts,
  luggage or crowds.

## Questions to ask, by owner

| Owner                                   | Questions                                                                                                                                                                                                               |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ministry of Infrastructure, CCISS (NAP) | Licence of the NAP datasets; plans for SIRI and for RFI's static and dynamic platform data due under Delegated Regulation 2024/490; whether Italy used the Art. 2(5) exemption of Regulation 2021/782                   |
| RFI                                     | Access to real-time and platform data under Regulation 2021/782 Art. 10 or a licence; ePIR registration and terms; reuse of its RINF data; platform sectors and stopping marks; composition data; Milano Centrale board |
| ERA                                     | Commercial reuse of RINF data and the attribution text; endpoint rate limits; ERATV terms                                                                                                                               |
| Trenitalia, Italo                       | Licence of their NAP timetables; coach order per run and coach layouts; partner programmes                                                                                                                              |
| Trenord, Regione Lombardia              | Full E015 terms and certification                                                                                                                                                                                       |
| Regione Toscana                         | Version of the CC BY licence                                                                                                                                                                                            |
| Counsel                                 | ODbL strategy; CAD art. 52(2) and the Open Data Directive; database right and scraping; acting as a ticket vendor; reuse of figures from protected documents and from Wikipedia                                         |

Contacting these organisations is the Project Owner's decision; no contact was made.

## Recommendations

1. **Proceed with static data only.** The domain, the database and the station catalogue (Sprint 2)
   can use OpenStreetMap under ODbL, the CC BY regional GTFS feeds and, for development with
   attribution, RINF platform data. Nothing from RINF or the NAP is shown to users before its reuse
   terms are confirmed in writing.
2. **No real-time, platform-assignment or formation feature can be built on a lawful source
   today.** The realistic routes are the NAP once RFI and the operators publish the data due under
   Delegated Regulation 2024/490, an agreement with RFI under Regulation 2021/782 Art. 10 (which
   requires RailSpot to be, or work with, a ticket vendor or tour operator), and data agreements
   with Trenitalia and Italo for coach order.
3. **Plan the fallbacks.** On-site surveys of platform sectors and stopping marks at the pilot
   stations (no source publishes them), and passenger observations with consent (Sprint 9), each
   recorded with the `reported` status until validated.
4. **Treat expiry as data.** The regional timetables expire on 2026-12-12; every imported dataset
   keeps its validity period, and expired data are never shown as current.
5. **Never use** the RFI boards, ViaggiaTreno, the operators' websites or the community feeds as
   data sources, and keep OpenStreetMap-derived data in a separate, attributable layer.
6. **Ask for a legal opinion** on the questions above before the commercial beta (roadmap
   Sprint 12).
