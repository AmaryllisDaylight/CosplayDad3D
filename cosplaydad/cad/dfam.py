"""
Design-for-Additive-Manufacturing (DfAM) & Mechanisms Facade (`cosplaydad.cad.dfam`)
====================================================================================
Lazy-loaded role entrypoint grouping all printability, assembly splitting,
Bambu `.3mf` packaging, moving mechanisms, wearable mannequin ergonomics,
and studio hardware modules:
  - `print_assembly` : Collar auto-splitting, dovetail hex keys, spine bores, LED bays
  - `mechanisms`     : 45 deg conical PIP hinges, involute/planetary/bevel gears, kinematic QA
  - `wearable_armor` : Adult head/shoulder mannequin clearance fields & ergonomic fit QA
  - `pack_3mf`       : Unified native Bambu multi-plate `.3mf` packager (`0.20mm Standard` default)
  - `plate_audit`    : Mandatory 3D build-plate orientation & geometry audit
  - `bambu_slice_qa` : Ground-truth Bambu Studio CLI zero-floating-region slicer QA & underfillet ladder
  - `foldforge_kinematics` : Captive PIP living hinges, drop-lock v2 bosses & sweep verification
  - `long_prop_audit`: Long-prop (`>= 600 mm`) structural, wall-loop, rod-bore & Silk-PLA QA gate
  - `preprint_qa`    : Pre-print structural & tolerance QA gate
  - `maker_mark`     : Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm)
  - `mask_buckle`    : v2.0 wig-safe flat strap clasp kit
  - `photo_frame`    : Support-free 4x6" picture frame chassis & hardware kit
  - `terrain_forge`  : 100% IP-safe programmatic grimdark tabletop terrain CAD SDK (68 archetypes)
  - `scatter_forge`  : 30-piece worn & battled 28mm/32mm ScatterForge CAD suite (`S01`–`S30`)
  - `scatter_primitives`: Support-free feathered aprons, keel bars, split boulders, pipes & drums
  - `canforge_primitives`: Upcycled Caliber-66/76 can-bore crush-ribs, CanLock docks, guardrails & industrial hardware
  - `industrial_surface_craft`: 2-Stream OpenVDB concrete/cast-steel sculpting + forged steel hardware (bolts, welds, gauges, checkerplate)
  - `battle_sculpt`  : ZBrush-grade BattleForge battle damage (`TrimDynamic`, concave craters, `Orb_Cracks`)
  - `terrain_audit`  : Tabletop gameplay, balcony overhang, bed-fit & IP-firewall QA gate
  - `audit_dfam_part`: Canonical printability & Bambu bed-fit STL DfAM auditor
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES: Dict[str, str] = {
    "bambu_slice_qa": "cosplaydad.cad.bambu_slice_qa",
    "battle_sculpt": "cosplaydad.cad.parts.battle_sculpt",
    "canforge_primitives": "cosplaydad.cad.parts.canforge_primitives",
    "emberspark_pod": "cosplaydad.cad.parts.emberspark_pod",
    "ergonomics": "cosplaydad.cad.ergonomics",
    "fdm_presupport": "cosplaydad.cad.fdm_presupport",
    "foldforge_kinematics": "cosplaydad.cad.parts.foldforge_kinematics",
    "fortification_craft": "cosplaydad.cad.parts.fortification_craft",
    "foundry_factory_craft": "cosplaydad.cad.parts.foundry_factory_craft",
    "gcode_telemetry": "cosplaydad.cad.gcode_telemetry",
    "grimdad_maker_mark": "cosplaydad.cad.grimdad_maker_mark",
    "industrial_surface_craft": "cosplaydad.cad.parts.industrial_surface_craft",
    "kinematic_stress": "cosplaydad.cad.kinematic_stress",
    "kit_packer": "cosplaydad.cad.kit_packer",
    "long_prop_audit": "cosplaydad.cad.long_prop_audit",
    "maker_mark": "cosplaydad.cad.maker_mark",
    "mask_buckle": "cosplaydad.cad.mask_buckle",
    "mech_lego": "cosplaydad.cad.parts.mech_lego",
    "mechanisms": "cosplaydad.cad.parts.mechanisms",
    "mechatronics": "cosplaydad.cad.mechatronics",
    "mini_calibration": "cosplaydad.cad.mini_calibration",
    "pack_3mf": "cosplaydad.cad.pack_3mf",
    "photo_frame": "cosplaydad.cad.parts.photo_frame",
    "plate_audit": "cosplaydad.cad.plate_audit",
    "preprint_qa": "cosplaydad.cad.preprint_qa",
    "print_assembly": "cosplaydad.cad.parts.print_assembly",
    "printcraft_optimizer": "cosplaydad.cad.printcraft_optimizer",
    "ready_plate_factory": "cosplaydad.cad.ready_plate_factory",
    "ready_plate_presets": "cosplaydad.cad.ready_plate_presets",
    "scatter_forge": "cosplaydad.cad.parts.scatter_forge",
    "scatter_primitives": "cosplaydad.cad.parts.scatter_primitives",
    "terrain_audit": "cosplaydad.cad.terrain_audit",
    "terrain_forge": "cosplaydad.cad.parts.terrain_forge",
    "terrain_kits": "cosplaydad.cad.parts.terrain_kits",
    "terrain_primitives": "cosplaydad.cad.parts.terrain_primitives",
    "terrain_weathering": "cosplaydad.cad.parts.terrain_weathering",
    "vector_text": "cosplaydad.cad.vector_text",
    "wearable_armor": "cosplaydad.cad.parts.wearable_armor",
}

_SYMBOL_TO_MODULE: Dict[str, str] = {
    "BattleSculptConfig": "cosplaydad.cad.parts.battle_sculpt",
    "IBArmorSteelVDBConfig": "cosplaydad.cad.parts.fortification_craft",
    "IBConcreteVDBConfig": "cosplaydad.cad.parts.fortification_craft",
    "IndustrialVDBConfig": "cosplaydad.cad.parts.industrial_surface_craft",
    "SCATTER_30_ARCHETYPES": "cosplaydad.cad.parts.scatter_forge",
    "ShellCraterSpec": "cosplaydad.cad.parts.battle_sculpt",
    "TerrainAuditSpec": "cosplaydad.cad.terrain_audit",
    "WeatheringConfig": "cosplaydad.cad.parts.terrain_weathering",
    "apply_macro_battle_damage": "cosplaydad.cad.parts.battle_sculpt",
    "apply_terrain_weathering": "cosplaydad.cad.parts.terrain_weathering",
    "apply_zbrush_battle_sculpt": "cosplaydad.cad.parts.battle_sculpt",
    "audit_3mf_bambu_warnings": "cosplaydad.cad.bambu_slice_qa",
    "audit_assembled_long_prop": "cosplaydad.cad.long_prop_audit",
    "audit_dfam_part": "cosplaydad.cad.stl_io",
    "audit_long_prop_3mf": "cosplaydad.cad.long_prop_audit",
    "audit_stl_bambu_warning": "cosplaydad.cad.bambu_slice_qa",
    "audit_terrain_ip_metadata": "cosplaydad.cad.terrain_audit",
    "audit_terrain_stl": "cosplaydad.cad.terrain_audit",
    "build_canlock_dock_port": "cosplaydad.cad.parts.canforge_primitives",
    "build_compliant_can_bore_with_ribs": "cosplaydad.cad.parts.canforge_primitives",
    "build_drop_lock_v2_boss": "cosplaydad.cad.parts.foldforge_kinematics",
    "build_drop_lock_v2_socket_cutter": "cosplaydad.cad.parts.foldforge_kinematics",
    "build_hidden_interior_pip_hinge": "cosplaydad.cad.parts.foldforge_kinematics",
    "build_micro_bay_cutter": "cosplaydad.cad.parts.emberspark_pod",
    "build_micro_pod_base_cap": "cosplaydad.cad.parts.emberspark_pod",
    "build_micro_pod_body": "cosplaydad.cad.parts.emberspark_pod",
    "build_standalone_dome_diffuser": "cosplaydad.cad.parts.emberspark_pod",
    "build_scatter_manifold": "cosplaydad.cad.parts.scatter_forge",
    "build_terrain_manifold": "cosplaydad.cad.parts.terrain_forge",
    "build_vaulted_cap_bore_cutter": "cosplaydad.cad.parts.canforge_primitives",
    "compare_spine_rods": "cosplaydad.cad.long_prop_audit",
    "ensure_bambu_zero_floating_regions": "cosplaydad.cad.bambu_slice_qa",
    "sculpt_ib_concrete_and_fracture": "cosplaydad.cad.parts.fortification_craft",
    "sculpt_industrial_openvdb": "cosplaydad.cad.parts.industrial_surface_craft",
    "add_steel_battle_scars": "cosplaydad.cad.parts.fortification_craft",
    "build_bolted_manway_hatch": "cosplaydad.cad.parts.fortification_craft",
    "build_broken_floor_cliff_and_joists": "cosplaydad.cad.parts.fortification_craft",
    "build_cleaved_rubble_mound": "cosplaydad.cad.parts.fortification_craft",
    "build_flanged_valve_manifold": "cosplaydad.cad.parts.fortification_craft",
    "build_flush_sump_grate": "cosplaydad.cad.parts.fortification_craft",
    "build_forged_gothic_tie_strap": "cosplaydad.cad.parts.fortification_craft",
    "build_gothic_drainage_scupper": "cosplaydad.cad.parts.fortification_craft",
    "build_gothic_trefoil_mullion": "cosplaydad.cad.parts.fortification_craft",
    "build_precision_fastener": "cosplaydad.cad.parts.fortification_craft",
    "build_precision_pressure_gauge": "cosplaydad.cad.parts.fortification_craft",
    "build_ribbed_bent_rebar": "cosplaydad.cad.parts.fortification_craft",
    "build_shattered_ruin_skyline_blocks": "cosplaydad.cad.parts.fortification_craft",
    "build_weld_bead_ribbon": "cosplaydad.cad.parts.fortification_craft",
    "build_9tube_heat_exchanger_module": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_bolted_supply_crate": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_capsule_vault_bulkhead_door": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_circular_louver_vent": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_factory_dentil_frieze": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_factory_fluted_pilaster": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_factory_mullion_window": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_heavy_flanged_pipe_run": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_horizontal_armored_tank_module": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_industrial_drum_cluster": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_industrial_flywheel_medallion": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_industrial_grating_deck": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_ribbed_factory_roof_panel": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_riveted_boiler_silo": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_telemetry_switchbox": "cosplaydad.cad.parts.foundry_factory_craft",
    "build_xbrace_guardrail_panel": "cosplaydad.cad.parts.foundry_factory_craft",
    "verify_multi_part_sweep": "cosplaydad.cad.parts.foldforge_kinematics",
    "verify_vertical_extraction_sweep": "cosplaydad.cad.parts.foldforge_kinematics",
}

__all__ = sorted(set(_SUBMODULES) | set(_SYMBOL_TO_MODULE))


def __getattr__(name: str) -> Any:
    mod_path = _SUBMODULES.get(name)
    if mod_path is not None:
        mod = importlib.import_module(mod_path)
        globals()[name] = mod
        return mod
    sym_mod = _SYMBOL_TO_MODULE.get(name)
    if sym_mod is not None:
        mod = importlib.import_module(sym_mod)
        val = getattr(mod, name)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> List[str]:
    return sorted(set(globals()) | set(__all__))
