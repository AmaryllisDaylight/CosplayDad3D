"""
@CosplayDad3D Organic 3D Donor Vault & Chimera Forge (`cosplaydad.cad.organic_vault`)
=====================================================================================
PEP 562 lazy-loaded package (eliminates the ~4.5s eager PyMeshLab/SciPy/Trimesh
import tax when accessing lightweight vault submodules or metadata).
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES = frozenset({"chimera", "cli", "human_anatomy", "license_gate", "sources", "taxonomy"})

_SYMBOL_TO_MODULE: Dict[str, str] = {
    # chimera
    "SUBSTANTIVE_TRANSFORMS": "cosplaydad.cad.organic_vault.chimera",
    "NoveltyAuditResult": "cosplaydad.cad.organic_vault.chimera",
    "NoveltyGateError": "cosplaydad.cad.organic_vault.chimera",
    "carve_asymmetric_battle_scars": "cosplaydad.cad.organic_vault.chimera",
    "check_mesh_modified": "cosplaydad.cad.organic_vault.chimera",
    "export_forged_derivative": "cosplaydad.cad.organic_vault.chimera",
    "fuse_with_hardware": "cosplaydad.cad.organic_vault.chimera",
    "load_trimesh": "cosplaydad.cad.organic_vault.chimera",
    "sample_organic_heightmap": "cosplaydad.cad.organic_vault.chimera",
    "solidify_botanical_donor": "cosplaydad.cad.organic_vault.chimera",
    "splice_chimera_donors": "cosplaydad.cad.organic_vault.chimera",
    "stamp_organic_relief_onto_surface": "cosplaydad.cad.organic_vault.chimera",
    "stylize_anatomical_warp": "cosplaydad.cad.organic_vault.chimera",
    "trimesh_to_watertight_manifold": "cosplaydad.cad.organic_vault.chimera",
    "twist_and_bend_along_spine": "cosplaydad.cad.organic_vault.chimera",
    "verify_transformative_divergence": "cosplaydad.cad.organic_vault.chimera",
    # human_anatomy
    "HUMAN_PARTS": "cosplaydad.cad.organic_vault.human_anatomy",
    "HUMAN_STYLE_PRESETS": "cosplaydad.cad.organic_vault.human_anatomy",
    "generate_human_donor": "cosplaydad.cad.organic_vault.human_anatomy",
    # license_gate
    "ALLOWED_LICENSES": "cosplaydad.cad.organic_vault.license_gate",
    "ATTRIBUTION_LICENSES": "cosplaydad.cad.organic_vault.license_gate",
    "BLOCKED_DOMAINS": "cosplaydad.cad.organic_vault.license_gate",
    "DerivativeProvenance": "cosplaydad.cad.organic_vault.license_gate",
    "DonorProvenance": "cosplaydad.cad.organic_vault.license_gate",
    "LicenseViolationError": "cosplaydad.cad.organic_vault.license_gate",
    "assert_commercial_safe_license": "cosplaydad.cad.organic_vault.license_gate",
    "normalize_donor_license": "cosplaydad.cad.organic_vault.license_gate",
    # sources
    "VALID_CATEGORIES": "cosplaydad.cad.organic_vault.sources",
    "SearchResult": "cosplaydad.cad.organic_vault.sources",
    "fetch_donor": "cosplaydad.cad.organic_vault.sources",
    "find_vault_root": "cosplaydad.cad.organic_vault.sources",
    "ingest_mesh_to_normalized_stl": "cosplaydad.cad.organic_vault.sources",
    "list_vault_donors": "cosplaydad.cad.organic_vault.sources",
    "register_local_scan": "cosplaydad.cad.organic_vault.sources",
    "register_nih3d_scan": "cosplaydad.cad.organic_vault.sources",
    "render_donor_contact_sheet": "cosplaydad.cad.organic_vault.sources",
    "search_donors": "cosplaydad.cad.organic_vault.sources",
    "search_local_vault": "cosplaydad.cad.organic_vault.sources",
    "search_morphosource": "cosplaydad.cad.organic_vault.sources",
    "search_polyhaven": "cosplaydad.cad.organic_vault.sources",
    "search_scantheworld": "cosplaydad.cad.organic_vault.sources",
    "search_sketchfab": "cosplaydad.cad.organic_vault.sources",
    "search_sketchfab_cc0": "cosplaydad.cad.organic_vault.sources",
    "search_smithsonian": "cosplaydad.cad.organic_vault.sources",
    # taxonomy
    "TAXONOMY_SYNONYMS": "cosplaydad.cad.organic_vault.taxonomy",
    "expand_query_token_groups": "cosplaydad.cad.organic_vault.taxonomy",
    "matches_expanded_query": "cosplaydad.cad.organic_vault.taxonomy",
}

__all__ = sorted(_SYMBOL_TO_MODULE)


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
