import { SupportAssistantService } from './support-assistant.service.js';
import { SupportInboxRepository } from './support-inbox.repository.js';
import { opaqueIdSchema } from '../../common/dto/opaque-id.dto.js';
import {
  Body,
  Controller,
  Get,
  HttpCode,
  Param,
  Patch,
  Post,
  Query,
  UseGuards,
  UseInterceptors,
} from '@nestjs/common';
import { CurrentUserId } from '../../common/decorators/current-user-id.decorator.js';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe.js';
import { AuthGuard } from '../../core/guards.js';
import { IdempotencyInterceptor } from '../../core/idempotency.interceptor.js';
import { success } from '../../core/response.js';
import { SupportService } from './support.service.js';
import {
  MESSAGE_CREATED_MESSAGE,
  TICKET_CREATED_MESSAGE,
  TICKET_LOADED_MESSAGE,
  TICKETS_LOADED_MESSAGE,
} from './support.constant.js';
import {
  message_schema,
  supportFeedback,
  supportHandoff,
  supportTicketList,
  type SupportTicketList,
  supportWorkflow,
  type SupportWorkflow,
  ticket_schema,
  type MessageInput,
  type TicketInput,
} from './dto/support.dto.js';

@Controller('support/tickets')
@UseGuards(AuthGuard)
export class SupportController {
  constructor(
    private readonly supportService: SupportService,
    private readonly assistant: SupportAssistantService,
    private readonly inbox: SupportInboxRepository,
  ) {}

  @Get()
  async list(
    @CurrentUserId() userId: string,
    @Query(new ZodValidationPipe(supportTicketList)) query: SupportTicketList,
  ) {
    return success(
      await this.supportService.get_support_tickets(
        userId,
        query.view === 'OPEN',
        query.page,
      ),
      TICKETS_LOADED_MESSAGE,
    );
  }

  @Get(':id')
  async detail(
    @CurrentUserId() userId: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
  ) {
    const ticket = await this.supportService.get_support_ticket(userId, id);
    const last = ticket.messages.at(-1);
    // A client reopening the chat can recover a job left by an interrupted invocation.
    if (
      ticket.routing === 'ASSISTANT' &&
      (ticket.assistant_pending || last?.sender_kind === 'USER') &&
      !['RESOLVED', 'CLOSED'].includes(ticket.status) &&
      ((ticket.assistant_pending && last?.sender_kind !== 'USER') ||
        (last && Date.now() - last.created_at.getTime() >= 10_000))
    )
      this.assistant.kick(id);
    return success(ticket, TICKET_LOADED_MESSAGE);
  }

  @Post()
  @HttpCode(201)
  @UseInterceptors(IdempotencyInterceptor)
  async create(
    @CurrentUserId() userId: string,
    @Body(new ZodValidationPipe(ticket_schema)) input: TicketInput,
  ) {
    const ticket = await this.supportService.open_support_ticket(userId, input);
    if (ticket.routing === 'ASSISTANT') this.assistant.kick(ticket.id);
    return success(ticket, TICKET_CREATED_MESSAGE);
  }

  @Post(':id/messages')
  @HttpCode(201)
  async message(
    @CurrentUserId() userId: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(message_schema)) input: MessageInput,
  ) {
    const message = await this.supportService.add_support_message(
      userId,
      id,
      input,
    );
    this.assistant.kick(id);
    return success(message, MESSAGE_CREATED_MESSAGE);
  }

  @Post(':id/handoff')
  @HttpCode(200)
  async handoff(
    @CurrentUserId() user: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(supportHandoff))
    input?: { message_id?: string },
  ) {
    await this.inbox.handoff(user, id, input?.message_id);
    return success(null, 'Support agent requested');
  }
  @Patch(':id/messages/:messageId/feedback')
  async feedback(
    @CurrentUserId() user: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Param('messageId', new ZodValidationPipe(opaqueIdSchema))
    messageId: string,
    @Body(new ZodValidationPipe(supportFeedback)) input: { helpful: boolean },
  ) {
    await this.inbox.rateAnswer(user, id, messageId, input.helpful);
    return success({ helpful: input.helpful }, 'Reply feedback saved');
  }
  @Patch(':id/state')
  async updateState(
    @CurrentUserId() user: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
    @Body(new ZodValidationPipe(supportWorkflow)) input: SupportWorkflow,
  ) {
    await this.inbox.updateState(user, id, input, 'USER');
    return success(
      await this.supportService.get_support_ticket(user, id),
      TICKET_LOADED_MESSAGE,
    );
  }
  @Post(':id/answer-helped')
  @HttpCode(200)
  async acknowledge(
    @CurrentUserId() user: string,
    @Param('id', new ZodValidationPipe(opaqueIdSchema)) id: string,
  ) {
    await this.inbox.acknowledgeAnswer(user, id);
    return success(null, 'Support conversation resolved');
  }
}
