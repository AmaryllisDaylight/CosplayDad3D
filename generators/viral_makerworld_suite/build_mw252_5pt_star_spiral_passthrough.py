#!/usr/bin/env python3
"""
MW_252 Procedural CAD & Mechanical QA Generator
===============================================
Model: PentaStar 6 — 6-Layer 5-Point Faceted Star Two-Way Spiral Pass-Through
Slug:  MW_252_Six_Layer_5Pt_Star_Spiral_Passthrough
"""

from __future__ import annotations

import sys
from pathlib import Path

SUITE_DIR = Path(__file__).resolve().parent
if str(SUITE_DIR) not in sys.path:
    sys.path.insert(0, str(SUITE_DIR))

from spiral_star_passthrough_engine import StarPassthroughSpec, run_star_build

SPEC = StarPassthroughSpec(
    model_code="MW_252",
    model_slug="MW_252_Six_Layer_5Pt_Star_Spiral_Passthrough",
    display_name="PentaStar 6",
    subtitle="5-Point Faceted Star Pyramid | 6 Separate Colorable Layers | True Two-Way Pass-Through",
    k_points=5,
    n_layers=6,
    r_core_val=8.60,
    r_core_tip=28.80,
    core_tip_fillet=1.40,
    core_val_fillet=1.80,
    wall_xy_mm=1.20,
    gap_3d_mm=0.36,
    helix_lead_mm=248.00,
    env_val_margin=1.45,
    env_tip_ratio=1.36,
    env_tip_fillet=1.50,
    env_val_fillet=1.80,
    z_cyl_collar=5.60,
    total_height_mm=122.00,
    two_tone_hex=("#7209B7", "#F77F00"),  # Royal Violet (Odd) + Ember Orange (Even)
    tags=[
        "spiral star",
        "5 point star",
        "pentagram star",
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
        "mw252",
    ],
)

if __name__ == "__main__":
    raise SystemExit(run_star_build(SPEC))
