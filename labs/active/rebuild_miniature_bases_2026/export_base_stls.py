#!/usr/bin/env python3
"""
Step 1: Export all individual base STLs directly from the untouched
`01_universal_miniature_bases2026.scad` generator (plus A1 Mini movement tray
STLs from `02_parametric_movement_trays.scad`), verifying watertightness,
triangle counts, and exact mm bounding boxes.
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import trimesh

from cosplaydad.config import find_drive_root

OPENSCAD_BIN = Path(r"C:\tools\OpenSCAD-2026.11.29-x86-64\openscad.com")
DRIVE_ROOT = find_drive_root()
SUITE_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
BASES_DIR = SUITE_DIR / "01_Universal_Miniature_Bases"
TRAYS_DIR = SUITE_DIR / "02_Parametric_Movement_Trays"

SCAD_BASES = BASES_DIR / "01_universal_miniature_bases2026.scad"
SCAD_TRAYS = TRAYS_DIR / "02_parametric_movement_trays.scad"

OUT_STL_DIR = BASES_DIR / "stls_rebuild_2026"
OUT_TRAY_STL_DIR = TRAYS_DIR / "stls_a1mini_2026"


def fmt_define(k: str, v) -> str:
    if isinstance(v, bool):
        return f"{k}={'true' if v else 'false'}"
    if isinstance(v, str):
        esc = v.replace("\\", "\\\\").replace('"', '\\"')
        return f'{k}="{esc}"'
    return f"{k}={v}"


def export_one(scad_path: Path, out_stl: Path, params: dict) -> dict:
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(OPENSCAD_BIN), "--backend=Manifold"]
    for k, v in params.items():
        cmd.extend(["-D", fmt_define(k, v)])
    cmd.extend(["-D", "cli_preview=true", "-o", str(out_stl), str(scad_path)])
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0 or not out_stl.exists() or out_stl.stat().st_size == 0:
        raise RuntimeError(f"OpenSCAD failed for {out_stl.name}: {(res.stderr or res.stdout)[-800:]}")
    m = trimesh.load(str(out_stl), force="mesh")
    ext = [round(float(x), 3) for x in m.extents]
    bmin = [round(float(x), 3) for x in m.bounds[0]]
    return {
        "file": out_stl.name,
        "path": str(out_stl),
        "bbox_mm": ext,
        "min_z": bmin[2],
        "tris": int(len(m.faces)),
        "watertight": bool(m.is_watertight),
        "volume_mm3": round(abs(float(m.volume)), 2),
        "params": params,
    }


def main() -> int:
    assert OPENSCAD_BIN.exists(), f"Missing OpenSCAD at {OPENSCAD_BIN}"
    assert SCAD_BASES.exists(), f"Missing SCAD at {SCAD_BASES}"

    # Generator defaults for standard ready-to-print plates:
    # Beveled rim, hollow underside, auto PEI orientation (flips flat-top upside-down on PEI!)
    base_defaults = {
        "quantity": 1,
        "fill_single_plate": False,
        "rim_style": "beveled",
        "hollow_underside": True,
        "print_orientation": "auto_pei",
        "magnet_pocket": "none",
        "weight_recess": "none",
        "tab_slot_style": "none",
        "firing_arcs": "none",
        "curve_resolution": 64,
    }

    jobs: list[tuple[Path, Path, dict]] = []

    # 1. Standard Round bases (Profiles A & B)
    for sz in ["25", "28.5", "32", "40", "50", "60", "65", "80", "90", "100", "130", "160"]:
        slug = sz.replace(".", "_")
        p = dict(base_defaults, base_shape="round", round_preset=sz)
        jobs.append((SCAD_BASES, OUT_STL_DIR / f"round_{slug}mm_beveled.stl", p))

    # 2. Standard Oval bases (Profiles C & D)
    for sz in ["60x35", "75x42", "90x52", "105x70", "120x92", "170x105"]:
        p = dict(base_defaults, base_shape="oval", oval_preset=sz)
        jobs.append((SCAD_BASES, OUT_STL_DIR / f"oval_{sz}mm_beveled.stl", p))

    # 3. Standard Square bases (Profiles C & D)
    for sz in ["20", "25", "30", "40", "50"]:
        p = dict(base_defaults, base_shape="square", square_preset=sz)
        jobs.append((SCAD_BASES, OUT_STL_DIR / f"square_{sz}mm_beveled.stl", p))

    # 4. Standard Hex base (Profiles C & D)
    jobs.append((
        SCAD_BASES,
        OUT_STL_DIR / "hex_32mm_beveled.stl",
        dict(base_defaults, base_shape="hex", hex_preset="32"),
    ))

    # 5. Magnet 5x2mm bases (Profile E: auto layout = 1 pocket <50mm, 2-4 pockets >=50mm)
    for sz in ["25", "28.5", "32", "40", "50", "60"]:
        slug = sz.replace(".", "_")
        p = dict(
            base_defaults,
            base_shape="round",
            round_preset=sz,
            magnet_pocket="5x2",
            magnet_layout="auto",
        )
        jobs.append((SCAD_BASES, OUT_STL_DIR / f"round_{slug}mm_mag5x2.stl", p))

    for sz in ["60x35", "90x52"]:
        p = dict(
            base_defaults,
            base_shape="oval",
            oval_preset=sz,
            magnet_pocket="5x2",
            magnet_layout="auto",
        )
        jobs.append((SCAD_BASES, OUT_STL_DIR / f"oval_{sz}mm_mag5x2.stl", p))

    # 6. Sampler 4 pieces (exact match to old 4-piece sampler, now last plate of Profile A)
    sampler_defs = [
        ("sampler_01_round_32mm_beveled.stl", dict(base_defaults, base_shape="round", round_preset="32", curve_resolution=80)),
        ("sampler_02_round_40mm_lipped_arcs.stl", dict(base_defaults, base_shape="round", round_preset="40", rim_style="lipped", firing_arcs="arc_90", curve_resolution=80)),
        ("sampler_03_round_50mm_magnet_penny.stl", dict(base_defaults, base_shape="round", round_preset="50", magnet_pocket="5x2", magnet_layout="auto", weight_recess="penny", curve_resolution=80)),
        ("sampler_04_hex_31_75mm_beveled.stl", dict(base_defaults, base_shape="hex", hex_preset="31.75", curve_resolution=80)),
    ]
    for fn, p in sampler_defs:
        jobs.append((SCAD_BASES, OUT_STL_DIR / fn, p))

    # 7. Feature render extra: 90x52 oval dual tab slot (upright for visual render)
    jobs.append((
        SCAD_BASES,
        OUT_STL_DIR / "feature_oval_90x52_dual_slot_upright.stl",
        dict(base_defaults, base_shape="oval", oval_preset="90x52", tab_slot_style="dual", print_orientation="upright", curve_resolution=80),
    ))

    # 8. Movement Trays A1 Mini proposal STLs (from untouched 02_parametric_movement_trays.scad)
    if SCAD_TRAYS.exists():
        tray_defs = [
            ("tray_32mm_round_5x2_grid.stl", dict(printer_bed_size="180x180", slot_shape="round", size_preset="r32", layout_mode="grid", tray_rows=2, tray_cols=5)),
            ("tray_25mm_round_5x2_grid_mag.stl", dict(printer_bed_size="180x180", slot_shape="round", size_preset="r25", layout_mode="grid", tray_rows=2, tray_cols=5, slot_magnets=True, corner_magnets=True)),
            ("tray_25mm_square_5x2_openback.stl", dict(printer_bed_size="180x180", slot_shape="square", size_preset="r25", layout_mode="grid", inner_divider_gap=0.0, rim_style="open_back", tray_rows=2, tray_cols=5)),
            ("tray_20mm_square_5x2_spaced25.stl", dict(printer_bed_size="180x180", slot_shape="square", size_preset="r20", layout_mode="spaced", coherency_gap=5.0, tray_rows=2, tray_cols=5)),
            ("tray_32mm_round_4x2_staggered.stl", dict(printer_bed_size="180x180", slot_shape="round", size_preset="r32", layout_mode="staggered", outer_contour_style="contoured", rim_style="finger_cutouts", tray_rows=2, tray_cols=4)),
        ]
        for fn, p in tray_defs:
            jobs.append((SCAD_TRAYS, OUT_TRAY_STL_DIR / fn, p))

    print(f"Exporting {len(jobs)} STLs via OpenSCAD Manifold...")
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(export_one, sc, out, pr): out.name for sc, out, pr in jobs}
        for f in as_completed(futs):
            r = f.result()
            results.append(r)
            wt_flag = "OK" if r["watertight"] else "NON-WT!"
            print(f"  [{wt_flag}] {r['file']:42s} | {r['bbox_mm']} mm | {r['tris']:5d} tris | vol={r['volume_mm3']:.0f} mm3")

    results.sort(key=lambda x: x["file"])
    bad = [r for r in results if not r["watertight"]]
    man_path = OUT_STL_DIR / "stl_export_manifest.json"
    man_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nDone: {len(results)} STLs exported ({len(bad)} non-watertight). Manifest -> {man_path}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
