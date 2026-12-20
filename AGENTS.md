# Lif / 1More engineering instructions

The active applications are `apps/user/v1` (one Flutter rider and driver app), `apps/admin/v1` (React admin) and `apps/api/v2` (NestJS API). The current API also serves compatibility routes under `/api/v1`. Use the [application map](ARCHITECTURE.md#repository-and-runtime) to locate ownership.

## Start and resume

1. Identify the user's current objective. Check `git status --short --branch` and inspect relevant source and diffs. For continuation, read [HANDOFF.md](HANDOFF.md) and the matching [TASKS.md](TASKS.md) rows. Check branches and worktrees if work may be in flight. Preserve valid partial work.
2. Read relevant requirements in [MASTER_PLAN.md](MASTER_PLAN.md) and the matching application section of [ARCHITECTURE.md](ARCHITECTURE.md). For UI work, also open the relevant [admin](ARCHITECTURE.md#admin-design-system) or [mobile](ARCHITECTURE.md#flutter-design-system) design section and inspect equivalent code. Use `rg` and selective reads. Repeat a full audit only when the scope warrants it.
3. Identify affected clients, API, data, dependencies, reuse and acceptance. Track substantial approved work in [TASKS.md](TASKS.md) with an ID, requirement, dependencies, status, acceptance and evidence. Before risky or long work and at meaningful checkpoints, record the next resumable action in [HANDOFF.md](HANDOFF.md).

## Work within the existing project

- Latest explicit user direction defines scope. Approved requirements define expected behavior, source and executable checks define current behavior, and token/component code defines rendered UI. Investigate conflicts and record unresolved ones. Historical context and runbooks support these decisions. They have no authority to silently reopen work.
- Follow the affected application's conventions and feature boundaries. Reuse its controllers, repositories, services and shared UI. Keep edits focused, including normal entry points, older records, retry and concurrency behavior where applicable. Avoid new dependencies, unrelated refactors and architecture changes without explicit approval. Raise evidence of unsafe patterns and fix within the authorized scope.
- PostgreSQL API runtime uses parameterized SQL through `PostgresService`. Keep route paths, Nest guards, DTO validation, the response envelope and route manifest aligned. Preserve URI aliases, role/ownership checks, auditable atomic writes, opaque string IDs and idempotency. Page and bound lists. Keep one daily Vercel cron in API v2 and register jobs with its dispatcher.
- Preserve one Flutter binary, existing route and role restoration, account-scoped state and active-trip recovery. Keep production/demos scoped via `DataSourceScope`. Keep map attribution, coordinate-anchored pins and current gestures. Reuse admin/Flutter session clients and distinguish expired/revoked sessions from transient failures.
- Parallelize only independent work. Use separate worktrees for concurrent edits that need isolation. Record owners, branches and integration points in the handoff. Coordinate shared schema, contract and configuration edits in sequence. Use subagents only when authorized and materially useful.

## UI consistency

- Identify the application, check its live components and use its own typography, layout, spacing, colors, borders, shadows, sizes, icons, motion and interaction states. Reuse components and tokens before adding a primitive. Derive missing components from that application and document approved additions.
- Admin uses the amber Space Grotesk workspace, shared panels, fields, badges, document previews, action menus and skeletons. Use names and useful context ahead of IDs. Preserve same-query results during refresh and clear stale results for new filters. Keep busy control size stable.
- Mobile uses solid white surfaces, black controls, blue route accents and existing `SolidScope` primitives. Legacy glass names are compatibility surfaces. Use established safe areas, keyboard and text scaling behavior. Keep the existing back stack and navigation. Follow the reusable error, loading, upload, live selfie and validation patterns.
- Preserve accessibility, responsive behavior, applicable themes and reduced-motion behavior. Cover loading, empty, error, success, disabled and focus states. Use existing visual/layout tests for significant changes and check representative screen sizes. UI libraries, new design systems and redesigns require explicit approval.

## Security, data and Git

- Keep secrets and private records out of source, output, tests and documentation. Never print real environment values, tokens, private media, signing files or credentials. Keep private attachments scoped, sanitize rich content and preserve safe URL handling. Environment examples carry placeholders. Never use bundled mobile or browser configuration for server secrets.
- Verify the target and use isolated fixtures before database tests. Keep migrations additive where feasible and inspect generated SQL. For schema changes, follow the authorization and direct-connection deploy, safe sync, and generate procedure in [ARCHITECTURE.md](ARCHITECTURE.md#postgresql-and-data). Stop on potential data loss. Preserve lock ordering and audit. Never replay an entered write or ambiguous commit without an operation-specific guarantee.
- Preserve branch history and unrelated work. Only commit, push, alter production configuration, apply shared migrations, publish release artifacts or use real providers within authorization. Obtain approval for destructive cleanup. Exclude secrets, build output and local SDK paths. Use the existing release identity. Check Java locally before changing Android build tooling. Preserve the documented dependency pins. For authorized APK uploads to the 1More APKs folder, use `1More_<day>_<lowercase-three-letter-month>.apk` (for example, `1More_20_dec.apk`).

## Verify and close

1. Review the complete affected behavior. Use the scoped commands and safety boundaries in [TEST_REPORT.md](TEST_REPORT.md). Run API build and unit tests sequentially. Use focused examples or regression tests for the actual change. Keep device, provider and deployment checks distinct from mocks and compilation.
2. Update [TASKS.md](TASKS.md) using its status definitions. Record dated commands, results, baseline failures and skipped checks in [TEST_REPORT.md](TEST_REPORT.md). Add material milestones to [PROGRESS.md](PROGRESS.md). Update [HANDOFF.md](HANDOFF.md) before ending or changing milestones. Update architecture or requirements only for meaningful established or approved changes.
3. Review `git diff --check`, intended files and pending acceptance. Completion requires the requested deliverables, appropriate evidence and a clear account of remaining gaps. Treat implementation, verification and deployment as distinct facts.
