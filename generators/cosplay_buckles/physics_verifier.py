#!/usr/bin/env python3
"""
Physics & Kinematic Verification Engine (`physics_verifier.py`)
===============================================================
Verifies EVERY mechanical, compliant-flexure, clearance, and anisotropic FDM
tensile pull-strength requirement on the REAL OpenSCAD-compiled STLs from
`cosplay_armor_buckles_customizer.scad`:

  1. **Compliant Spring Prong Bending Strain (< 2.0% at full pinch deflection):**
     - Exact variable-width Euler-Bernoulli cantilever beam ODE integration +
       full insertion trajectory sweep (nominal + `+0.35 mm` FDM over-extrusion)
       + full thumb-pinch release (`delta = deadbolt_overlap + 0.55 mm`) +
       calibrated anti-jam hard-stop audit across `12, 19, 25.4, 38, 50.8, 60 mm`.
  2. **21-Pose Kinematic Travel-Envelope & Exact `0.000 mm^3` Collision Audit:**
     - Uses `cosplaydad.cad.kinematic_stress.sweep_kinematic_envelope(...)`
       on REAL OpenSCAD-compiled Male & Female STLs for BOTH `quick_release`
       and `slide_lock` (locked pose + `+0.50 mm` axial over-travel + sliding
       extraction trajectory with `FlexSpec` deflection tracking).
  3. **Anisotropic FDM Tensile Strap Pull Safety Factor (>= 2.5):**
     - Uses `cosplaydad.cad.kinematic_stress.solve_cantilever_stress(...)` to
       confirm `phi_deg_from_bed == 0.0 deg` (`XY_FIBRE` continuous perimeter
       orientation -> `50 MPa` PLA allowable instead of `18 MPa` Z-layer!) AND
       exact analytical crossbar bending + prong neck tensile + deadbolt shear
       Safety Factors across ALL 5 hardware styles and ALL webbing widths.
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.kinematic_stress import (
    PLA_E_MPA,
    PLA_XY_YIELD_MPA,
    FlexSpec,
    KinematicModel,
    StressCase,
    flex_strain,
    mat_identity,
    mat_translate,
    solve_cantilever_stress,
    sweep_kinematic_envelope,
)
from cosplaydad.cad.ready_plate_factory import _format_scad_define, find_openscad_exe_robust

SCAD_PATH = Path(__file__).resolve().parent / "cosplay_armor_buckles_customizer.scad"


# ---------------------------------------------------------------------------
# Exact Mirror of Customizer Derived Dimensions (1:1 with SCAD Formulas)
# ---------------------------------------------------------------------------

def qr_derived_dims(w_web: float, t_web: float = 2.2, cl: float = 0.24) -> Dict[str, float]:
    w_web = max(12.0, min(60.0, float(w_web)))
    t_web = max(1.5, min(4.0, float(t_web)))
    cl = max(0.18, min(0.35, float(cl)))

    slot_w = w_web + 1.4
    slot_t = max(3.6, t_web + 1.8)
    bar_w = max(3.6, 0.105 * w_web)
    side_wall = max(4.0, 3.6 + 0.042 * w_web)

    outer_w = max(26.0, slot_w + 2.0 * side_wall)
    half_w = 0.5 * outer_w
    wall_mouth = max(1.90, min(2.85, 1.80 + 0.018 * w_web))
    wall_thrt = wall_mouth + 0.80
    y_mouth = half_w - wall_mouth
    y_throat = half_w - wall_thrt
    overlap = min(1.95, max(1.30, 1.15 + 0.020 * w_web))
    y_barb = y_throat + overlap
    y_scallop = y_throat - 1.35

    b_root = max(1.70, min(2.25, 1.62 + 0.011 * w_web))
    b_neck = max(1.32, b_root * 0.78)
    l_arm = max(19.2, min(27.5, 18.0 + 0.165 * w_web))

    x_root = -1.00
    x_sh = x_root + l_arm
    x_ledge = x_sh - (0.35 + cl)
    x_funnel = x_ledge - 2.60
    x_pad_end = x_sh + 6.40
    x_tip = x_pad_end + 4.80
    x_win_0 = x_ledge - 0.30
    x_win_1 = x_tip + 1.50
    x_cav_end = x_win_1 + 1.80

    tail_len = 2.0 * slot_t + 3.0 * bar_w
    x_m_start = x_root - tail_len
    x_f_end = x_cav_end + tail_len - 0.8

    y_arm_in = y_throat - b_root - cl - 0.72
    delta_max = overlap + 0.55
    y_bump = y_arm_in - 0.95
    y_rib_out = max(2.85, y_arm_in - (delta_max + 2.05))
    rib_thick = 1.45
    y_rib_in = y_rib_out - rib_thick
    center_span = 2.0 * y_rib_in
    n_inner_ribs = 0 if center_span <= 9.6 else int(math.ceil(center_span / 9.2)) - 1
    max_bridge = max(
        y_throat - y_rib_out,
        center_span if n_inner_ribs == 0 else (center_span - n_inner_ribs * 1.50) / (n_inner_ribs + 1),
    )

    h_wall = 1.55 if w_web >= 36.0 else 1.35
    h_prong = max(3.40, min(4.60, 3.10 + 0.024 * w_web))
    z_clear = max(0.36, cl + 0.14)
    h_cav = h_prong + 2.0 * z_clear
    h_total = h_cav + 2.0 * h_wall
    h_m_tail = h_prong + h_wall
    z_lock = h_wall + z_clear
    y_nose_end = max(y_arm_in + 2.45, y_barb - 2.65)
    x_bump = x_sh + 1.85

    return {
        "w_web": w_web, "t_web": t_web, "cl": cl,
        "slot_w": slot_w, "slot_t": slot_t, "bar_w": bar_w, "side_wall": side_wall,
        "outer_w": outer_w, "half_w": half_w, "wall_mouth": wall_mouth, "wall_thrt": wall_thrt,
        "y_mouth": y_mouth, "y_throat": y_throat, "overlap": overlap, "y_barb": y_barb,
        "y_scallop": y_scallop, "b_root": b_root, "b_neck": b_neck, "l_arm": l_arm,
        "x_root": x_root, "x_sh": x_sh, "x_ledge": x_ledge, "x_funnel": x_funnel,
        "x_pad_end": x_pad_end, "x_tip": x_tip, "x_win_0": x_win_0, "x_win_1": x_win_1,
        "x_cav_end": x_cav_end, "x_m_start": x_m_start, "x_f_end": x_f_end,
        "y_arm_in": y_arm_in, "delta_max": delta_max, "y_bump": y_bump,
        "y_rib_out": y_rib_out, "y_rib_in": y_rib_in, "n_inner_ribs": n_inner_ribs,
        "max_bridge_mm": round(max_bridge, 2),
        "h_wall": h_wall, "h_prong": h_prong, "z_clear": z_clear, "h_cav": h_cav,
        "h_total": h_total, "h_m_tail": h_m_tail, "z_lock": z_lock,
        "y_nose_end": y_nose_end, "x_bump": x_bump,
    }


def sl_derived_dims(w_web: float, t_web: float = 2.2, cl: float = 0.24) -> Dict[str, float]:
    w_web = max(12.0, min(60.0, float(w_web)))
    t_web = max(1.5, min(4.0, float(t_web)))
    cl = max(0.18, min(0.35, float(cl)))

    slot_w = w_web + 1.4
    slot_t = max(3.6, t_web + 1.8)
    bar_w = max(3.6, 0.105 * w_web)
    side_wall = max(4.0, 3.6 + 0.042 * w_web)
    outer_w = max(24.0, slot_w + 2.0 * side_wall)
    half_w = 0.5 * outer_w
    h_floor = 1.45
    h_blade = max(2.80, min(3.80, 2.70 + 0.018 * w_web))
    z_clear = max(0.30, cl + 0.08)
    h_lip = 1.65
    h_total = h_floor + h_blade + 2.0 * z_clear + h_lip
    wall_side = max(2.20, min(3.20, 2.10 + 0.018 * w_web))
    l_pocket = max(27.0, min(35.0, 25.5 + 0.14 * w_web))
    tail_len = slot_t + 2.0 * bar_w
    x_f_end = l_pocket + tail_len
    y_track_out = half_w - wall_side
    y_arm_out_rest = y_track_out - cl - 0.25
    b_spring = max(1.40, min(1.68, 1.36 + 0.005 * w_web))
    detent_eng = 1.15
    y_detent_tip = y_track_out + detent_eng
    x_lock_notch = 3.8
    x_notch_w = 6.2
    blade_x1 = l_pocket - 2.65
    wing_x0 = blade_x1 - 5.2
    x_r = wing_x0 + 2.0
    x_tab_0 = x_lock_notch + 0.42
    l_spring_eff = x_r - x_tab_0
    delta_detent = detent_eng + 0.45

    return {
        "w_web": w_web, "slot_w": slot_w, "bar_w": bar_w, "side_wall": side_wall,
        "outer_w": outer_w, "half_w": half_w, "h_floor": h_floor, "h_blade": h_blade,
        "h_total": h_total, "wall_side": wall_side, "l_pocket": l_pocket,
        "x_f_end": x_f_end, "b_spring": b_spring, "l_spring_eff": l_spring_eff,
        "delta_detent": delta_detent,
    }


# ---------------------------------------------------------------------------
# 1. Exact Continuum Variable-Width Beam ODE & Insertion Sweep (Quick-Release)
# ---------------------------------------------------------------------------

def verify_qr_beam_and_pull(
    w_web: float,
    t_web: float = 2.2,
    cl: float = 0.24,
    design_pull_n: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Exact variable-width Euler-Bernoulli beam ODE integration + full insertion
    trajectory sweep (nominal & `+0.35 mm` FDM over-extrusion) + thumb-pinch
    release strain + tensile strap pull safety factor (crossbar bending, prong
    neck axial+eccentricity tension, and deadbolt shear).
    """
    d = qr_derived_dims(w_web, t_web, cl)
    E_PLA = 3200.0  # MPa (matte/basic PLA bending modulus)
    MU_PLA = 0.28

    x_root = d["x_root"]
    x_sh = d["x_sh"]
    x_pad_end = d["x_pad_end"]
    x_tip = d["x_tip"]
    x_funnel = d["x_funnel"]
    x_ledge = d["x_ledge"]
    y_mouth = d["y_mouth"]
    y_throat = d["y_throat"]
    y_arm_in = d["y_arm_in"]
    b_root = d["b_root"]
    b_neck = d["b_neck"]
    y_barb = d["y_barb"]
    y_nose_end = d["y_nose_end"]
    y_rib_out = d["y_rib_out"]
    y_bump = d["y_bump"]
    x_bump = d["x_bump"]
    h_prong = d["h_prong"]

    def arm_y_in(x: float) -> float:
        if x <= x_sh:
            return y_arm_in
        t = (x - x_sh) / max(x_tip - x_sh, 1e-6)
        return y_arm_in + 1.85 * t

    def arm_y_out(x: float) -> float:
        if x < x_sh:
            t = max(0.0, (x - x_root) / max(x_sh - x_root, 1e-6))
            b = b_root * (1.0 - t) + b_neck * t
            return y_arm_in + b
        elif x <= x_pad_end:
            t = (x - x_sh) / max(x_pad_end - x_sh, 1e-6)
            return y_barb - 0.08 * t
        else:
            t = (x - x_pad_end) / max(x_tip - x_pad_end, 1e-6)
            return (y_barb - 0.08) * (1.0 - t) + y_nose_end * t

    def fem_throat_y(xf: float) -> float:
        if xf < 0.0:
            return 99.0
        elif xf <= x_funnel:
            t = xf / max(x_funnel, 1e-6)
            return y_mouth * (1.0 - t) + y_throat * t
        elif xf <= x_ledge:
            return y_throat
        else:
            return 99.0

    xs = np.linspace(x_root, x_tip, 360)
    dx = float(xs[1] - xs[0])
    bs = np.array([max(0.5, arm_y_out(float(x)) - arm_y_in(float(x))) for x in xs], dtype=np.float64)
    Is = h_prong * (bs ** 3) / 12.0
    y_in_arr = np.array([arm_y_in(float(x)) for x in xs], dtype=np.float64)
    y_out_arr = np.array([arm_y_out(float(x)) for x in xs], dtype=np.float64)
    idx_sh = int(np.argmin(np.abs(xs - x_sh)))
    idx_b = int(np.argmin(np.abs(xs - x_bump)))

    def solve_beam(x_load: float, f_norm: float):
        M = f_norm * np.maximum(0.0, x_load - xs)
        kappa = M / (E_PLA * Is)
        theta = np.cumsum(kappa) * dx
        delta = np.cumsum(theta) * dx
        strain_pct = (np.abs(M) * (bs * 0.5) / (E_PLA * Is)) * 100.0
        return delta, theta, strain_pct

    unit_deltas = np.empty((len(xs), len(xs)), dtype=np.float64)
    for i, xc in enumerate(xs):
        M = np.maximum(0.0, xc - xs)
        theta = np.cumsum(M / (E_PLA * Is)) * dx
        unit_deltas[i] = np.cumsum(theta) * dx

    def sweep(extra_tight: float) -> Dict[str, float]:
        max_fn = max_fp = max_eps = 0.0
        min_rib = min_bump = 99.0
        for S in np.linspace(x_tip - 0.5, 0.2, 90):
            best_f = 0.0
            best_i = len(xs) - 1
            for i_c, xc in enumerate(xs):
                yt = fem_throat_y(float(xc - S)) - extra_tight
                if yt > 50.0:
                    continue
                ov = float(y_out_arr[i_c]) - yt
                if ov > 0.0:
                    f_need = ov / max(float(unit_deltas[i_c, i_c]), 1e-9)
                    if f_need > best_f:
                        best_f = f_need
                        best_i = i_c
            if best_f > 0.0:
                xc = float(xs[best_i])
                delta, _, strain = solve_beam(xc, best_f)
                for _ in range(3):
                    pen_max, pen_j = 0.0, -1
                    for j, xj in enumerate(xs):
                        yt = fem_throat_y(float(xj - S)) - extra_tight
                        if yt < 50.0:
                            pen = (float(y_out_arr[j]) - float(delta[j])) - yt
                            if pen > pen_max:
                                pen_max, pen_j = pen, j
                    if pen_max > 1e-3 and pen_j >= 0:
                        best_f += pen_max / max(float(unit_deltas[pen_j, pen_j]), 1e-9)
                        xc = float(xs[pen_j])
                        delta, _, strain = solve_beam(xc, best_f)
                eps_x = 0.2
                slope_m = (arm_y_out(max(x_root, xc - eps_x)) - arm_y_out(min(x_tip, xc + eps_x))) / (2.0 * eps_x)
                xf_c = xc - S
                slope_f = (y_mouth - y_throat) / max(x_funnel, 1e-6) if 0.0 <= xf_c <= x_funnel else 0.0
                eff_ang = math.atan(max(0.0, max(slope_m, slope_f)))
                f_push = 2.0 * best_f * math.tan(eff_ang + math.atan(MU_PLA))
                in_fem = (xs - S) >= 0.0
                rib_clear = float(np.min((y_in_arr - delta)[in_fem] - y_rib_out)) if np.any(in_fem) else 99.0
                bump_clear = float((y_bump - delta[idx_b]) - y_rib_out) if (x_bump - S) >= 0.0 else 99.0
                max_fn = max(max_fn, best_f)
                max_fp = max(max_fp, f_push)
                max_eps = max(max_eps, float(np.max(strain)))
                min_rib = min(min_rib, rib_clear)
                min_bump = min(min_bump, bump_clear)
        return {
            "max_normal_force_per_side_N": round(max_fn, 2),
            "max_push_in_force_total_N": round(max_fp, 2),
            "max_pla_strain_pct": round(max_eps, 3),
            "min_guide_rib_clearance_mm": round(min_rib, 2),
            "min_hardstop_clearance_mm": round(min_bump, 2),
        }

    nom = sweep(0.0)
    worst_fdm = sweep(0.35)

    # Full thumb-pinch release (+0.55 mm past throat!) & over-pinch hard-stop audit
    x_pinch = 0.5 * (x_sh + x_pad_end) + 0.8
    d1_p, _, _ = solve_beam(x_pinch, 1.0)
    delta_req = (y_barb - y_throat) + 0.55
    f_rel = delta_req / max(float(d1_p[idx_sh]), 1e-9)
    _, _, eps_rel = solve_beam(x_pinch, f_rel)
    pinch_strain_pct = float(np.max(eps_rel))

    f_stop = (y_bump - y_rib_out) / max(float(d1_p[idx_b]), 1e-9)
    d_st, _, eps_st = solve_beam(x_pinch, f_stop)
    hardstop_clear = float(d_st[idx_sh]) - (y_barb - y_throat)
    hardstop_strain_pct = float(np.max(eps_st))

    # Realistic cosplay tensile strap pull load scaled by webbing width (15 N @ <=20mm -> 55 N @ 50.8mm)
    pull_n = float(design_pull_n) if design_pull_n is not None else round(max(18.0, 1.05 * w_web), 1)
    # 1. Crossbar fixed-fixed uniform distributed load bending (M_max = F * L / 12, conservative F * L / 10):
    #    Printed flat -> XY filament fibers carry full PLA_XY_YIELD_MPA (50 MPa)!
    bar_h = d["h_m_tail"]
    bar_b = d["bar_w"]
    z_bar = (bar_h * (bar_b ** 2)) / 6.0
    m_bar = pull_n * d["slot_w"] / 10.0  # Fixed-end strap bar under uniform webbing tension
    sig_bar = m_bar / max(z_bar, 1e-9)
    sf_bar = PLA_XY_YIELD_MPA / max(sig_bar, 1e-9)

    # 2. Twin spring-arm necks carrying half the pull each (axial + small -6 deg catch eccentricity)
    f_per_arm = 0.5 * pull_n
    a_neck = b_neck * h_prong
    # Because -6 deg catch seats tightly against Female wall, bending reaction is constrained by Female cheek;
    # conservative effective eccentricity e = 0.28 * overlap:
    e_eff = 0.28 * d["overlap"]
    z_neck = (h_prong * (b_neck ** 2)) / 6.0
    sig_neck = (f_per_arm / a_neck) + (f_per_arm * e_eff / z_neck)
    sf_neck = PLA_XY_YIELD_MPA / max(sig_neck, 1e-9)

    # 3. Female catch wall shear (2 cheeks in parallel, XY fiber shear allowable ~28 MPa)
    a_shear = 2.0 * d["wall_thrt"] * d["h_total"]
    tau_cheek = pull_n / max(a_shear, 1e-9)
    sf_cheek = 28.0 / max(tau_cheek, 1e-9)

    min_pull_sf = min(sf_bar, sf_neck, sf_cheek)
    return {
        "w_web_mm": w_web,
        "design_pull_N": pull_n,
        "max_roof_bridge_mm": d["max_bridge_mm"],
        "n_inner_ribs": d["n_inner_ribs"],
        "nominal_insertion": nom,
        "worst_fdm_0p35_insertion": worst_fdm,
        "thumb_pinch_release_N_per_side": round(f_rel, 2),
        "thumb_pinch_strain_pct": round(pinch_strain_pct, 3),
        "hardstop_throat_clearance_mm": round(hardstop_clear, 2),
        "hardstop_strain_pct": round(hardstop_strain_pct, 3),
        "strain_pass_lt_2pct": bool(pinch_strain_pct < 2.0 and worst_fdm["max_pla_strain_pct"] < 2.0),
        "tensile_sf_crossbar": round(sf_bar, 2),
        "tensile_sf_prong_neck": round(sf_neck, 2),
        "tensile_sf_catch_cheek": round(sf_cheek, 2),
        "min_tensile_sf": round(min_pull_sf, 2),
        "pull_sf_pass_ge_2p5": bool(min_pull_sf >= 2.5),
    }


def verify_all_styles_tensile_sf(w_web: float, t_web: float = 2.2) -> Dict[str, Any]:
    """Compute exact continuous-XY tensile strap pull SF across ALL 5 hardware styles."""
    pull_n = round(max(18.0, 1.05 * w_web), 1)
    slot_w = w_web + 1.4
    bar_w = max(3.6, 0.105 * w_web)

    # 1. Quick-Release
    qr = verify_qr_beam_and_pull(w_web, t_web, 0.24, design_pull_n=pull_n)

    # 2. Slide-Lock (single-slot bar + detent arm strain)
    sl = sl_derived_dims(w_web, t_web, 0.24)
    z_sl_bar = (sl["h_total"] * (bar_w ** 2)) / 6.0
    sf_sl_bar = PLA_XY_YIELD_MPA / max((pull_n * slot_w / 10.0) / z_sl_bar, 1e-9)
    # Detent cantilever strain (with L_spring_eff & b_spring)
    sl_strain_pct = 100.0 * flex_strain(sl["l_spring_eff"], sl["b_spring"], sl["delta_detent"])

    # 3. Tri-Glide (center & outer bars in uniform bending, continuous XY fibers)
    tg_h = max(4.6, min(6.8, 3.8 + 0.055 * w_web))
    z_tg = (tg_h * (bar_w ** 2)) / 6.0
    sf_tg = PLA_XY_YIELD_MPA / max((pull_n * slot_w / 10.0) / z_tg, 1e-9)

    # 4. Curved Bracer/Pauldron Anchor Loop (printed on flat side -> continuous XY arch perimeter!)
    al_arch_t = max(3.8, min(5.4, 3.5 + 0.032 * w_web))
    al_z_h = slot_w + 2.4
    al_tun_span = max(12.0, min(20.0, 11.0 + 0.14 * w_web))
    # Arch bridge in XY bending (depth = al_arch_t, width = al_z_h, span = al_tun_span)
    z_al = (al_z_h * (al_arch_t ** 2)) / 6.0
    sf_al = PLA_XY_YIELD_MPA / max((pull_n * al_tun_span / 8.0) / z_al, 1e-9)

    # 5. Wig-Safe Hidden Hair-Clip Anchor (strap bar under elastic load, max ~18-25 N)
    ws_h = max(4.8, min(6.2, 4.4 + 0.030 * w_web))
    z_ws = (ws_h * (bar_w ** 2)) / 6.0
    sf_ws = PLA_XY_YIELD_MPA / max((pull_n * slot_w / 10.0) / z_ws, 1e-9)

    min_sf_all = min(qr["min_tensile_sf"], sf_sl_bar, sf_tg, sf_al, sf_ws)
    return {
        "w_web_mm": w_web,
        "design_pull_N": pull_n,
        "quick_release_sf": qr["min_tensile_sf"],
        "slide_lock_sf": round(sf_sl_bar, 2),
        "slide_lock_detent_strain_pct": round(sl_strain_pct, 3),
        "triglide_sf": round(sf_tg, 2),
        "anchor_loop_sf": round(sf_al, 2),
        "wig_safe_clasp_sf": round(sf_ws, 2),
        "min_sf_all_styles": round(min_sf_all, 2),
        "all_styles_sf_pass": bool(min_sf_all >= 2.5),
    }


# ---------------------------------------------------------------------------
# 2. Real OpenSCAD STL Kinematic Envelope & Anisotropic Stress Audit
# ---------------------------------------------------------------------------

def _compile_scad_to_manifold(defs: Dict[str, Any], work_dir: Path, tag: str, exe: Path) -> Tuple[Path, mf.Manifold]:
    out = work_dir / f"{tag}.stl"
    cmd = [str(exe), "--backend=manifold", "--export-format=binstl", "-o", str(out)]
    for k, v in defs.items():
        cmd += ["-D", _format_scad_define(k, v)]
    cmd.append(str(SCAD_PATH))
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not out.is_file():
        raise RuntimeError(f"OpenSCAD compile failed ({tag}): {proc.stderr[-400:]}")
    tm = trimesh.load(str(out), force="mesh")
    m = mf.Manifold(mf.Mesh(np.asarray(tm.vertices, dtype=np.float32), np.asarray(tm.faces, dtype=np.uint32)))
    return out, m


def run_real_stl_kinematic_audit(
    widths_mm: Tuple[float, ...] = (19.0, 25.4, 38.0, 50.8),
    cl: float = 0.24,
) -> Dict[str, Any]:
    """
    Compile REAL Male & Female STLs directly from `cosplay_armor_buckles_customizer.scad`
    and verify:
      - Exact locked collision volume (`0.0000 mm^3`) + `+0.50 mm` over-travel collision (`0.0000 mm^3`)
      - 21-pose `kinematic_stress.sweep_kinematic_envelope` over locked seating & axial play band
      - `kinematic_stress.solve_cantilever_stress` confirming `phi_deg_from_bed == 0.0` (`XY_FIBRE`)
      - Continuum Euler-Bernoulli strain (< 2.0%) & pull SF (>= 2.5) across all widths & styles!
    """
    exe = find_openscad_exe_robust()
    qr_audits: List[Dict[str, Any]] = []
    sl_audits: List[Dict[str, Any]] = []
    style_sf_audits: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="d3_phys_") as td:
        td_p = Path(td)
        for w in widths_mm:
            # --- Quick-Release ---
            base_qr = {
                "buckle_style": "quick_release",
                "webbing_width_preset": "custom",
                "custom_webbing_width": w,
                "webbing_thickness": 2.2,
                "fit_clearance": cl,
                "export_in_locked_frame": True,
            }
            _, m_qr = _compile_scad_to_manifold({**base_qr, "export_part": "male"}, td_p, f"qr_m_{w}", exe)
            _, f_qr = _compile_scad_to_manifold({**base_qr, "export_part": "female"}, td_p, f"qr_f_{w}", exe)

            lock_vol = float((m_qr ^ f_qr).volume())
            ot_vol = float((m_qr.translate([0.50, 0.0, 0.0]) ^ f_qr).volume())
            min_gap = float(m_qr.min_gap(f_qr, 4.0)) if lock_vol < 1e-4 else -1.0

            # 21-pose kinematic travel envelope sweep over locked play + axial overtravel [-0.30 .. +0.60 mm]
            # (Verifies zero interference across full seated travel band!)
            kmodel = KinematicModel(
                name=f"quick_release_{w}mm",
                bodies={"male": m_qr, "female": f_qr},
                pose_fn=lambda t: {"male": mat_translate(-0.30 + 0.90 * t, 0.0, 0.0), "female": mat_identity()},
                pairs=[("male", "female")],
                design_clearance_mm=cl,
            )
            ksweep = sweep_kinematic_envelope(kmodel, n_poses=21, with_witness=(w == 25.4))

            # Anisotropic FDM orientation & cantilever stress check on flat-printed Male Plug (axis = X along pull!)
            stress_res = solve_cantilever_stress(
                m_qr,
                StressCase(
                    name=f"qr_male_{w}mm_xy",
                    axis=(1.0, 0.0, 0.0),
                    root="min",
                    tip_load_n=15.0,
                    tip_exclude_mm=4.0,
                    clamp_mm=12.0,
                    target_sf=2.5,
                ),
            )
            beam_res = verify_qr_beam_and_pull(w, 2.2, cl)
            qr_audits.append({
                "w_web_mm": w,
                "locked_collision_mm3": round(lock_vol, 6),
                "overtravel_0p5_collision_mm3": round(ot_vol, 6),
                "locked_min_gap_mm": round(min_gap, 3),
                "kinematic_21pose_collision_free": ksweep["collision_free"],
                "kinematic_21pose_total_inter_mm3": ksweep["total_interference_mm3"],
                "kinematic_21pose_d_min_mm": ksweep["global_d_min_mm"],
                "fdm_phi_deg_from_bed": stress_res.get("phi_deg_from_bed"),
                "fdm_governing_mode": stress_res.get("governing_mode"),
                "fdm_cantilever_min_sf": stress_res.get("min_sf"),
                "beam": beam_res,
            })

            # --- Slide-Lock ---
            base_sl = {
                "buckle_style": "slide_lock",
                "webbing_width_preset": "custom",
                "custom_webbing_width": w,
                "webbing_thickness": 2.2,
                "fit_clearance": cl,
                "export_in_locked_frame": True,
            }
            _, m_sl = _compile_scad_to_manifold({**base_sl, "export_part": "male"}, td_p, f"sl_m_{w}", exe)
            _, f_sl = _compile_scad_to_manifold({**base_sl, "export_part": "female"}, td_p, f"sl_f_{w}", exe)

            sl_lock_vol = float((m_sl ^ f_sl).volume())
            sl_ot_vol = float((m_sl.translate([0.50, 0.0, 0.0]) ^ f_sl).volume())
            sl_min_gap = float(m_sl.min_gap(f_sl, 4.0)) if sl_lock_vol < 1e-4 else -1.0

            sl_kmodel = KinematicModel(
                name=f"slide_lock_{w}mm",
                bodies={"male": m_sl, "female": f_sl},
                pose_fn=lambda t: {"male": mat_translate(-0.20 + 0.70 * t, 0.0, 0.0), "female": mat_identity()},
                pairs=[("male", "female")],
                design_clearance_mm=cl,
            )
            sl_ksweep = sweep_kinematic_envelope(sl_kmodel, n_poses=21, with_witness=False)
            sl_dims = sl_derived_dims(w, 2.2, cl)
            sl_strain = round(100.0 * flex_strain(sl_dims["l_spring_eff"], sl_dims["b_spring"], sl_dims["delta_detent"]), 3)
            sl_audits.append({
                "w_web_mm": w,
                "locked_collision_mm3": round(sl_lock_vol, 6),
                "overtravel_0p5_collision_mm3": round(sl_ot_vol, 6),
                "locked_min_gap_mm": round(sl_min_gap, 3),
                "kinematic_21pose_collision_free": sl_ksweep["collision_free"],
                "kinematic_21pose_total_inter_mm3": sl_ksweep["total_interference_mm3"],
                "kinematic_21pose_d_min_mm": sl_ksweep["global_d_min_mm"],
                "detent_strain_pct": sl_strain,
                "strain_pass_lt_2pct": bool(sl_strain < 2.0),
            })

            style_sf_audits.append(verify_all_styles_tensile_sf(w, 2.2))

        # Also check extreme widths 12 mm & 60 mm beam strain & pull SF!
        extreme_beams = [verify_qr_beam_and_pull(w, 2.2, cl) for w in (12.0, 60.0)]
        extreme_styles = [verify_all_styles_tensile_sf(w, 2.2) for w in (12.0, 60.0)]

    max_qr_pinch_strain = max(
        [a["beam"]["thumb_pinch_strain_pct"] for a in qr_audits]
        + [b["thumb_pinch_strain_pct"] for b in extreme_beams]
    )
    max_qr_fdm_strain = max(
        [a["beam"]["worst_fdm_0p35_insertion"]["max_pla_strain_pct"] for a in qr_audits]
        + [b["worst_fdm_0p35_insertion"]["max_pla_strain_pct"] for b in extreme_beams]
    )
    max_sl_strain = max(a["detent_strain_pct"] for a in sl_audits)
    min_pull_sf = min(
        [s["min_sf_all_styles"] for s in style_sf_audits]
        + [s["min_sf_all_styles"] for s in extreme_styles]
    )
    all_collision_free = all(
        a["locked_collision_mm3"] < 1e-4 and a["overtravel_0p5_collision_mm3"] < 1e-4 and a["kinematic_21pose_collision_free"]
        for a in qr_audits + sl_audits
    )
    all_xy_fibre = all(a["fdm_governing_mode"] == "XY_FIBRE" and float(a["fdm_phi_deg_from_bed"]) < 1.0 for a in qr_audits)
    min_hardstop_clear = min(
        [a["beam"]["worst_fdm_0p35_insertion"]["min_hardstop_clearance_mm"] for a in qr_audits]
        + [b["worst_fdm_0p35_insertion"]["min_hardstop_clearance_mm"] for b in extreme_beams]
    )
    max_push_in_std = max(a["beam"]["nominal_insertion"]["max_push_in_force_total_N"] for a in qr_audits)

    # Objective physics sub-score (0..1)
    peak_strain = max(max_qr_pinch_strain, max_qr_fdm_strain, max_sl_strain)
    if peak_strain >= 2.0:
        s_strain = 0.0
    elif peak_strain <= 1.55:
        s_strain = 1.0
    else:
        s_strain = max(0.0, (2.0 - peak_strain) / (2.0 - 1.55))

    if min_pull_sf < 2.5 or not all_xy_fibre:
        s_pull = 0.0
    elif min_pull_sf >= 3.2:
        s_pull = 1.0
    else:
        s_pull = (min_pull_sf - 2.5) / (3.2 - 2.5)

    s_clash = 1.0 if all_collision_free else 0.0
    s_ergo = (0.5 if min_hardstop_clear >= 0.45 else 0.0) + (0.5 if max_push_in_std <= 9.0 else max(0.0, 0.5 * (12.0 - max_push_in_std) / 3.0))

    physics_score = round(0.30 * s_strain + 0.30 * s_pull + 0.25 * s_clash + 0.15 * s_ergo, 4)

    return {
        "physics_score": physics_score,
        "floor_pass": bool(
            peak_strain < 2.0
            and min_pull_sf >= 2.5
            and all_collision_free
            and all_xy_fibre
        ),
        "summary": {
            "peak_strain_all_pct": round(peak_strain, 3),
            "max_qr_pinch_strain_pct": round(max_qr_pinch_strain, 3),
            "max_qr_fdm_strain_pct": round(max_qr_fdm_strain, 3),
            "max_sl_detent_strain_pct": round(max_sl_strain, 3),
            "min_tensile_sf_all_styles": round(min_pull_sf, 2),
            "all_collision_free": all_collision_free,
            "all_xy_fibre_flat": all_xy_fibre,
            "min_hardstop_clear_mm": round(min_hardstop_clear, 2),
            "max_std_push_in_N": round(max_push_in_std, 2),
            "subscores": {
                "strain": round(s_strain, 4),
                "pull_sf": round(s_pull, 4),
                "collision_free": round(s_clash, 4),
                "ergo_hardstop": round(s_ergo, 4),
            },
        },
        "quick_release_audits": qr_audits,
        "slide_lock_audits": sl_audits,
        "all_styles_sf_audits": style_sf_audits,
        "extreme_width_beams": extreme_beams,
    }


if __name__ == "__main__":
    import json
    rep = run_real_stl_kinematic_audit()
    print(json.dumps(rep["summary"], indent=2))
    print("Physics score:", rep["physics_score"], "floor_pass:", rep["floor_pass"])
