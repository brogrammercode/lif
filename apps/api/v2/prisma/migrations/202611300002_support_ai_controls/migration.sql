CREATE TABLE support_ai_settings (
  id TEXT PRIMARY KEY DEFAULT 'default' CHECK (id = 'default'),
  enabled BOOLEAN NOT NULL DEFAULT true,
  model_id TEXT NOT NULL DEFAULT '@cf/google/gemma-4-26b-a4b-it',
  daily_limit INTEGER NOT NULL DEFAULT 20 CHECK (daily_limit BETWEEN 1 AND 50),
  minute_limit INTEGER NOT NULL DEFAULT 5 CHECK (minute_limit BETWEEN 1 AND 20),
  version INTEGER NOT NULL DEFAULT 1,
  updated_at TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO support_ai_settings DEFAULT VALUES;

CREATE TABLE support_ai_calls (
  id TEXT PRIMARY KEY,
  model_id TEXT NOT NULL,
  outcome TEXT NOT NULL DEFAULT 'PENDING',
  input_tokens INTEGER,
  output_tokens INTEGER,
  estimated_neurons DOUBLE PRECISION,
  duration_ms INTEGER,
  created_at TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX support_ai_calls_created_at_idx ON support_ai_calls(created_at);

ALTER TABLE support_ai_jobs ADD COLUMN resolution TEXT;
CREATE INDEX support_ai_jobs_created_at_idx ON support_ai_jobs(created_at);
