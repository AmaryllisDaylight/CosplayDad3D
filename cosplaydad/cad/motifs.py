"""
Unified Architectural & Genre Motif Library Facade (`cosplaydad.cad.motifs`)
============================================================================
Lazy-loaded role entrypoint unifying genre-specific decorative primitives from
BOTH `cosplaydad.cad.libs.*` (EmberCore staff & universal motif libraries) and
`cosplaydad.cad.parts.*` (weapon, shield & botanical motif builders), while
explicitly disambiguating the two historical `gothic_cathedral` modules:
  - `staff_gothic`  -> `cosplaydad.cad.libs.gothic_cathedral` (conformal cylindrical tracery)
  - `weapon_gothic` -> `cosplaydad.cad.parts.gothic_cathedral` (crossguards, shrines, pommels)
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES: Dict[str, str] = {
    # Universal & EmberCore staff genre libraries (`cad/libs/`)
    "cap_primitives": "cosplaydad.cad.libs.cap_primitives",
    "celtic_knotwork_weave": "cosplaydad.cad.libs.celtic_knotwork_weave",
    "clockwork_horology": "cosplaydad.cad.libs.clockwork_horology",
    "dagger_geometry": "cosplaydad.cad.libs.dagger_geometry",
    "filigree_primitives": "cosplaydad.cad.libs.filigree_primitives",
    "norse_knotwork": "cosplaydad.cad.libs.norse_knotwork",
    "organic_morphogenesis": "cosplaydad.cad.libs.organic_morphogenesis",
    "scifi_mecha": "cosplaydad.cad.libs.scifi_mecha",
    "staff_gothic": "cosplaydad.cad.libs.gothic_cathedral",
    "steampunk_clockwork": "cosplaydad.cad.libs.steampunk_clockwork",
    # Weapon, shield & arcane botanical motifs (`cad/parts/`)
    "arcane_botanical": "cosplaydad.cad.parts.arcane_botanical",
    "chassis": "cosplaydad.cad.parts.chassis",
    "dwarven_norse": "cosplaydad.cad.parts.dwarven_norse",
    "gothic_stone_craft": "cosplaydad.cad.parts.gothic_stone_craft",
    "relief_engine": "cosplaydad.cad.parts.relief_engine",
    "shields": "cosplaydad.cad.parts.shields",
    "v3_museum": "cosplaydad.cad.parts.v3_museum",
    "vector_sculpt": "cosplaydad.cad.parts.vector_sculpt",
    "weapon_gothic": "cosplaydad.cad.parts.gothic_cathedral",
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
