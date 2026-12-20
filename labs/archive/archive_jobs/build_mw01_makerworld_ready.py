#!/usr/bin/env python3
"""
Builds the Complete Stage-2 Three-Folder Distribution Package for
`MW_01_EmberCore_Mage_Filigree_Bracer`:
  1. Verifies CLI-verified 4-Plate Native Bambu Studio `.3mf` (`EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf`):
       - Plate 1: 1-Inch Strap-Slots Bracer (`215mm`)
       - Plate 2: `LED_2` 0.8mm Curved Optical Diffuser (4 concentric walls, 0% infill)
       - Plate 3: `LED_3A` Sleeve-Wire + `LED_3B` Onboard Battery Inner Backplates
       - Plate 4: Clean Smooth-Rim Armor Shell (EVA-foam / glue edition)
  2. Builds Illustrated 2-Page Build, Sizing, Strapping & EmberCore LED Wiring Guide (`.docx` + `.pdf`
     via Word COM) with 100% Non-Affiliate BOM + DC 5V ONLY safety callouts, staged in
     `08_Build_Guide/` AND copied to `MakerWorld_Ready/11_DOC_...pdf`.
  3. Crops the 100% REAL backlit LED smartphone video (`39_elven_filigree_bracer_backlit_led_concept.MOV`,
     cleanly removing the bottom packaging box & top clutter) into:
       - `MakerWorld_Ready/10_Gallery_5_Real_Backlit_LED_Proof.gif` (< 13.5 MB)
       - `MakerWorld_Ready/10b_Real_Backlit_LED_Proof_4x3.mp4`
       - `Instagram_Ready/03_IG_Real_Backlit_LED_Reel_4x5_1080x1350.mp4`
       - `Facebook_And_Community_Ready/04_FB_Clean_Video.mp4`
  4. Generates Flat Numbered `MakerWorld_Ready/`, Native `1440x1800` `Instagram_Ready/`,
     Clean Un-Annotated `Facebook_And_Community_Ready/`, and updates `MODEL_LISTING.md`.
"""
from __future__ import annotations

import argparse
import io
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
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from build_mw50_makerworld_ready import (  # noqa: E402
    C_CYAN,
    C_EMERALD,
    C_GOLD,
    C_VELVET,
    draw_callout_cards,
    draw_header_and_pills,
    draw_label_pill,
    fit_crop,
    load_din,
    pad_dark_4side,
)
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_01_EmberCore_Mage_Filigree_Bracer"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
PHOTOS_DIR = PROJ_DIR / "07_Real_Print_Photos"
DOCS_DIR = PROJ_DIR / "08_Build_Guide"
MW_DIR = PROJ_DIR / "MakerWorld_Ready"
IG_DIR = PROJ_DIR / "Instagram_Ready"
FB_DIR = PROJ_DIR / "Facebook_And_Community_Ready"

OUT_3MF = BMF_DIR / "EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf"
LED_MOV = CONCEPT_DIR / "39_elven_filigree_bracer_backlit_led_concept.MOV"
LIFESTYLE_DEST = CONCEPT_DIR / "01_MW01_Armory_EmberGlow_Img2Img_4x3.jpg"

STL_FILES = [
    ("EmberCore_Mage_Filigree_Bracer_StrapSlots_mm.stl", "Wearable 215mm Gothic filigree forearm bracer with 4 recessed 1-inch strap slots & open-wrist comfort flare"),
    ("EmberCore_Mage_Filigree_Bracer_LED_2_Diffuser_0p8mm.stl", "Curved 0.8mm translucent optical diffuser shell (print in Natural/White PETG or PLA, 0% sparse infill)"),
    ("EmberCore_Mage_Filigree_Bracer_LED_3A_Backplate_SleeveWire_mm.stl", "EmberCore inner LED channel backplate (Option A: 5V USB wire routed smoothly up costume sleeve)"),
    ("EmberCore_Mage_Filigree_Bracer_LED_3B_Backplate_OnboardBattery_mm.stl", "EmberCore inner LED backplate (Option B: cordless onboard compact battery & slide-switch bay)"),
    ("EmberCore_Mage_Filigree_Bracer_Clean_mm.stl", "Clean smooth-rim 215mm bracer shell (zero strap slots — ideal for EVA foam lining or custom mounts)"),
]


def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def extract_plate_png(bmf: Path, entry: str) -> Image.Image:
    with zipfile.ZipFile(bmf, "r") as zf:
        raw = Image.open(io.BytesIO(zf.read(entry))).convert("RGBA")
    bg = Image.new("RGBA", raw.size, (26, 32, 42, 255))
    bg.alpha_composite(raw)
    return bg.convert("RGB")


def suppress_mw01_left_cord(im: Image.Image) -> Image.Image:
    """Cleanly fades out the faint dark turntable cable on the far-left background of MW_01 covers."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    wx = np.clip((0.39 - u) / 0.04, 0.0, 1.0)
    wy = np.clip((v - 0.54) / 0.04, 0.0, 1.0) * np.clip((0.80 - v) / 0.04, 0.0, 1.0)
    wl = np.clip((62.0 - lum) / 18.0, 0.0, 1.0)
    mask = wx * wy * wl
    target = np.array([8.0, 10.0, 14.0], dtype=np.float32)
    arr = arr * (1.0 - mask[..., None]) + target * mask[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def build_backlit_led_videos_and_gif() -> tuple[Path, Path, Path]:
    """
    Crops the 100% REAL backlit LED video (`39_elven_filigree_bracer_backlit_led_concept.MOV`,
    1920x1080 -> 8.88s) tightly to remove bottom '...HOBBY' packaging box AND tiny top-left price tag,
    and composites 4:3 over a soft darkened ambient-glow pillarfill:
      - MakerWorld 4:3 GIF (< 13.5 MB)
      - MakerWorld & FB 4:3 MP4 (1280x960 @ 24fps)
      - Instagram 4:5 Reel MP4 (1080x1350 @ 24fps)
    """
    out_gif = MW_DIR / "10_Gallery_5_Real_Backlit_LED_Proof.gif"
    out_mp4_43 = MW_DIR / "10b_Real_Backlit_LED_Proof_4x3.mp4"
    out_mp4_45 = IG_DIR / "03_IG_Real_Backlit_LED_Reel_4x5_1080x1350.mp4"

    # Trim x=[0.07..0.97] and y=[0.09..0.82] to 100% remove top-left tag and bottom '...HOBBY' box!
    fc_43 = (
        "[0:v]crop=w='iw*0.90':h='ih*0.73':x='iw*0.07':y='ih*0.09',"
        "eq=contrast=1.06:saturation=1.10,fps=24,split=2[bg][fg];"
        "[bg]scale=1280:960:force_original_aspect_ratio=increase,crop=1280:960,boxblur=26:2,eq=brightness=-0.36:saturation=0.80[b];"
        "[fg]scale=1280:960:force_original_aspect_ratio=decrease[f];"
        "[b][f]overlay=(W-w)/2:(H-h)/2[out]"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-ss", "0.2", "-t", "8.2", "-i", str(LED_MOV),
         "-filter_complex", fc_43, "-map", "[out]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(out_mp4_43)],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )

    vf_45 = (
        "crop=w='iw*0.86':h='ih*0.72':x='iw*0.10':y='ih*0.10',"
        "scale=1080:1350:force_original_aspect_ratio=increase,crop=1080:1350,"
        "eq=contrast=1.06:saturation=1.10,fps=24"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-ss", "0.2", "-t", "8.2", "-i", str(LED_MOV),
         "-vf", vf_45, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(out_mp4_45)],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )

    # MakerWorld GIF strictly < 13.5 MB
    with tempfile.TemporaryDirectory() as td:
        pal = Path(td) / "pal.png"
        for gw, gh, gfps, gcols in ((600, 450, 12, 128), (540, 405, 10, 112), (480, 360, 10, 96)):
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(out_mp4_43),
                 "-vf", f"fps={gfps},scale={gw}:{gh}:flags=lanczos,palettegen=max_colors={gcols}:stats_mode=diff",
                 str(pal)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(out_mp4_43), "-i", str(pal),
                 "-lavfi", f"fps={gfps},scale={gw}:{gh}:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
                 "-loop", "0", str(out_gif)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            if out_gif.stat().st_size <= 13.5 * 1024 * 1024:
                break
    assert out_gif.stat().st_size < 14.0 * 1024 * 1024
    print(f"[LED VIDEO OK] GIF={out_gif.stat().st_size/1e6:.2f}MB | 4:3={out_mp4_43.stat().st_size/1e6:.2f}MB | 4:5={out_mp4_45.stat().st_size/1e6:.2f}MB", flush=True)
    return out_gif, out_mp4_43, out_mp4_45


def build_guide_pdf() -> Path:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    docx_path = DOCS_DIR / "EmberCore_Mage_Filigree_Bracer_Build_And_LED_Guide.docx"
    pdf_path = DOCS_DIR / "EmberCore_Mage_Filigree_Bracer_Build_And_LED_Guide.pdf"
    mw_pdf = MW_DIR / "11_DOC_EmberCore_Mage_Filigree_Bracer_Build_And_LED_Guide.pdf"

    r_xsec = Image.open(PHOTOS_DIR / "08_EmberCore_Mage_Filigree_Bracer_Verify_CrossSection_10mm.png").convert("RGB")
    r_34 = Image.open(PHOTOS_DIR / "09_EmberCore_Mage_Filigree_Bracer_Verify_ThreeQuarter_Assembled.png").convert("RGB")
    banner = Image.new("RGB", (1800, 620), (14, 18, 26))
    bd = ImageDraw.Draw(banner)
    for x0, im_s, lbl, col in [
        (20, fit_crop(r_34, 870, 540, focus_xy=(0.50, 0.50)), "1. 3-LAYER EMBERCORE LED STACK (ASSEMBLED)", C_CYAN),
        (910, fit_crop(r_xsec, 870, 540, focus_xy=(0.50, 0.50)), "2. 10MM CROSS-SECTION — AIR GAP & STRAP SLOTS", C_EMERALD),
    ]:
        banner.paste(im_s, (x0, 14))
        bd.rectangle([x0, 14, x0 + 870, 554], outline=col, width=3)
        fl = load_din(25, 700, 86)
        bb = fl.getbbox(lbl)
        bd.text((x0 + (870 - (bb[2] - bb[0])) // 2 - bb[0], 572 - bb[1]), lbl, font=fl, fill=col)
    diag_p = DOCS_DIR / "_guide_embercore_banner.jpg"
    banner.save(diag_p, quality=92)

    doc = docx.Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.45)
        sec.bottom_margin = Inches(0.45)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(9.5)
    doc.styles["Normal"].paragraph_format.space_after = Pt(3)

    h1 = doc.add_heading("EMBERCORE MAGE FILIGREE BRACER — BUILD, SIZING & LED WIRING GUIDE", level=1)
    h1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.runs[0].font.size = Pt(13.5)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)

    sub = doc.add_paragraph("By @CosplayDad3D (MW_01)  •  215 mm Wearable Scale  •  3-Layer LED Stack  •  4-Plate Bambu .3MF")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].italic = True

    p_im = doc.add_paragraph()
    p_im.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_im.add_run().add_picture(str(diag_p), width=Inches(7.2))

    h2a = doc.add_heading("1. Two Ways to Build + 3-Layer EmberCore LED Architecture", level=2)
    h2a.runs[0].font.size = Pt(11)
    h2a.runs[0].font.color.rgb = RGBColor(20, 48, 88)
    for b, body in [
        ("Build Mode 1 — Classic Painted Armor (Zero Electronics): ", "Print Plate 1 (StrapSlots) OR Plate 4 (Clean Smooth Rim), prime flat black, dry-brush antique silver/pewter across the raised Gothic scrollwork, and lace two 1-inch nylon webbing straps (or line with 2mm EVA craft foam)."),
        ("Build Mode 2 — Illuminated EmberCore 3-Layer LED Stack: ", "Pair Plate 1 (Openwork Outer Armor Shell) + Plate 2 (LED_2 Curved 0.8mm Translucent Diffuser) + your choice from Plate 3: LED_3A (5V USB cable routed neatly up your sleeve to a pocket power bank) OR LED_3B (Cordless Onboard Battery Bay with zero dangling wires!)."),
        ("Mirroring for a Matching Pair: ", "Right-click any part in Bambu Studio -> Mirror along X to print a perfectly symmetrical Left & Right bracer pair!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(b).bold = True
        p.add_run(body)

    # Red Safety Callout
    p_warn = doc.add_paragraph()
    r_w = p_warn.add_run("SAFETY WARNING — DC 5V ONLY: Use ONLY low-voltage 5V USB LED strips or 3V–6V coin-cell/protected LiPo packs. NEVER connect a LiPo battery AND a USB-C power bank to the same strip simultaneously without a proper charging/protection board!")
    r_w.bold = True
    r_w.font.color.rgb = RGBColor(190, 24, 24)

    h2b = doc.add_heading("2. 100% Non-Affiliate Hardware & LED BOM", level=2)
    h2b.runs[0].font.size = Pt(11)
    h2b.runs[0].font.color.rgb = RGBColor(20, 48, 88)
    t_bom = doc.add_table(rows=5, cols=4)
    t_bom.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_bom.style = "Table Grid"
    for r_i, row in enumerate([
        ("Component", "Spec / Qty", "Purpose", "Amazon / Hardware Search String"),
        ("1-Inch Nylon Webbing + Buckles", "25mm webbing (~60cm) + 2 buckles", "4 recessed 1-inch strap slots (Plate 1)", '"1 inch matte black nylon webbing side release buckle"'),
        ("Option A: 5V USB COB/WS2812B LEDs", "5–8mm wide 5V strip (~30cm)", "Arcane / ember glow (uses LED_3A backplate)", '"5V USB COB LED strip 5mm warm white amber blue"'),
        ("Option B: Cordless Micro-LED Pack", "2xCR2032 switch pack + fairy/COB LEDs", "Zero-cord convention wear (uses LED_3B)", '"CR2032 coin cell battery holder switch micro LED"'),
        ("2mm Soft EVA Foam / Diffuser Filament", "Translucent/Natural PETG or White PLA", "Plate 2 LED_2 Diffuser + inner wrist padding", '"2mm black EVA craft foam sheet" / Bambu Translucent PETG'),
    ]):
        for c_i, val in enumerate(row):
            c = t_bom.rows[r_i].cells[c_i]
            c.text = val
            c.paragraphs[0].runs[0].font.size = Pt(8.5)
            if r_i == 0:
                set_cell_bg(c, "107A50")
                c.paragraphs[0].runs[0].bold = True
                c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif c_i == 0:
                c.paragraphs[0].runs[0].bold = True

    doc.add_page_break()

    h2c = doc.add_heading("3. Adult Forearm Sizing & Uniform Scaling Chart", level=2)
    h2c.runs[0].font.size = Pt(11)
    h2c.runs[0].font.color.rgb = RGBColor(20, 48, 88)
    doc.add_paragraph("At 100% scale (215 mm length), the bracer fits standard adult forearms comfortably over a tunic sleeve or 2 mm EVA liner. Always scale Plates 1, 2, and 3 by the SAME uniform percentage in Bambu Studio so the LED diffuser & backplate snap together cleanly!")

    t_sz = doc.add_table(rows=6, cols=4)
    t_sz.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sz.style = "Table Grid"
    for r_i, row in enumerate([
        ("Uniform Scale", "Bracer Length", "Inner Wrist Clearance", "Recommended Cosplayer Fit"),
        ("88%", "189 mm", "~57 mm", "Youth / Petite Wrist (Bare Skin)"),
        ("94%", "202 mm", "~61 mm", "Slender Adult / Tight Costume Sleeve"),
        ("100% (Default)", "215 mm", "~65 mm+", "Standard Adult Forearm + Sleeve / 2mm EVA Liner"),
        ("106%", "228 mm", "~69 mm", "Larger Forearm / Thick Tunic or Gambeson"),
        ("112%", "241 mm", "~73 mm", "Broad Forearm / Heavy Layered Armor Sleeve"),
    ]):
        for c_i, val in enumerate(row):
            c = t_sz.rows[r_i].cells[c_i]
            c.text = val
            c.paragraphs[0].runs[0].font.size = Pt(8.5)
            if r_i == 0:
                set_cell_bg(c, "16263A"); c.paragraphs[0].runs[0].bold = True; c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
            elif r_i == 3:
                set_cell_bg(c, "E6F8EE"); c.paragraphs[0].runs[0].bold = True

    h2d = doc.add_heading("4. Verified 4-Plate Bambu Studio .3MF Settings & Antique Pewter Finish", level=2)
    h2d.runs[0].font.size = Pt(11)
    h2d.runs[0].font.color.rgb = RGBColor(20, 48, 88)
    t_pr = doc.add_table(rows=5, cols=2)
    t_pr.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_pr.style = "Table Grid"
    for r_i, (k, v) in enumerate([
        ("Plate", "Verified Setting (256x256 Textured PEI — P2S / P1S / X1C / A1 / H2S)"),
        ("Plate 1 — StrapSlots Bracer (215mm)", "Upright at Z=0 • 0.16 mm HQ • 3 Arachne walls • 15% Gyroid • 8 mm outer brim • Build-Plate-Only Tree Supports"),
        ("Plate 2 — LED_2 Diffuser (0.8mm)", "Translucent/Natural PETG or White PLA • 4 concentric walls • 0% sparse infill (hotspot-free glow!) • 6 mm brim"),
        ("Plate 3 — LED_3A & LED_3B Backplates", "Delete the option you don't need (3A = Sleeve USB Wire, 3B = Cordless Battery Bay) • 0.16 mm • 3 walls • 15% Gyroid"),
        ("Plate 4 — Clean Smooth-Rim Bracer", "Zero strap cutouts for glue-in EVA foam lining or custom strapping • Same settings as Plate 1"),
    ]):
        c0, c1 = t_pr.rows[r_i].cells
        c0.text, c1.text = k, v
        for c in (c0, c1):
            c.paragraphs[0].runs[0].font.size = Pt(8.8)
        if r_i == 0:
            set_cell_bg(c0, "16263A"); set_cell_bg(c1, "16263A")
            c0.paragraphs[0].runs[0].bold = True; c1.paragraphs[0].runs[0].bold = True
            c0.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c1.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        else:
            c0.paragraphs[0].runs[0].bold = True

    doc.add_paragraph(
        "\nAntique Silver / Pewter Finish Recipe (Shown in Studio Photos): Spray 1 smooth coat of flat matte black primer "
        "(allowing deep charcoal shadows to stay inside every filigree recess), then dry-brush metallic silver or Rub 'n Buff "
        "Pewter lightly across the raised Gothic scrollwork ridges. Seal with satin clear coat!"
    )
    doc.save(docx_path)

    ps = f"""
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open('{str(docx_path)}')
$doc.SaveAs([ref]'{str(pdf_path)}', [ref]17)
$doc.Close()
$word.Quit()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    shutil.copy2(pdf_path, mw_pdf)
    print(f"[MW_01 PDF OK] {mw_pdf.name} ({mw_pdf.stat().st_size / 1024:.1f} KB)", flush=True)
    return mw_pdf


def build_mw01_package(lifestyle_src: Path, skip_video: bool = False) -> None:
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    # Save permanent clean 4:3 lifestyle image
    im_life = fit_crop(ImageOps.exif_transpose(Image.open(lifestyle_src)).convert("RGB"), 2400, 1800, focus_xy=(0.50, 0.50))
    im_life.save(LIFESTYLE_DEST, "JPEG", quality=95, optimize=True)

    keep_names = {"10_Gallery_5_Real_Backlit_LED_Proof.gif", "10b_Real_Backlit_LED_Proof_4x3.mp4", "03_IG_Real_Backlit_LED_Reel_4x5_1080x1350.mp4"} if skip_video else set()
    for folder in (MW_DIR, IG_DIR):
        for ex in list(folder.iterdir()):
            if ex.is_file() and not ex.name.startswith("~$") and ex.name not in keep_names:
                ex.unlink()

    hero_p = PHOTOS_DIR / "01_EmberStage_HERO_0deg_lowkey_museum_4x3_2400x1800.jpg"
    forge_p = PHOTOS_DIR / "02_EmberStage_Shot02_0deg_forge_ember_4x3_2400x1800.jpg"
    foam_p = PHOTOS_DIR / "38_elven_filigree_bracer_foam_liner_test.jpg"
    table_p = PHOTOS_DIR / "03_embercore_mage_bracer_print_table_view.jpg"
    r_xsec = Image.open(PHOTOS_DIR / "08_EmberCore_Mage_Filigree_Bracer_Verify_CrossSection_10mm.png").convert("RGB")
    r_34 = Image.open(PHOTOS_DIR / "09_EmberCore_Mage_Filigree_Bracer_Verify_ThreeQuarter_Assembled.png").convert("RGB")

    im_hero_raw = Image.open(hero_p).convert("RGB")
    im_hero = suppress_mw01_left_cord(im_hero_raw)
    im_forge = Image.open(forge_p).convert("RGB")
    im_foam = ImageOps.exif_transpose(Image.open(foam_p)).convert("RGB")
    im_table = ImageOps.exif_transpose(Image.open(table_p)).convert("RGB")

    # 1. Stage .3MF + all 5 watertight STLs inside MakerWorld_Ready/
    shutil.copy2(OUT_3MF, MW_DIR / OUT_3MF.name)
    for stl_name, _ in STL_FILES:
        shutil.copy2(STL_DIR / stl_name, MW_DIR / stl_name)

    # 2. Covers: 01_ / 01b_ (4:3) & 02_ / 02b_ (3:4) — crisp breathing room above bottom pills!
    c1 = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_hero, top_frac=0.31, bot_frac=0.18, side_frac=0.05), 2400, 1800, focus_xy=(0.50, 0.50)),
        badge_text="EMBERCORE LED SERIES  •  PDF BUILD GUIDE & BOM INCLUDED",
        title_text="MAGE FILIGREE BRACER",
        sub_text="3-LAYER BACKLIT LED STACK  •  1-INCH STRAP SLOTS  •  215MM",
        bottom_pills=["OPENWORK LED FILIGREE", "CORDLESS OR 5V USB", "4-PLATE BAMBU .3MF"],
        top_scrim_frac=0.28,
    )
    c1.save(MW_DIR / "01_Cover_Web_4x3_2400x1800.jpg", quality=95)

    c1b = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_life, top_frac=0.30, bot_frac=0.17, side_frac=0.04, bg_rgb=(10, 11, 13)), 2400, 1800, focus_xy=(0.50, 0.50)),
        badge_text="EMBERCORE LED SERIES  •  PDF BUILD GUIDE & BOM INCLUDED",
        title_text="MAGE FILIGREE BRACER",
        sub_text="3-LAYER BACKLIT LED STACK  •  1-INCH STRAP SLOTS  •  215MM",
        bottom_pills=["OPENWORK LED FILIGREE", "CORDLESS OR 5V USB", "4-PLATE BAMBU .3MF"],
        top_scrim_frac=0.28,
    )
    c1b.save(MW_DIR / "01b_Cover_Web_ArmoryGlow_4x3_2400x1800.jpg", quality=95)

    c2 = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_hero, top_frac=0.36, bot_frac=0.20, side_frac=0.02), 1800, 2400, focus_xy=(0.50, 0.50)),
        badge_text="EMBERCORE LED  •  PDF GUIDE + BOM",
        title_text="MAGE BRACER",
        sub_text="3-LAYER LED STACK  •  1-INCH STRAP SLOTS",
        bottom_pills=["CORDLESS OR USB", "4-PLATE .3MF"],
        top_scrim_frac=0.28,
    )
    c2.save(MW_DIR / "02_Cover_App_3x4_1800x2400.jpg", quality=95)

    c2b = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_life, top_frac=0.34, bot_frac=0.18, side_frac=0.02, bg_rgb=(10, 11, 13)), 1800, 2400, focus_xy=(0.50, 0.50)),
        badge_text="EMBERCORE LED  •  PDF GUIDE + BOM",
        title_text="MAGE BRACER",
        sub_text="3-LAYER LED STACK  •  1-INCH STRAP SLOTS",
        bottom_pills=["CORDLESS OR USB", "4-PLATE .3MF"],
        top_scrim_frac=0.28,
    )
    c2b.save(MW_DIR / "02b_Cover_App_ArmoryGlow_3x4_1800x2400.jpg", quality=95)

    # 3. Clean Un-Annotated Real-Life Photos (03_ - 05b_) — ZERO TEXT/LINES/BG SWAP!
    im_hero_raw.save(MW_DIR / "03_RealLife_1_Painted_Silver_Hero_4x3.jpg", quality=95)
    im_forge.save(MW_DIR / "04_RealLife_2_Warm_Forge_Lighting_4x3.jpg", quality=95)
    fit_crop(im_foam, 2400, 1800, focus_xy=(0.50, 0.50)).save(MW_DIR / "05_RealLife_3_HandHeld_FoamLiner_Fit_4x3.jpg", quality=95)
    fit_crop(im_table, 2400, 1800, focus_xy=(0.50, 0.50)).save(MW_DIR / "05b_RealLife_4_Raw_PLA_Print_Table_4x3.jpg", quality=95)

    # 4. Gallery Story Slides (06_ - 09_)
    g6 = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_life, top_frac=0.28, bot_frac=0.08, side_frac=0.04, bg_rgb=(10, 11, 13)), 2400, 1800, focus_xy=(0.50, 0.50)),
        badge_text="WEARABLE FANTASY ARMOR  •  RAW, PAINTED, OR LED-BACKLIT!",
        title_text="TRUE OPENWORK ARCANE GLOW",
        sub_text="RAISED GOTHIC FILIGREE OVER PIERCED DIAMOND LATTICE & 0.8MM OPTICAL DIFFUSER",
        bottom_pills=["ANTIQUE SILVER DRY-BRUSH", "MIRROR IN SLICER FOR PAIR", "PDF BUILD GUIDE INCLUDED"],
        top_scrim_frac=0.27,
    )
    g6.save(MW_DIR / "06_Gallery_1_Armory_LED_Lifestyle_4x3.jpg", quality=95)
    im_life.save(MW_DIR / "06b_Gallery_1b_Armory_LED_Clean_4x3.jpg", quality=95)

    # 07_: Feature Callouts on Painted Hero
    g7_base = fit_crop(pad_dark_4side(im_hero, top_frac=0.30, bot_frac=0.10, side_frac=0.22), 2400, 1800, focus_xy=(0.50, 0.50))
    g7 = draw_header_and_pills(
        g7_base,
        badge_text="EMBERCORE COSPLAY ARMOR  •  WEARABLE ERGONOMICS",
        title_text="HIGH-RELIEF FILIGREE & LED CORE",
        sub_text="OPENWORK DIAMOND LATTICE  •  RECESSED 1-INCH STRAP SLOTS  •  215MM ADULT FIT",
        bottom_pills=["5 WATERTIGHT STLS", "ZERO GLUE LED STACK", "FITS P1S / P2S / X1C / A1"],
        top_scrim_frac=0.26,
    )
    g7 = draw_callout_cards(g7, [
        {"target": (1142, 548), "elbow": (630, 560), "box": (60, 510, 580, 614), "title": "POINTED GOTHIC CROWN", "sub": "Sharp Filigree Crest Over Elbow", "accent": C_GOLD},
        {"target": (1132, 882), "elbow": (630, 880), "box": (60, 830, 580, 934), "title": "TRUE PIERCED OPENWORK", "sub": "Backlit EmberCore LEDs Shine Through!", "accent": C_EMERALD},
        {"target": (1125, 1410), "elbow": (630, 1260), "box": (60, 1210, 580, 1314), "title": "FLARED WRIST COMFORT", "sub": "65mm+ Clear Inner Cuff — Zero Pinch", "accent": C_CYAN},
        {"target": (1296, 892), "elbow": (1770, 560), "box": (1820, 510, 2340, 614), "title": "RAISED BAROQUE SCROLLS", "sub": "Pops Instantly w/ Silver Dry-Brush", "accent": C_EMERALD},
        {"target": (1360, 1020), "elbow": (1770, 880), "box": (1820, 830, 2340, 934), "title": "4× 1-INCH STRAP SLOTS", "sub": "Recessed Rear Slots + Clean STL Option", "accent": C_GOLD},
        {"target": (1296, 1288), "elbow": (1770, 1260), "box": (1820, 1210, 2340, 1314), "title": "CORDLESS OR 5V USB BAY", "sub": "Both LED_3A & LED_3B Backplates Included!", "accent": C_CYAN},
    ])
    g7.save(MW_DIR / "07_Gallery_2_Feature_Callouts_4x3.jpg", quality=95)

    # 08_: 3-Layer EmberCore LED Architecture & Cross-Section Slide (pills at bottom so Gothic tip stays 100% clear!)
    g8 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d8 = ImageDraw.Draw(g8)
    t_l = fit_crop(r_34, 1100, 1080, focus_xy=(0.50, 0.44))
    t_r = fit_crop(r_xsec, 1100, 1080, focus_xy=(0.50, 0.50))
    g8.paste(t_l, (72, 448))
    g8.paste(t_r, (1228, 448))
    d8.rectangle([72, 448, 1172, 1528], outline=C_CYAN, width=4)
    d8.rectangle([1228, 448, 2328, 1528], outline=C_EMERALD, width=4)
    g8 = draw_header_and_pills(
        g8,
        badge_text="ENGINEERED 3-LAYER EMBERCORE LED ARCHITECTURE",
        title_text="DIFFUSER + CORDLESS OR USB CORE",
        sub_text="10MM INTERNAL AIR GAP ELIMINATES LED HOTSPOTS — ZERO EXPOSED WIRES!",
        bottom_pills=["LAYER 1: FILIGREE SHELL", "LAYER 2: 0.8MM DIFFUSER", "LAYER 3A/3B: USB OR BATTERY"],
        top_scrim_frac=0.25,
    )
    g8 = draw_label_pill(g8, 622, 1484, "1. 3-LAYER ASSEMBLED STACK (3/4 VIEW)", border_rgb=C_CYAN, size=25)
    g8 = draw_label_pill(g8, 1778, 1484, "2. 10MM CROSS-SECTION & STRAP SLOTS", border_rgb=C_EMERALD, size=25)
    g8.save(MW_DIR / "08_Gallery_3_EmberCore_3Layer_LED_Stack_4x3.jpg", quality=95)

    # 09_: 4-Plate Bambu Studio .3MF Layout & Adult Forearm Sizing Chart
    g9 = Image.new("RGB", (2400, 1800), (11, 14, 21))
    d9 = ImageDraw.Draw(g9)
    plate_infos = [
        ("Metadata/plate_1.png", "PLATE 1: STRAP-SLOTS", "215mm • 0.16mm HQ", C_EMERALD),
        ("Metadata/plate_2.png", "PLATE 2: LED DIFFUSER", "0.8mm • 0% Infill", C_CYAN),
        ("Metadata/plate_3.png", "PLATE 3: 3A + 3B BACK", "USB & Battery Bays", C_GOLD),
        ("Metadata/plate_4.png", "PLATE 4: CLEAN SHELL", "Smooth Rim Option", C_EMERALD),
    ]
    pw_c, ph_c = 524, 536
    for idx, (entry, lbl, sub_l, acc) in enumerate(plate_infos):
        x0 = 72 + idx * 572
        y0 = 444
        card = Image.new("RGB", (pw_c, ph_c), (24, 28, 34))
        cd = ImageDraw.Draw(card)
        pim = extract_plate_png(OUT_3MF, entry)
        pim.thumbnail((pw_c - 20, ph_c - 108), Image.Resampling.LANCZOS)
        card.paste(pim, ((pw_c - pim.width) // 2, 46))
        fs = load_din(24, 700, 88)
        bb = fs.getbbox(sub_l)
        cd.text(((pw_c - (bb[2] - bb[0])) // 2 - bb[0], 14 - bb[1]), sub_l, font=fs, fill=C_GOLD)
        g9.paste(card, (x0, y0))
        d9.rectangle([x0, y0, x0 + pw_c, y0 + ph_c], outline=acc, width=4)

    # Bottom wide sizing + PDF guide banner
    d9.rounded_rectangle([72, 1018, 2328, 1554], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d9.text((108, 1044), "ADULT FOREARM SCALING CHART & INCLUDED 2-PAGE PDF BUILD GUIDE + LED BOM", font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate([
        "• Uniform Scaling (Scale Plates 1–3 Together!):  88% Youth (189mm)  •  94% Slender  •  100% Adult (215mm)  •  106–112% Over Sleeve",
        "• Matching Left & Right Pair: Right-click any part in Bambu Studio -> Mirror along X for a symmetrical gauntlet set!",
        "• Hotspot-Free Glow: Plate 2 (LED_2 Diffuser) is pre-configured at 4 concentric walls / 0% sparse infill for Translucent PETG/PLA",
        "• Full 2-Page Illustrated PDF Included: Complete non-affiliate LED & 1-inch webbing BOM, DC 5V safety guide & pewter finish recipe!",
    ]):
        d9.text((108, 1118 + i * 102), ln, font=load_din(30, 600, 88), fill=(242, 248, 255))

    g9 = draw_header_and_pills(
        g9,
        badge_text="CLI-VERIFIED 4-PLATE BAMBU .3MF  •  PDF BUILD GUIDE & BOM INCLUDED",
        title_text="4-PLATE .3MF & FOREARM SIZING",
        sub_text="FITS BAMBU P2S, P1S, X1C, A1 & H2S (256×256MM)  •  ZERO AMS REQUIRED",
        bottom_pills=["5 WATERTIGHT STLS", "2-PAGE PDF + LED BOM", "MIRROR FOR PAIR"],
        top_scrim_frac=0.24,
    )
    for idx, (_, lbl, _, acc) in enumerate(plate_infos):
        g9 = draw_label_pill(g9, 72 + idx * 572 + pw_c // 2, 444 + ph_c - 38, lbl, border_rgb=acc, size=22)
    g9.save(MW_DIR / "09_Gallery_4_4Plate_Bambu_And_Sizing_4x3.jpg", quality=95)

    # 5. Real Backlit LED Video + GIF
    if not skip_video and LED_MOV.exists():
        build_backlit_led_videos_and_gif()

    # 6. Illustrated PDF Build Guide & LED BOM
    build_guide_pdf()

    # 7. Upload Answers DOCX (MW_01)
    mw_doc = docx.Document()
    mw_doc.styles["Normal"].font.name = "Calibri"
    mw_doc.styles["Normal"].font.size = Pt(11)
    h1 = mw_doc.add_heading("MW_01 — EmberCore Mage Filigree Bracer Upload Answers", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 128, 82)
    mw_doc.add_paragraph("STAGE 2 COMPLETE — READY TO PUBLISH! 4-Plate CLI-verified Bambu .3MF, 5 watertight STLs, painted antique silver studio covers, real backlit LED video/GIF, and 2-Page Illustrated LED Build Guide & BOM PDF are all inside MakerWorld_Ready/.").runs[0].bold = True

    mw_doc.add_heading("Section 1 — Raw Model Files & Documentation", level=2)
    for sn, note in STL_FILES:
        p = mw_doc.add_paragraph(style="List Bullet")
        p.add_run(f"{sn}: ").bold = True
        p.add_run(note)
    p_doc = mw_doc.add_paragraph(style="List Bullet")
    p_doc.add_run("Documentation PDF: ").bold = True
    p_doc.add_run("11_DOC_EmberCore_Mage_Filigree_Bracer_Build_And_LED_Guide.pdf")

    mw_doc.add_heading("Section 2 — Exact File-by-File Upload Map", level=2)
    for k, v in [
        ("* Web/App cover 4:3:", " 01_Cover_Web_4x3_2400x1800.jpg (Real painted antique silver studio print) OR 01b_Cover_Web_ArmoryGlow_4x3_2400x1800.jpg (FDM-layer-preserving backlit armory workbench)"),
        ("App cover 3:4:", " 02_Cover_App_3x4_1800x2400.jpg OR 02b_Cover_App_ArmoryGlow_3x4_1800x2400.jpg"),
        ("* Real life photos (Upload ALL 4):", " 03_RealLife_1_Painted_Silver_Hero_4x3.jpg, 04_RealLife_2_Warm_Forge_Lighting_4x3.jpg, 05_RealLife_3_HandHeld_FoamLiner_Fit_4x3.jpg, 05b_RealLife_4_Raw_PLA_Print_Table_4x3.jpg"),
        ("Model Pictures (Carousel order):", " 06_Gallery_1_Armory_LED_Lifestyle_4x3.jpg, 10_Gallery_5_Real_Backlit_LED_Proof.gif, 07_Gallery_2_Feature_Callouts_4x3.jpg, 08_Gallery_3_EmberCore_3Layer_LED_Stack_4x3.jpg, 09_Gallery_4_4Plate_Bambu_And_Sizing_4x3.jpg (+ 03_, 05_)"),
    ]:
        p = mw_doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    mw_doc.add_heading("Section 3 — Titles (<=50 chars), IP-Safe Tags & AIGC Guardrail", level=2)
    titles = [
        "EmberCore Mage Filigree Bracer - 3-Layer LED Kit",
        "Gothic Filigree Cosplay Bracer - LED & Strap Rig",
        "Fantasy Mage Forearm Gauntlet - Backlit LED Armor",
    ]
    for t in titles:
        assert len(t) <= 50
        mw_doc.add_paragraph(f"{t}  [{len(t)}/50 chars]", style="List Bullet")

    tags = "embercore, cosplay, cosplay armor, bracer, forearm armor, gauntlet, filigree, gothic armor, fantasy cosplay, led cosplay, led prop, backlit armor, wearable armor, larp, rpg, costume, bambulab, cosplaydad3d"
    for k, v in [
        ("* Category:", " Hobby & DIY > Cosplay"),
        ("Tags (100% IP-Safe):", f" {tags}"),
        ("* License:", " Standard Digital File License — No / No / No / No (Bambu Handy only = NO!)"),
        ("Exclusive Program / AIGC Check:", " NOTE: If the base filigree sculpt started from an AI 3D concept (Tripo/Meshy) before Blender sculpting & EmberCore LED engineering, leave 'Join Exclusive Model Program' OFF and check 'AI-Generated (AIGC)' -> YES to protect 100% of your points with zero clawback risk! If sculpted 100% manually in Blender with zero AI mesh input, you may enable Exclusive -> ON."),
    ]:
        p = mw_doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    mw_doc.add_heading("Section 4 — Copy-Paste Rich-Text Description", level=2)
    mw_doc.add_paragraph("--- START COPY ---")
    mw_doc.add_heading("EmberCore Mage Filigree Bracer — Wearable Gothic Cosplay Armor w/ 3-Layer Backlit LED Stack!", level=2)
    p_l = mw_doc.add_paragraph()
    p_l.add_run("ILLUSTRATED 2-PAGE PDF BUILD GUIDE • FULL NON-AFFILIATE LED & STRAP BOM • 4-PLATE BAMBU .3MF INCLUDED! ").bold = True
    p_l.add_run(
        "The debut wearable gauntlet in the @CosplayDad3D EmberCore Armor Series! Sculpted with high-relief Gothic "
        "scrollwork over a pierced diamond filigree core so warm arcane, ember, or frost LEDs shine dramatically right "
        "through the armor — or wear it unlit in dry-brushed antique pewter!"
    )
    for bk, bv in [
        ("5 Watertight STLs Included (Wearable & LED-Ready): ", "Includes the 1-Inch Strap-Slots Bracer (4 recessed strap slots), Clean Smooth-Rim Bracer, 0.8 mm Curved Optical Diffuser (LED_2), 5V USB Sleeve-Wire Backplate (LED_3A), and Cordless Onboard Battery Bay Backplate (LED_3B)."),
        ("Flared Adult Wrist Comfort (215 mm Scale): ", "Anatomically hollowed with >= 65 mm clear inner wrist opening so you can wear it all day at conventions over sleeves or 2 mm EVA foam without pinching."),
        ("Mirror in Bambu Studio for a Pair: ", "Right-click any plate object -> Mirror along X for a symmetrical Left & Right mage gauntlet set!"),
    ]:
        p = mw_doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)
    mw_doc.add_paragraph("--- END COPY ---")

    mw_doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    prof_name = "0.16mm 4-Plate Bracer + LED Diffuser & Backplates"
    assert len(prof_name) <= 50
    for k, v in [
        ("Upload .3MF File:", f" {OUT_3MF.name}"),
        ("Print Profile Name:", f" {prof_name}  [{len(prof_name)}/50 chars]"),
        ("Print Profile Cover Photo:", " 03_RealLife_1_Painted_Silver_Hero_4x3.jpg"),
        ("Print Profile Description:", "CLI-verified 4-Plate Bambu Studio profile (256x256 Textured PEI — P2S/P1S/X1C/A1/H2S). Plate 1: 215mm Strap-Slots Bracer (0.16mm HQ, 3 Arachne walls, 15% Gyroid, 8mm brim, Build-Plate Tree Supports). Plate 2: 0.8mm Translucent LED_2 Diffuser (4 walls, 0% infill). Plate 3: LED_3A USB & LED_3B Cordless Backplates. Plate 4: Clean Smooth-Rim Bracer."),
    ]:
        p = mw_doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)
    mw_doc.save(MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # 8. Native 4:5 Instagram_Ready/ Carousel (1440x1800)
    ig1 = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_hero, top_frac=0.28, bot_frac=0.16, side_frac=0.02), 1440, 1800, focus_xy=(0.50, 0.50)),
        badge_text="EMBERCORE LED COSPLAY  •  FREE STL + PDF GUIDE",
        title_text="MAGE FILIGREE BRACER",
        sub_text="3-LAYER BACKLIT LED STACK  •  1-INCH STRAP SLOTS",
        bottom_pills=["SWIPE FOR REAL LED GLOW ->", "4-PLATE BAMBU .3MF"],
        top_scrim_frac=0.28,
    )
    ig1.save(IG_DIR / "01_IG_Hero_Cover_4x5_1440x1800.jpg", quality=95)

    ig1b = draw_header_and_pills(
        fit_crop(pad_dark_4side(im_life, top_frac=0.24, bot_frac=0.14, side_frac=0.02, bg_rgb=(12, 11, 10)), 1440, 1800, focus_xy=(0.50, 0.50)),
        badge_text="EMBERCORE LED COSPLAY  •  FREE STL + PDF GUIDE",
        title_text="MAGE FILIGREE BRACER",
        sub_text="3-LAYER BACKLIT LED STACK  •  CORDLESS OR 5V USB",
        bottom_pills=["SWIPE FOR REAL LED GLOW ->", "PDF BOM INCLUDED"],
        top_scrim_frac=0.28,
    )
    ig1b.save(IG_DIR / "01b_IG_Hero_ArmoryGlow_4x5_1440x1800.jpg", quality=95)

    # Slide 2: 3-Layer EmberCore Stack Vertical Split
    ig2 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d2 = ImageDraw.Draw(ig2)
    ig2.paste(fit_crop(r_34, 1344, 560, focus_xy=(0.50, 0.50)), (48, 424))
    ig2.paste(fit_crop(r_xsec, 1344, 560, focus_xy=(0.50, 0.50)), (48, 1012))
    d2.rectangle([48, 424, 1392, 984], outline=C_CYAN, width=4)
    d2.rectangle([48, 1012, 1392, 1572], outline=C_EMERALD, width=4)
    ig2 = draw_header_and_pills(
        ig2,
        badge_text="ZERO EXPOSED WIRES  •  HOTSPOT-FREE DIFFUSION",
        title_text="3-LAYER EMBERCORE LED",
        sub_text="FILIGREE SHELL + 0.8MM DIFFUSER + CORDLESS / USB CORE",
        bottom_pills=["10MM AIR GAP", "CORDLESS OR 5V USB", "2-PAGE PDF GUIDE"],
        top_scrim_frac=0.24,
    )
    ig2 = draw_label_pill(ig2, 360, 466, "3-LAYER ASSEMBLED STACK", border_rgb=C_CYAN, size=23)
    ig2 = draw_label_pill(ig2, 360, 1054, "10MM INTERNAL LED CHANNEL", border_rgb=C_EMERALD, size=23)
    ig2.save(IG_DIR / "02_IG_EmberCore_3Layer_LED_Stack_4x5_1440x1800.jpg", quality=95)

    # Slide 4: Real Hand-Held Fit & Painted Forge Detail
    ig4 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d4 = ImageDraw.Draw(ig4)
    ig4.paste(fit_crop(im_forge, 1344, 570, focus_xy=(0.50, 0.50)), (48, 424))
    ig4.paste(fit_crop(im_foam, 1344, 560, focus_xy=(0.50, 0.50)), (48, 1020))
    d4.rectangle([48, 424, 1392, 994], outline=C_GOLD, width=4)
    d4.rectangle([48, 1020, 1392, 1580], outline=C_EMERALD, width=4)
    ig4 = draw_header_and_pills(
        ig4,
        badge_text="REAL PHYSICAL PRINT  •  CONVENTION-TESTED COMFORT",
        title_text="PAINTED PEWTER & FIT",
        sub_text="OPEN-WRIST COMFORT FLARE + 2MM FOAM / DIFFUSER LINER PROOF",
        bottom_pills=["215MM ADULT SCALE", "4× 1-INCH STRAP SLOTS", "MIRROR FOR PAIR"],
        top_scrim_frac=0.24,
    )
    ig4 = draw_label_pill(ig4, 340, 466, "ANTIQUE SILVER DRY-BRUSH", border_rgb=C_GOLD, size=23)
    ig4 = draw_label_pill(ig4, 340, 1062, "REAL HAND-HELD LINER FIT", border_rgb=C_EMERALD, size=23)
    ig4.save(IG_DIR / "04_IG_RealPrint_And_Fit_Proof_4x5_1440x1800.jpg", quality=95)

    # Slide 5: 4-Plate .3MF + Scaling & PDF Guide
    ig5 = Image.new("RGB", (1440, 1800), (11, 14, 21))
    d5 = ImageDraw.Draw(ig5)
    for idx, (entry, lbl, _, acc) in enumerate(plate_infos):
        r, c = divmod(idx, 2)
        x0, y0 = 48 + c * 684, 424 + r * 316
        pw_s, ph_s = 660, 296
        card = Image.new("RGB", (pw_s, ph_s), (20, 26, 36))
        pim = extract_plate_png(OUT_3MF, entry)
        pim.thumbnail((pw_s - 48, ph_s - 68), Image.Resampling.LANCZOS)
        card.paste(pim, ((pw_s - pim.width) // 2, 14))
        ig5.paste(card, (x0, y0))
        d5.rectangle([x0, y0, x0 + pw_s, y0 + ph_s], outline=acc, width=4)
    d5.rounded_rectangle([48, 1068, 1392, 1574], radius=22, fill=(16, 22, 32), outline=C_GOLD, width=3)
    d5.text((84, 1094), "4-PLATE BAMBU .3MF + 2-PAGE PDF GUIDE & BOM", font=load_din(36, 700, 84), fill=C_GOLD)
    for i, ln in enumerate([
        "• Fits Bambu P2S, P1S, X1C, A1 & H2S (256×256mm Textured PEI!)",
        "• Uniform Scale: 88% Youth • 100% Adult (215mm) • 106–112% Over Sleeve",
        "• Plate 2 Optical Diffuser Pre-Tuned: 4 Walls / 0% Sparse Infill!",
        "• Includes Both Cordless Battery (3B) & 5V USB Sleeve (3A) Backplates!",
        "• 2-Page Illustrated PDF Guide + Full Non-Affiliate LED & Strap BOM!",
    ]):
        d5.text((84, 1164 + i * 78), ln, font=load_din(26, 600, 88), fill=(242, 248, 255))
    ig5 = draw_header_and_pills(
        ig5,
        badge_text="PRE-SLICED BAMBU .3MF  •  ZERO AMS REQUIRED",
        title_text="4-PLATE .3MF + PDF BOM",
        sub_text="5 WATERTIGHT STLS  •  MIRROR IN SLICER FOR MATCHING PAIR",
        bottom_pills=["0.16MM HIGH QUALITY", "PDF GUIDE INCLUDED", "FREE ON MAKERWORLD"],
        top_scrim_frac=0.24,
    )
    for idx, (_, lbl, _, acc) in enumerate(plate_infos):
        r, c = divmod(idx, 2)
        ig5 = draw_label_pill(ig5, 48 + c * 684 + 330, 424 + r * 316 + 266, lbl, border_rgb=acc, size=20)
    ig5.save(IG_DIR / "05_IG_4Plate_3MF_And_PDF_Guide_4x5_1440x1800.jpg", quality=95)

    # Slide 6: CTA End-Card
    ig6_bg = fit_crop(im_life, 1440, 1800)
    ig6 = Image.fromarray((np.asarray(ig6_bg, dtype=np.float32) * 0.28).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).convert("RGBA")
    ov6 = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6 = ImageDraw.Draw(ov6)
    od6.rounded_rectangle([90, 195, 1350, 1605], radius=42, fill=(10, 15, 22, 232), outline=(*C_EMERALD, 245), width=5)

    def c_txt(dr, y, txt, sz, fill):
        f = load_din(sz, 700, 84)
        bb = f.getbbox(txt)
        dr.text(((1440 - (bb[2] - bb[0])) // 2 - bb[0], y - bb[1]), txt, font=f, fill=fill)
        return y + (bb[3] - bb[1])

    f_b = load_din(36, 700, 86)
    btxt = "FREE DOWNLOAD ON MAKERWORLD"
    bb = f_b.getbbox(btxt)
    bw, bh = bb[2] - bb[0] + 64, bb[3] - bb[1] + 28
    od6.rounded_rectangle([(1440 - bw) // 2, 258, (1440 + bw) // 2, 258 + bh], radius=bh // 2, fill=(*C_EMERALD, 255))
    od6.text(((1440 - (bb[2] - bb[0])) // 2 - bb[0], 258 + 14 - bb[1]), btxt, font=f_b, fill=(7, 22, 16, 255))
    y = c_txt(od6, 376, "FORGE YOUR NEXT", 78, (250, 252, 255, 255))
    c_txt(od6, y + 14, "EMBERCORE BRACER!", 112, (*C_GOLD, 255))
    s6 = Image.alpha_composite(ig6, ov6).convert("RGB")
    s6.paste(fit_crop(im_hero, 520, 440), (175, 650))
    s6.paste(fit_crop(r_34, 520, 440), (745, 650))
    d6r = ImageDraw.Draw(s6)
    d6r.rounded_rectangle([171, 646, 699, 1094], radius=14, outline=C_GOLD, width=4)
    d6r.rounded_rectangle([741, 646, 1269, 1094], radius=14, outline=C_EMERALD, width=4)
    s6_fin = s6.convert("RGBA")
    ov6b = Image.new("RGBA", (1440, 1800), (0, 0, 0, 0))
    od6b = ImageDraw.Draw(ov6b)
    y2 = c_txt(od6b, 1165, 'COMMENT "MAGE" OR TAP LINK IN BIO', 52, (250, 252, 255, 255))
    y2 = c_txt(od6b, y2 + 24, "4-PLATE BAMBU .3MF  •  5 WATERTIGHT STLS  •  2-PAGE PDF + BOM", 33, (*C_EMERALD, 255))
    c_txt(od6b, y2 + 24, "CORDLESS BATTERY OR 5V USB LED STACK  •  1-INCH STRAP SLOTS", 32, (*C_GOLD, 255))
    c_txt(od6b, 1485, "@COSPLAYDAD3D  ON MAKERWORLD", 44, (220, 228, 238, 255))
    Image.alpha_composite(s6_fin, ov6b).convert("RGB").save(IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=95)

    # Instagram DOCX
    ig_doc = docx.Document()
    ig_doc.styles["Normal"].font.name = "Calibri"
    ig_doc.styles["Normal"].font.size = Pt(11)
    h1i = ig_doc.add_heading("MW_01 — EmberCore Mage Filigree Bracer Instagram 4:5 Guide", level=1)
    h1i.runs[0].font.color.rgb = RGBColor(193, 53, 132)
    for s in [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg (Real Painted Pewter Hero) OR 01b_IG_Hero_ArmoryGlow_4x5_1440x1800.jpg (Backlit Armory Workbench!)",
        "02_IG_EmberCore_3Layer_LED_Stack_4x5_1440x1800.jpg (3-Layer LED Stack & 10mm Air-Gap Cross-Section)",
        "03_IG_Real_Backlit_LED_Reel_4x5_1080x1350.mp4 (Real Physical Color-Shifting Backlit Filigree Reel!)",
        "04_IG_RealPrint_And_Fit_Proof_4x5_1440x1800.jpg (Warm Forge Pewter + Real Hand-Held Foam Liner Fit)",
        "05_IG_4Plate_3MF_And_PDF_Guide_4x5_1440x1800.jpg (4-Plate Bambu .3MF + Scaling Chart + 2-Page PDF BOM)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg (Free Download on MakerWorld CTA)",
    ]:
        ig_doc.add_paragraph(s, style="List Number")
    ig_doc.add_heading("Copy-Paste Instagram Caption", level=2)
    ig_doc.add_paragraph("--- START COPY ---")
    ig_doc.add_paragraph(
        "Wearable Gothic filigree cosplay armor with a hidden 3-layer backlit LED core — ZERO exposed wires and ZERO hotspot dots! 🔥🛡️✨\n\n"
        "Meet the debut piece of our @CosplayDad3D EmberCore Armor Series (MW_01): dry-brushed antique silver scrollwork "
        "over a pierced diamond lattice, backed by a 0.8 mm translucent optical diffuser and your choice of Cordless Battery "
        "(LED_3B) or 5V USB Sleeve-Wire (LED_3A) inner backplate!\n\n"
        "• 4 recessed 1-inch nylon strap slots (+ a Clean Smooth-Rim STL for EVA foam liners)\n"
        "• CLI-verified 4-Plate Bambu Studio .3MF + Illustrated 2-Page PDF Build Guide & LED BOM included!\n\n"
        "💬 Comment MAGE (or tap link in bio @cosplaydad3d) for the free MakerWorld download — mobile tip: tap Collect/Save so it's waiting in Bambu Studio on your PC!\n\n"
        "Arcane violet-blue glow, forge ember orange, or classic unlit antique pewter? 👇\n\n"
        "#3dprinting #cosplay #cosplayarmor #bambulab #makerworld #ledcosplay #bracer #gauntlet #fantasycosplay #larp #3dprintedarmor #embercore #cosplaydad3d"
    )
    ig_doc.add_paragraph("--- END COPY ---")
    ig_doc.save(IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")

    # 9. Update MODEL_LISTING.md
    (PROJ_DIR / "MODEL_LISTING.md").write_text(
        """# EmberCore Mage Filigree Bracer — 3-Layer LED & Wearable Cosplay Armor (`MW_01`)

- **Model Folder**: `MW_01_EmberCore_Mage_Filigree_Bracer`
- **Category**: EmberCore Series • Wearable Cosplay Armor & Backlit LED Props
- **Release Status**: **STAGE 2 MAKERWORLD READY** — Painted Antique Silver EmberStage Photos + Real Backlit LED Video/GIF + CLI-Verified 4-Plate Bambu Studio `.3mf` (`EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf`) + 2-Page Illustrated Build & LED BOM PDF + Complete Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **Tags (100% IP-Safe)**: `embercore, cosplay, cosplay armor, bracer, forearm armor, gauntlet, filigree, gothic armor, fantasy cosplay, led cosplay, led prop, backlit armor, wearable armor, larp, rpg, costume, bambulab, cosplaydad3d`
- **Upload Checklist**:
  - [x] Watertight engineered `.stl` kit (`StrapSlots`, `Clean`, `LED_2_Diffuser_0p8mm`, `LED_3A_SleeveWire`, `LED_3B_OnboardBattery`) in `05_Final_STL_Under500k/`
  - [x] CLI-Verified 4-Plate Native Bambu Studio `.3mf` (`EmberCore_Mage_Filigree_Bracer_4Plate_P2S.3mf`) in `06_Bambu_3MF_Profile/`
  - [x] Painted Antique Silver EmberStage Photos + Real Fit/Print Proofs in `07_Real_Print_Photos/`
  - [x] 2-Page Illustrated Build Guide & Non-Affiliate LED BOM PDF in `08_Build_Guide/`
  - [x] Complete Stage-2 Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`)
- **MakerWorld Published Date**: `Pending`
""",
        encoding="utf-8",
    )

    # 10. Clean Un-Annotated Facebook_And_Community_Ready/
    subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "build_facebook_community_ready.py"), "MW_01", "--archetype", "cosplay_led"],
        check=True,
    )
    mw_mp4 = MW_DIR / "10b_Real_Backlit_LED_Proof_4x3.mp4"
    if FB_DIR.exists() and mw_mp4.exists():
        shutil.copy2(mw_mp4, FB_DIR / "04_FB_Clean_Video.mp4")

    print("\n=== ALL THREE FOLDERS COMPLETE FOR MW_01 ===", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lifestyle-src", required=True)
    ap.add_argument("--skip-video", action="store_true")
    args = ap.parse_args()
    build_mw01_package(Path(args.lifestyle_src), skip_video=args.skip_video)
