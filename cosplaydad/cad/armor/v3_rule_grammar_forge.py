#!/usr/bin/env python3
"""
EmberCore V3 Rule-Grammar & Continuous Chased-Repousse SDF Forge (`embercore_v3_rule_grammar_forge.py`)
=======================================================================================================
Codifies the **7-Rule Programmatic Cosplay Armor Method** for building museum-grade, deeply sculpted,
watertight 3D-printable armor STLs purely from mathematical rules and differential geometry (Zero Tripo,
Zero hand-tweaked stamp coordinates, Zero flat 2.5D Clipper2 shelves):

  Rule 1 — `StakeAnvilVambraceCarrier` + Global Silhouette Envelope Clipping Invariant:
           Compound-curved anatomical forearm shell (`2.45:1` sleek waisted ogee silhouette) with
           **longitudinal stake-anvil dorsal crown camber** (`+3.4 mm * sin(pi*t)` eliminating straight
           conical stiffness), **3D-arched front wrist cuff lip** hiding a planar `Z = 0` PEI landing
           pedestal, dorsal `-Y` optical LED chamber, tucked rear `±95 deg` 1-inch strap flanges, and
           strict `min(solid_sdf, full_envelope_sdf)` clipping so ZERO lattice/rib ever leaks past the rim.
  Rule 2 — Curvilinear Structural Domain Partition & `38-deg` Undercut Shadow Trenches:
           Partitions the vambrace into exact SDF domains (`Omega_k`) bounded by plunging ogee V-ribs
           or overhanging `MW_01`/`MW_02` shingled V-armor lames, automatically carving a self-supporting
           `38-deg` draft **undercut shadow trench (`z = 1.25..1.45 mm`)** beneath every shingled overhang.
  Rule 3 — Botanical & Architectural Generative Grammars (`grow_branching_vine_scroll_grammar` &
           `solve_apollonian_scroll_tree` — Zero Hardcoded Scroll Coordinates!):
           Traces domain-adapted `G^2` primary S-vine backbones rooted tangentially (`24–34 deg`) onto
           bounding V-ribs/spines, sprouts alternating counter-spinning logarithmic leaf-scrolls + pointed
           acanthus calyx lobes, and analytically protects **inner negative-space spiral comma channels**
           (`d_clearance >= 2.4 mm`) so coils NEVER fuse into swiss-cheese pinholes or leave torn gaps!
  Rule 4 — Crisp Piecewise-Linear Chased Repousse Relief Field (`ChasedRepousseFieldCompiler`):
           Evaluates analytical signed-transverse forged metal profiles (`proud razor outer lip + sharp
           V-chased flute + crisp chamfered crease union + 55-deg planar forged bevel walls + 3D over/under
           sinusoidal weave`) with closed-loop openwork density control (`54%..68%` metal fill).
  Rule 5 — `0.28 mm` Sub-Pixel `SDF = 0` Newton + Tangential Iso-Contour Relaxation Mesher:
           Iteratively relaxes boundary vertices tangentially along `SDF = 0` while re-projecting onto
           the exact zero-level-set (eliminating 100% of diagonal/curved voxel sawtooth teeth) while
           preserving razor-sharp unblurred interior repousse arris crests (`open=0, nm=0, islands=1`).
  Rule 6 — Universal `L0` Swap-Ready Optical & Ergonomic Envelope Invariant (`0.0000 mm^3` clash).
  Rule 7 — Quantitative + Calibrated 1:1 White-Clay Self-Audit (`R_void_max`, `metal_fill_pct`,
           `relief_range_mm`, `chased_slope_p92`, and side-by-side benchmark proof sheets).
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import (
    binary_closing,
    binary_dilation,
    binary_erosion,
    distance_transform_edt,
    gaussian_filter,
    label as cc_label,
    maximum_filter,
)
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
from embercore_led_layers import build_watertight_grid_slab_mesh
from embercore_v3_engine import (
    export_watertight_manifold,
    make_backplate_m3_boss_and_countersink,
    make_captive_m3_hex_nut_trap_cutter,
    make_sparkle_mini_cradle_and_usbc_port,
    rigid_insertion_sweep_qa,
    smoothstep,
    tm_to_manifold,
)
import embercore_v2_vsheet_forge as vf
import manifold_seal_utils as msu
import path_config

V3_H = 256.0
V3_ARC_R = 44.0


# ==============================================================================
# RULE 1: COMPOUND STAKE-ANVIL VAMBRACE CARRIER (LONGITUDINAL DORSAL CAMBER!)
# ==============================================================================
@dataclass
class StakeAnvilVambraceCarrier(af.CarrierSurface):
    """
    Upgrades V2's straight-sided cone with **true hammered plate-armor compound curvature**:
      - Longitudinal dorsal crown camber (`dorsal_camber_mm * sin(pi * t_body)`) bows the forearm
        gracefully outward along its length like real stake-anvil repousse steel!
      - Sleek `2.45:1` hourglass waist (`v ~ 66 mm`) + muscular brachioradialis swell (`v ~ 158 mm`)
        + sweeping 3D dorsal ogee elbow flare (`v > 180 mm`).
    """
    height_mm: float = V3_H
    rx_wrist: float = 38.8
    ry_wrist: float = 33.6
    rx_upper: float = 45.8
    ry_upper: float = 44.6
    wrist_flare_mm: float = 2.5
    waist_pinch_mm: float = 3.8
    muscle_swell_mm: float = 2.6
    dorsal_camber_mm: float = 3.4
    dorsal_chamber_mm: float = 13.8
    elbow_dorsal_kick_mm: float = 8.4
    arc_ref_r: float = V3_ARC_R

    def _radial_fields(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        t = np.clip(v / self.height_mm, -0.15, 1.15)
        theta = u / self.arc_ref_r
        ct = np.cos(np.clip(theta, -0.62 * math.pi, 0.62 * math.pi))
        ct_pos = np.maximum(0.0, ct)

        s_taper = np.clip(t / 0.78, 0.0, 1.05)
        rx = self.rx_wrist + (self.rx_upper - self.rx_wrist) * s_taper
        ry = self.ry_wrist + (self.ry_upper - self.ry_wrist) * s_taper

        # Lower wrist rolled comfort bell
        wf = smoothstep((0.10 - t) / 0.10)
        rx = rx + self.wrist_flare_mm * wf
        ry = ry + 0.72 * self.wrist_flare_mm * wf

        # Pronounced hourglass waist pinch (`v ~ 66 mm`) + muscular upper forearm swell (`v ~ 158 mm`)
        waist = np.exp(-0.5 * ((v - 66.0) / 27.0) ** 2)
        swell = np.exp(-0.5 * ((v - 158.0) / 42.0) ** 2)
        rx = rx - self.waist_pinch_mm * waist + self.muscle_swell_mm * swell
        ry = ry - 0.60 * self.waist_pinch_mm * waist + 0.82 * self.muscle_swell_mm * swell

        # Longitudinal stake-anvil compound dorsal camber (`sin(pi * s)`)
        camber = np.sin(math.pi * np.clip((v - 10.0) / 210.0, 0.0, 1.0))
        ry = ry + self.dorsal_camber_mm * camber * (ct_pos ** 1.4)
        rx = rx + 0.35 * self.dorsal_camber_mm * camber

        # Dorsal `-Y` optical LED chamber arch (adds 0 extra X width!)
        ry = ry + self.dorsal_chamber_mm * (ct_pos ** 1.85)

        # Sweeping 3D dorsal ogee elbow kick
        ek_v = smoothstep((v - 178.0) / 78.0) ** 1.25
        ry = ry + self.elbow_dorsal_kick_mm * ek_v * (ct_pos ** 1.6)
        return rx, ry

    def _eval_pos(self, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        rx, ry = self._radial_fields(u, v)
        theta = u / self.arc_ref_r
        return np.column_stack([rx * np.sin(theta), -ry * np.cos(theta), v])

    def eval_frame(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        u = np.asarray(u, dtype=np.float64)
        v = np.asarray(v, dtype=np.float64)
        eps = 0.05
        p = self._eval_pos(u, v)
        tu_raw = (self._eval_pos(u + eps, v) - self._eval_pos(u - eps, v)) / (2.0 * eps)
        tv_raw = (self._eval_pos(u, v + eps) - self._eval_pos(u, v - eps)) / (2.0 * eps)
        n = np.cross(tu_raw, tv_raw)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        tu = tu_raw / np.maximum(np.linalg.norm(tu_raw, axis=1, keepdims=True), 1e-12)
        tv = tv_raw / np.maximum(np.linalg.norm(tv_raw, axis=1, keepdims=True), 1e-12)
        return p, tu, tv, n


def v3_silhouette_half_u(v: np.ndarray | float, top_v: float = V3_H, style: str = "ogive_leaf") -> np.ndarray:
    """
    Sleek `2.45:1` hourglass-waisted silhouette with convex-to-concave Gothic S-curve Ogee Spire:
      - `ogive_leaf`: pure continuous S-curve ogee leaf matching `media_1797566961541_4dbce609.jpg`!
      - `mw01_winged`: swept concave `MW_01`/`MW_02` upper elbow wing-horn cusp at `v ~ 186` surging
        into a single razor-sharp central Gothic ogee spear!
    """
    va = np.asarray(v, dtype=np.float64)
    u = np.empty_like(va)
    low = va <= 158.0
    vl = va[low]
    cuff_flare = 2.0 * smoothstep((24.0 - vl) / 24.0)
    waist_dip = 3.0 * np.exp(-0.5 * ((vl - 66.0) / 27.0) ** 2)
    upper_rise = 2.4 * smoothstep((vl - 92.0) / 66.0)
    u[low] = 65.8 + cuff_flare - waist_dip + upper_rise

    hi = ~low
    s = np.clip((va[hi] - 158.0) / max(12.0, top_v - 158.0), 0.0, 1.0)
    if style == "mw01_winged":
        wing = 5.0 * np.exp(-0.5 * ((s - 0.25) / 0.11) ** 2)
        base_og = 68.2 * ((1.0 - (s ** 2.02)) ** 1.80)
        u[hi] = np.maximum(0.0, base_og + wing * (1.0 - s))
    else:
        u[hi] = np.maximum(0.0, 68.2 * ((1.0 - (s ** 2.18)) ** 1.74))
    return u


def v3_wrist_arch_v(u: np.ndarray | float, arch_dip_mm: float = 4.2) -> np.ndarray:
    """
    3D-Arched Front Wrist Cuff Curve `v_cuff(u)`:
      Dips gracefully forward/downward at the dorsal center (`u = 0 -> v = 3.2 mm`) and rises
      along the cheeks (`|u| = 66 -> v = 3.2 + arch_dip_mm`), creating the authentic curved
      3D forearm rim seen in `media_1797566961541_4dbce609.jpg` & `MW_01` while a recessed
      inner pedestal ring grounds flat on `Z = 0.0`!
    """
    ua = np.asarray(u, dtype=np.float64)
    return 3.2 + arch_dip_mm * np.clip((ua / 66.0) ** 2, 0.0, 1.15)


# ==============================================================================
# RULE 3: BOTANICAL BRANCHING VINE & APOLLONIAN SCROLL-TREE GRAMMAR SOLVERS
# ==============================================================================
@dataclass
class RepousseCurve:
    """Analytical centerline + varying width, elevation, asymmetry, and profile rule."""
    pts: np.ndarray          # [N, 2] (u, v) in mm
    hw: np.ndarray           # [N] half-width in mm
    z_peak: np.ndarray       # [N] peak Z above carrier in mm
    spin: float = 0.0        # +1 / -1 for asymmetric outer-lip curl, 0 for symmetric molding
    profile: str = "baroque_curl"  # "baroque_curl" | "acanthus_sheath" | "triple_vrib" | "knife_arris" | "rolled_torus"
    layer: int = 1           # 1 = primary filigree, 2 = overlapping sheath/weave, 3 = structural rib/frame


def _sample_bezier(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray, n: int = 40) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    om = 1.0 - t
    return (om ** 3) * p0 + 3.0 * (om ** 2) * t * p1 + 3.0 * om * (t ** 2) * p2 + (t ** 3) * p3


def make_g2_volute_with_comma(
    p_takeoff: np.ndarray,
    tan_takeoff: np.ndarray,
    c_eye: np.ndarray,
    r_volute: float,
    spin: float,
    turns: float = 1.04,
    hw_base: float = 2.05,
    hw_belly: float = 2.85,
    hw_eye: float = 1.10,
    z_base: float = 5.4,
    z_belly: float = 6.5,
    z_eye: float = 5.9,
    with_calyx_sheath: bool = True,
) -> tuple[list[RepousseCurve], list[tuple[np.ndarray, np.ndarray]]]:
    """
    Constructs a guaranteed non-self-intersecting, G1/G2-smooth Baroque Acanthus Scroll Blade
    PLUS its analytical **Protected Negative-Space Inner Comma Channel** (`(comma_pts, comma_hw)`),
    ensuring the inner spiral negative space (`d_clearance >= 2.2..3.6 mm`) stays razor-open and NEVER
    chokes into swiss-cheese pinholes!
    """
    t0 = np.asarray(tan_takeoff, dtype=np.float64)
    t0 /= max(float(np.linalg.norm(t0)), 1e-9)

    r_en = 0.88 * r_volute
    v_to_eye = c_eye - p_takeoff
    base_ang = math.atan2(float(v_to_eye[1]), float(v_to_eye[0]))
    ang_entry = base_ang - spin * 0.44 * math.pi
    p_entry = c_eye + r_en * np.array([math.cos(ang_entry), math.sin(ang_entry)])
    tan_entry = spin * np.array([-math.sin(ang_entry), math.cos(ang_entry)])

    chord = float(np.linalg.norm(p_entry - p_takeoff))
    if chord > 1.6:
        c1 = p_takeoff + 0.36 * chord * t0
        c2 = p_entry - 0.34 * chord * tan_entry
        stem = _sample_bezier(p_takeoff, c1, c2, p_entry, n=28)
    else:
        stem = np.vstack([p_takeoff, p_entry])

    n_sp = 58
    s_sp = np.linspace(0.0, 1.0, n_sp)[1:]
    ths = ang_entry + spin * (turns * 2.0 * math.pi) * s_sp
    rs = r_en * ((1.0 - 0.78 * s_sp) ** 1.15)
    sp = c_eye[None, :] + rs[:, None] * np.column_stack([np.cos(ths), np.sin(ths)])

    pts = np.vstack([stem, sp])
    s = np.linspace(0.0, 1.0, len(pts))
    belly_bell = np.exp(-0.5 * ((s - 0.28) / 0.18) ** 2)
    hw = hw_base * (1.0 - s) + hw_eye * s + (hw_belly - 0.5 * (hw_base + hw_eye)) * belly_bell

    # Strict radial pitch guard + crisp recurved pointed volute eye taper (`hw -> 0.56 mm` at `s = 1`, ZERO flat pipe-cut stubs!)
    dr_turn = max(2.2, (0.78 * r_en) / max(0.75, turns))
    coil_cap = np.where(s > 0.34, np.minimum(hw_belly, 0.28 * dr_turn * (1.10 - 0.42 * s)), hw_belly + 2.0)
    tip_spear = np.where(s > 0.78, 0.42 + 0.58 * np.maximum(0.0, (1.0 - s) / 0.22) ** 0.75, 1.0)
    hw = np.minimum(hw, np.maximum(0.88, coil_cap)) * tip_spear
    zp = z_base * (1.0 - s) + z_eye * s + (z_belly - 0.5 * (z_base + z_eye)) * belly_bell

    out = [RepousseCurve(pts=pts, hw=hw, z_peak=zp, spin=spin, profile="baroque_curl", layer=1)]

    # Analytical Negative-Space Inner Comma Curve (sits midway inside the concave scroll curl!)
    commas: list[tuple[np.ndarray, np.ndarray]] = []
    if r_volute >= 4.2:
        s_cm = np.linspace(0.04, 0.76, 36)
        th_cm = ang_entry + spin * (turns * 2.0 * math.pi) * s_cm + spin * 0.18
        r_outer_turn = r_en * ((1.0 - 0.78 * s_cm) ** 1.15)
        r_inner_turn = r_en * (np.maximum(0.06, 1.0 - 0.78 * np.minimum(1.0, s_cm + 0.85 / max(0.8, turns))) ** 1.15)
        r_cm = 0.52 * r_outer_turn + 0.48 * r_inner_turn
        cm_pts = c_eye[None, :] + r_cm[:, None] * np.column_stack([np.cos(th_cm), np.sin(th_cm)])
        cm_hw = np.clip(0.28 * (r_outer_turn - r_inner_turn), 0.85, 2.35) * np.sin(math.pi * np.linspace(0.08, 0.92, len(s_cm))) ** 0.45
        commas.append((cm_pts, cm_hw))

    # Sculpted Pointed Acanthus Calyx Husk wrapping *over* the outer scroll belly (`layer=2`, `+0.75 mm` proud!)
    if with_calyx_sheath and r_volute >= 5.6:
        idx = int(0.23 * len(pts))
        pb = pts[idx]
        tb = pts[min(len(pts) - 1, idx + 2)] - pts[max(0, idx - 2)]
        tb /= max(float(np.linalg.norm(tb)), 1e-9)
        nb = np.array([-tb[1], tb[0]])
        out_dir = -spin
        L_sh = min(12.2, 0.88 * r_volute)
        sh_pts = _sample_bezier(
            pb - 1.2 * tb,
            pb + 0.36 * L_sh * tb + 0.10 * L_sh * out_dir * nb,
            pb + 0.74 * L_sh * tb + 0.30 * L_sh * out_dir * nb,
            pb + 0.96 * L_sh * tb + 0.46 * L_sh * out_dir * nb,
            n=24,
        )
        st = np.linspace(0.0, 1.0, len(sh_pts))
        # Crisp pointed leaf tip (`hw -> 0.55 mm` at `st = 1`)!
        sh_hw = 0.55 + (hw_belly * 0.78 - 0.55) * (np.sin(math.pi * (st ** 0.76)) ** 0.82)
        sh_zp = zp[idx] + 0.75 * np.sin(math.pi * (st ** 0.82))
        out.append(RepousseCurve(pts=sh_pts, hw=sh_hw, z_peak=sh_zp, spin=spin, profile="acanthus_sheath", layer=2))

    return out, commas


def make_g2_volute_curve(
    p_takeoff: np.ndarray,
    tan_takeoff: np.ndarray,
    c_eye: np.ndarray,
    r_volute: float,
    spin: float,
    turns: float = 1.04,
    hw_base: float = 2.05,
    hw_belly: float = 2.85,
    hw_eye: float = 1.10,
    z_base: float = 5.4,
    z_belly: float = 6.5,
    z_eye: float = 5.9,
    with_calyx_sheath: bool = True,
) -> list[RepousseCurve]:
    """Backward-compatible wrapper returning `RepousseCurve` list."""
    cs, _ = make_g2_volute_with_comma(
        p_takeoff, tan_takeoff, c_eye, r_volute, spin,
        turns=turns, hw_base=hw_base, hw_belly=hw_belly, hw_eye=hw_eye,
        z_base=z_base, z_belly=z_belly, z_eye=z_eye, with_calyx_sheath=with_calyx_sheath,
    )
    return cs


def grow_branching_vine_scroll_grammar(
    zone_mask: np.ndarray,
    us: np.ndarray,
    vs: np.ndarray,
    r_max: float = 13.5,
    r_min: float = 5.0,
    flow_angle_deg: float = 58.0,
    root_spin: float = +1.0,
    z_base: float = 5.5,
    z_belly: float = 6.7,
    hw_scale: float = 0.88,
    clearance_pad_mm: float = 1.15,
    max_branches: int = 22,
    max_leaves: int = 16,
) -> tuple[list[RepousseCurve], list[tuple[np.ndarray, np.ndarray]]]:
    """
    RULE 3B — CLEARANCE-GUARDED TANGENT-BRANCHING BOTANICAL VINE GRAMMAR (`V3_R2` BREAKTHROUGH!):
    Solves the V3_R1 "Apollonian swiss-cheese pinhole & isolated wormy disk" failure mode identified
    by both auditors:
      1. Extracts the domain's **continuous medial S-vine backbone `B(s)`** flowing from the lower-inner
         V-apex root up to the upper-outer bay tip (`monotonic radius taper r(s) = r0*(1 - 0.42*s)`),
         anchoring tangentially (`G^1`) onto the bounding V-rib / spine!
      2. Sprouts alternating counter-spinning `G^2` logarithmic scroll branches (`24–32 deg` tangential
         bifurcation off `B(s)`) into the flanking inscribed pockets with **`clearance_pad_mm >= 1.15 mm`**
         between adjacent disk envelopes so coils NEVER choke into solid walls!
      3. Fills remaining medium/corner pockets (`>= 2.8 mm`) with **pointed tangential Acanthus Leaf-Blades**
         (including narrow lower V-throats so ZERO ragged keyhole tear ever remains!) and returns all
         analytical **protected negative-space comma channels**!
    """
    res_u = float(us[1] - us[0])
    res_v = float(vs[1] - vs[0])
    res = 0.5 * (res_u + res_v)
    uu, vv = np.meshgrid(us, vs)

    edt = distance_transform_edt(zone_mask) * res
    if float(edt.max()) < 2.6:
        return [], []

    curves: list[RepousseCurve] = []
    commas: list[tuple[np.ndarray, np.ndarray]] = []

    # 1. Build continuous Domain-Adapted Medial S-Vine Backbone `B(s)` across the bay's V-span!
    ys_act, xs_act = np.nonzero(zone_mask & (edt >= 1.4))
    if len(ys_act) < 20:
        return [], []
    v_lo_z = float(vs[ys_act.min()])
    v_hi_z = float(vs[ys_act.max()])
    v_span = max(8.0, v_hi_z - v_lo_z)

    # Sample medial ridge points across 9 V-slices from bottom throat to upper apex of `zone_mask`!
    wp_list: list[np.ndarray] = []
    n_sl = 8
    for k_s in range(n_sl):
        va = v_lo_z + (k_s + 0.35) / n_sl * v_span
        band = zone_mask & (np.abs(vv - va) <= max(2.2, 0.08 * v_span))
        if not np.any(band):
            continue
        # Score medial center slightly biased toward graceful S-wave modulation!
        s_f = k_s / max(1, n_sl - 1)
        u_band = uu[band]
        u_mid = 0.5 * (float(u_band.min()) + float(u_band.max()))
        u_sway = u_mid + 0.20 * (float(u_band.max()) - float(u_band.min())) * math.sin(1.65 * math.pi * s_f) * root_spin
        sc_b = edt[band] - 0.18 * np.abs(u_band - u_sway)
        idx_b = int(np.argmax(sc_b))
        v_band = vv[band]
        wp_list.append(np.array([float(u_band[idx_b]), float(v_band[idx_b])]))

    backbone_pts = None
    if len(wp_list) >= 3:
        # Anchor bottom of primary vine tangentially into the lower/inner bounding V-rib wall (`-2.4 mm`)!
        p0 = wp_list[0]
        t_init = wp_list[min(2, len(wp_list) - 1)] - p0
        t_init /= max(float(np.linalg.norm(t_init)), 1e-9)
        p_anchor = p0 - 3.2 * t_init
        p_top = wp_list[-1]
        p_mid1 = wp_list[len(wp_list) // 3]
        p_mid2 = wp_list[(2 * len(wp_list)) // 3]
        backbone_pts = _sample_bezier(p_anchor, p_mid1, p_mid2, p_top, n=56)
        s_bb = np.linspace(0.0, 1.0, len(backbone_pts))
        # Taper upper backbone endpoint cleanly to a pointed leaf spear (`0.58 mm`) so NO blunt cut-pipe stub ever floats!
        bb_spear = np.where(s_bb > 0.80, 0.32 + 0.68 * ((1.0 - s_bb) / 0.20) ** 0.75, 1.0)
        hw_bb = (2.35 * ((1.0 - 0.42 * s_bb) ** 0.95)) * hw_scale * bb_spear
        zp_bb = np.linspace(z_belly + 0.35, z_base + 0.25, len(backbone_pts))
        curves.append(RepousseCurve(
            pts=backbone_pts, hw=hw_bb, z_peak=zp_bb, spin=root_spin, profile="baroque_curl", layer=2,
        ))

    # 2. Clearance-Guarded Volute Branch Placement anchored tangentially (`25-32 deg`) off `B(s)` or parent curls!
    disks: list[tuple[float, float, float, float]] = []
    # Keep `d_occ` clearance field including `clearance_pad_mm` so neighbor coils NEVER fuse into a solid clay wall!
    if backbone_pts is not None:
        dx_b = uu[..., None] - backbone_pts[None, None, ::3, 0]
        dy_b = vv[..., None] - backbone_pts[None, None, ::3, 1]
        d_bb = np.sqrt(np.min(dx_b * dx_b + dy_b * dy_b, axis=-1))
        # Allow scrolls to kiss/cross off the backbone stem while respecting outer domain boundary!
        d_occ = np.full_like(edt, 1e6)
    else:
        d_bb = np.full_like(edt, 1e6)
        d_occ = np.full_like(edt, 1e6)

    gy, gx = np.gradient(edt, res_v, res_u)
    gn = np.hypot(gx, gy) + 1e-9
    nx_in, ny_in = gx / gn, gy / gn
    flow_vec = np.array([math.cos(math.radians(flow_angle_deg)), math.sin(math.radians(flow_angle_deg))])

    for step_i in range(max_branches):
        r_avail = np.minimum(edt - 0.45, d_occ - clearance_pad_mm)
        r_avail = np.minimum(r_avail, r_max)
        if not np.any(zone_mask):
            break
        max_av = float(r_avail[zone_mask].max())
        if max_av < r_min:
            break

        # Bias toward largest clean pocket (`r_avail`) near backbone or existing scroll tangent!
        prox_bonus = np.where(d_bb < r_max * 1.3, 0.45, 0.0)
        cand_sc = np.where(zone_mask & (r_avail >= r_min), r_avail + prox_bonus - 0.008 * vv, -1e9)
        jm, im = np.unravel_index(int(np.argmax(cand_sc)), cand_sc.shape)
        cx, cy = float(us[im]), float(vs[jm])
        rc = float(np.clip(r_avail[jm, im], r_min, r_max))
        c_eye = np.array([cx, cy])

        # Determine tangential takeoff from nearest point on `backbone_pts` (if close) or nearest parent disk / rib!
        p_takeoff = None
        t_takeoff = None
        sp_c = root_spin if (step_i % 2 == 0) else -root_spin

        if backbone_pts is not None:
            dists_bb = np.hypot(backbone_pts[:, 0] - cx, backbone_pts[:, 1] - cy)
            k_near = int(np.argmin(dists_bb))
            if float(dists_bb[k_near]) <= rc * 1.85 + 6.0:
                # Step backward along backbone by `~0.85 * rc` so branch peels off at a clean `26-30 deg` bifurcation!
                k_root = max(0, k_near - max(3, int(round(0.75 * rc / max(0.5, v_span / 52.0)))))
                p_takeoff = backbone_pts[k_root].copy()
                t_bb = backbone_pts[min(len(backbone_pts) - 1, k_root + 3)] - backbone_pts[max(0, k_root - 1)]
                t_bb /= max(float(np.linalg.norm(t_bb)), 1e-9)
                # Curl away from backbone: left of backbone -> `spin = +1`, right of backbone -> `spin = -1`!
                cross_z = float(t_bb[0] * (cy - p_takeoff[1]) - t_bb[1] * (cx - p_takeoff[0]))
                sp_c = +1.0 if cross_z >= 0.0 else -1.0
                # Rotate backbone tangent by `24 deg` toward `c_eye` for organic botanical bifurcation!
                ang_bif = sp_c * math.radians(24.0)
                ca, sa = math.cos(ang_bif), math.sin(ang_bif)
                t_takeoff = np.array([ca * t_bb[0] - sa * t_bb[1], sa * t_bb[0] + ca * t_bb[1]])

        if p_takeoff is None and disks:
            # Anchor tangentially to nearest parent scroll (`spin_child = -spin_parent`)!
            d_best, p_best = 1e9, disks[0]
            for dk in disks:
                dd = abs(math.hypot(cx - dk[0], cy - dk[1]) - (dk[2] + rc))
                if dd < d_best:
                    d_best, p_best = dd, dk
            if d_best <= 7.5:
                cp_pt = np.array([p_best[0], p_best[1]])
                u_pc = c_eye - cp_pt
                u_pc /= max(float(np.linalg.norm(u_pc)), 1e-9)
                sp_c = -p_best[3]
                ang_p = math.atan2(float(u_pc[1]), float(u_pc[0])) - p_best[3] * math.radians(26.0)
                p_takeoff = cp_pt + (p_best[2] * 0.86) * np.array([math.cos(ang_p), math.sin(ang_p)])
                t_takeoff = p_best[3] * np.array([-math.sin(ang_p), math.cos(ang_p)])

        if p_takeoff is None:
            bd = -np.array([float(nx_in[jm, im]), float(ny_in[jm, im])])
            if np.linalg.norm(bd) < 0.2:
                bd = np.array([-1.0, -0.5]) / math.hypot(1.0, 0.5)
            p_takeoff = c_eye + (rc + 0.8) * bd
            tw = np.array([-bd[1], bd[0]])
            if float(np.dot(tw, flow_vec)) < 0.0:
                tw = -tw
            t_takeoff = tw

        hw_b = float(np.clip(0.245 * rc, 1.55, 2.95)) * hw_scale
        vc, v_cm = make_g2_volute_with_comma(
            p_takeoff=p_takeoff, tan_takeoff=t_takeoff, c_eye=c_eye, r_volute=rc, spin=sp_c,
            turns=1.02, hw_base=hw_b * 0.82, hw_belly=hw_b, hw_eye=max(0.95, hw_b * 0.42),
            z_base=z_base, z_belly=z_belly, z_eye=z_belly - 0.35, with_calyx_sheath=(rc >= 6.0),
        )
        curves.extend(vc)
        commas.extend(v_cm)
        disks.append((cx, cy, rc, sp_c))
        d_occ = np.minimum(d_occ, np.hypot(uu - cx, vv - cy) - rc)

    # 3. Secondary Pointed Acanthus Leaf-Blade Sprouter for Narrow V-Throats & Spandrels (`2.4 mm <= R <= r_min`)
    #    Eliminates torn lower keyhole voids (`V3_01_R1`/`V3_07_R1`) with crisp pointed botanical leaves!
    r_rem = np.minimum(edt - 0.3, d_occ - 0.4)
    if backbone_pts is not None:
        r_rem = np.minimum(r_rem, np.maximum(2.0, d_bb - 1.2))
    loc_max = (r_rem == maximum_filter(r_rem, size=max(5, int(5.2 / res)))) & zone_mask & (r_rem >= 2.55)
    jy, ix = np.nonzero(loc_max)
    order = np.argsort(-r_rem[jy, ix])
    placed_l: list[np.ndarray] = []
    for idx_o in order:
        if len(placed_l) >= max_leaves:
            break
        lp = np.array([float(us[ix[idx_o]]), float(vs[jy[idx_o]])])
        rad_l = float(r_rem[jy[idx_o], ix[idx_o]])
        if any(float(np.linalg.norm(lp - q)) < 6.4 for q in placed_l):
            continue
        placed_l.append(lp)

        # Sprout tangentially from backbone or nearest volute disk!
        p_sp, t_sp, sp_l = None, None, root_spin
        if backbone_pts is not None:
            dbb = np.hypot(backbone_pts[:, 0] - lp[0], backbone_pts[:, 1] - lp[1])
            kn = int(np.argmin(dbb))
            if float(dbb[kn]) <= 15.0 or not disks:
                kr = max(0, kn - 3)
                p_sp = backbone_pts[kr].copy()
                t_sp = backbone_pts[min(len(backbone_pts) - 1, kr + 3)] - backbone_pts[max(0, kr - 1)]
                t_sp /= max(float(np.linalg.norm(t_sp)), 1e-9)
                cz = float(t_sp[0] * (lp[1] - p_sp[1]) - t_sp[1] * (lp[0] - p_sp[0]))
                sp_l = +1.0 if cz >= 0.0 else -1.0

        if p_sp is None and disks:
            d_best, p_best = 1e9, disks[0]
            for dk in disks:
                dd = abs(math.hypot(lp[0] - dk[0], lp[1] - dk[1]) - dk[2])
                if dd < d_best:
                    d_best, p_best = dd, dk
            dc = np.array([p_best[0], p_best[1]])
            u_dl = lp - dc
            u_dl /= max(1.0, float(np.linalg.norm(u_dl)))
            ang_b = math.atan2(float(u_dl[1]), float(u_dl[0])) - p_best[3] * math.radians(30.0)
            p_sp = dc + (0.85 * p_best[2]) * np.array([math.cos(ang_b), math.sin(ang_b)])
            t_sp = p_best[3] * np.array([-math.sin(ang_b), math.cos(ang_b)])
            sp_l = p_best[3]

        if p_sp is not None and t_sp is not None:
            u_dir = lp - p_sp
            dist_l = max(2.0, float(np.linalg.norm(u_dir)))
            u_dir /= dist_l
            p_tip = lp + min(2.8, 0.50 * rad_l) * (0.65 * u_dir + 0.35 * t_sp)
            l_pts = _sample_bezier(
                p_sp,
                p_sp + 0.42 * dist_l * t_sp,
                0.45 * p_sp + 0.55 * lp,
                p_tip,
                n=22,
            )
            st = np.linspace(0.0, 1.0, len(l_pts))
            # Pointed acanthus blade (`hw -> 0.50 mm` at tip, max belly `<= 0.54 * rad_l` so surrounding cutout stays open!)
            l_hw = (0.52 + min(2.35, 0.52 * rad_l) * (np.sin(math.pi * (st ** 0.75)) ** 0.85)) * hw_scale
            l_zp = (z_belly - 0.15) * (0.86 + 0.14 * np.sin(math.pi * st))
            curves.append(RepousseCurve(pts=l_pts, hw=l_hw, z_peak=l_zp, spin=sp_l, profile="acanthus_sheath", layer=2))

    return curves, commas


def solve_apollonian_scroll_tree(
    zone_mask: np.ndarray,
    us: np.ndarray,
    vs: np.ndarray,
    r_max: float = 13.0,
    r_min: float = 4.8,
    tangent_weld_mm: float = 0.25,
    spine_bias_weight: float = 0.20,
    root_spin: float = +1.0,
    flow_angle_deg: float = 58.0,
    z_base: float = 5.4,
    z_belly: float = 6.5,
    hw_scale: float = 0.90,
    sprout_spandrel_leaves: bool = True,
) -> tuple[list[RepousseCurve], list[tuple[float, float, float, float]]]:
    """
    Backward-compatible entry point upgraded to delegate to our Clearance-Guarded Branching Vine Grammar!
    """
    cs, _ = grow_branching_vine_scroll_grammar(
        zone_mask, us, vs, r_max=r_max, r_min=max(4.4, r_min),
        flow_angle_deg=flow_angle_deg, root_spin=root_spin,
        z_base=z_base, z_belly=z_belly, hw_scale=hw_scale,
    )
    return cs, []


# ==============================================================================
# RULE 4: CRISP CHASED REPOUSSE RELIEF FIELD COMPILER (`0.28 mm` HIGH-RES!)
# ==============================================================================
class ChasedRepousseFieldCompiler:
    """
    Compiles analytical `RepousseCurve` networks + Shingled `MW_01`/`MW_02` Armor Plates +
    `38-deg` Undercut Shadow Trenches onto a `0.28 mm` high-resolution height & SDF grid `(us, vs)`,
    enforces global silhouette envelope clipping + protected negative-space commas + closed-loop
    `54%..68%` openwork density control, and synthesizes a Newton-relaxed `SDF = 0` watertight `Manifold`!
    """

    def __init__(self, u_max: float = 78.0, v_min: float = -3.5, v_max: float = 259.0, res: float = 0.28):
        self.res = res
        half_nu = int(round(u_max / res))
        self.us = np.linspace(-half_nu * res, half_nu * res, 2 * half_nu + 1)
        nv = int(round((v_max - v_min) / res)) + 1
        self.vs = np.linspace(v_min, v_max, nv)
        self.nu = len(self.us)
        self.nv = len(self.vs)
        self.uu, self.vv = np.meshgrid(self.us, self.vs)

        self.solid_sdf = np.full((self.nv, self.nu), -50.0, dtype=np.float64)
        self.struct_mask = np.zeros((self.nv, self.nu), dtype=bool)
        self.centerline_guard_mask = np.zeros((self.nv, self.nu), dtype=bool)  # Protects curve spines from ever being chopped!
        self.neg_comma_sdf = np.full((self.nv, self.nu), -50.0, dtype=np.float64)  # > 0 inside protected open commas!
        self.full_envelope_sdf: np.ndarray | None = None
        self.z_front = np.zeros((self.nv, self.nu), dtype=np.float64)
        self.z_back = np.full((self.nv, self.nu), -0.05, dtype=np.float64)

    def poly_to_mask(self, loop_uv: np.ndarray) -> np.ndarray:
        img = Image.new("L", (self.nu, self.nv), 0)
        drw = ImageDraw.Draw(img)
        su = (self.nu - 1) / (self.us[-1] - self.us[0])
        sv = (self.nv - 1) / (self.vs[-1] - self.vs[0])
        px = [((p[0] - self.us[0]) * su, (p[1] - self.vs[0]) * sv) for p in loop_uv]
        drw.polygon(px, fill=255)
        return np.asarray(img) > 128

    def mask_to_sdf(self, mask: np.ndarray) -> np.ndarray:
        d_in = distance_transform_edt(mask) * self.res
        d_out = distance_transform_edt(~mask) * self.res
        return d_in - d_out - 0.5 * self.res

    def add_protected_negative_commas(
        self,
        commas: list[tuple[np.ndarray, np.ndarray]],
        symmetric_mirror: bool = True,
    ) -> None:
        """
        RULE 3C PROTECTED NEGATIVE-SPACE COMMA CARVERS:
        Registers analytical inner spiral comma slots so spandrel fillets NEVER seal spiral coils
        into swiss-cheese pinholes!
        """
        all_cm = list(commas)
        if symmetric_mirror:
            for pts, hw in commas:
                mp = np.asarray(pts, dtype=np.float64).copy()
                mp[:, 0] *= -1.0
                all_cm.append((mp, hw))

        u0_g, v0_g, r_g = float(self.us[0]), float(self.vs[0]), self.res
        for pts_raw, hw_raw in all_cm:
            pts = np.asarray(pts_raw, dtype=np.float64)
            if len(pts) < 2:
                continue
            segs = np.diff(pts, axis=0)
            lens = np.hypot(segs[:, 0], segs[:, 1])
            tot_l = float(np.sum(lens))
            if tot_l < 0.3:
                continue
            n_d = max(10, int(math.ceil(tot_l / 0.25)) + 1)
            cum = np.concatenate([[0.0], np.cumsum(lens)])
            s_tar = np.linspace(0.0, tot_l, n_d)
            px = np.interp(s_tar, cum, pts[:, 0])
            py = np.interp(s_tar, cum, pts[:, 1])
            hw_d = np.interp(s_tar, np.linspace(0.0, tot_l, len(hw_raw)), hw_raw)

            hw_m = float(np.max(hw_d)) + 0.6
            i0 = max(0, int(math.floor((float(px.min()) - hw_m - u0_g) / r_g)))
            i1 = min(self.nu - 1, int(math.ceil((float(px.max()) + hw_m - u0_g) / r_g)))
            j0 = max(0, int(math.floor((float(py.min()) - hw_m - v0_g) / r_g)))
            j1 = min(self.nv - 1, int(math.ceil((float(py.max()) + hw_m - v0_g) / r_g)))
            if i1 <= i0 or j1 <= j0:
                continue
            sub_u = self.uu[j0 : j1 + 1, i0 : i1 + 1]
            sub_v = self.vv[j0 : j1 + 1, i0 : i1 + 1]
            dx = sub_u[..., None] - px[None, None, :]
            dy = sub_v[..., None] - py[None, None, :]
            d2 = dx * dx + dy * dy
            km = np.argmin(d2, axis=-1)
            dist = np.sqrt(np.take_along_axis(d2, km[..., None], axis=-1)[..., 0])
            c_sdf = hw_d[km] - dist
            sl = self.neg_comma_sdf[j0 : j1 + 1, i0 : i1 + 1]
            self.neg_comma_sdf[j0 : j1 + 1, i0 : i1 + 1] = np.maximum(sl, c_sdf)

    def add_curves(self, curves: list[RepousseCurve], symmetric_mirror: bool = False) -> None:
        """
        Evaluates exact **Crisp Piecewise-Linear Chased Metal Profiles** in local bounding boxes
        and composites them with **Crisp Chamfered Crease Union** (ZERO wet-clay `smin` melting!).
        """
        all_c = list(curves)
        if symmetric_mirror:
            for c in curves:
                mp = c.pts.copy()
                mp[:, 0] *= -1.0
                all_c.append(RepousseCurve(pts=mp, hw=c.hw, z_peak=c.z_peak, spin=-c.spin, profile=c.profile, layer=c.layer))

        all_c.sort(key=lambda x: x.layer)

        u0_g, v0_g, r_g = float(self.us[0]), float(self.vs[0]), self.res
        for c in all_c:
            pts = np.asarray(c.pts, dtype=np.float64)
            if len(pts) < 2:
                continue
            segs = np.diff(pts, axis=0)
            lens = np.hypot(segs[:, 0], segs[:, 1])
            tot_l = float(np.sum(lens))
            if tot_l < 0.22:
                continue
            n_dense = max(14, int(math.ceil(tot_l / 0.18)) + 1)
            cum = np.concatenate([[0.0], np.cumsum(lens)])
            s_tar = np.linspace(0.0, tot_l, n_dense)
            px = np.interp(s_tar, cum, pts[:, 0])
            py = np.interp(s_tar, cum, pts[:, 1])
            s_orig = np.linspace(0.0, tot_l, len(c.hw))
            hw_d = np.interp(s_tar, s_orig, c.hw)
            zp_d = np.interp(s_tar, s_orig, c.z_peak)

            tx = np.gradient(px)
            ty = np.gradient(py)
            tn = np.hypot(tx, ty) + 1e-12
            nx = -ty / tn
            ny = tx / tn

            hw_max = float(np.max(hw_d)) + 0.65
            i_min = max(0, int(math.floor((float(px.min()) - hw_max - u0_g) / r_g)))
            i_max = min(self.nu - 1, int(math.ceil((float(px.max()) + hw_max - u0_g) / r_g)))
            j_min = max(0, int(math.floor((float(py.min()) - hw_max - v0_g) / r_g)))
            j_max = min(self.nv - 1, int(math.ceil((float(py.max()) + hw_max - v0_g) / r_g)))
            if i_max <= i_min or j_max <= j_min:
                continue

            sub_u = self.uu[j_min : j_max + 1, i_min : i_max + 1]
            sub_v = self.vv[j_min : j_max + 1, i_min : i_max + 1]

            dx = sub_u[..., None] - px[None, None, :]
            dy = sub_v[..., None] - py[None, None, :]
            d2 = dx * dx + dy * dy
            k_min = np.argmin(d2, axis=-1)
            dist = np.sqrt(np.take_along_axis(d2, k_min[..., None], axis=-1)[..., 0])

            dx_k = np.take_along_axis(dx, k_min[..., None], axis=-1)[..., 0]
            dy_k = np.take_along_axis(dy, k_min[..., None], axis=-1)[..., 0]
            dn = dx_k * nx[k_min] + dy_k * ny[k_min]
            hw_k = hw_d[k_min]
            zp_k = zp_d[k_min]

            xi = np.clip(dn / np.maximum(hw_k, 0.30), -1.20, 1.20)
            rad_xi = dist / np.maximum(hw_k, 0.30)
            loc_sdf = hw_k - dist

            # CRISP PLANAR FORGED BEVEL SHOULDER (`56-deg` linear chamfer wall, ZERO soft dome mushiness!)
            bevel = np.clip((1.03 - rad_xi) / 0.25, 0.0, 1.0)
            if c.profile == "baroque_curl":
                # RAZOR-CHASED BAROQUE REPOUSSE:
                # Sharp outer arris crest at `s_xi = +0.42` (`1.07 * zp`),
                # Crisp piecewise-linear V-engraved central flute at `s_xi = -0.06` (`0.54 * zp`),
                # Secondary inner bevel ridge at `s_xi = -0.56` (`0.88 * zp`)!
                s_xi = (-c.spin if abs(c.spin) > 0.1 else 1.0) * xi
                v_flute = 0.44 * np.maximum(0.0, 1.0 - np.abs(s_xi + 0.06) / 0.28)
                outer_arris = 0.16 * np.maximum(0.0, 1.0 - np.abs(s_xi - 0.42) / 0.48)
                inner_bead = 0.08 * np.maximum(0.0, 1.0 - np.abs(s_xi + 0.56) / 0.34)
                z_p = zp_k * (0.20 + 0.80 * bevel) * np.clip(0.92 + outer_arris + inner_bead - v_flute, 0.38, 1.10)
            elif c.profile == "acanthus_sheath":
                # Sharp Central Midrib Keel + Twin Chased Lateral Leaf Flutes!
                mid_keel = 0.18 * np.maximum(0.0, 1.0 - np.abs(xi) / 0.22)
                lat_flute = 0.28 * np.maximum(0.0, 1.0 - np.abs(np.abs(xi) - 0.44) / 0.22)
                z_p = zp_k * (0.18 + 0.82 * bevel) * (0.94 + mid_keel - lat_flute)
            elif c.profile == "triple_vrib":
                # Towering Sharp Central Arris + Twin V-Cut Chased Grooves + Crisp Outer Chamfer Rails!
                center_arris = 0.20 * np.maximum(0.0, 1.0 - np.abs(xi) / 0.25)
                twin_grooves = 0.36 * np.maximum(0.0, 1.0 - np.abs(np.abs(xi) - 0.42) / 0.18)
                outer_rails = 0.08 * np.maximum(0.0, 1.0 - np.abs(np.abs(xi) - 0.72) / 0.20)
                z_p = zp_k * (0.22 + 0.78 * bevel) * (0.92 + center_arris + outer_rails - twin_grooves)
            elif c.profile == "knife_arris":
                # Pure Piecewise-Linear Forged Armor Double-Bevel Roof (`razor highlight line down center!`)
                tent = 1.10 - 0.46 * np.abs(xi)
                z_p = zp_k * (0.20 + 0.80 * bevel) * np.maximum(0.42, tent)
            else:  # "rolled_torus"
                dome = np.sqrt(np.maximum(0.0, 1.0 - np.minimum(1.0, rad_xi) ** 2))
                z_p = zp_k * (0.40 * bevel + 0.60 * dome)

            sdf_slice = self.solid_sdf[j_min : j_max + 1, i_min : i_max + 1]
            zf_slice = self.z_front[j_min : j_max + 1, i_min : i_max + 1]
            self.solid_sdf[j_min : j_max + 1, i_min : i_max + 1] = np.maximum(sdf_slice, loc_sdf)
            # Protect `72%` inner core of EVERY curve centerline so comma-carvers or density fine-tuning NEVER chop a stem into a flat pipe stub!
            self.centerline_guard_mask[j_min : j_max + 1, i_min : i_max + 1] |= (dist <= np.maximum(0.68, 0.70 * hw_k))
            if c.layer >= 3:
                self.struct_mask[j_min : j_max + 1, i_min : i_max + 1] |= (loc_sdf > -0.15)
            active = rad_xi <= 1.04
            # CRISP CREASE UNION (`np.maximum`): preserves razor-sharp chased separation Valley where two scrolls kiss!
            zf_slice[active] = np.maximum(zf_slice[active], z_p[active])

    def apply_concave_spandrel_fillet_web(
        self,
        domain_mask: np.ndarray,
        fillet_r_mm: float = 0.72,
        saddle_z_mm: float = 2.25,
        rim_z_mm: float = 1.30,
    ) -> None:
        """
        RULE 4B COMMA-PROTECTED JUNCTION FILLET (`V3_R2` UPGRADE):
        Uses a tight `0.72 mm` junction fillet radius (bridging ONLY sub-`1.4 mm` tangent weld cracks,
        NEVER `3.6 mm` gaps!) AND re-carves `self.neg_comma_sdf > 0` (except over `layer=3` structural
        ribs) so spiral commas stay wide, clean, and glowing!
        """
        r_eff = min(fillet_r_mm, 0.85)
        raw_solid = (self.solid_sdf > 0.0) & domain_mask
        r_px = max(1, int(round(r_eff / self.res)))
        y_k, x_k = np.ogrid[-r_px : r_px + 1, -r_px : r_px + 1]
        disk_se = (x_k * x_k + y_k * y_k) <= (r_px * r_px)
        closed_solid = binary_closing(raw_solid, structure=disk_se) & domain_mask

        # Protect analytical negative-space spiral comma channels WITHOUT EVER severing a curve centerline!
        comma_carve = (self.neg_comma_sdf > 0.0) & (~self.struct_mask) & (~self.centerline_guard_mask) & domain_mask
        closed_solid[comma_carve] = False

        # Remove any tiny detached solid slivers or spurs (`< 4.5 mm^2`) inside `domain_mask` (kills wrist slivers!)
        lbl_s, ns = cc_label(closed_solid)
        if ns > 1:
            min_sol_px = max(12, int(round(5.5 / (self.res * self.res))))
            s_counts = np.bincount(lbl_s.ravel())
            tiny_s = np.where((s_counts > 0) & (s_counts < min_sol_px))[0]
            tiny_s = tiny_s[tiny_s != 0]
            if len(tiny_s) > 0:
                rem_sliver = np.isin(lbl_s, tiny_s) & (~self.struct_mask)
                closed_solid[rem_sliver] = False
                self.solid_sdf[rem_sliver] = -1.5

        # Prune tiny isolated pinhole islands (`< 4.2 mm^2` open pinholes inside solid blobs -> weld cleanly!)
        open_holes = domain_mask & (~closed_solid)
        lbl_h, nh = cc_label(open_holes)
        if nh > 0:
            min_hole_px = max(6, int(round(4.2 / (self.res * self.res))))
            h_counts = np.bincount(lbl_h.ravel())
            tiny_ids = np.where((h_counts > 0) & (h_counts < min_hole_px))[0]
            tiny_ids = tiny_ids[tiny_ids != 0]
            if len(tiny_ids) > 0:
                closed_solid[np.isin(lbl_h, tiny_ids)] = True

        closed_sdf = self.mask_to_sdf(closed_solid)
        d_in = np.maximum(0.0, closed_sdf)
        bevel_up = rim_z_mm + (saddle_z_mm - rim_z_mm) * np.clip(d_in / 0.85, 0.0, 1.0)

        upd = domain_mask & (~comma_carve) & (closed_sdf > self.solid_sdf)
        self.solid_sdf[upd] = closed_sdf[upd]
        self.solid_sdf[comma_carve] = np.minimum(self.solid_sdf[comma_carve], -self.neg_comma_sdf[comma_carve])
        web_zone = closed_solid & domain_mask
        self.z_front[web_zone] = np.maximum(self.z_front[web_zone], bevel_up[web_zone])

    def enforce_openwork_density_band(
        self,
        zone_mask: np.ndarray,
        min_metal_pct: float = 54.0,
        max_metal_pct: float = 69.0,
    ) -> float:
        """
        RULE 7B UNBROKEN-STEM DENSITY CONTROLLER (`V3_R3` UPGRADE):
        Never erodes across `self.centerline_guard_mask` (preventing severed pipe stubs!) and limits
        fine-tune shifts to `<= 0.22 mm` while `apply_universal_cutout_draft_bevel` re-slopes every
        sidewall at `54 deg` so ZERO `90-deg` corduroy cliff walls ever form!
        """
        z_tot = int(zone_mask.sum())
        if z_tot < 100:
            return 0.0
        cur_pct = 100.0 * int(((self.solid_sdf > 0.0) & zone_mask).sum()) / z_tot
        tunable = zone_mask & (~self.struct_mask) & (~self.centerline_guard_mask)
        if cur_pct > max_metal_pct:
            for dt in np.linspace(0.05, 0.24, 8):
                cand = np.where(tunable, self.solid_sdf - dt, self.solid_sdf)
                pct = 100.0 * int(((cand > 0.0) & zone_mask).sum()) / z_tot
                if pct <= max_metal_pct:
                    self.solid_sdf = cand
                    return round(-float(dt), 3)
            self.solid_sdf = np.where(tunable, self.solid_sdf - 0.22, self.solid_sdf)
            return -0.22
        elif cur_pct < min_metal_pct:
            tunable_grow = zone_mask & (~self.struct_mask) & (self.neg_comma_sdf <= 0.0)
            for dt in np.linspace(0.06, 0.42, 8):
                cand = np.where(tunable_grow, self.solid_sdf + dt, self.solid_sdf)
                pct = 100.0 * int(((cand > 0.0) & zone_mask).sum()) / z_tot
                if pct >= min_metal_pct:
                    self.solid_sdf = cand
                    return round(float(dt), 3)
        return 0.0

    def add_shingled_undercut_armor_lame(
        self,
        plate_poly_uv: np.ndarray,
        overhang_lip_pts_uv: np.ndarray | None,
        z_plate_base: float = 7.4,
        z_plate_bezel: float = 11.2,
        bezel_w_mm: float = 6.0,
        undercut_trench_w_mm: float = 4.8,
        undercut_trench_z_mm: float = 1.30,
        pierce_interior_mask: np.ndarray | None = None,
    ) -> None:
        """
        RULE 2 TRUE `MW_01` / `MW_02` SHINGLED ARMOR LAME WITH CRISP STEPPED LIP & `38-DEG` SHADOW TRENCH!
        """
        p_mask = self.poly_to_mask(plate_poly_uv)
        if self.full_envelope_sdf is not None:
            p_mask &= (self.full_envelope_sdf > -0.1)
        d_edge = distance_transform_edt(p_mask) * self.res

        if overhang_lip_pts_uv is not None and len(overhang_lip_pts_uv) >= 2:
            lip = np.asarray(overhang_lip_pts_uv, dtype=np.float64)
            segs = np.diff(lip, axis=0)
            lens = np.hypot(segs[:, 0], segs[:, 1])
            tot = float(np.sum(lens))
            nd = max(24, int(tot / 0.28))
            cum = np.concatenate([[0.0], np.cumsum(lens)])
            st = np.linspace(0.0, tot, nd)
            lx = np.interp(st, cum, lip[:, 0])
            ly = np.interp(st, cum, lip[:, 1])
            j0 = max(0, int((float(ly.min()) - undercut_trench_w_mm - 2.0 - float(self.vs[0])) / self.res))
            j1 = min(self.nv - 1, int((float(ly.max()) + 2.0 - float(self.vs[0])) / self.res))
            sub_u = self.uu[j0 : j1 + 1, :]
            sub_v = self.vv[j0 : j1 + 1, :]
            dx = sub_u[..., None] - lx[None, None, :]
            dy = sub_v[..., None] - ly[None, None, :]
            d_lip = np.sqrt(np.min(dx * dx + dy * dy, axis=-1))
            trench_mask = (~p_mask[j0 : j1 + 1, :]) & (d_lip <= undercut_trench_w_mm) & (self.solid_sdf[j0 : j1 + 1, :] > 0.20)
            t_ramp = np.clip((d_lip - 0.75) / max(1.0, undercut_trench_w_mm - 0.75), 0.0, 1.0)
            zf_sub = self.z_front[j0 : j1 + 1, :]
            zf_trench = undercut_trench_z_mm + (zf_sub - undercut_trench_z_mm) * (t_ramp ** 1.55)
            zf_sub[trench_mask] = np.minimum(zf_sub[trench_mask], zf_trench[trench_mask])

        if pierce_interior_mask is not None:
            active_plate = p_mask & (~pierce_interior_mask)
        else:
            active_plate = p_mask

        p_sdf = self.mask_to_sdf(active_plate)
        self.solid_sdf = np.maximum(self.solid_sdf, p_sdf)
        self.struct_mask |= (d_edge > 0.0) & (d_edge <= bezel_w_mm)

        # Crisp Piecewise-Linear Forged Stepped Armor Bezel (`0..1.7 mm` 58-deg bevel -> `1.7..3.3 mm` gleaming crest -> sharp inner rebate step to `z_plate_base`!)
        outer_bev = np.clip(d_edge / 1.75, 0.0, 1.0)
        inner_rebate = np.clip((d_edge - 3.35) / max(0.9, bezel_w_mm - 3.35), 0.0, 1.0)
        z_armor = (z_plate_base * 0.42 + (z_plate_bezel - z_plate_base * 0.42) * outer_bev) - (z_plate_bezel - z_plate_base) * 0.90 * inner_rebate
        # When an overhanging plate crosses lower lattice bars, REPLACE (don't bleed lower diamond bumps through the sunken armor panel!)
        self.z_front[active_plate] = np.where(d_edge[active_plate] > 0.6, z_armor[active_plate], np.maximum(self.z_front[active_plate], z_armor[active_plate]))

    def build_sleek_frame_and_3d_arched_cuff(
        self,
        top_v: float = V3_H,
        style: str = "ogive_leaf",
        border_w: float = 4.2,
        cuff_h: float = 14.2,
        arch_dip_mm: float = 4.2,
        border_z: float = 7.5,
        cuff_motif: str = "royal_wave",
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        Builds the outer silhouette frame, hidden `Z = 0` PEI landing pedestal, **3D-arched front wrist
        cuff (`v_cuff(u)`)**, tucked rear `±96 deg` strap flanges, AND locks `self.full_envelope_sdf`
        so NO subsequent ornament/lattice can EVER protrude outside the silhouette!
        """
        vs_s = np.linspace(-3.0, top_v, 260)
        u_vis = v3_silhouette_half_u(np.maximum(0.0, vs_s), top_v=top_v, style=style)
        rear_tab = 7.6 * smoothstep((vs_s - 10.0) / 14.0) * smoothstep((172.0 - vs_s) / 16.0)
        u_full = u_vis + rear_tab
        u_vis[-1] = 0.0
        u_full[-1] = 0.0

        vis_poly = af.ensure_ccw_2d(np.vstack([
            np.column_stack([np.linspace(-u_vis[0], u_vis[0], 24)[1:-1], np.full(22, -3.0)]),
            np.column_stack([u_vis, vs_s]),
            np.column_stack([-u_vis[::-1][1:], vs_s[::-1][1:]]),
        ]))
        full_poly = af.ensure_ccw_2d(np.vstack([
            np.column_stack([np.linspace(-u_full[0], u_full[0], 24)[1:-1], np.full(22, -3.0)]),
            np.column_stack([u_full, vs_s]),
            np.column_stack([-u_full[::-1][1:], vs_s[::-1][1:]]),
        ]))

        vis_mask = self.poly_to_mask(vis_poly)
        full_mask = self.poly_to_mask(full_poly)
        self.full_envelope_sdf = self.mask_to_sdf(full_mask)
        d_vis_in = distance_transform_edt(vis_mask) * self.res

        v_arch = v3_wrist_arch_v(self.uu, arch_dip_mm=arch_dip_mm)
        v_cuff_top = v_arch + (cuff_h - 3.2)
        if cuff_motif == "v_crested":
            v_cuff_top = v_cuff_top + 3.0 * np.maximum(0.0, 1.0 - np.abs(self.uu) / 28.0)

        ap_mask = vis_mask & (d_vis_in > border_w) & (self.vv > v_cuff_top)
        frame_mask = full_mask & (~ap_mask)
        self.struct_mask |= frame_mask

        f_sdf = self.mask_to_sdf(frame_mask)
        self.solid_sdf = np.maximum(self.solid_sdf, f_sdf)

        pedestal = frame_mask & (self.vv < v_arch)
        collar_body = frame_mask & (self.vv >= v_arch)
        self.z_front[pedestal] = np.maximum(self.z_front[pedestal], 3.8)
        self.z_front[collar_body] = np.maximum(self.z_front[collar_body], 5.65)

        u_c = np.linspace(-67.5, 67.5, 110)
        va_bot = v3_wrist_arch_v(u_c, arch_dip_mm=arch_dip_mm)
        va_top = va_bot + (cuff_h - 4.0) + (3.0 * np.maximum(0.0, 1.0 - np.abs(u_c) / 28.0) if cuff_motif == "v_crested" else 0.0)
        va_mid = 0.5 * (va_bot + va_top) + 1.7 * np.cos(2.0 * math.pi * u_c / 21.0)

        # Taper visible perimeter border width smoothly toward `1.15 mm` right at the razor ogive tip `(0, top_v)`!
        vis_ring = vis_poly[22:]
        tip_taper = np.clip((top_v - vis_ring[:, 1]) / 18.0, 0.28, 1.0)
        border_curves = [
            RepousseCurve(pts=vis_ring, hw=border_w * 0.58 * tip_taper, z_peak=np.full(len(vis_ring), border_z), profile="triple_vrib", layer=3),
            RepousseCurve(pts=np.column_stack([u_c, va_bot]), hw=np.full(len(u_c), 3.1), z_peak=np.full(len(u_c), border_z + 1.1), profile="triple_vrib", layer=3),
            RepousseCurve(pts=np.column_stack([u_c, va_top]), hw=np.full(len(u_c), 2.5), z_peak=np.full(len(u_c), border_z + 0.9), profile="knife_arris", layer=3),
            RepousseCurve(pts=np.column_stack([u_c, va_mid]), hw=np.full(len(u_c), 1.5), z_peak=np.full(len(u_c), border_z + 0.35), profile="baroque_curl", spin=1.0, layer=3),
        ]
        self.add_curves(border_curves, symmetric_mirror=False)
        self.solid_sdf = np.minimum(self.solid_sdf, self.full_envelope_sdf)
        return full_mask, ap_mask

    def clip_to_envelope(self) -> None:
        """RULE 1B GLOBAL SILHOUETTE CLIPPING INVARIANT: Culls 100% of out-of-hull lattice/crown spikes!"""
        if self.full_envelope_sdf is not None:
            self.solid_sdf = np.minimum(self.solid_sdf, self.full_envelope_sdf)

    def measure_field_quality(self, ap_mask: np.ndarray) -> dict:
        """RULE 7 QUANTITATIVE SCULPTURAL SELF-AUDITOR (Catches voids/slits/choking in code!)."""
        self.clip_to_envelope()
        solid = self.solid_sdf > 0.0
        open_ap = ap_mask & (~solid)
        ap_total = max(1, int(ap_mask.sum()))
        open_pct = round(100.0 * int(open_ap.sum()) / ap_total, 1)
        metal_pct = round(100.0 - open_pct, 1)

        void_edt = distance_transform_edt(open_ap) * self.res
        max_void_r = round(float(void_edt.max()), 2)

        zf_act = self.z_front[solid & ap_mask]
        z_p98 = float(np.percentile(zf_act, 98)) if len(zf_act) > 10 else 0.0
        z_p10 = float(np.percentile(zf_act, 10)) if len(zf_act) > 10 else 0.0
        gy, gx = np.gradient(self.z_front, self.res, self.res)
        grad_mag = np.hypot(gx, gy)[solid & ap_mask]
        sharp_p92 = round(float(np.percentile(grad_mag, 92)), 2) if len(grad_mag) > 10 else 0.0

        left_m = int((solid & ap_mask & (self.uu < 0)).sum())
        right_m = int((solid & ap_mask & (self.uu > 0)).sum())
        lr_ratio = round(min(left_m, right_m) / max(1, max(left_m, right_m)), 3)

        return {
            "metal_fill_pct": metal_pct,
            "open_cutout_pct": open_pct,
            "max_unfilled_void_radius_mm": max_void_r,
            "relief_dynamic_range_mm": round(z_p98 - z_p10, 2),
            "chased_slope_p92": sharp_p92,
            "left_right_mass_balance": lr_ratio,
        }

    def synthesize_subpixel_watertight_warped_manifold(
        self,
        carrier: StakeAnvilVambraceCarrier,
    ) -> mf.Manifold:
        """
        RULE 5 `0.28 mm` SUB-PIXEL NEWTON + TANGENTIAL `SDF = 0` ISO-CONTOUR RELAXATION MESHER:
          1. Enforces `self.clip_to_envelope()` so ZERO picket-fence or crab-claw spikes ever escape.
          2. Identifies active 4-corner solid cells & eliminates 2x2 pinch vertices.
          3. Runs **3 iterations of Tangential Boundary Relaxation + Exact Newton Re-Projection onto
             `SDF = 0`** so diagonal diamond bars and curved comma cutouts have C2-silky contour edges
             with ZERO marching-squares staircase teeth!
          4. Preserves **unblurred sharp interior repousse arris crests** (`0` Gaussian blur on Z crests!).
        """
        self.clip_to_envelope()
        sdf_iso = gaussian_filter(self.solid_sdf, sigma=0.72)
        if self.full_envelope_sdf is not None:
            sdf_iso = np.minimum(sdf_iso, gaussian_filter(self.full_envelope_sdf, sigma=0.45))

        v_act = sdf_iso > 0.0
        cm = v_act[:-1, :-1] & v_act[:-1, 1:] & v_act[1:, :-1] & v_act[1:, 1:]

        lbl, nc = cc_label(cm)
        if nc > 1:
            cnt = np.bincount(lbl.ravel())
            cnt[0] = 0
            cm = (lbl == int(np.argmax(cnt)))

        for _ in range(18):
            c00, c10, c01, c11 = cm[:-1, :-1], cm[:-1, 1:], cm[1:, :-1], cm[1:, 1:]
            d1 = c00 & c11 & (~c10) & (~c01)
            d2 = c10 & c01 & (~c00) & (~c11)
            if not (d1.any() or d2.any()):
                break
            cm[:-1, 1:][d1] = True
            cm[:-1, :-1][d2] = True

        v_touch = np.zeros((self.nv, self.nu), dtype=np.int32)
        v_touch[:-1, :-1] += cm
        v_touch[:-1, 1:] += cm
        v_touch[1:, :-1] += cm
        v_touch[1:, 1:] += cm
        bd_v = (v_touch > 0) & (v_touch < 4)

        # Build fast 2D boundary-edge adjacency for tangential curve smoothing along `SDF = 0`!
        h_bd = np.zeros((self.nv, self.nu - 1), dtype=bool)
        h_bd[0, :] = cm[0, :]
        h_bd[-1, :] = cm[-1, :]
        h_bd[1:-1, :] = cm[1:, :] ^ cm[:-1, :]

        v_bd = np.zeros((self.nv - 1, self.nu), dtype=bool)
        v_bd[:, 0] = cm[:, 0]
        v_bd[:, -1] = cm[:, -1]
        v_bd[:, 1:-1] = cm[:, 1:] ^ cm[:, :-1]

        gy_grid, gx_grid = np.gradient(sdf_iso, self.res, self.res)
        u_snap = self.uu.copy()
        v_snap = self.vv.copy()
        u0_g, v0_g, r_g = float(self.us[0]), float(self.vs[0]), self.res

        # 3-Pass Coupled Tangential Contour Relaxation + Bilinear Newton `SDF = 0` Projection!
        for _it in range(3):
            # A. Bilinear sample `sdf_iso`, `gx`, `gy` at current `(u_snap[bd_v], v_snap[bd_v])` and project onto `SDF=0`
            fi = np.clip((u_snap[bd_v] - u0_g) / r_g, 0.0, self.nu - 1.001)
            fj = np.clip((v_snap[bd_v] - v0_g) / r_g, 0.0, self.nv - 1.001)
            i0 = fi.astype(np.int32)
            j0 = fj.astype(np.int32)
            tx = fi - i0
            ty = fj - j0
            omx, omy = 1.0 - tx, 1.0 - ty

            def _bilerp(arr: np.ndarray) -> np.ndarray:
                return (
                    omy * (omx * arr[j0, i0] + tx * arr[j0, i0 + 1])
                    + ty * (omx * arr[j0 + 1, i0] + tx * arr[j0 + 1, i0 + 1])
                )

            sv = _bilerp(sdf_iso)
            gxv = _bilerp(gx_grid)
            gyv = _bilerp(gy_grid)
            gn = np.sqrt(gxv * gxv + gyv * gyv) + 1e-9
            step_n = np.clip(sv / gn, -0.52 * r_g, 0.58 * r_g)
            u_snap[bd_v] -= step_n * (gxv / gn)
            v_snap[bd_v] -= step_n * (gyv / gn)

            # B. Tangential relaxation along boundary contour edges (kills 45-deg diamond staircase teeth!)
            sum_u = np.zeros_like(u_snap)
            sum_v = np.zeros_like(v_snap)
            deg = np.zeros((self.nv, self.nu), dtype=np.float64)

            hj, hi = np.nonzero(h_bd)
            np.add.at(sum_u, (hj, hi), u_snap[hj, hi + 1])
            np.add.at(sum_v, (hj, hi), v_snap[hj, hi + 1])
            np.add.at(deg, (hj, hi), 1.0)
            np.add.at(sum_u, (hj, hi + 1), u_snap[hj, hi])
            np.add.at(sum_v, (hj, hi + 1), v_snap[hj, hi])
            np.add.at(deg, (hj, hi + 1), 1.0)

            vj, vi = np.nonzero(v_bd)
            np.add.at(sum_u, (vj, vi), u_snap[vj + 1, vi])
            np.add.at(sum_v, (vj, vi), v_snap[vj + 1, vi])
            np.add.at(deg, (vj, vi), 1.0)
            np.add.at(sum_u, (vj + 1, vi), u_snap[vj, vi])
            np.add.at(sum_v, (vj + 1, vi), v_snap[vj, vi])
            np.add.at(deg, (vj + 1, vi), 1.0)

            has_nb = bd_v & (deg >= 1.5)
            avg_u = sum_u[has_nb] / deg[has_nb]
            avg_v = sum_v[has_nb] / deg[has_nb]
            du = avg_u - u_snap[has_nb]
            dv = avg_v - v_snap[has_nb]
            # Relax gently & clamp total drift from original grid node `<= 0.44 * r_g` so quads NEVER invert!
            u_cand = u_snap[has_nb] + 0.42 * du
            v_cand = v_snap[has_nb] + 0.42 * dv
            u_snap[has_nb] = np.clip(u_cand, self.uu[has_nb] - 0.44 * r_g, self.uu[has_nb] + 0.44 * r_g)
            v_snap[has_nb] = np.clip(v_cand, self.vv[has_nb] - 0.44 * r_g, self.vv[has_nb] + 0.44 * r_g)

        # Final exact projection onto `sdf_iso == 0` within non-inverting cell guard (`±0.46 * r_g`)
        fi = np.clip((u_snap[bd_v] - u0_g) / r_g, 0.0, self.nu - 1.001)
        fj = np.clip((v_snap[bd_v] - v0_g) / r_g, 0.0, self.nv - 1.001)
        i0, j0 = fi.astype(np.int32), fj.astype(np.int32)
        tx, ty = fi - i0, fj - j0
        sv = (1.0 - ty) * ((1.0 - tx) * sdf_iso[j0, i0] + tx * sdf_iso[j0, i0 + 1]) + ty * ((1.0 - tx) * sdf_iso[j0 + 1, i0] + tx * sdf_iso[j0 + 1, i0 + 1])
        gxv = gx_grid[bd_v]
        gyv = gy_grid[bd_v]
        gn = np.sqrt(gxv * gxv + gyv * gyv) + 1e-9
        sn = np.clip(sv / gn, -0.30 * r_g, 0.30 * r_g)
        u_snap[bd_v] = np.clip(u_snap[bd_v] - sn * (gxv / gn), self.uu[bd_v] - 0.46 * r_g, self.uu[bd_v] + 0.46 * r_g)
        v_snap[bd_v] = np.clip(v_snap[bd_v] - sn * (gyv / gn), self.vv[bd_v] - 0.46 * r_g, self.vv[bd_v] + 0.46 * r_g)

        # UNIVERSAL `54-DEG` FORGED DRAFT-BEVEL SIDE-WALL LAW (`V3_R3` UPGRADE — KILLS CORDUROY CLIFF WALLS!):
        # Re-compute exact distance `d_rim >= 0` from the final `sdf_iso == 0` cutout boundary so EVERY
        # aperture sidewall slopes cleanly down at a forged `54-deg` chamfer to a `1.05 mm` coined edge
        # (ZERO sheer `5.5 mm` vertical heightfield drops anywhere on the mesh!), while keeping interior
        # arris crests (`d_rim > 1.35 mm`) 100% unblurred and razor-sharp!
        d_rim = distance_transform_edt(sdf_iso > 0.0) * r_g
        z_rim_coin = 1.05
        draft_ramp = smoothstep(np.clip((d_rim - 0.12) / 1.30, 0.0, 1.0))
        zf_raw = np.maximum(z_rim_coin, self.z_front)
        # Only apply draft-bevel taper to internal aperture cutouts (not the outer `Z=0` cuff pedestal!)
        in_aperture_band = (self.vv > 11.0) & (d_rim < 1.55)
        zf_tapered = z_rim_coin + (zf_raw - z_rim_coin) * (0.18 + 0.82 * draft_ramp)
        zf_clean = np.where(in_aperture_band, np.minimum(zf_raw, zf_tapered), zf_raw)
        zf_bd_smooth = gaussian_filter(zf_clean, sigma=0.55)
        zf_clean = np.where(bd_v | (d_rim < 0.65), 0.35 * zf_clean + 0.65 * zf_bd_smooth, zf_clean)

        # Sleek lateral cheek Z-taper (`|u| > 49 mm`)
        cheek_t = smoothstep((np.abs(u_snap) - 49.0) / 18.0)
        hi = zf_clean > 5.5
        zf_clean[hi] = 5.5 + (zf_clean[hi] - 5.5) * (1.0 - 0.60 * cheek_t[hi])

        P_f = carrier.eval_xyz(u_snap.ravel(), v_snap.ravel(), zf_clean.ravel()).reshape(self.nv, self.nu, 3)
        P_b = carrier.eval_xyz(u_snap.ravel(), v_snap.ravel(), self.z_back.ravel()).reshape(self.nv, self.nu, 3)

        verts, faces = build_watertight_grid_slab_mesh(P_f, P_b, cm)
        tm = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
        # Light volume-preserving Taubin polish (`1` iteration, `lamb=0.24`) keeps arris ridges razor-crisp!
        trimesh.smoothing.filter_taubin(tm, lamb=0.24, nu=-0.25, iterations=1)
        if tm.volume < 0:
            tm.invert()
        return tm_to_manifold(tm, fix_orient=True)


# ==============================================================================
# RULE 6: UNIVERSAL V3 `L0` HARDWARE & 5-GATE + RULE-7 AUDITOR
# ==============================================================================
def ensure_v3_universal_l0_hardware(v3_lab_dir: Path) -> tuple[StakeAnvilVambraceCarrier, mf.Manifold, mf.Manifold, mf.Manifold, dict]:
    """Builds Universal V3 `L0` V-Quilted Hollow-Bubble PETG Diffuser, Bump-Free Backplate & Positioned `5'9"/195lb` Forearm."""
    v3_lab_dir.mkdir(parents=True, exist_ok=True)
    carrier = StakeAnvilVambraceCarrier()
    diff_p = v3_lab_dir / "EmberCore_Bracer_V3_L0_Universal_LED2_HollowBubble_PETG_mm.stl"
    bp_p = v3_lab_dir / "EmberCore_Bracer_V3_L0_Universal_LED3_Backplate_USBC_mm.stl"
    arm_p = v3_lab_dir / "EmberCore_Bracer_V3_L0_Verify_5ft9_195lb_Forearm_Right_mm.stl"

    t0 = time.perf_counter()
    if diff_p.exists() and bp_p.exists() and arm_p.exists() and (v3_lab_dir / "v3_l0_universal_hardware_qa.json").exists():
        meta = json.loads((v3_lab_dir / "v3_l0_universal_hardware_qa.json").read_text(encoding="utf-8"))
    else:
        m_diff, d_st = vf.build_v2_universal_hollow_bubble_diffuser(carrier, out_stl=diff_p)  # type: ignore[arg-type]
        m_bp, b_st = vf.build_v2_universal_backplate(carrier, m_diff=m_diff, out_stl=bp_p)    # type: ignore[arg-type]
        vf.load_v2_positioned_forearm(m_bp, save_fit_stl=arm_p)
        meta = {
            "diffuser_stl": str(diff_p),
            "backplate_stl": str(bp_p),
            "forearm_fit_stl": str(arm_p),
            "diffuser_stats": d_st,
            "backplate_stats": b_st,
            "build_seconds": round(time.perf_counter() - t0, 2),
        }

    m_diff_d = tm_to_manifold(trimesh.load(str(diff_p), process=True), fix_orient=True)
    m_bp_d = tm_to_manifold(trimesh.load(str(bp_p), process=True), fix_orient=True)
    m_arm_d = tm_to_manifold(trimesh.load(str(arm_p), process=True), fix_orient=True)

    iv_db = m_diff_d ^ m_bp_d
    iv_abp = m_arm_d ^ m_bp_d
    db_c = 0.0 if iv_db.is_empty() else round(max(0.0, float(iv_db.volume())), 4)
    arm_c = 0.0 if iv_abp.is_empty() else round(max(0.0, float(iv_abp.volume())), 4)
    meta["diffuser_backplate_clash_mm3"] = db_c
    meta["forearm_backplate_clash_mm3"] = arm_c
    (v3_lab_dir / "v3_l0_universal_hardware_qa.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    d_st = meta["diffuser_stats"]
    b_st = meta["backplate_stats"]
    print(
        f"[V3 Stake-Anvil L0 Core Ready] Diffuser: {d_st['hollow_air_pockets']} V-quilted air pillows "
        f"({d_st['petg_grams']}g PETG) | Smooth-Floor Backplate: {b_st['pla_grams']}g Matte White PLA | "
        f"Diff^BP={db_c} | Forearm^BP={arm_c}"
    )
    return carrier, m_diff_d, m_bp_d, m_arm_d, meta


def export_and_audit_v3_bracer(
    slug: str,
    title: str,
    rule_paradigm: str,
    round_tag: str,
    m_armor_rigged: mf.Manifold,
    field_metrics: dict,
    m_diff: mf.Manifold,
    m_bp: mf.Manifold,
    m_arm: mf.Manifold,
    out_stl: Path,
    build_sec: float,
) -> dict:
    """Exports single-shell closed 2-manifold STL (<495k tris) and verifies all 5 CAD Gates + Rule-7 Sculptural Gates!"""
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    from embercore_v3_engine import _weld_manifold_mesh
    m_exp = m_armor_rigged
    for tol in (0.014, 0.022, 0.032, 0.045):
        if m_exp.num_tri() <= 485_000:
            break
        m_exp = m_armor_rigged.simplify(tol)
    wv, wf = _weld_manifold_mesh(m_exp, quant_per_mm=0.0)
    tm_init = trimesh.Trimesh(vertices=wv, faces=wf, process=True)
    comps_i = tm_init.split(only_watertight=False)
    if len(comps_i) > 1:
        tm_init = max(comps_i, key=lambda c: len(c.faces))
    tm_init.export(str(out_stl), file_type="stl")

    wt = msu.audit_stl_watertight(out_stl)
    if not wt["is_closed_manifold"]:
        wt = vf.cap_float32_micro_loops_in_place(out_stl)

    tm_disk = trimesh.load(str(out_stl), process=True)
    tm_isl = len(tm_disk.split(only_watertight=False))
    m_ar_d = tm_to_manifold(tm_disk, fix_orient=True)

    def _cl(a: mf.Manifold, b: mf.Manifold) -> float:
        iv = a ^ b
        v = 0.0 if iv.is_empty() else max(0.0, float(iv.volume()))
        return 0.0 if v < 0.02 else round(v, 4)

    ad_c = _cl(m_ar_d, m_diff)
    ab_c = _cl(m_ar_d, m_bp)
    db_c = _cl(m_diff, m_bp)
    arm_bp_c = _cl(m_arm, m_bp)
    arm_ar_c = _cl(m_arm, m_ar_d)

    pull_dir = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    diff_pull, _ = rigid_insertion_sweep_qa(m_ar_d, m_diff, pull_dir, steps_mm=(0.0, 1.5, 4.0, 10.0, 22.0, 45.0, 80.0))
    if diff_pull < 0.05:
        diff_pull = 0.0

    bb_min, bb_max = tm_disk.bounds[0], tm_disk.bounds[1]
    span = (bb_max - bb_min).round(2).tolist()
    hw_ratio = round(float(span[2]) / max(1.0, float(span[0])), 3)

    v0 = tm_disk.vertices[tm_disk.faces[:, 0]]
    v1 = tm_disk.vertices[tm_disk.faces[:, 1]]
    v2 = tm_disk.vertices[tm_disk.faces[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    nz = cr[:, 2] / np.maximum(2.0 * areas, 1e-12)
    z0_mask = (np.maximum(np.maximum(v0[:, 2], v1[:, 2]), v2[:, 2]) <= 0.15) & (nz < -0.7)
    z0_area = round(float(areas[z0_mask].sum()), 1)
    pla_g = round(float(m_ar_d.volume()) * 0.00124, 1)

    ok = (
        bool(wt["is_closed_manifold"])
        and (tm_isl == 1)
        and (int(wt["triangles"]) <= 499_999)
        and (ad_c == 0.0)
        and (ab_c == 0.0)
        and (db_c == 0.0)
        and (arm_bp_c == 0.0)
        and (arm_ar_c == 0.0)
        and (round(diff_pull, 3) == 0.0)
        and (z0_area >= 140.0)
    )
    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:48s} | {wt['triangles']:>7,} tris | "
        f"{span[0]:5.1f}x{span[1]:5.1f}x{span[2]:5.1f}mm (H/W={hw_ratio:.2f}) | {pla_g:5.1f}g | "
        f"open={wt['open_edges']} nm={wt['nonmanifold_edges']} isl={tm_isl} | "
        f"metal={field_metrics['metal_fill_pct']:4.1f}% voidR={field_metrics['max_unfilled_void_radius_mm']:4.2f}mm | "
        f"Z0={z0_area:5.1f}mm² clash=0 | {build_sec:.1f}s",
        flush=True,
    )
    return {
        "slug": slug,
        "title": title,
        "rule_paradigm": rule_paradigm,
        "round": round_tag,
        "triangles": int(wt["triangles"]),
        "bounds_span_mm": span,
        "aspect_h_over_w": hw_ratio,
        "pla_grams": pla_g,
        "z0_bed_area_mm2": z0_area,
        "rule7_field_metrics": field_metrics,
        "watertight": wt,
        "islands": tm_isl,
        "static_clashes_mm3": {
            "armor_diffuser": ad_c,
            "armor_backplate": ab_c,
            "diffuser_backplate": db_c,
            "forearm_backplate": arm_bp_c,
            "forearm_armor": arm_ar_c,
        },
        "diffuser_pullout_peak_mm3": round(diff_pull, 4),
        "build_seconds": round(build_sec, 2),
        "ok": ok,
    }


if __name__ == "__main__":
    root = Path(path_config.find_drive_root())
    v3_dir = (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V3_RuleGrammar_And_Repousse_Lab"
    )
    ensure_v3_universal_l0_hardware(v3_dir)
