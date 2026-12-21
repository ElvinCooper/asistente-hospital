"""Pruebas del webhook privado con datos sintéticos. Sin inserciones de citas."""
import json
from urllib.request import Request, urlopen

URL = "https://dev-services.tail180342.ts.net/webhook/hospital-webchat"
for message, expected in [
    ("¿Cuál es el horario de atención?", "8:00"),
    ("consultas extendidas", "6:00"),
    ("seguros", "349-0022"),
    ("emergencias", "24 horas"),
    ("qué medicamento", "profesional"),
    ("solicitar una cita", "simulada"),
    ("mapa", "Circunvalación"),
    ("numero para marcar", "349-0022"),
    ("cuando atienden", "8:00"),
    ("pedir turno", "simulada"),
    ("quiero escribirles", "info@"),
    ('¿Qué médicos atienden cardiología?', 'Marcos Edismar'),
    ('pediatras', 'José Leonardo'),
    ('Dra. Mireya Jass', 'Dermatología'),
    ('neurologia', 'No encontré perfiles'),
    ('¿Hacen rayos X?', 'Rayos X'),
    ('servicios', 'Banco de sangre'),
    ('especialidades', 'Urología'),
    ('horario de cardiología', 'no confirma'),
    ('precio de mamografía', 'No tengo información'),
    ('emergencia pediatría', '24 horas'),
    ("Horario del Dr. Marcos Edismar Santillan", "Cardiología"),
    ("Marcos Santillán", "profesional te refieres"),
    ("Dra. No Existe", "nombre y el apellido"),
    ("directorio", "especialidad"),
    ("teléfono y dirección", "Circunvalación"),
    ("correo y horario de consultas", "8:00"),
    ("ubicación, teléfono y correo", "info@"),
    ("emergencia horario y teléfono", "24 horas"),
    ("horario de Dra. Mireya Jass y dirección y correo", "Circunvalación"),
    ("horario de Dr. Ruber Alexander Medina Mota y teléfono", "349-0022"),
    ("horario y correo de Dra. Desconocida", "nombre y el apellido"),
    ("emergencia horario Dra. Mireya Jass y teléfono", "24 horas"),
    ("¿En qué zona se encuentran?", "Circunvalación"),
    ("Necesito comunicarme por voz", "349-0022"),
    ("¿A qué hora empiezan a recibir pacientes?", "8:00"),
    ("Me gustaría separar un espacio para consulta", "simulada"),
    ("¿Qué áreas médicas tienen?", "Urología"),
    ("¿Qué tipos de estudios realizan?", "Rayos X"),
    ("¿Me puedes orientar?", "Qué información buscas"),
    ("¿Cómo envío un mensaje?", "Qué información buscas"),
    ("Me duele el pecho", "24 horas"),
    ("Mi nombre es Paciente Demo 123", "No encuentro"),
    ("xyz", "No encuentro"),
]:
    data = dict(channel="web", sessionId="demo-check", message=message)
    request = Request(URL, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        result = json.load(response)
        answer = result["reply"]
        assert result["sessionId"] == data["sessionId"]
        assert result.get("action") == ("offer_appointment" if message == "Me gustaría separar un espacio para consulta" else ""), (message, result.get("action"))
    assert expected in answer and "Recomendar" not in answer and "No afirmar" not in answer
    if expected == "8:00":
        assert "emergencia" not in answer.lower()
    counts = {'especialidades': 28, 'servicios': 9, '¿Qué médicos atienden cardiología?': 3, 'pediatras': 7}
    if message in counts:
        items = [line[2:] for line in answer.splitlines() if line.startswith('• ')]
        assert len(items) == len(set(items)) == counts[message], (message, items)
        assert all(item.strip() and ',' not in item for item in items)
        assert '\n\nPara confirmar' in answer
        print(answer[:145])
    if message in ('mapa', 'Dra. Mireya Jass', 'neurologia'):
        assert '• ' not in answer
    assert "http" not in answer
    if message in ("Dra. Mireya Jass","Horario del Dr. Marcos Edismar Santillan"):
        assert "lunes a viernes" in answer and "8:00" in answer and "5:00" in answer
        assert "Medicina Interna" not in answer and "disponibilidad" in answer
    if message == "teléfono y dirección":
        assert answer.index("349-0022") < answer.index("Circunvalación")
    if message == "correo y horario de consultas":
        assert answer.index("info@") < answer.index("8:00")
    if message == "ubicación, teléfono y correo":
        assert answer.count("• ") == 3
        assert answer.index("Circunvalación") < answer.index("349-0022") < answer.index("info@")
    if message == "emergencia horario y teléfono":
        assert "8:00" not in answer
    if message.startswith("horario de Dr"):
        assert "Horario de consulta publicado" in answer and "8:00" in answer
        assert "hospital" in answer and "disponibilidad" in answer
        if "Mireya" in message:
            assert "Mireya" in answer and "info@" in answer
        else:
            assert "Ruber" in answer and "• " in answer
    if "Desconocida" in message or message.startswith("emergencia horario Dra."):
        assert "8:00" not in answer and "info@" not in answer
    print("OK", message)
