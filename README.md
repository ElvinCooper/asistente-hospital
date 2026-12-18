# Demo asistente hospitalario

Backend del demo no oficial de ElvinDev. El frontend existente consume el webhook de n8n; no se solicitan ni guardan datos clínicos.

## Contrato web

`POST /webhook/hospital-webchat` con JSON `{ "channel": "web", "sessionId": "demo-session", "message": "¿Cuál es el horario?" }`.

Respuesta: `{ "ok": true, "sessionId": "demo-session", "reply": "…", "mode": "demo" }`. El workflow de n8n está guardado como borrador y sigue inactivo. Su ruta productiva será `https://n8n-wa-hook.elvindev.com/webhook/hospital-webchat` al activarlo; la URL de prueba requiere una ejecución de prueba en n8n.

## Estado actual

- Workflow: [Hospital Demo — Webchat Endpoint](https://dev-services.tail180342.ts.net/workflow/SYBHS261LST0fcwr), proyecto personal de n8n, inactivo.
- Credencial Postgres asignada en n8n: `Postgres hospital demo` (no guardar secretos en este repositorio).
- Fuente: esquema `demo_hospital`, tabla `knowledge`.
- La búsqueda actual divide la pregunta en términos de cuatro o más caracteres, ignora palabras comunes y busca en título/contenido. Es una búsqueda textual, no semántica.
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

Workflow de n8n: [Hospital Demo — Appointment Request](https://dev-services.tail180342.ts.net/workflow/lnli4y51h2gWceCn). Está activo y permite CORS solo desde `http://localhost:8080`. El frontend puede enviar `POST https://n8n-wa-hook.elvindev.com/webhook/hospital-appointment-request` con:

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

## Pendientes

- Acordar autenticación antes de exponer los endpoints fuera de la demo local.
- Añadir registro de solicitudes de cita en `demo_hospital.appointment_requests`.
- Añadir búsqueda semántica y una capa de lenguaje solo después de definir proveedor/modelo y reglas de evidencia.
- Activar el workflow solo después de completar los puntos anteriores y revisar el endpoint con el frontend.

Usar datos ficticios. No enviar información personal o clínica. Citas son solicitudes simuladas y no confirmaciones.
