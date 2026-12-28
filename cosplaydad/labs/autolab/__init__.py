"""
AutoLab — Self-Grading, Self-Correcting Programmatic 3D CAD Lab Engine
======================================================================
PEP 562 Lazy-Loaded package (sub-50ms cold import while preserving 100%
backwards compatibility for every `from cosplaydad.labs.autolab import ...`!).

Core Pillars:
  1. Zero-Quota Computer Vision Truth Engine (`vision_diff` + `interior_diff`)
  2. Fail-Closed Blind Shuffled A/B & Multi-Branch Tournament Judging (`judge`)
  3. Error-Budget Bottleneck Routing & Append-Only Experiment Ledger (`ledger`)
  4. Process Meta-Grader (`meta_grader`)
  5. Prop-Agnostic Watertight STL IO & QA (`mesh_io`)
  6. Production Concept-to-STL Pipelines (`pipelines`) & Session Controller (`session`)
"""

from __future__ import annotations

import importlib
from typing import Any, Dict, List

_SUBMODULES = frozenset(
    {
        "cli",
        "ferrari_bridge",
        "ferrari_verifiers",
        "interior_diff",
        "judge",
        "ledger",
        "mesh_io",
        "meta_grader",
        "part_lab",
        "pipelines",
        "session",
        "terrain_compiler",
        "vision_diff",
    }
)

_SYMBOL_TO_MODULE: Dict[str, str] = {
    # edge_audit_render
    "render_edge_on_audit4": "cosplaydad.cad.edge_audit_render",
    "render_zone_pbr_batch": "cosplaydad.cad.edge_audit_render",
    "save_zone_ids_for_stl": "cosplaydad.cad.edge_audit_render",
    # interior_diff
    "compare_interior_relief": "cosplaydad.labs.autolab.interior_diff",
    # judge
    "build_blind_judge_prompt": "cosplaydad.labs.autolab.judge",
    "compose_blind_ab_sheet": "cosplaydad.labs.autolab.judge",
    "compose_blind_tournament_sheet": "cosplaydad.labs.autolab.judge",
    "compose_evolution_strip": "cosplaydad.labs.autolab.judge",
    "compose_showdown_board": "cosplaydad.labs.autolab.judge",
    "decide_dual_tier": "cosplaydad.labs.autolab.judge",
    "unshuffle_and_decide": "cosplaydad.labs.autolab.judge",
    # ledger
    "AutoLabLedger": "cosplaydad.labs.autolab.ledger",
    "route_next_bottleneck": "cosplaydad.labs.autolab.ledger",
    # long_prop_audit
    "audit_assembled_long_prop": "cosplaydad.cad.long_prop_audit",
    "audit_long_prop_3mf": "cosplaydad.cad.long_prop_audit",
    "compare_spine_rods": "cosplaydad.cad.long_prop_audit",
    # mesh_io
    "audit_prop_stl": "cosplaydad.labs.autolab.mesh_io",
    "export_manifold_stl": "cosplaydad.labs.autolab.mesh_io",
    # meta_grader
    "grade_process": "cosplaydad.labs.autolab.meta_grader",
    "render_process_scorecard_image": "cosplaydad.labs.autolab.meta_grader",
    # part_lab
    "compose_part_macro_blind_ab": "cosplaydad.labs.autolab.part_lab",
    # ferrari_verifiers & ferrari_bridge (Wave-1 CAD Ferraris wired into AutoLab)
    "AutoLabFerrariMixin": "cosplaydad.labs.autolab.ferrari_bridge",
    "DomainSuiteResult": "cosplaydad.labs.autolab.ferrari_verifiers",
    "DomainVerifierRegistry": "cosplaydad.labs.autolab.ferrari_verifiers",
    "SessionFerrariConfig": "cosplaydad.labs.autolab.ferrari_bridge",
    "VerifierResult": "cosplaydad.labs.autolab.ferrari_verifiers",
    "build_and_verify_kit": "cosplaydad.labs.autolab.ferrari_bridge",
    "evaluate_round_ferrari": "cosplaydad.labs.autolab.ferrari_bridge",
    "ferrari_round_qa_gate": "cosplaydad.labs.autolab.ferrari_bridge",
    "get_default_registry": "cosplaydad.labs.autolab.ferrari_verifiers",
    "make_ferrari_session": "cosplaydad.labs.autolab.ferrari_bridge",
    "verify_ferrari_cli": "cosplaydad.labs.autolab.ferrari_bridge",
    "verify_mechatronics_conduit": "cosplaydad.labs.autolab.ferrari_verifiers",
    "verify_mechanism_kinematics": "cosplaydad.labs.autolab.ferrari_verifiers",
    "verify_printcraft_slicer": "cosplaydad.labs.autolab.ferrari_verifiers",
    "verify_surface_and_inlay": "cosplaydad.labs.autolab.ferrari_verifiers",
    "verify_wearable_ergo": "cosplaydad.labs.autolab.ferrari_verifiers",
    # pipelines
    "OrganicPipelineConfig": "cosplaydad.labs.autolab.pipelines",
    "PhotoFramePipelineConfig": "cosplaydad.labs.autolab.pipelines",
    "TerrainPipelineConfig": "cosplaydad.labs.autolab.pipelines",
    "WeaponPipelineConfig": "cosplaydad.labs.autolab.pipelines",
    "build_organic_from_concept": "cosplaydad.labs.autolab.pipelines",
    "build_photoframe_from_concept": "cosplaydad.labs.autolab.pipelines",
    "build_terrain_from_concept": "cosplaydad.labs.autolab.pipelines",
    "build_weapon_from_concept": "cosplaydad.labs.autolab.pipelines",
    "render_audit_bundle": "cosplaydad.labs.autolab.pipelines",
    "verify_pipeline_output": "cosplaydad.labs.autolab.pipelines",
    # terrain_audit & terrain_compiler
    "ARCHETYPE_PROFILES": "cosplaydad.labs.autolab.terrain_compiler",
    "TerrainAuditSpec": "cosplaydad.cad.terrain_audit",
    "TerrainBlueprint": "cosplaydad.labs.autolab.terrain_compiler",
    "audit_terrain_ip_metadata": "cosplaydad.cad.terrain_audit",
    "audit_terrain_stl": "cosplaydad.cad.terrain_audit",
    "compile_terrain_blueprint": "cosplaydad.labs.autolab.terrain_compiler",
    "extract_terrain_visual_signature": "cosplaydad.labs.autolab.terrain_compiler",
    "verify_underside_foundry_shield": "cosplaydad.labs.autolab.terrain_compiler",
    # session
    "AutoLabSession": "cosplaydad.labs.autolab.session",
    # vision_diff
    "compare_stl_orientation_locked": "cosplaydad.labs.autolab.vision_diff",
    "compare_stl_to_concept": "cosplaydad.labs.autolab.vision_diff",
    "compute_relief_contrast": "cosplaydad.labs.autolab.vision_diff",
    "extract_concept_blueprint": "cosplaydad.labs.autolab.vision_diff",
    "extract_concept_mask": "cosplaydad.labs.autolab.vision_diff",
    "rasterize_stl_front_mask": "cosplaydad.labs.autolab.vision_diff",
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
