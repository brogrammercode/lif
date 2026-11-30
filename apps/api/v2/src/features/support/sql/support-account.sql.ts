const activeRide = `r.status IN ('REQUESTED','SEARCHING','DRIVER_ASSIGNED','DRIVER_ARRIVING','DRIVER_WAITING','IN_PROGRESS')`;
const billableRide = `r.status NOT IN ('CANCELLED','EXPIRED','NO_DRIVER_FOUND')`;

export const supportAccountSql = {
  ride: `SELECT r.id,r.status::text,r.pickup_address,r.dropoff_address,r.currency,
    CASE WHEN ${billableRide} THEN r.final_fare::text END AS final_fare,
    CASE WHEN ${billableRide} THEN r.estimated_fare::text END AS estimated_fare,
    CASE WHEN ${billableRide} THEN p.status::text END AS payment_status,
    CASE WHEN ${billableRide} THEN p.collection_method::text END AS payment_method,
    CASE WHEN ${billableRide} THEN p.amount::text END AS payment_amount,
    COALESCE(r.completed_at,r.requested_at,r.created_at) AS ride_at,
    r.rider_id<>$1 AS driver_trip
    FROM rides r LEFT JOIN driver_profiles d ON d.id=r.driver_id
    LEFT JOIN payments p ON p.ride_id=r.id
    WHERE ((r.rider_id=$1 AND (NOT $2::boolean OR ($3::text IS NOT NULL AND NOT $6::boolean)))
      OR ($2::boolean AND d.user_id=$1)) AND r.status<>'DRAFT'
      AND ($3::text IS NULL OR r.id=$3)
      AND CASE $4::text WHEN 'active' THEN ${activeRide}
        WHEN 'completed' THEN r.status='COMPLETED' WHEN 'previous' THEN NOT (${activeRide}) ELSE TRUE END
    ORDER BY r.created_at DESC,r.id DESC LIMIT $5`,
  topUp: `SELECT t.amount_paise::text,t.status::text,w.currency,t.updated_at
    FROM wallet_topups t JOIN wallets w ON w.id=t.wallet_id
    WHERE w.user_id=$1 AND w.kind='RIDER' AND ($2::text IS NULL OR t.status::text=$2
      OR ($2='PENDING' AND t.status::text IN ('CREATING','AUTHORIZED')))
    ORDER BY t.created_at DESC,t.id DESC LIMIT 1`,
  profile: `SELECT NULLIF(TRIM(CONCAT_WS(' ',first_name,last_name)),'') AS name,
    role::text, email IS NOT NULL AS has_email, phone_e164 IS NOT NULL AS has_phone,
    avatar_url IS NOT NULL AS has_avatar FROM users WHERE id=$1`,
  vehicles: `SELECT v.make,v.model,v.status::text FROM vehicles v JOIN driver_profiles d ON d.id=v.driver_id
    WHERE d.user_id=$1 ORDER BY v.updated_at DESC,v.id DESC LIMIT 3`,
  partner: `SELECT a.status::text, e.status::text AS exit_status, e.rejection_reason,
    (SELECT f.rejection_reason FROM partner_application_fields f WHERE f.application_id=a.id
      AND f.rejection_reason IS NOT NULL ORDER BY f.updated_at DESC,f.id DESC LIMIT 1) AS correction
    FROM partner_applications a LEFT JOIN partner_exit_requests e ON e.application_id=a.id
    WHERE a.user_id=$1 ORDER BY (a.current_user_id=$1) DESC NULLS LAST,a.created_at DESC,a.id DESC LIMIT 1`,
  places: `SELECT label,address FROM saved_places WHERE user_id=$1 ORDER BY updated_at DESC,id DESC LIMIT 3`,
  notifications: `SELECT title,read_at,created_at FROM notifications WHERE user_id=$1 AND channel='IN_APP'
    ORDER BY created_at DESC,id DESC LIMIT 3`,
  support: `SELECT subject,status::text,routing FROM support_tickets WHERE user_id=$1
    ORDER BY (id=$2) DESC,updated_at DESC,id DESC LIMIT 3`,
  emergency: `SELECT count(*)::int AS total FROM emergency_contacts WHERE user_id=$1`,
  payout: `SELECT p.amount_paise::text,p.updated_at,w.currency,p.id
    FROM driver_payouts p JOIN wallets w ON w.id=p.wallet_id
    WHERE w.user_id=$1 AND w.kind='DRIVER' AND p.status='PAID'
    ORDER BY p.updated_at DESC,p.id DESC LIMIT 1`,
  payoutMethod: `SELECT status::text FROM driver_payout_methods WHERE driver_id=$1
    ORDER BY is_default DESC,updated_at DESC,id DESC LIMIT 1`,
};
