#!/usr/bin/env python3
"""
MW_49 Druid Living-Bark, Toadstool & Oak-Vine Vambrace — 10-Cycle Sweetspot R&D Engine
======================================================================================
Dedicated single-model programmatic sculpting forge (`V6_MW49_Druid_10Cycle_DeepDive_Lab`)
engineered from our forensic 3D & visual breakdown of the locked gold-standard reference:
`MW_49AL_Druid_Living_Bark_Mushroom_Vine_Bracer` (`103.48 x 74.81 x 212.98 mm`, `206.7 g`, `9.5/10`).

Preserves `MW_49AL` 100% READ-ONLY and saves every programmatic cycle (`C01`..`C10`) untouched inside:
`MW_01_EmberCore_Mage_Filigree_Bracer/05_Final_STL_Under500k/V6_MW49_Druid_10Cycle_DeepDive_Lab/`

Core Architectural Breakthroughs vs. `V5_02_R3` (`7.8/10` recalibrated baseline):
  1. **Exact `MW_49AL` Sleek Proportions (`~103.5 x 74.5 x 213.0 mm`, `1 : 1.37` Monotonic Taper, `~220 g`)**:
     Eliminates `V5`'s `123 x 82 x 248 mm` (`472 g`) optical-chamber bloat!
  2. **Shield-Pointed Inverted V-Chevron Wrist Cuff + Rolled Elbow Root Collar**:
     Eliminates the sawn-off `Z = 0` PVC-pipe bottom ring while keeping a hidden `75 mm^2` flat `Z = 0`
     chin landing pad at the pointed V-tip (`0` failures on `audit_3mf_build_plate.py` with `8 mm` brim + trees!).
  3. **Tripartite Frame-and-Field Shield Composition**:
     - Quiet Split-Timber Side-Plank Cheeks (`|u| >= 28.5 mm`) with **5-Octave Non-Periodic Carved Wood-Grain FBM**
       (ZERO periodic `sin()` waves!) + **6 Raised Spiral Branch-Knothole Whorls** (`3` per cheek).
     - Deep Concave Recessed Forest-Floor Shadow Bays (`|u| in [8.5..28.5 mm]`, `4.8-7.2 mm` sunken!).
     - Central Multi-Strand Braided Heartwood Y-Trunk physically cinched by **3 Multi-Wrap Braided Twine Lashings**.
  4. **True Campanulate Woodland *Mycena* Rim Toadstools (100% Hidden Underside Gills)**:
     Slender `2.3-3.4 mm` curved stipes + smooth umbo domes perched in 2 upright rim clusters (`Z = 186..209 mm`)
     with radial gill blades tucked strictly UNDERNEATH the overhanging cap ceiling (`0` outer-fluted artichoke bells!).
  5. **4 Distinct High-Res (`32`-Vertex Smooth Cross-Section) Botanical Foliage Species**:
     Soft-lobed arched Oak Crown Rosette (`9-11` leaves), Pointed Laurel Wrist-Finial Fan (`5-6` leaves),
     Pinnate Multi-Leaflet Woodland Fern Fronds, and Creeping Over/Under Ivy Vines with tiny Teardrop Leaves!
  6. **Unified `embercore_mode: bool` Switch Preserved (`False` = Solid `MW_49AL` Default; `True` = Backlit Bays)**.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cap_primitives_lib as cp
import embercore_armor_forge as af
from embercore_v3_engine import _weld_manifold_mesh, smoothstep, tm_to_manifold
import embercore_v2_vsheet_forge as vf
import embercore_v4_organic_morphogenesis_forge as v4f
import manifold_seal_utils as msu
import organic_morphogenesis_lib as org
import path_config

MW49_H = 213.0
MW49_ARC_R = 40.0


def get_v6_mw49_lab_dir() -> Path:
    root = Path(path_config.find_drive_root())
    d = (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V6_MW49_Druid_10Cycle_DeepDive_Lab"
    )
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_mw49_gold_reference_stl() -> Path:
    """Strictly READ-ONLY path to the locked MW_49AL StrapSlots reference STL."""
    root = Path(path_config.find_drive_root())
    return (
        root
        / "04_MakerWorld_Models"
        / "MW_49AL_Druid_Living_Bark_Mushroom_Vine_Bracer"
        / "05_Final_STL_Under500k"
        / "Druid_Living_Bark_Mushroom_Vine_Bracer_RimMushrooms_MakerMark_StrapSlots_mm.stl"
    )


# ==============================================================================
# 1. EXACT `MW_49AL` PROPORTIONED SLEEK FOREARM CARRIER (`103.5 x 74.8 x 213.0 mm`)
# ==============================================================================
@dataclass
class MW49DruidCarrier(af.CarrierSurface):
    """
    Matches `MW_49AL`'s sleek `1 : 1.37` monotonic forearm armor cone (`75.6 mm` outer wrist ->
    `103.5 mm` outer elbow, `213.0 mm` total height, `>= 62.5 mm` un-pinched inner wrist entry,
    and `3.6-4.4 mm` lightweight solid base wall -> `~215-245 g` PLA instead of `472 g`!).
    """
    height_mm: float = MW49_H
    rx_wrist: float = 32.1       # Inner width at wrist = 64.2 mm (`>= 62.5 mm` clear inner entry + true 1:1.35 taper!)
    ry_wrist: float = 25.6
    rx_upper: float = 43.1       # Exact `103.4 mm` outer elbow X-span matching `MW_49AL` (`103.48 mm`)!
    ry_upper: float = 33.8
    wrist_flare_mm: float = 1.00 # Localized bottom cuff comfort un-pinch
    dorsal_camber_mm: float = 2.2
    dorsal_chamber_mm: float = 1.4
    arc_ref_r: float = MW49_ARC_R

    def _radial_fields(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        t = np.clip(v / 192.0, -0.10, 1.18)
        theta = u / self.arc_ref_r
        ct = np.cos(np.clip(theta, -0.65 * math.pi, 0.65 * math.pi))
        ct_pos = np.maximum(0.0, ct)

        # Clean monotonic `1 : 1.37` armor cone from wrist (`v=15`) to elbow collar (`v=188`)
        s_cone = np.clip((v - 14.0) / 174.0, 0.0, 1.04)
        rx = self.rx_wrist + (self.rx_upper - self.rx_wrist) * (s_cone ** 0.92)
        ry = self.ry_wrist + (self.ry_upper - self.ry_wrist) * (s_cone ** 0.94)

        wf = smoothstep((0.12 - np.clip(t, 0.0, 1.0)) / 0.12)
        rx = rx + self.wrist_flare_mm * wf

        body_sin = np.sin(math.pi * np.clip((v - 8.0) / 184.0, 0.0, 1.0))
        ry = (
            ry
            + self.dorsal_camber_mm * body_sin * (ct_pos ** 1.35)
            + self.dorsal_chamber_mm * (ct_pos ** 1.75)
        )
        return rx, ry

    def eval_xyz(self, u: np.ndarray, v: np.ndarray, z: np.ndarray) -> np.ndarray:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z_a = np.asarray(z, dtype=np.float64)
        rx, ry = self._radial_fields(u_a, v_a)
        th = u_a / self.arc_ref_r
        st, ct = np.sin(th), np.cos(th)
        px0 = rx * st
        py0 = -ry * ct
        nx = st / np.maximum(rx, 1e-6)
        ny = -ct / np.maximum(ry, 1e-6)
        nn = np.hypot(nx, ny)
        nx /= np.maximum(nn, 1e-9)
        ny /= np.maximum(nn, 1e-9)
        return np.column_stack([px0 + z_a * nx, py0 + z_a * ny, v_a])

    def eval_frame(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        u_a = np.asarray(u, dtype=np.float64)
        v_a = np.asarray(v, dtype=np.float64)
        z0 = np.zeros_like(u_a)
        p0 = self.eval_xyz(u_a, v_a, z0)
        eps = 0.25
        tu = (self.eval_xyz(u_a + eps, v_a, z0) - self.eval_xyz(u_a - eps, v_a, z0)) / (2.0 * eps)
        tv = (self.eval_xyz(u_a, v_a + eps, z0) - self.eval_xyz(u_a, v_a - eps, z0)) / (2.0 * eps)
        tu /= np.maximum(np.linalg.norm(tu, axis=1, keepdims=True), 1e-9)
        tv /= np.maximum(np.linalg.norm(tv, axis=1, keepdims=True), 1e-9)
        n_hat = self.eval_xyz(u_a, v_a, np.ones_like(u_a)) - p0
        n_hat /= np.maximum(np.linalg.norm(n_hat, axis=1, keepdims=True), 1e-9)
        return p0, tu, tv, n_hat


def make_mw49_uv_grid(du_target: float = 0.50, dv_target: float = 0.52):
    u_lim = 86.0
    v_min, v_max = -2.0, 214.0
    nu = int(round(2.0 * u_lim / du_target)) + 1
    if nu % 2 == 0:
        nu += 1
    nv = int(round((v_max - v_min) / dv_target)) + 1
    us = np.linspace(-u_lim, u_lim, nu)
    vs = np.linspace(v_min, v_max, nv)
    ug, vg = np.meshgrid(us, vs, indexing="ij")
    return us, vs, ug, vg, float(us[1] - us[0]), float(vs[1] - vs[0])


def sample_c2(waypoints: list[tuple[float, float, float]], n: int = 84) -> np.ndarray:
    pts = np.asarray(waypoints, dtype=np.float64)
    d = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    u = np.concatenate([[0.0], np.cumsum(np.maximum(d, 1e-4))])
    u /= u[-1]
    ut = np.linspace(0.0, 1.0, n)
    return np.column_stack([CubicSpline(u, pts[:, k], bc_type="natural")(ut) for k in range(3)])


def orient_onto_mw49(
    m_local: mf.Manifold,
    carrier: MW49DruidCarrier,
    u_c: float,
    v_c: float,
    z_offset: float = 3.5,
    pitch_deg: float = 0.0,
    yaw_deg: float = 0.0,
    roll_deg: float = 0.0,
) -> mf.Manifold:
    m = m_local
    if abs(roll_deg) > 0.05 or abs(pitch_deg) > 0.05 or abs(yaw_deg) > 0.05:
        m = m.rotate([pitch_deg, yaw_deg, roll_deg])
    return v4f._orient_local_manifold_onto_carrier(m, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=0.0)  # type: ignore[arg-type]


# ==============================================================================
# 2. 5-OCTAVE NON-PERIODIC SPLIT-TIMBER FBM, SPIRAL KNOTS & WORLEY MOSS
# ==============================================================================
def _hash_value_noise_2d(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    """Fast vectorized $C^2$-interpolated 2D gradient/value lattice noise (ZERO periodic `sin()` stripes!)."""
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf = x - xi
    yf = y - yi
    u = xf * xf * xf * (xf * (xf * 6.0 - 15.0) + 10.0)
    v = yf * yf * yf * (yf * (yf * 6.0 - 15.0) + 10.0)

    def _h(ix: np.ndarray, iy: np.ndarray) -> np.ndarray:
        n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        n = (n ^ (n >> 16)) & 0xFFFFFFFF
        return (n.astype(np.float64) / 2147483647.5) - 1.0

    n00 = _h(xi, yi)
    n10 = _h(xi + 1, yi)
    n01 = _h(xi, yi + 1)
    n11 = _h(xi + 1, yi + 1)
    nx0 = n00 * (1.0 - u) + n10 * u
    nx1 = n01 * (1.0 - u) + n11 * u
    return nx0 * (1.0 - v) + nx1 * v


def nonperiodic_wood_grain_fbm(
    ug: np.ndarray,
    vg: np.ndarray,
    seed: int = 4901,
    u_scale: float = 0.24,
    v_scale: float = 0.028,
    octaves: int = 5,
    warp_mm: float = 3.6,
) -> np.ndarray:
    """
    Authentic non-periodic split-oak wood grain (`9:1` anisotropic longitudinal stretch + domain warp +
    incommensurate octave lacunarity `2.137` -> ZERO repeating sine-wave corrugation!).
    Returns values in `[0, 1]`.
    """
    wx = _hash_value_noise_2d(ug * 0.065, vg * 0.022, seed + 17) * warp_mm
    wy = _hash_value_noise_2d(ug * 0.055 + 11.3, vg * 0.025 + 7.1, seed + 31) * (warp_mm * 2.5)
    uw = ug + wx
    vw = vg + wy

    tot = np.zeros_like(ug, dtype=np.float64)
    amp = 1.0
    amp_sum = 0.0
    fu, fv = u_scale, v_scale
    for oc in range(octaves):
        n = _hash_value_noise_2d(uw * fu + oc * 19.7, vw * fv + oc * 13.1, seed + oc * 101)
        # Mix smooth timber fibers (65%) + crisp split-chisel grain checks (35% ridged)
        ridged = 1.0 - np.abs(n)
        tot += amp * (0.62 * (0.5 + 0.5 * n) + 0.38 * (ridged ** 1.5))
        amp_sum += amp
        amp *= 0.52
        fu *= 2.137
        fv *= 2.073
    out = tot / max(amp_sum, 1e-9)
    # Subtle planar chisel quantization + smooth blend so planks feel hand-adze-carved!
    chisel = np.round(out * 5.0) / 5.0
    return 0.72 * out + 0.28 * chisel


def stamp_spiral_plank_knotholes(
    ug: np.ndarray,
    vg: np.ndarray,
    knots: list[tuple[float, float, float, float, float]],
) -> tuple[np.ndarray, np.ndarray]:
    """
    Sculpts raised concentric/spiral branch-knothole whorls (`MW_49AL`'s 6 signature plank knots!)
    and returns `(z_add_mm, grain_deflection_u_mm)` so timber grain flows AROUND every knot!
    `knots`: list of `(u_c, v_c, rx, ry, spin_sgn)`.
    """
    z_knot = np.zeros_like(ug, dtype=np.float64)
    u_defl = np.zeros_like(ug, dtype=np.float64)
    for uc, vc, rx, ry, sp in knots:
        du = ug - uc
        dv = vg - vc
        r = np.hypot(du / rx, dv / ry)
        ang = np.arctan2(dv / ry, du / rx)
        # Timber grain parts smoothly around the knot (`potential-flow dipole deflection`)!
        u_defl += np.sign(du + 1e-6) * (rx * 0.72) * np.exp(-(r ** 1.65))
        # Flattened pruned-branch stub plateau (`+2.75 mm` proud across solid core — ZERO hollow pit, ZERO soft blister!)
        stub_dome = 2.75 * org.smoothstep_np(1.16, 0.54, r) + 0.22 * np.exp(-((r / 0.50) ** 2))
        # 3 deep, crisp spiral/concentric chisel growth-ring grooves (`-1.14 mm` deep!) scored across the solid stub face!
        ring_env = org.smoothstep_np(1.06, 0.80, r) * org.smoothstep_np(0.08, 0.20, r)
        spiral_grooves = -1.14 * ((0.5 - 0.5 * np.cos(sp * 1.0 * ang + 11.8 * r)) ** 1.25) * ring_env
        # Crisp bark-collar moat around outer base of the limb stub (`r ~ 1.08`)
        collar_moat = -0.82 * np.exp(-(((r - 1.08) / 0.17) ** 2))
        z_knot += stub_dome + spiral_grooves + collar_moat
    return z_knot, u_defl


def worley_alveolar_sponge_moss_field(
    ug: np.ndarray,
    vg: np.ndarray,
    patches: list[tuple[float, float, float, float]],
    pore_pitch_mm: float = 2.5,
    amp_mm: float = 1.85,
    seed: int = 4977,
) -> np.ndarray:
    """
    Generates porous alveolar sponge-moss / lichen cushions (`Worley F1` cellular pits inside raised
    pillowed moss pads, strictly confined to `patches` inside the recessed forest-floor bays!).
    """
    rng = np.random.default_rng(seed)
    env = np.zeros_like(ug, dtype=np.float64)
    for uc, vc, rx, ry in patches:
        d = np.hypot((ug - uc) / rx, (vg - vc) / ry)
        n_edge = 0.18 * _hash_value_noise_2d(ug * 0.16, vg * 0.16, seed + 5)
        env = np.maximum(env, org.smoothstep_np(1.05, 0.45, d + n_edge))

    if np.max(env) <= 0.01:
        return env

    # Fast jittered cellular Worley pore field (`pore_pitch_mm` spacing!)
    n_pts = int(((ug.max() - ug.min()) * (vg.max() - vg.min())) / (pore_pitch_mm ** 2))
    px = rng.uniform(float(ug.min()), float(ug.max()), size=max(80, n_pts))
    py = rng.uniform(float(vg.min()), float(vg.max()), size=max(80, n_pts))
    from scipy.spatial import cKDTree
    tree = cKDTree(np.column_stack([px, py]))
    dists, _ = tree.query(np.column_stack([ug.ravel(), vg.ravel()]), k=2)
    f1 = dists[:, 0].reshape(ug.shape)
    f2 = dists[:, 1].reshape(ug.shape)
    # Raised cellular rim (`f2 - f1` small) surrounding deep alveolar moss pores (`f1` small)!
    alveoli = 0.85 * np.clip(f1 / (0.55 * pore_pitch_mm), 0.0, 1.15) ** 0.75 - 0.35 * np.exp(-((f2 - f1) / 0.45) ** 2)
    return env * (amp_mm * (0.55 + 0.65 * alveoli))


# ==============================================================================
# 3. TRIPARTITE `MW_49AL` SHIELD ENVELOPE & SHELL COMPILER
# ==============================================================================
def build_mw49_tripartite_hull_and_zones(
    ug: np.ndarray,
    vg: np.ndarray,
    du: float,
    dv: float,
    plank_inner_u: float = 28.5,
    bay_depth_mm: float = 3.9,
    plank_z_mm: float = 8.4,
    collar_z_mm: float = 9.2,
) -> dict[str, np.ndarray]:
    """
    Constructs the exact `MW_49AL` Tripartite Frame-and-Field Shield Envelope:
      - **Outer Width**: Sleek `|u| <= 46.5 mm` visible plank border + `8.5 mm` tucked rear side-rim strap flange
        (`Z = 22..168 mm`), keeping total X-span right at **`103.5 mm`** (`MW_49AL = 103.48 mm`!)
      - **Bottom Cuff (`v_bot(u)`)**: Shield-Pointed Inverted V-Chevron Finial (`Z = 0.0 mm` at dorsal centerline
        `|u| <= 5.8 mm` with a discreet flat `Z = 0` landing pad, sweeping diagonally up to `Z = 11.2 mm` along
        the root bundles, and stepping cleanly across the split-timber plank toes at `Z = 10.5 mm`!).
      - **Top Rim (`v_top(u)`)**: Horizontal Rolled Root/Bark Elbow Collar (`Z = 189.0 mm` across shoulders,
        arching gently to `Z = 196.5 mm` behind the central `Z = 186..213 mm` oak-leaf crown!).
    """
    abs_u = np.abs(ug)

    # Visible outer plank edge `u_vis(v)`: wraps a full ~184° horseshoe (`u = ±63.5..65.5 mm`) around the forearm
    # so `+65°/-65°` side planks have authentic ~30mm front-to-back depth & total Y-depth reaches ~74 mm (`MW_49AL = 74.8 mm`!)
    split_wobble = 0.85 * _hash_value_noise_2d(np.sign(ug) * 3.1, vg * 0.042, 4911)
    u_vis = 63.2 + 2.2 * org.smoothstep_np(18.0, 178.0, vg) + split_wobble
    # Tucked rear side-rim 1-inch strap-slot flange (`Z = 22..168 mm`, grows flush from rear plank edge into `+Y ~ +29 mm`!)
    strap_flange = 13.6 * org.smoothstep_np(18.0, 30.0, vg) * org.smoothstep_np(172.0, 158.0, vg)
    u_full = u_vis + strap_flange

    # Bottom Stepped Rectangular Plank Tails (`Z = 11.8 mm` for `|u| >= 29.5 mm`) + Crisp `7.5 mm` Open Leg-Notch (`|u| in [22..29]`)
    # + Sharp Shield-Pointed Inverted V-Chevron Finial (`Z = 0.0 mm` at dorsal centerline)!
    v_vpoint = 13.8 * org.smoothstep_np(4.0, 22.5, abs_u)
    v_notch = 7.6 * np.exp(-(((abs_u - 25.6) / 2.6) ** 2))  # Deep open vertical leg-notch separating plank tails from V-tip!
    v_plank_drop = -2.2 * org.smoothstep_np(28.0, 30.8, abs_u)  # Distinct vertical outer plank tails at Z ~ 11.6 mm!
    v_bot = np.clip(v_vpoint + v_notch + v_plank_drop, 0.0, 21.5)

    # Top Horizontally Straight / Gently Saddled Rolled Elbow Collar (`Z = 188.6 mm` on toadstool shoulders,
    # softened `-4.0 mm` at outer corners `|u| > 48`, dipping slightly to `Z = 186.0 mm` at center `u = 0`)
    shoulder_saddle = -2.6 * np.exp(-0.5 * ((ug / 14.0) ** 2)) - 4.0 * org.smoothstep_np(46.0, 72.0, abs_u)
    v_top = 188.8 + shoulder_saddle + 0.50 * _hash_value_noise_2d(ug * 0.07, np.zeros_like(vg), 4919)

    full_mask = (abs_u <= u_full) & (vg >= v_bot - 0.8) & (vg <= v_top) & (u_full > 0.5)
    # Discreet hidden flat Z=0 chin landing pad at the pointed V-tip (`|u| <= 6.8 mm, vg <= 2.2 mm`) -> rock-solid P2S bed anchor!
    chin_pad_mask = (abs_u <= 6.8) & (vg >= -1.0) & (vg <= 2.2)
    full_mask |= chin_pad_mask

    hull_sdf = v4f.mask_to_2d_sdf_mm(full_mask, du, dv, smooth_px=1.15)

    # TRIPARTITE ZONES (Continuous analytical smoothstep fields -> ZERO boolean-grid sawtooth stair-stepping!):
    u_plank_in = plank_inner_u + 1.5 * np.sin(0.024 * vg + 0.4)
    in_planks = full_mask & (abs_u >= u_plank_in) & (vg <= 183.5)
    v_collar_bot = 179.8 + 0.5 * shoulder_saddle
    in_top_collar = full_mask & (vg >= v_collar_bot)
    in_bot_cuff = full_mask & (vg <= v_bot + 11.5) & (abs_u < u_plank_in)
    u_sway = 2.0 * np.sin(0.038 * (vg - 24.0))
    w_spine = 6.8 + 5.2 * np.exp(-0.5 * ((vg - 20.0) / 17.0) ** 2) + 6.2 * org.smoothstep_np(148.0, 182.0, vg)
    in_center_spine = full_mask & (np.abs(ug - u_sway) <= w_spine)

    frame_mask = in_planks | in_top_collar | in_bot_cuff | in_center_spine
    recess_bay_mask = full_mask & (~frame_mask)
    frame_sdf = v4f.mask_to_2d_sdf_mm(frame_mask, du, dv, smooth_px=1.15)

    # Analytical C^2 Tripartite Relief Field `z_tri` (crisp beveled cliff into deep shadow bays, ZERO grid sawtooth!):
    w_planks_c2 = org.smoothstep_np(u_plank_in - 1.15, u_plank_in + 1.15, abs_u) * org.smoothstep_np(v_collar_bot + 1.2, v_collar_bot - 1.2, vg)
    w_collar_c2 = org.smoothstep_np(v_collar_bot - 1.2, v_collar_bot + 1.4, vg)
    w_cuff_c2 = org.smoothstep_np(v_bot + 12.2, v_bot + 8.5, vg) * (1.0 - w_planks_c2)
    w_spine_c2 = org.smoothstep_np(w_spine + 1.5, w_spine - 1.2, np.abs(ug - u_sway))
    w_frame = np.clip(np.maximum.reduce([w_planks_c2, w_collar_c2, w_cuff_c2, w_spine_c2]), 0.0, 1.0)

    s_col = np.clip((vg - v_collar_bot) / np.maximum(4.0, v_top - v_collar_bot), 0.0, 1.0)
    collar_roll = collar_z_mm + 2.35 * np.sin(math.pi * s_col)
    collar_crease = 1.45 * np.exp(-(((vg - v_collar_bot) / 1.25) ** 2)) * org.smoothstep_np(u_plank_in - 2.5, u_plank_in + 1.0, abs_u)

    z_fg = plank_z_mm * (1.0 - w_collar_c2) + collar_roll * w_collar_c2 - collar_crease
    # Tuck outer side-cheek wall smoothly (`|u| >= 45 mm`) so 90° cheek horizon lands right at ~104 mm X-width (`MW_49AL = 103.5 mm`!)
    cheek_tuck = org.smoothstep_np(44.0, 62.0, abs_u)
    z_fg = z_fg * (1.0 - 0.30 * cheek_tuck)
    # Taper rear strap flange smoothly to `5.5 mm` past `u_vis` so strap slots have clean uniform `5.5 mm` bar walls
    rear_t = org.smoothstep_np(u_vis - 2.0, u_vis + 4.5, abs_u)
    z_fg = z_fg * (1.0 - rear_t) + 5.55 * rear_t

    z_tri = bay_depth_mm * (1.0 - w_frame) + z_fg * w_frame
    return {
        "full_mask": full_mask,
        "chin_pad_mask": chin_pad_mask,
        "hull_sdf": hull_sdf,
        "in_planks": in_planks,
        "in_top_collar": in_top_collar,
        "in_bot_cuff": in_bot_cuff,
        "in_center_spine": in_center_spine,
        "recess_bay_mask": recess_bay_mask,
        "frame_sdf": frame_sdf,
        "u_plank_in": u_plank_in,
        "v_collar_bot": v_collar_bot,
        "v_bot": v_bot,
        "v_top": v_top,
        "u_vis": u_vis,
        "z_tri": z_tri,
    }


# ==============================================================================
# 4. HERO CENTRAL CORD-LASHED BRAIDED Y-TRUNK & DIAGONAL WRIST ROOTS
# ==============================================================================
def build_cord_lashed_braided_y_trunk(
    carrier: MW49DruidCarrier,
    lashing_z_levels: tuple[float, ...] = (56.0, 106.0, 146.0),
    pinch_under_rope_mm: float = 0.75,
    with_diagonal_wrist_roots: bool = True,
    trunk_bark_profile: str = "gnarled_bark",
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    Builds `MW_49AL`'s central living heartwood spine:
      - `5` sinuous striated woody cords (`r = 3.2..4.6 mm`) flaring from the lower V-cuff (`Z = 18 mm`),
        weaving tightly together up the centerline (`physically indented -0.75 mm under every rope lashing!`),
        and bifurcating at `Z = 148..188 mm` into an asymmetric Y-canopy merging into the rolled elbow collar!
      - `3` horizontal multi-wrap (`4` turns each + diagonal cross-cinch!) 3-strand twisted twine lashings!
      - Diagonal lower root bundles sweeping from left/right plank toes (`u = ±33, Z = 22`) down to the `Z = 6` V-tip!
    Returns `(m_trunks_and_roots, m_rope_lashings)`.
    """
    trunk_parts: list[mf.Manifold] = []

    # 5 Continuous Root-to-Sweeping-S-Bough Intertwining Heartwood Cords (ZERO stiff upper truss struts!)
    cord_specs = [
        # Cord 1 (Hero Left Sweeping S-Bough): diagonal V-cuff root -> braided waist -> wide outward S-curve into left collar!
        ([( 25.5, 14.5, 9.0), ( 11.0,  9.2, 10.0), (  3.4, 28.0, 11.4), (  4.4, 56.0, 12.2), ( -4.2,  82.0, 13.6), ( -3.6, 106.0, 12.8), (  2.8, 126.0, 13.8), ( -4.6, 146.0, 13.0), (-15.5, 160.0, 13.6), (-22.0, 173.5, 12.8), (-34.5, 185.8, 11.2)], 3.9, 2.8),
        # Cord 2 (Hero Right Sweeping S-Bough): diagonal V-cuff root -> counter-S waist -> wide outward S-curve into right collar!
        ([(-25.5, 14.5, 9.0), (-11.0,  9.2, 10.0), ( -3.5, 28.0, 11.2), ( -4.5, 56.0, 12.0), (  4.3,  82.0, 13.5), (  3.8, 106.0, 12.9), ( -2.6, 126.0, 13.7), (  4.8, 146.0, 13.0), ( 15.0, 159.5, 13.6), ( 21.5, 173.0, 12.8), ( 33.8, 185.8, 11.2)], 3.8, 2.7),
        # Cord 3 (Central Dorsal Crest Strand): V-point root -> proud braided central spine -> S-curved inner-left crown bough!
        ([( -3.6,  8.5, 9.6), ( -5.6, 32.0, 12.2), (  0.6, 56.0, 13.0), (  3.0, 81.0, 14.2), ( -0.7, 106.0, 13.5), ( -3.4, 126.0, 14.3), (  0.5, 146.0, 13.4), ( -8.8, 162.0, 13.6), (-12.5, 176.5, 12.8), (-19.5, 186.2, 11.4)], 4.2, 2.6),
        # Cord 4 (Inner-Right Weave): V-point right root -> under/over braid -> S-curved inner-right crown bough!
        ([(  3.6,  8.5, 9.4), (  5.5, 32.0, 11.8), ( -2.1, 56.0, 11.8), ( -1.9, 82.0, 13.0), (  2.1, 106.0, 12.4), (  4.2, 127.0, 13.2), (  2.4, 146.0, 12.6), (  9.2, 162.5, 13.2), ( 13.0, 176.0, 12.5), ( 20.0, 186.2, 11.3)], 3.6, 2.5),
        # Cord 5 (Heartwood Tendon): center V-root -> deep braid -> central crown rosette knot!
        ([(  0.0,  7.5, 9.2), (  0.3, 34.0, 11.6), (  2.1, 56.0, 11.5), ( -0.5, 82.0, 12.6), ( -2.2, 106.0, 12.0), (  0.6, 126.0, 12.9), ( -1.4, 146.0, 12.2), (  1.4, 166.0, 13.2), (  0.0, 185.0, 12.0)], 3.4, 2.6),
    ]

    for wpts, r0, r1_end in cord_specs:
        uvz = sample_c2(wpts, n=160)
        s = np.linspace(0.0, 1.0, 160)
        rads = r1_end + (r0 - r1_end) * ((1.0 - s) ** 0.72)
        if pinch_under_rope_mm > 0.01 and len(lashing_z_levels) > 0:
            for zl in lashing_z_levels:
                pinch = np.exp(-0.5 * (((uvz[:, 1] - zl) / 5.4) ** 2))
                rads = rads - 0.65 * pinch_under_rope_mm * pinch
                uvz[:, 2] = uvz[:, 2] - 1.15 * pinch_under_rope_mm * pinch
        xyz = carrier.eval_xyz(uvz[:, 0], uvz[:, 1], uvz[:, 2])
        mc, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=32, profile=trunk_bark_profile, twist_turns=0.75)
        trunk_parts.append(mc)

    # Organic secondary S-curved upper Y-bough twigs branching gracefully into the upper bay corners!
    for sgn in (-1.0, +1.0):
        tw_wpts = [
            (sgn * 13.5, 158.5, 13.0),
            (sgn * 20.5, 166.0, 11.4),
            (sgn * 25.5, 173.5,  9.2),
            (sgn * 28.5, 180.5,  7.8),
        ]
        tuvz = sample_c2(tw_wpts, n=42)
        mtw, *_ = v4f.sweep_3d_organic_frenet_tube(
            carrier.eval_xyz(tuvz[:, 0], tuvz[:, 1], tuvz[:, 2]),
            np.linspace(2.4, 1.05, 42),
            n_ring=20,
            profile=trunk_bark_profile,
            twist_turns=0.45,
        )
        trunk_parts.append(mtw)

    if with_diagonal_wrist_roots:
        # Interlocking Diagonal Root Strands framing the bottom Shield-Pointed V-Chevron Wrist Cuff (`MW_49AL` signature!)
        for sgn in (-1.0, +1.0):
            for dr_v, r_rt, z_rt in [(0.5, 3.2, 9.6), (4.4, 2.5, 9.1)]:
                rwpts = [
                    (sgn * 29.5, 15.5 + dr_v, 8.6),
                    (sgn * 20.0, 12.2 + 0.7 * dr_v, z_rt),
                    (sgn * 10.5,  8.2 + 0.5 * dr_v, z_rt + 0.5),
                    (sgn *  2.2,  5.5 + 0.4 * dr_v, 9.0),
                ]
                ruvz = sample_c2(rwpts, n=56)
                rxyz = carrier.eval_xyz(ruvz[:, 0], ruvz[:, 1], ruvz[:, 2])
                mr, *_ = v4f.sweep_3d_organic_frenet_tube(rxyz, np.linspace(r_rt, r_rt * 0.72, 56), n_ring=22, profile=trunk_bark_profile, twist_turns=0.45)
                trunk_parts.append(mr)

        # Horizontal Rolled Root Strands reinforcing the leveled top `Z = 185..188 mm` Elbow Shoulder Collar!
        for dv_c, r_col in [(-2.2, 2.8), (+1.4, 2.5)]:
            us_col = np.linspace(-46.0, 46.0, 108)
            vs_col = 185.8 + dv_c - 1.8 * np.exp(-0.5 * ((us_col / 14.0) ** 2)) + 0.55 * np.sin(0.20 * us_col)
            zs_col = np.full(108, 10.6)
            cxyz = carrier.eval_xyz(us_col, vs_col, zs_col)
            mcol, *_ = v4f.sweep_3d_organic_frenet_tube(cxyz, np.full(108, r_col), n_ring=24, profile=trunk_bark_profile, twist_turns=0.85)
            trunk_parts.append(mcol)

    # 3 Bold, Proud (`~3.0 mm` cord dia!) Multi-Wrap Braided Rope Lashings with subtle ±3.5° artisanal organic tilt!
    rope_parts: list[mf.Manifold] = []
    tilt_slopes = (+0.062, -0.052, +0.045)
    for idx_l, zl in enumerate(lashing_z_levels):
        tsl = tilt_slopes[idx_l % len(tilt_slopes)]
        for k_w, dz_w in enumerate((-3.45, -1.15, +1.15, +3.45)):
            ths = np.linspace(-0.94 * math.pi, 0.94 * math.pi, 54)
            u_rp = 10.6 * np.sin(ths)
            v_rp = zl + dz_w + tsl * u_rp + 0.45 * (ths / math.pi) + 0.16 * np.sin(3.0 * ths + k_w)
            z_rp = 5.0 + 10.1 * (np.maximum(0.0, np.cos(0.48 * ths)) ** 0.60)
            pxyz = carrier.eval_xyz(u_rp, v_rp, z_rp)
            mrp, *_ = v4f.sweep_3d_organic_frenet_tube(pxyz, np.full(54, 1.50), n_ring=18, profile="twisted_rope", twist_turns=5.5)
            rope_parts.append(mrp)
        ths_x = np.linspace(-0.50 * math.pi, 0.50 * math.pi, 32)
        ux = 8.6 * np.sin(ths_x)
        vx = zl + 3.9 * np.sin(ths_x) + tsl * ux
        zx = 11.4 + 4.5 * np.cos(ths_x)
        mx, *_ = v4f.sweep_3d_organic_frenet_tube(carrier.eval_xyz(ux, vx, zx), np.full(32, 1.34), n_ring=16, profile="twisted_rope", twist_turns=3.8)
        rope_parts.append(mx)

    m_rope = cp.batch_add(rope_parts) if rope_parts else mf.Manifold()
    return cp.batch_add(trunk_parts), m_rope


# ==============================================================================
# 5. TRUE WOODLAND *MYCENA* RIM TOADSTOOLS (100% HIDDEN UNDERSIDE RADIAL GILLS!)
# ==============================================================================
def build_true_mycena_woodland_toadstool(
    carrier: MW49DruidCarrier,
    u_base: float,
    v_base: float,
    z_base: float,
    cap_diam_mm: float = 14.2,
    cap_height_mm: float = 8.6,
    stipe_height_mm: float = 16.5,
    stipe_diam_mm: float = 3.3,
    lean_u_mm: float = 1.8,
    lean_forward_mm: float = 3.2,
    tilt_u_deg: float = 8.0,
    tilt_fwd_deg: float = 12.0,
    n_gills: int = 24,
    seed: int = 490,
) -> mf.Manifold:
    """
    100% DETERMINISTIC CLOSED-FORM WATERTIGHT `48`-AZIMUTH *MYCENA* WOODLAND TOADSTOOL
    (Mathematically immune to `level_set` thin-shell dropout -> ZERO decapitated headless stipes!):
      1. **Outer Campanulate Umbo Dome + Vaulted Recessed Sub-Cap Ceiling**:
         Built directly from a closed `26`-meridian profile lofted around `48` organically wavy azimuths
         (`>= 1.65 mm` guaranteed shell thickness everywhere, smooth bell dome outside, deep vaulted cavity underneath!).
      2. **`24` Explicit Lofted Radial Gill Lamellae**:
         Crisp `0.52 mm` radial gill blades converging inside the recessed sub-cap ceiling (`100%` tucked UNDERNEATH
         the overhanging cap margin — ZERO outer-fluted artichoke bells!).
      3. **Sturdy Curved Woodland Stipe (`3.0–3.8 mm` dia)**:
         Flared mycelial bark foot (`+38%` at base) curving up and burying `3.8 mm` deep into the solid umbo core!
    """
    rc = 0.5 * cap_diam_mm
    hc = cap_height_mm
    rs = 0.5 * stipe_diam_mm
    rng = np.random.default_rng(seed)
    ph1 = float(rng.uniform(0.0, 6.28))
    ph2 = float(rng.uniform(0.0, 6.28))

    n_az = 48
    angs = np.linspace(0.0, 2.0 * math.pi, n_az, endpoint=False)
    # Subtle ±5% organic woodland cap margin wave (ZERO vertical fluting!)
    rim_mod = 1.0 + 0.050 * np.sin(3.0 * angs + ph1) + 0.028 * np.cos(5.0 * angs + ph2)
    lip_z_mod = -0.45 * np.sin(3.0 * angs + ph1)

    def _outer_z(rn: float) -> float:
        umbo = 0.17 * hc * math.exp(-((rn / 0.35) ** 2))
        return hc * (max(0.0, 1.0 - (rn ** 1.85)) ** 0.66) + umbo

    def _ceil_z(rn: float) -> float:
        # Recessed sub-cap vault (`strictly >= 1.6 mm` below `_outer_z` everywhere!)
        vh = max(1.0, 0.52 * hc) * (max(0.0, 1.0 - (rn / 0.88) ** 1.85) ** 0.78)
        return min(_outer_z(rn) - 1.60, 0.55 + vh)

    # Closed meridian profile traced from outer apex (`rn -> 0`) -> rolled cap margin (`rn = 1`) -> recessed sub-cap ceiling (`rn -> 0`)!
    outer_rns = np.linspace(0.015, 1.00, 14)
    inner_rns = np.linspace(0.94, 0.015, 11)
    cap_rings: list[np.ndarray] = []
    for rn in outer_rns:
        rr = rc * rn * rim_mod
        zz = _outer_z(float(rn)) + (rn ** 2) * lip_z_mod
        cap_rings.append(np.column_stack([rr * np.cos(angs), rr * np.sin(angs), zz]))
    # Rolled thin rounded cap margin lip (`rn = 0.985`, `z = -0.35`)
    rr_lip = rc * 0.985 * rim_mod
    cap_rings.append(np.column_stack([rr_lip * np.cos(angs), rr_lip * np.sin(angs), -0.35 + lip_z_mod]))
    for rn in inner_rns:
        rr = rc * rn * rim_mod
        zz = _ceil_z(float(rn)) + (rn ** 2) * lip_z_mod
        cap_rings.append(np.column_stack([rr * np.cos(angs), rr * np.sin(angs), zz]))

    m_dome = cp.build_lofted_solid(cap_rings, cap_ends=True, name="mycena_dome")

    # 24 Explicit Crisp Radial Gill Blades tucked strictly underneath the recessed sub-cap ceiling (`rn in [0.16..0.91]`)!
    gill_parts = [m_dome]
    n_g = max(16, int(n_gills))
    for kg in range(n_g):
        ga = 2.0 * math.pi * kg / n_g
        rm_g = 1.0 + 0.050 * math.sin(3.0 * ga + ph1) + 0.028 * np.cos(5.0 * ga + ph2)
        lz_g = -0.45 * math.sin(3.0 * ga + ph1)
        ca, sa = math.cos(ga), math.sin(ga)
        nx, ny = -sa, ca
        g_rings = []
        for rn_g in (0.16, 0.34, 0.54, 0.74, 0.90):
            rg = rc * rn_g * rm_g
            z_top_g = _ceil_z(rn_g) + (rn_g ** 2) * lz_g + 0.45  # Embedded 0.45mm up into sub-cap ceiling!
            drop_env = math.sin(math.pi * ((rn_g - 0.14) / 0.79)) ** 0.65
            z_bot_g = max(-0.15 + (rn_g ** 2) * lz_g, _ceil_z(rn_g) + (rn_g ** 2) * lz_g - (0.34 * hc) * drop_env)
            hw_g = 0.27 * (1.0 - 0.25 * abs(rn_g - 0.55))
            # 4-corner smooth gill cross-section at radius `rg`
            g_rings.append(np.array([
                [rg * ca - hw_g * nx, rg * sa - hw_g * ny, z_top_g],
                [rg * ca + hw_g * nx, rg * sa + hw_g * ny, z_top_g],
                [rg * ca + 0.65 * hw_g * nx, rg * sa + 0.65 * hw_g * ny, z_bot_g],
                [rg * ca - 0.65 * hw_g * nx, rg * sa - 0.65 * hw_g * ny, z_bot_g],
            ], dtype=np.float64))
        gill_parts.append(cp.build_lofted_solid(g_rings, cap_ends=True, name="mycena_gill"))

    m_cap = cp.batch_add(gill_parts)

    # Orient cap in 3D world space perched atop the sturdy curved stipe (with 3.8 mm deep umbo anchor)!
    p0 = carrier.eval_xyz(np.array([u_base]), np.array([v_base]), np.array([z_base - 2.0]))[0]
    p_top = carrier.eval_xyz(
        np.array([u_base + lean_u_mm]),
        np.array([v_base + stipe_height_mm]),
        np.array([z_base + lean_forward_mm]),
    )[0]
    # Compute tilted cap up-vector so stipe plugs straight into the tilted umbo center!
    rx_r, ry_r = math.radians(tilt_fwd_deg), math.radians(tilt_u_deg)
    cap_up = np.array([math.sin(ry_r), -math.sin(rx_r) * math.cos(ry_r), math.cos(rx_r) * math.cos(ry_r)], dtype=np.float64)
    p_anchor = p_top + (0.52 * hc) * cap_up
    p_mid1 = 0.66 * p0 + 0.34 * p_top + np.array([0.3 * lean_u_mm, -1.2, 0.0])
    p_mid2 = 0.30 * p0 + 0.70 * p_top + np.array([0.7 * lean_u_mm, -1.8, 0.0])
    stipe_xyz = sample_c2([tuple(p0), tuple(p_mid1), tuple(p_mid2), tuple(p_anchor)], n=40)
    s_st = np.linspace(0.0, 1.0, 40)
    # Flared mycelial bark foot (`+38%` at `s=0`) tapering gracefully into the sub-cap apex!
    st_rads = rs * (1.38 * np.exp(-((s_st / 0.22) ** 2)) + (1.0 - 0.14 * s_st) * (1.0 - 0.62 * np.exp(-((s_st / 0.22) ** 2))))
    m_stipe, *_ = v4f.sweep_3d_organic_frenet_tube(stipe_xyz, st_rads, n_ring=22, profile="round")

    m_cap_world = m_cap.rotate([tilt_fwd_deg, tilt_u_deg, 0.0]).translate([float(p_top[0]), float(p_top[1]), float(p_top[2])])
    return m_cap_world + m_stipe


# ==============================================================================
# 6. 4 SILKY ANALYTICAL `level_set` + TAUBIN BOTANICAL FOLIAGE SPECIES
#    (ZERO Origami Diamond Creases, ZERO Sharp Vein Sticks!)
# ==============================================================================
_OAK_LEAF_CACHE: dict[tuple, mf.Manifold] = {}
_LAUREL_LEAF_CACHE: dict[tuple, mf.Manifold] = {}


def build_smooth_lobed_white_oak_leaf(
    length_mm: float = 25.0,
    max_half_w: float = 8.8,
    n_lobe_pairs: float = 3.0,
    lobe_depth: float = 0.36,
    cup_mm: float = 1.15,
    arch_forward_mm: float = 3.2,
    asym_bend_mm: float = 1.1,
    thk_mm: float = 1.55,
) -> mf.Manifold:
    """
    ZBRUSH-SMOOTH ANALYTICAL `level_set` ROUNDED-LOBE WHITE-OAK LEAF (`0.34 mm` BCC Marching Tetrahedra + Taubin):
      - Smooth rounded white-oak silhouette (`3` lateral rounded lobe pairs + rounded apical lobe + smooth U-sinuses!)
      - Integral Gaussian dorsal midrib + 3 pairs of gently curved lateral lobe veins blended smoothly into the
        lamina (`0` diagonal lofted-quad origami creases, `0` spiky external stick tubes!).
    """
    key = (round(length_mm, 1), round(max_half_w, 1), round(n_lobe_pairs, 1), round(arch_forward_mm, 1), round(asym_bend_mm, 1))
    if key in _OAK_LEAF_CACHE:
        return _OAK_LEAF_CACHE[key]

    L = length_mm
    W = max_half_w

    def oak_sdf(x: float, y: float, z: float) -> float:
        if y < -4.8 or y > L + 1.4 or abs(x) > W + 2.6 or z < -3.6 or z > arch_forward_mm + cup_mm + 3.6:
            return -6.0
        if y < 0.2:
            # Smooth diving woody petiole stem (`y in [-4.5 .. +0.5]`)
            sp = max(0.0, min(1.0, (y + 4.5) / 5.0))
            zc_p = -2.4 * (1.0 - sp)
            r_pet = 0.85 + 0.45 * (1.0 - sp)
            d_pet = r_pet - math.hypot(x, z - zc_p)
            if y < -0.2:
                return d_pet
        else:
            d_pet = -6.0

        s = max(0.001, min(1.02, y / L))
        sc = min(1.0, s)
        xc = asym_bend_mm * math.sin(math.pi * sc)
        dx = x - xc
        adx = abs(dx)

        # Smooth obovate white-oak envelope with soft rounded lobes & rounded U-sinuses!
        obovate = (math.sin(math.pi * (sc ** 0.78)) ** 0.72) * (0.80 + 0.30 * sc)
        lobe_phase = 2.0 * math.pi * n_lobe_pairs * (sc ** 0.90)
        lobe_wave = 0.5 - 0.5 * math.cos(lobe_phase)
        hw = max(0.45, W * obovate * ((1.0 - lobe_depth) + lobe_depth * lobe_wave))

        d_2d = min(hw - adx, L - y, y + 0.6)
        if d_2d < -1.6:
            return max(d_pet, d_2d)

        tau = min(1.15, adx / max(0.6, hw))
        # Controlled graceful forward arch (compact -Y profile!) + soft U-cupping
        zc = arch_forward_mm * math.sin(0.5 * math.pi * sc) + cup_mm * (tau ** 2) * math.sin(math.pi * sc)
        # Integral smooth rounded midrib + 3 pairs of curved lateral veins flowing into each lobe peak!
        midrib = 0.68 * math.exp(-((adx / 1.15) ** 2)) * (1.0 - 0.55 * (sc ** 2))
        vein_s = sc - 0.11 * (tau ** 1.25)
        v_wave = max(0.0, math.sin(2.0 * math.pi * n_lobe_pairs * (max(0.0, vein_s) ** 0.90) - 0.35))
        lat_vein = 0.34 * (v_wave ** 6.0) * org.smoothstep(0.08, 0.25, tau) * org.smoothstep(0.95, 0.72, tau)

        half_t = 0.5 * max(0.48, thk_mm * (1.0 - 0.42 * sc)) * (max(0.12, 1.0 - 0.72 * (tau ** 2)) ** 0.45)
        z_top = zc + half_t + midrib + lat_vein
        z_bot = zc - half_t + 0.25 * midrib
        d_z = min(z_top - z, z - z_bot)
        d_blade = org.smin(d_2d, d_z, 0.35)
        return max(d_pet, d_blade)

    m_raw = mf.Manifold.level_set(
        oak_sdf,
        [-W - 2.4, -4.6, -3.4, W + 2.4, L + 1.2, arch_forward_mm + cup_mm + 3.4],
        0.35,
    )
    res = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=22000)
    _OAK_LEAF_CACHE[key] = res
    return res


def build_pointed_laurel_finial_leaf(
    length_mm: float = 27.0,
    max_half_w: float = 7.2,
    cup_mm: float = 0.95,
    arch_out_mm: float = 2.6,
    thk_mm: float = 1.55,
) -> mf.Manifold:
    """
    ZBRUSH-SMOOTH ANALYTICAL `level_set` POINTED LAUREL / BEECH SPEAR-LEAF (`0.33 mm` + Taubin):
    Points downward (`-Y_local`) with a crisp raised central midrib keel, subtle herringbone lateral veins,
    and clean beveled spear edges (`1.3x` fuller scale for `MW_49AL`'s bottom V-tip cascade!).
    """
    key = (round(length_mm, 1), round(max_half_w, 1), round(arch_out_mm, 1))
    if key in _LAUREL_LEAF_CACHE:
        return _LAUREL_LEAF_CACHE[key]

    L = length_mm
    W = max_half_w

    def laurel_sdf(x: float, y: float, z: float) -> float:
        # Leaf grows downward from `y = +2.0` (petiole anchor) to `y = -L` (sharp V-spear apex!)
        if y > 2.6 or y < -L - 1.2 or abs(x) > W + 1.8 or z < -2.6 or z > arch_out_mm + 3.2:
            return -6.0
        s = max(0.0, min(1.02, -y / L))
        sc = min(1.0, s)
        adx = abs(x)
        env = (math.sin(math.pi * (sc ** 0.68)) ** 0.82) * (1.0 - 0.14 * sc)
        hw = max(0.32, W * env)
        d_2d = min(hw - adx, y + L, 2.2 - y)
        if d_2d < -1.5:
            return d_2d

        tau = min(1.15, adx / max(0.5, hw))
        zc = arch_out_mm * math.sin(math.pi * (sc ** 0.82)) * (1.0 - 0.30 * sc) - cup_mm * (tau ** 2) * math.sin(math.pi * sc)
        midrib = 0.76 * math.exp(-((adx / 1.05) ** 2)) * (1.0 - 0.45 * (sc ** 2))
        vein_wave = max(0.0, math.sin(2.0 * math.pi * 4.0 * max(0.0, sc - 0.12 * tau)))
        lat_vein = 0.28 * (vein_wave ** 6.0) * org.smoothstep(0.10, 0.28, tau) * org.smoothstep(0.95, 0.75, tau)
        half_t = 0.5 * max(0.48, thk_mm * (1.0 - 0.42 * sc)) * (max(0.10, 1.0 - 0.78 * (tau ** 2)) ** 0.48)
        d_z = min((zc + half_t + midrib + lat_vein) - z, z - (zc - half_t + 0.2 * midrib))
        return org.smin(d_2d, d_z, 0.32)

    m_raw = mf.Manifold.level_set(laurel_sdf, [-W - 1.6, -L - 1.0, -2.4, W + 1.6, 2.4, arch_out_mm + 3.0], 0.33)
    res = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=18000)
    _LAUREL_LEAF_CACHE[key] = res
    return res


def build_pinnate_woodland_fern_frond(
    carrier: MW49DruidCarrier,
    u_base: float,
    v_base: float,
    z_base: float,
    length_mm: float = 34.0,
    max_pinna_len: float = 9.5,
    curve_u_mm: float = -10.0,
    n_pairs: int = 8,
) -> mf.Manifold:
    """
    True Multi-Leaflet Pinnate Woodland Fern Frond (`curved central rachis + 2 * n_pairs` alternating
    curved spear-pinnae leaflets!) peeking organically out of the recessed bays behind the Y-fork!
    """
    s_r = np.linspace(0.0, 1.0, 40)
    u_r = u_base + curve_u_mm * (s_r ** 1.35)
    v_r = v_base + length_mm * s_r
    z_r = z_base + 1.8 * np.sin(math.pi * s_r)
    rachis_xyz = carrier.eval_xyz(u_r, v_r, z_r)
    m_rachis, *_ = v4f.sweep_3d_organic_frenet_tube(rachis_xyz, np.linspace(1.15, 0.36, 40), n_ring=12)

    parts = [m_rachis]
    n_ring = 16
    phis = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
    tau, side = np.cos(phis), np.sin(phis)

    for kp in range(n_pairs):
        for sgn in (-1.0, +1.0):
            sf = 0.14 + 0.78 * ((kp + (0.35 if sgn > 0 else 0.0)) / n_pairs)
            if sf >= 0.95:
                continue
            p_len = max_pinna_len * (math.sin(math.pi * (sf ** 0.75)) ** 0.75)
            if p_len < 2.5:
                continue
            u0 = u_base + curve_u_mm * (sf ** 1.35)
            v0 = v_base + length_mm * sf
            z0 = z_base + 1.8 * math.sin(math.pi * sf)
            # Sweeps outward & upward at 48 deg from the rachis!
            p_rings = []
            for j in range(10):
                sp = j / 9.0
                up = u0 + sgn * p_len * sp * 0.85
                vp = v0 + p_len * sp * 0.62 + 0.9 * math.sin(math.pi * sp)
                zp = z0 + 0.85 * math.sin(math.pi * sp)
                hw_p = max(0.22, 1.55 * (p_len / max_pinna_len) * math.sin(math.pi * (sp ** 0.7)))
                th_p = max(0.32, 0.85 * (1.0 - 0.5 * sp))
                c_pt = carrier.eval_xyz(np.array([up]), np.array([vp]), np.array([zp]))[0]
                _, tu_p, tv_p, n_p = carrier.eval_frame(np.array([up]), np.array([vp]))
                # Orient leaflet width perpendicular to pinna axis on the carrier surface
                ax_w = (-0.55 * sgn * tu_p[0] + 0.83 * tv_p[0])
                ax_w /= max(float(np.linalg.norm(ax_w)), 1e-9)
                ring_xyz = (
                    c_pt[None, :]
                    + (hw_p * tau)[:, None] * ax_w[None, :]
                    + (0.5 * th_p * side)[:, None] * n_p[0][None, :]
                )
                p_rings.append(ring_xyz)
            parts.append(cp.build_lofted_solid(p_rings, cap_ends=True, name="fern_pinna"))

    return cp.batch_add(parts)


def build_creeping_ivy_vine_with_teardrop_leaves(
    carrier: MW49DruidCarrier,
    waypoints_uvz: list[tuple[float, float, float]],
    r_start: float = 1.65,
    r_end: float = 0.65,
    leaf_stations: list[tuple[float, float, float]] | None = None,
) -> mf.Manifold:
    """
    Secondary `1.3–3.2 mm` creeping woodland vine weaving *under* the trunk and *across/over* the recessed
    forest bays & collars, sprouting small **`4.5–6.8 mm` pointed cordate/teardrop ivy leaves**!
    `leaf_stations`: list of `(s_frac, side_sgn, leaf_len_mm)`.
    """
    uvz = sample_c2(waypoints_uvz, n=76)
    xyz = carrier.eval_xyz(uvz[:, 0], uvz[:, 1], uvz[:, 2])
    s = np.linspace(0.0, 1.0, 76)
    rads = r_end + (r_start - r_end) * ((1.0 - s) ** 0.72)
    m_vine, *_ = v4f.sweep_3d_organic_frenet_tube(xyz, rads, n_ring=16, profile="round")
    parts = [m_vine]

    if leaf_stations:
        n_ring = 18
        phis = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
        tau, side = np.cos(phis), np.sin(phis)
        for sf, sgn, llen in leaf_stations:
            idx = min(74, max(1, int(round(sf * 75))))
            u0, v0, z0 = float(uvz[idx, 0]), float(uvz[idx, 1]), float(uvz[idx, 2])
            du_t = float(uvz[min(75, idx + 1), 0] - uvz[max(0, idx - 1), 0])
            dv_t = float(uvz[min(75, idx + 1), 1] - uvz[max(0, idx - 1), 1])
            ang_v = math.atan2(du_t, dv_t) + sgn * 0.72
            dx_u, dy_v = math.sin(ang_v), math.cos(ang_v)
            nx_u, ny_v = dy_v, -dx_u

            # Mini petiole twig
            p_twig = carrier.eval_xyz(
                np.array([u0, u0 + 1.8 * dx_u]),
                np.array([v0, v0 + 1.8 * dy_v]),
                np.array([z0, z0 + 0.45]),
            )
            p_mid = 0.5 * (p_twig[0] + p_twig[1])
            mtw, *_ = v4f.sweep_3d_organic_frenet_tube(np.vstack([p_twig[0], p_mid, p_twig[1]]), np.array([0.65, 0.55, 0.45]), n_ring=10)
            parts.append(mtw)

            # Flat, veined cordate-pointed woodland ivy leaf (`7.5-11.0 mm` long with raised dorsal midrib!)
            l_rings = []
            for j in range(16):
                sl = j / 15.0
                ul = u0 + (1.8 + sl * llen) * dx_u
                vl = v0 + (1.8 + sl * llen) * dy_v
                zl = z0 + 0.55 + 0.95 * math.sin(math.pi * sl)
                hw_l = max(0.22, 0.48 * llen * ((1.0 - sl) ** 0.72) * (sl ** 0.34) * 1.90)
                th_l = max(0.42, 0.95 * (1.0 - 0.42 * sl))
                keel_l = 0.52 * th_l * np.exp(-(((tau * hw_l) / 0.85) ** 2))
                us_r = ul + hw_l * tau * nx_u
                vs_r = vl + hw_l * tau * ny_v
                zs_r = zl - 0.32 * (tau ** 2) + side * (0.5 * th_l * (np.maximum(0.05, 1.0 - tau * tau) ** 0.48) + np.where(side > 0, keel_l, 0.2 * keel_l))
                l_rings.append(carrier.eval_xyz(us_r, vs_r, zs_r))
            parts.append(cp.build_lofted_solid(l_rings, cap_ends=True, name="mini_ivy_leaf"))

    return cp.batch_add(parts)


# ==============================================================================
# 7. SMOOTH INNER FOREARM BORE, `1-INCH` SIDE-RIM STRAP SLOTS & 6-GATE AUDITOR
# ==============================================================================
def load_mw49_positioned_forearm(carrier: MW49DruidCarrier, save_stl: Path | None = None) -> mf.Manifold:
    man_stl = REPO_ROOT / "assets" / "mannequins" / "Adult_Male_5ft9_195lb_Forearm_Right_mm.stl"
    tm_arm = trimesh.load_mesh(man_stl)
    va = np.asarray(tm_arm.vertices, dtype=np.float64).copy()

    us_s = np.linspace(-42.0, 42.0, 35)
    vs_s = np.linspace(16.0, 184.0, 35)
    ug_s, vg_s = np.meshgrid(us_s, vs_s, indexing="ij")
    vb = carrier.eval_xyz(ug_s.ravel(), vg_s.ravel(), np.zeros(ug_s.size))

    zs_f, ys_f = [], []
    for zc in np.linspace(28.0, 162.0, 14):
        sb = vb[(np.abs(vb[:, 2] - zc) < 4.5) & (np.abs(vb[:, 0]) < 8.0)]
        if len(sb) > 3:
            zs_f.append(zc)
            ys_f.append(float(np.percentile(sb[:, 1], 95)))
    slope, _ = np.polyfit(zs_f, ys_f, 1)
    tilt = math.atan(slope)
    ct, st = math.cos(tilt), math.sin(tilt)
    va_rot = va.copy()
    dy = va[:, 1]
    dz = va[:, 2] - 35.0
    va_rot[:, 1] = dy * ct + dz * st
    va_rot[:, 2] = -dy * st + dz * ct + 35.0

    y_shift = -1e9
    for zc in np.linspace(14.0, 182.0, 30):
        for xc in (-28.0, -14.0, 0.0, 14.0, 28.0):
            sa = va_rot[(np.abs(va_rot[:, 2] - zc) < 4.5) & (np.abs(va_rot[:, 0] - xc) < 8.0)]
            sb = vb[(np.abs(vb[:, 2] - zc) < 4.5) & (np.abs(vb[:, 0] - xc) < 8.0)]
            if len(sa) > 3 and len(sb) > 3:
                y_shift = max(y_shift, float(np.percentile(sb[:, 1], 98)) + 2.2 - float(np.percentile(sa[:, 1], 2)))
    va_rot[:, 1] += y_shift

    tm_fit = trimesh.Trimesh(vertices=va_rot, faces=tm_arm.faces, process=True)
    if save_stl is not None:
        save_stl.parent.mkdir(parents=True, exist_ok=True)
        tm_fit.export(save_stl)
    return tm_to_manifold(tm_fit, fix_orient=True)


_BORE_CACHE: dict[tuple[float, float], mf.Manifold] = {}
_GUARD_CACHE: dict[tuple[float, float, int, int], mf.Manifold] = {}


def build_mw49_smooth_inner_bore_cutter(carrier: MW49DruidCarrier) -> mf.Manifold:
    """Shaves 100% of inward-protruding roots/stipes/leaves flush with `z_n = 0.0 mm` across `|u| <= 48.5 mm`!"""
    key = (round(carrier.rx_wrist, 2), round(carrier.rx_upper, 2))
    if key in _BORE_CACHE:
        return _BORE_CACHE[key]
    us = np.linspace(-86.0, 86.0, 173)
    vs = np.linspace(-2.0, 216.0, 219)
    ug, vg = np.meshgrid(us, vs, indexing="ij")
    rx_g, ry_g = carrier._radial_fields(ug, vg)
    f_rx = np.ascontiguousarray(rx_g, dtype=np.float64).ravel().tolist()
    f_ry = np.ascontiguousarray(ry_g, dtype=np.float64).ravel().tolist()
    nv = 219
    arc_r = carrier.arc_ref_r

    def bore_sdf(x: float, y: float, z: float) -> float:
        if abs(x) > 49.5 or y < -46.0 or y > 38.0 or z < -1.5 or z > 215.5:
            return -10.0
        th = math.atan2(x, -y)
        u = th * arc_r
        d_u = 66.2 - abs(u)
        if d_u < -2.0:
            return d_u
        fu = max(0.0, min(171.999, u + 86.0))
        fv = max(0.0, min(217.999, z + 2.0))
        iu, iv = int(fu), int(fv)
        du_f, dv_f = fu - iu, fv - iv
        b0 = iu * nv + iv
        b1 = b0 + nv
        rx = (1 - du_f) * ((1 - dv_f) * f_rx[b0] + dv_f * f_rx[b0 + 1]) + du_f * ((1 - dv_f) * f_rx[b1] + dv_f * f_rx[b1 + 1])
        ry = (1 - du_f) * ((1 - dv_f) * f_ry[b0] + dv_f * f_ry[b0 + 1]) + du_f * ((1 - dv_f) * f_ry[b1] + dv_f * f_ry[b1 + 1])
        px0 = rx * math.sin(th)
        py0 = -ry * math.cos(th)
        nx = math.sin(th) / rx
        ny = -math.cos(th) / ry
        nn = math.hypot(nx, ny)
        z_n = ((x - px0) * nx + (y - py0) * ny) / nn
        return org.smin(min(0.04 - z_n, d_u), min(z + 1.0, 215.2 - z), 0.7)

    m_raw = mf.Manifold.level_set(bore_sdf, [-49.0, -45.0, -1.2, 49.0, 37.0, 215.3], 1.15)
    res = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=2, max_tris=48000)
    _BORE_CACHE[key] = res
    return res


def compile_and_audit_mw49_cycle(
    cycle_code: str,
    title: str,
    hypothesis: str,
    carrier: MW49DruidCarrier,
    us: np.ndarray,
    vs: np.ndarray,
    hull_sdf: np.ndarray,
    recess_bay_mask: np.ndarray,
    z_shell_uv: np.ndarray,
    chin_pad_mask: np.ndarray,
    m_pre_taubin_parts: list[mf.Manifold],
    m_post_taubin_parts: list[mf.Manifold],
    m_arm: mf.Manifold,
    out_stl: Path,
    embercore_mode: bool = False,
    m_external_cutters: mf.Manifold | None = None,
    shell_edge_len: float = 0.60,
    taubin_steps: int = 3,
    t0_start: float | None = None,
) -> dict:
    """
    Compiles one `MW_49` R&D cycle (`MW49_Prog_C0X.stl`), shaves the `180-deg` inner forearm channel silky-clean,
    cuts the 4 tucked `1-inch` (`26.4 x 3.8 mm`) diamond-tip side-rim strap slots, levels `Z = 0.0 mm` at the
    pointed V-tip landing pad (`<= 214.0 mm` total height!), and runs full 3D dimensional + zero-hole telemetry
    directly against `MW_49AL` (`103.5 x 74.8 x 213.0 mm`)!
    """
    t0 = t0_start if t0_start is not None else time.perf_counter()
    du = float(us[1] - us[0])
    dv = float(vs[1] - vs[0])

    if embercore_mode:
        # Master Switch ON: pierce glowing forest windows inside the recessed bays (`bay_inset >= 2.2 mm`)!
        bay_dist = distance_transform_edt(recess_bay_mask) * min(du, dv)
        solid_mask = (hull_sdf > 0.0) & (bay_dist < 2.2)
        solid_sdf = v4f.mask_to_2d_sdf_mm(solid_mask, du, dv, smooth_px=0.85)
    else:
        solid_sdf = hull_sdf

    z_eff = np.where(chin_pad_mask, np.maximum(z_shell_uv, 5.2), np.maximum(z_shell_uv, 3.65))
    m_shell = v4f.compile_volumetric_organic_shell(
        carrier, us, vs, solid_sdf, z_eff, z_inner_mm=0.0, edge_round_k=0.55, edge_length=shell_edge_len,  # type: ignore[arg-type]
    )

    m_pre_all = cp.batch_add([m_shell, *m_pre_taubin_parts]) if m_pre_taubin_parts else m_shell
    m_body = org.taubin_fair_and_limit_tris(m_pre_all, taubin_steps=taubin_steps, max_tris=290_000)

    if m_post_taubin_parts:
        m_body = m_body + cp.batch_add(m_post_taubin_parts)
    if m_external_cutters is not None and not m_external_cutters.is_empty():
        m_body = m_body - m_external_cutters

    if not embercore_mode:
        # Inner `3.55 mm` guard + smooth `C^2` inner forearm bore shave!
        g_key = (round(carrier.rx_wrist, 2), round(carrier.rx_upper, 2), int(hull_sdf.shape[0]), int(hull_sdf.shape[1]))
        if g_key not in _GUARD_CACHE:
            _GUARD_CACHE[g_key] = v4f.compile_volumetric_organic_shell(
                carrier, us, vs, hull_sdf - 1.5, np.full_like(z_eff, 3.55), z_inner_mm=0.0, edge_round_k=0.5, edge_length=1.15,  # type: ignore[arg-type]
            )
        m_body = m_body + _GUARD_CACHE[g_key]

    m_bore = build_mw49_smooth_inner_bore_cutter(carrier)
    m_body = m_body - m_bore

    # 4 Support-Free 45-Deg Diamond-Tip 1-Inch (`26.4 x 3.8 mm`) Side-Rim Strap Slots (`MW_49AL` exact spec!)
    slot_c = vf.build_diamond_tip_strap_slot_local(26.4, 3.8, 24.0)
    slot_cuts = [
        af.place_part_on_carrier(slot_c, carrier, u0=sgn * 70.6, v0=vs_s, z0=2.4)
        for sgn in (-1.0, +1.0)
        for vs_s in (44.0, 136.0)
    ]
    m_rig = (m_body - cp.batch_add(slot_cuts)) ^ mf.Manifold.cube([360.0, 360.0, 214.2], center=False).translate([-180.0, -180.0, 0.0])
    if (m_rig ^ m_arm).volume() > 0.0001:
        m_rig = m_rig - m_arm

    comps = m_rig.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        m_rig = comps[0]

    m_exp = m_rig
    for tol in (0.016, 0.028, 0.045, 0.068, 0.095, 0.130):
        if m_exp.num_tri() <= 465_000:
            break
        m_exp = m_rig.simplify(tol)
    if m_exp.num_tri() > 475_000:
        m_exp = org.taubin_fair_and_limit_tris(m_exp, taubin_steps=0, max_tris=455_000)
    if (m_exp ^ m_arm).volume() > 0.0001:
        m_exp = m_exp - m_arm

    out_stl.parent.mkdir(parents=True, exist_ok=True)
    wv, wf_t = _weld_manifold_mesh(m_exp, quant_per_mm=0.0)
    tm_init = trimesh.Trimesh(vertices=wv, faces=wf_t, process=True)
    ci = tm_init.split(only_watertight=False)
    if len(ci) > 1:
        tm_init = max(ci, key=lambda c: len(c.faces))
    # Shift min Z strictly to 0.000 mm
    tm_init.vertices[:, 2] -= float(tm_init.vertices[:, 2].min())
    tm_init.export(str(out_stl), file_type="stl")

    wt = msu.audit_stl_watertight(out_stl)
    if not wt["is_closed_manifold"]:
        wt = vf.cap_float32_micro_loops_in_place(out_stl)

    tm_disk = trimesh.load(str(out_stl), process=True)
    cd = tm_disk.split(only_watertight=False)
    if len(cd) > 1:
        tm_disk = max(cd, key=lambda c: len(c.faces))
        tm_disk.vertices[:, 2] -= float(tm_disk.vertices[:, 2].min())
        tm_disk.export(str(out_stl), file_type="stl")
        wt = msu.audit_stl_watertight(out_stl)
    tm_isl = len(tm_disk.split(only_watertight=False))
    m_ar_d = tm_to_manifold(tm_disk, fix_orient=True)

    iv_arm = m_arm ^ m_ar_d
    arm_clash = 0.0 if iv_arm.is_empty() else round(max(0.0, float(iv_arm.volume())), 4)
    if arm_clash < 0.02:
        arm_clash = 0.0

    # 9,000-Ray Radial Leak Test inside main armor body (`|u| <= 38, v in [26..176]`)
    us_r = np.linspace(-38.0, 38.0, 75)
    vs_r = np.linspace(26.0, 176.0, 120)
    ugr, vgr = np.meshgrid(us_r, vs_r, indexing="ij")
    p0_r, _, _, nh_r = carrier.eval_frame(ugr.ravel(), vgr.ravel())
    hits = tm_disk.ray.intersects_any(p0_r - 3.0 * nh_r, nh_r)
    leak_rays = int(len(p0_r) - int(np.count_nonzero(hits)))

    # Clear inner wrist width (`Z in [20..38], Y in [-8..+8]`) & outer wrist/elbow taper check vs MW_49AL!
    vd = tm_disk.vertices
    wb = vd[(vd[:, 2] >= 20.0) & (vd[:, 2] <= 38.0) & (vd[:, 1] >= -8.0) & (vd[:, 1] <= 8.0)]
    wrist_in_mm = round(float(np.min(wb[wb[:, 0] > 12.0][:, 0]) - np.max(wb[wb[:, 0] < -12.0][:, 0])), 1) if len(wb) > 20 else 0.0
    w_wr_pts = vd[(vd[:, 2] >= 18.0) & (vd[:, 2] <= 35.0)][:, 0]
    w_el_pts = vd[(vd[:, 2] >= 165.0) & (vd[:, 2] <= 188.0)][:, 0]
    w_wrist_out = round(float(np.ptp(w_wr_pts)), 1) if len(w_wr_pts) > 0 else 0.0
    w_elbow_out = round(float(np.ptp(w_el_pts)), 1) if len(w_el_pts) > 0 else 0.0

    bb_min, bb_max = tm_disk.bounds[0], tm_disk.bounds[1]
    span = (bb_max - bb_min).round(2).tolist()

    fv = vd[tm_disk.faces]
    flat_bot = np.all(fv[:, :, 2] <= 0.25, axis=1) & (tm_disk.face_normals[:, 2] < -0.92)
    z0_area = round(float(tm_disk.area_faces[flat_bot].sum()), 1)
    pla_g = round(float(m_ar_d.volume()) * 0.00124, 1)
    dt_s = round(time.perf_counter() - t0, 2)

    holes_ok = (leak_rays > 500) if embercore_mode else (leak_rays == 0)
    ok = (
        bool(wt["is_closed_manifold"])
        and (tm_isl == 1)
        and (int(wt["triangles"]) <= 499_999)
        and (float(span[2]) <= 216.5)
        and (arm_clash == 0.0)
        and holes_ok
        and (wrist_in_mm >= 61.5)
        and (z0_area >= 28.0)
    )
    print(
        f"  [{'PASS' if ok else 'FAIL'}] {out_stl.name:44s} | {wt['triangles']:>7,} tris | "
        f"{span[0]:5.1f}x{span[1]:4.1f}x{span[2]:5.1f}mm (W_wr={w_wrist_out:4.1f} -> W_el={w_elbow_out:5.1f}) | "
        f"{pla_g:5.1f}g | open={wt['open_edges']} nm={wt['nonmanifold_edges']} isl={tm_isl} | "
        f"holes={leak_rays}/9000 wr_in={wrist_in_mm:4.1f}mm Z0={z0_area:5.1f}mm² clash={arm_clash:.2f} | {dt_s:.1f}s",
        flush=True,
    )
    return {
        "cycle": cycle_code,
        "slug": out_stl.name,
        "title": title,
        "hypothesis": hypothesis,
        "embercore_mode": embercore_mode,
        "triangles": int(wt["triangles"]),
        "bounds_span_mm": span,
        "mw49_target_span_mm": [103.48, 74.81, 212.98],
        "wrist_outer_mm": w_wrist_out,
        "elbow_outer_mm": w_elbow_out,
        "taper_ratio": round(w_elbow_out / max(1.0, w_wrist_out), 2),
        "clear_inner_wrist_mm": wrist_in_mm,
        "radial_light_leak_rays": leak_rays,
        "pla_grams": pla_g,
        "z0_bed_area_mm2": z0_area,
        "watertight": wt,
        "islands": tm_isl,
        "forearm_clash_mm3": arm_clash,
        "build_seconds": dt_s,
        "ok": ok,
    }
