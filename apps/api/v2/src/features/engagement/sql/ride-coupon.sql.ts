import { offerAudience } from './offer-visibility.sql.js';

const checkout = `checkout AS (
  SELECT r.id,r.final_fare,r.pickup_latitude,r.pickup_longitude,u.id AS actor_id,u.role::text AS role,
    r.rider_id=u.id AS is_rider,
    (r.status='COMPLETED' AND r.currency='INR' AND r.final_fare>1 AND d.id IS NOT NULL
      AND (p.id IS NULL OR (p.status='PENDING' AND p.collection_method IS NULL AND p.provider IS NULL
        AND p.provider_payment_id IS NULL AND p.provider_order_id IS NULL))
      AND NOT EXISTS(SELECT 1 FROM ride_settlement_reviews s WHERE s.ride_id=r.id)) AS editable
  FROM rides r
  LEFT JOIN driver_profiles d ON d.id=r.driver_id
  LEFT JOIN payments p ON p.ride_id=r.id
  JOIN users u ON u.id=$2 AND u.status='ACTIVE' AND u.deleted_at IS NULL
  WHERE r.id=$1 AND ((r.rider_id=u.id AND u.role='RIDER') OR (d.user_id=u.id AND u.role='DRIVER'))
)`;

const discount = `LEAST(c.final_fare-1,
  CASE WHEN o.discount_mode='PERCENT' THEN round(c.final_fare*o.discount_value/100,2)
    ELSE o.discount_value END)`;
const eligible = `
  c.editable AND o.kind='COUPON' AND o.enabled AND o.expires_at>statement_timestamp()
  AND o.coupon_role IN ('BOTH',c.role)
  AND ${offerAudience('c.actor_id', 'c.pickup_latitude', 'c.pickup_longitude')}
  AND ${discount}>0
  AND (o.redemption_limit IS NULL OR o.redemption_limit>(
    SELECT count(*) FROM ride_coupon_redemptions x WHERE x.offer_id=o.id AND x.ride_id<>c.id))
  AND (o.account_limit IS NULL OR o.account_limit>(
    SELECT count(*) FROM ride_coupon_redemptions x WHERE x.offer_id=o.id AND x.user_id=c.actor_id AND x.ride_id<>c.id))`;

const applied = `SELECT x.offer_id AS id,x.title,x.coupon_code AS code,x.discount_amount::text,x.payable_amount::text,
  x.user_id,o.images FROM ride_coupon_redemptions x JOIN promotional_offers o ON o.id=x.offer_id WHERE x.ride_id=$1`;

export const rideCouponSql = {
  context: `WITH ${checkout}, applied AS (${applied})
    SELECT c.final_fare::text AS original_amount,COALESCE(a.payable_amount,c.final_fare::text) AS payable_amount,
      COALESCE(c.editable AND (c.is_rider OR a.id IS NULL OR a.user_id=c.actor_id),false) AS editable,
      CASE WHEN a.id IS NOT NULL THEN to_jsonb(a)-'user_id' END AS applied,
      COALESCE((SELECT jsonb_agg(to_jsonb(x)-'updated_at' ORDER BY x.updated_at DESC,x.id DESC) FROM (
        SELECT o.id,o.title,o.coupon_code AS code,o.images,(${discount})::text AS discount_amount,
          (c.final_fare-${discount})::text AS payable_amount,o.updated_at
        FROM promotional_offers o
        WHERE ${eligible} AND (c.is_rider OR a.id IS NULL OR a.user_id=c.actor_id)
        ORDER BY o.updated_at DESC,o.id DESC LIMIT 12
      ) x),'[]') AS offers
    FROM checkout c LEFT JOIN applied a ON true`,
  lock: "SELECT id FROM promotional_offers WHERE id=$1 AND kind='COUPON' FOR UPDATE",
  lockCode:
    "SELECT id FROM promotional_offers WHERE coupon_code=$1 AND kind='COUPON' FOR UPDATE",
  candidate: `WITH ${checkout}
    SELECT o.id,o.coupon_code AS code,o.title,(${discount})::text AS discount_amount,
      (c.final_fare-${discount})::text AS payable_amount
    FROM checkout c CROSS JOIN promotional_offers o WHERE o.id=$3 AND ${eligible}`,
  candidateCode: `WITH ${checkout}
    SELECT o.id,o.coupon_code AS code,o.title,(${discount})::text AS discount_amount,
      (c.final_fare-${discount})::text AS payable_amount
    FROM checkout c CROSS JOIN promotional_offers o WHERE o.coupon_code=$3 AND ${eligible}`,
  apply: `INSERT INTO ride_coupon_redemptions (ride_id,offer_id,user_id,title,coupon_code,discount_amount,payable_amount)
    VALUES ($1,$2,$3,$4,$5,$6,$7) ON CONFLICT (ride_id) DO UPDATE SET
      offer_id=EXCLUDED.offer_id,user_id=EXCLUDED.user_id,title=EXCLUDED.title,
      coupon_code=EXCLUDED.coupon_code,discount_amount=EXCLUDED.discount_amount,payable_amount=EXCLUDED.payable_amount,
      created_at=clock_timestamp()`,
  remove: 'DELETE FROM ride_coupon_redemptions WHERE ride_id=$1',
  refreshAmount: `UPDATE payments p SET amount=$2,updated_at=clock_timestamp()
    WHERE p.ride_id=$1 AND p.status='PENDING' AND p.collection_method IS NULL`,
};

export const ridePayable = `COALESCE((SELECT payable_amount FROM ride_coupon_redemptions WHERE ride_id=r.id),r.final_fare)`;
