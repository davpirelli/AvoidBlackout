"""Piccolo client per l'HA di test (usa il refresh token in dev/.ha_token).

Uso:
  python3 dev/hactl.py states [filtro]          # elenca stati (+attributi con -a)
  python3 dev/hactl.py call dominio.servizio '{"entity_id": "switch.forno"}'
  python3 dev/hactl.py events                   # stream eventi (ws non incluso: usa logbook)
"""
import json
import os
import sys
import urllib.parse
import urllib.request

BASE = "http://localhost:8123"
HERE = os.path.dirname(os.path.abspath(__file__))


def token() -> str:
    refresh = open(os.path.join(HERE, ".ha_token")).read().strip()
    data = urllib.parse.urlencode(
        {"grant_type": "refresh_token", "refresh_token": refresh, "client_id": BASE + "/"}
    ).encode()
    return json.loads(urllib.request.urlopen(BASE + "/auth/token", data).read())["access_token"]


def api(path, payload=None, tok=None):
    req = urllib.request.Request(
        BASE + path,
        json.dumps(payload).encode() if payload is not None else None,
        {"Authorization": "Bearer " + (tok or token()), "Content-Type": "application/json"},
    )
    return json.loads(urllib.request.urlopen(req).read() or b"null")


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "states"
    if cmd == "states":
        flt = [a for a in argv[2:] if not a.startswith("-")]
        show_attr = "-a" in argv
        for s in sorted(api("/api/states"), key=lambda s: s["entity_id"]):
            if flt and not any(f in s["entity_id"] for f in flt):
                continue
            print(f'{s["entity_id"]:55} {s["state"]}')
            if show_attr:
                print("   ", json.dumps(s["attributes"], ensure_ascii=False))
    elif cmd == "call":
        domain, service = argv[2].split(".")
        data = json.loads(argv[3]) if len(argv) > 3 else {}
        print(json.dumps(api(f"/api/services/{domain}/{service}", data), ensure_ascii=False)[:500])
    elif cmd == "get":
        print(json.dumps(api(argv[2]), ensure_ascii=False, indent=1))
    elif cmd == "post":
        print(json.dumps(api(argv[2], json.loads(argv[3])), ensure_ascii=False, indent=1))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
