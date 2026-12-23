#!/usr/bin/env python3
"""
AutoLab V8 Champion Production Builder — Gothic Cathedral Reliquary Dagger
==========================================================================
Self-contained, zero-Tripo canonical recipe promoted from AutoLab V8 (`V8_R6` Champion:
`8.3 Flash / 8.0 Senior Pro` Blind Championship Winner, `95.70%` Sil-IoU, `56.47` Interior CV,
`0/0/0/1` closed 2-manifold, `~591k` tris, `173.6 x 44.2 x 460.4 mm`).

Imports strictly from the permanent `cosplaydad` SDK (zero imports from `labs/`):
  1. Builds the structural true-3D Gothic dagger chassis in `manifold3d` (continuous distal
     diamond blade taper, twin bell towers with carved 3D side-wall lancet doorways, central
     shrine, sweeping flying-buttress quillon arms, 2-tier octagonal grip, and trefoil pommel).
  2. Extracts calibrated sculpted relief from the 2D concept via Tool #1 (`image_relief`).
  3. Projects relief onto the 3D chassis via Tool #3 (`hybrid_relief_fusion`) using regional
     adaptive micro-remeshing, linear-knee thickness limiting, SIGGRAPH bilateral normal
     filtering, and concave boolean junction weld fillets.

Usage:
  python models/weapons/build_gothic_reliquary_dagger_v8.py
  python models/weapons/build_gothic_reliquary_dagger_v8.py --concept path/to/concept.jpg --out dagger.stl --render-audit
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.libs import dagger_geometry as dg
from cosplaydad.cad.parts import (
    ReliefExtractionConfig,
    ReliefProjectionConfig,
    extract_sculpted_relief,
    project_relief_onto_chassis_stl,
    render_ortho_clay_0deg,
)
from cosplaydad.cad.render import render_weapon_batch
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import compare_interior_relief, compare_stl_to_concept

TOTAL_HEIGHT_MM = 460.0
BAND_NAMES = [
    "B1_Pommel_0_20%",
    "B2_Grip_20_40%",
    "B3_Guard_40_60%",
    "B4_MidBlade_60_80%",
    "B5_Tip_80_100%",
]

# Pixel-measured architectural curves (H = 460.0 mm)
_ARM_X = np.array([21.0, 28.0, 34.0, 40.0, 46.0, 52.0, 58.0, 64.0, 69.0], dtype=np.float64)
_ARM_Z_BOT = np.array([186.6, 188.1, 190.0, 192.4, 195.2, 198.2, 202.3, 207.3, 212.0], dtype=np.float64)
_ARM_Z_TOP = np.array([210.8, 211.3, 213.4, 216.1, 219.3, 223.7, 228.8, 236.1, 243.8], dtype=np.float64)
_ARM_BOT_CS = CubicSpline(_ARM_X, _ARM_Z_BOT, bc_type="natural")
_ARM_TOP_CS = CubicSpline(_ARM_X, _ARM_Z_TOP, bc_type="natural")

_BLADE_STATIONS = np.array(
    [
        [216.0, 21.8],
        [221.0, 21.2],
        [225.5, 19.0],
        [230.0, 18.8],
        [234.6, 20.1],
        [239.2, 22.5],
        [244.5, 26.8],
        [248.4, 26.7],
        [253.0, 24.5],
        [257.6, 23.0],
        [262.2, 22.0],
        [266.8, 21.4],
        [276.0, 21.0],
        [285.2, 20.8],
        [303.6, 20.2],
        [322.0, 19.8],
        [340.4, 19.3],
        [358.8, 19.0],
        [377.2, 18.2],
        [395.6, 16.8],
        [404.8, 15.7],
        [414.0, 14.2],
        [423.2, 12.4],
        [432.4, 10.1],
        [441.6, 7.6],
        [450.8, 4.3],
        [458.8, 0.85],
    ],
    dtype=np.float64,
)


def _blade_half_width(z: float) -> float:
    return float(np.interp(z, _BLADE_STATIONS[:, 0], _BLADE_STATIONS[:, 1]))


def _blade_half_thick_distal(z: float) -> float:
    """Continuous sleek distal diamond taper from sturdy ricasso (7.4 mm) to razor needle tip (1.05 mm)."""
    u = float(np.clip((z - 216.0) / (458.8 - 216.0), 0.0, 1.0))
    return float(max(1.05, 7.45 * ((1.0 - 0.88 * u) ** 1.15)))


def _make_pointed_arch_poly_2d(
    hw: float, h_straight: float, h_total: float, n_arc: int = 8
) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = [(-hw, 0.0), (hw, 0.0), (hw, h_straight)]
    h_arch = max(0.5, h_total - h_straight)
    for i in range(1, n_arc + 1):
        t = i / float(n_arc)
        pts.append((float(hw * (1.0 - t**1.38)), float(h_straight + h_arch * math.sin(t * 0.5 * math.pi))))
    for i in range(1, n_arc + 1):
        t = i / float(n_arc)
        pts.append((float(-hw * (t**1.38)), float(h_straight + h_arch * math.cos(t * 0.5 * math.pi))))
    return pts


def _make_beveled_bar_xz(
    x0: float, z0: float, x1: float, z1: float, half_w: float, half_y: float, n: int = 8
) -> mf.Manifold:
    ts = np.linspace(0.0, 1.0, n)
    pts = np.column_stack([x0 + (x1 - x0) * ts, np.zeros(n), z0 + (z1 - z0) * ts])
    return dg.sweep_3d_sculpted_arm(pts, half_w, half_y, profile="gothic_keel")


def _build_trefoil_pommel() -> mf.Manifold:
    parts: List[mf.Manifold] = []
    # Hanging trefoil cross finial
    zc, arm_up, arm_dn, arm_s, bar_hw, hy, tr = 16.5, 18.5, 13.2, 11.0, 2.15, 3.1, 2.45
    parts.append(_make_beveled_bar_xz(0.0, zc - arm_dn, 0.0, zc + arm_up, bar_hw, hy))
    parts.append(_make_beveled_bar_xz(-arm_s, zc, arm_s, zc, bar_hw * 0.94, hy * 0.96))
    parts.append(
        dg.revolve_profile_rz(
            [(0.0, -hy * 1.12), (bar_hw * 1.15, -hy * 0.72), (bar_hw * 1.35, 0.0), (bar_hw * 1.15, hy * 0.72), (0.0, hy * 1.12)],
            segs=8,
        )
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, 0.0, zc])
    )
    for tx, tz, dx, dz in [(0.0, zc - arm_dn, 0.0, -1.0), (-arm_s, zc, -1.0, 0.0), (arm_s, zc, 1.0, 0.0)]:
        nx, nz = -dz, dx
        parts.append(
            mf.Manifold.cube(
                [bar_hw * 2.55 if abs(dz) > 0.5 else bar_hw * 0.9, hy * 1.85, bar_hw * 0.9 if abs(dz) > 0.5 else bar_hw * 2.55],
                center=True,
            ).translate([tx - dx * tr * 0.55, 0.0, tz - dz * tr * 0.55])
        )
        for lx, lz, lr in [
            (tx + dx * tr * 0.65, tz + dz * tr * 0.65, tr * 0.92),
            (tx + nx * tr * 0.85, tz + nz * tr * 0.85, tr * 0.80),
            (tx - nx * tr * 0.85, tz - nz * tr * 0.85, tr * 0.80),
        ]:
            parts.append(
                mf.Manifold.sphere(lr, circular_segments=20)
                .scale([1.0, (hy * 0.95) / max(lr, 0.5), 1.0])
                .translate([lx, 0.0, lz])
            )

    c225 = math.cos(math.radians(22.5))
    profile_rz = [
        (0.0, 34.0), (4.3, 34.5), (5.4, 36.8), (4.3, 39.2), (4.8, 41.0),
        (7.5, 47.0), (11.0, 55.0), (14.6, 62.5), (18.6, 64.5), (19.5, 68.5),
        (19.6, 84.5), (20.6, 87.5), (21.4, 91.2), (20.6, 93.8), (18.4, 96.2),
        (17.1, 99.5), (16.2, 104.0), (0.0, 104.0),
    ]
    parts.append(
        dg.revolve_profile_rz([(r / c225, z) for r, z in profile_rz], segs=8, scale_x=1.0, scale_y=0.82).rotate([0.0, 0.0, 22.5])
    )
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        rr = 19.8 / c225
        parts.append(
            dg.revolve_profile_rz([(0.0, 60.2), (1.1, 63.0), (1.75, 67.5), (1.55, 85.5), (0.0, 87.0)], segs=6)
            .translate([rr * math.cos(ang) * 0.94, rr * 0.82 * math.sin(ang) * 0.94, 0.0])
        )
    return dg.batch_union(parts)


def _build_octagonal_grip() -> mf.Manifold:
    c225 = math.cos(math.radians(22.5))
    profile_rz = [
        (0.0, 99.0), (16.6, 100.5), (16.4, 103.5), (15.2, 105.5), (15.2, 133.5),
        (16.2, 135.5), (16.4, 138.0), (15.4, 140.5), (15.2, 165.0), (17.8, 167.5),
        (18.2, 171.5), (17.6, 175.0), (19.2, 178.5), (20.6, 182.0), (20.6, 187.0), (0.0, 187.0),
    ]
    return dg.revolve_profile_rz([(r / c225, z) for r, z in profile_rz], segs=8, scale_x=1.0, scale_y=0.82).rotate([0.0, 0.0, 22.5])


def _build_central_shrine() -> mf.Manifold:
    shield_poly = [(0.0, 176.0), (19.2, 194.0), (19.2, 222.0), (14.5, 226.5), (-14.5, 226.5), (-19.2, 222.0), (-19.2, 194.0)]
    parts: List[mf.Manifold] = [
        mf.Manifold.extrude(mf.CrossSection([shield_poly]), 20.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 10.2, 0.0])
    ]
    for sx in (-1.0, 1.0):
        xc = sx * 21.2
        parts.append(mf.Manifold.cube([6.6, 22.4, 30.0], center=True).translate([xc, 0.0, 201.5]))
        parts.append(
            mf.Manifold.extrude(mf.CrossSection([[(xc - 3.3, 187.5), (xc + 3.3, 187.5), (xc - sx * 1.2, 180.5)]]), 19.6)
            .rotate([90.0, 0.0, 0.0])
            .translate([0.0, 9.8, 0.0])
        )
        parts.append(mf.Manifold.cube([9.2, 24.4, 3.6], center=True).translate([sx * 21.0, 0.0, 216.6]))
        parts.append(
            dg.revolve_profile_rz([(0.0, 218.2), (6.5, 218.2), (4.2, 221.6), (1.4, 224.2), (0.0, 224.6)], segs=4)
            .rotate([0.0, 0.0, 45.0])
            .scale([1.0, 2.4, 1.0])
            .translate([sx * 20.6, 0.0, 0.0])
        )
    return dg.batch_union(parts).scale([1.0, 1.12, 1.0])


def _build_curved_quillon_arms() -> mf.Manifold:
    xs = np.linspace(21.0, 69.5, 34)
    z_bot = _ARM_BOT_CS(xs)
    z_top = _ARM_TOP_CS(xs)
    web_poly = [(float(x), float(zb + 1.4)) for x, zb in zip(xs, z_bot)] + [
        (float(x), float(zt - 1.4)) for x, zt in zip(xs[::-1], z_top[::-1])
    ]
    web = mf.Manifold.extrude(mf.CrossSection([web_poly]), 9.4).rotate([90.0, 0.0, 0.0]).translate([0.0, 4.7, 0.0])
    rail_bot = dg.sweep_3d_sculpted_arm(np.column_stack([xs, np.zeros_like(xs), z_bot + 1.5]), 1.85, 6.8, profile="gothic_keel")
    rail_top = dg.sweep_3d_sculpted_arm(np.column_stack([xs, np.zeros_like(xs), z_top - 1.5]), 1.85, 6.8, profile="gothic_keel")
    m_bot = dg.sweep_3d_sculpted_arm(np.column_stack([xs, np.zeros_like(xs), z_bot + 3.4]), 0.95, 5.7, profile="gothic_keel")
    m_top = dg.sweep_3d_sculpted_arm(np.column_stack([xs, np.zeros_like(xs), z_top - 3.4]), 0.95, 5.7, profile="gothic_keel")
    wing_r = dg.batch_union([web, rail_bot, rail_top, m_bot, m_top])
    return dg.batch_union([wing_r, dg.mirror_x(wing_r)]).scale([1.0, 1.12, 1.0])


def _build_twin_bell_towers() -> mf.Manifold:
    xc = 77.2
    corbel = (
        dg.revolve_profile_rz([(0.0, 209.2), (2.4, 211.0), (5.8, 213.8), (8.2, 215.6), (11.2, 217.0), (0.0, 217.0)], segs=4)
        .rotate([0.0, 0.0, 45.0])
        .scale([1.08, 1.18, 1.0])
        .translate([xc, 0.0, 0.0])
    )
    balc = mf.Manifold.cube([19.2, 21.4, 3.8], center=True).translate([xc, 0.0, 218.6])
    balc_s = mf.Manifold.cube([17.6, 19.6, 2.0], center=True).translate([xc, 0.0, 221.0])
    body = mf.Manifold.cube([16.8, 19.0, 28.0], center=True).translate([xc, 0.0, 234.5])
    # True 3D recessed outer side-wall lancet doorway for 90-degree edge realism
    l_side = [(u, 221.2 + v) for u, v in _make_pointed_arch_poly_2d(hw=4.8, h_straight=17.0, h_total=24.2, n_arc=8)]
    cut_side = (
        dg.make_beveled_xz_cutter(l_side, half_depth_y=3.8, bevel_out=0.5, bevel_y=0.9)
        .rotate([0.0, 0.0, -90.0])
        .translate([xc + 8.6, 0.0, 0.0])
    )
    body_c = dg.batch_diff(body, [cut_side])
    gable = mf.Manifold.extrude(mf.CrossSection([[(xc - 8.6, 247.0), (xc + 8.6, 247.0), (xc, 260.0)]]), 19.0).rotate([90.0, 0.0, 0.0]).translate([0.0, 9.5, 0.0])
    t_parts = [corbel, balc, balc_s, body_c, gable]
    for dx in (-7.6, 7.6):
        for dy in (-8.5, 8.5):
            t_parts.append(
                dg.revolve_profile_rz([(0.0, 244.0), (1.75, 244.0), (1.80, 253.5), (1.15, 257.5), (0.35, 262.8), (0.0, 263.6)], segs=4)
                .rotate([0.0, 0.0, 45.0])
                .translate([xc + dx, dy, 0.0])
            )
    t_parts.append(dg.revolve_profile_rz([(0.0, 250.0), (5.8, 251.0), (4.7, 258.0), (2.7, 268.0), (1.1, 277.2), (0.0, 278.0)], segs=8).translate([xc, 0.0, 0.0]))
    t_parts.append(mf.Manifold.cylinder(6.6, 0.95, 0.70, circular_segments=12).translate([xc, 0.0, 276.4]))
    t_parts.append(mf.Manifold.cylinder(5.4, 0.78, 0.78, circular_segments=12).rotate([0.0, 90.0, 0.0]).translate([xc - 2.7, 0.0, 279.8]))
    t_parts.append(mf.Manifold.sphere(1.25, circular_segments=14).translate([xc, 0.0, 279.8]))
    tr = dg.batch_union(t_parts)
    return dg.batch_union([tr, dg.mirror_x(tr)])


def _build_distal_taper_blade() -> mf.Manifold:
    z_base = 216.0
    length = 458.8 - z_base
    edge_ht = 0.62

    def _prof(u: float) -> Tuple[float, float, float, float, float, float]:
        z = z_base + u * length
        hw = max(0.85, _blade_half_width(z) - 0.30 * edge_ht)
        ht = _blade_half_thick_distal(z)
        return (-hw, hw, 0.0, ht, 0.0, 0.0)

    return dg.build_sculpted_blade(
        z_base=z_base,
        length=length,
        profile_fn=_prof,
        section_kind="hex_fuller",
        n_steps=140,
        edge_half_t=edge_ht,
        name="gothic_distal_blade",
    )


def build_true3d_gothic_dagger_chassis() -> mf.Manifold:
    """Build the watertight structural 3D Gothic Reliquary Dagger macro chassis (zero hand-coded micro-tracery)."""
    m = dg.batch_union(
        [
            _build_trefoil_pommel(),
            _build_octagonal_grip(),
            _build_central_shrine(),
            _build_curved_quillon_arms(),
            _build_twin_bell_towers(),
            _build_distal_taper_blade(),
        ]
    )
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def default_concept_path() -> Path:
    return find_drive_root() / "06_Parametric_Suites/19_AutoLab_V8_2D_To_3D_Tools/00_Concept/Gothic_Reliquary_Dagger_Concept.jpg"


def default_output_stl() -> Path:
    return find_drive_root() / "06_Parametric_Suites/19_AutoLab_V8_2D_To_3D_Tools/03_Champion_Deliverables/Gothic_Reliquary_Dagger_V8_Champion.stl"


def build_gothic_reliquary_dagger_v8(
    concept_img: Optional[Path] = None,
    out_stl: Optional[Path] = None,
    *,
    render_audit: bool = False,
    samples: int = 36,
) -> Dict[str, Any]:
    """
    Build the AutoLab V8 Champion Gothic Cathedral Reliquary Dagger (`V8_R6` recipe)
    from a 2D concept image + structural true-3D chassis via graduated `cosplaydad.cad.parts`.
    """
    t0 = time.time()
    concept_p = Path(concept_img) if concept_img else default_concept_path()
    stl_p = Path(out_stl) if out_stl else default_output_stl()
    stl_p.parent.mkdir(parents=True, exist_ok=True)
    if not concept_p.is_file():
        raise FileNotFoundError(f"Concept image not found: {concept_p}")

    # 1. Extract calibrated multi-cue 2D-to-3D relief (Tool #1)
    relief = extract_sculpted_relief(
        concept_p,
        cfg=ReliefExtractionConfig(
            target_height_mm=TOTAL_HEIGHT_MM,
            max_grid_h=1280,
            use_neural_depth=True,
            standalone_depth_mm=7.2,
            chassis_relief_mm=7.4,
            w_ch_poisson=0.22,
            w_ch_mid=0.42,
            w_ch_fine=0.36,
            edge_taper_mm=1.10,
            rolling_guidance_iters=3,
            rolling_sigma_s_px=2.5,
            rolling_sigma_r=0.048,
            nyquist_aa_mm=0.22,
            cavity_contrast_gamma=1.24,
            shock_iters=2,
            shock_dt=0.25,
            shock_eps=0.042,
            shock_edge_pct_lo=68.0,
            shock_edge_pct_hi=88.0,
            flat_polish_strength=0.16,
        ),
    )

    # 2. Build structural 3D chassis & fuse sculpted relief (Tool #3)
    chassis_m = build_true3d_gothic_dagger_chassis()
    with tempfile.TemporaryDirectory() as td:
        tmp_chassis = Path(td) / "gothic_dagger_chassis.stl"
        export_binary_stl_from_manifold(chassis_m, tmp_chassis, keep_largest_island=True, max_tris=60_000)
        proj_res = project_relief_onto_chassis_stl(
            chassis_stl=tmp_chassis,
            relief_data=relief,
            out_stl=stl_p,
            cfg=ReliefProjectionConfig(
                target_edge_mm=0.90,
                remesh_iters=3,
                hero_remesh_edge_mm=0.35,
                hero_remesh_cond="(abs(fny) > 0.24) || (z0 >= 58 && z0 <= 176)",
                hero_remesh_iters=3,
                feature_deg=26.0,
                relief_gain=1.46,
                front_normal_lo=0.22,
                front_normal_hi=0.60,
                min_core_half_y_mm=0.78,
                min_thick_retain_frac=0.32,
                max_relief_to_thick_ratio=0.92,
                edge_protect_mm=1.25,
                blade_bevel_protect={"z_min": 224.0, "z_max": 456.0, "bevel_width_mm": 4.5},
                protect_z_bands=[(84.0, 93.0), (129.0, 136.0), (171.0, 179.0)],
                collar_min_weight=0.52,
                zone_overrides=[
                    {"z_min": 42.0, "z_max": 86.0, "x_abs_max": 24.0, "gain": 1.44, "radial_wrap": False},
                    {"z_min": 86.0, "z_max": 175.0, "x_abs_max": 22.0, "gain": 1.06, "radial_wrap": True},
                    {"z_min": 175.0, "z_max": 226.0, "x_abs_max": 28.0, "gain": 1.56, "radial_wrap": False},
                    {"z_min": 195.0, "z_max": 285.0, "x_abs_max": 95.0, "gain": 1.48, "radial_wrap": False},
                ],
                bilateral_normal_iters=3,
                bilateral_vertex_iters=5,
                bilateral_sigma_s_mm=1.00,
                bilateral_sigma_n=0.22,
                fillet_smooth_iters=0,
                junction_crease_fillet_iters=2,
                max_tris=680_000,
            ),
        )

    out: Dict[str, Any] = {
        "stl": str(stl_p),
        "concept": str(concept_p),
        "relief_meta": relief["meta"],
        "build_qa": proj_res,
        "elapsed_s": round(time.time() - t0, 2),
    }

    if render_audit:
        stem = stl_p.stem
        out_dir = stl_p.parent
        audit_img = out_dir / f"{stem}_Audit3Panel.png"
        edge_img = out_dir / f"{stem}_EdgeClay90.png"
        ortho_img = out_dir / f"{stem}_OrthoClay0.png"
        with acquire_blender_gpu_lock():
            render_weapon_batch(
                [
                    {"stl": stl_p, "out": audit_img, "preset": "weapon_audit", "width": 1800, "height": 900, "samples": samples},
                    {"stl": stl_p, "out": edge_img, "preset": "weapon_clay", "width": 600, "height": 1000, "samples": max(24, samples - 8), "azim_deg": 90.0, "elev_deg": 0.0},
                ],
                samples=samples,
            )
        render_ortho_clay_0deg(stl_p, ortho_img, width=750, height=1000, samples=samples, bg_white=True)
        out["sil_metrics"] = compare_stl_to_concept(
            stl_path=stl_p,
            concept_img_path=concept_p,
            flip_v=False,
            clay_render_path=audit_img,
            out_diff_img=out_dir / f"{stem}_SilDiff.jpg",
            title=f"{stem} — Silhouette CV",
            view_axis="Y",
            allow_mirror_x=False,
        )
        out["int_metrics"] = compare_interior_relief(
            clay_front_img=ortho_img,
            concept_img_path=concept_p,
            out_diagnostic_img=out_dir / f"{stem}_InteriorDiff.jpg",
            title=f"{stem} — Interior Relief CV",
            band_names=BAND_NAMES,
        )
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the AutoLab V8 Gothic Cathedral Reliquary Dagger STL.")
    ap.add_argument("--concept", type=Path, default=None, help="Path to 2D concept image (defaults to Drive suite).")
    ap.add_argument("--out", type=Path, default=None, help="Output STL path (defaults to Drive 03_Champion_Deliverables/).")
    ap.add_argument("--render-audit", action="store_true", help="Render studio Cycles audit + run Silhouette & Interior CV.")
    ap.add_argument("--samples", type=int, default=36, help="Cycles render samples when --render-audit is enabled.")
    args = ap.parse_args()

    res = build_gothic_reliquary_dagger_v8(
        concept_img=args.concept,
        out_stl=args.out,
        render_audit=args.render_audit,
        samples=args.samples,
    )
    qa = res["build_qa"]["qa"]
    print(
        f"[Gothic Reliquary Dagger V8] Built in {res['elapsed_s']}s -> {res['stl']}\n"
        f"  QA={qa['qa_pass']} tris={qa['triangles']:,} "
        f"topo={qa['open_edges']}/{qa['nonmanifold_edges']}/{qa['degenerate_tris']}/{qa['islands']} "
        f"dims={qa['dims_mm']} mm"
    )
    if "int_metrics" in res:
        print(
            f"  Sil-IoU={res['sil_metrics']['silhouette_iou']:.2f}% | "
            f"Interior={res['int_metrics']['composite_interior_score']:.2f}/100"
        )
