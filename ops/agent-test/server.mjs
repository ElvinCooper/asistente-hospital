import http from 'node:http';
import { readFileSync } from 'node:fs';
import { isIP } from 'node:net';

// Servicio privado de prueba para el workflow paralelo (AI Agent).
// Escucha solo en 127.0.0.1; el acceso remoto se hace por Tailscale Serve.
const PORT = Number(process.env.PORT || 18087);
const HOST = '127.0.0.1';
const N8N = process.env.N8N_URL || 'http://127.0.0.1:5678';
const AGENT = '/webhook/hospital-webchat-agent';
const page = readFileSync(new URL('./index.html', import.meta.url), 'utf8');
const nonces = new Map(), sessions = new Map();

function allow(table, key, max, ms) {
  const now = Date.now();
  let e = table.get(key);
  if (!e || e.end <= now) table.set(key, e = { end: now + ms, n: 0 });
  return ++e.n <= max;
}
setInterval(() => {
  const now = Date.now();
  for (const t of [nonces, sessions]) for (const [k, v] of t) if (v.end <= now) t.delete(k);
}, 60000).unref();

const headers = {
  'content-type': 'application/json; charset=utf-8',
  'cache-control': 'no-store',
  'x-content-type-options': 'nosniff',
  'x-frame-options': 'DENY',
  'referrer-policy': 'same-origin',
  'x-robots-tag': 'noindex, nofollow',
  'content-security-policy': "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
};

function send(res, status, data = {}, type) {
  res.writeHead(status, { ...headers, ...(type ? { 'content-type': type } : {}) });
  res.end(typeof data === 'string' ? data : JSON.stringify(data));
}

async function upstream(path, payload) {
  const r = await fetch(N8N + path, {
    method: payload === undefined ? 'GET' : 'POST',
    headers: payload === undefined ? {} : { 'content-type': 'application/json' },
    body: payload === undefined ? undefined : JSON.stringify(payload),
    redirect: 'error',
    signal: AbortSignal.timeout(50000)
  });
  if (!r.ok) return { status: r.status === 400 ? 400 : 502, body: {} };
  return { status: 200, body: await r.json() };
}

async function handle(req, res) {
  const url = new URL(req.url, 'http://' + (req.headers.host || HOST));
  const path = url.pathname;
  const ip = req.socket.remoteAddress || '';

  if (!allow(nonces, ip, 120, 60000) || !allow(nonces, 'all', 600, 60000)) return send(res, 429, { ok: false, error: 'Demasiadas solicitudes.' });

  if (path === '/' && (req.method === 'GET' || req.method === 'HEAD')) {
    return send(res, 200, req.method === 'HEAD' ? '' : page, 'text/html; charset=utf-8');
  }
  if (path === '/healthz' && req.method === 'GET') return send(res, 200, { ok: true, mode: 'agent-parallel-test' });

  if (path === '/api/hospital-directory' && req.method === 'GET') {
    const r = await upstream('/webhook/hospital-directory');
    return send(res, r.status, r.status === 200 ? { directory: r.body.directory || [] } : { ok: false });
  }

  let body;
  if (path === '/api/hospital-webchat' || path === '/api/hospital-appointment-request') {
    if (req.method !== 'POST') return send(res, 405, { ok: false });
    if (req.headers['content-type']?.split(';')[0] !== 'application/json') return send(res, 415, { ok: false });
    let raw = '';
    req.setEncoding('utf8');
    for await (const chunk of req) { raw += chunk; if (raw.length > 4096) return send(res, 413, { ok: false }); }
    try { body = JSON.parse(raw); } catch { return send(res, 400, { ok: false }); }
    if (!body || typeof body !== 'object' || Object.values(body).some(v => typeof v !== 'string')) return send(res, 400, { ok: false });
  } else {
    return send(res, 404, { ok: false });
  }

  if (path === '/api/hospital-webchat') {
    if (!body.message?.trim() || body.message.length > 700 || !/^[\w-]{8,80}$/.test(body.sessionId || '')) return send(res, 400, { ok: false, error: 'sessionId y message son obligatorios.' });
    if (!allow(nonces, 'chat', 250, 86400000)) return send(res, 429, { ok: false });
    const r = await upstream(AGENT, { channel: 'web', sessionId: body.sessionId, message: body.message });
    if (r.status !== 200) return send(res, r.status, { ok: false });
    return send(res, 200, { reply: String(r.body.reply || ''), action: String(r.body.action || ''), specialty: String(r.body.specialty || '') });
  }

  // Solicitud de cita simulada: el proxy inyecta datos sintéticos, nunca del visitante.
  const { specialty, doctor = '', requested_date, requested_time } = body;
  if (!specialty || specialty.length > 120 || doctor.length > 150 || !/^\d{4}-\d\d-\d\d$/.test(requested_date || '') || !/^(?:(?:0[89]|1[0-5]):(?:00|30)|16:00)$/.test(requested_time || '')) {
    return send(res, 400, { ok: false, error: 'Solicitud inválida.' });
  }
  const r = await upstream('/webhook/hospital-appointment-request', { specialty, doctor, requested_date, requested_time, demo_name: 'Paciente Demo', demo_contact: '8090000000', demo_email: '' });
  if (r.status !== 200) return send(res, r.status, { ok: false });
  return send(res, 200, { requestId: r.body.requestId, status: r.body.status });
}

http.createServer({ requestTimeout: 55000, headersTimeout: 10000 }, (req, res) => {
  handle(req, res).catch(() => { try { send(res, 502, { ok: false }); } catch {} });
}).listen(PORT, HOST, () => console.info('hospital-agent-test listening', HOST + ':' + PORT, '->', AGENT));
