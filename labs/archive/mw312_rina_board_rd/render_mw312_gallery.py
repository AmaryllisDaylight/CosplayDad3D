"""
MW_312 Rina-chan Board — Complete Studio CAD Renders & 2400x1800 Gallery + 1440x1920 IG Slides
==============================================================================================
Uses ONLY `cosplaydad.cad.render` (zero copy-paste Blender plumbing!) to render:
  1. Edition 2 (Low-Tech Magnetic) Exploded Sandwich Assembly (3/4 studio view!)
  2. Edition 2 Complete 10-Part Knolling Board
  3. Edition 1 (8-Inch LCD) Exploded Electronics Assembly (3/4 studio view!)
  4. Edition 1 Complete 14-Part Knolling Board
  5. Edition 2 & Edition 1 Hero Down + 92 deg Flipped-Up Adult Mannequin renders (reused/high-res!)

Then composes clean, explicitly badged `3D CAD PREVIEW` 2400x1800 (4:3) MakerWorld Gallery Slides
+ 1440x1920 (3:4) Stage-1 Instagram Carousel Slides inside:
  G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask\\
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.render import render_stl, render_zone_pbr_batch
from cosplaydad.config import find_drive_root

LAB_DIR = Path(__file__).resolve().parent
E1_DIR = LAB_DIR / "out_8in_lcd"
E2_DIR = LAB_DIR / "out_lowtech"
RENDER_CACHE = LAB_DIR / "renders_mw312"
RENDER_CACHE.mkdir(parents=True, exist_ok=True)

DRIVE = find_drive_root()
MW_DIR = DRIVE / "04_MakerWorld_Models" / "MW_312_LoveLive_Rina_Chan_Board_Cosplay_Mask"
MWR_DIR = MW_DIR / "MakerWorld_Ready"
IG_DIR = MW_DIR / "Instagram_Ready"
THREEMF_DIR = MW_DIR / "06_Bambu_3MF_Profile"
for d in (MWR_DIR, IG_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Cosplay Props Category Accent Color (Cover System v2.0: Electric Cyan #22D3EE)
BG_DARK = (16, 19, 26)
CARD_BG = (24, 29, 40)
ACCENT_CYAN = (34, 211, 238)
ACCENT_PINK = (244, 72, 152)
TEXT_WHITE = (250, 252, 255)
TEXT_SUB = (182, 194, 214)


def _load(p: Path) -> trimesh.Trimesh:
    return trimesh.load(str(p), force="mesh").copy()


def _shift(m: trimesh.Trimesh, dx: float, dy: float, dz: float) -> trimesh.Trimesh:
    c = m.copy()
    c.apply_translation([dx, dy, dz])
    return c


def build_exploded_stls() -> Tuple[Path, Path, Path, Path]:
    """Create crisp exploded assemblies + flat knolling layouts for BOTH editions."""
    # --- 1. Edition 2 (Low-Tech Magnetic) Exploded Assembly ---
    w2 = E2_DIR / "world_parts"
    e2_exp = [
        _shift(_load(w2 / "E2_01_MagBezel_Silver_world.stl"),            0, -95, 0),
        _shift(_load(w2 / "E2_03_Faceplate_Classic_MeshEye_world.stl"),  0, -48, 0),
        _shift(_load(w2 / "E2_02_RearCarrier_White_world.stl"),          0,   0, 0),
        _shift(_load(w2 / "E2_05_VisorArm_Left_world.stl"),            -42,  25, 0),
        _shift(_load(w2 / "E2_06_VisorArm_Right_world.stl"),            42,  25, 0),
        _shift(_load(w2 / "E2_07_Earcup_Left_world.stl"),              -26,  65, 0),
        _shift(_load(w2 / "E2_08_Earcup_Right_world.stl"),              26,  65, 0),
        _shift(_load(w2 / "E2_10_Headband_SlimArch_world.stl"),          0,  65, 48),
    ]
    # Add both Clover Caps exploded slightly outward from Earcups
    b2 = _load(w2 / "E2_09_CloverBadge_single.stl")
    for side in (-1.0, 1.0):
        c = b2.copy()
        c.apply_transform(trimesh.transformations.euler_matrix(0, math.radians(90 * side), 0, "sxyz"))
        c.apply_translation([side * (91.0 + 8.2 + 7.3 + 52.0), 76.0 + 65.0, 60.0])
        e2_exp.append(c)

    p_e2_exp = RENDER_CACHE / "E2_Exploded_Assembly.stl"
    trimesh.util.concatenate(e2_exp).export(str(p_e2_exp))

    # --- 2. Edition 1 (8-Inch LCD) Exploded Electronics Assembly ---
    w1 = E1_DIR / "world_parts"
    e1_exp = [
        _shift(_load(w1 / "E1_01_FrontBezel_Silver_world.stl"),          0, -110, 0),
        _shift(_load(w1 / "E1_02_CornerAccents_Gunmetal_world.stl"),     0, -135, 0),
        _shift(_load(w1 / "mock_glass_world.stl"),                       0,  -55, 0),
        _shift(_load(w1 / "E1_03_RearCradle_Black_world.stl"),           0,    0, 0),
        _shift(_load(w1 / "E1_04_RearPiShroud_Black_world.stl"),         0,   52, 0),
        _shift(_load(w1 / "E1_05_VisorArm_Left_world.stl"),            -48,   30, 0),
        _shift(_load(w1 / "E1_06_VisorArm_Right_WireChannel_world.stl"), 48,  30, 0),
        _shift(_load(w1 / "E1_06b_VisorArm_Right_WireCap_world.stl"),    72,  30, 0),
        _shift(_load(w1 / "E1_07_Earcup_Left_world.stl"),              -30,   80, 0),
        _shift(_load(w1 / "E1_08_Earcup_Right_ControlPod_world.stl"),   30,   80, 0),
        _shift(_load(w1 / "E1_08b_RightPivot_RetainerCap_world.stl"),   72,   80, 0),
        _shift(_load(w1 / "E1_10_Headband_MainArch_world.stl"),          0,   80, 56),
        _shift(_load(w1 / "E1_11_Headband_WireCap_world.stl"),           0,   80, 82),
        _shift(_load(w1 / "E1_12_RearBatteryDock_AnkerA1653_world.stl"), 0,  140, 0),
        _shift(_load(w1 / "mock_anker_world.stl"),                       0,  140, 55),
    ]
    b1 = _load(w1 / "E1_09_CloverBadge_single.stl")
    for side in (-1.0, 1.0):
        c = b1.copy()
        c.apply_transform(trimesh.transformations.euler_matrix(0, math.radians(90 * side), 0, "sxyz"))
        c.apply_translation([side * (91.0 + 8.8 + 8.6 + 60.0), 76.0 + 80.0, 59.5])
        e1_exp.append(c)

    p_e1_exp = RENDER_CACHE / "E1_Exploded_Assembly.stl"
    trimesh.util.concatenate(e1_exp).export(str(p_e1_exp))

    # --- 3. Knolling Flat Grids (standing slightly tilted 72 deg upright so studio camera frames them crisp!) ---
    def _make_knolling(items: List[Tuple[Path, float, float]], out_p: Path) -> Path:
        meshes = []
        for sp, gx, gy in items:
            m = _load(sp)
            # Center in XY, keep flat on Z=0, then shift to grid (gx, gy)
            b = m.bounds
            m.apply_translation([-0.5 * (b[0, 0] + b[1, 0]) + gx, -0.5 * (b[0, 1] + b[1, 1]) + gy, -b[0, 2]])
            meshes.append(m)
        full = trimesh.util.concatenate(meshes)
        # Tilt upright +70 deg around X so front camera sees the whole knolling layout cleanly!
        full.apply_transform(trimesh.transformations.euler_matrix(math.radians(72.0), 0, 0, "sxyz"))
        full.export(str(out_p))
        return out_p

    p_e2_knoll = _make_knolling(
        [
            (E2_DIR / "E2_01_MagBezel_Silver.stl",            -210,  110),
            (E2_DIR / "E2_02_RearCarrier_White.stl",             0,  110),
            (E2_DIR / "E2_03_Faceplate_Classic_MeshEye.stl",   205,  110),
            (E2_DIR / "E2_04_Faceplate_Blank_DIY.stl",        -210, -100),
            (E2_DIR / "E2_10_Headband_SlimArch.stl",             0, -100),
            (E2_DIR / "E2_05_VisorArm_Left.stl",               145,  -95),
            (E2_DIR / "E2_06_VisorArm_Right.stl",              210,  -95),
            (E2_DIR / "E2_07_Earcup_Left.stl",                 350,  110),
            (E2_DIR / "E2_08_Earcup_Right.stl",                350,    5),
            (E2_DIR / "E2_09_CloverBadge_White_Print2x.stl",   350,  -95),
        ],
        RENDER_CACHE / "E2_Knolling_AllParts.stl",
    )

    p_e1_knoll = _make_knolling(
        [
            (E1_DIR / "E1_01_FrontBezel_Silver.stl",          -235,  140),
            (E1_DIR / "E1_03_RearCradle_Black.stl",              0,  140),
            (E1_DIR / "E1_04_RearPiShroud_Black.stl",          220,  140),
            (E1_DIR / "E1_10_Headband_MainArch.stl",          -235,  -45),
            (E1_DIR / "E1_12_RearBatteryDock_AnkerA1653.stl",    0,  -45),
            (E1_DIR / "E1_05_VisorArm_Left.stl",               160,  -45),
            (E1_DIR / "E1_06_VisorArm_Right_WireChannel.stl",  235,  -45),
            (E1_DIR / "E1_07_Earcup_Left.stl",                -240, -185),
            (E1_DIR / "E1_08_Earcup_Right_ControlPod.stl",    -120, -185),
            (E1_DIR / "E1_08b_RightPivot_RetainerCap.stl",     -35, -185),
            (E1_DIR / "E1_09_CloverBadge_White_Print2x.stl",    35, -185),
            (E1_DIR / "E1_11_Headband_WireCap.stl",            195, -185),
        ],
        RENDER_CACHE / "E1_Knolling_AllParts.stl",
    )
    return p_e2_exp, p_e1_exp, p_e2_knoll, p_e1_knoll


def render_all_cad_views(p_e2_exp: Path, p_e1_exp: Path, p_e2_knoll: Path, p_e1_knoll: Path) -> dict[str, Path]:
    """Render all exploded, knolling, and hero mannequin stills using cosplaydad.cad.render."""
    out_files = {
        "e2_exp": RENDER_CACHE / "raw_e2_exploded.png",
        "e1_exp": RENDER_CACHE / "raw_e1_exploded.png",
        "e2_knoll": RENDER_CACHE / "raw_e2_knolling.png",
        "e1_knoll": RENDER_CACHE / "raw_e1_knolling.png",
        "e2_down_34": RENDER_CACHE / "raw_e2_mannequin_down_34.png",
        "e2_up_34": RENDER_CACHE / "raw_e2_mannequin_up_34.png",
        "e1_down_34": RENDER_CACHE / "raw_e1_mannequin_down_34.png",
        "e1_up_34": RENDER_CACHE / "raw_e1_mannequin_up_34.png",
        "e1_side": RENDER_CACHE / "raw_e1_mannequin_side.png",
        "e2_side": RENDER_CACHE / "raw_e2_mannequin_side.png",
    }

    specs = [
        (p_e2_exp,   out_files["e2_exp"],    "clay", 1600, 1200, 36, -38.0, 18.0),
        (p_e1_exp,   out_files["e1_exp"],    "clay", 1600, 1200, 36, -42.0, 18.0),
        (p_e2_knoll, out_files["e2_knoll"],  "clay", 1600, 1200, 32,   0.0,  6.0),
        (p_e1_knoll, out_files["e1_knoll"],  "clay", 1600, 1200, 32,   0.0,  6.0),
        (E2_DIR / "QA_E2_Mannequin_Down.stl",        out_files["e2_down_34"], "clay", 1200, 1200, 36, -24.0, 10.0),
        (E2_DIR / "QA_E2_Mannequin_FlippedUp92.stl", out_files["e2_up_34"],   "clay", 1200, 1200, 36, -28.0, 12.0),
        (E1_DIR / "QA_E1_Mannequin_Down.stl",        out_files["e1_down_34"], "clay", 1200, 1200, 36, -26.0, 10.0),
        (E1_DIR / "QA_E1_Mannequin_FlippedUp92.stl", out_files["e1_up_34"],   "clay", 1200, 1200, 36, -32.0, 12.0),
        (E1_DIR / "QA_E1_Mannequin_Down.stl",        out_files["e1_side"],    "clay", 1200, 1200, 32, -88.0,  4.0),
        (E2_DIR / "QA_E2_Mannequin_Down.stl",        out_files["e2_side"],    "clay", 1200, 1200, 32, -88.0,  4.0),
    ]
    for stl_p, out_p, preset, w, h, smp, az, el in specs:
        render_stl(stl_p, out_p, preset=preset, width=w, height=h, samples=smp, azim_deg=az, elev_deg=el)
    return out_files


def _font(size: int, bold: bool = True):
    try:
        f = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", size)
        try:
            f.set_variation_by_axes([700 if bold else 400, 86])
        except Exception:
            pass
        return f
    except Exception:
        return ImageFont.load_default()


def _fit_paste(canvas: Image.Image, img_path: Path, box: Tuple[int, int, int, int], pad: int = 12):
    x0, y0, x1, y1 = box
    im = Image.open(img_path).convert("RGB")
    bw, bh = (x1 - x0) - 2 * pad, (y1 - y0) - 2 * pad
    sc = min(bw / im.width, bh / im.height)
    nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(rs, (x0 + pad + (bw - nw) // 2, y0 + pad + (bh - nh) // 2))


def _draw_header(d: ImageDraw.ImageDraw, W: int, badge: str, title: str, subtitle: str, accent=ACCENT_CYAN):
    # Top-right explicit "3D CAD PREVIEW" badge (mandatory per MakerWorld Reality Audit!)
    f_b = _font(30, True)
    bb = d.textbbox((0, 0), badge, font=f_b)
    bw = (bb[2] - bb[0]) + 44
    d.rounded_rectangle([W - 88 - bw, 58, W - 88, 114], radius=24, fill=accent)
    d.text((W - 88 - bw + 22, 70), badge, fill=(6, 16, 22), font=f_b)

    f_t = _font(72 if W >= 2000 else 54, True)
    f_s = _font(34 if W >= 2000 else 28, False)
    d.text((88, 56), title, fill=TEXT_WHITE, font=f_t)
    d.text((88, 142 if W >= 2000 else 124), subtitle, fill=accent, font=f_s)


def _draw_footer_pills(d: ImageDraw.ImageDraw, W: int, H: int, pills: List[str], accent=ACCENT_CYAN):
    f_p = _font(28, True)
    gap = 20
    widths = [(d.textbbox((0, 0), t, font=f_p)[2] + 48) for t in pills]
    total_w = sum(widths) + gap * (len(pills) - 1)
    x = (W - total_w) // 2
    y = H - 108
    for t, pw in zip(pills, widths):
        d.rounded_rectangle([x, y, x + pw, y + 54], radius=24, fill=(13, 17, 23), outline=accent, width=3)
        d.text((x + 24, y + 12), t, fill=TEXT_WHITE, font=f_p)
        x += pw + gap


def compose_gallery_slides(raw: dict[str, Path]):
    """Compose all 2400x1800 (4:3) MakerWorld CAD Preview Slides + 1440x1920 (3:4) IG Slides."""
    f_cap = _font(30, True)

    # --- Slide 06: Low-Tech Magnetic Hero (Down + Flipped Up 92 deg + Side) ---
    im = Image.new("RGB", (2400, 1800), BG_DARK)
    d = ImageDraw.Draw(im)
    _draw_header(d, 2400, "3D CAD PREVIEW", "LOW-TECH MAGNETIC QUICK-SWAP EDITION", "Exact Reference Silhouette • Swap 16 Paper or 3D Faces in 1 Second • ~$15 Weekend Build")
    boxes = [
        ((88, 220, 1175, 1640), raw["e2_down_34"], "0° DOWN — SEE-THROUGH MESH EYE SLOTS"),
        ((1225, 220, 2312, 1640), raw["e2_up_34"], "92° FLIP-UP — CLEAR WIG & CROWN ACCESS"),
    ]
    for box, p, cap in boxes:
        d.rounded_rectangle(box, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
        _fit_paste(im, p, (box[0], box[1], box[2], box[3] - 64), pad=18)
        d.text((box[0] + 28, box[3] - 54), cap, fill=ACCENT_CYAN, font=f_cap)
    _draw_footer_pills(d, 2400, 1800, ["6x MAGNETIC SNAP BEZEL", "16 PRINTABLE FACES PDF + DOCX", "ZERO SUPPORTS", "PDF BUILD GUIDE INCLUDED"])
    im.save(MWR_DIR / "06_Gallery_1_LowTech_Hero_And_FlipUp_CAD_4x3.jpg", quality=93)

    # --- Slide 07: Low-Tech Exploded Magnetic Sandwich ---
    im = Image.new("RGB", (2400, 1800), BG_DARK)
    d = ImageDraw.Draw(im)
    _draw_header(d, 2400, "3D CAD PREVIEW", "HOW THE 1-SECOND MAGNETIC SWAP WORKS", "Pop Off Silver Frame • Drop In Printed Cardstock or Rigid Faceplate • Snap Back On!", ACCENT_PINK)
    box = (88, 220, 2312, 1640)
    d.rounded_rectangle(box, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
    _fit_paste(im, raw["e2_exp"], box, pad=24)
    _draw_footer_pills(d, 2400, 1800, ["6x 6x3mm MAGNETS", "BLACK EYE-MESH LEDGE", "FLIP-UP HEADPHONES OR ELASTIC STRAP", "FITS 256mm PLATE"], ACCENT_PINK)
    im.save(MWR_DIR / "07_Gallery_2_LowTech_Exploded_Magnetic_Swap_CAD_4x3.jpg", quality=93)

    # --- Slide 08: Low-Tech Complete 10-Part Layout ---
    im = Image.new("RGB", (2400, 1800), BG_DARK)
    d = ImageDraw.Draw(im)
    _draw_header(d, 2400, "3D CAD PREVIEW", "LOW-TECH EDITION — ALL 10 PRINTABLE PARTS", "Zero Supports • ~214g Bambu PLA Tough • Prints Flat in Strongest Fiber Orientation")
    box = (88, 220, 2312, 1640)
    d.rounded_rectangle(box, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
    _fit_paste(im, raw["e2_knoll"], box, pad=24)
    _draw_footer_pills(d, 2400, 1800, ["MAGNETIC SILVER BEZEL", "REAR EYE-MESH CARRIER", "CLASSIC + BLANK PLATES", "FLIP-UP HEADPHONES"])
    im.save(MWR_DIR / "08_Gallery_3_LowTech_All_Parts_Knolling_CAD_4x3.jpg", quality=93)

    # --- Slide 09: 8-Inch LCD Edition Hero (Down + Flipped Up 92 deg) ---
    im = Image.new("RGB", (2400, 1800), BG_DARK)
    d = ImageDraw.Draw(im)
    _draw_header(d, 2400, "3D CAD PREVIEW", "8-INCH 4:3 IPS LCD ELECTRONIC EDITION", "Zero Black Rim • Raspberry Pi Zero 2 W • Counterbalanced Rear Battery Dock")
    boxes = [
        ((88, 220, 1175, 1640), raw["e1_down_34"], "0° DOWN — ZERO BLACK RIM • 15.8mm NOSE GAP"),
        ((1225, 220, 2312, 1640), raw["e1_up_34"], "92° FLIP-UP — HOLLOW WIRE-SAFE PIVOT + LOCK"),
    ]
    for box, p, cap in boxes:
        d.rounded_rectangle(box, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
        _fit_paste(im, p, (box[0], box[1], box[2], box[3] - 64), pad=18)
        d.text((box[0] + 28, box[3] - 54), cap, fill=ACCENT_CYAN, font=f_cap)
    _draw_footer_pills(d, 2400, 1800, ["8\" 1024x768 IPS LCD", "PI ZERO 2 W PYTHON CODE", "4 EARCUP BUTTONS + WEB UI", "ANKER REAR COUNTERWEIGHT"])
    im.save(MWR_DIR / "09_Gallery_4_8in_LCD_Hero_And_FlipUp_CAD_4x3.jpg", quality=93)

    # --- Slide 10: 8-Inch LCD Exploded Electronics Architecture ---
    im = Image.new("RGB", (2400, 1800), BG_DARK)
    d = ImageDraw.Draw(im)
    _draw_header(d, 2400, "3D CAD PREVIEW", "8-INCH LCD — EXPLODED ELECTRONICS & WIRE ROUTING", "Zero-Kink Hollow Right Pivot • Vented Pi Shroud • Enclosed Wire Channels • Zero Glue Assembly")
    box = (88, 220, 2312, 1640)
    d.rounded_rectangle(box, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
    _fit_paste(im, raw["e1_exp"], box, pad=24)
    _draw_footer_pills(d, 2400, 1800, ["ZERO-BLACK-RIM BEZEL", "VENTED PI ZERO BAY", "BOLTED HOLLOW AXLE CAP", "SNAP-IN WIRE COVERS"])
    im.save(MWR_DIR / "10_Gallery_5_8in_LCD_Exploded_Electronics_CAD_4x3.jpg", quality=93)

    # --- Slide 10b: 8-Inch LCD All 14 Printable Parts Knolling ---
    im = Image.new("RGB", (2400, 1800), BG_DARK)
    d = ImageDraw.Draw(im)
    _draw_header(d, 2400, "3D CAD PREVIEW", "8-INCH LCD EDITION — ALL PRINTABLE PARTS", "Zero Supports • ~356g Bambu PLA Tough • Single-Color-Per-Plate (Zero AMS Required!)")
    box = (88, 220, 2312, 1640)
    d.rounded_rectangle(box, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
    _fit_paste(im, raw["e1_knoll"], box, pad=24)
    _draw_footer_pills(d, 2400, 1800, ["4 WALLS / 25% GYROID", "PLA TOUGH HARDENED", "FITS 256mm PLATE", "FULL BOM + CODE INCLUDED"])
    im.save(MWR_DIR / "10b_Gallery_6_8in_LCD_All_Parts_Knolling_CAD_4x3.jpg", quality=93)

    # --- Slide 11: 16 Included Character Faces Grid ---
    grid_src = LAB_DIR / "lowtech_templates" / "printable_sheets_16" / "Rina_16_Faces_Showcase_Grid_2400x1800.jpg"
    im_g = Image.open(grid_src).convert("RGB")
    im_g.save(MWR_DIR / "11_Gallery_7_16_Character_Faces_Pack_4x3.jpg", quality=93)

    # --- Slide 11b: Audited Bambu Studio Build Plate Layouts (Sliced Horizontally -> Big Razor-Sharp Tiles!) ---
    pa2 = THREEMF_DIR / "MW_312_Rina_LowTech_Magnetic_PLA_Tough_PlateAudit_3D.jpg"
    pa1 = THREEMF_DIR / "MW_312_Rina_8in_LCD_Electronic_PLA_Tough_PlateAudit_3D.jpg"
    if pa2.exists() and pa1.exists():
        def _slice_iso_tiles(strip_path: Path, n_plates: int) -> List[Image.Image]:
            s_im = Image.open(strip_path).convert("RGB")
            sw, sh = s_im.size
            hdr_h = int(sh * 0.022) if n_plates >= 6 else 40
            row_h = (sh - hdr_h) / n_plates
            tiles = []
            for i in range(n_plates):
                y0 = int(hdr_h + i * row_h + row_h * 0.08)
                y1 = int(hdr_h + (i + 1) * row_h - row_h * 0.02)
                # Left half is the 3/4 Isometric plate view!
                tiles.append(s_im.crop((0, y0, sw // 2, y1)))
            return tiles

        im = Image.new("RGB", (2400, 1800), BG_DARK)
        d = ImageDraw.Draw(im)
        _draw_header(d, 2400, "3D CAD PREVIEW", "PRE-PACKED BAMBU STUDIO MULTI-PLATE .3MF PROFILES", "0.20mm Standard • 4 Walls / 25% Gyroid • Zero Supports • Fits 256x256mm Plates")

        # Top Section: Edition 2 (6 plates -> 6 crisp tiles across!)
        b_top = (88, 215, 2312, 740)
        d.rounded_rectangle(b_top, radius=18, fill=CARD_BG, outline=ACCENT_PINK, width=3)
        d.text((116, 230), "EDITION 2: LOW-TECH MAGNETIC QUICK-SWAP (6 SINGLE-COLOR PLATES • ~214g PLA TOUGH)", fill=ACCENT_PINK, font=f_cap)
        t2 = _slice_iso_tiles(pa2, 6)
        tw2, th2 = 344, 420
        for i, tile in enumerate(t2):
            tx = 116 + i * (tw2 + 20)
            ty = 285
            rs = tile.resize((tw2, th2), Image.Resampling.LANCZOS)
            im.paste(rs, (tx, ty))
            d.rounded_rectangle([tx + 8, ty + 8, tx + 132, ty + 46], radius=8, fill=(18, 22, 30))
            d.text((tx + 20, ty + 14), f"PLATE {i+1}", fill=ACCENT_PINK, font=_font(24, True))

        # Bottom Section: Edition 1 (8 plates -> 2 rows x 4 crisp tiles!)
        b_bot = (88, 775, 2312, 1650)
        d.rounded_rectangle(b_bot, radius=18, fill=CARD_BG, outline=ACCENT_CYAN, width=3)
        d.text((116, 790), "EDITION 1: 8-INCH LCD ELECTRONIC EDITION (8 SINGLE-COLOR PLATES • ~356g PLA TOUGH)", fill=ACCENT_CYAN, font=f_cap)
        t1 = _slice_iso_tiles(pa1, 8)
        tw1, th1 = 526, 378
        for i, tile in enumerate(t1):
            r_i, c_i = divmod(i, 4)
            tx = 116 + c_i * (tw1 + 20)
            ty = 842 + r_i * (th1 + 18)
            rs = tile.resize((tw1, th1), Image.Resampling.LANCZOS)
            im.paste(rs, (tx, ty))
            d.rounded_rectangle([tx + 8, ty + 8, tx + 132, ty + 46], radius=8, fill=(18, 22, 30))
            d.text((tx + 20, ty + 14), f"PLATE {i+1}", fill=ACCENT_CYAN, font=_font(24, True))

        _draw_footer_pills(d, 2400, 1800, ["BOTH .3MF PROFILES INCLUDED", "NO AMS REQUIRED", "PLA TOUGH TESTED", "ZERO SUPPORTS"])
        im.save(MWR_DIR / "11b_Gallery_8_Bambu_Build_Plates_CAD_4x3.jpg", quality=93)

    # --- Companion Stage-1 Native 1440x1920 (3:4) Instagram Slides (Holding Slide 01 for Real Photos!) ---
    ig_specs = [
        ("02_IG_LowTech_Magnetic_3x4.jpg", "LOW-TECH MAGNETIC SWAP", "Exact Reference Shape • 16 Faces Included!", raw["e2_down_34"], raw["e2_exp"], ACCENT_PINK),
        ("03_IG_8in_LCD_Electronic_3x4.jpg", "8-INCH LCD ELECTRONIC", "Zero Black Rim • Pi Zero 2 W • Flip-Up!", raw["e1_down_34"], raw["e1_up_34"], ACCENT_CYAN),
        ("04_IG_16_Character_Faces_3x4.jpg", "16 PRINTABLE FACES", "PDF + Editable Word .DOCX + LCD PNGs!", grid_src, raw["e2_up_34"], ACCENT_PINK),
    ]
    for fn, ttl, sub, img_top, img_bot, acc in ig_specs:
        ig = Image.new("RGB", (1440, 1920), BG_DARK)
        di = ImageDraw.Draw(ig)
        _draw_header(di, 1440, "3D CAD PREVIEW", ttl, sub, acc)
        b1 = (72, 210, 1368, 1020)
        b2 = (72, 1055, 1368, 1775)
        di.rounded_rectangle(b1, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
        di.rounded_rectangle(b2, radius=20, fill=CARD_BG, outline=(52, 62, 80), width=3)
        _fit_paste(ig, img_top, b1, pad=18)
        _fit_paste(ig, img_bot, b2, pad=18)
        _draw_footer_pills(di, 1440, 1920, ["@COSPLAYDAD3D", "COSPLAYDAD3D.WEB.APP"], acc)
        ig.save(IG_DIR / fn, quality=93)

    print("Composed ALL 2400x1800 MakerWorld CAD Preview Slides & 1440x1920 IG Slides!")


def main():
    p_e2_exp, p_e1_exp, p_e2_knoll, p_e1_knoll = build_exploded_stls()
    raw = render_all_cad_views(p_e2_exp, p_e1_exp, p_e2_knoll, p_e1_knoll)
    compose_gallery_slides(raw)


if __name__ == "__main__":
    main()
