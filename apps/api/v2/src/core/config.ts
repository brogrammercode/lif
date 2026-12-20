import './environment.js';
import { z } from 'zod';
import { isIP } from 'node:net';
import {
  DEVELOPMENT_WEBHOOK_SECRET,
  DEVELOPMENT_ADMIN_WEB_ORIGINS,
  EXAMPLE_JWT_SECRET,
  EXAMPLE_WEBHOOK_SECRET,
  PRODUCTION_ADMIN_WEB_ORIGIN,
} from './constants.js';
const origin_list = z
  .string()
  .trim()
  .min(1)
  .refine(
    (input) =>
      input.split(',').every((entry) => {
        try {
          const origin = new URL(entry.trim());
          return (
            ['http:', 'https:'].includes(origin.protocol) &&
            !origin.username &&
            !origin.password &&
            origin.pathname === '/' &&
            !origin.search &&
            !origin.hash
          );
        } catch {
          return false;
        }
      }),
    'Provide exact HTTP or HTTPS origins separated by commas.',
  )
  .transform((input) =>
    [
      ...new Set(input.split(',').map((entry) => new URL(entry.trim()).origin)),
    ].join(','),
  );
const CONFIG_SCHEMA = z.object({
  NODE_ENV: z
    .enum(['development', 'test', 'production'])
    .default('development'),
  PORT: z.coerce.number().int().positive().max(65535).default(4001),
  DB_STRING: z.string().min(1),
  FCM_PROJECT_ID: z.string().regex(/^[a-z][a-z0-9-]{4,29}$/).optional(),
  FCM_SERVICE_ACCOUNT_JSON: z.string().min(1).optional(),
  JWT_SECRET: z.string().min(32),
  JWT_EXPIRES_IN: z
    .string()
    .regex(/^[1-9]\d*(?:ms|s|m|h|d|w|y)$/)
    .default('15m'),
  REFRESH_TOKEN_DAYS: z.coerce.number().int().positive().default(30),
  CORS_ORIGIN: z.union([z.literal('*'), origin_list]).default('*'),
  TRUSTED_PROXY_CIDRS: z
    .string()
    .trim()
    .default('')
    .transform((value) =>
      value ? value.split(',').map((entry) => entry.trim()) : [],
    )
    .refine(
      (entries) =>
        entries.every((entry) => {
          const [address, prefix, extra] = entry.split('/');
          const version = isIP(address ?? '');
          return (
            version !== 0 &&
            extra === undefined &&
            (prefix === undefined ||
              (/^\d+$/.test(prefix) &&
                Number(prefix) <= (version === 4 ? 32 : 128)))
          );
        }),
      'TRUSTED_PROXY_CIDRS must contain explicit proxy IP addresses or CIDR subnets.',
    ),
  GOOGLE_CLIENT_ID: z.string().default(''),
  MAIL_USER: z.union([z.literal(''), z.email()]).default(''),
  GOOGLE_APP_PASSWORD: z.string().default(''),
  SMTP_HOST: z.string().trim().min(1).default('smtp.gmail.com'),
  SMTP_PORT: z.coerce.number().int().positive().max(65535).default(587),
  SMTP_SECURE: z
    .enum(['true', 'false'])
    .default('false')
    .transform((value) => value === 'true'),
  MAIL_FROM_NAME: z.string().trim().min(1).default('1More Partner Program'),
  ADMIN_NOTIFICATION_ORIGIN: origin_list
    .refine((value) => !value.includes(','), 'Provide one admin panel origin.')
    .default(PRODUCTION_ADMIN_WEB_ORIGIN),
  GOOGLE_WEB_CLIENT_ID: z.string().default(''),
  CLOUDINARY_CLOUD_NAME: z
    .string()
    .trim()
    .regex(/^[a-zA-Z0-9_-]*$/)
    .default(''),
  CLOUDINARY_API_KEY: z.string().trim().default(''),
  CLOUDINARY_API_SECRET: z.string().trim().default(''),
  ADMIN_WEB_ORIGIN: origin_list.default(
    process.env.NODE_ENV === 'production' || process.env.VERCEL === '1'
      ? PRODUCTION_ADMIN_WEB_ORIGIN
      : DEVELOPMENT_ADMIN_WEB_ORIGINS,
  ),
  PAYMENT_WEBHOOK_SECRET: z
    .string()
    .min(16)
    .default(DEVELOPMENT_WEBHOOK_SECRET),
  RAZORPAY_WALLET_KEY_ID: z.string().trim().default(''),
  RAZORPAY_WALLET_KEY_SECRET: z.string().trim().default(''),
  RAZORPAY_WALLET_WEBHOOK_SECRET: z.string().trim().default(''),
  RAZORPAY_X_KEY_ID: z.string().trim().default(''),
  RAZORPAY_X_KEY_SECRET: z.string().trim().default(''),
  RAZORPAY_X_SOURCE_ACCOUNT: z.string().trim().default(''),
  PAYOUT_DETAILS_SECRET: z
    .union([z.literal(''), z.string().min(32)])
    .default(''),
  CLOUDFLARE_ACCOUNT_ID: z.string().trim().default(''),
  CLOUDFLARE_API_TOKEN: z.string().trim().default(''),
  CRON_SECRET: z.string().min(16).optional(),
});
const parsed_config = CONFIG_SCHEMA.safeParse(process.env);
if (!parsed_config.success) {
  const configuration_help =
    process.env.VERCEL === '1'
      ? 'Configure these variables in the API Vercel project Settings > Environment Variables for the deployment environment, then redeploy. No .env file is required.'
      : 'Provide valid process environment variables. A local .env file is optional for development.';
  throw new Error(
    `Invalid environment configuration: ${parsed_config.error.message}\n${configuration_help}`,
  );
}
const geocode: {
  primary: string;
  routing: string;
  catalogueRadiusMeters: number;
  fallback?: string;
  autocomplete?: string;
} = {
  primary: 'https://nominatim.openstreetmap.org',
  routing: 'https://router.project-osrm.org',
  catalogueRadiusMeters: 50,
};

export const config = { ...parsed_config.data, geocode };

if (config.NODE_ENV === 'production') {
  const example_secret_variables: string[] = [];
  if (config.JWT_SECRET === EXAMPLE_JWT_SECRET) {
    example_secret_variables.push('JWT_SECRET');
  }
  if (
    [DEVELOPMENT_WEBHOOK_SECRET, EXAMPLE_WEBHOOK_SECRET].includes(
      config.PAYMENT_WEBHOOK_SECRET,
    )
  ) {
    example_secret_variables.push('PAYMENT_WEBHOOK_SECRET');
  }
  if (example_secret_variables.length) {
    console.warn({
      event: 'EXAMPLE_SECRETS_CONFIGURED',
      variables: example_secret_variables,
      message:
        'API startup continues with the configured secrets. Public example secrets allow forged tokens or payment signatures; replace them with private values before production use.',
    });
  }
}
