"""Puente temporal de modelo para el agente conversacional (1 sola llamada).

Cambia únicamente el subnodo ai_languageModel conectado a 'Hospital AI Agent':
  --provider gemini  -> Google Gemini Api (free tier, puente temporal)
  --provider openai  -> OpenAI Hospital (gpt-6-luna, destino definitivo)

No toca guardrails, SQL, contrato de directorio ni post-validación.

Uso:
  python3 ops/hybrid-migration/bridge_model.py --workflow candidate --provider gemini
  python3 ops/hybrid-migration/bridge_model.py --workflow main --provider gemini
  python3 ops/hybrid-migration/bridge_model.py --workflow main --provider openai
"""
import argparse
import datetime
import json
import pathlib
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:5678/api/v1"
MAIN_ID = "1Et8GIjx7n1dIs6I"
HERE = pathlib.Path(__file__).parent
BACKUPS = HERE / "backups"

PROVIDERS = {
    "openai": {
        "name": "OpenAI Hospital · Conversación",
        "type": "@n8n/n8n-nodes-langchain.lmChatOpenAi",
        "typeVersion": 1.2,
        "credentials": {"openAiApi": {"id": "QonAtfkl5CzrA4Of", "name": "OpenAI Hospital"}},
        "parameters": {
            "model": {"__rl": True, "value": "gpt-6-luna", "mode": "id"},
            "options": {"timeout": 15000, "maxRetries": 1},
        },
    },
    "gemini": {
        "name": "Google Gemini · Conversación (puente)",
        "type": "@n8n/n8n-nodes-langchain.lmChatGoogleGemini",
        "typeVersion": 1.2,
        "credentials": {"googlePalmApi": {"id": "VXojKz8cNzoLAgNF", "name": "Google Gemini Api"}},
        "parameters": {
            "modelName": "models/gemini-3.5-flash-lite",
            "options": {"timeout": 15000, "maxRetries": 1},
        },
    },
}


def api(method, path, payload=None):
    key = (pathlib.Path.home() / ".config/opencode/secrets/n8n_api_key").read_text().strip()
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        method=method,
        headers={"X-N8N-API-KEY": key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r) if r.status != 204 else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path}: {e.code} {e.read().decode()[:400]}")


def backup(wid, label):
    BACKUPS.mkdir(exist_ok=True)
    w = api("GET", "/workflows/" + wid)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = BACKUPS / f"{label}-bridge-{stamp}.json"
    snap = {k: w.get(k) for k in ("name", "nodes", "connections", "settings", "pinData") if k in w}
    path.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("backup:", path.name)


def swap(wid, provider):
    spec = PROVIDERS[provider]
    w = api("GET", "/workflows/" + wid)
    nodes = w["nodes"]
    conns = w["connections"]
    agent = next(n for n in nodes if n["name"] == "Hospital AI Agent")
    old_name = next(
        (src for src, links in conns.items()
         if any(l.get("node") == "Hospital AI Agent" and l.get("type") == "ai_languageModel"
                for group in links.get("ai_languageModel", []) for l in group)),
        None,
    )
    if not old_name:
        raise SystemExit("No hay subnodo ai_languageModel conectado a Hospital AI Agent")
    old = next(n for n in nodes if n["name"] == old_name)
    new_node = {
        "id": old["id"],
        "name": spec["name"],
        "type": spec["type"],
        "typeVersion": spec["typeVersion"],
        "position": old["position"],
        "parameters": json.loads(json.dumps(spec["parameters"])),
        "credentials": json.loads(json.dumps(spec["credentials"])),
    }
    nodes[:] = [new_node if n["name"] == old_name else n for n in nodes]
    if old_name in conns:
        conns.pop(old_name)
    conns[new_node["name"]] = {
        "ai_languageModel": [[{"node": "Hospital AI Agent", "type": "ai_languageModel", "index": 0}]]
    }
    api("PUT", "/workflows/" + wid, {k: w[k] for k in ("name", "nodes", "connections", "settings", "pinData") if k in w})
    res = api("POST", "/workflows/" + wid + "/activate")
    print(f"{wid}: {old_name} -> {new_node['name']} ({provider}) | active={res.get('active')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workflow", choices=["main", "candidate", "both"], default="main")
    ap.add_argument("--provider", choices=["gemini", "openai"], required=True)
    args = ap.parse_args()
    targets = []
    if args.workflow in ("main", "both"):
        targets.append(("main", MAIN_ID))
    if args.workflow in ("candidate", "both"):
        targets.append(("candidate", (HERE / "candidate_id.txt").read_text().strip()))
    for label, wid in targets:
        backup(wid, label)
        swap(wid, args.provider)


if __name__ == "__main__":
    main()
