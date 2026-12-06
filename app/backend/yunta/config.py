"""Configuración leída desde variables de entorno. Sin valores secretos por defecto."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "si", "sí", "yes"}


@dataclass(frozen=True)
class Settings:
    database_path: Path
    demo_mode: bool
    verify_egress: bool
    egress_url: str
    egress_timeout_s: float


def get_settings() -> Settings:
    return Settings(
        database_path=Path(os.getenv("DATABASE_PATH", "data/demo.sqlite")),
        demo_mode=_flag("DEMO_MODE", True),
        verify_egress=_flag("VERIFY_EGRESS", True),
        # Destino real que el MVP necesita alcanzar (WhatsApp Cloud API). Sin token: solo prueba la red.
        egress_url=os.getenv("EGRESS_CHECK_URL", "https://graph.facebook.com/"),
        egress_timeout_s=float(os.getenv("EGRESS_TIMEOUT_S", "10")),
    )
