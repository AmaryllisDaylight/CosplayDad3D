#!/usr/bin/env python3
r"""
@CosplayDad3D — MakerWorld_Primed/ Packaging Engine (Zero-Fake Stage-1 Kit Builder)
===================================================================================
Builds a complete, upload-ready `MakerWorld_Primed/` package inside any procedural
cosplay accessory character folder (`MW_101`–`MW_117+`) so the model can be promoted
to `MakerWorld_Ready/` and published in 60 seconds the instant real physical print
photos arrive.

HONESTY & SAFETY GUARDRAILS:
  - NEVER creates `MakerWorld_Ready/` (strictly reserved for real-printed kits).
  - NEVER creates `Instagram_Ready/` render-spam folders.
  - NEVER edits existing `.stl`, `.3mf`, `ACCESSORY_MANIFEST.json`,
    `MODEL_LISTING.md`, or `07_Real_Print_Photos/` files.
  - ONLY writes outputs inside `<char_dir>/MakerWorld_Primed/`.
  - All CAD showcase slides are explicitly badged:
        "3D CAD PREVIEW  •  100% PARAMETRIC FDM"
    with zero text overlapping geometry and zero `rembg` sticker cutouts.

Usage:
  python scripts/build_makerworld_primed.py --target MW_106 C001
  python scripts/build_makerworld_primed.py --top25
  python scripts/build_makerworld_primed.py --series MW_106
"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Word (.docx)
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

# PDF (ReportLab)
from reportlab.lib import colors as rl_colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Local workspace helper
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
import path_config  # noqa: E402


# ---------------------------------------------------------------------------
# Constants, Typography & Studio Palette
# ---------------------------------------------------------------------------

FONT_BAHNSCHRIFT = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_SEGOE = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEGOE_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SEGOE_SEMI = r"C:\Windows\Fonts\seguisb.ttf"
FONT_CONSOLA = r"C:\Windows\Fonts\consola.ttf"

SLIDE_W = 2400
SLIDE_H = 1800

# @CosplayDad3D Charcoal & Gold Studio Palette
C_BG_TOP = (17, 22, 31)
C_BG_BOT = (10, 13, 19)
C_CARD = (20, 26, 37)
C_CARD_INNER = (16, 21, 30)
C_BORDER = (48, 59, 77)
C_GOLD = (232, 179, 86)
C_GOLD_BRIGHT = (246, 206, 126)
C_GOLD_DIM = (140, 108, 52)
C_EMERALD = (20, 202, 118)
C_EMERALD_DARK = (7, 26, 16)
C_WHITE = (248, 250, 252)
C_MUTED = (164, 176, 194)
C_SLATE_PILL = (31, 40, 56)

# Forbidden IP red-list terms (never permitted in titles, tags, or descriptions)
BANNED_IP_TOKENS = [
    "arcane",
    "netflix",
    "fortiche",
    "warhammer",
    "warhammer 40k",
    "40k",
    "age of sigmar",
    "citadel miniatures",
    "citadel paint",
    "space marine",
    "kill team",
    "necromunda",
    "horus heresy",
    "dungeons and dragons",
    "dnd",
    "battletech",
    "disney",
    "star wars",
    "marvel",
    "nintendo",
    "pokemon",
]

# Top-25 Flagship Viral Packs across portfolio (26 verified packs)
TOP25_FLAGSHIP_TARGETS: list[tuple[str, str]] = [
    # MW_101 Honkai: Star Rail (5)
    ("MW_101", "C001"),
    ("MW_101", "C002"),
    ("MW_101", "C003"),
    ("MW_101", "C010"),
    ("MW_101", "C012"),
    # MW_106 Blue Archive (4)
    ("MW_106", "C001"),
    ("MW_106", "C002"),
    ("MW_106", "C007"),
    ("MW_106", "C048"),
    # MW_114 Hollow Knight & Silksong (4)
    ("MW_114", "C001"),
    ("MW_114", "C002"),
    ("MW_114", "C003"),
    ("MW_114", "C004"),
    # MW_103 Zenless Zone Zero (3)
    ("MW_103", "C001"),
    ("MW_103", "C008"),
    ("MW_103", "C027"),
    # MW_102 Wuthering Waves (2)
    ("MW_102", "C001"),
    ("MW_102", "C002"),
    # MW_113 Hades II (2)
    ("MW_113", "C001"),
    ("MW_113", "C020"),
    # MW_112 Cyberpunk 2077 & The Witcher 3 (2)
    ("MW_112", "C001"),
    ("MW_112", "C007"),
    # MW_109 Clair Obscur: Expedition 33 (1)
    ("MW_109", "C001"),
    # MW_116 Touhou Project (1)
    ("MW_116", "C011"),
    # MW_117 Valve Classics — Half-Life 2 & Portal (2)
    ("MW_117", "C019"),
    ("MW_117", "C020"),
]


# ---------------------------------------------------------------------------
# Font Helpers
# ---------------------------------------------------------------------------

def load_din(size: int, weight: int = 700, width: int = 86) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_BAHNSCHRIFT, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def load_ui(size: int, bold: bool = False, semi: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_SEGOE_BOLD if bold else (FONT_SEGOE_SEMI if semi else FONT_SEGOE)
    return ImageFont.truetype(path, size)


_RL_FONTS_REGISTERED = False


def register_reportlab_fonts() -> None:
    global _RL_FONTS_REGISTERED
    if _RL_FONTS_REGISTERED:
        return
    pdfmetrics.registerFont(TTFont("SegoeUI", FONT_SEGOE))
    pdfmetrics.registerFont(TTFont("SegoeUI-Bold", FONT_SEGOE_BOLD))
    pdfmetrics.registerFont(TTFont("SegoeUI-Semi", FONT_SEGOE_SEMI))
    pdfmetrics.registerFont(TTFont("Consola", FONT_CONSOLA))
    pdfmetrics.registerFontFamily(
        "SegoeUI",
        normal="SegoeUI",
        bold="SegoeUI-Bold",
        italic="SegoeUI",
        boldItalic="SegoeUI-Bold",
    )
    _RL_FONTS_REGISTERED = True


# ---------------------------------------------------------------------------
# Data Extraction & Metadata Normalization
# ---------------------------------------------------------------------------

@dataclass
class BomItem:
    item: str
    qty: str
    used_on: list[str] = field(default_factory=list)
    search_terms: str = ""
    notes: str = ""


@dataclass
class PackContext:
    char_dir: Path
    out_dir: Path
    manifest: dict[str, Any]
    project_id: str
    series_code: str
    char_code: str
    slug: str
    character_full: str
    character_short: str
    game_specific: str
    game_short: str
    rights_holder: str
    ip_tier: str
    is_riot: bool
    ip_disclaimer: str
    blurb_plain: str
    total_unique_stls: int
    total_printed_pieces: int
    total_pla_g: float
    pieces: list[dict[str, Any]]
    curved_ids: list[str]
    flagged: list[dict[str, Any]]
    tmf_path: Path
    tmf_name: str
    tmf_size_kb: float
    layer_height_mm: float
    machine_str: str
    plates: list[dict[str, Any]]
    img_catalog: Path
    img_group_clay: Path
    img_heroes: Path
    img_plates_ref: Path | None
    titles: list[str]
    profile_name: str
    category_primary: str
    category_alt: str
    tags: list[str]
    bom: list[BomItem]
    has_halo: bool
    has_mask: bool
    has_dovetail: bool
    has_collar_clip: bool


def strip_md(text: str) -> str:
    t = re.sub(r"`([^`]+)`", r"\1", text)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"\*([^*]+)\*", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def pretty_part_name(stl_filename: str, part_id: str) -> str:
    """Turn MW101_C001_H01_Butterfly_DeathFlower_Chest_Brooch_x1_mm.stl into readable name."""
    stem = Path(stl_filename).stem
    # Remove prefix MWxxx_Cxxx_<ID>_
    m = re.match(r"^MW\d+_[A-Z]\d+_[A-Za-z0-9]+_(.+)$", stem)
    core = m.group(1) if m else stem
    core = re.sub(r"_x\d+_mm$", "", core, flags=re.I)
    core = re.sub(r"_mm$", "", core, flags=re.I)
    # Split CamelCase chunks gently while preserving acronyms like HEV, IPD, MW66, GLaDOS
    tokens = core.split("_")
    cleaned: list[str] = []
    for tok in tokens:
        if not tok:
            continue
        if tok in ("HEV", "GLaDOS", "MOLLE", "LED", "USB", "V", "A", "II", "III", "33", "S6"):
            cleaned.append(tok)
        elif re.match(r"^[A-Z][a-z]+[A-Z]", tok):
            # Split e.g. DeathFlower -> Death Flower, BackWaist -> Back Waist, TwinSpire -> Twin Spire
            parts = re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", tok)
            cleaned.extend(parts)
        else:
            cleaned.append(tok)
    return " ".join(cleaned).strip()


def resolve_specific_franchise(manifest: dict[str, Any]) -> tuple[str, str, str]:
    """Return (game_specific, game_short, rights_holder_clean) cleanly for combo series."""
    game = str(manifest.get("game", "")).strip()
    char = str(manifest.get("character", "")).strip()
    rights = str(manifest.get("rights_holder", "")).strip()
    sc = str(manifest.get("series_code", "")).strip()

    if sc == "MW_112":
        if "Cyberpunk" in char or "V (" in char or manifest.get("slug") == "V_Cyberpunk":
            return "Cyberpunk 2077", "Cyberpunk 2077", "CD Projekt Red"
        if "Witcher" in char or "Geralt" in char:
            return "The Witcher 3: Wild Hunt", "Witcher 3", "CD Projekt Red"
    if sc == "MW_117":
        if "Half-Life" in char or "Gordon" in char or "Alyx" in char:
            return "Half-Life 2", "Half-Life 2", "Valve"
        if "Portal" in char or "GLaDOS" in char or "Wheatley" in char:
            return "Portal / Portal 2", "Portal 2", "Valve"
        if "TF2" in char or "Team Fortress" in char:
            return "Team Fortress 2", "TF2", "Valve"
        if "Warframe" in char:
            return "Warframe", "Warframe", "Digital Extremes"
    if sc == "MW_114":
        if "Silksong" in char:
            return "Hollow Knight: Silksong", "Silksong", "Team Cherry"
        return "Hollow Knight", "Hollow Knight", "Team Cherry"
    if sc == "MW_113":
        if "Hades II" in char:
            return "Hades II", "Hades II", "Supergiant Games"
        return "Hades", "Hades", "Supergiant Games"

    short_map = {
        "Honkai: Star Rail": "HSR",
        "Blue Archive": "Blue Archive",
        "Zenless Zone Zero": "ZZZ",
        "Wuthering Waves": "WuWa",
        "Arknights & Arknights: Endfield": "Arknights",
        "Honkai Impact 3rd": "HI3",
        "Clair Obscur: Expedition 33": "Expedition 33",
        "Goddess of Victory: NIKKE": "NIKKE",
        "Azur Lane (Default Naval Uniforms Only)": "Azur Lane",
        "Azur Lane (Naval/Oath Default)": "Azur Lane",
        "Hollow Knight & Silksong": "Hollow Knight",
        "Limbus Company": "Limbus Co",
        "Touhou Project": "Touhou",
        "Warframe & Valve (TF2 / Portal)": "Warframe/Valve",
        "Valorant": "Valorant",
        "League of Legends (Game Canon)": "LoL",
        "League of Legends": "LoL",
    }
    return game, short_map.get(game, game), rights


def clean_character_short(character_full: str, slug: str) -> str:
    # Remove trailing parenthetical faction/game
    base = re.sub(r"\s*\([^)]*\)\s*$", "", character_full).strip()
    if base == "V":
        return "V (Cyberpunk 2077)"
    if base == "Cartethyia / Fleurdelys":
        return "Cartethyia & Fleurdelys"
    return base or slug.replace("_", " ")


def assert_ip_safe(text: str, context_label: str) -> None:
    low = text.lower()
    for banned in BANNED_IP_TOKENS:
        if re.search(rf"(?<![a-z0-9]){re.escape(banned)}(?![a-z0-9])", low):
            raise ValueError(f"Forbidden IP token '{banned}' detected in {context_label}: {text}")


def fit_50(candidate: str) -> str:
    s = re.sub(r"\s+", " ", candidate).strip()
    if len(s) <= 50:
        return s
    # Trim cleanly at word boundary
    cut = s[:50].rsplit(" ", 1)[0].rstrip(" -:&,|/")
    return cut


def build_seo_titles(
    project_id: str,
    char_short: str,
    game_specific: str,
    game_short: str,
    has_halo: bool,
    has_mask: bool,
    has_dovetail: bool,
) -> list[str]:
    """Generate 3 punchy <= 50 char MakerWorld SEO titles, verified IP-safe."""
    # Bespoke hand-tuned primary & alternates for flagship clarity, with dynamic fallback for any character
    overrides: dict[str, list[str]] = {
        "MW_101-C001": [
            "Castorice Cosplay Hardware Kit - Honkai Star Rail",
            "Castorice Brooch & Hairpin Cosplay Kit - HSR",
            "Amphoreus Castorice Full Cosplay Accessories Kit",
        ],
        "MW_101-C002": [
            "The Herta Witch Cosplay Hardware Kit - HSR",
            "The Herta Keyhole Brooch & Hat Cosplay Kit - HSR",
            "Genius Society The Herta Cosplay Accessories Kit",
        ],
        "MW_101-C003": [
            "Phainon Armor & Cosplay Hardware Kit - HSR",
            "Phainon Sunburst Pauldron & Cosplay Kit - HSR",
            "Amphoreus Phainon Full Cosplay Accessories Kit",
        ],
        "MW_101-C010": [
            "Kafka Glasses & Cosplay Hardware Kit - HSR",
            "Kafka Stellaron Hunter Cosplay Accessories - HSR",
            "Kafka Sunglasses Brooch & Belt Cosplay Kit - HSR",
        ],
        "MW_101-C012": [
            "Firefly Hairpin & Cosplay Hardware Kit - HSR",
            "Firefly Ribbon Crest & Brooch Cosplay Kit - HSR",
            "Penacony Firefly Complete Cosplay Accessories",
        ],
        "MW_106-C001": [
            "Shiroko Floating Halo & Cosplay Kit - Blue Archive",
            "Shiroko Crosshair Halo + Rod Clip - Blue Archive",
            "Abydos Shiroko Halo & Tactical Cosplay Kit",
        ],
        "MW_106-C002": [
            "Hoshino Floating Halo & Cosplay Kit - Blue Archive",
            "Hoshino Solar Halo + Headband Clip - Blue Archive",
            "Abydos Hoshino Halo & Shield Pin Cosplay Kit",
        ],
        "MW_106-C007": [
            "Mika Galaxy Halo & Cosplay Kit - Blue Archive",
            "Mika Floating Halo + Wing Hairpins - Blue Archive",
            "Trinity Mika Star Halo & Cosplay Accessories Kit",
        ],
        "MW_106-C048": [
            "Atsuko Halo & Mask Cosplay Kit - Blue Archive",
            "Atsuko Floating Halo & Ergonomic Mask - BA",
            "Arius Atsuko Rose Halo & Mask Cosplay Hardware",
        ],
        "MW_114-C001": [
            "Hornet Wearable Mask & Cosplay Kit - Silksong",
            "Hornet Ergonomic Cosplay Mask & Brooch - Silksong",
            "Silksong Hornet Twin-Spire Mask & Cloak Hardware",
        ],
        "MW_114-C002": [
            "The Knight Wearable Mask & Kit - Hollow Knight",
            "Hollow Knight Vessel Mask & Charm Cosplay Kit",
            "The Knight Ergonomic Mask & Cloak Hardware Kit",
        ],
        "MW_114-C003": [
            "Lace Wearable Mask & Cosplay Kit - Silksong",
            "Silksong Lace Crescent Mask & Brooch Cosplay Kit",
            "Lace Porcelain Mask & Pin Hardware - Silksong",
        ],
        "MW_114-C004": [
            "Grimm Wearable Mask & Cosplay Kit - Hollow Knight",
            "Troupe Master Grimm Mask & Collar Hardware Kit",
            "Hollow Knight Grimm Horned Mask & Brooch Kit",
        ],
        "MW_103-C001": [
            "Hoshimi Miyabi Armor & Cosplay Hardware Kit - ZZZ",
            "Miyabi Pauldron Bracer & Hairpin Kit - ZZZ",
            "Section 6 Miyabi Complete Cosplay Accessories",
        ],
        "MW_103-C008": [
            "Ellen Joe Shark Hairpin & Cosplay Kit - ZZZ",
            "Ellen Joe Maid Choker & Cosplay Hardware - ZZZ",
            "Victoria Housekeeping Ellen Joe Cosplay Kit",
        ],
        "MW_103-C027": [
            "Von Lycaon Visor & Cosplay Hardware Kit - ZZZ",
            "Von Lycaon Eyepatch & Belt Harness Kit - ZZZ",
            "Victoria Housekeeping Lycaon Cosplay Accessories",
        ],
        "MW_102-C001": [
            "Cartethyia Crown & Cosplay Kit - Wuthering Waves",
            "Cartethyia Fleurdelys Crown & Armor Kit - WuWa",
            "Rinascita Cartethyia Full Cosplay Accessories",
        ],
        "MW_102-C002": [
            "Shorekeeper Crown & Cosplay Kit - Wuthering Waves",
            "The Shorekeeper Veil Crown & Brooch Kit - WuWa",
            "Black Shores Shorekeeper Cosplay Accessories Kit",
        ],
        "MW_113-C001": [
            "Melinoe Laurel Crown & Cosplay Kit - Hades II",
            "Melinoe Moon Crown & Greave Armor Kit - Hades II",
            "Hades II Melinoe Complete Cosplay Hardware Pack",
        ],
        "MW_113-C020": [
            "Chronos Roman Halo-Crown & Kit - Hades II",
            "Chronos Clockwork Halo Crown Cosplay - Hades II",
            "Hades II Titan Chronos Crown & Armor Hardware",
        ],
        "MW_112-C001": [
            "V Cyberware & Cosplay Hardware Kit - Cyberpunk",
            "Cyberpunk 2077 V Jacket Collar & Cyberware Kit",
            "Samurai V Collar Deck & Ring Cosplay Hardware",
        ],
        "MW_112-C007": [
            "Geralt Wolf Medallion & Armor Kit - Witcher 3",
            "Witcher 3 Geralt Medallion Belt & Vial Holster",
            "Kaer Morhen Geralt Complete Cosplay Hardware Kit",
        ],
        "MW_109-C001": [
            "Maelle Expedition 33 Cosplay Hardware Kit",
            "Maelle Armband Brooch & Belt Kit - Expedition 33",
            "Clair Obscur Maelle Complete Cosplay Accessories",
        ],
        "MW_116-C011": [
            "Cirno Ice Wing Hub & Cosplay Kit - Touhou",
            "Cirno 6-Socket Crystal Wing Harness - Touhou",
            "Touhou Cirno Modular Ice Wing & Bow Cosplay Kit",
        ],
        "MW_117-C019": [
            "Gordon Freeman & Alyx Cosplay Kit - Half-Life 2",
            "Half-Life 2 HEV Lambda Chest & Glasses Cosplay",
            "Gordon Freeman HEV Crest & Black Mesa Badge Kit",
        ],
        "MW_117-C020": [
            "GLaDOS Wheatley & Companion Cube Cosplay Kit",
            "Portal 2 Companion Cube & GLaDOS Cosplay Pack",
            "Aperture Science GLaDOS Wheatley Cosplay Hardware",
        ],
    }

    if project_id in overrides:
        cands = overrides[project_id]
    else:
        base_name = char_short.split("(")[0].strip()
        hook = "Floating Halo & Kit" if has_halo else ("Wearable Mask & Kit" if has_mask else ("Wing Hub & Kit" if has_dovetail else "Cosplay Hardware Kit"))
        t1 = f"{base_name} {hook} - {game_short}"
        if len(t1) > 50:
            short_hook = "Halo & Kit" if has_halo else ("Mask & Kit" if has_mask else ("Wing Kit" if has_dovetail else "Cosplay Kit"))
            t1 = f"{base_name} {short_hook} - {game_short}"
        if len(t1) > 50:
            t1 = f"{base_name.split()[0]} {short_hook} - {game_short}"
        t2 = f"{base_name} Cosplay Accessories - {game_short}"
        if len(t2) > 50:
            t2 = f"{base_name} Cosplay Kit - {game_short}"
        cands = [
            fit_50(t1),
            fit_50(t2),
            fit_50(f"{base_name} Complete Cosplay Hardware Pack"),
        ]

    final: list[str] = []
    for t in cands:
        t_clean = fit_50(t)
        assert len(t_clean) <= 50, f"Title exceeds 50 chars ({len(t_clean)}): {t_clean}"
        assert_ip_safe(t_clean, f"{project_id} title")
        final.append(t_clean)
    return final


def build_ip_safe_tags(
    char_short: str,
    game_specific: str,
    game_short: str,
    has_halo: bool,
    has_mask: bool,
    has_dovetail: bool,
    curved_count: int,
    is_riot: bool,
) -> list[str]:
    tags: list[str] = [
        "cosplay",
        "cosplay accessories",
        "cosplay hardware",
        "3d printed cosplay",
        "cosplay prop",
        "parametric cad",
        "bambu lab",
        "easy print",
    ]

    # Add character + game tags cleanly (stripped of punctuation)
    for raw in [char_short, game_specific, game_short]:
        clean = re.sub(r"[^A-Za-z0-9\s\-]", " ", raw).strip().lower()
        clean = re.sub(r"\s+", " ", clean)
        if clean and len(clean) <= 28:
            tags.append(clean)
        # Also split multi-character names like "Gordon Freeman & Alyx Vance"
        for sub in re.split(r"\s*[/&]\s*", raw):
            sc = re.sub(r"[^A-Za-z0-9\s]", " ", sub).strip().lower()
            sc = re.sub(r"\s+", " ", sc)
            if 2 <= len(sc) <= 24:
                tags.append(sc)

    if has_halo:
        tags.extend(["cosplay halo", "floating halo", "headband clip", "acrylic rod halo"])
    if has_mask:
        tags.extend(["cosplay mask", "wearable mask", "ergonomic mask", "face mask"])
    if has_dovetail:
        tags.extend(["cosplay wings", "wing harness", "dovetail joint"])
    if curved_count > 0:
        tags.extend(["curved armor", "ergonomic cosplay"])
    tags.extend(["brooch", "hairpin", "buckle", "magnet mount", "cosplaydad3d"])
    if is_riot:
        tags.append("free fan art")

    # Deduplicate & enforce strict IP safety
    out: list[str] = []
    seen: set[str] = set()
    for t in tags:
        tl = t.strip().lower()
        if not tl or tl in seen:
            continue
        if any(re.search(rf"(?<![a-z0-9]){re.escape(b)}(?![a-z0-9])", tl) for b in BANNED_IP_TOKENS):
            continue
        seen.add(tl)
        out.append(tl)
    return out[:22]


def parse_hardware_bom(pieces: list[dict[str, Any]], has_halo: bool, has_mask: bool) -> list[BomItem]:
    """Deterministically extract exact cosplay hardware BOM counts from manifest pieces."""
    m8_count = 0
    m8_ids: list[str] = []
    m6_count = 0
    m6_ids: list[str] = []
    brooch_by_len: dict[int, tuple[int, list[str]]] = {}
    brooch_generic_qty = 0
    brooch_generic_ids: list[str] = []
    hairclip_qty = 0
    hairclip_ids: list[str] = []
    stitch_ids: list[str] = []
    strap_widths: dict[str, list[str]] = {}
    elastic_ids: list[str] = []
    jumpring_ids: list[str] = []
    keyring_ids: list[str] = []
    lanyard_ids: list[str] = []
    vial_ids: list[str] = []
    halo_ids: list[str] = []
    mask_ids: list[str] = []

    for pc in pieces:
        if pc.get("optional_clean"):
            continue
        pid = str(pc.get("id", ""))
        qty = int(pc.get("print_qty", 1) or 1)
        rig = str(pc.get("mount_rig", ""))
        rig_l = rig.lower()
        zone_l = str(pc.get("body_zone", "")).lower()

        # Ø8x2 / Ø8.2 magnets
        if re.search(r"ø\s*8(?:\.2|x2|\b)|8x2\s*mm.*magnet|8\.2\s*mm.*magnet", rig_l):
            mult = 2 if re.search(r"(?:2x|twin|dual)\s*(?:rear\s*)?(?:ø\s*8|magnet)", rig_l) else 1
            m8_count += qty * mult
            m8_ids.append(pid)

        # Ø6x2 / Ø6.2 magnets
        if re.search(r"ø\s*6(?:\.2|x2|\b)|6x2\s*mm.*magnet|6\.2\s*mm.*magnet", rig_l):
            mult = 2 if re.search(r"(?:2x|twin|dual)\s*(?:rear\s*)?(?:ø\s*6|6x2|6\.2)", rig_l) else 1
            m6_count += qty * mult
            m6_ids.append(pid)

        # Brooch pin bays
        if "brooch" in rig_l and ("pin" in rig_l or "bay" in rig_l):
            mult = 2 if re.search(r"2x\s+hidden\s+\d+\s*mm\s+brooch", rig_l) else 1
            mlen = re.search(r"(\d{2})\s*mm\s*brooch", rig_l)
            if mlen:
                bl = int(mlen.group(1))
                c, ids = brooch_by_len.get(bl, (0, []))
                ids.append(pid)
                brooch_by_len[bl] = (c + qty * mult, ids)
            else:
                brooch_generic_qty += qty * mult
                brooch_generic_ids.append(pid)

        # Hair clips / MW_66 bridges
        if any(k in rig_l for k in ["hair-clip", "wig-clip", "hat-clip", "alligator", "mw_66", "wig-safe"]):
            rig_no_mw = re.sub(r"mw_66", "standard", rig_l)
            m_n = re.search(
                r"(?:^|[\s+])(\d+)x?\s+(?:hidden\s+)?(?:underside\s+)?(?:standard\s+)?(?:hair-clip|wig-clip|hat-clip|wig-safe|alligator|clip/stitch|clip/brooch|headband)",
                rig_no_mw,
            )
            mult = int(m_n.group(1)) if m_n else 1
            mult = max(1, min(mult, 8))
            hairclip_qty += qty * mult
            hairclip_ids.append(pid)

        # Acrylic rod halo
        if "acrylic rod" in rig_l or "rod_socket" in rig_l or "headband c-" in rig_l:
            halo_ids.append(pid)

        # Mask temple elastic
        if "temple elastic" in rig_l or "cheek elastic" in rig_l or "mannequin" in zone_l:
            mask_ids.append(pid)

        # Stitch tunnels / sew eyelets
        if any(k in rig_l for k in ["stitch", "sew", "eyelet"]):
            if "keyring" not in rig_l and "jump-ring" not in rig_l:
                stitch_ids.append(pid)

        # Straps / webbing / belts / elastic
        if any(k in rig_l for k in ["webbing", "belt", "leather", "strap", "garter", "harness", "ribbon", "sash"]):
            if "elastic" in rig_l:
                elastic_ids.append(pid)
            else:
                mw = re.search(r"(\d{2}(?:-\d{2})?)\s*mm", rig_l)
                wlabel = f"{mw.group(1)} mm" if mw else ("25 mm (1 in)" if "1-inch" in rig_l else "20–25 mm")
                strap_widths.setdefault(wlabel, []).append(pid)
        elif "elastic" in rig_l:
            elastic_ids.append(pid)

        # Jump rings / chains
        if any(k in rig_l for k in ["jump-ring", "chain bail", "earring", "bow bail"]):
            jumpring_ids.append(pid)

        # Keyrings
        if "keyring" in rig_l:
            keyring_ids.append(pid)

        # Lanyard
        if "lanyard" in rig_l:
            lanyard_ids.append(pid)

        # Potion vials (Geralt)
        if "vial" in rig_l:
            vial_ids.append(pid)

    bom: list[BomItem] = []

    if has_halo or halo_ids:
        bom.append(
            BomItem(
                item="Clear Acrylic Rod (Ø3.0 mm × 150–250 mm)",
                qty="1 rod",
                used_on=sorted(set(halo_ids)),
                search_terms='3mm clear acrylic dowel rod',
                notes="Press-fits into 12° tilted Ø3.25 mm rod sockets on Halo & Headband Clip; secure with a drop of CA glue.",
            )
        )
        bom.append(
            BomItem(
                item="Thin Metal / Plastic Headband (10–12 mm wide)",
                qty="1 headband",
                used_on=sorted(set(halo_ids)),
                search_terms='10mm thin black cosplay headband',
                notes="Snaps cleanly into the 12 mm C-channel clip; weave into wig with bobby pins via twin Ø2.4 mm eyelets.",
            )
        )

    if has_mask or mask_ids:
        bom.append(
            BomItem(
                item="Woven Elastic Strap (10–12 mm wide, black/white)",
                qty="1 × 60 cm",
                used_on=sorted(set(mask_ids)),
                search_terms='10mm flat woven cosplay elastic band',
                notes="Threads cleanly through the twin underside temple/cheek elastic bridges (+2 genus lock, zero front poke).",
            )
        )
        bom.append(
            BomItem(
                item="Adhesive EVA / Neoprene Comfort Foam (2–3 mm)",
                qty="1 small strip",
                used_on=sorted(set(mask_ids)),
                search_terms='2mm adhesive EVA craft foam sheet',
                notes="Line the forehead & nose bridge inside the concave shell for all-day convention comfort.",
            )
        )

    if m8_count > 0:
        bom.append(
            BomItem(
                item="Neodymium Disc Magnets (Ø8 × 2 mm)",
                qty=f"{m8_count} pcs (or {m8_count * 2} for fabric sandwiching)",
                used_on=sorted(set(m8_ids)),
                search_terms='8x2mm neodymium disc magnets N52',
                notes="Seats flush into Ø8.2 mm rear pockets; double-check N/S polarity before gluing!",
            )
        )
    if m6_count > 0:
        bom.append(
            BomItem(
                item="Neodymium Disc Magnets (Ø6 × 2 mm)",
                qty=f"{m6_count} pcs (or {m6_count * 2} for fabric sandwiching)",
                used_on=sorted(set(m6_ids)),
                search_terms='6x2mm neodymium disc magnets N52',
                notes="Flush Ø6.2 mm rear pockets for lightweight trims, pins, and accent badges.",
            )
        )

    if brooch_by_len or brooch_generic_qty > 0:
        parts_desc = []
        all_bids: list[str] = list(brooch_generic_ids)
        total_b = brooch_generic_qty
        for bl in sorted(brooch_by_len):
            cnt, ids = brooch_by_len[bl]
            total_b += cnt
            all_bids.extend(ids)
            parts_desc.append(f"{cnt}× {bl} mm")
        if brooch_generic_qty:
            parts_desc.append(f"{brooch_generic_qty}× 25–30 mm")
        bom.append(
            BomItem(
                item="Flat-Back Metal Brooch Bar Pins (20–32 mm)",
                qty=f"{total_b} pcs ({', '.join(parts_desc)})",
                used_on=sorted(set(all_bids)),
                search_terms='25mm 30mm flat back brooch bar pins',
                notes="Drop into recessed rear pin bays and bond with E6000 or 2-part epoxy.",
            )
        )

    if hairclip_qty > 0:
        bom.append(
            BomItem(
                item="Metal Alligator / Snap Wig Hair Clips (8–10 mm × 40–45 mm)",
                qty=f"{max(2, hairclip_qty)} pcs",
                used_on=sorted(set(hairclip_ids)),
                search_terms='45mm flat single prong alligator hair clips',
                notes="Slides straight through hidden MW_66 underside hair-clip bridges without glue.",
            )
        )

    # Avoid duplicating mask temple/cheek elastic parts in general cosplay elastic row
    mask_id_set = set(mask_ids)
    elastic_ids_clean = [pid for pid in elastic_ids if pid not in mask_id_set]
    if elastic_ids_clean:
        bom.append(
            BomItem(
                item="Flat Woven Cosplay Elastic (10–18 mm wide)",
                qty="1–2 meters",
                used_on=sorted(set(elastic_ids_clean)),
                search_terms='12mm 15mm flat woven elastic band',
                notes="Loops through underside cuff, armband, choker, or greave strap bridges.",
            )
        )

    if strap_widths:
        w_summary = ", ".join(sorted(strap_widths.keys()))
        s_ids = sorted({pid for ids in strap_widths.values() for pid in ids})
        bom.append(
            BomItem(
                item=f"Nylon Webbing / Faux-Leather Straps ({w_summary})",
                qty="1–2 meters",
                used_on=s_ids,
                search_terms='25mm 1 inch nylon webbing cosplay leather strap',
                notes="Passes directly through beveled slip-on buckle slots and underside harness bridges.",
            )
        )

    if jumpring_ids:
        bom.append(
            BomItem(
                item="Metal Jump Rings (6–8 mm) & Pendant Chain",
                qty="10–15 rings",
                used_on=sorted(set(jumpring_ids)),
                search_terms='8mm stainless steel jump rings jewelry chain',
                notes="Connects reinforced top eyelets and hanging medallion/ribbon bails.",
            )
        )

    if keyring_ids:
        bom.append(
            BomItem(
                item="Split Keyrings / Lobster Clasps (25 mm)",
                qty=f"{len(set(keyring_ids)) * 2} pcs",
                used_on=sorted(set(keyring_ids)),
                search_terms='25mm split key ring lobster clasp',
                notes="Clips charms cleanly onto bags, belts, or costume loops.",
            )
        )

    if lanyard_ids:
        bom.append(
            BomItem(
                item="ID Badge Lanyard Clip (15–18 mm)",
                qty="1 pc",
                used_on=sorted(set(lanyard_ids)),
                search_terms='id badge lanyard clip 15mm',
                notes="Snaps into top 18 mm lanyard slot on ID badge holder.",
            )
        )

    if vial_ids:
        bom.append(
            BomItem(
                item="Mini Corked Glass Potion Vials (Ø20 mm neck)",
                qty="3 vials",
                used_on=sorted(set(vial_ids)),
                search_terms='20mm small glass potion vials cork',
                notes="Cradles snugly inside the Ø20 mm alchemy belt vial holsters.",
            )
        )

    if stitch_ids:
        bom.append(
            BomItem(
                item="Heavy Cosplay Upholstery Thread & Hand Needle",
                qty="1 spool",
                used_on=sorted(set(stitch_ids)),
                search_terms='heavy duty upholstery thread cosplay',
                notes="Tacks flush Z=0 recessed stitch tunnels invisibly to fabric collars & trims.",
            )
        )

    bom.append(
        BomItem(
            item="Gel Superglue (CA) or E6000 Adhesive",
            qty="1 tube",
            used_on=["All Magnet & Pin Bays"],
            search_terms='Loctite gel control super glue or E6000',
            notes="Scuff metal brooch backs and magnet rear faces with 220-grit sandpaper before bonding.",
        )
    )

    return bom


def extract_listing_blurb(char_dir: Path, manifest: dict[str, Any]) -> str:
    listing = char_dir / "MODEL_LISTING.md"
    if listing.exists():
        txt = listing.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"\n\n([^#\->|\n].+?)\n\n## ", txt, re.S)
        if m:
            return strip_md(m.group(1))
    return (
        f"Complete 100% scratch-built parametric cosplay accessory hardware kit for "
        f"{manifest.get('character', '')} ({manifest.get('game', '')}) with built-in hidden rear mounts."
    )


def find_char_dir(mw_root: Path, series_code: str, char_code: str) -> Path:
    sdirs = sorted([d for d in mw_root.iterdir() if d.is_dir() and d.name.startswith(series_code + "_")])
    if not sdirs:
        raise FileNotFoundError(f"Series directory not found for {series_code} in {mw_root}")
    sdir = sdirs[0]
    cdirs = sorted([d for d in sdir.iterdir() if d.is_dir() and d.name.startswith(char_code + "_")])
    if not cdirs:
        raise FileNotFoundError(f"Character directory not found for {series_code}/{char_code} in {sdir}")
    return cdirs[0]


def load_pack_context(char_dir: Path) -> PackContext:
    manifest_path = char_dir / "ACCESSORY_MANIFEST.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing ACCESSORY_MANIFEST.json in {char_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    rdir = char_dir / "07_Real_Print_Photos"
    img_catalog = next(rdir.glob("01_*Complete_Catalog_Proof.png"))
    img_group_clay = next(rdir.glob("02_*Group_Hero_Clay.png"))
    img_heroes = next(rdir.glob("05_*Bespoke_Heroes_Proof.png"))
    p04_list = list(rdir.glob("04_*Bambu_3MF_Plates_Layout.png"))
    img_plates_ref = p04_list[0] if p04_list else None

    tmf_dir = char_dir / "06_Bambu_3MF_Profile"
    tmf_path = next(tmf_dir.glob("*.3mf"))
    b3 = manifest.get("bambu_3mf_profile", {})
    plates = b3.get("plates", [])

    pieces = manifest.get("pieces", [])
    curved_ids = list(manifest.get("curved_hero_parts_mw99_style", []))
    flagged = list(manifest.get("flagged_complex_for_manual_sculpt", []))

    project_id = str(manifest.get("project_id", ""))
    series_code = str(manifest.get("series_code", ""))
    char_code = str(manifest.get("code", ""))
    slug = str(manifest.get("slug", char_dir.name))
    character_full = str(manifest.get("character", slug))
    character_short = clean_character_short(character_full, slug)
    game_specific, game_short, rights_holder = resolve_specific_franchise(manifest)
    ip_tier = str(manifest.get("ip_tier", "GREEN"))
    is_riot = (
        series_code in ("MW_107", "MW_108")
        or "riot" in rights_holder.lower()
        or ip_tier == "GREEN_FREE_ONLY"
    )
    ip_disclaimer = str(manifest.get("ip_disclaimer", "")).strip()
    blurb_plain = extract_listing_blurb(char_dir, manifest)

    all_text_lower = " ".join(
        [str(p.get("file", "")) + " " + str(p.get("mount_rig", "")) + " " + str(p.get("body_zone", "")) for p in pieces]
    ).lower()
    has_halo = ("acrylic rod" in all_text_lower) or ("halo" in all_text_lower and "headband" in all_text_lower)
    has_mask = ("mask" in all_text_lower and ("mannequin" in all_text_lower or "temple elastic" in all_text_lower or "cheek elastic" in all_text_lower))
    has_dovetail = "dovetail" in all_text_lower
    has_collar_clip = "pinch-clip" in all_text_lower or "u-clip" in all_text_lower

    titles = build_seo_titles(
        project_id, character_short, game_specific, game_short, has_halo, has_mask, has_dovetail
    )
    tags = build_ip_safe_tags(
        character_short, game_specific, game_short, has_halo, has_mask, has_dovetail, len(curved_ids), is_riot
    )
    bom = parse_hardware_bom(pieces, has_halo, has_mask)

    n_plates = len(plates)
    lh = float(b3.get("layer_height_mm", 0.12) or 0.12)
    prof_name = fit_50(f"Complete {n_plates}-Plate Kit ({lh:.2f}mm • P2S/X1C/A1)")
    assert len(prof_name) <= 50

    category_primary = "Hobby & DIY > Props & Cosplays"
    category_alt = "Fashion > Costumes & Accessories"

    return PackContext(
        char_dir=char_dir,
        out_dir=char_dir / "MakerWorld_Primed",
        manifest=manifest,
        project_id=project_id,
        series_code=series_code,
        char_code=char_code,
        slug=slug,
        character_full=character_full,
        character_short=character_short,
        game_specific=game_specific,
        game_short=game_short,
        rights_holder=rights_holder,
        ip_tier=ip_tier,
        is_riot=is_riot,
        ip_disclaimer=ip_disclaimer,
        blurb_plain=blurb_plain,
        total_unique_stls=int(manifest.get("total_unique_stls", len(pieces))),
        total_printed_pieces=int(manifest.get("total_printed_pieces", sum(int(p.get("print_qty", 1)) for p in pieces))),
        total_pla_g=float(manifest.get("total_full_costume_pla_g", 0.0)),
        pieces=pieces,
        curved_ids=curved_ids,
        flagged=flagged,
        tmf_path=tmf_path,
        tmf_name=tmf_path.name,
        tmf_size_kb=float(b3.get("size_kb", round(tmf_path.stat().st_size / 1024.0, 1))),
        layer_height_mm=lh,
        machine_str=str(b3.get("machine", "Bambu Lab P2S / X1C / P1S / A1 (256x256x256 mm)")),
        plates=plates,
        img_catalog=img_catalog,
        img_group_clay=img_group_clay,
        img_heroes=img_heroes,
        img_plates_ref=img_plates_ref,
        titles=titles,
        profile_name=prof_name,
        category_primary=category_primary,
        category_alt=category_alt,
        tags=tags,
        bom=bom,
        has_halo=has_halo,
        has_mask=has_mask,
        has_dovetail=has_dovetail,
        has_collar_clip=has_collar_clip,
    )


# ---------------------------------------------------------------------------
# Studio Slide Renderer (`2400×1800` 4:3 — Charcoal & Gold Chrome, ZERO Overlap)
# ---------------------------------------------------------------------------

def make_studio_gradient(w: int, h: int) -> Image.Image:
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    radial = np.clip(1.0 - 0.35 * (xx * xx + (yy - 0.15) ** 2), 0.55, 1.0)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        base = C_BG_TOP[c] * (1.0 - yy) + C_BG_BOT[c] * yy
        arr[..., c] = np.clip(base * radial, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def fit_font_to_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_w: int,
    start_size: int,
    min_size: int = 24,
    din: bool = True,
    weight: int = 700,
    width: int = 86,
    bold: bool = False,
) -> ImageFont.FreeTypeFont:
    sz = start_size
    while sz >= min_size:
        f = load_din(sz, weight=weight, width=width) if din else load_ui(sz, bold=bold)
        bb = draw.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 2
    return load_din(min_size, weight=weight, width=width) if din else load_ui(min_size, bold=bold)


def truncate_text_to_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> str:
    if draw.textbbox((0, 0), text, font=font)[2] <= max_w:
        return text
    s = text
    while len(s) > 4:
        s = s[:-1]
        cand = s.rstrip(" ,;-•") + "…"
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            return cand
    return text[:4] + "…"


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int = 2) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
                if len(lines) >= max_lines:
                    lines[-1] = truncate_text_to_width(draw, lines[-1] + " " + w, font, max_w)
                    return lines
            cur = w
    if cur:
        lines.append(truncate_text_to_width(draw, cur, font, max_w))
    return lines[:max_lines]


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    text_color: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
    outline_w: int = 2,
    pad_x: int = 22,
    pad_y: int = 10,
    radius: int = 22,
) -> tuple[int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw = tw + pad_x * 2
    ph = th + pad_y * 2
    draw.rounded_rectangle(
        [x, y, x + pw, y + ph],
        radius=min(radius, ph // 2),
        fill=fill,
        outline=outline,
        width=outline_w if outline else 0,
    )
    tx = x + pad_x - bb[0]
    ty = y + pad_y - bb[1]
    draw.text((tx, ty), text, font=font, fill=text_color)
    return pw, ph


def hex_to_rgb(hx: str, fallback: tuple[int, int, int] = (200, 200, 210)) -> tuple[int, int, int]:
    h = hx.strip().lstrip("#")
    if len(h) == 6:
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except Exception:
            pass
    return fallback


def init_studio_slide(ctx: PackContext, headline: str, subheadline: str) -> tuple[Image.Image, ImageDraw.ImageDraw, tuple[int, int, int, int]]:
    """Create 2400x1800 canvas with @CosplayDad3D header/footer chrome and return safe viewport box (x0,y0,x1,y1)."""
    canvas = make_studio_gradient(SLIDE_W, SLIDE_H)
    draw = ImageDraw.Draw(canvas)

    margin_x = 110
    content_w = SLIDE_W - margin_x * 2

    # Subtle outer gold micro-frame
    draw.rounded_rectangle([24, 24, SLIDE_W - 24, SLIDE_H - 24], radius=24, outline=(36, 44, 58), width=2)

    # Top-left honest CAD preview emerald pill
    f_badge = load_din(28, weight=700, width=88)
    draw_pill(
        draw,
        margin_x,
        52,
        "3D CAD PREVIEW  •  100% PARAMETRIC FDM",
        f_badge,
        fill=C_EMERALD,
        text_color=C_EMERALD_DARK,
        pad_x=24,
        pad_y=11,
    )

    # Top-right brand + model ID pill
    brand_txt = f"@COSPLAYDAD3D  •  {ctx.project_id}"
    f_brand = load_din(27, weight=700, width=88)
    bb_b = draw.textbbox((0, 0), brand_txt, font=f_brand)
    bw = (bb_b[2] - bb_b[0]) + 46
    draw_pill(
        draw,
        SLIDE_W - margin_x - bw,
        52,
        brand_txt,
        f_brand,
        fill=(22, 28, 40),
        text_color=C_GOLD_BRIGHT,
        outline=C_GOLD_DIM,
        outline_w=2,
        pad_x=23,
        pad_y=11,
    )

    # Main headline (pure white bold condensed)
    f_head = fit_font_to_width(draw, headline, content_w, start_size=84, min_size=46, din=True, weight=700, width=85)
    bb_h = draw.textbbox((0, 0), headline, font=f_head)
    draw.text((margin_x - bb_h[0], 116 - bb_h[1]), headline, font=f_head, fill=C_WHITE)

    # Subheadline (warm amber-gold)
    f_sub = fit_font_to_width(draw, subheadline, content_w, start_size=36, min_size=22, din=True, weight=600, width=90)
    bb_s = draw.textbbox((0, 0), subheadline, font=f_sub)
    draw.text((margin_x - bb_s[0], 210 - bb_s[1]), subheadline, font=f_sub, fill=C_GOLD)

    # Crisp gold accent divider below header
    draw.line([(margin_x, 268), (SLIDE_W - margin_x, 268)], fill=(54, 64, 82), width=2)
    draw.line([(margin_x, 268), (margin_x + 360, 268)], fill=C_GOLD, width=3)

    # Bottom footer divider + telemetry strip
    draw.line([(margin_x, 1672), (SLIDE_W - margin_x, 1672)], fill=(45, 55, 72), width=2)

    f_chip = load_din(26, weight=700, width=88)
    chips = [
        f"{ctx.total_unique_stls} UNIQUE STLs",
        f"{ctx.total_printed_pieces} PRINTED PCS",
        f"~{ctx.total_pla_g:.1f}g PLA",
        f"{len(ctx.plates)} BAMBU PLATES",
        "0/0/0/0 WATERTIGHT",
        "ZERO TRIPO 3D",
    ]
    cx = margin_x
    cy = 1694
    for ch in chips:
        pw, _ = draw_pill(
            draw,
            cx,
            cy,
            ch,
            f_chip,
            fill=(24, 31, 44),
            text_color=C_WHITE,
            outline=(52, 64, 84),
            outline_w=1,
            pad_x=18,
            pad_y=10,
            radius=18,
        )
        cx += pw + 14

    # Right footer CTA pill
    r_txt = "PDF BUILD GUIDE & BOM INCLUDED"
    bb_r = draw.textbbox((0, 0), r_txt, font=f_chip)
    rw = (bb_r[2] - bb_r[0]) + 38
    draw_pill(
        draw,
        SLIDE_W - margin_x - rw,
        cy,
        r_txt,
        f_chip,
        fill=(18, 44, 34),
        text_color=C_EMERALD,
        outline=C_EMERALD,
        outline_w=2,
        pad_x=19,
        pad_y=10,
        radius=18,
    )

    viewport = (margin_x, 290, SLIDE_W - margin_x, 1650)
    return canvas, draw, viewport


def paste_fitted_in_card(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    src_im: Image.Image,
    box: tuple[int, int, int, int],
    card_fill: tuple[int, int, int] = (18, 22, 30),
    pad: int = 24,
    sharpen: bool = True,
) -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=card_fill, outline=C_BORDER, width=2)
    draw.line([(x0 + 28, y0 + 1), (x1 - 28, y0 + 1)], fill=C_GOLD_DIM, width=2)

    avail_w = (x1 - x0) - pad * 2
    avail_h = (y1 - y0) - pad * 2
    sw, sh = src_im.size
    scale = min(avail_w / sw, avail_h / sh)
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    resized = src_im.resize((nw, nh), Image.Resampling.LANCZOS)
    if sharpen:
        resized = resized.filter(ImageFilter.UnsharpMask(radius=1.0, percent=32, threshold=2))
    px = x0 + (x1 - x0 - nw) // 2
    py = y0 + (y1 - y0 - nh) // 2
    canvas.paste(resized, (px, py))


def render_slide_06_heroes(ctx: PackContext) -> Path:
    n_heroes = sum(1 for p in ctx.pieces if str(p.get("id", "")).upper().startswith("H"))
    headline = f"{ctx.character_short.upper()} — BESPOKE SCULPTED HEROES"
    sub = f"{ctx.game_specific.upper()}  •  {n_heroes} ORTHOGRAPHIC HERO STLs  •  {len(ctx.curved_ids)} CURVED ERGONOMIC PARTS  •  ZERO TRIPO 3D"
    canvas, draw, vp = init_studio_slide(ctx, headline, sub)

    src = Image.open(ctx.img_heroes).convert("RGB")
    # Sample corner pixel of hero proof board so bezel matches seamlessly
    bg_sample = src.getpixel((6, 6))
    paste_fitted_in_card(canvas, draw, src, vp, card_fill=bg_sample, pad=26, sharpen=True)

    out_path = ctx.out_dir / "06_CAD_Hero_Bespoke_Board_2400x1800.jpg"
    canvas.save(out_path, "JPEG", quality=94, subsampling=0)
    return out_path


def render_slide_07_catalog(ctx: PackContext) -> Path:
    headline = f"{ctx.character_short.upper()} — COMPLETE FRONT & REAR CATALOG"
    sub = f"{ctx.game_specific.upper()}  •  ALL {ctx.total_unique_stls} UNIQUE STLs ({ctx.total_printed_pieces} PRINTED PIECES)  •  BUILT-IN HIDDEN COSPLAY MOUNTS"
    canvas, draw, (x0, y0, x1, y1) = init_studio_slide(ctx, headline, sub)

    src = Image.open(ctx.img_catalog).convert("RGB")
    bg_sample = src.getpixel((6, 6))

    # Upper tier: full-width crisp catalog strip (height proportional to aspect ratio, capped cleanly)
    vw = x1 - x0
    sw, sh = src.size
    ideal_img_h = int(round((vw - 44) * (sh / sw)))
    upper_h = min(730, max(540, ideal_img_h + 44))
    upper_box = (x0, y0, x1, y0 + upper_h)
    paste_fitted_in_card(canvas, draw, src, upper_box, card_fill=bg_sample, pad=20, sharpen=True)

    # Lower tier: Sleek 2-column Part & Hidden Rear Mount Spec Grid
    ly0 = y0 + upper_h + 22
    ly1 = y1
    draw.rounded_rectangle([x0, ly0, x1, ly1], radius=22, fill=C_CARD, outline=C_BORDER, width=2)

    f_sec = load_din(26, weight=700, width=88)
    draw.text((x0 + 28, ly0 + 16), "COMPLETE DEDUPLICATED PARTS & BUILT-IN HIDDEN REAR COSPLAY MOUNTS", font=f_sec, fill=C_GOLD)
    draw.line([(x0 + 28, ly0 + 52), (x1 - 28, ly0 + 52)], fill=(45, 55, 72), width=1)

    pieces = ctx.pieces
    n_items = len(pieces)
    cols = 2 if n_items <= 12 else 3
    rows = max(1, math.ceil(n_items / cols))

    gx0, gy0 = x0 + 24, ly0 + 64
    gx1, gy1 = x1 - 24, ly1 - 18
    gap_x = 18
    gap_y = 10
    cell_w = (gx1 - gx0 - gap_x * (cols - 1)) // cols
    cell_h = (gy1 - gy0 - gap_y * (rows - 1)) // rows

    # Scale typography gracefully by row height
    dense = cell_h < 90
    f_id = load_din(22 if dense else 25, weight=700, width=88)
    f_name = load_ui(20 if dense else 23, bold=True)
    f_meta = load_ui(16 if dense else 19, bold=False)
    f_tag = load_din(18 if dense else 20, weight=700, width=88)

    for idx, pc in enumerate(pieces):
        r = idx // cols
        c = idx % cols
        cx0 = gx0 + c * (cell_w + gap_x)
        cy0 = gy0 + r * (cell_h + gap_y)
        cx1 = cx0 + cell_w
        cy1 = cy0 + cell_h

        is_curved = bool(pc.get("curved_mw99_style"))
        draw.rounded_rectangle(
            [cx0, cy0, cx1, cy1],
            radius=14,
            fill=(15, 20, 29),
            outline=C_GOLD_DIM if is_curved else (42, 52, 68),
            width=2 if is_curved else 1,
        )

        pid = str(pc.get("id", ""))
        qty = int(pc.get("print_qty", 1) or 1)
        pname = pretty_part_name(str(pc.get("file", "")), pid)
        dims = pc.get("dims_mm", [0, 0, 0])
        dim_s = f"{dims[0]:.0f}×{dims[1]:.0f}×{dims[2]:.0f}mm"
        mount = str(pc.get("mount_rig", ""))

        # Top row inside mini-card: [ID] Name ... [xQty] [CURVED/FLAT]
        pad_top = 8 if dense else 12
        pw_id, ph_id = draw_pill(
            draw,
            cx0 + 12,
            cy0 + pad_top,
            pid,
            f_id,
            fill=C_GOLD if pid.startswith("H") else (44, 56, 78),
            text_color=(12, 16, 22) if pid.startswith("H") else C_WHITE,
            pad_x=11,
            pad_y=4,
            radius=10,
        )

        # Right-side badges
        geom_txt = "CURVED" if is_curved else "FLAT Z=0"
        bb_g = draw.textbbox((0, 0), geom_txt, font=f_tag)
        gw = (bb_g[2] - bb_g[0]) + 18
        qty_txt = f"x{qty}"
        bb_q = draw.textbbox((0, 0), qty_txt, font=f_tag)
        qw = (bb_q[2] - bb_q[0]) + 18

        gx_pos = cx1 - 12 - gw
        qx_pos = gx_pos - 8 - qw
        draw_pill(
            draw,
            gx_pos,
            cy0 + pad_top + 1,
            geom_txt,
            f_tag,
            fill=(54, 41, 18) if is_curved else (14, 44, 32),
            text_color=C_GOLD_BRIGHT if is_curved else C_EMERALD,
            outline=C_GOLD if is_curved else C_EMERALD,
            outline_w=1,
            pad_x=9,
            pad_y=3,
            radius=9,
        )
        draw_pill(
            draw,
            qx_pos,
            cy0 + pad_top + 1,
            qty_txt,
            f_tag,
            fill=(30, 38, 52),
            text_color=C_WHITE,
            pad_x=9,
            pad_y=3,
            radius=9,
        )

        name_x = cx0 + 12 + pw_id + 12
        avail_name_w = max(80, qx_pos - name_x - 10)
        name_fit = truncate_text_to_width(draw, pname, f_name, avail_name_w)
        draw.text((name_x, cy0 + pad_top + 2), name_fit, font=f_name, fill=C_WHITE)

        # Line 2: Dimensions + Built-In Rear Mount
        meta_line = f"{dim_s}  •  {mount}"
        meta_y = cy0 + pad_top + ph_id + (6 if dense else 10)
        meta_fit = truncate_text_to_width(draw, meta_line, f_meta, cell_w - 28)
        draw.text((cx0 + 14, meta_y), meta_fit, font=f_meta, fill=C_MUTED)

    out_path = ctx.out_dir / "07_CAD_Complete_Catalog_2400x1800.jpg"
    canvas.save(out_path, "JPEG", quality=94, subsampling=0)
    return out_path


def render_slide_08_group_clay(ctx: PackContext) -> Path:
    headline = f"{ctx.character_short.upper()} — STUDIO CLAY FULL LINEUP"
    sub = f"{ctx.game_specific.upper()}  •  1:1 ADULT COSPLAY RELATIVE SCALE  •  BLENDER 5.2 CLAY PROOF  •  ZERO CLEAR RESIN"
    canvas, draw, vp = init_studio_slide(ctx, headline, sub)

    src = Image.open(ctx.img_group_clay).convert("RGB")
    arr = np.asarray(src, dtype=np.int16)
    # Sample 4 corners to get exact studio backdrop color
    corners = np.array([arr[4, 4], arr[4, -5], arr[-5, 4], arr[-5, -5]], dtype=np.int16)
    bg_rgb = tuple(int(v) for v in np.median(corners, axis=0))

    diff = np.abs(arr - np.array(bg_rgb, dtype=np.int16)).max(axis=2)
    mask = diff > 8
    ys, xs = np.where(mask)
    if len(xs) > 100:
        bx0, bx1 = int(xs.min()), int(xs.max())
        by0, by1 = int(ys.min()), int(ys.max())
        bw, bh = bx1 - bx0, by1 - by0
        pad_x = max(70, int(round(bw * 0.08)))
        pad_y = max(70, int(round(bh * 0.14)))
        cx0 = max(0, bx0 - pad_x)
        cy0 = max(0, by0 - pad_y)
        cx1 = min(src.width, bx1 + pad_x)
        cy1 = min(src.height, by1 + pad_y)
        cropped = src.crop((cx0, cy0, cx1, cy1))
    else:
        cropped = src

    paste_fitted_in_card(canvas, draw, cropped, vp, card_fill=bg_rgb, pad=28, sharpen=True)

    out_path = ctx.out_dir / "08_CAD_Group_Clay_Lineup_2400x1800.jpg"
    canvas.save(out_path, "JPEG", quality=94, subsampling=0)
    return out_path


def make_plate_grid_backdrop(size: int, accent_rgb: tuple[int, int, int]) -> Image.Image:
    lum = 0.299 * accent_rgb[0] + 0.587 * accent_rgb[1] + 0.114 * accent_rgb[2]
    if lum < 72:
        # Elevated graphite-slate PEI studio backdrop so dark obsidian/black filaments pop cleanly
        base_col = (54, 62, 76)
        major_col = (74, 86, 106)
        minor_col = (62, 72, 88)
        border_col = (94, 108, 132)
        label_col = (158, 172, 194)
    else:
        base_col = (22, 28, 39)
        major_col = (36, 46, 63)
        minor_col = (28, 36, 50)
        border_col = (56, 68, 90)
        label_col = (104, 118, 140)
    im = Image.new("RGB", (size, size), base_col)
    dr = ImageDraw.Draw(im)
    step = size / 16.0
    for i in range(1, 16):
        p = int(round(i * step))
        col = major_col if (i % 4 == 0) else minor_col
        dr.line([(p, 0), (p, size)], fill=col, width=1)
        dr.line([(0, p), (size, p)], fill=col, width=1)
    # Subtle inner build-plate border
    dr.rounded_rectangle([4, 4, size - 5, size - 5], radius=14, outline=border_col, width=2)
    # Tiny filament swatch dot in top-right corner of grid (never near center)
    dr.ellipse([size - 34, 14, size - 14, 34], fill=accent_rgb, outline=(230, 235, 245), width=2)
    f_tiny = load_din(18, weight=600, width=90)
    dr.text((14, size - 28), "256×256 mm PEI", font=f_tiny, fill=label_col)
    return im


def trim_rgba_smart(im: Image.Image, pad_frac: float = 0.08) -> Image.Image:
    alpha = np.asarray(im.getchannel("A"))
    ys, xs = np.where(alpha > 10)
    if len(xs) < 20:
        return im
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    side = max(x1 - x0, y1 - y0)
    pad = max(18, int(round(side * pad_frac)))
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    half = side // 2 + pad
    # Keep square crop centered cleanly on rendered geometry
    out_side = min(max(im.width, im.height), half * 2)
    crop_im = Image.new("RGBA", (out_side, out_side), (0, 0, 0, 0))
    src_x0 = cx - out_side // 2
    src_y0 = cy - out_side // 2
    crop_im.paste(im, (-src_x0, -src_y0), im)
    return crop_im


def render_slide_09_plates(ctx: PackContext) -> Path:
    n_plates = len(ctx.plates)
    headline = f"{ctx.character_short.upper()} — BAMBU STUDIO MULTI-PLATE .3MF"
    sub = f"{ctx.tmf_name}  •  {n_plates} PLATES  •  {ctx.layer_height_mm:.2f} mm LAYERS  •  P2S / X1C / P1S / A1 (256×256 mm)"
    canvas, draw, (x0, y0, x1, y1) = init_studio_slide(ctx, headline, sub)

    # Extract real Bambu Studio Metadata/plate_N.png directly from the .3mf!
    plate_imgs: dict[int, Image.Image] = {}
    with zipfile.ZipFile(ctx.tmf_path, "r") as zf:
        for pinfo in ctx.plates:
            pnum = int(pinfo.get("plate_num", 1))
            key = f"Metadata/plate_{pnum}.png"
            if key in zf.namelist():
                plate_imgs[pnum] = Image.open(io.BytesIO(zf.read(key))).convert("RGBA")

    vw = x1 - x0
    vh = y1 - y0

    if n_plates <= 3:
        # 1, 2, or 3 crisp vertical side-by-side studio cards
        cols = max(1, n_plates)
        gap = 26
        cw = (vw - gap * (cols - 1)) // cols
        if cols == 1:
            cw = min(1300, vw)
        start_x = x0 + (vw - (cw * cols + gap * (cols - 1))) // 2

        for idx, pinfo in enumerate(ctx.plates):
            pnum = int(pinfo.get("plate_num", idx + 1))
            cx0 = start_x + idx * (cw + gap)
            cy0 = y0
            cx1 = cx0 + cw
            cy1 = y1
            draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=C_CARD, outline=C_BORDER, width=2)
            draw.line([(cx0 + 24, cy0 + 1), (cx1 - 24, cy0 + 1)], fill=C_GOLD_DIM, width=3)

            f_pbadge = load_din(30, weight=700, width=88)
            f_pname = load_ui(25 if cols == 3 else 30, bold=True)
            f_stat = load_din(24 if cols == 3 else 28, weight=700, width=88)
            f_hex = load_ui(20, semi=True)

            col_hex = str(pinfo.get("filament_color", "#CBD5E1"))
            col_rgb = hex_to_rgb(col_hex)

            # Top header inside card
            pw_b, _ = draw_pill(
                draw,
                cx0 + 24,
                cy0 + 22,
                f"PLATE {pnum}",
                f_pbadge,
                fill=C_GOLD,
                text_color=(12, 16, 22),
                pad_x=20,
                pad_y=9,
                radius=14,
            )
            # Filament swatch pill top-right
            sw_txt = f"SLOT {pinfo.get('extruder_slot', 1)}  •  {col_hex.upper()}"
            bb_sw = draw.textbbox((0, 0), sw_txt, font=f_hex)
            sww = (bb_sw[2] - bb_sw[0]) + 54
            sx = cx1 - 24 - sww
            draw.rounded_rectangle([sx, cy0 + 24, cx1 - 24, cy0 + 66], radius=14, fill=(14, 18, 26), outline=(54, 65, 84), width=1)
            draw.ellipse([sx + 12, cy0 + 34, sx + 34, cy0 + 56], fill=col_rgb, outline=C_WHITE, width=1)
            draw.text((sx + 44, cy0 + 32), sw_txt, font=f_hex, fill=C_MUTED)

            # Plate title (up to 2 lines cleanly above plate preview)
            title_lines = wrap_lines(draw, str(pinfo.get("name", f"Plate {pnum}")), f_pname, cw - 48, max_lines=2)
            ty = cy0 + 86
            for ln in title_lines:
                draw.text((cx0 + 24, ty), ln, font=f_pname, fill=C_WHITE)
                ty += 34 if cols == 3 else 40

            # Center 3D Bambu Plate render on PEI grid pane (zero overlap!)
            pane_top = cy0 + 174
            pane_bot = cy1 - 168
            pane_side = min(cw - 48, pane_bot - pane_top)
            px0 = cx0 + (cw - pane_side) // 2
            py0 = pane_top + (pane_bot - pane_top - pane_side) // 2
            grid_bg = make_plate_grid_backdrop(pane_side, col_rgb)
            if pnum in plate_imgs:
                trimmed = trim_rgba_smart(plate_imgs[pnum], pad_frac=0.07)
                rsz = trimmed.resize((pane_side - 24, pane_side - 24), Image.Resampling.LANCZOS)
                grid_bg.paste(rsz, (12, 12), rsz)
            canvas.paste(grid_bg, (px0, py0))

            # Bottom badges row(s)
            obj_cnt = int(pinfo.get("object_count", 0))
            sup_cnt = int(pinfo.get("objects_with_supports", 0))
            pla_g = float(pinfo.get("est_pla_g", 0.0))

            sup_txt = "SUPPORTS: OFF" if sup_cnt == 0 else f"TREE AUTO ({sup_cnt} CURVED)"
            sup_fill = (14, 48, 34) if sup_cnt == 0 else (56, 41, 16)
            sup_fg = C_EMERALD if sup_cnt == 0 else C_GOLD_BRIGHT
            sup_out = C_EMERALD if sup_cnt == 0 else C_GOLD

            by_row1 = cy1 - 134
            by_row2 = cy1 - 74

            # Row 1: Object count + Est PLA
            obj_lbl = f"{obj_cnt} OBJECT" if obj_cnt == 1 else f"{obj_cnt} OBJECTS"
            pw1, _ = draw_pill(
                draw, cx0 + 24, by_row1, obj_lbl, f_stat,
                fill=(30, 39, 54), text_color=C_WHITE, outline=(62, 74, 96), outline_w=1, pad_x=18, pad_y=9, radius=14
            )
            draw_pill(
                draw, cx0 + 24 + pw1 + 14, by_row1, f"~{pla_g:.1f}g PLA", f_stat,
                fill=(30, 39, 54), text_color=C_GOLD_BRIGHT, outline=C_GOLD_DIM, outline_w=1, pad_x=18, pad_y=9, radius=14
            )
            # Row 2: Supports status pill
            draw_pill(
                draw, cx0 + 24, by_row2, sup_txt, f_stat,
                fill=sup_fill, text_color=sup_fg, outline=sup_out, outline_w=2, pad_x=20, pad_y=9, radius=14
            )
    else:
        # 4+ plates: 2x2 (for 4) or 3x2 (for 5-6) sleek horizontal split cards
        cols = 2 if n_plates <= 4 else 3
        rows = math.ceil(n_plates / cols)
        gap_x, gap_y = 24, 24
        cw = (vw - gap_x * (cols - 1)) // cols
        ch = (vh - gap_y * (rows - 1)) // rows

        for idx, pinfo in enumerate(ctx.plates):
            pnum = int(pinfo.get("plate_num", idx + 1))
            r = idx // cols
            c = idx % cols
            cx0 = x0 + c * (cw + gap_x)
            cy0 = y0 + r * (ch + gap_y)
            cx1 = cx0 + cw
            cy1 = cy0 + ch

            draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=C_CARD, outline=C_BORDER, width=2)
            draw.line([(cx0 + 24, cy0 + 1), (cx1 - 24, cy0 + 1)], fill=C_GOLD_DIM, width=3)

            col_hex = str(pinfo.get("filament_color", "#CBD5E1"))
            col_rgb = hex_to_rgb(col_hex)

            # Left square 3D Bambu plate pane
            pane_side = min(ch - 44, int(cw * 0.54))
            px0 = cx0 + 22
            py0 = cy0 + (ch - pane_side) // 2
            grid_bg = make_plate_grid_backdrop(pane_side, col_rgb)
            if pnum in plate_imgs:
                trimmed = trim_rgba_smart(plate_imgs[pnum], pad_frac=0.07)
                rsz = trimmed.resize((pane_side - 20, pane_side - 20), Image.Resampling.LANCZOS)
                grid_bg.paste(rsz, (10, 10), rsz)
            canvas.paste(grid_bg, (px0, py0))

            # Right specs stack
            rx = px0 + pane_side + 26
            rw = cx1 - rx - 22

            f_pbadge = load_din(30 if cols == 2 else 24, weight=700, width=88)
            f_pname = load_ui(27 if cols == 2 else 21, bold=True)
            f_stat = load_din(26 if cols == 2 else 20, weight=700, width=88)
            f_hex = load_ui(20 if cols == 2 else 17, semi=True)

            cur_y = cy0 + 30
            draw_pill(
                draw, rx, cur_y, f"PLATE {pnum}", f_pbadge,
                fill=C_GOLD, text_color=(12, 16, 22), pad_x=20, pad_y=9, radius=14
            )
            cur_y += 66

            # Swatch row
            draw.ellipse([rx, cur_y + 3, rx + 22, cur_y + 25], fill=col_rgb, outline=C_WHITE, width=1)
            draw.text((rx + 32, cur_y), f"Slot {pinfo.get('extruder_slot', 1)}  •  {col_hex.upper()}", font=f_hex, fill=C_MUTED)
            cur_y += 42

            # Title wrapped up to 3 lines
            lines = wrap_lines(draw, str(pinfo.get("name", f"Plate {pnum}")), f_pname, rw, max_lines=3)
            for ln in lines:
                draw.text((rx, cur_y), ln, font=f_pname, fill=C_WHITE)
                cur_y += 36 if cols == 2 else 28
            cur_y += 22

            # Telemetry pills stacked cleanly
            obj_cnt = int(pinfo.get("object_count", 0))
            sup_cnt = int(pinfo.get("objects_with_supports", 0))
            pla_g = float(pinfo.get("est_pla_g", 0.0))

            obj_lbl = f"{obj_cnt} OBJECT" if obj_cnt == 1 else f"{obj_cnt} OBJECTS"
            pw1, ph1 = draw_pill(
                draw, rx, cur_y, obj_lbl, f_stat,
                fill=(30, 39, 54), text_color=C_WHITE, outline=(62, 74, 96), outline_w=1, pad_x=18, pad_y=9, radius=14
            )
            draw_pill(
                draw, rx + pw1 + 12, cur_y, f"~{pla_g:.1f}g PLA", f_stat,
                fill=(30, 39, 54), text_color=C_GOLD_BRIGHT, outline=C_GOLD_DIM, outline_w=1, pad_x=18, pad_y=9, radius=14
            )
            cur_y += ph1 + 16

            sup_txt = "SUPPORTS: OFF" if sup_cnt == 0 else f"TREE AUTO ({sup_cnt} CURVED)"
            sup_fill = (14, 48, 34) if sup_cnt == 0 else (56, 41, 16)
            sup_fg = C_EMERALD if sup_cnt == 0 else C_GOLD_BRIGHT
            sup_out = C_EMERALD if sup_cnt == 0 else C_GOLD
            draw_pill(
                draw, rx, cur_y, sup_txt, f_stat,
                fill=sup_fill, text_color=sup_fg, outline=sup_out, outline_w=2, pad_x=20, pad_y=9, radius=14
            )

    out_path = ctx.out_dir / "09_Bambu_P2S_Plate_Layout_2400x1800.jpg"
    canvas.save(out_path, "JPEG", quality=94, subsampling=0)
    return out_path


# ---------------------------------------------------------------------------
# Deliverable 1: `00_PRINT_AND_PHOTO_CHECKLIST.md`
# ---------------------------------------------------------------------------

def write_checklist_md(ctx: PackContext) -> Path:
    lines: list[str] = []
    lines.append(f"# {ctx.project_id} — {ctx.character_short} ({ctx.game_specific}) — Print & Photo Promotion Checklist")
    lines.append("")
    lines.append("> **STATUS: `MakerWorld_Primed/` (STAGE 1 — ZERO REAL PRINT PHOTOS YET)**")
    lines.append("> Everything needed to publish on MakerWorld in **60 seconds** is staged in this folder (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`, `06_`–`09_` honest `3D CAD Preview` slides, and `10_DOC_Print_And_Mount_Guide_BOM.pdf`). **DO NOT create `MakerWorld_Ready/` or publish to MakerWorld until physical test-print photos are captured for Slots 01–05 below!**")
    lines.append("")

    if ctx.is_riot:
        lines.append("> **RIOT GAMES LEGAL JIBBER JABBER GUARDRAIL (`GREEN_FREE_ONLY`)**: 100% FREE Non-Commercial fan cosplay download ONLY. **DO NOT enroll in MakerWorld Exclusive Model Program or commercial points!** Original PC Game Canon ONLY — zero streaming/TV tie-in marks.")
        lines.append("")

    lines.append("## 1. Kit Print & Profile Snapshot")
    lines.append("")
    lines.append(f"- **Project ID**: `{ctx.project_id}`")
    lines.append(f"- **Character / Franchise**: **{ctx.character_full}** — *{ctx.game_specific}* (`{ctx.rights_holder}` · IP Tier: `{ctx.ip_tier}`)")
    lines.append(f"- **Deduplicated Unique STLs**: `{ctx.total_unique_stls}` files (`{ctx.total_printed_pieces}` total printed pieces)")
    lines.append(f"- **Total Estimated Filament**: `~{ctx.total_pla_g:.1f} g` PLA")
    lines.append(f"- **Bambu Studio `.3mf` Profile**: `../06_Bambu_3MF_Profile/{ctx.tmf_name}` (`{len(ctx.plates)}` plates · `{ctx.layer_height_mm:.2f} mm` layers · `{ctx.tmf_size_kb:.1f} KB` · CLI-verified)")
    lines.append(f"- **Printer Compatibility**: `{ctx.machine_str}`")
    lines.append(f"- **Curved Ergonomic Heroes**: `{len(ctx.curved_ids)}` (`{', '.join(ctx.curved_ids) if ctx.curved_ids else 'None'}`)")
    lines.append(f"- **AIGC Declaration**: **`NO`** (100% Scratch-Built Parametric Python CAD — ZERO Tripo 3D, ZERO AI meshes)")
    lines.append("")

    lines.append("## 2. Plate-by-Plate Test-Print Verification Checklist")
    lines.append("")
    lines.append("| Done | Plate | Plate Title | Filament Slot | Objects | Supports | Est. PLA |")
    lines.append("| :-: | :-: | :--- | :-: | :-: | :--- | :-: |")
    for p in ctx.plates:
        sup = "**OFF (0)**" if int(p.get("objects_with_supports", 0)) == 0 else f"**Tree Auto** ({p['objects_with_supports']} curved, build plate only)"
        lines.append(
            f"| [ ] | **Plate {p['plate_num']}** | {p['name']} | Slot {p.get('extruder_slot',1)} (`{p.get('filament_color','')}`) | `{p['object_count']}` | {sup} | `~{float(p['est_pla_g']):.1f} g` |"
        )
    lines.append("")

    lines.append("### Critical Print Orientation & Support Rules")
    lines.append("- [ ] **Flat Hardware (`Z = 0`)**: Print flat directly on Bambu Textured PEI, `0.12 mm` (or `0.16 mm`) layers, `3` walls, `15%` Gyroid, Arachne wall generator, **Supports OFF**.")
    if ctx.curved_ids:
        lines.append(f"- [ ] **Curved Body-Contoured Heroes ({', '.join(ctx.curved_ids)})**: Keep pre-oriented **Face-UP (`+Z`)** so ZERO supports ever scar the sculpted show face! Enable **Tree (Auto) · On build plate only** + `5 mm` outer brim.")
    if ctx.has_halo:
        lines.append("- [ ] **Floating Halo & Headband Rod Clip**: Print flat with **Supports OFF**, **`100%` infill / `4` walls** (PLA+ or PETG recommended for spring grip). Test-fit `Ø3.0 mm` clear acrylic rod into the `Ø3.25 mm` sockets.")
    if ctx.has_mask:
        lines.append("- [ ] **Adult Wearable Ergonomic Mask (`IPD = 64 mm`)**: Print **Face-UP** (`0.16 mm`, `3` walls, `15%` Gyroid, Tree Auto build plate only). Confirm zero support scarring on front shell, clean underside temple elastic bridges, and comfortable eye sightlines.")
    if ctx.has_dovetail:
        lines.append("- [ ] **Precision Dovetail Assembly (`0.21 mm/side` clearance)**: Dry-fit all crystal wing tenons into the 6-socket harness hub before gluing or painting.")
    if ctx.has_collar_clip:
        lines.append("- [ ] **Click-In Collar Spring U-Clip**: Print flat on plate at **`100%` infill / `4` walls** (PETG or PLA+ for spring flex) and verify crisp snap retention into collar pinch-clip slots.")
    lines.append("- [ ] **Post-Print Mount Check**: Dry-fit rear magnets (`Ø8×2 mm` / `Ø6×2 mm`), brooch bar-pins, hair clips, and strap pass-through slots before photographing.")
    lines.append("")

    lines.append("## 3. Exact 5 Real-Print Photo Slots Required to Promote `MakerWorld_Primed/` → `MakerWorld_Ready/`")
    lines.append("")
    lines.append("Shoot crisp, well-lit studio photographs on clean dark cloth / Bambu PEI build plate (zero blurry phone shots!) and drop raw files into `07_Real_Print_Photos/` (or `01_Inbox_Drop/`):")
    lines.append("")
    lines.append("| Done | Target File in `MakerWorld_Ready/` | Aspect / Size | MakerWorld Upload Slot | Strict Photo Rules |")
    lines.append("| :-: | :--- | :-: | :--- | :--- |")
    lines.append("| [ ] | **`01_Cover_Web_4x3_2400x1800.jpg`** | `4:3` (`2400×1800`) | Step 2 → `* Web/App cover 4:3` | Finished real physical print hero layout (studio retouch + title/badge overlay added upon promotion) |")
    lines.append("| [ ] | **`02_Cover_App_3x4_1800x2400.jpg`** | `3:4` (`1800×2400`) | Step 2 → `App cover 3:4` | Vertical mobile hero crop of real physical print with full margins (never clip outer parts) |")
    lines.append("| [ ] | **`03_RealLife_Hero_Shot_4x3.jpg`** | `4:3` (`2400×1800`) | Step 2 → `* Real life photos` (#1) | **100% UN-ANNOTATED REAL CAMERA PHOTO** — ZERO text, lines, badges, or background swaps! |")
    lines.append("| [ ] | **`04_Bambu_PEI_BuildPlate_4x3.jpg`** | `4:3` (`2400×1800`) | Step 2 → `* Real life photos` (#2) **AND** Step 3 `.3mf` Cover | **100% UN-ANNOTATED REAL CAMERA PHOTO** of freshly printed parts sitting directly on Bambu Textured PEI plate! |")
    lines.append("| [ ] | **`05_Rear_Mount_And_Wear_Detail_4x3.jpg`** | `4:3` (`2400×1800`) | Step 2 → `* Real life photos` (#3) | **100% UN-ANNOTATED REAL CAMERA PHOTO** flipping hero parts over to show hidden magnet pockets, brooch bays, hair-clip bridges, or in-wear test fit! |")
    lines.append("")

    lines.append("## 4. Physical Cosplay Hardware BOM (Non-Affiliate)")
    lines.append("")
    lines.append("| Ready | Hardware Item | Qty | Used On | Search Terms | Mounting Note |")
    lines.append("| :-: | :--- | :--- | :--- | :--- | :--- |")
    for item in ctx.bom:
        lines.append(f"| [ ] | **{item.item}** | {item.qty} | `{', '.join(item.used_on)}` | `{item.search_terms}` | {item.notes} |")
    lines.append("")

    if ctx.flagged:
        lines.append("## 5. Flagged Complex Organic Items (Intentionally Excluded — Zero Tripo 3D)")
        lines.append("")
        for fl in ctx.flagged:
            lines.append(f"- **`{fl.get('flag_id')}` — {fl.get('name')} (`{fl.get('print_qty', 1)}x`)**: {fl.get('reason')}")
        lines.append("")

    lines.append("## 6. 60-Second Promotion Workflow (`MakerWorld_Primed/` → `MakerWorld_Ready/`)")
    lines.append("1. Print the `.3mf` plates above and confirm all hidden rear mounts & clearances fit cleanly.")
    lines.append("2. Capture the **5 real-print photos** listed in Section 3 (keep `03_`–`05_` 100% un-annotated!).")
    lines.append("3. Create `MakerWorld_Ready/` with `01_`–`05_` real-print photos, copy `00_MAKERWORLD_UPLOAD_ANSWERS.docx`, `06_`–`09_` CAD preview slides, and `10_DOC_Print_And_Mount_Guide_BOM.pdf` straight from `MakerWorld_Primed/`.")
    lines.append("4. Open `00_MAKERWORLD_UPLOAD_ANSWERS.docx` side-by-side with MakerWorld, paste Title, Tags, Description, `.3mf`, and Documentation PDF, and hit **Publish**!")
    lines.append("5. Run `python c:\\P\\CosplayDad3D\\scripts\\stamp_makerworld_url.py` with the live MakerWorld URL.")
    lines.append("")

    out_path = ctx.out_dir / "00_PRINT_AND_PHOTO_CHECKLIST.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# Deliverable 2: `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (python-docx)
# ---------------------------------------------------------------------------

def set_cell_shading(cell: Any, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell: Any, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def add_callout_box(doc: Document, title: str, body_lines: list[str], fill_hex: str, border_hex: str, title_rgb: RGBColor) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, fill_hex)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>'
        f'</w:tcBorders>'
    )
    tc_pr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    r_t = p.add_run(title)
    r_t.bold = True
    r_t.font.size = Pt(11)
    r_t.font.color.rgb = title_rgb
    for i, ln in enumerate(body_lines):
        pb = cell.add_paragraph()
        pb.paragraph_format.space_before = Pt(0)
        pb.paragraph_format.space_after = Pt(2 if i < len(body_lines) - 1 else 0)
        rb = pb.add_run(ln)
        rb.font.size = Pt(9.5)
        rb.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
    header_fill: str = "131A26",
) -> Any:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = tbl.rows[0].cells
    for idx, htxt in enumerate(headers):
        c = hdr_cells[idx]
        set_cell_shading(c, header_fill)
        set_cell_margins(c, top=75, bottom=75, left=85, right=85)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(htxt)
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xF6, 0xCE, 0x7E)

    for r_idx, rdata in enumerate(rows):
        row_cells = tbl.rows[r_idx + 1].cells
        bg = "F8FAFC" if (r_idx % 2 == 1) else "FFFFFF"
        for c_idx, val in enumerate(rdata):
            c = row_cells[c_idx]
            set_cell_shading(c, bg)
            set_cell_margins(c, top=60, bottom=60, left=85, right=85)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.size = Pt(8.5)
            if c_idx == 0:
                r.bold = True
            r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    if col_widths:
        for row in tbl.rows:
            for idx, w_in in enumerate(col_widths):
                row.cells[idx].width = Inches(w_in)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    return tbl


def add_kv_bullet(doc: Document, key: str, value: str, bold_val: bool = False) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(2)
    rk = p.add_run(f"{key}: ")
    rk.bold = True
    rk.font.size = Pt(9.5)
    rv = p.add_run(value)
    rv.bold = bold_val
    rv.font.size = Pt(9.5)


def write_upload_answers_docx(ctx: PackContext) -> Path:
    doc = Document()

    # Clean narrow margins so tables breathe generously
    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)

    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(9.5)
    normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    # Top studio banner
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.cell(0, 0)
    set_cell_shading(bc, "111827")
    set_cell_margins(bc, top=140, bottom=140, left=180, right=180)
    bp1 = bc.paragraphs[0]
    bp1.paragraph_format.space_before = Pt(0)
    bp1.paragraph_format.space_after = Pt(3)
    br1 = bp1.add_run(f"@COSPLAYDAD3D  •  MAKERWORLD UPLOAD ANSWERS ({ctx.project_id})")
    br1.bold = True
    br1.font.size = Pt(10)
    br1.font.color.rgb = RGBColor(0x14, 0xCA, 0x76)

    bp2 = bc.add_paragraph()
    bp2.paragraph_format.space_before = Pt(0)
    bp2.paragraph_format.space_after = Pt(3)
    br2 = bp2.add_run(f"{ctx.character_full} — {ctx.game_specific}")
    br2.bold = True
    br2.font.size = Pt(16)
    br2.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    bp3 = bc.add_paragraph()
    bp3.paragraph_format.space_before = Pt(0)
    bp3.paragraph_format.space_after = Pt(0)
    br3 = bp3.add_run(
        f"{ctx.total_unique_stls} Unique STLs  •  {ctx.total_printed_pieces} Printed Pieces  •  "
        f"~{ctx.total_pla_g:.1f}g PLA  •  {len(ctx.plates)} Bambu Plates ({ctx.layer_height_mm:.2f} mm)  •  100% Scratch Parametric CAD (AIGC = NO)"
    )
    br3.font.size = Pt(9.5)
    br3.font.color.rgb = RGBColor(0xE8, 0xB3, 0x56)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)

    # Stage 1 Primed Status Banner
    add_callout_box(
        doc,
        "MAKERWORLD PRIMED (STAGE 1) — AWAITING 5 REAL PRINT PHOTOS FOR SLOTS 01–05",
        [
            "This folder contains everything needed to publish in 60 seconds right after test printing.",
            "Do NOT upload CAD renders into MakerWorld's Web/App Cover (01–02) or Real Life Photos (03–05) slots! Follow 00_PRINT_AND_PHOTO_CHECKLIST.md to shoot 5 physical print photos and promote to MakerWorld_Ready/.",
        ],
        fill_hex="FEF9E7",
        border_hex="D97706",
        title_rgb=RGBColor(0x92, 0x40, 0x0E),
    )

    # ------------------------------------------------------------------
    # SECTION 1: Top Upload & Raw File Settings + AIGC = NO
    # ------------------------------------------------------------------
    doc.add_heading("Section 1 — Top Upload, Raw STL Files & AIGC Declaration", level=1)
    add_kv_bullet(doc, "Model Type Radio", "Original", bold_val=True)
    add_kv_bullet(
        doc,
        "Raw Model Files to Drag In",
        f"All {ctx.total_unique_stls} deduplicated watertight STL files inside ../05_Final_STL_Under500k/ (Note: \"100% scratch-built parametric Python CAD, 0/0/0/0 watertight 2-manifold, built-in hidden rear cosplay mounts\")",
    )
    add_kv_bullet(doc, "Open Source Checkbox", "UNCHECKED (Standard Digital File License protects CAD while allowing full free downloads)")
    add_kv_bullet(doc, "* Does this model include a Laser & Cut model?", "No", bold_val=True)
    add_kv_bullet(
        doc,
        "* AI-Generated (AIGC) Declaration",
        "NO — 100% Scratch-Built Parametric Python CAD (manifold3d, build123d, scipy, numpy). ZERO Tripo 3D, ZERO AI meshes, ZERO game asset rips!",
        bold_val=True,
    )

    # ------------------------------------------------------------------
    # SECTION 2: Exact File-by-File Upload Map
    # ------------------------------------------------------------------
    doc.add_heading("Section 2 — Exact File-by-File MakerWorld Upload Map", level=1)
    map_rows = [
        ["01_Cover_Web_4x3_2400x1800.jpg", "Step 2 → * Web/App cover 4:3", "PENDING REAL PRINT PHOTO (see Checklist)"],
        ["02_Cover_App_3x4_1800x2400.jpg", "Step 2 → App cover 3:4", "PENDING REAL PRINT PHOTO (see Checklist)"],
        ["03_RealLife_Hero_Shot_4x3.jpg", "Step 2 → * Real life photos (#1)", "PENDING — Clean un-annotated camera photo ONLY"],
        ["04_Bambu_PEI_BuildPlate_4x3.jpg", "Step 2 → * Real life photos (#2) & Step 3 Cover", "PENDING — Clean print-on-PEI photo ONLY"],
        ["05_Rear_Mount_And_Wear_Detail_4x3.jpg", "Step 2 → * Real life photos (#3)", "PENDING — Clean underside mount/wear photo ONLY"],
        ["06_CAD_Hero_Bespoke_Board_2400x1800.jpg", "Step 2 → Model Pictures (#2 swipe slide)", "READY NOW — Honest 3D CAD Preview"],
        ["07_CAD_Complete_Catalog_2400x1800.jpg", "Step 2 → Model Pictures (#3 swipe slide)", "READY NOW — Complete Front/Rear + Mount Specs"],
        ["08_CAD_Group_Clay_Lineup_2400x1800.jpg", "Step 2 → Model Pictures (#4 swipe slide)", "READY NOW — 1:1 Adult Scale Clay Lineup"],
        ["09_Bambu_P2S_Plate_Layout_2400x1800.jpg", "Step 2 → Model Pictures (#5 swipe slide)", "READY NOW — Native Bambu Multi-Plate Layout"],
        ["10_DOC_Print_And_Mount_Guide_BOM.pdf", "Step 2 → Documentation (Assembly Guide)", "READY NOW — 4-Page Illustrated Print & BOM Guide"],
    ]
    add_styled_table(
        doc,
        ["File Name", "MakerWorld Form Slot", "Status & Purpose"],
        map_rows,
        col_widths=[2.55, 2.35, 2.3],
    )

    # ------------------------------------------------------------------
    # SECTION 3: Model Information, SEO Titles, Tags, License & Exclusive Guardrail
    # ------------------------------------------------------------------
    doc.add_heading("Section 3 — Model Information, IP-Safe Tags, License & Exclusive Guardrail", level=1)

    p_tit = doc.add_paragraph()
    p_tit.paragraph_format.space_after = Pt(2)
    r_tl = p_tit.add_run("* Model Name (STRICT 50-CHARACTER LIMIT — Pick Option 1 Recommended):")
    r_tl.bold = True

    for idx, t in enumerate(ctx.titles, 1):
        tag_lbl = "RECOMMENDED" if idx == 1 else f"ALT {idx - 1}"
        add_kv_bullet(doc, f"Option {idx} ({tag_lbl}) [{len(t)}/50 chars]", t, bold_val=(idx == 1))

    add_kv_bullet(doc, "* Category (Primary)", ctx.category_primary, bold_val=True)
    add_kv_bullet(doc, "Category (Secondary Alt)", ctx.category_alt)

    tags_csv = ", ".join(ctx.tags)
    assert_ip_safe(tags_csv, f"{ctx.project_id} tags_csv")
    add_kv_bullet(doc, f"Tags ({len(ctx.tags)}/50 — 100% IP-Safe, Zero Forbidden Marks)", tags_csv)

    # License block
    add_kv_bullet(doc, "* License", "Standard Digital File License", bold_val=True)
    add_kv_bullet(doc, "  • Allow adaptations of your work to be shared?", "No")
    add_kv_bullet(doc, "  • Allow commercial uses of your work?", "No")
    add_kv_bullet(doc, "  • Allow sharing or redistributing of your work or its derivatives?", "No")
    add_kv_bullet(doc, "  • Is this model supported only for printing through Bambu Handy?", "No (CRITICAL: must be No so PC Bambu Studio users can slice/print!)")
    add_kv_bullet(doc, "* Visibility", "Public", bold_val=True)

    # Exclusive Program & IP Guardrail Box
    if ctx.is_riot:
        add_callout_box(
            doc,
            "MANDATORY RIOT LEGAL JIBBER JABBER GUARDRAIL — DO NOT ENROLL IN EXCLUSIVE PROGRAM!",
            [
                f"Rights Holder: {ctx.rights_holder} | IP Tier: {ctx.ip_tier}",
                "Join Exclusive Model Program → OFF / UNCHECKED (MANDATORY!).",
                "Riot Games Legal Jibber Jabber permits 100% FREE non-commercial fan cosplay downloads ONLY — zero paywalls, zero commercial resale, and DO NOT enroll in Exclusive/commercial payout programs!",
                "Original PC Game Canon ONLY — ZERO third-party streaming/TV tie-in titles or tags.",
            ],
            fill_hex="FEE2E2",
            border_hex="DC2626",
            title_rgb=RGBColor(0x99, 0x1B, 0x1B),
        )
    else:
        add_callout_box(
            doc,
            "EXCLUSIVE MODEL PROGRAM & AIGC GUARDRAIL (AIGC = NO • FAN-IP SAFE DEFAULT)",
            [
                f"AIGC Declaration: NO — 100% hand-coded scratch parametric Python CAD (ZERO Tripo 3D, ZERO AI meshes, ZERO game rips).",
                f"Rights Holder: {ctx.rights_holder} (IP Tier: {ctx.ip_tier}).",
                "Recommended Setting: Join Exclusive Model Program → OFF (Standard Public Free Download under Standard Digital File License). While the CAD is 100% scratch-built with zero AI geometry, leaving third-party fan-IP cosplay kits on Standard Public ensures 100% compliance with publisher non-commercial fan-art guidelines with ZERO point-clawback risk while earning full normal download & Boost points!",
            ],
            fill_hex="ECFDF5",
            border_hex="059669",
            title_rgb=RGBColor(0x06, 0x5F, 0x46),
        )

    # ------------------------------------------------------------------
    # SECTION 4: Rich-Text Copy-Paste `* Description` + Boost Me Copy
    # ------------------------------------------------------------------
    doc.add_heading("Section 4 — Rich-Text Copy-Paste Model Description", level=1)
    p_sc = doc.add_paragraph("--- START COPY ---")
    p_sc.runs[0].bold = True
    p_sc.runs[0].font.color.rgb = RGBColor(0x05, 0x96, 0x69)

    # Copyable Description Content
    h_hook = doc.add_heading(f"{ctx.character_full} — Complete 3D Printable Cosplay Hardware Kit ({ctx.game_specific})", level=2)
    h_hook.paragraph_format.space_before = Pt(4)

    p_intro = doc.add_paragraph()
    r_b = p_intro.add_run("PDF PRINT & MOUNT GUIDE + FULL HARDWARE BOM INCLUDED! ")
    r_b.bold = True
    p_intro.add_run(
        f"Download the illustrated 4-page PDF guide in the Documentation section below. "
        f"{ctx.blurb_plain}"
    )

    p_why = doc.add_paragraph()
    p_why.add_run("Built from scratch in pure parametric Python CAD by ").bold = False
    r_cd = p_why.add_run("@CosplayDad3D")
    r_cd.bold = True
    p_why.add_run(
        f" (100% solid FDM, ZERO Tripo 3D, ZERO AI meshes, ZERO clear resin, ZERO game asset rips). "
        f"Every single one of the {ctx.total_unique_stls} deduplicated STL files is audited 100% watertight 2-manifold "
        f"(open=0, nonmanifold=0, degenerate=0, flipped=0) and engineered with real hidden rear cosplay mounts — "
        f"so you never ruin a sculpted front face with ugly hot-glue blobs!"
    )

    doc.add_heading(f"What's Included ({ctx.total_unique_stls} Unique STLs → {ctx.total_printed_pieces} Total Pieces · ~{ctx.total_pla_g:.1f}g PLA)", level=3)
    part_rows: list[list[str]] = []
    for pc in ctx.pieces:
        pid = str(pc.get("id", ""))
        pname = pretty_part_name(str(pc.get("file", "")), pid)
        qty = f"{int(pc.get('print_qty', 1))}x"
        geom = "Curved (Face-UP)" if pc.get("curved_mw99_style") else "Flat (Z=0)"
        dims = pc.get("dims_mm", [0, 0, 0])
        dim_s = f"{dims[0]:.1f} × {dims[1]:.1f} × {dims[2]:.1f}"
        zone = str(pc.get("body_zone", ""))
        mount = str(pc.get("mount_rig", ""))
        part_rows.append([pid, pname, qty, geom, dim_s, zone, mount])

    add_styled_table(
        doc,
        ["ID", "Part Name", "Qty", "Geometry", "Dims (mm)", "Body Zone", "Built-In Hidden Rear Mount"],
        part_rows,
        col_widths=[0.48, 1.45, 0.38, 0.85, 0.95, 1.05, 2.04],
    )

    doc.add_heading("Built-In Hidden Rear Cosplay Mounts & Easy Painting", level=3)
    add_kv_bullet(doc, "Hidden Rear Attachment Hardware", "Recessed brooch bar-pin bays, flush Ø6×2 mm / Ø8×2 mm neodymium magnet pockets, zero-support Z=0 sew-in stitch tunnels, concealed underside hair-clip/strap bridges, and beveled webbing slots.")
    add_kv_bullet(doc, "Crisp Paint V-Grooves (Zero Clear Resin)", "Every gem facet, bevel, and filigree inlay is sculpted with crisp FDM-friendly paint channels so enamel/acrylic washes stay razor-clean without tricky resin curing.")
    if ctx.has_halo:
        add_kv_bullet(doc, "Floating Halo Acrylic Rod System", "Prints flat in one piece with a bottom-integrated Ø3.25 mm rod socket that mates directly with the snap-on 12 mm headband clip using a standard Ø3 mm clear acrylic rod!")
    if ctx.has_mask:
        add_kv_bullet(doc, "Adult Ergonomic Wearable Mask (IPD = 64 mm)", "Contoured to a 3D adult cosplay head mannequin with clean twin underside temple elastic bridges (+2 genus lock, 0.0 mm front poke) PLUS an optional clean smooth-back shell.")
    if ctx.has_dovetail:
        add_kv_bullet(doc, "Precision Modular Dovetails (0.21 mm/side)", "Pre-tuned Bambu slip-fit tolerances let you pack wings flat in a suitcase and slide-lock them at the convention.")

    doc.add_heading("Recommended Bambu Studio Print Settings", level=3)
    add_kv_bullet(doc, "Flat Hardware (Z = 0)", f"{ctx.layer_height_mm:.2f} mm (or 0.16 mm) layer height, 3 walls, 15% Gyroid infill, Arachne wall generator, Supports OFF. Looks amazing in Silk Gold, Silk Silver, or Matte PLA.")
    if ctx.curved_ids:
        add_kv_bullet(doc, f"Curved Ergonomic Parts ({', '.join(ctx.curved_ids)})", "Pre-oriented Face-UP (+Z) in the .3mf so ZERO supports touch the sculpted show face! Enable Tree (Auto) · On build plate only + 5 mm brim.")
    if ctx.has_halo or ctx.has_collar_clip:
        add_kv_bullet(doc, "Floating Halos & Click-In Clips", "Print flat on plate, Supports OFF, 100% infill / 4 walls (PLA+ or PETG recommended for spring grip and rod socket durability).")

    doc.add_heading("Cosplay Hardware BOM (Non-Affiliate)", level=3)
    bom_rows = [[b.item, b.qty, ", ".join(b.used_on), b.search_terms] for b in ctx.bom]
    add_styled_table(
        doc,
        ["Hardware Item", "Recommended Qty", "Used On", "Search Terms"],
        bom_rows,
        col_widths=[2.1, 1.35, 1.35, 2.4],
    )

    if ctx.flagged:
        doc.add_heading("Scope Transparency Note (Zero Tripo 3D)", level=3)
        for fl in ctx.flagged:
            add_kv_bullet(
                doc,
                f"Excluded Organic Item ({fl.get('name')})",
                f"{fl.get('reason')} Kept out intentionally to maintain 100% clean parametric CAD quality.",
            )

    doc.add_heading("Unofficial Fan-Made IP Safe-Harbor Notice", level=3)
    p_ip = doc.add_paragraph(ctx.ip_disclaimer)
    p_ip.paragraph_format.space_after = Pt(6)

    p_cta = doc.add_paragraph()
    p_cta.add_run("Building this cosplay for an upcoming con? ").bold = True
    p_cta.add_run(
        "Upload a photo of your Make and toss a free Boost to @CosplayDad3D — it directly fuels more complete, "
        "100% scratch-built, zero-AI cosplay hardware packs for the community!"
    )

    p_ec = doc.add_paragraph("--- END COPY ---")
    p_ec.runs[0].bold = True
    p_ec.runs[0].font.color.rgb = RGBColor(0xDC, 0x26, 0x26)

    # Boost Me Popup Copy
    doc.add_heading("MakerWorld 'Boost Me' Toolbar Popup Copy", level=2)
    boost_title = f"Saved Hours on Your {ctx.character_short.split('(')[0].strip()} Cosplay? Toss a Boost!"
    if len(boost_title) > 60:
        boost_title = "Saved Hours on Your Cosplay Hardware? Toss a Boost!"
    boost_msg = (
        f"Every piece in this {ctx.character_short} kit was coded from scratch in pure parametric CAD with hidden rear mounts "
        f"so you can print, paint, and wear it to your next con without hot-glue headaches. "
        f"If it helped your build, a free Boost & photo of your Make helps @CosplayDad3D drop the next character pack!"
    )
    assert len(boost_title) <= 60 and len(boost_msg) <= 500
    add_kv_bullet(doc, f"Boost Title [{len(boost_title)}/60 chars]", boost_title, bold_val=True)
    add_kv_bullet(doc, f"Boost Message [{len(boost_msg)}/500 chars]", boost_msg)

    # ------------------------------------------------------------------
    # SECTION 5: Step 3 Print Profile (.3mf) Answers
    # ------------------------------------------------------------------
    doc.add_heading("Section 5 — Step 3 ('Add Print Profile →') .3mf Answers", level=1)
    add_kv_bullet(doc, "Exact .3mf File to Upload", f"../06_Bambu_3MF_Profile/{ctx.tmf_name}", bold_val=True)
    add_kv_bullet(doc, f"Print Profile Name [{len(ctx.profile_name)}/50 chars]", ctx.profile_name, bold_val=True)
    add_kv_bullet(doc, "Print Profile Cover Photo", "04_Bambu_PEI_BuildPlate_4x3.jpg (REAL physical print on Textured PEI plate once printed!)")
    add_kv_bullet(doc, "Target Printers", ctx.machine_str)
    add_kv_bullet(doc, "Layer Height & Filament Estimate", f"{ctx.layer_height_mm:.2f} mm layers  •  ~{ctx.total_pla_g:.1f} g total PLA across {len(ctx.plates)} pre-arranged 256×256 mm plates")

    plate_rows = []
    for p in ctx.plates:
        sup = "OFF (0 supports)" if int(p.get("objects_with_supports", 0)) == 0 else f"Tree Auto ({p['objects_with_supports']} curved, build plate only)"
        plate_rows.append([
            f"Plate {p['plate_num']}",
            str(p.get("name", "")),
            f"Slot {p.get('extruder_slot', 1)} ({p.get('filament_color', '')})",
            str(p.get("object_count", 0)),
            sup,
            f"~{float(p.get('est_pla_g', 0.0)):.1f} g",
        ])
    add_styled_table(
        doc,
        ["Plate", "Plate Title", "Filament", "Objects", "Supports", "Est. PLA"],
        plate_rows,
        col_widths=[0.65, 2.25, 1.15, 0.65, 1.75, 0.75],
    )

    prof_desc = (
        f"Native CLI-verified Bambu Studio {len(ctx.plates)}-plate profile for {ctx.character_short} ({ctx.game_specific}) "
        f"covering all {ctx.total_printed_pieces} full-costume pieces (~{ctx.total_pla_g:.1f}g PLA total). "
        f"Flat hardware plates print with Supports OFF; curved body-contoured heroes are pre-oriented Face-UP (+Z) with "
        f"Tree (Auto) build-plate-only supports on the concave underside so ZERO support marks touch the show faces. "
        f"Sliced at {ctx.layer_height_mm:.2f} mm layers with 3 walls & 15% Gyroid on 256×256 mm Textured PEI (P2S / X1C / P1S / A1)."
    )
    add_kv_bullet(doc, "Copy-Paste Print Profile Description", prof_desc)

    out_path = ctx.out_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(out_path)
    return out_path


# ---------------------------------------------------------------------------
# Deliverable 4: `10_DOC_Print_And_Mount_Guide_BOM.pdf` (ReportLab Multi-Page)
# ---------------------------------------------------------------------------

class BrandedNumberedCanvas(rl_canvas.Canvas):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._meta = kwargs.pop("doc_meta", {})
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int) -> None:
        w, h = letter
        self.saveState()
        # Top subtle studio header bar on pages 2+
        if self._pageNumber > 1:
            self.setFillColor(rl_colors.HexColor("#111827"))
            self.rect(0, h - 0.52 * inch, w, 0.52 * inch, stroke=0, fill=1)
            self.setFillColor(rl_colors.HexColor("#E8B356"))
            self.rect(0, h - 0.545 * inch, w, 0.025 * inch, stroke=0, fill=1)
            self.setFont("SegoeUI-Bold", 8.5)
            self.setFillColor(rl_colors.HexColor("#F8FAFC"))
            self.drawString(0.55 * inch, h - 0.34 * inch, f"@COSPLAYDAD3D  •  {self._meta.get('title', '')}")
            self.setFont("SegoeUI-Semi", 8.5)
            self.setFillColor(rl_colors.HexColor("#E8B356"))
            self.drawRightString(w - 0.55 * inch, h - 0.34 * inch, self._meta.get("project_id", ""))

        # Footer rule + text on all pages
        self.setStrokeColor(rl_colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(0.55 * inch, 0.50 * inch, w - 0.55 * inch, 0.50 * inch)
        self.setFont("SegoeUI", 7.8)
        self.setFillColor(rl_colors.HexColor("#64748B"))
        self.drawString(
            0.55 * inch,
            0.34 * inch,
            f"@CosplayDad3D  •  {self._meta.get('project_id', '')} Print & Mount Guide + BOM  •  100% Parametric Python CAD (Zero Tripo 3D)",
        )
        self.setFont("SegoeUI-Bold", 8)
        self.setFillColor(rl_colors.HexColor("#334155"))
        self.drawRightString(w - 0.55 * inch, 0.34 * inch, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


def rl_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def rl_fitted_image(img_path: Path, max_w: float, max_h: float) -> RLImage:
    im = Image.open(img_path)
    sw, sh = im.size
    scale = min(max_w / sw, max_h / sh)
    return RLImage(str(img_path), width=sw * scale, height=sh * scale)


def write_build_guide_pdf(ctx: PackContext, slide09_path: Path) -> Path:
    register_reportlab_fonts()
    out_path = ctx.out_dir / "10_DOC_Print_And_Mount_Guide_BOM.pdf"

    page_w, page_h = letter
    margin_lr = 0.55 * inch
    usable_w = page_w - 2 * margin_lr

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=letter,
        leftMargin=margin_lr,
        rightMargin=margin_lr,
        topMargin=0.72 * inch,
        bottomMargin=0.68 * inch,
        title=f"{ctx.character_short} Print & Mount Guide + BOM ({ctx.project_id})",
        author="@CosplayDad3D",
    )

    styles = getSampleStyleSheet()
    st_sec = ParagraphStyle(
        "CDSec",
        parent=styles["Heading2"],
        fontName="SegoeUI-Bold",
        fontSize=12.5,
        leading=16,
        textColor=rl_colors.HexColor("#0F172A"),
        spaceBefore=6,
        spaceAfter=5,
    )
    st_sub = ParagraphStyle(
        "CDSub",
        parent=styles["Heading3"],
        fontName="SegoeUI-Bold",
        fontSize=10,
        leading=13,
        textColor=rl_colors.HexColor("#1E3A5F"),
        spaceBefore=5,
        spaceAfter=3,
    )
    st_body = ParagraphStyle(
        "CDBody",
        parent=styles["Normal"],
        fontName="SegoeUI",
        fontSize=8.8,
        leading=12.5,
        textColor=rl_colors.HexColor("#1E293B"),
        spaceAfter=4,
    )
    st_cell = ParagraphStyle(
        "CDCell",
        parent=styles["Normal"],
        fontName="SegoeUI",
        fontSize=7.6,
        leading=9.8,
        textColor=rl_colors.HexColor("#1E293B"),
    )
    st_cell_b = ParagraphStyle(
        "CDCellB",
        parent=st_cell,
        fontName="SegoeUI-Bold",
    )
    st_hdr = ParagraphStyle(
        "CDHdr",
        parent=st_cell,
        fontName="SegoeUI-Bold",
        fontSize=7.8,
        textColor=rl_colors.HexColor("#F6CE7E"),
    )
    st_kpi_num = ParagraphStyle(
        "CDKpiN",
        parent=styles["Normal"],
        fontName="SegoeUI-Bold",
        fontSize=14,
        leading=16,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor("#0F172A"),
    )
    st_kpi_lbl = ParagraphStyle(
        "CDKpiL",
        parent=styles["Normal"],
        fontName="SegoeUI-Semi",
        fontSize=7.4,
        leading=9.5,
        alignment=TA_CENTER,
        textColor=rl_colors.HexColor("#475569"),
    )

    story: list[Any] = []

    # ======================================================================
    # PAGE 1: Cover Banner + KPIs + Overview + Bespoke Heroes Visual
    # ======================================================================
    cover_tbl = Table(
        [
            [
                Paragraph(
                    f'<font name="SegoeUI-Bold" size="8.5" color="#14CA76">'
                    f"@COSPLAYDAD3D  •  PRINT &amp; MOUNT GUIDE + HARDWARE BOM  •  {rl_escape(ctx.project_id)}"
                    f"</font>",
                    st_body,
                )
            ],
            [
                Paragraph(
                    f'<font name="SegoeUI-Bold" size="18" color="#FFFFFF">'
                    f"{rl_escape(ctx.character_full)}"
                    f"</font>",
                    ParagraphStyle("CvT", leading=22, spaceAfter=2),
                )
            ],
            [
                Paragraph(
                    f'<font name="SegoeUI-Semi" size="10" color="#E8B356">'
                    f"{rl_escape(ctx.game_specific)}  •  100% Scratch-Built Parametric Python CAD (Zero Tripo 3D • Zero AI Meshes • 0/0/0/0 Watertight)"
                    f"</font>",
                    ParagraphStyle("CvS", leading=13),
                )
            ],
        ],
        colWidths=[usable_w],
    )
    cover_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#111827")),
                ("LINEBELOW", (0, -1), (-1, -1), 2.5, rl_colors.HexColor("#E8B356")),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (0, 0), 12),
                ("BOTTOMPADDING", (0, -1), (0, -1), 12),
                ("TOPPADDING", (0, 1), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -2), 2),
            ]
        )
    )
    story.append(cover_tbl)
    story.append(Spacer(1, 0.14 * inch))

    # 4-Tile KPI Bar
    kpi_tbl = Table(
        [
            [
                Paragraph(f"{ctx.total_unique_stls}", st_kpi_num),
                Paragraph(f"{ctx.total_printed_pieces}", st_kpi_num),
                Paragraph(f"~{ctx.total_pla_g:.1f} g", st_kpi_num),
                Paragraph(f"{len(ctx.plates)} Plates", st_kpi_num),
            ],
            [
                Paragraph("DEDUPLICATED STLs", st_kpi_lbl),
                Paragraph("FULL-COSTUME PIECES", st_kpi_lbl),
                Paragraph("EST. TOTAL PLA", st_kpi_lbl),
                Paragraph(f"BAMBU {ctx.layer_height_mm:.2f} mm .3MF", st_kpi_lbl),
            ],
        ],
        colWidths=[usable_w / 4.0] * 4,
    )
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.8, rl_colors.HexColor("#CBD5E1")),
                ("LINEBEFORE", (1, 0), (-1, -1), 0.6, rl_colors.HexColor("#E2E8F0")),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
                ("TOPPADDING", (0, 1), (-1, 1), 0),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
            ]
        )
    )
    story.append(kpi_tbl)
    story.append(Spacer(1, 0.14 * inch))

    # Overview Blurb
    story.append(Paragraph("Kit Overview &amp; Engineering Standards", st_sec))
    story.append(Paragraph(rl_escape(ctx.blurb_plain), st_body))
    story.append(
        Paragraph(
            f"<b>Quality Guarantees:</b> 100% solid FDM printable (zero clear resin parts), "
            f"100% watertight 2-manifold geometry (open=0, nonmanifold=0, degenerate=0, flipped=0), "
            f"pre-arranged into a CLI-verified Bambu Studio multi-plate profile (<b>{rl_escape(ctx.tmf_name)}</b>), "
            f"and equipped with built-in hidden rear cosplay attachment mounts.",
            st_body,
        )
    )
    story.append(Spacer(1, 0.08 * inch))

    # Embedded Bespoke Heroes Proof Visual
    story.append(Paragraph("Bespoke Sculpted Hero Pieces (3D CAD Preview)", st_sub))
    hero_max_h = (3.45 if len(ctx.flagged) >= 2 else (3.95 if ctx.flagged else 4.35)) * inch
    hero_img = rl_fitted_image(ctx.img_heroes, max_w=usable_w - 0.08 * inch, max_h=hero_max_h)
    hero_frame = Table([[hero_img]], colWidths=[usable_w])
    hero_frame.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#11161F")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (-1, -1), 1.0, rl_colors.HexColor("#334155")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(hero_frame)

    if ctx.flagged:
        story.append(Spacer(1, 0.1 * inch))
        fl_txt = " ".join(
            [f"<b>{rl_escape(str(f.get('flag_id')))} — {rl_escape(str(f.get('name')))}:</b> {rl_escape(str(f.get('reason')))}" for f in ctx.flagged]
        )
        fl_box = Table(
            [[Paragraph(f"<b>Scope Transparency (Zero Tripo 3D):</b> {fl_txt}", st_cell)]],
            colWidths=[usable_w],
        )
        fl_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#FEF9E7")),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.0, rl_colors.HexColor("#D97706")),
                    ("BOX", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#F59E0B")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(fl_box)

    # ======================================================================
    # PAGE 2: Complete Deduplicated Parts Table + Catalog Visual
    # ======================================================================
    story.append(PageBreak())
    story.append(Paragraph("Complete Deduplicated Parts, Dimensions &amp; Hidden Rear Mounts", st_sec))

    cat_img = rl_fitted_image(ctx.img_catalog, max_w=usable_w - 0.06 * inch, max_h=2.45 * inch)
    cat_frame = Table([[cat_img]], colWidths=[usable_w])
    cat_frame.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#11161F")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (-1, -1), 0.8, rl_colors.HexColor("#334155")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(cat_frame)
    story.append(Spacer(1, 0.12 * inch))

    p_data: list[list[Any]] = [
        [
            Paragraph("ID", st_hdr),
            Paragraph("Part Name", st_hdr),
            Paragraph("Qty", st_hdr),
            Paragraph("Profile", st_hdr),
            Paragraph("Dims (mm)", st_hdr),
            Paragraph("PLA/pc", st_hdr),
            Paragraph("Body Zone &amp; Built-In Hidden Mount", st_hdr),
        ]
    ]
    for pc in ctx.pieces:
        pid = str(pc.get("id", ""))
        pname = pretty_part_name(str(pc.get("file", "")), pid)
        qty = f"{int(pc.get('print_qty', 1))}x"
        is_c = bool(pc.get("curved_mw99_style"))
        prof_html = '<font color="#B45309"><b>Curved</b></font>' if is_c else '<font color="#047857"><b>Flat Z=0</b></font>'
        dims = pc.get("dims_mm", [0, 0, 0])
        dim_s = f"{dims[0]:.1f}×{dims[1]:.1f}×{dims[2]:.1f}"
        pla_pc = f"{float(pc.get('est_pla_g', 0.0)):.1f}g"
        zm = f"<b>{rl_escape(str(pc.get('body_zone', '')))}</b><br/>{rl_escape(str(pc.get('mount_rig', '')))}"
        p_data.append(
            [
                Paragraph(rl_escape(pid), st_cell_b),
                Paragraph(rl_escape(pname), st_cell_b),
                Paragraph(qty, st_cell_b),
                Paragraph(prof_html, st_cell),
                Paragraph(dim_s, st_cell),
                Paragraph(pla_pc, st_cell),
                Paragraph(zm, st_cell),
            ]
        )

    col_w_p2 = [0.42 * inch, 1.48 * inch, 0.36 * inch, 0.62 * inch, 1.00 * inch, 0.48 * inch, usable_w - 4.36 * inch]
    p_tbl = Table(p_data, colWidths=col_w_p2, repeatRows=1)
    p_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#131A26")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, rl_colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(p_tbl)

    # ======================================================================
    # PAGE 3: Bambu Studio Multi-Plate Layout + Flat vs Curved Print Settings
    # ======================================================================
    story.append(PageBreak())
    story.append(Paragraph("Native Bambu Studio Multi-Plate .3MF Layout &amp; Print Settings", st_sec))

    s09_img = rl_fitted_image(slide09_path, max_w=usable_w - 0.12 * inch, max_h=4.35 * inch)
    s09_img.hAlign = "CENTER"
    s09_frame = Table([[s09_img]], colWidths=[usable_w])
    s09_frame.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#0E121A")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (-1, -1), 0.9, rl_colors.HexColor("#334155")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(s09_frame)
    story.append(Spacer(1, 0.12 * inch))

    pl_data: list[list[Any]] = [
        [
            Paragraph("Plate", st_hdr),
            Paragraph("Plate Title", st_hdr),
            Paragraph("Filament Slot", st_hdr),
            Paragraph("Objects", st_hdr),
            Paragraph("Supports", st_hdr),
            Paragraph("Est. PLA", st_hdr),
        ]
    ]
    for p in ctx.plates:
        scnt = int(p.get("objects_with_supports", 0))
        sup_html = '<font color="#047857"><b>OFF (0)</b></font>' if scnt == 0 else f'<font color="#B45309"><b>Tree Auto ({scnt} curved)</b></font>'
        pl_data.append(
            [
                Paragraph(f"Plate {p['plate_num']}", st_cell_b),
                Paragraph(rl_escape(str(p.get("name", ""))), st_cell),
                Paragraph(f"Slot {p.get('extruder_slot', 1)} ({rl_escape(str(p.get('filament_color', '')))})", st_cell),
                Paragraph(str(p.get("object_count", 0)), st_cell_b),
                Paragraph(sup_html, st_cell),
                Paragraph(f"~{float(p.get('est_pla_g', 0.0)):.1f} g", st_cell_b),
            ]
        )

    pl_tbl = Table(
        pl_data,
        colWidths=[0.62 * inch, 2.55 * inch, 1.15 * inch, 0.58 * inch, 1.75 * inch, usable_w - 6.65 * inch],
        repeatRows=1,
    )
    pl_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#131A26")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, rl_colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(pl_tbl)
    story.append(Spacer(1, 0.14 * inch))

    # Flat vs Curved Print Settings Side-by-Side Cards
    flat_txt = (
        f"<b>FLAT HARDWARE (Z = 0)</b><br/>"
        f"• <b>Layer Height:</b> {ctx.layer_height_mm:.2f} mm (or 0.16 mm fast)<br/>"
        f"• <b>Walls / Infill:</b> 3 walls, 15% Gyroid, Arachne<br/>"
        f"• <b>Supports:</b> <font color='#047857'><b>OFF (Zero Supports!)</b></font><br/>"
        f"• <b>Build Plate:</b> Bambu Textured PEI (60°C PLA)<br/>"
        f"• <b>Filament:</b> Silk Gold, Silk Silver, or Matte PLA"
    )
    curved_txt = (
        f"<b>CURVED HEROES &amp; WEARABLE SHELLS</b><br/>"
        f"• <b>Orientation:</b> Pre-oriented <b>Face-UP (+Z)</b> — zero supports touch sculpted show face!<br/>"
        f"• <b>Supports:</b> <font color='#B45309'><b>Tree (Auto) · On build plate only</b></font><br/>"
        f"• <b>Adhesion:</b> 5 mm outer brim enabled in .3mf<br/>"
        f"• <b>Halos / Clips:</b> Print flat, <b>100% infill / 4 walls</b> (PLA+ or PETG for flex)"
    )
    set_tbl = Table(
        [[Paragraph(flat_txt, st_cell), Paragraph(curved_txt, st_cell)]],
        colWidths=[usable_w / 2.0 - 0.05 * inch, usable_w / 2.0 - 0.05 * inch],
    )
    set_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), rl_colors.HexColor("#ECFDF5")),
                ("BACKGROUND", (1, 0), (1, 0), rl_colors.HexColor("#FEF9E7")),
                ("BOX", (0, 0), (0, 0), 0.8, rl_colors.HexColor("#10B981")),
                ("BOX", (1, 0), (1, 0), 0.8, rl_colors.HexColor("#D97706")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(set_tbl)

    # ======================================================================
    # PAGE 4: Non-Affiliate BOM + Painting & Mounting Guide + IP Notice
    # ======================================================================
    story.append(PageBreak())
    story.append(Paragraph("Non-Affiliate Cosplay Hardware BOM", st_sec))

    dense_p4 = len(ctx.bom) >= 9 or (ctx.has_halo and ctx.has_mask)
    p4_cell = ParagraphStyle(
        "CDP4Cell",
        parent=st_cell,
        fontSize=7.1 if dense_p4 else 7.6,
        leading=9.0 if dense_p4 else 9.8,
    )
    p4_cell_b = ParagraphStyle("CDP4CellB", parent=p4_cell, fontName="SegoeUI-Bold")
    p4_body = ParagraphStyle(
        "CDP4Body",
        parent=st_body,
        fontSize=8.0 if dense_p4 else 8.6,
        leading=10.6 if dense_p4 else 12.0,
        spaceAfter=2.5 if dense_p4 else 3.8,
    )

    bom_data: list[list[Any]] = [
        [
            Paragraph("Hardware Item", st_hdr),
            Paragraph("Qty", st_hdr),
            Paragraph("Used On", st_hdr),
            Paragraph("Search Terms &amp; Fitment Notes", st_hdr),
        ]
    ]
    for b in ctx.bom:
        bom_data.append(
            [
                Paragraph(rl_escape(b.item), p4_cell_b),
                Paragraph(rl_escape(b.qty), p4_cell),
                Paragraph(rl_escape(", ".join(b.used_on)), p4_cell_b),
                Paragraph(f"<b>Search:</b> {rl_escape(b.search_terms)}<br/>{rl_escape(b.notes)}", p4_cell),
            ]
        )

    bom_tbl = Table(
        bom_data,
        colWidths=[1.85 * inch, 1.05 * inch, 0.95 * inch, usable_w - 3.85 * inch],
        repeatRows=1,
    )
    pad_v = 2.5 if dense_p4 else 4.0
    bom_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#131A26")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, rl_colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), pad_v),
                ("BOTTOMPADDING", (0, 0), (-1, -1), pad_v),
            ]
        )
    )
    story.append(bom_tbl)
    story.append(Spacer(1, 0.08 * inch if dense_p4 else 0.14 * inch))

    # Painting & Mounting Guide
    story.append(Paragraph("Step-by-Step Finishing, Painting &amp; Cosplay Mounting Guide", st_sec))
    steps = [
        ("1. Light Prep &amp; Priming", "Remove underside tree supports cleanly with flush cutters (front sculpted show faces need zero support cleanup). Spray 2 thin coats of automotive filler primer and wet-sand 400 → 800 grit."),
        ("2. Metallic Base &amp; Crisp V-Groove Wash", "Spray metallic gold/silver/obsidian basecoat. Use diluted dark acrylic or enamel wash inside the parametric paint V-grooves and wipe raised bevels clean with a damp lint-free cloth for instant museum depth. Seal with satin/matte clear coat."),
        ("3. Magnet &amp; Brooch Pin Seating", "Scuff metal backs with 220-grit sandpaper before gluing with Gel CA or E6000. Always stack-check N/S magnet polarity if sandwiching magnets through costume fabric!"),
        ("4. Hidden Bridges, Straps &amp; Stitch Tunnels", "Slide flat alligator hair clips directly through concealed MW_66 underside bridges (no glue required), thread elastic/webbing through curved strap bridges, and hand-tack flush Z=0 stitch tunnels cleanly onto collars and trims."),
    ]
    step_num = 5
    if ctx.has_halo:
        steps.append((f"{step_num}. Floating Halo Acrylic Rod Rig", "Cut Ø3.0 mm clear acrylic rod to preferred float height (140–220 mm). Press-fit into the 12° tilted Ø3.25 mm rod sockets on the Halo and Headband C-Clip with a drop of Gel CA, snap onto a 10–12 mm thin headband, and weave securely under your wig with bobby pins."))
        step_num += 1
    if ctx.has_mask:
        steps.append((f"{step_num}. Ergonomic Mask Strapping &amp; Padding", "Thread 10–12 mm elastic through the twin underside temple/cheek bridges (+2 genus lock) and glue thin 2–3 mm EVA foam pads at the forehead &amp; nose bridge for comfortable all-day convention wear."))
        step_num += 1
    if ctx.has_dovetail:
        steps.append((f"{step_num}. Precision Wing Dovetail Assembly", "Dry-fit all 6 crystal wing tenons into the harness hub sockets before priming. Mask the 0.21 mm/side slip mating surfaces with painter's tape before spraying primer so wings stay travel-removable!"))

    for st_title, st_desc in steps:
        story.append(Paragraph(f"<b>{st_title}:</b> {st_desc}", p4_body))

    story.append(Spacer(1, 0.08 * inch if dense_p4 else 0.14 * inch))

    # IP Safe-Harbor Notice Box
    ip_bg = "#FEE2E2" if ctx.is_riot else "#F1F5F9"
    ip_bd = "#DC2626" if ctx.is_riot else "#475569"
    ip_hdr = (
        "RIOT GAMES LEGAL JIBBER JABBER — 100% FREE NON-COMMERCIAL FAN COSPLAY ONLY"
        if ctx.is_riot
        else f"UNOFFICIAL FAN-MADE COSPLAY KIT — IP SAFE-HARBOR NOTICE ({ctx.rights_holder})"
    )
    ip_box = Table(
        [
            [
                Paragraph(
                    f"<b>{rl_escape(ip_hdr)}</b><br/>{rl_escape(ctx.ip_disclaimer)}<br/>"
                    f"<i>Designed from scratch in pure Python parametric CAD by @CosplayDad3D. Personal non-commercial cosplay printing only.</i>",
                    st_cell,
                )
            ]
        ],
        colWidths=[usable_w],
    )
    ip_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor(ip_bg)),
                ("LINEBEFORE", (0, 0), (0, -1), 3.0, rl_colors.HexColor(ip_bd)),
                ("BOX", (0, 0), (-1, -1), 0.6, rl_colors.HexColor(ip_bd)),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(KeepTogether([ip_box]))

    doc_meta = {
        "project_id": ctx.project_id,
        "title": f"{ctx.character_short} ({ctx.game_specific})",
    }
    doc.build(
        story,
        canvasmaker=lambda *a, **kw: BrandedNumberedCanvas(*a, doc_meta=doc_meta, **kw),
    )
    return out_path


# ---------------------------------------------------------------------------
# End-to-End Pack Builder & Verifier
# ---------------------------------------------------------------------------

EXPECTED_FILES = [
    "00_PRINT_AND_PHOTO_CHECKLIST.md",
    "00_MAKERWORLD_UPLOAD_ANSWERS.docx",
    "06_CAD_Hero_Bespoke_Board_2400x1800.jpg",
    "07_CAD_Complete_Catalog_2400x1800.jpg",
    "08_CAD_Group_Clay_Lineup_2400x1800.jpg",
    "09_Bambu_P2S_Plate_Layout_2400x1800.jpg",
    "10_DOC_Print_And_Mount_Guide_BOM.pdf",
]


def build_primed_kit(char_dir: Path) -> dict[str, Any]:
    ctx = load_pack_context(char_dir)
    # Safety check: NEVER write to MakerWorld_Ready or Instagram_Ready!
    assert ctx.out_dir.name == "MakerWorld_Primed"
    ctx.out_dir.mkdir(parents=True, exist_ok=True)

    f_md = write_checklist_md(ctx)
    f_docx = write_upload_answers_docx(ctx)
    f_06 = render_slide_06_heroes(ctx)
    f_07 = render_slide_07_catalog(ctx)
    f_08 = render_slide_08_group_clay(ctx)
    f_09 = render_slide_09_plates(ctx)
    f_pdf = write_build_guide_pdf(ctx, f_09)

    # Strict local verification of all 7 outputs
    for fn in EXPECTED_FILES:
        fp = ctx.out_dir / fn
        if not fp.exists() or fp.stat().st_size < 1024:
            raise RuntimeError(f"Output verification failed for {fp}")
    for jpg in (f_06, f_07, f_08, f_09):
        with Image.open(jpg) as im:
            if im.size != (SLIDE_W, SLIDE_H):
                raise RuntimeError(f"Slide {jpg.name} wrong dimensions: {im.size}")

    # Verify DOCX readable & PDF readable
    _ = Document(f_docx)
    from pypdf import PdfReader
    pdf_pages = len(PdfReader(str(f_pdf)).pages)
    if pdf_pages < 3:
        raise RuntimeError(f"PDF {f_pdf} unexpectedly short: {pdf_pages} pages")

    return {
        "project_id": ctx.project_id,
        "character": ctx.character_short,
        "game": ctx.game_specific,
        "title": ctx.titles[0],
        "title_len": len(ctx.titles[0]),
        "unique_stls": ctx.total_unique_stls,
        "printed_pcs": ctx.total_printed_pieces,
        "pla_g": ctx.total_pla_g,
        "plates": len(ctx.plates),
        "pdf_pages": pdf_pages,
        "files_ok": len(EXPECTED_FILES),
        "out_dir": str(ctx.out_dir),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="@CosplayDad3D MakerWorld_Primed/ Packaging Engine (Zero-Fake Stage-1 Kits)"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--target", nargs=2, metavar=("SERIES", "CHAR"), help="Single pack, e.g. --target MW_106 C001")
    group.add_argument("--top25", action="store_true", help="Build all 26 flagship high-demand packs across portfolio")
    group.add_argument("--series", metavar="SERIES", help="Build all character packs in a series, e.g. --series MW_106")
    args = parser.parse_args()

    drive_root = path_config.find_drive_root()
    mw_root = drive_root / "04_MakerWorld_Models"

    targets: list[Path] = []
    if args.target:
        targets.append(find_char_dir(mw_root, args.target[0], args.target[1]))
    elif args.top25:
        for sc, cc in TOP25_FLAGSHIP_TARGETS:
            targets.append(find_char_dir(mw_root, sc, cc))
    elif args.series:
        sdirs = sorted([d for d in mw_root.iterdir() if d.is_dir() and d.name.startswith(args.series + "_")])
        if not sdirs:
            raise FileNotFoundError(f"Series {args.series} not found in {mw_root}")
        targets = sorted(
            [d for d in sdirs[0].iterdir() if d.is_dir() and (d / "ACCESSORY_MANIFEST.json").exists()]
        )

    print(f"=== MakerWorld_Primed/ Packaging Engine — {len(targets)} target(s) ===")
    results: list[dict[str, Any]] = []
    failures: list[tuple[str, str]] = []

    for idx, cdir in enumerate(targets, 1):
        try:
            res = build_primed_kit(cdir)
            results.append(res)
            print(
                f"[{idx:02d}/{len(targets):02d}] OK  {res['project_id']:11s} | "
                f"{res['character'][:26]:26s} | {res['unique_stls']:2d} STLs | {res['printed_pcs']:2d} pcs | "
                f"{res['pla_g']:5.1f}g | {res['plates']}P | PDF={res['pdf_pages']}p | "
                f"Title[{res['title_len']:2d}/50]: {res['title']}"
            )
        except Exception as exc:
            failures.append((cdir.name, str(exc)))
            print(f"[{idx:02d}/{len(targets):02d}] ERR {cdir.name}: {exc}")

    print(f"\nCompleted: {len(results)}/{len(targets)} | Failures: {len(failures)}")
    if failures:
        for nm, err in failures:
            print(f"  FAIL: {nm} -> {err}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
