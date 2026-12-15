#!/usr/bin/env python3
"""
Builds MW_100-C003 through MW_100-C014 (12 Verified Genshin Impact Characters:
Furina, Arlecchino, Navia, Clorinde, Neuvillette, Columbina, Raiden Shogun,
Hu Tao, Zhongli, Kamisato Ayaka, Yae Miko, and Ningguang) — complete with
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
from genshin_hardware_primitives import build_click_in_collar_pinch_clip
from mw100_motifs import (
    motif_belt_buckle_frame,
    motif_collar_tip_spear,
    motif_cord_aglet,
    motif_crescent_moon_pendant,
    motif_curved_crown_tiara,
    motif_curved_cuff_or_pauldron,
    motif_faceted_stud_or_button,
    motif_fleur_de_lis_brooch,
    motif_gothic_cross_brooch,
    motif_hairpin_stick,
    motif_pendant_drop,
    motif_pleated_fan_crest,
    motif_ring_or_bangle,
    motif_rosette_flower_clasp,
    motif_ship_wheel_medallion,
    motif_shoe_toe_chevron,
    motif_starburst_brooch,
    motif_teardrop_brooch,
)


def _pair_clips():
    c1 = build_click_in_collar_pinch_clip()
    return c1 + c1.translate([0.0, 9.5, 0.0])


SPECS = [
    # -----------------------------------------------------------------------
    # C003 — FURINA (Fontaine)
    # -----------------------------------------------------------------------
    {
        "code": "C003", "slug": "Furina", "name": "Furina (Fontaine)",
        "palette": ["#D8B154", "#3B7AD9"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Curved Crown, Cuff Arches & Brooches", "#D8B154", 1),
            ("gold_trim", "Silk Gold Spear Crests, Studs, Earrings & Buckles", "#D8B154", 1),
        ],
        "parts": [
            {"id": "P01a", "slug": "TopHat_Crown_Filigree_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Top Hat Crown Rim", "mount": "MW_99 Curved (R=88mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(156.0, 48.0, radius_mm=88.0, n_arches=5, spires_with_balls=True, with_rig=True)},
            {"id": "P01b", "slug": "TopHat_Crown_Filigree_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Top Hat Crown (Clean)", "mount": "MW_99 Curved clean shell (glue to hat brim)",
             "builder": lambda: motif_curved_crown_tiara(156.0, 48.0, radius_mm=88.0, n_arches=5, spires_with_balls=True, with_rig=False)},
            {"id": "P02", "slug": "Hat_Spearhead_Crest", "qty": 4, "plate_group": "gold_trim",
             "zone": "Top Hat Band", "mount": "Flush Z=0 stitch tunnel + magnet",
             "builder": lambda: motif_pendant_drop(24.0, 52.0, style="spear", z_top=5.2)},
            {"id": "P03", "slug": "Hat_Bow_Teardrop_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Top Hat Bow Center", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_teardrop_brooch(44.0, 62.0, z_top=6.6, crown_wings=True, mount="brooch_magnet")},
            {"id": "P04", "slug": "Collar_Teardrop_Pendant", "qty": 1, "plate_group": "gold_hero",
             "zone": "Throat Cravat Ribbon", "mount": "Top jump-ring lug + magnet",
             "builder": lambda: motif_teardrop_brooch(30.0, 48.0, z_top=5.8, crown_wings=True, top_eyelet=True, mount="magnet")},
            {"id": "P05", "slug": "Vest_Long_Teardrop_Brooch", "qty": 2, "plate_group": "gold_hero",
             "zone": "Front Vest Lapels", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_teardrop_brooch(28.0, 56.0, z_top=5.8, crown_wings=False, mount="magnet_stitch")},
            {"id": "P06", "slug": "Chest_Starburst_Gem_Pin", "qty": 1, "plate_group": "gold_hero",
             "zone": "Upper Chest / Lapel", "mount": "Ø8x2mm magnet pocket",
             "builder": lambda: motif_starburst_brooch(42.0, n_points=8, z_top=6.0, bottom_spike=True, mount="magnet")},
            {"id": "P07", "slug": "Rear_Bow_Star_Finial_Clasp", "qty": 1, "plate_group": "gold_hero",
             "zone": "Lower Back Waist Bow", "mount": "25mm brooch pin bay + magnet",
             "builder": lambda: motif_starburst_brooch(48.0, n_points=5, z_top=6.4, bottom_spike=True, mount="brooch_magnet")},
            {"id": "P08", "slug": "Sleeve_Cuff_Arch_Plate_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Wrist / Sleeve Cuffs", "mount": "MW_99 Wrist-Curved (R=38mm) + hidden elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(76.0, 38.0, radius_mm=38.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P09", "slug": "Thigh_Garter_Teardrop_Clasp", "qty": 1, "plate_group": "gold_trim",
             "zone": "Thigh Garter Center", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_teardrop_brooch(26.0, 42.0, z_top=5.4, crown_wings=False, top_eyelet=True, mount="magnet_stitch")},
            {"id": "P10", "slug": "Vest_Garter_Diamond_Stud", "qty": 8, "plate_group": "gold_trim",
             "zone": "Vest Front & Garter Strap", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(20.0, shape="diamond", z_top=4.6, mount="stitch")},
            {"id": "P11", "slug": "Teardrop_Drop_Earring", "qty": 2, "plate_group": "gold_trim",
             "zone": "Ears", "mount": "Top ear-hook jump lug",
             "builder": lambda: motif_pendant_drop(16.0, 32.0, style="spear", z_top=4.4)},
            {"id": "P12", "slug": "Shoe_Bow_Buckle_Frame", "qty": 2, "plate_group": "gold_trim",
             "zone": "Shoe Bows", "mount": "Open pass-through buckle frame",
             "builder": lambda: motif_belt_buckle_frame(34.0, 24.0, style="rect", z_top=4.8)},
        ],
    },

    # -----------------------------------------------------------------------
    # C004 — ARLECCHINO (The Knave - Fatui)
    # -----------------------------------------------------------------------
    {
        "code": "C004", "slug": "Arlecchino", "name": "Arlecchino (The Knave - Fatui)",
        "palette": ["#3C4048", "#D4B15C"],
        "plate_groups": [
            ("gunmetal", "Gunmetal Silver Brooches, Crosses, Studs & Rings", "#3C4048", 1),
            ("accent", "Gold/Two-Tone Spear Pin & Collar Clips", "#D4B15C", 2),
        ],
        "parts": [
            {"id": "P01", "slug": "Chest_4Blade_Crimson_Cross_Brooch", "qty": 1, "plate_group": "gunmetal",
             "zone": "Upper Chest Center", "mount": "28mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_gothic_cross_brooch(58.0, 72.0, z_top=7.4, mount="brooch_magnet")},
            {"id": "P02", "slug": "Back_Spine_Spiked_Orb_Clasp", "qty": 1, "plate_group": "gunmetal",
             "zone": "Upper Back Spine", "mount": "Ø8x2mm magnet pocket",
             "builder": lambda: motif_starburst_brooch(48.0, n_points=4, z_top=6.4, bottom_spike=True, mount="magnet")},
            {"id": "P03", "slug": "Lapel_EyeGem_Marquise_Clasp", "qty": 2, "plate_group": "gunmetal",
             "zone": "Waistcoat / Lapels", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_teardrop_brooch(30.0, 48.0, z_top=5.8, crown_wings=True, mount="magnet_stitch")},
            {"id": "P04", "slug": "Collar_DoubleDiamond_Spear_Pin", "qty": 1, "plate_group": "accent",
             "zone": "Necktie / Collar", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(24.0, 46.0, with_clip_slot=False)},
            {"id": "P05", "slug": "Hollow_4Pt_Cross_Ear_Stud", "qty": 2, "plate_group": "gunmetal",
             "zone": "Ears", "mount": "Flat back for earring post/clip",
             "builder": lambda: motif_starburst_brooch(28.0, n_points=4, z_top=4.6, bottom_spike=False, hollow_center=True, mount="none")},
            {"id": "P06", "slug": "Collar_Cuff_Diamond_Plate", "qty": 4, "plate_group": "gunmetal",
             "zone": "Collar Tips & Cuffs", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(26.0, shape="diamond", z_top=5.0, mount="stitch")},
            {"id": "P07", "slug": "Glove_Pointed_Armor_Ring", "qty": 6, "curved": True, "plate_group": "gunmetal",
             "zone": "Fingers (6x)", "mount": "Ergonomic Ø18.5mm ring w/ open comfort gap + claw peak",
             "builder": lambda: motif_ring_or_bangle(18.5, height_mm=12.0, wall_mm=2.2, open_gap_mm=3.6, claw_tip=True)},
            {"id": "P08", "slug": "Waist_Chain_Spear_Drop", "qty": 2, "plate_group": "gunmetal",
             "zone": "Waist / Coat Chains", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(22.0, 48.0, style="spear", z_top=5.2)},
            {"id": "P09", "slug": "Coat_Spike_Accent_Stud", "qty": 4, "plate_group": "gunmetal",
             "zone": "Coat Seams & Hem", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(20.0, shape="triangle", z_top=4.8, mount="stitch")},
        ],
    },

    # -----------------------------------------------------------------------
    # C005 — NAVIA (Spina di Rosula - Fontaine)
    # -----------------------------------------------------------------------
    {
        "code": "C005", "slug": "Navia", "name": "Navia (Spina di Rosula - Fontaine)",
        "palette": ["#D8B154", "#3258A8"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Ship Wheels, Curved Cuffs, Thigh Arches & Brooches", "#D8B154", 1),
            ("gold_trim", "Silk Gold Filigree Corner Studs, Choker & Boot Clasps", "#D8B154", 1),
        ],
        "flagged": [
            {"name": "Hat Sculpted Rose Cluster (3x Roses)", "print_qty": 3, "ref_file": "02_DokiSR_Hat_Headpiece_CloseUp.jpg",
             "crop_frac": [0.35, 0.05, 0.85, 0.55],
             "reason": "Multi-petal layered organic botanical roses on tricorn hat side - best sculpted organically or silk-fabricated."},
        ],
        "parts": [
            {"id": "P01", "slug": "Hip_Ship_Wheel_Medallion", "qty": 2, "plate_group": "gold_hero",
             "zone": "Left & Right Hips / Peplum", "mount": "28mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_ship_wheel_medallion(68.0, n_spokes=6, z_top=6.4, mount="brooch_magnet")},
            {"id": "P02", "slug": "Hat_Filigree_Diamond_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Tricorn Hat Side", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_fleur_de_lis_brooch(48.0, 60.0, z_top=6.6, mount="brooch_magnet")},
            {"id": "P03", "slug": "Chest_StarDiamond_Gem_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Center Bodice", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_starburst_brooch(46.0, n_points=4, z_top=6.4, bottom_spike=True, mount="brooch_magnet")},
            {"id": "P04", "slug": "Curved_Engraved_Wrist_Cuff", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Wrists / Forearms", "mount": "MW_99 Wrist-Curved (R=36mm) + hidden elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(74.0, 36.0, radius_mm=36.0, pointed_arch=False, with_strap_bridges=True)},
            {"id": "P05", "slug": "Curved_GothicArch_Thigh_Cuff", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Upper Thighs", "mount": "MW_99 Thigh-Curved (R=72mm) + hidden garter strap bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(114.0, 48.0, radius_mm=72.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P06", "slug": "Skirt_Triangular_Filigree_Stud", "qty": 8, "plate_group": "gold_trim",
             "zone": "Skirt Hem & Bodice Corners", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(26.0, shape="triangle", z_top=4.8, mount="stitch")},
            {"id": "P07", "slug": "Choker_Teardrop_Bib_Charm", "qty": 3, "plate_group": "gold_trim",
             "zone": "Neck Choker Bib", "mount": "Top jump-ring lug",
             "builder": lambda: motif_teardrop_brooch(22.0, 36.0, z_top=5.0, crown_wings=False, top_eyelet=True, mount="none")},
            {"id": "P08", "slug": "Bodice_Square_Beveled_Stud", "qty": 4, "plate_group": "gold_trim",
             "zone": "Bodice Front Trim", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(20.0, shape="square", z_top=4.6, mount="stitch")},
            {"id": "P09", "slug": "Boot_Front_Diamond_Clasp", "qty": 2, "plate_group": "gold_trim",
             "zone": "Boot Fronts", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(28.0, shape="diamond", z_top=5.2, mount="magnet_stitch")},
            {"id": "P10", "slug": "Teardrop_Dangle_Earring", "qty": 2, "plate_group": "gold_trim",
             "zone": "Ears", "mount": "Top ear-hook jump lug",
             "builder": lambda: motif_pendant_drop(14.0, 28.0, style="spear", z_top=4.2)},
        ],
    },

    # -----------------------------------------------------------------------
    # C006 — CLORINDE (Champion Duelist - Fontaine)
    # -----------------------------------------------------------------------
    {
        "code": "C006", "slug": "Clorinde", "name": "Clorinde (Champion Duelist - Fontaine)",
        "palette": ["#D8B154", "#282D3A"],
        "plate_groups": [
            ("gold", "Silk Gold Hat Crest, Capelet Clasp, Buttons & Garter Hardware", "#D8B154", 1),
            ("clips", "Collar Pinch Clips (100% Infill PLA+/PETG)", "#282D3A", 2),
        ],
        "parts": [
            {"id": "P01", "slug": "Hat_Filigree_Crest_Curved", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold",
             "zone": "Tricorn Hat Crown", "mount": "MW_99 Curved (R=86mm) + hidden clip bridges",
             "builder": lambda: motif_curved_crown_tiara(98.0, 38.0, radius_mm=86.0, n_arches=3, spires_with_balls=False, with_rig=True)},
            {"id": "P02", "slug": "Capelet_Fleur_Heart_Clasp", "qty": 1, "plate_group": "gold",
             "zone": "Upper Back Capelet Join", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_fleur_de_lis_brooch(46.0, 56.0, z_top=6.4, mount="brooch_magnet")},
            {"id": "P03a", "slug": "Vest_Collar_Tip_ClipReady", "qty": 2, "plate_group": "gold",
             "zone": "Vest Collar Points", "mount": "Hidden click-in pinch clip tunnel",
             "builder": lambda: motif_collar_tip_spear(28.0, 34.0, with_clip_slot=True)},
            {"id": "P03b", "slug": "Collar_Pinch_Clips_Pair", "qty": 1, "islands": 2, "infill_override": "100%", "plate_group": "clips",
             "zone": "Collar Hardware", "mount": "Print-on-side spring U-clips (0 glue)",
             "builder": _pair_clips},
            {"id": "P04", "slug": "Capelet_Diamond_Pendant_Drop", "qty": 4, "plate_group": "gold",
             "zone": "Chest & Capelet Front", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(22.0, 48.0, style="diamond", z_top=5.2)},
            {"id": "P05", "slug": "Vest_And_Cuff_Round_Button", "qty": 10, "plate_group": "gold",
             "zone": "Vest (4x) & Sleeve Cuffs (6x)", "mount": "Flush Z=0 sew-in stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(18.0, shape="round", z_top=4.6, mount="stitch")},
            {"id": "P06", "slug": "Glove_BackHand_Crest_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold",
             "zone": "White Gloves Back-of-Hand", "mount": "MW_99 Hand-Curved (R=45mm) + slim underside bridge",
             "builder": lambda: motif_curved_cuff_or_pauldron(48.0, 36.0, radius_mm=45.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P07", "slug": "Thigh_Garter_Strap_Buckle", "qty": 2, "plate_group": "gold",
             "zone": "Thigh Garters", "mount": "Open pass-through strap buckle",
             "builder": lambda: motif_belt_buckle_frame(38.0, 26.0, style="rect", z_top=4.8)},
            {"id": "P08", "slug": "Thigh_Garter_Diamond_Stud", "qty": 6, "plate_group": "gold",
             "zone": "Thigh Garter Straps", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="diamond", z_top=4.8, mount="stitch")},
            {"id": "P09", "slug": "BlueGem_Drop_Earring", "qty": 2, "plate_group": "gold",
             "zone": "Ears", "mount": "Top ear-hook jump lug",
             "builder": lambda: motif_pendant_drop(14.0, 34.0, style="spear", z_top=4.4)},
        ],
    },

    # -----------------------------------------------------------------------
    # C007 — NEUVILLETTE (Iudex - Fontaine)
    # -----------------------------------------------------------------------
    {
        "code": "C007", "slug": "Neuvillette", "name": "Neuvillette (Iudex - Fontaine)",
        "palette": ["#D4B464", "#304880"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Cravat Fleur, Wing Arch, Shoe Armor & Lapel Scrolls", "#D4B464", 1),
            ("gold_trim", "Silk Gold Spear Drops, Gaiter Buckles & Earrings", "#D4B464", 1),
        ],
        "flagged": [
            {"name": "Hydro Fin-Ear Head Horns (Pair)", "print_qty": 2, "ref_file": "02_DokiSR_FullSet_FlatLay.jpg",
             "reason": "Organic swept hydro-dragon fin hairpieces best sculpted smoothly in Blender Sculpt."},
        ],
        "parts": [
            {"id": "P01", "slug": "Cravat_Diamond_Fleur_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Throat Cravat Center", "mount": "28mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_fleur_de_lis_brooch(52.0, 66.0, z_top=7.2, mount="brooch_magnet")},
            {"id": "P02", "slug": "Shoulder_WingArch_Clasp_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Shoulder Cape Clasps", "mount": "MW_99 Shoulder-Curved (R=78mm) + hidden strap bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(72.0, 44.0, radius_mm=78.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P03", "slug": "Collar_BlueInlay_Scroll_Pendant", "qty": 2, "plate_group": "gold_hero",
             "zone": "Collar & Shoulders", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_teardrop_brooch(32.0, 58.0, z_top=6.0, crown_wings=True, mount="magnet_stitch")},
            {"id": "P04", "slug": "Coat_Fleur_Lapel_Pin", "qty": 2, "plate_group": "gold_trim",
             "zone": "Coat Lapels", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_fleur_de_lis_brooch(34.0, 44.0, z_top=5.6, mount="magnet_stitch")},
            {"id": "P05", "slug": "Coat_Forked_SpearTip_Drop", "qty": 2, "plate_group": "gold_trim",
             "zone": "Coat Tails / Cords", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(22.0, 46.0, style="spear", z_top=5.0)},
            {"id": "P06", "slug": "Shoe_Toe_Applique_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Dress Shoe Toe Caps", "mount": "MW_99 Shoe-Curved (R=34mm) concave glue back",
             "builder": lambda: motif_shoe_toe_chevron(46.0, 40.0, radius_mm=34.0)},
            {"id": "P07", "slug": "Leg_Gaiter_Strap_Buckle", "qty": 8, "plate_group": "gold_trim",
             "zone": "Tall Leg Gaiters (4/leg)", "mount": "Open pass-through buckle frame",
             "builder": lambda: motif_belt_buckle_frame(30.0, 22.0, style="rect", z_top=4.6)},
            {"id": "P08", "slug": "Iudex_Drop_Earring", "qty": 2, "plate_group": "gold_trim",
             "zone": "Ears", "mount": "Top ear-hook jump lug",
             "builder": lambda: motif_pendant_drop(14.0, 32.0, style="diamond", z_top=4.2)},
        ],
    },

    # -----------------------------------------------------------------------
    # C008 — COLUMBINA (Damselette - Welkin Moon / Fatui)
    # -----------------------------------------------------------------------
    {
        "code": "C008", "slug": "Columbina", "name": "Columbina (Damselette - Welkin Moon / Fatui)",
        "palette": ["#D8C8B4", "#8A68C8"],
        "plate_groups": [
            ("silver_gold", "Champagne Gold / Silver Crescent, Brooches, Clips & Cloak Medallion", "#D8C8B4", 1),
        ],
        "flagged": [
            {"name": "Feathered Headpiece Dove Wings (Pair)", "print_qty": 2, "ref_file": "01_DokiSR_Welkin_Hardware_Highlight.jpg",
             "crop_frac": [0.0, 0.25, 0.35, 0.65],
             "reason": "Delicate layered organic dove-feather wings behind head - best sculpted organically or made with real/foam feathers (center mount medallion P01 is included!)."},
        ],
        "parts": [
            {"id": "P01", "slug": "Headpiece_Wing_Center_Medallion", "qty": 1, "plate_group": "silver_gold",
             "zone": "Back of Head Wing Mount", "mount": "MW_66 rear hair-clip/fork tunnel",
             "builder": lambda: motif_starburst_brooch(46.0, n_points=8, z_top=6.2, bottom_spike=False, mount="hair_clip")},
            {"id": "P02", "slug": "Crescent_Moon_Star_Pendant", "qty": 1, "plate_group": "silver_gold",
             "zone": "Front Bodice / Waist", "mount": "Top jump-ring lug",
             "builder": lambda: motif_crescent_moon_pendant(44.0, z_top=5.6, center_star=True, top_eyelet=True)},
            {"id": "P03", "slug": "Bodice_VioletGem_Scroll_Brooch", "qty": 2, "plate_group": "silver_gold",
             "zone": "Chest & Collar", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_teardrop_brooch(30.0, 44.0, z_top=5.6, crown_wings=True, mount="magnet_stitch")},
            {"id": "P04", "slug": "Curved_Crescent_Hair_Collar_Clip", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "silver_gold",
             "zone": "Head / Collar Trim", "mount": "MW_99 Head-Curved (R=78mm) + hidden hair-clip bridges",
             "builder": lambda: motif_curved_crown_tiara(84.0, 32.0, radius_mm=78.0, n_arches=3, spires_with_balls=True, with_rig=True)},
            {"id": "P05", "slug": "Fatui_Cloak_Filigree_Medallion", "qty": 1, "plate_group": "silver_gold",
             "zone": "Fatui Cloak Chest Chain", "mount": "25mm brooch pin bay + magnet",
             "builder": lambda: motif_ship_wheel_medallion(54.0, n_spokes=6, z_top=5.8, mount="brooch_magnet")},
            {"id": "P06", "slug": "Fatui_Cloak_Crystal_Dagger_Drop", "qty": 1, "plate_group": "silver_gold",
             "zone": "Fatui Cloak Pendant Drop", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(22.0, 56.0, style="spear", z_top=5.6)},
            {"id": "P07", "slug": "Sharp_Faceted_Diamond_Stud", "qty": 7, "plate_group": "silver_gold",
             "zone": "Shoulders & Fatui Cloak Lapels", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="diamond", z_top=4.8, mount="stitch")},
            {"id": "P08", "slug": "Sandal_Shoe_Accent_Clip", "qty": 2, "plate_group": "silver_gold",
             "zone": "Sandals / Shoes", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(20.0, shape="triangle", z_top=4.4, mount="stitch")},
        ],
    },

    # -----------------------------------------------------------------------
    # C009 — RAIDEN SHOGUN (Inazuma)
    # -----------------------------------------------------------------------
    {
        "code": "C009", "slug": "Raiden_Shogun", "name": "Raiden Shogun (Inazuma)",
        "palette": ["#D8B154", "#4D327A"],
        "plate_groups": [
            ("gold", "Silk Gold Back Obi Fan, Hair Fan, Studs & Cord Caps", "#D8B154", 1),
            ("pauldron", "Curved Left Shoulder Pauldron Armor (Purple/Dark Gold)", "#4D327A", 2),
        ],
        "flagged": [
            {"name": "Right-Side Hair Blossom Flower Cluster", "print_qty": 1, "ref_file": "01_DokiSR_FullSet_FlatLay.jpg",
             "reason": "Multi-petal organic purple kimono blossom cluster beside the hair fan (rigid fan base P03 IS included!)."},
        ],
        "parts": [
            {"id": "P01", "slug": "Back_Obi_Metal_Fan_Mitsudomoe", "qty": 1, "plate_group": "gold",
             "zone": "Back Waist / Obi Center", "mount": "28mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_pleated_fan_crest(96.0, 64.0, n_ribs=7, z_top=6.6, bottom_medallion=True, mount="brooch_magnet")},
            {"id": "P02a", "slug": "Left_Shoulder_Pauldron_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "pauldron",
             "zone": "Left Shoulder Armor", "mount": "MW_99 Shoulder-Curved (R=76mm) + twin 20mm webbing bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(126.0, 88.0, radius_mm=76.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P02b", "slug": "Left_Shoulder_Pauldron_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "pauldron",
             "zone": "Left Shoulder (Clean Shell)", "mount": "MW_99 Shoulder-Curved clean shell",
             "builder": lambda: motif_curved_cuff_or_pauldron(126.0, 88.0, radius_mm=76.0, pointed_arch=True, with_strap_bridges=False)},
            {"id": "P03", "slug": "Hair_Fan_Ornament_Base", "qty": 1, "plate_group": "gold",
             "zone": "Right Side of Head", "mount": "MW_66 hidden hair-clip/fork tunnel",
             "builder": lambda: motif_pleated_fan_crest(64.0, 44.0, n_ribs=5, z_top=5.8, bottom_medallion=False, mount="hair_clip")},
            {"id": "P04", "slug": "Front_Waist_Knot_Medallion", "qty": 1, "plate_group": "gold",
             "zone": "Front Waist Braided Knot", "mount": "Ø8x2mm magnet + stitch tunnel",
             "builder": lambda: motif_rosette_flower_clasp(38.0, n_petals=6, z_top=5.8, mount="magnet_stitch")},
            {"id": "P05", "slug": "Sandal_Strap_Pyramid_Stud", "qty": 2, "plate_group": "gold",
             "zone": "Geta Sandal Y-Straps", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="square", z_top=5.4, mount="stitch")},
            {"id": "P06", "slug": "Obi_Cord_Tassel_EndCap", "qty": 6, "plate_group": "gold",
             "zone": "Obi Bow & Sleeve Cords", "mount": "Hollow Ø4.6mm cord bore + knot chamber",
             "builder": lambda: motif_cord_aglet(10.5, 22.0)},
            {"id": "P07", "slug": "Fan_Drop_Earring", "qty": 2, "plate_group": "gold",
             "zone": "Ears", "mount": "Top ear-hook jump lug",
             "builder": lambda: motif_pendant_drop(18.0, 30.0, style="fan", z_top=4.2)},
        ],
    },

    # -----------------------------------------------------------------------
    # C010 — HU TAO (Wangsheng Funeral Parlor - Liyue)
    # -----------------------------------------------------------------------
    {
        "code": "C010", "slug": "Hu_Tao", "name": "Hu Tao (Wangsheng Funeral Parlor - Liyue)",
        "palette": ["#C9A968", "#B82832"],
        "plate_groups": [
            ("gold", "Gold / Bronze Hat Plaques, Brooch, Rosettes, Rings & Frames", "#C9A968", 1),
            ("crimson", "Crimson Ankle Plum Badges & Wrist Bead Accent", "#B82832", 2),
        ],
        "flagged": [
            {"name": "Hat Side Plum Blossom Branch Twig", "print_qty": 1, "ref_file": "04_DokiSR_Hat_Rings_FullView.jpg",
             "crop_frac": [0.22, 0.0, 0.78, 0.42],
             "reason": "Organic multi-branched plum blossom twig with clustered 3D buds and petals on hat side."},
        ],
        "parts": [
            {"id": "P01", "slug": "Hat_Front_Emblem_Plaque", "qty": 1, "plate_group": "gold",
             "zone": "Front Crown of Hat", "mount": "25mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_fleur_de_lis_brooch(46.0, 56.0, z_top=5.8, mount="brooch_magnet")},
            {"id": "P02", "slug": "Hat_Back_Star_Ribbon_Clip", "qty": 1, "plate_group": "gold",
             "zone": "Back of Hat Band", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_starburst_brooch(38.0, n_points=6, z_top=5.4, bottom_spike=False, mount="magnet_stitch")},
            {"id": "P03", "slug": "Chest_4Point_Leaf_Cross_Brooch", "qty": 1, "plate_group": "gold",
             "zone": "Upper Chest", "mount": "25mm brooch pin bay + magnet",
             "builder": lambda: motif_gothic_cross_brooch(44.0, 54.0, z_top=6.0, mount="brooch_magnet")},
            {"id": "P04", "slug": "Waist_SixPetal_Flower_Clasp", "qty": 3, "plate_group": "gold",
             "zone": "Front Waist & Side Hip Anchors", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_rosette_flower_clasp(38.0, n_petals=6, z_top=5.8, mount="magnet_stitch")},
            {"id": "P05", "slug": "Signature_Finger_Band_Ring", "qty": 5, "curved": True, "plate_group": "gold",
             "zone": "Both Hands (5x iconic rings)", "mount": "Ø18.5mm ergonomic band w/ 3.5mm comfort gap",
             "builder": lambda: motif_ring_or_bangle(18.5, height_mm=8.5, wall_mm=2.0, open_gap_mm=3.5, claw_tip=False)},
            {"id": "P06", "slug": "CoatTail_Square_Corner_Frame", "qty": 2, "plate_group": "gold",
             "zone": "Lower Coat Tails", "mount": "Open beveled square frame",
             "builder": lambda: motif_belt_buckle_frame(34.0, 34.0, style="rect", z_top=4.6)},
            {"id": "P07", "slug": "Shorts_Pocket_Dome_Stud", "qty": 4, "plate_group": "gold",
             "zone": "Shorts Pockets", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(18.0, shape="round", z_top=4.4, mount="stitch")},
            {"id": "P08", "slug": "Sock_Ankle_Plum_Medallion", "qty": 2, "plate_group": "crimson",
             "zone": "Outer Ankles Over Socks", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_rosette_flower_clasp(32.0, n_petals=5, z_top=5.2, mount="magnet_stitch")},
        ],
    },

    # -----------------------------------------------------------------------
    # C011 — ZHONGLI (Liyue)
    # -----------------------------------------------------------------------
    {
        "code": "C011", "slug": "Zhongli", "name": "Zhongli (Liyue)",
        "palette": ["#D8B154", "#362B22"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Clasps, Infinity Belt Links, Ring Brooch & Tie Pin", "#D8B154", 1),
            ("gold_trim", "Silk Gold Chevron Tips, Diamond Studs, Earrings & Thumb Ring", "#D8B154", 1),
        ],
        "parts": [
            {"id": "P01", "slug": "Chest_Shoulder_Star_Bar_Clasp", "qty": 4, "plate_group": "gold_hero",
             "zone": "Chest (3x) & Shoulder (1x)", "mount": "Ø6x2mm magnet + flush stitch tunnel",
             "builder": lambda: motif_belt_buckle_frame(54.0, 22.0, style="infinity_x", z_top=5.2)},
            {"id": "P02", "slug": "Collar_Amber_Lozenge_Tie_Pin", "qty": 1, "plate_group": "gold_hero",
             "zone": "Collar / Necktie", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_collar_tip_spear(24.0, 44.0, with_clip_slot=False)},
            {"id": "P03", "slug": "Waist_Belt_Infinity_Diamond_Link", "qty": 4, "plate_group": "gold_hero",
             "zone": "Front Waist Belt", "mount": "Open double-diamond belt link",
             "builder": lambda: motif_belt_buckle_frame(58.0, 28.0, style="infinity_x", z_top=5.4)},
            {"id": "P04", "slug": "Belt_Hanging_Chevron_Tip", "qty": 5, "plate_group": "gold_trim",
             "zone": "Hanging Waist Straps", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(24.0, shape="triangle", z_top=4.6, mount="stitch")},
            {"id": "P05", "slug": "Coat_Square_Diamond_Stud", "qty": 4, "plate_group": "gold_trim",
             "zone": "Chest / Back / Coat", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="square", z_top=4.8, mount="stitch")},
            {"id": "P06", "slug": "Coat_Lozenge_Gem_Brooch", "qty": 3, "plate_group": "gold_trim",
             "zone": "Coat Front / Lapel", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(28.0, shape="diamond", z_top=5.4, mount="magnet_stitch")},
            {"id": "P07", "slug": "Back_SplitCircle_Filigree_Ring", "qty": 1, "plate_group": "gold_hero",
             "zone": "Back Coat / Hip", "mount": "25mm brooch pin bay + magnet",
             "builder": lambda: motif_ship_wheel_medallion(54.0, n_spokes=4, z_top=5.8, mount="brooch_magnet")},
            {"id": "P08", "slug": "Hip_Chain_Geo_Square_Pendant", "qty": 1, "plate_group": "gold_hero",
             "zone": "Hip Chain Drop", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(26.0, 44.0, style="diamond", z_top=5.4)},
            {"id": "P09", "slug": "CoatTail_Diamond_Grommet_Frame", "qty": 2, "plate_group": "gold_trim",
             "zone": "Lower Coat Tails", "mount": "Open beveled diamond frame",
             "builder": lambda: motif_belt_buckle_frame(36.0, 28.0, style="diamond", z_top=4.8)},
            {"id": "P10", "slug": "Tassel_Drop_Earring_And_Cap", "qty": 2, "plate_group": "gold_trim",
             "zone": "Ears", "mount": "Top ear-hook lug + cord bore",
             "builder": lambda: motif_cord_aglet(10.0, 26.0)},
            {"id": "P11", "slug": "Thumb_Armor_Ring", "qty": 1, "curved": True, "plate_group": "gold_trim",
             "zone": "Thumb", "mount": "Ø21.0mm ergonomic thumb band w/ open gap",
             "builder": lambda: motif_ring_or_bangle(21.0, height_mm=10.0, wall_mm=2.2, open_gap_mm=3.5, claw_tip=False)},
        ],
    },

    # -----------------------------------------------------------------------
    # C012 — KAMISATO AYAKA (Inazuma)
    # -----------------------------------------------------------------------
    {
        "code": "C012", "slug": "Kamisato_Ayaka", "name": "Kamisato Ayaka (Inazuma)",
        "palette": ["#242A38", "#D8B464"],
        "plate_groups": [
            ("armor", "Curved Kabuto Headpiece, Hip Tassets & Shin Greaves (Dark Navy/White)", "#242A38", 1),
            ("gold", "Silk Gold Folding Fan, Collar Buttons, Sakura Choker & Cord Tips", "#D8B464", 2),
        ],
        "parts": [
            {"id": "P01a", "slug": "Kabuto_Headwear_Crest_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "armor",
             "zone": "Back/Top of Ponytail Crown", "mount": "MW_99 Head-Curved (R=82mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(148.0, 54.0, radius_mm=82.0, n_arches=3, spires_with_balls=False, with_rig=True)},
            {"id": "P01b", "slug": "Kabuto_Headwear_Crest_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "armor",
             "zone": "Ponytail Crown (Clean)", "mount": "MW_99 Head-Curved clean shell",
             "builder": lambda: motif_curved_crown_tiara(148.0, 54.0, radius_mm=82.0, n_arches=3, spires_with_balls=False, with_rig=False)},
            {"id": "P02", "slug": "Hip_Tasset_Armor_Panel_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "armor",
             "zone": "Left & Right Hips (Kusazuri)", "mount": "MW_99 Hip-Curved (R=116mm) + twin 20mm lacing bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(118.0, 112.0, radius_mm=116.0, pointed_arch=False, with_strap_bridges=True)},
            {"id": "P03", "slug": "Shin_Greave_Plate_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "armor",
             "zone": "Front Shins", "mount": "MW_99 Shin-Curved (R=56mm) + twin 20mm elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(82.0, 118.0, radius_mm=56.0, pointed_arch=True, with_strap_bridges=True)},
            {"id": "P04", "slug": "Kamisato_Folding_Fan_Prop", "qty": 1, "plate_group": "gold",
             "zone": "Hand / Hip Fan", "mount": "Rigid sculpted pleated fan (0 supports)",
             "builder": lambda: motif_pleated_fan_crest(120.0, 76.0, n_ribs=9, z_top=5.6, bottom_medallion=True, mount="none")},
            {"id": "P05", "slug": "Collar_Kamon_Crest_Button", "qty": 2, "plate_group": "gold",
             "zone": "Front Lapel Points", "mount": "Flush Z=0 stitch tunnel",
             "builder": lambda: motif_faceted_stud_or_button(22.0, shape="round", z_top=4.8, mount="stitch")},
            {"id": "P06", "slug": "Choker_Sakura_Cutout_Charm", "qty": 1, "plate_group": "gold",
             "zone": "Neck Choker Center", "mount": "Ø6x2mm magnet + stitch tunnel",
             "builder": lambda: motif_rosette_flower_clasp(32.0, n_petals=5, z_top=5.2, mount="magnet_stitch")},
            {"id": "P07", "slug": "Ponytail_Waist_Cord_Tassel_Cap", "qty": 4, "plate_group": "gold",
             "zone": "Ponytail & Waist Cords", "mount": "Hollow Ø4.6mm cord bore",
             "builder": lambda: motif_cord_aglet(10.0, 22.0)},
        ],
    },

    # -----------------------------------------------------------------------
    # C013 — YAE MIKO (Grand Narukami Shrine - Inazuma)
    # -----------------------------------------------------------------------
    {
        "code": "C013", "slug": "Yae_Miko", "name": "Yae Miko (Grand Narukami Shrine - Inazuma)",
        "palette": ["#D8B154", "#9660D0"],
        "plate_groups": [
            ("gold_hero", "Silk Gold Arched Shrine Crown, Ponytail Ring, Arm Cuffs & Chest Brooch", "#D8B154", 1),
            ("gold_trim", "Silk Gold Fox-Ear Fan Drops, Obi Knot & Skirt Rings", "#D8B154", 1),
        ],
        "parts": [
            {"id": "P01a", "slug": "Shrine_Arched_Hair_Crown_Curved_Rigged", "qty": 1, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Top/Back Crown of Head", "mount": "MW_99 Head-Curved (R=82mm) + 3 hidden MW_66 clip bridges",
             "builder": lambda: motif_curved_crown_tiara(158.0, 56.0, radius_mm=82.0, n_arches=5, spires_with_balls=True, with_rig=True)},
            {"id": "P01b", "slug": "Shrine_Arched_Hair_Crown_Curved_Clean", "qty": 1, "curved": True, "optional_clean": True, "plate_group": "gold_hero",
             "zone": "Crown (Clean Shell)", "mount": "MW_99 Head-Curved clean shell",
             "builder": lambda: motif_curved_crown_tiara(158.0, 56.0, radius_mm=82.0, n_arches=5, spires_with_balls=True, with_rig=False)},
            {"id": "P02", "slug": "Chest_Sakura_Fan_Medallion_Brooch", "qty": 1, "plate_group": "gold_hero",
             "zone": "Center Chest", "mount": "28mm brooch pin bay + Ø8x2mm magnet",
             "builder": lambda: motif_pleated_fan_crest(72.0, 58.0, n_ribs=5, z_top=6.4, bottom_medallion=True, mount="brooch_magnet")},
            {"id": "P03", "slug": "FoxEar_Fan_Drop_Ornament", "qty": 2, "plate_group": "gold_trim",
             "zone": "Left & Right Fox-Ear Pendants", "mount": "Top jump-ring lug",
             "builder": lambda: motif_pendant_drop(28.0, 42.0, style="fan", z_top=5.4)},
            {"id": "P04", "slug": "Ponytail_Split_Hair_Cuff", "qty": 1, "curved": True, "plate_group": "gold_hero",
             "zone": "Low Ponytail Band", "mount": "Ø36mm ergonomic split cuff w/ open back gap",
             "builder": lambda: motif_ring_or_bangle(36.0, height_mm=22.0, wall_mm=3.2, open_gap_mm=10.0, claw_tip=False)},
            {"id": "P05", "slug": "UpperArm_Sleeve_Cuff_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold_hero",
             "zone": "Upper Arms / Sleeve Cuffs", "mount": "MW_99 Arm-Curved (R=48mm) + hidden elastic bridges",
             "builder": lambda: motif_curved_cuff_or_pauldron(86.0, 32.0, radius_mm=48.0, pointed_arch=False, with_strap_bridges=True)},
            {"id": "P06", "slug": "Back_Obi_Gold_Knot_Clasp", "qty": 1, "plate_group": "gold_trim",
             "zone": "Back Obi Knot", "mount": "25mm brooch pin bay + magnet",
             "builder": lambda: motif_rosette_flower_clasp(48.0, n_petals=5, z_top=6.0, mount="brooch_magnet")},
            {"id": "P07", "slug": "Skirt_Side_Grommet_Ring", "qty": 2, "plate_group": "gold_trim",
             "zone": "Skirt Side Hems", "mount": "Open circular grommet frame",
             "builder": lambda: motif_belt_buckle_frame(34.0, 34.0, style="hex", z_top=4.8)},
        ],
    },

    # -----------------------------------------------------------------------
    # C014 — NINGGUANG (Hairpin & Shoe Hardware Pack - Liyue)
    # -----------------------------------------------------------------------
    {
        "code": "C014", "slug": "Ningguang", "name": "Ningguang (Hairpin & Shoe Hardware Pack - Liyue)",
        "palette": ["#5E3D28", "#D8B154"],
        "plate_groups": [
            ("wood", "Dark Ebony Cloud-Head Hairpin Sticks (0 Supports)", "#5E3D28", 1),
            ("gold", "Silk Gold Forehead S-Hook & Curved Shoe Toe Chevrons", "#D8B154", 2),
        ],
        "parts": [
            {"id": "P01", "slug": "Long_CloudHead_Hairpin_Stick", "qty": 1, "plate_group": "wood",
             "zone": "Hair Bun (Long Stick)", "mount": "Dead-flat Z=0 rigid hairpin stick (0 supports)",
             "builder": lambda: motif_hairpin_stick(178.0, finial_style="cloud", finial_w=28.0)},
            {"id": "P02", "slug": "Short_CloudHead_Tassel_Hairpin", "qty": 1, "plate_group": "wood",
             "zone": "Hair Bun (Short Tassel Stick)", "mount": "Dead-flat Z=0 hairpin w/ dual tassel eyelet",
             "builder": lambda: motif_hairpin_stick(126.0, finial_style="cloud", finial_w=26.0)},
            {"id": "P03", "slug": "Forehead_SHook_Ornament", "qty": 1, "curved": True, "plate_group": "gold",
             "zone": "Center Forehead Hair Part", "mount": "Top hair-clip eyelet + lower tassel bail",
             "builder": lambda: motif_crescent_moon_pendant(34.0, z_top=5.0, center_star=False, top_eyelet=True)},
            {"id": "P04", "slug": "Shoe_Toe_Gold_Chevron_Curved", "qty": 2, "curved": True, "needs_supports": True, "plate_group": "gold",
             "zone": "Pump Toe Boxes (L & R)", "mount": "MW_99 Shoe-Curved (R=32mm) concave glue back",
             "builder": lambda: motif_shoe_toe_chevron(44.0, 38.0, radius_mm=32.0)},
        ],
    },
]


def main():
    only = set(sys.argv[1:])
    for sp in SPECS:
        if only and sp["code"] not in only:
            continue
        run_character_build(sp, render_blender=True)
    print("\nWAVE-1 RUN COMPLETE!")


if __name__ == "__main__":
    main()
