-- Run on the verified target after every API instance uses singleton lookups.
BEGIN;
SET LOCAL lock_timeout = '5s';
SELECT pg_advisory_xact_lock(720065);
LOCK TABLE payout_schedules, support_ai_settings IN SHARE ROW EXCLUSIVE MODE;
ALTER TABLE support_ai_settings DROP CONSTRAINT IF EXISTS support_ai_settings_id_check;

WITH changed AS (
  UPDATE payout_schedules SET id = next_entity_id()
  WHERE id = 'default'
  RETURNING id
)
UPDATE user_logs log SET entity_id = changed.id FROM changed
WHERE log.entity_type = 'PayoutSchedule' AND log.entity_id = 'default';

WITH changed AS (
  UPDATE support_ai_settings SET id = next_entity_id()
  WHERE id = 'default'
  RETURNING id
)
UPDATE user_logs log SET entity_id = changed.id FROM changed
WHERE log.entity_type = 'SupportAiSettings' AND log.entity_id = 'default';

ALTER TABLE support_ai_settings ADD CONSTRAINT support_ai_settings_id_check
CHECK (id ~ '^[1-9][0-9]{12}$');

COMMIT;
