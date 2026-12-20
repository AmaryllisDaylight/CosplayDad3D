#!/usr/bin/env python3
"""
Native Bambu Studio (`256 x 256 x 256 mm` P2S) Multi-Plate `.3mf` Builder
for the EmberCore Programmatic Bracer Lab!
=========================================================================
Packages two ready-to-print separate-object `.3mf` bundles into `06_Bambu_3MF_Profile/`
AND `V1_Programmatic_Bracer_Lab/`:
  1. `EmberCore_BracerLab_R2_Universal_L0_Core_And_APEX_Starter_P2S.3mf`:
       - Plate 1 (PLA Tough): `B07_APEX_ChronoEmperor_Gauntlet_R2` (Right) + `B03_Chronomancer_Kinetic_Orrery_R2` (Right)
         *(Wait: each bracer is ~152 x 76 mm -> 2 upright bracers fit side-by-side on ONE 256x256mm plate with 36mm gap!)*
       - Plate 2 (PETG Translucent — 2 walls, 0% sparse infill!): `EmberCore_Bracer_L0_Universal_LED2_HollowBubble_PETG_mm`
       - Plate 3 (PLA Matte White Reflector): `EmberCore_Bracer_L0_Universal_LED3_Backplate_USBC_mm`
  2. `EmberCore_BracerLab_R2_All7_Outer_Armor_Collection_P2S.3mf`:
       - 4 spacious `256 x 256 mm` PLA Tough plates holding all 7 Round 2 Outer Armor Shells (`0` show-face supports!)
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPT_DIR / "franchises"))

import build_mw100_bambu_3mf as bm
import path_config


def main() -> int:
    root = Path(path_config.find_drive_root())
    mw01 = root / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer"
    lab = mw01 / "05_Final_STL_Under500k" / "V1_Programmatic_Bracer_Lab"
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

    # Bundle 1: Complete 3-Plate Starter Kit (APEX Chrono-Emperor R3 + Chronomancer PIP Duo R3 + Universal L0 Diffuser + L0 Backplate)
    starter_plates = [
        (
            "Plate 1 - Kinetic Duo R3 Armor (PLA Tough, Build-Plate-Only Tree + 8mm Brim)",
            "#8C6E48",
            1,
            [
                (lab / "B07_APEX_ChronoEmperor_Gauntlet_R3.stl", "B07_APEX_ChronoEmperor_Gauntlet_R3", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (lab / "B03_Chronomancer_Kinetic_Orrery_R3.stl", "B03_Chronomancer_Kinetic_Orrery_R3", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            "Plate 2 - Universal L0 Hollow-Bubble Diffuser (PETG Translucent, 2 Walls, 0% Infill)",
            "#BCE6FF",
            2,
            [
                (lab / "EmberCore_Bracer_L0_Universal_LED2_HollowBubble_PETG_mm.stl", "Universal_L0_LED2_HollowBubble_PETG", 128.0, 128.0, ov_diff, 2, "#BCE6FF"),
            ],
        ),
        (
            "Plate 3 - Universal L0 Smooth Reflector Backplate (Matte White PLA)",
            "#F0F2F5",
            1,
            [
                (lab / "EmberCore_Bracer_L0_Universal_LED3_Backplate_USBC_mm.stl", "Universal_L0_LED3_Backplate_USBC", 128.0, 128.0, ov_bp, 1, "#F0F2F5"),
            ],
        ),
    ]
    p_starter = out_3mf / "EmberCore_BracerLab_R3_KineticStarter_And_Universal_L0_Core_P2S.3mf"
    bm.build_native_multiplate_3mf(
        starter_plates,
        ["#8C6E48", "#BCE6FF"],
        p_starter,
        "EmberCore Programmatic Bracer Lab R3 — Kinetic Starter & Universal L0 Core (P2S)",
    )
    shutil.copy2(p_starter, lab / p_starter.name)

    # Bundle 2: Full 7-Style R3 Outer Armor Collection (4 spacious 256x256mm plates!)
    coll_plates = [
        (
            "Plate 1 - B01 Living-Bronze R3 & B02 Sovereign Cathedral R3",
            "#8C6E48",
            1,
            [
                (lab / "B01_DragonSpine_LivingBronze_R3.stl", "B01_DragonSpine_LivingBronze_R3", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (lab / "B02_Sovereign_Cathedral_Buttress_R3.stl", "B02_Sovereign_Cathedral_Buttress_R3", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            "Plate 2 - B04 Obsidian 70-30 Drake R3 & B06 Anor Londo Reliquary R3",
            "#8C6E48",
            1,
            [
                (lab / "B04_Obsidian_DrakeScale_Plate_R3.stl", "B04_Obsidian_DrakeScale_Plate_R3", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (lab / "B06_AnorLondo_Crystal_Reliquary_R3.stl", "B06_AnorLondo_Crystal_Reliquary_R3", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            "Plate 3 - B05 Erdtree OpenVDB Ossuary R3",
            "#8C6E48",
            1,
            [
                (lab / "B05_Erdtree_OpenVDB_BriarBone_R3.stl", "B05_Erdtree_OpenVDB_BriarBone_R3", 128.0, 128.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
        (
            "Plate 4 - B07 APEX Chrono-Emperor R3 & B03 Chronomancer PIP Duo R3",
            "#8C6E48",
            1,
            [
                (lab / "B07_APEX_ChronoEmperor_Gauntlet_R3.stl", "B07_APEX_ChronoEmperor_Gauntlet_R3", 98.0, 64.0, ov_armor, 1, "#8C6E48"),
                (lab / "B03_Chronomancer_Kinetic_Orrery_R3.stl", "B03_Chronomancer_Kinetic_Orrery_R3", 158.0, 192.0, ov_armor, 1, "#8C6E48"),
            ],
        ),
    ]
    p_coll = out_3mf / "EmberCore_BracerLab_R3_All7_Outer_Armor_Collection_P2S.3mf"
    bm.build_native_multiplate_3mf(
        coll_plates,
        ["#8C6E48"],
        p_coll,
        "EmberCore Programmatic Bracer Lab R3 — All 7 Outer Armor Skins (Universal L0 Compatible)",
    )
    shutil.copy2(p_coll, lab / p_coll.name)
    print(f"Packed P2S .3mf bundles:\n  1) {p_starter} ({p_starter.stat().st_size/(1024*1024):.1f} MB)\n  2) {p_coll} ({p_coll.stat().st_size/(1024*1024):.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
