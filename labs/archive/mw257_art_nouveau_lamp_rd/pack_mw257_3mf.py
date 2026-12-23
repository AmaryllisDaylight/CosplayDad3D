#!/usr/bin/env python3
"""
Stage MW_257 final STLs into Google Drive (`04_MakerWorld_Models/MW_257_...`),
pack the verified Zero-AMS 5-Plate Native Bambu Studio `.3mf` via `cosplaydad.cad.pack_3mf`,
and execute the mandatory 3D Build-Plate Orientation & Separate-Object QA Gate (`cd3d qa`).
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_drive_root

MODEL_SLUG = "MW_257_Art_Nouveau_Twin_Ribbon_Lotus_Lamp_MH001"
LAB_OUT = Path(__file__).resolve().parent / "out_v3"


def main() -> int:
    drive_root = find_drive_root()
    model_dir = drive_root / "04_MakerWorld_Models" / MODEL_SLUG
    stl_dst = model_dir / "05_Final_STL_Under500k"
    prof_dst = model_dir / "06_Bambu_3MF_Profile"
    stl_dst.mkdir(parents=True, exist_ok=True)
    prof_dst.mkdir(parents=True, exist_ok=True)

    # 1. Stage all 14 final watertight printable STLs + QA_REPORT.json
    src_stls = sorted((LAB_OUT / "stls_printable").glob("*.stl"))
    if len(src_stls) != 14:
        raise RuntimeError(f"Expected 14 printable STLs in {LAB_OUT / 'stls_printable'}, found {len(src_stls)}")
    for s in src_stls:
        shutil.copy2(s, stl_dst / s.name)
    shutil.copy2(LAB_OUT / "QA_REPORT_v3.json", model_dir / "QA_REPORT.json")

    # Also copy canonical CAD recipe into generators/viral_makerworld_suite/
    canon_script = WORKSPACE_ROOT / "generators" / "viral_makerworld_suite" / "build_mw257_art_nouveau_lamp.py"
    shutil.copy2(Path(__file__).resolve().parent / "build_mw257_lamp.py", canon_script)

    def _p(name: str) -> Path:
        p = stl_dst / f"{name}_mm.stl"
        if not p.is_file():
            raise FileNotFoundError(p)
        return p

    # Exact Bambu Studio per-object overrides (100% honest, zero-support, true 4-wall 0%-infill optical diffuser!)
    ov_bronze_020 = {
        "layer_height": "0.20",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "wall_generator": "arachne",
        "brim_type": "no_brim",
        "enable_support": "0",
    }
    ov_bronze_016 = {
        "layer_height": "0.16",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "wall_generator": "arachne",
        "brim_type": "no_brim",
        "enable_support": "0",
    }
    ov_brass_016 = {
        "layer_height": "0.16",
        "wall_loops": "3",
        "sparse_infill_density": "20%",
        "sparse_infill_pattern": "gyroid",
        "wall_generator": "arachne",
        "brim_type": "no_brim",
        "enable_support": "0",
    }
    ov_optical_shade = {
        "layer_height": "0.16",
        "wall_loops": "4",
        "sparse_infill_density": "0%",
        "wall_generator": "arachne",
        "brim_type": "outer_only",
        "brim_width": "5",
        "enable_support": "0",
    }
    ov_optical_dewdrop = {
        "layer_height": "0.16",
        "wall_loops": "4",
        "sparse_infill_density": "0%",
        "wall_generator": "arachne",
        "brim_type": "outer_only",
        "brim_width": "5",
        "enable_support": "0",
    }
    ov_tealight = {
        "layer_height": "0.20",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "brim_type": "no_brim",
        "enable_support": "0",
    }

    COL_BRONZE = "#4E4335"
    COL_ALABASTER = "#F5EFE4"
    filaments = [COL_BRONZE, COL_ALABASTER]

    plates = [
        (
            "Plate 1 - Bronze Leaf-Dish Base & 6-Sepal Calyx Crown",
            COL_BRONZE,
            1,
            [
                (_p("Part_01_Leaf_Dish_Pedestal_Base"), "Part_01_Leaf_Dish_Pedestal_Base", 128.0, 81.0, ov_bronze_020, 1, COL_BRONZE),
                (_p("Part_03_Art_Nouveau_Calyx_Crown"), "Part_03_Art_Nouveau_Calyx_Crown", 128.0, 206.0, ov_bronze_016, 1, COL_BRONZE),
            ],
        ),
        (
            "Plate 2 - Bronze Arch Left, Crown Scrolls & Lock Keys",
            COL_BRONZE,
            1,
            [
                (_p("Part_02A_Twin_Ribbon_Arch_Left"), "Part_02A_Twin_Ribbon_Arch_Left", 176.0, 128.0, ov_bronze_016, 1, COL_BRONZE),
                (_p("Part_04E1_Crown_Scroll_Left"), "Part_04E1_Crown_Scroll_Left", 52.0, 82.0, ov_bronze_016, 1, COL_BRONZE),
                (_p("Part_04E2_Crown_Scroll_Right"), "Part_04E2_Crown_Scroll_Right", 52.0, 134.0, ov_bronze_016, 1, COL_BRONZE),
                (_p("Part_04D_Arch_Lock_Biscuit"), "Part_04D_Arch_Lock_Biscuit_1", 52.0, 174.0, ov_bronze_016, 1, COL_BRONZE),
                (_p("Part_04D_Arch_Lock_Biscuit"), "Part_04D_Arch_Lock_Biscuit_2", 52.0, 194.0, ov_bronze_016, 1, COL_BRONZE),
                (_p("Part_04D_Arch_Lock_Biscuit"), "Part_04D_Arch_Lock_Biscuit_3", 52.0, 214.0, ov_bronze_016, 1, COL_BRONZE),
            ],
        ),
        (
            "Plate 3 - Bronze Arch Right Half",
            COL_BRONZE,
            1,
            [
                (_p("Part_02B_Twin_Ribbon_Arch_Right"), "Part_02B_Twin_Ribbon_Arch_Right", 128.0, 128.0, ov_bronze_016, 1, COL_BRONZE),
            ],
        ),
        (
            "Plate 4 - Satin Brass Collars & 3D Lotus Bud Scroll",
            COL_ALABASTER,
            2,
            [
                (_p("Part_04A_Lower_Node_Collar"), "Part_04A_Lower_Node_Collar", 88.0, 88.0, ov_brass_016, 2, COL_ALABASTER),
                (_p("Part_04B_Upper_Node_Collar"), "Part_04B_Upper_Node_Collar", 168.0, 88.0, ov_brass_016, 2, COL_ALABASTER),
                (_p("Part_04C1_Lotus_Bud_Scroll_Left"), "Part_04C1_Lotus_Bud_Scroll_Left", 84.0, 168.0, ov_brass_016, 2, COL_ALABASTER),
                (_p("Part_04C2_Lotus_Bud_Scroll_Right"), "Part_04C2_Lotus_Bud_Scroll_Right", 172.0, 168.0, ov_brass_016, 2, COL_ALABASTER),
            ],
        ),
        (
            "Plate 5 - Warm Alabaster Lotus Shade, Dewdrop Core & Tea-Light Ring",
            COL_ALABASTER,
            2,
            [
                (_p("Part_06_Double_Whorl_Lotus_Shade"), "Part_06_Double_Whorl_Lotus_Shade", 94.0, 128.0, ov_optical_shade, 2, COL_ALABASTER),
                (_p("Part_05_Optical_Reflector_Dewdrop_Core"), "Part_05_Optical_Reflector_Dewdrop_Core", 212.0, 168.0, ov_optical_dewdrop, 2, COL_ALABASTER),
                (_p("Part_07_Cordless_Tealight_Adapter"), "Part_07_Cordless_Tealight_Adapter", 212.0, 86.0, ov_tealight, 2, COL_ALABASTER),
            ],
        ),
    ]

    out_3mf = prof_dst / f"{MODEL_SLUG}.3mf"
    print(f"[MW_257] Packing native 5-plate Bambu Studio .3mf -> {out_3mf}")
    pack_3mf.pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=out_3mf,
        title="MW_257 Art Nouveau Twin-Ribbon Lotus Lamp (MH001)",
        run_audit=False,
    )

    # Run mandatory 3D Build-Plate Orientation & Visual Sign-Off Audit under GPU lock!
    print("[MW_257] Running Mandatory 3D Build-Plate Audit (`plate_audit.audit_3mf`)...")
    with acquire_blender_gpu_lock():
        res = plate_audit.audit_3mf(out_3mf, out_dir=prof_dst)
    print("[MW_257] 3MF Audit Result:", json.dumps(res, indent=2) if isinstance(res, dict) else res)
    if isinstance(res, dict) and res.get("failures"):
        return 1
    if isinstance(res, int) and res != 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
