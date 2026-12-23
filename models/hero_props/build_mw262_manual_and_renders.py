#!/usr/bin/env python3
"""
MW_262 — Studio Renders, Visual How-To Diagrams, Illustrated Word (.docx) & PDF (.pdf) Manual
=============================================================================================
Generates customer-ready, 100% plain-English ("Kitchen Table Dad" voice per
`BUILD_GUIDE_WRITING_PLAYBOOK.md`) illustrated documentation and studio imagery for `MW_262`:

  1. Blender 5.2 Cycles Studio Hero Render (`02_Paint_And_Finish_Concepts/MW_262_Hero_TwoTools_Studio.jpg`)
  2. Clean Color Vector Diagrams (2x-oversampled antialiased Pillow):
       - `fig_how_lock_works.png`: Why clasps jam vs. how the smooth shield frees them
       - `fig_4step_visual_guide.png`: 4-panel step-by-step removal cheat sheet
  3. Illustrated Microsoft Word Document (`08_Build_Guide/MW_262_Festival_Wristband_Remover_User_Manual.docx`)
  4. Illustrated Publication-Grade PDF (`08_Build_Guide/MW_262_Festival_Wristband_Remover_User_Manual.pdf`)
  5. `MODEL_LISTING.md` (syncs cleanly with `cd3d sync`)
  6. Automated Banned-Jargon Compliance Scan (guarantees ZERO CAD/slicer jargon in customer docs!)
"""

from __future__ import annotations

import datetime
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors as rl_colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from cosplaydad.cad.parts.mechanisms import apply_mat4
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root


# ==============================================================================
# 0. FONT & BANNED-JARGON GUARDRAIL
# ==============================================================================
BANNED_JARGON_PATTERNS = [
    r"\bmanifold\b",
    r"\bwatertight\b",
    r"\barachne\b",
    r"\bradial clearance\b",
    r"\b0\.0000\b",
    r"\boverhang\b",
    r"\bper-object override\b",
    r"\bcantilever\b",
    r"\bmonolithic\b",
    r"\bdouble-shear\b",
    r"\bclevis\b",
    r"\bmortise\b",
    r"\btenon\b",
    r"\bseptum\b",
    r"\bgyroid\b",
    r"Ø",
    r"\bZ\s*=\s*\d",
    r"-Y to \+Y",
    r"along \+X",
]


def assert_zero_banned_jargon(text_blocks: List[str], label: str) -> None:
    full_txt = "\n".join(text_blocks)
    hits = []
    for pat in BANNED_JARGON_PATTERNS:
        m = re.search(pat, full_txt, flags=re.IGNORECASE)
        if m:
            hits.append(f"{pat} -> '{m.group(0)}'")
    if hits:
        raise AssertionError(f"[{label}] Banned CAD jargon detected: {hits}")
    print(f"  [JARGON CHECK PASS] {label}: 0 banned terms found!")


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    cands = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\bahnschrift.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for fp in cands:
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


# ==============================================================================
# 1. BLENDER 5.2 CYCLES HERO RENDER (TOOL 1 + TOOL 2 OPEN & SNAPPED CLOSED)
# ==============================================================================
BLENDER_HERO_CODE = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

cfg = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text(encoding='utf-8'))
MM = 0.001

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'OPTIX')
    sc.cycles.device = 'GPU'
except Exception:
    sc.cycles.device = 'CPU'
sc.cycles.samples = 64
sc.cycles.use_denoising = True
sc.render.resolution_x = 1800
sc.render.resolution_y = 920
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -0.25

w = bpy.data.worlds.new('W')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.03, 0.038, 0.052, 1.0)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.32

# Matte dark-slate studio cyclorama floor
bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0, 0, -0.0001))
fl = bpy.context.active_object
fm = bpy.data.materials.new('Floor')
fm.use_nodes = True
bsdf = fm.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (0.048, 0.055, 0.072, 1.0)
bsdf.inputs['Roughness'].default_value = 0.56
fl.data.materials.append(fm)

for nm, loc, energy, sz in [
    ('Key',  (-0.16, -0.22, 0.24), 4.2, 0.16),
    ('Fill', ( 0.24, -0.14, 0.18), 1.6, 0.28),
    ('Rim',  ( 0.04,  0.26, 0.16), 3.4, 0.14),
]:
    ld = bpy.data.lights.new(nm, 'AREA')
    ld.energy = energy
    ld.size = sz
    lo = bpy.data.objects.new(nm, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector((0, 0, 0.012)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def make_mat(name, rgba, rough=0.32, metal=0.04):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.14
    return m

mats = {
    'teal':  make_mat('Teal',  (0.055, 0.44, 0.52, 1.0)),
    'amber': make_mat('Amber', (0.82,  0.27, 0.04, 1.0)),
    'slate': make_mat('Slate', (0.16,  0.20, 0.27, 1.0)),
    'gold':  make_mat('Gold',  (0.76,  0.56, 0.16, 1.0)),
}

def imp(stl_p, mat, loc_mm, rot_deg=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=stl_p)
    obj = bpy.context.active_object
    obj.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.location = (loc_mm[0]*MM, loc_mm[1]*MM, loc_mm[2]*MM)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return obj

# Left: Tool 1 Quill Collar (fully in frame, showing flared C-slot, neck fillet & slanted quill!)
imp(cfg['t1'], mats['teal'], (-38, 6, 0), (0, 0, -142))
# Center-Right foreground: Tool 2 Clamshell OPEN (Lower + Upper showing 4 pegs, sockets & coaxial keyholes)
imp(cfg['t2a'], mats['amber'], (22, -20, 0), (0, 0, 10))
imp(cfg['t2b'], mats['slate'], (26, +14, 0), (0, 0, 10))
# Back-Right: Tool 2 Clamshell SNAPPED CLOSED together!
imp(cfg['t2a'], mats['amber'], (30, +48, 0), (0, 0, 10))
imp(cfg['t2b_closed'], mats['gold'], (30, +48, 0), (0, 0, 10))

cd = bpy.data.cameras.new('Cam')
cd.lens = 48
cd.clip_start = 0.001
co = bpy.data.objects.new('Cam', cd)
bpy.context.collection.objects.link(co)
co.location = Vector((-16, -152, 98)) * MM
co.rotation_euler = ((Vector((2, 10, 9)) - Vector((-16, -152, 98))) * MM).to_track_quat('-Z', 'Y').to_euler()
sc.camera = co

sc.render.filepath = cfg['out_png']
bpy.ops.render.render(write_still=True)
"""


def render_hero_image(model_dir: Path, T_b_closed: np.ndarray) -> Path:
    stl_dir = model_dir / "05_Final_STL_Under500k"
    img_dir = model_dir / "02_Paint_And_Finish_Concepts"
    img_dir.mkdir(parents=True, exist_ok=True)
    out_jpg = img_dir / "MW_262_Hero_TwoTools_Studio.jpg"
    blender_bin = find_blender_exe()
    assert blender_bin and Path(blender_bin).exists(), "Blender executable not found!"

    with tempfile.TemporaryDirectory(prefix="mw262_hero_") as td:
        td_p = Path(td)
        # Create closed Upper Half STL by applying T_b_closed directly to trimesh vertices
        tm_u = trimesh.load(str(stl_dir / "MW262_2B_Clamshell_Upper_Half_mm.stl"), force="mesh")
        tm_u.apply_transform(T_b_closed)
        u_closed_stl = td_p / "t2b_closed.stl"
        tm_u.export(str(u_closed_stl))

        raw_png = td_p / "hero.png"
        cfg = {
            "t1": str(stl_dir / "MW262_1_Quill_Collar_mm.stl"),
            "t2a": str(stl_dir / "MW262_2A_Clamshell_Lower_Half_mm.stl"),
            "t2b": str(stl_dir / "MW262_2B_Clamshell_Upper_Half_mm.stl"),
            "t2b_closed": str(u_closed_stl),
            "out_png": str(raw_png),
        }
        cfg_p = td_p / "cfg.json"
        cfg_p.write_text(json.dumps(cfg), encoding="utf-8")
        bl_p = td_p / "hero.py"
        bl_p.write_text(BLENDER_HERO_CODE, encoding="utf-8")

        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(blender_bin), "--background", "--python", str(bl_p), "--", str(cfg_p)],
                capture_output=True,
                text=True,
                timeout=180,
                check=True,
            )

        # Add clean minimal callout pills for the User Manual hero graphic
        im = Image.open(raw_png).convert("RGB")
        d = ImageDraw.Draw(im)
        f_b = _load_font(30, bold=True)
        f_s = _load_font(22, bold=False)

        def _pill(x: int, y: int, title: str, sub: str, accent: Tuple[int, int, int]):
            w_p, h_p = 430, 86
            d.rounded_rectangle([x, y, x + w_p, y + h_p], radius=14, fill=(14, 20, 32), outline=accent, width=3)
            d.rounded_rectangle([x, y, x + 12, y + h_p], radius=6, fill=accent)
            d.text((x + 26, y + 12), title, fill=(248, 250, 252), font=f_b)
            d.text((x + 26, y + 48), sub, fill=(186, 204, 224), font=f_s)

        _pill(46, 46, "TOOL 1: QUILL COLLAR", "One-piece slip-on straw upgrade", (34, 211, 238))
        _pill(1320, 46, "TOOL 2: SNAP CLAMSHELL", "Strongest flat-printed two-half cone", (245, 130, 42))
        im.save(out_jpg, quality=94)

    return out_jpg


# ==============================================================================
# 2. CLEAN VECTOR-STYLE HOW-IT-WORKS & 4-STEP ILLUSTRATIONS (2x ANTIALIASED)
# ==============================================================================
def draw_how_lock_works_diagram(out_png: Path) -> Path:
    """Clean 2-panel side-by-side color illustration explaining the teeth & smooth-shield trick."""
    W, H = 1800, 660
    im = Image.new("RGB", (W, H), (248, 250, 253))
    d = ImageDraw.Draw(im)

    f_hdr = _load_font(34, bold=True)
    f_lbl = _load_font(26, bold=True)
    f_txt = _load_font(22, bold=False)
    f_sm = _load_font(20, bold=True)

    # Panel boxes
    for px, title, accent, bg_hdr in (
        (30, "1. WHY THE CLASP LOCKS (THE HIDDEN TEETH)", (215, 58, 73), (253, 238, 240)),
        (915, "2. HOW THE TOOL FREES IT (SMOOTH SHIELD)", (16, 152, 138), (232, 248, 246)),
    ):
        d.rounded_rectangle([px, 24, px + 855, H - 24], radius=22, fill=(255, 255, 255), outline=(212, 220, 232), width=3)
        d.rounded_rectangle([px + 3, 27, px + 852, 92], radius=18, fill=bg_hdr)
        d.text((px + 26, 41), title, fill=accent, font=f_hdr)

    # --- LEFT PANEL: LOCKED CLASP ---
    cy = 315
    # Woven fabric ribbon running left (wrist) to right (tails)
    d.rounded_rectangle([95, cy - 30, 825, cy + 30], radius=10, fill=(235, 148, 48), outline=(176, 98, 18), width=3)
    # Subtle weave hatch
    for wx in range(115, 815, 24):
        d.line([(wx, cy - 26), (wx + 12, cy + 26)], fill=(208, 122, 30), width=2)
    # Plastic barrel clasp walls (top & bottom)
    bx0, bx1 = 290, 630
    d.rounded_rectangle([bx0, cy - 115, bx1, cy - 72], radius=10, fill=(45, 55, 72), outline=(20, 27, 40), width=3)
    d.rounded_rectangle([bx0, cy + 72, bx1, cy + 115], radius=10, fill=(45, 55, 72), outline=(20, 27, 40), width=3)
    # Angled sharp teeth pointing toward the loose tails (RIGHT) digging into cloth!
    for tx in (345, 440, 535):
        # Top tooth digging down-right into ribbon
        d.polygon([(tx, cy - 72), (tx + 34, cy - 72), (tx + 56, cy - 22)], fill=(215, 58, 73), outline=(140, 24, 36))
        # Bottom tooth digging up-right into ribbon
        d.polygon([(tx, cy + 72), (tx + 34, cy + 72), (tx + 56, cy + 22)], fill=(215, 58, 73), outline=(140, 24, 36))
    # Labels & arrows
    d.text((88, cy - 160), "WRIST SIDE", fill=(55, 68, 88), font=f_lbl)
    d.text((665, cy - 160), "LOOSE TAILS", fill=(55, 68, 88), font=f_lbl)
    d.text((332, cy - 154), "Plastic Clasp", fill=(45, 55, 72), font=f_sm)
    # Red blocked arrow showing pulling clasp right jams teeth
    d.text((130, H - 124), "Pulling the clasp backward drives the angled", fill=(60, 70, 86), font=f_txt)
    d.text((130, H - 92), "plastic teeth straight into the woven fabric.", fill=(200, 42, 56), font=f_lbl)

    # --- RIGHT PANEL: TOOL SHIELDING TEETH ---
    ox = 885
    # Compressed twisted ribbon inside tool
    d.rounded_rectangle([ox + 95, cy - 20, ox + 825, cy + 20], radius=10, fill=(235, 148, 48), outline=(176, 98, 18), width=3)
    for wx in range(ox + 115, ox + 815, 20):
        d.line([(wx, cy - 18), (wx + 10, cy + 18)], fill=(208, 122, 30), width=2)
    # Smooth teal tool sleeve wrapping around ribbon & lifting teeth!
    # Top wall of tool sleeve (with slanted tapered nose peeking out left!)
    d.polygon([
        (ox + 235, cy - 28), (ox + 275, cy - 46), (ox + 710, cy - 46),
        (ox + 710, cy - 24), (ox + 235, cy - 24),
    ], fill=(22, 168, 182), outline=(12, 108, 122))
    # Bottom wall of tool sleeve
    d.polygon([
        (ox + 250, cy + 28), (ox + 290, cy + 46), (ox + 710, cy + 46),
        (ox + 710, cy + 24), (ox + 250, cy + 24),
    ], fill=(22, 168, 182), outline=(12, 108, 122))
    # Ergonomic thumb handle flange on the right
    d.rounded_rectangle([ox + 706, cy - 92, ox + 752, cy + 92], radius=12, fill=(22, 168, 182), outline=(12, 108, 122), width=3)
    # Plastic barrel clasp sitting safely OVER the smooth tool!
    bx0, bx1 = ox + 295, ox + 635
    d.rounded_rectangle([bx0, cy - 115, bx1, cy - 72], radius=10, fill=(45, 55, 72), outline=(20, 27, 40), width=3)
    d.rounded_rectangle([bx0, cy + 72, bx1, cy + 115], radius=10, fill=(45, 55, 72), outline=(20, 27, 40), width=3)
    # Teeth pushed cleanly outward resting harmlessly against smooth sleeve!
    for tx in (ox + 350, ox + 445, ox + 540):
        d.polygon([(tx, cy - 72), (tx + 34, cy - 72), (tx + 56, cy - 48)], fill=(120, 134, 154), outline=(60, 72, 90))
        d.polygon([(tx, cy + 72), (tx + 34, cy + 72), (tx + 56, cy + 48)], fill=(120, 134, 154), outline=(60, 72, 90))

    d.text((ox + 85, cy - 160), "TIP PEEKS OUT!", fill=(16, 152, 138), font=f_lbl)
    d.text((ox + 645, cy - 160), "THUMB HANDLE", fill=(16, 152, 138), font=f_sm)
    # Green smooth-slide arrow
    ax0, ax1, ay = ox + 350, ox + 585, cy + 136
    d.line([(ax0, ay), (ax1, ay)], fill=(16, 152, 138), width=8)
    d.polygon([(ax1 + 22, ay), (ax1 - 6, ay - 16), (ax1 - 6, ay + 16)], fill=(16, 152, 138))
    d.text((ox + 335, ay + 18), "CLASP + TOOL SLIDE RIGHT OFF!", fill=(16, 152, 138), font=f_sm)

    d.text((ox + 80, H - 124), "The smooth printed shield covers every tooth.", fill=(60, 70, 86), font=f_txt)
    d.text((ox + 80, H - 92), "Nothing bites the cloth — slides off undamaged!", fill=(16, 152, 138), font=f_lbl)

    im.save(out_png)
    return out_png


def draw_4step_visual_strip(out_png: Path) -> Path:
    """Clean 4-panel visual strip matching Steps 1–4 of the Everyday Tail-Side Method."""
    W, H = 1800, 480
    im = Image.new("RGB", (W, H), (248, 250, 253))
    d = ImageDraw.Draw(im)

    f_num = _load_font(28, bold=True)
    f_tit = _load_font(25, bold=True)
    f_sub = _load_font(20, bold=False)

    cards = [
        ("STEP 1", "Unload & Twist Tails", "Push clasp slightly toward wrist,\nthen twist loose tails into a tight cord.", (235, 135, 38)),
        ("STEP 2", "Slip or Snap Tool On", "Wrap Tool 1 around the tails — or\nsnap Tool 2's halves closed over them.", (22, 168, 182)),
        ("STEP 3", "Gentle Wiggle In", "Twist clasp left & right onto the\ntool until the tip peeks out wrist side.", (72, 118, 232)),
        ("STEP 4", "Pinch & Slide Off!", "Hold clasp and tool together as one\npiece and pull smoothly off the ends.", (20, 168, 108)),
    ]

    cw = 418
    gap = 22
    for idx, (st, tit, sub, acc) in enumerate(cards):
        x0 = 30 + idx * (cw + gap)
        y0, y1 = 22, H - 22
        d.rounded_rectangle([x0, y0, x0 + cw, y1], radius=20, fill=(255, 255, 255), outline=(212, 220, 232), width=3)
        # Top badge
        d.rounded_rectangle([x0 + 18, y0 + 18, x0 + 148, y0 + 62], radius=12, fill=acc)
        d.text((x0 + 36, y0 + 23), st, fill=(255, 255, 255), font=f_num)
        d.text((x0 + 18, y0 + 74), tit, fill=(24, 34, 52), font=f_tit)

        # Mini clean schematic canvas inside each card (`y = 122 .. 322`)
        gx0, gy0, gx1, gy1 = x0 + 22, y0 + 114, x0 + cw - 22, y0 + 318
        d.rounded_rectangle([gx0, gy0, gx1, gy1], radius=14, fill=(242, 246, 252), outline=(222, 229, 240), width=2)
        mx = (gx0 + gx1) // 2
        my = (gy0 + gy1) // 2

        if idx == 0:
            # Clasp on left, tightly twisted spiral cord on right
            d.rounded_rectangle([gx0 + 22, my - 22, gx0 + 100, my + 22], radius=8, fill=(45, 55, 72))
            # Wrist loop left
            d.arc([gx0 - 20, my - 46, gx0 + 50, my + 46], 270, 90, fill=(235, 148, 48), width=8)
            # Twisted rope right
            d.line([(gx0 + 100, my), (gx1 - 24, my)], fill=(235, 148, 48), width=14)
            for k in range(gx0 + 112, gx1 - 32, 18):
                d.line([(k, my - 8), (k + 10, my + 8)], fill=(176, 98, 18), width=3)
            # Circular twist arrow
            d.arc([gx1 - 88, my - 42, gx1 - 28, my + 42], 20, 310, fill=acc, width=5)
            d.polygon([(gx1 - 36, my - 26), (gx1 - 22, my - 12), (gx1 - 46, my - 10)], fill=acc)
        elif idx == 1:
            # Clasp left, Tool sleeve positioned around twisted rope on right pointing left
            d.rounded_rectangle([gx0 + 22, my - 22, gx0 + 96, my + 22], radius=8, fill=(45, 55, 72))
            d.line([(gx0 + 96, my), (gx1 - 20, my)], fill=(235, 148, 48), width=12)
            # Tool barrel + handle flange
            d.polygon([(gx0 + 126, my - 14), (gx0 + 152, my - 20), (gx1 - 68, my - 20), (gx1 - 68, my + 20), (gx0 + 152, my + 20), (gx0 + 126, my + 14)], fill=acc, outline=(12, 108, 122))
            d.rounded_rectangle([gx1 - 70, my - 46, gx1 - 46, my + 46], radius=8, fill=acc, outline=(12, 108, 122), width=2)
            # Arrow pointing left into clasp
            d.line([(gx0 + 178, my - 48), (gx0 + 114, my - 48)], fill=acc, width=6)
            d.polygon([(gx0 + 100, my - 48), (gx0 + 122, my - 60), (gx0 + 122, my - 36)], fill=acc)
        elif idx == 2:
            # Tool fully inside clasp, nose visibly peeking out left side!
            d.line([(gx0 + 24, my), (gx1 - 24, my)], fill=(235, 148, 48), width=12)
            d.rounded_rectangle([gx0 + 52, my - 18, gx1 - 76, my + 18], radius=6, fill=(22, 168, 182), outline=(12, 108, 122), width=2)
            d.rounded_rectangle([gx1 - 78, my - 44, gx1 - 54, my + 44], radius=8, fill=(22, 168, 182), outline=(12, 108, 122), width=2)
            # Clasp sitting over middle of tool
            d.rounded_rectangle([gx0 + 92, my - 28, gx0 + 190, my + 28], radius=8, fill=(45, 55, 72), outline=(20, 27, 40), width=2)
            # Highlight circle around peeking tip!
            d.ellipse([gx0 + 36, my - 34, gx0 + 90, my + 34], outline=acc, width=4)
            d.text((gx0 + 24, gy0 + 14), "Tip peeks out!", fill=acc, font=_load_font(20, bold=True))
            # Wiggle arrows above clasp
            d.arc([gx0 + 112, my - 62, gx0 + 172, my - 24], 190, 350, fill=acc, width=4)
        else:
            # Clasp + Tool sliding off right together, intact ribbon left!
            d.line([(gx0 + 24, my), (gx0 + 145, my)], fill=(235, 148, 48), width=12)
            d.rounded_rectangle([gx0 + 150, my - 26, gx0 + 236, my + 26], radius=8, fill=(45, 55, 72))
            d.rounded_rectangle([gx0 + 236, my - 42, gx0 + 260, my + 42], radius=8, fill=(22, 168, 182))
            # Green checkmark + arrow right
            d.line([(gx0 + 275, my), (gx1 - 36, my)], fill=acc, width=8)
            d.polygon([(gx1 - 20, my), (gx1 - 44, my - 14), (gx1 - 44, my + 14)], fill=acc)
            d.text((gx0 + 26, gy0 + 16), "Wristband saved whole!", fill=acc, font=_load_font(21, bold=True))

        # Caption text
        for li, line in enumerate(sub.split("\n")):
            d.text((x0 + 22, y0 + 334 + li * 30), line, fill=(56, 68, 86), font=f_sub)

    im.save(out_png)
    return out_png


# ==============================================================================
# 3. PLAIN-ENGLISH CONTENT MODEL (SHARED 1:1 BETWEEN DOCX AND PDF!)
# ==============================================================================
def build_manual_content(qa_report: Dict) -> Dict:
    stats = qa_report.get("slicer_stats", {})

    def _fmt_plate(pid: int, fallback_t: str, fallback_g: str) -> Tuple[str, str]:
        st = stats.get(str(pid)) or stats.get(pid)
        if st:
            return str(st["print_time_str"]), f"~{float(st['filament_g']):.1f} g"
        return fallback_t, fallback_g

    p1_t, p1_g = _fmt_plate(1, "~18 min", "~3 g")
    p2_t, p2_g = _fmt_plate(2, "~14 min", "~4 g")
    p3_t, p3_g = _fmt_plate(3, "~30 min", "~7 g")

    content = {
        "title": "How to Use: Festival Wristband Keepsake Remover",
        "subtitle": "Easy Step-by-Step User Manual  |  @CosplayDad3D (MW_262)",
        "welcome": (
            "Save your favorite concert and festival wristbands whole instead of cutting them off! "
            "This quick 2-tool print kit works just like the classic drinking-straw trick, only "
            "stronger, smoother, reusable, and sized to clip right onto your keychain."
        ),
        "safety_title": "Safety First — Please Read Before Starting",
        "safety_body": (
            "If a wristband is already painfully tight, swelling your wrist, or cutting off circulation, "
            "DO NOT fight the plastic clasp. Slide blunt-tip safety scissors flat under a loose spot on "
            "the fabric away from your skin and cut the ribbon cleanly. Never push a rigid plastic tip "
            "hard straight into bare skin — slip a fingertip or folded card under the clasp as a guard."
        ),
        "tools_rows": [
            (
                "Plate 1",
                "Tool 1 Only — The Quill Collar",
                "One-piece standing collar with a slanted tip and winged thumb grip. Just snap it over the ribbon tails and go!",
                f"{p1_t}  ({p1_g})",
            ),
            (
                "Plate 2",
                "Tool 2 Only — The Snap Clamshell (2 Halves)",
                "Strongest printed option! Prints flat so the plastic fibers run full length down the nose. Snap the two halves closed around the tails — the rear holes line up so a keyring keeps both halves together.",
                f"{p2_t}  ({p2_g})",
            ),
            (
                "Plate 3",
                "Combo Plate — Both Tools Together",
                "Prints Tool 1 AND Tool 2 side by side in one easy job so you can test both styles and keep a spare.",
                f"{p3_t}  ({p3_g})",
            ),
        ],
        "filament_tips": [
            ("Best Choice — PETG or PCTG:", "Naturally slick so the clasp glides right over it, and flexible enough to take repeated use without cracking."),
            ("Great Choice — Tough PLA or PLA+:", "Extra stiff so the nose will not bend while pushing. Works especially well for Tool 2 (the flat Snap Clamshell)."),
            ("Skip These — Soft TPU & Silk PLA:", "Rubbery TPU lets the clasp teeth grip it and bend; shiny Silk PLA splits too easily under thumb pressure."),
            ("Print Settings:", "Already tuned for maximum solid strength in the included 3MF print file — no supports and no brim needed. Just pick Plate 1, 2, or 3 and hit Print!"),
        ],
        "how_it_works_caption": (
            "Inside every fabric wristband clasp is a ring of tiny angled teeth pointing toward the loose tails. "
            "Pulling backward jams those teeth straight into the cloth. Sliding our smooth tapered tool between "
            "the cloth and the teeth covers every barb so the clasp glides right off undamaged."
        ),
        "method1_title": "Method 1 — From the Loose Tails (Works Even on Snug Bands)",
        "method1_steps": [
            ("Step 1 — Unload the teeth:", "Gently slide the plastic clasp a tiny bit toward your wrist (about a fingernail's width). This takes the tension off the hidden barbs so they let go of the cloth."),
            ("Step 2 — Twist the tails tight:", "Pinch the two loose fabric tails hanging past the clasp and twist them tightly together into one firm, narrow cord. A tighter twist leaves much more room inside the clasp."),
            ("Step 3 — Slip or snap the tool on:", "For Tool 1 (Quill Collar), slide the twisted cord through the front flared slot right up against the back of the clasp, slanted nose aimed toward your wrist. For Tool 2 (Snap Clamshell), lay the twisted cord into the grooved lower half and snap the upper half straight down onto the 4 pegs until flush."),
            ("Step 4 — Wiggle in until the tip peeks out:", "Hold the tails and tool steady with one hand. Use your other hand to push the clasp onto the smooth nose with gentle left-right twisting wiggles — never brute force. Stop when you see the tip peek out on the wrist side."),
            ("Step 5 — Pinch together and slide off:", "Pinch the clasp and tool handle together as one solid piece and pull them smoothly down the tails and right off the ends. Your wristband slips right off whole!"),
        ],
        "method2_title": "Method 2 — From the Wrist Side (Fastest When You Have Extra Slack)",
        "method2_intro": (
            "If you can pull the clasp slightly away from your skin to expose about a thumb's width of ribbon "
            "on the wrist side, this direction is even smoother because you slide WITH the slope of the teeth:"
        ),
        "method2_steps": [
            ("1. Snap on the wrist side:", "Place Tool 1 or Tool 2 around the two ribbons between your wrist and the clasp, with the tapered nose pointing away from your wrist toward the loose tails."),
            ("2. Slide straight through:", "Push the smooth nose gently into the clasp toward the tails — the angled ramps fold the teeth out of the way effortlessly."),
            ("3. Pull off together:", "Once the nose exits the tail side, hold the clasp and tool together and slide them straight off the tails."),
        ],
        "troubleshoot_rows": [
            ("Tip stops right at the entrance", "Ribbon is bunched too wide, or the nose hit a tooth head-on.", "Slide the clasp a tiny bit tighter first to unload the teeth, twist the tails tighter, and wiggle left-right instead of shoving straight."),
            ("Goes halfway in, then stops", "Newer clasps hide a second row of teeth deeper inside.", "Dab a drop of plain water, hand lotion, or soap on the outside of the nose, wiggle gently, and push until the tip peeks out the far side."),
            ("Outer plastic shell just spins freely", "Modern anti-twist clasps have a spinning outer jacket over an inner toothed ring.", "Press a fingernail against the recessed inner core edge to steady it while wiggling, or switch to Method 2 from the wrist side."),
            ("Clasp slides partway, then grabs again", "The tool backed out before clearing the last teeth.", "Keep pinching the clasp and tool firmly together with the tip peeking out until the whole clasp clears the end of the tails."),
            ("Flat rectangular clasp with center wall", "Some bands separate the two tails with a plastic wall down the middle.", "Round straw-style tools cannot cross a solid center wall; use two thin flat strips of soda-bottle plastic instead."),
        ],
        "keepsake_tip": (
            "Keepsake Idea: Once removed intact, display your wristband in a shadow box, clip it to your festival "
            "backpack, or swap the one-way barrel for a simple spring cord-lock or magnetic bracelet clasp so you "
            "can wear it again anytime!"
        ),
        "support_footer": "Need a hand with your print or fit? Visit @CosplayDad3D Builder Support at https://cosplaydad3d.web.app",
    }

    # Verify ZERO banned CAD/slicer jargon across EVERY piece of customer text!
    all_strings = [
        content["title"], content["subtitle"], content["welcome"],
        content["safety_title"], content["safety_body"],
        content["how_it_works_caption"], content["method1_title"],
        content["method2_title"], content["method2_intro"],
        content["keepsake_tip"], content["support_footer"],
    ]
    for row in content["tools_rows"]:
        all_strings.extend(row)
    for k, v in content["filament_tips"]:
        all_strings.extend([k, v])
    for k, v in content["method1_steps"]:
        all_strings.extend([k, v])
    for k, v in content["method2_steps"]:
        all_strings.extend([k, v])
    for row in content["troubleshoot_rows"]:
        all_strings.extend(row)

    assert_zero_banned_jargon(all_strings, "MW_262 User Manual (DOCX & PDF)")
    return content


# ==============================================================================
# 4. MICROSOFT WORD DOCUMENT (.docx) GENERATOR
# ==============================================================================
def _set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def _set_cell_margins(cell, top=90, bottom=90, left=130, right=130) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_borders(table, border_color: str = "D4DCE8") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'  <w:left w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'  <w:right w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def generate_docx_manual(
    content: Dict,
    hero_jpg: Path,
    fig_lock: Path,
    fig_steps: Path,
    out_docx: Path,
) -> Path:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.55)
        sec.bottom_margin = Inches(0.55)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)

    style_norm = doc.styles["Normal"]
    style_norm.font.name = "Calibri"
    style_norm.font.size = Pt(10.5)
    style_norm.font.color.rgb = RGBColor(0x24, 0x2E, 0x3F)

    # Dark Navy Banner Header Table
    hdr_tbl = doc.add_table(rows=1, cols=1)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = hdr_tbl.cell(0, 0)
    _set_cell_shading(c, "111A2B")
    _set_cell_margins(c, top=160, bottom=160, left=220, right=220)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    r1 = p.add_run(content["title"])
    r1.bold = True
    r1.font.size = Pt(18)
    r1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    p2 = c.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    r2 = p2.add_run(content["subtitle"])
    r2.bold = True
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = RGBColor(0x22, 0xD3, 0xEE)

    pw = doc.add_paragraph(content["welcome"])
    pw.paragraph_format.space_before = Pt(8)
    pw.paragraph_format.space_after = Pt(6)

    # Hero Render
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_after = Pt(6)
    p_img.add_run().add_picture(str(hero_jpg), width=Inches(6.0))

    # Safety Callout Box
    s_tbl = doc.add_table(rows=1, cols=1)
    s_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    sc = s_tbl.cell(0, 0)
    _set_cell_shading(sc, "FDF0F1")
    _set_cell_margins(sc, top=110, bottom=110, left=160, right=160)
    _set_table_borders(s_tbl, "E06C75")
    sp = sc.paragraphs[0]
    sp.paragraph_format.space_after = Pt(2)
    sr = sp.add_run(content["safety_title"] + "\n")
    sr.bold = True
    sr.font.size = Pt(11)
    sr.font.color.rgb = RGBColor(0xB9, 0x1C, 0x1C)
    sb = sp.add_run(content["safety_body"])
    sb.font.size = Pt(9.8)

    def _section_heading(text: str):
        hp = doc.add_paragraph()
        hp.paragraph_format.space_before = Pt(12)
        hp.paragraph_format.space_after = Pt(5)
        hp.paragraph_format.keep_with_next = True
        hr = hp.add_run(text)
        hr.bold = True
        hr.font.size = Pt(13.5)
        hr.font.color.rgb = RGBColor(0x0E, 0x6E, 0x7E)

    # Section 1: Pick Your Print Plate & Filament
    _section_heading("1. Pick Your Print Plate & Best Filament")
    t_pl = doc.add_table(rows=1 + len(content["tools_rows"]), cols=4)
    t_pl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_pl)
    headers = ["Plate", "What's On It", "Why Pick It", "Est. Time & Plastic"]
    widths = [Inches(0.85), Inches(1.85), Inches(3.25), Inches(1.20)]
    for ci, htxt in enumerate(headers):
        cell = t_pl.cell(0, ci)
        cell.width = widths[ci]
        _set_cell_shading(cell, "162238")
        _set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_after = Pt(0)
        cr = cp.add_run(htxt)
        cr.bold = True
        cr.font.size = Pt(9.5)
        cr.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for ri, row in enumerate(content["tools_rows"], start=1):
        bg = "F7FAFC" if ri % 2 == 0 else "FFFFFF"
        for ci, val in enumerate(row):
            cell = t_pl.cell(ri, ci)
            cell.width = widths[ci]
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=75, bottom=75, left=100, right=100)
            cp = cell.paragraphs[0]
            cp.paragraph_format.space_after = Pt(0)
            cr = cp.add_run(val)
            cr.bold = (ci in (0, 1))
            cr.font.size = Pt(9.3)

    p_f = doc.add_paragraph()
    p_f.paragraph_format.space_before = Pt(7)
    p_f.paragraph_format.space_after = Pt(2)
    fr = p_f.add_run("Which Filament Should I Use?")
    fr.bold = True
    fr.font.size = Pt(10.8)
    for k, v in content["filament_tips"]:
        bp = doc.add_paragraph(style="List Bullet")
        bp.paragraph_format.space_after = Pt(2.5)
        rk = bp.add_run(k + " ")
        rk.bold = True
        rk.font.size = Pt(9.8)
        rv = bp.add_run(v)
        rv.font.size = Pt(9.8)

    doc.add_page_break()

    # Section 2: How It Works
    _section_heading("2. How It Works (The 10-Second Secret)")
    p_hiw = doc.add_paragraph(content["how_it_works_caption"])
    p_hiw.paragraph_format.space_after = Pt(6)
    p_d1 = doc.add_paragraph()
    p_d1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_d1.paragraph_format.space_after = Pt(8)
    p_d1.add_run().add_picture(str(fig_lock), width=Inches(7.0))

    # Section 3: Method 1 (Tail-Side)
    _section_heading("3. " + content["method1_title"])
    p_d2 = doc.add_paragraph()
    p_d2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_d2.paragraph_format.space_after = Pt(8)
    p_d2.add_run().add_picture(str(fig_steps), width=Inches(7.0))

    for k, v in content["method1_steps"]:
        sp = doc.add_paragraph()
        sp.paragraph_format.left_indent = Inches(0.15)
        sp.paragraph_format.space_after = Pt(4)
        rk = sp.add_run(k + " ")
        rk.bold = True
        rk.font.color.rgb = RGBColor(0x0F, 0x5A, 0x69)
        sp.add_run(v)

    # Section 4: Method 2 (Wrist-Side) — starts cleanly at top of Page 3 alongside Troubleshooting!
    doc.add_page_break()
    _section_heading("4. " + content["method2_title"])
    p_m2 = doc.add_paragraph(content["method2_intro"])
    p_m2.paragraph_format.space_after = Pt(4)
    for k, v in content["method2_steps"]:
        sp = doc.add_paragraph()
        sp.paragraph_format.left_indent = Inches(0.15)
        sp.paragraph_format.space_after = Pt(3.5)
        rk = sp.add_run(k + " ")
        rk.bold = True
        rk.font.color.rgb = RGBColor(0xC0, 0x56, 0x10)
        sp.add_run(v)

    # Section 5: Troubleshooting & Clasp Guide
    _section_heading("5. Quick Troubleshooting & Tricky Clasps")
    t_tr = doc.add_table(rows=1 + len(content["troubleshoot_rows"]), cols=3)
    t_tr.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_tr)
    tr_hdrs = ["What's Happening", "Why It Happens", "Easy Fix"]
    tr_ws = [Inches(1.85), Inches(2.15), Inches(3.15)]
    for ci, htxt in enumerate(tr_hdrs):
        cell = t_tr.cell(0, ci)
        cell.width = tr_ws[ci]
        _set_cell_shading(cell, "162238")
        _set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_after = Pt(0)
        cr = cp.add_run(htxt)
        cr.bold = True
        cr.font.size = Pt(9.5)
        cr.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for ri, row in enumerate(content["troubleshoot_rows"], start=1):
        bg = "F7FAFC" if ri % 2 == 0 else "FFFFFF"
        for ci, val in enumerate(row):
            cell = t_tr.cell(ri, ci)
            cell.width = tr_ws[ci]
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
            cp = cell.paragraphs[0]
            cp.paragraph_format.space_after = Pt(0)
            cr = cp.add_run(val)
            cr.bold = (ci == 0)
            cr.font.size = Pt(9.4)

    # Keepsake Tip Box
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    k_tbl = doc.add_table(rows=1, cols=1)
    k_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    kc = k_tbl.cell(0, 0)
    _set_cell_shading(kc, "E8F8F6")
    _set_cell_margins(kc, top=110, bottom=110, left=160, right=160)
    _set_table_borders(k_tbl, "14B8A6")
    kp = kc.paragraphs[0]
    kp.paragraph_format.space_after = Pt(0)
    kr = kp.add_run(content["keepsake_tip"])
    kr.font.size = Pt(10)

    # Footer
    pf = doc.add_paragraph()
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.paragraph_format.space_before = Pt(14)
    fr_end = pf.add_run(content["support_footer"])
    fr_end.bold = True
    fr_end.font.size = Pt(9.8)
    fr_end.font.color.rgb = RGBColor(0x0E, 0x6E, 0x7E)

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))
    return out_docx


# ==============================================================================
# 5. PUBLICATION-GRADE VECTOR PDF (.pdf) GENERATOR VIA REPORTLAB
# ==============================================================================
def generate_pdf_manual(
    content: Dict,
    hero_jpg: Path,
    fig_lock: Path,
    fig_steps: Path,
    out_pdf: Path,
) -> Path:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=letter,
        topMargin=0.44 * inch,
        bottomMargin=0.44 * inch,
        leftMargin=0.58 * inch,
        rightMargin=0.58 * inch,
        title=content["title"],
        author="@CosplayDad3D",
    )
    W = letter[0] - 1.16 * inch

    base = getSampleStyleSheet()
    st_body = ParagraphStyle("Body", parent=base["Normal"], fontName="Helvetica", fontSize=9.8, leading=13.5, textColor=rl_colors.HexColor("#242E3F"), spaceAfter=5)
    st_h2 = ParagraphStyle("H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12.8, leading=16, textColor=rl_colors.HexColor("#0E6E7E"), spaceBefore=10, spaceAfter=5)
    st_step = ParagraphStyle("Step", parent=st_body, leftIndent=10, spaceAfter=4.5)
    st_cell = ParagraphStyle("Cell", parent=st_body, fontSize=8.8, leading=11.6, spaceAfter=0)
    st_cell_b = ParagraphStyle("CellB", parent=st_cell, fontName="Helvetica-Bold")
    st_th = ParagraphStyle("TH", parent=st_cell_b, textColor=rl_colors.white)
    st_foot = ParagraphStyle("Foot", parent=st_body, fontName="Helvetica-Bold", fontSize=9.5, alignment=TA_CENTER, textColor=rl_colors.HexColor("#0E6E7E"), spaceBefore=12)

    story = []

    # Navy Cover Header Banner
    banner_p = Paragraph(
        f'<font name="Helvetica-Bold" size="16.5" color="#FFFFFF">{content["title"]}</font><br/>'
        f'<font name="Helvetica-Bold" size="9.8" color="#22D3EE">{content["subtitle"]}</font>',
        ParagraphStyle("Ban", leading=20),
    )
    ban_tbl = Table([[banner_p]], colWidths=[W])
    ban_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#111A2B")),
        ("TOPPADDING", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
    ]))
    story.append(ban_tbl)
    story.append(Spacer(1, 7))
    story.append(Paragraph(content["welcome"], st_body))

    # Hero Render (widescreen 2:1 sized so all 4 filament tips fit cleanly on Page 1!)
    im_h = Image.open(hero_jpg)
    hw_ratio = im_h.height / im_h.width
    hero_w = W * 0.78
    story.append(RLImage(str(hero_jpg), width=hero_w, height=hero_w * hw_ratio))
    story.append(Spacer(1, 4))

    # Safety Box
    safe_p = Paragraph(
        f'<font name="Helvetica-Bold" color="#B91C1C">{content["safety_title"]}</font><br/>{content["safety_body"]}',
        ParagraphStyle("Safe", parent=st_body, fontSize=9.2, leading=12.6, spaceAfter=0),
    )
    safe_tbl = Table([[safe_p]], colWidths=[W])
    safe_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#FDF0F1")),
        ("BOX", (0, 0), (-1, -1), 1.2, rl_colors.HexColor("#E06C75")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(safe_tbl)

    # Section 1: Pick Your Plate + Filament
    story.append(Paragraph("1. Pick Your Print Plate & Best Filament", st_h2))
    pl_data = [[Paragraph(h, st_th) for h in ("Plate", "What's On It", "Why Pick It", "Est. Time & Plastic")]]
    for row in content["tools_rows"]:
        pl_data.append([
            Paragraph(row[0], st_cell_b),
            Paragraph(row[1], st_cell_b),
            Paragraph(row[2], st_cell),
            Paragraph(row[3], st_cell),
        ])
    pl_tbl = Table(pl_data, colWidths=[W * 0.11, W * 0.25, W * 0.48, W * 0.16])
    pl_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#162238")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F7FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#D4DCE8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(pl_tbl)
    story.append(Spacer(1, 5))
    for k, v in content["filament_tips"]:
        story.append(Paragraph(f"&bull; <b>{k}</b> {v}", ParagraphStyle("Bul", parent=st_body, fontSize=9.2, leading=12.5, leftIndent=10, spaceAfter=2.5)))

    story.append(PageBreak())

    # Page 2: How It Works + Methods 1 & 2
    story.append(Paragraph("2. How It Works (The 10-Second Secret)", st_h2))
    story.append(Paragraph(content["how_it_works_caption"], st_body))
    im_l = Image.open(fig_lock)
    story.append(RLImage(str(fig_lock), width=W, height=W * (im_l.height / im_l.width)))
    story.append(Spacer(1, 4))

    story.append(Paragraph("3. " + content["method1_title"], st_h2))
    im_s = Image.open(fig_steps)
    story.append(RLImage(str(fig_steps), width=W, height=W * (im_s.height / im_s.width)))
    story.append(Spacer(1, 5))
    for k, v in content["method1_steps"]:
        story.append(Paragraph(f'<font name="Helvetica-Bold" color="#0F5A69">{k}</font> {v}', st_step))

    story.append(PageBreak())

    # Page 3: Method 2 + Troubleshooting + Keepsake Tip + Footer (tight 3-page manual, zero orphan pages!)
    story.append(Paragraph("4. " + content["method2_title"], st_h2))
    story.append(Paragraph(content["method2_intro"], st_body))
    for k, v in content["method2_steps"]:
        story.append(Paragraph(f'<font name="Helvetica-Bold" color="#C05610">{k}</font> {v}', st_step))

    story.append(Spacer(1, 4))
    story.append(Paragraph("5. Quick Troubleshooting & Tricky Clasps", st_h2))
    tr_data = [[Paragraph(h, st_th) for h in ("What's Happening", "Why It Happens", "Easy Fix")]]
    for row in content["troubleshoot_rows"]:
        tr_data.append([Paragraph(row[0], st_cell_b), Paragraph(row[1], st_cell), Paragraph(row[2], st_cell)])
    tr_tbl = Table(tr_data, colWidths=[W * 0.25, W * 0.30, W * 0.45])
    tr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#162238")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F7FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#D4DCE8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(tr_tbl)
    story.append(Spacer(1, 12))

    keep_p = Paragraph(f"<b>{content['keepsake_tip'].split(':', 1)[0]}:</b>{content['keepsake_tip'].split(':', 1)[1]}", st_body)
    keep_tbl = Table([[keep_p]], colWidths=[W])
    keep_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), rl_colors.HexColor("#E8F8F6")),
        ("BOX", (0, 0), (-1, -1), 1.2, rl_colors.HexColor("#14B8A6")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
    ]))
    story.append(keep_tbl)
    story.append(Spacer(1, 14))
    story.append(Paragraph(content["support_footer"], st_foot))

    doc.build(story)
    return out_pdf


# ==============================================================================
# 6. WRITE MODEL_LISTING.md FOR UNIFIED CATALOG SYNC (`cd3d sync`)
# ==============================================================================
def write_model_listing_md(model_dir: Path, qa_report: Dict) -> Path:
    stats = qa_report.get("slicer_stats", {})
    p1 = stats.get("1") or stats.get(1) or {}
    p2 = stats.get("2") or stats.get(2) or {}
    p3 = stats.get("3") or stats.get(3) or {}

    md = f"""# MW_262 — Festival Wristband Keepsake Remover (2-Tool Max-Strength Kit)

- **MW ID:** `MW_262`
- **Category:** `Viral / Utility` (Everyday Carry & Festival Keepsake Tool)
- **Status:** `CAD & 3-Plate Max-Strength .3mf Audited (Awaiting Test Print Photos)`
- **Created:** `{datetime.date.today().isoformat()}`
- **Canonical Recipe:** `models/hero_props/build_mw262_festival_wristband_remover.py`
- **Manual & Render Script:** `models/hero_props/build_mw262_manual_and_renders.py`

## Included Designs (2 Proven Concepts Only)
1. **Tool 1 — Quill Collar (`MW262_1_Quill_Collar_mm.stl`):** One-piece ergonomic slip-on C-sleeve with 10-ring smooth concave neck stress-relief fillet, 0.44 mm solid wall (`OD 6.04 mm`, `ID 5.16 mm`), 35° slanted blunted quill nose, flared V-mouth ribbon entry, and `4.8 mm` keychain eyelet.
2. **Tool 2 — Flat-Print Clamshell (`MW262_2A_Clamshell_Lower_Half_mm.stl` + `MW262_2B_Clamshell_Upper_Half_mm.stl`):** Strongest possible pure-FDM version — both halves print flat concave-up so 100% of fibers run lengthwise down the nose (`0.40 mm` 3-layer floor, `0.44 mm` walls, `OD 5.98 mm` closed), with 4 root-filleted alignment pins (`0.20 mm` slip-snug fit) and coaxial dual rear keyring lock holes.

## 3-Plate Max-Strength Native Bambu `.3mf`
- **File:** `06_Bambu_3MF_Profile/MW_262_Festival_Wristband_Keepsake_Remover_3Plate_MaxStrength.3mf`
- **Plate 1:** Tool 1 Only — Quill Collar (`{p1.get('print_time_str', 'N/A')}`, `{p1.get('filament_g', 'N/A')} g`)
- **Plate 2:** Tool 2 Only — Flat-Print Clamshell (`{p2.get('print_time_str', 'N/A')}`, `{p2.get('filament_g', 'N/A')} g`)
- **Plate 3:** Combo Plate — Both Tools Together (`{p3.get('print_time_str', 'N/A')}`, `{p3.get('filament_g', 'N/A')} g`)
- **Max-Strength Settings Baked In:** `0.12 mm` layers (`0.16 mm` 1st layer = 3 exact floor layers), `6` wall loops, `100%` aligned-rectilinear infill at `0°` longitudinally, `8` top/bottom shell layers, Arachne + Detect Thin Wall ON, `50/70 mm/s` slow-hot outer/inner walls, `0` supports, `no_brim`.

## Included User Manual (Word + PDF)
- `08_Build_Guide/MW_262_Festival_Wristband_Remover_User_Manual.docx`
- `08_Build_Guide/MW_262_Festival_Wristband_Remover_User_Manual.pdf`
"""
    p = model_dir / "MODEL_LISTING.md"
    p.write_text(md, encoding="utf-8")
    return p


def main() -> int:
    model_dir = Path(find_drive_root()) / "04_MakerWorld_Models" / "MW_262_Festival_Wristband_Keepsake_Remover"
    qa_report = json.loads((model_dir / "QA_REPORT.json").read_text(encoding="utf-8"))
    meta = json.loads((model_dir / "_build_meta.json").read_text(encoding="utf-8"))
    T_b_closed = np.asarray(meta["T_b_closed"], dtype=np.float64)

    img_dir = model_dir / "02_Paint_And_Finish_Concepts"
    doc_dir = model_dir / "08_Build_Guide"
    doc_dir.mkdir(parents=True, exist_ok=True)

    print("1. Rendering Blender 5.2 Cycles Hero Image...")
    hero_jpg = render_hero_image(model_dir, T_b_closed)
    print(f"   -> {hero_jpg}")

    print("2. Drawing Vector-Style How-It-Works & 4-Step Illustrations...")
    fig_lock = draw_how_lock_works_diagram(img_dir / "MW_262_Diagram_How_It_Works.png")
    fig_steps = draw_4step_visual_strip(img_dir / "MW_262_Diagram_4Step_Guide.png")
    print(f"   -> {fig_lock}")
    print(f"   -> {fig_steps}")

    print("3. Compiling Plain-English Manual & Running Banned-Jargon Check...")
    content = build_manual_content(qa_report)

    print("4. Generating Word (.docx) & PDF (.pdf) User Manuals...")
    out_docx = generate_docx_manual(
        content, hero_jpg, fig_lock, fig_steps,
        doc_dir / "MW_262_Festival_Wristband_Remover_User_Manual.docx",
    )
    out_pdf = generate_pdf_manual(
        content, hero_jpg, fig_lock, fig_steps,
        doc_dir / "MW_262_Festival_Wristband_Remover_User_Manual.pdf",
    )
    print(f"   -> DOCX: {out_docx}")
    print(f"   -> PDF:  {out_pdf}")

    print("5. Writing MODEL_LISTING.md...")
    listing_p = write_model_listing_md(model_dir, qa_report)
    print(f"   -> {listing_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
