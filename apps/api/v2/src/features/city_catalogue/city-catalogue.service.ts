import { Injectable } from '@nestjs/common';
import type { z } from 'zod';
import { AppError } from '../../core/error.js';
import { CloudinaryService } from '../../infra/media/cloudinary.js';
import { CityCatalogueRepository } from './city-catalogue.repository.js';
import type { placeWrite } from './dto/catalogue.dto.js';

@Injectable()
export class CityCatalogueService {
  constructor(
    private readonly catalogue: CityCatalogueRepository,
    private readonly media: CloudinaryService,
  ) {}

  async savePlace(
    actor: string,
    city: string,
    {
      marker_icon_upload,
      remove_marker_icon,
      ...input
    }: z.output<typeof placeWrite>,
    edit?: { id: string; version: number },
  ) {
    if (!marker_icon_upload)
      return this.catalogue.writePlace(
        actor,
        city,
        input,
        edit,
        remove_marker_icon ? null : undefined,
      );

    const icon = await this.media.upload_image(
      marker_icon_upload,
      'city-place-icons',
    );
    try {
      return await this.catalogue.writePlace(
        actor,
        city,
        input,
        edit,
        icon.url,
      );
    } catch (error) {
      // Retain the image if the database commit outcome is ambiguous.
      if (error instanceof AppError && error.status_code < 500)
        await this.media.discard_image(icon.public_id);
      throw error;
    }
  }
}
