#!/usr/bin/env python3
"""Compatibility CLI & import shim -> `cosplaydad.publishing.facebook_community`."""
from __future__ import annotations
import importlib, runpy, sys
from pathlib import Path
_REPO = Path(__file__).resolve().parent.parent
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
import cosplaydad  # noqa: F401,E402 (registers legacy aliases)
if __name__ == "__main__":
    runpy.run_module("cosplaydad.publishing.facebook_community", run_name="__main__")
else:
    sys.modules[__name__] = importlib.import_module("cosplaydad.publishing.facebook_community")
