#!/usr/bin/env python3
"""
Builds Complete Stage-2 Three-Folder Distribution Packages
(`MakerWorld_Ready/`, `Instagram_Ready/`, and `Facebook_And_Community_Ready/`)
for Batch 3 of the `@CosplayDad3D` Shelf-Edge Companions:
  - MW_87_Sleepy_Shelf_Edge_Baby_Otter
  - MW_88_Prowling_Alert_Baby_Dragon
  - MW_92_Standing_Highland_Cow_And_Wooden_Fence (2-Part No-AMS Kit w/ A1 Mini 2-Plate .3MF!)

Features:
  - Reuses the exact Bahnschrift Bold Condensed typography & non-crossing callout engine
  - Preserves authentic unpainted matte warm-ivory PLA finishes in both studio covers (01_/02_)
    and FDM-layer-preserving walnut bookshelf covers (01b_/02b_)
  - Includes real Bambu PEI build-plate / shelf-edge overhang proof photos (MW_87, MW_88)
  - Fast, crisp Rule-D hero-indexed 1-revolution full 360-degree GIFs (<13.5MB) & MP4s
  - 100% IP-safe tags (zero D&D, zero Fourth Wing, zero GW/WotC trademarks),
    strict <=50-char titles, AIGC=Yes / Exclusive Program=OFF clawback guardrail.
"""
from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import docx
import numpy as np
from docx.shared import Pt, RGBColor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_bookshelf_batch2_makerworld_ready import (  # noqa: E402
    C_CYAN,
    C_EMERALD,
    C_GOLD,
    C_VELVET,
    MW_MODELS_DIR,
    build_callout_slide,
    build_ig_cta_slide,
    draw_header_and_pills,
    draw_label_pill,
    extract_3mf_plate_image,
    fit_crop,
    load_din,
    pad_dark_4side,
)


def soft_highlight_polish(im: Image.Image, roll_start: float = 228.0) -> Image.Image:
    """Gentle continuous highlight roll-off + micro-contrast for matte ivory/white PLA (zero halos!)."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    hi = np.clip((lum - roll_start) / max(1.0, 255.0 - roll_start), 0.0, 1.0)
    arr = arr - hi[..., None] * 6.5
    bg_w = np.clip((34.0 - lum) / 22.0, 0.0, 1.0)
    arr = arr * (1.0 - 0.24 * bg_w[..., None])
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.04)
    return out.filter(ImageFilter.UnsharpMask(radius=1.15, percent=34, threshold=3))


def suppress_left_bg_cord(im: Image.Image, x_max_frac: float = 0.36, y_range: tuple[float, float] = (0.42, 0.72), lum_thresh: float = 54.0) -> Image.Image:
    """Gently suppresses faint dark turntable power cable strictly in dark backdrop left of subject."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    wx = np.clip((x_max_frac - u) / 0.05, 0.0, 1.0)
    wy = np.clip((v - y_range[0]) / 0.04, 0.0, 1.0) * np.clip((y_range[1] - v) / 0.04, 0.0, 1.0)
    wl = np.clip((lum_thresh - lum) / 18.0, 0.0, 1.0)
    mask = wx * wy * wl
    target = np.array([7.0, 9.0, 13.0], dtype=np.float32)
    arr = arr * (1.0 - mask[..., None]) + target * mask[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def build_cad_fit_slide_4x3(cad_src: Path, series_upper: str, cfg: dict[str, Any]) -> Image.Image:
    """Frames the 2-panel Blender CAD Shelf-Fit & Foundry Shield QA render cleanly with zero clipped text."""
    raw = ImageOps.exif_transpose(Image.open(cad_src)).convert("RGB")
    rw, rh = raw.size
    # Strip the top ~18.0% internal QA banner + hairline border so zero internal filenames leak & zero borders show
    crop_body = raw.crop((0, int(rh * 0.180), rw, rh))
    cw, ch = crop_body.size
    left_cad = crop_body.crop((0, 0, cw // 2, ch))
    right_cad = crop_body.crop((cw // 2, 0, cw, ch))

    canvas = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d = ImageDraw.Draw(canvas)
    pw, ph = 1100, 1080
    y0 = 448

    # Cleanly scale-to-fill-width (ImageOps.contain upscales cleanly!) inside each framed panel
    for x0, panel, border_c in [
        (72, left_cad, C_CYAN),
        (1228, right_cad, C_EMERALD),
    ]:
        edge_rgb = tuple(int(v) for v in np.asarray(panel)[12, 12])
        card = Image.new("RGB", (pw, ph), edge_rgb)
        p_fit = ImageOps.contain(panel, (pw - 24, ph - 110), Image.Resampling.LANCZOS)
        card.paste(p_fit, ((pw - p_fit.width) // 2, 92 + (ph - 104 - p_fit.height) // 2))
        canvas.paste(card, (x0, y0))
        d.rectangle([x0, y0, x0 + pw, y0 + ph], outline=border_c, width=4)

    canvas = draw_header_and_pills(
        canvas,
        badge_text=f"{series_upper}  •  WATERTIGHT CAD & PLANAR BASE QA",
        title_text=cfg["cad_slide_title"],
        sub_text=cfg["cad_slide_sub"],
        bottom_pills=cfg["cad_slide_pills"],
        top_scrim_frac=0.24,
    )
    canvas = draw_label_pill(canvas, 72 + pw // 2, y0 + 44, cfg["cad_left_label"], border_rgb=C_CYAN, size=24)
    canvas = draw_label_pill(canvas, 1228 + pw // 2, y0 + 44, cfg["cad_right_label"], border_rgb=C_EMERALD, size=24)
    return canvas


def build_fast_full360_media(
    src_4x3: Path,
    src_4x5: Path,
    out_gif_4x3: Path,
    out_mp4_4x3: Path,
    out_mp4_4x5: Path,
    t_start: float,
    rev_dur: float = 9.9,
) -> None:
    """
    Fast Rule-D Hero-Indexed Full 360-Degree Loop Builder (~8s per model!):
      - Trims 1 exact clean revolution `[t_start, t_start + rev_dur]` opening dead-center on Hero!
      - Smooth 24fps H.264 MP4s (4:3 for MakerWorld/FB + 4:5 for Instagram Reel)
      - Crisp 12fps MakerWorld GIF (<13.5 MB)
    """
    print(f"    [VIDEO] Building clean 1-rev 360 loop (t_start={t_start:.1f}s, dur={rev_dur:.1f}s)...", flush=True)
    vf_43 = "scale=1280:960:flags=lanczos,eq=contrast=1.04:brightness=-0.01,fps=24"
    subprocess.run(
        ["ffmpeg", "-y", "-ss", f"{t_start:.2f}", "-t", f"{rev_dur:.2f}", "-i", str(src_4x3),
         "-vf", vf_43, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(out_mp4_4x3)],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )

    vf_45 = "scale=1080:1350:flags=lanczos,eq=contrast=1.04:brightness=-0.01,fps=24"
    subprocess.run(
        ["ffmpeg", "-y", "-ss", f"{t_start:.2f}", "-t", f"{rev_dur:.2f}", "-i", str(src_4x5),
         "-vf", vf_45, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(out_mp4_4x5)],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )

    # MakerWorld GIF strictly < 13.5 MB
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "pal.png"
        for gw, gh, gfps, gcols in ((600, 450, 11, 128), (540, 405, 10, 112), (480, 360, 9, 96)):
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(out_mp4_4x3),
                 "-vf", f"fps={gfps},scale={gw}:{gh}:flags=lanczos,palettegen=max_colors={gcols}:stats_mode=diff",
                 str(pal)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(out_mp4_4x3), "-i", str(pal),
                 "-lavfi", f"fps={gfps},scale={gw}:{gh}:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                 "-loop", "0", str(out_gif_4x3)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            if out_gif_4x3.stat().st_size <= 13.5 * 1024 * 1024:
                break
    assert out_gif_4x3.stat().st_size < 14.0 * 1024 * 1024, f"GIF > 14MB: {out_gif_4x3.stat().st_size}"
    print(f"    [VIDEO OK] GIF={out_gif_4x3.stat().st_size/1e6:.2f}MB | MW_MP4={out_mp4_4x3.stat().st_size/1e6:.2f}MB | IG_MP4={out_mp4_4x5.stat().st_size/1e6:.2f}MB", flush=True)


def build_angles_and_plate_slide_4x3(
    photo_a: Path,
    photo_b: Path,
    bmf_path: Path,
    series_upper: str,
    cfg: dict[str, Any],
) -> Image.Image:
    canvas = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d = ImageDraw.Draw(canvas)
    p_w, p_h = 720, 680
    y_top = 445
    xs = [72, 840, 1608]

    im_a = fit_crop(ImageOps.exif_transpose(Image.open(photo_a)).convert("RGB"), p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.02)
    im_b = fit_crop(ImageOps.exif_transpose(Image.open(photo_b)).convert("RGB"), p_w, p_h, focus_xy=(0.50, 0.50), zoom=1.02)
    canvas.paste(im_a, (xs[0], y_top))
    canvas.paste(im_b, (xs[1], y_top))
    d.rectangle([xs[0], y_top, xs[0] + p_w, y_top + p_h], outline=C_GOLD, width=4)
    d.rectangle([xs[1], y_top, xs[1] + p_w, y_top + p_h], outline=C_CYAN, width=4)

    plate_card = Image.new("RGB", (p_w, p_h), (20, 26, 36))
    pd = ImageDraw.Draw(plate_card)
    for gx in range(60, p_w, 60):
        pd.line([(gx, 0), (gx, p_h)], fill=(28, 36, 48), width=1)
    for gy in range(60, p_h, 60):
        pd.line([(0, gy), (p_w, gy)], fill=(28, 36, 48), width=1)

    p1 = extract_3mf_plate_image(bmf_path, "Metadata/plate_1.png")
    p2 = extract_3mf_plate_image(bmf_path, "Metadata/plate_2.png")
    if p1 is not None and p2 is not None:
        # 2-plate diorama split preview (MW_92 A1 Mini 2-Plate No-AMS!)
        t1 = p1.copy(); t1.thumbnail((p_w - 40, 266), Image.Resampling.LANCZOS)
        t2 = p2.copy(); t2.thumbnail((p_w - 40, 266), Image.Resampling.LANCZOS)
        plate_card.paste(t1, ((p_w - t1.width) // 2, 78))
        plate_card.paste(t2, ((p_w - t2.width) // 2, 392))
        fl = load_din(20, 700, 86)
        lbl_txt = "PLATE 1: HIGHLAND COW  •  PLATE 2: WOODEN FENCE"
        bb = fl.getbbox(lbl_txt)
        pd.text(((p_w - (bb[2] - bb[0])) // 2 - bb[0], 358 - bb[1]), lbl_txt, font=fl, fill=C_EMERALD)
    elif p1 is not None:
        pt = p1.copy()
        pt.thumbnail((p_w - 44, p_h - 104), Image.Resampling.LANCZOS)
        plate_card.paste(pt, ((p_w - pt.width) // 2, (p_h - pt.height) // 2 + 24))

    canvas.paste(plate_card, (xs[2], y_top))
    d.rectangle([xs[2], y_top, xs[2] + p_w, y_top + p_h], outline=C_EMERALD, width=4)

    d.rounded_rectangle([72, 1158, 2328, 1554], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d.text((108, 1184), cfg["plate_card_heading"], font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate(cfg["plate_card_bullets"]):
        d.text((108, 1252 + i * 70), ln, font=load_din(27, 600, 88), fill=(238, 244, 252))

    canvas = draw_header_and_pills(
        canvas,
        badge_text=f"{series_upper}  •  VERIFIED BAMBU STUDIO .3MF INCLUDED",
        title_text=cfg["plate_slide_title"],
        sub_text=cfg["plate_slide_sub"],
        bottom_pills=cfg["plate_slide_pills"],
        top_scrim_frac=0.24,
    )
    canvas = draw_label_pill(canvas, xs[0] + p_w // 2, y_top + 42, cfg["angle_a_label"], border_rgb=C_GOLD, size=22)
    canvas = draw_label_pill(canvas, xs[1] + p_w // 2, y_top + 42, cfg["angle_b_label"], border_rgb=C_CYAN, size=22)
    canvas = draw_label_pill(canvas, xs[2] + p_w // 2, y_top + 42, cfg["plate_panel_label"], border_rgb=C_EMERALD, size=22)
    return canvas


def build_ig_spec_slide_4x5(
    photo_b: Path,
    bmf_path: Path,
    series_upper: str,
    cfg: dict[str, Any],
) -> Image.Image:
    canvas = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d = ImageDraw.Draw(canvas)
    pw, ph = 652, 580
    y0 = 424
    im_b = fit_crop(ImageOps.exif_transpose(Image.open(photo_b)).convert("RGB"), pw, ph, focus_xy=(0.50, 0.50), zoom=1.02)
    canvas.paste(im_b, (48, y0))
    d.rectangle([48, y0, 48 + pw, y0 + ph], outline=C_CYAN, width=4)

    pcard = Image.new("RGB", (pw, ph), (20, 26, 36))
    pd = ImageDraw.Draw(pcard)
    for gx in range(56, pw, 56):
        pd.line([(gx, 0), (gx, ph)], fill=(28, 36, 48), width=1)
    for gy in range(56, ph, 56):
        pd.line([(0, gy), (pw, gy)], fill=(28, 36, 48), width=1)
    p1 = extract_3mf_plate_image(bmf_path, "Metadata/plate_1.png")
    p2 = extract_3mf_plate_image(bmf_path, "Metadata/plate_2.png")
    if p1 is not None and p2 is not None:
        t1 = p1.copy(); t1.thumbnail((pw - 60, 230), Image.Resampling.LANCZOS)
        t2 = p2.copy(); t2.thumbnail((pw - 60, 230), Image.Resampling.LANCZOS)
        pcard.paste(t1, ((pw - t1.width) // 2, 76))
        pcard.paste(t2, ((pw - t2.width) // 2, 330))
    elif p1 is not None:
        pt = p1.copy(); pt.thumbnail((pw - 60, ph - 120), Image.Resampling.LANCZOS)
        pcard.paste(pt, ((pw - pt.width) // 2, (ph - pt.height) // 2 + 12))
    canvas.paste(pcard, (740, y0))
    d.rectangle([740, y0, 740 + pw, y0 + ph], outline=C_EMERALD, width=4)

    d.rounded_rectangle([48, 1038, 1392, 1574], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d.text((84, 1068), "PRE-SLICED BAMBU .3MF & PRINT SPECS", font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate(cfg["ig_spec_bullets"]):
        d.text((84, 1142 + i * 84), ln, font=load_din(27, 600, 88), fill=(242, 248, 255))

    canvas = draw_header_and_pills(
        canvas,
        badge_text=f"{series_upper}  •  EASY BAMBU PRINT",
        title_text="READY-TO-PRINT .3MF",
        sub_text=cfg["plate_slide_sub"],
        bottom_pills=cfg["plate_slide_pills"][:3],
        top_scrim_frac=0.24,
    )
    canvas = draw_label_pill(canvas, 48 + pw // 2, y0 + 42, cfg["angle_b_label"], border_rgb=C_CYAN, size=21)
    canvas = draw_label_pill(canvas, 740 + pw // 2, y0 + 42, cfg["plate_panel_label"], border_rgb=C_EMERALD, size=21)
    return canvas


def write_makerworld_docx(out_path: Path, cfg: dict[str, Any], series_name: str, series_tag: str) -> None:
    titles: list[str] = cfg["mw_titles"]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"
    all_tags = f"{cfg['tags']}, {series_tag}, bookshelfbuddies, cosplaydad3d"
    for banned in ("warhammer", "citadel", "dnd", "dungeons and dragons", "battletech", "kill team", "fourthwing", "fourth wing"):
        assert banned not in all_tags.lower(), f"Banned IP tag '{banned}' found in {cfg['code']}!"
        assert banned not in cfg["desc_lead"].lower(), f"Banned IP term '{banned}' found in {cfg['code']}!"

    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading(f"{cfg['code']} — MakerWorld Copy-Paste Upload Guide ({series_name})", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 124, 65)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "STAGE 2 COMPLETE — READY TO PUBLISH! Everything you need is staged right inside this flat MakerWorld_Ready/ folder:"
    ).bold = True

    doc.add_heading("Section 1 — Top Upload & Raw Model File(s)", level=2)
    stl_list_txt = ", ".join(cfg["stl_names"])
    for k, v in [
        ("Model Type Radio:", " Original"),
        ("Drag Into Raw Model Files:", f" {stl_list_txt}  (right inside this folder! Do NOT upload *_v1.stl!)"),
        ("1-Line File Note:", f" {cfg['stl_note']}"),
        ("Does this model include a Laser & Cut model?:", " No"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 2 — Exact File-by-File Image Upload Map", level=2)
    map_rows = [
        (
            "* Web/App cover 4:3 (Pick EITHER — Dark Studio OR Bookshelf!)",
            "01_Cover_Web_4x3_2400x1800.jpg   [100% Real Matte-Ivory Studio Cover]\n"
            "OR  01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg   [FDM-Layer-Preserving Walnut Bookshelf Cover]",
        ),
        (
            "App cover 3:4 (Bambu Handy — match your 01 / 01b choice)",
            "02_Cover_App_3x4_1800x2400.jpg   [Dark Studio 3:4]\n"
            "OR  02b_Cover_App_Bookshelf_3x4_1800x2400.jpg   [FDM-Layer-Preserving Bookshelf 3:4]",
        ),
        (
            "* Real life photos (Select ALL 4 — 100% unedited camera photos, zero text/lines/bg swap!)",
            f"03_RealLife_1_Studio_Hero_4x3.jpg\n"
            f"04_RealLife_2_Alternate_Angle_4x3.jpg\n"
            f"{cfg['real3_out_name']}\n"
            f"05b_RealLife_4_Detail_Lighting_4x3.jpg",
        ),
        (
            "Model Pictures (Public Swipe Carousel — Select in this exact order!)",
            "06_Gallery_1_Bookshelf_Display_Idea_4x3.jpg   (or clean 06b_Gallery_1b_Bookshelf_Clean_4x3.jpg)\n"
            "10_Gallery_5_360_Turnaround.gif\n"
            "07_Gallery_2_Feature_Callouts_4x3.jpg\n"
            "08_Gallery_3_360_Detail_And_Bambu_Plate_4x3.jpg\n"
            "09_Gallery_4_CAD_4View_And_Fit_Verify_4x3.jpg\n"
            f"03_RealLife_1_Studio_Hero_4x3.jpg\n{cfg['real3_out_name']}",
        ),
    ]
    tbl = doc.add_table(rows=1, cols=2)
    tbl.style = "Table Grid"
    tbl.rows[0].cells[0].text = "MakerWorld Upload Slot"
    tbl.rows[0].cells[1].text = "Exact File(s) in MakerWorld_Ready/"
    for c in tbl.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for s, f in map_rows:
        rc = tbl.add_row().cells
        rc[0].text, rc[1].text = s, f

    doc.add_heading("Section 3 — Model Name, Category, Series Collection & IP-Safe Tags", level=2)
    pt = doc.add_paragraph()
    pt.add_run("* Model Name (Pick 1 — all verified <= 50 chars):").bold = True
    for i, t in enumerate(titles, 1):
        doc.add_paragraph(f"{t}   [{len(t)}/50 chars]{'  [RECOMMENDED]' if i == 1 else ''}", style="List Bullet")

    for k, v in [
        ("* Category:", f" {cfg['category']}"),
        ("MakerWorld Collection Tie-In:", f" Add to '{series_name} — Bookshelf Sitters & Nooks' Collection!"),
        ("Tags (100% IP-Safe):", f" {all_tags}"),
        ("* License (Standard Digital File License):", " No / No / No / No  (CRITICAL: 'Only Bambu Handy?' = NO!)"),
        ("* Visibility:", " Public"),
        (
            "IMPORTANT — AIGC / Exclusive Model Program Guardrail:",
            " Leave 'Join Exclusive Model Program' UNCHECKED / OFF (03_Tripo_Raw_90MB/ base sculpt present — standard Public uploads earn full normal download & Boost points with zero clawback risk!). Check 'AI-Generated (AIGC)' -> YES if prompted.",
        ),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 4 — Rich-Text Description (Copy Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_heading(cfg["desc_heading"], level=2)
    doc.add_paragraph(cfg["desc_lead"])
    doc.add_heading("Engineered Shelf Fit & Sculpt Highlights", level=3)
    for bk, bv in cfg["desc_bullets"]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("Filament & Finish Ideas (Looks Awesome Raw OR Painted!)", level=3)
    doc.add_paragraph(cfg["finish_paragraph"])

    doc.add_heading("Recommended Bambu Studio Print Settings", level=3)
    tbl_s = doc.add_table(rows=1, cols=2)
    tbl_s.style = "Table Grid"
    tbl_s.rows[0].cells[0].text = "Setting"
    tbl_s.rows[0].cells[1].text = "Recommendation"
    for c in tbl_s.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for sk, sv in cfg["print_spec_rows"]:
        rc = tbl_s.add_row().cells
        rc[0].text = sk
        rc[0].paragraphs[0].runs[0].bold = True
        rc[1].text = sv

    doc.add_heading(f"Collect the Full @CosplayDad3D {series_name} Series!", level=3)
    doc.add_paragraph(
        f"Part of our {series_name} lineup — dead-flat, wobble-free dragons, woodland critters, and cozy shelf dioramas! "
        "Post a Make showing your filament color or paint job — Kevin (@CosplayDad3D)"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy", level=3)
    assert len(cfg["boost_title"]) <= 60
    p1 = doc.add_paragraph(style="List Bullet")
    p1.add_run(f"Boost Title ({len(cfg['boost_title'])}/60 chars): ").bold = True
    p1.add_run(cfg["boost_title"])
    p2 = doc.add_paragraph(style="List Bullet")
    p2.add_run("Boost Message: ").bold = True
    p2.add_run(cfg["boost_msg"])

    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    assert len(cfg["profile_name"]) <= 50
    for k, v in [
        ("Primary .3MF File:", f" {cfg['primary_bmf']}  (right inside this folder!)"),
        ("Optional Extra .3MF:", f" {cfg.get('secondary_bmf', 'N/A')}"),
        ("Print Profile Name:", f" {cfg['profile_name']}  [{len(cfg['profile_name'])}/50 chars]"),
        ("Print Profile Cover Photo:", f" {cfg['real3_out_name']}"),
        ("Print Profile Description:", f" {cfg['profile_desc']}"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)


def write_instagram_docx(out_path: Path, cfg: dict[str, Any], series_name: str) -> None:
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading(f"{cfg['code']} — Instagram 4:5 Carousel & Ad Guide ({series_name})", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)
    for s in [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1A — Clean Matte Ivory Studio Hero; OR lead with 01b_IG_Hero_Bookshelf_4x5_1440x1800.jpg!)",
        "02_IG_Bookshelf_Lifestyle_Showcase_4x5_1440x1800.jpg  (Slide 2 — Warm walnut bookshelf display w/ authentic FDM layer texture)",
        "03_IG_360_Turnaround_Reel_4x5_1080x1350.mp4  (Slide 3 — Seamless full 360-degree turntable Reel!)",
        "04_IG_Studio_Detail_Angle_4x5_1440x1800.jpg  (Slide 4 — Real alternate angle / overhang proof)",
        "05_IG_Engineered_Fit_And_Print_4x5_1440x1800.jpg  (Slide 5 — Real Bambu Studio .3MF plate layout & specs)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA)",
    ]:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(cfg["ig_caption"].format(series_name=series_name))
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Story Sticker, Comment-to-DM & $5/Day Desktop Meta Ads Targeting", level=2)
    for k, v in [
        ("ManyChat / Comment Keyword:", f" Comment '{cfg['dm_keyword']}' (remind mobile users to tap 'Collect / Save' on MakerWorld!)"),
        ("Story Link Sticker:", f" '{cfg['story_label']}'"),
        ("Desktop Meta Ads Manager ($5/day — never iOS Boost!):", " Narrowed AND targeting: (3D Printing OR Bambu Lab) AND (Books, Reading, Cottagecore, Fantasy Fiction, or Home Decor)."),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(k).bold = True
        pb.add_run(v)

    doc.save(out_path)


MODELS_CONFIG: dict[str, dict[str, Any]] = {
    "MW_87": {
        "code": "MW_87",
        "folder": "MW_87_Sleepy_Shelf_Edge_Baby_Otter",
        "stl_names": ["Sleepy_Shelf_Edge_Baby_Otter_Clean_mm.stl"],
        "primary_bmf": "Sleepy_Shelf_Edge_Baby_Otter_Clean_mm.3mf",
        "stl_note": "190.5mm 1-piece watertight sleeping baby otter shelf sitter w/ massive 73.9 cm² planar-trued pad, 41.8mm draped tail & 30mm Foundry Shield.",
        "mw_titles": [
            "Sleepy Baby Otter - Bookshelf Edge Sitter",
            "Sleeping Shelf-Edge Otter - Cozy Desk Companion",
            "Cottagecore Baby Otter Shelf Sitter - 1-Piece",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "otter, baby otter, river otter, sea otter, bookshelf, bookshelf decor, shelf sitter, booktok, cottagecore, cozy decor, desk buddy, animal figurine, sculpture, gift, nature",
        "cover_title_4x3": "SLEEPY BABY OTTER",
        "cover_sub_4x3": "41.8MM DRAPED OTTER TAIL  •  73.9 CM² DEAD-FLAT BASE",
        "cover_title_3x4": "SHELF-EDGE BABY OTTER",
        "cover_sub_3x4": "41.8MM SWEEPING TAIL  •  0.00MM ROCK",
        "cover_pills": ["MASSIVE 73.9 CM² BASE", "1-PIECE BAMBU PRINT", "STL + 0.16MM .3MF"],
        "callout_title": "COZY CURLED SCULPT  •  41.8MM DRAPED TAIL",
        "callout_sub": "HUGE 73.9 CM² PLANAR BELLY PAD LOCKS ROCK-STEADY WHILE HIS TAIL SWEEPS DOWN YOUR SHELF LIP",
        "callout_pad_4side": (0.20, 0.12, 0.16),
        "bs_top_frac": 0.22,
        "cov_bot_frac": 0.19,
        "bs_bot_frac": 0.16,
        "cad_slide_title": "SHELF OVERHANG  •  30MM FOUNDRY SHIELD",
        "cad_slide_sub": "VERIFIED 0.00MM-ROCK PLANAR PAD (73.9 CM²) & 41.8MM DRAPED TAIL CLEARANCE",
        "cad_slide_pills": ["WATERTIGHT 312K MESH", "73.9 CM² FLAT BASE", "30MM FOUNDRY SHIELD"],
        "cad_left_label": "1. SIMULATED BOOKSHELF OVERHANG FIT",
        "cad_right_label": "2. OFFICIAL 30MM @COSPLAYDAD3D SHIELD",
        "callouts": [
            ("L", 0.35, (0.325, 0.395), "PEACEFUL SLEEPING FACE", "Sweet Closed Eyes & Cozy Whisker Pads", C_GOLD),
            ("L", 0.55, (0.320, 0.505), "TUCKED CHUBBY PAWS", "Zero Fragile Thin Bits — Easy Clean Print", C_EMERALD),
            ("L", 0.74, (0.440, 0.515), "73.9 CM² PLANAR PAD", "Huge 0.00mm-Rock Base + Foundry Shield", C_GOLD),
            ("R", 0.35, (0.550, 0.375), "DENSE SCULPTED FUR", "312K Mesh Pops in Raw Matte Ivory PLA!", C_EMERALD),
            ("R", 0.55, (0.650, 0.540), "41.8MM SWEEPING TAIL", "Thick Tapered Tail Drapes Over Shelf Lip!", C_GOLD),
            ("R", 0.74, (0.605, 0.675), "0.16MM BAMBU .3MF", "Build-Plate Tree Supports Pop Right Off", C_EMERALD),
        ],
        "bookshelf_title": "COZIEST LITTLE READING NAP ON ANY SHELF",
        "bookshelf_sub": "SHOWN STRAIGHT OFF THE PLATE IN WARM MATTE IVORY PLA ON A WALNUT BOOKSHELF",
        "hero_4x3": "01_EmberStage_HERO_0deg_sculpted_3_4_4x3_2400x1800.jpg",
        "detail_4x3": "03_EmberStage_Shot03_270deg_sculpted_3_4_4x3_2400x1800.jpg",
        "real3_src": "07_Sleepy_Shelf_Edge_Baby_Otter_BuildPlate_Print_Proof.jpg",
        "real3_out_name": "05_RealLife_3_Bambu_PEI_BuildPlate.jpg",
        "alt_4x3": "04_EmberStage_Shot04_175deg_sculpted_obsidian_4x3_2400x1800.jpg",
        "cad_sheet": "04_Sleepy_Shelf_Edge_Baby_Otter_ShelfFit_And_MakerMark_Verify.jpg",
        "t_start": 0.0,
        "rev_dur": 9.9,
        "angle_a_label": "REAL BAMBU PEI BUILD PLATE",
        "angle_b_label": "175° REAR FUR & CURLED PAWS",
        "plate_panel_label": "INCLUDED 0.16MM .3MF PLATE",
        "plate_slide_title": "OFF THE PEI PLATE  •  READY-TO-PRINT .3MF",
        "plate_slide_sub": "190.5 × 123.0 × 101.3MM  •  0.16MM HQ  •  SCALE 92% FOR A1 MINI",
        "plate_slide_pills": ["256MM BAMBU (92% A1 MINI)", "BUILD-PLATE TREE SUPPORTS", "STUNNING RAW MATTE PLA"],
        "plate_card_heading": "VERIFIED 0.16MM BAMBU STUDIO .3MF PRINT SETTINGS",
        "plate_card_bullets": [
            "• Generous Display Scale: 190.5 × 123.0 × 101.3 mm on 256×256 Bambu beds (scales cleanly to 92% for A1 Mini!)",
            "• Ultra-Stable 73.9 cm² Planar Pad: 0.00 mm wobble on shelves/desks + 41.8 mm sweeping draped otter tail!",
            "• Pre-Tuned .3MF: 0.16 mm High Quality, 3 walls, 10% Gyroid infill, Build-Plate-Only Organic Tree Supports",
            "• Official 30 mm @CosplayDad3D Foundry Shield cleanly recessed underneath on the hidden flat resting pad!",
        ],
        "ig_spec_bullets": [
            "• 190.5 × 123 × 101 mm (92% Scale Fits A1 Mini!)",
            "• Huge 73.9 cm² Planar-Trued Base (0.00 mm Rock!)",
            "• 41.8 mm Tapered Otter Tail Sweeps Over Your Shelf Lip",
            "• 0.16 mm HQ • 3 Walls • 10% Gyroid • Tree Supports",
            "• Looks Like Hand-Carved Ivory Straight Off the Plate!",
        ],
        "print_spec_rows": [
            ("Printer / Plate", "Bambu Lab P1S, P2S, X1C, A1 & H2S (256×256 Textured PEI; scale to 92% for A1 Mini!)"),
            ("Dimensions", "190.5 × 123.0 × 101.3 mm (1-piece watertight 312,016-tri mesh)"),
            ("Layer Height", "0.16 mm High Quality (pre-configured in included .3mf)"),
            ("Walls & Infill", "3 wall loops • 10% Gyroid infill"),
            ("Supports", "Organic Tree Supports — Auto, Touching Build Plate Only (0.20 mm Top Z)"),
            ("Filament Ideas", "Matte Ivory/Bone PLA (as photographed!), Marble, Wood, Silk Bronze, or Espresso Brown"),
        ],
        "desc_heading": "Curl This Sleepy Little Baby Otter Right Along Your Bookshelf or Desk Edge!",
        "desc_lead": (
            "Fast asleep with tucked chubby paws, peaceful closed eyes, and dense 360-degree sculpted otter fur, "
            "this 1-piece companion rests rock-solid on a massive 73.9 cm² planar-trued belly pad while its smooth "
            "41.8 mm tapered tail sweeps gracefully down over the front lip of your shelf!"
        ),
        "desc_bullets": [
            ("Massive 73.9 cm² Zero-Rock Resting Base: ", "Sits completely immovable on wood bookshelves, hardcover stacks, or desk edges — featuring our debossed 30 mm @CosplayDad3D Foundry Shield tucked cleanly underneath."),
            ("Zero Fragile Thin Bits (312k Watertight Mesh): ", "Chunky rounded paws, thick tapered overhanging tail, and crisp fur ridges print effortlessly on any 256×256 mm Bambu plate (or scale uniformly to 92% for the 180 mm A1 Mini!)."),
            ("Clean Build-Plate-Only Tree Supports: ", "Included 0.16 mm High Quality Bambu Studio .3mf places Organic Tree Supports strictly under the overhanging tail and chin so the entire furry back stays spotless!"),
        ],
        "finish_paragraph": (
            "As shown in our studio photos, this otter looks like a boutique carved-stone or warm ivory heirloom "
            "straight off the build plate in Matte Ivory/Bone PLA with ZERO painting required! You can also print it in "
            "Marble PLA, Wood PLA, or mist with dark walnut/antique bronze paint to highlight every fur lock."
        ),
        "boost_title": "Napping on Your Bookshelf? Toss This Otter a Boost!",
        "boost_msg": "If this sleepy little baby otter claimed a cozy spot on your bookcase or desk, a free Boost fuels our next Shelf-Edge Companions sculpt. Post a Make showing your filament color!",
        "profile_name": "0.16mm HQ Sleepy Baby Otter - Tree Supports",
        "profile_desc": "Pre-oriented 1-piece Sleepy Baby Otter on 256x256 Textured PEI (uniformly scale to 92% for A1 Mini). 0.16mm HQ layers, 3 walls, 10% Gyroid infill, Build-Plate-Only Organic Tree Supports under the 41.8mm draped tail.",
        "ig_title": "SLEEPY BABY OTTER",
        "ig_sub": "41.8MM DRAPED TAIL  •  ZERO PAINTING NEEDED",
        "cta_headline": "ADOPT A SHELF OTTER!",
        "dm_keyword": "OTTER",
        "story_label": "FREE BABY OTTER STL 🦦📚",
        "ig_caption": (
            "Zero paint, zero sanding — straight off the Bambu build plate in warm Matte Ivory PLA and this sleepy baby "
            "otter already looks like a boutique carved library statue! 🦦📚✨\n\n"
            "Engineered with a massive 73.9 cm² planar-trued belly pad (0.00 mm rock!) while his smooth 41.8 mm otter "
            "tail sweeps gracefully down over your bookshelf lip.\n\n"
            "🖨️ 1-piece print (0.16mm HQ Bambu .3MF included — fits all 256mm plates, or scale 92% for A1 Mini!)\n"
            "🔗 Part of our {series_name} collection — comment OTTER or tap link in bio @cosplaydad3d for the free MakerWorld download!\n\n"
            "Keep him creamy Matte Ivory or paint him river-otter brown? 👇\n\n"
            "#3dprinting #bambulab #makerworld #otter #babyotter #cottagecore #bookshelfdecor #booktok #deskbuddy #shelfsitter #3dprinted #cosplaydad3d"
        ),
    },
    "MW_88": {
        "code": "MW_88",
        "folder": "MW_88_Prowling_Alert_Baby_Dragon",
        "stl_names": ["Prowling_Alert_Baby_Dragon_Clean_mm.stl"],
        "primary_bmf": "Prowling_Alert_Baby_Dragon_Clean_mm.3mf",
        "stl_note": "158.7mm 1-piece crouching prowling baby dragon shelf guardian w/ coplanar claws & 31.4mm S-curve overhanging tail (fits A1 Mini!).",
        "mw_titles": [
            "Prowling Baby Book Dragon - Shelf Edge Guardian",
            "Stalking Baby Dragon - Bookshelf Sitter (A1 Mini)",
            "Alert Fantasy Baby Dragon - Overhanging Tail",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "book dragon, baby dragon, dragon, romantasy, fantasy decor, dark academia, bookshelf, bookshelf decor, shelf sitter, booktok, library decor, tabletop, rpg, dragon figurine, a1 mini",
        "cover_title_4x3": "PROWLING BOOK DRAGON",
        "cover_sub_4x3": "31.4MM S-CURVE DRAPED TAIL  •  FLARED BAT WINGS",
        "cover_title_3x4": "PROWLING BABY DRAGON",
        "cover_sub_3x4": "31.4MM OVERHANGING TAIL  •  A1 MINI OK",
        "cover_pills": ["FITS A1 MINI & ALL BAMBU", "COPLANAR ZERO-ROCK CLAWS", "1-PIECE 0.16MM .3MF"],
        "callout_title": "STALKING SILHOUETTE  •  31.4MM S-CURVE TAIL",
        "callout_sub": "ALL CLAWS LEVELED COPLANAR FOR A ROCK-SOLID PROWL WHILE HIS SPADE TAIL DRAPES OVER YOUR SHELF",
        "callout_pad_4side": (0.20, 0.12, 0.16),
        "bs_top_frac": 0.24,
        "cov_bot_frac": 0.18,
        "bs_bot_frac": 0.15,
        "clean_cord": True,
        "cad_slide_title": "SHELF OVERHANG  •  COPLANAR CLAWS QA",
        "cad_slide_sub": "ALL FOUR CLAWS LEVELED DEAD-FLAT (0.00MM ROCK) WITH 31.4MM S-CURVE TAIL CLEARANCE",
        "cad_slide_pills": ["WATERTIGHT 280K MESH", "COPLANAR 0.00MM ROCK", "FITS A1 MINI & ALL BEDS"],
        "cad_left_label": "1. SIMULATED BOOKSHELF OVERHANG FIT",
        "cad_right_label": "2. PLANAR-TRUED CLAW & BASE QA",
        "callouts": [
            ("L", 0.35, (0.430, 0.340), "FLARED RIBBED BAT WINGS", "Dramatic Scalloped Membranes & Claws", C_GOLD),
            ("L", 0.55, (0.422, 0.545), "ALERT PROWLING HEAD", "Swept Horns & Expressive Reptilian Brow", C_EMERALD),
            ("L", 0.74, (0.478, 0.618), "COPLANAR GRIPPING CLAWS", "Planar-Trued 0.00mm-Wobble Stance", C_GOLD),
            ("R", 0.35, (0.600, 0.432), "159 × 157 × 150MM SCALE", "Prints 1-Piece on A1 Mini & All Beds!", C_EMERALD),
            ("R", 0.55, (0.585, 0.510), "280K SCALED SPINE", "Crisp Ridges Look Epic Raw or Painted", C_GOLD),
            ("R", 0.74, (0.580, 0.778), "31.4MM S-CURVE TAIL", "Hangs Naturally Over Your Bookshelf Lip!", C_EMERALD),
        ],
        "bookshelf_title": "GUARDING YOUR FANTASY HARDCOVERS IN STYLE",
        "bookshelf_sub": "SHOWN STRAIGHT OFF THE PLATE IN MATTE WHITE PLA ON A DARK-ACADEMIA WALNUT SHELF",
        "hero_4x3": "01_EmberStage_HERO_0deg_catalog_white_4x3_2400x1800.jpg",
        "detail_4x3": "04_EmberStage_Shot04_270deg_sculpted_obsidian_4x3_2400x1800.jpg",
        "real3_src": "05_EmberStage_Shot05_80deg_catalog_white_4x3_2400x1800.jpg",
        "real3_out_name": "05_RealLife_3_Rear_Wings_And_Tail_4x3.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_forge_ember_4x3_2400x1800.jpg",
        "cad_sheet": "04_Prowling_Alert_Baby_Dragon_ShelfFit_And_MakerMark_Verify.jpg",
        "t_start": 7.2,
        "rev_dur": 9.9,
        "angle_a_label": "80° FLARED WINGS & TAIL OVERHANG",
        "angle_b_label": "270° FIERCE PROWLING FRONT",
        "plate_panel_label": "INCLUDED 0.16MM .3MF PLATE",
        "plate_slide_title": "360° DETAIL  •  READY-TO-PRINT .3MF",
        "plate_slide_sub": "158.7 × 157.0 × 150.3MM  •  FITS BAMBU A1 MINI, A1, P1S, P2S & X1C",
        "plate_slide_pills": ["FITS A1 MINI & ALL BAMBU", "0.16MM HIGH QUALITY .3MF", "STUNNING RAW OR PAINTED"],
        "plate_card_heading": "VERIFIED 0.16MM BAMBU STUDIO .3MF PRINT SETTINGS",
        "plate_card_bullets": [
            "• Fits EVERY Bambu Printer: 158.7 × 157.0 × 150.3 mm — prints in 1 solid piece on A1 Mini & 256 mm beds!",
            "• Verified Shelf-Edge Balance: Coplanar leveled claws sit dead-flat while the 31.4 mm S-tail hooks over the lip!",
            "• Pre-Tuned .3MF: 0.16 mm High Quality layers, 3 walls, 10% Gyroid infill, Build-Plate-Only Organic Tree Supports",
            "• Incredible in Raw Matte White/Obsidian/Silk PLA — or finish with flat black primer + metallic bronze/emerald!",
        ],
        "ig_spec_bullets": [
            "• 159 × 157 × 150 mm — Fits Bambu A1 Mini & All Beds!",
            "• Coplanar Leveled Claws Sit Steady on Any Shelf or Desk",
            "• 31.4 mm S-Curve Spade Tail Drapes Over Your Shelf Lip!",
            "• 0.16 mm HQ • 3 Walls • 10% Gyroid • Tree Supports",
            "• Unbelievable in Matte Obsidian, Marble, Silk, or Painted!",
        ],
        "print_spec_rows": [
            ("Printer / Plate", "Bambu Lab A1 Mini (180×180), A1, P1S, P2S, X1C & H2S (Textured PEI)"),
            ("Dimensions", "158.7 × 157.0 × 150.3 mm (1-piece watertight 279,698-tri mesh)"),
            ("Layer Height", "0.16 mm High Quality (pre-configured in included .3mf)"),
            ("Walls & Infill", "3 wall loops • 10% Gyroid infill"),
            ("Supports", "Organic Tree Supports — Auto, Touching Build Plate Only (0.20 mm Top Z)"),
            ("Filament Ideas", "Matte White/Ivory PLA (shown!), Obsidian Black, Dual-Color Silk, or Antique Bronze Paint"),
        ],
        "desc_heading": "Guard Your Fantasy Shelf With This Dynamic Prowling Baby Book Dragon!",
        "desc_lead": (
            "Caught mid-prowl with flared scalloped bat wings, swept horns, and a watchful gaze, this 1-piece baby dragon "
            "plants all four coplanar-trued claws dead-flat along your bookshelf edge while its sculpted 31.4 mm S-curve "
            "tail drapes dramatically down over the wooden lip!"
        ),
        "desc_bullets": [
            ("Fits ALL Bambu Printers Including A1 Mini (158.7 × 157.0 × 150.3 mm): ", "Prints upright in one solid piece with crisp 280k watertight scales, dorsal spine ridges, and ribbed wing membranes."),
            ("Real Shelf-Edge Tested Balance: ", "All four claw pads are precision-leveled coplanar for 0.00 mm rock on wood shelves, book stacks, or PC monitors while keeping the full 31.4 mm hanging S-curve tail."),
            ("0.16 mm High Quality Bambu .3MF Included: ", "Pre-sliced with 3 walls, 10% Gyroid infill, and Build-Plate-Only Organic Tree Supports so wing surfaces and facial scales come off the bed clean."),
        ],
        "finish_paragraph": (
            "Looks crisp like carved alabaster straight off the plate in Matte White/Ivory PLA (as shown in our studio "
            "photos!), or pops immediately in Matte Black, Silk Gold, Dual-Color Silk, or dry-brushed antique bronze."
        ),
        "boost_title": "Stalking Your Fantasy Shelf? Toss This Dragon a Boost!",
        "boost_msg": "If this prowling baby dragon earned guard duty over your fantasy library, a free Boost fuels our next Shelf-Edge Companions sculpt. Share a Make of your dragon's colors!",
        "profile_name": "0.16mm HQ Prowling Baby Dragon - A1 Mini OK",
        "profile_desc": "Pre-oriented 1-piece Prowling Baby Dragon (fits A1 Mini 180x180 & all 256x256 Bambu beds). 0.16mm HQ layers, 3 walls, 10% Gyroid infill, Organic Tree Supports (Build Plate Only) under wings and 31.4mm overhanging tail.",
        "ig_title": "PROWLING BOOK DRAGON",
        "ig_sub": "31.4MM S-CURVE TAIL  •  FITS A1 MINI",
        "cta_headline": "GUARD YOUR FANTASY SHELF!",
        "dm_keyword": "PROWL",
        "story_label": "FREE PROWLING DRAGON STL 🐉📚",
        "ig_caption": (
            "Caught this little guy mid-prowl guarding the fantasy bookshelf — and look how that 31.4 mm S-curve tail "
            "drapes cleanly right over the shelf lip! 🐉📚✨\n\n"
            "All four claws are leveled dead-flat so he perches rock-solid on wood shelves or stacked hardcovers, and "
            "at 159×157×150 mm he prints in 1 solid piece on EVERY Bambu printer — including the A1 Mini!\n\n"
            "🖨️ Free STL + 0.16 mm HQ Bambu Studio .3MF included.\n"
            "🔗 Part of our {series_name} collection — comment PROWL or tap link in bio @cosplaydad3d for the MakerWorld link!\n\n"
            "Matte Alabaster White, Obsidian Black, or Color-Shift Silk PLA for this guardian? 👇\n\n"
            "#3dprinting #bambulab #makerworld #bookdragon #babydragon #romantasy #bookshelfdecor #booktok #darkacademia #a1mini #3dprinted #cosplaydad3d"
        ),
    },
    "MW_92": {
        "code": "MW_92",
        "folder": "MW_92_Standing_Highland_Cow_And_Wooden_Fence",
        "stl_names": [
            "Part1_Standing_Highland_Cow_Clean_mm.stl",
            "Part2_Split_Rail_Wooden_Fence_Pasture_Base_Clean_mm.stl",
        ],
        "primary_bmf": "Standing_Highland_Cow_And_Wooden_Fence_2Plate_A1Mini.3mf",
        "secondary_bmf": "Standing_Highland_Cow_And_Wooden_Fence_Kit.3mf (1-Plate P2S 256mm option — also included!)",
        "stl_note": "2-Part No-AMS Scottish Highland pasture diorama: Part 1 Standing Cow (141mm, solo-standing hooves) + Part 2 Split-Rail Fence & Grass Base (175.5mm w/ 4 drop-in 0.45mm hoof pockets & 30mm Foundry Shield).",
        "mw_titles": [
            "Highland Cow & Split-Rail Fence - 2-Part Diorama",
            "Standing Highland Cow & Fence - No-AMS A1 Mini",
            "Scottish Highland Pasture Diorama - Shelf Decor",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "highland cow, scottish highland, wooden fence, farmhouse, cottagecore, diorama, bookshelf, bookshelf decor, desk decor, no ams, a1 mini, animal figurine, sculpture, cozy decor, gift",
        "cover_title_4x3": "HIGHLAND COW & FENCE",
        "cover_sub_4x3": "2-PART NO-AMS DIORAMA  •  DROP-IN HOOF POCKETS",
        "cover_title_3x4": "HIGHLAND COW DIORAMA",
        "cover_sub_3x4": "2-PART NO-AMS KIT  •  A1 MINI READY",
        "cover_pills": ["2-PART ZERO-AMS COLORS", "FITS A1 MINI (2 PLATES)", "DROP-IN 0-GLUE FIT"],
        "callout_title": "2-PART NO-AMS DIORAMA  •  ZERO-GLUE DROP-IN FIT",
        "callout_sub": "PRINT COW & SPLIT-RAIL FENCE SEPARATELY IN DIFFERENT FILAMENTS — COW ALSO STANDS SOLO!",
        "callout_pad_4side": (0.19, 0.08, 0.16),
        "bs_top_frac": 0.22,
        "cov_bot_frac": 0.14,
        "bs_bot_frac": 0.08,
        "clean_cord": True,
        "cad_slide_title": "2-PART DROP-IN FIT  •  30MM SHIELD",
        "cad_slide_sub": "4 CONTIGUOUS 0.45MM HOOF REGISTRATION POCKETS (ZERO CLASH) + 129.5 CM² FLAT BASE",
        "cad_slide_pills": ["568K COMBINED MESH", "0.45MM DROP-IN FIT", "30MM FOUNDRY SHIELD"],
        "cad_left_label": "1. 2-PART PASTURE REGISTRATION FIT",
        "cad_right_label": "2. OFFICIAL 30MM @COSPLAYDAD3D SHIELD",
        "callouts": [
            ("L", 0.35, (0.370, 0.400), "PART 1: HIGHLAND COW", "Shaggy Bangs & Horns Peek Over Rail!", C_GOLD),
            ("L", 0.55, (0.355, 0.555), "RUSTIC WOOD-GRAIN RAILS", "3-Post Split-Rail Fence w/ Weathered Bark", C_EMERALD),
            ("L", 0.74, (0.450, 0.720), "129.5 CM² FLAT BASE", "0.00mm-Rock Pasture + 30mm Foundry Shield", C_GOLD),
            ("R", 0.35, (0.580, 0.410), "STANDS SOLO OR MATED", "Coplanar Flat Hooves Work On Any Desk Too!", C_EMERALD),
            ("R", 0.55, (0.605, 0.680), "0.45MM SLIP HOOF PADS", "4 Subtle Grass Pockets Lock Cow — 0 Glue!", C_GOLD),
            ("R", 0.74, (0.710, 0.695), "2-PLATE A1 MINI .3MF", "Zero-AMS Multi-Color on Every Bambu Bed!", C_EMERALD),
        ],
        "bookshelf_title": "COZY SCOTTISH PASTURE RIGHT ON YOUR BOOKSHELF",
        "bookshelf_sub": "PRINT IN TWO FILAMENT COLORS WITH ZERO AMS — OR DISPLAY IN CLEAN MATTE IVORY PLA",
        "hero_4x3": "01_EmberStage_HERO_0deg_catalog_white_4x3_2400x1800.jpg",
        "detail_4x3": "04_EmberStage_Shot04_270deg_ice_rim_warm_key_4x3_2400x1800.jpg",
        "real3_src": "05_EmberStage_Shot05_175deg_sculpted_obsidian_4x3_2400x1800.jpg",
        "real3_out_name": "05_RealLife_3_Rear_Fur_And_Fence_4x3.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_sculpted_obsidian_4x3_2400x1800.jpg",
        "cad_sheet": "04_Standing_Highland_Cow_And_Wooden_Fence_ShelfFit_And_MakerMark_Verify.jpg",
        "t_start": 8.1,
        "rev_dur": 9.9,
        "angle_a_label": "270° PEEKING OVER THE RAIL",
        "angle_b_label": "175° REAR SHAGGY COAT & BASE",
        "plate_panel_label": "2-PLATE A1 MINI NO-AMS .3MF",
        "plate_slide_title": "2-PART NO-AMS KIT  •  A1 MINI READY!",
        "plate_slide_sub": "PLATE 1: COW (141MM)  •  PLATE 2: FENCE BASE (175.5MM)  •  0.45MM DROP-IN FIT",
        "plate_slide_pills": ["FITS A1 MINI & ALL BAMBU", "ZERO AMS MULTI-COLOR", "ZERO GLUE DROP-IN"],
        "plate_card_heading": "VERIFIED 2-PLATE BAMBU STUDIO .3MF (A1 MINI + P2S INCLUDED!)",
        "plate_card_bullets": [
            "• Zero-AMS Multi-Color: Plate 1 prints the Cow (Caramel/Ivory PLA); Plate 2 prints the Fence Base (Wood/Olive PLA)!",
            "• Fits EVERY Bambu Printer: Included 2-Plate A1 Mini .3mf (180×180) + 1-Plate P2S .3mf (256×256)!",
            "• 0.45 mm Slip-Fit Grass Registration Pockets: Cow drops straight behind the rail with zero glue (and stands solo!)",
            "• Official 30 mm @CosplayDad3D Foundry Shield recessed underneath the planar-trued 129.5 cm² pasture base!",
        ],
        "ig_spec_bullets": [
            "• 2-Part Zero-AMS Kit — Swap Spools Between Plates!",
            "• Plate 1: Highland Cow (141×82×104mm — Stands Solo Too!)",
            "• Plate 2: Split-Rail Fence & Grass Base (175.5×88×62mm)",
            "• Fits Bambu A1 Mini (2-Plate .3MF) & P2S/X1C (1-Plate .3MF)",
            "• 4 Subtle 0.45mm Grass Pockets Lock Cow In — Zero Glue!",
        ],
        "print_spec_rows": [
            ("Printer / Plate", "Bambu Lab A1 Mini (2-Plate .3MF!) & P1S / P2S / X1C / A1 / H2S (1-Plate .3MF also included!)"),
            ("Part 1 — Cow", "141.0 × 81.9 × 103.9 mm (279,282 tris, coplanar flat hooves — stands solo too!)"),
            ("Part 2 — Fence Base", "175.5 × 87.6 × 62.4 mm (289,446 tris, 129.5 cm² planar base + 4 drop-in hoof pads)"),
            ("Layer Height", "0.16 mm High Quality • 3 walls • 10% Gyroid infill"),
            ("Supports", "Organic Tree Supports — Auto, Touching Build Plate Only (0.20 mm Top Z)"),
            ("Filament Ideas", "No-AMS 2-Color: Caramel/Tan Cow + Wood/Brown Fence (or Clean Matte Ivory Sculpture!)"),
        ],
        "desc_heading": "Build a Cozy 2-Part Scottish Highland Pasture Diorama — Zero AMS Required for Multi-Color!",
        "desc_lead": (
            "Designed as a clever 2-piece shelf & desk diorama: print the shaggy horned Highland Cow in warm caramel, "
            "brown, or ivory PLA on Plate 1 and the weathered 3-post split-rail wooden fence & grassy mound in wood or "
            "earth-tone PLA on Plate 2 — then drop all four hooves right into the subtle grass-tuft registration pockets "
            "behind the rail with zero glue!"
        ),
        "desc_bullets": [
            ("2-Plate A1 Mini .3MF + 1-Plate P2S .3MF Both Included: ", "Fits every Bambu printer right out of the box! Split plates let single-extruder / no-AMS makers swap filament colors effortlessly."),
            ("Zero-Glue 0.45 mm Slip-Fit Registration Pockets: ", "Four contoured hoof pads nestled in the grass align the cow so his shaggy muzzle peeks right over the top wooden rail — and because his hooves are coplanar-trued, he ALSO stands solo anywhere on your desk!"),
            ("Crisp Shaggy Fur & Split-Rail Bark Texture: ", "Over 568k combined watertight triangles with our 30 mm @CosplayDad3D Foundry Shield recessed underneath the dead-flat 129.5 cm² pasture base."),
        ],
        "finish_paragraph": (
            "Looks crisp and gallery-ready straight off the plate in warm Matte Bone/Ivory PLA (as shown in our studio "
            "photos!), or take full advantage of the 2-part split to print a Cinnamon/Caramel Cow paired with a Wood-PLA "
            "Split-Rail Fence — zero AMS waste and zero paint brushes needed!"
        ),
        "boost_title": "Peeking Over Your Bookshelf Fence? Toss a Boost!",
        "boost_msg": "If this 2-part Highland Cow & Split-Rail Fence diorama earned a cozy spot on your shelf or desk, a free Boost fuels our next Shelf-Edge Companions release. Share a Make of your 2-color combo!",
        "profile_name": "0.16mm 2-Plate No-AMS Cow & Fence (A1 Mini OK)",
        "profile_desc": "Pre-oriented 2-Plate A1 Mini & All-Bambu profile for zero-AMS 2-color printing! Plate 1: Standing Highland Cow (141mm). Plate 2: Split-Rail Fence & Pasture Base (175.5mm). 0.16mm HQ, 3 walls, 10% Gyroid, Build-Plate Tree Supports.",
        "ig_title": "HIGHLAND COW & FENCE",
        "ig_sub": "2-PART NO-AMS DIORAMA  •  A1 MINI READY",
        "cta_headline": "PRINT THIS COZY DIORAMA!",
        "dm_keyword": "PASTURE",
        "story_label": "FREE HIGHLAND DIORAMA STL 🐄🪵",
        "ig_caption": (
            "A 2-part Highland Cow & Split-Rail Wooden Fence diorama engineered for ZERO-AMS multi-color printing! 🐄🪵📚\n\n"
            "Print the shaggy Highland Cow on Plate 1, swap spools to Wood/Brown PLA for the weathered split-rail fence "
            "on Plate 2, and drop his four hooves right into the subtle 0.45 mm grass registration pockets — zero glue "
            "needed (and his flat hooves let him stand solo on your desk too!).\n\n"
            "🖨️ Includes BOTH a 2-Plate A1 Mini .3MF (180×180) and a 1-Plate P2S .3MF (256×256)!\n"
            "🔗 Part of our {series_name} collection — comment PASTURE or tap link in bio @cosplaydad3d for the free MakerWorld download!\n\n"
            "Caramel Cow + Wood Fence, or clean all-ivory gallery sculpture? 👇\n\n"
            "#3dprinting #bambulab #makerworld #highlandcow #cottagecore #farmhousedecor #bookshelfdecor #diorama #noams #a1mini #3dprinted #cosplaydad3d"
        ),
    },
}


def update_model_listing_md(model_dir: Path, cfg: dict[str, Any], series_name: str) -> None:
    md_path = model_dir / "MODEL_LISTING.md"
    all_tags = f"{cfg['tags']}, shelfedgecompanions, bookshelfbuddies, cosplaydad3d"
    bullets_txt = "\n".join(f"  - **{k}**{v}" for k, v in cfg["desc_bullets"])
    stl_txt = ", ".join(f"`{s}`" for s in cfg["stl_names"])
    md_path.write_text(
        f"""# {cfg['mw_titles'][0]} ({cfg['code']})

- **Model Folder**: `{cfg['folder']}`
- **Series Collection**: `{series_name}` (Bookshelf Sitters & Nooks)
- **Category**: `{cfg['category']}`
- **Release Status**: **STAGE 2 MAKERWORLD READY** — Matte Ivory EmberStage Real Photos + FDM-Layer-Preserving Walnut Bookshelf Cover + Rule-D Full 360° Turnaround GIF/MP4 + CLI-Verified Bambu `.3mf` Profile + Complete Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **Exclusive Program / AIGC Status**: **AIGC = Yes / Exclusive Program = OFF** (`03_Tripo_Raw_90MB/` base sculpt present -> standard Public upload earns full normal download & Boost points with zero clawback risk!)
- **Tags (100% IP-Safe)**: `{all_tags}`
- **Upload Checklist**:
  - [x] Gold-master decimated `.stl` (`*_v1.stl`, read-only) in `05_Final_STL_Under500k/`
  - [x] Engineered watertight `.stl` file(s) ({stl_txt}) in `05_Final_STL_Under500k/`
  - [x] CLI-Verified Native Bambu Studio `.3mf` Profile (`{cfg['primary_bmf']}`) in `06_Bambu_3MF_Profile/`
  - [x] Real EmberStage studio photos & 360° turnaround video in `07_Real_Print_Photos/`
  - [x] Complete Stage-2 Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **MakerWorld Published Date**: `Pending`

---

## MakerWorld Listing Summary

**{cfg['desc_heading']}**

{cfg['desc_lead']}

{bullets_txt}
""",
        encoding="utf-8",
    )


def build_single_model(key: str, fdm_shelf_path: Path, series_name: str = "Shelf-Edge Companions", skip_video: bool = False) -> None:
    cfg = MODELS_CONFIG[key]
    series_upper = series_name.upper()
    series_tag = "".join(ch for ch in series_name.lower() if ch.isalnum())

    model_dir = MW_MODELS_DIR / cfg["folder"]
    rp_dir = model_dir / "07_Real_Print_Photos"
    concepts_dir = model_dir / "02_Paint_And_Finish_Concepts"
    stl_dir = model_dir / "05_Final_STL_Under500k"
    bmf_dir = model_dir / "06_Bambu_3MF_Profile"

    mw_ready = model_dir / "MakerWorld_Ready"
    ig_ready = model_dir / "Instagram_Ready"
    ig_src_stage = ig_ready / "_EmberStage_4x5_Sources"

    concepts_dir.mkdir(parents=True, exist_ok=True)
    mw_ready.mkdir(parents=True, exist_ok=True)
    ig_ready.mkdir(parents=True, exist_ok=True)

    fdm_raw = ImageOps.exif_transpose(Image.open(fdm_shelf_path)).convert("RGB")
    bs_fdm_clean = fit_crop(fdm_raw, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    bs_fdm_clean.save(concepts_dir / "02_FDM_LayerPreserving_Bookshelf_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    keep_names = {"10_Gallery_5_360_Turnaround.gif", "10b_360_Turnaround_4x3.mp4", "03_IG_360_Turnaround_Reel_4x5_1080x1350.mp4"} if skip_video else set()
    for folder_to_clean in (mw_ready, ig_ready):
        for existing in list(folder_to_clean.iterdir()):
            if existing.is_file() and not existing.name.startswith("~$") and existing.name not in keep_names:
                existing.unlink()

    hero_src = rp_dir / cfg["hero_4x3"]
    detail_src = rp_dir / cfg["detail_4x3"]
    real3_src = rp_dir / cfg["real3_src"]
    alt_src = rp_dir / cfg["alt_4x3"]
    cad_src = rp_dir / cfg["cad_sheet"]
    primary_bmf_src = bmf_dir / cfg["primary_bmf"]

    # 1. Copy watertight STL(s) & verified .3MF(s) into MakerWorld_Ready/
    for sn in cfg["stl_names"]:
        shutil.copy2(stl_dir / sn, mw_ready / sn)
    for bmf in sorted(bmf_dir.glob("*.3mf")):
        shutil.copy2(bmf, mw_ready / bmf.name)

    # 2. Real Studio Covers (01_ & 02_) with subtle highlight roll-off for matte ivory PLA
    hero_im_raw = soft_highlight_polish(Image.open(hero_src).convert("RGB"))
    hero_im = suppress_left_bg_cord(hero_im_raw) if cfg.get("clean_cord") else hero_im_raw
    cov_4x3_base = fit_crop(pad_dark_4side(hero_im, top_frac=0.22, bot_frac=cfg.get("cov_bot_frac", 0.14), side_frac=0.04), 2400, 1800, focus_xy=(0.50, 0.49))
    cov_4x3 = draw_header_and_pills(
        cov_4x3_base,
        badge_text=f"{series_upper}  •  1-PIECE BAMBU PRINT" if key != "MW_92" else f"{series_upper}  •  2-PART NO-AMS KIT",
        title_text=cfg["cover_title_4x3"],
        sub_text=cfg["cover_sub_4x3"],
        bottom_pills=cfg["cover_pills"],
        top_scrim_frac=0.29,
    )
    cov_4x3.save(mw_ready / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    cov_3x4_base = fit_crop(pad_dark_4side(hero_im, top_frac=0.38, bot_frac=0.26, side_frac=0.04), 1800, 2400, focus_xy=(0.50, 0.49))
    cov_3x4 = draw_header_and_pills(
        cov_3x4_base,
        badge_text=series_upper,
        title_text=cfg["cover_title_3x4"],
        sub_text=cfg["cover_sub_3x4"],
        bottom_pills=cfg["cover_pills"][:2],
        top_scrim_frac=0.29,
    )
    cov_3x4.save(mw_ready / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 2b. FDM-Layer-Preserving Bookshelf Covers (01b_ & 02b_)
    bs_cov_padded = pad_dark_4side(bs_fdm_clean, top_frac=cfg.get("bs_top_frac", 0.22), bot_frac=cfg.get("bs_bot_frac", 0.08), side_frac=0.0, bg_rgb=(16, 13, 11))
    cov_4x3_bs = draw_header_and_pills(
        fit_crop(bs_cov_padded, 2400, 1800, focus_xy=(0.50, 0.50)),
        badge_text=f"{series_upper}  •  1-PIECE BAMBU PRINT" if key != "MW_92" else f"{series_upper}  •  2-PART NO-AMS KIT",
        title_text=cfg["cover_title_4x3"],
        sub_text=cfg["cover_sub_4x3"],
        bottom_pills=cfg["cover_pills"],
        top_scrim_frac=0.29,
    )
    cov_4x3_bs.save(mw_ready / "01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    cov_3x4_bs = draw_header_and_pills(
        fit_crop(pad_dark_4side(bs_fdm_clean, top_frac=0.28, bot_frac=0.18, side_frac=0.02, bg_rgb=(16, 13, 11)), 1800, 2400, focus_xy=(0.50, 0.50)),
        badge_text=series_upper,
        title_text=cfg["cover_title_3x4"],
        sub_text=cfg["cover_sub_3x4"],
        bottom_pills=cfg["cover_pills"][:2],
        top_scrim_frac=0.28,
    )
    cov_3x4_bs.save(mw_ready / "02b_Cover_App_Bookshelf_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 3. Clean Un-Annotated Real-Life Photos (03_ - 05b_) — ZERO TEXT/LINES/BG SWAP!
    hero_im_raw.save(mw_ready / "03_RealLife_1_Studio_Hero_4x3.jpg", "JPEG", quality=95, optimize=True)
    soft_highlight_polish(Image.open(detail_src).convert("RGB")).save(mw_ready / "04_RealLife_2_Alternate_Angle_4x3.jpg", "JPEG", quality=95, optimize=True)
    real3_im = ImageOps.exif_transpose(Image.open(real3_src)).convert("RGB")
    real3_im = ImageEnhance.Contrast(real3_im).enhance(1.04).filter(ImageFilter.UnsharpMask(radius=1.15, percent=32, threshold=3))
    real3_im.save(mw_ready / cfg["real3_out_name"], "JPEG", quality=95, optimize=True)
    soft_highlight_polish(Image.open(alt_src).convert("RGB")).save(mw_ready / "05b_RealLife_4_Detail_Lighting_4x3.jpg", "JPEG", quality=95, optimize=True)

    # 4. Gallery Slides (06_ - 09_)
    s06 = draw_header_and_pills(
        fit_crop(bs_cov_padded, 2400, 1800, focus_xy=(0.50, 0.50)),
        badge_text=f"{series_upper}  •  BOOKSHELF DISPLAY",
        title_text=cfg["bookshelf_title"],
        sub_text=cfg["bookshelf_sub"],
        bottom_pills=["PLANAR-TRUED 0.00MM WOBBLE BASE", "COLLECT THE FULL SERIES @COSPLAYDAD3D"],
        top_scrim_frac=0.28,
    )
    s06.save(mw_ready / "06_Gallery_1_Bookshelf_Display_Idea_4x3.jpg", "JPEG", quality=95, optimize=True)
    bs_fdm_clean.save(mw_ready / "06b_Gallery_1b_Bookshelf_Clean_4x3.jpg", "JPEG", quality=95, optimize=True)

    # Write temp polished hero so callouts use clean highlights
    tmp_hero = concepts_dir / "_tmp_hero.jpg"
    hero_im.save(tmp_hero, "JPEG", quality=96)
    s07 = build_callout_slide(
        tmp_hero,
        series_upper=series_upper,
        title_text=cfg["callout_title"],
        sub_text=cfg["callout_sub"],
        callouts=cfg["callouts"],
        bottom_pills=cfg["cover_pills"],
        pad_4side=cfg["callout_pad_4side"],
    )
    tmp_hero.unlink()
    s07.save(mw_ready / "07_Gallery_2_Feature_Callouts_4x3.jpg", "JPEG", quality=95, optimize=True)

    # Slide 08: Real PEI/Overhang/270deg angle + Alternate Angle + Real Bambu .3MF Plate Card
    panel_a = real3_src if key in ("MW_87", "MW_88") else detail_src
    panel_b = alt_src if key == "MW_87" else (detail_src if key == "MW_88" else real3_src)
    s08 = build_angles_and_plate_slide_4x3(panel_a, panel_b, primary_bmf_src, series_upper, cfg)
    s08.save(mw_ready / "08_Gallery_3_360_Detail_And_Bambu_Plate_4x3.jpg", "JPEG", quality=95, optimize=True)

    if cad_src.exists():
        s09 = build_cad_fit_slide_4x3(cad_src, series_upper, cfg)
        s09.save(mw_ready / "09_Gallery_4_CAD_4View_And_Fit_Verify_4x3.jpg", "JPEG", quality=95, optimize=True)

    # 5. Fast Clean Rule-D Full 360 GIF + 4:3 MP4 + 4:5 IG Reel
    raw_vid_4x3 = rp_dir / "06_EmberStage_360_Spin_4x3.mp4"
    raw_vid_4x5 = ig_src_stage / "06_EmberStage_360_Spin_4x5.mp4"
    if not skip_video and raw_vid_4x3.exists():
        v45_in = raw_vid_4x5 if raw_vid_4x5.exists() else raw_vid_4x3
        build_fast_full360_media(
            src_4x3=raw_vid_4x3, src_4x5=v45_in,
            out_gif_4x3=mw_ready / "10_Gallery_5_360_Turnaround.gif",
            out_mp4_4x3=mw_ready / "10b_360_Turnaround_4x3.mp4",
            out_mp4_4x5=ig_ready / "03_IG_360_Turnaround_Reel_4x5_1080x1350.mp4",
            t_start=cfg["t_start"], rev_dur=cfg["rev_dur"],
        )

    write_makerworld_docx(mw_ready / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", cfg, series_name=series_name, series_tag=series_tag)

    # 6. Native 4:5 Instagram_Ready/ Carousel (1440x1800)
    ig1 = draw_header_and_pills(
        fit_crop(pad_dark_4side(hero_im, top_frac=0.34, bot_frac=0.24, side_frac=0.04), 1440, 1800, focus_xy=(0.50, 0.49)),
        badge_text=f"{series_upper}  •  FREE 3D PRINT",
        title_text=cfg["ig_title"],
        sub_text=cfg["ig_sub"],
        bottom_pills=["SWIPE FOR BOOKSHELF LOOK ->", "FREE STL ON MAKERWORLD"],
        top_scrim_frac=0.29,
    )
    ig1.save(ig_ready / "01_IG_Hero_Cover_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig1b = draw_header_and_pills(
        fit_crop(pad_dark_4side(bs_fdm_clean, top_frac=0.26, bot_frac=0.14, side_frac=0.02, bg_rgb=(16, 13, 11)), 1440, 1800, focus_xy=(0.50, 0.50)),
        badge_text=f"{series_upper}  •  FREE 3D PRINT",
        title_text=cfg["ig_title"],
        sub_text=cfg["ig_sub"],
        bottom_pills=["SWIPE FOR 360° VIDEO ->", "FREE STL ON MAKERWORLD"],
        top_scrim_frac=0.28,
    )
    ig1b.save(ig_ready / "01b_IG_Hero_Bookshelf_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    fit_crop(pad_dark_4side(bs_fdm_clean, top_frac=0.10, bot_frac=0.10, side_frac=0.02, bg_rgb=(16, 13, 11)), 1440, 1800, focus_xy=(0.50, 0.50)).save(
        ig_ready / "02_IG_Bookshelf_Lifestyle_Showcase_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    ig4_src = real3_im if key in ("MW_87", "MW_88") else Image.open(detail_src).convert("RGB")
    fit_crop(pad_dark_4side(ig4_src, top_frac=0.16, bot_frac=0.16, side_frac=0.02), 1440, 1800, focus_xy=(0.50, 0.50)).save(
        ig_ready / "04_IG_Studio_Detail_Angle_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    ig5 = build_ig_spec_slide_4x5(panel_b, primary_bmf_src, series_upper, cfg)
    ig5.save(ig_ready / "05_IG_Engineered_Fit_And_Print_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig6 = build_ig_cta_slide(hero_src, series_upper, cfg["cta_headline"], cfg["cover_title_4x3"])
    ig6.save(ig_ready / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    write_instagram_docx(ig_ready / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx", cfg, series_name=series_name)
    update_model_listing_md(model_dir, cfg, series_name=series_name)

    # 7. Clean Un-Annotated Facebook_And_Community_Ready/
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), key, "--archetype", "bookish_shelf"],
        check=True,
    )
    fb_dir = model_dir / "Facebook_And_Community_Ready"
    mw_mp4 = mw_ready / "10b_360_Turnaround_4x3.mp4"
    if fb_dir.exists() and mw_mp4.exists():
        shutil.copy2(mw_mp4, fb_dir / "04_FB_Clean_Video.mp4")

    print(f"[{key}] COMPLETE — MakerWorld_Ready/, Instagram_Ready/, Facebook_And_Community_Ready/ & MODEL_LISTING.md ready!", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--series-name", default="Shelf-Edge Companions")
    ap.add_argument("--mw87-fdm", default="")
    ap.add_argument("--mw88-fdm", default="")
    ap.add_argument("--mw92-fdm", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-video", action="store_true")
    args = ap.parse_args()

    wanted = [x.strip().upper() for x in args.only.split(",") if x.strip()] if args.only else ["MW_87", "MW_88", "MW_92"]
    fdm_map = {"MW_87": args.mw87_fdm, "MW_88": args.mw88_fdm, "MW_92": args.mw92_fdm}
    for k in wanted:
        p = Path(fdm_map[k]) if fdm_map[k] else (MW_MODELS_DIR / MODELS_CONFIG[k]["folder"] / "02_Paint_And_Finish_Concepts" / "02_FDM_LayerPreserving_Bookshelf_2400x1800.jpg")
        assert p.exists(), f"Missing FDM bookshelf lifestyle image for {k}: {p}"
        build_single_model(k, p, series_name=args.series_name, skip_video=args.skip_video)


if __name__ == "__main__":
    main()
