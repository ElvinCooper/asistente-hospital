SET LOCAL lock_timeout = '3s';
ALTER TABLE demo_hospital.knowledge ENABLE ROW LEVEL SECURITY;
ALTER TABLE demo_hospital.appointment_requests ENABLE ROW LEVEL SECURITY;
