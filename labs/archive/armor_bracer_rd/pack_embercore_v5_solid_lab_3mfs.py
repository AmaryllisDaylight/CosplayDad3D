#!/usr/bin/env python3
"""
Native Bambu Studio (`256 x 256 x 256 mm` P2S) Multi-Plate `.3mf` Builder
for the V5 Non-EmberCore Solid Standalone 1-Piece Cosplay Bracer Lab (`embercore_mode=False`)!
=============================================================================================
Zero internal LED diffuser or backplate needed — each STL is a complete, ready-to-wear 1-piece
solid sculpted forearm bracer with smooth concave inner wear-lining and 4 tucked `1-inch` strap slots!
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
    ap.add_argument("--round", default="R3")
    ap.add_argument("--hero1", default="V5_01_Abyssal_Kraken_SolidReef")
    ap.add_argument("--hero2", default="V5_02_Druid_LivingBark_SolidHeartwood")
    args = ap.parse_args()
    rt = args.round

    root = Path(path_config.find_drive_root())
    mw01 = root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer"
    v5_lab = mw01 / "05_Final_STL_Under500k" / "V5_Solid_NonEmberCore_Themed_Armor_Lab"
    out_3mf = mw01 / "06_Bambu_3MF_Profile"
    out_3mf.mkdir(parents=True, exist_ok=True)

    ov_armor = {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }

    duo_plates = [
        (
            f"Plate 1 - V5 Solid Non-EmberCore Flagship Duo ({rt} {args.hero1[:5]} & {args.hero2[:5]}, 1-Piece Ready-to-Wear PLA Tough)",
            "#7A6348",
            1,
            [
                (v5_lab / f"{args.hero1}_{rt}.stl", f"{args.hero1}_{rt}",  86.0,  66.0, ov_armor, 1, "#7A6348"),
                (v5_lab / f"{args.hero2}_{rt}.stl", f"{args.hero2}_{rt}", 170.0, 190.0, ov_armor, 1, "#7A6348"),
            ],
        ),
    ]
    p_duo = out_3mf / f"CosplayArmor_V5_SolidNonEmberCore_{rt}_FlagshipDuo_1Piece_Wearable_P2S.3mf"
    bm.build_native_multiplate_3mf(
        duo_plates,
        ["#7A6348"],
        p_duo,
        f"V5 Solid Non-EmberCore Cosplay Bracer Lab ({rt}) — 1-Piece Ready-to-Wear Flagship Duo (P2S)",
    )
    shutil.copy2(p_duo, v5_lab / p_duo.name)

    coll_plates = [
        (
            f"Plate 1 - V5_01 Abyssal Kraken Solid Reef & V5_02 Druid Solid Heartwood ({rt}, 1-Piece Wearable)",
            "#7A6348",
            1,
            [
                (v5_lab / f"V5_01_Abyssal_Kraken_SolidReef_{rt}.stl",        f"V5_01_Kraken_Solid_{rt}",   86.0,  66.0, ov_armor, 1, "#7A6348"),
                (v5_lab / f"V5_02_Druid_LivingBark_SolidHeartwood_{rt}.stl", f"V5_02_Druid_Solid_{rt}",   170.0, 190.0, ov_armor, 1, "#7A6348"),
            ],
        ),
        (
            f"Plate 2 - V5_03 Necro Solid Ossuary & V5_04 Striking King-Cobra Solid Scale Hood ({rt}, 1-Piece Wearable)",
            "#7A6348",
            1,
            [
                (v5_lab / f"V5_03_Necro_HornedSkull_SolidOssuary_{rt}.stl",  f"V5_03_Necro_Solid_{rt}",    86.0,  66.0, ov_armor, 1, "#7A6348"),
                (v5_lab / f"V5_04_Striking_Cobra_SolidScaleHood_{rt}.stl",   f"V5_04_Cobra_Solid_{rt}",   170.0, 190.0, ov_armor, 1, "#7A6348"),
            ],
        ),
        (
            f"Plate 3 - V5_05 Crystal Shaman Solid Basalt & V5_06 Winged Scarab Solid Elytra ({rt}, 1-Piece Wearable)",
            "#7A6348",
            1,
            [
                (v5_lab / f"V5_05_Crystal_Shaman_SolidBasaltGeode_{rt}.stl", f"V5_05_Shaman_Solid_{rt}",   86.0,  66.0, ov_armor, 1, "#7A6348"),
                (v5_lab / f"V5_06_Winged_Scarab_SolidElytraChitin_{rt}.stl", f"V5_06_Scarab_Solid_{rt}",  170.0, 190.0, ov_armor, 1, "#7A6348"),
            ],
        ),
        (
            f"Plate 4 - V5_07 Yggdrasil World-Tree Solid Runic Heartwood ({rt}, 1-Piece Wearable)",
            "#7A6348",
            1,
            [
                (v5_lab / f"V5_07_Yggdrasil_WorldTree_SolidRunic_{rt}.stl",  f"V5_07_Yggdrasil_Solid_{rt}", 128.0, 128.0, ov_armor, 1, "#7A6348"),
            ],
        ),
    ]
    p_coll = out_3mf / f"CosplayArmor_V5_SolidNonEmberCore_{rt}_All7_Themed_Worlds_Collection_P2S.3mf"
    bm.build_native_multiplate_3mf(
        coll_plates,
        ["#7A6348"],
        p_coll,
        f"V5 Solid Non-EmberCore Cosplay Bracer Lab ({rt}) — All 7 Standalone 1-Piece Wearable Vambraces",
    )
    shutil.copy2(p_coll, v5_lab / p_coll.name)
    print(f"Packed V5 Solid Non-EmberCore ({rt}) P2S .3mf kits:\n  1) {p_duo}\n  2) {p_coll}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
