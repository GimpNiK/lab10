import json
import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import app.main as main_mod  # noqa: E402


def test_health():
    client = TestClient(main_mod.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_echo_proxy(monkeypatch):
    def fake_call_go_echo(msg: str):
        return {"echo": msg, "service": "gin", "time": "2026-01-01T00:00:00Z"}

    monkeypatch.setattr(main_mod, "call_go_echo", fake_call_go_echo)

    client = TestClient(main_mod.app)
    resp = client.get("/api/echo", params={"msg": "hi"})
    assert resp.status_code == 200

    data = resp.json()
    assert data["echo"] == "hi"
    assert data["service"] == "fastapi"
    assert data["go_service"] == "gin"
    assert data["time"] == "2026-01-01T00:00:00Z"

