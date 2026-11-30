import {
  Body,
  Controller,
  Get,
  Param,
  Patch,
  Query,
  UseGuards,
} from '@nestjs/common';
import { CurrentUserId } from '../../common/decorators/current-user-id.decorator.js';
import { opaqueIdSchema } from '../../common/dto/opaque-id.dto.js';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { AdminGuard, AuthGuard } from '../../core/guards.js';
import { success } from '../../core/response.js';
import {
  adminSupportAction,
  inboxQuery,
  type AgentAction,
  type InboxQuery,
} from './dto/agent.dto.js';
import type { SupportWorkflow } from './dto/support.dto.js';
import { SupportInboxRepository } from './support-inbox.repository.js';

@Controller('admin/support/tickets')
@UseGuards(AuthGuard, AdminGuard)
export class AdminSupportInboxController {
  constructor(private readonly inbox: SupportInboxRepository) {}
  @Get()
  async list(
    @CurrentUserId() actor: string,
    @Query(new ZodValidationPipe(inboxQuery)) query: InboxQuery,
  ) {
    return success(await this.inbox.list(query, actor), 'Support inbox loaded');
  }
  @Get(':id')
  async detail(@Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string) {
    return success(await this.inbox.detail(id), 'Support case loaded');
  }
  @Patch(':id')
  async act(
    @CurrentUserId() user: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(adminSupportAction))
    input: AgentAction | SupportWorkflow,
  ) {
    return success(
      'version' in input
        ? await this.inbox.act(user, id, input)
        : await this.inbox.updateState(user, id, input, 'AGENT'),
      'Support case updated',
    );
  }
}
