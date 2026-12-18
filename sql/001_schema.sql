CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS demo_hospital;

CREATE TABLE IF NOT EXISTS demo_hospital.knowledge (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  category text NOT NULL CHECK (category IN ('contact','schedule','service','specialty','faq')),
  item_key text NOT NULL UNIQUE,
  title text NOT NULL,
  content text NOT NULL,
  source_url text NOT NULL,
  checked_on date NOT NULL,
  validation_status text NOT NULL DEFAULT 'publicado_no_validado'
    CHECK (validation_status IN ('publicado_no_validado','confirmado','pendiente')),
  active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS demo_hospital.appointment_requests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  specialty text NOT NULL,
  doctor text,
  requested_date date NOT NULL,
  requested_time time NOT NULL,
  demo_name text NOT NULL,
  demo_contact text NOT NULL,
  demo_email text,
  status text NOT NULL DEFAULT 'simulada_pendiente'
    CHECK (status = 'simulada_pendiente'),
  created_at timestamptz NOT NULL DEFAULT now()
);

REVOKE ALL ON SCHEMA demo_hospital FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA demo_hospital FROM PUBLIC;
