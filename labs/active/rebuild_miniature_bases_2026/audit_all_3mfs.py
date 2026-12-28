#!/usr/bin/env python3
"""
Step 3: Run mandatory `cosplaydad.cad.plate_audit.audit_3mf` (0 failures!)
on ALL 5 rebuilt base .3mf profiles + the Movement Trays A1 Mini proposal .3mf,
plus verify pure Standard Bambu presets (zero custom presets, 0.20mm, 2 walls,
15% grid infill, 0 supports, no brim, Bambu PLA Basic Black, GFA00) and check
every 256mm object against P1S/X1C [0..18]x[0..28] bed_exclude_area.
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

from cosplaydad.cad import plate_audit
from cosplaydad.config import find_drive_root
from cosplaydad.publishing.reality_audit import parse_3mf_truth

DRIVE_ROOT = find_drive_root()
SUITE_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
BASES_DIR = SUITE_DIR / "01_Universal_Miniature_Bases"
TRAYS_DIR = SUITE_DIR / "02_Parametric_Movement_Trays"
MWR_DIR = BASES_DIR / "MakerWorld_Ready"
QA_DIR = BASES_DIR / "qa_plate_audits_2026"


def verify_standard_presets(tmf: Path, expected_bed: int) -> list[str]:
    errs: list[str] = []
    with zipfile.ZipFile(tmf, "r") as z:
        ps = json.loads(z.read("Metadata/project_settings.config").decode("utf-8"))
        tinfo = parse_3mf_truth(tmf)

    s = tinfo["summary"]
    if str(s["layer_height"]) != "0.2":
        errs.append(f"layer_height={s['layer_height']} != 0.2")
    if str(s["wall_loops"]) != "2":
        errs.append(f"wall_loops={s['wall_loops']} != 2")
    if str(s["sparse_infill_density"]) != "15%":
        errs.append(f"infill={s['sparse_infill_density']} != 15%")
    if str(s["sparse_infill_pattern"]).lower() != "grid":
        errs.append(f"infill_pattern={s['sparse_infill_pattern']} != grid")
    if str(s["enable_support"]) != "0":
        errs.append(f"enable_support={s['enable_support']} != 0")
    if str(s["global_brim_type"]) != "no_brim":
        errs.append(f"brim_type={s['global_brim_type']} != no_brim")

    exp_proc = "0.20mm Standard @BBL P2S" if expected_bed == 256 else "0.20mm Standard @BBL A1M"
    exp_fil = "Bambu PLA Basic @BBL P2S" if expected_bed == 256 else "Bambu PLA Basic @BBL A1M"
    if ps.get("print_settings_id") != exp_proc:
        errs.append(f"print_settings_id={ps.get('print_settings_id')} != {exp_proc}")
    if ps.get("filament_settings_id") != [exp_fil]:
        errs.append(f"filament_settings_id={ps.get('filament_settings_id')} != [{exp_fil}]")
    if ps.get("filament_vendor") != ["Bambu Lab"]:
        errs.append(f"filament_vendor={ps.get('filament_vendor')} != ['Bambu Lab']")
    if ps.get("filament_ids") != ["GFA00"]:
        errs.append(f"filament_ids={ps.get('filament_ids')} != ['GFA00']")
    if ps.get("filament_colour") != ["#000000"]:
        errs.append(f"filament_colour={ps.get('filament_colour')} != ['#000000']")

    return errs


def main() -> int:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    targets = [
        (MWR_DIR / "01_Profile_A_Round_Bases_Full_Plates_256mm.3mf", 256),
        (MWR_DIR / "02_Profile_B_Round_Bases_A1_Mini_180mm.3mf", 180),
        (MWR_DIR / "03_Profile_C_Oval_Square_Hex_Full_Plates_256mm.3mf", 256),
        (MWR_DIR / "04_Profile_D_Oval_Square_Hex_A1_Mini_180mm.3mf", 180),
        (MWR_DIR / "05_Profile_E_Magnet_Bases_5x2_Full_Plates_256mm.3mf", 256),
        (TRAYS_DIR / "02_movement_trays_a1_mini_proposal.3mf", 180),
    ]

    overall_fails: list[str] = []
    summary = []
    for tmf, bed in targets:
        assert tmf.exists(), f"Missing 3MF: {tmf}"
        preset_errs = verify_standard_presets(tmf, bed)
        if preset_errs:
            overall_fails.append(f"{tmf.name} PRESET ERRORS: {preset_errs}")
            print(f"[FAIL PRESET] {tmf.name}: {preset_errs}")
        else:
            print(f"[PASS PRESET] {tmf.name} (Standard BBL {bed}mm | 0.20mm | 2w | 15% grid | 0 sup | PLA Basic Black)")

        # Run canonical plate_audit (geometry checks + Blender 3D visual audit sheet!)
        rep = plate_audit.audit_3mf(tmf, out_dir=QA_DIR, allow_pip=False, render_3d=True)
        if not rep["passed"]:
            overall_fails.extend(f"{tmf.name}: {f}" for f in rep["failures"])
        summary.append({
            "file": tmf.name,
            "bed_mm": bed,
            "preset_ok": not preset_errs,
            "plate_audit_passed": rep["passed"],
            "plate_count": len(rep["plates"]),
            "total_objects": sum(len(p["objects"]) for p in rep["plates"]),
            "visual_audit_sheet": rep["visual_audit_sheet"],
            "failures": rep["failures"] + preset_errs,
        })

    out_json = QA_DIR / "all_3mf_audit_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n======================================================================")
    print(f"ALL 6 3MF AUDITS COMPLETE -> {out_json}")
    print(f"TOTAL FAILURES: {len(overall_fails)}")
    for f in overall_fails:
        print("  [FAIL]", f)
    return 1 if overall_fails else 0


if __name__ == "__main__":
    sys.exit(main())
