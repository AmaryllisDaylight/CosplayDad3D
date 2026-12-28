#!/usr/bin/env python3
"""
Pack MW_305 Prestige Select Crystal Rose Caitlyn Rifle 6-Plate Bambu Studio `.3mf` Kit
======================================================================================
Uses canonical `cosplaydad.cad.pack_3mf.pack_plates` + mandatory `plate_audit.audit_3mf`.
"""

from __future__ import annotations

from pathlib import Path

from cosplaydad.cad.pack_3mf import PLATE_PRESETS, pack_plates
from cosplaydad.config import find_drive_root


def main() -> None:
    drive = Path(find_drive_root())
    mw_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle"
    stl_dir = mw_dir / "05_Final_STL_Under500k"
    out_3mf = mw_dir / "06_Bambu_3MF_Profile" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle_Complete_Kit_256mm.3mf"

    filaments = [
        "#F4F7FA",  # 1: Pearl White PLA
        "#D8B778",  # 2: Silk Champagne Gold PLA
        "#5EB8F5",  # 3: Sky / Ice Blue Silk PLA
        "#F2D2E8",  # 4: Iridescent Pearl / Pastel Pink Silk PLA
        "#4BE2FF",  # 5: Translucent Ice Cyan PETG (4-wall 0% infill LED Diffuser!)
        "#2F63E8",  # 6: Translucent Royal Sapphire Crystal
    ]

    p_tree = PLATE_PRESETS["armor_tree_brim"]
    p_brim = PLATE_PRESETS["brim_only"]
    p_zero = PLATE_PRESETS["zero_support"]
    p_diff = PLATE_PRESETS["petg_diffuser"]

    p_diff_nobrim = {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "4",
        "sparse_infill_density": "0%",
    }

    plates = [
        (
            "Plate 1 - Pearl White (Stock, Forend & Muzzle)",
            filaments[0],
            1,
            [
                (stl_dir / "01A_Stock_Cheek_PearlWhite.stl", "01A_Stock_Cheek_PearlWhite", 86.0, 68.0, p_tree, 1, filaments[0]),
                (stl_dir / "01D_Muzzle_FloralCrown_PearlWhite.stl", "01D_Muzzle_FloralCrown_PearlWhite", 206.0, 68.0, p_tree, 1, filaments[0]),
                (stl_dir / "01B_Forend_Rear_PearlWhite.stl", "01B_Forend_Rear_PearlWhite", 86.0, 182.0, p_tree, 1, filaments[0]),
                (stl_dir / "01C_Forend_Front_Takedown_PearlWhite.stl", "01C_Forend_Front_Takedown_PearlWhite", 206.0, 182.0, p_tree, 1, filaments[0]),
            ],
        ),
        (
            "Plate 2 - Silk Champagne Gold (Halo Frame, Hatch & Hardware)",
            filaments[1],
            2,
            [
                (stl_dir / "02A_Receiver_GoldHalo_Frame.stl", "02A_Receiver_GoldHalo_Frame", 128.0, 68.0, p_tree, 2, filaments[1]),
                (stl_dir / "02B_Receiver_BatteryHatch_Gold.stl", "02B_Receiver_BatteryHatch_Gold", 48.0, 186.0, p_zero, 2, filaments[1]),
                (stl_dir / "02C_Takedown_LockPin_Gold.stl", "02C_Takedown_LockPin_Gold", 128.0, 184.0, p_zero, 2, filaments[1]),
                (stl_dir / "02D_Alignment_KeyPeg_x4_Gold.stl", "02D_Alignment_KeyPeg_1", 206.0, 176.0, p_zero, 2, filaments[1]),
                (stl_dir / "02D_Alignment_KeyPeg_x4_Gold.stl", "02D_Alignment_KeyPeg_2", 206.0, 212.0, p_zero, 2, filaments[1]),
                (stl_dir / "02D_Alignment_KeyPeg_x4_Gold.stl", "02D_Alignment_KeyPeg_3", 86.0, 222.0, p_zero, 2, filaments[1]),
                (stl_dir / "02D_Alignment_KeyPeg_x4_Gold.stl", "02D_Alignment_KeyPeg_4", 148.0, 222.0, p_zero, 2, filaments[1]),
            ],
        ),
        (
            "Plate 3 - Sky Ice Blue (Machined Barrel & Takedown Spigot)",
            filaments[2],
            3,
            [
                (stl_dir / "03A_Barrel_Rear_Takedown_IceBlue.stl", "03A_Barrel_Rear_Takedown_IceBlue", 86.0, 128.0, p_brim, 3, filaments[2]),
                (stl_dir / "03B_Barrel_Front_IceBlue.stl", "03B_Barrel_Front_IceBlue", 172.0, 128.0, p_brim, 3, filaments[2]),
            ],
        ),
        (
            "Plate 4 - Iridescent Pastel Wing (2-Part Feather Plumes)",
            filaments[3],
            4,
            [
                (stl_dir / "04A_FeatherWing_RearPlumes_Pastel.stl", "04A_FeatherWing_RearPlumes_Pastel", 128.0, 82.0, p_tree, 4, filaments[3]),
                (stl_dir / "04B_FeatherWing_FrontRoot_Pastel.stl", "04B_FeatherWing_FrontRoot_Pastel", 128.0, 174.0, p_tree, 4, filaments[3]),
            ],
        ),
        (
            "Plate 5 - Translucent Ice Cyan (Hollow LED Star & 3x2 Split Floating Shards)",
            filaments[4],
            5,
            [
                (stl_dir / "05A_StarCore_LED_Diffuser_Front_TransCyan.stl", "05A_StarCore_LED_Diffuser_Front", 97.5, 68.0, p_diff_nobrim, 5, filaments[4]),
                (stl_dir / "05B_StarCore_LED_Diffuser_Back_TransCyan.stl", "05B_StarCore_LED_Diffuser_Back", 97.5, 188.0, p_diff_nobrim, 5, filaments[4]),
                (stl_dir / "05D_FloatingShard_1_Rear_TransCyan.stl", "05D_FloatingShard_1_HalfA", 198.5, 68.0, p_diff_nobrim, 5, filaments[4]),
                (stl_dir / "05D_FloatingShard_1_Rear_TransCyan.stl", "05D_FloatingShard_1_HalfB", 198.5, 188.0, p_diff_nobrim, 5, filaments[4]),
                (stl_dir / "05E_FloatingShard_2_Center_TransCyan.stl", "05E_FloatingShard_2_HalfA", 219.5, 68.0, p_diff_nobrim, 5, filaments[4]),
                (stl_dir / "05E_FloatingShard_2_Center_TransCyan.stl", "05E_FloatingShard_2_HalfB", 219.5, 188.0, p_diff_nobrim, 5, filaments[4]),
                (stl_dir / "05F_FloatingShard_3_Front_TransCyan.stl", "05F_FloatingShard_3_HalfA", 240.0, 68.0, p_diff_nobrim, 5, filaments[4]),
                (stl_dir / "05F_FloatingShard_3_Front_TransCyan.stl", "05F_FloatingShard_3_HalfB", 240.0, 188.0, p_diff_nobrim, 5, filaments[4]),
            ],
        ),
        (
            "Plate 6 - Translucent Sapphire Blue (Faceted Buttplate Crystal)",
            filaments[5],
            6,
            [
                (stl_dir / "05C_Buttplate_SapphireCrystal_TransCyan.stl", "05C_Buttplate_SapphireCrystal", 128.0, 128.0, p_tree, 6, filaments[5]),
            ],
        ),
    ]

    print("=== Packing 6-Plate Bambu Studio .3mf Kit ===")
    pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=out_3mf,
        title="MW_305 Prestige Select Crystal Rose Caitlyn Rifle (52in Cosplay Kit)",
        run_audit=True,
    )
    print("PACKED & AUDITED SUCCESSFULLY:", out_3mf)


if __name__ == "__main__":
    main()
