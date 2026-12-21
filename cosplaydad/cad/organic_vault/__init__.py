"""
@CosplayDad3D Organic CC0 Donor Vault & Chimera Forge (`cosplaydad.cad.organic_vault`)
======================================================================================
License-locked CC0 / Public Domain organic 3D scan sourcing (Smithsonian 3D w/
Plain-English <-> Latin biology translator, Poly Haven 3D, Sketchfab CC0, NIH 3D
CC0 bridge, MakeHuman/MPFB2 parametric human/face/bust/hand generator, & Local
User Scans) paired with botanical solidification, organic relief stamping,
chimera mutation operators, and the mathematical Anti-Clone Novelty Gate.
"""

from .chimera import (
    SUBSTANTIVE_TRANSFORMS,
    NoveltyAuditResult,
    NoveltyGateError,
    carve_asymmetric_battle_scars,
    export_forged_derivative,
    fuse_with_hardware,
    load_trimesh,
    sample_organic_heightmap,
    solidify_botanical_donor,
    splice_chimera_donors,
    stamp_organic_relief_onto_surface,
    stylize_anatomical_warp,
    trimesh_to_watertight_manifold,
    twist_and_bend_along_spine,
    verify_transformative_divergence,
)
from .human_anatomy import (
    HUMAN_PARTS,
    HUMAN_STYLE_PRESETS,
    generate_human_donor,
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
    register_nih3d_scan,
    render_donor_contact_sheet,
    search_donors,
    search_local_vault,
    search_polyhaven,
    search_sketchfab_cc0,
    search_smithsonian,
)
from .taxonomy import (
    TAXONOMY_SYNONYMS,
    expand_query_token_groups,
    matches_expanded_query,
)

__all__ = [
    "ALLOWED_LICENSES",
    "BLOCKED_DOMAINS",
    "HUMAN_PARTS",
    "HUMAN_STYLE_PRESETS",
    "SUBSTANTIVE_TRANSFORMS",
    "TAXONOMY_SYNONYMS",
    "VALID_CATEGORIES",
    "DerivativeProvenance",
    "DonorProvenance",
    "LicenseViolationError",
    "NoveltyAuditResult",
    "NoveltyGateError",
    "SearchResult",
    "assert_commercial_safe_license",
    "carve_asymmetric_battle_scars",
    "expand_query_token_groups",
    "export_forged_derivative",
    "fetch_donor",
    "find_vault_root",
    "fuse_with_hardware",
    "generate_human_donor",
    "ingest_mesh_to_normalized_stl",
    "list_vault_donors",
    "load_trimesh",
    "matches_expanded_query",
    "register_local_scan",
    "register_nih3d_scan",
    "render_donor_contact_sheet",
    "sample_organic_heightmap",
    "search_donors",
    "search_local_vault",
    "search_polyhaven",
    "search_sketchfab_cc0",
    "search_smithsonian",
    "solidify_botanical_donor",
    "splice_chimera_donors",
    "stamp_organic_relief_onto_surface",
    "stylize_anatomical_warp",
    "trimesh_to_watertight_manifold",
    "twist_and_bend_along_spine",
    "verify_transformative_divergence",
]
