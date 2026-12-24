# Servicio web de prueba · AI Agent paralelo

Entorno aislado para probar `Hospital Demo — Webchat AI Agent (Parallel Test)` sin modificar el chat público ni WhatsApp.

- Web (solo tailnet): `https://dev-services.tail180342.ts.net:8447`
- Local en dev-services: `http://127.0.0.1:18087`
- Servicio: `hospital-agent-test.service` (Docker Node read-only, sin secretos ni Turnstile).
- El proxy `server.mjs` reenvía `POST /api/hospital-webchat` a `http://127.0.0.1:5678/webhook/hospital-webchat-agent`, `GET /api/hospital-directory` al directorio y `POST /api/hospital-appointment-request` a citas inyectando datos sintéticos.
- No expone n8n, credenciales ni rutas internas. No guarda mensajes en logs.
- Pruebas: `node ops/agent-test/test.mjs` (con upstream simulado) y `python3 tests/webchat_agent.py` (comparativa con datos sintéticos).
