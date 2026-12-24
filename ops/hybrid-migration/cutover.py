"""Corte y rollback del webhook principal hacia el workflow híbrido.

No toca credenciales ni secretos; solo intercambia nodes/connections/settings del
workflow principal (1Et8GIjx7n1dIs6I) usando la API oficial de n8n.

Uso:
  python3 ops/hybrid-migration/cutover.py status
  python3 ops/hybrid-migration/cutover.py apply --yes
  python3 ops/hybrid-migration/cutover.py rollback --yes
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
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path}: {e.code} {e.read().decode()[:400]}")


def snapshot():
    w = api("GET", "/workflows/" + MAIN_ID)
    return {k: w.get(k) for k in ("name", "nodes", "connections", "settings", "pinData") if k in w}


def backup():
    BACKUPS.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = BACKUPS / f"main-{stamp}.json"
    snap = snapshot()
    path.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("backup:", path, "nodes:", len(snap["nodes"]))
    return snap, path


def put_main(snap):
    api("PUT", "/workflows/" + MAIN_ID, snap)
    res = api("POST", "/workflows/" + MAIN_ID + "/activate")
    print("principal activo:", res.get("active"), "nodos:", len(res.get("nodes", [])))


def apply_main():
    old, path = backup()
    old_wh = next(n for n in old["nodes"] if n["type"].endswith(".webhook"))
    candidate = json.loads((HERE / "candidate.json").read_text(encoding="utf-8"))
    for n in candidate["nodes"]:
        if n["type"].endswith(".webhook"):
            n["parameters"]["path"] = old_wh["parameters"]["path"]
            n["webhookId"] = old_wh.get("webhookId")
    candidate["name"] = old["name"]
    candidate.pop("active", None)
    put_main(candidate)
    print("corte aplicado; respaldo en", path.name)
    print("verificar: python3 tests/hybrid_contract.py --url http://127.0.0.1:5678/webhook/hospital-webchat")
    print("rollback: python3 ops/hybrid-migration/cutover.py rollback --yes")


def rollback(backup_file=None):
    if backup_file:
        snap = json.loads(pathlib.Path(backup_file).read_text(encoding="utf-8"))
    else:
        files = sorted(BACKUPS.glob("main-*.json"))
        if not files:
            raise SystemExit("No hay respaldos en " + str(BACKUPS))
        snap = json.loads(files[-1].read_text(encoding="utf-8"))
        print("restaurando:", files[-1].name)
    put_main(snap)


def status():
    for label, wid in [("principal", MAIN_ID)]:
        w = api("GET", "/workflows/" + wid)
        wh = [n["parameters"]["path"] for n in w["nodes"] if n["type"].endswith(".webhook")]
        print(label, w["id"], "active=", w["active"], "webhooks=", wh, "nodes=", len(w["nodes"]))
    cid_file = HERE / "candidate_id.txt"
    if cid_file.exists():
        cid = cid_file.read_text().strip()
        w = api("GET", "/workflows/" + cid)
        wh = [n["parameters"]["path"] for n in w["nodes"] if n["type"].endswith(".webhook")]
        print("candidato", w["id"], "active=", w["active"], "webhooks=", wh, "nodes=", len(w["nodes"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["status", "backup", "apply", "rollback"])
    ap.add_argument("--yes", action="store_true", help="Confirma escritura en el workflow principal")
    ap.add_argument("--file", help="Respaldo concreto para rollback")
    args = ap.parse_args()
    if args.command == "status":
        status()
    elif args.command == "backup":
        backup()
    elif args.command == "apply":
        if not args.yes:
            raise SystemExit("Se requiere --yes para aplicar el corte")
        apply_main()
    elif args.command == "rollback":
        if not args.yes:
            raise SystemExit("Se requiere --yes para restaurar")
        rollback(args.file)


if __name__ == "__main__":
    main()
