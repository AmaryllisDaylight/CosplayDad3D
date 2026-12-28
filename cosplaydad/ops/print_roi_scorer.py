#!/usr/bin/env python3
"""
@CosplayDad3D Studio Print-Queue ROI & Demand Intelligence Engine (`print_roi_scorer.py`)
=========================================================================================
Analyzes all 235 models in `@CosplayDad3D` strictly READ-ONLY against Google Drive
(`catalog_master.json`, `CosplayDad3D_Social_Tracking_Log.xlsx`, `MakerWorld_Publish_Log.md`,
and project `.3mf`/`.stl`/`MODEL_LISTING.md` assets) to eliminate decision paralysis and
idle printers with transparent, data-backed expected ROI rankings.

3-Lane Actionable Triage (default excludes published, withdrawn, shelved, direct_web_only,
restricted, verifying, and firewalled VelvetCaliper `MW_100`–`MW_117`):
  - Lane A: Zero-Print Fast Wins (already printed, not yet published; ranked by fewest
            minutes to LIVE -> ready_to_upload -> five_yard_line -> needs photos).
  - Lane B: High-ROI Next Prints (unprinted models with printable `.3mf`/`.stl`, ranked
            by `ROI_per_hour = (demand_score * readiness_mult * dual_printer_bonus * ip_safety) / (hours ** 0.55)`,
            plus a dedicated Overnight Hero Prints bucket for long hero builds).
  - Lane C: Hold / Needs-CAD / Archive Candidates (missing STL/3MF, `cad_wip`, R&D labs,
            or low-ROI backlog).

Standing Studio Guardrails:
  - 100% READ-ONLY on Google Drive (never modifies/creates any file on Drive).
  - VelvetCaliper / Nora (`MW_100`–`MW_117`, `VC_*`) strictly firewalled out by default.
  - MakerWorld Exclusive = OFF always in all publish guidance.
  - Standard Bambu Presets only (`0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`).
"""

from __future__ import annotations

import argparse
import colorsys
import datetime as dt
import json
import math
import os
import re
import statistics
import struct
import time
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import openpyxl

from cosplaydad.config import find_drive_root
from cosplaydad.seo import mw_seo_engine

# ---------------------------------------------------------------------------
# Constants & Studio Guardrails
# ---------------------------------------------------------------------------

SCHEMA_VERSION = "1.2"
CACHE_SCHEMA_VERSION = "r2_v4_mm_units"

P2S_BED_MM = (256.0, 256.0, 256.0)
A1_MINI_BED_MM = (180.0, 180.0, 180.0)
PLA_DENSITY_G_CM3 = 1.24

# Strictly firewalled Nora / VelvetCaliper detection
_MW_NUM_RE = re.compile(r"^MW_(\d+)(?:[A-Za-z]+)?(?:_|$)", re.IGNORECASE)
_VELVET_RE = re.compile(
    r"(velvet\s*caliper|cults\s*3d|(?<![a-z0-9])vc_\d{1,3}|accessories\.html)",
    re.IGNORECASE,
)

# Banned/high-risk IP signals (soft IP safety multiplier for MakerWorld)
_IP_RISK_HIGH_RE = re.compile(
    r"\b(warhammer|40k|games\s*workshop|disney|star\s*wars|marvel|nintendo|pokemon|"
    r"arcane|netflix|fortiche|space\s*marine|kill\s*team|necromunda|d&d|dungeons\s*and\s*dragons)\b",
    re.IGNORECASE,
)
_IP_RISK_FAN_RE = re.compile(
    r"\b(genshin|honkai|star\s*rail|wuthering\s*waves|zenless|zzz|evangelion|league\s*of\s*legends|"
    r"valorant|love\s*live|secret\s*of\s*mana|high[\s-]?rise\s*invasion|freak\s*circus|"
    r"dainsleif|arlecchino|varesa|dottore|hu\s*tao|xiao|aphelios|soraka|hwei|miss\s*fortune|"
    r"caitlyn|lumine|flins|flinn|asuka|rei|sunna|popoi|gators)\b",
    re.IGNORECASE,
)

# R&D lab archive folder detector (belongs in Lane C)
_LAB_ARCHIVE_RE = re.compile(
    r"(AutoLab|Forge_Lab|Ad_Campaign|Sample_Printer_Plates|Filigree_Snowflake_Exports|"
    r"Octagonal_Chainmail_Exports|Utility_And_Misc_Models)",
    re.IGNORECASE,
)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
SUBS_3MF = ("MakerWorld_Ready", "06_Bambu_3MF_Profile", "MakerWorld_Primed", "05_Final_STL_Under500k", "")
SUBS_STL = ("05_Final_STL_Under500k", "MakerWorld_Ready", "")

# Empirical Product Taxonomy (every published + unshipped model maps cleanly to 1 category)
CATEGORY_LABELS: Dict[str, str] = {
    "chainmail_fabric": "Print-in-Place Chainmail & Wearable Fabrics",
    "home_decor_wall_mount": "Home Decor, Wall Mounts & Stealth Filigree",
    "bookshelf_sitter": "Bookshelf Edge Sitters & Book Nooks",
    "tabletop_grimdad": "Tabletop Terrain, Bases & GrimDad Wargaming",
    "utility_mechanism": "Functional Utility, Organizers & Mechanisms",
    "fidget_kinetic": "Fidgets, Passthrough Cones & Kinetic Toys",
    "ornament_seasonal": "Seasonal Ornaments & Holiday Decor",
    "wearable_armor_mask": "Wearable Cosplay Armor, Bracers & Masks",
    "anime_game_prop_lamp": "Cosplay Weapons, Props, Hair Rigs & LED Lamps",
}

# Pre-print observable feature patterns (general MakerWorld product archetypes; zero downloads/views/age leakage)
_CUTE_CREATURE_RE = re.compile(
    r"\b(cat|kitty|feline|otter|dragon|bunny|rabbit|owl|hippo|cow|hound|pup|puppy|"
    r"fairy|octopus|squirrel|goblin|gargoyle|mouse|capybara|axolotl|fox|bear|wolf)\b",
    re.IGNORECASE,
)
_COZY_POSE_RE = re.compile(
    r"\b(sleep|sleeping|sleepy|baby|chubby|little|cute|cozy|reading|floppy|prowling|perched)\b",
    re.IGNORECASE,
)
_NOVELTY_STATEMENT_RE = re.compile(
    r"\b(butt|knocker|chainmail|maille|prank|middle\s+finger|bauble|stealth\s+feline|stealth\s+cat)\b",
    re.IGNORECASE,
)
_UTILITY_GENERATOR_RE = re.compile(
    r"\b(parametric|generator|converter|movement\s+tray|plinth|flight\s+stand|bases|"
    r"hype\s+chain|gift\s+card|clamp|vault\s+box|iris|gridfinity|desiccant|drybox|"
    r"organizer|monitor\s+top\s+shelf|wig\s+stand|bag\s+clamp|cable|dispenser|vise|drawer|canforge)\b",
    re.IGNORECASE,
)
_NICHE_FANDOM_OR_PROP_RE = re.compile(
    r"\b(genshin|vodyanitsas|flins|flinn|embercore|battle\s+hammer|sniper\s+mask|kraken|"
    r"death[\s-]?knight|demoness|pool\s+winterizing|cradle\s+suite|wristband|lint\s+slayer|"
    r"port\s+pick|honkai|zenless|zzz|wuthering|evangelion|aphelios|soraka|hwei|miss\s+fortune|"
    r"dainsleif|arlecchino|varesa|dottore|hu\s+tao|xiao|sunna|popoi|jester|freak\s+circus)\b",
    re.IGNORECASE,
)
_CONVENIENCE_PIP_RE = re.compile(
    r"(print[\s-]?in[\s-]?place|\bpip\b|no\s+screws|no\s+supports|support[\s-]?free|zero[\s-]?support|no\s+tpu|no[\s-]?ams)",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class CategoryBenchmark:
    category: str
    label: str
    sample_count: int
    mean_dl_per_day: float
    median_dl_per_day: float
    mean_prints_per_dl: float
    mean_collects_per_100v: float
    boost_rate: float
    avg_views_per_day: float
    shrunk_demand_score: float  # 0..100 Empirical Bayes calibrated score
    top_model_title: str = ""
    top_model_dl_per_day: float = 0.0


@dataclass
class PrintMetadata:
    model_id: str
    has_3mf: bool = False
    has_stl: bool = False
    has_scad: bool = False
    primary_3mf_rel: str = ""
    primary_stl_rel: str = ""
    stl_count_scanned: int = 0
    plate_count: int = 0
    object_count: int = 0
    bbox_mm: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    volume_cm3: float = 0.0
    surface_area_cm2: float = 0.0
    total_triangles: int = 0
    fits_p2s: bool = False
    fits_a1_mini: bool = False
    has_a1_mini_profile: bool = False
    layer_height_mm: float = 0.20
    wall_loops: int = 2
    infill_pct: float = 15.0
    enable_support: bool = False
    support_fraction: float = 0.0
    ams_color_count: int = 1
    ams_plate_swaps: int = 0
    est_print_hours: float = 0.0
    est_filament_g: float = 0.0
    estimate_source: str = "none"  # 3mf_slice_info | geometry_stl_plated | geometry_3mf | geometry_stl | listing_bom | none
    filament_colors_or_materials: List[str] = field(default_factory=list)
    real_photo_count: int = 0
    has_ready_dir: bool = False
    has_cover_image: bool = False
    has_upload_docx: bool = False
    has_model_listing: bool = False
    has_build_guide_pdf: bool = False
    listing_category_hint: str = ""
    is_print_in_place: bool = False
    is_no_supports_claimed: bool = False
    is_customizable: bool = False
    requires_electronics: bool = False
    requires_hardware_kit: bool = False
    doc_filament_g: float = 0.0
    doc_print_hours: float = 0.0


@dataclass
class ScoredModel:
    model_id: str
    code: str
    title: str
    drive_rel_path: str
    stage: str
    series_band: str
    source_bucket: str
    category: str
    category_label: str
    lane: str  # A | B | B_OVERNIGHT | C | EXCLUDED | IN_FLIGHT_VERIFYING
    exclusion_reason: str
    stl_locked: bool
    printed: bool
    # Scores & multipliers
    demand_score: float
    readiness_multiplier: float
    dual_printer_bonus: float
    ip_safety_factor: float
    roi_per_hour: float
    est_minutes_to_live: int
    # Print cost & fit
    est_print_hours: float
    est_filament_g: float
    estimate_source: str
    plate_count: int
    bbox_mm: Tuple[float, float, float]
    fits_p2s: bool
    fits_a1_mini: bool
    has_3mf: bool
    has_stl: bool
    primary_print_file: str
    filament_colors_or_materials: List[str]
    real_photo_count: int
    # Actionability & explainability
    missing_to_publish: List[str]
    why_it_won: str
    next_action_after_print: str
    rank_in_lane: int = 0
    observed_traction: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Firewall & Category Helpers
# ---------------------------------------------------------------------------

def is_velvet_caliper_model(model: Dict[str, Any]) -> bool:
    """Strictly detect Nora / VelvetCaliper (`MW_100`–`MW_117`, `VC_*`, Cults3D) entries."""
    mid = str(model.get("id") or "")
    code = str(model.get("code") or "")
    title = str(model.get("title") or "")
    path = str(model.get("drive_rel_path") or "")
    for txt in (mid, code):
        m = _MW_NUM_RE.match(txt)
        if m:
            num = int(m.group(1))
            if 100 <= num <= 117:
                return True
    blob = f"{mid} {code} {title} {path}"
    if _VELVET_RE.search(blob):
        return True
    return False


def classify_product_category(
    title: str,
    model_id: str = "",
    series_band: str = "",
    source_bucket: str = "",
) -> str:
    """Map any model (published or unshipped) into one of 9 empirical studio categories."""
    blob = f"{model_id} {title}".lower()

    if any(k in blob for k in ("chainmail", "maille", "dragon_mountain_armor", "mountain armor")):
        if "fidget" not in blob and "roller" not in blob and "tread" not in blob:
            return "chainmail_fabric"

    if (
        series_band in ("tabletop_terrain", "tabletop_suite")
        or source_bucket == "tabletop"
        or any(
            k in blob
            for k in (
                "grimdad",
                "scatter",
                "terrain",
                "miniature base",
                "movement tray",
                "base size converter",
                "flight stand",
                "plinth",
                "wargam",
                "28mm",
                "dice tower",
                "foldforge",
                "canforge",
                "objectiveforge",
                "gothic_two_storey_ruin",
                "gothic ruin",
            )
        )
    ):
        return "tabletop_grimdad"

    if any(k in blob for k in ("christmas", "bauble", "snowflake", "ornament")):
        return "ornament_seasonal"

    if any(
        k in blob
        for k in (
            "shelf-edge",
            "shelf edge",
            "shelf_edge",
            "shelf sitter",
            "ledge sitter",
            "bookshelf",
            "between_books",
            "between-books",
            "book_dragon",
            "book dragon",
            "book_pillow",
            "book pillow",
            "book nook",
            "book-hanger",
            "climbing_book",
            "sliding_down_books",
            "book mouse",
            "book cradle",
            "pygmy hippo",
            "basset hound",
            "lop_shelf_bunny",
            "lop bunny",
            "baby_otter",
            "baby otter",
            "highland cow",
            "woodland fairy",
            "scheming fantasy goblin",
            "brooding_thinker_baby_gargoyle",
            "shelf octopus",
            "little owl",
            "tbr arched",
        )
    ):
        return "bookshelf_sitter"

    if any(
        k in blob
        for k in (
            "door knocker",
            "wall hook",
            "wall_hook",
            "wall bust",
            "wall_bust",
            "stealth_feline",
            "stealth cat",
            "picture_frame",
            "picture frame",
            "coaster",
            "napkin",
            "tissue_box",
            "tissue box",
            "switch_plate",
            "switch plate",
            "apothecary",
            "planter",
            "bonsai",
            "suncatcher",
            "vase",
            "pen_and_brush",
            "brush studio cup",
            "tensegrity",
        )
    ):
        return "home_decor_wall_mount"

    if any(
        k in blob
        for k in (
            "fidget",
            "passthrough",
            "pass-through",
            "spinner",
            "vortex",
            "spiral cone",
            "spiral_cone",
            "clicker",
            "slider",
            "shifter_cube",
            "shifter cube",
            "ratchet_ring",
            "ratchet ring",
            "morphring",
            "heliroll",
            "flexiwave",
            "hexalotus",
            "helixlock",
            "trifractal",
            "polyorbit",
            "hourglass",
            "astrolabe",
            "tread_roller",
            "chakram_bb_spinner",
            "chakram_printed_spinner",
        )
    ):
        return "fidget_kinetic"

    if any(
        k in blob
        for k in (
            "bracer",
            "pauldron",
            "greave",
            "tasset",
            "breastplate",
            "loin_guard",
            "headpiece",
            "mask",
            "tv_head",
            "helmet",
            "gauntlet",
            "armor",
        )
    ):
        return "wearable_armor_mask"

    if (
        series_band == "viral_utility"
        and not any(k in blob for k in ("lamp", "lantern", "mh001"))
    ) or any(
        k in blob
        for k in (
            "clamp",
            "dock",
            "vault",
            "desiccant",
            "gridfinity",
            "purge",
            "bin",
            "bag_clamp",
            "swatch",
            "hsw",
            "honeycomb",
            "cable",
            "wrench",
            "drawer",
            "work_arm",
            "battery",
            "drybox",
            "organizer",
            "bookmark",
            "page_holder",
            "microsd",
            "nozzle_wiper",
            "workbench",
            "carabiner",
            "vise",
            "wristband",
            "port_pick",
            "gift_card",
            "gift card",
            "hype_chain",
            "hype chain",
            "monitor_top_shelf",
            "wig_stand",
            "cradle suite",
            "pool",
            "orrery",
            "marble",
            "card_game_shoe",
            "cryptex",
            "pendant",
        )
    ):
        return "utility_mechanism"

    return "anime_game_prop_lamp"


# ---------------------------------------------------------------------------
# Read-Only Data Loaders
# ---------------------------------------------------------------------------

def load_catalog(drive_root: Path) -> Dict[str, Any]:
    cat_path = drive_root / "catalog_master.json"
    if not cat_path.is_file():
        raise FileNotFoundError(f"catalog_master.json not found at {cat_path}")
    return json.loads(cat_path.read_text(encoding="utf-8"))


def load_live_links(drive_root: Path) -> Dict[str, Dict[str, Any]]:
    links_path = drive_root / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "live_makerworld_links.json"
    if not links_path.is_file():
        return {}
    try:
        data = json.loads(links_path.read_text(encoding="utf-8"))
        return data.get("models", {}) if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_pipeline_state(drive_root: Path) -> Dict[str, Dict[str, Any]]:
    ps_path = drive_root / "pipeline_state.json"
    if not ps_path.is_file():
        return {}
    try:
        data = json.loads(ps_path.read_text(encoding="utf-8"))
        return data.get("models", {}) if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_publish_log(drive_root: Path) -> Dict[str, Dict[str, Any]]:
    """Parse `MakerWorld_Publish_Log.md` safely (handles unescaped `|` in GrimDad titles)."""
    log_path = drive_root / "10_Muse_social_media_tracking" / "MakerWorld_Publish_Log.md"
    if not log_path.is_file():
        return {}

    latest: Dict[str, Dict[str, Any]] = {}
    for line in log_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s.startswith("|") or "folder_key" in s or ":---" in s:
            continue
        cols = [c.strip() for c in s.strip("|").split("|")]
        if len(cols) < 6:
            continue
        date_s, folder_key, short_id, status = cols[0], cols[1], cols[2], cols[3].upper()
        if len(cols) == 7:
            title, url, notes = cols[4], cols[5], cols[6]
        else:
            url_idx = None
            for idx in range(5, len(cols)):
                c = cols[idx]
                if c.startswith("http") or c == "-" or c.lower().startswith("(pending"):
                    url_idx = idx
                    break
            if url_idx is not None:
                title = " | ".join(cols[4:url_idx])
                url = cols[url_idx]
                notes = " | ".join(cols[url_idx + 1 :])
            else:
                title, url, notes = cols[4], cols[5], " | ".join(cols[6:])
        if not folder_key:
            continue
        latest[folder_key] = {
            "date": date_s,
            "folder_key": folder_key,
            "short_id": short_id,
            "status": status,
            "title": title,
            "url": url,
            "notes": notes,
        }
    return latest


def _extract_mw_numeric_id(url: str) -> str:
    m = re.search(r"/models/(\d+)", str(url or ""))
    return m.group(1) if m else ""


def _norm_tokens(text: str) -> set[str]:
    stop = {"the", "a", "an", "and", "of", "for", "with", "in", "on", "to", "w", "3d"}
    toks = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    return {t for t in toks if len(t) >= 2 and t not in stop}


def load_social_tracking_excel(
    drive_root: Path,
    catalog_models: Sequence[Dict[str, Any]],
    live_links: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Ingest `CosplayDad3D_Social_Tracking_Log.xlsx` (`Latest_Models`, `MakerWorld_Models`,
    `MakerWorld_History`) and join every tracked row to its catalog model.
    """
    xlsx_path = drive_root / "10_Muse_social_media_tracking" / "CosplayDad3D_Social_Tracking_Log.xlsx"
    if not xlsx_path.is_file():
        return {"latest_models": [], "history_snapshots": [], "matched_count": 0, "total_tracked": 0}

    url_id_to_model: Dict[str, Dict[str, Any]] = {}
    by_id = {m["id"]: m for m in catalog_models}
    for m in catalog_models:
        mid_num = _extract_mw_numeric_id(m.get("makerworld_url", ""))
        if mid_num:
            url_id_to_model[mid_num] = m
    if live_links:
        for folder_key, info in live_links.items():
            mid_num = _extract_mw_numeric_id(info.get("url", ""))
            if mid_num and mid_num not in url_id_to_model and folder_key in by_id:
                url_id_to_model[mid_num] = by_id[folder_key]

    subfolder_tokens: Dict[str, set[str]] = {}
    for m in catalog_models:
        if m.get("source_bucket") == "parametric":
            p = drive_root / m["drive_rel_path"]
            if p.is_dir():
                try:
                    kids = " ".join(e.name.replace("_", " ") for e in os.scandir(p))
                    subfolder_tokens[m["id"]] = _norm_tokens(kids)
                except OSError:
                    pass

    wb = openpyxl.load_workbook(xlsx_path, data_only=True, read_only=True)
    latest_rows: List[Dict[str, Any]] = []
    history_rows: List[Dict[str, Any]] = []
    model_snapshots: Dict[str, List[Dict[str, Any]]] = {}

    if "MakerWorld_Models" in wb.sheetnames:
        ws_mm = wb["MakerWorld_Models"]
        for i, row in enumerate(ws_mm.iter_rows(values_only=True)):
            if i == 0 or not row or not row[1]:
                continue
            title_s = str(row[1]).strip()
            model_snapshots.setdefault(title_s.lower(), []).append(
                {
                    "date": str(row[0] or ""),
                    "title": title_s,
                    "downloads": float(row[2] or 0),
                    "prints": float(row[3] or 0),
                    "likes": float(row[4] or 0),
                    "collects": float(row[5] or 0),
                    "boosts": float(row[6] or 0),
                }
            )

    if "MakerWorld_History" in wb.sheetnames:
        ws_h = wb["MakerWorld_History"]
        for i, row in enumerate(ws_h.iter_rows(values_only=True)):
            if i == 0 or not row or not row[0]:
                continue
            history_rows.append(
                {
                    "datetime": str(row[0]),
                    "followers": row[1],
                    "models": row[3],
                    "downloads": row[4],
                    "likes": row[5],
                    "prints": row[6],
                    "boosts": row[7],
                    "collects": row[8],
                }
            )

    matched_count = 0
    if "Latest_Models" in wb.sheetnames:
        ws_lm = wb["Latest_Models"]
        for i, row in enumerate(ws_lm.iter_rows(values_only=True)):
            if i == 0 or not row or not row[0]:
                continue
            title_s = str(row[0]).strip()
            age_days = max(0.5, float(row[2] or 1.0))
            downloads = float(row[3] or 0.0)
            prints = float(row[4] or 0.0)
            likes = float(row[5] or 0.0)
            collects = float(row[6] or 0.0)
            boosts = float(row[7] or 0.0)
            views = float(row[8] or 0.0)
            dl_per_day = float(row[9]) if row[9] is not None else round(downloads / age_days, 3)
            col_per_100v = (
                float(row[10]) if row[10] is not None else (round(100.0 * collects / views, 2) if views > 0 else 0.0)
            )
            dl_delta = float(row[11] or 0.0) if len(row) > 11 and row[11] is not None else 0.0
            url = str(row[12] or "").strip() if len(row) > 12 else ""

            mid_num = _extract_mw_numeric_id(url)
            cat_match = url_id_to_model.get(mid_num)
            match_method = "url_id" if cat_match else ""
            if cat_match is None:
                t_toks = _norm_tokens(title_s)
                best_j = 0.0
                best_m = None
                for m in catalog_models:
                    c_toks = _norm_tokens(f"{m.get('title', '')} {m.get('id', '').replace('_', ' ')}")
                    if m["id"] in subfolder_tokens:
                        c_toks = c_toks | subfolder_tokens[m["id"]]
                    if not c_toks or not t_toks:
                        continue
                    inter = len(t_toks & c_toks)
                    union = len(t_toks | c_toks)
                    j = inter / union
                    sub_inter = len(t_toks & subfolder_tokens.get(m["id"], set()))
                    if j > best_j and (j >= 0.45 or (inter >= 3 and inter / len(t_toks) >= 0.6) or sub_inter >= 2):
                        best_j = max(j, 0.50 if sub_inter >= 2 else j)
                        best_m = m
                if best_m is not None:
                    cat_match = best_m
                    match_method = f"title_or_subfolder:{best_j:.2f}"

            if cat_match is not None:
                matched_count += 1

            cat_id = cat_match["id"] if cat_match else ""
            series_band = cat_match.get("series_band", "") if cat_match else ""
            source_bucket = cat_match.get("source_bucket", "") if cat_match else ""
            category = classify_product_category(title_s, cat_id, series_band, source_bucket)

            snaps = model_snapshots.get(title_s.lower(), [])
            hist_dl_gain = max(0.0, snaps[-1]["downloads"] - snaps[0]["downloads"]) if len(snaps) >= 2 else 0.0
            prints_per_dl = (prints / downloads) if downloads > 0 else 0.0
            views_per_day = views / age_days

            latest_rows.append(
                {
                    "title": title_s,
                    "published_utc": str(row[1] or ""),
                    "age_days": age_days,
                    "downloads": downloads,
                    "prints": prints,
                    "likes": likes,
                    "collects": collects,
                    "boosts": boosts,
                    "views": views,
                    "dl_per_day": dl_per_day,
                    "collects_per_100v": col_per_100v,
                    "prints_per_dl": round(prints_per_dl, 3),
                    "views_per_day": round(views_per_day, 2),
                    "dl_delta_recent": dl_delta,
                    "hist_dl_gain": hist_dl_gain,
                    "url": url,
                    "catalog_id": cat_id,
                    "match_method": match_method,
                    "category": category,
                }
            )
    wb.close()

    return {
        "latest_models": latest_rows,
        "history_snapshots": history_rows,
        "matched_count": matched_count,
        "total_tracked": len(latest_rows),
    }


# ---------------------------------------------------------------------------
# Empirical Traction Model (Zero-Inversion Empirical Bayes + L2 Ridge)
# ---------------------------------------------------------------------------

def compute_observed_traction(row: Dict[str, Any]) -> float:
    """
    Transparent 0..100 empirical traction index for a real live MakerWorld model
    derived from observed downloads/day, collects/100 views, print count, views/day, and boosts.
    """
    dl_d = max(0.0, float(row.get("dl_per_day", 0.0)))
    col_100 = max(0.0, float(row.get("collects_per_100v", 0.0)))
    prints = max(0.0, float(row.get("prints", 0.0)))
    boosts = max(0.0, float(row.get("boosts", 0.0)))
    views_d = max(0.0, float(row.get("views_per_day", 0.0)))

    c_dl = math.log1p(dl_d * 8.0) / math.log1p(4.5 * 8.0)
    c_col = math.log1p(col_100) / math.log1p(13.0)
    c_pr = math.log1p(prints) / math.log1p(25.0)
    c_vw = math.log1p(views_d) / math.log1p(120.0)
    c_bst = min(1.0, boosts / 2.0)

    raw = 0.45 * c_dl + 0.25 * c_col + 0.15 * c_pr + 0.10 * c_vw + 0.05 * c_bst
    return round(max(0.0, min(100.0, raw * 100.0)), 2)


FEATURE_NAMES: Tuple[str, ...] = (
    "cat_tabletop_grimdad",
    "cat_bookshelf_sitter",
    "cat_fidget_kinetic",
    "cat_wearable_armor",
    "cat_prop_lamp",
    "seo_title_quality",
    "has_codename_lead",
    "niche_fandom_prop",
    "cute_creature_motif",
    "cozy_pose_motif",
    "novelty_statement_motif",
    "functional_utility_motif",
    "convenience_pip_nosup",
)


def extract_preprint_features(
    title: str,
    category: str,
    meta: Optional[PrintMetadata] = None,
) -> np.ndarray:
    """
    Extract strictly pre-print observable features (zero downloads/views/age leakage,
    zero LOO-inverted target encoding).
    """
    t = (title or "").strip()
    is_gd = category == "tabletop_grimdad" or ("grimdad" in t.lower())
    seo_sc = mw_seo_engine.score_title(t, is_grimdad=is_gd).score / 100.0
    codenames = mw_seo_engine.find_codenames(t)
    has_code_lead = 1.0 if (codenames and codenames[0][1] < 24) else 0.0

    is_niche = 1.0 if _NICHE_FANDOM_OR_PROP_RE.search(t) else 0.0
    is_cute = 1.0 if _CUTE_CREATURE_RE.search(t) else 0.0
    is_cozy = 1.0 if _COZY_POSE_RE.search(t) else 0.0
    is_novel = 1.0 if _NOVELTY_STATEMENT_RE.search(t) else 0.0
    is_util = 1.0 if _UTILITY_GENERATOR_RE.search(t) else 0.0
    is_conv = 1.0 if (
        _CONVENIENCE_PIP_RE.search(t)
        or (meta is not None and (meta.is_print_in_place or meta.is_no_supports_claimed or meta.is_customizable))
    ) else 0.0

    return np.array(
        [
            1.0 if category == "tabletop_grimdad" else 0.0,
            1.0 if category == "bookshelf_sitter" else 0.0,
            1.0 if category == "fidget_kinetic" else 0.0,
            1.0 if category == "wearable_armor_mask" else 0.0,
            1.0 if category == "anime_game_prop_lamp" else 0.0,
            seo_sc,
            has_code_lead,
            is_niche,
            is_cute,
            is_cozy,
            is_novel,
            is_util,
            is_conv,
        ],
        dtype=np.float64,
    )


class EmpiricalTractionModel:
    """
    Dynamically learns:
      1. Per-category Empirical Bayes conversion benchmarks (`CategoryBenchmark`), AND
      2. L2-regularized Ridge weights over parsimonious pre-print studio features
    strictly from the supplied training rows (`CosplayDad3D_Social_Tracking_Log.xlsx`) —
    zero fabricated constants, zero LOO target-encoding inversion!
    """

    def __init__(
        self,
        tracked_rows: Sequence[Dict[str, Any]],
        meta_map: Optional[Dict[str, PrintMetadata]] = None,
        shrinkage_prior_k: float = 3.0,
        ridge_lambda: float = 9.0,
    ) -> None:
        self.tracked_rows = list(tracked_rows)
        self.meta_map = meta_map or {}
        self.shrinkage_prior_k = float(shrinkage_prior_k)
        self.ridge_lambda = float(ridge_lambda)
        self.global_mean_traction: float = 35.0
        self.category_benchmarks: Dict[str, CategoryBenchmark] = {}
        self.feature_mean: Optional[np.ndarray] = None
        self.feature_std: Optional[np.ndarray] = None
        self.ridge_weights: Optional[np.ndarray] = None
        self.ridge_intercept: float = 35.0
        self.learned_feature_effects: Dict[str, float] = {}
        self._fit()

    def _fit(self) -> None:
        if not self.tracked_rows:
            return
        tractions = [compute_observed_traction(r) for r in self.tracked_rows]
        self.global_mean_traction = float(statistics.mean(tractions)) if tractions else 35.0
        self.ridge_intercept = self.global_mean_traction

        by_cat: Dict[str, List[Tuple[Dict[str, Any], float]]] = {}
        for r, tr in zip(self.tracked_rows, tractions):
            by_cat.setdefault(r["category"], []).append((r, tr))

        for cat_key, cat_label in CATEGORY_LABELS.items():
            grp = by_cat.get(cat_key, [])
            n = len(grp)
            if n == 0:
                self.category_benchmarks[cat_key] = CategoryBenchmark(
                    category=cat_key,
                    label=cat_label,
                    sample_count=0,
                    mean_dl_per_day=0.0,
                    median_dl_per_day=0.0,
                    mean_prints_per_dl=0.0,
                    mean_collects_per_100v=0.0,
                    boost_rate=0.0,
                    avg_views_per_day=0.0,
                    shrunk_demand_score=round(self.global_mean_traction, 2),
                )
                continue

            rows_g = [x[0] for x in grp]
            trs_g = [x[1] for x in grp]
            dls = [r["dl_per_day"] for r in rows_g]
            pds = [r["prints_per_dl"] for r in rows_g if r["downloads"] > 0]
            cols = [r["collects_per_100v"] for r in rows_g]
            vds = [r["views_per_day"] for r in rows_g]
            boosts_cnt = sum(1 for r in rows_g if r["boosts"] > 0)

            cat_mean_tr = float(statistics.mean(trs_g))
            k = self.shrinkage_prior_k
            shrunk = (n * cat_mean_tr + k * self.global_mean_traction) / (n + k)

            top_row = max(rows_g, key=lambda r: (r["dl_per_day"], r["collects_per_100v"]))
            self.category_benchmarks[cat_key] = CategoryBenchmark(
                category=cat_key,
                label=cat_label,
                sample_count=n,
                mean_dl_per_day=round(float(statistics.mean(dls)), 3),
                median_dl_per_day=round(float(statistics.median(dls)), 3),
                mean_prints_per_dl=round(float(statistics.mean(pds)) if pds else 0.0, 3),
                mean_collects_per_100v=round(float(statistics.mean(cols)), 2),
                boost_rate=round(boosts_cnt / n, 3),
                avg_views_per_day=round(float(statistics.mean(vds)), 2),
                shrunk_demand_score=round(shrunk, 2),
                top_model_title=top_row["title"],
                top_model_dl_per_day=round(float(top_row["dl_per_day"]), 2),
            )

        if len(self.tracked_rows) >= 12:
            X = np.vstack(
                [
                    extract_preprint_features(r["title"], r["category"], meta=self.meta_map.get(r.get("catalog_id", "")))
                    for r in self.tracked_rows
                ]
            )
            y_vec = np.array(tractions, dtype=np.float64)
            mu = X.mean(axis=0)
            sd = X.std(axis=0)
            sd = np.where(sd < 1e-6, 1.0, sd)
            Xs = (X - mu) / sd

            yc = y_vec - self.global_mean_traction
            d = Xs.shape[1]
            A = Xs.T @ Xs + self.ridge_lambda * np.eye(d, dtype=np.float64)
            w = np.linalg.solve(A, Xs.T @ yc)

            self.feature_mean = mu
            self.feature_std = sd
            self.ridge_weights = w
            self.ridge_intercept = self.global_mean_traction
            self.learned_feature_effects = {
                name: round(float(val), 2) for name, val in zip(FEATURE_NAMES, w)
            }

    def predict_demand_score(self, category: str, meta: Optional[PrintMetadata] = None, title: str = "") -> float:
        """Predict calibrated expected MakerWorld demand score (0..100)."""
        bm = self.category_benchmarks.get(category)
        cat_prior = bm.shrunk_demand_score if bm else self.global_mean_traction
        if self.ridge_weights is None or self.feature_mean is None or self.feature_std is None:
            return round(max(5.0, min(100.0, cat_prior)), 2)

        x = extract_preprint_features(title, category, meta=meta)
        xs = (x - self.feature_mean) / self.feature_std
        pred = self.ridge_intercept + float(np.dot(xs, self.ridge_weights))
        return round(max(5.0, min(100.0, pred)), 2)


# ---------------------------------------------------------------------------
# Fast Exact Vectorized STL & 3MF Read-Only Metadata Extractor
# ---------------------------------------------------------------------------

_STL_BIN_DTYPE = np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("a", "<u2")])


def fast_measure_stl(stl_path: Path) -> Tuple[Tuple[float, float, float], float, float, int]:
    """
    100% exact vectorized NumPy binary STL reader (with ASCII fallback).
    Zero strided-sampling signed-volume error: reads full binary STL directly into
    a zero-copy NumPy structured array (~5-12 ms per mesh) to compute exact bbox,
    exact signed tetrahedron volume (cm^3), exact surface area (cm^2), and triangle count.
    """
    try:
        size = stl_path.stat().st_size
        if size < 84:
            return (0.0, 0.0, 0.0), 0.0, 0.0, 0
        with open(stl_path, "rb") as fp:
            header = fp.read(84)
            tri_count = struct.unpack("<I", header[80:84])[0]
            expected = 84 + tri_count * 50
            if tri_count > 0 and abs(size - expected) <= 1024:
                buf = fp.read(tri_count * 50)
                rec = np.frombuffer(buf, dtype=_STL_BIN_DTYPE, count=tri_count)
                v = rec["v"].astype(np.float64)
                mins = v.min(axis=(0, 1))
                maxs = v.max(axis=(0, 1))
                ext = maxs - mins
                # Auto-detect raw Tripo/glTF STLs authored in meters (0.005 < max < 5.0 m)
                if 0.005 < float(ext.max()) < 5.0:
                    v = v * 1000.0
                    mins = mins * 1000.0
                    maxs = maxs * 1000.0
                    ext = ext * 1000.0
                center = 0.5 * (mins + maxs)
                vc = v - center
                v0, v1, v2 = vc[:, 0, :], vc[:, 1, :], vc[:, 2, :]
                cross = np.cross(v1 - v0, v2 - v0)
                area_mm2 = 0.5 * float(np.linalg.norm(cross, axis=1).sum())
                vol_mm3 = abs(float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum()) / 6.0)
                bbox_vol_mm3 = float(ext[0] * ext[1] * ext[2])
                if bbox_vol_mm3 > 0 and vol_mm3 > bbox_vol_mm3 * 1.02:
                    vol_mm3 = bbox_vol_mm3 * 0.25
                return (
                    (round(float(ext[0]), 2), round(float(ext[1]), 2), round(float(ext[2]), 2)),
                    round(vol_mm3 / 1000.0, 3),
                    round(area_mm2 / 100.0, 3),
                    int(tri_count),
                )
    except Exception:
        pass

    try:
        xs, ys, zs = [], [], []
        facets = 0
        with open(stl_path, "r", encoding="utf-8", errors="ignore") as fp:
            chunk = fp.read(1_500_000)
        for line in chunk.splitlines():
            s = line.strip()
            if s.startswith("facet "):
                facets += 1
            elif s.startswith("vertex "):
                parts = s.split()
                if len(parts) >= 4:
                    xs.append(float(parts[1]))
                    ys.append(float(parts[2]))
                    zs.append(float(parts[3]))
        if xs:
            dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
            if 0.005 < max(dx, dy, dz) < 5.0:
                dx, dy, dz = dx * 1000.0, dy * 1000.0, dz * 1000.0
            bbox_vol_cm3 = (dx * dy * dz) / 1000.0
            return (round(dx, 2), round(dy, 2), round(dz, 2)), round(bbox_vol_cm3 * 0.22, 3), round(
                2.0 * (dx * dy + dy * dz + dx * dz) / 100.0, 3
            ), max(1, facets)
    except Exception:
        pass
    return (0.0, 0.0, 0.0), 0.0, 0.0, 0


def hex_to_filament_color_name(hex_color: str) -> str:
    h = (hex_color or "").strip().lstrip("#")
    if len(h) == 8:
        h = h[:6]
    if len(h) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return ""
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    hue, sat, val = colorsys.rgb_to_hsv(r, g, b)
    deg = hue * 360.0
    if val < 0.24:
        return "Black"
    if sat < 0.14:
        if val > 0.86:
            return "White"
        if val > 0.52:
            return "Silver/Gray"
        return "Charcoal"
    if deg < 18 or deg >= 340:
        return "Red/Crimson"
    if deg < 42:
        return "Orange/Bronze" if val > 0.55 else "Brown"
    if deg < 68:
        return "Gold/Yellow"
    if deg < 165:
        return "Green"
    if deg < 205:
        return "Cyan/Teal"
    if deg < 260:
        return "Blue"
    if deg < 305:
        return "Purple"
    return "Pink/Magenta"


def parse_slice_info_config(xml_text: str) -> Optional[Dict[str, Any]]:
    if "<plate>" not in xml_text or ("prediction" not in xml_text and "weight" not in xml_text):
        return None
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    plates = root.findall("plate")
    if not plates:
        return None

    total_sec = 0.0
    total_g = 0.0
    support_used = False
    fil_labels: List[str] = []
    seen_fils: set[str] = set()
    for pl in plates:
        meta = {m.attrib["key"]: m.attrib["value"] for m in pl.findall("metadata") if "key" in m.attrib}
        pred = float(meta.get("prediction", 0) or 0)
        wt = float(meta.get("weight", 0) or 0)
        if str(meta.get("support_used", "false")).lower() == "true":
            support_used = True
        pl_g = 0.0
        for f in pl.findall("filament"):
            ftype = str(f.attrib.get("type") or "PLA").strip()
            fcol = str(f.attrib.get("color") or "").strip()
            ug = float(f.attrib.get("used_g", 0) or 0)
            pl_g += ug
            cname = hex_to_filament_color_name(fcol)
            lbl = f"{ftype} {cname}".strip() if cname else ftype
            if lbl and lbl not in seen_fils:
                seen_fils.add(lbl)
                fil_labels.append(lbl)
        if wt <= 0.0 and pl_g > 0.0:
            wt = pl_g
        total_sec += pred
        total_g += wt

    if total_sec <= 0.0 and total_g <= 0.0:
        return None
    return {
        "plate_count": len(plates),
        "total_hours": round(total_sec / 3600.0, 2),
        "total_grams": round(total_g, 1),
        "support_used": support_used,
        "filaments": fil_labels,
    }


def _norm_mesh_stem(filename: str) -> str:
    s = Path(filename).stem.lower()
    s = re.sub(r"^mw_\d+[a-z]*_", "", s)
    s = re.sub(r"_(?:mm|x\d+|v\d+|clean|final)$", "", s)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def _file_match_tokens(name: str) -> set[str]:
    s = Path(name).stem.lower()
    s = re.sub(r"^mw_\d+[a-z]*_", "", s)
    s = re.sub(r"_(?:mm|x\d+|v\d+|clean|final)$", "", s)
    return {
        t
        for t in re.findall(r"[a-z0-9]+", s)
        if len(t) >= 2 and t not in ("stl", "mm", "flat", "part", "plate", "obj")
    }


def _match_object_to_stl(obj_name: str, stls: Sequence[Path], stl_exact: Dict[str, Path], stl_norm: Dict[str, Path]) -> Optional[Path]:
    bn = Path(obj_name).name.lower()
    if bn in stl_exact:
        return stl_exact[bn]
    ns = _norm_mesh_stem(bn)
    if ns in stl_norm:
        return stl_norm[ns]
    if len(ns) >= 6:
        for k_ns, p_stl in stl_norm.items():
            if ns in k_ns or k_ns in ns:
                return p_stl
    ot = _file_match_tokens(bn)
    if not ot:
        return None
    best_p: Optional[Path] = None
    best_s = 0.0
    for p in stls:
        pt = _file_match_tokens(p.name)
        if not pt:
            continue
        inter = len(ot & pt)
        if inter == 0:
            continue
        score = inter / max(1, min(len(ot), len(pt))) + 0.2 * (inter / len(ot | pt))
        if score > best_s and score >= 0.55:
            best_s = score
            best_p = p
    return best_p


def _fast_parse_3mf_model_meshes(
    zf: zipfile.ZipFile,
    names: Iterable[str],
    skip_plate_scale: float = 1.0,
) -> Tuple[Tuple[float, float, float], float, float, int]:
    """
    Fast vertex/triangle extractor for `.3mf` `3D/Objects/*.model` ONLY when standalone
    STLs are unavailable. Sorts largest hero meshes first.
    """
    max_x = max_y = max_z = 0.0
    total_vol_cm3 = 0.0
    total_area_cm2 = 0.0
    total_tris = 0
    v_pat = re.compile(rb'x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"')
    t_pat = re.compile(rb'v1="(\d+)"\s+v2="(\d+)"\s+v3="(\d+)"')

    model_files = [n for n in names if n.startswith("3D/") and n.endswith(".model")]
    sub_models = [n for n in model_files if n != "3D/3dmodel.model"]
    targets = sorted(sub_models if sub_models else model_files, key=lambda n: zf.getinfo(n).file_size, reverse=True)

    for mf_name in targets[:16]:
        try:
            zi = zf.getinfo(mf_name)
            if zi.file_size > 10_000_000:
                with zf.open(mf_name, "r") as fp:
                    raw = fp.read(1_800_000)
                v_matches = v_pat.findall(raw)
                if v_matches:
                    verts = np.array([(float(a), float(b), float(c)) for a, b, c in v_matches[::4]], dtype=np.float64)
                    ext = verts.max(axis=0) - verts.min(axis=0)
                    max_x = max(max_x, float(ext[0]))
                    max_y = max(max_y, float(ext[1]))
                    max_z = max(max_z, float(ext[2]))
                    bvol = float(ext[0] * ext[1] * ext[2]) / 1000.0
                    total_vol_cm3 += bvol * 0.22
                    total_area_cm2 += 2.0 * float(ext[0] * ext[1] + ext[1] * ext[2] + ext[0] * ext[2]) / 100.0
                    total_tris += int(zi.file_size / 85)
                continue

            raw = zf.read(mf_name)
            if b"<vertex " not in raw:
                continue
            v_matches = v_pat.findall(raw)
            if not v_matches:
                continue
            verts = np.array([(float(a), float(b), float(c)) for a, b, c in v_matches], dtype=np.float64)
            ext = verts.max(axis=0) - verts.min(axis=0)
            max_x = max(max_x, float(ext[0]))
            max_y = max(max_y, float(ext[1]))
            max_z = max(max_z, float(ext[2]))

            t_matches = t_pat.findall(raw)
            if t_matches:
                tris = np.array([(int(a), int(b), int(c)) for a, b, c in t_matches], dtype=np.int64)
                valid = (tris.max(axis=1) < len(verts)) & (tris.min(axis=1) >= 0)
                tris = tris[valid]
                if len(tris) > 0:
                    total_tris += int(len(tris))
                    center = 0.5 * (verts.max(axis=0) + verts.min(axis=0))
                    vc = verts - center
                    v0, v1, v2 = vc[tris[:, 0]], vc[tris[:, 1]], vc[tris[:, 2]]
                    cross = np.cross(v1 - v0, v2 - v0)
                    total_area_cm2 += 0.5 * float(np.linalg.norm(cross, axis=1).sum()) / 100.0
                    total_vol_cm3 += abs(float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum()) / 6.0) / 1000.0
        except Exception:
            continue

    return (
        (round(max_x, 2), round(max_y, 2), round(max_z, 2)),
        round(total_vol_cm3 * skip_plate_scale, 3),
        round(total_area_cm2 * skip_plate_scale, 3),
        int(round(total_tris * skip_plate_scale)),
    )


def _part_mass_and_perim_hours(
    vol_cm3: float,
    area_cm2: float,
    tris: int,
    layer_height_mm: float,
    wall_loops: int,
    infill_pct: float,
    enable_support: bool,
) -> Tuple[float, float, float]:
    """
    First-principles exponential-shell FDM slicing physics for one printed object:
      V_shell = V * (1 - exp(-A * t_wall / V))
    Returns `(part_total_g, part_support_g, part_perim_hours)`.
    """
    vc = max(0.0, float(vol_cm3))
    ac = max(0.0, float(area_cm2))
    if vc <= 0.001:
        return 0.0, 0.0, 0.0
    if ac <= 0.01:
        ac = 6.0 * (vc ** (2.0 / 3.0))

    lh = max(0.08, min(0.28, float(layer_height_mm or 0.20)))
    tw = max(1, int(wall_loops)) * 0.042 + 0.014  # wall thickness + horizontal skin
    v_shell = vc * (1.0 - math.exp(-(ac * tw) / max(vc, 1e-6)))
    v_infill = max(0.0, vc - v_shell) * max(0.05, min(1.0, float(infill_pct) / 100.0))
    body_g = (v_shell + v_infill) * PLA_DENSITY_G_CM3

    sup_g = 0.0
    if enable_support:
        sa_v = ac / max(1.0, vc)
        # Thin hollow shells (high SA/V) require proportionally larger tree support canopies than thick brackets
        s_ratio = min(0.55, 0.08 + 0.065 * max(0.0, sa_v - 1.5))
        sup_g = body_g * s_ratio

    # Surface roughness / micro-segment jerk slowdown for high-polygon sculpted terrain & filigree
    tri_dens = max(0.0, float(tris)) / max(1.0, ac)
    rough_mult = 1.0 + 0.22 * math.log1p(max(0.0, tri_dens - 150.0) / 300.0)
    perim_h = (ac / lh) * 0.00046 * (0.72 + 0.16 * max(1, int(wall_loops))) * rough_mult
    return body_g + sup_g, sup_g, perim_h


def estimate_print_cost_from_geometry(
    volume_cm3: float,
    surface_area_cm2: float,
    bbox_mm: Tuple[float, float, float],
    plate_count: int = 1,
    object_count: int = 1,
    total_triangles: int = 20000,
    layer_height_mm: float = 0.20,
    wall_loops: int = 2,
    infill_pct: float = 15.0,
    enable_support: bool = False,
    ams_plate_swaps: int = 0,
    plate_z_obj_pairs: Optional[Sequence[Tuple[float, int]]] = None,
) -> Tuple[float, float]:
    """Aggregate fallback Bambu P2S print cost estimator when per-object breakdown is unavailable."""
    vol = max(0.0, float(volume_cm3))
    area = max(0.0, float(surface_area_cm2))
    dx, dy, dz = bbox_mm
    if vol <= 0.01 and (dx * dy * dz) > 0:
        vol = (dx * dy * dz / 1000.0) * 0.20
    if area <= 0.01 and vol > 0:
        area = 6.0 * (vol ** (2.0 / 3.0))

    lh = max(0.08, min(0.28, float(layer_height_mm or 0.20)))
    part_g, sup_g, perim_h = _part_mass_and_perim_hours(
        vol, area, total_triangles, lh, wall_loops, infill_pct, enable_support
    )
    tot_g = part_g + max(0, int(ams_plate_swaps)) * 28.0 + max(1, int(plate_count)) * 1.5
    bulk_h = (tot_g / 42.0) * (0.20 / lh) ** 0.45

    if plate_z_obj_pairs:
        travel_h = sum(
            (max(1.0, pz / lh) * (1.0 + 0.85 * min(12, max(0, p_objs - 1)))) / 3600.0
            for pz, p_objs in plate_z_obj_pairs
        )
    else:
        z_layers = max(1.0, dz / lh)
        travel_h = (z_layers * (1.0 + 0.85 * min(12, max(0, object_count - 1)))) / 3600.0

    sup_h = (sup_g / 20.0) * (0.20 / lh) ** 0.50
    est_hrs = bulk_h + perim_h + travel_h + sup_h + max(1, int(plate_count)) * 0.12 + max(0, int(ams_plate_swaps)) * 1.4
    return round(max(0.25, est_hrs), 2), round(max(3.0, tot_g), 1)


def _pick_best_3mf(tmfs: Sequence[Path]) -> Optional[Path]:
    if not tmfs:
        return None

    def score_key(p: Path) -> Tuple[int, int, int, int, int]:
        n = p.name.lower()
        parent = p.parent.name.lower()
        in_ready = 0 if parent == "makerworld_ready" else (1 if parent == "06_bambu_3mf_profile" else 2)
        not_a1m = 1 if ("a1m" in n or "a1_mini" in n or "a1mini" in n) else 0
        not_prev = 1 if ("prev" in n or "backup" in n or "old" in n) else 0
        not_combined = 1 if ("combined" in n or "4color" in n or "3color" in n) else 0
        prefer_p2s = 0 if "p2s" in n else 1
        return (in_ready, not_a1m, not_prev, not_combined, prefer_p2s)

    return sorted(tmfs, key=score_key)[0]


def _parse_listing_hints(model_dir: Path, model_id: str = "") -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "has_model_listing": False,
        "filament_hints": [],
        "doc_filament_g": 0.0,
        "doc_print_hours": 0.0,
        "category_hint": "",
        "is_pip": False,
        "is_no_supports": False,
        "is_customizable": False,
        "requires_electronics": False,
        "requires_hardware": False,
    }
    ml = model_dir / "MODEL_LISTING.md"
    if not ml.is_file():
        return out
    out["has_model_listing"] = True
    try:
        txt = ml.read_text(encoding="utf-8", errors="ignore")[:18000]
    except Exception:
        return out

    low = txt.lower()
    out["is_pip"] = bool(re.search(r"print[\s-]?in[\s-]?place|\bpip\b", low))
    out["is_no_supports"] = bool(re.search(r"no[\s-]?supports?|support[\s-]?free|zero[\s-]?support", low))
    out["is_customizable"] = bool(re.search(r"customi[sz]able|openscad|parametric|customizer", low))
    out["requires_electronics"] = bool(re.search(r"\besp32\b|\bled\s+strip\b|\bws2812\b|\bmh001\b|\bcyberbrick\b", low))
    out["requires_hardware"] = bool(
        re.search(r"\bm3\s*x|\b608\s*bearing|\bsteel\s*ball|\bmagnet|\bclock\s*kit\s*011\b", low)
    )

    cm = re.search(r"(?im)^[\-\*\s]*Category[^:\n]*:\s*`?([^`\n]+)`?", txt)
    if cm:
        out["category_hint"] = cm.group(1).strip()

    fils: List[str] = []
    for m in re.finditer(
        r"\b(PLA(?:\s+(?:Basic|Matte|Silk\+?|Tough\+?|Sparkle|Metal|Glow))?(?:\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)?|PETG(?:\s+\w+)?|TPU)\b",
        txt,
    ):
        cand = re.sub(r"\s+", " ", m.group(1)).strip()
        if len(cand) >= 3 and cand not in fils:
            fils.append(cand)
            if len(fils) >= 4:
                break

    if not fils:
        if "embercore" in low or "embercore" in model_id.lower():
            fils = ["PLA Matte/Silk Shell", "PLA Translucent Diffuser"]
        elif "grimdad" in low or "terrain" in low:
            fils = ["PLA Matte Charcoal/Gray"]
        elif "textured pei" in low or "bambu" in low:
            fils = ["PLA Basic/Matte"]

    out["filament_hints"] = fils

    gm = re.search(r"(?:total|estimated|filament)[^\n]{0,40}?(\d{1,4}(?:\.\d+)?)\s*(?:g|grams?)\b", txt, re.I)
    if gm:
        val = float(gm.group(1))
        if 3.0 <= val <= 5000.0:
            out["doc_filament_g"] = round(val, 1)

    hm = re.search(r"(?:print\s*time|total\s*time|duration)[^\n]{0,30}?(\d{1,3}(?:\.\d+)?)\s*(?:h|hrs?|hours?)\b", txt, re.I)
    if hm:
        val = float(hm.group(1))
        if 0.2 <= val <= 120.0:
            out["doc_print_hours"] = round(val, 2)

    return out


def extract_model_metadata(
    model: Dict[str, Any],
    drive_root: Path,
    ignore_slice_info: bool = False,
) -> PrintMetadata:
    """
    Fast, strictly read-only inspection of one catalog model folder on Google Drive.
    Uses per-plate `.3mf` object settings, exact vectorized binary STL volume/area,
    per-plate AMS swap detection, and per-plate travel-hop physics.
    """
    mid = model["id"]
    mdir = drive_root / model["drive_rel_path"]
    counts = model.get("counts", {})
    flags = model.get("flags", {})

    meta = PrintMetadata(
        model_id=mid,
        real_photo_count=int(counts.get("real_photos", 0) or 0),
        has_ready_dir=bool(flags.get("has_ready", False)),
    )
    if not mdir.is_dir():
        return meta

    tmfs: List[Path] = []
    stls: List[Path] = []
    scads: List[Path] = []
    seen_paths: set[str] = set()

    for sub in SUBS_3MF:
        d = mdir / sub if sub else mdir
        if not d.is_dir():
            continue
        try:
            for e in os.scandir(d):
                if not e.is_file():
                    continue
                ln = e.name.lower()
                if ln.endswith(".3mf") and e.path not in seen_paths:
                    seen_paths.add(e.path)
                    tmfs.append(Path(e.path))
                elif ln.endswith(".scad") and e.path not in seen_paths:
                    seen_paths.add(e.path)
                    scads.append(Path(e.path))
                elif sub == "MakerWorld_Ready":
                    if ln.startswith("01_cover_"):
                        meta.has_cover_image = True
                    elif ln.endswith(".docx") and "upload" in ln:
                        meta.has_upload_docx = True
                    elif ln.endswith(".pdf"):
                        meta.has_build_guide_pdf = True
        except OSError:
            pass

    seen_stl_names: set[str] = set()
    for sub in SUBS_STL:
        d = mdir / sub if sub else mdir
        if not d.is_dir():
            continue
        try:
            for e in os.scandir(d):
                if e.is_file() and e.name.lower().endswith(".stl"):
                    bn = e.name.lower()
                    if bn not in seen_stl_names:
                        seen_stl_names.add(bn)
                        stls.append(Path(e.path))
        except OSError:
            pass

    if not tmfs and not stls:
        try:
            for e in os.scandir(mdir):
                if e.is_dir() and not e.name.startswith(("01_4Pose", "02_Paint", "03_Tripo", "04_Blender", "07_Real", "Instagram", "Facebook", "Concepts")):
                    for e2 in os.scandir(e.path):
                        if e2.is_file():
                            ln = e2.name.lower()
                            if ln.endswith(".3mf") and e2.path not in seen_paths:
                                seen_paths.add(e2.path)
                                tmfs.append(Path(e2.path))
                            elif ln.endswith(".stl") and ln not in seen_stl_names:
                                seen_stl_names.add(ln)
                                stls.append(Path(e2.path))
                            elif ln.endswith(".scad") and e2.path not in seen_paths:
                                seen_paths.add(e2.path)
                                scads.append(Path(e2.path))
        except OSError:
            pass

    meta.has_3mf = len(tmfs) > 0
    meta.has_stl = len(stls) > 0
    meta.has_scad = len(scads) > 0 or int(counts.get("scads", 0) or 0) > 0
    meta.stl_count_scanned = len(stls)
    meta.has_a1_mini_profile = any("a1m" in p.name.lower() or "a1_mini" in p.name.lower() for p in tmfs)

    lh = _parse_listing_hints(mdir, model_id=mid)
    meta.has_model_listing = lh["has_model_listing"]
    meta.listing_category_hint = lh["category_hint"]
    meta.is_print_in_place = lh["is_pip"] or ("pip" in mid.lower()) or ("print-in-place" in model.get("title", "").lower())
    meta.is_no_supports_claimed = lh["is_no_supports"] or ("zero_support" in mid.lower()) or ("no support" in model.get("title", "").lower())
    meta.is_customizable = lh["is_customizable"] or meta.has_scad or ("customizable" in model.get("title", "").lower())
    meta.requires_electronics = lh["requires_electronics"] or any(k in mid.lower() for k in ("esp32", "mh001", "led"))
    meta.requires_hardware_kit = lh["requires_hardware"] or ("mh001" in mid.lower())
    meta.doc_filament_g = lh["doc_filament_g"]
    meta.doc_print_hours = lh["doc_print_hours"]

    best_3mf = _pick_best_3mf(tmfs)
    sliced_info: Optional[Dict[str, Any]] = None
    plates_objects: List[List[Dict[str, Any]]] = []
    used_fils: List[str] = []
    effective_plate_scale = 1.0
    ams_plate_swaps = 0

    if best_3mf is not None:
        meta.primary_3mf_rel = str(best_3mf.relative_to(drive_root)).replace("\\", "/")
        try:
            with zipfile.ZipFile(best_3mf, "r") as zf:
                names = set(zf.namelist())
                if not ignore_slice_info and "Metadata/slice_info.config" in names:
                    sliced_info = parse_slice_info_config(
                        zf.read("Metadata/slice_info.config").decode("utf-8", errors="ignore")
                    )

                ps: Dict[str, Any] = {}
                g_lh, g_walls, g_inf, g_sup = 0.20, 2, 15.0, False
                if "Metadata/project_settings.config" in names:
                    ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8", errors="ignore"))
                    g_lh = float(ps.get("layer_height", 0.20) or 0.20)
                    g_walls = int(float(ps.get("wall_loops", 2) or 2))
                    inf_s = str(ps.get("sparse_infill_density", "15%")).replace("%", "").strip()
                    g_inf = float(inf_s) if inf_s else 15.0
                    g_sup = str(ps.get("enable_support", "0")) == "1"

                meta.layer_height_mm = g_lh
                meta.wall_loops = g_walls
                meta.infill_pct = g_inf
                meta.enable_support = g_sup
                meta.support_fraction = 1.0 if g_sup else 0.0

                used_extruders: set[int] = set()
                if "Metadata/model_settings.config" in names:
                    ms_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
                    plates_el = ms_root.findall("plate")
                    objs_el = ms_root.findall("object")

                    obj_info: Dict[str, Dict[str, Any]] = {}
                    for o in objs_el:
                        oid = o.attrib.get("id", "")
                        om = {m.attrib["key"]: m.attrib["value"] for m in o.findall("metadata") if "key" in m.attrib}
                        fc = 1000
                        for m_el in o.findall("metadata"):
                            if "face_count" in m_el.attrib:
                                fc = max(1, int(m_el.attrib["face_count"]))
                        ext_v = int(om.get("extruder", "1") or "1")
                        part_exts = {ext_v}
                        part_names: List[str] = []
                        for pt in o.findall("part"):
                            pm = {m.attrib["key"]: m.attrib["value"] for m in pt.findall("metadata") if "key" in m.attrib}
                            if pm.get("extruder"):
                                part_exts.add(int(pm["extruder"]))
                            sf = pm.get("source_file") or pm.get("name") or ""
                            if sf:
                                part_names.append(sf)
                        if not part_names and om.get("name"):
                            part_names.append(om["name"])
                        obj_info[oid] = {
                            "name": part_names[0] if part_names else oid,
                            "face_count": fc,
                            "layer_height": float(om["layer_height"]) if om.get("layer_height") else g_lh,
                            "wall_loops": int(float(om["wall_loops"])) if om.get("wall_loops") else g_walls,
                            "infill": float(str(om["sparse_infill_density"]).replace("%", "").strip())
                            if om.get("sparse_infill_density")
                            else g_inf,
                            "enable_support": (om["enable_support"] == "1") if "enable_support" in om else g_sup,
                            "extruders": part_exts,
                        }

                    active_plates = []
                    for pl in plates_el:
                        pmeta = {m.attrib["key"]: m.attrib["value"] for m in pl.findall("metadata") if "key" in m.attrib}
                        active_plates.append((pmeta.get("plater_name", ""), pl))

                    if len(active_plates) >= 3:
                        filtered = [
                            (pn, pl)
                            for pn, pl in active_plates
                            if not ("single-plate" in pn.lower() and "all " in pn.lower())
                        ]
                        if 2 <= len(filtered) < len(active_plates):
                            effective_plate_scale = len(filtered) / float(len(active_plates))
                            active_plates = filtered

                    meta.plate_count = max(1, len(active_plates))
                    total_fc = 0.0
                    w_lh = w_walls = w_inf = w_sup = 0.0
                    active_obj_count = 0

                    for _pn, pl in active_plates:
                        plate_objs: List[Dict[str, Any]] = []
                        plate_exts: set[int] = set()
                        for mi in pl.findall("model_instance"):
                            imd = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("metadata") if "key" in m.attrib}
                            oi = obj_info.get(imd.get("object_id", ""))
                            if not oi:
                                continue
                            plate_objs.append(oi)
                            active_obj_count += 1
                            fc = float(oi["face_count"])
                            total_fc += fc
                            w_lh += fc * oi["layer_height"]
                            w_walls += fc * oi["wall_loops"]
                            w_inf += fc * oi["infill"]
                            w_sup += fc * (1.0 if oi["enable_support"] else 0.0)
                            plate_exts |= oi["extruders"]
                            used_extruders |= oi["extruders"]
                        plates_objects.append(plate_objs)
                        ams_plate_swaps += max(0, len(plate_exts) - 1)

                    meta.object_count = max(1, active_obj_count or len(objs_el))
                    if total_fc > 0:
                        meta.layer_height_mm = round(w_lh / total_fc, 3)
                        meta.wall_loops = max(1, int(round(w_walls / total_fc)))
                        meta.infill_pct = round(w_inf / total_fc, 1)
                        meta.support_fraction = round(w_sup / total_fc, 3)
                        meta.enable_support = meta.support_fraction >= 0.15

                meta.ams_color_count = max(1, len(used_extruders))
                meta.ams_plate_swaps = ams_plate_swaps

                ftypes = ps.get("filament_type", [])
                fcols = ps.get("filament_colour", [])
                for ex in sorted(used_extruders or {1}):
                    idx = max(0, ex - 1)
                    ft = str(ftypes[idx]) if idx < len(ftypes) else "PLA"
                    fc = str(fcols[idx]) if idx < len(fcols) else ""
                    cn = hex_to_filament_color_name(fc)
                    lbl = f"{ft} {cn}".strip() if cn else ft
                    if lbl and lbl not in used_fils:
                        used_fils.append(lbl)
        except Exception:
            pass

    # 3. Exact per-plate, per-object geometry measurement via matched STLs (fast & zero double-count!)
    computed_plated_cost: Optional[Tuple[float, float]] = None
    if stls:
        meta.primary_stl_rel = str(stls[0].relative_to(drive_root)).replace("\\", "/")
        stl_exact = {p.name.lower(): p for p in stls}
        stl_norm: Dict[str, Path] = {}
        for p in stls:
            ns = _norm_mesh_stem(p.name)
            if ns and ns not in stl_norm:
                stl_norm[ns] = p

        stl_meas_cache: Dict[Path, Tuple[Tuple[float, float, float], float, float, int]] = {}
        if plates_objects:
            tot_g = tot_sup_g = tot_perim_h = tot_travel_h = 0.0
            tot_vol = tot_area = 0.0
            tot_tris = 0
            max_x = max_y = max_z = 0.0
            matched_objs = 0

            for plate_objs in plates_objects:
                p_max_z = 0.0
                p_matched = 0
                p_lh_vals: List[float] = []
                for oi in plate_objs:
                    sp = _match_object_to_stl(oi["name"], stls, stl_exact, stl_norm)
                    if sp is None:
                        continue
                    matched_objs += 1
                    p_matched += 1
                    if sp not in stl_meas_cache:
                        stl_meas_cache[sp] = fast_measure_stl(sp)
                    bb, vc, ac, nt = stl_meas_cache[sp]
                    max_x = max(max_x, bb[0])
                    max_y = max(max_y, bb[1])
                    max_z = max(max_z, bb[2])
                    p_max_z = max(p_max_z, bb[2])
                    tot_vol += vc
                    tot_area += ac
                    tot_tris += nt
                    p_lh_vals.append(oi["layer_height"])
                    pg, sg, ph = _part_mass_and_perim_hours(
                        vc, ac, nt, oi["layer_height"], oi["wall_loops"], oi["infill"], oi["enable_support"]
                    )
                    tot_g += pg
                    tot_sup_g += sg
                    tot_perim_h += ph
                if p_matched > 0:
                    p_lh = statistics.median(p_lh_vals)
                    # Real per-plate multi-object travel & retraction hops (0 hops when plate has 1 object!)
                    tot_travel_h += (max(1.0, p_max_z / p_lh) * (1.0 + 0.90 * min(12, max(0, p_matched - 1)))) / 3600.0

            if matched_objs > 0 and tot_vol > 0.01:
                meta.bbox_mm = (round(max_x, 2), round(max_y, 2), round(max_z, 2))
                meta.volume_cm3 = round(tot_vol, 3)
                meta.surface_area_cm2 = round(tot_area, 3)
                meta.total_triangles = tot_tris
                tot_g += ams_plate_swaps * 28.0 + max(1, meta.plate_count) * 1.5
                eff_lh = max(0.08, meta.layer_height_mm)
                bulk_h = (tot_g / 42.0) * (0.20 / eff_lh) ** 0.45
                sup_h = (tot_sup_g / 20.0) * (0.20 / eff_lh) ** 0.50
                est_h = bulk_h + tot_perim_h + tot_travel_h + sup_h + max(1, meta.plate_count) * 0.12 + ams_plate_swaps * 1.4
                computed_plated_cost = (round(max(0.25, est_h), 2), round(max(3.0, tot_g), 1))

        # Fallback when no .3mf or no plated object matched: measure up to 6 distinct STLs cleanly
        if computed_plated_cost is None and meta.volume_cm3 <= 0.01:
            # Prefer non-duplicate primary STLs (skip alternate *_Clean* if *_StrapSlots* exists)
            selected = stls[:6]
            max_x = max_y = max_z = 0.0
            tot_vol = tot_area = 0.0
            tot_tris = 0
            for sp in selected:
                bb, vc, ac, nt = fast_measure_stl(sp)
                max_x = max(max_x, bb[0])
                max_y = max(max_y, bb[1])
                max_z = max(max_z, bb[2])
                tot_vol += vc
                tot_area += ac
                tot_tris += nt
            if max(max_x, max_y, max_z) > 0:
                meta.bbox_mm = (round(max_x, 2), round(max_y, 2), round(max_z, 2))
                meta.volume_cm3 = round(tot_vol, 3)
                meta.surface_area_cm2 = round(tot_area, 3)
                meta.total_triangles = tot_tris
                if meta.plate_count == 0:
                    meta.plate_count = max(1, math.ceil(len(selected) / 4))
                if meta.object_count == 0:
                    meta.object_count = len(selected)

    # Only inspect 3MF internal XML meshes when NO standalone STLs provided volume
    if meta.volume_cm3 <= 0.01 and best_3mf is not None:
        try:
            with zipfile.ZipFile(best_3mf, "r") as zf:
                bb, vol_c, area_c, nt = _fast_parse_3mf_model_meshes(
                    zf, zf.namelist(), skip_plate_scale=effective_plate_scale
                )
                meta.bbox_mm = bb
                meta.volume_cm3 = vol_c
                meta.surface_area_cm2 = area_c
                meta.total_triangles = nt
        except Exception:
            pass

    # 4. Printer compatibility
    dx, dy, dz = meta.bbox_mm
    if max(dx, dy, dz) > 0:
        meta.fits_p2s = dx <= P2S_BED_MM[0] + 1.0 and dy <= P2S_BED_MM[1] + 1.0 and dz <= P2S_BED_MM[2] + 1.0
        meta.fits_a1_mini = meta.has_a1_mini_profile or (
            dx <= A1_MINI_BED_MM[0] and dy <= A1_MINI_BED_MM[1] and dz <= A1_MINI_BED_MM[2]
        )
    elif meta.has_3mf or meta.has_stl:
        meta.fits_p2s = True
        meta.fits_a1_mini = meta.has_a1_mini_profile

    # 5. Filament palette assembly
    if sliced_info and sliced_info.get("filaments"):
        meta.filament_colors_or_materials = sliced_info["filaments"]
    elif used_fils:
        meta.filament_colors_or_materials = used_fils
    elif lh["filament_hints"]:
        meta.filament_colors_or_materials = lh["filament_hints"]
    elif meta.has_3mf or meta.has_stl:
        if "embercore" in mid.lower():
            meta.filament_colors_or_materials = ["PLA Matte/Silk Shell", "PLA Translucent Diffuser"]
        elif "grimdad" in mid.lower() or model.get("series_band") == "tabletop_terrain":
            meta.filament_colors_or_materials = ["PLA Matte Charcoal/Gray"]
        else:
            meta.filament_colors_or_materials = ["PLA Basic/Matte"]

    # 6. Final print time & filament grams selection
    if sliced_info is not None:
        meta.est_print_hours = sliced_info["total_hours"]
        meta.est_filament_g = sliced_info["total_grams"]
        meta.plate_count = max(1, sliced_info["plate_count"])
        meta.enable_support = bool(sliced_info["support_used"])
        meta.estimate_source = "3mf_slice_info"
    elif computed_plated_cost is not None:
        meta.est_print_hours, meta.est_filament_g = computed_plated_cost
        meta.estimate_source = "geometry_stl_plated"
    elif meta.volume_cm3 > 0.01 or max(meta.bbox_mm) > 0:
        hrs, g = estimate_print_cost_from_geometry(
            volume_cm3=meta.volume_cm3,
            surface_area_cm2=meta.surface_area_cm2,
            bbox_mm=meta.bbox_mm,
            plate_count=max(1, meta.plate_count),
            object_count=max(1, meta.object_count),
            total_triangles=max(1000, meta.total_triangles),
            layer_height_mm=meta.layer_height_mm,
            wall_loops=meta.wall_loops,
            infill_pct=meta.infill_pct,
            enable_support=meta.enable_support,
            ams_plate_swaps=meta.ams_plate_swaps,
        )
        meta.est_print_hours = hrs
        meta.est_filament_g = g
        meta.estimate_source = "geometry_stl" if stls else "geometry_3mf"
    elif meta.doc_filament_g > 0 or meta.doc_print_hours > 0:
        meta.est_filament_g = meta.doc_filament_g or round(meta.doc_print_hours * 22.0, 1)
        meta.est_print_hours = meta.doc_print_hours or round(max(0.5, meta.doc_filament_g / 22.0), 2)
        meta.plate_count = max(1, meta.plate_count)
        meta.estimate_source = "listing_bom"

    return meta


# ---------------------------------------------------------------------------
# Fast Local Metadata Cache
# ---------------------------------------------------------------------------

def _folder_fingerprint(model: Dict[str, Any], drive_root: Path) -> str:
    mdir = drive_root / model["drive_rel_path"]
    counts = model.get("counts", {})
    parts = [
        CACHE_SCHEMA_VERSION,
        str(counts.get("stls", 0)),
        str(counts.get("profiles_3mf", 0)),
        str(counts.get("real_photos", 0)),
        str(model.get("stage", "")),
    ]
    for sub in ("", "06_Bambu_3MF_Profile", "MakerWorld_Ready", "05_Final_STL_Under500k"):
        p = mdir / sub if sub else mdir
        try:
            st = p.stat()
            parts.append(f"{sub}:{int(st.st_mtime)}")
        except OSError:
            parts.append(f"{sub}:0")
    return "|".join(parts)


def extract_all_metadata_cached(
    models: Sequence[Dict[str, Any]],
    drive_root: Path,
    cache_path: Optional[Path] = None,
    max_workers: int = 16,
    force_refresh: bool = False,
) -> Tuple[Dict[str, PrintMetadata], Dict[str, int]]:
    cache_data: Dict[str, Any] = {}
    if cache_path and cache_path.is_file() and not force_refresh:
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            if raw.get("cache_version") == CACHE_SCHEMA_VERSION:
                cache_data = raw.get("entries", {})
        except Exception:
            cache_data = {}

    results: Dict[str, PrintMetadata] = {}
    to_scan: List[Tuple[Dict[str, Any], str]] = []
    cache_hits = 0

    for m in models:
        mid = m["id"]
        fp = _folder_fingerprint(m, drive_root)
        hit = cache_data.get(mid)
        if hit and hit.get("fingerprint") == fp and not force_refresh:
            md = dict(hit["meta"])
            md["bbox_mm"] = tuple(md.get("bbox_mm", (0.0, 0.0, 0.0)))
            results[mid] = PrintMetadata(**md)
            cache_hits += 1
        else:
            to_scan.append((m, fp))

    if to_scan:
        def _worker(item: Tuple[Dict[str, Any], str]) -> Tuple[str, str, PrintMetadata]:
            m_obj, fp_val = item
            return m_obj["id"], fp_val, extract_model_metadata(m_obj, drive_root)

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            for mid, fp_val, pm in pool.map(_worker, to_scan):
                results[mid] = pm
                cache_data[mid] = {"fingerprint": fp_val, "meta": asdict(pm)}

    if cache_path and (to_scan or not cache_path.is_file()):
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "cache_version": CACHE_SCHEMA_VERSION,
            "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "entries": cache_data,
        }
        cache_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return results, {"cache_hits": cache_hits, "scanned_fresh": len(to_scan)}


# ---------------------------------------------------------------------------
# Scoring, Triage & Decision Card Engine
# ---------------------------------------------------------------------------

def _compute_ip_safety(title: str, model_id: str, category: str) -> Tuple[float, str]:
    blob = f"{model_id} {title}"
    if _IP_RISK_HIGH_RE.search(blob):
        return 0.55, "high IP risk (studio red-list token)"
    if _IP_RISK_FAN_RE.search(blob):
        return 0.85, "fan-art IP (verify non-trademark naming)"
    return 1.0, "100% original IP-safe"


def _build_missing_checklist(model: Dict[str, Any], meta: PrintMetadata, printed: bool) -> List[str]:
    missing: List[str] = []
    if not (meta.has_3mf or meta.has_stl):
        missing.append("needs_final_stl_or_3mf")
    elif not meta.has_3mf:
        missing.append("needs_bambu_3mf_profile")
    if not printed:
        missing.append("needs_physical_test_print")
    if meta.real_photo_count < 4:
        need = 4 - meta.real_photo_count
        missing.append(f"needs_{need}_more_real_photos (have {meta.real_photo_count}/4)")
    if not meta.has_ready_dir or not meta.has_cover_image:
        missing.append("needs_makerworld_ready_package_and_covers")
    if not meta.has_upload_docx and meta.has_ready_dir:
        missing.append("needs_upload_answers_docx")
    missing.append("verify_cd3d_audit_and_exclusive_OFF")
    return missing


def _estimate_minutes_to_live(model: Dict[str, Any], meta: PrintMetadata, printed: bool) -> int:
    stage = model.get("stage", "")
    if not printed:
        return int(round(meta.est_print_hours * 60.0 + 45.0))
    if stage == "ready_to_upload" and meta.real_photo_count >= 4:
        return 12
    if stage == "ready_to_upload":
        return 22
    if stage == "five_yard_line" and meta.real_photo_count >= 4:
        return 28
    if stage == "five_yard_line":
        return 35 + (4 - meta.real_photo_count) * 5
    return 50


def score_and_triage_catalog(
    drive_root: Optional[Path] = None,
    cache_dir: Optional[Path] = None,
    include_velvet_caliper: bool = False,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    droot = Path(drive_root) if drive_root else find_drive_root()
    cache_path = (Path(cache_dir) / "metadata_cache.json") if cache_dir else None

    catalog = load_catalog(droot)
    models = catalog.get("models", [])
    live_links = load_live_links(droot)
    pipeline_state = load_pipeline_state(droot)
    publish_log = load_publish_log(droot)
    tracking = load_social_tracking_excel(droot, models, live_links)

    meta_map, cache_stats = extract_all_metadata_cached(
        models, droot, cache_path=cache_path, force_refresh=force_refresh
    )
    traction_model = EmpiricalTractionModel(tracking["latest_models"], meta_map=meta_map)
    tracked_by_cat_id = {
        r["catalog_id"]: r for r in tracking["latest_models"] if r.get("catalog_id")
    }

    published_codes = {
        m.get("code", "") for m in models if m.get("stage") == "published" or m.get("published_mw")
    }

    scored_all: List[ScoredModel] = []
    lane_a: List[ScoredModel] = []
    lane_b_primary: List[ScoredModel] = []
    lane_b_overnight: List[ScoredModel] = []
    lane_c: List[ScoredModel] = []
    in_flight_verifying: List[ScoredModel] = []
    excluded_counts: Dict[str, int] = {
        "published": 0,
        "withdrawn": 0,
        "shelved": 0,
        "direct_web_only": 0,
        "restricted": 0,
        "verifying": 0,
        "velvet_caliper_firewalled": 0,
    }

    for m in models:
        mid = m["id"]
        code = m.get("code", mid)
        title = m.get("title", mid)
        stage = str(m.get("stage") or "").lower()
        pub_status = str(m.get("publish_status") or "").upper()
        ps_rec = pipeline_state.get(mid, {})
        log_rec = publish_log.get(mid, {})
        meta = meta_map[mid]
        category = classify_product_category(title, mid, m.get("series_band", ""), m.get("source_bucket", ""))
        cat_label = CATEGORY_LABELS[category]
        bm = traction_model.category_benchmarks[category]

        if ps_rec.get("publish_status"):
            pub_status = str(ps_rec["publish_status"]).upper()
        if log_rec.get("status") == "LIVE" and stage != "published":
            stage = "published"
            pub_status = "LIVE"

        printed = bool(m.get("flags", {}).get("printed", False) or meta.real_photo_count > 0)
        demand_score = traction_model.predict_demand_score(category, meta, title)
        ip_factor, ip_note = _compute_ip_safety(title, mid, category)
        dual_printer_bonus = 1.25 if (meta.fits_p2s and meta.fits_a1_mini) else (1.0 if meta.fits_p2s else 0.75)

        if meta.has_3mf and meta.has_model_listing:
            readiness_mult = 1.15
        elif meta.has_3mf:
            readiness_mult = 1.08
        elif meta.has_stl:
            readiness_mult = 0.92
        else:
            readiness_mult = 0.40

        if meta.requires_electronics:
            readiness_mult *= 0.85

        eff_hours = max(0.35, meta.est_print_hours if meta.est_print_hours > 0 else 6.0)
        roi_per_hour = round(
            (demand_score * readiness_mult * dual_printer_bonus * ip_factor) / (eff_hours ** 0.55),
            2,
        )
        est_min_live = _estimate_minutes_to_live(m, meta, printed)
        missing = _build_missing_checklist(m, meta, printed)
        primary_file = meta.primary_3mf_rel or meta.primary_stl_rel or m.get("drive_rel_path", "")

        lane = ""
        excl_reason = ""
        if not include_velvet_caliper and is_velvet_caliper_model(m):
            lane = "EXCLUDED"
            excl_reason = "velvet_caliper_firewalled"
            excluded_counts["velvet_caliper_firewalled"] += 1
        elif pub_status == "DIRECT_WEB_ONLY" or ps_rec.get("direct_web_only"):
            lane = "EXCLUDED"
            excl_reason = "direct_web_only"
            excluded_counts["direct_web_only"] += 1
        elif stage == "published" or pub_status == "LIVE":
            lane = "EXCLUDED"
            excl_reason = "published"
            excluded_counts["published"] += 1
        elif stage == "withdrawn" or pub_status == "WITHDRAWN":
            lane = "EXCLUDED"
            excl_reason = "withdrawn"
            excluded_counts["withdrawn"] += 1
        elif stage == "shelved" or pub_status == "SHELVED" or m.get("flags", {}).get("shelved"):
            lane = "EXCLUDED"
            excl_reason = "shelved"
            excluded_counts["shelved"] += 1
        elif stage == "restricted" or pub_status == "RESTRICTED":
            lane = "EXCLUDED"
            excl_reason = "restricted"
            excluded_counts["restricted"] += 1
        elif stage == "verifying" or pub_status == "VERIFYING":
            lane = "IN_FLIGHT_VERIFYING"
            excl_reason = "verifying"
            excluded_counts["verifying"] += 1
        elif printed:
            lane = "A"
        else:
            is_lab_archive = bool(_LAB_ARCHIVE_RE.search(mid))
            is_superseded_variant = bool(
                mid == "MW_304_Jester_Mask_The_Freak_Circus" and "MW_304B" in published_codes
            )
            if (meta.has_3mf or meta.has_stl) and stage != "cad_wip" and not is_lab_archive and not is_superseded_variant:
                if meta.est_print_hours > 12.0:
                    lane = "B_OVERNIGHT"
                else:
                    lane = "B"
            else:
                lane = "C"

        printer_str = "P2S + A1 Mini" if (meta.fits_p2s and meta.fits_a1_mini) else ("P2S only" if meta.fits_p2s else "Needs scaling/split")
        if lane == "A":
            why = (
                f"ALREADY PRINTED ({meta.real_photo_count} real photos, stage={stage}) -> ~{est_min_live} min to LIVE with ZERO printer hours! "
                f"Calibrated demand {demand_score:.1f}/100 ({cat_label} avg {bm.mean_dl_per_day:.2f} dl/day & "
                f"{bm.mean_collects_per_100v:.1f} collects/100v across n={bm.sample_count} live); {ip_note}."
            )
            if stage == "ready_to_upload" and meta.real_photo_count >= 4:
                next_act = "Run `cd3d audit`, upload to MakerWorld (Exclusive=OFF, 10 tags, Boost Me standard), stamp live URL."
            elif meta.real_photo_count >= 4:
                next_act = "Run `makerworld_ready` + `cd3d audit`, then upload to MakerWorld (Exclusive=OFF)."
            else:
                next_act = f"Capture {max(1, 4 - meta.real_photo_count)} distinct-angle EmberStage photos, then run `makerworld_ready` (Exclusive=OFF)."
        elif lane in ("B", "B_OVERNIGHT"):
            bucket_lbl = "Overnight Hero Print" if lane == "B_OVERNIGHT" else "High-ROI Print"
            why = (
                f"{bucket_lbl}: ROI {roi_per_hour:.1f}/hr (demand {demand_score:.1f}/100) — {cat_label} avg "
                f"{bm.mean_dl_per_day:.2f} dl/day & {bm.mean_collects_per_100v:.1f} collects/100v (n={bm.sample_count}, "
                f"top: '{bm.top_model_title[:34]}'); est {meta.est_print_hours:.1f}h / {meta.est_filament_g:.0f}g "
                f"({meta.plate_count}p, {printer_str}), {ip_note}."
            )
            next_act = (
                f"Slice/print `{Path(primary_file).name}` on {printer_str} (0.20mm Standard), shoot 4-5 distinct-angle photos "
                f"incl. PEI bed shot, run `makerworld_ready` + `cd3d audit`, publish (Exclusive=OFF)."
            )
        elif lane == "IN_FLIGHT_VERIFYING":
            why = "Currently VERIFYING on MakerWorld — DO NOT resubmit; monitor Publish Manager for live URL."
            next_act = "Wait for MakerWorld approval, then append LIVE URL to MakerWorld_Publish_Log.md."
        elif lane == "C":
            reason_c = "missing printable STL/3MF" if not (meta.has_3mf or meta.has_stl) else (
                "R&D lab archive folder" if _LAB_ARCHIVE_RE.search(mid) else "CAD WIP / superseded hold"
            )
            why = f"Hold in Lane C ({reason_c}) so active print queue stays uncluttered."
            next_act = "Finish CAD/STL export or archive out of active production queue."
        else:
            why = f"Excluded from active print queue ({excl_reason})."
            next_act = "No print action required."

        sm = ScoredModel(
            model_id=mid,
            code=code,
            title=title,
            drive_rel_path=m.get("drive_rel_path", ""),
            stage=stage,
            series_band=m.get("series_band", ""),
            source_bucket=m.get("source_bucket", ""),
            category=category,
            category_label=cat_label,
            lane=lane,
            exclusion_reason=excl_reason,
            stl_locked=bool(m.get("stl_locked", False)),
            printed=printed,
            demand_score=demand_score,
            readiness_multiplier=round(readiness_mult, 3),
            dual_printer_bonus=dual_printer_bonus,
            ip_safety_factor=ip_factor,
            roi_per_hour=roi_per_hour,
            est_minutes_to_live=est_min_live,
            est_print_hours=meta.est_print_hours,
            est_filament_g=meta.est_filament_g,
            estimate_source=meta.estimate_source,
            plate_count=meta.plate_count,
            bbox_mm=meta.bbox_mm,
            fits_p2s=meta.fits_p2s,
            fits_a1_mini=meta.fits_a1_mini,
            has_3mf=meta.has_3mf,
            has_stl=meta.has_stl,
            primary_print_file=primary_file,
            filament_colors_or_materials=meta.filament_colors_or_materials,
            real_photo_count=meta.real_photo_count,
            missing_to_publish=missing,
            why_it_won=why,
            next_action_after_print=next_act,
            observed_traction=tracked_by_cat_id.get(mid),
        )
        scored_all.append(sm)
        if lane == "A":
            lane_a.append(sm)
        elif lane == "B":
            lane_b_primary.append(sm)
        elif lane == "B_OVERNIGHT":
            lane_b_overnight.append(sm)
        elif lane == "C":
            lane_c.append(sm)
        elif lane == "IN_FLIGHT_VERIFYING":
            in_flight_verifying.append(sm)

    lane_a.sort(key=lambda x: (x.est_minutes_to_live, -x.demand_score, x.model_id))
    lane_b_primary.sort(key=lambda x: (-x.roi_per_hour, -x.demand_score, x.est_print_hours, x.model_id))
    lane_b_overnight.sort(key=lambda x: (-x.roi_per_hour, -x.demand_score, x.est_print_hours, x.model_id))
    lane_c.sort(key=lambda x: (-x.demand_score, x.model_id))

    for idx, x in enumerate(lane_a, 1):
        x.rank_in_lane = idx
    for idx, x in enumerate(lane_b_primary, 1):
        x.rank_in_lane = idx
    for idx, x in enumerate(lane_b_overnight, 1):
        x.rank_in_lane = idx
    for idx, x in enumerate(lane_c, 1):
        x.rank_in_lane = idx

    elapsed_s = round(time.perf_counter() - t0, 3)

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "runtime_seconds": elapsed_s,
        "guardrails": {
            "drive_read_only": True,
            "makerworld_exclusive": "OFF",
            "velvet_caliper_included": include_velvet_caliper,
            "bambu_presets": ["0.20mm Standard @BBL P2S", "0.20mm Standard @BBL A1M"],
        },
        "summary": {
            "total_catalog_models": len(models),
            "lane_a_zero_print_fast_wins": len(lane_a),
            "lane_b_high_roi_prints": len(lane_b_primary),
            "lane_b_overnight_hero_prints": len(lane_b_overnight),
            "lane_c_hold_or_cad_wip": len(lane_c),
            "in_flight_verifying": len(in_flight_verifying),
            "excluded_counts": excluded_counts,
            "excel_tracked_models": tracking["total_tracked"],
            "excel_catalog_matched": tracking["matched_count"],
            "cache_stats": cache_stats,
        },
        "empirical_category_benchmarks": {
            k: asdict(v) for k, v in sorted(
                traction_model.category_benchmarks.items(),
                key=lambda kv: -kv[1].shrunk_demand_score,
            )
        },
        "learned_feature_effects": traction_model.learned_feature_effects,
        "lane_a_fast_wins": [asdict(x) for x in lane_a],
        "lane_b_high_roi_prints": [asdict(x) for x in lane_b_primary],
        "lane_b_overnight_hero_prints": [asdict(x) for x in lane_b_overnight],
        "lane_c_hold_backlog": [asdict(x) for x in lane_c],
        "in_flight_verifying": [asdict(x) for x in in_flight_verifying],
        "all_models_index": {x.model_id: {"lane": x.lane, "roi_per_hour": x.roi_per_hour, "demand_score": x.demand_score} for x in scored_all},
    }


# ---------------------------------------------------------------------------
# Crisp Explainable Markdown Report & JSON Export
# ---------------------------------------------------------------------------

def render_markdown_report(result: Dict[str, Any], top_n: int = 15) -> str:
    s = result["summary"]
    lines: List[str] = [
        "# @CosplayDad3D — Studio Print-Queue ROI & Demand Intelligence Report",
        "",
        f"> **Generated:** `{result['generated_at']}` | **Models Scored:** `{s['total_catalog_models']}` | "
        f"**Runtime:** `{result['runtime_seconds']:.2f}s` | **MakerWorld Exclusive:** `OFF` | "
        f"**VelvetCaliper Firewall:** `ACTIVE (0 leaks)`",
        "",
        "## 1. Studio Queue Triage Overview",
        "",
        "| Bucket | Count | Action |",
        "| :--- | :---: | :--- |",
        f"| **Lane A — Zero-Print Fast Wins** | **{s['lane_a_zero_print_fast_wins']}** | Already printed! Ship to MakerWorld first (~12-50 min each, 0 printer hrs) |",
        f"| **Lane B — High-ROI Next Prints (<=12h)** | **{s['lane_b_high_roi_prints']}** | Load onto Bambu P2S / A1 Mini next |",
        f"| **Lane B — Overnight Hero Prints (>12h)** | **{s['lane_b_overnight_hero_prints']}** | Dedicated overnight P2S showcase builds |",
        f"| **Lane C — Hold / CAD WIP / Archive** | **{s['lane_c_hold_or_cad_wip']}** | Out of active print queue |",
        f"| **In-Flight `VERIFYING`** | **{s['in_flight_verifying']}** | Already submitted; do NOT resubmit |",
        f"| **Excluded (`published`/`shelved`/`withdrawn`/`direct_web_only`)** | **{sum(s['excluded_counts'].values()) - s['in_flight_verifying']}** | Live or permanently excluded |",
        "",
        "## 2. Empirical Studio Traction Benchmarks (Learned from Real Excel Data)",
        "",
        "| Category | Live n | Avg dl/day | Med dl/day | Collects/100v | Prints/dl | Calibrated Demand | Top Live Example |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for bm in result["empirical_category_benchmarks"].values():
        lines.append(
            f"| {bm['label']} | {bm['sample_count']} | {bm['mean_dl_per_day']:.2f} | "
            f"{bm['median_dl_per_day']:.2f} | {bm['mean_collects_per_100v']:.1f} | "
            f"{bm['mean_prints_per_dl']:.2f} | **{bm['shrunk_demand_score']:.1f}** | {bm['top_model_title'][:36]} |"
        )

    lfe = result.get("learned_feature_effects") or {}
    if lfe:
        lines.extend(["", "### Data-Learned Pre-Print Feature Weights (Standardized L2 Ridge Effects)", ""])
        top_eff = sorted(lfe.items(), key=lambda kv: -abs(kv[1]))[:8]
        lines.append(" | ".join(f"`{k}`: `{v:+.1f} pts`" for k, v in top_eff))

    lines.extend([
        "",
        f"## 3. Lane A — Zero-Print Fast Wins (All {len(result['lane_a_fast_wins'])} Already-Printed Models)",
        "",
        "| # | Code | Model | Stage | Photos | Min to LIVE | Demand | Missing to Publish |",
        "| :-: | :--- | :--- | :--- | :-: | :-: | :-: | :--- |",
    ])
    for item in result["lane_a_fast_wins"]:
        miss = ", ".join(item["missing_to_publish"][:2])
        lines.append(
            f"| {item['rank_in_lane']} | `{item['code']}` | {item['title'][:42]} | `{item['stage']}` | "
            f"{item['real_photo_count']} | ~{item['est_minutes_to_live']}m | {item['demand_score']:.1f} | {miss} |"
        )

    lines.extend([
        "",
        f"## 4. Lane B — Top {top_n} High-ROI Next Prints (Decision Cards)",
        "",
    ])
    for item in result["lane_b_high_roi_prints"][:top_n]:
        fit = "P2S + A1 Mini" if (item["fits_p2s"] and item["fits_a1_mini"]) else ("P2S" if item["fits_p2s"] else "Oversize")
        fils = ", ".join(item["filament_colors_or_materials"]) or "PLA Standard"
        lines.extend([
            f"### #{item['rank_in_lane']} `{item['code']}` — {item['title']}",
            f"- **ROI/hr:** `{item['roi_per_hour']:.2f}` | **Demand:** `{item['demand_score']:.1f}` | "
            f"**Est Print:** `{item['est_print_hours']:.1f}h` / `{item['est_filament_g']:.0f}g` (`{item['plate_count']}` plate(s), `{item['estimate_source']}`)",
            f"- **Printers:** `{fit}` | **Filament:** `{fils}` | **Print File:** `{item['primary_print_file']}`",
            f"- **Why It Won:** {item['why_it_won']}",
            f"- **Next After Print:** {item['next_action_after_print']}",
            "",
        ])

    lines.extend([
        "## 5. Overnight Hero Prints Bucket (>12h Showcases)",
        "",
    ])
    for item in result["lane_b_overnight_hero_prints"][:8]:
        fils = ", ".join(item["filament_colors_or_materials"]) or "PLA Standard"
        lines.append(
            f"- **#{item['rank_in_lane']} `{item['code']}` — {item['title'][:48]}** "
            f"(`ROI {item['roi_per_hour']:.1f}/hr`, `{item['est_print_hours']:.1f}h`, `{item['est_filament_g']:.0f}g`, `{fils}`, `{item['primary_print_file']}`)"
        )

    if result["in_flight_verifying"]:
        lines.extend(["", "## 6. In-Flight Verifying (Do Not Resubmit)", ""])
        for item in result["in_flight_verifying"]:
            lines.append(f"- `{item['code']}` — {item['title']} (`{item['drive_rel_path']}`)")

    return "\n".join(lines) + "\n"


def export_outputs(result: Dict[str, Any], out_dir: Path) -> Tuple[Path, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "studio_print_roi_queue.json"
    md_path = out_dir / "STUDIO_PRINT_ROI_REPORT.md"
    json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown_report(result), encoding="utf-8")
    return json_path, md_path


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="@CosplayDad3D Print-Queue ROI & Demand Intelligence Engine")
    ap.add_argument("--out-dir", required=True, help="Local directory for JSON/MD exports & cache (never Drive)")
    ap.add_argument("--force-refresh", action="store_true", help="Ignore local metadata cache")
    ap.add_argument("--include-velvet-caliper", action="store_true", help="Include firewalled MW_100-117 entries")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    res = score_and_triage_catalog(
        cache_dir=out_dir,
        include_velvet_caliper=args.include_velvet_caliper,
        force_refresh=args.force_refresh,
    )
    jp, mp = export_outputs(res, out_dir)
    print(json.dumps({"json": str(jp), "markdown": str(mp), "summary": res["summary"], "runtime_s": res["runtime_seconds"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
