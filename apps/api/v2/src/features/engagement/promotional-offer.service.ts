import { Injectable } from '@nestjs/common';
import { AppError } from '../../core/error.js';
import { CloudinaryService } from '../../infra/media/cloudinary.js';
import type {
  OfferImage,
  OfferWrite,
  OfferWriteUpdate,
  OfferList,
} from './dto/engagement.dto.js';
import { PromotionalOfferRepository } from './promotional-offer.repository.js';

@Injectable()
export class PromotionalOfferService {
  constructor(
    private readonly repository: PromotionalOfferRepository,
    private readonly media: CloudinaryService,
  ) {}

  list(query: OfferList) {
    return this.repository.list(query.page, query.kind);
  }

  accounts(id: string) {
    return this.repository.accounts(id);
  }

  async save(
    actor: string,
    { image_uploads, ...fields }: OfferWrite | OfferWriteUpdate,
    id?: string,
  ) {
    if (image_uploads.length === 0)
      return this.repository.save(actor, fields, id);
    const results = await Promise.allSettled(
      image_uploads.map((image) =>
        this.media.upload_image(image, 'promotional-offers'),
      ),
    );
    const uploaded = results.flatMap((result) =>
      result.status === 'fulfilled' ? [result.value] : [],
    );
    const discard = () =>
      Promise.all(
        uploaded.map((image) => this.media.discard_image(image.public_id)),
      );
    const failure = results.find((result) => result.status === 'rejected');
    if (failure) {
      await discard();
      throw failure.reason;
    }
    try {
      return await this.repository.save(
        actor,
        {
          ...fields,
          images: [...fields.images, ...uploaded.map((image) => image.url)],
        },
        id,
      );
    } catch (error) {
      // Keep the images if a database connection failure left the commit outcome unknown.
      if (error instanceof AppError && error.status_code < 500) await discard();
      throw error;
    }
  }

  upload(actor: string, id: string, input: OfferImage) {
    return this.media.with_uploaded_image(
      input.image_upload,
      'promotional-offers',
      (url) => this.repository.appendImage(actor, id, input.revision, url!),
    );
  }
}
