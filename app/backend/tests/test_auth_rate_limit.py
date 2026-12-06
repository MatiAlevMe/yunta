"""B-127 — límite de intentos fallidos en el login demo (en memoria, por proceso)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from yunta.api.deps import get_clock
from yunta.config import Settings
from yunta.contracts.clock import FrozenClock
from yunta.demo.reset import reset_demo
from yunta.main import create_app

SECRET = "sintetico" * 3
BASE = datetime(2027, 3, 10, 12, 0, tzinfo=UTC)
PASSWORDS = {
    "contratista": "Demo-Contratista-2026!",
    "trabajador": "Demo-Trabajador-2026!",
    "trabajador2": "Demo-Trabajador2-2026!",
    "trabajador3": "Demo-Trabajador3-2026!",
    "trabajador4": "Demo-Trabajador4-2026!",
    "revisor": "Demo-Revisor-2026!",
}


def _settings(
    path: Path,
    *,
    max_failures: int = 3,
    window_seconds: int = 60,
    ip_max_failures: int = 0,
    trust_proxy_headers: bool = False,
) -> Settings:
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
        login_rate_limit_max_failures=max_failures,
        login_rate_limit_window_seconds=window_seconds,
        login_rate_limit_ip_max_failures=ip_max_failures,
        trust_proxy_headers=trust_proxy_headers,
    )


def _client(tmp_path: Path, **overrides) -> tuple[TestClient, FrozenClock]:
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
    app = create_app(settings=_settings(path, **overrides))
    app.dependency_overrides[get_clock] = lambda: clock
    return TestClient(app), clock


def _login(client: TestClient, username: str, password: str | None = None, **kwargs):
    return client.post(
        "/api/auth/login",
        json={"username": username, "password": password or PASSWORDS[username]},
        **kwargs,
    )


def test_fuerza_bruta_por_usuario_devuelve_429_y_retry_after(tmp_path: Path):
    client, clock = _client(tmp_path)
    with client:
        for _ in range(3):
            assert _login(client, "contratista", "incorrecta").status_code == 401

        blocked = _login(client, "contratista")
        assert blocked.status_code == 429, blocked.text
        assert blocked.headers["retry-after"]
        body = blocked.json()["error"]
        assert body["code"] == "RATE_LIMITED"
        assert body["retryable"] is True
        assert body["details"]["retry_after_seconds"] >= 1

        # Durante el bloqueo no se evalúa la contraseña correcta.
        assert _login(client, "contratista").status_code == 429

        clock.advance(timedelta(seconds=61))
        assert _login(client, "contratista").status_code == 200


def test_bloqueo_de_un_usuario_no_afecta_a_otro(tmp_path: Path):
    client, _ = _client(tmp_path)
    with client:
        for _ in range(3):
            assert _login(client, "contratista", "incorrecta").status_code == 401
        assert _login(client, "trabajador").status_code == 200


def test_login_valido_limpia_los_fallos_de_esa_identidad(tmp_path: Path):
    client, _ = _client(tmp_path)
    with client:
        assert _login(client, "revisor", "incorrecta").status_code == 401
        assert _login(client, "revisor", "incorrecta").status_code == 401
        assert _login(client, "revisor").status_code == 200

        assert _login(client, "revisor", "incorrecta").status_code == 401
        assert _login(client, "revisor", "incorrecta").status_code == 401
        assert _login(client, "revisor", "incorrecta").status_code == 401
        assert _login(client, "revisor").status_code == 429


def test_limite_por_ip_cuenta_intentos_de_varios_usuarios(tmp_path: Path):
    client, clock = _client(tmp_path, max_failures=100, ip_max_failures=3)
    with client:
        assert _login(client, "contratista", "incorrecta").status_code == 401
        assert _login(client, "trabajador", "incorrecta").status_code == 401
        assert _login(client, "revisor", "incorrecta").status_code == 401

        assert _login(client, "trabajador2").status_code == 429

        clock.advance(timedelta(seconds=61))
        assert _login(client, "trabajador2").status_code == 200


def test_x_forwarded_for_se_ignora_sin_confianza_explicita(tmp_path: Path):
    client, _ = _client(tmp_path, max_failures=100, ip_max_failures=2)
    with client:
        assert (
            _login(
                client,
                "contratista",
                "incorrecta",
                headers={"X-Forwarded-For": "203.0.113.10"},
            ).status_code
            == 401
        )
        assert (
            _login(
                client,
                "trabajador",
                "incorrecta",
                headers={"X-Forwarded-For": "203.0.113.11"},
            ).status_code
            == 401
        )
        # Si no se confía en el proxy, el encabezado no crea una IP nueva.
        assert (
            _login(
                client,
                "revisor",
                headers={"X-Forwarded-For": "203.0.113.12"},
            ).status_code
            == 429
        )


def test_x_forwarded_for_separa_clientes_cuando_se_confia_en_el_proxy(tmp_path: Path):
    client, _ = _client(
        tmp_path,
        max_failures=2,
        ip_max_failures=2,
        trust_proxy_headers=True,
    )
    with client:
        for _ in range(2):
            assert (
                _login(
                    client,
                    "contratista",
                    "incorrecta",
                    headers={"X-Forwarded-For": "203.0.113.10"},
                ).status_code
                == 401
            )
        assert (
            _login(
                client,
                "contratista",
                headers={"X-Forwarded-For": "203.0.113.10"},
            ).status_code
            == 429
        )
        assert (
            _login(
                client,
                "contratista",
                headers={"X-Forwarded-For": "203.0.113.11"},
            ).status_code
            == 200
        )
