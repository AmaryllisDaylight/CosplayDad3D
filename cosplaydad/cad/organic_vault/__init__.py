"""
@CosplayDad3D Organic CC0 Donor Vault & Chimera Forge (`cosplaydad.cad.organic_vault`)
======================================================================================
License-locked CC0 / Public Domain organic 3D scan sourcing (Smithsonian 3D,
Poly Haven 3D, Sketchfab CC0, Local User Scans) paired with mandatory
programmatic mutation operators and a mathematical Anti-Clone Novelty Gate.
"""

from .chimera import (
    SUBSTANTIVE_TRANSFORMS,
    NoveltyAuditResult,
    NoveltyGateError,
    carve_asymmetric_battle_scars,
    export_forged_derivative,
    fuse_with_hardware,
    load_trimesh,
    splice_chimera_donors,
    stylize_anatomical_warp,
    trimesh_to_watertight_manifold,
    twist_and_bend_along_spine,
    verify_transformative_divergence,
)
from .license_gate import (
    ALLOWED_LICENSES,
    BLOCKED_DOMAINS,
    DerivativeProvenance,
    DonorProvenance,
    LicenseViolationError,
    assert_commercial_safe_license,
)
from .sources import (
    VALID_CATEGORIES,
    SearchResult,
    fetch_donor,
    find_vault_root,
    ingest_mesh_to_normalized_stl,
    list_vault_donors,
    register_local_scan,
    render_donor_contact_sheet,
    search_donors,
    search_local_vault,
    search_polyhaven,
    search_sketchfab_cc0,
    search_smithsonian,
)

__all__ = [
    "ALLOWED_LICENSES",
    "BLOCKED_DOMAINS",
    "SUBSTANTIVE_TRANSFORMS",
    "VALID_CATEGORIES",
    "DerivativeProvenance",
    "DonorProvenance",
    "LicenseViolationError",
    "NoveltyAuditResult",
    "NoveltyGateError",
    "SearchResult",
    "assert_commercial_safe_license",
    "carve_asymmetric_battle_scars",
    "export_forged_derivative",
    "fetch_donor",
    "find_vault_root",
    "fuse_with_hardware",
    "ingest_mesh_to_normalized_stl",
    "list_vault_donors",
    "load_trimesh",
    "register_local_scan",
    "render_donor_contact_sheet",
    "search_donors",
    "search_local_vault",
    "search_polyhaven",
    "search_sketchfab_cc0",
    "search_smithsonian",
    "splice_chimera_donors",
    "stylize_anatomical_warp",
    "trimesh_to_watertight_manifold",
    "twist_and_bend_along_spine",
    "verify_transformative_divergence",
]
