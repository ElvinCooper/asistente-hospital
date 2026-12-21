CREATE TABLE IF NOT EXISTS demo_hospital.whatsapp_receipts (
 fingerprint text PRIMARY KEY CHECK(fingerprint ~ '^[a-f0-9]{64}$'),
 received_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE demo_hospital.whatsapp_receipts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON demo_hospital.whatsapp_receipts FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS whatsapp_receipts_received_at_idx ON demo_hospital.whatsapp_receipts(received_at);
