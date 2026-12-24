"""Genera el workflow candidato de migración híbrida desde el Parallel Test activo.

No modifica ningún workflow activo. Escribe ops/hybrid-migration/candidate.json.
"""
import json
import pathlib
import uuid
import urllib.request

BASE = "http://127.0.0.1:5678/api/v1"
PARALLEL_ID = "Lnp9JwwJAdEB1a9d"
OUT = pathlib.Path(__file__).with_name("candidate.json")


def api(path):
    key = (pathlib.Path.home() / ".config/opencode/secrets/n8n_api_key").read_text().strip()
    req = urllib.request.Request(BASE + path, headers={"X-N8N-API-KEY": key})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


BUILD_DIRECTORY_CONTRACT = r"""
const guard = $('Safety Guardrail').first().json || {};
const intent = $('Parse Intent').first().json || {};
const facts = $input.first().json || {};
const dir = $('Load Full Directory').first().json || {};

const kb = Array.isArray(facts.knowledge_json) ? facts.knowledge_json : [];
const docs = Array.isArray(facts.doctors_json) ? facts.doctors_json : [];
const allDoctors = Array.isArray(dir.directory) ? dir.directory : [];
const specs = String(intent.specialties_csv || '').split('|').filter(Boolean);
const topics = String(intent.topics_csv || '').split('|').filter(Boolean);
const doctorQuery = String(intent.doctor_query || '').trim();
const msg = String(guard.message || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const asksSchedule = /\b(horario|cuando|a que hora|disponib|cupo|agenda|cita|turno)\b/.test(msg);

// Contrato determinista para web y WhatsApp: especialidad + líneas "• Nombre".
const sameSpecDocs = docs.filter(d => specs.length === 1 && d.specialty === specs[0]);
const asksDirectory = specs.length === 1 && !doctorQuery && !asksSchedule
  && (topics.includes('specialties') || sameSpecDocs.length >= 2);
const specialty = asksDirectory ? specs[0] : '';
const directoryDoctors = specialty
  ? allDoctors.filter(d => d.specialty === specialty)
  : [];
const bulletLines = directoryDoctors.map(d => '• ' + d.full_name);
const header = specialty
  ? 'El hospital incluye ' + specialty + ' en su lista de departamentos médicos.'
  : '';
const directoryBlock = specialty && bulletLines.length
  ? header + '\n' + bulletLines.join('\n')
    + '\n\nPara confirmar vigencia y disponibilidad, llama al +1 (809) 349-0022.'
  : '';

// Texto de respaldo 100% verificado si el agente se sale de los hechos.
const evidenceLines = [];
if (directoryBlock) evidenceLines.push(directoryBlock);
else if (docs.length) {
  evidenceLines.push('Directorio médico publicado:');
  for (const d of docs) {
    evidenceLines.push('• ' + d.full_name + ' · ' + d.specialty + ' · ' + d.consultation_hours);
  }
  evidenceLines.push('Para confirmar disponibilidad real, llama al +1 (809) 349-0022.');
} else if (kb.length) {
  for (const item of kb) {
    const clean = String(item.content || '')
      .replace(/Recomendar confirmar esos datos llamando al hospital\.?/gi, 'Puedes confirmarlo llamando al +1 (809) 349-0022.')
      .replace(/No afirmar[^.]*\.?/gi, '')
      .replace(/y datos de contacto/gi, 'con datos ficticios')
      .trim();
    evidenceLines.push('• ' + item.title + ': ' + clean);
  }
}
const fallback = evidenceLines.length
  ? evidenceLines.join('\n')
  : 'No encuentro información publicada que responda a tu consulta. Puedes confirmarla llamando al +1 (809) 349-0022.';

return [{
  json: {
    specialty,
    bulletLines,
    directoryBlock,
    wantsAppointment: /\b(?:agendar|reservar|separar|separacion)\b/.test(msg),
    fallback,
    knownDoctors: allDoctors.map(d => d.full_name),
    knownSpecialties: allDoctors.map(d => d.specialty),
    evidenceText: [header, ...kb.map(i => String(i.content || '').replace(/Recomendar confirmar esos datos llamando al hospital\.?/gi, '')), ...docs.map(d => d.full_name + ' ' + d.consultation_hours)].join('\n'),
    fallbackEffective: false
  }
}];
"""

LOAD_FULL_DIRECTORY = """SELECT COALESCE(json_agg(json_build_object('full_name', full_name, 'specialty', specialty, 'consultation_hours', consultation_hours) ORDER BY specialty, full_name), '[]'::json) AS directory
FROM demo_hospital.public_directory;"""

VALIDATE_HYBRID_REPLY = r"""
const guard = $('Safety Guardrail').first().json || {};
const contract = $('Build Directory Contract').first().json || {};
const raw = String($json.output || '').replace(/\r\n/g, '\n').replace(/[\u202f\u00a0\u2011\u2010\u2012\u2013]/g, m => m === '\u202f' || m === '\u00a0' ? ' ' : '-').trim();
const sessionId = String(guard.sessionId || '');
const channel = String(guard.channel || 'web');
const fallback = String(contract.fallback || 'No encuentro información publicada que responda a tu consulta. Puedes confirmarla llamando al +1 (809) 349-0022.');
const evidence = String(contract.evidenceText || '') + '\n' + fallback;
const knownDoctors = Array.isArray(contract.knownDoctors) ? contract.knownDoctors : [];
const knownSpecs = Array.isArray(contract.knownSpecialties) ? contract.knownSpecialties : [];
const wantsAppointment = !!contract.wantsAppointment;

const hasMarker = /\[\[OFFER_APPOINTMENT\]\]/.test(raw);
let cleaned = raw
  .replace(/\[\[OFFER_APPOINTMENT\]\]/g, '')
  .replace(/https?:\/\/\S+/gi, '')
  .replace(/\[[^\]]{0,60}\]/g, '')
  .replace(/\n{3,}/g, '\n\n')
  .trim();

// 1) Rechazar fallos del modelo, fuga de reglas o peticiones de datos personales.
const leaks = /Recomendar|No afirmar|EVIDENCIA VERIFICADA|agent stopped due to max iterations|http:\/\/|https:\/\/|www\./i.test(cleaned);
const asksPii = /(?:(?:tu|su|tus|sus)\s+(?:nombre(?:\s+completo)?|telefono|tel[eé]fono|correo(?:\s+electronico)?|email|whatsapp|celular|datos\s+(?:de\s+contacto|personales)))|(?:ind[ií]canos|comparte|escribe|dime|facilitame|env[ií]ame)\s+(?:tu|su)\s+(?:nombre|telefono|tel[eé]fono|correo|email)/i
  .test(cleaned.normalize('NFD').replace(/[\u0300-\u036f]/g, ''));

// 2) Verificar teléfonos y horas contra la evidencia verificada.
const phones = cleaned.match(/\+?\d[\d\s().-]{7,}\d/g) || [];
const phoneOk = phones.every(p => {
  const digits = p.replace(/\D/g, '');
  return digits === '18093490022' || evidence.replace(/\D/g, '').includes(digits);
});
const times = cleaned.match(/\b\d{1,2}:\d{2}\b/g) || [];
const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\u202f|\u00a0/g, ' ');
const timesOk = times.every(t => norm(evidence).includes(t));

// 3) Ningún "Dr./Dra." inventado fuera del directorio publicado.
const cited = cleaned.match(/\b(?:Dra?\.|doctor|doctora)\s+([A-ZÁÉÍÓÚÜÑ][\p{L}]+(?:\s+[A-ZÁÉÍÓÚÜÑ][\p{L}]+){0,3})/gu) || [];
const doctorsOk = cited.every(c => {
  const surname = c.replace(/^(?:Dra?\.|doctor|doctora)\s+/i, '').trim();
  return knownDoctors.some(d => norm(d).includes(norm(surname)) || norm(surname).includes(norm(d).replace(/^dr[a]?\.\s*/, '')));
});

// 4) Si la respuesta debe incluir el contrato de directorio, verificar las viñetas.
const bullets = Array.isArray(contract.bulletLines) ? contract.bulletLines : [];
const enforceBullets = channel === 'whatsapp' && bullets.length > 0;
const bulletsOk = !enforceBullets || bullets.every(b => cleaned.includes(b));

const rejectReasons = [
  !cleaned.length && 'empty',
  leaks && 'leaks',
  asksPii && 'asksPii',
  !phoneOk && 'phone',
  !timesOk && 'times',
  !doctorsOk && 'doctors',
  !bulletsOk && 'bullets'
].filter(Boolean);
const safe = rejectReasons.length === 0;
if (channel === 'whatsapp' && bullets.length) {
  return [{ json: {
    ok: true, sessionId, reply: String(contract.directoryBlock || fallback),
    mode: 'demo', action: '', specialty: String(contract.specialty || ''),
    fallbackEffective: true, rejectReason: 'whatsapp-directory-contract'
  }}];
}
let reply = safe ? cleaned : (bullets.length ? String(contract.directoryBlock || fallback) : fallback);

// 5) El marcador de cita solo activa el formulario si el usuario lo pidió y hay evidencia.
const action = wantsAppointment && hasMarker && /cita|turno|espacio|agendar|reservar|separar/i.test(evidence + ' ' + guard.message)
  ? 'offer_appointment'
  : '';

return [{
  json: {
    ok: true,
    sessionId,
    reply,
    mode: 'demo',
    action,
    specialty: String(contract.specialty || ''),
    fallbackEffective: !safe,
    rejectReason: rejectReasons.join(',')
  }
}];
"""

FORM_GUARDRAIL = r"""return [{
  json: {
    ok: true,
    sessionId: String($json.sessionId || ''),
    reply: String($json.reply || ''),
    mode: 'demo',
    action: '',
    specialty: ''
  }
}];"""

BUILD_PROMPT_ADDITION = """
const contract = $('Build Directory Contract').first().json || {};
if (contract.directoryBlock) {
  lines.push('CONTRATO DE DIRECTORIO (incluye las líneas «• Nombre» exactamente cuando listes profesionales):');
  lines.push(contract.directoryBlock);
}
"""

AGENT_RULE_ADDITION = " Si listas profesionales de una especialidad, conserva exactamente las líneas «• Nombre» del contrato de directorio. No pidas datos personales ni clínicos en el chat."

PARSE_INTENT_DETERMINISTIC = r"""
const guard = $('Safety Guardrail').first().json || {};
const validSpecs = Array.isArray($('Load Specialties').first().json.specialties)
  ? $('Load Specialties').first().json.specialties.map(String) : [];
const rawMessage = String(guard.message || '');
const norm = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const msg = norm(rawMessage);

// 1) Especialidades: nombre exacto, sinonimos coloquiales o raiz morfologica.
const specMap = new Map(validSpecs.map(s => [norm(s), s]));
const SYNONYMS = [
  ['corazon|cardiac|cardiolog|infarto|angina|arritmia|presion arterial|electrocardiograma|ecg', 'cardiologia'],
  ['ninos|nino|bebe|bebes|peques|pediatra|pediatr|infantil', 'pediatria'],
  ['piel|dermatolog|dermat|cutaneo|acne|lunares|erupcion', 'dermatologia'],
  ['huesos|hueso|fractura|ortoped|rodilla|columna|articulacion|esguince', 'ortopedia'],
  ['ojos|ojo|vista|oftalmolog|oftalm|miopia|catarata', 'oftalmologia'],
  ['pulmones|pulmon|respiracion|tos|neumolog|neumo|asma', 'neumologia'],
  ['embarazo|mujer|ginecolog|gineco|obstetra', 'ginecologia'],
  ['rinones|rinon|prostata|orina|urolog|uro', 'urologia'],
  ['estomago|digestion|gastro|colon|higado', 'gastroenterologia'],
  ['oido|oidos|garganta|otorrino', 'otorrinolaringologia']
];
const specs = [];
const addSpec = s => { if (s && !specs.includes(s)) specs.push(s); };
for (const [key, orig] of specMap.entries()) {
  if (new RegExp('\\b' + key + '\\b').test(msg)) addSpec(orig);
}
for (const [pattern, target] of SYNONYMS) {
  if (new RegExp('\\b(?:' + pattern + ')\\b').test(msg) && specMap.has(target)) {
    addSpec(specMap.get(target));
  }
}
if (!specs.length) {
  const words = msg.split(/[^a-z0-9]+/).filter(w => w.length >= 6);
  for (const [key, orig] of specMap.entries()) {
    const stem = key.slice(0, Math.min(7, key.length));
    if (words.some(w => w.startsWith(stem) || key.startsWith(w.slice(0, 6)))) addSpec(orig);
  }
}

// 2) Topicos administrativos (mismos valores que espera la SQL y el prompt).
const TOPIC_RULES = [
  ['emergency', /\b(emergenc|urgenc|ambulancia|me duele el pecho|dificultad para respirar|infarto|desmayo)/],
  ['extended_hours', /\b(extend|sabado|domingo|fin de semana|nocturn|24 horas)/],
  ['hours', /\b(horario|cuando abren|a que hora|abierto|abren|cierran|atencion)\b/],
  ['appointment', /\b(cita|turno|espacio|agendar|reservar|separar|cupo|agenda)\b/],
  ['phone', /\b(telefono|numero|marcar|llamar|hablar con|telefonica)\b/],
  ['email', /\b(correo|email|e-mail|escribirles|escribir|mail)\b/],
  ['address', /\b(direccion|donde quedan|ubicacion|mapa|donde esta|como llegar|circunvalacion|sector)\b/],
  ['services', /\b(servicio|servicios|estudio|estudios|rayos x|laboratorio|mamografia|ultrasonido|analisis|resonancia|chequeo)\b/],
  ['specialties', /\b(especialidad|especialidades|departamento|departamentos|medicos|medico|doctores|doctor|pediatras|cardiologos|areas|ramas)\b/],
  ['unsupported', /\b(precio|precios|costo|coste|tarifa|seguro|seguros|cobertura|cuanto cuesta)\b/]
];
const topics = TOPIC_RULES.filter(([, re]) => re.test(msg)).map(([name]) => name);

// 3) Nombre de medico cuando se pregunta por una persona concreta.
const drMatch = rawMessage.match(/\b(?:Dra?\.?|doctor|doctora)\s+([A-ZÁÉÍÓÚÜÑ][\p{L}]+(?:\s+[A-ZÁÉÍÓÚÜÑ][\p{L}]+){0,3})/u);
const doctorQuery = drMatch ? drMatch[1].trim().slice(0, 80) : '';

return [{
  json: {
    specialties_csv: specs.join('|'),
    topics_csv: topics.join('|'),
    doctor_query: doctorQuery,
    raw_message: rawMessage
  }
}];
"""
OPENAI_CRED = {'openAiApi': {'id': 'QonAtfkl5CzrA4Of', 'name': 'OpenAI Hospital'}}

w = api('/workflows/' + PARALLEL_ID)
nodes = w['nodes']
conns = w['connections']

# 1) Webhook propio del candidato (no sustituye al principal).
for n in nodes:
    if n['name'] == 'Webchat Agent Inbound':
        n['parameters']['path'] = 'hospital-webchat-hybrid'
        n['webhookId'] = str(uuid.uuid4())

# 2) Añadir carga del directorio completo y el contrato determinista.
pos = {'Parse Intent': (880, 220), 'Retrieve Verified Facts': (1100, 220), 'Build Hybrid Prompt': (1540, 220),
       'Hospital AI Agent': (1760, 220), 'Format Agent Reply': (1980, 220), 'JSON Response': (2200, 220)}
def node(nid, name, ntype, p, x, y, credentials=None, version=1):
    d = {'id': nid, 'name': name, 'type': ntype, 'typeVersion': version, 'position': [x, y], 'parameters': p}
    if credentials: d['credentials'] = credentials
    return d

nodes.append(node('a1b2c3d4-0041-4000-8000-000000000041', 'Load Full Directory', 'n8n-nodes-base.postgres',
                  {'operation': 'executeQuery', 'query': LOAD_FULL_DIRECTORY, 'options': {}}, 1100, -120,
                  {'postgres': {'id': 'c2O1ISzCFcH8XsLT', 'name': 'Postgres hospital demo'}}, 2.6))
nodes.append(node('a1b2c3d4-0042-4000-8000-000000000042', 'Build Directory Contract', 'n8n-nodes-base.code',
                  {'jsCode': BUILD_DIRECTORY_CONTRACT}, 1320, 220, version=2))

# 3) Sustituir el formateo por validación determinista de la respuesta del agente.
for n in nodes:
    if n['name'] == 'Format Agent Reply':
        n['name'] = 'Validate Hybrid Reply'
        n['parameters'] = {'jsCode': VALIDATE_HYBRID_REPLY}
    elif n['name'] == 'Format Guardrail Reply':
        n['parameters'] = {'jsCode': FORM_GUARDRAIL}
    elif n['name'] == 'Parse Intent':
        # Enrutamiento determinista: una sola llamada a OpenAI (solo el agente conversacional).
        n['parameters'] = {'jsCode': PARSE_INTENT_DETERMINISTIC}
    elif n['name'] == 'Build Hybrid Prompt':
        code = n['parameters']['jsCode']
        assert "const contract = $('Build Directory Contract')" not in code
        code = code.replace('const row = $input.first().json || {};',
                            "const row = $('Retrieve Verified Facts').first().json || {};")
        code = code.replace('const evidenceBlock = ', BUILD_PROMPT_ADDITION + '\nconst evidenceBlock = ')
        n['parameters']['jsCode'] = code
    elif n['name'] == 'Retrieve Verified Facts':
        n['parameters']['options']['queryReplacement'] = (
            "={{ [$('Parse Intent').first().json.specialties_csv, "
            "$('Parse Intent').first().json.topics_csv, "
            "$('Parse Intent').first().json.doctor_query] }}"
        )
    elif n['name'] == 'Hospital AI Agent':
        msg = n['parameters']['options']['systemMessage']
        if 'CONTRATO DE DIRECTORIO' not in msg:
            n['parameters']['options']['systemMessage'] = msg.rstrip() + AGENT_RULE_ADDITION
        n['typeVersion'] = 3.1  # Alinear con los agentes del workflow principal
        # Si el modelo falla o expira, continuar hacia la validación y usar evidencia verificada.
        n['onError'] = 'continueRegularOutput'
    elif n['name'] == 'OmniRoute Chat Model':
        # API de OpenAI directa (misma credencial y modelo que el workflow principal).
        n['name'] = 'OpenAI Hospital · Conversación'
        n['typeVersion'] = 1.2
        n['credentials'] = OPENAI_CRED
        n['parameters'] = {
            'model': {'__rl': True, 'value': 'gpt-6-luna', 'mode': 'id'},
            'options': {'timeout': 15000, 'maxRetries': 1}
        }

# Reubicar nodos para que el grafo quede legible.
for name, (x, y) in pos.items():
    for n in nodes:
        if n['name'] == name:
            n['position'] = [x, y]

# 4) Rewiring: Parse Intent -> Load Full Directory -> Retrieve Verified Facts -> Build Directory Contract -> Build Hybrid Prompt
#    y Hospital AI Agent -> Validate Hybrid Reply -> JSON Response
conns.pop('Format Agent Reply', None)
conns.pop('OmniRoute Chat Model', None)
conns.pop('Understand Intent', None)
conns.pop('OpenAI Hospital · Intención', None)
conns['Load Specialties'] = {'main': [[{'node': 'Parse Intent', 'type': 'main', 'index': 0}]]}
conns['Parse Intent'] = {'main': [[{'node': 'Load Full Directory', 'type': 'main', 'index': 0}]]}
conns['Load Full Directory'] = {'main': [[{'node': 'Retrieve Verified Facts', 'type': 'main', 'index': 0}]]}
conns['Retrieve Verified Facts'] = {'main': [[{'node': 'Build Directory Contract', 'type': 'main', 'index': 0}]]}
conns['Build Directory Contract'] = {'main': [[{'node': 'Build Hybrid Prompt', 'type': 'main', 'index': 0}]]}
nodes[:] = [n for n in nodes if n['name'] not in ('Understand Intent', 'OpenAI Hospital · Intención')]
conns['OpenAI Hospital · Conversación'] = {'ai_languageModel': [[{'node': 'Hospital AI Agent', 'type': 'ai_languageModel', 'index': 0}]]}
conns['Hospital AI Agent'] = {'main': [[{'node': 'Validate Hybrid Reply', 'type': 'main', 'index': 0}]]}
conns['Validate Hybrid Reply'] = {'main': [[{'node': 'JSON Response', 'type': 'main', 'index': 0}]]}

candidate = {
    'name': 'Hospital Demo — Webchat Hybrid Candidate',
    'nodes': nodes,
    'connections': conns,
    'settings': {
        'executionOrder': 'v1', 'binaryMode': 'separate',
        'availableInMCP': True, 'saveManualExecutions': False,
        'saveDataErrorExecution': 'none', 'saveDataSuccessExecution': 'none'
    },
    'pinData': {}
}
OUT.write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('candidate written:', OUT, 'nodes:', len(nodes))
