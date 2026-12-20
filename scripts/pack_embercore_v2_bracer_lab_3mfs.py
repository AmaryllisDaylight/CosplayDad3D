#!/usr/bin/env python3
"""
Native Bambu Studio (`256 x 256 x 256 mm` P2S) Multi-Plate `.3mf` Builder
for the EmberCore V2 Flowing V-Sheet & Deep V-Section Bracer Lab!
=========================================================================
Packages two ready-to-print separate-object `.3mf` kits into `06_Bambu_3MF_Profile/`
AND `V2_VSheet_And_DeepSection_Lab/`:
  1. `EmberCore_V2_BracerLab_<ROUND>_FlagshipDuo_And_Universal_L0_Core_P2S.3mf`
  2. `EmberCore_V2_BracerLab_<ROUND>_All7_VSheet_And_DeepSection_Collection_P2S.3mf`
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPT_DIR / "franchises"))

import build_mw100_bambu_3mf as bm
import path_config


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R2")
    args = ap.parse_args()
    rt = args.round

    root = Path(path_config.find_drive_root())
    mw01 = root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer"
    v2_lab = mw01 / "05_Final_STL_Under500k" / "V2_VSheet_And_DeepSection_Lab"
    out_3mf = mw01 / "06_Bambu_3MF_Profile"
    out_3mf.mkdir(parents=True, exist_ok=True)

    ov_armor = {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }
    ov_diff = {
        "wall_loops": "2",
        "sparse_infill_density": "0%",
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
        "seam_position": "back",
    }
    ov_bp = {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }

    # Note: strictly use filament slots 1 and 2 (MW_94 P2S template uses a 2-slot filament array!)
    starter_plates = [
        (
            f"Plate 1 - V2 Champions Duo ({rt} #1 V2_05 Scalloped Dragon & #2 V2_02 MW_01 Reborn, PLA Tough)",
            "#8C6E48",
            1,
            [
                (v2_lab / f"V2_05_Draconic_VChevron_WyrmLames_{rt}.stl",      f"V2_05_Draconic_WyrmLames_{rt}", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (v2_lab / f"V2_02_MW01Reborn_DeepShingled_VGorget_{rt}.stl",  f"V2_02_MW01Reborn_VGorget_{rt}", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            "Plate 2 - V2 Universal L0 V-Quilted Hollow-Bubble Diffuser (PETG Translucent, 2 Walls, 0% Infill)",
            "#BCE6FF",
            2,
            [
                (v2_lab / "EmberCore_Bracer_V2_L0_Universal_LED2_HollowBubble_PETG_mm.stl", "V2_L0_LED2_HollowBubble_PETG", 128.0, 128.0, ov_diff, 2, "#BCE6FF"),
            ],
        ),
        (
            "Plate 3 - V2 Universal L0 Smooth-Floor Sparkle Mini Backplate (Matte White PLA)",
            "#F0F2F5",
            1,
            [
                (v2_lab / "EmberCore_Bracer_V2_L0_Universal_LED3_Backplate_USBC_mm.stl", "V2_L0_LED3_Backplate_USBC", 128.0, 128.0, ov_bp, 1, "#F0F2F5"),
            ],
        ),
    ]
    p_starter = out_3mf / f"EmberCore_V2_BracerLab_{rt}_FlagshipDuo_And_Universal_L0_Core_P2S.3mf"
    bm.build_native_multiplate_3mf(
        starter_plates,
        ["#8C6E48", "#BCE6FF"],
        p_starter,
        f"EmberCore V2 Flowing V-Sheet Bracer Lab ({rt}) — Flagship Duo & Universal L0 Core (P2S)",
    )
    shutil.copy2(p_starter, v2_lab / p_starter.name)

    coll_plates = [
        (
            f"Plate 1 - V2_01 Royal Twin-V Sheet & V2_02 MW_01 Reborn Shingled V-Gorget ({rt})",
            "#8C6E48",
            1,
            [
                (v2_lab / f"V2_01_RoyalAcanthus_TwinV_Sheet_{rt}.stl",       f"V2_01_RoyalAcanthus_TwinV_{rt}", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (v2_lab / f"V2_02_MW01Reborn_DeepShingled_VGorget_{rt}.stl", f"V2_02_MW01Reborn_VGorget_{rt}", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 2 - V2_03 Triple-Chevron Elven Leaf & V2_04 Gothic Gull-Wing V-Terrace ({rt})",
            "#8C6E48",
            1,
            [
                (v2_lab / f"V2_03_TripleChevron_ElvenVine_Sheet_{rt}.stl", f"V2_03_TripleChevron_Elven_{rt}", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (v2_lab / f"V2_04_GullWing_Cathedral_VTerrace_{rt}.stl",   f"V2_04_GullWing_Cathedral_{rt}", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 3 - V2_05 Scalloped Dragon V-Lames & V2_06 Asymmetric OpenVDB Helical Sash ({rt})",
            "#8C6E48",
            1,
            [
                (v2_lab / f"V2_05_Draconic_VChevron_WyrmLames_{rt}.stl",  f"V2_05_Draconic_WyrmLames_{rt}", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (v2_lab / f"V2_06_Asymmetric_OpenVDB_LeafWrap_{rt}.stl",  f"V2_06_Asymmetric_LeafWrap_{rt}", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 4 - V2_07 APEX Ember-Lord Scalloped-Diamond Ogee V-Coronet ({rt})",
            "#8C6E48",
            1,
            [
                (v2_lab / f"V2_07_APEX_EmberLord_DeepV_Baroque_{rt}.stl", f"V2_07_APEX_EmberLord_{rt}", 128.0, 128.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
    ]
    p_coll = out_3mf / f"EmberCore_V2_BracerLab_{rt}_All7_VSheet_And_DeepSection_Collection_P2S.3mf"
    bm.build_native_multiplate_3mf(
        coll_plates,
        ["#8C6E48"],
        p_coll,
        f"EmberCore V2 Flowing V-Sheet & Deep V-Section Lab ({rt}) — All 7 Outer Vambraces",
    )
    shutil.copy2(p_coll, v2_lab / p_coll.name)
    print(f"Packed V2 ({rt}) P2S .3mf kits:\n  1) {p_starter}\n  2) {p_coll}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
