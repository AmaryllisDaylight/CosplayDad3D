"""Cosplay Mask, Helmet & Articulated Armor Ergonomics Engine v2."""

from cosplaydad.cad.ergonomics.articulated_lame_forge import (
    audit_articulated_flexion,
    build_articulated_elbow_cop,
    build_articulated_pauldron,
    build_posed_elbow_limb,
    build_posed_shoulder_limb,
    pose_articulated_assembly,
)
from cosplaydad.cad.ergonomics.engine import WearableErgoEngine, main
from cosplaydad.cad.ergonomics.mask_ergonomics import (
    audit_mask_fit,
    audit_mask_multiscale,
    audit_wall_uniformity,
    build_eyeglasses_keepout_manifold,
    compute_sightline_fov,
    decimate_raw_mesh_cached,
    load_head_mannequin_scaled,
    refit_raw_mask_ergonomic,
    seat_mask_on_head,
)
from cosplaydad.cad.ergonomics.universal_fit_ring import (
    extract_fit_ring_from_stl,
    slice_and_audit_fit_ring,
)

__all__ = [
    "WearableErgoEngine",
    "audit_articulated_flexion",
    "audit_mask_fit",
    "audit_mask_multiscale",
    "audit_wall_uniformity",
    "build_articulated_elbow_cop",
    "build_articulated_pauldron",
    "build_eyeglasses_keepout_manifold",
    "build_posed_elbow_limb",
    "build_posed_shoulder_limb",
    "compute_sightline_fov",
    "decimate_raw_mesh_cached",
    "extract_fit_ring_from_stl",
    "load_head_mannequin_scaled",
    "main",
    "pose_articulated_assembly",
    "refit_raw_mask_ergonomic",
    "seat_mask_on_head",
    "slice_and_audit_fit_ring",
]
