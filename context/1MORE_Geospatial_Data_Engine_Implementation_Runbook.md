# 1MORE Geospatial Data Engine — End-to-End Implementation Runbook

**Revision 2 · 27 December 2026 · Implementation specification**

[Companion architecture](1MORE_Geospatial_Data_Engine_Architecture.md) · [1MORE place requirements](../MASTER_PLAN.md#approved-requirements-and-acceptance)

The architecture supplies the domain model, sourcing, discovery, spatial validation and quality requirements. This runbook applies the owner’s latest decisions to delivery, browser operation, persistence and rollout. Where the architecture proposes database persistence, paid or authenticated sources, packaged products, hosted deployment or live staging, use the execution boundaries below. Commands and artifacts are implementation targets.

## Read first

- Run from the existing Lif workspace under **apps/geo** with one PowerShell command. The first run prepares pinned local dependencies and then processes the configured ward. Subsequent launches reuse the environment and resume a compatible interrupted run.
- Durable engine records live in managed folders and CSVs. GeoJSON carries geometry. Small JSON manifests record revisions and hashes, and Markdown carries human-readable reports. All are ordinary files. State, queueing, analytics and local import validation use this same storage model.
- The agent operates the browser and PC directly for supported project work. The runtime uses unattended public-source connectors and a scoped browser worker where permitted. Free, signed-out access only. Independent sources keep the run useful when a channel is unavailable.
- Start with Bhagalpur Nagar Nigam / Ward 01. Resolve the jurisdiction and ward against official evidence before live collection. Expand to verified urban Bhagalpur, Habibpur and Sabour as applicable. Around 100 wards is a capacity goal.
- Preserve the historical 31-column CSV and separate actual coordinates, survey anchors, entrances and road/area geometry. Report evidence gaps and completeness against the executed plan.
- Produce local 1MORE-compatible handoff files and a read-only comparison report. Actual use of the existing app import and publication flow is outside this execution scope.

## Implementation status and evidence

**29 December 2026. Open-gate follow-up.** G6 passed for the upgraded local runtime after 134 tests, a clean launcher isolation drill, and the signed-out browser check. A disposable Windows scheduled task completed the offline fixture and was removed. Fresh boundary admission blocked wards 01, 05 and 32. A new real-admission check for wards 05 and 32 blocked both before collection. The approved Ward 01 OSM extent scan again found zero selected candidates. [Runtime acceptance](../apps/geo/docs/ACCEPTANCE.md) · [Live dependencies](../apps/geo/docs/LOCAL_RELEASE.md#inputs-for-the-live-acceptance)

**29 December 2026. P19 and P20 local acceptance verified.** The actual Places parser and planner validated synthetic comparison. Ward 01 produced 36 withheld rows and zero app candidates. The initial 131-file release passed two 133-test runs and a two-root transfer, rollback and recovery drill on one Windows PC. G7, G8 and live Places admission remain open. [P19](#u--p19-local-compatibility-with-1more-places) · [P20](#v--p20-local-release-and-operational-handoff) · [Checks](../TEST_REPORT.md#geospatial-p19-and-p20)

**29 December 2026. P17 comparison and P18 local batch workflows verified.** Three synthetic scopes completed under one frozen release. Two isolated workspace copies verified the team kit and a transferred ward bundle. The real Ward 02–03 admission check was blocked before collection. G8 remains open. [P17](#s--p17-generalization-pilots-dense-commercial-and-residential-ward) · [P18](#t--p18-multi-ward-execution-team-distribution-and-scale) · [Checks](../TEST_REPORT.md#geospatial-p17-and-p18)

**29 December 2026. P15 QA and the P16 reference pilot verified.** Clean installation and 123 tests passed at the original checkpoint. The fresh 141-task Ward 01 reference run and all 68 historical dispositions verify. The follow-up above records the G6 runtime closure. G7 is inconclusive pending current geometry rights, admitted benchmark positives and independent field evidence. [P15](#q--p15-integrated-qa-security-resilience-and-performance-acceptance) · [P16](#r--p16-real-ward-01-extraction-and-historical-benchmark) · [Checks](../TEST_REPORT.md#geospatial-p15-and-p16)

**29 December 2026. P13 and P14 verified.** G5 passes on complete synthetic data. The live Ward 01 evidence remains reference-only and produces a verified partial diagnostic bundle. Terminal acceptance includes a native Windows Ctrl+C, same-run recovery, and unattended fixture batch execution. [P13](#o--p13-quality-gates-completeness-audit-csv-and-artifact-export) · [P14](#p--p14-terminal-ux-live-progress-safe-interruption-and-operations) · [Verification](../TEST_REPORT.md#geospatial-p13-and-p14)

**29 December 2026. P11 and P12 software verified.** Ward 01 has a verified reference-only spatial bundle and 35 unassigned survey cases. Live polygon classification, pickup verification and independent field measurements still have open acceptance. [P11 details](#m--p11-spatial-validation-and-ride-hailing-access-layer) · [P12 details](#n--p12-targeted-field-verification-review-and-survey-workflow) · [Test evidence](../TEST_REPORT.md#geospatial-p11-and-p12)

**28 December 2026. G1 passed on the supported local Windows PC. P01 and P02 are complete.** The foundation acceptance uses isolated synthetic data and a second local workspace for transfer. The live Ward 01 source and Places acceptance are independent later-phase gates. [Verification](../TEST_REPORT.md#geospatial-g1-foundation--2026-12-28)

27 December 2026. **Ward 01 references and local review delivered.** The official GIS matched Ward 01 to object 1561 and returned 14 intersecting and 21 disjoint points from 35 licensed Overture candidates. The Places preview produced 14 review rows and zero import-ready records. The exact polygon revision and retention permission are still required for the boundary-dependent catalogue gate. The launcher passed 31 local tests and both live reference probes.

| Step | State | Evidence and gaps |
|---|---|---|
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
| P03.01–P03.02 | Verified | Local jurisdiction registry pins code systems, aliases, source and observed date. Bihar ArcGIS metadata verified the separate Ward layer, WGS84, identifier types and query capability. Official effective period remains unknown. |
| P03 exact-source follow-up | Live boundary blocked | The official layer returned the Ward 01 WGS84 bounding rectangle. SEC Form 6 independently documents four directions and links an illustrated municipal ward map. Visual inspection found no usable georeferencing, and the GIS layer still lacks an effective polygon revision and reuse proof for this workflow. |
| P03.11 | Live directional reference verified | SEC Form 6 returned four labelled Ward 01 directions. The engine reports provenance and retrieval date in reference output. Effective date is unknown. Polling-area parsing is exercised with fixtures. |
| P03.03–P03.05 | Live-verified identity and enumeration | Bhagalpur Nagar Nigam 249630 returned 51 wards. The independent count and object IDs matched three attribute-only pages. Ward `01` is object `1561` and ward code `24963001`. The attribute revision is `0aa2cb45…`. The geometry revision remains unavailable. |
| P03.06–P03.10 | Fixture-verified, live geometry blocked | Registered raw and WGS84 boundary bundles, spatial validation, metric area, revision differences and adjacency are implemented. Missing authoritative polygon evidence blocks the live Ward 01 workflow. |
| P03.12 | Verified | The launcher enumerates and lists official ward identities. Boundary sync reports `BOUNDARY_UNAVAILABLE`, exit 4 and zero network requests for the current Ward 01 scope. |
| P04.01–P04.11 | Implemented and verified within approved scope | Live Bihar GIS and SEC Form 6 public reference reads use the governed transport. Policy and recovery checks use fixtures. Browser worker, live raw boundary and additional provider onboarding have separate acceptance. |
| P07.01–P07.10 | Implemented and checked within the approved scope | Supplemental parsers, branch and source checks, survey review, and per-source outcomes are available. The licensed local pilot verified 35 review observations. Live merchant, government-document and OCR intake have separate availability limits. |
| P08.01–P08.14 | Fixture verified with a live reference pilot | Network-free plans, adaptive refinement, durable recovery, and leaf coverage audits passed. The Ward 01 reference pilot reconciled 36 source observations, with authoritative coverage unknown and zero import-ready records. |
| P07 live OSM candidate scan | Live-verified in part | Publisher checksum and the coverage of the full reference rectangle verified. The dated Geofabrik scan found zero matching nodes or fully contained ways for the selected tags. Its immutable candidate CSV verified and the Places preview reported zero eligible rows. This is a source coverage gap. The Overture browser export timed out. The supported CLI succeeded; see the Overture row. |
| P07 live Overture scan | Live-verified in part | The anonymous official CLI returned 35 Places from release 2026-12-16.0. The saved CSV verified all 35 with per-row upstream dataset and licence. The separate official count-only receipt supplies point references for every row. |
| P11 official point references | Live-verified for 35 published points | Official count-only queries against Ward 01 object 1561 completed without failure. Fourteen points intersected (including possible edge hits) and 21 were disjoint. Results do not establish field accuracy or a reusable polygon snapshot. |
| P19 live review handoff | Verified, import blocked | All 35 candidates received traceable dispositions. The 21 disjoint points were excluded by the official reference. The 14 intersecting points are in a review CSV with source licence and import_ready=NO, pending the registered polygon revision and reuse. No app import CSV was created. |
| P09.01–P09.06 | Implemented, CLI smoke checked | The local taxonomy lists all 35 primary categories with role-compatible subcategories. Source mapping preserves multiple labels and raw types. On the launcher, a library returned two labels and a Hindi branch name produced ordered, evidence-labelled variants. |
| P09.08 / P10 pilot | Licensed reference run verified | The saved Ward 01 Overture release produced 35 classified observations across 13 primary categories. The ODbL graph contributed one natural waterway. The combined review retained 36 entities, withheld all actual coordinates, and checked recovery against the P08 partition ledger. |
| P19.01 | Contract pinned | Recorded the exact Admin parser, API DTO, planner and spatial SQL from checkout `da3724c`. App IDs, codes and versions are explicit mapping inputs. |
| P19.02 | Ward 01 guard verified | Launcher handoff of the P16 Ward 01 bundle rejected all 36 rows, with zero import candidates. The reference-only run cannot supply an authoritative import. |
| P19.03 | Offline comparison verified | Fifteen synthetic rows covered add, explicit update, unchanged, conflicts, unmapped identities and rejections. Without inventory, the test yields thirteen schema-only rows and two invalid rows. |
| P19.04 | Replay and contract checks verified | Two launches returned identical JSON and final simulation revision `b58592129eec607edf3d2b8e43edb147f557f8982ac6c372c0b75b6def2cc340`. Five focused tests passed. The actual Admin CSV parser accepted the three synthetic candidates, including a mapped update that retained saved locality and aliases. The API planner returned seven expected statuses. |
| P19.05 | Handoff verified | Verified both immutable bundles offline. The actual Ward 01 app CSV and the simulation app CSV each have zero data rows. The pinned synthetic CSV has three data rows. App requests and writes were zero. |
| P20.01 | Release inventory verified | `team package` and `team verify` returned exit 0 for 131 files. Final kit revision `6565f6f9db48724d46098d91f674e35ad97672958f1e5cc2fbaf04bcec6b4cb6`. Kit manifest SHA-256 `2d6028d6100312cd3d7bc6299187e46f85cc622f9978d9993d0bde3c84d12dd1`. |
| P20.02 | Clean launcher and recovery verified | Source cold and warm startup took 5.49 s and 0.41 s. The two-task offline fixture exported and verified. Both final suites passed all 133 tests, including native Windows Ctrl+C, exit 130, and same-run resume. |
| P20.03 | Pilot evidence reverified | Offline verification passed for the Ward 01 quality export, historical benchmark, three-scope fixture cohort and blocked Ward 05/32 admission. [Pilot receipts](../apps/geo/managed/output/p20_acceptance/pilot_checks.json) |
| P20.04 | Second-root transfer and rollback verified | Both copies matched their original manifest SHA-256. Each state snapshot passed fifteen CSV contract and referential checks. Restore, repeated restore, divergence rejection, rollback and recovery preserved the expected HEAD. [Local drill receipt](../apps/geo/managed/output/p20_acceptance/checks.json) |
| P20.05 | Operator handoff delivered | The frozen kit includes local installation, limits, replay, restore and refresh instructions. Monthly review and event-based refresh are documented. No scheduled job was installed. [Operator guide](../apps/geo/docs/LOCAL_RELEASE.md) |
| P20.06 | Gate inventory and evidence verified | The release guide records all P01–P20 and G0–G10 outcomes. G6 passed on the runtime follow-up. G7 independent Ward 01 benchmark and G8 approved live pilots remain open. The original receipt records 24 steps. All eight checksums in the [release evidence index](../apps/geo/managed/output/p20_acceptance/release_index.json) matched. |
| P05.01–P05.10 | Local and live reference checks | Government metadata and seven public Ward 01 Form A booths were verified. Named OSM geometry was collected under its licence. Government feature reuse and live authoritative ward classification remain gated. |
| P06.01–P06.06 | Live and fixture checks | Isolated browser navigation verified SEC Form 6 and the Geofabrik archive. The approved checksum download passed. Google collection stayed blocked and the independent profile ran. |
| P18.02/P18.05 | Fixture verified, live batch pending | Explicit lists, ranges, and partial-batch recovery passed. Real batch collection still requires approved scope and authoritative reusable boundaries. |

[Full step checklist](../apps/geo/docs/IMPLEMENTATION_BOARD.md) · [Source evidence](../apps/geo/docs/SOURCE_REGISTER.md)

## Master execution map

~~~mermaid
flowchart TD
  A["G0 Scope recorded"] --> B["P01 Setup + CLI"]
  B --> C["P02 Contracts + durable state"]
  C --> D["P03 Official ward boundaries"]
  C --> E["P04 Source registry + policy + transport"]
  D --> F["P05 Locality/roads/government"]
  E --> F
  E --> G["P06 Google investigation modes"]
  E --> H["P07 Additional evidence"]
  D --> I["P08 Adaptive discovery planner"]
  F --> I
  G --> I
  H --> I
  I --> J["P09 Multilingual taxonomy"]
  J --> K["P10 Resolution + coordinate recovery"]
  K --> L["P11 Spatial + access"]
  L --> M["P12 Survey + review"]
  M --> N["P13 Auditing + outputs"]
  N --> O["P14 Terminal UX + recovery"]
  O --> P["P15 Integrated QA/security"]
  P --> Q["P16 Ward 01 benchmark"]
  Q --> R["P17 Two additional pilot wards"]
  R --> S["P18 Team/batch scale"]
  S --> T["P19 Local 1MORE compatibility"]
  T --> U["P20 Release and handoff"]
  U --> V["Operational refresh"]
  G -. authorization missing .-> X["Explicit blocked Google mode"]
  X --> I
~~~

# A — Gate 0 and decision register

Gate 0 is resolved for planning and offline foundation work. The owner approved recommended defaults with the overrides below. Source evidence, exact pilot boundaries and field observations are execution inputs to verify, not reasons to reopen this questionnaire.

| Decision | Applies now |
|---|---|
| Q06 | C:\F0526\Quest\lif\apps\geo\ in Lif. |
| Q11 | Agent handles project work. Public, free and signed-out paths only. |
| Q19 | Agent runs browser work end to end. Runtime uses a dedicated project profile for permitted workflows. |
| Q44 | Agent handles routine steps autonomously. Queue uncertain data and surface real blockers with completed work. |
| Q59 | Local PCs only. |
| Product and storage | A runnable script in the repo, with folders and CSV state. No database, Windows application package, service or installer. |

## A1 Product and scope

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q01 | CLI name? | 1MORE Geospatial Data Engine. Use the repo launcher for onboarding and onegeo as the CLI name in examples. | Keep tools under apps/geo. | D |
| Q02 | First geography? | Bhagalpur Nagar Nigam / Ward 01, then verified urban Bhagalpur, Habibpur, Sabour. | Specify different ULB or exclusions; blocks are not assumed wards. | B |
| Q03 | Exact production wards? | Verify official registry; derive candidate IDs from the verified registry and documented assignments. ~100 is capacity goal. | Supply ward list; don't guess ward counts. | L |
| Q04 | Primary OS? | Windows PowerShell. Agent detects the actual version and checks supported prerequisites. | Additional OSes need verification before support is claimed. | D |
| Q05 | Execution location? | Local PCs with independent data roots. | Transfer eligible bundles as files. | D |
| Q06 | Repository path? | C:\F0526\Quest\lif\apps\geo\ in Lif. | Keep app changes inside apps/geo. | D |
| Q07 | Git ownership? | Follow existing Lif repository rules. | Track code and fixtures. Keep generated data local. | D |
| Q08 | Release scope? | Complete engine, actual Ward 01, two pilot wards, batch and local import dry run. | Full 100-ward rollout follows engine acceptance. | D |
| Q09 | Deadline? | Correctness-first milestone schedule; estimate after environment/source probes. | Provide hard deadline; defer optional enhancements, not accuracy. | D |
| Q10 | Future cities? | Config-driven jurisdiction plugins and policy; no Bhagalpur special-case hardcoding. | Single-city would incur rewrite debt. | D |

## A2 Source strategy and authorization

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q11 | Browser and PC access? | Agent handles project work. Public, free and signed-out paths only. | Record credential-required paths as unavailable. | D |
| Q12 | Google collection and reuse? | Require documented rights for each operation. Persistent Google harvesting is disabled in this scope. | Unknown rights block that operation only. | B per source |
| Q13 | Targeted Google reference? | Public signed-out lookup only where permitted. | Continue independent sources if unavailable. | D |
| Q14 | Continue if broad Google collection blocked? | Yes, independently approved sources and first-party observations; report required Google profile partial. | If no, develop core offline and pause dependent pilot. | B |
| Q15 | Source priority? | Google investigation first where approved; permanent independently eligible official, merchant, directory, field sources; supplemental licensed datasets only as appropriate. | No reliance on existing sparse basemap POIs. | D |
| Q16 | Permit agent to probe official GIS/SEC and eligible public directories? | Yes, approved scopes, metadata first and per-source policy. | Provide allowlist/restrictions; uncertain rights blocked. | B for live |
| Q17 | Additional licensed POI dataset? | Optional, disabled until demonstrated eligibility and usefulness. | Approve named provider separately. | L |
| Q18 | News, public PDF/HTML records? | Deterministic parser, provenance; ambiguous narrative queued, not geocoded by guess. | Manual review of fragile sources. | D |
| Q19 | Browser operation? | Agent runs browser work end to end. Runtime uses a dedicated project profile for permitted workflows. | Pause only the affected path when access requires user action. | D |
| Q20 | Local OCR of scanned official documents? | Local Tesseract eng/hin, optional, no LLM or remote OCR. | Strict zero model-based processing: disable OCR, queue unreadable. | D |
| Q21 | Data retention? | Field-level permissions; no unapproved persistence/export/derived processing. | Provide documented additional rights, not assumptions. | B per source |
| Q22 | Spend? | 0 INR. Exclude metered, paid, trial and credentialed paths. | Budget applies to free request counts, runtime and disk. | D |
| Q23 | Source rate/access practices? | Documented quotas, bounded retry/backoff, transparent agent where required. | Source-specific permitted protocol. | D |
| Q24 | Outage/schema changes? | Log partial/quarantine; continue other eligible paths; required-source failure blocks completion. | Never pretend zero results due to failed request. | D |

## A3 Data model, quality and accuracy

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q25 | What is target POI? | Public-facing destinations, businesses, public facilities, named geographic references and infrastructure useful to riders; separate layers for roads/areas. | Restrict selected low relevance types later; avoid private personal locations. | D |
| Q26 | Categories? | Full 35 baseline categories + expandable subcategories; unknown retained. | Supply additions; no silent discard. | D |
| Q27 | Languages? | Original English/Hindi, source aliases and deterministic transliteration search; preserve additional scripts. | Later dictionary extensions. | D |
| Q28 | Coordinates mandatory? | Actual coordinates mandatory for import-ready point features, not for discovery CSV. Missing blank, explicit reason. | Never fill from nearby landmark merely to increase count. | D |
| Q29 | Different named pin and pickup entrance? | Yes. Store geometry, actual/reference/entrance/access role; pickup gate separate. | Search-only v1 keeps access pending. | D |
| Q30 | Target positional accuracy? | Aim median error <10m for independently comparable verified pickup points; also measure P95, sample size. | Stricter target needs better reference survey; not guarantee. | D |
| Q31 | Duplicate/identity policy? | Conservative acceptance with evidence/no hard conflict; target >=99% match precision on holdout sample, uncertain review. | Calibrate thresholds from sample. | D |
| Q32 | Outside / near border? | Preserve and flag, propose correct neighbouring ward only if justified. | Never import as target ward incorrectly. | D |
| Q33 | Conflicts and stale records? | Preserve eligible alternatives/history, never average conflicting points, absence alone not closure. | Retention per policy. | D |
| Q34 | Completeness promise? | Configured frontier executed and sample recall measured; 100% schema/provenance gates, no census claim. | Explicit budget/profile limits. | D |
| Q35 | Survey anchors? | Separate location, relation and evidence, priority + next action. | No anchor if genuinely unknown. | D |
| Q36 | Stable IDs? | Opaque canonical UUIDs with source/legacy aliases, never hash mutable name/point/ward. | Integration mapping existing IDs later. | D |
| Q37 | Freshness? | Separate source effective time/observed time, monthly refresh proposal after pilot; closure verified. | Select cadence later. | L |
| Q38 | Personal data? | Public establishment data only, omit private residence/contact details not necessary for service; no tracking. | Public business fields only when justified and permitted. | D |

## A4 CLI and runtime

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q39 | Terminal language? | English concise summaries + verbose technical logs; preserve Hindi names. | Bilingual help optional. | D |
| Q40 | One-shot and interactive shell? | Both; one-shot primary; slash commands deterministic, no chatbot. | Build one-shot first. | D |
| Q41 | Execution profiles? | fast / standard / exhaustive; exhaustive default for collection; unattended mode. | Tune per source and ward. | D |
| Q42 | Long jobs? | CSV checkpoints, safe Ctrl+C and recovery. CSV events and optional local scheduling after pilot. | Foreground is the baseline. | D |
| Q43 | Terminal review? | Yes: inspect evidence, filter queue, review decisions, survey import. | CSV is supplementary only. | D |
| Q44 | Human interruptions? | Agent handles routine steps autonomously. Queue uncertain data and surface real blockers with completed work. | Field observations remain human evidence when needed. | D |
| Q45 | Stack? | Python 3.12 target, pinned CLI/HTTP/geometry dependencies and standard-library CSV/file I/O. | Validate versions locally. | D |
| Q46 | How to run? | Run-Geo.ps1 bootstraps a workspace-local environment and starts the default operation. | Use the same launcher for subcommands. | D |
| Q47 | Resources? | Agent inspects OS, CPU, RAM and storage. | Start with low safe concurrency and tune from evidence. | D |
| Q48 | Initial limits? | 4h/run, 10k eligible requests, 250m initial / 50m min, 6 passes, HTTP global 8 and lower source limits. | Apply the tightest source limit and report unmet work. | D |
| Q49 | Scheduler? | CLI refresh + nonoverlapping monthly job after pilot. | Manual or custom cadence. | L |
| Q50 | Distribution? | Source checkout and locked dependencies with one launcher. | Repeat on each local PC. | D |

## A5 Team, evaluation and deployment

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q51 | Team assignments? | Owner 01–10, Shivam 11–20, Shashi 21–30, Ishan 31–40 if official IDs verify; remaining assigned separately. | Revise assignment list. | L |
| Q52 | Team available for targeted field GPS? | Yes for high-value unresolved records and independent sample, not whole manual ward scan. | If no, physical accuracy unmeasured, limited pickup-ready results. | B for field |
| Q53 | Pilot wards? | Ward 01 + one dense commercial and one residential ward from registry. | Agent selects and records two representative valid ward IDs. | L |
| Q54 | Sample ground truth? | Historical regression plus independent stratified adjudication and comparable GPS holdout; report uncertainty. | If unavailable, evaluation inconclusive, no physical accuracy claim. | B for accuracy |
| Q55 | Who reviews conflicts/surveys? | Owner/nominated reviewers, evidence IDs, reasons, audit history. | Supply names/roles at pilot. | L |
| Q56 | Upgrades? | Pin versions, CI-tested releases, rollback. | No upgrades inside running job. | D |
| Q57 | Backups and retention? | Encrypted approved backups, immutable export manifests, source policy retention. | Specify location, capacity, schedule. | L |
| Q58 | Agent development authority? | Implement inside apps/geo when requested, inspect relevant repo source, operate PC/browser for scoped tests and eligible public lookups. | Keep unrelated user data and settings outside the workflow. | D |
| Q59 | Deployment? | Local PCs only. | Run independently and exchange permitted bundles. | D |
| Q60 | Release evidence? | Actual eligible runs, tests, reproducible artifacts, benchmark, clean install/recovery and policy gate. | Additional signoff evidence. | D |

## A6 App compatibility and handoff

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q61 | Current app contract? | Inspect Lif catalogue importer and CSV headers locally. | Record source revision and validate fixtures. | D |
| Q62 | Engine persistence? | Managed folders and CSVs, plus geometry and report sidecars. | No database or app schema changes. | D |
| Q63 | Integration? | Validate and map an eligible local bundle to the existing import format and simulate its dry-run comparison. | Hand off files with matching manifest. | D |
| Q64 | Staging? | Local file-based simulation. | Live staging is outside scope. | D |
| Q65 | Publication? | Local handoff only. | App publication is separate work. | D |
| Q66 | Search POI vs pickup point? | Separate flags/access IDs, no pickup claim from generic pin. | Extend app later if schema presently single point. | D |
| Q67 | Existing app POIs? | Reconcile carefully, preserve verified records; no destructive overwrite/deletion. | Owner approves retirement/merge policy. | D |
| Q68 | Output files? | Master CSV + manifest, unresolved/conflicts, survey queue, outside, import-ready, geometry/coverage, JSON and QA MD. | Diagnostic exports optional but evidence mandatory. | D |
| Q69 | Public app fields? | Eligible name/category/location/locality/address + verified pickup where available; internal review notes not exposed. | Actual API mapping after Q61. | L |
| Q70 | Done? | Software acceptance, per-ward data acceptance, publication acceptance independent. | Owner specifies additional gates. | D |

## A7 Verify inputs during execution

| Input | Agent action | Unavailable outcome |
|---|---|---|
| Interpreter, browser controls, disk and filesystem semantics | Inspect with doctor and verify on this PC. | Use offline tests where possible and report exact missing capability. |
| Official registry and boundary | Resolve ULB, ward ID, vintage, CRS and authoritative polygon. | Block the geographic release gate and continue source-independent work. |
| Source rights, access and response schema | Check current official documentation and explicitly register operation and field permissions before access. | Deny or limit that source, report the reason and continue eligible sources. |
| Later wards and assignments | Resolve valid ward IDs, then use verified selections. | Keep uncertain or overlapping assignments out of the batch. |
| Field truth and backups | Find eligible local evidence and test a local restore location. | Queue field evidence and state which accuracy or restore claims remain unverified. |

Record each decision in a versioned decision register with ID, value, source, scope, affected phases and config key. Track accepted, to-verify, deferred and out-of-scope separately. Pin the effective config and policy revisions in manifests. No reply is required to resolve already accepted defaults.

# B — Execution management and definition of gates

## B1 Project control system

The coding agent is a developer, not the runtime engine. It must implement actual working code, install scoped dependencies, test, run approved data sources and deliver real artifacts. It does not stop after writing plans, does not claim tests passed without executing them, and does not move to an irreversible action based on a recommended default. Use this document and approved decision record as authority; architecture is companion design. Record deviation as ADR (architecture decision record) before committing a meaningfully different design.

Create the following **working repository artifacts** immediately after G0:

| Artifact | Owner | Required contents |
|---|---|---|
| docs/DECISIONS.md | Product owner + agent | Decision IDs, applied overrides and execution inputs |
| docs/IMPLEMENTATION_BOARD.md | Agent | P01–P20 tasks, assigned status/dependencies, evidence links |
| docs/ADRs/ | Agent | Decision alternatives, rationale, compatibility impact, tests |
| docs/SOURCE_REGISTER.md | Data engineer | Source ID, metadata, authorization, schema/version, scope, rates, status |
| docs/QUALITY_CONTRACT.md | Data engineer | Canonical fields, coordinate roles, validation/error states, target metrics |
| docs/TEST_MATRIX.md | QA | Test IDs, fixtures, expected, actual and execution evidence |
| docs/BENCHMARKS/ | QA/reviewers | Ward results, sample protocol, comparisons, gaps, uncertainty |
| docs/RUN_HISTORY.md | Agent | Dated phase runs, commit, environment, command, exit, artifacts |
| docs/RELEASE_CHECKLIST.md | QA/owner | clean launch, source changes, backup and handoff gates |
| docs/OPERATIONS.md | Operator | Actual CLI usage, errors, survey, refresh, rollback |
| logs/ + output/ | Software | Runtime artifacts, not git tracked except permitted sanitized fixtures |
| CHANGELOG.md | Agent | versioned behavior, schema changes, compatibility |

Task states: NOT_STARTED, IN_PROGRESS, IMPLEMENTED, FIXTURE_TESTED, LIVE_TESTED, VERIFIED, BLOCKED, DEFERRED, REOPENED. **IMPLEMENTED is not VERIFIED.** An adapter stub does not count as data collection. A source denied access is BLOCKED, not "100% complete". Any failed test requires a defect record and a rerun or explicit blocked isolation.

### B2 Standard phase workflow (apply to every phase)

1. Read preceding gate evidence and pin repo/version/config. Confirm authority for new network operations.
2. Set phase execution board to IN_PROGRESS; choose next unblocked task in dependency order.
3. Implement a small coherent slice and add relevant tests; test pure logic offline first.
4. Execute exact reproducible commands; capture exit, logs, fixture/live distinction. Never use mock data as production.
5. Validate task output against schemas, source policy, requirements and invariants.
6. Correct observed defects, rerun targeted tests and regression suite; document residual blockers and choose next unblocked task.
7. Review intended changes and record reproducible sanitized evidence. Commit only within existing repo authorization.
8. Complete gate report with pass/fail/inconclusive and artifacts. Do not advance dependent phase if mandatory gate fails. Continue unaffected work.
9. Report concise owner-facing summary: built, executed, actual result, known flaws, decision required. Avoid generic progress claims.

~~~mermaid
stateDiagram-v2
  [*] --> NOT_STARTED
  NOT_STARTED --> IN_PROGRESS
  IN_PROGRESS --> IMPLEMENTED
  IMPLEMENTED --> FIXTURE_TESTED
  FIXTURE_TESTED --> LIVE_TESTED: source available + approved
  FIXTURE_TESTED --> VERIFIED: pure non-network module
  LIVE_TESTED --> VERIFIED: gate passes
  IN_PROGRESS --> BLOCKED
  FIXTURE_TESTED --> BLOCKED
  LIVE_TESTED --> BLOCKED
  BLOCKED --> IN_PROGRESS: authority or defect resolved
  VERIFIED --> REOPENED: regression or changed source
  REOPENED --> IN_PROGRESS
~~~

### B3 Gate matrix

| Gate | Phase(s) | Approval/evidence | Blocks |
|---|---|---|---|
| G0 Decisions | A | Defaults and overrides recorded | source-specific verification remains in G2/G3 |
| G1 Foundation | P01–P02 | Clean launcher, CSV commits, recovery and unit tests | source execution/persistence |
| G2 Geographical identity | P03 | Official identity/revision or explicitly unavailable | authoritative ward membership |
| G3 Source/permission | P04–P07 | Policy decisions, metadata, actual eligible source tests | source-specific acquisition |
| G4 Discovery and match | P08–P10 | Task ledger, recovery, dedup/normalization tests | final canonical data |
| G5 Spatial and output | P11–P13 | valid classification, anchors, CSV and quality gates | eligible subset export |
| G6 Reliability | P14–P15 | fault injection, security, resume, clean test suite | pilot rollout |
| G7 Ward 01 benchmark | P16 | actual independent run, valid comparison, gaps | scale claims |
| G8 Pilot + batch | P17–P18 | 2 more wards, sample evaluation, cross-ward/worker reliability | broad rollout |
| G9 Compatibility | P19 | local dry run and validated bundle | downstream handoff |
| G10 Local readiness | P20 | reproducible launch, docs, rollback and restore | broader local use |

### B4 Global work-in-progress policy

Start one implementation slice at a time; parallelize independent collectors only when shared domain contracts are stable and no same-file edits conflict. Track test coverage by critical invariant rather than line coverage alone. Follow Lif’s branch and artifact rules. Keep generated and restricted source data out of Git. Prefer simple modular monolith over prematurely introducing services, queues or dashboards.

Every phase task has an ID Pxx.y. The board records these IDs and gates. Technical thresholds are initial values pending benchmark; when changed update config, rule version and decision only once, not by ad hoc per-ward tuning.

### B5 Architecture crosswalk

| Architecture section | Runbook implementation and evidence |
|---|---|
| §§1–2 Product and historical workflow | A, P16–P18 and X preserve the pilot sequence, the historical comparison and separate run versus data acceptance. |
| §§3–5 Runtime, terminal and persistence | P01–P02 and P14 implement the launcher, CSV schemas, single-writer protocol, pinned revisions and recoverable jobs. These sections govern storage and delivery where the architecture describes other implementations. |
| §§6–8 Sources, geometry and discovery | P03–P08 use official boundary evidence, enforce field-level source policy and execute bounded adaptive searches with explicit coverage accounting. |
| §§9–11 Taxonomy, resolution and spatial validation | P09–P12 preserve multilingual names, reversible decisions, evidence roles and a targeted field queue. |
| §§12–15 Operations, quality, outputs and governance | P13–P16 and W verify resume, spatial and data quality, legacy compatibility, source rules and benchmark denominators. |
| §§16–18 Implementation, operations and acceptance | P18–P20 close local-only handoff, supported launch, backup/restore and per-ward evidence. Use the architecture’s source references as discovery leads and verify current official documentation during activation. |

# C — P01 One-command launch and workspace

| Task | Implementation and acceptance |
|---|---|
| P01.01 | Inspect the repo, PowerShell, available Python runtimes, free disk, filesystem and browser control. Record versions and capabilities. A launcher alias alone is insufficient evidence that Python works. |
| P01.02 | Place Run-Geo.ps1, pyproject.toml, a compatible dependency lock, src/onegeo, tests/fixtures, config and operator docs under apps/geo. Track example CSVs and synthetic fixtures. Ignore .venv, managed/, browser state, caches and generated output. |
| P01.03 | Resolve the app and managed roots from the script location and explicit config. Support launch from any current directory and paths with spaces. Bootstrap once per verified interpreter/lock combination into the workspace. Stage and verify replacement environments before switching. Preserve the last working environment on bootstrap failure. |
| P01.04 | Reuse an installed compatible Python or a verified workspace-local runtime when supported. Pin versions and verify resolved packages. First launch may need free network access for bootstrap. Existing environments and offline fixtures must run without network. Report an unavailable prerequisite with the attempted recovery. |
| P01.05 | Keep normal operation noninteractive. With no arguments, use the checked-in Ward 01 profile, find one compatible resumable job, or start a new job if none exists. If multiple jobs qualify, report their IDs and produce a deterministic status summary. A completed run remains readable and refresh creates a new run. |
| P01.06 | Implement doctor, plan, run, resume, status, inspect, export, verify and local batch commands. Provide streamed progress to stderr and JSON summaries to stdout when requested. Measure clean first and repeat launches, offline smoke, interrupted bootstrap, missing interpreter and quoted path behavior. |

~~~powershell
Set-Location C:\F0526\Quest\lif\apps\geo
.\Run-Geo.ps1
.\Run-Geo.ps1 doctor --offline
.\Run-Geo.ps1 plan --ulb 249630 --ward 01 --profile exhaustive
.\Run-Geo.ps1 resume --run <run-id>
.\Run-Geo.ps1 verify --bundle <bundle-path>
~~~

Examples elsewhere use onegeo as the command name. Invoke them via Run-Geo.ps1 on a local PC. The launcher uses current-user permissions and never alters machine policy or installs a system service. Doctor distinguishes first-run bootstrap, fixture mode, live public access and field verification. Probe network only for intended sources and package prerequisites.

# D — P02 Folder and CSV contracts, commit protocol and recovery

## D1 Managed folder layout

~~~text
apps/geo/
  Run-Geo.ps1
  config/                         # tracked defaults and schema definitions
  src/onegeo/   tests/fixtures/
  .runtime/                       # local verified runtime and dependency sets
  managed/
    registry/<revision>/          # wards.csv, boundaries.csv, GeoJSON
    sources/<revision>/           # sources.csv, field_policies.csv, notices
    incoming/                     # explicit allowlisted file handoffs
    work/<ulb>/<ward>/<run-id>/   # plan.csv, tasks/, sessions/, scratch/
    state/<ulb>/<ward>/           # immutable accepted snapshots and HEAD
    output/<ulb>/<ward>/<run-id>/ # immutable validated delivery bundles
    quarantine/                   # bounded eligible rejected artifacts
    backups/                      # verified local snapshots, policy permitting
~~~

Paths, joins and identifiers are explicit. Registry keys contain official jurisdiction and ward identity plus revision. Scope filenames to generated safe IDs and verify containment on resolved paths. Reject traversal, junction escapes and overlapping workspaces. Keep work on a local filesystem with tested same-volume atomic replacement. Reject a shared network/sync target as a live state directory. Import copied bundles through incoming.

## D2 Canonical tables

| CSV | Key and references | Write and validation rule |
|---|---|---|
| entities.csv, aliases.csv | entity UUID; alias namespace + value → entity | Preserve canonical identity across refresh, rename, coordinate changes and ward moves. Record reversible redirects for merges. Preserve historical IDs as aliases. |
| observations.csv, evidence.csv | observation ID; source + external record + revision; evidence IDs | Keep original eligible names, source revision and URL, retrieval time, field lineage, policy revision and payload hash or locator. Preserve independent observations. |
| coordinates.csv, geometries.csv, access_points.csv | observation or geometry ID; entity ID, boundary revision and evidence | Store role, original CRS, WGS84 representation, asserted accuracy, eligibility and validity. Use GeoJSON references for full lines/polygons. |
| decisions.csv, issues.csv, survey_tasks.csv | decision or case ID; target ID and input revision | Each decision records evidence, actor, reason and superseded revision. Pending decisions and validations remain visible. |
| plan.csv, task_events.csv, coverage.csv | deterministic task ID; attempt and event sequence; ward/cell/category/source | Task key includes source, query, geometry and input revisions. Stable events record counters, next retry, terminal reason and resulting shard IDs. |
| comparisons.csv, batch.csv | stable comparison/batch ID and member manifest | Record changes, reasons, per-ward outcome and resume target. |

Publish named schema versions with exact header order, primary/foreign keys, enum values and allowed blanks. Use UTF-8 CSV with RFC 4180 quoting, UTC ISO 8601 timestamps, decimal point, locale-independent parsing, string IDs with leading zeros, blank unknowns and deterministic row order. Use relationship tables for repeating values. Keep spreadsheet-safe views separate from canonical values. Quarantine malformed headers, keys, row sizes, dates, coordinates, cross-ward references and untrusted formulas before output; numeric coordinate fields must permit ordinary signed numbers. Rebuild derived lookup maps and spatial indexes in memory from validated CSV and geometry. Partition large inputs by ward, run and task to avoid repeated full-state rewrites.

## D3 Commit and resume protocol

1. Acquire an OS-held exclusive coordinator lock for the ward and state root. A second writer returns the active run and lock status. Read-only commands open a pinned committed revision. Workers may fetch or parse concurrently, but a single coordinator commits outcomes. Process exit releases the lock. Record PID, start time and run ID for diagnostics. Never clear an active lock using age alone.
2. Pin input revisions and persist the plan before dispatch. Reserve free request/disk budget under the coordinator and record each attempt before sending. After termination with no recorded result, treat its usage as uncertain and count the reservation. Retry only eligible read operations under the budget; no browser action with ambiguous external side effects is replayed.
3. Write each task attempt into a same-volume temporary directory. Flush and close files, validate keys and lineage, then write a manifest with input pins, attempt ID, outcome, row counts and file hashes. Rename into a previously absent committed task directory. Treat only validated committed shards as results. A worker never edits a committed shard.
4. Rebuild the task ledger from the plan and committed events/shards on restart. Preserve success, verified empty, blocked policy and terminal schema failures. Requeue interrupted or retryable work within limits. Isolate malformed or partial shards and record the recovery path. Deduplicate observations and attempts by stable keys. Fail explicitly if inputs changed and the saved revisions are unavailable.
5. Consolidate accepted CSV tables and sidecars into a new state revision, validate cross-file integrity, close handles and commit the directory. Atomically replace HEAD with the new revision and manifest hash. A crash before the switch leaves the previous revision readable; a crash after the switch must permit discovery of the committed revision. Walk valid prior manifests if HEAD is unreadable, report the failure and require explicit recovery selection if the lineage is ambiguous.
6. Commit exports in a separate versioned output directory only after validation. Use a verifiable manifest and same-volume rename. Never classify scratch data as exportable. Ctrl+C stops new dispatch, commits finished eligible work within a bounded grace period, records resume metadata and returns 130. A hard stop recovers from the last verified commit.
7. For CSV schema upgrades, read supported old headers and convert to a new versioned snapshot. Preserve original files within retention limits. Verify conversion on copies, compare row/key counts, check foreign keys and hashes, and move HEAD only after validation. Test rollback, backup and restore against the pinned reader and source retention policy. If a file is locked by Explorer or a spreadsheet, retry briefly and preserve prior state if replacement still fails.

### Revision retention and transfer

Pin registry, source policy, taxonomy, schema, config and source snapshot revisions in every plan. A policy expiry overrides historical access to a committed artifact. The verifier marks expired inputs ineligible, and the next run regenerates affected fields and exports from eligible evidence. Track expiry and dependent revision IDs in CSV. Apply permitted retention to primary files, caches, backups and handoffs. Store audit metadata only where allowed. Do not copy source material with uncertain onward-transfer rights.

On PC A, generate the bundle manifest and checksum list from committed files. On PC B, copy into an untrusted incoming folder, verify the list against the expected originating manifest hash, validate path containment and source rights, and import as a new local revision. A repeat manifest is a no-op. If different runs propose competing changes for one entity or ward, emit a conflict report with two parent revisions and keep the previously accepted snapshot until reconciliation. Never merge by file modification time. Backups contain the manifest and all eligible dependencies needed to read the snapshot. Test restore into a new empty root before declaring recovery verified.

## D4 Acceptance

At every commit boundary, inject process stop and restart. Fixtures cover duplicate task replay, result committed before task summary, HEAD swap failure, orphan scratch files, corrupted hash, invalid CSV header, missing references, interrupted conversion, disk exhaustion, Windows sharing violations, competing writers, changed config and compatible older records. Verify stable IDs and equivalent accepted output after resume, apart from explicit run/attempt metadata. Check integrity, transfer and restore on disposable local fixtures. **G1** requires the launcher, state protocol and evidence on the supported local PC.

# E — P03 Verified administrative registry and boundaries

**Goal:** given ward 01, find the correct official administrative geometry and revision, not an arbitrary town bounding box.  
**Depends on:** P01–P02, approved live source scope Q02/Q16/Q21.  
**Reference evidence:** historical ward 01 saved polygon, object ID 1561, ULB 249630, district code 224, ward string 01. This is an earlier snapshot, not assumed current.

## P03.01–P03.12

| Task | Exact work | Proof / control |
|---|---|---|
| P03.01 | Define jurisdiction registry structure with external state/district/ULB codes, official name/type, aliases, effective periods, source ref. | config/jurisdictions.yaml, schema test. |
| P03.02 | Discover official Bihar GIS / election/municipal entries through approved provider metadata. Confirm urban ward vs assembly/booth vs block. Inspect actual field names, data type, layer ID, CRS, geometry type and authority. | source metadata report, no invented layer ID. |
| P03.03 | Enumerate valid ward IDs under a verified ULB; detect collisions across ULBs; preserve "01" string and source ID. | jurisdiction list and ward list actual outputs or explicit source unavailable. |
| P03.04 | Resolve initial scope Bhagalpur Nagar Nigam 249630 Ward 01; if conflict, show competing records and require evidence. | unambiguous ward identity or BOUNDARY_CONFLICT. |
| P03.05 | Implement ArcGIS query planner using allowlisted fields/typed safe expressions, returned IDs/page chunks and outSR where supported. Handle expected count/transfer cap, no unauthorized tile raster tracing. | mock + authorized live request evidence. |
| P03.06 | Download allowed raw official polygon metadata and geometry; store source URL, object ID/date, original CRS, checksum and version. | pinned boundary snapshot; provenance. |
| P03.07 | Convert Esri rings/GeoJSON polygon/multipolygon correctly including holes; close rings, validate nonempty/nonselfintersection. Repair only with deterministic record and material-change review. | geometry validation report, invalid fixtures. |
| P03.08 | Normalize EPSG:4326 coordinate order x=lon,y=lat, calculate bbox/area and local metric projection; verify UTM suitability (do not force same CRS for all cities). | transformed geometry, tested area units. |
| P03.09 | Compute stable geometry/revision hash; record official source/effective dates and retrieval time. Compare prior snapshot vs new, preserve revisions. | diff + explicit boundary version for every run. |
| P03.10 | Retrieve approved neighbouring official polygons, detect overlap/gaps, adjacency/shared border. No automatic nearest-centre assignment. | adjacency report, near-edge cases. |
| P03.11 | Parse official ward delimitation text and polling-area references with provenance; label boundary references, lane mentions, historical descriptions. | locality seed evidence, no text-to-fake-coordinate. |
| P03.12 | Implement CLI jurisdiction list, ward list, boundary sync; handle ambiguous or unavailable source with explicit reason. | actual or blocked Ward 01 command output, no false official claim. |

### Example boundary decision flow

~~~mermaid
flowchart TD
  A["Requested ULB and ward"] --> B["Resolve official record and version"]
  B --> C{"Unique current or explicitly selected boundary?"}
  C -- No --> D["Block authoritative classification; report missing/conflict"]
  C -- Yes --> E["Fetch permitted geometry + attributes"]
  E --> F{"Valid geometry and CRS?"}
  F -- No --> G["Quarantine/repair with evidence; review"]
  F -- Yes --> H["Pin hash, polygon, bbox, neighbours"]
  H --> I["Plan geospatial search"]
~~~

### P03 commands and expected tests

~~~powershell
.\apps\geo\Run-Geo.ps1 jurisdiction list --district Bhagalpur --offline
.\apps\geo\Run-Geo.ps1 ward sync --ulb 249630
.\apps\geo\Run-Geo.ps1 ward list --ulb 249630 --ward 01 --offline
.\apps\geo\Run-Geo.ps1 source probe --id bihar_ward_layer
.\apps\geo\Run-Geo.ps1 boundary references --source bihar_sec_form6 --ulb 249630 --ward 01
.\apps\geo\Run-Geo.ps1 boundary sync --source bihar_ward_layer --ulb 249630 --ward 01
.\apps\geo\Run-Geo.ps1 check --live
~~~

| Task | 2026-12-28 acceptance |
|---|---|
| P03.01 | Verified. CSV registry includes the district and ULB source code systems, Bihar state code, official names, alias and source. Effective-date fields are empty when the authority does not publish them. |
| P03.02 | Live verified. Bihar GIS MapServer layer 0 identifies the `Ward` polygon layer and supports WGS84 and Query. Baseline schema fingerprint is pinned. |
| P03.03 | Live verified. 51 Bhagalpur ward identities reconciled across three pages. Ward numbers are preserved as strings. ULB scope and number conflicts are tested. |
| P03.04 | Live verified. ULB `249630`, Ward `01`, object `1561`, ward code `24963001`. Competing candidates produce `BOUNDARY_CONFLICT`. |
| P03.05 | Live verified for attributes and WGS84 extent. Enumeration reconciles counts, IDs and typed pages. WGS84 geometry requests are fixture-tested behind the permission gate. |
| P03.06 | Fixture verified. Raw response and normalized polygon are checksum-bound to a registered official object, dates and CRS. Live geometry remains blocked. |
| P03.07 | Fixture verified. Polygon, multipart and hole conversion passed. Invalid or unclosed geometry is rejected. Repairs require a separately reviewed input. |
| P03.08 | Fixture verified. Longitude is X and latitude is Y. Reports use a suitable local metric CRS with square-metre areas. |
| P03.09 | Fixture verified. Registered evidence and geometry receive stable hashes. Added and removed area can be measured between revisions. Live historical comparison awaits eligible revisions. |
| P03.10 | Fixture verified for overlap, shared edge, separation and gaps with an explicit coverage mask. Live comparisons await eligible official polygons. |
| P03.11 | Live Form 6 direction references verified. Scoped lane, historical and polling-area parsing passed with fixtures. The live polling selector remains unverified. |
| P03.12 | Verified. Jurisdiction list, ward sync/list, delimited reference lookup, and blocked boundary sync have executable checks. |

Test duplicate ward numbers across ULBs; nonnumeric external code; multiple source geometry components; old vs new boundary; geometry holes and overlapping wards; returned IDs incomplete; source schema changes; invalid output CRS; stale timestamp vs not known. Test current actual boundary against historical snapshot *only where eligible*, explain discrepancies. Never assert a city radius equals actual polygon.

**Gate G2:** one pinned authoritative eligible boundary or explicit blocked geometry; no inside-ward labels if not verified.  
**Artifacts:** boundary GeoJSON, metadata JSON, checksum, registry, neighbours, boundary QA.  
**Fallback:** owner-provided official polygon only with evidence/version; exploratory bound may support non-authoritative research, never import as official. A blocked live source does not erase earlier snapshot or authorize unapproved reuse.

# F — P04 Source registry, policy gate and resilient transport

**Goal:** source integrations are configurable, evidence-based and safe, not hardcoded crawlers.  
**Depends on:** P02 (ports/persistence), approved Q16/Q21; P03 scope for spatial tasks.

## P04 tasks

| Task | Exact work | Evidence |
|---|---|---|
| P04.01 | Define source capability registry: adapter, provider URLs/allowlisted hosts, formats, search/extract/document mode, pagination, supported filters, source dates, applicable categories, status. | sources.csv + validated registry schema. |
| P04.02 | Define per-field rights ALLOW / REFERENCE_ONLY / TEMPORARY / DENY / REVIEW_REQUIRED for acquisition, processing, retention, export, derivative analysis. Include expiry, approval evidence, policy revision and attribution. | field_policies.csv, fail-closed tests and source evidence. |
| P04.03 | Implement prefetch, parse/persist, derived operation, export and expiry gates. Keep restricted/temporary data from canonical store or forbidden logs; gate every field/lineage. | tests proving denied content not stored/exported; expiration purge test. |
| P04.04 | HTTP transport: approved HTTPS domains, validate redirects and DNS/IP restrictions (no arbitrary internal/metadata access), timeouts, max response bytes and known types, safe headers, identification where required. | transport tests for SSRF/redirect/path/type limits. |
| P04.05 | Implement bounded source token bucket, global and source concurrency, Retry-After, exponential jitter, circuit break, retry classification and durable request count. | simulated 429/5xx/403/timeout, no bypass. |
| P04.06 | Reject authenticated, metered and paid modes at configuration and dispatch. Keep browser state scoped and sanitize logs. | tests for rejected modes and no session reuse. |
| P04.07 | Implement the CSV reservation ledger for free requests and disk/runtime ceilings. Count uncertain attempts conservatively. | interrupted, repeated and exhausted-budget tests. |
| P04.08 | Source probe and schema fingerprint; verify metadata, classify capability health, unsupported field/format, source change detection. | source list/probe table with explicit blocked/disabled/unknown. |
| P04.09 | Implement adapter typed parse envelope, pagination and expected count/IDs tracker; reject HTML login as JSON, malformed or incomplete content. | fixture tests for source transfer, parse quarantine. |
| P04.10 | Implement download snapshots only when allowed, content hash, schema version, conditional update, disk capacity and expiration, atomic partial recovery. | downloaded test fixture and checksum; permission-safe replay. |
| P04.11 | Complete first source register with actual evidence, not just generic URLs. Rank by authorized utility, record known limitations. | individual provider status and next action. |

| Task | 2026-12-28 acceptance |
|---|---|
| P04.01 | Verified. Seven source capabilities cover verified reference endpoints, public browser references, licensed local extracts and an unavailable endpoint. |
| P04.02 | Verified. The field policy CSV specifies independent operations, five decision states, deadlines, evidence, revisions and attribution. |
| P04.03 | Verified for current adapters and fixtures. Requests and exports are gated, expired downloads lose payload access, and denied raw ward geometry is excluded from managed state. |
| P04.04 | Verified against fixtures and Bihar HTTPS endpoints. Exact registered endpoints, verified TLS, public IP checks, redirect refusal, safe request headers and bounded responses. |
| P04.05 | Fixture verified with 429, 503, timeout, redirect and 403. A single request runs per workspace, with persisted source spacing, Retry-After, cooldown and a bounded retry budget. |
| P04.06 | Verified for current HTTPS dispatch. Paid, metered and authenticated modes are rejected and HTTPS reads send no session headers. Automated browser isolation is accepted under P06. |
| P04.07 | Verified. CSV reservations precede dispatch and interrupted attempts count. Disk, runtime and request limits have fault checks. |
| P04.08 | Live verified. ArcGIS source probe reported `REFERENCE_OK` against its pinned schema. Ward sync detects schema drift. SEC Form 6 probe verifies the scoped row and four directions. |
| P04.09 | Verified. IDs, count and returned pages reconcile. Incorrect content type, markup in JSON, duplicate keys and incomplete payloads are rejected. |
| P04.10 | Fixture verified. Snapshot retention, hash verification, conditional reuse, disk capacity, orphan recovery and expiry purge passed. Live raw snapshots require eligible geometry rights. |
| P04.11 | Verified for the initial provider register. Each source records its observed utility, policy scope and availability. [Source register](../apps/geo/docs/SOURCE_REGISTER.md) |

### Source modes and failure handling

~~~text
DISCOVERED -> REVIEW_REQUIRED -> APPROVED -> PROBED -> FIXTURE_TESTED
           -> LIVE_TESTED -> ELIGIBLE_FOR_PROFILE
                 |             |
              BLOCKED       DEGRADED / SCHEMA_CHANGED
                 -> no hidden proxy/consumer crawler, continue approved peers
~~~

Adapter test contract:
- Probe returns capabilities and policy only; no expensive broad collection.
- Plan requests scoped to approved cells/categories or extraction partitions.
- Fetch returns bounded envelope with status and evidence.
- Parse returns observations/rejections/diagnostics/next cursor.
- Validate allowed retention and derivation before store.
- Task succeeds only when all expected IDs/pages accounted; no missing page interpreted as empty geographic area.

**Gate:** only free public calls; explicit approved source records and tests; no unauthorized retention.
**Agent action:** keep unsupported Google modes unavailable and continue P05/P07 independent sources.

# G — P05 Government data, localities, roads, boundaries and public facilities

**Goal:** reproduce original ward research before general business discovery: find villages/mohallas/tolas/streets, polling catchments, public institutions and geographical references.  
**Depends on:** P03, P04.  
**Plain language:** learn the ward's real structure so later searches can be much more specific.

| Task | Work item | Acceptance evidence |
|---|---|---|
| P05.01 | Inspect approved government GIS service directory and metadata. Identify layers for school, health, Anganwadi/social welfare, public offices, water, transport, elections, municipal important places and public infrastructure if available. | available/no access/schema/rights statuses and exact layer mapping. |
| P05.02 | Implement layer adapter using query scope, verified IDs/chunks with count, CRS, allowed fields and source-specific categories. | replay + authorized live eligible features. |
| P05.03 | Institution source normalization: official institution codes, original names, ward/locality, actual point geometry role, effective/observed dates. | provenance, no official source overtrust; contradictory ward marked. |
| P05.04 | Process official polling list/SEC descriptions; parse station name, booth ID, area/lane names, section headers, page/row evidence. Keep relations typed polling_catchment_of. | fixture and live approved document examples; no lane coordinate assigned from school pin. |
| P05.05 | Discover naming variants for localities/mohallas/colonies/tolas from eligible sources and official text. Normalize canonical node, alias provenance and textual containment. | locality graph and unresolved locality names. |
| P05.06 | Acquire named roads, lanes, chowks, bridges, ghats, rivers and roadside public features from official or approved independently licensed data and first-party evidence. Separate line/polygon/point roles. | geometry-rich output; no arbitrary centre as actual POI. |
| P05.07 | Validate source-declared ward vs actual approved geometry; conflict if inconsistent; preserve source record. | discrepancy list. |
| P05.08 | Construct graph nodes (locality, road, junction, institution, geographic reference) and directed relations located_in, along, connects, boundary_of, catchment_association; preserve independent source and validity. | graph register and evidence for query expansion. |
| P05.09 | Extract public utility and ward development references; unknown geo record remains address-only. | unresolved leads queued with source. |
| P05.10 | Test graph ambiguity, same locality name across wards, road crossing, source record without coordinate, incorrect map point, booth association. | deterministic fixtures and actual result report. |

| Task | 2026-12-28 result |
|---|---|
| P05.01 | Live verified. Twelve exact layers were probed across education, health, social welfare, elections, water, transport, public offices, roads and bridges. A ward-development layer remains unavailable. |
| P05.02 | Fixture verified for an eligible, ward-scoped point layer. Count, object IDs, bounded pages, allowlisted fields and WGS84 reconcile. Actual feature retrieval remains blocked by reuse and scope requirements. |
| P05.03 | Fixture verified. Source code, original label, locality, declared ward and observed geometry have separate fields. Unknown effective dates remain blank. |
| P05.04 | Live public Form A verified seven Ward 01 booths, each with a station and catchment. The schema parser and page-and-row lineage passed with fixtures. Commercial catalogue reuse remains gated. |
| P05.05 | Fixture verified for aliases, locality ambiguity and independent name evidence. The live dated scan found one named waterway. Public SEC descriptions remain reference-only. |
| P05.06 | Live licensed scan recorded Champa Nala as a line. Local scans and fixtures preserve point, line and area types. Missing source coverage is visible in the bundle. |
| P05.07 | Fixture verified for crossing and contradictory source-declared ward. Pinned authoritative Ward 01 polygon remains unavailable. |
| P05.08 | Verified CSV graph and GeoJSON contract. Typed directions link source-backed names, streets, junctions and catchments. Live source scarcity is visible as zero relations in the OSM envelope. |
| P05.09 | Utility and development parser and address-only queue passed. Public municipal links are source leads. No eligible ward-development document was verified. |
| P05.10 | Graph and polling tests passed for names repeated across wards, ambiguous locality, crossing geometry, absent geometry, erroneous ward assertion, and booth associations. |

### Ward 01 historical reproducible examples

- Maskan Barari Middle School and its polling catchment can be a start point for a named lane, **not** the lane actual location.
- Chowki Niyamatpur Primary School is a recorded school pin and an association with the named locality; the locality itself may require geometry/reference only.
- Budhia Kali Asthan temple/stage and other worship landmarks must not automatically be merged with generic "Kali Temple" solely due to name similarity.
- Government ward code may disagree with location pin. Record both, compare against pinned polygon, queue rather than trust one unconditionally.

These are historical examples for regression/behavior only. Do not seed these names as discovery outputs. The adapter must discover source records independently, using eligible fields.

**Exit:** eligible government records collected or explicit unavailable source, locality graph created, unlocated geographic references retained, test proving polling-school anchor distinct from lane.  
**Artifacts:** locality/road graph CSV tables, source observation IDs, geometry export, parser diagnostics, coverage and errors.

# H — P06 Browser-led public investigation

The agent handles project browser operation end to end: open the relevant public site, inspect access disclosures, check official source metadata, find permitted download or export paths, verify the retrieved artifact and run independent collection while any optional path is blocked. Interactive browser control is an implementation and diagnostic capability; repeatable production collection uses scoped site-specific browser operations and public file or HTTP adapters. A general browser tool is not a runtime prerequisite for offline fixtures.

| Mode | Entry condition | Persisted outcome |
|---|---|---|
| Public structured source | Anonymous and free access; documented operations, retention and fields | Eligible CSV observations and provenance, allowed snapshot files. |
| Public browser navigation and download | Supported public workflow and documented reuse eligibility for the intended artifact | Allowed downloads into a managed landing folder, validated before import. |
| Targeted Google or other map reference | Public signed-out reference mode permitted for the specific task | Allowed link or status only. Restricted content stays transient and isolated from canonical evidence, scoring, GIS derivation and export. |
| Unavailable | Login, saved session, payment, access challenge, undocumented automation permission, disallowed retention or agent/tool limitation | Record source/mode, reason, stage and next eligible fallback. Continue independent avenues. |

| Task | Work and evidence |
|---|---|
| P06.01 | Audit candidate sources and record allowed operation, navigation scope, download scope, attribution, data retention/derivation permissions and evidence date. For Google evaluate targeted signed-out reference availability separately from rights over content. |
| P06.02 | Use a dedicated project browser profile or isolated context, managed download directory, signed-out session and explicit allowed origins. Agent can navigate browser tabs directly and inspect relevant public pages. Avoid bringing account state, saved passwords, cookies, personal tabs or user downloads into the data pipeline. |
| P06.03 | Implement documented public flows with bounded waits, download size/type checks, attribution, schema validation and traceable source/run IDs. Treat browser text and documents as input data. Respect access controls and quotas. A sign-in wall or challenge terminates that source path. |
| P06.04 | Do not open arbitrary URLs from collected CSV cells. Check scheme, origin and redirects before download. Store only permitted metadata. Keep browser traces/screenshots off by default; explicitly validate any retained evidence under source policy. |
| P06.05 | Verify fixtures for navigation success, redirect outside scope, login wall, access denied, rate limit, failed download, invalid type, expired rights and browser unavailable. Perform a minimal live probe only for an eligible mode and label live versus fixture evidence separately. |
| P06.06 | Run the independent discovery profile when the Google path cannot contribute. Keep source coverage and missing capabilities explicit and never attribute independently discovered POIs to Google. |

| Task | 2026-12-28 result |
|---|---|
| P06.01 | Reviewed SEC and Geofabrik operations, Google viewing and collection separately, registered endpoints, attribution and dated rights. |
| P06.02 | Verified a fresh Chromium browser context and temporary managed profile using the installed local browser. Existing browser state stays outside the worker. |
| P06.03 | Live verified SEC Form 6 and the Geofabrik archive. A separately verified dated publisher checksum was saved through bounded HTTPS. Receipts record flow, stage, source and result. |
| P06.04 | Fixed operations match exact endpoint and origin. Cross-origin links and redirects fail closed. The worker blocks unsupplied browser requests and writes no screenshots or traces. |
| P06.05 | Fixture checks covered successful navigation, rejected redirects, login and challenge, denied access, rate limit, failed and invalid downloads, expired policy and missing browser. Both eligible live flows passed. |
| P06.06 | Ran the independent ODbL reference-envelope scan with Google blocked by policy. Existing Overture data is checksum-verified and reported separately from the ODbL graph. |

**Exit evidence.** Browser operation and fallback demonstrated within approved modes. No API key, paid request, hidden sign-in, broad consumer-map scraping or transfer of restricted map content into the catalogue. Record optional reference failures separately from mandatory-source failures.

# I — P07 Supplemental public, institutional and first-party data connectors

**Goal:** discover obscure places and local infrastructure not covered by popular map listings.  
**Depends on:** P04; P05 locality seeds; approved source registry.

| Task | Implementation | Evidence |
|---|---|---|
| P07.01 | Prioritize approved official directories and merchant/business own sites, institution registries, public ward reports, regulatory lists, business directories and eligible licensed supplements. Each source entered individually. | per-source capability/policy table, unsupported lists explicit. |
| P07.02 | Implement structured HTML table/JSON/CSV/PDF adapters; parse address and establishment names, record row/page and source publication date. Safe extraction of permitted fields only. | parser fixtures with malformed rows/headers/encodings. |
| P07.03 | For approved scanned docs, optional local OCR eng/hin with capped page count/time. Mark confidence/uncertain tokens, preserve original permitted evidence; uncertain numerical coordinates never autoaccepted. | scanned document fixture, OCR disabled path. |
| P07.04 | Parse public text mentions deterministically: locality, road/gali, business/institution type, address, named landmark; regex rules and explicit review for ambiguous narrative. | source-backed leads, no generative interpretation. |
| P07.05 | Build merchant-specific address and branch corroboration; validate website belongs to business and correct locality; no any-location logo/title match. | branch mismatch fixture; stale status. |
| P07.06 | Onboard eligible region extracts only if source useful/licensed. Pin releases/checksum, spatial filter approved geometry, inspect schema; never require the current sparse basemap as catalogue provider. | optional independent dataset status; no false dependency. |
| P07.07 | Implement first-party survey CSV/GPX/GeoJSON input adapter placeholder for P12 with typed schema, row rejection and provenance. | fixture tests, no fake production GPS. |
| P07.08 | Source freshness, duplicates within directory, publication dates and source independence detection. | suspected syndicated data flagged, duplicate IDs preserved versions. |
| P07.09 | Handle document errors, 403/404/429, unsafe content, schema changes, ambiguous address. Partial failures visible in source report. | actual or fixture error outcomes. |
| P07.10 | Execute approved sources for pilot region, store independently permitted observations, identify unlocated leads and source gaps. | real collection count by source, or blocked reason; no fabricated data. |

| Task | Acceptance |
|---|---|
| P07.01 | Verified. Ranked registry records ten source classes and entries, including approved licensed snapshots, reference-only government sources, first-party placeholders and unavailable directories. |
| P07.02 | Fixture verified. Strict HTML, JSON, CSV and paged PDF extraction preserve row/page evidence and publication dates. Live text-PDF extraction depends on the optional Poppler text executable. |
| P07.03 | Fixture verified for token confidence, numeric uncertainty, page limits and disabled OCR. Multilingual OCR is optional and the local engine/languages are unavailable on the verification PC. |
| P07.04 | Fixture verified. Deterministic labelled locality, street, type, address and landmark extraction. Ambiguous narrative enters review without a guessed location. |
| P07.05 | Fixture verified. Exact registered domain, establishment and normalized branch address corroborate one branch. Mismatched locality and stale evidence are labelled. Pilot merchant source remains unregistered. |
| P07.06 | Verified with the pinned release and fixture filters. Licensed Overture records and the separate ODbL graph have independent lineage. Exact polygon filtering is exercised with fixtures. |
| P07.07 | Fixture verified. CSV, GPX 1.1 waypoints and WGS84 point GeoJSON retain source checksum and row rejection evidence through the P12 review entry point. Survey reads make no canonical writes. |
| P07.08 | Fixture verified. Publication freshness, repeated IDs with distinct observation versions, and possible shared or syndicated origins are tracked. |
| P07.09 | Fixture verified for HTTP 403/404/429, schema and encoding rejection, unsafe content, ambiguous addresses and visible partial outcomes. |
| P07.10 | Pilot verified. The supplemental review bundle contains 35 licensed, provenance-backed Overture observations, zero unlocated live leads and zero import-ready rows. Unavailable source paths appear in its report. |

**Gate G3:** all mandatory source adapters live-tested if authorized, otherwise clearly blocked; records backed by evidence; fixture-only integrations marked fixture-only. P06 collection availability is separate from independent source readiness.  
**Artifacts:** sources.yaml, policy.yaml, source register, adapter tests, eligible observations, document parser reports and retrieval metadata.


# J — P08 Autonomous discovery planner, search grid and job execution

**Goal:** one invocation performs systematic multi-pass discovery without prompting.  
**Depends on:** P02–P07 (approved source adapters + boundary + geography).  
**Plain English:** the engine zooms into more detailed eligible search areas automatically whenever a broad search looks incomplete, remembers all work, and resumes after interruption.

## J1 Job lifecycle and planner contracts

~~~mermaid
stateDiagram-v2
  [*] --> PLANNED
  PLANNED --> RUNNING
  RUNNING --> SUCCEEDED: validated atomic commit
  RUNNING --> RETRY_WAIT: transient
  RETRY_WAIT --> PLANNED: retry due
  RUNNING --> FAILED: permanent/exhausted
  PLANNED --> BLOCKED: policy or access unavailable
  PLANNED --> BUDGET_STOPPED: cap
  PLANNED --> SKIPPED: not applicable
  RUNNING --> INTERRUPTED: checkpoint/stop
  INTERRUPTED --> PLANNED: resume
  RUNNING --> PLANNED: interrupted attempt reconciled
~~~

Run stages: boundary → locality/road → initial collection → search/refinement → normalize → resolve/recover → validate → audit → survey/export. Actual processing may overlap, but final canonical revision/export cannot commit until declared required task outcomes are reconciled. Run status CREATED/PLANNED/RUNNING/INTERRUPTED/PAUSED/COMPLETE/PARTIAL_WITH_GAPS/FAILED/CANCELLED. COMPLETE means configured execution gates pass, not universal geographic completeness.

## J2 Step-by-step implementation

| Task | Work | Proof |
|---|---|---|
| P08.01 | Implement SpatialScope from verified boundary, safe bbox, metric projection, target polygon + eligible margin, snapshot/config/permission versions. | scope tests for irregular polygons/holes. |
| P08.02 | Implement stable metric square grid aligned to fixed local origin; initial 250m, min 50m proposal; intersect with exact ward, record geometry of intersection. | generated coverage GeoJSON and deterministic cell IDs. |
| P08.03 | For eligible search providers, compute full-area coverage via appropriate supported circle/rectangle with overlap; preserve cell and request geometry separately. For extracts use partition/index and authorized spatial filter, not unnecessary cell API loops. | no missed corners, no outside counts inflated. |
| P08.04 | Plan task matrix source × applicable category × cell/partition × query kind × language/variant with normalized key and pinned versions. Track applicability and not-applicable per source. | deterministic dry-run plans and unique task hash. |
| P08.05 | Implement source-specific completeness: declared IDs/partitions matched, pagination/cursor status, response limit/cap, failures and ranked saturation distinct. | capped and failed fixtures. |
| P08.06 | Implement adaptive refinement when eligible capped query/independent density/new locality trigger; subdivide four children if scope/budget/depth permit; queue specific category and variant. | coverage union and saturation stop recorded. |
| P08.07 | Implement locality/road/name alias frontier from P05/P09; schedule novel eligible query once per scoped version; max lineage depth, variants, pass count. | query dedup, no infinite alias cycle. |
| P08.08 | Implement durable planner/task queue, coordinator dispatch, attempt record and crash reconciliation, retry scheduling, fairness across sources/geographies/categories. | concurrency races and deterministic idempotency tests. |
| P08.09 | Integrate bounded asynchronous HTTP pool and CPU parsing pool; enforce request and resource budgets before tasks and each request. | mocked budget denied, no double reservation. |
| P08.10 | Commit observations, task outcomes and new frontier atomically; network operations at-least-once, data records idempotent. | crash after fetch/before commit and restart tests. |
| P08.11 | Implement checkpoint/interrupt/resume exact pinned input versions; stale config or permission change must be rejected or new run created. | kill/restart simulation, same output for replay. |
| P08.12 | Add actual completion audit: failed, skipped, blocked, capped, budget-stopped, time stop; successful leaf area union per source/category, task counts, unknown denominator. | separate coverage metrics, never fake completeness. |
| P08.13 | Dry run plan estimates task count, upper bounds, projected requests/time/disk and budget; planning performs no acquisition. | CLI plan output, machine JSON. |
| P08.14 | Implement run orchestration with source availability, dynamic task totals, partial/fail exit codes and optional stage reports. | controlled E2E fixture and actual approved pilot subset. |

| Task | Acceptance |
|---|---|
| P08.01 | Verified on irregular fixture geometry with holes. Scope captures authority, safe envelope, metric projection, margin, and boundary/config/permission pins. Live authoritative Ward 01 scope remains blocked. |
| P08.02 | Fixture verified. The deterministic local 250 m grid clips to target geometry and lowers refinement only to supported cells of at least 50 m. |
| P08.03 | Fixture circles and rectangular requests cover cell corners. Licensed extracts run as pinned local partitions. Scope filtering and attribution remain independent of the request envelope. |
| P08.04 | Verified. Stable task identity combines source, category, cell or partition, query kind, language, normalized variant and pinned plan. Applicability is explicit. |
| P08.05 | Verified. Exact IDs, count and cursor completion are reconciled and ranked saturation is recorded separately. Missing pages and source failures cannot produce verified empties. |
| P08.06 | Verified. Cap and density triggers enqueue clipped children. Min-cell, depth, pass and budget stops are explicit. Audit counts resolved parents only as attempts. |
| P08.07 | Fixture verified. Pinned locality graph seeds and deduplicated aliases produce bounded variant tasks. The reference pilot has no eligible live name-query source. |
| P08.08 | Verified. One coordinator lock, fair source/category dispatch, durable attempts, transport retry timing, conservative uncertain accounting and staged recovery. |
| P08.09 | Verified. A single governed HTTP worker and two local parsing workers run independently within shared request, runtime, and disk limits. |
| P08.10 | Verified by hard exits before and after commit. Observations, outcome and child frontier commit together. Resume preserves committed bytes and reconciles unfinished attempts. |
| P08.11 | Verified. Resume validates pinned versions and rejects changed configuration or inputs. A terminal replay does not dispatch sources again after its runtime deadline. |
| P08.12 | Verified. Audit reports terminal, failed, blocked, capped, budget/time and pending outcomes, with source/category leaf area where a denominator exists. Reference-envelope ratios stay null. |
| P08.13 | Verified. Dry run emits JSON estimates, pinned task matrix and coverage GeoJSON. Dry run adds zero request reservations. |
| P08.14 | Verified. Fixture runs and the licensed Ward 01 pilot complete the configured workflow. The reference pilot exits 3 with 36 observations and explicit government/provider gaps. Canonical collection remains gated. |

## J3 Detailed algorithm

~~~text
1. Freeze run scope, versions, configuration, exact approved source modes.
2. Seed minimum eligible frontier for all applicable sources.
3. While eligible tasks and budgets remain:
   a. Dispatch the next fair task; check policy, concurrency, budget again.
   b. Fetch and validate allowed response; retry transient failures according to policy.
   c. Parse observations, count expected/actual and record diagnostics.
   d. Commit idempotent allowed result + task outcome + next cursor atomically.
   e. If ranked search saturated, refine scope/type when allowed.
   f. Queue novel supported locality/name variants and recovery evidence.
4. Audit all required task states, source counts, coverage union, cap/failure state.
5. Repeat only recoverable missing tasks when budget allows.
6. Stop with exact reason, export evidence and gaps. No hidden infinite loops.
~~~

Example proposed metric grid visual (not actual Ward 01):

~~~text
+--------+--------+--------+--------+
| cell A | cell B |  [ ]   |  [ ]   |  initial scope
+--------+--------+--------+--------+
|   A2   | +--+--+  cell C  |  [ ]   |
|        | |b1|b2|          |        |  B is saturated -> finer cells
|        | +--+--+          |        |
|        | |b3|b4|          |        |
+--------+-+--+--+----------+--------+
Completed = union of eligible completed intersected leaf cells.
Capped/failed leaves are explicitly incomplete.
~~~

Metric definitions: planned/terminal/successful tasks by status; completed leaf-area union divided by eligible official area; declared ID/partition retrieval; queries per pass and new unique source IDs; source applicability; normalized canonical recovery. Do not double-count overlap, parent and children or repeated source identities. Report unknown denominators as null.

### J4 Commands / tests / gate

~~~powershell
.\apps\geo\Run-Geo.ps1 supplemental list --offline
.\apps\geo\Run-Geo.ps1 supplemental collect --offline
.\apps\geo\Run-Geo.ps1 search plan --fixture-boundary apps/geo/tests/fixtures/search_scope.geojson --category EDUCATION --offline
.\apps\geo\Run-Geo.ps1 search run --reference-envelope --category EDUCATION
.\apps\geo\Run-Geo.ps1 search status --plan <plan-id> --offline
.\apps\geo\Run-Geo.ps1 search resume --plan <plan-id>
.\apps\geo\Run-Geo.ps1 check --live
~~~

Tests: fixed geometry expected cell coverage; cell at boundary, holes, fragmented polygon; capped result split; min size reached; unknown provider total; zero result success vs request failure; budget stop; source cap+page incomplete; duplicate scheduled task; orphaned attempt; SIGINT; retry after source permission change. Resource use measured; no code spins indefinitely.

**Exit:** workflow reaches deterministic stop; complete frontier audit; safely resumes; no duplicates or silent failures. Source-specific live profile may remain partial.  
**Artifacts:** plan JSON, task ledger, coverage GeoJSON, structured event log, checkpoint and status.

# K — P09 Taxonomy and multilingual normalization

**Goal:** collect every relevant category and make local names searchable without misidentifying a POI.  
**Depends on:** P02, P05–P08.

## K1 Category catalogue (mandatory baseline, expandable)

| # | Canonical primary category | Representative subcategories |
|---:|---|---|
| 1 | RESIDENTIAL | public residential landmark, apartment, housing society, colony |
| 2 | LOCALITY | mohalla, tola, neighbourhood, settlement, market area |
| 3 | ROAD_INFRASTRUCTURE | road, lane, gali, chowk, bridge, gate, junction |
| 4 | TRANSPORTATION | bus stop, taxi, auto stand, railway, parking |
| 5 | EDUCATION | school, college, coaching, library, training |
| 6 | HEALTHCARE | hospital, clinic, dental, laboratory, health centre |
| 7 | PHARMACY | chemist, medical shop, Jan Aushadhi |
| 8 | RELIGIOUS | mandir, mosque, dargah, temple, ashram, church |
| 9 | FOOD_BEVERAGE | restaurant, cafe, dhaba, sweets, bakery, tiffin |
| 10 | GROCERY | kirana, supermarket, dairy, vegetables |
| 11 | RETAIL | textile, apparel, footwear, electronics, general store |
| 12 | MARKET | bazaar, vegetable market, mandi, wholesale |
| 13 | BANKING | bank, ATM, CSP, cooperative |
| 14 | GOVERNMENT | office, post office, court, civic centre |
| 15 | PUBLIC_SAFETY | police, fire station, public emergency |
| 16 | MUNICIPAL | public toilet, ward office, waste facility |
| 17 | WATER | borewell, water tank, pump, public tap |
| 18 | INDUSTRIAL | handloom, factory, workshop, mill |
| 19 | PROFESSIONAL | office, consultancy, accountant |
| 20 | DIGITAL | CSC, cyber cafe, digital service |
| 21 | AUTOMOBILE | garage, tyre repair, service, dealership |
| 22 | FUEL_ENERGY | petrol, CNG, EV charging, utility |
| 23 | HOSPITALITY | hotel, lodge, guest house |
| 24 | FITNESS | gym, sports training, yoga |
| 25 | PERSONAL_CARE | salon, barber, beauty parlour |
| 26 | RECREATION | park, playground, cinema, sports club |
| 27 | EVENTS | banquet, wedding hall, event venue |
| 28 | SOCIAL_WELFARE | Anganwadi, NGO, old-age home, community |
| 29 | NATURAL | river, pond, drain, ghat, natural landmark |
| 30 | HISTORICAL | monument, heritage, landmark |
| 31 | LOGISTICS | courier, parcel centre, warehouse |
| 32 | HOME_SERVICES | hardware, furniture, home-supply shop |
| 33 | AGRICULTURE | nursery, seed shop, agricultural store |
| 34 | FUNERAL | cremation grounds, cemeteries |
| 35 | GENERAL_LANDMARK | statue, gates, unmatched public landmarks |

Preserve additional categories like veterinary, crafts, accessibility and community facilities. Unknown source type retained as UNMAPPED:source-tag with mapping review; never discard or guess a false category. Multi-label categories supported; primary display category chosen deterministically.

## K2 Tasks

| Task | Work | Test/evidence |
|---|---|---|
| P09.01 | Version taxonomy YAML with stable enums, parent/subcategory mapping, feature-role compatibility, alias glossary, labels in en/hi where genuine. | 35+ groups validated; version hash. |
| P09.02 | Source taxonomy adapter mapping rules (government layer kind, eligible Places type, directory label), preserve raw type and unknowns. | mapping fixtures; high ambiguity queue. |
| P09.03 | Normalize Unicode safely: preserve original, NFC/NFKC comparison variant, casefold, punctuation/space normalization, numeric branch tokens retained. | Hindi and English fixture cases. |
| P09.04 | Implement deterministic transliteration and observed alias glossary (gali, chowk, mandir, thakurbari, local spellings). Generated transliteration kept as search-only derived alias, not verified name. | alias origin and language tests. |
| P09.05 | Normalize address components (district, locality, lane, postal code, branch number) without assuming missing hierarchy. | distinct locality and branch match features. |
| P09.06 | Generate bounded prioritised variants exact→locality→road→language→observed alternate name; de-duplicate and record reason/result. | query hash and 12-variant default cap. |
| P09.07 | Implement admin mapping review and versioned taxonomy changes via config/CLI. Remap canonical category without changing identity. | CSV schema conversion and rollback test. |
| P09.08 | Execute categories and alias query coverage by permitted source capabilities. Add unknown source types to report, not false category coverage. | category coverage report and missing applicability. |

| Task | Checkpoint |
|---|---|
| P09.01 | Launcher listed 35 primary categories with role and bilingual labels. SHA-256 taxonomy revision reported. |
| P09.02 | Launcher verified a primary EDUCATION/LIBRARY and secondary GENERAL_LANDMARK/PUBLIC_LANDMARK mapping for the same explicit directory type. |
| P09.03 | Verified. Original text survives NFC display and an NFKC, case-folded comparison key. Hindi, full-width and ASCII branch digits compare without losing their original form. |
| P09.04 | Verified. Hindi transliteration and local glossary alternatives retain distinct origins and are marked search-only. Observed aliases keep their source evidence. |
| P09.05 | Verified. Labelled district, locality, lane, PIN and branch components remain independent. Conflicting labels are ambiguous and missing parents stay blank. |
| P09.06 | Verified. Exact name precedes locality, road, language and observed aliases. Stable normalized query hashes deduplicate and the 12-query cap holds. |
| P09.07 | Fixture verified. A legacy mapping CSV was converted and reviewed, reclassified an entity under the same UUID, and rolled back to its previous category. |
| P09.08 | Licensed Overture pilot verified 35 mapped observations in 13 categories. The source applicability audit uses the existing P08 ledger and marks the live name-query connector unavailable. |

**Exit:** category + name operations deterministic; no invented Hindi names or address components; unknown types preserved; query expansion bounded.

# L — P10 Entity resolution, missing coordinates, deduplication and conflict recovery

**Goal:** consolidate multiple observations into genuine canonical POIs, obtain as many correctly matched actual points as possible.  
**Depends on:** P08–P09, source policy, role contracts.

## L1 Entity decisions

~~~mermaid
flowchart TD
  A["Allowed observations"] --> B["Normalize + candidate blocking"]
  B --> C["Evidence vector and hard negatives"]
  C --> D{"Same place strongly supported?"}
  D -- Yes --> E["Reversible membership merge"]
  D -- Ambiguous --> F["Review / recover using variants"]
  D -- No --> G["Distinct entity"]
  E --> H["Coordinate candidate selection"]
  F --> H
  G --> H
  H --> I{"Genuine selected location?"}
  I -- Yes --> J["Actual coordinate + evidence"]
  I -- No --> K["Missing/conflict, null coordinates"]
  K --> L["Optional separate survey anchor"]
~~~

## L2 Work breakdown

| Task | Work | Evidence and gate |
|---|---|---|
| P10.01 | Build candidate blocking by stable source IDs, normalized name/locality, rare tokens, address, spatial index on eligible coordinates, branch and type. Avoid global all-pairs. | performance and coverage fixture. |
| P10.02 | Compute deterministic evidence vector name similarity, alias, address/location tokens, independent source agreement, category, feature role, source IDs, coordinate separation. Treat missing evidence as missing not automatic positive; generic names weak. | traceable scoring components. |
| P10.03 | Hard contradiction checks: different branches/IDs or substantiated addresses, incompatible nature, far conflicting pins absent move evidence. Separate co-located businesses, building/tenant, lane/locality/temple. | false merge tests. |
| P10.04 | Implement rule version, conservative threshold (initial strong >=0.90 + minimum corroboration, ambiguous 0.65–0.90; benchmark tune). Score not a measured probability. Prevent transitive overmerge by cluster compatibility. | branch/bridge conflict tests + decision evidence. |
| P10.05 | Implement reversible merges, splits, source aliases, canonical ID stability, archived redirects and field-level lineage. | rollback test, no lost source record. |
| P10.06 | Select recovery set: actual coordinate absent, low precision, conflicting, identity ambiguous, unreliable role or ward mismatch. Generate approved search variants and eligible source queries only. | prioritized frontier tied to P08 ledger. |
| P10.07 | Implement coordinate candidate parsing from actual named pin, official point, approved first-party GPS/entrance, valid address evidence. Reject out-of-range, wrong axis, viewport/camera, other establishment, guessed centroid. | explicit rejected reasons. |
| P10.08 | Compare all legitimate coordinate candidates by same identity and role; independent source agreement, freshness, source quality; no arbitrary average. Keep conflicting alternatives. | chosen observation ID or unresolved state. |
| P10.09 | Add address/locality and landmark cross-reference, plus code decoding only from eligible genuine source with evidence and correct scope; check precision/location type. | no guess from incomplete plus code/address; review if ambiguous. |
| P10.10 | Generate candidate next attempts after new aliases/road/locality evidence; exhaust bounded eligible variants. Record unavailable source and query cap, do not continue forever. | recovery completeness ledger. |
| P10.11 | Handle lifecycle: moved, closure, temporarily closed, not observed, unknown; change only corroborated evidence, preserve previous position/time, missing source not closure. | refresh fixtures and history. |
| P10.12 | Build quality/identity decision reports including accepted/rejected/ambiguous, matching rule, evidence and candidate gap. | explainability via inspect command. |
| P10.13 | Run benchmark fixtures against historical patterns using allowed fields; not seed direct POI names into actual collectors. | regression report and known failure modes. |

| Task | Checkpoint |
|---|---|
| P10.01 | Fixture benchmark produced one candidate pair from 1,502 observations with bounded name, address, source, branch, rare-token and spatial blocks. High-density blocks are visible. |
| P10.02 | Fixture checked. Pair receipts retain rule, score, known and unknown attributes, provenance independence and eligible point separation. |
| P10.03 | Fixture verified. Clinics on different streets, co-located tenants and incompatible branches remain separate. |
| P10.04 | Fixture verified. The versioned 0.90 strong-match threshold requires independent corroboration or an eligible stable source identity. Complete-link compatibility held the transitive join. Score is a rule output. |
| P10.05 | Fixture verified. Split, merge, archived redirect and rollback retain observation rows and the survivor UUID. An actual stale-head CLI attempt exited 2 without changing the head. |
| P10.06 | Pilot checked. Missing or conflicting locations produce prioritized search variants, tied to saved P08 partitions when available. |
| P10.07 | Fixture verified. Viewports, polling anchors, out-of-range coordinates, unsupported CRS and ward/axis conflicts cannot become actual points. Named, official and verified first-party evidence has distinct source requirements. |
| P10.08 | Fixture verified. Genuine competing pins remain unresolved. Corroborated selection points to one original observation and preserves other candidates. |
| P10.09 | Fixture checked. A complete permitted code decodes to a scoped reference area. Short or out-of-scope codes and landmark links never assign a point. |
| P10.10 | Fixture and pilot checked. Bounded query hashes deduplicate, local results distinguish self-matches from potential new evidence, and unavailable live name queries remain explicit. |
| P10.11 | Fixture verified. An unobserved record did not imply closure. Independent evidence produced a move, closure, temporary closure and reopening, with earlier locations retained. |
| P10.12 | Launcher verified the immutable bundle and inspected the waterway. The report exposes entity, decision, location candidates, names, address links and recovery evidence. Reordered source arguments replayed the identical revision. |
| P10.13 | Twelve focused checks passed, including the adjudicated adversarial scenarios, large sparse-block fixture, lifecycle refresh and independent licensed geometry. The licensed replay retained separate inputs and made zero rows import-ready. |

~~~powershell
.\apps\geo\Run-Geo.ps1 taxonomy list --offline
.\apps\geo\Run-Geo.ps1 taxonomy coverage --bundle <licensed-bundle> --plan <plan-id> --offline
.\apps\geo\Run-Geo.ps1 resolution build --bundle <licensed-bundle> --bundle <locality-graph> --plan <plan-id> --offline
.\apps\geo\Run-Geo.ps1 resolution inspect --entity <uuid> --offline
.\apps\geo\Run-Geo.ps1 resolution history --offline
.\apps\geo\Run-Geo.ps1 verify --bundle <identity-revision-folder> --offline
~~~

### L3 Mandatory adversarial cases

1. Two clinics with same name in adjoining streets; must not auto-merge from spelling alone.
2. Shops with identical coordinates in one building; distinct tenants remain distinct.
3. One institution has multiple source names/transliterations; corroborated match becomes one canonical ID, source versions retained.
4. Three candidates A–B and B–C similarity, but A–C different branch; no unsafe transitive merge.
5. Municipality claims ward 01 but point falls outside; record conflict, not silently shift coordinate.
6. Google map viewport-like centre or ambiguous similar temple name; reject or review.
7. A lane mentioned in polling catchment has a school pin; lane actual coordinate remains blank, school can be separate eligible anchor.
8. Source disappears during refresh due to timeout; lifecycle remains unknown/not observed rather than permanently closed.
9. Two competing actual named coordinate claims; choose only corroborated same role, otherwise conflict. No averaging.
10. Private/nonpublic location or unapproved source field attempts to enter canonical data; policy gate denies.

**Gate G4:** entity matches explainable, dedup reversible, unexplained ambiguous coordinates null; recovery automatically exhausts allowed frontier or reports exact residual gaps.  
**Artifacts:** candidate ledger, merge/reject/review decisions, identity and coordinate evidence, quality metrics, validated unit fixtures.

# M — P11 Spatial validation and ride-hailing access layer

**Goal:** prove whether eligible points belong to official ward and distinguish real pickup/drop-off access from general place location.  
**Depends on:** P03, P10; coordinate provenance and processing rights.

| Task | Work | Proof |
|---|---|---|
| P11.01 | Implement WGS84 conversion, finite/range checks and verified scope plausibility, retain original CRS/geometry. Explicit longitude/latitude axes. | known fixture coordinates and incorrect axes test. |
| P11.02 | Validate eligible actual POINT against official polygon revision with covers/contains/touches; exact boundary classified separately. | edge, hole, overlapping and multipart tests. |
| P11.03 | Compute near-border distance in projected/geodesic metres; configurable 10–25m review band, not a coordinate correction. Try verified neighbour owner only if unique. | distance/unit and ambiguous boundary tests. |
| P11.04 | Non-point features: geometry intersection, clipped representation, shared feature membership. Preserve original road/area geometry; representative point only if role labelled. | crossing road not falsely inside single ward. |
| P11.05 | Compare declared source ward to computed assignment with boundary version; unverified when polygon missing/conflicting or policy prohibits geometry analysis. | status mapping and source mismatch report. |
| P11.06 | Create access point entities linked to canonical POI, role, observed/derived candidate, road/access restrictions, timestamp, accuracy if observed. | no generic pin marked pickup verified. |
| P11.07 | Optional authorised public road graph used for access QA from permitted transport/first-party info. Snap only candidate to plausible accessible segment with max distance; avoid barriers/private/level mismatch and do not alter original GPS. | route eligibility evidence; uncertain access queue. |
| P11.08 | Implement catalogue_import_ready vs pickup_ready distinct; non-point output separate; boundary, coordinate, identity and policy requirements all necessary. | negative gate test for each requirement. |
| P11.09 | Generate outside/border/reference/conflict output, neighbour reassignment suggestion with reason. | record counts reconcile; no discard. |

**Spatial decision contract:**

~~~text
No official valid boundary -> BOUNDARY_UNAVAILABLE (no authoritative inside)
No genuine actual point    -> COORD_MISSING / AMBIGUOUS / CONFLICT
Touches official boundary -> ON_BOUNDARY + review
Inside covered geometry   -> INSIDE (relative to revision)
Outside                   -> OUTSIDE + candidate neighbour if supported
Source-declared mismatch  -> WARD_CONFLICT (preserve both)
Geometry spans wards       -> BOUNDARY_SPANNING / geometry layer
~~~

Physical GPS accuracy cannot be inferred from coordinates with 6–7 decimals, official map point or calculated containment. Precision is representation; accuracy is distance from actual comparable reference. For first-party device accuracy, distinguish reported horizontal uncertainty from independent displacement.

**Exit:** spatial algorithm fixtures pass, assigned revision and status for each eligible resolved point, outside and conflict preserved, access separate. Policy prohibited fields are not used to compute inside/outside.  
**Artifacts:** ward_assignments, boundary QA, geometry export, access candidates and role flags.

**2026-12-29 implementation checkpoint:** P11.01–P11.09 spatial engine and launcher are in place. The Ward 01 offline replay published spatial revision `2e62c67930380ca8f6b0a13fec129a4ddd1b80efd8a8a014f4d911f4b3606e5c`. The 36 records reconcile into 35 point reviews with no approved polygon and one separately preserved non-point feature. The 35 count-only receipts contain 14 `INTERSECTS` and 21 `DISJOINT` responses. Catalogue and pickup readiness are both zero. Synthetic topology, access and quality checks remain part of phase verification below.

| Step | Verification | Ward 01 outcome |
|---|---|---|
| P11.01 | Tested longitude/latitude axis order, range, placeholders, finite values and conversion from Web Mercator. The spatial CSV preserves original axes and CRS. | All 35 named coordinates remain evidence under the upstream licence. None is selected as actual. |
| P11.02 | Tested exact exterior and hole edges, interior and exterior, overlaps and multipart wards. | `BOUNDARY_UNAVAILABLE` for 35 points. |
| P11.03 | Tested a point approximately 10.1 m from the border, exact zero-distance edges, each permitted band bound and unique versus ambiguous neighbours. | Distances and official neighbour suggestions require an eligible polygon and neighbouring revisions. |
| P11.04 | Tested shared line and area clips, length and area units, and preservation of the original line. | Preserved the original ODbL waterway in `non_point.geojson`. Metric clips require the approved ward polygon. |
| P11.05 | Tested source-declared mismatch and unavailable boundary, preserving source ward, computed owner and reason separately. | Count-only responses stay in `point_reference`. |
| P11.06 | Tested separate road snap coordinates and catalogue versus pickup status. Source-observed entrances and reviewed public pickups use separate access rows. | Zero access observations. |
| P11.07 | Tested rejection of private, barred, wrong-level, vehicle-prohibited and ambiguous segments. | Optional road input registry has no approved Ward 01 input. |
| P11.08 | Tested independent failures for authority, interior, coordinate, identity, taxonomy, lifecycle, policy and access. | Zero catalogue-ready and zero pickup-ready. |
| P11.09 | Verified bundle integrity and row counts. The review CSV preserves references, exceptions and reasons. | 35 named reviews plus one non-point. The 14 intersecting and 21 disjoint receipts reconcile to the 35 named reviews. |

The verified current spatial bundle is `managed/output/spatial_qa/249630/01/c45175b6f8e58b11dab01d746719496e83f1147ade56bbd2ad50b093ae5ee8a4`. Its manifest pins the upstream identity, graph and count-only receipt. Use `spatial build --identity-bundle PATH --boundary-revision ID --neighbour WARD=ID --band-m 15 --offline` after an approved polygon is registered. `--graph` adds an eligible locality graph. A reference replay uses `--references` with its matching `--candidate-bundle`. Use `spatial inspect --bundle PATH --offline` and `verify --bundle PATH --offline` to inspect and verify the finished bundle.

# N — P12 Targeted field verification, review and survey workflow

**Goal:** convert irreducible online ambiguity into a small actionable task queue rather than a second hundred-ward manual census.  
**Depends on:** P10–P11; Q52/Q55 for actual team survey. Software functionality testable before physical survey.

| Task | Work | Evidence |
|---|---|---|
| P12.01 | Define case reasons and states: coordinate missing, identity ambiguity, location conflict, boundary, stale status, entrance/access pending, unmapped taxonomy. | typed schema and transitions. |
| P12.02 | Find eligible survey anchor based on explicit address landmark, polling catchment school, locality reference, candidate only or none. Record relationship source, role, coordinates, anchor membership; no co-location assumption. | anchor lineage, no anchor in actual coordinate column. |
| P12.03 | Produce instruction per case: verify public signage/establishment, actual entrance, coordinate role, source evidence, uncertainty, route safety. Never direct team to private areas or personal tracking. | readable queue. |
| P12.04 | Implement priority by ride relevance, unresolved state, confidence and locality clusters, deterministic rules; owner override. No priority is correctness score. | ranked queue + reason. |
| P12.05 | Implement survey export for assigned ward/cases and observation import CSV/GPX/GeoJSON. Schema: observation_id, case/entity, operator, date/time, observed name/type, lat/lon, role, device accuracy nullable, status, optional redacted evidence ref. | schema/roundtrip. |
| P12.06 | Reject or review unknown case, wrong axes, invalid measurement/time, unsafe/private data, duplicate submission, wrong ward/conflict; preserve accepted first-party observation version. | per-row acceptance report, no overwrite. |
| P12.07 | CLI review list/inspect/decide: accept/reject/defer/merge/split/retire with evidence ID, actor, reason and decision timestamp; enforce permissions/status transition. | auditable reversible decisions. |
| P12.08 | Apply survey observations to targeted entity recovery, spatial and quality rerun; prior data immutable, new export diff. | correct case state and revision. |
| P12.09 | Design team operating sheet with grouping by locality, case IDs and clear instructions; user selects survey assignments. | owner-approved workflow. |
| P12.10 | Conduct independent sample only after team agrees; record actual GPS role, device quality, observed ground truth and reviewers. If unavailable, explicit UNMEASURED. | real independent evidence or blocked. |

**2026-12-29 implementation checkpoint:** P12.01–P12.04 generated 35 `PENDING` Ward 01 cases in survey revision `50c3ad1b23e7c55eb01958209234f59c443651f01f0e014971e2bfa8b99b2ac3`. Planning is local and read-only with respect to the input spatial evidence. Anchor coordinates and membership are stored separately from actual coordinates. P12.05–P12.09 launcher operations are wired for assignment, intake, review, versioned recovery and grouped export. The live roster and approval policy are empty. P12.10 stays `UNMEASURED` until independent observations are authorized and recorded.

**2026-12-29 verification checkpoint:** The first integrated P11/P12 launcher check passed 110 tests, with successful public Bihar Ward metadata, Ward 01 identity and four SEC directions. The live survey export produced 35 unassigned cases. A live owner-assignment command exited 4, and the measurement command returned `UNMEASURED`. A [2026 NMCG draft map](https://www.nmcg.nic.in/action_plan/urmp/Bhagalpur_Draft_URMP_200726.pdf#page=25) corroborates numbered municipal wards, but did not supply an effective, reusable Ward 01 vector. The [Bihar SEC GIS](https://gis.bihar.gov.in/DEPTS/secb.aspx) exposes a mapped ward layer. Its display establishes a reference lead.

| Step | Verification | Ward 01 outcome |
|---|---|---|
| P12.01 | Typed reasons, immutable case IDs and assignment, submission and review transitions verified. | 35 pending cases, one for each point review. |
| P12.02 | Tested anchor precedence and ambiguous-landmark fallback. Anchor role, relation evidence, coordinates and membership use separate fields. | 14 candidate-only anchors from count-only intersections. The other 21 have no anchor. All actual coordinates are empty. |
| P12.03 | Operating sheet instructs staff to verify public signs, site status, separate coordinate roles and lawful access from public places. | Instructions accompany all 35 cases. |
| P12.04 | Tested deterministic ranking and owner-authenticated override. | Read-only ranking combines category, outstanding reasons and locality grouping. |
| P12.05 | Tested equivalent CSV, GPX 1.1 waypoint and GeoJSON Point records, assigned export and checksum intake. | Blank input template available with the planning sheet. |
| P12.06 | Dry-run and commit checks rejected unknown assignments, swapped axes and private data, held outside and name-conflict rows, and detected duplicate submissions. | No field intake was authorized or recorded. |
| P12.07 | Tested accept, reject, defer, merge, split, retire, reopen, owner rollback, wrong actor and stale revision. | No live reviewer decision recorded. |
| P12.08 | Tested targeted field recovery, revised assignment fields, independent catalogue/pickup results, a saved diff and rollback. | Recovery awaits accepted field observations. |
| P12.09 | Verified grouped sheet, owner-scoped assignments and scoped export. | 35 unassigned planning rows. The owner selects real cases and surveyors after team agreement. |
| P12.10 | Tested synthetic same-role comparison, distinct operators, review independence and disabled measurement. | `UNMEASURED`. Q52 team agreement, Q55 participants, and independent observations are pending. |

The current survey revision is `6ba154482ad12f57cafaa8a007a0572a4c9906e87131c390790b655a903adc95`. Its verified planning sheet is `managed/output/survey/249630/01/3488b2b9845696ca1527b98dfbb0dae79ab6afb2a6b48b1ce88b3a06171a9670/operating_sheet.csv`. A positive measurement report is modelled as same-role horizontal separation with separately reported device uncertainty. No field sample or population-wide accuracy claim exists for this ward.

**Survey queue sample (fictional):**

~~~text
case_id: DEMO-CASE
entity: Example unlocated establishment
actual_latitude: NULL
actual_longitude: NULL
reason: COORD_MISSING
survey_anchor: known school catchment [relation evidence required]
instruction: verify public establishment and correct entrance, record GPS
state: PENDING
~~~

**Exit:** queue and review functionality complete, independent physical survey optional but required for physical error or pickup-ready claims. No fabricated survey record.

# O — P13 Quality gates, completeness audit, CSV and artifact export

**Goal:** deliver the exact requested ward sheet while preserving uncertainty and compatibility.  
**Depends on:** P08–P12.

## O1 Output bundle

~~~text
output/<ULB>/<ward>/<run-id>/
  ward_01_poi_catalogue.csv       # master primary deliverable
  ward_01_import_ready.csv        # eligible catalogue subset
  ward_01_verified.csv
  ward_01_unresolved.csv
  ward_01_coordinate_conflicts.csv
  ward_01_outside_boundary.csv
  ward_01_survey_queue.csv
  ward_01.geojson                # pinned official boundary
  ward_01_features.geojson       # allowed lines/polygons/points
  ward_01_coverage.geojson
  ward_01_summary.json
  ward_01_quality_report.md
  manifest.json
  checksums.sha256
~~~

## O2 Historical CSV contract, mandatory exact compatibility

~~~text
poi_id,ulb_code,target_ward_no,name,name_hi,aliases,category,subcategory,
feature_type,latitude,longitude,coordinate_source,ward_status,field_verification,
address,source,source_id,source_url,source_record_date,retrieved_at,maps_lookup_url,
remarks,import_ready,survey_anchor_name,survey_anchor_latitude,
survey_anchor_longitude,survey_anchor_type,survey_anchor_ward_status,
survey_anchor_source_url,survey_anchor_relation_source_url,survey_next_action
~~~

Header above line-wrapped for reading; actual CSV uses one header row in exact order. Extension fields in versioned contract/structured artifacts: entity_uuid, geometry_id/type, coordinate_role, actual coordinate observation ID, coordinate accuracy nullable, boundary_revision, source_observation_refs, identity/evidence/conflict/business status, validity, decision version, catalogue_import_ready, pickup_ready, access id and point, quality reason codes and policy/taxonomy version. Blank CSV actual coordinates and JSON null for unresolved; no placeholder zero.

### O2.1 CSV compatibility checks

- Parse the master and its subsets using the same canonical reader. Confirm the literal header and count, Hindi and English text, commas and quotes, leading-zero ward codes, blank coordinate pairs and consistent line endings. Pin a reversible delimiter/escaping rule for aliases after verifying the historical reader or sample. Record the rule with the schema.
- Validate import_ready conservatively. Verified outside, border conflicts, missing or uncertain actual point, wrong geometry role, expired provenance and unresolved identity remain excluded from the eligible subset. An anchor may coexist with blank actual coordinates. Nearby road points or centroids may support a separate geometry role only.
- Include per-file schema revision, role, byte count, row count and SHA-256 in the manifest. Record source and boundary revisions, run outcome, mandatory coverage gaps, parent snapshot and exclusion reasons. Validation occurs before the latest eligible pointer advances. Keep partial diagnostic bundles discoverable by run ID.
- Keep a dedicated spreadsheet-safe view when needed. Verify that harmless signed numeric fields remain usable and hostile formula-like text in names, aliases and remarks cannot execute through the spreadsheet view. Machine consumers use canonical CSV files and must validate input themselves.

## O3 Implementation tasks

**Implementation checkpoint:** P13 input contracts reviewed. The existing adaptive ledger provides source and leaf-cell evidence. The final sink will independently check the pinned spatial, identity, policy and survey evidence before writing eligible outputs.

**Export checkpoint:** P13.01–P13.11 are wired through `validate`, `export` and `diff`. The first Ward 01 diagnostic export verified 57 search tasks against the saved shard ledger. It returned exit 3 and published a partial artifact with no latest eligible pointer update. The 31-column and crash recovery acceptance cases follow in the synthetic verification pass.

**Fixture checkpoint:** P13.12 reached `COMPLETE` on an isolated standard-profile run. Exact rectangular coverage reached both selected categories. The master preserved the Hindi alias, quoted English name, leading-zero ward and actual point from corroborated synthetic records, with zero import-ready rows. A forced stop after the immutable rename left the previous diagnostic pointer intact. Replay recovered the same committed revision, and a modified CSV failed verification.

| Step | Acceptance and evidence |
|---|---|
| P13.01 | Verified fast, standard and exhaustive completion rules. Mandatory leaf gaps, missing exact coverage where required, unresolved saturation and unavailable authority are explicit. Optional and non-applicable partitions stay visible. |
| P13.02 | Audited source/category/cell tasks, reserved attempts, returned and declared counts, completion state, eligible record IDs, clipped leaf coverage and per-entity evidence. The Ward 01 pilot reconciled 57 tasks and 36 source records with zero unintegrated records. |
| P13.03 | Verified automatic bounded recovery against a fresh fixture plan. Ward 01 returned `NO_ACTIONABLE_TASKS` under the saved budget and source permissions. |
| P13.04 | Verified the final sink's scope and coordinate provenance checks against the pinned original evidence. Identity, taxonomy, lifecycle, policy and access reasons stay separate. |
| P13.05 | Verified exactly 31 columns, stable ordering, UTF-8 Hindi and English, quoted commas and quotes, leading-zero wards and coordinate nulls. Alias arrays use JSON escaping inside one CSV field. The separate spreadsheet view escapes dangerous text and preserves signed numeric coordinates. |
| P13.06 | Independently reconciled master, import-ready, verified, unresolved, conflict and outside subsets against row evidence and fixed IDs. Conflicts can also appear in unresolved. |
| P13.07 | Verified GeoJSON structure and actual points against catalogue coordinates. The reference replay includes original waterway geometry, attribution, count-only results and explicit missing official coverage. No centre coordinates were emitted. |
| P13.08 | Verified engine, launcher, dependency and policy pins, source snapshots, taxonomy and match rules, boundary revision and geometry fingerprint when present, parent, limits, timestamps, and per-file roles, schemas, byte counts and hashes. |
| P13.09 | Staged, flushed and verified before rename. Forced interruption between commit and pointer publication preserved the previous selected artifact. Replay reused the committed bytes. |
| P13.10 | Verified canonical permission denial for reference-only sources, fixture exclusion, independent pickup readiness and `UNMEASURED` physical accuracy. |
| P13.11 | Verified `validate`, `export` and `diff`, including motion, rename, closed, retired, not-observed, and changed boundary and readiness distinctions. Absent rows do not become inferred deletions. |
| P13.12 | Isolated launcher run `817cb1aec735d7a7a33e0b73e9edc7777ac5ad66ca6bc60c36459364c861fec3` finished 52 tasks. The verified synthetic artifact `f99b4b990c9d2bff2385138fea64ec9d32391cf561360b5fc8555d6446f938a5` reconciles eight searched source records and one synthetic master entity. Resume returned the same revision and diff returned zero changes. |

Saved layouts use `managed/output/<ULB>/<ward>/quality/revisions/<revision>/`. The run index under `quality/runs/` maps the export run ID to its verified immutable revision. The Ward 01 diagnostic revision is `5737ef345d8a4b6f96b330af1b22a98ffcf72da0a37fcaf335f1ae44f715681b`. It contains 36 master rows, including 35 reference-only points and one non-point record, plus 35 survey cases. There are 14 count-only intersections, 21 disjoint results, zero actual coordinate pairs, and zero catalogue or pickup-ready records. The eligible pointer was not created. The authorized live end-to-end pilot stays tracked in P16.

| Task | Work | Completion evidence |
|---|---|---|
| P13.01 | Define profile-specific completion policy: required/optional tasks, permitted source scopes, unresolved saturation, failed/blocked/budget and unknowns. | explicit COMPLETE/PARTIAL_WITH_GAPS distinctions. |
| P13.02 | Audit every eligible source task/page/ID, per-category, leaf-cell coverage union, locality/road frontier, unresolved coordinates/identity, conflict/dedup, ward status, policy and provenance. | machine-readable gap ledger. |
| P13.03 | Schedule recoverable incomplete discovery or recovery stages automatically with remaining authority/budget. If no actionable work, stop and report reason, not 100% POI count. | iterative fixture, no endless retry. |
| P13.04 | Implement per-record quality checks: policy, identity, geometry type, actual coordinate candidate, valid CRS, official ward status, conflicts, duplicate state, provenance, lifecycle. Distinct pickup gate. | all-row constraints + reason codes. |
| P13.05 | CSV exporter exact 31 columns and optional versioned extensions; UTF-8, stable ordering, leading zeros, same null semantics, valid quoting. Spreadsheet-safe view protects untrusted formulas without silently altering canonical fields; data pipeline retains machine contract. | exact header/row validation and roundtrip. |
| P13.06 | Export subset CSVs with stable IDs, status filters; reconcile counts and intentional overlap (e.g., conflict and unresolved can overlap). No source-ineligible data or private fields. | cross-file ID consistency. |
| P13.07 | Export authorized geometries/coverage and boundary version; no fake centres. Include quality report, summary with separate named actual inside/reference/outside/missing/conflict, category distribution and source execution. | valid GeoJSON/JSON checks. |
| P13.08 | Manifest includes run ID, engine commit/version, config/taxonomy/rule/policy version, source snapshots, boundary hash/version, timestamps, limits, gap status, row counts/file checksums. | hash verification and report reproducible. |
| P13.09 | Atomic exporter staging tmp→validate→fsync/rename immutable revision; update latest only after commit; if fail previous valid artifact intact. | forced interruption tests. |
| P13.10 | Exporter does not mark import-ready simply because lat/lon filled; unknown physical accuracy separate, source policy guard at final sink. | denied lineage and conflict test. |
| P13.11 | Implement validate, export, diff CLI. Diff adds/moves/renames/closes/retired/not-observed and boundary reassignment; incomplete source runs never mass-delete. | version comparison test. |
| P13.12 | Execute complete synthetic fixture, all-row validations; later run actual Ward 01 at P16. | report, artifacts and test logs labeled synthetic until live. |

~~~mermaid
flowchart TD
 A["All canonical records"] --> B["Source rights + lineage"]
 B -->|denied| X["Exclude forbidden fields/records"]
 B --> C["Identity + geometry + actual coordinate"]
 C -->|uncertain| R["Unresolved / conflict / survey"]
 C --> D["Pinned ward validation"]
 D -->|outside| O["Outside or neighbour"]
 D -->|inside| E["Catalogue quality and lifecycle gate"]
 E -->|eligible| F["Import-ready subset"]
 E -->|not eligible| R
 F --> G{"Public access verified?"}
 G -->|yes| H["Pickup-ready access"]
 G -->|no| I["Search-only POI"]
 F --> M["Immutable export manifest"]
 R --> M
 O --> M
~~~

**Gate G5:** output CSV has exact header, valid actual/survey separation, checksummed immutable output, counts reconcile; deterministic quality gate proven; no fake or disallowed coordinates.  
**Artifacts:** primary CSV, diagnostic bundle, test report, schema/version docs and audit ledger.


# P — P14 Terminal UX, live progress, safe interruption and operations

**Goal:** bring all modules into one cohesive terminal-native product, not a collection of hidden developer scripts.  
**Depends on:** P01 CLI + P08/P13 functionality. Portable plain mode first; then terminal polish.

## P14.01–P14.12

**Implementation checkpoint:** Existing ward selection, immutable jobs and task ledgers remain the source of terminal status. P14 adds shared display flags, structured progress and inspection above those entry points.

**Terminal checkpoint:** P14.01–P14.05 and P14.07–P14.11 now run through the launcher. Focused checks exercised plain and TTY rendering, filtered CSV event output, shell routing, invalid path identifiers and unattended two-ward batch replay. The native Windows Ctrl+C test also exposed a shadowed legacy resume import, which was corrected before rerunning the interrupt test.

| Step | Acceptance and evidence |
|---|---|
| P14.01 | Shared workspace, configuration, colour, quiet/verbose, output format, non-interactive and offline flags work through the launcher. JSON and plain/text output paths were exercised. |
| P14.02 | Verified integrated plan, run, validate, export, status and resume, plus immutable refresh semantics and deterministic refusal of ambiguous inputs. |
| P14.03 | Existing source, boundary and jurisdiction commands remain available. Verified literal `lookup` on the Ward 01 artifact against currently eligible source policy. |
| P14.04 | Verified stage progress, growing known-task totals, elapsed time, retries, source observations, unique source observations and canonical totals. |
| P14.05 | Verified rate-limited TTY rendering, plain piped output, no ANSI in non-TTY output, and JSON, JSONL and CSV event output with separate diagnostics. |
| P14.06 | Native Windows console Ctrl+C interrupted an isolated 75-task worker. Exit 130 and the saved checkpoint identified the same resumable run. Resume ran only uncommitted tasks. A separate check verified the second-interrupt fast exit. |
| P14.07 | Verified optional slash commands with visible scope, shared argument validation and no durable input history or arbitrary command execution. |
| P14.08 | Verified paginated inspection with identity decisions and coordinate-role candidates, ward dispositions and available survey history. |
| P14.09 | Verified filtered event tail by stage, source, status and UTC time, plus structured errors and next actions. |
| P14.10 | Verified unattended two-ward fixture scheduling and identical batch replay through the existing per-scope locks. Live multi-ward execution stays in P18. |
| P14.11 | Verified rejected path traversal identifiers, shell scope/path restrictions, current source-policy validation, and Windows staging path handling. |
| P14.12 | Published commands, exit-code reference, recovery guidance and actual terminal captures. [Operator quick reference](../apps/geo/docs/OPERATIONS.md) |

| Task | Work | Evidence |
|---|---|---|
| P14.01 | Wire unified command grammar and common flags workspace/config/no-color/quiet/verbose/format/non-interactive/offline. Shared use cases; no duplicate business logic. | help docs, CLI tests. |
| P14.02 | One-shot run / plan / validate / export / refresh / resume / status / logs. Scope ambiguity returns deterministic error. | terminal transcript and JSON outputs. |
| P14.03 | Source/jurisdiction/boundary commands and authorized targeted lookup command. Policy/access issues explicit, no paid actions hidden. | list/probe/lookup examples. |
| P14.04 | Stable terminal progress rendering with stage names, task ledger, dynamic denominator, elapsed, retry counts, observation vs unique/canonical counts. | TTY mock/test, actual live sample later. |
| P14.05 | Rich progress bounded updates; non-TTY append-only text and CSV event log with no ANSI; machine outputs stdout, diagnostics stderr, return documented exit. | piping tests; parsable JSON. |
| P14.06 | Graceful Ctrl+C stop scheduling, flush, safe commit/checkpoint, bounded grace period; second interrupt fast exit and attempt reconciliation. Test actual Windows interrupt handling. | interrupt test actual process; resume exact run. |
| P14.07 | Optional deterministic REPL: /help, /use, /doctor, /plan, /run, /status, /resume, /inspect, /review, /survey, /benchmark, /export, /exit. Context visible, no arbitrary eval/command execution. | command routing test, redacted history. |
| P14.08 | Inspector and review summaries show evidence, rejected candidates, ward/role/decision history; filter/paginate. No secret/restricted full payload. | actual fixture transcript. |
| P14.09 | Source and job status/report tail, event filter by stage/source/status/time, structured error taxonomy with next actions. | log parsing test and human-readable advice. |
| P14.10 | Batch/scheduler mode for P18: --non-interactive, no user prompt; actual source caps, exit codes, run locks. | mocked multi-job scheduler test. |
| P14.11 | Sanitize user input, no arbitrary shell expansion or dangerous path, validate IDs before query, safe relative paths. | injection/path tests. |
| P14.12 | Create operator-facing quick reference and actual terminal captures after implemented, clearly distinguish design mockups from actual. | docs/OPERATIONS.md. |

## P14 terminal contract (illustrative design, not live)

~~~text
$ onegeo run --ulb 249630 --ward 01 --profile exhaustive

1MORE GDE | deterministic | 249630/01 | run <id>
Boundary            [done/blocked]   revision <id>
Source probes       [running]        succeeded / eligible / blocked
Discovery           [running]        cells and dynamic tasks
Resolution          [queued]         identities + coordinate candidates
Spatial validation  [queued]         exact polygon / role
Quality and export  [queued]         unresolved + import-ready
[WARN] optional source blocked, no hidden fallback
Ctrl+C -> checkpoint; onegeo resume <id>
~~~

~~~text
geo[249630/01]> /inspect GEO-<id>
Display name        source-backed candidate
Coordinate          NULL (conflict / missing)
Ward status         unverified
Evidence            <source IDs + decision version>
Survey reference    <eligible anchor or none>
Next step           verify actual public entrance
~~~

Exit codes: 0 requested operation complete according to configured gates; 2 invalid input/config; 3 partial or gate fail; 4 required source access or policy; 5 engine/storage failure; 130 checkpointed interrupt. Batch aggregates failures plus per-ward table. Never display 100% real-world coverage from completed tasks.

**Gate:** CLI primary functionality and unattended mode usable, no GUI requirement, actual resume works, status counts reconcile.  
**Note:** polishing beautiful terminal output is low priority relative to correctness. If a design feature interferes with data execution, plain output remains supported.

# Q — P15 Integrated QA, security, resilience and performance acceptance

**Goal:** prove the engine works under realistic failures before expensive live runs.  
**Depends on:** P01–P14. Test throughout, not only at P15.

## Q1 Security checklist as implementation tasks

**29 December 2026 checkpoint.** P15 is underway. Source pathways, retained download expiry, existing isolation and fault tests, and the locked CPython and wheel versions were inventoried. The current public CPython Windows pin is older than the security-only 3.12 releases and needs an explicit disposition in G6.

**Source and runtime checkpoint.** The clean launcher bootstrap passed in a directory with spaces. The dependency audit checked exact release files, PyPI OSV records and the publisher CDN receipt for the removed-from-index pyproj wheel. Defensive archive admission, credential redaction and targeted expiry checks were added. Package-level advisory results and the Windows runtime gap are recorded separately.

| Step | Verified evidence or remaining acceptance |
|---|---|
| P15.01 | Reviewed the source and permission matrix. Tests verified unknown-source denial, reference-only retention denial, restricted geometry derivation and Google collection refusal. |
| P15.02 | Reviewed origin, DNS, redirects, archive paths, document inputs, shell, local paths, logs and spreadsheet fields. Added bounded archive member checks and credential-header redaction. |
| P15.03 | The signed-out SEC Form 6 worker verified a public reference. Google collection exited 4 before dispatch. Isolation and response validation fixtures passed. |
| P15.04 | Verified exact publisher artifacts and queried OSV for all five wheel pins. **Security release gap open** for the CPython/OpenSSL Windows pin and optional Node worker. |
| P15.05 | Tested expired payload removal, derived export denial, rollback and rebuild guards. Added an offline command for one scoped download bucket. |
| P15.06 | Verified request reservations, caps, uncertain attempts and policy denials. The pilot recorded zero spend. |
| P15.07 | Verified timeout, rate-limited, forbidden, retry, cooldown, schema and partial-response outcomes using controlled fixtures. |
| P15.08 | Verified hard exits, native Windows interrupt and resume, corruption, disk and lock faults, duplicate replay, and previous output preservation. |
| P15.09 | Seeded 500-point test exercised a 720-vertex irregular outline and hole. Existing fixtures cover exact edges, overlaps, multipart, cross-CRS, crossing lines and colocated identities. |
| P15.10 | Offline scope-plus-CSV benchmark on a 4,032-vertex outline processed 25,000 synthetic points in 8.618 s wall and 7.078 s CPU, with 65,769,472 bytes process peak working set and 350,572 CSV bytes. No network requests or spend. |
| P15.11 | Clean launcher bootstrap and fixture suite exercised with cold and warm startup. Tests cover independently allowed and blocked inputs. The checks use no AI service. |
| P15.12 | **G6 passed for the upgraded local release.** App-local CPython 3.14.11, Node 24.24.0, OpenSSL 3.5.10, and pinned wheels verified. The public-reference check passed 134 tests and confirmed official Ward 01 identity and SEC direction references. [Acceptance details](../apps/geo/docs/ACCEPTANCE.md) |

| Task | Action | Expected evidence |
|---|---|---|
| P15.01 | Review every source pathway for consent/authorization, allowed fields, derived processing, storage/expiry and export policy. Verify denied paths fail closed. | policy matrix + automated deny tests. |
| P15.02 | Threat-model URLs, DNS/redirect, archive extraction, document parser, shell arguments, local paths, cookie/session leakage, malicious source text, CSV formulas. | documented mitigations and tests. |
| P15.03 | Verify public signed-out operation, scoped browser context and sanitized headers, downloads and logs. | refusal and isolation tests. |
| P15.04 | Validate dependency lock and package source; audit known dependency issues at implementation date, patch/test within constraints. | dependency report, known findings and disposition. |
| P15.05 | Verify temp snapshots retained only as allowed, enforce expiry and purge, revoke policy and prevent prohibited derived exports. | expiry and rollback/rebuild simulation. |
| P15.06 | Budget tests: duplicate reservation, uncertain request use, limits and invalid source permission. | CSV ledger reconciliation and zero spend. |
| P15.07 | Fault injection: HTTP timeout/429/403/5xx/invalid body, partial transfer; no silent empty success; retry/backoff and circuit break. | failure states and retry traces. |
| P15.08 | Fault injection: kill before/after fetch or commit, interrupted export, disk full, corrupt snapshot, ward lock, interrupted attempt, duplicate run. | resumed/idempotent output or explicit unrecoverable state; previous export safe. |
| P15.09 | Geometry stress tests: large irregular boundary, holes/overlap, multiple wards, invalid CRS, near-border, crossing line, same coordinate multiple places. | property-based tests and structured errors. |
| P15.10 | Performance benchmark offline with synthetic or permitted snapshot sizes; profile CPU, RAM, wall, IO, requests, storage growth. Tune batch/chunk/spatial index/concurrency only after evidence. | measured throughput estimates and resource limits. |
| P15.11 | Build clean environment install, CLI smoke test, full fixture E2E with sources blocked/available combinations, no AI dependency. | actual logs, report command/exit/versions. |
| P15.12 | Review outstanding defects by severity; fix blockers/major flaws and rerun regression. Record allowed known limitations. | signed/recorded G6 outcome. |

## Q2 Integrated test matrix (minimum acceptance)

| Test family | Example test IDs and behavior |
|---|---|
| Domain | T-D01 missing coordinate null pair; T-D02 invalid finite/axis; T-D03 ID stability; T-D04 date/role semantics |
| Geometry | T-G01 hole; T-G02 boundary touches; T-G03 multipolygon; T-G04 overlap; T-G05 geographic degrees vs metres; T-G06 line spanning wards |
| Source | T-S01 valid page; T-S02 incomplete IDs; T-S03 schema change; T-S04 malformed; T-S05 timeout/rate limit; T-S06 forbidden or sign-in required |
| Policy | T-P01 reference-only no canonical write; T-P02 restricted derived point-in-polygon blocked; T-P03 export denial; T-P04 retention expiry; T-P05 unknown rights blocked |
| Planner | T-J01 exact cell union; T-J02 cap refinement; T-J03 min size; T-J04 unique tasks; T-J05 budget stop; T-J06 retry/resume |
| Identity | T-I01 bilingual aliases; T-I02 same name different branch; T-I03 co-location; T-I04 transitive conflicts; T-I05 reversible merge |
| Coordinate | T-C01 viewport reject; T-C02 genuine observed candidate; T-C03 ambiguous null; T-C04 anchor separation; T-C05 conflict; T-C06 move |
| Survey | T-F01 row role/accuracy; T-F02 duplicate; T-F03 rejected wrong case; T-F04 review decision provenance |
| Export | T-E01 exact 31 headers; T-E02 all-row source and geometry consistency; T-E03 manifest hash; T-E04 atomic failure; T-E05 safe spreadsheet view; T-E06 no prohibited fields |
| CLI | T-U01 help; T-U02 JSON mode; T-U03 scope ambiguity; T-U04 error codes; T-U05 shell context; T-U06 graceful stop |
| Security | T-X01 URL/redirect; T-X02 archive; T-X03 shell/path and formula injection; T-X04 secrets; T-X05 free resource caps |
| Lifecycle | T-R01 source unavailable ≠ closure; T-R02 relocation; T-R03 boundary update; T-R04 policy revoked; T-R05 restore |
| E2E | T-Z01 deterministic fixture; T-Z02 partial run; T-Z03 interrupted/resumed; T-Z04 eligible real Ward 01; T-Z05 local compatibility preview; T-Z06 clean install |

### Q3 Commands and evidence template

~~~bash
python -m pytest -q
python -m pytest tests/unit -q
python -m pytest tests/integration -q
python -m pytest tests/e2e -q
# actual lint/type/dependency commands selected during P01:
python -m pytest --help
onegeo doctor --offline
~~~

Use actual chosen test/lint tooling and report exact command, exit code, counts, environment and commit. Do not imply unexecuted tests passed. CI fixture tests offline/no secrets by default; live tests opt in only authorized scoped budgets. Consider randomness seeded in tests; performance metrics with system details and data size.

**Gate G6:** blocking security bugs absent, critical invariants tested, recovery and backup proven, clean install verified, no false claims. Source capability still must be independently approved and actually live-tested.  
**Blocker policy:** if a hard failure exists, reopen task and fix; if optional provider unavailable, carry blocked state rather than suppress. Do not release as full collection mode.

# R — P16 Real Ward 01 extraction and historical benchmark

**Goal:** the first actual end-to-end result from live eligible sources; compare with our previous AI-assisted/manual research.  
**Depends on:** G1–G6; official scope Q02, source decisions Q11–Q16/Q21/Q22 and verification capability Q52/Q54. Baseline may contain provider content not eligible for reuse; classify fields before benchmarking. Do not import it as discovery input.

## R1 Prior evidence — not ground truth

Historical revision 2 CSV summarized in [the companion architecture](1MORE_Geospatial_Data_Engine_Architecture.md#21-ward-01-evidence-available-from-the-actual-research):
- 68 total rows, 31 columns;
- 40 rows coordinate-bearing (includes outside/conflicting/geographic refs);
- 19 named POI pins assessed inside the earlier official polygon;
- 2 in-ward geographic references, 17 outside records, 2 coordinate conflicts;
- 28 missing actual coordinates, 27 of those with separate survey anchors; 1 without anchor.
These counts are a regression reference, not actual independently measured POI census, physical accuracy or proof of import rights.

## R2 Detailed pilot execution

**29 December 2026 checkpoint.** P16 started with exact Ward 01 identity, the historical aggregate reference, and separately licensed inputs. The workspace contains generated Ward 01 exports. The historical 68-row source CSV and an effective reusable official polygon have yet to be located.

**Historical inputs located.** The local revision-2 CSV has the exact 31-column header, 68 Ward 01 rows and SHA-256 `320de25187b24b22620de359702e5e210efec26f613afd3da18391c976507c6e`. Both local GeoJSON copies match SHA-256 `c1f103f228fcd9009685ee7700dfe25007afc07ca452d4fd3cff731885a770a9`. Their metadata agrees with current object 1561, ULB 249630, district 224 and ward `01`. Neither local copy establishes an effective date or current geometry reuse. The historical polygon remains metadata-only evidence.

**Exhaustive reference checkpoint.** A separate managed workspace rescanned the licensed regional OSM extract, verified the dated Overture input and executed the 35-category exhaustive plan without baseline names. The verified reference export reconciled 36 records, 35 count-only results and one non-point geometry. Benchmark exclusions account for all 68 historical rows. The eligible-positive denominator is zero, and recovery is undefined. The candidate audit selected 16 cases and froze 11 calibration and five holdout cases. Independent field labels and owner review remain pending.

| Step | Verified evidence or remaining acceptance |
|---|---|
| P16.01 | Froze checkout, application code, launcher and lock hashes, policy, exact ULB and ward, source snapshots, baseline hashes and Windows runtime in the saved pilot evidence. |
| P16.02 | Verified the exact historical CSV and counted all exclusions. Ten map-derived positives lack approval, nine remaining historical positives lack source and boundary adjudication, and 49 entries are outside, conflicting, geographic or unresolved. |
| P16.03 | Current official Ward 01 metadata matched the local polygon's identity. Boundary sync exited 4. Verified effective date and applicable permission are still missing. [Bhagalpur district website policy](https://bhagalpur.nic.in/website-policies/) |
| P16.04 | Probed public Bihar school metadata, SEC Form 6 and official reference scope. Google returned `BLOCKED_TERMS`. The 35-category exhaustive plan froze 1,600 tasks, 250 requests, 300 seconds and 256 MiB as upper bounds. |
| P16.05 | Rescanned the ODbL regional PBF in 57.661 s. Fresh anonymous Overture extraction returned 35 rows in 19.380 s and matched the pinned byte hash. The exhaustive reference search returned exit 3, and 35 official point-count checks completed. |
| P16.06 | Verified 141 task rows and 36 catalogue entries, with 35 point references and one waterway. Receipt totals were 14 intersections and 21 disjoint. No authoritative actual point, import-ready row or pickup-ready row was produced. |
| P16.07 | Implemented stable source matching for admitted historical rows. Current positive denominator is zero, so recovered, missing and new confirmed places cannot be adjudicated. |
| P16.08 | Classified all baseline exclusions and source gaps. Corrected compatibility with the original UTF-8 BOM without adding historical names to the search frontier. No rule change was inferred from ineligible rows. |
| P16.09 | Seed `ward-pilot-v1` froze 16 locality/category/coordinate-evidence candidate cases, split into 11 calibration and five holdout. Independent negative and unobserved reference labels and case assignments are pending team review. |
| P16.10 | **UNMEASURED.** No approved field team or comparable first-party GPS observations for this Ward 01 pilot. |
| P16.11 | Recorded source execution, budgets, runtime and zero spend. The benchmark emits denominators and uncertainty for admitted adjudications. Identity, duplicate, POI recall and physical error remain unmeasured on this pilot. |
| P16.12 | Verified synthetic failure cases and froze the holdout split. Live threshold calibration and holdout evaluation await independent labels. |
| P16.13 | **G7 INCONCLUSIVE.** The evidence and corrective tasks are ready for owner review. Register current reusable geometry, admit historical rows with documented rights and assign independent field review before requesting empirical acceptance. |

Verified local copies are under `managed/output/p16_acceptance/249630/01/`. Catalogue revision `4b51d8d52b037c87c5d6e5674ce63b3be0999de7f4630cf8d519c9b18c7338eb` and benchmark revision `1f1a7f1825d4e53717d8b909bb78ed26c6d40d50a8f394e86d2ce246953babe3` retain their original hashes. [Acceptance details](../apps/geo/docs/ACCEPTANCE.md)

| Task | Work | Evidence |
|---|---|---|
| P16.01 | Freeze software commit, dependency lock, decision version, approved source policy/profile, actual machine, baseline file identity/revision and source eligibility. | benchmark manifest; exact ULB/ward. |
| P16.02 | Inspect saved baseline schema and eligible row types; exclude forbidden fields/rows, outside/ambiguous from positive recovery denominator where justified; keep reported exclusions by reason. | denominator explicitly computed, no hidden selective metric. |
| P16.03 | Resolve current official polygon and compare eligible historical boundary metadata; record current revision/source discrepancy. | authoritative boundary or no authoritative run. |
| P16.04 | Probe enabled approved sources, plan exhaustive profile. Record expected task count, request/day/spend/CPU/storage caps. Any Google collection missing permission marked unavailable, not replaced with crawler. | source readiness and plan output. |
| P16.05 | Run autonomous extraction from scratch independently, without baseline names in the collector frontier. Preserve evidence and task ledger. | actual CLI start/end, exit, actual output. |
| P16.06 | Audit true counts: observation, unique, canonical, categories, actual points, named pins inside, geographic refs, outside, conflict, missing, anchors, import-ready, pickup-ready, coverage, errors. | summary and all-row validation. |
| P16.07 | Match independent canonical output to eligible historical baseline via stable source identity or adjudicated candidate match; ambiguous not recovered until justified. | matched/missing/new candidates, exact reasons. |
| P16.08 | Investigate missed baseline records: category/variant, source rights, missing data, geometry/version, query cap, parser, matching threshold. Fix generalizable rules, not hardcoded baseline names. | defect/rule change and rerun IDs. |
| P16.09 | Construct stratified independent reference sample across cells/types/categories/densities including negative same-name branches and missing places. Assign review. Hold out test subset from tuning. | seed, sampling protocol, sample size and exclusion rules. |
| P16.10 | Collect comparable first-party GPS for sample public access/entrance if team authorized; observe device accuracy, timestamp, exact role. If no reference, physical error explicitly UNMEASURED. | actual survey IDs/reviewer decisions or blocked. |
| P16.11 | Calculate identity precision/recall on adjudicated links, sample POI recall, false positives, duplicate precision/recall, median/P90/P95/max error (same-role comparable GPS only), source/coverage metrics, runtime/cost. | quantitative benchmark with denominator and uncertainty. |
| P16.12 | Inspect every failure mode and tune conservative matching/search profile using calibration subset only. Rerun holdout and regression to prevent overfit. | before/after report and new rule hash. |
| P16.13 | Owner review: present results vs historical, actual improvements and gaps, validate local usefulness on eligible sample. If inadequate, define targeted corrective task list. | G7 pass/fail/inconclusive with evidence. |

### R3 Actual command sequence after implementation/approval

~~~bash
onegeo doctor
onegeo jurisdiction list --district Bhagalpur
onegeo ward list --ulb 249630
onegeo boundary sync --ulb 249630 --ward 01
onegeo source list
onegeo plan --ulb 249630 --ward 01 --profile exhaustive
onegeo run --ulb 249630 --ward 01 --profile exhaustive --non-interactive
onegeo status --run <live-run-id>
onegeo validate --run <live-run-id>
onegeo benchmark --run <live-run-id> --baseline <eligible-historical-fixture>
onegeo survey export --ulb 249630 --ward 01
onegeo export --run <live-run-id>
~~~

If run interrupted: resume exact run with retry-failed; if inputs/permission/config changed, create new run. No repeat calls with unapproved cost.

## R4 Benchmark metrics and report template

~~~text
Ward 01 benchmark report
Engine/version/config: <actual>
Boundary revision/status: <actual>
Google mode: <disabled/reference_only/blocked>
Live eligible sources: <actual>
Source/task/area coverage: <actual; denom unknown where relevant>
Baseline rows total: 68 historical; eligible positive denominator: <computed>
Matched baseline: <independently adjudicated>
Unmatched and why: <table>
New candidate count: <raw>
New valid POIs: <adjudicated>
Coordinate-bearing entities by role: <actual>
Inside named POIs / reference / outside / conflict / missing: <actual>
Anchors available: <actual, not coordinates>
Identity precision and recall with sample size/CI: <actual or UNKNOWN>
Duplicate precision/recall: <actual or UNKNOWN>
Independent physical error median/P95: <actual or UNMEASURED>
Catalogue-ready / pickup-ready: <actual>
Runtime, disk, requests, authorized costs: <actual>
False matches and unresolved: <actual>
Conclusion: PASS / FAIL / INCONCLUSIVE
Known limits / corrective actions:
~~~

Metric formulas:
- Identity precision = true positive accepted links / all accepted links adjudicated.
- Identity recall = TP links / known same-entity links in adjudicated sample.
- Sample POI recall = independently verified eligible sample POIs recovered / total eligible sample POIs.
- Actual coordinate availability = accepted actual eligible points / eligible point-like entities; lines/areas and anchors separately.
- Location error = geodesic distance between chosen actual coordinate and independently verified coordinate having same role; report sample size, median, P95, max.
- Duplicate error = confirmed duplicate canonical records / audited output sample; false merge is separate.
- Historical baseline recovery = recovered eligible prior places / positive eligible earlier records (not whole 68 indiscriminately).
- Output integrity = accepted rows passing all mandatory constraints / accepted rows. Target 100% schema and provenance, zero fabricated coordinates.

### R5 How to decide "surpassed AI"

Compare independently verified dimensions rather than raw row counts. A script surpasses previous research if it recovers genuinely eligible known places, discovers more independently valid locations, reduces error/duplicates and operates reproducibly in measured time. If eligible Google source is blocked, baseline contains restricted data, reference sample small or no ground truth, comparison can be inconclusive. Do not claim 100% real-world precision. If script has 500 raw candidates but 20 validated entities, that is not automatically superior to the historical catalogue.

**Gate G7:** actual independent Ward 01 execution, metrics and gap report; every approved mode tested live or labeled blocked; measured readiness recorded before piloting other wards. If accuracy not measurable, explicitly restrict claims; no production pickup-ready assumption.
**Artifacts:** live CSV and bundle, benchmark MD/JSON, sample review logs, defect fixes, reproducibility manifest, actual terminal transcript.

# S — P17 Generalization pilots: dense commercial and residential ward

**Goal:** avoid designing a tool that works only because we repeatedly tuned Ward 01.  
**Depends on:** G7, Q53 additional verified wards.  
**Owner selects:** one high-density commercial and one residential ward based on official identity and evidence, not guessed ward numbers.

**Implementation checkpoint.** The registered Bhagalpur ward list and P16 evidence are the starting inputs. The registry verifies ward identities. G7, owner selection, character evidence and reusable boundaries are separate admission checks for a live cohort.

**Registry and reconciliation checkpoint.** An approved public sync re-enumerated all 51 Bhagalpur wards. Wards 02 and 03 are verified identities used to check live batch admission. They have no approved pilot assignment or reusable boundary. The reconciliation fixture withheld overlap and near-same-name conflicts and produced a single surviving entity for a uniquely owned shared-source record.

**Provisional pilot leads.** Ward `05` (object 1565) has a current RERA filing for mixed commercial and residential development and a historical NMCG density of 612.6 residents per hectare. Ward `32` (object 1552) has a RERA group-housing record. These are evidence-backed leads for dense mixed-use and residential sampling. Current ward-wide character, owner approval and effective reusable polygons remain pending. Admission for both returned exit 4 without dispatch. [RERA Ward 05 filing](https://rera.bihar.gov.in/QPRimages/fuarchitect_311026203829.pdf#page=1) · [RERA Ward 32 record](https://rera.bihar.gov.in/QRCODE.aspx?id=RERAP02202023173842-1) · [NMCG historical density](https://nmcg.nic.in/writereaddata/fileupload/11_BHAGALPUR%20REPORT%20VOL%20II-4%20final-2.pdf#page=25)

| Step | Verified result and remaining acceptance |
|---|---|
| P17.01 | Current registry verified Ward 02 object 1562 and Ward 03 object 1563. The NMCG draft supplies city-level context. Owner-approved commercial and residential selections with ward-level characterization and reusable polygons are pending. |
| P17.02 | Three exhaustive synthetic scopes ran under identical engine, taxonomy and match-rule fingerprints. No authorized additional real discovery ran. |
| P17.03 | The cohort report compares per-category coverage, alias and locality counts, capped tasks, source gaps, candidate counts, wall time and payload sizes. Independent error rates are unmeasured. |
| P17.04 | The sample generator freezes calibration and holdout partitions and flags edge and identity cases. Same-name negatives and overlapping boundaries were exercised in fixtures. Independent field labels and assignments remain pending. |
| P17.05 | The synthetic workers took 3.250–4.593 s. The same rules served all scopes. No live rule calibration or claimed transfer to other wards. |
| P17.06 | A shared-source overlap was withheld. A different synthetic entity had one governing interior. Focused fixtures also checked near-same-name branch risk and conflicting lifecycle. Zero synthetic import rows were emitted. |
| P17.07 | Verified operator commands, summaries, and evidence transfer. Survey minutes require assigned independent cases and actual observations. |
| P17.08 | **G8 remains open.** The two official identities were used only for admission smoke checks. G7 and live pilot evidence still gate empirical rollout. |

Synthetic cohort revision `655f2358a94d59f37b53e873b79fd9f4378374e5abbf5369506b8410f7c6817a` verifies under `managed/output/p17_acceptance/`. The compared batch is `ward-batch-33051d9648174d459f75d1d069c108ee`. [NMCG draft planning context](https://www.nmcg.nic.in/action_plan/urmp/Bhagalpur_Draft_URMP_200726.pdf#page=7)

| Task | Work | Evidence |
|---|---|---|
| P17.01 | Select verified additional ward IDs, boundary revisions and justification of density/character (official/evidence-based). | selection record. |
| P17.02 | Pin same released engine/rules as Ward 01, run exhaustive authorized discovery without hardcoded names or one-off code. | two real manifests and source outcomes. |
| P17.03 | Compare category coverage, new aliases/localities, source gaps, capped cells, candidate count, error rate and resource use. | cross-ward metrics. |
| P17.04 | Independent adjudication stratified by dense adjacent business vs residential lanes/obscure landmarks, boundary edges and absent online records. | sample size, holdout and error metrics. |
| P17.05 | Measure performance and outcome variance; tune global rule/config only if generalized and rerun previous wards to regression-check. | documented change, no per-ward hidden exception. |
| P17.06 | Test boundary neighbouring overlap and duplicate candidates across wards; reconcile identity vs ward assignment, no duplicate import for border stores. | cross-ward consistency report. |
| P17.07 | Inspect operator experience and survey workload; estimate genuine remaining human effort based on sample. | owner-facing comparison and gaps. |
| P17.08 | Decide G8 readiness; if one ward blocked by source, record not complete, select additional approved pilot only with owner scope; do not hide failures. | pass/fail/inconclusive. |

**Exit:** evidence of generalization on two additional real eligible wards; unavailability and result variance disclosed. No global accuracy claim unless supported by independent sample.

# T — P18 Multi-ward execution, team distribution and scale

**Goal:** process approximately 100 selected wards without 100 separate AI prompts or manual reconfiguration.  
**Depends on:** G7/G8; Q03/Q51 approved ward assignments.

## T1 Batch and team design

**Implementation checkpoint.** The existing two-ward fixture route is the compatibility baseline. P18 adds explicit lists, ranges and selection files, durable member results and separate cross-ward reconciliation.

**Batch implementation checkpoint.** Added the range and CSV planner, local quotas, per-ward locking, durable resume, refresh comparisons, a licensed regional cache and checksummed team kits. Focused tests passed for partial recovery, two workers, retained previous evidence, conflicting ward ownership and tamper rejection. Initial process testing exposed contention in shared local planning locks. The worker now retries that outcome within its deadline.

| Step | Verified result and remaining acceptance |
|---|---|
| P18.01 | Exact official registry IDs, scope and source pins, assignment uniqueness and typed owner, profile and priority checks are implemented. The live owner and geometry register is empty. |
| P18.02 | Validated explicit list, range and multi-ULB CSV selection, duplicate detection, plan-only output and caps. The 100-scope synthetic plan saved with zero provider allocation and no dispatch. No implicit all-city selection. |
| P18.03 | Registered the 248,724,369-byte OSM regional snapshot once. Replay selected the same local path and used zero downloads. Processing and retention permissions are rechecked before cache reuse. |
| P18.04 | Verified concurrent fixture workers in different scopes and a per-ward contender. Workers use per-ward locks, a global deadline and storage allocation. Batch execution uses prepared local snapshots and has a zero provider-request cap. Network preparation remains in the governed source stages. |
| P18.05 | Verified immutable per-ward and aggregate CSVs. A fixture lock failure preserved another successful member and a capped member. Resume recovered only the eligible failed scope. |
| P18.06 | Verified the 124-file kit and a transferred ward bundle on two isolated clean copies on one PC. Each used its own data root. A deep-path failure led to testing and documenting short, renameable installation paths. |
| P18.07 | Verified unique-owner redirects and conservative overlap, location and lifecycle holds. The combined output preserved safe cross-ward identities and emitted no duplicate or synthetic import rows. |
| P18.08 | Exercised refresh and retained previous evidence after a failed scope. A separate PowerShell process ran four fixture wards with one worker and refreshed them with four workers. All four previous paths and refresh dispositions verified. |
| P18.09 | Three fixture jobs give a median 3.531 s worker time and 161,097 payload bytes. A direct sequential projection is 353.1 s and 16.11 MB for 100 equivalent fixtures. The P15 geometry/CSV profile measured 7.078 s CPU for 25,000 synthetic points. End-to-end live CPU and field effort remain unmeasured. |
| P18.10 | Both real admission batches returned exit 4 and preserved two blocked rows each. The first checked wards 02–03. The second, `ward-batch-b24b2795fcd14a92a8a6ec50f0b6fcc3`, checked provisional pilots 05 and 32. There was no approved real multi-ward extraction or expansion. |

[Operator commands and simulated distribution](../apps/geo/docs/MULTI_WARD.md)

~~~mermaid
flowchart LR
 A["Verified ward registry + selection"] --> B["Batch planner / unique run IDs"]
 B --> W1["Worker / owner wards 01–10"]
 B --> W2["Worker / Shivam wards 11–20"]
 B --> W3["Worker / Shashi wards 21–30"]
 B --> W4["Worker / Ishan wards 31–40"]
 W1 --> C["Permitted immutable manifests"]
 W2 --> C
 W3 --> C
 W4 --> C
 C --> D["Local reconciliation and cross-ward dedupe"]
 D --> E["Local 1MORE compatibility bundle"]
~~~

Team labels are historical assignment suggestions, not confirmation that identities 01–40 still represent intended administrative areas.

| Task | Work | Evidence |
|---|---|---|
| P18.01 | Validate selected wards across ULBs; official registry IDs with assigned team owner, profile, approved sources, scope and priority. Prevent duplicate assignment unless explicit review. | assignments.csv/config and validation. |
| P18.02 | Implement batch --ulb --wards range/list and multi-ULB selection file; never silently run all cities. Show plan and hard global caps. | range parser, ambiguity and duplicate tests. |
| P18.03 | Reuse permitted regional snapshots where useful, version pin across jobs, single initial fetch where provider permits. Avoid 100 repeated downloads. | cache/retention audit; measured resource use. |
| P18.04 | Implement bounded fair ward/source worker concurrency; per-ward and global budget accounting, local OS-held ward lock to prevent overlap. | parallel test with source outage and request cap. |
| P18.05 | Persist per-ward outcome; batch summary worst severity plus recovered/failed/skipped/capped and paths. One failure doesn't discard successful committed wards. | simulated and approved real small batch. |
| P18.06 | Distribute the pinned launcher, source revision and config, independent managed roots; verify eligible bundles before import. | two-machine clean test or explicitly simulated. |
| P18.07 | Cross-ward merge by stable canonical identity and evidence; reassign correctly, resolve overlaps and conflicting decisions, maintain aliases/redirects. | duplicate/moved/border fixture and reconciliation report. |
| P18.08 | Implement incremental refresh and compare previous revisions; do not retire because source failure. scheduler locks, stop/retry, resource estimates. | refresh/absence fixtures, scheduled smoke test. |
| P18.09 | Agent estimates batch workload from measured pilots: wall time, CPU/storage, request cost, survey effort. Scale workers gradually: 1→2→4 only if actual quotas and reliability permit. | measured vs projected workload. |
| P18.10 | Run small real batch of approved wards, verify each individual CSV/manifest and overall summary. If requested after release, expand rest of actual selected list gradually. | batch run ID and actual results. |

### T2 Batch commands

~~~bash
onegeo ward list --ulb 249630
onegeo batch --ulb 249630 --wards 01-10 --workers 2
onegeo batch --ulb 249630 --wards 11-20 --workers 2 --non-interactive
onegeo status --run <batch-id>
onegeo refresh --ulb 249630 --ward 01
onegeo diff --from <old-run> --to <new-run>
~~~

Commands are target interface; exact config selection and worker count depends on actual approvals and tests. Do not use 100 wards as release benchmark until pilot and small batch are stable. Historical 40 ward assignments fit verified list only. The rollout continues ward by ward, not rushed import.

**Gate G8:** actual small-batch reliability, cross-ward identity reconciliation, operator readiness, measured performance, no uncontrolled spending.  
**Artifacts:** batch manifests, selected registry, assignments, source/ward summary, refresh/diff tests and team installation instructions.

# U — P19 Local compatibility with 1MORE Places

**Implementation checkpoint.** P19.01–P19.05 passed local verification. Both immutable handoffs verify through the launcher. The [Ward 01 preview](../apps/geo/managed/output/places_handoffs/1a365c083a062972117cc5be3b5194204ec839ed9a08f3b870886ea42e4cc85e/manifest.json) withheld all 36 rows. The [synthetic replay](../apps/geo/managed/output/p19_acceptance/launcher_checks.json) compared 15 rows and reproduced its original revision. The [app contract check](../apps/geo/managed/output/p19_acceptance/app_contract_checks.json) exercised the real parser and planner with zero app requests.

The [existing catalogue importer](../apps/api/v2/src/features/city_catalogue/catalogue-import.ts) and [admin Places import workflow](../ARCHITECTURE.md#admin-design-system) define the downstream behavior. Re-read the parser and UI guide at implementation time and pin the source revision. Keep the legacy 31-column export for GDE reproducibility and generate a separate app-shaped CSV from eligible rows if headers or semantics differ.

| Task | Work and evidence |
|---|---|
| P19.01 | Record accepted headers, required values, categories, coordinates, city scope, create/update identity and preview semantics. Treat catalogue codes and place IDs as app-owned identifiers. Maintain a separate mapping from GDE UUIDs; do not generate app codes or infer verified identity from similar names. |
| P19.02 | Validate bundle hashes, row counts, boundary revision, lineage eligibility, current policy, exact schema and coordinate role before mapping. Reject synthetic, unresolved and outside-ward rows from the app candidate bundle. Carry only explicitly eligible fields. Keep search and pickup readiness separate. |
| P19.03 | Simulate comparison offline against synthetic or approved local reference CSV. Produce adds, possible updates, conflicts, rejections and unmapped identities with reason codes. Exclude automatic deletions and keep previously verified records intact. With no comparison inventory, label the report schema-only. |
| P19.04 | Make repeated runs over the same manifest and comparison snapshot reproducible. Demonstrate valid adds, updates with explicit mapping, duplicate and identity collisions, partial runs, invalid coordinates, stale input and restricted fields. |
| P19.05 | Emit app_import_candidate.csv, import_preview.csv and a manifest bound to the originating run, mapping revision, app contract revision and comparison snapshot. Record local simulation and avoid calls to admin or API write endpoints. |

**G9 passed for the local preview.** Live import candidate acceptance depends on the approved official ward, source reuse and current app city and inventory snapshot. The [Places contract](../apps/geo/docs/PLACES_CONTRACT.md) records exact schema, mappings and evidence limits.

# V — P20 Local release and operational handoff

**Implementation checkpoint.** The frozen kit verified in two isolated Windows roots on this PC. Catalogue export, transfer, rollback and re-restore passed. The [release guide](../apps/geo/docs/LOCAL_RELEASE.md) and [receipt](../apps/geo/managed/output/p20_acceptance/checks.json) record exact proofs and live gate limits.

| Task | Work | Evidence |
|---|---|---|
| P20.01 | Pin the source revision, launcher, dependency lock, schemas, configuration and policy. | Source revision, checksums and validated fixture bundle. |
| P20.02 | Run the single launcher from a clean supported local PC or equivalent isolated environment. Cover first launch, warm launch, offline fixture run, interrupt/resume, export and verify. | Commands, versions, exit codes and artifact locations. Label an equivalent environment as simulated. |
| P20.03 | Deliver Ward 01 and additional pilot results, quality metrics, source status, coverage and real gaps. | Per-ward manifests and benchmark evidence. Fixture-only or unmeasured checks are labeled. |
| P20.04 | Copy an eligible verified bundle to a second local root and verify its hashes, row counts and referential integrity. Practice rollback and restore with scoped fixtures. | Receipts for transfer, restore and rollback. |
| P20.05 | Deliver operator docs and record limits, failure recovery and refresh cadence. Optionally exercise a local nonoverlapping scheduled run after pilot. | Reproducible onboarding and clean operator result. |
| P20.06 | Record final status for P01–P20 and each gate. Identify blocked or deferred source paths, unverified physical accuracy and any missing execution evidence. | Local readiness report with links to exact artifacts. |

## V1 Final acceptance

- [x] One launcher works in two isolated Windows roots with pinned dependencies and no routine prompts.
- [x] Canonical state, queue, review and refresh use versioned folder and CSV artifacts. Native interruption and duplicate restore recover within the verified protocol.
- [ ] Effective reusable official geometry for the three live wards remains unavailable. The verified identity registry and per-source browser and rights checks are recorded.
- [x] Fixture and licensed reference discovery verify category and multilingual rules, coordinate roles, conflicts, anchors and eligibility. Authoritative live coverage remains unknown.
- [x] The exact 31-column CSV, manifest, audit, diagnostics and Places handoff verify locally.
- [ ] The Ward 01 reference run is partial. Ward 05 and Ward 32 did not enter collection. Live batch throughput and independent field accuracy remain unmeasured.
- [x] Transfer, rollback and restore passed through the same launcher and preserved the expected destination head.

## V2 Handoff inventory

The [kit inventory](../apps/geo/managed/output/team_kits/6565f6f9db48724d46098d91f674e35ad97672958f1e5cc2fbaf04bcec6b4cb6/kit.json) pins the code and dependencies. The [release guide](../apps/geo/docs/LOCAL_RELEASE.md) carries the operator and recovery procedures. The [evidence index](../apps/geo/managed/output/p20_acceptance/release_index.json) pins the exact receipts, case results, fixture manifests and suite logs. Each operator uses an independent local root.

The runtime follow-up produced the [upgraded 132-file kit](../apps/geo/managed/output/team_kits/b9d5de6fc59f1a571254bcfa06bd258c5c8cc4fedb0e3cbefe82d1e49bbd32d6/kit.json), with its own [clean runtime receipt](../apps/geo/managed/output/open_gates/runtime_receipt.json). The [live intake requirements](../apps/geo/docs/LOCAL_RELEASE.md#inputs-for-the-live-acceptance) record what is still needed from the issuing authority, field team and Places data owner.

# W — Operational playbook after engine acceptance

## W1 First launch

Open PowerShell in apps/geo and run .\Run-Geo.ps1. The launcher verifies prerequisites, prepares the local environment when needed, checks the managed root and runs or resumes the Ward 01 profile. Use doctor for a specific bootstrap diagnosis. For a second PC, copy or check out the same source revision and run the same launcher. Exchange only verified eligible bundles.

## W2 Per-ward routine (minimum actions)

~~~bash
onegeo run --ulb <verified-ulb-code> --ward <verified-ward-no> --profile exhaustive
onegeo status --run <id>
onegeo export --run <id>
~~~

A single run command should already perform extraction, recovery, cleaning, auditing/export without supplementary prompts. Status/export are optional inspection/re-export commands, not prerequisites to all stages. If partial, follow recommendations:
- retry eligible source after outage using resume;
- resolve authorizations through owner, not evasion;
- review ambiguous cases, import actual first-party GPS where possible;
- validate new revision, compare diff, then stage.

## W3 Terminal operator failure guide

| Event | Action |
|---|---|
| INVALID_CONFIG / ambiguous ward | correct config, list official ULB/ward; don't change registry by guess |
| BOUNDARY_UNAVAILABLE | sync from authorized official source or provide official verified snapshot; no fake PIP |
| SOURCE_BLOCKED / SIGN_IN_REQUIRED | record mode and access reason, continue independently eligible profile |
| RATE_LIMITED | wait/retry at permitted rate, reduce concurrency; no proxy/limit circumvention |
| SOURCE_TIMEOUT / incomplete page | inspect logs, resume failed eligible tasks; zero results not assumed |
| SCHEMA_CHANGED | pause affected adapter; update parser, fixtures, live probe, rerun |
| BUDGET_EXHAUSTED | stop affected work, preserve commits and report unsearched items and free-resource limit |
| SATURATION_UNRESOLVED | authorized refinement if capacity, otherwise mark residual query gap |
| MATCH_AMBIGUOUS / COORD_CONFLICT | inspect evidence, queue decision/field verification; no guesses |
| Outside / overlap / near border | inspect official boundary revision, candidate neighbour; no forced inside |
| Disk full / corrupt artifact | preserve last committed output, clean allowed temporary artifacts, verify and resume |
| Interrupted process | resume pinned safe run; changed config/policy requires new run |
| Export validation failed | fix cause, re-export new immutable revision; do not import |
| Local preview collision | resolve mapping with evidence, rerun against the same validated bundle |
| Publication issue | use approved previous batch rollback, reconcile index and app API |

## W4 Maintenance schedule (proposed; confirm Q49/Q57/Q65)

| Frequency | Operation |
|---|---|
| Every run | source policy checks, disk/budget, schema/quality audit, immutable manifest, resumable state |
| Weekly initial | review unresolved high-value records and source health/errors, inspect task coverage |
| Monthly initial | refresh eligible snapshots and selected wards, diff changes/closure with evidence, no overlapping jobs |
| Quarterly | sample identity/location accuracy review, field updates for critical access points, backup restore drill |
| When source/schema/rule changes | probe/update adapter, tests, policy review, rerun pilot and export new revision |
| Before launch another city | official registry and source authorization, pilot comparable wards, source-specific taxonomy, scale tests |
| Before local handoff | verify manifest hashes, row counts, provenance, comparison revision and import preview |

## W5 Issue tracking and priority

Severity S0: policy breach, session exposure, corrupted canonical state or unsafe destructive operation. Halt affected work, contain the issue and preserve eligible evidence. S1: wrong-coordinate automatic acceptance, invalid ward membership, irreversible false merge, data loss, major resume failure — block release and fix. S2: missing eligible source coverage, parser issue, high false negatives, CLI reliability/performance — likely block affected profile/pilot; document. S3: wording/colors/optional enhancement — backlog after core. No cosmetic work ahead of incorrect data.

Issue template:

~~~text
Issue ID / severity / affected phase:
Run ID, engine commit, config/policy/boundary version:
Expected vs actual:
Reproduction command / fixture:
Permitted evidence:
Impact on records and output:
Root cause:
Fix + test:
Rerun ID / result:
Status / owner:
~~~

# X — Traceability and implementation board

## X1 Every prior research activity -> implementation

| Prior step from AI-assisted Ward 01 | Phase/task group that reproduces it | Deliverable |
|---|---|---|
| Ward chosen / official identity | P03.01–04 | registry with verified scope |
| Get exact ward boundaries & verify map geometry | P03.05–12, P11 | versioned polygon and assignment |
| Learn each mohalla, tola, colony | P05.04–08 | locality graph |
| Find every road/gali/chowk/river/ghat | P05.06–09, P07 | geometry/reference records |
| Polling station, electoral and municipal sources | P05 + P07 | source-backed links, catchments |
| Extensive Google Maps-like investigation | P06, P08 under approved modes | query/coverage ledger; permission status |
| Categories and subcategories, discover more | P09 | 35+ taxonomy + unknown queue |
| Other eligible POI sources | P04–P07 | original observations and lineage |
| Get exact named coordinates | P10.06–09 | coordinate candidates and chosen evidence |
| Search Hindi / alternate spellings / addresses | P09, P10 | bounded query variants and recovery logs |
| Keep geographic reference distinct from named pins | P02, P11 | feature and role |
| Resolve ambiguities and conflicts | P10, P12 | review reason evidence |
| Survey known nearby landmark, not fake point | P12 | distinct anchor and relation |
| Reject outside ward, retain reassignment lead | P11 | outside/boundary/neighbor records |
| Remove duplicates and normalize | P09–10 | stable canonical IDs, merge audit |
| Repeat deeper without user prompting | P08, P10, P13 | autonomous bounded frontier/audit |
| One CSV per ward | P13 | legacy31 catalogue + bundle |
| Numerical summary, no inventing results | P13, P16/17 | quality summary and measured report |
| Team field GPS verification and app seed | P12, P18–20 | survey queue, CSV handoff and local restore |

## X2 Work board import format

Every table row whose ID begins Pxx.yy is a separately verifiable task. Import into the implementation board or issue tracker if desired, but the runbook stays the source of truth. A coding agent can create a checklist dynamically from this Markdown.

~~~text
task_id,phase,title,dependency,status,commit,test_command,exit_code,evidence,blocked_reason,owner
P01.01,P01,Machine inventory,G0,NOT_STARTED,,,,,,agent
P01.02,P01,Project folder,G0,NOT_STARTED,,,,,,agent
...
~~~

For each phase, create one gate record and update after real execution:
~~~text
Phase:
Started/ended:
Commit and config:
Tasks verified / total:
Actual tests (command, exit, result):
Live source operations (approved mode, count, status):
Artifact paths/checksums:
Blockers / open defects:
Owner decisions needed:
Gate: PASS / FAIL / PARTIAL / INCONCLUSIVE
Next:
~~~

## X3 Critical-path schedule, estimates not dates

| Wave | Phases | Dependency outcome | Initial effort band (engineering days, planning only) |
|---|---|---|---|
| 0 | Gate G0 | owner defaults recorded, source modes verified during execution | resolved for foundation |
| 1 | P01–P04 | reproducible foundation + official boundary + policy transport | 4–8 |
| 2 | P05–P07 | source collectors and locality discovery | 5–12 (permissions/schema vary) |
| 3 | P08–P10 | adaptive planner, normalization and resolution | 6–12 |
| 4 | P11–P14 | geographic QA, survey, outputs, terminal orchestration | 5–10 |
| 5 | P15–P16 | integration tests + actual first benchmark | 4–10 + survey/authorization waiting |
| 6 | P17–P18 | generalization + scale | 4–8 + data/field time |
| 7 | P19–P20 | local preview and reproducible handoff | estimate after pilots |

These are indicative planning bands, not a completion commitment, not measured time, not a token budget. Actual work could differ substantially with source availability, existing code, complexity, developer capacity and verification. Re-estimate after P03/P06 and Ward 01. Optional source approvals may take unknown time; proceed on unrelated engineering when permitted. Do not promise every field coordinate or 100 wards before testing.

**MVP definition:** P01–P13 core with basic terminal, approved real source(s), Ward 01 output, honest partial status. **Local readiness:** P01–P20 and applicable gates, measured pilots, clean launcher and verified local preview. **100-ward data completion:** separate operational rollout across verified wards, with per-ward coverage and verification gates.

# Y — Coding agent execution directive

When implementation is requested, read this runbook, the companion architecture and Lif AGENTS.md. Inspect the actual workspace and set the first milestone to P01–P02. Establish a vertical fixture flow from launch to committed CSV to verified output before adding network sources. Record the exact command, exit status, scope and file evidence at each phase. Continue independent work after source blockers. Update Lif’s task ledger, handoff, verification report and progress as required. A command example, fixture pass or planned browser path does not constitute live collection evidence.

# Z — Next checkpoint

The owner decisions in A are sufficient for a future implementation start. The first implementation checkpoint is a clean .\Run-Geo.ps1 fixture launch, an interrupted/resumed CSV-backed run and verified output. Then resolve the official Ward 01 registry and live source permissions, run eligible collection and report which gates passed, which remain partial and which claims require field evidence.

