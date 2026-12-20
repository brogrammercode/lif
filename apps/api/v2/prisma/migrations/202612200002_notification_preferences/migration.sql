BEGIN;
CREATE TABLE notification_preferences (
  user_id text PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  promotions boolean NOT NULL DEFAULT false,
  quiet_hours boolean NOT NULL DEFAULT false
);

CREATE TABLE notification_campaign_receipts (
  user_id text NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  offer_id text NOT NULL REFERENCES promotional_offers(id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, offer_id)
);
CREATE INDEX notification_campaign_receipts_limit_idx
  ON notification_campaign_receipts(user_id, created_at DESC);

CREATE OR REPLACE FUNCTION queue_notification_delivery() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  expiry timestamptz;
BEGIN
  IF NEW.channel::text NOT IN ('IN_APP', 'PUSH') THEN RETURN NEW; END IF;
  IF NEW.type::text = 'PROMOTION' AND NOT EXISTS (
    SELECT FROM notification_preferences p WHERE p.user_id=NEW.user_id AND p.promotions
  ) THEN RETURN NEW; END IF;
  expiry := COALESCE((NEW.data->>'push_expires_at')::timestamptz, now() + interval '24 hours');
  INSERT INTO notification_deliveries (notification_id,device_id,expires_at)
  SELECT NEW.id,d.id,expiry FROM devices d
  WHERE d.user_id=NEW.user_id AND d.revoked_at IS NULL
    AND d.last_seen_at>=now()-interval '30 days' AND d.platform IN ('android','ios')
  ON CONFLICT DO NOTHING;
  RETURN NEW;
END;
$$;

CREATE FUNCTION announce_payout_method() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP='UPDATE' AND NEW.status IS NOT DISTINCT FROM OLD.status THEN RETURN NEW; END IF;
  PERFORM emit_app_notification(NEW.driver_id,'PAYOUT_DESTINATION_' || NEW.status::text,
    'ACCOUNT','Payout destination updated','Open your wallet to review your payout settings.',NULL);
  RETURN NEW;
END;
$$;
CREATE TRIGGER payout_method_notice AFTER INSERT OR UPDATE OF status ON driver_payout_methods
FOR EACH ROW EXECUTE FUNCTION announce_payout_method();

CREATE FUNCTION announce_ride_review() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  PERFORM emit_app_notification(NEW.reviewee_id,'RIDE_RATING_RECEIVED','RIDE_UPDATE','New ride feedback',
    'Open your ride history to view the feedback.',jsonb_build_object('ride_id',NEW.ride_id));
  RETURN NEW;
END;
$$;
CREATE TRIGGER ride_review_notice AFTER INSERT ON reviews FOR EACH ROW EXECUTE FUNCTION announce_ride_review();

CREATE FUNCTION announce_coupon_selection() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP='UPDATE' AND (NEW.offer_id,NEW.user_id) IS NOT DISTINCT FROM (OLD.offer_id,OLD.user_id)
    THEN RETURN NEW; END IF;
  PERFORM emit_app_notification(NEW.user_id,'RIDE_COUPON_APPLIED','PAYMENT_UPDATE',
    'Ride coupon applied','Open your ride to view the updated fare.',jsonb_build_object('ride_id',NEW.ride_id));
  RETURN NEW;
END;
$$;
CREATE TRIGGER ride_coupon_notice AFTER INSERT OR UPDATE OF offer_id,user_id ON ride_coupon_redemptions
FOR EACH ROW EXECUTE FUNCTION announce_coupon_selection();

CREATE FUNCTION announce_trip_endpoint_change() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  driver_user text;
BEGIN
  IF NEW.status NOT IN ('DRIVER_ASSIGNED','DRIVER_ARRIVING','DRIVER_WAITING','IN_PROGRESS')
    OR (NEW.pickup_latitude,NEW.pickup_longitude,NEW.dropoff_latitude,NEW.dropoff_longitude)
    IS NOT DISTINCT FROM (OLD.pickup_latitude,OLD.pickup_longitude,OLD.dropoff_latitude,OLD.dropoff_longitude)
    THEN RETURN NEW; END IF;
  SELECT user_id INTO driver_user FROM driver_profiles WHERE id=NEW.driver_id;
  PERFORM emit_app_notification(NEW.rider_id,'RIDE_ROUTE_CHANGED','RIDE_UPDATE',
    'Ride location updated','Open your current ride to view the updated location.',
    jsonb_build_object('ride_id',NEW.id));
  PERFORM emit_app_notification(driver_user,'RIDE_ROUTE_CHANGED','RIDE_UPDATE',
    'Ride location updated','Open your current ride to view the updated location.',
    jsonb_build_object('ride_id',NEW.id));
  RETURN NEW;
END;
$$;
CREATE TRIGGER ride_endpoint_notice AFTER UPDATE OF pickup_latitude,pickup_longitude,dropoff_latitude,dropoff_longitude
ON rides FOR EACH ROW EXECUTE FUNCTION announce_trip_endpoint_change();

CREATE FUNCTION announce_emergency_contact_change() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  owner_id text;
BEGIN
  owner_id := CASE WHEN TG_OP='DELETE' THEN OLD.user_id ELSE NEW.user_id END;
  IF EXISTS (SELECT FROM users WHERE id=owner_id AND deleted_at IS NULL) THEN
    PERFORM emit_app_notification(owner_id,'SAFETY_CONTACT_CHANGED','SAFETY','Emergency contacts updated',
      'Open your account to review your emergency contacts.',NULL);
  END IF;
  RETURN NULL;
END;
$$;
CREATE TRIGGER emergency_contact_notice AFTER INSERT OR UPDATE OR DELETE ON emergency_contacts
FOR EACH ROW EXECUTE FUNCTION announce_emergency_contact_change();

CREATE INDEX notifications_reminder_lookup_idx ON notifications
  ((data->>'event'), (data->>'reminder_ref')) WHERE data ? 'reminder_ref';
COMMIT;
