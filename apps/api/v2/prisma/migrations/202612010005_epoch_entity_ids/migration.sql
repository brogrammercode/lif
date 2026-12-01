BEGIN;

CREATE SEQUENCE entity_id_epoch_seq AS bigint
  MINVALUE 1000000000000 MAXVALUE 9999999999999 NO CYCLE CACHE 1;

-- Seed beyond existing short IDs and the timestamp portion of suffixed IDs.
DO $$
DECLARE
  entry record;
  highest bigint := floor(extract(epoch FROM clock_timestamp()) * 1000);
  existing bigint;
BEGIN
  FOR entry IN
    SELECT table_name FROM information_schema.columns
    WHERE table_schema = 'public' AND column_name = 'id'
      AND data_type IN ('text', 'character varying')
      AND table_name <> '_prisma_migrations'
  LOOP
    EXECUTE format(
      'SELECT max(left(id, 13)::bigint) FROM public.%I WHERE id ~ %L',
      entry.table_name, '^[1-9][0-9]{12}([0-9]{20})?$'
    ) INTO existing;
    highest := greatest(highest, existing);
  END LOOP;
  PERFORM setval('entity_id_epoch_seq', highest);
END
$$;

CREATE FUNCTION next_entity_id() RETURNS text
LANGUAGE plpgsql VOLATILE SET search_path = pg_catalog, public AS $$
DECLARE
  allocated bigint;
  epoch_ms bigint;
BEGIN
  -- Release immediately, including on error. A transaction-level lock would
  -- serialize unrelated application transactions until they commit.
  PERFORM pg_advisory_lock(720067, 1);
  BEGIN
    allocated := nextval('public.entity_id_epoch_seq');
    epoch_ms := floor(extract(epoch FROM clock_timestamp()) * 1000);
    IF allocated < epoch_ms THEN
      allocated := setval('public.entity_id_epoch_seq', epoch_ms);
    END IF;
  EXCEPTION WHEN OTHERS OR query_canceled OR assert_failure THEN
    PERFORM pg_advisory_unlock(720067, 1);
    RAISE;
  END;
  PERFORM pg_advisory_unlock(720067, 1);
  RETURN allocated::text;
END
$$;

-- Visits expose the place and account, but their surrogate IDs never leave
-- the database. Published entity IDs and provider receipts remain valid.
UPDATE place_visits SET id = next_entity_id()
WHERE id ~ '^[1-9][0-9]{32}$';

COMMIT;
