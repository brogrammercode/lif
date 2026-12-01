ALTER TABLE leaderboard_snapshots
  ADD COLUMN period_start DATE,
  ADD COLUMN display_name TEXT,
  ADD COLUMN avatar_url TEXT;

UPDATE leaderboard_snapshots s
SET period_start = CASE s.period
    WHEN 'monthly' THEN date_trunc('month', s.refreshed_at AT TIME ZONE 'Asia/Kolkata')::date
    WHEN 'yearly' THEN date_trunc('year', s.refreshed_at AT TIME ZONE 'Asia/Kolkata')::date
    ELSE DATE '1970-01-01'
  END,
  display_name = COALESCE((SELECT NULLIF(concat_ws(' ',
    NULLIF(split_part(btrim(u.first_name),' ',1),''),
    NULLIF(left(btrim(u.last_name),1),'') || '.'),'')
    FROM users u WHERE u.id=s.user_id),initcap(s.role)),
  avatar_url = (SELECT u.avatar_url FROM users u WHERE u.id=s.user_id AND u.deleted_at IS NULL);

DROP INDEX leaderboard_snapshots_period_role_rank_user_id_idx;
ALTER TABLE leaderboard_snapshots
  ALTER COLUMN period_start SET NOT NULL,
  ALTER COLUMN display_name SET NOT NULL,
  DROP CONSTRAINT leaderboard_snapshots_pkey,
  ADD PRIMARY KEY (period, period_start, role, user_id);
CREATE INDEX leaderboard_snapshot_standings_idx
  ON leaderboard_snapshots (period, period_start, role, rank, user_id);

CREATE TABLE leaderboard_periods (
  period TEXT NOT NULL,
  period_start DATE NOT NULL,
  refreshed_at TIMESTAMPTZ(3) NOT NULL,
  PRIMARY KEY (period, period_start)
);

-- No weekly publication marker yet. The first refresh rebuilds historical periods.
INSERT INTO leaderboard_periods (period,period_start,refreshed_at)
SELECT period,period_start,max(refreshed_at) FROM leaderboard_snapshots
WHERE period IN ('monthly','yearly') GROUP BY period,period_start;
