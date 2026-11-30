// Shared by the inbox and the existing admin pending-count endpoint.
export const supportNeedsAgent = `(t.routing='AGENT_QUEUE' OR (t.routing='AGENT_ASSIGNED'
  AND NOT EXISTS(SELECT 1 FROM users a WHERE a.id=t.assigned_agent_id
    AND a.role='ADMIN' AND a.status='ACTIVE' AND a.deleted_at IS NULL)))`;

export const supportAgentUnread = `(SELECT count(*)::int FROM support_messages m
  WHERE m.ticket_id=t.id AND m.visibility='PUBLIC' AND m.sender_kind='USER'
    AND m.author_id=t.user_id AND (t.agent_read_at IS NULL OR m.created_at>t.agent_read_at))`;

export const supportCustomerUnread = `(SELECT count(*)::int FROM support_messages m
  WHERE m.ticket_id=t.id AND m.visibility='PUBLIC' AND m.sender_kind='AGENT'
    AND (t.customer_read_at IS NULL OR m.created_at>t.customer_read_at))`;

export const supportNotice = `INSERT INTO notifications(id,user_id,type,title,body,data,updated_at)
  SELECT $1,u.id,'SYSTEM',$3,$4,jsonb_build_object('ticket_id',$2::text),clock_timestamp()
  FROM support_tickets t JOIN users u ON u.id=CASE WHEN $5::boolean THEN t.assigned_agent_id ELSE t.user_id END
  WHERE t.id=$2 AND u.status='ACTIVE' AND u.deleted_at IS NULL AND (NOT $5::boolean OR u.role='ADMIN')`;

export const supportActionable = `(${supportNeedsAgent} OR (t.assigned_agent_id=$1
  AND t.routing='AGENT_ASSIGNED' AND (t.close_requested_by='USER' OR ${supportAgentUnread}>0)))`;
