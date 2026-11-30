import { Body, Controller, Get, Patch, UseGuards } from '@nestjs/common';

import { CurrentUserId } from '../../common/decorators/current-user-id.decorator.js';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { AdminGuard, AuthGuard } from '../../core/guards.js';
import { success } from '../../core/response.js';
import { SupportAiSettingsRepository } from './support-ai-settings.repository.js';
import {
  supportAiSettingsInput,
  type SupportAiSettingsInput,
} from './dto/support-ai-settings.dto.js';

@Controller('admin/support/configuration/ai')
@UseGuards(AuthGuard, AdminGuard)
export class AdminSupportAiSettingsController {
  constructor(private readonly settings: SupportAiSettingsRepository) {}

  @Get()
  async get() {
    return success(await this.settings.dashboard(), 'Support AI loaded');
  }

  @Patch()
  async update(
    @CurrentUserId() actor: string,
    @Body(new ZodValidationPipe(supportAiSettingsInput))
    input: SupportAiSettingsInput,
  ) {
    return success(
      await this.settings.save(actor, input),
      'Support AI settings saved',
    );
  }
}
