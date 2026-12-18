import {
  Body,
  Controller,
  Get,
  Param,
  Patch,
  Post,
  Query,
  UseGuards,
} from '@nestjs/common';
import type { z } from 'zod';
import { CurrentUserId } from '../../common/decorators/current-user-id.decorator.js';
import { opaqueIdSchema } from '../../common/dto/opaque-id.dto.js';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { AdminGuard, AuthGuard } from '../../core/guards.js';
import { success } from '../../core/response.js';
import { CityCatalogueRepository } from './city-catalogue.repository.js';
import { CityCatalogueService } from './city-catalogue.service.js';
import {
  cityQuery,
  searchQuery,
  viewportQuery,
  correctionInput,
  pageQuery,
  cityInput,
  placeWrite,
  placeUpdate,
  reviewInput,
  reasonInput,
  importInput,
  publishInput,
  rollbackInput,
  decisionInput,
} from './dto/catalogue.dto.js';
@Controller('city-catalogue')
@UseGuards(AuthGuard)
export class CityCatalogueController {
  constructor(private readonly catalogue: CityCatalogueRepository) {}
  @Get('resolve-city')
  async resolveCity(
    @Query(new ZodValidationPipe(cityQuery)) query: z.output<typeof cityQuery>,
  ) {
    return success(
      await this.catalogue.resolveCity(query.latitude, query.longitude),
      'Catalogue data loaded',
    );
  }

  @Get('search')
  async search(
    @Query(new ZodValidationPipe(searchQuery))
    query: z.output<typeof searchQuery>,
  ) {
    return success(await this.catalogue.search(query), 'Catalogue data loaded');
  }

  @Get('viewport')
  async viewport(
    @Query(new ZodValidationPipe(viewportQuery))
    query: z.output<typeof viewportQuery>,
  ) {
    return success(
      await this.catalogue.viewport(query),
      'Catalogue data loaded',
    );
  }

  @Get('places/:id')
  async detail(@Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string) {
    return success(await this.catalogue.detail(id), 'Catalogue data loaded');
  }

  @Post('corrections')
  async correct(
    @CurrentUserId() actor: string,
    @Body(new ZodValidationPipe(correctionInput))
    input: z.output<typeof correctionInput>,
  ) {
    return success(
      await this.catalogue.correct(actor, input),
      'Catalogue updated',
    );
  }
}

@Controller('admin/city-catalogue')
@UseGuards(AuthGuard, AdminGuard)
export class AdminCityCatalogueController {
  constructor(
    private readonly catalogue: CityCatalogueRepository,
    private readonly catalogueService: CityCatalogueService,
  ) {}
  @Get('cities')
  async cities(
    @Query(new ZodValidationPipe(pageQuery)) query: z.output<typeof pageQuery>,
  ) {
    return success(
      await this.catalogue.cities(query.page),
      'Catalogue data loaded',
    );
  }

  @Post('cities')
  async createCity(
    @CurrentUserId() actor: string,
    @Body(new ZodValidationPipe(cityInput)) input: z.output<typeof cityInput>,
  ) {
    return success(
      await this.catalogue.createCity(actor, input),
      'Catalogue updated',
    );
  }

  @Get('cities/:city')
  async city(
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
  ) {
    return success(await this.catalogue.city(city), 'Catalogue data loaded');
  }

  @Get('cities/:city/places')
  async places(
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Query(new ZodValidationPipe(pageQuery)) query: z.output<typeof pageQuery>,
  ) {
    return success(
      await this.catalogue.list(city, 'places', query.page),
      'Catalogue data loaded',
    );
  }

  @Get('cities/:city/imports')
  async imports(
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Query(new ZodValidationPipe(pageQuery)) query: z.output<typeof pageQuery>,
  ) {
    return success(
      await this.catalogue.list(city, 'imports', query.page),
      'Catalogue data loaded',
    );
  }

  @Get('cities/:city/releases')
  async releases(
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Query(new ZodValidationPipe(pageQuery)) query: z.output<typeof pageQuery>,
  ) {
    return success(
      await this.catalogue.list(city, 'releases', query.page),
      'Catalogue data loaded',
    );
  }

  @Get('cities/:city/corrections')
  async corrections(
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Query(new ZodValidationPipe(pageQuery)) query: z.output<typeof pageQuery>,
  ) {
    return success(
      await this.catalogue.list(city, 'corrections', query.page),
      'Catalogue data loaded',
    );
  }

  @Post('cities/:city/places')
  async createPlace(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Body(new ZodValidationPipe(placeWrite)) input: z.output<typeof placeWrite>,
  ) {
    return success(
      await this.catalogueService.savePlace(actor, city, input),
      'Catalogue updated',
    );
  }

  @Patch('cities/:city/places/:id')
  async editPlace(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(placeUpdate))
    input: z.output<typeof placeUpdate>,
  ) {
    return success(
      await this.catalogueService.savePlace(actor, city, input.place, {
        id,
        version: input.version,
      }),
      'Catalogue updated',
    );
  }

  @Post('cities/:city/places/:id/review')
  async review(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(reviewInput))
    input: z.output<typeof reviewInput>,
  ) {
    return success(
      await this.catalogue.review(
        actor,
        city,
        id,
        input.version,
        input.approved,
        input.reason,
      ),
      'Catalogue updated',
    );
  }

  @Post('cities/:city/places/:id/suppress')
  async suppress(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(reasonInput))
    input: z.output<typeof reasonInput>,
  ) {
    return success(
      await this.catalogue.suppress(actor, city, id, input.reason),
      'Catalogue updated',
    );
  }

  @Post('cities/:city/imports')
  async stage(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Body(new ZodValidationPipe(importInput))
    input: z.output<typeof importInput>,
  ) {
    return success(
      await this.catalogue.stage(actor, city, input),
      'Catalogue updated',
    );
  }

  @Get('cities/:city/imports/:id')
  async previewImport(
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
  ) {
    return success(
      await this.catalogue.previewImport(city, id),
      'Catalogue data loaded',
    );
  }

  @Post('cities/:city/imports/:id/apply')
  async applyImport(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
  ) {
    return success(
      await this.catalogue.applyImport(actor, city, id),
      'Catalogue updated',
    );
  }

  @Get('cities/:city/release-preview')
  async previewRelease(
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
  ) {
    return success(
      await this.catalogue.releasePreview(city),
      'Catalogue data loaded',
    );
  }

  @Post('cities/:city/releases')
  async publish(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Body(new ZodValidationPipe(publishInput))
    input: z.output<typeof publishInput>,
  ) {
    return success(
      await this.catalogue.publish(actor, city, input),
      'Catalogue updated',
    );
  }

  @Post('cities/:city/releases/:id/rollback')
  async rollback(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(rollbackInput))
    input: z.output<typeof rollbackInput>,
  ) {
    return success(
      await this.catalogue.rollback(actor, city, id, input),
      'Catalogue updated',
    );
  }

  @Post('cities/:city/corrections/:id')
  async decide(
    @CurrentUserId() actor: string,
    @Param('city', new ZodValidationPipe(opaqueIdSchema)) city: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(decisionInput))
    input: z.output<typeof decisionInput>,
  ) {
    return success(
      await this.catalogue.decide(
        actor,
        city,
        id,
        input.decision,
        input.reason,
      ),
      'Catalogue updated',
    );
  }
}
