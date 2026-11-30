import { supportCustomerUnread } from './support-workflow.sql.js';

const ticketColumns =
  'id, user_id, ride_id, status, priority, subject, created_at, updated_at, resolved_at, routing, category, close_requested_by';
const messageColumns =
  'id, ticket_id, author_id, body, attachments, created_at, updated_at, sender_kind, helpful';
const canRateReply = `(m.sender_kind='ASSISTANT' OR (m.sender_kind='SYSTEM' AND EXISTS (
  SELECT 1 FROM support_ai_jobs j WHERE j.id=substring(m.client_message_key from 11)
  AND j.ticket_id=m.ticket_id AND m.client_message_key='assistant:'||j.id
  AND j.resolution='FAQ'
)))`;
const latestAnswer = `(SELECT m.id FROM support_messages m WHERE m.ticket_id=t.id
  AND m.visibility='PUBLIC' AND ${canRateReply} ORDER BY m.created_at DESC,m.id DESC LIMIT 1)`;
const agentMessage = `(m.sender_kind='AGENT' OR (m.sender_kind='USER' AND m.author_id<>t.user_id))`;
// Ticket writers hold its row lock, so this orders even same-millisecond writes.
export const supportMessageTime = `GREATEST(clock_timestamp(),
  (SELECT max(created_at) + interval '1 millisecond' FROM support_messages WHERE ticket_id=$2))`;
const projection = (
  detail = false,
) => `SELECT t.${ticketColumns.split(', ').join(', t.')},
  COALESCE(
    (SELECT jsonb_agg(to_jsonb(m) ORDER BY m.created_at,m.id)
      FROM (SELECT ${messageColumns
        .split(', ')
        .map((col) => 'm.' + col)
        .join(', ')}, ${canRateReply} AS can_rate,
        CASE WHEN m.answer_payload->>'required_role' IS NULL OR m.answer_payload->>'required_role'=viewer.role::text
          THEN m.answer_payload END AS answer_payload,
        CASE WHEN ${agentMessage} THEN COALESCE(m.agent_name,NULLIF(TRIM(CONCAT_WS(' ',a.first_name,a.last_name)),'')) END AS agent_name,
        CASE WHEN ${agentMessage} THEN CASE WHEN m.agent_name IS NOT NULL THEN m.agent_avatar_url ELSE a.avatar_url END END AS agent_avatar_url
        FROM support_messages m LEFT JOIN users a ON a.id=m.author_id AND ${agentMessage}
        WHERE m.ticket_id=t.id AND m.visibility='PUBLIC'
        ORDER BY m.created_at DESC,m.id DESC LIMIT 100) m),
    '[]'::jsonb
  ) AS messages
  , CASE WHEN t.routing='AGENT_ASSIGNED' THEN ${supportCustomerUnread} ELSE 0 END AS unread_count,
    CASE WHEN t.routing='AGENT_ASSIGNED' THEN t.agent_read_at END AS agent_read_at,
    CASE WHEN t.routing='AGENT_ASSIGNED' THEN t.customer_read_at END AS customer_read_at
  ${
    detail
      ? `, EXISTS (SELECT 1 FROM support_ai_jobs j WHERE j.ticket_id=t.id
    AND j.state IN ('PENDING','RUNNING')) AND t.routing='ASSISTANT' AS assistant_pending,
      ${latestAnswer} AS latest_answer_id`
      : ''
  }
  FROM support_tickets t JOIN users viewer ON viewer.id=t.user_id AND viewer.status='ACTIVE' AND viewer.deleted_at IS NULL`;

export const supportSql = {
  list: `${projection()} WHERE t.user_id = $1 ORDER BY t.updated_at DESC,t.id DESC LIMIT 50`,
  detail: `${projection(true)} WHERE t.user_id = $1 AND t.id = $2`,
  latestAnswer: `SELECT ${latestAnswer} AS id FROM support_tickets t WHERE t.id=$1`,
  feedback: `UPDATE support_messages m SET helpful=$4 FROM support_tickets t
    WHERE t.user_id=$1 AND t.id=$2 AND m.ticket_id=t.id AND m.id=$3
      AND m.visibility='PUBLIC' AND ${canRateReply} RETURNING m.id`,
  ownedRide: `SELECT r.id FROM rides r LEFT JOIN driver_profiles d ON d.id = r.driver_id
    WHERE r.id = $1 AND (r.rider_id = $2 OR d.user_id = $2)`,
  createTicket: `INSERT INTO support_tickets (id, user_id, ride_id, subject, priority, updated_at, routing, category)
    VALUES ($1, $2, $3, $4, $5::"TicketPriority", clock_timestamp(),$6,$7) RETURNING ${ticketColumns}`,
  lockTicket: `SELECT id FROM support_tickets WHERE id=$1 AND user_id=$2 FOR UPDATE`,
  existingMessage: `SELECT ${messageColumns} FROM support_messages
    WHERE ticket_id=$1 AND author_id=$2 AND client_message_key=$3`,
  createMessage: `INSERT INTO support_messages (id, ticket_id, author_id, body, client_message_key, created_at, updated_at)
    VALUES ($1, $2, $3, $4, $5, ${supportMessageTime}, clock_timestamp()) RETURNING ${messageColumns}`,
  reopenTicket: `UPDATE support_tickets SET status=CASE WHEN status='WAITING_FOR_USER' AND assigned_agent_id IS NOT NULL THEN 'IN_PROGRESS'::"TicketStatus" WHEN status IN ('RESOLVED','WAITING_FOR_USER') THEN 'OPEN'::"TicketStatus" ELSE status END, version=version+1, resolved_at=NULL, updated_at=clock_timestamp()
    WHERE id = $1 AND user_id = $2 AND status <> 'CLOSED' AND close_requested_by IS NULL RETURNING id,routing`,
};
