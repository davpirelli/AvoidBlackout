"""Esegue un comando websocket sull'HA di test (gira dentro il container, che ha aiohttp).

Uso: python3 dev/ws.py '{"type": "lovelace/config", "url_path": null}'
"""
import json
import subprocess
import sys

import hactl

CLIENT = r'''
import asyncio, json, os, aiohttp
async def main():
    async with aiohttp.ClientSession() as s:
        async with s.ws_connect("http://localhost:8123/api/websocket") as ws:
            await ws.receive_json()
            await ws.send_json({"type": "auth", "access_token": os.environ["TOK"]})
            assert (await ws.receive_json())["type"] == "auth_ok"
            for i, msg in enumerate(json.loads(os.environ["MSGS"]), 1):
                await ws.send_json({"id": i, **msg})
                while True:
                    r = await ws.receive_json()
                    if r.get("id") == i and r.get("type") == "result":
                        print(json.dumps(r, ensure_ascii=False))
                        break
asyncio.run(main())
'''

if __name__ == "__main__":
    msgs = [json.loads(a) for a in sys.argv[1:]]
    subprocess.run(
        ["docker", "exec", "-i", "-e", f"TOK={hactl.token()}", "-e", f"MSGS={json.dumps(msgs)}",
         "avoidblackout-ha-test", "python3", "-"],
        input=CLIENT.encode(), check=True,
    )
