"""Compatibility shim: promoted to `cosplaydad.cad.parts.scatter_packs.pack2_industrial`."""

from cosplaydad.cad.parts.scatter_packs.pack2_industrial import *  # noqa: F401,F403
from cosplaydad.cad.parts.scatter_packs.pack2_industrial import main as _main

if __name__ == "__main__":
    raise SystemExit(_main())
