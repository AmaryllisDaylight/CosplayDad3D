#!/usr/bin/env python3
"""
AutoLab Programmatic 3D CAD Engine — Stylized Calligraphy Brush Staff Head
==========================================================================
Lab Sprint: `labs/active/calligraphy_brush_staff/build_brush_head.py`

Pure zero-Tripo parametric 3D CAD (`manifold3d` + `scipy` CubicSpline lofts)
for Hero Zone A of the 1500 mm (60") Cosplay Calligraphy Paintbrush Staff.

Version history:
  - R01: Initial full parametric prototype (`86.68% Sil_IoU`, `0/0/0/1`, 0.73s).
  - R02: Surgical upgrade addressing every R01 clay & CV diagnostic:
      1. Eliminates separate protruding back-side structural webs — instead flares
         each calligraphic ribbon directly from its shaft/ferrule root using an
         asymmetric root-to-blade swept ribbon profile (100% clean from all 360°!).
      2. ZBrush-style broad silky bristle clumps incised by crisp, narrow sweeping
         S-curved DamStandard-style V-creases + sleeker, taller calligraphy flick tip
         with subtle secondary upper wisp groove (`180x160` high-res loft).
      3. Opens up the hero conical ferrule window & raises the dramatic right-side
         crescent collar flare so the ferrule & rolled rim read prominently in front.
      4. Sharpens lower-shaft nested flame relief & diagonal ribbon sweep (B2 20-40% fix).
      5. Smoothly integrates rear-left vertical crescent crest fin with crisp edge bevels.

Usage:
    python labs/active/calligraphy_brush_staff/build_brush_head.py R01
    python labs/active/calligraphy_brush_staff/build_brush_head.py R02
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cosplaydad  # noqa: F401
import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold, smoothstep
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE_ROOT = find_drive_root()
LAB_DRIVE_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Calligraphy_Brush_Staff"
HEAD_CONCEPT_IMG = LAB_DRIVE_DIR / "concepts" / "concept_01_head_front_ortho.jpg"
HEAD_SESSION_DIR = LAB_DRIVE_DIR / "head_session"

HEAD_HEIGHT_MM = 536.0


@dataclass
class BrushHeadConfig:
    round_id: str = "R01"
    version: int = 1
    target_height_mm: float = HEAD_HEIGHT_MM
    shaft_radius_bot_mm: float = 14.0  # Ø28.0 mm adult grip
    dowel_bore_diam_mm: float = 13.30  # 1/2" (12.70 mm) dowel/rod + 0.30 mm radial clearance
    dowel_bore_z_top_mm: float = 300.0
    include_dowel_bore: bool = False

    # Ferrule proportions
    ferrule_z_bot: float = 186.0
    ferrule_z_top: float = 264.0
    ferrule_r_bot: float = 17.8
    ferrule_r_top: float = 27.6
    ferrule_lip_r: float = 31.2

    # Bristle head sculpting
    bristle_z_bot: float = 250.0
    bristle_z_top: float = HEAD_HEIGHT_MM
    bristle_belly_r: float = 50.0
    bristle_tip_x_mm: float = 9.8
    bristle_tip_y_mm: float = -3.2
    bristle_flute_depth_mm: float = 4.6
    bristle_twist_deg: float = 42.0
    bristle_nu: int = 136
    bristle_nv: int = 128

    # Ribbon geometry
    ribbon_thick_scale: float = 1.0
    ribbon_width_scale: float = 1.0
    ribbon_nu: int = 180
    ribbon_nv: int = 20

    # Paint-border groove depth
    paint_groove_mm: float = 1.2

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def get_head_config(round_id: str) -> BrushHeadConfig:
    rid = round_id.upper()
    if rid == "R01":
        return BrushHeadConfig(round_id="R01", version=1)
    if rid == "R02":
        return BrushHeadConfig(
            round_id="R02",
            version=2,
            ferrule_z_bot=180.0,
            ferrule_z_top=262.0,
            ferrule_r_bot=18.2,
            ferrule_r_top=27.2,
            ferrule_lip_r=31.0,
            bristle_z_bot=248.0,
            bristle_z_top=HEAD_HEIGHT_MM,
            bristle_belly_r=50.5,
            bristle_tip_x_mm=10.8,
            bristle_tip_y_mm=-2.8,
            bristle_flute_depth_mm=5.4,
            bristle_twist_deg=34.0,
            bristle_nu=180,
            bristle_nv=160,
            ribbon_thick_scale=0.88,
            ribbon_width_scale=1.0,
            ribbon_nu=220,
            ribbon_nv=24,
            paint_groove_mm=1.6,
        )
    if rid == "R03":
        return BrushHeadConfig(
            round_id="R03",
            version=3,
            ferrule_z_bot=182.0,
            ferrule_z_top=264.0,
            ferrule_r_bot=18.0,
            ferrule_r_top=27.4,
            ferrule_lip_r=31.0,
            bristle_z_bot=250.0,
            bristle_z_top=HEAD_HEIGHT_MM,
            bristle_belly_r=49.5,
            bristle_tip_x_mm=10.4,
            bristle_tip_y_mm=-2.8,
            bristle_flute_depth_mm=6.2,
            bristle_twist_deg=36.0,
            bristle_nu=192,
            bristle_nv=168,
            ribbon_thick_scale=0.74,
            ribbon_width_scale=1.0,
            ribbon_nu=220,
            ribbon_nv=24,
            paint_groove_mm=1.6,
        )
    if rid == "R04":
        return BrushHeadConfig(
            round_id="R04",
            version=4,
            ferrule_z_bot=182.0,
            ferrule_z_top=266.0,
            ferrule_r_bot=18.5,
            ferrule_r_top=28.2,
            ferrule_lip_r=32.4,
            bristle_z_bot=252.0,
            bristle_z_top=HEAD_HEIGHT_MM,
            bristle_belly_r=49.8,
            bristle_tip_x_mm=10.6,
            bristle_tip_y_mm=-3.0,
            bristle_flute_depth_mm=8.2,
            bristle_twist_deg=38.0,
            bristle_nu=200,
            bristle_nv=180,
            ribbon_thick_scale=0.62,
            ribbon_width_scale=1.0,
            ribbon_nu=240,
            ribbon_nv=26,
            paint_groove_mm=2.0,
        )
    if rid == "R05":
        return BrushHeadConfig(
            round_id="R05",
            version=5,
            ferrule_z_bot=182.0,
            ferrule_z_top=264.0,
            ferrule_r_bot=18.0,
            ferrule_r_top=27.4,
            ferrule_lip_r=31.0,
            bristle_z_bot=250.0,
            bristle_z_top=HEAD_HEIGHT_MM,
            bristle_belly_r=49.5,
            bristle_tip_x_mm=10.4,
            bristle_tip_y_mm=-2.8,
            bristle_flute_depth_mm=6.6,
            bristle_twist_deg=36.0,
            bristle_nu=220,
            bristle_nv=200,
            ribbon_thick_scale=0.74,
            ribbon_width_scale=1.0,
            ribbon_nu=220,
            ribbon_nv=24,
            paint_groove_mm=1.6,
        )
    if rid == "R06":
        return BrushHeadConfig(
            round_id="R06",
            version=6,
            ferrule_z_bot=182.0,
            ferrule_z_top=264.0,
            ferrule_r_bot=18.0,
            ferrule_r_top=27.4,
            ferrule_lip_r=31.0,
            bristle_z_bot=250.0,
            bristle_z_top=HEAD_HEIGHT_MM,
            bristle_belly_r=49.5,
            bristle_tip_x_mm=10.4,
            bristle_tip_y_mm=-2.8,
            bristle_flute_depth_mm=6.6,
            bristle_twist_deg=36.0,
            bristle_nu=220,
            bristle_nv=200,
            ribbon_thick_scale=0.72,
            ribbon_width_scale=1.0,
            ribbon_nu=280,
            ribbon_nv=24,
            paint_groove_mm=1.6,
        )
    if rid == "R07":
        # R07 Hero Detail Upgrade matching the user's zoomed Riot 3D close-up (`media_1798137683862_13856164.png`):
        #  1. GIANT CONCAVE-CUPPED, CENTER-SPINED CALLA-LILY LEAF SHIELD embracing ~60% of the bristle
        #     belly (Z=220..412 mm), sweeping seamlessly out of continuous Ribbon A with a raised central
        #     keel ridge & graceful inward S-flick tip!
        #  2. DRAMATIC CRESTING-WAVE DOWNWARD HOOK on the opposite side of the ferrule (Ribbon B arches
        #     boldly up & over the ferrule rim to Z=276 mm, then hooks sharply DOWNWARD to Z=230 mm
        #     creating the iconic open shadowed hook cavity right beside the exposed ferrule!).
        #  3. Bold proud beveled flat-band double-helix shaft wraps with deep shadow pockets & crisp
        #     exposed conical ferrule collar between the hook and the cupped leaf.
        return BrushHeadConfig(
            round_id="R07",
            version=7,
            ferrule_z_bot=184.0,
            ferrule_z_top=264.0,
            ferrule_r_bot=18.2,
            ferrule_r_top=27.8,
            ferrule_lip_r=31.0,
            bristle_z_bot=250.0,
            bristle_z_top=HEAD_HEIGHT_MM,
            bristle_belly_r=49.0,
            bristle_tip_x_mm=8.5,
            bristle_tip_y_mm=-2.4,
            bristle_flute_depth_mm=6.2,
            bristle_twist_deg=32.0,
            bristle_nu=220,
            bristle_nv=200,
            ribbon_thick_scale=1.0,
            ribbon_width_scale=1.0,
            ribbon_nu=260,
            ribbon_nv=28,
            paint_groove_mm=1.8,
        )
    if rid == "R08":
        # R08 BEST-OF-BOTH-WORLDS CHAMPION:
        #  - Preserves 100% of R06's sleek, tight, parallel same-handed TWIN SPIRALS from Z=32..220 mm
        #    (both ribbons 180 deg out of phase, zero chopped turns, zero opposite-handed crossings!)
        #  - Blooms seamlessly up top into the R07 Giant Cupped, Folded-Keel S-Flick Calla-Lily Leaf
        #    (Z=220..480 mm) on the right AND the Bold Square-Cut Cresting-Wave Downward Hook on the left!
        return BrushHeadConfig(
            round_id="R08",
            version=8,
            ferrule_z_bot=184.0,
            ferrule_z_top=264.0,
            ferrule_r_bot=18.2,
            ferrule_r_top=27.8,
            ferrule_lip_r=31.0,
            bristle_z_bot=250.0,
            bristle_z_top=HEAD_HEIGHT_MM,
            bristle_belly_r=49.0,
            bristle_tip_x_mm=8.5,
            bristle_tip_y_mm=-2.4,
            bristle_flute_depth_mm=6.2,
            bristle_twist_deg=32.0,
            bristle_nu=220,
            bristle_nv=200,
            ribbon_thick_scale=1.0,
            ribbon_width_scale=1.0,
            ribbon_nu=300,
            ribbon_nv=28,
            paint_groove_mm=1.8,
        )
    raise ValueError(f"Unknown head round_id: {round_id}")


# ==============================================================================
# Core Geometric Sweep Primitives
# ==============================================================================
def _normalize(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / max(1e-12, n)


def _beveled_ribbon_profile(nv: int, width: float, thick: float, arch: float = 0.0, crisp: bool = False) -> Tuple[np.ndarray, np.ndarray]:
    """Sleek lenticular / beveled calligraphy ribbon cross-section."""
    ang = np.linspace(0.0, 2.0 * math.pi, nv, endpoint=False)
    ca = np.cos(ang)
    sa = np.sin(ang)
    if crisp:
        # Knife-beveled sculptural silk ribbon: crisp tapered outer edges (>=1.5mm print-safe),
        # flat-to-slightly-cupped ribbon walls that catch razor-sharp studio highlights!
        s = 0.5 * width * np.sign(ca) * (np.abs(ca) ** 0.92)
        edge_taper = np.clip(1.0 - (ca * ca) ** 1.65, 0.0, 1.0)
        h_half = 0.5 * thick * (0.20 + 0.80 * (edge_taper ** 0.48))
        h = np.sign(sa) * (np.abs(sa) ** 0.65) * h_half
        h = h + arch * (1.0 - (ca * ca))
        return s, h
    s = 0.5 * width * np.sign(ca) * (np.abs(ca) ** 0.85)
    edge_taper = np.clip(1.0 - (ca * ca) ** 1.35, 0.0, 1.0)
    h_half = 0.5 * thick * (0.28 + 0.72 * (edge_taper ** 0.55))
    h = np.sign(sa) * (np.abs(sa) ** 0.75) * h_half
    h = h + arch * (1.0 - (ca * ca))
    return s, h


def _flared_blade_ribbon_profile(
    nv: int,
    r_inner_ext: float,
    r_outer_ext: float,
    thick_root: float,
    thick_edge: float,
    cup_z: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    R02 Architectural Calligraphic Ribbon Cross-Section (`(s_along_blade, h_normal)`):
    Sweeps seamlessly from an anchored inner root (`-r_inner_ext`, embedded inside the
    shaft/ferrule with zero protruding rear web blobs!) outward into a dramatic, razor-crisp
    calligraphic blade (`+r_outer_ext`) with sleek beveled edges (`>= 1.8 mm` print-safe!).
    """
    ang = np.linspace(0.0, 2.0 * math.pi, nv, endpoint=False)
    ca = np.cos(ang)
    sa = np.sin(ang)
    # Parameter t_blade in [0, 1] from inner root (ca=-1) to crisp outer ribbon edge (ca=+1)
    t_b = 0.5 * (1.0 + ca)
    s = -r_inner_ext + (r_inner_ext + r_outer_ext) * (t_b ** 0.94)
    # Crisp tapering thickness from solid inner root to razor-clean chamfered outer edge
    edge_drop = np.clip(1.0 - np.maximum(0.0, (t_b - 0.86) / 0.14) ** 1.8, 0.22, 1.0)
    root_drop = np.clip(1.0 - np.maximum(0.0, (0.10 - t_b) / 0.10) ** 1.8, 0.35, 1.0)
    local_th = (thick_root * (1.0 - 0.45 * t_b) + thick_edge * (0.45 * t_b)) * edge_drop * root_drop
    # Sleek slightly concave/flat calligraphic ribbon face
    h = 0.5 * local_th * np.sign(sa) * (np.abs(sa) ** 0.70)
    # Graceful parabolic bowl/cupping along blade span (makes wide collars look like sculpted silk!)
    h = h + cup_z * (t_b ** 1.65)
    return s, h


def sweep_helical_ribbon(
    ctrl_pts: Sequence[Tuple[float, float, float, float, float, float, float]],
    nu: int = 160,
    nv: int = 20,
    taper_start: float = 0.06,
    taper_end: float = 0.08,
    arch_scale: float = 0.0,
    crisp: bool = False,
) -> mf.Manifold:
    """R01 helical ribbon sweep (kept intact for R01 reproducibility)."""
    arr = np.asarray(ctrl_pts, dtype=np.float64)
    ts = arr[:, 0]
    cs_ang = CubicSpline(ts, np.deg2rad(arr[:, 1]), bc_type="natural")
    cs_rad = CubicSpline(ts, arr[:, 2], bc_type="natural")
    cs_z = CubicSpline(ts, arr[:, 3], bc_type="natural")
    cs_w = CubicSpline(ts, arr[:, 4], bc_type="natural")
    cs_th = CubicSpline(ts, arr[:, 5], bc_type="natural")
    cs_tilt = CubicSpline(ts, np.deg2rad(arr[:, 6]), bc_type="natural")

    u_grid = np.linspace(ts[0], ts[-1], nu)
    ang = cs_ang(u_grid)
    rad = np.maximum(2.0, cs_rad(u_grid))
    zz = cs_z(u_grid)

    centers = np.column_stack([rad * np.cos(ang), rad * np.sin(ang), zz])
    tangents = np.gradient(centers, axis=0)
    tangents = tangents / np.maximum(1e-9, np.linalg.norm(tangents, axis=1, keepdims=True))

    rings: List[np.ndarray] = []
    u_span = max(1e-6, ts[-1] - ts[0])
    for i, u in enumerate(u_grid):
        u_norm = (u - ts[0]) / u_span
        t_vec = tangents[i]
        r_out = np.array([math.cos(ang[i]), math.sin(ang[i]), 0.0], dtype=np.float64)
        n_base = r_out - np.dot(r_out, t_vec) * t_vec
        if np.linalg.norm(n_base) < 1e-4:
            n_base = np.array([0.0, 0.0, 1.0]) - np.dot(np.array([0.0, 0.0, 1.0]), t_vec) * t_vec
        n_base = _normalize(n_base)
        b_base = _normalize(np.cross(t_vec, n_base))
        if b_base[2] < 0.0:
            b_base = -b_base

        tilt = float(cs_tilt(u))
        ct, st = math.cos(tilt), math.sin(tilt)
        n_vec = ct * n_base + st * b_base
        b_vec = -st * n_base + ct * b_base

        e_start = smoothstep(0.0, taper_start, u_norm) if taper_start > 1e-6 else 1.0
        e_end = smoothstep(0.0, taper_end, 1.0 - u_norm) if taper_end > 1e-6 else 1.0
        env = max(0.05, min(e_start, e_end))

        w_i = max(1.2, float(cs_w(u)) * env)
        th_i = max(1.0, float(cs_th(u)) * (0.28 + 0.72 * env))
        arch_i = arch_scale * w_i * 0.08 * env

        s_prof, h_prof = _beveled_ribbon_profile(nv, w_i, th_i, arch=arch_i, crisp=crisp)
        ring = centers[i][None, :] + s_prof[:, None] * b_vec[None, :] + h_prof[:, None] * n_vec[None, :]
        rings.append(ring)

    p_start = centers[0] - tangents[0] * (1.8 if taper_start > 1e-6 else 0.0)
    p_end = centers[-1] + tangents[-1] * (2.2 if taper_end > 1e-6 else 0.0)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True, start_center=p_start, end_center=p_end)


def sweep_rooted_calligraphic_ribbon(
    ctrl_pts: Sequence[Tuple[float, float, float, float, float, float, float, float]],
    nu: int = 200,
    nv: int = 24,
    taper_start: float = 0.05,
    taper_end: float = 0.08,
    cup_scale: float = 0.0,
) -> mf.Manifold:
    """
    R02 Root-Anchored Helical Calligraphic Ribbon Sweep:
      ctrl_pt = `(t, angle_deg, r_anchor_mm, z_anchor_mm, blade_reach_mm, root_embed_mm, thick_mm, flare_deg)`
    where:
      - `(r_anchor_mm, z_anchor_mm)` lies cleanly along the shaft/ferrule surface!
      - The ribbon extends inward by `root_embed_mm` (guaranteed 100% hidden structural bond
        with ZERO rear web lumps!) and flares outward/upward by `blade_reach_mm` at `flare_deg`
        (`0 deg` = straight radially outward, `+90 deg` = straight upward `+Z`!).
    """
    arr = np.asarray(ctrl_pts, dtype=np.float64)
    ts = arr[:, 0]
    cs_ang = CubicSpline(ts, np.deg2rad(arr[:, 1]), bc_type="natural")
    cs_rad = CubicSpline(ts, arr[:, 2], bc_type="natural")
    cs_z = CubicSpline(ts, arr[:, 3], bc_type="natural")
    cs_reach = CubicSpline(ts, arr[:, 4], bc_type="natural")
    cs_emb = CubicSpline(ts, arr[:, 5], bc_type="natural")
    cs_th = CubicSpline(ts, arr[:, 6], bc_type="natural")
    cs_flare = CubicSpline(ts, np.deg2rad(arr[:, 7]), bc_type="natural")

    u_grid = np.linspace(ts[0], ts[-1], nu)
    ang = cs_ang(u_grid)
    rad = np.maximum(2.0, cs_rad(u_grid))
    zz = cs_z(u_grid)

    centers = np.column_stack([rad * np.cos(ang), rad * np.sin(ang), zz])
    tangents = np.gradient(centers, axis=0)
    tangents = tangents / np.maximum(1e-9, np.linalg.norm(tangents, axis=1, keepdims=True))

    rings: List[np.ndarray] = []
    u_span = max(1e-6, ts[-1] - ts[0])
    for i, u in enumerate(u_grid):
        u_norm = (u - ts[0]) / u_span
        t_vec = tangents[i]
        r_out = np.array([math.cos(ang[i]), math.sin(ang[i]), 0.0], dtype=np.float64)
        n_rad = r_out - np.dot(r_out, t_vec) * t_vec
        if np.linalg.norm(n_rad) < 1e-4:
            n_rad = np.array([0.0, 0.0, 1.0]) - np.dot(np.array([0.0, 0.0, 1.0]), t_vec) * t_vec
        n_rad = _normalize(n_rad)
        b_up = _normalize(np.cross(t_vec, n_rad))
        if b_up[2] < 0.0:
            b_up = -b_up

        # Blade extension direction: flare_deg = 0 -> pure radial outward; +90 -> pure upward +Z
        fl = float(cs_flare(u))
        blade_dir = math.cos(fl) * n_rad + math.sin(fl) * b_up
        # Thickness normal orthogonal to both tangent and blade_dir (pointing upward/inward)
        thick_dir = _normalize(np.cross(t_vec, blade_dir))
        if thick_dir[2] < 0.0:
            thick_dir = -thick_dir

        e_start = smoothstep(0.0, taper_start, u_norm) if taper_start > 1e-6 else 1.0
        e_end = smoothstep(0.0, taper_end, 1.0 - u_norm) if taper_end > 1e-6 else 1.0
        env = max(0.04, min(e_start, e_end))

        reach_i = max(1.0, float(cs_reach(u)) * env)
        emb_i = max(1.0, float(cs_emb(u)) * (0.45 + 0.55 * env))
        th_i = max(1.4, float(cs_th(u)) * (0.35 + 0.65 * env))
        cup_i = cup_scale * reach_i * 0.14 * env

        s_prof, h_prof = _flared_blade_ribbon_profile(
            nv,
            r_inner_ext=emb_i,
            r_outer_ext=reach_i,
            thick_root=th_i * 1.15,
            thick_edge=th_i * 0.72,
            cup_z=cup_i,
        )
        ring = centers[i][None, :] + s_prof[:, None] * blade_dir[None, :] + h_prof[:, None] * thick_dir[None, :]
        rings.append(ring)

    p_start = centers[0] - tangents[0] * (2.0 if taper_start > 1e-6 else 0.0)
    p_end = centers[-1] + tangents[-1] * (2.5 if taper_end > 1e-6 else 0.0)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True, start_center=p_start, end_center=p_end)


def sweep_xyz_ribbon(
    ctrl_pts: Sequence[Tuple[float, float, float, float, float, float, float, float, float]],
    nu: int = 120,
    nv: int = 20,
    taper_start: float = 0.05,
    taper_end: float = 0.12,
    arch_scale: float = 0.0,
    crisp: bool = False,
) -> mf.Manifold:
    """Sweep a 3D calligraphic ribbon/fin in explicit Cartesian coordinates."""
    arr = np.asarray(ctrl_pts, dtype=np.float64)
    ts = arr[:, 0]
    cs = [CubicSpline(ts, arr[:, k], bc_type="natural") for k in range(1, 9)]
    u_grid = np.linspace(ts[0], ts[-1], nu)

    centers = np.column_stack([cs[0](u_grid), cs[1](u_grid), cs[2](u_grid)])
    tangents = np.gradient(centers, axis=0)
    tangents = tangents / np.maximum(1e-9, np.linalg.norm(tangents, axis=1, keepdims=True))

    rings: List[np.ndarray] = []
    u_span = max(1e-6, ts[-1] - ts[0])
    for i, u in enumerate(u_grid):
        u_norm = (u - ts[0]) / u_span
        t_vec = tangents[i]
        n_hint = np.array([cs[5](u), cs[6](u), cs[7](u)], dtype=np.float64)
        n_vec = n_hint - np.dot(n_hint, t_vec) * t_vec
        n_vec = _normalize(n_vec)
        b_vec = _normalize(np.cross(t_vec, n_vec))

        e_start = smoothstep(0.0, taper_start, u_norm) if taper_start > 1e-6 else 1.0
        e_end = smoothstep(0.0, taper_end, 1.0 - u_norm) if taper_end > 1e-6 else 1.0
        env = max(0.04, min(e_start, e_end))

        w_i = max(1.2, float(cs[3](u)) * env)
        th_i = max(1.0, float(cs[4](u)) * (0.28 + 0.72 * env))
        arch_i = arch_scale * w_i * 0.08 * env

        s_prof, h_prof = _beveled_ribbon_profile(nv, w_i, th_i, arch=arch_i, crisp=crisp)
        ring = centers[i][None, :] + s_prof[:, None] * b_vec[None, :] + h_prof[:, None] * n_vec[None, :]
        rings.append(ring)

    p_start = centers[0] - tangents[0] * (1.2 if taper_start > 1e-6 else 0.0)
    p_end = centers[-1] + tangents[-1] * (2.5 if taper_end > 1e-6 else 0.0)
    return loft_rings_manifold(rings, cap_start=True, cap_end=True, start_center=p_start, end_center=p_end)


def lathe_profile(zr_pts: Sequence[Tuple[float, float]], n_theta: int = 112) -> mf.Manifold:
    """Revolve a `(z, radius)` profile smoothly around the Z-axis into a watertight manifold."""
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    ct, st = np.cos(thetas), np.sin(thetas)
    rings: List[np.ndarray] = []
    for z, r in zr_pts:
        r_safe = max(0.5, float(r))
        rings.append(np.column_stack([r_safe * ct, r_safe * st, np.full(n_theta, float(z))]))
    return loft_rings_manifold(
        rings,
        cap_start=True,
        cap_end=True,
        start_center=np.array([0.0, 0.0, float(zr_pts[0][0])]),
        end_center=np.array([0.0, 0.0, float(zr_pts[-1][0])]),
    )


# ==============================================================================
# Hero Assembly Components
# ==============================================================================
def build_shaft_and_ferrule(cfg: BrushHeadConfig) -> mf.Manifold:
    rb = cfg.shaft_radius_bot_mm
    g = cfg.paint_groove_mm
    zb = cfg.ferrule_z_bot
    zr_clean = [
        (0.0, rb),
        (30.0, rb + 0.3),
        (80.0, rb + 1.0),
        (135.0, rb + 2.0),
        (zb - 8.0, rb + 3.0),
        (zb - 1.5, rb + 2.8),
        # Crisp recessed paint-border V-groove at shaft-to-ferrule junction
        (zb, rb + 2.8 - g),
        (zb + 2.2, cfg.ferrule_r_bot + 1.4),
        # Stepped lower ferrule cuff ring
        (zb + 5.5, cfg.ferrule_r_bot + 1.7),
        (zb + 9.5, cfg.ferrule_r_bot + 0.4),
        (zb + 12.5, cfg.ferrule_r_bot + 0.0),
        # Smooth conical ferrule body flaring cleanly up to thick rolled collar
        (zb + 28.0, cfg.ferrule_r_bot + 2.5),
        (zb + 46.0, cfg.ferrule_r_bot + 5.8),
        (cfg.ferrule_z_top - 16.0, cfg.ferrule_r_top - 0.8),
        (cfg.ferrule_z_top - 11.5, cfg.ferrule_r_top - 1.2),
        (cfg.ferrule_z_top - 8.5, cfg.ferrule_lip_r - 1.0),
        (cfg.ferrule_z_top - 5.0, cfg.ferrule_lip_r),
        (cfg.ferrule_z_top - 1.8, cfg.ferrule_lip_r - 0.5),
        (cfg.ferrule_z_top + 0.6, cfg.ferrule_lip_r - 2.4),
        # Deep crisp paint-border recess where bristles seat inside rolled ferrule lip!
        (cfg.ferrule_z_top + 2.2, cfg.ferrule_lip_r - 5.8),
        (cfg.ferrule_z_top + 2.8, cfg.ferrule_lip_r - 7.5),
    ]
    return lathe_profile(zr_clean, n_theta=128)


def build_calligraphy_bristles(cfg: BrushHeadConfig) -> mf.Manifold:
    """
    R01 vs R02 sculpted calligraphy bristle head:
      - R02 upgrades to broad, lush silky bristle domes separated by crisp, narrow
        sweeping S-curved DamStandard-style V-incisions (eliminating R01's uniform
        corrugated garlic look!) plus a sleeker, taller calligraphy flick tip!
    """
    z0 = cfg.bristle_z_bot
    z1 = cfg.bristle_z_top
    H = z1 - z0

    if cfg.version == 1:
        u_ctrl = np.array([0.00, 0.04, 0.10, 0.18, 0.28, 0.36, 0.45, 0.56, 0.68, 0.78, 0.87, 0.94, 0.985, 1.00])
        r_ctrl = np.array([22.0, 25.8, 32.5, 41.5, 48.2, cfg.bristle_belly_r, 48.6, 44.0, 35.8, 26.5, 16.8, 9.4, 4.0, 1.5])
        u_sp = np.array([0.00, 0.25, 0.50, 0.72, 0.85, 0.93, 1.00])
        x_sp = np.array([0.0, 0.6, 1.8, 0.2, -2.0, 1.8, cfg.bristle_tip_x_mm])
        y_sp = np.array([0.0, 0.0, 0.5, 0.2, -0.8, -1.8, cfg.bristle_tip_y_mm])
    else:
        # R02/R03: Fuller lower-belly swell right above ferrule, sleeker upper taper (trims R01 upper-right blue!)
        u_ctrl = np.array([0.00, 0.04, 0.11, 0.20, 0.30, 0.39, 0.49, 0.60, 0.71, 0.80, 0.88, 0.94, 0.982, 1.00])
        r_ctrl = np.array([22.5, 25.5, 33.8, 43.2, 48.8, cfg.bristle_belly_r, 47.8, 41.8, 32.8, 23.2, 14.8, 8.2, 3.4, 1.3])
        u_sp = np.array([0.00, 0.22, 0.45, 0.68, 0.82, 0.91, 0.965, 1.00])
        x_sp = np.array([0.0, 0.5, 1.8, 0.2, -2.5, -0.4, 4.6, cfg.bristle_tip_x_mm])
        y_sp = np.array([0.0, 0.0, 0.4, 0.1, -0.7, -1.5, -2.2, cfg.bristle_tip_y_mm])

    cs_r = CubicSpline(u_ctrl, r_ctrl, bc_type="clamped")
    cs_cx = CubicSpline(u_sp, x_sp, bc_type="natural")
    cs_cy = CubicSpline(u_sp, y_sp, bc_type="natural")

    if cfg.version == 1:
        groove_specs = [
            (-138.0, 1.00, 0.22, 1.10, 0.03, 0.94),
            (-102.0, 1.15, 0.24, 1.15, 0.03, 0.96),
            (-66.0,  0.95, 0.22, 1.05, 0.04, 0.92),
            (-34.0,  0.88, 0.23, 1.00, 0.04, 0.88),
            (-2.0,   0.85, 0.24, 0.95, 0.05, 0.86),
            (34.0,   0.92, 0.25, 1.00, 0.04, 0.90),
            (74.0,   0.98, 0.25, 1.05, 0.04, 0.92),
            (114.0,  0.92, 0.24, 1.00, 0.04, 0.90),
            (152.0,  0.90, 0.23, 1.05, 0.04, 0.88),
            (-172.0, 0.82, 0.21, 1.00, 0.05, 0.85),
            (-120.0, 0.48, 0.13, 1.12, 0.06, 0.72),
            (-84.0,  0.52, 0.13, 1.08, 0.05, 0.62),
            (-50.0,  0.46, 0.13, 1.02, 0.07, 0.74),
            (16.0,   0.45, 0.14, 0.98, 0.08, 0.70),
            (94.0,   0.48, 0.14, 1.02, 0.07, 0.72),
            (134.0,  0.45, 0.14, 1.00, 0.08, 0.70),
        ]
    else:
        # R02: Broad lush smooth bristle clumps separated by crisp NARROW DamStandard S-creases!
        # Notice the front face (-135..-45 deg) has a wide, pillowy smooth central dome (-95..-65)
        # flanked by razor-crisp sweeping primary incisions — matching concept_01_head_front_ortho.jpg!
        groove_specs = [
            # (base_angle_deg, depth_w, narrow_width_rad, twist_mult, u_start, u_end)
            (-146.0, 0.95, 0.11, 1.12, 0.03, 0.86),  # left outer edge sweeping crease
            (-118.0, 1.25, 0.12, 1.18, 0.02, 0.96),  # HERO main center-left S-incision sweeping to tip!
            (-54.0,  1.10, 0.11, 1.08, 0.03, 0.88),  # HERO right-front dramatic crease (leaves lush broad central dome!)
            (-26.0,  0.90, 0.10, 1.02, 0.04, 0.82),  # far right-front bristle clump crease
            (14.0,   0.95, 0.11, 1.00, 0.04, 0.88),  # right-side crease
            (58.0,   1.05, 0.12, 1.05, 0.03, 0.90),  # back-right broad clump boundary
            (108.0,  1.10, 0.12, 1.08, 0.03, 0.92),  # back-center sweeping crease
            (156.0,  1.00, 0.11, 1.04, 0.04, 0.88),  # back-left broad clump boundary
            # Delicate shorter lower-base & mid-belly fine hair splits (adds organic naturalism without corrugation!)
            (-132.0, 0.65, 0.075, 1.15, 0.02, 0.44),
            (-98.0,  0.55, 0.070, 1.12, 0.02, 0.34),
            (-76.0,  0.58, 0.070, 1.08, 0.02, 0.36),
            (-40.0,  0.62, 0.075, 1.04, 0.03, 0.46),
            (-104.0, 0.72, 0.085, 1.25, 0.72, 0.97),  # subtle upper-tip calligraphic wisp split!
            (84.0,   0.52, 0.075, 1.02, 0.03, 0.42),
            (132.0,  0.52, 0.075, 1.02, 0.03, 0.44),
        ]

    thetas_base = np.linspace(0.0, 2.0 * math.pi, cfg.bristle_nv, endpoint=False)
    us = np.linspace(0.0, 1.0, cfg.bristle_nu)
    rings: List[np.ndarray] = []
    twist_rad_total = math.radians(cfg.bristle_twist_deg)

    for u in us:
        z = z0 + u * H
        r0 = max(1.2, float(cs_r(u)))
        cx = float(cs_cx(u))
        cy = float(cs_cy(u))

        twist_u = twist_rad_total * (0.62 * u + 0.38 * math.sin(math.pi * u))
        # R05: Rotate ring vertices ALONG the sweeping bristle twist so quad edges follow
        # every S-curve groove cleanly with ZERO diagonal-triangulation zipper aliasing!
        thetas = (thetas_base - twist_u * 1.08) if cfg.version >= 5 else thetas_base
        r_theta = np.full_like(thetas, r0)
        belly_env = smoothstep(0.02, 0.14, u) * smoothstep(0.0, 0.16, 1.0 - u)
        if cfg.version == 1:
            r_theta += (1.1 * belly_env) * np.cos(3.0 * (thetas - twist_u * 0.5) + 0.6)
        else:
            r_theta += (1.4 * belly_env) * np.cos(2.0 * (thetas + math.radians(82.0) - twist_u * 0.4))

        groove_sum = np.zeros_like(thetas)
        sharp_exp = 1.35 if cfg.version == 1 else (0.76 if cfg.version == 4 else (1.05 if cfg.version >= 5 else 0.92))
        for ang_deg, w_d, w_rad, tw_m, u_s, u_e in groove_specs:
            gu = smoothstep(u_s, min(u_s + 0.09, u_e - 0.02), u) * smoothstep(0.0, min(0.15, (u_e - u_s) * 0.45), u_e - u)
            if gu <= 1e-4:
                continue
            # R05 locks all primary grooves strictly onto the rotated helical mesh flow (tw_m=1.08) -> zero zipper!
            eff_tw = 1.08 if cfg.version >= 5 else tw_m
            center_ang = math.radians(ang_deg) - twist_u * eff_tw
            d_ang = np.arctan2(np.sin(thetas - center_ang), np.cos(thetas - center_ang))
            norm_d = np.abs(d_ang) / max(0.04, w_rad)
            v_cut = np.exp(-(norm_d ** sharp_exp))
            flank_gain = 0.16 if cfg.version == 1 else (0.34 if cfg.version == 4 else 0.26)
            flank = flank_gain * np.exp(-((norm_d - 1.38) ** 2) / 0.45)
            groove_sum += gu * w_d * (v_cut - flank)

        max_cut = min(cfg.bristle_flute_depth_mm, r0 * (0.30 if cfg.version == 4 else 0.26))
        r_final = np.maximum(1.1, r_theta - max_cut * np.clip(groove_sum, -0.45, 1.40))

        ring = np.column_stack([
            cx + r_final * np.cos(thetas),
            cy + r_final * np.sin(thetas),
            np.full_like(thetas, z),
        ])
        rings.append(ring)

    tip_pt = np.array([cfg.bristle_tip_x_mm + 0.8, cfg.bristle_tip_y_mm - 0.3, z1 + 1.4])
    return loft_rings_manifold(
        rings,
        cap_start=True,
        cap_end=True,
        start_center=np.array([0.0, 0.0, z0]),
        end_center=tip_pt,
    )


def build_calligraphic_ribbons_v1(cfg: BrushHeadConfig) -> List[mf.Manifold]:
    """Original R01 ribbon builder preserved strictly for reproducibility."""
    ws = cfg.ribbon_width_scale
    ts = cfg.ribbon_thick_scale
    parts: List[mf.Manifold] = []
    main_ctrl = [
        (0.00,  -38.0, 15.2,  42.0,  7.0 * ws, 4.2 * ts,  10.0),
        (0.06,    5.0, 22.8,  80.0, 16.0 * ws, 5.4 * ts,  14.0),
        (0.13,   90.0, 21.0, 102.0, 18.0 * ws, 5.8 * ts,   8.0),
        (0.21,  185.0, 22.5, 118.0, 21.0 * ws, 6.2 * ts,  12.0),
        (0.28,  255.0, 25.0, 134.0, 25.0 * ws, 6.5 * ts,  18.0),
        (0.36,  350.0, 39.5, 150.0, 34.0 * ws, 6.8 * ts,  28.0),
        (0.45,  445.0, 28.5, 168.0, 27.0 * ws, 6.5 * ts,  14.0),
        (0.54,  540.0, 31.5, 184.0, 28.0 * ws, 6.5 * ts,  16.0),
        (0.63,  625.0, 29.5, 200.0, 31.0 * ws, 6.8 * ts,  22.0),
        (0.73,  710.0, 62.5, 232.0, 56.0 * ws, 7.6 * ts,  36.0),
        (0.83,  785.0, 52.0, 258.0, 50.0 * ws, 7.2 * ts,  26.0),
        (0.92,  860.0, 36.0, 278.0, 36.0 * ws, 6.4 * ts,  16.0),
        (1.00,  935.0, 25.0, 286.0, 16.0 * ws, 5.0 * ts,   8.0),
    ]
    parts.append(sweep_helical_ribbon(main_ctrl, nu=cfg.ribbon_nu, nv=cfg.ribbon_nv, taper_start=0.05, taper_end=0.07, arch_scale=0.55))
    front_petal_ctrl = [
        (0.00,  110.0, 26.0, 202.0, 20.0 * ws, 5.5 * ts,  10.0),
        (0.22,  162.0, 48.0, 214.0, 42.0 * ws, 6.8 * ts,  32.0),
        (0.45,  196.0, 56.5, 224.0, 44.0 * ws, 7.2 * ts,  34.0),
        (0.70,  238.0, 41.5, 236.0, 36.0 * ws, 6.6 * ts,  22.0),
        (0.88,  266.0, 34.5, 252.0, 22.0 * ws, 5.6 * ts,  12.0),
        (1.00,  284.0, 31.0, 268.0,  4.0 * ws, 3.6 * ts,   4.0),
    ]
    parts.append(sweep_helical_ribbon(front_petal_ctrl, nu=110, nv=cfg.ribbon_nv, taper_start=0.06, taper_end=0.14, arch_scale=0.45))
    crest_ctrl = [
        (0.00, -16.0,  14.0, 240.0, 34.0 * ws, 7.5 * ts,  0.15, -0.95, 0.20),
        (0.20, -38.0,  14.0, 256.0, 44.0 * ws, 7.2 * ts,  0.22, -0.94, 0.18),
        (0.42, -56.0,  11.0, 278.0, 42.0 * ws, 6.8 * ts,  0.25, -0.94, 0.14),
        (0.64, -66.5,   8.0, 302.0, 32.0 * ws, 6.2 * ts,  0.22, -0.95, 0.10),
        (0.84, -63.0,   5.5, 326.0, 18.0 * ws, 5.2 * ts,  0.18, -0.97, 0.06),
        (1.00, -52.5,   4.0, 348.0,  3.5 * ws, 3.4 * ts,  0.15, -0.98, 0.04),
    ]
    parts.append(sweep_xyz_ribbon(crest_ctrl, nu=96, nv=cfg.ribbon_nv, taper_start=0.02, taper_end=0.16, arch_scale=0.35))
    lower_hook_ctrl = [
        (0.00,  -45.0, 15.0,  82.0,  6.0 * ws, 4.5 * ts,  12.0),
        (0.35,  -85.0, 19.5,  96.0, 14.5 * ws, 6.0 * ts,  18.0),
        (0.70, -120.0, 20.0, 114.0, 13.0 * ws, 5.6 * ts,  14.0),
        (1.00,  -92.0, 17.0, 128.0,  5.0 * ws, 4.0 * ts,   8.0),
    ]
    parts.append(sweep_helical_ribbon(lower_hook_ctrl, nu=64, nv=16, taper_start=0.12, taper_end=0.14, arch_scale=0.3))
    flame_ctrl = [
        (0.00, -108.0, 16.5, 142.0,  7.0 * ws, 5.0 * ts,  10.0),
        (0.35,  -95.0, 23.0, 160.0, 18.0 * ws, 7.2 * ts,  16.0),
        (0.70,  -82.0, 22.5, 178.0, 14.0 * ws, 6.2 * ts,  12.0),
        (1.00,  -66.0, 18.5, 196.0,  4.0 * ws, 4.0 * ts,   6.0),
    ]
    parts.append(sweep_helical_ribbon(flame_ctrl, nu=64, nv=16, taper_start=0.12, taper_end=0.16, arch_scale=0.4))
    web_upper = sweep_helical_ribbon([(0.00, 625.0, 19.0, 202.0, 18.0, 7.0, 18.0), (0.35, 695.0, 36.0, 226.0, 28.0, 7.5, 28.0), (0.70, 765.0, 34.0, 250.0, 26.0, 7.5, 20.0), (1.00, 845.0, 24.0, 270.0, 16.0, 6.5, 10.0)], nu=72, nv=14, taper_start=0.05, taper_end=0.05)
    web_petal = sweep_helical_ribbon([(0.00, 140.0, 21.0, 212.0, 20.0, 7.0, 22.0), (0.50, 195.0, 35.0, 224.0, 24.0, 7.5, 26.0), (1.00, 250.0, 24.0, 240.0, 16.0, 6.5, 16.0)], nu=56, nv=14, taper_start=0.05, taper_end=0.05)
    web_low = sweep_helical_ribbon([(0.00, 280.0, 16.0, 138.0, 16.0, 6.5, 18.0), (0.50, 350.0, 26.0, 150.0, 20.0, 7.0, 22.0), (1.00, 420.0, 18.0, 164.0, 16.0, 6.5, 12.0)], nu=48, nv=14, taper_start=0.05, taper_end=0.05)
    parts.extend([web_upper, web_petal, web_low])
    return parts


def build_calligraphic_ribbons_v2(cfg: BrushHeadConfig) -> List[mf.Manifold]:
    """
    R02 Root-Anchored Sculpted Calligraphic Ribbons — ZERO bulky rear webs!
    Every ribbon anchors cleanly inside the shaft/ferrule core and billows outward
    into razor-sharp, silky cupped calligraphic collars clean from all 360 degrees!
    """
    ts = cfg.ribbon_thick_scale
    parts: List[mf.Manifold] = []

    # 1. MAIN CONTINUOUS ROOT-ANCHORED CALLIGRAPHIC HELICAL RIBBON
    # (t, angle_deg, r_anchor_mm, z_anchor_mm, blade_reach_mm, root_embed_mm, thick_mm, flare_deg)
    # Note: flare_deg = 25..55 tilts the ribbon blade UPWARD & OUTWARD like a blooming calla lily collar,
    # exposing the smooth conical ferrule cleanly inside the center pocket!
    main_ctrl = [
        (0.00,  -36.0, 13.5,  38.0,  5.0,  4.0, 4.2 * ts,  52.0),  # crisp pointed lower tail hugging shaft
        (0.06,    4.0, 14.2,  82.0, 16.0,  4.5, 5.2 * ts,  36.0),  # sleek lower-right flare (X~+27)
        (0.13,   90.0, 14.5, 100.0, 13.5,  4.5, 5.4 * ts,  30.0),  # tight clean wrap behind shaft
        (0.21,  188.0, 15.0, 114.0, 15.0,  5.0, 5.6 * ts,  32.0),  # emerges cleanly on left-front
        (0.28,  256.0, 15.5, 130.0, 17.5,  5.0, 5.8 * ts,  34.0),  # diagonal rising front wrap
        (0.36,  352.0, 16.5, 148.0, 32.5,  5.5, 6.2 * ts,  28.0),  # BOLD lower-right sweeping wing fold (X~+45)!
        (0.45,  445.0, 17.0, 166.0, 19.5,  5.5, 5.8 * ts,  34.0),  # tucks smoothly around rear-right
        (0.54,  544.0, 17.5, 180.0, 21.5,  6.0, 5.8 * ts,  32.0),  # sweeps around left-side below ferrule
        (0.62,  624.0, 19.0, 194.0, 22.0,  6.5, 6.0 * ts,  24.0),  # diagonal sweep across lower ferrule front (leaves upper ferrule CLEAR!)
        (0.73,  710.0, 22.0, 216.0, 56.5,  8.0, 6.8 * ts,  30.0),  # HERO WIDE RIGHT CRESCENT COLLAR (X~+72, billowing gracefully upward!)
        (0.83,  785.0, 24.5, 246.0, 44.0,  8.5, 6.5 * ts,  42.0),  # sweeps high & sleek behind right cheek of bristles!
        (0.92,  865.0, 26.0, 272.0, 24.0,  8.0, 5.8 * ts,  48.0),  # blends gracefully behind rear bristle belly
        (1.00,  945.0, 23.0, 286.0,  7.0,  6.0, 4.4 * ts,  55.0),  # seats flush into back of bristle/crest!
    ]
    parts.append(
        sweep_rooted_calligraphic_ribbon(
            main_ctrl,
            nu=cfg.ribbon_nu,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.08,
            cup_scale=0.45,
        )
    )

    # 2. FORWARD CURLING FERRULE-RIM PETAL (Clean 360° root anchor — zero rear lump!)
    # Anchors smoothly into the left/back-left ferrule surface, swells cleanly out to X~-60 on the left,
    # then curls across the front-left of the ferrule rising to a razor-sharp upward tip across the rim!
    front_petal_ctrl = [
        (0.00,  112.0, 21.0, 204.0,  9.0,  6.0, 5.0 * ts,  35.0),  # tucked smoothly into rear-left ferrule (zero poke-out!)
        (0.20,  158.0, 22.0, 210.0, 32.0,  7.0, 6.0 * ts,  28.0),
        (0.44,  196.0, 23.5, 218.0, 40.0,  7.5, 6.4 * ts,  22.0),  # BOLD left-side silhouette curve (X~-60)!
        (0.68,  238.0, 24.5, 232.0, 27.0,  7.0, 6.0 * ts,  32.0),  # wraps smoothly across front-left ferrule
        (0.86,  265.0, 25.5, 248.0, 17.5,  6.5, 5.2 * ts,  46.0),  # sweeps up across rolled ferrule lip
        (1.00,  284.0, 27.5, 266.0,  4.0,  4.0, 3.4 * ts,  62.0),  # sharp upward calligraphy lip point!
    ]
    parts.append(
        sweep_rooted_calligraphic_ribbon(
            front_petal_ctrl,
            nu=128,
            nv=cfg.ribbon_nv,
            taper_start=0.08,
            taper_end=0.12,
            cup_scale=0.35,
        )
    )

    # 3. REAR-LEFT VERTICAL CRESCENT CREST FIN (Cleanly rooted behind ferrule/bristles, graceful arc!)
    crest_ctrl = [
        (0.00, -14.0,  14.0, 240.0, 30.0, 7.0 * ts,  0.14, -0.96, 0.18),
        (0.20, -37.0,  13.5, 256.0, 42.0, 6.8 * ts,  0.20, -0.95, 0.16),
        (0.42, -56.0,  10.5, 278.0, 41.0, 6.4 * ts,  0.22, -0.95, 0.12),
        (0.64, -67.5,   7.5, 304.0, 30.0, 5.8 * ts,  0.20, -0.96, 0.08),  # outer left sweep (X~-72)!
        (0.84, -63.0,   5.0, 328.0, 16.5, 4.8 * ts,  0.16, -0.97, 0.05),
        (1.00, -51.5,   3.5, 350.0,  3.2, 3.2 * ts,  0.14, -0.98, 0.03),  # razor-crisp upward crescent tip!
    ]
    parts.append(
        sweep_xyz_ribbon(
            crest_ctrl,
            nu=108,
            nv=cfg.ribbon_nv,
            taper_start=0.02,
            taper_end=0.16,
            arch_scale=0.32,
        )
    )

    # 4. CRISP NESTED LOWER-SHAFT FRONT CALLIGRAPHIC FLOURISHES (Fixes B2 20-40% interior score!)
    # 4a. Lower curved hook hugging the front-left of shaft (Z~80..126)
    lower_hook_ctrl = [
        (0.00,  -42.0, 13.8,  80.0,  4.5, 3.5, 4.5 * ts, 35.0),
        (0.35,  -82.0, 14.5,  96.0, 10.5, 4.5, 5.8 * ts, 30.0),
        (0.72, -118.0, 15.0, 114.0,  9.5, 4.5, 5.4 * ts, 38.0),
        (1.00,  -94.0, 14.8, 128.0,  3.5, 3.5, 3.8 * ts, 50.0),
    ]
    parts.append(sweep_rooted_calligraphic_ribbon(lower_hook_ctrl, nu=72, nv=18, taper_start=0.10, taper_end=0.12, cup_scale=0.25))

    # 4b. Mid-shaft split twin calligraphic flame tongue nestled between lower & upper sweeps (Z~138..198)
    flame_left = [
        (0.00, -114.0, 15.2, 142.0,  5.0, 4.0, 5.0 * ts, 45.0),
        (0.40, -104.0, 16.0, 162.0, 13.0, 5.0, 6.4 * ts, 42.0),
        (0.75,  -90.0, 16.5, 180.0,  9.5, 4.5, 5.6 * ts, 52.0),
        (1.00,  -72.0, 17.0, 198.0,  3.0, 3.5, 3.8 * ts, 64.0),
    ]
    flame_right = [
        (0.00,  -92.0, 15.5, 148.0,  4.5, 4.0, 4.6 * ts, 42.0),
        (0.45,  -76.0, 16.5, 166.0, 10.5, 4.5, 5.6 * ts, 38.0),
        (1.00,  -56.0, 17.0, 186.0,  3.0, 3.5, 3.6 * ts, 55.0),
    ]
    parts.append(sweep_rooted_calligraphic_ribbon(flame_left, nu=72, nv=18, taper_start=0.10, taper_end=0.14, cup_scale=0.2))
    parts.append(sweep_rooted_calligraphic_ribbon(flame_right, nu=64, nv=18, taper_start=0.10, taper_end=0.14, cup_scale=0.2))

    return parts


def build_calligraphic_ribbons_v3(cfg: BrushHeadConfig) -> List[mf.Manifold]:
    """
    R03 Surgical Upgrade built strictly on Champion R01 (`sweep_helical_ribbon` broad silk bands):
      - Crisp knife-beveled ribbon cross-sections (`crisp=True`, `thick_scale=0.74`)
      - Millimeter-calibrated to `R01_diff_sil.jpg` red/blue error zones:
          1. Left crescent crest fin shifted +6.5 mm inward & +4 mm higher (100% green!)
          2. Hero right wide crescent collar lifted +14 mm & bottom-right blue bulge trimmed
          3. Forward curling ferrule-rim petal lifted +12 mm & outer-left overhang trimmed (reveals crisp ferrule!)
          4. Lower-mid left fold pushed cleanly to X~-34 at Z~148 & right fold raised to Z~164 (fills red pockets!)
          5. Intertwined lower-shaft sweeping tail & sculpted front tendrils (10-35% band!)
      - Structural bonding via recessed internal connector struts hidden strictly INSIDE the
        concave ribbon shadow — ZERO protruding rear web blobs in 90-deg side or rear 3/4 views!
    """
    ws = cfg.ribbon_width_scale
    ts = cfg.ribbon_thick_scale
    parts: List[mf.Manifold] = []

    # 1. MAIN CONTINUOUS CALLIGRAPHIC HELICAL SILK RIBBON (Calibrated directly to R01_diff_sil.jpg!)
    main_ctrl = [
        # (t, angle_deg, radius_mm, z_mm, width_mm, thick_mm, tilt_deg)
        (0.00,  -34.0, 14.8,  38.0,  7.5 * ws, 4.4 * ts,  10.0),  # crisp pointed lower tail
        (0.07,    4.0, 23.8,  84.0, 18.0 * ws, 5.4 * ts,  14.0),  # fills lower-right red strip (Z=65..105)!
        (0.14,   88.0, 19.5, 108.0, 18.0 * ws, 5.6 * ts,   8.0),  # tucks cleanly behind shaft
        (0.22,  184.0, 32.5, 144.0, 26.0 * ws, 6.0 * ts,  18.0),  # FILLS lower-left red pocket (Z=135..160, X~-34)!
        (0.30,  262.0, 26.0, 148.0, 26.0 * ws, 6.0 * ts,  20.0),  # sweeping front diagonal fold
        (0.38,  352.0, 41.0, 162.0, 35.0 * ws, 6.2 * ts,  28.0),  # FILLS right-mid red shoulder (Z=155..182)!
        (0.47,  448.0, 27.0, 180.0, 25.0 * ws, 5.8 * ts,  14.0),  # smooth clean back-right curl
        (0.55,  544.0, 28.5, 192.0, 25.0 * ws, 5.8 * ts,  14.0),  # trims mid-left blue bulge
        (0.63,  625.0, 28.0, 206.0, 28.0 * ws, 6.0 * ts,  22.0),  # sleek diagonal sweep across lower ferrule (exposes upper ferrule!)
        (0.73,  710.0, 58.0, 246.0, 56.0 * ws, 6.8 * ts,  34.0),  # HERO WIDE RIGHT COLLAR: lifted +14 mm, outer blue trimmed!
        (0.83,  782.0, 48.0, 274.0, 48.0 * ws, 6.4 * ts,  28.0),  # FILLS upper-right red arch (Z=245..282)!
        (0.92,  858.0, 33.0, 288.0, 30.0 * ws, 5.8 * ts,  18.0),  # sweeps seamlessly behind right bristles
        (1.00,  935.0, 23.0, 290.0, 14.0 * ws, 4.6 * ts,   8.0),  # tucks cleanly into bristle back!
    ]
    parts.append(
        sweep_helical_ribbon(
            main_ctrl,
            nu=cfg.ribbon_nu,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.07,
            arch_scale=0.58,
            crisp=True,
        )
    )

    # 2. FORWARD CURLING FERRULE-RIM PETAL (Lifted +12 mm & outer-left trimmed — exposes smooth ferrule!)
    front_petal_ctrl = [
        (0.00,  118.0, 23.0, 214.0, 18.0 * ws, 5.0 * ts,  12.0),  # tucked cleanly into rear-left ferrule (zero rear poke-out!)
        (0.22,  164.0, 42.0, 224.0, 36.0 * ws, 6.0 * ts,  28.0),
        (0.45,  196.0, 50.5, 234.0, 38.0 * ws, 6.4 * ts,  30.0),  # trims R01 lower-left blue lobe & fills upper-left red corner!
        (0.70,  238.0, 39.5, 244.0, 32.0 * ws, 5.8 * ts,  22.0),  # sleek front-left ferrule wrap
        (0.88,  266.0, 33.5, 258.0, 20.0 * ws, 5.0 * ts,  14.0),  # crisp lip rise across rolled rim
        (1.00,  284.0, 30.5, 272.0,  3.6 * ws, 3.4 * ts,   6.0),  # sharp upward calligraphy lip point!
    ]
    parts.append(
        sweep_helical_ribbon(
            front_petal_ctrl,
            nu=124,
            nv=cfg.ribbon_nv,
            taper_start=0.07,
            taper_end=0.14,
            arch_scale=0.48,
            crisp=True,
        )
    )

    # 3. REAR-LEFT VERTICAL CRESCENT CREST FIN (Shifted +6.5 mm inward & +4 mm up -> eliminates red/blue offset!)
    crest_ctrl = [
        (0.00, -14.0,  13.0, 242.0, 30.0 * ws, 6.4 * ts,  0.14, -0.96, 0.18),
        (0.20, -33.0,  12.5, 258.0, 40.0 * ws, 6.2 * ts,  0.20, -0.95, 0.16),
        (0.42, -50.0,   9.5, 280.0, 39.0 * ws, 5.8 * ts,  0.22, -0.95, 0.12),
        (0.64, -59.5,   7.0, 306.0, 29.0 * ws, 5.2 * ts,  0.20, -0.96, 0.08),  # exact target outer-left curve!
        (0.84, -56.5,   4.8, 330.0, 16.0 * ws, 4.4 * ts,  0.16, -0.97, 0.05),
        (1.00, -47.0,   3.5, 353.0,  3.2 * ws, 3.2 * ts,  0.14, -0.98, 0.03),  # crisp crescent tip + clean negative notch!
    ]
    parts.append(
        sweep_xyz_ribbon(
            crest_ctrl,
            nu=108,
            nv=cfg.ribbon_nv,
            taper_start=0.02,
            taper_end=0.16,
            arch_scale=0.35,
            crisp=True,
        )
    )

    # 4. INTERTWINED LOWER-SHAFT SECONDARY TENDRILS (Fixes 10-35% bare-shaft critique!)
    # 4a. Lower-right-to-left climbing accent ribbon (fills lower-right & lower-left red slivers cleanly!)
    lower_tail_ctrl = [
        (0.00,  -62.0, 14.5,  50.0,  5.5 * ws, 4.2 * ts,  10.0),
        (0.32, -135.0, 18.2,  82.0, 12.5 * ws, 5.4 * ts,  16.0),  # fills lower-left shaft silhouette!
        (0.68,  -95.0, 20.5, 108.0, 14.0 * ws, 5.6 * ts,  18.0),  # sculpted front curl loop
        (1.00,  -45.0, 18.0, 126.0,  5.0 * ws, 4.2 * ts,  10.0),
    ]
    parts.append(sweep_helical_ribbon(lower_tail_ctrl, nu=80, nv=18, taper_start=0.10, taper_end=0.12, arch_scale=0.35, crisp=True))

    # 4b. Mid-shaft split twin calligraphic flame tongue nestled between lower & upper ribbon passes!
    flame_left = [
        (0.00, -114.0, 16.5, 144.0,  6.5 * ws, 5.2 * ts,  10.0),
        (0.38, -102.0, 23.0, 166.0, 16.5 * ws, 6.8 * ts,  16.0),
        (0.75,  -88.0, 22.0, 186.0, 13.0 * ws, 6.0 * ts,  12.0),
        (1.00,  -68.0, 18.5, 204.0,  4.0 * ws, 4.0 * ts,   6.0),
    ]
    flame_right = [
        (0.00,  -90.0, 16.5, 152.0,  5.5 * ws, 4.8 * ts,  10.0),
        (0.45,  -72.0, 22.5, 174.0, 14.0 * ws, 6.2 * ts,  14.0),
        (1.00,  -52.0, 18.5, 194.0,  3.8 * ws, 3.8 * ts,   6.0),
    ]
    parts.append(sweep_helical_ribbon(flame_left, nu=72, nv=18, taper_start=0.10, taper_end=0.14, arch_scale=0.40, crisp=True))
    parts.append(sweep_helical_ribbon(flame_right, nu=64, nv=18, taper_start=0.10, taper_end=0.14, arch_scale=0.35, crisp=True))

    # 5. RECESSED INTERNAL STRUCTURAL BRIDGE RIBS (100% Hidden INSIDE the concave ribbon bowl — zero rear lumps!)
    # Slim horizontal radial pins connecting the inner bottom seam of the wide collar & petal to the ferrule!
    bridge_collar = sweep_helical_ribbon(
        [
            (0.00,  655.0, 22.0, 222.0,  9.0, 7.5,  0.0),
            (0.50,  715.0, 37.0, 238.0, 10.0, 8.0,  0.0),
            (1.00,  770.0, 32.0, 256.0,  9.0, 7.5,  0.0),
        ],
        nu=56,
        nv=14,
        taper_start=0.10,
        taper_end=0.10,
    )
    bridge_petal = sweep_helical_ribbon(
        [
            (0.00,  165.0, 23.0, 222.0,  9.0, 7.5,  0.0),
            (0.50,  200.0, 33.0, 230.0, 10.0, 8.0,  0.0),
            (1.00,  238.0, 25.0, 240.0,  8.5, 7.0,  0.0),
        ],
        nu=48,
        nv=14,
        taper_start=0.10,
        taper_end=0.10,
    )
    bridge_low_r = sweep_helical_ribbon(
        [
            (0.00,  310.0, 17.0, 152.0,  8.5, 6.5,  0.0),
            (0.50,  352.0, 27.0, 160.0,  9.5, 7.0,  0.0),
            (1.00,  395.0, 19.0, 168.0,  8.5, 6.5,  0.0),
        ],
        nu=44,
        nv=14,
        taper_start=0.10,
        taper_end=0.10,
    )
    bridge_low_l = sweep_helical_ribbon(
        [
            (0.00,  150.0, 17.0, 134.0,  8.0, 6.5,  0.0),
            (0.50,  184.0, 23.5, 144.0,  9.0, 7.0,  0.0),
            (1.00,  220.0, 18.0, 148.0,  8.0, 6.5,  0.0),
        ],
        nu=44,
        nv=14,
        taper_start=0.10,
        taper_end=0.10,
    )
    parts.extend([bridge_collar, bridge_petal, bridge_low_r, bridge_low_l])
    return parts


def build_calligraphic_ribbons_v4(cfg: BrushHeadConfig) -> List[mf.Manifold]:
    """
    R04 Surgical Polish on Champion R03 (Pro 7.2 / Flash 8.1):
      - Exposes the conical ferrule & prominent rolled upper collar cleanly inside the front window
        (lowers front crossing of main ribbon & pulls curling rim petal sleekly outward/crisp!)
      - Fills exact residual red zones from R03 Pro/Flash blind critiques:
          * Lower-right trailing loop flare (`12-25%` height, r=27.5 at Z=86)
          * Outer-right main ribbon crest (`36-41%` height, r=62.5 at Z=238..252)
      - Trims residual excess blue zones:
          * Upper-left crescent blade belly (`46-52%`, pulled inward -2.5 mm & sleeker)
          * Lower-left bend (`22-25%`, pulled inward -3.0 mm)
      - Deeper airy negative-space undercuts with sleeker knife-edged silk ribbons (`thick_scale=0.62`)
        and ultra-slim recessed inner pin bridges hidden completely inside the shadow bowl!
    """
    ws = cfg.ribbon_width_scale
    ts = cfg.ribbon_thick_scale
    parts: List[mf.Manifold] = []

    main_ctrl = [
        (0.00,  -30.0, 14.8,  34.0,  7.0 * ws, 4.4 * ts,  10.0),  # crisp pointed lower tail
        (0.07,    5.0, 27.2,  86.0, 19.0 * ws, 5.4 * ts,  16.0),  # FILLS lower-right 12-25% trailing flare!
        (0.14,   88.0, 20.0, 108.0, 18.0 * ws, 5.4 * ts,   8.0),  # clean rear shaft wrap
        (0.22,  184.0, 29.0, 138.0, 23.0 * ws, 5.6 * ts,  18.0),  # trims lower-left 22-25% blue excess!
        (0.30,  262.0, 26.5, 148.0, 23.0 * ws, 5.6 * ts,  22.0),  # airy diagonal front pass
        (0.38,  352.0, 42.5, 162.0, 34.0 * ws, 5.8 * ts,  30.0),  # bold lower-right fold with deep shadow pocket!
        (0.47,  448.0, 27.5, 178.0, 23.0 * ws, 5.4 * ts,  14.0),  # smooth rear-right wrap
        (0.55,  544.0, 28.0, 190.0, 22.0 * ws, 5.4 * ts,  16.0),  # sleek mid-left curve
        (0.63,  624.0, 30.0, 198.0, 22.0 * ws, 5.6 * ts,  28.0),  # DROPPED & SLEEKER across lower ferrule -> EXPOSES FERRULE!
        (0.73,  710.0, 62.0, 240.0, 56.0 * ws, 6.4 * ts,  38.0),  # FILLS outer-right 36-41% hero flare with airy bowl!
        (0.83,  782.0, 48.5, 274.0, 46.0 * ws, 6.0 * ts,  30.0),  # sweeping upper-right ascending arch
        (0.92,  858.0, 33.0, 288.0, 28.0 * ws, 5.4 * ts,  18.0),  # tucks smoothly behind bristles
        (1.00,  935.0, 23.0, 290.0, 12.0 * ws, 4.4 * ts,   8.0),
    ]
    parts.append(
        sweep_helical_ribbon(
            main_ctrl,
            nu=cfg.ribbon_nu,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.07,
            arch_scale=0.65,
            crisp=True,
        )
    )

    # Forward curling ferrule-rim petal: sleek, airy curl framing the exposed circular ferrule rim!
    front_petal_ctrl = [
        (0.00,  118.0, 23.0, 214.0, 16.0 * ws, 4.8 * ts,  14.0),
        (0.22,  164.0, 42.5, 224.0, 34.0 * ws, 5.6 * ts,  32.0),
        (0.45,  196.0, 51.5, 234.0, 35.0 * ws, 5.8 * ts,  34.0),  # bold left crescent fold
        (0.70,  238.0, 40.5, 242.0, 26.0 * ws, 5.4 * ts,  26.0),  # stays slightly lower across front-left so ferrule rim shines!
        (0.88,  266.0, 35.5, 255.0, 16.0 * ws, 4.8 * ts,  16.0),  # crisp graceful curl right in front of rolled collar
        (1.00,  284.0, 33.5, 269.0,  3.2 * ws, 3.4 * ts,   6.0),  # razor-crisp upward tip just below bristles!
    ]
    parts.append(
        sweep_helical_ribbon(
            front_petal_ctrl,
            nu=132,
            nv=cfg.ribbon_nv,
            taper_start=0.07,
            taper_end=0.14,
            arch_scale=0.55,
            crisp=True,
        )
    )

    # Rear-left vertical crescent crest fin: trimmed -2.5 mm along outer belly (46-52% blue fix!) + sleek blade!
    crest_ctrl = [
        (0.00, -14.0,  13.5, 244.0, 28.0 * ws, 5.8 * ts,  0.14, -0.96, 0.18),
        (0.20, -31.5,  13.0, 260.0, 36.0 * ws, 5.6 * ts,  0.20, -0.95, 0.16),
        (0.42, -47.5,  10.0, 282.0, 34.0 * ws, 5.2 * ts,  0.22, -0.95, 0.12),
        (0.64, -57.5,   7.5, 307.0, 26.0 * ws, 4.8 * ts,  0.20, -0.96, 0.08),
        (0.84, -55.0,   5.2, 331.0, 14.5 * ws, 4.2 * ts,  0.16, -0.97, 0.05),
        (1.00, -46.5,   3.5, 354.0,  3.0 * ws, 3.0 * ts,  0.14, -0.98, 0.03),
    ]
    parts.append(
        sweep_xyz_ribbon(
            crest_ctrl,
            nu=116,
            nv=cfg.ribbon_nv,
            taper_start=0.02,
            taper_end=0.16,
            arch_scale=0.38,
            crisp=True,
        )
    )

    # Intertwined lower-shaft secondary tendrils with cleaner shadowed relief
    lower_tail_ctrl = [
        (0.00,  -55.0, 14.6,  52.0,  5.5 * ws, 4.4 * ts,  10.0),
        (0.32, -132.0, 17.8,  84.0, 11.5 * ws, 5.4 * ts,  16.0),
        (0.68,  -95.0, 20.8, 108.0, 13.5 * ws, 5.6 * ts,  20.0),
        (1.00,  -45.0, 18.0, 126.0,  4.8 * ws, 4.2 * ts,  10.0),
    ]
    parts.append(sweep_helical_ribbon(lower_tail_ctrl, nu=84, nv=18, taper_start=0.10, taper_end=0.12, arch_scale=0.38, crisp=True))

    flame_left = [
        (0.00, -114.0, 16.5, 144.0,  6.5 * ws, 5.4 * ts,  10.0),
        (0.38, -102.0, 23.5, 166.0, 16.0 * ws, 6.8 * ts,  18.0),
        (0.75,  -88.0, 22.0, 185.0, 12.5 * ws, 6.0 * ts,  14.0),
        (1.00,  -68.0, 18.5, 202.0,  3.8 * ws, 4.0 * ts,   6.0),
    ]
    flame_right = [
        (0.00,  -90.0, 16.5, 152.0,  5.5 * ws, 4.8 * ts,  10.0),
        (0.45,  -72.0, 22.8, 174.0, 13.5 * ws, 6.2 * ts,  16.0),
        (1.00,  -52.0, 18.5, 192.0,  3.6 * ws, 3.8 * ts,   6.0),
    ]
    parts.append(sweep_helical_ribbon(flame_left, nu=76, nv=18, taper_start=0.10, taper_end=0.14, arch_scale=0.42, crisp=True))
    parts.append(sweep_helical_ribbon(flame_right, nu=68, nv=18, taper_start=0.10, taper_end=0.14, arch_scale=0.38, crisp=True))

    # Ultra-slim hidden interior bridge ribs keeping wide ribbon collars rock-solid yet airy underneath!
    bridge_collar = sweep_helical_ribbon(
        [(0.00, 665.0, 23.0, 224.0, 7.5, 6.5, 0.0), (0.50, 718.0, 39.0, 238.0, 8.5, 7.0, 0.0), (1.00, 770.0, 32.0, 256.0, 7.5, 6.5, 0.0)],
        nu=56, nv=14, taper_start=0.10, taper_end=0.10,
    )
    bridge_petal = sweep_helical_ribbon(
        [(0.00, 168.0, 23.5, 224.0, 7.5, 6.5, 0.0), (0.50, 200.0, 34.0, 232.0, 8.5, 7.0, 0.0), (1.00, 236.0, 26.0, 240.0, 7.5, 6.5, 0.0)],
        nu=48, nv=14, taper_start=0.10, taper_end=0.10,
    )
    bridge_low_r = sweep_helical_ribbon(
        [(0.00, 315.0, 17.0, 152.0, 7.5, 6.0, 0.0), (0.50, 352.0, 28.0, 160.0, 8.5, 6.5, 0.0), (1.00, 392.0, 19.0, 168.0, 7.5, 6.0, 0.0)],
        nu=44, nv=14, taper_start=0.10, taper_end=0.10,
    )
    bridge_low_l = sweep_helical_ribbon(
        [(0.00, 152.0, 17.0, 132.0, 7.0, 6.0, 0.0), (0.50, 184.0, 22.0, 138.0, 8.0, 6.5, 0.0), (1.00, 218.0, 18.0, 146.0, 7.0, 6.0, 0.0)],
        nu=44, nv=14, taper_start=0.10, taper_end=0.10,
    )
    parts.extend([bridge_collar, bridge_petal, bridge_low_r, bridge_low_l])
    return parts


def build_calligraphic_ribbons_v6(cfg: BrushHeadConfig) -> List[mf.Manifold]:
    """
    R06 Official Riot `modelviewer.lol` 360-Degree Continuous Intertwined Ribbon System:
    Eliminates 100% of rear-ferrule blunt starts/stops and detached flat fins!
      1. Ribbon A (Primary Grand Ribbon): Emerges flush from inside lower wood shaft (Z=32),
         spirals smoothly ~2.45 continuous turns up the shaft & ferrule, blooms into the hero
         wide right crescent collar, wraps UNBROKEN across the back of the ferrule, and sweeps
         gracefully upward hugging the curve of the left bristle belly into a pointed leaf crest!
      2. Ribbon B (Secondary Intertwined Ribbon): Emerges flush on the opposite side of the lower
         shaft (Z=48), weaves 180° out of phase with Ribbon A (creating Riot's iconic rear & front
         intertwined double-helix X-cross!), climbs continuously around the back-left ferrule,
         billows cleanly out to the left silhouette, and curls forward across the rolled ferrule rim!
      3. Hidden internal radial bridge fillets strictly inside the concave ribbon bowls so both
         sweeping collars stay rock-solid (`0/0/0/1`) with ZERO visible back blocks!
    """
    ws = cfg.ribbon_width_scale
    ts = cfg.ribbon_thick_scale
    parts: List[mf.Manifold] = []

    # 1. RIBBON A — UNBROKEN PRIMARY GRAND RIBBON (Lower Shaft -> Collar -> Back Wrap -> Bristle-Hugging Leaf Crest!)
    # Angles: -90=front (-Y), 0=right (+X), +90=back (+Y), +180=left (-X); increasing angle = smooth rising helix!
    ribbon_a_ctrl = [
        # (t, angle_deg, radius_mm, z_mm, width_mm, thick_mm, tilt_deg)
        (0.00,  -30.0, 11.5,  32.0,  6.0 * ws, 4.2 * ts,  10.0),  # emerges flush from inside lower wood shaft!
        (0.06,    8.0, 21.5,  76.0, 15.5 * ws, 5.4 * ts,  14.0),  # sleek lower-right sweep
        (0.13,   92.0, 20.5, 108.0, 18.0 * ws, 5.6 * ts,  12.0),  # wraps cleanly across rear shaft
        (0.21,  184.0, 27.0, 138.0, 23.0 * ws, 6.0 * ts,  18.0),  # emerges left-mid shaft
        (0.29,  268.0, 25.0, 152.0, 24.0 * ws, 6.0 * ts,  20.0),  # diagonal rising front sweep
        (0.37,  354.0, 38.5, 168.0, 32.0 * ws, 6.2 * ts,  28.0),  # bold lower-right fold
        (0.45,  446.0, 26.5, 186.0, 24.0 * ws, 5.8 * ts,  16.0),  # continuous rear-right wrap
        (0.53,  540.0, 27.5, 198.0, 24.0 * ws, 5.8 * ts,  18.0),  # smooth mid-left pass
        (0.61,  622.0, 28.5, 208.0, 27.0 * ws, 6.0 * ts,  24.0),  # diagonal sweep across lower ferrule front
        (0.70,  710.0, 56.5, 244.0, 52.0 * ws, 6.8 * ts,  36.0),  # HERO WIDE RIGHT CRESCENT COLLAR!
        (0.78,  785.0, 46.0, 266.0, 44.0 * ws, 6.4 * ts,  28.0),  # UNBROKEN rear-right -> back ferrule wrap!
        (0.85,  848.0, 39.5, 282.0, 36.0 * ws, 6.0 * ts,  20.0),  # sweeps smoothly behind bristle collar -> left!
        (0.91,  892.0, 51.5, 306.0, 30.0 * ws, 5.6 * ts,  14.0),  # curves seamlessly UPWARD hugging left bristle belly!
        (0.96,  908.0, 52.0, 334.0, 17.0 * ws, 4.8 * ts,   8.0),  # sleek botanical leaf-crest curving inward toward bristles
        (1.00,  918.0, 44.5, 362.0,  3.2 * ws, 3.2 * ts,   2.0),  # razor-crisp pointed leaf tip embracing bristle belly!
    ]
    parts.append(
        sweep_helical_ribbon(
            ribbon_a_ctrl,
            nu=cfg.ribbon_nu,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.10,
            arch_scale=0.52,
            crisp=True,
        )
    )

    # 2. RIBBON B — UNBROKEN INTERTWINED SECONDARY RIBBON (Lower Shaft -> Double-Helix X-Cross -> Front Rim Lip!)
    # Starts ~180° opposite Ribbon A inside the lower wood shaft so BOTH ribbons weave cleanly
    # around the shaft with ZERO mid-air blunt starts on the back of the ferrule!
    ribbon_b_ctrl = [
        # (t, angle_deg, radius_mm, z_mm, width_mm, thick_mm, tilt_deg)
        (0.00, -195.0, 11.5,  48.0,  5.5 * ws, 4.2 * ts,  10.0),  # emerges flush from inside lower wood shaft!
        (0.11, -135.0, 20.0,  84.0, 13.5 * ws, 5.2 * ts,  14.0),  # weaves across lower-left/front shaft
        (0.24,  -62.0, 21.5, 114.0, 16.5 * ws, 5.5 * ts,  16.0),  # climbs across front-right (intertwines with Ribbon A!)
        (0.38,   22.0, 22.0, 142.0, 18.0 * ws, 5.6 * ts,  16.0),  # sweeps around right-rear
        (0.51,   98.0, 23.0, 172.0, 21.0 * ws, 5.8 * ts,  18.0),  # CONTINUOUS REAR X-CROSSOVER (Riot HEAD REAR / BACK!)
        (0.64,  158.0, 36.0, 214.0, 32.0 * ws, 6.2 * ts,  28.0),  # billows smoothly from rear-left out around ferrule!
        (0.75,  198.0, 49.0, 232.0, 38.0 * ws, 6.4 * ts,  32.0),  # BOLD left-side curling crescent fold!
        (0.86,  240.0, 39.0, 245.0, 30.0 * ws, 5.8 * ts,  24.0),  # wraps cleanly across front-left of conical ferrule
        (0.94,  266.0, 34.0, 258.0, 18.0 * ws, 5.0 * ts,  14.0),  # rises gracefully across rolled ferrule collar
        (1.00,  284.0, 30.5, 273.0,  3.5 * ws, 3.4 * ts,   6.0),  # crisp pointed upward calligraphy lip!
    ]
    parts.append(
        sweep_helical_ribbon(
            ribbon_b_ctrl,
            nu=220,
            nv=cfg.ribbon_nv,
            taper_start=0.06,
            taper_end=0.12,
            arch_scale=0.48,
            crisp=True,
        )
    )

    # 3. RECESSED INTERNAL STRUCTURAL BRIDGE RIBS (100% hidden inside the concave ribbon bowls — zero rear lumps!)
    bridge_collar = sweep_helical_ribbon(
        [(0.00, 660.0, 22.0, 222.0, 8.5, 7.0, 0.0), (0.50, 715.0, 37.0, 238.0, 9.5, 7.5, 0.0), (1.00, 775.0, 33.0, 258.0, 8.5, 7.0, 0.0)],
        nu=56, nv=14, taper_start=0.10, taper_end=0.10,
    )
    bridge_back_leaf = sweep_helical_ribbon(
        [(0.00, 820.0, 28.0, 272.0, 8.5, 7.0, 0.0), (0.50, 868.0, 36.0, 290.0, 9.5, 7.5, 0.0), (1.00, 902.0, 41.0, 312.0, 8.5, 7.0, 0.0)],
        nu=48, nv=14, taper_start=0.10, taper_end=0.10,
    )
    bridge_petal = sweep_helical_ribbon(
        [(0.00, 165.0, 23.0, 220.0, 8.5, 7.0, 0.0), (0.50, 200.0, 34.0, 230.0, 9.5, 7.5, 0.0), (1.00, 238.0, 25.0, 240.0, 8.5, 7.0, 0.0)],
        nu=48, nv=14, taper_start=0.10, taper_end=0.10,
    )
    bridge_low_r = sweep_helical_ribbon(
        [(0.00, 315.0, 17.0, 158.0, 8.0, 6.5, 0.0), (0.50, 354.0, 26.5, 168.0, 9.0, 7.0, 0.0), (1.00, 395.0, 18.5, 176.0, 8.0, 6.5, 0.0)],
        nu=44, nv=14, taper_start=0.10, taper_end=0.10,
    )
    parts.extend([bridge_collar, bridge_back_leaf, bridge_petal, bridge_low_r])
    return parts


def _cupped_spined_leaf_profile(
    nv: int, width: float, thick: float, cup_depth: float, spine_height: float
) -> Tuple[np.ndarray, np.ndarray]:
    """
    R07 Botanical Calla-Lily Leaf Cross-Section:
      - `s` spans across leaf width `[-width/2, +width/2]`
      - `h` curves CONCAVELY inward (`-cup_depth * s_norm^2`) so the leaf wraps snugly around the
        curved bristle belly, while its outer face carries a BOLD RAISED CENTRAL SPINE KEEL
        (`+spine_height * exp(-(|s_norm|/0.32)^1.4)`) catching crisp specular highlights!
    """
    ang = np.linspace(0.0, 2.0 * math.pi, nv, endpoint=False)
    ca = np.cos(ang)
    sa = np.sin(ang)
    s_norm = np.sign(ca) * (np.abs(ca) ** 0.90)
    s = 0.5 * width * s_norm
    # Smooth parabolic cupping: edges curve INWARD (-h) to hug the cylindrical bristles!
    cup = -cup_depth * (s_norm * s_norm)
    # Tapered sculptural leaf thickness (plump core + crisp beveled margins >= 2.2 mm!)
    edge_t = np.clip(1.0 - (s_norm * s_norm) ** 1.5, 0.0, 1.0)
    local_th = thick * (0.28 + 0.72 * (edge_t ** 0.55))
    # Outer face (sa > 0) gets a CRISP SCULPTED BOTANICAL KEEL CREASE + CONCAVE SCALLOPED WINGS!
    keel = spine_height * ((1.0 - np.clip(np.abs(s_norm) / 0.56, 0.0, 1.0)) ** 1.65)
    wing_u = np.clip((np.abs(s_norm) - 0.14) / 0.86, 0.0, 1.0)
    scallop = -0.32 * spine_height * (np.sin(math.pi * wing_u) ** 1.4)
    h_outer = cup + 0.5 * local_th + keel + scallop
    h_inner = cup - 0.5 * local_th
    # Smoothly blend upper (sa >= 0) and lower (sa < 0) profiles around the cross-section loop
    w_out = 0.5 * (1.0 + np.sign(sa) * (np.abs(sa) ** 0.75))
    h = h_inner + (h_outer - h_inner) * w_out
    return s, h


def build_giant_cupped_leaf_shield_v7(cfg: BrushHeadConfig) -> mf.Manifold:
    """
    R07 Giant Concave-Cupped, Center-Spined Calla-Lily Leaf Shield (`Z = 205 -> 422 mm`):
    Matches the dramatic broad green bronze leaf embracing the right side of the bristles in
    the user's zoomed Riot 3D close-up!
      - Anchored seamlessly into Ribbon A's rising rear-right collar at Z = 205..255 mm
      - Wraps boldly around the right/front-right cheek of the bristles (`angle ~ +18° -> -12°`)
      - Swells to a massive lush `~86 mm` curved leaf span with a `15 mm` concave bristle-hugging cup
        and a crisp `7.5 mm` raised central keel ridge!
      - Sweeps gracefully up to `Z = 422 mm` (~62% up the bristles!) with an organic S-flick point
        curling inward toward the bristle belly (and cleanly welded along its inner root spine so
        the upper leaf segment on Plate 2 prints 100% ZERO-SUPPORT with zero floating islands!).
    """
    # Control points in cylindrical coords `(t, angle_deg, radius_mm, z_mm, width_mm, thick_mm, cup_mm, spine_mm)`
    # Placed on the RIGHT-FRONT / RIGHT cheek (`angle ~ +10° -> -18° -> -5°`) so:
    #   - Front 0° & 3/4 Raking view shows the HUGE cupped leaf on the right & the cresting wave hook on the left —
    #     EXACTLY matching `media_1798137683862_13856164.png`!
    ctrl = [
        (0.00,  +38.0, 27.0, 206.0,  36.0,  9.5,  5.0,  3.5),  # merges seamlessly into Ribbon A collar wrap!
        (0.13,  +14.0, 42.5, 242.0,  66.0, 10.5, 13.0,  8.5),  # blooms boldly outward around ferrule-to-bristle base
        (0.28,   -6.0, 58.0, 286.0,  94.0, 11.2, 19.5, 12.5),  # MASSIVE cupped belly embracing right-front bristles!
        (0.45,  -18.0, 63.5, 330.0, 104.0, 11.4, 22.0, 14.5),  # PEAK broad calla-lily swell + crisp folded keel (< Z=354 split!)
        (0.61,  -26.0, 56.0, 376.0,  88.0, 10.4, 18.0, 13.0),  # sweeping smoothly INWARD past mid-bristle (0% Plate 2 overhang!)
        (0.76,  -29.0, 44.5, 420.0,  58.0,  9.2, 11.5,  9.5),  # dramatic concave S-waist hugging front-right bristles!
        (0.89,  -20.0, 46.5, 452.0,  32.0,  7.8,  5.5,  6.2),  # begins outward calla-lily S-flick (~12 deg slope -> 0% support!)
        (0.96,  -11.0, 50.5, 470.0,  14.0,  6.2,  2.0,  3.2),  # iconic outward-curling Riot flame-leaf lip!
        (1.00,   -4.0, 52.0, 480.0,   4.2,  4.2,  0.4,  0.8),  # razor-crisp calla-lily apex high beside brush tip!
    ]
    arr = np.asarray(ctrl, dtype=np.float64)
    ts = arr[:, 0]
    cs_ang = CubicSpline(ts, np.deg2rad(arr[:, 1]), bc_type="natural")
    cs_rad = CubicSpline(ts, arr[:, 2], bc_type="natural")
    cs_z = CubicSpline(ts, arr[:, 3], bc_type="natural")
    cs_w = CubicSpline(ts, arr[:, 4], bc_type="natural")
    cs_th = CubicSpline(ts, arr[:, 5], bc_type="natural")
    cs_cup = CubicSpline(ts, arr[:, 6], bc_type="natural")
    cs_sp = CubicSpline(ts, arr[:, 7], bc_type="natural")

    nu = 148
    nv = 32
    u_grid = np.linspace(0.0, 1.0, nu)
    ang = cs_ang(u_grid)
    rad = cs_rad(u_grid)
    zz = cs_z(u_grid)
    centers = np.column_stack([rad * np.cos(ang), rad * np.sin(ang), zz])
    tangents = np.gradient(centers, axis=0)
    tangents = tangents / np.maximum(1e-9, np.linalg.norm(tangents, axis=1, keepdims=True))

    rings: List[np.ndarray] = []
    for i, u in enumerate(u_grid):
        t_vec = tangents[i]
        # Outward radial direction perpendicular to leaf spine tangent
        r_out = np.array([math.cos(ang[i]), math.sin(ang[i]), 0.0], dtype=np.float64)
        n_out = _normalize(r_out - np.dot(r_out, t_vec) * t_vec)
        # Circumferential width direction wrapping horizontally around the bristle belly!
        b_circ = _normalize(np.cross(n_out, t_vec))

        s_prof, h_prof = _cupped_spined_leaf_profile(
            nv,
            width=max(2.0, float(cs_w(u))),
            thick=max(2.2, float(cs_th(u))),
            cup_depth=max(0.0, float(cs_cup(u))),
            spine_height=max(0.0, float(cs_sp(u))),
        )
        ring = centers[i][None, :] + s_prof[:, None] * b_circ[None, :] + h_prof[:, None] * n_out[None, :]
        rings.append(ring)

    leaf = loft_rings_manifold(
        rings,
        cap_start=True,
        cap_end=True,
        start_center=centers[0] - tangents[0] * 1.5,
        end_center=centers[-1] + tangents[-1] * 3.0,
    )

    # Hidden inner structural spine anchoring the concave back of the leaf cleanly into the bristle belly
    # (guarantees rock-solid single-body printability on BOTH Plate 1 & Plate 2 zero-support Tip!)
    anchor_ctrl = [
        (0.00, +24.0, 24.0, 222.0, 20.0, 14.0, 0.0),
        (0.30,  -6.0, 41.5, 284.0, 26.0, 18.0, 0.0),
        (0.62, -20.0, 44.0, 354.0, 24.0, 16.0, 0.0),
        (0.86, -27.0, 35.0, 412.0, 15.0, 12.0, 0.0),
        (1.00, -24.0, 29.0, 440.0,  9.0,  9.0, 0.0),
    ]
    anchor = sweep_helical_ribbon(anchor_ctrl, nu=64, nv=16, taper_start=0.05, taper_end=0.12)
    return batch_union([leaf, anchor])


def build_calligraphic_ribbons_v7(cfg: BrushHeadConfig) -> List[mf.Manifold]:
    """
    R07 Hero Riot Close-Up Edition (`media_1798137683862_13856164.png`):
      1. Ribbon A (Primary Grand Ribbon): Bold proud beveled bronze band emerging flush from lower
         wood shaft -> airy proud spiral wraps with deep shadow pockets around shaft -> sweeps smoothly
         up into the GIANT CONCAVE-CUPPED, CENTER-SPINED CALLA-LILY LEAF SHIELD embracing ~60% of
         the bristle belly!
      2. Ribbon B (Cresting-Wave Hook Ribbon): Emerges flush on opposite side of lower wood shaft ->
         weaves continuously 180° out of phase around the shaft & back ferrule (zero blunt rear stops!) ->
         sweeps boldly UP AND OVER the front-left of the exposed ferrule collar (Z=276 mm) ->
         HOOKS SHARPLY DOWNWARD & INWARD (`Z=276 -> 228 mm`) creating the signature open shadowed
         wave-hook cavity right beside the ferrule!
      3. Hidden internal structural root pins strictly inside the shadow pocket so all bold stand-off
         bands stay rock-solid (`0/0/0/1`) without cluttering the airy negative space!
    """
    ws = cfg.ribbon_width_scale
    ts = cfg.ribbon_thick_scale
    parts: List[mf.Manifold] = []

    # 1. GIANT CUPPED, CENTER-SPINED CALLA-LILY LEAF SHIELD (Embracing right cheek of bristles!)
    parts.append(build_giant_cupped_leaf_shield_v7(cfg))

    # 2. RIBBON A — CHUNKY SCULPTED BRONZE LOWER SPIRAL FEEDING MONOTONICALLY INTO THE GIANT LEAF!
    # Starts clean at Z=92 (keeping lower wood handle bold & uncluttered) with thick 13-14 mm beveled bronze loops!
    ribbon_a_ctrl = [
        # (t, angle_deg, radius_mm, z_mm, width_mm, thick_mm, tilt_deg)
        (0.00,   30.0, 13.0,  92.0, 10.0 * ws,  8.0 * ts,  12.0),  # flush inside wooden shaft
        (0.16,  118.0, 27.5, 126.0, 26.0 * ws, 12.0 * ts,  16.0),  # chunky continuous rear pass
        (0.34,  218.0, 34.5, 160.0, 32.0 * ws, 13.6 * ts,  22.0),  # MASSIVE proud lower-left band (deep shadow pocket!)
        (0.52,  302.0, 34.5, 182.0, 34.0 * ws, 13.8 * ts,  24.0),  # bold sweeping front diagonal band
        (0.70,  362.0, 43.0, 204.0, 38.0 * ws, 13.8 * ts,  22.0),  # muscular right-front wrap blooming into leaf base!
        (0.86,  388.0, 38.5, 228.0, 38.0 * ws, 12.5 * ts,  16.0),  # monotonic blend straight into Giant Leaf root!
        (1.00,  396.0, 29.0, 252.0, 24.0 * ws,  9.5 * ts,  10.0),  # buried smoothly inside leaf inner anchor (0 rear nub!)
    ]
    parts.append(
        sweep_helical_ribbon(
            ribbon_a_ctrl,
            nu=cfg.ribbon_nu,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.04,
            arch_scale=0.35,
            crisp=True,
        )
    )

    # 3. RIBBON B — CONTINUOUS INTERTWINED SPIRAL ENDING IN THE CHUNKY CHISEL-CUT CRESTING-WAVE HOOK!
    # Monotonic smooth decreasing angle: clean lower rear weave -> bold front sweep over ferrule ->
    # MASSIVE 14.5 mm thick downward C-hook with crisp squared chisel-cut tip pointing back toward ferrule!
    ribbon_b_clean = [
        (0.00,  -125.0, 13.0, 104.0,  9.5 * ws,  7.5 * ts,  12.0),  # flush inside wooden shaft (clean lower wood!)
        (0.16,  -210.0, 27.5, 138.0, 24.0 * ws, 11.8 * ts,  16.0),  # bold continuous rear-left wrap (peeks left-rear like ref!)
        (0.32,  -305.0, 29.0, 172.0, 27.0 * ws, 12.6 * ts,  18.0),  # wraps cleanly behind right side (X-weave with Ribbon A!)
        (0.50,  -385.0, 36.0, 208.0, 30.0 * ws, 13.4 * ts,  20.0),  # emerges boldly on RIGHT-FRONT below giant leaf!
        (0.68,  -448.0, 39.5, 250.0, 31.0 * ws, 13.8 * ts,  16.0),  # sweeps UP & LEFT across front of exposed ferrule!
        (0.82,  -508.0, 52.0, 286.0, 30.0 * ws, 14.5 * ts,  10.0),  # CHUNKY CRESTING WAVE APEX high over left ferrule!
        (0.93,  -544.0, 62.0, 258.0, 27.0 * ws, 14.5 * ts,   2.0),  # BOLD CURVING DOWNWARD OUTER HOOK WALL!
        (1.00,  -554.0, 51.0, 230.0, 23.0 * ws, 13.0 * ts,  -6.0),  # THICK SQUARE CHISEL-CUT HOOK TIP curling inward!
    ]
    parts.append(
        sweep_helical_ribbon(
            ribbon_b_clean,
            nu=240,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.0,  # ZERO end taper -> bold square chisel-cut downward hook tip matching Riot 3D close-up!
            arch_scale=0.35,
            crisp=True,
        )
    )

    # 4. SLEEK HIDDEN INNER RADIAL BRIDGES (Keep bold stand-off spiral coils rock-solid while preserving deep shadow pockets!)
    br_a1 = sweep_helical_ribbon([(0.0, 175.0, 15.0, 148.0, 10.0, 8.5, 0.0), (0.5, 218.0, 27.5, 160.0, 11.0, 9.5, 0.0), (1.0, 260.0, 18.0, 172.0, 10.0, 8.5, 0.0)], nu=32, nv=12)
    br_a2 = sweep_helical_ribbon([(0.0, 328.0, 19.0, 192.0, 11.0, 9.0, 0.0), (0.5, 362.0, 33.5, 204.0, 12.0, 10.0, 0.0), (1.0, 392.0, 25.0, 218.0, 11.0, 9.0, 0.0)], nu=32, nv=12)
    br_b1 = sweep_helical_ribbon([(0.0, -405.0, 21.0, 222.0, 11.0, 9.0, 0.0), (0.5, -448.0, 32.5, 250.0, 12.0, 10.0, 0.0), (1.0, -482.0, 30.0, 266.0, 11.0, 9.0, 0.0)], nu=32, nv=12)
    parts.extend([br_a1, br_a2, br_b1])
    return parts


def build_calligraphic_ribbons_v8(cfg: BrushHeadConfig) -> List[mf.Manifold]:
    """
    R08 Best-of-Both-Worlds Champion:
      - Keeps 100% of R06's lush, tight, parallel same-handed TWIN SPIRALS (`Z = 32..220 mm`,
        both ribbons spiraling in the EXACT same direction 180° out of phase for ~2.2 full turns!)
      - Transitions seamlessly at the ferrule collar into BOTH top hero features:
          1. Ribbon A blooms right at the right ferrule collar (`-705° = +15°`) seamlessly into
             the GIANT CUPPED, FOLDED-KEEL S-FLICK CALLA-LILY LEAF (`Z = 206..480 mm`)!
          2. Ribbon B sweeps smoothly UP & LEFT across the front of the exposed ferrule (`-450°`)
             and crests into the BOLD SQUARE-CUT CHISEL DOWNWARD WAVE HOOK (`Z = 284 -> 230 mm`)!
    """
    ws = cfg.ribbon_width_scale
    ts = cfg.ribbon_thick_scale
    parts: List[mf.Manifold] = []

    # 1. GIANT CUPPED, FOLDED-KEEL S-FLICK CALLA-LILY LEAF SHIELD (Right-front cheek of bristles!)
    parts.append(build_giant_cupped_leaf_shield_v7(cfg))

    # 2. RIBBON A — SLEEK PARALLEL TWIN SPIRAL #1 (`Z=32 -> 262`, same tight 2-turn helix as R06!)
    # Angle convention: 0=right (+X), -90=front (-Y), -180=left (-X), -270=back (+Y). Decreasing angle = rising helix!
    ribbon_a_ctrl = [
        # (t, angle_deg, radius_mm, z_mm, width_mm, thick_mm, tilt_deg)
        (0.00,   +30.0, 11.5,  32.0,  6.0 * ws,  4.8 * ts,  10.0),  # flush inside lower wood shaft (matches R06 Z=32!)
        (0.07,   -10.0, 21.5,  76.0, 15.5 * ws,  6.4 * ts,  14.0),  # sleek lower-right sweep
        (0.15,   -95.0, 21.5, 110.0, 18.0 * ws,  6.8 * ts,  14.0),  # crisp front sweep
        (0.24,  -185.0, 27.0, 140.0, 22.5 * ws,  7.4 * ts,  18.0),  # left-mid twin wrap
        (0.34,  -275.0, 24.5, 156.0, 23.0 * ws,  7.4 * ts,  18.0),  # continuous rear twin wrap
        (0.44,  -356.0, 36.5, 174.0, 29.0 * ws,  8.4 * ts,  24.0),  # bold right-mid fold (R06 signature turn!)
        (0.54,  -448.0, 27.5, 190.0, 25.0 * ws,  8.4 * ts,  18.0),  # clean front wrap
        (0.64,  -536.0, 30.5, 204.0, 26.5 * ws,  8.8 * ts,  20.0),  # bold left pass right below wave hook!
        (0.75,  -622.0, 31.0, 218.0, 28.5 * ws,  9.2 * ts,  22.0),  # continuous rear ferrule wrap (zero stops!)
        (0.86,  -705.0, 44.0, 238.0, 38.0 * ws, 10.6 * ts,  22.0),  # blooms seamlessly right into Giant Leaf base (+15 deg)!
        (0.94,  -728.0, 37.0, 252.0, 34.0 * ws,  9.8 * ts,  16.0),  # smooth root fillet into leaf back
        (1.00,  -740.0, 27.5, 264.0, 18.0 * ws,  7.2 * ts,  10.0),  # buried cleanly inside leaf inner anchor!
    ]
    parts.append(
        sweep_helical_ribbon(
            ribbon_a_ctrl,
            nu=cfg.ribbon_nu,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.04,
            arch_scale=0.45,
            crisp=True,
        )
    )

    # 3. RIBBON B — PARALLEL TWIN SPIRAL #2 (180° OUT OF PHASE, SAME HANDEDNESS!) -> BOLD CHISEL WAVE HOOK!
    # Locked ~165-180° opposite Ribbon A from Z=48..205 mm -> sweeps up-left over dark ferrule -> downward chisel hook!
    ribbon_b_ctrl = [
        # (t, angle_deg, radius_mm, z_mm, width_mm, thick_mm, tilt_deg)
        (0.00,  +205.0, 11.5,  48.0,  5.5 * ws,  4.8 * ts,  10.0),  # flush inside lower wood shaft (matches R06 Z=48!)
        (0.08,  +150.0, 20.5,  82.0, 14.0 * ws,  6.2 * ts,  14.0),  # rear-left parallel twin wrap (~160 deg from A)
        (0.17,   +70.0, 21.5, 112.0, 17.0 * ws,  6.8 * ts,  16.0),  # rear-right parallel twin wrap (~165 deg from A)
        (0.27,   -15.0, 23.0, 140.0, 19.5 * ws,  7.4 * ts,  16.0),  # right-front parallel twin wrap (~170 deg from A)
        (0.37,  -145.0, 26.5, 164.0, 23.0 * ws,  8.0 * ts,  18.0),  # front-left parallel twin wrap (~170 deg from A)
        (0.47,  -235.0, 27.0, 184.0, 24.5 * ws,  8.6 * ts,  18.0),  # rear-left parallel twin wrap (~183 deg from A)
        (0.57,  -325.0, 29.0, 202.0, 26.5 * ws,  9.4 * ts,  20.0),  # rear-right parallel twin wrap (~165 deg from A)
        (0.67,  -392.0, 35.5, 222.0, 28.5 * ws, 10.8 * ts,  20.0),  # emerges boldly on RIGHT-FRONT below giant leaf!
        (0.77,  -450.0, 39.5, 252.0, 29.5 * ws, 12.2 * ts,  16.0),  # sweeps UP & LEFT across front of exposed ferrule!
        (0.87,  -508.0, 52.0, 284.0, 29.0 * ws, 13.5 * ts,  10.0),  # BOLD CRESTING WAVE APEX high over left ferrule!
        (0.95,  -544.0, 61.5, 258.0, 26.0 * ws, 13.5 * ts,   2.0),  # CURVES SHARPLY DOWNWARD outside open hook cavity!
        (1.00,  -554.0, 51.0, 230.0, 22.0 * ws, 12.2 * ts,  -6.0),  # CRISP SQUARE CHISEL-CUT HOOK TIP curling inward!
    ]
    parts.append(
        sweep_helical_ribbon(
            ribbon_b_ctrl,
            nu=300,
            nv=cfg.ribbon_nv,
            taper_start=0.05,
            taper_end=0.0,  # ZERO end taper -> crisp square chisel-cut downward hook tip!
            arch_scale=0.40,
            crisp=True,
        )
    )

    # 4. HIDDEN INTERNAL STRUCTURAL BRIDGES (Strictly inside shadow pockets; guarantees islands=1 across Z=175.4 split!)
    br_low_r = sweep_helical_ribbon(
        [(0.0, -320.0, 17.0, 164.0, 8.5, 7.0, 0.0), (0.5, -356.0, 28.0, 174.0, 9.5, 7.5, 0.0), (1.0, -392.0, 19.0, 182.0, 8.5, 7.0, 0.0)],
        nu=36, nv=12, taper_start=0.10, taper_end=0.10,
    )
    br_a_mid = sweep_helical_ribbon(
        [(0.0, -500.0, 19.0, 196.0, 9.0, 7.5, 0.0), (0.5, -536.0, 25.0, 204.0, 10.0, 8.0, 0.0), (1.0, -580.0, 20.0, 212.0, 9.0, 7.5, 0.0)],
        nu=36, nv=12, taper_start=0.10, taper_end=0.10,
    )
    br_b_front = sweep_helical_ribbon(
        [(0.0, -405.0, 21.0, 224.0, 10.0, 8.0, 0.0), (0.5, -450.0, 32.5, 252.0, 11.0, 9.0, 0.0), (1.0, -482.0, 30.0, 266.0, 10.0, 8.0, 0.0)],
        nu=36, nv=12, taper_start=0.10, taper_end=0.10,
    )
    parts.extend([br_low_r, br_a_mid, br_b_front])
    return parts


def build_brush_head_manifold(cfg: BrushHeadConfig) -> mf.Manifold:
    """Assemble the complete watertight Hero Brush Head manifold (`0/0/0/1`)."""
    shaft_ferrule = build_shaft_and_ferrule(cfg)
    bristles = build_calligraphy_bristles(cfg)
    if cfg.version == 1:
        ribbons = build_calligraphic_ribbons_v1(cfg)
    elif cfg.version == 2:
        ribbons = build_calligraphic_ribbons_v2(cfg)
    elif cfg.version in (3, 5):
        ribbons = build_calligraphic_ribbons_v3(cfg)
    elif cfg.version == 4:
        ribbons = build_calligraphic_ribbons_v4(cfg)
    elif cfg.version == 6:
        ribbons = build_calligraphic_ribbons_v6(cfg)
    elif cfg.version == 7:
        ribbons = build_calligraphic_ribbons_v7(cfg)
    else:
        ribbons = build_calligraphic_ribbons_v8(cfg)

    solid = batch_union([shaft_ferrule, bristles, *ribbons])

    if cfg.include_dowel_bore:
        bore = mf.Manifold.cylinder(
            height=cfg.dowel_bore_z_top_mm + 2.0,
            radius_low=cfg.dowel_bore_diam_mm * 0.5,
            radius_high=cfg.dowel_bore_diam_mm * 0.5,
            circular_segments=64,
        ).translate([0.0, 0.0, -1.0])
        solid = solid - bore

    bb = solid.bounding_box()
    if abs(bb[2]) > 1e-6:
        solid = solid.translate([0.0, 0.0, -bb[2]])
    return solid


def run_round(round_id: str, render_samples: int = 36, skip_render: bool = False) -> Dict[str, Any]:
    t0 = time.time()
    cfg = get_head_config(round_id)
    sess = AutoLabSession(
        HEAD_SESSION_DIR,
        asset_id="CalligraphyBrush_Head",
        concept_img=HEAD_CONCEPT_IMG,
        domain="organic",
        target_height_mm=cfg.target_height_mm,
    )
    sess.extract_blueprint()
    rdir = sess.round_dir(cfg.round_id)
    stl_path = rdir / f"CalligraphyBrush_Head_{cfg.round_id}.stl"

    print(f"[{cfg.round_id}] Building parametric Calligraphy Brush Head (v{cfg.version}, H={cfg.target_height_mm:.1f} mm)...")
    solid = build_brush_head_manifold(cfg)
    export_binary_stl_from_manifold(solid, stl_path)
    dt_cad = time.time() - t0
    bb = solid.bounding_box()
    print(
        f"[{cfg.round_id}] CAD built in {dt_cad:.2f}s | tris={solid.num_tri():,} | "
        f"dims=({bb[3]-bb[0]:.1f} x {bb[4]-bb[1]:.1f} x {bb[5]-bb[2]:.1f} mm)"
    )

    metrics = sess.evaluate_round(
        cfg.round_id,
        stl_path,
        render_samples=render_samples,
        skip_render=skip_render,
    )
    (rdir / "config.json").write_text(json.dumps(cfg.to_dict(), indent=2), encoding="utf-8")

    print(
        f"[{cfg.round_id}] QA closed={metrics['qa']['is_closed_manifold']} islands={metrics['qa']['islands']} | "
        f"Sil_IoU={metrics['silhouette_iou']:.2f}% | Outer_IoU={metrics['outer_envelope_iou']:.2f}% | "
        f"Interior={metrics['composite_interior_score']} | Bottleneck={metrics['bottleneck']['stage']}"
    )
    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description="Build & evaluate Calligraphy Brush Head AutoLab round")
    ap.add_argument("round_id", default="R02", nargs="?")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()
    run_round(args.round_id, render_samples=args.samples, skip_render=args.skip_render)


if __name__ == "__main__":
    main()
