import { supportAiSql } from './sql/support-ai.sql.js';
import { Injectable } from '@nestjs/common';
import { requireActiveAccount } from '../../database/account-locks.js';
import { AppError } from '../../core/error.js';
import { nextEntityId } from '../../database/entity-id.js';
import { PostgresService } from '../../database/postgres.service.js';
import { insertUserLog } from '../../database/user-log.js';
import type { MessageInput, TicketInput } from './dto/support.dto.js';
import { SUPPORT_RIDE_NOT_FOUND_MESSAGE } from './support.constant.js';
import { supportSql } from './sql/support.sql.js';
import { supportNotice } from './sql/support-workflow.sql.js';

interface Message {
  id: string;
  ticket_id: string;
  author_id: string | null;
  sender_kind: string;
  body: string;
  attachments: unknown;
  created_at: Date | string;
  updated_at: Date | string;
}

interface Ticket {
  id: string;
  user_id: string;
  ride_id: string | null;
  status: 'OPEN' | 'IN_PROGRESS' | 'WAITING_FOR_USER' | 'RESOLVED' | 'CLOSED';
  priority: TicketInput['priority'];
  subject: string;
  created_at: Date;
  updated_at: Date;
  resolved_at: Date | null;
  routing: string;
  assistant_pending?: boolean;
  latest_answer_id?: string | null;
}

function mapTicket(row: Ticket & { messages: Message[] }) {
  return {
    ...row,
    response_state: ['RESOLVED', 'CLOSED'].includes(row.status)
      ? 'CLOSED'
      : row.routing === 'AGENT_QUEUE'
        ? 'AGENT_QUEUE'
        : row.routing === 'AGENT_ASSIGNED'
          ? 'AGENT_ASSIGNED'
          : row.assistant_pending
            ? 'THINKING'
            : 'READY',
    messages: row.messages.map((message) => ({
      ...message,
      sender_kind:
        message.sender_kind === 'USER' && message.author_id !== row.user_id
          ? message.author_id
            ? 'AGENT'
            : 'SYSTEM'
          : message.sender_kind,
      created_at: new Date(message.created_at),
      updated_at: new Date(message.updated_at),
    })),
  };
}

@Injectable()
export class SupportRepository {
  constructor(private readonly database: PostgresService) {}

  async list_tickets(user_id: string, open_only: boolean, page: number) {
    const { rows } = await this.database.query<
      Ticket & { messages: Message[] }
    >(supportSql.list, [user_id, open_only, (page - 1) * 50]);
    return rows.map(mapTicket);
  }

  async get_ticket(user_id: string, ticket_id: string) {
    const { rows } = await this.database.query<
      Ticket & { messages: Message[] }
    >(supportSql.detail, [user_id, ticket_id]);
    return rows[0] ? mapTicket(rows[0]) : null;
  }

  async create_ticket(user_id: string, input: TicketInput) {
    return this.database.transaction(async (tx) => {
      await requireActiveAccount(tx, user_id);
      if (input.ride_id) {
        const { rows } = await tx.query<{ id: string }>(supportSql.ownedRide, [
          input.ride_id,
          user_id,
        ]);
        if (!rows[0])
          throw new AppError(
            404,
            'RIDE_NOT_FOUND',
            SUPPORT_RIDE_NOT_FOUND_MESSAGE,
          );
      }
      const { rows: tickets } = await tx.query<Ticket>(
        supportSql.createTicket,
        [
          await nextEntityId(tx),
          user_id,
          input.ride_id,
          input.subject,
          input.priority,
          'ASSISTANT',
          input.mode === 'INFORMATION' ? 'INFORMATION' : 'GENERAL',
        ],
      );
      const ticket = tickets[0]!;
      const { rows: messages } = await tx.query<Message>(
        supportSql.createMessage,
        [await nextEntityId(tx), ticket.id, user_id, input.body, null],
      );
      await tx.query(supportAiSql.enqueue, [
        await nextEntityId(tx),
        ticket.id,
        messages[0]!.id,
      ]);
      await insertUserLog(tx, {
        actor_id: user_id,
        entity_type: 'SupportTicket',
        entity_id: ticket.id,
        action: 'CREATE_SUPPORT_TICKET',
        after_data: { ticket_id: ticket.id, message_id: messages[0]!.id },
      });
      return mapTicket({ ...ticket, messages, assistant_pending: true });
    });
  }

  async create_message(
    user_id: string,
    ticket_id: string,
    input: MessageInput,
  ) {
    return this.database.transaction(async (tx) => {
      await requireActiveAccount(tx, user_id);
      if (input.client_message_key) {
        const locked = await tx.query(supportSql.lockTicket, [
          ticket_id,
          user_id,
        ]);
        if (!locked.rowCount) return null;
        const {
          rows: [existing],
        } = await tx.query<Message>(supportSql.existingMessage, [
          ticket_id,
          user_id,
          input.client_message_key,
        ]);
        if (existing) {
          if (existing.body !== input.body) {
            throw new AppError(
              409,
              'SUPPORT_MESSAGE_KEY_CONFLICT',
              'The message has already been sent.',
            );
          }
          return existing;
        }
      }
      const updated = await tx.query<{ id: string; routing: string }>(
        supportSql.reopenTicket,
        [ticket_id, user_id],
      );
      if (!updated.rows[0]) {
        if (
          (await tx.query(supportSql.lockTicket, [ticket_id, user_id])).rowCount
        ) {
          throw new AppError(
            409,
            'SUPPORT_CONVERSATION_READ_ONLY',
            'This conversation is closed or awaiting closure.',
          );
        }
        return null;
      }
      const { rows } = await tx.query<Message>(supportSql.createMessage, [
        await nextEntityId(tx),
        ticket_id,
        user_id,
        input.body,
        input.client_message_key ?? null,
      ]);
      const message = rows[0]!;
      if (updated.rows[0].routing === 'ASSISTANT') {
        await tx.query(supportAiSql.enqueue, [
          await nextEntityId(tx),
          ticket_id,
          message.id,
        ]);
      }
      if (updated.rows[0].routing === 'AGENT_ASSIGNED') {
        await tx.query(supportNotice, [
          await nextEntityId(tx),
          ticket_id,
          'New support message',
          'A customer replied in your assigned support conversation.',
          true,
        ]);
      }
      await insertUserLog(tx, {
        actor_id: user_id,
        entity_type: 'SupportMessage',
        entity_id: message.id,
        action: 'CREATE_SUPPORT_MESSAGE',
        after_data: { ticket_id, message_id: message.id },
      });
      return message;
    });
  }
}
