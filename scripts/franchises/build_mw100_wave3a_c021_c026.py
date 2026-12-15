#!/usr/bin/env python3
"""
Builds MW_100-C021 through MW_100-C026 (Wave 3A — 6 Verified Genshin Impact Characters:
Wanderer/Scaramouche, Mavuika, Citlali, Skirk, Ganyu, and Shenhe) — complete with
deduplicated watertight STLs, MW_99 curved heroes, flagged organic crop boards,
CLI-verified native Bambu Studio .3mf profiles, and Blender 5.2 catalog proofs!
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw100_batch_engine import run_character_build
from mw100_motifs import (
    motif_bell_ornament,
    motif_belt_buckle_frame,
    motif_chain_cuff_link,
    motif_collar_tip_spear,
    motif_cord_aglet,
    motif_crescent_moon_pendant,
    motif_curved_crown_tiara,
    motif_curved_cuff_or_pauldron,
    motif_curved_side_mask,
    motif_curved_sunglasses_visor,
    motif_faceted_stud_or_button,
    motif_feather_or_leaf_brooch,
    motif_hairpin_stick,
    motif_key_or_dagger_charm,
    motif_pendant_drop,
    motif_ring_or_bangle,
    motif_rosette_flower_clasp,
    motif_shoe_toe_chevron,
    motif_starburst_brooch,
    motif_teardrop_brooch,
)


SPECS = [
    # -----------------------------------------------------------------------
    # C021 — WANDERER / SCARAMOUCHE (Sumeru)
    # -----------------------------------------------------------------------
    {
        "code": "C021", "slug": "Wanderer_Scaramouche", "name": "Wanderer (Scaramouche - Sumeru)",
        "palette": ["#DCB452", "#263D6E"],
        "plate_groups": [
            ("gold", "Silk Gold Feather Medallion, Hat Crown Crest, Hat Bells & Cord Caps", "#DCB452", 1),
            ("indigo", "Indigo/Gold Curved Forearm Cuffs, Chest Crescent & Shorts Studs", "#263D6E", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Hat_Crown_Rim_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold",
             "zone": "Conical Hat Front Crown Rim", "mount": "MW_99 Hat-Curved (R=94mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(152.0, 48.0, radius_mm=94.0, n_arches=3, spires_with_balls=True, with_rig=True)},
            {"id": "P01b", "slug": "Hat_Crown_Rim_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold",
             "zone": "Hat Crown Crest (Clean Shell)", "mount": "MW_99 Hat-Curved clean shell",
             "builder": lambda: motif_curved_crown_tiara(152.0, 48.0, radius_mm=94.0, n_arches=3, spires_with_balls=True, with_rig=False)},
            {"id": "P02", "slug": "Chest_Gold_Feather_Pendant", "qty": 1, "plate_group": "gold",
             "zone": "Chest / Left Shoulder Cord", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_feather_or_leaf_brooch(44.0, 74.0, style="feather", z_top=6.2, mount="brooch_magnet")},
            {"id": "P03", "slug": "Collar_Crescent_Arch_Medallion", "qty": 1, "plate_group": "indigo",
             "zone": "Upper Chest Collar Ring", "mount": "Top bail lug + solid crescent ring",
             "builder": lambda: motif_crescent_moon_pendant(56.0, z_top=6.2, center_star=False, top_eyelet=True)},
            {"id": "P04", "slug": "Forearm_Gauntlet_Cuff_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "indigo",
             "zone": "Left & Right Wrists / Forearms", "mount": "MW_99 Wrist-Curved (R=38mm) + hidden elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(84.0, 42.0, radius_mm=38.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P05", "slug": "Hat_Hanging_Lotus_Bell", "qty": 2, "plate_group": "gold",
             "zone": "Hat Brim Rear Cords", "mount": "Hollow upright bell w/ top bail (0 supports)",
             "builder": lambda: motif_bell_ornament(28.0, 32.0)},
            {"id": "P06", "slug": "Waist_Sash_Diamond_Clasp", "qty": 1, "plate_group": "gold",
             "zone": "Front Waist Sash", "mount": "Open beveled diamond frame",
             "builder": lambda: motif_belt_buckle_frame(50.0, 34.0, style="diamond", z_top=5.4)},
            {"id": "P07", "slug": "Shorts_And_Sleeve_Diamond_Stud", "qty": 4, "plate_group": "indigo",
             "zone": "Shorts Hem & Sleeves", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="diamond", z_top=4.8, mount="stitch")},
            {"id": "P08", "slug": "Hat_And_Waist_Cord_Tassel_Cap", "qty": 4, "plate_group": "gold",
             "zone": "Hat & Sash Tassel Cords", "mount": "Hollow Ø4.6mm cord chamber",
             "builder": lambda: motif_cord_aglet(10.5, 24.0)},
        ],
    },

    # -----------------------------------------------------------------------
    # C022 — MAVUIKA (Pyro Archon - Natlan)
    # -----------------------------------------------------------------------
    {
        "code": "C022", "slug": "Mavuika", "name": "Mavuika (Pyro Archon - Natlan)",
        "palette": ["#DCB24A", "#C43624"],
        "plate_groups": [
            ("hero", "MW_99 Curved Flame Sunglasses Visor, Curved Shoulder Plates & Sunburst Crest", "#DCB24A", 1),
            ("trim", "Biker Suit Flame Rivets, Zipper Pulls, Cuff Links & Hair Sun Clip", "#C43624", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Flame_Sunglasses_Visor_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Face / Forehead (IPD 64mm)", "mount": "MW_99 Face-Curved (R=80mm) + twin temple strap bridges",
             "builder": lambda: motif_curved_sunglasses_visor(152.0, 50.0, radius_mm=80.0, flame_wings=True, with_rig=True)},
            {"id": "P01b", "slug": "Flame_Sunglasses_Visor_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "hero",
             "zone": "Flame Sunglasses (Clean Shell)", "mount": "MW_99 Face-Curved clean frame (fits temple arms)",
             "builder": lambda: motif_curved_sunglasses_visor(152.0, 50.0, radius_mm=80.0, flame_wings=True, with_rig=False)},
            {"id": "P02", "slug": "Shoulder_SunCrest_Armor_Plate_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Left & Right Shoulders / Collar", "mount": "MW_99 Shoulder-Curved (R=68mm) + twin strap bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(94.0, 62.0, radius_mm=68.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P03", "slug": "Chest_Pyro_Sunburst_Zipper_Medallion", "qty": 1, "plate_group": "hero",
             "zone": "Center Chest Bodysuit Zipper", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_starburst_brooch(64.0, n_points=8, z_top=6.6, bottom_spike=True, mount="brooch_magnet")},
            {"id": "P04", "slug": "Hair_Sun_Crest_Hairclip", "qty": 1, "plate_group": "hero",
             "zone": "Side Hair / Bangs", "mount": "Recessed MW_66 hair-clip tunnel",
             "builder": lambda: motif_starburst_brooch(48.0, n_points=8, z_top=5.8, bottom_spike=False, mount="hair_clip")},
            {"id": "P05", "slug": "Bodysuit_Zipper_Dagger_Pull", "qty": 2, "plate_group": "trim",
             "zone": "Front Bodysuit & Sleeve Zippers", "mount": "Top zipper-ring bail lug",
             "builder": lambda: motif_key_or_dagger_charm(52.0, head_w_mm=20.0, style="dagger", z_top=5.0)},
            {"id": "P06", "slug": "Biker_Flame_Chevron_Spike_Stud", "qty": 10, "plate_group": "trim",
             "zone": "Jacket Lapels, Hips & Boots", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(22.0, 32.0, with_clip_slot=False)},
            {"id": "P07", "slug": "Cuff_And_Boot_Harness_Chain_Link", "qty": 4, "plate_group": "trim",
             "zone": "Wrist Cuffs & Biker Boots", "mount": "Heavy beveled harness link",
             "builder": lambda: motif_chain_cuff_link(46.0, 20.0, z_top=5.6)},
            {"id": "P08", "slug": "Earring_Sun_Drop_Pendant", "qty": 2, "plate_group": "hero",
             "zone": "Left & Right Ears", "mount": "Top ear-hook lug",
             "builder": lambda: motif_pendant_drop(18.0, 38.0, style="spear", z_top=4.8)},
        ],
    },

    # -----------------------------------------------------------------------
    # C023 — CITLALI (Masters of the Night-Wind - Natlan)
    # -----------------------------------------------------------------------
    {
        "code": "C023", "slug": "Citlali", "name": "Citlali (Masters of the Night-Wind - Natlan)",
        "palette": ["#DCB858", "#6C58B8"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Arm/Wrist Bangles, Curved Headband Crest & Night-Wind Brooch", "#DCB858", 1),
            ("gold_trim", "Silk Gold Feather Hairclip, Sandal Buckles, Earrings & Drops", "#6C58B8", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Headband_NightWind_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Crown / Forehead Headband", "mount": "MW_99 Head-Curved (R=80mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(138.0, 44.0, radius_mm=80.0, n_arches=3, spires_with_balls=True, with_rig=True)},
            {"id": "P01b", "slug": "Headband_NightWind_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Headband Crest (Clean Shell)", "mount": "MW_99 Head-Curved clean shell",
             "builder": lambda: motif_curved_crown_tiara(138.0, 44.0, radius_mm=80.0, n_arches=3, spires_with_balls=True, with_rig=False)},
            {"id": "P02", "slug": "UpperArm_Gold_Open_Bangle", "qty": 1, "curved": True, "plate_group": "gold_hero",
             "zone": "Upper Arm", "mount": "Ø76mm ergonomic open arm bangle (0 supports)",
             "builder": lambda: motif_ring_or_bangle(76.0, height_mm=14.0, wall_mm=4.2, open_gap_mm=22.0, claw_tip=False)},
            {"id": "P03", "slug": "Wrist_Slim_Gold_Bangle", "qty": 2, "curved": True, "plate_group": "gold_hero",
             "zone": "Wrists (L & R)", "mount": "Ø64mm ergonomic split wrist bangle (0 supports)",
             "builder": lambda: motif_ring_or_bangle(64.0, height_mm=9.5, wall_mm=3.6, open_gap_mm=18.0, claw_tip=False)},
            {"id": "P04", "slug": "Hip_Sash_Crescent_Star_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Front Hip Sash", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_crescent_moon_pendant(56.0, z_top=6.4, center_star=True, top_eyelet=False)},
            {"id": "P05", "slug": "SideHair_Feather_Plume_Hairclip", "qty": 2, "plate_group": "gold_trim",
             "zone": "Side Hair / Ponytail", "mount": "Recessed MW_66 hair-clip tunnel",
             "builder": lambda: motif_feather_or_leaf_brooch(38.0, 62.0, style="feather", z_top=5.6, mount="hair_clip")},
            {"id": "P06", "slug": "Choker_Teardrop_Pendant", "qty": 1, "plate_group": "gold_hero",
             "zone": "Neck Choker Center", "mount": "Top jump-ring lug + magnet",
             "builder": lambda: motif_teardrop_brooch(28.0, 44.0, z_top=5.6, crown_wings=True, top_eyelet=True, mount="magnet")},
            {"id": "P07", "slug": "Sandal_LegWrap_Diamond_Buckle", "qty": 4, "plate_group": "gold_trim",
             "zone": "Strappy Sandals & Leg Wraps", "mount": "Open beveled diamond buckle",
             "builder": lambda: motif_belt_buckle_frame(34.0, 26.0, style="diamond", z_top=4.6)},
            {"id": "P08", "slug": "Earring_And_Sash_Spear_Drop", "qty": 4, "plate_group": "gold_trim",
             "zone": "Ears & Hip Sash Drops", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(16.0, 36.0, style="spear", z_top=4.8)},
        ],
    },

    # -----------------------------------------------------------------------
    # C024 — SKIRK (Abyssal Swordmaster)
    # -----------------------------------------------------------------------
    {
        "code": "C024", "slug": "Skirk", "name": "Skirk (Abyssal Swordmaster)",
        "palette": ["#C8D2E8", "#5E4AC4"],
        "plate_groups": [
            ("hero", "MW_99 Curved Temple Hair-Crown Base, Curved Gauntlet Plates & Chest Star", "#C8D2E8", 1),
            ("trim", "Abyssal Feather Clips, Collar Spears, Garter Buckles & Star Studs", "#5E4AC4", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Temple_Abyssal_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Left Temple / Side Hair Crown", "mount": "MW_99 Head-Curved (R=78mm) + twin hidden MW_66 clip tunnels",
             "builder": lambda: motif_curved_side_mask(92.0, 108.0, radius_mm=78.0, with_rig=True)},
            {"id": "P01b", "slug": "Temple_Abyssal_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "hero",
             "zone": "Temple Hair Crest (Clean Shell)", "mount": "MW_99 Head-Curved clean shell",
             "builder": lambda: motif_curved_side_mask(92.0, 108.0, radius_mm=78.0, with_rig=False)},
            {"id": "P02", "slug": "Arm_Gauntlet_Wing_Plate_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Left & Right Forearms / Shoulders", "mount": "MW_99 Arm-Curved (R=44mm) + twin hidden elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(86.0, 62.0, radius_mm=44.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P03", "slug": "Chest_Abyssal_Starburst_Brooch", "qty": 1, "plate_group": "hero",
             "zone": "Center Chest Collar", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_starburst_brooch(54.0, n_points=8, z_top=6.4, bottom_spike=True, mount="brooch_magnet")},
            {"id": "P04", "slug": "Dress_And_Hair_Swept_Feather_Clip", "qty": 6, "plate_group": "trim",
             "zone": "Hair, Bust & Dress Panels", "mount": "Flush Z=0 stitch tunnel / hair-clip pad",
             "builder": lambda: motif_feather_or_leaf_brooch(32.0, 52.0, style="feather", z_top=5.2, mount="magnet_stitch")},
            {"id": "P05", "slug": "Collar_And_Hem_Spear_Tip", "qty": 4, "plate_group": "trim",
             "zone": "Collar & Dress Points", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(22.0, 36.0, with_clip_slot=False)},
            {"id": "P06", "slug": "Thigh_Garter_Diamond_Buckle", "qty": 2, "plate_group": "trim",
             "zone": "Upper Thigh Garters", "mount": "Open beveled diamond buckle",
             "builder": lambda: motif_belt_buckle_frame(38.0, 26.0, style="diamond", z_top=4.8)},
            {"id": "P07", "slug": "Abyssal_Mini_Star_Stud", "qty": 6, "plate_group": "hero",
             "zone": "Bodysuit & Gloves", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_starburst_brooch(22.0, n_points=4, z_top=4.8, bottom_spike=False, mount="stitch")},
        ],
        "flagged": [
            {
                "flag_id": "F01", "name": "Translucent Multi-Layered Crystal Butterfly-Fin Ear Wing", "qty": 1,
                "ref_file": "02_skirk_ref_2.jpg", "crop_box": (0.45, 0.05, 0.98, 0.62),
                "reason": "Ultra-thin multi-layered iridescent crystal fin wing with organic feathered crystal ribs; solid curved headband mounting base included in P01a/P01b, while the organic translucent wing blades are flagged for individual manual sculpting.",
            }
        ],
    },

    # -----------------------------------------------------------------------
    # C025 — GANYU (Liyue Qixing)
    # -----------------------------------------------------------------------
    {
        "code": "C025", "slug": "Ganyu", "name": "Ganyu (Liyue Qixing)",
        "palette": ["#DCB452", "#2C3A6E"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Iconic Neck Bell, Curved Thigh/Arm Harness Plates & Waist Brooch", "#DCB452", 1),
            ("gold_trim", "Silk Gold Cloud Hairpins, Coat Clasps, Glove Studs & Tassel Caps", "#DCB452", 1),
        ],
        "parts": [
            {"id": "P01", "slug": "Iconic_Qilin_Neck_Bell_Hero", "qty": 1, "plate_group": "gold_hero",
             "zone": "Center Throat Collar Ribbon", "mount": "Hollow upright sculpted neck bell w/ top bail (0 supports)",
             "builder": lambda: motif_bell_ornament(34.0, 36.0)},
            {"id": "P02a", "slug": "Thigh_And_Arm_Harness_Arch_Curved_Rigged", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Upper Thigh / Sleeve Cuffs", "mount": "MW_99 Limb-Curved (R=58mm) + twin 20mm elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(94.0, 44.0, radius_mm=58.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P02b", "slug": "Thigh_And_Arm_Harness_Arch_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Thigh/Arm Harness (Clean Shell)", "mount": "MW_99 Limb-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(94.0, 44.0, radius_mm=58.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P03", "slug": "SideHair_Cloud_Hairpin_Stick", "qty": 2, "plate_group": "gold_trim",
             "zone": "Back/Side Hair", "mount": "Dead-flat Z=0 rigid cloud-head hairpin (0 supports)",
             "builder": lambda: motif_hairpin_stick(138.0, finial_style="cloud", finial_w=24.0)},
            {"id": "P04", "slug": "Waist_Knot_Teardrop_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Front Waist Knot", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_teardrop_brooch(40.0, 56.0, z_top=6.2, crown_wings=True, mount="brooch_magnet")},
            {"id": "P05", "slug": "CoatTail_Diamond_Clasp_Frame", "qty": 2, "plate_group": "gold_trim",
             "zone": "Back Coat Tails / Waist", "mount": "Open beveled diamond frame",
             "builder": lambda: motif_belt_buckle_frame(42.0, 28.0, style="diamond", z_top=5.0)},
            {"id": "P06", "slug": "Glove_And_Bodysuit_Diamond_Stud", "qty": 4, "plate_group": "gold_trim",
             "zone": "Glove Cuffs & Collar", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="diamond", z_top=4.8, mount="stitch")},
            {"id": "P07", "slug": "Waist_Tassel_Cord_Cap", "qty": 4, "plate_group": "gold_trim",
             "zone": "Waist & Ribbon Tassels", "mount": "Hollow Ø4.6mm cord bore",
             "builder": lambda: motif_cord_aglet(10.0, 22.0)},
        ],
        "flagged": [
            {
                "flag_id": "F01", "name": "Curved Ribbed Qilin Horns (Pair)", "qty": 2,
                "ref_file": "01_ganyu_ref_1.jpg", "crop_box": (0.18, 0.02, 0.72, 0.36),
                "reason": "Organic swept curved goat/Qilin horns with asymmetric spiral ridges — flagged for individual organic sculpting (zero Tripo 3D).",
            }
        ],
    },

    # -----------------------------------------------------------------------
    # C026 — SHENHE (Liyue Adeptus Disciple)
    # -----------------------------------------------------------------------
    {
        "code": "C026", "slug": "Shenhe", "name": "Shenhe (Liyue Adeptus Disciple)",
        "palette": ["#DCB654", "#C8282C"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Curved Shoulder Armbands, Curved Hair Crown & Collar Rosette", "#DCB654", 1),
            ("gold_trim", "Silk Gold Braid Hairpins, Red-Cord Knots, Bells, Shoe Chevrons & Caps", "#DCB654", 1),
        ],
        "parts": [
            {"id": "P01a", "slug": "UpperArm_Gold_Armband_Cuff_Curved_Rigged", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Upper Arms / Sleeve Tops", "mount": "MW_99 Arm-Curved (R=52mm) + twin 20mm elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(98.0, 42.0, radius_mm=52.0, pointed_arch=False, with_strap_bridges=True)},
            {"id": "P01b", "slug": "UpperArm_Gold_Armband_Cuff_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Upper Arm Cuff (Clean Shell)", "mount": "MW_99 Arm-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(98.0, 42.0, radius_mm=52.0, pointed_arch=False, with_strap_bridges=False)},
            {"id": "P02", "slug": "Hair_Crown_Crest_Curved", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Top Hair Braid Crown", "mount": "MW_99 Head-Curved (R=80mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(132.0, 46.0, radius_mm=80.0, n_arches=3, spires_with_balls=True, with_rig=True)},
            {"id": "P03", "slug": "Mandarin_Collar_Cloud_Rosette_Clasp", "qty": 1, "plate_group": "gold_hero",
             "zone": "Center Throat Collar", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_rosette_flower_clasp(42.0, n_petals=5, z_top=6.2, mount="brooch_magnet")},
            {"id": "P04", "slug": "Long_Braid_Cloud_Hairpin_Stick", "qty": 2, "plate_group": "gold_trim",
             "zone": "Long White Braid", "mount": "Dead-flat Z=0 cloud-head hairpin (0 supports)",
             "builder": lambda: motif_hairpin_stick(156.0, finial_style="cloud", finial_w=26.0)},
            {"id": "P05", "slug": "RedCord_Infinity_Knot_Clasp", "qty": 3, "plate_group": "gold_trim",
             "zone": "Hip & Braid Red Cords", "mount": "Open double-diamond knot anchor",
             "builder": lambda: motif_belt_buckle_frame(50.0, 24.0, style="infinity_x", z_top=5.0)},
            {"id": "P06", "slug": "Adeptus_Feather_Sleeve_Brooch", "qty": 2, "plate_group": "gold_hero",
             "zone": "Hip & Shoulder Drapes", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_feather_or_leaf_brooch(38.0, 56.0, style="feather", z_top=5.6, mount="magnet_stitch")},
            {"id": "P07", "slug": "Hip_And_Braid_Adeptus_Bell", "qty": 2, "plate_group": "gold_trim",
             "zone": "Hip & Braid Tassels", "mount": "Hollow upright bell w/ top bail (0 supports)",
             "builder": lambda: motif_bell_ornament(24.0, 26.0)},
            {"id": "P08", "slug": "Shoe_Toe_Gold_Chevron_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_trim",
             "zone": "Shoe Toe Boxes (L & R)", "mount": "MW_99 Shoe-Curved (R=32mm)",
             "builder": lambda: motif_shoe_toe_chevron(42.0, 36.0, radius_mm=32.0)},
            {"id": "P09", "slug": "RedCord_Tassel_Ferrule_Cap", "qty": 4, "plate_group": "gold_trim",
             "zone": "Red Cord Tassels", "mount": "Hollow Ø4.6mm cord chamber",
             "builder": lambda: motif_cord_aglet(10.0, 22.0)},
        ],
    },
]


def main():
    only = set(sys.argv[1:])
    for sp in SPECS:
        if only and sp["code"] not in only:
            continue
        run_character_build(sp, render_blender=True)
    print("\nWAVE-3A (C021-C026) RUN COMPLETE!")


if __name__ == "__main__":
    main()
