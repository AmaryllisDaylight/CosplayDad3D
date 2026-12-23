#!/usr/bin/env python3
"""
MW_253 Procedural CAD & Mechanical QA Generator
===============================================
Model: VortexFlip 6 — Counter-Rotating 3-CW + 3-CCW Spiral Pass-Through Cone
Slug:  MW_253_VortexFlip_3CW_3CCW_Spiral_Cone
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
    model_code="MW_253",
    model_slug="MW_253_VortexFlip_3CW_3CCW_Spiral_Cone",
    display_name="VortexFlip 6",
    subtitle="Counter-Rotating 3-CCW + 3-CW Two-Way Spiral Pass-Through Cone",
    zones=[
        ChiralZoneSpec(
            name="Inner Right-Hand (+155 mm)",
            k_lobes=5,
            helix_lead_mm=+155.0,
            n_outer_layers=2,  # L1 core -> L2 shell -> L3_bore
            petal_depth_mm=10.2,
            profile_style="star",
            r_inner_val_override=6.2,
            tip_fillet=1.00,
            val_fillet=1.20,
        ),
        ChiralZoneSpec(
            name="Outer Left-Hand (-285 mm)",
            k_lobes=5,
            helix_lead_mm=-285.0,
            n_outer_layers=3,  # L3_outer inverter -> L4 -> L5 -> L6
            petal_depth_mm=15.2,
            profile_style="lotus",
            bridge_wall_mm=1.80,
            val_fillet=2.40,
        ),
    ],
    envelope=EnvelopeSpec(
        kind="cone",
        total_height_mm=124.0,
        z_cyl_collar=5.80,
        outer_margin_mm=1.60,
        r_dome_tip=4.20,
    ),
    two_tone_hex=("#E63946", "#219EBC"),  # Crimson Red + Electric Cyan
    layer_labels=[
        ("01_Inner_Core_RH",         "Layer 1 — Inner Right-Hand Core"),
        ("02_Inner_Mid_RH",          "Layer 2 — Inner Right-Hand Shell"),
        ("03_Chiral_Inverter_Bridge","Layer 3 — Chiral Inverter (RH-In / LH-Out)"),
        ("04_Outer_Inner_LH",        "Layer 4 — Outer Left-Hand Shell A"),
        ("05_Outer_Mid_LH",          "Layer 5 — Outer Left-Hand Shell B"),
        ("06_Outer_Crown_LH",        "Layer 6 — Outer Left-Hand Crown"),
    ],
    tags=[
        "counter rotating",
        "spiral cone",
        "passthrough fidget",
        "impossible cone",
        "6 layer spiral",
        "vortex fidget",
        "dual chirality",
        "two way passthrough",
        "optical illusion",
        "kinetic desk toy",
        "no supports",
        "zero ams",
        "cosplaydad3d",
        "mw253",
    ],
    hook_summary=(
        "**Six nested layers that literally REVERSE SPIN DIRECTION halfway up the cone!** "
        "VortexFlip 6 hides a dedicated **Chiral Inverter Bridge** inside Layer 3 (`1.80 mm` unbroken cylindrical wall) "
        "so Layers 1–3 twist right-handed (`+155 mm/rev`) while Layers 3–6 twist left-handed (`-265 mm/rev`). "
        "When assembled flush, the stripes flip direction cleanly across a mid-cone inversion horizon; when dropped or "
        "twisted, the inner and outer halves counter-rotate against each other in 100% two-way pass-through motion!"
    ),
)

if __name__ == "__main__":
    raise SystemExit(run_chiral_build(SPEC))
