#!/usr/bin/env python3
"""
Pack MW_305 Prestige Select Crystal Rose Caitlyn Rifle — V2 True Color-Separated Bambu Studio `.3mf` Kit
========================================================================================================
Packs all 25 unique pure analytical V2 STLs (33 separate clickable objects) across 8 clean, uncrowded
color-separated plates (7 filaments) at **`0.20mm Standard @BBL P2S`** with balanced cosplay
weight-vs-strength tuning:
  - Load-Bearing Spine (`02A`, `03A`, `03B`, `03C`, `04A`, `04B`): 4 walls (`1.68 mm`) + 15% gyroid
  - Solid Connectors (`5× 03D` Indigo Pegs + `02F` Lock Pin): 5 walls + 100% rectilinear solid
  - Cosmetic Outer Shells (`01A`–`01D`, `02B`/`02C`, `05A`/`05B`, `07A`): 3 walls (`1.26 mm`) + 10% gyroid
  - Translucent Optical Crystals (`06A`–`06F`): 4 walls + 0% sparse infill, 0 supports, no brim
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
        "#F5F8FC",  # 1: Pearl White PLA (Porcelain Stock, Forend Cowl, Shroud & Muzzle Lily Crown)
        "#E2BE7A",  # 2: Champagne Gold PLA+ / Metallic Gold (Open Star Halo, Trim Rails, Collar & Hatch)
        "#1B2464",  # 3: Deep Starry Indigo PLA+ / Tough PLA (Grip, Forend Spine & 5x Solid Key Pegs!)
        "#4FB5F8",  # 4: Sky / Ice Blue PLA+ / Silk (Lathe-Turned Barrel & Hex Takedown Spigot)
        "#F4DCEB",  # 5: Iridescent Pastel Pink / Pearl Silk PLA (12-Blade Feather Wing)
        "#47E5FF",  # 6: Translucent Ice Cyan PETG (4-Wall 0% Infill Optical Diffuser Star, Jewels & Shards)
        "#2A5CE8",  # 7: Translucent Royal Sapphire PETG/PLA (Planar-Faceted Buttplate Crystal)
    ]

    p_shell_tree = PLATE_PRESETS["prop_shell_light"]       # 3w / 10% gyroid / 8mm brim / tree(auto)
    p_shell_brim = PLATE_PRESETS["prop_shell_brim"]        # 3w / 10% gyroid / 8mm brim / 0 supports
    p_spine_tree = PLATE_PRESETS["prop_spine_tree"]        # 4w / 15% gyroid / 8mm brim / tree(auto)
    p_spine_brim = PLATE_PRESETS["prop_spine_strong"]      # 4w / 15% gyroid / 8mm brim / 0 supports
    p_solid = PLATE_PRESETS["connector_solid"]             # 5w / 100% solid / 0 supports / no brim
    p_zero = PLATE_PRESETS["zero_support"]                 # 3w / 15% gyroid / 0 supports / no brim
    p_diff = PLATE_PRESETS["petg_diffuser_nobrim"]         # 4w / 0% infill / 0 supports / no brim

    plates = [
        (
            "Plate 1 - Pearl White (Porcelain Stock, Forend Cowl & Muzzle Lily Crown)",
            filaments[0],
            1,
            [
                (stl_dir / "01A_Stock_PorcelainBody_PearlWhite.stl", "01A_Stock_PorcelainBody_PearlWhite", 128.0, 48.0, p_shell_tree, 1, filaments[0]),
                (stl_dir / "01B_Forend_DorsalCowl_PearlWhite.stl", "01B_Forend_DorsalCowl_PearlWhite", 68.0, 128.0, p_shell_tree, 1, filaments[0]),
                (stl_dir / "01C_Forend_FrontShroud_PearlWhite.stl", "01C_Forend_FrontShroud_PearlWhite", 158.0, 128.0, p_shell_tree, 1, filaments[0]),
                (stl_dir / "01D_Muzzle_LilyCrown_PearlWhite.stl", "01D_Muzzle_LilyCrown_PearlWhite", 128.0, 200.0, p_shell_tree, 1, filaments[0]),
            ],
        ),
        (
            "Plate 2 - Champagne Gold (Halo Frame, Trim Rails, Collar & Hatch)",
            filaments[1],
            2,
            [
                (stl_dir / "02A_Receiver_GoldHalo_Frame.stl", "02A_Receiver_GoldHalo_Frame", 128.0, 52.0, p_spine_tree, 2, filaments[1]),
                (stl_dir / "02B_Stock_LowerGoldRail.stl", "02B_Stock_LowerGoldRail", 62.0, 134.0, p_shell_tree, 2, filaments[1]),
                (stl_dir / "02C_Grip_UpperGoldArch.stl", "02C_Grip_UpperGoldArch", 148.0, 134.0, p_spine_brim, 2, filaments[1]),
                (stl_dir / "02D_Barrel_GoldCollar_Ring.stl", "02D_Barrel_GoldCollar_Ring", 216.0, 134.0, p_zero, 2, filaments[1]),
                (stl_dir / "02E_Receiver_BatteryHatch_Gold.stl", "02E_Receiver_BatteryHatch_Gold", 88.0, 204.0, p_zero, 2, filaments[1]),
                (stl_dir / "02F_Takedown_LockPin_Gold.stl", "02F_Takedown_LockPin_Gold", 168.0, 204.0, p_solid, 2, filaments[1]),
            ],
        ),
        (
            "Plate 3 - Deep Starry Indigo (Grip, Forend Spine & 5x Solid Key Pegs)",
            filaments[2],
            3,
            [
                (stl_dir / "03A_Grip_ErgonomicCore_Indigo.stl", "03A_Grip_ErgonomicCore_Indigo", 128.0, 52.0, p_spine_brim, 3, filaments[2]),
                (stl_dir / "03B_Forend_Core_Rear_Indigo.stl", "03B_Forend_Core_Rear_Indigo", 78.0, 134.0, p_spine_brim, 3, filaments[2]),
                (stl_dir / "03C_Forend_Core_Front_Takedown_Indigo.stl", "03C_Forend_Core_Front_Takedown_Indigo", 178.0, 134.0, p_spine_brim, 3, filaments[2]),
                (stl_dir / "03D_Alignment_KeyPeg_x5_Indigo.stl", "03D_Alignment_KeyPeg_1", 68.0, 192.0, p_solid, 3, filaments[2]),
                (stl_dir / "03D_Alignment_KeyPeg_x5_Indigo.stl", "03D_Alignment_KeyPeg_2", 128.0, 192.0, p_solid, 3, filaments[2]),
                (stl_dir / "03D_Alignment_KeyPeg_x5_Indigo.stl", "03D_Alignment_KeyPeg_3", 188.0, 192.0, p_solid, 3, filaments[2]),
                (stl_dir / "03D_Alignment_KeyPeg_x5_Indigo.stl", "03D_Alignment_KeyPeg_4", 98.0, 222.0, p_solid, 3, filaments[2]),
                (stl_dir / "03D_Alignment_KeyPeg_x5_Indigo.stl", "03D_Alignment_KeyPeg_5", 158.0, 222.0, p_solid, 3, filaments[2]),
            ],
        ),
        (
            "Plate 4 - Sky Ice Blue (Lathe-Turned Barrel & Hex Takedown Spigot)",
            filaments[3],
            4,
            [
                (stl_dir / "04A_Barrel_Rear_Takedown_IceBlue.stl", "04A_Barrel_Rear_Takedown_IceBlue", 86.0, 128.0, p_spine_brim, 4, filaments[3]),
                (stl_dir / "04B_Barrel_Front_IceBlue.stl", "04B_Barrel_Front_IceBlue", 170.0, 128.0, p_spine_brim, 4, filaments[3]),
            ],
        ),
        (
            "Plate 5 - Iridescent Pastel Wing (12-Blade Layered Feather Plumes)",
            filaments[4],
            5,
            [
                (stl_dir / "05A_FeatherWing_RearPlumes_Pastel.stl", "05A_FeatherWing_RearPlumes_Pastel", 128.0, 78.0, p_shell_tree, 5, filaments[4]),
                (stl_dir / "05B_FeatherWing_FrontRoot_Pastel.stl", "05B_FeatherWing_FrontRoot_Pastel", 128.0, 174.0, p_shell_tree, 5, filaments[4]),
            ],
        ),
        (
            "Plate 6 - Translucent Ice Cyan (Hollow LED Star Core & Dorsal Jewels)",
            filaments[5],
            6,
            [
                (stl_dir / "06A_StarCore_LED_Diffuser_Front_TransCyan.stl", "06A_StarCore_LED_Diffuser_Front", 72.0, 102.0, p_diff, 6, filaments[5]),
                (stl_dir / "06B_StarCore_LED_Diffuser_Back_TransCyan.stl", "06B_StarCore_LED_Diffuser_Back", 184.0, 102.0, p_diff, 6, filaments[5]),
                (stl_dir / "06C_DorsalStar_Jewel_Half_x2_TransCyan.stl", "06C_DorsalStar_Jewel_Left", 86.0, 222.0, p_diff, 6, filaments[5]),
                (stl_dir / "06C_DorsalStar_Jewel_Half_x2_TransCyan.stl", "06C_DorsalStar_Jewel_Right", 170.0, 222.0, p_diff, 6, filaments[5]),
            ],
        ),
        (
            "Plate 7 - Translucent Ice Cyan (3x2 Flat-Split Floating Crystal Shards)",
            filaments[5],
            6,
            [
                (stl_dir / "06D_FloatingShard_1_Half_x2_TransCyan.stl", "06D_FloatingShard_1_HalfA", 78.0, 74.0, p_diff, 6, filaments[5]),
                (stl_dir / "06D_FloatingShard_1_Half_x2_TransCyan.stl", "06D_FloatingShard_1_HalfB", 78.0, 182.0, p_diff, 6, filaments[5]),
                (stl_dir / "06E_FloatingShard_2_Half_x2_TransCyan.stl", "06E_FloatingShard_2_HalfA", 128.0, 74.0, p_diff, 6, filaments[5]),
                (stl_dir / "06E_FloatingShard_2_Half_x2_TransCyan.stl", "06E_FloatingShard_2_HalfB", 128.0, 182.0, p_diff, 6, filaments[5]),
                (stl_dir / "06F_FloatingShard_3_Half_x2_TransCyan.stl", "06F_FloatingShard_3_HalfA", 178.0, 74.0, p_diff, 6, filaments[5]),
                (stl_dir / "06F_FloatingShard_3_Half_x2_TransCyan.stl", "06F_FloatingShard_3_HalfB", 178.0, 182.0, p_diff, 6, filaments[5]),
            ],
        ),
        (
            "Plate 8 - Translucent Royal Sapphire (Planar-Faceted Buttplate Crystal)",
            filaments[6],
            7,
            [
                (stl_dir / "07A_Buttplate_SapphireCrystal.stl", "07A_Buttplate_SapphireCrystal", 128.0, 128.0, p_shell_tree, 7, filaments[6]),
            ],
        ),
    ]

    print("=== Packing V2 8-Plate 0.20mm Standard Bambu Studio .3mf Kit (33 Objects, 7 Filaments) ===")
    pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=out_3mf,
        title="MW_305 Prestige Select Crystal Rose Caitlyn Rifle V2 (52in Pure Analytical Cosplay Kit)",
        quality="standard_020",
        run_audit=True,
    )
    print("PACKED & AUDITED SUCCESSFULLY:", out_3mf)


if __name__ == "__main__":
    main()
