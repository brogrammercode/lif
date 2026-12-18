BEGIN;

CREATE SEQUENCE catalogue_place_code_seq;
ALTER TABLE catalogue_places ADD COLUMN code text;

WITH numbered AS (
  SELECT id, row_number() OVER (ORDER BY length(id), id) AS ordinal
  FROM catalogue_places
)
UPDATE catalogue_places p
SET code = 'L' || numbered.ordinal
FROM numbered
WHERE p.id = numbered.id;

SELECT setval('catalogue_place_code_seq', GREATEST(count(*), 1), count(*) > 0)
FROM catalogue_places;

ALTER TABLE catalogue_places
  ALTER COLUMN code SET DEFAULT ('L'::text || (nextval('catalogue_place_code_seq'::regclass))::text),
  ALTER COLUMN code SET NOT NULL;
ALTER SEQUENCE catalogue_place_code_seq OWNED BY catalogue_places.code;
CREATE UNIQUE INDEX catalogue_places_code_key ON catalogue_places(code);
ALTER TABLE catalogue_imports ADD COLUMN result jsonb;

COMMIT;
