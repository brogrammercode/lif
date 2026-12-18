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
      const { format, hasAlpha } = await pipeline.metadata();
      const photo = format !== 'png' && !hasAlpha;
      pipeline.resize(markerSize, markerSize, {
        fit: photo ? 'cover' : 'contain',
        background: { r: 0, g: 0, b: 0, alpha: 0 },
      });
      if (photo) {
        const centre = markerSize / 2;
        const mask = Buffer.from(
          `<svg xmlns="http://www.w3.org/2000/svg" width="${markerSize}" height="${markerSize}"><circle cx="${centre}" cy="${centre}" r="${centre}" fill="white"/></svg>`,
        );
        pipeline.ensureAlpha().composite([{ input: mask, blend: 'dest-in' }]);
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
