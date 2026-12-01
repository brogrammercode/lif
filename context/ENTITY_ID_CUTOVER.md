# Epoch millisecond entity IDs

- [x] Allocate 13-digit string IDs in PostgreSQL and remove the previous process suffix from the API generator.
- [x] Add PostgreSQL defaults to generated primary keys and use them in Prisma schema tooling.
- [x] Prepare a backfill for finished internal audit, idempotency and assistant records.
- [x] Make payout and assistant configuration lookups independent of the singleton row's ID.
- [ ] Deploy the API that reads configuration by singleton row and verify it is serving production.
- [ ] Switch the legacy singleton IDs once all processes using the old lookup have drained.
- [ ] Backfill published IDs using entity-specific aliases and verify legacy client, payment and session access before switching writes.

## Singleton cutover

The old API reads both records by the literal ID `default`. Keep those records in place until the API that reads singleton rows is deployed. Then run [the singleton cutover SQL](../apps/api/v2/scripts/rotate-singleton-entity-ids.sql) against the verified database. It holds the payout settings lock and changes both records in one transaction. The payout cycles foreign key cascades on update. Check settings, next run, and assistant limits before resuming traffic.

Migration `202612010006_entity_id_defaults` was applied to `lif_test`. Prisma confirmed schema sync and regenerated its client. The database scan confirmed 62 primary ID defaults and 438 rows outside the 13-digit format at the time of the scan. The remaining rows include published IDs, singleton IDs, and internal rows that were still active during the migration.

## Published ID cutover

Keep durable mappings by entity type from old string IDs to new IDs. Backfill only after all consumer paths can resolve those mappings. Stage account IDs separately because signed access tokens contain user IDs. Stage rides and wallet writes together with settlement and ledger reconciliation. Store or alias the original Razorpay receipts and payment-link references, including the hash derived from the original ride ID. Keep ledger operation keys, idempotency request keys, and provider event IDs stable through replay. Preserve support reply keys derived from job IDs, JSON and audit references, and links already sent to users.

Run a read-only inventory before each wave, restore an isolated copy, and verify old and new references resolve to the same row. Exercise checkout retries, late webhooks, ride receipts, account restoration, and payout settings before applying to a shared database.
