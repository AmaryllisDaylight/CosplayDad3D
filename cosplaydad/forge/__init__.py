"""
`@CosplayDad3D Forge` — Dual-Source Generative Cosplay CAD SDK (`cosplaydad.forge`)
===================================================================================
Unites:
  - `BodySpec` & 6 anatomical carriers (`Bracer`, `Pauldron`, `Cuirass`, `Greave`, `Helmet`, `HandProp`)
  - `ArmorDNA` / `StaffDNA` / `SuitDNA` + zone-harmonized `randomize_dna()`
  - Programmatic multi-slot armor & `MW_42` modular EmberCore staff generation
  - Strictly read-only processed-mesh catalog indexing & segmented refitting
  - 5.0 mm printable Fit-Test Ring slicer
  - Gemini 4-study Paint Concept Lookbook & Cosplay Paint Recipes
"""

from cosplaydad.forge.body_spec import (
    BODY_PRESETS,
    REFERENCE_OBJECTS_MM,
    BodySpec,
    build_body_from_archetype,
    get_body_preset,
    parse_length_to_mm,
    ramanujan_ellipse_circ,
    solve_body_from_photo_widths,
)
from cosplaydad.forge.carriers import build_carrier_for_slot
from cosplaydad.forge.dna import (
    EQUIPMENT_SLOTS,
    THEME_REGISTRY,
    ArmorDNA,
    ForgeItemSpec,
    StaffDNA,
    SuitDNA,
    randomize_dna,
)
from cosplaydad.forge.fit_ring import slice_fit_ring
from cosplaydad.forge.mesh_ingestor import refit_mesh_to_body
from cosplaydad.forge.paint_studio import FINISH_PRESETS, generate_paint_lookbook
from cosplaydad.forge.programmatic_router import forge_piece, forge_suit

__all__ = [
    "BODY_PRESETS",
    "EQUIPMENT_SLOTS",
    "FINISH_PRESETS",
    "REFERENCE_OBJECTS_MM",
    "THEME_REGISTRY",
    "ArmorDNA",
    "BodySpec",
    "ForgeItemSpec",
    "StaffDNA",
    "SuitDNA",
    "build_body_from_archetype",
    "build_carrier_for_slot",
    "forge_piece",
    "forge_suit",
    "generate_paint_lookbook",
    "get_body_preset",
    "parse_length_to_mm",
    "ramanujan_ellipse_circ",
    "randomize_dna",
    "refit_mesh_to_body",
    "slice_fit_ring",
    "solve_body_from_photo_widths",
]
