import http from 'node:http';
import {randomBytes} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {isIP} from 'node:net';

const host='hospital.elvindev.com', origin='https://'+host;
const site=process.env.SITE_KEY, secret=process.env.SECRET_KEY;
if(!/^[\w-]{10,100}$/.test(site||'') || !secret || secret.length<16) throw Error('Falta configurar Turnstile');
const page=readFileSync('/app/index.html','utf8');
const gate='<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Asistente virtual · ElvinDev</title><style>body{display:grid;place-items:center;min-height:95vh;font:17px system-ui;color:#103d4c;background:#edf7f7}main{max-width:340px;padding:20px;background:white;border-radius:16px}button{background:#076965;color:white;padding:14px;border:0;border-radius:9px;width:100%;font:inherit}button:disabled{opacity:.5}</style><main><small>ELVINDEV · DEMOSTRACIÓN</small><h2>Asistente virtual del hospital</h2><p>Usa solo datos ficticios. Evita compartir información personal o médica.</p><form action="/verify" method="post"><div class="cf-turnstile" data-size="flexible" data-sitekey="'+site+'" data-action="hospital" data-callback="ready" data-error-callback="retry" data-expired-callback="retry"></div><p role="status" id="notice">Esperando la verificación de Cloudflare…</p><button id="enter" disabled>Entrar al chat</button><p><a href="/">Reintentar verificación</a></p><script>const enterBtn=document.getElementById("enter"),notice=document.getElementById("notice");function ready(){enterBtn.disabled=false;notice.textContent="Verificación lista."}function retry(){enterBtn.disabled=true;notice.textContent="No se completó la verificación. Vuelve a intentarlo."}</script></form></main><script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script></html>';
const limits=new Map(), sessions=new Map();
function allow(key,max,ms){
  let a=limits.get(key);
  if(!a||a.end<=Date.now()) limits.set(key,a={end:Date.now()+ms,n:0});
  return ++a.n<=max;
}
setInterval(()=>{for(const table of [limits,sessions])for(const [key,a] of table)if(a.end<=Date.now())table.delete(key)},60000).unref();
const routes=new Set(['/api/hospital-webchat','/api/hospital-directory','/api/hospital-appointment-request']);
async function handle(req,res){
  function send(status,data={},type='application/json'){
    if(req.url==='/verify' && status>=400){
      const msg=status===429?'Demasiados intentos. Espera un minuto y vuelve a intentarlo.':'No se pudo validar el acceso. Intenta la verificación de nuevo.';
      data=gate.replace('<form ', '<p role="alert">'+msg+'</p><form ');
      type='text/html';
    }
    res.writeHead(status,{'content-type':type+'; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff','x-frame-options':'DENY','referrer-policy':'same-origin','x-robots-tag':'noindex, nofollow','content-security-policy':"default-src 'self'; script-src 'self' 'unsafe-inline' https://challenges.cloudflare.com; style-src 'self' 'unsafe-inline'; frame-src https://challenges.cloudflare.com; connect-src 'self' https://challenges.cloudflare.com; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"});
    res.end(typeof data==='string'?data:JSON.stringify(data));
  }
  const ip=req.headers['cf-connecting-ip'], path=req.url;
  if(req.headers.host!==host||!isIP(ip)) return send(403);
  if(!allow(ip,90,60000)||!allow('all',600,60000))return send(429);
  const sid=req.headers.cookie?.match(/(?:^|; *)__Host-hospital=([a-f0-9]{64})(?:;|$)/)?.[1];
  const session=sessions.get(sid), valid=session?.ip===ip&&session.end>Date.now();
  if(path==='/')console.info('session',!sid?'missing':!session?'unknown':valid?'valid':'changed');
  if(path==='/'&&['GET','HEAD'].includes(req.method))return send(200,valid?page:gate,'text/html');
  if(path==='/verify' && ['GET','HEAD'].includes(req.method)){
    res.setHeader('Location','/');
    return send(303);
  }
  if(!routes.has(path)&&path!=='/verify')return send(404);
  if(path!=='/verify'&&!valid){
    res.setHeader('X-Session-Renew',site);
    return send(403);
  }
  const get=path==='/api/hospital-directory';
  if(req.method!==(get?'GET':'POST'))return send(405);
  if(!get&&req.headers.origin!==origin)return send(403);
  function extend(key,record){
    const seconds=Math.min(3600,Math.ceil((record.deadline-Date.now())/1000));
    record.end=Math.min(record.deadline,Date.now()+seconds*1000);
    res.setHeader('Set-Cookie','__Host-hospital='+key+'; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age='+seconds);
  }
  if(valid&&path!=='/verify')extend(sid,session);
  let body='';
  if(!get){
    req.setEncoding('utf8');
    for await(const part of req){body+=part;if(body.length>4096)return send(413)}
  }
  if(path==='/verify'){
    if(!allow(ip+'verify',8,60000))return send(429);
    const token=new URLSearchParams(body).get('cf-turnstile-response');
    if(!token||token.length>2048)return send(400,gate,'text/html');
    let result;
    for(let i=0;i<2;i++){
      try{
        const response=await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify',{method:'POST',body:new URLSearchParams({secret,response:token,remoteip:ip}),signal:AbortSignal.timeout(11000)});
        result=await response.json();
        break;
      }catch(e){
        if(!['EAI_AGAIN','ENOTFOUND'].includes(e.cause?.code))break;
      }
    }
    if(!result)return send(503);
    if(result.success!==true||result.hostname!==host||result.action!=='hospital')return send(403,gate,'text/html');
    const key=randomBytes(32).toString('hex');
    const record={ip,deadline:Date.now()+4*3600000};
    sessions.set(key,record);
    extend(key,record);
    if(req.headers.accept==='application/json')return send(200,{verified:true});
    res.setHeader('Location','/');
    return send(303);
  }
  let payload;
  const chat=path==='/api/hospital-webchat';
  if(!get){
    if(req.headers['content-type']?.split(';')[0]!=='application/json')return send(415);
    let d;
    try{d=JSON.parse(body)}catch{return send(400)}
    if(!d||Object.values(d).some(x=>typeof x!=='string'))return send(400);
    if(chat){
      if(!d.message?.trim()||d.message.length>700||!(/^[\w-]{8,80}$/).test(d.sessionId||''))return send(400);
      if(!allow(ip+'chat',12,60000)||!allow('chat',250,86400000))return send(429);
      payload={message:d.message,channel:'web',sessionId:d.sessionId};
    }else{
      const {specialty,doctor,requested_date,requested_time}=d;
      if(!specialty||specialty.length>120||doctor==null||doctor.length>150||!/^\d{4}-\d\d-\d\d$/.test(requested_date)||!/^(?:(?:0[89]|1[0-5]):(?:00|30)|16:00)$/.test(requested_time))return send(400);
      if(!allow(ip+'book',3,3600000)||!allow('book',30,86400000))return send(429);
      const catalog=await fetch('http://127.0.0.1:5678/webhook/hospital-directory',{redirect:'error',signal:AbortSignal.timeout(5000)}).then(r=>r.json());
      if(!catalog.directory.some(x=>x.specialty===specialty&&(!doctor||x.doctors.includes(doctor))))return send(400);
      payload={specialty,doctor,requested_date,requested_time,demo_name:'Paciente Demo',demo_contact:'8090000000',demo_email:''};
    }
  }
  const r=await fetch('http://127.0.0.1:5678/webhook/'+path.slice(5),{method:req.method,headers:{'content-type':'application/json'},body:JSON.stringify(payload),redirect:'error',signal:AbortSignal.timeout(50000)});
  if(!r.ok)return send(r.status===400?400:502);
  const {directory,reply,action,specialty,requestId,status}=await r.json();
  return send(200,get?{directory:directory.map(({specialty,doctors})=>({specialty,doctors}))}:chat?{reply,action,specialty}:{requestId,status});
}
http.createServer({requestTimeout:15000,headersTimeout:10000},(req,res)=>handle(req,res).catch(()=>{res.writeHead(502);res.end()})).listen(18086,'127.0.0.1');
