ALTER TABLE support_tickets
  ADD COLUMN agent_read_at TIMESTAMPTZ(3),
  ADD COLUMN customer_read_at TIMESTAMPTZ(3),
  ADD COLUMN close_requested_by TEXT;

ALTER TABLE support_tickets ADD CONSTRAINT support_close_requested_by_valid
  CHECK (close_requested_by IS NULL OR close_requested_by IN ('USER', 'AGENT'));
