import { z } from 'zod';
import { supportWorkflow } from './support.dto.js';
export const inboxQuery = z.object({
  page: z.coerce.number().int().min(1).max(1000).default(1),
  view: z.enum(['OPEN', 'NEEDS_ATTENTION', 'RESOLVED', 'ALL']).default('OPEN'),
});
export const agentAction = z.discriminatedUnion('action', [
  z
    .object({
      action: z.literal('CLAIM'),
      version: z.number().int().positive(),
    })
    .strict(),
  z
    .object({
      action: z.enum(['JOIN_REPLY', 'REPLY', 'NOTE', 'WAIT', 'RESOLVE']),
      version: z.number().int().positive(),
      body: z.string().trim().min(1).max(5000),
      client_message_key: z.uuid().optional(),
    })
    .strict(),
]);
export type InboxQuery = z.output<typeof inboxQuery>;
export type AgentAction = z.output<typeof agentAction>;
export const adminSupportAction = z.union([agentAction, supportWorkflow]);
