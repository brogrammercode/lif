export const pointSql = (longitude: string, latitude: string) =>
  `ST_SetSRID(ST_MakePoint(${longitude}::float8,${latitude}::float8),4326)`;

const published =
  'FROM catalogue_release_places p JOIN catalogue_cities c ON c.active_release_id=p.release_id AND c.id=p.city_id';
const available =
  'NOT EXISTS (SELECT 1 FROM catalogue_suppressions x WHERE x.place_id=p.place_id)';

// Keep the GiST bounding-box filter explicit for correlated city lookups.
const coversPoint = (boundary: string, longitude: string, latitude: string) => {
  const point = pointSql(longitude, latitude);
  return `${boundary} && ${point} AND _ST_Covers(${boundary},${point})`;
};

export const cityAt = `SELECT id,slug,name,active_release_id AS release_id,publication_version
  FROM catalogue_cities WHERE active_release_id IS NOT NULL
    AND ${coversPoint('boundary', '$2', '$1')}
  ORDER BY ST_Area(boundary),id LIMIT 1`;

const publicFields = `p.place_id AS id,p.city_id,p.release_id,
  p.data - 'source' - 'meeting_points' - 'external_id' ||
    jsonb_build_object('attribution',p.data->'source'->>'attribution') AS place`;
const verifiedPickup =
  "EXISTS (SELECT 1 FROM jsonb_array_elements(p.data->'meeting_points') m WHERE (m->>'verified')::boolean) AS verified_pickup";

export const searchPublishedLocations = `SELECT ${publicFields}, ${verifiedPickup}
  ${published} WHERE ${available}
  AND (p.search_name LIKE $1 ESCAPE '!' OR (length($2)>=4 AND $2 <% p.search_name)
    OR (p.search_name LIKE ANY($6::text[]) AND NOT EXISTS (
      SELECT 1 FROM unnest($6::text[]) AS terms(pattern)
      WHERE (p.search_name || ' ' || lower(c.name)) NOT LIKE terms.pattern
    )))
  ORDER BY CASE WHEN lower(p.data->>'name')=$2 THEN 0
                WHEN p.search_name LIKE $1 ESCAPE '!' THEN 1 ELSE 2 END,
    word_similarity($2,p.search_name) DESC,
    p.geom <-> ${pointSql('$4', '$3')} NULLS LAST,p.place_id
  LIMIT $5`;

export const searchPublished = `SELECT ${publicFields}, ${verifiedPickup}
  ${published} WHERE p.city_id=COALESCE($1::text,(
    SELECT city.id FROM catalogue_cities city WHERE city.active_release_id IS NOT NULL
      AND ${coversPoint('city.boundary', '$4', '$3')}
    ORDER BY ST_Area(city.boundary),city.id LIMIT 1
  )) AND ${available}
  AND (p.search_name LIKE $2 ESCAPE '!' OR (length($5)>=4 AND $5 <% p.search_name))
  ORDER BY CASE WHEN lower(p.data->>'name')=$5 THEN 0
                WHEN p.search_name LIKE $2 ESCAPE '!' THEN 1 ELSE 2 END,
    word_similarity($5,p.search_name) DESC, p.geom <-> ${pointSql('$4', '$3')},p.place_id
  LIMIT $6`;

export const viewportPublished = `SELECT p.place_id AS id,p.city_id,p.release_id,
  p.data->>'name' AS name,p.data->>'category' AS category,
  p.data->>'marker_icon_url' AS marker_icon_url,
  p.data->'source'->>'attribution' AS attribution,
  ST_X(p.geom) AS longitude,ST_Y(p.geom) AS latitude
  ${published} WHERE (
    ($1::float8 < $3::float8 AND p.geom && ST_MakeEnvelope($1,$2,$3,$4,4326)) OR
    ($1 > $3 AND (p.geom && ST_MakeEnvelope($1,$2,180,$4,4326)
      OR p.geom && ST_MakeEnvelope(-180,$2,$3,$4,4326)))
  ) AND (p.data->>'marker_icon_url' IS NOT NULL OR (p.data->>'min_zoom')::integer <= $5)
  AND ${available}
  ORDER BY (p.data->>'marker_icon_url' IS NOT NULL) DESC,
    (p.data->>'priority')::integer DESC,p.place_id LIMIT 300`;

export const detailPublished = `SELECT ${publicFields},
  COALESCE((SELECT jsonb_agg(m - 'evidence' ORDER BY n)
    FROM jsonb_array_elements(p.data->'meeting_points') WITH ORDINALITY AS points(m,n)
    WHERE (m->>'verified')::boolean), '[]'::jsonb) AS meeting_points
  ${published} WHERE p.place_id=$1 AND ${available}`;

export const lockCity =
  'SELECT id,version,publication_version,active_release_id FROM catalogue_cities WHERE id=$1 FOR UPDATE';
export const stagePlace = `INSERT INTO catalogue_places(city_id,data,geom,search_name)
  VALUES ($1,$2::jsonb,${pointSql('$3', '$4')},$5) RETURNING id,version`;
export const applyEdit = `UPDATE catalogue_places SET data=$3::jsonb,
  geom=${pointSql('$4', '$5')},search_name=$6,version=version+1,approved=false
  WHERE id=$1 AND city_id=$2 AND version=$7 RETURNING id,version`;
