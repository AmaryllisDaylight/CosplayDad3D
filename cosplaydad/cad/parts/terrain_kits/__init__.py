#!/usr/bin/env python3
"""
Graduated Grimdark Terrain Kit Registry (`cosplaydad.cad.parts.terrain_kits`)
=============================================================================
Lazy-loading registry of all 15 converged Wave 2 (`K01`–`K15`) + Cycle 2 expansion
programmatic `manifold3d` grimdark tabletop terrain kits (`100%` Pro `>= 8.2/10 SHIP`,
`0/0/0/1` closed manifolds, MakerWorld Exclusive IP-safe).
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import manifold3d as mf

# archetype_slug -> (module_name, default_bed, allow_multi_body, expected_balcony_z_mm, default_weathering)
TERRAIN_KIT_CATALOG: Dict[str, Dict[str, Any]] = {
    "armored_cargo_container": {
        "module": "kit_k01_armored_cargo_container",
        "kit_id": "K01",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "shell_impact_crater": {
        "module": "kit_k02_shell_impact_crater",
        "kit_id": "K02",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "battle_mud",
    },
    "broken_monolith_cross": {
        "module": "kit_k03_broken_monolith_cross",
        "kit_id": "K03",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "limestone",
    },
    "defensive_bastion_barricades": {
        "module": "kit_k04_defensive_bastion_barricades",
        "kit_id": "K04",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "cast_ferrocrete",
    },
    "octagonal_watchtower": {
        "module": "kit_k05_octagonal_watchtower",
        "kit_id": "K05",
        "bed": "a1_mini",
        "allow_multi_body": True,
        "balcony_z_mm": 152.4,
        "weathering": "limestone",
    },
    "siege_firing_platform": {
        "module": "kit_k06_siege_firing_platform",
        "kit_id": "K06",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": 34.0,
        "weathering": "cast_ferrocrete",
    },
    "cathedral_gothic_alpha_ruin": {
        "module": "kit_k07_cathedral_gothic_alpha_ruin",
        "kit_id": "K07",
        "bed": "standard",
        "allow_multi_body": False,
        "balcony_z_mm": 76.2,
        "weathering": "limestone",
    },
    "ruined_brick_killzone_wall": {
        "module": "kit_k08_ruined_brick_killzone_wall",
        "kit_id": "K08",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "limestone",
    },
    "ruined_medieval_stone_arch": {
        "module": "kit_k09_ruined_medieval_stone_arch",
        "kit_id": "K09",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "none",  # Already sculpted with high-res C++ limestone pass!
    },
    "modular_trench_block_tile": {
        "module": "kit_k10_modular_trench_block_tile",
        "kit_id": "K10",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "none",  # Already sculpted with timber/mud/strata passes!
    },
    "openlock_trench_dugout": {
        "module": "kit_k11_openlock_trench_dugout",
        "kit_id": "K11",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "none",  # Already uses 3D normal-displaced glacis!
    },
    "hive_zone_walls_and_doors": {
        "module": "kit_k12_hive_zone_walls_and_doors",
        "kit_id": "K12",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "tileable_industrial_floor_grid": {
        "module": "kit_k13_tileable_industrial_floor_grid",
        "kit_id": "K13",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "gothic_bridge_tower_arch": {
        "module": "kit_k14_gothic_bridge_tower_arch",
        "kit_id": "K14",
        "bed": "standard",
        "allow_multi_body": False,
        "balcony_z_mm": 76.2,
        "weathering": "none",  # Already sculpted with 525k C++ limestone pass!
    },
    "foldable_wtc_two_storey_ruin": {
        "module": "kit_k15_foldable_wtc_two_storey_ruin",
        "kit_id": "K15",
        "bed": "a1_mini",
        "allow_multi_body": True,
        "balcony_z_mm": 76.2,
        "weathering": "none",  # Already sculpted with masked C++ limestone pass!
    },
    # Cycle 2 "Iron Mire" Modular Kill-Zone Trench Expansion Tiles (`T1`–`T3`)
    "trench_90deg_corner_tile": {
        "module": "tile_t1_trench_90deg_corner_tile",
        "kit_id": "T1",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "none",  # Already sculpted with cast_ferrocrete + battle_mud!
    },
    "trench_t_junction_strongpoint": {
        "module": "tile_t2_trench_t_junction_strongpoint",
        "kit_id": "T2",
        "bed": "a1_mini",
        "allow_multi_body": False,
        "balcony_z_mm": None,
        "weathering": "none",  # Already sculpted with battle_mud!
    },
    "trench_assault_bridge_tile": {
        "module": "tile_t3_trench_assault_bridge_tile",
        "kit_id": "T3",
        "bed": "a1_mini",
        "allow_multi_body": True,
        "balcony_z_mm": 50.0,
        "weathering": "none",  # Already sculpted with cast_ferrocrete + battle_mud!
    },
    # FoldForge 15-Series — 15 Print-In-Place Foldable 1-Plate Designs (`F01`–`F15`)
    "foldable_cathedral_transept_accordion": {
        "module": "kit_f01_foldable_cathedral_transept_accordion",
        "kit_id": "F01",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 76.2,
        "weathering": "none",
    },
    "foldable_gothic_belltower_4wall": {
        "module": "kit_f02_foldable_gothic_belltower_4wall",
        "kit_id": "F02",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 152.4,
        "weathering": "none",
    },
    "foldable_ossarium_arch_gate": {
        "module": "kit_f03_foldable_ossarium_arch_gate",
        "kit_id": "F03",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "foldable_reactor_manifold_bunker": {
        "module": "kit_f04_foldable_reactor_manifold_bunker",
        "kit_id": "F04",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 52.0,
        "weathering": "none",
    },
    "foldable_promethium_gantry_bridge": {
        "module": "kit_f05_foldable_promethium_gantry_bridge",
        "kit_id": "F05",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 76.2,
        "weathering": "none",
    },
    "foldable_armored_cargo_depot": {
        "module": "kit_f06_foldable_armored_cargo_depot",
        "kit_id": "F06",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 60.0,
        "weathering": "none",
    },
    "foldable_trench_firebay_zigzag": {
        "module": "kit_f07_foldable_trench_firebay_zigzag",
        "kit_id": "F07",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "foldable_artillery_gun_pit": {
        "module": "kit_f08_foldable_artillery_gun_pit",
        "kit_id": "F08",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "foldable_trench_bunker_gatehouse": {
        "module": "kit_f09_foldable_trench_bunker_gatehouse",
        "kit_id": "F09",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 56.0,
        "weathering": "none",
    },
    "foldable_shattered_brick_corner": {
        "module": "kit_f10_foldable_shattered_brick_corner",
        "kit_id": "F10",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 76.2,
        "weathering": "none",
    },
    "foldable_brutalist_flak_redoubt": {
        "module": "kit_f11_foldable_brutalist_flak_redoubt",
        "kit_id": "F11",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 76.2,
        "weathering": "none",
    },
    "foldable_sewer_sluice_overpass": {
        "module": "kit_f12_foldable_sewer_sluice_overpass",
        "kit_id": "F12",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 60.0,
        "weathering": "none",
    },
    "foldable_obsidian_obelisk_shrine": {
        "module": "kit_f13_foldable_obsidian_obelisk_shrine",
        "kit_id": "F13",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "foldable_fortified_barricade_chain": {
        "module": "kit_f14_foldable_fortified_barricade_chain",
        "kit_id": "F14",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": None,
        "weathering": "none",
    },
    "foldable_double_deck_gothic_bastion": {
        "module": "kit_f15_foldable_double_deck_gothic_bastion",
        "kit_id": "F15",
        "bed": "standard",
        "allow_multi_body": True,
        "balcony_z_mm": 76.2,
        "weathering": "none",
    },
}

GRADUATED_KIT_ARCHETYPES = tuple(TERRAIN_KIT_CATALOG.keys())


def build_graduated_kit(
    archetype: str,
    ref_img: Optional[Path] = None,
) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]:
    slug = archetype.lower().strip()
    if slug not in TERRAIN_KIT_CATALOG:
        raise ValueError(f"Unknown graduated terrain kit {archetype!r}; choose from {GRADUATED_KIT_ARCHETYPES}")
    entry = TERRAIN_KIT_CATALOG[slug]
    mod = importlib.import_module(f"{__name__}.{entry['module']}")
    if hasattr(mod, "build_kit"):
        showcase, indiv, meta = mod.build_kit(ref_img if (ref_img and Path(ref_img).is_file()) else None)
    else:
        showcase, indiv, meta = mod.build_tile()
    meta_out = dict(meta or {})
    meta_out.setdefault("archetype", slug)
    meta_out.setdefault("kit_id", entry["kit_id"])
    meta_out.setdefault("default_bed", entry["bed"])
    meta_out.setdefault("allow_multi_body", entry["allow_multi_body"])
    meta_out.setdefault("expected_balcony_z_mm", entry["balcony_z_mm"])
    return showcase, indiv, meta_out


__all__ = [
    "GRADUATED_KIT_ARCHETYPES",
    "TERRAIN_KIT_CATALOG",
    "build_graduated_kit",
]
