import assert from 'node:assert/strict';
import http from 'node:http';
const host='hospital.elvindev.com',origin='https://'+host;
process.env.SITE_KEY='test-site-key';
process.env.SECRET_KEY='test-secret-for-mocks';
const real=global.fetch;
global.fetch=async (url,opts)=>{
 if(url.startsWith('https://challenges.cloudflare.com/'))return Response.json({success:true,hostname:opts.body.get('response')==='valid'?host:'other',action:'hospital'});
 assert(!url.includes('appointment'));
 return real(url,opts);
};
await import('./server.mjs');
let cookie='';
function call(path,body,extra={}){
 return new Promise((resolve,reject)=>{
 const r=http.request({hostname:'127.0.0.1',port:18086,path,method:body?'POST':'GET',headers:{host,origin,cookie,'cf-connecting-ip':'192.0.2.1','content-type':'application/json',...extra}},res=>{
 let data='';res.on('data',b=>data+=b);res.on('end',()=>resolve({data,code:res.statusCode,headers:res.headers}));
 });r.on('error',reject);r.end(body);
 });
}
assert.match((await call('/')).data,/cf-turnstile/);
assert.equal((await call('/api/hospital-directory')).code,403);
assert.equal((await call('/verify','cf-turnstile-response=wrong')).code,403);
const v=await call('/verify','cf-turnstile-response=valid');
assert.equal(v.code,303);cookie=v.headers['set-cookie'][0].split(';')[0];
const changed=await call('/api/hospital-directory',null,{'cf-connecting-ip':'192.0.2.2'});
assert.equal(changed.code,403);
assert.equal(changed.headers['x-session-renew'],process.env.SITE_KEY);
const renewed=await call('/verify','cf-turnstile-response=valid',{accept:'application/json'});
assert.equal(JSON.parse(renewed.data).verified,true);
cookie=renewed.headers['set-cookie'][0].split(';')[0];
const page=(await call('/')).data;
assert(!page.includes('tail180342'));assert(page.includes('/api/hospital-webchat'));
new Function(page.split('<script>')[1].split('</script>')[0]);
for(const path of ['/rest/workflows','/webhook/hospital-webchat','/api/../admin','/server.mjs'])assert.equal((await call(path)).code,404);
assert.equal((await call('/api/hospital-appointment-request','{}')).code,400);
assert(JSON.parse((await call('/api/hospital-directory')).data).directory.length);
const chat=await call('/api/hospital-webchat',JSON.stringify({message:'Tienen medicos para ninos?',sessionId:'demo-public-chat'}));
assert.match(JSON.parse(chat.data).reply,/Pediatr/i);
assert.match(chat.headers['set-cookie'][0],/Max-Age=3600/);
for(let i=0;i<90;i++)await call('/missing');
assert.equal((await call('/')).code,429);
console.log('OK: gate, hostname, session, UI, paths, invalid booking, directory, chat, rate limit');
process.exit(0);
