BEGIN;

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE catalogue_cities (
  id TEXT PRIMARY KEY DEFAULT next_entity_id(),
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  boundary geometry(MultiPolygon,4326) NOT NULL,
  version INTEGER NOT NULL DEFAULT 1,
  publication_version INTEGER NOT NULL DEFAULT 0,
  active_release_id TEXT,
  CONSTRAINT catalogue_boundary_valid CHECK (ST_IsValid(boundary) AND NOT ST_IsEmpty(boundary))
);
CREATE INDEX catalogue_city_boundary_idx ON catalogue_cities USING gist(boundary);

CREATE TABLE catalogue_places (
  id TEXT PRIMARY KEY DEFAULT next_entity_id(),
  city_id TEXT NOT NULL REFERENCES catalogue_cities(id) ON UPDATE CASCADE,
  version INTEGER NOT NULL DEFAULT 1,
  data JSONB NOT NULL,
  geom geometry(Point,4326) NOT NULL,
  search_name TEXT NOT NULL,
  approved BOOLEAN NOT NULL DEFAULT false,
  CONSTRAINT catalogue_places_city_identity UNIQUE(city_id,id)
);
CREATE INDEX catalogue_places_city_idx ON catalogue_places(city_id, approved, id);

CREATE TABLE catalogue_releases (
  id TEXT PRIMARY KEY DEFAULT next_entity_id(),
  city_id TEXT NOT NULL REFERENCES catalogue_cities(id) ON UPDATE CASCADE,
  draft_version INTEGER NOT NULL,
  place_count INTEGER NOT NULL,
  reason TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT catalogue_release_city_identity UNIQUE(city_id,id),
  CONSTRAINT catalogue_release_place_count CHECK (place_count >= 0)
);
ALTER TABLE catalogue_cities ADD CONSTRAINT catalogue_active_release_fkey
  FOREIGN KEY(id,active_release_id) REFERENCES catalogue_releases(city_id,id) ON UPDATE CASCADE;
CREATE UNIQUE INDEX catalogue_active_city_identity ON catalogue_cities(id,active_release_id);

CREATE TABLE catalogue_release_places (
  city_id TEXT NOT NULL,
  release_id TEXT NOT NULL,
  place_id TEXT NOT NULL,
  geom geometry(Point,4326) NOT NULL,
  search_name TEXT NOT NULL,
  data JSONB NOT NULL,
  PRIMARY KEY(release_id,place_id),
  FOREIGN KEY(city_id,release_id) REFERENCES catalogue_releases(city_id,id) ON UPDATE CASCADE,
  FOREIGN KEY(city_id,place_id) REFERENCES catalogue_places(city_id,id) ON UPDATE CASCADE
);
CREATE INDEX catalogue_release_geom_idx ON catalogue_release_places USING gist(geom);
CREATE INDEX catalogue_release_name_trgm_idx ON catalogue_release_places USING gin(search_name gin_trgm_ops);

CREATE TABLE catalogue_imports (
  id TEXT PRIMARY KEY DEFAULT next_entity_id(),
  city_id TEXT NOT NULL REFERENCES catalogue_cities(id) ON UPDATE CASCADE,
  digest TEXT NOT NULL,
  source JSONB NOT NULL,
  candidates JSONB NOT NULL,
  applied_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
  UNIQUE(city_id,digest)
);

CREATE TABLE catalogue_suppressions (
  place_id TEXT PRIMARY KEY REFERENCES catalogue_places(id) ON UPDATE CASCADE,
  reason TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE catalogue_corrections (
  id TEXT PRIMARY KEY DEFAULT next_entity_id(),
  place_id TEXT NOT NULL REFERENCES catalogue_places(id) ON UPDATE CASCADE,
  reporter_id TEXT REFERENCES users(id) ON DELETE SET NULL ON UPDATE CASCADE,
  request_key UUID NOT NULL,
  message TEXT NOT NULL,
  decision TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
  UNIQUE(reporter_id,request_key)
);
CREATE INDEX catalogue_corrections_place_idx ON catalogue_corrections(place_id,created_at);
COMMIT;
