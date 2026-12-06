"""El cargador de `.env` no debe asumir la profundidad del paquete.

Regresión del 2026-12-06: en la imagen el paquete vive en `/srv/yunta/`, con menos niveles que en el
repositorio. `parents[3]` levantaba `IndexError` al importar `yunta.config` y el contenedor no arrancaba
(Railway respondía `502`).
"""

from __future__ import annotations

from pathlib import Path

from yunta.config import _find_env_file


def test_ruta_del_contenedor_no_lanza_index_error() -> None:
    # `/srv/yunta/config.py` solo tiene tres padres; no debe romper el import.
    assert _find_env_file(Path("/srv/yunta/config.py")) is None
    assert _find_env_file(Path("/srv/config.py")) is None


def test_encuentra_el_env_mas_cercano(tmp_path: Path) -> None:
    paquete = tmp_path / "app" / "backend" / "yunta"
    paquete.mkdir(parents=True)
    (tmp_path / ".env").write_text("YUNTA_TEST_RAIZ=1\n", encoding="utf-8")
    (tmp_path / "app" / ".env").write_text("YUNTA_TEST_CERCA=1\n", encoding="utf-8")

    encontrado = _find_env_file(paquete / "config.py")

    assert encontrado == tmp_path / "app" / ".env"


def test_sin_env_devuelve_none(tmp_path: Path) -> None:
    paquete = tmp_path / "yunta"
    paquete.mkdir()

    assert _find_env_file(paquete / "config.py") is None
