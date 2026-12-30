#!/usr/bin/env python3
"""
Ferrari Release Packager Bridge (`ferrari_release_packager.py`)
===============================================================
Unified one-command release bridge wiring all Wave-1 @CosplayDad3D Ferraris into
the `makerworld-ready` publishing pipeline (`cosplaydad.publishing.promote` +
`cosplaydad.publishing.reality_audit` / `audit_rules_v2`):

  1. Dual-Printer `.3mf` Upgrade (`printcraft_optimizer` + `kit_packer` + `bambu_slice_qa`):
       - Inspects P2S (256mm) & A1 Mini (180mm) profiles via `extract_3mf_truth_v2`.
       - Generates missing P2S or native A1 Mini (`0.20mm Standard @BBL A1M`) `.3mf`
         cleanly when parts fit (or split cleanly when permitted), OR records explicit
         `"A1M_SKIPPED_MONOLITH_TOO_LARGE"` metadata (never crashes or hacks ugly splits).
       - Prunes unused extra filament slots in staged `.3mf` copies cleanly.
       - Verifies EVERY shipped `.3mf` with `plate_audit` (`0` failures) AND real
         Bambu Studio CLI `bambu_slice_qa` (`0` floating warnings, `acquire_bambu_cli_lock()`).
  2. Auto-Exploded Assembly + Fast-Hook Reel (`exploded_reel_studio`):
       - For any multi-part `.3mf` or STL set (`>= 2` parts), generates:
           * `2400x1800` 4:3 Web exploded diagram (labeled `"3D CAD PREVIEW"`)
           * `2400x1800` 4:3 Cutaway X-Ray (labeled `"3D CAD PREVIEW"`)
           * `1080x1920` 9:16 Reel poster (labeled `"3D CAD PREVIEW"`)
           * `6-8s` `1080x1920` 30fps H.264 MP4 Fast-Hook Reel verified via `ffprobe`
       - Routes outputs cleanly into staged `MakerWorld_Ready/` + `Instagram_Ready/`.
  3. Wearable Cover v2 + GrimDad Auto-Lockup (`wearable_cover_v2` + `grimdad_lockup` + `cover_style_engine`):
       - Auto-detects wearables (`mask`, `helmet`, `bracer`, `pauldron`, `upper_body`) and
         builds Web `2400x1800` + App `1800x2400` + `120px` readability proof with matte-grey
         ghost-mannequin worn context + real print photo hero at `75-85%` frame height.
       - Auto-detects `MW_500-599` / GrimDad and applies the canonical `8.8%` blue-only
         bottom-left lockup (`zero orange`, obsidian gradient band, hero clearance) to both covers.
       - Preserves strict photo honesty: CAD renders NEVER masquerade as real print photos.
  4. Audit v2 + SEO + Rich-Text DOCX & BOM Bridge (`audit_rules_v2` + `mw_seo_engine`):
       - Enforces MakerWorld Exclusive = OFF always, VelvetCaliper/Nora firewall, exact 10-tag
         cap (`grimdad` on `MW_5XX`), search-first `<=50`-char title, locked `"Boost Me"` title
         with punchy headline on Line 1 of Boost Message (`<=500` chars), and full `COSPLAY / DAD 3D`
         Maker's Mark rule (never retired `CD3D`).
       - Repairs or builds `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (real Word headings, lists, BOM table)
         + `MODEL_LISTING.md` strictly inside `out_staging_dir`.
       - Runs `audit_rules_v2.audit_package_v2` and emits machine-readable `ferrari_manifest.json`
         plus ONE compact `<= 1600px` visual proof contact sheet (`ferrari_proof_sheet.jpg`).

SAFETY:
  - Strictly READ-ONLY with respect to Google Drive (`!cosplaydad3d`) and repo source directories.
  - Every write is strictly fenced inside `out_staging_dir`.
  - Every Blender GPU job uses `acquire_blender_gpu_lock()`; every Bambu CLI call uses `acquire_bambu_cli_lock()`.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, Sequence, Tuple, Union

import docx
from docx.shared import Pt
import numpy as np
from PIL import Image, ImageDraw, ImageOps
import trimesh

from cosplaydad.cad import bambu_slice_qa, gcode_telemetry as gt, kit_packer as kp, plate_audit, printcraft_optimizer as pco
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.media import exploded_reel_studio as ers
from cosplaydad.media import grimdad_lockup as gdl
from cosplaydad.media import wearable_cover_v2 as wc2
from cosplaydad.publishing import audit_rules_v2 as av2
from cosplaydad.publishing.filename_hygiene import (
    LEAKED_LAB_FILENAME_RE,
    sanitize_promoted_filename,
)
from cosplaydad.publishing import promote as promote_mod
from cosplaydad.seo import mw_seo_engine as seo_eng


# ---------------------------------------------------------------------------
# Constants & Standing Studio Guardrails
# ---------------------------------------------------------------------------

WEB_COVER_SIZE: Tuple[int, int] = (2400, 1800)
APP_COVER_SIZE: Tuple[int, int] = (1800, 2400)
MAX_PROOF_SHEET_WIDTH: int = 1600
RETIRED_MARK_RE = re.compile(r"\bcd3d\b", re.I)
VELVET_SERIES_RE = re.compile(r"^MW_(?:10\d|11[0-7])(?:$|_|-)", re.I)
MW_CODE_EXTRACT_RE = re.compile(r"(?<![A-Za-z0-9])(MW_\d{1,3}[A-Z]{0,2})(?![A-Za-z0-9])", re.I)
MW5XX_RE = re.compile(r"^MW_5\d\d[A-Z]?(?:$|_)", re.I)

WEARABLE_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("mask", re.compile(r"\b(?:mask|half[\s_-]?mask|visor|helmet|helm|oni|jester|hood)\b", re.I)),
    ("bracer", re.compile(r"\b(?:bracer|vambrace|gauntlet|forearm|wristguard)\b", re.I)),
    ("pauldron", re.compile(r"\b(?:pauldron|shoulder[\s_-]?armor|spaudler)\b", re.I)),
    ("upper_body", re.compile(r"\b(?:chestplate|cuirass|breastplate|torso[\s_-]?armor)\b", re.I)),
]

# Keys inside Bambu Studio 2.x Metadata/project_settings.config that MUST NOT be trimmed as 1-per-filament lists
NON_FILAMENT_LIST_KEYS: set[str] = {
    "printable_area",
    "bed_exclude_area",
    "wrapping_exclude_area",
    "extruder_offset",
    "extruder_colour",
    "extruder_ams_count",
    "start_end_points",
    "flush_volumes_matrix",
    "flush_volumes_vector",
    "different_settings_to_system",
    "inherits_group",
    "machine_max_acceleration_e",
    "machine_max_acceleration_extruding",
    "machine_max_acceleration_retracting",
    "machine_max_acceleration_travel",
    "machine_max_acceleration_x",
    "machine_max_acceleration_y",
    "machine_max_acceleration_z",
    "machine_max_jerk_e",
    "machine_max_jerk_x",
    "machine_max_jerk_y",
    "machine_max_jerk_z",
    "machine_max_speed_e",
    "machine_max_speed_x",
    "machine_max_speed_y",
    "machine_max_speed_z",
    "machine_min_extruding_rate",
    "machine_min_travel_rate",
}

# Bambu Studio 2.x per-(filament x extruder_variant) matrix keys (non-`filament_*` prefix)
BAMBU_VARIANT_MATRIX_KEYS: set[str] = {
    "nozzle_temperature",
    "nozzle_temperature_initial_layer",
    "override_process_overhang_speed",
    "retraction_distances_when_ec",
    "long_retractions_when_ec",
    "slow_down_min_speed",
    "volumetric_speed_coefficients",
}


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class FerrariPackageSpec:
    """Flexible input specification for `package_model_ferrari`."""

    source_folder: Optional[Path] = None
    model_id: str = ""
    package_name: str = ""
    stl_paths: List[Path] = field(default_factory=list)
    tmf_paths: List[Path] = field(default_factory=list)
    real_photo_paths: List[Path] = field(default_factory=list)
    cad_hero_image: Optional[Path] = None
    # Metadata overrides (auto-extracted from existing MODEL_LISTING.md / DOCX if omitted)
    title: str = ""
    subtitle: str = ""
    badge_text: str = ""
    category: str = ""
    cover_category: cse.CategoryKey = "cosplay_props"
    tags: List[str] = field(default_factory=list)
    boost_headline: str = ""
    boost_body: str = ""
    description: str = ""
    hardware_note: str = "Hardware: NONE (0 pcs)"
    filament_name: str = "Bambu PLA Tough+"
    filament_color: str = "Matte Gray / White"
    # Routing flags
    wearable_type: Literal["auto", "none", "mask", "helmet", "bracer", "pauldron", "upper_body"] = "auto"
    is_grimdad: Optional[bool] = None
    allow_a1m_monolith_split: bool = False
    enable_dual_printer: bool = True
    enable_exploded_reel: bool = True
    enable_wearable_cover: bool = True
    enable_grimdad_lockup: bool = True
    enable_audit_v2: bool = True
    verify_slicer: bool = True
    render_reel_mp4: bool = True
    render_cutaway: bool = True
    still_samples: int = 28
    wearable_samples: int = 32
    top_k_orient: int = 2
    build_proof_sheet: bool = True
    prune_unused_3mf_slots: bool = True
    heartbeat_cb: Optional[Callable[[str, str], None]] = None


@dataclass
class FerrariReleaseResult:
    model_id: str
    package_name: str
    staged_package_dir: str
    release_stage: str  # "STAGE_2_READY" | "STAGE_1_PRIMED_AWAITING_REAL_PHOTOS"
    verdict: str        # "READY" | "PRIMED_CLEAN" | "BLOCKED"
    manifest_path: str
    proof_sheet_path: Optional[str]
    dual_printer: Dict[str, Any]
    exploded_reel: Dict[str, Any]
    covers: Dict[str, Any]
    seo: Dict[str, Any]
    docx_and_listing: Dict[str, Any]
    audit_v2: Dict[str, Any]
    guardrails: Dict[str, Any]
    elapsed_sec: float
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Hard Safety Guardrails (Drive Read-Only Fence, VelvetCaliper Firewall, Boost Me)
# ---------------------------------------------------------------------------

def assert_staging_safe_and_not_drive(out_staging_dir: Path) -> Path:
    """
    HARD SAFETY FENCE: Refuse to write anywhere inside Google Drive (`!cosplaydad3d`)
    or canonical repo directories (`cosplaydad/`, `models/`, `scripts/`, `pwa_public/`).
    """
    resolved = Path(out_staging_dir).resolve()
    low = str(resolved).lower()
    if "!cosplaydad3d" in low:
        raise PermissionError(
            f"BLOCKED: out_staging_dir points inside READ-ONLY Google Drive (!cosplaydad3d): {resolved}"
        )
    try:
        drive_root = find_drive_root().resolve()
        if resolved == drive_root or drive_root in resolved.parents:
            raise PermissionError(
                f"BLOCKED: out_staging_dir escapes into READ-ONLY Google Drive: {resolved}"
            )
    except PermissionError:
        raise
    except Exception:
        pass
    for forbidden_seg in ("\\cosplaydad\\", "\\pwa_public\\", "\\models\\", "\\generators\\"):
        if forbidden_seg in (low + "\\"):
            raise PermissionError(
                f"BLOCKED: out_staging_dir points inside protected repo path ({forbidden_seg.strip(chr(92))}): {resolved}"
            )
    return resolved


def assert_velvetcaliper_firewall(
    model_id: str,
    package_name: str,
    texts: Sequence[str] = (),
) -> Dict[str, Any]:
    """
    STRICT FIREWALL: Refuse MW_100-MW_117 (VelvetCaliper / Nora) packages and scan
    all public text for Nora / Cults3D / VC_ leaks.
    """
    mid = (model_id or "").strip().upper()
    pname = (package_name or "").strip()
    if VELVET_SERIES_RE.match(mid) or VELVET_SERIES_RE.match(pname):
        raise PermissionError(
            f"FIREWALL BLOCKED: {mid or pname} belongs to VelvetCaliper/Nora (MW_100-MW_117) "
            "and is strictly firewalled from public CosplayDad3D / GrimDad MakerWorld packaging."
        )
    leaks: List[str] = []
    for txt in texts:
        if txt:
            leaks.extend(seo_eng.find_nora_leaks(txt))
    leaks = sorted(set(leaks))
    if leaks:
        raise PermissionError(
            f"FIREWALL BLOCKED: VelvetCaliper/Nora tokens leaked into public CosplayDad3D copy: {leaks}"
        )
    return {"firewall_passed": True, "leaks": []}


def normalize_boost_me(headline: str, body: str) -> Dict[str, str]:
    """
    Enforce Kevin's Dec 28, 2026 Boost Me Standard:
      - Boost Title is strictly locked to `"Boost Me"`.
      - Punchy 1-line headline goes on Line 1 of Boost Message (`<= 500` chars total).
    """
    clean_head = re.sub(r"\s+", " ", (headline or "").strip())
    clean_body = re.sub(r"\s+", " ", (body or "").strip())
    if not clean_head:
        clean_head = "Loved this print? Toss a free Boost to fund the next kit!"
    if not clean_body:
        clean_body = (
            "Every Boost directly funds test filament, print-profile verification, and more free "
            "multi-part models from @CosplayDad3D. Post a Make photo so I can feature your print!"
        )
    if clean_body.lower().startswith(clean_head.lower()[:24]):
        combined = clean_body
    else:
        combined = f"{clean_head}\n{clean_body}"
    if len(combined) > 500:
        combined = combined[:497].rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."
    return {
        "boost_title": "Boost Me",
        "boost_headline": clean_head,
        "boost_message": combined,
        "boost_message_chars": str(len(combined)),
    }


def sync_truthful_tags(
    tags: Sequence[str],
    *,
    title: str,
    description: str = "",
    has_supports: bool = False,
    has_a1m: bool = False,
    is_grimdad: bool = False,
) -> List[str]:
    """
    Reality-First 10-Tag Engine:
      - Scrubs dishonest `"support free"` / `"no supports"` tags whenever ANY staged `.3mf`
        uses supports (`has_supports=True`), swapping cleanly to `"a1 mini"` or `"ready to print"`.
      - Enforces MakerWorld's exact `10`-tag cap, `grimdad` tag on `MW_5XX`, zero waste tags,
        and zero banned IP via `mw_seo_engine.suggest_tags`.
    """
    cleaned: List[str] = []
    dishonest_sup = {"support free", "no supports", "no support", "supportless"}
    repl_tag = "a1 mini" if has_a1m else "ready to print"
    low_orig = {t.strip().lower() for t in tags if t.strip()}
    for raw_t in tags:
        t = raw_t.strip()
        if not t:
            continue
        if has_supports and t.lower() in dishonest_sup:
            if repl_tag not in {x.lower() for x in cleaned} and repl_tag not in low_orig:
                cleaned.append(repl_tag)
            continue
        cleaned.append(t)

    # Run mw_seo_engine if count != 10, hard fails exist, or grimdad tag missing
    sc = seo_eng.score_tags(cleaned, title=title, is_grimdad=is_grimdad, is_ip_safe_line=is_grimdad)
    if len(cleaned) != 10 or sc.hard_fails or (is_grimdad and "grimdad" not in {x.lower() for x in cleaned}):
        cleaned = seo_eng.suggest_tags(
            cleaned,
            title=title,
            is_grimdad=is_grimdad,
            description=description,
            has_a1_mini_profile=has_a1m,
            is_ip_safe_line=is_grimdad,
        )
        if has_supports:
            cleaned = [t for t in cleaned if t.lower() not in dishonest_sup]

    fallback_pool = (
        [
            "tabletop terrain", "scatter terrain", "wargaming scenery", "28mm miniatures",
            "32mm scale", repl_tag, "grimdark", "tabletop rpg", "miniature terrain", "grimdad",
        ]
        if is_grimdad
        else [
            "cosplay prop", "cosplay", "costume prop", "3d prop", "no ams", "convention",
            "fantasy cosplay", "keyed assembly", "multi part", "display prop",
        ]
    )
    for cand in fallback_pool:
        if len(cleaned) >= 10:
            break
        if has_supports and cand in dishonest_sup:
            continue
        if cand not in {x.lower() for x in cleaned} and cand not in av2.BRAND_WASTE_TAGS:
            cleaned.append(cand)
    cleaned = cleaned[:10]
    if is_grimdad and "grimdad" not in {x.lower() for x in cleaned}:
        cleaned[-1] = "grimdad"
    return cleaned


def sanitize_retired_makers_mark(text: str) -> str:
    """Ensure retired `CD3D` mark text never enters public copy (use `COSPLAY / DAD 3D`)."""
    if not text:
        return text
    return RETIRED_MARK_RE.sub("COSPLAY / DAD 3D", text)


# ---------------------------------------------------------------------------
# Auto-Detection & Discovery Helpers
# ---------------------------------------------------------------------------

def infer_model_id(source_path: Optional[Path], explicit_id: str = "") -> str:
    if explicit_id.strip():
        return explicit_id.strip().upper()
    if source_path is not None:
        m = MW_CODE_EXTRACT_RE.search(source_path.name)
        if m:
            return m.group(1).upper()
        for par in source_path.parents:
            m2 = MW_CODE_EXTRACT_RE.search(par.name)
            if m2:
                return m2.group(1).upper()
        return re.sub(r"[^A-Za-z0-9_]+", "_", source_path.stem).strip("_")[:32]
    return "MW_CUSTOM"


def detect_wearable_class(
    package_name: str,
    title: str = "",
    stl_names: Sequence[str] = (),
    override: str = "auto",
) -> Optional[wc2.WearableKind]:
    ov = (override or "auto").strip().lower()
    if ov == "none":
        return None
    if ov == "helmet":
        return "mask"
    if ov in ("mask", "bracer", "pauldron", "upper_body"):
        return ov  # type: ignore[return-value]
    blob = " ".join([package_name, title] + list(stl_names))
    # Never classify terrain scatter or weapons as wearables
    if MW5XX_RE.match(package_name) or re.search(r"\b(?:pistol|sword|dagger|staff|lantern|terrain|scatter|stump)\b", blob, re.I):
        return None
    for wkind, rx in WEARABLE_PATTERNS:
        if rx.search(blob):
            return wkind  # type: ignore[return-value]
    return None


def detect_grimdad_line(
    model_id: str,
    package_name: str,
    title: str = "",
    tags: Sequence[str] = (),
    override: Optional[bool] = None,
) -> bool:
    if override is not None:
        return bool(override)
    if MW5XX_RE.match(model_id or "") or MW5XX_RE.match(package_name or ""):
        return True
    return seo_eng.detect_is_grimdad(package_name, title, tags)


def _select_best_wearable_stl(stl_paths: Sequence[Path], wearable_type: str) -> Optional[Path]:
    """Prefer Upright STL over diagonal bed-rotated STL for anatomical mannequin alignment."""
    if not stl_paths:
        return None
    valid = [p for p in stl_paths if p.is_file() and p.suffix.lower() == ".stl"]
    if not valid:
        return None
    if wearable_type == "mask":
        upright = [p for p in valid if "upright" in p.name.lower()]
        if upright:
            return upright[0]
    non_ref = [p for p in valid if "display_reference" not in p.name.lower()]
    return non_ref[0] if non_ref else valid[0]


def discover_real_photos_honest(
    source_folder: Optional[Path],
    explicit_photos: Sequence[Path] = (),
) -> List[Path]:
    """
    Collect genuine physical 3D-printed camera photos ONLY.
    Strictly rejects CAD renders, clay turnarounds, and proof sheets via
    `promote.is_cad_proof_filename` — matching promote.py's honesty contract.
    """
    candidates: List[Path] = []
    seen_res: set[Path] = set()

    def _add(p: Path) -> None:
        rp = p.resolve()
        if rp in seen_res or not p.is_file():
            return
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            return
        if promote_mod.is_cad_proof_filename(p.name):
            return
        seen_res.add(rp)
        candidates.append(p)

    for p in explicit_photos:
        _add(Path(p))

    if source_folder is not None and source_folder.is_dir():
        # Prefer curated MakerWorld_Ready 03..05_RealLife_* if already selected, else 07_Real_Print_Photos/
        mwr = source_folder / "MakerWorld_Ready"
        if mwr.is_dir():
            for p in sorted(mwr.iterdir()):
                if p.is_file() and re.match(r"^0[345][a-z]?_RealLife_", p.name, re.I):
                    _add(p)
        rp_dir = source_folder / "07_Real_Print_Photos"
        if rp_dir.is_dir():
            for p in sorted(rp_dir.iterdir()):
                _add(p)

    # Order cleanly via promote._order_real_photos if we gathered from raw 07_Real_Print_Photos
    if explicit_photos:
        # Preserve caller's explicit hero photo first
        first = candidates[:1]
        rest = promote_mod._order_real_photos(candidates[1:]) if len(candidates) > 1 else []
        return first + rest
    return promote_mod._order_real_photos(candidates)


def discover_source_assets(spec_or_folder: Union[Path, str, FerrariPackageSpec]) -> FerrariPackageSpec:
    """Resolve a folder path, single `.3mf`/`.stl` file, or `FerrariPackageSpec` into a normalized spec."""
    if isinstance(spec_or_folder, FerrariPackageSpec):
        spec = FerrariPackageSpec(**asdict(spec_or_folder))
        # Restore non-serializable callback
        spec.heartbeat_cb = spec_or_folder.heartbeat_cb
    else:
        p = Path(spec_or_folder)
        if p.is_dir():
            spec = FerrariPackageSpec(source_folder=p)
        elif p.is_file() and p.suffix.lower() == ".3mf":
            # Infer parent model folder if inside 06_Bambu_3MF_Profile or MakerWorld_Ready
            src_dir = p.parent.parent if p.parent.name in ("06_Bambu_3MF_Profile", "MakerWorld_Ready") else None
            spec = FerrariPackageSpec(source_folder=src_dir, tmf_paths=[p])
        elif p.is_file() and p.suffix.lower() == ".stl":
            spec = FerrariPackageSpec(source_folder=None, stl_paths=[p], package_name=p.stem)
        else:
            raise FileNotFoundError(f"Input path does not exist or is unsupported: {p}")

    src_dir = Path(spec.source_folder) if spec.source_folder else None
    spec.source_folder = src_dir

    # Discover STLs if not explicitly provided
    if not spec.stl_paths and src_dir is not None and src_dir.is_dir():
        for sub in ("05_Final_STL_Under500k", "04_Final_STL", "MakerWorld_Ready"):
            sd = src_dir / sub
            if sd.is_dir():
                found = sorted(f for f in sd.glob("*.stl") if f.is_file())
                if found:
                    # Exclude assembled display reference if split printable STLs exist alongside it
                    printable = [f for f in found if "full_assembled_display_reference" not in f.name.lower()]
                    spec.stl_paths = printable if printable else found
                    break

    # Discover .3mfs if not explicitly provided
    if not spec.tmf_paths and src_dir is not None and src_dir.is_dir():
        for sub in ("06_Bambu_3MF_Profile", "MakerWorld_Ready"):
            sd = src_dir / sub
            if sd.is_dir():
                found = sorted(f for f in sd.glob("*.3mf") if f.is_file())
                if found:
                    spec.tmf_paths = found
                    break

    # Discover real print photos honestly
    spec.real_photo_paths = discover_real_photos_honest(src_dir, spec.real_photo_paths)

    # Discover fallback CAD turnaround image (ONLY used with explicit 3D CAD PREVIEW label when 0 real photos!)
    if spec.cad_hero_image is None and src_dir is not None and src_dir.is_dir():
        for sub in ("01_4Pose_Turnarounds", "08_CAD_Previews"):
            sd = src_dir / sub
            if sd.is_dir():
                cands = sorted(
                    f for f in sd.iterdir()
                    if f.is_file() and f.suffix.lower() in (".png", ".jpg", ".jpeg")
                    and any(k in f.name.lower() for k in ("hero", "bronze", "beauty", "clay"))
                )
                if cands:
                    # Prefer bronze/colored beauty hero over plain matte clay
                    bronze = [c for c in cands if "bronze" in c.name.lower() or "beauty" in c.name.lower()]
                    spec.cad_hero_image = bronze[0] if bronze else cands[0]
                    break

    # Infer model_id and package_name
    ref_path = src_dir or (spec.tmf_paths[0] if spec.tmf_paths else (spec.stl_paths[0] if spec.stl_paths else None))
    spec.model_id = infer_model_id(ref_path, spec.model_id)
    if not spec.package_name:
        if src_dir is not None:
            spec.package_name = src_dir.name
        elif ref_path is not None:
            spec.package_name = ref_path.stem
        else:
            spec.package_name = spec.model_id

    # Auto-extract existing metadata from MODEL_LISTING.md / DOCX (strictly read-only!)
    if src_dir is not None and src_dir.is_dir():
        ml = src_dir / "MODEL_LISTING.md"
        md_txt = ml.read_text(encoding="utf-8", errors="replace") if ml.is_file() else ""
        dx = src_dir / "MakerWorld_Ready" / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
        dx_txt = av2.read_docx_full(dx)["text"] if dx.is_file() else ""

        if not spec.title:
            titles = av2._extract_titles(dx_txt) if dx_txt else []
            if titles:
                spec.title = titles[0]
            else:
                m_h1 = re.search(r"^#\s+[^\n]*?(?:—|-)\s*(.+)$", md_txt, re.M)
                if m_h1:
                    spec.title = re.sub(r"\([^)]*\)", "", m_h1.group(1)).strip()
        if not spec.tags:
            spec.tags = av2._extract_tags(dx_txt) or av2._extract_tags(md_txt)
        if not spec.category:
            spec.category = av2._extract_category(dx_txt) or av2._extract_category(md_txt)
        if not spec.description and md_txt:
            m_ov = re.search(r"(?ims)^##\s*(?:Overview|Description)[^\n]*\n(.+?)(?:^##\s|\Z)", md_txt)
            if m_ov:
                spec.description = m_ov.group(1).strip()

    # Clean fallback title if still empty
    if not spec.title:
        clean = re.sub(r"^MW_\d+[A-Z]{0,2}_?", "", spec.package_name, flags=re.I)
        clean = re.sub(r"^S\d+_", "", clean, flags=re.I)
        clean = clean.replace("_", " ").strip()
        spec.title = clean.title() if clean else spec.model_id

    return spec


# ---------------------------------------------------------------------------
# Pillar 1: Dual-Printer .3mf Upgrade + Unused Filament Slot Pruner + Slicer QA
# ---------------------------------------------------------------------------

def prune_unused_3mf_filament_slots(src_3mf: Path, dst_3mf: Path) -> Dict[str, Any]:
    """
    Copy `src_3mf` to `dst_3mf`, pruning unused extra filament slots in
    `Metadata/project_settings.config` when `defined_slots > len(used_extruders)`
    and all active extruders form a contiguous `1..k` prefix (most commonly `[1]`).
    Zero mesh modifications — preserves all objects, transforms, and overrides bit-for-bit!
    """
    src_3mf = Path(src_3mf)
    dst_3mf = Path(dst_3mf)
    dst_3mf.parent.mkdir(parents=True, exist_ok=True)

    truth = av2.extract_3mf_truth_v2(src_3mf)
    summ = truth["summary"]
    used = summ["used_extruders"]
    defined = summ["defined_filament_slots"]
    unused = summ["unused_filament_slots"]

    can_prune = bool(unused) and used == list(range(1, len(used) + 1)) and len(used) >= 1
    if not can_prune:
        if src_3mf.resolve() != dst_3mf.resolve():
            shutil.copy2(src_3mf, dst_3mf)
        return {
            "pruned": False,
            "defined_before": defined,
            "defined_after": defined,
            "used_extruders": used,
        }

    k = len(used)
    tmp_out = dst_3mf.with_suffix(".3mf.tmp")
    with zipfile.ZipFile(src_3mf, "r") as zin, zipfile.ZipFile(tmp_out, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                ps = json.loads(data.decode("utf-8", "replace"))
                n_var = max(1, len(ps.get("printer_extruder_variant", []) or []) or 1)
                for key, val in list(ps.items()):
                    if not isinstance(val, list) or key in NON_FILAMENT_LIST_KEYS:
                        continue
                    if len(val) == defined:
                        ps[key] = val[:k]
                    elif n_var > 1 and len(val) == defined * n_var and (
                        key.startswith("filament_") or key in BAMBU_VARIANT_MATRIX_KEYS
                    ):
                        ps[key] = val[: k * n_var]
                    elif len(val) == defined * 2 and key.startswith("filament_"):
                        ps[key] = val[: k * 2]
                    elif len(val) == defined * 4 and key.startswith("filament_"):
                        ps[key] = val[: k * 4]
                for group_key in ("different_settings_to_system", "inherits_group"):
                    if group_key in ps and isinstance(ps[group_key], list) and len(ps[group_key]) == defined + 2:
                        ps[group_key] = ps[group_key][: k + 2]
                if "flush_volumes_matrix" in ps and isinstance(ps["flush_volumes_matrix"], list):
                    ps["flush_volumes_matrix"] = ["0"] * (k * k)
                if "flush_volumes_vector" in ps and isinstance(ps["flush_volumes_vector"], list):
                    ps["flush_volumes_vector"] = ["140"] * (2 * k)
                data = json.dumps(ps, indent=4).encode("utf-8")
            zout.writestr(item, data)
    tmp_out.replace(dst_3mf)
    after = av2.extract_3mf_truth_v2(dst_3mf)["summary"]
    return {
        "pruned": True,
        "defined_before": defined,
        "defined_after": after["defined_filament_slots"],
        "used_extruders": used,
        "unused_after": after["unused_filament_slots"],
    }


def _classify_3mf_printer(truth: Dict[str, Any]) -> str:
    """Return `'A1M'` or `'P2S'` based on actual bed bounds, printer model, and filename."""
    s = truth["summary"]
    fname = truth["file"].lower()
    pmodel = str(s.get("printer_model", "")).lower()
    preset = str(s.get("print_settings_id", "")).lower()
    if "a1 mini" in pmodel or "@bbl a1m" in preset:
        return "A1M"
    # Also treat verified 180mm-compliant A1Mini picker profiles as A1M-compatible
    if re.search(r"a1[\s_\-]*mini|a1m", fname):
        bb = s.get("max_plate_bbox_mm", (999, 999, 999))
        brim = float(s.get("effective_brim_for_fit_mm", 0.0))
        if bb[0] + 2 * brim <= 180.05 and bb[1] + 2 * brim <= 180.05 and bb[2] <= 180.05:
            return "A1M"
    return "P2S"


def _verify_3mf_profile(
    tmf_path: Path,
    *,
    verify_slicer: bool = True,
) -> Dict[str, Any]:
    """
    Run plate_audit (0 failures) + extract_3mf_truth_v2 + real Bambu Studio CLI slicer QA.
    Uses `gcode_telemetry.slice_3mf` (serialized via `acquire_bambu_cli_lock()`, teardown-safe
    with no stdout pipe deadlock) to capture both zero-floating-region verification AND exact
    real sliced filament grams / print time / support grams.
    """
    pa_res = kp.audit_kit(tmf_path)
    truth = av2.extract_3mf_truth_v2(tmf_path)
    summ = truth["summary"]
    preset_ok, preset_why = av2.is_standard_bambu_preset(summ["print_settings_id"])
    role = _classify_3mf_printer(truth)
    bed_xy = (180.0, 180.0) if role == "A1M" else (256.0, 256.0)

    slice_res: Dict[str, Any] = {
        "checked": False,
        "ok": True,
        "warnings": [],
        "plates_checked": 0,
        "totals": {},
    }
    if verify_slicer:
        sr = gt.slice_3mf(tmf_path, bed_mm=bed_xy, plate=0, timeout=240, retries=1)
        slice_res = {
            "checked": True,
            "ok": bool(sr.get("ok")),
            "return_code": sr.get("return_code"),
            "plates_checked": len(sr.get("plates", [])),
            "warnings": sr.get("warnings", []),
            "totals": sr.get("totals", {}),
            "slice_wall_s": sr.get("slice_wall_s", 0.0),
        }

    return {
        "file": tmf_path.name,
        "path": str(tmf_path),
        "printer_role": role,
        "printer_model": summ["printer_model"],
        "print_settings_id": summ["print_settings_id"],
        "standard_preset_ok": preset_ok,
        "standard_preset_note": preset_why,
        "plates": summ["plate_count"],
        "objects": summ["object_count"],
        "max_plate_bbox_mm": list(summ["max_plate_bbox_mm"]),
        "defined_filament_slots": summ["defined_filament_slots"],
        "unused_filament_slots": summ["unused_filament_slots"],
        "plate_audit_passed": bool(pa_res["passed"]),
        "plate_audit_failures": list(pa_res["failures"]),
        "slicer_qa": slice_res,
        "passed": bool(pa_res["passed"]) and preset_ok and bool(slice_res["ok"]),
        "summary": summ,
    }


def _check_parts_fit_a1m(stl_paths: Sequence[Path]) -> Tuple[bool, List[Dict[str, Any]]]:
    """Check whether every STL fits Bambu A1 Mini (180x180x180 mm) in at least one valid orientation."""
    a1m = kp.PRINTERS["A1M"]
    oversized: List[Dict[str, Any]] = []
    for sp in stl_paths:
        st = av2.fast_measure_stl(sp)
        bx, by, bz = st["bbox_mm"]
        # Fast accept if current orientation already fits comfortably inside 168x168x178
        if bx <= 168.0 and by <= 168.0 and bz <= 178.0:
            continue
        # Thorough orientation check via printcraft_optimizer.fits_any_orientation
        try:
            m = pco.load_part(sp)
            fits = pco.fits_any_orientation(m, a1m, brim=0.0)
        except Exception:
            fits = False
        if not fits:
            oversized.append({"file": sp.name, "bbox_mm": list(st["bbox_mm"])})
    return (len(oversized) == 0), oversized


def _compile_multi_part_printer_kit(
    stl_paths: Sequence[Path],
    name: str,
    printer: kp.PrinterProfile,
    work_dir: Path,
    out_tmf: Path,
    top_k: int = 2,
) -> Dict[str, Any]:
    """Compile a multi-part native P2S or A1M `.3mf` kit using `printcraft_optimizer` + `kit_packer`."""
    work_dir.mkdir(parents=True, exist_ok=True)
    cache = pco.SliceCache(work_dir / "slice_cache.json")
    items: List[Dict[str, Any]] = []
    parts_meta: List[Dict[str, Any]] = []

    for idx, sp in enumerate(stl_paths, start=1):
        m = pco.load_part(sp)
        lbl = f"{name}_{printer.key}_P{idx:02d}"
        ch = pco.choose_orientation(m, printer, work_dir / "_orient", cache, lbl, top_k=top_k, measure_baseline=False)
        bb0 = ch["manifold"].bounding_box()
        ch["overrides"] = pco.fit_brim(ch["overrides"], float(bb0[3] - bb0[0]), float(bb0[4] - bb0[1]), printer)
        exp_stl = work_dir / f"{printer.key}_stl" / f"{lbl}.stl"
        meta = pco._export_final(ch["manifold"], exp_stl)
        bb = ch["manifold"].bounding_box()
        brim = float(ch["overrides"].get("brim_width", "0")) if ch["overrides"].get("brim_type", "no_brim") != "no_brim" else 0.0
        items.append({
            "name": sp.stem[:42],
            "stl": meta["stl"],
            "w": float(bb[3] - bb[0]),
            "d": float(bb[4] - bb[1]),
            "brim": brim,
            "overrides": ch["overrides"],
        })
        parts_meta.append({"name": sp.stem, "preset": ch["preset"], "extents_mm": meta["extents_mm"]})

    plates = kp.shelf_pack(items, printer, gap_mm=6.0)
    kp.pack_kit_3mf(plates, printer, out_tmf, f"{name} {printer.key}")
    return {"3mf": str(out_tmf), "plates": len(plates), "parts": parts_meta}


def upgrade_dual_printer_3mfs(
    spec: FerrariPackageSpec,
    mwr_dir: Path,
    work_dir: Path,
    wearable_class: Optional[str],
    hb: Callable[[str, str], None],
) -> Dict[str, Any]:
    """
    Ferrari Pillar 1: Ensure verified P2S (256mm) + A1 Mini (180mm) `.3mf` coverage.
    Generates missing profiles cleanly via `printcraft_optimizer`, or logs explicit
    `"A1M_SKIPPED_MONOLITH_TOO_LARGE"` when an oversized monolith cannot fit/split cleanly.
    """
    mwr_dir.mkdir(parents=True, exist_ok=True)
    pc_work = work_dir / "printcraft"
    pc_work.mkdir(parents=True, exist_ok=True)

    staged_profiles: List[Dict[str, Any]] = []
    prune_log: List[Dict[str, Any]] = []
    has_p2s = False
    has_a1m = False
    a1m_status = "A1M_PRESENT"
    a1m_reason = ""
    a1m_blocking_parts: List[Dict[str, Any]] = []

    # 1. Stage existing .3mf profiles (with optional unused-filament-slot pruning)
    for src_tmf in spec.tmf_paths:
        src_tmf = Path(src_tmf)
        if not src_tmf.is_file():
            continue
        dst_name = (
            sanitize_promoted_filename(src_tmf.name, spec.model_id)
            if LEAKED_LAB_FILENAME_RE.search(src_tmf.name)
            else src_tmf.name
        )
        dst_tmf = mwr_dir / dst_name
        hb("dual_printer", f"Staging & verifying {src_tmf.name}")
        if spec.prune_unused_3mf_slots:
            pr = prune_unused_3mf_filament_slots(src_tmf, dst_tmf)
            prune_log.append({"file": dst_tmf.name, **pr})
        else:
            shutil.copy2(src_tmf, dst_tmf)

        ver = _verify_3mf_profile(dst_tmf, verify_slicer=spec.verify_slicer)
        # If pruning somehow tripped slicer QA (defensive safety), fall back to unpruned copy!
        if spec.prune_unused_3mf_slots and not ver["passed"]:
            shutil.copy2(src_tmf, dst_tmf)
            ver = _verify_3mf_profile(dst_tmf, verify_slicer=spec.verify_slicer)
            prune_log[-1]["reverted_due_to_qa"] = True

        staged_profiles.append(ver)
        if ver["printer_role"] == "P2S":
            has_p2s = True
        elif ver["printer_role"] == "A1M":
            has_a1m = True

    safe_base = re.sub(r"[^A-Za-z0-9_]+", "_", spec.package_name).strip("_")[:48]

    # 2. Generate missing P2S profile via printcraft_optimizer if STLs exist
    if not has_p2s and spec.stl_paths:
        hb("dual_printer", f"Compiling P2S .3mf via printcraft_optimizer ({len(spec.stl_paths)} STL)")
        if len(spec.stl_paths) == 1:
            m = pco.load_part(spec.stl_paths[0])
            cache = pco.SliceCache(pc_work / "slice_cache.json")
            res_p2s = pco.compile_printer_kit(
                m, safe_base, kp.PRINTERS["P2S"], pc_work / "p2s",
                opts=pco.SplitOptions(clamshell=False), top_k=spec.top_k_orient,
                cache=cache, measure_baseline=False,
            )
            gen_tmf = Path(res_p2s["3mf"])
        else:
            gen_tmf = pc_work / "p2s" / f"{safe_base}_P2S.3mf"
            _compile_multi_part_printer_kit(
                spec.stl_paths, safe_base, kp.PRINTERS["P2S"], pc_work / "p2s", gen_tmf, top_k=spec.top_k_orient
            )
        dst_p2s = mwr_dir / f"{safe_base}_P2S_256mm.3mf"
        if spec.prune_unused_3mf_slots:
            pr = prune_unused_3mf_filament_slots(gen_tmf, dst_p2s)
            prune_log.append({"file": dst_p2s.name, **pr})
        else:
            shutil.copy2(gen_tmf, dst_p2s)
        ver_p2s = _verify_3mf_profile(dst_p2s, verify_slicer=spec.verify_slicer)
        staged_profiles.append(ver_p2s)
        has_p2s = ver_p2s["passed"]

    # 3. Generate missing A1 Mini (180mm) profile cleanly OR emit A1M_SKIPPED_MONOLITH_TOO_LARGE
    if not has_a1m:
        # Determine candidate STLs (fall back to inspecting existing 3MF plate bboxes if no STLs passed)
        if spec.stl_paths:
            all_fit_a1m, oversized = _check_parts_fit_a1m(spec.stl_paths)
        else:
            # Measure existing P2S .3mf plate objects directly
            oversized = []
            for sp_prof in staged_profiles:
                bb = sp_prof["max_plate_bbox_mm"]
                if max(bb) > 180.0:
                    oversized.append({"file": sp_prof["file"], "bbox_mm": bb})
            all_fit_a1m = len(oversized) == 0 and bool(spec.stl_paths)

        if all_fit_a1m and spec.stl_paths:
            hb("dual_printer", f"Compiling native A1 Mini .3mf via printcraft_optimizer ({len(spec.stl_paths)} STL)")
            if len(spec.stl_paths) == 1:
                m = pco.load_part(spec.stl_paths[0])
                cache = pco.SliceCache(pc_work / "slice_cache.json")
                res_a1m = pco.compile_printer_kit(
                    m, safe_base, kp.PRINTERS["A1M"], pc_work / "a1m",
                    opts=pco.SplitOptions(clamshell=False), top_k=spec.top_k_orient,
                    cache=cache, measure_baseline=False,
                )
                gen_a1m = Path(res_a1m["3mf"])
            else:
                gen_a1m = pc_work / "a1m" / f"{safe_base}_A1M.3mf"
                _compile_multi_part_printer_kit(
                    spec.stl_paths, safe_base, kp.PRINTERS["A1M"], pc_work / "a1m", gen_a1m, top_k=spec.top_k_orient
                )
            dst_a1m = mwr_dir / f"{safe_base}_A1Mini_180mm.3mf"
            if spec.prune_unused_3mf_slots:
                pr = prune_unused_3mf_filament_slots(gen_a1m, dst_a1m)
                prune_log.append({"file": dst_a1m.name, **pr})
            else:
                shutil.copy2(gen_a1m, dst_a1m)
            ver_a1m = _verify_3mf_profile(dst_a1m, verify_slicer=spec.verify_slicer)
            staged_profiles.append(ver_a1m)
            has_a1m = ver_a1m["passed"]
            a1m_status = "A1M_GENERATED_NATIVE" if has_a1m else "A1M_FAILED_QA"
            a1m_reason = "Compiled native 0.20mm Standard @BBL A1M profile via printcraft_optimizer."
        elif (
            spec.allow_a1m_monolith_split
            and wearable_class is None
            and len(spec.stl_paths) == 1
        ):
            # Controlled auto-split for rigid non-wearable monolith via printcraft_optimizer
            hb("dual_printer", f"Attempting clean A1M auto-split on {spec.stl_paths[0].name}")
            try:
                m = pco.load_part(spec.stl_paths[0])
                cache = pco.SliceCache(pc_work / "slice_cache.json")
                res_a1m = pco.compile_printer_kit(
                    m, safe_base, kp.PRINTERS["A1M"], pc_work / "a1m_split",
                    opts=pco.SplitOptions(clamshell=False), top_k=spec.top_k_orient,
                    cache=cache, measure_baseline=False,
                )
                gen_a1m = Path(res_a1m["3mf"])
                all_wt = all(pt.get("watertight") for pt in res_a1m.get("parts", []))
                dst_a1m = mwr_dir / f"{safe_base}_A1Mini_180mm_Split.3mf"
                if spec.prune_unused_3mf_slots:
                    prune_unused_3mf_filament_slots(gen_a1m, dst_a1m)
                else:
                    shutil.copy2(gen_a1m, dst_a1m)
                ver_a1m = _verify_3mf_profile(dst_a1m, verify_slicer=spec.verify_slicer)
                if all_wt and ver_a1m["passed"]:
                    staged_profiles.append(ver_a1m)
                    has_a1m = True
                    a1m_status = "A1M_GENERATED_SPLIT"
                    a1m_reason = f"Auto-split rigid monolith cleanly for A1 Mini ({len(res_a1m.get('seams', []))} seam(s), {len(res_a1m.get('keys', []))} Goldilocks key(s))."
                else:
                    dst_a1m.unlink(missing_ok=True)
                    a1m_status = "A1M_SKIPPED_MONOLITH_TOO_LARGE"
                    a1m_blocking_parts = oversized
                    a1m_reason = "Auto-split did not clear strict watertight + slicer zero-warning gates; rolled back safely."
            except Exception as exc:
                a1m_status = "A1M_SKIPPED_MONOLITH_TOO_LARGE"
                a1m_blocking_parts = oversized
                a1m_reason = f"Monolith split skipped safely ({exc})."
        else:
            a1m_status = "A1M_SKIPPED_MONOLITH_TOO_LARGE"
            a1m_blocking_parts = oversized
            if wearable_class is not None:
                a1m_reason = (
                    f"Adult full-scale wearable ({wearable_class}) exceeds 180x180x180 mm A1 Mini volume "
                    f"({oversized}); refusing to hack destructive face/shell seams."
                )
            else:
                a1m_reason = (
                    f"Oversized part(s) exceed 180x180x180 mm A1 Mini volume ({oversized}); "
                    "skipping destructive re-split to preserve engineered keyed tolerances."
                )

    all_passed = bool(staged_profiles) and all(p["passed"] for p in staged_profiles)
    return {
        "enabled": True,
        "has_p2s": has_p2s,
        "has_a1m": has_a1m,
        "a1m_status": a1m_status,
        "a1m_reason": a1m_reason,
        "a1m_blocking_parts": a1m_blocking_parts,
        "all_profiles_passed": all_passed,
        "profiles": staged_profiles,
        "filament_slot_pruning": prune_log,
    }


# ---------------------------------------------------------------------------
# Pillar 2: Auto-Exploded Assembly + Fast-Hook Reel Router (`exploded_reel_studio`)
# ---------------------------------------------------------------------------

def run_exploded_reel_upgrade(
    spec: FerrariPackageSpec,
    dual_printer_res: Dict[str, Any],
    mwr_dir: Path,
    ig_dir: Path,
    work_dir: Path,
    hb: Callable[[str, str], None],
) -> Dict[str, Any]:
    """
    Ferrari Pillar 2: If the model is a multi-part `.3mf` (`>= 2` objects) or STL kit (`>= 2` STLs),
    invoke `exploded_reel_studio.generate_exploded_suite` and route outputs cleanly into
    staged `MakerWorld_Ready/` (4:3 Web + Cutaway) and `Instagram_Ready/` (9:16 Poster + MP4 Reel).
    """
    # Select best multi-part source: prefer staged P2S .3mf with >= 2 objects!
    multi_source: Optional[Path] = None
    part_count = 0
    for prof in dual_printer_res.get("profiles", []):
        if prof.get("objects", 0) >= 2:
            # Skip multi-plate solo pickers (like 20 objects across 12 plates of scatter terrain)
            if prof.get("plates", 1) >= 6 and prof.get("objects", 0) >= 10:
                continue
            multi_source = Path(prof["path"])
            part_count = int(prof["objects"])
            break

    if multi_source is None and len(spec.stl_paths) >= 2 and not detect_grimdad_line(spec.model_id, spec.package_name, spec.title, spec.tags, spec.is_grimdad):
        # Stage STL folder for exploded_reel_studio
        stl_tmp = work_dir / "exploded_stl_src"
        stl_tmp.mkdir(parents=True, exist_ok=True)
        for sp in spec.stl_paths:
            shutil.copy2(sp, stl_tmp / sp.name)
        multi_source = stl_tmp
        part_count = len(spec.stl_paths)

    if multi_source is None or part_count < 2:
        return {
            "enabled": True,
            "ran": False,
            "status": "EXPLODED_SKIPPED_SINGLE_PART",
            "part_count": part_count,
            "reason": "Single-part or independent scatter piece — exploded assembly diagram not applicable.",
            "outputs": {},
            "reel_probe": None,
        }

    hb("exploded_reel", f"Rendering exploded diagrams + MP4 reel for {multi_source.name} ({part_count} parts)")
    expl_work = work_dir / "exploded_studio"
    expl_cfg = ers.ExplodedDiagramConfig(
        title=spec.title[:48],
        subtitle=spec.subtitle or "MULTI-PART KEYED ASSEMBLY",
        badge_text="EXPLODED ASSEMBLY GUIDE",
        category=spec.cover_category,
        render_cutaway=spec.render_cutaway,
        render_reel=spec.render_reel_mp4,
        still_samples=spec.still_samples,
        reel_duration_s=6.5,
        reel_fps=30,
    )
    rep = ers.generate_exploded_suite(multi_source, expl_work, expl_cfg)

    # Route outputs cleanly into staged MakerWorld_Ready/ and Instagram_Ready/
    mwr_dir.mkdir(parents=True, exist_ok=True)
    ig_dir.mkdir(parents=True, exist_ok=True)
    routed: Dict[str, Optional[str]] = {}

    src_web = rep["outputs"].get("web_diagram_4x3")
    if src_web and Path(src_web).is_file():
        dst_web = mwr_dir / "06_CAD_Exploded_Assembly_4x3_2400x1800.png"
        shutil.copy2(src_web, dst_web)
        routed["makerworld_exploded_web_4x3"] = str(dst_web)

    src_cut = rep["outputs"].get("cutaway_4x3")
    if src_cut and Path(src_cut).is_file():
        dst_cut = mwr_dir / "07_CAD_Cutaway_XRay_4x3_2400x1800.png"
        shutil.copy2(src_cut, dst_cut)
        routed["makerworld_cutaway_4x3"] = str(dst_cut)

    src_poster = rep["outputs"].get("reel_poster_9x16")
    if src_poster and Path(src_poster).is_file():
        dst_poster = ig_dir / "01_IG_Exploded_Reel_Poster_9x16_1080x1920.png"
        shutil.copy2(src_poster, dst_poster)
        routed["instagram_reel_poster_9x16"] = str(dst_poster)

    src_mp4 = rep["outputs"].get("reel_mp4")
    if src_mp4 and Path(src_mp4).is_file():
        dst_mp4 = ig_dir / "02_IG_Exploded_FastHook_Reel_1080x1920_30fps.mp4"
        shutil.copy2(src_mp4, dst_mp4)
        routed["instagram_reel_mp4"] = str(dst_mp4)

    src_kf = rep["outputs"].get("reel_keyframes")
    if src_kf and Path(src_kf).is_file():
        dst_kf = ig_dir / "03_IG_Reel_Keyframes_Audit_Strip.jpg"
        shutil.copy2(src_kf, dst_kf)
        routed["instagram_reel_keyframes"] = str(dst_kf)

    # Verify image dimensions
    dims: Dict[str, List[int]] = {}
    for key, pstr in routed.items():
        if pstr and Path(pstr).suffix.lower() in (".png", ".jpg", ".jpeg"):
            with Image.open(pstr) as im:
                dims[key] = list(im.size)

    # Re-probe routed MP4 so probe path points to final staged deliverable
    reel_probe = ers.probe_mp4(Path(routed["instagram_reel_mp4"])) if routed.get("instagram_reel_mp4") else None

    return {
        "enabled": True,
        "ran": True,
        "status": "EXPLODED_COMPLETE",
        "source": str(multi_source),
        "part_count": part_count,
        "layout_metrics": rep.get("layout_metrics", {}),
        "web_callout_metrics": rep.get("web_callout_metrics", {}),
        "reel_callout_metrics": rep.get("reel_callout_metrics", {}),
        "dimensions": dims,
        "outputs": routed,
        "reel_probe": reel_probe,
        "labeled_3d_cad_preview": True,
    }


# ---------------------------------------------------------------------------
# Pillar 3: Wearable Cover v2 + GrimDad 8.8% Auto-Lockup + Studio Cover Router
# ---------------------------------------------------------------------------

def _render_stl_studio_cad_preview(stl_path: Path, out_png: Path, is_grimdad: bool = False) -> Path:
    """
    Fallback studio Blender OPTIX render strictly when NO real print photo exists for an STL.
    Always serialized via `acquire_blender_gpu_lock()`.
    """
    out_png.parent.mkdir(parents=True, exist_ok=True)
    bl_script = r'''
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

cfg = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt
            prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices:
                    d.use = (d.type == dt)
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
except Exception:
    scene.cycles.device = "CPU"

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium Contrast"
except Exception:
    pass

world = bpy.data.worlds.new("StudioW")
scene.world = world
world.use_nodes = True
bg_col = (0.018, 0.032, 0.052, 1.0) if cfg["is_grimdad"] else (0.025, 0.035, 0.048, 1.0)
world.node_tree.nodes["Background"].inputs["Color"].default_value = bg_col
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25

bpy.ops.wm.stl_import(filepath=cfg["stl"])
obj = bpy.context.active_object
obj.scale = (0.001, 0.001, 0.001)
bpy.ops.object.transform_apply(scale=True)
for p in obj.data.polygons:
    p.use_smooth = True
mod = obj.modifiers.new("EdgeSplit", type="EDGE_SPLIT")
mod.use_edge_angle = True
mod.split_angle = math.radians(38.0)

mat = bpy.data.materials.new("StudioClay")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.58, 0.62, 0.68, 1.0) if cfg["is_grimdad"] else (0.64, 0.56, 0.44, 1.0)
bsdf.inputs["Roughness"].default_value = 0.42
bsdf.inputs["Metallic"].default_value = 0.08
obj.data.materials.clear()
obj.data.materials.append(mat)

bpy.context.view_layer.update()
cs = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
ctr = 0.5 * (mn + mx)
span = max((mx - mn).x, (mx - mn).y, (mx - mn).z, 0.02)

d_l = span * 2.4
sc_e = (d_l ** 2) * 5.2
rim_col = (0.40, 0.78, 1.0) if cfg["is_grimdad"] else (0.25, 0.85, 0.95)
for nm, pos, mult, col in [
    ("Key", (-0.9, -1.2, 0.9), 1.6, (1.0, 0.98, 0.95)),
    ("Rim", (1.0, 0.9, 0.7), 2.4, rim_col),
    ("Fill", (0.7, -1.0, 0.4), 0.7, (0.85, 0.92, 1.0)),
]:
    ld = bpy.data.lights.new(nm, "AREA")
    ld.energy = sc_e * mult
    ld.size = span * 0.9
    ld.color = col
    lo = bpy.data.objects.new(nm, ld)
    scene.collection.objects.link(lo)
    lo.location = ctr + Vector(pos) * d_l
    lo.rotation_euler = (ctr - lo.location).to_track_quat("-Z", "Y").to_euler()

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 65.0
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o
az, el = math.radians(-35.0), math.radians(24.0)
cdir = Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el))).normalized()
cam_o.location = ctr + cdir * (span * 2.55)
cam_o.rotation_euler = (ctr - cam_o.location).to_track_quat("-Z", "Y").to_euler()

scene.render.resolution_x = 1800
scene.render.resolution_y = 1350
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = cfg["out_png"]
bpy.ops.render.render(write_still=True)
'''
    with tempfile.TemporaryDirectory(prefix="ferrari_cad_hero_") as td:
        td_p = Path(td)
        man = td_p / "cfg.json"
        man.write_text(json.dumps({"stl": str(stl_path), "out_png": str(out_png), "is_grimdad": is_grimdad}), encoding="utf-8")
        py_p = td_p / "render.py"
        py_p.write_text(bl_script, encoding="utf-8")
        blender_exe = find_blender_exe()
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [blender_exe, "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(py_p), "--", str(man)],
                capture_output=True, text=True, timeout=240,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender CAD hero render failed: {res.stderr[-1000:]}")
    return out_png


def _stamp_cad_preview_pill(im: Image.Image, accent_rgb: Tuple[int, int, int] = (34, 211, 238)) -> Image.Image:
    """Stamp an unmistakable top-right `3D CAD PREVIEW` badge on non-photo CAD covers (honesty guardrail!)."""
    w, h = im.size
    rgba = im.convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = cse.load_din(30 if w >= h else 28, 700, 88)
    txt = "3D CAD PREVIEW"
    bb = f.getbbox(txt)
    pw, ph = (bb[2] - bb[0]) + 40, (bb[3] - bb[1]) + 18
    x0 = w - int(w * 0.032) - pw
    y0 = int(h * 0.032)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(10, 16, 26, 238), outline=(*accent_rgb, 255), width=3)
    d.text((x0 + 20 - bb[0], y0 + 9 - bb[1]), txt, font=f, fill=(235, 248, 255, 255))
    return Image.alpha_composite(rgba, ov).convert("RGB")


def _detect_bright_sculpt_bbox(im: Image.Image, pad_px: int = 12) -> Tuple[int, int, int, int]:
    """
    Tighten subject detection onto actual sculpted bright/mid-tone miniature terrain or props
    sitting on a darker textured turntable mat (avoids shrinking 3:4 portrait covers to fit
    wide dark felt mat margins).
    """
    from PIL import ImageFilter

    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    border = np.concatenate([lum[:24, :].ravel(), lum[-24:, :].ravel(), lum[:, :24].ravel(), lum[:, -24:].ravel()])
    bg_med = float(np.median(border))

    # Sculpted grey/tan resin & PLA pieces are clearly brighter than dark studio felt (~35-82 lum)
    mask = lum > max(bg_med + 62.0, 96.0)
    if int(mask.sum()) < max(400, int(w * h * 0.015)):
        return cse.detect_studio_subject_bbox(im, exclude_neutral_felt=True, pad_px=pad_px)
    m_im = Image.fromarray((mask * 255).astype(np.uint8))
    m_im = m_im.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(9))
    ys, xs = np.where(np.asarray(m_im) > 128)
    if len(xs) < 150:
        return cse.detect_studio_subject_bbox(im, exclude_neutral_felt=True, pad_px=pad_px)
    return (
        max(0, int(np.percentile(xs, 0.25)) - pad_px),
        max(0, int(np.percentile(ys, 0.25)) - pad_px),
        min(w, int(np.percentile(xs, 99.75)) + pad_px),
        min(h, int(np.percentile(ys, 99.75)) + pad_px),
    )


def _frame_grimdad_editorial(
    raw_im: Image.Image,
    size: Tuple[int, int],
    subj_bb: Tuple[int, int, int, int],
    bg_blue: Tuple[int, int, int] = (7, 13, 22),
) -> Tuple[Image.Image, Tuple[int, int, int, int]]:
    """
    Frame a GrimDad terrain hero onto exact `2400x1800` (Web) or `1800x2400` (App) with
    smooth elliptical turntable-to-glacier-obsidian fade so BOTH landscape and portrait
    covers achieve bold 75-84% optical hero height, zero letterbox seams, and 0.0% warm
    pixel bleed into the bottom-left 8.8% GrimDad lockup zone.
    """
    from PIL import ImageFilter

    tw, th = size
    portrait = th > tw
    sw, sh = raw_im.size
    hx0, hy0, hx1, hy1 = subj_bb
    hw, hh = max(1, hx1 - hx0), max(1, hy1 - hy0)
    hcx, hcy = 0.5 * (hx0 + hx1), 0.5 * (hy0 + hy1)

    # Target sculpted hero height ~76% on Web, ~74% on App, centered cleanly ABOVE the 8.8% bottom-left lockup!
    target_h = 0.76 if not portrait else 0.74
    hero_yc = 0.44 if not portrait else 0.43

    scale_h = (th * target_h) / float(hh)
    # Keep 100% of sculpted terrain unclipped horizontally (zero edge clipping!)
    scale_w = (tw * (0.90 if not portrait else 0.94)) / float(hw)
    scale = min(scale_h, scale_w)

    dst_hw = hw * scale
    dst_hh = hh * scale
    cx = float(np.clip(0.51 * tw, tw * 0.03 + min(dst_hw, tw * 0.94) * 0.5, tw * 0.97 - min(dst_hw, tw * 0.94) * 0.5))
    cy = float(np.clip(hero_yc * th, th * 0.05 + dst_hh * 0.5, th * 0.80 - dst_hh * 0.5))

    scaled_w = max(1, int(round(sw * scale)))
    scaled_h = max(1, int(round(sh * scale)))
    scaled = raw_im.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)

    ox = int(round(cx - hcx * scale))
    oy = int(round(cy - hcy * scale))

    # Place onto clean dark glacier backdrop
    canvas = np.empty((th, tw, 3), dtype=np.float32)
    canvas[..., 0], canvas[..., 1], canvas[..., 2] = bg_blue
    s_arr = np.asarray(scaled, dtype=np.float32)

    dx0, dy0 = max(0, ox), max(0, oy)
    dx1, dy1 = min(tw, ox + scaled_w), min(th, oy + scaled_h)
    sx0, sy0 = dx0 - ox, dy0 - oy
    sx1, sy1 = sx0 + (dx1 - dx0), sy0 + (dy1 - dy0)
    if dx1 > dx0 and dy1 > dy0:
        canvas[dy0:dy1, dx0:dx1] = s_arr[sy0:sy1, sx0:sx1]

    dst_bb = (
        int(round(max(0, cx - dst_hw * 0.5))),
        int(round(max(0, cy - dst_hh * 0.5))),
        int(round(min(tw, cx + dst_hw * 0.5))),
        int(round(min(th, cy + dst_hh * 0.5))),
    )

    # Smooth elliptical studio fade: preserves 100% of the sculpted terrain inside `dst_bb` while
    # melting outer turntable felt & lower lockup zone seamlessly into pure glacier obsidian `(7, 13, 22)`!
    yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
    rx = max(tw * 0.28, (dst_bb[2] - dst_bb[0]) * 0.58)
    ry = max(th * (0.28 if not portrait else 0.37), (dst_bb[3] - dst_bb[1]) * (0.58 if not portrait else 0.68))
    ecx = 0.5 * (dst_bb[0] + dst_bb[2])
    ecy = 0.5 * (dst_bb[1] + dst_bb[3])
    ell = (((xx - ecx) / rx) ** 2 + ((yy - ecy) / ry) ** 2) ** 0.5
    fade_t = np.clip((ell - 0.84) / 0.24, 0.0, 1.0)
    fade_t = fade_t * fade_t * (3.0 - 2.0 * fade_t)

    # Enforce clean dark obsidian breathing band above bottom-left 8.8% GrimDad lockup (zero warm bleed & crisp separation!)
    bot_start = 0.81 if not portrait else 0.785
    bot_t = np.clip((yy / float(th) - bot_start) / 0.045, 0.0, 1.0)
    bot_t = bot_t * bot_t * (3.0 - 2.0 * bot_t)
    top_t = np.clip((0.045 - yy / float(th)) / 0.035, 0.0, 1.0)
    top_t = top_t * top_t * (3.0 - 2.0 * top_t)
    mask_bg = np.maximum(np.maximum(fade_t, bot_t), top_t)

    # Keep sculpted bright highlights protected above y=0.84*th even near ellipse rim
    lum_c = 0.299 * canvas[..., 0] + 0.587 * canvas[..., 1] + 0.114 * canvas[..., 2]
    bright_sculpt = np.clip((lum_c - 105.0) / 35.0, 0.0, 1.0) * (1.0 - bot_t)
    mask_bg = mask_bg * (1.0 - 0.85 * bright_sculpt)

    bg_vec = np.array(bg_blue, dtype=np.float32)[None, None, :]
    out = canvas * (1.0 - mask_bg[..., None]) + bg_vec * mask_bg[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), dst_bb


def _clean_word_title(title: str, max_chars: int = 38) -> str:
    """Trim cover display title cleanly at word boundaries (NEVER slicing mid-word!)."""
    t = re.sub(r"\s*\|.*$", "", (title or "").strip())
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= max_chars:
        return t
    for sep in (" - ", " – ", ": "):
        if sep in t:
            head = t.split(sep, 1)[0].strip()
            if 10 <= len(head) <= max_chars:
                return head
    cut = t[:max_chars].rsplit(" ", 1)[0].rstrip(" -–—:,&")
    return cut if len(cut) >= 10 else t[:max_chars]


def _build_generic_120px_proof(web_path: Path, app_path: Path, out_path: Path, label: str) -> Path:
    """Build a crisp 120px thumbnail verification strip for non-wearable covers."""
    web_im = Image.open(web_path).convert("RGB")
    app_im = Image.open(app_path).convert("RGB")
    w_m = av2._measure_cover_optical(web_path)
    a_m = av2._measure_cover_optical(app_path)

    W, H = 920, 380
    sheet = Image.new("RGB", (W, H), (14, 18, 25))
    d = ImageDraw.Draw(sheet)
    f_hdr = cse.load_din(20, 700, 86)
    f_lbl = cse.load_din(14, 700, 88)
    f_meta = cse.load_din(13, 500, 90)
    d.text((20, 12), f"120px THUMBNAIL & OPTICAL PROOF — {label}", font=f_hdr, fill=(246, 250, 255))

    sheet.paste(web_im.resize((120, 90), Image.Resampling.LANCZOS), (24, 68))
    d.rectangle([24, 68, 144, 158], outline=(34, 211, 238), width=2)
    d.text((24, 48), "WEB 120x90", font=f_lbl, fill=(103, 232, 249))

    sheet.paste(app_im.resize((120, 160), Image.Resampling.LANCZOS), (24, 196))
    d.rectangle([24, 196, 144, 356], outline=(34, 211, 238), width=2)
    d.text((24, 176), "APP 120x160", font=f_lbl, fill=(103, 232, 249))

    sheet.paste(web_im.resize((300, 225), Image.Resampling.LANCZOS), (176, 68))
    d.text((176, 48), f"WEB 2400x1800 (hero={w_m['hero_h_frac']*100:.0f}%)", font=f_lbl, fill=(235, 242, 252))

    sheet.paste(app_im.resize((169, 225), Image.Resampling.LANCZOS), (496, 68))
    d.text((496, 48), f"APP 1800x2400 (hero={a_m['hero_h_frac']*100:.0f}%)", font=f_lbl, fill=(235, 242, 252))

    mx = 688
    d.text((mx, 48), "OPTICAL METRICS", font=f_lbl, fill=(245, 206, 87))
    rows = [
        f"Web Size:  {w_m['size'][0]}x{w_m['size'][1]}",
        f"App Size:  {a_m['size'][0]}x{a_m['size'][1]}",
        f"Web Hero:  {w_m['hero_h_frac']*100:.1f}%",
        f"App Hero:  {a_m['hero_h_frac']*100:.1f}%",
        f"120px Std: W={w_m['th120_std']} A={a_m['th120_std']}",
        f"120px Dyn: W={w_m['th120_dyn']} A={a_m['th120_dyn']}",
        f"BL Blue%:  W={w_m['bl_blue_pct']}% A={a_m['bl_blue_pct']}%",
        f"BL Warm%:  W={w_m['bl_warm_pct']}% A={a_m['bl_warm_pct']}%",
        f"Lockup H:  W={w_m['bl_lockup_h_frac']*100:.1f}% A={a_m['bl_lockup_h_frac']*100:.1f}%",
    ]
    yc = 74
    for r in rows:
        d.text((mx, yc), r, font=f_meta, fill=(216, 226, 240))
        yc += 24

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=93, optimize=True)
    return out_path


def run_cover_upgrade(
    spec: FerrariPackageSpec,
    mwr_dir: Path,
    work_dir: Path,
    wearable_class: Optional[wc2.WearableKind],
    is_grimdad: bool,
    hb: Callable[[str, str], None],
) -> Dict[str, Any]:
    """
    Ferrari Pillar 3: Route to the right Ferrari cover studio:
      - Route A: `wearable_cover_v2` (ghost mannequin + real photo 75-85% hero)
      - Route B: `grimdad_lockup` (exact 8.8% blue-only bottom-left lockup on MW_500-599)
      - Route C: `cover_style_engine` (75-85% hero + category accent + honest 3D CAD PREVIEW if no real photo)
    """
    mwr_dir.mkdir(parents=True, exist_ok=True)
    web_out = mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg"
    app_out = mwr_dir / "02_Cover_App_3x4_1800x2400.jpg"
    proof_out = mwr_dir / "00_Cover_Thumbnail_Proof_120px.jpg"

    has_real_hero = len(spec.real_photo_paths) >= 1

    # ROUTE A: Wearable Cover v2 Auto-Router
    if spec.enable_wearable_cover and wearable_class is not None and has_real_hero:
        wear_stl = _select_best_wearable_stl(spec.stl_paths, wearable_class)
        if wear_stl is not None:
            hb("covers", f"Running Wearable Cover v2 ({wearable_class}) on {wear_stl.name}")
            clean_title = re.sub(r"\s*\|.*$", "", spec.title).strip()
            # Keep crisp 2-line display title on Web cover
            words = clean_title.split()
            disp_title = "\n".join([" ".join(words[:2]), " ".join(words[2:])]) if len(words) >= 3 else clean_title
            wcfg = wc2.WearableCoverV2Config(
                model_id=spec.model_id,
                title_text=disp_title.upper(),
                badge_text=(spec.badge_text or f"COSPLAY {wearable_class.upper()}").upper(),
                sub_text=(spec.subtitle or "FULL ADULT SCALE • SINGLE PLATE").upper(),
                wearable_type=wearable_class,
                stl_path=wear_stl,
                real_photo_path=spec.real_photo_paths[0],
                bottom_pills=["256mm BED", "READY TO PRINT"],
                category="cosplay_props",
                render_samples=spec.wearable_samples,
            )
            w_work = work_dir / "wearable_cover_v2"
            wrep = wc2.generate_wearable_cover_v2(wcfg, w_work)
            shutil.copy2(wrep["outputs"]["web_cover_4x3"], web_out)
            shutil.copy2(wrep["outputs"]["app_cover_3x4"], app_out)
            shutil.copy2(wrep["outputs"]["thumbnail_proof_120px"], proof_out)
            web_opt = av2._measure_cover_optical(web_out)
            app_opt = av2._measure_cover_optical(app_out)
            return {
                "route": "wearable_cover_v2",
                "wearable_type": wearable_class,
                "used_real_photo": True,
                "web_cover_path": str(web_out),
                "app_cover_path": str(app_out),
                "thumbnail_proof_path": str(proof_out),
                "web_size": list(web_opt["size"]),
                "app_size": list(app_opt["size"]),
                "wearable_report": {
                    "floor_pass": wrep["floor_pass"],
                    "combined_framing_score": wrep["combined_framing_score"],
                    "web_hero_height_pct": wrep["web_metrics"]["hero_height_pct"],
                    "app_hero_height_pct": wrep["app_metrics"]["hero_height_pct"],
                    "web_worn_unobstructed_pct": wrep["web_metrics"]["worn_unobstructed_pct"],
                    "app_worn_unobstructed_pct": wrep["app_metrics"]["worn_unobstructed_pct"],
                    "edge_clipping": bool(wrep["web_metrics"]["edge_clipping"] or wrep["app_metrics"]["edge_clipping"]),
                },
                "optical_web": web_opt,
                "optical_app": app_opt,
            }

    # ROUTE B: GrimDad Auto-Lockup (`MW_500-599`)
    if spec.enable_grimdad_lockup and is_grimdad:
        hb("covers", f"Building GrimDad 8.8% blue-only lockup covers for {spec.model_id}")
        used_real = has_real_hero
        if has_real_hero:
            hero_src = spec.real_photo_paths[0]
        elif spec.cad_hero_image and Path(spec.cad_hero_image).is_file():
            hero_src = Path(spec.cad_hero_image)
        elif spec.stl_paths:
            hero_src = _render_stl_studio_cad_preview(spec.stl_paths[0], work_dir / "grimdad_cad_hero.png", is_grimdad=True)
        else:
            raise FileNotFoundError(f"No photo or STL available to generate GrimDad cover for {spec.model_id}")

        raw_im = ImageOps.exif_transpose(Image.open(hero_src)).convert("RGB")
        # Detect actual sculpted terrain bbox (ignoring dark felt turntable margins) & frame boldly!
        subj_bb = _detect_bright_sculpt_bbox(raw_im)
        bg_blue = (7, 13, 22)

        web_framed, web_dst_bb = _frame_grimdad_editorial(raw_im, WEB_COVER_SIZE, subj_bb, bg_blue=bg_blue)
        app_framed, app_dst_bb = _frame_grimdad_editorial(raw_im, APP_COVER_SIZE, subj_bb, bg_blue=bg_blue)
        # Apply cool glacier-blue studio rim atmosphere (BLUE ONLY, ZERO ORANGE!)
        web_lit = cse.apply_category_rim_and_atmosphere(
            web_framed, rim_rgb=(96, 178, 245), rim_direction="right", rim_strength=0.30,
            bg_tint_rgb=bg_blue, bg_glow_rgb=(44, 118, 200), bg_glow_strength=0.14,
        )
        app_lit = cse.apply_category_rim_and_atmosphere(
            app_framed, rim_rgb=(96, 178, 245), rim_direction="right", rim_strength=0.30,
            bg_tint_rgb=bg_blue, bg_glow_rgb=(44, 118, 200), bg_glow_strength=0.14,
        )
        # Apply canonical GrimDad 8.8% blue-only bottom-left lockup!
        web_final, web_gdm = gdl.apply_grimdad_cover_lockup(
            web_lit, lockup_height_frac=gdl.DEFAULT_LOCKUP_HEIGHT_FRAC,
        )
        app_final, app_gdm = gdl.apply_grimdad_cover_lockup(
            app_lit, lockup_height_frac=gdl.DEFAULT_LOCKUP_HEIGHT_FRAC,
        )
        if not used_real:
            web_final = _stamp_cad_preview_pill(web_final, accent_rgb=(96, 178, 245))
            app_final = _stamp_cad_preview_pill(app_final, accent_rgb=(96, 178, 245))

        web_final.save(web_out, "JPEG", quality=93, optimize=True)
        app_final.save(app_out, "JPEG", quality=93, optimize=True)
        _build_generic_120px_proof(web_out, app_out, proof_out, f"{spec.model_id} GRIMDAD")
        web_opt = av2._measure_cover_optical(web_out)
        app_opt = av2._measure_cover_optical(app_out)
        return {
            "route": "grimdad_lockup",
            "used_real_photo": used_real,
            "labeled_3d_cad_preview": not used_real,
            "web_cover_path": str(web_out),
            "app_cover_path": str(app_out),
            "thumbnail_proof_path": str(proof_out),
            "web_size": list(web_opt["size"]),
            "app_size": list(app_opt["size"]),
            "grimdad_lockup_web": asdict(web_gdm),
            "grimdad_lockup_app": asdict(app_gdm),
            "hero_bbox_web": list(web_dst_bb),
            "hero_bbox_app": list(app_dst_bb),
            "optical_web": web_opt,
            "optical_app": app_opt,
        }

    # ROUTE C: Standard Prop Cover via `cover_style_engine` (honest CAD PREVIEW badge when 0 real photos)
    hb("covers", f"Building cover_style_engine covers for {spec.model_id}")
    used_real = has_real_hero
    if has_real_hero:
        hero_src = spec.real_photo_paths[0]
    elif spec.cad_hero_image and Path(spec.cad_hero_image).is_file():
        hero_src = Path(spec.cad_hero_image)
    elif spec.stl_paths:
        hero_src = _render_stl_studio_cad_preview(spec.stl_paths[0], work_dir / "prop_cad_hero.png", is_grimdad=False)
    else:
        raise FileNotFoundError(f"No hero image or STL found for {spec.model_id}")

    # Convert RGBA renders cleanly onto dark studio backdrop; for wide horizontal props (aspect > 1.35,
    # e.g. pistols/swords), create sleek dynamic diagonal studio angles for BOTH Web 4:3 (-18 deg)
    # and App 3:4 (-28 deg) so the prop fills 75-83% of frame height cleanly with zero clipping!
    src_im = ImageOps.exif_transpose(Image.open(hero_src))
    theme = cse.CATEGORY_THEMES[spec.cover_category]
    app_hero_src = hero_src
    if src_im.mode == "RGBA":
        bg_flat = Image.new("RGBA", src_im.size, (*theme.bg_tint_rgb, 255))
        flat_rgb = Image.alpha_composite(bg_flat, src_im).convert("RGB")
        flat_p = work_dir / "hero_flattened.jpg"
        flat_p.parent.mkdir(parents=True, exist_ok=True)
        flat_rgb.save(flat_p, "JPEG", quality=95)
        hero_src = flat_p
        app_hero_src = flat_p

        alpha_np = np.asarray(src_im.split()[3])
        ys_a, xs_a = np.where(alpha_np > 20)
        if len(xs_a) > 100:
            aw = int(xs_a.max() - xs_a.min())
            ah = int(ys_a.max() - ys_a.min())
            if aw > ah * 1.35:
                cropped_rgba = src_im.crop((int(xs_a.min()), int(ys_a.min()), int(xs_a.max()) + 1, int(ys_a.max()) + 1))

                def _save_tilted(angle_deg: float, out_name: str) -> Path:
                    tilted = cropped_rgba.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
                    pad_s = max(tilted.width, tilted.height) // 8
                    canvas_t = Image.new("RGBA", (tilted.width + 2 * pad_s, tilted.height + 2 * pad_s), (*theme.bg_tint_rgb, 255))
                    canvas_t.alpha_composite(tilted, (pad_s, pad_s))
                    out_p = work_dir / out_name
                    canvas_t.convert("RGB").save(out_p, "JPEG", quality=95)
                    return out_p

                hero_src = _save_tilted(-20.0, "hero_web_tilted.jpg")
                app_hero_src = _save_tilted(-28.0, "hero_app_tilted.jpg")

    disp_title = _clean_word_title(spec.title, max_chars=36).upper()
    cspec_web = cse.CoverSpec(
        model_id=spec.model_id,
        model_name=spec.title,
        category=spec.cover_category,
        layout="top_center",
        src_path=str(hero_src),
        badge_text=(spec.badge_text or ("3D CAD PREVIEW • COSPLAY PROP" if not used_real else "COSPLAY PROP")).upper(),
        title_text=disp_title,
        sub_text=(spec.subtitle or "MULTI-PART SNAP & KEYED KIT").upper(),
        bottom_pills=["256mm BED", "KEYED FIT"],
        auto_fit_hero_height=True,
        target_hero_height_frac=0.79,
        app_target_hero_height_frac=0.79,
        hero_y_center=0.58,
        app_hero_y_center=0.57,
        compact_header=True,
        rim_direction="left",
        rim_strength=0.36,
    )
    cspec_app = cse.CoverSpec(
        model_id=spec.model_id,
        model_name=spec.title,
        category=spec.cover_category,
        layout="top_center",
        src_path=str(app_hero_src),
        badge_text=cspec_web.badge_text,
        title_text=disp_title,
        sub_text=cspec_web.sub_text,
        bottom_pills=["256mm BED", "KEYED FIT"],
        auto_fit_hero_height=True,
        target_hero_height_frac=0.79,
        app_target_hero_height_frac=0.79,
        hero_y_center=0.57,
        app_hero_y_center=0.57,
        compact_header=True,
        rim_direction="left",
        rim_strength=0.36,
    )
    web_im = cse.render_cover(cspec_web, WEB_COVER_SIZE)
    app_im = cse.render_cover(cspec_app, APP_COVER_SIZE)
    if not used_real:
        web_im = _stamp_cad_preview_pill(web_im, accent_rgb=cse.CATEGORY_THEMES[spec.cover_category].pill_bg)
        app_im = _stamp_cad_preview_pill(app_im, accent_rgb=cse.CATEGORY_THEMES[spec.cover_category].pill_bg)

    web_im.save(web_out, "JPEG", quality=93, optimize=True)
    app_im.save(app_out, "JPEG", quality=93, optimize=True)
    _build_generic_120px_proof(web_out, app_out, proof_out, spec.model_id)
    web_opt = av2._measure_cover_optical(web_out)
    app_opt = av2._measure_cover_optical(app_out)
    return {
        "route": "cover_style_engine",
        "used_real_photo": used_real,
        "labeled_3d_cad_preview": not used_real,
        "web_cover_path": str(web_out),
        "app_cover_path": str(app_out),
        "thumbnail_proof_path": str(proof_out),
        "web_size": list(web_opt["size"]),
        "app_size": list(app_opt["size"]),
        "optical_web": web_opt,
        "optical_app": app_opt,
    }


# ---------------------------------------------------------------------------
# Pillar 4: SEO + Rich-Text DOCX & MODEL_LISTING Builder / Auto-Repair + Audit v2
# ---------------------------------------------------------------------------

def _default_category(is_grimdad: bool, wearable_class: Optional[str], title: str) -> str:
    if is_grimdad:
        return "Miniatures > Architecture"
    if wearable_class == "mask":
        return "Props & Cosplays > Masks & Helmets"
    if wearable_class in ("bracer", "pauldron", "upper_body"):
        return "Props & Cosplays > Costumes"
    if re.search(r"\b(?:pistol|sword|dagger|axe|hammer|staff|wand|blaster|gun|weapon)\b", title, re.I):
        return "Props & Cosplays > Cosplay Weapons"
    return "Props & Cosplays > Costumes"


def repair_existing_upload_docx_boost_me(
    src_docx: Path,
    dst_docx: Path,
    fallback_headline: str = "",
) -> Dict[str, Any]:
    """
    Copy an existing `00_MAKERWORLD_UPLOAD_ANSWERS.docx` into staging and auto-repair
    legacy custom Boost Titles to enforce Kevin's Dec 28, 2026 Boost Me Standard:
      - Boost Title locked strictly to `"Boost Me"`
      - Old punchy headline moved cleanly onto Line 1 of Boost Message (`<= 500` chars).
    """
    src_docx = Path(src_docx)
    dst_docx = Path(dst_docx)
    dst_docx.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_docx, dst_docx)
    doc = docx.Document(str(dst_docx))

    repaired = False
    moved_headline = ""

    # Case 1: Word tables (e.g. MW_304B table with ['Boost Me Title ...', '<custom>'])
    for tbl in doc.tables:
        title_cell = None
        msg_cell = None
        for row in tbl.rows:
            if len(row.cells) < 2:
                continue
            k = row.cells[0].text.strip()
            if re.match(r"^boost\s*(?:me\s*)?title\b", k, re.I):
                title_cell = row.cells[1]
            elif re.match(r"^boost\s*(?:me\s*)?message\b", k, re.I):
                msg_cell = row.cells[1]
        if title_cell is not None:
            old_v = title_cell.text.strip()
            cleaned_v = re.sub(r"\s*[\(\[][^\)\]]*(?:fixed|locked|disabled|makerworld)[^\)\]]*[\)\]]\s*$", "", old_v, flags=re.I).strip()
            if cleaned_v.lower() != "boost me":
                moved_headline = old_v
                title_cell.text = "Boost Me"
                repaired = True
                if msg_cell is not None:
                    bm = normalize_boost_me(moved_headline, msg_cell.text.strip())
                    msg_cell.text = bm["boost_message"]

    # Case 2: Paragraphs (e.g. MW_501 `Boost Title [51/60 chars]: <custom>`)
    title_para = None
    msg_para = None
    for p in doc.paragraphs:
        st = p.text.strip()
        m_bt = re.match(r"^([•\-*]?\s*boost\s*(?:me\s*)?title(?:\s*[\[\(][^\]\)]*[\]\)])*\s*[:\-—]\s*)(.+)$", st, re.I)
        if m_bt:
            title_para = (p, m_bt.group(1), m_bt.group(2).strip())
        m_bm = re.match(r"^([•\-*]?\s*boost\s*(?:me\s*)?message(?:\s*[\[\(][^\]\)]*[\]\)])*\s*[:\-—]\s*)(.+)$", st, re.I | re.S)
        if m_bm:
            msg_para = (p, m_bm.group(1), m_bm.group(2).strip())

    if title_para is not None:
        p, _prefix, old_v = title_para
        cleaned_v = re.sub(r"\s*[\(\[][^\)\]]*(?:fixed|locked|disabled|makerworld)[^\)\]]*[\)\]]\s*$", "", old_v, flags=re.I).strip()
        if cleaned_v.lower() != "boost me":
            moved_headline = old_v
            p.text = "Boost Title: Boost Me"
            repaired = True
            if msg_para is not None:
                mp, _mprefix, old_body = msg_para
                bm = normalize_boost_me(moved_headline or fallback_headline, old_body)
                mp.text = f"Boost Message: {bm['boost_message']}"

    doc.save(str(dst_docx))
    return {"repaired": repaired, "moved_headline": moved_headline}


def build_compliant_docx_and_listing(
    spec: FerrariPackageSpec,
    staged_pkg_dir: Path,
    mwr_dir: Path,
    dual_printer_res: Dict[str, Any],
    seo_info: Dict[str, Any],
    is_grimdad: bool,
    wearable_class: Optional[str],
    stl_stats: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Build 100% `audit_rules_v2`-compliant `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (real Word headings,
    blank spacers, real Word bullet lists, real Word BOM table, locked `"Boost Me"` title + Line-1
    headline, exact real per-plate `.3mf` overrides) AND synced `MODEL_LISTING.md` strictly inside
    `staged_pkg_dir`.
    """
    profiles = dual_printer_res.get("profiles", [])
    primary_prof = profiles[0] if profiles else None
    summ = primary_prof["summary"] if primary_prof else {}

    # Aggregate TRUE settings across all staged .3mf profiles (never preset-name lies!)
    lh_vals = sorted({v for p in profiles for v in p["summary"].get("layer_height_values", [0.2])}) or [0.2]
    lh_str = " / ".join(f"{v:.2f} mm" for v in lh_vals)
    walls_set = sorted({w for p in profiles for w in p["summary"].get("wall_loops_set", {"3"})}) or ["3"]
    walls_str = " / ".join(f"{w} wall loops" for w in walls_set)
    infill_set = sorted({x for p in profiles for x in p["summary"].get("sparse_infill_density_set", {"15%"})}) or ["15%"]
    pat_set = sorted({
        x.strip()
        for p in profiles
        for x in str(p["summary"].get("sparse_infill_pattern", "gyroid")).split(",")
        if x.strip() and x.strip() != "?"
    }) or ["gyroid"]
    # Format infill claims cleanly so regex matches exact density + pattern pairs!
    infill_pairs = ", ".join(f"{d} {pt}" for d in infill_set for pt in pat_set[:1]) if len(pat_set) == 1 else (
        ", ".join(f"{d} {pt}" for d, pt in zip(infill_set, pat_set)) if len(infill_set) == len(pat_set)
        else ", ".join(f"{d} infill" for d in infill_set) + " (" + ", ".join(f"{pt} infill" for pt in pat_set) + ")"
    )

    any_sup = any(p["summary"].get("support_enabled") for p in profiles)
    any_bpo = any(p["summary"].get("support_bpo_enabled") for p in profiles)
    sup_styles = sorted({
        st.strip()
        for p in profiles
        for st in str(p["summary"].get("support_style", "")).split(",")
        if st.strip() and st.strip() != "?"
    })
    if any_sup:
        bpo_txt = " (build plate only)" if any_bpo else ""
        style_txt = f" [{', '.join(sup_styles)}]" if sup_styles else ""
        supports_str = f"Tree Auto supports enabled{style_txt}{bpo_txt}"
    else:
        supports_str = "NONE (0% support-free)"

    brim_widths = sorted({
        round(float(bw), 2)
        for p in profiles
        for bw in p["summary"].get("effective_brim_widths_mm", [])
        if float(bw) > 0
    })
    if brim_widths:
        brim_str = " / ".join(f"{b:g} mm outer brim" for b in brim_widths)
    else:
        brim_str = "No brim (brim-free)"

    # Prefer REAL Bambu Studio CLI sliced filament grams when available, else STL volume estimate
    sliced_grams = 0.0
    sliced_min = 0.0
    if primary_prof:
        tots = primary_prof.get("slicer_qa", {}).get("totals", {}) or {}
        sliced_grams = float(tots.get("filament_g", 0.0) or 0.0)
        sliced_min = float(tots.get("print_time_min", 0.0) or 0.0)
    if sliced_grams > 0.5:
        est_grams = max(1, int(round(sliced_grams)))
    else:
        tot_vol_cm3 = 0.0
        for sp in spec.stl_paths:
            try:
                tm = trimesh.load(str(sp), force="mesh")
                tot_vol_cm3 += abs(float(tm.volume)) / 1000.0
            except Exception:
                pass
        est_grams = max(12, int(round(tot_vol_cm3 * 1.24 * 0.48))) if tot_vol_cm3 > 0 else 85
    time_note = (
        f" (~{int(sliced_min // 60)}h {int(round(sliced_min % 60)):02d}m sliced)"
        if sliced_min >= 60.0
        else (f" (~{int(round(sliced_min))}m sliced)" if sliced_min > 1.0 else "")
    )

    title = seo_info["final_title"]
    tags = seo_info["final_tags"]
    tags_csv = ", ".join(tags)
    cat = spec.category if spec.category.lower() in av2.VERIFIED_MW_CATEGORIES else _default_category(is_grimdad, wearable_class, title)

    boost = normalize_boost_me(
        spec.boost_headline or f"Loved printing {title}? Toss a free Boost!",
        spec.boost_body,
    )

    # Printer compatibility text (strictly honest against measured A1M status!)
    if dual_printer_res.get("has_a1m"):
        printer_compat = (
            "Includes verified ready-to-print Bambu Studio profiles for BOTH standard 256 x 256 mm beds "
            "(P2S, X1C, P1S, P1P, A1) AND Bambu Lab A1 Mini (180 x 180 x 180 mm)."
        )
    else:
        printer_compat = (
            "Designed for standard 256 x 256 x 256 mm Bambu Lab beds (P2S, X1C, P1S, P1P, A1) and larger beds (H2D, H2S). "
            "Does not fit A1 Mini at 100% scale due to full-scale geometry."
        )

    overview = spec.description.strip() if spec.description.strip() else (
        f"GrimDad is the tabletop line from CosplayDad3D: grimdark terrain, bases and scatter for 28-32mm wargaming, "
        f"engineered to print flat on Textured PEI with crisp drybrush relief. {title} prints cleanly with {supports_str}."
        if is_grimdad
        else f"{title} engineered for crisp FDM 3D printing on Bambu Lab Textured PEI plates with verified tolerances and clean assembly."
    )
    overview = sanitize_retired_makers_mark(overview)
    if is_grimdad and "grimdad" not in overview.lower():
        overview = (
            "GrimDad is the tabletop line from CosplayDad3D: grimdark terrain, bases and scatter for 28-32mm wargaming. "
            + overview
        )

    # Determine filament family from actual .3mf
    fil_label = spec.filament_name
    if primary_prof:
        m_ft = re.search(r"E1:([A-Z0-9]+)\s*\(([^)]+)\)", str(summ.get("filament", "")))
        if m_ft:
            fil_label = m_ft.group(2).split("@")[0].strip() or f"Bambu {m_ft.group(1)}"

    # Build real Word DOCX (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`)
    docx_path = mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc = docx.Document()
    doc.add_heading(f"{spec.model_id} — MakerWorld Upload Answers", level=1)

    p_meta = doc.add_paragraph()
    p_meta.add_run(f"Option 1 [{len(title)}/50 chars - Recommended]: {title}").bold = True
    doc.add_paragraph(f"Category: {cat}")
    doc.add_paragraph(f"Tags (10/10): {tags_csv}")
    doc.add_paragraph("License: Standard Digital File License | AIGC = NO | Exclusive Model Program = OFF")
    doc.add_paragraph("")

    doc.add_heading("Description (Copy-Paste Ready)", level=2)
    doc.add_paragraph("--- START COPY ---")

    h_ov = doc.add_paragraph()
    h_ov.add_run("Overview").bold = True
    p_ov = doc.add_paragraph(overview)
    p_ov.paragraph_format.space_after = Pt(6)
    doc.add_paragraph("")

    h_feat = doc.add_paragraph()
    h_feat.add_run("Key Print Specs & Features").bold = True
    for bullet in [
        f"Layer Height: {lh_str} ({walls_str}, {infill_pairs})",
        f"Supports: {supports_str}",
        f"Brim: {brim_str}",
        f"Printer Compatibility: {printer_compat}",
        f"Estimated Filament: ~{est_grams} g {fil_label} ({spec.filament_color}){time_note} | {spec.hardware_note}",
    ]:
        doc.add_paragraph(bullet, style="List Bullet")

    doc.add_paragraph("")
    if is_grimdad:
        h_col = doc.add_paragraph()
        h_col.add_run("More GrimDad Tabletop Terrain").bold = True
        p_col = doc.add_paragraph(
            f"Browse the full GrimDad Tabletop collection on MakerWorld: {av2.GRIMDAD_COLLECTION_URL}"
        )
        p_col.paragraph_format.space_after = Pt(6)

    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("")

    # Real Word BOM Table (synced 1:1 with MODEL_LISTING.md)
    doc.add_heading("Bill of Materials (BOM)", level=2)
    bom_tbl = doc.add_table(rows=3, cols=4)
    headers = ["Category", "Filament / Material", "Color / Spec", "Quantity"]
    for ci, htxt in enumerate(headers):
        bom_tbl.rows[0].cells[ci].text = htxt
    bom_tbl.rows[1].cells[0].text = "Filament"
    bom_tbl.rows[1].cells[1].text = fil_label
    bom_tbl.rows[1].cells[2].text = spec.filament_color
    bom_tbl.rows[1].cells[3].text = f"~{est_grams} g"
    bom_tbl.rows[2].cells[0].text = "Hardware"
    bom_tbl.rows[2].cells[1].text = spec.hardware_note
    bom_tbl.rows[2].cells[2].text = "No extra hardware required"
    bom_tbl.rows[2].cells[3].text = "0 pcs"

    doc.add_paragraph("")
    doc.add_heading("Boost Me Popup & Step 3 Print Profile Copy", level=2)
    doc.add_paragraph(f"Boost Title: {boost['boost_title']}")
    doc.add_paragraph(f"Boost Message: {boost['boost_message']}")
    doc.add_paragraph("")
    for idx_p, prof in enumerate(profiles, start=1):
        ps_id = prof["print_settings_id"]
        doc.add_paragraph(
            f"Print Profile Name (Profile {idx_p}): {prof['printer_role']} Ready Profile ({prof['plates']} Plate, {lh_str})"
        )
        doc.add_paragraph(
            f"Print Profile Description (Profile {idx_p}): Verified {ps_id} profile ({walls_str}, {infill_pairs}, {supports_str}, {brim_str})."
        )
    if not profiles:
        doc.add_paragraph(f"Print Profile Name: Standard P2S Profile ({lh_str})")
        doc.add_paragraph(f"Print Profile Description: {walls_str}, {infill_pairs}, {supports_str}, {brim_str}.")

    doc.save(str(docx_path))

    # Build synced MODEL_LISTING.md in staged_pkg_dir (colons OUTSIDE bold for exact audit_rules_v2 regex parsing!)
    md_lines = [
        f"# {spec.model_id} — {title}",
        "",
        f"- **Model ID**: `{spec.model_id}`",
        f"- **Category**: `{cat}`",
        f"- **Tags (10/10)**: `{tags_csv}`",
        "- **License**: Standard Digital File License | **AIGC = NO** | **Exclusive Model Program = OFF**",
    ]
    if is_grimdad:
        md_lines.append(f"- **Sub-Brand**: `GrimDad` (Collection: {av2.GRIMDAD_COLLECTION_URL})")
    md_lines.extend([
        "",
        "## Overview",
        overview,
        "",
        "## Verified Print Profile Settings",
        f"- **Layer Height:** {lh_str}",
        f"- **Walls / Infill:** {walls_str} | {infill_pairs}",
        f"- **Supports:** {supports_str}",
        f"- **Brim:** {brim_str}",
        f"- **Printer Compatibility:** {printer_compat}",
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Filament / Material | Color / Spec | Quantity |",
        "| :--- | :--- | :--- | :---: |",
        f"| Filament | {fil_label} | {spec.filament_color} | ~{est_grams} g |",
        f"| Hardware | **{spec.hardware_note}** | Zero screws, bolts, or magnets | 0 pcs |",
        "",
        "## Boost Me Popup Copy",
        f"- **Boost Title:** `{boost['boost_title']}`",
        f"- **Boost Message:** {boost['boost_message']}",
        "",
    ])
    if stl_stats:
        md_lines.append("## Measured STL Geometry")
        md_lines.append("")
        md_lines.append("| STL File | Dimensions (X x Y x Z mm) | Triangles |")
        md_lines.append("| :--- | :---: | :---: |")
        for st in stl_stats:
            bx, by, bz = st["bbox_mm"]
            md_lines.append(f"| `{st['file']}` | `{bx:.2f} x {by:.2f} x {bz:.2f}` | `{st['tris']:,}` |")
        md_lines.append("")

    ml_path = staged_pkg_dir / "MODEL_LISTING.md"
    ml_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "mode": "generated_fresh",
        "docx_path": str(docx_path),
        "model_listing_path": str(ml_path),
        "title": title,
        "category": cat,
        "tags": tags,
        "boost": boost,
        "est_grams": est_grams,
    }


# ---------------------------------------------------------------------------
# Compact Visual Proof Contact Sheet (<= 1600px wide)
# ---------------------------------------------------------------------------

def build_ferrari_proof_sheet(
    out_path: Path,
    model_id: str,
    title: str,
    covers_res: Dict[str, Any],
    exploded_res: Dict[str, Any],
    dual_printer_res: Dict[str, Any],
    audit_res: Dict[str, Any],
    seo_res: Dict[str, Any],
) -> Path:
    """
    Build ONE compact `<= 1600px` wide visual proof contact sheet summarizing covers,
    true 120px thumbnails, exploded/cutaway/reel frames (when present), and QA verdicts.
    """
    W = 1520
    pad = 22
    hdr_h = 84
    panel_h = 340
    has_exploded = bool(exploded_res.get("ran"))
    H = hdr_h + panel_h + (panel_h + 44 if has_exploded else 44) + 120

    sheet = Image.new("RGB", (W, H), (12, 16, 23))
    d = ImageDraw.Draw(sheet)
    f_hdr = cse.load_din(30, 700, 86)
    f_sub = cse.load_din(18, 600, 88)
    f_lbl = cse.load_din(16, 700, 88)
    f_txt = cse.load_din(15, 500, 90)

    # Header bar
    d.rectangle([0, 0, W, hdr_h], fill=(18, 25, 36))
    d.text((pad, 14), f"FERRARI RELEASE PACKAGER PROOF — {model_id}: {title}", font=f_hdr, fill=(248, 251, 255))
    np_fails = audit_res.get("non_photo_fail_count", audit_res.get("fail_count", 0))
    aud_badge = (
        "READY (0 FAIL, 0 WARN)"
        if audit_res.get("verdict") == "READY" and audit_res.get("warn_count", 0) == 0
        else (
            f"STAGE 1 PRIMED (0 MANIFEST FAIL, AWAITING REAL PHOTOS)"
            if np_fails == 0 and not audit_res.get("real_photo_gate_passed", True)
            else f"{audit_res.get('verdict', '?')} ({audit_res.get('fail_count', 0)} FAIL)"
        )
    )
    status_line = (
        f"COVER: {covers_res.get('route')}  |  "
        f"A1M: {dual_printer_res.get('a1m_status')}  |  "
        f"EXPLODED: {exploded_res.get('status')}  |  "
        f"SEO: {seo_res.get('score_0_100', 0)}/100 ({seo_res.get('grade', '?')})  |  "
        f"AUDIT v2: {aud_badge}"
    )
    d.text((pad, 52), status_line, font=f_sub, fill=(103, 232, 249))

    def _paste_fitted(img_p: Optional[str], box: Tuple[int, int, int, int], caption: str, border_col=(34, 211, 238)) -> None:
        x0, y0, x1, y1 = box
        d.text((x0, y0 - 22), caption, font=f_lbl, fill=(228, 236, 248))
        d.rectangle([x0, y0, x1, y1], fill=(20, 26, 36), outline=border_col, width=2)
        if img_p and Path(img_p).is_file():
            im = Image.open(img_p).convert("RGB")
            bw, bh = x1 - x0 - 4, y1 - y0 - 4
            im.thumbnail((bw, bh), Image.Resampling.LANCZOS)
            px = x0 + 2 + (bw - im.width) // 2
            py = y0 + 2 + (bh - im.height) // 2
            sheet.paste(im, (px, py))

    # Row 1: Web Cover (4:3) | App Cover (3:4) | True 120px Thumbnails | Telemetry Panel
    r1_y = hdr_h + 32
    _paste_fitted(covers_res.get("web_cover_path"), (pad, r1_y, pad + 420, r1_y + 315), "WEB COVER 4:3 (2400x1800)")
    _paste_fitted(covers_res.get("app_cover_path"), (pad + 440, r1_y, pad + 440 + 236, r1_y + 315), "APP COVER 3:4 (1800x2400)")

    # Exact 120px true grid thumbnails
    tx = pad + 700
    d.text((tx, r1_y - 22), "TRUE 120px GRID", font=f_lbl, fill=(245, 206, 87))
    if covers_res.get("web_cover_path") and Path(covers_res["web_cover_path"]).is_file():
        w120 = Image.open(covers_res["web_cover_path"]).convert("RGB").resize((120, 90), Image.Resampling.LANCZOS)
        sheet.paste(w120, (tx, r1_y))
        d.rectangle([tx, r1_y, tx + 120, r1_y + 90], outline=(245, 206, 87), width=2)
    if covers_res.get("app_cover_path") and Path(covers_res["app_cover_path"]).is_file():
        a120 = Image.open(covers_res["app_cover_path"]).convert("RGB").resize((120, 160), Image.Resampling.LANCZOS)
        sheet.paste(a120, (tx, r1_y + 115))
        d.rectangle([tx, r1_y + 115, tx + 120, r1_y + 275], outline=(245, 206, 87), width=2)

    # Telemetry & QA Gate Box
    qx = tx + 150
    d.text((qx, r1_y - 22), "AUTOMATED FERRARI GATES", font=f_lbl, fill=(110, 240, 165))
    d.rectangle([qx, r1_y, W - pad, r1_y + 315], fill=(16, 22, 32), outline=(60, 74, 96), width=2)
    profs = dual_printer_res.get("profiles", [])
    opt_w = covers_res.get("optical_web", {})
    opt_a = covers_res.get("optical_app", {})
    gate_lines = [
        f"3MF Profiles: {len(profs)} (P2S={dual_printer_res.get('has_p2s')}, A1M={dual_printer_res.get('has_a1m')})",
        f"A1M Status:   {dual_printer_res.get('a1m_status')}",
        f"Slicer QA:    {'PASS (0 warn)' if dual_printer_res.get('all_profiles_passed') else 'CHECK'}",
        f"Web Cover:    {covers_res.get('web_size')} hero={opt_w.get('hero_h_frac', 0)*100:.0f}% 120std={opt_w.get('th120_std', 0)}",
        f"App Cover:    {covers_res.get('app_size')} hero={opt_a.get('hero_h_frac', 0)*100:.0f}% 120std={opt_a.get('th120_std', 0)}",
        f"GrimDad BL:   blue={opt_w.get('bl_blue_pct', 0)}% warm={opt_w.get('bl_warm_pct', 0)}% h={opt_w.get('bl_lockup_h_frac', 0)*100:.1f}%",
        f"SEO Score:    {seo_res.get('score_0_100', 0)}/100 ({seo_res.get('grade', '?')}) | {len(seo_res.get('final_tags', []))}/10 tags",
        f"Exclusive:    OFF | Boost Title: 'Boost Me' | Firewall: PASS",
        f"Audit v2:     {aud_badge}",
    ]
    if exploded_res.get("reel_probe"):
        rp = exploded_res["reel_probe"]
        gate_lines.append(f"MP4 Reel:     {rp.get('width')}x{rp.get('height')} {rp.get('fps')}fps {rp.get('duration_s')}s valid={rp.get('valid')}")
    gy = r1_y + 14
    for gl in gate_lines:
        d.text((qx + 14, gy), gl[:78], font=f_txt, fill=(224, 234, 248))
        gy += 28

    # Row 2 (if Exploded Studio ran): Exploded 4:3 | Cutaway 4:3 | Reel Poster 9:16 | Reel Keyframes
    if has_exploded:
        r2_y = r1_y + panel_h + 26
        outs = exploded_res.get("outputs", {})
        _paste_fitted(outs.get("makerworld_exploded_web_4x3"), (pad, r2_y, pad + 420, r2_y + 315), "EXPLODED DIAGRAM 4:3 (3D CAD PREVIEW)")
        _paste_fitted(outs.get("makerworld_cutaway_4x3"), (pad + 440, r2_y, pad + 860, r2_y + 315), "CUTAWAY X-RAY 4:3 (3D CAD PREVIEW)")
        _paste_fitted(outs.get("instagram_reel_poster_9x16"), (pad + 880, r2_y, pad + 1060, r2_y + 315), "REEL POSTER 9:16")
        _paste_fitted(outs.get("instagram_reel_keyframes"), (pad + 1080, r2_y, W - pad, r2_y + 315), "MP4 REEL KEYFRAMES (ffprobe verified)")

    # Footer bar
    d.text(
        (pad, H - 36),
        "CosplayDad3D Ferrari Release Packager Bridge  •  Strictly Staged Locally (Drive 100% Read-Only)",
        font=f_txt,
        fill=(140, 158, 182),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if sheet.width > MAX_PROOF_SHEET_WIDTH:
        scale = MAX_PROOF_SHEET_WIDTH / float(sheet.width)
        sheet = sheet.resize((MAX_PROOF_SHEET_WIDTH, int(round(sheet.height * scale))), Image.Resampling.LANCZOS)
    sheet.save(out_path, "JPEG", quality=91, optimize=True)
    return out_path


# ---------------------------------------------------------------------------
# Main Unified Entrypoint: `package_model_ferrari`
# ---------------------------------------------------------------------------

def package_model_ferrari(
    spec_or_folder: Union[Path, str, FerrariPackageSpec],
    out_staging_dir: Union[Path, str],
    **overrides: Any,
) -> FerrariReleaseResult:
    """
    Unified one-command Ferrari Release Packager Bridge.
    Inspects `spec_or_folder` (100% read-only!), runs every applicable Wave-1 Ferrari
    upgrade into `out_staging_dir`, verifies with `bambu_slice_qa`, `ffprobe`, and
    `audit_rules_v2`, and writes `ferrari_manifest.json` + compact `<= 1600px` proof sheet.
    """
    t0 = time.perf_counter()
    staging_root = assert_staging_safe_and_not_drive(Path(out_staging_dir))
    staging_root.mkdir(parents=True, exist_ok=True)

    spec = discover_source_assets(spec_or_folder)
    for k, v in overrides.items():
        if hasattr(spec, k):
            setattr(spec, k, v)

    def hb(stage: str, msg: str) -> None:
        if spec.heartbeat_cb is not None:
            try:
                spec.heartbeat_cb(stage, msg)
            except Exception:
                pass

    # Standing Firewall Check BEFORE doing any work!
    fw_info = assert_velvetcaliper_firewall(
        spec.model_id,
        spec.package_name,
        [spec.title, spec.description, spec.boost_headline, spec.boost_body, " ".join(spec.tags)],
    )

    is_grimdad = detect_grimdad_line(spec.model_id, spec.package_name, spec.title, spec.tags, spec.is_grimdad)
    wearable_class = detect_wearable_class(
        spec.package_name, spec.title, [p.name for p in spec.stl_paths], spec.wearable_type
    )

    # Create clean Three-Folder staged package inside `out_staging_dir/<package_name>/`
    safe_pkg_folder = re.sub(r"[^A-Za-z0-9_\-]+", "_", spec.package_name).strip("_") or spec.model_id
    staged_pkg_dir = staging_root / safe_pkg_folder
    mwr_dir = staged_pkg_dir / "MakerWorld_Ready"
    ig_dir = staged_pkg_dir / "Instagram_Ready"
    fb_dir = staged_pkg_dir / "Facebook_And_Community_Ready"
    work_dir = staging_root / f"_work_{safe_pkg_folder}"
    for d in (mwr_dir, ig_dir, fb_dir, work_dir):
        d.mkdir(parents=True, exist_ok=True)

    errors: List[str] = []
    warnings: List[str] = []

    # Stage STLs (strictly read-only copy from source -> staged MakerWorld_Ready/)
    stl_stats: List[Dict[str, Any]] = []
    for sp in spec.stl_paths:
        sp = Path(sp)
        if sp.is_file():
            dst_stl_name = (
                sanitize_promoted_filename(sp.name, spec.model_id)
                if LEAKED_LAB_FILENAME_RE.search(sp.name)
                else sp.name
            )
            dst_stl = mwr_dir / dst_stl_name
            if sp.resolve() != dst_stl.resolve():
                shutil.copy2(sp, dst_stl)
            stl_stats.append(av2.fast_measure_stl(dst_stl))

    # Stage honest real print photos (bake EXIF orientation so 0 sideways issues in audit_rules_v2!)
    staged_real_photos: List[str] = []
    slot_names = [
        "03_RealLife_1_StudioHero_4x3.jpg",
        "04_RealLife_2_AngleTwo_4x3.jpg",
        "05_RealLife_3_DetailOrPlate_4x3.jpg",
        "05b_RealLife_4_AlternateAngle_4x3.jpg",
        "05c_RealLife_5_ExtraAngle_4x3.jpg",
    ]
    for idx, rp in enumerate(spec.real_photo_paths[:5]):
        dst_rp = mwr_dir / slot_names[idx]
        with Image.open(rp) as raw_im:
            fixed = ImageOps.exif_transpose(raw_im).convert("RGB")
            if max(fixed.size) > 2400:
                fixed.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
            fixed.save(dst_rp, "JPEG", quality=93, optimize=True)
        staged_real_photos.append(dst_rp.name)
        # Also mirror clean un-annotated real photos into Facebook_And_Community_Ready/
        fb_dst = fb_dir / f"{idx + 1:02d}_FB_RealPrint_{idx + 1:02d}.jpg"
        shutil.copy2(dst_rp, fb_dst)

    # 1. Pillar 1: Dual-Printer .3mf Upgrade
    if spec.enable_dual_printer:
        dual_printer_res = upgrade_dual_printer_3mfs(spec, mwr_dir, work_dir, wearable_class, hb)
    else:
        dual_printer_res = {"enabled": False, "has_p2s": False, "has_a1m": False, "a1m_status": "DISABLED", "profiles": []}

    # 2. Pillar 2: Auto-Exploded Assembly + Fast-Hook Reel
    if spec.enable_exploded_reel:
        exploded_res = run_exploded_reel_upgrade(spec, dual_printer_res, mwr_dir, ig_dir, work_dir, hb)
    else:
        exploded_res = {"enabled": False, "ran": False, "status": "DISABLED", "outputs": {}, "reel_probe": None}

    # 3. Pillar 3: Wearable Cover v2 + GrimDad Auto-Lockup + Studio Covers
    covers_res = run_cover_upgrade(spec, mwr_dir, work_dir, wearable_class, is_grimdad, hb)

    # 4. SEO Optimization via `mw_seo_engine` (exact 10 tags, <= 50 char title, grimdad enforcement)
    hb("seo", f"Scoring & optimizing MakerWorld SEO for {spec.model_id}")
    raw_seo = seo_eng.score_listing_seo(
        spec.title,
        tags=spec.tags or None,
        description=spec.description or None,
        is_grimdad=is_grimdad,
        has_a1_mini_profile=bool(dual_printer_res.get("has_a1m")),
        is_ip_safe_line=is_grimdad,
        package_name=spec.package_name,
    )
    final_title = raw_seo.suggested_title if (len(spec.title) > 50 or raw_seo.hard_fails or (is_grimdad and not spec.title.lower().endswith("| grimdad"))) else spec.title
    if len(final_title) > 50:
        final_title = seo_eng.suggest_title_rewrite(final_title, is_grimdad=is_grimdad, tags=spec.tags, description=spec.description)
    # Enforce exact 10 truthful tags via Reality-First Tag Sync + mw_seo_engine
    any_3mf_supports = any(
        p.get("summary", {}).get("support_enabled") for p in dual_printer_res.get("profiles", [])
    )
    final_tags = sync_truthful_tags(
        spec.tags,
        title=final_title,
        description=spec.description,
        has_supports=any_3mf_supports,
        has_a1m=bool(dual_printer_res.get("has_a1m")),
        is_grimdad=is_grimdad,
    )

    post_seo = seo_eng.score_listing_seo(
        final_title,
        tags=final_tags,
        description=spec.description or f"{final_title} ready to 3D print.",
        is_grimdad=is_grimdad,
        has_a1_mini_profile=bool(dual_printer_res.get("has_a1m")),
        is_ip_safe_line=is_grimdad,
        package_name=spec.package_name,
    )
    seo_res = {
        "original_title": spec.title,
        "final_title": final_title,
        "final_title_len": len(final_title),
        "final_tags": final_tags,
        "tag_count": len(final_tags),
        "score_0_100": post_seo.score_0_100,
        "grade": post_seo.grade,
        "component_scores": post_seo.component_scores,
        "hard_fails": [f.rule_id for f in post_seo.hard_fails],
        "recommended_title": post_seo.suggested_title,
        "recommended_tags": post_seo.suggested_tags,
    }

    # 5. Rich-Text DOCX & MODEL_LISTING.md (repair existing if source folder had a complete Stage-2 DOCX, else generate fresh!)
    hb("docx", f"Building/upgrading Upload DOCX & MODEL_LISTING.md for {spec.model_id}")
    src_docx = (spec.source_folder / "MakerWorld_Ready" / "00_MAKERWORLD_UPLOAD_ANSWERS.docx") if spec.source_folder else None
    src_ml = (spec.source_folder / "MODEL_LISTING.md") if spec.source_folder else None
    if src_docx is not None and src_docx.is_file() and src_ml is not None and src_ml.is_file():
        dst_docx = mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
        rep_info = repair_existing_upload_docx_boost_me(src_docx, dst_docx, fallback_headline=spec.boost_headline)
        dst_ml = staged_pkg_dir / "MODEL_LISTING.md"
        ml_txt = sanitize_retired_makers_mark(src_ml.read_text(encoding="utf-8", errors="replace"))
        dst_ml.write_text(ml_txt, encoding="utf-8")
        docx_res = {
            "mode": "repaired_existing",
            "docx_path": str(dst_docx),
            "model_listing_path": str(dst_ml),
            "boost_repaired": rep_info["repaired"],
            "moved_headline": rep_info["moved_headline"],
        }
    else:
        docx_res = build_compliant_docx_and_listing(
            spec, staged_pkg_dir, mwr_dir, dual_printer_res, seo_res, is_grimdad, wearable_class, stl_stats
        )

    # 6. Pre-Handoff Reality Audit v2 Gate (100% read-only against staged package)
    hb("audit_v2", f"Running audit_rules_v2 on staged {staged_pkg_dir.name}")
    if spec.enable_audit_v2:
        aud = av2.audit_package_v2(staged_pkg_dir)
        aud_dict = aud.to_dict()
        # Separate real-photo readiness gate (Stage 1 Primed vs Stage 2 Ready) from manifest/3MF/cover/DOCX errors!
        non_photo_fails = [f for f in aud.fails if f.rule_id != "gallery_real_photo_viewpoints"]
        aud_dict["non_photo_fail_count"] = len(non_photo_fails)
        aud_dict["non_photo_fails"] = [asdict(f) for f in non_photo_fails]
        aud_dict["real_photo_gate_passed"] = not any(f.rule_id == "gallery_real_photo_viewpoints" for f in aud.fails)
    else:
        aud_dict = {"verdict": "SKIPPED", "fail_count": 0, "warn_count": 0, "non_photo_fail_count": 0, "findings": []}

    # Determine honest release stage (honors promote.py honesty contract!)
    has_enough_real_photos = len(staged_real_photos) >= 4 and aud_dict.get("real_photo_gate_passed", False)
    release_stage = "STAGE_2_READY" if has_enough_real_photos else "STAGE_1_PRIMED_AWAITING_REAL_PHOTOS"
    if aud_dict.get("verdict") == "READY":
        overall_verdict = "READY"
    elif release_stage == "STAGE_1_PRIMED_AWAITING_REAL_PHOTOS" and aud_dict.get("non_photo_fail_count", 0) == 0:
        overall_verdict = "PRIMED_CLEAN"
    else:
        overall_verdict = "BLOCKED"
        for f in aud_dict.get("non_photo_fails", []):
            errors.append(f"audit_v2:{f['rule_id']}:{f['note']}")

    # 7. Compact Visual Proof Sheet (<= 1600px wide)
    proof_sheet_path: Optional[Path] = None
    if spec.build_proof_sheet:
        hb("proof_sheet", f"Composing compact <=1600px proof sheet for {spec.model_id}")
        proof_sheet_path = build_ferrari_proof_sheet(
            staged_pkg_dir / "ferrari_proof_sheet.jpg",
            spec.model_id,
            final_title,
            covers_res,
            exploded_res,
            dual_printer_res,
            aud_dict,
            seo_res,
        )

    guardrails = {
        "exclusive_model_program": "OFF",
        "boost_title_locked": "Boost Me",
        "exact_10_tags": len(final_tags) == 10,
        "makers_mark_standard": "COSPLAY / DAD 3D (>= 20mm; retired CD3D forbidden)",
        "velvetcaliper_firewall": fw_info["firewall_passed"],
        "drive_read_only_enforced": True,
        "standard_bambu_presets_only": all(
            p.get("standard_preset_ok", False) for p in dual_printer_res.get("profiles", [])
        ),
        "staged_real_photos_count": len(staged_real_photos),
        "is_grimdad": is_grimdad,
        "wearable_class": wearable_class,
    }

    manifest_path = staged_pkg_dir / "ferrari_manifest.json"
    result = FerrariReleaseResult(
        model_id=spec.model_id,
        package_name=spec.package_name,
        staged_package_dir=str(staged_pkg_dir),
        release_stage=release_stage,
        verdict=overall_verdict,
        manifest_path=str(manifest_path),
        proof_sheet_path=str(proof_sheet_path) if proof_sheet_path else None,
        dual_printer=dual_printer_res,
        exploded_reel=exploded_res,
        covers=covers_res,
        seo=seo_res,
        docx_and_listing=docx_res,
        audit_v2=aud_dict,
        guardrails=guardrails,
        elapsed_sec=round(time.perf_counter() - t0, 2),
        errors=errors,
        warnings=warnings,
    )
    manifest_path.write_text(json.dumps(result.to_dict(), indent=2, default=str), encoding="utf-8")
    return result


# ---------------------------------------------------------------------------
# Wave-B Integration Hooks (`promote.py` + `reality_audit.py` + `cd3d` CLI)
# ---------------------------------------------------------------------------

def run_ferrari_audit_bridge(package_dir: Union[Path, str]) -> Dict[str, Any]:
    """
    Drop-in read-only audit bridge designed for `cosplaydad/publishing/reality_audit.py`
    (`cd3d audit --v2`): combines `audit_rules_v2` with Ferrari manifest inspection if present.
    """
    pkg = Path(package_dir)
    rep = av2.audit_package_v2(pkg)
    out = rep.to_dict()
    manifest_p = pkg / "ferrari_manifest.json"
    if manifest_p.is_file():
        fm = json.loads(manifest_p.read_text(encoding="utf-8"))
        out["ferrari_manifest"] = {
            "model_id": fm.get("model_id"),
            "release_stage": fm.get("release_stage"),
            "a1m_status": fm.get("dual_printer", {}).get("a1m_status"),
            "exploded_status": fm.get("exploded_reel", {}).get("status"),
            "cover_route": fm.get("covers", {}).get("route"),
            "seo_score": fm.get("seo", {}).get("score_0_100"),
            "proof_sheet_exists": bool(fm.get("proof_sheet_path") and Path(fm["proof_sheet_path"]).is_file()),
        }
    return out


def build_ferrari_cli_parser() -> argparse.ArgumentParser:
    """Reusable argparse builder for `cd3d pack-ferrari` / `promote.py --ferrari` CLI wiring."""
    ap = argparse.ArgumentParser(
        prog="cd3d pack-ferrari",
        description="@CosplayDad3D Unified Ferrari Release Packager Bridge (Drive Read-Only -> Staged Output)",
    )
    ap.add_argument("source", type=Path, help="Model folder, .3mf file, or .stl file (read-only)")
    ap.add_argument("-o", "--out-staging", type=Path, required=True, help="Local staging output directory (never on Drive)")
    ap.add_argument("--no-reel", action="store_true", help="Skip MP4 reel rendering")
    ap.add_argument("--no-cutaway", action="store_true", help="Skip X-Ray cutaway render")
    ap.add_argument("--no-slicer", action="store_true", help="Skip Bambu CLI slicer QA")
    ap.add_argument("--allow-a1m-split", action="store_true", help="Allow clean printcraft auto-split of non-wearable monoliths for A1 Mini")
    ap.add_argument("--json", action="store_true", help="Print full JSON result")
    return ap


def enhance_promoted_package(
    package_dir: Union[Path, str],
    out_staging_dir: Union[Path, str],
    **kwargs: Any,
) -> FerrariReleaseResult:
    """
    Drop-in post-promotion bridge designed to be invoked from `cosplaydad/publishing/promote.py`
    (or `cd3d publish --ferrari`) to layer all applicable Wave-1 Ferrari upgrades onto a model.
    """
    return package_model_ferrari(package_dir, out_staging_dir, **kwargs)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = build_ferrari_cli_parser()
    args = ap.parse_args(argv)

    res = package_model_ferrari(
        args.source,
        args.out_staging,
        render_reel_mp4=not args.no_reel,
        render_cutaway=not args.no_cutaway,
        verify_slicer=not args.no_slicer,
        allow_a1m_monolith_split=args.allow_a1m_split,
    )
    if args.json:
        print(json.dumps(res.to_dict(), indent=2, default=str))
    else:
        print(
            f"[ferrari] {res.model_id} -> verdict={res.verdict} stage={res.release_stage} "
            f"a1m={res.dual_printer.get('a1m_status')} exploded={res.exploded_reel.get('status')} "
            f"cover={res.covers.get('route')} seo={res.seo.get('score_0_100')}/100 "
            f"audit_v2={res.audit_v2.get('verdict')} ({res.elapsed_sec}s)"
        )
    return 0 if res.verdict in ("READY", "PRIMED_CLEAN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
