import { Module } from '@nestjs/common';
import { GeocodeController } from './geocode.controller.js';
import { GeocodeService } from './geocode.service.js';
import { CityCatalogueModule } from '../city_catalogue/city-catalogue.module.js';
@Module({
  imports: [CityCatalogueModule],
  controllers: [GeocodeController],
  providers: [GeocodeService],
  exports: [GeocodeService],
})
export class GeocodeModule {}
