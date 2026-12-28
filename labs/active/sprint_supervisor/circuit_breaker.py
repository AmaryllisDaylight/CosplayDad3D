#!/usr/bin/env python3
"""
Compatibility Re-Export Shim (`labs/active/sprint_supervisor/circuit_breaker.py`)
=================================================================================
The canonical machine-enforced diminishing-returns circuit breaker & champion
ratchet now lives in `cosplaydad.ops.forgeblitz_breaker`.

This shim preserves 100% backwards compatibility for all existing ForgeBlitz
dispatchers, sprint scripts, and CLI invocations:
    python labs/active/sprint_supervisor/circuit_breaker.py <init|record|eval|done> ...
"""

from __future__ import annotations

import sys
from pathlib import Path

_WS_ROOT = Path(__file__).resolve().parents[3]
if str(_WS_ROOT) not in sys.path:
    sys.path.insert(0, str(_WS_ROOT))

from cosplaydad.ops.forgeblitz_breaker import (  # noqa: E402, F401
    DEFAULT_CONFIG,
    _cli,
    _load_jsonl,
    _now_iso,
    _parse_iso,
    evaluate,
    heartbeat,
    init_sprint,
    record_round,
    write_done,
)

__all__ = [
    "DEFAULT_CONFIG",
    "evaluate",
    "heartbeat",
    "init_sprint",
    "record_round",
    "write_done",
]

if __name__ == "__main__":
    raise SystemExit(_cli())
