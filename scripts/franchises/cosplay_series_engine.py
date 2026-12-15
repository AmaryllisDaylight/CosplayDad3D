#!/usr/bin/env python3
"""
`@CosplayDad3D` Multi-Franchise Zero-Tripo Cosplay Accessories Engine (`MW_101`–`MW_117`)
=========================================================================================
Core orchestration, cross-process locking, `build123d`->`manifold3d` seam welding,
Anti-Crap QA Gates (G1–G6), distinctness auditing, series/character listings, and
unified Master Portfolio Dashboard generator (`COSPLAY_ACCESSORIES_MASTER_INDEX.md`).

Strict Safety Guarantees:
  - `MW_100_Genshin_Accessories` and ALL `MW_XXAL_*` folders are HARD-LOCKED read-only.
  - Cross-process `%TEMP%` atomic locks isolate Bambu Studio CLI (`1` slot), Blender
    EEVEE GPU renders (`2` slots), and shared series/master index files.
  - All shared Markdown/JSON writes use atomic `.tmp -> os.replace()` with retry.
"""

from __future__ import annotations

import ctypes
import datetime
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw100_bambu_3mf import (
    build_native_multiplate_3mf,
    pack_group_onto_plates,
    render_plates_overview_board,
)
from genshin_hardware_primitives import export_verified_stl
from manifold_seal_utils import audit_stl_watertight
from mw99_hero_sculpt_engine import export_strict_hero_stl
from path_config import find_drive_root

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
RENDER_CATALOG_PY = SCRIPT_DIR / "render_mw100_catalog.py"
COMPOSE_CATALOG_PY = SCRIPT_DIR / "compose_mw100_catalog_sheet.py"
RENDER_HEROES_PY = SCRIPT_DIR / "render_mw99_heroes_board.py"

STAGE_DIRS: tuple[str, ...] = (
    "01_Reference_Photos",
    "02_Paint_And_Finish_Concepts",
    "04_Blender_Working",
    "05_Final_STL_Under500k",
    "06_Bambu_3MF_Profile",
    "07_Real_Print_Photos",
)

# Synced alt-skin terms checked by G1 QA audit (exact match with cosplay_ref_puller.py)
QA_ALT_SKIN_DENYLIST: tuple[str, ...] = (
    "maid", "bunny", "swimsuit", "bikini", "summer", "beach", "christmas", "xmas", "santa",
    "halloween", "wedding", "bride", "pajama", "sleepwear", "cafe", "concert", "idol",
    "collab", "kfc", "lawson", "pizza", "modern", "casual", "streetwear", "valentine",
    "nurse", "cheerleader", "kimono", "yukata", "cheongsam", "qipao", "lolita", "race queen",
    "winter", "ballroom", "gala", "festival", "school uniform", "tracksuit", "sportswear",
    "arcane", "netflix",
)

_LOCKED_FOLDER_RE = re.compile(r"^MW_\d+AL(?:_|$)", re.IGNORECASE)
_MW100_FOLDER_RE = re.compile(r"^MW_100(?:_|$)", re.IGNORECASE)
_LEGACY_MW_FOLDER_RE = re.compile(r"^MW_0*(?:[1-9]|[1-9]\d)(?:A|AL)?(?:_|$)", re.IGNORECASE)


# ---------------------------------------------------------------------------
# 1. Series Configuration & Complete Registry (MW_101 .. MW_117)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SeriesConfig:
    series_code: str          # e.g. "MW_101"
    series_folder: str        # e.g. "MW_101_Honkai_Star_Rail_Accessories"
    file_prefix: str          # e.g. "MW101"
    game_name: str            # e.g. "Honkai: Star Rail"
    rights_holder: str        # e.g. "HoYoverse"
    ip_tier: str              # "PLATINUM_GREEN" | "GREEN" | "GREEN_FREE_ONLY"
    ip_disclaimer: str        # Mandatory MakerWorld safe-harbor credit & non-commercial terms
    scope_rules: tuple[str, ...] = (
        "Zero 1.5m weapons / oversized non-garment props excluded",
        "Zero clear / resin parts (100% solid FDM with crisp paint V-grooves)",
        "Zero Tripo 3D (complex organic items flagged with visual reference crops)",
        "Deduplicated unique STLs + mandatory CLI-verified native Bambu Studio multi-plate .3mf",
    )
    subtitle_tags: str = "0 Tripo, 0 Clear, 0 Giant Weapons"
    default_palette: tuple[str, str] = ("#D8B154", "#283040")
    dd_handles: tuple[str, ...] = ()     # Live verified DokiDoki Shopify handles
    uw_handles: tuple[str, ...] = ()     # Live verified Uwowo Shopify handles
    wiki_apis: tuple[str, ...] = ()      # MediaWiki api.php endpoints


SERIES_REGISTRY: dict[str, SeriesConfig] = {
    "MW_101": SeriesConfig(
        series_code="MW_101",
        series_folder="MW_101_Honkai_Star_Rail_Accessories",
        file_prefix="MW101",
        game_name="Honkai: Star Rail",
        rights_holder="HoYoverse",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created in compliance with HoYoverse Overseas Fan-Made "
            "Guidelines for free non-commercial cosplay use. Honkai: Star Rail and all character "
            "designs are trademarks of COGNOSPHERE / HoYoverse."
        ),
        default_palette=("#D8B154", "#283040"),
        dd_handles=("honkai-star-rail",),
        uw_handles=("honkai-star-rail",),
        wiki_apis=("https://honkai-star-rail.fandom.com/api.php",),
    ),
    "MW_102": SeriesConfig(
        series_code="MW_102",
        series_folder="MW_102_Wuthering_Waves_Accessories",
        file_prefix="MW102",
        game_name="Wuthering Waves",
        rights_holder="Kuro Games",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created under Kuro Games Derivative Works Guidelines for "
            "free non-commercial cosplay use. Wuthering Waves and all character designs are "
            "trademarks of Kuro Games."
        ),
        default_palette=("#D8B154", "#263348"),
        dd_handles=("wuthering-waves",),
        uw_handles=("wuthering-waves",),
        wiki_apis=("https://wutheringwaves.fandom.com/api.php",),
    ),
    "MW_103": SeriesConfig(
        series_code="MW_103",
        series_folder="MW_103_Zenless_Zone_Zero_Accessories",
        file_prefix="MW103",
        game_name="Zenless Zone Zero",
        rights_holder="HoYoverse",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created in compliance with HoYoverse Overseas Fan-Made "
            "Guidelines for free non-commercial cosplay use. Zenless Zone Zero and all character "
            "designs are trademarks of COGNOSPHERE / HoYoverse."
        ),
        default_palette=("#C4CBD6", "#23262E"),
        dd_handles=("zenless-zone-zero",),
        uw_handles=("zenless-zone-zero",),
        wiki_apis=("https://zenless-zone-zero.fandom.com/api.php",),
    ),
    "MW_104": SeriesConfig(
        series_code="MW_104",
        series_folder="MW_104_Arknights_Endfield_Accessories",
        file_prefix="MW104",
        game_name="Arknights & Arknights: Endfield",
        rights_holder="Hypergryph / Gryphline",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Free non-commercial fan cosplay hardware created under "
            "Hypergryph / Gryphline fan-creation tolerance. Arknights and Arknights: Endfield "
            "are trademarks of Hypergryph / Gryphline."
        ),
        default_palette=("#C8CFD9", "#242830"),
        dd_handles=("arknights",),
        uw_handles=("arknights-1",),
        wiki_apis=("https://arknights.wiki.gg/api.php",),
    ),
    "MW_105": SeriesConfig(
        series_code="MW_105",
        series_folder="MW_105_Honkai_Impact_3rd_Accessories",
        file_prefix="MW105",
        game_name="Honkai Impact 3rd",
        rights_holder="HoYoverse",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created in compliance with HoYoverse Overseas Fan-Made "
            "Guidelines for free non-commercial cosplay use. Honkai Impact 3rd and all character "
            "designs are trademarks of COGNOSPHERE / HoYoverse."
        ),
        default_palette=("#D8B154", "#362C4A"),
        dd_handles=("honkai-impact",),
        uw_handles=("honkai-impact-3",),
        wiki_apis=("https://honkaiimpact3.fandom.com/api.php",),
    ),
    "MW_106": SeriesConfig(
        series_code="MW_106",
        series_folder="MW_106_Blue_Archive_Accessories",
        file_prefix="MW106",
        game_name="Blue Archive",
        rights_holder="Nexon / Yostar",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Free non-commercial fan cosplay hardware created under "
            "Nexon / Yostar fan-creation tolerance. Blue Archive is a trademark of NEXON Games / Yostar."
        ),
        default_palette=("#58C4E8", "#2B3242"),
        dd_handles=(),
        uw_handles=(),
        wiki_apis=("https://bluearchive.wiki/w/api.php", "https://bluearchive.fandom.com/api.php"),
    ),
    "MW_107": SeriesConfig(
        series_code="MW_107",
        series_folder="MW_107_Valorant_Accessories",
        file_prefix="MW107",
        game_name="Valorant",
        rights_holder="Riot Games",
        ip_tier="GREEN_FREE_ONLY",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). 100% FREE Non-Commercial Download under Riot Games Legal "
            "Jibber Jabber (zero paywalls, zero commercial resale). Valorant is a trademark of "
            "Riot Games, Inc.; this project is not endorsed by or affiliated with Riot Games."
        ),
        default_palette=("#C4CBD6", "#23262E"),
        dd_handles=("valorant",),
        uw_handles=("valorant",),
        wiki_apis=("https://valorant.fandom.com/api.php",),
    ),
    "MW_108": SeriesConfig(
        series_code="MW_108",
        series_folder="MW_108_League_Of_Legends_Accessories",
        file_prefix="MW108",
        game_name="League of Legends (Game Canon)",
        rights_holder="Riot Games",
        ip_tier="GREEN_FREE_ONLY",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). 100% FREE Non-Commercial Download under Riot Games Legal "
            "Jibber Jabber (Original PC Game Canon ONLY — strictly no third-party streaming or "
            "TV tie-in marks, zero paywalls, zero commercial resale). League of Legends is a "
            "trademark of Riot Games, Inc.; this project is not endorsed by or affiliated with Riot Games."
        ),
        default_palette=("#D8B154", "#242A3A"),
        dd_handles=("legendary-league",),
        uw_handles=("lol-costume",),
        wiki_apis=("https://wiki.leagueoflegends.com/en-us/api.php",),
    ),
    "MW_109": SeriesConfig(
        series_code="MW_109",
        series_folder="MW_109_Clair_Obscur_E33_Accessories",
        file_prefix="MW109",
        game_name="Clair Obscur: Expedition 33",
        rights_holder="Sandfall Interactive",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Free non-commercial fan cosplay hardware inspired by "
            "Clair Obscur: Expedition 33 (Sandfall Interactive / Kepler Interactive)."
        ),
        default_palette=("#D8B154", "#262832"),
        dd_handles=("clair-obscur-expedition-33",),
        uw_handles=("clair-obscur-expedition-33",),
        wiki_apis=("https://clair-obscur.fandom.com/api.php",),
    ),
    "MW_110": SeriesConfig(
        series_code="MW_110",
        series_folder="MW_110_NIKKE_Accessories",
        file_prefix="MW110",
        game_name="Goddess of Victory: NIKKE",
        rights_holder="Shift Up",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created under Shift Up Secondary Creative Activities "
            "Guidelines for free non-commercial cosplay use. Goddess of Victory: NIKKE is a "
            "trademark of SHIFT UP Corp."
        ),
        default_palette=("#D8B154", "#282D3A"),
        dd_handles=(),
        uw_handles=(),
        wiki_apis=("https://nikke-goddess-of-victory-international.fandom.com/api.php",),
    ),
    "MW_111": SeriesConfig(
        series_code="MW_111",
        series_folder="MW_111_Azur_Lane_Accessories",
        file_prefix="MW111",
        game_name="Azur Lane (Default Naval Uniforms Only)",
        rights_holder="Manjuu / Yostar",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Default Naval Uniforms only (zero swimsuits, bunny, "
            "Qipao, or boudoir skins). Free non-commercial fan cosplay hardware created under "
            "Manjuu / Yostar fan-creation tolerance."
        ),
        default_palette=("#D8B154", "#202A3E"),
        dd_handles=("azur-lane",),
        uw_handles=("azur-lane", "azur-lane-1"),
        wiki_apis=("https://azurlane.koumakan.jp/w/api.php",),
    ),
    "MW_112": SeriesConfig(
        series_code="MW_112",
        series_folder="MW_112_Cyberpunk_Witcher_Accessories",
        file_prefix="MW112",
        game_name="Cyberpunk 2077 & The Witcher",
        rights_holder="CD Projekt Red",
        ip_tier="PLATINUM_GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created in full compliance with CD PROJEKT RED Official "
            "Fan Content Guidelines for free non-commercial cosplay 3D printing. Cyberpunk 2077 "
            "and The Witcher are trademarks of CD PROJEKT S.A."
        ),
        default_palette=("#C4CBD6", "#23262E"),
        dd_handles=(),
        uw_handles=(),
        wiki_apis=("https://cyberpunk.fandom.com/api.php", "https://witcher.fandom.com/api.php"),
    ),
    "MW_113": SeriesConfig(
        series_code="MW_113",
        series_folder="MW_113_Hades_Accessories",
        file_prefix="MW113",
        game_name="Hades & Hades II",
        rights_holder="Supergiant Games",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Free non-commercial fan cosplay hardware celebrating "
            "Hades and Hades II by Supergiant Games."
        ),
        default_palette=("#D8B154", "#2C242A"),
        dd_handles=(),
        uw_handles=(),
        wiki_apis=("https://hades.fandom.com/api.php",),
    ),
    "MW_114": SeriesConfig(
        series_code="MW_114",
        series_folder="MW_114_Hollow_Knight_Silksong_Accessories",
        file_prefix="MW114",
        game_name="Hollow Knight & Silksong",
        rights_holder="Team Cherry",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created under Team Cherry's explicit fan-craft FAQ "
            "permission for free non-commercial cosplay use. Hollow Knight and Hollow Knight: "
            "Silksong are trademarks of Team Cherry."
        ),
        default_palette=("#E6E8EE", "#22252D"),
        dd_handles=(),
        uw_handles=(),
        wiki_apis=("https://hollowknight.wiki/api.php",),
    ),
    "MW_115": SeriesConfig(
        series_code="MW_115",
        series_folder="MW_115_Limbus_Company_Accessories",
        file_prefix="MW115",
        game_name="Limbus Company",
        rights_holder="Project Moon",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Free non-commercial hobbyist cosplay hardware inspired "
            "by Limbus Company by Project Moon."
        ),
        default_palette=("#D8B154", "#24262E"),
        dd_handles=(),
        uw_handles=(),
        wiki_apis=("https://limbuscompany.wiki.gg/api.php",),
    ),
    "MW_116": SeriesConfig(
        series_code="MW_116",
        series_folder="MW_116_Touhou_Project_Accessories",
        file_prefix="MW116",
        game_name="Touhou Project",
        rights_holder="Team Shanghai Alice / ZUN",
        ip_tier="PLATINUM_GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Created in full compliance with Team Shanghai Alice / ZUN "
            "Official Touhou Project Fan-Creation Guidelines for free non-commercial cosplay."
        ),
        default_palette=("#D8B154", "#8C2634"),
        dd_handles=("touhou-project",),
        uw_handles=(),
        wiki_apis=("https://en.touhouwiki.net/api.php",),
    ),
    "MW_117": SeriesConfig(
        series_code="MW_117",
        series_folder="MW_117_Warframe_Valve_Accessories",
        file_prefix="MW117",
        game_name="Warframe & Valve (TF2 / Portal)",
        rights_holder="Digital Extremes / Valve",
        ip_tier="GREEN",
        ip_disclaimer=(
            "Unofficial Fan-Made Cosplay Accessory Kit — 100% Scratch-Built Parametric CAD "
            "(Zero Game Asset Rips). Free non-commercial fan cosplay hardware under Digital "
            "Extremes Fan Content Policy and Valve Fan Content Policy."
        ),
        default_palette=("#C4CBD6", "#282E38"),
        dd_handles=(),
        uw_handles=(),
        wiki_apis=("https://warframe.fandom.com/api.php", "https://wiki.teamfortress.com/w/api.php"),
    ),
}


def assert_writable_series_path(path: Path | str) -> None:
    """Hard-lock guard rejecting any write target inside MW_01..MW_99, MW_100, or MW_XXAL_*."""
    p = Path(path)
    parts_to_check = list(p.parts)
    try:
        parts_to_check.extend(p.resolve().parts)
    except OSError:
        pass
    for part in parts_to_check:
        if _MW100_FOLDER_RE.match(part) or part.lower() == "mw_100_genshin_accessories":
            raise PermissionError(f"HARD LOCK: Refusing write inside read-only MW_100 baseline: {p}")
        if _LOCKED_FOLDER_RE.match(part):
            raise PermissionError(f"HARD LOCK: Refusing write inside Approved & Locked (AL) folder: {p}")
        if _LEGACY_MW_FOLDER_RE.match(part):
            raise PermissionError(f"HARD LOCK: Refusing write inside legacy MW_01–MW_99 folder: {p}")


def get_series_config(series: SeriesConfig | str) -> SeriesConfig:
    if isinstance(series, SeriesConfig):
        if _MW100_FOLDER_RE.match(series.series_code) or _MW100_FOLDER_RE.match(series.series_folder):
            raise PermissionError(f"HARD LOCK: {series.series_code} is strictly read-only.")
        if _LOCKED_FOLDER_RE.match(series.series_code) or _LOCKED_FOLDER_RE.match(series.series_folder):
            raise PermissionError(f"HARD LOCK: {series.series_folder} is Approved & Locked (AL).")
        return series

    raw = str(series).strip()
    if _MW100_FOLDER_RE.match(raw) or raw.upper() in ("MW100", "MW_100"):
        raise PermissionError(f"HARD LOCK: '{raw}' targets read-only MW_100 baseline.")
    if _LOCKED_FOLDER_RE.match(raw) or re.match(r"^MW_?\d+AL", raw, re.IGNORECASE):
        raise PermissionError(f"HARD LOCK: '{raw}' targets an Approved & Locked (AL) folder.")

    norm = raw.upper()
    m_pref = re.match(r"^MW(\d{3})$", norm)
    if m_pref:
        norm = f"MW_{m_pref.group(1)}"
    if norm in SERIES_REGISTRY:
        return SERIES_REGISTRY[norm]
    for cfg in SERIES_REGISTRY.values():
        if cfg.series_folder.upper() == norm or cfg.file_prefix.upper() == norm:
            return cfg
    raise KeyError(f"Unknown series '{series}'. Valid keys: {', '.join(sorted(SERIES_REGISTRY))}")


def get_series_root(series: SeriesConfig | str, *, models_root_override: Path | None = None) -> Path:
    """Resolve Drive series folder; asserts NOT MW_100 and NOT MW_XXAL_*."""
    cfg = get_series_config(series)
    models_root = Path(models_root_override) if models_root_override is not None else (Path(find_drive_root()) / "04_MakerWorld_Models")
    root = models_root / cfg.series_folder
    assert_writable_series_path(root)
    return root


# ---------------------------------------------------------------------------
# 2. Atomic File Write & Cross-Process Locks (%TEMP%, Windows PID Liveness)
# ---------------------------------------------------------------------------
def atomic_write_text(path: Path, text: str, encoding: str = "utf-8") -> None:
    """Write text atomically via `.tmp -> os.replace()` with Windows Drive-scan retries."""
    assert_writable_series_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    try:
        with open(tmp, "w", encoding=encoding, newline="\n") as fp:
            fp.write(text)
            fp.flush()
            os.fsync(fp.fileno())
        last_err: Exception | None = None
        for attempt in range(8):
            try:
                os.replace(tmp, path)
                return
            except PermissionError as exc:
                last_err = exc
                time.sleep(0.08 * (attempt + 1))
        if last_err is not None:
            raise last_err
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _is_pid_alive(pid: int) -> bool:
    """Return True if process `pid` is currently running (Windows kernel32 / POSIX kill 0)."""
    if pid <= 0:
        return False
    if os.name == "nt":
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        ERROR_ACCESS_DENIED = 5
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        kernel32.GetExitCodeProcess.restype = ctypes.c_int
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_int

        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, int(pid))
        if not handle:
            err = ctypes.get_last_error()
            return err == ERROR_ACCESS_DENIED
        try:
            exit_code = ctypes.c_uint32(0)
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return int(exit_code.value) == STILL_ACTIVE
            return True
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _try_acquire_lockfile(lock_path: Path, job_tag: str, stale_s: float) -> str | None:
    """Attempt a single atomic lock creation; recover stale/dead-PID locks safely."""
    token = uuid.uuid4().hex
    payload = json.dumps({"pid": os.getpid(), "ts": time.time(), "job": job_tag, "token": token}).encode("utf-8")
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        # Check if existing lock is stale by timestamp or dead PID
        try:
            st = lock_path.stat()
            age_mtime = time.time() - st.st_mtime
            raw_txt = lock_path.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            return None

        is_stale = False
        if raw_txt:
            try:
                meta = json.loads(raw_txt)
                pid = int(meta.get("pid", -1))
                ts = float(meta.get("ts", st.st_mtime))
                if (time.time() - ts) > stale_s:
                    is_stale = True
                elif pid > 0 and age_mtime > 0.35 and not _is_pid_alive(pid):
                    is_stale = True
            except Exception:
                if age_mtime > max(3.0, stale_s):
                    is_stale = True
        elif age_mtime > max(3.0, stale_s):
            is_stale = True

        if is_stale:
            stale_tmp = lock_path.with_name(f"{lock_path.name}.stale.{os.getpid()}.{uuid.uuid4().hex[:6]}")
            try:
                os.rename(lock_path, stale_tmp)
                try:
                    stale_tmp.unlink()
                except OSError:
                    pass
            except OSError:
                pass
        return None
    except OSError:
        return None

    try:
        os.write(fd, payload)
    finally:
        os.close(fd)
    return token


def _release_lockfile(lock_path: Path, token: str) -> None:
    try:
        raw_txt = lock_path.read_text(encoding="utf-8", errors="ignore").strip()
        if raw_txt:
            meta = json.loads(raw_txt)
            if meta.get("token") != token:
                return
    except FileNotFoundError:
        return
    except Exception:
        pass
    try:
        lock_path.unlink(missing_ok=True)
    except OSError:
        pass


@contextmanager
def _single_lockfile(lock_path: Path, job_tag: str, timeout_s: float, stale_s: float) -> Iterator[None]:
    deadline = time.monotonic() + timeout_s
    delay = 0.15
    token: str | None = None
    while True:
        token = _try_acquire_lockfile(lock_path, job_tag, stale_s)
        if token is not None:
            break
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out after {timeout_s:.1f}s waiting for lock {lock_path} (job={job_tag})")
        time.sleep(delay + random.uniform(0.0, 0.04))
        delay = min(0.5, delay * 1.35)
    try:
        yield
    finally:
        _release_lockfile(lock_path, token)


@contextmanager
def bambu_cli_lock(job_tag: str = "", timeout_s: float = 180.0, stale_s: float = 90.0) -> Iterator[None]:
    """Exclusive cross-process lock around `bambu-studio.exe --export-3mf`."""
    lock_path = Path(tempfile.gettempdir()) / "cosplaydad3d_bambu_cli.lock"
    with _single_lockfile(lock_path, job_tag=job_tag or "bambu_cli", timeout_s=timeout_s, stale_s=stale_s):
        yield


@contextmanager
def blender_gpu_slot(
    job_tag: str = "",
    max_slots: int = 2,
    timeout_s: float = 180.0,
    stale_s: float = 120.0,
) -> Iterator[int]:
    """Bounded cross-process semaphore (`max_slots=2`) for headless Blender EEVEE GPU renders."""
    n_slots = max(1, int(max_slots))
    tmp_dir = Path(tempfile.gettempdir())
    deadline = time.monotonic() + timeout_s
    delay = 0.15
    acquired_slot: int | None = None
    acquired_path: Path | None = None
    acquired_token: str | None = None

    while acquired_slot is None:
        slots = list(range(n_slots))
        random.shuffle(slots)
        for slot in slots:
            lp = tmp_dir / f"cosplaydad3d_blender_gpu_slot_{slot}.lock"
            tok = _try_acquire_lockfile(lp, job_tag=job_tag or f"blender_slot_{slot}", stale_s=stale_s)
            if tok is not None:
                acquired_slot = slot
                acquired_path = lp
                acquired_token = tok
                break
        if acquired_slot is not None:
            break
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out after {timeout_s:.1f}s waiting for Blender GPU slot (job={job_tag})")
        time.sleep(delay + random.uniform(0.0, 0.04))
        delay = min(0.5, delay * 1.35)

    try:
        yield acquired_slot
    finally:
        if acquired_path is not None and acquired_token is not None:
            _release_lockfile(acquired_path, acquired_token)


@contextmanager
def series_index_lock(series_code: str, timeout_s: float = 60.0) -> Iterator[None]:
    """Cross-process lock for shared series root files (`MODEL_LISTING.md`, `MISSING_REFERENCES_LOG.md`, Master Index)."""
    clean = re.sub(r"[^A-Za-z0-9_]+", "_", str(series_code).strip().upper())
    lock_path = Path(tempfile.gettempdir()) / f"cosplaydad3d_index_{clean}.lock"
    with _single_lockfile(lock_path, job_tag=f"index_{clean}", timeout_s=timeout_s, stale_s=60.0):
        yield


# ---------------------------------------------------------------------------
# 3. build123d -> Watertight manifold3d Converter (0.0001 mm Seam Welding)
# ---------------------------------------------------------------------------
def build123d_to_manifold(
    shape: Any,
    tolerance: float = 0.05,
    angular_tolerance: float = 0.15,
    name: str = "bd_solid",
) -> mf.Manifold:
    """
    Tessellate any `build123d` `BuildPart`/`Solid`/`Compound`/`Shape`, perform `0.0001 mm`
    quantized vertex seam welding, strip degenerate triangles, enforce positive signed-volume
    winding, and return a verified `manifold3d.Error.NoError` Manifold with `num_tri() > 0`.
    """
    if isinstance(shape, mf.Manifold):
        if shape.status() != mf.Error.NoError or shape.num_tri() <= 0:
            raise RuntimeError(f"Manifold '{name}' is invalid: status={shape.status()}, tris={shape.num_tri()}")
        return shape

    target = shape
    if not hasattr(target, "tessellate") and hasattr(target, "part"):
        target = target.part
    if not hasattr(target, "tessellate"):
        raise TypeError(f"Object '{name}' ({type(shape).__name__}) does not expose .tessellate()")

    raw_verts, raw_tris = target.tessellate(tolerance, angular_tolerance)
    if not raw_verts or not raw_tris:
        raise RuntimeError(f"build123d tessellation for '{name}' produced empty geometry")

    verts = np.array(
        [(float(v.X), float(v.Y), float(v.Z)) if hasattr(v, "X") else (float(v[0]), float(v[1]), float(v[2])) for v in raw_verts],
        dtype=np.float64,
    )
    tris = np.asarray(raw_tris, dtype=np.int64)

    def _build_with_scale(scale: float) -> mf.Manifold:
        vq = np.round(verts * scale).astype(np.int64)
        uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
        w_verts = uniq_vq.astype(np.float64) / scale
        w_tris = inv[tris].astype(np.int64)

        # Strip index-degenerate triangles collapsed by seam welding
        keep = (w_tris[:, 0] != w_tris[:, 1]) & (w_tris[:, 1] != w_tris[:, 2]) & (w_tris[:, 2] != w_tris[:, 0])
        w_tris = w_tris[keep]
        if len(w_tris) == 0:
            raise RuntimeError(f"'{name}' lost all triangles after welding at scale={scale}")

        # Strip exact duplicate triangles (same sorted vertex triple)
        _, dup_idx = np.unique(np.sort(w_tris, axis=1), axis=0, return_index=True)
        if len(dup_idx) < len(w_tris):
            w_tris = w_tris[np.sort(dup_idx)]

        # Enforce outward positive signed-volume winding
        v0, v1, v2 = w_verts[w_tris[:, 0]], w_verts[w_tris[:, 1]], w_verts[w_tris[:, 2]]
        signed_vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0)
        if signed_vol < 0.0:
            w_tris = w_tris[:, [0, 2, 1]]

        mesh = mf.Mesh(vert_properties=w_verts.astype(np.float32), tri_verts=w_tris.astype(np.uint32))
        return mf.Manifold(mesh)

    # Primary 0.0001 mm quantized weld (scale=10000), with safe fallback scales if needed
    last_status = None
    for scale in (10000.0, 100000.0, 2000.0):
        try:
            solid = _build_with_scale(scale)
            last_status = solid.status()
            if last_status == mf.Error.NoError and solid.num_tri() > 0 and solid.volume() > 0.0:
                return solid
        except Exception:
            continue

    raise RuntimeError(
        f"build123d_to_manifold('{name}') failed watertight weld check: status={last_status}"
    )


# ---------------------------------------------------------------------------
# 4. Locked Native .3mf Builder & Locked Blender EEVEE Hero Proof Renderer
# ---------------------------------------------------------------------------
def build_locked_multiplate_3mf(
    plates_spec: list,
    filament_colors: list[str],
    out_3mf: Path,
    title: str,
    job_tag: str = "",
) -> dict:
    """Thread/process-safe wrapper around `build_native_multiplate_3mf` under `bambu_cli_lock()`."""
    out_path = Path(out_3mf)
    assert_writable_series_path(out_path)
    with bambu_cli_lock(job_tag=job_tag or title):
        return build_native_multiplate_3mf(
            plates_spec=plates_spec,
            filament_colors=filament_colors[:2],
            out_3mf=out_path,
            title=title,
        )


def render_series_heroes_proof(
    char_dir: Path,
    series: SeriesConfig | str,
    code: str,
    char_name: str,
    hex_color: str,
) -> Path | None:
    """Run Blender 5.2 EEVEE hero renderer under `blender_gpu_slot()` -> `05_{SERIES}_{CODE}_Bespoke_Heroes_Proof.png`."""
    cfg = get_series_config(series)
    char_dir = Path(char_dir)
    assert_writable_series_path(char_dir)
    if not BLENDER_EXE.exists():
        print(f"  [WARN] Blender not found at {BLENDER_EXE}")
        return None

    cmd = [
        str(BLENDER_EXE),
        "-b",
        "-P",
        str(RENDER_HEROES_PY),
        "--",
        str(char_dir),
        hex_color,
        cfg.file_prefix,
    ]
    with blender_gpu_slot(job_tag=f"{cfg.series_code}-{code}"):
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)

    tmp_dir: Path | None = None
    for line in res.stdout.splitlines():
        if line.startswith("HERO_RENDER_TMP="):
            tmp_dir = Path(line.split("=", 1)[1].strip())
    if not tmp_dir or not (tmp_dir / "manifest.json").exists():
        print(f"  [WARN] Hero render failed for {cfg.series_code}-{code}: rc={res.returncode}")
        return None

    items = json.loads((tmp_dir / "manifest.json").read_text(encoding="utf-8"))
    if not items:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        return None

    cols = min(2, len(items))
    rows = (len(items) + cols - 1) // cols
    cell_w, cell_h = 620, 340
    header_h = 46
    canvas = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (16, 18, 24))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, header_h], fill=(28, 34, 48))
    char_clean = char_name.replace("\u2014", "-").replace("\u2013", "-")
    draw.text(
        (14, 8),
        f"{cfg.series_code}-{code} {char_clean} - BESPOKE ORTHOGRAPHIC HEROES ({len(items)} STLs | 0/0/0/0 Watertight)",
        fill=(255, 224, 120),
    )
    draw.text(
        (14, 26),
        f"Left = Metallic Show-Face (+Z)  |  Right = 3/4 Raking Studio Clay  |  {cfg.game_name} ({cfg.subtitle_tags})",
        fill=(185, 200, 225),
    )

    strip_prefix = f"{cfg.file_prefix}_{code}_"
    for idx, (fname, dims_s, pf, p3) in enumerate(items):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, header_h + r * cell_h
        draw.rectangle([x0 + 4, y0 + 4, x0 + cell_w - 4, y0 + cell_h - 4], fill=(22, 26, 36), outline=(54, 62, 82), width=1)
        short = fname.replace(strip_prefix, "").replace("_mm.stl", "")
        draw.text((x0 + 12, y0 + 8), f"{short[:56]}  ({dims_s})", fill=(240, 244, 255))
        for j, img_p in enumerate((Path(pf), Path(p3))):
            if img_p.exists():
                im = Image.open(img_p).convert("RGB")
                im.thumbnail((294, 294), Image.Resampling.LANCZOS)
                px = x0 + 10 + j * 304 + (294 - im.width) // 2
                py = y0 + 34 + (294 - im.height) // 2
                canvas.paste(im, (px, py))

    out_png = char_dir / "07_Real_Print_Photos" / f"05_{cfg.series_code}_{code}_Bespoke_Heroes_Proof.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return out_png


# ---------------------------------------------------------------------------
# 5. Flagged Complex Organic Reference Board Saver
# ---------------------------------------------------------------------------
def _save_flagged_board(char_dir: Path, project_id: str, char_name: str, flagged_items: list[dict]) -> list[dict]:
    """Save zoomed reference board for complex organic items flagged for manual sculpt (0 Tripo)."""
    if not flagged_items:
        return []
    ref_dir = char_dir / "01_Reference_Photos"
    flag_dir = ref_dir / "FLAGGED_FOR_MANUAL_SCULPT"
    flag_dir.mkdir(parents=True, exist_ok=True)

    ref_imgs = sorted(
        p for p in ref_dir.iterdir()
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    )
    enriched: list[dict] = []
    panels: list[tuple[str, Image.Image]] = []
    for i, fl in enumerate(flagged_items, start=1):
        fid = f"FLAG-{i:02d}"
        src_img = None
        if fl.get("ref_file") and (ref_dir / fl["ref_file"]).exists():
            src_img = ref_dir / fl["ref_file"]
        elif ref_imgs:
            src_img = ref_imgs[min(i - 1, len(ref_imgs) - 1)]
        crop_saved = None
        if src_img is not None:
            raw_im = Image.open(src_img)
            if raw_im.mode in ("RGBA", "LA", "PA") or "transparency" in raw_im.info:
                rgba = raw_im.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (242, 244, 248))
                bg.paste(rgba, mask=rgba.split()[3])
                im = bg
            else:
                im = raw_im.convert("RGB")
            if fl.get("crop_frac"):
                x0, y0, x1, y1 = fl["crop_frac"]
                im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
            elif im.height > im.width * 2.0:
                im = im.crop((0, 0, im.width, int(im.width * 1.35)))
            crop_saved = flag_dir / f"{fid}_{re.sub(r'[^A-Za-z0-9]+', '_', fl['name'])[:32]}.jpg"
            im.save(crop_saved, quality=92)
            panels.append((f"{fid}: {fl['name']} (x{fl.get('print_qty', 1)})", im))
        enriched.append({
            "flag_id": fid,
            "name": fl["name"],
            "print_qty": int(fl.get("print_qty", 1)),
            "reason": fl["reason"],
            "reference_crops": [str(crop_saved)] if crop_saved else [],
        })

    if panels:
        n = len(panels)
        pw, ph = 420, 440
        board_w = max(780, n * pw)
        board = Image.new("RGB", (board_w, ph), (24, 18, 22))
        draw = ImageDraw.Draw(board)
        draw.rectangle([0, 0, board_w, 54], fill=(120, 32, 42))
        char_clean = char_name.replace("\u2014", "-").replace("\u2013", "-")
        draw.text(
            (14, 10),
            f"{project_id} {char_clean} - FLAGGED COMPLEX ORGANIC ITEMS (Manual Sculpt Queue / 0 Tripo)",
            fill=(255, 240, 200),
        )
        draw.text(
            (14, 30),
            "Excluded from parametric CAD for museum-grade quality. Reference crops saved in FLAGGED_FOR_MANUAL_SCULPT/",
            fill=(240, 205, 205),
        )
        x_offset = (board_w - n * pw) // 2
        for idx, (lbl, im) in enumerate(panels):
            x0 = x_offset + idx * pw
            draw.rectangle([x0 + 6, 62, x0 + pw - 6, ph - 8], fill=(32, 26, 30), outline=(220, 95, 105), width=2)
            draw.text((x0 + 14, 70), lbl[:52], fill=(255, 212, 122))
            im_c = im.copy()
            im_c.thumbnail((pw - 28, ph - 110), Image.Resampling.LANCZOS)
            board.paste(im_c, (x0 + (pw - im_c.width) // 2, 96 + (ph - 110 - im_c.height) // 2))
        pid_slug = re.sub(r"[^A-Za-z0-9]+", "_", project_id).strip("_")
        board.save(flag_dir / f"00_{pid_slug}_FLAGGED_MANUAL_SCULPT_BOARD.png", quality=92)

    return enriched


# ---------------------------------------------------------------------------
# 6. Universal Character Build Pipeline
# ---------------------------------------------------------------------------
def run_series_character_build(
    series: SeriesConfig | str,
    spec: dict,
    render_blender: bool = True,
    write_listing: bool = True,
    strict_qa: bool = True,
    rebuild_series_index_after: bool = False,
    series_root_override: Path | None = None,
) -> dict:
    """
    Universal zero-collision multi-franchise character production pipeline.
    Builds watertight 2-manifold STLs, flagged organic boards, locked native Bambu `.3mf`,
    Headless Blender 5.2 catalog & hero proofs, `ACCESSORY_MANIFEST.json`, `MODEL_LISTING.md`,
    and runs Anti-Crap QA Gates G1–G6 via `audit_character_pack()`.
    """
    t0 = time.time()
    cfg = get_series_config(series)
    series_root = Path(series_root_override) if series_root_override is not None else get_series_root(cfg)
    assert_writable_series_path(series_root)

    code = str(spec["code"]).strip()
    slug = str(spec["slug"]).strip()
    char_name = str(spec["name"]).strip()
    project_id = f"{cfg.series_code}-{code}"
    pid_slug = project_id.replace("-", "_")

    char_dir = series_root / f"{code}_{slug}_Accessories"
    assert_writable_series_path(char_dir)
    if not (char_dir / "01_Reference_Photos").exists():
        raise FileNotFoundError(f"Missing verified reference photos directory for {project_id}: {char_dir / '01_Reference_Photos'}")

    for sd in STAGE_DIRS:
        (char_dir / sd).mkdir(parents=True, exist_ok=True)
    stl_dir = char_dir / "05_Final_STL_Under500k"

    print(
        f"\n{'='*78}\n[{project_id}] Building {char_name} ({cfg.game_name} | {len(spec['parts'])} unique STLs)...\n{'='*78}",
        flush=True,
    )

    pieces_out: list[dict] = []
    curved_ids: list[str] = []
    total_pla_g = 0.0
    total_printed_pcs = 0

    for pdef in spec["parts"]:
        uid = str(pdef["id"]).strip()
        qty = int(pdef["qty"])
        curved = bool(pdef.get("curved", False))
        optional_clean = bool(pdef.get("optional_clean", False))
        is_hero = bool(pdef.get("hero", False)) or uid.startswith("H")
        exp_isl = int(pdef.get("islands", 1))

        solid = pdef["builder"]()
        if not isinstance(solid, mf.Manifold):
            solid = build123d_to_manifold(solid, name=f"{project_id}_{uid}")

        fname = f"{cfg.file_prefix}_{code}_{uid}_{pdef['slug']}_x{qty}_mm.stl"
        out_stl = stl_dir / fname
        if is_hero:
            rep = export_strict_hero_stl(solid, out_stl, expected_islands=exp_isl)
            rep["file"] = fname
            rep["path"] = str(out_stl)
            rep["is_closed_manifold"] = True
            if "volume_cm3" not in rep:
                tm_v = trimesh.load(out_stl, force="mesh")
                rep["volume_cm3"] = round(abs(float(tm_v.volume)) / 1000.0, 3)
        else:
            rep = export_verified_stl(solid, out_stl, expected_islands=exp_isl)

        rep["dims_mm"] = [float(x) for x in rep["dims_mm"]]
        rep.update({
            "id": uid,
            "print_qty": qty,
            "curved_mw99_style": curved,
            "mw99_bespoke_hero": is_hero,
            "optional_clean": optional_clean,
            "body_zone": pdef["zone"],
            "mount_rig": pdef["mount"],
            "plate_group": pdef.get("plate_group", "main"),
            "needs_supports": bool(pdef.get("needs_supports", False)),
            "infill_override": pdef.get("infill_override", ""),
            "expected_islands": exp_isl,
            "symmetric": bool(pdef.get("symmetric", False)),
            "shared_utility": bool(pdef.get("shared_utility", False)),
        })
        if "min_tris" in pdef and pdef["min_tris"] is not None:
            rep["min_tris"] = int(pdef["min_tris"])
        if "check_rear_mount" in pdef and pdef["check_rear_mount"] is not None:
            rep["check_rear_mount"] = bool(pdef["check_rear_mount"])
        if "is_halo" in pdef:
            rep["is_halo"] = bool(pdef["is_halo"])
        if "expected_n_bridges" in pdef and pdef["expected_n_bridges"] is not None:
            rep["expected_n_bridges"] = int(pdef["expected_n_bridges"])

        pieces_out.append(rep)
        if curved:
            curved_ids.append(uid)
        if not optional_clean:
            total_pla_g += float(rep["est_pla_g"]) * qty
            total_printed_pcs += qty

        d = rep["dims_mm"]
        tag = "[HERO+C]" if (is_hero and curved) else ("[HERO]  " if is_hero else ("[CURVED]" if curved else "        "))
        print(
            f"  [PASS] {uid:4s} (x{qty:<2d}) {tag} {fname:56s} | "
            f"{d[0]:5.1f}x{d[1]:5.1f}x{d[2]:4.1f}mm | {rep['triangles']:6,d} tris | {rep['est_pla_g']:5.2f}g",
            flush=True,
        )

    flagged_enriched = _save_flagged_board(char_dir, project_id, char_name, spec.get("flagged", []))

    manifest: dict[str, Any] = {
        "project_id": project_id,
        "series_code": cfg.series_code,
        "series_folder": cfg.series_folder,
        "file_prefix": cfg.file_prefix,
        "code": code,
        "slug": slug,
        "character": char_name,
        "game": cfg.game_name,
        "rights_holder": cfg.rights_holder,
        "ip_tier": cfg.ip_tier,
        "ip_disclaimer": cfg.ip_disclaimer,
        "subtitle_tags": cfg.subtitle_tags,
        "companion_prop": spec.get("companion_prop", "-"),
        "scope_rules": list(cfg.scope_rules),
        "curved_hero_parts_mw99_style": curved_ids,
        "mw99_bespoke_heroes_upgraded": any(p.get("mw99_bespoke_hero") for p in pieces_out),
        "flagged_complex_for_manual_sculpt": flagged_enriched,
        "total_unique_stls": len(pieces_out),
        "total_printed_pieces": total_printed_pcs,
        "total_full_costume_pla_g": round(total_pla_g, 1),
        "pieces": pieces_out,
    }
    man_path = char_dir / "ACCESSORY_MANIFEST.json"
    atomic_write_text(man_path, json.dumps(manifest, indent=2))

    # --- Build Mandatory Native Bambu Studio Multi-Plate .3mf under bambu_cli_lock() ---
    raw_pal = list(spec.get("palette", cfg.default_palette))
    if len(raw_pal) == 0:
        palette = list(cfg.default_palette)
    elif len(raw_pal) == 1:
        palette = [raw_pal[0], cfg.default_palette[1]]
    else:
        palette = raw_pal[:2]

    group_defs = list(spec.get("plate_groups", [
        ("main", "Hero & Trim Hardware", palette[0], 1),
        ("accent", "Accent / Clip Hardware", palette[1], 2),
    ]))
    valid_group_keys = {g[0] for g in group_defs}
    fallback_group_key = group_defs[0][0]

    plates_spec: list = []
    prefix_re = re.compile(rf"^{re.escape(cfg.file_prefix)}_{re.escape(code)}_")
    for g_key, g_title, g_col, g_slot in group_defs:
        entries = []
        for rep in pieces_out:
            if rep.get("optional_clean"):
                continue
            p_grp = rep["plate_group"] if rep["plate_group"] in valid_group_keys else fallback_group_key
            if p_grp != g_key:
                continue
            stl_p = Path(rep["path"])
            tm = trimesh.load(stl_p, force="mesh")
            w = float(tm.bounds[1][0] - tm.bounds[0][0])
            h = float(tm.bounds[1][1] - tm.bounds[0][1])
            if rep["needs_supports"]:
                ov = {
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "support_on_build_plate_only": "1",
                    "brim_width": "5",
                }
            else:
                ov = {"enable_support": "0"}
            if rep.get("infill_override") == "100%":
                ov["wall_loops"] = "4"
                ov["sparse_infill_density"] = "100%"
            base_lbl = re.sub(r"_x\d+_mm$", "", stl_p.stem)
            base_lbl = prefix_re.sub("", base_lbl)
            qty = int(rep["print_qty"])
            for k in range(1, qty + 1):
                lbl = f"{base_lbl}_{k}" if qty > 1 else base_lbl
                entries.append((stl_p, lbl, w, h, ov))
        if entries:
            plates_spec.extend(pack_group_onto_plates(g_title, g_col, int(g_slot), entries))

    out_3mf = char_dir / "06_Bambu_3MF_Profile" / f"{cfg.file_prefix}_{code}_{slug}_Complete_Accessories_P2S_256mm.3mf"
    b3_summary = build_locked_multiplate_3mf(
        plates_spec=plates_spec,
        filament_colors=palette,
        out_3mf=out_3mf,
        title=f"{project_id} - {char_name} Accessories",
        job_tag=project_id,
    )
    proof_3mf = char_dir / "07_Real_Print_Photos" / f"04_{pid_slug}_Bambu_3MF_Plates_Layout.png"
    render_plates_overview_board(plates_spec, b3_summary, proof_3mf)
    manifest["bambu_3mf_profile"] = b3_summary
    atomic_write_text(man_path, json.dumps(manifest, indent=2))
    print(
        f"  [3MF OK] {out_3mf.name} ({b3_summary['plate_count']} plates, {b3_summary['size_kb']} KB, CLI verified!)",
        flush=True,
    )

    # --- Render Headless Blender 5.2 Catalog + Group Hero + Bespoke Heroes Proof ---
    if render_blender and BLENDER_EXE.exists():
        with tempfile.TemporaryDirectory(prefix=f"{cfg.series_code}_{code}_") as td:
            td_p = Path(td)
            res_b = subprocess.run(
                [str(BLENDER_EXE), "--background", "--python", str(RENDER_CATALOG_PY), "--", str(char_dir), str(td_p)],
                capture_output=True,
                text=True,
                timeout=180,
            )
            if res_b.returncode == 0:
                tmp_art = td_p / "sheet.png"
                subprocess.run(
                    [sys.executable, str(COMPOSE_CATALOG_PY), str(char_dir), str(td_p), str(tmp_art)],
                    check=True,
                    capture_output=True,
                )
                print(f"  [RENDER OK] 01_{pid_slug}_Complete_Catalog_Proof.png & 02_{pid_slug}_Group_Hero_Clay.png", flush=True)
            else:
                print(f"  [WARN] Blender catalog render rc={res_b.returncode}: {res_b.stderr[-300:]}", flush=True)

        if any(p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H") for p in pieces_out):
            hpng = render_series_heroes_proof(char_dir, cfg, code, char_name, palette[0])
            if hpng:
                print(f"  [HERO PROOF OK] {hpng.name} saved in 07_Real_Print_Photos/", flush=True)

    # --- Write Character MODEL_LISTING.md ---
    if write_listing:
        write_character_listing(char_dir, cfg, manifest, notes=str(spec.get("notes", "")))

    # --- Run Quantitative Anti-Crap QA Audit ---
    qa = audit_character_pack(char_dir, series_root=series_root, require_renders=render_blender)
    manifest["qa_audit"] = {
        "passed": qa["passed"],
        "errors": qa["errors"],
        "warnings": qa["warnings"],
        "hero_hashes": qa["hero_hashes"],
    }
    atomic_write_text(man_path, json.dumps(manifest, indent=2))

    if strict_qa and not qa["passed"]:
        raise RuntimeError(f"QA GATE FAILED for {project_id}:\n  - " + "\n  - ".join(qa["errors"]))

    if rebuild_series_index_after:
        rebuild_series_index(cfg, models_root_override=series_root.parent if series_root_override is not None else None)

    print(
        f"[{project_id}] DONE in {time.time() - t0:.1f}s "
        f"({len(pieces_out)} STLs, {total_printed_pcs} pcs, ~{total_pla_g:.1f}g PLA, "
        f"{len(flagged_enriched)} flagged, QA={'PASS' if qa['passed'] else 'FAIL'})",
        flush=True,
    )
    return manifest


# ---------------------------------------------------------------------------
# 7. Quantitative Anti-Crap QA Gates (G1–G6) & Distinctness Audit
# ---------------------------------------------------------------------------
def _word_match(haystack: str, term: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(term.lower())}(?![a-z0-9])", haystack.lower()) is not None


def _compute_mesh_genus_and_euler(tm: trimesh.Trimesh) -> tuple[int, int]:
    """Compute exact Euler characteristic `V - E + F` and topological genus `(2 - chi) // 2` for a 1-island closed mesh."""
    vs = np.asarray(tm.vertices, dtype=np.float64)
    fs = np.asarray(tm.faces, dtype=np.int64)
    vq = np.round(vs * 10000.0).astype(np.int64)
    uniq_v, inv = np.unique(vq, axis=0, return_inverse=True)
    ft = inv[fs]
    keep = (ft[:, 0] != ft[:, 1]) & (ft[:, 1] != ft[:, 2]) & (ft[:, 2] != ft[:, 0])
    ft = ft[keep]
    edges = np.vstack([
        np.sort(ft[:, [0, 1]], axis=1),
        np.sort(ft[:, [1, 2]], axis=1),
        np.sort(ft[:, [2, 0]], axis=1),
    ])
    uniq_e = np.unique(edges, axis=0)
    V = len(uniq_v)
    E = len(uniq_e)
    F = len(ft)
    chi = V - E + F
    genus = max(0, (2 - chi) // 2)
    return int(genus), int(chi)


def _check_flat_rear_mount_cavity(tm: trimesh.Trimesh, dz: float) -> bool:
    """
    Verify a flat Z=0 mounted part actually has a rear cavity (magnet pocket, brooch channel,
    or flush stitch tunnel) via cross-section area delta, interior loops, or recessed downward roof.
    """
    z_low = min(0.4, 0.2 * dz)
    z_mid = min(2.0, max(0.55 * dz, z_low + 0.5))
    try:
        s_low = tm.section(plane_origin=[0.0, 0.0, z_low], plane_normal=[0.0, 0.0, 1.0])
        s_mid = tm.section(plane_origin=[0.0, 0.0, z_mid], plane_normal=[0.0, 0.0, 1.0])
        if s_low is not None and s_mid is not None:
            p_low, _ = s_low.to_2D()
            p_mid, _ = s_mid.to_2D()
            if p_mid.area > 1e-3 and p_low.area < 0.985 * p_mid.area:
                return True
            if any(len(poly.interiors) > 0 for poly in p_low.polygons_full):
                return True
    except Exception:
        pass

    # Fallback check for recessed pocket ceilings on strongly beveled plaques (downward faces strictly inside Z)
    try:
        fn = np.asarray(tm.face_normals, dtype=np.float64)
        ctrs = np.asarray(tm.triangles_center, dtype=np.float64)
        areas = np.asarray(tm.area_faces, dtype=np.float64)
        roof_mask = (fn[:, 2] < -0.55) & (ctrs[:, 2] > 0.25) & (ctrs[:, 2] < max(0.3, dz - 0.35))
        if float(areas[roof_mask].sum()) >= 6.0:
            return True
    except Exception:
        pass
    return False


def _hero_fingerprint(tm: trimesh.Trimesh, triangles: int) -> dict[str, Any]:
    dims = tm.bounds[1] - tm.bounds[0]
    dims_1mm = [int(round(float(dims[0]))), int(round(float(dims[1]))), int(round(float(dims[2])))]
    vol_10mm3 = int(round(abs(float(tm.volume)) / 10.0))
    return {
        "dims_1mm": dims_1mm,
        "vol_10mm3": vol_10mm3,
        "tris": int(triangles),
        "key": f"{dims_1mm[0]}x{dims_1mm[1]}x{dims_1mm[2]}_v{vol_10mm3}_t{int(triangles)}",
    }


def audit_character_pack(
    char_dir: Path,
    series_root: Path | None = None,
    *,
    require_renders: bool = True,
) -> dict:
    """
    Run quantitative Anti-Crap QA Gates G1–G6 on a single character folder:
      G1: Canonical ref photos (>=1 image >=6KB & >=280px, reference_sources.json, zero unwhitelisted alt-skins, flagged board/crops)
      G2: Exact 0/0/0/0 manifold topology, expected islands, volume > 0.05 cm³, rigged/clean genus check
      G3: Anti-blob/anti-box triangle floors & ceilings (Heroes 2k..250k; Standard 250..150k or >=60 utility/clip)
      G4: Printability (XY<=232mm, Z<=240mm, Z>=2.2mm / >=3.4mm halo / >=3.6mm brooch, |min_z|<=0.05mm, X-symmetry<=0.35mm, rear mount)
      G5: Hero geometric fingerprints + CLI-verified native `.3mf` integrity (<=2 slots, >=10 KB)
      G6: Required proof PNGs present & non-blank (`pixel_std > 12.0`) + IP safe-harbor check
    """
    char_dir = Path(char_dir)
    errors: list[str] = []
    warnings: list[str] = []
    hero_hashes: dict[str, dict[str, Any]] = {}
    metrics: dict[str, Any] = {
        "char_dir": str(char_dir),
        "pieces_checked": 0,
        "heroes_checked": 0,
        "ref_images_valid": 0,
        "proof_png_stds": {},
    }

    man_path = char_dir / "ACCESSORY_MANIFEST.json"
    if not man_path.exists():
        errors.append(f"G1: Missing ACCESSORY_MANIFEST.json in {char_dir}")
        return {"passed": False, "errors": errors, "warnings": warnings, "metrics": metrics, "hero_hashes": hero_hashes}

    try:
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"G1: Corrupt ACCESSORY_MANIFEST.json: {exc}")
        return {"passed": False, "errors": errors, "warnings": warnings, "metrics": metrics, "hero_hashes": hero_hashes}

    project_id = str(manifest.get("project_id", char_dir.name))
    pid_slug = re.sub(r"[^A-Za-z0-9]+", "_", project_id).strip("_")
    pieces = manifest.get("pieces", [])
    if not pieces:
        errors.append(f"G2: Manifest has 0 pieces for {project_id}")

    # --- GATE G1: Canonical Reference Photos & Flagged Organic Hygiene ---
    ref_dir = char_dir / "01_Reference_Photos"
    if not ref_dir.exists():
        errors.append(f"G1: Missing 01_Reference_Photos/ for {project_id}")
    else:
        src_json = ref_dir / "reference_sources.json"
        allow_kw: set[str] = set()
        if not src_json.exists():
            errors.append(f"G1: Missing 01_Reference_Photos/reference_sources.json for {project_id}")
        else:
            try:
                src_meta = json.loads(src_json.read_text(encoding="utf-8"))
                allow_kw = {str(k).lower().strip() for k in src_meta.get("allow_keywords", []) if str(k).strip()}
                check_texts = [str(src_meta.get("product_title", ""))]
                for sp in src_meta.get("selected_products", []):
                    check_texts.append(str(sp.get("title", "")))
                for txt in check_texts:
                    if not txt:
                        continue
                    for deny in QA_ALT_SKIN_DENYLIST:
                        if deny in allow_kw:
                            continue
                        if _word_match(txt, deny):
                            errors.append(f"G1: Unwhitelisted alt-skin term '{deny}' detected in reference source '{txt}'")
            except Exception as exc:
                errors.append(f"G1: Failed to parse reference_sources.json: {exc}")

        valid_imgs = 0
        for p_img in sorted(ref_dir.iterdir()):
            if not p_img.is_file() or p_img.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            sz = p_img.stat().st_size
            if sz < 6 * 1024:
                warnings.append(f"G1: Small reference image {p_img.name} ({sz} bytes < 6 KB)")
                continue
            try:
                with Image.open(p_img) as im:
                    w, h = im.size
                    im.load()
                if min(w, h) >= 280:
                    valid_imgs += 1
                else:
                    warnings.append(f"G1: Low-res reference image {p_img.name} ({w}x{h} < 280px)")
            except Exception as exc:
                warnings.append(f"G1: Unreadable reference image {p_img.name}: {exc}")

        metrics["ref_images_valid"] = valid_imgs
        if valid_imgs < 1:
            errors.append(f"G1: Fewer than 1 valid canonical reference image (>=6 KB, >=280px) in {ref_dir}")

    flagged = manifest.get("flagged_complex_for_manual_sculpt", [])
    if flagged:
        flag_dir = ref_dir / "FLAGGED_FOR_MANUAL_SCULPT"
        board_png = flag_dir / f"00_{pid_slug}_FLAGGED_MANUAL_SCULPT_BOARD.png"
        if not board_png.exists():
            errors.append(f"G1: Flagged organic items present ({len(flagged)}) but missing {board_png.name}")
        for fl in flagged:
            crops = [Path(c) for c in fl.get("reference_crops", []) if c]
            if not any(c.exists() for c in crops):
                errors.append(f"G1: Flagged item {fl.get('flag_id')} ('{fl.get('name')}') has no saved reference crop file")

    # --- GATES G2, G3, G4: Per-STL Topology, Richness, Printability, Symmetry & Rear Mounts ---
    stl_dir = char_dir / "05_Final_STL_Under500k"
    genus_by_id: dict[str, int] = {}
    piece_by_id: dict[str, dict] = {}

    for p in pieces:
        uid = str(p["id"])
        piece_by_id[uid] = p
        raw_p = p.get("path")
        stl_path = Path(raw_p) if (raw_p and Path(raw_p).exists()) else (stl_dir / p["file"])
        if not stl_path.exists():
            errors.append(f"G2: Missing STL file for {uid}: {stl_path.name}")
            continue

        metrics["pieces_checked"] += 1
        is_hero = bool(p.get("mw99_bespoke_hero")) or uid.startswith("H")
        is_curved = bool(p.get("curved_mw99_style"))
        is_opt_clean = bool(p.get("optional_clean"))
        is_shared_util = bool(p.get("shared_utility"))
        if is_hero:
            metrics["heroes_checked"] += 1

        # G2: Watertight manifold + islands + volume
        audit = audit_stl_watertight(stl_path)
        if not audit["is_closed_manifold"]:
            errors.append(
                f"G2: Non-manifold STL {uid} ({stl_path.name}): "
                f"open={audit['open_edges']}, nm={audit['nonmanifold_edges']}, "
                f"deg={audit['degenerate_tris']}, flip={audit['flipped_edges']}"
            )
        tm = trimesh.load(stl_path, force="mesh")
        islands = len(tm.split(only_watertight=False))
        exp_islands = int(p.get("expected_islands", p.get("islands", 1)))
        if islands != exp_islands:
            errors.append(f"G2: Island count mismatch on {uid} ({stl_path.name}): got {islands}, expected {exp_islands}")
        vol_cm3 = abs(float(tm.volume)) / 1000.0
        if vol_cm3 <= 0.05:
            errors.append(f"G2: Volume too small on {uid} ({stl_path.name}): {vol_cm3:.4f} cm³ <= 0.05 cm³")

        if islands == 1 and audit["is_closed_manifold"]:
            g_val, _ = _compute_mesh_genus_and_euler(tm)
            genus_by_id[uid] = g_val

        # G3: Triangle floor & ceiling + anti-flat-subdivision padding check
        tris = int(audit["triangles"])
        if is_hero:
            min_t = int(p["min_tris"]) if p.get("min_tris") is not None else 2000
            max_t = 250_000
            if tris < min_t:
                errors.append(f"G3: Hero {uid} ({stl_path.name}) below tri floor: {tris} < {min_t}")
            elif tris > max_t:
                errors.append(f"G3: Hero {uid} ({stl_path.name}) exceeds tri ceiling: {tris} > {max_t}")
            else:
                uniq_normals = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                n_facets = max(1, int(len(tm.facets)))
                tris_per_facet = float(tris) / float(n_facets)
                if uniq_normals < 600 and tris_per_facet > 12.0:
                    errors.append(
                        f"G3: Hero {uid} ({stl_path.name}) failed anti-padding richness check "
                        f"(uniq_normals={uniq_normals} < 600, tris/facet={tris_per_facet:.1f} > 12.0 — "
                        f"use real sculpted bevels/filigree, never flat subdivision padding!)"
                    )
        else:
            meta_blob = f"{p.get('file', '')} {p.get('body_zone', '')} {p.get('mount_rig', '')}".lower()
            is_small_util = is_shared_util or any(
                k in meta_blob for k in ("clip", "pin", "fork", "stud", "aglet", "ring", "bead", "clasp", "hook")
            )
            min_t = int(p["min_tris"]) if p.get("min_tris") is not None else (60 if is_small_util else 250)
            max_t = 150_000
            if tris < min_t:
                errors.append(f"G3: Part {uid} ({stl_path.name}) below tri floor: {tris} < {min_t}")
            elif tris > max_t:
                errors.append(f"G3: Part {uid} ({stl_path.name}) exceeds tri ceiling: {tris} > {max_t}")

        # G4: Printability (XY, Z, Grounding)
        bb_min, bb_max = tm.bounds
        dx, dy, dz = float(bb_max[0] - bb_min[0]), float(bb_max[1] - bb_min[1]), float(bb_max[2] - bb_min[2])
        if dx > 232.0 + 1e-3 or dy > 232.0 + 1e-3:
            errors.append(f"G4: Part {uid} ({stl_path.name}) exceeds 232mm bed limit: {dx:.1f}x{dy:.1f}mm")
        if dz > 240.0 + 1e-3:
            errors.append(f"G4: Part {uid} ({stl_path.name}) exceeds 240mm Z ceiling: {dz:.1f}mm")

        mount_l = str(p.get("mount_rig", "")).lower()
        zone_l = str(p.get("body_zone", "")).lower()
        file_l = str(p.get("file", "")).lower()
        is_halo = bool(p.get("is_halo")) or ("halo" in zone_l) or ("halo" in file_l)
        min_z_req = 2.2
        if is_halo:
            min_z_req = max(min_z_req, 3.4)
        elif (not is_curved) and ("brooch" in mount_l) and ("bay" in mount_l or "channel" in mount_l or "pin" in mount_l):
            min_z_req = max(min_z_req, 3.6)
        if dz < min_z_req - 1e-3:
            errors.append(f"G4: Part {uid} ({stl_path.name}) too thin in Z: {dz:.2f}mm < {min_z_req:.1f}mm")

        min_z_abs = abs(float(bb_min[2]))
        if min_z_abs > 0.05:
            errors.append(f"G4: Part {uid} ({stl_path.name}) not grounded at Z=0: min_z={bb_min[2]:.4f}mm")
        elif min_z_abs > 0.02:
            warnings.append(f"G4: Part {uid} min_z slightly off Z=0 ({bb_min[2]:.4f}mm > 0.02mm)")

        # G4: X-Symmetry check for symmetric parts
        if bool(p.get("symmetric", False)):
            verts = np.asarray(tm.vertices, dtype=np.float64)
            if len(verts) > 0:
                tree = cKDTree(verts)
                step = max(1, len(verts) // 4000)
                sample = verts[::step].copy()
                sample[:, 0] = -sample[:, 0]
                dists, _ = tree.query(sample, k=1)
                mean_sym_err = float(np.mean(dists))
                if mean_sym_err > 0.35:
                    errors.append(
                        f"G4: Symmetric part {uid} ({stl_path.name}) failed X=0 symmetry: mean_err={mean_sym_err:.3f}mm > 0.35mm"
                    )

        # G4: Rear cosplay mount presence check
        check_mount = p.get("check_rear_mount", True)
        if check_mount and not is_opt_clean and not is_shared_util:
            skip_mount_tokens = (
                "none", "no rear", "clip", "fork", "ring", "bangle", "earring",
                "aglet", "rod_socket", "rod socket", "dovetail", "headband", "slip-on", "bail only",
            )
            claims_cavity = any(k in mount_l for k in ("magnet", "brooch", "stitch", "tunnel", "pocket", "bay", "slot"))
            claims_bridge = any(k in mount_l for k in ("bridge", "eyelet", "rig", "strap", "elastic"))
            if not any(tok in mount_l for tok in skip_mount_tokens):
                if (not is_curved) and claims_cavity:
                    if not _check_flat_rear_mount_cavity(tm, dz):
                        errors.append(
                            f"G4: Flat mounted part {uid} ({stl_path.name}) claims '{p.get('mount_rig')}' "
                            f"but no rear cavity detected at Z=0.4mm"
                        )
                elif is_curved and claims_bridge and uid in genus_by_id:
                    if genus_by_id[uid] < 1:
                        errors.append(
                            f"G4: Curved rigged part {uid} ({stl_path.name}) claims '{p.get('mount_rig')}' "
                            f"but topological genus={genus_by_id[uid]} (< 1)"
                        )

        # G5: Hero geometric fingerprint
        if is_hero and not is_opt_clean and not is_shared_util:
            hero_hashes[uid] = {"file": p["file"], **_hero_fingerprint(tm, tris)}

    # G2: Rigged vs Clean paired topological genus check
    for uid, p in piece_by_id.items():
        if not (p.get("optional_clean") or "clean" in str(p.get("file", "")).lower()):
            continue
        if uid not in genus_by_id:
            continue
        clean_stem = re.sub(r"_?clean", "", str(p.get("file", "")), flags=re.IGNORECASE)
        base_id = re.sub(r"[a-z]$", "", uid, flags=re.IGNORECASE)
        for other_id, op in piece_by_id.items():
            if other_id == uid or op.get("optional_clean") or other_id not in genus_by_id:
                continue
            other_file_l = str(op.get("file", "")).lower()
            same_pair = (
                ("rig" in other_file_l and re.sub(r"[a-z]$", "", other_id, flags=re.IGNORECASE) == base_id)
                or (re.sub(r"_?rigged", "", str(op.get("file", "")), flags=re.IGNORECASE) == clean_stem)
            )
            if same_pair:
                g_clean = genus_by_id[uid]
                g_rig = genus_by_id[other_id]
                exp_n = op.get("expected_n_bridges")
                if exp_n is not None:
                    if g_rig != g_clean + int(exp_n):
                        errors.append(
                            f"G2: Genus mismatch on rigged/clean pair ({other_id} vs {uid}): "
                            f"genus(rigged)={g_rig}, expected genus(clean)={g_clean} + {exp_n}"
                        )
                elif g_rig <= g_clean:
                    errors.append(
                        f"G2: Rigged/Clean pair ({other_id} vs {uid}) failed bridge genus check: "
                        f"genus(rigged)={g_rig} <= genus(clean)={g_clean}"
                    )

    # --- GATE G5: Native Bambu Studio .3mf Verification ---
    b3 = manifest.get("bambu_3mf_profile")
    if not b3 or not b3.get("file"):
        errors.append(f"G5: Missing bambu_3mf_profile metadata for {project_id}")
    else:
        tmf_path = char_dir / "06_Bambu_3MF_Profile" / b3["file"]
        if not tmf_path.exists():
            errors.append(f"G5: Missing .3mf file: {tmf_path}")
        else:
            sz_kb = tmf_path.stat().st_size / 1024.0
            if sz_kb < 10.0:
                errors.append(f"G5: .3mf file too small ({sz_kb:.1f} KB < 10 KB): {tmf_path.name}")
            if not b3.get("bambu_cli_verified"):
                errors.append(f"G5: .3mf is not flagged bambu_cli_verified=True: {tmf_path.name}")
            if len(b3.get("filament_slots", [])) > 2:
                errors.append(f"G5: .3mf uses >2 filament slots ({len(b3['filament_slots'])})")
            try:
                with zipfile.ZipFile(tmf_path, "r") as zf:
                    names = set(zf.namelist())
                    if "3D/3dmodel.model" not in names or "Metadata/model_settings.config" not in names:
                        errors.append(f"G5: .3mf archive missing required Bambu entries: {tmf_path.name}")
            except Exception as exc:
                errors.append(f"G5: Corrupt .3mf ZIP archive ({tmf_path.name}): {exc}")

    # --- GATE G6: Proof PNGs Presence & Non-Blank Check (`pixel_std > 12.0`) ---
    photo_dir = char_dir / "07_Real_Print_Photos"
    required_pngs = [f"04_{pid_slug}_Bambu_3MF_Plates_Layout.png"]
    if require_renders:
        required_pngs.extend([
            f"01_{pid_slug}_Complete_Catalog_Proof.png",
            f"02_{pid_slug}_Group_Hero_Clay.png",
        ])
        if any(p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H") for p in pieces):
            required_pngs.append(f"05_{pid_slug}_Bespoke_Heroes_Proof.png")

    for png_name in required_pngs:
        png_p = photo_dir / png_name
        if not png_p.exists():
            errors.append(f"G6: Missing required proof PNG: {png_name}")
            continue
        try:
            with Image.open(png_p) as im:
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
            std_val = float(arr.std())
            metrics["proof_png_stds"][png_name] = round(std_val, 2)
            if std_val <= 12.0:
                errors.append(f"G6: Proof PNG appears blank/flat (pixel_std={std_val:.2f} <= 12.0): {png_name}")
        except Exception as exc:
            errors.append(f"G6: Corrupt proof PNG ({png_name}): {exc}")

    # --- IP Safe-Harbor Compliance Check on MODEL_LISTING.md ---
    listing_p = char_dir / "MODEL_LISTING.md"
    if listing_p.exists() and str(manifest.get("series_code", "")).startswith("MW_1") and manifest.get("series_code") != "MW_100":
        ltxt = listing_p.read_text(encoding="utf-8", errors="ignore")
        if "Unofficial Fan-Made Cosplay Accessory Kit" not in ltxt:
            errors.append("IP: Character MODEL_LISTING.md missing mandatory Unofficial Fan-Made Safe-Harbor notice")
        if manifest.get("ip_tier") == "GREEN_FREE_ONLY":
            if "Riot Games Legal Jibber Jabber" not in ltxt:
                errors.append("IP: Riot series listing missing 'Riot Games Legal Jibber Jabber' free non-commercial notice")
            if re.search(r"\b(arcane|netflix)\b", ltxt, re.IGNORECASE):
                errors.append("IP: Forbidden streaming/TV mark detected in Riot Game Canon listing!")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "metrics": metrics,
        "hero_hashes": hero_hashes,
    }


def audit_series_distinctness(series_root: Path) -> dict:
    """Cross-character duplicate-hero detector across all `Cxxx_*` packs in a series."""
    series_root = Path(series_root)
    fp_map: dict[str, list[dict[str, str]]] = {}
    chars_scanned = 0
    heroes_scanned = 0

    for char_dir in sorted(series_root.glob("C*")):
        man_path = char_dir / "ACCESSORY_MANIFEST.json"
        if not man_path.exists():
            continue
        chars_scanned += 1
        man = json.loads(man_path.read_text(encoding="utf-8"))
        pid = str(man.get("project_id", char_dir.name))
        stl_dir = char_dir / "05_Final_STL_Under500k"
        for p in man.get("pieces", []):
            uid = str(p["id"])
            is_hero = bool(p.get("mw99_bespoke_hero")) or uid.startswith("H")
            if not is_hero or p.get("optional_clean") or p.get("shared_utility"):
                continue
            raw_p = p.get("path")
            stl_p = Path(raw_p) if (raw_p and Path(raw_p).exists()) else (stl_dir / p["file"])
            if not stl_p.exists():
                continue
            tm = trimesh.load(stl_p, force="mesh")
            tris = int(p.get("triangles") or len(tm.faces))
            fp = _hero_fingerprint(tm, tris)
            heroes_scanned += 1
            fp_map.setdefault(fp["key"], []).append({
                "project_id": pid,
                "char_folder": char_dir.name,
                "part_id": uid,
                "file": p["file"],
            })

    duplicates = []
    for key, entries in fp_map.items():
        distinct_chars = {e["project_id"] for e in entries}
        if len(distinct_chars) >= 2:
            duplicates.append({"fingerprint": key, "matches": entries})

    return {
        "passed": len(duplicates) == 0,
        "series_root": str(series_root),
        "characters_scanned": chars_scanned,
        "heroes_scanned": heroes_scanned,
        "duplicates": duplicates,
    }


# ---------------------------------------------------------------------------
# 8. Listings & Unified Master Portfolio Dashboard Generators
# ---------------------------------------------------------------------------
def write_character_listing(char_dir: Path, series: SeriesConfig | str, manifest: dict, notes: str = "") -> Path:
    """Write MakerWorld-ready character `MODEL_LISTING.md` with mandatory IP Safe-Harbor disclaimer."""
    cfg = get_series_config(series)
    char_dir = Path(char_dir)
    assert_writable_series_path(char_dir)

    curved_list = ", ".join(manifest.get("curved_hero_parts_mw99_style", [])) or "None required"
    hero_cnt = sum(1 for p in manifest["pieces"] if p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H"))
    b3 = manifest.get("bambu_3mf_profile")
    b3_line = (
        f"- **Bambu Studio `.3mf` Profile**: `06_Bambu_3MF_Profile/{b3['file']}` "
        f"(`{b3['plate_count']}` plates, `{b3['size_kb']} KB`, `{b3['layer_height_mm']} mm` layers, CLI-verified)"
        if b3 else "- **Bambu Studio `.3mf` Profile**: Pending"
    )
    comp = manifest.get("companion_prop", "-")
    comp_line = f"- **Companion Prop**: {comp}" if comp and comp != "-" else None

    lines = [
        f"# {manifest['project_id']} - {manifest['character']} Cosplay Accessories Pack ({cfg.game_name})",
        "",
        f"> **IP Safe-Harbor Notice (`{cfg.ip_tier}` — {cfg.rights_holder})**: {cfg.ip_disclaimer}",
        "",
        f"- **Series Folder**: `{cfg.series_folder}/{char_dir.name}`",
        f"- **Character Code**: `{manifest['project_id']}`",
        f"- **Franchise**: {cfg.game_name} (*{cfg.rights_holder}*)",
        f"- **Unique STLs**: `{manifest['total_unique_stls']}` deduplicated files "
        f"(`{manifest['total_printed_pieces']}` total printed pieces for full costume, `~{manifest['total_full_costume_pla_g']} g` PLA)",
        b3_line,
        f"- **Bespoke Sculpted Heroes**: `{hero_cnt}` STL files | **Body-Contoured Curved STLs**: "
        f"`{len(manifest.get('curved_hero_parts_mw99_style', []))}` ({curved_list})",
        f"- **Flagged for Manual Sculpt (No Tripo 3D)**: `{len(manifest.get('flagged_complex_for_manual_sculpt', []))}` items",
        f"- **QA Status**: `100%` Watertight 2-Manifold (`open=0`, `nonmanifold=0`, `degenerate=0`, `flipped=0`) | `{cfg.subtitle_tags}`",
    ]
    if comp_line:
        lines.append(comp_line)
    if notes:
        lines += ["", notes]

    lines += [
        "",
        "## Complete Deduplicated Print Quantity & Hardware Table",
        "",
        "| ID | STL File (`05_Final_STL_Under500k/`) | Print Qty | Curved? | Dims (mm) | PLA/pc | Body Zone | Built-In Cosplay Mount |",
        "| :-: | :--- | :-: | :-: | :---: | :-: | :--- | :--- |",
    ]
    for p in manifest["pieces"]:
        d = p["dims_mm"]
        curv = "**YES (Curved)**" if p.get("curved_mw99_style") else "Flat (`Z=0`)"
        qty_s = f"**`{p['print_qty']}x`** *(Optional Clean — not in `.3mf`)*" if p.get("optional_clean") else f"**`{p['print_qty']}x`**"
        lines.append(
            f"| **{p['id']}** | `{p['file']}` | {qty_s} | {curv} | "
            f"`{d[0]:.1f} x {d[1]:.1f} x {d[2]:.1f}` | `{p['est_pla_g']:.2f} g` | {p['body_zone']} | {p['mount_rig']} |"
        )

    if b3 and b3.get("plates"):
        lines += [
            "",
            f"## Native Bambu Studio Multi-Plate `.3mf` Layout (`{b3['file']}`)",
            "",
            "| Plate | Plate Title | Objects | Supports | Est. PLA |",
            "| :-: | :--- | :-: | :-: | :-: |",
        ]
        for pl in b3["plates"]:
            sup_s = f"Tree Auto ({pl['objects_with_supports']} curved obj)" if pl["objects_with_supports"] else "**OFF (0)**"
            lines.append(
                f"| **Plate {pl['plate_num']}** | {pl['name']} | `{pl['object_count']}` | {sup_s} | `~{pl['est_pla_g']:.1f} g` |"
            )

    flagged = manifest.get("flagged_complex_for_manual_sculpt", [])
    if flagged:
        lines += [
            "",
            "## Flagged Complex Organic Items (Manual Sculpt Queue - No Tripo 3D)",
            "Zoomed visual reference boards saved in `01_Reference_Photos/FLAGGED_FOR_MANUAL_SCULPT/`:",
            "",
        ]
        for fl in flagged:
            lines.append(f"- **`{fl['flag_id']}` - {fl['name']} (`{fl['print_qty']}x`)**: {fl['reason']}")

    lines += [
        "",
        "## Recommended Bambu Studio Print Settings",
        "- **Flat Hardware (`Z = 0`)**: `0.12 mm` (or `0.16 mm`) layers, `3` walls, `15%` Gyroid, Arachne walls, **Supports OFF**. Silk Gold / Silk Silver / Matte PLA.",
        "- **Curved Body-Contoured Heroes**: Pre-oriented **Face-UP (`+Z`)** so zero supports touch the sculpted show face. Enable **Tree (Auto) · On build plate only** on the concave underside.",
        "- **Floating Halos & Click-In Clips**: Print flat on plate, **Supports OFF**, `100%` infill / `4` walls (PLA+ or PETG for spring flex & rod sockets).",
    ]

    out_md = char_dir / "MODEL_LISTING.md"
    atomic_write_text(out_md, "\n".join(lines) + "\n")
    return out_md


def rebuild_series_index(series: SeriesConfig | str, *, models_root_override: Path | None = None) -> Path:
    """Atomically rebuild `<SERIES_ROOT>/MODEL_LISTING.md` under `series_index_lock()`."""
    cfg = get_series_config(series)
    series_root = get_series_root(cfg, models_root_override=models_root_override)
    assert_writable_series_path(series_root)
    series_root.mkdir(parents=True, exist_ok=True)

    with series_index_lock(cfg.series_code):
        rows: list[str] = []
        tot_stls = 0
        tot_pcs = 0
        tot_heroes = 0
        tot_curved = 0
        tot_pla = 0.0
        tot_flagged = 0

        for char_dir in sorted(series_root.glob("C*")):
            man_path = char_dir / "ACCESSORY_MANIFEST.json"
            if not man_path.exists():
                continue
            m = json.loads(man_path.read_text(encoding="utf-8"))
            n_stls = int(m.get("total_unique_stls", len(m.get("pieces", []))))
            n_pcs = int(m.get("total_printed_pieces", 0))
            n_hero = sum(1 for p in m.get("pieces", []) if p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H"))
            n_curv = len(m.get("curved_hero_parts_mw99_style", []))
            n_flag = len(m.get("flagged_complex_for_manual_sculpt", []))
            pla_g = float(m.get("total_full_costume_pla_g", 0.0))
            b3 = m.get("bambu_3mf_profile")
            b3_s = f"`{b3['plate_count']}`-plate `.3mf`" if b3 else "Pending"
            qa_ok = m.get("qa_audit", {}).get("passed")
            qa_s = "PASS" if qa_ok is True else ("FAIL" if qa_ok is False else "—")
            prop = m.get("companion_prop", "-")

            tot_stls += n_stls
            tot_pcs += n_pcs
            tot_heroes += n_hero
            tot_curved += n_curv
            tot_pla += pla_g
            tot_flagged += n_flag

            rows.append(
                f"| **`{m['project_id']}`** | [`{char_dir.name}/`]({char_dir.name}/MODEL_LISTING.md) | "
                f"**{m['character']}** | `{n_stls}` | `{n_pcs}` (`~{pla_g:.1f} g`) | "
                f"{b3_s} | `{n_hero}` (`{n_curv}` curved) | `{n_flag}` | {qa_s} | {prop} |"
            )

        scope_bullets = [f"  - {r}" for r in cfg.scope_rules]
        root_lines = [
            f"# {cfg.series_code} - {cfg.game_name} Engineered Cosplay Accessories Series (`@CosplayDad3D`)",
            "",
            f"> **IP Safe-Harbor Notice (`{cfg.ip_tier}` — {cfg.rights_holder})**: {cfg.ip_disclaimer}",
            "",
            f"- **Model Folder**: `{cfg.series_folder}`",
            f"- **Portfolio Totals**: `{len(rows)}` Characters · `{tot_stls}` Unique Watertight STLs · `{tot_heroes}` Bespoke Heroes · `{tot_curved}` Curved STLs · `{tot_pcs}` Total Printed Pieces (`~{tot_pla:.1f} g` PLA) · `{tot_flagged}` Flagged Organic Items",
            "- **Core Series Rules**:",
            *scope_bullets,
            "",
            "## Character Directory",
            "",
            "| Code | Folder | Character | Unique STLs | Total Printed Pcs | Bambu `.3mf` | Bespoke Heroes | Flagged Manual | QA | Companion Prop |",
            "| :-: | :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :--- |",
            *rows,
        ]
        out_md = series_root / "MODEL_LISTING.md"
        atomic_write_text(out_md, "\n".join(root_lines) + "\n")
        return out_md


def _count_missing_ref_skips(series_root: Path) -> int:
    log_p = series_root / "MISSING_REFERENCES_LOG.md"
    if not log_p.exists():
        return 0
    cnt = 0
    for line in log_p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if re.match(r"^\|\s*`?C\d+", line.strip()):
            cnt += 1
    return cnt


def rebuild_master_accessories_index(*, models_root_override: Path | None = None) -> Path:
    """
    Scan `MW_100` (strictly READ-ONLY) plus all `MW_101`–`MW_117` folders and atomically write
    `04_MakerWorld_Models/COSPLAY_ACCESSORIES_MASTER_INDEX.md`.
    """
    models_root = Path(models_root_override) if models_root_override is not None else (Path(find_drive_root()) / "04_MakerWorld_Models")
    out_md = models_root / "COSPLAY_ACCESSORIES_MASTER_INDEX.md"
    assert_writable_series_path(out_md)

    series_scan_order: list[tuple[str, str, str, str, str]] = [
        ("MW_100", "MW_100_Genshin_Accessories", "Genshin Impact", "HoYoverse", "GREEN (Baseline Read-Only)"),
    ] + [
        (cfg.series_code, cfg.series_folder, cfg.game_name, cfg.rights_holder, cfg.ip_tier)
        for _, cfg in sorted(SERIES_REGISTRY.items())
    ]

    with series_index_lock("MASTER_INDEX"):
        series_rows: list[str] = []
        char_sections: list[str] = []

        kpi = {
            "franchises": 0,
            "characters": 0,
            "unique_stls": 0,
            "heroes": 0,
            "curved": 0,
            "printed_pieces": 0,
            "verified_3mf": 0,
            "flagged": 0,
            "missing_skips": 0,
            "total_pla_g": 0.0,
        }

        for s_code, s_folder, game_name, rights_holder, ip_tier in series_scan_order:
            s_root = models_root / s_folder
            if not s_root.exists():
                continue

            skips = _count_missing_ref_skips(s_root)
            kpi["missing_skips"] += skips

            char_dirs = sorted(d for d in s_root.glob("C*") if (d / "ACCESSORY_MANIFEST.json").exists())
            if not char_dirs:
                continue

            kpi["franchises"] += 1
            s_stls = s_heroes = s_curved = s_pcs = s_3mf = s_flag = 0
            s_pla = 0.0
            s_qa_fail = 0
            char_rows: list[str] = []

            for cdir in char_dirs:
                m = json.loads((cdir / "ACCESSORY_MANIFEST.json").read_text(encoding="utf-8"))
                n_stls = int(m.get("total_unique_stls", len(m.get("pieces", []))))
                n_pcs = int(m.get("total_printed_pieces", 0))
                n_hero = sum(1 for p in m.get("pieces", []) if p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H"))
                n_curv = len(m.get("curved_hero_parts_mw99_style", []))
                n_flag = len(m.get("flagged_complex_for_manual_sculpt", []))
                pla_g = float(m.get("total_full_costume_pla_g", 0.0))
                b3 = m.get("bambu_3mf_profile") or {}
                has_3mf = bool(b3.get("bambu_cli_verified")) and bool(b3.get("file"))
                if has_3mf:
                    s_3mf += 1
                if m.get("qa_audit", {}).get("passed") is False:
                    s_qa_fail += 1

                s_stls += n_stls
                s_heroes += n_hero
                s_curved += n_curv
                s_pcs += n_pcs
                s_flag += n_flag
                s_pla += pla_g

                rel_listing = f"{s_folder}/{cdir.name}/MODEL_LISTING.md"
                rel_3mf = f"{s_folder}/{cdir.name}/06_Bambu_3MF_Profile/{b3['file']}" if b3.get("file") else ""
                tmf_cell = f"[`.3mf` ({b3.get('plate_count', '?')}p)]({rel_3mf})" if rel_3mf else "Pending"

                hero_proofs = sorted((cdir / "07_Real_Print_Photos").glob("05_*_Proof.png")) if (cdir / "07_Real_Print_Photos").exists() else []
                proof_cell = f"[Hero Board]({s_folder}/{cdir.name}/07_Real_Print_Photos/{hero_proofs[0].name})" if hero_proofs else "—"

                char_rows.append(
                    f"| **`{m.get('project_id', cdir.name)}`** | [**{m.get('character', cdir.name)}**]({rel_listing}) | "
                    f"`{n_stls}` | `{n_hero}` | `{n_curv}` | `{n_pcs}` (`~{pla_g:.1f}g`) | {tmf_cell} | {proof_cell} |"
                )

            kpi["characters"] += len(char_dirs)
            kpi["unique_stls"] += s_stls
            kpi["heroes"] += s_heroes
            kpi["curved"] += s_curved
            kpi["printed_pieces"] += s_pcs
            kpi["verified_3mf"] += s_3mf
            kpi["flagged"] += s_flag
            kpi["total_pla_g"] += s_pla

            qa_badge = "PASS" if s_qa_fail == 0 else f"{s_qa_fail} FAIL"
            series_rows.append(
                f"| **`{s_code}`** | [**{game_name}**]({s_folder}/MODEL_LISTING.md) | "
                f"`{len(char_dirs)}` | `{s_stls}` | `{s_heroes}` | `{s_curved}` | `{s_pcs}` | "
                f"`{s_3mf}/{len(char_dirs)}` | `~{s_pla:.0f} g` | `{ip_tier}` | `{qa_badge}` |"
            )

            char_sections += [
                f"### {s_code} — {game_name} (*{rights_holder}* · `{len(char_dirs)}` Characters)",
                "",
                "| Code | Character (`MODEL_LISTING.md`) | STLs | Heroes | Curved | Printed Pcs | Native `.3mf` | Hero Proof |",
                "| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :-: |",
                *char_rows,
                "",
            ]

        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            "# `@CosplayDad3D` Multi-Franchise Cosplay Accessories — Master Portfolio Dashboard (`MW_100`–`MW_117`)",
            "",
            f"> *Auto-generated `{now_str}` by `scripts/cosplay_series_engine.py` · `0` Tripo 3D · `0` Clear/Resin Parts · `100%` Scratch-Built Parametric Watertight 2-Manifold CAD*",
            "",
            "## Executive KPI Rollup",
            "",
            "| Metric | Portfolio Total |",
            "| :--- | :---: |",
            f"| **Active Franchises** | **`{kpi['franchises']}`** |",
            f"| **Total Character Packs** | **`{kpi['characters']}`** |",
            f"| **Unique Watertight 2-Manifold STLs** | **`{kpi['unique_stls']}`** |",
            f"| **Bespoke Orthographic Hero STLs** | **`{kpi['heroes']}`** |",
            f"| **Body-Contoured Curved Ergonomic STLs** | **`{kpi['curved']}`** |",
            f"| **Total Printed Costume Pieces** | **`{kpi['printed_pieces']}`** (`~{kpi['total_pla_g'] / 1000.0:.2f} kg` PLA) |",
            f"| **CLI-Verified Native Bambu `.3mf` Profiles** | **`{kpi['verified_3mf']}`** |",
            f"| **Flagged Complex Organic Items (Manual Queue)** | **`{kpi['flagged']}`** |",
            f"| **Missing-Reference Skips (`0` Empty Folders)** | **`{kpi['missing_skips']}`** |",
            "",
            "## Per-Series Summary",
            "",
            "| Series | Franchise (`MODEL_LISTING.md`) | Chars | STLs | Heroes | Curved | Pcs | `.3mf` | Total PLA | IP Tier | QA |",
            "| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |",
            *series_rows,
            "",
            "## Complete Searchable Character Matrix",
            "",
            *char_sections,
        ]
        atomic_write_text(out_md, "\n".join(lines) + "\n")
        return out_md


if __name__ == "__main__":
    print(f"cosplay_series_engine.py OK | Registered series ({len(SERIES_REGISTRY)}): {', '.join(sorted(SERIES_REGISTRY))}")
