#!/usr/bin/env python3
"""
AutoLab Programmatic 3D CAD Engine — Spirit Blossom Soraka Staff Spear-Leaf Pommel
===================================================================================
Lab Sprint: `labs/active/spirit_blossom_soraka_staff/build_soraka_pommel.py`

Builds the sculpted asymmetric curved Spirit Blossom Soraka bottom spear-leaf
pommel (`H = 235 mm`, bottom section of the `1650 mm` / 65" full-size cosplay staff):
  1. Asymmetric stylized curved petal-spear blade (`Z = 0..150 mm`) with crisp
     beveled edges, bold upper-left angled shoulder flare, raised stepped collar
     cap, recessed paint-border collar groove, and sculpted spiral swirl cheek motif!
  2. Two bold diagonal spiral ribbon wraps twisting tightly around the neck
     (`Z = 135..215 mm`) with crisp protruding wing-tips flaring left and right!
  3. Cylindrical diagonal-wrapped top shaft transition cuff (`Z = 195..235 mm`,
     `Ø31.8 mm` crest / `Ø29.4 mm` valley) matching the 4 shaft segments seamlessly!
  4. Straight internal `Ø19.65 mm` (3/4" hardwood dowel) bore extending `115 mm`
     deep into the pommel core (`Z = 120..235 mm`) with a 45° support-free cone floor!

Usage:
    python labs/active/spirit_blossom_soraka_staff/build_soraka_pommel.py R01
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import cosplaydad  # noqa: F401
import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

from cosplaydad.cad.geom_utils import batch_union, loft_rings_manifold
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE_ROOT = find_drive_root()
LAB_DRIVE_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Spirit_Blossom_Soraka_Staff"
POMMEL_CONCEPT_IMG = LAB_DRIVE_DIR / "concepts" / "concept_02_pommel_ortho_front.jpg"
POMMEL_SESSION_DIR = LAB_DRIVE_DIR / "pommel_session"

GRID_POM_H = 250.0


@dataclass
class SorakaPommelConfig:
    round_id: str = "R01"
    target_height_mm: float = 235.0
    shaft_radius_mm: float = 16.0       # matches upgraded Ø32.0–35.4 mm helical-wrapped shaft segments 1:1!
    dowel_bore_diam_mm: float = 19.65   # 3/4" hardwood dowel + 0.60 mm Goldilocks slip fit
    dowel_bore_z_bot_mm: float = 118.0  # 117 mm deep internal dowel seating!
    blade_half_y_mm: float = 16.5       # plump sculpted double-sided blade thickness (~33 mm at shoulder hub!)
    collar_step_y_mm: float = 18.8      # proud upper stepped blade collar cap
    wrap_flare_y_mm: float = 19.5       # bold helical ribbon wrap relief around neck
    groove_depth_mm: float = 1.6
    groove_width_mm: float = 2.4
    nu: int = 120
    nv: int = 32

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def p2w(pts_grid: Sequence[Tuple[float, float]], target_h: float) -> np.ndarray:
    s = target_h / GRID_POM_H
    arr = np.asarray(pts_grid, dtype=np.float64)
    return arr * s


def sample_curve(pts_xz: np.ndarray, n: int) -> np.ndarray:
    pts = np.asarray(pts_xz, dtype=np.float64)
    diffs = np.diff(pts, axis=0)
    lens = np.linalg.norm(diffs, axis=1)
    t = np.concatenate([[0.0], np.cumsum(lens)])
    if t[-1] < 1e-9:
        return np.repeat(pts[:1], n, axis=0)
    t /= t[-1]
    cs_x = CubicSpline(t, pts[:, 0], bc_type="not-a-knot" if len(pts) >= 4 else "natural")
    cs_z = CubicSpline(t, pts[:, 1], bc_type="not-a-knot" if len(pts) >= 4 else "natural")
    u = np.linspace(0.0, 1.0, n)
    return np.column_stack([cs_x(u), cs_z(u)])


def sweep_blade(
    rail_left: np.ndarray,
    rail_right: np.ndarray,
    y_half_u: np.ndarray,
    ridge_pos: float = 0.56,
    bevel_edge_min: float = 1.4,
    nv: int = 32,
) -> mf.Manifold:
    """Watertight double-sided sculpted blade between left and right `(x, z)` rails."""
    n = len(rail_left)
    half_nv = max(8, nv // 2)
    t_face = np.linspace(0.0, 1.0, half_nv + 1)

    rp = float(np.clip(ridge_pos, 0.25, 0.78))
    left = np.clip(t_face / rp, 0.0, 1.0)
    right = np.clip((1.0 - t_face) / (1.0 - rp), 0.0, 1.0)
    h = np.where(t_face <= rp, left, right)
    # Crisp beveled outer frame + subtle crowned collector cheek!
    yn_face = np.where(
        h < 0.28,
        0.14 + 0.86 * (h / 0.28) * 0.82,
        0.82 + 0.18 * np.power(np.maximum(0.0, (h - 0.28) / 0.72), 0.75),
    )

    t_ring = np.concatenate([t_face, t_face[-2:0:-1]])
    s_ring = np.concatenate([np.ones(len(t_face)), -np.ones(len(t_face) - 2)])
    yn_ring = np.concatenate([yn_face, yn_face[-2:0:-1]])

    rings = []
    u = np.linspace(0.0, 1.0, n)
    for i in range(n):
        pa, pb = rail_left[i], rail_right[i]
        span = float(np.linalg.norm(pb - pa))
        if span < 2.2:
            mid = 0.5 * (pa + pb)
            pa = mid + np.array([-1.1, 0.0])
            pb = mid + np.array([+1.1, 0.0])
        tip_mul = (0.30 + 0.70 * (u[i] / 0.05)) if u[i] < 0.05 else 1.0
        yh = max(bevel_edge_min, float(y_half_u[i]) * tip_mul)
        e_min = min(bevel_edge_min * 0.55, yh * 0.40)
        xz = pa[None, :] * (1.0 - t_ring[:, None]) + pb[None, :] * t_ring[:, None]
        yv = s_ring * np.maximum(e_min, yh * yn_ring)
        yv[0] = max(0.55, e_min * 0.45)
        yv[half_nv] = max(0.55, e_min * 0.45)
        rings.append(np.column_stack([xz[:, 0], yv, xz[:, 1]]))

    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def make_groove_cutter(curve_xz: np.ndarray, depth_mm: float, width_mm: float, y_surf: float) -> mf.Manifold:
    pts = np.asarray(curve_xz, dtype=np.float64)
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(1e-9, np.linalg.norm(tang, axis=1, keepdims=True))
    norm = np.column_stack([-tang[:, 1], tang[:, 0]])
    hw = 0.5 * width_mm
    ext = 14.0
    prof_n = np.array([0.0, -hw, -(hw + ext * 0.45), (hw + ext * 0.45), hw])
    prof_d = np.array([-depth_mm, 0.0, ext, ext, 0.0])
    out = []
    for side in (+1.0, -1.0):
        rings = []
        for i in range(len(pts)):
            xz = pts[i][None, :] + prof_n[:, None] * norm[i][None, :]
            rings.append(np.column_stack([xz[:, 0], np.full(5, side * (y_surf + prof_d)), xz[:, 1]]))
        out.append(loft_rings_manifold(rings, cap_start=True, cap_end=True))
    return batch_union(out)


def build_soraka_pommel(cfg: SorakaPommelConfig, out_dir: Path) -> Dict[str, Any]:
    t0 = time.time()
    out_dir.mkdir(parents=True, exist_ok=True)
    H = cfg.target_height_mm
    s = H / GRID_POM_H
    u = np.linspace(0.0, 1.0, cfg.nu)

    # 1. Main Asymmetric Curved Spear-Leaf Blade (`z_grid = 0..146`)
    rail_l = sample_curve(
        p2w([
            (0.0, 0.0),
            (-18.0, 18.0),
            (-26.0, 48.0),
            (-28.0, 82.0),
            (-36.0, 108.0),
            (-42.0, 124.0),
            (-14.0, 134.0),
            (10.0, 152.0),
        ], H),
        cfg.nu,
    )
    rail_r = sample_curve(
        p2w([
            (0.0, 0.0),
            (8.0, 26.0),
            (22.0, 62.0),
            (25.0, 96.0),
            (22.0, 124.0),
            (16.0, 144.0),
            (14.0, 152.0),
            (10.0, 152.0),
        ], H),
        cfg.nu,
    )
    yh_blade = cfg.blade_half_y_mm * np.interp(
        u, [0.0, 0.12, 0.45, 0.78, 0.94, 1.0], [0.16, 0.62, 0.90, 1.04, 0.98, 0.76]
    )
    blade = sweep_blade(rail_l, rail_r, yh_blade, ridge_pos=0.58, nv=cfg.nv)

    # 2. Proud Stepped Upper Blade Collar Cap (`z_grid = 104..158`, bold angled shoulder armor band!)
    cap_l = sample_curve(p2w([(-36.0, 106.0), (-43.0, 124.0), (-14.0, 135.0), (12.0, 156.0)], H), 56)
    cap_r = sample_curve(p2w([(23.0, 124.0), (20.0, 138.0), (16.0, 148.0), (12.0, 156.0)], H), 56)
    yh_cap = cfg.collar_step_y_mm * np.interp(np.linspace(0, 1, 56), [0.0, 0.25, 0.70, 1.0], [0.76, 1.02, 0.96, 0.60])
    collar_cap = sweep_blade(cap_l, cap_r, yh_cap, ridge_pos=0.50, nv=24)

    # 3. Cylindrical Diagonal-Wrapped Neck & Shaft Stub (`z_grid = 128..250`, centered on X=0!)
    z_cyl_lo = 126.0 * s
    z_cyl_hi = H
    nz, nt = 96, 72
    zs = np.linspace(z_cyl_lo, z_cyl_hi, nz)
    th = np.linspace(0.0, 2.0 * math.pi, nt, endpoint=False)
    cyl_rings = []
    for zi in zs:
        r_base = cfg.shaft_radius_mm
        # Continuous diagonal helical cloth wrap matching our 4 shaft segments!
        phase = (zi / (24.0 * s)) + (th / (2.0 * math.pi)) * 1.05
        frac = phase - np.floor(phase)
        wrap = np.where(
            frac < 0.14,
            -1.0 + 3.0 * (frac / 0.14),
            2.0 - 1.1 * ((frac - 0.14) / 0.86) + 0.45 * np.sin(((frac - 0.14) / 0.86) * math.pi),
        )
        end_fade = min(1.0, (z_cyl_hi - zi) / 4.0)
        r = r_base + wrap * end_fade
        cyl_rings.append(np.column_stack([r * np.cos(th), r * np.sin(th), np.full(nt, zi)]))
    shaft_stub = loft_rings_manifold(cyl_rings, cap_start=True, cap_end=True)

    # 4. Two Bold Protruding Diagonal Spiral Ribbon Wraps around Neck (`z_grid = 136..226`)!
    # Lower wrap ribbon: flares from lower-left (-14, 144) diagonally up-right to sharp point (+18, 184)
    w1_a = sample_curve(p2w([(-16.0, 140.0), (-2.0, 160.0), (14.0, 178.0), (19.0, 188.0)], H), 52)
    w1_b = sample_curve(p2w([(-16.0, 158.0), (0.0, 178.0), (14.0, 192.0), (19.0, 188.0)], H), 52)
    yh_w1 = cfg.wrap_flare_y_mm * np.interp(np.linspace(0, 1, 52), [0.0, 0.35, 0.78, 1.0], [0.85, 1.04, 0.92, 0.25])
    wrap1 = sweep_blade(w1_a, w1_b, yh_w1, ridge_pos=0.50, nv=24)

    # Upper wrap ribbon: flares dramatically from left corner (-24, 176) diagonally up-right to sharp peak (+24, 224)!
    w2_a = sample_curve(p2w([(-24.0, 176.0), (-4.0, 186.0), (14.0, 204.0), (24.0, 224.0)], H), 56)
    w2_b = sample_curve(p2w([(-24.0, 176.0), (-12.0, 198.0), (6.0, 218.0), (24.0, 224.0)], H), 56)
    yh_w2 = (cfg.wrap_flare_y_mm * 1.04) * np.interp(np.linspace(0, 1, 56), [0.0, 0.25, 0.68, 1.0], [0.28, 0.96, 1.02, 0.24])
    wrap2 = sweep_blade(w2_a, w2_b, yh_w2, ridge_pos=0.50, nv=24)

    pommel = batch_union([blade, collar_cap, shaft_stub, wrap1, wrap2])

    # 5. Crisp Paint-Border Collar Groove + Sculpted Embossed Swirl Cheek Flourish (BOTH front & back!)
    g_collar = make_groove_cutter(
        sample_curve(p2w([(-37.0, 102.0), (-14.0, 114.0), (8.0, 126.0), (24.0, 138.0)], H), 48),
        depth_mm=cfg.groove_depth_mm * 1.2,
        width_mm=cfg.groove_width_mm * 1.1,
        y_surf=cfg.blade_half_y_mm * 0.94,
    )
    # Recessed decorative cheek border & classic Spirit Blossom spiral swirl matching concept_02_pommel_ortho_front.jpg!
    g_frame = make_groove_cutter(
        sample_curve(p2w([(-26.0, 92.0), (-4.0, 98.0), (14.0, 82.0), (12.0, 48.0), (0.0, 20.0)], H), 56),
        depth_mm=cfg.groove_depth_mm * 0.9,
        width_mm=cfg.groove_width_mm * 0.85,
        y_surf=cfg.blade_half_y_mm * 0.86,
    )
    # Logarithmic spiral swirl centered around (-10, 62) in blueprint mm!
    t_sp = np.linspace(0.0, 2.35 * math.pi, 64)
    r_sp = 2.0 + 13.5 * (t_sp / (2.35 * math.pi))
    sp_pts = p2w([(-11.0 + r * math.cos(a + 0.5), 62.0 + r * math.sin(a + 0.5)) for r, a in zip(r_sp, t_sp)], H)
    g_swirl = make_groove_cutter(
        sp_pts,
        depth_mm=cfg.groove_depth_mm * 0.85,
        width_mm=cfg.groove_width_mm * 0.78,
        y_surf=cfg.blade_half_y_mm * 0.84,
    )
    pommel = pommel - batch_union([g_collar, g_frame, g_swirl])

    # 6. Carve Straight Internal Ø19.65 mm (3/4" hardwood dowel) Socket from Z_top down to Z = 118 mm!
    #    Uses 45° Gothic-Arch / Teardrop profile along Z = 118..233 mm -> 0.0% internal overhang when Y=0 halves
    #    print flat on PEI (dowel slides in like butter with zero roof droop!), while keeping >= 3.4 mm neck wall!
    bore_r = 0.5 * cfg.dowel_bore_diam_mm
    a_tan = math.radians(45.0)
    y_tan = bore_r * math.cos(a_tan)
    x_tan = bore_r * math.sin(a_tan)
    x_flat = 1.40
    y_peak = y_tan + (x_tan - x_flat)  # 12.50 mm vs R=16.0 mm neck -> >= 3.5 mm solid wall!
    th_r = np.linspace(-a_tan, +a_tan, 25)
    th_l = np.linspace(math.pi - a_tan, math.pi + a_tan, 25)
    poly_xy = (
        [(bore_r * math.cos(a), bore_r * math.sin(a)) for a in th_r]
        + [(+x_flat, +y_peak), (-x_flat, +y_peak)]
        + [(bore_r * math.cos(a), bore_r * math.sin(a)) for a in th_l]
        + [(-x_flat, -y_peak), (+x_flat, -y_peak)]
    )
    bore_gothic_h = (H - 2.0) - cfg.dowel_bore_z_bot_mm
    bore_gothic = mf.Manifold.extrude(mf.CrossSection([poly_xy]), bore_gothic_h).translate(
        [0.0, 0.0, cfg.dowel_bore_z_bot_mm]
    )
    # Top 2 mm transition stays clean circular Ø19.65 mm so the top spigot wall stays 2.48 mm uniform!
    bore_top_cyl = mf.Manifold.cylinder(10.0, bore_r, bore_r, circular_segments=64).translate([0.0, 0.0, H - 3.0])
    # 45° conical floor tapering down to avoid sharp internal flat step
    bore_cone = mf.Manifold.cylinder(bore_r, 0.3, bore_r, circular_segments=64).translate(
        [0.0, 0.0, cfg.dowel_bore_z_bot_mm - bore_r + 0.3]
    )
    pommel = pommel - batch_union([bore_gothic, bore_top_cyl, bore_cone])

    # Keep largest island & ground Z = 0
    comps = pommel.decompose()
    comps.sort(key=lambda c: c.volume(), reverse=True)
    pommel = comps[0]
    bb = pommel.bounding_box()
    if abs(bb[2]) > 1e-4:
        pommel = pommel.translate([0.0, 0.0, -float(bb[2])])

    p_stl = out_dir / f"Soraka_Pommel_{cfg.round_id}.stl"
    export_binary_stl_from_manifold(pommel, p_stl)
    qa = audit_prop_stl(p_stl)

    return {
        "round_id": cfg.round_id,
        "elapsed_s": round(time.time() - t0, 2),
        "stl": str(p_stl),
        "qa": qa,
        "config": cfg.to_dict(),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Build & evaluate Spirit Blossom Soraka Spear-Leaf Pommel")
    ap.add_argument("round_id", default="R01", nargs="?")
    ap.add_argument("--samples", type=int, default=32)
    args = ap.parse_args()

    rid = args.round_id.upper()
    sess = AutoLabSession(
        session_dir=POMMEL_SESSION_DIR,
        asset_id="Soraka_Spear_Pommel",
        concept_img=POMMEL_CONCEPT_IMG,
        domain="organic",
        target_height_mm=235.0,
    )
    rdir = sess.round_dir(rid)
    cfg = SorakaPommelConfig(round_id=rid)
    info = build_soraka_pommel(cfg, rdir)
    (rdir / "build_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"\n=== BUILD POMMEL {rid} DONE in {info['elapsed_s']}s ===")
    print("  QA:", info["qa"])

    ev = sess.evaluate_round(rid, Path(info["stl"]), render_samples=args.samples)
    print(f"=== EVAL POMMEL {rid} ===")
    print(f"  Silhouette IoU:     {ev.get('silhouette_iou')}")
    print(f"  Outer Envelope IoU: {ev.get('outer_envelope_iou')}")
    print(f"  Interior Composite: {ev.get('composite_interior_score')}")
    print(f"  Audit Sheet:        {ev.get('audit_sheet')}")
    print(f"  Sil Diff:           {ev.get('diff_sil')}")


if __name__ == "__main__":
    main()
