#!/usr/bin/env python3
"""
@CosplayDad3D — 24-Model Catalog Cover Refresh Builder (v2.0)
=============================================================
Redesigns the 21 formula-based MakerWorld covers across all 4 priority tiers
using `cover_style_engine.py` while intentionally preserving the 3 standout
real-photo, no-text outliers (`MW_31` Chainmail Sheet [#1 downloads], `MW_35`
Holy Hand Grenade, and `MW_28` Demonic Skull War Hammer).

SAFETY DEFAULT (`--stage-only`, default=True):
  - NEVER overwrites live `01_Cover_Web_4x3_2400x1800.jpg` or `02_Cover_App_3x4_1800x2400.jpg`
    until the user approves the 120px before/after thumbnails!
  - Writes all staged 2400x1800 (4:3 Web) & 1800x2400 (3:4 App) covers to:
    `!cosplaydad3d/08_Instagram_Advertising_And_MakerWorld_Funnel/_Cover_Refresh_v2_Staging/`
  - Generates exact 120px Before/After review sheets and full 24-model 120px profile grid comparisons.

POST-APPROVAL DEPLOYMENT:
  - Run `python scripts/refresh_makerworld_covers_v2.py --apply` to archive old v1 covers
    to `_Backup_Covers_v1/` inside each model's `MakerWorld_Ready/` (or `MakerWorld_Polish_Ready/`)
    and copy the approved v2 covers into place.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import path_config  # noqa: E402
from cover_style_engine import (  # noqa: E402
    CATEGORY_THEMES,
    CoverSpec,
    build_before_after_sheet,
    build_catalog_grid_120px,
    record_cover_in_registry,
    render_cover,
)

ROOT = path_config.find_drive_root()
STAGING_ROOT = ROOT / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "_Cover_Refresh_v2_Staging"
REGISTRY_PATH = ROOT / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"
TT03_HERO_DEFAULT = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\82f12384-4b5b-46f1-a7bd-b71164261b57\tt03_converters_3q_miniscale_hero_v2_1797423944267.jpg"
)


def build_catalog_entries(tt03_hero_path: Path) -> list[dict[str, Any]]:
    """Return ordered list of all 24 catalog entries (21 redesigned + 3 preserved outliers)."""
    M = ROOT / "04_MakerWorld_Models"
    TT = ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite"
    PAR = ROOT / "06_Parametric_Suites"

    # Also copy TT03 generated real-print anchored hero into TT03 folder once it exists
    tt03_src = tt03_hero_path if tt03_hero_path.exists() else (
        TT / "03_Base_Size_Converters/MakerWorld_Ready/03_RealLife_1_FourConverters_3Q_Stage_4x3.jpg"
    )

    return [
        # =====================================================================
        # PRIORITY 1 — THE 3 FILIGREE BAUBLES (+ SNOWFLAKE ORNAMENT IN P4)
        # Category: Ornaments / Baubles -> Heirloom Gold (#F5CE57)
        # =====================================================================
        {
            "priority": 1,
            "changed": True,
            "model_id": "MW_19",
            "short_name": "Cat Butt Bauble",
            "category": "ornaments",
            "before_web": M / "MW_19_Cat_Butt_Christmas_Ornament_Bauble/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_19_Cat_Butt_Christmas_Ornament_Bauble/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_19_Cat_Butt_Christmas_Ornament_Bauble/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Centered Hero (~70%) • Cyan-L / Gold-R",
            "comp_summary_2": "Deep navy bg • Gold pill + gold sub",
            "spec": CoverSpec(
                model_id="MW_19",
                model_name="Cat Butt Filigree Christmas Bauble - Tree Prank!",
                category="ornaments",
                layout="top_center",
                src_path=str(M / "MW_19_Cat_Butt_Christmas_Ornament_Bauble/07_Real_Print_Photos/03_EmberStage_Shot03_80deg_teal_and_gold_4x3_2400x1800.jpg"),
                badge_text="STEALTH HOLIDAY PRANK  •  1-PIECE PRINT",
                title_text="CAT BUTT FILIGREE BAUBLE",
                sub_text="CLASSY FROM 5 FT  •  360° SNEAKY CAT RELIEF UP CLOSE",
                bottom_pills=["INTEGRATED HANGING LOOP", "280K CRISP STL + .3MF"],
                focus_xy=(0.50, 0.50),
                zoom=1.06,
                pad_top=0.11,
                rim_rgb=(56, 210, 240),
                rim_direction="none",
                rim_strength=0.0,
                bg_tint_rgb=(7, 13, 24),
                bg_glow_rgb=(36, 138, 195),
                bg_glow_center=(0.38, 0.58),
                bg_glow_strength=0.45,
                scrim_opacity=0.88,
                scrim_frac=0.30,
                contrast=1.07,
                saturation=1.08,
                priority=1,
                hero_scale_pct=70,
                composition_note="Centered hero keeping signature cyan-left / gold-right split on midnight navy",
            ),
        },
        {
            "priority": 1,
            "changed": True,
            "model_id": "MW_18",
            "short_name": "Botanical Bauble",
            "category": "ornaments",
            "before_web": M / "MW_18_Christmas_Ornamental_Ball/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_18_Christmas_Ornamental_Ball/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_18_Christmas_Ornamental_Ball/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Tight Macro Crop (~90%) • Green/Gold",
            "comp_summary_2": "Forest evergreen tint • R-rim / L-gold",
            "spec": CoverSpec(
                model_id="MW_18",
                model_name="Botanical Filigree Christmas Tree Bauble Ornament",
                category="ornaments",
                layout="macro_bleed",
                src_path=str(M / "MW_18_Christmas_Ornamental_Ball/07_Real_Print_Photos/01_EmberStage_HERO_0deg_dark_hero_plus_4x3_2400x1800.jpg"),
                badge_text="HEIRLOOM BOTANICAL ORNAMENT  •  1-PIECE PRINT",
                title_text="BOTANICAL FILIGREE BAUBLE",
                sub_text="360° OPENWORK FLORAL, VINE & WOODLAND SCROLLWORK",
                bottom_pills=None,
                focus_xy=(0.50, 0.47),
                zoom=1.40,
                pad_top=0.11,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.28,
                relight_bauble_mode="green_gold",
                bg_tint_rgb=(6, 17, 11),
                scrim_opacity=0.86,
                scrim_frac=0.27,
                contrast=1.06,
                saturation=1.06,
                priority=1,
                hero_scale_pct=90,
                composition_note="Tight 90% macro crop relit warm gold-left / emerald-green-right on dark evergreen backdrop",
            ),
        },
        {
            "priority": 1,
            "changed": True,
            "model_id": "MW_30",
            "short_name": "Sneaky Middle Finger",
            "category": "ornaments",
            "before_web": M / "MW_30_Middle_Finger_Lattice_Christmas_Ornament/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_30_Middle_Finger_Lattice_Christmas_Ornament/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_30_Middle_Finger_Lattice_Christmas_Ornament/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Off-Center Right (74%) • Purple/Gold",
            "comp_summary_2": "Royal plum bg • Left-aligned editorial",
            "spec": CoverSpec(
                model_id="MW_30",
                model_name="Sneaky Middle Finger Filigree Christmas Bauble!",
                category="ornaments",
                layout="left_split",
                src_path=str(M / "MW_30_Middle_Finger_Lattice_Christmas_Ornament/07_Real_Print_Photos/02_EmberStage_Shot02_0deg_grazing_ice_4x3_2400x1800.jpg"),
                badge_text="ULTIMATE TREE PRANK",
                title_text="SNEAKY\nMIDDLE FINGER\nBAUBLE",
                sub_text="CLASSY AT 5 FT • 360° PRANK LATTICE",
                bottom_pills=["WHITE ELEPHANT HIT", "1-PIECE .3MF"],
                focus_xy=(0.45, 0.50),
                zoom=1.00,
                pad_top=0.04,
                pad_left=0.34,
                pad_right=0.08,
                app_focus_xy=(0.50, 0.51),
                app_zoom=1.14,
                relight_bauble_mode="purple_gold",
                bg_tint_rgb=(15, 7, 23),
                scrim_opacity=0.84,
                scrim_frac=0.46,
                contrast=1.06,
                saturation=1.08,
                priority=1,
                hero_scale_pct=74,
                composition_note="Off-center right hero with left-aligned text; relit gold-left / royal-purple-right on plum backdrop",
            ),
        },

        # =====================================================================
        # PRIORITY 2 — THE 5 SHELF / BOOK SITTERS
        # Category: Shelf / Book Sitters -> Warm Amber (#EB7A14)
        # =====================================================================
        {
            "priority": 2,
            "changed": True,
            "model_id": "MW_83",
            "short_name": "Basset Hound Pup",
            "category": "shelf_sitters",
            "before_web": M / "MW_83_Floppy_Eared_Basset_Hound_Pup/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_83_Floppy_Eared_Basset_Hound_Pup/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_83_Floppy_Eared_Basset_Hound_Pup/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "In-Context Bookshelf (Wide 72%)",
            "comp_summary_2": "Walnut ledge + library books • Amber",
            "spec": CoverSpec(
                model_id="MW_83",
                model_name="Floppy-Eared Basset Hound Pup - Shelf Sitter",
                category="shelf_sitters",
                layout="lifestyle_context",
                src_path=str(M / "MW_83_Floppy_Eared_Basset_Hound_Pup/MakerWorld_Ready/06b_Gallery_1b_Bookshelf_Clean_4x3.jpg"),
                badge_text="SHELF-EDGE COMPANIONS  •  1-PIECE PRINT",
                title_text="FLOPPY-EARED BASSET PUP",
                sub_text="OVERHANGING EARS  •  ANTI-ROCK SHELF LEDGE SITTER",
                bottom_pills=["FITS A1 MINI & ALL BAMBU", "DEAD-FLAT BASE"],
                focus_xy=(0.50, 0.48),
                zoom=1.02,
                pad_top=0.06,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.05,
                rim_direction="left",
                rim_strength=0.22,
                bg_glow_strength=0.14,
                scrim_opacity=0.84,
                scrim_frac=0.29,
                contrast=1.05,
                saturation=1.06,
                priority=2,
                hero_scale_pct=72,
                composition_note="Wide in-context walnut bookshelf lifestyle shot with warm amber category accent",
            ),
        },
        {
            "priority": 2,
            "changed": True,
            "model_id": "MW_82",
            "short_name": "Sleeping Highland Cow",
            "category": "shelf_sitters",
            "before_web": M / "MW_82_Sleeping_Shelf_Highland_Cow/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_82_Sleeping_Shelf_Highland_Cow/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_82_Sleeping_Shelf_Highland_Cow/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Tight Macro Crop (~90%) • No Turntable",
            "comp_summary_2": "Shaggy coat fills frame • Amber R-rim",
            "spec": CoverSpec(
                model_id="MW_82",
                model_name="Sleeping Shelf Highland Cow - Ledge Sitter",
                category="shelf_sitters",
                layout="macro_bleed",
                src_path=str(M / "MW_82_Sleeping_Shelf_Highland_Cow/07_Real_Print_Photos/01_EmberStage_HERO_0deg_tile01_catalog_white_4x3_2400x1800.jpg"),
                badge_text="SHELF-EDGE COMPANIONS  •  1-PIECE PRINT",
                title_text="SLEEPING HIGHLAND COW",
                sub_text="SHAGGY LAYERED FUR  •  32.6MM DRAPED LEDGE TAIL",
                bottom_pills=None,
                focus_xy=(0.49, 0.50),
                zoom=1.54,
                pad_top=0.05,
                app_focus_xy=(0.49, 0.49),
                app_zoom=1.28,
                rim_direction="right",
                rim_strength=0.48,
                bg_glow_center=(0.52, 0.58),
                bg_glow_strength=0.38,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.27,
                contrast=1.08,
                saturation=1.10,
                priority=2,
                hero_scale_pct=90,
                composition_note="Tight 90% macro crop filling frame with shaggy horns & coat; turntable eliminated; warm amber R-rim",
            ),
        },
        {
            "priority": 2,
            "changed": True,
            "model_id": "MW_91",
            "short_name": "Shelf Octopus",
            "category": "shelf_sitters",
            "before_web": M / "MW_91_Curled_Tentacle_Shelf_Octopus/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_91_Curled_Tentacle_Shelf_Octopus/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_91_Curled_Tentacle_Shelf_Octopus/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Off-Center Right (78%) • Neg. Space",
            "comp_summary_2": "Left-aligned editorial • Amber L-rim",
            "spec": CoverSpec(
                model_id="MW_91",
                model_name="Curled-Tentacle Shelf Octopus - Ledge Sitter",
                category="shelf_sitters",
                layout="left_split",
                src_path=str(M / "MW_91_Curled_Tentacle_Shelf_Octopus/07_Real_Print_Photos/04_EmberStage_Shot04_0deg_warm_bronze_4x3_2400x1800.jpg"),
                badge_text="SHELF-EDGE COMPANIONS",
                title_text="SHELF-EDGE\nKRAKEN\nOCTOPUS",
                sub_text="DRAPED FRONT TENTACLES • 360° SKIN RELIEF",
                bottom_pills=["1-PIECE .3MF", "FITS A1 MINI"],
                focus_xy=(0.48, 0.50),
                zoom=1.00,
                pad_top=0.04,
                pad_left=0.36,
                pad_right=0.08,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.08,
                rim_direction="left",
                rim_strength=0.46,
                bg_glow_center=(0.68, 0.54),
                bg_glow_strength=0.36,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.46,
                contrast=1.08,
                saturation=1.08,
                priority=2,
                hero_scale_pct=78,
                composition_note="Off-center right bronze octopus with left negative space and left-aligned amber typography",
            ),
        },
        {
            "priority": 2,
            "changed": True,
            "model_id": "MW_74",
            "short_name": "Baby Dragon Nest Book",
            "category": "shelf_sitters",
            "before_web": M / "MW_74_Baby_Dragon_Nest_In_Book/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_74_Baby_Dragon_Nest_In_Book/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_74_Baby_Dragon_Nest_In_Book/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "3/4 Spine Angle (78%) • Off-Center Left",
            "comp_summary_2": "Right-aligned editorial • Amber R-rim",
            "spec": CoverSpec(
                model_id="MW_74",
                model_name="Baby Dragon Nest in Book - Carved Tome Book Nook",
                category="shelf_sitters",
                layout="right_split",
                src_path=str(M / "MW_74_Baby_Dragon_Nest_In_Book/07_Real_Print_Photos/03_EmberStage_Shot03_270deg_sculpted_3_4_4x3_2400x1800.jpg"),
                badge_text="SHELF-EDGE COMPANIONS",
                title_text="DRAGON NEST\nBOOK NOOK",
                sub_text="190.5MM CARVED TOME • OVERHANGING TAIL",
                bottom_pills=["HARDCOVER SCALE", "1-PIECE .3MF"],
                focus_xy=(0.52, 0.50),
                zoom=1.00,
                pad_top=0.04,
                pad_left=0.08,
                pad_right=0.38,
                app_focus_xy=(0.50, 0.51),
                app_zoom=1.10,
                rim_direction="right",
                rim_strength=0.48,
                bg_glow_center=(0.30, 0.54),
                bg_glow_strength=0.38,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.46,
                contrast=1.10,
                saturation=1.10,
                brightness=1.08,
                priority=2,
                hero_scale_pct=78,
                composition_note="Three-quarter 270deg spine-and-carved-niche angle pushed off-center left with right-aligned amber header",
            ),
        },
        {
            "priority": 2,
            "changed": True,
            "model_id": "MW_78",
            "short_name": "Supine Baby Dragon",
            "category": "shelf_sitters",
            "before_web": M / "MW_78_Laying_On_Back_Book_Baby_Dragon/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_78_Laying_On_Back_Book_Baby_Dragon/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_78_Laying_On_Back_Book_Baby_Dragon/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Tight In-Context Book Hold (~84%)",
            "comp_summary_2": "Hoisting real book on walnut shelf",
            "spec": CoverSpec(
                model_id="MW_78",
                model_name="Supine Baby Book Dragon - 4-Paw Book Holder Stand",
                category="shelf_sitters",
                layout="lifestyle_context",
                src_path=str(M / "MW_78_Laying_On_Back_Book_Baby_Dragon/MakerWorld_Ready/06b_Gallery_1b_Bookshelf_Clean_4x3.jpg"),
                badge_text="SHELF-EDGE COMPANIONS  •  BOOK CRADLE",
                title_text="4-PAW BOOK CRADLE DRAGON",
                sub_text="HOLDS REAL BOOKS OVERHEAD  •  ANTI-ROCK WING STANDS",
                bottom_pills=None,
                focus_xy=(0.50, 0.45),
                zoom=1.14,
                pad_top=0.14,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.06,
                rim_direction="top",
                rim_strength=0.22,
                bg_glow_strength=0.12,
                scrim_opacity=0.86,
                scrim_frac=0.28,
                contrast=1.06,
                saturation=1.07,
                priority=2,
                hero_scale_pct=84,
                composition_note="Tight in-context bookshelf shot emphasizing the bright horizontal book held aloft on 4 paws",
            ),
        },

        # =====================================================================
        # PRIORITY 3 — THE 4 MINIATURE UTILITY MODELS
        # Category: Miniature Utility / Parametric -> Emerald Green (#14CA76)
        # =====================================================================
        {
            "priority": 3,
            "changed": True,
            "model_id": "TT_01",
            "short_name": "Universal Mini Bases",
            "category": "mini_utility",
            "before_web": TT / "01_Universal_Miniature_Bases/MakerWorld_Polish_Ready/01_Web_4x3_2400x1800/01_Cover_Hero_Text_V1_DarkStudio.jpg",
            "target_web": TT / "01_Universal_Miniature_Bases/MakerWorld_Polish_Ready/01_Web_4x3_2400x1800/01_Cover_Hero_Text_V1_DarkStudio.jpg",
            "target_app": TT / "01_Universal_Miniature_Bases/MakerWorld_Polish_Ready/02_Mobile_3x4_1800x2400/01_Cover_Hero_Text_V1_DarkStudio.jpg",
            "comp_summary": "Top-Down Scatter (Tighter ~82%)",
            "comp_summary_2": "Shapes + copper penny • Emerald rim",
            "spec": CoverSpec(
                model_id="TT_01",
                model_name="Universal Miniature Bases Generator (15-170mm)",
                category="mini_utility",
                layout="top_center",
                src_path=str(TT / "01_Universal_Miniature_Bases/MakerWorld_Polish_Ready/01_Web_4x3_2400x1800/04_RealPrint_Clean_01_FullAssortment.jpg"),
                badge_text="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
                title_text="UNIVERSAL MINI BASES",
                sub_text="15–170MM  •  MAGNET & PENNY WEIGHT SLOTS",
                bottom_pills=["ROUND • OVAL • SQUARE • HEX", "LIVE CUSTOMIZER"],
                focus_xy=(0.48, 0.56),
                zoom=1.18,
                pad_top=0.14,
                app_focus_xy=(0.48, 0.56),
                app_zoom=1.06,
                rim_direction="left",
                rim_strength=0.45,
                bg_glow_center=(0.48, 0.62),
                bg_glow_strength=0.42,
                scrim_opacity=0.88,
                scrim_frac=0.31,
                contrast=1.07,
                saturation=1.08,
                priority=3,
                hero_scale_pct=82,
                composition_note="Stays top-down scatter per Rule 6, tightened to 82% with emerald rim light + green pill/subtitle",
            ),
        },
        {
            "priority": 3,
            "changed": True,
            "model_id": "TT_03",
            "short_name": "Base Size Converters",
            "category": "mini_utility",
            "before_web": TT / "03_Base_Size_Converters/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": TT / "03_Base_Size_Converters/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": TT / "03_Base_Size_Converters/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "3/4 Stacked + Mini for Scale (~82%)",
            "comp_summary_2": "Low angle rings + 28mm mini • Emerald",
            "spec": CoverSpec(
                model_id="TT_03",
                model_name="Parametric Miniature Base Size Converters & Rings",
                category="mini_utility",
                layout="three_quarter",
                src_path=str(tt03_src),
                badge_text="CUSTOMIZABLE .SCAD  •  SNAP-FIT RINGS",
                title_text="BASE SIZE CONVERTERS",
                sub_text="15–160MM  •  UPGRADE MINIS WITHOUT REBASING",
                bottom_pills=["ROUND • SQUARE • CLIP-ON", "NO GLUE REQUIRED"],
                focus_xy=(0.50, 0.52),
                zoom=1.02,
                pad_top=0.12,
                app_focus_xy=(0.53, 0.52),
                app_zoom=1.05,
                rim_direction="left",
                rim_strength=0.22,
                bg_glow_center=(0.45, 0.60),
                bg_glow_strength=0.22,
                scrim_opacity=0.84,
                scrim_frac=0.28,
                contrast=1.06,
                saturation=1.06,
                priority=3,
                hero_scale_pct=82,
                composition_note="Low 3/4 stacked/angled shot with painted miniature standing on converted base for instant scale (Rule 6)",
            ),
        },
        {
            "priority": 3,
            "changed": True,
            "model_id": "TT_02",
            "short_name": "Movement Trays",
            "category": "mini_utility",
            "before_web": TT / "02_Parametric_Movement_Trays/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": TT / "02_Parametric_Movement_Trays/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": TT / "02_Parametric_Movement_Trays/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Tight Diagonal Macro (~90% Fill)",
            "comp_summary_2": "Sculpted socket grid • Emerald rim",
            "spec": CoverSpec(
                model_id="TT_02",
                model_name="1.Parametric Wargaming Movement Trays (15-170mm)",
                category="mini_utility",
                layout="macro_bleed",
                src_path=str(TT / "02_Parametric_Movement_Trays/MakerWorld_Ready/04_RealLife_2_Macro_Pockets_And_Notches_4x3.jpg"),
                badge_text="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
                title_text="WARGAME MOVEMENT TRAYS",
                sub_text="15–170MM  •  GRID, STAGGERED & MAGNET BAY SLOTS",
                bottom_pills=None,
                focus_xy=(0.50, 0.52),
                zoom=1.18,
                pad_top=0.06,
                app_focus_xy=(0.50, 0.52),
                app_zoom=1.05,
                rim_direction="right",
                rim_strength=0.46,
                bg_glow_center=(0.55, 0.56),
                bg_glow_strength=0.34,
                scrim_opacity=0.86,
                scrim_frac=0.28,
                contrast=1.08,
                saturation=1.06,
                priority=3,
                hero_scale_pct=90,
                composition_note="Tight 90% diagonal macro crop of sculpted circular sockets filling frame with emerald grazing rim",
            ),
        },
        {
            "priority": 3,
            "changed": True,
            "model_id": "TT_04",
            "short_name": "Display Plinths/Flight",
            "category": "mini_utility",
            "before_web": TT / "04_Display_Plinths_And_Flight_Stands/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": TT / "04_Display_Plinths_And_Flight_Stands/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": TT / "04_Display_Plinths_And_Flight_Stands/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Off-Center Right (80%) • Left Text",
            "comp_summary_2": "Tall plinth + flight stem • Emerald rim",
            "spec": CoverSpec(
                model_id="TT_04",
                model_name="Custom Miniature Display Plinths & Flight Stands",
                category="mini_utility",
                layout="left_split",
                src_path=str(TT / "04_Display_Plinths_And_Flight_Stands/MakerWorld_Ready/03_RealLife_1_Plinth_And_FlightStand_Hero_4x3.jpg"),
                badge_text="CUSTOMIZABLE .SCAD",
                title_text="PLINTHS &\nFLIGHT\nSTANDS",
                sub_text="CUSTOM NAMEPLATES • CURVED STEMS & MAGNETS",
                bottom_pills=["FLAT-PRINT STEMS", "COIN WEIGHT POCKET"],
                focus_xy=(0.51, 0.51),
                zoom=1.00,
                pad_top=0.14,
                pad_bot=0.06,
                pad_left=0.52,
                pad_right=0.06,
                app_focus_xy=(0.50, 0.52),
                app_zoom=1.00,
                rim_direction="left",
                rim_strength=0.46,
                bg_glow_center=(0.70, 0.56),
                bg_glow_strength=0.38,
                scrim_opacity=0.86,
                scrim_frac=0.47,
                contrast=1.07,
                saturation=1.06,
                priority=3,
                hero_scale_pct=80,
                composition_note="Off-center right vertical plinth & flight stand with left-aligned emerald editorial stack",
            ),
        },

        # =====================================================================
        # PRIORITY 4 — EVERYTHING ELSE (9 FORMULA COVERS + 3 PRESERVED OUTLIERS)
        # =====================================================================
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_69",
            "short_name": "Snowflake Generator",
            "category": "ornaments",
            "before_web": M / "MW_69_Parametric_Filigree_Snowflake_Generator/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_69_Parametric_Filigree_Snowflake_Generator/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_69_Parametric_Filigree_Snowflake_Generator/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "In-Context Tree Lifestyle (Wide 78%)",
            "comp_summary_2": "Hanging on pine boughs • Gold accent",
            "spec": CoverSpec(
                model_id="MW_69",
                model_name="Customizable Snowflake Ornament Generator + 6Pack",
                category="ornaments",
                layout="lifestyle_context",
                src_path=str(M / "MW_69_Parametric_Filigree_Snowflake_Generator/07_Real_Print_Photos/00_Epic_Tree_Hero_4_Real_Printed_Snowflakes_4x3.jpg"),
                badge_text="CUSTOMIZABLE .SCAD  •  6-PACK + NAMES",
                title_text="PERSONALIZED NAME SNOWFLAKES",
                sub_text="FAMILY • KIDS • PETS — TYPE ANY NAME & CLICK PRINT!",
                bottom_pills=["1-COLOR OR 2-COLOR AMS", "ZERO SUPPORTS"],
                focus_xy=(0.50, 0.52),
                zoom=1.02,
                pad_top=0.06,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.02,
                rim_direction="top",
                rim_strength=0.18,
                bg_glow_strength=0.12,
                scrim_opacity=0.82,
                scrim_frac=0.28,
                contrast=1.06,
                saturation=1.08,
                priority=4,
                hero_scale_pct=78,
                composition_note="Wide in-context holiday tree lifestyle shot switched from green pill to Ornaments Gold accent",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_70",
            "short_name": "Studio Prop Cradles",
            "category": "mini_utility",
            "before_web": M / "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Off-Center Left Cluster (~84%)",
            "comp_summary_2": "Brighter cluster + Right text • Emerald",
            "spec": CoverSpec(
                model_id="MW_70",
                model_name="Studio Prop, Weapon & Ornament Cradle Suite",
                category="mini_utility",
                layout="right_split",
                src_path=str(M / "MW_70_Universal_Studio_Prop_And_Ornament_Cradle_Suite/07_Real_Print_Photos/02_EmberStage_SuiteCluster_0deg_BrightEditorial_4x3.jpg"),
                badge_text="CUSTOMIZABLE .SCAD",
                title_text="STUDIO PROP &\nORNAMENT\nCRADLES",
                sub_text="12-PC TURNTABLE RAIL, SPHERE & WEAPON STANDS",
                bottom_pills=["ZERO SUPPORTS", "PENNY WEIGHTED"],
                focus_xy=(0.50, 0.52),
                zoom=1.00,
                pad_top=0.08,
                pad_bot=0.04,
                pad_left=0.10,
                pad_right=0.46,
                app_focus_xy=(0.50, 0.54),
                app_zoom=1.06,
                rim_direction="right",
                rim_strength=0.46,
                bg_glow_center=(0.30, 0.58),
                bg_glow_strength=0.38,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.46,
                contrast=1.08,
                saturation=1.06,
                priority=4,
                hero_scale_pct=84,
                composition_note="Bright editorial cradle cluster pushed off-center left with right-aligned emerald editorial header",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_71",
            "short_name": "Mini TBR Bookshelf",
            "category": "mini_utility",
            "before_web": M / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Off-Center Right Twin Shelf (~82%)",
            "comp_summary_2": "Twin arched shelves • Emerald L-rim",
            "spec": CoverSpec(
                model_id="MW_71",
                model_name="Mini TBR Arched Bookshelf & Sticker Book Keychains",
                category="mini_utility",
                layout="left_split",
                src_path=str(M / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite/07_Real_Print_Photos/01_EmberStage_HERO_TwinShelves_0deg_IceRimWarmKey_4x3_2400x1800.jpg"),
                badge_text="CUSTOMIZABLE .SCAD",
                title_text="MINI TBR\nBOOKSHELF &\nBOOK SUITE",
                sub_text="TWIN ARCHED SHELVES • STICKER-BOOK KEYCHAINS",
                bottom_pills=["ZERO SUPPORTS", "3-PLATE .3MF"],
                focus_xy=(0.50, 0.50),
                zoom=1.00,
                pad_top=0.08,
                pad_bot=0.04,
                pad_left=0.44,
                pad_right=0.08,
                app_focus_xy=(0.50, 0.52),
                app_zoom=1.04,
                rim_direction="left",
                rim_strength=0.44,
                bg_glow_center=(0.68, 0.54),
                bg_glow_strength=0.34,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.46,
                contrast=1.07,
                saturation=1.06,
                priority=4,
                hero_scale_pct=82,
                composition_note="Twin loaded arched bookshelves off-center right with left-aligned emerald stack",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "PAR_01",
            "short_name": "Hype Chain Maker",
            "category": "mini_utility",
            "before_web": PAR / "01_Hype_Chains_And_Warriors_Vault/Hype_Chain_Bail/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": PAR / "01_Hype_Chains_And_Warriors_Vault/Hype_Chain_Bail/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": PAR / "01_Hype_Chains_And_Warriors_Vault/Hype_Chain_Bail/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Tight Macro Crop (~88% Fill)",
            "comp_summary_2": "Vibrant chain fills frame • Emerald",
            "spec": CoverSpec(
                model_id="PAR_01",
                model_name="Custom Word Hype Chain & Award Medallion Maker",
                category="mini_utility",
                layout="macro_bleed",
                src_path=str(PAR / "01_Hype_Chains_And_Warriors_Vault/Hype_Chain_Bail/MakerWorld_Ready/03_RealLife_1_Orange_Blue_Necklace_4x3.jpg"),
                badge_text="CUSTOMIZABLE .SCAD  •  ZERO SUPPORTS",
                title_text="CUSTOM HYPE CHAIN MAKER",
                sub_text="SNAP-IN WORD LINKS  •  40+ SPORTS & AWARD MEDALLIONS",
                bottom_pills=None,
                focus_xy=(0.50, 0.48),
                zoom=1.14,
                pad_top=0.14,
                app_focus_xy=(0.50, 0.52),
                app_zoom=1.10,
                rim_direction="right",
                rim_strength=0.34,
                bg_glow_center=(0.50, 0.58),
                bg_glow_strength=0.30,
                scrim_opacity=0.86,
                scrim_frac=0.28,
                contrast=1.08,
                saturation=1.12,
                priority=4,
                hero_scale_pct=88,
                composition_note="Tight 88% macro crop of the bright orange/blue hype chain & medallion with emerald category accent",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_50AL",
            "short_name": "Cyberpunk Bracer",
            "category": "cosplay_props",
            "before_web": M / "MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "3/4 Side Profile (85%) • Off-Center R",
            "comp_summary_2": "Sculpted curve + Left text • Cyan rim",
            "spec": CoverSpec(
                model_id="MW_50AL",
                model_name='Cyberpunk Circuit Cosplay Bracer (1" Strap Slots)',
                category="cosplay_props",
                layout="left_split",
                src_path=str(M / "MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer/07_Real_Print_Photos/04_EmberStage_Shot04_80deg_sculpted_obsidian_4x3_2400x1800.jpg"),
                badge_text="WEARABLE COSPLAY ARMOR",
                title_text="CYBERPUNK\nCIRCUIT\nBRACER",
                sub_text='1" STRAP SLOTS • ZERO WRIST PINCH • 2 STLS',
                bottom_pills=["215MM ADULT FIT", "2-PLATE .3MF"],
                focus_xy=(0.48, 0.50),
                zoom=1.02,
                pad_top=0.04,
                pad_left=0.34,
                pad_right=0.08,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.12,
                rim_direction="left",
                rim_strength=0.56,
                bg_glow_center=(0.68, 0.54),
                bg_glow_strength=0.46,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.46,
                contrast=1.10,
                saturation=1.10,
                brightness=1.08,
                priority=4,
                hero_scale_pct=85,
                composition_note="3/4 angled side-conduit bracer pushed right with left-aligned cyan stack + electric cyan rim glow",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_66",
            "short_name": "Lumine Hair Flowers",
            "category": "cosplay_props",
            "before_web": M / "MW_66_Lumine_Inteyvat_Hair_Flowers/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_66_Lumine_Inteyvat_Hair_Flowers/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_66_Lumine_Inteyvat_Hair_Flowers/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "In-Context Vanity Lifestyle (76%)",
            "comp_summary_2": "Real print + wig & ribbon • Cyan accent",
            "spec": CoverSpec(
                model_id="MW_66",
                model_name="Lumine Inteyvat Hair Flowers - 5-in-1 Wig Mount",
                category="cosplay_props",
                layout="lifestyle_context",
                src_path=str(M / "MW_66_Lumine_Inteyvat_Hair_Flowers/MakerWorld_Ready/06b_Gallery_1b_Cosplay_Styling_Clean_4x3.jpg"),
                badge_text="5-IN-1 WIG MOUNT  •  OPTIONAL 4-COLOR AMS",
                title_text="LUMINE INTEYVAT FLOWERS",
                sub_text="INVISIBLE MAGNETIC WIG BAR  •  PRINTED HAIR FORK",
                bottom_pills=["ONLY 21.5G PLA", "PDF GUIDE INCLUDED"],
                focus_xy=(0.50, 0.52),
                zoom=1.04,
                pad_top=0.08,
                app_focus_xy=(0.50, 0.52),
                app_zoom=1.04,
                rim_direction="right",
                rim_strength=0.22,
                bg_glow_strength=0.14,
                scrim_opacity=0.84,
                scrim_frac=0.29,
                contrast=1.05,
                saturation=1.05,
                priority=4,
                hero_scale_pct=76,
                composition_note="In-context cosplay vanity lifestyle shot with wig & ribbon, branded in Cosplay Electric Cyan",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_99",
            "short_name": "Baroque Hair Crest",
            "category": "cosplay_props",
            "before_web": M / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Tight Macro Bleed (~90% Width)",
            "comp_summary_2": "Metallic scrollwork macro • Cyan rim",
            "spec": CoverSpec(
                model_id="MW_99",
                model_name="Baroque Ponytail Hair Crest — Curved Wig Pin Rig",
                category="cosplay_props",
                layout="macro_bleed",
                src_path=str(M / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest/07_Real_Print_Photos/05b_EmberStage_Macro_0deg_ring_top_painted_4x3_2400x1800.jpg"),
                badge_text="HEAD-CONTOURED COSPLAY  •  CURVED WIG PIN RIG",
                title_text="BAROQUE PONYTAIL CREST",
                sub_text="128° SKULL WRAP  •  5 HIDDEN PINNING WAYS  •  A1 MINI",
                bottom_pills=None,
                focus_xy=(0.50, 0.46),
                zoom=1.08,
                pad_top=0.14,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.04,
                rim_direction="top",
                rim_strength=0.46,
                bg_glow_center=(0.50, 0.56),
                bg_glow_strength=0.38,
                suppress_turntable=True,
                scrim_opacity=0.86,
                scrim_frac=0.28,
                contrast=1.08,
                saturation=1.06,
                priority=4,
                hero_scale_pct=90,
                composition_note="Tight 90% full-width macro shot of the metallic filigree diamond crest with electric cyan top rim",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_64",
            "short_name": "Dragon Door Knocker",
            "category": "cosplay_props",
            "before_web": M / "MW_64_Dragon_Shield_Door_Knocker/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_64_Dragon_Shield_Door_Knocker/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_64_Dragon_Shield_Door_Knocker/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "3/4 Real Door Close-Up (~85%)",
            "comp_summary_2": "Mounted on dark wood door • Cyan accent",
            "spec": CoverSpec(
                model_id="MW_64",
                model_name="Articulated Dragon Shield Door Knocker (2 Sizes)",
                category="cosplay_props",
                layout="three_quarter",
                src_path=str(M / "MW_64_Dragon_Shield_Door_Knocker/07_Real_Print_Photos/13_RealPrint_DoorCloseUp_3Quarter_BronzeDetail.jpg"),
                badge_text="NO-GLUE SWING RING  •  STD 9.1\" & XL 12\"",
                title_text="DRAGON DOOR KNOCKER",
                sub_text="ARTICULATED RING  •  HIDDEN SLIDE-DOWN WALL CLEAT",
                bottom_pills=["2 SIZES INCLUDED", "NO AMS NEEDED"],
                focus_xy=(0.50, 0.45),
                zoom=1.04,
                pad_top=0.12,
                app_focus_xy=(0.48, 0.50),
                app_zoom=1.04,
                rim_direction="left",
                rim_strength=0.30,
                bg_glow_strength=0.14,
                scrim_opacity=0.84,
                scrim_frac=0.28,
                contrast=1.08,
                saturation=1.06,
                priority=4,
                hero_scale_pct=85,
                composition_note="Real-life 3/4 bronze close-up installed on dark stained wood door (viral Reddit shot) with Cyan accent",
            ),
        },
        {
            "priority": 4,
            "changed": True,
            "model_id": "MW_94",
            "short_name": "Blooming Lotus Lamp",
            "category": "lamps_led",
            "before_web": M / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_web": M / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/MakerWorld_Ready/01_Cover_Web_4x3_2400x1800.jpg",
            "target_app": M / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/MakerWorld_Ready/02_Cover_App_3x4_1800x2400.jpg",
            "comp_summary": "Top-Down Radiant Macro (~90%)",
            "comp_summary_2": "Lit 12-petal bloom • Magenta rim glow",
            "spec": CoverSpec(
                model_id="MW_94",
                model_name="Kinetic Blooming Lotus Tea Lamp - Planetary Gears",
                category="lamps_led",
                layout="macro_bleed",
                src_path=str(M / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/07_Real_Print_Photos/12_Studio_Lit_TopDown_Bloom_Hero_4x3.jpg"),
                badge_text="ZERO SUPPORTS  •  NO SCREWS  •  PDF GUIDE",
                title_text="KINETIC BLOOMING LOTUS",
                sub_text="TWIST-TO-BLOOM PLANETARY GEARS  •  GLOWING LED LAMP",
                bottom_pills=None,
                focus_xy=(0.50, 0.46),
                zoom=1.08,
                pad_top=0.13,
                app_focus_xy=(0.50, 0.50),
                app_zoom=1.04,
                rim_direction="radial",
                rim_strength=0.66,
                bg_glow_center=(0.50, 0.56),
                bg_glow_strength=0.64,
                scrim_opacity=0.86,
                scrim_frac=0.28,
                contrast=1.08,
                saturation=1.10,
                priority=4,
                hero_scale_pct=90,
                composition_note="Top-down radiant open lotus mandala filling 90% of frame with vibrant Magenta rim glow & pill",
            ),
        },

        # =====================================================================
        # PRESERVED REAL-PHOTO NO-TEXT STANDOUT OUTLIERS (3 MODELS — UNCHANGED)
        # =====================================================================
        {
            "priority": 4,
            "changed": False,
            "model_id": "MW_31",
            "short_name": "Chainmail Sheet*",
            "category": "cosplay_props",
            "before_web": M / "MW_31_Octagonal_European_4in1_Chainmail_Full_Plate/07_Real_Print_Photos/01_Octagonal_4in1_Chainmail_Battle_Cat_Cover.jpg",
            "comp_summary": "UNCHANGED (#1 Model, 54 DLs)",
            "comp_summary_2": "Real-photo Battle Cat full-frame outlier",
        },
        {
            "priority": 4,
            "changed": False,
            "model_id": "MW_35",
            "short_name": "Holy Hand Grenade*",
            "category": "lamps_led",
            "before_web": M / "MW_35_EmberCore_Holy_Hand_Grenade/07_Real_Print_Photos/01_EmberCore_Holy_Hand_Grenade_Real_Print_Cover.jpg",
            "comp_summary": "UNCHANGED (Standout Outlier)",
            "comp_summary_2": "Real-photo glowing LED in hand, no text",
        },
        {
            "priority": 4,
            "changed": False,
            "model_id": "MW_28",
            "short_name": "Skull War Hammer*",
            "category": "cosplay_props",
            "before_web": M / "MW_28_Fantasy_War_Hammer/07_Real_Print_Photos/00_EmberCore_Fantasy_War_Hammer_Painted_Cover.jpg",
            "comp_summary": "UNCHANGED (Standout Outlier)",
            "comp_summary_2": "Real-photo held-in-hand prop, no text",
        },
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="@CosplayDad3D 24-Model Cover Refresh Engine v2.0")
    parser.add_argument("--apply", action="store_true", help="Promote staged v2 covers into live MakerWorld_Ready folders (backs up v1 first!)")
    parser.add_argument("--tt03-hero", type=Path, default=TT03_HERO_DEFAULT, help="Path to 3/4 stacked miniature-on-base hero for TT_03")
    parser.add_argument("--artifact-dir", type=Path, default=None, help="Optional extra folder to copy review sheets for inline markdown artifacts")
    args = parser.parse_args()

    entries = build_catalog_entries(args.tt03_hero)
    STAGING_ROOT.mkdir(parents=True, exist_ok=True)
    review_dir = STAGING_ROOT / "Review_Sheets"
    review_dir.mkdir(parents=True, exist_ok=True)

    # Also save TT03 hero into the TT03 folder (non-destructive reference copy)
    if args.tt03_hero.exists():
        tt03_ref_dir = ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite/03_Base_Size_Converters/_Cover_v2_Hero_Source"
        tt03_ref_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.tt03_hero, tt03_ref_dir / "TT03_Converters_3Q_MiniScale_Hero.png")

    prio_names = {
        1: "P1_Ornaments_Baubles",
        2: "P2_Shelf_Book_Sitters",
        3: "P3_Miniature_Utility",
        4: "P4_Everything_Else",
    }

    all_rows_24: list[dict[str, Any]] = []
    changed_rows: list[dict[str, Any]] = []

    for e in entries:
        mid = e["model_id"]
        if not e["changed"]:
            row = {
                "priority": e["priority"],
                "model_id": mid,
                "short_name": e["short_name"],
                "category": e["category"],
                "before_path": str(e["before_web"]),
                "after_path": str(e["before_web"]),
                "comp_summary": e["comp_summary"],
                "comp_summary_2": e["comp_summary_2"],
                "changed": False,
            }
            all_rows_24.append(row)
            continue

        spec: CoverSpec = e["spec"]
        p_dir = STAGING_ROOT / prio_names[e["priority"]] / mid
        p_dir.mkdir(parents=True, exist_ok=True)

        out_web = p_dir / "01_Cover_Web_4x3_2400x1800.jpg"
        out_app = p_dir / "02_Cover_App_3x4_1800x2400.jpg"

        print(f"[P{e['priority']}] Rendering {mid} ({e['short_name']}) -> {spec.category} / {spec.layout} ...", flush=True)
        im_web = render_cover(spec, size=(2400, 1800))
        im_web.save(out_web, "JPEG", quality=95, subsampling=0, optimize=True)

        im_app = render_cover(spec, size=(1800, 2400))
        im_app.save(out_app, "JPEG", quality=95, subsampling=0, optimize=True)

        record_cover_in_registry(REGISTRY_PATH, spec)

        if args.apply:
            for dst_key, src_file in (("target_web", out_web), ("target_app", out_app)):
                dst_p: Path = e[dst_key]
                bak_dir = dst_p.parent / "_Backup_Covers_v1"
                bak_dir.mkdir(parents=True, exist_ok=True)
                if dst_p.exists() and not (bak_dir / dst_p.name).exists():
                    shutil.copy2(dst_p, bak_dir / dst_p.name)
                shutil.copy2(src_file, dst_p)
            print(f"    [APPLIED] Promoted v2 Web+App covers to live folder (v1 backed up).", flush=True)

        row = {
            "priority": e["priority"],
            "model_id": mid,
            "short_name": e["short_name"],
            "category": e["category"],
            "before_path": str(e["before_web"]),
            "after_path": str(out_web),
            "app_path": str(out_app),
            "comp_summary": e["comp_summary"],
            "comp_summary_2": e["comp_summary_2"],
            "changed": True,
        }
        all_rows_24.append(row)
        changed_rows.append(row)

    # Generate true 120px Thumbnail Test sheets!
    sheets_created: list[Path] = []
    for p_num, p_title in [
        (1, "PRIORITY 1: THE 3 FILIGREE BAUBLES — TRUE 120px THUMBNAIL BEFORE vs. AFTER"),
        (2, "PRIORITY 2: SHELF & BOOK SITTERS (5) — TRUE 120px THUMBNAIL BEFORE vs. AFTER"),
        (3, "PRIORITY 3: MINIATURE UTILITY MODELS (4) — TRUE 120px THUMBNAIL BEFORE vs. AFTER"),
        (4, "PRIORITY 4: REMAINING CATALOG (9 REDESIGNED) — TRUE 120px THUMBNAIL BEFORE vs. AFTER"),
    ]:
        sub = [r for r in changed_rows if r["priority"] == p_num]
        if sub:
            sp = build_before_after_sheet(
                sub,
                review_dir / f"0{p_num}_BeforeAfter_120px_P{p_num}.jpg",
                title=p_title,
                thumb_w=120,
                scale_display=1,
            )
            sheets_created.append(sp)

    # Full 21-model combined Before/After 120px sheet
    sp_all = build_before_after_sheet(
        changed_rows,
        review_dir / "00_ALL_21_Changed_BeforeAfter_120px.jpg",
        title="@CosplayDad3D — ALL 21 UPDATED COVERS: TRUE 120px THUMBNAIL BEFORE vs. AFTER",
        thumb_w=120,
        scale_display=1,
    )
    sheets_created.append(sp_all)

    # Full 24-model Profile Grid simulation at exact 120px wide (BEFORE vs AFTER side-by-side!)
    sp_grid_before = build_catalog_grid_120px(
        all_rows_24,
        review_dir / "05_Profile_Grid_24Models_BEFORE_120px.jpg",
        title="BEFORE — FULL 24-MODEL PROFILE AT TRUE 120px THUMBNAIL WIDTH",
        path_key="before_path",
        cols=6,
        thumb_w=120,
    )
    sp_grid_after = build_catalog_grid_120px(
        all_rows_24,
        review_dir / "06_Profile_Grid_24Models_AFTER_120px.jpg",
        title="AFTER — FULL 24-MODEL PROFILE AT TRUE 120px THUMBNAIL WIDTH (21 Redesigned + 3 Real-Photo Outliers)",
        path_key="after_path",
        cols=6,
        thumb_w=120,
    )
    sheets_created.extend([sp_grid_before, sp_grid_after])

    # Also build a crisp 220px-per-tile AFTER inspection sheet so we can visually inspect typography & lighting edges!
    sp_qa = build_catalog_grid_120px(
        all_rows_24,
        review_dir / "07_QA_Inspection_24Models_AFTER_220px.jpg",
        title="QA INSPECTION — ALL 24 COVERS AFTER REFRESH (220px per tile)",
        path_key="after_path",
        cols=6,
        thumb_w=220,
    )
    sheets_created.append(sp_qa)

    # Build a compact 3:4 Mobile App cover QA grid for all 21 updated covers
    from PIL import Image, ImageDraw, ImageOps
    from cover_style_engine import load_din
    app_tw, app_th, app_pad, app_cols = 150, 200, 10, 7
    app_rows = (len(changed_rows) + app_cols - 1) // app_cols
    aw = app_pad * 2 + app_cols * (app_tw + app_pad) - app_pad
    ah = 42 + app_rows * (app_th + 22 + app_pad) + app_pad
    app_canvas = Image.new("RGB", (aw, ah), (18, 20, 26))
    ad = ImageDraw.Draw(app_canvas)
    ad.text((app_pad, 10), "QA INSPECTION — ALL 21 UPDATED 3:4 MOBILE APP COVERS", font=load_din(20, 700, 86), fill=(244, 248, 255))
    f_al = load_din(12, 600, 90)
    for i, r in enumerate(changed_rows):
        rr, cc = divmod(i, app_cols)
        ax = app_pad + cc * (app_tw + app_pad)
        ay = 42 + rr * (app_th + 22 + app_pad)
        im_a = ImageOps.fit(Image.open(r["app_path"]).convert("RGB"), (app_tw, app_th), Image.Resampling.LANCZOS)
        app_canvas.paste(im_a, (ax, ay))
        ad.rectangle([ax, ay, ax + app_tw - 1, ay + app_th - 1], outline=CATEGORY_THEMES[r["category"]].pill_bg, width=2)
        ad.text((ax, ay + app_th + 3), f"{r['model_id']} {r['short_name']}"[:22], font=f_al, fill=(210, 218, 232))
    sp_app_qa = review_dir / "08_QA_Inspection_21Models_APP_3x4.jpg"
    app_canvas.save(sp_app_qa, "JPEG", quality=92, optimize=True)
    sheets_created.append(sp_app_qa)

    # Copy sheets to artifact dir if requested
    if args.artifact_dir:
        args.artifact_dir.mkdir(parents=True, exist_ok=True)
        for sp in sheets_created:
            shutil.copy2(sp, args.artifact_dir / sp.name)

    manifest = {
        "mode": "APPLIED_TO_LIVE" if args.apply else "STAGED_FOR_APPROVAL",
        "staging_root": str(STAGING_ROOT),
        "registry_path": str(REGISTRY_PATH),
        "total_models": len(all_rows_24),
        "changed_count": len(changed_rows),
        "preserved_outliers": [r["model_id"] for r in all_rows_24 if not r["changed"]],
        "sheets": [str(s) for s in sheets_created],
    }
    (STAGING_ROOT / "refresh_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("\n=== DONE ===")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
