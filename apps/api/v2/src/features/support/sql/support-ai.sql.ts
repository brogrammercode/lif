import { supportMessageTime } from './support.sql.js';

export const supportAiSql = {
  enqueue: `INSERT INTO support_ai_jobs (id,ticket_id,trigger_message_id) VALUES ($1,$2,$3)
    ON CONFLICT (trigger_message_id) DO NOTHING`,
  supersede: `UPDATE support_ai_jobs SET state='SUPERSEDED',lease_token=NULL,lease_until=NULL
    WHERE ticket_id=$1 AND state IN ('PENDING','RUNNING')`,
  claim: `WITH candidate AS (
    SELECT j.id FROM support_ai_jobs j JOIN support_tickets t ON t.id=j.ticket_id
    JOIN support_messages m ON m.id=j.trigger_message_id
    WHERE ($1::text IS NULL OR j.ticket_id=$1) AND t.routing='ASSISTANT' AND t.status NOT IN ('RESOLVED','CLOSED')
      AND (j.state='PENDING' OR (j.state='RUNNING' AND j.lease_until<clock_timestamp()))
      AND NOT EXISTS (SELECT 1 FROM support_messages n WHERE n.ticket_id=t.id AND n.sender_kind='USER'
        AND (n.created_at,n.id)>(m.created_at,m.id))
    ORDER BY j.created_at,j.id LIMIT 1 FOR UPDATE OF j SKIP LOCKED
  ) UPDATE support_ai_jobs j SET state='RUNNING', attempts=attempts+1, lease_token=$2,lease_until=clock_timestamp()+interval '40 seconds'
    FROM candidate c,support_messages m WHERE j.id=c.id AND m.id=j.trigger_message_id
    RETURNING j.id,j.ticket_id,j.trigger_message_id,j.attempts,m.body`,
  reserve: `INSERT INTO support_ai_usage(day,calls)
    SELECT (statement_timestamp() AT TIME ZONE 'UTC')::date,1 WHERE $1::int>0
    ON CONFLICT(day) DO UPDATE SET calls=support_ai_usage.calls+1 WHERE support_ai_usage.calls<$1 RETURNING statement_timestamp() AS reserved_at`,
  current: `SELECT j.id FROM support_ai_jobs j JOIN support_messages m ON m.id=j.trigger_message_id
    WHERE j.id=$1 AND j.lease_token=$2 AND j.state='RUNNING'
      AND j.lease_until>clock_timestamp()
      AND NOT EXISTS (SELECT 1 FROM support_messages n WHERE n.ticket_id=j.ticket_id AND n.sender_kind='USER'
        AND (n.created_at,n.id)>(m.created_at,m.id))`,
  finish: `UPDATE support_ai_jobs SET state=$3,resolution=$4,lease_token=NULL,lease_until=NULL
    WHERE id=$1 AND lease_token=$2 AND state='RUNNING'`,
  reply: `INSERT INTO support_messages (id,ticket_id,sender_kind,body,client_message_key,created_at,updated_at)
    VALUES ($1,$2,$3,$4,$5,${supportMessageTime},clock_timestamp()) ON CONFLICT(ticket_id,client_message_key) DO NOTHING`,
  handoff: `UPDATE support_tickets SET routing='AGENT_QUEUE',version=version+1,updated_at=clock_timestamp()
    WHERE id=$1 AND routing='ASSISTANT'`,
};
