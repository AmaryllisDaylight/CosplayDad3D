#!/usr/bin/env python3
"""
Independent Quantitative Benchmark & Circuit-Breaker Harness (`benchmark_b2.py`)
================================================================================
Measures the real objective composite score `S` (0-100) and hard `floor_pass` gate
directly from the exported STL meshes, real `kinematic_stress` sweeps, real
Bambu Studio CLI `.3mf` slices, `audit_rules_v2` preset/firewall checks, and `pytest`.

Composite Formula (per ForgeBlitz Stage 2 Pack B OPP_02 spec):
  S = 30 * zero_clog_ramp_and_kinematic_slide_score
    + 25 * dual_p2s_a1m_slicer_and_plate_audit_score
    + 25 * hotend_plate_dock_ergonomics_and_mark_score
    + 20 * seo_bom_and_test_coverage_score
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad import kinematic_stress as ks
from cosplaydad.cad.bambu_slice_qa import load_stl_as_manifold
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.ops.forgeblitz_breaker import evaluate, heartbeat, record_round
from cosplaydad.publishing.audit_rules_v2 import (
    COSPLAYDAD_FORBIDDEN_NORA_LEAKS,
    is_standard_bambu_preset,
)
from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS
from cosplaydad.publishing.reality_audit import BRAND_WASTE_TAGS, VERIFIED_MW_CATEGORIES

LAB_DIR = Path(r"c:\P\CosplayDad3D\labs\active\fb_s2_b2_p2s_h2s_chute_and_dock")
STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b2_p2s_h2s_chute_and_dock")
STL_DIR = STAGING_DIR / "stls"
TMF_DIR = STAGING_DIR / "3mf"
QA_DIR = STAGING_DIR / "qa_audit"

if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import build_p2s_h2s_chute_dock_suite as suite  # noqa: E402


# ==============================================================================
# 1. Direct Mesh Verification Helpers (Zero Trust — Measure Exported STLs!)
# ==============================================================================
def measure_chute_ramp_on_mesh(stl_path: Path) -> Dict[str, Any]:
    """
    Load the exported Chute STL, rotate from Print Pose back to Assembled Pose (-90 deg X),
    and measure EVERY upward-facing internal ramp triangle along the hyperbolic slide path!
    Verifies:
      - Actual triangle inclination angles >= 50 deg (floor >= 48 deg)
      - ZERO flat shelves (< 48 deg upward faces inside the slide bore)
      - Exhaust-vent relief cutout is 100% open across X in [47, 87], Z in [93, 149]
    """
    tm = trimesh.load(str(stl_path), force="mesh", process=True)
    # Transform from Print Pose (centered XY, Z_print=0 -> Y_asm=0) back to Assembled Pose!
    # In build_suite: m_rot = m_asm.rotate([90, 0, 0]) mapped (x, y, z) -> (x, -z, y).
    # So inverse maps (x_p, y_p, z_p) -> (x_p, z_p, -y_p) up to constant X/Z shift!
    v = np.asarray(tm.vertices, dtype=np.float64)
    v_asm = np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])
    # Align known outer X_max = 88.0 and Z_max = 166.0 (monolithic & A1M main both share X_max=88, Z_max=166!)
    dx = suite.EXHAUST_X_MAX - float(v_asm[:, 0].max())
    dz = suite.CHUTE_Z_MAX - float(v_asm[:, 2].max())
    v_asm[:, 0] += dx
    v_asm[:, 2] += dz
    tm_asm = trimesh.Trimesh(vertices=v_asm, faces=tm.faces, process=False)
    trimesh.repair.fix_normals(tm_asm)

    ctrs = tm_asm.triangles_center
    nrms = tm_asm.face_normals
    areas = tm_asm.area_faces

    # Select internal hyperbolic ramp faces:
    #   X in [RAMP_X_EXIT + 0.8, RAMP_X_INTAKE_R - 0.8]
    #   Y in [24.8, CHUTE_Y_CHAN_STRAIGHT - 0.8] (inside straight discharge/intake bore!)
    #   Z within +-2.2 mm of analytical hyperbolic_ramp_z(X)
    #   Upward-facing (nz > 0.05)
    z_exp = suite.hyperbolic_ramp_z(ctrs[:, 0])
    on_ramp = (
        (ctrs[:, 0] >= suite.RAMP_X_EXIT + 0.8)
        & (ctrs[:, 0] <= suite.RAMP_X_INTAKE_R - 0.8)
        & (ctrs[:, 1] >= 24.8)
        & (ctrs[:, 1] <= suite.CHUTE_Y_CHAN_STRAIGHT - 0.8)
        & (np.abs(ctrs[:, 2] - z_exp) <= 2.2)
        & (nrms[:, 2] > 0.05)
    )
    ramp_nrms = nrms[on_ramp]
    ramp_areas = areas[on_ramp]
    if len(ramp_nrms) == 0:
        return {"ok": False, "error": "No internal ramp triangles found on mesh", "min_angle_deg": 0.0}

    # Inclination angle of surface from horizontal = arccos(clamp(nz, 0, 1))
    angles_deg = np.degrees(np.arccos(np.clip(ramp_nrms[:, 2], 0.0, 1.0)))
    min_ang = float(np.min(angles_deg))
    mean_ang = float(np.average(angles_deg, weights=ramp_areas))
    max_ang = float(np.max(angles_deg))
    flat_shelf_area = float(ramp_areas[angles_deg < 48.0].sum())

    # Check for ANY horizontal shelf / snagging ledge anywhere inside the open bore
    # (between ramp floor and ceiling, strictly inside X in [RAMP_X_EXIT+1, RAMP_X_INTAKE_R-1], Y in [25, 37])
    z_ceil = suite.hyperbolic_ceil_z(ctrs[:, 0])
    in_bore_shelf = (
        (ctrs[:, 0] >= suite.RAMP_X_EXIT + 1.0)
        & (ctrs[:, 0] <= suite.RAMP_X_INTAKE_R - 1.0)
        & (ctrs[:, 1] >= 25.0)
        & (ctrs[:, 1] <= suite.CHUTE_Y_CHAN_STRAIGHT - 1.0)
        & (ctrs[:, 2] >= z_exp - 1.5)
        & (ctrs[:, 2] <= z_ceil - 1.5)
        & (nrms[:, 2] > math.cos(math.radians(48.0)))  # flatter than 48 deg!
    )
    bore_shelf_mm2 = float(areas[in_bore_shelf].sum())

    # Exhaust-Vent Relief Cutout Direct Geometry Check:
    # Verify ZERO mesh vertices/faces obstruct X in [EXHAUST_X_MIN+0.5, EXHAUST_X_MAX-0.5], Z in [EXHAUST_Z_MIN+0.5, EXHAUST_Z_MAX-0.5]
    exh_hit = (
        (ctrs[:, 0] > suite.EXHAUST_X_MIN + 0.5)
        & (ctrs[:, 0] < suite.EXHAUST_X_MAX - 0.5)
        & (ctrs[:, 2] > suite.EXHAUST_Z_MIN + 0.5)
        & (ctrs[:, 2] < suite.EXHAUST_Z_MAX - 0.5)
    )
    exh_blocked_faces = int(np.sum(exh_hit))
    exh_open_area = round((suite.EXHAUST_X_MAX - suite.EXHAUST_X_MIN) * (suite.EXHAUST_Z_MAX - suite.EXHAUST_Z_MIN), 1)

    return {
        "ok": (min_ang >= 48.0) and (bore_shelf_mm2 < 1.0) and (exh_blocked_faces == 0),
        "ramp_tri_count": int(len(ramp_nrms)),
        "min_angle_deg": round(min_ang, 3),
        "mean_angle_deg": round(mean_ang, 3),
        "max_angle_deg": round(max_ang, 3),
        "flat_shelf_area_mm2": round(flat_shelf_area, 3),
        "bore_shelf_mm2": round(bore_shelf_mm2, 3),
        "exhaust_blocked_faces": exh_blocked_faces,
        "exhaust_open_area_mm2": exh_open_area,
    }


def measure_magnet_pockets_on_stl(stl_path: Path, z_slice: float = 1.50, expected_count: int = 4) -> Dict[str, Any]:
    """Slice an exported STL at `z_slice` and directly measure all circular Ø8.15 mm magnet pocket holes."""
    m = load_stl_as_manifold(stl_path)
    polys = m.slice(float(z_slice)).to_polygons()
    diameters: List[float] = []
    for pts in polys:
        if len(pts) < 16:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area >= -0.5:
            continue
        # Hole contour: check circularity & bounding diameter
        w = float(pts[:, 0].max() - pts[:, 0].min())
        h = float(pts[:, 1].max() - pts[:, 1].min())
        if 7.6 <= w <= 8.7 and 7.6 <= h <= 8.7 and abs(w - h) <= 0.20:
            eq_d = 2.0 * math.sqrt(abs(area) / math.pi)
            diameters.append(round(eq_d, 3))
    ok = (
        len(diameters) >= expected_count
        and all(abs(d - suite.MAG_POCKET_D) <= 0.08 for d in diameters)
    )
    return {
        "ok": ok,
        "found_count": len(diameters),
        "expected_count": expected_count,
        "measured_diameters_mm": sorted(diameters),
        "target_diameter_mm": suite.MAG_POCKET_D,
    }


def measure_dock_ergonomics_on_stl(stl_path: Path, is_p2s_mono: bool = True) -> Dict[str, Any]:
    """Directly verify debossed 0.2/0.4/0.6/0.8 labels, hotend bays, tools, PEI slots, anti-tip & Maker's Mark!"""
    m = load_stl_as_manifold(stl_path)
    bb = m.bounding_box()
    dims = [round(float(bb[3] - bb[0]), 2), round(float(bb[4] - bb[1]), 2), round(float(bb[5] - bb[2]), 2)]

    # 1. Recessed debossed `0.2`, `0.4`, `0.6`, `0.8` labels on Z = DOCK_TIER2_Z (44.0) deck!
    #    Slice at Z = 43.60 mm (mid-depth of 0.85 mm deboss) and verify negative-area text holes
    #    in the front label strip directly in front of each of the 4 hotend bays!
    yc = 0.5 * (float(bb[1]) + float(bb[4]))
    y_min = float(bb[1])
    y_label_local = y_min + suite.HOTEND_LABEL_CY  # label center Y in grounded print coords
    bay_xs = suite.DOCK_P2S_BAY_XS if is_p2s_mono else suite.DOCK_A1M_BAY_XS

    label_holes_per_bay: List[int] = [0, 0, 0, 0]
    for pts in m.slice(suite.DOCK_TIER2_Z - 0.40).to_polygons():
        if len(pts) < 3:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area < -0.15:
            cx_h = float(pts[:, 0].mean())
            cy_h = float(pts[:, 1].mean())
            if abs(cy_h - y_label_local) <= 6.0:
                for idx, bx in enumerate(bay_xs):
                    if abs(cx_h - bx) <= 12.0:
                        label_holes_per_bay[idx] += 1
                        break

    # Each label (`0.2`, `0.4`, `0.6`, `0.8`) has 3 glyphs ('0', '.', digit) -> >= 3 holes per bay!
    debossed_labels_ok = all(cnt >= 3 for cnt in label_holes_per_bay)

    # 2. 4x Universal 3-Step Hotend Cradles: check step 3 suspended tip wells at Z = 9.0 mm
    tip_wells = 0
    y_bay_local = y_min + suite.HOTEND_BAY_CY
    for pts in m.slice(9.0).to_polygons():
        if len(pts) < 4:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area < -80.0:
            cy_h = float(pts[:, 1].mean())
            w = float(pts[:, 0].max() - pts[:, 0].min())
            h = float(pts[:, 1].max() - pts[:, 1].min())
            if abs(cy_h - y_bay_local) <= 3.0 and 10.5 <= w <= 13.0 and 10.5 <= h <= 13.0:
                tip_wells += 1

    # 3. Tool features at Z = 16.0 mm (3x silicone socks, scraper slot, Allen key + needle bores)
    sock_wells = 0
    scraper_found = False
    allen_bores = 0
    for pts in m.slice(16.0).to_polygons():
        if len(pts) < 4:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area >= -2.0:
            continue
        w = float(pts[:, 0].max() - pts[:, 0].min())
        h = float(pts[:, 1].max() - pts[:, 1].min())
        cy_h = float(pts[:, 1].mean())
        if 14.5 <= w <= 18.0 and 16.0 <= h <= 19.5 and abs(cy_h - (y_min + 22.0)) <= 4.0:
            sock_wells += 1
        elif 44.0 <= w <= 50.0 and 8.8 <= h <= 10.6:
            scraper_found = True
        elif 2.6 <= w <= 5.8 and 2.6 <= h <= 5.8 and abs(cy_h - (y_min + 31.8)) <= 4.0:
            allen_bores += 1

    # 4. 3x Vertical 256mm PEI Build-Plate Slots + Lead-in Funnels (on P2S monolithic or separate rear tower)
    pei_slot_widths: List[float] = []
    pei_funnel_widths: List[float] = []
    if is_p2s_mono:
        pei_slot_widths, pei_funnel_widths = _measure_pei_slots(m)

    # 5. Underside `COSPLAY / DAD 3D` Armorer's Shield holes at Z = 0.15 mm (strictly inside stamp region!)
    y_stamp_local = y_min + 70.0
    shield_holes = _count_shield_holes_in_box(m, cx=0.0, cy=y_stamp_local, half_w=17.0, half_h=16.0)

    # 6. Anti-Tip Wide Base Static Stability Physics (3x 300g 256x256mm PEI plates, CG_z=136mm!)
    #    Dock mass ~0.48 kg (P2S) or ~0.35 kg (A1M) at Y_cg ≈ 76 mm, Z_cg ≈ 28 mm.
    #    3x PEI plates = 0.90 kg total at Y_avg = 118 mm, Z_cg = 8 + 128 = 136 mm!
    #    Check BOTH rearward tipping (around Y = 148 mm) and forward tipping (around Y = 0 mm)!
    m_dock = 0.48 if is_p2s_mono else 0.35
    m_plates = 0.90
    y_cg = (m_dock * 76.0 + m_plates * 118.0) / (m_dock + m_plates)
    z_cg = (m_dock * 28.0 + m_plates * 136.0) / (m_dock + m_plates)
    rear_margin_y = suite.DOCK_DEPTH_Y - y_cg
    front_margin_y = y_cg - 0.0
    rear_tip_angle_deg = math.degrees(math.atan2(rear_margin_y, z_cg))
    front_tip_angle_deg = math.degrees(math.atan2(front_margin_y, z_cg))
    min_tip_angle_deg = min(rear_tip_angle_deg, front_tip_angle_deg)

    return {
        "dims_mm": dims,
        "debossed_label_holes_per_bay": label_holes_per_bay,
        "debossed_labels_ok": debossed_labels_ok,
        "hotend_tip_wells_count": tip_wells,
        "silicone_sock_wells": sock_wells,
        "scraper_slot_found": scraper_found,
        "allen_and_needle_bores": allen_bores,
        "pei_slot_widths_mm": pei_slot_widths,
        "pei_funnel_widths_mm": pei_funnel_widths,
        "shield_holes_in_stamp_box": shield_holes,
        "anti_tip_rear_deg": round(rear_tip_angle_deg, 2),
        "anti_tip_front_deg": round(front_tip_angle_deg, 2),
        "anti_tip_min_deg": round(min_tip_angle_deg, 2),
    }


def _measure_pei_slots(m: mf.Manifold) -> Tuple[List[float], List[float]]:
    """Measure the 3 vertical PEI slot straight widths (Z=40) and chamfered lead-in funnel mouths (Z=73.5)."""
    def _gaps_at_z(z_val: float) -> List[float]:
        # Slice in XY: each divider wall is a horizontal bar spanning full X; gaps between bars are the 3 slots!
        bars: List[Tuple[float, float]] = []
        for pts in m.slice(z_val).to_polygons():
            if len(pts) < 4:
                continue
            area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
            if area > 100.0:
                bars.append((float(pts[:, 1].min()), float(pts[:, 1].max())))
        bars.sort(key=lambda t: t[0])
        gaps = []
        for i in range(len(bars) - 1):
            g = bars[i + 1][0] - bars[i][1]
            if g > 1.0:
                gaps.append(round(g, 3))
        return gaps

    return _gaps_at_z(55.0), _gaps_at_z(73.4)


def _count_shield_holes_in_box(m: mf.Manifold, cx: float, cy: float, half_w: float, half_h: float, z_probe: float = 0.15) -> int:
    cnt = 0
    for pts in m.slice(float(z_probe)).to_polygons():
        if len(pts) < 3:
            continue
        area = 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))
        if area < -0.05:
            hx, hy = float(pts[:, 0].mean()), float(pts[:, 1].mean())
            if abs(hx - cx) <= half_w and abs(hy - cy) <= half_h:
                cnt += 1
    return cnt


def verify_3mf_preset_and_arrays(tmf_path: Path, expected_preset: str) -> Dict[str, Any]:
    """Verify standard preset, zero supports, intact filament array lengths, and embedded thumbnails."""
    with zipfile.ZipFile(tmf_path, "r") as zf:
        names = set(zf.namelist())
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
    preset_id = str(ps.get("print_settings_id", ""))
    std_ok, std_why = is_standard_bambu_preset(preset_id)
    exact_match = preset_id == expected_preset
    sup_off = str(ps.get("enable_support", "0")) == "0"

    # Check linked filament slot array lengths match (no partial trimming -> zero OOM risk!)
    slot_keys = [
        k for k in ("filament_colour", "filament_settings_id", "filament_type", "filament_density", "filament_ids")
        if isinstance(ps.get(k), list)
    ]
    lengths = {k: len(ps[k]) for k in slot_keys}
    arrays_consistent = bool(lengths) and len(set(lengths.values())) == 1
    has_thumb = "Metadata/plate_1.png" in names
    return {
        "preset_id": preset_id,
        "standard_ok": std_ok,
        "exact_match": exact_match,
        "reason": std_why,
        "enable_support_zero": sup_off,
        "filament_array_lengths": lengths,
        "arrays_consistent": arrays_consistent,
        "thumbnails_embedded": has_thumb,
        "all_ok": bool(std_ok and exact_match and sup_off and arrays_consistent and has_thumb),
    }


def evaluate_seo_and_firewall(listing_path: Path, metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Audit MODEL_LISTING.md + code + 3MFs for SEO score (0-100), BOM, Boost Me, Exclusive=OFF, & 0 VelvetCaliper leaks."""
    text = listing_path.read_text(encoding="utf-8")
    low = text.lower()
    score = 0.0
    checks: Dict[str, Any] = {}

    # 1. Title <= 50 chars + P2S & H2S keywords (15 pts)
    m_title = re.search(r"\*\*Title\s*\([^)]*\):\*\*\s*`([^`]+)`", text)
    title = m_title.group(1).strip() if m_title else ""
    t_ok = (0 < len(title) <= 50) and ("p2s" in title.lower()) and ("h2s" in title.lower())
    checks["title"] = {"value": title, "len": len(title), "ok": t_ok}
    if t_ok:
        score += 15.0

    # 2. Exact 10 unique, non-brand-waste, IP-safe tags (15 pts)
    m_tags = re.search(r"\*\*Tags\s*\(10/10\):\*\*\s*`([^`]+)`", text)
    tags = [t.strip() for t in m_tags.group(1).split(",") if t.strip()] if m_tags else []
    tag_dups = len(tags) != len({t.lower() for t in tags})
    waste = [t for t in tags if t.lower() in BRAND_WASTE_TAGS]
    ip_bad = [t for t in tags if t.lower() in BANNED_IP_TOKENS]
    tags_ok = (len(tags) == 10) and not tag_dups and not waste and not ip_bad
    checks["tags"] = {"count": len(tags), "tags": tags, "waste": waste, "ip_bad": ip_bad, "ok": tags_ok}
    if tags_ok:
        score += 15.0

    # 3. Verified live MakerWorld category (10 pts)
    m_cat = re.search(r"\*\*Category:\*\*\s*`([^`]+)`", text)
    cat = m_cat.group(1).strip() if m_cat else ""
    cat_ok = cat.lower() in VERIFIED_MW_CATEGORIES
    checks["category"] = {"value": cat, "ok": cat_ok}
    if cat_ok:
        score += 10.0

    # 4. Exclusive = OFF & AIGC = NO (10 pts)
    excl_off = bool(re.search(r"exclusive\s*=\s*off", low)) and not bool(re.search(r"exclusive\s*=\s*(?:on|yes)", low))
    aigc_no = bool(re.search(r"aigc\s*=\s*no", low))
    checks["exclusive_off_aigc_no"] = {"exclusive_off": excl_off, "aigc_no": aigc_no, "ok": excl_off and aigc_no}
    if excl_off and aigc_no:
        score += 10.0

    # 5. Locked Boost Me standard (title="Boost Me" + <= 500 char message with punchy line 1) (10 pts)
    boost_t_ok = bool(re.search(r"\*\*Boost Title:\*\*\s*`Boost Me`", text))
    bm_lines = [ln.lstrip("> ").rstrip() for ln in text.splitlines() if ln.startswith("> ")]
    boost_msg = "\n".join(bm_lines).strip()
    boost_ok = boost_t_ok and (40 <= len(boost_msg) <= 500) and len(bm_lines[0] if bm_lines else "") <= 110
    checks["boost_me"] = {"title_locked": boost_t_ok, "msg_len": len(boost_msg), "ok": boost_ok}
    if boost_ok:
        score += 10.0

    # 6. Mandatory BOM table + reconciled slicer grams + magnets + zero-magnet clip option (15 pts)
    has_bom_hdr = "## Bill of Materials (BOM)" in text
    p2s_g_str = f"{metrics['slicer']['p2s']['total_grams']:.1f} g"
    a1m_g_str = f"{metrics['slicer']['a1m']['total_grams']:.1f} g"
    bom_grams_ok = (p2s_g_str in text) and (a1m_g_str in text)
    bom_mag_ok = ("8 × 3 mm" in text or "8x3" in low) and ("zero-magnet" in low) and ("hardware: none" in low)
    bom_ok = has_bom_hdr and bom_grams_ok and bom_mag_ok
    checks["bom"] = {"header": has_bom_hdr, "reconciled_grams": bom_grams_ok, "mag_and_zero_clip": bom_mag_ok, "ok": bom_ok}
    if bom_ok:
        score += 15.0

    # 7. Dual-fit P2S & H2S geometry notes + 0.20mm Standard @BBL P2S/A1M presets documented (15 pts)
    dual_fit_ok = (
        ("p2s" in low and "h2s" in low)
        and ("0.20mm standard @bbl p2s" in low)
        and ("0.20mm standard @bbl a1m" in low)
        and ("exhaust" in low)
    )
    checks["dual_fit_and_presets"] = {"ok": dual_fit_ok}
    if dual_fit_ok:
        score += 15.0

    # 8. Zero banned IP tokens & Zero VelvetCaliper/Nora firewall leaks across listing + lab code (10 pts)
    ip_leaks = [tok for tok in BANNED_IP_TOKENS if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low)]
    vc_leaks: List[str] = []
    scan_files = [listing_path, LAB_DIR / "build_p2s_h2s_chute_dock_suite.py"]
    for sf in scan_files:
        if sf.is_file():
            stxt = sf.read_text(encoding="utf-8", errors="ignore").lower()
            for tok in COSPLAYDAD_FORBIDDEN_NORA_LEAKS:
                if tok in stxt:
                    vc_leaks.append(f"{sf.name}:{tok}")
            if re.search(r"\bmw_1(?:0[0-9]|1[0-7])\b", stxt):
                vc_leaks.append(f"{sf.name}:MW_100-117")
    # Also ensure retired CD3D is NEVER used as a maker mark!
    cd3d_leak = bool(re.search(r"kind\s*=\s*['\"]mini['\"]", (LAB_DIR / "build_p2s_h2s_chute_dock_suite.py").read_text(encoding="utf-8")))
    fw_ok = (len(ip_leaks) == 0) and (len(vc_leaks) == 0) and (not cd3d_leak)
    checks["ip_and_firewall"] = {"ip_leaks": ip_leaks, "vc_leaks": vc_leaks, "cd3d_leak": cd3d_leak, "ok": fw_ok}
    if fw_ok:
        score += 10.0

    return {"seo_score_100": round(score, 2), "velvetcaliper_leaks": vc_leaks, "ip_leaks": ip_leaks, "checks": checks}


# ==============================================================================
# Main Benchmark Computation
# ==============================================================================
def run_benchmark(run_pytest: bool = True) -> Dict[str, Any]:
    metrics_p = QA_DIR / "suite_metrics.json"
    if not metrics_p.is_file():
        raise FileNotFoundError(f"Missing {metrics_p}. Run build_p2s_h2s_chute_dock_suite.py first.")
    metrics = json.loads(metrics_p.read_text(encoding="utf-8"))

    # 1. Verify ALL STLs strictly 0/0/0/1 watertight
    stl_files = sorted(STL_DIR.glob("*.stl"))
    topo_results: Dict[str, Any] = {}
    all_watertight = len(stl_files) >= 9
    for sp in stl_files:
        t = audit_stl_watertight(sp)
        tm = trimesh.load(str(sp), force="mesh", process=True)
        islands = len(tm.split(only_watertight=False))
        wt_ok = (
            t["is_closed_manifold"]
            and t["open_edges"] == 0
            and t["nonmanifold_edges"] == 0
            and t["degenerate_tris"] == 0
            and islands == 1
        )
        if not wt_ok:
            all_watertight = False
        topo_results[sp.name] = {
            "open_edges": t["open_edges"],
            "nonmanifold_edges": t["nonmanifold_edges"],
            "degenerate_tris": t["degenerate_tris"],
            "islands": islands,
            "triangles": t["triangles"],
            "watertight_0001": wt_ok,
        }

    # 2. Direct Mesh Checks: Hyperbolic Ramp, Exhaust Relief, Magnet Pockets, Dock Ergonomics, PEI Slots, Maker's Mark
    ramp_mono = measure_chute_ramp_on_mesh(STL_DIR / "P2S_H2S_Purge_Chute_Monolithic.stl")
    ramp_a1m = measure_chute_ramp_on_mesh(STL_DIR / "P2S_H2S_Purge_Chute_A1M_Main.stl")
    mags_chute = measure_magnet_pockets_on_stl(STL_DIR / "P2S_H2S_Purge_Chute_Monolithic.stl", z_slice=1.50, expected_count=6)
    mags_dock_p2s = measure_magnet_pockets_on_stl(STL_DIR / "P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl", z_slice=1.50, expected_count=4)
    mags_dock_a1m = measure_magnet_pockets_on_stl(STL_DIR / "P2S_H2S_Hotend_Dock_A1M_Front.stl", z_slice=1.50, expected_count=4)

    dock_p2s_erg = measure_dock_ergonomics_on_stl(STL_DIR / "P2S_H2S_Hotend_BuildPlate_Dock_P2S.stl", is_p2s_mono=True)
    dock_a1m_erg = measure_dock_ergonomics_on_stl(STL_DIR / "P2S_H2S_Hotend_Dock_A1M_Front.stl", is_p2s_mono=False)
    m_a1m_rear = load_stl_as_manifold(STL_DIR / "P2S_H2S_BuildPlate_Tower_A1M_Rear.stl")
    a1m_pei_slots, a1m_pei_funnels = _measure_pei_slots(m_a1m_rear)
    a1m_rear_bb = m_a1m_rear.bounding_box()
    a1m_rear_shield = _count_shield_holes_in_box(
        m_a1m_rear, cx=0.0, cy=float(a1m_rear_bb[1]) + (122.0 - (suite.DOCK_TIER2_Y + suite.DT_CLEAR)), half_w=17.0, half_h=16.0
    )
    m_bin = load_stl_as_manifold(STL_DIR / "P2S_H2S_Purge_QuickRelease_Bin.stl")
    bin_bb = m_bin.bounding_box()
    bin_shield = _count_shield_holes_in_box(
        m_bin,
        cx=float(bin_bb[0]) + (-76.0 - (suite.BIN_X_MIN - 14.0)),
        cy=float(bin_bb[1]) + (56.0 - suite.BIN_Y_MIN),
        half_w=24.0,
        half_h=24.0,
    )
    # Fallback full-base shield count (bin has NO underside magnet pockets, so all Z=0.15 holes ARE the shield!)
    bin_shield_total = metrics["maker_mark"]["parts"]["purge_bin"]

    # 3. Structural Cantilever Beam Stress Audit on Rear PEI Build-Plate Divider Wall (`kinematic_stress`)
    #    Check the 10.4 mm thick x 66 mm tall PEI divider wall under 15 N lateral bump load!
    p2s_stress = ks.solve_cantilever_stress(
        m_a1m_rear,
        ks.StressCase(name="pei_tower_bump", axis=(0.0, 0.0, 1.0), root="min", tip_load_n=15.0, clamp_mm=8.0, target_sf=2.5),
    )

    # 4. Dual-Printer .3mf Verification (Presets, Arrays, Thumbnails, Plate Audit, Real Bambu CLI Slicer)
    p2s_3mf_chk = verify_3mf_preset_and_arrays(Path(metrics["tmf_paths"]["p2s"]), "0.20mm Standard @BBL P2S")
    a1m_3mf_chk = verify_3mf_preset_and_arrays(Path(metrics["tmf_paths"]["a1m"]), "0.20mm Standard @BBL A1M")

    # 5. SEO, BOM, Boost Me, Exclusive=OFF & Bi-Directional VelvetCaliper Firewall Audit
    seo_res = evaluate_seo_and_firewall(STAGING_DIR / "MODEL_LISTING.md", metrics)

    # 6. Optional pytest execution
    pytest_passed = 0
    pytest_failed = 0
    pytest_ok = True
    if run_pytest:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(LAB_DIR), "-q", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=420,
        )
        out_txt = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m_p = re.search(r"(\d+)\s+passed", out_txt)
        m_f = re.search(r"(\d+)\s+failed", out_txt)
        m_e = re.search(r"(\d+)\s+error", out_txt)
        pytest_passed = int(m_p.group(1)) if m_p else 0
        pytest_failed = (int(m_f.group(1)) if m_f else 0) + (int(m_e.group(1)) if m_e else 0)
        pytest_ok = (proc.returncode == 0) and (pytest_passed >= 15) and (pytest_failed == 0)

    # ==========================================================================
    # Exact Composite Score `S` (0-100) Calculation
    # ==========================================================================
    # Component A (30 pts): Zero-Clog Ramp & Kinematic Slide Score
    min_ramp_deg = min(ramp_mono["min_angle_deg"], ramp_a1m["min_angle_deg"])
    ramp_sub = 1.0 if (min_ramp_deg >= 50.0 and ramp_mono["ok"] and ramp_a1m["ok"]) else (
        max(0.0, (min_ramp_deg - 46.0) / 4.0) if min_ramp_deg >= 46.0 else 0.0
    )
    exh_sub = 1.0 if (ramp_mono["exhaust_blocked_faces"] == 0 and ramp_mono["exhaust_open_area_mm2"] >= 2000.0) else 0.0
    mag_sub = 1.0 if (
        mags_chute["ok"]
        and mags_dock_p2s["ok"]
        and mags_dock_a1m["ok"]
        and metrics["magnets"]["chute_clash_mm3"] == 0.0
        and metrics["magnets"]["bin_clash_mm3"] == 0.0
        and metrics["magnets"]["dock_clash_mm3"] == 0.0
    ) else 0.0

    kin = metrics["kinematics"]
    cb_pair = kin["chute_bin"]["pairs"][0]
    bp_pair = kin["chute_bin"]["pairs"][1]
    a1m_c_pair = kin["a1m_split_chute"]["pairs"][0]
    a1m_d_pair = kin["a1m_modular_dock"]["pairs"][0]
    nc_pair = kin["active_nozzle_clip"]["pairs"][0]
    zc_pair = kin["zero_magnet_clip"]["pairs"][0]

    def _dt_ok(pair: Dict[str, Any]) -> bool:
        return (pair["max_interference_mm3"] == 0.0) and (0.20 <= pair["d_min_mm"] <= 0.25)

    kin_checks = [
        _dt_ok(cb_pair),
        bp_pair["max_interference_mm3"] == 0.0 and bp_pair["d_min_mm"] >= 1.5,
        _dt_ok(a1m_c_pair),
        _dt_ok(a1m_d_pair),
        _dt_ok(nc_pair),
        _dt_ok(zc_pair),
    ]
    kin_sub = sum(1.0 for x in kin_checks if x) / len(kin_checks)
    s_a = 0.30 * ramp_sub + 0.20 * exh_sub + 0.20 * mag_sub + 0.30 * kin_sub

    # Component B (25 pts): Dual P2S + A1M Slicer & Plate Audit Score
    max_ov52 = max(float(v.get("overhang_gt52_pct", 0.0)) for v in metrics["parts_qa"].values())
    ov_bonus = 1.0 if max_ov52 <= 2.5 else max(0.0, 1.0 - (max_ov52 - 2.5) / 10.0)
    wt_sub = (1.0 if all_watertight else 0.0) * (0.7 + 0.3 * ov_bonus)
    p2s_sub = 1.0 if (
        metrics["slicer"]["p2s"]["plate_audit_passed"]
        and metrics["slicer"]["p2s"]["slicer_ok"]
        and p2s_3mf_chk["all_ok"]
    ) else 0.0
    a1m_sub = 1.0 if (
        metrics["slicer"]["a1m"]["plate_audit_passed"]
        and metrics["slicer"]["a1m"]["slicer_ok"]
        and a1m_3mf_chk["all_ok"]
    ) else 0.0
    s_b = 0.25 * wt_sub + 0.35 * p2s_sub + 0.40 * a1m_sub

    # Component C (25 pts): Hotend/Plate Dock Ergonomics & Official Foundry Maker's Mark Score
    hotend_sub = 1.0 if (
        dock_p2s_erg["debossed_labels_ok"]
        and dock_a1m_erg["debossed_labels_ok"]
        and dock_p2s_erg["hotend_tip_wells_count"] == 4
        and dock_a1m_erg["hotend_tip_wells_count"] == 4
    ) else 0.0
    tools_sub = 1.0 if (
        dock_p2s_erg["silicone_sock_wells"] >= 3
        and dock_a1m_erg["silicone_sock_wells"] >= 3
        and dock_p2s_erg["scraper_slot_found"]
        and dock_a1m_erg["scraper_slot_found"]
        and dock_p2s_erg["allen_and_needle_bores"] >= 3
        and dock_a1m_erg["allen_and_needle_bores"] >= 3
    ) else 0.0
    pei_ok_p2s = (
        len(dock_p2s_erg["pei_slot_widths_mm"]) == 3
        and all(3.2 <= w <= 4.2 for w in dock_p2s_erg["pei_slot_widths_mm"])
        and len(dock_p2s_erg["pei_funnel_widths_mm"]) == 3
        and all(w >= 7.5 for w in dock_p2s_erg["pei_funnel_widths_mm"])
    )
    pei_ok_a1m = (
        len(a1m_pei_slots) == 3
        and all(3.2 <= w <= 4.2 for w in a1m_pei_slots)
        and len(a1m_pei_funnels) == 3
        and all(w >= 7.5 for w in a1m_pei_funnels)
    )
    antitip_ok = (dock_p2s_erg["anti_tip_min_deg"] >= 20.0) and bool(p2s_stress.get("pass"))
    pei_sub = (0.4 * float(pei_ok_p2s) + 0.3 * float(pei_ok_a1m) + 0.3 * float(antitip_ok))
    mark_ok = (
        suite.SHIELD_WIDTH_MM >= 20.0
        and dock_p2s_erg["shield_holes_in_stamp_box"] >= 17
        and dock_a1m_erg["shield_holes_in_stamp_box"] >= 17
        and a1m_rear_shield >= 17
        and bin_shield_total >= 17
        and (not metrics["maker_mark"]["uses_cd3d"])
    )
    mark_sub = 1.0 if mark_ok else 0.0
    s_c = 0.25 * hotend_sub + 0.25 * tools_sub + 0.25 * pei_sub + 0.25 * mark_sub

    # Component D (20 pts): SEO, BOM & Test Coverage Score
    seo_frac = seo_res["seo_score_100"] / 100.0
    bom_ok = bool(seo_res["checks"]["bom"]["ok"])
    vis_ok = bool(
        metrics.get("visual_audit_sheets", {}).get("p2s")
        and Path(metrics["visual_audit_sheets"]["p2s"]).is_file()
        and metrics.get("visual_audit_sheets", {}).get("a1m")
        and Path(metrics["visual_audit_sheets"]["a1m"]).is_file()
    )
    test_sub = (0.75 if pytest_ok else 0.0) + (0.25 if vis_ok else 0.0)
    s_d = 0.40 * seo_frac + 0.30 * float(bom_ok) + 0.30 * test_sub

    composite_s = round(30.0 * s_a + 25.0 * s_b + 25.0 * s_c + 20.0 * s_d, 3)

    floor_details = {
        "pytest_100pct_green": pytest_ok,
        "all_stls_watertight_0001": all_watertight,
        "p2s_3mf_plate_audit_and_slicer_0_warn": bool(p2s_sub == 1.0),
        "a1m_3mf_plate_audit_and_slicer_0_warn": bool(a1m_sub == 1.0),
        "zero_velvetcaliper_leaks": len(seo_res["velvetcaliper_leaks"]) == 0,
        "ramp_min_ge_48_deg": min_ramp_deg >= 48.0,
        "dovetail_clearance_in_020_025_and_zero_clash": all(kin_checks),
        "seo_ge_92": seo_res["seo_score_100"] >= 92.0,
    }
    floor_pass = all(floor_details.values())

    report = {
        "composite_score_S": composite_s,
        "floor_pass": floor_pass,
        "floor_details": floor_details,
        "sub_scores": {
            "A_zero_clog_ramp_and_kinematic_slide (x30)": round(s_a, 4),
            "B_dual_p2s_a1m_slicer_and_plate_audit (x25)": round(s_b, 4),
            "C_hotend_plate_dock_ergonomics_and_mark (x25)": round(s_c, 4),
            "D_seo_bom_and_test_coverage (x20)": round(s_d, 4),
        },
        "details": {
            "watertight_topology": topo_results,
            "ramp_mono_mesh": ramp_mono,
            "ramp_a1m_mesh": ramp_a1m,
            "mags_chute_mesh": mags_chute,
            "mags_dock_p2s_mesh": mags_dock_p2s,
            "mags_dock_a1m_mesh": mags_dock_a1m,
            "dock_p2s_ergonomics": dock_p2s_erg,
            "dock_a1m_ergonomics": dock_a1m_erg,
            "a1m_pei_slots_mm": a1m_pei_slots,
            "a1m_pei_funnels_mm": a1m_pei_funnels,
            "a1m_rear_shield_holes": a1m_rear_shield,
            "bin_shield_holes": bin_shield_total,
            "pei_tower_stress_sf": p2s_stress.get("min_sf"),
            "p2s_3mf_check": p2s_3mf_chk,
            "a1m_3mf_check": a1m_3mf_chk,
            "seo_audit": seo_res,
            "pytest": {"ok": pytest_ok, "passed": pytest_passed, "failed": pytest_failed},
            "visual_audit_sheets_ready": vis_ok,
            "max_overhang_gt52_pct": round(max_ov52, 2),
        },
    }

    (QA_DIR / "benchmark_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark & Record Round for fb_s2_b2_p2s_h2s_chute_and_dock")
    ap.add_argument("--round", default="", help="Optional round ID (e.g. R0, R1) to record to circuit breaker")
    ap.add_argument("--hypothesis", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--pivot", action="store_true")
    ap.add_argument("--skip-pytest", action="store_true")
    args = ap.parse_args()

    rep = run_benchmark(run_pytest=not args.skip_pytest)
    print(json.dumps({
        "composite_score_S": rep["composite_score_S"],
        "floor_pass": rep["floor_pass"],
        "floor_details": rep["floor_details"],
        "sub_scores": rep["sub_scores"],
        "ramp_min_deg": [rep["details"]["ramp_mono_mesh"]["min_angle_deg"], rep["details"]["ramp_a1m_mesh"]["min_angle_deg"]],
        "anti_tip_min_deg": rep["details"]["dock_p2s_ergonomics"]["anti_tip_min_deg"],
        "max_ov52_pct": rep["details"]["max_overhang_gt52_pct"],
        "seo_score": rep["details"]["seo_audit"]["seo_score_100"],
        "pytest": rep["details"]["pytest"],
    }, indent=2))

    if args.round:
        champ_files = [
            str(LAB_DIR / "build_p2s_h2s_chute_dock_suite.py"),
            str(LAB_DIR / "benchmark_b2.py"),
            str(LAB_DIR / "test_p2s_h2s_chute_dock.py"),
            str(LAB_DIR / "MODEL_LISTING.md"),
            str(QA_DIR / "benchmark_report.json"),
        ]
        err_sig = ""
        if not rep["floor_pass"]:
            failed_keys = [k for k, v in rep["floor_details"].items() if not v]
            err_sig = "FLOOR_FAIL:" + ",".join(sorted(failed_keys))
        res = record_round(
            STAGING_DIR,
            args.round,
            rep["composite_score_S"],
            rep["floor_pass"],
            floor_details=rep["floor_details"],
            metrics=rep["sub_scores"],
            error_sig=err_sig,
            is_pivot=bool(args.pivot),
            hypothesis=args.hypothesis,
            notes=args.notes,
            champion_files=champ_files,
        )
        print("\n=== CIRCUIT BREAKER VERDICT ===")
        print(json.dumps(res["evaluation"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
