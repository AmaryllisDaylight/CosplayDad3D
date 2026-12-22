"""
@CosplayDad3D Reusable Parametric LEGO Parts Foundry (`cosplaydad.cad.parts`)
=============================================================================
Core V2–V3 Master LEGO Parts + V4–V7 Domain Foundry SDKs:
- Core Weapons & Relief: `chassis`, `dwarven_norse`, `gothic_cathedral`,
  `v3_museum`, `relief_engine`, `vector_sculpt`, `blender_finish`
- V4–V7 Promoted Domain SDKs:
  - `shields` (Doubly-curved shield domes, Darboux sweeps, forge peening)
  - `selective_finish` (Zero-QEM regional isotropic remesh & 0.000mm edge lock)
  - `subd_sculpt` (Creased Catmull-Clark SubD guards, bolsters & pommels)
  - `organic_sculpt` (TPS scan warping, SDF scenes, organic-to-metal fusion)
  - `wearable_armor` (Mannequin clearance fields, 0.3s float32 STL nudger)
  - `print_assembly` (Collar auto-splitting, spine rods, Bambu 3MF & GPU lock)
  - `mechanisms` (45 deg conical PIP hinges, planetary/bevel gears, kinematic QA)
  - `arcane_botanical` (Bishop-frame roots, faceted crystals, 1.64mm diffusers)
- V8 2D-to-3D Sculpted Relief & Hybrid Fusion SDKs:
  - `image_relief` (Border-floodfill dark-BG segmentation, Depth-Anything-V2 ONNX + mirror photometric stereo, guided filter, gradient-gated shock)
  - `hybrid_relief_fusion` (Regional adaptive micro-remesh, linear-knee thickness-limited relief projection, SIGGRAPH bilateral normal filter, flat-back/bilateral zero-chassis slab, 0-deg ortho clay Cycles renderer)
- V9 Organic Creature & Local RTX 3090 Hybrid Sculpt SDKs:
  - `horn_forge` (Unified beveled-keratin dragon/demon/ram horns, longitudinal striations, flared bony pedicles, curved alveolar fangs)
  - `fang_forge` (Anatomical creature dentition: enamel-fluted carina saber canines, spatulate incisors, multi-cusped carnassial cheek molars, boar/orc tusks, scalloped alveolar sockets & interlocking 3D dental arcades)
  - `local_3d_sculpt` (Zero-credit local RTX 3090 Hunyuan3D-2mv multi-view shape forge, bilateral X-symmetry weld, curvature-gated bone-crest sharpening, non-periodic branching cranial sutures, Horn Forge hybrid surgery)
  - `ortho_sculpt` (Adaptive-fillet Dual-Ortho 3D voxel SDF SculptVolume + concave boolean junction filleting)
  - `skull_forge` (Pure-parametric 3D anatomical lofted creature skull generator)
"""

from . import (
    arcane_botanical,
    fang_forge,
    horn_forge,
    hybrid_relief_fusion,
    image_relief,
    local_3d_sculpt,
    mechanisms,
    organic_sculpt,
    ortho_sculpt,
    print_assembly,
    selective_finish,
    shields,
    skull_forge,
    subd_sculpt,
    wearable_armor,
)
from .arcane_botanical import (
    build_brilliant_briolette_teardrop,
    build_embercore_socket_collar,
    build_engraved_astral_ring,
    build_sdf_gnarled_root_cluster,
    build_stepped_natural_quartz,
    make_hollow_diffuser_shell,
)
from .blender_finish import apply_blender_finish
from .chassis import (
    lego_curved_shaft_with_recessed_panels,
    lego_radial_axe_blade,
    lego_smooth_crescent_cutter,
)
from .dwarven_norse import (
    lego_dwarven_crossguard,
    lego_dwarven_diamond_cheek,
    lego_dwarven_knotwork_socket,
    lego_dwarven_leather_grip_bay,
    lego_dwarven_octagonal_pommel,
    lego_dwarven_war_poll,
)
from .gothic_cathedral import (
    lego_cathedral_arcade_crossguard,
    lego_cathedral_ricasso_shrine,
    lego_cathedral_tabernacle_pommel,
    lego_gothic_winged_socket,
)
from .fang_forge import (
    FANG_PRESETS,
    FangSpec,
    ToothStation,
    build_alveolar_socket,
    build_dental_arcade,
    build_sculpted_tooth,
    replace_neural_teeth_with_fang_forge,
)
from .horn_forge import (
    HORN_PRESETS,
    HornSpec,
    build_curved_dragon_fang,
    build_horn_socket_boss,
    build_sculpted_horn,
    mirror_x_manifold,
)
from .hybrid_relief_fusion import (
    ReliefProjectionConfig,
    build_watertight_bilateral_relief_slab,
    project_relief_onto_chassis_stl,
    render_ortho_clay_0deg,
)
from .image_relief import (
    ReliefExtractionConfig,
    extract_sculpted_relief,
)
from .local_3d_sculpt import (
    Local3DSculptConfig,
    find_hy3d_python,
    generate_local_3d_sculpt,
    load_and_canonicalize_hy3d_mesh,
    prepare_clean_rgba_concept,
    replace_region_with_horn_forge,
    run_local_hy3d_shape_raw,
    sculpt_cranial_osteology_and_sutures,
    sharpen_bone_crests_mesh,
    symmetrize_manifold_x,
)
from .ortho_sculpt import (
    DualOrthoConfig,
    SculptVolume,
    apply_concave_junction_fillet,
    build_dual_ortho_sculpt_volume,
)
from .skull_forge import (
    DragonSkullForgeSpec,
    add_anatomical_loft_sdf,
    build_dragon_skull_forge,
)
from .mechanisms import (
    ClearanceSpec,
    KinematicPose,
    SubBodySpec,
    audit_kinematic_assembly,
    build_articulated_armor_lame,
    build_conical_bevel_gear,
    build_detented_spring_latch,
    build_involute_internal_ring_gear,
    build_involute_spur_gear,
    build_pip_knuckle_hinge,
    build_planetary_gearset,
)
from .organic_sculpt import (
    OrganicSDFScene,
    SDFOp,
    build_analytical_fang,
    fuse_organic_with_forged_metal,
    tps_warp_points,
)
from .print_assembly import (
    SeamCandidate,
    acquire_blender_gpu_lock,
    apply_foundry_mark_to_flat_face,
    auto_orient_for_bambu,
    auto_split_at_collar_seams,
    lego_hidden_dovetail_hex_key,
    lego_led_diffuser_bay,
    lego_spine_rod_bore,
    pack_and_audit_3mf,
)
from .relief_engine import (
    build_displaced_cylindrical_sleeve,
    build_displaced_relief_plate,
    gen_crisscross_leather_heightmap,
    gen_dwarven_cheek_panel_heightmap,
    gen_dwarven_interlace_heightmap,
    gen_gothic_filigree_cheek_heightmap,
)
from .selective_finish import (
    FinishZoneSpec,
    SelectiveFinishConfig,
    apply_selective_finish,
)
from .shields import (
    ShieldDomeSurface,
    eval_multiscale_forge_peen,
    lego_shield_dome_shell,
    lego_shield_rear_forearm_straps,
    lego_shield_riveted_rim_band,
    lego_shield_umbo_boss,
    outline_dwarven_heater,
    outline_gothic_kite,
    outline_round,
)
from .subd_sculpt import (
    build_subd_elven_beak_pommel,
    build_subd_elven_saber_guard,
    build_subd_viking_bolster,
    build_subd_viking_cocked_hat_pommel,
    subd_cage_to_manifold,
)
from .v3_museum import (
    build_analytical_wrapped_leather_grip,
    build_angular_dwarven_fretwork_panel,
    build_beaded_collar_ring,
    build_chiseled_dwarven_plait_panel,
    build_double_terrace_pierced_window,
    build_engraved_runes_cutters,
    build_forged_hammer_peen_plate,
    build_mirrored_shingle_leather_grip,
    build_organic_oak_wood_shaft,
    build_sharp_arris_fluted_barrel,
    build_taut_diagonal_leather_wrap,
    sweep_flat_face_celtic_ribbon,
)
from .vector_sculpt import (
    draw_bezier_ribbon_xz,
    draw_gothic_crocket_leaf,
    draw_gothic_hanging_trefoil_cusp,
    draw_splayed_gothic_filigree_wing,
)
from .wearable_armor import (
    HeadClearanceField,
    ShoulderClearanceField,
    audit_wearable_fit,
    build_curved_rune_vcutters,
    build_sculpted_ergonomic_strap_channel,
    export_binary_stl_from_manifold,
    hollow_over_mannequin_shell,
)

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
    "print_assembly",
    "selective_finish",
    "shields",
    "skull_forge",
    "subd_sculpt",
    "wearable_armor",
    # Core V2-V3 exports
    "apply_blender_finish",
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
    "DragonSkullForgeSpec",
    "DualOrthoConfig",
    "FANG_PRESETS",
    "FangSpec",
    "HORN_PRESETS",
    "HornSpec",
    "Local3DSculptConfig",
    "SculptVolume",
    "ToothStation",
    "add_anatomical_loft_sdf",
    "apply_concave_junction_fillet",
    "build_alveolar_socket",
    "build_curved_dragon_fang",
    "build_dental_arcade",
    "build_dragon_skull_forge",
    "build_dual_ortho_sculpt_volume",
    "build_horn_socket_boss",
    "build_sculpted_horn",
    "build_sculpted_tooth",
    "find_hy3d_python",
    "generate_local_3d_sculpt",
    "load_and_canonicalize_hy3d_mesh",
    "mirror_x_manifold",
    "prepare_clean_rgba_concept",
    "replace_neural_teeth_with_fang_forge",
    "replace_region_with_horn_forge",
    "run_local_hy3d_shape_raw",
    "sculpt_cranial_osteology_and_sutures",
    "sharpen_bone_crests_mesh",
    "symmetrize_manifold_x",
]
