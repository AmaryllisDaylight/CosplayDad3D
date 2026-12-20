#!/usr/bin/env python3
"""
Archived R&D Script Runner (`labs/archive/run_archived.py`)
===========================================================
Lets you re-run ANY frozen R&D script in `labs/archive/` with zero broken imports
by activating `cosplaydad`'s legacy module alias resolver + adding the script's
archive folder to `sys.path`.

Usage:
    python labs/archive/run_archived.py labs/archive/mw42_staff_rd/build_mw42_v13_norse_r2.py [args...]
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import cosplaydad  # noqa: F401,E402 — registers legacy aliases


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python labs/archive/run_archived.py <path/to/archived_script.py> [args...]")
        return 2
    target = Path(sys.argv[1]).resolve()
    if not target.exists():
        print(f"ERROR: archived script not found: {target}")
        return 1
    if str(target.parent) not in sys.path:
        sys.path.insert(0, str(target.parent))
    sys.argv = [str(target), *sys.argv[2:]]
    runpy.run_path(str(target), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
