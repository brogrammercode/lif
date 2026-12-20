# 1More verification report

## Admin Google redirect on all browsers · 2026-12-19

- **ID-02 · PASSED** — Admin `npm run build` and `npm run test:e2e -- admin.spec.ts --workers=2 --timeout=65000`. All 26 Chromium cases passed. Google fixtures use a cross-site top-level POST and strict session cookie, exercise denial and retry with popups blocked on desktop and mobile, restore a deep link after an expired session and reject an unverified success marker. The first full run caught eager destination storage on logout and a missing explicit-session epoch. The final run verified both corrections.
- **ID-02 · PASSED** — API `npm run build:compile` and `npm run test:unit`. All 277 tests passed, including Google callback host allowlist, double-submit CSRF, redirect response and session cookie checks.
- **ID-02 · NOT RUN** — Live Google OAuth sign-in on the hosted admin site. The browser tests mock Google and the admin API. Production requires the configured callback URI. [Google Identity Services](https://developers.google.com/identity/gsi/web/guides/display-button#redirect-mode)

## DIGIPIN map entry · 2026-12-19

- **MAP-DIGIPIN-01 · PASSED** — `npm run build:compile` then `npm run test:unit` in API v2. All 277 tests passed. DIGIPIN cases cover edge and sample coordinates, uppercase canonical output, legacy paste, rejected input, provider-free exact search and reverse lookup during a provider outage.
- **MAP-DIGIPIN-01 · PASSED** — `node --input-type=module -` against the built codec and the pinned India Post reference. Compared 4,099 grid coordinates and decoded centre results, including round trips. [Pinned reference](https://github.com/INDIAPOST-gov/digipin/blob/a15339e8fdea93b13ae0d7336e567c9ae6ceac8e/src/digipin.js)
- **MAP-DIGIPIN-01 · PASSED** — `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=65000` in admin. Two Chromium cases passed. The catalogue case validates code search, copy control and full-precision reverse coordinates, with the existing picker and catalogue workflows.
- **MAP-DIGIPIN-01 · PASSED** — `flutter analyze --no-pub` and `flutter test --no-pub test/features/rides/location_search_test.dart test/features/rides/catalogue_place_sheet_test.dart --reporter expanded` (11 cases). `flutter test --no-pub test/features/saved_places/shared_places_test.dart --name 'pasted maps pin|map explorer shows' --reporter expanded` passed both cases. DIGIPIN input preserves the decoded centre even when reverse lookup returns a nearby catalogue reference.
- **MAP-DIGIPIN-01 · PASSED** — `node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_digipin_test` in isolated PostGIS. Existing catalogue city checks, import and publication behavior passed. No schema change was needed.
- **MAP-DIGIPIN-01 · NOT RUN** — Hosted admin, Android/iOS device pilot and real trips after rollout. No push or deployment was requested.

## Place avatars and marker details · 2026-12-19

- **CITY-13 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=65000`. Two Chromium cases passed. The catalogue case checks the white stroke, category fallback, marker opens in both picker and explorer, exact coordinates, verified entrance details and confirmation.
- **CITY-13 · PASSED** — Flutter `flutter analyze --no-pub` and `flutter test --no-pub test/features/rides/catalogue_place_sheet_test.dart test/features/rides/location_search_test.dart --reporter expanded`. Ten focused tests passed, including avatar sprite pixels, browse details, pickup gate selection and the small-screen correction form. `flutter test --no-pub test/features/saved_places/shared_places_test.dart --name 'pasted maps pin|map explorer shows' --reporter expanded` passed both cases.
- **CITY-13 · NOT RUN** — Native Android/iOS MapLibre rendering and hosted admin acceptance. The Flutter tests cover the generated sprite and sheet widgets.

## Place CSV import and codes · 2026-12-18

- **CITY-12 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=65000`. Chromium covered shared upload, filled CSV download, malformed-header feedback, ten displayed rows out of twelve, duplicate status, reloadable preview and application.
- **CITY-12 · PASSED** — API `npm run build:compile` and `npm run test:unit`. All 275 tests passed.
- **CITY-12 · PASSED** — `node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_city12_test` against isolated PostGIS 16. Verified deterministic code backfill, duplicate and outside-city exclusion, code and ID matching, no-op import, stale version handling, applied preview retention and the existing publication workflow.
- **CITY-12 · PASSED** — `npm run prisma:validate`, direct `npm run prisma:deploy`, inspected `prisma migrate diff`, `npm run prisma:push` and `npm run prisma:generate`. The configured `lif_test` database accepted the additive migration. Sync reported no further schema changes. Read-only verification found one place, one unique code `L1` for Ladyluck, and zero missing codes. [Neon connection reference](https://neon.com/faqs)
- **CITY-12 · NOT RUN** — Hosted UI acceptance. Mobile UI is outside the import surface.

## Catalogue address display · 2026-12-18

- **CITY-11 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=60000`. Two Chromium cases passed. The catalogue check covers a circular white-bordered image, the full address and the 8 px button gap.
- **CITY-11 · PASSED** — API `npm run build:compile` and `npm run test:unit`. All 275 tests passed, including duplicate place-name handling, PIN formatting and partial legacy addresses.
- **CITY-11 · PASSED** — `node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_city11_test` against isolated PostGIS 16. Public search and viewport returned the same formatted address. A separate read-only check against the configured DB returned the same published Ladyluck address for search, details and reverse lookup.
- **CITY-11 · PASSED** — Flutter `flutter analyze --no-pub` and `flutter test --no-pub test/features/rides/catalogue_place_sheet_test.dart test/features/rides/location_search_test.dart --reporter expanded`. Eight focused tests passed.
- **CITY-11 · NOT RUN** — Hosted admin and physical-device UI verification. No database migration or address edit was needed.

## Dragged pin addresses · 2026-12-18

- **CITY-10 · PASSED** — API `npm run build:compile` and `npm run test:unit`. All 274 tests passed in the final run, including custom precedence, provider fallback, and exact coordinate retention.
- **CITY-10 · PASSED** — Isolated PostGIS 16 fixture, `CATALOGUE_SMOKE_EXPLAIN=1 node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_pin_radius_test` with the flag set in the environment. It matched an offset of about 44 m and rejected about 51 m. With 5,000 synthetic points, the reverse query used the GiST index and took 0.164 ms in `EXPLAIN ANALYZE`. This timing covers SQL only.
- **CITY-10 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=60000`. Two Chromium cases passed, including dragged-pin fallback rendering and the pin-mode request.
- **CITY-10 · PASSED** — Flutter `flutter analyze --no-pub`, `flutter test --no-pub test/features/rides/location_search_test.dart test/features/rides/catalogue_place_sheet_test.dart --reporter expanded` (eight cases), and `flutter test --no-pub test/features/saved_places/shared_places_test.dart --name 'pasted maps pin|map explorer shows' --reporter expanded` (two cases).
- **CITY-10 · PASSED** — Direct Nominatim reverse sample at a Bhagalpur pin returned HTTP 200 and a residential address. This was a provider sample.
- **CITY-10 · NOT RUN** — Signed-in hosted and physical-device acceptance. No schema change was needed.

## Map explorer and pin details · 2026-12-18

- **CITY-09 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=60000`. Two Chromium cases verified the reusable picker, dragged-address refresh, selected coordinates, read-only exploration and promotions coverage. The first pass caught a missing GeoNames accessible label in the updated row. The final run passed after restoring the label.
- **CITY-09 · PASSED** — API `npm run build:compile` and `npm run test:unit`. All 272 tests passed, including the route manifest and image alpha and border checks. PostgreSQL source remains parameterized. No schema change was needed.
- **CITY-09 · PASSED** — In an isolated PostGIS 16 fixture, ran `CATALOGUE_SMOKE_EXPLAIN=1 node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_map_read_test`. Published and draft visibility, exact coordinate retention, address fallback boundary, rollback and suppression passed. With 5,000 synthetic places, `EXPLAIN ANALYZE` measured search at 29.353 ms, nearby lookup at 0.077 ms, and a narrow viewport at 0.165 ms. The latter two used the GiST geometry index. Search improved from 42.565 ms in the preceding fixture run. These are local SQL timings and exclude API and network time.
- **CITY-09 · PASSED** — `flutter analyze --no-pub`, plus focused Flutter tests in `location_search_test.dart`, `catalogue_place_sheet_test.dart`, and `rider_booking_controller_test.dart` (nine tests). `flutter test --no-pub test/features/saved_places/shared_places_test.dart --name 'pasted maps pin|map explorer shows' --reporter expanded` passed two cases for exact pin details and read-only mobile browsing.
- **CITY-09 · NOT RUN** — Hosted map acceptance and physical-device MapLibre rendering. This change is in the local workspace. No rollout or shared database migration was performed.

## Catalogue logo publication · 2026-12-18

- **CITY-08 · PASSED** — Scoped read-only checks with `node --env-file=.env --input-type=module -` found the logo on the approved Ladyluck draft and absent from the active Bhagalpur snapshot. The uploaded WebP returned HTTP 200. An audited maintenance transaction published the sole approved place into release `1797598107899`, after verifying its pin differed by less than one centimetre and other place details were unchanged. The exact search query and zoom-4 viewport returned the logo after commit.
- **CITY-08 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts --workers=1 --timeout=60000`. Chromium verified the pending-logo notice, the direct publish action on the catalogue row, and the live status after confirmation.
- **CITY-08 · PASSED** — API `npm run build:compile`, `npm run test:unit` (272 tests), and `node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_release_ui_test` in an isolated PostGIS 16 fixture. The SQL smoke verified publication status and logo tracking through review, publication, editing and rollback. The fixture rolled back and the temporary container stopped.
- **CITY-08 · PASSED** — Read-only `node --env-file=.env --input-type=module -` using the rebuilt repository returned `LIVE`, no pending logo change, and the same logo from the Ladyluck search in the configured DB. The first probe overlapped the build and was repeated after compilation.
- **CITY-08 · NOT RUN** — Signed-in physical-device rendering. No schema change was needed.

## Catalogue icon presentation · 2026-12-18

- **CITY-07 · PASSED** — API `npm run build:compile` and `npm run test:unit`. All 272 tests passed. Pixel checks covered transparent padding around the full PNG and a transparent corner with an opaque centre on the circular photo.
- **CITY-07 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts --workers=1 --timeout=60000`. Chromium verified the map image sits above the coordinate dot, the same URL appears in the search result, and the hospital fallback appears in both views. The fixture used mocked catalogue and image responses.
- **CITY-07 · PASSED** — `flutter analyze --no-pub` and `flutter test --no-pub test/features/rides/catalogue_place_sheet_test.dart test/features/rides/location_search_test.dart --reporter expanded`. Six tests passed, including missing-image category fallback, the asset URL in the location sheet, and stable pickup selection.
- **CITY-07 · PASSED** — `node --env-file=.env --input-type=module -` read the active Bhagalpur place snapshot in a read-only transaction. `Ladyluck` has category `food` and no custom icon.
- **CITY-07 · NOT RUN** — Live upload and physical-device MapLibre marker rendering. No schema migration or Android patch is required for the source push.

## Bhagalpur catalogue release · 2026-12-18

- **CITY-06 · PASSED** — From `apps/api/v2`, ran inline `node --env-file=.env --input-type=module -` read-only checks of the configured database. The requested place was approved and source reuse was confirmed. Bhagalpur had one draft, no suppression and no active release. The runtime SQL query for `Ladyluck` returned zero results before publication.
- **CITY-06 · PASSED** — Ran a scoped catalogue maintenance transaction with `node --env-file=.env --input-type=module -`. Under the city lock, verified there was exactly one eligible draft and no earlier release, snapshotted the approved place, activated release `1797593884515` and appended the release audit without attributing it to an application user. A post-commit call to the exact runtime SQL returned the requested place. No schema or application code changes were needed.
- **CITY-06 · PASSED** — Ran the compiled `GeocodeController.search` via `node --env-file=.env --input-type=module -` with read-only access to the configured DB. Exact-case suggestions returned the published `Ladyluck` result for simulated admin, rider and driver request contexts.
- **CITY-06 · NOT RUN** — Signed-in search from the hosted UI or a physical device.

## Catalogue search and markers · 2026-12-18

- **CITY-05 · PASSED** — API `npm run build:compile` and `npm run test:unit`. All 271 tests passed. Coverage includes the signed-in mixed search response, preservation of catalogue references when the provider fails, route-specific upload validation, and transparent 64 px WebP conversion. The build retained the PostgreSQL-only runtime check.
- **CITY-05 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=60000`. Two Chromium cases passed. Catalogue coverage verified the low-zoom marker before search, a zoom-out, published and ordinary suggestions in the same picker, and the uploaded image in the draft request. Tiles and API responses used fixtures.
- **CITY-05 · PASSED** — API `node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_city_icons_test` against an isolated loopback PostGIS 16 fixture. Verified reordered location terms, unpublished draft isolation, exact marker coordinates at zoom 1, viewport scoping, icon removal after publication and restoration on rollback. Upload used a fixture. Database work was rolled back and the container was stopped.
- **CITY-05 · PASSED** — Flutter `flutter analyze --no-pub` and `flutter test --no-pub test/features/rides/catalogue_place_sheet_test.dart test/features/rides/location_search_test.dart test/features/rides/rider_booking_controller_test.dart --reporter expanded`. All seven focused tests passed, covering the search delay, location selection and booking references.
- **CITY-05 · NOT RUN** — Live Cloudinary upload, hosted API and native MapLibre rendering on a physical device. Icons use the existing place JSON, so no shared database migration is required.

## Location search fallback · 2026-12-17

- **MAP-DATA-02 · PASSED** — API `npm run build` copied the GeoNames snapshot alongside the compiled lookup. A direct call through the compiled module returned `Barari, Bhagalpur, Bihar, India`. `npm run test:unit` passed 270 cases, including real bundled coordinates with the provider offline and a signed-in prefix search over HTTP.
- **MAP-DATA-02 · PASSED** — Admin `npm run type-check` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts --workers=1 --timeout=60000` passed. Chromium exercised automatic results, GeoNames credit and selecting the returned coordinate.
- **MAP-DATA-02 · PASSED** — `flutter analyze --no-pub` and `flutter test --no-pub --reporter expanded test/features/rides/location_search_test.dart` passed, including the one-second idle delay.
- **MAP-DATA-02 · NOT RUN** — Hosted Vercel and physical device checks. The snapshot covers named places and selected landmarks. General street-level autocomplete still depends on a suitable provider or published 1More data.

## Published map data · 2026-12-17

- **MAP-DATA-01 · PASSED** — Consolidated provider URLs under `config.geocode` in the common API config. API `npm run build` and `node --import tsx --import ./src/tests/setup.ts --test ./src/tests/config.test.ts ./src/tests/geocode.test.ts` passed all 23 focused cases.
- **MAP-DATA-01 · PASSED** — Moved geocoding and routing URLs to source config. API `npm run build` and `npm run test:unit` passed all 268 cases. The geocode test confirms the static submitted-search URL, and coverage retains 403 cooldown, fallback and public-autocomplete protections. Checked that current runtime and environment examples contain no legacy provider URL keys.
- **MAP-DATA-01 · PASSED** — API `npm run build` and `npm run test:unit` passed, 268 tests. Coverage included catalogue-first results and booking references, anonymous compatibility, avoiding public autocomplete, upstream 403 cooldown, configured fallback and the route manifest.
- **MAP-DATA-01 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts driver-account.spec.ts --workers=1 --timeout=60000` passed. Chromium checked search without Enter, a refreshed published label in an open map, the narrow picker, and account views at desktop and mobile widths. Network responses and tiles were mocked.
- **MAP-DATA-01 · PASSED** — Flutter `flutter analyze --no-pub` was clean. `flutter test --no-pub --reporter expanded test/features/rides/location_search_test.dart test/features/rides/catalogue_place_sheet_test.dart` passed five cases. `flutter test --no-pub --reporter expanded test/features/rides/phase_c_test.dart --plain-name "editing a saved address invalidates its old coordinates and waits one second"` passed the saved-address regression case.
- **MAP-DATA-01 · PASSED** — Continuation audit reran all 268 API unit tests, four admin Chromium cases and five focused Flutter cases. Ran `node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_map_data_test` against an isolated `postgis/postgis:16-3.5` container. Confirmed unpublished drafts stay hidden, a newly published edit replaces the old label, search returns the matching place and release IDs, gate selection validates the release, rollback restores the earlier release, and suppression removes the place from both search and the viewport. The smoke rolls back its fixtures.
- **MAP-DATA-01 · NOT RUN** — Hosted Vercel, a configured live autocomplete provider, production map datasets and physical devices. No shared database changes or deployment were made.

## Catalogue source selection · 2026-12-17

- **CITY-04 · PASSED** — Admin `npm run build` and `npm run test:e2e -- city-catalogue.spec.ts --workers=1 --timeout=60000`. Chromium selected a source in the phone-width editor and verified the draft submitted with the optional fields blank. Vite emitted its existing chunk-size notice.
- **CITY-04 · PASSED** — API `npm run build:compile` and `npm run test:unit`. PostgreSQL-only runtime check passed and all 270 unit tests passed. A `node --input-type=module -` check against the compiled edit DTO preserved a historical source and explicit credit, accepted omitted metadata, defaulted OpenStreetMap credit and rejected an empty source name. The first inline check hit PowerShell's encoding of the copyright character. The repeat used a Unicode escape and passed.
- **CITY-04 · PASSED** — API `node --import ./dist-tests/src/tests/setup.js scripts/smoke-city-catalogue.mjs lif_city_source_test` against an isolated loopback PostGIS 16 fixture. A source-only draft saved and could not be approved without reuse confirmation. The source-only CSV batch staged and created a draft. An approved GeoNames draft published with default credit. The test rolled back and the temporary container stopped.
- **CITY-04 · NOT RUN** — Hosted admin and API checks. The change uses the existing catalogue JSON fields and requires no schema update.

## Admin map picker · 2026-12-17

- **MAP-ADMIN-01 · PASSED** — Compact UI pass: `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts driver-account.spec.ts --workers=1 --timeout=45000` passed all four Chromium cases. Narrow catalogue coverage checks the preview height, search alignment, square zoom controls and visible Confirm action. The first run caught clipping in the place editor's scroll grid. Removing clipping from the outer field and keeping it on the basemap resolved it.
- **MAP-ADMIN-01 · PASSED** — In `apps/admin/v1`, `npm run build` passed with Vite's chunk-size notice. The source audit found no remaining manual latitude or longitude form fields. `git diff --check` was clean.
- **MAP-ADMIN-01 · PASSED** — Ran `npm run test:e2e -- city-catalogue.spec.ts promotional-offers.spec.ts driver-account.spec.ts --workers=1 --timeout=60000`. Catalogue passed search, nested Escape, drag and keyboard placement, place and gate coordinates and publication. Promotions passed banner coverage search and edit payloads and the existing coupon flow. Both account cases passed the new viewer checks but initially failed a stale expected navigation list that omitted Wallet Ledger. After correcting the fixture expectation, `npm run test:e2e -- driver-account.spec.ts --workers=1 --timeout=60000` passed at 390px and 1440px. An earlier two-worker attempt timed out during browser setup.
- **MAP-ADMIN-01 · NOT RUN** — Hosted admin with live basemap and geocoder. Chromium used mocked tiles and API responses. Admin sign-in location uses the same viewer and was inspected in source.

## City boundary paste · 2026-12-17

- **CITY-03 · PASSED** — Ran `npm run type-check` and `npm run test:e2e -- city-catalogue.spec.ts` in admin v1. Chromium verified the inline error for a two-feature export and the normalized Polygon in the POST body for a single-feature export. The POST used a mocked API.
- **CITY-03 · PASSED** — Ran `cityInput.safeParse` with the real Bhagalpur export using `node --input-type=module`. The API DTO rejected the wrapper and accepted the extracted polygon. A local segment check found zero non-adjacent intersections. Live PostGIS save was not run.

## Admin place setup runbook · 2026-12-17

- **CITY-02 · PASSED** — Downloaded the filtered Bhagalpur export with `Invoke-WebRequest -UseBasicParsing -Uri $uri -OutFile $file -TimeoutSec 20` using the runbook URL, then ran the documented extraction with stdout as the output. Verified one Polygon, one closed ring and 1,405 longitude/latitude positions within the API input limits. The clipboard, QGIS outline review and live admin save were not run.
- **CITY-02 · PASSED** — Executed the documented PowerShell extraction against a synthetic one-feature GeoJSON export. It preserved the Polygon and longitude/latitude order. QGIS and live city creation were outside this documentation check.
- **CITY-02 · PASSED** — Checked the documented workflow against the admin editor and catalogue API source. Ran a `node --input-type=module` check for the sample GeoJSON, local links, heading anchors, and tracking references. `git diff --check` passed. The runbook check covers documentation. Live place publication and rider/driver acceptance remain open.

Status words are `PASSED`, `FAILED`, `NOT RUN` and `BLOCKED`. Record the task, date, working directory, exact command, result and scope. A compilation, mock contract, isolated database, physical device and production check each prove different things.

## Available commands

| Area / working directory | Routine checks | Integration or special checks |
| --- | --- | --- |
| `apps/api/v2` | `npm run build:compile`, `npm run type-check`, `npm run format:check`, `npm run check:postgres-runtime`, `npm run test:unit`. Build and unit tests run sequentially because both prepare the vendor dependency file. | `npm run test:integration`, `npm run test:identity`, guarded SQL pilot and scoped smoke scripts. `npm run prisma:validate` is schema validation. Use isolated approved DB setup before integration flags. `prisma:generate` is separate. See [API README](apps/api/v2/README.md#checks). |
| `apps/admin/v1` | `npm run build` (TypeScript and Vite), `npm run type-check`, `npm run format:check`. | `npm run test:e2e -- tests/<feature>.spec.ts` or the full mocked Chromium suite. [Playwright config](apps/admin/v1/playwright.config.ts) uses port 5173. Verify keyboard actions, reflow, errors, retry and working back navigation. |
| `apps/user/v1` | `flutter analyze`, `flutter test test/<target>`. Use `dart format --output=none --set-exit-if-changed <paths>` on the intended files. Run `flutter pub get` after dependency changes. | Targeted native diagnostics for native issues. Test real devices for both modes, keyboard/insets, GPS/MapLibre, scanner, camera, payment/provider flows and installed build behavior. APK generation belongs to authorized release work. See [mobile README](apps/user/v1/README.md). |
| Repo root | `git diff --check`, `git status --short --branch`, verify local links and intended changes. | For permission/session/payment changes exercise denial, revocation, stale and duplicate paths. Repository suite structure and lockfiles are the authoritative command inventory. |

API SQL tests require the correct opt-in (`LIF_RUN_SQL_PILOT` or `LIF_RUN_DB_TESTS`) and a verified test target as documented by the test. Some fixtures perform writes and cleanup. Never exercise live user mutations to check code. For constraints/jobs, test isolated retries and idempotency. For performance, compare cold and warm latencies, SQL plans, pool time and pagination with the same workload after scope approval. Historical measurements in the [loading investigation](context/LOADING_PERFORMANCE_AUDIT_AND_PLAN.md) are not a fresh baseline.

The Node packages expose no standalone lint script. TypeScript, Prettier, the runtime-import guard, auth/ownership tests and Flutter's analyzer cover the configured local static checks. This report does not attest to a live security audit.

## Initialization baseline · 2026-12-14

Code checkpoint `7263817`. Local toolchain Node 24.22.1, npm 11.19.1, Flutter 3.47.7 and Dart 3.13.5. No production API requests, database writes, provider actions or release commands are part of the baseline.

| Task | Area | Command or procedure | Status | Scope / limitation |
| --- | --- | --- | --- | --- |
| ENG-01 | Repo | `git status --short --branch`, `git log -14 --oneline`, `git worktree list`, tracked-file/config/source inventory | PASSED | Initially clean `main`, one worktree. Manifests, current implementation and historical discrepancies reflected in canonical docs. |
| ENG-02 | Canonical workflow | Link, anchor and task-reference validator via `node --input-type=module`, plus `git -c core.safecrlf=false diff --check` and `git status --short --branch` | PASSED | Seven canonical documents with six links from AGENTS, 215 relative links/anchors, 12 requirements, 19 task IDs and dependency references. Verified Markdown-only changes and zero removals. |
| API-01 | API | `npm run build:compile`, `npm run type-check`, `npm run format:check` | PASSED | Build also ran the PostgreSQL runtime import check. |
| API-01 | API | `npm run test:unit`, `npm run prisma:validate` | PASSED | 265 passed, none failed or skipped. Prisma validated the schema without deploying it. |
| UI-01 | Admin | `npm run build`, `npm run type-check`, `npm run format:check` | PASSED | Vite reports a main bundle chunk larger than 500 kB after minification. |
| UI-01, CITY-01 | Admin | `npm run test:e2e -- --workers=2` | FAILED | 73 passed and 10 failed on unchanged application source. The city catalogue approval/publication and narrow dialog case passed. |
| UI-01 | Admin rendered layout | Local Vite on 5174 with `node --input-type=module` Playwright fixture probe. All API routes stubbed and other origins blocked. | PASSED | Inspected 1360×820 catalogue and 390×650 editor captures. Header 76px, tabs 44px, workspace rails 88px and 260px. Narrow dialog rendered at 352px with 12px corners, scrollable form and visible Save/Cancel. External font rendering was outside the probe. An earlier diagnostic assumed the dialog would be exactly 366px, and one repeat timed out on page load. The final check used viewport bounds and the actual interaction requirements. |
| UI-01 | Mobile | `flutter analyze --no-pub` | PASSED | No analyzer issues. |
| UI-01 | Mobile | `flutter test --no-pub --reporter expanded` | FAILED | 175 passed and 69 failed on unchanged application source. Flutter widget/mock tests only. |
| CITY-01 | Mobile | `flutter test --no-pub test/features/rides/catalogue_place_sheet_test.dart test/features/rides/location_search_test.dart test/features/rides/rider_booking_controller_test.dart --reporter expanded` | PASSED | Six focused tests for gate selection, location input and booking recovery. |
| API-02, CITY-02 | PostgreSQL | `npm run test:integration`, `npm run test:identity`, hosted city acceptance or migration/sync | NOT RUN | No dedicated database approved for fresh DB-backed validation in this initialization. |
| OPS-01, PAYOUT-01, SUPPORT-01 | Hosting / integrations | Real Google, Cloudflare, payment and SMTP, payout transfer, cron dispatch, release/devices | NOT RUN | Requires separate authorization and environments. No provider or database secrets read for publishing. |

## Baseline failures and historical evidence

- **Current admin baseline.** Failures occurred in activity filters/refresh, stale edit recovery, old driver-account redirects at two widths, loading skeleton queries, partner review viewport/recovery and pending directory navigation. Observed locator/visibility/text expectations and page timeout. Root causes remain unverified.
- **Current mobile baseline.** Failures span auth and legacy visual assertions, driver operations/vehicles, partner onboarding, ride UI and payment, saved places and settings. Observed legacy glass expectations, overflow, missing finder targets, and `pumpAndSettle` timeouts. These results were from the preexisting application and test code. Diagnosis/fixes were outside this documentation task.

- **CITY-01** · The [catalogue verification record](context/CITY_PLACES_AND_PICKUP_POINTS_ARCHITECTURE.md#verification) records a prior PostgreSQL smoke with rollback, 265 API tests, admin Chromium review/publication and scoped Flutter tests. Test database migration and production publication were distinct. The latest UI check in that session covered a phone-width editor and mobile keyboard/text scaling.
- **PLACE-01** · Six Saved Places widget failures were reproduced on a clean pre-catalogue baseline. Treat failures as historical until reproduced on the current source. Earlier wallet and admin records also mention differing test outcomes across scopes.
- **RIDE-01 / PART-01 / OPS-01** · [Phase audit](context/PHASE_ABCD_AUDIT.md), [partner delivery](context/PARTNER_ONBOARDING_IMPLEMENTATION.md) and [Android release evidence](context/ANDROID_RELEASE_0_1_5_BUILD5.md) document their original checks and outstanding hardware acceptance. Older release evidence does not prove the currently installed build.

## UI verification scope

Use the [admin design](ARCHITECTURE.md#admin-design-system) and [mobile design](ARCHITECTURE.md#flutter-design-system) sections. Browser tests validate layout and interactions through fixtures. Flutter widget tests cover representative structures, scaling and input constraints. No committed screenshot-golden suite was found in the initial test inventory. For significant changes check narrow/desktop widths, focus and action states, loading/empty/error transitions, preserved inputs, text scale and safe areas. A physical MapLibre view and camera/checkout integration still require hardware.

## Brand, mobile media and notifications · 2026-12-20

- **NOTIFY-01 · PASSED** — Admin `npm run build`. Vite reported an existing bundle-size warning. Final targeted `flutter analyze --no-pub` passed for eight changed files across authentication, notifications, tracking, the ride panel and the login widget test.
- **NOTIFY-01 · PASSED** — FFmpeg inspected the packaged 3.00-second 1080 × 1920 splash and 13.70-second 720 × 1280 login clips. Both contain one video stream and zero audio streams. The Lottie JSON and Android/iOS sound resources are bundled.
- **NOTIFY-02 · PASSED** — API `npm run build` and `npm run test:unit` (277 passed). The first unit pass caught the missing readable audit label for the device route. Added the label and reran the suite successfully.
- **NOTIFY-02 · PASSED** — `npm run prisma:validate` and isolated PGlite verification of historical compatible SQL migrations plus the notification migration. Fixture checks covered rider/driver ownership, same-state replay, ride request/assignment/arrival/start/completion/cancellation, payment, profile completion, unrelated devices, expired/stale claim conditions and claim replay. City/PostGIS-only migrations were excluded from the isolated fixture.
- **NOTIFY-02 · PASSED** — Verified the configured `lif_test` target and used its direct connection for `prisma migrate deploy`. Migration `202612200001_notification_delivery` applied. The Prisma schema mirror was then aligned to the existing foreign-key actions. The schema diff was empty. Safe direct `prisma db push --skip-generate` confirmed schema sync, `prisma generate` succeeded, and a read-only check found the queue, eight event triggers and the migration audit row.
- **NOTIFY-01 · PASSED** — `flutter build apk --debug --no-pub` built the unsigned-for-release debug APK. Existing tooling emitted forward-compatibility warnings.
- **NOTIFY-01 · PASSED** — 18 targeted Flutter tests for login, exit/session restoration, trip panels and driver tracking. The first run exposed a narrow, large-text login overflow and an obsolete expectation for glass widgets. Constrained the button label and updated the test to use the actual video login.
- **NOTIFY-01 · PASSED** — Inspected the debug APK for both videos, the Lottie file and five Android sounds. Checked the five iOS CAF headers, build resource references and APNs entitlement XML locally.
- **NOTIFY-03 · NOT RUN** — Real Firebase/APNs send, physical Android/iOS sound playback, signed release verification and live admin visual acceptance. A device was not connected. Native playback remains subject to OS permission and user settings.

### Notification follow-up and Android release

- **NOTIFY-03 · PASSED** — API `npm run prisma:validate`, `npm run build` and `npm run test:unit` (277 passing). The new routes are covered by the route and audit manifests.
- **NOTIFY-03 · PASSED** — Isolated PostgreSQL fixtures confirmed promotional opt-in queueing, account-scoped route alerts, review notifications and reminder replay protection.
- **NOTIFY-03 · PASSED** — Applied migration `202612200002_notification_preferences` to verified `lif_test`. Live-to-schema diff was empty, safe schema sync reported up to date, and the Prisma client generated successfully.
- **NOTIFY-03 · PASSED** — `flutter analyze --no-pub lib/features/notifications/pages/notifications_page.dart`.
- **NOTIFY-03 · NOT RUN** — Production provider delivery, APNs, installed Android and iOS behavior. The sender and physical devices are external rollout gates.
- **NOTIFY-03 · PASSED** — Admin `npm run build` verified the new Support → Configure → Notifications dashboard. Existing bundle-size warning remains.
- **NOTIFY-03 · PASSED** — Android release artifact `1More_20_dec.apk`. Android tooling verified the package, version name `0.1.32`, version code `32` and APK signature. The first attempt was stopped under severe memory pressure. The successful local build used a session-only Gradle heap limit.
