#!/usr/bin/env python3
"""
MW_49 10-Cycle Sweetspot R&D — Checkpoint 1 Builder & Renderer (Cycles C01 -> C03)
===================================================================================
Builds and renders the foundational architecture cycles (`C01`, `C02`, `C03`) directly against
`MW_49AL` (`103.48 x 74.81 x 212.98 mm`, `206.7 g`):
  - `C01`: Sleek `1:1.37` Tripartite Shield Chassis (`103.5 x 74.8 x 213 mm`, Shield-Pointed V-Chevron Cuff,
           Horizontal Rolled Elbow Collar, Quiet Split-Timber Side Planks, Sunken Forest Bays, `0/9000` holes).
  - `C02`: 5-Octave Non-Periodic Carved Split-Oak FBM (`0` periodic `sin()` waves!) + 6 Grain-Deflecting
           Raised Spiral Branch-Knothole Whorls (`3` per side plank) + Carved Plank Edge Bevels & Fissures.
  - `C03`: 5-Strand Intertwining Central Heartwood Y-Trunk physically indented `-0.75 mm` beneath 3 Multi-Wrap
           Twisted Rope Lashings (`Z = 56, 106, 146 mm`) + Diagonal Wrist Root Bundles + Rolled Collar Roots.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import mw49_druid_10cycle_forge as f49
import organic_morphogenesis_lib as org


# Canonical 6 Asymmetric Spiral Branch-Knothole Whorls (`3` Left Plank, `3` Right Plank)
MW49_PLANK_KNOTS: list[tuple[float, float, float, float, float]] = [
    (-37.5,  48.0, 5.4, 7.2, +1.0),
    (-39.0, 104.0, 6.2, 8.4, -1.0),
    (-36.5, 154.0, 5.0, 6.8, +1.0),
    (+37.0,  58.0, 5.6, 7.5, -1.0),
    (+38.8, 118.0, 6.0, 8.1, +1.0),
    (+36.2, 162.0, 4.8, 6.5, -1.0),
]


def build_c02_bark_and_knots_relief(
    ug: np.ndarray,
    vg: np.ndarray,
    zones: dict[str, np.ndarray],
    plank_grain_amp: float = 1.15,
    knot_scale: float = 1.0,
) -> np.ndarray:
    """Computes `z_shell_uv` adding non-periodic carved bog-oak timber FBM + 6 spiral knotholes to `z_tri`."""
    z_knot, u_defl = f49.stamp_spiral_plank_knotholes(ug, vg, MW49_PLANK_KNOTS)

    # Non-periodic 5-octave split-oak wood grain (deflected organically around every spiral knot!)
    grain_planks = f49.nonperiodic_wood_grain_fbm(
        ug + u_defl, vg, seed=4901, u_scale=0.25, v_scale=0.028, octaves=5, warp_mm=3.5
    )
    # Deeper dark forest-bark crag grain inside the recessed forest-floor bays (`amp = 0.75 mm` so bays read rich, not plastic)
    grain_bays = f49.nonperiodic_wood_grain_fbm(
        ug * 1.15, vg * 1.1, seed=4933, u_scale=0.32, v_scale=0.048, octaves=4, warp_mm=2.6
    )

    abs_u = np.abs(ug)
    u_plank_in = zones["u_plank_in"]
    u_vis = zones["u_vis"]

    # Confine spiral knots & split-timber grain strictly to the visible side-plank cheeks (`u_plank_in .. u_vis`)!
    plank_env = (
        org.smoothstep_np(u_plank_in - 0.8, u_plank_in + 2.4, abs_u)
        * org.smoothstep_np(u_vis + 0.5, u_vis - 2.6, abs_u)
        * org.smoothstep_np(186.0, 178.0, vg)
        * org.smoothstep_np(9.0, 15.0, vg)
    )

    # Crisp hand-split longitudinal check-cracks (`2` natural timber checks per cheek)
    check1 = -1.15 * np.exp(-(((abs_u - (u_plank_in + 6.8 + 1.2 * np.sin(0.04 * vg))) / 0.85) ** 2)) * org.smoothstep_np(55.0, 95.0, vg) * org.smoothstep_np(165.0, 130.0, vg)
    check2 = -0.95 * np.exp(-(((abs_u - (u_plank_in + 12.2 - 1.0 * np.cos(0.05 * vg))) / 0.78) ** 2)) * org.smoothstep_np(20.0, 45.0, vg) * org.smoothstep_np(98.0, 72.0, vg)
    # Crisp carved inner plank border chamfer step into the recessed shadow bay!
    inner_rib = 0.85 * np.exp(-(((abs_u - (u_plank_in + 1.4)) / 1.35) ** 2)) * org.smoothstep_np(184.0, 176.0, vg) * org.smoothstep_np(11.0, 18.0, vg)

    # Transverse bark wrinkles on the horizontal rolled top elbow collar
    collar_grain = 0.85 * (
        f49.nonperiodic_wood_grain_fbm(vg * 0.8, ug * 0.45, seed=4951, u_scale=0.30, v_scale=0.05, octaves=4, warp_mm=2.0) - 0.45
    ) * zones["in_top_collar"].astype(np.float64)

    bay_env = zones["recess_bay_mask"].astype(np.float64)

    z_out = (
        zones["z_tri"]
        + plank_env * (plank_grain_amp * (grain_planks - 0.42) + knot_scale * z_knot + check1 + check2 + inner_rib)
        + collar_grain
        + bay_env * (0.68 * (grain_bays - 0.45))
    )
    return z_out


def main() -> None:
    lab_dir = f49.get_v6_mw49_lab_dir()
    carrier = f49.MW49DruidCarrier()
    arm_stl = lab_dir / "MW49_Verify_5ft9_195lb_Forearm_Right_mm.stl"
    m_arm = f49.load_mw49_positioned_forearm(carrier, save_stl=arm_stl)

    us, vs, ug, vg, du, dv = f49.make_mw49_uv_grid(du_target=0.52, dv_target=0.54)
    zones = f49.build_mw49_tripartite_hull_and_zones(
        ug, vg, du, dv, plank_inner_u=28.5, bay_depth_mm=3.95, plank_z_mm=8.35, collar_z_mm=9.15
    )

    metrics: list[dict] = []

    # --------------------------------------------------------------------------
    # CYCLE 01: Tripartite Shield Chassis & Exact MW_49AL Proportions
    # --------------------------------------------------------------------------
    t0 = time.perf_counter()
    print("\n=== [C01] Building Tripartite Shield Chassis (1:1.37 Cone + V-Cuff + Rolled Collar) ===", flush=True)
    # Add a subtle central crown crest rise on C01..C04 so Z-height tracks ~196-213mm smoothly as crown elements arrive
    m1 = f49.compile_and_audit_mw49_cycle(
        cycle_code="C01",
        title="Tripartite Shield Chassis & 1:1.37 Taper",
        hypothesis="Lock exact MW_49AL 103.5x74.8mm sleek forearm cone, Shield-Pointed V-Chevron cuff (eliminating PVC-pipe bottom!), horizontal rolled elbow collar, quiet side-plank zones, and 4.4mm recessed forest-floor shadow bays.",
        carrier=carrier,
        us=us,
        vs=vs,
        hull_sdf=zones["hull_sdf"],
        recess_bay_mask=zones["recess_bay_mask"],
        z_shell_uv=zones["z_tri"],
        chin_pad_mask=zones["chin_pad_mask"],
        m_pre_taubin_parts=[],
        m_post_taubin_parts=[],
        m_arm=m_arm,
        out_stl=lab_dir / "MW49_Prog_C01_TripartiteChassis.stl",
        embercore_mode=False,
        shell_edge_len=0.72,
        taubin_steps=3,
        t0_start=t0,
    )
    metrics.append(m1)

    # --------------------------------------------------------------------------
    # CYCLE 02: 5-Octave Non-Periodic Carved Bog-Oak FBM + 6 Spiral Knotholes
    # --------------------------------------------------------------------------
    t0 = time.perf_counter()
    print("\n=== [C02] Adding 5-Octave Non-Periodic Split-Oak FBM + 6 Grain-Deflecting Spiral Knotholes ===", flush=True)
    z_c02 = build_c02_bark_and_knots_relief(ug, vg, zones, plank_grain_amp=1.22, knot_scale=1.0)
    m2 = f49.compile_and_audit_mw49_cycle(
        cycle_code="C02",
        title="Non-Periodic Carved Oak FBM & 6 Spiral Plank Knotholes",
        hypothesis="Replace periodic sin() waves with 5-octave domain-warped longitudinal split-oak FBM (lacunarity 2.137) deflected via potential-flow dipoles around 6 raised concentric spiral branch-knothole whorls.",
        carrier=carrier,
        us=us,
        vs=vs,
        hull_sdf=zones["hull_sdf"],
        recess_bay_mask=zones["recess_bay_mask"],
        z_shell_uv=z_c02,
        chin_pad_mask=zones["chin_pad_mask"],
        m_pre_taubin_parts=[],
        m_post_taubin_parts=[],
        m_arm=m_arm,
        out_stl=lab_dir / "MW49_Prog_C02_NonPeriodicTimber_SpiralKnots.stl",
        embercore_mode=False,
        shell_edge_len=0.66,
        taubin_steps=2,
        t0_start=t0,
    )
    metrics.append(m2)

    # --------------------------------------------------------------------------
    # CYCLE 03: 5-Strand Cord-Lashed Braided Heartwood Y-Trunk & Diagonal Roots
    # --------------------------------------------------------------------------
    t0 = time.perf_counter()
    print("\n=== [C03] Adding 5-Strand Braided Central Y-Trunk + 3 Multi-Wrap Twisted Rope Lashings ===", flush=True)
    m_trunks, m_ropes = f49.build_cord_lashed_braided_y_trunk(
        carrier,
        lashing_z_levels=(56.0, 106.0, 146.0),
        pinch_under_rope_mm=0.80,
        with_diagonal_wrist_roots=True,
    )
    m3 = f49.compile_and_audit_mw49_cycle(
        cycle_code="C03",
        title="Braided Heartwood Y-Trunk & 3 Twisted Rope Lashings",
        hypothesis="Sculpt 5 intertwining central heartwood cords physically indented -0.80mm beneath 3 multi-wrap 3-strand twisted rope lashings (Z=56, 106, 146mm), diagonal V-cuff wrist root bundles, and rolled elbow collar roots.",
        carrier=carrier,
        us=us,
        vs=vs,
        hull_sdf=zones["hull_sdf"],
        recess_bay_mask=zones["recess_bay_mask"],
        z_shell_uv=z_c02,
        chin_pad_mask=zones["chin_pad_mask"],
        m_pre_taubin_parts=[m_trunks],
        m_post_taubin_parts=[m_ropes],
        m_arm=m_arm,
        out_stl=lab_dir / "MW49_Prog_C03_LashedBraidedYTrunk.stl",
        embercore_mode=False,
        shell_edge_len=0.66,
        taubin_steps=2,
        t0_start=t0,
    )
    metrics.append(m3)

    out_json = lab_dir / "mw49_cycles_c01_c03_metrics.json"
    out_json.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"\n[Checkpoint 1 Telemetry Saved] -> {out_json}", flush=True)

    # Render C00 (MW_49AL baseline) + C01, C02, C03 in Blender 5.2 Cycles!
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "render_mw49_10cycle_lab.py"), "--codes", "C01", "C02", "C03"],
        check=True,
    )


if __name__ == "__main__":
    main()
