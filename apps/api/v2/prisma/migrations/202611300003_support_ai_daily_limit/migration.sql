ALTER TABLE support_ai_settings
  DROP CONSTRAINT support_ai_settings_daily_limit_check,
  ADD CONSTRAINT support_ai_settings_daily_limit_check CHECK (daily_limit >= 1);
