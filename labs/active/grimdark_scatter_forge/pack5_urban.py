"""Compatibility shim: promoted to `cosplaydad.cad.parts.scatter_packs.pack5_urban`."""

from cosplaydad.cad.parts.scatter_packs.pack5_urban import *  # noqa: F401,F403
from cosplaydad.cad.parts.scatter_packs.pack5_urban import main as _main

if __name__ == "__main__":
    raise SystemExit(_main())
