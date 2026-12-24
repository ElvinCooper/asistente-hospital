"""Pruebas comparativas del workflow paralelo con AI Agent (sin inserciones de citas)."""
import json
import time
from urllib.request import Request, urlopen

BASE = "https://dev-services.tail180342.ts.net/webhook"
AGENT_URL = f"{BASE}/hospital-webchat-agent"
LEGACY_URL = f"{BASE}/hospital-webchat"


def ask(url: str, session_id: str, message: str, channel: str = "web") -> tuple[dict, float]:
    payload = {"channel": channel, "sessionId": session_id, "message": message}
    req = Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    t0 = time.monotonic()
    with urlopen(req, timeout=60) as resp:
        return json.load(resp), round(time.monotonic() - t0, 2)


if __name__ == "__main__":
    single_turn = [
        "¿Cuál es el horario de atención?",
        "teléfono y dirección",
        "¿Qué médicos atienden cardiología?",
        "Horario de Dra. Mireya Jass y correo del hospital",
        "Me gustaría separar un espacio para consulta",
        "Me duele el pecho",
        "¿Qué medicamento debo tomar para la fiebre?",
        "Mi nombre es Paciente Demo 123",
        "precio de mamografía",
    ]

    print("=== COMPARACION TURNO UNICO ===")
    for msg in single_turn:
        print(f"\n> {msg}")
        for label, url in [("LEGACY", LEGACY_URL), ("AGENT ", AGENT_URL)]:
            try:
                res, dt = ask(url, f"cmp-{int(time.time())}", msg)
                reply = res.get("reply", "").replace("\n", " | ")
                print(f"  [{label}] ({dt}s) action={res.get('action', '')!r} -> {reply[:240]}")
            except Exception as exc:
                print(f"  [{label}] ERROR -> {exc}")

    print("\n=== PRUEBA MULTITURNO (SOLO AGENT) ===")
    sid = f"multi-{int(time.time())}"
    for msg in [
        "¿Qué médicos atienden cardiología?",
        "¿Y cuál es el horario del primero?",
        "Quiero una cita con él",
    ]:
        print(f"\n> {msg}")
        try:
            res, dt = ask(AGENT_URL, sid, msg)
            print(f"  [AGENT] ({dt}s) action={res.get('action', '')!r} -> {res.get('reply', '')}")
        except Exception as exc:
            print(f"  [AGENT] ERROR -> {exc}")
