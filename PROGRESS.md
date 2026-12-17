# 1More progress and decisions

Use [TASKS.md](TASKS.md) for the active queue and [TEST_REPORT.md](TEST_REPORT.md) for evidence. Commit references below identify repository milestones. They do not establish deployments.

| Milestone | Changes recorded |
| --- | --- |
| 9af2fda through 1bb6853 · platform foundation | Admin workspace, versioned NestJS API, Google identity, rides, driver operations and partner verification delivered in stages. The standalone API v1 tree was removed. Phase and API parity records retain original contracts and investigation context. |
| October–November 2026 · operator and mobile consistency | Admin adopted its amber workspace design and shared loading, dialogs and audit patterns. Current mobile direction superseded the early liquid-glass proposal with solid ride/account surfaces. Preserve shared rider/driver flows and legacy record compatibility. |
| 9b456f0 through dd7af22 · runtime and jobs | Consolidated scheduling into one trigger, implemented wallet/provider controls and migrated API runtime data access to parameterized PostgreSQL. Prisma remains schema/migration tooling and supports some tests. Staging and live-provider acceptance remain separate. |
| 3d68cc8 through 6389a76 · support | AI-first case workflow, reusable FAQ, signed-in account context, human handoff/read/closure and operator AI controls landed. Provider quality and device behavior still require owned environments. |
| 01d190d through 4bfd7fe · engagement and recovery | Streaks, scheduled standings, offers and coupon work landed, with later auth, geocoder/top-up and downstream ID adjustments. See original reports for provider-specific incident results. |
| 7263817 · city catalogue pilot (CITY-01) | Added approved drafts, staged imports, immutable release/rollback, search/overlay, gate selection, and compact UI. Prior smoke used an isolated fixture and migration sync on `lif_test`. Approved city data and physical-device pilot acceptance remain outstanding. |
| 17 December 2026 · admin map (MAP-ADMIN-01) | Audited configuration and operational map use. Replaced manual coordinates for places, gates and coverage with a compact shared picker, added a city boundary preview and moved recorded locations into read-only dialogs. Existing import and API formats are preserved. |
| 17 December 2026 · published map data (MAP-DATA-01) | Routed signed-in location search and map labels through active catalogue releases. Added one-second suggestions, protected curated access, applied provider cooldown and fallback, and wired all admin and mobile map renderers to published viewport data. |
| 17 December 2026 · location search fallback (MAP-DATA-02) | Fixed empty suggestions outside published coverage by bundling 34,969 GeoNames India place records. Verified real Barari and Bhagalpur matches with external geocoding unavailable. |
| 14 December 2026 · workflow initialization (ENG-01/02/03) | Inspected the checked-in applications, source styles, 46 migrations and 275 manifest routes. Replaced root agent instructions and created the six peer records. The user selected retention of the four proposed cleanup files with historical notices. |

## Documentation migration inventory

The seven root documents govern new work. Existing feature files retain exact prior decisions, runbooks, proposals and historical evidence. Their checkboxes are snapshots with task status controlled in [TASKS.md](TASKS.md). The baseline tracked 77 files in `context/`, two in `contexts/`, three root Markdown files, and five application/asset Markdown files.

| Existing record | Disposition and destination | Why retain or remove |
| --- | --- | --- |
| [AGENTS.md](AGENTS.md) | Replaced in place with the centralized operating workflow. Durable app, design and migration rules moved into [ARCHITECTURE.md](ARCHITECTURE.md) and business invariants into [MASTER_PLAN.md](MASTER_PLAN.md). The previous instructions are in `7263817:AGENTS.md`. | Only active agent instruction file found. |
| [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) | Superseded by [ARCHITECTURE.md](ARCHITECTURE.md), [MASTER_PLAN.md](MASTER_PLAN.md) and this history. Retained with historical notice. | Contains old API v1 runtime, early flows and historical source references. |
| [PROJECT_SCHEMA.md](PROJECT_SCHEMA.md) | Superseded as a current schema/product authority. Current model families and requirements migrated to [ARCHITECTURE.md](ARCHITECTURE.md) and [MASTER_PLAN.md](MASTER_PLAN.md). | Keep as historical design evidence. Its proposed full schema and future concepts have distinct provenance. |
| [contexts/code_standard.md](contexts/code_standard.md) | Valid layering, ownership, validation, test and mobile structure guidance migrated to [AGENTS.md](AGENTS.md) and [ARCHITECTURE.md](ARCHITECTURE.md). Retained with historical notice. | Legacy Express/Prisma, mandatory Bloc, no-comment and component patterns differ from active code. |
| [contexts/ui_standard.md](contexts/ui_standard.md) | Historical template. Valid principles are covered in the two application-specific design sections. Retained with historical notice. | Contains restaurant, cart and POS layouts unrelated to 1More's current application UI. |
| [AGENTS_MD_PROPOSAL.md](context/AGENTS_MD_PROPOSAL.md) | Proposal superseded by the root workflow. Retained with historical notice. | Duplicates the original adopted instructions. Its dated provenance and review rationale are recorded here and in Git. |
| [Web design](context/WEB_DESIGN.md), [mobile design](context/MOBILE_DESIGN.md), [app mobile reference](apps/user/v1/MOBILE_DESIGN.md), and named UI rework records | Preserve detailed requirements, references and transition history. Source/token definitions govern rendered behavior. | Includes exact interaction/visual intent that is useful beyond the architecture summary. |
| API/phase, feature plans, implementation logs, investigations and test histories under [context/](context) | Preserve, with concise accepted requirements, live task gates and baseline evidence migrated to the root records. | Includes historic test results, approvals, incident evidence, provider assumptions and proposed work that cannot be reconstructed from source alone. |
| App READMEs, the iOS launch-asset README, [deployment](context/VERCEL_DEPLOYMENT.md), [cron](context/DAILY_CRON_PLAN.md), [RazorpayX](context/RAZORPAYX_PAYOUT_SETUP.md), [ID cutover](context/ENTITY_ID_CUTOVER.md) and operational data playbooks | Preserve. Source links from [ARCHITECTURE.md](ARCHITECTURE.md) and [TEST_REPORT.md](TEST_REPORT.md). | Setup, deployment, release, local test, operational and asset responsibilities are distinct. Preserve functional tooling configuration and all protected files. |

**Cleanup decision.** The user chose to keep all four proposed candidates with their historical notices. Existing links among historical records still resolve. No files were removed.

## Reconciled discrepancies

- API v1 references in early docs point to a removed app. The active NestJS runtime still provides version 1 compatibility routing. Root instructions previously treated that folder as present.
- Early Prisma CRUD, ID generation in app middleware, strict comment bans and compulsory Cubit differ from the checked-in raw SQL, database allocator and current feature-controller conventions. Intent that remains valid is preserved in the canonical workflow.
- Phase A zero commission and direct-only payment are historical launch constraints. Current confirmed cash, wallet accounting, Razorpay checkout and configured category commission are reflected separately from live provider rollout. The prior root instructions also described builds generating Prisma. The checked-in API build compiles and prepares dependencies, with generation and migrations separate.
- Earlier UI snapshots include glass, Outfit/green layouts and off-repo visual references. The current solid mobile implementation and source CSS govern exact values. The detailed design docs retain historical intent. No original off-repo screenshot or production theme was assumed.
- Some completed checkboxes in older feature plans leave device, database, or production acceptance outstanding. Unresolved settings and approvals remain open in TASKS. No cleanup, data migration, release, or application change was executed by this consolidation.
