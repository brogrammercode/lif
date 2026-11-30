import { z } from 'zod';
import { opaqueIdSchema } from '../../../common/dto/opaque-id.dto.js';

export const faqQuery = z.object({
  locale: z.enum(['en', 'hi', 'hinglish']).default('en'),
  q: z.string().trim().max(180).default(''),
  page: z.coerce.number().int().min(1).max(1000).default(1),
});
export const faqDraft = z
  .object({
    locale: z.enum(['en', 'hi', 'hinglish']),
    category: z.string().trim().min(1).max(50),
    question: z.string().trim().min(8).max(180),
    answer: z.string().trim().min(12).max(3000),
    source_message_id: opaqueIdSchema.optional(),
  })
  .strict();
export const faqReview = faqDraft
  .omit({ source_message_id: true })
  .extend({
    revision: z.number().int().positive(),
    action: z.enum(['SAVE', 'PUBLISH', 'ARCHIVE']),
  })
  .strict();
export type FaqDraft = z.output<typeof faqDraft>;
export type FaqReview = z.output<typeof faqReview>;
export type FaqQuery = z.output<typeof faqQuery>;
