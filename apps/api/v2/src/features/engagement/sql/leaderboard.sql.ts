import {
  engagementAccountSql,
  engagementDriverAccess,
} from './engagement.sql.js';

const liveKey = "DATE '1970-01-01'";
const today = "(transaction_timestamp() AT TIME ZONE 'Asia/Kolkata')::date";
const month = (day: string) => `date_trunc('month',${day}::timestamp)::date`;
const year = (day: string) => `date_trunc('year',${day}::timestamp)::date`;
const fromMonth = `COALESCE(${month('$1')},'-infinity'::date)`;
const fromYear = `COALESCE(${year('$1')},'-infinity'::date)`;

export const lastLeaderboardPublication = `
  SELECT (refreshed_at AT TIME ZONE 'Asia/Kolkata')::date::text AS day
  FROM leaderboard_periods WHERE period='weekly' AND period_start=${liveKey}`;

export const removeLeaderboardWindows = `
  DELETE FROM leaderboard_snapshots
  WHERE period IN ('weekly','lifetime')
    OR (period='monthly' AND period_start>=${fromMonth})
    OR (period='yearly' AND period_start>=${fromYear})`;

export const refreshLeaderboardSql = `
  WITH activity AS MATERIALIZED (
    SELECT actor.user_id,actor.role,(r.completed_at AT TIME ZONE 'Asia/Kolkata')::date AS day,
      GREATEST(0,COALESCE(r.actual_distance_m,r.estimated_distance_m,0)) AS metres
    FROM rides r
    LEFT JOIN driver_profiles d ON d.id=r.driver_id
    CROSS JOIN LATERAL (VALUES (r.rider_id,'RIDER'),(d.user_id,'DRIVER')) actor(user_id,role)
    WHERE r.status='COMPLETED' AND (r.completed_at IS NULL OR r.completed_at <= transaction_timestamp())
      AND actor.user_id IS NOT NULL
  ), days AS (
    SELECT DISTINCT user_id,role,day FROM activity WHERE day IS NOT NULL
  ), period_days AS (
    SELECT w.period,w.period_start,d.user_id,d.role,d.day
    FROM days d CROSS JOIN LATERAL (VALUES
      ('lifetime',${liveKey},true),('weekly',${liveKey},d.day>=${today}-6),
      ('monthly',${month('d.day')},d.day>=${fromMonth}),
      ('yearly',${year('d.day')},d.day>=${fromYear})
    ) w(period,period_start,eligible) WHERE w.eligible
  ), islands AS (
    SELECT period,period_start,user_id,role,day,day-row_number() OVER (
      PARTITION BY period,period_start,role,user_id ORDER BY day)::int AS island
    FROM period_days
  ), runs AS (
    SELECT period,period_start,user_id,role,count(*)::int AS streak,max(day) AS last_day
    FROM islands GROUP BY period,period_start,user_id,role,island
  ), best AS (
    SELECT period,period_start,user_id,role,max(streak) AS streak FROM runs WHERE period<>'lifetime'
    GROUP BY period,period_start,user_id,role
  ), current AS (
    SELECT user_id,role,streak FROM runs WHERE period='lifetime' AND last_day>=${today}-1
  ), totals AS (
    SELECT user_id,role,count(*)::int AS total_rides,sum(metres)::float8 AS total_metres
    FROM activity GROUP BY user_id,role
  ), stats AS (
    SELECT period,period_start,user_id,role,streak,0 AS total_rides,0::float8 AS total_metres FROM best
    UNION ALL
    SELECT 'lifetime',${liveKey},t.user_id,t.role,COALESCE(c.streak,0),t.total_rides,t.total_metres
    FROM totals t LEFT JOIN current c USING(user_id,role)
  ), published AS (
    INSERT INTO leaderboard_snapshots
      (period,period_start,role,user_id,rank,streak,total_rides,total_metres,refreshed_at,display_name,avatar_url)
    SELECT s.period,s.period_start,s.role,s.user_id,
      CASE WHEN s.period<>'lifetime' THEN dense_rank() OVER (
        PARTITION BY s.period,s.period_start,s.role ORDER BY s.streak DESC)::int END,
      s.streak,s.total_rides,s.total_metres,transaction_timestamp(),
      COALESCE(NULLIF(concat_ws(' ',NULLIF(split_part(btrim(u.first_name),' ',1),''),
        NULLIF(left(btrim(u.last_name),1),'') || '.'),''),initcap(s.role)),
      u.avatar_url
    FROM stats s JOIN users u ON u.id=s.user_id
    WHERE u.status='ACTIVE' AND u.deleted_at IS NULL AND (
      (s.role='DRIVER' AND (${engagementDriverAccess}))
        OR (s.role='RIDER' AND u.role='RIDER' AND NOT (${engagementDriverAccess}))
        OR (s.period='monthly' AND s.period_start<${month(today)})
        OR (s.period='yearly' AND s.period_start<${year(today)}))
    RETURNING period,period_start
  ), windows AS (
    SELECT period,period_start FROM published WHERE period IN ('monthly','yearly')
    UNION SELECT * FROM (VALUES ('weekly',${liveKey}),('monthly',${month(today)}),('yearly',${year(today)}))
      AS live(period,period_start)
  )
  INSERT INTO leaderboard_periods(period,period_start,refreshed_at)
  SELECT period,period_start,transaction_timestamp() FROM windows
  ON CONFLICT(period,period_start) DO UPDATE SET refreshed_at=EXCLUDED.refreshed_at`;

const latestPeriod = `SELECT period_start,refreshed_at FROM leaderboard_periods
  WHERE period=$2 ORDER BY period_start DESC LIMIT 1`;

export const leaderboardSql = `
  WITH ${engagementAccountSql}, latest AS (${latestPeriod}), page AS (
    SELECT s.rank,s.streak,s.user_id,s.avatar_url,
      CASE WHEN s.user_id=$1 THEN 'You' ELSE s.display_name END AS name,
      s.user_id=$1 AS is_me
    FROM leaderboard_snapshots s
    WHERE s.period=$2 AND s.period_start=COALESCE((SELECT period_start FROM latest),${liveKey})
      AND s.role=(SELECT role FROM account)
    ORDER BY s.rank,s.user_id LIMIT $3 OFFSET $4
  )
  SELECT a.role,COALESCE(l.total_rides,0) AS total_rides,COALESCE(l.total_metres,0)::float8 AS total_metres,
    COALESCE(l.streak,0) AS current_streak,m.rank AS my_rank,m.streak AS my_period_streak,
    COALESCE((SELECT jsonb_agg(to_jsonb(p)-'user_id' ORDER BY p.rank,p.user_id) FROM page p),'[]') AS rows
  FROM account a
  LEFT JOIN leaderboard_snapshots l ON l.user_id=a.id AND l.role=a.role AND l.period='lifetime'
    AND l.period_start=${liveKey}
  LEFT JOIN leaderboard_snapshots m ON m.user_id=a.id AND m.role=a.role AND m.period=$2
    AND m.period_start=COALESCE((SELECT period_start FROM latest),${liveKey})`;

export const adminLeaderboardSql = `
  WITH selected_period AS (
    SELECT period_start,refreshed_at FROM leaderboard_periods
    WHERE period=$2 AND ($3::date IS NULL OR period_start=$3::date)
    ORDER BY period_start DESC LIMIT 1
  ), page AS (
    SELECT s.user_id,s.rank,s.streak,s.display_name AS name,s.avatar_url
    FROM leaderboard_snapshots s
    WHERE s.period=$2 AND s.period_start=(SELECT period_start FROM selected_period) AND s.role=$1
    ORDER BY s.rank,s.user_id LIMIT $4 OFFSET $5
  )
  SELECT (SELECT refreshed_at FROM selected_period) AS refreshed_at,
    CASE WHEN $2<>'weekly' THEN (SELECT period_start::text FROM selected_period) END AS period_start,
    COALESCE((SELECT jsonb_agg(w.period_start::text ORDER BY w.period_start DESC) FROM (
      SELECT period_start FROM leaderboard_periods WHERE period=$2 AND $2<>'weekly'
      ORDER BY period_start DESC LIMIT 1200
    ) w),'[]') AS periods,
    COALESCE((SELECT jsonb_agg(to_jsonb(p) ORDER BY p.rank,p.user_id) FROM page p),'[]') AS rows`;
