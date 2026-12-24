# Migración híbrida del webchat principal

Prepara el paso del flujo determinista (`Hospital Demo — Webchat Endpoint`, `/webhook/hospital-webchat`)
a una conversación más fluida con IA y memoria, **sin romper web ni WhatsApp**.

## Estado actual

- El workflow principal **no ha sido modificado**.
- Candidato activo en paralelo: `Hospital Demo — Webchat Hybrid Candidate` (`Y0EcvvQiei8FQ0l5`),
  webhook `POST /webhook/hospital-webchat-hybrid` (tailnet).
- `ops/hybrid-migration/build_candidate.py` regenera `candidate.json` desde el Parallel Test activo;
  `candidate_id.txt` guarda el ID del candidato.

## Diseño (híbrido gradual, web + WhatsApp)

| Capa | Origen | Comportamiento |
|---|---|---|
| Validación y guardrails | Parallel Test | Rechaza emergencias, consultas clínicas y datos personales antes de llamar al modelo |
| Intención y hechos | `Parse Intent` (Code determinista: sinónimos, raíces y topicos) + `Load Full Directory` | Enrutamiento sin LLM + SQL verificado sobre `demo_hospital.knowledge` y `public_directory` |
| Conversación | `Hospital AI Agent` + `Session Memory` (8 turnos) | credencial `OpenAI Hospital` (`gpt-6-luna`) en API directa; responde con naturalidad y recuerda el historial por `sessionId` |
| Contrato de directorio | `Build Directory Contract` | Calcula `specialty` y las líneas `• Nombre` canónicas para el estado de WhatsApp y el frontend |
| Post-validación | `Validate Hybrid Reply` | Bloquea URLs, datos personales, teléfonos/horarios/médicos no verificados y fugas de prompt; si falla, usa evidencia verificada |

**Relajación frente al flujo anterior**: ya no se exige `exact_only` ni la inclusión literal de
`factual_reply` con apertura <=160 caracteres; el agente puede redactar con libertad siempre que
sus hechos y el contrato de directorio pasen la validación determinista.
En **WhatsApp**, las respuestas de directorio usan el bloque canónico `• Nombre` para que su
máquina de estados (lista numerada, ordinales, apellidos, 15 min de contexto) siga funcionando igual.

## Contrato conservado

Entrada: `{channel, sessionId, message}`. Salida: `{ok, sessionId, reply, mode:"demo", action, specialty}`.

- `action = "offer_appointment"` solo cuando el usuario pide cita/turno/espacio y el agente emite `[[OFFER_APPOINTMENT]]`.
- `specialty` = nombre exacto de la especialidad cuando se lista su directorio.
- WhatsApp (`Interpretar mensaje y recuperar contexto` / `Preparar respuesta para WhatsApp`) y el
  frontend (`ops/public-chat/index.html`) no requieren cambios.

## Verificación y corte

```bash
# Comparar invariantes candidato vs principal (sin modificar nada)
python3 tests/hybrid_contract.py --compare

# Estado de workflows
python3 ops/hybrid-migration/cutover.py status

# Corte (guarda respaldo automático en ops/hybrid-migration/backups/)
python3 ops/hybrid-migration/cutover.py apply --yes
python3 tests/hybrid_contract.py --url http://127.0.0.1:5678/webhook/hospital-webchat
python3 tests/whatsapp_conversation.cjs   # unit test local del estado de WhatsApp

# Rollback inmediato
python3 ops/hybrid-migration/cutover.py rollback --yes
```

Riesgos conocidos:
- **Cuota de la API directa**: la credencial `OpenAI Hospital` (`gpt-6-luna`) tiene límite de **50 solicitudes por día (RPD)**; el candidato consume **1 llamada por mensaje** (solo `Hospital AI Agent` con `Session Memory` de 8 turnos), por lo que da hasta ~50 mensajes/día; aun así conviene ampliar el límite/facturación antes del corte en producción. Ante un `429`, el agente degrada con `onError: continueRegularOutput` y `Validate Hybrid Reply` responde con evidencia SQL verificada (`fallbackEffective: true`).
- Latencia del modelo (~2–6 s vs ~0,2–4 s del flujo determinista) y variación de redacción en respuestas libres; los invariantes de seguridad y hechos se comprueban en `tests/hybrid_contract.py` y con `fallbackEffective`.

No hay dependencias de OmniRoute en el candidato: ni HTTP a `:20128` ni credenciales `OpenAI Omni` / `OmniRoute Hospital Demo`.
