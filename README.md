# Demo asistente hospitalario

Backend del demo no oficial de ElvinDev. El frontend existente consume el webhook de n8n; no se solicitan ni guardan datos clínicos.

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


## Búsqueda híbrida y Omni Route

El chat prioriza las reglas SQL. Si no hay coincidencia, cinco temas administrativos admiten variantes como «mapa», «número para marcar», «cuándo atienden», «pedir turno» y «quiero escribirles». Para la búsqueda vectorial se envían temas predefinidos, claves y títulos institucionales a Omni Route. Las preguntas sin coincidencia pueden pasar al clasificador administrativo descrito abajo.

Gemini genera vectores de 3072 dimensiones mediante `gemini/gemini-embedding-2`. La función de pgvector selecciona hasta tres candidatos con similitud mínima de 0.60. El modelo `groq/openai/gpt-oss-20b` elige una clave. El chat valida que coincida con el tema y devuelve el contenido institucional. Ante errores o evidencia insuficiente, deriva al contacto institucional.

La conexión activa de n8n tiene pgvector en el esquema extensions. Para recrear la estructura, ejecutar sql/003_embeddings.sql tras los dos primeros scripts en la base correcta. Usar la credencial Header Auth `OmniRoute Hospital Demo`. Los identificadores de credenciales son propios de esta instancia.

- [Indexación manual](https://dev-services.tail180342.ts.net/workflow/DvfcKSTT5YO2BrnH) procesa solo documentos nuevos o modificados. Se indexaron 47 documentos. Dos pendientes de validación se excluyen de la recuperación vectorial.
- [Consulta de temas](https://dev-services.tail180342.ts.net/workflow/y5BP2fvCw1AXbAeb) es un flujo auxiliar inactivo. La ruta activa de webchat incorpora la recuperación directamente.
- `python3 tests/webchat.py` ejecuta 44 consultas sintéticas. Algunas usan modelos externos y pueden consumir cuota. `tests/embeddings.sql` comprueba la función con una transacción que se revierte.

## Directorio y servicios · 20 de diciembre de 2026

Aplicar `sql/004_directory.sql` tras las migraciones anteriores y ejecutar la indexación manual. La instantánea incluye 83 perfiles de 27 especialidades del [directorio](https://www.hospitalbuensamaritano.org/equipo-medico/), 28 [departamentos](https://www.hospitalbuensamaritano.org/hospital/) y una selección de nueve [servicios](https://www.hospitalbuensamaritano.org/). La tabla public_directory guarda nombres y enlaces separados de knowledge y de los vectores.

El chat busca por especialidad o por dos palabras del nombre de al menos cuatro letras. En consultas sobre varias especialidades devuelve una coincidencia. La información publicada puede cambiar y no garantiza agenda. Revisar los perfiles retirados antes de actualizar la instantánea, pues la migración no elimina registros. El formulario consulta el directorio al iniciar la conversación.

## Directorio y contexto de la sesión web

El flujo [Public Directory](https://dev-services.tail180342.ts.net/workflow/nZznWex6peyFhvh1) responde a GET /webhook/hospital-directory con una lista directory de objetos specialty y doctors. Se consultan solo los departamentos activos no pendientes de validación y los nombres públicos. El origen del navegador para la demo es http://localhost:8080.

La interfaz guarda temporalmente en memoria la última especialidad y el profesional seleccionado. El contexto vence a los 15 minutos desde la selección y se borra al recargar o iniciar una nueva conversación. No se envía el historial a un modelo. El formulario permite omitir el profesional. No ofrece disponibilidad real.

Prueba manual: preguntar por Cardiología, luego «¿Quiénes atienden?», «¿Y su horario?» y «Quiero una cita con el segundo». Cambiar a Neurología y verificar que el profesional previo se borra. Usar Nueva conversación y comprobar que el formulario vuelve sin selección.

## Horarios individuales y consultas combinadas

Aplicar `sql/005_consultation_hours.sql` después de 004. El 20 de diciembre de 2026 se verificó el campo Horario de consulta de cada una de las 83 fichas. La URL se conserva internamente para trazabilidad. Un perfil nuevo sin horario verificado debe mostrar que falta esa información. Confirmar con recepción la vigencia y disponibilidad. Ante nombres ambiguos se pide una aclaración.

Para dos o más temas administrativos (teléfono, correo, dirección y horario general), SQL recupera los registros activos y sus conceptos en orden. El modelo recibe únicamente las palabras administrativas reconocidas y un conjunto fijo de claves. El flujo valida las frases de introducción y completa los valores con los registros originales. Si falla el modelo, utiliza los títulos de los registros. Cuando se pide el horario de un profesional junto con datos de contacto, SQL recupera la ficha y el modelo recibe solo conceptos administrativos como «horario profesional» y «dirección». El nombre y el horario se insertan en n8n. Las preguntas de disponibilidad se derivan al hospital.

## Clasificación administrativa de preguntas sin coincidencia

Tras las reglas SQL y la búsqueda semántica, el flujo puede enviar a Omni Route la pregunta normalizada completa si tiene de 2 a 26 palabras, hasta 180 caracteres y todas sus palabras pertenecen al vocabulario administrativo del nodo Search Hospital Knowledge. Se excluyen números, caracteres no autorizados y coincidencias de profesionales y especialidades del directorio. La llamada no incluye historial ni identificador de sesión. El filtro no sustituye la anonimización. Seguir usando exclusivamente datos sintéticos.

El clasificador devuelve una etiqueta. PostgreSQL valida la etiqueta y obtiene datos activos de ubicación, teléfono, correo, horario general, solicitud simulada, especialidades o servicios. CLARIFY pide precisión. Los errores y etiquetas desconocidas activan la respuesta de respaldo. La respuesta JSON incorpora action con valor vacío o `offer_appointment`. Esta última permite abrir el formulario por botón o confirmación en el turno siguiente. La escritura requiere el envío explícito del formulario.

Ejecutar `python3 tests/webchat.py` y `python3 tests/directory.py`. En el repositorio web, con Chrome y Playwright disponibles y el HTML servido en localhost:8080, ejecutar `node tests/conversation.cjs`. Esta prueba bloquea el envío de solicitudes. Las pruebas de clasificación consumen cuota y pueden variar si cambia el modelo.

## WhatsApp de prueba

Meta aceptó el GET de verificación en https://n8n-wa-hook.elvindev.com/webhook/hospital-whatsapp. Mantener activo hospital-whatsapp-verify. La verificación de la URL no suscribe el campo messages por sí sola.

El workflow workflows/hospital-whatsapp-inbound.json está activo en n8n como POST en esa ruta y responde al número de prueba. La WABA 1177236148004575 está suscrita a la app ChatBot Hospitalario. El flujo usa Crypto v2 con HMAC SHA256 sobre el cuerpo original y las credenciales de n8n. No guardar secretos ni archivos de claves privadas en Git. El nodo de envío de WhatsApp está habilitado.

El filtro procesa solo texto de hasta 500 caracteres del Phone Number ID configurado. Descarta estados y adjuntos. Cada mensaje tiene un identificador técnico propio. No incluye memoria del navegador, formulario ni confirmación de citas. El flujo no guarda ejecuciones y solo persiste huellas de identificadores en la tabla de deduplicación. Las huellas anteriores a ocho días se limpian al recibir mensajes. La confirmación HTTP precede al procesamiento. Un fallo posterior no genera reintento automático de respuesta. Utilizar exclusivamente el canal de prueba y datos sintéticos.

### Solicitud de cita con WhatsApp Flow

El Flow está definido en [`workflows/hospital-whatsapp-appointment-flow.json`](workflows/hospital-whatsapp-appointment-flow.json). Presenta las especialidades activas, médico opcional, fecha y hora preferidas. No consulta agenda ni muestra horarios disponibles. El texto del formulario aclara que el envío queda pendiente y no confirma una cita.

El workflow de WhatsApp procesa respuestas `interactive.nfm_reply`, valida los campos y llama al workflow [Hospital Demo — Appointment Request](https://dev-services.tail180342.ts.net/workflow/e9yh7TTWUSa7slWG). Para respetar el modo sintético, escribe `Solicitud WhatsApp` y `Canal de prueba` en los campos de nombre y contacto; no almacena el teléfono personal del remitente en la solicitud. El registro queda con estado `simulada_pendiente`.

El Flow `Hospital Appointment Request v1` se creó en Meta como borrador con ID `4725856964399022`; Meta reportó `validation_errors: []`. No se pudo publicar ni enviar: el estado de salud de Meta marca bloqueado el WABA por un problema con el método de pago y el negocio por verificación pendiente y perfil incompleto (nombre legal, país y sitio web). Cuando se resuelvan esos requisitos en Meta Business Suite, publicar el Flow y configurar el envío de su botón desde WhatsApp para iniciar la solicitud. No mandar invitaciones mientras siga bloqueado.

Meta entrega la respuesta completada por el mismo webhook de mensajes; para recibir notificaciones de estado del Flow se puede suscribir también `flows`. Ver [webhooks de WhatsApp Flows](https://developers.facebook.com/documentation/business-messaging/whatsapp/flows/guides/flowswebhooks) y [Flow JSON](https://developers.facebook.com/documentation/business-messaging/whatsapp/flows/guides/flowjson).

## Rol conversacional con OmniRoute

El workflow Hospital Demo — Webchat Endpoint recupera y valida la evidencia antes de llamar al nodo Conversational AI - OmniRoute. El modelo aporta un inicio cálido y natural a la respuesta. El nodo de composición exige que incluya la evidencia completa sin alterar nombres, cifras, teléfonos, correo, horarios ni listas; si falta o falla la llamada, n8n conserva la respuesta factual original.

La capa de IA omite preguntas clínicas o de emergencia, disponibilidad, mensajes con datos personales, consultas sobre profesionales identificados y entradas que no pasan el filtro local. Esos mensajes no se envían al modelo. WhatsApp usa el mismo endpoint que webchat, por lo que ambos canales reciben la capa conversacional. No se persiste historial conversacional.
