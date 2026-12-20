# Session handoff

## Current checkpoint

- **NOTIFY-03:** API build and 277 tests passed, Flutter preference analysis passed, admin delivery dashboard builds, and both migrations are applied with zero diff on `lif_test`. Android `0.1.32+32` produced the signed [release APK](apps/user/v1/build/app/outputs/flutter-apk/1More_20_dec.apk). Chrome's ChatGPT extension needs **Allow access to file URLs** before the upload can start. Once enabled, verify the file in the user's APKs folder, then send the authorized messages to the WhatsApp group and Utpal Personal and the confirmation email with cropped screenshots. Both chats and the Gmail session were located. Live provider tests and workflows listed as planned in the [feature plan](context/BRAND_MEDIA_AND_NOTIFICATIONS_PLAN.md) remain open.

- **NOTIFY-01 and NOTIFY-02.** Supplied brand, videos, animation and native sounds are wired across admin and Flutter. The API adds a recipient-scoped inbox/outbox, matching ride/payment events and one recovery method under the existing cron. See the [phase plan](context/BRAND_MEDIA_AND_NOTIFICATIONS_PLAN.md). Check the [verification report](TEST_REPORT.md) before resuming. The migration and safe schema sync ran on configured `lif_test`. The next rollout checkpoint is Firebase sender setup and physical Android/iOS acceptance before promoting the API and native builds. Campaign preferences remain pending.

- **Latest checkpoint:** ID-02 moves desktop admin Google sign-in to the existing redirect callback used by mobile browsers. A successful return permits server cookie verification even after a previous expired-session marker. The browser restores the requested workspace page. Browser fixtures and API tests passed. Live Google acceptance remains open. [Evidence](TEST_REPORT.md#admin-google-redirect-on-all-browsers--2026-12-19)

- **Previous checkpoint:** MAP-DIGIPIN-01 adds India Post DIGIPIN entry, derived pin codes and copy controls to the shared API, admin map and Flutter rider and saved-place flows. Local tests passed. The code is on `main` in `ce0b279`. A hosted and native-device pilot follows an authorized release. Driver trip display, sharing links and CSV support are separate follow-up items. [Architecture](context/DIGIPIN_ARCHITECTURE.md), [evidence](TEST_REPORT.md#digipin-map-entry--2026-12-19)

- **Latest checkpoint:** CITY-13 adds the shared circular avatar and category badge in admin and mobile. The Flutter painter also renders MapLibre sprites. Marker details use the published-place endpoint, with browse and selection actions appropriate to the map. Hosted admin and native-device acceptance remain open. [Evidence](TEST_REPORT.md#place-avatars-and-marker-details--2026-12-19)

- **Latest checkpoint:** CITY-12 added the shared uploader, filled sample download and reloadable import preview. Duplicate, invalid and stale rows are skipped. Explicit code and ID updates keep the same place identity. Backfill and schema sync ran against configured `lif_test`, with Ladyluck verified as `L1`. Hosted UI acceptance remains open. [Evidence](TEST_REPORT.md#place-csv-import-and-codes--2026-12-18)

- **Latest checkpoint:** CITY-11 passed Chromium, API, PostGIS and Flutter checks. The push scope includes CITY-10 because it updates the same shared picker and geocode contract. Ladyluck's published address renders as `Ladyluck Barari, Bhagalpur` with the available fields. Use Add/Edit place, review and publication to update the address when complete source data is available. [Evidence](TEST_REPORT.md#catalogue-address-display--2026-12-18)

- **Prior checkpoint:** CITY-10 passed local checks for the 50 m published-place radius, OSM precedence outside it, and locality or coordinate display during an outage. Existing coordinates remain the selected point. After rollout, verify a drag within 50 m of a published place and a drag beyond the radius in both clients. [Evidence](TEST_REPORT.md#dragged-pin-addresses--2026-12-18)

- **Prior work:** CITY-09 adds the shared map explorer, vehicle-style result typography, selected pin details, full-bleed photo framing and bounded catalogue SQL. [Admin, API, Flutter and isolated PostGIS checks](TEST_REPORT.md#map-explorer-and-pin-details--2026-12-18) passed.

- **Latest work:** CITY-08. Published Ladyluck's approved WebP logo in Bhagalpur release `1797598107899`. Search and the zoom-4 viewport returned the live asset after commit. The catalogue now displays publication and logo-pending states with a direct publish action. [Configured DB, API, Chromium and isolated PostGIS checks](TEST_REPORT.md#catalogue-logo-publication--2026-12-18) passed. Signed-in device rendering remains open.

- **Latest work:** CITY-07 reuses the published image above the map pin and in search, with category glyphs as fallback. New uploads apply crop rules at ingestion. Previously published image URLs retain their existing appearance until replaced and republished. [API, Chromium and Flutter verification](TEST_REPORT.md#catalogue-icon-presentation--2026-12-18) passed. Hosted and native device acceptance remain open.

- **Latest work:** CITY-06. Bhagalpur's first catalogue release contains its sole approved place. The exact `Ladyluck` query returned it after commit in the configured API database. Signed-in UI acceptance is pending. The workspace changes for this operation are documentation only. [Release verification](TEST_REPORT.md#bhagalpur-catalogue-release--2026-12-18)

- **Prior work:** CITY-05 shipped to `main` in `ed1cd76`. Shared geocode search combines published places and ordinary results. The admin editor uploads custom icons and the shared map layers draw them across zoom levels. [Local API, Chromium, Flutter and isolated PostGIS verification](TEST_REPORT.md#catalogue-search-and-markers--2026-12-18) passed. Native marker acceptance remains open.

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
