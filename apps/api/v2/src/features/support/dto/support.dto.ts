import { z } from 'zod';
import { opaqueIdSchema } from '../../../common/dto/opaque-id.dto.js';
export const ticket_schema = z.object({
  mode: z.enum(['INFORMATION', 'COMPLAINT']).default('COMPLAINT'),
  ride_id: opaqueIdSchema.optional(),
  subject: z.string().trim().min(1).max(160),
  priority: z.enum(['LOW', 'NORMAL', 'HIGH', 'URGENT']).default('NORMAL'),
  body: z.string().trim().min(1).max(5000),
});
export const message_schema = z.object({
  client_message_key: z
    .string()
    .regex(/^[A-Za-z0-9_-]{12,80}$/)
    .optional(),
  body: z.string().trim().min(1).max(5000),
});
export type TicketInput = z.infer<typeof ticket_schema>;
export type MessageInput = z.infer<typeof message_schema>;
export const supportFeedback = z.object({ helpful: z.boolean() }).strict();
export const supportHandoff = z
  .object({ message_id: opaqueIdSchema.optional() })
  .strict()
  .optional();
