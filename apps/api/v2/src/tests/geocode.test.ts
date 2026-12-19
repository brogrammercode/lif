import assert from 'node:assert/strict';
import { afterEach, it, mock } from 'node:test';
import { AppError } from '../core/error.js';
import { config } from '../core/config.js';
import {
  decodeDigipin,
  encodeDigipin,
  normalizeDigipin,
} from '../common/digipin.js';
import { catalogueAddress } from '../features/city_catalogue/catalogue-address.js';
import { GeocodeService } from '../features/geocode/geocode.service.js';
import { GeocodeController } from '../features/geocode/geocode.controller.js';
import type { CityCatalogueRepository } from '../features/city_catalogue/city-catalogue.repository.js';
import {
  reverse_schema,
  route_schema,
} from '../features/geocode/dto/geocode.dto.js';
const { driving_route, reverse_geocode, search_places } = new GeocodeService();

it('formats a curated address once, preserving its components and PIN', () => {
  assert.equal(
    catalogueAddress(
      {
        name: 'Lady Luck',
        address: 'Barari, Bhagalpur, Bihar, 812003',
      },
      'Bhagalpur',
    ),
    'Lady Luck Barari, Bhagalpur, Bihar 812003',
  );
  assert.equal(
    catalogueAddress(
      {
        name: 'Lady Luck',
        address: 'Lady Luck Barari, Bhagalpur, Bihar 812003',
      },
      'Bhagalpur',
    ),
    'Lady Luck Barari, Bhagalpur, Bihar 812003',
  );
  assert.equal(
    catalogueAddress({ name: 'Lady Luck', address: 'Barari' }, 'Bhagalpur'),
    'Lady Luck Barari, Bhagalpur',
  );
});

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
const account = {
  auth: { user_id: 'fixture', role: 'RIDER', token_type: 'access' as const },
};

it('matches official DIGIPIN examples, cell centres and grid edges', () => {
  for (const [latitude, longitude, code] of [
    [13.11179621, 80.20264269, '4T396F42L7'],
    [25.245, 86.984, '22M57887MM'],
    [2.5, 63.5, 'LLLLLLLLLL'],
    [38.5, 99.5, '8888888888'],
    [11.5, 72.5, '4LLLLLLLLL'],
  ] as const) {
    assert.equal(encodeDigipin(latitude, longitude), code);
    const cell = decodeDigipin(code)!;
    assert.equal(encodeDigipin(cell.latitude, cell.longitude), code);
  }
  const bengaluru = decodeDigipin('4P3JK852C9')!;
  assert.equal(bengaluru.latitude.toFixed(6), '12.971601');
  assert.equal(bengaluru.longitude.toFixed(6), '77.594584');
  assert.equal(normalizeDigipin('DIGIPIN: 4t3 96f4 2l7'), '4T396F42L7');
  assert.equal(normalizeDigipin('4T3-96F-42L7'), '4T396F42L7');
  assert.equal(decodeDigipin('4T396F42L0'), null);
  assert.equal(decodeDigipin('Lady Luck'), null);
  assert.equal(encodeDigipin(38.5001, 99.5), null);
  assert.equal(encodeDigipin(NaN, 85), null);
});

it('decodes a pasted DIGIPIN before reaching the database or geocoder', async () => {
  const provider = mock.method(globalThis, 'fetch', async () => {
    throw new Error('DIGIPIN decode must stay local');
  });
  const catalogue = { searchLocations: mock.fn() };
  const controller = new GeocodeController(
    new GeocodeService(),
    catalogue as unknown as CityCatalogueRepository,
  );
  const input = { q: '4T3 96F4 2L7', limit: 5, suggest: true };
  const { data } = await controller.search(input, account);
  const cell = decodeDigipin('4T396F42L7')!;
  assert.deepEqual(data, [
    {
      lat: String(cell.latitude),
      lon: String(cell.longitude),
      display_name: cell.code,
      digipin: cell.code,
      address_level: 'digipin',
    },
  ]);
  assert.equal(provider.mock.callCount(), 0);
  assert.equal(catalogue.searchLocations.mock.callCount(), 0);
  assert.deepEqual((await controller.search(input, {})).data, []);
});

it('serves a published place ahead of the provider and keeps its booking reference', async () => {
  const curated = {
    ...place,
    catalogue_place_id: 'place-1',
    release_id: 'release-1',
  };
  const catalogue = {
    searchLocations: async () => [curated],
  } as unknown as CityCatalogueRepository;
  const upstream = mock.method(
    globalThis,
    'fetch',
    async () => new Response(null, { status: 403 }),
  );
  const controller = new GeocodeController(new GeocodeService(), catalogue);
  const result = await controller.search(
    { q: 'Barari', limit: 5, suggest: true },
    account,
  );
  assert.deepEqual(result.data[0], curated);
  assert.ok(
    result.data.slice(1).some((item) => item.attribution === 'GeoNames'),
  );
  assert.deepEqual(
    (await controller.search({ q: 'Barari', limit: 5, suggest: true }, {}))
      .data,
    [],
  );
  assert.equal(upstream.mock.callCount(), 0);
  assert.deepEqual(
    (await controller.search({ q: 'Zqx Fixture', limit: 5 }, account)).data,
    [curated],
  );
});

it('skips public autocomplete and keeps search usable when the provider rejects a request', async (t) => {
  const original = config.geocode.autocomplete;
  const fallback = config.geocode.fallback;
  config.geocode.autocomplete = 'https://nominatim.openstreetmap.org';
  config.geocode.fallback = undefined;
  t.after(() => {
    config.geocode.autocomplete = original;
    config.geocode.fallback = fallback;
  });
  const catalogue = {
    searchLocations: async () => [],
  } as unknown as CityCatalogueRepository;
  const upstream = mock.method(
    globalThis,
    'fetch',
    async () => new Response(null, { status: 403 }),
  );
  const controller = new GeocodeController(new GeocodeService(), catalogue);
  assert.deepEqual(
    (
      await controller.search(
        { q: 'Zqx Fixture', limit: 5, suggest: true },
        account,
      )
    ).data,
    [],
  );
  assert.equal(upstream.mock.callCount(), 0);
  assert.deepEqual(
    (await controller.search({ q: 'Zqx Fixture', limit: 5 }, account)).data,
    [],
  );
  await controller.search({ q: 'Zqx Other Fixture', limit: 5 }, account);
  assert.equal(upstream.mock.callCount(), 1);
});

it('tries the configured fallback for submitted address search', async (t) => {
  const original = config.geocode.fallback;
  config.geocode.fallback = 'https://search-fallback.example.test';
  t.after(() => {
    config.geocode.fallback = original;
  });
  mock.method(globalThis, 'fetch', async (url: URL) =>
    url.origin === config.geocode.fallback
      ? Response.json([place])
      : new Response(null, { status: 403 }),
  );
  assert.deepEqual(
    await new GeocodeService().search_places({ q: 'Zqx Fixture', limit: 5 }),
    [place],
  );
});

it('finds Barari and Bhagalpur from bundled data when catalogue and upstream are unavailable', async () => {
  const catalogue = {
    searchLocations: async () => [],
  } as unknown as CityCatalogueRepository;
  const upstream = mock.method(globalThis, 'fetch', async () => {
    throw new Error('offline');
  });
  const controller = new GeocodeController(new GeocodeService(), catalogue);
  const input = { limit: 5, latitude: 25.26, longitude: 87.02, suggest: true };
  const barari = await controller.search(
    { ...input, q: 'Barari Bhagalpur' },
    account,
  );
  assert.match(barari.data[0]?.display_name ?? '', /^Barari, Bhagalpur, Bihar/);
  const station = barari.data.find((place) =>
    place.display_name.includes('Railroad Station'),
  );
  assert.ok(station && 'attribution' in station);
  assert.equal(station.attribution, 'GeoNames');
  assert.match(
    station?.display_name ?? '',
    /Barari Railroad Station, Bhagalpur, Bihar/,
  );
  assert.equal(station?.lat, '25.26931');
  assert.equal(station?.lon, '87.02717');
  const city = await controller.search({ ...input, q: 'Bhagalpur' }, account);
  assert.ok(
    city.data.some((result) => /Bhagalpur, Bihar/.test(result.display_name)),
  );
  assert.equal(upstream.mock.callCount(), 0);
});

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
  const submitted = mock.method(globalThis, 'fetch', async (_url: URL) =>
    Response.json([place]),
  );
  assert.deepEqual(await search_places({ q: 'Fixture city', limit: 5 }), [
    place,
  ]);
  assert.equal(
    String(submitted.mock.calls[0]?.arguments[0]).split('?')[0],
    'https://nominatim.openstreetmap.org/search',
  );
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

it('uses published pins first and preserves dragged coordinates for normal provider results', async () => {
  const curated = { ...place, catalogue_place_id: 'published' };
  const catalogue = {
    reverseLocation: async (latitude: number) =>
      latitude === 12.9 ? curated : null,
  } as unknown as CityCatalogueRepository;
  const fetch = respond(place);
  const controller = new GeocodeController(new GeocodeService(), catalogue);
  assert.deepEqual(
    (
      await controller.reverse(
        { latitude: 12.9, longitude: 77.5, pin: 'true' },
        account,
      )
    ).data,
    { ...curated, digipin: encodeDigipin(12.9, 77.5) },
  );
  assert.equal(fetch.mock.callCount(), 0);
  assert.deepEqual(
    (
      await controller.reverse(
        { latitude: 12.9006, longitude: 77.5, pin: 'true' },
        account,
      )
    ).data,
    { ...place, lat: '12.9006', digipin: encodeDigipin(12.9006, 77.5) },
  );
  assert.equal(fetch.mock.callCount(), 1);
});

it('returns a labelled nearby locality during a provider outage and keeps bare coordinates where no locality matches', async () => {
  const catalogue = {
    reverseLocation: async () => null,
    resolveCity: async () => null,
  } as unknown as CityCatalogueRepository;
  const fetch = mock.method(
    globalThis,
    'fetch',
    async () => new Response(null, { status: 403 }),
  );
  const controller = new GeocodeController(new GeocodeService(), catalogue);
  const nearby = await controller.reverse(
    { latitude: 25.245, longitude: 86.984, pin: 'true' },
    account,
  );
  assert.match(nearby.data.display_name, /Bhagalpur.*Bihar/);
  assert.ok('address_level' in nearby.data);
  assert.equal(nearby.data.address_level, 'locality');
  assert.equal(nearby.data.lat, '25.245');
  assert.equal(nearby.data.lon, '86.984');
  assert.ok('digipin' in nearby.data);
  assert.equal(nearby.data.digipin, '22M57887MM');
  const away = await controller.reverse(
    { latitude: 0, longitude: 0, pin: 'true' },
    account,
  );
  assert.deepEqual(away.data, {
    lat: '0',
    lon: '0',
    display_name: '0.000000, 0.000000',
    address_level: 'coordinates',
  });
  assert.equal(fetch.mock.callCount(), 1);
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
  const original = config.geocode.fallback;
  config.geocode.fallback = 'https://fallback.example.test';
  t.after(() => {
    config.geocode.fallback = original;
  });
  const fetch = mock.method(globalThis, 'fetch', async (url: URL) =>
    url.origin === config.geocode.fallback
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
