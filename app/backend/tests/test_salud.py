"""Pruebas de /api/salud: la base persiste entre arranques y la salida HTTPS se informa con honestidad."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from yunta import main


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "demo.sqlite"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    return path


def test_salud_responde_ok(db_path):
    with TestClient(main.app) as client:
        body = client.get("/api/salud").json()
    assert body["estado"] == "ok"
    assert body["base"]["archivo"] == "demo.sqlite"
    assert body["base"]["arranques"] == 1
    assert body["salida_https"] == {"estado": "no verificado"}


def test_la_base_sobrevive_a_un_reinicio(db_path):
    with TestClient(main.app) as client:
        primero = client.get("/api/salud").json()["base"]
    with TestClient(main.app) as client:
        segundo = client.get("/api/salud").json()["base"]
    assert segundo["arranques"] == primero["arranques"] + 1
    assert segundo["primer_arranque"] == primero["primer_arranque"]


@pytest.mark.anyio
async def test_salida_https_fallida_no_se_informa_como_alcanzable(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sin red", request=request)

    transport = httpx.MockTransport(handler)
    original = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        return original(*args, transport=transport, **kwargs)

    monkeypatch.setattr(main.httpx, "AsyncClient", client_factory)
    monkeypatch.setenv("VERIFY_EGRESS", "true")
    result = await main.check_egress(main.get_settings())
    assert result["alcanzable"] is False
    assert result["error"] == "ConnectError"


@pytest.fixture
def anyio_backend():
    return "asyncio"
