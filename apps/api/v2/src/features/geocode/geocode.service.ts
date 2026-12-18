import { Injectable, Logger } from '@nestjs/common';
import type { z } from 'zod';
import { AppError } from '../../core/error.js';
import { config } from '../../core/config.js';
import { searchIndiaPlaces } from './india-place-index.js';
import {
  GEOCODE_PROVIDER_ERROR,
  GEOCODE_USER_AGENT,
  ROUTE_NOT_FOUND_ERROR,
  ROUTE_PROVIDER_ERROR,
} from './geocode.constant.js';
import type {
  ReverseInput,
  RouteInput,
  SearchInput,
} from './dto/geocode.dto.js';
import {
  provider_place_schema,
  provider_route_schema,
} from './geocode.type.js';
import {
  GEOCODE_NOT_FOUND_ERROR,
  PROVIDER_TIMEOUT_MS,
} from './geocode.constant.js';
type Place = z.infer<typeof provider_place_schema>;
const REVERSE_FRESH_MS = 15 * 60_000;
const REVERSE_STALE_MS = 24 * 60 * 60_000;
const REVERSE_CACHE_LIMIT = 512;
const REVERSE_TIMEOUT_MS = 3000;
const isAddressNotFound = (body: unknown) =>
  body !== null &&
  typeof body === 'object' &&
  'error' in body &&
  typeof body.error === 'string' &&
  /unable to geocode|no address was found/i.test(body.error);

@Injectable()
export class GeocodeService {
  private readonly logger = new Logger(GeocodeService.name);
  private readonly reverseCache = new Map<
    string,
    { place: Place; fetchedAt: number }
  >();
  private readonly reversePending = new Map<string, Promise<Place>>();
  private readonly retryAfter = new Map<string, number>();

  readonly provider_request = async (
    path: string,
    params: Record<string, string>,
    base = config.geocode.primary,
  ): Promise<unknown> => {
    const url = new URL(path, base);
    Object.entries(params).forEach(([key, value]) =>
      url.searchParams.set(key, value),
    );
    const reversing = path === '/reverse';
    if ((this.retryAfter.get(url.origin) ?? 0) > Date.now())
      throw new AppError(502, 'GEOCODE_PROVIDER_ERROR', GEOCODE_PROVIDER_ERROR);
    let status: number | undefined;
    try {
      const response = await fetch(url, {
        headers: {
          accept: 'application/json',
          'user-agent': GEOCODE_USER_AGENT,
        },
        signal: AbortSignal.timeout(
          reversing ? REVERSE_TIMEOUT_MS : PROVIDER_TIMEOUT_MS,
        ),
      });
      status = response.status;
      if (reversing && status === 404) {
        const body: unknown = await response.json();
        if (isAddressNotFound(body)) return body;
      }
      if ([403, 429, 503].includes(status)) {
        const header = response.headers.get('retry-after');
        const seconds = header === null ? NaN : Number(header);
        const delay = Number.isFinite(seconds)
          ? seconds * 1000
          : Date.parse(header ?? '') - Date.now();
        this.retryAfter.set(
          url.origin,
          Date.now() + Math.max(1000, Number.isFinite(delay) ? delay : 30_000),
        );
      }
      if (!response.ok) throw new Error(GEOCODE_PROVIDER_ERROR);
      return await response.json();
    } catch (error) {
      this.logger.warn({
        path,
        provider: url.origin,
        status,
        timedOut: error instanceof Error && error.name === 'TimeoutError',
      });
      throw new AppError(502, 'GEOCODE_PROVIDER_ERROR', GEOCODE_PROVIDER_ERROR);
    }
  };

  readonly search_places = async (input: SearchInput) => {
    const bundled = searchIndiaPlaces(input);
    if (bundled.length) return bundled;
    const params = {
      q: input.q,
      format: 'jsonv2',
      addressdetails: '1',
      limit: String(input.limit),
    };
    const read = async (base: string) => {
      const result = provider_place_schema
        .array()
        .safeParse(await this.provider_request('/search', params, base));
      if (!result.success)
        throw new AppError(
          502,
          'GEOCODE_PROVIDER_ERROR',
          GEOCODE_PROVIDER_ERROR,
        );
      return result.data.slice(0, input.limit);
    };
    if (input.suggest) {
      const base = config.geocode.autocomplete;
      // The public Nominatim server prohibits autocomplete.
      return base && new URL(base).hostname !== 'nominatim.openstreetmap.org'
        ? read(base)
        : [];
    }
    const primary = config.geocode.primary;
    try {
      return await read(primary);
    } catch (error) {
      const fallback = config.geocode.fallback ?? config.geocode.autocomplete;
      if (!fallback || new URL(fallback).origin === new URL(primary).origin)
        throw error;
      return read(fallback);
    }
  };

  readonly reverse_geocode = async (input: ReverseInput): Promise<Place> => {
    const lat = input.latitude.toFixed(7);
    const lon = input.longitude.toFixed(7);
    const key = `${lat},${lon}`;
    const cached = this.reverseCache.get(key);
    if (cached && Date.now() - cached.fetchedAt < REVERSE_FRESH_MS)
      return cached.place;
    const pending = this.reversePending.get(key);
    if (pending) return pending;

    const refresh = this.fetchReverse(lat, lon)
      .then((place) => {
        this.reverseCache.delete(key);
        this.reverseCache.set(key, { place, fetchedAt: Date.now() });
        if (this.reverseCache.size > REVERSE_CACHE_LIMIT)
          this.reverseCache.delete(this.reverseCache.keys().next().value!);
        return place;
      })
      .catch((error: unknown) => {
        if (
          error instanceof AppError &&
          error.error_code === 'GEOCODE_PROVIDER_ERROR' &&
          cached &&
          Date.now() - cached.fetchedAt < REVERSE_STALE_MS
        )
          return cached.place;
        throw error;
      })
      .finally(() => this.reversePending.delete(key));
    this.reversePending.set(key, refresh);
    return refresh;
  };

  private async fetchReverse(lat: string, lon: string): Promise<Place> {
    const params = {
      lat,
      lon,
      format: 'jsonv2',
      addressdetails: '1',
    };
    try {
      return this.parseReverse(await this.provider_request('/reverse', params));
    } catch (error) {
      const fallback = config.geocode.fallback;
      if (
        !fallback ||
        new URL(fallback).origin === new URL(config.geocode.primary).origin ||
        !(error instanceof AppError) ||
        !['GEOCODE_PROVIDER_ERROR', 'GEOCODE_NOT_FOUND'].includes(
          error.error_code,
        )
      )
        throw error;
      return this.parseReverse(
        await this.provider_request('/reverse', params, fallback),
      );
    }
  }

  private parseReverse(body: unknown): Place {
    if (isAddressNotFound(body))
      throw new AppError(422, 'GEOCODE_NOT_FOUND', GEOCODE_NOT_FOUND_ERROR);
    const result = provider_place_schema.safeParse(body);
    if (!result.success || !result.data.display_name.trim())
      throw new AppError(502, 'GEOCODE_PROVIDER_ERROR', GEOCODE_PROVIDER_ERROR);
    return result.data;
  }

  readonly driving_route = async (input: RouteInput, include_steps = false) => {
    const coordinates = `${input.from_longitude},${input.from_latitude};${input.to_longitude},${input.to_latitude}`;
    const url = new URL(
      `/route/v1/driving/${coordinates}`,
      config.geocode.routing,
    );
    url.searchParams.set('overview', 'full');
    url.searchParams.set('geometries', 'geojson');
    url.searchParams.set('steps', include_steps ? 'true' : 'false');
    let response: Response;
    try {
      response = await fetch(url, {
        headers: { accept: 'application/json' },
        signal: AbortSignal.timeout(PROVIDER_TIMEOUT_MS),
      });
    } catch {
      throw new AppError(502, 'ROUTING_PROVIDER_ERROR', ROUTE_PROVIDER_ERROR);
    }
    if (!response.ok)
      throw new AppError(502, 'ROUTING_PROVIDER_ERROR', ROUTE_PROVIDER_ERROR);
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      throw new AppError(502, 'ROUTING_PROVIDER_ERROR', ROUTE_PROVIDER_ERROR);
    }
    const parsed = provider_route_schema.safeParse(body);
    if (!parsed.success)
      throw new AppError(502, 'ROUTING_PROVIDER_ERROR', ROUTE_PROVIDER_ERROR);
    const result = parsed.data;
    if (['NoRoute', 'NoSegment'].includes(result.code))
      throw new AppError(422, 'ROUTE_NOT_FOUND', ROUTE_NOT_FOUND_ERROR);
    const route = result.routes?.[0];
    const points = route?.geometry?.coordinates;
    if (
      result.code !== 'Ok' ||
      !route ||
      !Array.isArray(points) ||
      points.length < 2
    ) {
      throw new AppError(502, 'ROUTING_PROVIDER_ERROR', ROUTE_PROVIDER_ERROR);
    }
    return {
      distance_m: Math.max(1, Math.round(route.distance)),
      duration_s: Math.max(1, Math.round(route.duration)),
      geometry: points,
      ...(include_steps
        ? { steps: route.legs?.flatMap((leg) => leg.steps) ?? [] }
        : {}),
    };
  };
}
