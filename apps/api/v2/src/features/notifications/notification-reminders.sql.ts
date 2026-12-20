export const notificationReminders = `WITH document_candidates AS (
  SELECT d.user_id, doc.id || ':' || EXTRACT(EPOCH FROM doc.expires_at)::text ||
    CASE WHEN doc.expires_at<=now() THEN ':expired' ELSE ':renew' END AS reference,
    CASE WHEN doc.expires_at<=now() THEN 'Driver document expired' ELSE 'Driver document expires soon' END AS title
  FROM driver_documents doc JOIN driver_profiles d ON d.id=doc.driver_id
  JOIN users u ON u.id=d.user_id AND u.status='ACTIVE' AND u.deleted_at IS NULL
  WHERE doc.status IN ('VERIFIED','EXPIRED') AND (doc.status='VERIFIED' OR doc.expires_at<=now()) AND doc.expires_at BETWEEN now()-interval '1 day' AND now()+interval '7 days'
), pending_documents AS (
  SELECT c.* FROM document_candidates c WHERE NOT EXISTS (
    SELECT FROM notifications n WHERE n.data ? 'reminder_ref' AND n.data->>'event'='DOCUMENT_EXPIRY'
      AND n.data->>'reminder_ref'=c.reference
  ) ORDER BY c.reference LIMIT 100
), rating_candidates AS (
  SELECT r.rider_id AS user_id,r.id FROM rides r
  JOIN users u ON u.id=r.rider_id AND u.status='ACTIVE' AND u.deleted_at IS NULL
  JOIN payments p ON p.ride_id=r.id AND p.status='CAPTURED'
  WHERE r.status='COMPLETED' AND r.completed_at BETWEEN now()-interval '3 days' AND now()-interval '1 day'
    AND NOT EXISTS(SELECT FROM reviews v WHERE v.ride_id=r.id AND v.reviewer_id=r.rider_id)
    AND NOT EXISTS(SELECT FROM notifications n WHERE n.data ? 'reminder_ref' AND n.data->>'event'='RATING_REMINDER'
      AND n.data->>'reminder_ref'=r.id)
  ORDER BY r.completed_at,r.id LIMIT 100
)
SELECT emit_app_notification(user_id,'DOCUMENT_EXPIRY','ACCOUNT',title,
  'Open your driver documents to review renewal options.',jsonb_build_object('reminder_ref',reference))
FROM pending_documents
UNION ALL
SELECT emit_app_notification(user_id,'RATING_REMINDER','RIDE_UPDATE','Rate your recent ride',
  'You can add a rating from your ride history.',jsonb_build_object('reminder_ref',id,'ride_id',id))
FROM rating_candidates`;
