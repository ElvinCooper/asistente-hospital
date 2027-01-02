# Asistente virtual hospitalario

Esta demo no oficial de ElvinDev permite consultar el directorio médico, revisar horarios y solicitar citas desde el chat web o WhatsApp. Las solicitudes son ficticias y quedan pendientes de confirmación. Usa solo datos de prueba.

## Despliegue en infraestructura propia

A diferencia de las plataformas que exigen alojar los datos en los servidores del proveedor, **el hospital o la clínica puede alojar el chat web, los flujos de n8n y la base de datos en su propia infraestructura**. Así, la institución decide dónde se almacenan las solicitudes de cita, quién puede consultarlas, cuánto tiempo se conservan y cómo se realizan las copias de seguridad.

La demo utiliza servicios externos como WhatsApp (Meta), Cloudflare, Supabase, Gemini y Gmail. El alojamiento propio por sí solo no impide que estos proveedores procesen datos. Antes de usar información real, la institución debe definir qué datos puede compartir con cada proveedor y adaptar o sustituir las integraciones que requieran procesamiento interno.

## Arquitectura

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/arquitectura/asistente-dark.png">
  <img src="docs/arquitectura/asistente.png" width="100%" alt="Webchat y WhatsApp se conectan a n8n a través de Cloudflare. n8n consulta Supabase, usa Gemini para redactar respuestas y envía alertas de error por Gmail.">
</picture>

[Ver ambos temas](docs/arquitectura/Arquitectura.md) · [Versión HTML](docs/arquitectura/asistente.html) · [Diagrama editable en draw.io](docs/arquitectura/asistente.drawio)

## Contrato web

`POST /webhook/hospital-webchat` con JSON `{ "channel": "web", "sessionId": "demo-session", "message": "¿Cuál es el horario?" }`.

Respuesta: `{ "ok": true, "sessionId": "demo-session", "reply": "…", "mode": "demo" }`. El webhook activo de n8n está disponible en `https://dev-services.tail180342.ts.net/webhook/hospital-webchat`. La URL de prueba requiere una ejecución de prueba en n8n.

## Estado verificado en n8n el 20-12-2026

Los dos webhooks POST están registrados y activos. Ambos permiten CORS desde `http://localhost:8080` y tienen autenticación de n8n deshabilitada. CORS no autentica las solicitudes.

El flujo independiente [Hospital Demo — Chat Hub](https://dev-services.tail180342.ts.net/workflow/1DlHjEfPLsHSzApL) está inactivo. El frontend usa Webchat Endpoint.

- Workflow: [Hospital Demo — Webchat Endpoint](https://dev-services.tail180342.ts.net/workflow/1Et8GIjx7n1dIs6I), proyecto personal de n8n, activo.
- Credencial Postgres asignada en n8n: `Postgres hospital demo` (no guardar secretos en este repositorio).
- Fuente: esquema `demo_hospital`, tabla `knowledge`.
- Antes de consultar la base, el workflow exige `sessionId` y `message`; ante un campo ausente devuelve HTTP 400.
- Si no encuentra información, responde indicando que se confirme al teléfono institucional. No confirma citas.
- La consulta de prueba “¿Cuál es el horario de consultas?” terminó correctamente y devolvió horario general y la nota de consultas extendidas.
- Exportación del workflow: [`workflows/hospital-webchat-endpoint.json`](workflows/hospital-webchat-endpoint.json). La exportación conserva el ID de credencial de n8n, pero no incluye secretos.

## SQL

Aplicar en Supabase SQL Editor, en este orden, si se necesita recrear el esquema y seed:

1. `sql/001_schema.sql`
2. `sql/002_seed_knowledge.sql`
3. `sql/003_embeddings.sql`
4. `sql/004_directory.sql`
5. `sql/005_consultation_hours.sql`
6. `sql/006_whatsapp_receipts.sql`
7. `sql/007_enable_rls.sql`
8. `sql/008_studies_and_insurance_demo.sql`

El seed identifica los datos como publicados en el sitio y no validados operativamente. Las solicitudes de cita son ficticias y deben permanecer pendientes de confirmación.

El catálogo de estudios recoge las modalidades que enumera la web pública; no informa pruebas de laboratorio específicas, preparación ni cobertura. La selección de ARS en 008 es ilustrativa y está pendiente de validación con el hospital; no afirma que las acepte ni que un plan cubra un estudio.

## Solicitud de cita simulada

Workflow de n8n: [Hospital Demo — Appointment Request](https://dev-services.tail180342.ts.net/workflow/e9yh7TTWUSa7slWG). Está activo y permite CORS solo desde `http://localhost:8080`. El frontend puede enviar `POST https://dev-services.tail180342.ts.net/webhook/hospital-appointment-request` con:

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
- Verificar ambos endpoints desde el frontend con datos sintéticos tras los cambios de autenticación.

Usar datos ficticios. No enviar información personal o clínica. Citas son solicitudes simuladas y no confirmaciones.

## Prueba privada por Tailscale

Con ambas máquinas en la misma red Tailscale, ejecutar `python -m http.server 8080 --bind 127.0.0.1` desde la carpeta local del HTML y abrir http://localhost:8080/chat-hospital-demo.html. La demo usa la ruta privada para ambos webhooks. El dominio público seguía respondiendo para chat y devolvía 404 para citas durante la comprobación. No se modificó el túnel público.

Ejecutar `python3 tests/webchat.py` desde el repositorio para verificar las respuestas sin registrar citas. El chat desactiva el guardado de ejecuciones correctas, fallidas y manuales. Esta configuración no se ha aplicado al flujo de citas.


## Respuestas con Google Gemini

El flujo [Webchat Endpoint](workflows/hospital-webchat-endpoint.json) valida el mensaje y aplica reglas locales para emergencias, consultas clínicas y datos personales. Cuando necesita redactar una respuesta con IA, n8n consulta la información del hospital en PostgreSQL y llama directamente a Google Gemini (`gemini-3.5-flash-lite`). El flujo contrasta la respuesta con los datos recuperados antes de enviarla.

WhatsApp gestiona la selección de profesionales y la edición de solicitudes dentro de la conversación. Para las consultas generales utiliza el mismo flujo que el chat web.

## Directorio y servicios · 20 de diciembre de 2026

Aplicar `sql/004_directory.sql` tras las migraciones anteriores. La instantánea incluye 83 perfiles de 27 especialidades del [directorio](https://www.hospitalbuensamaritano.org/equipo-medico/), 28 [departamentos](https://www.hospitalbuensamaritano.org/hospital/) y una selección de nueve [servicios](https://www.hospitalbuensamaritano.org/). La tabla public_directory guarda nombres y enlaces separados de knowledge y de los vectores.

El chat busca por especialidad o por dos palabras del nombre de al menos cuatro letras. En consultas sobre varias especialidades devuelve una coincidencia. La información publicada puede cambiar y no garantiza agenda. Revisar los perfiles retirados antes de actualizar la instantánea, pues la migración no elimina registros. El formulario consulta el directorio al iniciar la conversación.

## Directorio y contexto de la sesión web

El flujo [Public Directory](https://dev-services.tail180342.ts.net/workflow/nZznWex6peyFhvh1) responde a GET /webhook/hospital-directory con una lista directory de objetos specialty y doctors. Se consultan solo los departamentos activos no pendientes de validación y los nombres públicos. El origen del navegador para la demo es http://localhost:8080.

La interfaz guarda temporalmente en memoria la última especialidad y el profesional seleccionado. El contexto vence a los 15 minutos desde la selección y se borra al recargar o iniciar una nueva conversación. El formulario permite omitir el profesional. No ofrece disponibilidad real.

Prueba manual: preguntar por Cardiología, luego «¿Quiénes atienden?», «¿Y su horario?» y «Quiero una cita con el segundo». Cambiar a Neurología y verificar que el profesional previo se borra. Usar Nueva conversación y comprobar que el formulario vuelve sin selección.

## Horarios individuales y consultas combinadas

Aplicar `sql/005_consultation_hours.sql` después de 004. El 20 de diciembre de 2026 se verificó el campo Horario de consulta de cada una de las 83 fichas. La URL se conserva internamente para trazabilidad. Un perfil nuevo sin horario verificado debe mostrar que falta esa información. Confirmar con recepción la vigencia y disponibilidad. Ante nombres ambiguos se pide una aclaración.

Cuando el usuario pide el horario de un profesional, el asistente distingue el horario publicado de la disponibilidad de citas. En el chat web, la acción `offer_appointment` permite abrir el formulario. La solicitud se registra al enviarlo y queda pendiente de confirmación.

## Pruebas del asistente

Ejecutar `python3 tests/webchat.py` y `python3 tests/directory.py`. En el repositorio web, con Chrome y Playwright disponibles y el HTML servido en localhost:8080, ejecutar `node tests/conversation.cjs`. Esta prueba bloquea el envío de solicitudes. Las pruebas de clasificación consumen cuota y pueden variar si cambia el modelo.

## WhatsApp de prueba

Meta aceptó el GET de verificación en https://n8n-wa-hook.elvindev.com/webhook/hospital-whatsapp. Mantener activo hospital-whatsapp-verify. La verificación de la URL no suscribe el campo messages por sí sola.

El workflow workflows/hospital-whatsapp-inbound.json está activo en n8n como POST en esa ruta y responde al número de prueba. La WABA 1177236148004575 está suscrita a la app ChatBot Hospitalario. El flujo usa Crypto v2 con HMAC SHA256 sobre el cuerpo original y las credenciales de n8n. No guardar secretos ni archivos de claves privadas en Git. El nodo de envío de WhatsApp está habilitado.

El filtro procesa solo texto de hasta 500 caracteres del Phone Number ID configurado. Descarta estados y adjuntos. Cada mensaje tiene un identificador técnico propio. El flujo activo conserva por remitente un contexto temporal en memoria de n8n durante 15 minutos. Permite recoger la especialidad, el profesional opcional, la fecha y la hora por mensajes de texto; muestra un resumen y solo envía la solicitud después de que la persona escriba «confirmar». La respuesta del registro mantiene el estado `simulada_pendiente`. El flujo no guarda ejecuciones y solo persiste huellas de identificadores en la tabla de deduplicación. Las huellas anteriores a ocho días se limpian al recibir mensajes. La confirmación HTTP precede al procesamiento. Un fallo posterior no genera reintento automático de respuesta. Utilizar exclusivamente el canal de prueba y datos sintéticos.

El flujo activo retiene también durante 15 minutos la especialidad y la fecha de una consulta de disponibilidad para continuar la solicitud sin volver a pedir esos datos. La versión activa se publicó el 27 de diciembre de 2026; el JSON local refleja este cambio.

### Solicitud de cita con WhatsApp Flow

El Flow está definido en [`workflows/hospital-whatsapp-appointment-flow.json`](workflows/hospital-whatsapp-appointment-flow.json). Presenta las especialidades activas, médico opcional, fecha y hora preferidas. No consulta agenda ni muestra horarios disponibles. El texto del formulario aclara que el envío queda pendiente y no confirma una cita.

El workflow de WhatsApp procesa respuestas `interactive.nfm_reply`, valida los campos y llama al workflow [Hospital Demo — Appointment Request](https://dev-services.tail180342.ts.net/workflow/e9yh7TTWUSa7slWG). Para respetar el modo sintético, escribe `Solicitud WhatsApp` y `Canal de prueba` en los campos de nombre y contacto; no almacena el teléfono personal del remitente en la solicitud. El registro queda con estado `simulada_pendiente`.

El Flow `Hospital Appointment Request v1` se creó en Meta como borrador con ID `4725856964399022`; Meta reportó `validation_errors: []`. No se pudo publicar ni enviar: el estado de salud de Meta marca bloqueado el WABA por un problema con el método de pago y el negocio por verificación pendiente y perfil incompleto (nombre legal, país y sitio web). Cuando se resuelvan esos requisitos en Meta Business Suite, publicar el Flow y configurar el envío de su botón desde WhatsApp para iniciar la solicitud. No mandar invitaciones mientras siga bloqueado.

Meta entrega la respuesta completada por el mismo webhook de mensajes; para recibir notificaciones de estado del Flow se puede suscribir también `flows`. Ver [webhooks de WhatsApp Flows](https://developers.facebook.com/documentation/business-messaging/whatsapp/flows/guides/flowswebhooks) y [Flow JSON](https://developers.facebook.com/documentation/business-messaging/whatsapp/flows/guides/flowjson).
