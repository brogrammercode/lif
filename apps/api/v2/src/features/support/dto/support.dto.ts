import { z } from 'zod';
import { opaqueIdSchema } from '../../../common/dto/opaque-id.dto.js';
export const supportTicketList = z.object({
  view: z.enum(['ALL', 'OPEN']).default('ALL'),
  page: z.coerce.number().int().min(1).max(1000).default(1),
});
export type SupportTicketList = z.output<typeof supportTicketList>;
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
export const supportWorkflow = z.discriminatedUnion('action', [
  z.object({ action: z.literal('READ'), message_id: opaqueIdSchema }).strict(),
  z
    .object({
      action: z.literal('REQUEST_CLOSE'),
      body: z.string().trim().max(5000).optional(),
    })
    .strict(),
  z.object({ action: z.literal('CONFIRM_CLOSE') }).strict(),
]);
export type SupportWorkflow = z.output<typeof supportWorkflow>;
export const supportHandoff = z
  .object({ message_id: opaqueIdSchema.optional() })
  .strict()
  .optional();
