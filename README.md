# Demo asistente hospitalario

Backend del demo no oficial de ElvinDev. El frontend existente consume el webhook de n8n; no se solicitan ni guardan datos clínicos.

## Contrato web

`POST /webhook/hospital-webchat` con JSON `{ "channel": "web", "sessionId": "demo-session", "message": "¿Cuál es el horario?" }`.

Respuesta: `{ "ok": true, "sessionId": "demo-session", "reply": "…", "mode": "demo" }`. El webhook activo de n8n está disponible en `https://dev-services.tail180342.ts.net/webhook/hospital-webchat`. La URL de prueba requiere una ejecución de prueba en n8n.

## Estado verificado en n8n el 20-12-2026

Los dos webhooks POST están registrados y activos. Ambos permiten CORS desde `http://localhost:8080` y tienen autenticación de n8n deshabilitada. CORS no autentica las solicitudes.

El flujo independiente [Hospital Demo — Chat Hub](https://dev-services.tail180342.ts.net/workflow/1DlHjEfPLsHSzApL) está inactivo. El frontend usa Webchat Endpoint.

- Workflow: [Hospital Demo — Webchat Endpoint](https://dev-services.tail180342.ts.net/workflow/SYBHS261LST0fcwr), proyecto personal de n8n, activo.
- Credencial Postgres asignada en n8n: `Postgres hospital demo` (no guardar secretos en este repositorio).
- Fuente: esquema `demo_hospital`, tabla `knowledge`.
- El chat clasifica por expresiones SQL y consulta una clave activa de knowledge. Si no hay coincidencia, deriva al teléfono institucional.
- Antes de consultar la base, el workflow exige `sessionId` y `message`; ante un campo ausente devuelve HTTP 400.
- Si no encuentra información, responde indicando que se confirme al teléfono institucional. No confirma citas.
- La consulta de prueba “¿Cuál es el horario de consultas?” terminó correctamente y devolvió horario general y la nota de consultas extendidas.
- Exportación del workflow: [`workflows/hospital-webchat-endpoint.json`](workflows/hospital-webchat-endpoint.json). La exportación conserva el ID de credencial de n8n, pero no incluye secretos.

## SQL

Aplicar en Supabase SQL Editor, en este orden, si se necesita recrear el esquema y seed:

1. `sql/001_schema.sql`
2. `sql/002_seed_knowledge.sql`

El seed identifica los datos como publicados en el sitio y no validados operativamente. Las solicitudes de cita son ficticias y deben permanecer pendientes de confirmación.

## Solicitud de cita simulada

Workflow de n8n: [Hospital Demo — Appointment Request](https://dev-services.tail180342.ts.net/workflow/lnli4y51h2gWceCn). Está activo y permite CORS solo desde `http://localhost:8080`. El frontend puede enviar `POST https://dev-services.tail180342.ts.net/webhook/hospital-appointment-request` con:

```json
{
  "specialty": "Pediatría",
  "doctor": "",
  "requested_date": "2027-01-15",
  "requested_time": "10:00",
  "demo_name": "Paciente Demo",
  "demo_contact": "8090000000",
  "demo_email": "demo@example.com"
}
```

`doctor` y `demo_email` son opcionales. Usar solamente datos sintéticos. La respuesta contiene `requestId`, estado `simulada_pendiente` y aclara que no es una cita confirmada. El formulario debe comunicar lo mismo al usuario.

El workflow valida campos obligatorios y formatos `AAAA-MM-DD` / `HH:MM` antes de insertar. Se verificó una solicitud sintética correcta y un payload inválido que tomó la rama HTTP 400.

El flujo inserta en `demo_hospital.appointment_requests` con estado `simulada_pendiente`. La ejecución 502 de n8n terminó correctamente y devolvió un identificador de solicitud. Exportación en [hospital-appointment-request.json](workflows/hospital-appointment-request.json).

## Pendientes

- Revisar el acceso externo a ambos webhooks activos y definir e implementar autenticación.
- Añadir búsqueda semántica y una capa de lenguaje solo después de definir proveedor/modelo y reglas de evidencia.
- Verificar ambos endpoints desde el frontend con datos sintéticos tras los cambios de autenticación.

Usar datos ficticios. No enviar información personal o clínica. Citas son solicitudes simuladas y no confirmaciones.

## Prueba privada por Tailscale

Con ambas máquinas en la misma red Tailscale, ejecutar `python -m http.server 8080 --bind 127.0.0.1` desde la carpeta local del HTML y abrir http://localhost:8080/chat-hospital-demo.html. La demo usa la ruta privada para ambos webhooks. El dominio público seguía respondiendo para chat y devolvía 404 para citas durante la comprobación. No se modificó el túnel público.

Ejecutar `python3 tests/webchat.py` desde el repositorio para verificar las respuestas sin registrar citas. El chat desactiva el guardado de ejecuciones correctas, fallidas y manuales. Esta configuración no se ha aplicado al flujo de citas.

Antes de instalar extensiones, confirmar el destino de la credencial Postgres hospital demo. El único proyecto visible en el MCP de Supabase no mostró la tabla demo_hospital.knowledge.
