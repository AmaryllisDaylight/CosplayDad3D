#!/usr/bin/env python3
"""
Sync @CosplayDad3D Model Catalog & PDF Build Guides to `pwa_public/`
====================================================================
Scans `!cosplaydad3d` (`04_MakerWorld_Models/`, `06_Parametric_Suites/`,
`07_Universal_Tabletop_Base_And_Tray_Suite/`, `08_Instagram_Advertising_And_MakerWorld_Funnel/`,
and `09_EmberStage_Studio_Lighting_Rig/`):
1. Copies official PDF Build Guides & ESP32 Firmware Reference PDFs into
   `pwa_public/files/guides/` (gitignored in repo, deployed to Firebase Hosting).
2. Writes `pwa_public/catalog.json` powering the live Model & Build Guide Finder,
   Ask-Modal autocomplete deflection, and Antigravity reply deep-links.

Usage:
    python scripts/sync_support_catalog.py
"""

from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root, find_workspace_root  # noqa: E402

PROFILE_URL = "https://makerworld.com/en/@cosplaydad3d"

# Canonical PDF Build Guides synced from Google Drive -> pwa_public/files/guides/
PDF_GUIDE_SPECS: List[Dict[str, Any]] = [
    {
        "id": "guide_mw60_std_build_bom",
        "slug": "MW_60_Flinns_Lantern_Build_Guide_And_BOM.pdf",
        "rel_src": "04_MakerWorld_Models/MW_60_Flinns_Lantern/MakerWorld_Ready/12_DOC_Complete_Build_Guide_And_BOM.pdf",
        "title": "MW_60 Flinn's Lantern (13.1\" Standard) — Complete Build Guide & BOM",
        "short_label": "📄 Standard Build Guide & BOM (PDF)",
        "category": "Flinn's Lantern (MW_60)",
        "model_codes": ["MW_60"],
        "summary": "Step-by-step assembly, 1.64mm zero-grid diffuser slicing, Ø6×3mm magnet orientation, and plug-and-play USB-C wiring.",
    },
    {
        "id": "guide_mw60_std_esp32",
        "slug": "MW_60_Flinns_Lantern_ESP32_Arduino_Code.pdf",
        "rel_src": "04_MakerWorld_Models/MW_60_Flinns_Lantern/MakerWorld_Ready/13_DOC_CopyPaste_ESP32_Arduino_Code.pdf",
        "title": "MW_60 Flinn's Lantern — Copy-Paste Sparkle Motion Mini ESP32 Code",
        "short_label": "💻 ESP32 Firmware & Pinout (PDF)",
        "category": "Flinn's Lantern (MW_60)",
        "model_codes": ["MW_60", "MW_60_XL"],
        "summary": "Ready-to-flash Arduino sketch for Adafruit Sparkle Motion Mini (#6160, Pad 33 5V data) with flame & arcane glow presets.",
    },
    {
        "id": "guide_mw60_xl_build_bom",
        "slug": "MW_60_Flinns_Lantern_XL_19in_Build_Guide_And_BOM.pdf",
        "rel_src": "04_MakerWorld_Models/MW_60_Flinns_Lantern_XL_19in/MakerWorld_Ready/12_DOC_Complete_Build_Guide_And_BOM.pdf",
        "title": "MW_60 XL Flinn's Lantern (19\" Grand Display) — Build Guide & BOM",
        "short_label": "📄 19\" XL Build Guide & BOM (PDF)",
        "category": "Flinn's Lantern (MW_60)",
        "model_codes": ["MW_60_XL"],
        "summary": "360° keyed vertical spigot assembly (LED_7), reinforced 6.8–8.0mm mullions, LED strip routing, and diffuser slicing.",
    },
    {
        "id": "guide_mw60_hook_install",
        "slug": "MW_60_Flinns_Lantern_Wall_Hook_Install_Guide.pdf",
        "rel_src": "04_MakerWorld_Models/MW_60_Flins_Lantern_Wall_Hook/MakerWorld_Ready/08_DOC_Wall_Hook_Install_Guide_And_BOM.pdf",
        "title": "MW_60 Flinn's Lantern Wall Sconce Hook — Mounting Guide & Hardware BOM",
        "short_label": "📄 Wall Hook Install Guide (PDF)",
        "category": "Flinn's Lantern (MW_60)",
        "model_codes": ["MW_60_HOOK", "MW_60", "MW_60_XL"],
        "summary": "Hidden slide-lock wall cleat installation, drywall anchor specs, hidden USB-C cable channel, and load-bearing print orientation.",
    },
    {
        "id": "guide_mw71_minibook",
        "slug": "MW_71_Mini_Book_Sticker_Cut_And_39STL_Guide.pdf",
        "rel_src": "04_MakerWorld_Models/MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite/MakerWorld_Ready/12_DOC_Sticker_Cut_Guide_And_39STL_Reference.pdf",
        "title": "MW_71 Parametric Mini Book Keychain & Shelf Suite — Sticker Cut & 39-STL Guide",
        "short_label": "📄 Sticker Cut & 39-STL Reference (PDF)",
        "category": "Tabletop & OpenSCAD",
        "model_codes": ["MW_71"],
        "summary": "Exact cover/spine sticker dimensions in mm & inches plus complete index of all 39 pre-sized keychain & shelf book STLs.",
    },
    {
        "id": "guide_emberstage_master",
        "slug": "EmberStage_Master_Studio_Build_Guide.pdf",
        "rel_src": "09_EmberStage_Studio_Lighting_Rig/05_Build_Guides_Word_And_PDF/EmberStage_Master_Studio_Build_Guide.pdf",
        "title": "EmberStage Automated Studio Rig — Master Pi 5 + OAK-D Build Guide",
        "short_label": "📄 Master Studio Build Guide (PDF)",
        "category": "EmberStage Studio Rig",
        "model_codes": ["EMBERSTAGE"],
        "summary": "Complete hardware BOM, Raspberry Pi 5 7\" touch console assembly, Luxonis OAK-D mounting, and automated capture setup.",
    },
    {
        "id": "guide_emberstage_lights",
        "slug": "EmberStage_SK6812_Lights_Build_Guide.pdf",
        "rel_src": "09_EmberStage_Studio_Lighting_Rig/05_Build_Guides_Word_And_PDF/EmberStage_SK6812_Lights_Build_Guide.pdf",
        "title": "EmberStage SK6812 RGBNW Softboxes & Weighted Rim Towers — Build Guide",
        "short_label": "📄 SK6812 Lights Build Guide (PDF)",
        "category": "EmberStage Studio Rig",
        "model_codes": ["EMBERSTAGE"],
        "summary": "3D-printed softbox & barn-door rim tower wiring, Sparkle Motion Mini #6160 snap-in bays, and power injection notes.",
    },
    {
        "id": "guide_emberstage_firmware",
        "slug": "EmberStage_ESP32_Firmware_Reference.pdf",
        "rel_src": "09_EmberStage_Studio_Lighting_Rig/05_Build_Guides_Word_And_PDF/EmberStage_ESP32_Firmware_Reference.pdf",
        "title": "EmberStage ESP32 Firmware Reference — SPI2_HOST DMA & 0xEC32 ESP-NOW Sync",
        "short_label": "💻 ESP32 DMA Firmware Reference (PDF)",
        "category": "EmberStage Studio Rig",
        "model_codes": ["EMBERSTAGE"],
        "summary": "Flicker-free SPI2_HOST 3.2MHz SK6812 driver, UDP port 21324 protocol, ArduinoOTA, and <2ms EmberCore prop sync.",
    },
    {
        "id": "guide_mw311a_rei_headset",
        "slug": "MW_311A_Rei_Interface_Headset_Build_Guide.pdf",
        "rel_src": "04_MakerWorld_Models/MW_311A_Evangelion_Rei_Interface_Headset/MakerWorld_Ready/10_DOC_Easy_Build_And_Clip_Guide.pdf",
        "title": "MW_311A Evangelion Rei Interface Headset — Easy Build & Hair-Clip Guide",
        "short_label": "📖 Rei Build & Hair-Clip Guide (PDF)",
        "category": "Masks, Props & Decor",
        "model_codes": ["MW_311", "MW_311A"],
        "summary": "Print tips for 3-Color AMS, Zero-Waste Color Split, and 1-Plate pairs plus 45mm alligator clip & 50mm French barrette mounting.",
    },
    {
        "id": "guide_mw311b_asuka_headset",
        "slug": "MW_311B_Asuka_Interface_Headset_Build_Guide.pdf",
        "rel_src": "04_MakerWorld_Models/MW_311B_Evangelion_Asuka_Interface_Headset/MakerWorld_Ready/10_DOC_Easy_Build_And_Clip_Guide.pdf",
        "title": "MW_311B Evangelion Asuka Interface Headset — Easy Build & Hair-Clip Guide",
        "short_label": "📖 Asuka Build & Hair-Clip Guide (PDF)",
        "category": "Masks, Props & Decor",
        "model_codes": ["MW_311", "MW_311B"],
        "summary": "Print tips for 2-Color AMS, Zero-Waste Color Split, and 1-Plate pairs plus 45mm alligator clip & 50mm French barrette mounting.",
    },
    {
        "id": "guide_mw312_rina_build_bom",
        "slug": "MW_312_Rina_Mask_Build_Guide_And_BOM.pdf",
        "rel_src": "04_MakerWorld_Models/MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask/MakerWorld_Ready/12_DOC_Rina_Mask_Build_Guide_And_BOM.pdf",
        "title": "MW_312 Rina-chan Board Cosplay Mask (Both Editions) — Step-by-Step Build Guide & BOM",
        "short_label": "📄 Dual-Edition Build Guide & BOM (PDF)",
        "category": "Masks, Props & Decor",
        "model_codes": ["MW_312"],
        "summary": "Plain-English LEGO-style build guide for BOTH the ~$15 Low-Tech Magnetic Quick-Swap mask and the 8-Inch 4:3 IPS LCD + Pi Zero 2 W edition.",
    },
    {
        "id": "guide_mw312_rina_16_faces",
        "slug": "MW_312_Rina_16_Faces_Printable_USLetter.pdf",
        "rel_src": "04_MakerWorld_Models/MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask/MakerWorld_Ready/13_DOC_Rina_16_Faces_Printable_USLetter.pdf",
        "title": "MW_312 Rina-chan Board — 16 Printable Character Faces (100% US Letter PDF)",
        "short_label": "🎭 16 Printable Character Faces (PDF)",
        "category": "Masks, Props & Decor",
        "model_codes": ["MW_312"],
        "summary": "16 exact 1:1 millimeter US Letter cardstock cut-out expressions with 50 mm scale check bar and see-through eye-cut guides.",
    },
    {
        "id": "guide_mw312_rina_pi_code",
        "slug": "MW_312_Rina_Pi_Zero_2W_Python_Code.pdf",
        "rel_src": "04_MakerWorld_Models/MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask/MakerWorld_Ready/15_DOC_Pi_Zero_2W_Python_Code.pdf",
        "title": "MW_312 Rina-chan Board — Copy-Paste Raspberry Pi Zero 2 W Python Face Switcher",
        "short_label": "💻 Pi Zero 2 W Python Code (PDF)",
        "category": "Masks, Props & Decor",
        "model_codes": ["MW_312"],
        "summary": "Pure-ASCII copy-paste Python switcher for the 8-inch LCD edition (4 earcup GPIO buttons + local Wi-Fi web remote, zero 3rd-party apps).",
    },
    {
        "id": "guide_mw305_caitlyn_build_bom",
        "slug": "MW_305_Caitlyn_Crystal_Rose_Rifle_Build_Guide_And_BOM.pdf",
        "rel_src": "04_MakerWorld_Models/MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle/08_Build_Guide/MW_305_Caitlyn_Crystal_Rose_Rifle_Build_Guide_And_BOM.pdf",
        "title": "MW_305 Prestige Select Crystal Rose Caitlyn Rifle (52.8\") — Illustrated Build Guide & BOM",
        "short_label": "📖 52.8\" Rifle Build Guide & BOM (PDF)",
        "category": "Masks, Props & Decor",
        "model_codes": ["MW_305"],
        "summary": "Step-by-step build guide, 7-filament BOM, 1/2\" aluminum/dowel spine rod specs, hex travel takedown joint & LED star wiring.",
    },
]


def _humanize_slug(raw: str) -> str:
    words = raw.replace("_", " ").strip().split()
    fixes = {
        "Embercore": "EmberCore",
        "Flinns": "Flinn's",
        "Flins": "Flinn's",
        "Xl": "XL",
        "19in": "19\" Grand Display",
        "4in1": "4-in-1",
        "Vrib": "V-Rib",
        "Worldtree": "World-Tree",
        "Scifi": "Sci-Fi",
        "Archdemon": "Arch-Demon",
        "Deathknight": "Death-Knight",
        "Hu": "Hu",
        "Tao": "Tao",
    }
    return " ".join(fixes.get(w.capitalize(), w) for w in words)


def _classify_mw_folder(folder_name: str) -> Dict[str, Any] | None:
    m = re.match(r"^(MW_\d+)([A-Z]*)_(.+)$", folder_name)
    if not m:
        return None
    base_num, lock_flags, slug = m.group(1).upper(), m.group(2).upper(), m.group(3)
    low = folder_name.lower()

    # Special multi-kit disambiguation for MW_60
    if folder_name == "MW_60_Flinns_Lantern":
        code = "MW_60"
        title = "Flinn's Lantern (13.1\" Standard Handheld)"
    elif folder_name == "MW_60_Flinns_Lantern_XL_19in":
        code = "MW_60_XL"
        title = "Flinn's Lantern XL (19\" Grand Display)"
    elif folder_name == "MW_60_Flins_Lantern_Wall_Hook":
        code = "MW_60_HOOK"
        title = "Flinn's Lantern Slide-Lock Wall Hook"
    else:
        code = base_num
        title = _humanize_slug(slug)

    if "MW_60" in base_num:
        return {
            "code": code,
            "title": title,
            "category": "Flinn's Lantern (MW_60)",
            "archetype": "lantern",
            "kb_thread_id": "kb_mw60_flinns_lantern_guide",
            "quick_specs": [
                "Diffusers: Slice at 0.41mm line width × 4 wall loops (1.64mm solid concentric walls) with 0% infill for zero shadow grid.",
                "USB-C & ESP32: ≥13.5–17.4mm pass-through fits overmolded USB-C cables & Adafruit Sparkle Motion Mini (#6160) with zero soldering.",
                "Standard fits 256×256×256mm Bambu plates (LED_1 ≤ 250mm); 19\" XL uses 360° keyed vertical spigot plugs on LED_7.",
            ],
        }

    if "mask" in low or "headpiece" in low:
        is_ember = "embercore" in low
        return {
            "code": code,
            "title": title,
            "category": "Masks, Props & Decor" if not is_ember else "EmberCore LED Armor",
            "archetype": "mask",
            "kb_thread_id": "kb_masks_helmets_wig_clasps",
            "quick_specs": [
                "Ergonomics: Contoured against adult cosplay head mannequin (145mm cheekbone reference width + foam liner allowance).",
                "Strap & Wig Mounting: Uses hidden interior strap bridges or flat Wig-Safe Clasp plates so 1-inch elastic slips cleanly under wigs.",
                "Scaling: Measure cheekbone-to-cheekbone width in mm and check the Armor & Mask Fit Calculator before slicing.",
            ],
        }

    if "pauldron" in low:
        is_ember = "embercore" in low
        return {
            "code": code,
            "title": title,
            "category": "EmberCore LED Armor" if is_ember else "Armor Sizing & Straps",
            "archetype": "pauldron",
            "kb_thread_id": "kb_bracer_pauldron_sizing_straps",
            "quick_specs": [
                "Default Adult Scale: 220mm span with ≥5.0mm pole-free 3D elliptical dome wall.",
                "Hidden Rigging: 3-point underside Footman-Bridge loops (26.0 × 3.6mm) for 1-inch (25.4mm) nylon webbing or elastic.",
                "Clean Variant: Includes both _StrapBridges_mm.stl (ready to rig) and _Clean_mm.stl (for custom Velcro/snap harnesses).",
            ],
        }

    if "bracer" in low or "greave" in low or "tasset" in low or "breastplate" in low or "loin_guard" in low:
        is_ember = "embercore" in low
        return {
            "code": code,
            "title": title,
            "category": "EmberCore LED Armor" if is_ember else "Armor Sizing & Straps",
            "archetype": "embercore_led" if is_ember else "bracer",
            "kb_thread_id": "kb_embercore_3layer_led_guide" if is_ember else "kb_bracer_pauldron_sizing_straps",
            "quick_specs": (
                [
                    "3-Layer Optical Stack: Outer openwork filigree shell + 0.8mm snap-in diffuser + 10mm air-gap LED backplate.",
                    "Wrist & Forearm Fit: 215mm tall with flared ≥62–65mm clear inner wrist opening and hidden 1-inch strap slots.",
                    "Electronics: Designed for 5V addressable WS2812B/SK6812 strips + Sparkle Motion Mini (#6160) or coin/USB power pack.",
                ]
                if is_ember
                else [
                    "Default Adult Fit (100%): 215mm tall, ≥62–65mm flared inner wrist opening, ≥5.0mm smooth anatomical inner shell.",
                    "Hidden 1-Inch Strap Slots: 4 recessed diamond-tip slots (27.8 × 3.8mm) on the inner rear flange.",
                    "Scaling Rule: 1-inch (25.4mm) webbing fits down to 92% uniform scale; below 90% scale, switch to 3/4-inch (19mm) elastic.",
                ]
            ),
        }

    if "embercore" in low:
        return {
            "code": code,
            "title": title,
            "category": "EmberCore LED Armor",
            "archetype": "embercore_led",
            "kb_thread_id": "kb_embercore_3layer_led_guide",
            "quick_specs": [
                "True Light-Passthrough Filigree: Complete through-holes engineered for internal addressable RGB/RGBNW LED illumination.",
                "Diffuser Tip: Print inner diffuser sleeves in translucent/white PLA or PETG with concentric walls and 0% sparse infill.",
                "Modular Collars: Staff tube segments use matched connection collars for multi-segment illuminated builds.",
            ],
        }

    if any(k in low for k in ("snowflake", "chainmail", "mini_book", "cradle")):
        return {
            "code": code,
            "title": title,
            "category": "Tabletop & OpenSCAD",
            "archetype": "tabletop_openscad",
            "kb_thread_id": "kb_openscad_parametric_suites",
            "quick_specs": [
                "Support-Free Print Orientation: Engineered to print flat on textured PEI plates with zero sacrificial supports.",
                "Customizable Sizing: Use MakerWorld's green Customize button or OpenSCAD Nightly (Manifold backend) for custom dimensions.",
                "Bambu AMS Ready: Clean layer/object color boundaries for crisp multi-color accents.",
            ],
        }

    return {
        "code": code,
        "title": title,
        "category": "Masks, Props & Decor",
        "archetype": "decor_figure",
        "kb_thread_id": "kb_shelf_dragons_props_printing",
        "quick_specs": [
            "Slicer Tip: Use 0.16mm Optimal or 0.12mm Fine layer height with Arachne wall generator and 3 wall loops for crisp sculpt detail.",
            "Shelf Perchers & Book Dragons: Check center-of-gravity seating on a flat shelf edge before scaling; add museum putty or felt pads if desired.",
            "Supports: Use Auto Tree (Slim) supports on build-plate-only overhangs where needed for clean underside removal.",
        ],
    }


SUITE_MODELS: List[Dict[str, Any]] = [
    {
        "code": "TABLETOP_01",
        "folder": "01_Universal_Miniature_Bases",
        "title": "Universal Miniature Bases Generator (15–170mm)",
        "category": "Tabletop & OpenSCAD",
        "archetype": "tabletop_openscad",
        "kb_thread_id": "kb_openscad_parametric_suites",
        "default_url": "https://makerworld.com/en/models/3713706-universal-miniature-bases-generator-15-170mm",
        "quick_specs": [
            "Shapes & Sizes: Round, Oval, Square, Rectangular & Hex wargaming bases from 15mm to 170mm.",
            "Magnet & Coin Weight Pockets: Built-in underside pockets for Ø6×2mm / Ø5×2mm magnets (+0.15mm press-fit clearance) & US Penny weights.",
            "Zero Supports: Chamfered magnet ceilings print flat on the plate with 100% clean bridging.",
        ],
    },
    {
        "code": "TABLETOP_02",
        "folder": "02_Parametric_Movement_Trays",
        "title": "Parametric Wargaming Movement Trays (Grid & Staggered)",
        "category": "Tabletop & OpenSCAD",
        "archetype": "tabletop_openscad",
        "kb_thread_id": "kb_openscad_parametric_suites",
        "default_url": PROFILE_URL,
        "quick_specs": [
            "Formations: Rank-and-file grids (5×2, 5×4, custom) and staggered skirmish contour trays.",
            "Clearance: Default +0.35mm socket slip-fit so painted base rims drop in and lift out smoothly without scraping.",
            "Magnetized Transport: Optional magnet holes centered under every socket for steel sheet / Magna-Rack storage.",
        ],
    },
    {
        "code": "TABLETOP_03",
        "folder": "03_Base_Size_Converters",
        "title": "Snap-Fit Miniature Base Size Converters (15–160mm)",
        "category": "Tabletop & OpenSCAD",
        "archetype": "tabletop_openscad",
        "kb_thread_id": "kb_openscad_parametric_suites",
        "default_url": "https://makerworld.com/en/models/3714660-parametric-miniature-base-size-converters-rings",
        "quick_specs": [
            "Non-Destructive Rebasing: Convert 25mm → 28.5mm, 25mm → 32mm, Round → Square, or any custom pair without ripping painted minis off.",
            "Snap-Ring Retention: Tuned flex relief cuts hold beveled wargaming bases flush.",
            "Fine Tolerance Tuning: Adjust inner diameter tolerance slider in ±0.05mm steps for third-party resin bases.",
        ],
    },
    {
        "code": "TABLETOP_04",
        "folder": "04_Display_Plinths_And_Flight_Stands",
        "title": "Display Plinths, Nameplate Pedestals & Flight Stands",
        "category": "Tabletop & OpenSCAD",
        "archetype": "tabletop_openscad",
        "kb_thread_id": "kb_openscad_parametric_suites",
        "default_url": PROFILE_URL,
        "quick_specs": [
            "Competition Plinths: Recessed top socket or flush display top with customizable engraved front nameplate.",
            "Curved Flight Stems: Support-free aerodynamic flight arcs keyed for standard infantry & skimmer Pegs.",
        ],
    },
    {
        "code": "HYPE_CHAIN",
        "folder": "Hype_Chain_Bail",
        "title": "Custom Word Hype Chain & 40 Sports/Tailgate Medallions",
        "category": "Tabletop & OpenSCAD",
        "archetype": "parametric_chain",
        "kb_thread_id": "kb_openscad_parametric_suites",
        "default_url": PROFILE_URL,
        "quick_specs": [
            "Snap-Fit Chain Links: Print flat in batches with zero supports; twist-snap open gap links assemble in seconds.",
            "2-Color Bambu AMS: Raised team text & emblem reliefs color-swap cleanly at a single Z-layer height (works even on single-extruder pause!).",
        ],
    },
    {
        "code": "EMBERSTAGE",
        "folder": "09_EmberStage_Studio_Lighting_Rig",
        "title": "EmberStage Pi 5 + OAK-D + SK6812 Automated Studio Rig",
        "category": "EmberStage Studio Rig",
        "archetype": "emberstage",
        "kb_thread_id": "kb_emberstage_studio_rig_overview",
        "default_url": PROFILE_URL,
        "quick_specs": [
            "Controller Standard: Adafruit Sparkle Motion Mini (#6160, ESP32-U4WDH) with 5V level-shifted data on Pad 33 & 4A USB-C fuse.",
            "Zero Wi-Fi Flicker: Uses hardware SPI2_HOST DMA @ 3.2 MHz so live port 21324 UDP lighting & OTA never glitch SK6812 RGBNW strips.",
            "Prop Halo Sync: 0xEC32 ESP-NOW broadcasts live studio palette to wearable EmberCore props in <2ms.",
        ],
    },
]


def sync_catalog() -> Dict[str, Any]:
    ws_root = find_workspace_root()
    drive_root = find_drive_root()
    pwa_dir = ws_root / "pwa_public"
    guides_out_dir = pwa_dir / "files" / "guides"
    guides_out_dir.mkdir(parents=True, exist_ok=True)

    # Load live MakerWorld URLs registry if present
    live_links_path = drive_root / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
    live_map: Dict[str, str] = {}
    if live_links_path.exists():
        try:
            raw_ll = json.loads(live_links_path.read_text(encoding="utf-8"))
            for folder_key, info in (raw_ll.get("models") or {}).items():
                if info.get("url"):
                    live_map[folder_key] = info["url"]
                if info.get("short_id") and info.get("url"):
                    live_map[info["short_id"]] = info["url"]
        except Exception as exc:
            print(f"[WARN] Could not parse live_makerworld_links.json: {exc}")

    # 1. Sync PDF Build Guides
    synced_guides: List[Dict[str, Any]] = []
    guides_by_code: Dict[str, List[Dict[str, str]]] = {}

    for g in PDF_GUIDE_SPECS:
        src = drive_root / Path(g["rel_src"])
        dst = guides_out_dir / g["slug"]
        if src.exists():
            shutil.copy2(src, dst)
        if dst.exists():
            size_kb = round(dst.stat().st_size / 1024, 1)
            pdf_url = f"/files/guides/{g['slug']}"
            entry = {
                "id": g["id"],
                "title": g["title"],
                "short_label": g["short_label"],
                "category": g["category"],
                "model_codes": g["model_codes"],
                "pdf_url": pdf_url,
                "size_kb": size_kb,
                "summary": g["summary"],
            }
            synced_guides.append(entry)
            for mc in g["model_codes"]:
                guides_by_code.setdefault(mc, []).append(
                    {"label": g["short_label"], "url": pdf_url, "title": g["title"]}
                )
        else:
            print(f"[WARN] Missing PDF source: {src}")

    # 2. Build searchable model catalog
    models: List[Dict[str, Any]] = []

    # Featured suites first
    for s in SUITE_MODELS:
        code = s["code"]
        url = live_map.get(s["folder"]) or live_map.get(code) or s["default_url"]
        models.append(
            {
                "code": code,
                "folder": s["folder"],
                "title": s["title"],
                "display": f"{code.replace('_', ' ')} — {s['title']}",
                "category": s["category"],
                "archetype": s["archetype"],
                "makerworld_url": url,
                "has_direct_mw_url": url != PROFILE_URL,
                "kb_thread_id": s["kb_thread_id"],
                "guide_pdfs": guides_by_code.get(code, []),
                "quick_specs": s["quick_specs"],
                "featured": True,
            }
        )

    # Scan MW_01..MW_99+ folders
    mw_root = drive_root / "04_MakerWorld_Models"
    if mw_root.exists():
        for d in sorted(mw_root.iterdir()):
            if not d.is_dir() or d.name.startswith("_"):
                continue
            info = _classify_mw_folder(d.name)
            if not info:
                continue
            code = info["code"]
            has_mwr = (d / "MakerWorld_Ready").exists()
            is_locked_approved = bool(re.match(r"^MW_\d+A", d.name))
            url = live_map.get(d.name) or live_map.get(code) or PROFILE_URL
            models.append(
                {
                    "code": code,
                    "folder": d.name,
                    "title": info["title"],
                    "display": f"{code} — {info['title']}",
                    "category": info["category"],
                    "archetype": info["archetype"],
                    "makerworld_url": url,
                    "has_direct_mw_url": url != PROFILE_URL,
                    "kb_thread_id": info["kb_thread_id"],
                    "guide_pdfs": guides_by_code.get(code, []),
                    "quick_specs": info["quick_specs"],
                    "featured": has_mwr or is_locked_approved or code.startswith("MW_60"),
                }
            )

    catalog = {
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "profile_url": PROFILE_URL,
        "guides": synced_guides,
        "models": models,
    }
    out_json = pwa_dir / "catalog.json"
    out_json.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✅ Synced {len(synced_guides)} PDF Build Guides -> {guides_out_dir}")
    print(f"✅ Wrote {len(models)} searchable models -> {out_json}")
    return catalog


if __name__ == "__main__":
    sync_catalog()
