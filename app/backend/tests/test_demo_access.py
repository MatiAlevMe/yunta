"""D16 — acceso demo derivado de un secreto de entorno, sin valor por defecto, y siembra en base vacía."""

from __future__ import annotations

from fastapi.testclient import TestClient

from yunta import main
from yunta.config import get_settings
from yunta.db import connect
from yunta.demo.fixtures import access_codes, ensure_demo_sessions
from yunta.demo.reset import reset_demo

SECRET = "sintetico" * 3  # valor de prueba evidente (27 caracteres), no es un secreto


def _env(monkeypatch, path, **extra):
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    for name in ("DEMO_ACCESS_CODE", "DEMO_SEED_IF_EMPTY"):
        monkeypatch.delenv(name, raising=False)
    for name, value in extra.items():
        monkeypatch.setenv(name, value)


def _sessions(path) -> int:
    conn = connect(path)
    try:
        return conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    finally:
        conn.close()


def test_d16_sin_secreto_no_hay_sesiones_ni_codigos_fijos(tmp_path, clock, monkeypatch):
    path = tmp_path / "demo.sqlite"
    _env(monkeypatch, path)
    seeded = reset_demo(path, clock, demo_mode=True, force=True)
    assert seeded["sesiones"] == 0 and _sessions(path) == 0
    with TestClient(main.app) as client:
        assert client.get("/api/faenas", headers={"X-Demo-Access": "DEMO-C"}).status_code == 401


def test_d16_codigos_derivados_del_secreto(tmp_path, clock, monkeypatch):
    path = tmp_path / "demo.sqlite"
    _env(monkeypatch, path, DEMO_ACCESS_CODE=SECRET)
    seeded = reset_demo(path, clock, demo_mode=True, force=True, access_code=SECRET)
    codes = access_codes(SECRET)
    assert seeded["sesiones"] == len(codes) == 10
    assert SECRET not in str(seeded)  # el resultado de la CLI no expone los códigos
    with TestClient(main.app) as client:
        ok = client.get("/api/faenas", headers={"X-Demo-Access": codes["C01"]})
        assert ok.status_code == 200 and len(ok.json()["faenas"]) == 2
        assert client.get("/api/faenas", headers={"X-Demo-Access": "DEMO-C"}).status_code == 401
        # El listado admite WORKER; el rol de la sesión W01 lo fija el servidor, no el código.
        worker = client.get("/api/faenas", headers={"X-Demo-Access": codes["W01"]})
        assert worker.status_code == 200 and len(worker.json()["faenas"]) == 2
        forbidden = client.post(
            "/api/workers", headers={"X-Demo-Access": codes["W01"]}, json={"alias": "Intruso"}
        )
        assert forbidden.status_code == 403


def test_b131_revocacion_legacy_persiste_despues_de_reinicializar_sesiones(tmp_path, clock, monkeypatch):
    path = tmp_path / "demo.sqlite"
    reset_demo(path, clock, demo_mode=True, force=True, access_code=SECRET)
    code = access_codes(SECRET)["C01"]

    conn = connect(path)
    try:
        row = conn.execute("SELECT revoked_at FROM sessions WHERE id = ?", (code,)).fetchone()
        assert row is not None and row["revoked_at"] is None
        conn.execute(
            "UPDATE sessions SET revoked_at = ? WHERE id = ?",
            (clock.now().isoformat(), code),
        )
        conn.commit()
        # Esta función corre durante el arranque cuando el fallback D16 está configurado.
        ensure_demo_sessions(conn, clock, tenant_id="T01", access_code=SECRET)
        row = conn.execute("SELECT revoked_at FROM sessions WHERE id = ?", (code,)).fetchone()
        assert row is not None and row["revoked_at"] is not None
    finally:
        conn.close()

    _env(monkeypatch, path, DEMO_ACCESS_CODE=SECRET)
    with TestClient(main.app) as client:
        assert client.get("/api/faenas", headers={"X-Demo-Access": code}).status_code == 401


def test_d16_secreto_corto_equivale_a_no_tener_acceso(monkeypatch):
    monkeypatch.setenv("DEMO_ACCESS_CODE", "corto")
    assert get_settings().demo_access_code == ""
    monkeypatch.setenv("DEMO_ACCESS_CODE", f"  {SECRET}  ")
    assert get_settings().demo_access_code == SECRET


def test_siembra_al_arrancar_solo_en_base_vacia(tmp_path, monkeypatch):
    path = tmp_path / "demo.sqlite"
    _env(monkeypatch, path, DEMO_ACCESS_CODE=SECRET, DEMO_SEED_IF_EMPTY="true")
    with TestClient(main.app) as client:
        assert client.get("/api/salud").json()["siembra_demo"] == "SEMBRADA"
        code = access_codes(SECRET)["C01"]
        assert client.get("/api/faenas", headers={"X-Demo-Access": code}).status_code == 200
    conn = connect(path)
    epoch = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()[0]
    conn.execute("UPDATE workers SET alias = 'Cambio persistente' WHERE id = 'W01'")
    conn.commit()
    conn.close()
    # Segundo arranque: no vuelve a sembrar ni pisa los cambios.
    with TestClient(main.app) as client:
        assert client.get("/api/salud").json()["siembra_demo"] == "BASE_CON_DATOS"
    conn = connect(path)
    assert conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()[0] == epoch
    assert conn.execute("SELECT alias FROM workers WHERE id = 'W01'").fetchone()[0] == "Cambio persistente"
    conn.close()


def test_siembra_pedida_sin_secreto_no_siembra(tmp_path, monkeypatch):
    path = tmp_path / "demo.sqlite"
    _env(monkeypatch, path, DEMO_SEED_IF_EMPTY="true")
    with TestClient(main.app) as client:
        assert client.get("/api/salud").json()["siembra_demo"] == "SIN_SECRETO"
    conn = connect(path)
    assert conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0] == 0
    conn.close()


def test_siembra_rechazada_si_la_base_no_es_demo(tmp_path, monkeypatch):
    path = tmp_path / "real.sqlite"
    _env(monkeypatch, path, DEMO_ACCESS_CODE=SECRET, DEMO_SEED_IF_EMPTY="true")
    with TestClient(main.app) as client:
        assert client.get("/api/salud").json()["siembra_demo"] == "RECHAZADA"
    assert _sessions(path) == 0
