#!/usr/bin/env python3
"""
EmberCore Programmatic Bracer Forge & Universal L0 3-Layer Chassis (`embercore_bracer_forge.py`)
================================================================================================
Zero-Tripo programmatic cosplay bracer engine combining:
  - `SculptedForearmCarrier`: C-infinity anatomical dorsal forearm surface (`245 mm` upright P2S height,
    `-Y` dorsal show crest, `+Y` open volar channel) with wrist comfort flare, athletic wrist-waist
    sculpt pinch, brachioradialis muscular swell, 3D dorsal elbow-coronet kick, and lateral wing flare.
  - **Universal Interchangeable `L0` Core Hardware** (print ONCE, swap across ALL 7+ bracer styles!):
      1. `EmberCore_Bracer_L0_Universal_LED2_HollowBubble_PETG_mm.stl`:
         4-Interface Hollow-Bubble PETG Optical Diffuser (`Air -> 0.82mm PETG -> 1.44mm Sealed Quilted
         Air-Lens Pillows -> 0.82mm Micro-Fluted PETG -> Air`, `0.0000 mm^3` static & `+Y` drop-in clash!).
      2. `EmberCore_Bracer_L0_Universal_LED3_Backplate_USBC_mm.stl`:
         100% Smooth-Floor Matte White Reflector Chamber (ZERO zip-tie bumps blocking dense LED packing!),
         drop-in Adafruit Sparkle Motion Mini (#6160) bay, `16.0 x 9.5 mm` upward elbow USB-C exit,
         `'0'` mode button access window, bottom Mechanical Toe-Hook, and 2x Flush Countersunk M3 Bosses.
  - `apply_universal_l0_armor_rig`: Automatically equips ANY programmatic `LED_1` outer armor shell with:
      - Flat `Z = 0.0 mm` upright PEI build-plate landing rim (`0` show-face supports!),
      - 4x Recessed `1-Inch` (`27.8 x 3.8 mm`) `45-deg` Diamond-Tip Rear-Flange Strap Slots,
      - 2x Upper Lateral Captive M3 Hex-Nut Traps (strictly in solid side rails -> `0.0%` light blocked!),
      - Bottom Mechanical Toe-Hook Mortise tucked inside the solid wrist cuff,
      - Exact `0.0000 mm^3` clearance against `LED_2`, `LED_3`, and `Adult_Male_5ft9_195lb_Forearm_Right_mm.stl`.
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
from scipy.ndimage import binary_erosion, distance_transform_edt, gaussian_filter, label as cc_label
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_flat_filigree_panel_study as ff
import cap_primitives_lib as cp
import embercore_armor_forge as af
from embercore_v3_engine import (
    build_prism_from_rings,
    export_watertight_manifold,
    make_backplate_m3_boss_and_countersink,
    make_captive_m3_hex_nut_trap_cutter,
    make_sparkle_mini_cradle_and_usbc_port,
    rigid_insertion_sweep_qa,
    smoothstep,
    tm_to_manifold,
)
import manifold_seal_utils as msu
import path_config

BRACER_H = 245.0
ARC_REF_R = 52.0  # u (mm) -> theta (rad) = u / 52.0 (`u = ±78.0` -> `±86.0 deg`, `u = ±83.5` -> `±92.0 deg`)


# ==============================================================================
# 1. C-INFINITY SCULPTED ANATOMICAL FOREARM CARRIER (`-Y` DORSAL SHOW FACE)
# ==============================================================================
@dataclass
class SculptedForearmCarrier(af.CarrierSurface):
    """
    Maps flat design coordinates `(u, v, z)`:
      - `u in [-86 .. +86] mm` : circumferential arc (`u = 0` dead-center dorsal spine `-Y`, `+u` -> `+X`, `-u` -> `-X`)
      - `v in [0 .. 245] mm`   : axial height (`v = 0` flat wrist cuff bottom, `v = 245` pointed elbow spire apex)
      - `z` (mm)               : exact outward surface-normal offset (`z >= 0` = LED_1 Armor, `z < 0` = LED_2 / LED_3)
    """
    height_mm: float = BRACER_H
    rx_wrist: float = 46.2      # Leaves >= 70.8 mm clear inner wear width inside LED_3 at wrist!
    ry_wrist: float = 38.0
    rx_upper: float = 59.8      # Leaves >= 98+ mm clear inner wear width at muscular upper forearm!
    ry_upper: float = 49.5
    wrist_flare_mm: float = 3.2
    waist_pinch_mm: float = 2.0
    muscle_swell_mm: float = 2.6
    elbow_dorsal_kick_mm: float = 9.5
    wing_lat_flare_mm: float = 6.8
    arc_ref_r: float = ARC_REF_R

    def _radial_fields(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        t = np.clip(v / self.height_mm, -0.15, 1.15)
        theta = u / self.arc_ref_r
        ct = np.cos(theta)
        st2 = np.sin(theta) ** 2

        # 1. Base linear anatomical taper
        rx = self.rx_wrist + (self.rx_upper - self.rx_wrist) * np.clip(t / 0.84, 0.0, 1.08)
        ry = self.ry_wrist + (self.ry_upper - self.ry_wrist) * np.clip(t / 0.84, 0.0, 1.08)

        # 2. Smooth C-inf lower wrist comfort bell (`v = 0..34 mm`)
        wf = smoothstep((0.14 - t) / 0.14)
        rx = rx + self.wrist_flare_mm * wf
        ry = ry + 0.72 * self.wrist_flare_mm * wf

        # 3. Athletic outer wrist-waist pinch (`v ~ 46 mm`) + brachioradialis belly swell (`v ~ 142 mm`)
        waist = np.exp(-0.5 * ((v - 46.0) / 21.0) ** 2)
        swell = np.exp(-0.5 * ((v - 142.0) / 42.0) ** 2)
        rx = rx - self.waist_pinch_mm * waist + self.muscle_swell_mm * swell
        ry = ry - 0.75 * self.waist_pinch_mm * waist + 0.80 * self.muscle_swell_mm * swell

        # 4. 3D Dorsal Elbow-Coronet Outward Kick (`v > 172 mm`, centered on dorsal crest `theta ~ 0`)
        ek_v = smoothstep((v - 170.0) / 75.0) ** 1.35
        ek_u = np.maximum(0.0, ct) ** 1.8
        ry = ry + self.elbow_dorsal_kick_mm * ek_v * ek_u

        # 5. Sweeping Lateral Upper Wing-Horn Flare (`v in 148..228 mm`, lateral flanks `sin^2(theta)`)
        wf_v = np.exp(-0.5 * ((v - 188.0) / 30.0) ** 2)
        rx = rx + self.wing_lat_flare_mm * wf_v * st2
        return rx, ry

    def _eval_pos(self, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        rx, ry = self._radial_fields(u, v)
        theta = u / self.arc_ref_r
        px = rx * np.sin(theta)
        py = -ry * np.cos(theta)
        pz = v
        return np.column_stack([px, py, pz])

    def eval_frame(self, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        u = np.asarray(u, dtype=np.float64)
        v = np.asarray(v, dtype=np.float64)
        eps = 0.05
        p = self._eval_pos(u, v)
        tu_raw = (self._eval_pos(u + eps, v) - self._eval_pos(u - eps, v)) / (2.0 * eps)
        tv_raw = (self._eval_pos(u, v + eps) - self._eval_pos(u, v - eps)) / (2.0 * eps)
        # Right-handed outward normal: at u=0, tu_raw=(+X), tv_raw=(+Z) -> tu x tv = (0, -1, 0) = -Y (OUTWARD!)
        n = np.cross(tu_raw, tv_raw)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        tu = tu_raw / np.maximum(np.linalg.norm(tu_raw, axis=1, keepdims=True), 1e-12)
        tv = tv_raw / np.maximum(np.linalg.norm(tv_raw, axis=1, keepdims=True), 1e-12)
        return p, tu, tv, n


# ==============================================================================
# 2. STANDARDIZED FLAT SILHOUETTE ENVELOPE & LUMINOUS WINDOW DOMAIN
# ==============================================================================
# Hardware anchor coordinates in `(u, v)` space (strictly outside the `|u| <= 63 mm` luminous window!):
U_M3_LOCK = 69.5       # theta = ±76.6 deg (inside solid 14 mm side armor rail, 0% light blocked!)
V_M3_LOCK = 160.0
U_STRAP_RAIL = 79.2    # theta = ±87.3 deg (rear side flange outside LED_3's ±74.5 mm perimeter!)
V_STRAP_LOW = 48.0
V_STRAP_HIGH = 152.0
V_TOE_HOOK = 13.5


def standard_bracer_outer_loop_uv(
    extra_wing_u: float = 0.0,
    spire_v: float = 245.0,
    style: str = "gothic",
) -> np.ndarray:
    """
    Canonical flat `(u, v)` outer silhouette of an adult forearm bracer (`v = -2 .. spire_v`):
      - Wide stable wrist base (`u in [-83 .. +83]` at `v = -2..24`) -> clips flat at `Z = 0`!
      - Full side strap rails (`u = ±84.5` across `v = 24..180`) housing all 4x 1-inch strap slots & 2x M3 traps!
      - Sweeping upper wing-horns (`v = 186..206`) tapering at `<= 39 deg` from vertical up to the dorsal
        elbow spire (`(0, spire_v)`) -> 100% SELF-SUPPORTING UPRIGHT ON BAMBU P2S!
    """
    wu = 84.5 + extra_wing_u
    if style == "cathedral":
        segs = [
            ([(0.0, -3.0), (44.0, -3.0), (82.5, -3.0)], 18),
            ([(82.5, -3.0), (84.0, 48.0), (85.0, 118.0), (85.5, 174.0)], 28),
            # Sweeping upper wing-horn (`<= 38 deg` upward climb -> 0 supports!)
            ([(85.5, 174.0), (wu + 3.0, 192.0), (62.0, 206.0), (34.0, 218.0), (0.0, spire_v)], 32),
            ([(0.0, spire_v), (-34.0, 218.0), (-62.0, 206.0), (-(wu + 3.0), 192.0), (-85.5, 174.0)], 32),
            ([(-85.5, 174.0), (-85.0, 118.0), (-84.0, 48.0), (-82.5, -3.0)], 28),
            ([(-82.5, -3.0), (-44.0, -3.0), (0.0, -3.0)], 18),
        ]
    else:
        segs = [
            ([(0.0, -3.0), (44.0, -3.0), (82.5, -3.0)], 18),
            ([(82.5, -3.0), (83.8, 46.0), (84.8, 116.0), (85.5, 172.0)], 28),
            ([(85.5, 172.0), (wu + 4.5, 190.0), (58.0, 203.0), (26.0, 216.0), (0.0, spire_v)], 32),
            ([(0.0, spire_v), (-26.0, 216.0), (-58.0, 203.0), (-(wu + 4.5), 190.0), (-85.5, 172.0)], 32),
            ([(-85.5, 172.0), (-84.8, 116.0), (-83.8, 46.0), (-82.5, -3.0)], 28),
            ([(-82.5, -3.0), (-44.0, -3.0), (0.0, -3.0)], 18),
        ]
    pts, _ = af.build_closed_piecewise_contour(segs)
    return pts


def luminous_diffuser_domain_poly_uv(inset_mm: float = 0.0) -> np.ndarray:
    """
    Exact `(u, v)` polygon covered by the Universal `LED_2` Hollow-Bubble Diffuser (`|u| <= 63.5 mm`,
    `v in [22 .. 216 mm]` tapering cleanly into the upper elbow gothic lancet!).
    Strictly inside `U_M3_LOCK = ±69.5` and `U_STRAP_RAIL = ±79.2`!
    """
    u_side = 63.5 - inset_mm
    v_bot = 21.5 + inset_mm
    v_sh = 166.0 - 0.4 * inset_mm
    v_top = 216.0 - 1.3 * inset_mm
    segs = [
        ([(0.0, v_bot), (0.55 * u_side, v_bot), (u_side, v_bot)], 18),
        ([(u_side, v_bot), (u_side + 0.8, 95.0), (u_side, v_sh)], 20),
        ([(u_side, v_sh), (0.68 * u_side, v_sh + 22.0), (0.30 * u_side, v_top - 12.0), (0.0, v_top)], 22),
        ([(0.0, v_top), (-0.30 * u_side, v_top - 12.0), (-0.68 * u_side, v_sh + 22.0), (-u_side, v_sh)], 22),
        ([(-u_side, v_sh), (-(u_side + 0.8), 95.0), (-u_side, v_bot)], 20),
        ([(-u_side, v_bot), (-0.55 * u_side, v_bot), (0.0, v_bot)], 18),
    ]
    pts, _ = af.build_closed_piecewise_contour(segs)
    return pts


# ==============================================================================
# 3. UNIVERSAL `L0` LAYER 2 — 4-INTERFACE QUILTED HOLLOW-BUBBLE PETG DIFFUSER
# ==============================================================================
def build_universal_l0_hollow_bubble_diffuser(
    carrier: SculptedForearmCarrier,
    out_stl: Path | None = None,
) -> tuple[mf.Manifold, dict]:
    """
    Builds the Universal Swap-Ready 4-Interface Hollow-Bubble PETG Diffuser:
      - Front smooth seated skin at `z_local = -0.46 mm` (`0.46 mm` clear of all `z >= 0` `LED_1` inner faces!).
      - `14` Quilted Gothic Air-Lens Pillows (`1.44 mm` trapped hollow air gap `n = 1.00` enclosed between
        `0.82 mm` front PETG and `0.82 mm` rear micro-fluted PETG -> `3.08 mm` total bubble depth,
        fused to `1.56 mm` solid optical structural ribs between pillows so thin skins NEVER sag or touch!).
      - Warped analytically onto `carrier` (`|u| <= 63.5 mm`, `theta <= ±70 deg` -> `0.0000 mm^3` `+Y` drop-in clash!).
    """
    u_min, u_max = -66.0, 66.0
    v_min, v_max = 19.0, 219.0
    res = 0.70
    nu = int(round((u_max - u_min) / res)) + 1
    nv = int(round((v_max - v_min) / res)) + 1
    us = np.linspace(u_min, u_max, nu)
    vs = np.linspace(v_min, v_max, nv)
    uu, vv = np.meshgrid(us, vs)

    # Rasterize domain polygon (tucked 2.2mm UNDER solid LED_1 inner bezel so window corners are 100% analytical smooth!)
    dom_poly = luminous_diffuser_domain_poly_uv(inset_mm=-2.2)
    from PIL import Image, ImageDraw
    img = Image.new("L", (nu, nv), 0)
    drw = ImageDraw.Draw(img)
    su = (nu - 1) / (u_max - u_min)
    sv = (nv - 1) / (v_max - v_min)
    dom_px = [((p[0] - u_min) * su, (p[1] - v_min) * sv) for p in dom_poly]
    drw.polygon(dom_px, fill=255)
    dom_mask = np.asarray(img) > 128

    # Carve sleek structural weld ribs (central dorsal weld `|u| < 2.2`, lateral rib `|u| ~ 31`, and 3 chevron bands)
    # dividing the diffuser into 14 rigid, self-supporting sealed hollow air-lens chambers!
    dist_edge = distance_transform_edt(dom_mask) * res
    rib_central = np.abs(uu) < 2.1
    rib_mid_lat = np.abs(np.abs(uu) - 31.5) < 1.8
    rib_chev1 = np.abs((vv - 68.0) + 0.22 * np.abs(uu)) < 2.0
    rib_chev2 = np.abs((vv - 118.0) + 0.22 * np.abs(uu)) < 2.0
    rib_chev3 = np.abs((vv - 166.0) + 0.25 * np.abs(uu)) < 2.0
    weld_ribs = rib_central | rib_mid_lat | rib_chev1 | rib_chev2 | rib_chev3

    pillow_zone = dom_mask & (dist_edge >= 2.8) & (~weld_ribs)
    dist_pillow = distance_transform_edt(pillow_zone) * res
    blister = 1.52 * smoothstep((dist_pillow - 0.25) / 2.2)

    # Subtle horizontal micro-lenticular optical wave on LED-facing rear skin (`±0.06 mm` @ `2.2 mm` pitch)
    flute_w = smoothstep((dist_edge - 2.6) / 2.0)
    micro_flute = 0.06 * np.sin((2.0 * math.pi / 2.2) * vv) * flute_w

    z_front_val = -0.48
    solid_t = 1.56
    skin_t = 0.80
    z_top_grid = np.full_like(uu, z_front_val)
    z_bot_grid = z_front_val - (solid_t + blister + micro_flute)

    # Build warped outer diffuser envelope strictly over `dom_mask`
    P_f = carrier.eval_xyz(uu.ravel(), vv.ravel(), z_top_grid.ravel()).reshape(nv, nu, 3)
    P_b = carrier.eval_xyz(uu.ravel(), vv.ravel(), z_bot_grid.ravel()).reshape(nv, nu, 3)
    from embercore_led_layers import build_watertight_grid_slab_mesh
    env_cells = dom_mask[:-1, :-1] & dom_mask[:-1, 1:] & dom_mask[1:, :-1] & dom_mask[1:, 1:]
    v_env, f_env = build_watertight_grid_slab_mesh(P_f, P_b, env_cells)
    tm_env = trimesh.Trimesh(vertices=v_env, faces=f_env, process=True)
    trimesh.smoothing.filter_taubin(tm_env, lamb=0.45, nu=-0.46, iterations=6)
    if tm_env.volume < 0:
        tm_env.invert()
    m_env = tm_to_manifold(tm_env, fix_orient=True)

    # Build strictly enclosed internal air-lens void cavities (`1.44 mm` pure trapped air!)
    z_void_top = np.full_like(uu, z_front_val - skin_t)
    z_void_bot = z_front_val - (solid_t + blister - skin_t - 0.08)
    air_gap = z_void_top - z_void_bot
    void_mask = dom_mask & (air_gap >= 0.72) & (dist_edge >= 3.2)
    void_mask = binary_erosion(void_mask, iterations=1)
    lbl_v, n_v = cc_label(void_mask)
    if n_v > 0:
        cnt = np.bincount(lbl_v.ravel())
        keep = cnt >= 24
        keep[0] = False
        void_mask = keep[lbl_v]

    void_cells = void_mask[:-1, :-1] & void_mask[:-1, 1:] & void_mask[1:, :-1] & void_mask[1:, 1:]
    P_vf = carrier.eval_xyz(uu.ravel(), vv.ravel(), z_void_top.ravel()).reshape(nv, nu, 3)
    P_vb = carrier.eval_xyz(uu.ravel(), vv.ravel(), z_void_bot.ravel()).reshape(nv, nu, 3)
    v_vd, f_vd = build_watertight_grid_slab_mesh(P_vf, P_vb, void_cells)
    tm_vd = trimesh.Trimesh(vertices=v_vd, faces=f_vd, process=True)
    trimesh.smoothing.filter_taubin(tm_vd, lamb=0.40, nu=-0.41, iterations=4)
    if tm_vd.volume < 0:
        tm_vd.invert()
    m_vd = tm_to_manifold(tm_vd, fix_orient=True)
    leak = float((m_vd - m_env).volume())
    assert leak < 0.01, f"Diffuser void leaked outside envelope by {leak:.3f} mm^3!"

    m_diff = m_env - m_vd
    # Slice bottom edge cleanly on a planar Z=22.4mm plane so LED_2 stands dead-flat on the PEI plate (zero grid stair-steps!)
    z_clip_diff = mf.Manifold.cube([400.0, 400.0, 240.0], center=False).translate([-200.0, -200.0, 22.4])
    m_diff = m_diff ^ z_clip_diff
    n_pockets = len(tm_vd.split(only_watertight=False))
    stats = {
        "hollow_air_pockets": int(n_pockets),
        "hollow_air_vol_mm3": round(float(tm_vd.volume), 1),
        "solid_petg_vol_mm3": round(float(m_diff.volume()), 1),
        "petg_grams": round(float(m_diff.volume()) * 0.00127, 1),
        "max_air_gap_mm": round(float(air_gap[void_mask].max()) if void_mask.any() else 0.0, 2),
    }
    if out_stl is not None:
        wt = export_watertight_manifold(m_diff, out_stl, allow_multi_shell_cavities=True)
        stats["triangles"] = int(wt["triangles"])
        stats["watertight"] = bool(wt["is_closed_manifold"])
    return m_diff, stats


# ==============================================================================
# 4. UNIVERSAL `L0` LAYER 3 — SMOOTH-FLOOR MATTE WHITE SPARKLE MINI BACKPLATE
# ==============================================================================
def build_universal_l0_backplate(
    carrier: SculptedForearmCarrier,
    m_diff: mf.Manifold | None = None,
    out_stl: Path | None = None,
) -> tuple[mf.Manifold, dict]:
    """
    Builds the Universal Swap-Ready `LED_3` Matte White Reflector Backplate:
      - 100% SMOOTH obstacle-free inner LED reflector deck (`z_local = -8.40 mm`, outer wear wall `-10.80 mm`)
        with ZERO zip-tie bumps so dense serpentine WS2812B LED strips pack freely with a dab of hot glue!
      - Enclosed perimeter light-dam rim rising smoothly to `z_local = -0.95 mm` outside `LED_2` (`|u| = 64..73.5 mm`)
        so 100% of LED light bounces forward through the filigree windows and ZERO light leaks sideways!
      - Integrated Bottom Mechanical Toe-Hook Tongue (`v = 7.5..18.0 mm`, `u in [-11..+11]`) engaging `LED_1`.
      - 2x Upper Lateral Flush Countersunk M3 Fastener Bosses at `(±U_M3_LOCK, V_M3_LOCK)` (`0%` light blocked!).
      - Drop-in Adafruit Sparkle Motion Mini (#6160) Cradle at `(u = 0, v = 174 mm)` + `16.0 x 9.5 mm` Upward
        Elbow USB-C Cable Exit + `Ø7.2 mm` `'0'` Mode-Button Access Window!
    """
    u_min, u_max = -74.5, 74.5
    v_min, v_max = 8.0, 224.0
    res = 0.80
    nu = int(round((u_max - u_min) / res)) + 1
    nv = int(round((v_max - v_min) / res)) + 1
    us = np.linspace(u_min, u_max, nu)
    vs = np.linspace(v_min, v_max, nv)
    uu, vv = np.meshgrid(us, vs)

    # Smooth outer backplate boundary starting at v=9.2mm so planar Z=10.0mm clip produces a full 360+ mm^2 flat horseshoe base!
    u_side = 73.0
    segs = [
        ([(0.0, 9.2), (42.0, 9.2), (u_side - 1.5, 9.2)], 18),
        ([(u_side - 1.5, 9.2), (u_side + 0.5, 95.0), (u_side, 168.0)], 22),
        ([(u_side, 168.0), (50.0, 194.0), (24.0, 214.0), (0.0, 222.0)], 24),
        ([(0.0, 222.0), (-24.0, 214.0), (-50.0, 194.0), (-u_side, 168.0)], 24),
        ([(-u_side, 168.0), (-(u_side + 0.5), 95.0), (-(u_side - 1.5), 9.2)], 22),
        ([(-(u_side - 1.5), 9.2), (-42.0, 9.2), (0.0, 9.2)], 18),
    ]
    bp_poly, _ = af.build_closed_piecewise_contour(segs)
    from PIL import Image, ImageDraw
    img = Image.new("L", (nu, nv), 0)
    drw = ImageDraw.Draw(img)
    su = (nu - 1) / (u_max - u_min)
    sv = (nv - 1) / (v_max - v_min)
    drw.polygon([((p[0] - u_min) * su, (p[1] - v_min) * sv) for p in bp_poly], fill=255)
    bp_mask = np.asarray(img) > 128

    # Also rasterize inner LED chamber region (wider than tucked diffuser so diffuser drops cleanly inside rim!)
    diff_clear_poly = luminous_diffuser_domain_poly_uv(inset_mm=-3.4)
    img2 = Image.new("L", (nu, nv), 0)
    drw2 = ImageDraw.Draw(img2)
    drw2.polygon([((p[0] - u_min) * su, (p[1] - v_min) * sv) for p in diff_clear_poly], fill=255)
    chamber_mask = np.asarray(img2) > 128

    dist_from_chamber = distance_transform_edt(~chamber_mask) * res
    # Perimeter light-dam rim rises smoothly from `-8.40 mm` (smooth LED reflector floor) up to `-1.10 mm`
    # strictly OUTSIDE the diffuser footprint (`dist_from_chamber > 0.6 mm`)!
    rim_t = smoothstep((dist_from_chamber - 0.5) / 3.2)
    z_led_floor = -8.40 + 7.30 * rim_t
    z_wear_back = -10.80 + 3.20 * smoothstep((dist_from_chamber - 3.5) / 4.5)

    P_f = carrier.eval_xyz(uu.ravel(), vv.ravel(), z_led_floor.ravel()).reshape(nv, nu, 3)
    P_b = carrier.eval_xyz(uu.ravel(), vv.ravel(), z_wear_back.ravel()).reshape(nv, nu, 3)
    from embercore_led_layers import build_watertight_grid_slab_mesh
    cells = bp_mask[:-1, :-1] & bp_mask[:-1, 1:] & bp_mask[1:, :-1] & bp_mask[1:, 1:]
    v_bp, f_bp = build_watertight_grid_slab_mesh(P_f, P_b, cells)
    tm_bp = trimesh.Trimesh(vertices=v_bp, faces=f_bp, process=True)
    trimesh.smoothing.filter_taubin(tm_bp, lamb=0.45, nu=-0.46, iterations=6)
    if tm_bp.volume < 0:
        tm_bp.invert()
    m_bp = tm_to_manifold(tm_bp, fix_orient=True)

    add_parts: list[mf.Manifold] = [m_bp]
    sub_parts: list[mf.Manifold] = []

    # 1. Bottom Mechanical Toe-Hook Tongue (`u in [-10..+10]`, plunging downward to `v = 7.5 mm` at `z in [-4.8..-1.8]`)
    hook_local = mf.Manifold.cube([20.0, 11.5, 3.0], center=True).translate([0.0, -3.5, -3.2])
    add_parts.append(af.place_part_on_carrier(hook_local, carrier, u0=0.0, v0=15.0, z0=0.0))

    # 2. 2x Lateral Flush Countersunk M3 Bosses (`(±U_M3_LOCK, V_M3_LOCK)`, strictly in solid light-dam rim!)
    for sgn in (-1.0, +1.0):
        p_m, _, _, n_m = carrier.eval_frame(np.array([sgn * U_M3_LOCK]), np.array([V_M3_LOCK]))
        # `n_m[0]` points OUTWARD into armor; `-n_m[0]` points INWARD into wearer bore!
        m_boss, m_cut = make_backplate_m3_boss_and_countersink(
            center_inner_wall=p_m[0],
            axis_into_bore=-n_m[0],
            boss_depth_mm=9.2,
            boss_diam_mm=9.4,
            seat_gap_mm=0.35,
        )
        add_parts.append(m_boss)
        sub_parts.append(m_cut)

    # 3. Adafruit Sparkle Motion Mini (#6160) Cradle + `16.0 x 9.5 mm` Upward Elbow USB-C Port (`u=0, v=170 mm`)
    p_b, _, tv_b, n_b = carrier.eval_frame(np.array([0.0]), np.array([170.0]))
    p_floor = p_b[0] - 8.40 * n_b[0]
    m_cr_add, m_cr_sub = make_sparkle_mini_cradle_and_usbc_port(
        p_board_ctr=p_floor,
        n_toward_leds=n_b[0],
        ax_length=tv_b[0],
        usb_exit_sign=+1.0,
        collar_len_mm=15.0,
        collar_top_z_mm=2.0,
    )
    add_parts.append(m_cr_add)
    sub_parts.append(m_cr_sub)

    m_full = cp.batch_add(add_parts) - cp.batch_add(sub_parts)
    if m_diff is not None and (m_full ^ m_diff).volume() > 0.001:
        m_full = m_full - m_diff
    # Slice bottom cleanly on Z = 10.2 mm so the entire lower horseshoe + toe-hook tongue sit coplanar dead-flat on the PEI bed!
    z_clip_bp = mf.Manifold.cube([400.0, 400.0, 240.0], center=False).translate([-200.0, -200.0, 10.2])
    m_full = m_full ^ z_clip_bp

    m_full = af.clean_manifold_components(m_full, min_vol_mm3=2.0)
    stats = {
        "solid_pla_vol_mm3": round(float(m_full.volume()), 1),
        "pla_grams": round(float(m_full.volume()) * 0.00124, 1),
    }
    if out_stl is not None:
        wt = export_watertight_manifold(m_full, out_stl)
        stats["triangles"] = int(wt["triangles"])
        stats["watertight"] = bool(wt["is_closed_manifold"])
    return m_full, stats


# ==============================================================================
# 5. AUTOMATIC `L0` OUTER ARMOR RIGGING (UPRIGHT Z=0 + 4x 1" SLOTS + 2x M3 + TOE-HOOK)
# ==============================================================================
def build_diamond_tip_strap_slot_cutter_local(
    slot_len: float = 27.8,
    slot_w: float = 3.8,
    depth_z: float = 18.0,
) -> mf.Manifold:
    """
    `1-Inch` (`27.8 x 3.8 mm`) Rear-Flange Webbing Slot with `45-deg` print-friendly diamond tips
    along `±Y` (vertical build axis!) so upright FDM prints bridge with ZERO supports!
    """
    hw = 0.5 * slot_w
    hl_straight = 0.5 * slot_len - hw  # 45-deg diamond point!
    poly = af.ensure_ccw_2d(np.array([
        [0.0, -(hl_straight + hw)],
        [hw, -hl_straight],
        [hw, +hl_straight],
        [0.0, +(hl_straight + hw)],
        [-hw, +hl_straight],
        [-hw, -hl_straight],
    ], dtype=np.float64)).tolist()
    cs = mf.CrossSection([poly])
    return mf.Manifold.extrude(cs, depth_z, 1).translate([0.0, 0.0, -0.5 * depth_z])


def build_standard_l0_side_rails_and_wrist_seat_flat(
    spire_v: float = 245.0,
    style: str = "gothic",
    bezel_z_peak: float = 6.8,
) -> mf.Manifold:
    """
    Builds the guaranteed structural perimeter frame in flat `(u, v, z)` space:
      - Solid lower wrist cuff band (`v in [-3 .. 23.5 mm]`, `z = 0 .. 6.6 mm`) providing a rock-solid
        flat `Z = 0` build-plate landing rim AND housing the hidden bottom Toe-Hook Mortise!
      - Solid left & right side structural rails (`|u| in [63.5 .. 85.5 mm]`, `z = 0 .. 6.6 mm`) housing
        the 2x Captive M3 Hex-Nut Traps (`|u| = 69.5`) and all 4x `1-Inch` Diamond-Tip Strap Slots (`|u| = 79.2`)
        with `0.0%` overlap onto the central `|u| <= 63.5 mm` luminous filigree aperture!
      - Stepped forged outer Gothic perimeter bezel (`Clipper2`) all the way up to `(0, spire_v)`.
    """
    outer_uv = standard_bracer_outer_loop_uv(spire_v=spire_v, style=style)
    lum_uv = luminous_diffuser_domain_poly_uv(inset_mm=0.0)
    cs_out = mf.CrossSection([af.ensure_ccw_2d(outer_uv).tolist()])
    cs_lum = mf.CrossSection([af.ensure_ccw_2d(lum_uv).tolist()])
    cs_solid_frame = cs_out - cs_lum

    # 1. Solid `5.8 mm` structural perimeter wall (`z = -0.05 .. +5.75 mm`, strictly >= 0.43 mm clear of LED_2!)
    frame_base = mf.Manifold.extrude(cs_solid_frame, 5.80, 1).translate([0.0, 0.0, -0.05])

    # 2. Stepped `45-deg` forged Gothic outer bezel border around entire silhouette (`z = 0 .. bezel_z_peak`)
    outer_bezel = af.build_clipper_bezel_border(
        outer_uv, bezel_w=6.8, z_floor=-0.05, z_skirt=3.8, z_peak=bezel_z_peak,
        ridge_d_out=2.0, ridge_land_w=1.0, channel_z=4.5, inner_bead_z=5.2,
        n_bevel_steps=7, miter_limit=2.2, name="l0_outer_bezel",
    )

    # 3. Inner luminous aperture bead framing `cs_lum` cleanly (`2.8 mm` wide forged lip)
    cs_ap_ring = cs_lum.offset(2.8, mf.JoinType.Miter, 2.1) - cs_lum
    ap_bezel = mf.Manifold.extrude(cs_ap_ring, bezel_z_peak - 0.6, 1).translate([0.0, 0.0, -0.05])

    return cp.batch_add([frame_base, outer_bezel, ap_bezel])


def apply_universal_l0_armor_rig(
    warped_armor: mf.Manifold,
    carrier: SculptedForearmCarrier,
    m_diff: mf.Manifold,
    m_bp: mf.Manifold,
    z_max_clip: float = BRACER_H,
) -> mf.Manifold:
    """
    Applies all mechanical `L0` pockets, strap slots, and flat `Z = 0.0 mm` grounding to a warped `LED_1` solid:
      1. Slices a dead-flat `Z = 0.0 mm` upright PEI build-plate landing rim (`Z in [0.0 .. z_max_clip]`).
      2. Punches 4x `1-Inch` (`27.8 x 3.8 mm`) `45-deg` Diamond-Tip Rear-Flange Strap Slots (`0` supports!).
      3. Carves 2x Upper Lateral Captive M3 Hex-Nut Traps (`(±U_M3_LOCK, V_M3_LOCK)`, blind inside `5.8+ mm` wall!).
      4. Carves Bottom Mechanical Toe-Hook Mortise (`u = 0, v = 13.5 mm`) matching `LED_3`'s lower tongue!
      5. Guarantees `0.0000 mm^3` static collision against both `m_diff` and `m_bp`.
    """
    cutters: list[mf.Manifold] = []

    # 1. 4x 1-Inch Diamond-Tip Rear-Flange Strap Slots
    slot_local = build_diamond_tip_strap_slot_cutter_local(slot_len=27.8, slot_w=3.8, depth_z=22.0)
    for sgn in (-1.0, +1.0):
        for v_s in (V_STRAP_LOW, V_STRAP_HIGH):
            cutters.append(af.place_part_on_carrier(slot_local, carrier, u0=sgn * U_STRAP_RAIL, v0=v_s, z0=2.8))

    # 2. 2x Captive M3 Hex-Nut Traps (nut drops in from rear/side edge `slot_exit_dir = ±T_u`, blind outer sculpt!)
    for sgn in (-1.0, +1.0):
        p_m, tu_m, _, n_m = carrier.eval_frame(np.array([sgn * U_M3_LOCK]), np.array([V_M3_LOCK]))
        cutters.append(
            make_captive_m3_hex_nut_trap_cutter(
                center_inner_wall=p_m[0],
                axis_into_armor=n_m[0],
                slot_exit_dir=sgn * tu_m[0],  # Opens toward inner rear rim for easy M3 nut drop-in!
                bore_depth_mm=4.3,            # Blind inside `5.8..6.8 mm` solid rail -> 0 exterior poke!
                nut_center_depth_mm=2.5,
                slot_len_mm=6.5,              # Blind side-entry pocket from inner wall
            )
        )
        # Inner nut drop-in access chimney opening strictly inward (`-N`) into the non-lit side rail!
        nut_drop = mf.Manifold.cube([6.2, 5.85, 4.5], center=True).translate([sgn * 2.8, 0.0, 0.4])
        cutters.append(af.place_part_on_carrier(nut_drop, carrier, u0=sgn * U_M3_LOCK, v0=V_M3_LOCK, z0=0.0))

    # 3. Bottom Mechanical Toe-Hook Mortise Pocket (receives `LED_3`'s tongue with `0.32 mm` slip clearance!)
    mortise_local = mf.Manifold.cube([21.13, 12.63, 3.83], center=True).translate([0.0, -3.51, -2.81])
    # Also reinforce inner wrist cuff pocket housing behind mortise (`z in [-5.0 .. 0.2]` across `v = 0..17`)
    pocket_hood_local = mf.Manifold.cube([27.37, 16.93, 5.43], center=True).translate([0.0, -6.51, -2.51])
    hood_world = af.place_part_on_carrier(pocket_hood_local, carrier, u0=0.0, v0=14.0, z0=0.0)
    cutters.append(af.place_part_on_carrier(mortise_local, carrier, u0=0.0, v0=15.0, z0=0.0))

    m_rigged = (warped_armor + hood_world) - cp.batch_add(cutters)

    # 4. Clip cleanly to upright build envelope `Z in [0.0 .. z_max_clip]` -> dead-flat `Z = 0` PEI base!
    z_box = mf.Manifold.cube([400.0, 400.0, z_max_clip], center=False).translate([-200.0, -200.0, 0.0])
    m_rigged = m_rigged ^ z_box

    # 5. Enforce mathematical `0.0000 mm^3` clash guard against Universal `LED_2` & `LED_3`
    if (m_rigged ^ m_diff).volume() > 0.0001:
        m_rigged = m_rigged - m_diff
    if (m_rigged ^ m_bp).volume() > 0.0001:
        m_rigged = m_rigged - m_bp

    return af.clean_manifold_components(m_rigged, min_vol_mm3=1.5)


def mirror_bracer_to_left_arm(m_right: mf.Manifold) -> mf.Manifold:
    """1-line exact topological mirror (`X -> -X`) turning any Right Bracer into its matched Left Bracer!"""
    return m_right.mirror([1.0, 0.0, 0.0])


# ==============================================================================
# 6. PRINT-IN-PLACE VERTICAL-AXIS (`+Z`) FOREARM KINETIC ARC-DIAL BEARING (`isl=2`)
# ==============================================================================
def build_forearm_pip_kinetic_arc_dial(
    carrier: SculptedForearmCarrier,
    v_mid: float = 118.0,
    band_h: float = 26.0,
    style: str = "chronomancer_orrery",
    slim_r2: bool = False,
) -> tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Builds a REAL WORKING `0`-Support Print-in-Place Sliding/Rotating Forearm Arc-Dial (`isl = 2` PIP!):
      - Spin axis is **100% VERTICAL (`+Z`)** centered on the best-fit circular cylinder `(0, y_axis, Z)`
        of the dorsal forearm at `v = v_mid`!
      - Because the spin axis is vertical (`+Z`), every millimeter of the `45-deg` V-groove raceway and
        `240`-seg optical-smooth pierced rotor prints upright with **ZERO supports, ZERO 6-o'clock mid-air
        overhangs, and `0.0000 mm^3` rotor-to-stator collision!**
      - Returns `(m_stator_add, m_stator_window_clear, m_rotor)`:
          * `m_stator_add` welds seamlessly onto `LED_1` across `theta_cyl in [-74..+74 deg]` (with end-stops
            at `±71 deg` so the captive rotor never slides off the forearm!).
          * `m_rotor` spans `[-46..+46 deg]` (`92 deg` arc) and glides `±23 deg` (`46 deg` total travel!)
            smoothly left-and-right across the glowing stator eclipse ports!
    """
    # Fit exact circular arc `(0, y_ax, v_mid)` matching `carrier` dorsal curvature across `u in [-56..+56]`
    us_fit = np.linspace(-56.0, 56.0, 45)
    p_fit, _, _, _ = carrier.eval_frame(us_fit, np.full_like(us_fit, v_mid))
    # Solve `(x - 0)^2 + (y - y_ax)^2 = R_fit^2` -> `x^2 + y^2 = 2*y_ax*y + (R_fit^2 - y_ax^2)`
    A = np.column_stack([2.0 * p_fit[:, 1], np.ones(len(us_fit))])
    sol, _, _, _ = np.linalg.lstsq(A, p_fit[:, 0] ** 2 + p_fit[:, 1] ** 2, rcond=None)
    y_ax = float(sol[0])
    r_surf = math.sqrt(max(100.0, float(sol[1]) + y_ax * y_ax))

    # Radial stack relative to `r_surf` (strictly `>= r_surf + 0.65 mm` so `0.000 mm^3` `+Y` pull-out clash with `LED_2`!):
    r_st_in = r_surf + 0.65
    r_race_groove = r_surf + 5.40
    r_race_peak = r_surf + 8.30
    pip_gap_r = 0.56
    pip_gap_z = 0.42
    hh = 0.5 * band_h

    def arc_revolve(rz_pts: list[tuple[float, float]], deg0: float, deg1: float, n_seg: int = 120) -> mf.Manifold:
        """Sweep a closed CCW `(r, z)` polygon around `(0, y_ax, Z)` from `deg0` to `deg1` (`0 deg = -Y` front!)."""
        prof = np.asarray(af.ensure_ccw_2d(np.array(rz_pts, dtype=np.float64)), dtype=np.float64)
        angs = np.linspace(math.radians(deg0), math.radians(deg1), n_seg)
        rings: list[np.ndarray] = []
        for th in angs:
            st, ct = math.sin(th), -math.cos(th)  # th=0 -> (0, -1) = -Y dorsal front; +th -> +X!
            ring = np.column_stack([prof[:, 0] * st, y_ax + prof[:, 0] * ct, prof[:, 1]])
            rings.append(ring)
        # Note: as th increases (-X -> +X), `e_r x e_z = (st, ct, 0) x (0,0,1) = (ct, -st, 0) = -e_theta`!
        # Reverse ring order so lofted winding has positive outward volume!
        m = cp.build_lofted_solid(rings[::-1], cap_ends=True, closed_loop=False, name="arc_rev")
        return m

    # 1. Stationary Stator V-Ridge Raceway (`[-72 .. +72 deg]`) with `45-deg` self-supporting upper/lower cones
    stator_rz = [
        (r_st_in, v_mid - hh - 3.5),
        (r_race_groove + 1.8, v_mid - hh - 3.5),
        (r_race_groove, v_mid - hh + 0.5),
        (r_race_peak, v_mid),
        (r_race_groove, v_mid + hh - 0.5),
        (r_race_groove + 1.8, v_mid + hh + 3.5),
        (r_st_in, v_mid + hh + 3.5),
    ]
    stator = arc_revolve(stator_rz, -73.0, +73.0, n_seg=140)

    # Pierce 7 glowing eclipse light-shutter slits right through the stationary stator V-race (`[-54..+54 deg]`)!
    st_cuts: list[mf.Manifold] = []
    for deg_s in np.linspace(-54.0, 54.0, 7):
        rad_s = math.radians(float(deg_s))
        c_cut = mf.Manifold.cube([5.4, 24.0, band_h - 6.8], center=True).translate([0.0, -r_surf - 4.0, v_mid]).rotate([0.0, 0.0, -float(deg_s)])
        # Shift rotation around `(0, y_ax, 0)`!
        c_cut = mf.Manifold.cube([5.2, 26.0, band_h - 7.2], center=True).translate([0.0, -(r_surf + 4.0), v_mid]).rotate([0.0, 0.0, -float(deg_s)]).translate([0.0, y_ax, 0.0])
        st_cuts.append(c_cut)

    # Captive chamfered trunnion end-stops at `±69.5 deg` (sleek beveled watchmaker trunnions in R2!)
    end_stops: list[mf.Manifold] = []
    r_rot_out = r_race_peak + (4.5 if slim_r2 else 6.6)
    for sgn in (-1.0, +1.0):
        if slim_r2:
            # Sleek multi-beveled octagonal watchmaker bearing trunnion cap!
            p_tr = np.array([0.0, -(r_rot_out - 1.2), v_mid])
            tr_cap = mf.Manifold.cylinder(9.0, 7.6, 5.2, 8).rotate([90.0, 22.5, 0.0]).translate([0.0, -(r_st_in - 1.0), v_mid]).rotate([0.0, 0.0, -float(sgn * 69.0)]).translate([0.0, y_ax, 0.0])
            end_stops.append(tr_cap)
        else:
            stop_rz = [
                (r_st_in, v_mid - hh - 3.0),
                (r_rot_out + 1.2, v_mid - hh + 1.0),
                (r_rot_out + 1.2, v_mid + hh - 1.0),
                (r_st_in, v_mid + hh + 3.0),
            ]
            end_stops.append(arc_revolve(stop_rz, sgn * 70.0 - 2.8, sgn * 70.0 + 2.8, n_seg=10))

    stator_final = (stator - cp.batch_add(st_cuts)) + cp.batch_add(end_stops)
    # Clear window box so underlying L1 bars don't jam the rotor groove (`r > r_race_groove - 0.5`)
    clear_rz = [
        (r_race_groove - 0.2, v_mid - hh - 0.8),
        (r_rot_out + 16.0, v_mid - hh - 0.8),
        (r_rot_out + 16.0, v_mid + hh + 0.8),
        (r_race_groove - 0.2, v_mid + hh + 0.8),
    ]
    m_window_clear = arc_revolve(clear_rz, -67.5, +67.5, n_seg=100)

    # 2. Captive Print-in-Place Sliding/Spinning Rotor Arc (`[-45 .. +45 deg]`, `220`-seg optical smooth in R2!)
    r_in_top = r_race_groove + pip_gap_r
    r_in_mid = r_race_peak + pip_gap_r
    if slim_r2:
        # Watchmaker Twin-Stepped Chamfered Guide Rails + Recessed Engraved Channel!
        rotor_rz = [
            (r_in_top, v_mid - hh + 0.5 + pip_gap_z),
            (r_rot_out - 0.8, v_mid - hh + 0.5 + pip_gap_z),
            (r_rot_out + 0.9, v_mid - hh + 2.2),
            (r_rot_out + 0.9, v_mid - hh + 4.4),
            (r_rot_out - 0.6, v_mid - hh + 5.4),
            (r_rot_out - 0.6, v_mid + hh - 5.4),
            (r_rot_out + 0.9, v_mid + hh - 4.4),
            (r_rot_out + 0.9, v_mid + hh - 2.2),
            (r_rot_out - 0.8, v_mid + hh - 0.5 - pip_gap_z),
            (r_in_top, v_mid + hh - 0.5 - pip_gap_z),
            (r_in_mid, v_mid),
        ]
    else:
        rotor_rz = [
            (r_in_top, v_mid - hh + 0.5 + pip_gap_z),
            (r_rot_out - 1.4, v_mid - hh + 0.5 + pip_gap_z),
            (r_rot_out, v_mid - hh + 2.4),
            (r_rot_out + 0.3, v_mid),
            (r_rot_out, v_mid + hh - 2.4),
            (r_rot_out - 1.4, v_mid + hh - 0.5 - pip_gap_z),
            (r_in_top, v_mid + hh - 0.5 - pip_gap_z),
            (r_in_mid, v_mid),
        ]
    rotor = arc_revolve(rotor_rz, -45.0, +45.0, n_seg=220 if slim_r2 else 96)

    # Pierce glowing diamond / eclipse light-shutter apertures through the rotor!
    rot_cuts: list[mf.Manifold] = []
    n_ports = 9 if slim_r2 else 5
    for deg_r in np.linspace(-37.0, 37.0, n_ports):
        d_sz = 4.0 if slim_r2 else 3.4
        dm = mf.Manifold.cylinder(22.0, d_sz, d_sz, 4).rotate([90.0, 45.0, 0.0]).scale([0.76, 1.0, 1.38]).translate([0.0, -(r_race_peak + 3.0), v_mid]).rotate([0.0, 0.0, -float(deg_r)]).translate([0.0, y_ax, 0.0])
        rot_cuts.append(dm)
    rotor = rotor - cp.batch_add(rot_cuts)

    # Tactile thumb grips / Royal Corona Crown Arches on outer rotor face (`0` supports `<= 40 deg`!)
    accents: list[mf.Manifold] = []
    if style == "royal_corona":
        grip_degs = np.linspace(-37.0, 37.0, 7 if slim_r2 else 5)
        for i_g, deg_g in enumerate(grip_degs):
            if slim_r2 and (i_g % 2 == 1):
                continue
            if slim_r2:
                # Sculpted Royal Hex-Shield Clasp + Soaring Faceted Octagonal Obelisk Corona Finial (`+18 mm`!)
                fin = mf.Manifold.cylinder(18.5, 3.8, 0.75, 8).translate([0.0, -(r_rot_out + 0.4), v_mid - 1.5]).rotate([0.0, 0.0, -float(deg_g)]).translate([0.0, y_ax, 0.0])
                shd = mf.Manifold.cylinder(4.6, 5.2, 3.4, 8).rotate([90.0, 22.5, 0.0]).translate([0.0, -(r_rot_out - 1.0), v_mid]).rotate([0.0, 0.0, -float(deg_g)]).translate([0.0, y_ax, 0.0])
                accents.extend([fin, shd])
            else:
                fin = mf.Manifold.cylinder(9.5, 3.6, 0.85, 6).translate([0.0, -(r_rot_out + 0.6), v_mid - 2.0]).rotate([0.0, 0.0, -float(deg_g)]).translate([0.0, y_ax, 0.0])
                shd = mf.Manifold.cylinder(4.2, 4.4, 2.8, 6).rotate([90.0, 30.0, 0.0]).translate([0.0, -(r_rot_out - 0.6), v_mid - 2.0]).rotate([0.0, 0.0, -float(deg_g)]).translate([0.0, y_ax, 0.0])
                accents.extend([fin, shd])
    else:
        n_fins = 8 if slim_r2 else 4
        for deg_g in np.linspace(-38.5, 38.5, n_fins):
            fin_rz = [
                (r_rot_out - 0.8, v_mid - hh + 2.6),
                (r_rot_out + (4.6 if slim_r2 else 2.2), v_mid),
                (r_rot_out - 0.8, v_mid + hh - 2.6),
            ]
            accents.append(arc_revolve(fin_rz, float(deg_g) - 1.5, float(deg_g) + 1.5, n_seg=8))
    if accents:
        rotor = rotor + cp.batch_add(accents)

    # Hard assertion: `0.0000 mm^3` rotor-to-stator interference!
    pip_iv = float((stator_final ^ rotor).volume())
    assert pip_iv == 0.0, f"PIP rotor-stator collision: {pip_iv:.5f} mm^3"
    return stator_final, m_window_clear, rotor


# ==============================================================================
# 7. DIGITAL HUMAN FIT (`5'9" / 195 LB`) & 5-GATE TELEMETRY AUDITOR
# ==============================================================================
def load_positioned_5ft9_195lb_forearm(
    m_bp: mf.Manifold,
    save_fit_stl: Path | None = None,
) -> mf.Manifold:
    """
    Aligns `Adult_Male_5ft9_195lb_Forearm_Right_mm.stl` ergonomically into `LED_3_Backplate`'s inner channel
    and returns its `manifold3d.Manifold` for exact `0.0000 mm^3` boolean interference verification!
    """
    man_stl = REPO_ROOT / "assets" / "mannequins" / "Adult_Male_5ft9_195lb_Forearm_Right_mm.stl"
    tm_arm = trimesh.load_mesh(man_stl)
    va = np.asarray(tm_arm.vertices, dtype=np.float64).copy()
    vb = np.asarray(m_bp.to_mesh().vert_properties[:, :3], dtype=np.float64)

    # Fit dorsal rear wear line of Backplate (`X ~ 0, Z in 35..165`)
    zs_f, ys_f = [], []
    for zc in np.linspace(35.0, 165.0, 14):
        sb = vb[(np.abs(vb[:, 2] - zc) < 4.0) & (np.abs(vb[:, 0]) < 8.0)]
        if len(sb) > 5:
            zs_f.append(zc)
            ys_f.append(float(np.percentile(sb[:, 1], 97)))
    slope, _ = np.polyfit(zs_f, ys_f, 1)
    tilt = math.atan(slope)
    ct, st = math.cos(tilt), math.sin(tilt)
    va_rot = va.copy()
    dy = va[:, 1]
    dz = va[:, 2] - 40.0
    va_rot[:, 1] = dy * ct + dz * st
    va_rot[:, 2] = -dy * st + dz * ct + 40.0

    # Seat dorsal forearm surface cleanly `2.4 mm` inside (+Y of) `LED_3`'s inner wear wall across Z=20..185
    y_shift = -1e9
    for zc in np.linspace(22.0, 185.0, 26):
        sa = va_rot[(np.abs(va_rot[:, 2] - zc) < 4.0) & (np.abs(va_rot[:, 0]) < 20.0)]
        sb = vb[(np.abs(vb[:, 2] - zc) < 4.0) & (np.abs(vb[:, 0]) < 20.0)]
        if len(sa) > 5 and len(sb) > 5:
            y_shift = max(y_shift, float(np.percentile(sb[:, 1], 99)) + 2.4 - float(np.percentile(sa[:, 1], 2)))
    va_rot[:, 1] += y_shift

    tm_fit = trimesh.Trimesh(vertices=va_rot, faces=tm_arm.faces, process=True)
    if save_fit_stl is not None:
        save_fit_stl.parent.mkdir(parents=True, exist_ok=True)
        tm_fit.export(save_fit_stl)
    return tm_to_manifold(tm_fit, fix_orient=True)


def measure_luminous_open_pct(flat_filigree_only: mf.Manifold) -> float:
    """Measures true geometric open light pass-through % across the central `|u|<=58, v in 26..202` window."""
    mask, _, _ = af.rasterize_mesh_xy_footprint(flat_filigree_only, -56.0, 56.0, 28.0, 196.0, px_per_mm=2.0)
    dom_poly = luminous_diffuser_domain_poly_uv(inset_mm=4.0)
    nu, nv = mask.shape[1], mask.shape[0]
    from PIL import Image, ImageDraw
    img = Image.new("L", (nu, nv), 0)
    drw = ImageDraw.Draw(img)
    su = (nu - 1) / 112.0
    sv = (nv - 1) / (196.0 - 28.0)
    drw.polygon([((p[0] + 56.0) * su, (p[1] - 28.0) * sv) for p in dom_poly], fill=255)
    dom = np.asarray(img) > 128
    if int(dom.sum()) == 0:
        return 0.0
    open_px = int((dom & (~mask)).sum())
    return round(100.0 * open_px / float(dom.sum()), 1)


def scrub_and_export_bracer_stl(
    m_bracer: mf.Manifold,
    out_stl: Path,
    expected_isl: int = 1,
    header: str = "@cosplaydad3d EmberCore Programmatic Bracer Lab",
) -> tuple[dict, int, int]:
    """Writes binary STL, strips stray boolean crumbs (< 150 mm^3), welds float32 micro-seams, and audits topology."""
    comps = sorted(m_bracer.decompose(), key=lambda c: c.volume(), reverse=True)
    real_mf = [c for c in comps if c.volume() >= 150.0]
    if real_mf:
        m_bracer = cp.batch_add(real_mf)
    out_stl.parent.mkdir(parents=True, exist_ok=True)

    # First try topology-preserving C++ Manifold simplify (`0.008 -> 0.022 mm`) so float32 STL export
    # NEVER collapses sub-micron slivers into open holes AND keeps meshes under ~500k tris!
    from embercore_v3_engine import _weld_manifold_mesh
    wt = {}
    ntri_raw = int(m_bracer.num_tri())
    sim_tols = (0.022, 0.012, 0.0) if ntri_raw > 520_000 else (0.0, 0.008, 0.016)
    for tol in sim_tols:
        m_try = m_bracer.simplify(tol) if tol > 0.0 else m_bracer
        for q in (0.0, 5000.0):
            wv, wf = _weld_manifold_mesh(m_try, quant_per_mm=q)
            trimesh.Trimesh(vertices=wv, faces=wf, process=False).export(str(out_stl), file_type="stl")
            wt = msu.audit_stl_watertight(out_stl)
            if wt["open_edges"] == 0 and wt["nonmanifold_edges"] > 0 and wt["degenerate_tris"] == 0:
                wt = msu.unpinch_stl_kissing_edges(out_stl)
            if wt["is_closed_manifold"]:
                break
        if wt.get("is_closed_manifold", False):
            break

    if not wt.get("is_closed_manifold", False) and expected_isl == 1:
        import subprocess
        from embercore_v3_engine import BLENDER_EXE
        subprocess.run(
            [
                BLENDER_EXE, "--background", "--factory-startup", "--python-expr",
                (
                    "import bpy, sys; sys.path.insert(0, r'c:\\P\\CosplayDad3D\\scripts'); "
                    "from manifold_seal_utils import seal_object_watertight; "
                    f"bpy.ops.wm.stl_import(filepath=r'{out_stl}'); "
                    "obj = bpy.context.selected_objects[0]; seal_object_watertight(obj); "
                    f"bpy.ops.wm.stl_export(filepath=r'{out_stl}', export_selected_objects=True, ascii_format=False)"
                ),
            ],
            check=True, capture_output=True,
        )
        wt = msu.unpinch_stl_kissing_edges(out_stl)

    tm = trimesh.load(str(out_stl), process=True)
    real_t = [c for c in tm.split(only_watertight=False) if abs(c.volume) >= 150.0]
    mf_isl = len(real_mf)
    tm_isl = len(real_t)
    return wt, mf_isl, tm_isl


def audit_bracer_prototype(
    slug: str,
    title: str,
    family: str,
    round_tag: str,
    m_armor_rigged: mf.Manifold,
    m_rotor: mf.Manifold | None,
    flat_luminous_solid: mf.Manifold,
    m_diff: mf.Manifold,
    m_bp: mf.Manifold,
    m_arm: mf.Manifold,
    out_stl: Path,
    build_sec: float,
) -> dict:
    """Runs our 5-Gate Automated CAD & Ergonomic QA Suite on any built bracer prototype."""
    expected_isl = 2 if m_rotor is not None else 1
    if m_rotor is not None:
        pip_coll = round(max(0.0, float((m_armor_rigged ^ m_rotor).volume())), 4)
        m_combined = m_armor_rigged + m_rotor
    else:
        pip_coll = 0.0
        m_combined = m_armor_rigged

    wt, mf_isl, tm_isl = scrub_and_export_bracer_stl(m_combined, out_stl, expected_isl=expected_isl, header=title)

    # Reload exported STL if possible to verify true on-disk geometry
    ad_clash = round(max(0.0, float((m_combined ^ m_diff).volume())), 4)
    ab_clash = round(max(0.0, float((m_combined ^ m_bp).volume())), 4)
    db_clash = round(max(0.0, float((m_diff ^ m_bp).volume())), 4)
    arm_bp_clash = round(max(0.0, float((m_arm ^ m_bp).volume())), 4)
    arm_ar_clash = round(max(0.0, float((m_arm ^ m_combined).volume())), 4)

    pull_dir = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    diff_pull_peak, _ = rigid_insertion_sweep_qa(
        m_combined, m_diff, pull_dir, steps_mm=(0.0, 1.5, 4.0, 10.0, 22.0, 45.0, 80.0)
    )

    tm_disk = trimesh.load(str(out_stl), process=False)
    bb_min, bb_max = tm_disk.bounds[0], tm_disk.bounds[1]
    span = (bb_max - bb_min).round(2).tolist()
    # First-layer Z=0 bed contact area (triangles on Z <= 0.12 mm facing -Z)
    v0 = tm_disk.vertices[tm_disk.faces[:, 0]]
    v1 = tm_disk.vertices[tm_disk.faces[:, 1]]
    v2 = tm_disk.vertices[tm_disk.faces[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    nz = cr[:, 2] / np.maximum(2.0 * areas, 1e-12)
    z0_mask = (np.maximum(np.maximum(v0[:, 2], v1[:, 2]), v2[:, 2]) <= 0.15) & (nz < -0.7)
    z0_area = round(float(areas[z0_mask].sum()), 1)

    open_pct = measure_luminous_open_pct(flat_luminous_solid)
    pla_g = round(float(m_combined.volume()) * 0.00124, 1)

    ok = (
        bool(wt["is_closed_manifold"])
        and (mf_isl == expected_isl)
        and (tm_isl == expected_isl)
        and (pip_coll == 0.0)
        and (ad_clash == 0.0)
        and (ab_clash == 0.0)
        and (db_clash == 0.0)
        and (round(diff_pull_peak, 3) == 0.0)
        and (arm_bp_clash == 0.0)
        and (arm_ar_clash == 0.0)
        and (z0_area >= 180.0)
    )
    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:46s} | {wt['triangles']:>7,} tris | "
        f"{span[0]:5.1f}x{span[1]:5.1f}x{span[2]:5.1f}mm | {pla_g:5.1f}g | "
        f"open={wt['open_edges']} nm={wt['nonmanifold_edges']} isl={mf_isl}/{tm_isl}(exp {expected_isl}) | "
        f"Z0={z0_area:5.1f}mm² open%={open_pct:4.1f}% | "
        f"clash=[{ad_clash},{ab_clash},{arm_ar_clash}] pull={diff_pull_peak:.3f} pip={pip_coll} | {build_sec:.1f}s"
    )
    return {
        "slug": slug,
        "title": title,
        "family": family,
        "round": round_tag,
        "triangles": int(wt["triangles"]),
        "bounds_span_mm": span,
        "pla_grams": pla_g,
        "z0_bed_area_mm2": z0_area,
        "open_glow_pct": open_pct,
        "watertight": wt,
        "mf_islands": mf_isl,
        "tm_islands": tm_isl,
        "expected_islands": expected_isl,
        "pip_interference_mm3": pip_coll,
        "static_clashes_mm3": {
            "armor_diffuser": ad_clash,
            "armor_backplate": ab_clash,
            "diffuser_backplate": db_clash,
            "forearm_backplate": arm_bp_clash,
            "forearm_armor": arm_ar_clash,
        },
        "diffuser_pullout_peak_mm3": round(diff_pull_peak, 4),
        "build_seconds": round(build_sec, 2),
        "ok": ok,
    }


def ensure_universal_l0_hardware(lab_dir: Path) -> tuple[SculptedForearmCarrier, mf.Manifold, mf.Manifold, mf.Manifold, dict]:
    """Builds and caches the Universal `L0` Diffuser, Backplate, and Positioned `5'9"/195lb` Forearm STL in `lab_dir`."""
    lab_dir.mkdir(parents=True, exist_ok=True)
    carrier = SculptedForearmCarrier()
    diff_p = lab_dir / "EmberCore_Bracer_L0_Universal_LED2_HollowBubble_PETG_mm.stl"
    bp_p = lab_dir / "EmberCore_Bracer_L0_Universal_LED3_Backplate_USBC_mm.stl"
    arm_p = lab_dir / "EmberCore_Bracer_L0_Verify_5ft9_195lb_Forearm_Right_mm.stl"

    t0 = time.perf_counter()
    m_diff, diff_stats = build_universal_l0_hollow_bubble_diffuser(carrier, out_stl=diff_p)
    m_bp, bp_stats = build_universal_l0_backplate(carrier, m_diff=m_diff, out_stl=bp_p)
    m_arm = load_positioned_5ft9_195lb_forearm(m_bp, save_fit_stl=arm_p)
    db_clash = round(max(0.0, float((m_diff ^ m_bp).volume())), 4)
    arm_clash = round(max(0.0, float((m_arm ^ m_bp).volume())), 4)
    l0_meta = {
        "diffuser_stl": str(diff_p),
        "backplate_stl": str(bp_p),
        "forearm_fit_stl": str(arm_p),
        "diffuser_stats": diff_stats,
        "backplate_stats": bp_stats,
        "diffuser_backplate_clash_mm3": db_clash,
        "forearm_backplate_clash_mm3": arm_clash,
        "build_seconds": round(time.perf_counter() - t0, 2),
    }
    (lab_dir / "l0_universal_hardware_qa.json").write_text(json.dumps(l0_meta, indent=2), encoding="utf-8")
    print(
        f"[L0 Universal Core Ready] Diffuser: {diff_stats['hollow_air_pockets']} air pillows "
        f"({diff_stats['hollow_air_vol_mm3']} mm³ air, {diff_stats['petg_grams']}g PETG) | "
        f"Backplate: {bp_stats['pla_grams']}g Matte White PLA | "
        f"Diff^BP={db_clash} mm³ | Forearm^BP={arm_clash} mm³ ({l0_meta['build_seconds']}s)"
    )
    return carrier, m_diff, m_bp, m_arm, l0_meta


if __name__ == "__main__":
    drive_root = Path(path_config.find_drive_root())
    lab = drive_root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer" / "05_Final_STL_Under500k" / "V1_Programmatic_Bracer_Lab"
    ensure_universal_l0_hardware(lab)
