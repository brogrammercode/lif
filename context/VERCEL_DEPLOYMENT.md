# Vercel deployment

Geocoding and routing provider URLs are in the [common API config](../apps/api/v2/src/core/config.ts). Vercel needs no environment entries for them. The API build ships the GeoNames India snapshot alongside the compiled geocode module and searches it when the 1More catalogue has no match. Reverse lookups are cached per running API instance. General street-address autocomplete needs an approved provider for coverage beyond the catalogue and snapshot. [Snapshot source and refresh](../apps/api/v2/src/features/geocode/data/README.md) · [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/)

## Projects

Import this repository as **two separate Vercel projects**:

| Project | Root directory | Preset | Node | Build | Output |
| --- | --- | --- | --- | --- | --- |
| API | `apps/api/v2` | NestJS | 24.x | `npm run build` | Managed by NestJS preset |
| Admin | `apps/admin/v1` | Vite | 24.x | `npm run build` | `dist` |

Both roots have `vercel.json`, an npm lockfile and `npm ci` installation. Gym's configurations were reviewed. API V2 uses Vercel's native NestJS support and existing `src/main.ts`, adapting Gym's single-entry API approach. Admin uses Gym's SPA fallback pattern and preserves the local Google popup header.

The API install command is `npm ci --include=dev`: Nest CLI and TypeScript are build dependencies. This explicitly includes them even with `NODE_ENV=production` or an npm omit setting. Keep the API Root Directory set to `apps/api/v2` so Vercel reads this configuration. If a previous deployment failed with `nest: command not found`, redeploy the updated commit without the old build cache. [npm include behavior](https://docs.npmjs.com/cli/v11/commands/npm-ci/#include).

`src/main.ts` creates the Nest application with a direct `@nestjs/core` import, then applies the shared configuration from `bootstrap.ts`. This import also survives compilation into `dist/src/main.js`. Vercel's Nest builder checks the entry file itself for that import; delegating all Nest creation to another module caused `No entrypoint found which imports nestjs`. The existing `create_application` helper uses the same configuration for other callers. [Nest builder source](https://github.com/vercel/vercel/blob/main/packages/nestjs/src/build.ts).

API V2 runs as native ES modules: `package.json` declares `type: module` and TypeScript uses `module: NodeNext` with `moduleResolution: NodeNext`. Installed NestJS 12 packages are ES modules; compiling API imports to CommonJS `require()` caused `ERR_REQUIRE_ESM` in Vercel's runtime. Keep the package type and compiler settings aligned, retain relative `.js` import extensions, and preload the existing unit-test environment with Node's `--import` option. [TypeScript NodeNext module rules](https://www.typescriptlang.org/docs/handbook/modules/reference.html#node16-node18-node20-nodenext).

## API environment and Prisma

Configure the API project's Production/Preview environment:

No `.env` file is required or loaded on Vercel. API runtime and Prisma use the variables provided by the hosting process. Local `.env` loading is optional and only enabled outside production/Vercel.

- `NODE_ENV=production`, `DB_STRING` pointing to the intended reachable PostgreSQL database.
- Private `JWT_SECRET` (at least 32 characters) and real `PAYMENT_WEBHOOK_SECRET`.
- `GOOGLE_WEB_CLIENT_ID` and, where applicable, `GOOGLE_CLIENT_ID`.
- `ADMIN_WEB_ORIGIN`: exact admin HTTPS origin(s), comma-separated. When unset, production/Vercel defaults to `https://adminonemore.vercel.app`; development defaults to localhost/127.0.0.1 on port 5173. Explicit values replace these defaults. Add preview admin origins explicitly when needed.
- `CORS_ORIGIN`: intended frontend origins.
- Cloudinary cloud name, API key and API secret for uploads.
- Other optional values from `.env.example`. `TRUSTED_PROXY_CIDRS` is an explicit proxy peer allowlist, empty by default.

### Example-secret production warning

The earlier `Configure a private JWT signing secret in production` and `Configure a private payment webhook secret in production` errors are now nonfatal. With public example values (or the development webhook default), API startup continues and logs `EXAMPLE_SECRETS_CONFIGURED` with variable names only. Existing configured signing values, JWT verification, and payment signature verification remain in use. Missing/structurally invalid configuration still fails validation.

Public example secrets allow forged authentication tokens or payment signatures. In the **API project's Settings > Environment Variables**, replace `JWT_SECRET` and `PAYMENT_WEBHOOK_SECRET` with private values before production use (Production and Preview as applicable). Do not put secrets in `vercel.json` or source control.

Generate a private JWT value locally and paste it directly into Vercel, without sharing it in chat:

```powershell
node --input-type=module -e "import { randomBytes } from 'node:crypto'; console.log(randomBytes(48).toString('hex'))"
```

Set `PAYMENT_WEBHOOK_SECRET` to the actual secret shared with the service signing payment callbacks. If that integration is yours, generate a separate value with the same command and configure it on both ends. Keep both values persistent; do not generate them at application startup. After changing Vercel variables, create a new deployment; existing deployments retain their previous configuration. [Vercel environment variables](https://vercel.com/docs/environment-variables).

The API build verifies PostgreSQL-only runtime imports and compiles Nest.

```text
npm run build:compile
```

Production and Preview builds do not connect to or change the database. When a release includes migrations, run `npm run prisma:deploy` once against the intended database before deploying the API code. Set `DB_DIRECT_STRING` in the migration environment to the provider's direct URL for the same database and schema as `DB_STRING`. Prisma CLI falls back to `DB_STRING` when the direct URL is absent. Keep the pooled `DB_STRING` for runtime traffic. `npm run build:compile` bundles the HTML sanitizer and compiles Nest. Prisma Client is used by development seeds and test fixtures.

Use committed migrations for a fresh database and for releases with schema changes. They preserve SQL backfills such as category fare migration 0013. The standalone `prisma:push` command remains available for local schema prototyping. The development seed creates sample accounts. Use `admin:grant -- --email <approved-google-email>` when initial production administrator provisioning is needed.

The Vercel build of `9b456f0` failed with `P1002` while waiting for Prisma's PostgreSQL advisory lock over the Neon pooler. The build now leaves schema changes to the migration step, which retains advisory locking. [Prisma migration locking](https://www.prisma.io/docs/orm/v6/prisma-migrate/workflows/development-and-production) · [Prisma with Neon](https://www.prisma.io/docs/orm/v6/overview/databases/neon)

## Admin environment and API routing

Set in the **Admin project's** Vercel environment:

```dotenv
VITE_API_BASE_URL=/api/v2
VITE_GOOGLE_CLIENT_ID=<same-web-client-id-as-the-api>
```

The API project's confirmed domain is `https://apionemore.vercel.app`. Admin's `vercel.json` rewrites `/api/:path*` to `https://apionemore.vercel.app/api/:path*`, before the SPA fallback. Update that destination if the API domain changes. Preview admin deployments use this same backend unless you configure a separate rewrite destination.

The platform rewrite retains the API path and proxies requests to the backend without browser redirects. Local Vite development keeps its existing proxy.

The browser calls `/api/v2` on the admin domain, preserving the Secure, HttpOnly, SameSite=Strict refresh cookie flow. Align API `ADMIN_WEB_ORIGIN` and Google's authorized JavaScript origins with the real admin origin. Mobile Google sign-in uses GIS redirect mode through `/api/v2/admin/auth/google/redirect`; add `https://adminonemore.vercel.app/api/v2/admin/auth/google/redirect` to the Google Web OAuth client's authorized redirect URIs. An absolute cross-site browser API URL is not a replacement for this rewrite.

Production admin builds always use `/api/v2` on their own origin; `VITE_API_BASE_URL` is a development override only. A stale value such as `https://apionemore.vercel.app` previously caused browser requests to `/admin/auth/google` without the API prefix and bypassed the cookie proxy. The corrected production request is `https://adminonemore.vercel.app/api/v2/admin/auth/google`, forwarded by the existing rewrite to `https://apionemore.vercel.app/api/v2/admin/auth/google`. Deploy the updated admin build to apply this fix. For this deployment, API `ADMIN_WEB_ORIGIN` must include `https://adminonemore.vercel.app`, and Google must allow that JavaScript origin.

For `403 ORIGIN_NOT_ALLOWED` on admin sign-in, check the **API project's** `ADMIN_WEB_ORIGIN`, not only `CORS_ORIGIN` or the admin project's environment. Set it to `https://adminonemore.vercel.app` (plus any deliberately allowed admin origins), or remove an obsolete override to use the production default, then redeploy the API. This value is the frontend origin, not the API origin, and has no `/login` path. The guard logs `ADMIN_ORIGIN_REJECTED` with the received origin and exact allowed origins for diagnosis. It continues rejecting missing origins, other domains, and unlisted preview sites.

The API uses `@vercel/functions` `waitUntil` for post-response audit writes. Audit completion is registered before the response so the invocation can stay alive until it settles. Function timeout/database failures can still leave a pending audit record.

## Limits and checks

Vercel's 4.5 MB Function request cap is lower than the largest current 5 MB image encoded in JSON/base64. Use smaller files (about 3 MB or less before base64) for uploads on this deployment. Increasing Nest's body limit cannot bypass the platform cap; supporting the full existing input limit requires a separate upload/compression change.

Use `npm run build` to verify the API runtime dependency check and compilation. Use `prisma migrate status` with the intended direct connection to check for pending migrations before release.

References: [NestJS](https://vercel.com/docs/frameworks/backend/nestjs), [Vite SPA routing](https://vercel.com/docs/frameworks/frontend/vite), [rewrites](https://vercel.com/docs/routing/rewrites), [background tasks](https://vercel.com/docs/functions/functions-api-reference/vercel-functions-package), [Prisma db push](https://www.prisma.io/docs/cli/db/push), [Function limits](https://vercel.com/docs/functions/limitations).
