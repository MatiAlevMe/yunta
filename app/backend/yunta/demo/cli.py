"""CLI de demo: reset, inspect y smoke (D13, H4).

- `reset` exige `--yes`, `DEMO_MODE=true` y una base `demo.sqlite`.
- `smoke` sale con 1 si hay violaciones de invariantes.
- `inspect` imprime conteos y el hash lógico.
No hay ruta HTTP de reinicio.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from yunta.auth.users import generate_missing_passwords, passwords_from_settings
from yunta.config import get_settings
from yunta.contracts.clock import SystemClock
from yunta.db import connect
from yunta.demo.reset import ResetRefused, inspect_demo, reset_demo
from yunta.demo.smoke import smoke_violations
from yunta.persistence.migrator import apply_migrations


def _default_db() -> str:
    return os.getenv("DATABASE_PATH", "data/demo.sqlite")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="yunta.demo", description="Herramientas de la demo Yunta")
    parser.add_argument("--db", default=_default_db(), help="Ruta de la base SQLite")
    subparsers = parser.add_subparsers(dest="command", required=True)

    reset = subparsers.add_parser("reset", help="Restablece los fixtures sintéticos")
    reset.add_argument("--yes", action="store_true", help="Confirma el reinicio")

    subparsers.add_parser("inspect", help="Muestra conteos y hash lógico")
    subparsers.add_parser("smoke", help="Comprueba invariantes y sale con código 1 si fallan")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.db)
    settings = get_settings()

    if args.command == "reset":
        passwords = passwords_from_settings(settings)
        generated = generate_missing_passwords(passwords)
        try:
            result = reset_demo(
                path,
                SystemClock(),
                demo_mode=settings.demo_mode,
                force=args.yes,
                access_code=settings.demo_access_code or None,
                passwords=passwords,
            )
        except ResetRefused as exc:
            print(f"reset rechazado: {exc}", file=sys.stderr)
            return 2
        if not settings.demo_access_code:
            print(
                "aviso: sin DEMO_ACCESS_CODE (>= 16 caracteres) no se crean sesiones D16; el login web "
                "sigue disponible con las credenciales demo",
                file=sys.stderr,
            )
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        if generated:
            print(
                json.dumps(
                    {"credenciales_generadas_una_vez": generated},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            print(
                "aviso: guarda estas credenciales fuera de Git; no se vuelven a mostrar",
                file=sys.stderr,
            )
        return 0

    conn = connect(path)
    try:
        apply_migrations(conn)
        if args.command == "inspect":
            print(json.dumps(inspect_demo(conn), ensure_ascii=False, indent=2, default=str))
            return 0

        violations = smoke_violations(conn)
        if violations:
            print(json.dumps({"estado": "FALLA", "violaciones": violations}, ensure_ascii=False, indent=2))
            return 1
        print(json.dumps({"estado": "OK", "violaciones": []}, ensure_ascii=False))
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
