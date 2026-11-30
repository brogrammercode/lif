export const supportAiSettingsSql = {
  read: "SELECT * FROM support_ai_settings WHERE id='default'",
  update: `UPDATE support_ai_settings SET enabled=$2,model_id=$3,daily_limit=$4,minute_limit=$5,
    account_context_enabled=COALESCE($6::boolean,account_context_enabled),
    version=version+1,updated_at=clock_timestamp() WHERE id='default' AND version=$1 RETURNING *`,
  minute: `SELECT COUNT(*)::int AS calls FROM support_ai_calls
    WHERE created_at > statement_timestamp() - interval '1 minute'`,
  reserveCall: `INSERT INTO support_ai_calls(id,model_id,created_at) VALUES($1,$2,$3)`,
  completeCall: `UPDATE support_ai_calls SET outcome=$2,input_tokens=$3,output_tokens=$4,
    estimated_neurons=$5,duration_ms=$6 WHERE id=$1 AND outcome='PENDING'`,
  dashboard: `WITH bounds AS (
    SELECT (statement_timestamp() AT TIME ZONE 'UTC')::date AS day,
      date_trunc('day',statement_timestamp(),'UTC') AS beginning
  ), activity AS (
    SELECT model_id, COUNT(*)::int AS calls,
      COUNT(*) FILTER (WHERE outcome='ANSWER')::int AS answers,
      COUNT(*) FILTER (WHERE outcome='NO_ANSWER')::int AS no_answer,
      COUNT(*) FILTER (WHERE outcome='ERROR')::int AS errors,
      COUNT(*) FILTER (WHERE outcome='PENDING' AND created_at > statement_timestamp() - interval '60 seconds')::int AS in_flight,
      COUNT(*) FILTER (WHERE outcome='PENDING' AND created_at <= statement_timestamp() - interval '60 seconds')::int AS incomplete,
      COUNT(input_tokens)::int AS metered,
      SUM(input_tokens)::float8 AS input_tokens, SUM(output_tokens)::float8 AS output_tokens,
      SUM(estimated_neurons) AS estimated_neurons, ROUND(AVG(duration_ms))::int AS average_ms
    FROM support_ai_calls,bounds WHERE created_at>=beginning GROUP BY model_id
  ), requests AS (
    SELECT COUNT(*)::int AS requests,
      COUNT(*) FILTER (WHERE resolution='FAQ')::int AS faq_replies,
      COUNT(*) FILTER (WHERE resolution='MODEL')::int AS model_replies,
      COUNT(*) FILTER (WHERE resolution='ACCOUNT')::int AS account_replies,
      COUNT(*) FILTER (WHERE resolution='UNAVAILABLE')::int AS unavailable_replies,
      COUNT(*) FILTER (WHERE state='HANDED_OFF')::int AS handoffs
    FROM support_ai_jobs,bounds WHERE created_at>=beginning
  )
  SELECT to_char(bounds.day,'YYYY-MM-DD') AS day,
    beginning + interval '24 hours' AS resets_at, requests.*,
    COALESCE(u.calls,0) AS provider_calls,
    (SELECT SUM(estimated_neurons) FROM activity) AS estimated_neurons,
    (SELECT count(*)::int FROM support_ai_calls WHERE created_at > statement_timestamp() - interval '1 minute') AS last_minute_calls,
    COALESCE((SELECT jsonb_agg(to_jsonb(activity) ORDER BY calls DESC,model_id) FROM activity),'[]'::jsonb) AS models
  FROM bounds CROSS JOIN requests LEFT JOIN support_ai_usage u ON u.day=bounds.day`,
};
