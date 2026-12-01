const projection = `id,title,enabled,revision,route,images,locations,
  audience_type AS "audienceType", selected_user_ids AS "selectedUserIds",
  blacklisted_user_ids AS "blacklistedUserIds", is_location_based AS "isLocationBased",
  kind,CASE WHEN kind='COUPON' THEN jsonb_build_object(
    'code',coupon_code,'role',coupon_role,'mode',discount_mode,'value',discount_value,'expiresAt',expires_at,
    'limit',redemption_limit,'accountLimit',account_limit
  ) END AS coupon,created_at,updated_at`;

export const promotionalOfferSql = {
  list: `WITH selected AS (
    SELECT ${projection} FROM promotional_offers WHERE kind=$3
    ORDER BY updated_at DESC,id DESC LIMIT $1 OFFSET $2
  )
  SELECT (SELECT count(*)::int FROM promotional_offers WHERE kind=$3) AS total,
    COALESCE((SELECT jsonb_agg(s ORDER BY s.updated_at DESC,s.id DESC) FROM selected s),'[]') AS rows`,
  lock: `SELECT ${projection} FROM promotional_offers WHERE id=$1 FOR UPDATE`,
  audience: 'SELECT id FROM users WHERE id=ANY($1::text[])',
  accounts: `SELECT u.id,u.first_name,u.last_name,u.email,u.avatar_url,u.role,u.status,u.phone_e164
    FROM promotional_offers o JOIN users u ON u.id=ANY(o.selected_user_ids || o.blacklisted_user_ids)
    WHERE o.id=$1 ORDER BY u.first_name NULLS LAST,u.id`,
  insert: `INSERT INTO promotional_offers (
    id,title,enabled,audience_type,selected_user_ids,blacklisted_user_ids,is_location_based,
    locations,images,route,updated_at,kind,coupon_role,coupon_code,discount_mode,discount_value,expires_at,redemption_limit,account_limit
  ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,clock_timestamp(),
    $11,$12,$13,$14,$15,$16,$17,$18) RETURNING ${projection}`,
  update: `UPDATE promotional_offers SET title=$2,enabled=$3,audience_type=$4,selected_user_ids=$5,
    blacklisted_user_ids=$6,is_location_based=$7,locations=$8,images=$9,route=$10,
    kind=$11,coupon_role=$12,coupon_code=$13,discount_mode=$14,discount_value=$15,expires_at=$16,
    redemption_limit=$17,account_limit=$18,
    revision=revision+1,updated_at=clock_timestamp() WHERE id=$1 RETURNING ${projection}`,
  appendImage: `UPDATE promotional_offers SET images=array_append(images,$2),revision=revision+1,
    updated_at=clock_timestamp() WHERE id=$1 RETURNING ${projection}`,
};
