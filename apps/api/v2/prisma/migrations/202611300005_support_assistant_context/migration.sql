ALTER TABLE support_messages
  ADD COLUMN answer_payload JSONB,
  ADD COLUMN agent_name TEXT,
  ADD COLUMN agent_avatar_url TEXT;

ALTER TABLE support_ai_settings
  ADD COLUMN account_context_enabled BOOLEAN NOT NULL DEFAULT TRUE;
