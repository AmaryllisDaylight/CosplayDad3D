#!/usr/bin/env python3
"""
Builds MW_100-C015 through MW_100-C020 (Wave 2B — 6 Verified Genshin Impact Characters:
Kaedehara Kazuha, Yelan, Tartaglia/Childe, Eula, Mona, and Klee) — complete with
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
    motif_faceted_stud_or_button,
    motif_feather_or_leaf_brooch,
    motif_key_or_dagger_charm,
    motif_pendant_drop,
    motif_ring_or_bangle,
    motif_rosette_flower_clasp,
    motif_starburst_brooch,
    motif_teardrop_brooch,
)


SPECS = [
    # -----------------------------------------------------------------------
    # C015 — KAEDEHARA KAZUHA (Inazuma)
    # -----------------------------------------------------------------------
    {
        "code": "C015", "slug": "Kaedehara_Kazuha", "name": "Kaedehara Kazuha (Inazuma)",
        "palette": ["#D4A84E", "#22242B"],
        "plate_groups": [
            ("armor", "Curved Sode Shoulder Armor, Gold Crest Crown & Crescent Collar Clasp", "#22242B", 2),
            ("gold", "Silk Gold Maple-Leaf Clasps, Strap Buckles, Sash Bell & Cord Tips", "#D4A84E", 1),
        ],
        "parts": [
            {"id": "P01a", "slug": "Sode_Shoulder_Armor_Plate_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "armor",
             "zone": "Left Upper Arm / Shoulder (Sode)", "mount": "MW_99 Arm-Curved (R=68mm) + twin 20mm lacing bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(116.0, 92.0, radius_mm=68.0, pointed_arch=False, with_strap_bridges=True)},
            {"id": "P01b", "slug": "Sode_Shoulder_Armor_Plate_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "armor",
             "zone": "Left Shoulder Armor (Clean Shell)", "mount": "MW_99 Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(116.0, 92.0, radius_mm=68.0, pointed_arch=False, with_strap_bridges=False)},
            {"id": "P02", "slug": "Shoulder_Gold_Crest_Crown_Curved", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold",
             "zone": "Top of Left Shoulder Sode", "mount": "MW_99 Curved (R=72mm) + hidden clip bridges",
             "builder": lambda: motif_curved_crown_tiara(114.0, 40.0, radius_mm=72.0, n_arches=3, spires_with_balls=False, with_rig=True)},
            {"id": "P03", "slug": "Collar_Crescent_Clasp_Plate", "qty": 1, "plate_group": "gold",
             "zone": "Left Collarbone / Cord Anchor", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_crescent_moon_pendant(54.0, z_top=6.2, center_star=False, top_eyelet=True)},
            {"id": "P04", "slug": "Maple_Leaf_Sash_Clasp_Large", "qty": 2, "plate_group": "gold",
             "zone": "Right Hip Sash & Shoulder Knot", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_feather_or_leaf_brooch(54.0, 58.0, style="maple", z_top=6.0, mount="brooch_magnet")},
            {"id": "P05", "slug": "Maple_Leaf_Thigh_Charm_Small", "qty": 2, "plate_group": "gold",
             "zone": "Thigh Ribbon & Collar Accent", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_feather_or_leaf_brooch(34.0, 38.0, style="maple", z_top=5.2, mount="magnet_stitch")},
            {"id": "P06", "slug": "CrossChest_And_Hakama_Strap_Buckle", "qty": 3, "plate_group": "gold",
             "zone": "Cross-Chest & Front Hakama Tabs", "mount": "Open beveled rectangular slider buckle",
             "builder": lambda: motif_belt_buckle_frame(44.0, 30.0, style="rect", z_top=5.2)},
            {"id": "P07", "slug": "Sash_Tassel_Bell_Ornament", "qty": 1, "plate_group": "gold",
             "zone": "Waist Sash Cord Drop", "mount": "Hollow upright bell w/ top bail (0 supports)",
             "builder": lambda: motif_bell_ornament(26.0, 28.0)},
            {"id": "P08", "slug": "Belt_End_And_Cord_Tassel_Tip", "qty": 4, "plate_group": "gold",
             "zone": "Waist Sash & Cord Tips", "mount": "Hollow Ø4.6mm cord knot chamber",
             "builder": lambda: motif_cord_aglet(10.5, 24.0)},
        ],
    },

    # -----------------------------------------------------------------------
    # C016 — YELAN (Liyue — Jewelry & Wrist Hardware Pack)
    # -----------------------------------------------------------------------
    {
        "code": "C016", "slug": "Yelan", "name": "Yelan (Liyue - Jewelry & Wrist Pack)",
        "palette": ["#32A8A8", "#C8CED8"],
        "plate_groups": [
            ("silver", "Silk Silver Conical Earrings, Beaded Wrist Cuff & Diamond Drops", "#C8CED8", 2),
            ("jade", "Turquoise Jade Solid Wrist Bangle (0 Supports)", "#32A8A8", 1),
        ],
        "parts": [
            {"id": "P01a", "slug": "DoubleRim_Wrist_Cuff_Curved_Rigged", "qty": 1, "curved": True, "plate_group": "silver",
             "zone": "Right Wrist", "mount": "MW_99 Ergonomic Split Wrist Cuff (Ø62mm inner, open slip gap)",
             "builder": lambda: motif_ring_or_bangle(62.0, height_mm=24.0, wall_mm=4.2, open_gap_mm=24.0, claw_tip=False)},
            {"id": "P02", "slug": "Turquoise_Jade_Wrist_Bangle", "qty": 1, "curved": True, "plate_group": "jade",
             "zone": "Wrist Bangle Stack", "mount": "Continuous smooth circular bangle (Ø65mm inner, 0 supports)",
             "builder": lambda: motif_ring_or_bangle(65.0, height_mm=10.5, wall_mm=4.8, open_gap_mm=0.0, claw_tip=False)},
            {"id": "P03", "slug": "Conical_Wrap_Earring_Shell", "qty": 2, "plate_group": "silver",
             "zone": "Left & Right Ears", "mount": "Tapered rolled-cone hollow earring ferrule (0 supports)",
             "builder": lambda: motif_cord_aglet(12.0, 32.0)},
            {"id": "P04", "slug": "Earring_Elongated_Lozenge_Drop", "qty": 2, "plate_group": "jade",
             "zone": "Lower Earring Gem Drops", "mount": "Top jump-ring bail lug",
             "builder": lambda: motif_pendant_drop(12.0, 26.0, style="diamond", z_top=4.6)},
        ],
    },

    # -----------------------------------------------------------------------
    # C017 — TARTAGLIA / CHILDE (Fatui Harbinger - Snezhnaya)
    # -----------------------------------------------------------------------
    {
        "code": "C017", "slug": "Tartaglia_Childe", "name": "Tartaglia (Childe - Fatui Harbinger)",
        "palette": ["#A8262A", "#D0D4DC"],
        "plate_groups": [
            ("crimson", "Crimson/Gold Fatui Side Head Mask & Curved Torso Armor Plate", "#A8262A", 1),
            ("silver", "Silver Placket Clasps, Cape Brooch, Knuckle Rings & Kite Finials", "#D0D4DC", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Fatui_Side_Head_Mask_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "crimson",
             "zone": "Left Side of Head / Temple", "mount": "MW_99 Head-Curved (R=78mm) + twin hidden MW_66 clip tunnels",
             "builder": lambda: motif_curved_side_mask(108.0, 126.0, radius_mm=78.0, with_rig=True)},
            {"id": "P01b", "slug": "Fatui_Side_Head_Mask_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "crimson",
             "zone": "Left Side of Head (Clean Shell)", "mount": "MW_99 Head-Curved clean shell",
             "builder": lambda: motif_curved_side_mask(108.0, 126.0, radius_mm=78.0, with_rig=False)},
            {"id": "P02", "slug": "Chest_Rib_Armor_Plate_Curved", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "crimson",
             "zone": "Upper Chest / Collar Guard", "mount": "MW_99 Torso-Curved (R=120mm) + twin lacing bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(112.0, 68.0, radius_mm=120.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P03", "slug": "Jacket_DoubleDiamond_Placket_Clasp", "qty": 3, "plate_group": "silver",
             "zone": "Center-Left Jacket Front", "mount": "Open beveled double-diamond clasp frame",
             "builder": lambda: motif_belt_buckle_frame(54.0, 24.0, style="infinity_x", z_top=5.2)},
            {"id": "P04", "slug": "Shoulder_Cape_Diamond_Brooch", "qty": 1, "plate_group": "silver",
             "zone": "Left Shoulder Cape Clasp", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_teardrop_brooch(44.0, 58.0, z_top=6.4, crown_wings=True, mount="brooch_magnet")},
            {"id": "P05", "slug": "Cape_Chain_Anchor_Diamond_Stud", "qty": 2, "plate_group": "silver",
             "zone": "Upper Chest / Shoulder Chain", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(26.0, shape="diamond", z_top=5.2, mount="magnet_stitch")},
            {"id": "P06", "slug": "Glove_Finger_Armor_Ring", "qty": 4, "curved": True, "plate_group": "silver",
             "zone": "Gloved Fingers", "mount": "Ø19.0mm ergonomic finger band w/ open sizing gap",
             "builder": lambda: motif_ring_or_bangle(19.0, height_mm=10.0, wall_mm=2.2, open_gap_mm=3.5, claw_tip=False)},
            {"id": "P07", "slug": "Glove_Knuckle_Spike_Claw_Ring", "qty": 2, "curved": True, "plate_group": "silver",
             "zone": "Index & Middle Knuckles", "mount": "Ø19.5mm spiked knuckle guard ring",
             "builder": lambda: motif_ring_or_bangle(19.5, height_mm=11.0, wall_mm=2.3, open_gap_mm=3.5, claw_tip=True)},
            {"id": "P08", "slug": "CoatHem_Square_Diamond_Badge", "qty": 1, "plate_group": "silver",
             "zone": "Lower Coat Hem", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(34.0, shape="square", z_top=5.4, mount="magnet_stitch")},
            {"id": "P09", "slug": "Boot_And_Cuff_Kite_Pendant_Tip", "qty": 6, "plate_group": "silver",
             "zone": "Cuffs, Belt & Boots", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(16.0, 34.0, style="spear", z_top=4.6)},
            {"id": "P10", "slug": "Left_Ear_Conical_Earring", "qty": 1, "plate_group": "crimson",
             "zone": "Left Ear", "mount": "Hollow conical earring drop (0 supports)",
             "builder": lambda: motif_cord_aglet(10.0, 26.0)},
        ],
    },

    # -----------------------------------------------------------------------
    # C018 — EULA (Mondstadt - Lawrence Clan)
    # -----------------------------------------------------------------------
    {
        "code": "C018", "slug": "Eula", "name": "Eula (Mondstadt - Lawrence Clan)",
        "palette": ["#CED4DF", "#D4B058"],
        "plate_groups": [
            ("silver", "Silk Silver Curved Lawrence Hip Crest, Sword Brooch, Headband Star & Earrings", "#CED4DF", 1),
            ("gold", "Silk Gold Winged Tie Crest, Cape Tips, Cuff Rings & Belt Bars", "#D4B058", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Lawrence_Hip_Winged_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "silver",
             "zone": "Right Hip Belt Anchor", "mount": "MW_99 Hip-Curved (R=118mm) + twin hidden strap bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(98.0, 62.0, radius_mm=118.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P01b", "slug": "Lawrence_Hip_Winged_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "silver",
             "zone": "Right Hip Crest (Clean Shell)", "mount": "MW_99 Hip-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(98.0, 62.0, radius_mm=118.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P02", "slug": "Necktie_Sword_Crest_Brooch", "qty": 1, "plate_group": "silver",
             "zone": "Upper Collar / Necktie", "mount": "Flat Z=0 sword crossguard brooch (0 supports)",
             "builder": lambda: motif_key_or_dagger_charm(66.0, head_w_mm=28.0, style="dagger", z_top=5.6)},
            {"id": "P03", "slug": "Necktie_Lower_Winged_Emblem", "qty": 1, "plate_group": "gold",
             "zone": "Lower Necktie Tip", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_feather_or_leaf_brooch(40.0, 48.0, style="feather", z_top=5.4, mount="magnet_stitch")},
            {"id": "P04", "slug": "Headband_4Point_Star_Hairclip", "qty": 1, "plate_group": "silver",
             "zone": "Right Side of Hairband", "mount": "Recessed MW_66 hair-clip tunnel",
             "builder": lambda: motif_starburst_brooch(40.0, n_points=4, z_top=5.8, bottom_spike=False, mount="hair_clip")},
            {"id": "P05", "slug": "Faceted_Crystal_Drop_Earring", "qty": 2, "plate_group": "silver",
             "zone": "Left & Right Ears", "mount": "Top ear-hook lug",
             "builder": lambda: motif_pendant_drop(16.0, 34.0, style="diamond", z_top=4.8)},
            {"id": "P06", "slug": "Chest_Faceted_Diamond_Stud", "qty": 1, "plate_group": "silver",
             "zone": "Front Chest Placket", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(28.0, shape="diamond", z_top=5.4, mount="magnet_stitch")},
            {"id": "P07", "slug": "Cape_Hem_Spear_Tip", "qty": 2, "plate_group": "gold",
             "zone": "Lower Cape Points", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(24.0, 36.0, with_clip_slot=False)},
            {"id": "P08", "slug": "Cape_4Point_Mini_Star_Stud", "qty": 2, "plate_group": "silver",
             "zone": "Cape Trim", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_starburst_brooch(24.0, n_points=4, z_top=4.8, bottom_spike=False, mount="stitch")},
            {"id": "P09", "slug": "Glove_Cuff_Band_Ring", "qty": 2, "curved": True, "plate_group": "gold",
             "zone": "Wrist Cuffs", "mount": "Open beveled link frame",
             "builder": lambda: motif_chain_cuff_link(44.0, 18.0, z_top=5.0)},
            {"id": "P10", "slug": "Waist_Belt_Rectangular_Bar_Buckle", "qty": 4, "plate_group": "gold",
             "zone": "Waist & Thigh Straps", "mount": "Open rectangular belt slide",
             "builder": lambda: motif_belt_buckle_frame(32.0, 20.0, style="rect", z_top=4.6)},
        ],
    },

    # -----------------------------------------------------------------------
    # C019 — MONA (Mondstadt - Astrologer)
    # -----------------------------------------------------------------------
    {
        "code": "C019", "slug": "Mona", "name": "Mona (Mondstadt - Astrologer)",
        "palette": ["#DCBA56", "#B62B38"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Crescent-Moon Star Badges, Chest Star & Headband Clasp", "#DCBA56", 1),
            ("gold_trim", "Silk Gold 4-Point Star Studs (L/M/S), Twin-Tail Caps & Hairpins", "#DCBA56", 1),
        ],
        "parts": [
            {"id": "P01", "slug": "Crescent_Moon_8Point_Star_Badge", "qty": 2, "plate_group": "gold_hero",
             "zone": "Witch Hat Front & Thigh Garter", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_crescent_moon_pendant(68.0, z_top=6.6, center_star=True, top_eyelet=False)},
            {"id": "P02", "slug": "Chest_Compass_Star_Pendant", "qty": 1, "plate_group": "gold_hero",
             "zone": "Collar / Center Chest", "mount": "Top jump-ring lug + Ø6x2mm magnet",
             "builder": lambda: motif_starburst_brooch(52.0, n_points=4, z_top=6.2, bottom_spike=True, mount="magnet")},
            {"id": "P03a", "slug": "Headband_Star_Clasp_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Forehead Headband Center", "mount": "MW_99 Forehead-Curved (R=78mm) + hidden clip tunnel",
             "builder": lambda: motif_curved_crown_tiara(76.0, 34.0, radius_mm=78.0, n_arches=3, spires_with_balls=True, with_rig=True)},
            {"id": "P04", "slug": "Beveled_4Point_Star_Stud_Large", "qty": 2, "plate_group": "gold_trim",
             "zone": "Witch Hat Brim / Collar", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_starburst_brooch(34.0, n_points=4, z_top=5.4, bottom_spike=False, mount="magnet_stitch")},
            {"id": "P05", "slug": "Beveled_4Point_Star_Stud_Medium", "qty": 2, "plate_group": "gold_trim",
             "zone": "Bodysuit & Cape Points", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_starburst_brooch(24.0, n_points=4, z_top=4.8, bottom_spike=False, mount="stitch")},
            {"id": "P06", "slug": "Beveled_4Point_Star_Stud_Small", "qty": 2, "plate_group": "gold_trim",
             "zone": "Gloves / Collar Trim", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_starburst_brooch(18.0, n_points=4, z_top=4.4, bottom_spike=False, mount="stitch")},
            {"id": "P07", "slug": "TwinTail_Hair_Tassel_Cone_Cap", "qty": 2, "plate_group": "gold_trim",
             "zone": "Lower Twin-Tails", "mount": "Flared hollow conical cuff (0 supports)",
             "builder": lambda: motif_cord_aglet(22.0, 34.0)},
            {"id": "P08", "slug": "Openwork_Star_Hairpin_Charm", "qty": 2, "plate_group": "gold_trim",
             "zone": "Hair / Ears", "mount": "Top jump-ring bail lug",
             "builder": lambda: motif_pendant_drop(20.0, 28.0, style="diamond", z_top=4.6)},
        ],
    },

    # -----------------------------------------------------------------------
    # C020 — KLEE (Mondstadt - Spark Knight)
    # -----------------------------------------------------------------------
    {
        "code": "C020", "slug": "Klee", "name": "Klee (Mondstadt - Spark Knight)",
        "palette": ["#DCB24E", "#C82D32"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Beret Clover Badges, Curved Side Wing Crest & Coat Clover", "#DCB24E", 1),
            ("gold_trim", "Silk Gold Backpack Buckles, Heart Clasp, Bell & Strap Tips", "#DCB24E", 1),
        ],
        "parts": [
            {"id": "P01a", "slug": "Beret_Side_Wing_Laurel_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Left Side of Beret Hat", "mount": "MW_99 Hat-Curved (R=86mm) + twin hidden clip bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(88.0, 62.0, radius_mm=86.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P01b", "slug": "Beret_Side_Wing_Laurel_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Beret Side Crest (Clean Shell)", "mount": "MW_99 Hat-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(88.0, 62.0, radius_mm=86.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P02", "slug": "Beret_Front_4Leaf_Clover_Emblem", "qty": 1, "plate_group": "gold_hero",
             "zone": "Front Center of Beret", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_rosette_flower_clasp(46.0, n_petals=4, z_top=6.2, mount="brooch_magnet")},
            {"id": "P03", "slug": "Coat_Front_Large_4Leaf_Clover_Badge", "qty": 1, "plate_group": "gold_hero",
             "zone": "Lower Front Coat Tab", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_rosette_flower_clasp(56.0, n_petals=4, z_top=6.4, mount="brooch_magnet")},
            {"id": "P04", "slug": "Collar_And_Skirt_Clover_Brooch", "qty": 3, "plate_group": "gold_hero",
             "zone": "Collar Bow & Skirt Trim", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(30.0, shape="clover", z_top=5.2, mount="magnet_stitch")},
            {"id": "P05", "slug": "Backpack_Strap_Buckle_Frame", "qty": 2, "plate_group": "gold_trim",
             "zone": "Leather Backpack Straps", "mount": "Open beveled rectangular strap buckle",
             "builder": lambda: motif_belt_buckle_frame(44.0, 32.0, style="rect", z_top=5.4)},
            {"id": "P06", "slug": "Backpack_Strap_End_Finial", "qty": 2, "plate_group": "gold_trim",
             "zone": "Backpack Strap Tips", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(24.0, 34.0, with_clip_slot=False)},
            {"id": "P07", "slug": "Backpack_Heart_Clasp_Emblem", "qty": 1, "plate_group": "gold_trim",
             "zone": "Backpack Front Flap", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(36.0, shape="heart", z_top=5.6, mount="magnet_stitch")},
            {"id": "P08", "slug": "Dodoco_Hat_Mini_Bell_Charm", "qty": 2, "plate_group": "gold_trim",
             "zone": "Backpack / Hat Cord", "mount": "Hollow upright bell w/ top bail (0 supports)",
             "builder": lambda: motif_bell_ornament(24.0, 26.0)},
        ],
    },
]


def main():
    only = set(sys.argv[1:])
    for sp in SPECS:
        if only and sp["code"] not in only:
            continue
        run_character_build(sp, render_blender=True)
    print("\nWAVE-2B (C015-C020) RUN COMPLETE!")


if __name__ == "__main__":
    main()
