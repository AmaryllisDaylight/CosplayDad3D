#!/usr/bin/env python3
"""
MW_254 Procedural CAD & Mechanical QA Generator
===============================================
Model: TurboShift 6 — 6-Point Star (-280) to 3-Blade Turbo (+108) Counter-Spin Pass-Through
Slug:  MW_254_TurboShift_6PtStar_To_3Blade_CounterSpin
"""

from __future__ import annotations

import sys
from pathlib import Path

SUITE_DIR = Path(__file__).resolve().parent
if str(SUITE_DIR) not in sys.path:
    sys.path.insert(0, str(SUITE_DIR))

from chiral_vortex_passthrough_engine import (
    ChiralModelSpec,
    ChiralZoneSpec,
    EnvelopeSpec,
    run_chiral_build,
)

SPEC = ChiralModelSpec(
    model_code="MW_254",
    model_slug="MW_254_TurboShift_6PtStar_To_3Blade_CounterSpin",
    display_name="TurboShift 6",
    subtitle="6-Point Star (-295 mm) to 2.3x Turbo 3-Blade (+128 mm) Counter-Spin Pass-Through",
    zones=[
        ChiralZoneSpec(
            name="Inner 3-Blade Turbo (+128 mm)",
            k_lobes=3,
            helix_lead_mm=+128.0,  # 2.3x FASTER & OPPOSITE spin!
            n_outer_layers=2,      # L1 core -> L2 -> L3_bore
            petal_depth_mm=11.8,
            profile_style="star",
            r_inner_val_override=6.2,
            tip_fillet=1.10,
            val_fillet=1.40,
        ),
        ChiralZoneSpec(
            name="Outer 6-Pt Star (-295 mm)",
            k_lobes=6,
            helix_lead_mm=-295.0,
            n_outer_layers=3,      # L3_outer inverter -> L4 -> L5 -> L6
            petal_depth_mm=10.6,
            profile_style="star",
            bridge_wall_mm=1.80,
            tip_fillet=1.20,
            val_fillet=1.50,
        ),
    ],
    envelope=EnvelopeSpec(
        kind="star_pyramid",
        total_height_mm=116.0,
        z_cyl_collar=5.80,
        outer_margin_mm=1.45,
        star_k_points=6,
        star_tip_ratio=1.24,
        star_tip_fillet=1.50,
        star_val_fillet=1.80,
    ),
    two_tone_hex=("#FCBF49", "#7209B7"),  # Imperial Gold + Royal Violet
    layer_labels=[
        ("01_Turbo_3Blade_Core",     "Layer 1 — 3-Blade Turbo Core (2.6x Fast RH)"),
        ("02_Turbo_3Blade_Mid",      "Layer 2 — 3-Blade Turbo Shell (2.6x Fast RH)"),
        ("03_TurboShift_Inverter",   "Layer 3 — Shape & Speed Inverter (3-Blade -> 6-Star)"),
        ("04_Star6_Inner_Shell",     "Layer 4 — 6-Point Star Shell A (Slow LH)"),
        ("05_Star6_Mid_Shell",       "Layer 5 — 6-Point Star Shell B (Slow LH)"),
        ("06_Star6_Outer_Pyramid",   "Layer 6 — 6-Point Faceted Star Outer Pyramid"),
    ],
    tags=[
        "counter rotating",
        "spiral star",
        "6 point star",
        "turbo spiral",
        "shape shifter",
        "passthrough fidget",
        "impossible star",
        "6 layer spiral",
        "two way passthrough",
        "kinetic desk toy",
        "optical illusion",
        "no supports",
        "zero ams",
        "cosplaydad3d",
        "mw254",
    ],
    hook_summary=(
        "**A slow 6-Point Faceted Star Pyramid on the outside — hiding a 2.6× faster counter-spinning 3-Blade Turbo Crystal inside!** "
        "Layer 3 acts as a **Triple Transformer** (flipping direction, jumping 2.6× in spin speed from `-280 mm/rev` to `+108 mm/rev`, "
        "AND morphing symmetry from 6-point star to 3-blade turbine). Drop it and watch the 3-blade inner spire rocket out spinning "
        "nearly three times faster in the opposite direction of the outer star!"
    ),
)

if __name__ == "__main__":
    raise SystemExit(run_chiral_build(SPEC))
