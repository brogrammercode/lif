ALTER TABLE promotional_offers ADD COLUMN coupon_code TEXT;

-- Give existing coupon campaigns deterministic codes before requiring one.
UPDATE promotional_offers
SET coupon_code = 'PROMO-' || upper(substr(md5(id), 1, 12))
WHERE kind = 'COUPON';

ALTER TABLE promotional_offers DROP CONSTRAINT promotional_offers_kind_check;
ALTER TABLE promotional_offers
  ADD CONSTRAINT promotional_offers_kind_check CHECK (
    kind IN ('BANNER','COUPON') AND
    (kind = 'BANNER' OR (
      coupon_role IS NOT NULL AND coupon_role IN ('RIDER','DRIVER','BOTH') AND
      coupon_code IS NOT NULL AND coupon_code ~ '^[A-Z0-9][A-Z0-9_-]{2,31}$' AND
      discount_mode IS NOT NULL AND discount_mode IN ('PERCENT','FIXED') AND
      discount_value IS NOT NULL AND discount_value > 0 AND
      (discount_mode <> 'PERCENT' OR discount_value <= 100) AND
      expires_at IS NOT NULL AND
      (redemption_limit IS NULL OR redemption_limit > 0) AND
      (account_limit IS NULL OR account_limit > 0)
    ))
  );

CREATE UNIQUE INDEX promotional_offers_coupon_code_key
  ON promotional_offers (coupon_code);

ALTER TABLE ride_coupon_redemptions ADD COLUMN coupon_code TEXT;
UPDATE ride_coupon_redemptions r
SET coupon_code = o.coupon_code
FROM promotional_offers o
WHERE o.id = r.offer_id;
ALTER TABLE ride_coupon_redemptions ALTER COLUMN coupon_code SET NOT NULL;
