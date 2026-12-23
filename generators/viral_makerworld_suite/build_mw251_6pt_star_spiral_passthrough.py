#!/usr/bin/env python3
"""
MW_251 Procedural CAD & Mechanical QA Generator
===============================================
Model: HexaStar 6 — 6-Layer 6-Point Faceted Star Two-Way Spiral Pass-Through
Slug:  MW_251_Six_Layer_6Pt_Star_Spiral_Passthrough
"""

from __future__ import annotations

import sys
from pathlib import Path

SUITE_DIR = Path(__file__).resolve().parent
if str(SUITE_DIR) not in sys.path:
    sys.path.insert(0, str(SUITE_DIR))

from spiral_star_passthrough_engine import StarPassthroughSpec, run_star_build

SPEC = StarPassthroughSpec(
    model_code="MW_251",
    model_slug="MW_251_Six_Layer_6Pt_Star_Spiral_Passthrough",
    display_name="HexaStar 6",
    subtitle="6-Point Faceted Star Pyramid | 6 Separate Colorable Layers | True Two-Way Pass-Through",
    k_points=6,
    n_layers=6,
    r_core_val=10.20,
    r_core_tip=30.40,
    core_tip_fillet=1.40,
    core_val_fillet=1.80,
    wall_xy_mm=1.20,
    gap_3d_mm=0.36,
    helix_lead_mm=265.00,
    env_val_margin=1.45,
    env_tip_ratio=1.29,
    env_tip_fillet=1.50,
    env_val_fillet=1.80,
    z_cyl_collar=5.60,
    total_height_mm=128.00,
    two_tone_hex=("#219EBC", "#FCBF49"),  # Electric Cyan (Odd) + Imperial Gold (Even)
    tags=[
        "spiral star",
        "6 point star",
        "hexagram",
        "passthrough fidget",
        "impossible star",
        "6 layer spiral",
        "spiral pyramid",
        "kinetic desk toy",
        "optical illusion",
        "two way passthrough",
        "rainbow fidget",
        "no supports",
        "zero ams",
        "cosplaydad3d",
        "mw251",
    ],
)

if __name__ == "__main__":
    raise SystemExit(run_star_build(SPEC))
