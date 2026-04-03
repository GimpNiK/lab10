import asyncio
import json
import os
import sys

import websockets


WS_URL = os.getenv("WS_URL", "ws://localhost:8081/ws")
DEFAULT_USER = os.getenv("WS_USER", "user")


async def receiver(ws):
    async for message in ws:
        print(message)


async def run_once(user: str, text: str):
    payload = {"user": user, "message": text}
    async with websockets.connect(WS_URL) as ws:
        await ws.send(json.dumps(payload))
        # Wait a bit for broadcast to come back.
        try:
            msg = await asyncio.wait_for(ws.recv(), timeout=2.0)
            print(msg)
        except asyncio.TimeoutError:
            pass


async def run_interactive(user: str):
    async with websockets.connect(WS_URL) as ws:
        recv_task = asyncio.create_task(receiver(ws))
        try:
            loop = asyncio.get_running_loop()
            while True:
                line = await loop.run_in_executor(None, sys.stdin.readline)
                if not line:
                    break
                text = line.strip()
                if not text:
                    continue
                await ws.send(json.dumps({"user": user, "message": text}))
        finally:
            recv_task.cancel()


def main():
    user = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_USER
    if len(sys.argv) > 2:
        text = sys.argv[2]
        asyncio.run(run_once(user, text))
    else:
        asyncio.run(run_interactive(user))


if __name__ == "__main__":
    main()

