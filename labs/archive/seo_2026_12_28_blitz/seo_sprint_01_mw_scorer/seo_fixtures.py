"""
Adversarial + gold fixtures for the MakerWorld SEO engine benchmark.

Gold fixtures use the LIVE MakerWorld titles (from `live_makerworld_links.json`)
plus canonical post-trim upload tags/descriptions (MakerWorld enforces the
10-tag cap at upload, so listing-file tag lists >10 are pre-upload drafts).
"""

from __future__ import annotations

from typing import Any, Dict, List

GRIMDAD_URL = "https://makerworld.com/en/collections/45271324-grimdad-tabletop"
GRIMDAD_BOILER = (
    "GrimDad is the tabletop line from CosplayDad3D: grimdark terrain, bases and scatter for 28-32mm "
    "wargaming, printed and photographed for real before it goes up. "
)

GOOD10_COSPLAY = [
    "cosplay bracer", "cosplay armor", "fantasy cosplay", "larp armor", "forearm armor",
    "no supports", "costume", "renaissance faire", "elven armor", "norse cosplay",
]
GOOD10_GRIM = [
    "tabletop terrain", "scatter terrain", "wargaming terrain", "industrial terrain", "28mm terrain",
    "miniature scenery", "support free", "grimdark terrain", "scifi terrain", "grimdad",
]
GOOD_DESC = (
    "A print-in-place fidget spinner with 12 captive fins that pass through a star ring. "
    "No supports, one plate, about 2 hours on an A1 Mini."
)
GRIM_DESC = GRIMDAD_BOILER + "10 support-free pieces on one plate. Collection: " + GRIMDAD_URL

# ---------------------------------------------------------------------------
# GOLD winners (must produce 0 plugin FAILs and a high score)
# ---------------------------------------------------------------------------

GOLD: List[Dict[str, Any]] = [
    {
        "id": "SCAD_01",
        "package_name": "01_Hype_Chains_And_Warriors_Vault",
        "title": "Custom Word Hype Chain & Award Medallion Maker",
        "tags": ["hype chain", "award medallion", "medal", "customizable", "openscad", "name keychain",
                 "team gift", "sports award", "trophy", "custom chain"],
        "description": "Custom word hype chain and award medallion maker: click Customize, type your team name, "
                       "and print chunky chain links with a medallion. Zero supports, 0.16-0.20 mm layers, fits the A1 Mini.",
        "has_a1_mini_profile": True,
    },
    {
        "id": "MW_31",
        "package_name": "MW_31_Octagonal_European_4in1_Chainmail_Full_Plate",
        "title": "Print-in-Place European 4-in-1 Chainmail Sheet",
        "tags": ["chainmail", "maille", "cosplay armor", "print in place", "a1 mini", "medieval armor",
                 "knight costume", "flexible fabric", "larp", "renaissance faire"],
        "description": "Print-in-place European 4-in-1 chainmail sheet that comes off the plate as flexible fabric. "
                       "Full 256 mm plate plus an A1 Mini 180 mm plate, zero supports.",
        "has_a1_mini_profile": True,
    },
    {
        "id": "MW_64",
        "package_name": "MW_64_Dragon_Shield_Door_Knocker",
        "title": "Articulated Dragon Shield Door Knocker (2 Sizes)",
        "tags": ["door knocker", "dragon", "shield", "front door decor", "no supports", "articulated",
                 "gothic decor", "fantasy home decor", "housewarming gift", "medieval"],
        "description": "Articulated dragon shield door knocker in 2 sizes. The knocker ring swings on a printed hinge, "
                       "no supports, and the small size fits the A1 Mini.",
        "has_a1_mini_profile": True,
    },
    {
        "id": "MW_304B",
        "package_name": "MW_304B_Jester_Mask_Only",
        "title": "Jester Mask - The Freak Circus Cosplay",
        "tags": ["jester mask", "cosplay mask", "the freak circus", "jester cosplay", "clown mask",
                 "halloween mask", "costume", "a1 mini", "no supports", "masquerade"],
        "description": "Jester mask from The Freak Circus, sized for adult faces with strap slots. Prints in 2 parts "
                       "with no supports on an A1 Mini plate.",
        "has_a1_mini_profile": True,
    },
    {
        "id": "MW_502",
        "package_name": "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack",
        "title": "Pipes & Drums Scatter Pack 28mm | GrimDad",
        "tags": list(GOOD10_GRIM),
        "description": GRIMDAD_BOILER + "Industrial pipes and drums scatter pack: 10 support-free pieces on 1 plate "
                       "(~106 g PLA, 7h 39m) plus a 12-plate A1 Mini picker. GrimDad Tabletop collection: " + GRIMDAD_URL,
        "has_a1_mini_profile": True,
    },
    {
        "id": "MW_48AL",
        "package_name": "MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer",
        "title": "World Tree Yggdrasil & Runes Cosplay Bracer",
        "tags": ["cosplay bracer", "yggdrasil", "world tree", "norse cosplay", "viking costume", "elven armor",
                 "larp armor", "forearm armor", "renaissance faire", "fantasy cosplay"],
        "description": "World Tree Yggdrasil cosplay bracer with carved runes, 1 inch strap slots and a 0.12 mm "
                       "detail profile. Matching World Tree pauldron is live too.",
        "has_a1_mini_profile": False,  # honest: 215 mm tall, does not fit A1 Mini -> WARN only
    },
    {
        "id": "MW_61",
        "package_name": "MW_61_World_Tree_Pauldron",
        "title": "World Tree Yggdrasil Cosplay Shoulder Pauldron",
        "tags": ["pauldron", "shoulder armor", "cosplay armor", "yggdrasil", "world tree", "norse cosplay",
                 "viking costume", "larp armor", "renaissance faire", "no supports"],
        "description": "World Tree Yggdrasil cosplay shoulder pauldron with strap bridges hidden underneath. "
                       "0.12 mm detail profile on one 256 mm plate.",
        "has_a1_mini_profile": None,
    },
]

# ---------------------------------------------------------------------------
# ADVERSARIAL fixtures (each lists the rule_ids that MUST be detected)
# ---------------------------------------------------------------------------


def _adv(fid: str, expect: List[str], title: str, tags=None, description=None, *, grim=False,
         a1=True, pkg="", ip_safe=None, expect_fail: bool = False) -> Dict[str, Any]:
    return {
        "id": fid, "expect": expect, "title": title,
        "tags": list(GOOD10_GRIM if grim else GOOD10_COSPLAY) if tags is None else tags,
        "description": (GRIM_DESC if grim else GOOD_DESC) if description is None else description,
        "is_grimdad": grim, "has_a1_mini_profile": a1, "package_name": pkg, "is_ip_safe_line": ip_safe,
        "expect_fail": expect_fail,
    }


ADVERSARIAL: List[Dict[str, Any]] = [
    _adv("ADV_01_title_len", ["seo_title_length"],
         "Elven Openwork Gem Filigree Cosplay Bracer With LED Channels And Strap Slots", expect_fail=True),
    _adv("ADV_02_helixlock_lead", ["seo_title_codename_lead", "seo_title_no_front_noun"],
         "HelixLock 12-Fin Star Passthrough Fidget Spinner"),
    _adv("ADV_03_flexiwave_lead", ["seo_title_codename_lead"], "FlexiWave Squishy Accordion Torus Fidget (No TPU)"),
    _adv("ADV_04_chronovortex", ["seo_title_codename_lead"], "ChronoVortex Sand Timer Hourglass Desk Toy"),
    _adv("ADV_05_citadel_vault", ["seo_title_codename_lead"], "Citadel-Vault Gothic Ruin 28mm | GrimDad", grim=True,
         pkg="MW_505_Citadel_Vault"),
    _adv("ADV_06_topological", ["seo_title_academic_lead"], "Topological Truss Clamp Headphone Dock"),
    _adv("ADV_07_hyperboloid", ["seo_title_academic_lead"], "Hyperboloid Twisted Lamp Shade"),
    _adv("ADV_08_no_noun", ["seo_title_no_front_noun"], "Majestic Ethereal Swirling Elegance Piece Vol 2"),
    _adv("ADV_09_grim_brand_first", ["seo_grimdad_brand_last"], "GrimDad Gothic Ruin Scatter 28mm", grim=True,
         pkg="MW_503_Gothic_Ruin"),
    _adv("ADV_10_by_grimdad", ["seo_grimdad_by_brand"], "Gothic Ruin Scatter Pack 28mm by GrimDad", grim=True,
         pkg="MW_503_Gothic_Ruin"),
    _adv("ADV_11_grim_no_scale", ["seo_grimdad_scale"], "Gothic Ruin Scatter Pack | GrimDad", grim=True,
         pkg="MW_503_Gothic_Ruin"),
    _adv("ADV_12_grim_ip_title", ["seo_ip_banned"], "Warhammer 40k Ruins 28mm | GrimDad", grim=True,
         pkg="MW_504_Ruins", expect_fail=True),
    _adv("ADV_13_grim_space_marine", ["seo_ip_banned"], "Space Marine Barricade 28mm | GrimDad", grim=True,
         pkg="MW_506_Barricade", expect_fail=True),
    _adv("ADV_14_grim_ip_tag", ["seo_tags_ip"], "Gothic Ruin Scatter Pack 28mm | GrimDad",
         tags=GOOD10_GRIM[:8] + ["warhammer terrain", "grimdad"], grim=True, pkg="MW_503_Gothic_Ruin", expect_fail=True),
    _adv("ADV_15_nora_desc", ["seo_nora_leak"], "Kraken Octopus Tentacle Cosplay Bracer",
         description="Kraken cosplay bracer. Also see my VelvetCaliper accessories on Cults3D!", expect_fail=True),
    _adv("ADV_16_nora_tag", ["seo_nora_leak"], "Kraken Octopus Tentacle Cosplay Bracer",
         tags=GOOD10_COSPLAY[:9] + ["velvetcaliper"], expect_fail=True),
    _adv("ADV_17_12_tags", ["seo_tags_count"], "Kraken Octopus Tentacle Cosplay Bracer",
         tags=GOOD10_COSPLAY + ["kraken", "octopus"], expect_fail=True),
    _adv("ADV_18_7_tags", ["seo_tags_count"], "Kraken Octopus Tentacle Cosplay Bracer", tags=GOOD10_COSPLAY[:7],
         expect_fail=True),
    _adv("ADV_19_9_tags", ["seo_tags_unused_slots"], "Kraken Octopus Tentacle Cosplay Bracer", tags=GOOD10_COSPLAY[:9]),
    _adv("ADV_20_waste", ["seo_tags_waste"], "Kraken Octopus Tentacle Cosplay Bracer",
         tags=["cosplay bracer", "cosplay armor", "3d print", "pla", "stl", "bambu", "no supports", "costume",
               "kraken", "octopus"]),
    _adv("ADV_21_swap_dup", ["seo_tags_near_duplicate"], "Kraken Octopus Tentacle Cosplay Bracer",
         tags=["cosplay bracer", "bracer cosplay"] + GOOD10_COSPLAY[1:9]),
    _adv("ADV_22_fidget_stem", ["seo_tags_near_duplicate"], "Star Passthrough Fidget Spinner - Print-in-Place",
         tags=["fidget", "fidget toy", "fidget spinner", "desk toy", "print in place", "stress relief", "kinetic toy",
               "desk gift", "star spinner", "spinning top"]),
    _adv("ADV_23_mask_weakmod", ["seo_tags_near_duplicate"], "Jester Mask - Circus Cosplay",
         tags=["wearable mask", "theatrical mask", "cosplay", "jester cosplay", "costume", "no supports",
               "halloween costume", "circus", "clown", "masquerade ball"]),
    _adv("ADV_24_grim_missing_tag", ["seo_tags_grimdad_missing"], "Gothic Ruin Scatter Pack 28mm | GrimDad",
         tags=GOOD10_GRIM[:9] + ["32mm terrain"], grim=None, pkg="MW_503_Gothic_Ruin", expect_fail=True),
    _adv("ADV_25_no_feature_tag", ["seo_tags_slot_feature"], "Kraken Octopus Tentacle Cosplay Bracer",
         tags=["cosplay bracer", "cosplay armor", "fantasy cosplay", "larp armor", "forearm armor", "costume",
               "renaissance faire", "kraken", "octopus", "tentacle"]),
    _adv("ADV_26_no_buyer_tag", ["seo_tags_slot_buyer"], "Kraken Octopus Tentacle Cosplay Bracer",
         tags=["cosplay bracer", "cosplay armor", "fantasy cosplay", "forearm armor", "no supports", "kraken",
               "octopus", "tentacle", "sea monster", "elven armor"]),
    _adv("ADV_27_no_a1mini", ["seo_profile_a1_mini"], "Kraken Octopus Tentacle Cosplay Bracer", a1=False),
    _adv("ADV_28_desc_hook", ["seo_desc_hook"], "Kraken Octopus Tentacle Cosplay Bracer",
         description="Welcome to my page! I have been working on this for a long time and I really hope you enjoy "
                     "it as much as I enjoyed making it. Thanks for looking and please leave a like."),
    _adv("ADV_29_grim_no_collection", ["seo_collection_link"], "Gothic Ruin Scatter Pack 28mm | GrimDad",
         description=GRIMDAD_BOILER + "10 support-free gothic ruin pieces.", grim=True, pkg="MW_503_Gothic_Ruin"),
    _adv("ADV_30_internal_code", ["seo_title_internal_code"], "EmberCore Mage Filigree Bracer (`MW_01`)"),
    _adv("ADV_31_turboshift", ["seo_title_codename_lead"], "TurboShift Gear Fidget Clicker"),
    _adv("ADV_32_unknown_camel", ["seo_title_codename_lead"], "GyroNexus Fidget Spinner Ring"),
    _adv("ADV_33_multi_brand", ["seo_tags_brand_multi"], "Gothic Ruin Scatter Pack 28mm | GrimDad",
         tags=GOOD10_GRIM[:7] + ["embercore", "cosplaydad3d", "grimdad"], grim=True, pkg="MW_503_Gothic_Ruin"),
    _adv("ADV_34_external_link", ["seo_collection_external"], "Kraken Octopus Tentacle Cosplay Bracer",
         description=GOOD_DESC + " Also on printables.com and thingiverse."),
    _adv("ADV_35_shouting", ["seo_title_shouting"], "EPIC DRAGON MASK FOR COSPLAY!!!"),
    _adv("ADV_36_supine", ["seo_title_academic_lead"], "Supine Baby Book Dragon - 4-Paw Book Holder Stand"),
    _adv("ADV_37_compound", ["seo_tags_unspaced_compound"], "Print-in-Place European 4-in-1 Chainmail Sheet",
         tags=["chainmail", "maille", "cosplay armor", "printinplace", "a1mini", "medieval armor", "knight costume",
               "flexible fabric", "larp", "renaissance faire"]),
    _adv("ADV_38_personal_name", ["seo_desc_personal_name"], "Kraken Octopus Tentacle Cosplay Bracer",
         description=GOOD_DESC + " Designed by Kevin for his daughter."),
    _adv("ADV_39_epicyclic", ["seo_title_academic_lead"], "Epicyclic Gear Lotus Lamp"),
]

# ---------------------------------------------------------------------------
# Programmatic adversarial expansion (every spec codename / academic word / IP token)
# ---------------------------------------------------------------------------

SPEC_CODENAMES = [
    "HelixLock", "FlexiWave", "HexaLotus", "VaultLock", "BaffleCore", "ShearLock", "HeliFlora", "CanForge",
    "FoldForge", "RatchetLock", "TwistCam", "CenterLock", "ColletLock", "DetentLock", "CanoeLock", "ChronoVortex",
    "TurboShift", "VortexFlip", "PolyOrbit", "TriFractal", "StarVortex", "MorphRing", "Citadel-Vault",
]
UNSEEN_CAMEL = ["QuantaGrip", "ZenoTwist", "OmniFold", "NovaClasp", "AeroSpire", "KryoLatch"]
SPEC_ACADEMIC = ["Supine", "Topological", "Hyperboloid", "Phyllotaxis", "Quadrature", "Epicyclic", "Bi-Radial", "Anisotropic"]
_NOUN_TAILS = ["Fidget Spinner Toy", "Desk Lamp Shade", "Puzzle Box", "Cosplay Bracer", "Planter Pot", "Keychain Clip"]
GRIM_IP_TITLES = ["Tyranid Hive Spire 28mm | GrimDad", "Necron Tomb Pylon 32mm | GrimDad",
                  "Age of Sigmar Ruins 28mm | GrimDad", "D&D Dungeon Tiles 28mm | GrimDad",
                  "Imperium Shrine Ruin 28mm | GrimDad", "Kill Team Barricades 28mm | GrimDad"]
SPEC_HOOK_TITLES = {
    "No-AMS": "Dragon Egg Box No-AMS Single Color",
    "Print-in-Place": "Print-in-Place Dragon Fidget",
    "No Supports": "Dragon Planter - No Supports",
    "A1 Mini": "Dragon Planter for A1 Mini",
    "MH001": "MH001 Dragon Lamp Shade",
    "Clock Kit 011": "Dragon Wall Clock Kit 011 Face",
    "CyberBrick": "CyberBrick Dragon Robot Shell",
    "Ready Plates": "Miniature Bases Ready Plates 25mm | GrimDad",
    "Fit-Ring": "Cosplay Bracer with Fit-Ring",
    "P2S": "Dragon Lamp Shade P2S Profile",
    "H2S": "Dragon Lamp Shade H2S Profile",
}


def generated_adversarial() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for i, cn in enumerate(SPEC_CODENAMES):
        out.append(_adv(f"GEN_codename_{cn}", ["seo_title_codename_lead"], f"{cn} {_NOUN_TAILS[i % len(_NOUN_TAILS)]}"))
    for i, cn in enumerate(UNSEEN_CAMEL):
        out.append(_adv(f"GEN_camel_{cn}", ["seo_title_codename_lead"], f"{cn} {_NOUN_TAILS[i % len(_NOUN_TAILS)]}"))
    out.append(_adv("GEN_codename_lowercase", ["seo_title_codename_lead"], "helixlock fidget spinner toy"))
    out.append(_adv("GEN_codename_second_word", ["seo_title_codename_lead"], "Mini HexaLotus Spiral Cone Fidget"))
    for i, w in enumerate(SPEC_ACADEMIC):
        out.append(_adv(f"GEN_academic_{w}", ["seo_title_academic_lead"], f"{w} {_NOUN_TAILS[(i + 1) % len(_NOUN_TAILS)]}"))
    for i, t in enumerate(GRIM_IP_TITLES):
        out.append(_adv(f"GEN_grim_ip_{i}", ["seo_ip_banned"], t, grim=True, pkg=f"MW_51{i}_Gen", expect_fail=True))
    for name, t in SPEC_HOOK_TITLES.items():
        grim = "GrimDad" in t
        out.append(_adv(f"GEN_hook_{name}", ["seo_title_hook"], t, grim=grim, pkg="MW_520_Gen" if grim else ""))
    base9 = GOOD10_COSPLAY[:9]
    out += [
        _adv("GEN_plural_dup", ["seo_tags_near_duplicate"], "Star Passthrough Fidget Spinner",
             tags=["fidget spinner", "fidget spinners", "desk toy", "print in place", "stress relief", "kinetic toy",
                   "desk gift", "star", "spinning top", "edc"]),
        _adv("GEN_subset_dup", ["seo_tags_near_duplicate"], "Baby Dragon Figurine Shelf Sitter",
             tags=["dragon", "dragon figurine", "shelf sitter", "bookshelf decor", "no supports", "book nook",
                   "fantasy decor", "book lover gift", "cute animal", "desk buddy"]),
        _adv("GEN_waste_makerworld", ["seo_tags_waste"], "Kraken Octopus Tentacle Cosplay Bracer", tags=base9 + ["makerworld"]),
        _adv("GEN_waste_3dprinting", ["seo_tags_waste"], "Kraken Octopus Tentacle Cosplay Bracer", tags=base9 + ["3d printing"]),
        _adv("GEN_waste_free", ["seo_tags_waste"], "Kraken Octopus Tentacle Cosplay Bracer", tags=base9 + ["free"]),
        _adv("GEN_11_tags", ["seo_tags_count"], "Kraken Octopus Tentacle Cosplay Bracer", tags=GOOD10_COSPLAY + ["kraken"],
             expect_fail=True),
        _adv("GEN_0_tags", ["seo_tags_count"], "Kraken Octopus Tentacle Cosplay Bracer", tags=[], expect_fail=True),
        _adv("GEN_grim_colon_brand_first", ["seo_grimdad_brand_last"], "GrimDad: Gothic Ruin Wall 28mm", grim=True,
             pkg="MW_521_Gen"),
        _adv("GEN_grim_no_brand", ["seo_grimdad_brand_missing"], "Gothic Ruin Wall Scatter 28mm", grim=True, pkg="MW_522_Gen"),
        _adv("GEN_nora_title_vc", ["seo_nora_leak"], "VC_101 Butterfly Chest Brooch Pin", expect_fail=True),
        _adv("GEN_nora_desc_cults", ["seo_nora_leak"], "Kraken Octopus Tentacle Cosplay Bracer",
             description=GOOD_DESC + " Paid version on cults 3d.", expect_fail=True),
        _adv("GEN_nora_accessories", ["seo_nora_leak"], "Kraken Octopus Tentacle Cosplay Bracer",
             description=GOOD_DESC + " More at cosplaydad3d.web.app/accessories.html", expect_fail=True),
        _adv("GEN_len_51", ["seo_title_length"], "Kraken Octopus Tentacle Cosplay Forearm Bracer Kit!", expect_fail=True),
        _adv("GEN_grim_tag_ip_gw", ["seo_tags_ip"], "Gothic Ruin Wall Scatter 28mm | GrimDad",
             tags=GOOD10_GRIM[:8] + ["gw terrain", "grimdad"], grim=True, pkg="MW_523_Gen", expect_fail=True),
    ]
    return out


# Clean controls: legit titles that must NOT trigger these title-defect rules (specificity)
CONTROL_FORBIDDEN = ["seo_title_codename_lead", "seo_title_academic_lead", "seo_title_no_front_noun",
                     "seo_title_codename", "seo_grimdad_brand_last", "seo_grimdad_by_brand", "seo_ip_banned"]
CLEAN_CONTROLS: List[Dict[str, Any]] = [
    {"title": "EmberCore Holy Hand Grenade - LED Cosplay Prop"},
    {"title": "Flins Lantern XL 19\" EmberCore Phone-App Prop"},
    {"title": "CyberBrick Dragon Robot Shell Kit"},
    {"title": "Death-Knight Horned Skull Runic Cosplay Bracer"},
    {"title": "Eldritch Eye-Tyrant Tentacle Cosplay Bracer"},
    {"title": "Print-in-Place European 4-in-1 Chainmail Sheet"},
    {"title": "No-AMS Single Color Christmas Tree Ornament"},
    {"title": "Gothic Ruin Scatter Pack 28-32mm | GrimDad", "grim": True},
    {"title": "Plague Knight Mini 32mm | GrimDad", "grim": True},
    {"title": "Miniature Bases 15-170mm Parametric | GrimDad", "grim": True},
    {"title": "Sleeping Highland Cow - Bookshelf Edge Sitter"},
    {"title": "6-Blade Twist Iris Vault Box - No Screws/Supports"},
    {"title": "Kinetic Blooming Lotus Tea Lamp - Planetary Gears"},
    {"title": "OpenSCAD Custom Name Keychain Maker"},
    {"title": "A1 Mini Filament Spool Holder Stand"},
    {"title": "Customizable Snowflake Ornament Generator + 6Pack"},
]

# Live catalog labels for separation (hand-labelled from the Lessons Learned / brief)
# (matched as folder-key prefixes: key.startswith(prefix + "_"))
LIVE_WEAK_PREFIXES = ("MW_201", "MW_250", "MW_259", "MW_78", "MW_202")
LIVE_GOLD_PREFIXES = ("01_Hype_Chains", "MW_31", "MW_64", "MW_304B", "MW_502", "MW_48AL", "MW_61")
