#!/usr/bin/env python3
"""
Builds the Complete Stage-2 Three-Folder Distribution Package for
`MW_99_Baroque_Diamond_Filigree_Ponytail_Crest`:
  1. Upgrades `07_Real_Print_Photos/` + `Instagram_Ready/_EmberStage_4x5_Sources/` with our
     5 sharpest, tightly cropped, cord-free, turntable-rim-free physical studio shots from
     `99_Raw_Originals_Backup/Studio_Captures/MW_99_Baroque_Diamond_Filigree_Ponytail_Crest/`.
  2. Builds/verifies BOTH CLI-verified Native Bambu Studio 3-Plate `.3mf` Profiles
     (`A1 Mini 180x180` + `P2S/X1C/P1S/A1 256x256`) in `06_Bambu_3MF_Profile/`.
  3. Builds a Rule-D Multi-Light Directional Studio Relighting + Breathing Macro Zoom Sweep
     (`10_Gallery_5_Metallic_Relighting_Sweep.gif` < 12 MB, `10b_...4x3.mp4`, and
     `Instagram_Ready/03_IG_Metallic_Relighting_Reel_4x5_1080x1350.mp4`).
  4. Generates the Illustrated 2-Page Pinning, Wig-Mounting & Print Guide (`.docx` + `.pdf`
     via Word COM) in `08_Build_Guide/` and copies the `.pdf` into `MakerWorld_Ready/`.
  5. Generates Flat Numbered `MakerWorld_Ready/` (`00_` upload answers docx with Exclusive Program
     ON / AIGC No verified for 100% hand-coded Python CAD, `01_`/`01b_` & `02_`/`02b_` covers,
     `03_`–`05b_` clean un-annotated real photos, `06_`–`10b_` 2400x1800 gallery/callout slides,
     `11_DOC_` PDF Guide, both `.3mf` files, and all 3 watertight `.stl` files).
  6. Generates Native `1440x1800` (4:5) `Instagram_Ready/` Carousel + Reel MP4 + `.docx` Guide.
  7. Builds Clean Un-Annotated `Facebook_And_Community_Ready/` Brag Kit via
     `scripts/build_facebook_community_ready.py MW_99 --archetype cosplay_led`.
  8. Updates `MODEL_LISTING.md`.
"""

from __future__ import annotations

import io
import math
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import docx
import numpy as np
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw99_bambu_3mf import OUT_3MF_A1M, OUT_3MF_P2S, build_all_mw99_3mfs  # noqa: E402
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
RENDERS_DIR = PROJ_DIR / "04_Blender_Working" / "_mw99_mwr_renders"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
PHOTOS_DIR = PROJ_DIR / "07_Real_Print_Photos"
DOCS_DIR = PROJ_DIR / "08_Build_Guide"
MW_DIR = PROJ_DIR / "MakerWorld_Ready"
IG_DIR = PROJ_DIR / "Instagram_Ready"
IG_SRC_DIR = IG_DIR / "_EmberStage_4x5_Sources"
RAW_BAK_DIR = DRIVE_ROOT / "99_Raw_Originals_Backup" / "Studio_Captures" / "MW_99_Baroque_Diamond_Filigree_Ponytail_Crest"

STL_WIGMOUNT = STL_DIR / "Baroque_Diamond_Crest_180mm_Curved_WigMount_mm.stl"
STL_HARDWARE = STL_DIR / "Baroque_Diamond_Crest_Wig_Hardware_Kit_mm.stl"
STL_CLEAN = STL_DIR / "Baroque_Diamond_Crest_180mm_Curved_Clean_mm.stl"
LIFESTYLE_SRC = CONCEPT_DIR / "01_MW99_CosplayVanity_Lifestyle_Img2Img_4x3.jpg"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

# Palette: Baroque Obsidian Velvet + MakerWorld Emerald + Champagne Gold + Ice Silver-Cyan
C_EMERALD = (20, 202, 118)
C_GOLD = (232, 179, 86)
C_CYAN = (66, 206, 245)
C_VELVET = (8, 10, 14)
C_CARD = (13, 17, 25)


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_crop(im: Image.Image, tw: int, th: int, focus_xy=(0.50, 0.50), zoom: float = 1.0) -> Image.Image:
    w, h = im.size
    tr, sr = tw / float(th), w / float(h)
    if sr > tr:
        ch = h / zoom
        cw = ch * tr
    else:
        cw = w / zoom
        ch = cw / tr
    cx, cy = focus_xy[0] * w, focus_xy[1] * h
    x0 = int(round(np.clip(cx - cw / 2.0, 0, w - cw)))
    y0 = int(round(np.clip(cy - ch / 2.0, 0, h - ch)))
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize((tw, th), Image.Resampling.LANCZOS)


def pad_dark_4side(im: Image.Image, top_frac=0.14, bot_frac=0.04, side_frac=0.04, bg_rgb=C_VELVET) -> Image.Image:
    w, h = im.size
    pt, pb, ps = int(round(h * top_frac)), int(round(h * bot_frac)), int(round(w * side_frac))
    out = Image.new("RGB", (w + 2 * ps, h + pt + pb), bg_rgb)
    out.paste(im, (ps, pt))
    arr = np.asarray(out, dtype=np.float32).copy()
    bg = np.array(bg_rgb, dtype=np.float32)
    if pt > 0:
        band = max(24, int(h * 0.11))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy] = bg * (1.0 - t) + arr[pt + dy] * t
    if pb > 0:
        band = max(24, int(h * 0.10))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + h - 1 - dy] = bg * (1.0 - t) + arr[pt + h - 1 - dy] * t
    if ps > 0:
        band_x = max(20, int(w * 0.08))
        for dx in range(band_x):
            t = dx / float(band_x)
            t = t * t * (3.0 - 2.0 * t)
            arr[:, ps + dx] = bg * (1.0 - t) + arr[:, ps + dx] * t
            arr[:, ps + w - 1 - dx] = bg * (1.0 - t) + arr[:, ps + w - 1 - dx] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_top_scrim(im: Image.Image, frac=0.28, opacity=0.90) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((frac - yy) / (frac * 0.56), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac=0.83, opacity=0.86) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - start_frac) / (1.0 - start_frac), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[8.0, 10.0, 14.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_header_and_pills(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    sub_text: str,
    bottom_pills: list[str] | None = None,
    top_scrim_frac: float = 0.28,
    pill_accent: tuple[int, int, int] = C_EMERALD,
) -> Image.Image:
    w, h = im.size
    work = apply_top_scrim(im, frac=top_scrim_frac, opacity=0.90)
    if bottom_pills:
        work = apply_bottom_scrim(work, start_frac=0.84, opacity=0.84)
    work = work.convert("RGBA")

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # Top safe margin >= 5.5% (MakerWorld UI badge clearance!)
    top_y = int(round(h * 0.056))
    is_tall = h > w

    # 1. Top Stadium Pill Badge
    b_sz = int(round(w * (0.023 if is_tall else 0.0172)))
    f_badge = load_din(b_sz, 700, 86)
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(b_sz * 1.15), int(b_sz * 0.44)
    pw, ph = bw + 2 * pad_x, bh + 2 * pad_y
    px0 = (w - pw) // 2
    od.rounded_rectangle([px0, top_y, px0 + pw, top_y + ph], radius=ph // 2, fill=(*pill_accent, 255))
    od.text((px0 + pad_x - bb[0], top_y + pad_y - bb[1]), badge_text, font=f_badge, fill=(7, 22, 16, 255))

    # 2. Giant Pure-White Headline (auto-fit <= 89% width)
    t_sz = int(round(w * (0.074 if is_tall else 0.060)))
    while t_sz > 46:
        f_title = load_din(t_sz, 700, 82)
        tb = f_title.getbbox(title_text)
        if (tb[2] - tb[0]) <= int(w * 0.89):
            break
        t_sz -= 4
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    ty = top_y + ph + int(h * 0.016)
    tx = (w - tw) // 2 - tb[0]

    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    sh_draw.text((tx, ty - tb[1] + 5), title_text, font=f_title, fill=(0, 0, 0, 215))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=9))
    work = Image.alpha_composite(work, sh_layer)
    od.text((tx, ty - tb[1]), title_text, font=f_title, fill=(250, 252, 255, 255))

    # 3. Warm Gold Subheadline (auto-fit <= 89% width)
    s_sz = int(round(w * (0.031 if is_tall else 0.0245)))
    while s_sz > 24:
        f_sub = load_din(s_sz, 700, 86)
        sb = f_sub.getbbox(sub_text)
        if (sb[2] - sb[0]) <= int(w * 0.89):
            break
        s_sz -= 2
    sw, _ = sb[2] - sb[0], sb[3] - sb[1]
    sy = ty + th + int(h * 0.014)
    sx = (w - sw) // 2 - sb[0]
    od.text((sx, sy - sb[1] + 2), sub_text, font=f_sub, fill=(0, 0, 0, 185))
    od.text((sx, sy - sb[1]), sub_text, font=f_sub, fill=(*C_GOLD, 255))

    # 4. Bottom Dark-Glass Feature Pills (safe >= 5.5% from bottom)
    if bottom_pills:
        p_sz = int(round(w * (0.022 if is_tall else 0.0170)))
        f_p = load_din(p_sz, 700, 86)
        gap = int(w * 0.015)
        specs = []
        total_w = 0
        for txt in bottom_pills:
            pb = f_p.getbbox(txt)
            pw_i = (pb[2] - pb[0]) + int(p_sz * 1.85)
            ph_i = (pb[3] - pb[1]) + int(p_sz * 0.92)
            specs.append((txt, pb, pw_i, ph_i))
            total_w += pw_i
        total_w += gap * (len(specs) - 1)
        cur_x = (w - total_w) // 2
        bot_y = int(round(h * 0.942)) - specs[0][3]
        for idx, (txt, pb, pw_i, ph_i) in enumerate(specs):
            bdr = C_EMERALD if idx == 0 else (C_GOLD if idx == 1 else C_CYAN)
            od.rounded_rectangle([cur_x, bot_y, cur_x + pw_i, bot_y + ph_i], radius=ph_i // 2, fill=(10, 14, 21, 226), outline=(*bdr, 238), width=3)
            od.text((cur_x + (pw_i - (pb[2] - pb[0])) // 2 - pb[0], bot_y + (ph_i - (pb[3] - pb[1])) // 2 - pb[1]), txt, font=f_p, fill=(244, 248, 255, 255))
            cur_x += pw_i + gap

    return Image.alpha_composite(work, ov).convert("RGB")


def draw_label_pill(
    im: Image.Image,
    cx: int,
    cy: int,
    text: str,
    border_rgb: tuple[int, int, int] = C_EMERALD,
    size: int = 28,
) -> Image.Image:
    work = im.convert("RGBA")
    ov = Image.new("RGBA", work.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    f = load_din(size, 700, 86)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = tw + int(size * 1.50), th + int(size * 0.76)
    x0, y0 = int(cx - pw // 2), int(cy - ph // 2)
    od.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=ph // 2, fill=(10, 14, 20, 238), outline=(*border_rgb, 248), width=3)
    od.text((x0 + (pw - tw) // 2 - bb[0], y0 + (ph - th) // 2 - bb[1]), text, font=f, fill=(246, 250, 255, 255))
    return Image.alpha_composite(work, ov).convert("RGB")


def draw_callout_cards(im: Image.Image, callouts: list[dict]) -> Image.Image:
    """Two-pass non-crossing radial callouts: Pass 1 lines/dots, Pass 2 rounded cards."""
    w, h = im.size
    work = im.convert("RGBA")
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_t = load_din(29, 700, 84)
    f_s = load_din(22, 600, 88)

    for c in callouts:
        tx, ty = c["target"]
        x0, y0, x1, y1 = c["box"]
        ex, ey = c["elbow"]
        acc = c["accent"]
        ax = x0 if tx < x0 else (x1 if tx > x1 else (x0 + x1) // 2)
        ay = (y0 + y1) // 2
        ld.line([(ax, ay), (ex, ey), (tx, ty)], fill=(0, 0, 0, 185), width=8)
        ld.line([(ax, ay), (ex, ey), (tx, ty)], fill=(*acc, 245), width=4)
        ld.ellipse([tx - 13, ty - 13, tx + 13, ty + 13], fill=(10, 14, 20, 238), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=(250, 252, 255, 255))

        pd.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(10, 14, 21, 240), outline=(*acc, 245), width=3)
        tb = f_t.getbbox(c["title"])
        sb = f_s.getbbox(c["sub"])
        pad_l = 20
        pd.text((x0 + pad_l - tb[0], y0 + 16 - tb[1]), c["title"], font=f_t, fill=(248, 251, 255, 255))
        pd.text((x0 + pad_l - sb[0], y0 + 54 - sb[1]), c["sub"], font=f_s, fill=(*acc, 255))

    work = Image.alpha_composite(work, line_layer)
    work = Image.alpha_composite(work, pill_layer)
    return work.convert("RGB")


# ==============================================================================
# 1. CURATE & UPGRADE REAL EMBERSTAGE PHOTOS (ZERO CORD, ZERO TURNTABLE RIM!)
# ==============================================================================
def polish_raw_crest_shot(
    src_path: Path,
    crop_box: tuple[int, int, int, int],
    out_size: tuple[int, int] = (2400, 1800),
    clean_upper_left_cord: bool = True,
    bright_boost: float = 1.04,
    contrast_boost: float = 1.06,
) -> Image.Image:
    """Tightly frame real EmberStage shot on the physical print, removing cord & turntable rim with zero halos."""
    im = Image.open(src_path).convert("RGB")
    cropped = im.crop(crop_box).resize(out_size, Image.Resampling.LANCZOS)
    arr = np.asarray(cropped, dtype=np.float32)

    # Despeckle isolated bright dust ONLY on dark background velvet (luma < 44) — zero pixels of crest touched!
    med_im = cropped.filter(ImageFilter.MedianFilter(size=9))
    med = np.asarray(med_im, dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    med_luma = 0.299 * med[:, :, 0] + 0.587 * med[:, :, 1] + 0.114 * med[:, :, 2]
    speck = (med_luma < 44.0) & ((luma - med_luma) > 10.5)
    arr = np.where(speck[:, :, None], med, arr)

    # Remove faint cord tip strictly inside upper-left dark velvet corner (outside felt circle)
    if clean_upper_left_cord:
        h, w, _ = arr.shape
        yy, xx = np.mgrid[0:h, 0:w]
        # Felt pad edge curves down-left; the cord sits strictly in the upper-left dark velvet triangle!
        # Mask: x < 0.19*w, y < 0.44*h, and dark surrounding median (med_luma < 56 -> guarantees 0 felt/crest pixels touched!)
        in_ul = (xx < int(w * 0.19)) & (yy < int(h * 0.44)) & (yy < int(h * 0.46) - xx * 0.65)
        cord_zone = in_ul & (med_luma < 56.0)
        # Smooth feathered blend into deep natural velvet black-charcoal matching the surrounding corner
        velvet_tone = np.array([[[16.0, 16.0, 15.0]]], dtype=np.float32)
        mask_f = Image.fromarray((cord_zone.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(radius=8))
        alpha = (np.asarray(mask_f, dtype=np.float32) / 255.0)[:, :, None]
        arr = arr * (1.0 - alpha) + velvet_tone * alpha

    # Continuous gentle deep-shadow toe pull on outer dark background (zero spatial mask -> zero halos!)
    clean_luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    bg_weight = np.clip((38.0 - clean_luma) / 24.0, 0.0, 1.0)
    arr = arr * (1.0 - 0.32 * bg_weight[:, :, None])

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if bright_boost != 1.0:
        out = ImageEnhance.Brightness(out).enhance(bright_boost)
    if contrast_boost != 1.0:
        out = ImageEnhance.Contrast(out).enhance(contrast_boost)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.25, percent=40, threshold=3))
    return out


def prepare_curated_real_photos() -> dict[str, Image.Image]:
    """Load our newly painted antique silver + warm bronze patina EmberStage shots from 07_Real_Print_Photos/."""
    im_hero = Image.open(PHOTOS_DIR / "01_EmberStage_HERO_0deg_ring_top_painted_4x3_2400x1800.jpg").convert("RGB")
    im_cat  = Image.open(PHOTOS_DIR / "02_EmberStage_Shot02_0deg_catalog_white_painted_4x3_2400x1800.jpg").convert("RGB")
    im_l28  = Image.open(PHOTOS_DIR / "03_EmberStage_Shot03_L28deg_catalog_white_painted_4x3_2400x1800.jpg").convert("RGB")
    im_r50  = Image.open(PHOTOS_DIR / "04_EmberStage_Shot04_R50deg_ring_top_painted_4x3_2400x1800.jpg").convert("RGB")
    im_l50  = Image.open(PHOTOS_DIR / "05_EmberStage_Shot05_L50deg_ring_top_painted_4x3_2400x1800.jpg").convert("RGB")
    im_mac  = Image.open(PHOTOS_DIR / "05b_EmberStage_Macro_0deg_ring_top_painted_4x3_2400x1800.jpg").convert("RGB")
    print("[REAL PHOTOS] Loaded 6 newly painted silver/bronze EmberStage shots from 07_Real_Print_Photos/", flush=True)
    return {
        "hero": im_hero,
        "catalog": im_cat,
        "left28": im_l28,
        "right50": im_r50,
        "left50": im_l50,
        "macro": im_mac,
    }


# ==============================================================================
# 2. RULE-D REAL PAINTED HERO-ARC TURNAROUND (GIF + 4:3 MP4 + 4:5 IG REEL)
# ==============================================================================
def build_relighting_sweep_media(photos: dict[str, Image.Image]) -> tuple[Path, Path, Path]:
    """
    Uses our real painted `06_EmberStage_Hero_Arc_4x3.mp4` & `4x5.mp4` captures
    (Rule-D audited: clean front-arc sweep [0.3s..3.5s] passing dead-center symmetrical at t_hero=1.5s!)
    to build an optical-flow 60fps sinusoidal pendulum opening dead-center on Frame 1:
      - MakerWorld 4:3 GIF (< 13.5 MB, 1 seamless 6.4s pendulum cycle)
      - MakerWorld & FB 4:3 MP4 (1280x960 @ 30 fps, 2 seamless cycles = 12.8s)
      - Instagram 4:5 Reel MP4 (1080x1350 @ 30 fps, 2 seamless cycles = 12.8s)
    """
    # Clean out legacy stationary-relight files if present
    for old_f in (
        MW_DIR / "10_Gallery_5_Metallic_Relighting_Sweep.gif",
        MW_DIR / "10b_Metallic_Relighting_Sweep_4x3.mp4",
        IG_DIR / "03_IG_Metallic_Relighting_Reel_4x5_1080x1350.mp4",
    ):
        if old_f.exists():
            old_f.unlink()

    out_gif = MW_DIR / "10_Gallery_5_Painted_Hero_Arc_Spin.gif"
    out_mp4_mw = MW_DIR / "10b_Painted_Hero_Arc_Spin_4x3.mp4"
    out_mp4_ig = IG_DIR / "03_IG_Painted_Hero_Arc_Reel_4x5_1080x1350.mp4"

    src_4x3 = PHOTOS_DIR / "06_EmberStage_Hero_Arc_4x3.mp4"
    src_4x5 = IG_SRC_DIR / "06_EmberStage_Hero_Arc_4x5.mp4"
    t_start, t_end, t_hero = 0.25, 3.50, 1.50

    def polish_frame(im: Image.Image) -> Image.Image:
        arr = np.asarray(im.convert("RGB"), dtype=np.float32)
        lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        bg_w = np.clip((38.0 - lum) / 24.0, 0.0, 1.0)
        arr = arr * (1.0 - 0.28 * bg_w[..., None])
        return ImageEnhance.Contrast(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))).enhance(1.04)

    def extract_60fps(src_mp4: Path, out_w: int, out_h: int) -> list[Image.Image]:
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            interp = tdp / "interp60.mp4"
            vf = f"scale={out_w}:{out_h}:flags=lanczos,minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
            subprocess.run(
                ["ffmpeg", "-y", "-ss", f"{t_start:.2f}", "-t", f"{t_end - t_start:.2f}", "-i", str(src_mp4),
                 "-vf", vf, "-an", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", str(interp)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            subprocess.run(["ffmpeg", "-y", "-i", str(interp), "-q:v", "2", str(tdp / "f_%04d.jpg")], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            files = sorted(tdp.glob("f_*.jpg"))
            if len(files) > 20:
                files = files[1:-1]
            return [polish_frame(Image.open(p)) for p in files]

    def sample_pendulum(n_src: int, n_per_cycle: int, cycles: int) -> list[int]:
        hero_u = float(np.clip((t_hero - t_start) / (t_end - t_start), 0.15, 0.85))
        phi0 = math.asin(max(-1.0, min(1.0, 2.0 * hero_u - 1.0)))
        idxs = []
        for _ in range(cycles):
            for k in range(n_per_cycle):
                phase = phi0 + 2.0 * math.pi * (k / float(n_per_cycle))
                u = 0.5 + 0.5 * math.sin(phase)
                idxs.append(max(0, min(n_src - 1, int(round(u * (n_src - 1))))))
        return idxs

    f43 = extract_60fps(src_4x3, 1280, 960)
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for i, fi in enumerate(sample_pendulum(len(f43), 192, 2)):
            f43[fi].save(tdp / f"p_{i:04d}.jpg", quality=93)
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "30", "-i", str(tdp / "p_%04d.jpg"),
             "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(out_mp4_mw)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        print(f"[HERO ARC MP4 4:3] {out_mp4_mw.name} ({out_mp4_mw.stat().st_size / 1e6:.2f} MB)", flush=True)

    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for gw, gh, gfps, gcols in ((640, 480, 12, 128), (580, 435, 11, 112), (520, 390, 10, 96)):
            n_cyc = int(round(6.4 * gfps))
            for old in tdp.glob("g_*.png"):
                old.unlink()
            for i, fi in enumerate(sample_pendulum(len(f43), n_cyc, 1)):
                f43[fi].resize((gw, gh), Image.Resampling.LANCZOS).save(tdp / f"g_{i:04d}.png")
            pal = tdp / "pal.png"
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", str(gfps), "-i", str(tdp / "g_%04d.png"),
                 "-vf", f"palettegen=max_colors={gcols}:stats_mode=diff", str(pal)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", str(gfps), "-i", str(tdp / "g_%04d.png"), "-i", str(pal),
                 "-lavfi", "[0:v][1:v] paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                 "-loop", "0", str(out_gif)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            if out_gif.stat().st_size <= 13.5 * 1024 * 1024:
                break
        print(f"[HERO ARC GIF 4:3] {out_gif.name} ({out_gif.stat().st_size / 1e6:.2f} MB)", flush=True)
        assert out_gif.stat().st_size < 14.0 * 1024 * 1024

    f45 = extract_60fps(src_4x5, 1080, 1350)
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for i, fi in enumerate(sample_pendulum(len(f45), 192, 2)):
            f45[fi].save(tdp / f"ig_{i:04d}.jpg", quality=93)
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "30", "-i", str(tdp / "ig_%04d.jpg"),
             "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(out_mp4_ig)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        print(f"[HERO ARC MP4 4:5] {out_mp4_ig.name} ({out_mp4_ig.stat().st_size / 1e6:.2f} MB)", flush=True)

    return out_gif, out_mp4_mw, out_mp4_ig


# ==============================================================================
# 3. MAKERWORLD COVERS, GALLERY STORY SLIDES & NATIVE 4:5 INSTAGRAM CAROUSEL
# ==============================================================================
def extract_3mf_plate_image(bmf: Path, entry: str) -> Image.Image:
    with zipfile.ZipFile(bmf, "r") as zf:
        raw = Image.open(io.BytesIO(zf.read(entry))).convert("RGBA")
    bg = Image.new("RGBA", raw.size, (26, 31, 40, 255))
    bg.alpha_composite(raw)
    return bg.convert("RGB")


def build_makerworld_and_instagram_images(photos: dict[str, Image.Image], lifestyle_path: Path | None = None) -> dict[str, Path]:
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    im_hero = photos["hero"]
    im_left28 = photos["left28"]
    im_right50 = photos["right50"]
    im_macro = photos["macro"]
    im_cat = photos["catalog"]
    lsrc = lifestyle_path if (lifestyle_path and lifestyle_path.exists()) else LIFESTYLE_SRC
    im_life = Image.open(lsrc).convert("RGB")
    if lsrc != LIFESTYLE_SRC:
        fit_crop(im_life, 2400, 1800, focus_xy=(0.50, 0.50)).save(LIFESTYLE_SRC, "JPEG", quality=95, optimize=True)

    r_worn34 = Image.open(RENDERS_DIR / "01_Mannequin_Rear34_Worn_4x3.jpg").convert("RGB")
    r_top128 = Image.open(RENDERS_DIR / "02_Mannequin_TopDown_128Wrap_4x3.jpg").convert("RGB")
    r_rear   = Image.open(RENDERS_DIR / "03_Rear_5Way_Pinning_Rig_4x3.jpg").convert("RGB")
    r_sweep  = Image.open(RENDERS_DIR / "04_Concentric_Sweep_Proof_4x3.jpg").convert("RGB")
    r_vars   = Image.open(RENDERS_DIR / "05_Variants_WigMount_Clean_Kit_4x3.jpg").convert("RGB")

    # ------------------------------------------------------------------
    # COVERS: 01_ (Real Painted Studio), 01b_ (FDM-Preserving Cosplay Vanity), 02_ & 02b_ (App 3:4)
    # ------------------------------------------------------------------
    c1_base = fit_crop(pad_dark_4side(im_hero, top_frac=0.28, bot_frac=0.12, side_frac=0.04), 2400, 1800, focus_xy=(0.50, 0.49))
    c1 = draw_header_and_pills(
        c1_base,
        badge_text="HEAD-CONTOURED COSPLAY  •  CURVED CENTER PIN  •  PDF GUIDE INCLUDED",
        title_text="BAROQUE PONYTAIL CREST",
        sub_text="128° SKULL WRAP  •  5 HIDDEN PINNING WAYS  •  FITS A1 MINI",
        bottom_pills=["CONCENTRIC CURVED PIN", "0-SUPPORT HARDWARE KIT", "3-PLATE BAMBU .3MF"],
        top_scrim_frac=0.31,
    )
    p_c1 = MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg"
    c1.save(p_c1, quality=95)

    # 01b_: FDM-Layer-Preserving Cosplay Vanity Cover (4:3)
    c1b_base = fit_crop(pad_dark_4side(im_life, top_frac=0.24, bot_frac=0.08, side_frac=0.02), 2400, 1800, focus_xy=(0.50, 0.49))
    c1b = draw_header_and_pills(
        c1b_base,
        badge_text="HEAD-CONTOURED COSPLAY  •  CURVED CENTER PIN  •  PDF GUIDE INCLUDED",
        title_text="BAROQUE PONYTAIL CREST",
        sub_text="128° SKULL WRAP  •  5 HIDDEN PINNING WAYS  •  FITS A1 MINI",
        bottom_pills=["CONCENTRIC CURVED PIN", "0-SUPPORT HARDWARE KIT", "3-PLATE BAMBU .3MF"],
        top_scrim_frac=0.30,
    )
    p_c1b = MW_DIR / "01b_Cover_Web_CosplayVanity_4x3_2400x1800.jpg"
    c1b.save(p_c1b, quality=95)

    # 02_: Vertical App Cover 3:4 (Real Painted Studio — ZERO scroll horn clipping!)
    c2_base = fit_crop(pad_dark_4side(im_hero, top_frac=0.44, bot_frac=0.28, side_frac=0.03), 1800, 2400, focus_xy=(0.50, 0.50))
    c2 = draw_header_and_pills(
        c2_base,
        badge_text="HEAD-CONTOURED  •  CURVED PIN  •  PDF GUIDE",
        title_text="PONYTAIL CREST",
        sub_text="128° SKULL WRAP  •  5 HIDDEN PINNING WAYS",
        bottom_pills=["CURVED CENTER PIN", "FITS A1 MINI", "3-PLATE .3MF"],
        top_scrim_frac=0.30,
    )
    p_c2 = MW_DIR / "02_Cover_App_3x4_1800x2400.jpg"
    c2.save(p_c2, quality=95)

    # 02b_: Vertical App Cover 3:4 (FDM-Layer-Preserving Cosplay Vanity!)
    c2b_base = fit_crop(pad_dark_4side(im_life, top_frac=0.40, bot_frac=0.24, side_frac=0.02), 1800, 2400, focus_xy=(0.50, 0.50))
    c2b = draw_header_and_pills(
        c2b_base,
        badge_text="HEAD-CONTOURED  •  CURVED PIN  •  PDF GUIDE",
        title_text="PONYTAIL CREST",
        sub_text="128° SKULL WRAP  •  5 HIDDEN PINNING WAYS",
        bottom_pills=["CURVED CENTER PIN", "FITS A1 MINI", "3-PLATE .3MF"],
        top_scrim_frac=0.30,
    )
    p_c2b = MW_DIR / "02b_Cover_App_CosplayVanity_3x4_1800x2400.jpg"
    c2b.save(p_c2b, quality=95)

    # ------------------------------------------------------------------
    # 03_–05b_: CLEAN UN-ANNOTATED REAL-LIFE PAINTED CAMERA PHOTOS (4 DISTINCT ANGLES!)
    # ------------------------------------------------------------------
    for old_rl in list(MW_DIR.glob("03_RealLife_*.jpg")) + list(MW_DIR.glob("04_RealLife_*.jpg")) + list(MW_DIR.glob("05*_RealLife_*.jpg")):
        old_rl.unlink()
    im_hero.save(MW_DIR / "03_RealLife_1_Painted_FrontHero_4x3.jpg", quality=95)
    im_left28.save(MW_DIR / "04_RealLife_2_Painted_Left28_Angle_4x3.jpg", quality=95)
    im_right50.save(MW_DIR / "05_RealLife_3_Painted_Right50_Curve_4x3.jpg", quality=95)
    im_macro.save(MW_DIR / "05b_RealLife_4_Painted_MacroDiamond_4x3.jpg", quality=95)

    # ------------------------------------------------------------------
    # 06_ & 06b_: FDM-LAYER-PRESERVING LIFESTYLE CONTEXT SLIDE (Model Pictures #1/#2)
    # ------------------------------------------------------------------
    g6b = fit_crop(im_life, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    g6b.save(MW_DIR / "06b_Gallery_1_CosplayVanity_Clean_4x3.jpg", quality=95)

    g6 = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_life, top_frac=0.22, bot_frac=0.08, side_frac=0.02), 2400, 1800, focus_xy=(0.50, 0.49)),
        badge_text="REAL PAINTED 0.16MM PLA PRINT  •  FEATHERWEIGHT ~24G",
        title_text="RAZOR-SHARP BAROQUE FACETS",
        sub_text="4-FACET PYRAMIDAL DIAMONDS  •  CONCAVE-FLUTED SCROLLS  •  ZERO FRONT SUPPORTS",
        bottom_pills=["PRINTS FACE-UP (+Z)", "NO AMS REQUIRED", "DRY-BRUSH & PAINT READY"],
        top_scrim_frac=0.27,
    )
    p_g6 = MW_DIR / "06_Gallery_1_CosplayVanity_Lifestyle_4x3.jpg"
    g6.save(p_g6, quality=95)

    # ------------------------------------------------------------------
    # 07_: WORN ON HEAD MANNEQUIN (128-DEG WRAP + CONCENTRIC CURVED SWEEP PROOF!)
    # ------------------------------------------------------------------
    g7 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d7 = ImageDraw.Draw(g7)
    p_w, p_h = 720, 1080
    y_pan = 450
    xs_pan = [72, 840, 1608]
    bg_cyc = (14, 18, 25)
    t_w1 = fit_crop(pad_dark_4side(r_worn34, top_frac=0.22, bot_frac=0.14, side_frac=0.14, bg_rgb=bg_cyc), p_w, p_h, focus_xy=(0.46, 0.48), zoom=1.00)
    t_w2 = fit_crop(pad_dark_4side(r_top128, top_frac=0.16, bot_frac=0.18, side_frac=0.10, bg_rgb=bg_cyc), p_w, p_h, focus_xy=(0.50, 0.54), zoom=1.00)
    t_w3 = fit_crop(pad_dark_4side(r_sweep,  top_frac=0.14, bot_frac=0.14, side_frac=0.08, bg_rgb=bg_cyc), p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.02)

    for x0, tile, bdr in [
        (xs_pan[0], t_w1, C_CYAN),
        (xs_pan[1], t_w2, C_EMERALD),
        (xs_pan[2], t_w3, C_GOLD),
    ]:
        g7.paste(tile, (x0, y_pan))
        d7.rectangle([x0, y_pan, x0 + p_w, y_pan + p_h], outline=bdr, width=4)

    g7 = draw_header_and_pills(
        g7,
        badge_text="ENGINEERED FOR HIGH-PONYTAIL COSPLAY  •  ADULT MANNEQUIN VERIFIED",
        title_text="128° ANATOMICAL SKULL WRAP",
        sub_text="HUGS UPPER-BACK CROWN (R=80.5 / 104MM)  •  0.0000 MM³ CONTINUOUS SWEEP CLEARANCE",
        bottom_pills=["ZERO FLAT-CREST GAP", "3.15+MM PIN CLEARANCE", "0MM FRONT POKE-OUT"],
        top_scrim_frac=0.25,
    )
    g7 = draw_label_pill(g7, xs_pan[0] + p_w // 2, y_pan + 44, "1. REAR 3/4 HIGH-PONYTAIL FIT", border_rgb=C_CYAN, size=25)
    g7 = draw_label_pill(g7, xs_pan[1] + p_w // 2, y_pan + 44, "2. TOP-DOWN 128° HEAD WRAP", border_rgb=C_EMERALD, size=25)
    g7 = draw_label_pill(g7, xs_pan[2] + p_w // 2, y_pan + 44, "3. CONCENTRIC PIN SWEEP PROOF", border_rgb=C_GOLD, size=25)
    g7 = draw_label_pill(g7, xs_pan[0] + p_w // 2, y_pan + p_h - 44, "MOLDED TO ADULT SKULL + WIG VOLUME", border_rgb=C_CYAN, size=21)
    g7 = draw_label_pill(g7, xs_pan[1] + p_w // 2, y_pan + p_h - 44, "180MM ARC -> 157.5MM COMPACT SPAN", border_rgb=C_EMERALD, size=21)
    g7 = draw_label_pill(g7, xs_pan[2] + p_w // 2, y_pan + p_h - 44, "GLIDES PAST CONCAVE BACK — ZERO BIND!", border_rgb=C_GOLD, size=21)
    p_g7 = MW_DIR / "07_Gallery_2_Worn_On_Head_128Deg_Wrap_4x3.jpg"
    g7.save(p_g7, quality=94)

    # ------------------------------------------------------------------
    # 08_: 5-WAY HIDDEN PINNING RIG RADIAL CALLOUTS (ZERO CROSSING LINES!)
    # ------------------------------------------------------------------
    g8_base = fit_crop(pad_dark_4side(r_rear, top_frac=0.26, bot_frac=0.14, side_frac=0.18, bg_rgb=(14, 18, 25)), 2400, 1800, focus_xy=(0.50, 0.50))
    g8 = draw_header_and_pills(
        g8_base,
        badge_text="5 HIDDEN HIGH-PONYTAIL PINNING METHODS  •  0.0MM VISIBLE FROM FRONT",
        title_text="CONCEALED REAR PINNING RIG",
        sub_text="CONCENTRIC CURVED PIN + MIRROR C-HOOK FORKS + BOBBY PINS + SEW-IN WIG COMB",
        bottom_pills=["PRINT-IN-PLACE DETENT", "NO METAL REQUIRED", "CLEAN SHELL ALSO INCLUDED"],
        top_scrim_frac=0.25,
    )
    # Precision zero-crossing coordinates verified via direct visual QA!
    g8 = draw_callout_cards(
        g8,
        [
            {
                # Upper-left C-Hook Side Fork prongs (emerald) — short direct hop, zero crossing!
                "target": (612, 742),
                "elbow": (572, 694),
                "box": (58, 642, 558, 746),
                "title": "1. CURVED C-HOOK SIDE FORKS",
                "sub": "11.5° tilt bridges • Zero bounce/wobble",
                "accent": C_EMERALD,
            },
            {
                # Lower-left curved diamond-pierced center pin tail (gold) — dead-center!
                "target": (1200, 1152),
                "elbow": (585, 1294),
                "box": (58, 1242, 558, 1346),
                "title": "2. CONCENTRIC R=99.8MM PIN",
                "sub": "3 diamond hair-lock slots • Spring detent",
                "accent": C_GOLD,
            },
            {
                # Upper-right ABOVE right scroll horn -> enters top-right Ø2.15mm eyelet cleanly with ZERO crossing!
                "target": (1260, 845),
                "elbow": (1410, 532),
                "box": (1770, 480, 2342, 584),
                "title": "3. 4× SEW-IN WIG-COMB EYELETS",
                "sub": "Ø2.15mm holes fit 28–32mm toupee clips",
                "accent": C_CYAN,
            },
            {
                # Mid-right Side Scroll Bridge tunnel (emerald) — short direct hop!
                "target": (1722, 718),
                "elbow": (1815, 907),
                "box": (1842, 855, 2342, 959),
                "title": "4. BOBBY PIN & ELASTIC SLOTS",
                "sub": "10.4×2.55mm bridges + cross-lock tunnel",
                "accent": C_EMERALD,
            },
            {
                # Bottom-right clean smooth-back STL option pointing cleanly to lower-right concave back
                "target": (1410, 1020),
                "elbow": (1815, 1294),
                "box": (1842, 1242, 2342, 1346),
                "title": "5. CLEAN SMOOTH-BACK STL",
                "sub": "Zero rear hardware for headbands / glue",
                "accent": C_GOLD,
            },
        ],
    )
    p_g8 = MW_DIR / "08_Gallery_3_Hidden_5Way_Pinning_Callouts_4x3.jpg"
    g8.save(p_g8, quality=94)

    # ------------------------------------------------------------------
    # 09_: 3-PLATE BAMBU STUDIO .3MF (FITS A1 MINI!) + SCALING & PRINT SETTINGS
    # ------------------------------------------------------------------
    def make_plate_card(base_thumb: Image.Image, preview_3d: Image.Image, w_px: int, h_px: int, dim_str: str, badge_sub: str, accent) -> Image.Image:
        card = Image.new("RGB", (w_px, h_px), (20, 25, 34))
        cd = ImageDraw.Draw(card)
        step = max(32, w_px // 9)
        for gx in range(step, w_px, step):
            cd.line([(gx, 0), (gx, h_px)], fill=(28, 35, 46), width=1)
        for gy in range(step, h_px, step):
            cd.line([(0, gy), (w_px, gy)], fill=(28, 35, 46), width=1)
        pv = fit_crop(preview_3d, int(w_px * 0.80), int(h_px * 0.50), focus_xy=(0.50, 0.50), zoom=1.00)
        card.paste(pv, ((w_px - pv.width) // 2, int(h_px * 0.28)))
        fp = base_thumb.resize((112, 112), Image.Resampling.LANCZOS)
        card.paste(fp, (w_px - 126, 14))
        cd.rectangle([w_px - 126, 14, w_px - 14, 126], outline=accent, width=2)
        cd.text((18, 14), "A1 MINI + P2S", font=load_din(22, 700, 86), fill=accent)
        cd.text((18, 42), dim_str, font=load_din(19, 600, 88), fill=(215, 225, 240))
        cd.text((18, 68), badge_sub, font=load_din(18, 600, 88), fill=C_GOLD)
        return card

    g9 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d9 = ImageDraw.Draw(g9)
    # Extract clean crops from r_vars (WigMount left, Clean right, Hardware Kit bottom-center)
    vw, vh = r_vars.size
    crop_wig = r_vars.crop((int(vw * 0.05), int(vh * 0.16), int(vw * 0.49), int(vh * 0.68)))
    crop_cln = r_vars.crop((int(vw * 0.51), int(vh * 0.16), int(vw * 0.95), int(vh * 0.68)))
    crop_kit = r_vars.crop((int(vw * 0.24), int(vh * 0.56), int(vw * 0.76), int(vh * 0.96)))

    pl1 = make_plate_card(extract_3mf_plate_image(OUT_3MF_A1M, "Metadata/plate_1.png"), crop_wig, 444, 620, "157.5 × 93.6 × 57.3mm", "~24g PLA • Face-UP", C_EMERALD)
    pl2 = make_plate_card(extract_3mf_plate_image(OUT_3MF_A1M, "Metadata/plate_2.png"), crop_kit, 444, 620, "72.9 × 34.1 × 10.0mm", "~2g PLA • 0 Supports", C_GOLD)
    pl3 = make_plate_card(extract_3mf_plate_image(OUT_3MF_A1M, "Metadata/plate_3.png"), crop_cln, 444, 620, "157.5 × 93.6 × 57.3mm", "~22g PLA • Smooth Back", C_CYAN)

    g9.paste(pl1, (64, 456))
    g9.paste(pl2, (528, 456))
    g9.paste(pl3, (992, 456))
    d9.rectangle([64, 456, 508, 1076], outline=C_EMERALD, width=4)
    d9.rectangle([528, 456, 972, 1076], outline=C_GOLD, width=4)
    d9.rectangle([992, 456, 1436, 1076], outline=C_CYAN, width=4)

    # Bottom-left Print Settings Card
    d9.rounded_rectangle([64, 1110, 1436, 1544], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d9.text((98, 1138), "VERIFIED 3-PLATE BAMBU STUDIO .3MF SETTINGS (A1 MINI + P2S / X1C / P1S / A1)", font=load_din(33, 700, 84), fill=C_GOLD)
    for i, ln in enumerate([
        "• Plate 1 (WigMount Crest): Face-UP (+Z), 0.16mm HQ, 3 Arachne walls, 15% Gyroid, Tree Supports (Plate Only)",
        "• Plate 2 (Curved Pin + Side Forks): Flat on Z=0, ZERO Supports, 4 walls / 100% infill (continuous curved grain!)",
        "• Plate 3 (Clean Smooth-Back): Zero rear hardware for gluing to headbands, crowns, or EVA foam armor",
        "• Featherweight Comfort: Complete crest + all 3 pins weighs ~26 grams — zero neck drag at 10-hour cons!",
    ]):
        d9.text((98, 1206 + i * 76), ln, font=load_din(26, 600, 88), fill=(238, 244, 252))

    # Right Side: Scaling Chart + Pinning Kit BOM
    d9.rounded_rectangle([1470, 456, 2336, 1544], radius=22, fill=(16, 22, 32), outline=C_EMERALD, width=3)
    d9.text((1504, 488), "HEAD & WIG SCALING CHART", font=load_din(39, 700, 84), fill=C_EMERALD)
    d9.text((1504, 544), "Uniformly scale Plates 1 & 2 together in Bambu Studio:", font=load_din(24, 600, 88), fill=(195, 208, 226))
    rows_sz = [
        ("SCALE", "ARC WIDTH", "SPAN", "COSPLAY FIT"),
        ("88%",   "158 mm",    "139 mm", "Youth / Petite Head"),
        ("94%",   "169 mm",    "148 mm", "Small Adult / Bare Hair"),
        ("100%",  "180 mm",    "158 mm", "Standard Adult + Wig"),
        ("106%",  "191 mm",    "167 mm", "Voluminous Styled Wig"),
        ("112%",  "202 mm",    "176 mm", "Thick Ponytail Wefts"),
    ]
    ry = 608
    for idx_r, (c0, c1, c2, c3) in enumerate(rows_sz):
        is_hdr = idx_r == 0
        is_std = idx_r == 3
        bg_c = (24, 58, 44) if is_std else ((26, 34, 48) if is_hdr else (19, 25, 36))
        d9.rounded_rectangle([1502, ry, 2304, ry + 78], radius=12, fill=bg_c, outline=C_EMERALD if is_std else (46, 58, 76), width=2)
        ff = load_din(26 if not is_hdr else 23, 700 if (is_hdr or is_std) else 600, 86)
        col_txt = C_GOLD if is_hdr else (C_EMERALD if is_std else (240, 246, 255))
        d9.text((1522, ry + 22), c0, font=ff, fill=col_txt)
        d9.text((1642, ry + 22), c1, font=ff, fill=col_txt)
        d9.text((1804, ry + 22), c2, font=ff, fill=col_txt)
        d9.text((1944, ry + 22), c3, font=ff, fill=col_txt)
        ry += 92

    d9.rounded_rectangle([1502, 1184, 2304, 1510], radius=16, fill=(13, 30, 26), outline=C_EMERALD, width=3)
    d9.text((1528, 1210), "ZERO-HARDWARE PINNING + PDF GUIDE", font=load_din(31, 700, 84), fill=C_EMERALD)
    for i, ln in enumerate([
        "• Included: 1× Curved Center Pin + 2× C-Hook Side Forks",
        "• Optional: 28–32mm Metal Snap Wig-Comb Clip (sew-in)",
        "• Optional: Standard Bobby Pins / Clear Hair Elastics",
        "• Illustrated 2-Page Pinning & Painting PDF Included!",
    ]):
        d9.text((1528, 1268 + i * 56), ln, font=load_din(24, 600, 88), fill=(242, 248, 255))

    g9 = draw_header_and_pills(
        g9,
        badge_text="PRE-SLICED BAMBU STUDIO .3MF  •  A1 MINI (180MM) & P2S (256MM) INCLUDED",
        title_text="3-PLATE LAYOUT & WIG SIZING",
        sub_text="FACE-UP SCULPTED ARTWORK  •  ZERO-SUPPORT PIN KIT  •  2-PAGE PDF GUIDE",
        bottom_pills=["FITS BAMBU A1 MINI", "~26G COMPLETE KIT", "2-PAGE PDF GUIDE"],
        top_scrim_frac=0.24,
    )
    g9 = draw_label_pill(g9, 286, 1030, "PLATE 1: WIG-MOUNT", border_rgb=C_EMERALD, size=24)
    g9 = draw_label_pill(g9, 750, 1030, "PLATE 2: 0-SUPP PINS", border_rgb=C_GOLD, size=24)
    g9 = draw_label_pill(g9, 1214, 1030, "PLATE 3: CLEAN BACK", border_rgb=C_CYAN, size=24)
    p_g9 = MW_DIR / "09_Gallery_4_3Plate_Bambu_And_Scaling_4x3.jpg"
    g9.save(p_g9, quality=94)

    # ==========================================================================
    # COMPANION NATIVE 4:5 (1440x1800) INSTAGRAM_READY CAROUSEL!
    # ==========================================================================
    # Slide 1: Full-Bleed Worn High-Ponytail Editorial (if present) OR Real Painted Hero;
    # Slide 1b: Luxury Velvet Editorial; Slide 1c: Real Painted Studio Hero!
    worn_ed = CONCEPT_DIR / "02_MW99_IG_Worn_Ponytail_Editorial_3x4.jpg"
    velv_ed = CONCEPT_DIR / "03_MW99_IG_Luxury_Velvet_Hero_3x4.jpg"

    if worn_ed.exists():
        ig1_base = fit_crop(Image.open(worn_ed).convert("RGB"), 1440, 1800, focus_xy=(0.50, 0.36), zoom=1.00)
        ig1_base = ImageEnhance.Contrast(ig1_base).enhance(1.04).filter(ImageFilter.UnsharpMask(radius=1.1, percent=28, threshold=3))
    else:
        ig1_base = fit_crop(pad_dark_4side(im_hero, top_frac=0.38, bot_frac=0.24, side_frac=0.02), 1440, 1800, focus_xy=(0.50, 0.50))
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text="FREE COSPLAY STL + .3MF  •  FITS A1 MINI  •  PDF GUIDE",
        title_text="BAROQUE HAIR CREST",
        sub_text="128° SKULL WRAP  •  CURVED CENTER PIN  •  ~26G LIGHT",
        bottom_pills=["CONCENTRIC PIN", "5 PINNING WAYS", "3-PLATE .3MF"],
        top_scrim_frac=0.28,
    )
    p_ig1 = IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg"
    ig1.save(p_ig1, quality=95)

    # Slide 1b: Real Painted Antique Silver & Bronze Print Hero (4:5)
    ig1b_base = fit_crop(pad_dark_4side(im_hero, top_frac=0.38, bot_frac=0.24, side_frac=0.03), 1440, 1800, focus_xy=(0.50, 0.50))
    ig1b = draw_header_and_pills(
        ig1b_base,
        badge_text="REAL PAINTED 3D PRINT  •  FITS A1 MINI  •  PDF GUIDE",
        title_text="BAROQUE HAIR CREST",
        sub_text="128° SKULL WRAP  •  CURVED CENTER PIN  •  ~26G LIGHT",
        bottom_pills=["CONCENTRIC PIN", "5 PINNING WAYS", "3-PLATE .3MF"],
        top_scrim_frac=0.29,
    )
    p_ig1b = IG_DIR / "01b_IG_Hero_RealPainted_4x5_1440x1800.jpg"
    ig1b.save(p_ig1b, quality=95)

    # Slide 1c: Luxury Black Silk Velvet Editorial Hero (if saved)
    if velv_ed.exists():
        ig1c_base = fit_crop(Image.open(velv_ed).convert("RGB"), 1440, 1800, focus_xy=(0.50, 0.44), zoom=1.00)
        ig1c_base = ImageEnhance.Contrast(ig1c_base).enhance(1.04).filter(ImageFilter.UnsharpMask(radius=1.1, percent=28, threshold=3))
        ig1c = draw_header_and_pills(
            ig1c_base,
            badge_text="FREE COSPLAY STL + .3MF  •  FITS A1 MINI  •  PDF GUIDE",
            title_text="BAROQUE HAIR CREST",
            sub_text="128° SKULL WRAP  •  CURVED CENTER PIN  •  ~26G LIGHT",
            bottom_pills=["CONCENTRIC PIN", "5 PINNING WAYS", "3-PLATE .3MF"],
            top_scrim_frac=0.28,
        )
        ig1c.save(IG_DIR / "01c_IG_Hero_Luxury_Velvet_4x5_1440x1800.jpg", quality=95)
    for stale_ig in (IG_DIR / "01b_IG_Hero_CosplayVanity_4x5_1440x1800.jpg", IG_DIR / "01b_IG_Hero_Luxury_Velvet_4x5_1440x1800.jpg"):
        if stale_ig.exists():
            stale_ig.unlink()

    # Slide 2: Native 4:5 Worn-On-Head 128-deg Skull Wrap
    ig2 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d2 = ImageDraw.Draw(ig2)
    ig2_t = fit_crop(pad_dark_4side(r_worn34, top_frac=0.14, bot_frac=0.04, side_frac=0.12, bg_rgb=bg_cyc), 1344, 570, focus_xy=(0.48, 0.46), zoom=1.00)
    ig2_b = fit_crop(pad_dark_4side(r_top128, top_frac=0.04, bot_frac=0.14, side_frac=0.14, bg_rgb=bg_cyc), 1344, 550, focus_xy=(0.50, 0.58), zoom=1.00)
    ig2.paste(ig2_t, (48, 420))
    ig2.paste(ig2_b, (48, 1020))
    d2.rectangle([48, 420, 1392, 990], outline=C_CYAN, width=4)
    d2.rectangle([48, 1020, 1392, 1570], outline=C_EMERALD, width=4)
    ig2 = draw_header_and_pills(
        ig2,
        badge_text="NO MORE FLAT HAIRPIECES STICKING OUT OFF YOUR WIG!",
        title_text="128° ANATOMICAL HEAD WRAP",
        sub_text="MOLDED TO ADULT OCCIPITAL CROWN  •  HIGH-PONYTAIL READY",
        bottom_pills=["180MM ARC", "FEATHERWEIGHT ~26G", "0MM POKE-OUT"],
        top_scrim_frac=0.24,
    )
    ig2 = draw_label_pill(ig2, 330, 464, "1. REAR 3/4 HIGH-PONYTAIL FIT", border_rgb=C_CYAN, size=24)
    ig2 = draw_label_pill(ig2, 330, 1064, "2. TOP-DOWN 128° SKULL CURVE", border_rgb=C_EMERALD, size=24)
    p_ig2 = IG_DIR / "02_IG_Worn_On_Head_128Deg_Wrap_4x5_1440x1800.jpg"
    ig2.save(p_ig2, quality=93)

    # Slide 4 (Slide 3 is 03_IG_Metallic_Relighting_Reel_4x5_1080x1350.mp4!): 5-Way Hidden Pinning Rig + Sweep!
    ig4 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d4 = ImageDraw.Draw(ig4)
    ig4_top = fit_crop(r_rear, 1344, 580, focus_xy=(0.50, 0.50), zoom=1.06)
    ig4.paste(ig4_top, (48, 420))
    d4.rectangle([48, 420, 1392, 1000], outline=C_GOLD, width=4)
    ig4_bl = fit_crop(r_sweep, 656, 550, focus_xy=(0.50, 0.50), zoom=1.08)
    ig4_br = fit_crop(crop_kit, 656, 550, focus_xy=(0.50, 0.50), zoom=1.00)
    ig4.paste(ig4_bl, (48, 1030))
    ig4.paste(ig4_br, (736, 1030))
    d4.rectangle([48, 1030, 704, 1580], outline=C_CYAN, width=4)
    d4.rectangle([736, 1030, 1392, 1580], outline=C_EMERALD, width=4)
    ig4 = draw_header_and_pills(
        ig4,
        badge_text="5 HIDDEN PINNING METHODS  •  ZERO METAL HARDWARE REQUIRED",
        title_text="CURVED PIN + SIDE FORKS",
        sub_text="CONCENTRIC R=99.8MM ARC GLIDES CLEANLY — ZERO BINDING!",
        bottom_pills=["SPRING-FLEX DETENT", "4× WIG-COMB EYELETS", "BOBBY PIN SLOTS"],
        top_scrim_frac=0.24,
    )
    ig4 = draw_label_pill(ig4, 340, 464, "CONCEALED REAR PINNING RIG", border_rgb=C_GOLD, size=23)
    ig4 = draw_label_pill(ig4, 376, 1536, "0.0000 MM³ SWEEP PROOF", border_rgb=C_CYAN, size=23)
    ig4 = draw_label_pill(ig4, 1064, 1536, "0-SUPPORT FLAT PIN KIT", border_rgb=C_EMERALD, size=23)
    p_ig4 = IG_DIR / "04_IG_5Way_Hidden_Pinning_Rig_4x5_1440x1800.jpg"
    ig4.save(p_ig4, quality=93)

    # Slide 5: 3-Plate A1 Mini .3MF + Wig Scaling Guide (4:5)
    ig5 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d5 = ImageDraw.Draw(ig5)
    ig5.paste(make_plate_card(extract_3mf_plate_image(OUT_3MF_A1M, "Metadata/plate_1.png"), crop_wig, 430, 540, "157.5×93.6mm", "~24g • Face-UP", C_EMERALD), (48, 424))
    ig5.paste(make_plate_card(extract_3mf_plate_image(OUT_3MF_A1M, "Metadata/plate_2.png"), crop_kit, 430, 540, "72.9×34.1mm", "~2g • 0 Supp", C_GOLD), (505, 424))
    ig5.paste(make_plate_card(extract_3mf_plate_image(OUT_3MF_A1M, "Metadata/plate_3.png"), crop_cln, 430, 540, "157.5×93.6mm", "Clean Smooth", C_CYAN), (962, 424))
    d5.rectangle([48, 424, 478, 964], outline=C_EMERALD, width=4)
    d5.rectangle([505, 424, 935, 964], outline=C_GOLD, width=4)
    d5.rectangle([962, 424, 1392, 964], outline=C_CYAN, width=4)

    d5.rounded_rectangle([48, 996, 1392, 1584], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d5.text((84, 1024), "3-PLATE BAMBU .3MF + WIG SIZING GUIDE (PDF INCLUDED)", font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate([
        "• Fits Bambu Lab A1 Mini (180×180) AND P2S / X1C / P1S / A1 (256×256)!",
        "• Pre-Oriented Face-UP (+Z): Zero support marks on sculpted diamonds & scrolls!",
        "• Hardware Kit Prints Flat on Side Edge: Continuous unbreakable curved grain!",
        "• Quick Uniform Scale: 88% Youth • 100% Standard Adult • 106–112% Thick Wig",
        "• Includes 2-Page Illustrated PDF Pinning, Wig-Comb & Antique Finish Guide!",
    ]):
        d5.text((84, 1098 + i * 90), ln, font=load_din(28, 600, 88), fill=(242, 248, 255))

    ig5 = draw_header_and_pills(
        ig5,
        badge_text="PRE-SLICED BAMBU STUDIO .3MF  •  ZERO AMS REQUIRED",
        title_text="3-PLATE .3MF + PDF GUIDE",
        sub_text="FITS A1 MINI  •  ~26G FEATHERWEIGHT  •  3 WATERTIGHT STLS",
        bottom_pills=["A1 MINI & P2S", "0.16MM HIGH QUALITY", "2-PAGE PDF GUIDE"],
        top_scrim_frac=0.24,
    )
    ig5 = draw_label_pill(ig5, 263, 918, "PLATE 1: WIG-MOUNT", border_rgb=C_EMERALD, size=22)
    ig5 = draw_label_pill(ig5, 720, 918, "PLATE 2: 0-SUPP PINS", border_rgb=C_GOLD, size=22)
    ig5 = draw_label_pill(ig5, 1177, 918, "PLATE 3: CLEAN BACK", border_rgb=C_CYAN, size=22)
    p_ig5 = IG_DIR / "05_IG_3Plate_A1Mini_And_Scaling_4x5_1440x1800.jpg"
    ig5.save(p_ig5, quality=93)

    # Slide 6: MakerWorld Download CTA End-Card (4:5)
    ig6_bg = fit_crop(pad_dark_4side(im_life, top_frac=0.16, bot_frac=0.16), 1440, 1800)
    ig6 = Image.fromarray((np.asarray(ig6_bg, dtype=np.float32) * 0.28).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).convert("RGBA")
    ov6 = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6 = ImageDraw.Draw(ov6)
    od6.rounded_rectangle([90, 195, 1350, 1605], radius=42, fill=(10, 15, 22, 236), outline=(*C_EMERALD, 245), width=5)

    def c_txt(dr, y, txt, sz, fill, wgt=700, wd=84):
        f = load_din(sz, wgt, wd)
        bb = f.getbbox(txt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((1440 - tw) // 2 - bb[0], y - bb[1]), txt, font=f, fill=fill)
        return y + th

    f_b = load_din(36, 700, 86)
    btxt = "FREE DOWNLOAD ON MAKERWORLD"
    bb = f_b.getbbox(btxt)
    bw, bh = bb[2] - bb[0] + 64, bb[3] - bb[1] + 28
    od6.rounded_rectangle([(1440 - bw) // 2, 258, (1440 + bw) // 2, 258 + bh], radius=bh // 2, fill=(*C_EMERALD, 255))
    od6.text(((1440 - (bb[2] - bb[0])) // 2 - bb[0], 258 + 14 - bb[1]), btxt, font=f_b, fill=(7, 22, 16, 255))

    y = c_txt(od6, 376, "CROWN YOUR NEXT", 78, (250, 252, 255, 255))
    c_txt(od6, y + 14, "COSPLAY PONYTAIL!", 112, (*C_GOLD, 255))

    s6_rgb = Image.alpha_composite(ig6, ov6).convert("RGB")
    th_l = fit_crop(im_life, 520, 440, focus_xy=(0.50, 0.52), zoom=1.08)
    th_r = fit_crop(r_rear,  520, 440, focus_xy=(0.50, 0.50), zoom=1.10)
    s6_rgb.paste(th_l, (175, 650))
    s6_rgb.paste(th_r, (745, 650))
    d6r = ImageDraw.Draw(s6_rgb)
    d6r.rounded_rectangle([171, 646, 699, 1094], radius=14, outline=C_GOLD, width=4)
    d6r.rounded_rectangle([741, 646, 1269, 1094], radius=14, outline=C_EMERALD, width=4)

    s6_fin = s6_rgb.convert("RGBA")
    ov6b = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6b = ImageDraw.Draw(ov6b)
    y2 = c_txt(od6b, 1165, 'COMMENT "CREST" OR TAP LINK IN BIO', 52, (250, 252, 255, 255))
    y2 = c_txt(od6b, y2 + 24, "3-PLATE .3MF (A1 MINI!)  •  3 STLS  •  CURVED PIN KIT  •  PDF GUIDE", 33, (*C_EMERALD, 255))
    c_txt(od6b, y2 + 24, "128° SKULL WRAP  •  5 HIDDEN PINNING WAYS  •  ~26G FEATHERWEIGHT", 32, (*C_GOLD, 255))
    c_txt(od6b, 1485, "@COSPLAYDAD3D  ON MAKERWORLD", 44, (220, 228, 238, 255))
    p_ig6 = IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg"
    Image.alpha_composite(s6_fin, ov6b).convert("RGB").save(p_ig6, quality=93)

    # Copy verified .3mf profiles + all 3 watertight STLs into MakerWorld_Ready/ for 1-folder upload convenience!
    shutil.copy2(OUT_3MF_A1M, MW_DIR / OUT_3MF_A1M.name)
    shutil.copy2(OUT_3MF_P2S, MW_DIR / OUT_3MF_P2S.name)
    shutil.copy2(STL_WIGMOUNT, MW_DIR / STL_WIGMOUNT.name)
    shutil.copy2(STL_HARDWARE, MW_DIR / STL_HARDWARE.name)
    shutil.copy2(STL_CLEAN, MW_DIR / STL_CLEAN.name)

    return {
        "c1": p_c1, "c1b": p_c1b, "c2": p_c2, "c2b": p_c2b,
        "g6": p_g6, "g7": p_g7, "g8": p_g8, "g9": p_g9,
        "ig1": p_ig1, "ig1b": p_ig1b, "ig2": p_ig2, "ig4": p_ig4, "ig5": p_ig5, "ig6": p_ig6,
    }


# ==============================================================================
# 4. ILLUSTRATED 2-PAGE PINNING, WIG-MOUNTING & PRINT GUIDE (.DOCX -> .PDF)
# ==============================================================================
def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def build_pinning_guide_pdf() -> Path:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    docx_path = DOCS_DIR / "Baroque_Ponytail_Crest_Pinning_And_Print_Guide.docx"
    pdf_path = DOCS_DIR / "Baroque_Ponytail_Crest_Pinning_And_Print_Guide.pdf"
    mw_pdf_path = MW_DIR / "11_DOC_Baroque_Ponytail_Crest_Pinning_And_Print_Guide.pdf"

    r_worn34 = Image.open(RENDERS_DIR / "01_Mannequin_Rear34_Worn_4x3.jpg").convert("RGB")
    r_rear   = Image.open(RENDERS_DIR / "03_Rear_5Way_Pinning_Rig_4x3.jpg").convert("RGB")
    r_sweep  = Image.open(RENDERS_DIR / "04_Concentric_Sweep_Proof_4x3.jpg").convert("RGB")

    banner = Image.new("RGB", (1800, 620), (14, 18, 26))
    bd = ImageDraw.Draw(banner)
    for x0, src, lbl, col in [
        (16,   fit_crop(r_worn34, 578, 550, focus_xy=(0.50, 0.48), zoom=1.10), "1. 128° HIGH-PONYTAIL FIT", C_CYAN),
        (611,  fit_crop(r_rear,   578, 550, focus_xy=(0.50, 0.50), zoom=1.08), "2. 5-WAY HIDDEN REAR RIG", C_EMERALD),
        (1206, fit_crop(r_sweep,  578, 550, focus_xy=(0.50, 0.50), zoom=1.08), "3. CONCENTRIC CURVED PIN SWEEP", C_GOLD),
    ]:
        banner.paste(src, (x0, 14))
        bd.rectangle([x0, 14, x0 + 578, 564], outline=col, width=3)
        f_l = load_din(24, 700, 86)
        bb = f_l.getbbox(lbl)
        bd.text((x0 + (578 - (bb[2] - bb[0])) // 2 - bb[0], 576 - bb[1]), lbl, font=f_l, fill=col)
    diag_img = DOCS_DIR / "_guide_pinning_banner.jpg"
    banner.save(diag_img, quality=92)

    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.45)
        sec.bottom_margin = Inches(0.45)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)

    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(9.5)
    doc.styles["Normal"].paragraph_format.space_after = Pt(3)

    h1 = doc.add_heading("BAROQUE DIAMOND PONYTAIL CREST — PINNING, WIG-MOUNTING & PRINT GUIDE", level=1)
    h1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.runs[0].font.size = Pt(13.5)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)

    sub = doc.add_paragraph("By @CosplayDad3D (MW_99)  •  180 mm Arc (128° Head Wrap)  •  ~26 g Featherweight  •  Fits Bambu A1 Mini & P2S")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].italic = True
    sub.runs[0].font.color.rgb = RGBColor(80, 90, 105)

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(diag_img), width=Inches(7.2))

    # Section 1: 5 Hidden Pinning Methods
    h2a = doc.add_heading("1. Five Hidden High-Ponytail & Cosplay Wig Pinning Methods (0.0 mm Visible from Front)", level=2)
    h2a.runs[0].font.size = Pt(11)
    h2a.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    for b, body in [
        ("Method 1 — Concentric R=99.8 mm Curved Center Pin (Zero Metal Hardware!): ",
         "Slide the edge-printed curved center pin from below the bottom dagger tip straight up along its skull-matching arc into the Center Diamond Hub until the spring-flex detent clicks home (3.15+ mm clearance past the concave inner crest — zero binding!). Weave a ponytail elastic or wig weft through its 3 diamond hair-lock windows for an all-day grip."),
        ("Method 2 — Mirror Anti-Wobble Curved C-Hook Side Forks (Included): ",
         "Click the Left & Right curved side forks into the 11.5° inward-tilted Side Scroll Bridges (10.40 × 2.55 mm tunnels). They tuck cleanly behind the solid outer C-hooks to eliminate convention bounce or side-to-side seesaw."),
        ("Method 3 — Cross-Lock Bobby Pins, French U-Pins & Clear Elastics: ",
         "Slide standard black bobby pins or French U-pins through the perpendicular 5.40 × 2.45 mm horizontal Center Hub tunnel and both Side Scroll Bridges, or lace a clear hair elastic directly around your ponytail tie."),
        ("Method 4 — Pro Sew-In Snap Wig-Comb Clip (28–32 mm Toupee Clip): ",
         "Four smooth Ø2.15 mm stitch eyelets frame the Center Diamond Hub so wig stylists can whip-stitch a metal snap-comb clip or millinery wire permanently into a styled cosplay wig."),
        ("Method 5 — Clean Smooth-Back Variant (Plate 3 / Curved_Clean_mm.stl): ",
         "Zero rear hardware with a silky head-contoured concave shell — ideal for E6000/contact-cement mounting onto headbands, EVA foam crowns, or custom hairpieces."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(body)

    # Section 2: Non-Affiliate Optional Hair Hardware BOM
    h2b = doc.add_heading("2. Optional Cosplay Wig Hardware BOM (100% Non-Affiliate — Printed Pins Included!)", level=2)
    h2b.runs[0].font.size = Pt(11)
    h2b.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    t_bom = doc.add_table(rows=4, cols=4)
    t_bom.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_bom.style = "Table Grid"
    bom_data = [
        ("Optional Add-On", "Exact Size / Spec", "Where It Mounts", "Amazon / Beauty-Supply Search String"),
        ("Printed Curved Pin + Side Forks", "Included on Plate 2 (0 supports!)", "Center Hub + Side Bridges", "No purchase needed — prints in ~2 g PLA+/PETG!"),
        ("Metal Snap Wig-Comb Clip", "28 mm – 32 mm 6-Tooth Toupee Clip", "4× Ø2.15 mm Center Eyelets", '"28mm 32mm snap wig comb clips 6 teeth black"'),
        ("Bobby Pins / Hair Elastics", "50 mm Waved Bobby Pins / Clear Elastics", "Center Cross-Tunnel + Side Bridges", '"matte black waved bobby pins 2 inch cosplay"'),
    ]
    for r_i, row in enumerate(bom_data):
        for c_i, val in enumerate(row):
            cell = t_bom.rows[r_i].cells[c_i]
            cell.text = val
            p = cell.paragraphs[0]
            p.runs[0].font.size = Pt(8.5)
            if r_i == 0:
                set_cell_bg(cell, "107A50")
                p.runs[0].bold = True
                p.runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif c_i == 0:
                p.runs[0].bold = True

    doc.add_page_break()

    # Page 2: Scaling Chart, 3-Plate Print Settings & Antique Metallic Finishing Recipe
    h2c = doc.add_heading("3. Adult Head & Styled Wig Uniform Scaling Chart", level=2)
    h2c.runs[0].font.size = Pt(11)
    h2c.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    doc.add_paragraph(
        "At 100% scale, the crest wraps 128° around the upper-back high-ponytail crown (180 mm arc length, 157.5 mm outer width, "
        "R_h = 80.5 mm / R_v = 104.0 mm with wig-cap & ponytail allowance). Always scale Plates 1 and 2 by the SAME uniform percentage "
        "in Bambu Studio so the concentric curved center pin keeps its Goldilocks +0.20 mm/side glide clearance!"
    )

    t_sz = doc.add_table(rows=6, cols=4)
    t_sz.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sz.style = "Table Grid"
    sz_data = [
        ("Bambu Uniform Scale", "Arc Width", "Outer Span (X)", "Recommended Cosplayer / Wig Fit"),
        ("88%", "158 mm", "139 mm", "Youth / Petite Head or Accent Mini-Crown"),
        ("94%", "169 mm", "148 mm", "Small Adult / Slicked-Back Natural Hair"),
        ("100% (Default)", "180 mm", "157.5 mm", "Standard Adult Head + Wig Cap / High Ponytail"),
        ("106%", "191 mm", "167 mm", "Voluminous Teased Cosplay Wig / Thick Ponytail Base"),
        ("112%", "202 mm", "176 mm", "Oversized Anime Ponytail Wefts (fits 256×256 bed)"),
    ]
    for r_i, row in enumerate(sz_data):
        for c_i, val in enumerate(row):
            cell = t_sz.rows[r_i].cells[c_i]
            cell.text = val
            p = cell.paragraphs[0]
            p.runs[0].font.size = Pt(8.5)
            if r_i == 0:
                set_cell_bg(cell, "16263A")
                p.runs[0].bold = True
                p.runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif r_i == 3:
                set_cell_bg(cell, "E6F8EE")
                p.runs[0].bold = True

    h2d = doc.add_heading("4. Verified 3-Plate Bambu Studio .3MF Settings (A1 Mini & P2S / X1C / P1S / A1)", level=2)
    h2d.runs[0].font.size = Pt(11)
    h2d.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    t_pr = doc.add_table(rows=6, cols=2)
    t_pr.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_pr.style = "Table Grid"
    pr_rows = [
        ("Plate / Parameter", "Verified Setting (Textured PEI Plate — Zero AMS Required)"),
        ("Plate 1 — Curved WigMount Crest", "Pre-oriented Face-UP (+Z), 0.16 mm High Quality (or 0.12 mm), 3 Arachne walls, 15% Gyroid, 5 mm outer brim, Organic Tree Supports (Build Plate Only, 0.20 mm Top Z) -> ZERO scars on front diamond facets! (~24 g PLA)"),
        ("Plate 2 — Curved Pin & Side Forks", "Flat at Z = 0, ZERO Supports (enable_support = 0), 4 walls, 100% infill! Edge-printing aligns continuous filament layers along the R=99.8 mm curve for unbreakable spring-detent flex! (~2 g PLA+ or PETG)"),
        ("Plate 3 — Clean Smooth-Back Crest", "Smooth head-contoured back with zero rear hardware; same Face-UP settings as Plate 1 (~22 g PLA)"),
        ("Detent Break-In Tip", "Slide the curved center pin in and out 2–3 times before con day to burnish the 45° self-supporting roof & spring detent to a crisp tactile click!"),
        ("Recommended Filaments", "Gunmetal / Dark Silver Silk PLA, Antique Gold Silk PLA, Matte Obsidian PLA, or PETG for hot outdoor conventions"),
    ]
    for r_i, (k, v) in enumerate(pr_rows):
        c0, c1 = t_pr.rows[r_i].cells
        c0.text, c1.text = k, v
        for c in (c0, c1):
            c.paragraphs[0].runs[0].font.size = Pt(8.8)
        if r_i == 0:
            set_cell_bg(c0, "16263A")
            set_cell_bg(c1, "16263A")
            c0.paragraphs[0].runs[0].bold = True
            c1.paragraphs[0].runs[0].bold = True
            c0.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
            c1.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        else:
            c0.paragraphs[0].runs[0].bold = True

    h2e = doc.add_heading("5. Pro Baroque Pewter / Gilded Gem Finish (Zero Airbrush Needed!)", level=2)
    h2e.runs[0].font.size = Pt(11)
    h2e.runs[0].font.color.rgb = RGBColor(20, 48, 88)

    for b, t in [
        ("1. Straight-Off-Plate Gunmetal Sheen: ", "Printing directly in dark gunmetal, antique bronze, or satin silver PLA immediately pops the crisp 4-facet diamond ridges and concave-fluted scroll horns with zero sanding needed."),
        ("2. Deep Baroque Recess Wash: ", "Brush thinned matte black/sepia acrylic wash into the recessed V-grooves framing both diamonds and the twin acanthus roots, then wipe raised bevels clean with a damp paper towel."),
        ("3. Metallic Rub-n-Buff & Gloss Gem Accent: ", "Lightly buff silver leaf or antique gold wax along the scroll crests, then brush a single drop of clear gloss varnish or jewel-tone metallic paint (sapphire, ruby, or emerald) over the 4 central diamond facets!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(t)

    p_ft = doc.add_paragraph()
    p_ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_ft = p_ft.add_run("\nShow off your finished cosplay wig & paint job — tag @CosplayDad3D on Instagram or post a Make on MakerWorld!")
    r_ft.italic = True
    r_ft.font.color.rgb = RGBColor(16, 128, 82)

    doc.save(docx_path)
    print(f"[DOCX] Saved {docx_path.name}", flush=True)

    ps_script = f"""
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open('{str(docx_path)}')
$doc.SaveAs([ref]'{str(pdf_path)}', [ref]17)
$doc.Close()
$word.Quit()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    shutil.copy2(pdf_path, mw_pdf_path)
    print(f"[PDF OK] {mw_pdf_path.name} ({mw_pdf_path.stat().st_size / 1024:.1f} KB)", flush=True)
    return mw_pdf_path


# ==============================================================================
# 5. MAKERWORLD UPLOAD ANSWERS WORD DOC (`00_MAKERWORLD_UPLOAD_ANSWERS.docx`)
# ==============================================================================
def build_upload_answers_docx() -> Path:
    out_path = MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading("MW_99 — MakerWorld Upload Answers (Copy-Paste Guide)", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "STAGE 2 COMPLETE — READY TO PUBLISH! Every file you need (real dark-gunmetal EmberStage covers + "
        "FDM-layer-preserving Cosplay Vanity alternate covers, 4 clean un-annotated real photos, worn mannequin "
        "renders, 5-way hidden pinning callouts, multi-light metallic shimmer GIF, 2-Page PDF Pinning Guide, "
        "verified A1 Mini + P2S 3-Plate Bambu .3mf profiles, and all 3 watertight STLs) is staged right inside "
        "this single MakerWorld_Ready/ folder."
    ).bold = True

    # SECTION 1
    doc.add_heading("Section 1 — Top Upload & Raw File Settings", level=2)
    for k, v in [
        ("Model Type Radio: ", "Original  (100% hand-coded Python manifold3d parametric CAD — zero AI meshes!)"),
        ("Raw Model File(s) to Drag In: ", "Upload all 3 watertight STLs right from this folder:"),
        ("  • File 1: ", "Baroque_Diamond_Crest_180mm_Curved_WigMount_mm.stl — Note: \"Head-contoured 180mm arc ponytail hair crest with hidden concentric curved center hub, side bridges & 4 wig-comb sew eyelets\""),
        ("  • File 2: ", "Baroque_Diamond_Crest_Wig_Hardware_Kit_mm.stl — Note: \"Support-free flat hardware kit: 1x concentric R=99.8mm curved diamond-pierced center pin + 2x mirror curved C-hook side forks\""),
        ("  • File 3: ", "Baroque_Diamond_Crest_180mm_Curved_Clean_mm.stl — Note: \"Clean smooth head-contoured back (zero rear hardware) for gluing to headbands, crowns, or EVA foam armor\""),
        ("Documentation PDF to Upload: ", "11_DOC_Baroque_Ponytail_Crest_Pinning_And_Print_Guide.pdf  (Slot: Assembly Guide / Documentation)"),
        ("* Does this model include a Laser & Cut model?: ", "No"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 2
    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=2)
    map_rows = [
        ("* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg  (Hand-painted antique silver & bronze real print hero!)  OR  01b_Cover_Web_CosplayVanity_4x3_2400x1800.jpg  (FDM-layer-preserving velvet & walnut vanity alternate — pick your favorite!)"),
        ("App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg  (Vertical mobile cover)  OR  02b_Cover_App_CosplayVanity_3x4_1800x2400.jpg"),
        ("* Real life photos (Upload 4 clean angles)", "03_RealLife_1_Painted_FrontHero_4x3.jpg, 04_RealLife_2_Painted_Left28_Angle_4x3.jpg, 05_RealLife_3_Painted_Right50_Curve_4x3.jpg, 05b_RealLife_4_Painted_MacroDiamond_4x3.jpg  (ZERO text/lines — 100% genuine un-composited painted print camera angles!)"),
        ("Model Pictures (Public Swipe Carousel)", "Select in order: 06_Gallery_1_CosplayVanity_Lifestyle_4x3.jpg, 10_Gallery_5_Painted_Hero_Arc_Spin.gif, 07_Gallery_2_Worn_On_Head_128Deg_Wrap_4x3.jpg, 08_Gallery_3_Hidden_5Way_Pinning_Callouts_4x3.jpg, 09_Gallery_4_3Plate_Bambu_And_Scaling_4x3.jpg (+ 03_, 04_, 05_)"),
        ("Documentation (Assembly Guide)", "11_DOC_Baroque_Ponytail_Crest_Pinning_And_Print_Guide.pdf"),
    ]
    t_m = doc.add_table(rows=len(map_rows) + 1, cols=2)
    t_m.style = "Table Grid"
    t_m.rows[0].cells[0].text = "MakerWorld Form Slot"
    t_m.rows[0].cells[1].text = "Exact File(s) in MakerWorld_Ready/"
    for c in t_m.rows[0].cells:
        set_cell_bg(c, "16263A")
        c.paragraphs[0].runs[0].bold = True
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
    for i, (sl, fn) in enumerate(map_rows, start=1):
        t_m.rows[i].cells[0].text = sl
        t_m.rows[i].cells[0].paragraphs[0].runs[0].bold = True
        t_m.rows[i].cells[1].text = fn

    # SECTION 3
    doc.add_heading("Section 3 — Model Information, IP-Safe Tags, License & Exclusive Program", level=2)
    titles = [
        "Baroque Ponytail Hair Crest — Curved Wig Pin Rig",
        "Curved Filigree Ponytail Crown — Hidden Hair Pins",
        "Cosplay High-Ponytail Hair Crest (A1 Mini Ready)",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    p_t = doc.add_paragraph()
    p_t.add_run("* Model Name (STRICT <= 50-char hard limit — 3 SEO options):").bold = True
    for i, t in enumerate(titles, 1):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"Option {i} [{len(t)}/50 chars]: ").bold = True
        p.add_run(t)

    tags_list = [
        "cosplay", "cosplay hairpin", "ponytail crown", "hair crest", "filigree tiara",
        "hair clip", "hair fork", "curved hairpin", "wig accessory", "baroque crown",
        "fantasy cosplay", "anime cosplay", "hair comb", "diamond crest", "back of head crown",
        "high ponytail", "wearable", "cosplay prop", "larp", "costume",
        "a1 mini", "no supports", "bambulab", "cosplaydad3d",
    ]
    tags_str = ", ".join(tags_list)

    for k, v in [
        ("* Category: ", "Hobby & DIY > Cosplay  (or Fashion > Hair Accessories)"),
        ("Tags (100% IP-Safe — copy-paste comma list): ", tags_str),
        ("* License -> Standard Digital File License: ", "Allow adaptations: No  |  Allow commercial uses: No  |  Allow sharing/redistribution: No  |  Bambu Handy only: No (CRITICAL: must be No so PC Bambu Studio users can scale & slice!)"),
        ("* Visibility: ", "Public"),
        ("✅ ELIGIBLE — Exclusive Model Program & AIGC Status: ",
         "Turn 'Join the Exclusive Model Program' -> ON (+10%–25% bonus points & cash rewards when published exclusively on MakerWorld!) "
         "and leave 'AI-Generated (AIGC)' -> No! Verified 100% original hand-coded Python manifold3d parametric CAD "
         "(zero Tripo / Meshy / AI-generated mesh in 03_Tripo_Raw_90MB/)."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    # SECTION 4 — Rich-Text Copy-Paste Description
    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description & Boost Me Copy", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Baroque Diamond Filigree High-Ponytail Hair Crest — Head-Contoured + Concentric Curved Center Pin & Hidden Wig Rig!", level=2)
    p_d1 = doc.add_paragraph()
    p_d1.add_run("2-PAGE ILLUSTRATED PINNING PDF GUIDE + 3-PLATE BAMBU .3MF (FITS A1 MINI!) INCLUDED! ").bold = True
    p_d1.add_run(
        "Sculpted directly in CAD for razor-sharp 4-facet pyramidal diamond gems, silky concave-fluted outer scroll horns, "
        "and twin acanthus wing blades—anatomically curved to hug the upper-back high-ponytail crown of an adult head with zero awkward flat-ornament gap!"
    )

    doc.add_heading("5 Hidden High-Ponytail & Cosplay Wig Pinning Options (0.0 mm Visible from Front!)", level=3)
    for b, txt in [
        ("1. Concentric R = 99.8 mm Curved Center Ponytail Pin (Zero Metal Hardware!): ",
         "Prints 100% support-free flat on its side edge so continuous filament strands follow the exact skull curve for unbreakable strength. Glides concentrically up from below the lower dagger tip into the matching curved Center Diamond Hub (3.15+ mm clearance past the concave inner crest — zero binding!) and clicks home with a spring-flex detent tang + 3 diamond hair-lock windows."),
        ("2. Mirror Anti-Wobble Curved C-Hook Side Forks (Included): ",
         "Click into the 11.5° inward-tilted Left & Right Scroll Bridges (10.40 × 2.55 mm) and tuck cleanly behind the solid outer C-hooks to eliminate convention bounce or seesaw tilt."),
        ("3. Cross-Lock Bobby Pins, French U-Pins & Ponytail Elastic Lacing: ",
         "Perpendicular 5.40 × 2.45 mm horizontal Center Hub tunnel + both Side Scroll Bridges accept standard bobby pins, French U-pins, mini alligator clips, or clear hair elastics laced right around your ponytail tie."),
        ("4. Sew-In Snap Wig-Comb Clip (28–32 mm Toupee Clip): ",
         "Four smooth Ø2.15 mm stitch eyelets around the Center Diamond Hub let pro wig stylists whip-stitch a metal snap-comb clip or wire directly into a styled cosplay wig."),
        ("5. Clean Smooth-Back STL Included (Plate 3): ",
         "Curved_Clean_mm.stl gives you a smooth head-contoured back with zero rear hardware for gluing onto headbands, crowns, or EVA foam armor."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(txt)

    doc.add_heading("Quick Specifications & Verified 3-Plate Print Settings", level=3)
    t_sp = doc.add_table(rows=6, cols=2)
    t_sp.style = "Table Grid"
    for r_i, (sk, sv) in enumerate([
        ("Head-Wrap Scale (100%)", "180 mm arc (128° wrap) • 157.5 × 93.6 × 57.3 mm outer footprint — fits Bambu A1 Mini, A1, P1S, P2S & X1C!"),
        ("Featherweight Comfort", "~24 g Crest + ~2 g Hardware Kit (~26 g total PLA — zero headache or wig drag at all-day conventions!)"),
        ("Plate 1 & 3 (Crest Face-UP)", "0.16 mm High Quality (or 0.12 mm) • 3 Arachne walls • 15% Gyroid • Tree Supports (Build Plate Only) — 0 scars on front facets!"),
        ("Plate 2 (Curved Pin + Side Forks)", "Flat on Z = 0 • ZERO Supports • 4 walls / 100% infill (PLA+ or PETG recommended for crisp spring-detent click)"),
        ("Wig Scaling", "Uniformly scale Plates 1 & 2 together: 88% Youth • 94% Small • 100% Standard Adult • 106–112% Voluminous Styled Wig"),
        ("Files Included", "3-Plate Bambu .3MF (A1 Mini + P2S) + 3 watertight STLs + Illustrated 2-Page Pinning & Painting PDF Guide"),
    ]):
        t_sp.rows[r_i].cells[0].text = sk
        t_sp.rows[r_i].cells[0].paragraphs[0].runs[0].bold = True
        t_sp.rows[r_i].cells[1].text = sv

    p_end = doc.add_paragraph()
    p_end.add_run(
        "\nPost a Make showing your filament finish or cosplay wig styling — and drop a comment telling me which fantasy or anime "
        "hairpiece I should engineer next! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button)", level=3)
    b_title = "Crowned Your Cosplay Ponytail? Toss a Boost!"
    b_msg = (
        "Engineering the 128-degree skull wrap, concentric R=99.8mm curved center pin with zero-collision sweep clearance, "
        "anti-wobble side forks, 3-plate A1 Mini .3mf, and illustrated pinning PDF took real CAD & bench hours so you can "
        "pin up and hit the con floor in seconds. A free Boost fuels the next wearable cosplay piece!"
    )
    assert len(b_title) <= 60
    p1 = doc.add_paragraph(style="List Bullet")
    p1.add_run(f"Boost Title ({len(b_title)}/60 chars): ").bold = True
    p1.add_run(b_title)
    p2 = doc.add_paragraph(style="List Bullet")
    p2.add_run("Boost Message: ").bold = True
    p2.add_run(b_msg)

    # SECTION 5
    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    prof_name = "0.16mm 3-Plate Crest + Support-Free Pin Kit"
    assert len(prof_name) <= 50
    for k, v in [
        ("Primary .3MF to Upload (Recommended — unlocks A1 Mini badge!): ", f"{OUT_3MF_A1M.name}  (right inside MakerWorld_Ready/ — automatically slices on A1 Mini, A1, P1S, P2S & X1C!)"),
        ("Optional 256mm P2S .3MF Also Staged: ", f"{OUT_3MF_P2S.name}  (right inside MakerWorld_Ready/)"),
        ("Print Profile Name: ", f"{prof_name}  [{len(prof_name)}/50 chars]"),
        ("Print Profile Cover Photo: ", "05b_RealLife_4_Painted_MacroDiamond_4x3.jpg  (clean un-annotated real-print painted macro photo!)"),
        ("Print Profile Description: ",
         "Pre-oriented 3-plate Bambu Studio profile (fits A1 Mini 180×180 AND all 256×256 Bambu printers — no AMS required, ~26g total!). "
         "Plate 1 prints the 180mm Curved WigMount Crest Face-UP (+Z) at 0.16mm HQ with 3 Arachne walls, 15% Gyroid, 5mm outer brim, and Build-Plate-Only Tree Supports so ZERO supports touch the front diamond facets. "
         "Plate 2 prints the Concentric Curved Center Pin + Mirror C-Hook Side Forks flat at Z=0 with ZERO supports and 4 walls / 100% infill for unbreakable curved filament strength. "
         "Plate 3 provides the Clean Smooth-Back variant for headbands or glue-on rigs."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)
    print(f"[DOCX] Saved {out_path.name}", flush=True)
    return out_path


# ==============================================================================
# 6. INSTAGRAM POST & AD INSTRUCTIONS WORD DOC
# ==============================================================================
def build_instagram_docx() -> Path:
    out_path = IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading("MW_99 — Instagram 4:5 Carousel, Reel & Meta Ad Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All native 4:5 carousel files (1440×1800 JPGs + 1080×1350 multi-light metallic shimmer Reel MP4) "
        "are ready in exact swipe order right inside Instagram_Ready/ (pro tip: pick EITHER 01_ or 01b_ as Slide 1, "
        "and also post Slide 3 standalone as a Reel!):"
    ).bold = True

    for s in [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1A — Full-bleed dark-fantasy worn high-ponytail cosplay editorial hero!)  OR  01b_IG_Hero_RealPainted_4x5_1440x1800.jpg  (Slide 1B — Real hand-painted antique silver & bronze studio print!)  OR  01c_IG_Hero_Luxury_Velvet_4x5_1440x1800.jpg",
        "02_IG_Worn_On_Head_128Deg_Wrap_4x5_1440x1800.jpg  (Slide 2 — Adult Mannequin Rear 3/4 + Top-Down 128° anatomical skull-hug wrap!)",
        "03_IG_Painted_Hero_Arc_Reel_4x5_1080x1350.mp4  (Slide 3 — 12.8s smooth real-print turntable hero-arc Reel showing the hand-painted antique silver/bronze finish!)",
        "04_IG_5Way_Hidden_Pinning_Rig_4x5_1440x1800.jpg  (Slide 4 — Concealed 5-way rear pinning rig + concentric curved center pin sweep + 0-support kit!)",
        "05_IG_3Plate_A1Mini_And_Scaling_4x5_1440x1800.jpg  (Slide 5 — 3-Plate Bambu .3MF fitting A1 Mini! + Wig Scaling Chart + 2-page PDF Guide)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA End-Card)",
    ]:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Tired of 3D-printed cosplay hair crowns that print flat, stick awkwardly off the back of your wig, or need messy hot-glued clips? 👑✨\n\n"
        "I engineered this Baroque Diamond Filigree High-Ponytail Hair Crest (MW_99) to wrap a full 128° around the back of an adult head — "
        "complete with a concentric curved center ponytail pin that glides right along your skull curve with ZERO metal hardware and ZERO front poke-out!\n\n"
        "• 5 hidden pinning options built in: curved center pin + anti-wobble side forks + bobby pin / elastic slots + 4 sew-in wig-comb eyelets (+ a clean smooth-back STL)\n"
        "• Featherweight ~26g complete kit — zero wig drag during 10-hour con days\n"
        "• 3-plate Bambu Studio .3mf (fits A1 Mini, A1, P1S, P2S & X1C!) + 2-page illustrated PDF pinning guide\n\n"
        "💬 Comment CREST (or tap the link in bio @cosplaydad3d) for the free MakerWorld download — mobile tip: "
        "tap Collect / Save on MakerWorld so it's waiting right in Bambu Studio on your PC!\n\n"
        "Would you print this in dark gunmetal pewter, antique royal gold, or icy silver silk PLA? 👇\n\n"
        "#3dprinting #cosplay #bambulab #makerworld #cosplaywig #hairpiece #baroque #fantasycosplay "
        "#animecosplay #3dprintedcosplay #hairpin #cosplayaccessories #a1mini #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Desktop Meta Ads Manager & Story Funnel Notes", level=2)
    for b, t in [
        ("Comment-to-DM Keyword: ", "CREST  (after publishing on MakerWorld, run stamp_makerworld_url.py MW_99 <LIVE_URL> --dm-keyword CREST)"),
        ("Meta Ads Manager Audience: ", "Desktop Ads Manager ONLY (avoids 30% iOS Boost fee) • Interests: 3D Printing AND (Cosplay OR Fantasy OR Hair Accessories) • $5/day Traffic campaign -> Live MakerWorld URL"),
        ("Story Link Sticker Label: ", "FREE PONYTAIL CREST STL"),
    ]:
        p2 = doc.add_paragraph(style="List Bullet")
        p2.add_run(b).bold = True
        p2.add_run(t)

    doc.save(out_path)
    print(f"[DOCX] Saved {out_path.name}", flush=True)
    return out_path


# ==============================================================================
# 7. UPDATE MW_99 MODEL_LISTING.md
# ==============================================================================
def update_model_listing() -> None:
    md_path = PROJ_DIR / "MODEL_LISTING.md"
    md_path.write_text(
        """# Baroque Diamond Filigree High-Ponytail Hair Crest (`MW_99`)

- **Model Folder**: `MW_99_Baroque_Diamond_Filigree_Ponytail_Crest`
- **Category**: Wearable Cosplay Accessories & Hairpieces • Fantasy / Baroque Crown
- **Release Status**: **STAGE 2 MAKERWORLD READY** — Real Gunmetal-PLA EmberStage Photos + FDM-Layer-Preserving Cosplay Vanity Lifestyle Cover + Cycles Mannequin & 5-Way Pinning Renders + CLI-Verified 3-Plate Bambu Studio `.3mf` Profiles (`A1 Mini` + `P2S`) + 2-Page Illustrated Pinning PDF Guide + Complete Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **Exclusive Program Eligibility**: **YES (`Join Exclusive Model Program = ON`, `AIGC = No`)** — 100% hand-coded Python `manifold3d` parametric CAD (`03_Tripo_Raw_90MB/` empty)
- **Tags**: `cosplay, cosplay hairpin, ponytail crown, hair crest, filigree tiara, hair clip, hair fork, curved hairpin, wig accessory, baroque crown, fantasy cosplay, anime cosplay, hair comb, diamond crest, back of head crown, high ponytail, wearable, a1 mini, no supports, bambulab, cosplaydad3d`
- **Upload Checklist**:
  - [x] Engineered Wig-Mount Hair Crest `.stl` (`Baroque_Diamond_Crest_180mm_Curved_WigMount_mm.stl` — `157.5 × 93.6 × 57.3 mm` Face-UP Orientation, `~24 g` PLA, `229,334` tris, `0` defects) in `05_Final_STL_Under500k/`
  - [x] Curved Clean Shell `.stl` (`Baroque_Diamond_Crest_180mm_Curved_Clean_mm.stl` — smooth head-contoured back with zero rear hardware, `227,124` tris, `0` defects) in `05_Final_STL_Under500k/`
  - [x] Support-Free Companion Hardware Kit `.stl` (`Baroque_Diamond_Crest_Wig_Hardware_Kit_mm.stl` — 1× Edge-Printed Concentric `R = 99.8 mm` Curved Diamond-Pierced Center Pin + 2× Curved C-Hook Side Forks, `72.9 × 34.1 × 10.0 mm`, `~2 g` PLA, `0` supports) in `05_Final_STL_Under500k/`
  - [x] CLI-Verified Native Bambu Studio 3-Plate `.3mf` Print Profiles (`MW_99_Baroque_Ponytail_Crest_3Plate_A1Mini.3mf` + `MW_99_Baroque_Ponytail_Crest_3Plate_P2S.3mf`) in `06_Bambu_3MF_Profile/`
  - [x] Real Gunmetal-PLA EmberStage Studio Photos (`01`–`05`) + Engineered Fit Sheet in `07_Real_Print_Photos/`
  - [x] 2-Page Illustrated Pinning, Wig-Mounting & Print Guide (`.docx` + `.pdf`) in `08_Build_Guide/`
  - [x] Complete Stage-2 Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **MakerWorld Published Date**: `Pending`

---

## MakerWorld Listing Description

```text
Baroque Diamond Filigree High-Ponytail Hair Crest — sculpted directly in CAD for razor-sharp 4-facet diamond gems, silky concave-fluted outer scroll horns, and molded specifically to hug the upper-back high-ponytail crown of an adult head!

2-PAGE ILLUSTRATED PINNING PDF GUIDE + 3-PLATE BAMBU STUDIO .3MF (FITS A1 MINI!) INCLUDED!

Unlike flat ornaments that stick out awkwardly off the back of a head or straight clips that bind on curved shells, this 180 mm arc-width crest wraps 128° around the back of the head (R_h = 80.5 mm, R_v = 104.0 mm with wig/hair allowance) and features a Concentric Curved Center Pinning Tunnel paired with a matching Curved Ponytail Pin + Anti-Wobble Curved C-Hook Side Forks — all verified across their full continuous 3D insertion sweeps with 0.0000 mm³ collision!

• Multi-Method Hidden High-Ponytail Pinning Options (0.0 mm Visible from Front!):
  1. Concentric R = 99.8 mm Curved Diamond-Pierced Center Ponytail Pin (Zero Metal Hardware!):
     - Prints 100% support-free flat on its side edge so continuous filament strands trace the exact skull curve for maximum strength.
     - Glides concentrically from completely outside the bottom dagger tip straight up into the matching curved Center Diamond Hub (3.15+ mm clear gap past the concave inner crest across the entire insertion arc — zero binding!) and clicks home with a radial spring-flex detent tang and positive thumb-stop shoulder.
     - Features a wavy hair-grip profile and 3 self-supporting 45° diamond hair-lock windows so ponytail elastics and wig wefts weave right through the pin.
  2. Anti-Wobble Curved C-Hook Side Forks (Mirror Pair Included!):
     - Click cleanly into the 11.5° inward-tilted Left & Right Scroll Bridges (10.40 × 2.55 mm tunnels) and hug strictly behind the solid outer C-hooks to eliminate convention bounce or seesaw tilt.
  3. Cross-Lock Bobby Pins, French U-Pins, Mini Alligator Clips & Ponytail Elastic Lacing:
     - Center Hub includes a perpendicular 5.40 × 2.45 mm horizontal cross-lock tunnel for bobby pins, U-pins, or hair elastics.
     - Left & Right Side Scroll Bridges (10.40 × 2.55 mm) also accept bobby pins, U-pins, mini alligator clips, or clear hair elastic/ribbon laced around the ponytail base.
  4. Sew-In Snap Wig-Comb Clip (28–32 mm Toupee Clip):
     - Four smooth Ø2.15 mm closed corner stitch eyelets around the Center Diamond Hub let pro wig stylists whip-stitch a metal snap-comb clip or wire directly into a styled cosplay wig.
  5. Curved Clean Shell (`Curved_Clean_mm.stl`):
     - Smooth head-molded concave back with zero rear hardware for gluing onto headbands, foam armor, or custom rigs.

• Featherweight Face-UP Print Settings (~26 g Complete Kit — Fits Bambu A1 Mini!):
  - Curved Footprint: `157.5 × 93.6 × 57.3 mm` (`180 mm` arc width)
  - Pre-Oriented Face-UP (`+Z`): Keeps 100% of the sculpted front show-face, diamond gem facets, and concave flutes completely untouched by supports!
  - Plate 1 (`Curved_WigMount_mm.stl`): `0.16 mm` High Quality (or `0.12 mm`), `3` Arachne walls, `15%` Gyroid infill, `5 mm` outer brim, Organic Tree Supports (`Auto · Build plate only`).
  - Plate 2 (`Wig_Hardware_Kit_mm.stl`): Flat at `Z = 0`, `0` supports, `4` walls / `100%` infill (PLA+ or PETG recommended for crisp springy detent click).
  - Plate 3 (`Curved_Clean_mm.stl`): Clean smooth-back headband/glue variant.

Questions or want to share your cosplay build? Tag me on Instagram @CosplayDad3D or visit https://cosplaydad3d.web.app!
```
""",
        encoding="utf-8",
    )
    print("[UPDATED] MODEL_LISTING.md", flush=True)


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--lifestyle-src", default="", help="Optional path to new FDM-layer-preserving Cosplay Vanity image")
    ap.add_argument("--skip-video", action="store_true")
    args = ap.parse_args()

    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    if not (OUT_3MF_A1M.exists() and OUT_3MF_P2S.exists()):
        build_all_mw99_3mfs()
    else:
        print(f"[3MF CACHED] Using CLI-verified {OUT_3MF_A1M.name} & {OUT_3MF_P2S.name}", flush=True)

    photos = prepare_curated_real_photos()
    if not args.skip_video:
        build_relighting_sweep_media(photos)
    lpath = Path(args.lifestyle_src) if args.lifestyle_src else None
    build_makerworld_and_instagram_images(photos, lifestyle_path=lpath)
    build_pinning_guide_pdf()
    build_upload_answers_docx()
    build_instagram_docx()
    update_model_listing()

    print("[FB KIT] Running build_facebook_community_ready.py MW_99 --archetype cosplay_led ...", flush=True)
    res = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), "MW_99", "--archetype", "cosplay_led"],
        capture_output=True,
        text=True,
    )
    print(res.stdout, flush=True)
    if res.returncode != 0:
        print(res.stderr, flush=True)
        raise RuntimeError(f"build_facebook_community_ready failed: {res.returncode}")

    # Copy our clean text-free Rule-D Painted Hero-Arc 4:3 video into Facebook_And_Community_Ready/
    fb_dir = PROJ_DIR / "Facebook_And_Community_Ready"
    mw_mp4 = MW_DIR / "10b_Painted_Hero_Arc_Spin_4x3.mp4"
    if fb_dir.exists() and mw_mp4.exists():
        shutil.copy2(mw_mp4, fb_dir / "04_FB_Clean_Video.mp4")

    print("\n=== ALL THREE FOLDERS COMPLETE FOR MW_99 ===", flush=True)


if __name__ == "__main__":
    main()
