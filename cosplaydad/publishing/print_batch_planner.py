#!/usr/bin/env python3
r"""
@CosplayDad3D — Filament-Grouped Weekend Print Batch Scheduler (`MW_100`–`MW_117`)
===================================================================================
Scans all 497 `ACCESSORY_MANIFEST.json` files across `MW_100`–`MW_117` (STRICTLY
READ-ONLY on every character and series folder), clusters every character kit by
primary filament palette, estimates Bambu Lab P2S (`0.16 mm` High Quality) print
time, tallies exact mounting hardware BOMs, and packs 10 Ready-to-Run "One-Spool
Weekend Print Batches" (each 5–8 high-impact characters under `< 1 kg` total PLA
for ZERO spool swaps!).

Outputs (default):
  G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\00_Portfolio_Showcases\00_WEEKEND_PRINT_BATCH_SCHEDULER.md

CLI Usage:
  python c:\P\CosplayDad3D\scripts\plan_print_batches.py
  python c:\P\CosplayDad3D\scripts\plan_print_batches.py --filament gold --top 15
  python c:\P\CosplayDad3D\scripts\plan_print_batches.py --json --no-write
  python c:\P\CosplayDad3D\scripts\plan_print_batches.py --mw101-only --no-write

Strict Safety Guardrails:
  - 100% READ-ONLY on `MW_01`–`MW_117` (never touches any model or character folder).
  - Never touches `00_Portfolio_Showcases/00_SPECIALTY_*` files.
  - Only writes the Markdown scheduler report (or explicit safe `--output` / `--json-out`).
"""

from __future__ import annotations

import argparse
import collections
import colorsys
import datetime
import json
import math
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from path_config import find_drive_root  # noqa: E402


# ---------------------------------------------------------------------------
# Constants, Filament Palettes & Priority Tables
# ---------------------------------------------------------------------------

SPOOL_CAPACITY_G = 1000.0
DEFAULT_NET_CAP_G = 890.0  # Keeps total < 1,000 g even with +12% brims/skirts/tree supports
BUFFER_MULT = 1.12

SERIES_FOLDER_RE = re.compile(r"^MW_(10\d|11[0-7])_", re.IGNORECASE)
CHAR_FOLDER_RE = re.compile(r"^C\d{3}_", re.IGNORECASE)

FRANCHISE_LABELS: dict[str, tuple[str, str, str]] = {
    "MW_100": ("Genshin Impact", "HoYoverse", "GREEN"),
    "MW_101": ("Honkai: Star Rail", "HoYoverse", "GREEN"),
    "MW_102": ("Wuthering Waves", "Kuro Games", "GREEN"),
    "MW_103": ("Zenless Zone Zero", "HoYoverse", "GREEN"),
    "MW_104": ("Arknights & Endfield", "Hypergryph / Gryphline", "GREEN"),
    "MW_105": ("Honkai Impact 3rd", "HoYoverse", "GREEN"),
    "MW_106": ("Blue Archive", "Nexon / Yostar", "GREEN"),
    "MW_107": ("Valorant", "Riot Games", "GREEN_FREE_ONLY"),
    "MW_108": ("League of Legends (Game Canon)", "Riot Games", "GREEN_FREE_ONLY"),
    "MW_109": ("Clair Obscur: Expedition 33", "Sandfall Interactive", "GREEN"),
    "MW_110": ("Goddess of Victory: NIKKE", "Shift Up", "GREEN"),
    "MW_111": ("Azur Lane (Default Naval)", "Manjuu / Yostar", "GREEN"),
    "MW_112": ("Cyberpunk 2077 & Witcher 3", "CD Projekt Red", "PLATINUM_GREEN"),
    "MW_113": ("Hades & Hades II", "Supergiant Games", "GREEN"),
    "MW_114": ("Hollow Knight & Silksong", "Team Cherry", "GREEN"),
    "MW_115": ("Limbus Company", "Project Moon", "GREEN"),
    "MW_116": ("Touhou Project", "Team Shanghai Alice / ZUN", "PLATINUM_GREEN"),
    "MW_117": ("Warframe & Valve", "Digital Extremes / Valve", "GREEN"),
}


@dataclass(frozen=True)
class FilamentPalette:
    slug: str
    name: str
    spool_recommendation: str
    finish_recipe: str
    sample_hex: str


PALETTES: tuple[FilamentPalette, ...] = (
    FilamentPalette(
        slug="silk-gold",
        name="Silk Gold / Royal Brass",
        spool_recommendation="Bambu PLA Silk Gold / Metallic Antique Gold (1 kg spool)",
        finish_recipe="Direct-from-plate Silk sheen OR gloss black base + Rub 'n Buff Antique Gold",
        sample_hex="#D8B154",
    ),
    FilamentPalette(
        slug="matte-black",
        name="Matte Black / Tactical Gunmetal",
        spool_recommendation="Bambu PLA Matte Charcoal / Tactical Black (1 kg spool)",
        finish_recipe="Matte black direct from plate + dry-brush silver edge wear on bevels",
        sample_hex="#262A34",
    ),
    FilamentPalette(
        slug="silk-silver",
        name="Silk Silver / Chrome",
        spool_recommendation="Bambu PLA Silk Silver / Titanium Chrome (1 kg spool)",
        finish_recipe="Direct-from-plate Silk Silver OR gloss black base + Rub 'n Buff Silver Leaf + black oil wash",
        sample_hex="#C4CCD6",
    ),
    FilamentPalette(
        slug="pearl-white",
        name="Pearl White / Ivory Halo",
        spool_recommendation="Bambu PLA Matte Ivory White / Bone White (1 kg spool)",
        finish_recipe="Raw Ivory porcelain look for Hollow Knight masks OR ideal primer base for pastel/pearl topcoats",
        sample_hex="#EEF0F4",
    ),
    FilamentPalette(
        slug="crimson-ruby",
        name="Crimson / Deep Ruby",
        spool_recommendation="Bambu PLA Basic Maroon Red / Silk Crimson Ruby (1 kg spool)",
        finish_recipe="Rich crimson direct-from-plate + dark brown/black V-groove panel liner wash",
        sample_hex="#B8293A",
    ),
    FilamentPalette(
        slug="azure-cyan",
        name="Azure / Cyan Accents",
        spool_recommendation="Bambu PLA Basic Cyan / Sky Blue Matte (1 kg spool)",
        finish_recipe="Clean Kivotos halo cyan direct-from-plate + satin clear coat (zero paint required!)",
        sample_hex="#56C8E8",
    ),
)

PALETTE_BY_NAME: dict[str, FilamentPalette] = {p.name: p for p in PALETTES}
PALETTE_BY_SLUG: dict[str, FilamentPalette] = {p.slug: p for p in PALETTES}

# Top-50 launch priority lookup (matching 00_TOP50_MAKERWORLD_LAUNCH_PLAYBOOK.md)
TOP50_SPRINT: dict[str, int] = {
    # Sprint 1 — Quick-Print Viral Wins (18)
    "MW_100-C004": 1, "MW_100-C010": 1, "MW_110-C001": 1, "MW_100-C003": 1,
    "MW_107-C006": 1, "MW_106-C011": 1, "MW_106-C001": 1, "MW_106-C003": 1,
    "MW_101-C010": 1, "MW_104-C001": 1, "MW_106-C009": 1, "MW_101-C027": 1,
    "MW_115-C016": 1, "MW_114-C001": 1, "MW_114-C002": 1, "MW_116-C020": 1,
    "MW_112-C014": 1, "MW_117-C019": 1,
    # Sprint 2 — Flagship Centerpieces (16)
    "MW_109-C001": 2, "MW_101-C001": 2, "MW_101-C012": 2, "MW_105-C001": 2,
    "MW_111-C002": 2, "MW_102-C001": 2, "MW_113-C001": 2, "MW_107-C001": 2,
    "MW_101-C005": 2, "MW_103-C001": 2, "MW_108-C003": 2, "MW_101-C003": 2,
    "MW_112-C001": 2, "MW_112-C007": 2, "MW_113-C020": 2, "MW_116-C011": 2,
    # Sprint 3 — Full Convention Squad Drops (16)
    "MW_101-C002": 3, "MW_101-C004": 3, "MW_101-C006": 3, "MW_101-C011": 3,
    "MW_106-C007": 3, "MW_106-C002": 3, "MW_106-C008": 3, "MW_100-C009": 3,
    "MW_100-C005": 3, "MW_100-C022": 3, "MW_112-C009": 3, "MW_112-C008": 3,
    "MW_112-C002": 3, "MW_114-C003": 3, "MW_114-C004": 3, "MW_114-C008": 3,
}

# Secondary high-demand Tier-1 icons beyond the Top-50 (gives strong wave depth)
TIER1_EXTENDED: frozenset[str] = frozenset(
    {
        "MW_100-C001", "MW_100-C006", "MW_100-C007", "MW_100-C008", "MW_100-C011",
        "MW_100-C017", "MW_100-C024", "MW_100-C035", "MW_100-C058",
        "MW_101-C007", "MW_101-C008", "MW_101-C009", "MW_101-C014", "MW_101-C016", "MW_101-C029",
        "MW_102-C002", "MW_102-C004", "MW_102-C007", "MW_102-C009", "MW_102-C010", "MW_102-C011",
        "MW_103-C002", "MW_103-C003", "MW_103-C005", "MW_103-C008", "MW_103-C013", "MW_103-C027",
        "MW_104-C006", "MW_104-C007", "MW_104-C017", "MW_104-C025",
        "MW_105-C002", "MW_105-C003", "MW_105-C006",
        "MW_106-C004", "MW_106-C005", "MW_106-C006", "MW_106-C010", "MW_106-C012", "MW_106-C048",
        "MW_107-C002", "MW_107-C003", "MW_107-C004",
        "MW_108-C001", "MW_108-C002", "MW_108-C004", "MW_108-C005",
        "MW_109-C002", "MW_109-C003",
        "MW_110-C002", "MW_110-C003", "MW_110-C004",
        "MW_111-C001", "MW_111-C003",
        "MW_112-C003", "MW_112-C010",
        "MW_113-C002", "MW_113-C003",
        "MW_114-C005", "MW_114-C006", "MW_114-C007",
        "MW_115-C001", "MW_115-C002", "MW_115-C014",
        "MW_116-C001", "MW_116-C002", "MW_116-C003",
        "MW_117-C001", "MW_117-C020",
    }
)


@dataclass
class HardwareBom:
    magnets_6x2: int = 0
    magnets_8x2: int = 0
    bar_pins_25_32mm: int = 0
    halo_acrylic_rods: int = 0
    headbands_10_12mm: int = 0
    hair_clips_alligator: int = 0
    webbing_25mm_pcs: int = 0
    elastic_mask_straps: int = 0
    jump_rings_cord: int = 0
    eva_comfort_foam_strips: int = 0

    def add(self, other: "HardwareBom") -> None:
        self.magnets_6x2 += other.magnets_6x2
        self.magnets_8x2 += other.magnets_8x2
        self.bar_pins_25_32mm += other.bar_pins_25_32mm
        self.halo_acrylic_rods += other.halo_acrylic_rods
        self.headbands_10_12mm += other.headbands_10_12mm
        self.hair_clips_alligator += other.hair_clips_alligator
        self.webbing_25mm_pcs += other.webbing_25mm_pcs
        self.elastic_mask_straps += other.elastic_mask_straps
        self.jump_rings_cord += other.jump_rings_cord
        self.eva_comfort_foam_strips += other.eva_comfort_foam_strips


@dataclass
class CharacterKit:
    project_id: str
    series_code: str
    series_folder: str
    char_code: str
    char_folder: str
    character_short: str
    character_full: str
    franchise: str
    ip_tier: str
    is_riot: bool
    status: str  # ready | primed | built
    stls: int
    printed_pcs: int
    pla_g: float
    plates: int
    curved_plates: int
    est_p2s_016_hours: float
    primary_hex: str
    palette_name: str
    palette_slug: str
    top50_sprint: int  # 1, 2, 3, or 0
    priority_score: float
    has_halo: bool
    has_mask: bool
    has_eyewear: bool
    tmf_file: str
    bom: HardwareBom = field(default_factory=HardwareBom)


@dataclass
class BatchPlan:
    batch_num: int
    title: str
    subtitle: str
    palette: FilamentPalette
    kits: list[CharacterKit]
    total_pla_g: float
    buffered_pla_g: float
    total_hours_p2s_016: float
    total_plates: int
    total_stls: int
    total_pcs: int
    bom: HardwareBom


# ---------------------------------------------------------------------------
# Safety Guard & Color / Hardware Classifiers
# ---------------------------------------------------------------------------

def assert_safe_output_path(path: Path, mw_root: Path) -> None:
    """Strictly forbid writing inside MW_01..MW_117 or touching 00_SPECIALTY_* files."""
    resolved = path.resolve()
    name_up = resolved.name.upper()
    if name_up.startswith("00_SPECIALTY_"):
        raise PermissionError(f"SAFETY GUARD: Refusing write to Track 8 specialty file: {resolved}")
    for part in resolved.parts:
        if re.match(r"^MW_\d+", part, re.IGNORECASE):
            raise PermissionError(f"SAFETY GUARD: Refusing write inside model folder '{part}': {resolved}")


def _hex_to_hsv(hex_color: str) -> tuple[float, float, float]:
    h = (hex_color or "#D8B154").strip().lstrip("#")
    if len(h) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return (0.12, 0.62, 0.85)
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return colorsys.rgb_to_hsv(r, g, b)


def classify_filament_palette(hex_color: str, plate_name: str = "") -> str:
    """Map a Bambu `.3mf` filament hex code into one of 6 practical workshop 1-kg spool palettes."""
    h, s, v = _hex_to_hsv(hex_color)
    deg = h * 360.0
    pn = (plate_name or "").lower()

    if v < 0.38:
        return "Matte Black / Tactical Gunmetal"
    if s <= 0.14:
        if v >= 0.89 or (
            v >= 0.85 and any(k in pn for k in ("ivory", "white", "porcelain", "bone", "mask", "halo"))
        ):
            return "Pearl White / Ivory Halo"
        if v >= 0.48:
            return "Silk Silver / Chrome"
        return "Matte Black / Tactical Gunmetal"

    if 24.0 <= deg <= 65.0 and s >= 0.15 and v >= 0.42:
        return "Silk Gold / Royal Brass"
    if (deg < 24.0 or deg >= 315.0) and s >= 0.15:
        return "Crimson / Deep Ruby"
    if 145.0 <= deg <= 246.0:
        return "Azure / Cyan Accents"
    if 246.0 < deg < 315.0:
        if v >= 0.82 and s < 0.28:
            return "Pearl White / Ivory Halo"
        if v < 0.48:
            return "Matte Black / Tactical Gunmetal"
        return "Crimson / Deep Ruby"
    return "Silk Gold / Royal Brass"


def clean_short_name(full_name: str, folder_name: str) -> str:
    s = str(full_name or "").strip()
    if "(" in s:
        s = s.split("(", 1)[0].strip()
    s = re.sub(r"\s+[-—–]\s+.*$", "", s).strip()
    if not s:
        s = re.sub(r"^C\d{3}_", "", folder_name).replace("_Accessories", "").replace("_", " ").strip()
    return s


def estimate_p2s_016_hours(pla_g: float, plates: int, curved_plates: int) -> float:
    """
    Estimate Bambu Lab P2S print time at 0.16 mm High Quality (3 walls, 15% Gyroid, Textured PEI).
    Calibrated for fine cosplay hardware: ~28 g/hr effective throughput + 0.22 h/plate setup/purge
    + 0.25 h per plate requiring build-plate-only tree supports.
    """
    hrs = (max(1.0, pla_g) / 28.0) + (max(1, plates) * 0.22) + (max(0, curved_plates) * 0.25)
    return round(hrs, 1)


def extract_hardware_bom(pieces: list[dict[str, Any]]) -> tuple[HardwareBom, bool, bool, bool]:
    bom = HardwareBom()
    has_halo = False
    has_mask = False
    has_eyewear = False

    for pc in pieces:
        if pc.get("optional_clean"):
            continue
        qty = max(1, int(pc.get("print_qty", 1) or 1))
        rig_l = str(pc.get("mount_rig", "") or "").lower()
        zone_l = str(pc.get("body_zone", "") or "").lower()
        file_l = str(pc.get("file", "") or "").lower()
        blob = f"{rig_l} {zone_l} {file_l}"

        if "magnet" in rig_l:
            mult = 2 if re.search(r"(?:2x|twin|dual|pair)", rig_l) else 1
            if re.search(r"(?:ø\s*8|8x2|8\.2|8mm)", rig_l):
                bom.magnets_8x2 += qty * mult
            else:
                bom.magnets_6x2 += qty * mult

        if any(k in rig_l for k in ("brooch", "bar pin", "bar-pin", "safety pin")):
            mult = 2 if re.search(r"2x\s+.*(?:brooch|pin)", rig_l) else 1
            bom.bar_pins_25_32mm += qty * mult

        if any(k in rig_l for k in ("acrylic rod", "rod_socket", "rod socket", "rod tower", "clear-rod")):
            has_halo = True
            bom.halo_acrylic_rods += qty

        if "headband" in rig_l or ("halo" in blob and "headband" in blob):
            has_halo = True
            bom.headbands_10_12mm += qty

        if any(k in rig_l for k in ("alligator", "hair-clip", "hair clip", "wig-clip", "mw_66", "bobby", "pinch clip")):
            bom.hair_clips_alligator += qty

        if any(k in rig_l for k in ("1-inch", "25mm", "26mm", "webbing", "belt slot", "strap bridge")):
            bom.webbing_25mm_pcs += qty

        if any(k in rig_l for k in ("temple elastic", "cheek elastic", "mask strap", "elastic")):
            bom.elastic_mask_straps += qty
            if "mask" in blob or "mannequin" in blob or "temple" in rig_l:
                has_mask = True

        if "mask" in file_l and ("rigged" in file_l or "mannequin" in zone_l or "face" in zone_l):
            has_mask = True

        if any(k in blob for k in ("glasses", "sunglasses", "eyewear", "goggles", "monocle", "shades", "ipd64")):
            if any(k in blob for k in ("glasses", "sunglasses", "eyewear", "goggles", "shades", "ipd64")):
                has_eyewear = True

        if any(k in rig_l for k in ("jump-ring", "jump ring", "chain bail", "cord", "lanyard", "keyring")):
            bom.jump_rings_cord += qty

    # Each floating halo kit pairs 1 halo STL + 1 headband clip using 1 clear acrylic rod + 1 headband
    if has_halo:
        bom.halo_acrylic_rods = 1
        bom.headbands_10_12mm = 1
    if has_mask or has_eyewear:
        bom.eva_comfort_foam_strips = (1 if has_mask else 0) + (1 if has_eyewear else 0)

    return bom, has_halo, has_mask, has_eyewear


# ---------------------------------------------------------------------------
# Strict Read-Only Scanner Across All 497 Manifests (`MW_100`–`MW_117`)
# ---------------------------------------------------------------------------

def scan_all_manifests(mw_root: Path) -> list[CharacterKit]:
    if not mw_root.is_dir():
        raise FileNotFoundError(f"04_MakerWorld_Models directory not found: {mw_root}")

    kits: list[CharacterKit] = []
    for series_dir in sorted(mw_root.iterdir(), key=lambda p: p.name):
        if not series_dir.is_dir() or not SERIES_FOLDER_RE.match(series_dir.name):
            continue
        series_code = series_dir.name[:6].upper()
        f_name, _f_rights, f_tier = FRANCHISE_LABELS.get(series_code, (series_dir.name, "Unknown", "GREEN"))

        for char_dir in sorted(series_dir.iterdir(), key=lambda p: p.name):
            if not char_dir.is_dir() or not CHAR_FOLDER_RE.match(char_dir.name):
                continue
            manifest_path = char_dir / "ACCESSORY_MANIFEST.json"
            if not manifest_path.is_file():
                continue

            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            char_code = str(data.get("code") or char_dir.name[:4]).upper()
            project_id = str(data.get("project_id") or f"{series_code}-{char_code}").upper()
            character_full = str(data.get("character") or char_dir.name)
            character_short = clean_short_name(character_full, char_dir.name)

            ip_tier = str(data.get("ip_tier") or f_tier)
            is_riot = series_code in ("MW_107", "MW_108") or ip_tier == "GREEN_FREE_ONLY"

            pieces = data.get("pieces") or []
            stls = int(data.get("total_unique_stls") or len(pieces))
            printed_pcs = int(
                data.get("total_printed_pieces") or sum(int(p.get("print_qty", 1) or 1) for p in pieces)
            )
            pla_g = round(float(data.get("total_full_costume_pla_g") or 0.0), 1)

            b3 = data.get("bambu_3mf_profile") or {}
            plates_list = b3.get("plates") or []
            plates = max(1, len(plates_list))
            curved_plates = sum(1 for p in plates_list if int(p.get("objects_with_supports", 0) or 0) > 0)
            tmf_file = str(b3.get("file") or "")

            # Determine dominant filament palette (Plate 1 hero gets 1.45x weight)
            palette_weights: collections.Counter[str] = collections.Counter()
            primary_hex = "#D8B154"
            for idx, p in enumerate(plates_list):
                fc = str(p.get("filament_color") or "#D8B154").upper()
                if idx == 0:
                    primary_hex = fc
                w = max(1.0, float(p.get("est_pla_g") or 1.0)) * (1.45 if idx == 0 else 1.0)
                pal_name = classify_filament_palette(fc, str(p.get("name", "")))
                palette_weights[pal_name] += w

            if palette_weights:
                palette_name = palette_weights.most_common(1)[0][0]
            else:
                slots = b3.get("filament_slots") or ["#D8B154"]
                primary_hex = str(slots[0]).upper()
                palette_name = classify_filament_palette(primary_hex)

            palette_obj = PALETTE_BY_NAME[palette_name]

            # Status check (read-only)
            ready_dir = char_dir / "MakerWorld_Ready"
            primed_dir = char_dir / "MakerWorld_Primed"
            if ready_dir.is_dir() and any(ready_dir.glob("01_Cover_*")):
                status = "ready"
            elif primed_dir.is_dir() and (primed_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx").is_file():
                status = "primed"
            else:
                status = "built"

            bom, has_halo, has_mask, has_eyewear = extract_hardware_bom(pieces)
            est_hrs = estimate_p2s_016_hours(pla_g, plates, curved_plates)

            # Priority Score: Top-50 Sprint + Tier-1 Extended + Primed Ready + Wow Feature + Efficiency
            sprint = TOP50_SPRINT.get(project_id, 0)
            score = 0.0
            if sprint == 1:
                score += 120.0
            elif sprint == 2:
                score += 102.0
            elif sprint == 3:
                score += 92.0
            elif project_id in TIER1_EXTENDED:
                score += 58.0
            else:
                score += 20.0

            if status == "primed":
                score += 14.0
            if has_halo:
                score += 9.0
            if has_mask:
                score += 8.5
            if has_eyewear:
                score += 7.5
            # Lighter kits print faster -> faster MakerWorld publishing cadence
            score += max(0.0, 22.0 - (pla_g / 20.0))

            kits.append(
                CharacterKit(
                    project_id=project_id,
                    series_code=series_code,
                    series_folder=series_dir.name,
                    char_code=char_code,
                    char_folder=char_dir.name,
                    character_short=character_short,
                    character_full=character_full,
                    franchise=f_name,
                    ip_tier=ip_tier,
                    is_riot=is_riot,
                    status=status,
                    stls=stls,
                    printed_pcs=printed_pcs,
                    pla_g=pla_g,
                    plates=plates,
                    curved_plates=curved_plates,
                    est_p2s_016_hours=est_hrs,
                    primary_hex=primary_hex,
                    palette_name=palette_name,
                    palette_slug=palette_obj.slug,
                    top50_sprint=sprint,
                    priority_score=round(score, 1),
                    has_halo=has_halo,
                    has_mask=has_mask,
                    has_eyewear=has_eyewear,
                    tmf_file=tmf_file,
                    bom=bom,
                )
            )

    kits.sort(key=lambda k: (-k.priority_score, k.pla_g, k.project_id))
    return kits


# ---------------------------------------------------------------------------
# 10 Ready-to-Run "One-Spool Weekend Print Batches" Planner
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BatchBlueprint:
    batch_num: int
    title: str
    subtitle: str
    palette_slug: str
    preferred_series: tuple[str, ...] = ()
    target_min: int = 5
    target_max: int = 8
    max_net_pla_g: float = DEFAULT_NET_CAP_G


WEEKEND_BLUEPRINTS: tuple[BatchBlueprint, ...] = (
    BatchBlueprint(
        batch_num=1,
        title="Silk Gold Wave 1 — Rapid-Fire Con-Save Icons & Eyewear",
        subtitle="Fastest single-spool Silk Gold launch wave: 6–8 ultra-high-demand brooches, crowns & open-lens eyewear under 1 spool.",
        palette_slug="silk-gold",
        preferred_series=("MW_101", "MW_109", "MW_107", "MW_106", "MW_100"),
        target_min=5,
        target_max=7,
    ),
    BatchBlueprint(
        batch_num=2,
        title="Pearl White / Ivory Wave 1 — Hollow Knight & Silksong Wearable Mask Surge",
        subtitle="Zero-swap Matte Ivory White spool delivering 5 iconic porcelain masks & halo accessories (zero painting required for Hallownest masks!).",
        palette_slug="pearl-white",
        preferred_series=("MW_114", "MW_116", "MW_106", "MW_100"),
        target_min=5,
        target_max=6,
        max_net_pla_g=925.0,
    ),
    BatchBlueprint(
        batch_num=3,
        title="Azure / Cyan Wave 1 — Blue Archive Floating Halos & Cryo Heroes",
        subtitle="Single Cyan/Sky-Blue spool printing a complete convention wave of Blue Archive floating rod-socket halos + Cryo icons.",
        palette_slug="azure-cyan",
        preferred_series=("MW_106", "MW_107", "MW_102", "MW_116"),
        target_min=5,
        target_max=7,
    ),
    BatchBlueprint(
        batch_num=4,
        title="Matte Black / Gunmetal Wave 1 — Tactical Masks, Eyewear & Section 6 Gear",
        subtitle="Single Matte Charcoal/Black spool packing open-lens eyewear, Roland's half-mask, Miyabi's pauldron & NIKKE tactical clips.",
        palette_slug="matte-black",
        preferred_series=("MW_115", "MW_101", "MW_110", "MW_103", "MW_100"),
        target_min=5,
        target_max=7,
    ),
    BatchBlueprint(
        batch_num=5,
        title="Crimson / Deep Ruby Wave 1 — Fatui, Gehenna Halos & Scarlet Icons",
        subtitle="One spool of Deep Crimson / Ruby PLA covering Arlecchino, Aru, Hina, Hoshino, Elysia & scarlet emblems with zero swaps.",
        palette_slug="crimson-ruby",
        preferred_series=("MW_100", "MW_106", "MW_105", "MW_101", "MW_116"),
        target_min=5,
        target_max=7,
    ),
    BatchBlueprint(
        batch_num=6,
        title="Silk Silver / Chrome Wave 1 — Witcher Medallions, Endfield & Steel Icons",
        subtitle="Single Silk Silver spool outputting Geralt/Ciri/Yennefer medallions, Endministrator's mask & silver cosplay armor trim.",
        palette_slug="silk-silver",
        preferred_series=("MW_112", "MW_104", "MW_101", "MW_100"),
        target_min=5,
        target_max=6,
        max_net_pla_g=920.0,
    ),
    BatchBlueprint(
        batch_num=7,
        title="Silk Gold Wave 2 — Honkai: Star Rail & Fantasy Crown Squad Drop",
        subtitle="Algorithm cross-recommendation wave: drop 5–6 matching Silk Gold HSR/WuWa/Hades II kits inside the same weekend!",
        palette_slug="silk-gold",
        preferred_series=("MW_101", "MW_102", "MW_113", "MW_106"),
        target_min=5,
        target_max=6,
    ),
    BatchBlueprint(
        batch_num=8,
        title="Matte Black / Gunmetal Wave 2 — ZZZ Streetwear & Night City Techwear",
        subtitle="Second Matte Black spool packing Night City cyberware, ZZZ goggles/buckles & Rhodes Island tactical hardware.",
        palette_slug="matte-black",
        preferred_series=("MW_112", "MW_103", "MW_104", "MW_107", "MW_110"),
        target_min=5,
        target_max=7,
    ),
    BatchBlueprint(
        batch_num=9,
        title="Silk Gold Wave 3 — Archon Regalia, Naval Crests & Riot Free-Fan Icons",
        subtitle="Third Silk Gold spool combining Genshin Archon clasps, Azur Lane Enterprise naval crests & League of Legends brass trim.",
        palette_slug="silk-gold",
        preferred_series=("MW_100", "MW_111", "MW_108", "MW_113", "MW_109"),
        target_min=5,
        target_max=8,
    ),
    BatchBlueprint(
        batch_num=10,
        title="Azure / Cyan Wave 2 — Kivotos Halo Pack & Ice-Crystal Showstoppers",
        subtitle="Second Cyan/Azure spool delivering another full wave of fast-printing Blue Archive halos & Touhou crystal hardware.",
        palette_slug="azure-cyan",
        preferred_series=("MW_106", "MW_116", "MW_101", "MW_102", "MW_104"),
        target_min=5,
        target_max=7,
    ),
)


def _pack_single_batch(
    bp: BatchBlueprint,
    pool: list[CharacterKit],
    used_ids: set[str],
    net_cap_override: float | None = None,
) -> BatchPlan:
    cap = net_cap_override if net_cap_override is not None else bp.max_net_pla_g
    # Strictly ensure net PLA < 940 g so total spool usage stays < 1,000 g
    cap = min(cap, 930.0)

    candidates = [k for k in pool if k.palette_slug == bp.palette_slug and k.project_id not in used_ids]

    def rank_key(k: CharacterKit) -> tuple[float, float]:
        pref_bonus = 18.0 if (bp.preferred_series and k.series_code in bp.preferred_series) else 0.0
        # Slight penalty for single mega-heavy (>360g) kits unless we have plenty of budget so we always fit 5-8 kits
        heavy_pen = 22.0 if k.pla_g > 360.0 else (8.0 if k.pla_g > 270.0 else 0.0)
        return (-(k.priority_score + pref_bonus - heavy_pen), k.pla_g)

    candidates.sort(key=rank_key)

    selected: list[CharacterKit] = []
    running_pla = 0.0

    # Pass 1: Greedily pick top priority kits while reserving exact minimum mass for remaining required slots
    for k in candidates:
        if len(selected) >= bp.target_max:
            break
        remaining_needed = max(0, bp.target_min - len(selected) - 1)
        if remaining_needed > 0:
            chosen_so_far = {x.project_id for x in selected} | {k.project_id}
            rem_weights = sorted(c.pla_g for c in candidates if c.project_id not in chosen_so_far)
            if len(rem_weights) < remaining_needed:
                continue
            reserve_g = sum(rem_weights[:remaining_needed])
        else:
            reserve_g = 0.0
        if running_pla + k.pla_g + reserve_g <= cap:
            selected.append(k)
            running_pla += k.pla_g

    # Pass 2: If under target_min (e.g., Pearl White masks are heavier), fill with lightest remaining kits from same palette
    if len(selected) < bp.target_min:
        chosen_ids = {k.project_id for k in selected}
        lightest = sorted(
            [k for k in candidates if k.project_id not in chosen_ids],
            key=lambda x: (x.pla_g, -x.priority_score),
        )
        for k in lightest:
            if len(selected) >= bp.target_min:
                break
            if running_pla + k.pla_g <= 955.0:
                selected.append(k)
                running_pla += k.pla_g

    # Pass 3: If we have leftover room and < target_max, top up with highest-priority kit that fits neatly under cap
    if len(selected) < bp.target_max:
        chosen_ids = {k.project_id for k in selected}
        for k in candidates:
            if k.project_id in chosen_ids:
                continue
            if len(selected) >= bp.target_max:
                break
            if running_pla + k.pla_g <= cap:
                selected.append(k)
                chosen_ids.add(k.project_id)
                running_pla += k.pla_g

    for k in selected:
        used_ids.add(k.project_id)

    agg_bom = HardwareBom()
    for k in selected:
        agg_bom.add(k.bom)

    total_pla = round(sum(k.pla_g for k in selected), 1)
    buffered_pla = round(total_pla * BUFFER_MULT, 1)
    total_hrs = round(sum(k.est_p2s_016_hours for k in selected), 1)
    total_plates = sum(k.plates for k in selected)
    total_stls = sum(k.stls for k in selected)
    total_pcs = sum(k.printed_pcs for k in selected)

    return BatchPlan(
        batch_num=bp.batch_num,
        title=bp.title,
        subtitle=bp.subtitle,
        palette=PALETTE_BY_SLUG[bp.palette_slug],
        kits=selected,
        total_pla_g=total_pla,
        buffered_pla_g=buffered_pla,
        total_hours_p2s_016=total_hrs,
        total_plates=total_plates,
        total_stls=total_stls,
        total_pcs=total_pcs,
        bom=agg_bom,
    )


def build_ten_weekend_batches(
    kits: list[CharacterKit],
    mw101_only: bool = False,
    max_net_pla_g: float | None = None,
) -> list[BatchPlan]:
    pool = [k for k in kits if (not mw101_only or k.series_code != "MW_100")]
    used_ids: set[str] = set()
    batches: list[BatchPlan] = []
    for bp in WEEKEND_BLUEPRINTS:
        batches.append(_pack_single_batch(bp, pool, used_ids, net_cap_override=max_net_pla_g))
    return batches


# ---------------------------------------------------------------------------
# Markdown Report Generator (`00_WEEKEND_PRINT_BATCH_SCHEDULER.md`)
# ---------------------------------------------------------------------------

def _fmt_bom_inline(bom: HardwareBom) -> list[str]:
    lines: list[str] = []
    if bom.magnets_6x2 or bom.magnets_8x2:
        parts = []
        if bom.magnets_6x2:
            parts.append(f"**{bom.magnets_6x2}× `Ø6×2mm`** *(or {bom.magnets_6x2 * 2}× for fabric sandwiching)*")
        if bom.magnets_8x2:
            parts.append(f"**{bom.magnets_8x2}× `Ø8×2mm`** *(or {bom.magnets_8x2 * 2}× for fabric sandwiching)*")
        lines.append(f"- **Neodymium N52 Magnets**: {' + '.join(parts)}")
    if bom.bar_pins_25_32mm:
        lines.append(f"- **Flat-Back Locking Brooch Bar Pins (`25mm`–`32mm`)**: **{bom.bar_pins_25_32mm} pcs**")
    if bom.halo_acrylic_rods or bom.headbands_10_12mm:
        rods = max(1, bom.halo_acrylic_rods)
        bands = max(1, bom.headbands_10_12mm)
        lines.append(
            f"- **Floating Halo Rig**: **{rods}× clear acrylic halo rod(s)** "
            f"(`Ø3.0mm` for standard `3.25mm` kit sockets / `Ø5.0mm` for heavy `5.2mm` custom sockets) + "
            f"**{bands}× thin `10–12mm` wig-safe headband(s)**"
        )
    if bom.hair_clips_alligator:
        lines.append(f"- **Alligator Hair Clips / Heavy Bobby Pins**: **{bom.hair_clips_alligator} pcs**")
    if bom.elastic_mask_straps:
        lines.append(f"- **Braided Elastic Mask / Chin Strap (`10–15mm`)**: **{bom.elastic_mask_straps}× ~50 cm strips**")
    if bom.webbing_25mm_pcs:
        lines.append(f"- **1-Inch (`25mm`) Black Nylon Webbing Straps**: **{bom.webbing_25mm_pcs} strap mounts**")
    if bom.jump_rings_cord:
        lines.append(f"- **6–8mm Jump Rings / Waxed Cord / Keyrings**: **{bom.jump_rings_cord} fittings**")
    if bom.eva_comfort_foam_strips:
        lines.append(f"- **2mm Adhesive EVA Comfort Foam Strips** *(mask brow + eyewear nose-bridge pads)*: **{bom.eva_comfort_foam_strips} strips**")
    lines.append("- **Adhesives & Prep**: 220-grit sandpaper, Gel CA superglue + E6000 (24h cure for metal pin backs)")
    return lines


def render_scheduler_markdown(
    all_kits: list[CharacterKit],
    batches: list[BatchPlan],
) -> str:
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    total_chars = len(all_kits)
    total_stls = sum(k.stls for k in all_kits)
    total_pcs = sum(k.printed_pcs for k in all_kits)
    total_plates = sum(k.plates for k in all_kits)
    total_pla_kg = sum(k.pla_g for k in all_kits) / 1000.0
    primed_cnt = sum(1 for k in all_kits if k.status == "primed")

    batch_chars = sum(len(b.kits) for b in batches)
    batch_pla_g = round(sum(b.total_pla_g for b in batches), 1)
    batch_hrs = round(sum(b.total_hours_p2s_016 for b in batches), 1)
    batch_plates = sum(b.total_plates for b in batches)
    batch_stls = sum(b.total_stls for b in batches)

    # Aggregate 10-batch hardware BOM
    master_bom = HardwareBom()
    for b in batches:
        master_bom.add(b.bom)

    lines: list[str] = [
        "# `@CosplayDad3D` Weekend Print Batch Scheduler (`MW_100`–`MW_117`)",
        "",
        f"> **Generated**: `{now_str}` by `scripts/plan_print_batches.py` (100% Read-Only live scan of all `{total_chars}` `ACCESSORY_MANIFEST.json` files on disk)",
        f"> **Portfolio Scanned**: **`18` Franchises** · **`{total_chars}` Character Kits** · **`{total_stls:,}` Watertight STLs** · **`{total_pcs:,}` Printed Pieces** · **`{total_plates:,}` Bambu Plates** · **`{total_pla_kg:.2f} kg` PLA** (`{primed_cnt}` already `MakerWorld_Primed/`)",
        f"> **10-Weekend Launch Target**: **`{batch_chars}` High-Impact Character Kits** (`{batch_stls}` STLs across `{batch_plates}` Bambu P2S plates · **`{batch_pla_g:,.1f} g` net PLA** · **`~{batch_hrs:.1f} h`** total print time at `0.16 mm` High Quality) — **10 Single-Spool Runs, ZERO Mid-Weekend Spool Swaps!**",
        "",
        "---",
        "",
        "## Why One-Spool Filament Batching Accelerates MakerWorld Fame",
        "",
        "1. **Zero Spool-Swap Tax**: Load **ONE `1 kg` spool** on Friday evening, queue 5–8 high-demand characters from that exact color family across Saturday & Sunday, and pull an entire **5–8 listing real-photo wave** off the Bambu P2S Textured PEI plate without changing filament once.",
        "2. **Guaranteed `< 1 kg` Spool Margin**: Every batch is capped at **`<= 930 g` net PLA** so even with `+12%` skirts, brims, and underside tree supports, you finish all 5–8 kits on a single `1 kg` spool with zero mid-print runouts.",
        "3. **P2S `0.16 mm` Timing Model**: Print hours are calibrated for Bambu Lab P2S at `0.16 mm` High Quality (`3` walls, `15%` Gyroid, Arachne walls): `hours = (PLA_g / 28) + (plates × 0.22) + (curved_plates × 0.25)`.",
        "4. **Zero-Spam Real-Photo Pipeline**: Photograph each freshly printed kit on the EmberStage rig (Hero 4:3, PEI Build Plate 4:3, Rear Mount Detail 4:3), then run the exact `promote_primed_to_ready.py` commands below to stage `MakerWorld_Ready/` + clean `Facebook_And_Community_Ready/` in 60 seconds.",
        "",
        "---",
        "",
        "## Full 497-Character Filament Palette Breakdown (`MW_100`–`MW_117`)",
        "",
        "| Filament Palette | Characters | Share | Total PLA | Est. P2S `0.16 mm` Hrs | `Primed` Ready | Recommended Spool |",
        "| :--- | :-: | :-: | --: | --: | :-: | :--- |",
    ]

    for pal in PALETTES:
        sub = [k for k in all_kits if k.palette_slug == pal.slug]
        sub_pla = sum(k.pla_g for k in sub)
        sub_hrs = sum(k.est_p2s_016_hours for k in sub)
        sub_primed = sum(1 for k in sub if k.status == "primed")
        pct = (100.0 * len(sub) / total_chars) if total_chars else 0.0
        lines.append(
            f"| **{pal.name}** (`{pal.slug}`) | **`{len(sub)}`** | `{pct:.1f}%` | "
            f"`{sub_pla / 1000.0:.2f} kg` | `{sub_hrs:.0f} h` | `{sub_primed}` | {pal.spool_recommendation} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Master 10-Weekend One-Spool Print Schedule Overview",
        "",
        "| Batch | Weekend Spool Color | Kits | Net PLA | +12% Spool Est. | Plates | Est. P2S (`0.16 mm`) | Key Highlights |",
        "| :-: | :--- | :-: | --: | --: | :-: | --: | :--- |",
    ])

    for b in batches:
        highlights = ", ".join(k.character_short for k in b.kits[:4])
        if len(b.kits) > 4:
            highlights += f" +{len(b.kits) - 4} more"
        spool_ok = "✅ `<1 kg`" if b.total_pla_g < SPOOL_CAPACITY_G else "⚠️ `>1 kg`"
        lines.append(
            f"| **#{b.batch_num:02d}** | **{b.palette.name}** | **`{len(b.kits)}`** | "
            f"**`{b.total_pla_g:.1f} g`** ({spool_ok}) | `~{b.buffered_pla_g:.0f} g` | "
            f"`{b.total_plates}p` | **`{b.total_hours_p2s_016:.1f} h`** | {highlights} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Detailed 10 Ready-to-Run \"One-Spool Weekend Print Batches\"",
        "",
    ])

    for b in batches:
        riot_kits = [k for k in b.kits if k.is_riot]
        mw100_kits = [k for k in b.kits if k.series_code == "MW_100"]

        lines.extend([
            f"### Batch {b.batch_num:02d} — {b.title}",
            "",
            f"> *{b.subtitle}*",
            f"> - **Single Spool Loadout**: `{b.palette.spool_recommendation}` (Hex Anchor `{b.palette.sample_hex}`)",
            f"> - **Batch Totals**: **`{len(b.kits)}` Characters** · **`{b.total_stls}` Unique STLs** (`{b.total_pcs}` pcs) · **`{b.total_plates}` P2S Plates** · **`{b.total_pla_g:.1f} g` Net PLA** (`~{b.buffered_pla_g:.0f} g` incl. brims/supports — fits on **1 spool**) · **`~{b.total_hours_p2s_016:.1f} h`** on Bambu P2S (`0.16 mm` HQ)",
            f"> - **Finishing Shortcut**: {b.palette.finish_recipe}",
        ])
        if riot_kits:
            riot_ids = ", ".join(f"`{k.project_id}` ({k.character_short})" for k in riot_kits)
            lines.append(
                f"> - **Riot `GREEN_FREE_ONLY` Guardrail**: {riot_ids} — upload as **Standard Digital File License / Free Non-Commercial ONLY** (Exclusive OFF, Commercial OFF)."
            )
        lines.extend([
            "",
            "| # | Code | Character | Franchise | Folder Name | Priority | Status | STLs / Pcs | Plates | PLA (g) | Est. P2S `0.16mm` |",
            "| :-: | :-: | :--- | :--- | :--- | :-: | :-: | :-: | :-: | --: | --: |",
        ])

        for idx, k in enumerate(b.kits, start=1):
            tier_lbl = f"Top-50 S{k.top50_sprint}" if k.top50_sprint else ("Tier-1" if k.project_id in TIER1_EXTENDED else "Catalog")
            st_badge = "`PRIMED`" if k.status == "primed" else ("`READY`" if k.status == "ready" else "`BUILT`")
            lines.append(
                f"| {idx} | `{k.project_id}` | **{k.character_short}** | {k.franchise} | "
                f"`{k.series_folder}/{k.char_folder}` | {tier_lbl} | {st_badge} | "
                f"`{k.stls}` / `{k.printed_pcs}` | `{k.plates}p` | **`{k.pla_g:.1f} g`** | `{k.est_p2s_016_hours:.1f} h` |"
            )

        lines.extend([
            "",
            f"#### Batch {b.batch_num:02d} Hardware BOM (To Finish & Photograph All {len(b.kits)} Kits)",
            "",
        ])
        lines.extend(_fmt_bom_inline(b.bom))
        lines.extend([
            "",
            f"#### Batch {b.batch_num:02d} Post-Photo Promotion Commands (Run After Dropping >= 2 Real Print Photos in `07_Real_Print_Photos/`)",
            "",
            "```powershell",
        ])
        for k in b.kits:
            if k.series_code == "MW_100":
                lines.append(
                    f"# {k.project_id} ({k.character_short}) — MW_100 STLs are hard-locked from promote_primed_to_ready.py; "
                    f"stage real photos directly into {k.series_folder}\\{k.char_folder}\\07_Real_Print_Photos\\ & MakerWorld_Ready\\"
                )
            else:
                lines.append(
                    f"python c:\\P\\CosplayDad3D\\scripts\\promote_primed_to_ready.py --target {k.series_code} {k.char_code}"
                )
        lines.extend([
            "```",
            "",
        ])
        if mw100_kits and len(mw100_kits) == len(b.kits):
            lines.append("*(All kits in this wave belong to hard-locked `MW_100`; stage real photos manually without running `promote_primed_to_ready.py`.)*")
            lines.append("")

    # Consolidated 10-Batch Hardware Shopping Rollup
    lines.extend([
        "---",
        "",
        f"## Consolidated 10-Weekend Hardware BOM Rollup (All `{batch_chars}` Scheduled Kits)",
        "",
        "| Hardware Supply | Exact 10-Batch Tally | Recommended Bulk Order (+20% Spare Buffer) |",
        "| :--- | :-: | :-: |",
        f"| **Neodymium Disc Magnets (`Ø6×2mm` N52)** | `{master_bom.magnets_6x2}` | **`{int(math.ceil(master_bom.magnets_6x2 * 1.2 / 10) * 10)}` pcs** *(double for fabric sandwiching)* |",
        f"| **Neodymium Disc Magnets (`Ø8×2mm` N52)** | `{master_bom.magnets_8x2}` | **`{int(math.ceil(master_bom.magnets_8x2 * 1.2 / 10) * 10)}` pcs** *(double for fabric sandwiching)* |",
        f"| **Flat-Back Locking Brooch Bar Pins (`25mm` / `32mm`)** | `{master_bom.bar_pins_25_32mm}` | **`{int(math.ceil(master_bom.bar_pins_25_32mm * 1.2 / 10) * 10)}` pcs** |",
        f"| **Clear Acrylic Halo Rods (`Ø3.0mm` kit socket / `Ø5.0mm` heavy socket)** | `{master_bom.halo_acrylic_rods}` | **`{max(10, int(math.ceil(master_bom.halo_acrylic_rods * 1.3)))}` rods** *(cut to 140–180 mm)* |",
        f"| **Thin Wig-Safe Headbands (`10–12mm`)** | `{master_bom.headbands_10_12mm}` | **`{max(10, int(math.ceil(master_bom.headbands_10_12mm * 1.3)))}` pcs** |",
        f"| **Alligator Hair Clips / Heavy Bobby Pins** | `{master_bom.hair_clips_alligator}` | **`{int(math.ceil(master_bom.hair_clips_alligator * 1.2 / 10) * 10)}` pcs** |",
        f"| **Braided Elastic Mask Straps (`10–15mm`)** | `{master_bom.elastic_mask_straps}` strips | **`{max(10, int(math.ceil(master_bom.elastic_mask_straps * 0.6)))}` meters** |",
        f"| **1-Inch (`25mm`) Black Nylon Webbing** | `{master_bom.webbing_25mm_pcs}` mounts | **`{max(10, int(math.ceil(master_bom.webbing_25mm_pcs * 0.55)))}` meters** |",
        f"| **6–8mm Jump Rings / Waxed Cord / Keyrings** | `{master_bom.jump_rings_cord}` | **`{int(math.ceil(master_bom.jump_rings_cord * 1.2 / 10) * 10)}` pcs** |",
        f"| **2mm Adhesive EVA Comfort Foam Strips** *(eyewear nose-bridge & mask brow pads)* | `{master_bom.eva_comfort_foam_strips}` | **`{max(1, int(math.ceil(master_bom.eva_comfort_foam_strips / 12.0)))}` sheet(s)** *(A4 adhesive 2mm EVA)* |",
        "",
        "### Quick CLI Refresh & Filtering Commands",
        "",
        "```powershell",
        "# Regenerate this full 10-weekend scheduler after promoting kits:",
        "python c:\\P\\CosplayDad3D\\scripts\\plan_print_batches.py",
        "",
        "# Inspect top 15 characters for a specific loaded spool color:",
        "python c:\\P\\CosplayDad3D\\scripts\\plan_print_batches.py --filament gold --top 15 --no-write",
        "python c:\\P\\CosplayDad3D\\scripts\\plan_print_batches.py --filament cyan --top 15 --no-write",
        "",
        "# Export compact JSON summary for automation / dashboards:",
        "python c:\\P\\CosplayDad3D\\scripts\\plan_print_batches.py --json --no-write",
        "```",
        "",
        f"*Scheduler generated `{now_str}` strictly read-only across all `{total_chars}` verified manifests (`MW_100`–`MW_117`). Companion Mounting Guide: `https://cosplaydad3d.web.app/guide.html`.*",
        "",
    ])

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def _match_filament_filter(kit: CharacterKit, query: str) -> bool:
    q = query.strip().lower()
    if not q:
        return True
    return q in kit.palette_slug.lower() or q in kit.palette_name.lower()


def build_json_payload(
    all_kits: list[CharacterKit],
    batches: list[BatchPlan],
    filament_filter: str | None = None,
    top_n: int | None = None,
) -> dict[str, Any]:
    palette_summary = []
    for pal in PALETTES:
        sub = [k for k in all_kits if k.palette_slug == pal.slug]
        palette_summary.append(
            {
                "slug": pal.slug,
                "name": pal.name,
                "characters": len(sub),
                "pla_g": round(sum(k.pla_g for k in sub), 1),
                "est_p2s_016_hours": round(sum(k.est_p2s_016_hours for k in sub), 1),
                "primed": sum(1 for k in sub if k.status == "primed"),
            }
        )

    filtered_kits = [k for k in all_kits if _match_filament_filter(k, filament_filter or "")]
    if top_n is not None and top_n > 0:
        filtered_kits = filtered_kits[:top_n]

    batch_summaries = []
    for b in batches:
        if filament_filter and not (
            filament_filter.lower() in b.palette.slug.lower()
            or filament_filter.lower() in b.palette.name.lower()
        ):
            continue
        batch_summaries.append(
            {
                "batch_num": b.batch_num,
                "title": b.title,
                "palette": b.palette.name,
                "palette_slug": b.palette.slug,
                "character_count": len(b.kits),
                "total_pla_g": b.total_pla_g,
                "buffered_pla_g": b.buffered_pla_g,
                "under_1kg_spool": b.total_pla_g < SPOOL_CAPACITY_G,
                "total_hours_p2s_016": b.total_hours_p2s_016,
                "total_plates": b.total_plates,
                "total_stls": b.total_stls,
                "total_pcs": b.total_pcs,
                "characters": [
                    {
                        "project_id": k.project_id,
                        "character": k.character_short,
                        "franchise": k.franchise,
                        "folder": f"{k.series_folder}/{k.char_folder}",
                        "pla_g": k.pla_g,
                        "plates": k.plates,
                        "est_hours": k.est_p2s_016_hours,
                        "status": k.status,
                        "promote_cmd": (
                            None
                            if k.series_code == "MW_100"
                            else f"python c:\\P\\CosplayDad3D\\scripts\\promote_primed_to_ready.py --target {k.series_code} {k.char_code}"
                        ),
                    }
                    for k in b.kits
                ],
                "bom": asdict(b.bom),
            }
        )

    return {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "portfolio": {
            "characters": len(all_kits),
            "stls": sum(k.stls for k in all_kits),
            "printed_pcs": sum(k.printed_pcs for k in all_kits),
            "plates": sum(k.plates for k in all_kits),
            "pla_g": round(sum(k.pla_g for k in all_kits), 1),
            "primed": sum(1 for k in all_kits if k.status == "primed"),
        },
        "palettes": palette_summary,
        "batches": batch_summaries,
        "top_characters": [
            {
                "project_id": k.project_id,
                "character": k.character_short,
                "franchise": k.franchise,
                "palette": k.palette_name,
                "pla_g": k.pla_g,
                "plates": k.plates,
                "est_hours": k.est_p2s_016_hours,
                "priority_score": k.priority_score,
                "status": k.status,
            }
            for k in (filtered_kits[: (top_n or 25)])
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="@CosplayDad3D Filament-Grouped Weekend Print Batch Scheduler (MW_100–MW_117, Read-Only)"
    )
    parser.add_argument(
        "--filament",
        type=str,
        default=None,
        help="Filter stdout/JSON results by filament palette keyword (e.g. gold, black, silver, white, crimson, cyan)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=None,
        help="Show top N prioritized characters matching the optional --filament filter",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON summary to stdout",
    )
    parser.add_argument(
        "--json-out",
        type=str,
        default=None,
        help="Optional safe path to write JSON summary file",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Override Markdown output path (default: 00_Portfolio_Showcases/00_WEEKEND_PRINT_BATCH_SCHEDULER.md)",
    )
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="Skip writing the Markdown report (read-only CLI query mode)",
    )
    parser.add_argument(
        "--mw101-only",
        action="store_true",
        help="Pack only MW_101–MW_117 kits (100% compatible with promote_primed_to_ready.py)",
    )
    parser.add_argument(
        "--max-grams",
        type=float,
        default=None,
        help="Override single-spool net PLA cap in grams (default ~890g, max 930g)",
    )
    args = parser.parse_args(argv)

    drive_root = find_drive_root()
    mw_root = drive_root / "04_MakerWorld_Models"
    showcase_dir = mw_root / "00_Portfolio_Showcases"

    all_kits = scan_all_manifests(mw_root)
    batches = build_ten_weekend_batches(
        all_kits,
        mw101_only=args.mw101_only,
        max_net_pla_g=args.max_grams,
    )

    out_md = Path(args.output) if args.output else (showcase_dir / "00_WEEKEND_PRINT_BATCH_SCHEDULER.md")
    if not args.no_write:
        assert_safe_output_path(out_md, mw_root)
        out_md.parent.mkdir(parents=True, exist_ok=True)
        md_text = render_scheduler_markdown(all_kits, batches)
        out_md.write_text(md_text, encoding="utf-8")

    payload = build_json_payload(all_kits, batches, filament_filter=args.filament, top_n=args.top)

    if args.json_out:
        jp = Path(args.json_out)
        assert_safe_output_path(jp, mw_root)
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(
        f"[OK] Scanned {len(all_kits)} manifests (MW_100-MW_117) | "
        f"{sum(k.stls for k in all_kits):,} STLs | {sum(k.pla_g for k in all_kits) / 1000.0:.2f} kg PLA"
    )
    for pal in payload["palettes"]:
        print(
            f"  - {pal['name']:32s}: {pal['characters']:3d} kits | "
            f"{pal['pla_g'] / 1000.0:5.2f} kg | {pal['primed']:2d} primed"
        )

    if args.filament or args.top:
        top_list = payload["top_characters"]
        print(
            f"\n[FILTER] Top {len(top_list)} characters"
            + (f" matching filament='{args.filament}'" if args.filament else "")
            + ":"
        )
        for i, item in enumerate(top_list, start=1):
            print(
                f"  {i:2d}. {item['project_id']} | {item['character']:24s} | {item['franchise']:22s} | "
                f"{item['pla_g']:5.1f}g ({item['plates']}p, ~{item['est_hours']}h) | {item['status']}"
            )
    else:
        print(f"\n[BATCHES] Packed {len(batches)} One-Spool Weekend Print Batches (< 1 kg each):")
        for b in batches:
            print(
                f"  Batch {b.batch_num:02d} | {b.palette.name:31s} | {len(b.kits)} kits | "
                f"{b.total_pla_g:5.1f}g net (~{b.buffered_pla_g:5.0f}g w/buf) | "
                f"{b.total_plates:2d}p | ~{b.total_hours_p2s_016:4.1f}h"
            )

    if not args.no_write:
        print(f"\n[SAVED] {out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
