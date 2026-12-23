#!/usr/bin/env python3
"""
MW_255 Procedural CAD & Mechanical QA Generator
===============================================
Model: ZigZag 6 — Triple-Zone Double-Reversal (4-Lobe RH -> 5-Lobe LH -> 6-Lobe RH) Cone
Slug:  MW_255_ZigZag_DoubleReversal_CW_CCW_CW_Cone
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
    model_code="MW_255",
    model_slug="MW_255_ZigZag_DoubleReversal_CW_CCW_CW_Cone",
    display_name="ZigZag 6",
    subtitle="Double-Reversal 3-Zone (4-Lobe RH -> 5-Lobe LH -> 6-Lobe RH) Spiral Cone",
    zones=[
        ChiralZoneSpec(
            name="Zone 1: 4-Lobe Fast RH (+125 mm)",
            k_lobes=4,
            helix_lead_mm=+125.0,
            n_outer_layers=1,  # L1 core -> L2_bore
            petal_depth_mm=8.4,
            profile_style="star",
            r_inner_val_override=6.2,
            tip_fillet=0.95,
            val_fillet=1.10,
        ),
        ChiralZoneSpec(
            name="Zone 2: 5-Lobe Mid LH (-210 mm)",
            k_lobes=5,
            helix_lead_mm=-210.0,
            n_outer_layers=2,  # L2_outer Inverter #1 -> L3 -> L4_bore
            petal_depth_mm=9.2,
            profile_style="star",
            bridge_wall_mm=1.80,
            tip_fillet=1.05,
            val_fillet=1.25,
        ),
        ChiralZoneSpec(
            name="Zone 3: 6-Lobe Smooth RH (+295 mm)",
            k_lobes=6,
            helix_lead_mm=+295.0,
            n_outer_layers=2,  # L4_outer Inverter #2 -> L5 -> L6
            petal_depth_mm=10.6,
            profile_style="star",
            bridge_wall_mm=1.80,
            tip_fillet=1.15,
            val_fillet=1.40,
        ),
    ],
    envelope=EnvelopeSpec(
        kind="cone",
        total_height_mm=116.0,
        z_cyl_collar=5.80,
        outer_margin_mm=1.60,
        r_dome_tip=4.20,
    ),
    two_tone_hex=("#2A9D8F", "#F77F00"),  # Emerald Teal + Ember Orange
    layer_labels=[
        ("01_Zone1_Core_4L_RH",      "Layer 1 — Zone 1 Core (4-Lobe Fast RH)"),
        ("02_Inverter1_4RH_to_5LH",  "Layer 2 — Chiral Inverter #1 (4-RH -> 5-LH)"),
        ("03_Zone2_Mid_5L_LH",       "Layer 3 — Zone 2 Mid Shell (5-Lobe LH)"),
        ("04_Inverter2_5LH_to_6RH",  "Layer 4 — Chiral Inverter #2 (5-LH -> 6-RH)"),
        ("05_Zone3_Outer_6L_RH",     "Layer 5 — Zone 3 Shell (6-Lobe RH)"),
        ("06_Zone3_Crown_6L_RH",     "Layer 6 — Zone 3 Outer Crown (6-Lobe RH)"),
    ],
    tags=[
        "double reversal",
        "zigzag spiral",
        "counter rotating",
        "triple zone",
        "spiral cone",
        "passthrough fidget",
        "impossible cone",
        "6 layer spiral",
        "two way passthrough",
        "kinetic desk toy",
        "optical illusion",
        "no supports",
        "zero ams",
        "cosplaydad3d",
        "mw255",
    ],
    hook_summary=(
        "**Reverses spiral direction TWICE in one seamless cone (`Right -> Left -> Right`) AND steps up from 4 lobes -> 5 lobes -> 6 lobes!** "
        "Powered by TWO dedicated Chiral Inverter Bridges (`Layer 2` and `Layer 4`), ZigZag 6 creates three dramatic chevron bands climbing up "
        "an `85 × 136 mm` cone and three independent counter-spinning helical zones — all 100% two-way pass-through and support-free!"
    ),
)

if __name__ == "__main__":
    raise SystemExit(run_chiral_build(SPEC))
