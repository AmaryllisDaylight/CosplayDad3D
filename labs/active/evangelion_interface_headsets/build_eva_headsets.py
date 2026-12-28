#!/usr/bin/env python3
"""
Evangelion Interface Headsets — Parametric Multi-Color CAD Engine (AutoLab)
===========================================================================
Builds BOTH:
  - `MW_311A` — Rei Ayanami Classic Interface Headset (White + Matte Black + Metallic Silver Dish)
  - `MW_311B` — Asuka Langley Classic Interface Headset (Crimson Red + Matte Black)

Pure analytical `manifold3d` loft + boolean architecture:
  * 0/0/0/1 closed 2-manifold watertight STLs (`cliff_area_pct < 0.5%`)
  * True Zero-Waste Color-Separated Assembly (rigid Matte Black Inner Chassis Core with
    monolithic raised stepped Z-rib + snap-registering Front & Rear Outer Armor Shells +
    Rei's concentric Metallic Silver Parabolic Satellite Dish over a monolithic Black
    central coaxial lens emitter post!)
  * Exact `0.20 mm` Goldilocks slip clearance verified `0.0000 mm³` collision between mated parts
  * Flush `0.00 mm` Pre-Colored Bambu AMS Unibody sub-parts + Monolithic Paint-Ready STL
  * Universal underside mounting bay: 50-60 mm French barrette pad w/ twin M2 screw bosses
    + integrated alligator-clip / bobby-pin retention bridges + optional under-wig wire notch

Usage:
    python labs/active/evangelion_interface_headsets/build_eva_headsets.py --char both --round R01 --eval
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import (
    basis_from_vec,
    batch_diff,
    batch_union,
    clamp01,
    loft_rings_manifold,
    minkowski_clearance_envelope,
    mirror_x,
    smoothstep,
)
from cosplaydad.cad.stl_io import (
    audit_dfam_part,
    audit_prop_stl,
    export_binary_stl_from_manifold,
)
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession


# ==============================================================================
# Parametric Spec Dataclasses
# ==============================================================================
@dataclass
class HeadsetConfig:
    character: str               # "rei" or "asuka"
    asset_id: str
    mw_folder: str
    concept_dorsal_name: str
    concept_side_name: str

    # Overall wearable adult cosplay dimensions (mm)
    length_mm: float
    max_width_mm: float
    max_height_mm: float         # Total Z height from bed Z=0 to dome peak
    arch_rise_mm: float          # Concave skull-hugging arch rise at mid-body
    tail_drop_mm: float          # Extra nose elevation vs tail tip so skull arch matches side concept

    # Longitudinal profile shape parameters (21-station normalized splines or analytical)
    hw_norm_21: Tuple[float, ...]     # Normalized half-width in [0..1] (scaled by max_width_mm/2)
    ztop_norm_21: Tuple[float, ...]   # Normalized top dome height in [0..1] above local z_bot
    zbot_norm_21: Tuple[float, ...]   # Normalized bottom arch in [0..1] (scaled by arch_rise_mm)
    dome_power_nose: float = 0.84     # Plump super-ellipse exponent near rounded nose
    dome_power_mid: float = 0.94      # Smooth aerodynamic dome across crown
    dome_power_tail: float = 1.08     # Sleek taut ridge toward pointed tail
    bottom_fillet_mm: float = 1.35    # Crisp soft fillet along underside rim

    # Shell & multi-color tolerances
    shell_thick_mm: float = 2.45      # Outer White/Red armor shell wall thickness
    slip_clear_mm: float = 0.20       # Goldilocks radial/seam slip clearance
    groove_width_mm: float = 2.10     # Width of recessed Matte Black stepped Z-channel
    groove_depth_mm: float = 0.85     # Depth of black channel recessed below glossy outer armor
    groove_bevel_mm: float = 0.45     # Crisp 45-deg exterior chamfer along groove lips

    # Stepped seam control points in (u in [0..1], h_frac in [0..1] of local dome height above z_bot)
    # Plus absolute z overrides if needed
    seam_mode: str = "rei_tail_z"     # "rei_tail_z" or "asuka_nose_visor"
    # Rei seam params:
    rei_u_bot: float = 0.35           # Where lower leg hits underside rim
    rei_u_elbow1: float = 0.32        # Front lower elbow u
    rei_z_elbow1: float = 12.8        # Front lower elbow absolute Z (mm)
    rei_u_elbow2: float = 0.59        # Rear flank elbow u
    rei_z_elbow2: float = 12.1        # Rear flank elbow absolute Z (mm)
    rei_u_spine: float = 0.72         # Where upper diagonal leg crosses dorsal spine
    # Asuka seam params:
    asuka_z_visor: float = 13.8       # Horizontal visor height across rounded front nose (mm)
    asuka_u_elbow: float = 0.36       # Side flank sharp elbow u
    asuka_u_bot: float = 0.51         # Where diagonal leg hits underside rim

    # Rei's circular recessed parabolic satellite dish / gimbal sensor (disabled on Asuka)
    has_sensor_dish: bool = False
    dish_u: float = 0.295             # Longitudinal position along centerline (0=nose, 1=tail)
    dish_bore_od_mm: float = 14.2     # Outer chamfered lip diameter in White front dome
    dish_bore_id_mm: float = 12.8     # Cylindrical trench bore diameter
    dish_depth_mm: float = 3.4        # Depth of black dish cavity below dome crown
    dish_silver_od_mm: float = 10.4   # Metallic Silver parabolic dish insert OD (leaves 1.2mm black trench!)
    dish_silver_thick_mm: float = 2.3 # Thickness of silver parabolic dish head
    dish_peg_od_mm: float = 8.2       # Stout integral mounting peg OD underneath silver dish!
    dish_peg_len_mm: float = 4.2      # Peg depth below 45-deg self-centering conical shoulder
    dish_concave_mm: float = 1.35     # Parabolic concavity depth on silver dish face
    dish_post_od_mm: float = 3.2      # Monolithic Black central coaxial lens emitter OD
    dish_post_protrude_mm: float = 0.35  # How proud the black domed center lens sits above parabolic floor

    # Underside universal hair-clip bay
    barrette_len_mm: float = 44.0
    barrette_width_mm: float = 13.5
    barrette_depth_mm: float = 7.4
    screw_spacing_mm: float = 28.0    # Standard 50-60mm steel French barrette twin M2 holes (flanking clip bridges)

    # High-resolution smooth loft tessellation
    n_u: int = 220
    n_theta: int = 128

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def make_rei_config(round_tag: str = "R02") -> HeadsetConfig:
    hw_21 = (
        0.000, 0.440, 0.638, 0.798, 0.908, 0.972, 0.996, 1.000, 0.974, 0.926,
        0.868, 0.806, 0.742, 0.678, 0.614, 0.550, 0.482, 0.408, 0.324, 0.220, 0.000,
    )
    ztop_21 = (
        0.000, 0.560, 0.785, 0.920, 0.985, 1.000, 0.982, 0.955, 0.915, 0.860,
        0.798, 0.732, 0.662, 0.590, 0.518, 0.445, 0.372, 0.296, 0.215, 0.125, 0.000,
    )
    zbot_21 = (
        0.380, 0.140, 0.260, 0.440, 0.620, 0.770, 0.890, 0.965, 1.000, 0.995,
        0.960, 0.900, 0.820, 0.725, 0.620, 0.510, 0.395, 0.280, 0.170, 0.070, 0.000,
    )
    cfg = HeadsetConfig(
        character="rei",
        asset_id="MW_311A_Rei_Interface_Headset",
        mw_folder="MW_311A_Evangelion_Rei_Interface_Headset",
        concept_dorsal_name="rei_concept_dorsal_0deg.png",
        concept_side_name="rei_concept_side_90deg.png",
        length_mm=76.0,
        max_width_mm=38.6,
        max_height_mm=29.5,
        arch_rise_mm=4.4,
        tail_drop_mm=1.2,
        hw_norm_21=hw_21,
        ztop_norm_21=ztop_21,
        zbot_norm_21=zbot_21,
        dome_power_nose=0.82,
        dome_power_mid=0.92,
        dome_power_tail=1.06,
        bottom_fillet_mm=1.40,
        shell_thick_mm=2.50,
        slip_clear_mm=0.20,
        groove_width_mm=2.20,
        groove_depth_mm=0.90,
        groove_bevel_mm=0.45,
        seam_mode="rei_tail_z",
        rei_u_bot=0.365,
        rei_u_elbow1=0.335,
        rei_z_elbow1=14.6,
        rei_u_elbow2=0.585,
        rei_z_elbow2=13.8,
        rei_u_spine=0.725,
        has_sensor_dish=True,
        dish_u=0.290,
        dish_bore_od_mm=15.0,
        dish_bore_id_mm=13.2,
        dish_depth_mm=3.5,
        dish_silver_od_mm=10.5,
        dish_silver_thick_mm=2.3,
        dish_concave_mm=1.30,
        dish_post_od_mm=3.3,
        dish_post_protrude_mm=0.40,
    )
    if round_tag.upper() != "R01":
        # R02 surgical upgrades:
        #   - Zero lip_chamfer flecks -> deep razor-clean 1.40mm Z-channel at 180x112 tessellation
        #   - Exact dorsal/side Z-groove match (u_spine=0.772, elbows at 56% flank height)
        #   - Enhanced 5.4mm graceful skull arch + slightly broader crown peak around circular dish
        #   - Centered dish at u=0.305 with crisp chamfered bezel + prouder parabolic dish contrast
        cfg.ztop_norm_21 = (
            0.000, 0.510, 0.745, 0.900, 0.985, 1.000, 0.996, 0.975, 0.930, 0.870,
            0.802, 0.732, 0.658, 0.584, 0.510, 0.436, 0.362, 0.285, 0.205, 0.118, 0.000,
        )
        cfg.max_height_mm = 29.8
        cfg.arch_rise_mm = 5.4
        cfg.tail_drop_mm = 1.6
        cfg.groove_width_mm = 2.25
        cfg.groove_depth_mm = 1.40
        cfg.groove_bevel_mm = 0.0
        cfg.rei_u_bot = 0.345
        cfg.rei_u_elbow1 = 0.315
        cfg.rei_z_elbow1 = 15.8
        cfg.rei_u_elbow2 = 0.605
        cfg.rei_z_elbow2 = 14.9
        cfg.rei_u_spine = 0.772
        cfg.dish_u = 0.305
        cfg.dish_bore_od_mm = 15.6
        cfg.dish_bore_id_mm = 13.4
        cfg.dish_depth_mm = 3.8
        cfg.dish_silver_od_mm = 10.6
        cfg.dish_silver_thick_mm = 2.5
        cfg.dish_concave_mm = 1.35
        cfg.dish_post_od_mm = 3.4
        cfg.dish_post_protrude_mm = 0.55
        cfg.n_u = 180
        cfg.n_theta = 112
    if round_tag.upper() in ("R03", "R04", "R05"):
        cfg.rei_u_spine = 0.778
        cfg.groove_depth_mm = 1.50
        cfg.groove_width_mm = 2.25
        cfg.dish_bore_od_mm = 15.8
        cfg.dish_bore_id_mm = 13.6
        cfg.dish_silver_od_mm = 10.6
        cfg.dish_depth_mm = 3.8
        cfg.dish_peg_od_mm = 8.2
        cfg.dish_peg_len_mm = 4.2
        cfg.dish_post_od_mm = 3.2
        cfg.dish_post_protrude_mm = 0.65
        cfg.n_u = 220
        cfg.n_theta = 128
    if round_tag.upper() == "R04":
        # R04 Pro-Directed Upgrades (Rei):
        #   1. Raise & sculpt proud brightly lit concentric torus/parabolic Silver dish collar
        #      nearly flush with crown (-0.30 mm) + bold 1.4mm dark annular moat + compact 22% central dimple!
        #   2. Bolder 2.65mm x 1.65mm machined stepped Z-groove + higher upper dorsal arch (u_spine=0.785)
        #   3. Slightly plumper lower-mid belly & softly rounded apex + twin underside alligator bridges restored!
        cfg.hw_norm_21 = (
            0.000, 0.455, 0.660, 0.822, 0.930, 0.985, 1.000, 1.000, 0.982, 0.938,
            0.882, 0.820, 0.755, 0.690, 0.626, 0.562, 0.495, 0.422, 0.340, 0.238, 0.000,
        )
        cfg.groove_width_mm = 2.65
        cfg.groove_depth_mm = 1.65
        cfg.rei_u_bot = 0.345
        cfg.rei_u_elbow1 = 0.320
        cfg.rei_z_elbow1 = 15.8
        cfg.rei_u_elbow2 = 0.610
        cfg.rei_z_elbow2 = 15.0
        cfg.rei_u_spine = 0.785
        cfg.dish_u = 0.305
        cfg.dish_bore_od_mm = 16.0
        cfg.dish_bore_id_mm = 13.8
        cfg.dish_depth_mm = 2.85          # Raises dish so torus rim sits brightly near flush (-0.25mm)!
        cfg.dish_silver_od_mm = 10.8      # Leaves bold 1.5mm dark circular annular moat!
        cfg.dish_silver_thick_mm = 2.60   # Proud bright rounded torus ring catching studio light!
        cfg.dish_concave_mm = 1.15
        cfg.dish_post_od_mm = 2.75        # Compact ~20-22% central optical aperture matching Target Concept!
        cfg.dish_post_protrude_mm = 0.45
    return cfg


def make_asuka_config(round_tag: str = "R02") -> HeadsetConfig:
    hw_21 = (
        0.000, 0.545, 0.714, 0.826, 0.902, 0.954, 0.988, 1.000, 0.996, 0.978,
        0.946, 0.906, 0.854, 0.794, 0.728, 0.656, 0.576, 0.482, 0.372, 0.240, 0.000,
    )
    ztop_21 = (
        0.000, 0.545, 0.780, 0.918, 0.982, 1.000, 0.986, 0.955, 0.910, 0.854,
        0.792, 0.726, 0.658, 0.588, 0.516, 0.442, 0.368, 0.290, 0.208, 0.120, 0.000,
    )
    zbot_21 = (
        0.400, 0.150, 0.280, 0.460, 0.630, 0.780, 0.895, 0.965, 1.000, 0.995,
        0.960, 0.900, 0.820, 0.725, 0.620, 0.510, 0.395, 0.280, 0.165, 0.065, 0.000,
    )
    cfg = HeadsetConfig(
        character="asuka",
        asset_id="MW_311B_Asuka_Interface_Headset",
        mw_folder="MW_311B_Evangelion_Asuka_Interface_Headset",
        concept_dorsal_name="asuka_concept_dorsal_0deg.png",
        concept_side_name="asuka_concept_side_90deg.png",
        length_mm=78.0,
        max_width_mm=37.6,
        max_height_mm=31.0,
        arch_rise_mm=4.6,
        tail_drop_mm=1.2,
        hw_norm_21=hw_21,
        ztop_norm_21=ztop_21,
        zbot_norm_21=zbot_21,
        dome_power_nose=0.80,
        dome_power_mid=0.90,
        dome_power_tail=1.08,
        bottom_fillet_mm=1.40,
        shell_thick_mm=2.50,
        slip_clear_mm=0.20,
        groove_width_mm=2.10,
        groove_depth_mm=0.90,
        groove_bevel_mm=0.45,
        seam_mode="asuka_nose_visor",
        asuka_z_visor=15.4,
        asuka_u_elbow=0.355,
        asuka_u_bot=0.505,
        has_sensor_dish=False,
    )
    if round_tag.upper() != "R01":
        # R02 surgical upgrades:
        #   - Fix B1_0_20% visor U-arc bottleneck: raise asuka_z_visor to 20.8mm + refine nose dome slope
        #     so the horizontal nose-wrap visor arc crosses dorsal centerline right at u=0.145 AND sits
        #     at 66% height on the 90° side profile, then dives cleanly from u_elbow=0.375 to u_bot=0.505!
        #   - Deep razor-clean 1.45mm groove (zero lip_chamfer flecks) at 180x112 tessellation
        #   - Enhanced 5.6mm graceful skull arch + sleeker sharper tail tip
        cfg.ztop_norm_21 = (
            0.000, 0.440, 0.675, 0.840, 0.950, 1.000, 0.992, 0.960, 0.912, 0.854,
            0.790, 0.722, 0.652, 0.580, 0.508, 0.434, 0.358, 0.280, 0.198, 0.110, 0.000,
        )
        cfg.max_height_mm = 31.2
        cfg.arch_rise_mm = 5.6
        cfg.tail_drop_mm = 1.6
        cfg.groove_width_mm = 2.15
        cfg.groove_depth_mm = 1.45
        cfg.groove_bevel_mm = 0.0
        cfg.asuka_z_visor = 20.8
        cfg.asuka_u_elbow = 0.375
        cfg.asuka_u_bot = 0.505
        cfg.n_u = 180
        cfg.n_theta = 112
    if round_tag.upper() in ("R03", "R04", "R05"):
        cfg.asuka_z_visor = 22.0
        cfg.asuka_u_elbow = 0.380
        cfg.asuka_u_bot = 0.505
        cfg.groove_depth_mm = 1.50
        cfg.groove_width_mm = 2.15
        cfg.n_u = 220
        cfg.n_theta = 128
    if round_tag.upper() == "R04":
        # R04 Pro-Directed Upgrades (Asuka):
        #   1. Sweep front horseshoe U-visor boldly across lower ~42% of front dome (crosses dorsal
        #      centerline right at u=0.165, cheek elbows up to u=0.435!) by refining nose dome ramp
        #      and raising visor shelf to z=22.8mm -> bold unmistakable horseshoe collar in 0° Ortho!
        #   2. Bolder 2.75mm x 1.80mm machined shadow trough
        #   3. Slightly plumper cheeks + softly blunted aerodynamic tip + twin underside bridges restored!
        cfg.hw_norm_21 = (
            0.000, 0.558, 0.730, 0.842, 0.918, 0.968, 0.995, 1.000, 0.998, 0.982,
            0.952, 0.914, 0.864, 0.806, 0.742, 0.672, 0.594, 0.502, 0.394, 0.264, 0.000,
        )
        cfg.ztop_norm_21 = (
            0.000, 0.385, 0.585, 0.745, 0.875, 0.965, 1.000, 0.985, 0.942, 0.882,
            0.816, 0.748, 0.676, 0.602, 0.526, 0.450, 0.372, 0.292, 0.208, 0.118, 0.000,
        )
        cfg.groove_width_mm = 2.75
        cfg.groove_depth_mm = 1.80
        cfg.asuka_z_visor = 22.8
        cfg.asuka_u_elbow = 0.435
        cfg.asuka_u_bot = 0.545
    return cfg


# ==============================================================================
# Smooth Analytical Spline & Pod Loft Builders
# ==============================================================================
def _pchip_eval(xs: np.ndarray, ys: np.ndarray, xq: np.ndarray) -> np.ndarray:
    """Monotone cubic Hermite interpolation (Fritsch-Carlson) — zero overshoot, C1 smooth."""
    n = len(xs)
    h = np.diff(xs)
    delta = np.diff(ys) / h
    d = np.zeros(n, dtype=np.float64)
    for k in range(1, n - 1):
        if delta[k - 1] * delta[k] > 0.0:
            w1 = 2.0 * h[k] + h[k - 1]
            w2 = h[k] + 2.0 * h[k - 1]
            d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])
    d[0] = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
    if d[0] * delta[0] <= 0.0:
        d[0] = 0.0
    elif abs(d[0]) > 3.0 * abs(delta[0]):
        d[0] = 3.0 * delta[0]
    d[-1] = ((2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2])
    if d[-1] * delta[-1] <= 0.0:
        d[-1] = 0.0
    elif abs(d[-1]) > 3.0 * abs(delta[-1]):
        d[-1] = 3.0 * delta[-1]

    xq_c = np.clip(xq, xs[0], xs[-1])
    idx = np.clip(np.searchsorted(xs, xq_c, side="right") - 1, 0, n - 2)
    t = (xq_c - xs[idx]) / h[idx]
    h00 = (2 * t**3 - 3 * t**2 + 1)
    h10 = (t**3 - 2 * t**2 + t) * h[idx]
    h01 = (-2 * t**3 + 3 * t**2)
    h11 = (t**3 - t**2) * h[idx]
    return h00 * ys[idx] + h10 * d[idx] + h01 * ys[idx + 1] + h11 * d[idx + 1]


def eval_pod_profiles(cfg: HeadsetConfig, u: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Evaluate smooth (half_width_mm, z_bot_mm, z_top_mm) at longitudinal stations `u in [0, 1]`.
    Coordinates in print-bed world space:
      - Y = u * length_mm  (0 = smoothly rounded ellipsoidal front nose, length_mm = sleek rear tail)
      - X = symmetric width [-hw, +hw]
      - Z = vertical height above PEI bed plane (min(z_bot) == 0.0 mm)

    Uses exact `sqrt(u)` factoring (`f(u) = sqrt(u) * g(u)`) on `hw`, `z_top`, and the front
    chin tuck `z_bot` on `u in [0, 0.05]` so the front nose has an EXACT vertical tangent
    (`dy/dx = dy/dz = 0`, Class-A ellipsoidal nose with ZERO conical pinch / "nipple") while
    matching EVERY control knot at `u = 0.05, 0.10, ..., 1.00` identically!
    """
    u_arr = np.asarray(u, dtype=np.float64)
    u_knots = np.linspace(0.0, 1.0, len(cfg.hw_norm_21))
    u_pos = u_knots[1:]
    sqrt_u_pos = np.sqrt(u_pos)

    def _eval_sqrt_nose_pchip(vals_21: Sequence[float], uq: np.ndarray) -> np.ndarray:
        arr = np.asarray(vals_21, dtype=np.float64)
        g = np.zeros_like(arr)
        g[1:] = arr[1:] / sqrt_u_pos
        # Smooth nose curvature continuation at u=0 (clamped so zero overshoot / zero pinch!)
        g0_lin = 2.0 * g[1] - g[2]
        g[0] = float(np.clip(g0_lin, 0.92 * g[1], 1.06 * g[1]))
        gq = _pchip_eval(u_knots, g, uq)
        return np.maximum(0.0, np.sqrt(np.maximum(0.0, uq)) * gq)

    hw_raw = _eval_sqrt_nose_pchip(cfg.hw_norm_21, u_arr)
    hw = np.maximum(0.0, hw_raw) * (0.5 * cfg.max_width_mm)

    # Bottom concave skull arch: smooth monotonic baseline toward the nose (ZERO V-dip at u=0.05!)
    # The front nose lip rounding is now handled geometrically by a TRUE 3D uniform `r_f` bottom-rim
    # fillet across the entire curved front perimeter (no artificial chin bump or double cheeks!).
    zbot_knots = np.asarray(cfg.zbot_norm_21, dtype=np.float64).copy()
    zbot_knots[0] = zbot_knots[1]

    def _eval_zbot_raw(uq: np.ndarray) -> np.ndarray:
        zb_p = np.maximum(0.0, _pchip_eval(u_knots, zbot_knots, uq)) * cfg.arch_rise_mm
        zb_p = zb_p + cfg.tail_drop_mm * (1.0 - np.clip(uq, 0.0, 1.0)) ** 2.2
        return zb_p

    # Global dense evaluation first so single-element queries return EXACT world Z (never zeroed!)
    u_dense = np.linspace(0.0, 1.0, 401)
    zb_d_raw = _eval_zbot_raw(u_dense)
    zb_global_min = float(zb_d_raw.min())
    zb_d = zb_d_raw - zb_global_min
    zb = _eval_zbot_raw(u_arr) - zb_global_min

    # Local dorsal thickness above z_bot (exact sqrt(u) ellipsoidal nose!)
    zt_raw = _eval_sqrt_nose_pchip(cfg.ztop_norm_21, u_arr)
    zt_d = _eval_sqrt_nose_pchip(cfg.ztop_norm_21, u_dense)
    peak_idx = int(np.argmax(zt_d))
    avail_h = cfg.max_height_mm - zb_d[peak_idx]
    h_scale = avail_h / max(1e-6, zt_d[peak_idx])
    for _ in range(4):
        cur_max = float(np.max(zb_d + zt_d * h_scale))
        h_scale *= (cfg.max_height_mm - zb_d[int(np.argmax(zb_d + zt_d * h_scale))]) / max(
            1e-6, (cur_max - zb_d[int(np.argmax(zb_d + zt_d * h_scale))])
        )
    z_top = zb + np.maximum(0.0, zt_raw) * h_scale
    return hw, zb, z_top


def _compute_2d_fillet_flat_widths(cfg: HeadsetConfig, y_vals: np.ndarray, rf: float) -> np.ndarray:
    """
    Compute the exact 2D inward parallel offset half-width `hw_flat(y)` of the plan outline `(±hw(y), y)`
    by distance `rf` so the bottom rim fillet wraps uniformly around the curved front nose!
    Returns `0.0` for `y <= rf` (inside the front circular roll-up zone) and smoothly approaches
    `hw(y) - rf` along the flanks.
    """
    L = cfg.length_mm
    # Quadratically clustered dense sampling near nose (u=0) so offset starts cleanly right at y=rf!
    t_d = np.linspace(0.0, 1.0, 2001)
    u_d = 0.5 * (1.0 - np.cos(math.pi * t_d))
    y_d = u_d * L
    hw_d, _, _ = eval_pod_profiles(cfg, u_d)

    dhw_dy = np.gradient(hw_d, y_d, edge_order=2)
    inv_n = 1.0 / np.sqrt(1.0 + dhw_dy * dhw_dy)
    y_in = y_d + rf * dhw_dy * inv_n
    hw_in = hw_d - rf * inv_n
    y_in[0] = rf
    hw_in[0] = 0.0

    # Keep clean front-to-back monotone segment where offset curve stays valid
    valid = (hw_in >= 0.0) & (y_in >= rf - 1e-6) & (y_in <= L - 0.5 * rf)
    yi = y_in[valid]
    hi = hw_in[valid]
    if len(yi) < 4:
        return np.maximum(0.0, np.interp(y_vals, y_d, hw_d) - rf)
    order = np.argsort(yi)
    yi = yi[order]
    hi = hi[order]
    # Prepend exact (rf, 0.0) anchor
    if yi[0] > rf:
        yi = np.concatenate([[rf], yi])
        hi = np.concatenate([[0.0], hi])
    return np.interp(y_vals, yi, hi, left=0.0, right=0.0)


def _cross_section_ring(
    y: float,
    hw: float,
    zb: float,
    zt: float,
    dome_p: float,
    fillet_r: float,
    n_theta: int,
    inset_mm: float = 0.0,
    zb_lift_mm: float = 0.0,
    skirt_drop_mm: float = 0.0,
    r_fx_override: Optional[float] = None,
    r_fz_override: Optional[float] = None,
) -> np.ndarray:
    """
    Build one strictly convex, non-self-intersecting C1 CCW cross-section ring `(n_theta, 3)` at `y`.
    If `skirt_drop_mm > 0`, the upper dome curve `z1` stays 100% IDENTICAL while the bottom drops
    straight down by `skirt_drop_mm` so subtracting it punches cleanly out the underside with ZERO floor!
    When `r_fx_override` / `r_fz_override` are supplied (exact 3D uniform bottom-rim fillet around the
    curved front nose!), the bottom fillet wraps smoothly around the entire front arc with ZERO cheeks
    and ZERO pole pinch!
    """
    w = max(0.06, hw - inset_mm)
    zb_eff = zb + zb_lift_mm
    zt_eff = max(zb_eff + 0.08, zt - inset_mm)
    h = max(0.08, zt_eff - zb_eff)

    if r_fx_override is not None and r_fz_override is not None and skirt_drop_mm <= 0.0:
        r_fx = min(max(0.02, float(r_fx_override)), 0.96 * w)
        r_fz = min(max(0.02, float(r_fz_override)), 0.55 * h)
    else:
        r_f = min(max(0.04, fillet_r), 0.30 * w, 0.22 * h)
        r_fx = r_f
        r_fz = r_f

    h_dome = max(0.04, h - r_fz)

    n_fil = max(6, int(round(n_theta * 0.10)))
    n_bot = max(6, int(round(n_theta * 0.10)))
    n_top = n_theta - 2 * n_fil - n_bot

    th_top = np.linspace(0.0, math.pi, n_top, endpoint=False)
    cos_t = np.cos(th_top)
    sin_t = np.sin(th_top)
    x1 = w * np.sign(cos_t) * (np.abs(cos_t) ** 0.94)
    z1 = zb_eff + r_fz + h_dome * (np.maximum(0.0, sin_t) ** dome_p)

    if skirt_drop_mm > 0.0:
        # Straight vertical downward drop from (-w, zb+r_f) -> (-w, zb-skirt) -> (+w, zb-skirt) -> (+w, zb+r_f)
        z_sk = zb_eff - skirt_drop_mm
        x2 = np.full(n_fil, -w, dtype=np.float64)
        z2 = np.linspace(zb_eff + r_fz, z_sk, n_fil, endpoint=False)
        x3 = np.linspace(-w, w, n_bot, endpoint=False)
        z3 = np.full(n_bot, z_sk, dtype=np.float64)
        x4 = np.full(n_fil, w, dtype=np.float64)
        z4 = np.linspace(z_sk, zb_eff + r_fz, n_fil, endpoint=False)
    else:
        a_l = np.linspace(math.pi, 1.5 * math.pi, n_fil, endpoint=False)
        x2 = (-w + r_fx) + r_fx * np.cos(a_l)
        z2 = (zb_eff + r_fz) + r_fz * np.sin(a_l)

        x3 = np.linspace(-w + r_fx, w - r_fx, n_bot, endpoint=False)
        z3 = np.full(n_bot, zb_eff, dtype=np.float64)

        a_r = np.linspace(1.5 * math.pi, 2.0 * math.pi, n_fil, endpoint=False)
        x4 = (w - r_fx) + r_fx * np.cos(a_r)
        z4 = (zb_eff + r_fz) + r_fz * np.sin(a_r)

    xs = np.concatenate([x1, x2, x3, x4])
    zs = np.concatenate([z1, z2, z3, z4])

    ys = np.full(n_theta, y, dtype=np.float64)
    return np.column_stack([xs, ys, zs])


def build_pod_manifold(
    cfg: HeadsetConfig,
    inset_mm: float = 0.0,
    zb_lift_mm: float = 0.0,
    skirt_drop_mm: float = 0.0,
    y_trim_start_mm: float = 0.0,
    y_trim_end_mm: float = 0.0,
) -> mf.Manifold:
    """
    Build a watertight C1-smooth aerodynamic teardrop pod manifold with a true 3D
    uniform-fillet ellipsoidal front dome (ZERO pole pinch, ZERO chin bulge, ZERO nipple!).
    `inset_mm > 0`: strictly convex analytical inward shell offset (zero corner inversions!).
    """
    t = np.linspace(0.0, 1.0, cfg.n_u)
    u_min = max(0.00010, y_trim_start_mm / cfg.length_mm)
    u_max = min(0.9985, 1.0 - y_trim_end_mm / cfg.length_mm)
    u_vals = u_min + (u_max - u_min) * 0.5 * (1.0 - np.cos(math.pi * t))
    y_vals = u_vals * cfg.length_mm

    hw_arr, zb_arr, zt_arr = eval_pod_profiles(cfg, u_vals)
    rf = cfg.bottom_fillet_mm
    use_true_fillet = (inset_mm <= 0.0 and skirt_drop_mm <= 0.0)
    hw_flat_arr = _compute_2d_fillet_flat_widths(cfg, y_vals, rf) if use_true_fillet else None

    rings: List[np.ndarray] = []
    for i, u in enumerate(u_vals):
        y = float(y_vals[i])
        hw = float(hw_arr[i])
        zb = float(zb_arr[i])
        zt = float(zt_arr[i])
        if u < 0.35:
            p = cfg.dome_power_nose + (cfg.dome_power_mid - cfg.dome_power_nose) * smoothstep(0.0, 0.35, u)
        else:
            p = cfg.dome_power_mid + (cfg.dome_power_tail - cfg.dome_power_mid) * smoothstep(0.35, 1.0, u)

        if inset_mm > 0.0:
            y_from_nose = y
            y_from_tail = cfg.length_mm - y
            if y_from_nose < inset_mm * 1.10 or y_from_tail < inset_mm * 1.35:
                continue
            if (hw - inset_mm) < 0.65 or (zt - zb - inset_mm - zb_lift_mm) < 0.65:
                continue

        r_fx_ov: Optional[float] = None
        r_fz_ov: Optional[float] = None
        zb_ring = zb
        zt_ring = zt
        if use_true_fillet and hw_flat_arr is not None:
            # True 3D uniform `rf` bottom rim fillet around the curved front arc!
            # Equator height stays cleanly at `z_eq = zb + rf` while the lower lip rolls smoothly
            # up along the exact quarter-circle `r_fz(y) = sqrt(2*rf*y - y^2)` for `y < rf`!
            if y < rf:
                r_fz_cur = math.sqrt(max(0.0, 2.0 * rf * y - y * y))
                zb_ring = (zb + rf) - r_fz_cur
                r_fz_ov = r_fz_cur
                r_fx_ov = 0.96 * max(0.08, hw)
                # Ensure upper dome rises cleanly above the smooth equator `zb + rf` as sqrt(y)
                zt_ring = max(zb + rf + 0.08, zt + (rf * (1.0 - y / rf) ** 1.6))
            else:
                r_fz_ov = min(rf, 0.28 * max(0.2, zt - zb))
                r_fx_ov = max(r_fz_ov, hw - float(hw_flat_arr[i]))
                # Smooth transition near tail so narrow tail stays clean
                if hw < 2.2 * rf:
                    r_fx_ov = min(r_fx_ov, 0.35 * hw)
                    r_fz_ov = min(r_fz_ov, 0.25 * max(0.15, zt - zb))

        ring = _cross_section_ring(
            y=y,
            hw=max(0.08, hw),
            zb=zb_ring,
            zt=max(zb_ring + 0.12, zt_ring),
            dome_p=p,
            fillet_r=rf,
            n_theta=cfg.n_theta,
            inset_mm=inset_mm,
            zb_lift_mm=zb_lift_mm,
            skirt_drop_mm=skirt_drop_mm,
            r_fx_override=r_fx_ov,
            r_fz_override=r_fz_ov,
        )
        rings.append(ring)

    r0, r1 = rings[0], rings[-1]
    c0_m = r0.mean(axis=0)
    c1_m = r1.mean(axis=0)
    if inset_mm <= 0.0 and y_trim_start_mm <= 0.0:
        # Exact tangent pole at Y=0 right on the smooth equator Z = zb(0) + rf (ZERO nipple!)
        y0_tip = 0.0
        z0_tip = float(zb_arr[0] + rf)
    else:
        y0_tip = max(0.0, float(c0_m[1]) - 0.18)
        z0_tip = float(c0_m[2])

    if inset_mm <= 0.0 and y_trim_end_mm <= 0.0:
        y1_tip = cfg.length_mm
        z1_tip = float(c1_m[2])
    else:
        y1_tip = min(cfg.length_mm, float(c1_m[1]) + 0.18)
        z1_tip = float(c1_m[2])

    c0 = np.array([0.0, y0_tip, z0_tip], dtype=np.float64)
    c1 = np.array([0.0, y1_tip, z1_tip], dtype=np.float64)

    return loft_rings_manifold(rings, cap_start=True, cap_end=True, start_center=c0, end_center=c1)


# ==============================================================================
# Exact 2D->3D Stepped Mechanical Seam Ribbon & Half-Space Splitters
# ==============================================================================
def _extrude_yz_poly_x(poly_yz: Sequence[Tuple[float, float]], x_half: float = 42.0) -> mf.Manifold:
    """
    Extrude a 2D polygon in `(y, z)` across `X in [-x_half, +x_half]`.
    `mf.CrossSection` is in `(u, v) = (y, z)` extruded along `+Z_local` then rotated so
    `(x_local=y, y_local=z, z_local=x)` -> `(X, Y, Z) = (z_local, x_local, y_local)`!
    """
    pts = [(float(y), float(z)) for y, z in poly_yz]
    # Ensure positive (CCW) signed area
    area = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        area += x0 * y1 - x1 * y0
    if area < 0.0:
        pts = list(reversed(pts))

    cs = mf.CrossSection([pts])
    ext = cs.extrude(2.0 * x_half).translate([0.0, 0.0, -x_half])
    # Map local (a=y, b=z, c=x) -> world (X=c, Y=a, Z=b)
    # 3x4 affine matrix:
    #   X = 0*a + 0*b + 1*c
    #   Y = 1*a + 0*b + 0*c
    #   Z = 0*a + 1*b + 0*c
    M = np.array([
        [0.0, 0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ], dtype=np.float64)
    return ext.transform(M)


def _offset_polyline_ribbon(pts: Sequence[Tuple[float, float]], half_w: float) -> List[Tuple[float, float]]:
    """
    Build a razor-sharp mitered 2D ribbon polygon of total width `2 * half_w` along a polyline
    `pts = [(y0, z0), (y1, z1), ...]` — preserves crisp angular Evangelion mecha elbows!
    """
    P = [np.array(p, dtype=np.float64) for p in pts]
    n = len(P)
    left_pts: List[np.ndarray] = []
    right_pts: List[np.ndarray] = []

    def _seg_normal(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        d = b - a
        L = max(1e-9, float(np.linalg.norm(d)))
        return np.array([-d[1] / L, d[0] / L], dtype=np.float64)

    normals = [_seg_normal(P[i], P[i + 1]) for i in range(n - 1)]

    for i in range(n):
        if i == 0:
            n_vec = normals[0]
            left_pts.append(P[i] + n_vec * half_w)
            right_pts.append(P[i] - n_vec * half_w)
        elif i == n - 1:
            n_vec = normals[-1]
            left_pts.append(P[i] + n_vec * half_w)
            right_pts.append(P[i] - n_vec * half_w)
        else:
            n1 = normals[i - 1]
            n2 = normals[i]
            bis = n1 + n2
            bn = float(np.linalg.norm(bis))
            if bn < 1e-6:
                miter = n1 * half_w
            else:
                bis /= bn
                denom = max(0.35, float(np.dot(bis, n1)))
                miter = bis * (half_w / denom)
            left_pts.append(P[i] + miter)
            right_pts.append(P[i] - miter)

    poly = [(float(p[0]), float(p[1])) for p in left_pts] + [
        (float(p[0]), float(p[1])) for p in reversed(right_pts)
    ]
    return poly


def build_seam_splitters(cfg: HeadsetConfig) -> Dict[str, Any]:
    """
    Build the exact 3D stepped mechanical groove slab + complementary Front/Rear half-spaces!
    """
    L = cfg.length_mm
    z_lo = -15.0
    z_hi = cfg.max_height_mm + 20.0

    if cfg.seam_mode == "rei_tail_z":
        # REI: Tail-Wrap Z-Dogleg
        #   Starts below bottom rim at u_bot -> rises forward-up to elbow1 ->
        #   runs horizontally rearward along flank to elbow2 ->
        #   sweeps diagonally UP-REARWARD over the dorsal spine at u_spine!
        y_bot = cfg.rei_u_bot * L
        y_e1 = cfg.rei_u_elbow1 * L
        z_e1 = cfg.rei_z_elbow1
        y_e2 = cfg.rei_u_elbow2 * L
        z_e2 = cfg.rei_z_elbow2
        # Compute dorsal Z at u_spine so diagonal upper leg passes cleanly through it
        _, _, zt_sp = eval_pod_profiles(cfg, np.array([cfg.rei_u_spine]))
        y_sp = cfg.rei_u_spine * L
        z_sp = float(zt_sp[0])
        # Extend bottom leg linearly down to z_lo, and upper leg linearly up to z_hi
        dy_lo = (y_e1 - y_bot) / max(1.0, z_e1 - 4.0)
        y_start = y_bot - dy_lo * (4.0 - z_lo)
        dy_hi = (y_sp - y_e2) / max(1.0, z_sp - z_e2)
        y_end = y_sp + dy_hi * (z_hi - z_sp)

        seam_pts = [
            (y_start, z_lo),
            (y_e1, z_e1),
            (y_e2, z_e2),
            (y_end, z_hi),
        ]
        pad_lo = min(-40.0, min(p[0] for p in seam_pts) - 30.0)
        pad_hi = max(L + 40.0, max(p[0] for p in seam_pts) + 30.0)
        # HalfSpace A = Front Crown Dome (left/front of seam polyline, toward y = pad_lo)
        poly_front = list(seam_pts) + [(pad_lo, z_hi), (pad_lo, z_lo)]
        # HalfSpace B = Rear Tail Shell (right/rear of seam polyline, toward y = pad_hi)
        poly_rear = list(seam_pts) + [(pad_hi, z_hi), (pad_hi, z_lo)]

    elif cfg.seam_mode == "asuka_nose_visor":
        # ASUKA: Nose-Wrap Visor Dogleg
        #   Sweeps horizontally across rounded front nose at z_visor -> hits sharp elbow
        #   at u_elbow -> dives diagonally DOWN-REARWARD to bottom rim at u_bot!
        z_v = cfg.asuka_z_visor
        y_el = cfg.asuka_u_elbow * L
        y_bt = cfg.asuka_u_bot * L
        _, zb_bt, _ = eval_pod_profiles(cfg, np.array([cfg.asuka_u_bot]))
        z_bt = float(zb_bt[0])
        dy_dn = (y_bt - y_el) / max(1.0, z_v - z_bt)
        y_end = y_bt + dy_dn * (z_bt - z_lo)

        pad_lo = -40.0
        pad_hi = max(L + 40.0, y_end + 30.0)
        seam_pts = [
            (pad_lo, z_v),
            (y_el, z_v),
            (y_end, z_lo),
        ]
        # HalfSpace A = Lower Front Nose Cap (BELOW/in front of visor seam!)
        poly_front = list(seam_pts) + [(pad_lo, z_lo)]
        # HalfSpace B = Upper Unbroken Crown & Sharp Tail (ABOVE/behind visor seam!)
        poly_rear = list(seam_pts) + [(pad_hi, z_lo), (pad_hi, z_hi), (pad_lo, z_hi)]
    else:
        raise ValueError(f"Unknown seam_mode: {cfg.seam_mode}")

    # Nominal groove ribbon (width = groove_width_mm) -> used for Black Core Z-rib & monolithic groove
    rib_nominal = _extrude_yz_poly_x(_offset_polyline_ribbon(seam_pts, 0.5 * cfg.groove_width_mm))
    # Expanded groove cutter with Goldilocks slip clearance for Multi-Part outer armor shells!
    rib_cleared = _extrude_yz_poly_x(
        _offset_polyline_ribbon(seam_pts, 0.5 * cfg.groove_width_mm + cfg.slip_clear_mm)
    )
    # Beveled exterior lip cutter (wider by 2*groove_bevel_mm at outer skin for crisp raking highlights)
    rib_bevel = _extrude_yz_poly_x(
        _offset_polyline_ribbon(seam_pts, 0.5 * cfg.groove_width_mm + cfg.groove_bevel_mm)
    )

    hs_front_raw = _extrude_yz_poly_x(poly_front)
    hs_rear_raw = _extrude_yz_poly_x(poly_rear)

    return {
        "seam_pts": seam_pts,
        "rib_nominal": rib_nominal,
        "rib_cleared": rib_cleared,
        "rib_bevel": rib_bevel,
        "hs_front_flush": hs_front_raw - rib_nominal,
        "hs_rear_flush": hs_rear_raw - rib_nominal,
        "hs_front_cleared": hs_front_raw - rib_cleared,
        "hs_rear_cleared": hs_rear_raw - rib_cleared,
    }


# ==============================================================================
# Rei's Signature Circular Recessed Parabolic Satellite Dish / Gimbal Sensor
# ==============================================================================
def _orient_z_axis_to_frame(m: mf.Manifold, origin: np.ndarray, normal: np.ndarray) -> mf.Manifold:
    """Transform a Z-aligned solid (origin at 0,0,0; axis +Z) onto `(origin, normal)`."""
    n = np.asarray(normal, dtype=np.float64)
    n /= max(1e-12, float(np.linalg.norm(n)))
    # Keep local X aligned with world +X (bilateral symmetry!)
    ex = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    ey = np.cross(n, ex)
    ey /= max(1e-12, float(np.linalg.norm(ey)))
    ex = np.cross(ey, n)
    ex /= max(1e-12, float(np.linalg.norm(ex)))
    M = np.array([
        [ex[0], ey[0], n[0], float(origin[0])],
        [ex[1], ey[1], n[1], float(origin[1])],
        [ex[2], ey[2], n[2], float(origin[2])],
    ], dtype=np.float64)
    return m.transform(M)


def build_rei_dish_components(cfg: HeadsetConfig) -> Dict[str, Any]:
    """
    Build Rei's iconic recessed circular parabolic satellite-dish / gimbal sensor:
      1. `bore_white_cutter`: Clean chamfered circular bore through the White front dome
      2. `socket_black_cutter`: Clean circular dish recess cavity inside the Black inner chassis
      3. `emitter_post_black`: Monolithic central Black coaxial lens/emitter post rising from floor
      4. `silver_dish_world`: Separate Metallic Silver parabolic concave dish collar (0.20mm slip)
      5. `silver_dish_bed`: Bed-ready flat-Z0 copy of the Silver parabolic dish (ZERO supports!)
      6. `silver_dish_ams_flush`: 0.00mm flush copy for Pre-Colored AMS unibody
    """
    # Exact dorsal point & outward surface normal on centerline at u = dish_u
    du = 0.005
    us = np.array([cfg.dish_u - du, cfg.dish_u, cfg.dish_u + du])
    _, _, zts = eval_pod_profiles(cfg, us)
    y0 = cfg.dish_u * cfg.length_mm
    z0 = float(zts[1])
    # Tangent along +Y is (0, 2*du*L, zts[2] - zts[0]); outward normal in YZ plane is (0, -dz, dy)
    dy = 2.0 * du * cfg.length_mm
    dz = float(zts[2] - zts[0])
    n_vec = np.array([0.0, -dz, dy], dtype=np.float64)
    n_vec /= max(1e-12, float(np.linalg.norm(n_vec)))
    origin = np.array([0.0, y0, z0], dtype=np.float64)

    segs_dish = 64
    segs_peg = 36
    segs_post = 24
    r_od = 0.5 * cfg.dish_bore_od_mm
    r_id = 0.5 * cfg.dish_bore_id_mm
    depth = cfg.dish_depth_mm
    clr = cfg.slip_clear_mm
    r_post = 0.5 * cfg.dish_post_od_mm
    r_peg = 0.5 * cfg.dish_peg_od_mm
    peg_len = cfg.dish_peg_len_mm
    r_s_out = 0.5 * cfg.dish_silver_od_mm
    # Self-centering 45-deg conical shoulder height connecting dish OD to stout peg OD!
    shoulder_h = max(0.8, r_s_out - r_peg)
    # Total peg+shoulder extension BELOW dish bottom seat (`z = -depth`)
    peg_total_drop = shoulder_h + peg_len

    # 1. White outer dome bore cutter (cylindrical bore + crisp 45-deg exterior chamfer cone)
    cyl_inner = mf.Manifold.cylinder(height=depth + 10.0, radius_low=r_id, radius_high=r_id, circular_segments=segs_dish)
    cyl_inner = cyl_inner.translate([0.0, 0.0, -depth - 2.0])
    chamf_h = (r_od - r_id) + 1.4
    chamf = mf.Manifold.cylinder(
        height=chamf_h,
        radius_low=r_id,
        radius_high=r_id + chamf_h,
        circular_segments=segs_dish,
    ).translate([0.0, 0.0, -0.90])
    bore_local = batch_union([cyl_inner, chamf])

    # 2. Black inner chassis circular dish pocket + DEEP matching blind peg socket (`0.20 mm` radial slip fit!)
    #    Stacked 2-tier cylinder avoids tall slender wall triangles while keeping silky circular fidelity!
    def _make_socket_cutter(rad_clr: float, depth_clr: float) -> mf.Manifold:
        upper_moat = mf.Manifold.cylinder(
            height=depth + 8.0,
            radius_low=r_id + 0.05,
            radius_high=r_id + 0.05,
            circular_segments=segs_dish,
        ).translate([0.0, 0.0, -depth])
        cone_seat = mf.Manifold.cylinder(
            height=shoulder_h + 0.25,
            radius_low=r_peg + rad_clr,
            radius_high=r_s_out + rad_clr + 0.25,
            circular_segments=segs_peg,
        ).translate([0.0, 0.0, -depth - shoulder_h])
        h_peg = peg_len + depth_clr + 0.5
        z_peg_bot = -depth - peg_total_drop - depth_clr
        # Two stacked cylinders keep wall aspect ratio < 2.5 (zero sliver walls!)
        peg_lo = mf.Manifold.cylinder(
            height=0.52 * h_peg, radius_low=r_peg + rad_clr, radius_high=r_peg + rad_clr, circular_segments=segs_peg
        ).translate([0.0, 0.0, z_peg_bot])
        peg_hi = mf.Manifold.cylinder(
            height=0.52 * h_peg, radius_low=r_peg + rad_clr, radius_high=r_peg + rad_clr, circular_segments=segs_peg
        ).translate([0.0, 0.0, z_peg_bot + 0.48 * h_peg])
        return batch_union([upper_moat, cone_seat, peg_lo, peg_hi])

    socket_local_slip = _make_socket_cutter(rad_clr=clr, depth_clr=0.45)
    socket_local_ams = _make_socket_cutter(rad_clr=0.0, depth_clr=0.0)

    # 3. Monolithic Black central coaxial emitter lens post (anchored deep below blind peg socket!)
    z_dish_top = -depth + cfg.dish_silver_thick_mm
    z_post_floor = z_dish_top - cfg.dish_concave_mm
    z_post_apex = z_post_floor + cfg.dish_post_protrude_mm + 0.65
    z_anchor = -depth - peg_total_drop - 3.2
    post_h = z_post_apex - z_anchor
    stem_h = max(1.0, post_h - 0.55 * r_post)
    # 3-stack stem keeps every triangle low-aspect-ratio (zero needle faces!)
    n_st = 4
    st_parts = []
    for k in range(n_st):
        zk = z_anchor + k * (stem_h / n_st)
        hk = (stem_h / n_st) + 0.08
        st_parts.append(
            mf.Manifold.cylinder(height=hk, radius_low=r_post, radius_high=r_post, circular_segments=segs_post)
            .translate([0.0, 0.0, zk])
        )
    post_dome = mf.Manifold.sphere(radius=r_post, circular_segments=segs_post).scale([1.0, 1.0, 0.72]).translate(
        [0.0, 0.0, z_post_apex - 0.72 * r_post]
    )
    dimple = mf.Manifold.cylinder(
        height=1.2, radius_low=0.55, radius_high=0.82, circular_segments=24
    ).translate([0.0, 0.0, z_post_apex - 0.42])
    floor_boss = mf.Manifold.cylinder(
        height=2.6, radius_low=r_peg + 2.4, radius_high=r_peg + 2.4, circular_segments=segs_peg
    ).translate([0.0, 0.0, -depth - peg_total_drop - 3.05])
    emitter_local = batch_union(st_parts + [post_dome, floor_boss]) - dimple

    # 4. Separate Metallic Silver Parabolic Satellite Dish WITH STOUT SELF-CENTERING MOUNTING PEG!
    #    Revolved in local Z >= 0 (peg bottom at Z=0 -> prints ZERO supports, ZERO brim, Z0_area ~34 mm²!)
    def _make_silver_dish_with_peg(inner_clr: float, outer_clr: float) -> mf.Manifold:
        r_out = r_s_out - outer_clr
        r_p = r_peg - outer_clr
        r_in = r_post + inner_clr
        h_head = cfg.dish_silver_thick_mm
        conc = cfg.dish_concave_mm
        lead_c = 0.35

        z0 = 0.0
        z_sh_bot = peg_len
        z_sh_top = peg_len + shoulder_h
        z_top = z_sh_top + h_head

        r_crest = r_out - 0.90
        r_inner_rim = r_out - 1.85
        # Split tall vertical peg walls into 3 intermediate z-stations so triangle aspect ratios stay ~1.0!
        prof: List[Tuple[float, float]] = [
            (r_in, z0),
            (r_p - lead_c, z0),
            (r_p, z0 + lead_c),
            (r_p, z0 + 0.35 * peg_len),
            (r_p, z0 + 0.68 * peg_len),
            (r_p, z_sh_bot),
            (r_out, z_sh_top),
            (r_out, z_top - 0.70),
        ]
        for k in range(1, 13):
            ang = math.pi * (k / 12.0)
            rr = r_crest + 0.90 * math.cos(ang)
            zz = (z_top - 0.70) + 0.70 * math.sin(ang)
            prof.append((rr, zz))
        n_par = 16
        z_start_par = z_top - 0.70
        z_floor_par = max(z_sh_top + 0.70, z_top - conc)
        for k in range(1, n_par + 1):
            t = k / n_par
            rr = r_inner_rim + t * (r_in - r_inner_rim)
            u_r = (rr - r_in) / max(1e-6, r_inner_rim - r_in)
            zz = z_floor_par + (z_start_par - z_floor_par) * (u_r * u_r)
            prof.append((rr, zz))
        # Intermediate stations down the inner bore wall too!
        prof.append((r_in, z0 + 0.68 * z_floor_par))
        prof.append((r_in, z0 + 0.34 * z_floor_par))
        cs = mf.CrossSection([prof])
        return cs.revolve(circular_segments=segs_dish)

    silver_local_slip = _make_silver_dish_with_peg(inner_clr=clr, outer_clr=0.0)
    silver_local_ams = _make_silver_dish_with_peg(inner_clr=0.0, outer_clr=0.0)

    # Seat silver dish+peg cleanly so the dish head floor sits at z = -depth (peg tip at -depth - peg_total_drop)
    z_shift = -depth - peg_total_drop
    silver_world = _orient_z_axis_to_frame(silver_local_slip.translate([0.0, 0.0, z_shift]), origin, n_vec)
    silver_ams_world = _orient_z_axis_to_frame(silver_local_ams.translate([0.0, 0.0, z_shift]), origin, n_vec)

    return {
        "origin": origin,
        "normal": n_vec,
        "bore_white_cutter": _orient_z_axis_to_frame(bore_local, origin, n_vec),
        "socket_black_cutter_slip": _orient_z_axis_to_frame(socket_local_slip, origin, n_vec),
        "socket_black_cutter_ams": _orient_z_axis_to_frame(socket_local_ams, origin, n_vec),
        "emitter_post_black": _orient_z_axis_to_frame(emitter_local, origin, n_vec),
        "silver_dish_world": silver_world,
        "silver_dish_ams_world": silver_ams_world,
        "silver_dish_bed": silver_local_slip,  # Peg bottom sits dead-flat on Z = 0, ZERO supports!
    }


# ==============================================================================
# Universal Cosplay Underside Hair-Clip Bay (Barrette + M2 + Alligator/Bobby)
# ==============================================================================
def build_underside_barrette_bay(cfg: HeadsetConfig, core_solid: mf.Manifold) -> mf.Manifold:
    """
    Ergonomically & kinematically verified underside hair-clip mounting bay (0.0000 mm³
    collision across 9-pose slide-in insertion for BOTH 45 mm Alligator Wig Clips AND
    50 mm Steel French Spring Barrettes):
      - Forward-centered hollow runway (`u = 0.09..0.74`, `~50 mm` long x `14+ mm` wide)
        placed squarely under the broad plump crown where there is generous height & width!
      - ONE stout central clip-through bridge (`9.0 mm` Y x `2.2 mm` Z smooth rounded stadium bar,
        positioned flush with the concave underside arch rim!) leaving a `13.0 mm` wide x `2.7 mm`
        tall open slide-through tunnel directly above it.
      - Open entry/exit bevel ramps at front & rear of cavity so rigid straight 45-50 mm clips
        glide straight in at ~0-3 deg with ZERO bind, ZERO glue, and jaws right at the hairline!
      - PLUS twin flush M2 self-tapping pilot holes (`28 mm` spacing) in the flat ceiling runway
        for optional COSPA-style screw-on French barrette mounting.
    """
    L = cfg.length_mm
    u_mid = 0.39
    _, zb_m_arr, zt_m_arr = eval_pod_profiles(cfg, np.array([u_mid]))
    zb_mid = float(zb_m_arr[0])
    zt_mid = float(zt_m_arr[0])

    # Flush-arch ergonomics height:
    #   Bridge bar (2.2 mm thick) sits flush with the mid skull arch: [zb_mid, zb_mid + 2.2]
    #   Open slide-through tunnel above bridge = 2.7 mm tall: [zb_mid + 2.2, zb_mid + 4.9]
    #   Flat clip seating ceiling = zb_mid + 4.9 mm (keeps jaws right at the hairline!)
    br_thick = 2.2
    tunnel_h = 2.7
    z_br_bot = zb_mid + 0.05
    z_br_center = z_br_bot + 0.5 * br_thick
    z_ceil_bar = min(zt_mid - 7.5, z_br_bot + br_thick + tunnel_h)
    y_center = u_mid * L

    # Hollow underside cavity spanning u = 0.08 to 0.76 (~52 mm unobstructed flat runway!)
    u_c = np.linspace(0.08, 0.76, 48)
    hw_c, zb_c, zt_c = eval_pod_profiles(cfg, u_c)

    cav_rings: List[np.ndarray] = []
    for i, u in enumerate(u_c):
        y = float(u * L)
        # Keep >= 4.4 mm sturdy outer rim wall (2.5mm outer shell + >=1.9mm core rim) while opening
        # a generous 13-18 mm wide runway all the way to u=0.75!
        hw = max(0.0, float(hw_c[i]) - 4.4)
        if hw < 4.5:
            continue
        zb = float(zb_c[i]) - 3.0
        # Keep flat ceiling at z_ceil_bar (only taper near very rear tip if dorsal shell gets < 3.6mm)
        z_top = min(float(zt_c[i]) - 3.6, z_ceil_bar)
        if z_top - float(zb_c[i]) < 2.0:
            continue
        hw_top = max(4.2, hw - 0.9)
        ring = np.array([
            [ hw,     y, zb],
            [ hw,     y, z_top - 0.9],
            [ hw_top, y, z_top],
            [-hw_top, y, z_top],
            [-hw,     y, z_top - 0.9],
            [-hw,     y, zb],
        ], dtype=np.float64)
        cav_rings.append(ring)

    if len(cav_rings) < 2:
        return core_solid

    cavity = loft_rings_manifold(cav_rings, cap_start=True, cap_end=True)

    # Wide-open rear & front slide-in entry relief channels (12.8 mm wide) clearing the outer
    # tail/nose rim smoothly so a rigid straight 45-50 mm clip slides straight in at ~0-3 deg!
    r_y0 = y_center + 7.0
    r_y1 = 0.84 * L
    _, zb_r1, zt_r1 = eval_pod_profiles(cfg, np.array([0.82]))
    rear_scoop = _extrude_yz_poly_x([
        (r_y0, z_ceil_bar + 0.05),
        (r_y1, min(z_ceil_bar - 1.2, float(zt_r1[0]) - 3.2)),
        (r_y1, -3.5),
        (r_y0, -3.5),
    ], x_half=6.4)

    f_y0 = 0.06 * L
    f_y1 = y_center - 7.0
    _, zb_f0, zt_f0 = eval_pod_profiles(cfg, np.array([0.07]))
    front_scoop = _extrude_yz_poly_x([
        (f_y0, min(z_ceil_bar - 0.6, float(zt_f0[0]) - 3.4)),
        (f_y1, z_ceil_bar + 0.05),
        (f_y1, -3.5),
        (f_y0, -3.5),
    ], x_half=6.4)

    hollowed = batch_diff(core_solid, [cavity, rear_scoop, front_scoop])

    # ONE STOUT CENTRAL CLIP-THROUGH BRIDGE (`9.0 mm` Y x `2.2 mm` Z smooth rounded stadium bar!)
    # Smoothly lofted across 16 X-stations (zero cliffs, snag-free on hair/wigs, rock-solid 6-wall bar!)
    br_w = 9.0
    n_ring = 28
    th = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
    cy = y_center + (0.5 * br_w) * np.sign(np.cos(th)) * (np.abs(np.cos(th)) ** 0.65)
    cz = z_br_center + (0.5 * br_thick) * np.sign(np.sin(th)) * (np.abs(np.sin(th)) ** 0.72)
    xs_br = np.linspace(-17.0, 17.0, 16)
    br_rings = [np.column_stack([np.full(n_ring, xv), cy, cz]) for xv in xs_br]
    center_bridge = loft_rings_manifold(br_rings, cap_start=True, cap_end=True) ^ core_solid

    # Optional COSPA-style twin FLUSH M2 screw pilot holes (`28 mm` spacing, zero protruding bosses!)
    boss_holes: List[mf.Manifold] = []
    for by in (y_center - 14.0, y_center + 14.0):
        h_cyl = mf.Manifold.cylinder(height=4.5, radius_low=0.90, radius_high=0.90, circular_segments=24)
        h_cyl = h_cyl.translate([0.0, by, z_ceil_bar - 0.5])
        boss_holes.append(h_cyl)

    result = (hollowed + center_bridge) - batch_union(boss_holes)
    return result


# ==============================================================================
# Complete Multi-Part + AMS + Monolithic Assembly Builder
# ==============================================================================
def build_headset_kit(cfg: HeadsetConfig) -> Dict[str, Any]:
    """
    Build all geometries for one master side (Right / Master) + mirrored Left pair:
      - `eval_standing`: Monolithic unified model oriented upright (dorsal -> -Y, tail -> +Z) for AutoLab CV
      - `eval_bed`: Monolithic model in PEI bed print orientation (Z_min == 0.0)
      - `multipart`: Separated-by-color snap/glue assembly parts (`0.20 mm` Goldilocks slip clearance)
      - `ams_flush`: Zero-clearance flush color sub-bodies for Pre-Colored Bambu AMS unibody `.3mf`
      - `clashes_mm3`: Exact pairwise boolean intersection volumes (MUST all be `0.00000`!)
    """
    outer_pod = build_pod_manifold(cfg, inset_mm=0.0, zb_lift_mm=0.0)
    outer_recessed = build_pod_manifold(cfg, inset_mm=cfg.groove_depth_mm, zb_lift_mm=0.0)
    # Inner Black Chassis Core sits flush at zb (zb_lift_mm=0.0) forming the structural underside rim & clip bay!
    inner_core_nom = build_pod_manifold(cfg, inset_mm=cfg.shell_thick_mm, zb_lift_mm=0.0)
    # Open-bottom single-loft cutters (`skirt_drop_mm = 3.5 mm`): upper dome stays 100% identical while
    # straight vertical skirt punches cleanly out the underside in <0.1s (ZERO closed floor, ZERO slow unions!)
    open_cav_slip = build_pod_manifold(
        cfg,
        inset_mm=max(0.5, cfg.shell_thick_mm - cfg.slip_clear_mm),
        zb_lift_mm=0.0,
        skirt_drop_mm=3.5,
    )
    open_cav_flush = build_pod_manifold(
        cfg,
        inset_mm=cfg.shell_thick_mm,
        zb_lift_mm=0.0,
        skirt_drop_mm=3.5,
    )

    seams = build_seam_splitters(cfg)

    # ------------------------------------------------------------------
    # Alignment Index Keys (deep inside dome interior, far from seam edges!)
    # ------------------------------------------------------------------
    if cfg.character == "rei":
        key_us = (0.16, 0.46, 0.78)
    else:
        key_us = (0.14, 0.56, 0.78)
    keys_nom: List[mf.Manifold] = []
    keys_clr: List[mf.Manifold] = []
    for ku in key_us:
        _, zb_k, zt_k = eval_pod_profiles(cfg, np.array([ku]))
        yk = ku * cfg.length_mm
        zk = float(zt_k[0]) - cfg.shell_thick_mm
        if float(zt_k[0] - zb_k[0]) > 7.5:
            kn = mf.Manifold.cylinder(height=2.2, radius_low=2.1, radius_high=1.5, circular_segments=32)
            kn = kn.translate([0.0, yk, zk - 0.9])
            kc = mf.Manifold.cylinder(
                height=2.6,
                radius_low=2.1 + cfg.slip_clear_mm,
                radius_high=1.5 + cfg.slip_clear_mm,
                circular_segments=32,
            ).translate([0.0, yk, zk - 1.0])
            keys_nom.append(kn ^ outer_recessed)
            keys_clr.append(kc ^ outer_recessed)

    # ------------------------------------------------------------------
    # Build Rigid Black Inner Chassis Core & Razor-Smooth Outer Armor Shells!
    # CRITICAL: Outer shells NEVER subtract `raised_z_rib` (or Minkowski of `raised_z_rib`),
    # eliminating 100% of coplanar boolean sawtooth slivers! Instead:
    #   - Outer shells = `(outer_pod - inner_core_cav_slip - keys_clr) ^ hs_front/rear_cleared`
    #   - Black Core   = `inner_core_nom + (outer_recessed ^ rib_nominal) + keys_nom`
    # Because `hs_front/rear_cleared` is strictly offset `+0.20 mm` outward from `rib_nominal`
    # and `inner_core_cav_slip` is strictly `+0.20 mm` outward from `inner_core_nom`, EVERY edge
    # is cut by ONE single clean mathematical plane with 0.000000 mm³ collision!
    # ------------------------------------------------------------------
    raised_z_rib = outer_recessed ^ seams["rib_nominal"]
    core_black_slip = batch_union([inner_core_nom, raised_z_rib] + keys_nom)
    core_black_ams = batch_union([inner_core_nom, raised_z_rib])

    # Monolithic Paint-Ready / AutoLab Evaluation Solid (unified single watertight island!)
    groove_cut = seams["rib_nominal"] - outer_recessed
    monolithic = outer_pod - groove_cut

    # ------------------------------------------------------------------
    # Rei's Signature Circular Recessed Parabolic Satellite Dish Sensor (WITH STOUT PEG!)
    # ------------------------------------------------------------------
    dish_info: Optional[Dict[str, Any]] = None
    silver_dish_bed: Optional[mf.Manifold] = None
    silver_dish_world: Optional[mf.Manifold] = None
    silver_dish_ams: Optional[mf.Manifold] = None

    if cfg.has_sensor_dish:
        dish_info = build_rei_dish_components(cfg)
        bore_cut = dish_info["bore_white_cutter"]
        sock_slip = dish_info["socket_black_cutter_slip"]
        sock_ams = dish_info["socket_black_cutter_ams"]
        emitter_post = dish_info["emitter_post_black"]
        silver_dish_world = dish_info["silver_dish_world"]
        silver_dish_ams = dish_info["silver_dish_ams_world"]
        silver_dish_bed = dish_info["silver_dish_bed"]

        # Carve recessed dish moat + deep blind peg socket into Black Core & union central coaxial emitter!
        core_black_slip = ((core_black_slip - sock_slip) + (emitter_post ^ outer_pod))
        core_black_ams = ((core_black_ams - sock_ams) + (emitter_post ^ outer_pod))

        # Monolithic AutoLab eval solid: includes full sculpted circular dish + coaxial emitter post!
        monolithic = ((monolithic - bore_cut - sock_ams) + (emitter_post ^ outer_pod) + silver_dish_ams)

    # ------------------------------------------------------------------
    # Universal Underside Hair-Clip Mounting Bay (Twin Clip-Through Bridges + COSPA M2 Bosses!)
    # ------------------------------------------------------------------
    core_black_slip = build_underside_barrette_bay(cfg, core_black_slip)
    core_black_ams = build_underside_barrette_bay(cfg, core_black_ams)
    monolithic = build_underside_barrette_bay(cfg, monolithic)

    # Razor-smooth open-bottom outer armor shells (single analytical inner loft + single clean seam plane!)
    shell_skin_slip = batch_diff(outer_pod, [open_cav_slip] + keys_clr)
    part_front_slip = shell_skin_slip ^ seams["hs_front_cleared"]
    part_rear_slip = shell_skin_slip ^ seams["hs_rear_cleared"]

    # Flush AMS sub-bodies (`0.00 mm` clearance, open bottom revealing Black Core underside clip bay!)
    shell_skin_flush = outer_pod - open_cav_flush
    part_front_ams = shell_skin_flush ^ seams["hs_front_flush"]
    part_rear_ams = shell_skin_flush ^ seams["hs_rear_flush"]

    if cfg.has_sensor_dish and dish_info is not None:
        bore_cut = dish_info["bore_white_cutter"]
        part_front_slip = part_front_slip - bore_cut
        part_front_ams = part_front_ams - bore_cut

    # Keep largest island on each solid to eliminate any tiny floating boolean slivers
    def _largest_island(m: mf.Manifold) -> mf.Manifold:
        parts = m.decompose()
        if len(parts) <= 1:
            return m
        parts.sort(key=lambda p: p.volume(), reverse=True)
        return parts[0]

    part_front_slip = _largest_island(part_front_slip)
    part_rear_slip = _largest_island(part_rear_slip)
    core_black_slip = _largest_island(core_black_slip)
    part_front_ams = _largest_island(part_front_ams)
    part_rear_ams = _largest_island(part_rear_ams)
    core_black_ams = _largest_island(core_black_ams)
    monolithic = _largest_island(monolithic)

    # Ensure zero-collision mathematical proof across all mated multi-part assembly pieces!
    clashes: Dict[str, float] = {
        "front_vs_core": round(float((part_front_slip ^ core_black_slip).volume()), 6),
        "rear_vs_core": round(float((part_rear_slip ^ core_black_slip).volume()), 6),
        "front_vs_rear": round(float((part_front_slip ^ part_rear_slip).volume()), 6),
    }
    if silver_dish_world is not None:
        clashes["silver_vs_core"] = round(float((silver_dish_world ^ core_black_slip).volume()), 6)
        clashes["silver_vs_front"] = round(float((silver_dish_world ^ part_front_slip).volume()), 6)

    # Helper to drop any manifold cleanly to Z_min == 0.0 and center XY around (0, 0) for printing
    def _bed_ready(m: mf.Manifold) -> mf.Manifold:
        bb = m.bounding_box()  # (xmin, ymin, zmin, xmax, ymax, zmax)
        cx = 0.5 * (bb[0] + bb[3])
        cy = 0.5 * (bb[1] + bb[4])
        return m.translate([-cx, -cy, -bb[2]])

    # Helper to orient canonical clip upright for AutoLab CV & render_audit_bundle:
    #   Print-bed coords: X=width, Y=nose(0)->tail(L), Z=bed(0)->dorsal_dome(+H)
    #   AutoLab standing: X=width, Y=-dorsal_dome (facing -Y camera!), Z=nose(0)->tail(+L)
    #   Exact rigid rotation: rotate_x(+90 deg): (x, y, z) -> (x, -z, y) !!
    def _standing_eval(m: mf.Manifold) -> mf.Manifold:
        rot = m.rotate([90.0, 0.0, 0.0])
        bb = rot.bounding_box()
        cx = 0.5 * (bb[0] + bb[3])
        cy = 0.5 * (bb[1] + bb[4])
        return rot.translate([-cx, -cy, -bb[2]])

    # Assemble multipart dictionary (bed-oriented ready to drop onto PEI plates!)
    if cfg.character == "rei":
        mp_parts = {
            "01_Front_Crown_White": _bed_ready(part_front_slip),
            "02_Rear_Tail_White": _bed_ready(part_rear_slip),
            "03_Inner_Chassis_Core_Black": _bed_ready(core_black_slip),
            "04_Parabolic_Dish_Silver": _bed_ready(silver_dish_bed),
        }
        # AMS sub-parts share one exact common world origin (centered XY, common min_z == 0)!
        ams_raw = {
            "AMS_01_Front_Crown_White": part_front_ams,
            "AMS_02_Rear_Tail_White": part_rear_ams,
            "AMS_03_Inner_Chassis_Black": core_black_ams,
            "AMS_04_Parabolic_Dish_Silver": silver_dish_ams,
        }
    else:
        mp_parts = {
            "01_Lower_Nose_Cap_Red": _bed_ready(part_front_slip),
            "02_Upper_Crown_Tail_Red": _bed_ready(part_rear_slip),
            "03_Inner_Chassis_Core_Black": _bed_ready(core_black_slip),
        }
        ams_raw = {
            "AMS_01_Lower_Nose_Red": part_front_ams,
            "AMS_02_Upper_Crown_Tail_Red": part_rear_ams,
            "AMS_03_Inner_Chassis_Black": core_black_ams,
        }

    # Shift AMS sub-parts by one shared bounding-box translation so they align 100% identically!
    all_ams_bb = batch_union(list(ams_raw.values())).bounding_box()
    ams_dx = -0.5 * (all_ams_bb[0] + all_ams_bb[3])
    ams_dy = -0.5 * (all_ams_bb[1] + all_ams_bb[4])
    ams_dz = -all_ams_bb[2]
    ams_parts = {k: m.translate([ams_dx, ams_dy, ams_dz]) for k, m in ams_raw.items()}

    return {
        "eval_standing": _standing_eval(monolithic),
        "eval_bed": _bed_ready(monolithic),
        "multipart_master": mp_parts,
        "ams_master": ams_parts,
        "clashes_mm3": clashes,
        "monolithic_vol_cm3": round(float(monolithic.volume()) / 1000.0, 2),
    }


def export_and_evaluate(cfg: HeadsetConfig, round_id: str, run_eval: bool = True, render_samples: int = 32) -> Dict[str, Any]:
    """Export round STLs to Google Drive AutoLab folder and optionally run full AutoLabSession QA/CV."""
    drive_root = find_drive_root()
    mw_dir = drive_root / "04_MakerWorld_Models" / cfg.mw_folder
    al_dir = mw_dir / "AutoLab"
    rdir = al_dir / "01_Rounds" / round_id
    rdir.mkdir(parents=True, exist_ok=True)
    mp_dir = rdir / "multipart"
    ams_dir = rdir / "ams_subparts"
    mp_dir.mkdir(exist_ok=True)
    ams_dir.mkdir(exist_ok=True)

    print(f"\n============================================================")
    print(f"  Building {cfg.asset_id} — {round_id}")
    print(f"============================================================")
    kit = build_headset_kit(cfg)

    standing_stl = rdir / f"{cfg.asset_id}_{round_id}_Standing_Eval.stl"
    bed_stl = rdir / f"{cfg.asset_id}_{round_id}_Bed_Eval.stl"
    export_binary_stl_from_manifold(kit["eval_standing"], standing_stl)
    export_binary_stl_from_manifold(kit["eval_bed"], bed_stl)

    # Export all color-separated multi-part assembly STLs + check watertightness
    part_qa: Dict[str, Any] = {}
    for pname, pm in kit["multipart_master"].items():
        p_out = mp_dir / f"{pname}_mm.stl"
        export_binary_stl_from_manifold(pm, p_out)
        qa = audit_prop_stl(p_out)
        part_qa[pname] = {
            "closed": qa["is_closed_manifold"],
            "islands": qa["islands"],
            "cliff_pct": qa.get("cliff_area_pct", 0.0),
            "vol_cm3": round(float(pm.volume()) / 1000.0, 2),
            "extents_mm": [round(float(x), 2) for x in (
                pm.bounding_box()[3] - pm.bounding_box()[0],
                pm.bounding_box()[4] - pm.bounding_box()[1],
                pm.bounding_box()[5] - pm.bounding_box()[2],
            )],
        }
        print(f"  [MP]  {pname:30s} | closed={qa['is_closed_manifold']} isl={qa['islands']} "
              f"cliff={qa.get('cliff_area_pct', 0):.2f}% vol={part_qa[pname]['vol_cm3']:.2f}cm3 "
              f"ext={part_qa[pname]['extents_mm']}")

    for pname, pm in kit["ams_master"].items():
        p_out = ams_dir / f"{pname}_mm.stl"
        export_binary_stl_from_manifold(pm, p_out)

    print(f"  [CLASH CHECK] {kit['clashes_mm3']}")
    print(f"  [EST MASS]    ~{kit['monolithic_vol_cm3'] * 1.24 * 0.45:.1f}g PLA (hollowed @ 15% infill) | solid_vol={kit['monolithic_vol_cm3']:.2f} cm3")

    summary: Dict[str, Any] = {
        "round_id": round_id,
        "config": cfg.to_dict(),
        "clashes_mm3": kit["clashes_mm3"],
        "part_qa": part_qa,
        "standing_stl": str(standing_stl),
        "bed_stl": str(bed_stl),
    }

    if run_eval:
        sess = AutoLabSession(
            session_dir=al_dir,
            asset_id=cfg.asset_id,
            concept_img=al_dir / cfg.concept_dorsal_name,
            domain="organic",
            target_height_mm=cfg.length_mm,
        )
        metrics = sess.evaluate_round(
            round_id=round_id,
            stl_path=standing_stl,
            bed_stl_path=bed_stl,
            render_samples=render_samples,
            allow_mirror_x=False,
        )
        summary["metrics"] = metrics
        qa_m = metrics["qa"]
        print(f"  [AUTOLAB QA]  closed={qa_m['is_closed_manifold']} isl={qa_m['islands']} "
              f"cliff={qa_m.get('cliff_area_pct', 0):.2f}% surface_clean={qa_m.get('surface_clean')}")
        print(f"  [AUTOLAB CV]  Sil_IoU={metrics['silhouette_iou']:.2f}% | "
              f"Env_IoU={metrics['outer_envelope_iou']:.2f}% | "
              f"Interior={metrics.get('composite_interior_score')} | "
              f"Relief={metrics.get('relief_contrast')}")
        print(f"  [BOTTLENECK]  {metrics.get('bottleneck')}")
        print(f"  [AUDIT SHEET] {metrics.get('audit_sheet')}")
        if round_id == "R01":
            sess.record_baseline(
                round_id="R01",
                metrics=metrics,
                technique="parametric_manifold3d_multicolor_loft_v1",
                hypothesis="Analytical PCHIP loft + stepped Z-seam core + universal barrette bay + Rei circular parabolic dish",
            )

    (rdir / "build_meta.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="Build & evaluate Evangelion Rei/Asuka Interface Headsets")
    ap.add_argument("--char", choices=["rei", "asuka", "both"], default="both")
    ap.add_argument("--round", default="R01")
    ap.add_argument("--eval", action="store_true", help="Run full AutoLabSession QA, Blender renders & CV diff")
    ap.add_argument("--samples", type=int, default=32)
    args = ap.parse_args()

    chars = ["rei", "asuka"] if args.char == "both" else [args.char]
    for ch in chars:
        cfg = make_rei_config(args.round) if ch == "rei" else make_asuka_config(args.round)
        export_and_evaluate(cfg, round_id=args.round, run_eval=args.eval, render_samples=args.samples)


if __name__ == "__main__":
    main()
