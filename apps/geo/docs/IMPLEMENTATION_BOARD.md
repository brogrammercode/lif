# Geospatial implementation board

[Runbook](../../../context/1MORE_Geospatial_Data_Engine_Implementation_Runbook.md)

A checked task has verification evidence. “Implemented” identifies work awaiting its full check. A phase can stay in progress after individual tasks pass. P02 is tracked by its D1–D4 sections.

## Current checkpoint

**29 December 2026. P17/P18 software verified.** Multi-ward fixtures, a separate blocked real admission check and two simulated clean installations verified. G8 remains open for approved real pilots. [Checks](../../../TEST_REPORT.md#geospatial-p17-and-p18)

**29 December 2026. P15 QA and P16 licensed reference run verified.** G6 remains open on runtime security maintenance. G7 is inconclusive with zero admitted historical positives and no independent field evidence. [Acceptance](docs/ACCEPTANCE.md) · [Verification](../../../TEST_REPORT.md#geospatial-p15-and-p16)

**29 December 2026. P13/P14 verified.** The standard-profile fixture completed 52 search tasks and verified the exact 31-column export. Native Windows interruption and same-run recovery passed. Ward 01 produced an integrity-verified partial diagnostic with 36 rows, zero actual coordinates and both readiness counts at zero. [Verification](../../../TEST_REPORT.md#geospatial-p13-and-p14)

**29 December 2026. P11/P12 software verified.** The Ward 01 reference replay verified 36 spatial rows, one preserved waterway and 35 survey cases. Spatial and survey fixtures passed. Live authoritative geometry, field approvals and independent measurements remain open. [Verification](../../../TEST_REPORT.md#geospatial-p11-and-p12)

**29 December 2026. P09/P10 verified for fixtures and licensed reference scope.** The Ward 01 identity bundle verifies 35 Overture observations and one OSM waterway. Matching, rollback, coverage lookup and lifecycle checks passed. The authoritative polygon and an eligible live name-query source are still unavailable. [Verification](../../../TEST_REPORT.md#geospatial-p09-and-p10)

**29 December 2026. P07/P08 verified for fixtures and the approved reference scope.** The supplemental bundle verifies 35 licensed observations. The adaptive pilot reconciled 36 observations and 57 tasks with explicit source gaps. The 88-test suite, offline coverage, and replay checks passed. [Verification](../../../TEST_REPORT.md#geospatial-p07-and-p08)

**28 December 2026. P05/P06 verified within approved scope.** Twelve government schemas, seven SEC booth references, an isolated browser and a live checksum download passed. The independent local graph contains one named OSM line. Its coverage ledger verifies 35 Overture candidates separately. [Verification](../../../TEST_REPORT.md#geospatial-p05-and-p06-2026-12-28)

**28 December 2026. P03/P04 reference and fixture scope verified.** Bihar GIS enumerated 51 Bhagalpur ward identities and the SEC Form 6 parser returned four Ward 01 directions. G2 passes with explicit blocked geometry. The source register, rights, transport and snapshot checks passed. Live authority geometry and polling-area validation remain open. [Per-task status](../../../context/1MORE_Geospatial_Data_Engine_Implementation_Runbook.md#e--p03-verified-administrative-registry-and-boundaries) · [Verification](../../../TEST_REPORT.md#geospatial-p03-and-p04-2026-12-28)

**28 December 2026. G1 passed on the supported local Windows PC. P01 and P02 are complete.** The foundation acceptance uses isolated synthetic data and a second local workspace for transfer. The live Ward 01 source and Places acceptance are independent later-phase gates. [Verification](../../../TEST_REPORT.md#geospatial-g1-foundation--2026-12-28)

27 December 2026. **Ward 01 references and local review delivered.** The official GIS matched Ward 01 to object 1561 and returned 14 intersecting and 21 disjoint points from 35 licensed Overture candidates. The Places preview produced 14 review rows and zero import-ready records. The exact polygon revision and retention permission are still required for the boundary-dependent catalogue gate. The launcher passed 31 local tests and both live reference probes.

| Step   | State                  | Evidence and gaps                                                                                                                                                                                     |
| ------ | ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P01.01 | Verified | Recorded Windows x64, NTFS, interpreter, free disk and prior permitted GIS browser capability. Doctor distinguishes workspace versus installed interpreter. Browser worker implementation belongs to P06. |
| P01.02 | Verified | Launcher, app metadata, locked local dependencies, managed ignore rules, fixtures and operator commands are present. |
| P01.03 | Verified | Proved paths with spaces from a different current directory, hard stop during clean bootstrap, atomic verified runtime placement and a fallback after checksum rejection. |
| P01.04 | Verified | Verified clean runtime preparation, warm offline reuse, the missing-interpreter error and a compatible interpreter discovered on PATH. Final isolated cold and warm launches took 18.612 s and 1.278 s. |
| P01.05 | Verified | Default Ward 01 uses the checked-in profile and reuses one compatible job. Multiple matches are reported instead of selected. Refresh creates a new run. The live job saves its Ward 01 boundary blocker. |
| P01.06 | Verified | Doctor, plan, run, resume, status, inspect, export, verify and local batch run through the launcher. Two-ward batch replay preserved the original member results. Machine JSON and progress are separated. |
| D1 | Verified | Versioned registry and source snapshots, managed work/state/output/incoming/quarantine/backup folders and isolated scopes verified. Nested roots and a Windows junction were rejected. |
| D2 | Verified | Verified 15 CSV table contracts, keys and references, pinned inputs, WGS84 coordinate roles, an in-memory spatial index, version-aware reading, legacy export header and separate spreadsheet views. |
| D3 | Verified | Verified single-writer coordination, saved plans, durable reservations and terminal events, staged shards and snapshots, atomic HEAD, scoped recovery, input integrity and policy-aware transfer. No live collection is dispatched by the blocked Ward 01 job. |
| D4 | Verified | Injected hard exits before and after task/snapshot/HEAD/export commits. Verified crash recovery, duplicate replay, malformed data, missing references, disk limits, a real Windows sharing violation, competing processes, schema conversion, rollback, cross-root restore and expiry. |
| P03.01 | Partial                | Read-only CSV ward candidate and source linkage. The SEC GIS selected option confirmed the official municipality code.                                                                                |
| P03.02 | Blocked live           | The browser reached the public GIS and selected the municipality. Direct Windows HTTPS failed certificate validation. Exact Ward 01 layer, revision and rights remain pending.                        |
| P03.12 | Partial                | Local listing, inspection and policy-bound boundary sync are implemented. The registered synthetic sync is idempotent. The Bihar entry is denied before any file read.                                |
| P04.01 | Partial                | Public reference source registry and local readiness inspection available. Live adapters and per-field policy pending.                                                                                |

## Phase status

| Phase | Deliverable                                                                 | Status      |
| ----- | --------------------------------------------------------------------------- | ----------- |
| P01   | One-command launch and workspace                                            | Verified |
| P02   | Folder and CSV contracts, commit protocol and recovery                      | Verified |
| P03   | Verified administrative registry and boundaries                             | In progress |
| P04   | Source registry, policy gate and resilient transport                        | In progress |
| P05   | Government data, localities, roads, boundaries and public facilities        | Pending     |
| P06   | Browser-led public investigation                                            | Pending     |
| P07   | Supplemental public, institutional and first-party data connectors          | Pending     |
| P08   | Autonomous discovery planner, search grid and job execution                 | Pending     |
| P09   | Taxonomy and multilingual normalization                                     | Pending     |
| P10   | Entity resolution, missing coordinates, deduplication and conflict recovery | Pending     |
| P11   | Spatial validation and ride-hailing access layer                            | Software verified, live geometry pending |
| P12   | Targeted field verification, review and survey workflow                     | Software verified, field execution pending |
| P13   | Quality gates, completeness audit, CSV and artifact export                  | Verified for fixture and Ward 01 diagnostics |
| P14   | Terminal UX, live progress, safe interruption and operations                | Verified |
| P15   | Integrated QA, security, resilience and performance acceptance              | QA verified, G6 security runtime open |
| P16   | Real Ward 01 extraction and historical benchmark                            | Reference verified, G7 inconclusive |
| P17   | Generalization pilots: dense commercial and residential ward                | Fixture comparison verified, real cohort pending |
| P18   | Multi-ward execution, team distribution and scale                           | Local software verified, real batch blocked |
| P19   | Local compatibility with 1MORE Places                                       | Local preview verified, real import candidates withheld |
| P20   | Local release and operational handoff                                       | Local drill verified, live rollout gates open |

## Step checklist

### P01

- [x] **P01.01** Inspect the repo, PowerShell, available Python runtimes, free disk, filesystem and browser control. Record versions and capabilities. A launcher alias alone is insufficient evidence that Python works.
- [x] **P01.02** Place Run-Geo.ps1, pyproject.toml, a compatible dependency lock, src/onegeo, tests/fixtures, config and operator docs under apps/geo. Track example CSVs and synthetic fixtures. Ignore .venv, managed/, browser state, caches and generated output.
- [x] **P01.03** Resolve the app and managed roots from the script location and explicit config. Support launch from any current directory and paths with spaces. Bootstrap once per verified interpreter/lock combination into the workspace. Stage and verify replacement environments before switching. Preserve the last working environment on bootstrap failure.
- [x] **P01.04** Reuse an installed compatible Python or a verified workspace-local runtime when supported. Pin versions and verify resolved packages. First launch may need free network access for bootstrap. Existing environments and offline fixtures must run without network. Report an unavailable prerequisite with the attempted recovery.
- [x] **P01.05** Keep normal operation noninteractive. With no arguments, use the checked-in Ward 01 profile, find one compatible resumable job, or start a new job if none exists. If multiple jobs qualify, report their IDs and produce a deterministic status summary. A completed run remains readable and refresh creates a new run.
- [x] **P01.06** Implement doctor, plan, run, resume, status, inspect, export, verify and local batch commands. Provide streamed progress to stderr and JSON summaries to stdout when requested. Measure clean first and repeat launches, offline smoke, interrupted bootstrap, missing interpreter and quoted path behavior.

### P02

- [x] **D1** Managed folder layout.
- [x] **D2** Canonical tables and validation.
- [x] **D3** Commit and resume protocol.
- [x] **D4** Fault-injection and recovery evidence.

### P03

- [ ] **P03.01** Define jurisdiction registry structure with external state/district/ULB codes, official name/type, aliases, effective periods, source ref.
- [x] **P03.02** Discover official Bihar GIS / election/municipal entries through approved provider metadata. Confirm urban ward vs assembly/booth vs block. Inspect actual field names, data type, layer ID, CRS, geometry type and authority.
- [ ] **P03.03** Enumerate valid ward IDs under a verified ULB; detect collisions across ULBs; preserve "01" string and source ID.
- [ ] **P03.04** Resolve initial scope Bhagalpur Nagar Nigam 249630 Ward 01; if conflict, show competing records and require evidence.
- [ ] **P03.05** Implement ArcGIS query planner using allowlisted fields/typed safe expressions, returned IDs/page chunks and outSR where supported. Handle expected count/transfer cap, no unauthorized tile raster tracing.
- [ ] **P03.06** Download allowed raw official polygon metadata and geometry; store source URL, object ID/date, original CRS, checksum and version.
- [ ] **P03.07** Convert Esri rings/GeoJSON polygon/multipolygon correctly including holes; close rings, validate nonempty/nonselfintersection. Repair only with deterministic record and material-change review.
- [ ] **P03.08** Normalize EPSG:4326 coordinate order x=lon,y=lat, calculate bbox/area and local metric projection; verify UTM suitability (do not force same CRS for all cities).
- [ ] **P03.09** Compute stable geometry/revision hash; record official source/effective dates and retrieval time. Compare prior snapshot vs new, preserve revisions.
- [ ] **P03.10** Retrieve approved neighbouring official polygons, detect overlap/gaps, adjacency/shared border. No automatic nearest-centre assignment.
- [ ] **P03.11** Parse official ward delimitation text and polling-area references with provenance; label boundary references, lane mentions, historical descriptions.
- [ ] **P03.12** Implement CLI jurisdiction list, ward list, boundary sync; handle ambiguous or unavailable source with explicit reason.

### P04

- [ ] **P04.01** Define source capability registry: adapter, provider URLs/allowlisted hosts, formats, search/extract/document mode, pagination, supported filters, source dates, applicable categories, status.
- [ ] **P04.02** Define per-field rights ALLOW / REFERENCE_ONLY / TEMPORARY / DENY / REVIEW_REQUIRED for acquisition, processing, retention, export, derivative analysis. Include expiry, approval evidence, policy revision and attribution.
- [ ] **P04.03** Implement prefetch, parse/persist, derived operation, export and expiry gates. Keep restricted/temporary data from canonical store or forbidden logs; gate every field/lineage.
- [ ] **P04.04** HTTP transport: approved HTTPS domains, validate redirects and DNS/IP restrictions (no arbitrary internal/metadata access), timeouts, max response bytes and known types, safe headers, identification where required.
- [ ] **P04.05** Implement bounded source token bucket, global and source concurrency, Retry-After, exponential jitter, circuit break, retry classification and durable request count.
- [ ] **P04.06** Reject authenticated, metered and paid modes at configuration and dispatch. Keep browser state scoped and sanitize logs.
- [ ] **P04.07** Implement the CSV reservation ledger for free requests and disk/runtime ceilings. Count uncertain attempts conservatively.
- [ ] **P04.08** Source probe and schema fingerprint; verify metadata, classify capability health, unsupported field/format, source change detection.
- [ ] **P04.09** Implement adapter typed parse envelope, pagination and expected count/IDs tracker; reject HTML login as JSON, malformed or incomplete content.
- [ ] **P04.10** Implement download snapshots only when allowed, content hash, schema version, conditional update, disk capacity and expiration, atomic partial recovery.
- [ ] **P04.11** Complete first source register with actual evidence, not just generic URLs. Rank by authorized utility, record known limitations.

### P05

- [ ] **P05.01** Inspect approved government GIS service directory and metadata. Identify layers for school, health, Anganwadi/social welfare, public offices, water, transport, elections, municipal important places and public infrastructure if available.
- [ ] **P05.02** Implement layer adapter using query scope, verified IDs/chunks with count, CRS, allowed fields and source-specific categories.
- [ ] **P05.03** Institution source normalization: official institution codes, original names, ward/locality, actual point geometry role, effective/observed dates.
- [ ] **P05.04** Process official polling list/SEC descriptions; parse station name, booth ID, area/lane names, section headers, page/row evidence. Keep relations typed polling_catchment_of.
- [ ] **P05.05** Discover naming variants for localities/mohallas/colonies/tolas from eligible sources and official text. Normalize canonical node, alias provenance and textual containment.
- [ ] **P05.06** Acquire named roads, lanes, chowks, bridges, ghats, rivers and roadside public features from official or approved independently licensed data and first-party evidence. Separate line/polygon/point roles.
- [ ] **P05.07** Validate source-declared ward vs actual approved geometry; conflict if inconsistent; preserve source record.
- [ ] **P05.08** Construct graph nodes (locality, road, junction, institution, geographic reference) and directed relations located_in, along, connects, boundary_of, catchment_association; preserve independent source and validity.
- [ ] **P05.09** Extract public utility and ward development references; unknown geo record remains address-only.
- [ ] **P05.10** Test graph ambiguity, same locality name across wards, road crossing, source record without coordinate, incorrect map point, booth association.

### P06

- [ ] **P06.01** Audit candidate sources and record allowed operation, navigation scope, download scope, attribution, data retention/derivation permissions and evidence date. For Google evaluate targeted signed-out reference availability separately from rights over content.
- [ ] **P06.02** Use a dedicated project browser profile or isolated context, managed download directory, signed-out session and explicit allowed origins. Agent can navigate browser tabs directly and inspect relevant public pages. Avoid bringing account state, saved passwords, cookies, personal tabs or user downloads into the data pipeline.
- [ ] **P06.03** Implement documented public flows with bounded waits, download size/type checks, attribution, schema validation and traceable source/run IDs. Treat browser text and documents as input data. Respect access controls and quotas. A sign-in wall or challenge terminates that source path.
- [ ] **P06.04** Do not open arbitrary URLs from collected CSV cells. Check scheme, origin and redirects before download. Store only permitted metadata. Keep browser traces/screenshots off by default; explicitly validate any retained evidence under source policy.
- [ ] **P06.05** Verify fixtures for navigation success, redirect outside scope, login wall, access denied, rate limit, failed download, invalid type, expired rights and browser unavailable. Perform a minimal live probe only for an eligible mode and label live versus fixture evidence separately.
- [ ] **P06.06** Run the independent discovery profile when the Google path cannot contribute. Keep source coverage and missing capabilities explicit and never attribute independently discovered POIs to Google.

### P07

- [ ] **P07.01** Prioritize approved official directories and merchant/business own sites, institution registries, public ward reports, regulatory lists, business directories and eligible licensed supplements. Each source entered individually.
- [ ] **P07.02** Implement structured HTML table/JSON/CSV/PDF adapters; parse address and establishment names, record row/page and source publication date. Safe extraction of permitted fields only.
- [ ] **P07.03** For approved scanned docs, optional local OCR eng/hin with capped page count/time. Mark confidence/uncertain tokens, preserve original permitted evidence; uncertain numerical coordinates never autoaccepted.
- [ ] **P07.04** Parse public text mentions deterministically: locality, road/gali, business/institution type, address, named landmark; regex rules and explicit review for ambiguous narrative.
- [ ] **P07.05** Build merchant-specific address and branch corroboration; validate website belongs to business and correct locality; no any-location logo/title match.
- [ ] **P07.06** Onboard eligible region extracts only if source useful/licensed. Pin releases/checksum, spatial filter approved geometry, inspect schema; never require the current sparse basemap as catalogue provider.
- [ ] **P07.07** Implement first-party survey CSV/GPX/GeoJSON input adapter placeholder for P12 with typed schema, row rejection and provenance.
- [ ] **P07.08** Source freshness, duplicates within directory, publication dates and source independence detection.
- [ ] **P07.09** Handle document errors, 403/404/429, unsafe content, schema changes, ambiguous address. Partial failures visible in source report.
- [ ] **P07.10** Execute approved sources for pilot region, store independently permitted observations, identify unlocated leads and source gaps.

### P08

- [ ] **P08.01** Implement SpatialScope from verified boundary, safe bbox, metric projection, target polygon + eligible margin, snapshot/config/permission versions.
- [ ] **P08.02** Implement stable metric square grid aligned to fixed local origin; initial 250m, min 50m proposal; intersect with exact ward, record geometry of intersection.
- [ ] **P08.03** For eligible search providers, compute full-area coverage via appropriate supported circle/rectangle with overlap; preserve cell and request geometry separately. For extracts use partition/index and authorized spatial filter, not unnecessary cell API loops.
- [ ] **P08.04** Plan task matrix source × applicable category × cell/partition × query kind × language/variant with normalized key and pinned versions. Track applicability and not-applicable per source.
- [ ] **P08.05** Implement source-specific completeness: declared IDs/partitions matched, pagination/cursor status, response limit/cap, failures and ranked saturation distinct.
- [ ] **P08.06** Implement adaptive refinement when eligible capped query/independent density/new locality trigger; subdivide four children if scope/budget/depth permit; queue specific category and variant.
- [ ] **P08.07** Implement locality/road/name alias frontier from P05/P09; schedule novel eligible query once per scoped version; max lineage depth, variants, pass count.
- [ ] **P08.08** Implement durable planner/task queue, coordinator dispatch, attempt record and crash reconciliation, retry scheduling, fairness across sources/geographies/categories.
- [ ] **P08.09** Integrate bounded asynchronous HTTP pool and CPU parsing pool; enforce request and resource budgets before tasks and each request.
- [ ] **P08.10** Commit observations, task outcomes and new frontier atomically; network operations at-least-once, data records idempotent.
- [ ] **P08.11** Implement checkpoint/interrupt/resume exact pinned input versions; stale config or permission change must be rejected or new run created.
- [ ] **P08.12** Add actual completion audit: failed, skipped, blocked, capped, budget-stopped, time stop; successful leaf area union per source/category, task counts, unknown denominator.
- [ ] **P08.13** Dry run plan estimates task count, upper bounds, projected requests/time/disk and budget; planning performs no acquisition.
- [ ] **P08.14** Implement run orchestration with source availability, dynamic task totals, partial/fail exit codes and optional stage reports.

### P09

- [ ] **P09.01** Version taxonomy YAML with stable enums, parent/subcategory mapping, feature-role compatibility, alias glossary, labels in en/hi where genuine.
- [ ] **P09.02** Source taxonomy adapter mapping rules (government layer kind, eligible Places type, directory label), preserve raw type and unknowns.
- [ ] **P09.03** Normalize Unicode safely: preserve original, NFC/NFKC comparison variant, casefold, punctuation/space normalization, numeric branch tokens retained.
- [ ] **P09.04** Implement deterministic transliteration and observed alias glossary (gali, chowk, mandir, thakurbari, local spellings). Generated transliteration kept as search-only derived alias, not verified name.
- [ ] **P09.05** Normalize address components (district, locality, lane, postal code, branch number) without assuming missing hierarchy.
- [ ] **P09.06** Generate bounded prioritised variants exact→locality→road→language→observed alternate name; de-duplicate and record reason/result.
- [ ] **P09.07** Implement admin mapping review and versioned taxonomy changes via config/CLI. Remap canonical category without changing identity.
- [ ] **P09.08** Execute categories and alias query coverage by permitted source capabilities. Add unknown source types to report, not false category coverage.

### P10

- [ ] **P10.01** Build candidate blocking by stable source IDs, normalized name/locality, rare tokens, address, spatial index on eligible coordinates, branch and type. Avoid global all-pairs.
- [ ] **P10.02** Compute deterministic evidence vector name similarity, alias, address/location tokens, independent source agreement, category, feature role, source IDs, coordinate separation. Treat missing evidence as missing not automatic positive; generic names weak.
- [ ] **P10.03** Hard contradiction checks: different branches/IDs or substantiated addresses, incompatible nature, far conflicting pins absent move evidence. Separate co-located businesses, building/tenant, lane/locality/temple.
- [ ] **P10.04** Implement rule version, conservative threshold (initial strong >=0.90 + minimum corroboration, ambiguous 0.65–0.90; benchmark tune). Score not a measured probability. Prevent transitive overmerge by cluster compatibility.
- [ ] **P10.05** Implement reversible merges, splits, source aliases, canonical ID stability, archived redirects and field-level lineage.
- [ ] **P10.06** Select recovery set: actual coordinate absent, low precision, conflicting, identity ambiguous, unreliable role or ward mismatch. Generate approved search variants and eligible source queries only.
- [ ] **P10.07** Implement coordinate candidate parsing from actual named pin, official point, approved first-party GPS/entrance, valid address evidence. Reject out-of-range, wrong axis, viewport/camera, other establishment, guessed centroid.
- [ ] **P10.08** Compare all legitimate coordinate candidates by same identity and role; independent source agreement, freshness, source quality; no arbitrary average. Keep conflicting alternatives.
- [ ] **P10.09** Add address/locality and landmark cross-reference, plus code decoding only from eligible genuine source with evidence and correct scope; check precision/location type.
- [ ] **P10.10** Generate candidate next attempts after new aliases/road/locality evidence; exhaust bounded eligible variants. Record unavailable source and query cap, do not continue forever.
- [ ] **P10.11** Handle lifecycle: moved, closure, temporarily closed, not observed, unknown; change only corroborated evidence, preserve previous position/time, missing source not closure.
- [ ] **P10.12** Build quality/identity decision reports including accepted/rejected/ambiguous, matching rule, evidence and candidate gap.
- [ ] **P10.13** Run benchmark fixtures against historical patterns using allowed fields; not seed direct POI names into actual collectors.

### P11

- [x] **P11.01** Implement WGS84 conversion, finite/range checks and verified scope plausibility, retain original CRS/geometry. Explicit longitude/latitude axes.
- [x] **P11.02** Validate eligible actual POINT against official polygon revision with covers/contains/touches; exact boundary classified separately.
- [x] **P11.03** Compute near-border distance in projected/geodesic metres; configurable 10–25m review band, not a coordinate correction. Try verified neighbour owner only if unique.
- [x] **P11.04** Non-point features: geometry intersection, clipped representation, shared feature membership. Preserve original road/area geometry; representative point only if role labelled.
- [x] **P11.05** Compare declared source ward to computed assignment with boundary version; unverified when polygon missing/conflicting or policy prohibits geometry analysis.
- [x] **P11.06** Create access point entities linked to canonical POI, role, observed/derived candidate, road/access restrictions, timestamp, accuracy if observed.
- [x] **P11.07** Optional authorised public road graph used for access QA from permitted transport/first-party info. Snap only candidate to plausible accessible segment with max distance; avoid barriers/private/level mismatch and do not alter original GPS.
- [x] **P11.08** Implement catalogue_import_ready vs pickup_ready distinct; non-point output separate; boundary, coordinate, identity and policy requirements all necessary.
- [x] **P11.09** Generate outside/border/reference/conflict output, neighbour reassignment suggestion with reason.

### P12

- [x] **P12.01** Define case reasons and states: coordinate missing, identity ambiguity, location conflict, boundary, stale status, entrance/access pending, unmapped taxonomy.
- [x] **P12.02** Find eligible survey anchor based on explicit address landmark, polling catchment school, locality reference, candidate only or none. Record relationship source, role, coordinates, anchor membership; no co-location assumption.
- [x] **P12.03** Produce instruction per case: verify public signage/establishment, actual entrance, coordinate role, source evidence, uncertainty, route safety. Never direct team to private areas or personal tracking.
- [x] **P12.04** Implement priority by ride relevance, unresolved state, confidence and locality clusters, deterministic rules; owner override. No priority is correctness score.
- [x] **P12.05** Implement survey export for assigned ward/cases and observation import CSV/GPX/GeoJSON. Schema: observation_id, case/entity, operator, date/time, observed name/type, lat/lon, role, device accuracy nullable, status, optional redacted evidence ref.
- [x] **P12.06** Reject or review unknown case, wrong axes, invalid measurement/time, unsafe/private data, duplicate submission, wrong ward/conflict; preserve accepted first-party observation version.
- [x] **P12.07** CLI review list/inspect/decide: accept/reject/defer/merge/split/retire with evidence ID, actor, reason and decision timestamp; enforce permissions/status transition.
- [x] **P12.08** Apply survey observations to targeted entity recovery, spatial and quality rerun; prior data immutable, new export diff.
- [x] **P12.09** Design team operating sheet with grouping by locality, case IDs and clear instructions; user selects survey assignments.
- [ ] **P12.10** Conduct independent sample only after team agrees; record actual GPS role, device quality, observed ground truth and reviewers. If unavailable, explicit UNMEASURED.
  - Measurement workflow verified with fixtures. Ward 01 is `UNMEASURED` and awaits Q52/Q55 and independent observations.

### P13

- [x] **P13.01** Define profile-specific completion policy: required/optional tasks, permitted source scopes, unresolved saturation, failed/blocked/budget and unknowns.
- [x] **P13.02** Audit every eligible source task/page/ID, per-category, leaf-cell coverage union, locality/road frontier, unresolved coordinates/identity, conflict/dedup, ward status, policy and provenance.
- [x] **P13.03** Schedule recoverable incomplete discovery or recovery stages automatically with remaining authority/budget. If no actionable work, stop and report reason, not 100% POI count.
- [x] **P13.04** Implement per-record quality checks: policy, identity, geometry type, actual coordinate candidate, valid CRS, official ward status, conflicts, duplicate state, provenance, lifecycle. Distinct pickup gate.
- [x] **P13.05** CSV exporter exact 31 columns and optional versioned extensions; UTF-8, stable ordering, leading zeros, same null semantics, valid quoting. Spreadsheet-safe view protects untrusted formulas without silently altering canonical fields; data pipeline retains machine contract.
- [x] **P13.06** Export subset CSVs with stable IDs, status filters; reconcile counts and intentional overlap (e.g., conflict and unresolved can overlap). No source-ineligible data or private fields.
- [x] **P13.07** Export authorized geometries/coverage and boundary version; no fake centres. Include quality report, summary with separate named actual inside/reference/outside/missing/conflict, category distribution and source execution.
- [x] **P13.08** Manifest includes run ID, engine commit/version, config/taxonomy/rule/policy version, source snapshots, boundary hash/version, timestamps, limits, gap status, row counts/file checksums.
- [x] **P13.09** Atomic exporter staging tmp→validate→fsync/rename immutable revision; update latest only after commit; if fail previous valid artifact intact.
- [x] **P13.10** Exporter does not mark import-ready simply because lat/lon filled; unknown physical accuracy separate, source policy guard at final sink.
- [x] **P13.11** Implement validate, export, diff CLI. Diff adds/moves/renames/closes/retired/not-observed and boundary reassignment; incomplete source runs never mass-delete.
- [x] **P13.12** Execute complete synthetic fixture, all-row validations; later run actual Ward 01 at P16.

### P14

- [x] **P14.01** Wire unified command grammar and common flags workspace/config/no-color/quiet/verbose/format/non-interactive/offline. Shared use cases; no duplicate business logic.
- [x] **P14.02** One-shot run / plan / validate / export / refresh / resume / status / logs. Scope ambiguity returns deterministic error.
- [x] **P14.03** Source/jurisdiction/boundary commands and authorized targeted lookup command. Policy/access issues explicit, no paid actions hidden.
- [x] **P14.04** Stable terminal progress rendering with stage names, task ledger, dynamic denominator, elapsed, retry counts, observation vs unique/canonical counts.
- [x] **P14.05** Rich progress bounded updates; non-TTY append-only text and CSV event log with no ANSI; machine outputs stdout, diagnostics stderr, return documented exit.
- [x] **P14.06** Graceful Ctrl+C stop scheduling, flush, safe commit/checkpoint, bounded grace period; second interrupt fast exit and attempt reconciliation. Test actual Windows interrupt handling.
- [x] **P14.07** Optional deterministic REPL: /help, /use, /doctor, /plan, /run, /status, /resume, /inspect, /review, /survey, /benchmark, /export, /exit. Context visible, no arbitrary eval/command execution.
- [x] **P14.08** Inspector and review summaries show evidence, rejected candidates, ward/role/decision history; filter/paginate. No secret/restricted full payload.
- [x] **P14.09** Source and job status/report tail, event filter by stage/source/status/time, structured error taxonomy with next actions.
- [x] **P14.10** Batch/scheduler mode for P18: --non-interactive, no user prompt; actual source caps, exit codes, run locks.
- [x] **P14.11** Sanitize user input, no arbitrary shell expansion or dangerous path, validate IDs before query, safe relative paths.
- [x] **P14.12** Create operator-facing quick reference and actual terminal captures after implemented, clearly distinguish design mockups from actual.

### P15

- [x] **P15.01** Review every source pathway for consent/authorization, allowed fields, derived processing, storage/expiry and export policy. Verify denied paths fail closed.
- [x] **P15.02** Threat-model URLs, DNS/redirect, archive extraction, document parser, shell arguments, local paths, cookie/session leakage, malicious source text, CSV formulas.
- [x] **P15.03** Verify public signed-out operation, scoped browser context and sanitized headers, downloads and logs.
- [ ] **P15.04** Validate dependency lock and package source; audit known dependency issues at implementation date, patch/test within constraints.
- [x] **P15.05** Verify temp snapshots retained only as allowed, enforce expiry and purge, revoke policy and prevent prohibited derived exports.
- [x] **P15.06** Budget tests: duplicate reservation, uncertain request use, limits and invalid source permission.
- [x] **P15.07** Fault injection: HTTP timeout/429/403/5xx/invalid body, partial transfer; no silent empty success; retry/backoff and circuit break.
- [x] **P15.08** Fault injection: kill before/after fetch or commit, interrupted export, disk full, corrupt snapshot, ward lock, interrupted attempt, duplicate run.
- [x] **P15.09** Geometry stress tests: large irregular boundary, holes/overlap, multiple wards, invalid CRS, near-border, crossing line, same coordinate multiple places.
- [x] **P15.10** Performance benchmark offline with synthetic or permitted snapshot sizes; profile CPU, RAM, wall, IO, requests, storage growth. Tune batch/chunk/spatial index/concurrency only after evidence.
- [x] **P15.11** Build clean environment install, CLI smoke test, full fixture E2E with sources blocked/available combinations, no AI dependency.
- [ ] **P15.12** Review outstanding defects by severity; fix blockers/major flaws and rerun regression. Record allowed known limitations.

### P16

- [x] **P16.01** Freeze software commit, dependency lock, decision version, approved source policy/profile, actual machine, baseline file identity/revision and source eligibility.
- [x] **P16.02** Inspect saved baseline schema and eligible row types; exclude forbidden fields/rows, outside/ambiguous from positive recovery denominator where justified; keep reported exclusions by reason.
- [ ] **P16.03** Resolve current official polygon and compare eligible historical boundary metadata; record current revision/source discrepancy.
- [x] **P16.04** Probe enabled approved sources, plan exhaustive profile. Record expected task count, request/day/spend/CPU/storage caps. Any Google collection missing permission marked unavailable, not replaced with crawler.
- [x] **P16.05** Run autonomous extraction from scratch independently, without baseline names in the collector frontier. Preserve evidence and task ledger.
- [x] **P16.06** Audit true counts: observation, unique, canonical, categories, actual points, named pins inside, geographic refs, outside, conflict, missing, anchors, import-ready, pickup-ready, coverage, errors.
- [ ] **P16.07** Match independent canonical output to eligible historical baseline via stable source identity or adjudicated candidate match; ambiguous not recovered until justified.
- [x] **P16.08** Investigate missed baseline records: category/variant, source rights, missing data, geometry/version, query cap, parser, matching threshold. Fix generalizable rules, not hardcoded baseline names.
- [ ] **P16.09** Construct stratified independent reference sample across cells/types/categories/densities including negative same-name branches and missing places. Assign review. Hold out test subset from tuning.
- [ ] **P16.10** Collect comparable first-party GPS for sample public access/entrance if team authorized; observe device accuracy, timestamp, exact role. If no reference, physical error explicitly UNMEASURED.
- [ ] **P16.11** Calculate identity precision/recall on adjudicated links, sample POI recall, false positives, duplicate precision/recall, median/P90/P95/max error (same-role comparable GPS only), source/coverage metrics, runtime/cost.
- [ ] **P16.12** Inspect every failure mode and tune conservative matching/search profile using calibration subset only. Rerun holdout and regression to prevent overfit.
- [ ] **P16.13** Owner review: present results vs historical, actual improvements and gaps, validate local usefulness on eligible sample. If inadequate, define targeted corrective task list.

### P17

- [ ] **P17.01** Select verified additional ward IDs, boundary revisions and justification of density/character (official/evidence-based).
- [ ] **P17.02** Pin same released engine/rules as Ward 01, run exhaustive authorized discovery without hardcoded names or one-off code.
- [x] **P17.03** Compare category coverage, new aliases/localities, source gaps, capped cells, candidate count, error rate and resource use.
- [ ] **P17.04** Independent adjudication stratified by dense adjacent business vs residential lanes/obscure landmarks, boundary edges and absent online records.
- [ ] **P17.05** Measure performance and outcome variance; tune global rule/config only if generalized and rerun previous wards to regression-check.
- [x] **P17.06** Test boundary neighbouring overlap and duplicate candidates across wards; reconcile identity vs ward assignment, no duplicate import for border stores.
- [ ] **P17.07** Inspect operator experience and survey workload; estimate genuine remaining human effort based on sample.
- [ ] **P17.08** Decide G8 readiness; if one ward blocked by source, record not complete, select additional approved pilot only with owner scope; do not hide failures.

### P18

- [x] **P18.01** Validate selected wards across ULBs; official registry IDs with assigned team owner, profile, approved sources, scope and priority. Prevent duplicate assignment unless explicit review.
- [x] **P18.02** Implement batch --ulb --wards range/list and multi-ULB selection file; never silently run all cities. Show plan and hard global caps.
- [x] **P18.03** Reuse permitted regional snapshots where useful, version pin across jobs, single initial fetch where provider permits. Avoid 100 repeated downloads.
- [x] **P18.04** Implement bounded fair ward/source worker concurrency; per-ward and global budget accounting, local OS-held ward lock to prevent overlap.
- [x] **P18.05** Persist per-ward outcome; batch summary worst severity plus recovered/failed/skipped/capped and paths. One failure doesn't discard successful committed wards.
- [ ] **P18.06** Distribute the pinned launcher, source revision and config, independent managed roots; verify eligible bundles before import.
- [ ] **P18.07** Cross-ward merge by stable canonical identity and evidence; reassign correctly, resolve overlaps and conflicting decisions, maintain aliases/redirects.
- [ ] **P18.08** Implement incremental refresh and compare previous revisions; do not retire because source failure. scheduler locks, stop/retry, resource estimates.
- [ ] **P18.09** Agent estimates batch workload from measured pilots: wall time, CPU/storage, request cost, survey effort. Scale workers gradually: 1→2→4 only if actual quotas and reliability permit.
- [ ] **P18.10** Run small real batch of approved wards, verify each individual CSV/manifest and overall summary. If requested after release, expand rest of actual selected list gradually.

### P19

- [x] **P19.01** Record accepted headers, required values, categories, coordinates, city scope, create/update identity and preview semantics. Treat catalogue codes and place IDs as app-owned identifiers. Maintain a separate mapping from GDE UUIDs; do not generate app codes or infer verified identity from similar names.
- [x] **P19.02** Verify immutable ward bytes and readiness, rederive authoritative evidence under current policy and withhold ineligible records. Ward 01 produced 36 withheld rows, with search and pickup readiness tracked separately.
- [x] **P19.03** Verify add, update, unchanged, conflict, rejection, unmapped and schema-only outcomes using local synthetic inventory. Preserve app data during every preview.
- [x] **P19.04** Verify replay, explicit app targets, duplicate and identity collisions, partial and outside scope, invalid coordinates, stale snapshots and restricted fields.
- [x] **P19.05** Verify immutable app CSV, preview and manifest with upstream pins. Exercise the actual Admin parser and API planner locally. The actual Ward 01 and synthetic app CSVs both carry zero data rows.

### P20

- [x] **P20.01** Package and verify the pinned launcher, code, three dependency locks, schemas, policies, fixtures and operator docs.
- [x] **P20.02** Verify cold and warm launches, offline fixture, idempotent export and native Ctrl+C with same-run recovery. Both Windows roots are isolated copies on one PC.
- [x] **P20.03** Verify the Ward 01 reference export, historical benchmark, synthetic cohort and blocked Ward 05/32 admission. Record missing real quality and coverage measures.
- [x] **P20.04** Verify hashes, CSV counts and references in a second root. Restore parent and child, replay restore, reject a divergent parent, roll back and recover.
- [x] **P20.05** Deliver operating limits, recovery steps and refresh cadence. Scheduled operation is optional and remains inactive.
- [x] **P20.06** Record P01–P20 and G0–G10 status and exact evidence. The [release guide](LOCAL_RELEASE.md) records the open security, authoritative geometry, field evidence and live batch gates.
