#!/usr/bin/env python3
"""
MW_259 — FlexiWave Compliant Accordion Torus Fidget (Zero-TPU)
Stage-2 Trio Refresh: All-3-Editions Studio Photos, Gap-Hidden Edited Fidget-Flip
Videos & GIFs, and Complete Three-Folder MakerWorld / Instagram / Facebook Package
===================================================================================
Ground-truth effective .3mf settings (verified in Metadata/model_settings.config &
Bambu Studio CLI slicing for both 3Plate_Individual & Trio_1Plate .3mf):
  - Printer: Bambu Lab P2S 0.4 nozzle | Textured PEI Plate
  - Layer height: 0.16 mm (0.20 mm initial layer; per-object overrides on all editions)
  - Walls: 2 wall loops | Infill: 0% infill (thin-wall compliant design)
  - Supports: enable_support=0 (support-free) | Brim: no_brim
  - Filaments:
      * 3-Plate Individual: Palm 48 & Pocket 38 = Bambu PLA Tough+ (E1),
        UltraFine 58 = Bambu PLA Basic (E2)
      * Trio 1-Plate: All 3 editions = Bambu PLA Tough+ (E1)
  - Sliced weights (Bambu Studio CLI --slice 0):
      * Palm 48: 34.46 g (~34.5 g, 2h 34m)
      * UltraFine 58: 26.82 g (~26.8 g, 1h 31m)
      * Pocket 38: 19.74 g (~19.7 g, 1h 33m)
      * Trio 1-Plate (all 3 together): 79.96 g (~80.0 g, 5h 25m)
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
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.publishing.ip_and_seo import assert_ip_safe

MODEL_FOLDER = "MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget"
TMF_3PLATE = "MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget_3Plate_Individual.3mf"
TMF_TRIO = "MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget_Trio_1Plate.3mf"
CATEGORY_LIVE = "Household > Office"

TAGS_10 = [
    "fidget toy",
    "stress relief",
    "compliant mechanism",
    "desk toy",
    "sensory fidget",
    "accordion ring",
    "torus fidget",
    "squishy pla",
    "print in place",
    "no supports",
]
assert len(TAGS_10) == 10

TITLES = [
    "FlexiWave Squishy Accordion Torus Fidget (No TPU)",  # 49/50
    "Squishy Compliant Accordion Ring Fidget (3 Sizes)",  # 49/50
    "Zero-TPU Flexible Accordion Fidget Ring Trio",       # 44/50
]
for _t in TITLES:
    assert len(_t) <= 50, f"Title exceeds 50 chars: {_t}"

PROFILE_NAME_1 = "3-Plate Solo (0.16mm • 2-Wall • PLA • No Support)"
PROFILE_NAME_2 = "Trio 1-Plate (All 3 Sizes • 0.16mm 2-Wall PLA)"
assert len(PROFILE_NAME_1) <= 50 and len(PROFILE_NAME_2) <= 50

# Surgical 0.10s gap-verified highlight clips from raw 26.8s hand demo video:
# Broken gap exposed at 04.9-05.0, 05.5-05.6, 06.3-06.4, 07.0-07.5, 11.0-11.2, 15.0-15.5, 24.3-24.4s.
# Every interval below has ZERO broken-gap exposure and continuous dynamic flipping/squishing:
DEMO_CLIPS = [
    (3.10, 4.75),    # 1.65s: smooth compliant oval squish & torus invert
    (11.45, 14.15),  # 2.70s: wave bend, full-circle invert, diamond wave
    (19.20, 24.10),  # 4.90s: roll, figure-8 wave twist, snappy flips, diamond squish, bow-tie pinch
]
DEMO_GIF_WINDOW = (19.50, 23.95)  # 4.45s: natural oval-to-oval loop, zero broken gap
TRIO_ARC_WINDOW = (0.50, 6.25)    # 5.75s: seamless boomerang arc of all 3 printed rings

# Exact 4:3 fractional crops removing left spare bracket (x<=0.08), top blue strip (y<=0.06), & top-left cord
CROP_SHOT01 = (0.100, 0.095, 0.930, 0.925)  # 0.83 x 0.83
CROP_SHOT05 = (0.085, 0.085, 0.935, 0.935)  # 0.85 x 0.85
CROP_SHOT06 = (0.090, 0.080, 0.950, 0.940)  # 0.86 x 0.86
CROP_SHOT04 = (0.100, 0.095, 0.930, 0.925)  # 0.83 x 0.83 (same 0deg geometry as shot01)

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
    import re
    prose = re.sub(r"\b[A-Za-z0-9_]+\.stl\b", "", text, flags=re.I)
    low = prose.lower()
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


def _crop_and_clean_4x3(
    src: Path,
    dst: Path,
    crop_frac: tuple[float, float, float, float],
    contrast: float = 1.04,
) -> None:
    """Save crisp un-annotated 2400x1800 4:3 real photo removing outer studio clutter."""
    with Image.open(src) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = crop_frac
    im = im.crop((int(round(w * x0)), int(round(h * y0)), int(round(w * x1)), int(round(h * y1))))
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
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=34, threshold=3))
    im.save(dst, "JPEG", quality=95, optimize=True)


def _clean_cover_backdrop(im: Image.Image) -> Image.Image:
    """Gently dissolve dark far-left/top-left mat hardware edges into rich dark studio charcoal (branded covers ONLY)."""
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    xf = xx / float(w)
    yf = yy / float(h)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = np.max(arr, axis=2) - np.min(arr, axis=2)
    # Only target dark neutral pixels in the upper-left off-turntable mat zone (zero effect on orange rings or gray felt!)
    zone_x = np.clip((0.30 - xf) / 0.12, 0.0, 1.0)
    zone_y = np.clip((0.52 - yf) / 0.16, 0.0, 1.0)
    # Also fade the thin top-left cord curve up to y=0.38, x=0.32
    dark_mask = np.clip((52.0 - lum) / 22.0, 0.0, 1.0) * np.clip((26.0 - sat) / 14.0, 0.0, 1.0)
    w_fade = zone_x * zone_y * dark_mask
    bg = np.array([8.0, 14.0, 11.0], dtype=np.float32)
    out = arr * (1.0 - w_fade[:, :, None]) + bg[None, None, :] * w_fade[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def _render_video_overlay_png(
    size: tuple[int, int],
    badge: str,
    headline: str,
    subline: str | None = None,
    top_pill: str | None = None,
    out_path: Path = Path("overlay.png"),
) -> Path:
    """Render crisp transparent RGBA @CosplayDad3D lower-third overlay banner for video compositing."""
    W, H = size
    theme = cse.CATEGORY_THEMES["mini_utility"]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    is_vertical = H > W
    if top_pill and is_vertical:
        f_tp = cse.load_din(30, 700, 86)
        bb = f_tp.getbbox(top_pill)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pw, ph = tw + 48, th + 24
        px = (W - pw) // 2
        py = int(H * 0.038)
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=(*theme.pill_bg, 245))
        d.text((px + 24 - bb[0], py + 12 - bb[1]), top_pill, font=f_tp, fill=(*theme.pill_fg, 255))

    # Bottom safe dark-glass card (strictly in empty lower band: y = 78%..96%!)
    margin_x = int(W * 0.045)
    card_y0 = int(H * (0.785 if not is_vertical else 0.775))
    card_y1 = int(H * (0.962 if not is_vertical else 0.952))
    card_x0, card_x1 = margin_x, W - margin_x
    d.rounded_rectangle(
        [card_x0, card_y0, card_x1, card_y1],
        radius=22,
        fill=(10, 18, 14, 224),
        outline=(*theme.pill_bg, 245),
        width=3,
    )

    f_badge = cse.load_din(24 if not is_vertical else 28, 700, 86)
    f_head = cse.load_din(50 if not is_vertical else 56, 700, 84)
    f_sub = cse.load_din(25 if not is_vertical else 28, 600, 88)

    # Fit headline if wider than card
    max_tw = (card_x1 - card_x0) - 56
    h_size = 50 if not is_vertical else 56
    while h_size > 26:
        f_head = cse.load_din(h_size, 700, 84)
        bb_h = f_head.getbbox(headline)
        if (bb_h[2] - bb_h[0]) <= max_tw:
            break
        h_size -= 2

    # Draw centered badge pill sitting inside top of card
    bb_b = f_badge.getbbox(badge)
    bw, bh = (bb_b[2] - bb_b[0]) + 34, (bb_b[3] - bb_b[1]) + 14
    bx = (W - bw) // 2
    by = card_y0 + 14
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2, fill=(*theme.pill_bg, 255))
    d.text((bx + 17 - bb_b[0], by + 7 - bb_b[1]), badge, font=f_badge, fill=(*theme.pill_fg, 255))

    # Draw centered bold headline
    bb_h = f_head.getbbox(headline)
    hw, hh = bb_h[2] - bb_h[0], bb_h[3] - bb_h[1]
    hx = (W - hw) // 2 - bb_h[0]
    hy = by + bh + (14 if subline else 20) - bb_h[1]
    # Subtle drop shadow
    d.text((hx + 2, hy + 2), headline, font=f_head, fill=(0, 0, 0, 180))
    d.text((hx, hy), headline, font=f_head, fill=(250, 252, 255, 255))

    if subline:
        s_size = 25 if not is_vertical else 28
        while s_size > 16:
            f_sub = cse.load_din(s_size, 600, 88)
            bb_s = f_sub.getbbox(subline)
            if (bb_s[2] - bb_s[0]) <= max_tw:
                break
            s_size -= 2
        sw = bb_s[2] - bb_s[0]
        sx = (W - sw) // 2 - bb_s[0]
        sy = by + bh + 14 + hh + 12 - bb_s[1]
        d.text((sx, sy), subline, font=f_sub, fill=(*theme.subtitle_rgb, 255))

    ov.save(out_path, "PNG")
    return out_path


def build_edited_videos_and_gifs(
    raw_demo_4x3: Path,
    raw_demo_4x5: Path,
    trio_arc_4x3: Path,
    trio_arc_4x5: Path,
    photos_dir: Path,
    mwr_dir: Path,
    ig_dir: Path,
    fb_dir: Path,
) -> None:
    """Build gap-hidden edited fidget-flip videos (with & without text), IG reels, and looping GIFs."""
    xf = 0.15  # smooth crossfade between highlight clips

    def _build_montage(
        src_mp4: Path,
        out_clean: Path,
        out_text: Path | None,
        size: tuple[int, int],
        beats: list[tuple[str, str, str | None, str | None]],
    ) -> None:
        # Build clean 3-clip crossfade montage at smooth 30 fps
        durs = [t1 - t0 for t0, t1 in DEMO_CLIPS]
        # Offset for xfade between clip0 and clip1: d0 - xf
        off1 = durs[0] - xf
        # Offset for xfade between (0+1) and clip2: d0 + d1 - 2*xf
        off2 = durs[0] + durs[1] - 2 * xf
        total_dur = sum(durs) - 2 * xf

        grade = "fps=30,eq=contrast=1.06:saturation=1.08:brightness=0.02,unsharp=3:3:0.45:3:3:0.0,format=yuv420p"
        fc = (
            f"[0:v]trim=start={DEMO_CLIPS[0][0]:.2f}:end={DEMO_CLIPS[0][1]:.2f},setpts=PTS-STARTPTS,{grade}[v0];"
            f"[0:v]trim=start={DEMO_CLIPS[1][0]:.2f}:end={DEMO_CLIPS[1][1]:.2f},setpts=PTS-STARTPTS,{grade}[v1];"
            f"[0:v]trim=start={DEMO_CLIPS[2][0]:.2f}:end={DEMO_CLIPS[2][1]:.2f},setpts=PTS-STARTPTS,{grade}[v2];"
            f"[v0][v1]xfade=transition=fade:duration={xf:.2f}:offset={off1:.2f}[v01];"
            f"[v01][v2]xfade=transition=fade:duration={xf:.2f}:offset={off2:.2f}[vout]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(src_mp4),
                "-filter_complex", fc,
                "-map", "[vout]",
                "-an",
                "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(out_clean),
            ],
            check=True,
        )
        mb_c = out_clean.stat().st_size / (1024 * 1024)
        print(f"[MW_259 Video] Built clean montage -> {out_clean.name} ({total_dur:.2f}s, {mb_c:.2f} MB)")

        if out_text is not None:
            split_t = round(total_dur * 0.47, 2)
            with tempfile.TemporaryDirectory() as td:
                tdp = Path(td)
                p1 = _render_video_overlay_png(size, *beats[0], out_path=tdp / "ov1.png")
                p2 = _render_video_overlay_png(size, *beats[1], out_path=tdp / "ov2.png")
                fc_ov = (
                    f"[1:v]format=rgba,fade=t=in:st=0.10:d=0.25:alpha=1,fade=t=out:st={split_t - 0.25:.2f}:d=0.25:alpha=1[o1];"
                    f"[2:v]format=rgba,fade=t=in:st={split_t:.2f}:d=0.25:alpha=1,fade=t=out:st={total_dur - 0.30:.2f}:d=0.25:alpha=1[o2];"
                    f"[0:v][o1]overlay=0:0:shortest=1[m1];"
                    f"[m1][o2]overlay=0:0:shortest=1,format=yuv420p[vfinal]"
                )
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-v", "error",
                        "-i", str(out_clean),
                        "-loop", "1", "-t", f"{total_dur:.2f}", "-i", str(p1),
                        "-loop", "1", "-t", f"{total_dur:.2f}", "-i", str(p2),
                        "-filter_complex", fc_ov,
                        "-map", "[vfinal]",
                        "-an",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(out_text),
                    ],
                    check=True,
                )
            mb_t = out_text.stat().st_size / (1024 * 1024)
            print(f"[MW_259 Video] Built text-overlaid short -> {out_text.name} ({total_dur:.2f}s, {mb_t:.2f} MB)")

    # 1. 4:3 Edited Fidget-Flip Videos (clean + text-overlaid)
    clean_4x3 = photos_dir / "07b_Edited_FidgetFlip_Clean_4x3.mp4"
    text_4x3 = photos_dir / "07_Edited_FidgetFlip_Short_WithText_4x3.mp4"
    _build_montage(
        raw_demo_4x3,
        clean_4x3,
        text_4x3,
        size=(1280, 960),
        beats=[
            ("ZERO TPU • PRINTED IN RIGID PLA", "ENDLESS FIDGET FUN — SQUISH & FLIP!", "CONTINUOUS ACCORDION PLEATS • ZERO SUPPORTS • ZERO BRIM", None),
            ("3 TUNED SIZES INCLUDED", "PRINT-IN-PLACE • READY TO SQUISH!", "PALM 48 • ULTRAFINE 58 • POCKET 38  •  @COSPLAYDAD3D", None),
        ],
    )
    shutil.copy2(text_4x3, mwr_dir / "10c_RealLife_FidgetFlip_Short_4x3.mp4")

    # 2. 4:5 Instagram Reel Fidget-Flip (with bold hook text)
    with tempfile.TemporaryDirectory() as td:
        clean_4x5 = Path(td) / "clean_4x5.mp4"
        ig_reel_flip = ig_dir / "06_IG_Reel_FlexiWave_FidgetFlip_4x5.mp4"
        _build_montage(
            raw_demo_4x5,
            clean_4x5,
            ig_reel_flip,
            size=(1080, 1350),
            beats=[
                ("PRINT-IN-PLACE FIDGET FUN", "SQUISH, ROLL & FLIP!", "PRINTED IN REGULAR RIGID PLA • ZERO TPU", "ZERO TPU • RIGID PLA"),
                ("3 SIZES FREE ON MAKERWORLD", 'COMMENT "FLEXIWAVE"', "PALM 48 • ULTRAFINE 58 • POCKET 38  •  @COSPLAYDAD3D", "ZERO SUPPORTS • FITS A1 MINI"),
            ],
        )

    # 3. Clean cropped Trio Hero Arc IG Reel (all 3 printed rings rotating cleanly)
    ig_reel_trio = ig_dir / "07_IG_Reel_FlexiWave_TrioArc_4x5.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{TRIO_ARC_WINDOW[0]:.2f}", "-to", f"{TRIO_ARC_WINDOW[1]:.2f}",
            "-i", str(trio_arc_4x5),
            "-vf", "crop=iw*0.86:ih*0.86:iw*0.09:ih*0.08,scale=1080:1350:flags=lanczos,fps=30,eq=contrast=1.06:saturation=1.08:brightness=0.03,format=yuv420p",
            "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(ig_reel_trio),
        ],
        check=True,
    )
    print(f"[MW_259 IG Reel] Built clean trio arc -> {ig_reel_trio.name} ({ig_reel_trio.stat().st_size/(1024*1024):.2f} MB)")

    # 4. Looping Fidget-Flip Action GIF (10_RealLife_FidgetFlip_Demo_4x3.gif) — 100% gap-hidden!
    out_gif_flip = mwr_dir / "10_RealLife_FidgetFlip_Demo_4x3.gif"
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "pal_flip.png"
        vf_flip = "fps=14,scale=576:432:flags=lanczos,eq=contrast=1.06:saturation=1.08:brightness=0.02"
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{DEMO_GIF_WINDOW[0]:.2f}", "-to", f"{DEMO_GIF_WINDOW[1]:.2f}",
                "-i", str(raw_demo_4x3),
                "-vf", f"{vf_flip},palettegen=max_colors=160:stats_mode=diff",
                str(pal),
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{DEMO_GIF_WINDOW[0]:.2f}", "-to", f"{DEMO_GIF_WINDOW[1]:.2f}",
                "-i", str(raw_demo_4x3),
                "-i", str(pal),
                "-lavfi", f"{vf_flip}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
                str(out_gif_flip),
            ],
            check=True,
        )
    mb_g1 = out_gif_flip.stat().st_size / (1024 * 1024)
    print(f"[MW_259 GIF] Built {out_gif_flip.name} ({mb_g1:.2f} MB)")
    assert mb_g1 < 12.0, f"Flip GIF too large ({mb_g1:.2f} MB)"

    # 5. Looping All-3-Rings Trio Hero Arc GIF (10b_RealLife_Trio_HeroArc_4x3.gif) — removes left bracket & cord!
    out_gif_trio = mwr_dir / "10b_RealLife_Trio_HeroArc_4x3.gif"
    with tempfile.TemporaryDirectory() as td:
        pal2 = Path(td) / "pal_trio.png"
        vf_trio = "crop=iw*0.84:ih*0.84:iw*0.10:ih*0.09,fps=12,scale=576:432:flags=lanczos,eq=contrast=1.06:saturation=1.08:brightness=0.03"
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{TRIO_ARC_WINDOW[0]:.2f}", "-to", f"{TRIO_ARC_WINDOW[1]:.2f}",
                "-i", str(trio_arc_4x3),
                "-vf", f"{vf_trio},palettegen=max_colors=160:stats_mode=diff",
                str(pal2),
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{TRIO_ARC_WINDOW[0]:.2f}", "-to", f"{TRIO_ARC_WINDOW[1]:.2f}",
                "-i", str(trio_arc_4x3),
                "-i", str(pal2),
                "-lavfi", f"{vf_trio}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
                str(out_gif_trio),
            ],
            check=True,
        )
    mb_g2 = out_gif_trio.stat().st_size / (1024 * 1024)
    print(f"[MW_259 GIF] Built {out_gif_trio.name} ({mb_g2:.2f} MB)")
    assert mb_g2 < 12.0, f"Trio Arc GIF too large ({mb_g2:.2f} MB)"


def build_covers_and_ig(photos_dir: Path, mwr_dir: Path, ig_dir: Path, registry_path: Path) -> None:
    # ALL primary covers & IG hero slides now feature ALL 3 PRINTED RINGS!
    trio_0deg = photos_dir / "01_EmberStage_Trio_HERO_0deg_bright_editorial_4x3_2400x1800.jpg"
    trio_l28 = photos_dir / "02_EmberStage_Trio_Shot02_L28deg_bright_editorial_4x3_2400x1800.jpg"
    trio_l50 = photos_dir / "03_EmberStage_Trio_Shot03_L50deg_ring_top_sculpt_4x3_2400x1800.jpg"
    plate_src = photos_dir / "01_Bambu_PEI_Plate_Copper_Hero_3Q.jpg"
    over_src = photos_dir / "02_Bambu_PEI_Plate_Copper_Overhead.jpg"

    theme = cse.CATEGORY_THEMES["mini_utility"]  # Emerald Green #14CA76

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        c_l28 = td_p / "c_l28.jpg"
        c_0deg = td_p / "c_0deg.jpg"
        c_l50 = td_p / "c_l50.jpg"
        _crop_and_clean_4x3(trio_l28, c_l28, CROP_SHOT05)
        _crop_and_clean_4x3(trio_0deg, c_0deg, CROP_SHOT01)
        _crop_and_clean_4x3(trio_l50, c_l50, CROP_SHOT06)
        for cp in (c_l28, c_0deg, c_l50):
            with Image.open(cp) as tmp_im:
                _clean_cover_backdrop(tmp_im.convert("RGB")).save(cp, "JPEG", quality=95)

        # 1. Primary 4:3 Web Cover (2400x1800) — ALL 3 PRINTED RINGS (three_quarter layout)
        spec_web = cse.CoverSpec(
            model_id="MW_259",
            model_name="FlexiWave Squishy Accordion Torus Fidget (3-Ring Trio)",
            category="mini_utility",
            layout="three_quarter",
            src_path=str(c_l28),
            badge_text="ZERO TPU • PRINT IN PLA",
            title_text="FLEXIWAVE FIDGET TRIO",
            sub_text="ALL 3 SIZES INCLUDED  •  PRINT-IN-PLACE  •  NO SUPPORTS",
            bottom_pills=["PALM 48 • ULTRAFINE 58 • POCKET 38", "3-PLATE & TRIO .3MF", "FITS A1 MINI"],
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.38,
            pad_bot=0.16,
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
            hero_scale_pct=82,
            composition_note="Angled L28 three_quarter hero of all 3 printed FlexiWave rings (Palm 48 orange, UltraFine 58 matte black, Pocket 38 orange)",
        )
        cse.render_cover(spec_web, size=(2400, 1800)).save(mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg", quality=95)

        # 2. Alternate 4:3 Front Hero Web Cover — ALL 3 PRINTED RINGS (0deg symmetric)
        spec_web_b = cse.CoverSpec(
            model_id="MW_259_front",
            model_name="FlexiWave Squishy Accordion Torus Fidget (Trio Front)",
            category="mini_utility",
            layout="top_center",
            src_path=str(c_0deg),
            badge_text="ZERO TPU • PRINT IN PLA",
            title_text="FLEXIWAVE FIDGET TRIO",
            sub_text="ALL 3 SIZES INCLUDED  •  PRINT-IN-PLACE  •  NO SUPPORTS",
            bottom_pills=["PLA TOUGH+ / PLA BASIC", "ZERO SUPPORTS", "FITS A1 MINI"],
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.38,
            pad_bot=0.16,
            rim_direction="both",
            rim_strength=0.16,
            bg_tint_rgb=(8, 18, 13),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.14,
            scrim_opacity=0.86,
            scrim_frac=0.30,
            contrast=1.05,
            saturation=1.06,
            brightness=1.02,
            hero_scale_pct=80,
        )
        cse.render_cover(spec_web_b, size=(2400, 1800)).save(mwr_dir / "01b_Cover_Web_FrontHero_4x3_2400x1800.jpg", quality=95)

        # 3. Primary 3:4 App Cover (1800x2400) — ALL 3 PRINTED RINGS
        raw_l28 = Image.open(c_l28).convert("RGB")
        padded_app = cse.pad_studio_asymmetric(raw_l28, top_frac=0.44, bot_frac=0.30, bg_rgb=(8, 18, 13))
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
            badge_text="ZERO TPU • PRINT IN PLA",
            title_text="FLEXIWAVE FIDGET TRIO",
            sub_text="3 SIZES  •  PRINT-IN-PLACE  •  NO SUPPORTS",
            bottom_pills=["PALM 48 • 58 • POCKET 38", "FITS A1 MINI"],
            scrim_opacity=0.85,
            scrim_frac=0.28,
        )
        im_app.save(mwr_dir / "02_Cover_App_3x4_1800x2400.jpg", quality=95)

        # 4. Native 3:4 (1440x1920) Instagram Carousel Slides (5 slides!)
        im_app.resize((1440, 1920), Image.Resampling.LANCZOS).save(ig_dir / "01_IG_Hero_3x4.jpg", quality=95)

        # Slide 2: Overhead pleat symmetry on Bambu PEI plate
        with Image.open(over_src) as raw_o:
            im_o = ImageOps.exif_transpose(raw_o).convert("RGB")
        ow, oh = im_o.size
        c_o = im_o.crop((int(ow * 0.04), int(oh * 0.14), int(ow * 0.96), int(oh * 0.92)))
        pad2 = cse.pad_studio_asymmetric(c_o, top_frac=0.34, bot_frac=0.22, bg_rgb=(8, 18, 13))
        pad2 = cse.fit_crop(pad2, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        cse.draw_branded_cover_overlay(
            pad2,
            theme=theme,
            layout="top_center",
            badge_text="RIGID PLA FLEXES LIKE RUBBER",
            title_text="CONTINUOUS PLEAT SPRING",
            sub_text="NO TPU NEEDED  •  SNAPPY ELASTIC BOUNCE",
            bottom_pills=["48-PLEAT FLAGSHIP", "58-PLEAT ULTRA-SOFT"],
            scrim_opacity=0.85,
            scrim_frac=0.27,
        ).save(ig_dir / "02_IG_PleatGeometry_3x4.jpg", quality=95)

        # Slide 3: All 3 Printed Editions Side-by-Side (L50deg EmberStage trio!)
        raw_l50 = Image.open(c_l50).convert("RGB")
        pad3 = cse.pad_studio_asymmetric(raw_l50, top_frac=0.44, bot_frac=0.30, bg_rgb=(8, 18, 13))
        pad3 = cse.fit_crop(pad3, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        cse.draw_branded_cover_overlay(
            pad3,
            theme=theme,
            layout="top_center",
            badge_text="ALL 3 TUNED SIZES PRINTED",
            title_text="PICK YOUR SQUISH LEVEL",
            sub_text="PALM 48 (34.5g)  •  ULTRAFINE 58 (26.8g)  •  POCKET 38 (19.7g)",
            bottom_pills=["PLA TOUGH+ / PLA BASIC", "0.16mm • 2 WALLS"],
            scrim_opacity=0.85,
            scrim_frac=0.27,
        ).save(ig_dir / "03_IG_ThreeEditions_3x4.jpg", quality=95)

        # Slide 4: Bambu Textured PEI Build Plate Proof
        with Image.open(plate_src) as raw_p:
            im_p = ImageOps.exif_transpose(raw_p).convert("RGB")
        pw, ph = im_p.size
        c_p = im_p.crop((int(pw * 0.04), int(ph * 0.14), int(pw * 0.96), int(ph * 0.88)))
        pad4 = cse.pad_studio_asymmetric(c_p, top_frac=0.34, bot_frac=0.22, bg_rgb=(8, 18, 13))
        pad4 = cse.fit_crop(pad4, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        cse.draw_branded_cover_overlay(
            pad4,
            theme=theme,
            layout="top_center",
            badge_text="ZERO SUPPORTS • ZERO BRIM",
            title_text="PRINT FLAT & SQUISH",
            sub_text="3-PLATE SOLO .3MF + TRIO 1-PLATE .3MF INCLUDED",
            bottom_pills=["FITS A1 MINI", "SINGLE COLOR"],
            scrim_opacity=0.85,
            scrim_frac=0.27,
        ).save(ig_dir / "04_IG_BuildPlate_ZeroSupports_3x4.jpg", quality=95)

        # Slide 5: CTA End Card — ALL 3 PRINTED RINGS (0deg front hero)
        raw_h0 = Image.open(c_0deg).convert("RGB")
        pad5 = cse.pad_studio_asymmetric(raw_h0, top_frac=0.44, bot_frac=0.30, bg_rgb=(8, 18, 13))
        pad5 = cse.fit_crop(pad5, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        cse.draw_branded_cover_overlay(
            pad5,
            theme=theme,
            layout="top_center",
            badge_text="FREE ON MAKERWORLD",
            title_text='COMMENT "FLEXIWAVE"',
            sub_text="GET ALL 3 STLS + .3MF PROFILES  •  @COSPLAYDAD3D",
            bottom_pills=["LINK IN BIO", "SAVE FOR LATER"],
            scrim_opacity=0.86,
            scrim_frac=0.28,
        ).save(ig_dir / "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", quality=95)

        spec_web.src_path = str(trio_l28)
        if registry_path.exists():
            cse.record_cover_in_registry(registry_path, spec_web)

    print("[MW_259 Covers + IG 3:4] Built Trio 01_, 01b_, 02_, and 5 exact 1440x1920 3:4 IG slides.")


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
    # 06_Gallery_1_Feature_Callouts_4x3.jpg — ALL 3 REAL PRINTED RINGS!
    # ------------------------------------------------------------------
    hero_clean = mwr_dir / "03_RealLife_1_Trio_Hero_0deg_4x3.jpg"
    canvas6 = Image.new("RGB", (2400, 1800), (10, 16, 13))
    with Image.open(hero_clean) as raw:
        im_h = _clean_cover_backdrop(ImageOps.exif_transpose(raw).convert("RGB"))
    # Center 1240x930 4:3 Trio photo in middle between callout columns
    sub6 = im_h.resize((1240, 930), Image.Resampling.LANCZOS)
    ox, oy = 580, 405
    canvas6.paste(sub6, (ox, oy))
    ImageDraw.Draw(canvas6).rectangle([ox, oy, ox + sub6.width - 1, oy + sub6.height - 1], outline=(34, 68, 50), width=3)
    _draw_header(
        canvas6,
        "REAL PRINT FEATURE MAP  •  ALL 3 EDITIONS",
        "HOW RIGID PLA FLEXES LIKE RUBBER",
        "CONTINUOUS ACCORDION PLEATS  •  ZERO TPU NEEDED  •  PRINT-IN-PLACE WITH ZERO SUPPORTS",
    )

    line_layer = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    # Verified ring centers inside sub6 (ox=580, oy=405, w=1240, h=930):
    #   Palm 48 (orange left):        (864, 786)
    #   Pocket 38 (orange top-right): (1245, 612)
    #   UltraFine 58 (black right):   (1462, 1038)
    callouts = [
        ((56, 330, 540, 470), (855, 722), (610, 400), "PALM 48 — FLAGSHIP", "92.7 mm • ~34.5 g • 48 balanced pleats"),
        ((56, 760, 540, 900), (745, 815), (610, 830), "ROUNDED HAIRPIN BENDS", "No sharp corners • soft springy feel"),
        ((56, 1180, 540, 1320), (890, 995), (610, 1250), "FLAT ZERO-SUPPORT BASE", "Prints flat with no supports or brim"),
        ((1860, 330, 2344, 470), (1345, 585), (1790, 400), "POCKET 38 — SNAPPY EDC", "77.4 mm • ~19.7 g • 38 crisp pleats"),
        ((1860, 760, 2344, 900), (1565, 920), (1790, 830), "ULTRAFINE 58 — SOFTEST", "92.5 mm • ~26.8 g • 58 fine pleats"),
        ((1860, 1180, 2344, 1320), (1505, 1170), (1790, 1250), "SMOOTH 0.16mm LAYERS", "2 walls • 0% infill • prints in PLA"),
    ]
    for (x0, y0, x1, y1), (tx, ty), (ex, ey), ctitle, csub in callouts:
        box_w = (x1 - x0) - 48
        assert (f_pill_t.getbbox(ctitle)[2] - f_pill_t.getbbox(ctitle)[0]) <= box_w, f"Title overflow: {ctitle}"
        assert (f_pill_s.getbbox(csub)[2] - f_pill_s.getbbox(csub)[0]) <= box_w, f"Sub overflow: {csub}"
        anchor_x = x1 if x1 < 1200 else x0
        anchor_y = (y0 + y1) // 2
        ld.line([(anchor_x, anchor_y), (ex, ey), (tx, ty)], fill=(*theme.pill_bg, 235), width=5)
        ld.ellipse([tx - 12, ty - 12, tx + 12, ty + 12], fill=(*theme.pill_bg, 255), outline=(255, 255, 255, 255), width=3)
        pd.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=(13, 18, 22, 240), outline=(*theme.pill_bg, 255), width=4)
        pd.text((x0 + 24, y0 + 24), ctitle, font=f_pill_t, fill=(250, 252, 255, 255))
        pd.text((x0 + 24, y0 + 74), csub, font=f_pill_s, fill=(*theme.subtitle_rgb, 255))

    pd.rounded_rectangle([56, 1540, 2344, 1720], radius=24, fill=(13, 24, 18, 240), outline=(*theme.pill_bg, 200), width=3)
    f6_top = cse.load_din(34, 700, 84)
    f6_bot = cse.load_din(27, 500, 88)
    l6_top = "3 TUNED EDITIONS:   PALM 48 (93 mm, ~34.5 g)   •   ULTRAFINE 58 (93 mm, ~26.8 g)   •   POCKET 38 (77 mm, ~19.7 g)"
    l6_bot = "Saved Bambu Lab P2S 0.4 .3MF (Textured PEI): 0.16 mm layers (0.20 mm initial) • 2 wall loops • 0% infill • No supports • No brim"
    assert (f6_top.getbbox(l6_top)[2] - f6_top.getbbox(l6_top)[0]) <= 2200, "06 footer top overflow"
    assert (f6_bot.getbbox(l6_bot)[2] - f6_bot.getbbox(l6_bot)[0]) <= 2200, "06 footer bot overflow"
    pd.text((100, 1574), l6_top, font=f6_top, fill=(250, 252, 255, 255))
    pd.text((100, 1638), l6_bot, font=f6_bot, fill=(*theme.subtitle_rgb, 255))
    out6 = Image.alpha_composite(canvas6.convert("RGBA"), line_layer)
    out6 = Image.alpha_composite(out6, pill_layer).convert("RGB")
    out6.save(mwr_dir / "06_Gallery_1_Feature_Callouts_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 07_Gallery_2_3Editions_And_Filament_Guide_4x3.jpg
    # ------------------------------------------------------------------
    canvas7 = Image.new("RGB", (2400, 1800), (10, 16, 13))
    _draw_header(
        canvas7,
        "PICK YOUR SIZE & FILAMENT",
        "3 SQUISHY EDITIONS — FROM DESK PALM TO POCKET EDC",
        "ALL 3 PRINT IN ONE PIECE WITH ZERO SUPPORTS — FITS A1 MINI INDIVIDUALLY OR ALL 3 ON ONE P2S/X1C PLATE",
    )
    d7 = ImageDraw.Draw(canvas7)
    cards = [
        ("EDITION 1 — PALM 48", "FLAGSHIP ALL-ROUNDER", "92.7 × 92.7 × 22.4 mm  |  ~34.5 g PLA", [
            "•  48 balanced accordion pleats",
            "•  Snappy everyday desk squish",
            "•  Assigned to PLA Tough+ in 3MF",
            "•  Fits A1 Mini at 100% scale",
        ]),
        ("EDITION 2 — ULTRAFINE 58", "SOFTEST ULTRA-SQUISH", "92.5 × 92.6 × 22.0 mm  |  ~26.8 g PLA", [
            "•  58 ultra-fine ribbon pleats",
            "•  Lightest, softest squeeze feel",
            "•  Assigned to PLA Basic in 3-Plate",
            "•  Fits A1 Mini at 100% scale",
        ]),
        ("EDITION 3 — POCKET 38", "COMPACT SNAPPY EDC", "77.4 × 77.7 × 18.8 mm  |  ~19.7 g PLA", [
            "•  38 firmer, crisp spring pleats",
            "•  Pocket-sized palm ring for travel",
            "•  Quickest solo print (~19.7 g PLA)",
            "•  Fits A1 Mini at 100% scale",
        ]),
    ]
    cw, ch = 720, 680
    gap = 60
    sx = (2400 - (3 * cw + 2 * gap)) // 2
    sy = 290
    for idx, (ct, cbadge, cdim, bullets) in enumerate(cards):
        cx = sx + idx * (cw + gap)
        d7.rounded_rectangle([cx, sy, cx + cw, sy + ch], radius=24, fill=(14, 24, 19), outline=theme.pill_bg, width=4)
        d7.rounded_rectangle([cx + 28, sy + 28, cx + 430, sy + 78], radius=24, fill=theme.pill_bg)
        d7.text((cx + 48, sy + 36), cbadge, font=cse.load_din(28, 700, 86), fill=theme.pill_fg)
        d7.text((cx + 28, sy + 104), ct, font=cse.load_din(48, 700, 84), fill=(250, 252, 255))
        d7.text((cx + 28, sy + 168), cdim, font=cse.load_din(28, 600, 88), fill=theme.subtitle_rgb)
        d7.line([(cx + 28, sy + 220), (cx + cw - 28, sy + 220)], fill=(40, 72, 56), width=2)
        for bi, bt in enumerate(bullets):
            d7.text((cx + 28, sy + 255 + bi * 92), bt, font=cse.load_din(30, 500, 88), fill=(238, 246, 242))

    d7.rounded_rectangle([60, 1030, 2340, 1730], radius=24, fill=(14, 24, 19), outline=theme.pill_bg, width=3)
    d7.text((110, 1072), "RECOMMENDED FILAMENTS (ZERO TPU REQUIRED!)", font=cse.load_din(44, 700, 84), fill=theme.pill_bg)
    fils = [
        ("#1  Bambu PLA Tough+ (Recommended):", "Great balance of clean pleat gaps and snappy everyday flex."),
        ("#2  PETG / PETG HF (Dry First):", "Smooth flex — dry thoroughly first to help keep thin gaps string-free."),
        ("#3  Standard PLA Basic:", "Snappier, firmer squeeze — easy to print on standard PLA profiles."),
        ("#4  Silk PLA (Use UltraFine 58):", "Metallic sheen — best paired with UltraFine 58 for gentle squeezing."),
        ("Optional TPU 95A:", "Turns it into a softer rubbery stress ring if you want less spring snap."),
    ]
    for fi, (fname, fdesc) in enumerate(fils):
        fy = 1152 + fi * 108
        d7.text((110, fy), fname, font=cse.load_din(32, 700, 86), fill=(250, 252, 255))
        d7.text((640, fy + 2), fdesc, font=cse.load_din(30, 500, 88), fill=(224, 240, 232))
    canvas7.save(mwr_dir / "07_Gallery_2_3Editions_And_Filament_Guide_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 08_Gallery_3_All3Editions_CAD_Render_4x3.jpg (Explicitly Labeled CAD!)
    # ------------------------------------------------------------------
    quad_src = pkg_dir / "02_Paint_And_Finish_Concepts" / "MW_259_QA_Quad_Sheet.png"
    canvas8 = Image.new("RGB", (2400, 1800), (14, 18, 23))
    _draw_header(
        canvas8,
        "CAD RENDER  •  ALL 3 EDITIONS",
        "ISOMETRIC, TOP-DOWN & INTERNAL CROSS-SECTION VIEWS",
        "LABELED CAD VIEW — PALM 48 (92.7 mm)  •  ULTRAFINE 58 (92.5 mm)  •  POCKET 38 (77.4 mm)",
    )
    with Image.open(quad_src) as raw:
        qim = ImageOps.exif_transpose(raw).convert("RGB")
        qw, qh = qim.size
        qim_clean = qim.crop((0, int(qh * 0.068), qw, int(qh * 0.905)))
    qfit = ImageOps.contain(qim_clean, (2260, 1480), Image.Resampling.LANCZOS)
    qx, qy = (2400 - qfit.width) // 2, 250 + (1500 - qfit.height) // 2
    canvas8.paste(qfit, (qx, qy))
    ImageDraw.Draw(canvas8).rectangle([qx, qy, qx + qfit.width - 1, qy + qfit.height - 1], outline=theme.pill_bg, width=4)
    canvas8.save(mwr_dir / "08_Gallery_3_All3Editions_CAD_Render_4x3.jpg", quality=95, optimize=True)

    # ------------------------------------------------------------------
    # 09_Gallery_4_Plates_Bambu_Layout_CAD_4x3.jpg (Explicitly Labeled CAD 3MF!)
    # ------------------------------------------------------------------
    pa_trio = pkg_dir / "06_Bambu_3MF_Profile" / "MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget_Trio_1Plate_PlateAudit_3D.jpg"
    pa_3pl = pkg_dir / "06_Bambu_3MF_Profile" / "MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget_3Plate_Individual_PlateAudit_3D.jpg"
    canvas9 = Image.new("RGB", (2400, 1800), (14, 18, 23))
    _draw_header(
        canvas9,
        "CAD 3MF PLATE LAYOUT  •  2 PROFILES",
        "3-PLATE SOLO PROFILE (A1 MINI) + TRIO 1-PLATE PACK",
        "LABELED CAD PREVIEW — ZERO SUPPORTS • ZERO BRIM • 0.16 mm LAYERS • 2 WALL LOOPS • 0% INFILL",
    )
    with Image.open(pa_trio) as rt:
        it = ImageOps.exif_transpose(rt).convert("RGB")
        tw0, th0 = it.size
        t_band = it.crop((0, int(th0 * 0.07), tw0, th0))
    with Image.open(pa_3pl) as r3:
        i3 = ImageOps.exif_transpose(r3).convert("RGB")
        w3, h3 = i3.size
        p1_band = i3.crop((0, int(h3 * 0.03), w3, int(h3 * 0.36)))
    t_fit = ImageOps.contain(t_band, (2240, 620), Image.Resampling.LANCZOS)
    p1_fit = ImageOps.contain(p1_band, (2240, 600), Image.Resampling.LANCZOS)
    canvas9.paste(t_fit, ((2400 - t_fit.width) // 2, 260))
    canvas9.paste(p1_fit, ((2400 - p1_fit.width) // 2, 920))
    d9 = ImageDraw.Draw(canvas9)
    d9.rounded_rectangle([80, 1560, 2320, 1740], radius=22, fill=(13, 24, 18), outline=theme.pill_bg, width=3)
    f9_top = cse.load_din(33, 700, 84)
    f9_bot = cse.load_din(26, 500, 88)
    l9_top = "PROFILE 1: 3-Plate Solo (A1 Mini • 34.5 g / 26.8 g / 19.7 g)   |   PROFILE 2: Trio 1-Plate (80.0 g • P2S / P1S / X1C / A1)"
    l9_bot = "Saved Bambu Lab P2S 0.4 .3MF (Textured PEI): 0.16 mm layers (0.20 mm initial) • 2 wall loops • 0% infill • PLA Tough+ & PLA Basic"
    assert (f9_top.getbbox(l9_top)[2] - f9_top.getbbox(l9_top)[0]) <= 2160, "09 footer top overflow"
    assert (f9_bot.getbbox(l9_bot)[2] - f9_bot.getbbox(l9_bot)[0]) <= 2160, "09 footer bot overflow"
    d9.text((120, 1592), l9_top, font=f9_top, fill=(250, 252, 255))
    d9.text((120, 1656), l9_bot, font=f9_bot, fill=theme.subtitle_rgb)
    canvas9.save(mwr_dir / "09_Gallery_4_Plates_Bambu_Layout_CAD_4x3.jpg", quality=95, optimize=True)
    print("[MW_259 Gallery] Built Trio 06_ Callouts, 07_ Editions/Filament, 08_ CAD Render, 09_ 3MF Layouts.")


def build_pdf_guide(guide_dir: Path, mwr_dir: Path) -> Path:
    guide_dir.mkdir(parents=True, exist_ok=True)
    pdf_out = guide_dir / "11_DOC_Quick_Print_And_Filament_Guide.pdf"
    mwr_pdf = mwr_dir / "11_DOC_Quick_Print_And_Filament_Guide.pdf"

    hero_clean = mwr_dir / "03_RealLife_1_Trio_Hero_0deg_4x3.jpg"
    plate_clean = mwr_dir / "05_RealLife_5_BuildPlate_Palm48_BambuPEI_4x3.jpg"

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

    txts: list[str] = []

    def P(t: str, st):
        txts.append(t)
        return Paragraph(t, st)

    story = [
        P("How to Print: FlexiWave Squishy Accordion Torus Fidget", st_title),
        P("@CosplayDad3D Quick Print &amp; Filament Guide  •  All 3 Editions (Zero TPU Needed!)", st_sub),
        P(
            "FlexiWave turns regular rigid PLA into a squishable, springy fidget ring using a continuous pleated accordion shape. "
            "Every size prints flat in one single piece with no supports and no brim — let the build plate cool, lift it off, and start squishing!",
            st_body,
        ),
        Spacer(1, 4),
        RLImage(str(hero_clean), width=5.0 * inch, height=3.75 * inch),
        Spacer(1, 4),
        P("1. Included Editions (All 3 Pictured Above — Fit A1 Mini Individually!)", st_h),
    ]

    t1 = Table(
        [
            ["Edition", "Size (mm)", "Sliced PLA", "Best Feel & Filament"],
            ["Palm 48 (Flagship)", "92.7 x 92.7 x 22.4", "34.5 g", "Balanced snappy squish — PLA Tough+ or PETG"],
            ["UltraFine 58 (Softest)", "92.5 x 92.6 x 22.0", "26.8 g", "Lightest squeeze — PLA Basic, PLA Tough+, or Silk"],
            ["Pocket 38 (Compact)", "77.4 x 77.7 x 18.8", "19.7 g", "Snappy pocket EDC ring — PLA Tough+ or PETG"],
        ],
        colWidths=[1.5 * inch, 1.45 * inch, 0.85 * inch, 3.4 * inch],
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
    story.append(PageBreak())
    story.append(P("2. Print Settings (Already Set Up in Both .3MF Profiles!)", st_h))
    story.append(RLImage(str(plate_clean), width=4.4 * inch, height=3.3 * inch))
    story.append(Spacer(1, 4))
    for b in [
        "<b>Saved .3MF Settings:</b> Pre-configured for a Bambu Lab P2S 0.4 nozzle on a Textured PEI Plate: <b>0.16 mm layer height</b> (0.20 mm initial layer), <b>2 wall loops</b>, <b>0% infill</b>, <b>support-free (no supports)</b>, and <b>no brim</b>.",
        "<b>Two Ready Profiles &amp; Filaments:</b> Pick <i>3-Plate Individual</i> to print one size at a time (all 3 plates fit A1 Mini at 100% scale; Palm 48 and Pocket 38 use Bambu PLA Tough+ while UltraFine 58 is assigned to Bambu PLA Basic), or <i>Trio 1-Plate</i> to print all 3 editions together in Bambu PLA Tough+ (~80.0 g total) on a P2S, P1S, X1C, or A1.",
        "<b>Recommended Filaments:</b> Bambu PLA Tough+ is our #1 pick for clean pleat gaps and snappy flex. Dry PETG is #2 for smooth flex, standard Bambu PLA Basic gives a firmer squeeze, and Silk PLA works best on the UltraFine 58 edition.",
        "<b>Let It Cool First:</b> Wait 2–3 minutes for the build plate to cool before lifting to help the slim bottom pleats release cleanly.",
        "<b>Need a hand?</b> Visit <b>https://cosplaydad3d.web.app</b> (@CosplayDad3D Builder Support) anytime!",
    ]:
        story.append(P(f"• {b}", st_bul))

    joined = "\n".join(txts)
    check_no_jargon(joined, "MW_259 PDF Guide")
    assert_ip_safe(joined, "MW_259 PDF Guide")
    pdf_doc.build(story)
    shutil.copy2(pdf_out, mwr_pdf)
    print(f"[MW_259 Guide PDF] Built -> {mwr_pdf.name}")
    return mwr_pdf


def build_docs(pkg_dir: Path, mwr_dir: Path, ig_dir: Path) -> None:
    tags_str = ", ".join(TAGS_10)

    doc = docx.Document()
    h0 = doc.add_heading("MW_259 — MakerWorld Upload Answers (STAGE 2 TRIO COMPLETE)", level=0)
    h0.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_b = doc.add_paragraph()
    rb = p_b.add_run(
        "STAGE 2 TRIO COMPLETE: Real off-plate EmberStage photos showing ALL 3 printed editions on the .3mf plates "
        "(Palm 48 orange, UltraFine 58 matte black, Pocket 38 orange), Cover System v2.0 Trio covers (01_/01b_/02_), "
        "5 clean un-annotated real-life photos (03_–05_), labeled feature/edition/CAD story slides (06_–09_), "
        "edited gap-hidden fidget-flip action GIF (10_), Trio hero-arc GIF (10b_), edited short fidget-flip MP4 (10c_), "
        "2 verified .3MF profiles (3-Plate Individual + Trio 1-Plate), all 3 STLs, and 2-page PDF Guide (11_)!"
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
                "All 3 STL files in MakerWorld_Ready/: MW_259_01_Palm_48Pleat_PLATough_mm.stl, MW_259_02_UltraFine_58Pleat_Arachne_mm.stl, MW_259_03_Pocket_38Pleat_Snappy_mm.stl",
            ],
            [
                "Raw File Note",
                "3 zero-TPU squishy accordion torus fidget rings (Palm 48 Flagship, UltraFine 58 Soft, Pocket 38 Snappy) that print flat with zero supports and zero brim.",
            ],
            ["Laser & Cut model?", "No"],
        ],
    )

    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Slot", "Exact File in MakerWorld_Ready/", "Notes"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg (or alternate 01b_Cover_Web_FrontHero_4x3_2400x1800.jpg)", "Cover System v2.0 three_quarter Trio hero showing ALL 3 printed rings (2400x1800)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Cover System v2.0 vertical mobile cover showing ALL 3 printed rings (1800x2400)"],
            [
                "* Real life photos (1–5)",
                "03_RealLife_1_Trio_Hero_0deg_4x3.jpg, 04_RealLife_2_Trio_Angle_L28deg_4x3.jpg, 04b_RealLife_3_Trio_Angle_L50deg_4x3.jpg, 04c_RealLife_4_Trio_TopSculpt_0deg_4x3.jpg, 05_RealLife_5_BuildPlate_Palm48_BambuPEI_4x3.jpg",
                "ZERO text, ZERO lines — Slots 1–4 show ALL 3 printed editions on the .3mf plates across 3 camera angles (0deg, L28deg, L50deg) + Slot 5 shows Plate 1 (Palm 48) printing support-free on Bambu Textured PEI",
            ],
            [
                "Model Pictures (Swipe Carousel)",
                "03_, 10_RealLife_FidgetFlip_Demo_4x3.gif, 10b_RealLife_Trio_HeroArc_4x3.gif, 04_, plus 06_ through 09_ labeled feature, editions & CAD slides",
                "Put the hand fidget-flip action GIF (10_) and All-3-Rings arc GIF (10b_) right near the front! Bonus edited short video with text overlay: 10c_RealLife_FidgetFlip_Short_4x3.mp4",
            ],
            ["Documentation (PDF)", "11_DOC_Quick_Print_And_Filament_Guide.pdf", "2-page plain-English print & filament guide featuring all 3 printed rings"],
            ["Step 3 Print Profiles (.3mf)", f"{TMF_3PLATE} (Primary — A1 Mini friendly) + {TMF_TRIO} (Optional All-3 Pack)", "Both Bambu Lab P2S 0.4 nozzle on Textured PEI Plate: 0.16 mm layer height (0.20 mm initial layer), 2 wall loops, 0% infill, support-free, no brim"],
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
            ["AI-Generated (AIGC)", "AIGC = YES (Kevin's standing disclosure choice)"],
            ["Join Exclusive Model Program", "Exclusive = OFF / Unchecked (Kevin's standing choice — standard Public release under Standard Digital File License)"],
        ],
    )

    desc_sections = [
        (
            "Squishy Stress-Relief Ring Printed in Regular Rigid PLA — Zero TPU Needed!",
            "FlexiWave turns ordinary rigid filament like Bambu PLA Tough+ or PETG into a squishable, flippable desk fidget ring! "
            "Instead of soft rubbery TPU, its continuous circular accordion pleats let rigid PLA flex, roll, and invert in your palm and spring right back. "
            "Every edition prints flat in one solid piece with no supports and no brim — just let the plate cool, lift it off, and squish!",
        ),
        (
            "All 3 Tuned Editions Included (All Pictured Above!)",
            "Try all three or print your favorite solo right from your phone:\n"
            "- Palm 48 (Flagship All-Rounder): 92.7 x 92.7 x 22.4 mm (~34.5 g sliced PLA Tough+) — 48 balanced pleats for everyday desk squishing\n"
            "- UltraFine 58 (Softest Squish): 92.5 x 92.6 x 22.0 mm (~26.8 g sliced PLA Basic) — 58 ultra-fine pleats for a lighter, softer squeeze and effortless torus flipping (best option if trying Silk PLA)\n"
            "- Pocket 38 (Snappy EDC): 77.4 x 77.7 x 18.8 mm (~19.7 g sliced PLA Tough+) — compact 38-pleat pocket ring with a firmer snap",
        ),
        (
            "Print Settings (Already Set Up in Both .3MF Profiles!)",
            "- Printer & Plate: Saved for Bambu Lab P2S 0.4 nozzle on a Textured PEI Plate (all 3 individual plates fit A1 Mini 180 x 180 mm at 100% scale; the Trio 1-Plate pack prints all 3 together at ~80.0 g on P2S / P1S / X1C / A1)\n"
            "- Layer Height: 0.16 mm layer height (0.20 mm initial layer) for clean rounded edges in your hand\n"
            "- Walls & Infill: 2 wall loops, 0% infill (thin-wall compliant design)\n"
            "- Supports & Brim: Support-free (no supports), no brim\n"
            "- Profile Filaments: In the 3-Plate profile, UltraFine 58 is assigned to Bambu PLA Basic while Palm 48 and Pocket 38 use Bambu PLA Tough+. The Trio 1-Plate profile uses Bambu PLA Tough+ for all three.\n"
            "- Recommended Filament: Bambu PLA Tough+ (PLA) is our #1 pick for clean pleat gaps and snappy flex; dry PETG and standard Bambu PLA Basic work well too!",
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
    doc.add_paragraph("Illustrated 2-page PDF Quick Print & Filament Guide included in Documentation below!")
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy", level=2)
    p_bt = doc.add_paragraph()
    p_bt.add_run("Boost Title (47/60 chars): ").bold = True
    p_bt.add_run("Can't Stop Squishing It? Toss a Quick Boost! 🌀")
    p_bm = doc.add_paragraph()
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "If FlexiWave became your new favorite desk fidget, a Boost or photo of your filament color makes my day! "
        "Drop a comment telling me which size (Palm 48, UltraFine 58, or Pocket 38) feels best in your hand."
    )

    doc.add_heading("Section 5 — Step 3 (Add Print Profile ->) Answers", level=1)
    _add_styled_table(
        doc,
        ["Print Profile Field", "Copy-Paste Value"],
        [
            ["Primary .3MF File", TMF_3PLATE],
            [f"Primary Profile Name [{len(PROFILE_NAME_1)}/50]", PROFILE_NAME_1],
            ["Primary Profile Cover Photo", "03_RealLife_1_Trio_Hero_0deg_4x3.jpg (shows ALL 3 printed editions from Plates 1–3! Also add 05_RealLife_5_BuildPlate_Palm48_BambuPEI_4x3.jpg as extra plate photo)"],
            ["Secondary .3MF File (Optional)", TMF_TRIO],
            [f"Secondary Profile Name [{len(PROFILE_NAME_2)}/50]", PROFILE_NAME_2],
            ["Secondary Profile Cover Photo", "04_RealLife_2_Trio_Angle_L28deg_4x3.jpg (shows ALL 3 printed editions on the Trio 1-Plate profile!)"],
            [
                "Print Profile Description",
                "Verified Bambu Lab P2S 0.4 nozzle profile on a Textured PEI Plate. "
                "Actual sliced settings: 0.16 mm layer height (0.20 mm initial layer), 2 wall loops, 0% infill, support-free (no supports), no brim. "
                "In the 3-Plate Individual profile, UltraFine 58 (26.8 g) is assigned to Bambu PLA Basic while Palm 48 (34.5 g) and Pocket 38 (19.7 g) use Bambu PLA Tough+ — all 3 plates fit A1 Mini at 100% scale. "
                "The Trio 1-Plate profile puts all 3 editions side-by-side on a 256 x 256 mm plate using Bambu PLA Tough+ for all three (~80.0 g total). All 3 printed rings are photographed in the cover and real-life photos.",
            ],
        ],
    )

    full_txt = "\n".join(
        [p.text for p in doc.paragraphs]
        + [c.text for t in doc.tables for r in t.rows for c in r.cells]
    )
    check_no_jargon(full_txt, "MW_259 Upload DOCX")
    assert_ip_safe(full_txt, "MW_259 Upload DOCX")
    doc.save(mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # MODEL_LISTING.md synced 1:1
    md_lines = [
        f"# {MODEL_FOLDER}",
        "",
        "> **Status:** `STAGE 2 TRIO COMPLETE — ALL 3 PRINTED EDITIONS PHOTOGRAPHED, EDITED FIDGET-FLIP VIDEO & GIFS, TRIO COVERS, 2 .3MF PROFILES & 3 STLS READY`",
        "",
        f"- Primary Title ({len(TITLES[0])}/50): {TITLES[0]}",
        f"- Category: {CATEGORY_LIVE}",
        f"- Tags: {tags_str}",
        "- License: Standard Digital File License (`Bambu Handy Only = No`)",
        "- AIGC / Exclusive: `AIGC = YES` | `Exclusive = OFF` (Kevin's standing choices — standard Public release under Standard Digital File License)",
        f"- 3MF Profiles: `{TMF_3PLATE}` (3 plates, fits A1 Mini; Palm 48 & Pocket 38 assigned to Bambu PLA Tough+, UltraFine 58 assigned to Bambu PLA Basic) & `{TMF_TRIO}` (1 plate trio for P2S/P1S/X1C/A1, Bambu PLA Tough+ for all three, `79.96 g` sliced) — `Bambu Lab P2S 0.4 nozzle`, `Textured PEI Plate`, `0.16 mm` layer height (`0.20 mm` initial layer), `2 wall loops`, `0% infill`, support-free (no supports), no brim.",
        "- Real-Life Trio Proof: All 3 printed rings on both `.3mf` profiles (Palm 48 orange, UltraFine 58 matte black, Pocket 38 orange) are photographed together across 3 studio angles (`03_`, `04_`, `04b_`, `04c_`), in all covers (`01_`, `01b_`, `02_`), in the Trio hero-arc GIF (`10b_`), and in the edited gap-hidden fidget-flip action GIF (`10_`) and short video (`10c_`).",
        "",
        "## Included Editions (Sliced in Bambu Studio at 0.16 mm / 2 Wall Loops / 0% Infill)",
        "1. `MW_259_01_Palm_48Pleat_PLATough_mm.stl` — **Palm 48 Flagship** (`92.7 x 92.7 x 22.4 mm`, `311,040` tris, `34.46 g` / `~34.5 g` sliced PLA Tough+, fits A1 Mini at `100%` scale)",
        "2. `MW_259_02_UltraFine_58Pleat_Arachne_mm.stl` — **UltraFine 58 Soft** (`92.5 x 92.6 x 22.0 mm`, `375,840` tris, `26.82 g` / `~26.8 g` sliced PLA Basic, fits A1 Mini at `100%` scale)",
        "3. `MW_259_03_Pocket_38Pleat_Snappy_mm.stl` — **Pocket 38 Snappy** (`77.4 x 77.7 x 18.8 mm`, `246,240` tris, `19.74 g` / `~19.7 g` sliced PLA Tough+, fits A1 Mini at `100%` scale)",
    ]
    md_text = "\n".join(md_lines) + "\n"
    check_no_jargon(md_text, "MW_259 MODEL_LISTING.md")
    assert_ip_safe(md_text, "MW_259 MODEL_LISTING.md")
    (pkg_dir / "MODEL_LISTING.md").write_text(md_text, encoding="utf-8")

    # Instagram Instructions DOCX
    ig_doc = docx.Document()
    ig_doc.add_heading("MW_259 — Instagram Carousel & Reels Instructions (STAGE 2 TRIO COMPLETE)", level=0)
    _add_styled_table(
        ig_doc,
        ["Slide / Reel", "File Name", "Notes"],
        [
            ["Slide 1 (Hero)", "01_IG_Hero_3x4.jpg", "Off-plate studio hero showing ALL 3 printed FlexiWave rings (Palm 48, UltraFine 58, Pocket 38)"],
            ["Slide 2", "02_IG_PleatGeometry_3x4.jpg", "Overhead continuous pleat pattern — rigid PLA flexes like rubber"],
            ["Slide 3", "03_IG_ThreeEditions_3x4.jpg", "All 3 printed sizes side-by-side: Palm 48 (34.5g), UltraFine 58 (26.8g), Pocket 38 (19.7g)"],
            ["Slide 4", "04_IG_BuildPlate_ZeroSupports_3x4.jpg", "Real Bambu PEI build plate — zero supports, zero brim"],
            ["Slide 5 (CTA)", "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", "@CosplayDad3D Free on MakerWorld CTA (Comment FLEXIWAVE)"],
            ["Primary Reel", "06_IG_Reel_FlexiWave_FidgetFlip_4x5.mp4", "Edited ~9s fidget-flipping highlight reel with hook text overlay (clean, dynamic squish & flip action!)"],
            ["Bonus Reel", "07_IG_Reel_FlexiWave_TrioArc_4x5.mp4", "6-second clean boomerang arc showing all 3 printed rings on turntable"],
        ],
    )
    ig_doc.add_heading("Copy-Paste Organic Caption", level=1)
    ig_doc.add_paragraph("--- START COPY ---")
    ig_doc.add_paragraph(
        "Zero TPU needed — this fidget ring prints in regular rigid PLA and squishes & flips like rubber! 🌀🧡\n\n"
        "FlexiWave uses continuous rounded accordion pleats so rigid Bambu PLA Tough+ (or PETG) flexes, rolls, and inverts in your hand and springs right back. "
        "Prints flat in one piece at 0.16 mm layers (0.20 mm initial layer), 2 wall loops, and 0% infill with no supports and no brim!\n\n"
        "All 3 sizes included FREE on MakerWorld (fits A1 Mini & Bambu Lab P2S/P1S/X1C/A1):\n"
        "• Palm 48 (~34.5 g — flagship everyday squish)\n"
        "• UltraFine 58 (~26.8 g — lightest, softest feel & smooth flips)\n"
        "• Pocket 38 (~19.7 g — compact snappy EDC)\n\n"
        'Comment "FLEXIWAVE" and I\'ll DM you the free MakerWorld link (or tap link in bio @CosplayDad3D)!\n\n'
        "#3dprinting #3dprinted #fidgettoy #stressrelief #compliantmechanism #desktoy #printinplace #makerworld #diy #cosplaydad3d"
    )
    ig_doc.add_paragraph("--- END COPY ---")
    ig_txt = "\n".join(
        [p.text for p in ig_doc.paragraphs]
        + [c.text for t in ig_doc.tables for r in t.rows for c in r.cells]
    )
    check_no_jargon(ig_txt, "MW_259 IG DOCX")
    assert_ip_safe(ig_txt, "MW_259 IG DOCX")
    ig_doc.save(ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    print("[MW_259 Docs] Built Upload Answers, MODEL_LISTING.md, and IG Instructions.")


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-video", action="store_true", help="Skip re-encoding edited videos and GIFs")
    args = ap.parse_args()

    dr = find_drive_root()
    ws = find_workspace_root()
    pkg_dir = dr / "04_MakerWorld_Models" / MODEL_FOLDER
    bkp_dir = dr / "99_Raw_Originals_Backup" / "Studio_Captures" / "MW_259_Trio_20261223"
    stl_src = pkg_dir / "05_Final_STL_Under500k"
    tmf_dir = pkg_dir / "06_Bambu_3MF_Profile"
    photos_dir = pkg_dir / "07_Real_Print_Photos"
    guide_dir = pkg_dir / "08_Build_Guide"
    mwr_dir = pkg_dir / "MakerWorld_Ready"
    ig_dir = pkg_dir / "Instagram_Ready"
    fb_dir = pkg_dir / "Facebook_And_Community_Ready"
    registry_path = dr / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"

    mwr_dir.mkdir(parents=True, exist_ok=True)
    ig_dir.mkdir(parents=True, exist_ok=True)

    # 0. Remove superseded single-ring real-life photos, old spin GIF, and old IG spin reel
    for stale in (
        mwr_dir / "03_RealLife_1_EmberStage_Hero_0deg_4x3.jpg",
        mwr_dir / "04_RealLife_2_EmberStage_Angle_L50deg_4x3.jpg",
        mwr_dir / "04b_RealLife_3_EmberStage_Angle_R50deg_4x3.jpg",
        mwr_dir / "04c_RealLife_4_EmberStage_WarmBronze_4x3.jpg",
        mwr_dir / "05_RealLife_5_BuildPlate_BambuPEI_4x3.jpg",
        mwr_dir / "10_RealLife_360_Spin_4x3.gif",
        ig_dir / "06_IG_Reel_FlexiWave_360Spin.mp4",
    ):
        if stale.exists():
            stale.unlink()

    # 1. Stage BOTH verified .3mf profiles + all 3 STLs
    for t_nm in (TMF_3PLATE, TMF_TRIO):
        shutil.copy2(tmf_dir / t_nm, mwr_dir / t_nm)
    for sp in sorted(stl_src.glob("*.stl")):
        shutil.copy2(sp, mwr_dir / sp.name)

    # 2. Stage 5 clean un-annotated 2400x1800 real-life photos (03_–05_):
    #    Slots 1–4 ALL show ALL 3 PRINTED EDITIONS across 3 distinct camera angles (0deg, L28deg, L50deg)!
    #    Slot 5 shows Plate 1 (Palm 48) printing support-free on Bambu Textured PEI.
    _crop_and_clean_4x3(
        photos_dir / "01_EmberStage_Trio_HERO_0deg_bright_editorial_4x3_2400x1800.jpg",
        mwr_dir / "03_RealLife_1_Trio_Hero_0deg_4x3.jpg",
        CROP_SHOT01,
    )
    _crop_and_clean_4x3(
        photos_dir / "02_EmberStage_Trio_Shot02_L28deg_bright_editorial_4x3_2400x1800.jpg",
        mwr_dir / "04_RealLife_2_Trio_Angle_L28deg_4x3.jpg",
        CROP_SHOT05,
    )
    _crop_and_clean_4x3(
        photos_dir / "03_EmberStage_Trio_Shot03_L50deg_ring_top_sculpt_4x3_2400x1800.jpg",
        mwr_dir / "04b_RealLife_3_Trio_Angle_L50deg_4x3.jpg",
        CROP_SHOT06,
    )
    _crop_and_clean_4x3(
        photos_dir / "04_EmberStage_Trio_Shot04_0deg_ring_top_sculpt_4x3_2400x1800.jpg",
        mwr_dir / "04c_RealLife_4_Trio_TopSculpt_0deg_4x3.jpg",
        CROP_SHOT04,
    )
    _crop_and_clean_4x3(
        photos_dir / "01_Bambu_PEI_Plate_Copper_Hero_3Q.jpg",
        mwr_dir / "05_RealLife_5_BuildPlate_Palm48_BambuPEI_4x3.jpg",
        (0.0, 0.20, 1.0, 0.84),
    )

    # 3. Build Cover System v2.0 Trio covers + 5 native 3:4 IG slides
    build_covers_and_ig(photos_dir, mwr_dir, ig_dir, registry_path)

    # 4. Build Gallery Story Slides (06_ Trio Callouts, 07_ Editions/Filament, 08_ CAD, 09_ 3MF Layouts)
    build_gallery_slides(pkg_dir, photos_dir, mwr_dir)

    # 5. Build Edited Gap-Hidden Videos (4:3 + 4:5 IG Reel + Clean FB) & Looping GIFs (Flip + Trio Arc)
    if not args.skip_video:
        build_edited_videos_and_gifs(
            raw_demo_4x3=bkp_dir / "20261223_110409_NEW0018_video_demo_4x3_MW.mp4",
            raw_demo_4x5=bkp_dir / "20261223_110409_NEW0018_video_demo_4x5_IG.mp4",
            trio_arc_4x3=photos_dir / "06_EmberStage_Trio_HeroArc_4x3.mp4",
            trio_arc_4x5=ig_dir / "_EmberStage_4x5_Sources" / "06_EmberStage_Trio_HeroArc_4x5.mp4",
            photos_dir=photos_dir,
            mwr_dir=mwr_dir,
            ig_dir=ig_dir,
            fb_dir=fb_dir,
        )

    # 6. Build 2-page PDF Guide (11_) featuring Trio Hero Photo
    build_pdf_guide(guide_dir, mwr_dir)

    # 7. Build Upload Answers DOCX, MODEL_LISTING.md, & IG Instructions
    build_docs(pkg_dir, mwr_dir, ig_dir)

    # 8. Rebuild Facebook_And_Community_Ready/ brag guide & populate clean Trio photos + clean text-free flip video!
    fb_script = ws / "scripts" / "build_facebook_community_ready.py"
    subprocess.run([sys.executable, str(fb_script), MODEL_FOLDER, "--archetype", "utility_parametric"], check=True)
    shutil.copy2(mwr_dir / "03_RealLife_1_Trio_Hero_0deg_4x3.jpg", fb_dir / "01_FB_Hero_RealPrint.jpg")
    shutil.copy2(mwr_dir / "05_RealLife_5_BuildPlate_Palm48_BambuPEI_4x3.jpg", fb_dir / "02_FB_Bambu_PEI_BuildPlate.jpg")
    shutil.copy2(mwr_dir / "04_RealLife_2_Trio_Angle_L28deg_4x3.jpg", fb_dir / "03_FB_Context_Or_WIP_Detail.jpg")
    shutil.copy2(photos_dir / "07b_Edited_FidgetFlip_Clean_4x3.mp4", fb_dir / "04_FB_Clean_Video.mp4")

    fb_docx = fb_dir / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.exists():
        fdoc = docx.Document(fb_docx)
        repl_pairs = [
            ("Built a parametric problem-solver for the shop bench so I never have to fight rolling parts or one-off sizing again. ", ""),
            ("0.16 mm – 0.20 mm layers | 3 walls | 10%–15% Gyroid", "0.16 mm layers (0.20 mm initial layer) | 2 wall loops | 0% infill"),
            ("0.16 mm – 0.20 mm layer height, 3 walls, 10%–15% Gyroid", "0.16 mm layer height (0.20 mm initial layer), 2 wall loops, 0% infill"),
            ("0.16 mm - 0.20 mm layers | 3 walls | 10%-15% Gyroid", "0.16 mm layers (0.20 mm initial layer) | 2 wall loops | 0% infill"),
            ("0.12 mm layers | 3 wall loops | 15% gyroid infill", "0.16 mm layers (0.20 mm initial layer) | 2 wall loops | 0% infill"),
            ("0.12 mm layer height, 3 wall loops, 15% gyroid infill", "0.16 mm layer height (0.20 mm initial layer), 2 wall loops, 0% infill"),
            ("Organic Tree Supports on Bambu Textured PEI", "No Supports (Support-Free), No Brim on Bambu Textured PEI"),
            ("Organic Tree Supports", "No Supports (Support-Free), No Brim"),
            ("No Supports (Support-Free) on Bambu Textured PEI", "No Supports (Support-Free), No Brim on Bambu Textured PEI"),
            ("Full illustrated PDF Build Guide + Non-Affiliate BOM", "2-Page Illustrated PDF Quick Print & Filament Guide"),
            ("PLA / Silk PLA", "Bambu PLA Tough+ / Bambu PLA Basic (PLA)"),
            ("Bambu PLA Tough+ (PLA)", "Bambu PLA Tough+ / Bambu PLA Basic (PLA)"),
            ("(~37.5 g PLA)", "(~34.5 g sliced PLA Tough+)"),
            ("(~28.6 g PLA)", "(~26.8 g sliced PLA Basic)"),
            ("(~21.5 g PLA)", "(~19.7 g sliced PLA Tough+)"),
            ("MW_259_FlexiWave_Compliant_Accordion_Torus_Fidget", TITLES[0]),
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

    print(f"\n[MW_259 STAGE 2 TRIO COMPLETE] -> {pkg_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
