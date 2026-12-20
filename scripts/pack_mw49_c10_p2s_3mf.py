#!/usr/bin/env python3
"""
Native Bambu Studio (`256 x 256 x 256 mm` P2S) Multi-Plate `.3mf` Builder
for `MW_49` 10-Cycle Sweetspot Master (`C10` Solid Wearable + `C10` EmberCore Backlit Edition)!
"""

from __future__ import annotations

from pathlib import Path
import shutil
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPT_DIR / "franchises"))

import build_mw100_bambu_3mf as bm
import path_config


def main() -> int:
    root = Path(path_config.find_drive_root())
    mw01 = root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer"
    v6_lab = mw01 / "05_Final_STL_Under500k" / "V6_MW49_Druid_10Cycle_DeepDive_Lab"
    out_3mf = mw01 / "06_Bambu_3MF_Profile"
    out_3mf.mkdir(parents=True, exist_ok=True)

    ov_armor = {
        "brim_type": "outer_only",
        "brim_width": "9",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }

    stl_solid = v6_lab / "MW49_Prog_C10_SweetspotMaster_Solid_StrapSlots_mm.stl"
    stl_ec = v6_lab / "MW49_Prog_C10_SweetspotMaster_EmberCore_Backlit_mm.stl"

    plates = [
        (
            "Plate 1 - MW_49 Druid 10-Cycle C10 Sweetspot Master (Solid 1-Piece Wearable Armor, 9mm Brim + Build-Plate Tree Supports)",
            "#5E4732",
            1,
            [
                (stl_solid, "MW49_C10_SweetspotMaster_Solid_1Piece", 128.0, 128.0, ov_armor, 1, "#5E4732"),
            ],
        ),
        (
            "Plate 2 - MW_49 Druid 10-Cycle C10 EmberCore Edition (Pierced Backlit Forest Windows, 9mm Brim + Build-Plate Tree Supports)",
            "#5E4732",
            1,
            [
                (stl_ec, "MW49_C10_SweetspotMaster_EmberCore_Backlit", 128.0, 128.0, ov_armor, 1, "#5E4732"),
            ],
        ),
    ]

    p_out = out_3mf / "MW49_Druid_10Cycle_C10_SweetspotMaster_1Piece_Wearable_P2S.3mf"
    bm.build_native_multiplate_3mf(
        plates,
        ["#5E4732"],
        p_out,
        "MW_49 Druid Living-Bark, Toadstool & Oak-Vine Bracer — 10-Cycle C10 Sweetspot Master (Solid & EmberCore P2S)",
    )
    shutil.copy2(p_out, v6_lab / p_out.name)
    print(f"Packed V6 MW_49 C10 Sweetspot Master P2S .3mf:\n  -> {p_out}\n  -> {v6_lab / p_out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
