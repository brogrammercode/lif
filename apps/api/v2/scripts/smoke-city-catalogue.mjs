// Run against an explicitly named test database, for example:
// node --env-file=.env scripts/smoke-city-catalogue.mjs lif_test
// All fixtures, schema changes, and allocator calls are isolated and rolled back.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import pg from 'pg';
import { CityCatalogueRepository } from '../dist/src/features/city_catalogue/city-catalogue.repository.js';
import { CityCatalogueService } from '../dist/src/features/city_catalogue/city-catalogue.service.js';
import {
  reversePublishedLocation,
  searchPublishedLocations,
  viewportPublished,
} from '../dist/src/features/city_catalogue/sql/catalogue.sql.js';
import {
  cityInput,
  importInput,
  placeInput,
  placeWrite,
  searchQuery,
  viewportQuery,
} from '../dist/src/features/city_catalogue/dto/catalogue.dto.js';

const expected = process.argv[2];
const target = process.env.DB_DIRECT_STRING || process.env.DB_STRING;
if (
  !expected?.includes('test') ||
  !target ||
  new URL(target).pathname !== `/${expected}`
)
  throw new Error('Supply the matching test database name.');
const pool = new pg.Pool({ connectionString: target, max: 1 });
const client = await pool.connect();
try {
  await client.query('BEGIN');
  await client.query("SET LOCAL lock_timeout = '5s'");
  await client.query("SET LOCAL statement_timeout = '15s'");
  assert.equal(
    (await client.query('SELECT current_database() AS name')).rows[0].name,
    expected,
  );
  await client.query(
    'CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA public',
  );
  await client.query(
    'CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public',
  );
  await client.query(`
    CREATE SCHEMA city_catalogue_smoke;
    SET LOCAL search_path TO city_catalogue_smoke,public;
    CREATE TABLE users(id text PRIMARY KEY,status text,role text,deleted_at timestamptz);
    INSERT INTO users VALUES ('fixture-admin','ACTIVE','ADMIN',NULL), ('fixture-rider','ACTIVE','RIDER',NULL);
    CREATE TABLE user_logs(id text PRIMARY KEY,actor_id text,entity_type text,entity_id text,
      action text,before_data jsonb,after_data jsonb,updated_at timestamptz);
    CREATE SEQUENCE fixture_ids START 1797000000000;
    CREATE FUNCTION city_catalogue_smoke.next_entity_id() RETURNS text LANGUAGE SQL
      AS $$SELECT nextval('city_catalogue_smoke.fixture_ids')::text$$;
  `);
  const migration = await readFile(
    new URL(
      '../prisma/migrations/202612120001_city_catalogue/migration.sql',
      import.meta.url,
    ),
    'utf8',
  );
  await client.query(
    migration.replace(/^BEGIN;\s*/, '').replace(/COMMIT;\s*$/, ''),
  );
  await client.query(`
    INSERT INTO catalogue_cities(id,slug,name,boundary) VALUES
      ('1796999999900','legacy-code-fixture','Legacy city',ST_Multi(ST_MakeEnvelope(80,20,81,21,4326)));
    INSERT INTO catalogue_places(id,city_id,data,geom,search_name)
      VALUES ('1796999999902','1796999999900','{}',ST_SetSRID(ST_MakePoint(80.5,20.5),4326),''),
             ('1796999999901','1796999999900','{}',ST_SetSRID(ST_MakePoint(80.5,20.5),4326),'');
  `);
  const codeMigration = await readFile(
    new URL(
      '../prisma/migrations/202612180001_catalogue_place_codes/migration.sql',
      import.meta.url,
    ),
    'utf8',
  );
  await client.query(
    codeMigration.replace(/^BEGIN;\s*/, '').replace(/COMMIT;\s*$/, ''),
  );
  assert.deepEqual(
    (
      await client.query(
        "SELECT code FROM catalogue_places WHERE city_id='1796999999900' ORDER BY id",
      )
    ).rows,
    [{ code: 'L1' }, { code: 'L2' }],
  );
  const db = {
    query: client.query.bind(client),
    transaction: (work) => work(db),
  };
  const repo = new CityCatalogueRepository(db);
  const markerIcon = 'https://example.test/station-icon.webp';
  const catalogue = new CityCatalogueService(repo, {
    upload_image: async (image, scope) => {
      assert.equal(image.file_name, 'station.png');
      assert.equal(scope, 'city-place-icons');
      return { url: markerIcon, public_id: 'fixture-icon' };
    },
  });
  const actor = 'fixture-admin';
  const source = {
    name: 'GeoNames',
    reuse_approved: true,
  };
  const city = await repo.createCity(
    actor,
    cityInput.parse({
      slug: 'fixture-city',
      name: 'Fixture City',
      boundary: {
        type: 'Polygon',
        coordinates: [
          [
            [86.8, 25.1],
            [87.1, 25.1],
            [87.1, 25.4],
            [86.8, 25.4],
            [86.8, 25.1],
          ],
        ],
      },
    }),
  );
  const station = placeInput.parse({
    name: 'Fixture Station',
    aliases: ['स्टेशन'],
    category: 'station',
    address: 'Main Road',
    latitude: 25.2,
    longitude: 86.9,
    source,
    meeting_points: [
      {
        name: 'East Gate',
        latitude: 25.201,
        longitude: 86.901,
        use: 'PICKUP',
        note: 'Passenger bay',
        verified: true,
        evidence: 'Field check',
      },
    ],
  });
  const draft = await catalogue.savePlace(
    actor,
    city.id,
    placeWrite.parse({
      ...station,
      marker_icon_upload: {
        file_name: 'station.png',
        data_url:
          'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0d8AAAAASUVORK5CYII=',
      },
    }),
  );
  assert.match(draft.id, /^\d{13}$/);
  const draftState = async () =>
    (await repo.list(city.id, 'places', 1)).rows.find(
      (row) => row.id === draft.id,
    );
  assert.equal((await draftState()).publication_status, 'DRAFT');
  assert.equal((await draftState()).marker_icon_pending, true);
  const unconfirmed = placeInput.parse({
    ...station,
    name: 'Unconfirmed Station',
    source: { name: '1More field survey' },
  });
  assert.equal(unconfirmed.source.reuse_approved, false);
  const unconfirmedDraft = await repo.writePlace(actor, city.id, unconfirmed);
  await assert.rejects(
    repo.review(
      actor,
      city.id,
      unconfirmedDraft.id,
      unconfirmedDraft.version,
      true,
      'Attempt without source reuse confirmation',
    ),
    { error_code: 'CATALOGUE_REVIEW_BLOCKED' },
  );
  assert.equal((await repo.city(city.id)).name, 'Fixture City');
  const search = searchQuery.parse({
    q: 'स्टेशन',
    latitude: 25.2,
    longitude: 86.9,
  });
  assert.equal((await repo.search(search)).length, 0);
  assert.deepEqual(await repo.searchLocations('Fixture Station', 5), []);
  assert.equal(await repo.reverseLocation(25.2, 86.9), null);
  const overview = viewportQuery.parse({
    west: -180,
    south: -85,
    east: 180,
    north: 85,
    zoom: 1,
  });
  assert.deepEqual((await repo.viewport(overview)).features, []);
  const staged = await repo.stage(
    actor,
    city.id,
    importInput.parse({
      source: { name: '1More field survey' },
      rows: [
        {
          name: 'Fixture Clinic',
          category: 'hospital',
          address: 'Market Road',
          latitude: 25.21,
          longitude: 86.91,
        },
        {
          name: 'Outside city',
          category: 'landmark',
          address: 'Outside',
          latitude: 20,
          longitude: 85,
        },
        {
          name: 'Fixture Clinic',
          category: 'hospital',
          address: 'Market Road',
          latitude: 25.2103,
          longitude: 86.91,
        },
      ],
    }),
  );
  assert.deepEqual(
    staged.checks.map((row) => row.status),
    ['READY', 'OUTSIDE_CITY', 'DUPLICATE'],
  );
  assert.equal((await repo.applyImport(actor, city.id, staged.id)).created, 1);
  assert.deepEqual((await repo.previewImport(city.id, staged.id)).summary, {
    total: 3,
    create: 1,
    update: 0,
    skipped: 2,
    duplicates: 1,
  });
  assert.equal(
    (await repo.applyImport(actor, city.id, staged.id)).replayed,
    true,
  );
  const clinic = (await repo.list(city.id, 'places', 1)).rows.find(
    (row) => row.data.name === 'Fixture Clinic',
  );
  assert.ok(clinic?.code);
  const clinicRow = {
    name: 'Fixture Clinic',
    category: 'hospital',
    address: 'Market Road, updated',
    latitude: 25.21,
    longitude: 86.91,
    code: clinic.code,
  };
  const update = await repo.stage(
    actor,
    city.id,
    importInput.parse({
      source: { name: '1More field survey' },
      rows: [
        { ...clinicRow, place_id: draft.id },
        { ...clinicRow, place_id: clinic.id },
        ...Array.from({ length: 10 }, () => clinicRow),
      ],
    }),
  );
  assert.equal(update.checks.length, 10);
  assert.deepEqual(
    update.checks.slice(0, 3).map((check) => check.status),
    ['IDENTITY_NOT_FOUND', 'UPDATE', 'DUPLICATE'],
  );
  assert.deepEqual(update.summary, {
    total: 12,
    create: 0,
    update: 1,
    skipped: 11,
    duplicates: 10,
  });
  assert.equal((await repo.applyImport(actor, city.id, update.id)).updated, 1);
  const editedClinic = (await repo.list(city.id, 'places', 1)).rows.find(
    (row) => row.id === clinic.id,
  );
  assert.equal(editedClinic.code, clinic.code);
  assert.equal(editedClinic.data.address, clinicRow.address);
  const unchanged = await repo.stage(
    actor,
    city.id,
    importInput.parse({
      source: { name: '1More field survey' },
      rows: [clinicRow],
    }),
  );
  assert.equal(unchanged.checks[0].status, 'UNCHANGED');
  assert.equal(
    (await repo.applyImport(actor, city.id, unchanged.id)).skipped,
    1,
  );
  const planned = await repo.stage(
    actor,
    city.id,
    importInput.parse({
      source: { name: '1More field survey' },
      rows: [{ ...clinicRow, address: 'CSV correction awaiting apply' }],
    }),
  );
  await repo.writePlace(
    actor,
    city.id,
    {
      ...editedClinic.data,
      address: 'Operator correction after stage',
    },
    { id: clinic.id, version: editedClinic.version },
  );
  assert.equal(
    (await repo.previewImport(city.id, planned.id)).checks[0].status,
    'TARGET_CHANGED',
  );
  assert.equal((await repo.applyImport(actor, city.id, planned.id)).updated, 0);
  const approved = await repo.review(
    actor,
    city.id,
    draft.id,
    draft.version,
    true,
    'Verified survey',
  );
  assert.equal((await draftState()).publication_status, 'READY_TO_PUBLISH');
  const preview = await repo.releasePreview(city.id);
  const first = await repo.publish(actor, city.id, {
    version: preview.version,
    publication_version: 0,
    reason: 'Pilot',
  });
  assert.equal((await draftState()).publication_status, 'LIVE');
  assert.equal((await draftState()).marker_icon_pending, false);
  assert.equal((await repo.search(search))[0]?.id, draft.id);
  const [suggestion] = await repo.searchLocations('Fixture Station', 5);
  const reverse = await repo.reverseLocation(25.2004, 86.9);
  assert.equal(reverse?.catalogue_place_id, draft.id);
  assert.equal(reverse?.address, 'Main Road');
  assert.equal(reverse?.lat, '25.2004');
  assert.equal(await repo.reverseLocation(25.20046, 86.9), null);
  assert.equal(suggestion.catalogue_place_id, draft.id);
  assert.equal(suggestion.release_id, first.id);
  assert.equal(suggestion.verified_pickup, true);
  assert.equal(
    suggestion.display_name,
    'Fixture Station Main Road, Fixture City',
  );
  assert.equal(suggestion.lat, '25.2');
  assert.equal(suggestion.lon, '86.9');
  assert.equal(suggestion.source, undefined);
  assert.equal(suggestion.meeting_points, undefined);
  assert.equal(suggestion.marker_icon_upload, undefined);
  assert.equal(suggestion.marker_icon_url, markerIcon);
  assert.equal(
    (await repo.searchLocations('Station City Fixture', 5))[0]
      ?.catalogue_place_id,
    draft.id,
  );
  const overviewResult = await repo.viewport(overview);
  assert.equal(overviewResult.features[0]?.properties.address, 'Main Road');
  assert.equal(
    overviewResult.features[0]?.properties.display_address,
    'Fixture Station Main Road, Fixture City',
  );
  assert.equal(overviewResult.features.length, 1);
  assert.equal(
    overviewResult.features[0]?.properties.marker_icon_url,
    markerIcon,
  );
  assert.deepEqual(
    overviewResult.features[0]?.geometry.coordinates,
    [86.9, 25.2],
  );
  assert.deepEqual(
    (await repo.viewport({ ...overview, west: 120, east: -120 })).features,
    [],
  );
  assert.equal((await repo.resolveCity(25.2, 86.9))?.id, city.id);
  assert.equal(await repo.resolveCity(20, 85), null);
  const viewport = viewportQuery.parse({
    west: 86.89,
    south: 25.19,
    east: 86.92,
    north: 25.23,
    zoom: 16,
  });
  assert.equal((await repo.viewport(viewport)).features[0]?.id, draft.id);
  const detail = await repo.detail(draft.id);
  assert.equal(detail.attribution, 'GeoNames');
  assert.equal(detail.meeting_points[0].evidence, undefined);
  const reference = {
    place_id: draft.id,
    release_id: first.id,
    meeting_point_id: detail.meeting_points[0].id,
  };
  const pickup = await repo.endpoint(reference, 'PICKUP');
  assert.equal(pickup.latitude, 25.201);
  assert.equal(pickup.catalogue_snapshot.note, 'Passenger bay');
  await assert.rejects(repo.endpoint(reference, 'DROPOFF'), {
    error_code: 'CATALOGUE_POINT_CHANGED',
  });
  const correction = await repo.correct('fixture-rider', {
    place_id: draft.id,
    message: 'Check east gate',
    request_key: '861dca65-a4c3-4d57-abb8-cf1e2bd19847',
  });
  await repo.decide(
    actor,
    city.id,
    correction.id,
    'RESOLVED',
    'Survey verified',
  );
  const edited = await catalogue.savePlace(
    actor,
    city.id,
    {
      ...station,
      name: 'Fixture Station Updated',
      remove_marker_icon: true,
      meeting_points: [
        {
          ...station.meeting_points[0],
          id: reference.meeting_point_id,
        },
      ],
    },
    { id: draft.id, version: approved.version },
  );
  assert.equal((await draftState()).publication_status, 'CHANGES_PENDING');
  assert.equal((await draftState()).marker_icon_pending, true);
  await repo.review(
    actor,
    city.id,
    draft.id,
    edited.version,
    true,
    'Verified update',
  );
  assert.equal((await draftState()).publication_status, 'READY_TO_PUBLISH');
  assert.equal(
    (await repo.searchLocations('Fixture Station', 5))[0]?.name,
    station.name,
  );
  assert.equal(
    (await repo.viewport(viewport)).features[0]?.properties.name,
    station.name,
  );
  const updatedPreview = await repo.releasePreview(city.id);
  const second = await repo.publish(actor, city.id, {
    version: updatedPreview.version,
    publication_version: 1,
    reason: 'Second release',
  });
  assert.equal((await draftState()).publication_status, 'LIVE');
  assert.equal((await draftState()).marker_icon_pending, false);
  assert.notEqual(second.id, first.id);
  assert.equal(
    (await repo.searchLocations('Fixture Station', 5, 25.2, 86.9))[0]
      ?.release_id,
    second.id,
  );
  assert.equal(
    (await repo.viewport(viewport)).features[0]?.properties.name,
    'Fixture Station Updated',
  );
  assert.deepEqual((await repo.viewport(overview)).features, []);
  await assert.rejects(repo.endpoint(reference, 'PICKUP'), {
    error_code: 'CATALOGUE_POINT_CHANGED',
  });
  await repo.rollback(actor, city.id, first.id, {
    publication_version: 2,
    reason: 'Restore first release',
  });
  assert.equal((await draftState()).publication_status, 'READY_TO_PUBLISH');
  assert.equal((await draftState()).marker_icon_pending, true);
  assert.equal((await repo.endpoint(reference, 'PICKUP')).latitude, 25.201);
  assert.equal(
    (await repo.viewport(overview)).features[0]?.properties.marker_icon_url,
    markerIcon,
  );
  assert.equal(
    (await repo.searchLocations('Fixture Station', 5))[0]?.release_id,
    first.id,
  );
  await repo.suppress(actor, city.id, draft.id, 'Gate closed');
  assert.equal((await repo.search(search)).length, 0);
  assert.deepEqual(await repo.searchLocations('Fixture Station', 5), []);
  assert.equal((await repo.viewport(viewport)).features.length, 0);
  assert.equal((await repo.releasePreview(city.id)).published_count, 0);
  await assert.rejects(repo.endpoint(reference, 'PICKUP'), {
    error_code: 'CATALOGUE_POINT_CHANGED',
  });
  if (process.env.CATALOGUE_SMOKE_EXPLAIN === '1') {
    await client.query(
      `
      WITH candidates AS (
        SELECT 'sample-' || n ID, md5(n::text) AS name,
          ST_SetSRID(ST_MakePoint(86.801 + (n%100)*.001, 25.101 + (n/100)*.001),4326) AS geom
        FROM generate_series(1,5000) n
      ), seeded AS (
        INSERT INTO catalogue_places(id,city_id,data,geom,search_name,approved)
        SELECT id,$1,jsonb_build_object('name',name,'address','Fixture Lane','min_zoom',16,'priority',50,'meeting_points','[]'::jsonb),geom,name,true
        FROM candidates RETURNING id,city_id,data,geom,search_name
      ) INSERT INTO catalogue_release_places(city_id,release_id,place_id,data,geom,search_name)
        SELECT city_id,$2,id,data,geom,search_name FROM seeded
    `,
      [city.id, first.id],
    );
    await client.query('ANALYZE catalogue_release_places');
    const term = (await client.query("SELECT md5('4000') AS name")).rows[0]
      .name;
    const probes = [
      [
        'search',
        searchPublishedLocations,
        [`%${term}%`, term, null, null, 5, [`%${term}%`]],
      ],
      ['reverse', reversePublishedLocation, [25.141, 86.801, 50]],
      ['viewport', viewportPublished, [86.8, 25.14, 86.802, 25.142, 17]],
    ];
    for (const [label, sql, parameters] of probes) {
      const result = await client.query(
        'EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' + sql,
        parameters,
      );
      const [report] = result.rows[0]['QUERY PLAN'];
      const indexes = new Set();
      const collect = (node) => {
        if (node['Index Name']) indexes.add(node['Index Name']);
        for (const child of node.Plans ?? []) collect(child);
      };
      collect(report.Plan);
      console.log(
        `${label}: ${report['Execution Time']} ms, ${[...indexes].join(', ')}`,
      );
    }
  }
  console.log(
    'City catalogue PostgreSQL smoke passed: draft, import, review, publish, search, map, gate, correction, rollback and suppression.',
  );
} finally {
  await client.query('ROLLBACK');
  client.release();
  await pool.end();
}
