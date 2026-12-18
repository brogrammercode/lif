import { createHash } from 'node:crypto';
import { Injectable } from '@nestjs/common';
import { config } from '../../core/config.js';
import type { z } from 'zod';
import { AppError } from '../../core/error.js';
import {
  requireActiveAccount,
  requireActiveAdmin,
} from '../../database/account-locks.js';
import { nextEntityId } from '../../database/entity-id.js';
import {
  PostgresService,
  type SqlClient,
} from '../../database/postgres.service.js';
import { insertUserLog } from '../../database/user-log.js';
import type {
  CityInput,
  PlaceInput,
  CatalogueReference,
  searchQuery,
  viewportQuery,
  importInput,
  correctionInput,
  publishInput,
  rollbackInput,
} from './dto/catalogue.dto.js';
import * as sql from './sql/catalogue.sql.js';
import { catalogueAddress } from './catalogue-address.js';

type CityVersion = {
  id: string;
  version: number;
  publication_version: number;
  active_release_id: string | null;
};
type Draft = {
  id: string;
  version: number;
  approved: boolean;
  data: PlaceInput & { marker_icon_url?: string | null };
};
type ImportInput = z.output<typeof importInput>;
type MeetingPoint = PlaceInput['meeting_points'][number];
type PublicPlace = Omit<
  PlaceInput,
  'source' | 'meeting_points' | 'external_id'
> & { attribution: string; marker_icon_url?: string | null };
type PublicRow = {
  id: string;
  city_id: string;
  release_id: string;
  city_name?: string;
  place: PublicPlace;
  meeting_points: Omit<MeetingPoint, 'evidence'>[];
};
const pageSize = 30;
const missing = () =>
  new AppError(
    404,
    'CATALOGUE_NOT_FOUND',
    'This catalogue item was not found.',
  );
const changed = () =>
  new AppError(
    409,
    'CATALOGUE_VERSION_CHANGED',
    'Reload the catalogue before saving your changes.',
  );
const invalidPoint = () =>
  new AppError(
    409,
    'CATALOGUE_POINT_CHANGED',
    'This location changed. Select it again before booking.',
  );
export const normalizePlaceName = (value: string) =>
  value
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ')
    .trim();
const searchName = (place: PlaceInput) =>
  normalizePlaceName(
    [
      place.name,
      ...place.aliases,
      place.locality,
      place.address,
      place.category,
    ].join(' '),
  );

@Injectable()
export class CityCatalogueRepository {
  constructor(private readonly db: PostgresService) {}

  async resolveCity(latitude: number, longitude: number) {
    return (
      (await this.db.query(sql.cityAt, [latitude, longitude])).rows[0] ?? null
    );
  }

  async search(query: z.output<typeof searchQuery>) {
    const normalized = normalizePlaceName(query.q);
    if (!normalized) return [];
    const { rows } = await this.db.query<
      PublicRow & { verified_pickup: boolean }
    >(sql.searchPublished, [
      query.city_id ?? null,
      `%${normalized}%`,
      query.latitude,
      query.longitude,
      normalized,
      query.limit,
    ]);
    return rows.map(({ place, city_name, ...row }) => ({
      ...row,
      ...place,
      display_address: catalogueAddress(place, city_name),
    }));
  }

  async viewport(query: z.output<typeof viewportQuery>) {
    const { rows } = await this.db.query<{
      id: string;
      latitude: number;
      longitude: number;
      attribution: string;
      city_name?: string;
      name: string;
      address: string;
      locality?: string;
    }>(sql.viewportPublished, [
      query.west,
      query.south,
      query.east,
      query.north,
      query.zoom,
    ]);
    return {
      type: 'FeatureCollection',
      attributions: [...new Set(rows.map((r) => r.attribution))],
      features: rows.map(
        ({ latitude, longitude, id, city_name, ...properties }) => ({
          type: 'Feature',
          id,
          geometry: { type: 'Point', coordinates: [longitude, latitude] },
          properties: {
            id,
            ...properties,
            display_address: catalogueAddress(properties, city_name),
          },
        }),
      ),
    };
  }

  async searchLocations(
    text: string,
    limit: number,
    latitude?: number,
    longitude?: number,
  ) {
    const normalized = normalizePlaceName(text);
    if (normalized.length < 3) return [];
    const { rows } = await this.db.query<
      PublicRow & { verified_pickup: boolean }
    >(sql.searchPublishedLocations, [
      `%${normalized}%`,
      normalized,
      latitude ?? null,
      longitude ?? null,
      limit,
      normalized.split(' ').map((term) => `%${term}%`),
    ]);
    return rows.map(({ place, city_name, ...row }) => {
      const address = catalogueAddress(place, city_name);
      return {
        ...row,
        ...place,
        catalogue_place_id: row.id,
        lat: String(place.latitude),
        lon: String(place.longitude),
        display_name: address,
        display_address: address,
      };
    });
  }

  async reverseLocation(latitude: number, longitude: number) {
    const {
      rows: [place],
    } = await this.db.query<{
      name: string;
      address: string;
      locality?: string;
      city_name?: string;
    }>(sql.reversePublishedLocation, [
      latitude,
      longitude,
      config.geocode.catalogueRadiusMeters,
    ]);
    if (!place) return null;
    const { city_name, ...location } = place;
    const address = catalogueAddress(place, city_name);
    return {
      ...location,
      lat: String(latitude),
      lon: String(longitude),
      display_name: address,
      display_address: address,
    };
  }

  async detail(id: string, db: SqlClient = this.db) {
    const item = (await db.query<PublicRow>(sql.detailPublished, [id])).rows[0];
    if (!item) throw missing();
    const { place, city_name, ...refs } = item;
    return {
      ...refs,
      ...place,
      display_address: catalogueAddress(place, city_name),
    };
  }

  async endpoint(
    ref: CatalogueReference,
    use: 'PICKUP' | 'DROPOFF',
    tx: SqlClient = this.db,
  ) {
    const item = await this.detail(ref.place_id, tx).catch((error: unknown) => {
      if (error instanceof AppError && error.status_code === 404)
        throw invalidPoint();
      throw error;
    });
    if (item.release_id !== ref.release_id) throw invalidPoint();
    const point = ref.meeting_point_id
      ? item.meeting_points.find((p) => p.id === ref.meeting_point_id)
      : undefined;
    if (
      ref.meeting_point_id &&
      (!point || (point.use !== use && point.use !== 'BOTH'))
    )
      throw invalidPoint();
    const name = point ? `${item.name} · ${point.name}` : item.name;
    return {
      address: (point
        ? `${point.name} · ${item.display_address}`
        : item.display_address
      ).slice(0, 300),
      latitude: point?.latitude ?? item.latitude,
      longitude: point?.longitude ?? item.longitude,
      catalogue: ref,
      catalogue_snapshot: {
        name,
        note: point?.note ?? '',
        verified: Boolean(point),
      },
    };
  }

  async lockEndpoints(tx: SqlClient, refs: (CatalogueReference | null)[]) {
    await tx.query(
      `SELECT c.id FROM catalogue_cities c WHERE c.id IN
        (SELECT p.city_id FROM catalogue_places p WHERE p.id=ANY($1::text[]))
        ORDER BY c.id FOR SHARE`,
      [refs.flatMap((ref) => (ref ? [ref.place_id] : []))],
    );
  }

  async cities(page: number) {
    return this.page(
      'SELECT id,slug,name,timezone,version,publication_version,active_release_id FROM catalogue_cities ORDER BY name,id LIMIT $1 OFFSET $2',
      [],
      page,
    );
  }

  async city(id: string) {
    const { rows } = await this.db.query(
      `SELECT id,slug,name,timezone,version,publication_version,active_release_id,
       ARRAY[ST_XMin(boundary),ST_YMin(boundary),ST_XMax(boundary),ST_YMax(boundary)] AS bounds
       FROM catalogue_cities WHERE id=$1`,
      [id],
    );
    if (!rows[0]) throw missing();
    return rows[0];
  }
  async list(
    city: string,
    surface: 'places' | 'releases' | 'imports' | 'corrections',
    page: number,
  ) {
    const queries = {
      places: `SELECT p.id,p.version,p.approved,p.data,c.name AS city_name,(s.place_id IS NOT NULL) AS suppressed,
          CASE WHEN p.approved AND r.data=p.data THEN 'LIVE'
               WHEN p.approved THEN 'READY_TO_PUBLISH'
               WHEN r.place_id IS NOT NULL THEN 'CHANGES_PENDING'
               ELSE 'DRAFT' END AS publication_status,
          (p.data->>'marker_icon_url') IS DISTINCT FROM (r.data->>'marker_icon_url') AS marker_icon_pending
        FROM catalogue_places p JOIN catalogue_cities c ON c.id=p.city_id
        LEFT JOIN catalogue_release_places r ON r.release_id=c.active_release_id AND r.place_id=p.id
        LEFT JOIN catalogue_suppressions s ON s.place_id=p.id
        WHERE p.city_id=$1 ORDER BY p.data->>'name',p.id`,
      releases:
        'SELECT * FROM catalogue_releases WHERE city_id=$1 ORDER BY created_at DESC,id DESC',
      imports:
        'SELECT id,city_id,source,jsonb_array_length(candidates) AS row_count,applied_at,created_at FROM catalogue_imports WHERE city_id=$1 ORDER BY created_at DESC,id DESC',
      corrections:
        "SELECT c.id,c.place_id,c.message,c.decision,c.created_at,p.data->>'name' AS place_name FROM catalogue_corrections c JOIN catalogue_places p ON p.id=c.place_id WHERE p.city_id=$1 ORDER BY c.decision IS NOT NULL,c.created_at DESC,c.id DESC",
    };
    const result = await this.page(
      queries[surface] + ' LIMIT $2 OFFSET $3',
      [city],
      page,
    );
    if (surface !== 'places') return result;
    return {
      ...result,
      rows: result.rows.map(({ city_name, data, ...row }) => ({
        ...row,
        data,
        display_address: catalogueAddress(data, city_name),
      })),
    };
  }
  private async page(statement: string, params: unknown[], page: number) {
    const { rows } = await this.db.query(statement, [
      ...params,
      pageSize + 1,
      (page - 1) * pageSize,
    ]);
    return { rows: rows.slice(0, pageSize), has_more: rows.length > pageSize };
  }

  async createCity(actor: string, input: CityInput) {
    return this.db.transaction(async (tx) => {
      await requireActiveAdmin(tx, actor);
      const {
        rows: [city],
      } = await tx.query<{ id: string }>(
        `WITH shape AS (SELECT ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON($4),4326)) AS geom)
         INSERT INTO catalogue_cities(slug,name,timezone,boundary)
         SELECT $1,$2,$3,geom FROM shape WHERE ST_IsValid(geom) AND NOT ST_IsEmpty(geom)
         ON CONFLICT(slug) DO NOTHING RETURNING id`,
        [
          input.slug,
          input.name,
          input.timezone,
          JSON.stringify(input.boundary),
        ],
      );
      if (!city)
        throw new AppError(
          422,
          'CATALOGUE_INVALID_CITY',
          'Use a unique city slug and a valid boundary.',
        );
      await this.audit(
        tx,
        actor,
        city.id,
        'CatalogueCity',
        'CREATE_CATALOGUE_CITY',
      );
      return city;
    });
  }

  async writePlace(
    actor: string,
    city: string,
    input: PlaceInput,
    edit?: { id: string; version: number },
    markerIconUrl?: string | null,
  ) {
    return this.mutate(actor, city, async (tx) => {
      const before = edit
        ? (
            await tx.query<Draft>(
              'SELECT id,version,approved,data FROM catalogue_places WHERE city_id=$1 AND id=$2',
              [city, edit.id],
            )
          ).rows[0]
        : undefined;
      if (edit && before?.version !== edit.version) throw changed();
      await this.checkGeometry(tx, city, input);
      const ids = new Set(before?.data.meeting_points.map((p) => p.id));
      const seen = new Set<string>();
      for (const point of input.meeting_points) {
        if (point.id && (!ids.has(point.id) || seen.has(point.id)))
          throw new AppError(
            422,
            'CATALOGUE_INVALID_POINT',
            'Meeting points must belong to this place.',
          );
        if (point.id) seen.add(point.id);
      }
      const data = {
        ...input,
        marker_icon_url:
          markerIconUrl === undefined
            ? before?.data.marker_icon_url
            : markerIconUrl,
        meeting_points: await Promise.all(
          input.meeting_points.map(async (point) => ({
            ...point,
            id: point.id ?? (await nextEntityId(tx)),
          })),
        ),
      };
      const values = [
        JSON.stringify(data),
        input.longitude,
        input.latitude,
        searchName(input),
      ];
      const result = await tx.query<Draft>(
        edit ? sql.applyEdit : sql.stagePlace,
        edit ? [edit.id, city, ...values, edit.version] : [city, ...values],
      );
      const saved = result.rows[0];
      if (!saved) throw changed();
      await this.bump(tx, city);
      await this.audit(
        tx,
        actor,
        saved.id,
        'CataloguePlace',
        edit ? 'EDIT_CATALOGUE_PLACE' : 'CREATE_CATALOGUE_PLACE',
        {
          city,
          version: saved.version,
          previous_version: before?.version,
        },
      );
      return saved;
    });
  }

  async review(
    actor: string,
    city: string,
    id: string,
    version: number,
    approved: boolean,
    reason: string,
  ) {
    return this.mutate(actor, city, async (tx) => {
      const {
        rows: [updated],
      } = await tx.query<{ id: string; version: number }>(
        `UPDATE catalogue_places SET approved=$4,version=version+1 WHERE city_id=$1 AND id=$2 AND version=$3
         AND (NOT $4 OR (data->'source'->>'reuse_approved')::boolean) RETURNING id,version`,
        [city, id, version, approved],
      );
      if (!updated)
        throw new AppError(
          409,
          'CATALOGUE_REVIEW_BLOCKED',
          'Reload the draft and confirm source reuse before approving.',
        );
      await this.bump(tx, city);
      await this.audit(
        tx,
        actor,
        id,
        'CataloguePlace',
        'REVIEW_CATALOGUE_PLACE',
        { approved, version: updated.version, reason },
      );
      return updated;
    });
  }

  async stage(actor: string, city: string, batch: ImportInput) {
    return this.mutate(actor, city, async (tx) => {
      const digest = createHash('sha256')
        .update(JSON.stringify(batch))
        .digest('hex');
      const candidates = batch.rows.map((place) => ({
        ...place,
        source: batch.source,
        meeting_points: [],
      }));
      const checks = await this.candidateChecks(tx, city, candidates);
      const { rows } = await tx.query<{ id: string; applied_at: Date | null }>(
        `INSERT INTO catalogue_imports(city_id,digest,source,candidates) VALUES($1,$2,$3::jsonb,$4::jsonb)
         ON CONFLICT(city_id,digest) DO UPDATE SET digest=EXCLUDED.digest RETURNING id,applied_at`,
        [
          city,
          digest,
          JSON.stringify(batch.source),
          JSON.stringify(candidates),
        ],
      );
      await this.audit(
        tx,
        actor,
        rows[0]!.id,
        'CatalogueImport',
        'STAGE_CATALOGUE_IMPORT',
        { rows: candidates.length },
      );
      return { ...rows[0]!, checks };
    });
  }

  async previewImport(city: string, id: string) {
    return this.db.transaction(async (tx) => {
      const batch = await this.batch(tx, city, id);
      return {
        id,
        applied_at: batch.applied_at,
        checks: await this.candidateChecks(tx, city, batch.candidates),
      };
    }, 'REPEATABLE READ');
  }

  async applyImport(actor: string, city: string, id: string) {
    return this.mutate(actor, city, async (tx) => {
      const batch = await this.batch(tx, city, id);
      if (batch.applied_at) return { id, replayed: true };
      const checks = await this.candidateChecks(tx, city, batch.candidates);
      const ready = batch.candidates.filter(
        (_, i) => checks[i]?.status === 'READY',
      );
      if (!ready.length)
        throw new AppError(
          422,
          'CATALOGUE_IMPORT_EMPTY',
          'The import has no valid new places.',
        );
      await tx.query(
        `INSERT INTO catalogue_places(city_id,data,geom,search_name)
         SELECT $1,row.data,${sql.pointSql("(row.data->>'longitude')", "(row.data->>'latitude')")},row.search
         FROM jsonb_to_recordset($2::jsonb) AS row(data jsonb,search text)`,
        [
          city,
          JSON.stringify(
            ready.map((data) => ({ data, search: searchName(data) })),
          ),
        ],
      );
      await tx.query(
        'UPDATE catalogue_imports SET applied_at=clock_timestamp() WHERE id=$1',
        [id],
      );
      await this.bump(tx, city);
      await this.audit(
        tx,
        actor,
        id,
        'CatalogueImport',
        'APPLY_CATALOGUE_IMPORT',
        { created: ready.length, skipped: checks.length - ready.length },
      );
      return {
        id,
        created: ready.length,
        skipped: checks.length - ready.length,
      };
    });
  }

  async releasePreview(city: string) {
    const {
      rows: [data],
    } = await this.db.query(
      `SELECT c.version,c.publication_version,c.active_release_id,
          count(p.id)::int AS draft_count,
          count(p.id) FILTER (WHERE p.approved)::int AS approved_count,
          (SELECT count(*)::int FROM catalogue_release_places r WHERE r.release_id=c.active_release_id
             AND NOT EXISTS (SELECT 1 FROM catalogue_suppressions s WHERE s.place_id=r.place_id)) AS published_count
       FROM catalogue_cities c LEFT JOIN catalogue_places p ON p.city_id=c.id WHERE c.id=$1 GROUP BY c.id`,
      [city],
    );
    if (!data) throw missing();
    return data;
  }

  async publish(
    actor: string,
    city: string,
    input: z.output<typeof publishInput>,
  ) {
    return this.mutate(actor, city, async (tx, current) => {
      if (
        current.version !== input.version ||
        current.publication_version !== input.publication_version
      )
        throw changed();
      const {
        rows: [count],
      } = await tx.query<{ count: number }>(
        'SELECT count(*)::int AS count FROM catalogue_places WHERE city_id=$1 AND approved',
        [city],
      );
      if (!count?.count || count.count > 5000)
        throw new AppError(
          422,
          'CATALOGUE_RELEASE_SIZE',
          'Approve between 1 and 5000 places for the pilot release.',
        );
      const {
        rows: [release],
      } = await tx.query<{ id: string }>(
        'INSERT INTO catalogue_releases(city_id,draft_version,place_count,reason) VALUES($1,$2,$3,$4) RETURNING id',
        [city, current.version, count.count, input.reason],
      );
      await tx.query(
        `INSERT INTO catalogue_release_places(city_id,release_id,place_id,geom,search_name,data)
         SELECT city_id,$2,id,geom,search_name,data FROM catalogue_places WHERE city_id=$1 AND approved`,
        [city, release!.id],
      );
      return this.activate(
        tx,
        actor,
        city,
        current,
        release!.id,
        input.reason,
        'PUBLISH_CATALOGUE_RELEASE',
      );
    });
  }

  async rollback(
    actor: string,
    city: string,
    id: string,
    input: z.output<typeof rollbackInput>,
  ) {
    return this.mutate(actor, city, async (tx, current) => {
      if (current.publication_version !== input.publication_version)
        throw changed();
      if (
        !(
          await tx.query(
            'SELECT 1 FROM catalogue_releases WHERE city_id=$1 AND id=$2',
            [city, id],
          )
        ).rowCount
      )
        throw missing();
      return this.activate(
        tx,
        actor,
        city,
        current,
        id,
        input.reason,
        'ROLLBACK_CATALOGUE_RELEASE',
      );
    });
  }

  async suppress(actor: string, city: string, id: string, reason: string) {
    return this.mutate(actor, city, async (tx) => {
      const result = await tx.query(
        `INSERT INTO catalogue_suppressions(place_id,reason) SELECT id,$3 FROM catalogue_places WHERE city_id=$1 AND id=$2
         ON CONFLICT(place_id) DO UPDATE SET reason=EXCLUDED.reason RETURNING place_id`,
        [city, id, reason],
      );
      if (!result.rowCount) throw missing();
      await this.audit(
        tx,
        actor,
        id,
        'CataloguePlace',
        'SUPPRESS_CATALOGUE_PLACE',
        { reason },
      );
      return { id };
    });
  }

  async correct(actor: string, input: z.output<typeof correctionInput>) {
    return this.db.transaction(async (tx) => {
      await requireActiveAccount(tx, actor);
      await tx.query('SELECT pg_advisory_xact_lock(720069,hashtext($1))', [
        actor,
      ]);
      const prior = (
        await tx.query<{ id: string; place_id: string; message: string }>(
          'SELECT id,place_id,message FROM catalogue_corrections WHERE reporter_id=$1 AND request_key=$2',
          [actor, input.request_key],
        )
      ).rows[0];
      if (prior) {
        if (
          prior.place_id !== input.place_id ||
          prior.message !== input.message
        )
          throw changed();
        return { id: prior.id };
      }
      await this.detail(input.place_id, tx);
      const {
        rows: [recent],
      } = await tx.query<{ count: number }>(
        "SELECT count(*)::int AS count FROM catalogue_corrections WHERE reporter_id=$1 AND created_at>now()-interval '1 day'",
        [actor],
      );
      if ((recent?.count ?? 0) >= 10)
        throw new AppError(
          429,
          'CATALOGUE_REPORT_LIMIT',
          'Try again tomorrow.',
        );
      const {
        rows: [saved],
      } = await tx.query<{ id: string }>(
        `INSERT INTO catalogue_corrections(place_id,reporter_id,request_key,message) VALUES($1,$2,$3,$4)
         ON CONFLICT(reporter_id,request_key) DO UPDATE SET request_key=EXCLUDED.request_key
           WHERE catalogue_corrections.place_id=EXCLUDED.place_id AND catalogue_corrections.message=EXCLUDED.message
         RETURNING id`,
        [input.place_id, actor, input.request_key, input.message],
      );
      if (!saved) throw changed();
      return saved;
    });
  }

  async decide(
    actor: string,
    city: string,
    id: string,
    decision: string,
    reason: string,
  ) {
    return this.mutate(actor, city, async (tx) => {
      const result = await tx.query(
        `UPDATE catalogue_corrections c SET decision=$3 FROM catalogue_places p
         WHERE c.id=$2 AND c.place_id=p.id AND p.city_id=$1 AND c.decision IS NULL RETURNING c.id`,
        [city, id, decision],
      );
      if (!result.rowCount) throw changed();
      await this.audit(
        tx,
        actor,
        id,
        'CatalogueCorrection',
        'DECIDE_CATALOGUE_CORRECTION',
        { decision, reason },
      );
      return { id };
    });
  }

  private async mutate<T>(
    actor: string,
    city: string,
    work: (tx: SqlClient, current: CityVersion) => Promise<T>,
  ) {
    return this.db.transaction(async (tx) => {
      await requireActiveAdmin(tx, actor);
      const current = (await tx.query<CityVersion>(sql.lockCity, [city]))
        .rows[0];
      if (!current) throw missing();
      const result = await work(tx, current);
      return result;
    });
  }
  private async batch(tx: SqlClient, city: string, id: string) {
    const {
      rows: [batch],
    } = await tx.query<{ candidates: PlaceInput[]; applied_at: Date | null }>(
      'SELECT candidates,applied_at FROM catalogue_imports WHERE city_id=$1 AND id=$2',
      [city, id],
    );
    if (!batch) throw missing();
    return batch;
  }
  private async checkGeometry(tx: SqlClient, city: string, data: PlaceInput) {
    const {
      rows: [result],
    } = await tx.query<{ valid: boolean }>(
      `SELECT bool_and(ST_Covers(c.boundary,${sql.pointSql('points.longitude', 'points.latitude')})) AS valid
       FROM catalogue_cities c CROSS JOIN jsonb_to_recordset($2::jsonb) AS points(longitude float8,latitude float8)
       WHERE c.id=$1`,
      [city, JSON.stringify([data, ...data.meeting_points])],
    );
    if (!result?.valid)
      throw new AppError(
        422,
        'CATALOGUE_OUTSIDE_CITY',
        'Place and meeting points must be inside this city.',
      );
  }
  private async candidateChecks(
    tx: SqlClient,
    city: string,
    data: PlaceInput[],
  ) {
    const seen = new Set<string>();
    const { rows } = await tx.query<{ inside: boolean; duplicate: boolean }>(
      `SELECT ST_Covers(c.boundary,${sql.pointSql('r.longitude', 'r.latitude')}) AS inside,
        EXISTS (SELECT 1 FROM catalogue_places p WHERE p.city_id=c.id AND (
         (r.external_id IS NOT NULL AND p.data->>'external_id'=r.external_id AND p.data->'source'->>'name'=r.source_name)
         OR (lower(p.data->>'name')=r.name AND ST_DWithin(p.geom::geography,${sql.pointSql('r.longitude', 'r.latitude')}::geography,100))
        )) AS duplicate
       FROM catalogue_cities c CROSS JOIN ROWS FROM(jsonb_to_recordset($2::jsonb)
         AS (longitude float8,latitude float8,name text,external_id text,source_name text))
         WITH ORDINALITY AS r(longitude,latitude,name,external_id,source_name,ordinal)
       WHERE c.id=$1 ORDER BY r.ordinal`,
      [
        city,
        JSON.stringify(
          data.map((p) => ({
            ...p,
            name: p.name.toLowerCase(),
            source_name: p.source.name,
          })),
        ),
      ],
    );
    return data.map((p, i) => {
      const key = p.external_id
        ? `external:${p.source.name}:${p.external_id}`
        : [
            normalizePlaceName(p.name),
            p.latitude.toFixed(4),
            p.longitude.toFixed(4),
          ].join('/');
      const status = !rows[i]?.inside
        ? 'OUTSIDE_CITY'
        : rows[i]?.duplicate || seen.has(key)
          ? 'DUPLICATE'
          : 'READY';
      seen.add(key);
      return { row: i + 1, name: p.name, status };
    });
  }
  private async activate(
    tx: SqlClient,
    actor: string,
    city: string,
    current: CityVersion,
    id: string,
    reason: string,
    action: string,
  ) {
    await tx.query(
      'UPDATE catalogue_cities SET active_release_id=$2,publication_version=publication_version+1 WHERE id=$1',
      [city, id],
    );
    await this.audit(tx, actor, id, 'CatalogueRelease', action, {
      city,
      previous: current.active_release_id,
      reason,
    });
    return { id, publication_version: current.publication_version + 1 };
  }
  private bump(tx: SqlClient, city: string) {
    return tx.query(
      'UPDATE catalogue_cities SET version=version+1 WHERE id=$1',
      [city],
    );
  }
  private audit(
    tx: SqlClient,
    actor: string,
    id: string,
    type: string,
    action: string,
    data?: Record<string, string | number | boolean | null | undefined>,
  ) {
    return insertUserLog(tx, {
      actor_id: actor,
      entity_id: id,
      entity_type: type,
      action,
      after_data: data,
    });
  }
}
