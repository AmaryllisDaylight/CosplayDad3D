#!/usr/bin/env python3
"""
Ultra-Close Multi-Section Macro Inspection Rig (`cosplaydad.cad.macro_audit_rig`)
=================================================================================
Graduated permanent `@CosplayDad3D` / AutoLab telephoto macro inspection engine
(`cd3d macro-audit <in.stl> [--preset auto|wall|ruin_l|generic]`).

Built from the core lesson of IB04 Cycles 0-7: wide zoomed-out hero renders hide
faceted curves, sterile flat surfaces, tilted fasteners, weak welds, and clumsy
damage. This rig renders 6 tight flat-shaded (`use_smooth=False`) 45-65 mm FOV
small-section crops with dual raking Front/Rear studio sun lighting plus a 2x2
Context & Dual Overhang Heatmap (`red = >50 deg`) and header-stripped blind A/B
comparison sheets for fail-closed Flash + Pro judging!

Zero imports from `labs/` (strict CAD core layer purity).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import trimesh
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

_BLENDER_MACRO_WORKER = r'''
import bpy
import json
import math
import sys
from mathutils import Euler, Vector

argv = sys.argv
cfg = json.loads(open(argv[argv.index("--") + 1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type in ("OPTIX", "CUDA"))
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = int(cfg.get("samples", 38))
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.74, 0.76, 0.79, 1.0)
bg.inputs[1].default_value = 0.36

clay_mat = bpy.data.materials.new("MacroClay")
clay_mat.use_nodes = True
bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.36, 0.365, 0.38, 1.0)
bsdf.inputs["Roughness"].default_value = 0.44

ov_mat = bpy.data.materials.new("OverhangHeatmap")
ov_mat.use_nodes = True
nt = ov_mat.node_tree
nodes, links = nt.nodes, nt.links
bsdf2 = nodes.get("Principled BSDF")
bsdf2.inputs["Roughness"].default_value = 0.42
geom = nodes.new("ShaderNodeNewGeometry")
sep = nodes.new("ShaderNodeSeparateXYZ")
sep_p = nodes.new("ShaderNodeSeparateXYZ")
gt_z = nodes.new("ShaderNodeMath"); gt_z.operation = "GREATER_THAN"; gt_z.inputs[1].default_value = 0.85
lt_nz = nodes.new("ShaderNodeMath"); lt_nz.operation = "LESS_THAN"; lt_nz.inputs[1].default_value = -0.643
mul = nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
mix = nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mix.inputs[6].default_value = (0.34, 0.355, 0.38, 1.0)
mix.inputs[7].default_value = (0.98, 0.05, 0.04, 1.0)
links.new(geom.outputs["Normal"], sep.inputs["Vector"])
links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
links.new(sep_p.outputs["Z"], gt_z.inputs[0])
links.new(sep.outputs["Z"], lt_nz.inputs[0])
links.new(gt_z.outputs["Value"], mul.inputs[0])
links.new(lt_nz.outputs["Value"], mul.inputs[1])
links.new(mul.outputs["Value"], mix.inputs["Factor"])
links.new(mix.outputs[2], bsdf2.inputs["Base Color"])

def add_sun(name, energy, rot_deg, angle_deg=1.8):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(lo)
    return lo

sun_front = add_sun("FrontKey", 3.6, (54.0, 12.0, -48.0), 1.6)
sun_rear = add_sun("RearKey", 0.0, (54.0, 12.0, 132.0), 1.6)
add_sun("SoftFill", 1.15, (32.0, -20.0, 42.0), 12.0)

cam_d = bpy.data.cameras.new("Cam")
cam_d.clip_start = 1.0
cam_d.clip_end = 6000.0
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim(target, az_deg, el_deg, dist, lens=90.0):
    cam_d.lens = lens
    az, el = math.radians(az_deg), math.radians(el_deg)
    cam_o.location = Vector((
        target[0] + dist * math.cos(el) * math.sin(az),
        target[1] - dist * math.cos(el) * math.cos(az),
        target[2] + dist * math.sin(el),
    ))
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.wm.stl_import(filepath=cfg["stl_path"])
obj = bpy.context.active_object
for p in obj.data.polygons:
    p.use_smooth = False
obj.data.materials.clear()
obj.data.materials.append(clay_mat)

pts_bb = [obj.matrix_world @ Vector(b) for b in obj.bound_box]
cx = 0.5 * (min(p.x for p in pts_bb) + max(p.x for p in pts_bb))
cy = 0.5 * (min(p.y for p in pts_bb) + max(p.y for p in pts_bb))
zmin = min(p.z for p in pts_bb)

bpy.ops.mesh.primitive_plane_add(size=1800.0, location=(cx, cy, zmin - 0.05))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Floor")
fmat.use_nodes = True
fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.135, 0.155, 1.0)
fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
floor.data.materials.append(fmat)

def render_shot(shot, res_x, res_y):
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    use_heat = bool(shot.get("heatmap", False))
    obj.data.materials.clear()
    obj.data.materials.append(ov_mat if use_heat else clay_mat)
    rear_lit = bool(shot.get("rear_light", False))
    sun_front.data.energy = 1.0 if rear_lit else 3.6
    sun_rear.data.energy = 3.6 if rear_lit else 1.0
    aim(shot["target"], float(shot["az"]), float(shot["el"]), float(shot["dist"]), float(shot.get("lens", 90.0)))
    scene.render.filepath = shot["out"]
    bpy.ops.render.render(write_still=True)

for s in cfg["macro_shots"]:
    render_shot(s, int(cfg.get("macro_w", 840)), int(cfg.get("macro_h", 640)))

for s in cfg["context_shots"]:
    render_shot(s, int(cfg.get("ctx_w", 880)), int(cfg.get("ctx_h", 580)))
'''


def _load_fonts() -> Tuple[Any, Any]:
    try:
        return ImageFont.truetype("consolab.ttf", 22), ImageFont.truetype("consolab.ttf", 16)
    except Exception:
        f = ImageFont.load_default()
        return f, f


def build_auto_macro_shots_for_stl(
    stl_path: Path,
    preset: str = "auto",
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Generate 6 tight macro crops (~50-65 mm FOV) + 4 context/heatmap shots from an STL's exact bounding box."""
    tm = trimesh.load(str(stl_path), force="mesh")
    bmin = tm.bounds[0]
    bmax = tm.bounds[1]
    dx, dy, dz = float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1]), float(bmax[2] - bmin[2])
    span = max(dx, dy, dz, 30.0)
    x0, y0, z0 = float(bmin[0]), float(bmin[1]), float(bmin[2])
    cx, cy, cz = x0 + 0.5 * dx, y0 + 0.5 * dy, z0 + 0.48 * dz

    eff = preset.lower().strip()
    if eff == "auto":
        if dz > 110.0 and dy > 90.0:
            eff = "ruin_l"
        elif dx > 1.8 * dy and dz < 80.0:
            eff = "wall"
        else:
            eff = "generic"

    if eff == "ruin_l":
        # 6 surgical 55-70 mm FOV macro crops tailored for tall multi-story Gothic / Fortress L-Ruins!
        macro_shots = [
            {
                "label": "S1. EXTERIOR ASHLAR, BUTTRESS, IRON STRAPS & LANCET",
                "target": [x0 + 0.48 * dx, y0 + 0.04 * dy, z0 + 0.44 * dz],
                "az": -26.0, "el": 12.0, "dist": 165.0, "lens": 88.0, "rear_light": False,
            },
            {
                "label": "S2. SHATTERED SKYLINE, BROKEN MASONRY & FINIALS",
                "target": [x0 + 0.34 * dx, y0 + 0.06 * dy, z0 + 0.72 * dz],
                "az": -34.0, "el": 16.0, "dist": 175.0, "lens": 86.0, "rear_light": False,
            },
            {
                "label": "S3. GROUND PLINTH, QUOINS, CORNICE SEAM & RUBBLE",
                "target": [x0 + 0.36 * dx, y0 + 0.04 * dy, z0 + 0.22 * dz],
                "az": -36.0, "el": 16.0, "dist": 168.0, "lens": 88.0, "rear_light": False,
            },
            {
                "label": "S4. INTERIOR MASONRY, PILASTERS & UTILITY HARDWARE",
                "target": [x0 + 0.42 * dx, y0 + 0.20 * dy, z0 + 0.16 * dz],
                "az": 144.0, "el": 16.0, "dist": 162.0, "lens": 88.0, "rear_light": True,
            },
            {
                "label": "S5. 3in BALCONY FLAGSTONES, BROKEN CLIFF & JOISTS",
                "target": [x0 + 0.56 * dx, y0 + 0.50 * dy, z0 + 0.32 * dz],
                "az": 138.0, "el": 30.0, "dist": 175.0, "lens": 86.0, "rear_light": True,
            },
            {
                "label": "S6. UPPER 6in DECK, CORBELS, TRACERY & STACK SEAM",
                "target": [x0 + 0.40 * dx, y0 + 0.34 * dy, z0 + 0.56 * dz],
                "az": 136.0, "el": 20.0, "dist": 175.0, "lens": 86.0, "rear_light": True,
            },
        ]
        context_shots = [
            {"label": "C1. FULL HERO 3/4 EXTERIOR", "target": [cx, cy, cz], "az": -42.0, "el": 20.0, "dist": span * 1.75, "lens": 50.0, "rear_light": False},
            {"label": "C2. FULL HERO 3/4 INTERIOR & BALCONIES", "target": [cx, cy, cz], "az": 136.0, "el": 24.0, "dist": span * 1.75, "lens": 50.0, "rear_light": True},
            {"label": "C3. EXTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [cx, cy, cz], "az": -32.0, "el": 8.0, "dist": span * 1.72, "lens": 50.0, "rear_light": False, "heatmap": True},
            {"label": "C4. INTERIOR OVERHANG HEATMAP (RED = >50 DEG)", "target": [cx, cy, cz], "az": 142.0, "el": 8.0, "dist": span * 1.72, "lens": 50.0, "rear_light": True, "heatmap": True},
        ]
        return macro_shots, context_shots

    if eff == "wall":
        macro_shots = [
            {"label": "S1. FRONT LEFT ARMOR, FASTENERS & WELDS", "target": [x0 + 0.37 * dx, y0 + 0.14 * dy, z0 + 0.48 * dz], "az": -20.0, "el": 16.0, "dist": 135.0, "lens": 92.0, "rear_light": False},
            {"label": "S2. FRONT BREACH, BROKEN EDGES, REBAR & RUBBLE", "target": [x0 + 0.63 * dx, y0 + 0.14 * dy, z0 + 0.42 * dz], "az": -24.0, "el": 20.0, "dist": 162.0, "lens": 90.0, "rear_light": False},
            {"label": "S3. CONCRETE FORMWORK, BUTTRESS & ARRIS CHIPS", "target": [x0 + 0.22 * dx, y0 + 0.14 * dy, z0 + 0.52 * dz], "az": -42.0, "el": 18.0, "dist": 145.0, "lens": 90.0, "rear_light": False},
            {"label": "S4. REAR LEFT MANWAY / ACCESS HARDWARE", "target": [x0 + 0.36 * dx, y0 + 0.48 * dy, z0 + 0.50 * dz], "az": 158.0, "el": 16.0, "dist": 140.0, "lens": 90.0, "rear_light": True},
            {"label": "S5. REAR RIGHT VALVE, PIPE CURVE & GAUGE", "target": [x0 + 0.82 * dx, y0 + 0.48 * dy, z0 + 0.51 * dz], "az": 162.0, "el": 16.0, "dist": 146.0, "lens": 90.0, "rear_light": True},
            {"label": "S6. REAR STEP CHECKERPLATE, GRATE & SEAM", "target": [x0 + 0.50 * dx, y0 + 0.68 * dy, z0 + 0.29 * dz], "az": 148.0, "el": 34.0, "dist": 158.0, "lens": 90.0, "rear_light": True},
        ]
        context_shots = [
            {"label": "C1. FULL HERO 3/4 FRONT", "target": [cx, cy, cz], "az": -32.0, "el": 24.0, "dist": span * 1.40, "lens": 58.0, "rear_light": False},
            {"label": "C2. FULL HERO 3/4 REAR", "target": [cx, cy, cz], "az": 148.0, "el": 24.0, "dist": span * 1.40, "lens": 58.0, "rear_light": True},
            {"label": "C3. FRONT OVERHANG HEATMAP (RED = >50 DEG)", "target": [cx, cy, cz], "az": -24.0, "el": 8.0, "dist": span * 1.36, "lens": 58.0, "rear_light": False, "heatmap": True},
            {"label": "C4. REAR OVERHANG HEATMAP (RED = >50 DEG)", "target": [cx, cy, cz], "az": 156.0, "el": 8.0, "dist": span * 1.36, "lens": 58.0, "rear_light": True, "heatmap": True},
        ]
        return macro_shots, context_shots

    # Generic 6-section close-up audit preset for any tabletop prop/terrain STL
    d_m = max(95.0, min(185.0, span * 0.72))
    macro_shots = [
        {"label": "S1. FRONT LOWER MACRO", "target": [cx - 0.18 * dx, y0 + 0.20 * dy, z0 + 0.30 * dz], "az": -24.0, "el": 16.0, "dist": d_m, "lens": 90.0, "rear_light": False},
        {"label": "S2. FRONT CENTER MACRO", "target": [cx, y0 + 0.20 * dy, z0 + 0.55 * dz], "az": -18.0, "el": 18.0, "dist": d_m, "lens": 90.0, "rear_light": False},
        {"label": "S3. FRONT EDGE / CORNER MACRO", "target": [cx + 0.22 * dx, y0 + 0.20 * dy, z0 + 0.65 * dz], "az": -44.0, "el": 20.0, "dist": d_m, "lens": 90.0, "rear_light": False},
        {"label": "S4. REAR LEFT MACRO", "target": [cx - 0.18 * dx, y0 + 0.75 * dy, z0 + 0.45 * dz], "az": 154.0, "el": 18.0, "dist": d_m, "lens": 90.0, "rear_light": True},
        {"label": "S5. REAR RIGHT MACRO", "target": [cx + 0.18 * dx, y0 + 0.75 * dy, z0 + 0.45 * dz], "az": 162.0, "el": 18.0, "dist": d_m, "lens": 90.0, "rear_light": True},
        {"label": "S6. TOP / FLOOR DETAIL MACRO", "target": [cx, cy, z0 + 0.40 * dz], "az": 144.0, "el": 36.0, "dist": d_m * 1.08, "lens": 88.0, "rear_light": True},
    ]
    context_shots = [
        {"label": "C1. FULL HERO 3/4 FRONT", "target": [cx, cy, cz], "az": -36.0, "el": 24.0, "dist": span * 1.65, "lens": 52.0, "rear_light": False},
        {"label": "C2. FULL HERO 3/4 REAR", "target": [cx, cy, cz], "az": 144.0, "el": 24.0, "dist": span * 1.65, "lens": 52.0, "rear_light": True},
        {"label": "C3. FRONT OVERHANG HEATMAP (RED = >50 DEG)", "target": [cx, cy, cz], "az": -28.0, "el": 8.0, "dist": span * 1.62, "lens": 52.0, "rear_light": False, "heatmap": True},
        {"label": "C4. REAR OVERHANG HEATMAP (RED = >50 DEG)", "target": [cx, cy, cz], "az": 152.0, "el": 8.0, "dist": span * 1.62, "lens": 52.0, "rear_light": True, "heatmap": True},
    ]
    return macro_shots, context_shots


def render_macro_section_suite(
    stl_path: Path,
    out_dir: Path,
    tag: str,
    banner: str = "",
    *,
    preset: str = "auto",
    macro_shots: Optional[List[Dict[str, Any]]] = None,
    context_shots: Optional[List[Dict[str, Any]]] = None,
    samples: int = 38,
) -> Dict[str, Path]:
    """Render 3x2 labeled macro sheet, 3x2 blind macro sheet, and 2x2 context+heatmap sheet."""
    stl_path = Path(stl_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    auto_m, auto_c = build_auto_macro_shots_for_stl(stl_path, preset=preset)
    m_shots = [dict(s) for s in (macro_shots or auto_m)]
    c_shots = [dict(s) for s in (context_shots or auto_c)]

    with tempfile.TemporaryDirectory(prefix=f"macro_rig_{tag}_") as td:
        tdir = Path(td)
        for i, s in enumerate(m_shots):
            s["out"] = str(tdir / f"m_{i}.png")
        for i, s in enumerate(c_shots):
            s["out"] = str(tdir / f"c_{i}.png")

        cfg_p = tdir / "cfg.json"
        sc_p = tdir / "worker.py"
        cfg_p.write_text(json.dumps({
            "stl_path": str(stl_path),
            "macro_shots": m_shots,
            "context_shots": c_shots,
            "samples": int(samples),
            "macro_w": 840,
            "macro_h": 640,
            "ctx_w": 880,
            "ctx_h": 580,
        }, indent=2), encoding="utf-8")
        sc_p.write_text(_BLENDER_MACRO_WORKER, encoding="utf-8")

        blender = find_blender_exe()
        with acquire_blender_gpu_lock():
            cp = subprocess.run(
                [str(blender), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cfg_p)],
                capture_output=True, text=True, check=False,
            )
        if cp.returncode != 0:
            raise RuntimeError(f"Macro audit render failed:\n{cp.stderr[-1500:]}")

        fh, fb = _load_fonts()
        mw, mh, pad, hdr, bar = 840, 640, 12, 50, 30

        sheet = Image.new("RGB", (pad * 4 + mw * 3, hdr + pad * 3 + (mh + bar) * 2), (16, 18, 24))
        dr = ImageDraw.Draw(sheet)
        dr.text((pad, 12), f"{tag} MACRO SECTIONS (FLAT CLAY)  |  {banner}", fill=(246, 220, 142), font=fh)
        for idx, s in enumerate(m_shots[:6]):
            col, row = idx % 3, idx // 3
            x0 = pad + col * (mw + pad)
            y0 = hdr + pad + row * (mh + bar + pad)
            dr.rectangle([x0, y0, x0 + mw, y0 + bar], fill=(30, 34, 44))
            dr.text((x0 + 8, y0 + 6), s["label"], fill=(235, 240, 250), font=fb)
            im = Image.open(s["out"]).convert("RGB").resize((mw, mh), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0, y0 + bar))
        macro_jpg = out_dir / f"{tag}_MACRO_6UP.jpg"
        sheet.save(macro_jpg, "JPEG", quality=92)

        b_sheet = Image.new("RGB", (pad * 4 + mw * 3, pad * 3 + mh * 2), (16, 18, 24))
        for idx, s in enumerate(m_shots[:6]):
            col, row = idx % 3, idx // 3
            x0 = pad + col * (mw + pad)
            y0 = pad + row * (mh + pad)
            im = Image.open(s["out"]).convert("RGB").resize((mw, mh), Image.Resampling.LANCZOS)
            b_sheet.paste(im, (x0, y0))
        blind_jpg = out_dir / f"{tag}_MACRO_BLIND.jpg"
        b_sheet.save(blind_jpg, "JPEG", quality=92)

        cw, ch = 880, 580
        csheet = Image.new("RGB", (pad * 3 + cw * 2, hdr + pad * 3 + (ch + bar) * 2), (16, 18, 24))
        cd = ImageDraw.Draw(csheet)
        cd.text((pad, 12), f"{tag} CONTEXT & OVERHANG TRUTH  |  {banner}", fill=(246, 220, 142), font=fh)
        for idx, s in enumerate(c_shots[:4]):
            col, row = idx % 2, idx // 2
            x0 = pad + col * (cw + pad)
            y0 = hdr + pad + row * (ch + bar + pad)
            cd.rectangle([x0, y0, x0 + cw, y0 + bar], fill=(30, 34, 44))
            cd.text((x0 + 8, y0 + 6), s["label"], fill=(235, 240, 250), font=fb)
            im = Image.open(s["out"]).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            csheet.paste(im, (x0, y0 + bar))
        ctx_jpg = out_dir / f"{tag}_CONTEXT_AND_HEATMAP.jpg"
        csheet.save(ctx_jpg, "JPEG", quality=92)

        return {
            "macro_6up": macro_jpg,
            "macro_blind": blind_jpg,
            "context_heatmap": ctx_jpg,
        }


def compose_blind_macro_ab(
    img_a: Path,
    img_b: Path,
    out_jpg: Path,
    *,
    swap: bool = False,
) -> Dict[str, Any]:
    """Stack two headerless 3x2 blind macro sheets vertically as OPTION A vs OPTION B."""
    left_p, right_p = (img_b, img_a) if swap else (img_a, img_b)
    ia = Image.open(left_p).convert("RGB")
    ib = Image.open(right_p).convert("RGB")
    tw = 1800
    ha = int(round(ia.height * tw / ia.width))
    hb = int(round(ib.height * tw / ib.width))
    ia = ia.resize((tw, ha), Image.Resampling.LANCZOS)
    ib = ib.resize((tw, hb), Image.Resampling.LANCZOS)
    fh, _ = _load_fonts()
    bar, pad = 44, 14
    canvas = Image.new("RGB", (tw + pad * 2, ha + hb + bar * 2 + pad * 3), (14, 16, 22))
    dr = ImageDraw.Draw(canvas)
    dr.rectangle([pad, pad, pad + tw, pad + bar], fill=(38, 46, 62))
    dr.text((pad + 16, pad + 10), "OPTION A  (6 Tight Flat-Shaded Macro Crops — Top Row Exterior, Bottom Row Interior/Rear)", fill=(250, 232, 160), font=fh)
    canvas.paste(ia, (pad, pad + bar))
    y_b = pad * 2 + bar + ha
    dr.rectangle([pad, y_b, pad + tw, y_b + bar], fill=(38, 46, 62))
    dr.text((pad + 16, y_b + 10), "OPTION B  (6 Tight Flat-Shaded Macro Crops — Top Row Exterior, Bottom Row Interior/Rear)", fill=(250, 232, 160), font=fh)
    canvas.paste(ib, (pad, y_b + bar))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, "JPEG", quality=92)
    return {
        "out": str(out_jpg),
        "key": {"A": "B_cand" if swap else "A_cand", "B": "A_cand" if swap else "B_cand"},
        "swapped": swap,
    }


def compose_macro_before_after(
    before_jpg: Path,
    after_jpg: Path,
    out_jpg: Path,
    *,
    before_label: str = "BEFORE (Baseline Macro Crops)",
    after_label: str = "AFTER (Converged Champion Macro Crops)",
) -> Path:
    """Stack Before vs After 6-up macro sheets for clean side-by-side evolution proof."""
    im_b = Image.open(before_jpg).convert("RGB")
    im_a = Image.open(after_jpg).convert("RGB")
    tw = 1920
    hb = int(round(im_b.height * tw / im_b.width))
    ha = int(round(im_a.height * tw / im_a.width))
    im_b = im_b.resize((tw, hb), Image.Resampling.LANCZOS)
    im_a = im_a.resize((tw, ha), Image.Resampling.LANCZOS)
    fh, _ = _load_fonts()
    pad, bar = 16, 48
    canvas = Image.new("RGB", (tw + pad * 2, hb + ha + bar * 2 + pad * 3), (12, 14, 20))
    dr = ImageDraw.Draw(canvas)
    dr.rectangle([pad, pad, pad + tw, pad + bar], fill=(70, 32, 34))
    dr.text((pad + 16, pad + 11), before_label, fill=(255, 224, 200), font=fh)
    canvas.paste(im_b, (pad, pad + bar))
    ya = pad * 2 + bar + hb
    dr.rectangle([pad, ya, pad + tw, ya + bar], fill=(28, 68, 44))
    dr.text((pad + 16, ya + 11), after_label, fill=(215, 255, 225), font=fh)
    canvas.paste(im_a, (pad, ya + bar))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, "JPEG", quality=92)
    return out_jpg


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cd3d macro-audit",
        description="Render 6 tight flat-shaded telephoto macro crops + dual overhang heatmap for any STL.",
    )
    ap.add_argument("stl", type=Path, help="Input STL file path")
    ap.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults beside STL)")
    ap.add_argument("--tag", default=None, help="Output filename prefix (defaults to STL stem)")
    ap.add_argument("--preset", default="auto", choices=["auto", "wall", "ruin_l", "generic"], help="Macro camera layout preset")
    ap.add_argument("--banner", default="", help="Optional header banner text")
    ap.add_argument("--samples", type=int, default=38, help="Cycles samples (default: 38)")
    args = ap.parse_args(argv)

    out_dir = args.out_dir or args.stl.parent
    tag = args.tag or args.stl.stem
    res = render_macro_section_suite(
        args.stl, out_dir, tag, banner=args.banner or f"Preset={args.preset}", preset=args.preset, samples=args.samples,
    )
    print(json.dumps({k: str(v) for k, v in res.items()}, indent=2))
    return 0


__all__ = [
    "build_auto_macro_shots_for_stl",
    "render_macro_section_suite",
    "compose_blind_macro_ab",
    "compose_macro_before_after",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())
