import { Controller, Get, Logger, Query, Req, UseGuards } from '@nestjs/common';
import type { Request } from 'express';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { GeocodeService } from './geocode.service.js';
import { success } from '../../core/response.js';
import { AppError } from '../../core/error.js';
import {
  CityCatalogueRepository,
  normalizePlaceName,
} from '../city_catalogue/city-catalogue.repository.js';
import { GeocodeSearchGuard } from './geocode-search.guard.js';
import { reverseIndiaLocality } from './india-place-index.js';
import { decodeDigipin, encodeDigipin } from '../../common/digipin.js';
import {
  GEOCODE_REVERSE_MESSAGE,
  GEOCODE_SEARCH_MESSAGE,
} from './geocode.constant.js';
import {
  reverse_schema,
  route_schema,
  search_schema,
  type ReverseInput,
  type RouteInput,
  type SearchInput,
} from './dto/geocode.dto.js';

const locationKey = (place: {
  display_name: string;
  lat: string;
  lon: string;
}) =>
  [
    normalizePlaceName(place.display_name.split(',')[0] ?? ''),
    Number(place.lat).toFixed(5),
    Number(place.lon).toFixed(5),
  ].join('|');

@Controller('geocode')
export class GeocodeController {
  private readonly logger = new Logger(GeocodeController.name);
  constructor(
    private readonly geocodeService: GeocodeService,
    private readonly catalogue: CityCatalogueRepository,
  ) {}
  @Get('search')
  @UseGuards(GeocodeSearchGuard)
  async search(
    @Query(new ZodValidationPipe(search_schema)) input: SearchInput,
    @Req() request: Pick<Request, 'auth'>,
  ) {
    if (!request.auth && input.suggest)
      return success([], GEOCODE_SEARCH_MESSAGE);
    const cell = decodeDigipin(input.q);
    if (cell) {
      return success(
        [
          {
            lat: String(cell.latitude),
            lon: String(cell.longitude),
            display_name: cell.code,
            digipin: cell.code,
            address_level: 'digipin',
          },
        ],
        GEOCODE_SEARCH_MESSAGE,
      );
    }
    const curated = request.auth
      ? await this.catalogue
          .searchLocations(
            input.q,
            input.limit,
            input.latitude,
            input.longitude,
          )
          .catch(() => {
            this.logger.warn(
              'Published place search is temporarily unavailable',
            );
            return [];
          })
      : [];
    if (curated.length >= input.limit)
      return success(curated, GEOCODE_SEARCH_MESSAGE);
    try {
      const ordinary = await this.geocodeService.search_places(input);
      const seen = new Set(curated.map(locationKey));
      const additional = ordinary.filter((place) => {
        const key = locationKey(place);
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      });
      return success(
        [...curated, ...additional].slice(0, input.limit),
        GEOCODE_SEARCH_MESSAGE,
      );
    } catch (error) {
      if (
        !(error instanceof AppError) ||
        error.error_code !== 'GEOCODE_PROVIDER_ERROR'
      )
        throw error;
      return curated.length
        ? success(curated, GEOCODE_SEARCH_MESSAGE)
        : success(
            [],
            'Address provider unavailable. Select a point on the map.',
          );
    }
  }

  @Get('reverse')
  @UseGuards(GeocodeSearchGuard)
  async reverse(
    @Query(new ZodValidationPipe(reverse_schema)) input: ReverseInput,
    @Req() request: Pick<Request, 'auth'>,
  ) {
    const digipin = input.pin
      ? encodeDigipin(input.latitude, input.longitude)
      : null;
    const pinCode = digipin ? { digipin } : {};
    if (request.auth) {
      const match = await this.catalogue
        .reverseLocation(input.latitude, input.longitude)
        .catch(() => null);
      if (match)
        return success({ ...match, ...pinCode }, GEOCODE_REVERSE_MESSAGE);
    }
    const coordinates = {
      lat: String(input.latitude),
      lon: String(input.longitude),
    };
    try {
      const address = await this.geocodeService.reverse_geocode(input);
      return success(
        input.pin ? { ...address, ...coordinates, ...pinCode } : address,
        GEOCODE_REVERSE_MESSAGE,
      );
    } catch (error) {
      if (
        !input.pin ||
        !(error instanceof AppError) ||
        !['GEOCODE_PROVIDER_ERROR', 'GEOCODE_NOT_FOUND'].includes(
          error.error_code,
        )
      )
        throw error;
      const nearby = reverseIndiaLocality(input);
      if (nearby)
        return success({ ...nearby, ...pinCode }, GEOCODE_REVERSE_MESSAGE);
      const city = request.auth
        ? await this.catalogue
            .resolveCity(input.latitude, input.longitude)
            .catch(() => null)
        : null;
      if (typeof city?.name === 'string')
        return success(
          {
            ...coordinates,
            ...pinCode,
            name: city.name,
            display_name: city.name,
            address_level: 'locality',
          },
          GEOCODE_REVERSE_MESSAGE,
        );
      return success(
        {
          ...coordinates,
          ...pinCode,
          display_name: `${input.latitude.toFixed(6)}, ${input.longitude.toFixed(6)}`,
          address_level: 'coordinates',
        },
        GEOCODE_REVERSE_MESSAGE,
      );
    }
  }

  @Get('route')
  async route(@Query(new ZodValidationPipe(route_schema)) input: RouteInput) {
    return success(
      await this.geocodeService.driving_route(input),
      'Driving route loaded',
    );
  }
}
