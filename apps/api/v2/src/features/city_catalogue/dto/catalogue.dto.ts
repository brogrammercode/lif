import { z } from 'zod';
import { image_upload_schema } from '../../../infra/media/image_upload.js';
import { opaqueIdSchema } from '../../../common/dto/opaque-id.dto.js';

const label = z.string().trim().min(1).max(120);
const reason = z.string().trim().min(3).max(400);
const latitude = z.number().finite().min(-90).max(90);
const longitude = z.number().finite().min(-180).max(180);
const coordinate = z.tuple([longitude, latitude]);
const checkedRing = z
  .array(coordinate)
  .min(4)
  .max(2000)
  .refine(
    (ring) =>
      ring[0]![0] === ring.at(-1)![0] && ring[0]![1] === ring.at(-1)![1],
    'Close each polygon ring.',
  );
const polygon = z.array(checkedRing).min(1).max(8);
export const cityInput = z
  .object({
    slug: z
      .string()
      .regex(/^[a-z0-9]+(?:-[a-z0-9]+)*$/)
      .max(64),
    name: label,
    timezone: z
      .string()
      .max(80)
      .refine((tz) => {
        try {
          new Intl.DateTimeFormat('en', { timeZone: tz });
          return true;
        } catch {
          return false;
        }
      })
      .default('Asia/Kolkata'),
    boundary: z.discriminatedUnion('type', [
      z.object({ type: z.literal('Polygon'), coordinates: polygon }),
      z.object({
        type: z.literal('MultiPolygon'),
        coordinates: z.array(polygon).min(1).max(12),
      }),
    ]),
  })
  .strict();

export const placeCategories = [
  'station',
  'hospital',
  'school',
  'market',
  'shop',
  'landmark',
  'food',
  'other',
] as const;
const source = z
  .object({
    name: label,
    reference: z.string().trim().max(400).default(''),
    license: z.string().trim().max(120).default(''),
    attribution: z.string().trim().max(200).default(''),
    reuse_approved: z.boolean().default(false),
  })
  .strict()
  .transform((value) => {
    if (value.attribution) return value;
    const name = value.name.toLowerCase();
    if (name === 'openstreetmap')
      return { ...value, attribution: '© OpenStreetMap contributors' };
    if (name === 'geonames') return { ...value, attribution: 'GeoNames' };
    return value;
  });
const point = z
  .object({
    id: opaqueIdSchema.optional(),
    name: label,
    latitude,
    longitude,
    use: z.enum(['PICKUP', 'DROPOFF', 'BOTH']),
    note: z.string().trim().max(240).default(''),
    verified: z.boolean().default(false),
    evidence: z.string().trim().max(400).default(''),
  })
  .strict()
  .refine(
    (p) => !p.verified || p.evidence.length > 0,
    'Verified meeting points need evidence.',
  );
export const placeInput = z
  .object({
    external_id: z.string().trim().min(1).max(150).optional(),
    name: label,
    address: z.string().trim().min(1).max(250),
    locality: z.string().trim().max(100).default(''),
    aliases: z.array(label).max(16).default([]),
    category: z.enum(placeCategories),
    latitude,
    longitude,
    min_zoom: z.number().int().min(12).max(20).default(16),
    priority: z.number().int().min(0).max(100).default(50),
    precision: z
      .enum(['ROOFTOP', 'REPRESENTATIVE', 'STREET', 'LOCALITY', 'UNKNOWN'])
      .default('UNKNOWN'),
    source,
    meeting_points: z.array(point).max(12).default([]),
  })
  .strict();
export const placeWrite = placeInput.extend({
  marker_icon_upload: image_upload_schema.optional(),
  remove_marker_icon: z.boolean().optional(),
});
const version = z.number().int().min(1);
export const placeUpdate = z.object({ version, place: placeWrite }).strict();
export const reviewInput = z
  .object({ version, approved: z.boolean(), reason })
  .strict();
export const publishInput = z
  .object({
    version,
    publication_version: z.number().int().nonnegative(),
    reason,
  })
  .strict();
export const rollbackInput = z
  .object({ publication_version: z.number().int().nonnegative(), reason })
  .strict();
export const correctionInput = z
  .object({ place_id: opaqueIdSchema, request_key: z.uuid(), message: reason })
  .strict();
export const decisionInput = z
  .object({ decision: z.enum(['RESOLVED', 'REJECTED']), reason })
  .strict();
export const reasonInput = z.object({ reason }).strict();
export const importInput = z
  .object({
    source,
    rows: z
      .array(
        placeInput.omit({ source: true, meeting_points: true }).extend({
          place_id: opaqueIdSchema.optional(),
          code: z
            .string()
            .trim()
            .toUpperCase()
            .regex(/^L[1-9][0-9]{0,18}$/)
            .optional(),
          line: z.number().int().min(2).max(512000).optional(),
        }),
      )
      .min(1)
      .max(250),
  })
  .strict();
export const pageQuery = z
  .object({ page: z.coerce.number().int().min(1).max(10000).default(1) })
  .strict();
const queryCoordinate = (schema: typeof latitude) =>
  z.preprocess(
    (value) =>
      typeof value === 'string' && value.trim() ? Number(value) : value,
    schema,
  );
export const cityQuery = z
  .object({
    latitude: queryCoordinate(latitude),
    longitude: queryCoordinate(longitude),
  })
  .strict();
export const searchQuery = cityQuery.extend({
  q: z.string().trim().min(2).max(150),
  city_id: opaqueIdSchema.optional(),
  limit: z.coerce.number().int().min(1).max(25).default(12),
});
export const viewportQuery = z
  .object({
    west: queryCoordinate(longitude),
    east: queryCoordinate(longitude),
    south: queryCoordinate(latitude),
    north: queryCoordinate(latitude),
    zoom: z.coerce.number().min(0).max(24),
  })
  .strict()
  .refine(
    (b) => b.west !== b.east && b.south < b.north,
    'Choose a valid map area.',
  );
export const catalogueReference = z
  .object({
    place_id: opaqueIdSchema,
    release_id: opaqueIdSchema,
    meeting_point_id: opaqueIdSchema.optional(),
  })
  .strict();
export type CatalogueReference = z.output<typeof catalogueReference>;
export type PlaceInput = z.output<typeof placeInput>;
export type CityInput = z.output<typeof cityInput>;
