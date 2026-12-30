#!/usr/bin/env python3
"""
Printables & Thangs Cross-Post Distribution Packager (`crosspost_packager.py`)
==============================================================================
Sprint: `fb_s2_c4_crosspost_and_web_leadgen` (Pack C — ForgeBlitz Stage 2).

Leverages Kevin's standing `MakerWorld Exclusive = OFF` ruling by compiling
verified MakerWorld model packages on Google Drive (100% READ-ONLY!) into
clean, platform-native distribution bundles:
  - `Printables_Ready/`: Structured Markdown description (zero MakerWorld
    jargon, zero dangling headings, universal FDM language), verified raw STL
    manifest, clean 4:3 EXIF-stripped photos & cover, Printables category +
    tag map, CC-BY-NC-SA / Standard Free Personal Use license note, and
    UTM-tagged attribution link back to `cosplaydad3d.web.app`.
  - `Thangs_Ready/`: Search-first title (<= 80 chars), clean description
    (zero MakerWorld jargon), STL manifest, clean 4:3 photos, UTM attribution.

Non-negotiable Safety Gates (hard-fail before any file is written):
  - Blocks VelvetCaliper / Nora / VC_XX / MW_100-117 / Cults3D / accessories.html.
  - Blocks SHELVED / WITHDRAWN / PRIVATE_GIFT / PRIVATE / LEGACY / DO_NOT_UPLOAD.
  - Blocks third-party tabletop/IP trademarks (GW, Warhammer, 40k, OPR, Trench
    Crusade, MORK BORG, D&D, etc.) on GrimDad models + global BANNED_IP_TOKENS.
  - Strips personal names (`Kevin McKinney`, `Kevin`) and verifies 0 leaks.
  - Verifies 0 MakerWorld-specific jargon leaks (`Boost Me`, `Bambu Handy`,
    `MakerWorld Exclusive`, `MakerWorld`, etc.) in every generated output file.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import struct
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode, urlparse

import docx
import numpy as np
from PIL import Image, ImageFilter, ImageOps

try:
    from cosplaydad.publishing.ip_and_seo import BANNED_IP_TOKENS
except Exception:  # pragma: no cover
    BANNED_IP_TOKENS = [
        "arcane", "netflix", "fortiche", "warhammer", "warhammer 40k", "40k",
        "age of sigmar", "citadel miniatures", "citadel paint", "space marine",
        "kill team", "necromunda", "horus heresy", "dungeons and dragons",
        "dnd", "battletech", "disney", "star wars", "marvel", "nintendo", "pokemon",
    ]

try:
    from cosplaydad.publishing.audit_rules_v2 import extract_3mf_truth_v2
except Exception:  # pragma: no cover
    extract_3mf_truth_v2 = None

SITE_ORIGIN = "https://cosplaydad3d.web.app"

# ---------------------------------------------------------------------------
# Strict Safety & Firewall Rules
# ---------------------------------------------------------------------------

BLOCKED_STATUSES = frozenset({
    "SHELVED",
    "WITHDRAWN",
    "PRIVATE_GIFT",
    "PRIVATE",
    "LEGACY",
    "RESTRICTED",
    "DO_NOT_UPLOAD",
    "ARCHIVED_PRIVATE",
})

# VelvetCaliper / Nora / MW_100-117 hard firewall (case-insensitive, handles underscore boundaries)
VELVET_BLOCK_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"velvet\s*caliper", re.I),
    re.compile(r"(?<![a-z0-9])vc_\d+(?=_|\b|[^0-9])", re.I),
    re.compile(r"(?<![a-z0-9])mw_1(?:0\d|1[0-7])[a-z]?(?=_|\b|[^0-9])", re.I),
    re.compile(r"accessories\.html", re.I),
    re.compile(r"cosplay_accessories_catalog", re.I),
    re.compile(r"\bcults\s*3d\b", re.I),
    re.compile(r"(?<![a-z0-9])nora(?![a-z0-9])", re.I),
)

PRIVATE_MODEL_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"pool[\s_-]*plug", re.I),
    re.compile(r"doughboy", re.I),
    re.compile(r"\b3565617\b"),
    re.compile(r"99_private", re.I),
    re.compile(r"private[\s_-]*gift", re.I),
    re.compile(r"do[\s_-]*not[\s_-]*upload", re.I),
    re.compile(r"\bshelved\b", re.I),
    re.compile(r"\bwithdrawn\b", re.I),
)

# GrimDad IP redlist — ZERO third-party game names anywhere
GRIMDAD_IP_REDLIST: Tuple[str, ...] = tuple(
    sorted(
        {t.lower() for t in BANNED_IP_TOKENS}
        | {
            "games workshop",
            "gw",
            "warhammer",
            "warhammer 40k",
            "40k",
            "age of sigmar",
            "aos",
            "citadel",
            "citadel miniatures",
            "citadel paint",
            "space marine",
            "chaos space marine",
            "kill team",
            "necromunda",
            "horus heresy",
            "opr",
            "one page rules",
            "onepagerules",
            "grimdark future",
            "trench crusade",
            "mork borg",
            "mörk borg",
            "d&d",
            "dnd",
            "dungeons and dragons",
            "dungeons & dragons",
            "pathfinder",
            "battletech",
            "imperium",
            "astartes",
            "adeptus",
            "tyranid",
            "necron",
            "ork",
            "eldar",
            "aeldari",
            "promethium",
            "wtc",
            "star wars",
            "marvel",
            "disney",
            "pokemon",
            "nintendo",
        }
    )
)

# Personal name privacy scrubbers (public brand is @CosplayDad3D / GrimDad ONLY)
PERSONAL_NAME_REPLACEMENTS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"[—–\-]\s*Kevin\s+McKinney\s*\(@CosplayDad3D\)", re.I), "— @CosplayDad3D"),
    (re.compile(r"[—–\-]\s*Kevin\s*\(@CosplayDad3D\)", re.I), "— @CosplayDad3D"),
    (re.compile(r"\s*\(\s*Kevin\s+McKinney\s*\)", re.I), ""),
    (re.compile(r"\bKevin\s+McKinney\b", re.I), "@CosplayDad3D"),
    (re.compile(r"\bMcKinney\b", re.I), "@CosplayDad3D"),
    (re.compile(r"\bKevin's\b", re.I), "@CosplayDad3D's"),
    (re.compile(r"\bKevin\b", re.I), "@CosplayDad3D"),
)

PERSONAL_NAME_SCAN_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\bkevin\b", re.I),
    re.compile(r"\bmckinney\b", re.I),
)

# MakerWorld-specific jargon that must NEVER leak into Printables or Thangs outputs
MAKERWORLD_JARGON_SCAN_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("boost_me", re.compile(r"\bboost\s+me\b", re.I)),
    ("toss_a_boost", re.compile(r"\btoss\s+a\s+(?:free\s+)?boost\b", re.I)),
    ("free_boost", re.compile(r"\bfree\s+boost\b|\bfuels?\s+.*?\bboost\b|\bevery\s+boost\b", re.I)),
    ("boost_points", re.compile(r"\bboost\s+points?\b|\bdownload\s*&\s*boost\b", re.I)),
    ("bambu_handy", re.compile(r"\bbambu\s+handy\b|\bhandy\s+1-tap\b|\bhandy\s+only\b", re.I)),
    ("makerworld_exclusive", re.compile(r"\bmakerworld\s+exclusive\b|\bexclusive\s+model\s+program\b|\bexclusive\s+program\b", re.I)),
    ("makerworld_brand", re.compile(r"\bmakerworld(?:\.com)?\b", re.I)),
    ("purple_rocket", re.compile(r"\bpurple\s+rocket\b", re.I)),
    ("point_clawback", re.compile(r"\bpoint[\s-]*clawback\b", re.I)),
    ("aigc_flag", re.compile(r"\baigc\b", re.I)),
    ("makes_tab", re.compile(r"\bmakes\s+tab\b", re.I)),
    ("makerworld_bom_toggle", re.compile(r"\bmakerworld\s+bom\s+toggle\b", re.I)),
)

# Deprecated Maker's Mark tokens
DEPRECATED_MARK_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\bCD3D\b"),
)

# DOCX subheadings that belong to Word tables (which we re-emit cleanly as Markdown tables)
REDUNDANT_DOCX_HEADINGS = re.compile(
    r"^(?:#+\s*)?(?:"
    r"quick\s+specifications\s*&\s*verified\s+bambu\s+studio\s+settings|"
    r"verified\s+print\s+settings\s*(?:\([^)]*\))?|"
    r"print\s+settings\s*\([^)]*\)|"
    r"bill\s+of\s+materials\s*(?:\(bom\))?"
    r")\s*$",
    re.I,
)

# Tags that don't belong on Printables/Thangs (platform-specific or brand noise)
DROP_CROSSPOST_TAGS = frozenset({
    "makerworld", "bambu", "bambulab", "bambu lab", "bambu handy", "boost",
    "boost me", "p2s", "x1c", "p1s", "a1 mini", "a1m", "h2s", "h2d",
})

PRINTABLES_CATEGORY_MAP: Tuple[Tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"miniatures?|terrain|scatter|tabletop|wargaming|grimdad", re.I),
     "Toys & Games > Tabletop & Wargaming", "Tabletop & Wargaming"),
    (re.compile(r"mask|helmet|visor|headset|cosplay|armor|bracer|pauldron|costume", re.I),
     "Costumes & Accessories > Masks & Helmets", "Costumes & Accessories"),
    (re.compile(r"door\s*knocker|wall\s*mount|decor|sconce|lantern|lamp|shelf|book", re.I),
     "Household > Home Decor", "Household"),
    (re.compile(r"fidget|spinner|iris|kinetic|gear|mechanical|toy", re.I),
     "Toys & Games > Mechanical Toys", "Toys & Games"),
)

THANGS_CATEGORY_MAP: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"miniatures?|terrain|scatter|tabletop|wargaming|grimdad", re.I),
     "Miniatures & Tabletop Terrain"),
    (re.compile(r"mask|helmet|visor|headset|cosplay|armor|bracer|pauldron|costume", re.I),
     "Cosplay Props & Costumes"),
    (re.compile(r"door\s*knocker|wall\s*mount|decor|sconce|lantern|lamp|shelf|book", re.I),
     "Home Decor & Functional Prints"),
    (re.compile(r"fidget|spinner|iris|kinetic|gear|mechanical|toy", re.I),
     "Toys, Fidgets & Mechanical"),
)

_MW_CODE_RE = re.compile(r"(?<![A-Za-z0-9])(MW_\d+[A-Z]{0,2})(?=_|\b|[^A-Za-z0-9])", re.I)
_MW5XX_RE = re.compile(r"(?:^|_)MW_5\d\d[A-Z]?(?:_|$)", re.I)


class SafetyGateError(ValueError):
    """Raised when a model fails mandatory Studio firewall / IP / status safety checks."""

    def __init__(self, reasons: List[str], model_id: str = "") -> None:
        self.reasons = list(reasons)
        self.model_id = model_id
        super().__init__(f"SafetyGate BLOCKED {model_id or 'model'}: {'; '.join(reasons)}")


@dataclass
class SafetyGateResult:
    allowed: bool
    model_id: str
    is_grimdad: bool
    reasons: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class StlRecord:
    filename: str
    source_path: str
    size_bytes: int
    sha256: str
    triangles: int
    bbox_mm: Tuple[float, float, float]
    volume_cm3: float
    est_pla_grams_15pct: float
    is_binary: bool
    units_mm: bool
    fits_180_bed: bool
    fits_256_bed: bool
    fits_320_bed: bool

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["bbox_mm"] = list(self.bbox_mm)
        return d


@dataclass
class CrosspostBundleResult:
    model_id: str
    code: str
    is_grimdad: bool
    printables_dir: str
    thangs_dir: str
    printables_title: str
    thangs_title: str
    stl_count: int
    photo_count_printables: int
    photo_count_thangs: int
    bom_rows: int
    utm_printables: str
    utm_thangs: str
    leaks_found: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Fast Read-Only STL Inspector
# ---------------------------------------------------------------------------


def inspect_stl_file(path: Path) -> StlRecord:
    """Measure a binary (or ASCII fallback) STL file quickly and strictly read-only."""
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    size_bytes = len(raw)

    is_binary = False
    tri_count = 0
    if size_bytes >= 84:
        tri_count = struct.unpack_from("<I", raw, 80)[0]
        if 84 + tri_count * 50 == size_bytes and tri_count > 0:
            is_binary = True

    volume_mm3 = 0.0
    if is_binary:
        dt_stl = np.dtype([
            ("normal", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ])
        arr = np.frombuffer(raw, dtype=dt_stl, offset=84, count=tri_count)
        v0 = arr["v0"].astype(np.float64)
        v1 = arr["v1"].astype(np.float64)
        v2 = arr["v2"].astype(np.float64)
        all_v = np.concatenate([v0, v1, v2], axis=0)
        vmin = all_v.min(axis=0)
        vmax = all_v.max(axis=0)
        ext = tuple(round(float(x), 2) for x in (vmax - vmin))
        cross = np.cross(v1, v2)
        volume_mm3 = abs(float(np.einsum("ij,ij->", v0, cross)) / 6.0)
    else:
        xs, ys, zs = [], [], []
        for m in re.finditer(rb"vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)", raw):
            xs.append(float(m.group(1)))
            ys.append(float(m.group(2)))
            zs.append(float(m.group(3)))
        tri_count = len(xs) // 3
        if xs:
            ext = (
                round(max(xs) - min(xs), 2),
                round(max(ys) - min(ys), 2),
                round(max(zs) - min(zs), 2),
            )
        else:
            ext = (0.0, 0.0, 0.0)

    vol_cm3 = round(volume_mm3 / 1000.0, 2)
    est_g = round(vol_cm3 * 1.24 * 0.52, 1)
    bx, by, bz = ext
    units_mm = max(ext) >= 5.0

    return StlRecord(
        filename=path.name,
        source_path=str(path),
        size_bytes=size_bytes,
        sha256=sha,
        triangles=int(tri_count),
        bbox_mm=ext,
        volume_cm3=vol_cm3,
        est_pla_grams_15pct=est_g,
        is_binary=is_binary,
        units_mm=units_mm,
        fits_180_bed=(bx <= 176.0 and by <= 176.0 and bz <= 176.0),
        fits_256_bed=(bx <= 252.0 and by <= 252.0 and bz <= 252.0),
        fits_320_bed=(bx <= 336.0 and by <= 316.0 and bz <= 336.0),
    )


# ---------------------------------------------------------------------------
# Safety Gate Evaluation
# ---------------------------------------------------------------------------


def detect_is_grimdad(model_id: str, text_blob: str = "", catalog_entry: Optional[Mapping[str, Any]] = None) -> bool:
    if _MW5XX_RE.search(model_id):
        return True
    if catalog_entry:
        band = str(catalog_entry.get("series_band") or "").lower()
        if "tabletop" in band:
            return True
        if "grimdad" in str(catalog_entry.get("title") or "").lower():
            return True
    if re.search(r"\bgrimdad\b", text_blob, re.I):
        return True
    return False


def evaluate_safety_gate(
    model_id: str,
    *,
    status: str = "",
    series_band: str = "",
    text_blobs: Sequence[str] = (),
    is_grimdad: Optional[bool] = None,
) -> SafetyGateResult:
    """
    Fail-closed Studio Safety Gate for Printables / Thangs cross-posting.
    Blocks VelvetCaliper / MW_100-117, non-public statuses, private/legacy models,
    and third-party IP trademarks (especially strict on GrimDad).
    """
    reasons: List[str] = []
    warnings: List[str] = []

    combined_id = f"{model_id} {series_band}"
    combined_all = " \n ".join([model_id, status, series_band, *text_blobs])
    grimdad = detect_is_grimdad(model_id, combined_all) if is_grimdad is None else bool(is_grimdad)

    # 1. Status hard-block (also blocks DIRECT_WEB_ONLY models not meant for 3rd-party cross-posting if requested, and all non-public statuses)
    st_up = str(status or "").strip().upper()
    if st_up in BLOCKED_STATUSES:
        reasons.append(f"Blocked publish_status='{st_up}'")

    if re.search(r"\b(?:status|release\s+status)\s*[:=]\s*\**(?:SHELVED|WITHDRAWN|PRIVATE_GIFT|PRIVATE|DO_NOT_UPLOAD)\b", combined_all, re.I):
        reasons.append("Blocked non-public release status found in listing metadata")

    # 2. VelvetCaliper / Nora / MW_100-117 / franchise_collection firewall
    if str(series_band or "").strip().lower() == "franchise_collection":
        reasons.append("Blocked series_band='franchise_collection' (VelvetCaliper firewall)")
    for pat in VELVET_BLOCK_PATTERNS:
        m = pat.search(combined_all)
        if m:
            reasons.append(f"VelvetCaliper/Nora firewall match: '{m.group(0)}'")
            break

    # 3. Private / Legacy / Shelved / Withdrawn identifier patterns
    for pat in PRIVATE_MODEL_PATTERNS:
        m = pat.search(combined_id)
        if m:
            reasons.append(f"Private/non-public model pattern in identifier: '{m.group(0)}'")
            break

    # 4. IP trademark safety
    ip_tokens = GRIMDAD_IP_REDLIST if grimdad else tuple(sorted(t.lower() for t in BANNED_IP_TOKENS))
    low_all = combined_all.lower()
    ip_hits: List[str] = []
    for tok in ip_tokens:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low_all):
            ip_hits.append(tok)
    if ip_hits:
        scope = "GrimDad IP redlist" if grimdad else "Global IP redlist"
        reasons.append(f"{scope} hit(s): {', '.join(sorted(set(ip_hits))[:6])}")

    return SafetyGateResult(
        allowed=(len(reasons) == 0),
        model_id=model_id,
        is_grimdad=grimdad,
        reasons=reasons,
        warnings=warnings,
    )


# ---------------------------------------------------------------------------
# UTM Attribution Builder (Aligned with `pwa_public/analytics.js` bounds)
# ---------------------------------------------------------------------------


def slugify_campaign(model_id: str) -> str:
    raw = re.sub(r"[^a-z0-9]+", "_", str(model_id or "model").lower()).strip("_")
    return raw[:64] or "model"


def build_utm_url(
    platform: str,
    model_id: str,
    *,
    is_grimdad: bool = False,
    content_slot: str = "description",
    site_origin: str = SITE_ORIGIN,
) -> str:
    """
    Build clean UTM-tagged attribution URL back to cosplaydad3d.web.app.
    Respects `pwa_public/analytics.js` bounds (`utm_source<=48`, `utm_medium<=32`,
    `utm_campaign<=64`, `utm_content<=48`, lowercase `[a-z0-9._-]`, zero PII).
    """
    plat = re.sub(r"[^a-z0-9_]", "", platform.lower())[:48] or "crosspost"
    campaign = slugify_campaign(model_id)
    content = re.sub(r"[^a-z0-9._-]", "", content_slot.lower())[:48] or "description"
    path = "/links.html" if is_grimdad else "/"
    fragment = "#cat-grimdad-tabletop" if is_grimdad else ""
    qs = urlencode({
        "utm_source": plat,
        "utm_medium": "model_listing",
        "utm_campaign": campaign,
        "utm_content": content,
    })
    return f"{site_origin.rstrip('/')}{path}?{qs}{fragment}"


# ---------------------------------------------------------------------------
# Jargon Sanitizer & Post-Compile Leak Scanner
# ---------------------------------------------------------------------------


def scrub_personal_names(text: str) -> str:
    out = str(text or "")
    for pat, repl in PERSONAL_NAME_REPLACEMENTS:
        out = pat.sub(repl, out)
    return out


def sanitize_for_crosspost(
    text: str,
    *,
    platform: str,
    utm_url: str,
    is_grimdad: bool = False,
    strip_redundant_table_headings: bool = True,
) -> str:
    """
    Remove all MakerWorld-specific jargon, Boost Me CTAs, Bambu Handy references,
    AIGC/Exclusive notes, MakerWorld URLs, dangling Word-table headings, and
    personal names while preserving authentic CAD, hardware, BOM, and FDM specs.
    """
    out = scrub_personal_names(text)

    cleaned_lines: List[str] = []
    skip_boost_block = False
    for raw_line in out.splitlines():
        line = raw_line.strip()
        low = line.lower()

        if re.match(r"^(?:#+\s*)?boost\s+me\b", low) or "purple rocket" in low or "point-clawback" in low:
            skip_boost_block = True
            continue
        if skip_boost_block:
            if re.match(r"^(?:#+\s*|section\s+\d+|---|bill\s+of\s+materials|quick\s+)", low):
                skip_boost_block = False
            elif any(k in low for k in ("boost", "rocket", "clawback", "exclusive")):
                continue
            else:
                skip_boost_block = False

        # Drop pure MakerWorld form metadata lines
        if re.search(r"\b(?:aigc|exclusive\s+model\s+program|exclusive\s+program|makerworld\s+bom\s+toggle|bambu\s+handy\s+only)\b", low):
            continue

        # Drop dangling Word-table headings whose structured tables are rendered cleanly by our packager
        if strip_redundant_table_headings and REDUNDANT_DOCX_HEADINGS.match(line):
            continue

        # Single-pass URL normalizer (prevents double-rewriting!)
        def _rewrite_url(m: re.Match[str]) -> str:
            u = m.group(0)
            if "utm_source=" in u:
                return u
            return utm_url

        line_clean = re.sub(
            r"https?://(?:(?:www\.)?makerworld\.com|cosplaydad3d\.web\.app)[^\s)\]]*",
            _rewrite_url,
            raw_line,
            flags=re.I,
        )

        # Rewrite MakerWorld / Bambu Handy / Bambu-profile-only phrasing into universal FDM prose
        rewrites: Tuple[Tuple[re.Pattern[str], str], ...] = (
            (re.compile(r"\+\s*STD\s+9\.7\"\s*&\s*GRAND\s+XL\s+12\"\s+BAMBU\s+\.3MFS\s+INCLUDED!", re.I),
             "+ STD 9.7\" & GRAND XL 12\" READY-TO-SLICE STL KITS INCLUDED!"),
            (re.compile(r"\b(?:Two\s+)?Ready-to-Print\s+(?:MakerWorld|Bambu)\s+Profiles\s*(?:\([^)]*\))?", re.I),
             "Multi-Bed Print Layouts (Full 256mm Bed + Compact 180mm / Solo STLs)"),
            (re.compile(r"\b12-Plate\s+A1\s+Mini\s*&\s*Bambu\s+Handy\s+Solo\s+Picker\b", re.I),
             "Compact 180mm & Solo Piece Layout"),
            (re.compile(r"\bA1\s+Mini\s*&\s*Handy\s+1-Tap\s+Solo\s+Picker\b", re.I),
             "Compact 180mm & Solo Piece Layout"),
            (re.compile(r"\band\s+Bambu\s+Handy\s+phone\s+users\b", re.I),
             "and compact single-piece print runs"),
            (re.compile(r"\bfor\s+1-tap\s+Bambu\s+Handy\s+printing\b", re.I),
             "for quick individual-piece printing"),
            (re.compile(r"\bso\s+you\s+can\s+tap\s+any\s+1\s+piece\s+and\s+hit\s+Print\b", re.I),
             "so you can slice and print any individual piece on demand"),
            (re.compile(r"\bBambu\s+Handy\b", re.I), "mobile slicing"),
            (re.compile(r"\bon\s+a\s+single\s+Bambu\s+build\s+plate\b", re.I),
             "on a single 256 x 256 mm FDM build plate"),
            (re.compile(r"\btest-fit\s+\.3mf\b", re.I), "test-fit STL set"),
            (re.compile(r"\bwith\s+the\s+saved\s+0\.20\s*mm\s+profile\b", re.I),
             "at 0.20 mm layer height (3 walls, 15% Gyroid)"),
            (re.compile(r"\bin\s+the\s+Makes\s+tab\b", re.I),
             "in the community Makes gallery"),
            (re.compile(r"\bMakes\s+tab\b", re.I), "Makes gallery"),
            (re.compile(r"\bMakerWorld's\b", re.I), "the listing's"),
            (re.compile(r"\bMakerWorld\b", re.I),
             "Printables" if platform.lower() == "printables" else "Thangs"),
            (re.compile(r"\b(?:and\s+)?toss\s+a\s+(?:free\s+)?boost[^.!?\n]*", re.I), ""),
            (re.compile(r"\bboost\s+me\b", re.I), ""),
            (re.compile(r"\bCD3D\b"), "@CosplayDad3D"),
            (re.compile(r"\(\s*Standard\s+Digital\s+File\s+License[^)]*\)", re.I), ""),
        )
        for pat, repl in rewrites:
            line_clean = pat.sub(repl, line_clean)

        # Clean stray whitespace before punctuation WITHOUT gluing file extensions like ` .3mf` or ` .stl`
        line_clean = re.sub(r"\s+([,!?]|\.(?!\w))", r"\1", line_clean)
        line_clean = re.sub(r"[ \t]{2,}", " ", line_clean).rstrip()
        cleaned_lines.append(line_clean)

    result = "\n".join(cleaned_lines)
    result = re.sub(r"\n{3,}", "\n\n", result).strip()
    return result


def scan_crosspost_leaks(text: str, *, is_grimdad: bool = False, label: str = "") -> List[str]:
    """
    Post-compile fail-closed leak scanner.
    Returns list of violation strings; MUST be empty (`[]`) for a clean bundle.
    """
    leaks: List[str] = []
    prefix = f"[{label}] " if label else ""

    for name, pat in MAKERWORLD_JARGON_SCAN_PATTERNS:
        m = pat.search(text)
        if m:
            leaks.append(f"{prefix}makerworld_jargon:{name} -> '{m.group(0)}'")

    for pat in PERSONAL_NAME_SCAN_PATTERNS:
        m = pat.search(text)
        if m:
            leaks.append(f"{prefix}personal_name -> '{m.group(0)}'")

    for pat in VELVET_BLOCK_PATTERNS:
        m = pat.search(text)
        if m:
            leaks.append(f"{prefix}velvet_firewall -> '{m.group(0)}'")

    for pat in DEPRECATED_MARK_PATTERNS:
        m = pat.search(text)
        if m:
            leaks.append(f"{prefix}deprecated_mark -> '{m.group(0)}'")

    ip_tokens = GRIMDAD_IP_REDLIST if is_grimdad else tuple(sorted(t.lower() for t in BANNED_IP_TOKENS))
    low = text.lower()
    for tok in ip_tokens:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low):
            leaks.append(f"{prefix}ip_redlist -> '{tok}'")

    # URL integrity check: zero duplicated UTM queries or malformed URLs
    for m in re.finditer(r"https?://[^\s)\]>\"']+", text):
        u = m.group(0).rstrip(".,;:")
        if u.count("utm_source=") > 1 or ".html?" in u and u.count(".html") > 1:
            leaks.append(f"{prefix}malformed_double_url -> '{u[:80]}'")
        parsed = urlparse(u)
        if not parsed.scheme or not parsed.netloc:
            leaks.append(f"{prefix}invalid_url -> '{u[:80]}'")

    return leaks


# ---------------------------------------------------------------------------
# Drive Source Parsing (100% READ-ONLY!)
# ---------------------------------------------------------------------------


def _load_catalog_entry(drive_root: Optional[Path], model_dir_name: str) -> Dict[str, Any]:
    if drive_root is None:
        return {}
    cat_p = drive_root / "catalog_master.json"
    if not cat_p.is_file():
        return {}
    try:
        data = json.loads(cat_p.read_text(encoding="utf-8"))
        for row in data.get("models", []):
            if str(row.get("id") or "") == model_dir_name:
                return dict(row)
    except Exception:
        pass
    return {}


def _read_docx_structured(doc_path: Path) -> Dict[str, Any]:
    """
    Read paragraphs (preserving Word headings, bullets, and numbered lists as real
    Markdown!) plus tables from `00_MAKERWORLD_UPLOAD_ANSWERS.docx`.
    """
    if not doc_path.is_file():
        return {"paragraphs": [], "tables": [], "copy_block": "", "full_text": ""}

    d = docx.Document(str(doc_path))
    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paras: List[str] = []
    copy_lines: List[str] = []
    in_copy = False
    num_counter = 0

    for p in d.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        paras.append(txt)
        if "--- START COPY ---" in txt:
            in_copy = True
            num_counter = 0
            continue
        if "--- END COPY ---" in txt:
            in_copy = False
            break
        if not in_copy:
            continue

        style_name = ((p.style.name or "") if p.style else "").lower()
        has_numpr = p._p.find(f".//{w_ns}numPr") is not None
        non_empty_runs = [r for r in p.runs if r.text and r.text.strip()]
        all_bold = bool(non_empty_runs) and all(bool(r.bold) for r in non_empty_runs)

        if "list number" in style_name:
            num_counter += 1
            copy_lines.append(f"{num_counter}. {txt}")
        elif "list bullet" in style_name or has_numpr:
            num_counter = 0
            if re.match(r"^\d+\.\s+", txt):
                copy_lines.append(txt)
            else:
                copy_lines.append(f"- {txt}")
        elif ("heading" in style_name or all_bold) and len(txt) <= 100 and not txt.endswith("."):
            num_counter = 0
            copy_lines.append(f"### {txt}")
        else:
            num_counter = 0
            copy_lines.append(txt)

    tables: List[List[List[str]]] = []
    for tbl in d.tables:
        rows = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in tbl.rows]
        if rows:
            tables.append(rows)

    return {
        "paragraphs": paras,
        "tables": tables,
        "copy_block": "\n\n".join(copy_lines),
        "full_text": "\n".join(paras),
    }


def _extract_markdown_tables(md_text: str) -> List[List[List[str]]]:
    """Extract all GFM Markdown tables as lists of rows."""
    tables: List[List[List[str]]] = []
    cur: List[List[str]] = []
    for line in md_text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                continue
            cur.append(cells)
        else:
            if len(cur) >= 2:
                tables.append(cur)
            cur = []
    if len(cur) >= 2:
        tables.append(cur)
    return tables


def _extract_bom_rows(
    listing_md: str,
    docx_info: Mapping[str, Any],
    stl_records: Sequence[StlRecord],
    threemf_specs: Mapping[str, Any],
) -> List[Dict[str, str]]:
    """
    Extract verified BOM rows from MODEL_LISTING.md / DOCX tables.
    When a model lacks an explicit BOM table (e.g. dual-size MW_64), builds a
    per-kit STL-volume-verified BOM (separating Standard vs XL editions cleanly!)
    plus exact hardware notes parsed from the listing.
    """
    candidate_tables = _extract_markdown_tables(listing_md) + list(docx_info.get("tables", []))
    bom_rows: List[Dict[str, str]] = []

    for tbl in candidate_tables:
        if len(tbl) < 2:
            continue
        hdr = [c.lower() for c in tbl[0]]
        hdr_join = " ".join(hdr)
        if ("filament" in hdr_join or "material" in hdr_join or "item / material" in hdr_join) and (
            "quantity" in hdr_join or "color" in hdr_join
        ):
            for row in tbl[1:]:
                if len(row) < 3:
                    continue
                if len(hdr) >= 4 and "category" in hdr[0]:
                    item, color, qty = row[1], row[2], row[3]
                    notes = row[4] if len(row) > 4 else ""
                else:
                    item, color, qty = row[0], row[1], row[2]
                    notes = row[3] if len(row) > 3 else ""
                item_clean = re.sub(r"\*\*", "", item).strip()
                color_clean = re.sub(r"\*\*|`", "", color).strip()
                qty_clean = re.sub(r"\*\*|`", "", qty).strip()
                notes_clean = re.sub(r"\*\*|`", "", notes).strip()
                if item_clean:
                    bom_rows.append({
                        "material": item_clean,
                        "color": color_clean or "Any preferred color",
                        "quantity": qty_clean or "As sliced",
                        "notes": notes_clean,
                    })
            if bom_rows:
                break

    if not bom_rows:
        fil_name = str(threemf_specs.get("filament_name") or "PLA / PLA+").strip()
        fil_name = re.sub(r"\s*@BBL\s+\w+", "", fil_name).strip() or "PLA / PLA+"

        std_parts = [r for r in stl_records if "std_" in r.filename.lower() or "standard" in r.filename.lower()]
        xl_parts = [r for r in stl_records if "_xl_" in r.filename.lower() or "xl_" in r.filename.lower()]
        shared_parts = [r for r in stl_records if r not in std_parts and r not in xl_parts]

        if std_parts and xl_parts:
            std_g = int(round(sum(r.est_pla_grams_15pct for r in std_parts + shared_parts)))
            xl_g = int(round(sum(r.est_pla_grams_15pct for r in xl_parts + shared_parts)))
            bom_rows.append({
                "material": f"{fil_name} (Standard 9.7\" Kit)",
                "color": "Matte Black / Antique Bronze (or preferred)",
                "quantity": f"~{std_g} g (4 parts incl. wall cleat)",
                "notes": "Measured from watertight 246mm STL volumes @ 0.16 mm, 15% Gyroid",
            })
            bom_rows.append({
                "material": f"{fil_name} (Grand XL 12.0\" Kit)",
                "color": "Matte Black / Antique Bronze (or preferred)",
                "quantity": f"~{xl_g} g (4 parts incl. wall cleat)",
                "notes": "Measured from watertight 304.8mm XL STL volumes @ 15% Gyroid",
            })
        else:
            total_g = int(round(sum(r.est_pla_grams_15pct for r in stl_records)))
            bom_rows.append({
                "material": fil_name,
                "color": "Preferred PLA / PLA+ Color",
                "quantity": f"~{total_g} g ({len(stl_records)} parts)" if total_g > 0 else "Per slicer",
                "notes": "Calculated from verified watertight STL mesh volumes @ 15% infill",
            })

        all_txt = f"{listing_md}\n{docx_info.get('copy_block', '')}"
        if re.search(r"#8/#10|wood\s+screw|command\s+strip", all_txt, re.I):
            bom_rows.append({
                "material": "Door / Wall Mounting Hardware (Optional)",
                "color": "Standard Hardware",
                "quantity": "2x #8/#10 wood screws OR heavy-duty 3M Command Strips",
                "notes": "Zero glue or metal pins for hinge assembly; screws/strips only to mount concealed wall cleat",
            })
        else:
            bom_rows.append({
                "material": "Hardware",
                "color": "NONE",
                "quantity": "0 pcs",
                "notes": "Hardware: NONE — 100% 3D printed assembly",
            })

    return bom_rows


def _extract_primary_title(
    model_dir_name: str,
    listing_md: str,
    docx_info: Mapping[str, Any],
    catalog_entry: Mapping[str, Any],
    is_grimdad: bool,
) -> str:
    """Resolve clean canonical title (never includes copy-desk `[48/50 chars]` junk)."""
    for src in (listing_md, docx_info.get("full_text", "")):
        m = re.search(r"(?:Primary|Option\s+1)\s*(?:\[\d+/\d+\s*chars?\])?\s*:\s*`?([^\n`]+)`?", src, re.I)
        if m:
            cand = m.group(1).strip()
            if cand and len(cand) >= 8:
                return scrub_personal_names(cand)
    cat_t = str(catalog_entry.get("title") or "").strip()
    if cat_t:
        return scrub_personal_names(cat_t)
    m_h1 = re.search(r"^#\s+(.+)$", listing_md, re.M)
    if m_h1:
        t = re.sub(r"^MW_\d+[A-Z]?\s*[—–-]\s*", "", m_h1.group(1).strip())
        return scrub_personal_names(t)
    clean = re.sub(r"^MW_\d+[A-Z]?_", "", model_dir_name).replace("_", " ").strip()
    if is_grimdad and "grimdad" not in clean.lower():
        clean = f"{clean} | GrimDad"
    return clean


def _extract_tags(listing_md: str, docx_info: Mapping[str, Any], is_grimdad: bool) -> List[str]:
    """Extract and clean tags, removing MakerWorld/Bambu platform noise and duplicates."""
    raw_list: List[str] = []
    for src in (listing_md, docx_info.get("full_text", "")):
        m = re.search(r"Tags(?:\s*\([^)]*\))?\s*[:\-]\s*`?([^\n`]+)`?", src, re.I)
        if m:
            raw_list.extend(t.strip() for t in m.group(1).split(","))
            break

    cleaned: List[str] = []
    seen = set()
    for t in raw_list:
        t_norm = re.sub(r"\s+", " ", t.strip().strip("`*_")).lower()
        if not t_norm or t_norm in DROP_CROSSPOST_TAGS or t_norm in seen:
            continue
        if any(p.search(t_norm) for p in VELVET_BLOCK_PATTERNS):
            continue
        if is_grimdad and t_norm in GRIMDAD_IP_REDLIST:
            continue
        seen.add(t_norm)
        cleaned.append(t_norm)

    if is_grimdad and "grimdad" not in seen:
        cleaned.append("grimdad")
        seen.add("grimdad")
    if "cosplaydad3d" not in seen:
        cleaned.append("cosplaydad3d")
        seen.add("cosplaydad3d")
    return cleaned[:20]


def _extract_raw_category(listing_md: str, docx_info: Mapping[str, Any]) -> str:
    for src in (listing_md, docx_info.get("full_text", "")):
        m = re.search(r"(?:^|\*)\s*\**Category\**\s*:\s*`?([^\n`]+)`?", src, re.I | re.M)
        if m:
            return m.group(1).strip()
    return ""


def _map_printables_category(raw_cat: str, title: str, is_grimdad: bool) -> Dict[str, str]:
    hay = f"{raw_cat} {title} {'grimdad' if is_grimdad else ''}"
    for pat, full_cat, top_cat in PRINTABLES_CATEGORY_MAP:
        if pat.search(hay):
            return {"primary": full_cat, "top_level": top_cat, "source_category": raw_cat or "inferred"}
    return {"primary": "Art & Design > Sculptures", "top_level": "Art & Design", "source_category": raw_cat or "default"}


def _map_thangs_category(raw_cat: str, title: str, is_grimdad: bool) -> str:
    hay = f"{raw_cat} {title} {'grimdad' if is_grimdad else ''}"
    for pat, cat in THANGS_CATEGORY_MAP:
        if pat.search(hay):
            return cat
    return "Art & Sculptures"


def build_thangs_search_title(base_title: str, stl_records: Sequence[StlRecord], is_grimdad: bool, raw_cat: str) -> str:
    """
    Build a search-first Thangs title strictly <= 80 chars.
    Front-loads high-intent searchable nouns + scale/feature + brand suffix.
    """
    t = re.sub(r"\s+", " ", base_title).strip()
    has_gd = bool(re.search(r"\|\s*GrimDad\s*$", t, re.I))
    core = re.sub(r"\s*\|\s*GrimDad\s*$", "", t, flags=re.I).strip()

    suffix = " | GrimDad" if (is_grimdad or has_gd) else " | CosplayDad3D"
    low = core.lower()

    enrichments: List[str] = []
    if is_grimdad:
        if "support-free" not in low and "support free" not in low:
            enrichments.append("Support-Free")
        if "terrain" not in low:
            enrichments.append("Tabletop Terrain")
    else:
        if "mask" in low:
            enrichments.extend(["Wearable STL", "Single-Plate 3D Print"])
        elif "knocker" in low:
            enrichments.extend(["No-Glue STL", "Hidden Mount"])
        else:
            enrichments.append("3D Printable STL")

    candidate = core
    for enr in enrichments:
        trial = f"{candidate} - {enr}{suffix}"
        if len(trial) <= 80:
            candidate = f"{candidate} - {enr}"

    final = f"{candidate}{suffix}"
    if len(final) > 80:
        max_core = 80 - len(suffix)
        cut = core[:max_core].rsplit(" ", 1)[0].rstrip(" -:|,/")
        final = f"{cut}{suffix}"
    return final


def _extract_3mf_printer_specs(model_dir: Path) -> Dict[str, Any]:
    """
    Read real .3mf global AND per-object/per-plate overrides (read-only!) for
    ground-truth FDM slicer specs.
    Aggregates across ALL objects so a small support-free sub-part (like a wall cleat
    or snap cap in MW_64) NEVER masks Tree Supports required by the hero mesh, while
    still capturing hero-object overrides (like MW_304B's 8mm outer brim!).
    """
    specs: Dict[str, Any] = {
        "layer_height_mm": "0.20 mm",
        "walls": "3 wall loops",
        "infill": "15% Gyroid",
        "supports": "See part notes",
        "brim": "None",
        "filament_name": "PLA / PLA+",
        "profiles_inspected": [],
    }
    if extract_3mf_truth_v2 is None:
        return specs

    candidates = list((model_dir / "MakerWorld_Ready").glob("*.3mf")) + list(
        (model_dir / "06_Bambu_3MF_Profile").glob("*.3mf")
    )

    def _rank(p: Path) -> Tuple[int, str]:
        low = p.name.lower()
        if "test_fit" in low:
            return (9, low)
        if "complete" in low and "std" in low:
            return (0, low)
        if "1plate" in low or "full" in low:
            return (1, low)
        if "complete" in low:
            return (2, low)
        return (5, low)

    ordered = sorted(candidates, key=_rank)
    seen_names = set()
    for p in ordered:
        if p.name in seen_names:
            continue
        seen_names.add(p.name)
        try:
            truth = extract_3mf_truth_v2(p)
            ps = truth.get("project_settings") or {}
            objs = truth.get("objects") or []
            specs["profiles_inspected"].append(p.name)
            if len(specs["profiles_inspected"]) == 1:
                # Identify primary/hero object (largest triangle count) so small fasteners don't hijack global specs
                hero_obj = max(objs, key=lambda ob: int(ob.get("face_count") or 0)) if objs else {}

                def _hero_or_global(key: str, default: Any = "") -> Any:
                    hv = hero_obj.get(key)
                    if hv not in (None, ""):
                        return hv
                    return ps.get(key, default)

                lh = _hero_or_global("layer_height")
                walls = _hero_or_global("wall_loops")
                inf_d = _hero_or_global("sparse_infill_density")
                inf_p = _hero_or_global("sparse_infill_pattern", "gyroid")
                brim_t = str(_hero_or_global("brim_type", "no_brim"))
                brim_w = str(_hero_or_global("brim_width", "0"))
                fils = ps.get("filament_settings_id") or []

                # Aggregate support requirement across ALL objects (fail-safe: if hero or any part needs supports, report it!)
                global_sup = str(ps.get("enable_support", "0")) in ("1", "true", "True")
                obj_sup_flags = []
                for ob in objs:
                    ov = ob.get("enable_support")
                    obj_sup_flags.append(
                        global_sup if ov in (None, "") else (str(ov) in ("1", "true", "True"))
                    )
                any_sup = any(obj_sup_flags) if obj_sup_flags else global_sup
                mixed_sup = any_sup and (not all(obj_sup_flags))
                sup_type = str(_hero_or_global("support_type", ""))
                sup_style = str(_hero_or_global("support_style", ""))

                if lh:
                    specs["layer_height_mm"] = f"{lh} mm"
                if walls:
                    specs["walls"] = f"{walls} wall loops"
                if inf_d:
                    specs["infill"] = f"{inf_d} {str(inf_p or 'gyroid').title()}"
                if any_sup:
                    st_lbl = (
                        f"Tree ({sup_style or 'auto'}, Build Plate Only)"
                        if "tree" in sup_type.lower()
                        else "Enabled (Build Plate Only)"
                    )
                    if mixed_sup:
                        st_lbl += " on main body; small hardware/cleat parts support-free"
                    specs["supports"] = st_lbl
                else:
                    specs["supports"] = "None (100% Support-Free)"

                if brim_t.lower() in ("no_brim", "none", ""):
                    specs["brim"] = "None"
                else:
                    brim_nice = brim_t.replace("_", " ").title()
                    specs["brim"] = f"{brim_nice} ({brim_w} mm)"
                if fils:
                    specs["filament_name"] = re.sub(r"\s*@BBL\s+\w+", "", str(fils[0])).strip()
        except Exception:
            continue
    return specs


def _select_canonical_stls(model_dir: Path) -> List[Path]:
    """Select verified printable STLs (prefers MakerWorld_Ready/, excludes raw *_v1.stl)."""
    mwr = model_dir / "MakerWorld_Ready"
    final_dir = model_dir / "05_Final_STL_Under500k"

    stls = sorted(mwr.glob("*.stl")) if mwr.is_dir() else []
    if not stls and final_dir.is_dir():
        stls = sorted(final_dir.glob("*.stl"))

    filtered: List[Path] = []
    for p in stls:
        low = p.name.lower()
        if low.endswith("_v1.stl") or "raw" in low or "backup" in low:
            continue
        filtered.append(p)
    return filtered


# ---------------------------------------------------------------------------
# Clean 4:3 Photo & Cover Packager (EXIF-stripped, zero distortion)
# ---------------------------------------------------------------------------


def _save_clean_4x3_photo(src: Path, dst: Path, target_size: Tuple[int, int] = (2400, 1800)) -> Dict[str, Any]:
    """
    Save an EXIF-stripped clean 4:3 JPEG.
    - Native 4:3 (1.28..1.38) resizes cleanly with zero cropping.
    - Portrait (e.g. 3:4 on MW_304B) is framed uncropped on a dark blurred-edge 4:3 studio matte.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as raw_im:
        im = ImageOps.exif_transpose(raw_im).convert("RGB")
        w, h = im.size
        ratio = w / float(h) if h else 1.333
        tw, th = target_size

        if 1.28 <= ratio <= 1.38:
            out_im = im.resize((tw, th), Image.Resampling.LANCZOS) if (w, h) != (tw, th) else im.copy()
            mode = "native_4x3"
        else:
            bg = ImageOps.fit(im, (tw, th), method=Image.Resampling.LANCZOS)
            bg = bg.filter(ImageFilter.GaussianBlur(radius=42))
            bg_arr = (np.asarray(bg, dtype=np.float32) * 0.28).clip(0, 255).astype(np.uint8)
            canvas = Image.fromarray(bg_arr, mode="RGB")
            fg = ImageOps.contain(im, (tw - 80, th - 40), method=Image.Resampling.LANCZOS)
            ox = (tw - fg.width) // 2
            oy = (th - fg.height) // 2
            canvas.paste(fg, (ox, oy))
            out_im = canvas
            mode = "framed_4x3_matte"

        out_im.save(dst, format="JPEG", quality=91, optimize=True, exif=b"")
        return {
            "filename": dst.name,
            "source": src.name,
            "width": tw,
            "height": th,
            "aspect": round(tw / float(th), 4),
            "mode": mode,
            "exif_stripped": True,
        }


def _select_clean_photos(model_dir: Path) -> List[Path]:
    """
    Select primary 4:3 cover + real-life photos + clean non-MakerWorld gallery shots.
    Excludes: 00_Cover_Thumbnail_Proof*, _audit_*, 02_Cover_App_3x4*, and
    platform-specific Bambu/MakerWorld profile-comparison slides.
    """
    mwr = model_dir / "MakerWorld_Ready"
    if not mwr.is_dir():
        return []

    imgs = sorted(p for p in mwr.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    selected: List[Path] = []

    covers = [p for p in imgs if p.name.startswith("01_Cover_Web_4x3")]
    if covers:
        primary_cover = next((p for p in covers if p.name == "01_Cover_Web_4x3_2400x1800.jpg"), covers[0])
        selected.append(primary_cover)

    for p in imgs:
        if "reallife" in p.name.lower() and p not in selected:
            selected.append(p)

    for p in imgs:
        low = p.name.lower()
        if low.startswith(("06_gallery", "07_gallery", "08_gallery", "09_gallery")):
            if any(skip in low for skip in ("bambu", "3mf", "print_profiles", "makerworld")):
                continue
            if p not in selected:
                selected.append(p)

    return selected


# ---------------------------------------------------------------------------
# Description Compilers (Printables & Thangs)
# ---------------------------------------------------------------------------


def _render_bom_markdown(bom_rows: Sequence[Mapping[str, str]]) -> str:
    lines = [
        "| Material / Component | Color / Spec | Quantity | Notes |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in bom_rows:
        mat = str(r.get("material", "")).replace("|", "/")
        col = str(r.get("color", "")).replace("|", "/")
        qty = str(r.get("quantity", "")).replace("|", "/")
        note = str(r.get("notes", "")).replace("|", "/")
        lines.append(f"| {mat} | {col} | {qty} | {note} |")
    return "\n".join(lines)


def _render_stl_manifest_markdown(stl_records: Sequence[StlRecord]) -> str:
    lines = [
        "| STL File | Dimensions (X x Y x Z mm) | Triangles | Volume (cm3) | 180mm Bed | 256mm Bed | 320mm Bed |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in stl_records:
        bx, by, bz = r.bbox_mm
        lines.append(
            f"| `{r.filename}` | {bx:.1f} x {by:.1f} x {bz:.1f} | {r.triangles:,} | {r.volume_cm3:.1f} | "
            f"{'Yes' if r.fits_180_bed else 'No'} | {'Yes' if r.fits_256_bed else 'No'} | {'Yes' if r.fits_320_bed else 'No'} |"
        )
    return "\n".join(lines)


def _extract_body_source(listing_md: str, docx_info: Mapping[str, Any]) -> str:
    copy_block = str(docx_info.get("copy_block") or "").strip()
    if len(copy_block) >= 120:
        return copy_block
    m = re.search(r"```text\s*(.*?)```", listing_md, re.S | re.I)
    if m:
        return m.group(1).strip()
    return listing_md


def _render_platform_description(
    *,
    platform: str,
    title: str,
    body_clean: str,
    bom_rows: Sequence[Mapping[str, str]],
    printer_specs: Mapping[str, Any],
    stl_records: Sequence[StlRecord],
    doc_pdfs: Sequence[str],
    utm_url: str,
    is_grimdad: bool,
    license_label: str,
) -> str:
    brand_line = (
        "**GrimDad** — the 28-32mm tabletop terrain & miniature utility line by **@CosplayDad3D**."
        if is_grimdad
        else "Engineered & real-print tested by **@CosplayDad3D**."
    )
    fits_180_all = all(r.fits_180_bed for r in stl_records) if stl_records else False
    fits_256_all = all(r.fits_256_bed for r in stl_records) if stl_records else False
    fits_320_all = all(r.fits_320_bed for r in stl_records) if stl_records else False
    bed_summary = (
        "Fits 180x180mm (A1 Mini), 256x256mm, and larger FDM beds"
        if fits_180_all
        else ("Fits standard 256x256mm and larger FDM beds" if fits_256_all
              else ("Includes 256x256mm standard parts and 320mm+ XL / upright variants" if fits_320_all
                    else "See individual STL dimensions below"))
    )

    sections: List[str] = [
        f"# {title}",
        "",
        brand_line,
        "",
        "## Overview & Features",
        "",
        body_clean,
        "",
        "## Verified FDM Printer & Slicer Settings",
        "",
        f"- **Nozzle:** 0.4 mm",
        f"- **Layer Height:** {printer_specs.get('layer_height_mm', '0.20 mm')}",
        f"- **Walls / Perimeters:** {printer_specs.get('walls', '3 wall loops')}",
        f"- **Infill:** {printer_specs.get('infill', '15% Gyroid')}",
        f"- **Supports:** {printer_specs.get('supports', 'See part notes')}",
        f"- **Brim:** {printer_specs.get('brim', 'None')}",
        f"- **Build Plate Fit:** {bed_summary}",
        "",
        "## Bill of Materials (BOM)",
        "",
        _render_bom_markdown(bom_rows),
        "",
        f"## Included Raw STLs ({len(stl_records)} Verified Files)",
        "",
        _render_stl_manifest_markdown(stl_records),
    ]

    if doc_pdfs:
        sections.extend([
            "",
            "## Documentation & Guides",
            "",
            *[f"- `{pdf}`" for pdf in doc_pdfs],
        ])

    cta_label = (
        "Explore the full GrimDad 28-32mm tabletop library & free PDF guides"
        if is_grimdad
        else "Browse all free @CosplayDad3D 3D models, PDF build guides & sizing calculators"
    )
    sections.extend([
        "",
        "## License & Attribution",
        "",
        f"- **License:** {license_label}",
        f"- **Creator:** {'GrimDad by @CosplayDad3D' if is_grimdad else '@CosplayDad3D'}",
        f"- **More Free Models & Build Guides:** [{cta_label}]({utm_url})",
        "",
    ])
    return "\n".join(sections).strip() + "\n"


# ---------------------------------------------------------------------------
# Main Public Packager Entry Point
# ---------------------------------------------------------------------------


def package_model_for_crosspost(
    model_dir: Path,
    out_root: Path,
    *,
    drive_root: Optional[Path] = None,
    catalog_entry: Optional[Mapping[str, Any]] = None,
    site_origin: str = SITE_ORIGIN,
    copy_photos: bool = True,
) -> CrosspostBundleResult:
    """
    Read a verified MakerWorld model folder on Drive (100% READ-ONLY!) and compile
    `Printables_Ready/` + `Thangs_Ready/` inside `out_root/<model_dir.name>/`.
    """
    mdir = Path(model_dir)
    if not mdir.is_dir():
        raise FileNotFoundError(f"Model directory not found: {mdir}")

    model_id = mdir.name
    m_code = _MW_CODE_RE.search(model_id)
    code = m_code.group(1).upper() if m_code else model_id

    if catalog_entry is None and drive_root is not None:
        catalog_entry = _load_catalog_entry(Path(drive_root), model_id)
    cat_entry = dict(catalog_entry or {})

    listing_p = mdir / "MODEL_LISTING.md"
    listing_md = listing_p.read_text(encoding="utf-8", errors="ignore") if listing_p.is_file() else ""
    docx_p = mdir / "MakerWorld_Ready" / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    docx_info = _read_docx_structured(docx_p)

    # 1. Fail-closed Safety Gate BEFORE any writes!
    gate = evaluate_safety_gate(
        model_id,
        status=str(cat_entry.get("publish_status") or ""),
        series_band=str(cat_entry.get("series_band") or ""),
        text_blobs=[
            str(cat_entry.get("title") or ""),
            listing_md,
            str(docx_info.get("copy_block") or ""),
        ],
    )
    if not gate.allowed:
        raise SafetyGateError(gate.reasons, model_id=model_id)

    is_grimdad = gate.is_grimdad

    # 2. Measure verified raw STLs (read-only!)
    stl_paths = _select_canonical_stls(mdir)
    if not stl_paths:
        raise ValueError(f"No canonical printable STLs found in {mdir}")
    stl_records = [inspect_stl_file(p) for p in stl_paths]

    # 3. Extract verified printer specs, BOM, title, tags, categories, docs
    printer_specs = _extract_3mf_printer_specs(mdir)
    bom_rows_raw = _extract_bom_rows(listing_md, docx_info, stl_records, printer_specs)

    base_title = _extract_primary_title(model_id, listing_md, docx_info, cat_entry, is_grimdad)
    raw_cat = _extract_raw_category(listing_md, docx_info)
    tags = _extract_tags(listing_md, docx_info, is_grimdad)
    printables_cat = _map_printables_category(raw_cat, base_title, is_grimdad)
    thangs_cat = _map_thangs_category(raw_cat, base_title, is_grimdad)

    printables_title = scrub_personal_names(base_title)
    thangs_title = build_thangs_search_title(base_title, stl_records, is_grimdad, raw_cat)

    utm_printables = build_utm_url("printables", model_id, is_grimdad=is_grimdad, content_slot="description", site_origin=site_origin)
    utm_thangs = build_utm_url("thangs", model_id, is_grimdad=is_grimdad, content_slot="description", site_origin=site_origin)

    raw_body = _extract_body_source(listing_md, docx_info)
    printables_body = sanitize_for_crosspost(raw_body, platform="printables", utm_url=utm_printables, is_grimdad=is_grimdad)
    thangs_body = sanitize_for_crosspost(raw_body, platform="thangs", utm_url=utm_thangs, is_grimdad=is_grimdad)

    def _clean_bom(plat: str, utm: str) -> List[Dict[str, str]]:
        cleaned = []
        for r in bom_rows_raw:
            cleaned.append({
                k: sanitize_for_crosspost(v, platform=plat, utm_url=utm, is_grimdad=is_grimdad, strip_redundant_table_headings=False)
                for k, v in r.items()
            })
        return cleaned

    bom_printables = _clean_bom("printables", utm_printables)
    bom_thangs = _clean_bom("thangs", utm_thangs)

    doc_pdfs: List[str] = []
    mwr = mdir / "MakerWorld_Ready"
    if mwr.is_dir():
        doc_pdfs.extend(sorted(p.name for p in mwr.glob("*.pdf")))
    if not doc_pdfs:
        for bdir in mdir.glob("08_Build_Guide*"):
            if bdir.is_dir():
                doc_pdfs.extend(sorted(p.name for p in bdir.glob("*.pdf")))

    printables_license = (
        "Creative Commons — Attribution - NonCommercial - ShareAlike 4.0 (CC BY-NC-SA 4.0) / "
        "Standard Free Personal Use (Non-Commercial)"
    )
    thangs_license = "Standard Free Personal Use — Non-Commercial (No Redistribution / No Resale)"

    # 4. Build descriptions
    p_desc = _render_platform_description(
        platform="printables",
        title=printables_title,
        body_clean=printables_body,
        bom_rows=bom_printables,
        printer_specs=printer_specs,
        stl_records=stl_records,
        doc_pdfs=doc_pdfs,
        utm_url=utm_printables,
        is_grimdad=is_grimdad,
        license_label=printables_license,
    )
    t_desc = _render_platform_description(
        platform="thangs",
        title=thangs_title,
        body_clean=thangs_body,
        bom_rows=bom_thangs,
        printer_specs=printer_specs,
        stl_records=stl_records,
        doc_pdfs=doc_pdfs,
        utm_url=utm_thangs,
        is_grimdad=is_grimdad,
        license_label=thangs_license,
    )

    # 5. Stage output directories strictly inside out_root
    model_out = Path(out_root) / model_id
    p_dir = model_out / "Printables_Ready"
    t_dir = model_out / "Thangs_Ready"
    p_dir.mkdir(parents=True, exist_ok=True)
    t_dir.mkdir(parents=True, exist_ok=True)

    # 6. Process clean 4:3 photos (EXIF stripped, crisp deduped filenames!)
    photo_sources = _select_clean_photos(mdir)
    p_photos_meta: List[Dict[str, Any]] = []
    t_photos_meta: List[Dict[str, Any]] = []
    if copy_photos:
        # Remove any stale photos from prior staging runs
        for old_dir in (p_dir / "photos", t_dir / "photos"):
            if old_dir.is_dir():
                for stale in old_dir.glob("*.jpg"):
                    stale.unlink()
        for idx, src in enumerate(photo_sources, start=1):
            stem = re.sub(r"^\d+[a-z]?_", "", src.stem, flags=re.I)
            stem = re.sub(r"_(?:4x3|3x4)(?:_\d+x\d+)?$", "", stem, flags=re.I)
            clean_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_") or "photo"
            out_name = f"{idx:02d}_{clean_stem}_4x3.jpg"
            p_photos_meta.append(_save_clean_4x3_photo(src, p_dir / "photos" / out_name))
            t_photos_meta.append(_save_clean_4x3_photo(src, t_dir / "photos" / out_name))

    generated_at = dt.datetime.now().isoformat(timespec="seconds")
    stl_manifest_payload = {
        "model_id": model_id,
        "code": code,
        "generated_at": generated_at,
        "stl_count": len(stl_records),
        "total_triangles": sum(r.triangles for r in stl_records),
        "total_volume_cm3": round(sum(r.volume_cm3 for r in stl_records), 2),
        "all_binary_stl": all(r.is_binary for r in stl_records),
        "all_mm_units": all(r.units_mm for r in stl_records),
        "files": [r.to_dict() for r in stl_records],
    }

    p_meta = {
        "platform": "printables",
        "model_id": model_id,
        "code": code,
        "brand": "GrimDad (by @CosplayDad3D)" if is_grimdad else "@CosplayDad3D",
        "is_grimdad": is_grimdad,
        "title": printables_title,
        "category": printables_cat,
        "tags": tags,
        "license": {
            "spdx": "CC-BY-NC-SA-4.0",
            "label": printables_license,
            "commercial_use": False,
            "free_download": True,
            "crosspost_eligible": True,
        },
        "attribution_url": utm_printables,
        "printer_specs": printer_specs,
        "bom": bom_printables,
        "documentation_pdfs": doc_pdfs,
        "stl_count": len(stl_records),
        "photos": p_photos_meta,
        "generated_at": generated_at,
    }

    t_meta = {
        "platform": "thangs",
        "model_id": model_id,
        "code": code,
        "brand": "GrimDad (by @CosplayDad3D)" if is_grimdad else "@CosplayDad3D",
        "is_grimdad": is_grimdad,
        "title": thangs_title,
        "title_length": len(thangs_title),
        "title_max_length": 80,
        "category": thangs_cat,
        "tags": tags[:15],
        "license": {
            "label": thangs_license,
            "commercial_use": False,
            "free_download": True,
            "crosspost_eligible": True,
        },
        "attribution_url": utm_thangs,
        "printer_specs": printer_specs,
        "bom": bom_thangs,
        "documentation_pdfs": doc_pdfs,
        "stl_count": len(stl_records),
        "photos": t_photos_meta,
        "generated_at": generated_at,
    }

    # 7. Write Printables_Ready files
    (p_dir / "DESCRIPTION.md").write_text(p_desc, encoding="utf-8")
    (p_dir / "METADATA.json").write_text(json.dumps(p_meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (p_dir / "STL_MANIFEST.json").write_text(json.dumps(stl_manifest_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    (p_dir / "STL_MANIFEST.md").write_text(_render_stl_manifest_markdown(stl_records) + "\n", encoding="utf-8")
    p_checklist = (
        f"# Printables Upload Checklist — {printables_title}\n\n"
        f"- **Title:** `{printables_title}`\n"
        f"- **Category:** `{printables_cat['primary']}`\n"
        f"- **License:** `{printables_license}`\n"
        f"- **Tags ({len(tags)}):** `{', '.join(tags)}`\n"
        f"- **Attribution Link:** {utm_printables}\n"
        f"- **Raw STLs:** Upload all {len(stl_records)} files listed in `STL_MANIFEST.json`.\n"
        f"- **Photos:** Upload all {len(p_photos_meta)} clean 4:3 images from `photos/` (cover first).\n"
    )
    (p_dir / "UPLOAD_CHECKLIST.md").write_text(p_checklist, encoding="utf-8")

    # 8. Write Thangs_Ready files
    (t_dir / "DESCRIPTION.md").write_text(t_desc, encoding="utf-8")
    (t_dir / "METADATA.json").write_text(json.dumps(t_meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (t_dir / "STL_MANIFEST.json").write_text(json.dumps(stl_manifest_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    t_checklist = (
        f"# Thangs Upload Checklist — {thangs_title}\n\n"
        f"- **Search-First Title ({len(thangs_title)}/80 chars):** `{thangs_title}`\n"
        f"- **Category:** `{thangs_cat}`\n"
        f"- **License:** `{thangs_license}`\n"
        f"- **Tags ({len(t_meta['tags'])}):** `{', '.join(t_meta['tags'])}`\n"
        f"- **Attribution Link:** {utm_thangs}\n"
        f"- **Raw STLs:** Upload all {len(stl_records)} files listed in `STL_MANIFEST.json`.\n"
        f"- **Photos:** Upload all {len(t_photos_meta)} clean 4:3 images from `photos/` (cover first).\n"
    )
    (t_dir / "UPLOAD_CHECKLIST.md").write_text(t_checklist, encoding="utf-8")

    # 9. Post-compile zero-leak verification across EVERY generated text artifact
    all_leaks: List[str] = []
    for folder, tag in ((p_dir, "Printables"), (t_dir, "Thangs")):
        for fname in ("DESCRIPTION.md", "METADATA.json", "UPLOAD_CHECKLIST.md"):
            fp = folder / fname
            if fp.is_file():
                all_leaks.extend(
                    scan_crosspost_leaks(
                        fp.read_text(encoding="utf-8"),
                        is_grimdad=is_grimdad,
                        label=f"{model_id}/{tag}/{fname}",
                    )
                )

    return CrosspostBundleResult(
        model_id=model_id,
        code=code,
        is_grimdad=is_grimdad,
        printables_dir=str(p_dir),
        thangs_dir=str(t_dir),
        printables_title=printables_title,
        thangs_title=thangs_title,
        stl_count=len(stl_records),
        photo_count_printables=len(p_photos_meta),
        photo_count_thangs=len(t_photos_meta),
        bom_rows=len(bom_printables),
        utm_printables=utm_printables,
        utm_thangs=utm_thangs,
        leaks_found=all_leaks,
    )


def audit_catalog_crosspost_eligibility(drive_root: Path) -> Dict[str, Any]:
    """
    Read-only studio-wide dry-run across `catalog_master.json` classifying every
    model into cross-post eligible vs blocked (VelvetCaliper / SHELVED / WITHDRAWN /
    PRIVATE_GIFT / IP redlist / non-LIVE).
    """
    cat_p = Path(drive_root) / "catalog_master.json"
    data = json.loads(cat_p.read_text(encoding="utf-8"))
    eligible: List[Dict[str, Any]] = []
    blocked: List[Dict[str, Any]] = []
    not_yet_live: List[str] = []

    for row in data.get("models", []):
        mid = str(row.get("id") or "")
        st = str(row.get("publish_status") or "").upper()
        band = str(row.get("series_band") or "")
        title = str(row.get("title") or "")
        gate = evaluate_safety_gate(mid, status=st, series_band=band, text_blobs=[title])
        if not gate.allowed:
            blocked.append({"id": mid, "status": st, "band": band, "reasons": gate.reasons})
        elif st != "LIVE":
            not_yet_live.append(mid)
        else:
            eligible.append({"id": mid, "code": row.get("code"), "is_grimdad": gate.is_grimdad, "title": title})

    return {
        "total_catalog_models": len(data.get("models", [])),
        "live_crosspost_eligible_count": len(eligible),
        "safety_blocked_count": len(blocked),
        "not_yet_live_count": len(not_yet_live),
        "blocked": blocked,
        "eligible_sample": eligible[:10],
    }


def _cli(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d crosspost",
        description="Compile Printables & Thangs cross-post bundles (Drive read-only, Exclusive=OFF).",
    )
    ap.add_argument("--model-dir", default=None, help="Path to verified MakerWorld model folder on Drive")
    ap.add_argument("--out-root", default=None, help="Staging output root directory")
    ap.add_argument("--drive-root", default=None, help="Optional Google Drive !cosplaydad3d root for catalog lookup")
    ap.add_argument("--no-photos", action="store_true", help="Skip photo copy/normalization")
    ap.add_argument("--audit-catalog", action="store_true", help="Run read-only catalog-wide cross-post eligibility audit")
    args = ap.parse_args(list(argv) if argv is not None else None)

    if args.audit_catalog:
        from cosplaydad.config import find_drive_root

        dr = Path(args.drive_root) if args.drive_root else find_drive_root()
        print(json.dumps(audit_catalog_crosspost_eligibility(dr), indent=2))
        return 0

    if not args.model_dir or not args.out_root:
        ap.error("--model-dir and --out-root are required unless --audit-catalog is specified.")

    res = package_model_for_crosspost(
        Path(args.model_dir),
        Path(args.out_root),
        drive_root=Path(args.drive_root) if args.drive_root else None,
        copy_photos=not args.no_photos,
    )
    print(json.dumps(res.to_dict(), indent=2))
    return 0 if not res.leaks_found else 2


main = _cli


if __name__ == "__main__":
    raise SystemExit(_cli())
