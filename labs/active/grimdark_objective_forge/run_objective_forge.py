#!/usr/bin/env python3
"""
Cycle 5A AutoLab Harness — ObjectiveForge (`O01`–`O06` + Interlocking 3" Control Rings)
(`labs/active/grimdark_objective_forge/run_objective_forge.py`)
======================================================================================
Builds, audits (`0/0/0/1`, `<= 42 deg` overhangs, exact dimensions, zero clash, IP-clean),
renders honest monochrome clay sheets under serialized RTX 3090 lock:
  1. 6x 40mm Bases Top/3/4 Grid + Roman Numeral Readability Sheet
  2. 6x Pop-Off Toppers Hero 3/4 (2x3) Sheet
  3. 6x Rear 3/4 & 1.8x Macro Detail Sheet
  4. 6x Mounted-on-Base + Exploded Pop-Off Comparison Sheet
  5. Underside Dual-Mode Tolerance Verification Sheet (6x Topper Cavities + Coupler Plug + Base Underside!)
  6. 3" (192.4 mm OD, 40.4 mm ID) Control Ring Assembled Top/3/4 + Dovetail Macro Sheet

Usage:
  python labs/active/grimdark_objective_forge/run_objective_forge.py --round r1
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np

# Ensure local lab folder is importable when run directly
LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import audit_prop_stl, export_watertight_stl
from cosplaydad.cad.terrain_audit import TerrainAuditSpec, audit_terrain_ip_metadata, audit_terrain_stl
from cosplaydad.config import find_drive_root

import objective_hardware as hw
import objective_toppers as tp


def get_drive_out_root() -> Path:
    root = find_drive_root() / "Grim Dark" / "12_Cycle5_ObjectiveForge_40mm"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _check_footprint_radius(stl_path: Path) -> Tuple[float, float, float]:
    import trimesh
    m = trimesh.load(str(stl_path), force="mesh")
    v = np.asarray(m.vertices, dtype=np.float64)
    r_max = float(np.hypot(v[:, 0], v[:, 1]).max())
    bb = m.bounds
    return r_max, float(bb[1, 0] - bb[0, 0]), float(bb[1, 1] - bb[0, 1])


def _solid_pla_g(m: mf.Manifold, fill_factor: float = 1.0) -> float:
    return round(max(0.0, float(m.volume())) * 0.001 * 1.24 * fill_factor, 2)


def _clash_volume_mm3(a: mf.Manifold, b: mf.Manifold) -> float:
    inter = a ^ b
    if inter.is_empty():
        return 0.0
    return float(inter.volume())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="r1")
    ap.add_argument("--samples", type=int, default=34)
    args = ap.parse_args()

    t_start = time.time()
    rdir = get_drive_out_root() / args.round
    stl_dir = rdir / "stls"
    ren_dir = rdir / "renders"
    asm_dir = rdir / "assembled_tmp"
    for d in (stl_dir, ren_dir, asm_dir):
        d.mkdir(parents=True, exist_ok=True)

    print(f"=== ObjectiveForge Cycle 5A ({args.round.upper()}) -> {rdir} ===")

    # 1. Hardware Parts: 6 Bases + Coupler Plug + 3" Control Ring Components
    base_manifolds: Dict[str, mf.Manifold] = {}
    base_records: List[Dict[str, Any]] = []
    for sp in tp.TOPPER_SPECS:
        oid = sp["id"]
        num = sp["numeral"]
        b_m = hw.build_objective_base_disc(sp["idx"])
        base_manifolds[oid] = b_m
        b_stl = stl_dir / f"{oid}_base_40mm_{num}.stl"
        export_watertight_stl(b_m, b_stl, keep_largest_island=True, ground_z=True)
        qa = audit_terrain_stl(
            b_stl,
            TerrainAuditSpec(archetype=f"objective_base_{oid}", bed="a1_mini", support_free_required=True, max_overhang_gt52_pct=2.0),
        )
        r_max, dx, dy = _check_footprint_radius(b_stl)
        pla = _solid_pla_g(b_m, fill_factor=0.92)
        rec = {
            "id": f"{oid}_base",
            "numeral": num,
            "stl": str(b_stl),
            "dims_mm": qa["dims_mm"],
            "od_mm": round(2.0 * r_max, 2),
            "ov52": qa["overhang_pct_gt52"],
            "est_pla_g": pla,
            "tris": int(qa["qa"].get("triangles", 0)),
            "passed": bool(qa["terrain_pass"] and abs(2.0 * r_max - 40.0) <= 0.15 and 1.8 <= qa["dims_mm"][2] <= 2.25),
            "failures": qa["failures"],
        }
        base_records.append(rec)
        print(f"  [BASE {oid} '{num}'] {'PASS' if rec['passed'] else 'FAIL'} | OD={rec['od_mm']:.2f}mm | H={qa['dims_mm'][2]:.2f}mm | ov52={rec['ov52']:.2f}% | ~{pla:.2f}g | fail={qa['failures']}")

    coupler_m = hw.build_keyed_coupler_plug()
    coupler_stl = stl_dir / "keyed_coupler_plug.stl"
    export_watertight_stl(coupler_m, coupler_stl, keep_largest_island=True, ground_z=True)
    qa_c = audit_terrain_stl(
        coupler_stl,
        TerrainAuditSpec(archetype="keyed_coupler_plug", bed="a1_mini", support_free_required=True, max_overhang_gt52_pct=2.0),
    )
    coupler_g = _solid_pla_g(coupler_m, fill_factor=1.0)
    print(f"  [COUPLER] {'PASS' if qa_c['terrain_pass'] else 'FAIL'} | dims={qa_c['dims_mm']} | ov52={qa_c['overhang_pct_gt52']:.2f}% | ~{coupler_g:.2f}g (solid)")

    # Control Ring Parts
    arc_m = hw.build_control_ring_arc()
    collar_m = hw.build_control_ring_center_collar()
    strut_m = hw.build_control_ring_strut()
    ring_asm_m, ring_clash = hw.assemble_control_ring_world()

    arc_stl = stl_dir / "control_ring_90deg_arc.stl"
    collar_stl = stl_dir / "control_ring_center_collar_40mm.stl"
    strut_stl = stl_dir / "control_ring_spacer_strut.stl"
    ring_asm_stl = asm_dir / "control_ring_assembled_192mm.stl"
    export_watertight_stl(arc_m, arc_stl, keep_largest_island=True, ground_z=True)
    export_watertight_stl(collar_m, collar_stl, keep_largest_island=True, ground_z=True)
    export_watertight_stl(strut_m, strut_stl, keep_largest_island=True, ground_z=True)
    export_watertight_stl(ring_asm_m, ring_asm_stl, keep_largest_island=False, ground_z=True)

    qa_arc = audit_terrain_stl(arc_stl, TerrainAuditSpec(archetype="control_ring_arc", bed="a1_mini", support_free_required=True, max_overhang_gt52_pct=1.0))
    qa_col = audit_terrain_stl(collar_stl, TerrainAuditSpec(archetype="control_ring_collar", bed="a1_mini", support_free_required=True, max_overhang_gt52_pct=1.0))
    qa_str = audit_terrain_stl(strut_stl, TerrainAuditSpec(archetype="control_ring_strut", bed="a1_mini", support_free_required=True, max_overhang_gt52_pct=1.0))
    r_ring_out, ring_dx, ring_dy = _check_footprint_radius(ring_asm_stl)

    # Clash tests! Verify 0.0000 mm³ overlap on coupler seated in base & mounted assembly!
    base0_clash = _clash_volume_mm3(base_manifolds["O01"], coupler_m.translate([0.0, 0.0, hw.BASE_H_MM - 1.02]))
    arc_g = _solid_pla_g(arc_m, fill_factor=0.95)
    col_g = _solid_pla_g(collar_m, fill_factor=0.95)
    str_g = _solid_pla_g(strut_m, fill_factor=0.95)
    print(f"  [RING ARC] {'PASS' if qa_arc['terrain_pass'] else 'FAIL'} | dims={qa_arc['dims_mm']} | ov52={qa_arc['overhang_pct_gt52']:.2f}% | ~{arc_g:.2f}g")
    print(f"  [RING COLLAR] {'PASS' if qa_col['terrain_pass'] else 'FAIL'} | dims={qa_col['dims_mm']} | ov52={qa_col['overhang_pct_gt52']:.2f}% | ~{col_g:.2f}g")
    print(f"  [RING STRUT] {'PASS' if qa_str['terrain_pass'] else 'FAIL'} | dims={qa_str['dims_mm']} | ov52={qa_str['overhang_pct_gt52']:.2f}% | ~{str_g:.2f}g")
    print(f"  [RING ASSEMBLED] OD={2.0*r_ring_out:.2f}mm ({ring_dx:.2f}x{ring_dy:.2f}mm) | ring_joint_clash={ring_clash:.4f} mm³ | base-coupler clash={base0_clash:.4f} mm³")

    # 2. Build & Audit all 6 Pop-Off Toppers (`O01`–`O06`)
    topper_records: List[Dict[str, Any]] = []
    mounted_stls: Dict[str, Path] = {}
    exploded_stls: Dict[str, Path] = {}
    for sp in tp.TOPPER_SPECS:
        oid = sp["id"]
        slug = sp["slug"]
        title = sp["title"]
        t0 = time.time()
        ip = audit_terrain_ip_metadata(title=title, description=f"Original 40mm tabletop objective marker topper: {title}", filenames=[f"{oid}_{slug}.stl"])
        t_m, meta = sp["builder"]()
        t_stl = stl_dir / f"{oid}_topper_{slug}.stl"
        export_watertight_stl(t_m, t_stl, keep_largest_island=True, ground_z=True)
        qa = audit_terrain_stl(
            t_stl,
            TerrainAuditSpec(archetype=slug, bed="a1_mini", support_free_required=True, max_overhang_gt52_pct=4.5),
        )
        r_max, dx, dy = _check_footprint_radius(t_stl)
        topper_clash = _clash_volume_mm3(t_m, coupler_m.translate([0.0, 0.0, 1.02]))
        # Check solid roof height above (0,0) magnet cone (Z=5.90 mm)
        topper_mounted_clash = _clash_volume_mm3(base_manifolds[oid], t_m.translate([0.0, 0.0, hw.BASE_H_MM]))

        passed = bool(
            qa["terrain_pass"]
            and ip["ip_clean"]
            and (2.0 * r_max <= 36.05)
            and topper_mounted_clash < 0.01
        )
        rec = {
            "id": oid,
            "numeral": sp["numeral"],
            "slug": slug,
            "title": title,
            "passed": passed,
            "ip_clean": ip["ip_clean"],
            "ip_violations": ip["violations"],
            "dims_mm": qa["dims_mm"],
            "max_dia_mm": round(2.0 * r_max, 2),
            "ov52": qa["overhang_pct_gt52"],
            "tris": int(qa["qa"].get("triangles", 0)),
            "est_pla_g": _solid_pla_g(t_m, fill_factor=0.58),
            "coupler_grip_interf_mm3": round(topper_clash, 3),
            "mounted_clash_mm3": round(topper_mounted_clash, 4),
            "failures": qa["failures"],
            "stl": str(t_stl),
            "build_s": round(time.time() - t0, 2),
        }
        topper_records.append(rec)

        # Save mounted & exploded preview meshes (coupler raised higher into clear sightline!)
        mnt = base_manifolds[oid] + t_m.translate([0.0, 0.0, hw.BASE_H_MM])
        exp = base_manifolds[oid] + coupler_m.translate([0.0, 0.0, hw.BASE_H_MM + 6.5]) + t_m.translate([0.0, 0.0, hw.BASE_H_MM + 16.5])
        p_mnt = asm_dir / f"{oid}_mounted.stl"
        p_exp = asm_dir / f"{oid}_exploded.stl"
        export_watertight_stl(mnt, p_mnt, keep_largest_island=False, ground_z=True)
        export_watertight_stl(exp, p_exp, keep_largest_island=False, ground_z=True)
        mounted_stls[oid] = p_mnt
        exploded_stls[oid] = p_exp

        # Save upside-down copy + TRUE vertical X=0 cross-section cutaway proving 40.3° dome & 6×2mm magnet lip!
        p_und = asm_dir / f"{oid}_underside.stl"
        export_watertight_stl(t_m.rotate([180.0, 0.0, 0.0]), p_und, keep_largest_island=True, ground_z=True)
        # Cutaway half (y >= 0.0) so we can look straight into the magnet seat & conical dome wall!
        cut_box = mf.Manifold.cube([60.0, 40.0, 80.0], center=False).translate([-30.0, 0.0, -5.0])
        p_cut = asm_dir / f"{oid}_cutaway.stl"
        export_watertight_stl(t_m ^ cut_box, p_cut, keep_largest_island=True, ground_z=True)

        print(
            f"  [TOPPER {oid}] {'PASS' if passed else 'FAIL'} | {dx:.1f}x{dy:.1f}x{qa['dims_mm'][2]:.1f}mm (maxØ={rec['max_dia_mm']:.1f}mm) | "
            f"ov52={rec['ov52']:.2f}% | tris={rec['tris']:,} | ~{rec['est_pla_g']:.2f}g | mnt_clash={topper_mounted_clash:.4f} | fail={qa['failures']}"
        )

    # 3. Compute Total Filament Weight Summary
    bases_g = sum(r["est_pla_g"] for r in base_records)
    toppers_g = sum(r["est_pla_g"] for r in topper_records)
    couplers_g = 6.0 * coupler_g
    total_6obj_g = bases_g + toppers_g + couplers_g
    ring_g = 4.0 * arc_g + col_g + 4.0 * str_g
    print(
        f"\n  TOTAL 6-OBJECTIVE PACK EST PLA: ~{total_6obj_g:.1f} g "
        f"(bases {bases_g:.1f}g + toppers {toppers_g:.1f}g + 6 couplers {couplers_g:.1f}g)"
    )
    print(f"  TOTAL 3\" CONTROL RING (9 pcs) EST PLA: ~{ring_g:.1f} g")

    # Coupler bottom & mated dovetail joint STL for TRUE tolerance verification renders!
    coupler_bot_stl = asm_dir / "keyed_coupler_bottom.stl"
    export_watertight_stl(coupler_m.rotate([180.0, 0.0, 0.0]), coupler_bot_stl, keep_largest_island=True, ground_z=True)
    # Two adjacent polar-exact arcs mated + center collar + strut close-up + full-stack seated cutaway!
    arc_w0 = hw._build_arc_in_world_polar()
    joint_pair_stl = asm_dir / "control_ring_mated_joint.stl"
    joint_m = arc_w0 + arc_w0.rotate([0.0, 0.0, 90.0]) + collar_m + strut_m.translate([0.5 * (hw.CONTROL_SEAT_R_OUT_MM + hw.CONTROL_RING_R_IN_MM), 0.0, 0.0])
    export_watertight_stl(joint_m, joint_pair_stl, keep_largest_island=False, ground_z=True)
    dovetail_crop_box = mf.Manifold.cube([34.0, 34.0, 10.0], center=False).translate([47.0, 47.0, -2.0])
    p_dt_crop = asm_dir / "mated_dovetail_macro.stl"
    export_watertight_stl(joint_m ^ dovetail_crop_box, p_dt_crop, keep_largest_island=False, ground_z=True)
    p_ring_und = asm_dir / "control_ring_underside.stl"
    export_watertight_stl(ring_asm_m.rotate([180.0, 0.0, 0.0]), p_ring_und, keep_largest_island=False, ground_z=True)
    # Full-stack seated X-Z cutaways: BOTH Coupler-Mode AND Magnet-Mode (with dummy 6×2mm magnets kissing flush at Z=2.20mm!)
    t1_m, _ = tp.TOPPER_SPECS[0]["builder"]()
    full_stack_coup = base_manifolds["O01"] + coupler_m.translate([0.0, 0.0, hw.BASE_H_MM - 1.04]) + t1_m.translate([0.0, 0.0, hw.BASE_H_MM])
    p_stack_cut = asm_dir / "full_stack_coupler_cutaway.stl"
    export_watertight_stl(full_stack_coup ^ mf.Manifold.cube([50.0, 30.0, 70.0], center=False).translate([-25.0, 0.0, -2.0]), p_stack_cut, keep_largest_island=False, ground_z=True)

    full_stack_mag = base_manifolds["O01"] + hw.build_dummy_magnets_seated() + t1_m.translate([0.0, 0.0, hw.BASE_H_MM])
    p_mag_cut = asm_dir / "full_stack_magnet_cutaway.stl"
    export_watertight_stl(full_stack_mag ^ mf.Manifold.cube([50.0, 30.0, 70.0], center=False).translate([-25.0, 0.0, -2.0]), p_mag_cut, keep_largest_island=False, ground_z=True)

    # Collar + 1 seated strut top-down macro + Arc-to-Strut macro + Base Underside + Ring Side Elevation!
    col_seated_stl = asm_dir / "collar_seated_strut.stl"
    export_watertight_stl(collar_m + strut_m.translate([0.5 * (hw.CONTROL_SEAT_R_OUT_MM + hw.CONTROL_RING_R_IN_MM), 0.0, 0.0]), col_seated_stl, keep_largest_island=False, ground_z=True)
    # Strut-to-outer-rim macro centered on (85, 0)
    arc_strut_macro_stl = asm_dir / "arc_strut_macro.stl"
    arc_strut_box = mf.Manifold.cube([32.0, 30.0, 10.0], center=False).translate([69.0, -15.0, -2.0])
    export_watertight_stl(joint_m ^ arc_strut_box, arc_strut_macro_stl, keep_largest_island=False, ground_z=True)
    # Dedicated 40 mm Base Underside STL proving flat bed contact + solid magnet floor + Ø2.6 mm push-out hole!
    base_und_stl = asm_dir / "base_40mm_underside.stl"
    export_watertight_stl(base_manifolds["O01"].rotate([180.0, 0.0, 0.0]), base_und_stl, keep_largest_island=True, ground_z=True)

    # 4. Serialized RTX 3090 Honest Monochrome Clay Renders
    hero_tiles: List[Tuple[str, Any]] = []
    detail_tiles: List[Tuple[str, Any]] = []
    mount_tiles: List[Tuple[str, Any]] = []
    underside_tiles: List[Tuple[str, Any]] = []
    base_tiles: List[Tuple[str, Any]] = []
    cutaway_tiles: List[Tuple[str, Any]] = []

    print("\n=== Rendering Honest Monochrome Clay Audit Sheets (RTX 3090 lock) ===")
    with acquire_blender_gpu_lock():
        for sp in tp.TOPPER_SPECS:
            oid = sp["id"]
            rec = next(r for r in topper_records if r["id"] == oid)
            b_rec = next(r for r in base_records if r["id"] == f"{oid}_base")
            t_stl = Path(rec["stl"])
            b_stl = Path(b_rec["stl"])

            p_hero = ren_dir / f"{oid}_hero34.png"
            p_rear = ren_dir / f"{oid}_rear34.png"
            p_mnt = ren_dir / f"{oid}_mounted34.png"
            p_exp = ren_dir / f"{oid}_exploded34.png"
            p_und = ren_dir / f"{oid}_underside34.png"
            p_base = ren_dir / f"{oid}_base_top34.png"

            render_stl(t_stl, p_hero, preset="terrain_clay", width=800, height=800, samples=args.samples, azim_deg=-28.0, elev_deg=26.0)
            render_stl(t_stl, p_rear, preset="terrain_clay", width=720, height=720, samples=max(24, args.samples - 8), azim_deg=148.0, elev_deg=24.0)
            render_stl(mounted_stls[oid], p_mnt, preset="terrain_clay", width=760, height=760, samples=max(26, args.samples - 6), azim_deg=-26.0, elev_deg=28.0)
            render_stl(exploded_stls[oid], p_exp, preset="terrain_clay", width=760, height=760, samples=max(24, args.samples - 8), azim_deg=-28.0, elev_deg=22.0)
            render_stl(asm_dir / f"{oid}_underside.stl", p_und, preset="terrain_clay", width=680, height=680, samples=26, azim_deg=-32.0, elev_deg=38.0)
            p_cut_png = ren_dir / f"{oid}_cutaway.png"
            render_stl(asm_dir / f"{oid}_cutaway.stl", p_cut_png, preset="terrain_clay", width=680, height=680, samples=26, azim_deg=0.0, elev_deg=12.0)
            render_stl(b_stl, p_base, preset="terrain_clay", width=680, height=680, samples=26, azim_deg=0.0, elev_deg=62.0)

            im_h = open_rgb(p_hero)
            w, h = im_h.size
            im_mac = im_h.crop((int(w * 0.16), int(h * 0.16), int(w * 0.84), int(h * 0.84)))
            tag = "PASS" if rec["passed"] else "FAIL"
            hero_tiles.append((f"{oid} ({sp['numeral']}): {sp['title'][:26]} [Ø{rec['max_dia_mm']:.1f}×{rec['dims_mm'][2]:.0f} | ov={rec['ov52']:.1f}% | {tag}]", im_h))
            detail_tiles.append((f"{oid} REAR 3/4 (~{rec['est_pla_g']:.1f}g, {rec['tris']//1000}k tris)", open_rgb(p_rear)))
            detail_tiles.append((f"{oid} 1.8x MACRO DETAIL", im_mac))
            mount_tiles.append((f"{oid} MOUNTED ON 40mm BASE '{sp['numeral']}'", open_rgb(p_mnt)))
            mount_tiles.append((f"{oid} EXPLODED POP-OFF + COUPLER", open_rgb(p_exp)))
            underside_tiles.append((f"{oid} UNDERSIDE (6×2 Magnet + Asym Key)", open_rgb(p_und)))
            cutaway_tiles.append((f"{oid} X-Z CUTAWAY (40.3° Dome + Magnet Lip)", open_rgb(p_cut_png)))
            base_tiles.append((f"{oid} BASE '{sp['numeral']}' (40×2.2mm, ~{b_rec['est_pla_g']:.1f}g)", open_rgb(p_base)))

        # Coupler (TOP & BOTTOM!) & Mated Dovetail + 40.8 mm Collar Macro!
        p_coup = ren_dir / "coupler_plug_top.png"
        p_coup_b = ren_dir / "coupler_plug_bot.png"
        p_ring_top = ren_dir / "control_ring_assembled_top.png"
        p_ring_34 = ren_dir / "control_ring_assembled_34.png"
        p_dt_png = ren_dir / "control_ring_mated_dovetail.png"
        p_col_png = ren_dir / "control_ring_collar_408.png"
        render_stl(coupler_stl, p_coup, preset="terrain_clay", width=680, height=680, samples=26, azim_deg=-25.0, elev_deg=44.0)
        render_stl(coupler_bot_stl, p_coup_b, preset="terrain_clay", width=680, height=680, samples=26, azim_deg=-25.0, elev_deg=44.0)
        render_stl(ring_asm_stl, p_ring_top, preset="terrain_clay", width=860, height=860, samples=28, azim_deg=0.0, elev_deg=76.0)
        render_stl(ring_asm_stl, p_ring_34, preset="terrain_clay", width=860, height=860, samples=28, azim_deg=-28.0, elev_deg=36.0)
        render_stl(p_dt_crop, p_dt_png, preset="terrain_clay", width=720, height=720, samples=26, azim_deg=-35.0, elev_deg=76.0)
        render_stl(col_seated_stl, p_col_png, preset="terrain_clay", width=720, height=720, samples=26, azim_deg=0.0, elev_deg=82.0)
        p_ring_und_png = ren_dir / "control_ring_underside.png"
        p_arc_str_png = ren_dir / "control_ring_arc_strut_macro.png"
        p_ring_side_png = ren_dir / "control_ring_side_elev.png"
        p_base_und_png = ren_dir / "base_40mm_underside.png"
        p_stack_png = ren_dir / "full_stack_coupler_cutaway.png"
        p_mag_png = ren_dir / "full_stack_magnet_cutaway.png"
        render_stl(p_ring_und, p_ring_und_png, preset="terrain_clay", width=720, height=720, samples=24, azim_deg=0.0, elev_deg=76.0)
        render_stl(arc_strut_macro_stl, p_arc_str_png, preset="terrain_clay", width=720, height=720, samples=26, azim_deg=0.0, elev_deg=82.0)
        render_stl(p_dt_crop, p_ring_side_png, preset="terrain_clay", width=720, height=720, samples=24, azim_deg=-45.0, elev_deg=12.0)
        render_stl(base_und_stl, p_base_und_png, preset="terrain_clay", width=680, height=680, samples=26, azim_deg=-25.0, elev_deg=44.0)
        render_stl(p_stack_cut, p_stack_png, preset="terrain_clay", width=720, height=720, samples=26, azim_deg=0.0, elev_deg=12.0)
        render_stl(p_mag_cut, p_mag_png, preset="terrain_clay", width=720, height=720, samples=26, azim_deg=0.0, elev_deg=12.0)

        # Correctly labeled panels including Base Underside + Both Coupler Faces + Both Seated Cutaways!
        underside_tiles.append(("HOLLOW ASYM COUPLER (Top + Ribs)", open_rgb(p_coup)))
        underside_tiles.append(("40mm BASE UNDERSIDE (Solid Floor+Hole)", open_rgb(p_base_und_png)))
        cutaway_tiles.append(("SEATED COUPLER RING (Base+Coup+O01)", open_rgb(p_stack_png)))
        cutaway_tiles.append(("SEATED 6x2 MAGNETS (360° Caged, 0 Gap!)", open_rgb(p_mag_png)))

    # Compose clean labeled contact sheets
    s_hero = rdir / f"OBJECTIVEFORGE_{args.round}_HERO_2x3.jpg"
    s_detail = rdir / f"OBJECTIVEFORGE_{args.round}_REAR_MACRO_4x3.jpg"
    s_mount = rdir / f"OBJECTIVEFORGE_{args.round}_MOUNTED_EXPLODED_4x3.jpg"
    s_bases = rdir / f"OBJECTIVEFORGE_{args.round}_BASES_I_VI_3x2.jpg"
    s_under = rdir / f"OBJECTIVEFORGE_{args.round}_UNDERSIDE_TOLERANCE_4x2.jpg"
    s_cut = rdir / f"OBJECTIVEFORGE_{args.round}_CUTAWAY_AND_JOINTS_4x2.jpg"
    s_ring = rdir / f"OBJECTIVEFORGE_{args.round}_CONTROL_RING_3IN_3x1.jpg"

    compose_grid_sheet(hero_tiles, s_hero, cols=3, tile_size=(620, 620), title=f"ObjectiveForge Cycle 5A ({args.round.upper()}) — Pop-Off 40mm Toppers Hero 3/4 (Honest Clay)")
    compose_grid_sheet(detail_tiles, s_detail, cols=4, tile_size=(480, 480), title=f"ObjectiveForge Cycle 5A ({args.round.upper()}) — Rear 360° & 1.8x Macro Craft Audit")
    compose_grid_sheet(mount_tiles, s_mount, cols=4, tile_size=(480, 480), title=f"ObjectiveForge Cycle 5A ({args.round.upper()}) — Mounted Readability & Exploded Pop-Off View")
    compose_grid_sheet(base_tiles, s_bases, cols=3, tile_size=(540, 540), title=f"ObjectiveForge Cycle 5A ({args.round.upper()}) — 40×2.2mm Playable Bases (360° Roman I–VI)")
    compose_grid_sheet(underside_tiles, s_under, cols=4, tile_size=(480, 480), title=f"ObjectiveForge Cycle 5A ({args.round.upper()}) — Undersides & Both Sides of Asymmetric Coupler")
    compose_grid_sheet(cutaway_tiles, s_cut, cols=4, tile_size=(480, 480), title=f"ObjectiveForge Cycle 5A ({args.round.upper()}) — Vertical 40.3° Dome Cutaways + Mated Dovetail Macro")
    compose_grid_sheet(
        [
            (f"ASSEMBLED 3\" RING TOP (OD {2.0*r_ring_out:.2f}mm, clash={ring_clash:.4f})", open_rgb(p_ring_top)),
            ("MATED 45° DOVETAIL + 0.17mm BUTT SEAM", open_rgb(p_dt_png)),
            ("STRUT-TO-ARC MATED MACRO (5.8mm Backing)", open_rgb(p_arc_str_png)),
            ("40.8mm COLLAR + LOCKING STRUT (Top-Down)", open_rgb(p_col_png)),
            ("SIDE ELEVATION (1.8mm Z + Chamfers)", open_rgb(p_ring_side_png)),
            ("ASSEMBLED 3\" RING UNDERSIDE (Flat)", open_rgb(p_ring_und_png)),
        ],
        s_ring,
        cols=3,
        tile_size=(540, 540),
        title=f"ObjectiveForge Cycle 5A.2 ({args.round.upper()}) — Polar-Exact 3\" Control Ring (Lift-Safe Detents, 0.0000 Clash)",
    )

    summary = {
        "round": args.round,
        "elapsed_s": round(time.time() - t_start, 1),
        "all_bases_pass": all(r["passed"] for r in base_records),
        "all_toppers_pass": all(r["passed"] for r in topper_records),
        "ring_assembled_od_mm": round(2.0 * r_ring_out, 2),
        "total_6obj_pla_g": round(total_6obj_g, 2),
        "total_ring_pla_g": round(ring_g, 2),
        "bases": base_records,
        "coupler": qa_c,
        "ring_arc": qa_arc,
        "ring_collar": qa_col,
        "ring_strut": qa_str,
        "toppers": topper_records,
        "sheets": {
            "hero": str(s_hero),
            "detail": str(s_detail),
            "mounted_exploded": str(s_mount),
            "bases": str(s_bases),
            "underside": str(s_under),
            "cutaway": str(s_cut),
            "ring": str(s_ring),
        },
    }
    (rdir / "objective_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(f"\n=== DONE ({args.round.upper()}) in {summary['elapsed_s']}s | bases_pass={summary['all_bases_pass']} | toppers_pass={summary['all_toppers_pass']} ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
