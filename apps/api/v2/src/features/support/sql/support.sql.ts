const ticketColumns =
  'id, user_id, ride_id, status, priority, subject, created_at, updated_at, resolved_at, routing, category';
const messageColumns =
  'id, ticket_id, author_id, body, attachments, created_at, updated_at, sender_kind';
// Ticket writers hold its row lock, so this orders even same-millisecond writes.
export const supportMessageTime = `GREATEST(clock_timestamp(),
  (SELECT max(created_at) + interval '1 millisecond' FROM support_messages WHERE ticket_id=$2))`;
const projection = `SELECT t.${ticketColumns.split(', ').join(', t.')},
  COALESCE(
    (SELECT jsonb_agg(to_jsonb(m) ORDER BY m.created_at,m.id)
      FROM (SELECT ${messageColumns} FROM support_messages WHERE ticket_id = t.id AND visibility='PUBLIC' ORDER BY created_at DESC,id DESC LIMIT 100) m),
    '[]'::jsonb
  ) AS messages
  FROM support_tickets t`;

export const supportSql = {
  list: `${projection} WHERE t.user_id = $1 ORDER BY t.updated_at DESC,t.id DESC LIMIT 50`,
  detail: `${projection} WHERE t.user_id = $1 AND t.id = $2`,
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
    WHERE id = $1 AND user_id = $2 AND status <> 'CLOSED' RETURNING id,routing`,
};
