#!/usr/bin/env python3
"""
Native Bambu Studio (`256 x 256 x 256 mm` P2S) Multi-Plate `.3mf` Builder
for the EmberCore V4 Multi-Silhouette Organic & Themed Bracer Lab!
=========================================================================
Uses spacious `(86.0, 66.0)` & `(170.0, 190.0)` diagonal P2S placement (`>= 24 mm` Y-gap
and `>= 15 mm` bed margin even on `142 mm`-wide horned/hooded/crystal silhouettes!).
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
    ap.add_argument("--hero1", default="V4_03_Necro_HornedSkull_Ribcage")
    ap.add_argument("--hero2", default="V4_02_Druid_LivingBark_Mushroom")
    args = ap.parse_args()
    rt = args.round

    root = Path(path_config.find_drive_root())
    mw01 = root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer"
    v4_lab = mw01 / "05_Final_STL_Under500k" / "V4_Organic_And_Themed_Morphogenesis_Lab"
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

    starter_plates = [
        (
            f"Plate 1 - V4 Organic Champions Duo ({rt} {args.hero1[:5]} & {args.hero2[:5]}, PLA Tough)",
            "#8C6E48",
            1,
            [
                (v4_lab / f"{args.hero1}_{rt}.stl", f"{args.hero1}_{rt}",  86.0,  66.0, ov_armor, 1, "#8C6E48"),
                (v4_lab / f"{args.hero2}_{rt}.stl", f"{args.hero2}_{rt}", 170.0, 190.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            "Plate 2 - V4 Universal L0 V-Quilted Hollow-Bubble Diffuser (PETG Translucent, 2 Walls, 0% Infill)",
            "#BCE6FF",
            2,
            [
                (v4_lab / "EmberCore_Bracer_V4_L0_Universal_LED2_HollowBubble_PETG_mm.stl", "V4_L0_LED2_HollowBubble_PETG", 128.0, 128.0, ov_diff, 2, "#BCE6FF"),
            ],
        ),
        (
            "Plate 3 - V4 Universal L0 Smooth-Floor Sparkle Mini Backplate (Matte White PLA)",
            "#F0F2F5",
            1,
            [
                (v4_lab / "EmberCore_Bracer_V4_L0_Universal_LED3_Backplate_USBC_mm.stl", "V4_L0_LED3_Backplate_USBC", 128.0, 128.0, ov_bp, 1, "#F0F2F5"),
            ],
        ),
    ]
    p_starter = out_3mf / f"EmberCore_V4_BracerLab_{rt}_FlagshipDuo_And_Universal_L0_Core_P2S.3mf"
    bm.build_native_multiplate_3mf(
        starter_plates,
        ["#8C6E48", "#BCE6FF"],
        p_starter,
        f"EmberCore V4 Multi-Silhouette Organic Bracer Lab ({rt}) — Flagship Duo & Universal L0 Core (P2S)",
    )
    shutil.copy2(p_starter, v4_lab / p_starter.name)

    coll_plates = [
        (
            f"Plate 1 - V4_01 Abyssal Kraken Tentacle & V4_02 Druid Living-Bark Mushroom ({rt})",
            "#8C6E48",
            1,
            [
                (v4_lab / f"V4_01_Abyssal_Kraken_Tentacle_{rt}.stl",   f"V4_01_Abyssal_Kraken_{rt}",   86.0,  66.0, ov_armor, 1, "#8C6E48"),
                (v4_lab / f"V4_02_Druid_LivingBark_Mushroom_{rt}.stl", f"V4_02_Druid_Mushroom_{rt}", 170.0, 190.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 2 - V4_03 Necro Horned-Skull Ribcage & V4_04 Striking King-Cobra Hood ({rt})",
            "#8C6E48",
            1,
            [
                (v4_lab / f"V4_03_Necro_HornedSkull_Ribcage_{rt}.stl",   f"V4_03_Necro_SkullRibs_{rt}",  86.0,  66.0, ov_armor, 1, "#8C6E48"),
                (v4_lab / f"V4_04_Striking_Cobra_Serpent_Hood_{rt}.stl", f"V4_04_Striking_Cobra_{rt}",  170.0, 190.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 3 - V4_05 Crystal Shaman Geode & V4_06 Winged Scarab Arch-Demon ({rt})",
            "#8C6E48",
            1,
            [
                (v4_lab / f"V4_05_Crystal_Shaman_BeastSkull_Geode_{rt}.stl", f"V4_05_Crystal_Shaman_{rt}",  86.0,  66.0, ov_armor, 1, "#8C6E48"),
                (v4_lab / f"V4_06_Winged_Scarab_ArchDemon_Chitin_{rt}.stl",  f"V4_06_Winged_Scarab_{rt}",  170.0, 190.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            f"Plate 4 - V4_07 Yggdrasil World-Tree Roots, Runes & Heart-Gem ({rt})",
            "#8C6E48",
            1,
            [
                (v4_lab / f"V4_07_Yggdrasil_WorldTree_Runic_Gem_{rt}.stl", f"V4_07_Yggdrasil_TreeGem_{rt}", 128.0, 128.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
    ]
    p_coll = out_3mf / f"EmberCore_V4_BracerLab_{rt}_All7_Organic_And_Themed_Collection_P2S.3mf"
    bm.build_native_multiplate_3mf(
        coll_plates,
        ["#8C6E48"],
        p_coll,
        f"EmberCore V4 Multi-Silhouette Organic & Themed Lab ({rt}) — All 7 Outer Vambraces",
    )
    shutil.copy2(p_coll, v4_lab / p_coll.name)
    print(f"Packed V4 ({rt}) P2S .3mf kits:\n  1) {p_starter}\n  2) {p_coll}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
