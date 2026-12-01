import { offerAudience } from './offer-visibility.sql.js';

const today = "(statement_timestamp() AT TIME ZONE 'Asia/Kolkata')::date";
// Match the driver access rules used by travel context and the driver wallet.
export const engagementDriverAccess = `
  (u.role='DRIVER' OR u.partner_activated_at IS NOT NULL)
  AND NOT EXISTS (
    SELECT 1 FROM partner_applications a
    WHERE a.current_user_id=u.id AND a.status<>'ACTIVATED'
  )`;

export const engagementAccountSql = `account AS (
  SELECT u.id, CASE WHEN ${engagementDriverAccess} THEN 'DRIVER' ELSE 'RIDER' END AS role
  FROM users u WHERE u.id=$1 AND u.status='ACTIVE' AND u.deleted_at IS NULL
)`;

const rideDay = "(r.completed_at AT TIME ZONE 'Asia/Kolkata')::date";
const distance =
  'GREATEST(0, COALESCE(r.actual_distance_m, r.estimated_distance_m, 0))';
const ownCompletion =
  "r.status='COMPLETED' AND (r.completed_at IS NULL OR r.completed_at <= statement_timestamp())";

const summary = `own_rides AS (
  SELECT ${rideDay} AS day, ${distance} AS metres FROM rides r
  WHERE ${ownCompletion} AND r.rider_id=(SELECT id FROM account WHERE role='RIDER')
  UNION ALL
  SELECT ${rideDay} AS day, ${distance} AS metres FROM rides r
  WHERE ${ownCompletion} AND r.driver_id=(
    SELECT d.id FROM account a JOIN driver_profiles d ON d.user_id=a.id WHERE a.role='DRIVER'
  )
), own_days AS (
  SELECT DISTINCT day FROM own_rides WHERE day IS NOT NULL
), own_islands AS (
  SELECT day, day - row_number() OVER (ORDER BY day)::int AS island FROM own_days
), own_streak AS (
  SELECT count(*)::int AS length FROM own_islands GROUP BY island HAVING max(day) >= ${today}-1
), summary AS (
  SELECT count(*)::int AS total_rides, COALESCE(sum(metres),0)::float8 AS total_metres,
    COALESCE((SELECT length FROM own_streak),0) AS current_streak
  FROM own_rides
)`;

const visibleOffers = `
  SELECT id,title,images,route,is_location_based AS "isLocationBased", updated_at FROM promotional_offers o
  WHERE kind='BANNER' AND enabled AND ${offerAudience('$1', '$2', '$3')}
  ORDER BY updated_at DESC, id DESC LIMIT 20`;

export const homeEngagement = `
  WITH ${engagementAccountSql}, ${summary}
  SELECT s.*, COALESCE((
    SELECT jsonb_agg(to_jsonb(o)-'updated_at' ORDER BY o.updated_at DESC,o.id DESC)
    FROM (${visibleOffers}) o
  ),'[]') AS offers
  FROM account a CROSS JOIN summary s`;
