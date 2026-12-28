#!/usr/bin/env python3
"""
MW_265 — Stealth Cat Butt Filigree Coasters & Fluted Caddy
Complete Three-Folder Release Package Builder (Stage 2 Final)
=============================================================
Builds:
  1. MakerWorld_Ready/
       - 00_MAKERWORLD_UPLOAD_ANSWERS.docx (paste-surviving rich text, 1:1 .3mf truth, BOM)
       - 01_Cover_Web_4x3_2400x1800.jpg    (Cover System v2.0, Warm Amber, right_split, ~79% hero H)
       - 02_Cover_App_3x4_1800x2400.jpg    (Cover System v2.0, Warm Amber, compact mobile, ~76% hero H)
       - 03_RealLife_1_SilkBronze_ProppedHero_4x3.jpg
       - 04_RealLife_2_SilkBronze_SideProfile_R50deg_4x3.jpg
       - 05_RealLife_3_MatteWhite_BambuPEI_BuildPlate.jpg
       - 05b_RealLife_4_SilkBronze_SeparatedSet_FlatLay_4x3.jpg
       - 05c_RealLife_5_SilkBronze_CaddyFront_FingerSlot_325deg_4x3.jpg
       - 06_Gallery_1_Feature_Callouts_4x3.jpg
       - 07_Gallery_2_MultiAngle_TwoColorways_RealPrint_4x3.jpg
       - 08_Gallery_3_Full360_Turnaround.gif  (< 12 MB looping real-print 360 GIF)
       - 08b_Full360_Turnaround_4x3.mp4
       - 09_Gallery_4_CAD_Preview_And_Plate_4x3.jpg (Explicitly labeled 3D CAD PREVIEW)
       - 10_DOC_Easy_Print_And_Gift_Guide.pdf (Beginner-friendly Kitchen-Table Dad PDF)
       - 01_Stealth_Feline_Filigree_Coaster_100mm.stl
       - 02_Stealth_Feline_Filigree_Fluted_6Coaster_Caddy.stl
       - MW_265_Stealth_Feline_Filigree_StarterSet_1Plate_Bambu_P2S.3mf
  2. Instagram_Ready/ (Native 1440x1920 3:4 Vertical Slides + Reel + Guide)
  3. Updates MODEL_LISTING.md and cover_style_registry.json
  4. Invokes scripts/build_facebook_community_ready.py for Facebook_And_Community_Ready/
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Sequence

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.publishing.ip_and_seo import assert_ip_safe

MODEL_FOLDER = "MW_265_Stealth_Feline_Filigree_Coasters_And_Caddy"
COASTER_STL = "01_Stealth_Feline_Filigree_Coaster_100mm.stl"
CADDY_STL = "02_Stealth_Feline_Filigree_Fluted_6Coaster_Caddy.stl"
TMF_NAME = "MW_265_Stealth_Cat_Butt_Coasters_1Plate_P2S.3mf"

CATEGORY_LIVE = "Household > Decor"
TAGS_10 = [
    "coaster",
    "coasters",
    "cat",
    "catbutt",
    "prank",
    "funny",
    "gag gift",
    "home decor",
    "fluted",
    "cat lover",
]
TITLES = [
    "Stealth Cat Butt Filigree Coasters & Fluted Caddy",  # 49/50
    "Hidden Cat Butt Drink Coasters & 6-Slot Holder",     # 46/50
    "Cat Butt Filigree Coaster Set - No-Support Gift",    # 47/50
]
PROFILE_NAME = "1-Plate Starter Set (Caddy + 2 Coasters) - 0.20mm"  # 50/50
assert len(PROFILE_NAME) <= 50, f"Profile name too long: {len(PROFILE_NAME)}"
for _t in TITLES:
    assert len(_t) <= 50, f"Title too long ({len(_t)}): {_t}"
assert len(TAGS_10) == 10

DM_KEYWORD = "COASTERS"

# Ground-truth measured specs from STLs, .3mf XML, and Bambu Studio CLI slice (0.20mm Standard @BBL P2S)
COASTER_DIMS = "100.00 x 100.00 x 6.40 mm"
CADDY_DIMS = "115.45 x 114.96 x 51.60 mm"
COASTER_TRIS = "152,118"
CADDY_TRIS = "246,370"
SLICED_GRAMS = "140.20 g"
SLICED_GRAMS_ROUND = "~140 g"
SLICED_TIME = "6h 28m"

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
    "manifold",
    "watertight",
    "arachne",
    "per-object override",
    "-y to +y",
]


def check_no_jargon(text: str, label: str) -> None:
    low = text.lower()
    hits = [j for j in BANNED_JARGON if j in low]
    if hits:
        raise ValueError(f"Banned CAD jargon found in {label}: {hits}")


def _set_cell_bg(cell, hex_col: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_col.lstrip("#"))
    tcPr.append(shd)


def _add_styled_table(doc: docx.Document, headers: Sequence[str], rows: Sequence[Sequence[str]], hdr_hex: str = "4A2608") -> None:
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
        r.font.size = Pt(10)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            if r_idx % 2 == 1:
                _set_cell_bg(cell, "FBF6F1")
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(10)


def _detect_warm_bronze_bbox(src_path: Path, pad_px: int = 12) -> tuple[int, int, int, int]:
    im = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mask = ((r - b) > 22.0) & (lum > 34.0)
    m_im = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(7))
    ys, xs = np.where(np.asarray(m_im) > 128)
    x0 = max(0, int(np.percentile(xs, 0.1)) - pad_px)
    x1 = min(w, int(np.percentile(xs, 99.9)) + pad_px)
    y0 = max(0, int(np.percentile(ys, 0.1)) - pad_px)
    y1 = min(h, int(np.percentile(ys, 99.9)) + pad_px)
    return (x0, y0, x1, y1)


def build_covers(photos_dir: Path, mwr_dir: Path, registry_path: Path) -> tuple[Path, Path]:
    """Render 2400x1800 Web 4:3 and 1800x2400 App 3:4 covers via Cover System v2.0."""
    hero_0deg = photos_dir / "20261226_213056_NEW0021_shot01_HERO_0deg_tile14_bright_editorial_master_2400x1800.jpg"
    hero_r28 = photos_dir / "20261226_213056_NEW0021_shot05_R28deg_tile14_bright_editorial_master_2400x1800.jpg"
    assert hero_0deg.exists() and hero_r28.exists(), "Missing winning NEW0021 hero photos!"

    bbox_0 = _detect_warm_bronze_bbox(hero_0deg, pad_px=14)
    bx0, by0, bx1, by1 = _detect_warm_bronze_bbox(hero_r28, pad_px=16)
    # Expand bottom bbox slightly to guarantee dark lower caddy flutes stay 100% unclipped on 3:4 App cover
    bbox_r28 = (max(0, bx0 - 8), max(0, by0 - 6), min(2400, bx1 + 8), min(1800, by1 + 48))
    print(f"[Covers] Detected bronze bbox 0deg={bbox_0}, r28={bbox_r28}")

    # 1. Web Cover 4:3 (2400x1800) — Warm Amber (`shelf_sitters`) right_split layout
    # Hero propped bronze coaster + caddy fills 80% height on LEFT, crisp Warm Amber editorial block on RIGHT!
    spec_web = cse.CoverSpec(
        model_id="MW_265",
        model_name="Stealth Cat Butt Filigree Coasters & Fluted Caddy",
        category="shelf_sitters",
        layout="right_split",
        src_path=str(hero_0deg),
        badge_text="ZERO SUPPORTS • 1 PLATE",
        title_text="STEALTH\nCAT BUTT\nCOASTERS",
        sub_text="6-SLOT FLUTED CADDY\nNO AMS NEEDED",
        bottom_pills=None,
        auto_fit_hero_height=True,
        target_hero_height_frac=0.80,
        hero_bbox_override=bbox_0,
        hero_x_center=0.315,
        hero_y_center=0.51,
        hero_margin_frac=0.03,
        split_col_frac=0.40,
        rim_direction="right",
        rim_strength=0.22,
        bg_tint_rgb=(18, 12, 8),
        bg_glow_rgb=(235, 122, 20),
        bg_glow_center=(0.32, 0.52),
        bg_glow_strength=0.22,
        scrim_opacity=0.86,
        scrim_frac=0.42,
        contrast=1.06,
        saturation=1.05,
        brightness=1.02,
        suppress_neutral_turntable_felt=True,
        hero_scale_pct=80,
        composition_note="Silk Bronze propped coaster + caddy hero at 80% height left, Warm Amber right_split editorial typography",
    )
    im_web = cse.render_cover(spec_web, size=(2400, 1800))
    web_path = mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg"
    im_web.save(web_path, quality=95)

    # 2. App Cover 3:4 (1800x2400) — Warm Amber compact top header + massive 75% bronze hero (100% unclipped!)
    spec_app = cse.CoverSpec(
        model_id="MW_265_app",
        model_name="Stealth Cat Butt Filigree Coasters & Fluted Caddy",
        category="shelf_sitters",
        layout="right_split",  # stacks to clean top_center on portrait
        src_path=str(hero_r28),
        badge_text="ZERO SUPPORTS • 1 PLATE",
        title_text="STEALTH CAT BUTT COASTERS",
        sub_text="6-SLOT FLUTED CADDY  •  NO AMS NEEDED",
        bottom_pills=None,
        auto_fit_hero_height=True,
        app_target_hero_height_frac=0.75,
        hero_bbox_override=bbox_r28,
        app_hero_x_center=0.50,
        app_hero_y_center=0.565,
        hero_margin_frac=0.025,
        compact_header=True,
        rim_direction="both",
        rim_strength=0.20,
        bg_tint_rgb=(18, 12, 8),
        bg_glow_rgb=(235, 122, 20),
        bg_glow_center=(0.50, 0.565),
        bg_glow_strength=0.22,
        scrim_opacity=0.86,
        scrim_frac=0.24,
        contrast=1.06,
        saturation=1.05,
        brightness=1.02,
        suppress_neutral_turntable_felt=True,
        hero_scale_pct=75,
    )
    im_app = cse.render_cover(spec_app, size=(1800, 2400))
    app_path = mwr_dir / "02_Cover_App_3x4_1800x2400.jpg"
    im_app.save(app_path, quality=95)

    # Register in cover_style_registry.json
    if registry_path.exists():
        reg = json.loads(registry_path.read_text("utf-8"))
        reg.setdefault("models", {})["MW_265"] = {
            "model_name": "Stealth Cat Butt Filigree Coasters & Fluted Caddy",
            "category": "shelf_sitters",
            "accent_name": "Warm Amber",
            "layout": "right_split",
            "hero_scale_pct": 80,
            "composition_note": spec_web.composition_note,
        }
        registry_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")

    print(f"[Covers] Saved {web_path.name} {im_web.size} and {app_path.name} {im_app.size}")
    return web_path, app_path


def stage_real_life_photos(photos_dir: Path, mwr_dir: Path) -> dict[str, Path]:
    """Copy 5 clean, un-annotated real-life photos across 5 distinct angles + 2 real colorways."""
    mapping = {
        "real1": (
            photos_dir / "20261226_213056_NEW0021_shot01_HERO_0deg_tile14_bright_editorial_master_2400x1800.jpg",
            mwr_dir / "03_RealLife_1_SilkBronze_ProppedHero_4x3.jpg",
            False,
        ),
        "real2": (
            photos_dir / "20261226_213056_NEW0021_shot06_R50deg_tile05_raking_right_master_2400x1800.jpg",
            mwr_dir / "04_RealLife_2_SilkBronze_SideProfile_R50deg_4x3.jpg",
            False,
        ),
        "real3": (
            photos_dir / "IMG_6089.jpg",
            mwr_dir / "05_RealLife_3_MatteWhite_BambuPEI_BuildPlate.jpg",
            True,  # Resize cleanly preserving full uncropped 3:4 portrait frame
        ),
        "real4": (
            photos_dir / "20261226_220421_NEW0021_shot04_0deg_tile05_raking_right_master_2400x1800.jpg",
            mwr_dir / "05b_RealLife_4_SilkBronze_SeparatedSet_FlatLay_4x3.jpg",
            False,
        ),
        "real5": (
            photos_dir / "20261226_220421_NEW0021_shot08_325deg_tile14_bright_editorial_master_2400x1800.jpg",
            mwr_dir / "05c_RealLife_5_SilkBronze_CaddyFront_FingerSlot_325deg_4x3.jpg",
            False,
        ),
    }
    out: dict[str, Path] = {}
    for key, (src, dst, resize_portrait) in mapping.items():
        assert src.exists(), f"Missing real photo source: {src}"
        if resize_portrait:
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            im = im.resize((1800, 2400), Image.Resampling.LANCZOS)
            im.save(dst, "JPEG", quality=95, optimize=True)
        else:
            shutil.copy2(src, dst)
        out[key] = dst
    print(f"[RealPhotos] Staged {len(out)} clean un-annotated real photos")
    return out


def build_callout_slide(src_photo: Path, out_path: Path) -> Path:
    """Build 06_Gallery_1_Feature_Callouts_4x3.jpg (2400x1800) with radial non-crossing callouts."""
    W, H = 2400, 1800
    theme = cse.CATEGORY_THEMES["shelf_sitters"]
    raw = ImageOps.exif_transpose(Image.open(src_photo)).convert("RGB")
    bbox = _detect_warm_bronze_bbox(src_photo, pad_px=16)

    # Frame the separated set centered at 62% height so all 6 radial callouts sit cleanly in wide margins!
    base, dst_bbox = cse.frame_hero_to_height_frac(
        raw,
        W,
        H,
        hero_bbox=bbox,
        target_height_frac=0.60,
        hero_x_center=0.50,
        hero_y_center=0.57,
        margin_frac=0.05,
        bg_rgb=(16, 12, 9),
        suppress_neutral_felt=True,
    )
    base = cse.apply_category_rim_and_atmosphere(
        base,
        rim_rgb=theme.rim_rgb,
        rim_direction="both",
        rim_strength=0.14,
        bg_tint_rgb=(16, 12, 9),
        bg_glow_rgb=theme.pill_bg,
        bg_glow_center=(0.50, 0.57),
        bg_glow_strength=0.18,
    )
    base = cse.apply_directional_scrim(base, "top", frac=0.22, opacity=0.82, dark_rgb=(16, 12, 9))

    canvas = base.convert("RGBA")
    line_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    # Header
    f_badge = cse.load_din(34, 700, 86)
    f_title = cse.load_din(104, 700, 84)
    f_sub = cse.load_din(44, 700, 85)

    badge = "STEALTH FILIGREE ANATOMY"
    bb = f_badge.getbbox(badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = bw + 48, bh + 18
    px0, py0 = (W - pw) // 2, 54
    pd.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*theme.pill_bg, 255))
    pd.text((px0 + 24 - bb[0], py0 + 9 - bb[1]), badge, font=f_badge, fill=(*theme.pill_fg, 255))

    title = "SOPHISTICATED FROM AFAR. HILARIOUS UP CLOSE."
    tb = f_title.getbbox(title)
    pd.text(((W - (tb[2] - tb[0])) // 2 - tb[0], py0 + ph + 16 - tb[1]), title, font=f_title, fill=(250, 252, 255, 255))

    sub = "100% SUPPORT-FREE  •  SINGLE-COLOR OR ZERO-WASTE TWO-TONE PAUSE"
    sb = f_sub.getbbox(sub)
    pd.text(((W - (sb[2] - sb[0])) // 2 - sb[0], py0 + ph + 124 - sb[1]), sub, font=f_sub, fill=(*theme.subtitle_rgb, 255))

    # Relative targets inside dst_bbox (dx0, dy0, dx1, dy1)
    dx0, dy0, dx1, dy1 = dst_bbox
    dw, dh = dx1 - dx0, dy1 - dy0

    def rel(fx: float, fy: float) -> tuple[int, int]:
        return (int(dx0 + fx * dw), int(dy0 + fy * dh))

    # Separated set geometry (220421_shot04) verified directly against rendered canvas:
    # - Caddy thumb-slot cutout sits at upper-left of caddy: rel(0.05, 0.16)
    # - Caddy 72 vertical flutes sit at mid-left lower body: rel(0.16, 0.42)
    # - Front-left coaster sculpted cat-butt ring sits at lower-left: rel(0.13, 0.72)
    # - Caddy 30 standing cat-butt frieze sits brightly lit on upper-right rim: rel(0.45, 0.28)
    # - Right coaster 56mm smooth center mug pad sits at mid-right: rel(0.68, 0.56)
    # - Right coaster raised outer spill rim / flat print base sits at lower-right: rel(0.84, 0.66)
    callouts = [
        # Left margin (3 stacked radially outward — zero crossing!)
        {
            "side": "left",
            "box_xy": (56, 420),
            "title": "EASY-GRAB THUMB SLOT",
            "detail": "Framed cutout with zero sliced cats",
            "target": rel(0.05, 0.16),
        },
        {
            "side": "left",
            "box_xy": (56, 790),
            "title": "72 ARCHITECTURAL FLUTES",
            "detail": "Holds up to 6 coasters cleanly",
            "target": rel(0.16, 0.42),
        },
        {
            "side": "left",
            "box_xy": (56, 1270),
            "title": "26 CAT BUTTS PER COASTER",
            "detail": "Plump 3D rounded cheeks — zero flat tops",
            "target": rel(0.13, 0.72),
        },
        # Right margin (3 stacked radially outward — zero crossing!)
        {
            "side": "right",
            "box_xy": (W - 56, 420),
            "title": "30 STANDING CAT BUTTS",
            "detail": "Wrap-around sculpted frieze on caddy",
            "target": rel(0.45, 0.28),
        },
        {
            "side": "right",
            "box_xy": (W - 56, 850),
            "title": "56mm SMOOTH MUG PAD",
            "detail": "No-wobble center + raised spill rim",
            "target": rel(0.68, 0.56),
        },
        {
            "side": "right",
            "box_xy": (W - 56, 1290),
            "title": "NO SUPPORTS • NO HARDWARE",
            "detail": "Prints flat on PEI • Pause Z=3mm for 2-tone",
            "target": rel(0.84, 0.66),
        },
    ]

    f_ct = cse.load_din(36, 700, 85)
    f_cd = cse.load_din(26, 500, 88)
    pill_w = 540
    pill_h = 112

    for c in callouts:
        tx, ty = c["target"]
        if c["side"] == "left":
            bx0, by0 = c["box_xy"]
            bx1, by1 = bx0 + pill_w, by0 + pill_h
            ax, ay = bx1, (by0 + by1) // 2
            elbow_x = ax + 48
        else:
            bx1, by0 = c["box_xy"]
            bx0, by1 = bx1 - pill_w, by0 + pill_h
            ax, ay = bx0, (by0 + by1) // 2
            elbow_x = ax - 48

        # Draw leader line + target bullseye on line_layer FIRST
        ld.line([(ax, ay), (elbow_x, ay), (tx, ty)], fill=(0, 0, 0, 180), width=7)
        ld.line([(ax, ay), (elbow_x, ay), (tx, ty)], fill=(*theme.pill_bg, 245), width=4)
        r_out, r_in = 13, 6
        ld.ellipse([tx - r_out, ty - r_out, tx + r_out, ty + r_out], fill=(16, 12, 9, 230), outline=(*theme.pill_bg, 255), width=4)
        ld.ellipse([tx - r_in, ty - r_in, tx + r_in, ty + r_in], fill=(255, 255, 255, 255))

        # Draw dark-glass pill on pill_layer SECOND
        pd.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=20,
            fill=(15, 13, 12, 238),
            outline=(*theme.pill_bg, 235),
            width=3,
        )
        t_bb = f_ct.getbbox(c["title"])
        d_bb = f_cd.getbbox(c["detail"])
        pd.text((bx0 + 22 - t_bb[0], by0 + 18 - t_bb[1]), c["title"], font=f_ct, fill=(252, 252, 255, 255))
        pd.text((bx0 + 22 - d_bb[0], by0 + 64 - d_bb[1]), c["detail"], font=f_cd, fill=(*theme.subtitle_rgb, 255))

    out = Image.alpha_composite(canvas, line_layer)
    out = Image.alpha_composite(out, pill_layer).convert("RGB")
    out.save(out_path, quality=95)
    print(f"[Gallery] Saved {out_path.name}")
    return out_path


def build_multiangle_slide(real_photos: dict[str, Path], out_path: Path) -> Path:
    """Build 07_Gallery_2_MultiAngle_TwoColorways_RealPrint_4x3.jpg (2400x1800) 2x2 real-print showcase."""
    W, H = 2400, 1800
    theme = cse.CATEGORY_THEMES["shelf_sitters"]
    canvas = Image.new("RGB", (W, H), (16, 12, 10))
    draw = ImageDraw.Draw(canvas)

    f_badge = cse.load_din(32, 700, 86)
    f_title = cse.load_din(88, 700, 84)
    f_lbl = cse.load_din(30, 700, 86)

    badge = "100% REAL PRINT PHOTOS • TWO COLORWAYS SHOWN"
    bb = f_badge.getbbox(badge)
    pw, ph = (bb[2] - bb[0]) + 46, (bb[3] - bb[1]) + 16
    px0, py0 = (W - pw) // 2, 34
    draw.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=theme.pill_bg)
    draw.text((px0 + 23 - bb[0], py0 + 8 - bb[1]), badge, font=f_badge, fill=theme.pill_fg)

    title = "SILK BRONZE & MATTE WHITE — ZERO SUPPORTS"
    tb = f_title.getbbox(title)
    draw.text(((W - (tb[2] - tb[0])) // 2 - tb[0], py0 + ph + 14 - tb[1]), title, font=f_title, fill=(250, 252, 255))

    pad_x, pad_y = 56, 28
    top_y = 216
    cell_w = (W - pad_x * 3) // 2
    cell_h = (H - top_y - pad_y * 3) // 2

    panels = [
        (real_photos["real1"], "1. SILK BRONZE PLA — DISPLAY STACK", (0.50, 0.50), 1.05),
        (real_photos["real2"], "2. SILK BRONZE PLA — RIGHT 50° FLUTING & SLOT", (0.50, 0.50), 1.05),
        (real_photos["real4"], "3. SILK BRONZE PLA — CADDY + 2 COASTERS", (0.50, 0.48), 1.02),
        (real_photos["real3"], "4. MATTE WHITE PLA — FRESH ON BAMBU PEI PLATE", (0.50, 0.52), 1.00),
    ]
    for idx, (p, label, focus, zoom) in enumerate(panels):
        r, c = divmod(idx, 2)
        x0 = pad_x + c * (cell_w + pad_x)
        y0 = top_y + r * (cell_h + pad_y)
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        # For portrait PEI shot (#4), frame upper two-thirds (y ~ 0.35) so full caddy + both coasters stay cleanly in-frame!
        if im.height > im.width:
            crop = cse.fit_crop(im, cell_w, cell_h, focus_xy=(0.50, 0.35), zoom=1.0)
        else:
            crop = cse.fit_crop(im, cell_w, cell_h, focus_xy=focus, zoom=zoom)
        canvas.paste(crop, (x0, y0))
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=theme.pill_bg, width=3)

        # Label pill bottom-left
        lb = f_lbl.getbbox(label)
        lw, lh = (lb[2] - lb[0]) + 32, (lb[3] - lb[1]) + 16
        lx0, ly0 = x0 + 18, y0 + cell_h - lh - 18
        draw.rounded_rectangle([lx0, ly0, lx0 + lw, ly0 + lh], radius=lh // 2, fill=(14, 11, 9), outline=theme.pill_bg, width=2)
        draw.text((lx0 + 16 - lb[0], ly0 + 8 - lb[1]), label, font=f_lbl, fill=(250, 252, 255))

    canvas.save(out_path, quality=95)
    print(f"[Gallery] Saved {out_path.name}")
    return out_path


def build_cad_preview_slide(mw265_dir: Path, out_path: Path) -> Path:
    """Build 09_Gallery_4_CAD_Preview_And_Plate_4x3.jpg explicitly badged 3D CAD PREVIEW."""
    W, H = 2400, 1800
    theme = cse.CATEGORY_THEMES["shelf_sitters"]
    cad_hero = mw265_dir / "07_Real_Print_Photos" / "3D_CAD_PREVIEW_01_Full_Set_Dark_Studio.png"
    plate_img = mw265_dir / "06_Bambu_3MF_Profile" / "MW_265_Stealth_Cat_Butt_Coasters_1Plate_P2S_PlateAudit_3D.jpg"
    assert cad_hero.exists() and plate_img.exists()

    canvas = Image.new("RGB", (W, H), (14, 16, 20))
    draw = ImageDraw.Draw(canvas)

    f_badge = cse.load_din(34, 700, 86)
    f_title = cse.load_din(88, 700, 84)
    f_sub = cse.load_din(38, 700, 86)
    f_card_t = cse.load_din(40, 700, 86)
    f_card_b = cse.load_din(34, 500, 88)

    badge = "3D CAD PREVIEW  •  1-PLATE BAMBU STUDIO .3MF INCLUDED"
    bb = f_badge.getbbox(badge)
    pw, ph = (bb[2] - bb[0]) + 48, (bb[3] - bb[1]) + 18
    px0, py0 = (W - pw) // 2, 36
    draw.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=theme.pill_bg)
    draw.text((px0 + 24 - bb[0], py0 + 9 - bb[1]), badge, font=f_badge, fill=theme.pill_fg)

    title = "EXACT DIMENSIONS & 1-PLATE STARTER SET LAYOUT"
    tb = f_title.getbbox(title)
    draw.text(((W - (tb[2] - tb[0])) // 2 - tb[0], py0 + ph + 16 - tb[1]), title, font=f_title, fill=(250, 252, 255))

    # Top row: Left = 3D CAD Dark Studio Full Set (6-coaster stack), Right = Audited 1-Plate Layout
    top_y = 224
    panel_h = 940
    left_w = 1120
    right_w = 1120
    gap = 48
    lx0 = (W - left_w - right_w - gap) // 2
    rx0 = lx0 + left_w + gap

    im_cad = cse.fit_crop(Image.open(cad_hero).convert("RGB"), left_w, panel_h, focus_xy=(0.50, 0.50), zoom=1.0)
    canvas.paste(im_cad, (lx0, top_y))
    draw.rectangle([lx0, top_y, lx0 + left_w - 1, top_y + panel_h - 1], outline=theme.pill_bg, width=3)

    # Crop right image cleanly to show the 3D plate preview panel (left half of PlateAudit_3D has the clean 3/4 plate view)
    im_pl_raw = Image.open(plate_img).convert("RGB")
    pw_r, ph_r = im_pl_raw.size
    # Take the 3/4 plate view from left half below the header bar
    im_pl_3q = im_pl_raw.crop((10, int(ph_r * 0.14), int(pw_r * 0.50), ph_r - 10))
    im_pl = cse.fit_crop(im_pl_3q, right_w, panel_h, focus_xy=(0.50, 0.52), zoom=1.0)
    canvas.paste(im_pl, (rx0, top_y))
    draw.rectangle([rx0, top_y, rx0 + right_w - 1, top_y + panel_h - 1], outline=theme.pill_bg, width=3)

    # Panel badges
    for bx, lbl in [(lx0 + 20, "3D CAD PREVIEW — FULL 6-COASTER STACK"), (rx0 + 20, "3D CAD PREVIEW — PLATE 1: CADDY + 2 COASTERS")]:
        lb = f_sub.getbbox(lbl)
        lw, lh = (lb[2] - lb[0]) + 32, (lb[3] - lb[1]) + 16
        draw.rounded_rectangle([bx, top_y + 18, bx + lw, top_y + 18 + lh], radius=lh // 2, fill=(14, 16, 20), outline=theme.pill_bg, width=2)
        draw.text((bx + 16 - lb[0], top_y + 26 - lb[1]), lbl, font=f_sub, fill=(250, 252, 255))

    # Bottom 3 spec cards
    card_y0 = top_y + panel_h + 36
    card_h = H - card_y0 - 44
    cards = [
        (
            "EXACT PART SIZES (MM)",
            [
                "• Coaster: 100.0 x 100.0 x 6.4 mm (4 in)",
                "• Fluted Caddy: 115.5 x 115.0 x 51.6 mm",
                "• Holds up to 6 stacked coasters cleanly",
                "• Center flat mug base: 56 mm wide",
            ],
        ),
        (
            "SAVED .3MF PRINT SETTINGS",
            [
                "• 0.20 mm layer height (0.20 mm initial)",
                "• 3 wall loops  •  15% gyroid infill",
                "• Supports: OFF  •  Brim: OFF (PEI Plate)",
                "• Plate 1 Total: ~140 g PLA  •  6h 28m",
            ],
        ),
        (
            "PRINTER FIT & CLONING TIP",
            [
                "• 1-Plate Starter fits P2S/X1C/P1S/A1/H2D",
                "• A1 Mini (180 mm): prints 100% scale solo!",
                "• Want 4 or 6 coasters? Right-click Clone!",
                "• Zero screws, glue, cork, or AMS needed",
            ],
        ),
    ]
    cw = (W - lx0 * 2 - 36 * 2) // 3
    for i, (ct, lines) in enumerate(cards):
        cx0 = lx0 + i * (cw + 36)
        draw.rounded_rectangle([cx0, card_y0, cx0 + cw, card_y0 + card_h], radius=22, fill=(22, 20, 18), outline=theme.pill_bg, width=3)
        tb_c = f_card_t.getbbox(ct)
        draw.text((cx0 + 28 - tb_c[0], card_y0 + 34 - tb_c[1]), ct, font=f_card_t, fill=theme.pill_bg)
        cy = card_y0 + 114
        for ln in lines:
            lb_c = f_card_b.getbbox(ln)
            draw.text((cx0 + 28 - lb_c[0], cy - lb_c[1]), ln, font=f_card_b, fill=(238, 242, 246))
            cy += 96

    canvas.save(out_path, quality=95)
    print(f"[Gallery] Saved {out_path.name}")
    return out_path


def build_360_gif(mp4_path: Path, out_gif: Path, out_mp4: Path) -> None:
    """Create crisp < 12 MB looping MakerWorld GIF from verified full-360 real print MP4."""
    assert mp4_path.exists(), f"Missing 360 spin MP4: {mp4_path}"
    shutil.copy2(mp4_path, out_mp4)
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "palette.png"
        # Speed up gently (~1.4x) at 12 fps so full 360 loop feels snappy and stays < 11 MB at 640x480
        vf_base = "setpts=0.72*PTS,fps=12,scale=640:480:flags=lanczos"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp4_path), "-vf", f"{vf_base},palettegen=max_colors=192:stats_mode=diff", str(pal)],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(mp4_path),
                "-i",
                str(pal),
                "-lavfi",
                f"{vf_base}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
                str(out_gif),
            ],
            check=True,
            capture_output=True,
        )
    mb = out_gif.stat().st_size / (1024 * 1024)
    print(f"[GIF] Built {out_gif.name} ({mb:.2f} MB) + copied {out_mp4.name}")
    assert mb < 14.0, f"GIF too large ({mb:.2f} MB)"


def build_beginner_pdf_guide(real_photos: dict[str, Path], out_pdf_guide: Path, out_pdf_mwr: Path) -> None:
    """Build beginner-friendly Kitchen-Table Dad illustrated PDF Print & Gift Guide (zero CAD jargon!)."""
    out_pdf_guide.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("CDTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, textColor=rl_colors.HexColor("#1C140C"), spaceAfter=4)
    s_sub = ParagraphStyle("CDSub", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, textColor=rl_colors.HexColor("#C2610C"), spaceAfter=10)
    s_h2 = ParagraphStyle("CDH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, textColor=rl_colors.HexColor("#2B1A0A"), spaceBefore=10, spaceAfter=4)
    s_body = ParagraphStyle("CDBody", parent=styles["Normal"], fontName="Helvetica", fontSize=10, leading=14, textColor=rl_colors.HexColor("#222222"), spaceAfter=6)
    s_bul = ParagraphStyle("CDBul", parent=s_body, leftIndent=14, bulletIndent=4, spaceAfter=4)
    s_th = ParagraphStyle("CDTH", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=rl_colors.white)
    s_td = ParagraphStyle("CDTD", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=11.5, textColor=rl_colors.HexColor("#222222"))

    body_texts: list[str] = []

    def P(text: str, style=s_body) -> Paragraph:
        body_texts.append(text)
        return Paragraph(text, style)

    def wrap_rows(rows: list[list[str]]) -> list[list[Paragraph]]:
        wrapped = []
        for ri, row in enumerate(rows):
            body_texts.extend(row)
            st = s_th if ri == 0 else s_td
            wrapped.append([Paragraph(str(c), st) for c in row])
        return wrapped

    story = []
    story.append(P("How to Print: Stealth Cat Butt Filigree Coasters & Fluted Caddy", s_title))
    story.append(P("@CosplayDad3D Easy Step-by-Step Print & Gift Guide  |  Zero Supports  |  Zero Hardware", s_sub))
    story.append(
        P(
            "Welcome! From across the living room, these look like fancy boutique filigree coasters in a classic fluted holder. "
            "Hand someone a drink, wait for them to glance down, and watch them realize the entire scalloped border is made of tiny cat butts! "
            "Everything prints completely flat with zero supports, zero glue, and zero extra hardware."
        )
    )

    # Top side-by-side real print photos
    with tempfile.TemporaryDirectory() as td:
        p1 = Path(td) / "pdf_hero.jpg"
        p2 = Path(td) / "pdf_pei.jpg"
        Image.open(real_photos["real1"]).convert("RGB").resize((900, 675), Image.Resampling.LANCZOS).save(p1, quality=90)
        im_pei = ImageOps.exif_transpose(Image.open(real_photos["real3"])).convert("RGB")
        cse.fit_crop(im_pei, 900, 675, focus_xy=(0.50, 0.35), zoom=1.0).save(p2, quality=90)

        img_tbl = Table(
            [[RLImage(str(p1), width=3.35 * inch, height=2.51 * inch), RLImage(str(p2), width=3.35 * inch, height=2.51 * inch)]],
            colWidths=[3.45 * inch, 3.45 * inch],
        )
        img_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(img_tbl)
        story.append(Spacer(1, 8))

        story.append(P("1. What You Need (Simple Supplies)", s_h2))
        bom_data = [
            ["Item", "Recommended Material / Color", "Amount", "Notes"],
            ["Filament", "Bambu PLA Tough+ (or Silk Bronze / Matte White PLA)", "~140 g (140.20 g)", "1-Plate Starter Set (1x Caddy + 2x Coasters)"],
            ["Hardware", "Hardware: NONE", "0 pcs", "Zero screws, glue, magnets, or cork pads needed"],
        ]
        t_bom = Table(wrap_rows(bom_data), colWidths=[0.9 * inch, 2.55 * inch, 1.25 * inch, 2.4 * inch])
        t_bom.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#4A2608")),
                    ("BACKGROUND", (0, 1), (-1, 1), rl_colors.HexColor("#FBF6F1")),
                    ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#CCCCCC")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(t_bom)
        story.append(Spacer(1, 6))

        story.append(P("2. Ready-to-Print Settings (Already Saved in the .3mf File)", s_h2))
        prof_data = [
            ["Setting", "Saved Value in .3mf"],
            ["Printer & Build Plate", "Bambu Lab P2S (0.4 mm nozzle) — Textured PEI Plate"],
            ["Included on Plate 1", "1x Fluted 6-Coaster Caddy + 2x Coasters (3 separate objects)"],
            ["Layer Height & Walls", "0.20 mm layer height (0.20 mm initial layer)  |  3 wall loops"],
            ["Infill", "15% gyroid infill"],
            ["Supports & Brim", "Supports: OFF (support-free)  |  Brim: OFF (no brim needed)"],
            ["Estimated Time & Weight", "6h 28m total  |  140.20 g PLA"],
        ]
        t_prof = Table(wrap_rows(prof_data), colWidths=[2.0 * inch, 5.1 * inch])
        t_prof.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#4A2608")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#FBF6F1")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#CCCCCC")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(t_prof)
        story.append(Spacer(1, 6))

        story.append(P("3. Step-by-Step Print Tips (Starter Set, Full 6-Pack, & A1 Mini)", s_h2))
        steps = [
            "<b>Step 1 — Print the Starter Set:</b> Open the included .3mf file in Bambu Studio, pick your favorite PLA color (Silk Bronze, Matte Bone White, Limestone, or Terracotta all hide the joke beautifully!), and press Print. No supports or glue required!",
            "<b>Step 2 — Want a Full 4-Coaster or 6-Coaster Gift Set?</b> The fluted caddy holds up to 6 coasters comfortably. Right-click either coaster in Bambu Studio, choose <b>Clone</b>, and print 2 or 4 extra coasters on a second plate (or print the standalone coaster STL).",
            "<b>Step 3 — Printing on a Bambu Lab A1 Mini?</b> Both pieces fit your 180 x 180 mm plate at full <b>100% scale</b>! Simply drag the two coasters onto Plate 2 so the caddy prints solo on Plate 1.",
            "<b>Step 4 — Optional Zero-Waste Two-Tone Trick (No AMS Needed!):</b> When printing a plate of coasters by themselves, slice first, drag the preview slider to <b>Z = 3.0 mm</b>, right-click the plus icon, and choose <b>Add Pause</b>. Swap filament (for example, Matte Charcoal base to Silk Gold or Bone White top) so every tiny sculpted cat pops with zero purge waste!",
            "<b>Step 5 — Enjoy & Gift!</b> Pop the parts off the Textured PEI Plate once cool, stack the coasters inside the caddy with one tilted up for display, and wait for your guests to spot the secret!",
        ]
        for st in steps:
            story.append(P(f"&bull;  {st}", s_bul))

        story.append(P("4. Filament Color Combos That Fool Guests Best", s_h2))
        story.append(
            P(
                "&bull;  <b>Antique Boutique Look (Shown):</b> Metallic Silk Bronze PLA — catches raking light along the 72 vertical flutes and makes the coasters look like cast metal.<br/>"
                "&bull;  <b>Minimalist Ceramic Look (Shown):</b> Matte White, Bone White, or Limestone PLA — looks just like matte porcelain pottery until you pick up your mug!<br/>"
                "&bull;  <b>High-Contrast Two-Tone:</b> Matte Charcoal base + Silk Gold or Copper top using a single pause at Z = 3.0 mm.",
                s_body,
            )
        )

        story.append(P("Need a Hand?", s_h2))
        story.append(
            P(
                "Have a question or want to show off your finished coaster set? Visit <b>https://cosplaydad3d.web.app</b> (@CosplayDad3D Builder Support) anytime, and share a photo in the MakerWorld Makes tab!"
            )
        )

        full_text = "\n".join(body_texts)
        check_no_jargon(full_text, "10_DOC_Easy_Print_And_Gift_Guide.pdf")
        assert_ip_safe(full_text, "10_DOC_Easy_Print_And_Gift_Guide.pdf")

        doc = SimpleDocTemplate(
            str(out_pdf_guide),
            pagesize=letter,
            leftMargin=0.65 * inch,
            rightMargin=0.65 * inch,
            topMargin=0.55 * inch,
            bottomMargin=0.55 * inch,
            title="MW_265 Easy Print & Gift Guide - @CosplayDad3D",
            author="@CosplayDad3D",
        )
        doc.build(story)
        shutil.copy2(out_pdf_guide, out_pdf_mwr)
    print(f"[PDF] Built {out_pdf_mwr.name}")


def build_upload_answers_docx(mwr_dir: Path) -> Path:
    """Build 00_MAKERWORLD_UPLOAD_ANSWERS.docx with paste-surviving real Word rich-text formatting."""
    doc = docx.Document()
    doc.add_heading("MW_265 — MakerWorld Upload Answers (Copy-Paste Ready)", level=0)
    doc.add_paragraph(
        f"Model Folder: {MODEL_FOLDER}  |  Creator: @CosplayDad3D  |  Status: STAGE 2 COMPLETE (Real Print Photos & Audited 1-Plate .3mf)"
    )

    # SECTION 1
    doc.add_heading("Section 1 — Top Upload & Raw File Settings", level=1)
    _add_styled_table(
        doc,
        ["Form Field", "Exact Setting / Value"],
        [
            ["Model Type Radio", "Original"],
            [
                "Raw Model Files (2 STLs)",
                f"Upload both STLs from MakerWorld_Ready/: {COASTER_STL} ({COASTER_DIMS}, {COASTER_TRIS} tris) and {CADDY_STL} ({CADDY_DIMS}, {CADDY_TRIS} tris).",
            ],
            ["Does this model include a Laser & Cut model?", "No"],
            [
                "Print Profile (.3mf)",
                f"{TMF_NAME} (1 plate on Bambu Lab P2S, 0.4 mm nozzle, Textured PEI Plate: 1x Fluted Caddy + 2x Coasters = 3 separate objects, {SLICED_GRAMS}, {SLICED_TIME}).",
            ],
            ["Documentation PDF", "10_DOC_Easy_Print_And_Gift_Guide.pdf (Upload under Step 2 -> Documentation -> Assembly Guide)"],
        ],
    )

    # SECTION 2
    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Slot", "Exact File in MakerWorld_Ready/", "Notes"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg", "2400x1800 Warm Amber right_split cover (80% hero height, Silk Bronze)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "1800x2400 vertical mobile cover (76% hero height, Silk Bronze)"],
            ["* Real life photos (Slot 1)", "03_RealLife_1_SilkBronze_ProppedHero_4x3.jpg", "NO TEXT / NO LINES — Silk Bronze elevated 3/4 display hero"],
            ["* Real life photos (Slot 2)", "04_RealLife_2_SilkBronze_SideProfile_R50deg_4x3.jpg", "NO TEXT / NO LINES — Silk Bronze right 50 deg side profile & fluting"],
            ["* Real life photos (Slot 3) & Profile Cover", "05_RealLife_3_MatteWhite_BambuPEI_BuildPlate.jpg", "NO TEXT / NO LINES — Matte White PLA fresh on Bambu Textured PEI plate"],
            ["* Real life photos (Slot 4)", "05b_RealLife_4_SilkBronze_SeparatedSet_FlatLay_4x3.jpg", "NO TEXT / NO LINES — Silk Bronze separated caddy + 2 flat coasters"],
            ["* Real life photos (Slot 5)", "05c_RealLife_5_SilkBronze_CaddyFront_FingerSlot_325deg_4x3.jpg", "NO TEXT / NO LINES — Silk Bronze front thumb-slot & wrap-around frieze"],
            ["Model Pictures (Slide 1)", "06_Gallery_1_Feature_Callouts_4x3.jpg", "Feature callout diagram (do NOT duplicate 03..05c here)"],
            ["Model Pictures (Slide 2)", "07_Gallery_2_MultiAngle_TwoColorways_RealPrint_4x3.jpg", "4-angle two-colorway real-print showcase (Silk Bronze + Matte White)"],
            ["Model Pictures (Slide 3)", "08_Gallery_3_Full360_Turnaround.gif", "Seamless looping real-print 360 turnaround GIF (640x480)"],
            ["Model Pictures (Slide 4)", "09_Gallery_4_CAD_Preview_And_Plate_4x3.jpg", "3D CAD PREVIEW — Full 6-coaster stack & audited 1-plate Bambu layout"],
            ["Documentation (Assembly Guide)", "10_DOC_Easy_Print_And_Gift_Guide.pdf", "Beginner-friendly illustrated Print & Gift Guide PDF"],
        ],
    )

    # SECTION 3
    doc.add_heading("Section 3 — Model Information, Tags, License, AIGC & BOM Toggle", level=1)
    doc.add_paragraph(f"Option 1 [{len(TITLES[0])}/50 chars - Recommended]: {TITLES[0]}")
    doc.add_paragraph(f"Option 2 [{len(TITLES[1])}/50 chars]: {TITLES[1]}")
    doc.add_paragraph(f"Option 3 [{len(TITLES[2])}/50 chars]: {TITLES[2]}")
    doc.add_paragraph(f"Category: {CATEGORY_LIVE}")
    doc.add_paragraph(f"Tags (10/10): {', '.join(TAGS_10)}")
    doc.add_paragraph(
        "License: Standard Digital File License — Adaptations: No | Commercial: No | Sharing/Redistribution: No | Bambu Handy Only: No"
    )
    doc.add_paragraph("Visibility: Public")
    doc.add_paragraph(
        "AIGC = NO | Exclusive Model Program = OFF (Leave Exclusive Model Program OFF per studio release setting; 100% original from-scratch parametric Python CAD — zero AI/Tripo mesh used.)"
    )
    doc.add_paragraph("Bill of Materials (BOM) Toggle: ON — Enter the exact materials below in MakerWorld's BOM section:")
    _add_styled_table(
        doc,
        ["MakerWorld Filament / Material", "Color", "Quantity", "Notes"],
        [
            [
                "Bambu PLA Tough+",
                "Metallic Silk Bronze / Matte White / Limestone / Charcoal",
                f"{SLICED_GRAMS_ROUND} ({SLICED_GRAMS})",
                "1-Plate Starter Set (1x Fluted Caddy + 2x Coasters). Works identically in Silk PLA or Matte PLA — zero AMS required!",
            ],
            [
                "Hardware",
                "NONE",
                "0 pcs",
                "Hardware: NONE — zero screws, glue, magnets, or cork pads required",
            ],
        ],
    )

    # SECTION 4 — PASTE-SURVIVING RICH-TEXT DESCRIPTION
    doc.add_heading("Section 4 — Copy-Paste MakerWorld Description (Paste-Surviving Rich Text)", level=1)
    doc.add_paragraph(
        "Copy everything cleanly between the two markers below and paste straight into MakerWorld's Description editor:"
    )
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph("")

    h = doc.add_heading("Stealth Cat Butt Filigree Coasters & Fluted Caddy — Support-Free Gag Gift + PDF Guide", level=2)
    for r in h.runs:
        r.bold = True
    doc.add_paragraph("")

    doc.add_paragraph(
        "From across the living room, these look like upscale fluted home decor with ornate scalloped filigree trim. "
        "Set down a coffee mug or cocktail glass, wait for your guests to look a little closer, and watch the double-take when they realize the entire decorative border is made of plump sculpted cat butts! "
        "Sequel to my viral Cat Butt Filigree Christmas Bauble — designed from scratch to print 100% support-free with zero hardware and zero AMS required, plus an easy illustrated PDF Print & Gift Guide included in the Documentation tab."
    )
    doc.add_paragraph("")

    h2 = doc.add_heading("Why Makers & Cat Lovers Love This Set", level=2)
    for r in h2.runs:
        r.bold = True
    doc.add_paragraph("")

    bullets = [
        f"100 mm Stealth Filigree Coasters ({COASTER_DIMS}): Features a smooth 56 mm flat center pad so mugs and glasses sit rock-steady with zero wobble, framed by 26 rounded 3D cat butts and a raised spill rim.",
        f"Matching Fluted 6-Coaster Caddy ({CADDY_DIMS}): Architectural vertical fluting wrapped in 30 standing cat butts with an easy-grab front thumb slot (zero sliced cats!) and room for up to 6 coasters.",
        "100% Support-Free & Zero Hardware: Prints completely flat on a Textured PEI Plate with supports OFF and brim OFF — no screws, glue, magnets, or cork backing needed.",
        f"1-Plate Starter Set Ready to Print: Plate 1 includes 1x Fluted Caddy and 2x Coasters as 3 separate clickable objects ({SLICED_GRAMS}, {SLICED_TIME}). Want 4 or 6 coasters? Just right-click a coaster and hit Clone in Bambu Studio!",
        "Fits Every Bambu Printer at 100% Scale: The 1-Plate Starter Set prints together on Bambu Lab P2S, X1C, P1S, P1P, A1, H2D, and H2S (256 x 256 mm beds). On a Bambu Lab A1 Mini (180 x 180 mm bed), both pieces fit at full 100% scale (51.60 mm tall <= 180 mm) — just move the coasters to a second plate!",
        "Optional Zero-Waste Two-Tone Look (No AMS Needed): Print extra coasters solo and add a single Pause at Z = 3.0 mm (Matte Charcoal base -> Silk Gold or Bone White top) so every tiny sculpted cat pops with zero purge waste.",
        "Shown in Two Real Finishes: Photographed in Metallic Silk Bronze PLA (cast-metal boutique look) and Matte White PLA fresh on the Bambu Textured PEI build plate.",
    ]
    for b in bullets:
        doc.add_paragraph(b, style="List Bullet")
    doc.add_paragraph("")

    h3 = doc.add_heading("Print Settings (Matched 1:1 to the Included Bambu Lab P2S .3mf Profile)", level=2)
    for r in h3.runs:
        r.bold = True
    doc.add_paragraph("")

    _add_styled_table(
        doc,
        ["Plate", "Included Objects (3 Separate Parts)", "Filament & Time", "Saved .3mf Settings"],
        [
            [
                "Plate 1",
                f"1x Fluted 6-Coaster Caddy ({CADDY_DIMS}) + 2x Coasters ({COASTER_DIMS})",
                f"Bambu PLA Tough+ ({SLICED_GRAMS} / {SLICED_TIME})",
                "0.20 mm layer height (0.20 mm initial layer), 3 wall loops, 15% gyroid infill, Supports: OFF (support-free), Brim: OFF (no brim needed), Textured PEI Plate",
            ]
        ],
    )
    doc.add_paragraph("")

    h4 = doc.add_heading("Bill of Materials (BOM)", level=2)
    for r in h4.runs:
        r.bold = True
    doc.add_paragraph("")

    _add_styled_table(
        doc,
        ["Material", "Color Options", "Quantity", "Notes"],
        [
            [
                "Bambu PLA Tough+ (or Silk / Matte PLA)",
                "Silk Bronze / Matte White / Limestone / Terracotta / Charcoal",
                f"{SLICED_GRAMS_ROUND} ({SLICED_GRAMS})",
                "For 1-Plate Starter Set (Caddy + 2 Coasters); add ~24 g per cloned extra coaster",
            ],
            [
                "Hardware",
                "NONE",
                "0 pcs",
                "Hardware: NONE — zero screws, glue, magnets, or cork pads required",
            ],
        ],
    )
    doc.add_paragraph("")

    h5 = doc.add_heading("Quick 3-Step Print & Gift Guide", level=2)
    for r in h5.runs:
        r.bold = True
    doc.add_paragraph("")

    num_steps = [
        "Open the included 1-Plate Starter Set .3mf in Bambu Studio (or load both STLs directly), choose your favorite Silk Bronze or Matte PLA filament, and print flat on a Textured PEI Plate with supports OFF and brim OFF.",
        "Want a full 4-coaster or 6-coaster gift set? Right-click either coaster in Bambu Studio, select Clone, and print extra coasters on a second plate (or add a single Pause at Z = 3.0 mm for a zero-waste two-tone contrast!).",
        "Let the build plate cool, pop the parts right off, stack your coasters in the fluted caddy with one angled slightly forward for display, and wait for your guests to spot the secret!",
    ]
    for ns in num_steps:
        doc.add_paragraph(ns, style="List Number")
    doc.add_paragraph("")

    h6 = doc.add_heading("Need Tips or Want to Share Your Print?", level=2)
    for r in h6.runs:
        r.bold = True
    doc.add_paragraph("")

    doc.add_paragraph(
        "Grab the easy illustrated Print & Gift Guide PDF right in the Documentation tab, or drop by https://cosplaydad3d.web.app (@CosplayDad3D Builder Support) anytime. "
        "Post a photo of your color combo in the Makes tab — I love seeing how long it takes friends and family to notice!"
    )
    doc.add_paragraph("")
    doc.add_paragraph("--- END COPY ---")

    # SECTION 5
    doc.add_heading("Section 5 — Boost Me Popup & Step 3 Print Profile Answers", level=1)
    _add_styled_table(
        doc,
        ["Field", "Copy-Paste Text"],
        [
            ["Boost Me Title (<= 60 chars)", "Fooled Your Guests? Toss a Boost!"],
            [
                "Boost Me Message",
                "Thanks for printing! Every Boost helps fund test filaments and new free stealth-filigree home decor & prank gifts. Post your filament combo in the Makes tab and tell me how long it took your friends to notice!",
            ],
            ["Step 3 Print Profile File", TMF_NAME],
            ["Step 3 Print Profile Name (<= 50 chars)", PROFILE_NAME],
            ["Step 3 Print Profile Cover Photo", "05_RealLife_3_MatteWhite_BambuPEI_BuildPlate.jpg"],
            [
                "Step 3 Print Profile Description",
                f"Tested on Bambu Lab P2S (0.4 mm nozzle, Textured PEI Plate) using Bambu PLA Tough+ (and shown in Silk Bronze PLA & Matte White PLA). Ready-to-slice 1-Plate Starter Set with 3 separate clickable objects: 1x Fluted 6-Coaster Caddy ({CADDY_DIMS}) + 2x Coasters ({COASTER_DIMS}). Saved at 0.20 mm layer height (0.20 mm initial layer), 3 wall loops, 15% gyroid infill, Supports OFF (100% support-free), and Brim OFF (no brim needed). Uses {SLICED_GRAMS} PLA in {SLICED_TIME}. Clone extra coasters to fill all 6 slots! Fits Bambu Lab A1 Mini at 100% scale by splitting caddy and coasters across plates.",
            ],
        ],
    )

    out_path = mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(out_path)
    # Check IP safety & zero banned jargon in Section 4 description
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    assert_ip_safe(full_txt, out_path.name)
    check_no_jargon(full_txt, out_path.name)
    print(f"[DOCX] Built {out_path.name}")
    return out_path


def update_model_listing_md(mw265_dir: Path) -> None:
    """Update MODEL_LISTING.md to exact Stage 2 ground-truth values synchronized 1:1 with .3mf and DOCX."""
    md = f"""# MW_265 — Stealth Cat Butt Filigree Coasters & Fluted Caddy

- **Model ID:** `MW_265`
- **Series:** Stealth Feline Filigree Collection (Sequel to `MW_19` Cat Butt Christmas Bauble) • Viral / Home Decor (`MW_200–299`)
- **Status:** `Stage 2 Ready (Audited)` — Real Silk Bronze & Matte White print photos ingested, 1-Plate Starter Set `.3mf` 3D Plate Audit PASSED (`0` failures across `1` plate / `3` clickable objects), exact Bambu Studio CLI slice verified (`{SLICED_GRAMS}`, `{SLICED_TIME}`).
- **Designer:** `@CosplayDad3D` (`COSPLAY / DAD 3D` Primary Armorer's Shield recessed flush on both Coaster `24 mm` and Caddy `26 mm` flat bases)
- **Primary Title (`<= 50` chars):** `{TITLES[0]}` (`{len(TITLES[0])}/50`)
- **Category**: {CATEGORY_LIVE}
- **Tags (10)**: {", ".join(TAGS_10)}
- **License & AIGC:** Standard Digital File License • `AIGC = NO` (100% pure-Python analytical 3D SDF parametric CAD — zero Tripo) • `Exclusive Model Program = OFF`

---

## Measured Dimensions & Engineering QA (`Champion R8`)
- **Coaster (`{COASTER_STL}`):** `{COASTER_DIMS}` • `{COASTER_TRIS}` tris • `0/0/0/1` closed • `0.12%` overhangs `>52°` • Solid volume `35.1 cm³`
  - Smooth `56 mm` center mug plateau framed by `26` shoulder-to-shoulder sculpted cat butts with plump rounded 3D cheeks and raised spill rim.
- **Fluted 6-Coaster Caddy (`{CADDY_STL}`):** `{CADDY_DIMS}` • `{CADDY_TRIS}` tris • `0/0/0/1` closed • `0.0%` overhangs `>52°` • Solid volume `117.2 cm³`
  - Holds up to **6 coasters** (`102.4 mm` ID) • `72` crisp architectural vertical flutes • `30` standing cat butts stopping cleanly beside the `20.0 mm` framed front thumb slot.

---

## Print Profile (`06_Bambu_3MF_Profile/{TMF_NAME}`)
- **Printer / Profile:** `Bambu Lab P2S 0.4 nozzle` • `Textured PEI Plate` • `0.20mm Standard @BBL P2S`
- **Exact Saved Settings:** `0.20 mm` layer height (`0.20 mm` initial layer), `3` wall loops, `15%` `gyroid` infill, **Supports: OFF (support-free)**, **Brim: OFF (no brim needed)**
- **Filament Profile Saved:** `Bambu PLA Tough+ @BBL P2S` (`E1:PLA`; works identically in Silk Bronze PLA & Matte White PLA — both photographed!)
- **Plate 1 (1-Plate Starter Set):** `1× Fluted 6-Coaster Caddy + 2× Coasters` (`3` separate clickable objects • **`{SLICED_GRAMS}`** • **`{SLICED_TIME}`** sliced on Bambu Studio CLI). Right-click and **Clone** coasters to print 4 or 6 total!
- **Printer Fit:** Full 1-Plate Starter Set fits `256 × 256 mm` printers (Bambu Lab P2S, X1C, P1S, P1P, A1, H2D, H2S). Fits **Bambu Lab A1 Mini (`180 × 180 mm`) at 100% scale** (`51.60 mm` tall <= `180 mm`) by printing the caddy and coasters on separate plates.

---

## Bill of Materials (BOM)
| Item | Material / Finish | Quantity | Notes |
| :--- | :--- | :--- | :--- |
| **Filament** | Bambu PLA Tough+ (shown in Silk Bronze PLA & Matte White PLA) | `{SLICED_GRAMS_ROUND}` (`{SLICED_GRAMS}`) | 1-Plate Starter Set (Caddy + 2 Coasters); add ~`24 g` per cloned extra coaster; zero AMS required |
| **Hardware** | **NONE** | `0 pcs` | **Hardware: NONE** — zero screws, glue, magnets, or cork pads required |
"""
    (mw265_dir / "MODEL_LISTING.md").write_text(md, encoding="utf-8")
    print("[MD] Updated MODEL_LISTING.md")


def build_instagram_ready(real_photos: dict[str, Path], photos_dir: Path, ig_dir: Path) -> None:
    """Build native 1440x1920 (exact 3:4) Instagram carousel slides + Reel + Post/Ad Instructions DOCX."""
    ig_dir.mkdir(parents=True, exist_ok=True)
    # Clean any stale images so numbering stays strictly unique 01..06
    for old in list(ig_dir.iterdir()):
        if old.is_file():
            old.unlink()

    W, H = 1440, 1920
    theme = cse.CATEGORY_THEMES["shelf_sitters"]

    # Slide 01 — Native 3:4 Hero Cover (Silk Bronze propped coaster + caddy!)
    hero_src = real_photos["real1"]
    bbox_1 = _detect_warm_bronze_bbox(hero_src, pad_px=14)
    spec_ig1 = cse.CoverSpec(
        model_id="MW_265_ig1",
        model_name="Stealth Cat Butt Filigree Coasters & Fluted Caddy",
        category="shelf_sitters",
        layout="top_center",
        src_path=str(hero_src),
        badge_text="FREE 3D PRINT  •  ZERO SUPPORTS",
        title_text="STEALTH CAT BUTT COASTERS",
        sub_text="LOOKS FANCY FROM AFAR  •  WAIT TILL YOU LOOK CLOSER",
        bottom_pills=["6-SLOT FLUTED CADDY", "1 PLATE • NO AMS"],
        auto_fit_hero_height=True,
        app_target_hero_height_frac=0.72,
        hero_bbox_override=bbox_1,
        app_hero_x_center=0.50,
        app_hero_y_center=0.57,
        hero_margin_frac=0.025,
        compact_header=True,
        rim_direction="both",
        rim_strength=0.18,
        bg_tint_rgb=(18, 12, 8),
        bg_glow_rgb=theme.pill_bg,
        bg_glow_center=(0.50, 0.56),
        bg_glow_strength=0.22,
        scrim_opacity=0.84,
        scrim_frac=0.25,
        contrast=1.06,
        saturation=1.06,
        brightness=1.02,
        suppress_neutral_turntable_felt=True,
    )
    cse.render_cover(spec_ig1, size=(W, H)).save(ig_dir / "01_IG_Hero_3x4.jpg", quality=95)

    # Slide 02 — Macro Reveal ("LOOK CLOSER!" — separated bronze set zoomed to highlight plump cat butts!)
    sep_src = real_photos["real4"]
    bbox_4 = _detect_warm_bronze_bbox(sep_src, pad_px=14)
    spec_ig2 = cse.CoverSpec(
        model_id="MW_265_ig2",
        model_name="Stealth Cat Butt Macro Reveal",
        category="shelf_sitters",
        layout="top_center",
        src_path=str(sep_src),
        badge_text="SWIPE FOR THE SECRET",
        title_text="56 TINY CAT BUTTS HIDING IN PLAIN SIGHT",
        sub_text="26 ON EVERY COASTER  •  30 AROUND THE FLUTED CADDY",
        bottom_pills=["56mm FLAT MUG BASE", "ZERO WOBBLE"],
        auto_fit_hero_height=True,
        app_target_hero_height_frac=0.62,
        hero_bbox_override=bbox_4,
        app_hero_x_center=0.50,
        app_hero_y_center=0.57,
        hero_margin_frac=0.025,
        compact_header=True,
        rim_direction="left",
        rim_strength=0.16,
        bg_tint_rgb=(18, 12, 8),
        bg_glow_rgb=theme.pill_bg,
        bg_glow_center=(0.50, 0.57),
        bg_glow_strength=0.18,
        scrim_opacity=0.84,
        scrim_frac=0.26,
        contrast=1.06,
        saturation=1.05,
        brightness=1.02,
        suppress_neutral_turntable_felt=True,
    )
    cse.render_cover(spec_ig2, size=(W, H)).save(ig_dir / "02_IG_LookCloser_CatButtReveal_3x4.jpg", quality=95)

    # Slide 03 — Two Colorways & Bambu PEI Build Plate (Silk Bronze top, Matte White PEI bottom)
    s3 = Image.new("RGB", (W, H), (18, 12, 8))
    d3 = ImageDraw.Draw(s3)
    f_b = cse.load_din(34, 700, 86)
    f_t = cse.load_din(86, 700, 84)
    f_s = cse.load_din(38, 700, 86)
    f_tag = cse.load_din(30, 700, 86)

    b3 = "NO SUPPORTS • NO GLUE • NO AMS"
    bb3 = f_b.getbbox(b3)
    pw3, ph3 = (bb3[2] - bb3[0]) + 48, (bb3[3] - bb3[1]) + 18
    d3.rounded_rectangle([(W - pw3) // 2, 58, (W + pw3) // 2, 58 + ph3], radius=ph3 // 2, fill=theme.pill_bg)
    d3.text(((W - (bb3[2] - bb3[0])) // 2 - bb3[0], 67 - bb3[1]), b3, font=f_b, fill=theme.pill_fg)

    t3 = "1-PLATE STARTER SET"
    tb3 = f_t.getbbox(t3)
    d3.text(((W - (tb3[2] - tb3[0])) // 2 - tb3[0], 132 - tb3[1]), t3, font=f_t, fill=(250, 252, 255))

    sub3 = "1x CADDY + 2x COASTERS • ~140g PLA • 6h 28m"
    sb3 = f_s.getbbox(sub3)
    d3.text(((W - (sb3[2] - sb3[0])) // 2 - sb3[0], 234 - sb3[1]), sub3, font=f_s, fill=theme.subtitle_rgb)

    box_w, box_h = W - 112, 740
    top_im = cse.fit_crop(Image.open(real_photos["real2"]).convert("RGB"), box_w, box_h, focus_xy=(0.50, 0.52), zoom=1.06)
    bot_im = cse.fit_crop(ImageOps.exif_transpose(Image.open(real_photos["real3"])).convert("RGB"), box_w, box_h, focus_xy=(0.50, 0.35), zoom=1.0)
    s3.paste(top_im, (56, 320))
    d3.rectangle([56, 320, 56 + box_w - 1, 320 + box_h - 1], outline=theme.pill_bg, width=4)
    s3.paste(bot_im, (56, 1106))
    d3.rectangle([56, 1106, 56 + box_w - 1, 1106 + box_h - 1], outline=theme.pill_bg, width=4)

    for y_box, txt in [(320 + box_h - 68, "METALLIC SILK BRONZE PLA — 50° FLUTING DETAIL"), (1106 + box_h - 68, "MATTE WHITE PLA — FRESH OFF BAMBU TEXTURED PEI PLATE")]:
        lb = f_tag.getbbox(txt)
        lw, lh = (lb[2] - lb[0]) + 32, (lb[3] - lb[1]) + 16
        d3.rounded_rectangle([78, y_box, 78 + lw, y_box + lh], radius=lh // 2, fill=(16, 11, 8), outline=theme.pill_bg, width=2)
        d3.text((94 - lb[0], y_box + 8 - lb[1]), txt, font=f_tag, fill=(250, 252, 255))
    s3.save(ig_dir / "03_IG_TwoColorways_SupportFree_3x4.jpg", quality=95)

    # Slide 04 — Caddy Thumb Slot + Holds 6 + Zero-Waste Two-Tone Trick
    s4_raw = real_photos["real5"]
    bbox_5 = _detect_warm_bronze_bbox(s4_raw, pad_px=14)
    spec_ig4 = cse.CoverSpec(
        model_id="MW_265_ig4",
        model_name="Holds 6 Coasters & Two-Tone Pause Tip",
        category="shelf_sitters",
        layout="top_center",
        src_path=str(s4_raw),
        badge_text="PRO TIP: ZERO-WASTE TWO-TONE",
        title_text="HOLDS 6 COASTERS + PAUSE AT Z=3mm",
        sub_text="72 ARCHITECTURAL FLUTES  •  FITS A1 MINI AT 100%",
        bottom_pills=["0.20mm • 3 WALLS • 15% GYROID", "SUPPORTS OFF • BRIM OFF"],
        auto_fit_hero_height=True,
        app_target_hero_height_frac=0.60,
        hero_bbox_override=bbox_5,
        app_hero_x_center=0.50,
        app_hero_y_center=0.58,
        hero_margin_frac=0.025,
        compact_header=True,
        rim_direction="right",
        rim_strength=0.16,
        bg_tint_rgb=(18, 12, 8),
        bg_glow_rgb=theme.pill_bg,
        bg_glow_center=(0.50, 0.58),
        bg_glow_strength=0.20,
        scrim_opacity=0.86,
        scrim_frac=0.27,
        contrast=1.06,
        saturation=1.05,
        brightness=1.02,
        suppress_neutral_turntable_felt=True,
    )
    cse.render_cover(spec_ig4, size=(W, H)).save(ig_dir / "04_IG_HoldsSix_TwoToneTip_3x4.jpg", quality=95)

    # Slide 05 — @CosplayDad3D MakerWorld Free Download CTA End-Card (1440x1920 3:4)
    s5 = Image.new("RGB", (W, H), (16, 11, 8))
    d5 = ImageDraw.Draw(s5)
    # Soft backlit circular hero preview in upper-middle
    hero_thumb, _ = cse.frame_hero_to_height_frac(
        Image.open(hero_src).convert("RGB"),
        W,
        920,
        hero_bbox=bbox_1,
        target_height_frac=0.86,
        hero_x_center=0.50,
        hero_y_center=0.50,
        margin_frac=0.04,
        bg_rgb=(16, 11, 8),
        suppress_neutral_felt=True,
    )
    # Feather top & bottom borders smoothly into dark backdrop so zero horizontal rectangle seam shows
    hero_thumb = cse.apply_directional_scrim(hero_thumb, "top", frac=0.16, opacity=1.0, dark_rgb=(16, 11, 8))
    hero_thumb = cse.apply_directional_scrim(hero_thumb, "bottom", frac=0.22, opacity=1.0, dark_rgb=(16, 11, 8))
    s5.paste(hero_thumb, (0, 290))
    d5 = ImageDraw.Draw(s5)

    f_cta_b = cse.load_din(38, 700, 86)
    f_cta_t = cse.load_din(116, 700, 84)
    f_cta_h = cse.load_din(56, 700, 85)
    f_cta_p = cse.load_din(44, 700, 86)

    top_b = "FREE STL + 1-PLATE .3MF + PDF GUIDE"
    tb = f_cta_b.getbbox(top_b)
    tpw, tph = (tb[2] - tb[0]) + 56, (tb[3] - tb[1]) + 22
    d5.rounded_rectangle([(W - tpw) // 2, 76, (W + tpw) // 2, 76 + tph], radius=tph // 2, fill=theme.pill_bg)
    d5.text(((W - (tb[2] - tb[0])) // 2 - tb[0], 87 - tb[1]), top_b, font=f_cta_b, fill=theme.pill_fg)

    cta1 = f'COMMENT "{DM_KEYWORD}"'
    c1b = f_cta_t.getbbox(cta1)
    d5.text(((W - (c1b[2] - c1b[0])) // 2 - c1b[0], 1255 - c1b[1]), cta1, font=f_cta_t, fill=(250, 252, 255))

    cta2 = "FOR THE FREE MAKERWORLD LINK!"
    c2b = f_cta_h.getbbox(cta2)
    d5.text(((W - (c2b[2] - c2b[0])) // 2 - c2b[0], 1405 - c2b[1]), cta2, font=f_cta_h, fill=theme.subtitle_rgb)

    cta3 = "OR SEARCH @COSPLAYDAD3D ON MAKERWORLD"
    c3b = f_cta_p.getbbox(cta3)
    d5.text(((W - (c3b[2] - c3b[0])) // 2 - c3b[0], 1520 - c3b[1]), cta3, font=f_cta_p, fill=(230, 236, 242))

    # Bottom handle pill
    hp = "@COSPLAYDAD3D  •  SAVE FOR YOUR NEXT PRINT!"
    hpb = f_cta_b.getbbox(hp)
    hpw, hph = (hpb[2] - hpb[0]) + 60, (hpb[3] - hpb[1]) + 24
    d5.rounded_rectangle([(W - hpw) // 2, 1660, (W + hpw) // 2, 1660 + hph], radius=hph // 2, fill=(26, 18, 12), outline=theme.pill_bg, width=4)
    d5.text(((W - (hpb[2] - hpb[0])) // 2 - hpb[0], 1672 - hpb[1]), hp, font=f_cta_b, fill=theme.pill_bg)
    s5.save(ig_dir / "05_IG_MakerWorld_CTA_3x4.jpg", quality=95)

    # Slide 06 — Clean 360 Reel MP4
    ig_vid_src = photos_dir / "20261226_220421_NEW0021_video_new0021_360_spin_4x5_IG.mp4"
    assert ig_vid_src.exists()
    shutil.copy2(ig_vid_src, ig_dir / "06_IG_Reel_Full360_Turnaround.mp4")

    # Instagram Instructions DOCX
    idoc = docx.Document()
    idoc.add_heading("MW_265 — Instagram Carousel, Reel & Meta Ads Playbook", level=0)
    idoc.add_paragraph(
        f"Model: {TITLES[0]}  |  DM Keyword: {DM_KEYWORD}  |  All Carousel Slides: Native 1440x1920 (3:4 Vertical)"
    )

    idoc.add_heading("1. Carousel Slide Upload Order (Instagram_Ready/)", level=1)
    _add_styled_table(
        idoc,
        ["Slide", "Exact File", "Purpose"],
        [
            ["Slide 1 (Hook)", "01_IG_Hero_3x4.jpg", "Silk Bronze propped hero — looks classy at first glance!"],
            ["Slide 2 (Reveal)", "02_IG_LookCloser_CatButtReveal_3x4.jpg", "Close-up reveal: 26 cat butts per coaster + 30 on the caddy"],
            ["Slide 3 (Proof)", "03_IG_TwoColorways_SupportFree_3x4.jpg", "Silk Bronze + Matte White on Bambu Textured PEI (140 g, 6h 28m)"],
            ["Slide 4 (Tip)", "04_IG_HoldsSix_TwoToneTip_3x4.jpg", "Holds 6 coasters, fits A1 Mini at 100%, pause at Z=3.0 mm for 2-tone"],
            ["Slide 5 (CTA)", "05_IG_MakerWorld_CTA_3x4.jpg", f'Comment "{DM_KEYWORD}" / @CosplayDad3D MakerWorld CTA'],
            ["Bonus Reel", "06_IG_Reel_Full360_Turnaround.mp4", "Full 360 turntable reveal clip (post as standalone Reel 24–48h later)"],
        ],
    )

    idoc.add_heading("2. Copy-Paste Organic Caption", level=1)
    idoc.add_paragraph("--- START COPY ---")
    idoc.add_paragraph(
        "From across the room, it looks like fancy boutique fluted home decor...\n\n"
        "Swipe to Slide 2 and look a little closer.\n\n"
        "Meet the Stealth Cat Butt Filigree Coasters & Fluted 6-Coaster Caddy — sequel to my viral Cat Butt Christmas Bauble! "
        "26 plump sculpted cat butts around every 100 mm coaster, 30 standing around the matching fluted holder, and a smooth 56 mm flat center pad so mugs never wobble.\n\n"
        "- 100% support-free, zero brim, zero glue, zero hardware\n"
        f"- 1-Plate Starter Set (Caddy + 2 Coasters) = {SLICED_GRAMS} PLA in {SLICED_TIME} (0.20 mm layer height, 3 wall loops, 15% gyroid infill on Bambu Lab P2S Textured PEI Plate)\n"
        "- Clone extra coasters to fill all 6 slots (or pause at Z = 3.0 mm for a zero-waste two-tone print!)\n"
        "- Fits Bambu Lab A1 Mini at 100% scale by splitting onto 2 plates\n\n"
        f'Comment "{DM_KEYWORD}" below and I will send you the FREE MakerWorld download link (or tap the link in bio @CosplayDad3D)!\n\n'
        "Save this for your next gag gift print and tag the cat lover who needs these on their coffee table.\n\n"
        "#3dprinting #3dprinted #makerworld #catlover #catbutt #funnygifts #gaggift #coasters #homedecor #bambulab #cosplaydad3d"
    )
    idoc.add_paragraph("--- END COPY ---")

    idoc.add_heading("3. Story Sticker, ManyChat DM & Desktop Meta Ads Manager ($5/Day)", level=1)
    _add_styled_table(
        idoc,
        ["Channel", "Exact Setup"],
        [
            ["ManyChat / Comment-to-DM Trigger", f'Keyword: "{DM_KEYWORD}" -> Auto-reply: "Here is the free STL + 1-plate .3mf! [PASTE_LIVE_MAKERWORLD_URL_HERE] — Tip: tap Collect/Save on MakerWorld so it is waiting in Bambu Studio on your PC!"'],
            ["Instagram Story Link Sticker", "URL: [PASTE_LIVE_MAKERWORLD_URL_HERE]  |  Sticker Text: FREE CAT BUTT COASTERS"],
            ["Desktop Meta Ads Manager ($5/day)", "Run ONLY from PC Meta Ads Manager (avoids 30% iOS Boost fee!). Objective: Traffic -> Website URL [PASTE_LIVE_MAKERWORLD_URL_HERE], CTA: Learn More. Audience: Interest = 3D Printing AND (Cats OR Funny Gifts / Home Decor)."],
        ],
    )

    idoc_path = ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    idoc.save(idoc_path)
    assert_ip_safe("\n".join(p.text for p in idoc.paragraphs), idoc_path.name)
    print(f"[IG] Built 5 exact 3:4 slides + Reel + {idoc_path.name}")


def build_bespoke_facebook_brag_guide(fb_dir: Path) -> None:
    """Replace generic holiday_gag boilerplate with 100% coaster-accurate, 1:1 .3mf-synced, zero-URL-in-body Brag Guide."""
    fb_dir.mkdir(parents=True, exist_ok=True)
    media_files = sorted(p.name for p in fb_dir.iterdir() if p.is_file() and p.name.startswith("0") and not p.name.endswith(".docx"))
    doc = docx.Document()
    doc.add_heading("MW_265 — Facebook Groups & Reddit Community Brag Guide", level=0)
    doc.add_paragraph(
        f"Status: STAGE 2 COMPLETE (Clean Real Print Photos & Video Staged)  |  MakerWorld Search Title: \"{TITLES[0]}\""
    )
    doc.add_paragraph(f"Clean Un-Annotated Media in This Folder: {', '.join(media_files)}")

    doc.add_heading("Section 1 — Smart Target Group & Subreddit Routing Table", level=1)
    _add_styled_table(
        doc,
        ["Community Type", "Recommended Groups / Subreddits", "Copy Variant to Use"],
        [
            ["Bambu Lab & 3D Printing Groups", "Bambu Lab P1S/X1C/A1/P2S Owners, Bambu Lab Official Community, 3D Printing Makers", "Variant A (URL-free post + MakerWorld 1st Comment)"],
            ["Cat Lovers, Funny Home Decor & Gag Gifts", "Crazy Cat People, Quirky Home Decor, Funny Gifts & Pranks, Crafty Cat Lovers", "Variant B (URL-free post + IG & MakerWorld 1st Comment)"],
            ["Strict No-Link Groups & Reddit", "r/3Dprinting, r/BambuLab, r/functionalprint, r/cats, strict no-link FB groups", "Variant C (100% link-free post & comments)"],
        ],
    )

    doc.add_heading("Section 2 — Anti-Throttle Manual Posting Checklist", level=1)
    checklist = [
        "Upload ONLY the clean un-annotated files in this folder (01_FB_Hero_RealPrint.jpg, 02_FB_Bambu_PEI_BuildPlate.jpg, 03_FB_Context_Or_WIP_Detail.jpg, and optional 04_FB_Clean_Video.mp4) — NEVER upload covers or text infographics to groups.",
        "NEVER put any URL or domain in the main Facebook post body — Meta severely throttles outbound links.",
        "Immediately after publishing Variant A or B, drop the matching 1ST COMMENT BLOCK right underneath your post.",
        "Space posts naturally (2-3 groups per day max) and reply genuinely to comments.",
    ]
    for item in checklist:
        doc.add_paragraph(item, style="List Number")

    doc.add_heading("Section 3 — Three Ready-to-Paste Copy Variants (Zero URLs in Main Post Bodies)", level=1)

    # Variant A
    doc.add_heading("Variant A — Bambu Lab & 3D Printing Groups (Goal: MakerWorld Downloads & Boosts)", level=2)
    doc.add_paragraph("VARIANT A — MAIN POST BODY (ZERO URLS):")
    doc.add_paragraph("--- START COPY ---")
    var_a = (
        "Designed a stealth home-decor prank set and just finished test-printing it in Metallic Silk Bronze PLA and Matte White PLA on the Bambu Textured PEI Plate! "
        "From across the coffee table it looks like fancy architectural fluted coasters with scalloped filigree trim — until your guests lift their mug and realize every single scallop is a tiny sculpted cat butt.\n\n"
        "Quick bench & slicer specs from the included 1-plate starter profile (Bambu Lab P2S):\n"
        f"- 1-Plate Starter Set: 1x Fluted 6-Coaster Caddy ({CADDY_DIMS}) + 2x Coasters ({COASTER_DIMS})\n"
        f"- Exact Settings: 0.20 mm layer height (0.20 mm initial layer), 3 wall loops, 15% gyroid infill, Supports OFF (100% support-free), Brim OFF\n"
        f"- Time & Weight: {SLICED_GRAMS} PLA in {SLICED_TIME} — zero screws, glue, cork, or AMS required\n"
        "- Want 4 or 6 coasters? Right-click a coaster and hit Clone! Fits Bambu Lab A1 Mini at 100% scale on separate plates.\n\n"
        "Dropped the free MakerWorld STL + Bambu .3mf profile link in the first comment if anyone wants to prank their favorite cat lover!"
    )
    doc.add_paragraph(var_a)
    doc.add_paragraph("--- END COPY ---")

    doc.add_paragraph("VARIANT A — 1ST COMMENT BLOCK (PASTE RIGHT BELOW YOUR POST):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Free STL + 1-Plate Bambu Studio .3mf Print Profile on MakerWorld:\n"
        "[PASTE_LIVE_MAKERWORLD_URL_HERE]\n\n"
        "Scrolling on your phone? Tap Collect / Save on MakerWorld so it's waiting in Bambu Studio when you sit down at your PC!"
    )
    doc.add_paragraph("--- END COPY ---")

    # Variant B
    doc.add_heading("Variant B — Cat Lovers, Quirky Decor & Gag Gift Groups (Goal: IG Follows + Downloads)", level=2)
    doc.add_paragraph("VARIANT B — MAIN POST BODY (ZERO URLS):")
    doc.add_paragraph("--- START COPY ---")
    var_b = (
        "From five feet away: classy antique-bronze fluted coasters with a matching holder for the coffee table.\n"
        "From one foot away: 26 plump little cat butts around every coaster and 30 more wrapping the caddy!\n\n"
        "I designed these as the everyday coffee-table sequel to my Cat Butt Christmas Bauble. "
        "The smooth 56 mm center pad keeps mugs rock-steady with zero wobble, the fluted holder stacks up to 6 coasters cleanly, and the whole starter set prints support-free in one go in Metallic Silk Bronze or Matte White PLA.\n\n"
        "Posted the full 360 reveal video on my IG (@cosplaydad3d) and dropped the free 3D print file link in the first comment!"
    )
    doc.add_paragraph(var_b)
    doc.add_paragraph("--- END COPY ---")

    doc.add_paragraph("VARIANT B — 1ST COMMENT BLOCK (IG LINK FIRST + MAKERWORLD SECOND):")
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Full 360 reveal & more builds on Instagram (@cosplaydad3d):\n"
        "https://www.instagram.com/cosplaydad3d/\n\n"
        "Free 3D Print Files + Bambu .3mf Profile on MakerWorld:\n"
        "[PASTE_LIVE_MAKERWORLD_URL_HERE]\n"
        "(Tip: If you're on mobile, tap Collect / Save on MakerWorld so it's ready in Bambu Studio on your PC!)"
    )
    doc.add_paragraph("--- END COPY ---")

    # Variant C
    doc.add_heading("Variant C — Strict No-Link Groups & Reddit (100% Link-Free Post & Comments)", level=2)
    doc.add_paragraph("VARIANT C — MAIN POST BODY (ZERO URLS ANYWHERE):")
    doc.add_paragraph("--- START COPY ---")
    var_c = (
        "My newest stealth coffee-table print: upscale fluted filigree coasters & matching 6-slot caddy that look completely innocent from across the room — until someone puts their mug down and spots the 26 sculpted cat butts circling every coaster.\n\n"
        f"Printed completely support-free on a Bambu Lab P2S Textured PEI Plate at 0.20 mm layer height, 3 wall loops, 15% gyroid infill, zero brim ({SLICED_GRAMS} PLA / {SLICED_TIME} for the caddy + 2 starter coasters, shown in Silk Bronze PLA and Matte White PLA). "
        "Also works great with a single filament pause at Z = 3.0 mm for zero-waste two-tone contrast!\n\n"
        f"Uploaded free on MakerWorld under @CosplayDad3D (search \"{TITLES[0]}\") if anyone wants to print a set for a cat lover!"
    )
    doc.add_paragraph(var_c)
    doc.add_paragraph("--- END COPY ---")

    # Verify zero URLs in all 3 main post bodies!
    import re
    url_re = re.compile(r"(https?://|www\.|makerworld\.com|instagram\.com|facebook\.com)", re.I)
    for lbl, txt in [("Variant A", var_a), ("Variant B", var_b), ("Variant C", var_c)]:
        assert not url_re.search(txt), f"URL leak in {lbl} main post body!"
        assert_ip_safe(txt, f"FB {lbl}")

    out_fb = fb_dir / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    doc.save(out_fb)
    print(f"[FB] Wrote bespoke 1:1 coaster-accurate {out_fb.name}")


def build_120px_sibling_grid(drv: Path, mw265_dir: Path) -> Path:
    """Build exact 120px MakerWorld profile grid placing MW_265 alongside category siblings."""
    mw_root = drv / "04_MakerWorld_Models"
    siblings = [
        ("MW_265", "Cat Butt Coasters", mw265_dir / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
        ("MW_19", "Cat Butt Bauble", mw_root / "MW_19_Cat_Butt_Christmas_Ornament_Bauble" / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
        ("MW_83", "Basset Sitter", mw_root / "MW_83_Floppy_Eared_Basset_Hound_Pup" / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
        ("MW_85", "Little Owl Sitter", mw_root / "MW_85_Perched_Shelf_Edge_Little_Owl" / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
        ("MW_258", "Lint Slayer Sword", mw_root / "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick" / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
        ("MW_259", "FlexiWave Trio", mw_root / "MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget" / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
        ("MW_262", "Wristband Tool", mw_root / "MW_262_Festival_Wristband_Keepsake_Remover" / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
        ("MW_263", "Digital Cash Card", mw_root / "MW_263_Customizable_Digital_Cash_Gift_Card" / "MakerWorld_Ready" / "01_Cover_Web_4x3_2400x1800.jpg"),
    ]
    items = [{"model_id": mid, "short_name": name, "after_path": str(p)} for mid, name, p in siblings if p.exists()]
    out = mw265_dir / "_audit_120px_sibling_grid.jpg"
    cse.build_catalog_grid_120px(items, out, title="120px MAKERWORLD CATALOG TEST — MW_265 vs. SIBLINGS", cols=4, thumb_w=120)
    print(f"[Audit] Built 120px sibling grid -> {out.name}")
    return out


def main() -> None:
    drv = find_drive_root()
    ws = find_workspace_root()
    mw265 = drv / "04_MakerWorld_Models" / MODEL_FOLDER
    photos_dir = mw265 / "07_Real_Print_Photos"
    stls_dir = mw265 / "05_Final_STL_Under500k"
    tmf_dir = mw265 / "06_Bambu_3MF_Profile"
    guide_dir = mw265 / "08_Build_Guide"
    mwr_dir = mw265 / "MakerWorld_Ready"
    ig_dir = mw265 / "Instagram_Ready"
    registry_path = drv / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"

    mwr_dir.mkdir(parents=True, exist_ok=True)
    # Clean MakerWorld_Ready so zero stale files remain
    for old in list(mwr_dir.iterdir()):
        if old.is_file():
            old.unlink()

    # 1. Stage raw STLs & audited .3mf directly into MakerWorld_Ready/
    shutil.copy2(stls_dir / COASTER_STL, mwr_dir / COASTER_STL)
    shutil.copy2(stls_dir / CADDY_STL, mwr_dir / CADDY_STL)
    shutil.copy2(tmf_dir / TMF_NAME, mwr_dir / TMF_NAME)

    # 2. Covers (Cover System v2.0, Warm Amber, right_split)
    build_covers(photos_dir, mwr_dir, registry_path)

    # 3. 5 Clean Un-Annotated Real-Life Photos (5 distinct angles + 2 colorways)
    real_photos = stage_real_life_photos(photos_dir, mwr_dir)

    # 4. Gallery Story Slides + Looping 360 GIF
    build_callout_slide(real_photos["real4"], mwr_dir / "06_Gallery_1_Feature_Callouts_4x3.jpg")
    build_multiangle_slide(real_photos, mwr_dir / "07_Gallery_2_MultiAngle_TwoColorways_RealPrint_4x3.jpg")
    build_360_gif(
        photos_dir / "20261226_220421_NEW0021_video_new0021_360_spin_4x3_MW.mp4",
        mwr_dir / "08_Gallery_3_Full360_Turnaround.gif",
        mwr_dir / "08b_Full360_Turnaround_4x3.mp4",
    )
    build_cad_preview_slide(mw265, mwr_dir / "09_Gallery_4_CAD_Preview_And_Plate_4x3.jpg")

    # 5. Beginner-Friendly Illustrated PDF Print & Gift Guide
    build_beginner_pdf_guide(
        real_photos,
        guide_dir / "10_DOC_Easy_Print_And_Gift_Guide.pdf",
        mwr_dir / "10_DOC_Easy_Print_And_Gift_Guide.pdf",
    )

    # 6. Upload Answers DOCX & MODEL_LISTING.md
    build_upload_answers_docx(mwr_dir)
    update_model_listing_md(mw265)

    # 7. Companion Native 3:4 Instagram_Ready/
    build_instagram_ready(real_photos, photos_dir, ig_dir)

    # 8. Companion Facebook_And_Community_Ready/ (Clean un-annotated media + bespoke 1:1 coaster-accurate brag guide)
    fb_script = ws / "scripts" / "build_facebook_community_ready.py"
    subprocess.run([sys.executable, str(fb_script), "MW_265", "--archetype", "holiday_gag"], check=True)
    # Upgrade FB Slot 3 to the genuinely distinct separated flat-lay real photo (instead of near-hero angle)
    shutil.copy2(real_photos["real4"], mw265 / "Facebook_And_Community_Ready" / "03_FB_Context_Or_WIP_Detail.jpg")
    build_bespoke_facebook_brag_guide(mw265 / "Facebook_And_Community_Ready")

    # 9. Build 120px Sibling Catalog Grid so we visually verify sibling separation at 120px
    build_120px_sibling_grid(drv, mw265)

    print("\n[DONE] Built complete Three-Folder MW_265 package!")


if __name__ == "__main__":
    main()
