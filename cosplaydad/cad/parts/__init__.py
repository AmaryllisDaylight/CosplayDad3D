"""
@CosplayDad3D Reusable Parametric LEGO Parts Foundry (`cosplaydad.cad.parts`)
=============================================================================
PEP 562 Lazy-Loaded Foundry SDK Package (avoids the ~4.4s eager import tax when
only one submodule or utility is needed; preserves 100% backwards compatibility
for `from cosplaydad.cad.parts import ...` and `parts.<symbol>` lookups):

- Shared Core Primitives (canonical homes in `cosplaydad.cad.*`, re-exported here):
  - `cosplaydad.cad.gpu_lock` (`acquire_blender_gpu_lock`)
  - `cosplaydad.cad.stl_io` (`export_watertight_stl`, `export_binary_stl_from_manifold`, `audit_prop_stl`)
  - `cosplaydad.cad.mesh_filters` (`bilateral_normal_mesh_filter`, `taubin_smooth_masked`, `apply_concave_junction_fillet`)
  - `cosplaydad.cad.geom_utils` (`batch_union`, `batch_diff`, `mirror_x`, `basis_from_vec`, `loft_rings_manifold`)
  - `cosplaydad.cad.concept_mask` (`extract_concept_mask`)
- Core Weapons & Relief: `chassis`, `dwarven_norse`, `gothic_cathedral`,
  `v3_museum`, `relief_engine`, `vector_sculpt`
- V4–V7 Promoted Domain SDKs:
  - `shields`, `selective_finish`, `subd_sculpt`, `organic_sculpt`,
    `wearable_armor`, `print_assembly`, `mechanisms`, `arcane_botanical`
- V8 2D-to-3D Sculpted Relief & Hybrid Fusion SDKs:
  - `image_relief`, `hybrid_relief_fusion`
- V9 Organic Creature & Local RTX 3090 Hybrid Sculpt SDKs:
  - `horn_forge`, `fang_forge`, `local_3d_sculpt`, `ortho_sculpt`
  *(Retired `blender_finish` and `skull_forge` archived to `labs/archive/retired_parts_sdk/`.)*
- Prefer the architectural role facades for new code:
  `cosplaydad.cad.{core,sculpt,dfam,motifs}`!
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES = frozenset(
    {
        "arcane_botanical",
        "chassis",
        "dwarven_norse",
        "fang_forge",
        "gothic_cathedral",
        "horn_forge",
        "hybrid_relief_fusion",
        "image_relief",
        "local_3d_sculpt",
        "mechanisms",
        "organic_sculpt",
        "ortho_sculpt",
        "photo_frame",
        "print_assembly",
        "relief_engine",
        "selective_finish",
        "shields",
        "subd_sculpt",
        "tripo_sculpt",
        "v3_museum",
        "vector_sculpt",
        "wearable_armor",
    }
)

# Direct symbol -> owning module map (fast single-module lazy resolution!)
_SYMBOL_TO_MODULE: Dict[str, str] = {
    # Core canonical utilities (resolve straight to lightweight core modules)
    "acquire_blender_gpu_lock": "cosplaydad.cad.gpu_lock",
    "export_binary_stl_from_manifold": "cosplaydad.cad.stl_io",
    "apply_concave_junction_fillet": "cosplaydad.cad.mesh_filters",
    # arcane_botanical
    "build_brilliant_briolette_teardrop": "cosplaydad.cad.parts.arcane_botanical",
    "build_embercore_socket_collar": "cosplaydad.cad.parts.arcane_botanical",
    "build_engraved_astral_ring": "cosplaydad.cad.parts.arcane_botanical",
    "build_sdf_gnarled_root_cluster": "cosplaydad.cad.parts.arcane_botanical",
    "build_stepped_natural_quartz": "cosplaydad.cad.parts.arcane_botanical",
    "make_hollow_diffuser_shell": "cosplaydad.cad.parts.arcane_botanical",
    # chassis
    "lego_curved_shaft_with_recessed_panels": "cosplaydad.cad.parts.chassis",
    "lego_radial_axe_blade": "cosplaydad.cad.parts.chassis",
    "lego_smooth_crescent_cutter": "cosplaydad.cad.parts.chassis",
    # dwarven_norse
    "lego_dwarven_crossguard": "cosplaydad.cad.parts.dwarven_norse",
    "lego_dwarven_diamond_cheek": "cosplaydad.cad.parts.dwarven_norse",
    "lego_dwarven_knotwork_socket": "cosplaydad.cad.parts.dwarven_norse",
    "lego_dwarven_leather_grip_bay": "cosplaydad.cad.parts.dwarven_norse",
    "lego_dwarven_octagonal_pommel": "cosplaydad.cad.parts.dwarven_norse",
    "lego_dwarven_war_poll": "cosplaydad.cad.parts.dwarven_norse",
    # gothic_cathedral
    "lego_cathedral_arcade_crossguard": "cosplaydad.cad.parts.gothic_cathedral",
    "lego_cathedral_ricasso_shrine": "cosplaydad.cad.parts.gothic_cathedral",
    "lego_cathedral_tabernacle_pommel": "cosplaydad.cad.parts.gothic_cathedral",
    "lego_gothic_winged_socket": "cosplaydad.cad.parts.gothic_cathedral",
    # fang_forge (consolidated canonical home for ALL tooth/fang builders!)
    "FANG_PRESETS": "cosplaydad.cad.parts.fang_forge",
    "FangSpec": "cosplaydad.cad.parts.fang_forge",
    "ToothStation": "cosplaydad.cad.parts.fang_forge",
    "build_alveolar_socket": "cosplaydad.cad.parts.fang_forge",
    "build_analytical_fang": "cosplaydad.cad.parts.fang_forge",
    "build_curved_dragon_fang": "cosplaydad.cad.parts.fang_forge",
    "build_dental_arcade": "cosplaydad.cad.parts.fang_forge",
    "build_sculpted_tooth": "cosplaydad.cad.parts.fang_forge",
    "replace_neural_teeth_with_fang_forge": "cosplaydad.cad.parts.fang_forge",
    # horn_forge
    "HORN_PRESETS": "cosplaydad.cad.parts.horn_forge",
    "HornSpec": "cosplaydad.cad.parts.horn_forge",
    "build_horn_socket_boss": "cosplaydad.cad.parts.horn_forge",
    "build_sculpted_horn": "cosplaydad.cad.parts.horn_forge",
    "mirror_x_manifold": "cosplaydad.cad.parts.horn_forge",
    # hybrid_relief_fusion
    "ReliefProjectionConfig": "cosplaydad.cad.parts.hybrid_relief_fusion",
    "build_watertight_bilateral_relief_slab": "cosplaydad.cad.parts.hybrid_relief_fusion",
    "project_relief_onto_chassis_stl": "cosplaydad.cad.parts.hybrid_relief_fusion",
    "render_ortho_clay_0deg": "cosplaydad.cad.parts.hybrid_relief_fusion",
    # image_relief
    "ReliefExtractionConfig": "cosplaydad.cad.parts.image_relief",
    "extract_sculpted_relief": "cosplaydad.cad.parts.image_relief",
    # local_3d_sculpt
    "Local3DSculptConfig": "cosplaydad.cad.parts.local_3d_sculpt",
    "find_hy3d_python": "cosplaydad.cad.parts.local_3d_sculpt",
    "generate_local_3d_sculpt": "cosplaydad.cad.parts.local_3d_sculpt",
    "load_and_canonicalize_hy3d_mesh": "cosplaydad.cad.parts.local_3d_sculpt",
    "prepare_clean_rgba_concept": "cosplaydad.cad.parts.local_3d_sculpt",
    "replace_region_with_horn_forge": "cosplaydad.cad.parts.local_3d_sculpt",
    "run_local_hy3d_shape_raw": "cosplaydad.cad.parts.local_3d_sculpt",
    "sculpt_cranial_osteology_and_sutures": "cosplaydad.cad.parts.local_3d_sculpt",
    "sharpen_bone_crests_mesh": "cosplaydad.cad.parts.local_3d_sculpt",
    "symmetrize_manifold_x": "cosplaydad.cad.parts.local_3d_sculpt",
    # ortho_sculpt
    "DualOrthoConfig": "cosplaydad.cad.parts.ortho_sculpt",
    "SculptVolume": "cosplaydad.cad.parts.ortho_sculpt",
    "build_dual_ortho_sculpt_volume": "cosplaydad.cad.parts.ortho_sculpt",
    # photo_frame
    "DEFAULT_FRAME_SPEC": "cosplaydad.cad.parts.photo_frame",
    "FrameSpec": "cosplaydad.cad.parts.photo_frame",
    "align_concept_sight_window": "cosplaydad.cad.parts.photo_frame",
    "build_frame_chassis": "cosplaydad.cad.parts.photo_frame",
    "build_hardware_kit": "cosplaydad.cad.parts.photo_frame",
    "crop_concept_to_frame_bbox": "cosplaydad.cad.parts.photo_frame",
    "orient_frame_for_bed": "cosplaydad.cad.parts.photo_frame",
    # mechanisms
    "ClearanceSpec": "cosplaydad.cad.parts.mechanisms",
    "KinematicPose": "cosplaydad.cad.parts.mechanisms",
    "SubBodySpec": "cosplaydad.cad.parts.mechanisms",
    "audit_kinematic_assembly": "cosplaydad.cad.parts.mechanisms",
    "build_articulated_armor_lame": "cosplaydad.cad.parts.mechanisms",
    "build_conical_bevel_gear": "cosplaydad.cad.parts.mechanisms",
    "build_detented_spring_latch": "cosplaydad.cad.parts.mechanisms",
    "build_involute_internal_ring_gear": "cosplaydad.cad.parts.mechanisms",
    "build_involute_spur_gear": "cosplaydad.cad.parts.mechanisms",
    "build_pip_knuckle_hinge": "cosplaydad.cad.parts.mechanisms",
    "build_planetary_gearset": "cosplaydad.cad.parts.mechanisms",
    # organic_sculpt
    "OrganicSDFScene": "cosplaydad.cad.parts.organic_sculpt",
    "SDFOp": "cosplaydad.cad.parts.organic_sculpt",
    "fuse_organic_with_forged_metal": "cosplaydad.cad.parts.organic_sculpt",
    "tps_warp_points": "cosplaydad.cad.parts.organic_sculpt",
    # print_assembly
    "SeamCandidate": "cosplaydad.cad.parts.print_assembly",
    "apply_foundry_mark_to_flat_face": "cosplaydad.cad.parts.print_assembly",
    "auto_orient_for_bambu": "cosplaydad.cad.parts.print_assembly",
    "auto_split_at_collar_seams": "cosplaydad.cad.parts.print_assembly",
    "lego_hidden_dovetail_hex_key": "cosplaydad.cad.parts.print_assembly",
    "lego_led_diffuser_bay": "cosplaydad.cad.parts.print_assembly",
    "lego_spine_rod_bore": "cosplaydad.cad.parts.print_assembly",
    "pack_and_audit_3mf": "cosplaydad.cad.parts.print_assembly",
    # relief_engine
    "build_displaced_cylindrical_sleeve": "cosplaydad.cad.parts.relief_engine",
    "build_displaced_relief_plate": "cosplaydad.cad.parts.relief_engine",
    "gen_crisscross_leather_heightmap": "cosplaydad.cad.parts.relief_engine",
    "gen_dwarven_cheek_panel_heightmap": "cosplaydad.cad.parts.relief_engine",
    "gen_dwarven_interlace_heightmap": "cosplaydad.cad.parts.relief_engine",
    "gen_gothic_filigree_cheek_heightmap": "cosplaydad.cad.parts.relief_engine",
    # selective_finish
    "FinishZoneSpec": "cosplaydad.cad.parts.selective_finish",
    "SelectiveFinishConfig": "cosplaydad.cad.parts.selective_finish",
    "apply_selective_finish": "cosplaydad.cad.parts.selective_finish",
    # shields
    "ShieldDomeSurface": "cosplaydad.cad.parts.shields",
    "eval_multiscale_forge_peen": "cosplaydad.cad.parts.shields",
    "lego_shield_dome_shell": "cosplaydad.cad.parts.shields",
    "lego_shield_rear_forearm_straps": "cosplaydad.cad.parts.shields",
    "lego_shield_riveted_rim_band": "cosplaydad.cad.parts.shields",
    "lego_shield_umbo_boss": "cosplaydad.cad.parts.shields",
    "outline_dwarven_heater": "cosplaydad.cad.parts.shields",
    "outline_gothic_kite": "cosplaydad.cad.parts.shields",
    "outline_round": "cosplaydad.cad.parts.shields",
    # subd_sculpt
    "build_subd_elven_beak_pommel": "cosplaydad.cad.parts.subd_sculpt",
    "build_subd_elven_saber_guard": "cosplaydad.cad.parts.subd_sculpt",
    "build_subd_viking_bolster": "cosplaydad.cad.parts.subd_sculpt",
    "build_subd_viking_cocked_hat_pommel": "cosplaydad.cad.parts.subd_sculpt",
    "subd_cage_to_manifold": "cosplaydad.cad.parts.subd_sculpt",
    # tripo_sculpt (opt-in paid Tripo 3D v3 cloud escalation bridge)
    "TripoSculptConfig": "cosplaydad.cad.parts.tripo_sculpt",
    "find_tripo_api_key": "cosplaydad.cad.parts.tripo_sculpt",
    "get_tripo_balance": "cosplaydad.cad.parts.tripo_sculpt",
    "run_tripo_shape_raw": "cosplaydad.cad.parts.tripo_sculpt",
    # v3_museum
    "build_analytical_wrapped_leather_grip": "cosplaydad.cad.parts.v3_museum",
    "build_angular_dwarven_fretwork_panel": "cosplaydad.cad.parts.v3_museum",
    "build_beaded_collar_ring": "cosplaydad.cad.parts.v3_museum",
    "build_chiseled_dwarven_plait_panel": "cosplaydad.cad.parts.v3_museum",
    "build_double_terrace_pierced_window": "cosplaydad.cad.parts.v3_museum",
    "build_engraved_runes_cutters": "cosplaydad.cad.parts.v3_museum",
    "build_forged_hammer_peen_plate": "cosplaydad.cad.parts.v3_museum",
    "build_mirrored_shingle_leather_grip": "cosplaydad.cad.parts.v3_museum",
    "build_organic_oak_wood_shaft": "cosplaydad.cad.parts.v3_museum",
    "build_sharp_arris_fluted_barrel": "cosplaydad.cad.parts.v3_museum",
    "build_taut_diagonal_leather_wrap": "cosplaydad.cad.parts.v3_museum",
    "sweep_flat_face_celtic_ribbon": "cosplaydad.cad.parts.v3_museum",
    # vector_sculpt
    "draw_bezier_ribbon_xz": "cosplaydad.cad.parts.vector_sculpt",
    "draw_gothic_crocket_leaf": "cosplaydad.cad.parts.vector_sculpt",
    "draw_gothic_hanging_trefoil_cusp": "cosplaydad.cad.parts.vector_sculpt",
    "draw_splayed_gothic_filigree_wing": "cosplaydad.cad.parts.vector_sculpt",
    # wearable_armor
    "HeadClearanceField": "cosplaydad.cad.parts.wearable_armor",
    "ShoulderClearanceField": "cosplaydad.cad.parts.wearable_armor",
    "audit_wearable_fit": "cosplaydad.cad.parts.wearable_armor",
    "build_curved_rune_vcutters": "cosplaydad.cad.parts.wearable_armor",
    "build_sculpted_ergonomic_strap_channel": "cosplaydad.cad.parts.wearable_armor",
    "hollow_over_mannequin_shell": "cosplaydad.cad.parts.wearable_armor",
}

__all__ = [
    # Domain submodules
    "arcane_botanical",
    "fang_forge",
    "horn_forge",
    "hybrid_relief_fusion",
    "image_relief",
    "local_3d_sculpt",
    "mechanisms",
    "organic_sculpt",
    "ortho_sculpt",
    "photo_frame",
    "print_assembly",
    "selective_finish",
    "shields",
    "subd_sculpt",
    "tripo_sculpt",
    "wearable_armor",
    # Core V2-V3 exports
    "build_analytical_wrapped_leather_grip",
    "build_angular_dwarven_fretwork_panel",
    "build_beaded_collar_ring",
    "build_chiseled_dwarven_plait_panel",
    "build_displaced_cylindrical_sleeve",
    "build_displaced_relief_plate",
    "build_double_terrace_pierced_window",
    "build_engraved_runes_cutters",
    "build_forged_hammer_peen_plate",
    "build_mirrored_shingle_leather_grip",
    "build_organic_oak_wood_shaft",
    "build_sharp_arris_fluted_barrel",
    "build_taut_diagonal_leather_wrap",
    "draw_bezier_ribbon_xz",
    "draw_gothic_crocket_leaf",
    "draw_gothic_hanging_trefoil_cusp",
    "draw_splayed_gothic_filigree_wing",
    "gen_crisscross_leather_heightmap",
    "gen_dwarven_cheek_panel_heightmap",
    "gen_dwarven_interlace_heightmap",
    "gen_gothic_filigree_cheek_heightmap",
    "lego_cathedral_arcade_crossguard",
    "lego_cathedral_ricasso_shrine",
    "lego_cathedral_tabernacle_pommel",
    "lego_curved_shaft_with_recessed_panels",
    "lego_dwarven_crossguard",
    "lego_dwarven_diamond_cheek",
    "lego_dwarven_knotwork_socket",
    "lego_dwarven_leather_grip_bay",
    "lego_dwarven_octagonal_pommel",
    "lego_dwarven_war_poll",
    "lego_gothic_winged_socket",
    "lego_radial_axe_blade",
    "lego_smooth_crescent_cutter",
    "sweep_flat_face_celtic_ribbon",
    # V4-V7 Flagship exports
    "ClearanceSpec",
    "FinishZoneSpec",
    "HeadClearanceField",
    "KinematicPose",
    "OrganicSDFScene",
    "ReliefExtractionConfig",
    "ReliefProjectionConfig",
    "SDFOp",
    "SeamCandidate",
    "SelectiveFinishConfig",
    "ShieldDomeSurface",
    "ShoulderClearanceField",
    "SubBodySpec",
    "acquire_blender_gpu_lock",
    "apply_foundry_mark_to_flat_face",
    "apply_selective_finish",
    "audit_kinematic_assembly",
    "audit_wearable_fit",
    "auto_orient_for_bambu",
    "auto_split_at_collar_seams",
    "build_analytical_fang",
    "build_articulated_armor_lame",
    "build_brilliant_briolette_teardrop",
    "build_conical_bevel_gear",
    "build_curved_rune_vcutters",
    "build_detented_spring_latch",
    "build_embercore_socket_collar",
    "build_engraved_astral_ring",
    "build_involute_internal_ring_gear",
    "build_involute_spur_gear",
    "build_pip_knuckle_hinge",
    "build_planetary_gearset",
    "build_sculpted_ergonomic_strap_channel",
    "build_sdf_gnarled_root_cluster",
    "build_stepped_natural_quartz",
    "build_subd_elven_beak_pommel",
    "build_subd_elven_saber_guard",
    "build_subd_viking_bolster",
    "build_subd_viking_cocked_hat_pommel",
    "build_watertight_bilateral_relief_slab",
    "eval_multiscale_forge_peen",
    "export_binary_stl_from_manifold",
    "extract_sculpted_relief",
    "fuse_organic_with_forged_metal",
    "hollow_over_mannequin_shell",
    "lego_hidden_dovetail_hex_key",
    "lego_led_diffuser_bay",
    "lego_shield_dome_shell",
    "lego_shield_rear_forearm_straps",
    "lego_shield_riveted_rim_band",
    "lego_shield_umbo_boss",
    "lego_spine_rod_bore",
    "make_hollow_diffuser_shell",
    "outline_dwarven_heater",
    "outline_gothic_kite",
    "outline_round",
    "pack_and_audit_3mf",
    "project_relief_onto_chassis_stl",
    "render_ortho_clay_0deg",
    "subd_cage_to_manifold",
    "tps_warp_points",
    # V9 Organic Creature & Local RTX 3090 Hybrid Sculpt exports
    "DEFAULT_FRAME_SPEC",
    "DualOrthoConfig",
    "FANG_PRESETS",
    "FangSpec",
    "FrameSpec",
    "HORN_PRESETS",
    "HornSpec",
    "Local3DSculptConfig",
    "SculptVolume",
    "ToothStation",
    "TripoSculptConfig",
    "align_concept_sight_window",
    "apply_concave_junction_fillet",
    "build_alveolar_socket",
    "build_curved_dragon_fang",
    "build_dental_arcade",
    "build_dual_ortho_sculpt_volume",
    "build_frame_chassis",
    "build_hardware_kit",
    "build_horn_socket_boss",
    "build_sculpted_horn",
    "build_sculpted_tooth",
    "crop_concept_to_frame_bbox",
    "find_hy3d_python",
    "find_tripo_api_key",
    "generate_local_3d_sculpt",
    "get_tripo_balance",
    "load_and_canonicalize_hy3d_mesh",
    "mirror_x_manifold",
    "orient_frame_for_bed",
    "prepare_clean_rgba_concept",
    "replace_neural_teeth_with_fang_forge",
    "replace_region_with_horn_forge",
    "run_local_hy3d_shape_raw",
    "run_tripo_shape_raw",
    "sculpt_cranial_osteology_and_sutures",
    "sharpen_bone_crests_mesh",
    "symmetrize_manifold_x",
]


def __getattr__(name: str) -> Any:
    if name in _SUBMODULES:
        mod = importlib.import_module(f"{__name__}.{name}")
        globals()[name] = mod
        return mod
    mod_path = _SYMBOL_TO_MODULE.get(name)
    if mod_path is not None:
        mod = importlib.import_module(mod_path)
        val = getattr(mod, name)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> List[str]:
    return sorted(set(globals()) | set(__all__) | set(_SUBMODULES))
