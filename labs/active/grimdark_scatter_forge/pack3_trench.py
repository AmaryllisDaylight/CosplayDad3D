"""Compatibility shim: promoted to `cosplaydad.cad.parts.scatter_packs.pack3_trench`."""

from cosplaydad.cad.parts.scatter_packs.pack3_trench import *  # noqa: F401,F403
from cosplaydad.cad.parts.scatter_packs.pack3_trench import main as _main

if __name__ == "__main__":
    raise SystemExit(_main())
