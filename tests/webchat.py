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
    ("xyz", "No encuentro"),
]:
    data = dict(channel="web", sessionId="demo-check", message=message)
    request = Request(URL, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        answer = json.load(response)["reply"]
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
    print("OK", message)
