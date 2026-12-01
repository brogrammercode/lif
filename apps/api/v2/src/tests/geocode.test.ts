import assert from 'node:assert/strict';
import { afterEach, it, mock } from 'node:test';
import { AppError } from '../core/error.js';
import { config } from '../core/config.js';
import { GeocodeService } from '../features/geocode/geocode.service.js';
import {
  reverse_schema,
  route_schema,
} from '../features/geocode/dto/geocode.dto.js';
const { driving_route, reverse_geocode, search_places } = new GeocodeService();

const input = {
  from_latitude: 12.9,
  from_longitude: 77.5,
  to_latitude: 12.91,
  to_longitude: 77.51,
};
const place = {
  lat: '12.9',
  lon: '77.5',
  display_name: 'Fixture address',
  address: { city: 'Fixture city' },
};
const route = {
  code: 'Ok',
  routes: [
    {
      distance: 1000.4,
      duration: 120.2,
      geometry: {
        coordinates: [
          [77.5, 12.9],
          [77.51, 12.91],
        ],
      },
    },
  ],
};
const respond = (value: unknown) =>
  mock.method(globalThis, 'fetch', async () => Response.json(value));
const hasCode = (code: string) => (error: unknown) =>
  error instanceof AppError && error.error_code === code;
afterEach(() => mock.restoreAll());

it('rejects blank and nonnumeric coordinate inputs while preserving zero coordinates', () => {
  for (const value of ['', '  ', null, false, true, [], ['0']]) {
    assert.equal(
      reverse_schema.safeParse({ latitude: value, longitude: '0' }).success,
      false,
    );
    assert.equal(
      route_schema.safeParse({ ...input, from_latitude: value }).success,
      false,
    );
  }
  assert.deepEqual(reverse_schema.parse({ latitude: '0', longitude: 0 }), {
    latitude: 0,
    longitude: 0,
  });
});

it('preserves valid geocoding records and empty searches', async () => {
  respond([place]);
  assert.deepEqual(await search_places({ q: 'Fixture city', limit: 5 }), [
    place,
  ]);
  mock.restoreAll();
  respond([]);
  assert.deepEqual(await search_places({ q: 'Fixture city', limit: 5 }), []);
});

it('maps network and invalid JSON failures to provider errors', async () => {
  mock.method(globalThis, 'fetch', async () => {
    throw new Error('Connection interrupted');
  });
  await assert.rejects(
    search_places({ q: 'Fixture city', limit: 5 }),
    hasCode('GEOCODE_PROVIDER_ERROR'),
  );
  mock.restoreAll();
  mock.method(
    globalThis,
    'fetch',
    async () => new Response('<html>upstream failure</html>'),
  );
  await assert.rejects(driving_route(input), hasCode('ROUTING_PROVIDER_ERROR'));
});

it('rejects malformed and out-of-range geocoding coordinates', async () => {
  respond([{ ...place, lat: '100' }]);
  await assert.rejects(
    search_places({ q: 'Fixture city', limit: 5 }),
    hasCode('GEOCODE_PROVIDER_ERROR'),
  );
});

it('distinguishes a missing reverse address from a provider failure', async () => {
  respond({ error: 'Unable to geocode' });
  await assert.rejects(
    reverse_geocode({ latitude: 0, longitude: 0 }),
    hasCode('GEOCODE_NOT_FOUND'),
  );
});

it('shares concurrent reverse lookups and serves an exact cached address during a provider outage', async (t) => {
  const service = new GeocodeService();
  const lookup = { latitude: 12.9, longitude: 77.5 };
  const clock = t.mock.method(Date, 'now', () => 1800000000000);
  let available = true;
  const fetch = mock.method(globalThis, 'fetch', async () =>
    available ? Response.json(place) : new Response(null, { status: 429 }),
  );
  assert.deepEqual(
    await Promise.all([
      service.reverse_geocode(lookup),
      service.reverse_geocode(lookup),
    ]),
    [place, place],
  );
  assert.equal(fetch.mock.callCount(), 1);
  clock.mock.mockImplementation(() => 1800000000000 + 16 * 60_000);
  available = false;
  assert.deepEqual(await service.reverse_geocode(lookup), place);
  await assert.rejects(
    service.reverse_geocode({ ...lookup, latitude: 13 }),
    hasCode('GEOCODE_PROVIDER_ERROR'),
  );
  assert.equal(fetch.mock.callCount(), 2);
});

it('uses the configured reverse fallback when the primary returns an upstream error', async (t) => {
  const original = config.GEOCODE_FALLBACK_BASE_URL;
  config.GEOCODE_FALLBACK_BASE_URL = 'https://fallback.example.test';
  t.after(() => {
    config.GEOCODE_FALLBACK_BASE_URL = original;
  });
  const fetch = mock.method(globalThis, 'fetch', async (url: URL) =>
    url.origin === config.GEOCODE_FALLBACK_BASE_URL
      ? Response.json(place)
      : new Response(null, { status: 503 }),
  );
  assert.deepEqual(
    await new GeocodeService().reverse_geocode({
      latitude: 12.9,
      longitude: 77.5,
    }),
    place,
  );
  assert.equal(fetch.mock.callCount(), 2);
});

it('returns validated route geometry and integer measurements', async () => {
  respond(route);
  const result = await driving_route(input);
  assert.equal(result.distance_m, 1000);
  assert.equal(result.duration_s, 120);
});

it('rejects null route responses and impossible coordinates', async () => {
  respond(null);
  await assert.rejects(driving_route(input), hasCode('ROUTING_PROVIDER_ERROR'));
  mock.restoreAll();
  respond({
    code: 'Ok',
    routes: [
      {
        ...route.routes[0],
        geometry: {
          coordinates: [
            [999, 12.9],
            [77.5, 12.91],
          ],
        },
      },
    ],
  });
  await assert.rejects(driving_route(input), hasCode('ROUTING_PROVIDER_ERROR'));
});

it('returns an addressable no-route error', async () => {
  respond({ code: 'NoRoute' });
  await assert.rejects(driving_route(input), hasCode('ROUTE_NOT_FOUND'));
});

it('keeps tiny positive routes within the integer contract', async () => {
  respond({
    code: 'Ok',
    routes: [{ ...route.routes[0], distance: 0.2, duration: 0.3 }],
  });
  const result = await driving_route(input);
  assert.equal(result.distance_m, 1);
  assert.equal(result.duration_s, 1);
});

it('accepts ordinary OSRM legs without steps and requests maneuvers only for navigation', async () => {
  respond({
    code: 'Ok',
    routes: [
      {
        ...route.routes[0],
        legs: [{ summary: '', distance: 1000, duration: 120 }],
      },
    ],
  });
  const quote = await driving_route(input);
  assert.equal(quote.distance_m, 1000);
  assert.equal('steps' in quote, false);
  mock.restoreAll();
  const step = {
    name: 'Station Road',
    distance: 1000,
    duration: 120,
    maneuver: { type: 'depart', location: [77.5, 12.9] },
    geometry: route.routes[0]!.geometry,
  };
  const fetch = respond({
    code: 'Ok',
    routes: [{ ...route.routes[0], legs: [{ steps: [step] }] }],
  });
  const navigation = await driving_route(input, true);
  assert.equal(navigation.steps?.[0]?.name, 'Station Road');
  assert.match(String(fetch.mock.calls[0]?.arguments[0]), /steps=true/);
});
