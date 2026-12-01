ALTER TABLE "promotional_offers"
  ADD COLUMN "kind" TEXT NOT NULL DEFAULT 'BANNER',
  ADD COLUMN "coupon_role" TEXT,
  ADD COLUMN "discount_mode" TEXT,
  ADD COLUMN "discount_value" DECIMAL(12,2),
  ADD COLUMN "expires_at" TIMESTAMPTZ(3),
  ADD COLUMN "redemption_limit" INTEGER,
  ADD COLUMN "account_limit" INTEGER,
  ADD CONSTRAINT "promotional_offers_kind_check" CHECK (
    kind IN ('BANNER','COUPON') AND
    (kind = 'BANNER' OR (
      coupon_role IS NOT NULL AND coupon_role IN ('RIDER','DRIVER','BOTH') AND
      discount_mode IS NOT NULL AND discount_mode IN ('PERCENT','FIXED') AND
      discount_value IS NOT NULL AND discount_value > 0 AND
      (discount_mode <> 'PERCENT' OR discount_value <= 100) AND
      expires_at IS NOT NULL AND
      (redemption_limit IS NULL OR redemption_limit > 0) AND
      (account_limit IS NULL OR account_limit > 0)
    ))
  );

CREATE INDEX "promotional_offers_kind_enabled_updated_at_id_idx" ON "promotional_offers" ("kind","enabled","updated_at","id");

CREATE TABLE "ride_coupon_redemptions" (
  "ride_id" TEXT PRIMARY KEY REFERENCES "rides"("id") ON DELETE CASCADE ON UPDATE CASCADE,
  "offer_id" TEXT NOT NULL REFERENCES "promotional_offers"("id") ON DELETE RESTRICT ON UPDATE CASCADE,
  "user_id" TEXT NOT NULL,
  "title" TEXT NOT NULL,
  "discount_amount" DECIMAL(12,2) NOT NULL CHECK (discount_amount > 0),
  "payable_amount" DECIMAL(12,2) NOT NULL CHECK (payable_amount >= 1),
  "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX "ride_coupon_redemptions_offer_id_user_id_idx" ON "ride_coupon_redemptions" ("offer_id","user_id");

CREATE TABLE "leaderboard_snapshots" (
  "period" TEXT NOT NULL,
  "role" TEXT NOT NULL,
  "user_id" TEXT NOT NULL,
  "rank" INTEGER,
  "streak" INTEGER NOT NULL,
  "total_rides" INTEGER NOT NULL DEFAULT 0,
  "total_metres" DOUBLE PRECISION NOT NULL DEFAULT 0,
  "refreshed_at" TIMESTAMPTZ(3) NOT NULL,
  PRIMARY KEY ("period","role","user_id")
);
CREATE INDEX "leaderboard_snapshots_period_role_rank_user_id_idx" ON "leaderboard_snapshots" ("period","role","rank","user_id");
