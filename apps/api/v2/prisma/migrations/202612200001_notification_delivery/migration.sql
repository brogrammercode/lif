BEGIN;

CREATE TABLE notification_deliveries (
  notification_id text NOT NULL REFERENCES notifications(id) ON DELETE CASCADE,
  device_id text NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  attempts integer NOT NULL DEFAULT 0,
  available_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  completed_at timestamptz,
  outcome text,
  PRIMARY KEY (notification_id, device_id)
);
CREATE INDEX notification_deliveries_ready_idx
  ON notification_deliveries (available_at, notification_id, device_id)
  WHERE completed_at IS NULL;
CREATE INDEX notification_deliveries_expiry_idx ON notification_deliveries (expires_at);

CREATE FUNCTION queue_notification_delivery() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  expiry timestamptz;
BEGIN
  IF NEW.channel::text NOT IN ('IN_APP', 'PUSH') OR NEW.type::text = 'PROMOTION' THEN
    RETURN NEW;
  END IF;
  expiry := COALESCE((NEW.data->>'push_expires_at')::timestamptz, now() + interval '24 hours');
  INSERT INTO notification_deliveries (notification_id, device_id, expires_at)
  SELECT NEW.id, d.id, expiry FROM devices d
  WHERE d.user_id = NEW.user_id AND d.revoked_at IS NULL
    AND d.last_seen_at >= now() - interval '30 days'
    AND d.platform IN ('android','ios')
  ON CONFLICT DO NOTHING;
  RETURN NEW;
END;
$$;

CREATE TRIGGER notifications_queue_delivery
AFTER INSERT ON notifications FOR EACH ROW EXECUTE FUNCTION queue_notification_delivery();

CREATE FUNCTION emit_app_notification(
  recipient text, event text, kind "NotificationType",
  title_text text, body_text text, context jsonb, push_expiry timestamptz DEFAULT NULL
) RETURNS void LANGUAGE sql AS $$
  INSERT INTO notifications (user_id,type,title,body,data,updated_at)
  SELECT recipient, kind, title_text, body_text,
    COALESCE(context, '{}'::jsonb) || jsonb_strip_nulls(
      jsonb_build_object('event',event,'push_expires_at',push_expiry)), clock_timestamp()
  WHERE recipient IS NOT NULL;
$$;

CREATE FUNCTION announce_ride_status() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  driver_user text;
  context jsonb := jsonb_build_object('ride_id', NEW.id);
BEGIN
  IF OLD.driver_id IS NOT NULL AND NEW.driver_id IS DISTINCT FROM OLD.driver_id
    AND NEW.status <> 'CANCELLED' THEN
    SELECT user_id INTO driver_user FROM driver_profiles WHERE id=OLD.driver_id;
    PERFORM emit_app_notification(driver_user,'RIDE_CANCELLED','RIDE_UPDATE','Ride assignment removed',
      'This ride is no longer assigned to you.',context);
  END IF;
  IF NEW.status IS NOT DISTINCT FROM OLD.status THEN RETURN NEW; END IF;
  IF NEW.status IN ('DRIVER_ASSIGNED','CANCELLED') THEN
    SELECT user_id INTO driver_user FROM driver_profiles WHERE id = COALESCE(NEW.driver_id, OLD.driver_id);
  END IF;
  CASE NEW.status::text
    WHEN 'DRIVER_ASSIGNED' THEN
      PERFORM emit_app_notification(NEW.rider_id,'RIDER_DRIVER_FOUND','RIDE_UPDATE','Driver found',
        'Open your ride to see the driver and pickup details.',context, now() + interval '5 minutes');
      PERFORM emit_app_notification(driver_user,'DRIVER_RIDE_GRANTED','RIDE_UPDATE','Ride assigned',
        'Open your ride to see the pickup details.',context, now() + interval '5 minutes');
    WHEN 'DRIVER_WAITING' THEN
      IF NEW.arrived_at IS DISTINCT FROM OLD.arrived_at THEN
        PERFORM emit_app_notification(NEW.rider_id,'RIDER_DRIVER_ARRIVED','RIDE_UPDATE','Your driver has arrived',
          'Your driver is at pickup. Confirm the ride and share the trip code when ready.',context, now() + interval '5 minutes');
      END IF;
    WHEN 'IN_PROGRESS' THEN
      PERFORM emit_app_notification(NEW.rider_id,'RIDER_RIDE_STARTED','RIDE_UPDATE','Ride started',
        'Your ride is now in progress.',context, now() + interval '5 minutes');
    WHEN 'COMPLETED' THEN
      PERFORM emit_app_notification(NEW.rider_id,'RIDE_COMPLETED','RIDE_UPDATE','Ride completed',
        'Choose an available method to pay the displayed fare.',context);
    WHEN 'NO_DRIVER_FOUND' THEN
      PERFORM emit_app_notification(NEW.rider_id,'RIDE_NO_DRIVER','RIDE_UPDATE','No driver available',
        'No driver accepted this request. You have not been charged.',context);
    WHEN 'CANCELLED' THEN
      PERFORM emit_app_notification(NEW.rider_id,'RIDE_CANCELLED','RIDE_UPDATE','Ride cancelled',
        'Open your ride to see the cancellation details.',context);
      PERFORM emit_app_notification(driver_user,'RIDE_CANCELLED','RIDE_UPDATE','Ride cancelled',
        'Open your ride to see the cancellation details.',context);
    ELSE NULL;
  END CASE;
  RETURN NEW;
END;
$$;

CREATE TRIGGER rides_announce_status
AFTER UPDATE OF status ON rides FOR EACH ROW EXECUTE FUNCTION announce_ride_status();

CREATE FUNCTION announce_ride_offer() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  driver_user text;
BEGIN
  IF NEW.status <> 'SENT' THEN RETURN NEW; END IF;
  IF TG_OP='UPDATE' AND OLD.sent_at IS NOT DISTINCT FROM NEW.sent_at THEN RETURN NEW; END IF;
  SELECT user_id INTO driver_user FROM driver_profiles WHERE id = NEW.driver_id;
  PERFORM emit_app_notification(driver_user,'DRIVER_RIDE_REQUEST','RIDE_UPDATE','New ride request',
    'Open 1More to respond to the ride request.',
    jsonb_build_object('ride_id', NEW.ride_id, 'offer_id', NEW.id), NEW.expires_at);
  RETURN NEW;
END;
$$;

CREATE TRIGGER ride_offers_announce
AFTER INSERT OR UPDATE OF sent_at ON ride_offers FOR EACH ROW EXECUTE FUNCTION announce_ride_offer();

CREATE FUNCTION announce_ride_payment() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  rider_user text;
  driver_user text;
  context jsonb := jsonb_build_object('ride_id', NEW.ride_id);
BEGIN
  IF TG_OP='UPDATE' AND NEW.status IS NOT DISTINCT FROM OLD.status THEN RETURN NEW; END IF;
  IF NEW.status NOT IN ('CAPTURED','FAILED','REFUNDED','PARTIALLY_REFUNDED') THEN RETURN NEW; END IF;
  SELECT r.rider_id,d.user_id INTO rider_user,driver_user FROM rides r
    LEFT JOIN driver_profiles d ON d.id=r.driver_id WHERE r.id=NEW.ride_id;
  CASE NEW.status::text
    WHEN 'CAPTURED' THEN
      PERFORM emit_app_notification(rider_user,'RIDE_PAYMENT_DONE','PAYMENT_UPDATE','Payment complete',
        'Open your ride to see payment details.',context);
      PERFORM emit_app_notification(driver_user,'RIDE_PAYMENT_DONE','PAYMENT_UPDATE','Payment complete',
        'Open your ride to see payment details.',context);
    WHEN 'FAILED' THEN
      PERFORM emit_app_notification(rider_user,'RIDE_PAYMENT_FAILED','PAYMENT_UPDATE','Ride payment failed',
        'Open your ride to check available payment options.',context);
    ELSE
      PERFORM emit_app_notification(rider_user,'RIDE_PAYMENT_REFUNDED','PAYMENT_UPDATE','Ride payment refunded',
        'Open your ride to see refund details.',context);
  END CASE;
  RETURN NEW;
END;
$$;

CREATE TRIGGER payments_announce_status
AFTER INSERT OR UPDATE OF status ON payments FOR EACH ROW EXECUTE FUNCTION announce_ride_payment();

CREATE FUNCTION announce_topup_status() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  recipient text;
  title_text text;
BEGIN
  IF NEW.status IS NOT DISTINCT FROM OLD.status THEN RETURN NEW; END IF;
  title_text := CASE NEW.status::text
    WHEN 'CAPTURED' THEN 'Money added to wallet'
    WHEN 'FAILED' THEN 'Wallet top-up failed'
    WHEN 'CANCELLED' THEN 'Wallet top-up cancelled'
    WHEN 'REFUNDED' THEN 'Wallet top-up refunded'
    WHEN 'REVIEW_REQUIRED' THEN 'Wallet top-up under review'
    ELSE NULL END;
  IF title_text IS NULL THEN RETURN NEW; END IF;
  SELECT user_id INTO recipient FROM wallets WHERE id=NEW.wallet_id;
  PERFORM emit_app_notification(recipient,'WALLET_TOPUP_' || NEW.status::text,'PAYMENT_UPDATE',title_text,
    'Open your wallet to view this transaction.', jsonb_build_object('topup_id',NEW.id));
  RETURN NEW;
END;
$$;

CREATE TRIGGER wallet_topups_announce_status
AFTER UPDATE OF status ON wallet_topups FOR EACH ROW EXECUTE FUNCTION announce_topup_status();

CREATE FUNCTION announce_profile_completion() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.status = 'ACTIVE' AND NOT (OLD.first_name IS NOT NULL AND OLD.phone_e164 IS NOT NULL)
    AND NEW.first_name IS NOT NULL AND NEW.phone_e164 IS NOT NULL THEN
    PERFORM emit_app_notification(NEW.id,'PROFILE_CONTACT_COMPLETED','ACCOUNT','Profile details saved',
      'Your name and phone number have been added to your profile.', NULL);
  END IF;
  RETURN NEW;
END;
$$;

CREATE TRIGGER users_announce_profile_completion
AFTER UPDATE OF first_name, phone_e164 ON users FOR EACH ROW EXECUTE FUNCTION announce_profile_completion();

CREATE FUNCTION announce_vehicle_verification() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  recipient text;
  title_text text;
BEGIN
  IF NEW.status IS NOT DISTINCT FROM OLD.status THEN RETURN NEW; END IF;
  title_text := CASE
    WHEN NEW.status = 'ACTIVE' AND OLD.status = 'UNDER_REVIEW' THEN 'Vehicle verified'
    WHEN NEW.status = 'REJECTED' THEN 'Vehicle verification needs attention'
    ELSE NULL END;
  IF title_text IS NULL THEN RETURN NEW; END IF;
  SELECT user_id INTO recipient FROM driver_profiles WHERE id=NEW.driver_id;
  PERFORM emit_app_notification(recipient,'VEHICLE_' || NEW.status::text,'ACCOUNT',title_text,
    'Open My Vehicles to view the result.',jsonb_build_object('vehicle_id',NEW.id));
  RETURN NEW;
END;
$$;

CREATE TRIGGER vehicles_announce_verification
AFTER UPDATE OF status ON vehicles FOR EACH ROW EXECUTE FUNCTION announce_vehicle_verification();

CREATE FUNCTION announce_payout_status() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  recipient text;
  title_text text;
BEGIN
  IF NEW.status IS NOT DISTINCT FROM OLD.status THEN RETURN NEW; END IF;
  title_text := CASE NEW.status::text
    WHEN 'PAID' THEN 'Payout sent'
    WHEN 'PARTIALLY_PAID' THEN 'Part of your payout was sent'
    WHEN 'FAILED' THEN 'Payout failed'
    WHEN 'REVERSED' THEN 'Payout reversed'
    WHEN 'REVIEW_REQUIRED' THEN 'Payout under review'
    ELSE NULL END;
  IF title_text IS NULL THEN RETURN NEW; END IF;
  SELECT user_id INTO recipient FROM wallets WHERE id=NEW.wallet_id;
  PERFORM emit_app_notification(recipient,'PAYOUT_' || NEW.status::text,'PAYMENT_UPDATE',title_text,
    'Open your wallet to see the payout details.',jsonb_build_object('payout_id',NEW.id));
  RETURN NEW;
END;
$$;

CREATE TRIGGER driver_payouts_announce_status
AFTER UPDATE OF status ON driver_payouts FOR EACH ROW EXECUTE FUNCTION announce_payout_status();

CREATE FUNCTION announce_wallet_adjustment() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  recipient text;
BEGIN
  IF NEW.kind <> 'ADJUSTMENT' THEN RETURN NEW; END IF;
  SELECT user_id INTO recipient FROM wallets WHERE id=NEW.wallet_id;
  PERFORM emit_app_notification(recipient,'WALLET_ADJUSTED','PAYMENT_UPDATE','Wallet adjusted',
    'Open your wallet to see the balance adjustment.',jsonb_build_object('wallet_entry_id',NEW.id));
  RETURN NEW;
END;
$$;

CREATE TRIGGER wallet_entries_announce_adjustment
AFTER INSERT ON wallet_entries FOR EACH ROW EXECUTE FUNCTION announce_wallet_adjustment();

COMMIT;
