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
    ("xyz", "No encuentro"),
]:
    data = dict(channel="web", sessionId="demo-check", message=message)
    request = Request(URL, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=15) as response:
        answer = json.load(response)["reply"]
    assert expected in answer and "Recomendar" not in answer and "No afirmar" not in answer
    if expected == "8:00":
        assert "emergencia" not in answer.lower()
    print("OK", message)
