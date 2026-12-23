"""
Design-for-Additive-Manufacturing (DfAM) & Mechanisms Facade (`cosplaydad.cad.dfam`)
====================================================================================
Lazy-loaded role entrypoint grouping all printability, assembly splitting,
Bambu `.3mf` packaging, moving mechanisms, wearable mannequin ergonomics,
and studio hardware modules:
  - `print_assembly` : Collar auto-splitting, dovetail hex keys, spine bores, LED bays
  - `mechanisms`     : 45 deg conical PIP hinges, involute/planetary/bevel gears, kinematic QA
  - `wearable_armor` : Adult head/shoulder mannequin clearance fields & ergonomic fit QA
  - `pack_3mf`       : Unified native Bambu multi-plate `.3mf` packager
  - `plate_audit`    : Mandatory 3D build-plate orientation & geometry audit
  - `preprint_qa`    : Pre-print structural & tolerance QA gate
  - `maker_mark`     : Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm)
  - `mask_buckle`    : v2.0 wig-safe flat strap clasp kit
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES: Dict[str, str] = {
    "maker_mark": "cosplaydad.cad.maker_mark",
    "mask_buckle": "cosplaydad.cad.mask_buckle",
    "mechanisms": "cosplaydad.cad.parts.mechanisms",
    "pack_3mf": "cosplaydad.cad.pack_3mf",
    "plate_audit": "cosplaydad.cad.plate_audit",
    "preprint_qa": "cosplaydad.cad.preprint_qa",
    "print_assembly": "cosplaydad.cad.parts.print_assembly",
    "wearable_armor": "cosplaydad.cad.parts.wearable_armor",
}

__all__ = sorted(_SUBMODULES)


def __getattr__(name: str) -> Any:
    mod_path = _SUBMODULES.get(name)
    if mod_path is not None:
        mod = importlib.import_module(mod_path)
        globals()[name] = mod
        return mod
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> List[str]:
    return sorted(set(globals()) | set(__all__))
