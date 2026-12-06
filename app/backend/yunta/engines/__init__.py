"""Adaptadores del Backend Core hacia los motores experimentales en ``optimization/``.

Ningún adaptador escribe tablas de cupos, ofertas ni asignaciones. Todo cálculo de
optimización, What-If o confianza es estrictamente read-only sobre cupos o persiste en sus
propias tablas de extensión (migración 005).
"""

from __future__ import annotations

import sys
from pathlib import Path


def ensure_optimization_on_path() -> Path | None:
    """Garantiza que ``optimization/`` sea importable sin requerir PYTHONPATH manual."""
    try:
        import yunta_opt  # noqa: F401
        return None
    except ImportError:
        pass

    here = Path(__file__).resolve()
    candidates = [
        here.parents[4] / "optimization",  # repo root: <root>/optimization
        here.parents[2] / "optimization",  # container: /srv/optimization
        Path.cwd() / "optimization",
        Path("/srv/optimization"),
    ]
    for candidate in candidates:
        if (candidate / "yunta_opt").is_dir():
            text = str(candidate)
            if text not in sys.path:
                sys.path.insert(0, text)
            return candidate
    return None


ensure_optimization_on_path()
