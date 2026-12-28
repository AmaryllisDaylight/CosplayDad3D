"""Compatibility shim: promoted to `cosplaydad.cad.parts.scatter_packs.pack1_wilds`."""

from cosplaydad.cad.parts.scatter_packs.pack1_wilds import *  # noqa: F401,F403
from cosplaydad.cad.parts.scatter_packs.pack1_wilds import main as _main

if __name__ == "__main__":
    raise SystemExit(_main())
