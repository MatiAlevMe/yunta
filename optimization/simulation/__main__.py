"""CLI reproducible para ejecutar el benchmark discreto F15."""

from __future__ import annotations

import argparse
from pathlib import Path

from .engine import run_suite
from .report import write_artifacts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ejecuta simulación de impacto F15 (Yunta).")
    parser.add_argument("--replicates", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent / "artifacts" / "latest",
    )
    parser.add_argument("--scenarios", nargs="*", default=None)
    parser.add_argument("--policies", nargs="*", default=None)
    args = parser.parse_args(argv)

    suite = run_suite(
        replicates=args.replicates,
        base_seed=args.seed,
        scenario_filter=args.scenarios,
        policy_filter=args.policies,
    )
    paths = write_artifacts(suite, args.out)
    print(f"F15 simulation complete: {suite['manifest']['total_runs']} runs -> {paths['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
