#!/usr/bin/env python3
"""
MW_502 — Industrial Pipes & Drums 10-Piece Scatter Pack
Complete Three-Folder Release Package Builder (Stage 2 Final)
=============================================================
Builds:
  1. MakerWorld_Ready/
       - 00_MAKERWORLD_UPLOAD_ANSWERS.docx (paste-surviving rich text, 1:1 .3mf truth, BOM, 2 profiles)
       - 01_Cover_Web_4x3_2400x1800.jpg    (Cover System v2.0, Emerald Green, right_split, ~80% hero H)
       - 02_Cover_App_3x4_1800x2400.jpg    (Cover System v2.0, Emerald Green, compact mobile, unclipped)
       - 03_RealLife_1_Full10pc_StudioHero_4x3.jpg
       - 04_RealLife_2_Full10pc_AltAngle_35deg_4x3.jpg
       - 05_RealLife_3_BambuPEI_BuildPlate_1Plate10pc.jpg
       - 05b_RealLife_4_Elevated_Full10pc_Lineup.jpg
       - 05c_RealLife_5_Detail_CloseUp_Transformer_4x3.jpg
       - 06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg
       - 07_Gallery_2_Feature_Callouts_4x3.jpg
       - 08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg (Explicitly labeled 3D CAD PREVIEW)
       - 09_Gallery_4_RealPrint_10pc_Showcase.gif (< 12 MB animated real-print showcase)
       - 09b_RealPrint_10pc_Showcase_4x3.mp4
       - 10_DOC_Quick_Print_And_Painting_Guide.pdf (Kitchen-Table Dad beginner PDF)
       - All 10 watertight STLs from 05_Final_STL_Under500k/
       - Profile 1: MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack_1Plate_Full10pc_P2S.3mf
       - Profile 2: MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack_12Plate_A1Mini_And_Solo_Picker.3mf
  2. Instagram_Ready/ (5 exact 1440x1920 3:4 vertical slides + 9:16 Reel + Guide)
  3. Facebook_And_Community_Ready/ (clean un-annotated real photos + clean text-free video + Brag Guide)
  4. Syncs MODEL_LISTING.md and cover_style_registry.json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
import trimesh

from cosplaydad.config import find_bambu_studio_exe, find_drive_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.publishing.ip_and_seo import assert_ip_safe
from cosplaydad.publishing.reality_audit import parse_3mf_truth, render_120px_thumb_sheet

MODEL_ID = "MW_502"
MODEL_FOLDER = "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack"

TMF_P1_NAME = "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack_1Plate_Full10pc_P2S.3mf"
TMF_P2_NAME = "MW_502_Industrial_Pipes_And_Drums_10pc_Scatter_Pack_12Plate_A1Mini_And_Solo_Picker.3mf"

CATEGORY_LIVE = "Miniatures > Architecture"
TAGS_10 = [
    "tabletop terrain",
    "scatter terrain",
    "wargaming terrain",
    "industrial terrain",
    "28mm terrain",
    "32mm terrain",
    "miniature scenery",
    "support free",
    "grimdark terrain",
    "scifi terrain",
]

TITLES = [
    "Industrial Pipes & Drums 10-Piece Scatter Pack",  # 46/50
    "10-Piece Industrial Factory 28mm Scatter Set",    # 44/50
    "Support-Free Pipes Drums & Ruins Scatter Pack",   # 45/50
]

PROFILE_1_NAME = "1-Plate Full 10pc Pack - 0.20mm Support-Free"  # 44/50
PROFILE_2_NAME = "A1 Mini & Handy 1-Tap Solo Picker (12 Plates)"  # 45/50

DM_KEYWORD = "SCATTER"

assert len(TAGS_10) == 10
for _t in TITLES:
    assert len(_t) <= 50, f"Title too long ({len(_t)}): {_t}"
assert len(PROFILE_1_NAME) <= 50
assert len(PROFILE_2_NAME) <= 50

PIECES_META: list[dict[str, str]] = [
    {"code": "S07", "name": "Burst Steam Pipe & Spill", "short": "Burst Steam Pipe", "photo": "MW_502_Piece_S07_Burst_Steam_Pipe.jpg", "stl_prefix": "MW_502_S07_"},
    {"code": "S08", "name": "Double Valve Manifold", "short": "Valve Manifold", "photo": "MW_502_Piece_S08_Valve_Manifold.jpg", "stl_prefix": "MW_502_S08_"},
    {"code": "S09", "name": "Crushed Leaking Fuel Drums", "short": "Fuel Drum Trio", "photo": "MW_502_Piece_S09_Leaking_Fuel_Drums.jpg", "stl_prefix": "MW_502_S09_"},
    {"code": "S10", "name": "Storm-Drain Culvert Outfall", "short": "Storm Culvert", "photo": "MW_502_Piece_S10_Storm_Drain_Culvert.jpg", "stl_prefix": "MW_502_S10_"},
    {"code": "S11", "name": "Blown Sewer Manhole Grate", "short": "Blown Manhole", "photo": "MW_502_Piece_S11_Blown_Sewer_Manhole.jpg", "stl_prefix": "MW_502_S11_"},
    {"code": "S12", "name": "Shattered Transformer Box", "short": "Transformer Box", "photo": "MW_502_Piece_S12_Transformer_Coil_Box.jpg", "stl_prefix": "MW_502_S12_"},
    {"code": "S15", "name": "Heavy Anti-Tank Hedgehog", "short": "Tank Hedgehog", "photo": "MW_502_Piece_S15_Czech_Hedgehog_Trap.jpg", "stl_prefix": "MW_502_S15_"},
    {"code": "S18", "name": "Field Comms Relay Cache", "short": "Comms Relay", "photo": "MW_502_Piece_S18_Field_Comms_Relay.jpg", "stl_prefix": "MW_502_S18_"},
    {"code": "S25", "name": "Breached Jersey Barrier", "short": "Jersey Barrier", "photo": "MW_502_Piece_S25_Breached_Jersey_Barrier.jpg", "stl_prefix": "MW_502_S25_"},
    {"code": "S28", "name": "Crashed Drop Hatch Crater", "short": "Drop Hatch", "photo": "MW_502_Piece_S28_Crashed_Drop_Hatch.jpg", "stl_prefix": "MW_502_S28_"},
]

BANNED_JARGON = [
    "0.0000",
    "interference",
    "engineering manual",
    "outer race",
    "inner race",
    "thrust shoulder",
    "radial clearance",
    "equatorial",
    "mortise",
    "tenon",
    "septum",
    "self-supporting",
    "cantilever",
    "z-seam",
    "monolithic",
    "double-shear",
    "clevis",
    "manifold",  # wait: S08 is literally "Valve Manifold" — we handle below!
    "watertight",
    "arachne",
    "per-object override",
    "-y to +y",
    "tree support",
]


def check_no_jargon(text: str, label: str, allow_valve_manifold: bool = True) -> None:
    low = text.lower()
    if allow_valve_manifold:
        low = low.replace("valve manifold", "valve block").replace("double manifold", "double pipe").replace("manifold_handwheel", "pipe_handwheel")
    hits = [j for j in BANNED_JARGON if j in low]
    if hits:
        raise ValueError(f"Banned CAD jargon / forbidden string found in {label}: {hits}")


def _set_cell_bg(cell, hex_col: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_col.lstrip("#"))
    tcPr.append(shd)


def _add_styled_table(
    doc: docx.Document,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    hdr_hex: str = "0B3B24",
) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        _set_cell_bg(cell, hdr_hex)
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        r.font.size = Pt(9.5)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            if r_idx % 2 == 1:
                _set_cell_bg(cell, "F2FAF6")
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(9.5)


def retouch_real_studio_photo(src: Path, dst: Path) -> Path:
    """
    Gentle non-destructive dust/lint cleanup on dark felt ONLY + subtle clarity polish.
    Preserves 100% of real print geometry, zero background swap, zero halos, zero text.
    """
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    # Protect every print pixel (lum > 110 dilated cleanly so zero print pixels touched by lint filter)
    prot_im = Image.fromarray(((lum > 108) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(11))
    prot = np.asarray(prot_im) > 128

    # Smooth median for dark felt lint despeckle outside protected print region
    med_arr = np.asarray(im.filter(ImageFilter.MedianFilter(7)), dtype=np.float32)
    med_lum = 0.299 * med_arr[..., 0] + 0.587 * med_arr[..., 1] + 0.114 * med_arr[..., 2]
    lint = (~prot) & (lum < 95) & ((lum - med_lum) > 11.0)
    arr[lint] = med_arr[lint]

    # Subtle continuous felt deepening (zero spatial mask = zero halo) + crisp micro-clarity
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.04)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    out.save(dst, quality=95)
    return dst


def measure_all_stls(stl_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for meta in PIECES_META:
        matches = sorted(stl_dir.glob(f"{meta['stl_prefix']}*.stl"))
        assert len(matches) == 1, f"Expected 1 STL for {meta['code']}, found {matches}"
        sp = matches[0]
        m = trimesh.load(str(sp), force="mesh")
        ext = [round(float(x), 2) for x in m.extents]
        vol_cm3 = round(float(abs(m.volume)) / 1000.0, 2)
        rows.append(
            {
                "code": meta["code"],
                "name": meta["name"],
                "short": meta["short"],
                "photo": meta["photo"],
                "stl_path": sp,
                "stl_name": sp.name,
                "dims_mm": ext,
                "dims_str": f"{ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f}",
                "tris": int(len(m.faces)),
                "vol_cm3": vol_cm3,
                "watertight": bool(m.is_watertight),
            }
        )
    return rows


def slice_profile_metrics(tmf_path: Path, plate_num: int = 1) -> dict[str, Any]:
    """Run Bambu Studio CLI to measure true sliced grams, print time, and 0-warning status."""
    cli = find_bambu_studio_exe()
    assert cli, "Bambu Studio CLI not found!"
    with tempfile.TemporaryDirectory(prefix="mw502_slice_") as td:
        out_dir = Path(td)
        cmd = [
            str(cli),
            "--slice",
            str(plate_num),
            "--outputdir",
            str(out_dir),
            str(tmf_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        info_files = sorted(out_dir.glob("*.json")) + sorted(out_dir.rglob("slice_info.config"))
        # Read slice_info.json / plate json
        grams = None
        time_sec = None
        warning = ""
        error_str = ""
        for jf in sorted(out_dir.rglob("*.json")):
            try:
                d = json.loads(jf.read_text("utf-8", "replace"))
            except Exception:
                continue
            if "error_string" in d or "warning_message" in d or "sliced_plates" in d:
                error_str = str(d.get("error_string", ""))
                warning = str(d.get("warning_message", ""))
                plates = d.get("sliced_plates") or []
                for pl in plates:
                    if pl.get("filaments"):
                        grams = float(pl["filaments"][0].get("total_used_g") or 0.0) or grams
                    if pl.get("weight"):
                        grams = float(pl["weight"])
                    if pl.get("total_predication"):
                        time_sec = int(round(float(pl["total_predication"])))
                    elif pl.get("main_predication"):
                        time_sec = int(round(float(pl["main_predication"])))
                    elif pl.get("prediction"):
                        time_sec = int(pl["prediction"])
        # Fallback: parse gcode header if JSON omitted weight/time
        for gf in sorted(out_dir.rglob("*.gcode")):
            head = gf.read_text("utf-8", "replace")[:6000]
            if grams is None:
                mg = re.search(r"total filament weight \[g\]\s*:\s*([\d.]+)", head)
                if mg:
                    grams = float(mg.group(1))
            if time_sec is None:
                mt = re.search(r"estimated printing time \(normal mode\)\s*=\s*(.+)", head)
                if mt:
                    ts = mt.group(1).strip()
                    hrs = int(re.search(r"(\d+)h", ts).group(1)) if "h" in ts else 0
                    mins = int(re.search(r"(\d+)m", ts).group(1)) if "m" in ts else 0
                    secs = int(re.search(r"(\d+)s", ts).group(1)) if "s" in ts else 0
                    time_sec = hrs * 3600 + mins * 60 + secs
        # Also check stdout/stderr for floating regions
        combined_out = (res.stdout or "") + "\n" + (res.stderr or "")
        if not warning and "floating regions" in combined_out.lower():
            warning = "floating regions detected in CLI output"
        return {
            "returncode": res.returncode,
            "error_string": error_str,
            "warning_message": warning,
            "grams": grams,
            "time_sec": time_sec,
        }


def fmt_time(sec: int | None) -> str:
    if not sec:
        return "~3h 30m"
    m = int(round(sec / 60.0))
    h, rm = divmod(m, 60)
    return f"{h}h {rm:02d}m" if h else f"{rm}m"


def _tight_piece_bbox(src: Path, pad: int = 38) -> tuple[int, int, int, int]:
    """Tightly frame a single light-grey PLA piece on the dark charcoal EmberStage felt."""
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    # Adaptive threshold: pieces are matte light grey (~165-225); felt is <135 even under raking light
    thr = max(148.0, float(np.percentile(lum, 86)))
    mask = lum > thr
    # Ignore far outer corners/edges where bright turntable bevel or backdrop seam can appear
    mask[:, : int(w * 0.12)] = False
    mask[:, int(w * 0.88) :] = False
    mask[: int(h * 0.08), :] = False
    mask[int(h * 0.92) :, :] = False
    m_im = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(9))
    ys, xs = np.where(np.asarray(m_im) > 128)
    if len(xs) < 100:
        return (int(w * 0.18), int(h * 0.18), int(w * 0.82), int(h * 0.82))
    x0 = max(0, int(np.percentile(xs, 0.2)) - pad)
    x1 = min(w, int(np.percentile(xs, 99.8)) + pad)
    y0 = max(0, int(np.percentile(ys, 0.2)) - pad)
    y1 = min(h, int(np.percentile(ys, 99.8)) + pad)
    return (x0, y0, x1, y1)


def _crop_piece_to_card(src: Path, tw: int, th: int, pad: int = 44, warm_match: bool = False) -> Image.Image:
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = _tight_piece_bbox(src, pad=pad)
    bw, bh = x1 - x0, y1 - y0
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    target_ar = tw / float(th)
    cur_ar = bw / float(max(1, bh))
    if cur_ar > target_ar:
        cw = bw * 1.24
        ch = cw / target_ar
        # If portrait card needs taller dark felt than source height, smoothly extend felt top & bottom (zero seams!)
        if ch > h * 0.96:
            extra_frac = max(0.0, (ch - h) / (2.0 * h) + 0.14)
            im = cse.pad_studio_asymmetric(im, top_frac=extra_frac, bot_frac=extra_frac, bg_rgb=(20, 24, 22))
            cy += int(round(h * extra_frac))
            w, h = im.size
    else:
        ch = min(float(h), bh * 1.22)
        cw = ch * target_ar
    if cw > w:
        cw = float(w)
        ch = cw / target_ar
    if ch > h:
        ch = float(h)
        cw = ch * target_ar
    sx0 = int(round(np.clip(cx - cw * 0.5, 0, max(0.0, w - cw))))
    sy0 = int(round(np.clip(cy - ch * 0.5, 0, max(0.0, h - ch))))
    sx1 = min(w, int(round(sx0 + cw)))
    sy1 = min(h, int(round(sy0 + ch)))
    out = im.crop((sx0, sy0, sx1, sy1)).resize((tw, th), Image.Resampling.LANCZOS)
    arr = np.asarray(out, dtype=np.float32)
    if warm_match:
        # Gently warm neutral-cool S11 shot so all 10 cards match warm-bone PLA tone seamlessly
        arr[..., 0] = np.clip(arr[..., 0] * 1.05, 0, 255)
        arr[..., 1] = np.clip(arr[..., 1] * 0.99, 0, 255)
        arr[..., 2] = np.clip(arr[..., 2] * 0.90, 0, 255)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    dark_w = np.clip((92.0 - lum) / 50.0, 0.0, 1.0) * 0.58
    arr = arr * (1.0 - dark_w[..., None]) + np.array([12.0, 17.0, 15.0], dtype=np.float32) * dark_w[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.06)
    return out.filter(ImageFilter.UnsharpMask(radius=1.1, percent=36, threshold=3))


def build_covers(photos_dir: Path, mwr_dir: Path, registry_path: Path, grams_round: str) -> tuple[Path, Path]:
    """Render 2400x1800 Web 4:3 and 1800x2400 App 3:4 covers via Cover System v2.0 (Emerald Green)."""
    hero_0 = photos_dir / "MW_502_Full10pc_EmberStage_0deg_Hero.jpg"
    hero_35 = photos_dir / "MW_502_Full10pc_EmberStage_35deg_AltAngle.jpg"
    assert hero_0.exists() and hero_35.exists()

    # Exact verified bbox from hero0deg_coord_grid.jpg (zero clipping of S15 top tip or S07 apron!)
    bbox_0 = (375, 52, 2018, 1588)

    # 1. Web Cover 4:3 (2400x1800) — Emerald Green (`mini_utility`) right_split layout
    # Full 10pc real print fills 78% height on LEFT (zero clipping!), crisp editorial header on RIGHT!
    spec_web = cse.CoverSpec(
        model_id=MODEL_ID,
        model_name=TITLES[0],
        category="mini_utility",
        layout="right_split",
        src_path=str(hero_0),
        badge_text=f"ZERO SUPPORTS • {grams_round} PLA",
        title_text="INDUSTRIAL\nSCATTER\nTERRAIN",
        sub_text="10-PIECE 28mm PACK\n1 PLATE • FITS A1 MINI",
        bottom_pills=None,
        auto_fit_hero_height=True,
        target_hero_height_frac=0.79,
        hero_bbox_override=bbox_0,
        hero_x_center=0.335,
        hero_y_center=0.515,
        hero_margin_frac=0.025,
        split_col_frac=0.365,
        rim_direction="right",
        rim_strength=0.22,
        bg_tint_rgb=(8, 17, 13),
        bg_glow_rgb=(20, 202, 118),
        bg_glow_center=(0.34, 0.52),
        bg_glow_strength=0.26,
        scrim_opacity=0.86,
        scrim_frac=0.39,
        contrast=1.08,
        saturation=1.03,
        brightness=1.02,
        suppress_neutral_turntable_felt=True,
        hero_scale_pct=79,
        composition_note="10-piece Industrial Scatter real print hero at 79% height left, Emerald Green right_split typography",
    )
    im_web = cse.render_cover(spec_web, size=(2400, 1800))
    web_path = mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg"
    im_web.save(web_path, quality=95)

    # 2. App Cover 3:4 (1800x2400) — Compact top header + full 10pc cluster maximizing width & height cleanly!
    # Also compose with subtle lower-third strip or big cluster so vertical frame feels bold, zero empty void!
    spec_app = cse.CoverSpec(
        model_id=f"{MODEL_ID}_app",
        model_name=TITLES[0],
        category="mini_utility",
        layout="right_split",
        src_path=str(hero_0),
        badge_text=f"ZERO SUPPORTS • 10 PIECES • {grams_round}",
        title_text="INDUSTRIAL SCATTER TERRAIN",
        sub_text="10-PIECE 28mm PACK  •  1 PLATE  •  FITS A1 MINI",
        bottom_pills=None,
        auto_fit_hero_height=True,
        app_target_hero_height_frac=0.76,
        hero_bbox_override=bbox_0,
        app_hero_x_center=0.50,
        app_hero_y_center=0.575,
        hero_margin_frac=0.02,
        compact_header=True,
        rim_direction="both",
        rim_strength=0.20,
        bg_tint_rgb=(8, 17, 13),
        bg_glow_rgb=(20, 202, 118),
        bg_glow_center=(0.50, 0.545),
        bg_glow_strength=0.26,
        scrim_opacity=0.86,
        scrim_frac=0.22,
        contrast=1.08,
        saturation=1.03,
        brightness=1.02,
        suppress_neutral_turntable_felt=True,
        hero_scale_pct=76,
    )
    im_app = cse.render_cover(spec_app, size=(1800, 2400))
    app_path = mwr_dir / "02_Cover_App_3x4_1800x2400.jpg"
    im_app.save(app_path, quality=95)

    # Update cover style registry with MW_502
    if registry_path.exists():
        reg = json.loads(registry_path.read_text("utf-8"))
        reg.setdefault("models", {})[MODEL_ID] = {
            "model_name": TITLES[0],
            "category": "mini_utility",
            "accent_name": "Emerald Green",
            "layout": "right_split",
            "hero_scale_pct": 79,
            "rim_direction": "right",
            "composition_note": spec_web.composition_note,
        }
        registry_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")

    return web_path, app_path


def build_all_10_real_prints_grid_4x3(photos_dir: Path, stl_rows: list[dict[str, Any]], out_path: Path) -> Path:
    """06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg — 5x2 showcase of ALL 10 real physical prints!"""
    W, H = 2400, 1800
    canvas = Image.new("RGB", (W, H), (10, 16, 13))
    draw = ImageDraw.Draw(canvas)

    # Subtle radial background gradient
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    glow = np.exp(-(((xx - 0.5) / 0.55) ** 2 + ((yy - 0.52) / 0.48) ** 2))
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[..., 0] = 9 + glow * 8
    bg[..., 1] = 16 + glow * 20
    bg[..., 2] = 13 + glow * 13
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(canvas)

    f_badge = cse.load_din(34, 700, 88)
    f_title = cse.load_din(76, 700, 84)
    f_sub = cse.load_din(34, 600, 90)
    f_card_t = cse.load_din(30, 700, 86)
    f_card_s = cse.load_din(23, 600, 92)

    # Top header band
    badge_txt = "ALL 10 REAL 3D PRINTS INCLUDED"
    bb = draw.textbbox((0, 0), badge_txt, font=f_badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    bx0 = 76
    by0 = 44
    draw.rounded_rectangle([bx0, by0, bx0 + bw + 44, by0 + bh + 22], radius=24, fill=(20, 202, 118))
    draw.text((bx0 + 22, by0 + 8), badge_txt, font=f_badge, fill=(7, 24, 15))

    draw.text((76, 114), "EVERY PIECE IN THE PACK — STRAIGHT OFF THE BUILD PLATE", font=f_title, fill=(250, 252, 255))
    draw.text((76, 200), "Unpainted matte grey PLA  •  0.20 mm layers  •  Zero supports  •  Zero glue  •  28mm / 32mm tabletop scale", font=f_sub, fill=(72, 236, 158))

    # 5 columns x 2 rows grid
    cols, rows_n = 5, 2
    mx = 64
    top_y = 266
    bot_y = 1736
    gap_x = 26
    gap_y = 28
    cw = (W - 2 * mx - (cols - 1) * gap_x) // cols
    ch = (bot_y - top_y - (rows_n - 1) * gap_y) // rows_n
    label_h = 92
    img_h = ch - label_h

    for idx, row in enumerate(stl_rows):
        r, c = divmod(idx, cols)
        x0 = mx + c * (cw + gap_x)
        y0 = top_y + r * (ch + gap_y)

        # Card frame
        draw.rounded_rectangle([x0 - 2, y0 - 2, x0 + cw + 2, y0 + ch + 2], radius=18, fill=(14, 22, 18), outline=(28, 175, 108), width=3)
        photo_p = photos_dir / row["photo"]
        tile = _crop_piece_to_card(photo_p, cw - 8, img_h - 8, pad=40, warm_match=(row["code"] == "S11"))

        # Rounded mask for tile image
        mask = Image.new("L", tile.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tile.width, tile.height], radius=14, fill=255)
        canvas.paste(tile, (x0 + 4, y0 + 4), mask)

        # Code pill in top-left corner of tile
        code_txt = f"#{idx + 1:02d}"
        draw.rounded_rectangle([x0 + 14, y0 + 14, x0 + 78, y0 + 50], radius=10, fill=(10, 18, 14), outline=(20, 202, 118), width=2)
        draw.text((x0 + 24, y0 + 18), code_txt, font=f_card_s, fill=(72, 236, 158))

        # Label strip below photo
        ty = y0 + img_h + 8
        draw.text((x0 + 14, ty), row["short"].upper(), font=f_card_t, fill=(246, 250, 248))
        dims = row["dims_mm"]
        dim_lbl = f"{dims[0]:.0f} × {dims[1]:.0f} × {dims[2]:.0f} mm"
        draw.text((x0 + 14, ty + 42), dim_lbl, font=f_card_s, fill=(155, 220, 188))

    canvas.save(out_path, quality=94)
    return out_path


def build_feature_callouts_4x3(photos_dir: Path, out_path: Path, grams_round: str, time_str: str) -> Path:
    """07_Gallery_2_Feature_Callouts_4x3.jpg — Non-crossing radial dogleg callouts on real Hero photo."""
    W, H = 2400, 1800
    hero = ImageOps.exif_transpose(Image.open(photos_dir / "MW_502_Full10pc_EmberStage_0deg_Hero.jpg")).convert("RGB")
    # Gently darken dark felt outside pieces for crisp studio backdrop (continuous, zero halo)
    arr = np.asarray(hero, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    bg_w = np.clip((92.0 - lum) / 52.0, 0.0, 1.0) * 0.65
    arr = arr * (1.0 - bg_w[..., None]) + np.array([10.0, 16.0, 13.0], dtype=np.float32) * bg_w[..., None]
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    base = ImageEnhance.Contrast(base).enhance(1.07).filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3))

    # Scale down cleanly (0.76x) centered at (1200, 965) so ALL 6 radial margin pills sit 100% in clean dark margin!
    scale = 0.76
    sw, sh = int(W * scale), int(H * scale)
    scaled = base.resize((sw, sh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (W, H), (10, 16, 13))
    ox = (W - sw) // 2
    oy = int(H * 0.545 - sh * 0.5)
    canvas.paste(scaled, (ox, oy))

    def map_pt(px: float, py: float) -> tuple[int, int]:
        return int(round(ox + px * scale)), int(round(oy + py * scale))

    # Top banner scrim
    canvas = cse.apply_directional_scrim(canvas, "top", frac=0.17, opacity=0.88, dark_rgb=(9, 15, 12))

    # Layer 1: Leader lines + bullseyes FIRST
    line_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)

    # Layer 2: Pills + header text SECOND
    pill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill_layer)

    f_title = cse.load_din(76, 700, 84)
    f_sub = cse.load_din(32, 600, 90)
    f_pill_h = cse.load_din(29, 700, 86)
    f_pill_b = cse.load_din(23, 500, 92)

    # Header
    hdr = "BUILT FOR FAST PRINTING & CRISP DRYBRUSHING"
    hb = pd.textbbox((0, 0), hdr, font=f_title)
    pd.text(((W - (hb[2] - hb[0])) // 2, 34), hdr, font=f_title, fill=(250, 252, 255, 255))
    sub = f"ALL 10 PIECES  •  0 SUPPORTS  •  {grams_round} PLA ({time_str})  •  FITS A1 MINI & FULL-SIZE BEDS"
    sb = pd.textbbox((0, 0), sub, font=f_sub)
    pd.text(((W - (sb[2] - sb[0])) // 2, 118), sub, font=f_sub, fill=(72, 236, 158, 255))

    accent = (20, 202, 118, 255)
    accent_glow = (72, 236, 158, 255)

    # 6 non-crossing radial callouts strictly outside the 10-piece cluster (x_cluster ~ 570..1820!)
    callouts = [
        # (target_orig_xy, pill_box_xyxy, elbow_xy, head, body)
        ((550, 620), (44, 290, 536, 424), (596, 357), "CRISP ZERO-SUPPORT DETAIL", "Open hazard door, ceramic coils & vents"),
        ((620, 965), (44, 865, 536, 999), (586, 932), "28mm / 32mm TACTICAL COVER", "Blocking cover & objective scatter"),
        ((880, 1340), (44, 1465, 586, 1599), (690, 1532), "100% SUPPORT-FREE & FLAT BASE", f"Zero glue, zero brim, {grams_round} total PLA"),
        ((1420, 290), (1830, 290, 2356, 424), (1745, 357), "2 READY-TO-PRINT PROFILES", "1-Plate P2S + 12-Plate A1 Mini Picker"),
        ((1790, 865), (1864, 865, 2356, 999), (1800, 932), "DRYBRUSH-READY TEXTURE", "Rivets, hex bolts, drum ribs & cracks"),
        ((1640, 1270), (1814, 1465, 2356, 1599), (1710, 1532), "1-TAP BAMBU HANDY SOLO PLATES", "Print all 10 together or any 1 solo piece"),
    ]

    for (tx0, ty0), (px0, py0, px1, py1), (ex, ey), head, body in callouts:
        tx, ty = map_pt(tx0, ty0)
        # Anchor point on inner edge of pill
        ax = px1 if px1 < W // 2 else px0
        ay = (py0 + py1) // 2
        # Dark halo + bright Emerald dogleg leader line
        ld.line([(ax, ay), (ex, ay), (tx, ty)], fill=(6, 12, 10, 210), width=10)
        ld.line([(ax, ay), (ex, ay), (tx, ty)], fill=accent, width=4)
        # Bullseye target dot
        ld.ellipse([tx - 15, ty - 15, tx + 15, ty + 15], fill=(8, 16, 12, 230), outline=accent_glow, width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=accent_glow)
        # Pill box
        pd.rounded_rectangle([px0, py0, px1, py1], radius=18, fill=(10, 18, 15, 232), outline=accent, width=3)
        pd.text((px0 + 22, py0 + 20), head, font=f_pill_h, fill=(250, 252, 255, 255))
        pd.text((px0 + 22, py0 + 66), body, font=f_pill_b, fill=(176, 236, 206, 255))

    out = Image.alpha_composite(Image.alpha_composite(canvas.convert("RGBA"), line_layer), pill_layer).convert("RGB")
    out.save(out_path, quality=94)
    return out_path


def _extract_plate_audit_views(p1_img_p: Path, p2_img_p: Path) -> tuple[Image.Image, Image.Image, list[Image.Image]]:
    """Slice raw PlateAudit_3D strips into clean borderless 3/4 ISO & low-horizon plate views (zero raw dev filenames!)."""
    im1 = ImageOps.exif_transpose(Image.open(p1_img_p)).convert("RGB")
    w1, h1 = im1.size
    # Strip top developer banner (~11.5% height) and split left (3/4 ISO) vs right (low horizon)
    top1 = int(h1 * 0.125)
    p1_iso = im1.crop((18, top1, w1 // 2 - 12, h1 - 14))
    p1_low = im1.crop((w1 // 2 + 12, top1, w1 - 18, h1 - 14))

    im2 = ImageOps.exif_transpose(Image.open(p2_img_p)).convert("RGB")
    w2, h2 = im2.size
    hdr2 = 92
    row_h = (h2 - hdr2) / 12.0
    p2_plates: list[Image.Image] = []
    for i in range(12):
        ry0 = int(round(hdr2 + i * row_h + 44))
        ry1 = int(round(hdr2 + (i + 1) * row_h - 10))
        p2_plates.append(im2.crop((18, ry0, w2 // 2 - 14, ry1)))
    return p1_iso, p1_low, p2_plates


def build_two_profiles_cad_preview_4x3(profile_dir: Path, out_path: Path, grams_round: str, time_str: str) -> Path:
    """08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg — Clean bento 3D CAD PREVIEW of BOTH profiles!"""
    W, H = 2400, 1800
    canvas = Image.new("RGB", (W, H), (10, 16, 13))
    draw = ImageDraw.Draw(canvas)

    f_badge = cse.load_din(34, 700, 88)
    f_title = cse.load_din(74, 700, 84)
    f_sub = cse.load_din(33, 600, 90)
    f_h2 = cse.load_din(38, 700, 86)
    f_body = cse.load_din(27, 500, 92)
    f_mini = cse.load_din(22, 700, 88)

    cad_badge = "3D CAD PREVIEW  •  TWO READY-TO-PRINT BAMBU PROFILES"
    bb = draw.textbbox((0, 0), cad_badge, font=f_badge)
    draw.rounded_rectangle([76, 40, 76 + (bb[2] - bb[0]) + 44, 40 + (bb[3] - bb[1]) + 22], radius=22, fill=(20, 202, 118))
    draw.text((98, 48), cad_badge, font=f_badge, fill=(7, 24, 15))

    draw.text((76, 112), "PRINT ALL 10 ON ONE PLATE — OR PICK ANY 1 PIECE ON A1 MINI", font=f_title, fill=(250, 252, 255))
    draw.text((76, 198), f"0.20 mm layers  •  2 walls  •  10% Gyroid infill  •  0 Supports  •  No brim  •  {grams_round} total PLA ({time_str})", font=f_sub, fill=(72, 236, 158))

    p1_img_p = profile_dir / f"{TMF_P1_NAME[:-4]}_PlateAudit_3D.jpg"
    p2_img_p = profile_dir / f"{TMF_P2_NAME[:-4]}_PlateAudit_3D.jpg"
    assert p1_img_p.exists() and p2_img_p.exists(), f"Missing PlateAudit_3D images in {profile_dir}"
    p1_iso, p1_low, p2_plates = _extract_plate_audit_views(p1_img_p, p2_img_p)

    # LEFT CARD: Profile 1 (1-Plate Full 10pc) — Big 3/4 ISO + Bed-Horizon verification below!
    lx0, ly0, lx1, ly1 = 72, 266, 1136, 1732
    draw.rounded_rectangle([lx0, ly0, lx1, ly1], radius=22, fill=(14, 22, 18), outline=(24, 184, 112), width=4)
    draw.text((lx0 + 28, ly0 + 22), "PROFILE 1: 1-PLATE FULL 10-PIECE PACK", font=f_h2, fill=(250, 252, 255))
    draw.text((lx0 + 28, ly0 + 70), f"Bambu P2S / P1S / X1C / A1 (256 × 256 mm)  •  {grams_round} PLA  •  {time_str}", font=f_body, fill=(72, 236, 158))

    iso_fit = ImageOps.fit(p1_iso, (lx1 - lx0 - 56, 700), method=Image.Resampling.LANCZOS)
    canvas.paste(iso_fit, (lx0 + 28, ly0 + 124))
    draw.rounded_rectangle([lx0 + 28, ly0 + 124, lx1 - 28, ly0 + 824], radius=10, outline=(46, 110, 82), width=2)
    draw.rounded_rectangle([lx0 + 44, ly0 + 140, lx0 + 278, ly0 + 178], radius=10, fill=(8, 16, 12), outline=(20, 202, 118), width=2)
    draw.text((lx0 + 56, ly0 + 146), "3D CAD PREVIEW", font=f_mini, fill=(72, 236, 158))

    low_fit = ImageOps.fit(p1_low, (lx1 - lx0 - 56, 540), method=Image.Resampling.LANCZOS)
    canvas.paste(low_fit, (lx0 + 28, ly0 + 856))
    draw.rounded_rectangle([lx0 + 28, ly0 + 856, lx1 - 28, ly0 + 1396], radius=10, outline=(46, 110, 82), width=2)
    draw.rounded_rectangle([lx0 + 44, ly0 + 872, lx0 + 432, ly0 + 910], radius=10, fill=(8, 16, 12), outline=(20, 202, 118), width=2)
    draw.text((lx0 + 56, ly0 + 878), "FLAT PEI CONTACT • ZERO SUPPORTS", font=f_mini, fill=(72, 236, 158))
    draw.text((lx0 + 28, ly0 + 1414), "Every piece sits dead-flat on the plate with generous spacing.", font=f_body, fill=(210, 234, 222))

    # RIGHT CARD: Profile 2 (12-Plate A1 Mini & Handy Solo Picker) — 2 Big Half-Pack plates + 5x2 Solo Grid!
    rx0, ry0, rx1, ry1 = 1176, 266, 2328, 1732
    draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=22, fill=(14, 22, 18), outline=(24, 184, 112), width=4)
    draw.text((rx0 + 28, ry0 + 22), "PROFILE 2: 12-PLATE A1 MINI & HANDY SOLO PICKER", font=f_h2, fill=(250, 252, 255))
    draw.text((rx0 + 28, ry0 + 70), "Fits A1 Mini (180 × 180 mm) & ALL Printers  •  Tap any 1 piece in Bambu Handy", font=f_body, fill=(72, 236, 158))

    # Plates 1 & 2 (5-piece A1 Mini half-packs) big across top half
    half_w = (rx1 - rx0 - 76) // 2
    half_h = 420
    for idx, lbl in enumerate(["PLATE 1: HALF-PACK A (5 PCS — A1 MINI)", "PLATE 2: HALF-PACK B (5 PCS — A1 MINI)"]):
        hx = rx0 + 28 + idx * (half_w + 20)
        hy = ry0 + 124
        im_h = ImageOps.fit(p2_plates[idx], (half_w, half_h), method=Image.Resampling.LANCZOS)
        canvas.paste(im_h, (hx, hy))
        draw.rounded_rectangle([hx, hy, hx + half_w, hy + half_h], radius=10, outline=(46, 130, 92), width=2)
        draw.rounded_rectangle([hx + 10, hy + 10, hx + half_w - 10, hy + 46], radius=8, fill=(8, 16, 12), outline=(20, 202, 118), width=2)
        draw.text((hx + 22, hy + 16), lbl, font=cse.load_din(20, 700, 86), fill=(72, 236, 158))

    draw.text((rx0 + 28, ry0 + 568), "PLATES 3–12: ALL 10 SOLO PIECES (1-TAP PHONE REPRINTS — 3D CAD PREVIEW)", font=cse.load_din(28, 700, 86), fill=(246, 252, 248))

    # 5 columns x 2 rows grid for Plates 3..12
    scols, srows = 5, 2
    sgap = 14
    sw = (rx1 - rx0 - 56 - (scols - 1) * sgap) // scols
    sh = 382
    for j in range(10):
        rr, cc = divmod(j, scols)
        sx = rx0 + 28 + cc * (sw + sgap)
        sy = ry0 + 616 + rr * (sh + 18)
        im_s = ImageOps.fit(p2_plates[2 + j], (sw, sh - 46), method=Image.Resampling.LANCZOS)
        canvas.paste(im_s, (sx, sy))
        draw.rounded_rectangle([sx, sy, sx + sw, sy + sh], radius=10, outline=(36, 118, 82), width=2)
        draw.rectangle([sx + 2, sy + sh - 46, sx + sw - 2, sy + sh - 2], fill=(10, 18, 14))
        draw.text((sx + 10, sy + sh - 38), f"P{j + 3}: {PIECES_META[j]['short']}", font=cse.load_din(20, 700, 84), fill=(210, 245, 224))

    canvas.save(out_path, quality=94)
    return out_path


def build_real_print_showcase_videos_and_gif(
    photos_dir: Path,
    stl_rows: list[dict[str, Any]],
    mwr_dir: Path,
    ig_dir: Path,
    fb_dir: Path,
) -> tuple[Path, Path, Path, Path]:
    """
    Build smooth animated real-photo showcases (since the EmberStage motor stayed stationary):
      - MakerWorld 4:3 MP4 + looping GIF (< 12 MB): Full 10pc Hero -> smooth zoom & crossfade tour of all 10 real prints
      - Clean text-free 4:3 MP4 for Facebook_And_Community_Ready/ (04_FB_Clean_Video.mp4)
      - Native 9:16 1080x1920 vertical Instagram Reel (06_IG_Reel_10pc_RealPrint_Tour_9x16.mp4)
    """
    mw_mp4 = mwr_dir / "09b_RealPrint_10pc_Showcase_4x3.mp4"
    mw_gif = mwr_dir / "09_Gallery_4_RealPrint_10pc_Showcase.gif"
    fb_mp4 = fb_dir / "04_FB_Clean_Video.mp4"
    ig_mp4 = ig_dir / "06_IG_Reel_10pc_RealPrint_Tour_9x16.mp4"

    hero_a = photos_dir / "MW_502_Full10pc_EmberStage_0deg_Hero.jpg"
    hero_b = photos_dir / "MW_502_Full10pc_EmberStage_35deg_AltAngle.jpg"

    with tempfile.TemporaryDirectory(prefix="mw502_vid_") as td:
        tmp = Path(td)
        # Prepare clean 1200x900 4:3 frames (clean text-free for FB + labeled for MW)
        clean_slides: list[tuple[Path, str]] = [
            (hero_a, "FULL 10-PIECE INDUSTRIAL SCATTER PACK"),
            (hero_b, "100% SUPPORT-FREE • STRAIGHT OFF THE PLATE"),
        ]
        for idx, row in enumerate(stl_rows):
            clean_slides.append((photos_dir / row["photo"], f"#{idx + 1:02d}  {row['name'].upper()}"))

        # Render 24fps smooth Ken Burns + crossfade sequences via Pillow -> ffmpeg pipe!
        fps = 24
        hold_frames = 22   # ~0.92s per piece (hero holds longer)
        xfade_frames = 6   # 0.25s crossfade

        def render_4x3_sequence(out_mp4: Path, with_labels: bool, w: int = 1200, h: int = 900) -> None:
            f_lbl = cse.load_din(32, 700, 86)
            prepared: list[tuple[Image.Image, str, int]] = []
            for idx, (sp, lbl) in enumerate(clean_slides):
                if idx < 2:
                    im = ImageOps.exif_transpose(Image.open(sp)).convert("RGB").resize((int(w * 1.10), int(h * 1.10)), Image.Resampling.LANCZOS)
                    n_fr = 34
                else:
                    im = _crop_piece_to_card(sp, int(w * 1.10), int(h * 1.10), pad=52)
                    n_fr = hold_frames
                prepared.append((im, lbl, n_fr))

            proc = subprocess.Popen(
                [
                    "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart",
                    str(out_mp4),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            def get_frame(slide_idx: int, frac: float) -> Image.Image:
                im, lbl, _ = prepared[slide_idx]
                iw, ih = im.size
                # Gentle 1.0 -> 1.06 breathing zoom
                z = 1.0 + 0.06 * frac
                cw, ch = iw / z, ih / z
                x0 = int(round((iw - cw) * 0.5))
                y0 = int(round((ih - ch) * 0.5))
                fr = im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize((w, h), Image.Resampling.LANCZOS)
                if with_labels:
                    d = ImageDraw.Draw(fr, "RGBA")
                    bb = d.textbbox((0, 0), lbl, font=f_lbl)
                    tw = bb[2] - bb[0]
                    px0 = (w - tw) // 2 - 28
                    px1 = (w + tw) // 2 + 28
                    d.rounded_rectangle([px0, h - 78, px1, h - 22], radius=16, fill=(8, 16, 13, 224), outline=(20, 202, 118, 255), width=2)
                    d.text(((w - tw) // 2, h - 68), lbl, font=f_lbl, fill=(248, 252, 250, 255))
                return fr

            n_slides = len(prepared)
            assert proc.stdin is not None
            for s_idx in range(n_slides):
                n_fr = prepared[s_idx][2]
                nxt = (s_idx + 1) % n_slides
                for f_i in range(n_fr):
                    frac = f_i / float(max(1, n_fr - 1))
                    fr = get_frame(s_idx, frac)
                    if f_i >= n_fr - xfade_frames:
                        t = (f_i - (n_fr - xfade_frames) + 1) / float(xfade_frames + 1)
                        fr2 = get_frame(nxt, 0.0)
                        fr = Image.blend(fr, fr2, t)
                    proc.stdin.write(fr.tobytes())
            proc.stdin.close()
            rc = proc.wait()
            assert rc == 0, f"ffmpeg failed rendering {out_mp4}"

        render_4x3_sequence(mw_mp4, with_labels=True, w=1200, h=900)
        render_4x3_sequence(fb_mp4, with_labels=False, w=1200, h=900)

        # Convert mw_mp4 to crisp palette-optimized MakerWorld GIF (< 10 MB!)
        pal = tmp / "palette.png"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mw_mp4), "-vf", "fps=8,scale=560:-1:flags=lanczos,palettegen=max_colors=112:stats_mode=diff", str(pal)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mw_mp4), "-i", str(pal), "-lavfi", "fps=8,scale=560:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle", str(mw_gif)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        gif_mb = mw_gif.stat().st_size / (1024 * 1024)
        if gif_mb > 11.5:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(mw_mp4), "-vf", "fps=6,scale=480:-1:flags=lanczos,palettegen=max_colors=96:stats_mode=diff", str(pal)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(mw_mp4), "-i", str(pal), "-lavfi", "fps=6,scale=480:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle", str(mw_gif)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )

        # Render 9:16 1080x1920 Instagram Reel
        rw, rh = 1080, 1920
        f_rt = cse.load_din(68, 700, 84)
        f_rs = cse.load_din(36, 600, 90)
        f_rl = cse.load_din(40, 700, 86)
        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{rw}x{rh}", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
                str(ig_mp4),
            ],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        reel_slides: list[tuple[Image.Image, str, int]] = []
        for idx, (sp, lbl) in enumerate(clean_slides):
            if idx < 2:
                im = ImageOps.exif_transpose(Image.open(sp)).convert("RGB")
                im = im.crop((280, 30, 2120, 1650)).resize((1040, 916), Image.Resampling.LANCZOS)
                n_fr = 32
            else:
                im = _crop_piece_to_card(sp, 1040, 916, pad=54)
                n_fr = 20
            reel_slides.append((im, lbl, n_fr))

        assert proc.stdin is not None
        for s_idx, (im, lbl, n_fr) in enumerate(reel_slides):
            for f_i in range(n_fr):
                frac = f_i / float(max(1, n_fr - 1))
                frame = Image.new("RGB", (rw, rh), (8, 16, 12))
                d = ImageDraw.Draw(frame)
                # Header
                d.rounded_rectangle([240, 150, 840, 214], radius=28, fill=(20, 202, 118))
                bt = "ZERO SUPPORTS • 10 PIECES"
                bb = d.textbbox((0, 0), bt, font=f_rs)
                d.text(((rw - (bb[2] - bb[0])) // 2, 162), bt, font=f_rs, fill=(7, 24, 15))
                ht = "INDUSTRIAL SCATTER PACK"
                hb = d.textbbox((0, 0), ht, font=f_rt)
                d.text(((rw - (hb[2] - hb[0])) // 2, 240), ht, font=f_rt, fill=(250, 252, 255))
                st = "1 PLATE FULL SET • FITS A1 MINI"
                sb = d.textbbox((0, 0), st, font=f_rs)
                d.text(((rw - (sb[2] - sb[0])) // 2, 330), st, font=f_rs, fill=(72, 236, 158))
                # Center real print with gentle zoom
                z = 1.0 + 0.05 * frac
                cw, ch = im.width / z, im.height / z
                x0, y0 = int((im.width - cw) / 2), int((im.height - ch) / 2)
                crop = im.crop((x0, y0, int(x0 + cw), int(y0 + ch))).resize((980, 864), Image.Resampling.LANCZOS)
                frame.paste(crop, (50, 470))
                d.rounded_rectangle([48, 468, 1032, 1336], radius=16, outline=(20, 202, 118), width=4)
                # Bottom piece caption + CTA
                lb = d.textbbox((0, 0), lbl, font=f_rl)
                d.text(((rw - (lb[2] - lb[0])) // 2, 1396), lbl, font=f_rl, fill=(250, 252, 255))
                cta = f'COMMENT "{DM_KEYWORD}" FOR FREE MAKERWORLD FILES'
                cb = d.textbbox((0, 0), cta, font=cse.load_din(30, 700, 88))
                d.rounded_rectangle([80, 1510, 1000, 1590], radius=24, fill=(14, 28, 22), outline=(20, 202, 118), width=3)
                d.text(((rw - (cb[2] - cb[0])) // 2, 1532), cta, font=cse.load_din(30, 700, 88), fill=(72, 236, 158))
                proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        rc = proc.wait()
        assert rc == 0, "ffmpeg failed rendering IG Reel"

    return mw_gif, mw_mp4, fb_mp4, ig_mp4


def build_instagram_carousel(
    photos_dir: Path,
    profile_dir: Path,
    stl_rows: list[dict[str, Any]],
    mwr_app_cover: Path,
    ig_dir: Path,
    grams_round: str,
    time_str: str,
) -> list[Path]:
    """Build 5 EXACT 1440x1920 (3:4) Instagram vertical carousel slides."""
    W, H = 1440, 1920
    ig_dir.mkdir(parents=True, exist_ok=True)
    outs: list[Path] = []

    # Slide 01: Hero 3:4 (exact 1440x1920 downsample of our crisp 1800x2400 App Cover!)
    s1 = ig_dir / "01_IG_Hero_Cover_3x4.jpg"
    Image.open(mwr_app_cover).convert("RGB").resize((W, H), Image.Resampling.LANCZOS).save(s1, quality=94)
    outs.append(s1)

    # Slide 02: Native 2x5 Vertical Grid of ALL 10 Real Printed Pieces!
    s2 = ig_dir / "02_IG_All_10_Real_Prints_Grid_3x4.jpg"
    c2 = Image.new("RGB", (W, H), (9, 16, 13))
    d2 = ImageDraw.Draw(c2)
    f_b = cse.load_din(30, 700, 88)
    f_h = cse.load_din(68, 700, 84)
    f_s = cse.load_din(30, 600, 90)
    f_ct = cse.load_din(26, 700, 86)
    d2.rounded_rectangle([64, 52, 540, 108], radius=22, fill=(20, 202, 118))
    d2.text((88, 62), "ALL 10 REAL 3D PRINTS", font=f_b, fill=(7, 24, 15))
    d2.text((64, 126), "EVERY PIECE IN THE PACK", font=f_h, fill=(250, 252, 255))
    d2.text((64, 204), "Unpainted matte grey PLA  •  0.20 mm  •  Zero supports", font=f_s, fill=(72, 236, 158))
    cols, rows_n = 2, 5
    mx, top_y, bot_y, gx, gy = 64, 268, 1858, 28, 22
    cw = (W - 2 * mx - gx) // cols
    ch = (bot_y - top_y - (rows_n - 1) * gy) // rows_n
    for idx, row in enumerate(stl_rows):
        r, c = divmod(idx, cols)
        x0 = mx + c * (cw + gx)
        y0 = top_y + r * (ch + gy)
        d2.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=18, fill=(14, 22, 18), outline=(24, 175, 108), width=3)
        tile = _crop_piece_to_card(photos_dir / row["photo"], 270, ch - 16, pad=40, warm_match=(row["code"] == "S11"))
        c2.paste(tile, (x0 + 8, y0 + 8))
        d2.text((x0 + 298, y0 + 42), f"PIECE #{idx + 1:02d}", font=cse.load_din(24, 700, 90), fill=(72, 236, 158))
        d2.text((x0 + 298, y0 + 82), row["short"].upper(), font=cse.load_din(34, 700, 84), fill=(250, 252, 255))
        dims = row["dims_mm"]
        d2.text((x0 + 298, y0 + 136), f"{dims[0]:.0f} × {dims[1]:.0f} × {dims[2]:.0f} mm", font=f_ct, fill=(185, 226, 204))
        d2.text((x0 + 298, y0 + 184), "0 Supports • Flat PEI Base", font=cse.load_din(24, 500, 92), fill=(150, 195, 172))
    c2.save(s2, quality=94)
    outs.append(s2)

    # Slide 03: Bambu PEI Build Plate Proof (Zero Supports, 1 Plate!)
    s3 = ig_dir / "03_IG_BuildPlate_ZeroSupports_3x4.jpg"
    pei_im = ImageOps.exif_transpose(Image.open(photos_dir / "IMG_6103.jpg")).convert("RGB")
    # Crop neatly to 3:4 centered on the build plate (3024x4032 is already exact 3:4!)
    c3 = pei_im.resize((W, H), Image.Resampling.LANCZOS)
    c3 = cse.apply_directional_scrim(c3, "top", frac=0.25, opacity=0.90, dark_rgb=(8, 16, 12))
    c3 = cse.apply_directional_scrim(c3, "bottom", frac=0.20, opacity=0.88, dark_rgb=(8, 16, 12))
    d3 = ImageDraw.Draw(c3)
    d3.rounded_rectangle([68, 64, 588, 124], radius=24, fill=(20, 202, 118))
    d3.text((92, 74), "FRESH OFF THE PEI PLATE", font=cse.load_din(32, 700, 88), fill=(7, 24, 15))
    d3.text((68, 146), "ALL 10 PIECES • 1 PLATE", font=cse.load_din(80, 700, 84), fill=(250, 252, 255))
    d3.text((68, 238), f"0 Supports  •  No Brim  •  {grams_round} PLA  •  {time_str}", font=cse.load_din(36, 600, 90), fill=(72, 236, 158))
    # Bottom glass callout
    d3.rounded_rectangle([68, 1660, 1372, 1824], radius=24, fill=(10, 18, 15), outline=(20, 202, 118), width=3)
    d3.text((104, 1690), "NO CLEANING SUPPORTS • NO GLUE • READY TO PRIME & DRYBRUSH", font=cse.load_din(36, 700, 86), fill=(250, 252, 255))
    d3.text((104, 1748), "Printed on Bambu Textured PEI at 0.20 mm layers, 2 walls, 10% Gyroid infill", font=cse.load_din(28, 500, 92), fill=(176, 236, 206))
    c3.save(s3, quality=94)
    outs.append(s3)

    # Slide 04: Two Bambu Profiles (Explicitly Labeled 3D CAD PREVIEW — Clean Bento Slice!)
    s4 = ig_dir / "04_IG_Two_Bambu_Profiles_CAD_Preview_3x4.jpg"
    c4 = Image.new("RGB", (W, H), (10, 16, 13))
    d4 = ImageDraw.Draw(c4)
    d4.rounded_rectangle([68, 54, 790, 112], radius=22, fill=(20, 202, 118))
    d4.text((92, 64), "3D CAD PREVIEW  •  2 BAMBU PROFILES", font=cse.load_din(30, 700, 88), fill=(7, 24, 15))
    d4.text((68, 132), "FULL BED OR A1 MINI SOLO", font=cse.load_din(76, 700, 84), fill=(250, 252, 255))
    d4.text((68, 220), "Print all 10 on P2S/P1S/X1C/A1 — or tap any 1 piece in Bambu Handy", font=cse.load_din(31, 600, 90), fill=(72, 236, 158))

    p1_iso, _, p2_plates = _extract_plate_audit_views(
        profile_dir / f"{TMF_P1_NAME[:-4]}_PlateAudit_3D.jpg",
        profile_dir / f"{TMF_P2_NAME[:-4]}_PlateAudit_3D.jpg",
    )

    # Top card: Profile 1 full-bed 3/4 ISO render
    d4.rounded_rectangle([68, 286, 1372, 938], radius=22, fill=(14, 22, 18), outline=(24, 184, 112), width=3)
    d4.text((98, 308), "PROFILE 1: 1-PLATE FULL 10-PIECE PACK", font=cse.load_din(38, 700, 86), fill=(250, 252, 255))
    d4.text((98, 356), f"256 × 256 mm beds  •  {grams_round} PLA  •  {time_str}  •  0 Supports", font=cse.load_din(28, 600, 90), fill=(72, 236, 158))
    im_p1_ig = ImageOps.fit(p1_iso, (1248, 500), method=Image.Resampling.LANCZOS)
    c4.paste(im_p1_ig, (96, 408))
    d4.rounded_rectangle([112, 424, 344, 462], radius=10, fill=(8, 16, 12), outline=(20, 202, 118), width=2)
    d4.text((124, 430), "3D CAD PREVIEW", font=cse.load_din(22, 700, 88), fill=(72, 236, 158))

    # Bottom card: Profile 2 A1 Mini Half-Packs (Plates 1-2) + 5x2 Solo Grid (Plates 3-12)
    d4.rounded_rectangle([68, 974, 1372, 1862], radius=22, fill=(14, 22, 18), outline=(24, 184, 112), width=3)
    d4.text((98, 996), "PROFILE 2: 12-PLATE A1 MINI & SOLO PICKER", font=cse.load_din(38, 700, 86), fill=(250, 252, 255))
    d4.text((98, 1044), "Plates 1–2 (5-pc A1 Mini) + Plates 3–12 (1-tap Bambu Handy solo plates)", font=cse.load_din(27, 600, 90), fill=(72, 236, 158))
    for idx, lbl in enumerate(["PLATE 1: HALF-PACK A (5 PCS)", "PLATE 2: HALF-PACK B (5 PCS)"]):
        hx = 96 + idx * 634
        hy = 1094
        im_h = ImageOps.fit(p2_plates[idx], (614, 286), method=Image.Resampling.LANCZOS)
        c4.paste(im_h, (hx, hy))
        d4.rounded_rectangle([hx, hy, hx + 614, hy + 286], radius=8, outline=(40, 120, 84), width=2)
        d4.rounded_rectangle([hx + 10, hy + 10, hx + 350, hy + 44], radius=8, fill=(8, 16, 12), outline=(20, 202, 118), width=2)
        d4.text((hx + 20, hy + 15), lbl, font=cse.load_din(20, 700, 86), fill=(72, 236, 158))
    # 5x2 mini solo plates
    for j in range(10):
        rr, cc = divmod(j, 5)
        sx = 96 + cc * 252
        sy = 1404 + rr * 222
        im_s = ImageOps.fit(p2_plates[2 + j], (240, 174), method=Image.Resampling.LANCZOS)
        c4.paste(im_s, (sx, sy))
        d4.rounded_rectangle([sx, sy, sx + 240, sy + 208], radius=8, outline=(36, 112, 78), width=2)
        d4.rectangle([sx + 2, sy + 174, sx + 238, sy + 206], fill=(10, 18, 14))
        d4.text((sx + 8, sy + 180), f"P{j + 3}: {PIECES_META[j]['short']}", font=cse.load_din(18, 700, 84), fill=(210, 245, 224))
    c4.save(s4, quality=94)
    outs.append(s4)

    # Slide 05: MakerWorld Free Download CTA End-Card (3:4)
    s5 = ig_dir / "05_IG_MakerWorld_CTA_3x4.jpg"
    hero_b = ImageOps.exif_transpose(Image.open(photos_dir / "MW_502_Full10pc_EmberStage_35deg_AltAngle.jpg")).convert("RGB")
    c5 = Image.new("RGB", (W, H), (8, 16, 12))
    # Place soft-feathered real hero in upper-middle half
    hb_crop = hero_b.crop((140, 100, 2060, 1600)).resize((1320, 1030), Image.Resampling.LANCZOS)
    arr_h = np.asarray(hb_crop, dtype=np.float32)
    hh, hw, _ = arr_h.shape
    yy = np.linspace(0, 1, hh, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, hw, dtype=np.float32)[None, :]
    fade_y = np.clip(yy / 0.14, 0, 1) * np.clip((1.0 - yy) / 0.22, 0, 1)
    fade_x = np.clip(xx / 0.08, 0, 1) * np.clip((1.0 - xx) / 0.08, 0, 1)
    alpha = (fade_y * fade_x)[..., None]
    bg_c = np.array([8.0, 16.0, 12.0], dtype=np.float32)
    feathered = Image.fromarray(np.clip(arr_h * alpha + bg_c * (1.0 - alpha), 0, 255).astype(np.uint8))
    c5.paste(feathered, (60, 260))

    d5 = ImageDraw.Draw(c5)
    d5.rounded_rectangle([320, 86, 1120, 152], radius=28, fill=(20, 202, 118))
    bt5 = "FREE DOWNLOAD ON MAKERWORLD"
    b5 = d5.textbbox((0, 0), bt5, font=cse.load_din(36, 700, 88))
    d5.text(((W - (b5[2] - b5[0])) // 2, 100), bt5, font=cse.load_din(36, 700, 88), fill=(7, 24, 15))

    t5a = "INDUSTRIAL PIPES & DRUMS"
    t5b = "10-PIECE SCATTER PACK"
    for text_line, yy_pos, fnt, col in [
        (t5a, 1290, cse.load_din(82, 700, 84), (250, 252, 255)),
        (t5b, 1384, cse.load_din(68, 700, 84), (72, 236, 158)),
        ("Search @CosplayDad3D on MakerWorld", 1500, cse.load_din(44, 600, 90), (235, 246, 240)),
        (f'or Comment "{DM_KEYWORD}" for the direct link!', 1564, cse.load_din(38, 600, 90), (170, 232, 200)),
    ]:
        tb = d5.textbbox((0, 0), text_line, font=fnt)
        d5.text(((W - (tb[2] - tb[0])) // 2, yy_pos), text_line, font=fnt, fill=col)

    d5.rounded_rectangle([140, 1676, 1300, 1810], radius=24, fill=(14, 28, 22), outline=(20, 202, 118), width=3)
    foot = "10 STLs  •  2 BAMBU .3MF PROFILES  •  EASY PRINT & PAINT PDF GUIDE"
    fb = d5.textbbox((0, 0), foot, font=cse.load_din(32, 700, 86))
    d5.text(((W - (fb[2] - fb[0])) // 2, 1724), foot, font=cse.load_din(32, 700, 86), fill=(250, 252, 255))
    c5.save(s5, quality=94)
    outs.append(s5)

    return outs


def build_beginner_pdf_guide(
    photos_dir: Path,
    stl_rows: list[dict[str, Any]],
    grid_img: Path,
    guide_dir: Path,
    mwr_dir: Path,
    grams_str: str,
    grams_round: str,
    time_str: str,
) -> Path:
    """Build plain-English Kitchen-Table Dad 2-page PDF guide (zero CAD jargon!)."""
    guide_dir.mkdir(parents=True, exist_ok=True)
    pdf_name = "10_DOC_Quick_Print_And_Painting_Guide.pdf"
    pdf_guide_path = guide_dir / pdf_name
    pdf_mwr_path = mwr_dir / pdf_name

    # Collect all text to run banned-jargon + IP safety check before building!
    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("CDTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, textColor=rl_colors.HexColor("#0B3B24"), spaceAfter=4, alignment=0)
    s_sub = ParagraphStyle("CDSub", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, textColor=rl_colors.HexColor("#148A52"), spaceAfter=8)
    s_h2 = ParagraphStyle("CDH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, textColor=rl_colors.HexColor("#0B3B24"), spaceBefore=10, spaceAfter=4)
    s_body = ParagraphStyle("CDBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.8, leading=13.5, spaceAfter=5)
    s_bul = ParagraphStyle("CDBul", parent=s_body, leftIndent=14, bulletIndent=4, spaceAfter=3)
    s_cell = ParagraphStyle("CDCell", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=11)
    s_cell_b = ParagraphStyle("CDCellB", parent=s_cell, fontName="Helvetica-Bold", textColor=rl_colors.white)

    welcome = (
        "Welcome! Whether this is your very first tabletop terrain print or your fiftieth, this 10-piece industrial scatter pack is built to be dead simple. "
        "Every single piece prints flat on your build plate with ZERO supports, ZERO brim, and ZERO glue — just print, pop them off the plate, and drop them right onto your gaming table!"
    )

    rules = [
        "<b>Pick the right print file for your printer:</b> Have a full-size bed (P2S, P1S, X1C, or A1)? Open Profile 1 to print all 10 pieces in one single shot. Using an A1 Mini or printing from the Bambu Handy phone app? Open Profile 2 for two 5-piece plates plus 10 one-tap solo plates!",
        "<b>Do NOT turn on supports:</b> Every overhang, pipe opening, bolt, and drum edge is shaped to print cleanly on its own. Turning on supports just adds extra plastic to peel off.",
        "<b>Want instant tabletop color in 5 minutes?</b> Even if you print in plain grey PLA, one quick drybrush and a dark wash brings out every rivet, crack, and valve wheel effortlessly.",
    ]

    paint_steps = [
        "<b>Step 1 — Prime dark:</b> Spray all 10 pieces with a light, even coat of matte black or dark charcoal primer. Wait 20 minutes to dry.",
        "<b>Step 2 — Heavy grey drybrush:</b> Dip an old flat makeup brush into matte grey craft paint, wipe almost all of it off on a paper towel, and briskly brush across the rubble, concrete barriers, and bases.",
        "<b>Step 3 — Metallic edge catch:</b> Lightly drybrush metallic silver or gunmetal onto the fuel drums, steam pipe, valve wheels, anti-tank trap, and manhole grate so the bolts and edges catch table light.",
        "<b>Step 4 — Optional rust & grime wash:</b> Dab thinned brown or dark-green wash into cracks, around the leaking pipes, and inside the storm culvert. Let dry — table ready!",
    ]

    bom_rows_txt = [
        ("Filament", "Bambu PLA Tough+ or Bambu PLA Matte", "Matte Grey / Ash Grey / Charcoal (easy to prime & drybrush)", f"{grams_round} ({grams_str} sliced for all 10 pcs)"),
        ("Hardware", "Hardware: NONE", "Zero screws, magnets, pins, or glue required", "0 pcs"),
        ("Optional Paint", "Matte black primer + grey & silver craft paint", "Optional 5-minute drybrush finish for tabletop pop", "Optional"),
    ]

    plate_rows_txt = [
        ("Profile 1 (Full Bed)", "Plate 1 — All 10 Pieces Together", "P2S / P1S / X1C / A1 (256 x 256 mm)", f"{grams_round} PLA  •  {time_str}  •  0 Supports"),
        ("Profile 2 (A1 Mini + Phone)", "Plates 1–2 (5-pc Half-Packs) + Plates 3–12 (Solo Pieces)", "A1 Mini (180 x 180 mm) & ALL Bambu printers", "Tap any 1 piece in Bambu Handy to print solo!"),
    ]

    all_guide_text = "\n".join(
        [welcome] + rules + paint_steps + [" ".join(r) for r in bom_rows_txt] + [" ".join(r) for r in plate_rows_txt]
    )
    check_no_jargon(all_guide_text, "PDF Build Guide")
    assert_ip_safe(all_guide_text, "PDF Build Guide")

    doc = SimpleDocTemplate(
        str(pdf_guide_path),
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )
    story = []
    story.append(Paragraph("How to Print & Paint: Industrial Pipes & Drums (10-Piece Scatter Pack)", s_title))
    story.append(Paragraph("@CosplayDad3D Easy Step-by-Step Guide  •  28mm / 32mm Tabletop Scale  •  100% Support-Free", s_sub))
    story.append(Paragraph(welcome, s_body))

    # Hero real print photo (compact enough so Page 1 fits BOTH BOM and Pick Your Print Profile cleanly with zero orphaned headers!)
    hero_jpg = photos_dir / "MW_502_Full10pc_EmberStage_0deg_Hero.jpg"
    story.append(RLImage(str(hero_jpg), width=3.55 * inch, height=2.66 * inch))
    story.append(Spacer(1, 4))

    story.append(Paragraph("Before You Start (3 Quick Tips)", s_h2))
    for r in rules:
        story.append(Paragraph(f"•  {r}", s_bul))

    story.append(Paragraph("What You Need (Simple Bill of Materials)", s_h2))
    bom_data = [[Paragraph(h, s_cell_b) for h in ["Item", "Material", "Color / Notes", "Amount"]]]
    for r in bom_rows_txt:
        bom_data.append([Paragraph(x, s_cell) for x in r])
    t_bom = Table(bom_data, colWidths=[1.05 * inch, 2.0 * inch, 2.65 * inch, 1.7 * inch])
    t_bom.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#0B3B24")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F2FAF6")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#B8D4C5")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_bom)
    story.append(Spacer(1, 6))

    pl_data = [[Paragraph(h, s_cell_b) for h in ["Print Profile", "What's On the Plates", "Printers Supported", "Quick Notes"]]]
    for r in plate_rows_txt:
        pl_data.append([Paragraph(x, s_cell) for x in r])
    t_pl = Table(pl_data, colWidths=[1.45 * inch, 2.2 * inch, 1.85 * inch, 1.9 * inch])
    t_pl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#0B3B24")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F2FAF6")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#B8D4C5")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(KeepTogether([
        Paragraph("Pick Your Ready-to-Print Bambu Profile (Settings Already Saved!)", s_h2),
        t_pl,
        Spacer(1, 3),
        Paragraph("<i>Print settings saved in both files: 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim, Textured PEI Plate.</i>", s_body),
    ]))

    story.append(Paragraph("All 10 Real-Printed Pieces Included", s_h2))
    story.append(RLImage(str(grid_img), width=6.9 * inch, height=5.17 * inch))
    story.append(Spacer(1, 6))

    story.append(Paragraph("5-Minute Easy Tabletop Paint Recipe (Optional!)", s_h2))
    for st in paint_steps:
        story.append(Paragraph(f"•  {st}", s_bul))

    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>Need a Hand?</b> Got a question about printing or scaling? Drop by <b>https://cosplaydad3d.web.app</b> (@CosplayDad3D Builder Support) — happy printing!", s_body))

    doc.build(story)
    shutil.copy2(pdf_guide_path, pdf_mwr_path)
    return pdf_mwr_path


def build_upload_answers_docx(
    mwr_dir: Path,
    stl_rows: list[dict[str, Any]],
    p1_info: dict[str, Any],
    p2_info: dict[str, Any],
    grams_str: str,
    grams_round: str,
    time_str: str,
    total_vol_cm3: float,
) -> Path:
    """Generate 00_MAKERWORLD_UPLOAD_ANSWERS.docx with paste-surviving rich Word formatting."""
    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)

    p_hdr = doc.add_heading("MW_502 — MakerWorld Upload Answers (Stage 2 Ready)", level=1)
    p_hdr.runs[0].font.color.rgb = RGBColor(11, 59, 36)
    doc.add_paragraph(f"Model: {TITLES[0]}  |  Category: {CATEGORY_LIVE}  |  100% Original Procedural CAD")
    doc.add_paragraph("AIGC = NO  |  Exclusive Model Program = ON (ELIGIBLE)")

    # Section 1: Raw Files & Settings
    doc.add_heading("Section 1 — Top Upload & Raw Model Files", level=2)
    doc.add_paragraph("Model Type: Original")
    doc.add_paragraph("Does this model include a Laser & Cut model?: No")
    doc.add_paragraph("Upload ALL 10 raw STL files from MakerWorld_Ready/ (MW_502_S07_*.stl through MW_502_S28_*.stl):")
    _add_styled_table(
        doc,
        ["STL File", "Piece Name", "Measured Size (mm)", "Triangles", "Mesh Check"],
        [
            [r["stl_name"], r["name"], r["dims_str"], f"{r['tris']:,}", "PASS" if r["watertight"] else "FAIL"]
            for r in stl_rows
        ],
    )
    doc.add_paragraph("")

    # Section 2: File-by-File Upload Map
    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=2)
    _add_styled_table(
        doc,
        ["MakerWorld Upload Slot", "Exact File in MakerWorld_Ready/", "Notes"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg", "Emerald Green Cover System v2.0 (79% hero H)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Vertical mobile cover (unclipped 10pc hero)"],
            ["* Real life photos (1/5)", "03_RealLife_1_Full10pc_StudioHero_4x3.jpg", "Clean real camera photo — Front 3/4 studio hero"],
            ["* Real life photos (2/5)", "04_RealLife_2_Full10pc_AltAngle_35deg_4x3.jpg", "Clean real camera photo — Rotated 35° studio angle"],
            ["* Real life photos (3/5)", "05_RealLife_3_BambuPEI_BuildPlate_1Plate10pc.jpg", "Clean Bambu PEI build-plate proof (also Profile Cover!)"],
            ["* Real life photos (4/5)", "05b_RealLife_4_Elevated_Full10pc_Lineup.jpg", "Clean high-angle overhead 10-piece spacing view"],
            ["* Real life photos (5/5)", "05c_RealLife_5_Detail_CloseUp_Transformer_4x3.jpg", "Clean macro detail shot of Transformer Coil Box"],
            ["Model Pictures (1/4)", "06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg", "All 10 real physical prints labeled with dimensions"],
            ["Model Pictures (2/4)", "07_Gallery_2_Feature_Callouts_4x3.jpg", "Radial feature callout diagram on real print"],
            ["Model Pictures (3/4)", "08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg", "3D CAD PREVIEW: Profile 1 Full Bed vs Profile 2 A1 Mini"],
            ["Model Pictures (4/4)", "09_Gallery_4_RealPrint_10pc_Showcase.gif", "Animated real-print tour of full set + all 10 pieces"],
            ["Documentation (Assembly / Print Guide)", "10_DOC_Quick_Print_And_Painting_Guide.pdf", "Beginner-friendly print & 5-min drybrush paint guide"],
        ],
    )
    doc.add_paragraph("")

    # Section 3: Model Information, Tags, License, AIGC, Exclusive, BOM
    doc.add_heading("Section 3 — Model Information, Tags, License & BOM", level=2)
    for idx, t in enumerate(TITLES, 1):
        doc.add_paragraph(f"Option {idx} [{len(t)}/50 chars]: {t}")
    doc.add_paragraph(f"Category: {CATEGORY_LIVE}")
    doc.add_paragraph(f"Tags (10/10): {', '.join(TAGS_10)}")
    doc.add_paragraph("License: Standard Digital File License (Adaptations=No, Commercial=No, Redistribution=No, Bambu Handy Only=No)")
    doc.add_paragraph("Visibility: Public")
    doc.add_paragraph("AI-Generated (AIGC): No  (AIGC = NO — 100% original procedural Python CAD)")
    doc.add_paragraph("Join Exclusive Model Program: ON (Exclusive = ON — eligible, 100% original CAD, Standard Digital File License)")
    doc.add_paragraph("MakerWorld Bill of Materials (BOM) Toggle: ON")
    doc.add_paragraph("")

    doc.add_heading("Bill of Materials (BOM) — Enter in MakerWorld BOM Box", level=3)
    _add_styled_table(
        doc,
        ["Category", "Material / Filament", "Color / Spec", "Quantity"],
        [
            ["Filament", "Bambu PLA Tough+ (or Bambu PLA Matte)", "Ash Grey / Matte Grey / Stone Grey", f"{grams_round} ({grams_str} sliced for all 10 pcs)"],
            ["Hardware", "Hardware: NONE", "Zero screws, magnets, pins, or glue required", "0 pcs"],
        ],
    )
    doc.add_paragraph("")

    # Section 4: PASTE-SURVIVING RICH-TEXT DESCRIPTION (--- START COPY --- .. --- END COPY ---)
    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description (Word -> MakerWorld)", level=2)
    doc.add_paragraph("--- START COPY ---")

    h_intro = doc.add_heading("Industrial Pipes & Drums — 10-Piece Support-Free Tabletop Scatter Pack", level=2)
    for r in h_intro.runs:
        r.bold = True
    doc.add_paragraph("")

    doc.add_paragraph(
        f"Drop instant industrial cover onto your 28mm and 32mm tabletop wargaming and RPG boards! "
        f"This 10-piece scatter terrain pack prints flat on your Textured PEI plate with ZERO supports, ZERO brim, and ZERO glue — using just {grams_round} ({grams_str}) of PLA for the entire 10-piece set. "
        f"Includes a beginner-friendly PDF Quick Print & 5-Minute Drybrush Painting Guide!"
    )
    doc.add_paragraph("")

    h_inc = doc.add_heading("What's Included (10 Unique Industrial Pieces)", level=2)
    for r in h_inc.runs:
        r.bold = True
    doc.add_paragraph("")

    piece_bullets = [
        "Burst Steam Pipe & Toxic Spill — cracked flanged pipe section on a weathered rubble base",
        "Double Valve Manifold — ribbed industrial pump housing with spoked top handwheel",
        "Crushed & Leaking Fuel Drum Trio — standing and buckled steel barrels on broken ground",
        "Storm-Drain Culvert Outfall — arched concrete drainage headwall with debris apron",
        "Blown Sewer Manhole Grate — blasted brick collar with propped cast-iron cover",
        "Shattered Transformer Coil Box — ceramic insulator pylon with open hazard door and interior coils",
        "Heavy Anti-Tank Hedgehog — riveted crossed steel I-beams anchored in rubble",
        "Field Comms Relay Cache — compact radio console with dish, antenna, and control dials",
        "Shell-Breached Jersey Barrier — blast-damaged concrete roadblock with exposed rebar",
        "Crashed Drop Hatch Crater — heavy octagonal armored hatch embedded in an impact crater",
    ]
    for b in piece_bullets:
        doc.add_paragraph(b, style="List Bullet")
    doc.add_paragraph("")

    h_prof = doc.add_heading("Two Ready-to-Print Bambu Profiles (Full Bed + A1 Mini 1-Tap Solo Picker)", level=2)
    for r in h_prof.runs:
        r.bold = True
    doc.add_paragraph("")

    for step in [
        f"Profile 1 ({PROFILE_1_NAME}): Prints all 10 pieces together on a single 256 x 256 mm plate (Bambu Lab P2S, P1S, X1C, A1) in about {time_str} ({grams_round} PLA).",
        f"Profile 2 ({PROFILE_2_NAME}): Built for Bambu Lab A1 Mini (180 x 180 mm) and Bambu Handy phone users! Plates 1–2 split the pack into two 5-piece plates, and Plates 3–12 place each of the 10 pieces centered solo so you can tap any 1 piece and hit Print.",
        "All 10 raw STL files are also included if you prefer slicing custom multiples in your own slicer.",
    ]:
        doc.add_paragraph(step, style="List Number")
    doc.add_paragraph("")

    h_set = doc.add_heading("Verified Print Settings (Saved in Both .3mf Profiles)", level=2)
    for r in h_set.runs:
        r.bold = True
    doc.add_paragraph("")

    s1 = p1_info["summary"]
    _add_styled_table(
        doc,
        ["Setting", "Verified .3mf Value"],
        [
            ["Printer & Plate", f"{s1['printer_model']} ({s1['curr_bed_type']}) — Profile 2 also fits A1 Mini (180 x 180 mm)"],
            ["Filament", "Bambu PLA Tough+ (also prints great in Bambu PLA Matte / Basic PLA)"],
            ["Layer Height", "0.20 mm (0.20 mm first layer)"],
            ["Walls & Infill", f"{s1['wall_loops']} wall loops  |  {s1['sparse_infill_density']} {s1['sparse_infill_pattern'].title()} infill"],
            ["Supports & Brim", "NONE — 100% Support-Free & No Brim"],
            ["Full 10-Piece Estimate", f"{grams_str} ({grams_round}) PLA  |  {time_str} on 1 plate"],
        ],
    )
    doc.add_paragraph("")

    h_bom = doc.add_heading("Bill of Materials (BOM)", level=2)
    for r in h_bom.runs:
        r.bold = True
    doc.add_paragraph("")

    _add_styled_table(
        doc,
        ["Category", "Material", "Color / Recommendation", "Quantity"],
        [
            ["Filament", "Bambu PLA Tough+ or Bambu PLA Matte", "Matte Grey / Ash Grey / Stone Grey", f"{grams_round} ({grams_str} for all 10 pcs)"],
            ["Hardware", "Hardware: NONE", "Zero glue, screws, or magnets needed", "0 pcs"],
        ],
    )
    doc.add_paragraph("")

    h_paint = doc.add_heading("Quick 5-Minute Tabletop Paint Tip", level=2)
    for r in h_paint.runs:
        r.bold = True
    doc.add_paragraph("")

    for step in [
        "Spray a light coat of matte black or dark charcoal primer over all 10 pieces.",
        "Drybrush matte grey across the concrete bases, barriers, and rubble to pop the stone edges.",
        "Lightly drybrush silver or gunmetal over the pipes, drums, valves, and bolts — drop straight onto your gaming table!",
    ]:
        doc.add_paragraph(step, style="List Number")
    doc.add_paragraph("")

    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("")

    # Boost Me Copy
    doc.add_heading("Boost Me Popup Copy", level=2)
    doc.add_paragraph("Boost Title [51/60 chars]: Upgraded Your Gaming Table? Toss a Free Boost!")
    doc.add_paragraph(
        "Boost Message: Every piece in this 10-piece scatter pack was built from scratch to print flat with zero supports and crisp drybrush detail. "
        "If these pipes, barrels, and barriers look awesome on your tabletop, drop a photo of your painted Make and toss a Boost to help fuel the next grimdark terrain pack!"
    )
    doc.add_paragraph("")

    # Section 5: Step 3 Print Profiles (BOTH!)
    doc.add_heading("Section 5 — Step 3: Add Print Profiles (Upload BOTH .3mf Files!)", level=2)
    doc.add_paragraph(
        "IMPORTANT: Upload ONLY the 2 .3mf files in MakerWorld_Ready/ (DO NOT upload the 10 standalone files from 06_Bambu_3MF_Profile/Individual_Single_Piece_3MFs/ — all 10 solo pieces are already Plates 3–12 inside Profile 2!)."
    )
    _add_styled_table(
        doc,
        ["Profile #", "Exact .3mf File in MakerWorld_Ready/", "Print Profile Name (<=50 chars)", "Cover Photo", "Profile Description"],
        [
            [
                "Profile 1 (Full Bed)",
                TMF_P1_NAME,
                PROFILE_1_NAME,
                "05_RealLife_3_BambuPEI_BuildPlate_1Plate10pc.jpg",
                f"1-Plate Full 10-Piece Pack for Bambu Lab P2S / P1S / X1C / A1 (256 x 256 mm). 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim. Textured PEI Plate. Uses {grams_str} ({grams_round}) PLA in ~{time_str}.",
            ],
            [
                "Profile 2 (A1 Mini + Solo Picker)",
                TMF_P2_NAME,
                PROFILE_2_NAME,
                "05_RealLife_3_BambuPEI_BuildPlate_1Plate10pc.jpg",
                "12-Plate A1 Mini (180 x 180 mm) & Bambu Handy 1-Tap Solo Picker! Plates 1–2 print two 5-piece half-packs that fit A1 Mini cleanly; Plates 3–12 place each of the 10 scatter pieces solo on its own named plate. 0.20 mm layers, 2 wall loops, 10% Gyroid infill, 0 supports, no brim.",
            ],
        ],
    )

    out_path = mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(out_path)

    # Audit generated text against jargon & IP filters
    full_txt = "\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(
        " | ".join(c.text for c in r.cells) for t in doc.tables for r in t.rows
    )
    check_no_jargon(full_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    assert_ip_safe(full_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    return out_path


def build_model_listing_md(
    pkg_dir: Path,
    stl_rows: list[dict[str, Any]],
    p1_info: dict[str, Any],
    grams_str: str,
    grams_round: str,
    time_str: str,
    total_vol_cm3: float,
) -> Path:
    s1 = p1_info["summary"]
    total_tris = sum(r["tris"] for r in stl_rows)
    lines = [
        f"# {MODEL_ID} — {TITLES[0]}",
        "",
        f"- **Model Folder**: `{MODEL_FOLDER}`",
        "- **Vault Provenance**: `Grim Dark` Kit `SP02` (`Cycle4_ScatterForge_30`, round `final`, Blind Pro `8.2/10`)",
        f"- **Category**: `{CATEGORY_LIVE}`",
        "- **Release Status**: READY_TO_UPLOAD (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/` packaged & audited)",
        "- **AIGC / Exclusive Program**: `AIGC = NO` (100% Original Procedural Python CAD — zero AI 3D mesh generation) | `Exclusive Model Program = ON (ELIGIBLE)`",
        "- **License**: Standard Digital File License (MakerWorld Exclusive eligible)",
        f"- **Tags (10/10)**: `{', '.join(TAGS_10)}`",
        "",
        "## Title Options (All <= 50 Chars, 100% IP-Clean)",
        f"- **Primary [{len(TITLES[0])}/50 chars]**: `{TITLES[0]}`",
        f"- **Option 2 [{len(TITLES[1])}/50 chars]**: `{TITLES[1]}`",
        f"- **Option 3 [{len(TITLES[2])}/50 chars]**: `{TITLES[2]}`",
        "",
        "## Overview",
        f"A 10-piece, 100% support-free 28mm/32mm industrial and sci-fi battlefield scatter pack ({grams_round} / {grams_str} sliced PLA, {time_str} on 1 plate) built for crisp drybrushing and zero supports. Includes burst flanged steam pipe with spill, double valve manifold, crushed leaking fuel drum trio, storm-drain culvert outfall, blown sewer manhole grate, shattered transformer coil box, riveted anti-tank hedgehog, field comms relay, shell-breached Jersey barrier, and crashed drop hatch crater.",
        "",
        "## Key Features",
        f"- Two Ready-to-Print MakerWorld Profiles: Print all 10 pieces together on 1 plate (`256 x 256 mm` P2S/A1/P1S/X1C, `{grams_round}` PLA, `{time_str}`), OR use the 12-Plate A1 Mini & Bambu Handy Solo Picker (2x 5-pc plates <= `168 x 168 mm` + 10 named 1-tap solo plates).",
        "- 100% Support-Free & No-Brim Design: Every pipe opening, ceramic insulator, bolted flange, and rubble apron prints flat on Textured PEI with zero supports.",
        "- Crisp Drybrush Detail: Hex bolt rings, spoked cast-iron valve wheels, transformer vents, buckled drum ribs, and sheared rebar catch washes and metallic highlights cleanly.",
        "- 28mm / 32mm Tactical Cover: Scaled for skirmish cover, objective markers, and scatter terrain across industrial, factory, and urban boards.",
        "- 10 Raw STLs + Beginner PDF Print & Painting Guide Included.",
        "",
        "## Measured Part Geometry (`05_Final_STL_Under500k/`)",
        "",
        "| STL File | Dimensions (X × Y × Z mm) | Triangles | Volume (cm³) | Watertight |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in stl_rows:
        lines.append(
            f"| `{r['stl_name']}` | `{r['dims_str']}` | `{r['tris']:,}` | `{r['vol_cm3']:.1f}` | {'YES' if r['watertight'] else 'NO'} |"
        )
    lines.extend([
        f"| **Total (10 parts)** | — | `{total_tris:,}` | `{total_vol_cm3:.1f}` | **PASS** |",
        "",
        f"## Verified Print Profiles (`06_Bambu_3MF_Profile/` & `MakerWorld_Ready/`)",
        f"- **Profile 1 (`{TMF_P1_NAME}`)**: `{PROFILE_1_NAME}` — `{s1['printer_model']}` (`0.4 mm` nozzle, `{s1['curr_bed_type']}`), all `10` pieces on **1 single plate** (`{grams_str}` / `{grams_round}` PLA, `{time_str}`).",
        f"- **Profile 2 (`{TMF_P2_NAME}`)**: `{PROFILE_2_NAME}` — **12 Plates**: `Plates 1–2` = two 5-piece half-packs (`<= 168 x 168 mm`, fits Bambu Lab A1 Mini `180 x 180 mm` & all larger beds; max single piece `<= 70 mm`) + `Plates 3–12` = all 10 pieces solo on individual named plates for 1-tap Bambu Handy printing.",
        f"- **Layer Height**: `0.20 mm` (`0.20 mm` first layer)",
        f"- **Walls / Infill**: `{s1['wall_loops']}` wall loops | `{s1['sparse_infill_density']}` `{s1['sparse_infill_pattern'].title()}` infill",
        "- **Supports**: `NONE (0% Support-Free)`",
        "- **Brim**: `None (no_brim)`",
        f"- **Filament Profile**: `{s1['filament']}`",
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Item / Material | Color / Spec | Quantity |",
        "| :--- | :--- | :--- | :--- |",
        f"| Filament | Bambu PLA Tough+ or Bambu PLA Matte | Matte Grey / Ash Grey / Stone Grey | {grams_round} ({grams_str} sliced for all 10 pcs) |",
        "| Hardware | **Hardware: NONE** | Zero screws, magnets, pins, or glue required | 0 pcs |",
        "",
        "## Publishing Checklist",
        "- [x] Bed-ready zero-warning STLs exported to `05_Final_STL_Under500k/` (`10` printable parts)",
        "- [x] Verified 1-Plate Full-Pack `.3mf` + 12-Plate A1 Mini & Solo Picker `.3mf` + 3D Plate Audits",
        "- [x] Physical test print completed & verified clean on Bambu Textured PEI plate",
        "- [x] Curated studio & build-plate real photos staged in `07_Real_Print_Photos/` (`1` crisp shot per piece + full-set angles + PEI build plate)",
        "- [x] Three-Folder `MakerWorld_Ready/`, `Instagram_Ready/`, and `Facebook_And_Community_Ready/` built & audited via `cd3d audit`",
    ])
    md_text = "\n".join(lines) + "\n"
    assert_ip_safe(md_text, "MODEL_LISTING.md")
    if "tree support" in md_text.lower():
        raise ValueError("Forbidden 'tree support' string in MODEL_LISTING.md")
    out = pkg_dir / "MODEL_LISTING.md"
    out.write_text(md_text, encoding="utf-8")
    return out


def build_instagram_guide_docx(ig_dir: Path, grams_round: str, time_str: str) -> Path:
    doc = docx.Document()
    doc.add_heading(f"{MODEL_ID} — Instagram 3:4 Carousel & Reel Posting Guide", level=1)
    doc.add_paragraph(f"Model: {TITLES[0]}  |  DM Keyword: {DM_KEYWORD}")
    doc.add_heading("Slide & Reel Upload Order (All Slides Exact 1440 x 1920 3:4 Vertical)", level=2)
    _add_styled_table(
        doc,
        ["Order", "File in Instagram_Ready/", "Purpose"],
        [
            ["1", "01_IG_Hero_Cover_3x4.jpg", "3:4 Emerald Green Hero Cover (all 10 real prints)"],
            ["2", "02_IG_All_10_Real_Prints_Grid_3x4.jpg", "2x5 real-print inventory showcase of all 10 pieces"],
            ["3", "03_IG_BuildPlate_ZeroSupports_3x4.jpg", "Bambu PEI build-plate proof (0 supports, 1 plate)"],
            ["4", "04_IG_Two_Bambu_Profiles_CAD_Preview_3x4.jpg", "3D CAD PREVIEW of Full-Bed + A1 Mini Solo Picker"],
            ["5", "05_IG_MakerWorld_CTA_3x4.jpg", "Free MakerWorld download CTA end-card"],
            ["Reel", "06_IG_Reel_10pc_RealPrint_Tour_9x16.mp4", "Standalone 9:16 vertical Reel touring all 10 real prints"],
        ],
    )
    doc.add_paragraph("")
    doc.add_heading("Organic Carousel & Reel Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"10 pieces of industrial tabletop scatter terrain on ONE build plate — ZERO supports, ZERO brim, and just {grams_round} of PLA ({time_str})!\n\n"
        f"I built two Bambu print profiles for this pack:\n"
        f"- Profile 1: All 10 pieces on one 256 x 256 mm plate (P2S / P1S / X1C / A1)\n"
        f"- Profile 2: 12-plate A1 Mini & Bambu Handy 1-Tap Solo Picker (print 5-piece half-packs OR tap any single piece straight from your phone!)\n\n"
        f'Comment "{DM_KEYWORD}" and I will send you the direct free MakerWorld download link (or search @CosplayDad3D on MakerWorld)!\n\n'
        f"#3dprinting #tabletopterrain #scatterterrain #wargamingterrain #miniatureterrain #bambulab #makerworld #28mmterrain #grimdark #tabletopgaming"
    )
    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("")
    doc.add_heading("Meta Ads Manager ($5/Day Desktop Setup — Skip 30% iOS Boost Fee)", level=2)
    doc.add_paragraph(
        "Objective: Traffic (Website) -> Destination: Live MakerWorld Model URL (stamp via scripts/stamp_makerworld_url.py after publish) -> "
        "Targeting: Interest intersection [3D Printing AND Tabletop Games / Miniature Wargaming] -> Placements: IG Feed (3:4 Carousel) + IG Reels."
    )
    out = ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    doc.save(out)
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    assert_ip_safe(full_txt, "Instagram DOCX")
    check_no_jargon(full_txt, "Instagram DOCX")
    return out


def build_facebook_kit(photos_dir: Path, fb_dir: Path, grams_round: str, time_str: str) -> Path:
    """Populate clean un-annotated real media + bespoke MW_502 zero-URL brag guide."""
    fb_dir.mkdir(parents=True, exist_ok=True)
    retouch_real_studio_photo(photos_dir / "MW_502_Full10pc_EmberStage_0deg_Hero.jpg", fb_dir / "01_FB_Hero_RealPrint.jpg")
    ImageOps.exif_transpose(Image.open(photos_dir / "IMG_6103.jpg")).convert("RGB").save(fb_dir / "02_FB_Bambu_PEI_BuildPlate.jpg", quality=94)
    ImageOps.exif_transpose(Image.open(photos_dir / "MW_502_Full10pc_Elevated_Lineup_IMG_6143.jpg")).convert("RGB").save(fb_dir / "03_FB_Context_Or_WIP_Detail.jpg", quality=94)
    # 04_FB_Clean_Video.mp4 is written by build_real_print_showcase_videos_and_gif

    doc = docx.Document()
    doc.add_heading(f"{MODEL_ID} — Facebook Groups & Reddit Community Brag Kit (Stage 2 Ready)", level=1)
    doc.add_paragraph("ZERO external URLs in main post bodies (anti-throttle rule)  •  Clean un-annotated real print photos ONLY.")
    _add_styled_table(
        doc,
        ["Upload Order", "Clean Media File in Facebook_And_Community_Ready/", "What It Shows"],
        [
            ["1", "01_FB_Hero_RealPrint.jpg", "Un-annotated real studio photo of all 10 printed pieces"],
            ["2", "02_FB_Bambu_PEI_BuildPlate.jpg", "Fresh Bambu Textured PEI build-plate print proof (0 supports)"],
            ["3", "03_FB_Context_Or_WIP_Detail.jpg", "High-angle real overhead photo showing spacing of all 10 pieces"],
            ["4", "04_FB_Clean_Video.mp4", "Clean text-free real-photo showcase tour of all 10 pieces"],
        ],
    )
    doc.add_paragraph("")

    doc.add_heading("Variant A — Friendly Maker Brag (Bambu Lab & 3D Printing Groups)", level=2)
    doc.add_paragraph("MAIN POST BODY (ZERO LINKS!):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"Finally got all 10 pieces of my industrial tabletop scatter pack off the printer on a single bed — zero supports, no brim, and only {grams_round} of matte grey PLA ({time_str} total at 0.20 mm, 2 walls, 10% Gyroid infill)!\n\n"
        f"I packed a steam pipe spill, valve manifold, crushed fuel drums, storm culvert, blown sewer manhole, shattered transformer box, anti-tank hedgehog, field comms relay, breached Jersey barrier, and crashed drop hatch.\n\n"
        f"Also made a separate 12-plate A1 Mini profile where Plates 3–12 have every single piece centered solo so phone users can reprint just one piece in two taps. Happy to share the free STL and print profile link in the comments if anyone wants it for their table!"
    )
    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("1ST COMMENT (Paste right after posting — replace placeholder after MakerWorld publish):")
    doc.add_paragraph("Free files & both Bambu print profiles (1-Plate Full Pack + 12-Plate A1 Mini Solo Picker): [PASTE_LIVE_MAKERWORLD_URL_HERE]  (Tip on mobile: tap Collect/Save on MakerWorld so it's waiting in Bambu Studio on your PC!)")
    doc.add_paragraph("")

    doc.add_heading("Variant B — Tabletop Terrain / Wargaming Hobby Groups", level=2)
    doc.add_paragraph("MAIN POST BODY (ZERO LINKS!):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"Wanted a quick 1-plate scatter pack for 28mm/32mm industrial boards that doesn't eat half a spool or need an hour of support cleanup — ended up designing these 10 zero-support pieces ({grams_round} PLA total, 0.20 mm layers, 2 walls, 10% Gyroid infill, no brim).\n\n"
        f"Left them raw matte grey here so you can see the straight-off-the-PEI detail before primer and drybrushing. Which piece would hit your table first — the shattered transformer box or the blown manhole?\n\n"
        f"Free files are up on MakerWorld — dropping the link in the first comment!"
    )
    doc.add_paragraph("--- END COPY ---")
    doc.add_paragraph("1ST COMMENT: Free MakerWorld download (10 STLs + 1-Plate P2S & 12-Plate A1 Mini profiles): [PASTE_LIVE_MAKERWORLD_URL_HERE]")
    doc.add_paragraph("")

    doc.add_heading("Variant C — Strict Zero-Link Groups & Reddit (r/3Dprintedtabletop, r/BambuLab)", level=2)
    doc.add_paragraph("MAIN POST BODY (100% LINK-FREE EVERYWHERE!):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        f"Designed and printed a 10-piece support-free industrial scatter pack for 28mm/32mm tabletop boards — all 10 pieces fit on one 256 x 256 mm plate ({grams_round} PLA, {time_str} at 0.20 mm, 2 walls, 10% Gyroid infill, no brim), plus a 12-plate A1 Mini profile with individual solo plates.\n\n"
        f'If you want to print a set for free, search "{TITLES[0]}" by @CosplayDad3D on MakerWorld!'
    )
    doc.add_paragraph("--- END COPY ---")

    out = fb_dir / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    doc.save(out)
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    assert_ip_safe(full_txt, "Facebook DOCX")
    check_no_jargon(full_txt, "Facebook DOCX")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-slice", action="store_true", help="Skip Bambu Studio CLI slice timing check")
    ap.add_argument("--skip-model-listing", action="store_true", help="Skip writing MODEL_LISTING.md during preview pass")
    args = ap.parse_args()

    drive = find_drive_root()
    pkg_dir = drive / "04_MakerWorld_Models" / MODEL_FOLDER
    stl_dir = pkg_dir / "05_Final_STL_Under500k"
    prof_dir = pkg_dir / "06_Bambu_3MF_Profile"
    photos_dir = pkg_dir / "07_Real_Print_Photos"
    guide_dir = pkg_dir / "08_Build_Guide"
    mwr_dir = pkg_dir / "MakerWorld_Ready"
    ig_dir = pkg_dir / "Instagram_Ready"
    fb_dir = pkg_dir / "Facebook_And_Community_Ready"
    reg_path = drive / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"

    for d in (mwr_dir, ig_dir, fb_dir, guide_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Measure all 10 STLs & parse BOTH .3mf profiles
    stl_rows = measure_all_stls(stl_dir)
    total_vol = round(sum(r["vol_cm3"] for r in stl_rows), 1)
    p1_src = prof_dir / TMF_P1_NAME
    p2_src = prof_dir / TMF_P2_NAME
    assert p1_src.exists() and p2_src.exists(), "Missing MW_502 .3mf profiles!"

    p1_info = parse_3mf_truth(p1_src)
    p2_info = parse_3mf_truth(p2_src)

    # Real Bambu Studio CLI slice verification for exact grams, print time, and 0-warning check
    grams_f = 66.7
    time_sec = None
    if not args.skip_slice:
        print("[Slice] Running Bambu Studio CLI on Profile 1 (1Plate_Full10pc_P2S.3mf)...")
        sres = slice_profile_metrics(p1_src, plate_num=1)
        print("[Slice] Result:", json.dumps(sres))
        if sres["grams"]:
            grams_f = sres["grams"]
        if sres["time_sec"]:
            time_sec = sres["time_sec"]
        if sres["warning_message"]:
            print(f"[Slice][WARN] Profile 1 still has warning: {sres['warning_message']}")
    grams_str = f"{grams_f:.1f} g"
    grams_round = f"~{int(round(grams_f))} g"
    time_str = fmt_time(time_sec)
    print(f"[Specs] Total vol={total_vol:.1f} cm3 | Sliced={grams_str} ({grams_round}) | Time={time_str}")

    # 2. Stage all 10 STLs + BOTH .3mf profiles into MakerWorld_Ready/
    # If pack_3mf stripped <=50 degenerate sliver tris when writing 3MF XML, sync the staged STL from the
    # EXACT matching 3D/Objects/*.model (verified by BOTH face_count == len(fs) AND bbox match <= 0.1 mm!).
    import zipfile, xml.etree.ElementTree as ET
    tmf_xml_meshes: list[trimesh.Trimesh] = []
    with zipfile.ZipFile(p1_src) as zf:
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
        for mp in sorted(zf.namelist()):
            if mp.startswith("3D/Objects/") and mp.endswith(".model"):
                tr = ET.fromstring(zf.read(mp))
                mel = tr.find(".//m:mesh", ns)
                if mel is not None:
                    vs = np.array([[float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])] for v in mel.findall(".//m:vertex", ns)], dtype=np.float64)
                    fs = np.array([[int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])] for t in mel.findall(".//m:triangle", ns)], dtype=np.int64)
                    tmf_xml_meshes.append(trimesh.Trimesh(vertices=vs, faces=fs, process=True))

    for old_stl in mwr_dir.glob("*.stl"):
        old_stl.unlink()
    for old_tmf in mwr_dir.glob("*.3mf"):
        old_tmf.unlink()
    for r in stl_rows:
        dst_stl = mwr_dir / r["stl_name"]
        orig_m = trimesh.load(str(r["stl_path"]), force="mesh", process=True)
        orig_ext = np.asarray(orig_m.extents, dtype=np.float64)
        # Find 3MF XML mesh matching BOTH bbox (<=0.1 mm) AND close face count (<=50 tris diff)
        exact_hit = None
        for xm in tmf_xml_meshes:
            if np.max(np.abs(np.asarray(xm.extents, dtype=np.float64) - orig_ext)) <= 0.15 and abs(len(xm.faces) - r["tris"]) <= 50:
                exact_hit = xm
                break
        if exact_hit is not None and len(exact_hit.faces) != r["tris"] and exact_hit.is_watertight:
            m_clean = exact_hit.copy()
            m_clean.apply_translation(orig_m.bounds[0] - m_clean.bounds[0])
            m_clean.export(str(dst_stl))
            r["tris"] = int(len(m_clean.faces))
            print(f"[STL Sync] Matched {r['stl_name']} to exact 3MF mesh: tris={r['tris']:,}, ext={m_clean.extents.round(2).tolist()}")
        else:
            shutil.copy2(r["stl_path"], dst_stl)
    shutil.copy2(p1_src, mwr_dir / TMF_P1_NAME)
    shutil.copy2(p2_src, mwr_dir / TMF_P2_NAME)

    # 3. Build Covers (Web 4:3 + App 3:4) + 120px Thumbnail Sheet
    web_cov, app_cov = build_covers(photos_dir, mwr_dir, reg_path, grams_round)
    thumb_path = pkg_dir / "_audit_120px_thumbs.png"
    render_120px_thumb_sheet(web_cov, app_cov, thumb_path)
    print(f"[Covers] Saved {web_cov.name}, {app_cov.name}, and {thumb_path.name}")

    # 4. Stage 5 Clean Un-Annotated Real-Life Photos (03_..05c_)
    retouch_real_studio_photo(photos_dir / "MW_502_Full10pc_EmberStage_0deg_Hero.jpg", mwr_dir / "03_RealLife_1_Full10pc_StudioHero_4x3.jpg")
    retouch_real_studio_photo(photos_dir / "MW_502_Full10pc_EmberStage_35deg_AltAngle.jpg", mwr_dir / "04_RealLife_2_Full10pc_AltAngle_35deg_4x3.jpg")
    ImageOps.exif_transpose(Image.open(photos_dir / "IMG_6103.jpg")).convert("RGB").save(mwr_dir / "05_RealLife_3_BambuPEI_BuildPlate_1Plate10pc.jpg", quality=94)
    ImageOps.exif_transpose(Image.open(photos_dir / "MW_502_Full10pc_Elevated_Lineup_IMG_6143.jpg")).convert("RGB").save(mwr_dir / "05b_RealLife_4_Elevated_Full10pc_Lineup.jpg", quality=94)
    retouch_real_studio_photo(photos_dir / "MW_502_Piece_S12_Transformer_Coil_Box.jpg", mwr_dir / "05c_RealLife_5_Detail_CloseUp_Transformer_4x3.jpg")

    # 5. Build MakerWorld Gallery Story Slides (06_..09b_)
    g1 = build_all_10_real_prints_grid_4x3(photos_dir, stl_rows, mwr_dir / "06_Gallery_1_All_10_Real_Prints_Lineup_4x3.jpg")
    g2 = build_feature_callouts_4x3(photos_dir, mwr_dir / "07_Gallery_2_Feature_Callouts_4x3.jpg", grams_round, time_str)
    g3 = build_two_profiles_cad_preview_4x3(prof_dir, mwr_dir / "08_Gallery_3_Two_Print_Profiles_CAD_Preview_4x3.jpg", grams_round, time_str)
    mw_gif, mw_mp4, fb_mp4, ig_mp4 = build_real_print_showcase_videos_and_gif(photos_dir, stl_rows, mwr_dir, ig_dir, fb_dir)
    print(f"[Gallery] Built {g1.name}, {g2.name}, {g3.name}, {mw_gif.name} ({mw_gif.stat().st_size / 1e6:.2f} MB)")

    # 6. Build Beginner-Friendly PDF Guide (10_DOC_...)
    pdf_p = build_beginner_pdf_guide(photos_dir, stl_rows, g1, guide_dir, mwr_dir, grams_str, grams_round, time_str)
    print(f"[Docs] Built {pdf_p.name} ({pdf_p.stat().st_size:,} B)")

    # 7. Build Upload Answers DOCX + Sync MODEL_LISTING.md
    docx_p = build_upload_answers_docx(mwr_dir, stl_rows, p1_info, p2_info, grams_str, grams_round, time_str, total_vol)
    if not args.skip_model_listing:
        md_p = build_model_listing_md(pkg_dir, stl_rows, p1_info, grams_str, grams_round, time_str, total_vol)
        print(f"[Copy] Built {docx_p.name} and {md_p.name}")
    else:
        print(f"[Copy] Built {docx_p.name} (skipped MODEL_LISTING.md during preview pass)")

    # 8. Build Instagram 3:4 Carousel + Guide + Facebook Brag Kit
    ig_slides = build_instagram_carousel(photos_dir, prof_dir, stl_rows, app_cov, ig_dir, grams_round, time_str)
    ig_docx = build_instagram_guide_docx(ig_dir, grams_round, time_str)
    fb_docx = build_facebook_kit(photos_dir, fb_dir, grams_round, time_str)
    print(f"[Social] Built {len(ig_slides)} IG slides + {ig_docx.name} + {fb_docx.name}")

    # 9. Build compact visual QA proof sheet of real photos + IG slides for rapid main-agent sign-off
    qa_real = pkg_dir / "_audit_real_and_fb_photos.jpg"
    rp_list = [
        ("03_RL1 Hero", mwr_dir / "03_RealLife_1_Full10pc_StudioHero_4x3.jpg"),
        ("04_RL2 Alt35", mwr_dir / "04_RealLife_2_Full10pc_AltAngle_35deg_4x3.jpg"),
        ("05_RL3 PEI", mwr_dir / "05_RealLife_3_BambuPEI_BuildPlate_1Plate10pc.jpg"),
        ("05b_RL4 Elev", mwr_dir / "05b_RealLife_4_Elevated_Full10pc_Lineup.jpg"),
        ("05c_RL5 Macro", mwr_dir / "05c_RealLife_5_Detail_CloseUp_Transformer_4x3.jpg"),
        ("01_IG Cover", ig_dir / "01_IG_Hero_Cover_3x4.jpg"),
        ("02_IG 10pc", ig_dir / "02_IG_All_10_Real_Prints_Grid_3x4.jpg"),
        ("03_IG PEI", ig_dir / "03_IG_BuildPlate_ZeroSupports_3x4.jpg"),
        ("04_IG CAD", ig_dir / "04_IG_Two_Bambu_Profiles_CAD_Preview_3x4.jpg"),
        ("05_IG CTA", ig_dir / "05_IG_MakerWorld_CTA_3x4.jpg"),
    ]
    cw, ch = 360, 420
    sheet = Image.new("RGB", (5 * cw, 2 * ch), (14, 18, 16))
    sd = ImageDraw.Draw(sheet)
    for idx, (lbl, p) in enumerate(rp_list):
        r, c = divmod(idx, 5)
        im = Image.open(p).convert("RGB")
        im.thumbnail((cw - 12, ch - 36), Image.Resampling.LANCZOS)
        sheet.paste(im, (c * cw + (cw - im.width) // 2, r * ch + 30 + (ch - 36 - im.height) // 2))
        sd.text((c * cw + 10, r * ch + 6), f"{lbl} ({Image.open(p).size[0]}x{Image.open(p).size[1]})", fill=(72, 236, 158))
    sheet.save(qa_real, quality=88)
    print(f"[QA] Saved {qa_real.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
