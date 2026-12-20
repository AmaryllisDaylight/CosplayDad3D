#!/usr/bin/env python3
"""
Native Bambu Studio (`256 x 256 x 256 mm` P2S) Multi-Plate `.3mf` Builder
for the EmberCore V3 Rule-Grammar & Chased-Repousse Bracer Lab!
=========================================================================
Packages two ready-to-print separate-object `.3mf` kits into `06_Bambu_3MF_Profile/`
AND `V3_RuleGrammar_And_Repousse_Lab/`:
  1. `EmberCore_V3_BracerLab_<ROUND>_FlagshipDuo_And_Universal_L0_Core_P2S.3mf`
  2. `EmberCore_V3_BracerLab_<ROUND>_All7_RuleGrammar_And_Repousse_Collection_P2S.3mf`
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
    ap.add_argument("--hero1", default="V3_02_MW01_UndercutShingled_VGorget")
    ap.add_argument("--hero2", default="V3_07_APEX_Sovereign_UndercutRepousse")
    args = ap.parse_args()
    rt = args.round

    root = Path(path_config.find_drive_root())
    mw01 = root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer"
    v3_lab = mw01 / "05_Final_STL_Under500k" / "V3_RuleGrammar_And_Repousse_Lab"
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

    # Strictly use filament slots 1 and 2 (3-plate `[2, 1, 1]` layout proven 100% reliable in Bambu Studio CLI!)
    starter_plates = [
        (
            f"Plate 1 - V3 Rule-Grown Champions Duo ({rt} {args.hero1[:5]} & {args.hero2[:5]}, PLA Tough)",
            "#8C6E48",
            1,
            [
                (v3_lab / f"{args.hero1}_{rt}.stl", f"{args.hero1}_{rt}", 98.0,  64.0,  ov_armor, 1, "#8C6E48"),
                (v3_lab / f"{args.hero2}_{rt}.stl", f"{args.hero2}_{rt}", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            "Plate 2 - V3 Universal L0 V-Quilted Hollow-Bubble Diffuser (PETG Translucent, 2 Walls, 0% Infill)",
            "#BCE6FF",
            2,
            [
                (v3_lab / "EmberCore_Bracer_V3_L0_Universal_LED2_HollowBubble_PETG_mm.stl", "V3_L0_LED2_HollowBubble_PETG", 128.0, 128.0, ov_diff, 2, "#BCE6FF"),
            ],
        ),
        (
            "Plate 3 - V3 Universal L0 Smooth-Floor Sparkle Mini Backplate (Matte White PLA)",
            "#F0F2F5",
            1,
            [
                (v3_lab / "EmberCore_Bracer_V3_L0_Universal_LED3_Backplate_USBC_mm.stl", "V3_L0_LED3_Backplate_USBC", 128.0, 128.0, ov_bp, 1, "#F0F2F5"),
            ],
        ),
    ]
    p_starter = out_3mf / f"EmberCore_V3_BracerLab_{rt}_FlagshipDuo_And_Universal_L0_Core_P2S.3mf"
    bm.build_native_multiplate_3mf(
        starter_plates,
        ["#8C6E48", "#BCE6FF"],
        p_starter,
        f"EmberCore V3 Rule-Grammar & Repousse Bracer Lab ({rt}) — Flagship Duo & Universal L0 Core (P2S)",
    )
    shutil.copy2(p_starter, v3_lab / p_starter.name)

    coll_plates = [
        (
            f"Plate 1 - V3_01 Twin-V Branching Vine & V3_02 MW_01 Undercut V-Gorget ({rt})",
            "#8C6E48",
            1,
            [
                (v3_lab / f"V3_01_Apollonian_TwinV_AcanthusSheet_{rt}.stl", f"V3_01_BranchingVine_TwinV_{rt}", 98.0,  64.0,  ov_armor, 1, "#8C6E48"),
                (v3_lab / f"V3_02_MW01_UndercutShingled_VGorget_{rt}.stl",  f"V3_02_MW01_Undercut_VGorget_{rt}", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 2 - V3_03 Diagonal Elven S-Vine Weave & V3_04 Recursive Gothic V-Terrace ({rt})",
            "#8C6E48",
            1,
            [
                (v3_lab / f"V3_03_Elven_OverUnder_LeafWeave_{rt}.stl",          f"V3_03_Elven_SVine_Weave_{rt}", 98.0,  64.0,  ov_armor, 1, "#8C6E48"),
                (v3_lab / f"V3_04_Gothic_SubdivisionGrammar_VTerrace_{rt}.stl", f"V3_04_Gothic_Subdivision_{rt}", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 3 - V3_05 Draconic Undercut Skirts & V3_06 Streamline Helical Sash ({rt})",
            "#8C6E48",
            1,
            [
                (v3_lab / f"V3_05_Draconic_ChasedScale_UndercutSkirts_{rt}.stl", f"V3_05_Draconic_UndercutSkirts_{rt}", 98.0,  64.0,  ov_armor, 1, "#8C6E48"),
                (v3_lab / f"V3_06_HelicalStreamline_FieldGrammar_{rt}.stl",      f"V3_06_HelicalStreamline_Sash_{rt}",  158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 4 - V3_07 APEX Sovereign Imperial Lyre-Palmette & V-Coronet ({rt})",
            "#8C6E48",
            1,
            [
                (v3_lab / f"V3_07_APEX_Sovereign_UndercutRepousse_{rt}.stl", f"V3_07_APEX_Sovereign_LyreCoronet_{rt}", 128.0, 128.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
    ]
    p_coll = out_3mf / f"EmberCore_V3_BracerLab_{rt}_All7_RuleGrammar_And_Repousse_Collection_P2S.3mf"
    bm.build_native_multiplate_3mf(
        coll_plates,
        ["#8C6E48"],
        p_coll,
        f"EmberCore V3 Rule-Grammar & Repousse Lab ({rt}) — All 7 Rule-Grown Outer Vambraces",
    )
    shutil.copy2(p_coll, v3_lab / p_coll.name)
    print(f"Packed V3 ({rt}) P2S .3mf kits:\n  1) {p_starter}\n  2) {p_coll}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
