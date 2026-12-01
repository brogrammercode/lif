# Streak and promotional offers

## Scheduled standings and checkout coupons

### Leaderboard archives and admin workspace

- [x] Add **App / Leaderboard / Weekly, Monthly, Yearly** with rider and driver lists, podiums and saved period selectors. Weekly retains one rolling seven-day publication. Monthly and yearly retain calendar snapshots using India time.
- [x] Backfill saved months and years from recorded completed rides on the first refresh. The job publishes active periods daily and closes prior periods after the boundary. A missed daily run closes every affected period when the job next succeeds.
- [x] Store display names and avatars alongside the ranks at publication. On mobile, the regular session guard validates the caller and supplies the role. The standings query reads the published tables only. Build ranking rows as they scroll into view and reuse recently loaded tabs for one minute within the page.
- [x] Apply `202612010003_leaderboard_archives` to `lif_test.public`, verify Prisma schema sync and publish the initial archives. The test database contains three monthly windows, one yearly window and a published weekly window with zero eligible standings.
- [x] Verify with 259 API tests, an isolated PostgreSQL archive and query-plan check, admin build and browser tests, and 14 mobile engagement and demo tests.
- [x] Resolve the admin board's active or archived window in a single indexed period lookup. Keep the raw standings read bounded to one page. Persist the verified admin read audit in one statement from the response-finish handler, so the page waits on session validation and standings only.
- [x] Measure the configured test database. PostgreSQL executed each probed standings statement in about 0.1 ms. The probe observed 278–577 ms wall time per query and about 3 seconds to establish a new connection. The HTTP regression verifies that the standings response leaves before the audit write completes.

- [x] Build and atomically publish rider and driver standings from the existing 05:00 IST cron dispatcher. Read precomputed rankings and lifetime standings statistics from the snapshot.
- [x] Move the rider location control above Saved Places. Use cover-fit previews in the admin banner grid.
- [x] Reuse the admin Users search for selected and excluded audiences with account identity and role.
- [x] Add a Coupon workspace using the same cards, editor and uploads. Add role, expiry, total and per-account limits, and percentage or fixed discount.
- [x] Configure a unique coupon code in admin; return it in checkout offers, prefill the payment code field, and allow manual code entry/apply. Validate eligibility and reserve the matching code through the existing PostgreSQL ride/payment lock. Existing coupon campaigns receive deterministic codes during migration.
- [x] Use the same active account lookup for home and standings. Driver accounts read the driver board. Other active accounts can read the rider board, including staff accounts that open Rider Home. Staff retain their stored roles and current ranking eligibility.
- [x] Apply the mobile 20 px page inset to the standings panel and use the same solid tile padding for rankings and their loading placeholders.
- [ ] Run the rider/driver/admin leaderboard regression against the isolated `lif_migration_test` database. This integration suite explicitly skips unless `LIF_RUN_SQL_PILOT=1` and the configured database is that local fixture; it was not run here.
- [x] Show eligible coupon banners above payment methods. Allow the rider or assigned driver to apply or remove a coupon before collection starts. Match coverage to the booked pickup and keep the original fare for history.
- [x] Apply the same discounted payable amount to Cash, Wallet, Razorpay UPI and legacy cash checkout. Reserve usage under the existing ride payment lock. Payable amounts retain the ₹1 minimum supported by Razorpay. A reservation is honored after campaign expiry. Expiry stops new applications.
- [x] Verify scheduled reads, audiences, coupon restrictions, concurrent usage and settlement. API compile, 259 unit tests, isolated PostgreSQL integration, admin build and browser checks, and 14 mobile tests passed. Razorpay order amount was verified with a mock provider.
- [x] Apply migration `202612010002_scheduled_leaderboards_and_coupons` over the direct connection to `lif_test.public`. Prisma push confirmed schema sync, client generation passed and the first refresh published four snapshot rows.

### Checkout consistency audit

- [x] Use the discounted amount in rider and driver payment headers and the server order amount during Razorpay checkout. Receipts and rider history retain the original fare, coupon discount and collected amount separately.
- [x] Refresh the coupon when the other participant changes it, even when the replacement has the same payable amount. Refresh after a rejected selection so the checkout can recover from an expired, exhausted or newly locked offer.
- [x] Debit Wallet and record collection atomically. An insufficient balance leaves the coupon editable while payment is still unselected. Preserve the saved expiry exactly when editing other coupon settings.
- [x] Recheck the cron snapshot and Cash, Wallet and mock Razorpay paths in isolated PostgreSQL. API unit tests, the admin editor browser test and rider/driver demo tests passed.
- [x] Add API validation and coverage for manual coupon-code selection, and add rider/driver checkout UI for toggling, prefilled codes and manual entry.
- [x] Apply migration `202612010004_coupon_codes` to `lif_test`, sync the Prisma schema and regenerate Prisma Client.

## Phase 1 · Contracts and data

- [x] Locate completed-ride, home map, admin catalog, audit and media entry points.
- [x] Use recorded ride completion timestamps in Asia/Kolkata. A day counts once per role. Current streak can end today or yesterday and resets after a full missed day.
- [x] Rank each role by its longest consecutive run inside the selected period. Use shared ranks for equal runs and a stable secondary sort. Weekly includes today and the preceding six days. Monthly and yearly start on their calendar boundaries. Lifetime totals appear separately from period rank.
- [x] Store banner campaigns with title, enabled state, revision, audience, selected and excluded accounts, a list of HTTPS images, optional coverage circles and an allowed in-app destination. Blacklist always wins. Missing location excludes location-bound campaigns.

## Phase 2 · API and configuration

- [x] Add raw SQL reads for home engagement and bounded leaderboards. The daily snapshot job includes existing completed rides.
- [x] Add verified-admin campaign list, create, edit and disable. Validate audience, geography, media and routes on the API and audit changes atomically.
- [x] Build the Banner editor under App / User using the common catalog panel, responsive preview grid and compact dialog. Use the Partner Program file picker with local multi-image previews and upload on save. Preserve existing banner images when editing.

## Phase 3 · Mobile

- [x] Replace the rider and driver home notification/support shortcuts with a flame and current streak. Keep support and notifications reachable through Profile.
- [x] Build one solid leaderboard page with current streak, lifetime distance and rides, own period rank and role-specific standings.
- [x] Render a slim, swipeable campaign strip above the idle home sheet, hidden in ride and location-picking phases. Use account-scoped transport, real device coordinates and the configured route for each banner.
- [x] Apply the supplied leaderboard layout with period segments, calendar countdown, podium and standings. Personal metrics open from the header to keep the podium and standings adjacent.
- [x] Use the supplied support mascot throughout mobile support and chat. Keep named agents' own avatars.
- [x] Show both supplied sample banners in the rider and driver demos, preserving each banner's original aspect ratio and matching booking-panel insets. Make the streak action flat and move the location control above the booking area.
- [ ] Integrate a custom flame asset if supplied. The 48 px home control currently uses the built-in flame.

## Phase 4 · Verification

- [x] Cover calendar boundaries, repeat rides, role isolation, ties, blacklist precedence, geographic visibility, safe navigation and admin revisions.
- [x] API compile, format check and 259 unit tests passed. Isolated PostgreSQL integration passed. Admin production build, format check and browser offer editor test passed. Flutter analyzer and 14 engagement and rider/driver demo tests passed.
- [x] Applied migration `202612010001_streak_and_promotional_offers` to `lif_test.public` over the direct connection. Prisma push confirmed schema sync and client generation passed.
- [x] Follow-up checks verified the supplied demo banners at 390 px rider and 320 px driver widths, the redesigned leaderboard, 13 support tests, admin Banner editing and the leaderboard avatar response in isolated PostgreSQL.
- [x] Verified the white leaderboard body, desktop and narrow Banner dialog, local preview and save-only uploads, Partner Program PDF regression, and PostgreSQL visibility and upload-failure cleanup with a mock media provider. API build, 259 unit tests, admin build and formatting, and targeted Flutter analysis passed.
- [ ] Run a managed image upload against the deployed media provider.
- [ ] Verify the final supplied visuals and both home placements on devices.

## Operating details

- **Streaks.** Ride days use `rides.completed_at` and count completed trips only. Lifetime distance uses recorded distance, then estimated distance when the recorded value is absent. Older completed trips missing a completion time still count toward lifetime totals. Public standings show first name and last initial, and return 25 rows per page.
- **Offers.** Start from **App / User / Banner**. Choose image files, select the destination and enable **Show on home** when ready. New files upload on save through managed WebP conversion. Each banner supports eight images, with up to 3 MB of new files per save, and 20 coverage areas. Search for selected and excluded accounts by identity. Use latitude, longitude and radius in kilometres for coverage. Existing image URLs are preserved internally. The home feed returns the 20 most recently updated eligible offers in configured image order.
- **API.** Home and standings each use one parameterized PostgreSQL query. Standings page through precomputed rank, name and avatar fields. Account eligibility and display details are refreshed at publication. Controllers, feature services and repositories follow the existing NestJS and raw SQL architecture.
- **Coupon settlement.** A coupon reduces the collected fare and the amount used for driver earnings and commission. The original fare remains on the ride. A rider can clear a driver's coupon before choosing a payment method. The assigned driver cannot change a coupon the rider applied. Each pending selection reserves one redemption until removed, and payment-method selection freezes it.
- **Destinations.** My Rides opens the account's role-specific ride history. Other destinations are Saved Places, Profile, Help & Support, Partner Program and Leaderboard. The server and mobile app accept the same destination keys.
- **Home refresh.** Refresh on startup, navigation return, foreground resume and periodically while the existing idle home refresh is active. Location-based offers use a fresh device fix. Rider and driver demos use isolated leaderboard fixtures.
