import { Module } from '@nestjs/common';
import { DatabaseModule } from '../../database/database.module.js';
import {
  AdminCityCatalogueController,
  CityCatalogueController,
} from './city-catalogue.controller.js';
import { CityCatalogueRepository } from './city-catalogue.repository.js';

@Module({
  imports: [DatabaseModule],
  controllers: [CityCatalogueController, AdminCityCatalogueController],
  providers: [CityCatalogueRepository],
  exports: [CityCatalogueRepository],
})
export class CityCatalogueModule {}
