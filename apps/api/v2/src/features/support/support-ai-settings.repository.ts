import { Injectable } from '@nestjs/common';
import type { SupportAiSettingsInput } from './dto/support-ai-settings.dto.js';
import { config } from '../../core/config.js';
import { AppError } from '../../core/error.js';
import { requireActiveAdmin } from '../../database/account-locks.js';
import { nextEntityId } from '../../database/entity-id.js';
import { PostgresService } from '../../database/postgres.service.js';
import { insertUserLog } from '../../database/user-log.js';
import { supportAiSql } from './sql/support-ai.sql.js';
import { supportAiSettingsSql as sql } from './sql/support-ai-settings.sql.js';
import { supportAiModels, type SupportAiModel } from './support-ai.models.js';

const providerConfigured = () =>
  /^[a-f0-9]{32}$/i.test(config.CLOUDFLARE_ACCOUNT_ID) &&
  Boolean(config.CLOUDFLARE_API_TOKEN);

@Injectable()
export class SupportAiSettingsRepository {
  constructor(private readonly db: PostgresService) {}

  async dashboard() {
    const [settings, usage] = await Promise.all([
      this.db.query<SupportAiSettingsInput>(sql.read),
      this.db.query(sql.dashboard),
    ]);
    return {
      settings: settings.rows[0],
      usage: usage.rows[0],
      provider_configured: providerConfigured(),
      models: Object.entries(supportAiModels).map(([id, model]) => ({
        id,
        ...model,
      })),
    };
  }

  async save(actor: string, input: SupportAiSettingsInput) {
    await this.db.transaction(async (tx) => {
      await requireActiveAdmin(tx, actor);
      const updated = await tx.query<{ id: string }>(sql.update, [
        input.version,
        input.enabled,
        input.model_id,
        input.daily_limit,
        input.minute_limit,
        input.account_context_enabled ?? null,
      ]);
      if (!updated.rows[0]) {
        throw new AppError(
          409,
          'SUPPORT_AI_SETTINGS_CHANGED',
          'Reload the AI configuration before saving.',
        );
      }
      await insertUserLog(tx, {
        actor_id: actor,
        entity_id: updated.rows[0].id,
        entity_type: 'SupportAiSettings',
        action: 'UPDATE_SUPPORT_AI_SETTINGS',
        after_data: input,
      });
    });
    return this.dashboard();
  }

  async reserve(jobId: string, lease: string) {
    if (!providerConfigured()) return { status: 'UNAVAILABLE' } as const;
    return this.db.transaction(async (tx) => {
      const {
        rows: [settings],
      } = await tx.query<SupportAiSettingsInput>(sql.read + ' FOR UPDATE');
      if (
        !settings?.enabled ||
        !Object.hasOwn(supportAiModels, settings.model_id)
      )
        return { status: 'UNAVAILABLE' } as const;
      if (!(await tx.query(supportAiSql.current, [jobId, lease])).rowCount)
        return { status: 'SUPERSEDED' } as const;
      const count = await tx.query<{ calls: number }>(sql.minute);
      if (count.rows[0]!.calls >= settings.minute_limit)
        return { status: 'QUOTA' } as const;
      const {
        rows: [reservation],
      } = await tx.query<{ reserved_at: Date }>(supportAiSql.reserve, [
        settings.daily_limit,
      ]);
      if (!reservation) return { status: 'QUOTA' } as const;
      const id = await nextEntityId(tx);
      await tx.query(sql.reserveCall, [
        id,
        settings.model_id,
        reservation.reserved_at,
      ]);
      return { status: 'READY', id, model_id: settings.model_id } as const;
    });
  }

  async complete(
    call: { id: string; model_id: SupportAiModel },
    outcome: 'ANSWER' | 'NO_ANSWER' | 'ERROR',
    tokens: { input: number; output: number } | undefined,
    duration: number,
  ) {
    const model = supportAiModels[call.model_id];
    const neurons = tokens
      ? (tokens.input * model.input_neurons_per_million +
          tokens.output * model.output_neurons_per_million) /
        1_000_000
      : null;
    await this.db.query(sql.completeCall, [
      call.id,
      outcome,
      tokens?.input ?? null,
      tokens?.output ?? null,
      neurons,
      duration,
    ]);
  }
}
