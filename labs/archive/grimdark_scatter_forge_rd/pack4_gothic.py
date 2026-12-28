"""Compatibility shim: promoted to `cosplaydad.cad.parts.scatter_packs.pack4_gothic`."""

from cosplaydad.cad.parts.scatter_packs.pack4_gothic import *  # noqa: F401,F403
from cosplaydad.cad.parts.scatter_packs.pack4_gothic import main as _main

if __name__ == "__main__":
    raise SystemExit(_main())
