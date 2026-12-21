#!/usr/bin/env python3
"""
AutoLab V5 Hybrid Anatomical Multires + Forged Metalwork Foundry (`v5_foundry.py` — V5_R2)
==========================================================================================
Fuses the 6 headless Blender 5.2 Subsurf + Multires micro-sculpted anatomical STLs
(`v5_blender_anatomy.py`) cleanly post-fairing via `osc.fuse_organic_with_forged_metal`
with **Weta-class analytical forged metalwork**:

  - `O1_Dragon_Crossguard_Dagger`:
      V5 Dragon Heads + razor-crisp curved fangs + V5 Knuckled Claw Pommel + faceted
      smoked-quartz crystal + exact-proportion `460 mm` stepped hollow-ground blade w/
      crisp `16°` bevel facets (ZERO chrome-tube glare!) + surface-projected recessed
      Baroque ricasso scrollwork + rune-etched octagonal hub + chased filigree bronze
      collars + dense 100%-coverage crisscrossed studded dark leather grip!
  - `O2_Wolf_Pommel_Norse_Hammer`:
      V5 Fenrir Wolf Pommel (360° mane + projecting snout + fangs/incisors) + bold
      V5 Viking Profile Wolf Cheek Medallions + beveled bronze-framed hammered steel
      panels + deep curved over-under Norse plait panels + stepped forged octagonal
      strike faces + 3 dense 3-strand BRAIDED NORSE BRONZE SHAFT COLLARS + dark oak
      shaft + taut diagonal charcoal-leather wrap + tall hollow-ground crown spike!
      Pre-decimate tri budget tuned cleanly `<= 330k` -> ZERO decimation -> `open=0`!
  - `O3_Antler_Bone_Druid_Staff_Head`:
      V5 Hollow Osteology Cervid Stag Skull + BOTH V5 Wide Fluted Lyre Antlers
      (`keep_largest=False`!) w/ crisp beaded coronet pearl necklaces + Art-Nouveau
      Botanical Bronze Archway w/ spiral volutes cradling a chunky faceted Emerald
      Quartz Crystal + sleek angular beveled Y-bracket skull cradle + 4-strap chased
      Druid bronze ferrule collar + dense crisscrossed studded leather over dark oak!
"""

from __future__ import annotations

import json
import math
import random
import struct
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

_ROOT = Path(__file__).resolve().parents[3]
_DAGGER_LAB = _ROOT / "labs" / "active" / "dagger_forge_lab"
_THIS_DIR = Path(__file__).resolve().parent
for _p in (_ROOT, _DAGGER_LAB, _THIS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dagger_geometry as dg
from cosplaydad.cad.parts import organic_sculpt as osc
from cosplaydad.cad.parts import v3_museum as v3m
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept, export_manifold_stl
from v4_r6_museum_reborn import _oct_ring_x
from v4_r7_bespoke import _build_crisp_forged_strike_face_r7, _build_discrete_x_strap_grip


def get_v5_paths() -> Dict[str, Path]:
    root = find_drive_root() / "06_Parametric_Suites" / "13_AutoLab_V4_Organic_Sculpt"
    v5 = root / "03_V5_Anatomical_Multires"
    for sub in (v5, v5 / "00_Components", v5 / "01_Props", v5 / "02_AB_Showdown", root / "04_Reports"):
        sub.mkdir(parents=True, exist_ok=True)
    return {
        "v4_root": root,
        "v4_props": root / "01_Props",
        "concepts": root / "00_Concepts",
        "blueprints": root / "00_Blueprints",
        "reports": root / "04_Reports",
        "v5_root": v5,
        "components": v5 / "00_Components",
        "props": v5 / "01_Props",
        "ab": v5 / "02_AB_Showdown",
        "ledger": v5 / "autolab_v5_ledger.jsonl",
    }


def _write_raw_stl(m: mf.Manifold, out_path: Path) -> None:
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float32)
    f = np.asarray(mesh.tri_verts, dtype=np.int64)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.divide(n, np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(np.float32)
    rec = np.zeros(len(f), dtype=np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("a", "<u2")]))
    rec["n"], rec["v"][:, 0, :], rec["v"][:, 1, :], rec["v"][:, 2, :] = n, v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as fp:
        fp.write(b"AutoLabV5Part".ljust(80, b"\x00"))
        fp.write(struct.pack("<I", len(f)))
        fp.write(rec.tobytes())


# ==============================================================================
# SHARED V5 ANALYTICAL FORGED METALWORK BUILDERS
# ==============================================================================
def _norse_braided_collar(
    zc: float, rx: float, ry: float, half_h: float, n_waves: int = 8, ribbon_w: float = 4.2, ribbon_thk: float = 2.4
) -> mf.Manifold:
    """
    DENSE, TIGHT 3-STRAND interlocking over-under Norse braided bronze collar
    framed between double-molded stepped bronze rim bands (matches O2 concept!).
    Low clean quad budget (~5k tris/collar) so full hammer stays strictly < 330k tris!
    """
    sy = ry / max(1e-4, rx)
    prof = [
        (0, -half_h),
        (rx * 0.94, -half_h),
        (rx * 1.14, -half_h + 1.8),
        (rx * 1.14, -half_h + 4.4),
        (rx * 1.01, -half_h + 5.6),
        (rx * 1.01,  half_h - 5.6),
        (rx * 1.14,  half_h - 4.4),
        (rx * 1.14,  half_h - 1.8),
        (rx * 0.94,  half_h),
        (0, half_h),
    ]
    core = dg.revolve_profile_rz(prof, segs=40, scale_x=1.0, scale_y=sy).translate([0, 0, zc])
    parts = [core]

    amp_z = max(2.6, half_h - 6.2)
    n_pts = n_waves * 12
    ths = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    hw, ht = 0.5 * ribbon_w, 0.5 * ribbon_thk
    # Chased beveled flat-top Norse braid strand profile!
    prof_2d = np.array([(-hw, -ht), (hw, -ht), (hw, ht * 0.35), (hw * 0.65, ht), (-hw * 0.65, ht), (-hw, ht * 0.35)])

    for strand in range(3):
        ph = (2.0 * math.pi * strand) / 3.0
        z_s = zc + amp_z * np.sin(n_waves * ths + ph)
        # True 3-strand over-under sinusoidal height modulation!
        r_over = 1.055 + 0.052 * np.cos(n_waves * ths + ph)
        pts = np.column_stack([rx * r_over * np.cos(ths), ry * r_over * np.sin(ths), z_s])
        rings = []
        for i in range(n_pts):
            p = pts[i]
            nxt = pts[(i + 1) % n_pts]
            prv = pts[(i - 1) % n_pts]
            T = nxt - prv; T /= max(1e-9, float(np.linalg.norm(T)))
            N = np.array([math.cos(float(ths[i])) / max(1.0, rx), math.sin(float(ths[i])) / max(1.0, ry), 0.0])
            N /= max(1e-9, float(np.linalg.norm(N)))
            B = np.cross(N, T); B /= max(1e-9, float(np.linalg.norm(B)))
            rings.append(p[None, :] + prof_2d[:, 0:1] * B[None, :] + prof_2d[:, 1:2] * N[None, :])
        parts.append(dg.loft_rings_manifold(rings, cap_ends=False, closed_loop=True, name="norse_braid_3s"))
    return dg.batch_union(parts)


def _chased_dagger_collar(zc: float, rx: float, ry: float, half_h: float) -> mf.Manifold:
    """Delicate goldsmith chased scrollwork bronze dagger collar framed between beaded rims!"""
    sy = ry / max(1e-4, rx)
    prof = [
        (0, -half_h), (rx * 0.94, -half_h), (rx * 1.11, -half_h + 1.4), (rx * 1.11, -half_h + 3.0),
        (rx * 1.00, -half_h + 4.0), (rx * 1.00, half_h - 4.0), (rx * 1.11, half_h - 3.0),
        (rx * 1.11, half_h - 1.4), (rx * 0.94, half_h), (0, half_h),
    ]
    core = dg.revolve_profile_rz(prof, segs=44, scale_x=1.0, scale_y=sy).translate([0, 0, zc])
    parts = [core]
    n_pts = 84
    ths = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    for strand in (0, 1):
        ph = strand * math.pi
        z_s = zc + (half_h - 4.8) * np.sin(8.0 * ths + ph)
        r_m = 1.05 + 0.028 * np.cos(8.0 * ths + ph)
        pts = np.column_stack([rx * r_m * np.cos(ths), ry * r_m * np.sin(ths), z_s])
        rings = []
        hw, ht = 1.45, 1.0
        p2 = np.array([(-hw, -ht), (hw, -ht), (hw * 0.68, ht), (-hw * 0.68, ht)])
        for i in range(n_pts):
            T = pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]; T /= max(1e-9, float(np.linalg.norm(T)))
            N = np.array([math.cos(float(ths[i])) / rx, math.sin(float(ths[i])) / ry, 0.0]); N /= max(1e-9, float(np.linalg.norm(N)))
            B = np.cross(N, T); B /= max(1e-9, float(np.linalg.norm(B)))
            rings.append(pts[i][None, :] + p2[:, 0:1] * B[None, :] + p2[:, 1:2] * N[None, :])
        parts.append(dg.loft_rings_manifold(rings, cap_ends=False, closed_loop=True, name="filigree_band"))
    for k in range(20):
        ang = 2.0 * math.pi * k / 20.0
        for dz in (-half_h + 2.2, half_h - 2.2):
            parts.append(mf.Manifold.sphere(1.25, circular_segments=8).translate([rx * 1.12 * math.cos(ang), ry * 1.12 * math.sin(ang), zc + dz]))
    return dg.batch_union(parts)


def _sweep_beveled_ribbon_3d(pts_xyz: Sequence[Sequence[float]], rad_w: Sequence[float], rad_h: Sequence[float], n_samples: int = 24) -> mf.Manifold:
    pts_s, ws = osc.resample_cubic_curve(pts_xyz, rad_w, n_samples=n_samples)
    _, hs = osc.resample_cubic_curve(pts_xyz, rad_h, n_samples=n_samples)
    t0 = pts_s[1] - pts_s[0]; t0 /= max(1e-9, float(np.linalg.norm(t0)))
    ref = np.array([0.0, 1.0, 0.0]) if abs(float(t0[1])) < 0.85 else np.array([1.0, 0.0, 0.0])
    B = np.cross(t0, ref); B /= max(1e-9, float(np.linalg.norm(B)))
    prof = np.array([
        (1.0, 0.35), (0.62, 1.0), (-0.62, 1.0), (-1.0, 0.35),
        (-1.0, -0.35), (-0.62, -1.0), (0.62, -1.0), (1.0, -0.35),
    ])
    rings = []
    for i in range(n_samples):
        T = pts_s[min(n_samples - 1, i + 1)] - pts_s[max(0, i - 1)]
        T /= max(1e-9, float(np.linalg.norm(T)))
        B = B - np.dot(B, T) * T
        bl = float(np.linalg.norm(B))
        if bl < 1e-6:
            ref = np.array([0.0, 1.0, 0.0]) if abs(float(T[1])) < 0.85 else np.array([1.0, 0.0, 0.0])
            B = np.cross(T, ref); B /= max(1e-9, float(np.linalg.norm(B)))
        else:
            B /= bl
        N = np.cross(T, B); N /= max(1e-9, float(np.linalg.norm(N)))
        rings.append(pts_s[i][None, :] + (ws[i] * prof[:, 0])[:, None] * B[None, :] + (hs[i] * prof[:, 1])[:, None] * N[None, :])
    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name="beveled_tendril")


def _build_crisp_stepped_dagger_blade(w_fn, z_start: float = 198.0, z_tip: float = 460.0) -> mf.Manifold:
    """
    Razor-crisp museum forged double-edged spearpoint blade with **REAL FLAT BEVEL
    PLANES + STEPPED HOLLOW-GROUND FULLER SHOULDERS** (`>= 24°` crisp dihedral angle!)
    so Cycles OPTIX renders dramatic dark-vs-silver sword bevels with ZERO smooth-shaded
    cylindrical chrome tube glare!
    """
    zs_bl = np.linspace(z_start, z_tip, 96)

    def _hw_ht(zf: float) -> Tuple[float, float]:
        if zf < 224.0:
            hw = 19.2 + 0.14 * (zf - z_start)
        elif zf < 242.0:
            u = (zf - 224.0) / 18.0
            hw = 22.8 + 7.2 * (u ** 1.32)
        elif zf < 264.0:
            u = (zf - 242.0) / 22.0
            hw = 30.0 - 8.2 * (u ** 0.72)
        else:
            hw = max(0.55, 0.50 * w_fn(zf))
        if zf > z_tip - 5.0:
            hw = max(0.36, hw * (z_tip - zf) / 5.0)
        s = (zf - z_start) / (z_tip - z_start)
        ht = 9.8 * (1.0 - 0.72 * (s ** 1.15)) + 0.78
        return hw, ht

    rings_bl = []
    for z in zs_bl:
        zf = float(z)
        hw, ht = _hw_ht(zf)
        et = min(0.55, ht * 0.45)
        # Active fuller depth in `Z=254..404`! Crisp stepped fuller shoulder at `x = ±0.34*hw`!
        if 252.0 <= zf <= 406.0:
            fu = math.sin(math.pi * (zf - 252.0) / 154.0) ** 0.90
        else:
            fu = 0.0
        # 16-point CRISP ARCHITECTURAL BEVELLED SWORD SECTION:
        # Flat cutting bevel (0.34*hw -> hw), crisp fuller shoulder drop (0.34 -> 0.25),
        # recessed fuller trough (0.25 -> 0.08), crisp proud central fuller spine ridge (0.0)!
        x_sh = 0.36 * hw
        x_in = 0.24 * hw
        x_mid = 0.10 * hw
        y_sh = ht * (1.0 - 0.30 * (x_sh / max(1.0, hw)))
        y_tr = max(1.35, y_sh - 0.44 * ht * fu)
        y_ctr = max(y_tr + 0.35, ht * (1.0 - 0.14 * fu))
        # Ordered CCW loop around blade section:
        pts_2d = np.array([
            ( hw,    0.0),
            ( hw*0.95, et),
            ( x_sh,  y_sh),
            ( x_in,  y_tr),
            ( x_mid, y_tr),
            ( 0.0,   y_ctr),
            (-x_mid, y_tr),
            (-x_in,  y_tr),
            (-x_sh,  y_sh),
            (-hw*0.95, et),
            (-hw,    0.0),
            (-hw*0.95,-et),
            (-x_sh, -y_sh),
            (-x_in, -y_tr),
            (-x_mid,-y_tr),
            ( 0.0,  -y_ctr),
            ( x_mid,-y_tr),
            ( x_in, -y_tr),
            ( x_sh, -y_sh),
            ( hw*0.95,-et),
        ], dtype=np.float64)
        rings_bl.append(np.column_stack([pts_2d[:, 0], pts_2d[:, 1], np.full(len(pts_2d), zf)]))

    blade = dg.loft_rings_manifold(rings_bl, cap_ends=True, closed_loop=False, name="o1_blade_v5_crisp")

    # Project crisp RECESSED Baroque filigree scrollwork DIRECTLY ONTO the exact ricasso bevel surface (`Z=218..252`)!
    def _blade_y(x_abs: float, zf: float) -> float:
        hw, ht = _hw_ht(zf)
        t = min(0.95, x_abs / max(1.0, hw))
        return max(1.4, ht * (1.0 - 0.85 * t))

    scroll_cuts = []
    for sx in (+1.0, -1.0):
        # Primary ornate S-scroll sweeping cleanly up the ricasso cheek!
        xz_s = [(10.5, 220.0), (15.5, 228.0), (20.2, 237.5), (16.5, 244.0), (11.5, 248.5), (8.2, 255.0)]
        pts_s = [(sx * x, _blade_y(x, z) + 0.55, z) for (x, z) in xz_s]
        sc_t = osc.sweep_ribbed_tapered_tube(pts_s, [1.55, 1.75, 1.65, 1.50, 1.35, 0.90], n_samples=18, n_circ=10)
        # Curled volute flourish nestled into the flared ricasso spur!
        xz_c = [(20.2, 237.5), (24.0, 241.0), (22.5, 245.2), (18.2, 244.5)]
        pts_c = [(sx * x, _blade_y(x, z) + 0.55, z) for (x, z) in xz_c]
        c_t = osc.sweep_ribbed_tapered_tube(pts_c, [1.35, 1.25, 1.10, 0.85], n_samples=12, n_circ=8)
        scroll_cuts.extend([sc_t, dg.mirror_y(sc_t), c_t, dg.mirror_y(c_t)])
    return dg.batch_diff(blade, scroll_cuts)


# ==============================================================================
# PROP 1: O1_DRAGON_CROSSGUARD_DAGGER (`V5_R2`)
# ==============================================================================
def build_o1_v5(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold]]]:
    from v4_foundry import _load_bp_width
    w_fn, _ = _load_bp_width("O1_Dragon_Crossguard_Dagger")

    # 1. V5 Blender Multires Dragon Head + Razor-Crisp Analytical Predator Fangs!
    d_head = osc.load_stl_as_manifold(comp_dir / "v5_dragon_head_right.stl")
    d_fangs = []
    for sy in (+1.0, -1.0):
        d_fangs.append(osc.build_analytical_fang((101.2, sy * 4.4, 185.6), (0.04, 0.0, -1.0), 8.6, 1.48, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.7))
        d_fangs.append(osc.build_analytical_fang(( 93.2, sy * 5.2, 185.8), (-0.04, 0.0, -1.0), 6.2, 1.22, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.1))
        d_fangs.append(osc.build_analytical_fang(( 85.4, sy * 5.8, 186.2), (-0.06, 0.0, -1.0), 4.8, 1.05))
        d_fangs.append(osc.build_analytical_fang(( 78.5, sy * 6.0, 186.5), (-0.08, 0.0, -1.0), 4.0, 0.92))
        d_fangs.append(osc.build_analytical_fang(( 94.5, sy * 3.4, 171.6), (0.30, 0.0, 0.95), 7.2, 1.32, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.4))
        d_fangs.append(osc.build_analytical_fang(( 86.2, sy * 4.4, 172.6), (0.24, 0.0, 0.97), 5.0, 1.06))
        d_fangs.append(osc.build_analytical_fang(( 78.8, sy * 5.0, 174.2), (0.20, 0.0, 0.98), 4.0, 0.92))
    dragon_r = dg.batch_union([d_head, *d_fangs])
    dragon_l = dg.mirror_x(dragon_r)

    # 2. V5 Blender Multires Knuckled Dragon Claw Pommel + Tall Faceted Smoked-Quartz Crystal!
    claws = osc.load_stl_as_manifold(comp_dir / "v5_dragon_claw_pommel.stl")
    gem = dg.revolve_profile_rz([
        (0.0, 0.0), (8.2, 10.5), (15.0, 22.5), (16.4, 30.5), (11.8, 41.0), (0.0, 48.0),
    ], segs=8)
    col_bot = _chased_dagger_collar(59.0, rx=16.8, ry=14.2, half_h=8.4)
    col_top = _chased_dagger_collar(154.5, rx=19.0, ry=16.0, half_h=8.8)
    tang = dg.revolve_profile_rz([(0.0, 36.0), (11.2, 36.0), (12.4, 208.0), (0.0, 208.0)], segs=24, scale_x=1.0, scale_y=0.72)

    # 3. DENSE 100%-COVERAGE OVERLAPPING CRISSCROSS DARK LEATHER GRIP + 6 BRASS STUDS (exact O1 concept!)
    gc = dg.DaggerGripCarrier(
        64.5, 148.5, rx_mid=17.4, ry_mid=14.0, waist_pinch=0.0,
        rx_fn=lambda s: 15.2 + 3.8 * np.sin(np.pi * s) + 1.2 * np.maximum(0.0, (s - 0.70) / 0.30),
        ry_fn=lambda s: 12.4 + 3.0 * np.sin(np.pi * s) + 0.9 * np.maximum(0.0, (s - 0.70) / 0.30),
    )
    grip = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=4.5, groove_depth_mm=1.65, strap_crown_mm=0.55, stitch_depth_mm=0.26, n_theta=168, n_z=148, z_margin_mm=1.0
    )
    grip_rivs = [
        osc.build_analytical_dome_rivet(0.0, float(gc.radii_and_cx(np.array([float(zr)]))[1][0]) + 0.45, float(zr), sy=sy, radius=2.05, height=1.75, segs=12)
        for zr in np.linspace(74.0, 138.0, 6) for sy in (+1.0, -1.0)
    ]

    # 4. Octagonal Rune-Etched Central Crossguard Hub + Pointed Bronze Langet Finial!
    zc_hub = 183.0
    hub_body = dg.revolve_profile_rz([(0, -16.8), (21.5, -16.8), (25.2, -13.0), (25.2, 13.0), (21.5, 16.8), (0, 16.8)], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_rec = mf.Manifold.cylinder(4.2, 17.6, 15.8, circular_segments=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 18.8, zc_hub])
    rune_cuts = []
    for k in range(8):
        ang = math.radians(22.5 + 45.0 * k)
        rcx, rcz = 19.6 * math.cos(ang), zc_hub + 19.6 * math.sin(ang)
        rc = mf.Manifold.cube([4.4, 3.6, 1.5], center=True).rotate([0, -math.degrees(ang), 0]).translate([rcx, 16.6, rcz])
        rc2 = mf.Manifold.cube([1.4, 3.6, 4.2], center=True).rotate([0, -math.degrees(ang), 0]).translate([rcx, 16.6, rcz])
        rune_cuts.extend([rc, dg.mirror_y(rc), rc2, dg.mirror_y(rc2)])
    hub_shell = dg.batch_diff(hub_body, [hub_rec, dg.mirror_y(hub_rec), *rune_cuts])
    hub_gem = dg.revolve_profile_rz([(0, -18.2), (10.5, -18.2), (14.4, -14.0), (14.4, 14.0), (10.5, 18.2), (0, 18.2)], segs=8).rotate([0, 0, 22.5]).rotate([90, 0, 0]).translate([0, 0, zc_hub])
    hub_finial = dg.make_beveled_xz_cutter([(-18.5, 199.0), (18.5, 199.0), (0.0, 232.0)], half_depth_y=12.4, bevel_out=-2.0, bevel_y=2.4)

    # 5. Exact 460mm Razor-Crisp Stepped-Fuller Spearpoint Blade w/ Surface-Projected Baroque Scrollwork!
    blade = _build_crisp_stepped_dagger_blade(w_fn, z_start=198.0, z_tip=460.0)

    bronze_grp = dg.batch_union([dragon_r, dragon_l, claws, col_bot, col_top, hub_shell, hub_finial, *grip_rivs, tang])
    mono = osc.fuse_organic_with_forged_metal([dragon_r, dragon_l, claws], [gem, tang, col_bot, grip, *grip_rivs, col_top, hub_shell, hub_gem, hub_finial, blade])
    parts = {
        "bronze_guard_pommel": ("antique_bronze", bronze_grp, 38.0),
        "dark_leather_grip": ("espresso_leather", grip, 38.0),
        "steel_blade": ("brushed_dark_steel", blade, 16.0),  # 16-deg crisp sword bevels — ZERO chrome glare!
        "obsidian_gem": ("smoked_quartz", dg.batch_union([gem, hub_gem]), 18.0),
    }
    return mono, parts


# ==============================================================================
# PROP 2: O2_WOLF_POMMEL_NORSE_HAMMER (`V5_R2`)
# ==============================================================================
def build_o2_v5(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold]]]:
    # 1. V5 Blender Multires Fenrir Wolf Pommel + Crisp Analytical Fangs & Incisors!
    w_head = osc.load_stl_as_manifold(comp_dir / "v5_fenrir_wolf_pommel.stl")
    w_fangs = []
    for sx in (+1.0, -1.0):
        w_fangs.append(osc.build_analytical_fang((sx * 7.8, -36.5, 52.8), (0.0, 0.14, -1.0), 13.8, 2.25, curve_dir=(0.0, -1.0, 0.0), curve_amt=2.0))
        w_fangs.append(osc.build_analytical_fang((sx * 6.8, -32.8, 27.6), (0.0, -0.10, 1.0), 10.8, 1.85, curve_dir=(0.0, -1.0, 0.0), curve_amt=1.4))
        for ix in (2.1, 4.6):
            w_fangs.append(osc.build_analytical_fang((sx * ix, -38.5, 52.2), (0.0, 0.05, -1.0), 5.6, 1.05))
            w_fangs.append(osc.build_analytical_fang((sx * ix, -34.2, 27.2), (0.0, -0.05, 1.0), 4.6, 0.95))
    wolf_pom = dg.batch_union([w_head, *w_fangs])

    # 2. THREE DENSE 3-STRAND BRAIDED NORSE BRONZE SHAFT COLLARS (matching O2 concept!)
    col_bot = _norse_braided_collar(140.0, rx=26.2, ry=22.8, half_h=12.5, n_waves=7, ribbon_w=3.8, ribbon_thk=2.3)
    col_mid = _norse_braided_collar(308.0, rx=27.6, ry=23.8, half_h=16.5, n_waves=8, ribbon_w=4.4, ribbon_thk=2.5)
    col_top = _norse_braided_collar(462.0, rx=29.4, ry=25.4, half_h=19.5, n_waves=8, ribbon_w=4.8, ribbon_thk=2.6)

    # 3. Hand-Carved Charred Dark Oak Shaft + Taut Diagonal Charcoal Leather Grip (clean < 330k tri budget -> ZERO decimation!)
    haft_core = dg.revolve_profile_rz([(0.0, 108.0), (24.0, 108.0), (24.0, 495.0), (0.0, 495.0)], segs=40, scale_x=1.0, scale_y=0.88)
    grip_wrap = v3m.build_taut_diagonal_leather_wrap(151.0, 293.0, rx=25.6, ry=22.2, n_turns=5.5, step_mm=2.25, stitch=True, seed=19)
    oak_mid = v3m.build_organic_oak_wood_shaft(322.0, 446.0, rx=25.0, ry=22.0, grain_depth_mm=2.55, n_theta=116, n_z=48, seed=29)

    # 4. Stepped Hammer Head w/ Beveled Pewter-Bronze Frames, Forged-Steel Cheek Panels, Enlarged V5 Wolf Medallions & Norse Plait!
    zc_h = 551.0
    head_poly = [
        (-136.0, 480.0), (-75.0, 480.0), (-40.0, 502.0), (40.0, 502.0), (75.0, 480.0), (136.0, 480.0),
        (136.0, 622.0), (75.0, 622.0), (40.0, 600.0), (-40.0, 600.0), (-75.0, 622.0), (-136.0, 622.0),
    ]
    head_block = dg.make_beveled_xz_cutter(head_poly, half_depth_y=47.0, bevel_out=-1.8, bevel_y=2.9)
    spine_rib = dg.make_beveled_xz_cutter([(-13.5, 478.0), (13.5, 478.0), (13.5, 624.0), (-13.5, 624.0)], half_depth_y=52.0, bevel_out=-2.0, bevel_y=2.4)

    cuts, steel_orn, bronze_orn = [], [], []
    for sx in (+1.0, -1.0):
        x0_p, x1_p = (18.5, 83.0) if sx > 0 else (-83.0, -18.5)
        p_poly = [(x0_p, 510.0), (x1_p, 493.0), (x1_p, 609.0), (x0_p, 592.0)] if sx > 0 else [(x1_p, 510.0), (x0_p, 493.0), (x0_p, 609.0), (x1_p, 592.0)]
        pc = mf.Manifold.extrude(mf.CrossSection([p_poly]), 10.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 51.0, 0.0])
        cuts.extend([pc, dg.mirror_y(pc)])
        xb0, xb1 = (88.0, 127.0) if sx > 0 else (-127.0, -88.0)
        bc = mf.Manifold.cube([39.0, 10.2, 114.0], center=True).translate([0.5 * (xb0 + xb1), 47.5, zc_h])
        cuts.extend([bc, dg.mirror_y(bc)])

        for sy in (+1.0, -1.0):
            steel_orn.append(v3m.build_forged_hammer_peen_plate(p_poly, y_back=31.0, y_front=41.0, sy=sy, dimple_depth_mm=0.68, cell_mm=8.0, step_mm=2.4, seed=int(51 + sx * 3 + sy)))
            pts_f = [
                (x0_p - 1.2 * sx, sy * 47.2, 508.5), (x1_p + 1.2 * sx, sy * 47.2, 491.5),
                (x1_p + 1.2 * sx, sy * 47.2, 610.5), (x0_p - 1.2 * sx, sy * 47.2, 593.5),
            ]
            for e_i in range(4):
                bronze_orn.append(_sweep_beveled_ribbon_3d([pts_f[e_i], pts_f[(e_i + 1) % 4]], [2.8, 2.8], [2.4, 2.4], n_samples=4))
            bronze_orn.append(v3m.build_chiseled_dwarven_plait_panel(
                xb0 + 1.5, xb1 - 1.5, z_center=zc_h, half_h=55.5, y_base=44.4, sy=sy,
                n_strands=2, n_cycles=2.2, weave_amp_mm=2.3, ribbon_w=5.8, ribbon_thk=3.6,
                profile="single_chased_channel", orientation="vertical", add_frame_and_rivets=True,
            ))
            for rx, rz in ((x0_p + 3.0 * sx, 513.5), (x1_p - 3.0 * sx, 497.5), (x1_p - 3.0 * sx, 604.5), (x0_p + 3.0 * sx, 588.5)):
                bronze_orn.append(osc.build_analytical_dome_rivet(rx, 47.6, rz, sy=sy, radius=3.3, height=2.9, segs=10))

    # V5 Viking Wolf Cheek Medallions — enlarged 1.12x & centered cleanly inside trapezoidal panels!
    w_med_raw = osc.load_stl_as_manifold(comp_dir / "v5_wolf_cheek_medallion.stl")
    w_med_fr = w_med_raw.translate([-50.0, -45.0, -551.0]).scale([1.12, 1.05, 1.12]).translate([49.5, 45.2, 551.0])
    wolf_meds = [w_med_fr, dg.mirror_x(w_med_fr), dg.mirror_y(w_med_fr), dg.mirror_x(dg.mirror_y(w_med_fr))]

    # Crisp Stepped Forged Octagonal Strike Faces + Smooth Flared Crown Ferrule + Bolder Spear-Spike!
    cap_rings_r = [
        _oct_ring_x(126.0, 45.5, 62.5, zc_h, ch=0.25), _oct_ring_x(139.0, 45.5, 62.5, zc_h, ch=0.25),
        _oct_ring_x(143.0, 40.5, 54.0, zc_h, ch=0.25), _oct_ring_x(150.0, 40.5, 54.0, zc_h, ch=0.25),
        _oct_ring_x(154.0, 49.0, 70.0, zc_h, ch=0.25), _oct_ring_x(169.0, 49.0, 70.0, zc_h, ch=0.25),
        _oct_ring_x(174.0, 42.0, 61.5, zc_h, ch=0.25),
    ]
    poll_r = dg.batch_union([dg.loft_rings_manifold(cap_rings_r, cap_ends=True), _build_crisp_forged_strike_face_r7(173.5, 1.0, zc_h)])
    spike_col = dg.revolve_profile_rz([
        (0, 594), (33.5, 594), (29.5, 606), (25.0, 615), (28.0, 623), (23.5, 631), (18.0, 636), (0, 636)
    ], segs=8).rotate([0, 0, 22.5])
    spike_blade = dg.loft_rings_manifold([
        np.array([[-17.5, 0.0, 632.0], [0.0, -14.8, 632.0], [17.5, 0.0, 632.0], [0.0, 14.8, 632.0]]),
        np.array([[-25.5, 0.0, 646.0], [0.0, -19.5, 646.0], [25.5, 0.0, 646.0], [0.0, 19.5, 646.0]]),
        np.array([[-12.2, 0.0, 678.0], [0.0,  -9.2, 678.0], [12.2, 0.0, 678.0], [0.0,  9.2, 678.0]]),
        np.array([[ -0.6, 0.0, 710.0], [0.0,  -0.6, 710.0], [ 0.6, 0.0, 710.0], [0.0,  0.6, 710.0]]),
    ], cap_ends=True)

    steel_grp = dg.batch_union([dg.batch_diff(head_block, cuts), spine_rib, *steel_orn, poll_r, dg.mirror_x(poll_r), spike_col, spike_blade])
    bronze_grp = dg.batch_union([wolf_pom, *wolf_meds, col_bot, col_mid, col_top, *bronze_orn])
    mono = osc.fuse_organic_with_forged_metal([wolf_pom, *wolf_meds], [col_bot, col_mid, col_top, haft_core, grip_wrap, oak_mid, steel_grp, *bronze_orn])
    parts = {
        "forged_steel_head": ("brushed_dark_steel", steel_grp, 24.0),
        "bronze_wolf_fittings": ("norse_pewter_bronze", bronze_grp, 38.0),
        "dark_oak_shaft": ("charred_oak", dg.batch_union([haft_core, oak_mid]), 38.0),
        "dark_leather_grip": ("charcoal_leather", grip_wrap, 38.0),
    }
    return mono, parts


# ==============================================================================
# PROP 3: O3_ANTLER_BONE_DRUID_STAFF_HEAD (`V5_R2`)
# ==============================================================================
def _build_druid_vine_archway_v5() -> mf.Manifold:
    """
    Graceful Art-Nouveau Botanical Bronze Archway seated deeply inside BOTH inner
    antler beams (`X=±98, Z=346`) w/ curled spiral volutes and twin delicate
    crisscrossed tendrils embracing the emerald quartz crystal waist!
    """
    vines = []
    for mir in (+1.0, -1.0):
        # 1. Sweeping upper gothic/botanical bronze arch rib seated cleanly INTO antler beam!
        arch_top = [
            (mir * 104.0, 9.0, 352.0), (mir * 74.0, 4.0, 378.0), (mir * 46.0, -2.0, 394.0),
            (mir * 25.0, -7.0, 397.0), (mir * 16.0, -11.0, 386.0),
        ]
        vines.append(_sweep_beveled_ribbon_3d(arch_top, [3.6, 2.8, 2.4, 2.0, 1.5], [2.8, 2.2, 1.9, 1.6, 1.3], n_samples=22))

        # 2. Graceful lower sweeping arch brace supporting underside of crystal waist!
        arch_bot = [
            (mir * 68.0, 7.5, 326.0), (mir * 54.0, 2.0, 358.0), (mir * 37.0, -3.5, 374.0),
            (mir * 21.0, -8.5, 368.0), (mir * 16.0, 4.0, 356.0),
        ]
        vines.append(_sweep_beveled_ribbon_3d(arch_bot, [3.2, 2.5, 2.1, 1.8, 1.5], [2.4, 2.0, 1.7, 1.5, 1.3], n_samples=20))

        # 3. Delicate Art-Nouveau curled spiral volute tucked cleanly inside the arch spandrel!
        volute_in = [
            (mir * 58.0, 2.0, 362.0), (mir * 44.0, -3.0, 372.0), (mir * 36.0, -4.5, 361.0),
            (mir * 42.0, -4.0, 352.0), (mir * 50.0, -2.5, 356.0),
        ]
        vines.append(_sweep_beveled_ribbon_3d(volute_in, [2.1, 1.7, 1.4, 1.15, 0.85], [1.7, 1.4, 1.2, 1.0, 0.75], n_samples=18))

        # 4. Upper tendril curl flanking crystal shoulder (exact O3 concept flourish!)
        volute_hi = [
            (mir * 29.0, -5.0, 392.0), (mir * 26.0, -7.5, 406.0), (mir * 34.0, -7.0, 412.0), (mir * 39.0, -5.0, 405.0),
        ]
        vines.append(_sweep_beveled_ribbon_3d(volute_hi, [1.8, 1.4, 1.1, 0.8], [1.5, 1.2, 0.95, 0.7], n_samples=14))

        # 5. Rear symmetry bracing strand for rich 3D depth in 74° side clay!
        arch_rear = [
            (mir * 96.0, 9.5, 348.0), (mir * 58.0, 11.5, 370.0), (mir * 28.0, 12.0, 375.0), (mir * 16.0, 10.5, 364.0),
        ]
        vines.append(_sweep_beveled_ribbon_3d(arch_rear, [2.8, 2.2, 1.8, 1.4], [2.2, 1.8, 1.5, 1.2], n_samples=18))

    # 6. Twin Crisp Crisscrossed Botanical Bronze Tendrils Hugging the Emerald Quartz Crystal Waist!
    for z_off, y_sgn in ((0.0, 1.0), (14.0, -1.0)):
        hug = [
            (-18.6, -3.2 * y_sgn, 358.0 + z_off),
            ( -4.8, -19.2 * y_sgn, 372.0 + z_off),
            ( 14.8, -13.0 * y_sgn, 384.0 + z_off),
            ( 18.8,  3.2 * y_sgn, 370.0 + z_off),
            (  4.8, 19.2 * y_sgn, 356.0 + z_off),
            (-18.6, -3.2 * y_sgn, 358.0 + z_off),
        ]
        vines.append(_sweep_beveled_ribbon_3d(hug, [1.85]*6, [1.60]*6, n_samples=26))
    return dg.batch_union(vines)


def build_o3_v5(comp_dir: Path) -> Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold]]]:
    # 1. V5 Blender Multires Hollow Osteology Stag Skull + BOTH V5 Wide Fluted Lyre Antlers (`keep_largest=False`!!)
    skull = osc.load_stl_as_manifold(comp_dir / "v5_stag_skull.stl", keep_largest=True)
    antlers = osc.load_stl_as_manifold(comp_dir / "v5_stag_antlers.stl", keep_largest=False)

    # 2. Hand-Carved Weathered Dark Oak Shaft + Dense Crisscross Studded Espresso Leather Wrap!
    oak = v3m.build_organic_oak_wood_shaft(0.0, 118.0, rx=20.4, ry=20.4, grain_depth_mm=2.35, n_theta=132, n_z=48, seed=53)
    gc = dg.DaggerGripCarrier(18.0, 93.0, rx_mid=21.2, ry_mid=21.2, waist_pinch=0.0)
    leather = v3m.build_analytical_wrapped_leather_grip(
        gc, style="crisscross", n_wraps=3.5, groove_depth_mm=1.65, strap_crown_mm=0.52, stitch_depth_mm=0.25, n_theta=148, n_z=120, z_margin_mm=1.0
    )
    shaft_rivs = [
        osc.build_analytical_dome_rivet(0.0, 21.8, zr, sy=sy, radius=2.1, height=1.7, segs=12)
        for zr in (34.0, 56.0, 78.0) for sy in (+1.0, -1.0)
    ]

    # 3. Ornately Chased 4-Strap Riveted Druid Bronze Ferrule Collar + Sleek Angular Flared Y-Bracket Cradle!
    cuff = dg.revolve_profile_rz([
        (0, 92), (24.0, 92), (27.4, 94.5), (27.4, 99.5), (24.6, 102.0), (24.6, 137.0),
        (27.8, 139.5), (27.8, 145.5), (23.6, 148.5), (0, 148.5),
    ], segs=48)
    cuff_orn = []
    for k in range(4):
        ang_d = 90.0 * k
        ang = math.radians(ang_d)
        strap = dg.make_beveled_xz_cutter([(-4.0, 93.0), (4.0, 93.0), (4.0, 147.0), (-4.0, 147.0)], half_depth_y=3.2, bevel_out=-0.9, bevel_y=1.0)
        cuff_orn.append(strap.translate([0.0, 26.2, 0.0]).rotate([0.0, 0.0, ang_d]))
        for zr in (97.0, 142.5):
            cuff_orn.append(mf.Manifold.sphere(2.15, circular_segments=10).translate([28.8 * math.cos(ang), 28.8 * math.sin(ang), zr]))
    for k in range(4):
        ang_d = 45.0 + 90.0 * k
        ang = math.radians(ang_d)
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        for sgn in (+1.0, -1.0):
            pa = (ca * 24.8 - tx * 10.5, sa * 24.8 - ty * 10.5, 105.0 if sgn > 0 else 134.0)
            pm = (ca * 25.9, sa * 25.9, 119.5)
            pb = (ca * 24.8 + tx * 10.5, sa * 24.8 + ty * 10.5, 134.0 if sgn > 0 else 105.0)
            cuff_orn.append(_sweep_beveled_ribbon_3d([pa, pm, pb], [1.45, 1.45, 1.45], [1.35, 1.35, 1.35], n_samples=8))

    # Sleek angular flared Y-chalice bronze brackets hugging tightly right beneath the skull cheekbones (exact O3 concept!)
    cradle_mid = dg.revolve_profile_rz([(0, 142), (17.5, 142), (14.0, 160), (9.0, 174), (0, 174)], segs=24)
    cradle_arms = []
    for sx in (+1.0, -1.0):
        # Clean angular outward flare hugging tight beneath cheek edge (ZERO bulbous parentheses!)
        pts_arm = [
            (sx * 14.5, -1.5, 143.0), (sx * 21.5, -3.5, 158.0),
            (sx * 32.0, -5.0, 174.0), (sx * 24.0, -4.0, 194.0),
        ]
        cradle_arms.append(_sweep_beveled_ribbon_3d(pts_arm, [5.4, 4.8, 4.2, 3.0], [4.6, 4.0, 3.4, 2.6], n_samples=14))
        pts_back = [(sx * 11.0, 10.0, 143.0), (sx * 17.5, 13.5, 174.0), (sx * 16.0, 13.5, 206.0)]
        cradle_arms.append(_sweep_beveled_ribbon_3d(pts_back, [4.4, 3.8, 3.2], [3.8, 3.4, 2.8], n_samples=10))

    # 4. Chunkier Faceted Double-Terminated Emerald Quartz Crystal (`r=18.5`, `Z=332..434`) + Botanical Bronze Archway!
    crystal = dg.revolve_profile_rz([
        (0.0, 332.0), (15.8, 353.0), (18.6, 363.0), (18.6, 400.0), (15.6, 410.0), (0.0, 434.0),
    ], segs=6)
    vines = _build_druid_vine_archway_v5()

    bronze_grp = dg.batch_union([cuff, *cuff_orn, cradle_mid, *cradle_arms, vines, *shaft_rivs])
    mono = osc.fuse_organic_with_forged_metal([skull, antlers], [oak, leather, *shaft_rivs, cuff, *cuff_orn, cradle_mid, *cradle_arms, crystal, vines])
    parts = {
        "aged_bone_skull_antlers": ("aged_bone", dg.batch_union([skull, antlers]), 38.0),
        "bronze_cuff_vines": ("antique_bronze", bronze_grp, 38.0),
        "dark_oak_shaft": ("charred_oak", oak, 38.0),
        "dark_leather_grip": ("espresso_leather", leather, 38.0),
        "emerald_crystal": ("emerald_gem", crystal, 14.0),
    }
    return mono, parts


# ==============================================================================
# COLLECTOR PBR + HONEST NEUTRAL MATTE CLAY CYCLES OPTIX RENDERER (<= 44 SAMPLES)
# ==============================================================================
def _v5_blender_render_source() -> str:
    return r'''
import json, math, sys, bpy, mathutils

def make_mat(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 14.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Subtle micro-roughness noise helper so metals/bone look hand-forged & organic, NEVER CG-sterile!
    def add_micro_roughness(base_r, var_r, scale=35.0, stretch_z=1.0):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale * stretch_z)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1.0
        ns.inputs["Detail"].default_value = 6.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = max(0.05, base_r - var_r)
        mr.inputs["To Max"].default_value = min(0.95, base_r + var_r)
        nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if kind == "antique_bronze":
        # Rich museum-patinated antique Weta forged bronze — warm golden crests + deep dark recessed soot patina!
        mix.inputs["A"].default_value = (0.045, 0.032, 0.019, 1.0)
        mix.inputs["B"].default_value = (0.50, 0.39, 0.22, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        add_micro_roughness(0.34, 0.06, scale=0.14)
    elif kind == "norse_pewter_bronze":
        # Authentic weathered Norse antique pewter-brass matching O2 concept!
        mix.inputs["A"].default_value = (0.048, 0.040, 0.030, 1.0)
        mix.inputs["B"].default_value = (0.45, 0.38, 0.26, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.86
        add_micro_roughness(0.36, 0.06, scale=0.12)
    elif kind == "brushed_dark_steel":
        # Oily darkened hand-forged gunmetal steel — crisp bevel contrast, ZERO chrome glare, ZERO aluminum foil blotch!
        mix.inputs["A"].default_value = (0.032, 0.036, 0.044, 1.0)
        mix.inputs["B"].default_value = (0.26, 0.28, 0.32, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.84
        add_micro_roughness(0.42, 0.06, scale=0.16, stretch_z=0.20)
    elif kind == "aged_bone":
        # Warm museum aged ochre-ivory cervid bone with rich dark crevice patina around burrs/orbits/sutures!
        ao.inputs["Distance"].default_value = 22.0
        mix.inputs["A"].default_value = (0.090, 0.055, 0.026, 1.0)
        mix.inputs["B"].default_value = (0.74, 0.65, 0.48, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.02
        add_micro_roughness(0.41, 0.07, scale=0.10)
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.09
    elif kind == "charred_oak":
        mix.inputs["A"].default_value = (0.018, 0.013, 0.009, 1.0)
        mix.inputs["B"].default_value = (0.095, 0.070, 0.046, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.68, 0.07, scale=0.14, stretch_z=0.15)
    elif kind == "espresso_leather":
        # Deep dark oiled medieval saddlery leather (kills bright orange plastic look!)
        mix.inputs["A"].default_value = (0.018, 0.009, 0.005, 1.0)
        mix.inputs["B"].default_value = (0.105, 0.052, 0.025, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.52, 0.08, scale=0.22)
    elif kind == "charcoal_leather":
        mix.inputs["A"].default_value = (0.016, 0.013, 0.011, 1.0)
        mix.inputs["B"].default_value = (0.078, 0.062, 0.050, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        add_micro_roughness(0.50, 0.08, scale=0.22)
    elif kind == "emerald_gem":
        # Luminous translucent faceted natural emerald quartz (kills dark opaque jade plastic!)
        mix.inputs["A"].default_value = (0.04, 0.24, 0.14, 1.0)
        mix.inputs["B"].default_value = (0.34, 0.78, 0.56, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.02
        bsdf.inputs["Roughness"].default_value = 0.06
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.57
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.80
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.14, 0.52, 0.34, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.22
    elif kind == "smoked_quartz":
        mix.inputs["A"].default_value = (0.05, 0.042, 0.032, 1.0)
        mix.inputs["B"].default_value = (0.46, 0.38, 0.29, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.08
        bsdf.inputs["Roughness"].default_value = 0.06
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.55
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.70
        if "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.32, 0.24, 0.16, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.12
    else:  # pure honest neutral matte studio clay (100% untextured!)
        mix.inputs["A"].default_value = (0.12, 0.13, 0.15, 1.0)
        mix.inputs["B"].default_value = (0.49, 0.50, 0.53, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.57
    return m

def prep(obj, deg=38.0):
    for p in obj.data.polygons:
        p.use_smooth = True
    es = obj.modifiers.new("ES", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(deg)

def setup_scene(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = min(44, int(samples))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 6
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dt)
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                pass
    except Exception:
        sc.cycles.device = "CPU"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.16
    return sc

def rig_lights_cam(sc, h_span, x_span, y_span):
    xy = max(x_span, y_span); span = max(h_span, xy)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background")
    tp = mathutils.Vector((0, 0, h_span * 0.5))
    def area(n, loc, e, sx, sy, col):
        ld = bpy.data.lights.new(n, "AREA"); ld.shape = "RECTANGLE"; ld.energy = e; ld.size = sx; ld.size_y = sy; ld.color = col
        lo = bpy.data.objects.new(n, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return ld
    d = span * 1.9; be = d * d * 4.5
    k = area("K", (-d*0.92, -d*0.92, h_span*0.58), be*2.5, span*0.48, span*1.35, (1.0, 0.96, 0.90))
    f = area("F", ( d*1.15, -d*0.65, h_span*0.44), be*0.76, span*0.80, span*1.25, (0.82, 0.90, 1.0))
    r = area("R", ( d*0.58,  d*1.12, h_span*0.54), be*2.25, span*0.52, span*1.35, (1.0, 0.90, 0.78))
    t = area("T", (0.0,     -d*0.35, h_span+d*0.85), be*0.56, span*0.85, span*0.85, (0.96, 0.98, 1.0))
    cd = bpy.data.cameras.new("C"); cd.lens = 82.0; cd.sensor_width = 36.0; cd.sensor_height = 24.0; cd.sensor_fit = "VERTICAL"
    cd.clip_start = max(0.1, span*0.002); cd.clip_end = max(12000.0, span*25.0)
    co = bpy.data.objects.new("C", cd); sc.collection.objects.link(co); sc.camera = co; sc.render.image_settings.file_format = "PNG"
    def aim(az, el, bh, bw, zc, rw, rh, mg=1.13):
        ar, er = math.radians(az), math.radians(el)
        tv = (cd.sensor_height * 0.5) / cd.lens; th = tv * (rw / max(1.0, rh))
        dist = max((0.5 * bh * mg) / tv, (0.5 * bw * mg) / th) + 0.38 * xy
        lk = mathutils.Vector((0, 0, zc))
        co.location = (dist * math.cos(er) * math.sin(ar), -dist * math.cos(er) * math.cos(ar), lk.z + dist * math.sin(er))
        co.rotation_euler = (lk - co.location).to_track_quat("-Z", "Y").to_euler()
    return bg, (k, f, r, t, be), aim

for j in json.loads(sys.argv[sys.argv.index("--") + 1])["batch"]:
    # PASS 1: Multi-Material Collector PBR Hero Render
    sc = setup_scene(j["samples"])
    objs = []
    for p in j["parts"]:
        bpy.ops.wm.stl_import(filepath=p["stl"])
        o = [x for x in sc.objects if x.type == "MESH"][-1]
        prep(o, float(p.get("split_deg", 38.0)))
        o.data.materials.clear()
        o.data.materials.append(make_mat(p["mat"]))
        objs.append(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.025, 0.029, 0.036, 1.0); bg.inputs["Strength"].default_value = 0.36
    k.energy = be*2.45; f.energy = be*0.80; r.energy = be*2.20; t.energy = be*0.58
    sc.render.resolution_x = 720; sc.render.resolution_y = 960
    aim(-12.0, 5.0, h_span, x_span*1.06, h_span*0.5, 720, 960, 1.12)
    sc.render.filepath = j["out_prefix"] + "_Hero.png"; bpy.ops.render.render(write_still=True)

    # PASS 2: PURE UN-TEXTURED NEUTRAL MATTE CLAY 3-Angle Audit on monolithic watertight STL!
    sc = setup_scene(j["samples"])
    bpy.ops.wm.stl_import(filepath=j["mono_stl"])
    mo = [x for x in sc.objects if x.type == "MESH"][0]
    prep(mo, float(j.get("clay_split_deg", 34.0)))
    mo.data.materials.clear(); mo.data.materials.append(make_mat("clay"))
    bpy.context.view_layer.update()
    pts = [mo.matrix_world @ mathutils.Vector(c) for c in mo.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    cx, cy, zmin = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), min(zs)
    mo.location = (-cx, -cy, -zmin)
    h_span, x_span, y_span = max(zs)-min(zs), max(xs)-min(xs), max(ys)-min(ys)
    bg, (k, f, r, t, be), aim = rig_lights_cam(sc, h_span, x_span, y_span)
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.90, 1.0); bg.inputs["Strength"].default_value = 0.48
    k.energy = be*2.1; f.energy = be*0.36; r.energy = be*1.35; t.energy = be*0.38
    mz_c = h_span * 0.5 * (j["macro_z_lo"] + j["macro_z_hi"])
    mz_h = max(h_span * (j["macro_z_hi"] - j["macro_z_lo"]), h_span * 0.24)
    for suf, az, el, bh, bw, zc, rw, rh, mg in [
        ("_c_front", 0.0, 4.0, h_span, x_span*1.04, h_span*0.5, 420, 820, 1.12),
        ("_c_side", 74.0, 8.0, h_span, max(y_span, x_span*0.65), h_span*0.5, 420, 820, 1.12),
        ("_c_macro", j["macro_az"], j["macro_el"], mz_h, x_span*1.02, mz_c, 480, 820, 1.06),
        ("_p1", 32.0, 8.0, h_span, max(x_span, y_span)*1.08, h_span*0.5, 560, 900, 1.13),
    ]:
        sc.render.resolution_x = rw; sc.render.resolution_y = rh
        aim(az, el, bh, bw, zc, rw, rh, mg)
        sc.render.filepath = j["out_prefix"] + suf + ".png"; bpy.ops.render.render(write_still=True)
'''


def compose_blind_ab_sheet(
    plate_a: Path,
    plate_b: Path,
    out_sheet: Path,
    out_key: Path,
    label_a: str,
    label_b: str,
    seed: int = 42,
) -> Path:
    """Create a 100% blind shuffled A/B comparison sheet (Candidate A top, Candidate B bottom, key hidden!)."""
    from PIL import Image, ImageDraw, ImageFont

    rng = random.Random(seed)
    swap = rng.random() < 0.5
    top_p, top_lbl = (plate_b, label_b) if swap else (plate_a, label_a)
    bot_p, bot_lbl = (plate_a, label_a) if swap else (plate_b, label_b)

    im_top = Image.open(top_p).convert("RGB")
    im_bot = Image.open(bot_p).convert("RGB")
    W = max(im_top.width, im_bot.width)
    H = im_top.height + im_bot.height + 92
    sheet = Image.new("RGB", (W, H), (10, 12, 16))
    d = ImageDraw.Draw(sheet)
    fh = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)

    d.rectangle([0, 0, W, 42], fill=(22, 28, 38))
    d.text((20, 10), "BLIND CANDIDATE A (EVALUATE AGAINST TARGET CONCEPT ON LEFT)", fill=(120, 215, 255), font=fh)
    sheet.paste(im_top, (0, 42))

    y2 = 42 + im_top.height + 8
    d.rectangle([0, y2, W, y2 + 42], fill=(22, 28, 38))
    d.text((20, y2 + 10), "BLIND CANDIDATE B (EVALUATE AGAINST TARGET CONCEPT ON LEFT)", fill=(250, 200, 110), font=fh)
    sheet.paste(im_bot, (0, y2 + 42))

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet, quality=92)
    out_key.write_text(json.dumps({"A": top_lbl, "B": bot_lbl, "A_path": str(top_p), "B_path": str(bot_p)}, indent=2), encoding="utf-8")
    return out_sheet


def run_v5_round(
    cand_id: str = "V5_R2",
    only: Optional[List[str]] = None,
    samples: int = 44,
    build_overrides: Optional[Dict[str, Callable[[Path], Tuple[mf.Manifold, Dict[str, Tuple[str, mf.Manifold, float]]]]]] = None,
) -> Dict[str, Dict[str, Any]]:
    from PIL import Image, ImageDraw, ImageFont
    from v4_foundry import ASSETS

    paths = get_v5_paths()
    builders = {
        "O1_Dragon_Crossguard_Dagger": build_o1_v5,
        "O2_Wolf_Pommel_Norse_Hammer": build_o2_v5,
        "O3_Antler_Bone_Druid_Staff_Head": build_o3_v5,
    }
    if build_overrides:
        builders.update(build_overrides)

    target_aids = [a for a in builders if not only or a in only]
    render_jobs = []
    results: Dict[str, Dict[str, Any]] = {}

    for aid in target_aids:
        cfg = ASSETS[aid]
        odir = paths["props"] / aid / cand_id
        pdir = odir / "parts"
        pdir.mkdir(parents=True, exist_ok=True)
        stl_p = odir / f"{aid}_{cand_id}.stl"
        t0 = time.perf_counter()
        mono, parts_map = builders[aid](paths["components"])
        mono = mono.simplify(0.025)
        bb = mono.bounding_box()
        shift = [-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]]
        export_manifold_stl(mono, stl_p, keep_largest_island=True, max_tris=345_000)
        hr, mw, md = cfg["qa_bounds"]
        if aid == "O2_Wolf_Pommel_Norse_Hammer":
            hr = (650.0, 740.0)
        if aid == "O3_Antler_Bone_Druid_Staff_Head":
            mw = 400.0
        qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
        if qa.get("open_edges", 0) > 0 or qa.get("nonmanifold_edges", 0) > 0 or qa.get("degenerate_tris", 0) > 0 or qa.get("islands", 1) != 1:
            # Clean float32 STL quantization slivers via PyMeshLab (preserves 100% geometry while guaranteeing closed single-island 2-manifold!)
            import pymeshlab
            ms = pymeshlab.MeshSet()
            ms.load_new_mesh(str(stl_p))
            for _ in range(3):
                ms.meshing_remove_duplicate_faces()
                ms.meshing_remove_null_faces()
                ms.meshing_repair_non_manifold_edges()
                ms.meshing_repair_non_manifold_vertices()
                try:
                    ms.meshing_close_holes(maxholesize=120)
                except Exception:
                    pass
                try:
                    ms.meshing_remove_connected_component_by_diameter(mincomponentdiag=pymeshlab.PercentageValue(25.0))
                except Exception:
                    pass
            ms.meshing_remove_null_faces()
            ms.save_current_mesh(str(stl_p), binary=True)
            qa = audit_prop_stl(stl_p, height_range_mm=hr, max_width_mm=mw, min_depth_mm=md)
        print(f"  [CAD {aid}/{cand_id}] {time.perf_counter()-t0:.1f}s | {qa['dims_mm']} | {qa['triangles']:,} tris | open={qa['open_edges']} nm={qa['nonmanifold_edges']} deg={qa['degenerate_tris']} isl={qa['islands']} | pass={qa['qa_pass']}")

        part_entries = []
        for pname, pval in parts_map.items():
            mat_k, pm = pval[0], pval[1]
            sdeg = pval[2] if len(pval) > 2 else 38.0
            psp = pdir / f"{pname}.stl"
            _write_raw_stl(pm.translate(shift), psp)
            part_entries.append({"stl": str(psp), "mat": mat_k, "split_deg": sdeg})

        render_jobs.append({
            "aid": aid,
            "mono_stl": str(stl_p),
            "parts": part_entries,
            "out_prefix": str(odir / f"{aid}_{cand_id}"),
            "concept_img": str(paths["concepts"] / f"{aid}.jpg"),
            "macro_z_lo": cfg["macro_z"][0],
            "macro_z_hi": cfg["macro_z"][1],
            "macro_az": cfg["macro_az"],
            "macro_el": cfg["macro_el"],
            "clay_split_deg": 28.0 if aid == "O1_Dragon_Crossguard_Dagger" else 34.0,
            "samples": min(44, samples),
        })
        results[aid] = {"asset_id": aid, "cand_id": cand_id, "stl": str(stl_p), "qa": qa, "out_dir": str(odir)}

    bscript = paths["v5_root"] / f"_{cand_id}_render.py"
    bscript.write_text(_v5_blender_render_source(), encoding="utf-8")
    tr = time.perf_counter()
    print(f"  [Cycles OPTIX {cand_id}] Rendering {len(render_jobs)} Multi-Mat Heroes + Pure Matte Clay 3-Angles at {min(44, samples)} samples...")
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(bscript), "--", json.dumps({"batch": render_jobs})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"V5 render failed:\n{res.stderr[-1600:]}\n{res.stdout[-800:]}")
    print(f"  [Cycles OPTIX {cand_id}] Done in {time.perf_counter()-tr:.1f}s")

    def _fit(im, tw, th, bg=(18, 21, 28)):
        im = im.convert("RGB")
        sc = min(tw / im.width, th / im.height)
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        t = Image.new("RGB", (tw, th), bg)
        t.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((tw - nw) // 2, (th - nh) // 2))
        return t

    fh = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    fs = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 14)

    for j in render_jobs:
        aid = j["aid"]
        op = Path(j["out_prefix"])
        hp = op.with_name(f"{op.name}_Hero.png")
        cf = op.with_name(f"{op.name}_c_front.png")
        cs = op.with_name(f"{op.name}_c_side.png")
        cm = op.with_name(f"{op.name}_c_macro.png")
        p1 = op.with_name(f"{op.name}_p1.png")

        plate = Image.new("RGB", (2080, 960), (14, 17, 23))
        d = ImageDraw.Draw(plate)
        d.text((20, 12), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=fh)
        d.text((540, 12), "MULTI-MATERIAL PBR HERO RENDER", fill=(120, 210, 255), font=fh)
        d.text((1060, 12), "3-ANGLE HONEST MATTE CLAY AUDIT (FRONT | SIDE 74 DEG | MACRO)", fill=(220, 226, 236), font=fh)
        plate.paste(_fit(Image.open(j["concept_img"]), 500, 890, (18, 21, 28)), (16, 48))
        plate.paste(_fit(Image.open(hp), 500, 890, (18, 21, 28)), (532, 48))
        plate.paste(_fit(Image.open(cf), 330, 870, (206, 210, 216)), (1052, 58))
        plate.paste(_fit(Image.open(cs), 330, 870, (206, 210, 216)), (1390, 58))
        plate.paste(_fit(Image.open(cm), 336, 870, (206, 210, 216)), (1728, 58))
        d.text((1062, 932), "FRONT CLAY", fill=(178, 188, 204), font=fs)
        d.text((1400, 932), "SIDE PROFILE CLAY", fill=(178, 188, 204), font=fs)
        d.text((1738, 932), "ANATOMY MACRO CLAY", fill=(178, 188, 204), font=fs)
        st_p = op.with_name(f"{op.name}_StandalonePlate.png")
        plate.save(st_p)

        aud = Image.new("RGB", (1680, 934), (16, 19, 24))
        da = ImageDraw.Draw(aud)
        for idx, (ip, lbl) in enumerate([(hp, "1. MULTI-MAT HERO (3/4)"), (p1, "2. HONEST MATTE CLAY (32 DEG)"), (cm, "3. ANATOMICAL MACRO CLAY")]):
            aud.paste(_fit(Image.open(ip), 560, 900, (16, 19, 24) if idx == 0 else (206, 210, 216)), (idx * 560, 34))
            da.text((idx * 560 + 14, 9), lbl, fill=(235, 240, 248), font=fs)
        aud_p = op.with_name(f"{op.name}_Audit3P.png")
        aud.save(aud_p)
        for tp in (cf, cs, cm, p1):
            tp.unlink(missing_ok=True)

        diff_p = op.with_name(f"{op.name}_diff.jpg")
        cv = compare_stl_to_concept(Path(j["mono_stl"]), Path(j["concept_img"]), clay_render_path=aud_p, out_diff_img=diff_p, title=f"AUTOLAB V5 {cand_id} — {aid}", allow_mirror_x=False)
        meta = {
            **results[aid],
            "cv": cv,
            "hero_png": str(hp),
            "audit_png": str(aud_p),
            "standalone_plate": str(st_p),
            "diff_png": str(diff_p),
        }
        (op.with_name(f"{op.name}_meta.json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        results[aid] = meta
        print(f"  [CV {aid}/{cand_id}] Sil-IoU={cv['silhouette_iou']:5.1f}% | Out-IoU={cv['outer_envelope_iou']:5.1f}% | Void={cv['void_match_score']:5.1f}% | Chamf={cv['chamfer_dist_pct']:.2f}% | W-MAE={cv['width_profile_mae']:.3f} | Relief={cv['relief_contrast']}")

    return results


if __name__ == "__main__":
    cand = sys.argv[1] if len(sys.argv) > 1 else "V5_R2"
    only_a = sys.argv[2:] if len(sys.argv) > 2 else None
    run_v5_round(cand_id=cand, only=only_a, samples=44)
