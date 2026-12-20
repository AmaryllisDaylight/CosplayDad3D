#!/usr/bin/env python3
"""
Native Bambu Studio H2S (340x320x340) & P2S (256x256x256) `.3mf` Builder & Live CLI Slicer
for `MW_95 v5` (Flush Micro Saw-Tooth Dragon — ZERO Clown Collars, ZERO Under-Chin Leak!).

Builds & LIVE-SLICES 7 printer-matched `.3mf` packages directly into `06_Bambu_3MF_Profile/`:
  [2-LIGHT DUAL-COLOR — ULTRA-STEALTH DIRECT-PORE FLAGSHIP (NO STENCIL CARDS NEEDED!)]
    1. `MW95v5_2Light_DirectPore_H2S_LARGE_2Plate.3mf`     (H2S 340x320: Giant 12.5" 1-Spool Bust + Dual Core + Masks)
    2. `MW95v5_2Light_DirectPore_P2S_Compact_2Plate.3mf`   (P2S 256x256: Compact 9.6" Bust + Dual Core + Masks)
  [2-LIGHT DUAL-COLOR — SWAPPABLE 3-PACK FLUSH SAW-TOOTH]
    3. `MW95v5_2Light_LouverSwap_H2S_LARGE_2Plate.3mf`     (H2S 340x320: Giant 12.5" Bust + Dual Core + All 3 Card Packs + Masks)
    4. `MW95v5_2Light_LouverSwap_P2S_Compact_2Plate.3mf`   (P2S 256x256: Compact 9.6" Bust + Dual Core + All 3 Card Packs + Masks)
    5. `MW95v5_2Light_P2S_3Printer_FastStart.3mf`          (P2S 256x256: 3-Plate 0-Support Fast Test across 3 idle printers!)
  [1-LIGHT ZERO-GAP — ULTRA-STEALTH DIRECT-PORE SAW-TOOTH]
    6. `MW95v5_1Light_DirectPore_H2S_LARGE_2Plate.3mf`     (H2S 340x320: Giant 12.5" 1-Light Bust + Single Core + Masks)
    7. `MW95v5_1Light_DirectPore_P2S_Compact_2Plate.3mf`   (P2S 256x256: Compact 9.6" 1-Light Bust + Single Core + Masks)
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_mw95_v4_bambu_3mfs import BMF_DIR, PROJ_DIR, export_verified_3mf

V5_DIR = PROJ_DIR / "04_Blender_Working" / "v5_MicroSawtooth"


def main() -> None:
    BMF_DIR.mkdir(parents=True, exist_ok=True)
    skip_existing = "--skip-existing" in sys.argv
    stats_path = V5_DIR / "mw95_v5_slice_stats.json"
    all_stats = json.loads(stats_path.read_text(encoding="utf-8")) if (skip_existing and stats_path.exists()) else []
    done_files = {s["file"] for s in all_stats}

    if not skip_existing:
        # Remove superseded v4 clown-collar .3mfs from 06_Bambu_3MF_Profile (their STLs stay archived in v4 folder)
        for old in list(BMF_DIR.glob("MW95v4_*.3mf")):
            old.unlink()
            print("Cleared superseded v4 .3mf from 06_Bambu_3MF_Profile:", old.name)

    def run_job(out_3mf: Path, printer: str, plates_spec, title: str):
        if skip_existing and out_3mf.exists() and out_3mf.name in done_files:
            print(f"  [SKIP EXISTING] {out_3mf.name}", flush=True)
            return
        st = export_verified_3mf(out_3mf, printer, plates_spec, title=title)
        all_stats[:] = [s for s in all_stats if s["file"] != out_3mf.name] + [st]
        stats_path.write_text(json.dumps(all_stats, indent=2), encoding="utf-8")

    # 3 solid walls + 12% Lightning infill keeps giant 12.5" H2S busts UNDER 1 single 1kg spool & super crisp!
    OV_BUST_H2S = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "default",
        "support_threshold_angle": "25",
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.2",
        "brim_type": "outer_only",
        "brim_width": "5",
        "wall_loops": "3",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "lightning",
    }
    OV_BUST_P2S = dict(OV_BUST_H2S, brim_width="4", sparse_infill_density="10%", sparse_infill_pattern="gyroid")
    OV_SLEEVE = {
        "enable_support": "0",
        "brim_type": "outer_only",
        "brim_width": "5",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
    }
    OV_CORE = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
    }
    OV_OPTIC_SOLID = {
        "enable_support": "0",
        "brim_type": "no_brim",
        "wall_loops": "4",
        "sparse_infill_density": "100%",
        "sparse_infill_pattern": "alignedrectilinear",
    }

    d2_h2s_dp = V5_DIR / "2Light_H2S_direct_pores"
    d2_p2s_dp = V5_DIR / "2Light_P2S_direct_pores"
    d2_h2s_ls = V5_DIR / "2Light_H2S_louver_swap"
    d2_p2s_ls = V5_DIR / "2Light_P2S_louver_swap"
    d1_h2s_dp = V5_DIR / "1Light_H2S_direct_pores"
    d1_p2s_dp = V5_DIR / "1Light_P2S_direct_pores"

    # 1) 2-LIGHT DIRECT-PORE — H2S LARGE FLAGSHIP (Cardless Ultra-Stealth Frostfire/Magma!)
    run_job(
        BMF_DIR / "MW95v5_2Light_DirectPore_H2S_LARGE_2Plate.3mf", "H2S",
        [
            (
                "Plate 1 - H2S LARGE 12.5in 2-Light Direct-Pore Saw-Tooth Bust (Any Color PLA, 1-Spool Lightning)",
                [(d2_h2s_dp / "01_MW95v5_2L_H2S_direct_pores_Bust.stl", "01_H2S_2L_DirectPore_Bust", 170.0, 160.0, 2, 90.0, OV_BUST_H2S)],
            ),
            (
                "Plate 2 - H2S Matte Black Dual-LED Core + 2x Aperture Masks (0 Supports, No Cards Needed!)",
                [
                    (d2_h2s_dp / "03_MW95v5_2L_H2S_direct_pores_DualCore.stl", "03_H2S_DualStar_Core",  120.0, 160.0, 1, 0.0, OV_CORE),
                    (d2_h2s_dp / "05_MW95v5_2L_H2S_direct_pores_Masks.stl",    "05_Masks_LED1_1p2_1p5", 220.0, 185.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s_dp / "05_MW95v5_2L_H2S_direct_pores_Masks.stl",    "05_Masks_LED2_1p2_1p5", 220.0, 135.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v5 2-Light Direct-Pore Saw-Tooth Dragon - H2S LARGE 12.5in",
    )

    # 2) 2-LIGHT DIRECT-PORE — P2S COMPACT FLAGSHIP (Cardless Ultra-Stealth!)
    run_job(
        BMF_DIR / "MW95v5_2Light_DirectPore_P2S_Compact_2Plate.3mf", "P2S",
        [
            (
                "Plate 1 - P2S Compact 9.6in 2-Light Direct-Pore Saw-Tooth Bust (Any Color PLA)",
                [(d2_p2s_dp / "01_MW95v5_2L_P2S_direct_pores_Bust.stl", "01_P2S_2L_DirectPore_Bust", 128.0, 128.0, 2, 0.0, OV_BUST_P2S)],
            ),
            (
                "Plate 2 - P2S Matte Black Dual-LED Core + 2x Aperture Masks (0 Supports, No Cards Needed!)",
                [
                    (d2_p2s_dp / "03_MW95v5_2L_P2S_direct_pores_DualCore.stl", "03_P2S_DualStar_Core",   95.0, 128.0, 1, 0.0, OV_CORE),
                    (d2_p2s_dp / "05_MW95v5_2L_P2S_direct_pores_Masks.stl",    "05_Masks_LED1_1p2_1p5", 178.0, 150.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_dp / "05_MW95v5_2L_P2S_direct_pores_Masks.stl",    "05_Masks_LED2_1p2_1p5", 178.0, 106.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v5 2-Light Direct-Pore Saw-Tooth Dragon - P2S Compact",
    )

    # 3) 2-LIGHT LOUVER-SWAP — H2S LARGE (Swappable 3-Pack Flush Saw-Tooth!)
    run_job(
        BMF_DIR / "MW95v5_2Light_LouverSwap_H2S_LARGE_2Plate.3mf", "H2S",
        [
            (
                "Plate 1 - H2S LARGE 12.5in 2-Light Louver-Swap Saw-Tooth Bust (Any Color PLA, 1-Spool Lightning)",
                [(d2_h2s_ls / "01_MW95v5_2L_H2S_louver_swap_Bust.stl", "01_H2S_2L_LouverSwap_Bust", 170.0, 160.0, 2, 90.0, OV_BUST_H2S)],
            ),
            (
                "Plate 2 - H2S Matte Black Dual-LED Core + ALL 3 Dual-Color Card Packs + 2x Masks (0 Supports)",
                [
                    (d2_h2s_ls / "03_MW95v5_2L_H2S_louver_swap_DualCore.stl",    "03_H2S_DualStar_Core",   52.0, 160.0, 1, 0.0, OV_CORE),
                    (d2_h2s_ls / "04A_MW95v5_2L_H2S_louver_swap_Frostfire_LR.stl",  "04A_Frostfire_LR",   210.0, 260.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s_ls / "04B_MW95v5_2L_H2S_louver_swap_EldenTwin_LR.stl",  "04B_EldenTwin_LR",   210.0, 198.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s_ls / "04C_MW95v5_2L_H2S_louver_swap_MechaMagma_LR.stl", "04C_MechaMagma_LR",  210.0, 136.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s_ls / "05_MW95v5_2L_H2S_louver_swap_Masks.stl",       "05_Masks_LED1_1p2_1p5", 162.0,  68.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_h2s_ls / "05_MW95v5_2L_H2S_louver_swap_Masks.stl",       "05_Masks_LED2_1p2_1p5", 232.0,  68.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v5 2-Light Swappable 3-Pack Saw-Tooth Dragon - H2S LARGE 12.5in",
    )

    # 4) 2-LIGHT LOUVER-SWAP — P2S COMPACT (Swappable 3-Pack Flush Saw-Tooth!)
    run_job(
        BMF_DIR / "MW95v5_2Light_LouverSwap_P2S_Compact_2Plate.3mf", "P2S",
        [
            (
                "Plate 1 - P2S Compact 9.6in 2-Light Louver-Swap Saw-Tooth Bust (Any Color PLA)",
                [(d2_p2s_ls / "01_MW95v5_2L_P2S_louver_swap_Bust.stl", "01_P2S_2L_LouverSwap_Bust", 128.0, 128.0, 2, 0.0, OV_BUST_P2S)],
            ),
            (
                "Plate 2 - P2S Matte Black Dual-LED Core + ALL 3 Dual-Color Card Packs + 2x Masks (0 Supports)",
                [
                    (d2_p2s_ls / "03_MW95v5_2L_P2S_louver_swap_DualCore.stl",       "03_P2S_DualStar_Core",   38.0, 128.0, 1, 0.0, OV_CORE),
                    (d2_p2s_ls / "04A_MW95v5_2L_P2S_louver_swap_Frostfire_LR.stl",  "04A_Frostfire_LR",      162.0, 214.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "04B_MW95v5_2L_P2S_louver_swap_EldenTwin_LR.stl",  "04B_EldenTwin_LR",      162.0, 162.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "04C_MW95v5_2L_P2S_louver_swap_MechaMagma_LR.stl", "04C_MechaMagma_LR",     162.0, 110.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "05_MW95v5_2L_P2S_louver_swap_Masks.stl",          "05_Masks_LED1_1p2_1p5", 124.0,  52.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "05_MW95v5_2L_P2S_louver_swap_Masks.stl",          "05_Masks_LED2_1p2_1p5", 196.0,  52.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v5 2-Light Swappable 3-Pack Saw-Tooth Dragon - P2S Compact",
    )

    # 5) 2-LIGHT P2S 3-PRINTER PARALLEL FAST START (~2h Wall Clock, 0 Supports!)
    run_job(
        BMF_DIR / "MW95v5_2Light_P2S_3Printer_FastStart.3mf", "P2S",
        [
            (
                "Plate 1 - P2S 0-Support Fast Dual-Light Bench Sleeve",
                [(d2_p2s_ls / "02_MW95v5_2L_P2S_louver_swap_FastBenchSleeve.stl", "02_P2S_FastBenchSleeve", 128.0, 128.0, 1, 0.0, OV_SLEEVE)],
            ),
            (
                "Plate 2 - P2S 0-Support Reusable Dual-Star WingCore (Works in Bust & Sleeve!)",
                [(d2_p2s_ls / "03_MW95v5_2L_P2S_louver_swap_DualCore.stl", "03_P2S_DualStar_Core", 128.0, 128.0, 1, 0.0, OV_CORE)],
            ),
            (
                "Plate 3 - P2S ALL 3 Dual-Color Card Packs + 2x Masks (0 Supports)",
                [
                    (d2_p2s_ls / "04A_MW95v5_2L_P2S_louver_swap_Frostfire_LR.stl",  "04A_Frostfire_LR",      128.0, 214.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "04B_MW95v5_2L_P2S_louver_swap_EldenTwin_LR.stl",  "04B_EldenTwin_LR",      128.0, 162.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "04C_MW95v5_2L_P2S_louver_swap_MechaMagma_LR.stl", "04C_MechaMagma_LR",     128.0, 110.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "05_MW95v5_2L_P2S_louver_swap_Masks.stl",          "05_Masks_LED1_1p2_1p5",  92.0,  52.0, 1, 0.0, OV_OPTIC_SOLID),
                    (d2_p2s_ls / "05_MW95v5_2L_P2S_louver_swap_Masks.stl",          "05_Masks_LED2_1p2_1p5", 164.0,  52.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v5 2-Light Dual-Color 3-Printer Fast Start - P2S (0 Supports)",
    )

    # 6) 1-LIGHT DIRECT-PORE — H2S LARGE (Cardless Ultra-Stealth Zero-Gap Valstrax!)
    run_job(
        BMF_DIR / "MW95v5_1Light_DirectPore_H2S_LARGE_2Plate.3mf", "H2S",
        [
            (
                "Plate 1 - H2S LARGE 12.5in 1-Light Direct-Pore Saw-Tooth Bust (Any Color PLA, 1-Spool Lightning)",
                [(d1_h2s_dp / "01_MW95v5_1L_H2S_direct_pores_Bust.stl", "01_H2S_1L_DirectPore_Bust", 170.0, 160.0, 2, 90.0, OV_BUST_H2S)],
            ),
            (
                "Plate 2 - H2S Matte Black 1-Light Core + Aperture Masks (0 Supports, No Cards Needed!)",
                [
                    (d1_h2s_dp / "03_MW95v5_1L_H2S_direct_pores_Core.stl",  "03_H2S_SingleStar_Core", 128.0, 160.0, 1, 0.0, OV_CORE),
                    (d1_h2s_dp / "05_MW95v5_1L_H2S_direct_pores_Masks.stl", "05_Masks_1p2_1p5",       225.0, 160.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v5 1-Light Direct-Pore Saw-Tooth Dragon - H2S LARGE 12.5in",
    )

    # 7) 1-LIGHT DIRECT-PORE — P2S COMPACT (Cardless Ultra-Stealth Zero-Gap Valstrax!)
    run_job(
        BMF_DIR / "MW95v5_1Light_DirectPore_P2S_Compact_2Plate.3mf", "P2S",
        [
            (
                "Plate 1 - P2S Compact 9.6in 1-Light Direct-Pore Saw-Tooth Bust (Any Color PLA)",
                [(d1_p2s_dp / "01_MW95v5_1L_P2S_direct_pores_Bust.stl", "01_P2S_1L_DirectPore_Bust", 128.0, 128.0, 2, 0.0, OV_BUST_P2S)],
            ),
            (
                "Plate 2 - P2S Matte Black 1-Light Core + Aperture Masks (0 Supports, No Cards Needed!)",
                [
                    (d1_p2s_dp / "03_MW95v5_1L_P2S_direct_pores_Core.stl",  "03_P2S_SingleStar_Core", 100.0, 128.0, 1, 0.0, OV_CORE),
                    (d1_p2s_dp / "05_MW95v5_1L_P2S_direct_pores_Masks.stl", "05_Masks_1p2_1p5",       182.0, 128.0, 1, 0.0, OV_OPTIC_SOLID),
                ],
            ),
        ],
        title="MW_95 v5 1-Light Direct-Pore Saw-Tooth Dragon - P2S Compact",
    )

    # Clean all _tmp_*.stl files in v5 subfolders
    for sub in V5_DIR.iterdir():
        if sub.is_dir():
            for tmp in sub.glob("_tmp_*.stl"):
                tmp.unlink()
    print("\nALL 7 BAMBU STUDIO v5 H2S & P2S .3MF FILES CLI-VERIFIED & LIVE-SLICED!", flush=True)


if __name__ == "__main__":
    main()
