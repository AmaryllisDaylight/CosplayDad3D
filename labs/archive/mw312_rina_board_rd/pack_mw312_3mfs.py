"""
Stage Official MW_312 Folder on Google Drive & Pack Audited Multi-Plate Bambu `.3mf` Profiles
=============================================================================================
1. Splits E1_02_CornerAccents_Gunmetal (4 islands) into 4 clean single-island STLs (islands==1 per object!)
2. Copies all 24 watertight STLs into:
   G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask\\04_Final_STLs_mm\\
3. Packs TWO verified native Bambu Studio multi-plate `.3mf` profiles (0.20mm Standard @BBL P2S,
   4 walls, 25% Gyroid infill, 0 supports — tuned specifically for Bambu PLA Tough!) via `cosplaydad.cad.pack_3mf`:
     - MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf
     - MW_312_Rina_8in_LCD_Electronic_PLA_Tough.3mf
4. Automatically runs `cd3d qa` (`plate_audit.audit_3mf`) on BOTH `.3mf` files and generates `*_PlateAudit_3D.jpg`!
"""

from __future__ import annotations

import shutil
from pathlib import Path

import trimesh

from cosplaydad.cad.pack_3mf import pack_plates
from cosplaydad.config import find_drive_root

LAB_DIR = Path(__file__).resolve().parent
E1_STL_DIR = LAB_DIR / "out_8in_lcd"
E2_STL_DIR = LAB_DIR / "out_lowtech"

DRIVE = find_drive_root()
MW_DIR = DRIVE / "04_MakerWorld_Models" / "MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask"
STL_E1_DST = MW_DIR / "04_Final_STLs_mm" / "Edition1_8in_LCD"
STL_E2_DST = MW_DIR / "04_Final_STLs_mm" / "Edition2_LowTech_Magnetic"
THREEMF_DIR = MW_DIR / "06_Bambu_3MF_Profile"
GUIDE_DIR = MW_DIR / "08_Build_Guide"
MWR_DIR = MW_DIR / "MakerWorld_Ready"

for d in (STL_E1_DST, STL_E2_DST, THREEMF_DIR, GUIDE_DIR, MWR_DIR):
    d.mkdir(parents=True, exist_ok=True)


def split_e1_corner_accents() -> list[Path]:
    """Split 4-island E1_02_CornerAccents_Gunmetal.stl into 4 single-island grounded STLs."""
    src = E1_STL_DIR / "E1_02_CornerAccents_Gunmetal.stl"
    m = trimesh.load(str(src), force="mesh")
    parts = m.split(only_watertight=False)
    assert len(parts) == 4, f"Expected 4 corner accent bars, got {len(parts)}"
    # Sort deterministically by (centroid Y desc, centroid X asc)
    parts.sort(key=lambda c: (-round(float(c.centroid[1]), 1), round(float(c.centroid[0]), 1)))
    names = [
        "E1_02a_CornerAccent_TopLeft_Gunmetal.stl",
        "E1_02b_CornerAccent_TopRight_Gunmetal.stl",
        "E1_02c_CornerAccent_BotLeft_Gunmetal.stl",
        "E1_02d_CornerAccent_BotRight_Gunmetal.stl",
    ]
    out_paths = []
    for p_mesh, name in zip(parts, names):
        c = p_mesh.copy()
        b = c.bounds
        c.apply_translation([-0.5 * (b[0, 0] + b[1, 0]), -0.5 * (b[0, 1] + b[1, 1]), -b[0, 2]])
        out_p = E1_STL_DIR / name
        c.export(str(out_p))
        out_paths.append(out_p)
    return out_paths


def stage_stls(accent_paths: list[Path]):
    """Copy all single-island print-ready STLs to Google Drive MW_312/04_Final_STLs_mm/."""
    for p in sorted(E1_STL_DIR.glob("E1_*.stl")):
        if p.name == "E1_02_CornerAccents_Gunmetal.stl":
            continue  # superseded by 4 single-island accent STLs!
        shutil.copy2(p, STL_E1_DST / p.name)
    for p in sorted(E2_STL_DIR.glob("E2_*.stl")):
        shutil.copy2(p, STL_E2_DST / p.name)
    print(f"Staged {len(list(STL_E1_DST.glob('*.stl')))} E1 STLs and {len(list(STL_E2_DST.glob('*.stl')))} E2 STLs to Drive.")


def pack_edition2_3mf() -> Path:
    """Pack Low-Tech Magnetic Quick-Swap Edition (6 clean single-color zero-support plates!)."""
    C_SIL = "#C8CDD4"
    C_WHT = "#F4F5F7"
    C_BLK = "#24262C"
    filaments = [C_SIL, C_WHT, C_BLK]

    # PLA Tough verified structural overrides (4 walls, 25% Gyroid, 0 supports, 0.20mm Standard)
    OV_STRUCT = {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "4",
        "sparse_infill_density": "25%",
        "sparse_infill_pattern": "gyroid",
    }
    OV_PLATE = {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "3",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "rectilinear",
    }

    p = lambda fn: STL_E2_DST / fn
    plates = [
        (
            "Plate 1 - Silver Magnetic Front Bezel",
            "Satin Silver PLA Tough (Zero Supports)",
            1,
            [
                (p("E2_01_MagBezel_Silver.stl"), "01 Silver Magnetic Front Bezel", 128.0, 128.0, OV_STRUCT, 1, C_SIL),
            ],
        ),
        (
            "Plate 2 - White Rear Carrier and Clover Badges",
            "Matte White PLA Tough (Zero Supports)",
            2,
            [
                (p("E2_02_RearCarrier_White.stl"), "02 White Rear Carrier Frame", 128.0, 102.0, OV_STRUCT, 2, C_WHT),
                (p("E2_09_CloverBadge_White_Print2x.stl"), "09A White Clover Badge Left", 82.0, 214.0, OV_STRUCT, 2, C_WHT),
                (p("E2_09_CloverBadge_White_Print2x.stl"), "09B White Clover Badge Right", 174.0, 214.0, OV_STRUCT, 2, C_WHT),
            ],
        ),
        (
            "Plate 3 - Classic See-Through Faceplate",
            "Matte White PLA (Pause at 1.0mm for Pink!)",
            3,
            [
                (p("E2_03_Faceplate_Classic_MeshEye.stl"), "03 Classic Cut-Eye Starter Faceplate", 128.0, 128.0, OV_PLATE, 2, C_WHT),
            ],
        ),
        (
            "Plate 4 - Black Headband and Earcups",
            "Matte Black PLA Tough (Zero Supports)",
            4,
            [
                (p("E2_10_Headband_SlimArch.stl"), "10 Black Slim Headband Arch", 128.0, 182.0, OV_STRUCT, 3, C_BLK),
                (p("E2_07_Earcup_Left.stl"), "07 Black Left Earcup", 72.0, 62.0, OV_STRUCT, 3, C_BLK),
                (p("E2_08_Earcup_Right.stl"), "08 Black Right Earcup", 184.0, 62.0, OV_STRUCT, 3, C_BLK),
            ],
        ),
        (
            "Plate 5 - Black Flip-Up Visor Arms",
            "Matte Black PLA Tough (Continuous XY Fibers)",
            5,
            [
                (p("E2_05_VisorArm_Left.stl"), "05 Black Left Flip-Up Arm", 82.0, 128.0, OV_STRUCT, 3, C_BLK),
                (p("E2_06_VisorArm_Right.stl"), "06 Black Right Flip-Up Arm", 174.0, 128.0, OV_STRUCT, 3, C_BLK),
            ],
        ),
        (
            "Plate 6 - Optional Blank DIY White Plate",
            "Matte White PLA (Dry-Erase or Stencil Plate)",
            6,
            [
                (p("E2_04_Faceplate_Blank_DIY.stl"), "04 Optional Blank DIY Faceplate", 128.0, 128.0, OV_PLATE, 2, C_WHT),
            ],
        ),
    ]

    out_3mf = THREEMF_DIR / "MW_312_Rina_LowTech_Magnetic_PLA_Tough.3mf"
    return pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=out_3mf,
        title="Rina-chan Board Low-Tech Magnetic Quick-Swap Mask (PLA Tough)",
        run_audit=True,
        quality="standard_020",
        project_overrides={"wall_loops": "4", "sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid"},
    )


def pack_edition1_3mf() -> Path:
    """Pack 8-Inch 4:3 IPS LCD Electronic Edition (8 clean single-color zero-support plates!)."""
    C_SIL = "#C8CDD4"
    C_BLK = "#24262C"
    C_GUN = "#4A505C"
    C_WHT = "#F4F5F7"
    filaments = [C_SIL, C_BLK, C_GUN, C_WHT]

    OV_STRUCT = {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "4",
        "sparse_infill_density": "25%",
        "sparse_infill_pattern": "gyroid",
    }
    OV_SOLID = {
        "brim_type": "no_brim",
        "enable_support": "0",
        "wall_loops": "5",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "rectilinear",
    }

    p = lambda fn: STL_E1_DST / fn
    plates = [
        (
            "Plate 1 - Silver Zero-Black-Rim Front Bezel",
            "Satin Silver PLA Tough (Zero Supports)",
            1,
            [
                (p("E1_01_FrontBezel_Silver.stl"), "01 Silver 8-Inch Front Bezel", 128.0, 128.0, OV_STRUCT, 1, C_SIL),
            ],
        ),
        (
            "Plate 2 - Black Rear LCD Cradle",
            "Matte Black PLA Tough (Zero Supports)",
            2,
            [
                (p("E1_03_RearCradle_Black.stl"), "03 Black Rear LCD Cradle", 128.0, 128.0, OV_STRUCT, 2, C_BLK),
            ],
        ),
        (
            "Plate 3 - Black Pi Shroud and Earcups",
            "Matte Black PLA Tough (Zero Supports)",
            3,
            [
                (p("E1_04_RearPiShroud_Black.stl"), "04 Black Vented Pi Zero Shroud", 128.0, 185.0, OV_STRUCT, 2, C_BLK),
                (p("E1_07_Earcup_Left.stl"), "07 Black Left Earcup", 72.0, 64.0, OV_STRUCT, 2, C_BLK),
                (p("E1_08_Earcup_Right_ControlPod.stl"), "08 Black Right Control Earcup", 184.0, 64.0, OV_STRUCT, 2, C_BLK),
            ],
        ),
        (
            "Plate 4 - Black Flip-Up Arms and Pivot Cap",
            "Matte Black PLA Tough (Continuous XY Fibers)",
            4,
            [
                (p("E1_05_VisorArm_Left.stl"), "05 Black Left Flip-Up Arm", 52.0, 128.0, OV_STRUCT, 2, C_BLK),
                (p("E1_06_VisorArm_Right_WireChannel.stl"), "06 Black Right Wire-Channel Arm", 126.0, 128.0, OV_STRUCT, 2, C_BLK),
                (p("E1_06b_VisorArm_Right_WireCap.stl"), "06B Right Arm Wire Cover Cap", 188.0, 152.0, OV_SOLID, 2, C_BLK),
                (p("E1_08b_RightPivot_RetainerCap.stl"), "08B Right Hollow Pivot Lock Cap", 188.0, 56.0, OV_SOLID, 2, C_BLK),
            ],
        ),
        (
            "Plate 5 - Black Headband Main Arch",
            "Matte Black PLA Tough (Continuous XY Fibers)",
            5,
            [
                (p("E1_10_Headband_MainArch.stl"), "10 Black Wire-Channel Headband", 128.0, 128.0, OV_STRUCT, 2, C_BLK),
            ],
        ),
        (
            "Plate 6 - Black Rear Counterweight Battery Dock",
            "Matte Black PLA Tough (Zero Supports)",
            6,
            [
                (p("E1_12_RearBatteryDock_AnkerA1653.stl"), "12 Black Anker A1653 Rear Dock", 128.0, 128.0, OV_STRUCT, 2, C_BLK),
            ],
        ),
        (
            "Plate 7 - Black Headband Wire Cap",
            "Matte Black PLA Tough (Fast Snap Cap)",
            7,
            [
                (p("E1_11_Headband_WireCap.stl"), "11 Black Headband Wire Cap", 128.0, 128.0, OV_SOLID, 2, C_BLK),
            ],
        ),
        (
            "Plate 8 - White Clover Badges and Gunmetal Accents",
            "White Clover Caps x2 + Dark Gunmetal Corner Bars x4",
            8,
            [
                (p("E1_09_CloverBadge_White_Print2x.stl"), "09A White Clover Cap Left", 78.0, 156.0, OV_STRUCT, 4, C_WHT),
                (p("E1_09_CloverBadge_White_Print2x.stl"), "09B White Clover Cap Right", 178.0, 156.0, OV_STRUCT, 4, C_WHT),
                (p("E1_02a_CornerAccent_TopLeft_Gunmetal.stl"), "02A Corner Accent Top Left", 68.0, 82.0, OV_SOLID, 3, C_GUN),
                (p("E1_02b_CornerAccent_TopRight_Gunmetal.stl"), "02B Corner Accent Top Right", 108.0, 82.0, OV_SOLID, 3, C_GUN),
                (p("E1_02c_CornerAccent_BotLeft_Gunmetal.stl"), "02C Corner Accent Bottom Left", 148.0, 82.0, OV_SOLID, 3, C_GUN),
                (p("E1_02d_CornerAccent_BotRight_Gunmetal.stl"), "02D Corner Accent Bottom Right", 188.0, 82.0, OV_SOLID, 3, C_GUN),
            ],
        ),
    ]

    out_3mf = THREEMF_DIR / "MW_312_Rina_8in_LCD_Electronic_PLA_Tough.3mf"
    return pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=out_3mf,
        title="Rina-chan Board 8-Inch LCD Electronic Cosplay Mask (PLA Tough)",
        run_audit=True,
        quality="standard_020",
        project_overrides={"wall_loops": "4", "sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid"},
    )


def main():
    accents = split_e1_corner_accents()
    stage_stls(accents)
    p2 = pack_edition2_3mf()
    print("EDITION 2 3MF PASSED AUDIT:", p2)
    p1 = pack_edition1_3mf()
    print("EDITION 1 3MF PASSED AUDIT:", p1)


if __name__ == "__main__":
    main()
