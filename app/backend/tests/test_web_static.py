"""La UI compilada y la API comparten origen sin que el fallback de SPA capture /api."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from yunta.config import Settings
from yunta.main import create_app


def _settings(tmp_path: Path, web_dist: Path | None) -> Settings:
    return Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        web_dist=web_dist,
    )


def test_ui_y_api_comparten_origen(tmp_path: Path) -> None:
    web = tmp_path / "web"
    assets = web / "assets"
    assets.mkdir(parents=True)
    (web / "index.html").write_text("<!doctype html><title>Yunta</title>", encoding="utf-8")
    (assets / "app.js").write_text("console.log('ok')", encoding="utf-8")

    app = create_app(settings=_settings(tmp_path, web))
    with TestClient(app) as client:
        home = client.get("/")
        assert home.status_code == 200
        assert "Yunta" in home.text

        assert client.get("/assets/app.js").status_code == 200
        # Un asset ausente no debe devolver el index HTML con 200.
        missing_asset = client.get("/assets/no-existe.js")
        assert missing_asset.status_code == 404
        assert "Yunta" not in missing_asset.text
        assert client.get("/api/salud").status_code == 200
        assert client.get("/api/noexiste").status_code == 404

        # Fallback de SPA: una ruta del cliente devuelve el index, no un 404.
        fallback = client.get("/cualquier/ruta")
        assert fallback.status_code == 200
        assert "Yunta" in fallback.text


def test_sin_web_dist_no_se_monta_la_ui(tmp_path: Path) -> None:
    app = create_app(settings=_settings(tmp_path, None))
    with TestClient(app) as client:
        assert client.get("/api/salud").status_code == 200
        assert client.get("/").status_code == 404
