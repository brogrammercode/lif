import { Module } from '@nestjs/common';
import { DatabaseModule } from '../../database/database.module.js';
import {
  AdminCityCatalogueController,
  CityCatalogueController,
} from './city-catalogue.controller.js';
import { CityCatalogueRepository } from './city-catalogue.repository.js';
import { CityCatalogueService } from './city-catalogue.service.js';

@Module({
  imports: [DatabaseModule],
  controllers: [CityCatalogueController, AdminCityCatalogueController],
  providers: [CityCatalogueRepository, CityCatalogueService],
  exports: [CityCatalogueRepository],
})
export class CityCatalogueModule {}
