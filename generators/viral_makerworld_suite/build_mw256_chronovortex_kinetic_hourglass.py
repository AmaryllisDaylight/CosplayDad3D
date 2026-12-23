#!/usr/bin/env python3
"""
MW_256 Procedural CAD & Mechanical QA Generator
===============================================
Model: ChronoVortex 6 — Symmetric Flip-Over Counter-Rotating Kinetic Hourglass
Slug:  MW_256_ChronoVortex_CounterSpin_Kinetic_Hourglass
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
    model_code="MW_256",
    model_slug="MW_256_ChronoVortex_CounterSpin_Kinetic_Hourglass",
    display_name="ChronoVortex 6",
    subtitle="Symmetric Flip-Over Counter-Spin 6-Layer Kinetic Hourglass",
    zones=[
        ChiralZoneSpec(
            name="Inner Turbo Core (+122 mm)",
            k_lobes=5,
            helix_lead_mm=+122.0,  # 2.1x faster right-hand spin inside!
            n_outer_layers=2,      # L1 core -> L2 -> L3_bore
            petal_depth_mm=9.6,
            profile_style="star",
            r_inner_val_override=6.0,
            tip_fillet=1.00,
            val_fillet=1.25,
        ),
        ChiralZoneSpec(
            name="Outer Hourglass Cage (-260 mm)",
            k_lobes=5,
            helix_lead_mm=-260.0,  # Smooth counter-rotating hourglass shell!
            n_outer_layers=3,      # L3_outer inverter -> L4 -> L5 -> L6
            petal_depth_mm=15.6,
            profile_style="lotus",
            bridge_wall_mm=1.80,
            val_fillet=2.40,
        ),
    ],
    envelope=EnvelopeSpec(
        kind="hourglass",
        total_height_mm=104.0,
        z_cyl_collar=8.50,
        outer_margin_mm=1.60,
        hourglass_waist_margin=4.40,
        symmetric_top_chamfer=True,
    ),
    two_tone_hex=("#219EBC", "#FCBF49"),  # Electric Cyan + Imperial Gold
    layer_labels=[
        ("01_Core_Turbo_RH",         "Layer 1 — Full-Height Turbo Core (2.1x RH)"),
        ("02_Inner_Mid_RH",          "Layer 2 — Inner Turbo Shell (2.1x RH)"),
        ("03_Hourglass_Inverter",    "Layer 3 — Chiral Inverter (RH-In / LH-Out)"),
        ("04_Waist_Cage_Inner_LH",   "Layer 4 — Caged Hourglass Shell A (LH)"),
        ("05_Waist_Cage_Mid_LH",     "Layer 5 — Caged Hourglass Shell B (LH)"),
        ("06_Outer_Hourglass_LH",    "Layer 6 — Outer Sculpted Hourglass Frame (LH)"),
    ],
    tags=[
        "kinetic hourglass",
        "counter rotating",
        "endless fidget",
        "passthrough fidget",
        "6 layer spiral",
        "vortex hourglass",
        "two way passthrough",
        "flip fidget",
        "desk sculpture",
        "optical illusion",
        "no supports",
        "zero ams",
        "cosplaydad3d",
        "mw256",
    ],
    hook_summary=(
        "**An endless, flip-over 6-layer counter-rotating kinetic hourglass!** Unlike cones where outer layers terminate short, "
        "**ChronoVortex 6** keeps ALL 6 layers full `104 mm` height with dead-flat chamfered crowns on BOTH ends and a sculpted "
        "pinched hourglass waist (`81 mm` ends -> `53 mm` waist) that opens 5 sweeping spiral viewing windows straight into the "
        "counter-spinning core! Flip it on your desk and watch the outer cage spiral left while the inner turbo core spins 2.1× faster right!"
    ),
)

if __name__ == "__main__":
    raise SystemExit(run_chiral_build(SPEC))
