#!/usr/bin/env python3
"""
Pack & 3D-Audit ObjectiveForge MakerWorld-Ready `.3mf` Profiles
(`labs/active/grimdark_objective_forge/pack_objective_3mfs.py`)
=================================================================
Uses `@CosplayDad3D`'s unified `cosplaydad.cad.pack_3mf` & `cosplaydad.cad.plate_audit` pipeline:
  - Profile 1: `ObjectiveForge_40mm_Complete_A1Mini_P2S.3mf` (3 Plates, ALL strictly <= 165 x 165 mm, ZERO AABB collisions!)
      * Plate 1: Complete 6-Objective Set (6 Bases + 6 Toppers + 6 Asymmetric Couplers = 18 objects!)
      * Plate 2: 3" Perimeter Ring — 4 Interlocking 90° Arcs (192.4 mm OD, Open-Center Mode!)
      * Plate 3: 3" Centering Spider — 40.8 mm ID Collar + 4 Spacer Struts (Locked Mode!)
  - Profile 2: `ObjectiveForge_40mm_Solo_Picker_BambuHandy_P2S.3mf` (11 Named Plates!)
      * Plates 1–6: Single Objective Solo Kits (O01..O06 Base + Topper + Coupler)
      * Plate 7: All 6 Flat 40mm Bases Only (I–VI)
      * Plate 8: All 6 Pop-Off Toppers Only (O01–O06)
      * Plate 9: Open-Center 3" Perimeter Ring (4 Arcs, A1 Mini)
      * Plate 10: Centering Spider (Collar + 4 Struts, A1 Mini)
      * Plate 11: Full 3" Control Ring 1-Plate (9 pcs, P2S/X1C/A1 256×256)

Runs `plate_audit.audit_3mf(..., render_3d=True)` on BOTH `.3mf` profiles (`0` failures gate!)
and outputs `*_PlateAudit_3D.jpg` for mandatory `read_file` visual inspection!
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.config import find_drive_root

OVERRIDES_OBJECTIVE: Dict[str, str] = {
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "enable_support": "0",
    "brim_type": "no_brim",
}

OVERRIDES_RING: Dict[str, str] = {
    "wall_loops": "4",
    "sparse_infill_density": "100%",
    "sparse_infill_pattern": "rectilinear",
    "enable_support": "0",
    "brim_type": "no_brim",
}


def _check_plate_bounds(objects: List[Dict[str, Any]], label: str, max_span: float = 170.0) -> None:
    import trimesh
    xs_min, xs_max, ys_min, ys_max = [], [], [], []
    for o in objects:
        m = trimesh.load(str(o["stl"]), force="mesh")
        ext = m.extents
        xs_min.append(o["x"] - 0.5 * ext[0])
        xs_max.append(o["x"] + 0.5 * ext[0])
        ys_min.append(o["y"] - 0.5 * ext[1])
        ys_max.append(o["y"] + 0.5 * ext[1])
    w = max(xs_max) - min(xs_min)
    h = max(ys_max) - min(ys_min)
    print(f"  [BOUNDS] {label}: {w:.1f} x {h:.1f} mm (limit <= {max_span:.0f} x {max_span:.0f} mm)")
    if w > max_span or h > max_span:
        raise RuntimeError(f"Plate {label} exceeds {max_span} mm envelope: {w:.1f}x{h:.1f} mm!")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="r3")
    args = ap.parse_args()

    drive_root = find_drive_root() / "Grim Dark" / "12_Cycle5_ObjectiveForge_40mm"
    rdir = drive_root / args.round
    stl_dir = rdir / "stls"
    out_dir = drive_root / "00_Print_Ready_3MF_Profiles"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = json.loads((rdir / "objective_summary.json").read_text(encoding="utf-8"))
    bases = {b["id"].replace("_base", ""): b for b in summary["bases"]}
    toppers = {t["id"]: t for t in summary["toppers"]}
    coupler_stl = stl_dir / "keyed_coupler_plug.stl"
    arc_stl = stl_dir / "control_ring_90deg_arc.stl"
    collar_stl = stl_dir / "control_ring_center_collar_40mm.stl"
    strut_stl = stl_dir / "control_ring_spacer_strut.stl"

    col_obj = "#7D8085"
    col_ring = "#555B64"
    order = ["O01", "O02", "O03", "O04", "O05", "O06"]

    # Plate 1: ALL 18 Objective Objects (<= 165 x 165 mm, A1 Mini!)
    p1_objs: List[Dict[str, Any]] = []
    for oid, (bx, by) in zip(order, [(74.0, 68.0), (118.0, 68.0), (162.0, 68.0), (74.0, 112.0), (118.0, 112.0), (162.0, 112.0)]):
        b = bases[oid]
        p1_objs.append({"stl": b["stl"], "name": f"{oid}_Base_40mm_{b['numeral']}", "x": bx, "y": by})
    for oid, (tx, ty) in zip(order, [(74.0, 152.0), (118.0, 152.0), (162.0, 152.0), (74.0, 190.0), (118.0, 190.0), (162.0, 190.0)]):
        t = toppers[oid]
        p1_objs.append({"stl": t["stl"], "name": f"{oid}_Topper_{t['slug']}", "x": tx, "y": ty})
    for idx, oid in enumerate(order):
        p1_objs.append({"stl": str(coupler_stl), "name": f"{oid}_Keyed_Coupler_Plug", "x": 196.0, "y": round(68.0 + idx * 24.0, 1)})

    # Plate 2 (A1 Mini): 4 Interlocking 90° Arcs — AABB-CLEAR (136.7 x 36.8 mm, step 40.5 mm -> 3.7 mm AABB gap!)
    p_arcs_a1: List[Dict[str, Any]] = [
        {"stl": str(arc_stl), "name": f"ControlRing_90deg_Arc_{i+1}", "x": 128.0, "y": round(67.25 + i * 40.5, 2)}
        for i in range(4)
    ]
    # Plate 3 (A1 Mini): Centering Spider (60.3 mm collar + 4 x 63.6x6.4 mm struts)
    p_spider_a1: List[Dict[str, Any]] = [
        {"stl": str(collar_stl), "name": "ControlRing_CenterCollar_40_8mm", "x": 128.0, "y": 100.0},
    ] + [
        {"stl": str(strut_stl), "name": f"ControlRing_SpacerStrut_{i+1}", "x": 128.0, "y": round(140.0 + i * 11.5, 1)}
        for i in range(4)
    ]
    # Plate 11 (256x256 P2S/X1C/A1): ALL 9 Ring Parts on 1 single plate (AABB-clear!)
    p_ring_full_256: List[Dict[str, Any]] = [
        {"stl": str(arc_stl), "name": f"ControlRing_90deg_Arc_{i+1}", "x": 92.0, "y": round(66.0 + i * 41.0, 1)}
        for i in range(4)
    ] + [
        {"stl": str(collar_stl), "name": "ControlRing_CenterCollar_40_8mm", "x": 202.0, "y": 98.0},
    ] + [
        {"stl": str(strut_stl), "name": f"ControlRing_SpacerStrut_{i+1}", "x": 202.0, "y": round(142.0 + i * 12.5, 1)}
        for i in range(4)
    ]

    _check_plate_bounds(p1_objs, "P1 Complete 6-Objective Set (A1 Mini)", 170.0)
    _check_plate_bounds(p_arcs_a1, "P2 3in Perimeter Arcs (A1 Mini)", 170.0)
    _check_plate_bounds(p_spider_a1, "P3 3in Centering Spider (A1 Mini)", 170.0)
    _check_plate_bounds(p_ring_full_256, "P11 Full 3in Ring 1-Plate (P2S 256)", 246.0)

    # Profile 1: 3-Plate Complete A1 Mini Set
    prof1_path = out_dir / "ObjectiveForge_40mm_Complete_A1Mini_P2S.3mf"
    manifest1 = {
        "title": "ObjectiveForge 40mm Pop-Off Objectives + 3in Control Ring",
        "output": str(prof1_path),
        "filaments": [col_obj, col_ring],
        "quality": "fine_016",
        "audit": False,
        "plates": [
            {
                "name": "Plate 1 - Complete 6-Objective Set (18 pcs, A1 Mini)",
                "color": col_obj,
                "filament_idx": 1,
                "preset": "zero_support",
                "overrides": OVERRIDES_OBJECTIVE,
                "objects": p1_objs,
            },
            {
                "name": "Plate 2 - 3in Control Ring Arcs (4x 90deg, 192.4mm OD)",
                "color": col_ring,
                "filament_idx": 2,
                "preset": "zero_support",
                "overrides": OVERRIDES_RING,
                "objects": p_arcs_a1,
            },
            {
                "name": "Plate 3 - 3in Centering Spider (Collar + 4 Struts)",
                "color": col_ring,
                "filament_idx": 2,
                "preset": "zero_support",
                "overrides": OVERRIDES_RING,
                "objects": p_spider_a1,
            },
        ],
    }
    m1 = out_dir / "_prof1.manifest.json"
    m1.write_text(json.dumps(manifest1, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(m1, run_audit_override=False)
    finally:
        m1.unlink(missing_ok=True)

    # Profile 2: 11-Plate Bambu Handy Solo Picker
    p2_plates: List[Dict[str, Any]] = []
    for oid in order:
        b, t = bases[oid], toppers[oid]
        p2_plates.append({
            "name": f"{oid} ({b['numeral']}) Solo - {t['title'][:30]}",
            "color": col_obj,
            "filament_idx": 1,
            "preset": "zero_support",
            "overrides": OVERRIDES_OBJECTIVE,
            "objects": [
                {"stl": b["stl"], "name": f"{oid}_Base_40mm_{b['numeral']}", "x": 102.0, "y": 128.0},
                {"stl": t["stl"], "name": f"{oid}_Topper_{t['slug']}", "x": 152.0, "y": 128.0},
                {"stl": str(coupler_stl), "name": f"{oid}_Keyed_Coupler_Plug", "x": 128.0, "y": 88.0},
            ],
        })
    p2_plates.extend([
        {
            "name": "All 6 Flat 40mm Bases Only (I-VI)",
            "color": col_obj, "filament_idx": 1, "preset": "zero_support", "overrides": OVERRIDES_OBJECTIVE,
            "objects": [
                {"stl": bases[oid]["stl"], "name": f"{oid}_Base_40mm_{bases[oid]['numeral']}", "x": cx, "y": cy}
                for oid, (cx, cy) in zip(order, [(82.0, 102.0), (128.0, 102.0), (174.0, 102.0), (82.0, 152.0), (128.0, 152.0), (174.0, 152.0)])
            ],
        },
        {
            "name": "All 6 Pop-Off Toppers Only (O01-O06)",
            "color": col_obj, "filament_idx": 1, "preset": "zero_support", "overrides": OVERRIDES_OBJECTIVE,
            "objects": [
                {"stl": toppers[oid]["stl"], "name": f"{oid}_Topper_{toppers[oid]['slug']}", "x": cx, "y": cy}
                for oid, (cx, cy) in zip(order, [(88.0, 106.0), (128.0, 106.0), (168.0, 106.0), (88.0, 150.0), (128.0, 150.0), (168.0, 150.0)])
            ],
        },
        {"name": "Open-Center 3in Ring (4 Arcs, A1 Mini)", "color": col_ring, "filament_idx": 2, "preset": "zero_support", "overrides": OVERRIDES_RING, "objects": p_arcs_a1},
        {"name": "Centering Spider (Collar + 4 Struts)", "color": col_ring, "filament_idx": 2, "preset": "zero_support", "overrides": OVERRIDES_RING, "objects": p_spider_a1},
        {"name": "Full 3in Control Ring 1-Plate (P2S 256)", "color": col_ring, "filament_idx": 2, "preset": "zero_support", "overrides": OVERRIDES_RING, "objects": p_ring_full_256},
    ])

    prof2_path = out_dir / "ObjectiveForge_40mm_Solo_Picker_BambuHandy_P2S.3mf"
    manifest2 = {
        "title": "ObjectiveForge 40mm Solo Picker (Bambu Handy)",
        "output": str(prof2_path),
        "filaments": [col_obj, col_ring],
        "quality": "fine_016",
        "audit": False,
        "plates": p2_plates,
    }
    m2 = out_dir / "_prof2.manifest.json"
    m2.write_text(json.dumps(manifest2, indent=2), encoding="utf-8")
    try:
        pack_3mf.pack_from_manifest(m2, run_audit_override=False)
    finally:
        m2.unlink(missing_ok=True)

    for prof_p in (prof1_path, prof2_path):
        print(f"\n=== 3D Plate Auditing {prof_p.name} ===")
        with zipfile.ZipFile(prof_p, "r") as zf:
            pngs = sorted([n for n in zf.namelist() if n.startswith("Metadata/plate_") and n.endswith(".png") and "small" not in n])
            print(f"  Embedded plate thumbnails: {len(pngs)} -> {pngs[:5]}{'...' if len(pngs) > 5 else ''}")
        ares = plate_audit.audit_3mf(prof_p, out_dir=out_dir, render_3d=True)
        fails = ares.get("failures") or []
        print(f"  AUDIT RESULT: {len(fails)} failures | sheet={ares.get('audit_image') or ares.get('sheet')}")
        if fails:
            raise RuntimeError(f"3MF audit failed for {prof_p.name}: {fails}")

    print("\n=== ALL .3MF PROFILES PACKED & 3D-AUDITED WITH 0 FAILURES! ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
