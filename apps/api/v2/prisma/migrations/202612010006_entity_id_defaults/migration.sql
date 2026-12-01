BEGIN;

ALTER TABLE "users" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "driver_payout_changes" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "auth_accounts" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "sessions" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "devices" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "driver_profiles" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "driver_documents" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "vehicle_categories" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "vehicles" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_fare_policies" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_fare_rates" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "support_contact_configurations" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "vehicle_verification_assets" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "saved_places" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "community_places" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "place_photos" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "place_visits" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "place_reviews" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "rides" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "promotional_offers" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "fare_quotes" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_offers" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_routes" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_locations" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_events" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "wallets" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "wallet_entries" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "wallet_topups" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "driver_payout_methods" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "payout_schedules" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "payout_cycles" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "driver_payouts" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "driver_payout_lines" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "driver_payout_attempts" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "payment_methods" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "payments" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "reviews" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "notifications" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "support_tickets" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "support_messages" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "user_logs" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "emergency_contacts" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "idempotency_keys" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "admin_access" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "admin_activity" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "vehicle_brands" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "vehicle_models" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "requirement_categories" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_requirements" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_documents" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_applications" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_application_fields" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_confirmations" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_assets" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_deliveries" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "partner_exit_requests" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_messages" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "ride_settlement_reviews" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "support_articles" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "support_ai_jobs" ALTER COLUMN id SET DEFAULT next_entity_id();
ALTER TABLE "support_ai_calls" ALTER COLUMN id SET DEFAULT next_entity_id();

ALTER TABLE support_ai_settings ALTER COLUMN id SET DEFAULT next_entity_id();
CREATE UNIQUE INDEX payout_schedules_single_row ON payout_schedules ((true));
CREATE UNIQUE INDEX support_ai_settings_single_row ON support_ai_settings ((true));

-- Finished internal records have no incoming keys or client write handles.
UPDATE admin_activity SET id=next_entity_id()
WHERE completed_at IS NOT NULL AND id !~ '^[1-9][0-9]{12}$';
UPDATE user_logs SET id=next_entity_id()
WHERE id !~ '^[1-9][0-9]{12}$';
UPDATE idempotency_keys SET id=next_entity_id()
WHERE expires_at<statement_timestamp() AND id !~ '^[1-9][0-9]{12}$';
UPDATE support_ai_calls SET id=next_entity_id()
WHERE outcome<>'PENDING' AND id !~ '^[1-9][0-9]{12}$';

COMMIT;
