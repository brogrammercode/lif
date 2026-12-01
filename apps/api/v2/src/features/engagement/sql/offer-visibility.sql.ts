export const offerAudience = (
  user: string,
  latitude: string,
  longitude: string,
) => `
  NOT (${user} = ANY(o.blacklisted_user_ids))
  AND (o.audience_type='ALL' OR ${user} = ANY(o.selected_user_ids))
  AND (NOT o.is_location_based OR (${latitude}::float8 IS NOT NULL AND ${longitude}::float8 IS NOT NULL AND EXISTS (
    SELECT 1 FROM jsonb_to_recordset(o.locations) AS l(latitude float8,longitude float8,"radiusKm" float8)
    WHERE 6371.0088 * 2 * asin(sqrt(least(1.0,
      power(sin(radians((l.latitude-${latitude}::float8)/2)),2) +
      cos(radians(l.latitude))*cos(radians(${latitude}::float8))*power(sin(radians((l.longitude-${longitude}::float8)/2)),2)
    ))) <= l."radiusKm"
  )))`;
