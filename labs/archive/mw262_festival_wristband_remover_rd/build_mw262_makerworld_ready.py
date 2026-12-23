#!/usr/bin/env python3
"""
MW_262 — Festival Wristband Keepsake Remover (2-Tool Max-Strength Kit)
Complete Stage-2 Three-Folder MakerWorld, Instagram (3:4), & Facebook Package Builder
=====================================================================================
Ground-truth .3mf settings (verified in MW_262_Festival_Wristband_Keepsake_Remover_3Plate_MaxStrength.3mf):
  - Printer: Bambu Lab P2S 0.4 nozzle | Textured PEI Plate
  - Layer height: 0.12 mm (0.16 mm initial layer; preset 0.16mm High Quality @BBL P2S)
  - Walls: 6 wall loops | Infill: 100% aligned rectilinear (alignedrectilinear)
  - Supports: enable_support=0 (support-free) | Brim: no_brim
  - Filament: Bambu PLA Tough+ (PLA) & Bambu PLA Basic (PLA) (also great in PETG/PCTG!)
  - Verified Bambu Studio times: Plate 1 = 23 min (2.89 g), Plate 2 = 29 min (3.83 g), Plate 3 = 45 min (6.57 g)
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
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.publishing.ip_and_seo import assert_ip_safe

MODEL_FOLDER = "MW_262_Festival_Wristband_Keepsake_Remover"
TMF_NAME = "MW_262_Festival_Wristband_Keepsake_Remover_3Plate_MaxStrength.3mf"
CATEGORY_LIVE = "Household > Other House Models"

TAGS_10 = [
    "festival wristband",
    "wristband remover",
    "concert keepsake",
    "rave gear",
    "music festival",
    "keychain tool",
    "edc tool",
    "practical print",
    "no supports",
    "quick print",
]
assert len(TAGS_10) == 10

TITLES = [
    "Festival Wristband Keepsake Remover (2-Tool Kit)",  # 48/50
    "Concert & Festival Wristband Remover Keychain Kit", # 49/50
    "No-Cut Festival Wristband Removal Tool (2 Styles)", # 49/50
]
for _t in TITLES:
    assert len(_t) <= 50, f"Title exceeds 50 chars: {_t}"

PROFILE_NAME = "3-Plate Max-Strength Kit (0.12mm 100% No Support)"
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


def _save_clean_4x3(
    src: Path,
    dst: Path,
    crop_frac: tuple[float, float, float, float] | None = None,
) -> None:
    with Image.open(src) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
    w, h = im.size
    if crop_frac is not None:
        x0, y0, x1, y1 = crop_frac
        im = im.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    cw, ch = im.size
    tr = 4.0 / 3.0
    cr = cw / ch
    if cr > tr + 0.002:
        nw = int(round(ch * tr))
        lx = (cw - nw) // 2
        im = im.crop((lx, 0, lx + nw, ch))
    elif cr < tr - 0.002:
        nh = int(round(cw / tr))
        ty = (ch - nh) // 2
        im = im.crop((0, ty, cw, ty + nh))
    im = im.resize((2400, 1800), Image.Resampling.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=34, threshold=3))
    im.save(dst, "JPEG", quality=95, optimize=True)


def make_spin_gif(mp4_path: Path, out_gif: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "palette.png"
        vf_base = "fps=12,scale=576:432:flags=lanczos"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(mp4_path),
                "-vf",
                f"{vf_base},palettegen=max_colors=160:stats_mode=diff",
                str(pal),
            ],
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
    print(f"[MW_262 GIF] Built {out_gif.name} ({mb:.2f} MB)")
    assert mb < 12.0, f"GIF too large ({mb:.2f} MB)"


def build_covers_and_ig(pkg_dir: Path, photos_dir: Path, mwr_dir: Path, ig_dir: Path, registry_path: Path) -> None:
    hero_src = photos_dir / "01_EmberStage_HERO_0deg_catalog_white_4x3_2400x1800.jpg"
    obs_src = photos_dir / "02_EmberStage_Shot02_0deg_sculpted_obsidian_4x3_2400x1800.jpg"
    ang_src = photos_dir / "04_EmberStage_Shot04_L50deg_sculpted_obsidian_4x3_2400x1800.jpg"
    plate_src = photos_dir / "WIP_BuildPlate_Gold_02_3Q_QuillPost_IMG_5887.jpg"
    diag_how = pkg_dir / "02_Paint_And_Finish_Concepts" / "MW_262_Diagram_How_It_Works.png"
    diag_4st = pkg_dir / "02_Paint_And_Finish_Concepts" / "MW_262_Diagram_4Step_Guide.png"

    theme = cse.CATEGORY_THEMES["mini_utility"]  # Emerald Green #14CA76

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        # Tightly frame the 3 silk-gold pieces
        c_hero = td_p / "c_hero.jpg"
        c_obs = td_p / "c_obs.jpg"
        _save_clean_4x3(hero_src, c_hero, (0.14, 0.14, 0.90, 0.94))
        _save_clean_4x3(obs_src, c_obs, (0.14, 0.14, 0.90, 0.94))

        # 1. Primary 4:3 Web Cover (2400x1800) — rotated layout = `left_split`!
        # Push the gold tools nicely into the right ~60% so left editorial header has 100% crisp dark canvas!
        spec_web = cse.CoverSpec(
            model_id="MW_262",
            model_name="Festival Wristband Keepsake Remover",
            category="mini_utility",
            layout="left_split",
            src_path=str(c_hero),
            badge_text="NO-CUT KEEPSAKE KIT",
            title_text="WRISTBAND\nREMOVER\n2-TOOL KIT",
            sub_text="SAVE FESTIVAL BANDS WHOLE\n23 MIN PRINT • 6.6g • NO SUPPORTS",
            bottom_pills=["QUILL COLLAR + SNAP CLAMSHELL", "3-PLATE .3MF + PDF MANUAL"],
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.06,
            pad_bot=0.14,
            pad_left=0.46,
            pad_right=0.08,
            rim_direction="right",
            rim_strength=0.16,
            bg_tint_rgb=(8, 18, 13),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.12,
            scrim_opacity=0.88,
            scrim_frac=0.44,
            contrast=1.06,
            saturation=1.06,
            brightness=1.03,
            hero_scale_pct=78,
            composition_note="Left-split editorial layout (left_split) with silk-gold 2-tool kit framed right on dark velvet",
        )
        cse.render_cover(spec_web, size=(2400, 1800)).save(mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg", quality=95)

        # 2. Alternate 4:3 Top-Center Web Cover
        spec_web_b = cse.CoverSpec(
            model_id="MW_262_center",
            model_name="Festival Wristband Keepsake Remover (Centered)",
            category="mini_utility",
            layout="top_center",
            src_path=str(c_obs),
            badge_text="2 PROVEN TOOLS + PDF MANUAL",
            title_text="FESTIVAL WRISTBAND REMOVER",
            sub_text="SAVE CONCERT BANDS WHOLE  •  NO SUPPORTS  •  6.6g",
            bottom_pills=["QUILL COLLAR (23m)", "SNAP CLAMSHELL (29m)", "FITS A1 MINI"],
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.30,
            pad_bot=0.14,
            rim_direction="both",
            rim_strength=0.16,
            bg_tint_rgb=(8, 18, 13),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.14,
            scrim_opacity=0.86,
            scrim_frac=0.30,
            contrast=1.06,
            saturation=1.06,
            brightness=1.03,
            hero_scale_pct=82,
        )
        cse.render_cover(spec_web_b, size=(2400, 1800)).save(mwr_dir / "01b_Cover_Web_Centered_4x3_2400x1800.jpg", quality=95)

        # 3. Primary 3:4 App Cover (1800x2400)
        raw_h = Image.open(c_hero).convert("RGB")
        padded_app = cse.pad_studio_asymmetric(raw_h, top_frac=0.44, bot_frac=0.28, bg_rgb=(8, 18, 13))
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
            badge_text="NO-CUT KEEPSAKE KIT",
            title_text="WRISTBAND REMOVER KIT",
            sub_text="2 PROVEN TOOLS  •  23 MIN  •  NO SUPPORTS",
            bottom_pills=["QUILL COLLAR + CLAMSHELL", "PDF MANUAL • A1 MINI"],
            scrim_opacity=0.85,
            scrim_frac=0.28,
        )
        im_app.save(mwr_dir / "02_Cover_App_3x4_1800x2400.jpg", quality=95)

        # 4. Native 3:4 (1440x1920) Instagram Carousel Slides (5 slides!)
        im_app.resize((1440, 1920), Image.Resampling.LANCZOS).save(ig_dir / "01_IG_Hero_3x4.jpg", quality=95)

        # Slide 2: How It Works + 4-Step Visual Guide stacked cleanly on 1440x1920!
        ig2 = Image.new("RGB", (1440, 1920), (10, 18, 14))
        d2 = ImageDraw.Draw(ig2)
        with Image.open(diag_how) as r1:
            im1 = ImageOps.contain(r1.convert("RGB"), (1320, 560), Image.Resampling.LANCZOS)
        with Image.open(diag_4st) as r2:
            im2 = ImageOps.contain(r2.convert("RGB"), (1320, 460), Image.Resampling.LANCZOS)
        ig2.paste(im1, ((1440 - im1.width) // 2, 470))
        ig2.paste(im2, ((1440 - im2.width) // 2, 1080))
        d2.rectangle([(1440 - im1.width) // 2, 470, (1440 + im1.width) // 2 - 1, 470 + im1.height - 1], outline=theme.pill_bg, width=4)
        d2.rectangle([(1440 - im2.width) // 2, 1080, (1440 + im2.width) // 2 - 1, 1080 + im2.height - 1], outline=theme.pill_bg, width=4)
        ig2 = cse.draw_branded_cover_overlay(
            ig2,
            theme=theme,
            layout="top_center",
            badge_text="HOW IT SAVES YOUR BAND",
            title_text="SLIDES PAST THE TEETH",
            sub_text="UPGRADED KEYCHAIN VERSION OF THE STRAW TRICK",
            bottom_pills=["ZERO SCISSORS", "REUSABLE"],
            scrim_opacity=0.80,
            scrim_frac=0.25,
        )
        ig2.save(ig_dir / "02_IG_HowItWorks_3x4.jpg", quality=95)

        # Slide 3: L50 angle close-up
        c_ang = td_p / "c_ang.jpg"
        _save_clean_4x3(ang_src, c_ang, (0.14, 0.14, 0.92, 0.94))
        pad3 = cse.pad_studio_asymmetric(Image.open(c_ang).convert("RGB"), top_frac=0.44, bot_frac=0.28, bg_rgb=(8, 18, 13))
        pad3 = cse.fit_crop(pad3, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        cse.draw_branded_cover_overlay(
            pad3,
            theme=theme,
            layout="top_center",
            badge_text="2 MAX-STRENGTH TOOLS",
            title_text="QUILL + SNAP CLAMSHELL",
            sub_text="100% SOLID LENGTHWISE STRENGTH  •  KEYRING READY",
            bottom_pills=["QUILL COLLAR (2.9g)", "CLAMSHELL (3.8g)"],
            scrim_opacity=0.85,
            scrim_frac=0.27,
        ).save(ig_dir / "03_IG_TwoToolsDetail_3x4.jpg", quality=95)

        # Slide 4: Build Plate proof
        with Image.open(plate_src) as raw_p:
            im_p = ImageOps.exif_transpose(raw_p).convert("RGB")
        pw, ph = im_p.size
        c_p = im_p.crop((int(pw * 0.08), int(ph * 0.18), int(pw * 0.94), int(ph * 0.90)))
        pad4 = cse.pad_studio_asymmetric(c_p, top_frac=0.36, bot_frac=0.22, bg_rgb=(8, 18, 13))
        pad4 = cse.fit_crop(pad4, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        cse.draw_branded_cover_overlay(
            pad4,
            theme=theme,
            layout="top_center",
            badge_text="3-PLATE BAMBU .3MF",
            title_text="23 MIN • ZERO SUPPORTS",
            sub_text="SOLO PLATES OR BOTH TOGETHER (45 MIN, 6.6g)",
            bottom_pills=["0.12mm SOLID", "FITS A1 MINI"],
            scrim_opacity=0.85,
            scrim_frac=0.27,
        ).save(ig_dir / "04_IG_BuildPlate_3x4.jpg", quality=95)

        # Slide 5: CTA End Card
        pad5 = cse.pad_studio_asymmetric(Image.open(c_obs).convert("RGB"), top_frac=0.44, bot_frac=0.30, bg_rgb=(8, 18, 13))
        pad5 = cse.fit_crop(pad5, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        cse.draw_branded_cover_overlay(
            pad5,
            theme=theme,
            layout="top_center",
            badge_text="FREE ON MAKERWORLD",
            title_text='COMMENT "WRISTBAND"',
            sub_text="GET THE FREE .3MF + PDF MANUAL  •  @COSPLAYDAD3D",
            bottom_pills=["LINK IN BIO", "SAVE FOR FESTIVAL SEASON"],
            scrim_opacity=0.86,
            scrim_frac=0.28,
        ).save(ig_dir / "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", quality=95)

        spec_web.src_path = str(hero_src)
        if registry_path.exists():
            cse.record_cover_in_registry(registry_path, spec_web)

    print("[MW_262 Covers + IG 3:4] Built 01_, 01b_, 02_, and 5 exact 1440x1920 3:4 IG slides.")


def build_gallery_slides(pkg_dir: Path, photos_dir: Path, mwr_dir: Path) -> None:
    theme = cse.CATEGORY_THEMES["mini_utility"]
    f_badge = cse.load_din(34, 700, 86)
    f_hdr = cse.load_din(74, 700, 84)
    f_sub = cse.load_din(34, 700, 86)
    f_pill_t = cse.load_din(30, 700, 86)
    f_pill_s = cse.load_din(24, 500, 90)

    def _draw_header(canvas: Image.Image, badge: str, title: str, subtitle: str) -> None:
        W, _ = canvas.size
        d = ImageDraw.Draw(canvas)
        d.rectangle([0, 0, W, 220], fill=(8, 16, 12))
        d.line([(0, 220), (W, 220)], fill=theme.pill_bg, width=4)
        bb = f_badge.getbbox(badge)
        bw, bh = bb[2] - bb[0] + 44, bb[3] - bb[1] + 20
        d.rounded_rectangle([60, 26, 60 + bw, 26 + bh], radius=bh // 2, fill=theme.pill_bg)
        d.text((60 + 22 - bb[0], 26 + 10 - bb[1]), badge, font=f_badge, fill=theme.pill_fg)
        d.text((60, 92), title, font=f_hdr, fill=(250, 252, 255))
        d.text((60, 174), subtitle, font=f_sub, fill=theme.subtitle_rgb)

    # ------------------------------------------------------------------
    # 06_Gallery_1_TwoTool_Feature_Callouts_4x3.jpg
    # ------------------------------------------------------------------
    hero_src = photos_dir / "01_EmberStage_HERO_0deg_catalog_white_4x3_2400x1800.jpg"
    canvas6 = Image.new("RGB", (2400, 1800), (10, 16, 13))
    with Image.open(hero_src) as raw:
        im_h = ImageOps.exif_transpose(raw).convert("RGB")
        hw, hh = im_h.size
        crop6 = im_h.crop((int(hw * 0.14), int(hh * 0.14), int(hw * 0.90), int(hh * 0.94)))
    sub6 = ImageOps.contain(crop6, (1320, 1180), Image.Resampling.LANCZOS)
    ox = (2400 - sub6.width) // 2
    oy = 270 + (1200 - sub6.height) // 2
    canvas6.paste(sub6, (ox, oy))
    _draw_header(
        canvas6,
        "REAL PRINT FEATURE MAP",
        "2 PROVEN WRISTBAND-SAVING TOOLS IN 1 KIT",
        "TOOL 1: ONE-PIECE QUILL COLLAR  •  TOOL 2: FLAT-PRINT MAX-STRENGTH SNAP CLAMSHELL",
    )

    line_layer = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    # sub6 pasted at x=[540..1860], y=[346..1394] (1320x1048)
    # Quill Collar upright nose is left-center ~(895, 760), oval base+eyelet ~(915, 1140)
    # Upper Clamshell propped top-right ~(1395, 680) with 4 alignment pins; Lower Clamshell bottom-right ~(1455, 965)
    callouts = [
        ((56, 330, 520, 470), (840, 665), (590, 400), "TOOL 1: SLANTED QUILL NOSE", "One-piece C-sleeve slips past clasp teeth"),
        ((56, 730, 520, 870), (755, 865), (590, 800), "RIBBED THUMB WINGS", "Comfortable push leverage • no slip"),
        ((56, 1130, 520, 1270), (935, 1085), (590, 1200), "KEYCHAIN EYELET", "Clips right onto your festival lanyard"),
        ((1880, 330, 2344, 470), (1415, 530), (1810, 400), "4 ALIGNMENT PINS", "Snaps halves cleanly around fabric tails"),
        ((1880, 730, 2344, 870), (1490, 720), (1810, 800), "DUAL KEYRING LOCK HOLES", "Keeps both halves together on your keys"),
        ((1880, 1130, 2344, 1270), (1495, 945), (1810, 1200), "TOOL 2: FLAT CLAMSHELL", "Prints flat so fibers run full length"),
    ]
    for (x0, y0, x1, y1), (tx, ty), (ex, ey), ctitle, csub in callouts:
        anchor_x = x1 if x1 < 1200 else x0
        anchor_y = (y0 + y1) // 2
        ld.line([(anchor_x, anchor_y), (ex, ey), (tx, ty)], fill=(*theme.pill_bg, 235), width=5)
        ld.ellipse([tx - 12, ty - 12, tx + 12, ty + 12], fill=(*theme.pill_bg, 255), outline=(255, 255, 255, 255), width=3)
        pd.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(13, 18, 22, 240), outline=(*theme.pill_bg, 255), width=4)
        pd.text((x0 + 24, y0 + 24), ctitle, font=f_pill_t, fill=(250, 252, 255, 255))
        pd.text((x0 + 24, y0 + 74), csub, font=f_pill_s, fill=(*theme.subtitle_rgb, 255))

    pd.rounded_rectangle([56, 1540, 2344, 1720], radius=24, fill=(13, 24, 18, 240), outline=(*theme.pill_bg, 200), width=3)
    pd.text(
        (110, 1574),
        "FAST MAX-STRENGTH PRINTS:   PLATE 1 QUILL (23 min, 2.9 g)   •   PLATE 2 CLAMSHELL (29 min, 3.8 g)   •   PLATE 3 BOTH (45 min, 6.6 g)",
        font=cse.load_din(33, 700, 84),
        fill=(250, 252, 255, 255),
    )
    pd.text(
        (110, 1638),
        "Saved Bambu Lab P2S .3MF: 0.12 mm layers • 6 wall loops • 100% aligned rectilinear infill • Zero supports & zero brim • Illustrated PDF Manual included",
        font=cse.load_din(27, 500, 90),
        fill=(*theme.subtitle_rgb, 255),
    )
    out6 = Image.alpha_composite(canvas6.convert("RGBA"), line_layer)
    out6 = Image.alpha_composite(out6, pill_layer).convert("RGB")
    out6.save(mwr_dir / "06_Gallery_1_TwoTool_Feature_Callouts_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 07_Gallery_2_How_It_Works_And_4Step_Guide_4x3.jpg
    # ------------------------------------------------------------------
    diag_how = pkg_dir / "02_Paint_And_Finish_Concepts" / "MW_262_Diagram_How_It_Works.png"
    diag_4st = pkg_dir / "02_Paint_And_Finish_Concepts" / "MW_262_Diagram_4Step_Guide.png"
    canvas7 = Image.new("RGB", (2400, 1800), (12, 18, 15))
    _draw_header(
        canvas7,
        "ILLUSTRATED HOW-TO GUIDE",
        "SLIDES PAST CLASP TEETH — ZERO SCISSORS NEEDED",
        "WORKS LIKE THE CLASSIC STRAW TRICK, ONLY STRONGER, SMOOTHER & KEYCHAIN-READY (PDF MANUAL INCLUDED)",
    )
    with Image.open(diag_how) as rh:
        im_how = ImageOps.contain(rh.convert("RGB"), (2240, 790), Image.Resampling.LANCZOS)
    with Image.open(diag_4st) as r4:
        im_4st = ImageOps.contain(r4.convert("RGB"), (2240, 620), Image.Resampling.LANCZOS)
    hx = (2400 - im_how.width) // 2
    canvas7.paste(im_how, (hx, 260))
    fx = (2400 - im_4st.width) // 2
    canvas7.paste(im_4st, (fx, 1100))
    d7 = ImageDraw.Draw(canvas7)
    d7.rectangle([hx, 260, hx + im_how.width - 1, 260 + im_how.height - 1], outline=theme.pill_bg, width=4)
    d7.rectangle([fx, 1100, fx + im_4st.width - 1, 1100 + im_4st.height - 1], outline=theme.pill_bg, width=4)
    canvas7.save(mwr_dir / "07_Gallery_2_How_It_Works_And_4Step_Guide_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 08_Gallery_3_TwoTools_CAD_Render_4x3.jpg (Explicitly Labeled CAD!)
    # ------------------------------------------------------------------
    cad_src = pkg_dir / "02_Paint_And_Finish_Concepts" / "MW_262_Hero_TwoTools_Studio.jpg"
    canvas8 = Image.new("RGB", (2400, 1800), (14, 18, 23))
    _draw_header(
        canvas8,
        "CAD RENDER  •  ALL 3 STL PARTS",
        "QUILL COLLAR + 2-HALF FLAT-PRINT SNAP CLAMSHELL",
        "LABELED CAD VIEW — QUILL: 40.0 x 16.0 x 28.0 mm  |  CLAMSHELL HALVES: 51.7 x 26.8 mm",
    )
    with Image.open(cad_src) as rc:
        cim = ImageOps.contain(ImageOps.exif_transpose(rc).convert("RGB"), (2260, 1460), Image.Resampling.LANCZOS)
    cx, cy = (2400 - cim.width) // 2, 250 + (1500 - cim.height) // 2
    canvas8.paste(cim, (cx, cy))
    ImageDraw.Draw(canvas8).rectangle([cx, cy, cx + cim.width - 1, cy + cim.height - 1], outline=theme.pill_bg, width=4)
    canvas8.save(mwr_dir / "08_Gallery_3_TwoTools_CAD_Render_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 09_Gallery_4_3Plate_MaxStrength_CAD_4x3.jpg (Explicitly Labeled CAD 3MF!)
    # ------------------------------------------------------------------
    pa_src = pkg_dir / "06_Bambu_3MF_Profile" / "MW_262_Festival_Wristband_Keepsake_Remover_3Plate_MaxStrength_PlateAudit_3D.jpg"
    canvas9 = Image.new("RGB", (2400, 1800), (14, 18, 23))
    _draw_header(
        canvas9,
        "CAD 3MF PLATE LAYOUT  •  3 PLATES",
        "QUILL ONLY (23m)  •  CLAMSHELL ONLY (29m)  •  COMBO (45m)",
        "LABELED CAD PREVIEW — ZERO SUPPORTS • ZERO BRIM • 0.12 mm LAYERS • ALL 3 PLATES FIT A1 MINI",
    )
    with Image.open(pa_src) as rp:
        pa = ImageOps.exif_transpose(rp).convert("RGB")
        pw_pa, ph_pa = pa.size
        # Show Plate 3 Combo (bottom band) + Plate 2 Clamshell (mid band)
        p2_band = pa.crop((0, int(ph_pa * 0.35), pw_pa, int(ph_pa * 0.67)))
        p3_band = pa.crop((0, int(ph_pa * 0.67), pw_pa, ph_pa))
    p2_fit = ImageOps.contain(p2_band, (2240, 600), Image.Resampling.LANCZOS)
    p3_fit = ImageOps.contain(p3_band, (2240, 620), Image.Resampling.LANCZOS)
    canvas9.paste(p3_fit, ((2400 - p3_fit.width) // 2, 260))
    canvas9.paste(p2_fit, ((2400 - p2_fit.width) // 2, 920))
    d9 = ImageDraw.Draw(canvas9)
    d9.rounded_rectangle([80, 1560, 2320, 1740], radius=22, fill=(13, 24, 18), outline=theme.pill_bg, width=3)
    d9.text(
        (130, 1592),
        "PLATE 1: Quill Collar (23 min, 2.89 g)   |   PLATE 2: Flat Clamshell (29 min, 3.83 g)   |   PLATE 3: Both Tools (45 min, 6.57 g)",
        font=cse.load_din(33, 700, 84),
        fill=(250, 252, 255),
    )
    d9.text(
        (130, 1656),
        "Saved Bambu Lab P2S .3MF: 0.12 mm layers (0.16 mm 1st layer) • 6 wall loops • 100% aligned rectilinear infill • PLA Tough+ / PETG",
        font=cse.load_din(27, 500, 90),
        fill=theme.subtitle_rgb,
    )
    canvas9.save(mwr_dir / "09_Gallery_4_3Plate_MaxStrength_CAD_4x3.jpg", quality=95, optimize=True)
    print("[MW_262 Gallery] Built 06_ Callouts, 07_ How-It-Works + 4-Step, 08_ CAD Render, 09_ 3-Plate Layout.")


def build_docs(pkg_dir: Path, mwr_dir: Path, ig_dir: Path) -> None:
    tags_str = ", ".join(TAGS_10)

    doc = docx.Document()
    h0 = doc.add_heading("MW_262 — MakerWorld Upload Answers (STAGE 2 COMPLETE)", level=0)
    h0.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_b = doc.add_paragraph()
    rb = p_b.add_run(
        "STAGE 2 COMPLETE: Real silk-gold EmberStage photos, 360-degree spin GIF (10_), Cover System v2.0 covers (01_/01b_/02_), "
        "4 clean un-annotated real-life photos (03_–05_), How-It-Works & 4-Step visual slides (06_–09_), "
        "verified 3-Plate Max-Strength .3MF, all 3 STLs, and Illustrated Beginner User Manual PDF (11_)!"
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
                "All 3 STL files in MakerWorld_Ready/: MW262_1_Quill_Collar_mm.stl, MW262_2A_Clamshell_Lower_Half_mm.stl, MW262_2B_Clamshell_Upper_Half_mm.stl",
            ],
            [
                "Raw File Note",
                "2 proven no-cut festival wristband removal tools: one-piece Quill Collar + flat-printed max-strength 2-half Snap Clamshell. Prints with zero supports and zero brim.",
            ],
            ["Laser & Cut model?", "No"],
        ],
    )

    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Slot", "Exact File in MakerWorld_Ready/", "Notes"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg (or alternate 01b_Cover_Web_Centered_4x3_2400x1800.jpg)", "Cover System v2.0 left_split hero (2400x1800)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Cover System v2.0 mobile vertical cover (1800x2400)"],
            [
                "* Real life photos (1–4)",
                "03_RealLife_1_GoldTools_EmberStage_Hero_4x3.jpg, 04_RealLife_2_GoldTools_Angle_L50deg_4x3.jpg, 04b_RealLife_3_GoldTools_FlatLay_4x3.jpg, 05_RealLife_4_BuildPlate_BambuPEI_Gold_4x3.jpg",
                "ZERO text, ZERO lines — genuine EmberStage + Bambu PEI build-plate photos",
            ],
            [
                "Model Pictures (Swipe Carousel)",
                "03_, 10_RealLife_360_Spin_4x3.gif, 07_Gallery_2_How_It_Works_And_4Step_Guide_4x3.jpg, 06_, 08_, 09_",
                "Put the looping spin GIF and How-It-Works 4-step guide right up front!",
            ],
            ["Documentation (PDF)", "11_DOC_Festival_Wristband_Remover_User_Manual.pdf", "Illustrated plain-English beginner manual with safety note & step-by-step instructions"],
            ["Step 3 Print Profile (.3mf)", TMF_NAME, "3-Plate Max-Strength Bambu Lab P2S profile (23m / 29m / 45m)"],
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
            ["Supported only through Bambu Handy?", "No"],
            ["Resulting License", "Standard Digital File License"],
            ["Visibility", "Public"],
            ["AI-Generated (AIGC)", "AIGC = NO (100% hand-coded parametric CAD — zero AI sculpts!)"],
            ["Join Exclusive Model Program", "Exclusive = ON (if keeping MakerWorld-exclusive; set Exclusive = OFF if cross-posting elsewhere)"],
        ],
    )

    desc_sections = [
        (
            "Save Your Favorite Concert & Festival Wristbands Whole — No Scissors!",
            "Don't cut off your favorite music festival or concert wristbands! Inside every sliding fabric clasp is a ring of tiny angled teeth "
            "that grab the cloth whenever you pull backward. This quick 2-tool keychain kit works like the classic drinking-straw trick, "
            "only stronger, smoother, reusable, and sized to clip right onto your keys or festival lanyard!",
        ),
        (
            "2 Proven Tools Included (Print Solo or Both Together)",
            "Both tools fit easily on an A1 Mini (180 x 180 mm) at 100% scale and print with zero supports and zero brim:\n"
            "- Plate 1 — Tool 1: The Quill Collar (23 min, 2.89 g PLA): One-piece standing C-sleeve (40.0 x 16.0 x 28.0 mm) with a slanted smooth nose, winged thumb grip, and keychain eyelet.\n"
            "- Plate 2 — Tool 2: Flat-Print Snap Clamshell (29 min, 3.83 g PLA): Strongest pure-FDM option! Both halves (51.7 x 26.8 x 5.35 mm and 49.7 x 26.8 x 2.80 mm) print flat so fibers run full length down the nose; 4 alignment pins snap cleanly over the ribbon tails and dual rear keyring holes keep both halves together.\n"
            "- Plate 3 — Combo Plate: Both Tools Together (45 min, 6.57 g PLA): Print Tool 1 and Tool 2 side-by-side so you can test both styles and keep a spare!",
        ),
        (
            "Max-Strength Print Settings (Already Tuned in the .3MF!)",
            "- Printer & Plate: Saved for Bambu Lab P2S 0.4 nozzle on a Textured PEI Plate (all 3 plates fit A1 Mini, A1, P1S, P1P, X1C, H2D, and H2S at 100% scale!)\n"
            "- Layer Height: 0.12 mm layer height (0.16 mm initial layer) for silky-smooth nose walls\n"
            "- Walls & Infill: 6 wall loops, 100% aligned rectilinear infill (8 top & bottom layers for solid lengthwise strength)\n"
            "- Supports & Brim: Support-free (no supports), no brim\n"
            "- Filament Tips: Saved with Bambu PLA Tough+ / Bambu PLA Basic (PLA) — PETG or PCTG is also awesome for extra slickness and repeat use! Skip soft TPU (too bendy). *(Shown in silk gold for studio photography — for heavy daily use, print in Tough PLA or PETG!)*",
        ),
        (
            "Safety First & Included Illustrated Manual",
            "If a wristband is painfully tight or restricting circulation, never fight the clasp — use blunt safety scissors flat away from skin. "
            "For normal snug festival bands, check the included Illustrated User Manual PDF in Documentation below for the 4-step Method 1 & Method 2 guide!",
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
    p_bt.add_run("Boost Title (47/60 chars): ").bold = True
    p_bt.add_run("Saved Your Festival Wristband? Toss a Boost! 🎶")
    p_bm = doc.add_paragraph()
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "If this quick 2-tool kit saved your favorite concert or festival wristband intact, a Boost or photo of your saved keepsake makes my day! "
        "Drop a comment with which festival band you rescued!"
    )

    doc.add_heading("Section 5 — Step 3 (Add Print Profile ->) Answers", level=1)
    _add_styled_table(
        doc,
        ["Print Profile Field", "Copy-Paste Value"],
        [
            [".3MF File to Upload", TMF_NAME],
            [f"Print Profile Name [{len(PROFILE_NAME)}/50]", PROFILE_NAME],
            ["Print Profile Cover Photo", "05_RealLife_4_BuildPlate_BambuPEI_Gold_4x3.jpg"],
            [
                "Print Profile Description",
                "Verified 3-plate max-strength profile for Bambu Lab P2S 0.4 nozzle on a Textured PEI Plate using Bambu PLA Tough+ / Bambu PLA Basic (PLA — PETG/PCTG works great too!). "
                "0.12 mm layer height (0.16 mm initial layer), 6 wall loops, 100% aligned rectilinear infill, support-free (no supports), no brim. "
                "Plate 1 prints Tool 1 Quill Collar (23 min, 2.89 g); Plate 2 prints Tool 2 Flat-Print Clamshell (29 min, 3.83 g); Plate 3 prints Both Tools together (45 min, 6.57 g). All 3 plates fit A1 Mini at 100% scale!",
            ],
        ],
    )

    full_txt = "\n".join(
        [p.text for p in doc.paragraphs]
        + [c.text for t in doc.tables for r in t.rows for c in r.cells]
    )
    check_no_jargon(full_txt, "MW_262 Upload DOCX")
    assert_ip_safe(full_txt, "MW_262 Upload DOCX")
    doc.save(mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # MODEL_LISTING.md synced 1:1
    md_lines = [
        f"# {MODEL_FOLDER}",
        "",
        "> **Status:** `STAGE 2 COMPLETE — REAL GOLD EMBERSTAGE PHOTOS, 360 SPIN GIF, COVERS, 3-PLATE MAX-STRENGTH .3MF & PDF MANUAL READY`",
        "",
        f"- Primary Title ({len(TITLES[0])}/50): {TITLES[0]}",
        f"- Category: {CATEGORY_LIVE}",
        f"- Tags: {tags_str}",
        "- License: Standard Digital File License (`Bambu Handy Only = No`)",
        "- AIGC: `AIGC = NO` (100% hand-coded parametric CAD) | `Exclusive = ON` (if MakerWorld-exclusive; `Exclusive = OFF` if cross-posting)",
        f"- 3MF Profile: `{TMF_NAME}` (`Bambu Lab P2S 0.4 nozzle`, `Textured PEI Plate`, `Bambu PLA Tough+` / `Bambu PLA Basic` (`PLA`), `0.12 mm` layer height (`0.16 mm` initial layer), `6 wall loops`, `100% aligned rectilinear` infill, support-free (no supports), no brim, `3` plates — all 3 plates fit `A1 Mini` at `100%` scale).",
        "",
        "## Included STL Files & Verified Bambu Studio Plates",
        "1. `MW262_1_Quill_Collar_mm.stl` — **Tool 1 Quill Collar** (`40.0 x 16.0 x 28.0 mm`, `3,622` tris) — **Plate 1:** `23 min`, `2.89 g`",
        "2. `MW262_2A_Clamshell_Lower_Half_mm.stl` + `MW262_2B_Clamshell_Upper_Half_mm.stl` — **Tool 2 Flat-Print Clamshell** (`51.7 x 26.8 x 5.35 mm` & `49.7 x 26.8 x 2.80 mm`, `2,502` & `2,518` tris) — **Plate 2:** `29 min`, `3.83 g`",
        "3. **Plate 3 Combo (Both Tools Together):** `45 min`, `6.57 g`",
    ]
    md_text = "\n".join(md_lines) + "\n"
    check_no_jargon(md_text, "MW_262 MODEL_LISTING.md")
    assert_ip_safe(md_text, "MW_262 MODEL_LISTING.md")
    (pkg_dir / "MODEL_LISTING.md").write_text(md_text, encoding="utf-8")

    # Instagram Instructions DOCX
    ig_doc = docx.Document()
    ig_doc.add_heading("MW_262 — Instagram Carousel & Reels Instructions (STAGE 2 COMPLETE)", level=0)
    _add_styled_table(
        ig_doc,
        ["Slide", "File Name", "Notes"],
        [
            ["Slide 1 (Hero)", "01_IG_Hero_3x4.jpg", "Silk-gold 2-tool festival wristband remover studio hero"],
            ["Slide 2", "02_IG_HowItWorks_3x4.jpg", "Visual diagram: how the smooth shield slides past clasp teeth"],
            ["Slide 3", "03_IG_TwoToolsDetail_3x4.jpg", "Quill Collar + flat-printed max-strength Snap Clamshell close-up"],
            ["Slide 4", "04_IG_BuildPlate_3x4.jpg", "Real Bambu PEI build plate — 23 min, zero supports, fits A1 Mini"],
            ["Slide 5 (CTA)", "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", "@CosplayDad3D Free on MakerWorld CTA (Comment WRISTBAND)"],
            ["Bonus Reel", "06_IG_Reel_WristbandRemover_360Spin.mp4", "7-second real-print 360 hero arc video"],
        ],
    )
    ig_doc.add_heading("Copy-Paste Organic Caption", level=1)
    ig_doc.add_paragraph("--- START COPY ---")
    ig_doc.add_paragraph(
        "Stop cutting off your favorite festival and concert wristbands! 🎶✂️❌\n\n"
        "I designed a 2-tool keychain keepsake remover kit that works like the classic straw trick — only stronger, smoother, and reusable. "
        "It slides cleanly between the woven ribbon and the hidden plastic clasp teeth so your band comes off completely undamaged!\n\n"
        "Both tools included FREE on MakerWorld (0.12 mm layers, 6 wall loops, 100% aligned rectilinear infill, zero supports, fits A1 Mini & Bambu Lab P2S):\n"
        "• Tool 1: One-Piece Quill Collar (23 min, 2.9 g)\n"
        "• Tool 2: Flat-Print Max-Strength Snap Clamshell (29 min, 3.8 g)\n"
        "• Illustrated Step-by-Step PDF User Manual included!\n\n"
        'Comment "WRISTBAND" and I\'ll DM you the free MakerWorld link (or tap link in bio @CosplayDad3D)!\n\n'
        "#3dprinting #3dprinted #musicfestival #concertkeepsake #practicalprint #edc #keychain #makerworld #diy #cosplaydad3d"
    )
    ig_doc.add_paragraph("--- END COPY ---")
    ig_txt = "\n".join(
        [p.text for p in ig_doc.paragraphs]
        + [c.text for t in ig_doc.tables for r in t.rows for c in r.cells]
    )
    check_no_jargon(ig_txt, "MW_262 IG DOCX")
    assert_ip_safe(ig_txt, "MW_262 IG DOCX")
    ig_doc.save(ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    print("[MW_262 Docs] Built Upload Answers, MODEL_LISTING.md, and IG Instructions.")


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

    # 1. Copy verified .3mf + all 3 STLs
    shutil.copy2(tmf_src, mwr_dir / TMF_NAME)
    for sp in sorted(stl_src.glob("*.stl")):
        shutil.copy2(sp, mwr_dir / sp.name)

    # 2. Stage 4 clean un-annotated 2400x1800 real-life photos (03_–05_)
    _save_clean_4x3(photos_dir / "01_EmberStage_HERO_0deg_catalog_white_4x3_2400x1800.jpg", mwr_dir / "03_RealLife_1_GoldTools_EmberStage_Hero_4x3.jpg", (0.10, 0.10, 0.94, 0.94))
    _save_clean_4x3(photos_dir / "04_EmberStage_Shot04_L50deg_sculpted_obsidian_4x3_2400x1800.jpg", mwr_dir / "04_RealLife_2_GoldTools_Angle_L50deg_4x3.jpg", (0.10, 0.10, 0.94, 0.94))
    _save_clean_4x3(photos_dir / "05_EmberStage_Shot05_FlatLay_raking_right_4x3_2400x1800.jpg", mwr_dir / "04b_RealLife_3_GoldTools_FlatLay_4x3.jpg", (0.18, 0.24, 0.86, 0.80))
    _save_clean_4x3(photos_dir / "WIP_BuildPlate_Gold_02_3Q_QuillPost_IMG_5887.jpg", mwr_dir / "05_RealLife_4_BuildPlate_BambuPEI_Gold_4x3.jpg", (0.0, 0.14, 1.0, 0.88))

    # 3. Build Cover System v2.0 covers + 5 native 3:4 IG slides
    build_covers_and_ig(pkg_dir, photos_dir, mwr_dir, ig_dir, registry_path)

    # 4. Build Gallery Story Slides (06_–09_)
    build_gallery_slides(pkg_dir, photos_dir, mwr_dir)

    # 5. Build looping 360-arc GIF (10_) + stage clean IG Reel MP4
    spin_mw = photos_dir / "06_EmberStage_360_Spin_4x3.mp4"
    spin_ig = ig_dir / "_EmberStage_4x5_Sources" / "06_EmberStage_360_Spin_4x5.mp4"
    make_spin_gif(spin_mw, mwr_dir / "10_RealLife_360_Spin_4x3.gif")
    if spin_ig.exists():
        shutil.copy2(spin_ig, ig_dir / "06_IG_Reel_WristbandRemover_360Spin.mp4")

    # 6. Stage Illustrated Beginner User Manual PDF (11_)
    pdf_src = guide_dir / "MW_262_Festival_Wristband_Remover_User_Manual.pdf"
    assert pdf_src.exists(), f"Missing manual PDF: {pdf_src}"
    shutil.copy2(pdf_src, mwr_dir / "11_DOC_Festival_Wristband_Remover_User_Manual.pdf")

    # 7. Build Upload Answers DOCX, MODEL_LISTING.md, & IG Instructions
    build_docs(pkg_dir, mwr_dir, ig_dir)

    # 8. Build Facebook_And_Community_Ready/ & sync boilerplate slicer line 1:1 to .3mf!
    fb_script = ws / "scripts" / "build_facebook_community_ready.py"
    subprocess.run([sys.executable, str(fb_script), MODEL_FOLDER, "--archetype", "utility_parametric"], check=True)
    fb_dir = pkg_dir / "Facebook_And_Community_Ready"
    shutil.copy2(spin_mw, fb_dir / "04_FB_Clean_Video.mp4")
    shutil.copy2(mwr_dir / "03_RealLife_1_GoldTools_EmberStage_Hero_4x3.jpg", fb_dir / "01_FB_Hero_RealPrint.jpg")
    shutil.copy2(mwr_dir / "05_RealLife_4_BuildPlate_BambuPEI_Gold_4x3.jpg", fb_dir / "02_FB_Bambu_PEI_BuildPlate.jpg")
    shutil.copy2(mwr_dir / "04_RealLife_2_GoldTools_Angle_L50deg_4x3.jpg", fb_dir / "03_FB_Context_Or_WIP_Detail.jpg")

    fb_docx = fb_dir / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.exists():
        fdoc = docx.Document(fb_docx)
        repl_pairs = [
            ("0.16 mm – 0.20 mm layers | 3 walls | 10%–15% Gyroid", "0.12 mm layers | 6 wall loops | 100% aligned rectilinear infill"),
            ("0.16 mm – 0.20 mm layer height, 3 walls, 10%–15% Gyroid", "0.12 mm layer height, 6 wall loops, 100% aligned rectilinear infill"),
            ("0.16 mm - 0.20 mm layers | 3 walls | 10%-15% Gyroid", "0.12 mm layers | 6 wall loops | 100% aligned rectilinear infill"),
            ("Organic Tree Supports on Bambu Textured PEI", "No Supports (Support-Free) on Bambu Textured PEI"),
            ("Organic Tree Supports", "No Supports (Support-Free)"),
            ("PLA / Silk PLA", "Bambu PLA Tough+ (PLA) / PETG"),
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

    print(f"\n[MW_262 STAGE 2 COMPLETE] -> {pkg_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
