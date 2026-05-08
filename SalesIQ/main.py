"""
SalesIQ entrypoint.

This file keeps local dev ergonomic:
- Run API:        python main.py api
- Run dashboard:  python main.py dashboard
- Run ETL load:   python main.py load

All configuration is via environment variables (see README).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def _run(cmd: list[str]) -> int:
    return subprocess.call(cmd, cwd=str(ROOT))


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python main.py [api|dashboard|load]")
        return 2

    target = argv[1].lower().strip()
    if target == "api":
        return _run([sys.executable, "-m", "uvicorn", "backend.app.main:app", "--reload"])
    if target == "dashboard":
        return _run([sys.executable, "-m", "streamlit", "run", "dashboard/app.py"])
    if target == "load":
        return _run([sys.executable, "-m", "backend.scripts.load_superstore"])

    print(f"Unknown target: {target}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
