# 1MORE Geospatial Data Engine — End-to-End Implementation Runbook

**Version:** 1.0 | **Date:** 27 December 2026 (IST) | **Status:** PENDING OWNER APPROVAL (Gate 0)

**Companion:** [1MORE_Geospatial_Data_Engine_Architecture.md](https://chatgpt.com/library?file_id=libfile_fde3_f-b403d1bec89c819193e9fd38b29da7eb_0a8e910b14d881919dc63d95dd817ddc&account_id=personal), revision 0, verified against saved copy.  
**Historical baseline:** [Ward 01 CSV, revision 2](https://chatgpt.com/library?file_id=libfile_fde3_f-43d4b16e0ff88191950925b8efcb6a6e_0a8e910b14d881919dc63d95dd817ddc&account_id=personal) and [Ward 01 official-source boundary snapshot](https://chatgpt.com/library?file_id=libfile_fde3_f-a6a2fac92d708191aadc2ac10d127b14_0a8e910b14d881919dc63d95dd817ddc&account_id=personal).

**Purpose:** this is the execution contract for the coding agent and owner. It transforms the existing architecture into ordered, testable implementation work, beginning with decisions and ending with an independently validated, installable terminal product. No actual implementation, source acquisition, benchmark or publication has been executed as part of writing this runbook.

## Read first: what is already decided

- Standalone software, no GUI, dashboard, Electron, web frontend or runtime AI. Terminal only, with deterministic commands, live progress, machine-readable output and optional slash-command shell.
- Google Maps-first **investigation** when authorized. The existing sparse mobile basemap is only a display layer, not the POI discovery solution.
- Independent, eligible sources and first-party evidence supply the permanent 1MORE catalogue. Automated bulk Google collection, retention, derived GIS analysis and redistribution require appropriate authorization; an API key or PC access alone is not sufficient. Do not evade source controls. If permission is missing, report a blocked source, proceed with independently eligible data if owner approves, and never claim complete Google coverage.
- Urban geography only. Initial pilot: Bhagalpur Nagar Nigam, ULB 249630, Ward 01, then confirmed urban Bhagalpur, Habibpur and Sabour jurisdictions; ultimately ~100 selected wards. Exact ward counts/identities come from approved official registry.
- One primary CSV per ward, with the previous 31-column schema; diagnostic files and geometry/evidence in additional artifacts. Actual coordinates, anchors, entrances, and road geometry are semantically separate. Unknown means blank, not guessed.
- Accuracy and traceability over inflated counts. No real-world 100% completeness guarantee. The engine is separate from the 1MORE mobile app and never writes production until explicitly approved.

## Master execution map

~~~mermaid
flowchart TD
  A["G0 Owner decision approval"] --> B["P01 Setup + CLI"]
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
  S --> T["P19 1MORE staging"]
  T --> U["P20 Release and handoff"]
  U --> V["Approval + operational refresh"]
  G -. authorization missing .-> X["Explicit blocked Google mode"]
  X --> I
~~~

# A — Gate 0: complete owner decision questionnaire

**Instructions:** answer these defaults once. Each ID is tracked in DECISIONS.md. **B** means blocks affected phase; **D** means recommended engineering default can be approved in one bundle; **L** means required at a later gate. Approving all defaults does not authorize paid calls, source rights, credentials, deletion or production publication. For unknowns record UNKNOWN/DEFER; do not treat them as approval. No passwords/API keys in chat or repository.

## A1 Product and scope

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q01 | Name and binary? | 1MORE Geospatial Data Engine, repo 1more-geospatial-data-engine, CLI onegeo. | Change before packaging. | D |
| Q02 | First geography? | Bhagalpur Nagar Nigam / Ward 01, then verified urban Bhagalpur, Habibpur, Sabour. | Specify different ULB or exclusions; blocks are not assumed wards. | B |
| Q03 | Exact production wards? | Verify official registry; owner selects IDs, including historical team 1–40 if valid. ~100 is capacity goal. | Supply ward list; don't guess ward counts. | L |
| Q04 | Primary PC OS/version? | Windows 11 native PowerShell if that is actual PC; Linux-compatible. | Linux, WSL2, macOS; state actual platform. | B |
| Q05 | Local or centralized deployment? | Local PC first, team installs same release; central storage optional later. | Central initially adds complexity. | D |
| Q06 | Repository path or repo URL? | Separate new repo in approved folder; do not edit mobile repo. | Provide exact path/approved existing repo. | B |
| Q07 | Git ownership and visibility? | Private repo, local commits first; push only to owner-approved remote. | Local only or team remote. | L |
| Q08 | Release scope? | Complete engine, actual Ward 01, two pilot wards, batch and staging dry run. | Full 100-ward rollout follows engine acceptance. | D |
| Q09 | Deadline? | Correctness-first milestone schedule; estimate after environment/source probes. | Provide hard deadline; defer optional enhancements, not accuracy. | D |
| Q10 | Future cities? | Config-driven jurisdiction plugins and policy; no Bhagalpur special-case hardcoding. | Single-city would incur rewrite debt. | D |

## A2 Source strategy and authorization

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q11 | Existing Google Maps Platform project, authorized API access? | State YES/NO/UNKNOWN. If yes, configure credentials locally. | No key: API mode blocked, independent core works. | B for API |
| Q12 | Explicit permission for automated Google collection, storage, coordinate filtering/dedup and reuse in 1MORE? | State documented permission scope; if no/unknown, reference-only, independent records while pursuing permission. | Standard key/PC access is not authorization; no broad collection without it. | B for collection |
| Q13 | Authorized targeted Google reference lookups? | Supported links and permitted user-intended Places calls; separate reference mode. | Disable if not approved. | B for mode |
| Q14 | Continue if broad Google collection blocked? | Yes, independently approved sources and first-party observations; report required Google profile partial. | If no, develop core offline and pause dependent pilot. | B |
| Q15 | Source priority? | Google investigation first where approved; permanent independently eligible official, merchant, directory, field sources; supplemental licensed datasets only as appropriate. | No reliance on existing sparse basemap POIs. | D |
| Q16 | Permit agent to probe official GIS/SEC and eligible public directories? | Yes, approved scopes, metadata first and per-source policy. | Provide allowlist/restrictions; uncertain rights blocked. | B for live |
| Q17 | Additional licensed POI dataset? | Optional, disabled until demonstrated eligibility and usefulness. | Approve named provider separately. | L |
| Q18 | News, public PDF/HTML records? | Deterministic parser, provenance; ambiguous narrative queued, not geocoded by guess. | Manual review of fragile sources. | D |
| Q19 | Browser worker? | Only explicitly authorized interaction/targeted lookups in isolated temporary profile; no circumvention. | Disable browser entirely; structured API/links only. | D |
| Q20 | Local OCR of scanned official documents? | Local Tesseract eng/hin, optional, no LLM or remote OCR. | Strict zero model-based processing: disable OCR, queue unreadable. | D |
| Q21 | Data retention? | Field-level permissions; no unapproved persistence/export/derived processing. | Provide documented additional rights, not assumptions. | B per source |
| Q22 | Paid budget? | 0 INR by default. Explicit provider, account, per-run/day/month cap before paid use. | Supply cap and currency, no paid calls until authorized. | B for paid |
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
| Q42 | Long-running jobs? | Durable checkpoint, Ctrl+C/resume, scheduler, JSONL; no UI. | Foreground first, resume mandatory. | D |
| Q43 | Terminal review? | Yes: inspect evidence, filter queue, review decisions, survey import. | CSV is supplementary only. | D |
| Q44 | Human interruptions? | Only missing scope/permissions/credentials, spend, destructive or publish approval; noninteractive block exit. | No routine repeated prompts. | D |
| Q45 | Stack? | Python tested 3.12, Typer/Rich, HTTPX, Shapely/PyProj, SQLite + DuckDB, optional PostGIS. | Pick compatible OS/library versions, pin lock. | D |
| Q46 | Installation? | Editable development, locked release wheel and one executable command; container optional. | Standalone .exe later if needed. | D |
| Q47 | PC resources? | Provide or allow inspect CPU, RAM, SSD free, network, OS. | Low concurrency until measured. | B for tuning |
| Q48 | Initial limits? | 4h/run, 10k eligible requests, 250m initial / 50m min, 6 passes, HTTP global 8 and lower source limits. | Tune, budget stops reported, paid cap separate. | D |
| Q49 | Scheduler? | CLI refresh + nonoverlapping monthly job after pilot. | Manual or custom cadence. | L |
| Q50 | Single executable file? | Installable onegeo binary command v1; bundle/installer after stable release. | Native GIS packaging test if .exe required. | D |

## A5 Team, evaluation and deployment

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q51 | Team assignments? | Owner 01–10, Shivam 11–20, Shashi 21–30, Ishan 31–40 if official IDs verify; remaining assigned separately. | Revise assignment list. | L |
| Q52 | Team available for targeted field GPS? | Yes for high-value unresolved records and independent sample, not whole manual ward scan. | If no, physical accuracy unmeasured, limited pickup-ready results. | B for field |
| Q53 | Pilot wards? | Ward 01 + one dense commercial and one residential ward from registry. | Owner gives exact additional IDs later. | L |
| Q54 | Sample ground truth? | Historical regression plus independent stratified adjudication and comparable GPS holdout; report uncertainty. | If unavailable, evaluation inconclusive, no physical accuracy claim. | B for accuracy |
| Q55 | Who reviews conflicts/surveys? | Owner/nominated reviewers, evidence IDs, reasons, audit history. | Supply names/roles at pilot. | L |
| Q56 | Upgrades? | Pin versions, CI-tested releases, rollback. | No upgrades inside running job. | D |
| Q57 | Backups and retention? | Encrypted approved backups, immutable export manifests, source policy retention. | Specify location, capacity, schedule. | L |
| Q58 | Agent development authority? | New repo edits, scoped package install, tests, approved network. No admin/root/personal data/destructive actions without approval. | State restrictions. | B |
| Q59 | Deploy where? | Local PC(s) first; optional scheduled VPS same CLI later. | Provide server target if planned. | L |
| Q60 | Release evidence? | Actual eligible runs, tests, reproducible artifacts, benchmark, clean install/recovery and policy gate. | Additional signoff evidence. | D |

## A6 App integration and publication

| ID | Question | Recommended answer | Alternatives / consequences | Gate |
|---|---|---|---|---|
| Q61 | Current 1MORE backend, schema/map integration? | Provide sanitized docs or approved read-only repo; unknown means contract export only. | Do not invent app stack. | B for integration |
| Q62 | Final database? | Retain app's actual technology; evaluate spatial DB if needed, no forced backend migration. | Supply schema/ORM/engine. | L |
| Q63 | Integration mechanism? | Manifest-bound staging import, validate/diff/idempotent upsert, transactional publish, rollback. | Approved ingestion API if exists. | D |
| Q64 | Staging/test environment available? | Use nonproduction dedicated least-privilege credentials; if unavailable local simulation only. | Provide staging access later. | B for real integration |
| Q65 | Publish approval? | Explicit owner approval per initial batch after dry run; never auto-publish v1. | Mature automation only via separate approved policy. | L |
| Q66 | Search POI vs pickup point? | Separate flags/access IDs, no pickup claim from generic pin. | Extend app later if schema presently single point. | D |
| Q67 | Existing app POIs? | Reconcile carefully, preserve verified records; no destructive overwrite/deletion. | Owner approves retirement/merge policy. | D |
| Q68 | Output files? | Master CSV + manifest, unresolved/conflicts, survey queue, outside, import-ready, geometry/coverage, JSON and QA MD. | Diagnostic exports optional but evidence mandatory. | D |
| Q69 | Public app fields? | Eligible name/category/location/locality/address + verified pickup where available; internal review notes not exposed. | Actual API mapping after Q61. | L |
| Q70 | Done? | Software acceptance, per-ward data acceptance, publication acceptance independent. | Owner specifies additional gates. | D |

## A7 Actual required inputs (do not assume)

| Item | IDs | Before |
|---|---|---|
| OS, resources, repo path, scoped permissions | Q04 Q06 Q47 Q58 | P01 |
| First jurisdiction and owner scope | Q02 Q03 | P03 |
| Google project/access, explicit rights, approved reference mode, policy and paid cap | Q11–Q14 Q21 Q22 | P06 live; unknown remains blocked |
| Live official/source scope | Q16 Q21 | Live collection |
| Survey capacity, benchmark ground truth/pilot wards | Q52 Q53 Q54 Q55 | P16/17; physical claims blocked without truth |
| Actual app stack and staging | Q61 Q64 | P19 |
| Publish approval, backup target | Q57 Q65 | P20/ongoing production |

## A8 Owner answer template (one reply, no repeated prompting)

~~~text
APPROVE RECOMMENDED for routine/default questions unless overridden.

Q02: Bhagalpur Nagar Nigam / Ward 01 [confirm or change]
Q04: PC OS/version =
Q06: new repo folder or repository =
Q11: Google Maps Platform access YES / NO / UNKNOWN
Q12: documented permission for Google automated collection + storage + GIS analysis + redistribution YES / NO / UNKNOWN (scope if yes)
Q13: approved targeted Google reference lookup YES / NO / UNKNOWN
Q14: continue independently permitted core if broad Google mode blocked YES / NO
Q16: approved live official/public source scope =
Q21: source retention/reuse permission-gated [confirm]
Q22: paid API budget 0 INR / approved explicit provider + cap + period =
Q47: CPU / RAM / free SSD (or allow local inspection) =
Q52: team targeted field GPS YES / NO / LATER
Q54: independent sample verification YES / NO / LATER
Q58: new repo work, scoped deps, tests, approved network [confirm]
Q61: existing mobile backend/map schema or read-only repo = [or DEFER]
Q64: nonproduction staging database/import API = [or DEFER]
Q03/Q53/Q55/Q57/Q65: choose at later gates [confirm or specify]
Other overrides: Qxx = ...
~~~

Never send secrets in replies. A response approving routine defaults + explicit real values suffices; otherwise affected phases are blocked or deferred. Owner may choose all technical defaults, not assume paid/source/publish authorization.

## A9 Gate G0 decision record

Record each question in docs/DECISIONS.md with ID, decision state OPEN/APPROVED/DEFERRED/REJECTED/NOT_APPLICABLE, value, owner/date, evidence, related config key, affected phase and revision. Persist config consent hash in subsequent manifests. Later changes create new decision/manifest versions.

**Exit gate:** immediately blocking values resolved, optional phases explicitly deferred, source authority recorded, no paid activation, no missing credentials quietly assumed. No implementation yet approved by this file.


# B — Execution management and definition of gates

## B1 Project control system

The coding agent is a developer, not the runtime engine. It must implement actual working code, install scoped dependencies, test, run approved data sources and deliver real artifacts. It does not stop after writing plans, does not claim tests passed without executing them, and does not move to an irreversible action based on a recommended default. Use this document and approved decision record as authority; architecture is companion design. Record deviation as ADR (architecture decision record) before committing a meaningfully different design.

Create the following **working repository artifacts** immediately after G0:

| Artifact | Owner | Required contents |
|---|---|---|
| docs/DECISIONS.md | Product owner + agent | 70 decision IDs, approvals, pending items |
| docs/IMPLEMENTATION_BOARD.md | Agent | P01–P20 tasks, assigned status/dependencies, evidence links |
| docs/ADRs/ | Agent | Decision alternatives, rationale, migration impact, tests |
| docs/SOURCE_REGISTER.md | Data engineer | Source ID, metadata, authorization, schema/version, scope, rates, status |
| docs/QUALITY_CONTRACT.md | Data engineer | Canonical fields, coordinate roles, validation/error states, target metrics |
| docs/TEST_MATRIX.md | QA | Test IDs, fixtures, expected, actual and execution evidence |
| docs/BENCHMARKS/ | QA/reviewers | Ward results, sample protocol, comparisons, gaps, uncertainty |
| docs/RUN_HISTORY.md | Agent | Dated phase runs, commit, environment, command, exit, artifacts |
| docs/RELEASE_CHECKLIST.md | QA/owner | clean installation, source changes, backup and publish gates |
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
7. Commit coherent source changes with ID + explanation; retain reproducible evidence, sanitized of secrets/restricted data.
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
| G0 Decisions | A | Owner's answers + approved scopes | live build/installation and dependent settings |
| G1 Foundation | P01–P02 | Clean CLI + schema migrations + unit tests | source execution/persistence |
| G2 Geographical identity | P03 | Official identity/revision or explicitly unavailable | authoritative ward membership |
| G3 Source/permission | P04–P07 | Policy decisions, metadata, actual eligible source tests | source-specific acquisition |
| G4 Discovery and match | P08–P10 | Task ledger, recovery, dedup/normalization tests | final canonical data |
| G5 Spatial and output | P11–P13 | valid classification, anchors, CSV and quality gates | eligible subset export |
| G6 Reliability | P14–P15 | fault injection, security, resume, clean test suite | pilot rollout |
| G7 Ward 01 benchmark | P16 | actual independent run, valid comparison, gaps | scale claims |
| G8 Pilot + batch | P17–P18 | 2 more wards, sample evaluation, cross-ward/worker reliability | broad rollout |
| G9 Staging | P19 | actual staged import dry run or explicit simulation only | production publish |
| G10 Release | P20 | wheel, clean install, docs, rollback, owner release decision | deployment |
| G11 Publish | later | exact batch manifest/owner approval/staging pass | live production changes |

### B4 Global work-in-progress policy

Start one implementation slice at a time; parallelize independent collectors only when shared domain contracts are stable and no same-file edits conflict. Track test coverage by critical invariant rather than line coverage alone. Use a dedicated staging branch/release tag; don't commit secrets or source data whose retention is forbidden. Prefer simple modular monolith over prematurely introducing services, queues or dashboards.

Every phase task has an ID Pxx.y. The board records these IDs and gates. Technical thresholds are initial values pending benchmark; when changed update config, rule version and decision only once, not by ad hoc per-ward tuning.

# C — P01 Environment, repository, CLI skeleton

**Goal:** establish a clean independent workspace where one command can launch the software.  
**Prerequisite:** Gate G0 Q04/Q06/Q58; approved scoped package installation; actual machine resource inventory.  
**Plain language:** install and initialize a new tool without touching the mobile application.

## P01 task sequence

| Task | Exact work | Expected evidence / completion |
|---|---|---|
| P01.01 | Record OS build, shell, CPU cores, installed Python versions, RAM/free disk, network restrictions, write permissions, timezone, locale. Distinguish development sandbox from actual user's PC. | docs/ENVIRONMENT.md; report actual inspected values vs future requirements. |
| P01.02 | Inspect approved repo folder; confirm new or existing intended project. If nonempty, inventory and preserve. Initialize Git only within approved location, no unrelated deletion. | repo path, git status, initial branch, baseline commit or reason unavailable. |
| P01.03 | Choose tested Python 3.12-compatible version; configure virtualenv, pin project dependencies; validate Shapely/PROJ/DuckDB native wheels on actual OS. Create pyproject.toml, lockfile, .gitignore, .env.example. | reproducible install commands and dependency lock; no global installs or secret values. |
| P01.04 | Create src/onegeo modules domain/application/ports/adapters/engines/infrastructure/cli/exporters/integration. Add tests/unit,integration,e2e, approved fixture storage and docs/config directories. | importable package and coherent module boundaries. |
| P01.05 | Implement Typer entry point, onegeo --help, --version, init, doctor. Config path/workspace resolution, safe path handling, stdout vs stderr, no-color/plain JSON mode. Include no AI dependency. | terminal transcript; tests for CLI argument/exit behavior. |
| P01.06 | Implement config precedence: defaults < named approved config file < environment refs < explicit CLI flags; source-data-affecting options frozen per run. Secrets never appear in dump/manifest. | schema validation; invalid config returns exit 2 with field-specific diagnostic. |
| P01.07 | Create initial approved decision record, ADR-001 modular monolith, ADR-002 local storage, ADR-003 source policy and separate access role. Add pre-commit/lint/typecheck/pytest configuration. | architecture traceability; pipeline checks run from clean checkout. |
| P01.08 | Build docs/README quickstart (installation, first commands, known limits). Clean reinstall in separate temporary venv after dependency lock. | onegeo --version and doctor pass in fresh environment. |

### Proposed repository structure

~~~text
1more-geospatial-data-engine/
  pyproject.toml / uv.lock / README.md / CHANGELOG.md / .env.example
  config/{jurisdictions,taxonomy,aliases,sources,policy,profiles}.yaml
  src/onegeo/
    domain/
    application/
    ports/
    adapters/
    engines/
    infrastructure/
    cli/
    exporters/
    integration/
  tests/{unit,integration,e2e,fixtures}/
  docs/{ADRs,BENCHMARKS}/
  scripts/
  # runtime workspace, ignored or separate:
  geo-data/{state,snapshots,boundaries,output,logs,checkpoints}/
~~~

### P01 execution transcript (target commands)

~~~powershell
# Windows, after owner supplies path:
cd <approved-project-folder>
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
onegeo --version
onegeo --help
onegeo init --workspace ./geo-data
onegeo doctor --offline
python -m pytest -q
~~~

~~~bash
# Linux equivalent:
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
onegeo doctor --offline
python -m pytest -q
~~~

Use frozen resolution for actual releases; exact dependency manager chosen and documented after environment inspection. Do not claim these commands currently work before code exists. Doctor must test storage permissions, schema state, CRS operations, dependency versions, optional credentials presence (boolean only), disk budget and configured policy. Network probe only with explicit non-offline mode and approved provider.

**Exit evidence:** executable starts, test suite executes, configuration validated, no unsupported native GIS dependency hidden, no unauthorized writes.  
**Failure paths:** GIS wheel failure → use compatible version or optional approved container; path not provided → block P01; no git remote → local commits, no forced remote.  
**Owner checkpoint:** confirm workspace and scope; routine progress continues without further question.

# D — P02 Domain contracts, migrations and durable database

**Goal:** define data semantics before collectors create records.  
**Prerequisite:** P01.  
**Plain language:** distinguish an establishment from a source listing, an actual pin from a reference, and a verified ward from a guessed one.

## P02 task sequence

| Task | Exact work | Completion evidence |
|---|---|---|
| P02.01 | Define typed Pydantic/dataclass contracts for Jurisdiction, Ward, BoundaryRevision, Source, SourceSnapshot, TaskSpec, Observation, CoordinateCandidate, CanonicalFeature, FieldDecision, WardAssignment, SurveyCase, AccessPoint, ExportRevision, AuditEvent, BudgetLedger. | reviewed types + JSON schemas; coordinate/geometry/time enums. |
| P02.02 | Specify identity namespaces, canonical UUID, source external ID + version, task hash and event sequence. Preserve zero-padded ward numbers. Establish merge redirect and split revision model. | deterministic fixtures; ID stable on name/point/ward change. |
| P02.03 | Implement coordinate and geometry roles, null handling, original/normalized CRS, timestamps UTC, source-effective date nullable, physical accuracy separate from decimals. | schema rejects invalid/wrong-order plausible regional coordinates as flagged; anchor never actual. |
| P02.04 | Design SQLite migration system: foreign keys, WAL, busy timeout, version table, transaction unit of work, uniqueness constraints, task leases, observation membership, policy/evidence refs. | fresh migration + repeat-safe migration + rollback/restore test. |
| P02.05 | Implement approved snapshot store, sanitized manifest, atomic temp write/rename, checksums, local storage budget. Use DuckDB/GeoParquet for analytics optional; no multi-process shared SQLite over network. | corrupt/truncated input rejected, checksum/atomic output tests. |
| P02.06 | Implement immutable decision/audit log, actor/source evidence IDs, reversible membership and candidate history. Build field-level lineage not a single generic source string. | inspect source selection and undo merge/split in fixtures. |
| P02.07 | Implement abstract ports SourceAdapter, BoundaryRepository, ObservationStore, JobStore, ArtifactStore, PolicyGate, Clock, EventSink. Injectable clock/fixtures, no network in pure domain tests. | contract suite for mock and local implementations. |
| P02.08 | Define historical 31-column CSV mapping and extension schema version. Set migration policy for legacy status/IDs, schema compatibility, canonical dates and nulls. | exact header assertion and roundtrip, all 31 fields mapped. |
| P02.09 | Create synthetic fixtures for invalid geometry, duplicate branches, missing coordinates, boundary point, nearby anchor, conflicting source data, unsafe strings. Keep fixtures unmistakably synthetic. | files + unit test results, fixture/generated output impossible to publish. |

## Domain relationship visual

~~~mermaid
erDiagram
  WARD ||--o{ BOUNDARY_REVISION : versions
  BOUNDARY_REVISION ||--o{ RUN : scopes
  RUN ||--o{ TASK : contains
  SOURCE ||--o{ SNAPSHOT : releases
  SNAPSHOT ||--o{ OBSERVATION : supplies
  OBSERVATION ||--o{ CANDIDATE : asserts
  CANONICAL_FEATURE ||--o{ MEMBERSHIP : resolves
  OBSERVATION ||--o{ MEMBERSHIP : linked
  CANONICAL_FEATURE ||--o{ FIELD_DECISION : selects
  CANONICAL_FEATURE ||--o{ WARD_ASSIGNMENT : classifies
  CANONICAL_FEATURE ||--o{ SURVEY_CASE : requires
  CANONICAL_FEATURE ||--o{ ACCESS_POINT : supports
  RUN ||--o{ EXPORT_REVISION : emits
~~~

## P02 acceptance tests

- JSON schema roundtrip with optional fields; exact latitude/longitude pair nullability, finite values, geometry role.
- Invalid or out-of-range numeric values fail or quarantine before canonical storage; no 0/0 placeholder. Longitude/latitude order checked against regional extent, not silent swapping.
- Multi-source duplicate observations idempotent by namespace/external ID + revision; original versions retained where allowed; task ledger records repeat discovery.
- Migration from fresh DB, existing schema and interrupted migration; transaction rollback doesn't leave half-written relation.
- Source permission cannot be dropped by a merge or normalization. All canonical accepted fields reference allowed lineage.
- Task lease and budget reservation uniqueness; duplicate event replay does not duplicate published records.

**Gate G1:** clean install, validated domain, local DB migrations, tests passing with actual logs.  
**Artifacts:** domain schema, migration SQL, compatibility mapping, test fixtures, doctor output.  
**Failure:** if persistence is not safe or data types ambiguous, block collectors; fix before real data.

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

~~~bash
onegeo jurisdiction list --district Bhagalpur
onegeo ward list --ulb 249630
onegeo source probe --id bihar_gis
onegeo boundary sync --ulb 249630 --ward 01
onegeo doctor
python -m pytest tests/unit/test_boundary.py tests/integration/test_arcgis.py -q
~~~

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
| P04.01 | Define source capability registry: adapter, provider URLs/allowlisted hosts, formats, search/extract/document mode, pagination, supported filters, source dates, applicable categories, status. | sources.yaml + validated registry schema. |
| P04.02 | Define per-field rights ALLOW / REFERENCE_ONLY / TEMPORARY / DENY / REVIEW_REQUIRED for acquisition, processing, retention, export, derivative analysis. Include expiry, approval evidence, policy revision and attribution. | policy.yaml, fail-closed tests and source approval record. |
| P04.03 | Implement prefetch, parse/persist, derived operation, export and expiry gates. Keep restricted/temporary data from canonical store or forbidden logs; gate every field/lineage. | tests proving denied content not stored/exported; expiration purge test. |
| P04.04 | HTTP transport: approved HTTPS domains, validate redirects and DNS/IP restrictions (no arbitrary internal/metadata access), timeouts, max response bytes and known types, safe headers, identification where required. | transport tests for SSRF/redirect/path/type limits. |
| P04.05 | Implement bounded source token bucket, global and source concurrency, Retry-After, exponential jitter, circuit break, retry classification and durable request count. | simulated 429/5xx/403/timeout, no bypass. |
| P04.06 | Implement credentials references via env/keyring, boolean doctor status, no secrets in reports, no personal browser/session reuse. | leak tests, .env.example placeholders. |
| P04.07 | Implement atomic budget reservation ledger for allowed paid source: max estimated cost per call, reserved/settled/unknown, account/day/month/run ceilings, zero default. | no live paid calls by default; mocked ambiguous-charge handling. |
| P04.08 | Source probe and schema fingerprint; verify metadata, classify capability health, unsupported field/format, source change detection. | source list/probe table with explicit blocked/disabled/unknown. |
| P04.09 | Implement adapter typed parse envelope, pagination and expected count/IDs tracker; reject HTML login as JSON, malformed or incomplete content. | fixture tests for source transfer, parse quarantine. |
| P04.10 | Implement download snapshots only when allowed, content hash, schema version, conditional update, disk capacity and expiration, atomic partial recovery. | downloaded test fixture and checksum; permission-safe replay. |
| P04.11 | Complete first source register with actual evidence, not just generic URLs. Rank by authorized utility, record known limitations. | individual provider status and next action. |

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

**Gate:** zero default paid calls; explicit approved source records and tests; no unauthorized retention.  
**Agent action if Q12 missing:** keep Google approved_collection disabled, continue P05/P07 independent sources if Q14 YES; show source blocked distinctly.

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

### Ward 01 historical reproducible examples

- Maskan Barari Middle School and its polling catchment can be a start point for a named lane, **not** the lane actual location.
- Chowki Niyamatpur Primary School is a recorded school pin and an association with the named locality; the locality itself may require geometry/reference only.
- Budhia Kali Asthan temple/stage and other worship landmarks must not automatically be merged with generic "Kali Temple" solely due to name similarity.
- Government ward code may disagree with location pin. Record both, compare against pinned polygon, queue rather than trust one unconditionally.

These are historical examples for regression/behavior only. Do not seed these names as discovery outputs. The adapter must discover source records independently, using eligible fields.

**Exit:** eligible government records collected or explicit unavailable source, locality graph created, unlocated geographic references retained, test proving polling-school anchor distinct from lane.  
**Artifacts:** locality/road graph JSONL or DB tables, source observation IDs, geometry export, parser diagnostics, coverage and errors.

# H — P06 Google Maps-first investigation (authorized modes)

**Goal:** implement the closest supported equivalent of systematic map research, without assuming that normal consumer UI access grants wholesale export.  
**Depends on:** P04; Q11–Q14/Q21/Q22 approved for the corresponding mode.  
**Decision:** default Google collection is not active until documented authorization for that exact acquisition/retention/analysis/export purpose. Core build and offline contract tests proceed regardless.

## H1 Mode gate

| Mode | Activation | Allowed behavior | Output |
|---|---|---|---|
| disabled | no authority / opted out | no provider calls | explicit disabled reason |
| reference_only | documented applicable targeted lookup rights, API/credentials and budget where needed | user-intended named lookup or supported link; no broad bulk seeding plan | permitted references/transient data only |
| approved_collection | owner has documented authorization covering relevant operations and cost | supported systematic spatial/text/category/detail discovery within licensed scope | only permitted fields, lineage, retention and export |
| manual_reference | targeted operator-supported browser/map link where permitted | compare candidate without bulk harvesting; first-party evidence independently observed | permitted reference and first-party evidence |
| blocked | requested but unmet authority/access | no requests, no scraping fallback | SOURCE_BLOCKED or policy gap; independent core if approved |

~~~mermaid
flowchart TD
  A["Google adapter requested"] --> B{"Authorized mode and scope recorded?"}
  B -- No --> X["BLOCKED: record reason"]
  B -- Yes --> C{"Reference-only or approved collection?"}
  C -->|reference| D["Targeted live lookup; allowed reference fields"]
  C -->|collection| E["Budgeted cell/category/locality planner"]
  E --> F["Supported Nearby/Text/Details requests"]
  F --> G["Authorized field-level handling and processing gate"]
  D --> G
  G --> H{"Permanent processing expressly allowed?"}
  H -- No --> I["Reference only / discard transient content"]
  H -- Yes --> J["Eligible observations, provenance, coordinate role"]
  X --> K["Independently permitted core"]
~~~

## H2 Implementation tasks

| Task | Exact work | Proof |
|---|---|---|
| P06.01 | Review current official Google Places API docs/policy at implementation time. Record current supported endpoint, request fields, field masks, capabilities, quotas and applicable permission record. Use companion architecture R7/R8/R9. | approved scope matrix; do not mistake a public map for bulk license. |
| P06.02 | Store approved_google_mode in config, separate policy ID and credential env reference. Source doctor displays mode and missing status, not key. | disabled by default test. |
| P06.03 | Implement typed request/response models for supported Nearby, Text Search, Place Details and reference links; field masks minimal to mode/purpose. | fixture contract tests; schema changes explicit. |
| P06.04 | Implement authorized targeted lookup CLI for specific named place/locality, supported deep-link or reference ID retrieval where eligible. No global exhaustive automation in reference-only. | terminal example and policy test ensuring no persistence of forbidden payload. |
| P06.05 | Implement approved collection planner interface (only activated if Q12 proves authorization): grid cells, category groups, approved locality/road/Hindi variants, supported location restriction and result cap/pagination. | offline controlled fixtures; live execution only if rights and budget approved. |
| P06.06 | Detect results at provider cap or page stop, refine cells/categories/variants only within authorized profile and budgets. Distinguish ranked searches from dataset snapshots; do not claim all results. | saturation tests, coverage ledger and unresolved cap state. |
| P06.07 | Match candidate detail fields/IDs to existing observation; use named pin role if returned/allowed, not camera/viewport coordinate. Do not calculate polygon assignments on Google-derived points unless explicit agreement permits. | lineage policy tests for geographic processing/exports. |
| P06.08 | Handle result variability, closed/moved place statuses, duplicates from overlapping approved searches, ambiguous similar names; stable permitted reference ID, revision evidence. | repeated fixture scenarios. |
| P06.09 | Implement request ledger with field-mask cost class, bounded retry, hard cost default zero, unknown charge reconciliation. | zero paid default and fail closed; no secret logs. |
| P06.10 | If approved, run a minimal targeted live probe with owner-authorized credentials/budget, save only eligible evidence; if contract absent, record blocked mode and tests, no unauthorized calls. | actual live or explicitly BLOCKED status. |
| P06.11 | Integrate authorized results and independently acquired records with policy separation; prohibited Google fields cannot flow into persistent catalogue through normalization or inference. | test deny on ingestion, merge, PIP, export. |
| P06.12 | Update source register and owner report: what worked, exact mode, limitations, actual result counts eligible, required vs optional status. | no false claim of exhaustive Google coverage. |

**Current provider behavior reference (from architecture; verify docs before implementation):** Nearby Search has bounded maximum results per call and Text Search has bounded pages/results; rerunning an identical query need not return identical lists. Therefore no endpoint guarantees every map label. Adaptive overlap/refinement improves eligible query execution, not a real census.

### H3 What copying manual zooming translates into

| Manual action | Deterministic engine equivalent | Limitation |
|---|---|---|
| Zoom into ward | Official polygon → metric grid → overlapping search scope | Only eligible licensed collection queries, not rendering consumer tiles into a database |
| Zoom farther on dense street | Cap/density detection → split cell and refine type | Smaller cells improve coverage, never guarantee all places |
| Search category nearby | Category group, aliases and locality searches | Source type taxonomy, ranking and quota |
| Click named listing | Supported details lookup and identity evidence | Only authorized fields; listed pin ≠ accessible gate |
| Write place and coordinates on paper | Allowed typed observation with evidence; independent source/field acquisition | No prohibited bulk extraction or retention |
| Check other nearby map points | Approved source-locality graph and variant frontier | Permission and capped frontier |
| Check same-name businesses | Address and branch corroboration, negative evidence | Review when ambiguous |
| Check smaller unmapped shop | Independently permitted source, first-party survey | Internet may have no record |

**Exit:** correct disabled/reference/authorized-collection policy modes, API contracts tested, real permitted probe if rights supplied or clearly blocked; no consumer-map bulk crawler or evasive fallback. Owner need only act on missing authorization/credentials/budget, not repeated engineering commands.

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
  PLANNED --> LEASED
  LEASED --> SUCCEEDED: validated atomic commit
  LEASED --> RETRY_WAIT: transient
  RETRY_WAIT --> PLANNED: retry due
  LEASED --> FAILED: permanent/exhausted
  PLANNED --> BLOCKED: authorization or credential
  PLANNED --> BUDGET_STOPPED: cap
  PLANNED --> SKIPPED: not applicable
  LEASED --> INTERRUPTED: checkpoint/stop
  INTERRUPTED --> PLANNED: resume
  LEASED --> PLANNED: expired lease reconciled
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
| P08.08 | Implement durable planner/task queue, lease claiming, heartbeat, expiry, attempt record, retry scheduling, fairness across sources/geographies/categories. | concurrency races and deterministic idempotency tests. |
| P08.09 | Integrate bounded asynchronous HTTP pool and CPU parsing pool; enforce request and resource budgets before tasks and each paid request. | mocked budget denied, no double reservation. |
| P08.10 | Commit observations, task outcomes and new frontier atomically; network operations at-least-once, data records idempotent. | crash after fetch/before commit and restart tests. |
| P08.11 | Implement checkpoint/interrupt/resume exact pinned input versions; stale config or permission change must be rejected or new run created. | kill/restart simulation, same output for replay. |
| P08.12 | Add actual completion audit: failed, skipped, blocked, capped, budget-stopped, time stop; successful leaf area union per source/category, task counts, unknown denominator. | separate coverage metrics, never fake completeness. |
| P08.13 | Dry run plan estimates task count, upper bounds, projected requests/time/disk and budget; no paid calls in planning. | CLI plan output, machine JSON. |
| P08.14 | Implement run orchestration with source availability, dynamic task totals, partial/fail exit codes and optional stage reports. | controlled E2E fixture and actual approved pilot subset. |

## J3 Detailed algorithm

~~~text
1. Freeze run scope, versions, configuration, exact approved source modes.
2. Seed minimum eligible frontier for all applicable sources.
3. While eligible tasks and budgets remain:
   a. Lease next fair task; check policy, concurrency, budget again.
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

~~~bash
onegeo plan --ulb 249630 --ward 01 --profile exhaustive
onegeo run --ulb 249630 --ward 01 --profile exhaustive --non-interactive
onegeo status --run <id>
onegeo resume <id> --retry-failed
python -m pytest tests/unit/test_grid.py tests/unit/test_planner.py tests/integration/test_job_recovery.py -q
~~~

Tests: fixed geometry expected cell coverage; cell at boundary, holes, fragmented polygon; capped result split; min size reached; unknown provider total; zero result success vs request failure; budget stop; source cap+page incomplete; duplicate scheduled task; expired lease; SIGINT; retry after source permission change. Resource use measured; no code spins indefinitely.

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
| P09.07 | Implement admin mapping review and versioned taxonomy changes via config/CLI. Remap canonical category without changing identity. | migration/rollback test. |
| P09.08 | Execute categories and alias query coverage by permitted source capabilities. Add unknown source types to report, not false category coverage. | category coverage report and missing applicability. |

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

## O3 Implementation tasks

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

| Task | Work | Evidence |
|---|---|---|
| P14.01 | Wire unified command grammar and common flags workspace/config/no-color/quiet/verbose/format/non-interactive/offline. Shared use cases; no duplicate business logic. | help docs, CLI tests. |
| P14.02 | One-shot run / plan / validate / export / refresh / resume / status / logs. Scope ambiguity returns deterministic error. | terminal transcript and JSON outputs. |
| P14.03 | Source/jurisdiction/boundary commands and authorized targeted lookup command. Policy/access issues explicit, no paid actions hidden. | list/probe/lookup examples. |
| P14.04 | Stable terminal progress rendering with stage names, task ledger, dynamic denominator, elapsed, retry counts, observation vs unique/canonical counts. | TTY mock/test, actual live sample later. |
| P14.05 | Rich progress bounded updates; non-TTY append-only text or JSONL with no ANSI; machine outputs stdout, diagnostics stderr, return documented exit. | piping tests; parsable JSON. |
| P14.06 | Graceful Ctrl+C stop scheduling, flush, safe commit/checkpoint, bounded grace period; second interrupt fast exit and lease reconciliation. Windows/Linux behavior tested. | interrupt test actual process; resume exact run. |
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

Exit codes: 0 requested operation complete according to configured gates; 2 invalid input/config; 3 partial or gate fail; 4 required source authority/credentials; 5 engine/storage failure; 130 checkpointed interrupt. Batch aggregates failures plus per-ward table. Never display 100% real-world coverage from completed tasks.

**Gate:** CLI primary functionality and unattended mode usable, no GUI requirement, actual resume works, status counts reconcile.  
**Note:** polishing beautiful terminal output is low priority relative to correctness. If a design feature interferes with data execution, plain output remains supported.

# Q — P15 Integrated QA, security, resilience and performance acceptance

**Goal:** prove the engine works under realistic failures before expensive live runs.  
**Depends on:** P01–P14. Test throughout, not only at P15.

## Q1 Security checklist as implementation tasks

| Task | Action | Expected evidence |
|---|---|---|
| P15.01 | Review every source pathway for consent/authorization, allowed fields, derived processing, storage/expiry and export policy. Verify denied paths fail closed. | policy matrix + automated deny tests. |
| P15.02 | Threat-model URLs, DNS/redirect, archive extraction, document parser, shell/SQL, local paths, env secrets, malicious source text, CSV formulas. | documented mitigations and tests. |
| P15.03 | Verify credential handling: no git secrets, logs/request headers redacted, env/keyring access scoped, no user browser profile or private files. | scan and secret leakage tests. |
| P15.04 | Validate dependency lock and package source; audit known dependency issues at implementation date, patch/test within constraints. | dependency report, known findings and disposition. |
| P15.05 | Verify temp snapshots retained only as allowed, enforce expiry and purge, revoke policy and prevent prohibited derived exports. | expiry and rollback/rebuild simulation. |
| P15.06 | Budget abuse tests: double reservation concurrent, unknown charge, exhausted cap, missing credentials, invalid source approval. | zero accidental paid requests; ledger reconciliation. |
| P15.07 | Fault injection: HTTP timeout/429/403/5xx/invalid body, partial transfer; no silent empty success; retry/backoff and circuit break. | failure states and retry traces. |
| P15.08 | Fault injection: kill before/after fetch or commit, interrupted export, disk full, corrupt snapshot, DB lock, lease expiry, duplicate run. | resumed/idempotent output or explicit unrecoverable state; previous export safe. |
| P15.09 | Geometry stress tests: large irregular boundary, holes/overlap, multiple wards, invalid CRS, near-border, crossing line, same coordinate multiple places. | property-based tests and structured errors. |
| P15.10 | Performance benchmark offline with synthetic or permitted snapshot sizes; profile CPU, RAM, wall, IO, requests, storage growth. Tune batch/chunk/spatial index/concurrency only after evidence. | measured throughput estimates and resource limits. |
| P15.11 | Build clean environment install, CLI smoke test, full fixture E2E with sources blocked/available combinations, no AI dependency. | actual logs, report command/exit/versions. |
| P15.12 | Review outstanding defects by severity; fix blockers/major flaws and rerun regression. Record allowed known limitations. | signed/recorded G6 outcome. |

## Q2 Integrated test matrix (minimum acceptance)

| Test family | Example test IDs and behavior |
|---|---|
| Domain | T-D01 missing coordinate null pair; T-D02 invalid finite/axis; T-D03 ID stability; T-D04 date/role semantics |
| Geometry | T-G01 hole; T-G02 boundary touches; T-G03 multipolygon; T-G04 overlap; T-G05 geographic degrees vs metres; T-G06 line spanning wards |
| Source | T-S01 valid page; T-S02 incomplete IDs; T-S03 schema change; T-S04 malformed; T-S05 timeout/rate limit; T-S06 forbidden/credential missing |
| Policy | T-P01 reference-only no canonical write; T-P02 restricted derived point-in-polygon blocked; T-P03 export denial; T-P04 retention expiry; T-P05 unknown rights blocked |
| Planner | T-J01 exact cell union; T-J02 cap refinement; T-J03 min size; T-J04 unique tasks; T-J05 budget stop; T-J06 retry/resume |
| Identity | T-I01 bilingual aliases; T-I02 same name different branch; T-I03 co-location; T-I04 transitive conflicts; T-I05 reversible merge |
| Coordinate | T-C01 viewport reject; T-C02 genuine observed candidate; T-C03 ambiguous null; T-C04 anchor separation; T-C05 conflict; T-C06 move |
| Survey | T-F01 row role/accuracy; T-F02 duplicate; T-F03 rejected wrong case; T-F04 review decision provenance |
| Export | T-E01 exact 31 headers; T-E02 all-row source and geometry consistency; T-E03 manifest hash; T-E04 atomic failure; T-E05 safe spreadsheet view; T-E06 no prohibited fields |
| CLI | T-U01 help; T-U02 JSON mode; T-U03 scope ambiguity; T-U04 error codes; T-U05 shell context; T-U06 graceful stop |
| Security | T-X01 URL/redirect; T-X02 archive; T-X03 SQL/path/injection; T-X04 secrets; T-X05 paid cap |
| Lifecycle | T-R01 source unavailable ≠ closure; T-R02 relocation; T-R03 boundary update; T-R04 policy revoked; T-R05 restore |
| E2E | T-Z01 deterministic fixture; T-Z02 partial run; T-Z03 interrupted/resumed; T-Z04 eligible real Ward 01; T-Z05 staging dry-run; T-Z06 clean install |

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

Historical revision 2 CSV inspected in architecture:
- 68 total rows, 31 columns;
- 40 rows coordinate-bearing (includes outside/conflicting/geographic refs);
- 19 named POI pins assessed inside the earlier official polygon;
- 2 in-ward geographic references, 17 outside records, 2 coordinate conflicts;
- 28 missing actual coordinates, 27 of those with separate survey anchors; 1 without anchor.
These counts are a regression reference, not actual independently measured POI census, physical accuracy or proof of import rights.

## R2 Detailed pilot execution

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
Google mode: <disabled/reference_only/approved_collection/blocked>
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

**Gate G7:** actual independent Ward 01 execution, metrics and gap report; every approved mode tested live or labeled blocked; owner approves measured readiness to pilot other wards. If accuracy not measurable, explicitly restrict claims; no production pickup-ready assumption.  
**Artifacts:** live CSV and bundle, benchmark MD/JSON, sample review logs, defect fixes, reproducibility manifest, actual terminal transcript.

# S — P17 Generalization pilots: dense commercial and residential ward

**Goal:** avoid designing a tool that works only because we repeatedly tuned Ward 01.  
**Depends on:** G7, Q53 additional verified wards.  
**Owner selects:** one high-density commercial and one residential ward based on official identity and evidence, not guessed ward numbers.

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
 C --> D["Central reconciliation and cross-ward dedupe"]
 D --> E["1MORE staging batch"]
~~~

Team labels are historical assignment suggestions, not confirmation that identities 01–40 still represent intended administrative areas.

| Task | Work | Evidence |
|---|---|---|
| P18.01 | Validate selected wards across ULBs; official registry IDs with assigned team owner, profile, approved sources, scope and priority. Prevent duplicate assignment unless explicit review. | assignments.csv/config and validation. |
| P18.02 | Implement batch --ulb --wards range/list and multi-ULB selection file; never silently run all cities. Show plan and hard global caps. | range parser, ambiguity and duplicate tests. |
| P18.03 | Reuse permitted regional snapshots where useful, version pin across jobs, single initial fetch where provider permits. Avoid 100 repeated downloads. | cache/retention audit; measured resource use. |
| P18.04 | Implement bounded fair ward/source worker concurrency; per-ward and global budget accounting, lease/lock to prevent overlap. | parallel test with source outage and cost cap. |
| P18.05 | Persist per-ward outcome; batch summary worst severity plus recovered/failed/skipped/capped and paths. One failure doesn't discard successful committed wards. | simulated and approved real small batch. |
| P18.06 | Build team installation package and exact config version, local independent workspaces; share only eligible manifests/exports, not raw restricted snapshots or keys. | two-machine clean test or explicitly simulated. |
| P18.07 | Cross-ward merge by stable canonical identity and evidence; reassign correctly, resolve overlaps and conflicting decisions, maintain aliases/redirects. | duplicate/moved/border fixture and reconciliation report. |
| P18.08 | Implement incremental refresh and compare previous revisions; do not retire because source failure. scheduler locks, stop/retry, resource estimates. | refresh/absence fixtures, scheduled smoke test. |
| P18.09 | Owner estimates batch workload from measured pilots: wall time, CPU/storage, request cost, survey effort. Scale workers gradually: 1→2→4 only if actual quotas and reliability permit. | measured vs projected workload. |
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

# U — P19 1MORE downstream integration: staging, export, safe publication

**Goal:** inject verified supplementary POI overlay into the existing mobile map data without replacing the basemap or corrupting app records.  
**Depends on:** G5–G8, Q61 actual app contract and Q64 staging access.  
**Important:** if app stack/staging isn't available, build generic manifest importer and test local simulation. Clearly label this as simulated, not actual 1MORE integration.

## U1 Integration contract

~~~mermaid
flowchart LR
 A["Immutable eligible GDE output + manifest"] --> B["Validate file hashes, schema, rights, gate"]
 B --> C["1MORE staging"]
 C --> D["Reconcile legacy IDs and existing verified POIs"]
 D --> E["Diff / dry-run report"]
 E --> F{"Owner approves exact batch?"}
 F -- No --> G["Quarantine / correct / review"]
 F -- Yes --> H["Transactional publish + outbox/search update"]
 H --> I["Application search/map overlay"]
 H --> J["Rollback to last approved revision"]
~~~

| Task | Work | Completion criterion |
|---|---|---|
| P19.01 | Read approved app stack/schema/ORM/API field requirements and current map overlay/search integration. No assumptions about mobile database. | sanitized contract and owner confirmation. |
| P19.02 | Map GDE canonical ID, legacy app ID, names/category/address, WGS84 actual position, geometry/access IDs, update timestamps, active status, source/quality flags. | schema mapping table and migration plan. |
| P19.03 | Define what leaves internal evidence system: eligible public fields only, not raw source records/restricted info/private notes. Search-only vs pickup-ready distinct. | field-level publish allowlist. |
| P19.04 | CLI publish --dry-run, importer validates manifest hashes, schema version, file row count, policy eligibility, actual coord role, ward status, identity conflicts, lifecycle. | invalid file rejects before mutation. |
| P19.05 | Stage into isolated nonproduction schema/database using dedicated least-privilege approved credential; otherwise local simulation. Idempotency key manifest hash/run ID. | duplicate import test and actual staging receipt if authorized. |
| P19.06 | Reconcile with existing POIs using stable identity/aliases/evidence and current app verified records. Do not overwrite verified values blindly, do not delete absent entities from partial ward. | adds/updates/retire proposals and conflict queue. |
| P19.07 | Prepare dry-run comparison: rows accepted/rejected, counts by ward/category, duplicate collisions, coordinates/roles, source/quality reasons, previous revision, rollback plan. | reproducible report reviewed by owner. |
| P19.08 | Implement transactional publish with version check/idempotent upsert and outbox/search index sync if app architecture supports. Separate permissions and explicit approval. | synthetic staging transaction + rollback tests; real nonproduction dry run. |
| P19.09 | Validate app integration on staging for sample search, map display and safe pickup role. No frontend GUI build; app-side inspection only if owner authorizes testing. | sample API/query results and app test evidence. |
| P19.10 | Test partial batch, malformed CSV, denied source fields, stale revision, double publish, rollback. Backups restore verified. | staging test report. |
| P19.11 | Owner approval exact batch manifest required before actual publish. No production writes as part of collection or runbook creation. | signed/recorded approval or deferred. |

**Gate G9:** successful staging dry run against actual environment or explicit simulation-only, safe rollback test, no production side effects. Actual integration is separately blocked if Q61/Q64 unresolved.

# V — P20 Release, final delivery and operational handoff

**Goal:** deliver installable software, validated inputs/outputs, trustworthy benchmark, reproducible documentation and maintenance cycle.  
**Depends on:** G6–G9 for relevant scope. Production publication not automatically included.

| Task | Work | Evidence |
|---|---|---|
| P20.01 | Freeze release candidate commit, lockfile, schema, policy/taxonomy/config revisions. Create changelog and version tag in approved repo. | immutable version manifest. |
| P20.02 | Build artifact and install on clean authorized environment (actual Windows target and Linux if supported). Verify onegeo --version, doctor, help, fixture run, export and resume. | clean install transcript, package checksum. |
| P20.03 | Run full critical test suite, selected integration/live approvals, security and dependency findings disposition; no retained secrets. | actual command/exit/results, final report. |
| P20.04 | Deliver Ward 01 + two pilot output bundles and benchmark/quality reports; source statuses and gaps explicit. If any required profile blocked, release limited capability state, not "fully completed Google catalogue". | validated artifacts + limitations. |
| P20.05 | Document team onboarding, ward scope selection, configuration, budget, source approval, CLI run/plan/resume/inspect/survey, staged import/rollback and troubleshooting. | complete OPERATIONS.md and quickstart. |
| P20.06 | Backup state/output within permitted retention, restore test, schema migrations rollback/recovery; exact backup target and owner Q57. | restore verification and checksums. |
| P20.07 | Prepare scheduler configuration after owner approval, non-overlap lock, logs, refresh cadence, failure escalation. | actual scheduler test or deferred. |
| P20.08 | Create owner release report: implementation coverage vs P01–P20, completed/blocked, benchmark metrics and honest limitations, remaining survey or approvals, cost/time measured. | signed G10 acceptance decision. |
| P20.09 | Handoff new private repo/code/package/config example/test logs, no required AI dependency, repeatable installation. Identify support owner and maintenance cadence. | owner can independently run single command. |
| P20.10 | After explicit G11 approval, publish only approved staging batch/eligible subset, validate counts/search and verify rollback readiness. If approval absent, do not publish. | audited production receipt (only if actually performed). |

### V1 Final acceptance checklist

- [ ] Owner 70-question decision register resolved/deferred by phase; material permissions documented.
- [ ] CLI software independent from app and runtime AI, no GUI.
- [ ] Actual installation and reproducible dependencies.
- [ ] Official ward registry + versioned boundary resolution.
- [ ] Allowed source adapters with capability and rights record; specifically Google investigation path correctly enabled/blocked by mode.
- [ ] Localities, roads, all applicable categories, multilingual variants, policies and source query coverage.
- [ ] Durable task frontier, adaptive coverage, bounded retries, budgets, no silent failure.
- [ ] Entity resolution, branch separation, coordinate conflicts, real role and provenance, no guesses.
- [ ] Spatial validation, separate survey anchors, targeted field queue and access points.
- [ ] Exact legacy31 CSV compatibility + immutable auxiliary outputs, quality and source audit.
- [ ] Safe interrupt/resume, concurrency, resource constraints, source changes, refresh and backups tested.
- [ ] Actual eligible Ward 01 discovery run, historical benchmark ethically and correctly scoped, two additional pilots, small batch trial with measured evidence.
- [ ] Physical accuracy only claimed if independent comparable survey completed; unknown remains unmeasured.
- [ ] Staging dry run verified or explicit simulation-only; real production approval separate.
- [ ] Source code, release package, logs, readme, operator commands, test and benchmark evidence accessible.
- [ ] All blockers, failed tests/integrations, deferred enhancements listed. No hidden stubs represented as done.

## V2 Final handoff tree

~~~text
release/
  onegeo-<version>-<platform>.whl
  checksums.sha256
  RELEASE_NOTES.md
  INSTALL.md
  OPERATIONS.md
  DECISIONS.md
  SOURCE_REGISTER.md
  TEST_REPORT.md
  BENCHMARK_REPORT.md
  SECURITY_AND_POLICY_REPORT.md
  KNOWN_LIMITATIONS.md
  approved-config.example.yaml
  output/<ULB>/<ward>/<verified-run>/...
~~~

Use actual filenames/package artifacts once built, not placeholders represented as existing files. Package installation may instead be distribution wheel generic as chosen; record exact artifact name and checksum. No credential files. Save repo commit/hash and release version so all four team members execute same software.

# W — Operational playbook after engine acceptance

## W1 One-time setup per operator

1. Install approved Python/runtime and released package into chosen venv.
2. Verify release checksum, config version and workspace location; ensure free disk.
3. Set permitted source credentials in local env/keyring only if operator authorized.
4. Run doctor/offline; confirm source policy availability.
5. Sync official registry/boundary with approved source; resolve ward identity.
6. Run plan, inspect mandatory sources/budgets, proceed with one-shot run.
7. Save manifest and validated CSV; inspect blockers/quality; do not publish raw.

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
| SOURCE_BLOCKED / CREDENTIAL_MISSING | confirm exact mode, owner permission and credential status; continue independent profile if approved |
| RATE_LIMITED | wait/retry at permitted rate, reduce concurrency; no proxy/limit circumvention |
| SOURCE_TIMEOUT / incomplete page | inspect logs, resume failed eligible tasks; zero results not assumed |
| SCHEMA_CHANGED | pause affected adapter; update parser, fixtures, live probe, rerun |
| BUDGET_EXHAUSTED | stop provider work, report remainder; paid cap requires explicit approval |
| SATURATION_UNRESOLVED | authorized refinement if capacity, otherwise mark residual query gap |
| MATCH_AMBIGUOUS / COORD_CONFLICT | inspect evidence, queue decision/field verification; no guesses |
| Outside / overlap / near border | inspect official boundary revision, candidate neighbour; no forced inside |
| Disk full / corrupt artifact | preserve last committed output, clean allowed temporary artifacts, verify and resume |
| Interrupted process | resume pinned safe run; changed config/policy requires new run |
| Export validation failed | fix cause, re-export new immutable revision; do not import |
| Stage import collision | rollback dry run/staging, review IDs/reconcile, retry validated manifest |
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
| Before app publication | exact batch dry run, owner approval, rollback plan, stage/production credentials separated |

## W5 Issue tracking and priority

Severity S0: policy breach/credential leak/production corruption/unsafe destructive operation — halt affected system, revoke credentials/contain, preserve permitted evidence, owner immediate attention. S1: wrong-coordinate automatic acceptance, invalid ward membership, irreversible false merge, data loss, major resume failure — block release and fix. S2: missing eligible source coverage, parser issue, high false negatives, CLI reliability/performance — likely block affected profile/pilot; document. S3: wording/colors/optional enhancement — backlog after core. No cosmetic work ahead of incorrect data.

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
| Team field GPS verification and app seed | P12, P18–20 | queue/import, stage/publish/rollback |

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
| 0 | Gate G0 | owner approval and scoped access | owner-dependent |
| 1 | P01–P04 | reproducible foundation + official boundary + policy transport | 4–8 |
| 2 | P05–P07 | source collectors and locality discovery | 5–12 (permissions/schema vary) |
| 3 | P08–P10 | adaptive planner, normalization and resolution | 6–12 |
| 4 | P11–P14 | geographic QA, survey, outputs, terminal orchestration | 5–10 |
| 5 | P15–P16 | integration tests + actual first benchmark | 4–10 + survey/authorization waiting |
| 6 | P17–P18 | generalization + scale | 4–8 + data/field time |
| 7 | P19–P20 | app staging + release | 3–7 depending on backend/access |

These are indicative planning bands, not a completion commitment, not measured time, not a token budget. Actual work could differ substantially with source availability, existing code, complexity, developer capacity and verification. Re-estimate after P03/P06 and Ward 01. Optional source approvals may take unknown time; proceed on unrelated engineering when permitted. Do not promise every field coordinate or 100 wards before testing.

**MVP definition:** P01–P13 core with basic terminal, approved real source(s), Ward 01 output, honest partial status. **Production-ready release:** P01–P20 and applicable gates, measured pilot, clean install, safe staging. **100-ward data completion:** separate operational rollout across verified wards, with per-ward coverage/verification and publication gates.

# Y — Coding agent execution directive

Provide the architecture document, this runbook, approved decision answers and actual working repo access to the coding agent. The following is its task contract:

~~~text
You are implementing 1MORE Geospatial Data Engine, a CLI-only
deterministic data collection application. First read the architecture
and runbook. Read the approved G0 decision record; do not assume
unanswered authority, cost, credentials or publish consent.

Do not deliver another design plan instead of working code.
For each phase: inspect actual environment, implement the tasks,
write tests, run tests, capture actual results, fix defects,
commit scoped changes and update implementation board/gate evidence.
Do not ask routine engineering questions when approved defaults exist.
Continue unrelated unblocked tasks if an external source is unavailable.

Prioritize Google-authorized investigation matching owner intent,
without relying on the existing sparse basemap. Do not bypass source
controls or build unauthorized bulk collection. A standard API key
does not authorize permanent redistribution or prohibited derived GIS
operations. Implement all authorized modes and fail closed by policy.
Independent source collection/first-party data should preserve utility
when configured Google collection is blocked.

No GUI or LLM runtime. No fake POIs, coordinates, survey observations,
source responses, test outcomes, benchmark results or completeness claims.
Keep source/actual point/anchor/access role and policy lineage distinct.

Process real Ward 01 after tests and source approval; benchmark
independently, improve generalizable rules, run other approved pilots
and small batch, integrate against staging only when available.
Do not publish production or spend without separate explicit approval.
Deliver a reproducible release and actual artifacts with known gaps.
~~~

# Z — Final owner checkpoint (before start)

This runbook is large by design. The owner should not have to provide 70 separate prompts. Answer Section A once, approve recommended defaults and supply required real values. The agent records those choices and begins phase execution only after Gate 0.

**Questions that must not be skipped:** PC OS and path, first jurisdiction, actual Google authorization mode, permitted live source scope and cost, acceptance of independently eligible fallback, PC resources/permissions, field verification capacity, and current backend/staging availability when integration starts. Remaining operational decisions can be deferred until the corresponding gate.

**Source references:** current implementation must verify official source/API docs at activation time; use the companion architecture Section 18.4 for official references (Bihar GIS/BEGIS, ArcGIS REST, Google Places Nearby/Text Search and policy, PostGIS spatial predicates, eligible independent datasets). This runbook is a work plan, not current legal advice or a test run.

**End state:** owner launches onegeo run --ulb 249630 --ward 01 --profile exhaustive. It works without an AI, collects maximum eligible discoverable information, transparently validates and exports a source-backed ward catalogue, produces targeted unresolved work, and supports controlled 1MORE staging. Accuracy is measured rather than asserted. The owner retains operational control over costs, permissions and production updates.

