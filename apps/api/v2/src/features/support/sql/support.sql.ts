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
export const agentClosureMessage = 'I requested to close this ticket.';
const agentMessage = `(m.sender_kind='AGENT' OR (m.sender_kind='USER' AND m.author_id<>t.user_id) OR closure.actor_id IS NOT NULL)`;
// Older closure events stored a system message. Recover its sender from the audit
// entry written with that message, including cases reassigned after the request.
export const supportMessageIdentityJoins = `LEFT JOIN LATERAL (
  SELECT l.actor_id FROM user_logs l
  WHERE m.sender_kind='SYSTEM' AND m.body='Support requested to close this ticket.'
    AND l.entity_type='SupportTicket' AND l.entity_id=m.ticket_id AND l.action='REQUEST_CLOSE_SUPPORT_TICKET'
    AND l.actor_id<>t.user_id AND l.created_at BETWEEN m.created_at - interval '10 seconds' AND m.created_at + interval '10 seconds'
  ORDER BY abs(extract(epoch FROM l.created_at-m.created_at)),l.id LIMIT 1
) closure ON true
LEFT JOIN users sender ON sender.id=COALESCE(m.author_id,closure.actor_id) AND ${agentMessage}`;
export const supportMessageIdentityColumns = `
  COALESCE(m.author_id,closure.actor_id) AS author_id,
  CASE WHEN closure.actor_id IS NOT NULL THEN 'AGENT' ELSE m.sender_kind END AS sender_kind,
  CASE WHEN closure.actor_id IS NOT NULL THEN '${agentClosureMessage}' ELSE m.body END AS body,
  CASE WHEN ${agentMessage} THEN COALESCE(m.agent_name,NULLIF(TRIM(CONCAT_WS(' ',sender.first_name,sender.last_name)),'')) END AS agent_name,
  CASE WHEN ${agentMessage} THEN CASE WHEN m.agent_name IS NOT NULL THEN m.agent_avatar_url ELSE sender.avatar_url END END AS agent_avatar_url`;
// Ticket writers hold its row lock, so this orders even same-millisecond writes.
export const supportMessageTime = `GREATEST(clock_timestamp(),
  (SELECT max(created_at) + interval '1 millisecond' FROM support_messages WHERE ticket_id=$2))`;
const projection = (
  detail = false,
) => `SELECT t.${ticketColumns.split(', ').join(', t.')},
  COALESCE(
    (SELECT jsonb_agg(to_jsonb(m) ORDER BY m.created_at,m.id)
      FROM (SELECT m.id,m.ticket_id,m.attachments,m.created_at,m.updated_at,m.helpful,
        ${supportMessageIdentityColumns}, ${canRateReply} AS can_rate,
        CASE WHEN m.answer_payload->>'required_role' IS NULL OR m.answer_payload->>'required_role'=viewer.role::text
          THEN m.answer_payload END AS answer_payload
        FROM support_messages m ${supportMessageIdentityJoins}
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
  list: `${projection()} WHERE t.user_id = $1
    AND (NOT $2::boolean OR t.status IN ('OPEN','IN_PROGRESS','WAITING_FOR_USER'))
    ORDER BY t.updated_at DESC,t.id DESC LIMIT 50 OFFSET $3`,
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
