"""
FDM Presupport Engine v1 (`fb_s2_a2_fdm_presupport_engine`)
===========================================================
Procedural FDM presupport generator for 28-32mm GrimDad miniatures printed on
0.2 mm (and 0.4 mm) nozzles with slicer supports turned OFF.
"""

from .fdm_presupport_forge import (
    KeepOutZone,
    NozzleSpec,
    PresupportConfig,
    PresupportResult,
    SupportContact,
    SupportTree,
    SupportTreeSegment,
    TiltCandidateMetrics,
    TiltOptimizationResult,
    build_fdm_presupports,
    detect_overhang_islands,
    export_dual_outputs,
    optimize_mini_tilt,
    presupport_miniature,
    render_contact_map_diagnostic,
)

__all__ = [
    "KeepOutZone",
    "NozzleSpec",
    "PresupportConfig",
    "PresupportResult",
    "SupportContact",
    "SupportTree",
    "SupportTreeSegment",
    "TiltCandidateMetrics",
    "TiltOptimizationResult",
    "build_fdm_presupports",
    "detect_overhang_islands",
    "export_dual_outputs",
    "optimize_mini_tilt",
    "presupport_miniature",
    "render_contact_map_diagnostic",
]
