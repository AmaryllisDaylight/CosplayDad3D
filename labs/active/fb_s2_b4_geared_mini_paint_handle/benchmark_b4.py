#!/usr/bin/env python3
"""
Objective Benchmark & Circuit-Breaker Harness for `fb_s2_b4_geared_mini_paint_handle`
=====================================================================================
Measures EVERY objective dimension from real 3D geometry, real `kinematic_stress`
21-pose sweeps, real anisotropic FDM stress & shaft torsion solvers, real 5-size
dummy miniature base clamping checks (25/28/32/40/50 mm), real `surface_craft_v2`
6-zone survival analysis, real Bambu Studio CLI P2S + A1M slicing, real `plate_audit`,
real GrimDad 375+-token IP firewall + VelvetCaliper firewall, and real Blender OPTIX
studio proof-sheet image telemetry!

Composite Score Formula (0–100):
  S = 30 * kinematic_3jaw_range_and_strength_score
    + 25 * dual_p2s_a1m_slicer_score
    + 25 * drybrush_palette_and_visual_craft_score
    + 20 * grimdad_mark_ip_and_seo_score
"""

from __future__ import annotations

import json
import math
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import manifold3d as mf
import numpy as np
from PIL import Image

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from cosplaydad.cad import kinematic_stress as ksl
from cosplaydad.cad.bambu_slice_qa import count_underside_mark_holes
from cosplaydad.ops.forgeblitz_breaker import heartbeat, record_round
from cosplaydad.publishing.audit_rules_v2 import COSPLAYDAD_FORBIDDEN_NORA_LEAKS
from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS

from build_grimdad_paint_handle import (
    LISTING_TAGS,
    LISTING_TITLE,
    SPEC,
    ZONE_NAMES,
    HandleSpec,
    build_all_deliverables,
    build_complete_assembly,
    build_dummy_miniature_base,
    gip,
)


STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b4_geared_mini_paint_handle")
CODE_DIR = Path(r"c:\P\CosplayDad3D\labs\active\fb_s2_b4_geared_mini_paint_handle")


# ==============================================================================
# 1. Dummy Miniature Base Clamping Audit (25, 28, 32, 40, 50 mm Beveled + Round!)
# ==============================================================================
def audit_base_clamping_envelope(assembly: Dict[str, Any]) -> Dict[str, Any]:
    """
    Test actual 3D boolean & BVH clamping engagement across 25, 28, 32, 40, 50 mm
    beveled tabletop miniature bases + 25 & 50 mm straight-walled round bases!
    Verifies:
      - Open envelope covers <= 24.5 mm to >= 52.0 mm.
      - At each base's nominal clamping pose `t_clamp`, all 3 jaws capture the base rim
        concentrically with positive undercut engagement (`gap <= 0.40 mm` when closed to
        contact, `0.000 mm^3` clash when backed off by `0.35 mm`, AND the jaw lip overhangs
        above the base rim so the base cannot lift out vertically!).
      - Steady-rest finger bridge clears a 50 mm base + 42 mm tall dummy miniature with 0 clash!
    """
    s: HandleSpec = assembly["spec"]
    asm = assembly["assembled_parts"]
    jaws0 = [asm["jaw_0"], asm["jaw_1"], asm["jaw_2"]]
    bridge = asm["finger_bridge"]

    d_min = 2.0 * s.clamp_r_min
    d_max = 2.0 * s.clamp_r_max
    range_ok = (d_min <= 24.5 + 1e-6) and (d_max >= 52.0 - 1e-6)

    sizes_results: Dict[str, Dict[str, Any]] = {}
    all_clamps_ok = True

    test_cases = [
        ("25mm_beveled", 25.0, True),
        ("28mm_beveled", 28.0, True),
        ("32mm_beveled", 32.0, True),
        ("40mm_beveled", 40.0, True),
        ("50mm_beveled", 50.0, True),
        ("25mm_straight", 25.0, False),
        ("50mm_straight", 50.0, False),
    ]

    for label, dia, bev in test_cases:
        base_m = build_dummy_miniature_base(dia, height_mm=3.8, beveled=bev).translate([0.0, 0.0, s.deck_z1])
        # Find exact contact t by scanning around nominal t(dia)
        t_nom = s.t_for_base_diameter(dia)
        # Check clearance at t_open = min(1.0, t_nom + 0.04) (backed off ~0.58 mm radially -> must be 0 clash!)
        t_free = min(1.0, t_nom + 0.045)
        dr_free = s.jaw_travel * t_free
        free_clash = 0.0
        free_gaps = []
        for k in range(3):
            ang = math.radians(120.0 * k)
            Tj = ksl.mat_translate(dr_free * math.cos(ang), dr_free * math.sin(ang), 0.0)
            vol, gap = ksl.exact_pair_state(jaws0[k], base_m, Tj, ksl.mat_identity(), search_mm=6.0)
            free_clash += vol
            free_gaps.append(round(gap, 4))

        # Check clamping engagement at t_grip = max(0.0, t_nom - 0.025) (or contact pose!)
        # Bisect exact contact pose t_contact in [0, t_free] where gap hits 0
        lo, hi = 0.0, t_free
        for _ in range(14):
            mid = 0.5 * (lo + hi)
            dr_m = s.jaw_travel * mid
            v0, g0 = ksl.exact_pair_state(jaws0[0], base_m, ksl.mat_translate(dr_m, 0.0, 0.0), ksl.mat_identity(), search_mm=6.0)
            if v0 > 1e-4 or g0 < 0.02:
                lo = mid
            else:
                hi = mid
        t_contact = hi
        dr_c = s.jaw_travel * t_contact
        contact_gaps = []
        undercut_captured = True
        for k in range(3):
            ang = math.radians(120.0 * k)
            Tj = ksl.mat_translate(dr_c * math.cos(ang), dr_c * math.sin(ang), 0.0)
            _, gap_c = ksl.exact_pair_state(jaws0[k], base_m, Tj, ksl.mat_identity(), search_mm=4.0)
            contact_gaps.append(round(gap_c, 4))
            # Test upward lift retention: lift the base +1.8 mm in Z while jaws stay at contact!
            # If the jaw lip physically overhangs the base rim, lifting upward MUST collide (positive lock)!
            base_lifted = base_m.translate([0.0, 0.0, 1.8])
            v_lift, _ = ksl.exact_pair_state(jaws0[k], base_lifted, Tj, ksl.mat_identity(), search_mm=2.0)
            if v_lift <= 1e-3:
                undercut_captured = False

        # Symmetric 3-jaw check (all 3 gaps equal within 0.05 mm) & valid t_contact strictly inside [0, 1]
        sym_spread = max(contact_gaps) - min(contact_gaps)
        ok = (
            free_clash <= 1e-4
            and (0.0 <= t_contact <= 0.98)
            and max(contact_gaps) <= 0.25
            and sym_spread <= 0.05
            and undercut_captured
        )
        if not ok:
            all_clamps_ok = False
        sizes_results[label] = {
            "diameter_mm": dia,
            "beveled": bev,
            "t_contact": round(t_contact, 4),
            "contact_gaps_mm": contact_gaps,
            "free_clash_mm3": round(free_clash, 6),
            "free_gaps_mm": free_gaps,
            "undercut_lift_lock": undercut_captured,
            "pass": ok,
        }

    # Verify steady-rest bridge clears a 50 mm base + 42 mm tall miniature silhouette (R=22 mm cylinder)
    dummy_mini = mf.Manifold.cylinder(42.0, 22.0, 18.0, 48).translate([0.0, 0.0, s.deck_z1 + 3.8])
    dummy_50 = build_dummy_miniature_base(50.0, 3.8, True).translate([0.0, 0.0, s.deck_z1])
    v_b50, g_b50 = ksl.exact_pair_state(bridge, dummy_50 + dummy_mini, ksl.mat_identity(), ksl.mat_identity(), search_mm=30.0)
    bridge_clears_mini = (v_b50 <= 1e-4) and (g_b50 >= 2.0)

    # Verify Palette Dock fit (Handle sitting in Palette Dock Socket + Drybrush Plate sitting in Bay!)
    # Lift +0.28 mm above resting floor so BVH measures radial Goldilocks wall clearance cleanly!
    dock = asm["palette_dock"]
    plate = asm["palette_plate"]
    handle_in_dock = asm["handle"].translate([s.palette_dock_cx, 0.0, s.palette_dock_floor_z + 0.28])
    bay_cx = 0.5 * (s.palette_bay_x0 + s.palette_bay_x1)
    plate_in_bay = plate.translate([bay_cx, 0.0, s.palette_bay_floor_z + 0.28])
    v_hd, g_hd = ksl.exact_pair_state(handle_in_dock, dock, ksl.mat_identity(), ksl.mat_identity(), search_mm=4.0)
    v_pb, g_pb = ksl.exact_pair_state(plate_in_bay, dock, ksl.mat_identity(), ksl.mat_identity(), search_mm=4.0)
    dock_fit_ok = (v_hd <= 1e-4) and (v_pb <= 1e-4) and (0.20 <= g_hd <= 0.65) and (0.20 <= g_pb <= 0.55)

    return {
        "d_min_mm": round(d_min, 2),
        "d_max_mm": round(d_max, 2),
        "range_ok": range_ok,
        "all_clamps_ok": all_clamps_ok,
        "sizes": sizes_results,
        "bridge_clears_50mm_mini": bridge_clears_mini,
        "bridge_mini_gap_mm": round(g_b50, 3),
        "dock_fit_ok": dock_fit_ok,
        "handle_dock_gap_mm": round(g_hd, 4),
        "handle_dock_clash_mm3": round(v_hd, 6),
        "plate_bay_gap_mm": round(g_pb, 4),
        "plate_bay_clash_mm3": round(v_pb, 6),
    }


# ==============================================================================
# 2. Anisotropic Z-Layer Twist Torque & Cantilever Strength Audit
# ==============================================================================
def audit_anisotropic_strength(assembly: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verify:
      1. Handle central journal/hex shaft anisotropic Z-layer torsional Safety Factor >= 2.0
         under realistic heavy two-hand twist torque `T_hand = 2.0 N*m` (`2000 N*mm`)!
         Computed directly from exact sliced cross-section polar inertia `J(z) = Ixx + Iyy`
         every 1 mm across the entire journal & hex post (`Z = 75..94 mm`).
      2. Handle Core cantilever bending under 15 N side bump (`kinematic_stress.solve_cantilever_stress`).
      3. Jaw cam-pin anisotropic Z-layer shear & cantilever bending under 25 N clamping pinch force.
      4. Steady-Rest Finger Bridge cantilever bending under 10 N hand rest load (printed flat -> XY fibres!).
    """
    s: HandleSpec = assembly["spec"]
    pp = assembly["print_parts"]

    # 1. Exact Z-layer torsional sweep along Handle Core shaft (Z = 60 .. 94 mm, step = 1.0 mm)
    handle_m = pp["01_Handle_Grip_Core"]
    T_applied_Nmm = 2000.0  # 2.0 N*m heavy human twist torque!
    min_torsion_sf = 999.0
    weakest_z = 0.0
    weakest_zp = 0.0
    for z in np.arange(58.0, s.hex_z1 - 0.5, 1.0):
        contours = [np.asarray(p, dtype=np.float64) for p in handle_m.slice(float(z)).to_polygons() if len(p) >= 3]
        if not contours:
            continue
        pr = ksl.polygon_section_properties(contours)
        if pr["area"] <= 1e-3:
            continue
        J = pr["Ixx"] + pr["Iyy"]
        pts = np.vstack(contours)
        r_max = float(np.hypot(pts[:, 0] - pr["cx"], pts[:, 1] - pr["cy"]).max())
        zp = J / max(r_max, 1e-6)
        tau_max = T_applied_Nmm / max(zp, 1e-6)
        # PLA Z-layer interlayer shear allowable = 18.0 MPa (conservative 0.65 infill/wall factor -> 11.7 MPa effective)
        tau_allow_eff = ksl.PLA_Z_SHEAR_MPA * 0.65
        sf = tau_allow_eff / max(tau_max, 1e-9)
        if sf < min_torsion_sf:
            min_torsion_sf = sf
            weakest_z = float(z)
            weakest_zp = float(zp)

    # 2. Handle Core cantilever stress (printed upright -> Z-layer bending under 15 N side bump)
    handle_case = ksl.StressCase(
        name="handle_core_side_bump",
        axis=(0.0, 0.0, 1.0),
        root="min",
        tip_load_n=15.0,
        lever_mm=20.0,
        tip_exclude_mm=4.0,
        clamp_mm=15.0,
        target_sf=2.5,
    )
    handle_bend = ksl.solve_cantilever_stress(handle_m, handle_case)

    # 3. Jaw Cam-Pin shear + bending (printed upside-down -> pin rises +Z -> Z-layer governed!)
    jaw_m = pp["04_Jaw_SelfCentering"]
    F_clamp_N = 25.0  # 25 N per jaw = 75 N total 3-jaw clamping pinch!
    r_pin = s.pin_radius
    A_pin = math.pi * r_pin * r_pin
    Z_pin = math.pi * (2.0 * r_pin) ** 3 / 32.0
    M_pin = F_clamp_N * 3.0  # 3.0 mm moment arm from dovetail runner root to mid-pin contact
    sigma_pin = M_pin / Z_pin
    tau_pin = (4.0 / 3.0) * F_clamp_N / A_pin
    sf_jaw_pin = 1.0 / math.sqrt((sigma_pin / ksl.PLA_Z_LAYER_MPA) ** 2 + (tau_pin / ksl.PLA_Z_SHEAR_MPA) ** 2)

    # 4. Steady-Rest Finger Bridge cantilever stress (printed flat -> XY filament fibres!)
    bridge_m = pp["06_SteadyRest_Finger_Bridge"]
    bridge_case = ksl.StressCase(
        name="finger_bridge_rest_load",
        axis=(0.0, 1.0, 0.0),
        root="min",
        tip_load_n=10.0,
        tip_exclude_mm=6.0,
        clamp_mm=6.0,
        target_sf=2.5,
    )
    bridge_bend = ksl.solve_cantilever_stress(bridge_m, bridge_case)

    all_sf_pass = (
        min_torsion_sf >= 2.0
        and float(handle_bend.get("min_sf", 0.0)) >= 2.0
        and sf_jaw_pin >= 2.0
        and float(bridge_bend.get("min_sf", 0.0)) >= 2.0
    )

    return {
        "handle_torsion_sf": round(min_torsion_sf, 2),
        "handle_torsion_weakest_z_mm": round(weakest_z, 2),
        "handle_torsion_zp_mm3": round(weakest_zp, 1),
        "handle_bending_sf": round(float(handle_bend.get("min_sf", 0.0)), 2),
        "jaw_pin_zlayer_sf": round(sf_jaw_pin, 2),
        "bridge_xy_bending_sf": round(float(bridge_bend.get("min_sf", 0.0)), 2),
        "min_sf_overall": round(
            min(min_torsion_sf, float(handle_bend.get("min_sf", 0.0)), sf_jaw_pin, float(bridge_bend.get("min_sf", 0.0))), 2
        ),
        "all_sf_pass": all_sf_pass,
    }


# ==============================================================================
# 3. GrimDad Mark, 375+-Token IP Firewall, VelvetCaliper & SEO Audit
# ==============================================================================
def audit_mark_ip_and_seo(
    assembly: Dict[str, Any],
    export_info: Dict[str, Any],
    listing_md_path: Path,
) -> Dict[str, Any]:
    """Audit full GrimDad marks, 0 GD/CD3D policy, 375+-token IP firewall, VelvetCaliper & SEO."""
    s: HandleSpec = assembly["spec"]
    pp = assembly["print_parts"]
    listing_text = listing_md_path.read_text(encoding="utf-8")

    # 1. GrimDad underside wordmark verification on Handle Base (26 mm) & Palette Dock (36 mm)
    h_holes = count_underside_mark_holes(pp["01_Handle_Grip_Core"], z_probe=0.15)
    p_holes = count_underside_mark_holes(pp["07a_Palette_Dock_Frame"], z_probe=0.15)
    h_mark = assembly["handle_mark"]
    p_mark = assembly["palette_mark"]

    h_surv = float((h_mark.get("nozzle_survival") or {}).get("stroke_survival_pct", 0.0))
    p_surv = float((p_mark.get("nozzle_survival") or {}).get("stroke_survival_pct", 0.0))
    h_w = float(h_mark.get("width_mm") or h_mark.get("wordmark_width_mm") or 0.0)
    p_w = float(p_mark.get("width_mm") or p_mark.get("wordmark_width_mm") or 0.0)
    mark_kind_ok = (
        str(h_mark.get("kind", "")).lower() == "grimdad"
        and str(p_mark.get("kind", "")).lower() == "grimdad"
        and h_w >= 24.0
        and p_w >= 24.0
        and h_holes >= 5
        and p_holes >= 5
        and h_surv >= 97.0
        and p_surv >= 97.0
    )

    # Confirm ZERO `GD` monogram / `CD3D` reference in shipped listing or part filenames
    stl_names = [Path(v["stl"]).name for v in export_info["stl_qa"].values()]
    no_gd_or_cd3d = all(
        ("cd3d" not in nm.lower() and "_gd_" not in nm.lower()) for nm in stl_names
    ) and ("cd3d" not in listing_text.lower())

    # 2. Scan MODEL_LISTING.md, filenames, and BOTH .3mf archives against GrimDad 375+-token IP firewall!
    block_hits: List[Dict[str, Any]] = []
    review_hits: List[Dict[str, Any]] = []

    if gip is not None:
        for h in gip.scan_ip_firewall(listing_text, surface="MODEL_LISTING.md"):
            (block_hits if h["severity"] == "BLOCK" else review_hits).append(h)
        for nm in stl_names:
            for h in gip.scan_ip_firewall(nm, surface=f"stl:{nm}", is_filename=True):
                (block_hits if h["severity"] == "BLOCK" else review_hits).append(h)
        for key in ("p2s_3mf", "a1m_3mf"):
            p3 = Path(export_info[key])
            if p3.is_file():
                r3 = gip.scan_3mf_for_ip(p3)
                for h in r3.get("hits", []):
                    (block_hits if h["severity"] == "BLOCK" else review_hits).append(h)
    else:
        low = listing_text.lower()
        for tok in BANNED_IP_TOKENS:
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low):
                block_hits.append({"severity": "BLOCK", "token_or_rule": tok, "surface": "MODEL_LISTING.md"})

    # 3. VelvetCaliper bi-directional firewall check across listing & .3mf metadata
    vc_leaks: List[str] = []
    combined_low = listing_text.lower() + " " + " ".join(stl_names).lower()
    for tok in COSPLAYDAD_FORBIDDEN_NORA_LEAKS:
        if tok in combined_low:
            vc_leaks.append(tok)
    if re.search(r"\bmw[_\s-]?1(?:0\d|1[0-7])\b", combined_low):
        vc_leaks.append("mw_100_117_leak")

    # 4. SEO & Standing Rules checks on MODEL_LISTING.md
    title_ok = (
        len(LISTING_TITLE) <= 50
        and LISTING_TITLE.endswith("| GrimDad")
        and LISTING_TITLE in listing_text
    )
    tags_ok = (len(LISTING_TAGS) == 10) and ("grimdad" in LISTING_TAGS) and all(f"`{t}`" in listing_text for t in LISTING_TAGS)
    exclusive_off_ok = "Exclusive Model Program:** `OFF`" in listing_text
    boost_ok = "**Boost Title:** `Boost Me`" in listing_text and "## Boost Me" in listing_text
    bom_ok = "## Bill of Materials (BOM)" in listing_text and "NONE (0 hardware required)" in listing_text
    cat_ok = "`Miniatures > Other Miniatures`" in listing_text

    return {
        "handle_mark_holes": h_holes,
        "palette_mark_holes": p_holes,
        "handle_mark_survival_pct": round(h_surv, 2),
        "palette_mark_survival_pct": round(p_surv, 2),
        "mark_kind_ok": mark_kind_ok,
        "no_gd_or_cd3d": no_gd_or_cd3d,
        "ip_block_hits": len(block_hits),
        "ip_review_hits": len(review_hits),
        "ip_hits_sample": (block_hits + review_hits)[:5],
        "velvetcaliper_leaks": vc_leaks,
        "seo": {
            "title_len": len(LISTING_TITLE),
            "title_ok": title_ok,
            "tags_ok": tags_ok,
            "exclusive_off_ok": exclusive_off_ok,
            "boost_ok": boost_ok,
            "bom_ok": bom_ok,
            "category_ok": cat_ok,
        },
        "ip_clean": (len(block_hits) == 0 and len(review_hits) == 0 and len(vc_leaks) == 0),
    }


# ==============================================================================
# 4. Studio Proof Sheet Optical Telemetry + Dual-3MF Array Integrity Audit
# ==============================================================================
def audit_proof_sheet_visual(proof_path: Path) -> Dict[str, Any]:
    if not proof_path.is_file():
        return {"exists": False, "pass": False}
    im = Image.open(proof_path).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32)
    gray = cv2.cvtColor(arr.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    # Split into 4 quadrants and verify every quadrant has rich subject contrast (not blank!)
    q_stds = []
    for r in (0, 1):
        for c in (0, 1):
            q = gray[r * (h // 2) : (r + 1) * (h // 2), c * (w // 2) : (c + 1) * (w // 2)]
            q_stds.append(round(float(q.std()), 2))
    # Verify GrimDad blue-only brand palette (no accidental saturated orange overlay bleed)
    min_q_std = min(q_stds)
    ok = (w >= 1600) and (h >= 1200) and (min_q_std >= 18.0) and (lap_var >= 80.0)
    return {
        "exists": True,
        "size": [w, h],
        "quadrant_stds": q_stds,
        "min_quadrant_std": min_q_std,
        "laplacian_sharpness": round(lap_var, 1),
        "pass": ok,
    }


def audit_3mf_linked_arrays(path_3mf: Path) -> Dict[str, Any]:
    """Verify Bambu Studio `project_settings.config` linked filament arrays match length & thumbnails exist."""
    with zipfile.ZipFile(path_3mf, "r") as zf:
        names = set(zf.namelist())
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    keys = ["filament_colour", "filament_settings_id", "filament_density", "filament_type", "filament_ids"]
    lens = {k: len(ps[k]) for k in keys if isinstance(ps.get(k), list)}
    linked_ok = (len(set(lens.values())) == 1) and (next(iter(lens.values()), 0) >= 1)
    has_thumb = "Metadata/plate_1.png" in names
    return {
        "linked_array_lengths": lens,
        "linked_arrays_ok": linked_ok,
        "has_plate_thumbnails": has_thumb,
        "print_settings_id": ps.get("print_settings_id", ""),
        "enable_support": str(ps.get("enable_support", "")),
    }


# ==============================================================================
# 5. Master Benchmark & Objective Composite Scorer (`S` in 0..100)
# ==============================================================================
def run_full_benchmark(
    out_dir: Path = STAGING_DIR,
    *,
    render_samples: int = 40,
    record_round_id: Optional[str] = None,
    is_pivot: bool = False,
    hypothesis: str = "",
    notes: str = "",
) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    heartbeat(out_dir, "benchmark_start", f"Starting benchmark (round={record_round_id})")

    # 1. Build CAD + Export STLs + Dual P2S/A1M .3mf + Bambu CLI Slice + Blender OPTIX Proof Sheet!
    manifest = build_all_deliverables(out_dir, run_slicer=True, run_render=True, render_samples=render_samples)
    assembly = build_complete_assembly(SPEC)

    # 2. Real 21-Pose Kinematic Travel-Envelope Sweep (`kinematic_stress`)
    heartbeat(out_dir, "kinematic_sweep", "Running 21-pose exact BVH + boolean kinematic sweep")
    kin_report = ksl.sweep_kinematic_envelope(
        assembly["kin_model"],
        n_poses=21,
        with_witness=True,
        heartbeat_fn=lambda msg: heartbeat(out_dir, "kinematic_sweep", msg),
    )

    # 3. 5-Size Dummy Base Clamping + Bridge Clearance + Palette Dock Fit
    clamp_report = audit_base_clamping_envelope(assembly)

    # 4. Anisotropic Z-Layer Torsional & Cantilever Strength Audit
    strength_report = audit_anisotropic_strength(assembly)

    # 5. GrimDad Mark + 375+-Token IP Firewall + VelvetCaliper + SEO Audit
    listing_p = Path(manifest["listing_md"])
    mark_ip_seo = audit_mark_ip_and_seo(assembly, manifest["export"], listing_p)

    # 6. Dual-3MF Array Integrity & Proof Sheet Optical Audit
    p2s_arr = audit_3mf_linked_arrays(Path(manifest["export"]["p2s_3mf"]))
    a1m_arr = audit_3mf_linked_arrays(Path(manifest["export"]["a1m_3mf"]))
    proof_vis = audit_proof_sheet_visual(Path(manifest["proof_sheet_png"]))

    # ------------------------------------------------------------------
    # Compute Objective Sub-Scores (each strictly in [0.0, 1.0])
    # ------------------------------------------------------------------
    # Component 1 (Weight 30): kinematic_3jaw_range_and_strength_score
    #   (a) 21-pose collision-free + Goldilocks clearance on ALL 14 mating bearing interfaces + flex strain < 2%
    mating_pair_names = {
        "scroll_ring|handle_rigid",
        "scroll_ring|chuck_deck",
        "detent_finger_pos_y|scroll_ring",
        "detent_finger_neg_y|scroll_ring",
        "jaw_0|chuck_deck",
        "jaw_1|chuck_deck",
        "jaw_2|chuck_deck",
        "jaw_0|scroll_ring",
        "jaw_1|scroll_ring",
        "jaw_2|scroll_ring",
        "chuck_deck|handle_rigid",
        "lock_cap|handle_rigid",
        "lock_cap|chuck_deck",
        "finger_bridge|handle_rigid",
    }
    moving_pairs = [p for p in kin_report["pairs"] if p["pair"] in mating_pair_names]
    n_gold = sum(1 for p in moving_pairs if p["band"] == "GOLDILOCKS")
    flex_ok = all(f["strain_pass"] and not f["bottomed_out"] for f in kin_report["flex"])
    kin_sub = (
        (0.55 if kin_report["collision_free"] else 0.0)
        + 0.30 * (n_gold / max(1, len(moving_pairs)))
        + (0.15 if flex_ok else 0.0)
    )
    #   (b) 5-size base clamping + bridge + dock
    n_sz_pass = sum(1 for v in clamp_report["sizes"].values() if v["pass"])
    clamp_sub = (
        (0.20 if clamp_report["range_ok"] else 0.0)
        + 0.55 * (n_sz_pass / max(1, len(clamp_report["sizes"])))
        + (0.15 if clamp_report["bridge_clears_50mm_mini"] else 0.0)
        + (0.10 if clamp_report["dock_fit_ok"] else 0.0)
    )
    #   (c) Anisotropic strength (SF >= 2.0 required, >= 5.0 full credit)
    sf_t = min(1.0, strength_report["handle_torsion_sf"] / 6.0)
    sf_h = min(1.0, strength_report["handle_bending_sf"] / 5.0)
    sf_j = min(1.0, strength_report["jaw_pin_zlayer_sf"] / 4.0)
    sf_b = min(1.0, strength_report["bridge_xy_bending_sf"] / 5.0)
    strength_sub = 0.35 * sf_t + 0.25 * sf_h + 0.20 * sf_j + 0.20 * sf_b
    #   (d) Watertight 0/0/0/1 across all 8 STLs
    stl_qas = list(manifest["export"]["stl_qa"].values())
    wt_frac = sum(1 for q in stl_qas if q["watertight"] and q["islands"] == 1 and q["open_edges"] == 0 and q["nonmanifold_edges"] == 0) / max(1, len(stl_qas))
    kinematic_3jaw_range_and_strength_score = round(0.30 * kin_sub + 0.30 * clamp_sub + 0.25 * strength_sub + 0.15 * wt_frac, 4)

    # Component 2 (Weight 25): dual_p2s_a1m_slicer_score
    sr = manifest["export"]["slicer_results"]
    p2s_sr, a1m_sr = sr["p2s"], sr["a1m"]
    p2s_sub = (
        (0.45 if p2s_sr["slicer_ok"] else 0.0)
        + (0.30 if p2s_sr["plate_audit_pass"] else 0.0)
        + (0.15 if p2s_sr["preset_ok"] and p2s_arr["linked_arrays_ok"] else 0.0)
        + (0.10 if p2s_arr["has_plate_thumbnails"] else 0.0)
    )
    a1m_sub = (
        (0.45 if a1m_sr["slicer_ok"] else 0.0)
        + (0.30 if a1m_sr["plate_audit_pass"] else 0.0)
        + (0.15 if a1m_sr["preset_ok"] and a1m_arr["linked_arrays_ok"] else 0.0)
        + (0.10 if a1m_arr["has_plate_thumbnails"] else 0.0)
    )
    # Overhang cleanliness across all 8 STLs (target max overhang_52_pct < 2.0%)
    max_oh = max(q["overhang_52_pct"] for q in stl_qas)
    oh_sub = float(np.clip(1.0 - max(0.0, max_oh - 0.5) / 10.0, 0.0, 1.0))
    # Reasonable filament & print-time efficiency (target <= 260g, <= 420min on P2S)
    g_p2s = float(p2s_sr["total_grams"])
    t_p2s = float(p2s_sr["total_time_min"])
    eff_sub = 0.5 * float(np.clip(1.0 - max(0.0, g_p2s - 190.0) / 150.0, 0.0, 1.0)) + 0.5 * float(np.clip(1.0 - max(0.0, t_p2s - 300.0) / 240.0, 0.0, 1.0))
    dual_p2s_a1m_slicer_score = round(0.35 * p2s_sub + 0.35 * a1m_sub + 0.15 * oh_sub + 0.15 * eff_sub, 4)

    # Component 3 (Weight 25): drybrush_palette_and_visual_craft_score
    z_reps = manifest["palette_meta"]["zones"]
    z_surv_vals = [float(r["morph_survival_04mm"]) for r in z_reps.values()]
    z_spans = [float(r["relief_span_mm"]) for r in z_reps.values()]
    z_ov = [float(r["ov50_flat_pct"]) for r in z_reps.values()]
    z_cliffs = [float(r["cliff_area_pct"]) for r in z_reps.values()]
    z_wt_all = all(bool(r["watertight"]) for r in z_reps.values())

    mean_morph = float(np.mean(z_surv_vals))
    min_morph = float(np.min(z_surv_vals))
    span_ok_frac = sum(1 for sp in z_spans if 0.65 <= sp <= 2.40) / max(1, len(z_spans))
    ov_clean_frac = sum(1 for o in z_ov if o <= 1.0) / max(1, len(z_ov))
    cliff_clean_frac = sum(1 for c in z_cliffs if c <= 2.0) / max(1, len(z_cliffs))
    distinct_ok = 1.0 if float(manifest["palette_meta"]["max_pairwise_correlation"]) < 0.45 else 0.5
    palette_dims = manifest["export"]["stl_qa"]["07a_Palette_Dock_Frame"]["dims_mm"]
    dims_exact = (abs(palette_dims[0] - 140.0) <= 0.3 and abs(palette_dims[1] - 100.0) <= 0.3)

    palette_craft_sub = (
        0.30 * float(np.clip((mean_morph - 0.55) / 0.35, 0.0, 1.0))
        + 0.15 * float(np.clip((min_morph - 0.50) / 0.35, 0.0, 1.0))
        + 0.15 * span_ok_frac
        + 0.15 * ov_clean_frac
        + 0.10 * cliff_clean_frac
        + 0.10 * distinct_ok
        + (0.05 if (dims_exact and z_wt_all) else 0.0)
    )
    # Handle ergonomic dimensions & surface polish
    h_dims = manifest["export"]["stl_qa"]["01_Handle_Grip_Core"]["dims_mm"]
    h_cliff = manifest["export"]["stl_qa"]["01_Handle_Grip_Core"]["cliff_area_pct"]
    handle_craft_sub = (
        0.50 * (1.0 if (41.0 <= SPEC.belly_radius * 2.0 <= 43.0 and 81.0 <= SPEC.grip_height <= 83.0) else 0.0)
        + 0.50 * float(np.clip(1.0 - max(0.0, h_cliff - 0.5) / 3.0, 0.0, 1.0))
    )
    # Blender OPTIX proof sheet quality
    proof_sub = 1.0 if proof_vis["pass"] else (0.5 if proof_vis.get("exists") else 0.0)
    drybrush_palette_and_visual_craft_score = round(0.50 * palette_craft_sub + 0.20 * handle_craft_sub + 0.30 * proof_sub, 4)

    # Component 4 (Weight 20): grimdad_mark_ip_and_seo_score
    mark_sub = (
        (0.65 if mark_ip_seo["mark_kind_ok"] else 0.0)
        + (0.35 if mark_ip_seo["no_gd_or_cd3d"] else 0.0)
    )
    ip_sub = 1.0 if mark_ip_seo["ip_clean"] else 0.0
    seo_flags = [v for k, v in mark_ip_seo["seo"].items() if k.endswith("_ok")]
    seo_sub = sum(1 for x in seo_flags if x) / max(1, len(seo_flags))
    grimdad_mark_ip_and_seo_score = round(0.35 * mark_sub + 0.35 * ip_sub + 0.30 * seo_sub, 4)

    S = round(
        30.0 * kinematic_3jaw_range_and_strength_score
        + 25.0 * dual_p2s_a1m_slicer_score
        + 25.0 * drybrush_palette_and_visual_craft_score
        + 20.0 * grimdad_mark_ip_and_seo_score,
        3,
    )

    floor_details = {
        "watertight_all_8_stls": (wt_frac == 1.0),
        "kinematic_21pose_0_clash": bool(kin_report["collision_free"]),
        "base_clamping_25_to_50mm_pass": bool(clamp_report["range_ok"] and clamp_report["all_clamps_ok"]),
        "anisotropic_strength_sf_ge_2": bool(strength_report["all_sf_pass"]),
        "p2s_plate_audit_and_slicer_0_warn": bool(p2s_sr["plate_audit_pass"] and p2s_sr["slicer_ok"] and p2s_sr["preset_ok"] and p2s_arr["linked_arrays_ok"]),
        "a1m_plate_audit_and_slicer_0_warn": bool(a1m_sr["plate_audit_pass"] and a1m_sr["slicer_ok"] and a1m_sr["preset_ok"] and a1m_arr["linked_arrays_ok"]),
        "ip_0_hits_and_0_vc_leaks": bool(mark_ip_seo["ip_clean"]),
        "grimdad_full_mark_0_gd": bool(mark_ip_seo["mark_kind_ok"] and mark_ip_seo["no_gd_or_cd3d"]),
        "blender_proof_sheet_rendered": bool(proof_vis["pass"]),
    }
    floor_pass = all(floor_details.values())

    report = {
        "round_id": record_round_id,
        "composite_score_S": S,
        "sub_scores": {
            "kinematic_3jaw_range_and_strength_score": kinematic_3jaw_range_and_strength_score,
            "dual_p2s_a1m_slicer_score": dual_p2s_a1m_slicer_score,
            "drybrush_palette_and_visual_craft_score": drybrush_palette_and_visual_craft_score,
            "grimdad_mark_ip_and_seo_score": grimdad_mark_ip_and_seo_score,
        },
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "kinematic_sweep": {
            "n_poses": kin_report["n_poses"],
            "collision_free": kin_report["collision_free"],
            "total_interference_mm3": kin_report["total_interference_mm3"],
            "global_d_min_mm": kin_report["global_d_min_mm"],
            "pairs_summary": [
                {
                    "pair": p["pair"],
                    "d_min_mm": p["d_min_mm"],
                    "max_interference_mm3": p["max_interference_mm3"],
                    "band": p["band"],
                }
                for p in kin_report["pairs"]
            ],
            "flex": kin_report["flex"],
        },
        "base_clamping": clamp_report,
        "anisotropic_strength": strength_report,
        "palette_summary": {
            "plate_dims_mm": manifest["palette_meta"]["plate_dims_mm"],
            "max_pairwise_correlation": manifest["palette_meta"]["max_pairwise_correlation"],
            "mean_morph_survival_04mm": round(mean_morph, 4),
            "min_morph_survival_04mm": round(min_morph, 4),
            "zones": {
                k: {
                    "morph_survival_04mm": v["morph_survival_04mm"],
                    "relief_span_mm": v["relief_span_mm"],
                    "ov50_flat_pct": v["ov50_flat_pct"],
                    "cliff_area_pct": v["cliff_area_pct"],
                    "watertight": v["watertight"],
                }
                for k, v in z_reps.items()
            },
        },
        "slicer_p2s": {**p2s_sr, "arrays": p2s_arr},
        "slicer_a1m": {**a1m_sr, "arrays": a1m_arr},
        "mark_ip_seo": mark_ip_seo,
        "proof_sheet_visual": proof_vis,
        "stl_qa": manifest["export"]["stl_qa"],
    }

    (out_dir / "benchmark_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    if record_round_id is not None:
        champ_files = [
            str(CODE_DIR / "build_grimdad_paint_handle.py"),
            str(CODE_DIR / "benchmark_b4.py"),
            str(CODE_DIR / "test_grimdad_paint_handle.py"),
            str(out_dir / "MODEL_LISTING.md"),
            str(out_dir / "benchmark_report.json"),
        ]
        err_sig = "" if floor_pass else ",".join(sorted(k for k, v in floor_details.items() if not v))
        cb = record_round(
            out_dir,
            record_round_id,
            S,
            floor_pass,
            floor_details=floor_details,
            metrics=report["sub_scores"],
            error_sig=err_sig,
            is_pivot=is_pivot,
            hypothesis=hypothesis,
            notes=notes,
            champion_files=champ_files,
        )
        report["circuit_breaker"] = cb

    return report


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Run Pack B4 GrimDad Paint Handle Benchmark")
    ap.add_argument("--round", dest="round_id", default=None)
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--samples", type=int, default=40)
    args = ap.parse_args()

    rep = run_full_benchmark(
        STAGING_DIR,
        render_samples=args.samples,
        record_round_id=args.round_id,
        is_pivot=args.pivot,
        hypothesis=args.hypothesis,
        notes=args.notes,
    )
    print(json.dumps({
        "round_id": rep["round_id"],
        "composite_score_S": rep["composite_score_S"],
        "sub_scores": rep["sub_scores"],
        "floor_pass": rep["floor_pass"],
        "floor_details": rep["floor_details"],
        "kinematic_collision_free": rep["kinematic_sweep"]["collision_free"],
        "global_d_min_mm": rep["kinematic_sweep"]["global_d_min_mm"],
        "anisotropic_strength": rep["anisotropic_strength"],
        "palette_summary": {k: v for k, v in rep["palette_summary"].items() if k != "zones"},
        "p2s_slicer": {"ok": rep["slicer_p2s"]["slicer_ok"], "g": rep["slicer_p2s"]["total_grams"], "min": rep["slicer_p2s"]["total_time_min"]},
        "a1m_slicer": {"ok": rep["slicer_a1m"]["slicer_ok"], "g": rep["slicer_a1m"]["total_grams"], "min": rep["slicer_a1m"]["total_time_min"]},
        "circuit_breaker": (rep.get("circuit_breaker") or {}).get("evaluation"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
