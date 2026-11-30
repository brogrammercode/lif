import { AdminSupportAiSettingsController } from './support-ai-settings.controller.js';
import { SupportAiSettingsRepository } from './support-ai-settings.repository.js';
import {
  SupportFaqController,
  AdminSupportFaqController,
} from './faq.controller.js';
import { FaqRepository } from './faq.repository.js';
import { SupportAssistantService } from './support-assistant.service.js';
import { AdminSupportInboxController } from './support-inbox.controller.js';
import { SupportInboxRepository } from './support-inbox.repository.js';
import { Module } from '@nestjs/common';
import { SupportController } from './support.controller.js';
import { SupportRepository } from './support.repository.js';
import { DatabaseModule } from '../../database/database.module.js';
import { SupportService } from './support.service.js';
import { SupportAccountRepository } from './support-account.repository.js';
@Module({
  imports: [DatabaseModule],
  controllers: [
    SupportController,
    SupportFaqController,
    AdminSupportFaqController,
    AdminSupportInboxController,
    AdminSupportAiSettingsController,
  ],
  providers: [
    SupportRepository,
    SupportService,
    FaqRepository,
    SupportAssistantService,
    SupportAccountRepository,
    SupportInboxRepository,
    SupportAiSettingsRepository,
  ],
  exports: [SupportRepository, SupportService, SupportAssistantService],
})
export class SupportModule {}
