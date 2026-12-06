"""ADR 0006 — login demo, sesión en cookie, roles y hash de contraseñas."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from yunta.auth.passwords import hash_password, verify_password
from yunta.auth.users import DEMO_USER_SPECS, ensure_demo_auth
from yunta.api.deps import get_clock
from yunta.config import Settings
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.fixtures import access_codes
from yunta.demo.reset import reset_demo
from yunta.main import create_app

SECRET = "sintetico" * 3
BASE = datetime(2027, 2, 10, 12, 0, tzinfo=UTC)
PASSWORDS = {
    "contratista": "Demo-Contratista-2026!",
    "trabajador": "Demo-Trabajador-2026!",
    "trabajador2": "Demo-Trabajador2-2026!",
    "trabajador3": "Demo-Trabajador3-2026!",
    "trabajador4": "Demo-Trabajador4-2026!",
    "revisor": "Demo-Revisor-2026!",
}
COOKIE = "yunta_session"


def _settings(path: Path) -> Settings:
    return Settings(
        database_path=path,
        demo_mode=True,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        demo_access_code=SECRET,
        demo_seed_if_empty=False,
        demo_password_contratista=PASSWORDS["contratista"],
        demo_password_trabajador=PASSWORDS["trabajador"],
        demo_password_trabajador2=PASSWORDS["trabajador2"],
        demo_password_trabajador3=PASSWORDS["trabajador3"],
        demo_password_trabajador4=PASSWORDS["trabajador4"],
        demo_password_revisor=PASSWORDS["revisor"],
        session_ttl_hours=168,
        session_cookie_secure=False,
    )


@pytest.fixture
def app_and_path(tmp_path):
    path = tmp_path / "demo.sqlite"
    clock = FrozenClock(BASE)
    reset_demo(
        path,
        clock,
        demo_mode=True,
        force=True,
        access_code=SECRET,
        passwords=PASSWORDS,
    )
    app = create_app(settings=_settings(path))
    app.dependency_overrides[get_clock] = lambda: FrozenClock(BASE)
    try:
        with TestClient(app) as client:
            yield app, client, path
    finally:
        app.dependency_overrides.clear()


def _login(client: TestClient, username: str, password: str | None = None):
    return client.post(
        "/api/auth/login",
        json={"username": username, "password": password or PASSWORDS[username]},
    )


def _token(response) -> str:
    token = response.cookies.get(COOKIE)
    assert token, response.text
    return token


def _auth(token: str) -> dict[str, str]:
    return {"cookies": {COOKIE: token}}


def test_scrypt_hash_y_verificacion_no_guardan_password():
    encoded = hash_password(PASSWORDS["contratista"])
    assert encoded.startswith("scrypt$")
    assert PASSWORDS["contratista"] not in encoded
    assert verify_password(PASSWORDS["contratista"], encoded) is True
    assert verify_password("incorrecta", encoded) is False
    assert verify_password(PASSWORDS["contratista"], "hash-invalido") is False


def test_login_crea_cookie_httponly_y_sesion_en_base(app_and_path):
    _, client, path = app_and_path
    response = _login(client, "contratista")
    assert response.status_code == 200, response.text
    assert COOKIE not in response.text
    set_cookie = response.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "max-age=604800" in set_cookie
    token = _token(response)
    assert client.get("/api/auth/me", **_auth(token)).json()["role"] == "CONTRACTOR"

    conn = connect(path)
    try:
        row = conn.execute(
            "SELECT token_hash, user_id, revoked_at FROM sessions WHERE token_hash IS NOT NULL"
        ).fetchone()
        assert row is not None and row["user_id"] is not None and row["revoked_at"] is None
        assert row["token_hash"] != token
    finally:
        conn.close()


def test_login_rechaza_password_y_usuario_inactivo(app_and_path):
    _, client, path = app_and_path
    assert _login(client, "contratista", "incorrecta").status_code == 401
    assert _login(client, "no-existe", "incorrecta").status_code == 401

    conn = connect(path)
    try:
        conn.execute("UPDATE users SET active = 0 WHERE username = 'revisor'")
    finally:
        conn.close()
    assert _login(client, "revisor").status_code == 401


def test_logout_revoca_y_borra_cookie(app_and_path):
    _, client, _ = app_and_path
    login = _login(client, "trabajador")
    assert login.status_code == 200
    token = _token(login)
    assert client.post("/api/auth/logout", **_auth(token)).status_code == 200
    assert client.get("/api/auth/me", **_auth(token)).status_code == 401


def test_sesion_expirada_devuelve_401(app_and_path):
    _, client, path = app_and_path
    login = _login(client, "trabajador")
    assert login.status_code == 200
    token = _token(login)
    conn = connect(path)
    try:
        conn.execute(
            "UPDATE sessions SET expires_at = ? WHERE token_hash IS NOT NULL",
            ((BASE - timedelta(seconds=1)).isoformat(),),
        )
    finally:
        conn.close()
    assert client.get("/api/auth/me", **_auth(token)).status_code == 401


def test_permisos_por_rol(app_and_path):
    _, client, _ = app_and_path
    contractor = _token(_login(client, "contratista"))
    dashboard = client.get(
        "/api/demo/dashboard", params={"date": "2026-12-10"}, **_auth(contractor)
    )
    assert dashboard.status_code == 200
    offer = client.post(
        "/api/assignments/offer",
        json={"faena_id": "A", "worker_id": "W03", "idempotency_key": "auth-offer"},
        **_auth(contractor),
    )
    assert offer.status_code == 201, offer.text
    client.post("/api/auth/logout", **_auth(contractor))

    worker = _token(_login(client, "trabajador"))
    assert (
        client.get(
            "/api/demo/dashboard", params={"date": "2026-12-10"}, **_auth(worker)
        ).status_code
        == 403
    )
    assert client.get("/api/workers/me", **_auth(worker)).json()["id"] == "W03"
    client.post("/api/auth/logout", **_auth(worker))

    reviewer = _token(_login(client, "revisor"))
    assert (
        client.get(
            "/api/demo/dashboard", params={"date": "2026-12-10"}, **_auth(reviewer)
        ).status_code
        == 200
    )
    denied = client.post(
        "/api/assignments/offer",
        json={"faena_id": "A", "worker_id": "W01", "idempotency_key": "auth-reviewer"},
        **_auth(reviewer),
    )
    assert denied.status_code == 403


def test_origin_cross_site_rechazado(app_and_path):
    _, client, _ = app_and_path
    assert (
        client.post(
            "/api/auth/login",
            json={"username": "contratista", "password": PASSWORDS["contratista"]},
            headers={"Origin": "https://evil.example"},
        ).status_code
        == 403
    )


def test_x_demo_access_sigue_funcionando_como_fallback(app_and_path):
    _, client, _ = app_and_path
    codes = access_codes(SECRET)
    response = client.get("/api/demo/dashboard", params={"date": "2026-12-10"}, headers={"X-Demo-Access": codes["C01"]})
    assert response.status_code == 200


def test_ensure_demo_auth_es_idempotente(app_and_path):
    _, _, path = app_and_path
    conn = connect(path)
    try:
        before = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        assert before == len(DEMO_USER_SPECS)
        assert ensure_demo_auth(_settings(path)) == "OK"
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == before
    finally:
        conn.close()


@pytest.mark.parametrize("username", sorted(PASSWORDS))
def test_todos_los_usuarios_demo_pueden_iniciar_sesion(app_and_path, username):
    _, client, _ = app_and_path
    response = _login(client, username)
    assert response.status_code == 200, response.text
    assert response.json()["user"]["username"] == username


def test_ensure_demo_auth_agrega_usuarios_nuevos_sin_borrar_fixtures(tmp_path):
    """Una base existente con cuatro usuarios gana los nuevos sin perder datos ni sesiones."""
    path = tmp_path / "demo.sqlite"
    clock = FrozenClock(BASE)
    four = {
        key: PASSWORDS[key]
        for key in ("contratista", "trabajador", "trabajador2", "revisor")
    }
    reset_demo(
        path,
        clock,
        demo_mode=True,
        force=True,
        access_code=SECRET,
        passwords=four,
    )
    conn = connect(path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 4
        faenas = conn.execute("SELECT COUNT(*) FROM faenas").fetchone()[0]
        workers = conn.execute("SELECT COUNT(*) FROM workers").fetchone()[0]
    finally:
        conn.close()

    assert ensure_demo_auth(_settings(path)) == "OK"

    conn = connect(path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == len(DEMO_USER_SPECS)
        assert conn.execute("SELECT COUNT(*) FROM faenas").fetchone()[0] == faenas
        assert conn.execute("SELECT COUNT(*) FROM workers").fetchone()[0] == workers
        usernames = {
            row["username"]
            for row in conn.execute("SELECT username FROM users").fetchall()
        }
        assert {"trabajador3", "trabajador4"} <= usernames
    finally:
        conn.close()
