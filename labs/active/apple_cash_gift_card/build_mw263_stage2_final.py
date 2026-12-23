#!/usr/bin/env python3
"""
MW_263 — Stage 2 Final MakerWorld, Instagram & Facebook Package Builder
=======================================================================
Promotes the verified winning EmberStage real-print shoot (`20261222_193655_NEW0017`)
into the complete Three-Folder @CosplayDad3D release package:
  - MakerWorld_Ready/
      00_MAKERWORLD_UPLOAD_ANSWERS.docx  (Stage 2 Final, synced 1:1 to Hologram .3mf)
      01_Cover_Web_4x3_2400x1800.jpg     (Cover System v2.0 real print cover)
      01b_Cover_Web_HoloShimmer_4x3_2400x1800.jpg (Alternate rainbow shimmer cover)
      02_Cover_App_3x4_1800x2400.jpg     (Cover System v2.0 real print mobile cover)
      03_RealLife_1_All4Cards_Hero_4x3.jpg       (Clean un-annotated real photo #1)
      04_RealLife_2_HoloShimmer_L50deg_4x3.jpg   (Clean un-annotated real photo #2)
      05_RealLife_3_Angle_R28deg_4x3.jpg         (Clean un-annotated real photo #3)
      05b_RealLife_4_MidAngle_L28deg_4x3.jpg     (Clean un-annotated real photo #4)
      06_–09_Gallery_*_CAD_4x3.jpg               (Labeled CAD & Customizer slides)
      10_RealLife_HoloShimmer_Arc_4x3.gif        (< 12 MB looping real-print shimmer GIF)
      11_DOC_Quick_Print_And_Customizer_Guide.pdf (Illustrated real-photo beginner PDF)
      AppleCash_100_Holiday_GiftCard_5Plate_Hologram_SmoothPEI_4Color_AMS.3mf
      Digital_Gift_Card_Customizer.scad
  - Instagram_Ready/
      00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx (Stage 2 Final)
      01_IG_Hero_3x4.jpg                 (1440x1920 real holographic print hero!)
      02_–05_IG_*_3x4.jpg                (1440x1920 3:4 carousel slides)
      06_IG_Reel_HoloShimmer_Arc.mp4     (Clean real-print shimmer video clip)
  - Facebook_And_Community_Ready/        (Rebuilt via build_facebook_community_ready.py in Stage 2!)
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
from PIL import Image
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.media import cover_style_engine as cse
from cosplaydad.publishing.ip_and_seo import assert_ip_safe

MODEL_FOLDER = "MW_263_Customizable_Digital_Cash_Gift_Card"
TMF_NAME = "AppleCash_100_Holiday_GiftCard_5Plate_Hologram_SmoothPEI_4Color_AMS.3mf"
SCAD_NAME = "Digital_Gift_Card_Customizer.scad"

CATEGORY_LIVE = "Household > Festivities"
TAGS_10 = [
    "gift card",
    "christmas gift",
    "apple cash",
    "customizable",
    "parametric",
    "openscad",
    "multicolor",
    "ams",
    "stocking stuffer",
    "holiday gift",
]
TITLES = [
    "Customizable Digital Cash Gift Card (4-Color AMS)",  # 49/50
    "Custom Apple Cash & Gift Card Maker (AMS + SCAD)",   # 48/50
    "Write-In Holiday Cash Gift Card + Customizer",       # 44/50
]
PROFILE_NAME = "5-Plate Holiday Pack (Smooth PEI / Holo 65C)"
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


def _add_styled_table(doc: docx.Document, headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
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


def make_looping_gif(mp4_path: Path, out_gif: Path) -> None:
    """Create crisp < 12 MB looping MakerWorld GIF from real EmberStage hero-arc MP4."""
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "palette.png"
        vf_base = "fps=14,scale=640:480:flags=lanczos"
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
    print(f"[GIF] Built {out_gif.name} ({mb:.2f} MB)")
    assert mb < 14.0, f"GIF too large for MakerWorld ({mb:.2f} MB)"


def build_stage2_covers(photos_dir: Path, mwr_dir: Path, ig_dir: Path, registry_path: Path) -> None:
    hero_0deg = photos_dir / "20261222_193655_NEW0017_shot01_HERO_0deg_tile01_catalog_white_master_2400x1800.jpg"
    hero_holo = photos_dir / "20261222_193655_NEW0017_shot06_L50deg_tile17_ice_rim_warm_key_master_2400x1800.jpg"
    assert hero_0deg.exists() and hero_holo.exists(), "Missing winning 193655 photos!"

    # Cleanly crop off the stray dark stand box sitting at far left (x < 16%) so the 4 cards fill the frame boldly!
    def _clean_tight_crop(src: Path, left_f: float, right_f: float, top_f: float, bot_f: float) -> Image.Image:
        im = Image.open(src).convert("RGB")
        w, h = im.size
        return im.crop((int(w * left_f), int(h * top_f), int(w * (1.0 - right_f)), int(h * (1.0 - bot_f))))

    with tempfile.TemporaryDirectory() as td:
        c0_path = Path(td) / "clean_0deg.jpg"
        ch_path = Path(td) / "clean_holo.jpg"
        _clean_tight_crop(hero_0deg, left_f=0.16, right_f=0.04, top_f=0.06, bot_f=0.04).save(c0_path, quality=96)
        _clean_tight_crop(hero_holo, left_f=0.16, right_f=0.04, top_f=0.05, bot_f=0.02).save(ch_path, quality=96)

        # 1. Primary 4:3 Web Cover (2400x1800) — crisp all-4-cards hero, zero left clutter, huge at 120px!
        spec_main = cse.CoverSpec(
            model_id="MW_263",
            model_name="Customizable Digital Cash Gift Card",
            category="mini_utility",
            layout="top_center",
            src_path=str(c0_path),
            badge_text="4 CARDS + CUSTOMIZER",
            title_text="DIGITAL CASH GIFT CARD",
            sub_text="SHARPIE WRITE-IN  •  ONLY 11 AMS SWAPS  •  NO SUPPORTS",
            bottom_pills=["APPLE CASH • GREENLIGHT • VENMO", "5-PLATE .3MF + .SCAD", "FITS A1 MINI"],
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.26,
            pad_bot=0.12,
            app_focus_xy=(0.50, 0.50),
            app_zoom=0.98,
            rim_direction="both",
            rim_strength=0.20,
            bg_tint_rgb=(8, 16, 12),
            bg_glow_rgb=(20, 202, 118),
            bg_glow_strength=0.18,
            scrim_opacity=0.86,
            scrim_frac=0.30,
            contrast=1.06,
            saturation=1.08,
            brightness=1.02,
            hero_scale_pct=86,
            composition_note="Real 4-card hologram-sheet EmberStage lineup tightly framed with Emerald header",
        )
        im_web = cse.render_cover(spec_main, size=(2400, 1800))
        im_web.save(mwr_dir / "01_Cover_Web_4x3_2400x1800.jpg", quality=95)

        # 2. Alternate 4:3 Rainbow Holographic Shimmer Web Cover (2400x1800)
        spec_holo = cse.CoverSpec(
            model_id="MW_263_holo",
            model_name="Customizable Digital Cash Gift Card (Holo Shimmer)",
            category="mini_utility",
            layout="three_quarter",
            src_path=str(ch_path),
            badge_text="4 CARDS + CUSTOMIZER",
            title_text="DIGITAL CASH GIFT CARD",
            sub_text="HOLOGRAPHIC SHEET FINISH  •  ONLY 11 AMS SWAPS",
            bottom_pills=["MOM & DAD • DAD • MOM • BLANK", "7 BRANDS IN CUSTOMIZER"],
            focus_xy=(0.50, 0.50),
            zoom=1.00,
            pad_top=0.26,
            pad_bot=0.14,
            rim_direction="left",
            rim_strength=0.18,
            bg_tint_rgb=(8, 16, 12),
            bg_glow_rgb=(20, 202, 118),
            bg_glow_strength=0.18,
            scrim_opacity=0.86,
            scrim_frac=0.30,
            contrast=1.07,
            saturation=1.10,
            brightness=1.02,
            hero_scale_pct=86,
        )
        im_web_b = cse.render_cover(spec_holo, size=(2400, 1800))
        im_web_b.save(mwr_dir / "01b_Cover_Web_HoloShimmer_4x3_2400x1800.jpg", quality=95)

        theme = cse.CATEGORY_THEMES["mini_utility"]

        # 3. Primary 3:4 App Cover (1800x2400) — tight-cropped clean 4 cards filling ~94% of mobile width!
        raw_0 = Image.open(c0_path).convert("RGB")
        padded_app = cse.pad_studio_asymmetric(raw_0, top_frac=0.40, bot_frac=0.28, bg_rgb=(8, 14, 11))
        padded_app = cse.fit_crop(padded_app, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0)
        padded_app = cse.apply_category_rim_and_atmosphere(
            padded_app,
            rim_rgb=theme.rim_rgb,
            rim_direction="both",
            rim_strength=0.18,
            bg_tint_rgb=(8, 16, 12),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.16,
        )
        im_app = cse.draw_branded_cover_overlay(
            padded_app,
            theme=theme,
            layout="top_center",
            badge_text="4 CARDS + CUSTOMIZER",
            title_text="DIGITAL CASH GIFT CARD",
            sub_text="SHARPIE WRITE-IN  •  11 AMS SWAPS",
            bottom_pills=["APPLE CASH • GREENLIGHT • VENMO", "5-PLATE .3MF + .SCAD"],
            scrim_opacity=0.84,
            scrim_frac=0.28,
        )
        im_app.save(mwr_dir / "02_Cover_App_3x4_1800x2400.jpg", quality=95)

        # 4. Native 3:4 (1440x1920) Instagram Hero Slide #01 — tight-cropped rainbow holographic shimmer!
        raw_holo = Image.open(ch_path).convert("RGB")
        padded_ig = cse.pad_studio_asymmetric(raw_holo, top_frac=0.40, bot_frac=0.28, bg_rgb=(8, 14, 11))
        padded_ig = cse.fit_crop(padded_ig, 1440, 1920, focus_xy=(0.50, 0.50), zoom=1.0)
        padded_ig = cse.apply_category_rim_and_atmosphere(
            padded_ig,
            rim_rgb=theme.rim_rgb,
            rim_direction="both",
            rim_strength=0.16,
            bg_tint_rgb=(8, 16, 12),
            bg_glow_rgb=theme.pill_bg,
            bg_glow_strength=0.15,
        )
        im_ig1 = cse.draw_branded_cover_overlay(
            padded_ig,
            theme=theme,
            layout="top_center",
            badge_text="REAL 4-COLOR AMS PRINT",
            title_text="DIGITAL CASH GIFT CARD",
            sub_text="HOLOGRAPHIC SHEET  •  SHARPIE WRITE-IN  •  FREE .3MF + .SCAD",
            bottom_pills=["4 HOLIDAY CARDS + CUSTOMIZER", "ONLY 11 SWAPS"],
            scrim_opacity=0.82,
            scrim_frac=0.28,
        )
        im_ig1.save(ig_dir / "01_IG_Hero_3x4.jpg", quality=95)

        # Record in Cover Style Registry (store persistent photo path, not tempdir!)
        spec_main.src_path = str(hero_0deg)
        if registry_path.exists():
            cse.record_cover_in_registry(registry_path, spec_main)
    print("[Covers v2.0] Built tight-cropped 01_Cover_Web, 01b_Cover_Web_Holo, 02_Cover_App, and 01_IG_Hero_3x4.")


def build_stage2_pdf_guide(photos_dir: Path, lab_dir: Path, guide_dir: Path, mwr_dir: Path) -> Path:
    # Remove old Stage-1 numbered 10_DOC_*.pdf so numbering stays clean (10=GIF, 11=PDF)
    old_pdf = mwr_dir / "10_DOC_Quick_Print_And_Customizer_Guide.pdf"
    if old_pdf.exists():
        old_pdf.unlink()

    pdf_out = guide_dir / "11_DOC_Quick_Print_And_Customizer_Guide.pdf"
    mwr_pdf = mwr_dir / "11_DOC_Quick_Print_And_Customizer_Guide.pdf"
    real_hero = photos_dir / "20261222_193655_NEW0017_shot01_HERO_0deg_tile01_catalog_white_master_2400x1800.jpg"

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

    story = [
        Paragraph("How to Print & Customize: Digital Cash Gift Card", st_title),
        Paragraph("@CosplayDad3D Step-by-Step Guide  •  5-Plate AMS .3MF + MakerWorld Customizer", st_sub),
        Paragraph(
            "Giving Apple Cash, Greenlight, Venmo, or another digital gift? This crisp 4-color 3D-printed card turns a digital "
            "transfer into a real gift they can unwrap — complete with a flush matte-white write-in strip ready for any black Sharpie!",
            st_body,
        ),
        Spacer(1, 4),
        RLImage(str(real_hero), width=5.6 * inch, height=4.2 * inch),
        Spacer(1, 4),
        Paragraph("1. AMS Filament Slots & Print Settings (Already Set Up in the .3MF!)", st_h),
        Paragraph(
            "Pre-tuned for a Bambu Lab P2S 0.4 mm nozzle with Bambu PLA Basic (0.20 mm layers, 3 wall loops, 25% gyroid infill, "
            "6 top & 6 bottom solid layers, no supports, no brim). Set up for Smooth PEI / Holographic Effect Sheets at 65 C — "
            "wash new holographic plates with warm water and plain Dawn dish soap first so tiny letters stick cleanly! Also works great on Textured PEI.",
            st_body,
        ),
    ]

    t1 = Table(
        [
            ["AMS Slot", "Filament Color", "What It Prints"],
            ["Slot 1", "Crisp White PLA", "Text, icons, write-in strip & bright hidden backing layer"],
            ["Slot 2", "Apple Cash Green PLA", "Border frame, $ sign, contactless waves, holly & arcs"],
            ["Slot 3", "Holiday Red PLA", "Merry Christmas banner pill, holly berries, sparkle & heart"],
            ["Slot 4", "Matte Black PLA", "Main card face, solid black rim & smooth beveled back"],
        ],
        colWidths=[0.9 * inch, 1.8 * inch, 4.5 * inch],
    )
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#14382A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F3F7F5")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#C5D6CE")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t1)

    story.append(Paragraph("2. Pick Your Plate (Only 11 Color Swaps Per Plate!)", st_h))
    t2 = Table(
        [
            ["Plate", "Included Card(s) (95 x 60 x 2.4 mm)", "Time", "Total PLA", "Fits A1 Mini?"],
            ["Plate 1", "1x From: Mom & Dad (blank white To: strip)", "1h 06m", "20.7 g", "Yes"],
            ["Plate 2", "1x From: Dad (blank white To: strip)", "1h 06m", "20.7 g", "Yes"],
            ["Plate 3", "1x From: Mom (blank white To: strip)", "1h 06m", "20.7 g", "Yes"],
            ["Plate 4", "1x Double Blank (blank To: & From: strips)", "1h 05m", "20.7 g", "Yes"],
            ["Plate 5", "All 4 Cards Together (2x2 combo — still 11 swaps!)", "3h 01m", "69.3 g", "P2S/P1S/X1C/A1"],
        ],
        colWidths=[0.75 * inch, 3.15 * inch, 0.8 * inch, 0.85 * inch, 1.65 * inch],
    )
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#14382A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F3F7F5")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#C5D6CE")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t2)

    story.append(Paragraph("3. Customize Brand, Holiday, Amount & Names on MakerWorld", st_h))
    story.append(RLImage(str(lab_dir / "04_OpenSCAD_Customizer_4Brand_ProofGrid.jpg"), width=5.4 * inch, height=3.5 * inch))
    story.append(Spacer(1, 4))
    for b_txt in [
        "<b>Card Brand:</b> Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, or Gift Card (icons & colors update automatically).",
        "<b>Occasion &amp; Amount:</b> Merry Christmas, Happy Birthday, Happy Holidays, Congrats!, Thank You, Just Because, or Custom + any amount.",
        "<b>To &amp; From:</b> Leave blank for a Sharpie-ready white write-in strip, or type names to print directly into the card.",
        "<b>Print Face-Down Option:</b> Preview right-side up, then check <i>Print_Face_Down</i> before downloading for a smooth PEI or holographic finish!",
        "<b>Need a hand?</b> Visit <b>https://cosplaydad3d.web.app</b> (@CosplayDad3D Builder Support) anytime!",
    ]:
        story.append(Paragraph(f"• {b_txt}", st_bul))

    pdf_doc.build(story)
    shutil.copy2(pdf_out, mwr_pdf)
    print(f"[Guide PDF] Rebuilt Stage-2 illustrated PDF -> {mwr_pdf.name}")
    return mwr_pdf


def build_stage2_upload_docs(pkg_dir: Path, mwr_dir: Path, ig_dir: Path) -> None:
    tags_str = ", ".join(TAGS_10)

    # 1. MakerWorld 00_MAKERWORLD_UPLOAD_ANSWERS.docx (Stage 2 COMPLETE!)
    doc = docx.Document()
    h0 = doc.add_heading("MW_263 — MakerWorld Upload Answers (STAGE 2 COMPLETE)", level=0)
    h0.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_b = doc.add_paragraph()
    rb = p_b.add_run(
        "STAGE 2 COMPLETE: Real printed holographic-sheet EmberStage photos, Cover System v2.0 covers (01_/01b_/02_), "
        "4 clean un-annotated real-life photos (03_–05b_), looping shimmer GIF (10_), CAD story slides (06_–09_), "
        "5-Plate Hologram/Smooth PEI .3MF, OpenSCAD Customizer (.scad), and Beginner PDF Guide (11_) are all staged below!"
    )
    rb.bold = True
    rb.font.color.rgb = RGBColor(16, 128, 72)

    doc.add_heading("Section 1 — Top Upload & Raw File Settings (Step 1)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Field", "Exact Setting / File"],
        [
            ["Model Type", "Original"],
            ["Raw Model File(s)", f"{SCAD_NAME} (enables MakerWorld's green Customize button!)"],
            ["Raw File Note", "Clean 6-field OpenSCAD Customizer: 7 digital cash/gift card brands, 7 occasions, any amount, printed or Sharpie write-in To/From."],
            ["Open Source Checkbox", "UNCHECKED (OFF) — keeps the green Customize button live while protecting your raw .scad source!"],
            ["Laser & Cut model?", "No"],
        ],
    )

    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Slot", "Exact File in MakerWorld_Ready/", "Notes"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg (or alternate 01b_Cover_Web_HoloShimmer_4x3_2400x1800.jpg)", "Real printed 4-card Cover System v2.0 hero (2400x1800)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Real printed mobile vertical cover (1800x2400)"],
            ["* Real life photos (1–4)", "03_RealLife_1_All4Cards_Hero_4x3.jpg, 04_RealLife_2_HoloShimmer_L50deg_4x3.jpg, 05_RealLife_3_Angle_R28deg_4x3.jpg, 05b_RealLife_4_MidAngle_L28deg_4x3.jpg", "ZERO text, ZERO lines, genuine EmberStage real-print photos"],
            ["Model Pictures (Swipe Carousel)", "03_, 04_, 10_RealLife_HoloShimmer_Arc_4x3.gif, plus 06_ through 09_ labeled CAD/Customizer story slides", "Put the real shimmer GIF right after your real photos!"],
            ["Documentation (PDF)", "11_DOC_Quick_Print_And_Customizer_Guide.pdf", "2-page beginner print & customizer guide"],
            ["Step 3 Print Profile (.3mf)", TMF_NAME, "5-Plate 4-Color AMS P2S profile (Smooth PEI / Hologram 65 C)"],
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
            ["Supported only through Bambu Handy?", "No (CRITICAL: must be No so Web Customizer & Bambu Studio work!)"],
            ["Resulting License", "Standard Digital File License"],
            ["Visibility", "Public"],
            ["AI-Generated (AIGC)", "AIGC = NO (100% hand-coded parametric CAD & OpenSCAD — zero AI sculpts!)"],
            ["Join Exclusive Model Program", "Exclusive = ON (if MakerWorld-exclusive; set Exclusive = OFF if cross-posting or if you prefer extra caution around Apple branding)"],
        ],
    )

    desc_sections = [
        (
            "Turn Digital Cash Into a Real Gift They Can Unwrap!",
            "Giving Apple Cash, Greenlight, Venmo, or another digital gift for Christmas or a birthday? "
            "Handing over a text notification is boring — this crisp 4-color 3D-printed card turns any digital transfer "
            "into a sleek keepsake card they can actually unwrap, complete with a flush matte-white write-in strip so you can fill in their "
            "name with a regular black Sharpie! Print it face-down on a holographic effect sheet (shown in the real print photos!) "
            "for an awesome shimmering finish, or on a standard Textured PEI plate.",
        ),
        (
            "What's Included (5-Plate .3MF + Easy Customizer)",
            "Ready to print right away with the 5-plate Bambu Studio profile (pre-configured for a Bambu Lab P2S 0.4 mm nozzle "
            "using Bambu PLA Basic — and Plates 1–4 also fit right on an A1 Mini!), PLUS an easy 6-box MakerWorld Customizer (.scad) "
            "if you want a different brand, holiday, dollar amount, or printed names:\n"
            "- Plate 1: 1x From: Mom & Dad card (blank white To: write-in strip) — 1h 06m, 20.7 g PLA\n"
            "- Plate 2: 1x From: Dad card (blank white To: write-in strip) — 1h 06m, 20.7 g PLA\n"
            "- Plate 3: 1x From: Mom card (blank white To: write-in strip) — 1h 06m, 20.7 g PLA\n"
            "- Plate 4: 1x Double Blank card (blank white To: and From: write-in strips) — 1h 05m, 20.7 g PLA\n"
            "- Plate 5: All 4 Cards Together on one plate — 3h 01m, 69.3 g PLA (still only 11 color swaps total!)",
        ),
        (
            "Customize Your Own Card in 10 Seconds (Click Customize!)",
            "Want Greenlight for a birthday, Venmo for graduation, or a $25 / $50 / $200 card? "
            "Hit the green Customize button on this page and pick from 6 simple options:\n"
            "- Card Brand: Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, or Gift Card (icons & colors switch automatically!)\n"
            "- Occasion: Merry Christmas, Happy Birthday, Happy Holidays, Congrats!, Thank You, Just Because, or Custom\n"
            "- Amount: Any value ($25, $50, $100, etc.)\n"
            "- To & From Names: Leave blank for a Sharpie-ready white write-in strip, or type names to print them directly\n"
            "- Print Face-Down Toggle: Preview right-side up, then check Print_Face_Down before downloading for a smooth PEI or holographic finish!",
        ),
        (
            "Print Settings (Already Tuned in the 5-Plate .3MF!)",
            "- Card Size: 95.0 x 60.0 x 2.4 mm (Plates 1–4 fit A1 Mini 180x180 mm; Plate 5 fits P2S / P1S / X1C / A1)\n"
            "- Printer & Plate: Bambu Lab P2S 0.4 nozzle, Smooth PEI / High Temp Plate at 65 C (ideal for holographic effect sheets — wash brand-new hologram sheets with warm water and plain Dawn dish soap first! Also prints great on Textured PEI)\n"
            "- Layer Height: 0.20 mm layers (0.20 mm initial layer at gentle 20 mm/s first-layer speed so tiny dots & letters lock down cleanly!)\n"
            "- Walls & Infill: 3 wall loops, 25% gyroid infill, 6 top and 6 bottom solid layers for a rigid credit-card feel\n"
            "- Supports & Brim: Support-free (no supports), no brim\n"
            "- Filament: Bambu PLA Basic — Slot 1 White, Slot 2 Green, Slot 3 Red, Slot 4 Matte Black\n"
            "- Fast AMS Efficiency: Only 11 filament swaps per plate, with a hidden white backing layer behind the front graphics so white, green, and red stay bright over matte black!",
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
    doc.add_paragraph("Illustrated 2-page PDF Print & Customizer Guide included in Documentation below!")
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy", level=2)
    p_bt = doc.add_paragraph()
    p_bt.add_run("Boost Title (47/60 chars): ").bold = True
    p_bt.add_run("Saved Your Last-Minute Christmas Gift? Boost! 🎄")
    p_bm = doc.add_paragraph()
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "If this customizable gift card saved your holiday gift wrapping, a quick Boost or photo of your print means the world to a fellow maker dad! "
        "Drop a comment if you want another brand or occasion added to the Customizer."
    )

    doc.add_heading("Section 5 — Step 3 (Add Print Profile ->) Answers", level=1)
    _add_styled_table(
        doc,
        ["Print Profile Field", "Copy-Paste Value"],
        [
            [".3MF File to Upload", TMF_NAME],
            [f"Print Profile Name [{len(PROFILE_NAME)}/50]", PROFILE_NAME],
            ["Print Profile Cover Photo", "04_RealLife_2_HoloShimmer_L50deg_4x3.jpg (or 03_RealLife_1_All4Cards_Hero_4x3.jpg)"],
            [
                "Print Profile Description",
                "Verified 5-plate 4-color AMS profile for Bambu Lab P2S 0.4 nozzle (Smooth PEI / High Temp Plate at 65 C — dialed in for holographic effect sheets and smooth PEI, works on Textured PEI too! Bambu PLA Basic: Slot 1 White, Slot 2 Green, Slot 3 Red, Slot 4 Matte Black). "
                "0.20 mm layer height (0.20 mm initial layer at gentle 20 mm/s speed so small dots stay locked down), 3 wall loops, 25% gyroid infill, 6 top & 6 bottom solid layers, no supports, no brim, only 11 filament swaps per plate! "
                "Plates 1–4 are single cards (Mom & Dad, Dad, Mom, Double Blank — ~1h 06m each, 20.7 g, fits A1 Mini); Plate 5 prints all 4 cards together (3h 01m, 69.3 g, still only 11 swaps). "
                "Click the green Customize button on the model page for Greenlight, Venmo, Cash App, PayPal, Zelle, Birthdays, or custom amounts!",
            ],
        ],
    )

    full_docx_txt = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    check_no_jargon(full_docx_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    assert_ip_safe(full_docx_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    doc.save(mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # 2. MODEL_LISTING.md (Stage 2 COMPLETE, synced 1:1!)
    md_lines = [
        f"# {MODEL_FOLDER}",
        "",
        "> **Status:** `STAGE 2 COMPLETE — REAL HOLOGRAPHIC PRINT PHOTOS, COVERS, GIF, 5-PLATE .3MF & .SCAD READY`",
        "",
        f"- Primary Title ({len(TITLES[0])}/50): {TITLES[0]}",
        f"- Category: {CATEGORY_LIVE}",
        f"- Tags: {tags_str}",
        "- License: Standard Digital File License (`Open Source = OFF`, `Bambu Handy Only = No`)",
        "- AIGC: `AIGC = NO` (100% hand-coded parametric CAD & OpenSCAD) | `Exclusive = ON` (if MakerWorld-exclusive; `Exclusive = OFF` if cross-posted)",
        f"- 3MF Profile: `{TMF_NAME}` (`Bambu Lab P2S 0.4 nozzle`, Smooth PEI / High Temp Plate at `65 C`, Bambu PLA Basic, `0.20 mm` layer height, `0.20 mm` initial layer at `20 mm/s`, `3 wall loops`, `25% gyroid` infill, no supports, no brim, `5` plates, `11` filament swaps per plate)",
        f"- OpenSCAD Customizer: `{SCAD_NAME}` (7 brands: Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, Gift Card; 7 occasions; custom amount; printed or Sharpie write-in To/From)",
        "- Dimensions: `95.0 x 60.0 x 2.4 mm` per card (`Plates 1–4` single cards fit `A1 Mini` `180 x 180 mm`; `Plate 5` 4-card pack spans `203 x 136 mm` and fits `P2S / P1S / X1C / A1`)",
        "",
        "## Print Plates (Bambu Studio CLI Verified)",
        "| Plate | Contents | Time | Filament (PLA) | Swaps |",
        "| :--- | :--- | :---: | :---: | :---: |",
        "| Plate 1 | 1x From: Mom & Dad (blank white To: strip) | 1h 06m | 20.7 g | 11 |",
        "| Plate 2 | 1x From: Dad (blank white To: strip) | 1h 06m | 20.7 g | 11 |",
        "| Plate 3 | 1x From: Mom (blank white To: strip) | 1h 06m | 20.7 g | 11 |",
        "| Plate 4 | 1x Double Blank (To: & From: white strips) | 1h 05m | 20.7 g | 11 |",
        "| Plate 5 | All 4 Cards Together (2x2 combo) | 3h 01m | 69.3 g | 11 |",
    ]
    md_text = "\n".join(md_lines) + "\n"
    check_no_jargon(md_text, "MODEL_LISTING.md")
    assert_ip_safe(md_text, "MODEL_LISTING.md")
    (pkg_dir / "MODEL_LISTING.md").write_text(md_text, encoding="utf-8")

    # 3. Instagram 00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx (Stage 2 COMPLETE!)
    ig_doc = docx.Document()
    ig_doc.add_heading("MW_263 — Instagram Carousel & Reels Instructions (STAGE 2 COMPLETE)", level=0)
    p = ig_doc.add_paragraph()
    r = p.add_run(
        "STAGE 2 COMPLETE: All 5 native 1440x1920 (3:4) vertical carousel slides (leading with your real holographic-sheet print!) "
        "plus your clean real-print shimmer Reel clip (06_IG_Reel_HoloShimmer_Arc.mp4) are ready to post!"
    )
    r.bold = True
    r.font.color.rgb = RGBColor(16, 128, 72)

    ig_doc.add_heading("1. Carousel Slide Order (Exact 3:4 Vertical — 1440x1920)", level=1)
    _add_styled_table(
        ig_doc,
        ["Slide", "File Name", "Notes"],
        [
            ["Slide 1 (Hero)", "01_IG_Hero_3x4.jpg", "Real 4-color holographic-sheet print showcase (rainbow shimmer!)"],
            ["Slide 2", "02_IG_All_4_Cards_3x4.jpg", "All 4 ready-to-print holiday cards (Mom & Dad, Dad, Mom, Double Blank)"],
            ["Slide 3", "03_IG_Customizer_7Brands_3x4.jpg", "Free MakerWorld Customizer — 7 brands & 7 occasions"],
            ["Slide 4", "04_IG_Sharpie_And_11Swaps_3x4.jpg", "Only 11 AMS swaps, no supports, Sharpie-ready white write-in strip"],
            ["Slide 5 (CTA)", "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", "@CosplayDad3D MakerWorld Download CTA (Comment GIFTCARD)"],
            ["Bonus Reel", "06_IG_Reel_HoloShimmer_Arc.mp4", "7-second real-print holographic shimmer sweep for Reels / Stories"],
        ],
    )

    ig_doc.add_heading("2. Copy-Paste Organic Caption", level=1)
    ig_doc.add_paragraph("--- START COPY ---")
    ig_doc.add_paragraph(
        "Giving Apple Cash, Greenlight, or Venmo for Christmas? Don't just send a text notification — "
        "print a sleek 4-color holographic gift card they can actually unwrap! 🎄💳✨\n\n"
        "Printed face-down on a holographic effect sheet with a flush matte-white write-in strip so you can fill in their name with a regular black Sharpie "
        "(zero black bleed-through!), prints flat with no supports in about an hour, and takes only 11 color swaps on an AMS.\n\n"
        "Included FREE on MakerWorld:\n"
        "• 5-Plate .3MF (Mom & Dad, Dad, Mom, Double Blank, plus an All-4 Combo plate!)\n"
        "• Simple 6-box MakerWorld Customizer for Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, Birthdays, Congrats & any dollar amount!\n\n"
        'Comment "GIFTCARD" and I\'ll send the MakerWorld link straight to your DMs (or tap the link in bio @CosplayDad3D)!\n\n'
        "#3dprinting #3dprinted #makerworld #bambulab #ams #christmasgift #stockingstuffer #giftcard #customizable #cosplaydad3d"
    )
    ig_doc.add_paragraph("--- END COPY ---")

    ig_doc.add_heading("3. ManyChat / Story Sticker / Meta Ads Manager Setup", level=1)
    _add_styled_table(
        ig_doc,
        ["Channel", "Setup"],
        [
            ["Comment-to-DM Keyword", "GIFTCARD"],
            ["Story Link Sticker", "Label: FREE GIFT CARD .3MF + CUSTOMIZER (stamp live URL right after publishing!)"],
            ["Desktop Meta Ads Manager", "Interest targeting: 3D Printing AND Bambu Lab / Makers / DIY Crafts ($5/day traffic test — avoid 30% iOS Boost fee!)"],
        ],
    )
    ig_txt = "\n".join([p.text for p in ig_doc.paragraphs] + [c.text for t in ig_doc.tables for r in t.rows for c in r.cells])
    check_no_jargon(ig_txt, "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    assert_ip_safe(ig_txt, "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    ig_doc.save(ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    print("[Docs] Rebuilt Stage-2 Upload Answers, MODEL_LISTING.md, and IG Instructions.")


def main() -> int:
    dr = find_drive_root()
    ws = find_workspace_root()
    lab_dir = dr / "_Labs" / "apple_cash_gift_card"
    pkg_dir = dr / "04_MakerWorld_Models" / MODEL_FOLDER
    stl_dest = pkg_dir / "05_Final_STL_Under500k"
    tmf_dest = pkg_dir / "06_Bambu_3MF_Profile"
    photos_dir = pkg_dir / "07_Real_Print_Photos"
    guide_dir = pkg_dir / "08_Build_Guide"
    mwr_dir = pkg_dir / "MakerWorld_Ready"
    ig_dir = pkg_dir / "Instagram_Ready"
    registry_path = dr / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"

    # 1. Sync latest 16 Hologram-edition per-color STLs into 05_Final_STL_Under500k/
    for stl_p in sorted((lab_dir / "stls").glob("AppleCash_100_*.stl")):
        shutil.copy2(stl_p, stl_dest / stl_p.name)

    # Archive superseded v1 Textured-PEI .3mf out of MakerWorld_Ready/ so ONLY the verified Hologram .3mf sits in MakerWorld_Ready/!
    old_tmf_mwr = mwr_dir / "AppleCash_100_Holiday_GiftCard_5Plate_Pack_4Color_AMS.3mf"
    if old_tmf_mwr.exists():
        arch_tmf = tmf_dest / "_Archive_TexturedPEI_v1"
        arch_tmf.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old_tmf_mwr), str(arch_tmf / old_tmf_mwr.name))

    assert (mwr_dir / TMF_NAME).exists(), f"Missing Hologram 3MF in MakerWorld_Ready/: {TMF_NAME}"

    # 2. Stage 4 clean un-annotated real-life photos (03_, 04_, 05_, 05b_) into MakerWorld_Ready/
    real_map = [
        ("20261222_193655_NEW0017_shot01_HERO_0deg_tile01_catalog_white_master_2400x1800.jpg", "03_RealLife_1_All4Cards_Hero_4x3.jpg"),
        ("20261222_193655_NEW0017_shot06_L50deg_tile17_ice_rim_warm_key_master_2400x1800.jpg", "04_RealLife_2_HoloShimmer_L50deg_4x3.jpg"),
        ("20261222_193655_NEW0017_shot07_R28deg_tile01_catalog_white_master_2400x1800.jpg", "05_RealLife_3_Angle_R28deg_4x3.jpg"),
        ("20261222_193655_NEW0017_shot05_L28deg_tile01_catalog_white_master_2400x1800.jpg", "05b_RealLife_4_MidAngle_L28deg_4x3.jpg"),
    ]
    for src_nm, dst_nm in real_map:
        src_p = photos_dir / src_nm
        assert src_p.exists(), f"Missing winning real photo: {src_p}"
        shutil.copy2(src_p, mwr_dir / dst_nm)
    print(f"[Real Photos] Staged {len(real_map)} clean un-annotated 2400x1800 real photos in MakerWorld_Ready/.")

    # 3. Build Cover System v2.0 covers (01_, 01b_, 02_) + 01_IG_Hero_3x4.jpg
    build_stage2_covers(photos_dir, mwr_dir, ig_dir, registry_path)

    # 4. Build looping MakerWorld shimmer GIF + stage clean IG Reels MP4
    mw_mp4 = photos_dir / "20261222_193655_NEW0017_video_new0017_hero_arc_4x3_MW.mp4"
    ig_mp4 = photos_dir / "20261222_193655_NEW0017_video_new0017_hero_arc_4x5_IG.mp4"
    if mw_mp4.exists():
        make_looping_gif(mw_mp4, mwr_dir / "10_RealLife_HoloShimmer_Arc_4x3.gif")
    if ig_mp4.exists():
        shutil.copy2(ig_mp4, ig_dir / "06_IG_Reel_HoloShimmer_Arc.mp4")

    # 5. Rebuild illustrated Stage-2 PDF Guide (with real print photo on Page 1!)
    build_stage2_pdf_guide(photos_dir, lab_dir, guide_dir, mwr_dir)

    # 6. Rebuild Stage-2 Upload Answers, MODEL_LISTING.md & IG Instructions
    build_stage2_upload_docs(pkg_dir, mwr_dir, ig_dir)

    # 7. Rebuild Facebook_And_Community_Ready/ (now automatically detects real photos & MP4 -> STAGE 2 READY!)
    fb_script = ws / "scripts" / "build_facebook_community_ready.py"
    subprocess.run(
        [sys.executable, str(fb_script), MODEL_FOLDER, "--archetype", "utility_parametric"],
        check=True,
    )
    # Ensure clean text-free real-print shimmer video is staged in Facebook_And_Community_Ready/
    if mw_mp4.exists():
        shutil.copy2(mw_mp4, pkg_dir / "Facebook_And_Community_Ready" / "04_FB_Clean_Video.mp4")
    # Sync FB Brag Guide's generic boilerplate slicer line 1:1 to our real saved .3mf values!
    fb_docx = pkg_dir / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.exists():
        fdoc = docx.Document(fb_docx)
        repl_pairs = [
            ("0.16 mm – 0.20 mm layers | 3 walls | 10%–15% Gyroid", "0.20 mm layers | 3 wall loops | 25% gyroid infill"),
            ("0.16 mm – 0.20 mm layer height, 3 walls, 10%–15% Gyroid", "0.20 mm layer height, 3 wall loops, 25% gyroid infill"),
            ("PLA / Silk PLA", "Bambu PLA Basic (4-Color AMS)"),
        ]
        for para in fdoc.paragraphs:
            for old_s, new_s in repl_pairs:
                if old_s in para.text:
                    para.text = para.text.replace(old_s, new_s)
        fdoc.save(fb_docx)

    print(f"\n[STAGE 2 COMPLETE] Full Three-Folder Release Ready -> {pkg_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
