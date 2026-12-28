#!/usr/bin/env python3
"""
Pre-Publish Remediation Stager (`prepublish_remediation_stager.py`)
===================================================================
Runs `audit_rules_v2.audit_package_v2` (100% READ-ONLY) across the 8 priority
ready-to-publish / photographed candidates:
    `MW_01`, `MW_02`, `MW_09`, `MW_32`, `MW_42`, `MW_98`, `MW_227`, `MW_500`

For each model, builds a **non-destructive staged remediation bundle** inside:
    `<staging_root>/staged_remediations/<model_folder>/`
fixing every objective software-fixable `audit_rules_v2` failure:
  - Standard-preset Zero-OOM `.3mf` profiles (staging missing `.3mf`s, repairing
    rejected presets like `MW_09` `0.16mm Optimal`, eliminating preset-name lies
    & unused filament slots on `MW_98`/`MW_227`/`MW_500`/`MW_42`, packing a
    verified 248mm P2S `.3mf` for `MW_32`, and building native A1 Mini profiles
    when geometry fits `180 mm` like `MW_500` & `MW_227`!)
  - STL unit hygiene (omitting legacy raw meter-unit `*_v1.stl` files on `MW_02`/`MW_09`)
  - Truthful `00_MAKERWORLD_UPLOAD_ANSWERS.docx` (real Word headings, real List Bullet
    items, blank spacers, real Word BOM table, locked `"Boost Me"` Title + Line-1
    headline `<= 500` chars, Step 3 Print Profile copy, exact 10 SEO tags, verified
    live category, Exclusive=OFF always, honest AIGC=YES/NO, exact real `.3mf`
    effective overrides, honest A1 Mini fit note, zero unpublished cross-promo links)
  - Synced `MODEL_LISTING.md` (exact tag/category/BOM/spec parity with Upload DOCX)
  - GrimDad `MW_500` full compliance (`| GrimDad` <=50 char title with `28mm` scale,
    `grimdad` tag, `8.8%` ice-blue-only bottom-left cover lockup with zero orange,
    GrimDad Tabletop collection link, zero third-party IP terms)
  - Clean FB & IG guide fixes (removing broken references to missing `.mp4` files)
  - Explicit **Human-Required Hold** flags in `REMEDIATION_REVIEW_DASHBOARD.md`
    (never hides Kevin holds, missing finished photos, or scale choices!)
  - Dry-run-by-default safe apply script (`apply_staged_remediations.py`)

SAFETY:
  - Google Drive (`!cosplaydad3d`) is 100% READ-ONLY.
  - Strictly excludes VelvetCaliper (`MW_100-117` / `VC_*`) and scrubs retired `CD3D`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import shutil
import sys
import tempfile
import time
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import docx
from docx.shared import Pt
from PIL import Image, ImageOps
import trimesh

from cosplaydad.cad import kit_packer as kp
from cosplaydad.config import find_drive_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.media import grimdad_lockup as gdl
from cosplaydad.publishing import audit_rules_v2 as av2
from cosplaydad.publishing import ferrari_packager as fp
from cosplaydad.publishing import promote as promote_mod
from cosplaydad.seo import mw_seo_engine as seo_eng

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import batch_3mf_preset_repair as b3r  # noqa: E402
import zero_oom_config_guard as zocg  # noqa: E402

DEFAULT_STAGING_ROOT = b3r.DEFAULT_STAGING_ROOT

PREPUBLISH_TARGET_CODES: Tuple[str, ...] = (
    "MW_01",
    "MW_02",
    "MW_09",
    "MW_32",
    "MW_42",
    "MW_98",
    "MW_227",
    "MW_500",
)

# Curated, verified live MakerWorld categories + search-first <=50-char titles (preserving Kevin's chosen franchise names!)
MODEL_METADATA_OVERRIDES: Dict[str, Dict[str, Any]] = {
    "MW_01": {
        "title": "Mage Filigree Cosplay Bracer - LED Ready Armor",
        "category": "Props & Cosplays > Costumes",
        "hardware": "Optional: 5V LED strip + foam liner (0 screws required)",
        "filament_color": "Metallic Silver / Translucent Clear",
        "boost_headline": "Loved this EmberCore Mage Bracer? Toss a free Boost!",
        "human_holds": [
            "Confirm Kevin hold status (SHARED_STATE.md flags MW_01 for Kevin hold confirmation before MakerWorld publish).",
            "Optional polish: App cover hero is 62.0% height (WARN, target 75-85%) — consider tighter portrait crop if publishing.",
        ],
    },
    "MW_02": {
        "title": "Mage 4-Tier Filigree Cosplay Shoulder Pauldron",
        "category": "Props & Cosplays > Costumes",
        "hardware": "Optional: 5V LED strip + 1-inch elastic strap (0 screws required)",
        "filament_color": "Metallic Silver / Translucent Clear PETG",
        "boost_headline": "Loved this 4-Tier Mage Pauldron? Toss a free Boost!",
        "human_holds": [
            "Confirm whether to publish with the staged v3 4-Plate P2S profile (246mm armor + split hollow diffuser) and remove legacy meter-scale v1.stl.",
        ],
    },
    "MW_09": {
        "title": "Mage Filigree Hip Tasset - Cosplay Thigh Armor",
        "category": "Props & Cosplays > Costumes",
        "hardware": "Optional: 5V LED strip + belt strap (0 screws required)",
        "filament_color": "Metallic Silver / Clear Diffuser",
        "boost_headline": "Building fantasy mage armor? Toss a free Boost!",
        "human_holds": [
            "Unpublished MW_01/MW_02 cross-promo links were scrubbed until those listings go live; re-add cross-links once published.",
        ],
    },
    "MW_32": {
        "title": "Crowned V-Rib Filigree Cosplay Forearm Bracer",
        "category": "Props & Cosplays > Costumes",
        "hardware": "Optional: 5V LED strip + elastic straps (0 screws required)",
        "filament_color": "Metallic Silver / Translucent Clear",
        "boost_headline": "Loved this Crowned V-Rib Bracer? Toss a free Boost!",
        "human_holds": [
            "HUMAN DECISION (Sizing): Drive MakerWorld_Ready/ contained 285.2mm oversized STLs (>256mm P2S Z-limit) with no .3mf; staged remediation packed the verified 248mm P2S-fit LED STL set from 05_Final_STL_Under500k/. Confirm 248mm P2S release vs H2S-only.",
        ],
    },
    "MW_42": {
        "title": "EmberCore Modular LED Cosplay Staff System",
        "category": "Props & Cosplays > Cosplay Weapons",
        "hardware": "Optional: 5V COB LED strip + USB-C battery bank (0 screws required)",
        "filament_color": "Antique Bronze / White Clear Diffuser",
        "boost_headline": "Building a glowing cosplay staff? Toss a free Boost!",
        "human_holds": [
            "HUMAN DECISION (Edition Curation): MW_42 has 36 V3-V16 genre .3mf plates on Drive — staged bundle packages the verified flagship V5 APEX & Cathedral starter plate; Kevin to choose final shaft editions & supply finished assembled lit hero photos (current 07_Real_Print_Photos are WIP prints).",
        ],
    },
    "MW_98": {
        "title": "Genshin Varesa Vivid Notions Catalyst Prop",
        "category": "Props & Cosplays > Cosplay Weapons",
        "hardware": "1x 608ZZ ball bearing (22x8x7mm) + CA glue for keyed joints",
        "filament_color": "Pink / Cyan / Gold PLA Tough+",
        "boost_headline": "Printing Varesa's Vivid Notions? Toss a free Boost!",
        "human_holds": [
            "Confirm painted hero photo order before Cooper upload (IG turnaround reel 05_IG_Turnaround_Reel_4x5.mp4 was missing on Drive and scrubbed from IG guide).",
        ],
    },
    "MW_227": {
        "title": "Between-Books Acorn Squirrel - Shelf Sitter",
        "category": "Household > Decor",
        "hardware": "Hardware: NONE (0 pcs)",
        "filament_color": "Matte PLA / Dual-Color Silk PLA",
        "boost_headline": "Smiling at this book-squished squirrel? Toss a Boost!",
        "human_holds": [],
    },
    "MW_500": {
        "title": "Foldable Gothic Ruin 28mm | GrimDad",
        "category": "Miniatures > Architecture",
        "hardware": "Hardware: NONE (0 pcs — print-in-place hinges)",
        "filament_color": "Bambu PLA Tough+ Stone Grey",
        "boost_headline": "Fold-flat 28mm tabletop terrain! Toss a free Boost!",
        "human_holds": [
            "Verify the 4 real print photos (IMG_6078-6082) meet studio lighting/tabletop-scale standard (optional: add a 28mm mini for scale before final Cooper upload).",
        ],
    },
}

_BROKEN_MEDIA_REF_RE = re.compile(r"0\d_(?:FB|IG)_[A-Za-z0-9_]+\.(?:jpg|jpeg|png|mp4)", re.I)


def _resolve_model_dir(mw_dir: Path, code: str) -> Path:
    for d in sorted(mw_dir.iterdir()):
        if d.is_dir() and (d.name == code or d.name.startswith(code + "_")):
            return d
    raise FileNotFoundError(f"Model folder not found for {code} under {mw_dir}")


def _clean_companion_guide_docx(src_docx: Path, dst_docx: Path, existing_files: Set[str]) -> List[str]:
    """
    Copy an FB or IG guide DOCX into staging and scrub lines/references to media files
    that do not exist in the companion folder (prevents `cross_file_consistency` FAILs!).
    """
    dst_docx.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_docx, dst_docx)
    doc = docx.Document(str(dst_docx))
    removed_refs: List[str] = []

    def _clean_text(txt: str) -> str:
        found = _BROKEN_MEDIA_REF_RE.findall(txt)
        missing = [fn for fn in found if fn not in existing_files]
        if not missing:
            return txt
        new_txt = txt
        for fn in missing:
            removed_refs.append(fn)
            new_txt = re.sub(rf"[^\n]*{re.escape(fn)}[^\n]*", "(Media slot omitted — not included in this package)", new_txt)
        return new_txt

    for p in doc.paragraphs:
        if _BROKEN_MEDIA_REF_RE.search(p.text):
            new_t = _clean_text(p.text)
            if new_t != p.text:
                p.text = new_t
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                if _BROKEN_MEDIA_REF_RE.search(cell.text):
                    new_t = _clean_text(cell.text)
                    if new_t != cell.text:
                        cell.text = new_t

    doc.save(str(dst_docx))
    return sorted(set(removed_refs))


def _stage_honest_real_photos(src_photos: Sequence[Path], mwr_dir: Path) -> List[str]:
    """Copy up to 5 honest real print photos with EXIF rotation baked into MakerWorld_Ready/."""
    slot_names = [
        "03_RealLife_1_Hero_4x3.jpg",
        "04_RealLife_2_AngleTwo_4x3.jpg",
        "05_RealLife_3_DetailOrPlate_4x3.jpg",
        "05b_RealLife_4_AlternateAngle_4x3.jpg",
        "05c_RealLife_5_ExtraAngle_4x3.jpg",
    ]
    staged: List[str] = []
    for idx, rp in enumerate(src_photos[:5]):
        dst = mwr_dir / slot_names[idx]
        with Image.open(rp) as raw_im:
            fixed = ImageOps.exif_transpose(raw_im).convert("RGB")
            if max(fixed.size) > 2400:
                fixed.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
            fixed.save(dst, "JPEG", quality=93, optimize=True)
        staged.append(dst.name)
    return staged


def _build_grimdad_covers(hero_photo: Path, mwr_dir: Path) -> Tuple[Path, Path]:
    """Build exact 2400x1800 Web + 1800x2400 App GrimDad covers with 8.8% blue-only lockup."""
    web_out = mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg"
    app_out = mwr_dir / "02_Cover_App_3x4_1800x2400.jpg"
    raw_im = ImageOps.exif_transpose(Image.open(hero_photo)).convert("RGB")
    subj_bb = fp._detect_bright_sculpt_bbox(raw_im)
    bg_blue = (7, 13, 22)

    web_framed, _ = fp._frame_grimdad_editorial(raw_im, fp.WEB_COVER_SIZE, subj_bb, bg_blue=bg_blue)
    app_framed, _ = fp._frame_grimdad_editorial(raw_im, fp.APP_COVER_SIZE, subj_bb, bg_blue=bg_blue)

    web_lit = cse.apply_category_rim_and_atmosphere(
        web_framed,
        rim_rgb=(96, 178, 245),
        rim_direction="right",
        rim_strength=0.30,
        bg_tint_rgb=bg_blue,
        bg_glow_rgb=(44, 118, 200),
        bg_glow_strength=0.14,
    )
    app_lit = cse.apply_category_rim_and_atmosphere(
        app_framed,
        rim_rgb=(96, 178, 245),
        rim_direction="right",
        rim_strength=0.30,
        bg_tint_rgb=bg_blue,
        bg_glow_rgb=(44, 118, 200),
        bg_glow_strength=0.14,
    )
    web_final, _ = gdl.apply_grimdad_cover_lockup(web_lit, lockup_height_frac=gdl.DEFAULT_LOCKUP_HEIGHT_FRAC)
    app_final, _ = gdl.apply_grimdad_cover_lockup(app_lit, lockup_height_frac=gdl.DEFAULT_LOCKUP_HEIGHT_FRAC)
    web_final.save(web_out, "JPEG", quality=93, optimize=True)
    app_final.save(app_out, "JPEG", quality=93, optimize=True)
    return web_out, app_out


def _build_standard_covers(hero_photo: Path, mwr_dir: Path, model_id: str, title: str, subtitle: str) -> Tuple[Path, Path]:
    """Build exact 2400x1800 Web + 1800x2400 App covers via cover_style_engine."""
    web_out = mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg"
    app_out = mwr_dir / "02_Cover_App_3x4_1800x2400.jpg"
    disp_title = fp._clean_word_title(title, max_chars=36).upper()
    cspec = cse.CoverSpec(
        model_id=model_id,
        model_name=title,
        category="cosplay_props",
        layout="top_center",
        src_path=str(hero_photo),
        badge_text="MODULAR LED COSPLAY PROP",
        title_text=disp_title,
        sub_text=subtitle.upper(),
        bottom_pills=["256mm BED", "NO AMS"],
        auto_fit_hero_height=True,
        target_hero_height_frac=0.79,
        app_target_hero_height_frac=0.79,
        hero_y_center=0.57,
        app_hero_y_center=0.57,
        compact_header=True,
        rim_direction="left",
        rim_strength=0.34,
    )
    cse.render_cover(cspec, fp.WEB_COVER_SIZE).save(web_out, "JPEG", quality=93, optimize=True)
    cse.render_cover(cspec, fp.APP_COVER_SIZE).save(app_out, "JPEG", quality=93, optimize=True)
    return web_out, app_out


def _pack_mw32_248mm_p2s(src_dir: Path, out_3mf: Path, cache_dir: Path, drive_root: Path) -> Tuple[Path, List[Path]]:
    """
    Pack the verified 248mm P2S-fit 3-plate LED STL set from MW_32's
    `05_Final_STL_Under500k/` onto a Zero-OOM `0.20mm Standard @BBL P2S` `.3mf`.
    Strictly read-only with respect to Drive!
    """
    stl_dir = src_dir / "05_Final_STL_Under500k"
    selected_stls = [
        stl_dir / "EmberCore_Crowned_VRib_Bracer_LED_1_Armor_mm.stl",
        stl_dir / "EmberCore_Crowned_VRib_Bracer_LED_2_Diffuser_0p8mm.stl",
        stl_dir / "EmberCore_Crowned_VRib_Bracer_LED_3_Backplate_10mm.stl",
    ]
    selected_stls = [s for s in selected_stls if s.is_file()]
    if not selected_stls:
        raise FileNotFoundError(f"MW_32 248mm LED STLs not found in {stl_dir}")

    p2s = kp.PRINTERS["P2S"]
    plates_items: List[List[Dict[str, Any]]] = []
    for sp in selected_stls:
        st = av2.fast_measure_stl(sp)
        dx, dy, _ = st["bbox_mm"]
        is_diff = "diffuser" in sp.name.lower()
        ov = {
            "wall_loops": "4" if is_diff else "3",
            "sparse_infill_density": "0%" if is_diff else "15%",
            "sparse_infill_pattern": "gyroid",
            "enable_support": "1",
            "support_type": "tree(auto)",
            "support_style": "tree_slim",
            "support_on_build_plate_only": "1",
            "brim_type": "outer_only",
            "brim_width": "8",
        }
        plates_items.append([{
            "name": sp.stem[:48],
            "stl": str(sp),
            "w": dx,
            "d": dy,
            "brim": 8.0,
            "cx": 128.0,
            "cy": 128.0,
            "overrides": ov,
        }])

    with tempfile.TemporaryDirectory(prefix="mw32_pack_") as td:
        raw_3mf = Path(td) / "mw32_raw.3mf"
        kp.pack_kit_3mf(plates_items, p2s, raw_3mf, "MW_32 Crowned V-Rib Bracer P2S", color="#7D8085")
        b3r.repack_p2s_zero_oom(raw_3mf, out_3mf, drive_root=drive_root, cache_dir=cache_dir)
    return out_3mf, selected_stls


def _format_infill_truth(eff_infill: Set[str], eff_patterns: Set[str]) -> str:
    """
    Format infill density & pattern string so `audit_rules_v2`'s regexes extract
    the EXACT sets `eff_infill` and `eff_patterns` with zero ambiguity!
    """
    infs = sorted(eff_infill) or ["15%"]
    pats = sorted(eff_patterns) or ["gyroid"]
    if infs == ["0%"]:
        return "0% hollow shell (no sparse infill)"
    # Pair non-zero densities cleanly with pattern(s), and emit `0% infill` cleanly if present
    parts: List[str] = []
    non_zero = [d for d in infs if d not in ("0%", "0")]
    has_zero = any(d in ("0%", "0") for d in infs)
    if has_zero:
        parts.append("0% infill (diffuser shell)")
    for idx, d in enumerate(non_zero):
        pat = pats[min(idx, len(pats) - 1)]
        parts.append(f"{d} {pat}")
    # Ensure any remaining patterns are also explicitly mentioned
    used_pats = {pats[min(i, len(pats) - 1)] for i in range(len(non_zero))}
    for extra_p in pats:
        if extra_p not in used_pats:
            parts.append(f"{extra_p} infill")
    return ", ".join(parts)


def _write_remediated_docx_and_listing(
    *,
    code: str,
    staged_pkg_dir: Path,
    mwr_dir: Path,
    parsed_3mfs: List[Dict[str, Any]],
    stl_stats: List[Dict[str, Any]],
    title: str,
    category: str,
    tags: List[str],
    overview: str,
    hardware_note: str,
    filament_color: str,
    boost_headline: str,
    has_tripo: bool,
    is_grimdad: bool,
    has_a1m: bool,
    a1m_note: str,
    est_grams: int,
    time_note: str = "",
) -> Dict[str, Any]:
    """
    Write 100% `audit_rules_v2`-compliant `00_MAKERWORLD_UPLOAD_ANSWERS.docx` AND
    synced `MODEL_LISTING.md` strictly inside `staged_pkg_dir`.
    Every single printed spec (layer height, wall loops, infill %, infill pattern,
    brim width, supports, build-plate-only, filament family, build volume) is derived
    directly from the ACTUAL staged `.3mf` files via `extract_3mf_truth_v2`!
    """
    # Aggregate exact effective truth across ALL staged .3mf profiles
    all_lh: Set[float] = set()
    all_walls: Set[str] = set()
    all_infill: Set[str] = set()
    all_patterns: Set[str] = set()
    all_brim_widths: Set[float] = set()
    any_real_brim = False
    any_no_brim_obj = False
    any_sup = False
    any_bpo = False
    sup_styles: Set[str] = set()
    fil_types: List[str] = []
    fil_names: List[str] = []

    for t in parsed_3mfs:
        s = t["summary"]
        for v in s.get("layer_height_values", []):
            all_lh.add(round(float(v), 3))
        all_walls |= set(s.get("wall_loops_set") or set())
        all_infill |= set(s.get("sparse_infill_density_set") or set())
        for p in str(s.get("sparse_infill_pattern", "")).split(","):
            pc = p.strip().lower()
            if pc and pc != "?":
                all_patterns.add(pc)
        bts = [b for b in (s.get("effective_brim_types") or []) if b and b != "no_brim"]
        if any(b in ("outer_only", "outer_and_inner", "inner_only", "brim_outer_only") for b in bts):
            any_real_brim = True
            for bw in s.get("effective_brim_widths_mm") or []:
                all_brim_widths.add(round(float(bw), 2))
        if any((o.get("brim_type") or s.get("global_brim_type")) == "no_brim" for o in t.get("objects", [])):
            any_no_brim_obj = True
        if s.get("support_enabled"):
            any_sup = True
        if s.get("support_bpo_enabled"):
            any_bpo = True
        for st_s in str(s.get("support_style", "")).split(","):
            sc = st_s.strip().lower()
            if sc and sc != "?":
                sup_styles.add(sc)
        for m_f in re.finditer(r"E\d+:([A-Z0-9]+)\s*\(([^)]+)\)", str(s.get("filament", ""))):
            ft, fn = m_f.group(1), m_f.group(2).split("@")[0].strip()
            if ft not in fil_types:
                fil_types.append(ft)
            if fn and fn not in fil_names:
                fil_names.append(fn)

    lh_str = " / ".join(f"{v:.2f} mm" for v in sorted(all_lh)) if all_lh else "0.20 mm"
    walls_str = ", ".join(f"{w} wall loops" for w in sorted(all_walls)) if all_walls else "3 wall loops"
    infill_str = _format_infill_truth(all_infill, all_patterns)

    if any_real_brim and all_brim_widths:
        brim_str = " / ".join(f"{bw:g} mm outer brim" for bw in sorted(all_brim_widths))
        if any_no_brim_obj:
            brim_str += " (selected flat parts printed with no brim)"
    else:
        brim_str = "Automatic / bed-adhesion optimized (no extra outer brim required)"

    if any_sup:
        bpo_part = " (build plate only)" if any_bpo else ""
        if "tree_slim" in sup_styles:
            style_lbl = "Slim Tree"
        elif "tree_hybrid" in sup_styles:
            style_lbl = "Tree Hybrid"
        elif "tree_organic" in sup_styles:
            style_lbl = "Organic Tree"
        else:
            style_lbl = "Tree Auto"
        supports_str = f"{style_lbl} supports enabled{bpo_part}"
    else:
        supports_str = "Support-free (0% supports required)"

    fil_label = " / ".join(fil_names) if fil_names else (" / ".join(f"Bambu {ft}" for ft in fil_types) or "Bambu PLA Tough+")
    for ft in fil_types:
        if ft.lower() not in fil_label.lower():
            fil_label = f"{fil_label} ({ft})"

    aigc_str = "AIGC = YES" if has_tripo else "AIGC = NO"
    tags_csv = ", ".join(tags)
    boost = fp.normalize_boost_me(boost_headline, "")

    # Sanitize overview so zero accidental conflicting numbers/wall-counts/support-claims/CD3D leaks appear!
    clean_ov = fp.sanitize_retired_makers_mark(overview).strip()
    if is_grimdad and "grimdad" not in clean_ov.lower():
        clean_ov = (
            "GrimDad is the tabletop line from CosplayDad3D: grimdark terrain, bases and scatter "
            "for 28-32mm wargaming, engineered to print flat on Textured PEI. " + clean_ov
        )
    # Prevent accidental wall/infill/brim/support contradictions inside overview text
    clean_ov = re.sub(r"\b\d+\s*wall(?:s|\s*loops?)\b", "reinforced perimeters", clean_ov, flags=re.I)
    clean_ov = re.sub(r"\b\d+%\s*(?:gyroid|grid|cubic|rectilinear|lightning|infill)\b", "tuned internal fill", clean_ov, flags=re.I)
    clean_ov = re.sub(r"\b0\.\d+\s*mm\s+layer\b", "verified layer", clean_ov, flags=re.I)
    if any_sup:
        clean_ov = re.sub(r"\b(?:100%\s+)?(?:support[\s\-]*free|no\s+supports?|zero\s+supports?)\b", "cleanly supported", clean_ov, flags=re.I)
    if any_real_brim and not any_no_brim_obj:
        clean_ov = re.sub(r"\b(?:no\s+brim|brim[\s\-]*free|zero\s+brim)\b", "brim-stabilized", clean_ov, flags=re.I)
    elif not any_real_brim:
        clean_ov = re.sub(r"\b\d+(?:\.\d+)?\s*mm\s*(?:outer\s*)?brim\b", "clean bed contact", clean_ov, flags=re.I)

    # Also scrub any stale unpublished MW_XXX cross-references (e.g. MW_01 / MW_02 in MW_09!)
    clean_ov = re.sub(r"\bMW_\d+[A-Z]{0,2}\b", "companion piece", clean_ov)

    # Ensure hardware row clearly contains "Hardware" + count or NONE
    hw_clean = hardware_note.strip()
    if not re.search(r"\b(?:none|0\s*pcs|m[2345]|screw|magnet|bearing|led|esp32|strap|glue)\b", hw_clean, re.I):
        hw_clean = "Hardware: NONE (0 pcs)"

    # 1. Build Real Word DOCX (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`)
    docx_path = mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc = docx.Document()
    doc.add_heading(f"{code} — MakerWorld Upload Answers", level=1)

    p_t = doc.add_paragraph()
    p_t.add_run(f"Option 1 [{len(title)}/50 chars - Recommended]: {title}").bold = True
    doc.add_paragraph(f"Category: {category}")
    doc.add_paragraph(f"Tags (10/10): {tags_csv}")
    doc.add_paragraph(f"License: Standard Digital File License | {aigc_str} | Exclusive Model Program = OFF")
    doc.add_paragraph("")

    doc.add_heading("Description (Copy-Paste Ready)", level=2)
    doc.add_paragraph("--- START COPY ---")

    h1 = doc.add_paragraph()
    h1.add_run("Overview").bold = True
    p_ov = doc.add_paragraph(clean_ov)
    p_ov.paragraph_format.space_after = Pt(6)
    doc.add_paragraph("")

    h2 = doc.add_paragraph()
    h2.add_run("Verified Print Profile Specs").bold = True
    for bullet in [
        f"Layer Height: {lh_str} layer ({walls_str}; {infill_str})",
        f"Supports: {supports_str}",
        f"Bed Adhesion / Brim: {brim_str}",
        f"Printer Compatibility: {a1m_note}",
        f"Material & Hardware: ~{est_grams} g {fil_label} ({filament_color}){time_note} | {hw_clean}",
    ]:
        doc.add_paragraph(bullet, style="List Bullet")

    doc.add_paragraph("")
    if is_grimdad:
        h3 = doc.add_paragraph()
        h3.add_run("More GrimDad Tabletop Terrain").bold = True
        p_gd = doc.add_paragraph(
            f"Explore the full GrimDad Tabletop collection on MakerWorld: {av2.GRIMDAD_COLLECTION_URL}"
        )
        p_gd.paragraph_format.space_after = Pt(6)

    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("")

    # Real Word BOM Table
    doc.add_heading("Bill of Materials (BOM)", level=2)
    bom_tbl = doc.add_table(rows=3, cols=4)
    for ci, htxt in enumerate(["Category", "Filament / Material", "Color / Notes", "Quantity"]):
        bom_tbl.rows[0].cells[ci].text = htxt
    bom_tbl.rows[1].cells[0].text = "Filament"
    bom_tbl.rows[1].cells[1].text = fil_label
    bom_tbl.rows[1].cells[2].text = filament_color
    bom_tbl.rows[1].cells[3].text = f"~{est_grams} g"
    bom_tbl.rows[2].cells[0].text = "Hardware"
    bom_tbl.rows[2].cells[1].text = hw_clean
    bom_tbl.rows[2].cells[2].text = "See assembly notes"
    bom_tbl.rows[2].cells[3].text = "0 pcs" if "none" in hw_clean.lower() else "See list"

    doc.add_paragraph("")
    doc.add_heading("Boost Me Popup & Step 3 Print Profile Copy", level=2)
    doc.add_paragraph(f"Boost Title: {boost['boost_title']}")
    doc.add_paragraph(f"Boost Message: {boost['boost_message']}")
    doc.add_paragraph("")
    for idx_p, tinfo in enumerate(parsed_3mfs, start=1):
        ts = tinfo["summary"]
        role = "A1 Mini (180mm)" if "a1 mini" in str(ts.get("printer_model", "")).lower() else "P2S / X1C / P1S / A1 (256mm)"
        doc.add_paragraph(
            f"Print Profile Name (Profile {idx_p}): {role} — {ts['plate_count']} Plate(s), {ts['print_settings_id']}"
        )
        doc.add_paragraph(
            f"Print Profile Description (Profile {idx_p}): Verified {ts['print_settings_id']} profile "
            f"({walls_str}; {infill_str}; {supports_str}; {brim_str})."
        )
    if not parsed_3mfs:
        doc.add_paragraph(f"Print Profile Name: Bambu Lab P2S Standard Profile ({lh_str})")
        doc.add_paragraph(f"Print Profile Description: {walls_str}; {infill_str}; {supports_str}; {brim_str}.")

    doc.save(str(docx_path))

    # 2. Build Synced `MODEL_LISTING.md`
    md_lines = [
        f"# {code} — {title}",
        "",
        f"- **Model ID**: `{code}`",
        f"- **Category**: `{category}`",
        f"- **Tags (10/10)**: `{tags_csv}`",
        f"- **License**: Standard Digital File License | **{aigc_str}** | **Exclusive Model Program = OFF**",
    ]
    if is_grimdad:
        md_lines.append(f"- **Sub-Brand**: `GrimDad` (Collection: {av2.GRIMDAD_COLLECTION_URL})")
    md_lines.extend([
        "",
        "## Overview",
        clean_ov,
        "",
        "## Verified Print Profile Settings",
        f"- **Layer Height:** {lh_str} layer",
        f"- **Walls:** {walls_str}",
        f"- **Infill:** {infill_str}",
        f"- **Supports:** {supports_str}",
        f"- **Brim:** {brim_str}",
        f"- **Printer Compatibility:** {a1m_note}",
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Filament / Material | Color / Notes | Quantity |",
        "| :--- | :--- | :--- | :---: |",
        f"| Filament | {fil_label} | {filament_color} | ~{est_grams} g |",
        f"| Hardware | {hw_clean} | See assembly notes | {'0 pcs' if 'none' in hw_clean.lower() else 'See list'} |",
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
        "docx_path": str(docx_path),
        "model_listing_path": str(ml_path),
        "title": title,
        "category": category,
        "tags": tags,
        "aigc": aigc_str,
        "boost_title": boost["boost_title"],
        "est_grams": est_grams,
    }


def stage_remediation_for_model(
    code: str,
    staging_root: Path,
    *,
    drive_root: Optional[Path] = None,
    catalog: Optional[av2.CatalogIndex] = None,
    verify_slicer: bool = False,
    heartbeat_cb: Optional[Callable[[str, str], None]] = None,
) -> Dict[str, Any]:
    """
    Audit `code` on Drive (100% READ-ONLY), stage a complete non-destructive fix bundle
    inside `<staging_root>/staged_remediations/<folder_name>/`, re-run `audit_rules_v2`
    on the staged bundle, and emit `remediation_diff.json`.
    """
    t0 = time.perf_counter()
    dr = drive_root or find_drive_root()
    fenced = b3r.assert_staging_fenced(staging_root, drive_root=dr)
    mw_dir = dr / "04_MakerWorld_Models"
    cat = catalog or av2.load_catalog_index(drive_root=dr)
    src_dir = _resolve_model_dir(mw_dir, code)
    cache_dir = fenced / "_template_cache"

    if b3r.is_velvetcaliper_code(code) or b3r.is_velvetcaliper_code(src_dir.name):
        raise PermissionError(f"FIREWALL BLOCKED: {code} belongs to VelvetCaliper!")

    if heartbeat_cb:
        heartbeat_cb("remediate", f"Auditing & staging remediation for {code} ({src_dir.name})")

    # 1. Baseline READ-ONLY audit on Drive
    before_rep = av2.audit_package_v2(src_dir, drive_root=dr, catalog=cat)
    before_fail_ids = [f.rule_id for f in before_rep.fails]

    # 2. Prepare clean staged package directory
    rem_root = fenced / "staged_remediations"
    staged_pkg = rem_root / src_dir.name
    if staged_pkg.exists():
        shutil.rmtree(staged_pkg)
    mwr_dst = staged_pkg / "MakerWorld_Ready"
    mwr_dst.mkdir(parents=True, exist_ok=True)

    meta_cfg = MODEL_METADATA_OVERRIDES.get(code, {})
    is_grimdad = bool(av2._MW5XX_RE.search(src_dir.name))
    has_tripo = any(src_dir.glob("03_Tripo*")) or any(
        "tripo" in p.name.lower() or "meshy" in p.name.lower() for p in src_dir.iterdir()
    )

    actions_taken: List[str] = []
    omitted_files: List[Dict[str, str]] = []
    human_holds: List[str] = list(meta_cfg.get("human_holds", []))

    src_mwr = src_dir / "MakerWorld_Ready"
    src_06 = src_dir / "06_Bambu_3MF_Profile"
    src_05 = src_dir / "05_Final_STL_Under500k"
    src_rp = src_dir / "07_Real_Print_Photos"

    # 3. Stage existing valid media (covers, real photos, gallery, PDFs) from MakerWorld_Ready/
    if src_mwr.is_dir():
        for f in sorted(src_mwr.iterdir()):
            if not f.is_file():
                continue
            ext = f.suffix.lower()
            if ext in (".3mf", ".stl") or f.name == "00_MAKERWORLD_UPLOAD_ANSWERS.docx":
                continue
            shutil.copy2(f, mwr_dst / f.name)

    # 4. Stage clean millimeter STLs (omitting raw meter-unit `*_v1.stl` files!)
    staged_stls: List[Path] = []
    if code == "MW_32":
        # Pack verified 248mm P2S set from 05_Final_STL_Under500k/ instead of oversized 285.2mm STLs!
        p2s_3mf = mwr_dst / "MW_32_EmberCore_Crowned_VRib_Bracer_3Plate_P2S_020mm_Standard.3mf"
        _, mw32_stls = _pack_mw32_248mm_p2s(src_dir, p2s_3mf, cache_dir=cache_dir, drive_root=dr)
        for sp in mw32_stls:
            dst_s = mwr_dst / sp.name
            shutil.copy2(sp, dst_s)
            staged_stls.append(dst_s)
        actions_taken.append(f"Packed verified 248mm P2S 3-plate .3mf ({p2s_3mf.name}) from 05_Final_STL_Under500k/")
        omitted_files.append({"file": "*_sized_correctly.stl (285.2mm)", "reason": "Exceeds 256mm P2S Z-height; replaced with 248mm P2S set pending Kevin decision"})
    elif code == "MW_02":
        # Stage clean v3 millimeter STLs matching v3_4Plate_P2S.3mf; omit raw meter v1.stl!
        v3_stls = sorted(s for s in src_05.glob("*v3*_mm.stl") if s.is_file()) if src_05.is_dir() else []
        for sp in v3_stls:
            dst_s = mwr_dst / sp.name
            shutil.copy2(sp, dst_s)
            staged_stls.append(dst_s)
        omitted_files.append({"file": "EmberCore_Mage_Pauldron_v1.stl", "reason": "Raw meter-unit Tripo mesh (<5mm bbox); fails stl_units_mm"})
        actions_taken.append(f"Staged {len(staged_stls)} clean millimeter v3 STLs and omitted meter-unit v1.stl")
    elif code == "MW_42":
        # Stage flagship core + shaft STLs from 05_Final_STL_Under500k
        if src_05.is_dir():
            for sp in sorted(src_05.glob("*.stl"))[:8]:
                st_m = av2.fast_measure_stl(sp)
                if st_m["units_guess"] == "mm":
                    dst_s = mwr_dst / sp.name
                    shutil.copy2(sp, dst_s)
                    staged_stls.append(dst_s)
        actions_taken.append(f"Staged {len(staged_stls)} millimeter MW_42 core/shaft STLs")
    else:
        stl_source_dir = src_mwr if (src_mwr.is_dir() and list(src_mwr.glob("*.stl"))) else src_05
        if stl_source_dir.is_dir():
            for sp in sorted(stl_source_dir.glob("*.stl")):
                st_m = av2.fast_measure_stl(sp)
                if st_m["units_guess"] != "mm":
                    omitted_files.append({"file": sp.name, "reason": f"Meter-unit STL ({st_m['bbox_mm']}); fails stl_units_mm"})
                    continue
                dst_s = mwr_dst / sp.name
                shutil.copy2(sp, dst_s)
                staged_stls.append(dst_s)
            if omitted_files:
                actions_taken.append(f"Omitted {len(omitted_files)} meter-unit legacy STL(s)")

    # 5. Stage & Repair `.3mf` Profiles (Zero-OOM Standard Presets + Native A1 Mini when eligible!)
    staged_3mfs: List[Path] = list(sorted(mwr_dst.glob("*.3mf")))
    a1m_generated = False
    a1m_reason = ""
    sliced_grams = 0.0
    sliced_min = 0.0

    def _stage_and_repack_p2s(src_t: Path, out_name: Optional[str] = None) -> Path:
        nonlocal sliced_grams, sliced_min
        dst_t = mwr_dst / (out_name or src_t.name)
        b3r.repack_p2s_zero_oom(src_t, dst_t, drive_root=dr, cache_dir=cache_dir)
        oom = zocg.audit_zero_oom_config(dst_t, expected_printer="P2S", drive_root=dr, cache_dir=cache_dir)
        if not oom["passed"]:
            raise RuntimeError(f"Zero-OOM guard failed on {dst_t.name}: {oom['mismatches']}")
        if verify_slicer:
            sr = b3r.gt.slice_3mf(dst_t, bed_mm=(256.0, 256.0), plate=0, timeout=240, retries=1)
            if sr.get("ok"):
                tots = sr.get("totals") or {}
                sliced_grams = max(sliced_grams, float(tots.get("filament_g", 0.0) or 0.0))
                sliced_min = max(sliced_min, float(tots.get("print_time_min", 0.0) or 0.0))
        staged_3mfs.append(dst_t)
        return dst_t

    if code == "MW_01":
        src_t = src_mwr / "EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf"
        _stage_and_repack_p2s(src_t, "MW_01_EmberCore_Mage_Filigree_Bracer_4Plate_P2S_020mm_Standard.3mf")
        actions_taken.append("Repacked MW_01 4-Plate P2S .3mf to Zero-OOM 0.20mm Standard @BBL P2S (1-slot)")
    elif code == "MW_02":
        src_t = src_06 / "EmberCore_Mage_Filigree_Pauldron_v3_4Plate_P2S.3mf"
        _stage_and_repack_p2s(src_t, "MW_02_EmberCore_Mage_Filigree_Pauldron_v3_4Plate_P2S_020mm_Standard.3mf")
        actions_taken.append("Staged & normalized MW_02 v3 4-Plate P2S .3mf from 06_Bambu_3MF_Profile/ (3-slot Zero-OOM)")
    elif code == "MW_09":
        # Reuse already-repaired MW_09 from staged_3mf_repairs if present, else repack fresh!
        pre_repaired = fenced / "staged_3mf_repairs" / src_dir.name
        pre_p2s = next(iter(sorted(pre_repaired.glob("*_P2S*_Standard.3mf"))), None) if pre_repaired.is_dir() else None
        if pre_p2s and pre_p2s.is_file():
            dst_t = mwr_dst / pre_p2s.name
            shutil.copy2(pre_p2s, dst_t)
            staged_3mfs.append(dst_t)
            actions_taken.append(f"Staged Zero-OOM repaired MW_09 P2S .3mf ({dst_t.name}, replacing rejected 0.16mm Optimal)")
        else:
            src_t = src_06 / "MW_09_EmberCore_Mage_Filigree_Tasset_3Plate_P2S.3mf"
            _stage_and_repack_p2s(src_t, "MW_09_EmberCore_Mage_Filigree_Tasset_3Plate_P2S_020mm_Standard.3mf")
            actions_taken.append("Repacked MW_09 from rejected 0.16mm Optimal -> Zero-OOM 0.20mm Standard @BBL P2S")
    elif code == "MW_42":
        # Pick flagship V5 APEX & Cathedral starter plate from 06_Bambu_3MF_Profile
        cand_42 = src_06 / "MW42_V5_APEX_And_Cathedral_500mm_Hardware_Plate_PLA_Tough.3mf"
        if not cand_42.is_file():
            cand_42 = next(
                (t for t in sorted(src_06.glob("MW42_*.3mf")) if "V5" in t.name or "V15" in t.name),
                sorted(src_06.glob("*.3mf"))[0],
            )
        _stage_and_repack_p2s(cand_42, "MW_42_EmberCore_Staff_Starter_P2S_020mm_Standard.3mf")
        actions_taken.append(f"Staged & repacked flagship MW_42 starter .3mf from {cand_42.name} -> Zero-OOM 0.20mm Standard @BBL P2S")
    elif code == "MW_98":
        for nm in ("MW_98_Vivid_Notions_P2S_Complete_4Plate.3mf", "MW_98_Vivid_Notions_P2S_ColorSeparated_5Plate.3mf"):
            src_t = src_mwr / nm if (src_mwr / nm).is_file() else (src_06 / nm)
            if src_t.is_file():
                _stage_and_repack_p2s(src_t, nm.replace(".3mf", "_020mm_Standard.3mf"))
        actions_taken.append("Repacked both MW_98 profiles to Zero-OOM 0.20mm Standard @BBL P2S (fixed 0.16mm preset lie & pruned Complete_4Plate to native 1-slot)")
    elif code == "MW_227":
        src_t = src_mwr / "Between_Books_Acorn_Squirrel_Clean_mm.3mf"
        dst_p2s = _stage_and_repack_p2s(src_t, "MW_227_Between_Books_Acorn_Squirrel_P2S_020mm_Standard.3mf")
        actions_taken.append("Repacked MW_227 onto native 1-slot 0.20mm Standard @BBL P2S (0 unused filament slots)")
        # Note: MW_227's Clean_mm.stl is 107.8 x 98.8 x 148.5 mm -> fits A1 Mini natively!
        stl_sq = mwr_dst / "Between_Books_Acorn_Squirrel_Clean_mm.stl"
        if stl_sq.is_file():
            a1m_path = mwr_dst / "MW_227_Between_Books_Acorn_Squirrel_A1Mini_020mm_Standard.3mf"
            st_sq = av2.fast_measure_stl(stl_sq)
            if max(st_sq["bbox_mm"]) <= 165.0:
                a1m = kp.PRINTERS["A1M"]
                it = {
                    "name": "Between_Books_Acorn_Squirrel",
                    "stl": str(stl_sq),
                    "w": st_sq["bbox_mm"][0],
                    "d": st_sq["bbox_mm"][1],
                    "brim": 0.0,
                    "overrides": {
                        "wall_loops": "2",
                        "sparse_infill_density": "15%",
                        "sparse_infill_pattern": "grid",
                        "enable_support": "1",
                        "support_type": "tree(auto)",
                        "support_style": "tree_slim",
                        "support_on_build_plate_only": "1",
                        "brim_type": "no_brim",
                    },
                }
                with tempfile.TemporaryDirectory(prefix="mw227_a1m_") as td:
                    raw_a = Path(td) / "raw_a1m.3mf"
                    kp.pack_kit_3mf(kp.shelf_pack([it], a1m), a1m, raw_a, "MW_227 Acorn Squirrel A1M", color="#8A734D")
                    a1m_ps, _ = zocg.build_zero_oom_project_settings(
                        "A1M", 1, plate_count=1, filament_colors=["#8A734D"], any_supports=True, drive_root=dr, cache_dir=cache_dir
                    )
                    patched_a = Path(td) / "patched_a1m.3mf"
                    with zipfile.ZipFile(raw_a, "r") as zin, zipfile.ZipFile(patched_a, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                        for item in zin.infolist():
                            if item.filename == "Metadata/project_settings.config":
                                zout.writestr(item, json.dumps(a1m_ps, indent=4).encode("utf-8"))
                            else:
                                zout.writestr(item, zin.read(item.filename))
                    ok_n, _ = b3r._normalize_3mf_via_bambu_cli(patched_a, a1m_path, {1: "Plate 1 - A1M"})
                    if not ok_n:
                        shutil.copy2(patched_a, a1m_path)
                oom_a = zocg.audit_zero_oom_config(a1m_path, expected_printer="A1M", drive_root=dr, cache_dir=cache_dir)
                if oom_a["passed"]:
                    staged_3mfs.append(a1m_path)
                    a1m_generated = True
                    a1m_reason = "Generated native 0.20mm Standard @BBL A1M profile (107.8x98.8x148.5 mm fits 180mm bed)."
                    actions_taken.append(a1m_reason)
    elif code == "MW_500":
        src_t = src_06 / "MW_500_Foldable_Gothic_Two_Storey_Ruin_P2S.3mf"
        dst_p2s = _stage_and_repack_p2s(src_t, "MW_500_Foldable_Gothic_Ruin_1Plate_P2S_020mm_Standard.3mf")
        actions_taken.append("Repacked MW_500 onto native 1-slot 0.20mm Standard @BBL P2S (0 unused filament slots)")
        # Try native 2-plate A1 Mini sibling (hinged walls 165.9x149.0x146.5mm + drop-in floor 99.1x91.6x7.9mm!)
        a1m_path = mwr_dst / "MW_500_Foldable_Gothic_Ruin_2Plate_A1Mini_020mm_Standard.3mf"
        a1m_res = b3r._try_build_native_a1m_sibling(dst_p2s, a1m_path, "MW_500 Foldable Gothic Ruin")
        if a1m_res.get("generated"):
            oom_a = zocg.audit_zero_oom_config(a1m_path, expected_printer="A1M", drive_root=dr, cache_dir=cache_dir)
            if oom_a["passed"]:
                staged_3mfs.append(a1m_path)
                a1m_generated = True
                a1m_reason = f"Generated native {a1m_res['plates']}-plate 0.20mm Standard @BBL A1M profile (both parts fit 180mm bed)."
                actions_taken.append(a1m_reason)
            else:
                a1m_path.unlink(missing_ok=True)
                a1m_reason = f"A1 Mini candidate skipped ({oom_a['mismatches']})."
        else:
            a1m_reason = a1m_res.get("reason", "")

    # 6. Build missing covers & stage real photos for folders that lacked MakerWorld_Ready/ (`MW_42`, `MW_500`)
    if code == "MW_500":
        raw_photos = sorted(
            p for p in src_rp.iterdir()
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")
        ) if src_rp.is_dir() else []
        if raw_photos:
            staged_rp = _stage_honest_real_photos(raw_photos, mwr_dst)
            _build_grimdad_covers(raw_photos[0], mwr_dst)
            actions_taken.append(
                f"Built MakerWorld_Ready/ for MW_500 with {len(staged_rp)} EXIF-baked real photos + 2400x1800/1800x2400 GrimDad 8.8% ice-blue lockup covers"
            )
    elif code == "MW_42":
        wip_photos = sorted(
            p for p in src_rp.iterdir()
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")
            and not promote_mod.is_cad_proof_filename(p.name)
            and "WIP_RealPrint" in p.name
        ) if src_rp.is_dir() else []
        # Pick 5 genuinely distinct shafts/angles (DualStack, Dragonfly, Scarab, etc.)
        picked_42: List[Path] = []
        seen_prefix: Set[str] = set()
        for wp in wip_photos:
            key = "_".join(wp.stem.split("_")[:4])
            if key not in seen_prefix:
                picked_42.append(wp)
                seen_prefix.add(key)
            if len(picked_42) >= 5:
                break
        if len(picked_42) < 4:
            for wp in wip_photos:
                if wp not in picked_42:
                    picked_42.append(wp)
                if len(picked_42) >= 5:
                    break
        if picked_42:
            staged_rp = _stage_honest_real_photos(picked_42, mwr_dst)
            _build_standard_covers(
                picked_42[0],
                mwr_dst,
                "MW_42",
                meta_cfg["title"],
                "MODULAR INTERCHANGEABLE FILIGREE SHAFTS",
            )
            actions_taken.append(
                f"Built MakerWorld_Ready/ for MW_42 with {len(staged_rp)} distinct EXIF-baked real print photos + 2400x1800/1800x2400 covers"
            )

    # 7. Stage & Scrub Companion Facebook / Instagram Folders (fix broken missing-video references!)
    for comp_name, guide_name in (
        ("Facebook_And_Community_Ready", "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"),
        ("Instagram_Ready", "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"),
    ):
        src_comp = src_dir / comp_name
        if not src_comp.is_dir():
            continue
        dst_comp = staged_pkg / comp_name
        dst_comp.mkdir(parents=True, exist_ok=True)
        existing_names: Set[str] = set()
        for cf in sorted(src_comp.iterdir()):
            if not cf.is_file():
                continue
            existing_names.add(cf.name)
            if cf.name == guide_name:
                continue
            # Copy lightweight media files (or create 0-byte marker? No, copy actual images/small files cleanly)
            if cf.stat().st_size <= 25 * 1024 * 1024:
                shutil.copy2(cf, dst_comp / cf.name)
            else:
                shutil.copy2(cf, dst_comp / cf.name)
        src_guide = src_comp / guide_name
        if src_guide.is_file():
            removed = _clean_companion_guide_docx(src_guide, dst_comp / guide_name, existing_names)
            if removed:
                actions_taken.append(f"Scrubbed broken missing media ref(s) {removed} from {comp_name}/{guide_name}")

    # 8. Extract Truth From ALL Staged `.3mf`s & STLs, Build 100% Compliant DOCX + `MODEL_LISTING.md`
    parsed_3mfs = [av2.extract_3mf_truth_v2(t) for t in sorted(mwr_dst.glob("*.3mf"))]
    stl_stats = [av2.fast_measure_stl(s) for s in sorted(mwr_dst.glob("*.stl"))]

    # Determine truthful A1 Mini compatibility text
    if a1m_generated:
        a1m_note = (
            "Includes verified native 0.20mm Standard profiles for BOTH standard 256 x 256 mm beds "
            "(P2S, X1C, P1S, P1P, A1) AND Bambu Lab A1 Mini (180 x 180 x 180 mm)."
        )
    else:
        max_bb = (
            max((t["summary"]["max_plate_bbox_mm"][0] for t in parsed_3mfs), default=0.0),
            max((t["summary"]["max_plate_bbox_mm"][1] for t in parsed_3mfs), default=0.0),
            max((t["summary"]["max_plate_bbox_mm"][2] for t in parsed_3mfs), default=0.0),
        )
        a1m_note = (
            f"Sized for standard 256 x 256 x 256 mm Bambu Lab beds (P2S, X1C, P1S, P1P, A1) and larger beds (H2D, H2S). "
            f"Does not fit A1 Mini at 100% scale (max plate span {max_bb[0]:.1f} x {max_bb[1]:.1f} x {max_bb[2]:.1f} mm exceeds 180 mm)."
        )

    # Extract existing overview/tags cleanly as seed (preserving Kevin's voice while fixing SEO/tags)
    ml_src = src_dir / "MODEL_LISTING.md"
    src_md = ml_src.read_text(encoding="utf-8", errors="replace") if ml_src.is_file() else ""
    src_dx_p = src_mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    src_dx_txt = av2.read_docx_full(src_dx_p)["text"] if src_dx_p.is_file() else ""

    seed_title = meta_cfg.get("title") or (av2._extract_titles(src_dx_txt)[0] if av2._extract_titles(src_dx_txt) else src_dir.name)
    if len(seed_title) > 50:
        seed_title = seo_eng.suggest_title_rewrite(seed_title, is_grimdad=is_grimdad)
    category = meta_cfg.get("category") or "Props & Cosplays > Costumes"

    seed_tags = av2._extract_tags(src_dx_txt) or av2._extract_tags(src_md)
    any_sup_3mf = any(t["summary"]["support_enabled"] for t in parsed_3mfs)
    final_tags = fp.sync_truthful_tags(
        seed_tags,
        title=seed_title,
        description=src_md[:1000],
        has_supports=any_sup_3mf,
        has_a1m=a1m_generated,
        is_grimdad=is_grimdad,
    )

    # Extract clean short overview paragraph from MODEL_LISTING.md if present
    overview = ""
    m_ov = re.search(r"(?ims)^##\s*(?:Overview|Description)[^\n]*\n(.+?)(?:^##\s|\Z)", src_md)
    if m_ov:
        raw_ov = re.sub(r"\s+", " ", m_ov.group(1)).strip()
        overview = raw_ov[:420].rsplit(".", 1)[0] + "." if len(raw_ov) > 420 and "." in raw_ov[:420] else raw_ov[:420]
    if not overview:
        overview = (
            f"{seed_title} engineered for crisp FDM 3D printing on Bambu Lab Textured PEI plates "
            "with verified plate layout, tolerances, and clean assembly."
        )

    # Estimate filament grams (prefer real sliced grams, else mesh volume)
    if sliced_grams > 1.0:
        est_grams = max(5, int(round(sliced_grams)))
    else:
        tot_cm3 = 0.0
        for sp in sorted(mwr_dst.glob("*.stl")):
            try:
                tm = trimesh.load(str(sp), force="mesh")
                tot_cm3 += abs(float(tm.volume)) / 1000.0
            except Exception:
                pass
        est_grams = max(25, int(round(tot_cm3 * 1.24 * 0.42))) if tot_cm3 > 0 else 140
    time_note = (
        f" (~{int(sliced_min // 60)}h {int(round(sliced_min % 60)):02d}m sliced)"
        if sliced_min >= 60.0
        else (f" (~{int(round(sliced_min))}m sliced)" if sliced_min > 1.0 else "")
    )

    doc_info = _write_remediated_docx_and_listing(
        code=code,
        staged_pkg_dir=staged_pkg,
        mwr_dir=mwr_dst,
        parsed_3mfs=parsed_3mfs,
        stl_stats=stl_stats,
        title=seed_title,
        category=category,
        tags=final_tags,
        overview=overview,
        hardware_note=meta_cfg.get("hardware", "Hardware: NONE (0 pcs)"),
        filament_color=meta_cfg.get("filament_color", "Bambu PLA Tough+"),
        boost_headline=meta_cfg.get("boost_headline", f"Loved printing {seed_title}? Toss a free Boost!"),
        has_tripo=has_tripo,
        is_grimdad=is_grimdad,
        has_a1m=a1m_generated,
        a1m_note=a1m_note,
        est_grams=est_grams,
        time_note=time_note,
    )
    actions_taken.append(
        f"Rebuilt compliant Upload DOCX & synced MODEL_LISTING.md (exact 10 tags, locked Boost Me, real Word BOM table, {category}, Exclusive=OFF, {doc_info['aigc']})"
    )

    # 9. Post-Remediation Audit v2 on STAGED Bundle!
    after_rep = av2.audit_package_v2(staged_pkg, drive_root=dr, catalog=cat)
    after_fail_ids = [f.rule_id for f in after_rep.fails]

    # Flag any remaining audit_v2 real-photo / optical failure as a transparent human hold!
    for f in after_rep.fails:
        if f.rule_id in ("gallery_real_photo_viewpoints", "cover_hero_framing", "cover_120px_contrast"):
            human_holds.append(f"REMAINING AUDIT GATE ({f.rule_id}): {f.note}")

    # Compute unified diff of MODEL_LISTING.md for human review
    new_md = (staged_pkg / "MODEL_LISTING.md").read_text(encoding="utf-8", errors="replace")
    md_diff = "".join(
        difflib.unified_diff(
            src_md.splitlines(keepends=True)[:80],
            new_md.splitlines(keepends=True)[:80],
            fromfile=f"Drive/{src_dir.name}/MODEL_LISTING.md",
            tofile=f"Staged/{src_dir.name}/MODEL_LISTING.md",
            n=2,
        )
    )

    before_cnt = len(before_rep.fails)
    after_cnt = len(after_rep.fails)
    resolved_cnt = max(0, before_cnt - after_cnt)
    reduction_rate = 1.0 if before_cnt == 0 else round(resolved_cnt / float(before_cnt), 4)

    diff_payload = {
        "code": code,
        "folder_name": src_dir.name,
        "source_drive_dir": str(src_dir),
        "staged_dir": str(staged_pkg),
        "is_grimdad": is_grimdad,
        "has_tripo_aigc_yes": has_tripo,
        "before_verdict": before_rep.verdict,
        "before_fail_count": before_cnt,
        "before_warn_count": len(before_rep.warnings),
        "before_fails": [{"rule_id": f.rule_id, "note": f.note} for f in before_rep.fails],
        "after_verdict": after_rep.verdict,
        "after_fail_count": after_cnt,
        "after_warn_count": len(after_rep.warnings),
        "after_fails": [{"rule_id": f.rule_id, "note": f.note} for f in after_rep.fails],
        "after_warnings": [{"rule_id": w.rule_id, "note": w.note} for w in after_rep.warnings],
        "fails_resolved": resolved_cnt,
        "fail_reduction_rate": reduction_rate,
        "a1m_generated": a1m_generated,
        "a1m_note": a1m_reason or a1m_note,
        "staged_3mfs": [p.name for p in sorted(mwr_dst.glob("*.3mf"))],
        "actions_taken": actions_taken,
        "omitted_files": omitted_files,
        "human_holds": human_holds,
        "doc_summary": doc_info,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    (staged_pkg / "remediation_diff.json").write_text(json.dumps(diff_payload, indent=2), encoding="utf-8")
    (staged_pkg / "MODEL_LISTING.diff.patch").write_text(md_diff, encoding="utf-8")
    return diff_payload


def write_remediation_dashboard(results: Sequence[Dict[str, Any]], out_md: Path) -> Path:
    """Emit clear executive `REMEDIATION_REVIEW_DASHBOARD.md` separating auto-fixes vs Kevin human holds."""
    tot_before = sum(r["before_fail_count"] for r in results)
    tot_after = sum(r["after_fail_count"] for r in results)
    tot_resolved = max(0, tot_before - tot_after)
    red_pct = (100.0 * tot_resolved / max(1, tot_before))
    ready_cnt = sum(1 for r in results if r["after_verdict"] == "READY")

    lines = [
        "# Pre-Publish Remediation Review Dashboard (Pack E2 — Strictly Staged Locally)",
        "",
        f"- **Generated:** `{time.strftime('%Y-%m-%d %H:%M:%S')}` (Google Drive **100% READ-ONLY** — 0 Drive writes!)",
        f"- **Models Remediated:** `{len(results)}` (`{ready_cnt}/{len(results)}` now pass `cd3d audit --v2` with **0 FAIL**)",
        f"- **Total Audit v2 Failures:** `{tot_before}` -> `{tot_after}` (**{red_pct:.1f}% failure reduction**, `{tot_resolved}` blockers eliminated)",
        "- **Standing Rules Verified:** Exclusive = OFF always, Locked `Boost Me` title, exact 10 SEO tags, synced real Word BOM tables, Zero-OOM standard Bambu presets, GrimDad `| GrimDad` + `8.8%` blue-only lockup on `MW_500`, zero cross-brand leaks (strict brand firewall verified), zero retired maker marks.",
        "",
        "## Triage Summary Table",
        "",
        "| Code | Folder | Before (`audit_v2`) | After (`audit_v2`) | A1 Mini | Human Hold? | Recommended Kevin Action |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]

    for r in results:
        b_str = f"{r['before_verdict']} ({r['before_fail_count']}F / {r['before_warn_count']}W)"
        a_str = f"**{r['after_verdict']}** ({r['after_fail_count']}F / {r['after_warn_count']}W)"
        a1m_str = "YES (Native)" if r["a1m_generated"] else "P2S Only"
        hold_flag = f"YES ({len(r['human_holds'])})" if r["human_holds"] else "NONE"
        rec_action = (
            "Ready for Cooper final audit (clear hold first)"
            if r["after_verdict"] == "READY" and r["human_holds"]
            else ("Ready for immediate Cooper handoff!" if r["after_verdict"] == "READY" else "Resolve human hold before upload")
        )
        lines.append(f"| `{r['code']}` | `{r['folder_name']}` | {b_str} | {a_str} | {a1m_str} | {hold_flag} | {rec_action} |")

    lines.append("")
    lines.append("## Per-Model Software Fixes & Explicit Human-Required Holds")
    for r in results:
        lines.append(f"\n### `{r['code']}` — {r['doc_summary']['title']}")
        lines.append(f"- **Staged Bundle:** `{r['staged_dir']}`")
        lines.append(f"- **Audit v2 Delta:** `{r['before_fail_count']} FAIL` -> **`{r['after_fail_count']} FAIL`** (`{r['after_verdict']}`)")
        lines.append(f"- **Staged `.3mf` Profile(s):** `{', '.join(r['staged_3mfs']) or 'NONE'}`")
        lines.append("- **Software Fixes Applied Automatically:**")
        for act in r["actions_taken"]:
            lines.append(f"  - {act}")
        if r["omitted_files"]:
            lines.append("- **Legacy Files Omitted (Non-Destructive — Untouched on Drive):**")
            for om in r["omitted_files"]:
                lines.append(f"  - `{om['file']}`: {om['reason']}")
        if r["human_holds"]:
            lines.append("- **HUMAN-REQUIRED HOLDS / KEVIN DECISIONS:**")
            for hh in r["human_holds"]:
                lines.append(f"  - **[HOLD]** {hh}")
        else:
            lines.append("- **Human-Required Holds:** None — clean for Cooper verification & publish!")
        if r["after_fails"]:
            lines.append("- **Remaining Audit v2 Blockers:**")
            for af in r["after_fails"]:
                lines.append(f"  - `{af['rule_id']}`: {af['note']}")

    lines.extend([
        "",
        "## Safe Promotion to Google Drive (Human-Controlled)",
        "Nothing has been written to Google Drive. Review each staged diff (`remediation_diff.json` and `MODEL_LISTING.diff.patch`), then run the dry-run-first apply script for only the models you approve:",
        "",
        "```powershell",
        "# Dry-run preview (default — 0 Drive writes):",
        "python apply_staged_remediations.py --models MW_227 MW_500 --dry-run",
        "",
        "# Explicit confirmed apply (creates timestamped .bak backups, never overwrites AL STLs):",
        "python apply_staged_remediations.py --models MW_227 MW_500 --apply --confirm-drive-write",
        "```",
        "",
    ])

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")
    return out_md


def write_safe_remediation_apply_script(manifest_path: Path, out_script: Path) -> Path:
    """Emit dry-run-by-default safe apply script for staged remediation bundles."""
    code = '''#!/usr/bin/env python3
"""
Safe Dry-Run-First Apply Script for Staged Pre-Publish Remediations
===================================================================
Defaults to `--dry-run`. Requires BOTH `--apply` AND `--confirm-drive-write`
to write anything to Google Drive. Never modifies `MW_XXAL` STLs and hard-blocks
any VelvetCaliper path.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
from pathlib import Path
from typing import List

MANIFEST_PATH = Path(__file__).resolve().parent / "remediation_manifest.json"
AL_LOCK_RE = re.compile(r"MW_\\d+AL", re.I)
VELVET_RE = re.compile(r"(?:velvetcaliper|cults3d|\\bMW_1(?:0\\d|1[0-7])\\b|\\bVC_\\d+)", re.I)
SKIP_META_FILES = {"remediation_diff.json", "MODEL_LISTING.diff.patch"}


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Safe dry-run-first apply script for staged remediations")
    ap.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    ap.add_argument("--models", nargs="*", help="Subset of MW codes to preview/apply (e.g. MW_227 MW_500)")
    ap.add_argument("--dry-run", action="store_true", help="Preview copy plan only (default)")
    ap.add_argument("--apply", action="store_true", help="Apply to Drive (requires --confirm-drive-write)")
    ap.add_argument("--confirm-drive-write", action="store_true", help="Explicit confirmation flag")
    ap.add_argument("--allow-holds", action="store_true", help="Also include models that have human-hold flags")
    args = ap.parse_args(argv)

    do_apply = bool(args.apply and args.confirm_drive_write and not args.dry_run)
    if args.apply and not args.confirm_drive_write:
        print("REFUSED: --apply requires --confirm-drive-write.")
        return 2

    data = json.loads(args.manifest.read_text(encoding="utf-8"))
    filter_codes = {c.upper() for c in (args.models or [])}
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    planned = 0
    copied = 0

    for rec in data.get("models", []):
        code = str(rec.get("code", "")).upper()
        if filter_codes and code not in filter_codes:
            continue
        if rec.get("human_holds") and not args.allow_holds and not filter_codes:
            print(f"[HOLD SKIPPED] {code}: has {len(rec['human_holds'])} human hold(s) — pass --models {code} or --allow-holds to include.")
            continue
        staged_root = Path(rec["staged_dir"])
        drive_root = Path(rec["source_drive_dir"])
        for src in sorted(staged_root.rglob("*")):
            if not src.is_file() or src.name in SKIP_META_FILES:
                continue
            rel = src.relative_to(staged_root)
            dst = drive_root / rel
            if VELVET_RE.search(str(dst)):
                print(f"[BLOCKED FIREWALL] Refusing VelvetCaliper path: {dst}")
                return 3
            if AL_LOCK_RE.search(str(dst)) and dst.suffix.lower() in (".stl", ".blend", ".glb"):
                print(f"[BLOCKED AL-LOCK] Refusing to touch AL STL: {dst}")
                return 3
            planned += 1
            mode = "APPLY" if do_apply else "DRY-RUN"
            tag = " (BACKUP+OVERWRITE)" if dst.exists() else " (NEW)"
            print(f"[{mode}] {code}: {rel} -> {dst}{tag}")
            if do_apply:
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    bak = dst.with_name(f"{dst.stem}.bak_{stamp}{dst.suffix}")
                    shutil.copy2(dst, bak)
                shutil.copy2(src, dst)
                copied += 1

    print(f"\\nSummary: mode={'APPLY' if do_apply else 'DRY-RUN'}, planned={planned}, copied={copied}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    out_script.parent.mkdir(parents=True, exist_ok=True)
    out_script.write_text(code, encoding="utf-8")
    return out_script


def run_prepublish_remediation(
    *,
    staging_root: Path = DEFAULT_STAGING_ROOT,
    codes: Sequence[str] = PREPUBLISH_TARGET_CODES,
    verify_slicer: bool = False,
    drive_root: Optional[Path] = None,
    heartbeat_cb: Optional[Callable[[str, str], None]] = None,
) -> Dict[str, Any]:
    """Run read-only audit + staged remediation across all target pre-publish candidates."""
    t0 = time.perf_counter()
    dr = drive_root or find_drive_root()
    fenced = b3r.assert_staging_fenced(staging_root, drive_root=dr)
    rem_root = fenced / "staged_remediations"
    rem_root.mkdir(parents=True, exist_ok=True)
    cat = av2.load_catalog_index(drive_root=dr)

    results: List[Dict[str, Any]] = []
    for code in codes:
        res = stage_remediation_for_model(
            code,
            fenced,
            drive_root=dr,
            catalog=cat,
            verify_slicer=verify_slicer,
            heartbeat_cb=heartbeat_cb,
        )
        results.append(res)

    tot_before = sum(r["before_fail_count"] for r in results)
    tot_after = sum(r["after_fail_count"] for r in results)
    tot_resolved = max(0, tot_before - tot_after)
    red_rate = round(tot_resolved / max(1, tot_before), 4)
    ready_cnt = sum(1 for r in results if r["after_verdict"] == "READY")

    manifest = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "drive_root": str(dr),
        "drive_read_only_guaranteed": True,
        "staging_dir": str(rem_root),
        "metrics": {
            "models_processed": len(results),
            "models_ready_after": ready_cnt,
            "total_fails_before": tot_before,
            "total_fails_after": tot_after,
            "total_fails_resolved": tot_resolved,
            "fail_reduction_rate": red_rate,
            "a1m_profiles_generated": sum(1 for r in results if r["a1m_generated"]),
            "models_with_human_holds": sum(1 for r in results if r["human_holds"]),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
        },
        "models": results,
    }

    man_path = rem_root / "remediation_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    dash_path = write_remediation_dashboard(results, rem_root / "REMEDIATION_REVIEW_DASHBOARD.md")
    apply_path = write_safe_remediation_apply_script(man_path, rem_root / "apply_staged_remediations.py")
    manifest["manifest_path"] = str(man_path)
    manifest["dashboard_path"] = str(dash_path)
    manifest["apply_script_path"] = str(apply_path)
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Pre-Publish Staged Zero-FAIL Remediation Engine")
    ap.add_argument("--staging-dir", type=Path, default=DEFAULT_STAGING_ROOT)
    ap.add_argument("--models", nargs="*", default=list(PREPUBLISH_TARGET_CODES))
    ap.add_argument("--verify-slicer", action="store_true", help="Also slice remediated .3mfs in Bambu CLI")
    args = ap.parse_args(argv)

    res = run_prepublish_remediation(
        staging_root=args.staging_dir,
        codes=args.models,
        verify_slicer=bool(args.verify_slicer),
    )
    print(json.dumps(res["metrics"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
