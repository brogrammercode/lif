import sharp from 'sharp';
import { AppError } from '../../core/error.js';
import {
  image_upload_schema,
  MAX_IMAGE_BYTES,
  MAX_IMAGE_PIXELS,
  type ImageUpload,
} from './image_upload.js';
export const convert_image_to_webp = async (
  image: ImageUpload,
  markerSize?: number,
): Promise<string> => {
  const validated = image_upload_schema.parse(image);
  const source = Buffer.from(
    validated.data_url.slice(validated.data_url.indexOf(',') + 1),
    'base64',
  );
  let converted: Buffer;
  try {
    const pipeline = sharp(source, {
      animated: markerSize === undefined,
      autoOrient: true,
      limitInputPixels: MAX_IMAGE_PIXELS,
      failOn: 'warning',
    });
    if (markerSize !== undefined) {
      const { hasAlpha } = await pipeline.metadata();
      const corners = hasAlpha
        ? await pipeline
            .clone()
            .resize(4, 4, { fit: 'fill' })
            .toColourspace('srgb')
            .ensureAlpha()
            .raw()
            .toBuffer()
        : null;
      const photo =
        !corners ||
        [3, 15, 51, 63].every((index) => (corners[index] ?? 0) >= 250);
      pipeline.resize(markerSize, markerSize, {
        fit: photo ? 'cover' : 'contain',
        background: { r: 0, g: 0, b: 0, alpha: 0 },
      });
      if (photo) {
        const layer = (content: string) =>
          Buffer.from(
            `<svg xmlns="http://www.w3.org/2000/svg" width="${markerSize}" height="${markerSize}" viewBox="0 0 64 64">${content}</svg>`,
          );
        pipeline.ensureAlpha().composite([
          {
            input: layer('<circle cx="32" cy="30" r="27" fill="white"/>'),
            blend: 'dest-in',
          },
          {
            input: layer(
              '<ellipse cx="32" cy="57" rx="23" ry="4" fill="#182030" opacity=".16"/>',
            ),
            blend: 'dest-over',
          },
          {
            input: layer(
              '<circle cx="32" cy="30" r="27" fill="none" stroke="white" stroke-width="4"/>',
            ),
          },
        ]);
      }
    }
    converted = await pipeline
      .webp({
        quality: 85,
        alphaQuality: 100,
        effort: 4,
        lossless: markerSize !== undefined,
      })
      .timeout({ seconds: 10 })
      .toBuffer();
  } catch {
    throw new AppError(
      422,
      'IMAGE_CONVERSION_FAILED',
      'This image could not be converted to WebP. Choose a valid image up to 40 megapixels and try again.',
    );
  }
  if (!converted.length || converted.length > MAX_IMAGE_BYTES)
    throw new AppError(
      422,
      'IMAGE_CONVERTED_TOO_LARGE',
      'The converted image exceeds 5 MB. Choose a smaller image and try again.',
    );
  return `data:image/webp;base64,${converted.toString('base64')}`;
};
