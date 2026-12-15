#!/usr/bin/env python3
"""
Builds MW_100-C027 through MW_100-C032 (Wave 3B — Final 6 Verified Genshin Impact Characters
completing all 30 new characters C003-C032 / 32 total:
Wriothesley, Lyney, Alhaitham, Kaveh, Cyno, and Kinich) — complete with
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
    motif_belt_buckle_frame,
    motif_chain_cuff_link,
    motif_collar_tip_spear,
    motif_cord_aglet,
    motif_crescent_moon_pendant,
    motif_curved_crown_tiara,
    motif_curved_cuff_or_pauldron,
    motif_faceted_stud_or_button,
    motif_feather_or_leaf_brooch,
    motif_headphones_earpiece,
    motif_key_or_dagger_charm,
    motif_pendant_drop,
    motif_ring_or_bangle,
    motif_shoe_toe_chevron,
    motif_starburst_brooch,
    motif_teardrop_brooch,
)


SPECS = [
    # -----------------------------------------------------------------------
    # C027 — WRIOTHESLEY (Fortress of Meropide - Fontaine)
    # -----------------------------------------------------------------------
    {
        "code": "C027", "slug": "Wriothesley", "name": "Wriothesley (Fortress of Meropide - Fontaine)",
        "palette": ["#C4C8D0", "#9E2428"],
        "plate_groups": [
            ("silver", "Steel Silver Curved Handcuff Rings, Gauntlet Plates & Chain Links", "#C4C8D0", 1),
            ("crimson", "Crimson/Gunmetal Spear Drops, Collar Tips, Belt Buckles & Studs", "#9E2428", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Meropide_Handcuff_Wrist_Ring_Curved", "qty": 2, "curved": True, "plate_group": "silver",
             "zone": "Waist Chain / Wrists (Iconic Twin Cuffs)", "mount": "Ø64mm ergonomic split handcuff ring w/ open slip gap (0 supports)",
             "builder": lambda: motif_ring_or_bangle(64.0, height_mm=16.0, wall_mm=5.5, open_gap_mm=20.0, claw_tip=True)},
            {"id": "P02a", "slug": "Forearm_Gauntlet_Guard_Curved_Rigged", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "silver",
             "zone": "Forearms / Gauntlet Wraps", "mount": "MW_99 Arm-Curved (R=44mm) + twin 20mm strap bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(92.0, 56.0, radius_mm=44.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P02b", "slug": "Forearm_Gauntlet_Guard_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "silver",
             "zone": "Forearm Guard (Clean Shell)", "mount": "MW_99 Arm-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(92.0, 56.0, radius_mm=44.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P03", "slug": "Handcuff_Crimson_Arrow_Spear_Charm", "qty": 2, "plate_group": "crimson",
             "zone": "Handcuff Finial Barbs", "mount": "Top jump-ring lug",
             "builder": lambda: motif_key_or_dagger_charm(58.0, head_w_mm=22.0, style="dagger", z_top=5.4)},
            {"id": "P04", "slug": "Heavy_Harness_Chain_Link_Bar", "qty": 6, "plate_group": "silver",
             "zone": "Chest, Waist & Handcuff Chains", "mount": "Heavy beveled industrial chain link",
             "builder": lambda: motif_chain_cuff_link(48.0, 22.0, z_top=6.0)},
            {"id": "P05", "slug": "Coat_Lapel_And_Collar_Spear_Tip", "qty": 4, "plate_group": "crimson",
             "zone": "Fur Coat Collar & Shoulder Tabs", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(26.0, 38.0, with_clip_slot=False)},
            {"id": "P06", "slug": "Belt_And_Boot_Heavy_Rect_Buckle", "qty": 4, "plate_group": "silver",
             "zone": "Waist Belt & Combat Boots", "mount": "Open beveled heavy strap buckle",
             "builder": lambda: motif_belt_buckle_frame(48.0, 34.0, style="rect", z_top=5.8)},
            {"id": "P07", "slug": "Vest_And_Tie_Diamond_Rivet_Stud", "qty": 6, "plate_group": "crimson",
             "zone": "Vest Placket & Necktie", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="diamond", z_top=5.0, mount="stitch")},
        ],
    },

    # -----------------------------------------------------------------------
    # C028 — LYNEY (Fontaine Magician)
    # -----------------------------------------------------------------------
    {
        "code": "C028", "slug": "Lyney", "name": "Lyney (Fontaine Magician)",
        "palette": ["#DCB250", "#A6202C"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Curved Top-Hat Crest, Curved Wrist Cuffs & Bow-Tie Brooch", "#DCB250", 1),
            ("gold_trim", "Silk Gold Card-Diamond Lapel Pins, Corset Buckles & Boot Trim", "#A6202C", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "TopHat_Magician_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Top Hat Front Band", "mount": "MW_99 Hat-Curved (R=88mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(142.0, 48.0, radius_mm=88.0, n_arches=3, spires_with_balls=True, with_rig=True)},
            {"id": "P01b", "slug": "TopHat_Magician_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Top Hat Crest (Clean Shell)", "mount": "MW_99 Hat-Curved clean shell",
             "builder": lambda: motif_curved_crown_tiara(142.0, 48.0, radius_mm=88.0, n_arches=3, spires_with_balls=True, with_rig=False)},
            {"id": "P02", "slug": "Throat_BowTie_Teardrop_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Center Neck Ribbon Bow", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_teardrop_brooch(44.0, 58.0, z_top=6.4, crown_wings=True, mount="brooch_magnet")},
            {"id": "P03", "slug": "Wrist_Sleeve_Arch_Cuff_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Left & Right Wrists", "mount": "MW_99 Wrist-Curved (R=38mm) + hidden elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(78.0, 38.0, radius_mm=38.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P04", "slug": "PlayingCard_Diamond_Lapel_Pin", "qty": 4, "plate_group": "gold_trim",
             "zone": "Hat Ribbon, Vest & Cape Lapels", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(28.0, shape="diamond", z_top=5.4, mount="magnet_stitch")},
            {"id": "P05", "slug": "Waistcoat_And_Garter_Diamond_Buckle", "qty": 4, "plate_group": "gold_hero",
             "zone": "Corset Waist & Thigh Garters", "mount": "Open beveled diamond buckle",
             "builder": lambda: motif_belt_buckle_frame(38.0, 26.0, style="diamond", z_top=4.8)},
            {"id": "P06", "slug": "Cape_And_Hip_Diamond_Pendant_Drop", "qty": 4, "plate_group": "gold_trim",
             "zone": "Hip Straps & Cape Tails", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(18.0, 38.0, style="diamond", z_top=4.8)},
            {"id": "P07", "slug": "Collar_And_Boot_Spear_Tip", "qty": 4, "plate_group": "gold_hero",
             "zone": "Collar Points & Boot Straps", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(22.0, 34.0, with_clip_slot=False)},
            {"id": "P08", "slug": "Waist_Cord_Aglet_Cap", "qty": 2, "plate_group": "gold_hero",
             "zone": "Waist Tassel Cords", "mount": "Hollow Ø4.6mm cord chamber",
             "builder": lambda: motif_cord_aglet(10.0, 22.0)},
        ],
    },

    # -----------------------------------------------------------------------
    # C029 — ALHAITHAM (Sumeru Akademiya)
    # -----------------------------------------------------------------------
    {
        "code": "C029", "slug": "Alhaitham", "name": "Alhaitham (Sumeru Akademiya)",
        "palette": ["#DCB454", "#228E76"],
        "plate_groups": [
            ("hero", "Iconic Acoustic Headphones Earpieces, Curved Gauntlet & Boot Chevrons", "#DCB454", 1),
            ("trim", "Sumeru Diamond Key Pin, Cloak Brooch, Chest Studs & Cord Caps", "#228E76", 2),
        ],
        "parts": [
            {"id": "P01", "slug": "Iconic_Akademiya_Headphones_Earpiece", "qty": 2, "curved": True, "plate_group": "hero",
             "zone": "Left & Right Ears (Iconic Acoustic Cups)", "mount": "Featherweight hollowed ergonomic octagonal ear-cup (0 supports)",
             "builder": lambda: motif_headphones_earpiece(58.0, z_top=18.5)},
            {"id": "P02a", "slug": "Forearm_Gauntlet_Armor_Cuff_Curved_Rigged", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Forearms / Gloves", "mount": "MW_99 Arm-Curved (R=44mm) + twin 20mm elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(88.0, 48.0, radius_mm=44.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P02b", "slug": "Forearm_Gauntlet_Armor_Cuff_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "hero",
             "zone": "Forearm Gauntlet (Clean Shell)", "mount": "MW_99 Arm-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(88.0, 48.0, radius_mm=44.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P03", "slug": "Boot_Front_Gold_Chevron_Armor_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Front Boot Insteps (L & R)", "mount": "MW_99 Boot-Curved (R=36mm) concave glue back",
             "builder": lambda: motif_shoe_toe_chevron(52.0, 56.0, radius_mm=36.0)},
            {"id": "P04", "slug": "Cloak_Shoulder_Starburst_Clasp", "qty": 1, "plate_group": "hero",
             "zone": "Left Shoulder Cloak Anchor", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_starburst_brooch(52.0, n_points=8, z_top=6.2, bottom_spike=True, mount="brooch_magnet")},
            {"id": "P05", "slug": "House_Key_Lapel_Charm", "qty": 1, "plate_group": "trim",
             "zone": "Waist / Cloak Chain", "mount": "Top jump-ring bail lug",
             "builder": lambda: motif_key_or_dagger_charm(60.0, head_w_mm=22.0, style="key", z_top=5.2)},
            {"id": "P06", "slug": "Chest_And_Belt_Emerald_Diamond_Stud", "qty": 6, "plate_group": "trim",
             "zone": "Chest Straps & Belt", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(26.0, shape="diamond", z_top=5.2, mount="magnet_stitch")},
            {"id": "P07", "slug": "Belt_Hex_Frame_Buckle", "qty": 2, "plate_group": "hero",
             "zone": "Waist Belt", "mount": "Open beveled hexagonal buckle",
             "builder": lambda: motif_belt_buckle_frame(48.0, 32.0, style="hex", z_top=5.4)},
            {"id": "P08", "slug": "Cloak_Hem_Tassel_Ferrule", "qty": 4, "plate_group": "hero",
             "zone": "Cloak Corner Cords", "mount": "Hollow Ø4.6mm cord bore",
             "builder": lambda: motif_cord_aglet(10.5, 24.0)},
        ],
    },

    # -----------------------------------------------------------------------
    # C030 — KAVEH (Sumeru Architect)
    # -----------------------------------------------------------------------
    {
        "code": "C030", "slug": "Kaveh", "name": "Kaveh (Sumeru Architect)",
        "palette": ["#DCB250", "#9E262E"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Feather Hairpins, Curved Waist Sash Clasp & Architect Key", "#DCB250", 1),
            ("gold_trim", "Silk Gold Cape Corner Brackets, Chest Brooches, Earrings & Cord Caps", "#9E262E", 2),
        ],
        "parts": [
            {"id": "P01", "slug": "Iconic_Swept_Feather_Hairclip", "qty": 2, "plate_group": "gold_hero",
             "zone": "Left Side Hair / Bangs", "mount": "Recessed MW_66 hair-clip tunnel",
             "builder": lambda: motif_feather_or_leaf_brooch(40.0, 68.0, style="feather", z_top=5.8, mount="hair_clip")},
            {"id": "P02a", "slug": "Waist_Sash_Architect_Plate_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Front Waist Sash", "mount": "MW_99 Hip-Curved (R=118mm) + twin strap bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(106.0, 52.0, radius_mm=118.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P02b", "slug": "Waist_Sash_Architect_Plate_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Waist Sash Plate (Clean Shell)", "mount": "MW_99 Hip-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(106.0, 52.0, radius_mm=118.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P03", "slug": "Sumeru_Architect_Key_Pendant", "qty": 1, "plate_group": "gold_hero",
             "zone": "Hip Chain / Sash", "mount": "Top jump-ring bail lug",
             "builder": lambda: motif_key_or_dagger_charm(64.0, head_w_mm=24.0, style="key", z_top=5.4)},
            {"id": "P04", "slug": "Cloak_Shoulder_Teardrop_Brooch", "qty": 2, "plate_group": "gold_hero",
             "zone": "Left & Right Cape Shoulders", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_teardrop_brooch(38.0, 54.0, z_top=6.0, crown_wings=True, mount="brooch_magnet")},
            {"id": "P05", "slug": "CapeTail_Brass_Corner_Guard", "qty": 4, "plate_group": "gold_trim",
             "zone": "Crimson Cape Lower Points", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(28.0, 42.0, with_clip_slot=False)},
            {"id": "P06", "slug": "Diamond_Drop_Earring", "qty": 2, "plate_group": "gold_trim",
             "zone": "Left & Right Ears", "mount": "Top ear-hook lug",
             "builder": lambda: motif_pendant_drop(16.0, 36.0, style="diamond", z_top=4.6)},
            {"id": "P07", "slug": "Shirt_And_Cuff_Hex_Buckle", "qty": 2, "plate_group": "gold_hero",
             "zone": "Sleeves & Waist Belt", "mount": "Open beveled hex buckle",
             "builder": lambda: motif_belt_buckle_frame(42.0, 28.0, style="hex", z_top=5.0)},
            {"id": "P08", "slug": "Cape_And_Sash_Tassel_Cap", "qty": 4, "plate_group": "gold_hero",
             "zone": "Cape & Hip Tassel Cords", "mount": "Hollow Ø4.6mm cord chamber",
             "builder": lambda: motif_cord_aglet(10.0, 24.0)},
        ],
    },

    # -----------------------------------------------------------------------
    # C031 — CYNO (General Mahamatra - Sumeru)
    # -----------------------------------------------------------------------
    {
        "code": "C031", "slug": "Cyno", "name": "Cyno (General Mahamatra - Sumeru)",
        "palette": ["#DCB24A", "#2C2E42"],
        "plate_groups": [
            ("hero", "MW_99 Curved Brow Diadem, Curved Forearm Bracers & Curved Belt Plate", "#DCB24A", 1),
            ("trim", "Egyptian Arm Bangles, Loincloth Medallion, Belt Buckles & Drops", "#2C2E42", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Anubis_Brow_Diadem_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Forehead / Headdress Brow Band", "mount": "MW_99 Head-Curved (R=82mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(156.0, 50.0, radius_mm=82.0, n_arches=3, spires_with_balls=False, with_rig=True)},
            {"id": "P01b", "slug": "Anubis_Brow_Diadem_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "hero",
             "zone": "Anubis Brow Diadem (Clean Shell)", "mount": "MW_99 Head-Curved clean shell",
             "builder": lambda: motif_curved_crown_tiara(156.0, 50.0, radius_mm=82.0, n_arches=3, spires_with_balls=False, with_rig=False)},
            {"id": "P02", "slug": "Forearm_Mahamatra_Bracer_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Left & Right Forearms", "mount": "MW_99 Forearm-Curved (R=42mm) + twin 20mm elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(94.0, 96.0, radius_mm=42.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P03", "slug": "Waist_Belt_Scarab_Buckle_Curved", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Center Front Waist Belt", "mount": "MW_99 Hip-Curved (R=118mm) + twin belt bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(96.0, 54.0, radius_mm=118.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P04", "slug": "UpperArm_Egyptian_Gold_Bangle", "qty": 2, "curved": True, "plate_group": "trim",
             "zone": "Upper Biceps (L & R)", "mount": "Ø78mm ergonomic split arm bangle (0 supports)",
             "builder": lambda: motif_ring_or_bangle(78.0, height_mm=14.0, wall_mm=4.4, open_gap_mm=22.0, claw_tip=False)},
            {"id": "P05", "slug": "Loincloth_Front_Sun_Medallion", "qty": 1, "plate_group": "hero",
             "zone": "Front Skirt Tab", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_starburst_brooch(48.0, n_points=8, z_top=6.2, bottom_spike=True, mount="brooch_magnet")},
            {"id": "P06", "slug": "Belt_Side_Hex_Strap_Buckle", "qty": 2, "plate_group": "trim",
             "zone": "Side Hip Belt", "mount": "Open beveled hex buckle",
             "builder": lambda: motif_belt_buckle_frame(44.0, 30.0, style="hex", z_top=5.2)},
            {"id": "P07", "slug": "Skirt_And_Collar_Gold_Spear_Drop", "qty": 4, "plate_group": "hero",
             "zone": "Collar Back & Skirt Hems", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(18.0, 38.0, style="spear", z_top=4.8)},
        ],
        "flagged": [
            {
                "flag_id": "F01", "name": "Full Anubis Jackal-Ear Headdress Hood / Ear Shells", "qty": 1,
                "ref_file": "01_cyno_ref_1.jpg", "crop_box": (0.20, 0.00, 0.80, 0.35),
                "reason": "Tall organic sculpted Anubis jackal-ear helmet shell — brow diadem crown is included in P01a/P01b, while full jackal-ear cowl/helmet is flagged as a dedicated helmet project (no Tripo 3D).",
            }
        ],
    },

    # -----------------------------------------------------------------------
    # C032 — KINICH (Scions of the Canopy - Natlan)
    # -----------------------------------------------------------------------
    {
        "code": "C032", "slug": "Kinich", "name": "Kinich (Scions of the Canopy - Natlan)",
        "palette": ["#42B87A", "#E2A63C"],
        "plate_groups": [
            ("hero", "Pixel Wrist Watch Cuffs, Curved Bandana Clasp & Chest Pixel Pendant", "#42B87A", 1),
            ("trim", "8-Bit Chamfered Square Chest/Strap Tiles, Buckles, Knuckle Rings & Tips", "#E2A63C", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Bandana_Pixel_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "hero",
             "zone": "Forehead Bandana Center", "mount": "MW_99 Forehead-Curved (R=78mm) + twin hidden clip bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(94.0, 36.0, radius_mm=78.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P01b", "slug": "Bandana_Pixel_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "hero",
             "zone": "Bandana Crest (Clean Shell)", "mount": "MW_99 Forehead-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(94.0, 36.0, radius_mm=78.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P02", "slug": "Wrist_Pixel_Watch_Cuff_Curved", "qty": 2, "curved": True, "plate_group": "hero",
             "zone": "Left & Right Wrists", "mount": "Ø62mm ergonomic split cuff band (0 supports)",
             "builder": lambda: motif_ring_or_bangle(62.0, height_mm=20.0, wall_mm=4.4, open_gap_mm=22.0, claw_tip=False)},
            {"id": "P03", "slug": "Chest_Pixel_Diamond_Emblem", "qty": 1, "plate_group": "hero",
             "zone": "Center Upper Chest", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_faceted_stud_or_button(52.0, shape="square", z_top=6.6, mount="brooch_magnet")},
            {"id": "P04", "slug": "Chest_And_Strap_Pixel_Square_Tile", "qty": 8, "plate_group": "trim",
             "zone": "Chest Harness, Shorts & Sleeves", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="square", z_top=5.2, mount="stitch")},
            {"id": "P05", "slug": "Harness_And_Waist_Pixel_Frame_Buckle", "qty": 4, "plate_group": "trim",
             "zone": "Shoulder Harness & Waist Belt", "mount": "Open beveled rectangular pixel frame",
             "builder": lambda: motif_belt_buckle_frame(44.0, 32.0, style="rect", z_top=5.4)},
            {"id": "P06", "slug": "Glove_Knuckle_Armor_Ring", "qty": 2, "curved": True, "plate_group": "trim",
             "zone": "Gloved Fingers", "mount": "Ø19.5mm ergonomic finger band",
             "builder": lambda: motif_ring_or_bangle(19.5, height_mm=10.0, wall_mm=2.4, open_gap_mm=3.5, claw_tip=False)},
            {"id": "P07", "slug": "Bandana_And_Sash_Pixel_Charm_Drop", "qty": 4, "plate_group": "hero",
             "zone": "Bandana & Hip Sash Ends", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(18.0, 34.0, style="diamond", z_top=4.8)},
            {"id": "P08", "slug": "Harness_Cord_Aglet_Tip", "qty": 2, "plate_group": "trim",
             "zone": "Drawstring / Sash Cords", "mount": "Hollow Ø4.6mm cord chamber",
             "builder": lambda: motif_cord_aglet(10.5, 22.0)},
        ],
    },
]


def main():
    only = set(sys.argv[1:])
    for sp in SPECS:
        if only and sp["code"] not in only:
            continue
        run_character_build(sp, render_blender=True)
    print("\nWAVE-3B (C027-C032) RUN COMPLETE!")


if __name__ == "__main__":
    main()
