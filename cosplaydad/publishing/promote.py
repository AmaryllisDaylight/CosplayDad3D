#!/usr/bin/env python3
r"""
@CosplayDad3D — MakerWorld_Primed -> MakerWorld_Ready Promotion Engine
======================================================================
Promotes a Stage-1 `MakerWorld_Primed/` cosplay accessory pack (`MW_101`–`MW_117`)
into a full Stage-2 `MakerWorld_Ready/` upload package PLUS a clean, un-annotated
`Facebook_And_Community_Ready/` kit ONLY after genuine physical 3D-printed camera
photos are present.

STRICT HONESTY & SAFETY GUARDRAILS:
  - REFUSES to create `MakerWorld_Ready/` or `Facebook_And_Community_Ready/` unless
    at least 2 genuine physical 3D-printed camera photos exist!
  - NEVER masquerades CAD renders, clay proofs, or Bambu plate previews as real
    print photos (`00_*FLAGGED*`, `01_*Complete_Catalog*`, `02_*Group_Hero_Clay*`,
    `03_*`, `04_*`, `05_*Bespoke_Heroes*`, `06_CAD_*`..`09_Bambu_*` are strictly
    rejected as non-photo CAD proofs).
  - ONLY operates on `MW_101`–`MW_117` character accessory packs. Strictly blocks
    `MW_01`–`MW_99` (legacy/AL-locked models) and `MW_100` (Genshin protected STLs).
  - NEVER modifies `.stl` files, `.3mf` originals, `ACCESSORY_MANIFEST.json`,
    `MODEL_LISTING.md`, or `07_Real_Print_Photos/` source files.

Usage:
  python scripts/promote_primed_to_ready.py --target MW_106 C001
  python scripts/promote_primed_to_ready.py --target MW_106 C001 --photos-dir C:\path\to\shots
  python scripts/promote_primed_to_ready.py --target MW_106 C001 --dry-run
  python scripts/promote_primed_to_ready.py --target MW_106 C001 --no-sync --json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docx import Document
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_makerworld_primed as primed_mod  # noqa: E402
import path_config  # noqa: E402
import sync_cosplay_catalog as catalog_mod  # noqa: E402
from build_facebook_community_ready import URL_PLACEHOLDER, assert_zero_urls  # noqa: E402
from emberstage_ingest import CAD_RENDER_FILENAME_RE  # noqa: E402


# ---------------------------------------------------------------------------
# Constants & Strict Honesty Rules
# ---------------------------------------------------------------------------

ALLOWED_SERIES_RE = re.compile(r"^MW_(?:10[1-9]|11[0-7])$")
CHAR_CODE_RE = re.compile(r"^C\d{3}$")

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
MIN_REAL_PHOTOS = 2
MAX_REALLIFE_SLOTS = 3
MAX_FB_PHOTOS = 5

WEB_COVER_SIZE = (2400, 1800)  # 4:3
APP_COVER_SIZE = (1800, 2400)  # 3:4
REALLIFE_MAX_W = 2400
REALLIFE_MAX_H = 1800
FB_MAX_EDGE = 2400

# Strict CAD-proof & non-real-photo filename patterns (NEVER accepted as real prints)
CAD_PROOF_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"^00_.*flagged", re.IGNORECASE),
    re.compile(r"^01_.*complete_catalog", re.IGNORECASE),
    re.compile(r"^02_.*group_hero_clay", re.IGNORECASE),
    re.compile(r"^03_", re.IGNORECASE),
    re.compile(r"^04_", re.IGNORECASE),
    re.compile(r"^05_.*bespoke_heroes", re.IGNORECASE),
    re.compile(r"^0[12]_cover_", re.IGNORECASE),
    re.compile(r"^0[6-9]_(?:cad|bambu)_", re.IGNORECASE),
    re.compile(
        r"(?:^|[_\-\s])(cad|clay|matcap|mannequin|bambu_3mf_plates|bespoke_heroes|"
        r"complete_catalog|proof_sheet|contact_sheet|flagged|render|infographic|"
        r"callout|story|cta|banner|preview)(?:[_\-\s.]|$)",
        re.IGNORECASE,
    ),
    re.compile(r"_proof\.", re.IGNORECASE),
)

HERO_HINT_RE = re.compile(r"(hero|front|full|main|shot01|01_hero|finished|glam)", re.IGNORECASE)
PEI_HINT_RE = re.compile(r"(pei|build[_\-]?plate|plate|bed|fresh[_\-]?print|raw[_\-]?print)", re.IGNORECASE)
DETAIL_HINT_RE = re.compile(r"(rear|back|mount|detail|wear|worn|close|fit|magnet|pin|clip)", re.IGNORECASE)

DEFAULT_PHOTO_SLOTS: list[dict[str, str]] = [
    {
        "slot": "01_Cover_Web_4x3_2400x1800.jpg",
        "aspect": "4:3 (2400x1800)",
        "mw_slot": "Step 2 -> * Web/App cover 4:3",
        "rule": "Finished real physical print hero layout (auto center-cropped & lightly studio-leveled from Photo #1)",
    },
    {
        "slot": "02_Cover_App_3x4_1800x2400.jpg",
        "aspect": "3:4 (1800x2400)",
        "mw_slot": "Step 2 -> App cover 3:4",
        "rule": "Vertical mobile hero crop of real physical print from Photo #1 (natural FDM texture, zero fake text)",
    },
    {
        "slot": "03_RealLife_Hero_Shot_4x3.jpg",
        "aspect": "4:3 (2400x1800)",
        "mw_slot": "Step 2 -> * Real life photos (#1)",
        "rule": "100% UN-ANNOTATED REAL CAMERA PHOTO — ZERO text, lines, badges, or background swaps!",
    },
    {
        "slot": "04_Bambu_PEI_BuildPlate_4x3.jpg",
        "aspect": "4:3 (2400x1800)",
        "mw_slot": "Step 2 -> * Real life photos (#2) AND Step 3 .3mf Cover",
        "rule": "100% UN-ANNOTATED REAL CAMERA PHOTO of freshly printed parts sitting directly on Bambu Textured PEI plate!",
    },
    {
        "slot": "05_Rear_Mount_And_Wear_Detail_4x3.jpg",
        "aspect": "4:3 (2400x1800)",
        "mw_slot": "Step 2 -> * Real life photos (#3)",
        "rule": "100% UN-ANNOTATED REAL CAMERA PHOTO flipping hero parts over to show hidden magnet/pin/clip mounts or in-wear test fit!",
    },
]


@dataclass
class PhotoScanResult:
    scan_dir: Path
    real_photos: list[Path]
    ignored_cad_proofs: list[str]
    invalid_images: list[str]


# ---------------------------------------------------------------------------
# Path & Series Guardrails
# ---------------------------------------------------------------------------

def validate_target_ids(series: str, code: str) -> tuple[str, str]:
    s = str(series or "").strip().upper()
    c = str(code or "").strip().upper()

    if any(tok in s for tok in ("..", "/", "\\", "\x00")) or any(tok in c for tok in ("..", "/", "\\", "\x00")):
        raise PermissionError(f"Path traversal blocked in target arguments: series='{series}', code='{code}'")

    if s == "MW_100":
        raise PermissionError(
            "BLOCKED: MW_100 (Genshin Accessories) is strictly protected from automated promotion here. "
            "Only MW_101–MW_117 cosplay accessory packs are permitted."
        )

    m_mw = re.match(r"^MW_0*(\d+)", s)
    if m_mw and int(m_mw.group(1)) < 100:
        raise PermissionError(
            f"BLOCKED: {s} is in MW_01–MW_99 (legacy / AL-locked MakerWorld models). "
            "promote_primed_to_ready.py ONLY operates on MW_101–MW_117 cosplay accessory packs!"
        )

    if not ALLOWED_SERIES_RE.match(s):
        raise ValueError(
            f"Invalid series '{series}'. Expected MW_101 through MW_117 (MW_01–MW_99 and MW_100 are blocked)."
        )

    if not CHAR_CODE_RE.match(c):
        raise ValueError(f"Invalid character code '{code}'. Expected format C001..C999.")

    return s, c


def resolve_char_dir(mw_root: Path, series: str, code: str) -> Path:
    s, c = validate_target_ids(series, code)
    mw_res = mw_root.resolve()
    if not mw_res.is_dir():
        raise FileNotFoundError(f"04_MakerWorld_Models directory not found at {mw_res}")

    char_dir = primed_mod.find_char_dir(mw_res, s, c).resolve()
    if mw_res not in char_dir.parents:
        raise PermissionError(f"Resolved character directory escapes 04_MakerWorld_Models: {char_dir}")

    if not (char_dir / "ACCESSORY_MANIFEST.json").is_file():
        raise FileNotFoundError(f"Missing ACCESSORY_MANIFEST.json inside {char_dir}")

    return char_dir


# ---------------------------------------------------------------------------
# Real Print Photo Discovery & Honesty Filtering
# ---------------------------------------------------------------------------

def is_cad_proof_filename(filename: str) -> bool:
    """Return True if filename matches ANY known CAD proof, render, cover, or flagged sheet."""
    for pat in CAD_PROOF_PATTERNS:
        if pat.search(filename):
            return True
    if CAD_RENDER_FILENAME_RE.search(filename):
        return True
    return False


def _validate_image_file(path: Path) -> bool:
    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im2:
            w, h = im2.size
            return w >= 100 and h >= 100
    except Exception:
        return False


def _order_real_photos(photos: list[Path]) -> list[Path]:
    """Order real camera photos cleanly: Hero -> PEI Build Plate -> Rear Mount/Detail -> remaining."""
    if len(photos) <= 1:
        return list(photos)

    remaining = sorted(photos, key=lambda p: p.name.lower())
    ordered: list[Path] = []

    # 1. Pick Hero (Photo #1)
    hero_cands = [p for p in remaining if HERO_HINT_RE.search(p.name) and not PEI_HINT_RE.search(p.name)]
    if hero_cands:
        hero = hero_cands[0]
    else:
        non_pei = [p for p in remaining if not PEI_HINT_RE.search(p.name)]
        hero = non_pei[0] if non_pei else remaining[0]
    ordered.append(hero)
    remaining = [p for p in remaining if p != hero]

    # 2. Pick PEI Build Plate (Photo #2) if available
    pei_cands = [p for p in remaining if PEI_HINT_RE.search(p.name)]
    if pei_cands:
        ordered.append(pei_cands[0])
        remaining = [p for p in remaining if p != pei_cands[0]]

    # 3. Pick Rear Mount / Wear Detail next if available
    detail_cands = [p for p in remaining if DETAIL_HINT_RE.search(p.name)]
    for dp in detail_cands:
        ordered.append(dp)
    remaining = [p for p in remaining if p not in detail_cands]

    ordered.extend(remaining)
    return ordered


def scan_real_print_photos(char_dir: Path, photos_dir: Path | None = None) -> PhotoScanResult:
    """Scan either `--photos-dir` or `<char_dir>/07_Real_Print_Photos/` for genuine physical print photos."""
    if photos_dir is not None:
        scan_dir = photos_dir.resolve()
        if not scan_dir.is_dir():
            raise FileNotFoundError(f"Specified --photos-dir does not exist: {scan_dir}")
    else:
        scan_dir = char_dir / "07_Real_Print_Photos"
    real_photos: list[Path] = []
    ignored_cad: list[str] = []
    invalid_imgs: list[str] = []

    if not scan_dir.is_dir():
        return PhotoScanResult(scan_dir=scan_dir, real_photos=[], ignored_cad_proofs=[], invalid_images=[])

    for entry in sorted(scan_dir.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_file():
            continue
        if entry.suffix.lower() not in IMAGE_EXTS:
            continue
        if is_cad_proof_filename(entry.name):
            ignored_cad.append(entry.name)
            continue
        if not _validate_image_file(entry):
            invalid_imgs.append(entry.name)
            continue
        real_photos.append(entry)

    return PhotoScanResult(
        scan_dir=scan_dir,
        real_photos=_order_real_photos(real_photos),
        ignored_cad_proofs=ignored_cad,
        invalid_images=invalid_imgs,
    )


def parse_checklist_photo_slots(checklist_path: Path) -> list[dict[str, str]]:
    """Extract the exact 5 photo slots from `00_PRINT_AND_PHOTO_CHECKLIST.md` Section 3."""
    if not checklist_path.is_file():
        return list(DEFAULT_PHOTO_SLOTS)

    txt = checklist_path.read_text(encoding="utf-8", errors="replace")
    slots: list[dict[str, str]] = []
    for line in txt.splitlines():
        line_s = line.strip()
        if not line_s.startswith("| [ ] | **`0"):
            continue
        cols = [c.strip() for c in line_s.strip("|").split("|")]
        if len(cols) < 5:
            continue
        clean = lambda s: re.sub(r"[`*]+", "", s).strip()
        slots.append(
            {
                "slot": clean(cols[1]),
                "aspect": clean(cols[2]),
                "mw_slot": clean(cols[3]),
                "rule": clean(cols[4]),
            }
        )
    return slots if len(slots) >= 5 else list(DEFAULT_PHOTO_SLOTS)


# ---------------------------------------------------------------------------
# Image Preparation (Covers + Un-Annotated Real-Life & Community Prints)
# ---------------------------------------------------------------------------

def _open_oriented_rgb(path: Path) -> Image.Image:
    with Image.open(path) as raw:
        im = ImageOps.exif_transpose(raw)
        if im.mode != "RGB":
            im = im.convert("RGB")
        else:
            im = im.copy()
    return im


def _light_studio_level(im: Image.Image) -> Image.Image:
    """Subtle studio exposure & micro-contrast polish preserving natural FDM layer texture."""
    auto = ImageOps.autocontrast(im, cutoff=(0.5, 0.5))
    blended = Image.blend(im, auto, alpha=0.35)
    blended = ImageEnhance.Contrast(blended).enhance(1.04)
    blended = ImageEnhance.Color(blended).enhance(1.04)
    blended = blended.filter(ImageFilter.UnsharpMask(radius=1.0, percent=24, threshold=3))
    return blended


def _center_crop_aspect(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    w, h = im.size
    target_ratio = target_w / target_h
    cur_ratio = w / h
    if abs(cur_ratio - target_ratio) < 1e-4:
        return im
    if cur_ratio > target_ratio:
        new_w = max(1, int(round(h * target_ratio)))
        left = (w - new_w) // 2
        return im.crop((left, 0, left + new_w, h))
    new_h = max(1, int(round(w / target_ratio)))
    top = (h - new_h) // 2
    return im.crop((0, top, w, top + new_h))


def build_cover_photo(src_path: Path, dst_path: Path, size: tuple[int, int]) -> tuple[int, int]:
    """Auto center-crop & lightly studio-level Photo #1 into exact cover dimensions (zero text/cutouts)."""
    im = _open_oriented_rgb(src_path)
    fitted = ImageOps.fit(im, size, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    leveled = _light_studio_level(fitted)
    leveled.save(dst_path, "JPEG", quality=94, subsampling=0, optimize=True)
    return leveled.size


def build_clean_reallife_4x3(src_path: Path, dst_path: Path) -> tuple[int, int]:
    """Clean un-annotated 4:3 real-life photo capped at 2400x1800 max (zero text, zero lines, zero overlays)."""
    im = _open_oriented_rgb(src_path)
    cropped = _center_crop_aspect(im, REALLIFE_MAX_W, REALLIFE_MAX_H)
    cw, ch = cropped.size
    if cw > REALLIFE_MAX_W or ch > REALLIFE_MAX_H:
        cropped = cropped.resize((REALLIFE_MAX_W, REALLIFE_MAX_H), Image.Resampling.LANCZOS)
    cropped.save(dst_path, "JPEG", quality=94, subsampling=0, optimize=True)
    return cropped.size


def build_clean_fb_photo(src_path: Path, dst_path: Path) -> tuple[int, int]:
    """Clean un-annotated native-aspect community photo capped at 2400px long edge (zero CAD/text/overlays)."""
    im = _open_oriented_rgb(src_path)
    w, h = im.size
    long_edge = max(w, h)
    if long_edge > FB_MAX_EDGE:
        scale = FB_MAX_EDGE / float(long_edge)
        im = im.resize(
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            Image.Resampling.LANCZOS,
        )
    im.save(dst_path, "JPEG", quality=94, subsampling=0, optimize=True)
    return im.size


# ---------------------------------------------------------------------------
# Upload Answers Stage-2 Update & Clean Community Post Draft
# ---------------------------------------------------------------------------

def copy_and_update_upload_answers_docx(
    src_docx: Path,
    dst_docx: Path,
    reallife_names: list[str],
    tmf_name: str,
) -> None:
    """Copy 00_MAKERWORLD_UPLOAD_ANSWERS.docx into MakerWorld_Ready/ and flip Stage-1 notices to Stage-2 Ready."""
    shutil.copy2(src_docx, dst_docx)
    try:
        doc = Document(dst_docx)
    except Exception:
        return

    slot_replacements = {
        "MAKERWORLD PRIMED (STAGE 1) — AWAITING 5 REAL PRINT PHOTOS FOR SLOTS 01–05": (
            "MAKERWORLD READY (STAGE 2) — REAL PHYSICAL PRINT PHOTOS VERIFIED & STAGED"
        ),
        "PENDING REAL PRINT PHOTO (see Checklist)": "READY NOW — Real physical print cover staged",
        "PENDING — Clean un-annotated camera photo ONLY": "READY NOW — Clean un-annotated real print photo",
        "PENDING — Clean print-on-PEI photo ONLY": "READY NOW — Clean un-annotated real print photo",
        "PENDING — Clean underside mount/wear photo ONLY": (
            "READY NOW — Clean un-annotated real print photo"
            if len(reallife_names) >= 3
            else "OPTIONAL — 2 real print photos staged (add 3rd detail shot anytime)"
        ),
        "03_RealLife_Hero_Shot_4x3.jpg": reallife_names[0] if len(reallife_names) >= 1 else "03_RealLife_Print_01_4x3.jpg",
        "04_Bambu_PEI_BuildPlate_4x3.jpg": reallife_names[1] if len(reallife_names) >= 2 else "04_RealLife_Print_02_4x3.jpg",
        "05_Rear_Mount_And_Wear_Detail_4x3.jpg": reallife_names[2] if len(reallife_names) >= 3 else "05_RealLife_Print_03_4x3.jpg",
        f"../06_Bambu_3MF_Profile/{tmf_name}": f"{tmf_name} (staged right inside MakerWorld_Ready/)",
    }

    def _replace_para(para: Any) -> None:
        txt = para.text
        updated = txt
        for old, new in slot_replacements.items():
            if old in updated:
                updated = updated.replace(old, new)
        if updated != txt:
            if len(para.runs) == 1:
                para.runs[0].text = updated
            else:
                para.text = updated

    for p in doc.paragraphs:
        _replace_para(p)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    _replace_para(p)

    doc.save(dst_docx)


def write_community_post_draft(
    fb_dir: Path,
    manifest: dict[str, Any],
    char_dir: Path,
    fb_photo_names: list[str],
) -> Path:
    """Write a clean, zero-spam, zero-URL-in-body `00_COMMUNITY_POST_DRAFT.md` for Facebook & Reddit communities."""
    project_id = str(manifest.get("project_id") or f"{manifest.get('series_code', '')}-{manifest.get('code', '')}")
    slug = str(manifest.get("slug") or char_dir.name)
    character_full = str(manifest.get("character") or slug)
    char_short = primed_mod.clean_character_short(character_full, slug)
    game_specific, game_short, rights_holder = primed_mod.resolve_specific_franchise(manifest)
    ip_tier = str(manifest.get("ip_tier") or "GREEN")
    series_code = str(manifest.get("series_code") or "")
    is_riot = (
        series_code in ("MW_107", "MW_108")
        or "riot" in rights_holder.lower()
        or ip_tier == "GREEN_FREE_ONLY"
    )

    pieces = manifest.get("pieces") or []
    stls = int(manifest.get("total_unique_stls", len(pieces)))
    pcs = int(manifest.get("total_printed_pieces", sum(int(p.get("print_qty", 1)) for p in pieces)))
    pla_g = float(manifest.get("total_full_costume_pla_g") or 0.0)
    curved = manifest.get("curved_hero_parts_mw99_style") or []
    b3 = manifest.get("bambu_3mf_profile") or {}
    plates = b3.get("plates") or []
    lh = float(b3.get("layer_height_mm", 0.12) or 0.12)

    all_text = " ".join(
        f"{p.get('file', '')} {p.get('mount_rig', '')} {p.get('body_zone', '')}" for p in pieces
    ).lower()
    has_halo = ("acrylic rod" in all_text) or ("halo" in all_text and "headband" in all_text)
    has_mask = "mask" in all_text and ("mannequin" in all_text or "temple elastic" in all_text or "cheek elastic" in all_text)
    has_dovetail = "dovetail" in all_text

    titles = primed_mod.build_seo_titles(
        project_id, char_short, game_specific, game_short, has_halo, has_mask, has_dovetail
    )
    primary_title = titles[0]

    support_note = (
        f"Flat hardware prints with Supports OFF; {len(curved)} body-contoured curved hero piece(s) print Face-UP with Tree Auto build-plate-only supports on the underside."
        if curved
        else "All flat hardware prints directly on Bambu Textured PEI with Supports OFF."
    )

    variant_a_body = (
        f"Just pulled this {char_short} ({game_specific}) cosplay hardware kit off the Bambu Textured PEI plate! "
        f"Coded every piece from scratch in parametric CAD so all the brooch pin bays, magnet pockets, and strap bridges "
        f"are recessed into the back instead of fighting hot glue on a finished paint job.\n\n"
        f"Quick print specs from the bench:\n"
        f"- Kit size: {stls} unique STLs ({pcs} total printed pieces) across {len(plates)} pre-arranged plates\n"
        f"- Filament used: ~{pla_g:.1f}g PLA total at {lh:.2f} mm layer height (3 walls, 15% Gyroid)\n"
        f"- Supports: {support_note}\n"
        f"- Includes a 4-page illustrated Print & Mount Guide + Non-Affiliate Hardware BOM\n\n"
        f"Dropped the free MakerWorld STL + Bambu .3mf print profile link in the first comment if anyone is building this cosplay!"
    )

    variant_b_body = (
        f"Finished test-printing the full cosplay accessory hardware kit for {char_short} ({game_specific})! "
        f"Every brooch, trim, and hero accent has concealed rear hardware mounts built straight into the geometry "
        f"(recessed magnet pockets, bar-pin bays, stitch tunnels, and underside clip bridges) plus crisp paint V-grooves "
        f"so acrylic washes stay clean without needing clear resin.\n\n"
        f"Shared the free 3D print files and Bambu profile link in the first comment — hope this saves some con-crunch hours!"
    )

    variant_c_body = (
        f"Test-printed a complete {stls}-part parametric cosplay hardware kit for {char_short} ({game_specific}) — "
        f"{pcs} printed pieces totaling ~{pla_g:.1f}g PLA across {len(plates)} plates at {lh:.2f} mm layers on Textured PEI. "
        f"{support_note}\n\n"
        f"Uploaded the free STL pack, Bambu .3mf profile, and illustrated hardware BOM guide on MakerWorld under @CosplayDad3D "
        f"(search '{primary_title}') if anyone wants to print a set."
    )

    # Strict guardrails: ZERO URLs in any main post body, and 100% IP-safe
    assert_zero_urls("Variant A Body", variant_a_body)
    assert_zero_urls("Variant B Body", variant_b_body)
    assert_zero_urls("Variant C Body", variant_c_body)
    primed_mod.assert_ip_safe(variant_a_body, f"{project_id} FB Variant A")
    primed_mod.assert_ip_safe(variant_b_body, f"{project_id} FB Variant B")
    primed_mod.assert_ip_safe(variant_c_body, f"{project_id} FB Variant C")

    comment_a = (
        f"Free STL + Bambu Studio .3mf Print Profile + PDF Hardware BOM on MakerWorld:\n"
        f"{URL_PLACEHOLDER}\n\n"
        f"Tip: On mobile, tap Collect / Save on MakerWorld so it syncs straight to Bambu Studio on your PC."
    )

    comment_b = (
        f"Free 3D Print Files + Illustrated Print & Mount Guide on MakerWorld:\n"
        f"{URL_PLACEHOLDER}\n\n"
        f"More cosplay hardware builds on IG: @cosplaydad3d"
    )

    lines: list[str] = [
        f"# {project_id} — {char_short} ({game_specific}) — Clean Community Post Draft",
        "",
        "> **MEDIA GUARDRAIL**: Attach ONLY the clean, un-annotated real-life print photos in this folder (ZERO CAD renders, ZERO text overlays, ZERO spam).",
        "> **LINK GUARDRAIL**: Main post bodies below contain **0 external URLs** to stay 100% group-mod safe and avoid outbound-link reach throttling. Put the live MakerWorld link in the **1st Comment** only (or use Variant C in strict no-link groups).",
        "",
    ]
    if is_riot:
        lines.extend(
            [
                "> **RIOT GAMES LEGAL JIBBER JABBER (`GREEN_FREE_ONLY`)**: 100% FREE non-commercial fan cosplay download ONLY. Never mention paid shops or commercial tiers.",
                "",
            ]
        )

    lines.append("## Staged Clean Real-Life Print Photos (Attach These Only)")
    lines.append("")
    for fn in fb_photo_names:
        lines.append(f"- `{fn}`")
    lines.append("")

    lines.extend(
        [
            "## Variant A — Bambu Lab & 3D Printing Facebook Groups",
            "",
            "### Main Post Body (0 URLs)",
            "```text",
            variant_a_body,
            "```",
            "",
            "### 1st Comment (Paste After Publishing)",
            "```text",
            comment_a,
            "```",
            "",
            "## Variant B — Cosplay & Prop Builder Groups",
            "",
            "### Main Post Body (0 URLs)",
            "```text",
            variant_b_body,
            "```",
            "",
            "### 1st Comment (Paste After Publishing)",
            "```text",
            comment_b,
            "```",
            "",
            "## Variant C — Strict No-Link Groups & Reddit (100% Plain-Text Safe)",
            "",
            "### Main Post Body (0 URLs Anywhere)",
            "```text",
            variant_c_body,
            "```",
            "",
        ]
    )

    out_path = fb_dir / "00_COMMUNITY_POST_DRAFT.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# Core Promotion Engine
# ---------------------------------------------------------------------------

def _is_primed_complete(primed_dir: Path) -> bool:
    if not primed_dir.is_dir():
        return False
    for fn in primed_mod.EXPECTED_FILES:
        fp = primed_dir / fn
        if not fp.is_file() or fp.stat().st_size == 0:
            return False
    return True


def promote_primed_to_ready(
    series: str,
    code: str,
    photos_dir: Path | None = None,
    dry_run: bool = False,
    no_sync: bool = False,
    drive_root: Path | None = None,
) -> dict[str, Any]:
    """
    Validate real physical print photos and promote `MakerWorld_Primed/` -> `MakerWorld_Ready/`
    plus clean `Facebook_And_Community_Ready/`.

    STRICT HONESTY RULE: Refuses to create `MakerWorld_Ready/` if `< 2` real print photos exist!
    """
    s, c = validate_target_ids(series, code)
    d_root = Path(drive_root).resolve() if drive_root is not None else path_config.find_drive_root().resolve()
    mw_root = d_root / "04_MakerWorld_Models"
    char_dir = resolve_char_dir(mw_root, s, c)

    manifest = json.loads((char_dir / "ACCESSORY_MANIFEST.json").read_text(encoding="utf-8"))
    project_id = str(manifest.get("project_id") or f"{s}-{c}")
    character = str(manifest.get("character") or char_dir.name)
    primed_dir = char_dir / "MakerWorld_Primed"
    ready_dir = char_dir / "MakerWorld_Ready"
    fb_dir = char_dir / "Facebook_And_Community_Ready"

    # Step 2: Verify MakerWorld_Primed/ exists (auto-build via build_makerworld_primed.py if missing)
    primed_auto_built = False
    if not _is_primed_complete(primed_dir):
        if dry_run:
            primed_auto_built = False
        else:
            primed_mod.build_primed_kit(char_dir)
            primed_auto_built = True

    checklist_path = primed_dir / "00_PRINT_AND_PHOTO_CHECKLIST.md"
    shot_list = parse_checklist_photo_slots(checklist_path)

    # Step 3: Scan for REAL physical print photos
    scan = scan_real_print_photos(char_dir, photos_dir=photos_dir)

    # Step 4: STRICT HONESTY GATE — REFUSE if < 2 genuine physical print photos!
    if len(scan.real_photos) < MIN_REAL_PHOTOS:
        msg = (
            f"REFUSED: Found {len(scan.real_photos)} genuine real-camera 3D-printed photo(s) in "
            f"'{scan.scan_dir}' (minimum {MIN_REAL_PHOTOS} required). "
            f"MakerWorld_Ready/ was NOT created — CAD renders and clay proofs cannot masquerade as real print photos!"
        )
        return {
            "ok": False,
            "promoted": False,
            "needs_real_photos": True,
            "dry_run": dry_run,
            "series": s,
            "code": c,
            "project_id": project_id,
            "character": character,
            "char_dir": str(char_dir),
            "photos_dir": str(scan.scan_dir),
            "found_real_photos": len(scan.real_photos),
            "real_photo_names": [p.name for p in scan.real_photos],
            "min_required": MIN_REAL_PHOTOS,
            "ignored_cad_proofs": scan.ignored_cad_proofs,
            "invalid_images": scan.invalid_images,
            "primed_auto_built": primed_auto_built,
            "shot_list": shot_list,
            "message": msg,
        }

    # Verify CLI-verified .3mf exists in 06_Bambu_3MF_Profile/
    tmf_dir = char_dir / "06_Bambu_3MF_Profile"
    tmf_files = sorted(tmf_dir.glob("*.3mf")) if tmf_dir.is_dir() else []
    if not tmf_files:
        raise FileNotFoundError(f"Missing CLI-verified .3mf inside {tmf_dir}")
    tmf_src = tmf_files[0]
    if not zipfile.is_zipfile(tmf_src):
        raise ValueError(f"Invalid/corrupted .3mf zip archive: {tmf_src}")

    if dry_run:
        return {
            "ok": True,
            "promoted": False,
            "would_promote": True,
            "needs_real_photos": False,
            "dry_run": True,
            "series": s,
            "code": c,
            "project_id": project_id,
            "character": character,
            "char_dir": str(char_dir),
            "photos_dir": str(scan.scan_dir),
            "found_real_photos": len(scan.real_photos),
            "real_photo_names": [p.name for p in scan.real_photos],
            "ignored_cad_proofs": scan.ignored_cad_proofs,
            "primed_complete": _is_primed_complete(primed_dir),
            "tmf_file": tmf_src.name,
            "message": (
                f"DRY RUN OK: Found {len(scan.real_photos)} genuine real print photos for {project_id}. "
                f"Ready to promote into MakerWorld_Ready/ and Facebook_And_Community_Ready/."
            ),
        }

    # Step 5A: Create & populate MakerWorld_Ready/
    ready_dir.mkdir(parents=True, exist_ok=True)
    created_ready_files: list[str] = []

    # 1. Covers from Photo #1 (auto center-cropped & lightly studio-leveled; zero text/cutouts)
    photo_hero = scan.real_photos[0]
    cov_web = ready_dir / "01_Cover_Web_4x3_2400x1800.jpg"
    cov_app = ready_dir / "02_Cover_App_3x4_1800x2400.jpg"
    web_dims = build_cover_photo(photo_hero, cov_web, WEB_COVER_SIZE)
    app_dims = build_cover_photo(photo_hero, cov_app, APP_COVER_SIZE)
    created_ready_files.extend([cov_web.name, cov_app.name])

    # 2. Clean un-annotated 03_RealLife_Print_01_4x3.jpg .. 05_RealLife_Print_03_4x3.jpg
    # Remove any stale 03..05_RealLife_* before writing fresh set
    for old_rl in list(ready_dir.glob("0[345]_RealLife_*")):
        if old_rl.is_file():
            old_rl.unlink()

    reallife_names: list[str] = []
    for idx, src_photo in enumerate(scan.real_photos[:MAX_REALLIFE_SLOTS], start=1):
        slot_num = 2 + idx  # 03, 04, 05
        out_name = f"{slot_num:02d}_RealLife_Print_{idx:02d}_4x3.jpg"
        out_path = ready_dir / out_name
        build_clean_reallife_4x3(src_photo, out_path)
        reallife_names.append(out_name)
        created_ready_files.append(out_name)

    # 3. Copy 00_MAKERWORLD_UPLOAD_ANSWERS.docx (updated to Stage-2 Ready)
    src_docx = primed_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    dst_docx = ready_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    if not src_docx.is_file():
        raise FileNotFoundError(f"Missing {src_docx} in MakerWorld_Primed/")
    copy_and_update_upload_answers_docx(src_docx, dst_docx, reallife_names, tmf_src.name)
    created_ready_files.append(dst_docx.name)

    # 4. Copy 06_..09_ CAD preview & Bambu plate slides + 10_DOC_Print_And_Mount_Guide_BOM.pdf
    for pattern in ("06_*", "07_*", "08_*", "09_*", "10_DOC_*.pdf"):
        for fp in sorted(primed_dir.glob(pattern)):
            if fp.is_file():
                dst = ready_dir / fp.name
                shutil.copy2(fp, dst)
                created_ready_files.append(dst.name)

    # 5. Stage copy of CLI-verified .3mf from 06_Bambu_3MF_Profile/
    tmf_dst = ready_dir / tmf_src.name
    shutil.copy2(tmf_src, tmf_dst)
    created_ready_files.append(tmf_dst.name)

    # Step 5B: Create clean un-annotated Facebook_And_Community_Ready/ (ONLY real-life print photos!)
    fb_dir.mkdir(parents=True, exist_ok=True)
    # Clean any stale FB image files to guarantee ZERO CAD renders remain
    for old_img in list(fb_dir.iterdir()):
        if old_img.is_file() and old_img.suffix.lower() in IMAGE_EXTS:
            old_img.unlink()

    fb_photo_names: list[str] = []
    for idx, src_photo in enumerate(scan.real_photos[:MAX_FB_PHOTOS], start=1):
        fb_name = "01_FB_Hero_RealPrint.jpg" if idx == 1 else f"{idx:02d}_FB_Detail_{idx - 1:02d}.jpg"
        fb_out = fb_dir / fb_name
        build_clean_fb_photo(src_photo, fb_out)
        fb_photo_names.append(fb_name)

    fb_draft_path = write_community_post_draft(fb_dir, manifest, char_dir, fb_photo_names)
    fb_created_files = [fb_draft_path.name] + fb_photo_names

    # Step 5C: Auto-sync cosplay accessories catalog (unless --no-sync or custom --drive-root override)
    catalog_synced = False
    catalog_path = ""
    if not no_sync:
        default_drive = path_config.find_drive_root().resolve()
        if drive_root is None or d_root == default_drive:
            out_p, _, _ = catalog_mod.write_cosplay_catalog()
            catalog_synced = True
            catalog_path = str(out_p)

    return {
        "ok": True,
        "promoted": True,
        "needs_real_photos": False,
        "dry_run": False,
        "series": s,
        "code": c,
        "project_id": project_id,
        "character": character,
        "char_dir": str(char_dir),
        "ready_dir": str(ready_dir),
        "facebook_dir": str(fb_dir),
        "photos_dir": str(scan.scan_dir),
        "found_real_photos": len(scan.real_photos),
        "real_photo_names": [p.name for p in scan.real_photos],
        "ignored_cad_proofs": scan.ignored_cad_proofs,
        "primed_auto_built": primed_auto_built,
        "cover_web_dims": list(web_dims),
        "cover_app_dims": list(app_dims),
        "ready_files": sorted(set(created_ready_files)),
        "facebook_files": fb_created_files,
        "tmf_file": tmf_src.name,
        "catalog_synced": catalog_synced,
        "catalog_path": catalog_path,
        "message": (
            f"PROMOTED {project_id} ({character}) -> MakerWorld_Ready/ ({len(set(created_ready_files))} files) "
            f"& Facebook_And_Community_Ready/ ({len(fb_photo_names)} real photos + clean draft)!"
        ),
    }


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def _print_human_report(res: dict[str, Any]) -> None:
    if res.get("needs_real_photos"):
        print("=" * 76)
        print(f"[REFUSED] {res['project_id']} — {res['character']}")
        print("=" * 76)
        print(res["message"])
        print(f"  Scanned folder    : {res['photos_dir']}")
        print(f"  Real print photos : {res['found_real_photos']} / {res['min_required']} minimum required")
        if res.get("ignored_cad_proofs"):
            print(f"  Ignored CAD proofs: {len(res['ignored_cad_proofs'])} ({', '.join(res['ignored_cad_proofs'][:6])})")
        print("\nCapture genuine 3D-printed photos for the 5 slots from 00_PRINT_AND_PHOTO_CHECKLIST.md:")
        for i, item in enumerate(res.get("shot_list") or [], 1):
            print(f"  {i}. {item['slot']}  [{item['aspect']}]")
            print(f"     Slot : {item['mw_slot']}")
            print(f"     Rule : {item['rule']}")
        print("\nDrop real camera/EmberStage photos into 07_Real_Print_Photos/ (or pass --photos-dir <DIR>) and re-run!")
        return

    if res.get("dry_run"):
        print(f"[DRY-RUN OK] {res['project_id']} — {res['character']}")
        print(f"  Real photos found : {res['found_real_photos']} ({', '.join(res['real_photo_names'])})")
        print(f"  Ignored CAD proofs: {len(res.get('ignored_cad_proofs') or [])}")
        print(f"  Staged .3mf source: {res.get('tmf_file')}")
        print(f"  {res['message']}")
        return

    print("=" * 76)
    print(f"[PROMOTED] {res['project_id']} — {res['character']}")
    print("=" * 76)
    print(f"  MakerWorld_Ready/            : {res['ready_dir']} ({len(res['ready_files'])} files)")
    print(f"    Cover Web (4:3)            : 01_Cover_Web_4x3_2400x1800.jpg ({res['cover_web_dims'][0]}x{res['cover_web_dims'][1]})")
    print(f"    Cover App (3:4)            : 02_Cover_App_3x4_1800x2400.jpg ({res['cover_app_dims'][0]}x{res['cover_app_dims'][1]})")
    print(f"    Real-life photos used      : {res['found_real_photos']} ({', '.join(res['real_photo_names'])})")
    print(f"    Staged Bambu .3mf          : {res['tmf_file']}")
    print(f"  Facebook_And_Community_Ready/: {res['facebook_dir']} ({len(res['facebook_files'])} files — real photos ONLY)")
    print(f"  Catalog synced               : {'YES -> ' + res['catalog_path'] if res['catalog_synced'] else 'SKIPPED'}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="@CosplayDad3D — Promote MakerWorld_Primed/ -> MakerWorld_Ready/ (Strictly requires >= 2 real print photos)"
    )
    parser.add_argument(
        "--target",
        nargs=2,
        required=True,
        metavar=("SERIES", "CODE"),
        help="Target cosplay pack in MW_101..MW_117, e.g. --target MW_106 C001",
    )
    parser.add_argument(
        "--photos-dir",
        type=Path,
        default=None,
        help="Optional directory containing genuine physical 3D-printed photos (defaults to <char_dir>/07_Real_Print_Photos/)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate real print photos & targets without creating any files or directories",
    )
    parser.add_argument(
        "--no-sync",
        action="store_true",
        help="Skip running sync_cosplay_catalog.py after promotion",
    )
    parser.add_argument(
        "--drive-root",
        type=Path,
        default=None,
        help="Optional override for !cosplaydad3d root (for isolated temp testing)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON output to stdout",
    )
    args = parser.parse_args()

    try:
        res = promote_primed_to_ready(
            series=args.target[0],
            code=args.target[1],
            photos_dir=args.photos_dir,
            dry_run=args.dry_run,
            no_sync=args.no_sync,
            drive_root=args.drive_root,
        )
    except (PermissionError, ValueError, FileNotFoundError) as exc:
        err_payload = {"ok": False, "promoted": False, "needs_real_photos": False, "error": str(exc)}
        if args.json:
            print(json.dumps(err_payload, ensure_ascii=False))
        else:
            print(f"[ERROR] {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        err_payload = {"ok": False, "promoted": False, "needs_real_photos": False, "error": str(exc)}
        if args.json:
            print(json.dumps(err_payload, ensure_ascii=False))
        else:
            print(f"[FATAL] {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        _print_human_report(res)

    if res.get("needs_real_photos"):
        return 2
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
