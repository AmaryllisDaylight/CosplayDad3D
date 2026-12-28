#!/usr/bin/env python3
"""
Canonical 12-Model Pinterest & Social SEO Catalog (`pin_catalog.py`)
====================================================================
Single source of truth for the top 12 evergreen `@CosplayDad3D` + `GrimDad`
models targeted in `seo_sprint_05_pinterest_social`.

Strictly READ-ONLY against Google Drive (`!cosplaydad3d`) and `pwa_public/`.
Dynamically resolves paths via `cosplaydad.config` (never hardcodes `G:\\My Drive`).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.publishing.audit_rules_v2 import (
    COSPLAYDAD_FORBIDDEN_NORA_LEAKS,
    TERRAIN_IP_REDLIST,
)
from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS

BrandMode = Literal["cosplaydad", "grimdad"]
DestChannel = Literal["makerworld", "direct_web"]

# 5 Canonical Pinterest Boards
PINTEREST_BOARDS: Dict[str, Dict[str, str]] = {
    "3D Printed Cosplay Armor & Props": {
        "slug": "3d-printed-cosplay-armor-props",
        "description": (
            "Free wearable 3D printed cosplay armor, forearm bracers, shoulder pauldrons, "
            "and horror/fantasy masks engineered for adult fit with built-in strap slots "
            "and ready-to-slice Bambu Studio .3MF print profiles by @CosplayDad3D."
        ),
        "focus_keywords": "3d printed cosplay armor, cosplay bracer stl, shoulder pauldron 3d print, horned jester mask stl",
    },
    "Grimdark Tabletop Terrain & Bases": {
        "slug": "grimdark-tabletop-terrain-bases",
        "description": (
            "GrimDad by @CosplayDad3D: free support-free 28mm and 32mm grimdark scatter terrain, "
            "industrial pipes, ruined barrels, and parametric miniature bases (15-170mm) with "
            "ready-to-print filled plates for Bambu Lab A1 Mini and 256mm printers."
        ),
        "focus_keywords": "28mm scatter terrain stl, grimdark tabletop terrain, 32mm miniature bases 3d print, support free wargaming terrain",
    },
    "3D Printed Lamps & Gothic Home Decor": {
        "slug": "3d-printed-lamps-gothic-home-decor",
        "description": (
            "Functional 3D printed gothic home decor, articulated dragon door knockers, "
            "phone-app LED cosplay lanterns (EmberCore), and planetary gear blooming lotus "
            "tea lamps — printed, tested, and photographed for real by @CosplayDad3D."
        ),
        "focus_keywords": "3d printed dragon door knocker, 3d printed lamp stl, kinetic blooming lotus lamp, led cosplay lantern 3d print",
    },
    "Print-in-Place Mechanical Fidgets & Chainmail": {
        "slug": "print-in-place-mechanical-fidgets-chainmail",
        "description": (
            "Zero-support print-in-place 3D printing engineering: flexible European 4-in-1 "
            "chainmail sheets with peel-away base sheets and clever mechanical prints "
            "calibrated for Bambu Lab A1 Mini, A1, P1S, P2S, and X1C."
        ),
        "focus_keywords": "print in place chainmail stl, 3d printed chainmail fabric, flexible 3d print no supports, bambu lab print in place",
    },
    "Free Anime Cosplay 3D Print Files": {
        "slug": "free-anime-cosplay-3d-print-files",
        "description": (
            "Free direct-download .3MF and STL anime cosplay props with zero gatekeeping: "
            "multi-color AMS and zero-waste color-split headset hair clips, flip-up magnetic "
            "and LCD cosplay masks, and tested build guides at cosplaydad3d.web.app."
        ),
        "focus_keywords": "evangelion hair clips 3d print, anime cosplay stl free, multi color ams cosplay prop, flip up cosplay mask 3d print",
    },
}

# Privacy guard: never emit personal first or last name in public copy / pins / CSV / playbooks
FORBIDDEN_PERSONAL_NAME_TOKENS: Tuple[str, ...] = (
    "kevin",
    "mckinney",
    "magz",
    "mia",
)

# Firewall guard: strict VelvetCaliper / Nora separation
FORBIDDEN_FIREWALL_TOKENS: Tuple[str, ...] = tuple(
    sorted(
        set(COSPLAYDAD_FORBIDDEN_NORA_LEAKS)
        | {
            "nora",
            "accessories.html",
            "cosplay_accessories_catalog",
            "vc_",
        }
    )
)

# Authentic-voice guard: designer-speak clichés explicitly rejected in Lessons Learned
FORBIDDEN_DESIGNER_SPEAK: Tuple[str, ...] = (
    "reads as cast metal",
    "artisan-crafted",
    "artisan crafted",
    "bespoke craftsmanship",
    "elevate your",
    "unleash your",
    "curated aesthetic",
    "timeless elegance",
    "museum-grade masterpiece",
)


@dataclass(frozen=True)
class InsetTileSpec:
    """Secondary real-photo detail tile inside a `hero_plus_strip` magazine pin."""
    source_root: Literal["drive", "pwa"]
    rel_path: str
    caption: str
    focus_xy: Tuple[float, float] = (0.50, 0.50)
    zoom: float = 1.0
    subcrop_frac: Optional[Tuple[float, float, float, float]] = None  # (x0, y0, x1, y1) in 0..1
    contain_pad: bool = False
    contrast_boost: float = 1.06


@dataclass(frozen=True)
class PinModelSpec:
    pin_id: str
    model_code: str
    live_links_key: Optional[str]
    brand: BrandMode
    channel: DestChannel
    board_name: str
    utm_campaign: str
    posting_day: int
    posting_slot: str  # "Morning (9:30 AM ET)" | "Evening (7:30 PM ET)"

    # Visual Pin Design
    pill_text: str
    headline_lines: Tuple[str, str]
    subline_text: str
    footer_left: str
    footer_right: str
    accent_key: str  # "emerald", "amber", "cyan", "magenta", "crimson", "ice_blue"
    is_cad_preview: bool = False

    # Photo Selection & Framing
    photo_rel_candidates: Tuple[Tuple[str, str], ...] = ()  # (("drive"|"pwa", relative_path), ...)
    framing_mode: Literal["studio_extend", "full_bleed_crop", "hero_plus_strip"] = "studio_extend"
    crop_focus_xy: Tuple[float, float] = (0.50, 0.50)
    hero_subcrop_frac: Optional[Tuple[float, float, float, float]] = None
    hero_contain_pad: bool = False
    hero_target_h_frac: float = 0.70
    hero_center_y_frac: float = 0.58
    hero_center_x_frac: float = 0.50
    top_headroom_pad_frac: float = 0.0
    zoom_boost: float = 1.0
    brightness: float = 1.04
    contrast: float = 1.07
    saturation: float = 1.06
    suppress_turntable: bool = False
    rim_direction: Literal["left", "right", "top", "both", "radial", "none"] = "left"
    rim_strength: float = 0.24
    inset_tiles: Tuple[InsetTileSpec, ...] = ()

    # SEO & Copy Metadata (100% factually verified from MODEL_LISTING.md & models_catalog.json)
    pin_title: str = ""
    pin_description: str = ""
    alt_text: str = ""
    direct_web_url: Optional[str] = None
    verified_specs: Dict[str, str] = field(default_factory=dict)

    @property
    def image_filename(self) -> str:
        return f"{self.pin_id}_{self.model_code.lower()}_1000x1500.jpg"


def get_pin_specs() -> List[PinModelSpec]:
    """Return the canonical ordered list of 12 evergreen Pinterest Pin specifications."""
    return [
        # 1. MW_64 — Articulated Dragon Shield Door Knocker
        PinModelSpec(
            pin_id="PIN_01",
            model_code="MW_64",
            live_links_key="MW_64_Dragon_Shield_Door_Knocker",
            brand="cosplaydad",
            channel="makerworld",
            board_name="3D Printed Lamps & Gothic Home Decor",
            utm_campaign="mw64_dragon_door_knocker",
            posting_day=1,
            posting_slot="Morning (9:30 AM ET)",
            pill_text="FREE 3D PRINT STL",
            headline_lines=("Articulated Dragon", "Door Knocker"),
            subline_text="2 Sizes (9.7\" & 12\")  •  Hidden Wall Cleat  •  No Glue",
            footer_left="@CosplayDad3D",
            footer_right="Free on MakerWorld",
            accent_key="amber",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_64_Dragon_Shield_Door_Knocker/MakerWorld_Ready/03_RealLife_1_DoorInstalled_DarkWood_4x3.jpg"),
                ("drive", "04_MakerWorld_Models/MW_64_Dragon_Shield_Door_Knocker/07_Real_Print_Photos/01_EmberStage_HERO_0deg_bright_editorial_4x3_2400x1800.jpg"),
            ),
            framing_mode="full_bleed_crop",
            crop_focus_xy=(0.50, 0.44),
            top_headroom_pad_frac=0.12,
            hero_target_h_frac=0.74,
            hero_center_y_frac=0.58,
            zoom_boost=1.00,
            brightness=1.06,
            contrast=1.08,
            saturation=1.06,
            rim_direction="top",
            rim_strength=0.14,
            pin_title="3D Printed Articulated Dragon Door Knocker (Free STL + Bambu .3MF)",
            pin_description=(
                "Real 3D printed medieval dragon shield door knocker that actually swings and knocks — "
                "zero glue needed thanks to the snap-fit hinge cap and hidden slide-on wall cleat. "
                "Includes Standard 9.7-inch (fits all 256mm Bambu P2S/P1S/X1C/A1 beds) and Grand 12-inch XL kits "
                "plus a 2-plate zero-AMS .3MF profile and bronze paint guide. Free STL download on MakerWorld by @CosplayDad3D. "
                "#3dprinting #dragondecor #gothichomedecor #freestl #bambulab"
            ),
            alt_text=(
                "Real 3D printed articulated dragon head and Celtic shield door knocker painted in antique bronze, "
                "mounted on a dark wood bedroom door with a functional swinging knocker ring."
            ),
            verified_specs={
                "sizes": "Standard 9.7 in (246 mm) & Grand XL 12.0 in (305 mm)",
                "printer_fit": "256x256 mm (P2S/X1C/P1S/A1) & H2S for XL",
                "hardware": "Hidden slide-on printed cleat + snap-fit hinge cap (no glue)",
            },
        ),
        # 2. MW_502 — Pipes & Drums Scatter Pack 28mm | GrimDad
        PinModelSpec(
            pin_id="PIN_02",
            model_code="MW_502",
            live_links_key="MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack",
            brand="grimdad",
            channel="makerworld",
            board_name="Grimdark Tabletop Terrain & Bases",
            utm_campaign="mw502_pipes_drums_grimdad",
            posting_day=1,
            posting_slot="Evening (7:30 PM ET)",
            pill_text="FREE 28MM TERRAIN STL",
            headline_lines=("Industrial Pipes &", "Drums Scatter Pack"),
            subline_text="10 Support-Free Pieces  •  106g PLA  •  A1 Mini & 256mm",
            footer_left="GrimDad",
            footer_right="Free on MakerWorld",
            accent_key="ice_blue",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack/MakerWorld_Ready/03_RealLife_1_Full10pc_StudioHero_4x3.jpg"),
                ("drive", "04_MakerWorld_Models/MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack/MakerWorld_Ready/05b_RealLife_4_Elevated_Full10pc_Lineup.jpg"),
            ),
            framing_mode="hero_plus_strip",
            crop_focus_xy=(0.50, 0.52),
            zoom_boost=1.06,
            brightness=1.05,
            contrast=1.09,
            saturation=1.04,
            rim_direction="none",
            rim_strength=0.0,
            inset_tiles=(
                InsetTileSpec(
                    source_root="drive",
                    rel_path="04_MakerWorld_Models/MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack/MakerWorld_Ready/05_RealLife_3_BambuPEI_BuildPlate_1Plate10pc.jpg",
                    caption="1 PLATE • 0 SUPPORTS",
                    focus_xy=(0.50, 0.50),
                    zoom=1.04,
                ),
                InsetTileSpec(
                    source_root="drive",
                    rel_path="04_MakerWorld_Models/MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack/MakerWorld_Ready/05c_RealLife_5_Detail_CloseUp_Transformer_4x3.jpg",
                    caption="28MM BOLT & PIPE DETAIL",
                    focus_xy=(0.50, 0.50),
                    zoom=1.08,
                ),
            ),
            pin_title="Pipes & Drums Scatter Pack 28mm | GrimDad (Free Support-Free STL)",
            pin_description=(
                "GrimDad tabletop line from @CosplayDad3D: 10-piece 28mm-32mm industrial factory scatter terrain pack "
                "with burst steam pipes, spoked valve manifolds, leaking fuel drums, and culvert cover. "
                "100% support-free and no brim — prints all 10 pieces in 106g PLA on one 256mm plate or plate-by-plate on A1 Mini. "
                "Free STL and Bambu Studio .3MF profiles on MakerWorld. "
                "#grimdad #tabletopterrain #scatterterrain #28mmterrain #3dprintedterrain"
            ),
            alt_text=(
                "Ten real 3D printed 28mm grimdark industrial scatter terrain pieces including flanged steam pipes, "
                "spoked valve manifolds, transformer box, and leaking drums on a dark studio backdrop and PEI build plate."
            ),
            verified_specs={
                "pieces": "10 support-free scatter pieces",
                "filament": "~106g PLA total (7h 39m full 1-plate P2S)",
                "printer_fit": "256mm 1-plate + 12-plate A1 Mini solo picker",
            },
        ),
        # 3. MW_31 — Print-in-Place European 4-in-1 Chainmail Sheet
        PinModelSpec(
            pin_id="PIN_03",
            model_code="MW_31",
            live_links_key="MW_31_Octagonal_European_4in1_Chainmail_Full_Plate",
            brand="cosplaydad",
            channel="makerworld",
            board_name="Print-in-Place Mechanical Fidgets & Chainmail",
            utm_campaign="mw31_pip_chainmail_sheet",
            posting_day=2,
            posting_slot="Morning (9:30 AM ET)",
            pill_text="FREE PRINT-IN-PLACE STL",
            headline_lines=("European 4-in-1", "Chainmail Sheet"),
            subline_text="Peel-Away Base Sheet  •  Zero Supports  •  A1 Mini & 256mm",
            footer_left="@CosplayDad3D",
            footer_right="Free on MakerWorld",
            accent_key="emerald",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_31_Octagonal_European_4in1_Chainmail_Full_Plate/07_Real_Print_Photos/02_Octagonal_4in1_Chainmail_Hand_Drape_CloseUp.jpg"),
                ("drive", "04_MakerWorld_Models/MW_31_Octagonal_European_4in1_Chainmail_Full_Plate/07_Real_Print_Photos/04_Octagonal_4in1_Chainmail_Folded_Drape.jpg"),
            ),
            framing_mode="full_bleed_crop",
            crop_focus_xy=(0.43, 0.44),
            hero_target_h_frac=0.75,
            hero_center_y_frac=0.55,
            zoom_boost=1.14,
            brightness=1.03,
            contrast=1.10,
            saturation=1.05,
            rim_direction="none",
            rim_strength=0.0,
            pin_title="Print-in-Place European 4-in-1 Chainmail Sheet (Peel-Away Base STL)",
            pin_description=(
                "Stop losing 6-hour chainmail prints to one loose corner ring. This print-in-place octagonal "
                "European 4-in-1 chainmail sheet prints onto a 0.40mm peel-away sacrificial base layer with zero brim "
                "and zero supports, then pops off cleanly in 30 seconds with a flat putty knife. "
                "Includes 930-link 256mm full plate, 420-link A1 Mini plate, and modular joiner seams. Free on MakerWorld by @CosplayDad3D. "
                "#printinplace #3dprintedchainmail #cosplayarmor #bambulab #3dprinting"
            ),
            alt_text=(
                "Close-up photo of real flexible 3D printed octagonal European 4-in-1 chainmail fabric draping smoothly "
                "over a hand straight off the printer bed."
            ),
            verified_specs={
                "links": "930 links (256mm plate) / 420 links (180mm A1 Mini)",
                "feature": "0.40 mm 2-layer peel-away base sheet, brim OFF, supports OFF",
            },
        ),
        # 4. MW_311A — Evangelion Rei Interface Headset (Dual-Zone Magazine Showcase!)
        PinModelSpec(
            pin_id="PIN_04",
            model_code="MW_311A",
            live_links_key="MW_311A_Evangelion_Rei_Interface_Headset",
            brand="cosplaydad",
            channel="direct_web",
            direct_web_url="https://cosplaydad3d.web.app/rei/",
            board_name="Free Anime Cosplay 3D Print Files",
            utm_campaign="mw311a_rei_interface_headset",
            posting_day=2,
            posting_slot="Evening (7:30 PM ET)",
            pill_text="FREE DIRECT .3MF",
            headline_lines=("Evangelion Rei", "Interface Headset"),
            subline_text="3-Color AMS + Zero-Waste Split  •  Built-In Wig Clip Bay",
            footer_left="@CosplayDad3D",
            footer_right="cosplaydad3d.web.app/rei",
            accent_key="cyan",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_311A_Evangelion_Rei_Interface_Headset/07_Real_Print_Photos/01_EmberStage_HERO_0deg_raking_right_4x3_2400x1800.jpg"),
                ("pwa", "images/mw311a_rei/02_real_front.jpg"),
            ),
            framing_mode="hero_plus_strip",
            crop_focus_xy=(0.50, 0.56),
            zoom_boost=1.22,
            brightness=1.06,
            contrast=1.09,
            saturation=1.04,
            rim_direction="none",
            rim_strength=0.0,
            inset_tiles=(
                InsetTileSpec(
                    source_root="pwa",
                    rel_path="images/mw311a_rei/03_real_side.jpg",
                    caption="REAL FINISHED PROFILE",
                    focus_xy=(0.50, 0.46),
                    zoom=1.00,
                    contain_pad=True,
                ),
                InsetTileSpec(
                    source_root="pwa",
                    rel_path="images/mw311a_rei/09_buildplate_real.jpg",
                    caption="A1 MINI & 256MM PLATE",
                    focus_xy=(0.50, 0.50),
                    zoom=1.05,
                ),
            ),
            pin_title="Evangelion Rei Ayanami Interface Headset Clips — Free .3MF & STL",
            pin_description=(
                "Anime-accurate Left and Right Rei Ayanami headset clips (38.6 x 76 mm) with a built-in bay "
                "for 45mm alligator wig clips or 50mm French barrettes — no glue needed. "
                "Grab 4 free direct .3MF profiles with zero sign-up: 3-Color AMS, Zero-Waste No-AMS Split, "
                "Fast 2h 42m Single-Color (42.7g), plus Bonus 4-Color Rei + Asuka Combo at cosplaydad3d.web.app/rei/ "
                "by @CosplayDad3D. #evangelioncosplay #reiayanami #animecosplay #3dprintedcosplay #free3mf"
            ),
            alt_text=(
                "Real 3D printed matte white, black, and silver Evangelion Rei Ayanami interface headset hair clips pair "
                "showing the curved parabolic sensor dish on a dark studio background."
            ),
            verified_specs={
                "dimensions": "38.6 x 76.0 x 28.8 mm per clip",
                "profiles": "4 .3MF profiles (3-Color AMS, Zero-Waste Split, Fast 2h 42m / 42.7g, 4-Color Combo)",
                "hardware": "Slide-in 45mm alligator clip or 50mm French barrette bay (no glue)",
            },
        ),
        # 5. MW_48AL — World Tree Yggdrasil & Runes Cosplay Bracer
        PinModelSpec(
            pin_id="PIN_05",
            model_code="MW_48AL",
            live_links_key="MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer",
            brand="cosplaydad",
            channel="makerworld",
            board_name="3D Printed Cosplay Armor & Props",
            utm_campaign="mw48al_world_tree_bracer",
            posting_day=3,
            posting_slot="Morning (9:30 AM ET)",
            pill_text="FREE COSPLAY ARMOR STL",
            headline_lines=("World Tree Runic", "Cosplay Bracer"),
            subline_text="215mm Adult Fit  •  Built-In 1\" Strap Slots  •  0.12mm Profile",
            footer_left="@CosplayDad3D",
            footer_right="Free on MakerWorld",
            accent_key="emerald",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer/07_Real_Print_Photos/01_EmberStage_HERO_Painted_0deg_tile14_4x3_2400x1800.jpg"),
                ("drive", "04_MakerWorld_Models/MW_48AL_Elven_WorldTree_Yggdrasil_Runic_Bracer/MakerWorld_Ready/03_RealLife_1_Painted_FrontHero_4x3.jpg"),
            ),
            framing_mode="studio_extend",
            crop_focus_xy=(0.50, 0.50),
            hero_target_h_frac=0.67,
            hero_center_y_frac=0.595,
            zoom_boost=1.0,
            brightness=1.10,
            contrast=1.09,
            saturation=1.08,
            suppress_turntable=True,
            rim_direction="left",
            rim_strength=0.20,
            pin_title="World Tree Yggdrasil Cosplay Bracer — Free Wearable Armor STL",
            pin_description=(
                "High-relief Nordic and Elven World Tree Yggdrasil forearm bracer for real con wear: "
                "slim 2.5mm shell (215mm forearm length) with un-pinched wrist clearance and built-in 1-inch strap slots "
                "(plus a clean smooth-rim STL). Pre-oriented upright at 0.12mm layers so supports stay off the carved runes. "
                "Pairs with our World Tree Shoulder Pauldron — free on MakerWorld by @CosplayDad3D. "
                "#cosplayarmor #3dprintedarmor #yggdrasil #elvenarmor #larparmor"
            ),
            alt_text=(
                "Real 3D printed and hand-painted antique bronze World Tree Yggdrasil forearm cosplay bracer "
                "with carved Nordic knotwork and elder rune borders on a dark studio backdrop."
            ),
            verified_specs={
                "length": "215 mm adult forearm length, 2.5 mm slim wall",
                "variants": "1-inch strap slots + clean underside STLs",
                "layer_height": "0.12 mm fine profile (256mm bed)",
            },
        ),
        # 6. MW_60_XL — Flins Lantern XL 19" EmberCore Phone-App Prop
        PinModelSpec(
            pin_id="PIN_06",
            model_code="MW_60_XL",
            live_links_key="MW_60_Flinns_Lantern_XL_19in",
            brand="cosplaydad",
            channel="makerworld",
            board_name="3D Printed Lamps & Gothic Home Decor",
            utm_campaign="mw60xl_flins_lantern_embercore",
            posting_day=3,
            posting_slot="Evening (7:30 PM ET)",
            pill_text="FREE LED PROP STL",
            headline_lines=("19\" Glowing Flins", "Cosplay Lantern"),
            subline_text="EmberCore Phone Control  •  Articulated Handle  •  256mm Plates",
            footer_left="@CosplayDad3D",
            footer_right="Free on MakerWorld",
            accent_key="cyan",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_60_Flinns_Lantern_XL_19in/07_Real_Print_Photos/04_RealPrint_Installed_WallHook_Tight_IMG_5785.jpg"),
                ("drive", "04_MakerWorld_Models/MW_60_Flinns_Lantern_XL_19in/07_Real_Print_Photos/03_RealPrint_Installed_WallHook_Wide_IMG_5783.jpg"),
                ("drive", "04_MakerWorld_Models/MW_60_Flinns_Lantern_XL_19in/07_Real_Print_Photos/01_RealPrint_HERO_BlueFlame_CloseUp_IMG_5791.jpg"),
            ),
            framing_mode="full_bleed_crop",
            crop_focus_xy=(0.44, 0.46),
            top_headroom_pad_frac=0.16,
            hero_target_h_frac=0.75,
            hero_center_y_frac=0.58,
            zoom_boost=1.08,
            brightness=1.10,
            contrast=1.13,
            saturation=1.10,
            rim_direction="none",
            rim_strength=0.0,
            pin_title="19-Inch LED Flins Cosplay Lantern — Free STL + Phone-App Light Guide",
            pin_description=(
                "Full 19-inch (483mm) articulated gothic cosplay lantern that fits on standard 256mm Bambu build plates "
                "across 11 clickable parts with a 180-degree rotating bail handle, swinging finial, and magnetic rear access door. "
                "Powered by our EmberCore Phone Control ESP32 setup — the lantern hosts its own Wi-Fi flame controller right in your phone browser. "
                "Free STL, 3-plate .3MF, wiring guide, and firmware on MakerWorld by @CosplayDad3D. "
                "#cosplayprop #ledprop #3dprintedlantern #gothiclantern #embercore"
            ),
            alt_text=(
                "Real 19-inch 3D printed gothic Flins cosplay lantern glowing with intense electric blue flame LED light "
                "through frosted diamond cage windows."
            ),
            verified_specs={
                "height": "19.0 in (482.6 mm) assembled, every part fits 256mm bed",
                "electronics": "EmberCore Phone Control ESP32 + 60-LED strip + USB-C",
                "mechanics": "180 deg rotating handle + magnetic rear cage door",
            },
        ),
        # 7. SCAD_01 — Miniature Bases 15-170mm Maker | GrimDad (Dual-Zone Magazine Showcase!)
        PinModelSpec(
            pin_id="PIN_07",
            model_code="SCAD_01",
            live_links_key="01_Universal_Miniature_Bases",
            brand="grimdad",
            channel="makerworld",
            board_name="Grimdark Tabletop Terrain & Bases",
            utm_campaign="scad01_miniature_bases_grimdad",
            posting_day=4,
            posting_slot="Morning (9:30 AM ET)",
            pill_text="FREE BASES + CUSTOMIZER",
            headline_lines=("Miniature Bases", "15-170mm Maker"),
            subline_text="Filled Print Plates  •  Magnet & Penny Pockets  •  A1 Mini & 256mm",
            footer_left="GrimDad",
            footer_right="Free on MakerWorld",
            accent_key="ice_blue",
            photo_rel_candidates=(
                ("drive", "07_Universal_Tabletop_Base_And_Tray_Suite/01_Universal_Miniature_Bases/MakerWorld_Ready/05b_RealLife_4_BlackBases_Overhead_Pile_Mini_4x3.jpg"),
                ("drive", "07_Universal_Tabletop_Base_And_Tray_Suite/01_Universal_Miniature_Bases/MakerWorld_Ready/03_RealLife_1_BlackBases_Pile_With_Mini_Scale_4x3.jpg"),
            ),
            framing_mode="hero_plus_strip",
            crop_focus_xy=(0.50, 0.34),
            zoom_boost=1.00,
            brightness=0.98,
            contrast=1.06,
            saturation=1.04,
            rim_direction="none",
            rim_strength=0.0,
            inset_tiles=(
                InsetTileSpec(
                    source_root="drive",
                    rel_path="07_Universal_Tabletop_Base_And_Tray_Suite/01_Universal_Miniature_Bases/MakerWorld_Ready/04_RealLife_2_Filled_32mm_BlackPlate_PEI_4x3.jpg",
                    caption="36x 32MM FILLED PLATE",
                    focus_xy=(0.50, 0.50),
                    zoom=1.06,
                ),
                InsetTileSpec(
                    source_root="drive",
                    rel_path="07_Universal_Tabletop_Base_And_Tray_Suite/01_Universal_Miniature_Bases/MakerWorld_Ready/05_RealLife_3_Underside_Penny_And_Magnets_4x3.jpg",
                    caption="MAGNET & PENNY POCKETS",
                    focus_xy=(0.50, 0.50),
                    zoom=1.08,
                ),
            ),
            pin_title="Miniature Bases 15-170mm Maker | GrimDad (Filled Plates + Customizer)",
            pin_description=(
                "GrimDad tabletop utility from @CosplayDad3D: ready-to-print full plates of 25mm, 28mm, 32mm, 40mm, "
                "oval, square, and hex miniature bases PLUS a live MakerWorld OpenSCAD Customizer for any exact size from 15mm to 170mm. "
                "Includes optional underside 5x2mm magnet pockets and US penny anti-tip weight pockets — zero supports on Textured PEI "
                "for 256mm and A1 Mini printers. Free on MakerWorld. "
                "#grimdad #miniaturebases #32mmbases #tabletopgaming #3dprintedminis"
            ),
            alt_text=(
                "Pile of real 3D printed matte black beveled wargaming miniature bases in multiple round and oval sizes "
                "next to a 28mm scale reference miniature, plus full PEI plate and magnet pocket close-ups."
            ),
            verified_specs={
                "sizes": "15 mm to 170 mm (Round, Oval, Square, Hex, Pill)",
                "profiles": "Filled 256mm & A1 Mini plates + 5x2mm magnet pocket plates + OpenSCAD Customizer",
                "filament": "24.7g-104.2g Black PLA per full plate (36x 32mm bases = 67.7g)",
            },
        ),
        # 8. MW_61 — World Tree Yggdrasil Cosplay Shoulder Pauldron
        PinModelSpec(
            pin_id="PIN_08",
            model_code="MW_61",
            live_links_key="MW_61_World_Tree_Pauldron",
            brand="cosplaydad",
            channel="makerworld",
            board_name="3D Printed Cosplay Armor & Props",
            utm_campaign="mw61_world_tree_pauldron",
            posting_day=4,
            posting_slot="Evening (7:30 PM ET)",
            pill_text="FREE COSPLAY ARMOR STL",
            headline_lines=("World Tree Yggdrasil", "Shoulder Pauldron"),
            subline_text="3-Point Hidden Strap Bridges  •  220mm Adult Fit  •  0.12mm",
            footer_left="@CosplayDad3D",
            footer_right="Free on MakerWorld",
            accent_key="amber",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_61_World_Tree_Pauldron/07_Real_Print_Photos/01_EmberStage_HERO_Painted_0deg_tile14_4x3_2400x1800.jpg"),
                ("drive", "04_MakerWorld_Models/MW_61_World_Tree_Pauldron/MakerWorld_Ready/03_RealLife_1_Painted_FrontHero_4x3.jpg"),
            ),
            framing_mode="studio_extend",
            crop_focus_xy=(0.50, 0.50),
            hero_target_h_frac=0.67,
            hero_center_y_frac=0.585,
            zoom_boost=1.0,
            brightness=1.08,
            contrast=1.09,
            saturation=1.07,
            suppress_turntable=True,
            rim_direction="right",
            rim_strength=0.22,
            pin_title="World Tree Yggdrasil Cosplay Shoulder Pauldron — Free Wearable STL",
            pin_description=(
                "High-relief oak tree and Celtic knotwork shoulder pauldron for adult cosplay armor (220mm tall). "
                "Includes two watertight STLs: 3-Point Hidden Underside 1-inch Footman Strap-Bridges "
                "(anchors to chest harness + bicep strap with zero visible hardware) and a smooth Clean Underside edition. "
                "Pre-oriented upright at 0.12mm layers on a 256mm bed; matches our World Tree Bracer. Free on MakerWorld by @CosplayDad3D. "
                "#shoulderpauldron #cosplayarmor #3dprintedcosplay #druidcosplay #vikingarmor"
            ),
            alt_text=(
                "Real 3D printed and hand-painted weathered bronze World Tree Yggdrasil shoulder pauldron with raised oak canopy "
                "and braided Celtic border on a dark studio backdrop."
            ),
            verified_specs={
                "dimensions": "211.8 x 114.9 x 220.0 mm adult shoulder fit",
                "rigging": "3-point hidden 1-inch underside footman strap bridges + clean STL",
                "layer_height": "0.12 mm fine profile (256mm bed)",
            },
        ),
        # 9. MW_311B — Evangelion Asuka Interface Headset (Dual-Zone Magazine Showcase!)
        PinModelSpec(
            pin_id="PIN_09",
            model_code="MW_311B",
            live_links_key="MW_311B_Evangelion_Asuka_Interface_Headset",
            brand="cosplaydad",
            channel="direct_web",
            direct_web_url="https://cosplaydad3d.web.app/asuka/",
            board_name="Free Anime Cosplay 3D Print Files",
            utm_campaign="mw311b_asuka_interface_headset",
            posting_day=5,
            posting_slot="Morning (9:30 AM ET)",
            pill_text="FREE DIRECT .3MF",
            headline_lines=("Evangelion Asuka", "Interface Headset"),
            subline_text="2-Color AMS + Zero-Waste Split  •  Built-In Wig Clip Bay",
            footer_left="@CosplayDad3D",
            footer_right="cosplaydad3d.web.app/asuka",
            accent_key="crimson",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_311B_Evangelion_Asuka_Interface_Headset/07_Real_Print_Photos/01_EmberStage_HERO_35deg_bright_editorial_4x3_2400x1800.jpg"),
                ("pwa", "images/mw311b_asuka/02_real_hero.jpg"),
            ),
            framing_mode="hero_plus_strip",
            crop_focus_xy=(0.50, 0.57),
            zoom_boost=1.42,
            brightness=1.06,
            contrast=1.12,
            saturation=1.10,
            rim_direction="none",
            rim_strength=0.0,
            inset_tiles=(
                InsetTileSpec(
                    source_root="pwa",
                    rel_path="images/mw311b_asuka/04_real_chevron.jpg",
                    caption="CRISP CHEVRON SEAM",
                    focus_xy=(0.50, 0.50),
                    zoom=1.10,
                ),
                InsetTileSpec(
                    source_root="pwa",
                    rel_path="images/mw311b_asuka/03_real_stacked.jpg",
                    caption="LEFT + RIGHT PAIR",
                    focus_xy=(0.50, 0.44),
                    zoom=1.00,
                    contain_pad=False,
                ),
            ),
            pin_title="Evangelion Asuka Langley Interface Headset Clips — Free .3MF & STL",
            pin_description=(
                "Screen-accurate crimson red and black chevron Asuka Langley headset clips (37.6 x 78 mm) "
                "with a hidden underside bay for 45mm alligator wig clips or 50mm French barrettes — zero glue required. "
                "Grab 4 free direct .3MF profiles with zero sign-up: 2-Color AMS, Zero-Waste No-AMS Split, "
                "Fast 2h 39m Single-Color (42.6g), and 4-Color Rei + Asuka Combo at cosplaydad3d.web.app/asuka/ "
                "by @CosplayDad3D. #asukalangley #evangelioncosplay #animecosplay #wigclips #free3dprint"
            ),
            alt_text=(
                "Real 3D printed glossy crimson red and matte black chevron Asuka Langley cosplay interface headset clips "
                "photographed at an angled three-quarter view in a dark studio."
            ),
            verified_specs={
                "dimensions": "37.6 x 78.0 x 31.2 mm per clip",
                "profiles": "4 .3MF profiles (2-Color AMS, Zero-Waste Split, Fast 2h 39m / 42.6g, 4-Color Combo)",
                "hardware": "Slide-in 45mm alligator clip or 50mm French barrette bay (no glue)",
            },
        ),
        # 10. MW_304B — Jester Mask - The Freak Circus Cosplay
        PinModelSpec(
            pin_id="PIN_10",
            model_code="MW_304B",
            live_links_key="MW_304B_Jester_Mask_Only",
            brand="cosplaydad",
            channel="makerworld",
            board_name="3D Printed Cosplay Armor & Props",
            utm_campaign="mw304b_jester_mask_freak_circus",
            posting_day=5,
            posting_slot="Evening (7:30 PM ET)",
            pill_text="FREE COSPLAY MASK STL",
            headline_lines=("Horned Jester Mask", "The Freak Circus"),
            subline_text="1-Plate 256mm Fit  •  Built-In Paint Grooves  •  Zero Glue",
            footer_left="@CosplayDad3D",
            footer_right="Free on MakerWorld",
            accent_key="magenta",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_304B_Jester_Mask_Only/07_Real_Print_Photos/10_iPhone_Painted_FrontHero_3x4.jpg"),
                ("drive", "04_MakerWorld_Models/MW_304B_Jester_Mask_Only/07_Real_Print_Photos/06_iPhone_Painted_Left3Quarter_35deg_3x4.jpg"),
            ),
            framing_mode="full_bleed_crop",
            crop_focus_xy=(0.50, 0.42),
            top_headroom_pad_frac=0.18,
            hero_target_h_frac=0.75,
            hero_center_y_frac=0.58,
            zoom_boost=1.00,
            brightness=1.04,
            contrast=1.08,
            saturation=1.06,
            rim_direction="none",
            rim_strength=0.0,
            pin_title="Horned Jester Mask - The Freak Circus Cosplay (Free 1-Plate STL)",
            pin_description=(
                "Full adult wearable horned jester cosplay mask inspired by The Freak Circus — engineered to print "
                "in ONE solid piece diagonally on a standard 256x256mm plate (~350g PLA Tough+ including tree supports, zero screws or glue). "
                "Deep recessed paint grooves make crisp black-and-white diamond lines easy even with basic craft acrylics. "
                "Includes both 256mm diagonal and upright H2S/H2D STLs free on MakerWorld by @CosplayDad3D. "
                "#jestermask #thefreakcircus #cosplaymask #3dprintedmask #horrorcosplay"
            ),
            alt_text=(
                "Real 3D printed and hand-painted white and black horned jester cosplay mask with curled devil horns "
                "and sharp theatrical smile detail."
            ),
            verified_specs={
                "filament": "~350g White PLA Tough+ (1-plate 256mm diagonal)",
                "hardware": "NONE — monolithic 1-piece print, zero glue",
                "layer_height": "0.20 mm Standard @BBL P2S",
            },
        ),
        # 11. MW_312 — Rina-chan Board Flip-Up Cosplay Mask (Clean Sub-Cropped Hero + Flip-Up & 16 Faces!)
        PinModelSpec(
            pin_id="PIN_11",
            model_code="MW_312",
            live_links_key=None,  # DIRECT_WEB_ONLY — never on MakerWorld!
            brand="cosplaydad",
            channel="direct_web",
            direct_web_url="https://cosplaydad3d.web.app/rina/",
            board_name="Free Anime Cosplay 3D Print Files",
            utm_campaign="mw312_rina_chan_flipup_mask",
            posting_day=6,
            posting_slot="Morning (9:30 AM ET)",
            pill_text="FREE DIRECT .3MF • 2 EDITIONS",
            headline_lines=("Rina-chan Board", "Flip-Up Mask"),
            subline_text="$15 Magnetic + 8\" LCD Editions  •  Zero Supports  •  16 Faces",
            footer_left="@CosplayDad3D",
            footer_right="cosplaydad3d.web.app/rina",
            accent_key="magenta",
            is_cad_preview=True,
            photo_rel_candidates=(
                ("pwa", "images/rina_mw312/01_lowtech_hero.jpg"),
                ("pwa", "images/rina_mw312/05_lcd_hero.jpg"),
            ),
            framing_mode="hero_plus_strip",
            # Exact measured bounds of left hero render panel (zero baked UI bars, unclipped headband!)
            hero_subcrop_frac=(0.046, 0.228, 0.478, 0.788),
            hero_contain_pad=True,
            crop_focus_xy=(0.50, 0.50),
            zoom_boost=1.00,
            brightness=1.03,
            contrast=1.26,
            saturation=1.08,
            rim_direction="none",
            rim_strength=0.0,
            inset_tiles=(
                InsetTileSpec(
                    source_root="pwa",
                    rel_path="images/rina_mw312/01_lowtech_hero.jpg",
                    caption="92° FLIP-UP HINGE",
                    subcrop_frac=(0.521, 0.228, 0.953, 0.788),
                    focus_xy=(0.50, 0.50),
                    zoom=1.00,
                    contain_pad=True,
                    contrast_boost=1.24,
                ),
                InsetTileSpec(
                    source_root="pwa",
                    rel_path="images/rina_mw312/04_16_faces_grid.jpg",
                    caption="16 SWAPPABLE FACES",
                    subcrop_frac=(0.042, 0.116, 0.958, 0.945),
                    focus_xy=(0.50, 0.46),
                    zoom=1.00,
                    contrast_boost=1.10,
                ),
            ),
            pin_title="Rina-chan Board Flip-Up Cosplay Mask (Magnetic + 8\" LCD Free .3MF)",
            pin_description=(
                "Two zero-support PLA Tough cosplay mask editions in one free direct drop: "
                "an easy ~$15 Low-Tech Magnetic Quick-Swap Mask (~214g PLA, 16 printable expression cards as PDF & Word) "
                "AND the 8-Inch IPS LCD + Raspberry Pi Zero 2 W Edition (~356g PLA) with a wire-safe 92-degree flip-up hinge. "
                "Fits standard 256mm plates with zero supports — direct free .3MF at cosplaydad3d.web.app/rina/ "
                "by @CosplayDad3D. #rinatennoji #lovelivecosplay #rinachanboard #cosplaymask #3dprintedcosplay"
            ),
            alt_text=(
                "3D CAD studio preview of the Rina-chan Board flip-up anime cosplay mask showing white and silver headset "
                "earcups, pink accents, and swappable pixel expression face plate."
            ),
            verified_specs={
                "editions": "Edition 2 Low-Tech Magnetic (~214g, 16 faces) + Edition 1 8-in LCD (~356g)",
                "supports": "0 supports, 0 brim on 256x256mm plates",
                "distribution": "Direct-Web-Only at cosplaydad3d.web.app/rina/",
            },
        ),
        # 12. MW_94 — Kinetic Blooming Lotus Tea Lamp (Dual-Zone Magazine Showcase!)
        PinModelSpec(
            pin_id="PIN_12",
            model_code="MW_94",
            live_links_key="MW_94_Kinetic_Blooming_Lotus_Tea_Lamp",
            brand="cosplaydad",
            channel="makerworld",
            board_name="3D Printed Lamps & Gothic Home Decor",
            utm_campaign="mw94_kinetic_lotus_tea_lamp",
            posting_day=6,
            posting_slot="Evening (7:30 PM ET)",
            pill_text="FREE MECHANICAL LAMP STL",
            headline_lines=("Kinetic Blooming", "Lotus Tea Lamp"),
            subline_text="Planetary Gears  •  Zero Screws or Glue  •  Zero Supports",
            footer_left="@CosplayDad3D",
            footer_right="Free on MakerWorld",
            accent_key="amber",
            photo_rel_candidates=(
                ("drive", "04_MakerWorld_Models/MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/MakerWorld_Ready/03_RealLife_1_OpenBloom_Studio_4x3.jpg"),
                ("drive", "04_MakerWorld_Models/MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/07_Real_Print_Photos/13_Studio_Lit_3Quarter_Glow_Hero_4x3.jpg"),
            ),
            framing_mode="hero_plus_strip",
            crop_focus_xy=(0.50, 0.54),
            zoom_boost=1.42,
            brightness=1.08,
            contrast=1.10,
            saturation=1.08,
            rim_direction="none",
            rim_strength=0.0,
            inset_tiles=(
                InsetTileSpec(
                    source_root="drive",
                    rel_path="04_MakerWorld_Models/MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/MakerWorld_Ready/04_RealLife_2_ClosedBud_Lit_4x3.jpg",
                    caption="TWIST 180° TO BLOOM",
                    focus_xy=(0.50, 0.52),
                    zoom=1.22,
                ),
                InsetTileSpec(
                    source_root="drive",
                    rel_path="04_MakerWorld_Models/MW_94_Kinetic_Blooming_Lotus_Tea_Lamp/07_Real_Print_Photos/15_Studio_SideProfile_Exposed_Gears_4x3.jpg",
                    caption="6 PLANETARY GEARS",
                    focus_xy=(0.50, 0.54),
                    zoom=1.24,
                ),
            ),
            pin_title="Kinetic Blooming Lotus Tea Lamp — 3D Printed Planetary Gears Free STL",
            pin_description=(
                "Twist the knurled base ring 180 degrees and watch 6 exposed planetary gears smoothly bloom all 12 shadow-filigree lotus petals "
                "around a warm LED tea light. 100% mechanical with zero supports, zero screws, and zero glue — pinned together using raw 1.75mm "
                "filament snipped with the included pin jig. Complete 3-plate Bambu Studio .3MF profile (fits 256mm beds) free on MakerWorld by @CosplayDad3D. "
                "#3dprintedlamp #kineticart #lotuslamp #planetarygears #3dprintingideas"
            ),
            alt_text=(
                "Real 3D printed kinetic blooming lotus tea lamp glowing warm amber in an open bloom with exposed bronze "
                "planetary clockwork gears around the base."
            ),
            verified_specs={
                "mechanism": "60:15:30 Star-Planetary gear train + 4 click detents, 180 deg twist",
                "hardware": "ZERO screws/glue (42x 1.75mm filament pins + included snip jig) + standard 37-38mm LED tea light",
                "supports": "0 supports across all 10 watertight STLs (3 plates, 256mm bed)",
            },
        ),
    ]


def load_live_makerworld_links() -> Dict[str, Any]:
    """Read `live_makerworld_links.json` from Google Drive (strictly READ-ONLY)."""
    drive = find_drive_root()
    p = drive / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
    if not p.is_file():
        raise FileNotFoundError(f"live_makerworld_links.json not found at {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def resolve_base_url(spec: PinModelSpec, live_links: Optional[Dict[str, Any]] = None) -> str:
    """Resolve and verify the canonical live destination URL (without UTM)."""
    if spec.channel == "direct_web":
        if not spec.direct_web_url:
            raise ValueError(f"{spec.model_code}: direct_web channel missing direct_web_url")
        pwa_root = find_workspace_root() / "pwa_public"
        slug = urlparse(spec.direct_web_url).path.strip("/")
        page = pwa_root / slug / "index.html"
        if not page.is_file():
            raise FileNotFoundError(f"{spec.model_code}: PWA landing page missing at {page}")
        return spec.direct_web_url

    links = live_links if live_links is not None else load_live_makerworld_links()
    models = links.get("models", {})
    if not spec.live_links_key or spec.live_links_key not in models:
        raise KeyError(f"{spec.model_code}: key {spec.live_links_key!r} not in live_makerworld_links.json")
    url = str(models[spec.live_links_key].get("url", "")).strip()
    if not url.startswith("https://makerworld.com/en/models/"):
        raise ValueError(f"{spec.model_code}: unexpected MakerWorld URL {url!r}")
    return url


def build_utm_url(base_url: str, campaign_slug: str) -> str:
    """Append canonical Pinterest UTM parameters cleanly without clobbering existing queries."""
    parsed = urlparse(base_url)
    q = dict(parse_qsl(parsed.query))
    q["utm_source"] = "pinterest"
    q["utm_medium"] = "pin"
    q["utm_campaign"] = campaign_slug
    return urlunparse(parsed._replace(query=urlencode(q)))


def resolve_asset_path(source_root: Literal["drive", "pwa"], rel_path: str) -> Path:
    base = find_drive_root() if source_root == "drive" else (find_workspace_root() / "pwa_public")
    return base / rel_path


def resolve_hero_photo(spec: PinModelSpec) -> Path:
    """Locate the first existing high-res real photo candidate for `spec` (read-only)."""
    for source_root, rel in spec.photo_rel_candidates:
        cand = resolve_asset_path(source_root, rel)
        if cand.is_file():
            return cand
    raise FileNotFoundError(
        f"{spec.model_code}: none of the candidate hero photos exist: {spec.photo_rel_candidates}"
    )


def find_ip_violations(text: str, *, strict_grimdad: bool = False) -> List[str]:
    """Return any forbidden IP red-list tokens found as whole-word matches."""
    low = text.lower()
    tokens = TERRAIN_IP_REDLIST if strict_grimdad else tuple(BANNED_IP_TOKENS)
    hits: List[str] = []
    for tok in tokens:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok.lower())}(?![a-z0-9])", low):
            hits.append(tok)
    return sorted(set(hits))


def find_firewall_violations(text: str) -> List[str]:
    """Return any VelvetCaliper / Nora firewall leaks."""
    low = text.lower()
    hits: List[str] = []
    for tok in FORBIDDEN_FIREWALL_TOKENS:
        if tok.endswith("_"):
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}[a-z0-9]+", low):
                hits.append(tok)
        elif re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low):
            hits.append(tok)
    return sorted(set(hits))


def find_privacy_violations(text: str) -> List[str]:
    """Return any forbidden personal name leaks in public text."""
    low = text.lower()
    hits: List[str] = []
    for tok in FORBIDDEN_PERSONAL_NAME_TOKENS:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low):
            hits.append(tok)
    return sorted(set(hits))


def find_designer_speak_violations(text: str) -> List[str]:
    """Return any banned designer-speak clichés."""
    low = text.lower()
    return [phrase for phrase in FORBIDDEN_DESIGNER_SPEAK if phrase in low]
