#!/usr/bin/env python3
"""
Cycle 5B: `FoldForge v2` Master `.3mf` Packer & Mandatory 3D Plate Auditor
=============================================================================
Packs ALL 8 print-ready Bambu Studio `.3mf` files with PLA Tough+ hardened slicer overrides
(`3 wall loops`, `10% Gyroid` infill, `precise_outer_wall=1`, `0.20mm Standard`, `enable_support=0`,
`no_brim` — NEVER `2w / 8% Lightning`!):
  - 6x 1-Plate Bambu Lab P2S `.3mf` (`V2_01`..`V2_06`: hinged ruin + balcony + snap-in shutters)
  - 1x 3-Plate Footprint Mats P2S `.3mf` (`12"x6"`, `11.5"x7"`, `6"x4"`)
  - 1x Multi-Plate Bambu Lab A1 Mini (`180x180 mm`) `.3mf` (ALL Footprints + ALL 15 Snap-In Shutters!)

Runs mandatory `plate_audit.audit_3mf(..., render_3d=True)` on EVERY `.3mf` (`0` failures required!).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import trimesh

import cosplaydad  # noqa: F401
from cosplaydad.cad import plate_audit
from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.config import find_drive_root

OUT_ROOT = find_drive_root() / "Grim Dark" / "13_Cycle5_FoldForge_v2_BattleForged_Table"
OUT_3MF_DIR = OUT_ROOT / "00_Print_Ready_3MFs"
ROT_TMP_DIR = OUT_3MF_DIR / "_rotated_bed_stls"
OUT_3MF_DIR.mkdir(parents=True, exist_ok=True)
ROT_TMP_DIR.mkdir(parents=True, exist_ok=True)

# Hardened PLA Tough+ 245 C overrides for foldable hinged ruins!
TOUGH_FOLDABLE_OV: Dict[str, str] = {
    "brim_type": "no_brim",
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_density": "10%",
    "sparse_infill_pattern": "gyroid",
    "precise_outer_wall": "1",
}

TOUGH_MAT_OV: Dict[str, str] = {
    "brim_type": "no_brim",
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "precise_outer_wall": "1",
}

KIT_SLUGS = [
    ("V2_01", "v2_01_gothic_corner_ruin"),
    ("V2_02", "v2_02_cathedral_transept_accordion"),
    ("V2_03", "v2_03_reactor_corner_bunker"),
    ("V2_04", "v2_04_urban_brick_corner"),
    ("V2_05", "v2_05_brutalist_flak_redoubt"),
    ("V2_06", "v2_06_barricade_defense_chain"),
]


def _find_latest_summary(kdir: Path) -> Tuple[Path, Dict[str, Any]]:
    rounds = sorted(
        [d for d in kdir.iterdir() if d.is_dir() and d.name.startswith("r") and d.name[1:].isdigit()],
        key=lambda d: int(d.name[1:]),
        reverse=True,
    )
    for rdir in rounds:
        sums = list(rdir.glob("*_summary.json"))
        if sums:
            data = json.loads(sums[0].read_text(encoding="utf-8"))
            if data.get("pass"):
                return rdir, data
    raise FileNotFoundError(f"No PASS summary found in {kdir}")


def _maybe_rotate_stl(stl_p: Path, tag: str, rot_z: float) -> Path:
    if abs(rot_z) < 0.5:
        return stl_p
    tm = trimesh.load_mesh(str(stl_p), force="mesh", process=False)
    tm.apply_transform(trimesh.transformations.rotation_matrix(math.radians(rot_z), [0, 0, 1]))
    tm.vertices[:, 2] -= tm.vertices[:, 2].min()
    out_p = ROT_TMP_DIR / f"{tag}_rot{int(round(rot_z))}.stl"
    tm.export(str(out_p))
    return out_p


def _pack_a1_mini_3mf(plates, filaments, out_path: Path, title: str) -> Path:
    """
    Pack an authentic `180x180x180 mm` Bambu Lab A1 Mini `.3mf` using the native builder
    (overrides `printable_area`, `printable_height`, and `printer_model` cleanly!).
    """
    import sys, zipfile
    from cosplaydad.config import find_workspace_root
    fr_dir = find_workspace_root() / "scripts" / "franchises"
    if str(fr_dir) not in sys.path:
        sys.path.insert(0, str(fr_dir))
    import build_mw100_bambu_3mf as bm

    # Temporarily patch module bed constants safely inside this isolated process for A1 Mini!
    orig_w, orig_h, orig_z, orig_p = bm.BED_W, bm.BED_H, bm.BED_Z, bm.PLATE_PITCH
    bm.BED_W, bm.BED_H, bm.BED_Z, bm.PLATE_PITCH = 180.0, 180.0, 180.0, 216.0
    try:
        proj_ov = {
            "printable_area": ["0x0", "180x0", "180x180", "0x180"],
            "printable_height": "180",
            "print_settings_id": "0.20mm Standard @BBL A1M",
            "layer_height": "0.2",
            "initial_layer_print_height": "0.2",
            "wall_loops": "3",
            "sparse_infill_density": "15%",
            "sparse_infill_pattern": "gyroid",
            "precise_outer_wall": "1",
        }
        bm.build_native_multiplate_3mf(plates, filaments, out_path, title, project_overrides=proj_ov)
    finally:
        bm.BED_W, bm.BED_H, bm.BED_Z, bm.PLATE_PITCH = orig_w, orig_h, orig_z, orig_p

    # Double-check saved bed dimensions
    with zipfile.ZipFile(out_path, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert ps["printable_area"] == ["0x0", "180x0", "180x180", "0x180"], ps["printable_area"]
    return out_path


def main() -> int:
    manifest: Dict[str, Any] = {"p2s_kits": [], "mats_p2s": None, "a1m_bundle": None, "all_passed": True}
    all_shutter_stls: List[Tuple[str, Path]] = []

    print("=== 1. Packing & 3D-Auditing All 6 Individual 1-Plate P2S `.3mf` Files (3w/10% Gyroid) ===")
    for kid, slug in KIT_SLUGS:
        rdir, summary = _find_latest_summary(OUT_ROOT / slug)
        indiv = summary["individual_stls"]
        layout = summary["plate_fit"]["layout"]
        color = summary["color"]

        raw_objs = []
        min_x, max_x, min_y, max_y = 999.0, -999.0, 999.0, -999.0
        for it in layout:
            nm = it["name"]
            stl_p = _maybe_rotate_stl(Path(indiv[nm]), f"{kid}_{nm}", float(it.get("rot_z", 0.0)))
            tm = trimesh.load_mesh(str(stl_p), force="mesh", process=False)
            hx, hy = float(tm.extents[0]) * 0.5, float(tm.extents[1]) * 0.5
            cx, cy = float(it["cx"]), float(it["cy"])
            min_x, max_x = min(min_x, cx - hx), max(max_x, cx + hx)
            min_y, max_y = min(min_y, cy - hy), max(max_y, cy + hy)
            raw_objs.append((stl_p, nm, cx, cy))

        # Re-center exact layout bounds onto (128.0, 128.0) so rounding/rotations never kiss [0..256]!
        off_x = 128.0 - 0.5 * (min_x + max_x)
        off_y = 128.0 - 0.5 * (min_y + max_y)
        objs = [
            (stl_p, nm, round(cx + off_x, 2), round(cy + off_y, 2), dict(TOUGH_FOLDABLE_OV), 1, color)
            for stl_p, nm, cx, cy in raw_objs
        ]

        for sk in summary["shutter_keys"]:
            all_shutter_stls.append((sk, Path(indiv[sk])))

        out_3mf = OUT_3MF_DIR / f"{kid}_{slug}_1Plate_P2S.3mf"
        pack_plates(
            [(f"Plate 1 - {kid} {summary['title']}", color, 1, objs)],
            filaments=[color],
            out_path=out_3mf,
            title=f"{kid} {summary['title']} (1-Plate PIP PLA Tough+)",
            run_audit=False,
            project_overrides={"precise_outer_wall": "1", "wall_loops": "3", "sparse_infill_density": "10%", "sparse_infill_pattern": "gyroid"},
            quality="standard_020",
        )
        res = plate_audit.audit_3mf(out_3mf, out_dir=OUT_3MF_DIR, allow_pip=True, render_3d=True)
        if not res["passed"]:
            manifest["all_passed"] = False
            raise RuntimeError(f"Plate audit FAILED for {out_3mf.name}: {res['failures']}")

        manifest["p2s_kits"].append({
            "kit_id": kid,
            "slug": slug,
            "title": summary["title"],
            "round": summary["round"],
            "tmf": str(out_3mf),
            "plate_audit_3d": res["visual_audit_sheet"],
            "pla_g": summary["total_pla_g"],
            "n_parts": len(objs),
            "passed": res["passed"],
        })
        print(f"  [PASS] {out_3mf.name} ({len(objs)}pc, {summary['total_pla_g']}g)")

    # 2. Pack Universal Thin Interlocking Footprint Mats (3-Plate P2S `.3mf`)
    print("\n=== 2. Packing & 3D-Auditing Footprint Mats (3-Plate P2S `.3mf`) ===")
    mats_dir = OUT_ROOT / "00_Footprint_Mats"
    mats_rep = json.loads((mats_dir / "footprint_mats_report.json").read_text(encoding="utf-8"))
    mat_col = "#50555E"

    p1_12x6 = mats_rep["mats"]["FP_12x6"]["parts"]
    p2_115 = mats_rep["mats"]["FP_11p5x7"]["parts"]
    p3_6x4 = mats_rep["mats"]["FP_6x4"]["parts"]

    # Rotate 12x6 halves 90 deg if side-by-side (`160.4 x 152.4` -> `2 x 152.4` > `256`!! Put on 2 plates on A1 Mini; on P2S rotate? Wait: 2 halves each ~152x152 don't fit ONE 256 plate -> give each half its own plate OR 2 plates!)
    # Check exact dims: half_L = [160.4, 152.4], half_R = [152.4, 152.4] -> 2x152.4 = 304.8 > 256!
    # So P2S Footprint Mats `.3mf` has 4 crisp plates: P1=12x6_L+6x4(wait 152+101=253 tight, keep separate!), P1=12x6_L, P2=12x6_R, P3=11.5x7_Q1+Q2? Wait: 154+89=243! P3=Q1_BL+Q3_TL, P4=Q2_BR+Q4_TR, P5=6x4!
    mats_p2s_plates = [
        ("Plate 1 - 12x6 Half L", mat_col, 1, [
            (Path(p1_12x6["fp_12x6_half_L"]["stl"]), "fp_12x6_half_L", 128.0, 128.0, dict(TOUGH_MAT_OV), 1, mat_col),
        ]),
        ("Plate 2 - 12x6 Half R", mat_col, 1, [
            (Path(p1_12x6["fp_12x6_half_R"]["stl"]), "fp_12x6_half_R", 128.0, 128.0, dict(TOUGH_MAT_OV), 1, mat_col),
        ]),
        ("Plate 3 - 11.5x7 Q1 BL & Q3 TL", mat_col, 1, [
            (Path(p2_115["fp_11p5x7_Q1_BL"]["stl"]), "fp_11p5x7_Q1_BL", 128.0, 74.0, dict(TOUGH_MAT_OV), 1, mat_col),
            (Path(p2_115["fp_11p5x7_Q3_TL"]["stl"]), "fp_11p5x7_Q3_TL", 128.0, 182.0, dict(TOUGH_MAT_OV), 1, mat_col),
        ]),
        ("Plate 4 - 11.5x7 Q2 BR & Q4 TR", mat_col, 1, [
            (Path(p2_115["fp_11p5x7_Q2_BR"]["stl"]), "fp_11p5x7_Q2_BR", 128.0, 74.0, dict(TOUGH_MAT_OV), 1, mat_col),
            (Path(p2_115["fp_11p5x7_Q4_TR"]["stl"]), "fp_11p5x7_Q4_TR", 128.0, 182.0, dict(TOUGH_MAT_OV), 1, mat_col),
        ]),
        ("Plate 5 - 6x4 Single", mat_col, 1, [
            (Path(p3_6x4["fp_6x4_single"]["stl"]), "fp_6x4_single", 128.0, 128.0, dict(TOUGH_MAT_OV), 1, mat_col),
        ]),
    ]
    mats_3mf = OUT_3MF_DIR / "FoldForge_v2_Footprint_Mats_12x6_11p5x7_6x4_P2S.3mf"
    pack_plates(
        mats_p2s_plates,
        filaments=[mat_col],
        out_path=mats_3mf,
        title="FoldForge v2 Interlocking Footprint Mats (12x6 11.5x7 6x4)",
        run_audit=False,
        project_overrides={"precise_outer_wall": "1", "wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid"},
        quality="standard_020",
    )
    res_m = plate_audit.audit_3mf(mats_3mf, out_dir=OUT_3MF_DIR, allow_pip=False, render_3d=True)
    if not res_m["passed"]:
        manifest["all_passed"] = False
        raise RuntimeError(f"Mats P2S audit FAILED: {res_m['failures']}")
    manifest["mats_p2s"] = {"tmf": str(mats_3mf), "plate_audit_3d": res_m["visual_audit_sheet"], "passed": True}

    # 3. Pack Genuine Bambu Lab A1 Mini (`180x180 mm`) Footprints + ALL 15 Shutters Bundle `.3mf`!
    print("\n=== 3. Packing & 3D-Auditing A1 Mini (`180x180 mm`) Footprints + ALL Shutters `.3mf` ===")
    # Grid-pack all 15 flat shutters cleanly onto ONE single 180x180 mm A1 Mini plate!
    sh_items = []
    cx, cy, row_h = 12.0, 12.0, 0.0
    for idx, (sk, sp) in enumerate(all_shutter_stls):
        tm = trimesh.load_mesh(str(sp), force="mesh", process=False)
        dx, dy = float(tm.extents[0]), float(tm.extents[1])
        # Keep portrait orientation compact
        if cx + dx > 170.0:
            cx = 12.0
            cy += row_h + 5.0
            row_h = 0.0
        sh_items.append((sp, f"{sk}_{idx+1}", cx + dx * 0.5, cy + dy * 0.5, dict(TOUGH_MAT_OV), 1, "#8A8D93"))
        cx += dx + 4.5
        row_h = max(row_h, dy)
    # Recompute exact centered bounds via actual extents!
    min_x, max_x, min_y, max_y = 999.0, -999.0, 999.0, -999.0
    sh_ext = []
    for sp, nm, x, y, ov, slot, col in sh_items:
        tm = trimesh.load_mesh(str(sp), force="mesh", process=False)
        hx, hy = float(tm.extents[0]) * 0.5, float(tm.extents[1]) * 0.5
        min_x, max_x = min(min_x, x - hx), max(max_x, x + hx)
        min_y, max_y = min(min_y, y - hy), max(max_y, y + hy)
        sh_ext.append((sp, nm, x, y, ov, slot, col))
    off_x = 90.0 - 0.5 * (min_x + max_x)
    off_y = 90.0 - 0.5 * (min_y + max_y)
    sh_centered = []
    for sp, nm, x, y, ov, slot, col in sh_ext:
        sh_centered.append((sp, nm, round(x + off_x, 2), round(y + off_y, 2), ov, slot, col))

    a1m_plates = [
        ("Plate 1 - 12x6 Half L", mat_col, 1, [(Path(p1_12x6["fp_12x6_half_L"]["stl"]), "fp_12x6_half_L", 90.0, 90.0, dict(TOUGH_MAT_OV), 1, mat_col)]),
        ("Plate 2 - 12x6 Half R", mat_col, 1, [(Path(p1_12x6["fp_12x6_half_R"]["stl"]), "fp_12x6_half_R", 90.0, 90.0, dict(TOUGH_MAT_OV), 1, mat_col)]),
        ("Plate 3 - 11.5x7 Q1 BL", mat_col, 1, [(Path(p2_115["fp_11p5x7_Q1_BL"]["stl"]), "fp_11p5x7_Q1_BL", 90.0, 90.0, dict(TOUGH_MAT_OV), 1, mat_col)]),
        ("Plate 4 - 11.5x7 Q2 BR", mat_col, 1, [(Path(p2_115["fp_11p5x7_Q2_BR"]["stl"]), "fp_11p5x7_Q2_BR", 90.0, 90.0, dict(TOUGH_MAT_OV), 1, mat_col)]),
        ("Plate 5 - 11.5x7 Q3 TL", mat_col, 1, [(Path(p2_115["fp_11p5x7_Q3_TL"]["stl"]), "fp_11p5x7_Q3_TL", 90.0, 90.0, dict(TOUGH_MAT_OV), 1, mat_col)]),
        ("Plate 6 - 11.5x7 Q4 TR", mat_col, 1, [(Path(p2_115["fp_11p5x7_Q4_TR"]["stl"]), "fp_11p5x7_Q4_TR", 90.0, 90.0, dict(TOUGH_MAT_OV), 1, mat_col)]),
        ("Plate 7 - 6x4 Single", mat_col, 1, [(Path(p3_6x4["fp_6x4_single"]["stl"]), "fp_6x4_single", 90.0, 90.0, dict(TOUGH_MAT_OV), 1, mat_col)]),
        ("Plate 8 - All 15 Snap-In Shutters", "#8A8D93", 2, sh_centered),
    ]
    a1m_3mf = OUT_3MF_DIR / "FoldForge_v2_Footprints_And_All_Shutters_A1Mini.3mf"
    _pack_a1_mini_3mf(
        a1m_plates,
        filaments=[mat_col, "#8A8D93"],
        out_path=a1m_3mf,
        title="FoldForge v2 Footprints and 15 Shutters (A1 Mini)",
    )
    res_a1 = plate_audit.audit_3mf(a1m_3mf, out_dir=OUT_3MF_DIR, allow_pip=False, render_3d=True)
    if not res_a1["passed"]:
        manifest["all_passed"] = False
        raise RuntimeError(f"A1 Mini audit FAILED: {res_a1['failures']}")
    manifest["a1m_bundle"] = {"tmf": str(a1m_3mf), "plate_audit_3d": res_a1["visual_audit_sheet"], "passed": True}

    (OUT_3MF_DIR / "foldforge_v2_3mf_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n=== ALL 8 `.3mf` FILES PACKED & 3D-AUDITED (0 FAILURES) -> {OUT_3MF_DIR} ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
