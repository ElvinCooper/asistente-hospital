// Prueba local. No llama a Meta, n8n ni Supabase.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const file=process.argv[2]||path.join(__dirname,'../workflows/hospital-whatsapp-inbound.json');
const workflow=JSON.parse(fs.readFileSync(file,'utf8'));
const make=name=>new Function('$json','$','$getWorkflowStaticData',workflow.nodes.find(n=>n.name===name).parameters.jsCode);
const before=make('Interpretar mensaje y recuperar contexto'),after=make('Preparar respuesta para WhatsApp');
const state={};
function input(text,id='a'){
  return before({senderHash:id.repeat(64)},()=>({item:{json:{text}}}),()=>state).json;
}
function output(context,reply,specialty=''){
  return after({reply,specialty},()=>({item:{json:context}}),()=>state).json.reply;
}
assert.match(input('¡Hola!').reply,/Hola/);
assert.match(input('Buenas noches').reply,/Buenas noches/);
const list=output(input('¿Tienen médicos para niños?'),'• Dra. Ana Ejemplo\n• Dr. Luis Prueba','Pediatría');
assert.match(list,/2\. Dr. Luis/);
assert.match(input('2','b').reply,/especialidad/);
for(const q of ['El segundo','2','¿Y el horario de la segunda?','el último'])assert.equal(input(q).message,'horario de Dr. Luis Prueba');
output(input('2'),'Dr. Luis Prueba · Pediatría');
assert.match(input('¿Y mañana?').reply,/agenda en tiempo real/);
assert.match(input('¿Cuál es su horario?').message,/Luis/);
const one=output(input('¿Y para el estómago?'),'• Dra. Mía Prueba','Gastroenterología');
assert.match(one,/su horario/);
assert.equal(input('Sí, por favor').message,'horario de Dra. Mía Prueba');
assert.equal(input('la anterior').message,'Pediatría');
assert.match(input('Excelente, gracias').reply,/gusto/);
assert.match(input('Ok').reply,/acuerdo/);
assert.equal(input('Ok, ¿y dónde están?').message,'Ok, ¿y dónde están?');
assert.equal(input('¿Qué medicamento tomar?').message,'¿Qué medicamento tomar?');
assert.equal(JSON.stringify(state).includes('estómago'),false);
state.waSessions['a'.repeat(64)].until=0;
assert.match(input('la primera').reply,/especialidad/);
assert.deepEqual(state.waSessions,{});
console.log('OK: saludos, selección, horarios, cambios de tema, aislamiento y caducidad.');

output(input('Pediatría'),'• Dra. Ana Pérez\n• Dra. Ana Díaz\n• Dra. Glendy Prueba','Pediatría');
output(input('La numero 3'),'Dra. Glendy Prueba · Pediatría');
assert.match(input('entonces tiene disponibilidad para mañana?').reply,/mañana con la Dra. Glendy/);
assert.match(input('me referia a la Dra Glendy').reply,/mañana con la Dra. Glendy/);
assert.match(input('me refería a la Dra. Ana').reply,/1\. Dra.*\n2\. Dra/);
assert.match(input('2').reply,/mañana con la Dra. Ana Díaz/);
assert.match(input('y su horario?').message,/Ana Díaz/);
console.log('OK: disponibilidad, nombres parciales y aclaraciones.');

for(const question of ['Tengo un niño de 5 años, ¿tienen médicos para atenderlo?','medicos para niños','Tengo una niña de 8 meses, ¿hay una doctora para verla?','¿Y pediatras?','Busco un médico para mi hijo de cinco años'])assert.equal(input(question).message,'Pediatría');
for(const question of ['Mi niño tiene fiebre, ¿qué medicamento le doy?','¿Tienen médicos del estómago para niños?','¿Cuánto cuesta una consulta para niños?','¿Aceptan seguro para niños?','Tengo un niño de 5 años con dolor, ¿tienen médicos para atenderlo?','Gracias, ¿dónde están?'])assert.equal(input(question).message,question);
assert.match(input('- Excelente, muchas gracias por la información.\n- Feliz noche.').reply,/feliz noche/);
assert.equal(state.waSessions['a'.repeat(64)],undefined);
console.log('OK: búsquedas pediátricas, contexto clínico y despedida combinada.');

output(input('Pediatría'),'• Dra. Ana Pérez\n• Dra. Ana Díaz\n• Dra. Glendy Ejemplo','Pediatría');
assert.equal(input('¿A qué hora atiende la número 3?').selected,'Dra. Glendy Ejemplo');
assert.match(input('¿Y la Dra. Ana?').reply,/Pérez[\s\S]+Díaz/);
assert.equal(input('La de apellido Díaz, por favor').selected,'Dra. Ana Díaz');
output(input('2'),'Dra. Ana Díaz · Pediatría');
assert.match(input('¿Y ella atiende mañana?').reply,/mañana con la Dra. Ana Díaz/);
assert.match(input('¿Tiene cupo la número 3 para mañana?').reply,/mañana con la Dra. Glendy/);
assert.equal(input('¿Qué días consulta la Dra. Pérez?').selected,'Dra. Ana Pérez');
assert.match(input('¿A qué hora atiende la número 9?').reply,/no aparece/);
assert.match(input('¿A qué hora atiende la número 3?','b').reply,/especialidad/);
assert.equal(input('¿A qué hora abre el hospital?').message,'¿A qué hora abre el hospital?');
console.log('OK: referencias dentro de preguntas, apellidos, cupos y horarios.');

output(input('2'),'Dra. Ana Díaz · Pediatría');
assert.equal(input('¿Cuál es su horario y dónde queda el hospital?').message,'horario de Dra. Ana Díaz y dirección');
assert.match(input('¿Y hay cupo con ella este viernes?').reply,/este viernes.*Ana Díaz/);
assert.equal(input('¿Qué días consulta la primera y cuál es el teléfono?').message,'horario de Dra. Ana Pérez y teléfono');
assert.equal(input('¿Me da la dirección y el horario de la número 3?').selected,'Dra. Glendy Ejemplo');
assert.equal(input('¿Cuál es el horario general del hospital?').selected,'');
console.log('OK: horarios combinados, dirección y días concretos.');
assert.match(input("Quiero cita el sábado").reply,/No hay citas/);
assert.match(input("Quiero cita el domingo").reply,/No hay citas/);
assert.match(input("Cita el 4 de enero de 2027").reply,/es feriado/);
assert.match(input("Cita el 6 de enero de 2027 a las 5:01 pm").reply,/fuera del horario/);
console.log("OK: calendario de citas");
for(const msg of ["puede ser para el 4 enero del 2027","¿Podría ser el 04/01/2027?","Mejor el 4 de enero de 2027"]) assert.match(input(msg).reply,/04.01.2027 es feriado/);
assert.match(input("¿Puede ser para el domingo?").reply,/No hay citas/);
assert.match(input("Me sirve el 6 de enero de 2027").reply,/es laborable/);
console.log("OK: propuestas de fecha sin repetir cita");
