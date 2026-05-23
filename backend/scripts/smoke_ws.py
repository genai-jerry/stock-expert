"""Smoke-test the WebSocket protocol end-to-end."""

from __future__ import annotations

import asyncio
import json
import sys

import websockets


async def main() -> int:
    uri = "ws://127.0.0.1:8765/ws/research"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"type": "start", "industry": "semiconductor"}))

        sent_answer = False
        while True:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=20)
            except asyncio.TimeoutError:
                print("TIMEOUT waiting for server")
                return 1
            msg = json.loads(raw)
            t = msg.get("type")
            print(f"<- {t}", json.dumps(msg)[:160])

            if t == "clarify" and not sent_answer:
                await ws.send(json.dumps({"type": "answer", "text": "6 months, aggressive"}))
                sent_answer = True
            elif t == "done":
                return 0
            elif t == "error":
                return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
