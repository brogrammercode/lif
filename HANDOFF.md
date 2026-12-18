# Session handoff

## Current checkpoint

- **Latest work:** CITY-05. Shared geocode search combines published places and ordinary results. The admin editor can upload a custom icon and the shared admin and Flutter map layers draw it across zoom levels. [Local API, Chromium, Flutter and isolated PostGIS verification](TEST_REPORT.md#catalogue-search-and-markers--2026-12-18) passed. Changes are in the root worktree on `main`, based on `ada00e6`. No shared schema migration or deployment was performed. Hosted and physical-device acceptance can use an approved pilot place with an uploaded icon.

- **Latest checkpoint:** CITY-04 adds the shared source dropdown and optional source metadata for place drafts and CSV imports. Local verification is recorded in [TEST_REPORT.md](TEST_REPORT.md#catalogue-source-selection--2026-12-17). The change requires no database migration. Hosted acceptance remains separate from the requested push to `main`.

- **Prior implementation:** MAP-DATA-02. The shared search checks the published catalogue and then bundled GeoNames India data before any provider fallback. Packaged data returned Barari and signed-in HTTP, admin and Flutter checks passed. Commit `2b1a846`. See [verification](TEST_REPORT.md#location-search-fallback--2026-12-17).

- **Prior task:** MAP-DATA-01. Active catalogue releases feed shared search and map viewports. Local suites and isolated PostGIS checks passed. Geocoding and routing URLs live in the [common API config](apps/api/v2/src/core/config.ts). General-address autocomplete beyond the catalogue needs an approved provider there. Commit `baaad82`. See [verification](TEST_REPORT.md#published-map-data--2026-12-17).

- **Latest task:** MAP-ADMIN-01. The compact preview, aligned controls and narrow picker passed local Chromium checks. The [map inventory](ARCHITECTURE.md#admin-map-configuration-and-use) records configuration and read surfaces. Hosted browser and live provider checks remain open if the feature is released.
- **Objective:** Centralized documentation and local baseline are ready for the next authorized change.
- **Milestone / tasks:** ENG-01/02/03 are closed. The user retained all four proposed cleanup candidates with historical notices. No implementation tasks are in progress for this session.
- **Baseline:** Initially clean `main` tracking `origin/main` at `7263817` (`manual map`), one worktree at the repo root. No shared data, deployment or release action in this initialization. Refresh Git state on resume.
- **Relevant changes:** Root `AGENTS.md`, `ARCHITECTURE.md`, `MASTER_PLAN.md`, `TASKS.md`, `PROGRESS.md`, `HANDOFF.md`, `TEST_REPORT.md`. Historical cross-references and migration dispositions are in [PROGRESS.md](PROGRESS.md#documentation-migration-inventory).
- **Last verified checkpoint:** CITY-03 accepts a single-feature GeoJSON export in the admin editor. Local admin types, focused Chromium and the live Bhagalpur export against the compiled API DTO passed. The editor and test changes are local. See [TEST_REPORT.md](TEST_REPORT.md) for this check and the repository baselines.
- **Open operational gates:** CITY-02 awaits boundary/data ownership, PAYOUT-01 remains deferred pending account and authorization, and live provider/device verification has separate task rows. Do not start feature work as part of this initialization.

## Resume from here

1. Read [AGENTS.md](AGENTS.md), identify the new objective and check status, branch/worktrees and relevant diffs. Preserve still-uncommitted documentation and any other valid work.
2. Consult the relevant [TASKS.md](TASKS.md) row, requirement and source. Carry the recorded test baseline when evaluating regressions. Scope failure diagnosis separately if requested.
3. The next accepted product milestone is CITY-02 once the city owner, approved boundary and source dataset are supplied. The [admin place setup runbook](context/ADMIN_CITY_PLACE_SETUP.md) includes a tested Bhagalpur municipal GeoJSON download, city creation, manual entry, publication and the rider/driver acceptance check.
