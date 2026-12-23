#!/usr/bin/env python3
"""
MW_258 — Lint Slayer Fantasy Sword Charging-Port Pick Kit
Complete Stage-2 Three-Folder MakerWorld, Instagram (3:4), & Facebook Package Builder
=====================================================================================
Outputs:
  1. MakerWorld_Ready/
       - 00_MAKERWORLD_UPLOAD_ANSWERS.docx
       - 01_Cover_Web_4x3_2400x1800.jpg          (Cover System v2.0, mini_utility Emerald, lifestyle_context)
       - 01b_Cover_Web_All4Quotes_4x3_2400x1800.jpg (Alternate 4-quote macro Web cover)
       - 02_Cover_App_3x4_1800x2400.jpg          (Cover System v2.0 mobile 3:4 cover)
       - 03_RealLife_1_InUse_PortCleaning_4x3.jpg          (Clean un-annotated action shot)
       - 04_RealLife_2_Phone_And_Sheathed_Sword_4x3.jpg    (Clean un-annotated phone scale + scabbard)
       - 04b_RealLife_3_All4Swords_EmberStage_4x3.jpg      (Clean un-annotated full 8-piece studio set)
       - 04c_RealLife_4_All4EmbossedQuotes_4x3.jpg         (Clean un-annotated 4-quote close-up)
       - 05_RealLife_5_BuildPlate_BambuPEI_4x3.jpg         (Clean un-annotated PEI plate + Step 3 cover)
       - 06_Gallery_1_Feature_Callouts_4x3.jpg             (Radial non-crossing Emerald callout diagram)
       - 07_Gallery_2_Action_And_Scabbard_Demo_4x3.jpg     (3-step real-photo action strip)
       - 08_Gallery_3_All4Designs_CAD_Render_4x3.jpg       (Labeled CAD render showcase)
       - 09_Gallery_4_5Plate_Bambu_Layout_CAD_4x3.jpg      (Labeled CAD 5-plate Bambu Studio layout)
       - 10_RealLife_LintPicking_Demo_4x3.gif              (< 10 MB real-life looping lint-picking GIF!)
       - 11_DOC_Quick_Print_And_Use_Guide.pdf              (2-page plain-English beginner PDF guide)
       - MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick.3mf
       - All 5 STL files from 05_Final_STL_Under500k/
  2. Instagram_Ready/ (EXACT 1440x1920 3:4 vertical slides + Reel MP4 + Instructions DOCX)
  3. Facebook_And_Community_Ready/ (Clean un-annotated real photos + text-free video + synced Brag Guide)
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Sequence

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.publishing.ip_and_seo import assert_ip_safe

MODEL_FOLDER = "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick"
TMF_NAME = "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick.3mf"
CATEGORY_LIVE = "Household > Other House Models"

TAGS_10 = [
    "phone port cleaner",
    "usb c cleaner",
    "lint picker",
    "charging port",
    "keychain tool",
    "fantasy sword",
    "edc tool",
    "no supports",
    "practical print",
    "funny gift",
]
assert len(TAGS_10) == 10

TITLES = [
    "Lint Slayer Fantasy Sword Charging Port Pick Kit",  # 48/50
    "Fantasy Sword USB-C & Phone Port Lint Cleaner",     # 45/50
    "Mini Greatsword Phone Port Lint Pick + Scabbard",   # 47/50
]
for _t in TITLES:
    assert len(_t) <= 50, f"Title exceeds 50 chars: {_t}"

PROFILE_NAME = "5-Plate Full Pack & Solo Picks (0.16mm No Support)"
assert len(PROFILE_NAME) <= 50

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


def _add_styled_table(
    doc: docx.Document, headers: Sequence[str], rows: Sequence[Sequence[str]]
) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        _set_cell_bg(cell, "14382A")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        r.font.size = Pt(10)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            if r_idx % 2 == 1:
                _set_cell_bg(cell, "F3F7F5")
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(10)


def _gentle_highlight_rolloff(im: Image.Image) -> Image.Image:
    """Pull slightly hot specular highlights on white PLA so embossed text stays crisp."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    over = np.clip((lum - 185.0) / 70.0, 0.0, 1.0)
    scale = 1.0 - 0.08 * over
    out = np.clip(arr * scale[:, :, None], 0, 255).astype(np.uint8)
    res = Image.fromarray(out, mode="RGB")
    res = ImageEnhance.Contrast(res).enhance(1.05)
    res = res.filter(ImageFilter.UnsharpMask(radius=1.1, percent=36, threshold=3))
    return res


def _save_clean_4x3(src: Path, dst: Path, crop_box_frac: tuple[float, float, float, float] | None = None) -> None:
    """Save an un-annotated, upright 2400x1800 4:3 genuine real photo."""
    with Image.open(src) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
    w, h = im.size
    if crop_box_frac is not None:
        x0, y0, x1, y1 = crop_box_frac
        im = im.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    # Fit 4:3 cleanly without stretching
    cw, ch = im.size
    target_r = 4.0 / 3.0
    cur_r = cw / ch
    if cur_r > target_r + 0.002:
        nw = int(round(ch * target_r))
        lx = (cw - nw) // 2
        im = im.crop((lx, 0, lx + nw, ch))
    elif cur_r < target_r - 0.002:
        nh = int(round(cw / target_r))
        ty = (ch - nh) // 2
        im = im.crop((0, ty, cw, ty + nh))
    im = im.resize((2400, 1800), Image.Resampling.LANCZOS)
    im = _gentle_highlight_rolloff(im)
    im.save(dst, "JPEG", quality=95, optimize=True)


def make_lint_picking_gif(mp4_path: Path, out_gif: Path, start_s: float = 5.2, duration_s: float = 5.4) -> None:
    """Create a punchy < 10 MB looping real-life MakerWorld GIF of charging-port lint picking."""
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "palette.png"
        # Trim the clean steady port-cleaning arc, gently crop out far top-left dark stand
        vf_base = "crop=iw*0.92:ih*0.92:iw*0.06:ih*0.06,fps=14,scale=640:480:flags=lanczos"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{start_s:.2f}",
                "-t",
                f"{duration_s:.2f}",
                "-i",
                str(mp4_path),
                "-vf",
                f"{vf_base},palettegen=max_colors=192:stats_mode=diff",
                str(pal),
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{start_s:.2f}",
                "-t",
                f"{duration_s:.2f}",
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
    print(f"[GIF] Built {out_gif.name} ({mb:.2f} MB, {duration_s:.1f}s loop from {start_s:.1f}s)")
    assert mb < 12.0, f"GIF too large for MakerWorld ({mb:.2f} MB)"


def build_covers_and_ig_hero(photos_dir: Path, mwr_dir: Path, ig_dir: Path, registry_path: Path) -> None:
    inuse_src = photos_dir / "12_DemoFrame_InUse_PortLintCleaning_4x3.jpg"
    quotes_src = photos_dir / "07_iPhone_OffPlate_CloseUp_4EmbossedQuotes_IMG_5917.jpg"
    sheathed_src = photos_dir / "11_DemoFrame_Phone_And_Sheathed_Sword_4x3.jpg"
    assert inuse_src.exists() and quotes_src.exists() and sheathed_src.exists()

    theme = cse.CATEGORY_THEMES["mini_utility"]  # Emerald Green #14CA76

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)

        # Clean crop of 12_InUse_Cleaning (removes far top-left dark plastic stand so phone + hand + sword dominate!)
        with Image.open(inuse_src) as raw:
            im_u = _gentle_highlight_rolloff(ImageOps.exif_transpose(raw))
        uw, uh = im_u.size
        c_inuse = im_u.crop((int(uw * 0.04), int(uh * 0.14), int(uw * 0.99), int(uh * 0.96)))
        c_inuse_path = td_p / "clean_inuse.jpg"
        c_inuse.save(c_inuse_path, quality=96)

        # Clean horizontal view of 07_iPhone_Quotes padded gently on sides so ALL 4 hilts have full headroom!
        with Image.open(quotes_src) as raw:
            im_q = _gentle_highlight_rolloff(ImageOps.exif_transpose(raw))
        qw, qh = im_q.size
        c_quotes_43_raw = im_q.crop((0, int(qh * 0.21), qw, int(qh * 0.96)))
        c_quotes_43 = cse.pad_studio_asymmetric(c_quotes_43_raw, top_frac=0.04, bot_frac=0.04, left_frac=0.14, right_frac=0.14, bg_rgb=(12, 16, 14))
        c_quotes_43_path = td_p / "clean_quotes_43.jpg"
        c_quotes_43.save(c_quotes_43_path, quality=96)

        c_quotes_34 = im_q.crop((0, int(qh * 0.19), qw, int(qh * 0.95)))
        c_quotes_34_path = td_p / "clean_quotes_34.jpg"
        c_quotes_34.save(c_quotes_34_path, quality=96)

        # 1. Primary 4:3 Web Cover (2400x1800) — lifestyle_context (recommended by cover_style_registry!)
        spec_web = cse.CoverSpec(
            model_id="MW_258",
            model_name="Lint Slayer Fantasy Sword Charging Port Pick Kit",
            category="mini_utility",
            layout="lifestyle_context",
            src_path=str(c_inuse_path),
            badge_text="4 SWORDS + CLICK SCABBARD",
            title_text="LINT SLAYER PORT PICK",
            sub_text="USB-C & LIGHTNING  •  NO SUPPORTS  •  6.5g PLA",
            bottom_pills=["4 SNARKY QUOTES", "CLICK-LOCK CAP", "FITS A1 MINI"],
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.28,
            pad_bot=0.14,
            rim_direction="left",
            rim_strength=0.16,
            bg_tint_rgb=(8, 18, 13),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.14,
            scrim_opacity=0.86,
            scrim_frac=0.30,
            contrast=1.05,
            saturation=1.06,
            brightness=1.02,
            hero_scale_pct=84,
            composition_note="Real-world charging port lint-cleaning action shot (lifestyle_context) with Emerald mini_utility identity",
        )
        im_web = cse.render_cover(spec_web, size=(2400, 1800))
        im_web.save(mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg", quality=95)

        # 2. Alternate 4:3 Web Cover — Macro All 4 Snarky Hilts (full headroom, zero text over quotes!)
        spec_web_b = cse.CoverSpec(
            model_id="MW_258_quotes",
            model_name="Lint Slayer Fantasy Sword Port Pick (All 4 Quotes)",
            category="mini_utility",
            layout="top_center",
            src_path=str(c_quotes_43_path),
            badge_text="4 SWORDS + CLICK SCABBARD",
            title_text="LINT SLAYER PORT PICK",
            sub_text="USB-C & LIGHTNING  •  NO SUPPORTS  •  6.5g PLA",
            bottom_pills=None,
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.38,
            pad_bot=0.06,
            rim_direction="both",
            rim_strength=0.16,
            bg_tint_rgb=(8, 18, 13),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.12,
            scrim_opacity=0.86,
            scrim_frac=0.28,
            contrast=1.06,
            saturation=1.04,
            brightness=1.01,
            hero_scale_pct=82,
        )
        im_web_b = cse.render_cover(spec_web_b, size=(2400, 1800))
        im_web_b.save(mwr_dir / "01b_Cover_Web_All4Quotes_4x3_2400x1800.jpg", quality=95)

        # 3. Primary 3:4 App Cover (1800x2400) — Real-life in-use phone cleaning with soft studio blend!
        c_inuse_app = im_u.crop((int(uw * 0.04), int(uh * 0.04), int(uw * 0.99), int(uh * 0.96)))
        padded_app = cse.pad_studio_asymmetric(c_inuse_app, top_frac=0.40, bot_frac=0.28, bg_rgb=(8, 18, 13))
        padded_app = cse.fit_crop(padded_app, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0)
        padded_app = cse.apply_category_rim_and_atmosphere(
            padded_app,
            rim_rgb=theme.rim_rgb,
            rim_direction="both",
            rim_strength=0.16,
            bg_tint_rgb=(8, 18, 13),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.14,
        )
        im_app = cse.draw_branded_cover_overlay(
            padded_app,
            theme=theme,
            layout="top_center",
            badge_text="4 SWORDS + CLICK SCABBARD",
            title_text="LINT SLAYER PORT PICK",
            sub_text="USB-C & LIGHTNING  •  NO SUPPORTS",
            bottom_pills=["4 SNARKY QUOTES", "6.5g PLA • A1 MINI"],
            scrim_opacity=0.85,
            scrim_frac=0.28,
        )
        im_app.save(mwr_dir / "02_Cover_App_3x4_1800x2400.jpg", quality=95)

        # 4. Instagram Slide #01 (EXACT 1440x1920 3:4) — Action Hero
        ig_01 = im_app.resize((1440, 1920), Image.Resampling.LANCZOS)
        ig_01.save(ig_dir / "01_IG_Hero_3x4.jpg", quality=95)

        # 5. Instagram Slide #02 (EXACT 1440x1920 3:4) — All 4 Hilarious Quotes Close-Up
        padded_ig2 = cse.pad_studio_asymmetric(c_quotes_34, top_frac=0.30, bot_frac=0.18, bg_rgb=(8, 18, 13))
        padded_ig2 = cse.fit_crop(padded_ig2, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        im_ig2 = cse.draw_branded_cover_overlay(
            padded_ig2,
            theme=theme,
            layout="top_center",
            badge_text="4 SNARKY RPG QUOTES",
            title_text="PICK YOUR BLADE",
            sub_text="SINGLE COLOR PLA  •  CRISP EMBOSSED HILT",
            bottom_pills=["LINT SLAYER", "THE CABLE WAS FINE."],
            scrim_opacity=0.84,
            scrim_frac=0.27,
        )
        im_ig2.save(ig_dir / "02_IG_All4Quotes_3x4.jpg", quality=95)

        # 6. Instagram Slide #03 (EXACT 1440x1920 3:4) — Click-Lock Scabbard + Phone Scale
        with Image.open(sheathed_src) as raw:
            im_sh = _gentle_highlight_rolloff(ImageOps.exif_transpose(raw))
        sw, sh = im_sh.size
        c_sh = im_sh.crop((int(sw * 0.14), int(sh * 0.14), int(sw * 0.96), int(sh * 0.90)))
        padded_ig3 = cse.pad_studio_asymmetric(c_sh, top_frac=0.44, bot_frac=0.28, bg_rgb=(8, 18, 13))
        padded_ig3 = cse.fit_crop(padded_ig3, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        im_ig3 = cse.draw_branded_cover_overlay(
            padded_ig3,
            theme=theme,
            layout="top_center",
            badge_text="OPTIONAL CLICK-LOCK CAP",
            title_text="POCKET-SAFE SCABBARD",
            sub_text="SNAPS RIGHT ON  •  KEYCHAIN LOOP READY",
            bottom_pills=["PRINTS FLAT", "ZERO SUPPORTS"],
            scrim_opacity=0.84,
            scrim_frac=0.27,
        )
        im_ig3.save(ig_dir / "03_IG_ClickLock_Scabbard_3x4.jpg", quality=95)

        # 7. Instagram Slide #04 (EXACT 1440x1920 3:4) — Real Bambu PEI Build Plate
        bp_src = photos_dir / "WIP_BuildPlate_01_Overhead_FullSet_IMG_5885.jpg"
        with Image.open(bp_src) as raw:
            im_bp = ImageOps.exif_transpose(raw).convert("RGB")
        bw, bh = im_bp.size
        c_bp = im_bp.crop((int(bw * 0.05), int(bh * 0.16), int(bw * 0.95), int(bh * 0.90)))
        padded_ig4 = cse.pad_studio_asymmetric(c_bp, top_frac=0.34, bot_frac=0.20, bg_rgb=(8, 18, 13))
        padded_ig4 = cse.fit_crop(padded_ig4, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        im_ig4 = cse.draw_branded_cover_overlay(
            padded_ig4,
            theme=theme,
            layout="top_center",
            badge_text="5-PLATE BAMBU .3MF",
            title_text="ZERO SUPPORTS • 6.5g",
            sub_text="FULL 4-PACK OR SOLO PLATES  •  FITS A1 MINI",
            bottom_pills=["0.16mm LAYERS", "NO BRIM • PLA"],
            scrim_opacity=0.84,
            scrim_frac=0.27,
        )
        im_ig4.save(ig_dir / "04_IG_PrintPlate_5Plates_3x4.jpg", quality=95)

        # 8. Instagram Slide #05 (EXACT 1440x1920 3:4) — @CosplayDad3D CTA End Card
        hero_es = photos_dir / "01_EmberStage_HERO_0deg_raking_right_4x3_2400x1800.jpg"
        with Image.open(hero_es) as raw:
            im_es = ImageOps.exif_transpose(raw).convert("RGB")
        ew, eh = im_es.size
        c_es = im_es.crop((int(ew * 0.08), int(eh * 0.10), int(ew * 0.94), int(eh * 0.94)))
        padded_ig5 = cse.pad_studio_asymmetric(c_es, top_frac=0.46, bot_frac=0.30, bg_rgb=(8, 18, 13))
        padded_ig5 = cse.fit_crop(padded_ig5, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        im_ig5 = cse.draw_branded_cover_overlay(
            padded_ig5,
            theme=theme,
            layout="top_center",
            badge_text="FREE ON MAKERWORLD",
            title_text='COMMENT "LINTSLAYER"',
            sub_text="GET THE FREE .3MF & ALL 5 STLS  •  @COSPLAYDAD3D",
            bottom_pills=["LINK IN BIO", "SAVE FOR LATER"],
            scrim_opacity=0.86,
            scrim_frac=0.28,
        )
        im_ig5.save(ig_dir / "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", quality=95)

        spec_web.src_path = str(inuse_src)
        if registry_path.exists():
            cse.record_cover_in_registry(registry_path, spec_web)

    print("[Covers + IG 3:4] Built 01_, 01b_, 02_, and 5 native 1440x1920 3:4 IG slides.")


def build_gallery_slides(pkg_dir: Path, photos_dir: Path, mwr_dir: Path) -> None:
    """Build 06_ Feature Callouts, 07_ Action Strip, 08_ Labeled CAD Render, 09_ Labeled 5-Plate Layout."""
    theme = cse.CATEGORY_THEMES["mini_utility"]
    f_badge = cse.load_din(34, 700, 86)
    f_hdr = cse.load_din(74, 700, 84)
    f_sub = cse.load_din(34, 700, 86)
    f_pill_t = cse.load_din(30, 700, 86)
    f_pill_s = cse.load_din(24, 500, 90)
    f_cap = cse.load_din(30, 700, 86)

    def _draw_header(canvas: Image.Image, badge: str, title: str, subtitle: str) -> None:
        W, H = canvas.size
        d = ImageDraw.Draw(canvas)
        d.rectangle([0, 0, W, 220], fill=(8, 16, 12))
        d.line([(0, 220), (W, 220)], fill=theme.pill_bg, width=4)
        # Badge pill left
        bb = f_badge.getbbox(badge)
        bw, bh = bb[2] - bb[0] + 44, bb[3] - bb[1] + 20
        d.rounded_rectangle([60, 26, 60 + bw, 26 + bh], radius=bh // 2, fill=theme.pill_bg)
        d.text((60 + 22 - bb[0], 26 + 10 - bb[1]), badge, font=f_badge, fill=theme.pill_fg)
        # Title & sub
        d.text((60, 92), title, font=f_hdr, fill=(250, 252, 255))
        d.text((60, 174), subtitle, font=f_sub, fill=theme.subtitle_rgb)

    # ------------------------------------------------------------------
    # 06_Gallery_1_Feature_Callouts_4x3.jpg (Radial non-crossing callouts!)
    # ------------------------------------------------------------------
    es_src = photos_dir / "01_EmberStage_HERO_0deg_raking_right_4x3_2400x1800.jpg"
    with Image.open(es_src) as raw:
        base6 = _gentle_highlight_rolloff(ImageOps.exif_transpose(raw).resize((2400, 1800), Image.Resampling.LANCZOS))
    # Darken outer margins slightly for crisp pill contrast
    canvas6 = Image.new("RGB", (2400, 1800), (10, 16, 13))
    # Fit the EmberStage photo cleanly centered below the header bar
    sub_im = base6.crop((140, 120, 2260, 1720)).resize((1560, 1178), Image.Resampling.LANCZOS)
    canvas6.paste(sub_im, ((2400 - 1560) // 2, 280))
    _draw_header(
        canvas6,
        "REAL PRINT FEATURE MAP",
        "ENGINEERED FOR REAL CHARGING PORTS",
        "4 FANTASY SWORDS  •  OPTIONAL CLICK-LOCK SCABBARD  •  SINGLE-COLOR PLA",
    )

    # Layer 1: leader lines + bullseye dots FIRST; Layer 2: dark-glass pills SECOND (ZERO crossing!)
    line_layer = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    # Exact pixel targets verified on sub_im pasted at x=[420..1980], y=[280..1458] (ZERO line crossings!)
    callouts = [
        # (box_xy, target_xy, elbow_xy, title, sub)
        ((56, 330, 520, 470), (1240, 545), (640, 400), "0.64mm ULTRA-SLIM TIP", "Clears USB-C & Lightning ports"),
        ((56, 670, 520, 810), (1045, 690), (620, 740), "4 EMBOSSED RPG QUOTES", "Deep shadow text in 1 color"),
        ((56, 1060, 520, 1200), (1320, 1120), (680, 1130), "KEYCHAIN POMMEL LOOP", "Clips right onto your keys"),
        ((1860, 330, 2344, 470), (1410, 555), (1740, 400), "CLICK-LOCK SCABBARD", "Snaps on flat • protects blade tip"),
        ((1860, 670, 2344, 810), (1785, 815), (1825, 740), "PRINTS FLAT • 0 SUPPORTS", "4 swords + 4 caps on one plate"),
        ((1860, 1060, 2344, 1200), (1585, 905), (1760, 1130), "7mm CASE-CLEAR SPINE", "Reaches past rugged phone cases"),
    ]
    for (x0, y0, x1, y1), (tx, ty), (ex, ey), ctitle, csub in callouts:
        anchor_x = x1 if x1 < 1200 else x0
        anchor_y = (y0 + y1) // 2
        ld.line([(anchor_x, anchor_y), (ex, ey), (tx, ty)], fill=(*theme.pill_bg, 235), width=5)
        ld.ellipse([tx - 12, ty - 12, tx + 12, ty + 12], fill=(*theme.pill_bg, 255), outline=(255, 255, 255, 255), width=3)

        pd.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(13, 18, 22, 240), outline=(*theme.pill_bg, 255), width=4)
        pd.text((x0 + 24, y0 + 24), ctitle, font=f_pill_t, fill=(250, 252, 255, 255))
        pd.text((x0 + 24, y0 + 74), csub, font=f_pill_s, fill=(*theme.subtitle_rgb, 255))

    # Bottom footer strip
    pd.rounded_rectangle([56, 1540, 2344, 1720], radius=24, fill=(13, 24, 18, 240), outline=(*theme.pill_bg, 200), width=3)
    pd.text(
        (110, 1574),
        "INCLUDED QUOTES:   LINT SLAYER   •   THE CABLE WAS FINE.   •   +5 TO CHARGING   •   STOP WIGGLING",
        font=cse.load_din(36, 700, 84),
        fill=(250, 252, 255, 255),
    )
    pd.text(
        (110, 1638),
        "Prints flat at 0.16 mm layers  •  4 wall loops  •  20% gyroid infill  •  Zero supports & zero brim  •  ~6.5 g PLA per sword + scabbard",
        font=cse.load_din(28, 500, 90),
        fill=(*theme.subtitle_rgb, 255),
    )

    out6 = Image.alpha_composite(canvas6.convert("RGBA"), line_layer)
    out6 = Image.alpha_composite(out6, pill_layer).convert("RGB")
    out6.save(mwr_dir / "06_Gallery_1_Feature_Callouts_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 07_Gallery_2_Action_And_Scabbard_Demo_4x3.jpg (3-Panel Real Action!)
    # ------------------------------------------------------------------
    canvas7 = Image.new("RGB", (2400, 1800), (10, 16, 13))
    _draw_header(
        canvas7,
        "REAL-WORLD ACTION DEMO",
        "UNSHEATHE  •  SLAY THE LINT  •  SNAP BACK ON",
        "ACTUAL VIDEO SCREENSHOTS — SAFE NON-CONDUCTIVE PLASTIC BLADE FOR USB-C & LIGHTNING",
    )
    panels = [
        (photos_dir / "11_DemoFrame_Phone_And_Sheathed_Sword_4x3.jpg", "1. POCKET-SAFE & KEYCHAIN READY", "Optional click-lock scabbard covers the blade tip."),
        (photos_dir / "12_DemoFrame_InUse_PortLintCleaning_4x3.jpg", "2. SWEEP OUT COMPACTED LINT", "Slim plastic tip slides cleanly past phone cases."),
        (photos_dir / "13_DemoFrame_InHand_Sword_And_Scabbard_4x3.jpg", "3. CLICK SCABBARD BACK ON", "Two-piece snap fit prints flat with zero supports."),
    ]
    d7 = ImageDraw.Draw(canvas7)
    pw, ph = 720, 960
    gap = 60
    sx0 = (2400 - (3 * pw + 2 * gap)) // 2
    sy0 = 290
    for idx, (p_path, ptitle, psub) in enumerate(panels):
        px = sx0 + idx * (pw + gap)
        with Image.open(p_path) as raw:
            im_p = _gentle_highlight_rolloff(ImageOps.exif_transpose(raw))
        # Crop slightly tighter and fit 720x820 top portion
        iw, ih = im_p.size
        im_p = im_p.crop((int(iw * 0.04), int(ih * 0.06), int(iw * 0.98), int(ih * 0.96)))
        im_fit = ImageOps.fit(im_p, (pw, 820), Image.Resampling.LANCZOS)
        canvas7.paste(im_fit, (px, sy0))
        d7.rectangle([px, sy0, px + pw - 1, sy0 + 820 - 1], outline=theme.pill_bg, width=4)
        # Caption box underneath
        d7.rounded_rectangle([px, sy0 + 840, px + pw - 1, sy0 + 1010], radius=18, fill=(14, 24, 19), outline=theme.pill_bg, width=3)
        d7.text((px + 24, sy0 + 864), ptitle, font=f_cap, fill=(250, 252, 255))
        d7.text((px + 24, sy0 + 920), psub, font=f_pill_s, fill=theme.subtitle_rgb)

    # Bottom pro tip bar
    d7.rounded_rectangle([60, 1365, 2340, 1730], radius=24, fill=(14, 24, 19), outline=theme.pill_bg, width=3)
    # Include the macro blade-in-port inset on the right of the bottom bar!
    with Image.open(photos_dir / "14_DemoFrame_Macro_BladeInPort_4x3.jpg") as raw:
        mac = ImageOps.fit(_gentle_highlight_rolloff(ImageOps.exif_transpose(raw)), (420, 315), Image.Resampling.LANCZOS)
    canvas7.paste(mac, (1890, 1390))
    d7.rectangle([1890, 1390, 1890 + 420 - 1, 1390 + 315 - 1], outline=theme.pill_bg, width=3)
    d7.text((110, 1410), "WHY PLASTIC BEATS PAPERCLIPS & TOOTHPICKS:", font=cse.load_din(40, 700, 84), fill=theme.pill_bg)
    tips = [
        "•  Non-conductive PLA will never short out charging pins like metal paperclips or needles",
        "•  Won't splinter or snap off inside your phone port like wooden toothpicks",
        "•  Curved Falchion scoop & Flamberge harpoon grab packed pocket fuzz on the first pass",
    ]
    for ti, tip in enumerate(tips):
        d7.text((110, 1480 + ti * 68), tip, font=cse.load_din(30, 500, 88), fill=(242, 248, 245))
    canvas7.save(mwr_dir / "07_Gallery_2_Action_And_Scabbard_Demo_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 08_Gallery_3_All4Designs_CAD_Render_4x3.jpg (Explicitly Labeled CAD!)
    # ------------------------------------------------------------------
    cad_src = pkg_dir / "02_Paint_And_Finish_Concepts" / "MW258_Lint_Slayer_Fantasy_Sword_Showcase_3x2.png"
    canvas8 = Image.new("RGB", (2400, 1800), (16, 20, 24))
    _draw_header(
        canvas8,
        "CAD RENDER  •  ALL 5 STL PARTS",
        "4 FANTASY SWORD VARIANTS + CLICK-LOCK SCABBARD",
        "LABELED CAD VIEW — EXACT DIMENSIONS: 84.8 x 26.3 x 4.4 mm (SWORDS)  |  28.8 x 15.2 x 3.8 mm (SCABBARD)",
    )
    with Image.open(cad_src) as raw:
        cim = ImageOps.contain(ImageOps.exif_transpose(raw).convert("RGB"), (2260, 1460), Image.Resampling.LANCZOS)
    cx = (2400 - cim.width) // 2
    cy = 250 + (1500 - cim.height) // 2
    canvas8.paste(cim, (cx, cy))
    d8 = ImageDraw.Draw(canvas8)
    d8.rectangle([cx, cy, cx + cim.width - 1, cy + cim.height - 1], outline=theme.pill_bg, width=4)
    canvas8.save(mwr_dir / "08_Gallery_3_All4Designs_CAD_Render_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 09_Gallery_4_5Plate_Bambu_Layout_CAD_4x3.jpg (Explicitly Labeled CAD 3MF Layout!)
    # ------------------------------------------------------------------
    pa_src = pkg_dir / "06_Bambu_3MF_Profile" / "MW_258_Lint_Slayer_Fantasy_Sword_Port_Pick_PlateAudit_3D.jpg"
    canvas9 = Image.new("RGB", (2400, 1800), (14, 18, 23))
    _draw_header(
        canvas9,
        "CAD 3MF PLATE LAYOUT  •  5 PLATES",
        "1 FULL PACK PLATE + 4 SOLO PHONE-PRINT PLATES",
        "LABELED CAD PREVIEW — ZERO SUPPORTS • ZERO BRIM • 0.16 mm LAYERS • FITS A1 MINI, A1, P1S, P2S, X1C",
    )
    with Image.open(pa_src) as raw:
        pa = ImageOps.exif_transpose(raw).convert("RGB")
        pw_pa, ph_pa = pa.size
        # Crop Plate 1 (top band) and Plate 2 (second band) neatly side-by-side / stacked
        plate1_band = pa.crop((0, int(ph_pa * 0.025), pw_pa, int(ph_pa * 0.215)))
        plate2_band = pa.crop((0, int(ph_pa * 0.215), pw_pa, int(ph_pa * 0.410)))
    p1_fit = ImageOps.contain(plate1_band, (2240, 620), Image.Resampling.LANCZOS)
    p2_fit = ImageOps.contain(plate2_band, (2240, 620), Image.Resampling.LANCZOS)
    canvas9.paste(p1_fit, ((2400 - p1_fit.width) // 2, 260))
    canvas9.paste(p2_fit, ((2400 - p2_fit.width) // 2, 920))
    d9 = ImageDraw.Draw(canvas9)
    d9.rounded_rectangle([80, 1560, 2320, 1740], radius=22, fill=(13, 24, 18), outline=theme.pill_bg, width=3)
    d9.text(
        (130, 1592),
        "PLATE 1: All 4 Swords + 4 Scabbards (~25.9 g PLA)   |   PLATES 2–5: Individual Solo Sword + Scabbard (~6.5 g each)",
        font=cse.load_din(34, 700, 84),
        fill=(250, 252, 255),
    )
    d9.text(
        (130, 1656),
        "Pre-tuned Bambu Lab P2S .3MF: 0.16 mm layers • 4 wall loops • 20% gyroid infill • Bambu PLA Tough+ / PLA • Textured PEI",
        font=cse.load_din(28, 500, 90),
        fill=theme.subtitle_rgb,
    )
    canvas9.save(mwr_dir / "09_Gallery_4_5Plate_Bambu_Layout_CAD_4x3.jpg", quality=95, optimize=True)
    print("[Gallery] Built 06_ Callouts, 07_ Action Strip, 08_ CAD Render, 09_ 5-Plate Layout.")


def build_beginner_pdf_guide(photos_dir: Path, guide_dir: Path, mwr_dir: Path) -> Path:
    guide_dir.mkdir(parents=True, exist_ok=True)
    pdf_out = guide_dir / "11_DOC_Quick_Print_And_Use_Guide.pdf"
    mwr_pdf = mwr_dir / "11_DOC_Quick_Print_And_Use_Guide.pdf"

    inuse_img = photos_dir / "12_DemoFrame_InUse_PortLintCleaning_4x3.jpg"
    sheathed_img = photos_dir / "11_DemoFrame_Phone_And_Sheathed_Sword_4x3.jpg"

    pdf_doc = SimpleDocTemplate(
        str(pdf_out),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.50 * inch,
        bottomMargin=0.50 * inch,
    )
    styles = getSampleStyleSheet()
    st_title = ParagraphStyle("T", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17.5, textColor=rl_colors.HexColor("#0F2A1E"), spaceAfter=3)
    st_sub = ParagraphStyle("S", parent=styles["Normal"], fontName="Helvetica-Oblique", fontSize=9.8, textColor=rl_colors.HexColor("#148A52"), alignment=1, spaceAfter=8)
    st_h = ParagraphStyle("H", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=rl_colors.HexColor("#14382A"), spaceBefore=9, spaceAfter=4)
    st_body = ParagraphStyle("B", parent=styles["Normal"], fontName="Helvetica", fontSize=9.4, leading=13, spaceAfter=4)
    st_bul = ParagraphStyle("BL", parent=st_body, leftIndent=14, bulletIndent=4)

    body_texts: list[str] = []

    def P(txt: str, st):
        body_texts.append(txt)
        return Paragraph(txt, st)

    story = [
        P("How to Print &amp; Use: Lint Slayer Fantasy Sword Port Pick", st_title),
        P("@CosplayDad3D Quick Print &amp; Safe-Use Guide  •  5-Plate .3MF + All 5 STLs", st_sub),
        P(
            "Phone charger only works if you wiggle the cable just right? Nine times out of ten, the cable is totally fine — "
            "it's just packed pocket lint at the bottom of your charging port! This miniature fantasy sword keychain prints flat "
            "in one color with zero supports, uses safe non-conductive plastic, and includes an optional click-on scabbard cap.",
            st_body,
        ),
        Spacer(1, 4),
        RLImage(str(inuse_img), width=5.2 * inch, height=3.9 * inch),
        Spacer(1, 4),
        P("1. Print Settings (Already Dialed In Inside the .3MF!)", st_h),
        P(
            "Pre-configured for a Bambu Lab P2S 0.4 mm nozzle on a Textured PEI Plate using Bambu PLA Tough+ (works great in regular PLA, "
            "PLA+, Silk Silver, or PETG too!). Every plate uses 0.16 mm layer height (0.16 mm initial layer), 4 wall loops, 20% gyroid infill, "
            "no supports, and no brim. That 0.16 mm layer height makes the slim tip print as 4 crisp solid layers from handle to tip!",
            st_body,
        ),
    ]

    t1 = Table(
        [
            ["Plate", "Included Pieces", "Est. PLA", "Fits A1 Mini?"],
            ["Plate 1", "ALL 4 Swords + 4 Click-Lock Scabbards (Full Pack)", "~25.9 g", "Yes (Auto-Arrange)"],
            ["Plate 2", "LINT SLAYER (Serrated Flamberge Harpoon) + Scabbard", "~6.5 g", "Yes (100% Scale)"],
            ["Plate 3", "THE CABLE WAS FINE. (Curved Falchion Hook) + Scabbard", "~6.5 g", "Yes (100% Scale)"],
            ["Plate 4", "+5 TO CHARGING (Curved Falchion Hook) + Scabbard", "~6.5 g", "Yes (100% Scale)"],
            ["Plate 5", "STOP WIGGLING (Curved Falchion Hook) + Scabbard", "~6.5 g", "Yes (100% Scale)"],
        ],
        colWidths=[0.8 * inch, 3.8 * inch, 0.9 * inch, 1.7 * inch],
    )
    t1.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#14382A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F3F7F5")]),
                ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#C5D6CE")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t1)

    story.append(P("2. How to Clean Your Charging Port Safely (3 Easy Steps)", st_h))
    story.append(RLImage(str(sheathed_img), width=4.6 * inch, height=3.45 * inch))
    story.append(Spacer(1, 4))
    for step_txt in [
        "<b>Step 1 — Unplug &amp; Unsheathe:</b> Make sure your phone is unplugged (turning it off is extra smart). Pull the click-lock scabbard straight off the blade tip.",
        "<b>Step 2 — Gentle Corner Sweep (USB-C &amp; Lightning):</b> Slide the thin plastic blade gently down along the outer wall of the charging port — avoid prying against the thin center tongue inside USB-C ports. Sweep smoothly from corner to corner and lift compacted lint out.",
        "<b>Step 3 — Snap the Scabbard Back On:</b> Slide the armored scabbard over the tip until it clicks gently into place so the blade stays protected on your keychain or in your pocket!",
        "<b>Filament Tip:</b> Standard PLA or Bambu PLA Tough+ gives a firm, snappy tip. Print in Silk Silver, Gunmetal, or Matte White so the recessed fantasy lettering pops!",
        "<b>Need a hand?</b> Visit <b>https://cosplaydad3d.web.app</b> (@CosplayDad3D Builder Support) anytime!",
    ]:
        story.append(P(f"• {step_txt}", st_bul))

    joined_pdf = "\n".join(body_texts)
    check_no_jargon(joined_pdf, "11_DOC_Quick_Print_And_Use_Guide.pdf")
    assert_ip_safe(joined_pdf, "11_DOC_Quick_Print_And_Use_Guide.pdf")

    pdf_doc.build(story)
    shutil.copy2(pdf_out, mwr_pdf)
    print(f"[Guide PDF] Built illustrated beginner PDF -> {mwr_pdf.name}")
    return mwr_pdf


def build_upload_docs(pkg_dir: Path, mwr_dir: Path, ig_dir: Path) -> None:
    tags_str = ", ".join(TAGS_10)

    # 1. MakerWorld 00_MAKERWORLD_UPLOAD_ANSWERS.docx
    doc = docx.Document()
    h0 = doc.add_heading("MW_258 — MakerWorld Upload Answers (STAGE 2 COMPLETE)", level=0)
    h0.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_b = doc.add_paragraph()
    rb = p_b.add_run(
        "STAGE 2 COMPLETE: Real charging-port lint-picking photos, Cover System v2.0 covers (01_/01b_/02_), "
        "5 clean un-annotated real-life photos (03_–05_), looping lint-picking action GIF (10_), labeled feature & CAD story slides (06_–09_), "
        "5-plate .3MF profile, all 5 STLs, and 2-page Beginner PDF Guide (11_) are ready to upload!"
    )
    rb.bold = True
    rb.font.color.rgb = RGBColor(16, 128, 72)

    doc.add_heading("Section 1 — Top Upload & Raw File Settings (Step 1)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Field", "Exact Setting / File"],
        [
            ["Model Type", "Original"],
            [
                "Raw Model File(s)",
                "All 5 STL files in MakerWorld_Ready/: MW258_SwordA_LintSlayer_Flamberge.stl, MW258_SwordB_TheCableWasFine_Falchion.stl, MW258_SwordC_Plus5ToCharging_Falchion.stl, MW258_SwordD_StopWiggling_Falchion.stl, MW258_Optional_ClickLock_Fantasy_Scabbard.stl",
            ],
            [
                "Raw File Note",
                "4 miniature fantasy sword charging-port lint picks (1 serrated Flamberge harpoon + 3 curved Falchion hooks) plus 1 universal optional click-lock scabbard cap. Prints flat with zero supports.",
            ],
            ["Laser & Cut model?", "No"],
        ],
    )

    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Slot", "Exact File in MakerWorld_Ready/", "Notes"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg (or alternate 01b_Cover_Web_All4Quotes_4x3_2400x1800.jpg)", "Cover System v2.0 real in-use hero (2400x1800)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Cover System v2.0 mobile vertical cover (1800x2400)"],
            [
                "* Real life photos (1–5)",
                "03_RealLife_1_InUse_PortCleaning_4x3.jpg, 04_RealLife_2_Phone_And_Sheathed_Sword_4x3.jpg, 04b_RealLife_3_All4Swords_EmberStage_4x3.jpg, 04c_RealLife_4_All4EmbossedQuotes_4x3.jpg, 05_RealLife_5_BuildPlate_BambuPEI_4x3.jpg",
                "ZERO text, ZERO lines — genuine un-annotated real photos including in-use port cleaning & Bambu PEI plate",
            ],
            [
                "Model Pictures (Swipe Carousel)",
                "03_, 10_RealLife_LintPicking_Demo_4x3.gif, 04_, 04c_, plus 06_ through 09_ labeled callout, action & CAD slides",
                "Put the looping lint-picking GIF right near the front of your gallery!",
            ],
            ["Documentation (PDF)", "11_DOC_Quick_Print_And_Use_Guide.pdf", "2-page plain-English print & safe port-cleaning guide"],
            ["Step 3 Print Profile (.3mf)", TMF_NAME, "5-Plate Bambu Lab P2S profile (Plate 1 Full Pack + Plates 2–5 Solo)"],
        ],
    )

    doc.add_heading("Section 3 — Model Information, Category, 10 Tags & License (Step 2)", level=1)
    for idx, t in enumerate(TITLES, start=1):
        p = doc.add_paragraph()
        p.add_run(f"Option {idx} [{len(t)}/50 chars]: ").bold = True
        p.add_run(t)

    p_cat = doc.add_paragraph()
    p_cat.add_run("Category: ").bold = True
    p_cat.add_run(CATEGORY_LIVE)

    p_tags = doc.add_paragraph()
    p_tags.add_run("Tags (10/10): ").bold = True
    p_tags.add_run(tags_str)

    _add_styled_table(
        doc,
        ["License / Program Question", "Exact Selection"],
        [
            ["Allow adaptations to be shared?", "No"],
            ["Allow commercial uses?", "No"],
            ["Allow sharing or redistributing?", "No"],
            ["Supported only through Bambu Handy?", "No (Keep No so PC Bambu Studio users can open & print too!)"],
            ["Resulting License", "Standard Digital File License"],
            ["Visibility", "Public"],
            ["AI-Generated (AIGC)", "AIGC = NO (100% hand-coded native parametric CAD — zero AI sculpts!)"],
            ["Join Exclusive Model Program", "Exclusive = ON (if keeping MakerWorld-exclusive; set Exclusive = OFF if cross-posting elsewhere)"],
        ],
    )

    desc_sections = [
        (
            "Your Charger Cable Is Fine — Slay the Pocket Lint Instead!",
            "Ever have to wiggle your charging cable at a weird 37-degree angle just to get your phone to charge? "
            "Almost every time, your cable is completely fine — there is just a thick brick of compacted pocket lint hiding at the bottom of your USB-C or Lightning port! "
            "Instead of jamming a metal paperclip (which can short pins) or a wooden toothpick (which snaps off inside), clip one of these miniature fantasy greatswords onto your keychain! "
            "Each sword prints flat in one color in ~6.5 g of PLA with zero supports, zero brim, and includes an optional click-lock armored scabbard to keep the tip safe in your pocket.",
        ),
        (
            "4 Hilarious Designs + Click-Lock Armored Scabbard",
            "Pick your favorite RPG relic or print the full 4-pack for friends and family:\n"
            "- LINT SLAYER (Serrated Flamberge Harpoon): Micro-barbed tip grabs stubborn compacted lint balls (84.8 x 26.3 x 4.4 mm, ~5.5 g)\n"
            "- THE CABLE WAS FINE. (Curved Falchion Scoop Hook): Curved sweep hook pulls lint cleanly out of corners (84.7 x 26.3 x 4.4 mm, ~5.5 g)\n"
            "- +5 TO CHARGING (Curved Falchion Scoop Hook): RPG stat-enchanted handle for gamers & tabletop fans (84.7 x 26.3 x 4.4 mm, ~5.5 g)\n"
            "- STOP WIGGLING (Curved Falchion Scoop Hook): The universal gift for anyone blaming their charger cord (84.7 x 26.3 x 4.4 mm, ~5.5 g)\n"
            "- Optional Click-Lock Fantasy Scabbard: Prints flat with zero supports (~1.0 g, 28.8 x 15.2 x 3.8 mm) and clicks smoothly over any of the 4 swords!",
        ),
        (
            "5-Plate Print Profile (Full Pack + Solo Phone-Print Plates)",
            "Pre-configured for a Bambu Lab P2S 0.4 mm nozzle on a Textured PEI Plate (and works on A1 Mini, A1, P1S, P1P, X1C, H2D, and H2S!):\n"
            "- Plate 1: ALL 4 Swords + 4 Click-Lock Scabbards (~25.9 g PLA total; 8 separate clickable pieces; spans 152.8 x 170.3 mm so it fits A1 Mini 180 x 180 mm with Auto-Arrange!)\n"
            "- Plate 2: LINT SLAYER (Flamberge) + Scabbard (~6.5 g PLA, fits A1 Mini at 100% scale)\n"
            "- Plate 3: THE CABLE WAS FINE. (Falchion) + Scabbard (~6.5 g PLA, fits A1 Mini at 100% scale)\n"
            "- Plate 4: +5 TO CHARGING (Falchion) + Scabbard (~6.5 g PLA, fits A1 Mini at 100% scale)\n"
            "- Plate 5: STOP WIGGLING (Falchion) + Scabbard (~6.5 g PLA, fits A1 Mini at 100% scale)",
        ),
        (
            "Print Settings (Already Set Up in the .3MF!)",
            "- Layer Height: 0.16 mm layer height (0.16 mm initial layer — prints the slim 0.64 mm working blade tip as 4 crisp solid layers!)\n"
            "- Walls & Infill: 4 wall loops, 20% gyroid infill (gives continuous lengthwise strength straight through the blade tip)\n"
            "- Supports & Brim: Support-free (no supports), no brim\n"
            "- Filament: Saved with Bambu PLA Tough+ (PLA) — prints awesome in standard PLA, PLA+, Silk Silver, Gunmetal, or PETG\n"
            "- Printer & Plate: Saved for Bambu Lab P2S 0.4 nozzle on a Textured PEI Plate (single color, zero AMS required!)",
        ),
        (
            "Quick Safe-Use Tips",
            "- Unplug your phone before cleaning (turning it off is even better).\n"
            "- Slide the slim plastic blade gently along the outer wall of the charging port and sweep lint out from the corners — avoid prying against the center tongue inside USB-C ports.\n"
            "- Illustrated 2-page PDF Quick Print & Safe-Use Guide included in Documentation below!",
        ),
    ]

    doc.add_heading("Section 4 — Copy-Paste Description & Boost Me Popup", level=1)
    doc.add_paragraph("--- START COPY ---")
    for sec_h, sec_b in desc_sections:
        doc.add_heading(sec_h, level=2)
        for line in sec_b.split("\n"):
            if line.startswith("- "):
                doc.add_paragraph(line[2:], style="List Bullet")
            else:
                doc.add_paragraph(line)
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy", level=2)
    p_bt = doc.add_paragraph()
    p_bt.add_run("Boost Title (48/60 chars): ").bold = True
    p_bt.add_run("Saved You Buying a New Cable? Toss a Boost! ⚔️")
    p_bm = doc.add_paragraph()
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "If Lint Slayer rescued your phone port and saved you from buying another charging cable, a quick Boost or photo of your print means the world to a fellow maker dad! "
        "Drop a comment with the funniest lint monster you pulled out or new sword slogan ideas!"
    )

    doc.add_heading("Section 5 — Step 3 (Add Print Profile ->) Answers", level=1)
    _add_styled_table(
        doc,
        ["Print Profile Field", "Copy-Paste Value"],
        [
            [".3MF File to Upload", TMF_NAME],
            [f"Print Profile Name [{len(PROFILE_NAME)}/50]", PROFILE_NAME],
            ["Print Profile Cover Photo", "05_RealLife_5_BuildPlate_BambuPEI_4x3.jpg"],
            [
                "Print Profile Description",
                "Verified 5-plate single-color profile for Bambu Lab P2S 0.4 nozzle on a Textured PEI Plate using Bambu PLA Tough+ (PLA — works great in regular PLA, Silk PLA, or PETG too). "
                "0.16 mm layer height (0.16 mm initial layer), 4 wall loops, 20% gyroid infill, support-free (no supports), no brim. "
                "Plate 1 has all 4 sword designs + 4 click-lock scabbards (~25.9 g PLA total); Plates 2–5 are quick solo plates (~6.5 g each) so you can print one straight from your phone! "
                "Each sword is 84.8 x 26.3 x 4.4 mm and fits A1 Mini at 100% scale.",
            ],
        ],
    )

    full_docx_txt = "\n".join(
        [p.text for p in doc.paragraphs]
        + [c.text for t in doc.tables for r in t.rows for c in r.cells]
    )
    check_no_jargon(full_docx_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    assert_ip_safe(full_docx_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    doc.save(mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # 2. MODEL_LISTING.md (synced 1:1 with DOCX and real .3mf!)
    md_lines = [
        f"# {MODEL_FOLDER}",
        "",
        "> **Status:** `STAGE 2 COMPLETE — REAL LINT-PICKING PHOTOS, ACTION GIF, COVERS, 5-PLATE .3MF & 5 STLS READY`",
        "",
        f"- Primary Title ({len(TITLES[0])}/50): {TITLES[0]}",
        f"- Category: {CATEGORY_LIVE}",
        f"- Tags: {tags_str}",
        "- License: Standard Digital File License (`Bambu Handy Only = No`)",
        "- AIGC: `AIGC = NO` (100% hand-coded native parametric CAD) | `Exclusive = ON` (if MakerWorld-exclusive; `Exclusive = OFF` if cross-posting)",
        f"- 3MF Profile: `{TMF_NAME}` (`Bambu Lab P2S 0.4 nozzle`, `Textured PEI Plate`, `Bambu PLA Tough+` (`PLA`), `0.16 mm` layer height, `0.16 mm` initial layer, `4 wall loops`, `20% gyroid` infill, support-free (no supports), no brim, `5` plates)",
        "- Dimensions: Swords `84.76 x 26.27 x 4.40 mm` (`~5.5 g` PLA each), Optional Click-Lock Scabbard `28.78 x 15.18 x 3.80 mm` (`~1.0 g` PLA). Solo Plates 2–5 fit `A1 Mini` (`180 x 180 mm`) at `100%` scale; Full Pack Plate 1 spans `152.8 x 170.3 mm` and fits `A1 Mini` with Auto-Arrange.",
        "",
        "## Included STL Files",
        "1. `MW258_SwordA_LintSlayer_Flamberge.stl` — **LINT SLAYER** (`84.76 x 26.27 x 4.40 mm`, `21,136` tris, `~5.5 g` PLA)",
        "2. `MW258_SwordB_TheCableWasFine_Falchion.stl` — **THE CABLE WAS FINE.** (`84.74 x 26.27 x 4.40 mm`, `26,620` tris, `~5.5 g` PLA)",
        "3. `MW258_SwordC_Plus5ToCharging_Falchion.stl` — **+5 TO CHARGING** (`84.74 x 26.27 x 4.40 mm`, `30,174` tris, `~5.5 g` PLA)",
        "4. `MW258_SwordD_StopWiggling_Falchion.stl` — **STOP WIGGLING** (`84.74 x 26.27 x 4.40 mm`, `35,156` tris, `~5.5 g` PLA)",
        "5. `MW258_Optional_ClickLock_Fantasy_Scabbard.stl` — **Click-Lock Fantasy Scabbard** (`28.78 x 15.18 x 3.80 mm`, `2,492` tris, `~1.0 g` PLA)",
    ]
    md_text = "\n".join(md_lines) + "\n"
    check_no_jargon(md_text, "MODEL_LISTING.md")
    assert_ip_safe(md_text, "MODEL_LISTING.md")
    (pkg_dir / "MODEL_LISTING.md").write_text(md_text, encoding="utf-8")

    # 3. Instagram 00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx
    ig_doc = docx.Document()
    ig_doc.add_heading("MW_258 — Instagram Carousel & Reels Instructions (STAGE 2 COMPLETE)", level=0)
    p = ig_doc.add_paragraph()
    r = p.add_run(
        "STAGE 2 COMPLETE: All 5 native 1440x1920 (3:4) vertical carousel slides plus your clean real-life lint-picking Reel clip "
        "(06_IG_Reel_LintPicking_Demo.mp4) are ready to post!"
    )
    r.bold = True
    r.font.color.rgb = RGBColor(16, 128, 72)

    ig_doc.add_heading("1. Carousel Slide Order (Exact 3:4 Vertical — 1440x1920)", level=1)
    _add_styled_table(
        ig_doc,
        ["Slide", "File Name", "Notes"],
        [
            ["Slide 1 (Hero)", "01_IG_Hero_3x4.jpg", "Real charging-port lint-cleaning action hero!"],
            ["Slide 2", "02_IG_All4Quotes_3x4.jpg", "Ultra-crisp close-up of all 4 snarky embossed RPG hilts"],
            ["Slide 3", "03_IG_ClickLock_Scabbard_3x4.jpg", "Click-lock pocket scabbard snapped on next to a real phone"],
            ["Slide 4", "04_IG_PrintPlate_5Plates_3x4.jpg", "Real Bambu PEI build plate — 6.5 g PLA, 0 supports, 0.16 mm layers"],
            ["Slide 5 (CTA)", "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", "@CosplayDad3D Free on MakerWorld CTA (Comment LINTSLAYER)"],
            ["Bonus Reel", "06_IG_Reel_LintPicking_Demo.mp4", "16.9s real-life unsheathe -> lint pick -> re-sheathe demo video!"],
        ],
    )

    ig_doc.add_heading("2. Copy-Paste Organic Caption", level=1)
    ig_doc.add_paragraph("--- START COPY ---")
    ig_doc.add_paragraph(
        "Your charger cable isn't broken — your phone port is just hoarding a sweater's worth of pocket lint! ⚔️📱😂\n\n"
        "I designed a set of 4 miniature fantasy greatsword keychain tools that print flat in ~6.5 g of PLA with zero supports, "
        "zero brim, and a click-lock armored scabbard so the slim plastic blade stays safe on your keys.\n\n"
        "All 4 designs included FREE on MakerWorld:\n"
        "• LINT SLAYER (Serrated Flamberge Harpoon)\n"
        "• THE CABLE WAS FINE. (Curved Falchion Hook)\n"
        "• +5 TO CHARGING (RPG Relic Hook)\n"
        "• STOP WIGGLING (Curved Falchion Hook)\n\n"
        "0.16 mm layers, 4 wall loops, 20% gyroid infill — prints in one color on Bambu Lab P2S, A1 Mini, A1, P1S, or X1C!\n\n"
        'Comment "LINTSLAYER" and I\'ll send the free MakerWorld link straight to your DMs (or tap link in bio @CosplayDad3D)!\n\n'
        "#3dprinting #3dprinted #practicalprint #edc #keychain #fantasysword #phonehack #makerworld #diy #cosplaydad3d"
    )
    ig_doc.add_paragraph("--- END COPY ---")

    ig_doc.add_heading("3. ManyChat / Story Sticker / Meta Ads Manager Setup", level=1)
    _add_styled_table(
        ig_doc,
        ["Channel", "Setup"],
        [
            ["Comment-to-DM Keyword", "LINTSLAYER"],
            ["Story Link Sticker", "Label: FREE LINT SLAYER .3MF (stamp live URL right after publishing!)"],
            ["Desktop Meta Ads Manager", "Interest targeting: 3D Printing AND Everyday Carry / Gadgets / Tabletop RPG ($5/day traffic test — avoid 30% iOS Boost fee!)"],
        ],
    )

    ig_txt = "\n".join(
        [p.text for p in ig_doc.paragraphs]
        + [c.text for t in ig_doc.tables for r in t.rows for c in r.cells]
    )
    check_no_jargon(ig_txt, "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    assert_ip_safe(ig_txt, "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    ig_doc.save(ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    print("[Docs] Built Stage-2 Upload Answers, MODEL_LISTING.md, and IG Instructions.")


def main() -> int:
    dr = find_drive_root()
    ws = find_workspace_root()
    pkg_dir = dr / "04_MakerWorld_Models" / MODEL_FOLDER
    stl_src = pkg_dir / "05_Final_STL_Under500k"
    tmf_src = pkg_dir / "06_Bambu_3MF_Profile" / TMF_NAME
    photos_dir = pkg_dir / "07_Real_Print_Photos"
    guide_dir = pkg_dir / "08_Build_Guide"
    mwr_dir = pkg_dir / "MakerWorld_Ready"
    ig_dir = pkg_dir / "Instagram_Ready"
    registry_path = dr / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"

    mwr_dir.mkdir(parents=True, exist_ok=True)
    ig_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy verified .3mf + all 5 STLs into MakerWorld_Ready/
    assert tmf_src.exists(), f"Missing 3MF: {tmf_src}"
    shutil.copy2(tmf_src, mwr_dir / TMF_NAME)
    stls = sorted(stl_src.glob("*.stl"))
    assert len(stls) == 5, f"Expected 5 STLs, found {len(stls)}"
    for sp in stls:
        shutil.copy2(sp, mwr_dir / sp.name)

    # 2. Stage 5 clean un-annotated upright 2400x1800 4:3 real-life photos (03_–05_)
    _save_clean_4x3(
        photos_dir / "12_DemoFrame_InUse_PortLintCleaning_4x3.jpg",
        mwr_dir / "03_RealLife_1_InUse_PortCleaning_4x3.jpg",
        crop_box_frac=(0.04, 0.08, 0.99, 0.97),
    )
    _save_clean_4x3(
        photos_dir / "11_DemoFrame_Phone_And_Sheathed_Sword_4x3.jpg",
        mwr_dir / "04_RealLife_2_Phone_And_Sheathed_Sword_4x3.jpg",
        crop_box_frac=(0.06, 0.08, 0.98, 0.94),
    )
    _save_clean_4x3(
        photos_dir / "01_EmberStage_HERO_0deg_raking_right_4x3_2400x1800.jpg",
        mwr_dir / "04b_RealLife_3_All4Swords_EmberStage_4x3.jpg",
    )
    # Clean 4:3 close-up of all 4 quotes with gentle dark-felt margins so no edge clips!
    with Image.open(photos_dir / "07_iPhone_OffPlate_CloseUp_4EmbossedQuotes_IMG_5917.jpg") as raw_q4:
        im_q4 = _gentle_highlight_rolloff(ImageOps.exif_transpose(raw_q4))
        q4w, q4h = im_q4.size
        im_q4_crop = im_q4.crop((0, int(q4h * 0.21), q4w, int(q4h * 0.97)))
        im_q4_pad = cse.pad_studio_asymmetric(im_q4_crop, top_frac=0.04, bot_frac=0.04, left_frac=0.14, right_frac=0.14, bg_rgb=(24, 24, 24))
        im_q4_pad = cse.fit_crop(im_q4_pad, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
        im_q4_pad.save(mwr_dir / "04c_RealLife_4_All4EmbossedQuotes_4x3.jpg", "JPEG", quality=95, optimize=True)
    _save_clean_4x3(
        photos_dir / "WIP_BuildPlate_01_Overhead_FullSet_IMG_5885.jpg",
        mwr_dir / "05_RealLife_5_BuildPlate_BambuPEI_4x3.jpg",
        crop_box_frac=(0.0, 0.22, 1.0, 0.86),
    )
    print("[Real Photos] Staged 5 clean un-annotated 2400x1800 real photos in MakerWorld_Ready/.")

    # 3. Build Cover System v2.0 covers (01_, 01b_, 02_) + 5 native 3:4 (1440x1920) IG slides
    build_covers_and_ig_hero(photos_dir, mwr_dir, ig_dir, registry_path)

    # 4. Build Gallery Story Slides (06_–09_)
    build_gallery_slides(pkg_dir, photos_dir, mwr_dir)

    # 5. Build Real-Life Lint-Picking Looping GIF (10_) + Stage Clean IG Reel MP4
    demo_mw_mp4 = photos_dir / "09_EmberStage_LintPicking_Demo_Full_4x3.mp4"
    demo_ig_mp4 = ig_dir / "_EmberStage_4x5_Sources" / "09_EmberStage_LintPicking_Demo_Full_4x5.mp4"
    assert demo_mw_mp4.exists(), f"Missing demo MP4: {demo_mw_mp4}"
    make_lint_picking_gif(demo_mw_mp4, mwr_dir / "10_RealLife_LintPicking_Demo_4x3.gif", start_s=5.2, duration_s=5.4)
    if demo_ig_mp4.exists():
        shutil.copy2(demo_ig_mp4, ig_dir / "06_IG_Reel_LintPicking_Demo.mp4")

    # 6. Build 2-Page Plain-English Beginner PDF Guide (11_)
    build_beginner_pdf_guide(photos_dir, guide_dir, mwr_dir)

    # 7. Build Stage-2 Upload Answers DOCX, MODEL_LISTING.md, & IG Instructions DOCX
    build_upload_docs(pkg_dir, mwr_dir, ig_dir)

    # 8. Build Facebook_And_Community_Ready/ & sync boilerplate slicer line 1:1 to real .3mf!
    fb_script = ws / "scripts" / "build_facebook_community_ready.py"
    subprocess.run(
        [sys.executable, str(fb_script), MODEL_FOLDER, "--archetype", "utility_parametric"],
        check=True,
    )
    fb_dir = pkg_dir / "Facebook_And_Community_Ready"
    shutil.copy2(demo_mw_mp4, fb_dir / "04_FB_Clean_Video.mp4")
    # Ensure FB Hero & Context photos are crisp real-world in-use & 4-quotes photos!
    shutil.copy2(mwr_dir / "03_RealLife_1_InUse_PortCleaning_4x3.jpg", fb_dir / "01_FB_Hero_RealPrint.jpg")
    shutil.copy2(mwr_dir / "05_RealLife_5_BuildPlate_BambuPEI_4x3.jpg", fb_dir / "02_FB_Bambu_PEI_BuildPlate.jpg")
    shutil.copy2(mwr_dir / "04c_RealLife_4_All4EmbossedQuotes_4x3.jpg", fb_dir / "03_FB_Context_Or_WIP_Detail.jpg")

    fb_docx = fb_dir / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.exists():
        fdoc = docx.Document(fb_docx)
        repl_pairs = [
            ("0.16 mm – 0.20 mm layers | 3 walls | 10%–15% Gyroid", "0.16 mm layers | 4 wall loops | 20% gyroid infill"),
            ("0.16 mm – 0.20 mm layer height, 3 walls, 10%–15% Gyroid", "0.16 mm layer height, 4 wall loops, 20% gyroid infill"),
            ("0.16 mm - 0.20 mm layers | 3 walls | 10%-15% Gyroid", "0.16 mm layers | 4 wall loops | 20% gyroid infill"),
            ("Organic Tree Supports on Bambu Textured PEI", "No Supports (Support-Free) on Bambu Textured PEI"),
            ("Organic Tree Supports", "No Supports (Support-Free)"),
            ("PLA / Silk PLA", "Bambu PLA Tough+ (PLA)"),
        ]
        for para in fdoc.paragraphs:
            for old_s, new_s in repl_pairs:
                if old_s in para.text:
                    para.text = para.text.replace(old_s, new_s)
        for tbl in fdoc.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        for old_s, new_s in repl_pairs:
                            if old_s in para.text:
                                para.text = para.text.replace(old_s, new_s)
        fdoc.save(fb_docx)

    print(f"\n[STAGE 2 COMPLETE] Full Three-Folder Release Built -> {pkg_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
