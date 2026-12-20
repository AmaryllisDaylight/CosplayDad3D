#!/usr/bin/env python3
"""
Native Bambu Studio (`256 x 256 x 256 mm` P2S) Multi-Plate `.3mf` Builder
for `V7` Top-3 Irish Celtic & Repeating Woven Bracer Masters (`R10` Solid & EmberCore Suite)!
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
    v7_lab = mw01 / "05_Final_STL_Under500k" / "V7_Irish_Celtic_And_Woven_10Round_Lab"
    out_3mf = mw01 / "06_Bambu_3MF_Profile"
    out_3mf.mkdir(parents=True, exist_ok=True)

    ov_flat = {
        "brim_type": "outer_only",
        "brim_width": "8",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_on_build_plate_only": "1",
    }

    w1_ec = v7_lab / "V7_W1_CathedralKnot_R10_EmberCore.stl"
    w1_so = v7_lab / "V7_W1_CathedralKnot_R10_Solid.stl"
    w2_so = v7_lab / "V7_W2_DiamondPlait_R10_Solid.stl"
    w3_so = v7_lab / "V7_W3_TriquetraLames_R10_Solid.stl"

    plates = [
        (
            "Plate 1 - W1 Openwork Cathedral-Knot Filigree (R10 EmberCore Backlit & Solid Twins)",
            "#8A734D",
            1,
            [
                (w1_ec, "W1_CathedralKnot_R10_EmberCore", 76.0,  76.0, ov_flat, 1, "#8A734D"),
                (w1_so, "W1_CathedralKnot_R10_Solid",    180.0, 180.0, ov_flat, 1, "#8A734D"),
            ],
        ),
        (
            "Plate 2 - W2 Endless Diamond-Plait Basket-Weave & W3 Triquetra V-Shingled Lames (R10 Solid Masters)",
            "#8A734D",
            1,
            [
                (w2_so, "W2_DiamondPlait_R10_Solid",   76.0,  76.0, ov_flat, 1, "#8A734D"),
                (w3_so, "W3_TriquetraLames_R10_Solid", 180.0, 180.0, ov_flat, 1, "#8A734D"),
            ],
        ),
    ]

    p_out = out_3mf / "IrishCeltic_V7_Top3_Woven_10Round_R10_SweetspotMasters_P2S.3mf"
    bm.build_native_multiplate_3mf(
        plates,
        ["#8A734D"],
        p_out,
        "V7 Irish Celtic & Repeating Woven Bracers — Top-3 10-Round R10 Sweetspot Masters (Bambu P2S)",
    )
    shutil.copy2(p_out, v7_lab / p_out.name)
    print(f"Packed V7 Top-3 Irish Celtic R10 Masters P2S .3mf:\n  -> {p_out}\n  -> {v7_lab / p_out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
