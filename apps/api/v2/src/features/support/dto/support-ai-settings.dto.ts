import { z } from 'zod';
import { supportAiModels, type SupportAiModel } from '../support-ai.models.js';

export const supportAiSettingsInput = z
  .object({
    enabled: z.boolean(),
    account_context_enabled: z.boolean().optional(),
    model_id: z.enum(
      Object.keys(supportAiModels) as [SupportAiModel, ...SupportAiModel[]],
    ),
    daily_limit: z.int32().positive(),
    minute_limit: z.number().int().min(1).max(20),
    version: z.number().int().positive(),
  })
  .strict();

export type SupportAiSettingsInput = z.output<typeof supportAiSettingsInput>;
