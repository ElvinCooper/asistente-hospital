import assert from 'node:assert/strict';
import http from 'node:http';

const PORT = Number(process.env.PORT || 18087);
const seen = [];
const realFetch = global.fetch;
global.fetch = async (url, opts = {}) => {
  seen.push({ url, body: opts.body ? JSON.parse(opts.body) : undefined });
  if (url.endsWith('/webhook/hospital-webchat-agent')) {
    return Response.json({ ok: true, sessionId: 'demo-session', reply: 'Horario publicado: 8:00 a. m.', mode: 'demo', action: '' });
  }
  if (url.endsWith('/webhook/hospital-directory')) {
    return Response.json({ directory: [{ specialty: 'Pediatría', doctors: ['Dra. Ana Ejemplo'] }] });
  }
  if (url.endsWith('/webhook/hospital-appointment-request')) {
    return Response.json({ requestId: 'demo-1', status: 'simulada_pendiente' });
  }
  return Response.json({}, { status: 404 });
};
await import('./server.mjs');

function call(path, body) {
  return new Promise((resolve, reject) => {
    const req = http.request({ hostname: '127.0.0.1', port: PORT, path, method: body ? 'POST' : 'GET', headers: body ? { 'content-type': 'application/json' } : {} }, res => {
      let data = '';
      res.on('data', b => data += b);
      res.on('end', () => resolve({ code: res.statusCode, data, headers: res.headers }));
    });
    req.on('error', reject);
    req.end(body);
  });
}

assert.match((await call('/')).data, /Prueba · AI Agent/);
assert.equal((await call('/healthz')).code, 200);
assert.equal((await call('/api/hospital-webchat', '{}')).code, 400);
assert.equal((await call('/api/hospital-webchat', JSON.stringify({ sessionId: 'demo-session', message: '¿Cuál es el horario?' }))).code, 200);
assert.equal(seen.at(-1).url, 'http://127.0.0.1:5678/webhook/hospital-webchat-agent');
assert.equal((await call('/webhook/hospital-webchat-agent', '{}')).code, 404);
assert.equal((await call('/api/hospital-directory')).code, 200);
assert.equal((await call('/api/hospital-appointment-request', JSON.stringify({ specialty: 'Pediatría', doctor: '', requested_date: '2027-01-15', requested_time: '10:00', demo_name: 'Paciente Real', demo_contact: '8091112222' }))).code, 200);
assert.equal(seen.at(-1).body.demo_contact, '8090000000');
assert.equal(seen.at(-1).body.demo_name, 'Paciente Demo');
for (const path of ['/server.mjs', '/test.mjs', '/api/../admin']) assert.equal((await call(path)).code, 404);
assert((await call('/')).headers['content-security-policy'].includes("frame-ancestors 'none'"));
console.log('OK: ruta agente, validación, directorio, cita sintética, cabeceras y rutas cerradas');
process.exit(0);
