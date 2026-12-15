#!/usr/bin/env python3
"""
Upgrades `MW_99_Baroque_Diamond_Filigree_Ponytail_Crest/Instagram_Ready/` with full-bleed,
native 4:5 (1440x1800) AI-polished editorial photography & a cinematic 1080x1350 Reel —
removing 100% of the raw speckled turntable felt pad from Instagram while keeping
`MakerWorld_Ready/` and `Facebook_And_Community_Ready/` strictly authentic real prints!
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import docx
import numpy as np
from docx.shared import Pt, RGBColor
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw99_makerworld_ready import (  # noqa: E402
    C_CYAN,
    C_EMERALD,
    C_GOLD,
    IG_DIR,
    PROJ_DIR,
    RENDERS_DIR,
    draw_header_and_pills,
    draw_label_pill,
    fit_crop,
    load_din,
)

CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
BRAIN_DIR = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\965b0810-9b92-4f4b-afb0-4b4294cbe491")

SRC_WORN_AI = BRAIN_DIR / "mw99_editorial_ponytail_crest_1797212801284.jpg"
SRC_VELVET_AI = BRAIN_DIR / "mw99_hero_luxury_portrait_1797212793954.jpg"

SAVED_WORN = CONCEPT_DIR / "02_MW99_IG_Worn_Ponytail_Editorial_3x4.jpg"
SAVED_VELVET = CONCEPT_DIR / "03_MW99_IG_Luxury_Velvet_Hero_3x4.jpg"


def apply_diagonal_sheen(im: Image.Image, phase: float, strength: float = 0.22) -> Image.Image:
    """Subtle cinematic specular light bar gliding diagonally across metallic facets."""
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    # Diagonal sweep coordinate u in [-0.2 .. 1.4]
    u = 0.72 * xx + 0.28 * yy
    center = -0.15 + 1.30 * phase
    band = np.exp(-((u - center) / 0.14) ** 2)
    # Apply sheen proportionally to existing metallic midtones/highlights (never washes out pure black!)
    luma = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    metal_mask = np.clip((luma - 0.14) / 0.45, 0.0, 1.0)
    boost = 1.0 + strength * band * metal_mask
    out = arr * boost[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def build_cinematic_ig_reel(im_worn: Image.Image, im_velvet: Image.Image, r_rear: Image.Image, r_sweep: Image.Image) -> Path:
    """
    12.0s @ 30fps (360 frames, 1080x1350 native 4:5) full-bleed cinematic Instagram Reel:
      - Scene 1 (0–3s):  Worn High-Ponytail Cathedral Editorial (slow Ken Burns dolly-in + subtle glint)
      - Scene 2 (3–6s):  Black Silk Velvet Luxury Metallic Hero (diagonal specular sheen sweep + slow zoom)
      - Scene 3 (6–9s):  Concealed 5-Way Rear Pinning Rig (zoom into gold curved pin & emerald forks)
      - Scene 4 (9–12s): Concentric Curved Pin Insertion-Sweep Proof (smooth dissolve back to Scene 1!)
    """
    out_mp4 = IG_DIR / "03_IG_Metallic_Relighting_Reel_4x5_1080x1350.mp4"

    # Pre-scale high-res source canvases (slightly oversized for buttery LANCZOS Ken Burns zooms!)
    s1_base = fit_crop(im_worn, 1296, 1620, focus_xy=(0.50, 0.48), zoom=1.00)
    s2_base = fit_crop(im_velvet, 1296, 1620, focus_xy=(0.50, 0.54), zoom=1.00)
    # Pad Cycles 4:3 renders subtly into dark obsidian 4:5 for Scenes 3 & 4
    def pad_to_45(im43: Image.Image, zoom: float = 1.0) -> Image.Image:
        bg = Image.new("RGB", (1296, 1620), (14, 18, 25))
        scaled = fit_crop(im43, 1296, 972, focus_xy=(0.50, 0.50), zoom=zoom)
        bg.paste(scaled, (0, (1620 - 972) // 2))
        return bg

    s3_base = pad_to_45(r_rear, zoom=1.02)
    s4_base = pad_to_45(r_sweep, zoom=1.04)
    scenes = [
        (s1_base, (0.50, 0.44), True),
        (s2_base, (0.50, 0.56), True),
        (s3_base, (0.50, 0.50), False),
        (s4_base, (0.50, 0.50), False),
    ]

    def render_scene_frame(idx: int, local_t: float) -> np.ndarray:
        base, focus, do_sheen = scenes[idx]
        # Smooth ease-in-out zoom 1.00 -> 1.11
        e = 0.5 - 0.5 * math.cos(math.pi * local_t)
        z = 1.00 + 0.11 * e
        fr = fit_crop(base, 1080, 1350, focus_xy=focus, zoom=z)
        if do_sheen:
            fr = apply_diagonal_sheen(fr, local_t, strength=0.26)
        return np.asarray(fr, dtype=np.float32)

    n_per = 90  # 3.0s per scene @ 30fps -> 12.0s total (360 frames)
    xfade = 18  # 0.6s smooth cross-dissolve between scenes!
    total_frames = n_per * len(scenes)

    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for f_idx in range(total_frames):
            sc = f_idx // n_per
            rem = f_idx % n_per
            t_cur = rem / float(n_per)
            arr = render_scene_frame(sc, t_cur)
            # Cross-dissolve during final `xfade` frames of each scene into the next scene!
            if rem >= n_per - xfade:
                alpha = (rem - (n_per - xfade)) / float(xfade)
                alpha = alpha * alpha * (3.0 - 2.0 * alpha)
                nxt = (sc + 1) % len(scenes)
                arr_nxt = render_scene_frame(nxt, (rem - (n_per - xfade)) / float(n_per))
                arr = arr * (1.0 - alpha) + arr_nxt * alpha
            Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(tdp / f"f_{f_idx + 1:04d}.jpg", quality=93)

        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "30", "-i", str(tdp / "f_%04d.jpg"),
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(out_mp4),
            ],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    print(f"[IG REEL UPGRADED] {out_mp4.name} ({out_mp4.stat().st_size / 1e6:.2f} MB)", flush=True)
    return out_mp4


def upgrade_instagram_package() -> None:
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    # Save permanent copies in 02_Paint_And_Finish_Concepts/
    if SRC_WORN_AI.exists():
        shutil.copy2(SRC_WORN_AI, SAVED_WORN)
    if SRC_VELVET_AI.exists():
        shutil.copy2(SRC_VELVET_AI, SAVED_VELVET)

    im_worn = Image.open(SAVED_WORN).convert("RGB")
    im_velvet = Image.open(SAVED_VELVET).convert("RGB")
    r_rear = Image.open(RENDERS_DIR / "03_Rear_5Way_Pinning_Rig_4x3.jpg").convert("RGB")
    r_sweep = Image.open(RENDERS_DIR / "04_Concentric_Sweep_Proof_4x3.jpg").convert("RGB")

    # Remove old felt-based 01b_CosplayVanity file from Instagram_Ready/ so no ugly clutter stays behind!
    old_01b = IG_DIR / "01b_IG_Hero_CosplayVanity_4x5_1440x1800.jpg"
    if old_01b.exists():
        old_01b.unlink()

    # ------------------------------------------------------------------
    # SLIDE 1: FULL-BLEED WORN HIGH-PONYTAIL COSPLAY EDITORIAL HERO (4:5)
    # ------------------------------------------------------------------
    # Crop 3:4 -> 4:5 shifting slightly upward so the cathedral top arch frames the header & crest sits dead-center!
    ig1_base = fit_crop(im_worn, 1440, 1800, focus_xy=(0.50, 0.36), zoom=1.00)
    ig1_base = ImageEnhance.Contrast(ig1_base).enhance(1.04)
    ig1_base = ig1_base.filter(ImageFilter.UnsharpMask(radius=1.1, percent=28, threshold=3))
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text="FREE COSPLAY STL + .3MF  •  FITS A1 MINI  •  PDF GUIDE",
        title_text="BAROQUE HAIR CREST",
        sub_text="128° SKULL WRAP  •  CURVED CENTER PIN  •  ~26G LIGHT",
        bottom_pills=["CONCENTRIC PIN", "5 PINNING WAYS", "3-PLATE .3MF"],
        top_scrim_frac=0.28,
    )
    ig1.save(IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg", quality=95)
    print("[IG SLIDE 1] Upgraded 01_IG_Hero_Cover_4x5_1440x1800.jpg (Full-Bleed Worn Cosplay Editorial!)", flush=True)

    # ------------------------------------------------------------------
    # SLIDE 1B: FULL-BLEED BLACK SILK VELVET LUXURY STUDIO HERO (4:5)
    # ------------------------------------------------------------------
    # Crop 3:4 -> 4:5 keeping generous velvet below & obsidian headroom above (zero black bars!)
    ig1b_base = fit_crop(im_velvet, 1440, 1800, focus_xy=(0.50, 0.44), zoom=1.00)
    ig1b_base = ImageEnhance.Contrast(ig1b_base).enhance(1.04)
    ig1b_base = ig1b_base.filter(ImageFilter.UnsharpMask(radius=1.1, percent=28, threshold=3))
    ig1b = draw_header_and_pills(
        ig1b_base,
        badge_text="FREE COSPLAY STL + .3MF  •  FITS A1 MINI  •  PDF GUIDE",
        title_text="BAROQUE HAIR CREST",
        sub_text="128° SKULL WRAP  •  CURVED CENTER PIN  •  ~26G LIGHT",
        bottom_pills=["CONCENTRIC PIN", "5 PINNING WAYS", "3-PLATE .3MF"],
        top_scrim_frac=0.28,
    )
    ig1b.save(IG_DIR / "01b_IG_Hero_Luxury_Velvet_4x5_1440x1800.jpg", quality=95)
    print("[IG SLIDE 1B] Built 01b_IG_Hero_Luxury_Velvet_4x5_1440x1800.jpg (Full-Bleed Black Silk Velvet Hero!)", flush=True)

    # ------------------------------------------------------------------
    # SLIDE 3: CINEMATIC 12s FULL-BLEED EDITORIAL + MECHANICS REEL (ZERO FELT!)
    # ------------------------------------------------------------------
    build_cinematic_ig_reel(im_worn, im_velvet, r_rear, r_sweep)

    # ------------------------------------------------------------------
    # SLIDE 6: UPGRADED MAKERWORLD DOWNLOAD CTA END-CARD (ZERO FELT!)
    # ------------------------------------------------------------------
    ig6_bg = fit_crop(im_worn, 1440, 1800, focus_xy=(0.50, 0.42), zoom=1.02)
    ig6 = Image.fromarray((np.asarray(ig6_bg, dtype=np.float32) * 0.28).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).convert("RGBA")
    ov6 = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6 = ImageDraw.Draw(ov6)
    od6.rounded_rectangle([90, 195, 1350, 1605], radius=42, fill=(10, 15, 22, 232), outline=(*C_EMERALD, 245), width=5)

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
    th_l = fit_crop(im_velvet, 520, 440, focus_xy=(0.50, 0.56), zoom=1.08)
    th_r = fit_crop(r_rear,    520, 440, focus_xy=(0.50, 0.50), zoom=1.10)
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
    Image.alpha_composite(s6_fin, ov6b).convert("RGB").save(IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=94)
    print("[IG SLIDE 6] Upgraded 06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", flush=True)

    # ------------------------------------------------------------------
    # UPDATE 00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx
    # ------------------------------------------------------------------
    out_docx = IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    doc = docx.Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    h1 = doc.add_heading("MW_99 — Instagram 4:5 Carousel, Reel & Meta Ad Guide (Editorial AI Polish)", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All native 4:5 carousel files (1440×1800 full-bleed editorial JPGs + 1080×1350 cinematic Reel MP4) "
        "are ready in exact swipe order right inside Instagram_Ready/ — ZERO turntable felt, ZERO black bars! "
        "(Pro tip: lead with 01_ Worn Editorial as Slide 1, optionally include 01b_ Black Silk Velvet as Slide 2, "
        "and also post Slide 3 standalone as an Instagram Reel!):"
    ).bold = True

    for s in [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1 — Full-bleed dark-fantasy worn high-ponytail cosplay editorial hero!)",
        "01b_IG_Hero_Luxury_Velvet_4x5_1440x1800.jpg  (Alternate Slide 1 / Bonus Slide — Full-bleed pro-painted gunmetal crest on jet-black silk velvet!)",
        "02_IG_Worn_On_Head_128Deg_Wrap_4x5_1440x1800.jpg  (Slide 2 — Adult Mannequin Rear 3/4 + Top-Down 128° anatomical skull-hug wrap proof!)",
        "03_IG_Metallic_Relighting_Reel_4x5_1080x1350.mp4  (Slide 3 — 12s cinematic full-bleed Reel: worn ponytail -> metallic silk sheen -> 5-way rear rig -> curved pin sweep!)",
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
        "Would you finish this in brushed gunmetal pewter, antique royal gold, or icy silver silk PLA? 👇\n\n"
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

    doc.save(out_docx)
    print(f"[DOCX] Updated {out_docx.name}", flush=True)


if __name__ == "__main__":
    upgrade_instagram_package()
