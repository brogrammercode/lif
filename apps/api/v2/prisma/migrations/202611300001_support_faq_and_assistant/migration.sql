ALTER TABLE "support_tickets" ADD COLUMN "routing" TEXT NOT NULL DEFAULT 'AGENT_QUEUE',
  ADD COLUMN "category" TEXT NOT NULL DEFAULT 'GENERAL',
  ADD COLUMN "assigned_agent_id" TEXT,
  ADD COLUMN "version" INTEGER NOT NULL DEFAULT 1;
ALTER TABLE "support_tickets" ADD CONSTRAINT "support_tickets_assigned_agent_id_fkey"
  FOREIGN KEY ("assigned_agent_id") REFERENCES "users"("id") ON DELETE SET NULL ON UPDATE CASCADE;
CREATE INDEX "support_tickets_routing_updated_at_id_idx" ON "support_tickets"("routing", "updated_at", "id");

ALTER TABLE "support_messages" ADD COLUMN "sender_kind" TEXT NOT NULL DEFAULT 'USER',
  ADD COLUMN "visibility" TEXT NOT NULL DEFAULT 'PUBLIC', ADD COLUMN "client_message_key" TEXT;
CREATE UNIQUE INDEX "support_messages_ticket_id_client_message_key_key"
  ON "support_messages"("ticket_id", "client_message_key");

CREATE TABLE "support_articles" (
  "id" TEXT PRIMARY KEY, "locale" TEXT NOT NULL, "category" TEXT NOT NULL,
  "question" TEXT NOT NULL, "normalized_question" TEXT NOT NULL, "answer" TEXT NOT NULL,
  "state" TEXT NOT NULL DEFAULT 'DRAFT', "revision" INTEGER NOT NULL DEFAULT 1,
  "source_message_id" TEXT, "editor_id" TEXT NOT NULL,
  "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP, "updated_at" TIMESTAMPTZ(3) NOT NULL,
  CONSTRAINT "support_articles_source_message_id_fkey" FOREIGN KEY ("source_message_id")
    REFERENCES "support_messages"("id") ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT "support_articles_editor_id_fkey" FOREIGN KEY ("editor_id")
    REFERENCES "users"("id") ON DELETE RESTRICT ON UPDATE CASCADE
);
CREATE UNIQUE INDEX "support_articles_locale_normalized_question_key"
  ON "support_articles"("locale", "normalized_question");
CREATE UNIQUE INDEX "support_articles_source_message_id_key" ON "support_articles"("source_message_id");
CREATE INDEX "support_articles_state_locale_idx" ON "support_articles"("state", "locale");

CREATE TABLE "support_ai_jobs" (
  "id" TEXT PRIMARY KEY, "ticket_id" TEXT NOT NULL, "trigger_message_id" TEXT NOT NULL,
  "state" TEXT NOT NULL DEFAULT 'PENDING', "attempts" INTEGER NOT NULL DEFAULT 0,
  "lease_token" TEXT, "lease_until" TIMESTAMPTZ(3), "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "support_ai_jobs_ticket_id_fkey" FOREIGN KEY ("ticket_id") REFERENCES "support_tickets"("id") ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT "support_ai_jobs_trigger_message_id_fkey" FOREIGN KEY ("trigger_message_id") REFERENCES "support_messages"("id") ON DELETE CASCADE ON UPDATE CASCADE
);
CREATE UNIQUE INDEX "support_ai_jobs_trigger_message_id_key" ON "support_ai_jobs"("trigger_message_id");
CREATE INDEX "support_ai_jobs_state_lease_until_idx" ON "support_ai_jobs"("state", "lease_until");

CREATE TABLE "support_ai_usage" ("day" DATE PRIMARY KEY, "calls" INTEGER NOT NULL DEFAULT 0);

