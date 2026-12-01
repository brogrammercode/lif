import { z } from 'zod';
import { opaqueIdSchema } from '../../../common/dto/opaque-id.dto.js';
import { image_upload_schema } from '../../../infra/media/image_upload.js';

const latitude = z.number().min(-90).max(90);
const longitude = z.number().min(-180).max(180);
const coordinateQuery = (bounds: z.ZodNumber) =>
  z.string().trim().min(1).transform(Number).pipe(bounds).optional();
const page = z.coerce.number().int().min(1).max(1000).default(1);

export const homeQuery = z
  .object({
    latitude: coordinateQuery(latitude),
    longitude: coordinateQuery(longitude),
  })
  .refine((value) => (value.latitude == null) === (value.longitude == null));

export const pageQuery = z.object({ page });
export const offerListQuery = pageQuery.extend({
  kind: z.enum(['BANNER', 'COUPON']).default('BANNER'),
});
export const leaderboardQuery = pageQuery.extend({
  period: z.enum(['weekly', 'monthly', 'yearly']).default('weekly'),
});
export const adminLeaderboardQuery = leaderboardQuery
  .extend({
    role: z.enum(['RIDER', 'DRIVER']).default('RIDER'),
    period_start: z.iso.date().optional(),
  })
  .refine(
    ({ period, period_start: start }) =>
      !start ||
      (period === 'monthly'
        ? start.endsWith('-01')
        : period === 'yearly' && start.endsWith('-01-01')),
    { path: ['period_start'] },
  );
export type AdminLeaderboardQuery = z.output<typeof adminLeaderboardQuery>;

export const offerRoutes = [
  'my-rides',
  'saved-places',
  'profile',
  'help',
  'partner-program',
  'leaderboard',
] as const;
const userIds = z
  .array(opaqueIdSchema)
  .max(500)
  .default([])
  .transform((ids) => [...new Set(ids)]);
const imageUrl = z
  .url({ protocol: /^https$/ })
  .max(1500)
  .refine((url) => {
    const parsed = new URL(url);
    return !parsed.username && !parsed.password;
  }, 'Choose a public HTTPS image URL.');
const revision = z.number().int().positive();
const imageUploads = z.array(image_upload_schema).max(8).default([]);
// Coupon values are entered as decimal currency units. Check precision in
// cents with a small floating-point tolerance instead of `multipleOf(0.01)`,
// which can reject ordinary values such as 1.15 after JSON number parsing.
const currencyValue = z
  .number()
  .positive()
  .max(9_999_999_999.99)
  .refine((value) => {
    const cents = value * 100;
    return Math.abs(cents - Math.round(cents)) < 1e-7;
  }, 'Use no more than two decimal places.');
const couponFields = z
  .object({
    code: z
      .string()
      .trim()
      .toUpperCase()
      .min(3)
      .max(32)
      .regex(
        /^[A-Z0-9][A-Z0-9_-]*$/,
        'Use letters, numbers, hyphens or underscores.',
      ),
    role: z.enum(['RIDER', 'DRIVER', 'BOTH']),
    mode: z.enum(['PERCENT', 'FIXED']),
    value: currencyValue,
    expiresAt: z.iso.datetime(),
    limit: z.number().int().positive().max(1_000_000).nullable(),
    accountLimit: z.number().int().positive().max(1_000_000).nullable(),
  })
  .strict()
  .refine((coupon) => coupon.mode !== 'PERCENT' || coupon.value <= 100, {
    path: ['value'],
    message: 'Percentage discounts cannot exceed 100%.',
  });
const fields = z
  .object({
    title: z.string().trim().min(1).max(100),
    enabled: z.boolean().default(false),
    audienceType: z.enum(['ALL', 'SELECTED']).default('ALL'),
    selectedUserIds: userIds,
    blacklistedUserIds: userIds,
    isLocationBased: z.boolean().default(false),
    locations: z
      .array(
        z
          .object({
            latitude,
            longitude,
            radiusKm: z.number().positive().max(500),
          })
          .strict(),
      )
      .max(20)
      .default([]),
    images: z
      .array(imageUrl)
      .max(8)
      .default([])
      .transform((images) => [...new Set(images)]),
    route: z.enum(offerRoutes),
    kind: z.enum(['BANNER', 'COUPON']).default('BANNER'),
    coupon: couponFields.nullable().default(null),
  })
  .strict();

const writeFields = fields.extend({ image_uploads: imageUploads });

function validateOffer(
  input: z.output<typeof writeFields>,
  context: z.RefinementCtx,
) {
  if ((input.kind === 'COUPON') !== Boolean(input.coupon))
    context.addIssue({
      code: 'custom',
      path: ['coupon'],
      message: 'Add coupon settings for a coupon.',
    });
  if (input.isLocationBased && !input.locations.length)
    context.addIssue({
      code: 'custom',
      path: ['locations'],
      message: 'Add at least one coverage area.',
    });
  const imageCount = input.images.length + input.image_uploads.length;
  if (imageCount > 8)
    context.addIssue({
      code: 'custom',
      path: ['image_uploads'],
      message: 'Use up to eight banner images.',
    });
  const bytes = input.image_uploads.reduce((total, image) => {
    const data = image.data_url.slice(image.data_url.indexOf(',') + 1);
    return total + Buffer.byteLength(data, 'base64');
  }, 0);
  if (bytes > 3 * 1024 * 1024)
    context.addIssue({
      code: 'custom',
      path: ['image_uploads'],
      message: 'Use up to 3 MB of new images per save.',
    });
  if (input.enabled && !imageCount)
    context.addIssue({
      code: 'custom',
      path: ['images'],
      message: 'Add an image to publish the offer.',
    });
  if (
    input.enabled &&
    input.audienceType === 'SELECTED' &&
    !input.selectedUserIds.length
  )
    context.addIssue({
      code: 'custom',
      path: ['selectedUserIds'],
      message: 'Add at least one selected user.',
    });
}
export const offerCreate = writeFields.superRefine(validateOffer);
export const offerUpdate = writeFields
  .extend({ revision })
  .superRefine(validateOffer);
export const offerImage = z
  .object({ revision, image_upload: image_upload_schema })
  .strict();
export type HomeQuery = z.output<typeof homeQuery>;
export type LeaderboardQuery = z.output<typeof leaderboardQuery>;
export type OfferInput = z.output<typeof fields>;
export type OfferWrite = z.output<typeof offerCreate>;
export type OfferWriteUpdate = z.output<typeof offerUpdate>;
export type OfferUpdate = OfferInput & { revision: number };
export type OfferImage = z.output<typeof offerImage>;
export type OfferList = z.output<typeof offerListQuery>;
export const chooseRideCoupon = z
  .object({
    coupon_id: opaqueIdSchema.nullable().optional(),
    coupon_code: z.string().trim().min(3).max(32).optional(),
  })
  .strict()
  .refine(
    ({ coupon_id, coupon_code }) =>
      coupon_id !== undefined || coupon_code !== undefined,
    'Choose a coupon or clear the current one.',
  )
  .refine(
    ({ coupon_id, coupon_code }) => !(coupon_id != null && coupon_code != null),
    'Choose a coupon ID or code, not both.',
  );
