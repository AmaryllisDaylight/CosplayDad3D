#!/usr/bin/env python3
"""
ScatterForge 30-Piece Tabletop Scatter Dispatcher (`cosplaydad.cad.parts.scatter_forge`)
=========================================================================================
Permanent SDK registry & lazy dispatcher for all 30 worn & battled 28mm/32mm grimdark
tabletop scatter pieces (`S01`–`S30`) graduated from Cycle 4 (`ScatterForge`):

  - Pack 1 (`pack1_wilds`)     : `S01`–`S06` Blasted Timber & Cursed Wilds
  - Pack 2 (`pack2_industrial`): `S07`–`S12` Ruptured Conduit & Toxic Works
  - Pack 3 (`pack3_trench`)    : `S13`–`S18` Frontline Trench & Munitions
  - Pack 4 (`pack4_gothic`)    : `S19`–`S24` Shattered Sanctuary & Grimdark Relics
  - Pack 5 (`pack5_urban`)     : `S25`–`S30` Urban Warzone & Objective Markers
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import manifold3d as mf


@dataclass(frozen=True)
class ScatterPieceSpec:
    id: str
    pack: str
    slug: str
    title: str
    module: str
    fn_name: str
    starter_pack: str


SCATTER_30_SPECS: Tuple[ScatterPieceSpec, ...] = (
    # Pack 1: Blasted Timber & Cursed Wilds
    ScatterPieceSpec("S01", "pack1_wilds", "hollow_lightning_tree_stump", "Hollow Lightning-Split Ancient Tree Stump", "cosplaydad.cad.parts.scatter_packs.pack1_wilds", "build_s01_hollow_lightning_tree_stump", "SP01"),
    ScatterPieceSpec("S02", "pack1_wilds", "artillery_shattered_fallen_log", "Artillery-Shattered Fallen Oak Log", "cosplaydad.cad.parts.scatter_packs.pack1_wilds", "build_s02_artillery_shattered_fallen_log", "SP01"),
    ScatterPieceSpec("S03", "pack1_wilds", "gnarled_deadwood_snag_root_mound", "Gnarled Deadwood Snag & Exposed Root Mound", "cosplaydad.cad.parts.scatter_packs.pack1_wilds", "build_s03_gnarled_deadwood_snag_root_mound", "SP01"),
    ScatterPieceSpec("S04", "pack1_wilds", "mud_sunk_duckboard_broken_wheel", "Mud-Sunk Duckboard & Broken Wagon Wheel", "cosplaydad.cad.parts.scatter_packs.pack1_wilds", "build_s04_mud_sunk_duckboard_broken_wheel", "SP01"),
    ScatterPieceSpec("S05", "pack1_wilds", "timber_cheval_de_frise_trap", "Timber Cheval-de-Frise Anti-Charge Trap", "cosplaydad.cad.parts.scatter_packs.pack1_wilds", "build_s05_timber_cheval_de_frise_trap", "SP01"),
    ScatterPieceSpec("S06", "pack1_wilds", "split_boulders_mortar_dud", "Shell-Split Slate Boulders & Embedded Mortar Dud", "cosplaydad.cad.parts.scatter_packs.pack1_wilds", "build_s06_split_boulders_mortar_dud", "SP01"),
    # Pack 2: Ruptured Conduit & Toxic Works
    ScatterPieceSpec("S07", "pack2_industrial", "burst_flanged_steam_pipe_spill", "Burst Flanged Steam Pipe & Toxic Sludge Spill", "cosplaydad.cad.parts.scatter_packs.pack2_industrial", "build_s07_burst_flanged_steam_pipe_spill", "SP02"),
    ScatterPieceSpec("S08", "pack2_industrial", "double_manifold_handwheel_valve", "Double Industrial Manifold & Handwheel Valve", "cosplaydad.cad.parts.scatter_packs.pack2_industrial", "build_s08_double_manifold_handwheel_valve", "SP02"),
    ScatterPieceSpec("S09", "pack2_industrial", "crushed_leaking_fuel_drum_trio", "Crushed & Leaking Toxic Fuel Drum Trio", "cosplaydad.cad.parts.scatter_packs.pack2_industrial", "build_s09_crushed_leaking_fuel_drum_trio", "SP02"),
    ScatterPieceSpec("S10", "pack2_industrial", "storm_drain_culvert_outfall", "Ruined Storm-Drain Culvert Outfall", "cosplaydad.cad.parts.scatter_packs.pack2_industrial", "build_s10_storm_drain_culvert_outfall", "SP02"),
    ScatterPieceSpec("S11", "pack2_industrial", "blown_sewer_manhole_grate", "Blown Sewer Manhole & Tilted Iron Grate", "cosplaydad.cad.parts.scatter_packs.pack2_industrial", "build_s11_blown_sewer_manhole_grate", "SP02"),
    ScatterPieceSpec("S12", "pack2_industrial", "shattered_transformer_coil_box", "Shattered Transformer Coil & Fuse Box", "cosplaydad.cad.parts.scatter_packs.pack2_industrial", "build_s12_shattered_transformer_coil_box", "SP02"),
    # Pack 3: Frontline Trench & Munitions
    ScatterPieceSpec("S13", "pack3_trench", "curved_sandbag_gun_nest", "Curved Sandbag Heavy Gun Nest & Spent Brass", "cosplaydad.cad.parts.scatter_packs.pack3_trench", "build_s13_curved_sandbag_gun_nest", "SP01"),
    ScatterPieceSpec("S14", "pack3_trench", "blasted_ammo_crate_loose_shells", "Blasted Munitions Crate & Scattered Shells", "cosplaydad.cad.parts.scatter_packs.pack3_trench", "build_s14_blasted_ammo_crate_loose_shells", "SP01"),
    ScatterPieceSpec("S15", "pack3_trench", "heavy_czech_hedgehog_tank_trap", "Riveted Heavy Steel Anti-Tank Hedgehog Trap", "cosplaydad.cad.parts.scatter_packs.pack3_trench", "build_s15_heavy_czech_hedgehog_tank_trap", "SP02"),
    ScatterPieceSpec("S16", "pack3_trench", "artillery_shell_pallet_sandbags", "Artillery Shell Timber Pallet & Sandbag Berm", "cosplaydad.cad.parts.scatter_packs.pack3_trench", "build_s16_artillery_shell_pallet_sandbags", "SP01"),
    ScatterPieceSpec("S17", "pack3_trench", "armored_trench_blast_shield", "Armored Trench Gun Shield & Periscope Slit", "cosplaydad.cad.parts.scatter_packs.pack3_trench", "build_s17_armored_trench_blast_shield", "SP01"),
    ScatterPieceSpec("S18", "pack3_trench", "field_comms_relay_cache", "Frontline Field Radio & Battery Relay Cache", "cosplaydad.cad.parts.scatter_packs.pack3_trench", "build_s18_field_comms_relay_cache", "SP02"),
    # Pack 4: Shattered Sanctuary & Grimdark Relics
    ScatterPieceSpec("S19", "pack4_gothic", "toppled_fluted_gothic_column", "Toppled Fluted Gothic Column & Foliate Capital", "cosplaydad.cad.parts.scatter_packs.pack4_gothic", "build_s19_toppled_fluted_gothic_column", "SP03"),
    ScatterPieceSpec("S20", "pack4_gothic", "cracked_iron_brazier_coal_mound", "Cracked Iron Sanctuary Brazier & Coal Mound", "cosplaydad.cad.parts.scatter_packs.pack4_gothic", "build_s20_cracked_iron_brazier_coal_mound", "SP03"),
    ScatterPieceSpec("S21", "pack4_gothic", "bullet_riddled_wayside_shrine", "Bullet-Riddled Wayside Shrine & Candle Niche", "cosplaydad.cad.parts.scatter_packs.pack4_gothic", "build_s21_bullet_riddled_wayside_shrine", "SP03"),
    ScatterPieceSpec("S22", "pack4_gothic", "shattered_stone_fountain_basin", "Shattered Octagonal Stone Fountain & Dry Spouts", "cosplaydad.cad.parts.scatter_packs.pack4_gothic", "build_s22_shattered_stone_fountain_basin", "SP03"),
    ScatterPieceSpec("S23", "pack4_gothic", "skewed_battlefield_grave_helm", "Skewed Battlefield Grave, Broadsword & Great-Helm", "cosplaydad.cad.parts.scatter_packs.pack4_gothic", "build_s23_skewed_battlefield_grave_helm", "SP03"),
    ScatterPieceSpec("S24", "pack4_gothic", "twisted_iron_cemetery_fence_pier", "Blast-Twisted Wrought-Iron Cemetery Fence & Pier", "cosplaydad.cad.parts.scatter_packs.pack4_gothic", "build_s24_twisted_iron_cemetery_fence_pier", "SP03"),
    # Pack 5: Urban Warzone & Objective Markers
    ScatterPieceSpec("S25", "pack5_urban", "shell_breached_jersey_barrier", "Shell-Breached Concrete Jersey Barrier & Rebar", "cosplaydad.cad.parts.scatter_packs.pack5_urban", "build_s25_shell_breached_jersey_barrier", "SP02"),
    ScatterPieceSpec("S26", "pack5_urban", "collapsed_brick_wall_rubble", "Collapsed Red-Brick Ruin Wall & Rubble Pile", "cosplaydad.cad.parts.scatter_packs.pack5_urban", "build_s26_collapsed_brick_wall_rubble", "SP03"),
    ScatterPieceSpec("S27", "pack5_urban", "blown_streetlamp_cracked_curb", "Blown Victorian Streetlamp & Cracked Curbstone", "cosplaydad.cad.parts.scatter_packs.pack5_urban", "build_s27_blown_streetlamp_cracked_curb", "SP03"),
    ScatterPieceSpec("S28", "pack5_urban", "crashed_drop_hatch_crater", "Crashed Armored Drop Hatch & Impact Crater", "cosplaydad.cad.parts.scatter_packs.pack5_urban", "build_s28_crashed_drop_hatch_crater", "SP02"),
    ScatterPieceSpec("S29", "pack5_urban", "cracked_stone_wellhead_hoist", "Cracked Stone Courtyard Wellhead & Broken Hoist", "cosplaydad.cad.parts.scatter_packs.pack5_urban", "build_s29_cracked_stone_wellhead_hoist", "SP03"),
    ScatterPieceSpec("S30", "pack5_urban", "tactical_command_terminal_beacon", "Tactical Command Terminal & Signal Beacon Marker", "cosplaydad.cad.parts.scatter_packs.pack5_urban", "build_s30_tactical_command_terminal_beacon", "SP03"),
)

SCATTER_SPEC_BY_SLUG: Dict[str, ScatterPieceSpec] = {s.slug: s for s in SCATTER_30_SPECS}
SCATTER_SPEC_BY_ID: Dict[str, ScatterPieceSpec] = {s.id.upper(): s for s in SCATTER_30_SPECS}
SCATTER_30_ARCHETYPES: Tuple[str, ...] = tuple(s.slug for s in SCATTER_30_SPECS)


def get_scatter_spec(slug_or_id: str) -> ScatterPieceSpec:
    key = slug_or_id.strip()
    if key.lower() in SCATTER_SPEC_BY_SLUG:
        return SCATTER_SPEC_BY_SLUG[key.lower()]
    if key.upper() in SCATTER_SPEC_BY_ID:
        return SCATTER_SPEC_BY_ID[key.upper()]
    raise KeyError(f"Unknown ScatterForge piece {slug_or_id!r}; expected S01..S30 or a valid scatter slug.")


def build_scatter_manifold(
    slug_or_id: str,
    params: Optional[Dict[str, Any]] = None,
) -> Tuple[mf.Manifold, Dict[str, mf.Manifold], Dict[str, Any]]:
    """Build any graduated ScatterForge piece (`S01`–`S30` or slug) and return `(manifold, parts_dict, meta)`."""
    spec = get_scatter_spec(slug_or_id)
    mod = importlib.import_module(spec.module)
    fn = getattr(mod, spec.fn_name)
    m, meta = fn()
    out_meta: Dict[str, Any] = {
        "id": spec.id,
        "pack": spec.pack,
        "slug": spec.slug,
        "title": spec.title,
        "starter_pack": spec.starter_pack,
        "archetype": spec.slug,
        "params": dict(params or {}),
    }
    if isinstance(meta, dict):
        out_meta.update(meta)
    return m, {spec.slug: m}, out_meta


__all__ = [
    "SCATTER_30_ARCHETYPES",
    "SCATTER_30_SPECS",
    "SCATTER_SPEC_BY_ID",
    "SCATTER_SPEC_BY_SLUG",
    "ScatterPieceSpec",
    "build_scatter_manifold",
    "get_scatter_spec",
]
