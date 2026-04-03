import os
from typing import Any, Dict

import httpx
from fastapi import FastAPI, HTTPException

GO_BASE_URL = os.getenv("GO_BASE_URL", "http://localhost:8081")

app = FastAPI(title="Lab10 FastAPI Service", version="1.0.0")


def call_go_echo(msg: str) -> Dict[str, Any]:
    try:
        with httpx.Client(timeout=5.0) as client:
            r = client.get(f"{GO_BASE_URL}/api/echo", params={"msg": msg})
            r.raise_for_status()
            return r.json()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/echo")
def echo(msg: str = "hello") -> Dict[str, Any]:
    go_resp = call_go_echo(msg)
    return {
        "echo": go_resp.get("echo", msg),
        "service": "fastapi",
        "go_service": go_resp.get("service"),
        "time": go_resp.get("time"),
    }

