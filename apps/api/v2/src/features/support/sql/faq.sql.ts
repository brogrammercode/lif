const fields = 'id,locale,category,question,answer';
const adminFields = fields + ',state,revision,source_message_id,updated_at';

export const faqSql = {
  published: `SELECT ${fields} FROM support_articles
    WHERE state='PUBLISHED' AND locale=$1 AND
    ($2::text='' OR question ILIKE '%' || $2 || '%' OR category ILIKE '%' || $2 || '%')
    AND (split_part(lower(category),':',1) NOT IN ('rider','driver') OR split_part(lower(category),':',1)=
      (SELECT lower(u.role::text) FROM users u WHERE u.id=$4 AND u.status='ACTIVE' AND u.deleted_at IS NULL))
    ORDER BY category,question,id LIMIT 25 OFFSET $3`,
  admin: `SELECT ${adminFields} FROM support_articles
    WHERE locale=$1 AND ($2::text='' OR question ILIKE '%' || $2 || '%')
    ORDER BY updated_at DESC,id DESC LIMIT 25 OFFSET $3`,
  exact: `SELECT ${fields} FROM support_articles
    WHERE state='PUBLISHED' AND locale=$1 AND normalized_question=$2
      AND (split_part(lower(category),':',1) NOT IN ('rider','driver') OR split_part(lower(category),':',1)=lower($3)) LIMIT 1`,
  relevant: `SELECT ${fields} FROM support_articles WHERE state='PUBLISHED' AND locale=$1
    AND (split_part(lower(category),':',1) NOT IN ('rider','driver') OR split_part(lower(category),':',1)=lower($3))
    AND to_tsvector('simple',question || ' ' || category) @@ websearch_to_tsquery('simple',$2)
    ORDER BY ts_rank(to_tsvector('simple',question || ' ' || category),websearch_to_tsquery('simple',$2)) DESC,id LIMIT 3`,
  source: `SELECT m.id FROM support_messages m JOIN support_tickets t ON t.id=m.ticket_id
    WHERE m.id=$1 AND m.sender_kind='ASSISTANT' AND m.visibility='PUBLIC' AND t.category='INFORMATION'
      AND m.answer_payload IS NULL`,
  create: `INSERT INTO support_articles (id,locale,category,question,normalized_question,answer,source_message_id,editor_id,updated_at)
    VALUES ($1,$2,$3,$4,$5,$6,$7,$8,clock_timestamp())
    ON CONFLICT DO NOTHING RETURNING ${adminFields}`,
  archive: `UPDATE support_articles SET state='ARCHIVED',editor_id=$3,revision=revision+1,updated_at=clock_timestamp()
    WHERE id=$1 AND revision=$2 AND state='PUBLISHED' RETURNING ${adminFields}`,
  edit: `UPDATE support_articles SET locale=$3,category=$4,question=$5,normalized_question=$6,answer=$7,
    state=CASE WHEN $8='PUBLISH' THEN 'PUBLISHED' ELSE 'DRAFT' END,editor_id=$9,revision=revision+1,updated_at=clock_timestamp()
    WHERE id=$1 AND revision=$2 RETURNING ${adminFields}`,
};
