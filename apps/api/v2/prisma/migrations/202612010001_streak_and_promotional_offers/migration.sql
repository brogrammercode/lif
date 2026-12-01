CREATE INDEX "rides_status_completed_at_idx" ON "rides" ("status", "completed_at");
CREATE INDEX "rides_rider_id_status_completed_at_idx" ON "rides" ("rider_id", "status", "completed_at");
CREATE INDEX "rides_driver_id_status_completed_at_idx" ON "rides" ("driver_id", "status", "completed_at");

CREATE TABLE "promotional_offers" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "title" TEXT NOT NULL,
    "enabled" BOOLEAN NOT NULL DEFAULT false,
    "audience_type" TEXT NOT NULL DEFAULT 'ALL',
    "selected_user_ids" TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    "blacklisted_user_ids" TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    "is_location_based" BOOLEAN NOT NULL DEFAULT false,
    "locations" JSONB NOT NULL DEFAULT '[]',
    "images" TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    "route" TEXT NOT NULL,
    "revision" INTEGER NOT NULL DEFAULT 1,
    "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMPTZ(3) NOT NULL,
    CONSTRAINT "promotional_offers_audience_check" CHECK ("audience_type" IN ('ALL', 'SELECTED')),
    CONSTRAINT "promotional_offers_locations_check" CHECK (
      jsonb_typeof("locations") = 'array' AND (NOT "is_location_based" OR jsonb_array_length("locations") > 0)
    ),
    CONSTRAINT "promotional_offers_enabled_check" CHECK (
      NOT "enabled" OR (cardinality("images") > 0 AND
      ("audience_type" = 'ALL' OR cardinality("selected_user_ids") > 0))
    )
);

CREATE INDEX "promotional_offers_enabled_updated_at_id_idx" ON "promotional_offers" ("enabled", "updated_at", "id");
