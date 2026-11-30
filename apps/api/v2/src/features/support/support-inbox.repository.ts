import { Injectable } from '@nestjs/common';
import { AppError } from '../../core/error.js';
import {
  requireActiveAccount,
  requireActiveAdmin,
} from '../../database/account-locks.js';
import { nextEntityId } from '../../database/entity-id.js';
import { PostgresService } from '../../database/postgres.service.js';
import { insertUserLog } from '../../database/user-log.js';
import { supportAiSql } from './sql/support-ai.sql.js';
import { supportMessageTime, supportSql } from './sql/support.sql.js';
import type { AgentAction, InboxQuery } from './dto/agent.dto.js';

type Case = {
  id: string;
  user_id: string;
  status: string;
  routing: string;
  version: number;
  assigned_agent_id: string | null;
  assignee_active: boolean;
};
const conflict = () =>
  new AppError(
    409,
    'SUPPORT_CASE_CHANGED',
    'Reload the case before continuing.',
  );
const missing = () =>
  new AppError(404, 'TICKET_NOT_FOUND', 'Support case not found.');

@Injectable()
export class SupportInboxRepository {
  constructor(private readonly db: PostgresService) {}

  async list(query: InboxQuery) {
    return (
      await this.db.query(
        `SELECT t.id,t.subject,t.category,t.priority,t.status,t.routing,t.updated_at,t.assigned_agent_id,t.version,
        NULLIF(concat_ws(' ',u.first_name,u.last_name),'') AS customer_name,
        NULLIF(concat_ws(' ',a.first_name,a.last_name),'') AS assigned_agent_name,
        COALESCE(a.role='ADMIN' AND a.status='ACTIVE' AND a.deleted_at IS NULL,false) AS assignee_active
        FROM support_tickets t JOIN users u ON u.id=t.user_id LEFT JOIN users a ON a.id=t.assigned_agent_id
        WHERE ($1='ALL' OR ($1='OPEN' AND t.status NOT IN ('RESOLVED','CLOSED'))
          OR ($1='RESOLVED' AND t.status IN ('RESOLVED','CLOSED')))
        ORDER BY t.priority DESC,t.updated_at DESC,t.id DESC LIMIT 25 OFFSET $2`,
        [query.view, (query.page - 1) * 25],
      )
    ).rows;
  }

  async detail(id: string) {
    const {
      rows: [ticket],
    } = await this.db.query(
      `SELECT t.id,t.subject,t.category,t.priority,t.status,t.routing,t.ride_id,t.user_id,t.assigned_agent_id,t.version,
        NULLIF(concat_ws(' ',u.first_name,u.last_name),'') AS customer_name,
        NULLIF(concat_ws(' ',a.first_name,a.last_name),'') AS assigned_agent_name,
        COALESCE(a.role='ADMIN' AND a.status='ACTIVE' AND a.deleted_at IS NULL,false) AS assignee_active,
        COALESCE((SELECT jsonb_agg(to_jsonb(m) ORDER BY m.created_at,m.id) FROM
          (SELECT id,sender_kind,visibility,body,created_at FROM support_messages WHERE ticket_id=t.id ORDER BY created_at DESC,id DESC LIMIT 100) m),'[]'::jsonb) AS messages
        FROM support_tickets t JOIN users u ON u.id=t.user_id LEFT JOIN users a ON a.id=t.assigned_agent_id WHERE t.id=$1`,
      [id],
    );
    if (!ticket) throw missing();
    return ticket;
  }

  async handoff(actor: string, id: string) {
    await this.db.transaction(async (tx) => {
      await requireActiveAccount(tx, actor);
      const {
        rows: [ticket],
      } = await tx.query<Case>(
        'SELECT id,status,routing FROM support_tickets WHERE id=$1 AND user_id=$2 FOR UPDATE',
        [id, actor],
      );
      if (!ticket) throw missing();
      if (['RESOLVED', 'CLOSED'].includes(ticket.status)) throw conflict();
      if (ticket.routing !== 'ASSISTANT') return;
      await tx.query(
        "UPDATE support_tickets SET routing='AGENT_QUEUE',version=version+1,updated_at=clock_timestamp() WHERE id=$1",
        [id],
      );
      await tx.query(supportAiSql.supersede, [id]);
      await insertUserLog(tx, {
        actor_id: actor,
        entity_type: 'SupportTicket',
        entity_id: id,
        action: 'HANDOFF_SUPPORT_TICKET',
      });
    });
  }

  async rateAnswer(
    actor: string,
    id: string,
    messageId: string,
    helpful: boolean,
  ) {
    await this.db.transaction(async (tx) => {
      await requireActiveAccount(tx, actor);
      const result = await tx.query(supportSql.feedback, [
        actor,
        id,
        messageId,
        helpful,
      ]);
      if (!result.rowCount)
        throw new AppError(
          404,
          'SUPPORT_REPLY_NOT_FOUND',
          'This reply is unavailable for feedback.',
        );
    });
  }

  async acknowledgeAnswer(actor: string, id: string) {
    await this.db.transaction(async (tx) => {
      await requireActiveAccount(tx, actor);
      const {
        rows: [ticket],
      } = await tx.query<Case>(
        'SELECT id,status,routing FROM support_tickets WHERE id=$1 AND user_id=$2 FOR UPDATE',
        [id, actor],
      );
      if (!ticket) throw missing();
      if (ticket.routing === 'ASSISTANT' && ticket.status === 'RESOLVED')
        return;
      if (ticket.routing !== 'ASSISTANT' || ticket.status === 'CLOSED')
        throw conflict();
      const last = await tx.query(
        `SELECT sender_kind FROM support_messages WHERE ticket_id=$1 AND visibility='PUBLIC'
          ORDER BY created_at DESC,id DESC LIMIT 1`,
        [id],
      );
      if (!['ASSISTANT', 'SYSTEM'].includes(last.rows[0]?.sender_kind))
        throw conflict();
      await tx.query(
        "UPDATE support_tickets SET status='RESOLVED',resolved_at=clock_timestamp(),version=version+1,updated_at=clock_timestamp() WHERE id=$1",
        [id],
      );
      await insertUserLog(tx, {
        actor_id: actor,
        entity_type: 'SupportTicket',
        entity_id: id,
        action: 'ACCEPT_SUPPORT_ANSWER',
      });
    });
  }

  async act(actor: string, id: string, input: AgentAction) {
    await this.db.transaction(async (tx) => {
      await requireActiveAdmin(tx, actor);
      const {
        rows: [ticket],
      } = await tx.query<Case>(
        `SELECT t.id,t.user_id,t.status,t.version,t.assigned_agent_id,t.routing,
          COALESCE(a.role='ADMIN' AND a.status='ACTIVE' AND a.deleted_at IS NULL,false) AS assignee_active
          FROM support_tickets t LEFT JOIN users a ON a.id=t.assigned_agent_id
          WHERE t.id=$1 FOR UPDATE OF t`,
        [id],
      );
      if (!ticket) throw missing();
      if (
        ticket.version !== input.version ||
        ['RESOLVED', 'CLOSED'].includes(ticket.status)
      )
        throw conflict();
      if (input.action === 'CLAIM') {
        if (
          ticket.routing === 'ASSISTANT' ||
          (ticket.assignee_active && ticket.assigned_agent_id !== actor)
        )
          throw conflict();
        await tx.query(
          "UPDATE support_tickets SET assigned_agent_id=$2,routing='AGENT_ASSIGNED',status='IN_PROGRESS',version=version+1,updated_at=clock_timestamp() WHERE id=$1",
          [id, actor],
        );
        await tx.query(supportAiSql.supersede, [id]);
      } else {
        if (ticket.assigned_agent_id !== actor) throw conflict();
        const isNote = input.action === 'NOTE';
        await tx.query(
          `INSERT INTO support_messages(id,ticket_id,author_id,sender_kind,visibility,body,created_at,updated_at)
            VALUES($1,$2,$3,'AGENT',$4,$5,${supportMessageTime},clock_timestamp())`,
          [
            nextEntityId(),
            id,
            actor,
            isNote ? 'INTERNAL' : 'PUBLIC',
            input.body,
          ],
        );
        const status =
          input.action === 'RESOLVE'
            ? 'RESOLVED'
            : input.action === 'WAIT'
              ? 'WAITING_FOR_USER'
              : isNote
                ? ticket.status
                : 'IN_PROGRESS';
        if (isNote) {
          await tx.query(
            'UPDATE support_tickets SET version=version+1 WHERE id=$1',
            [id],
          );
        } else {
          await tx.query(
            `UPDATE support_tickets SET status=$2::"TicketStatus",
            resolved_at=CASE WHEN $2='RESOLVED' THEN clock_timestamp() ELSE NULL END,
            version=version+1,updated_at=clock_timestamp() WHERE id=$1`,
            [id, status],
          );
          await tx.query(
            `INSERT INTO notifications(id,user_id,type,title,body,data,updated_at)
            VALUES($1,$2,'SYSTEM',$3,$4,jsonb_build_object('ticket_id',$5::text),clock_timestamp())`,
            [
              nextEntityId(),
              ticket.user_id,
              status === 'RESOLVED'
                ? 'Support case resolved'
                : 'Support replied',
              'Open your support conversation for the update.',
              id,
            ],
          );
        }
      }
      await insertUserLog(tx, {
        actor_id: actor,
        entity_type: 'SupportTicket',
        entity_id: id,
        action: input.action + '_SUPPORT_TICKET',
      });
    });
    return this.detail(id);
  }
}
