"""
3D Sculpting, Relief & Organic Creature SDK Facade (`cosplaydad.cad.sculpt`)
============================================================================
Lazy-loaded role entrypoint grouping all sculpting, 2D-to-3D relief, local
RTX 3090 Hunyuan3D hybrid surgery, organic SDF, SubD, and donor-vault modules:
  - `image_relief`, `hybrid_relief_fusion` (V8 2D-to-3D relief & chassis fusion)
  - `local_3d_sculpt`, `tripo_sculpt`, `horn_forge`, `fang_forge` (RTX 3090, opt-in Tripo v3, keratin/dental)
  - `organic_sculpt`, `ortho_sculpt`, `organic_vault` (SDF, dual-ortho, CC0 donors)
  - `selective_finish`, `subd_sculpt`, `battle_sculpt` (regional finish, Catmull-Clark, ZBrush-grade BattleForge)
  - `openvdb_stone_sculpt`, `industrial_surface_craft` (Path A OpenVDB Gothic stone + 2-Stream industrial concrete/cast-steel)
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES: Dict[str, str] = {
    "battle_sculpt": "cosplaydad.cad.parts.battle_sculpt",
    "fang_forge": "cosplaydad.cad.parts.fang_forge",
    "fortification_craft": "cosplaydad.cad.parts.fortification_craft",
    "foundry_factory_craft": "cosplaydad.cad.parts.foundry_factory_craft",
    "horn_forge": "cosplaydad.cad.parts.horn_forge",
    "hybrid_relief_fusion": "cosplaydad.cad.parts.hybrid_relief_fusion",
    "image_relief": "cosplaydad.cad.parts.image_relief",
    "industrial_surface_craft": "cosplaydad.cad.parts.industrial_surface_craft",
    "local_3d_sculpt": "cosplaydad.cad.parts.local_3d_sculpt",
    "openvdb_stone_sculpt": "cosplaydad.cad.parts.openvdb_stone_sculpt",
    "organic_sculpt": "cosplaydad.cad.parts.organic_sculpt",
    "organic_vault": "cosplaydad.cad.organic_vault",
    "ortho_sculpt": "cosplaydad.cad.parts.ortho_sculpt",
    "paint_groove_inlay": "cosplaydad.cad.parts.paint_groove_inlay",
    "selective_finish": "cosplaydad.cad.parts.selective_finish",
    "subd_sculpt": "cosplaydad.cad.parts.subd_sculpt",
    "surface_craft_v2": "cosplaydad.cad.parts.surface_craft_v2",
    "tripo_sculpt": "cosplaydad.cad.parts.tripo_sculpt",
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
