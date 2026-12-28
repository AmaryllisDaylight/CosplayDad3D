#!/usr/bin/env python3
"""
ObjectiveForge v2 (Zero-Waste No-AMS) Objective Benchmark Suite (`benchmark_b3.py`)
===================================================================================
Measures the 4-pillar objective composite score `S` (0..100) + fail-closed `floor_pass`
from real generated STLs, real 3D sliced inlay gaps, real `kinematic_stress` 21-pose
dovetail sweeps, real `plate_audit` + `bambu-studio.exe --slice 0` telemetry, and real
IP/VelvetCaliper/GrimDad-mark audits:

  S = 25 * (no_ams_snap_inlay_and_dovetail_precision)
    + 25 * (dual_p2s_a1m_standard_preset_slicer_score)
    + 25 * (footprint_and_ring_dimensional_accuracy)
    + 25 * (grimdad_mark_ip_firewall_and_seo_score)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from shapely.geometry import LineString
from shapely.ops import unary_union

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from cosplaydad.cad.kinematic_stress import (
    KinematicModel,
    StressCase,
    mat_identity,
    mat_translate,
    solve_cantilever_stress,
    sweep_kinematic_envelope,
)
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.terrain_audit import BANNED_IP_TERMS
from cosplaydad.ops.forgeblitz_breaker import heartbeat
from cosplaydad.publishing.audit_rules_v2 import (
    COSPLAYDAD_FORBIDDEN_NORA_LEAKS,
    REJECTED_BAMBU_PRESETS,
    TERRAIN_IP_REDLIST,
    VALID_BAMBU_PRESET_PATTERNS,
)
from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS
from cosplaydad.publishing.reality_audit import BRAND_WASTE_TAGS, VERIFIED_MW_CATEGORIES

import build_objectiveforge_no_ams as builder
import grimdad_mark as gmark

STAGING_DIR = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b3_objectiveforge_no_ams")

EXTRA_IP_BANNED: Tuple[str, ...] = (
    "pariah nexus",
    "itc",
    "uktc",
    "wtc",
    "opr",
    "onepagerules",
    "trench crusade",
    "mork borg",
    "mörk borg",
    "d&d",
    "warhammer",
    "40k",
    "games workshop",
    "gw",
)

ALL_IP_BANNED: Tuple[str, ...] = tuple(
    sorted({t.lower() for t in (*BANNED_IP_TERMS, *TERRAIN_IP_REDLIST, *BANNED_IP_TOKENS, *EXTRA_IP_BANNED)})
)

ALL_FIREWALL_BANNED: Tuple[str, ...] = tuple(
    sorted({t.lower() for t in (*COSPLAYDAD_FORBIDDEN_NORA_LEAKS, "velvetcaliper", "cults3d", "nora")})
)


def _load_manifold(stl_path: Path) -> mf.Manifold:
    tm = trimesh.load(str(stl_path), force="mesh")
    return mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(tm.vertices, dtype=np.float32),
            tri_verts=np.asarray(tm.faces, dtype=np.uint32),
        )
    )


def _measure_medallion_clearance(
    base_m: mf.Manifold,
    med_seated: mf.Manifold,
) -> Dict[str, Any]:
    """Directly measure 3D sliced XY radial clearance between Base pocket & seated Medallion."""
    inter = base_m ^ med_seated
    inter_vol = 0.0 if inter.is_empty() else abs(float(inter.volume()))

    z_mid = 2.20  # Mid-pocket vertical wall (above bottom chamfer, below top bevel!)
    cs_base = base_m.slice(z_mid)
    cs_med = med_seated.slice(z_mid)
    cs_bot = med_seated.slice(1.48)  # 0.04 mm above seated bottom Z=1.44 -> proves bottom lead-in chamfer!

    area_mid = float(cs_med.area())
    area_bot = float(cs_bot.area())
    has_bot_chamfer = bool(area_mid > 50.0 and area_bot < area_mid * 0.96)

    base_lines = []
    for poly in cs_base.to_polygons():
        if len(poly) >= 3:
            ring = np.vstack([poly, poly[0:1]])
            base_lines.append(LineString(ring))
    base_boundary = unary_union(base_lines)

    # Measure distances ONLY on the outer & inner snap-fit loops (the 2 largest perimeter loops,
    # excluding the interior through-cut Roman numeral stencil windows which face open floor!)
    med_loops = []
    for poly in cs_med.to_polygons():
        if len(poly) >= 3:
            ring = np.vstack([poly, poly[0:1]])
            ls = LineString(ring)
            med_loops.append((ls.length, ls))
    med_loops.sort(key=lambda x: x[0], reverse=True)
    snap_loops = [ls for _, ls in med_loops[:2]]  # Outer perimeter + inner hub bore!

    gaps: List[float] = []
    for ls in snap_loops:
        n_s = max(48, min(180, int(round(ls.length / 0.7))))
        for d in np.linspace(0.0, ls.length, n_s, endpoint=False):
            pt = ls.interpolate(float(d))
            g = float(pt.distance(base_boundary))
            if g < 1.2:
                gaps.append(g)

    min_g = float(np.min(gaps)) if gaps else 0.0
    med_g = float(np.median(gaps)) if gaps else 0.0
    p95_g = float(np.percentile(gaps, 95)) if gaps else 0.0
    in_spec = bool(0.16 <= min_g <= 0.22 and 0.16 <= med_g <= 0.22 and p95_g <= 0.24)
    return {
        "intersection_mm3": round(inter_vol, 6),
        "min_xy_gap_mm": round(min_g, 4),
        "median_xy_gap_mm": round(med_g, 4),
        "p95_xy_gap_mm": round(p95_g, 4),
        "has_bottom_chamfer": has_bot_chamfer,
        "clearance_in_spec": in_spec,
    }


def _run_kinematic_dovetail_audits() -> Dict[str, Any]:
    """Run real 21-pose `kinematic_stress.sweep_kinematic_envelope` on Ring & Footprint dovetails."""
    # 1. Control Ring 90-deg Arc-to-Arc vertical drop-in snap engagement (z: +3.2 mm -> 0.0 mm)
    arc0 = builder._build_control_arc_world()
    arc1 = arc0.rotate([0.0, 0.0, 90.0])
    ring_km = KinematicModel(
        name="control_ring_arc_dovetail_snap",
        bodies={"arc_a": arc0, "arc_b": arc1},
        pose_fn=lambda t: {"arc_a": mat_identity(), "arc_b": mat_translate(0.0, 0.0, (1.0 - t) * 3.2)},
        pairs=[("arc_a", "arc_b")],
        design_clearance_mm=builder.DOVETAIL_CLEAR_MM,
    )
    ring_sw = sweep_kinematic_envelope(ring_km, n_poses=21, with_witness=False)

    # 2. Flat-Pack Footprint Corner-to-Rail vertical drop-in snap engagement (z: +4.0 mm -> 0.0 mm)
    corner, _ = builder.build_footprint_corner_L_2in()
    rail2, _ = builder.build_footprint_rail_2in()
    rail2_seated = rail2.translate([builder.FP_CORNER_ARM_MM, 0.0, 0.0])
    fp_km = KinematicModel(
        name="footprint_corner_rail_dovetail_snap",
        bodies={"corner": corner, "rail_2in": rail2_seated},
        pose_fn=lambda t: {"corner": mat_identity(), "rail_2in": mat_translate(0.0, 0.0, (1.0 - t) * 4.0)},
        pairs=[("corner", "rail_2in")],
        design_clearance_mm=builder.DOVETAIL_CLEAR_MM,
    )
    fp_sw = sweep_kinematic_envelope(fp_km, n_poses=21, with_witness=False)

    return {
        "control_ring_dovetail": {
            "collision_free": ring_sw["collision_free"],
            "total_interference_mm3": ring_sw["total_interference_mm3"],
            "seated_d_min_mm": ring_sw["pairs"][0]["d_min_curve_mm"][-1],
            "global_d_min_mm": ring_sw["global_d_min_mm"],
            "n_poses": ring_sw["n_poses"],
        },
        "footprint_dovetail": {
            "collision_free": fp_sw["collision_free"],
            "total_interference_mm3": fp_sw["total_interference_mm3"],
            "seated_d_min_mm": fp_sw["pairs"][0]["d_min_curve_mm"][-1],
            "global_d_min_mm": fp_sw["global_d_min_mm"],
            "n_poses": fp_sw["n_poses"],
        },
    }


def _audit_3mf_no_ams_hygiene(path_3mf: Path, expected_preset: str, expected_bed: str) -> Dict[str, Any]:
    with zipfile.ZipFile(path_3mf, "r") as zf:
        names = set(zf.namelist())
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        ms = ET.fromstring(zf.read("Metadata/model_settings.config").decode("utf-8"))

    preset_id = str(ps.get("print_settings_id", ""))
    preset_valid = (
        preset_id == expected_preset
        and preset_id.lower() not in REJECTED_BAMBU_PRESETS
        and any(pat.match(preset_id) for pat in VALID_BAMBU_PRESET_PATTERNS)
    )
    area = ps.get("printable_area") or []
    bed_ok = expected_bed in area
    zero_sup = str(ps.get("enable_support", "0")) == "0"
    zero_prime = str(ps.get("enable_prime_tower", "0")) == "0"

    # Verify filament slot linked array consistency & zero unused slots & 1 extruder per plate!
    cols = ps.get("filament_colour") or []
    n_slots = len(cols)
    ext_by_obj = {}
    for o in ms.findall("object"):
        oid = o.attrib["id"]
        md = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
        ext_by_obj[oid] = int(md.get("extruder", "1"))

    plates_el = ms.findall("plate")
    used_slots = set()
    single_color_per_plate = True
    for pl in plates_el:
        p_exts = set()
        for mi in pl.findall("model_instance"):
            imd = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("metadata") if "key" in m.attrib}
            e = ext_by_obj.get(imd.get("object_id", ""), 1)
            p_exts.add(e)
            used_slots.add(e)
        if len(p_exts) > 1:
            single_color_per_plate = False

    thumbs_present = all(f"Metadata/plate_{i}.png" in names for i in range(1, len(plates_el) + 1))
    all_slots_used = (used_slots == set(range(1, n_slots + 1))) if n_slots >= 1 else False

    # Check key filament-slot array lengths match n_slots (and multi-variant nozzle keys are exact multiples of n_slots!)
    per_slot_keys = (
        "filament_colour",
        "filament_settings_id",
        "filament_type",
        "filament_density",
        "filament_ids",
        "filament_vendor",
        "textured_plate_temp",
    )
    multi_variant_keys = (
        "nozzle_temperature",
        "filament_max_volumetric_speed",
    )
    arrays_aligned = (
        all(isinstance(ps.get(k), list) and len(ps[k]) == n_slots for k in per_slot_keys)
        and all(isinstance(ps.get(k), list) and len(ps[k]) >= n_slots and (len(ps[k]) % n_slots == 0) for k in multi_variant_keys)
    )

    return {
        "file": path_3mf.name,
        "preset_id": preset_id,
        "preset_valid": preset_valid,
        "bed_ok": bed_ok,
        "zero_support": zero_sup,
        "zero_prime_tower": zero_prime,
        "n_slots": n_slots,
        "all_slots_used": all_slots_used,
        "single_color_per_plate": single_color_per_plate,
        "arrays_aligned": arrays_aligned,
        "thumbs_present": thumbs_present,
        "plate_count": len(plates_el),
        "all_ok": bool(
            preset_valid and bed_ok and zero_sup and zero_prime and all_slots_used
            and single_color_per_plate and arrays_aligned and thumbs_present
        ),
    }


def _scan_text_violations(text: str, terms: Tuple[str, ...]) -> List[str]:
    low = text.lower()
    hits = []
    for term in terms:
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", low):
            hits.append(term)
    return sorted(set(hits))


def run_benchmark(
    staging_dir: Path = STAGING_DIR,
    *,
    rebuild: bool = True,
    render_plate_audits: bool = True,
) -> Dict[str, Any]:
    staging_dir = Path(staging_dir)
    if rebuild or not (staging_dir / "build_manifest.json").is_file():
        heartbeat(staging_dir, "benchmark_build", "Building STLs, dual P2S/A1M .3mfs & slicing")
        manifest = builder.build_all(staging_dir, render_plate_audits=render_plate_audits, run_slicer=True)
    else:
        manifest = json.loads((staging_dir / "build_manifest.json").read_text(encoding="utf-8"))

    heartbeat(staging_dir, "benchmark_pillar1", "Auditing snap-inlay clearances & kinematic dovetails")

    # ==========================================================================
    # PILLAR 1: No-AMS Snap-Inlay & Dovetail Precision (25 pts)
    # ==========================================================================
    base_m, _ = builder.build_base_40mm_carrier()
    coupler_m = builder.build_twist_lock_coupler()

    med_audits: Dict[str, Any] = {}
    for idx in range(1, 7):
        num = builder.ROMAN_NUMERALS[idx - 1]
        _, med_seated, _ = builder.build_snap_inlay_medallion(idx)
        med_audits[num] = _measure_medallion_clearance(base_m, med_seated)

    # Check Base <-> Coupler <-> Riser concentric dual-mode zero-clash
    coup_in_base = base_m ^ coupler_m.translate([0.0, 0.0, builder.BASE_H_MM - 1.38])
    coup_base_clash = 0.0 if coup_in_base.is_empty() else abs(float(coup_in_base.volume()))
    riser_clashes: Dict[str, float] = {}
    for rid, _, _, fn in builder.RISER_SPECS:
        rm = fn()
        # Seated at Z = BASE_H_MM (resting flush on base top face, coupler straddling Z=1.62..4.38)
        ov_b = base_m ^ rm.translate([0.0, 0.0, builder.BASE_H_MM])
        ov_c = coupler_m.translate([0.0, 0.0, builder.BASE_H_MM - 1.38]) ^ rm.translate([0.0, 0.0, builder.BASE_H_MM])
        v_b = 0.0 if ov_b.is_empty() else abs(float(ov_b.volume()))
        v_c = 0.0 if ov_c.is_empty() else abs(float(ov_c.volume()))
        riser_clashes[rid] = round(max(v_b, v_c), 6)

    kin_audits = _run_kinematic_dovetail_audits()

    # Anisotropic FDM handling stress audit under 3x dynamic full-assembly tabletop pickup load!
    # (Full 9-pc Control Ring = 18.6 g -> 0.55 N tip load; Full 12x6 Footprint = 38 g -> 1.20 N tip load)
    strut_m = builder.build_control_ring_strut()
    rail6_m, _ = builder.build_footprint_rail_6in()
    strut_stress = solve_cantilever_stress(
        strut_m,
        StressCase(name="control_ring_strut_1p6mm", axis=(1.0, 0.0, 0.0), tip_load_n=0.55, clamp_mm=4.0, tip_exclude_mm=4.0, target_sf=2.5),
    )
    rail6_stress = solve_cantilever_stress(
        rail6_m,
        StressCase(name="footprint_rail_6in_2p6mm", axis=(1.0, 0.0, 0.0), tip_load_n=1.20, clamp_mm=6.5, tip_exclude_mm=6.5, target_sf=2.5),
    )
    handling_stress = {
        "control_ring_strut": {"min_sf": strut_stress.get("min_sf"), "governing_mode": strut_stress.get("governing_mode"), "pass": bool(strut_stress.get("pass"))},
        "footprint_rail_6in": {"min_sf": rail6_stress.get("min_sf"), "governing_mode": rail6_stress.get("governing_mode"), "pass": bool(rail6_stress.get("pass"))},
    }

    med_pass_frac = sum(
        1 for a in med_audits.values()
        if a["clearance_in_spec"] and a["has_bottom_chamfer"] and a["intersection_mm3"] < 1e-4
    ) / 6.0
    # Target accuracy bonus around exact 0.18 mm median clearance
    med_errs = [abs(a["median_xy_gap_mm"] - 0.18) for a in med_audits.values()]
    med_acc = max(0.0, 1.0 - (float(np.mean(med_errs)) / 0.04))

    kin_ring = kin_audits["control_ring_dovetail"]
    kin_fp = kin_audits["footprint_dovetail"]
    kin_ring_ok = bool(kin_ring["collision_free"] and 0.14 <= kin_ring["seated_d_min_mm"] <= 0.23)
    kin_fp_ok = bool(kin_fp["collision_free"] and 0.14 <= kin_fp["seated_d_min_mm"] <= 0.23)
    riser_ok = bool(coup_base_clash < 1e-4 and all(v < 1e-4 for v in riser_clashes.values()))

    p1_score = round(
        0.45 * med_pass_frac
        + 0.15 * med_acc
        + 0.15 * (1.0 if kin_ring_ok else 0.0)
        + 0.15 * (1.0 if kin_fp_ok else 0.0)
        + 0.10 * (1.0 if riser_ok else 0.0),
        4,
    )

    # ==========================================================================
    # PILLAR 2: Dual P2S + A1M Standard Preset Slicer Score (25 pts)
    # ==========================================================================
    heartbeat(staging_dir, "benchmark_pillar2", "Auditing dual P2S & A1M .3mf presets & slicer telemetry")
    prof_p2s = manifest["profiles"]["p2s"]
    prof_a1m = manifest["profiles"]["a1m"]
    hyg_p2s = _audit_3mf_no_ams_hygiene(Path(prof_p2s["path"]), "0.20mm Standard @BBL P2S", "256x256")
    hyg_a1m = _audit_3mf_no_ams_hygiene(Path(prof_a1m["path"]), "0.20mm Standard @BBL A1M", "180x180")

    p2_checks = [
        bool(prof_p2s["plate_audit_passed"]),
        bool(prof_a1m["plate_audit_passed"]),
        bool(prof_p2s["slicer_ok"]),
        bool(prof_a1m["slicer_ok"]),
        bool(hyg_p2s["all_ok"]),
        bool(hyg_a1m["all_ok"]),
    ]
    p2_score = round(sum(1.0 for c in p2_checks if c) / len(p2_checks), 4)

    # ==========================================================================
    # PILLAR 3: Footprint & Ring Dimensional Accuracy + Watertight 0/0/0/1 (25 pts)
    # ==========================================================================
    heartbeat(staging_dir, "benchmark_pillar3", "Auditing STL watertightness & exact inch/mm dimensions")
    stl_wt_results: Dict[str, Any] = {}
    all_stls_0001 = True
    for pid, pinfo in manifest["parts"].items():
        sp = Path(pinfo["stl"])
        qa = audit_stl_watertight(sp)
        n_isl = len(_load_manifold(sp).decompose())
        sig = f"{qa['open_edges']}/{qa['nonmanifold_edges']}/{qa['flipped_edges']}/{n_isl}"
        ok_wt = bool(qa["open_edges"] == 0 and qa["nonmanifold_edges"] == 0 and qa["flipped_edges"] == 0 and n_isl == 1)
        if not ok_wt:
            all_stls_0001 = False
        stl_wt_results[pid] = {"signature": sig, "ok": ok_wt, "dims_mm": pinfo["dims_mm"]}

    base_dims = manifest["parts"]["base_40mm"]["dims_mm"]
    base_dim_ok = bool(abs(base_dims[0] - 40.0) <= 0.05 and abs(base_dims[1] - 40.0) <= 0.05 and abs(base_dims[2] - 3.0) <= 0.05)

    ring_asm = manifest["assemblies"]["control_ring_3in"]
    arc_dims = manifest["parts"]["ring_arc"]["dims_mm"]
    ring_dim_ok = bool(
        abs(ring_asm["od_x_mm"] - 192.40) <= 0.12
        and abs(ring_asm["od_y_mm"] - 192.40) <= 0.12
        and abs(ring_asm["height_mm"] - 1.60) <= 0.04
        and ring_asm["max_clash_mm3"] < 1e-4
        and max(arc_dims[0], arc_dims[1]) <= 165.0
    )

    fp_checks: Dict[str, bool] = {}
    for sz_key in ("6x4", "10x5", "12x6"):
        fa = manifest["assemblies"][f"footprint_{sz_key}"]
        fp_checks[sz_key] = bool(
            fa["error_mm"][0] <= 0.12
            and fa["error_mm"][1] <= 0.12
            and fa["max_clash_mm3"] < 1e-4
        )
    fp_segments_a1m_ok = all(
        max(manifest["parts"][k]["dims_mm"][0], manifest["parts"][k]["dims_mm"][1]) <= 165.0
        for k in ("fp_corner", "fp_rail_1", "fp_rail_2", "fp_rail_4", "fp_rail_6")
    )

    wt_frac = sum(1 for r in stl_wt_results.values() if r["ok"]) / max(1, len(stl_wt_results))
    p3_score = round(
        0.30 * wt_frac
        + 0.15 * (1.0 if base_dim_ok else 0.0)
        + 0.20 * (1.0 if ring_dim_ok else 0.0)
        + 0.25 * (sum(1 for ok in fp_checks.values() if ok) / 3.0)
        + 0.10 * (1.0 if fp_segments_a1m_ok else 0.0),
        4,
    )

    # ==========================================================================
    # PILLAR 4: GrimDad Mark, IP Firewall & SEO Score (25 pts)
    # ==========================================================================
    heartbeat(staging_dir, "benchmark_pillar4", "Auditing GrimDad underside wordmarks, IP firewall & SEO")
    mark_audits: Dict[str, Any] = {}
    for pid in ("base_40mm", "fp_corner", "fp_rail_2", "fp_rail_4", "fp_rail_6"):
        m_part = _load_manifold(Path(manifest["parts"][pid]["stl"]))
        mark_audits[pid] = gmark.measure_underside_grimdad_mark(m_part, z_probe=0.14)
    # Also verify fp_rail_1 is intentionally UNMARKED (no GD monogram!)
    m_r1 = _load_manifold(Path(manifest["parts"]["fp_rail_1"]["stl"]))
    r1_mark = gmark.measure_underside_grimdad_mark(m_r1, z_probe=0.14)
    mark_audits["fp_rail_1_unmarked"] = {"unmarked_ok": not r1_mark["found"], **r1_mark}

    gd_rejected = False
    try:
        gmark.validate_grimdad_mark_spec(12.0, kind="GD")
    except ValueError:
        gd_rejected = True

    all_marks_ok = bool(
        all(mark_audits[k]["full_wordmark_verified"] for k in ("base_40mm", "fp_corner", "fp_rail_2", "fp_rail_4", "fp_rail_6"))
        and mark_audits["fp_rail_1_unmarked"]["unmarked_ok"]
        and gd_rejected
    )

    listing_text = Path(manifest["listing_md"]).read_text(encoding="utf-8")
    all_filenames_text = " ".join(Path(p["stl"]).name for p in manifest["parts"].values())
    all_plate_names = " ".join(
        pl["plate_name"]
        for pr in manifest["profiles"].values()
        for pl in pr["plates"]
    )
    combined_public_text = "\n".join([listing_text, all_filenames_text, all_plate_names, builder.LISTING_TITLE, " ".join(builder.LISTING_TAGS)])

    ip_hits = _scan_text_violations(combined_public_text, ALL_IP_BANNED)
    fw_hits = _scan_text_violations(combined_public_text, ALL_FIREWALL_BANNED)
    # Also ensure zero "GD monogram" or "CD3D" text leaks into public listing
    bad_mark_hits = _scan_text_violations(listing_text, ("cd3d", "gd monogram", "gd logo"))

    title_ok = bool(len(builder.LISTING_TITLE) <= 50 and builder.LISTING_TITLE.endswith("| GrimDad"))
    tags_ok = bool(
        len(builder.LISTING_TAGS) == 10
        and len(set(t.lower() for t in builder.LISTING_TAGS)) == 10
        and "grimdad" in [t.lower() for t in builder.LISTING_TAGS]
        and not any(t.lower() in BRAND_WASTE_TAGS for t in builder.LISTING_TAGS)
    )
    cat_ok = builder.LISTING_CATEGORY.lower() in VERIFIED_MW_CATEGORIES
    boost_ok = bool(builder.BOOST_ME_TITLE == "Boost Me" and 40 <= len(builder.BOOST_ME_MESSAGE) <= 500)
    excl_off_ok = "Exclusive Program:** **OFF**" in listing_text
    bom_ok = ("Bill of Materials" in listing_text) and ("0.0 g" in listing_text) and ("NONE" in listing_text)

    seo_checks = [title_ok, tags_ok, cat_ok, boost_ok, excl_off_ok, bom_ok]
    seo_frac = sum(1.0 for c in seo_checks if c) / len(seo_checks)

    p4_score = round(
        0.35 * (1.0 if all_marks_ok else 0.0)
        + 0.30 * (1.0 if (len(ip_hits) == 0 and len(fw_hits) == 0 and len(bad_mark_hits) == 0) else 0.0)
        + 0.35 * seo_frac,
        4,
    )

    total_score = round(25.0 * p1_score + 25.0 * p2_score + 25.0 * p3_score + 25.0 * p4_score, 3)

    floor_details = {
        "all_stls_0001": all_stls_0001,
        "all_medallions_in_spec": med_pass_frac == 1.0,
        "kinematic_dovetails_zero_clash": bool(kin_ring_ok and kin_fp_ok),
        "handling_stress_sf_pass": bool(handling_stress["control_ring_strut"]["pass"] and handling_stress["footprint_rail_6in"]["pass"]),
        "riser_coupler_zero_clash": riser_ok,
        "p2s_plate_audit_and_slicer_pass": bool(prof_p2s["plate_audit_passed"] and prof_p2s["slicer_ok"] and hyg_p2s["all_ok"]),
        "a1m_plate_audit_and_slicer_pass": bool(prof_a1m["plate_audit_passed"] and prof_a1m["slicer_ok"] and hyg_a1m["all_ok"]),
        "exact_dimensions_pass": bool(base_dim_ok and ring_dim_ok and all(fp_checks.values()) and fp_segments_a1m_ok),
        "full_grimdad_marks_and_zero_gd": all_marks_ok,
        "zero_ip_and_firewall_hits": bool(len(ip_hits) == 0 and len(fw_hits) == 0 and len(bad_mark_hits) == 0),
        "seo_listing_complete": all(seo_checks),
    }
    floor_pass = all(floor_details.values())

    report = {
        "composite_score": total_score,
        "floor_pass": floor_pass,
        "pillars": {
            "p1_no_ams_snap_inlay_and_dovetail_precision": p1_score,
            "p2_dual_p2s_a1m_standard_preset_slicer_score": p2_score,
            "p3_footprint_and_ring_dimensional_accuracy": p3_score,
            "p4_grimdad_mark_ip_firewall_and_seo_score": p4_score,
        },
        "floor_details": floor_details,
        "medallion_clearances": med_audits,
        "coupler_base_clash_mm3": round(coup_base_clash, 6),
        "riser_clashes_mm3": riser_clashes,
        "kinematic_dovetails": kin_audits,
        "handling_stress": handling_stress,
        "hygiene_3mf": {"p2s": hyg_p2s, "a1m": hyg_a1m},
        "watertight_stls": stl_wt_results,
        "footprint_checks": fp_checks,
        "grimdad_mark_audits": mark_audits,
        "ip_hits": ip_hits,
        "firewall_hits": fw_hits,
        "bad_mark_hits": bad_mark_hits,
    }
    out_json = staging_dir / "benchmark_report.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"composite_score": total_score, "floor_pass": floor_pass, "pillars": report["pillars"], "floor_details": floor_details}, indent=2))
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging-dir", type=Path, default=STAGING_DIR)
    ap.add_argument("--no-rebuild", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()
    rep = run_benchmark(args.staging_dir, rebuild=not args.no_rebuild, render_plate_audits=not args.no_render)
    return 0 if rep["floor_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
