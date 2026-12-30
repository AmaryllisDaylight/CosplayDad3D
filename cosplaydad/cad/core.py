"""
Core CAD Infrastructure Facade (`cosplaydad.cad.core`)
======================================================
Lazy-loaded entrypoint for low-level CAD infrastructure shared by every
sculpting, DfAM, motif, and AutoLab module (zero heavy `parts` import tax):
  - `gpu_lock`     : Cross-process re-entrant Blender GPU mutex
  - `stl_io`       : Canonical `0.3s` float32-nudger watertight STL export & QA
  - `mesh_qa`      : Exact NumPy watertightness audit & surgical bmesh repair
  - `mesh_filters` : Vectorized bilateral normal, Taubin & concave fillet filters
  - `geom_utils`   : Shared manifold boolean/loft helpers & explicit-sign SDF ops
  - `concept_mask` : Spotlight-proof border-floodfill silhouette & void extractor
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES = {
    "concept_mask": "cosplaydad.cad.concept_mask",
    "geom_utils": "cosplaydad.cad.geom_utils",
    "gpu_lock": "cosplaydad.cad.gpu_lock",
    "macro_audit_rig": "cosplaydad.cad.macro_audit_rig",
    "mesh_filters": "cosplaydad.cad.mesh_filters",
    "mesh_qa": "cosplaydad.cad.mesh_qa",
    "sheets": "cosplaydad.cad.sheets",
    "stl_io": "cosplaydad.cad.stl_io",
}

_SYMBOL_TO_MODULE: Dict[str, str] = {
    "GPU_LOCK_PATH": "cosplaydad.cad.gpu_lock",
    "acquire_blender_gpu_lock": "cosplaydad.cad.gpu_lock",
    "audit_dfam_part": "cosplaydad.cad.stl_io",
    "audit_prop_stl": "cosplaydad.cad.stl_io",
    "audit_stl_watertight": "cosplaydad.cad.mesh_qa",
    "audit_surface_spikes": "cosplaydad.cad.stl_io",
    "compose_grid_sheet": "cosplaydad.cad.sheets",
    "compose_horizontal_panels": "cosplaydad.cad.sheets",
    "export_binary_stl_from_manifold": "cosplaydad.cad.stl_io",
    "export_watertight_stl": "cosplaydad.cad.stl_io",
    "fit_tile": "cosplaydad.cad.sheets",
    "load_font": "cosplaydad.cad.sheets",
    "strip_header_bar": "cosplaydad.cad.sheets",
    "write_binary_stl": "cosplaydad.cad.stl_io",
    "apply_concave_junction_fillet": "cosplaydad.cad.mesh_filters",
    "bilateral_normal_mesh_filter": "cosplaydad.cad.mesh_filters",
    "compute_vertex_normals": "cosplaydad.cad.mesh_filters",
    "detect_concave_boolean_junctions": "cosplaydad.cad.mesh_filters",
    "taubin_smooth_masked": "cosplaydad.cad.mesh_filters",
    "basis_from_vec": "cosplaydad.cad.geom_utils",
    "batch_diff": "cosplaydad.cad.geom_utils",
    "batch_union": "cosplaydad.cad.geom_utils",
    "clamp01": "cosplaydad.cad.geom_utils",
    "loft_rings_manifold": "cosplaydad.cad.geom_utils",
    "minkowski_clearance_envelope": "cosplaydad.cad.geom_utils",
    "mirror_x": "cosplaydad.cad.geom_utils",
    "mirror_z": "cosplaydad.cad.geom_utils",
    "sdf_intersect_neg_inside": "cosplaydad.cad.geom_utils",
    "sdf_intersect_pos_inside": "cosplaydad.cad.geom_utils",
    "sdf_subtract_neg_inside": "cosplaydad.cad.geom_utils",
    "sdf_subtract_pos_inside": "cosplaydad.cad.geom_utils",
    "sdf_union_neg_inside": "cosplaydad.cad.geom_utils",
    "sdf_union_pos_inside": "cosplaydad.cad.geom_utils",
    "smoothstep": "cosplaydad.cad.geom_utils",
    "extract_concept_mask": "cosplaydad.cad.concept_mask",
    "build_auto_macro_shots_for_stl": "cosplaydad.cad.macro_audit_rig",
    "compose_blind_macro_ab": "cosplaydad.cad.macro_audit_rig",
    "compose_macro_before_after": "cosplaydad.cad.macro_audit_rig",
    "render_macro_section_suite": "cosplaydad.cad.macro_audit_rig",
}

__all__ = sorted(list(_SUBMODULES) + list(_SYMBOL_TO_MODULE))


def __getattr__(name: str) -> Any:
    if name in _SUBMODULES:
        mod = importlib.import_module(_SUBMODULES[name])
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
    return sorted(set(globals()) | set(__all__))
