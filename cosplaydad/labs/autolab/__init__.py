"""
AutoLab — Self-Grading, Self-Correcting Programmatic 3D CAD Lab Engine
======================================================================
Prop-agnostic iterative visual CAD engine implementing 5 core pillars:
  1. Zero-Quota Computer Vision Truth Engine (`vision_diff` + `interior_diff`):
     Exact orthographic STL silhouette vs. Target Concept mask (Silhouette IoU,
     Outer Envelope IoU, Internal Void Match, 40-station Width-Profile MAE,
     Symmetric Chamfer Distance, Red/Blue/Green Diff Maps, Concept Blueprint)
     PLUS lighting-invariant Interior Relief CV (`compare_interior_relief`:
     Interior SSIM, Cavity-NCC, Thin Edge-F1, Gradient Alignment, Relief Energy,
     and 5-Band Regional Interior Error Heatmaps).
  2. Unbiased Blind Shuffled A/B & Multi-Branch Tournament Judging (`judge`):
     Zero round numbers, zero score history, randomized A/B/(C) ordering,
     hidden key unshuffling, and Hard Keep-or-Revert gating.
  3. Error-Budget Bottleneck Routing (`ledger`):
     Strict 4-stage visual error hierarchy (Macro Silhouette -> Architecture/Voids
     -> Secondary Relief -> Micro-Ornament) plus automatic Parallel Branch Pivot
     on stall.
  4. Process Meta-Grader (`meta_grader`):
     Grades the lab methodology itself (Blind Win Rate, IoU Velocity, Revert
     Integrity, Technique ROI Leaderboard) and emits visual scorecards.
  5. Prop-Agnostic Watertight STL IO & QA (`mesh_io`).
"""

from cosplaydad.cad.edge_audit_render import (
    render_edge_on_audit4,
    render_zone_pbr_batch,
    save_zone_ids_for_stl,
)
from .interior_diff import compare_interior_relief
from .judge import (
    build_blind_judge_prompt,
    compose_blind_ab_sheet,
    compose_blind_tournament_sheet,
    compose_evolution_strip,
    compose_showdown_board,
    decide_dual_tier,
    unshuffle_and_decide,
)
from .ledger import AutoLabLedger, route_next_bottleneck
from .mesh_io import audit_prop_stl, export_manifold_stl
from .meta_grader import grade_process, render_process_scorecard_image
from .part_lab import compose_part_macro_blind_ab
from .vision_diff import (
    compare_stl_to_concept,
    compute_relief_contrast,
    extract_concept_blueprint,
    extract_concept_mask,
    rasterize_stl_front_mask,
)

__all__ = [
    "AutoLabLedger",
    "audit_prop_stl",
    "build_blind_judge_prompt",
    "compare_interior_relief",
    "compare_stl_to_concept",
    "compose_blind_ab_sheet",
    "compose_blind_tournament_sheet",
    "compose_evolution_strip",
    "compose_part_macro_blind_ab",
    "compose_showdown_board",
    "compute_relief_contrast",
    "decide_dual_tier",
    "export_manifold_stl",
    "extract_concept_blueprint",
    "extract_concept_mask",
    "grade_process",
    "rasterize_stl_front_mask",
    "render_edge_on_audit4",
    "render_process_scorecard_image",
    "render_zone_pbr_batch",
    "route_next_bottleneck",
    "save_zone_ids_for_stl",
    "unshuffle_and_decide",
]
