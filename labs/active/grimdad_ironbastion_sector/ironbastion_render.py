#!/usr/bin/env python3
"""
Iron Bastion Tournament Sector Suite — Flat-Shaded Slicer-Truth & Macro Studio Renderer
=======================================================================================
Uses Headless Blender 5.2 (Cycles OPTIX/GPU under `acquire_blender_gpu_lock`) to render
honest monochrome flat-shaded Bambu-Slicer-truth studio sheets:
  - 2x2 Overall Audit Sheet (Front 3/4 Hero | Rear/Interior 3/4 | Top-Down / Alternate |
    Overhang Heatmap where red = >50 deg unsupported!)
  - 2x2 4x Extreme Macro Audit Sheet (4 close-up crops inspecting stone/concrete craft,
    joints/dovetails/pins, balcony decks/floors, and underside GrimDad gothic wordmark!)
  - 1x2 Concept vs CAD Side-by-Side Comparison Sheet (for blind Pro/Flash AutoLab judges!)
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

_BLENDER_AUDIT_WORKER = r'''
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

scene.cycles.samples = int(cfg.get("samples", 36))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(cfg.get("res", 880))
scene.render.resolution_y = int(cfg.get("res", 880))
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.76, 0.78, 0.80, 1.0)
bg.inputs[1].default_value = 0.44

slicer_mat = bpy.data.materials.new("BambuSlicerGrey")
slicer_mat.use_nodes = True
bsdf = slicer_mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.31, 0.325, 0.35, 1.0)
bsdf.inputs["Roughness"].default_value = 0.38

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
mix.inputs[6].default_value = (0.31, 0.33, 0.36, 1.0)
mix.inputs[7].default_value = (0.98, 0.06, 0.05, 1.0)
links.new(geom.outputs["Normal"], sep.inputs["Vector"])
links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
links.new(sep_p.outputs["Z"], gt_z.inputs[0])
links.new(sep.outputs["Z"], lt_nz.inputs[0])
links.new(gt_z.outputs["Value"], mul.inputs[0])
links.new(lt_nz.outputs["Value"], mul.inputs[1])
links.new(mul.outputs["Value"], mix.inputs["Factor"])
links.new(mix.outputs[2], bsdf2.inputs["Base Color"])

def add_sun(name, energy, rot_deg, angle_deg=2.2):
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    scene.collection.objects.link(lo)

add_sun("KeySun", 3.4, (44.0, 14.0, -34.0), 2.0)
add_sun("FillSun", 1.25, (28.0, -18.0, 142.0), 8.0)

cam_d = bpy.data.cameras.new("Cam")
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim(target, az_deg, el_deg, dist, lens=52.0):
    cam_d.lens = lens
    az, el = math.radians(az_deg), math.radians(el_deg)
    cam_o.location = Vector((
        target[0] + dist * math.cos(el) * math.sin(az),
        target[1] - dist * math.cos(el) * math.cos(az),
        target[2] + dist * math.sin(el),
    ))
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.mesh.primitive_plane_add(size=1200.0, location=(0, 0, -0.05))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Floor")
fmat.use_nodes = True
fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.145, 0.165, 1.0)
fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
floor.data.materials.append(fmat)

def load_obj(path, mat):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.active_object
    for p in o.data.polygons:
        p.use_smooth = False
    o.data.materials.clear()
    o.data.materials.append(mat)
    pts = [o.matrix_world @ Vector(b) for b in o.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return o, bmin, bmax

obj, bmin, bmax = load_obj(cfg["hero_stl"], slicer_mat)
c = 0.5 * (bmin + bmax)
dx, dy, dz = bmax.x - bmin.x, bmax.y - bmin.y, bmax.z - bmin.z
span = max(dx, dy, dz)

# Primary 3 overall shots + overhang heatmap
for shot in cfg["overall_shots"]:
    t_off = shot.get("target_frac", [0.5, 0.5, 0.48])
    tgt = (bmin.x + dx * t_off[0], bmin.y + dy * t_off[1], bmin.z + dz * t_off[2])
    use_heat = bool(shot.get("heatmap", False))
    obj.data.materials.clear()
    obj.data.materials.append(ov_mat if use_heat else slicer_mat)
    aim(tgt, float(shot["az"]), float(shot["el"]), span * float(shot.get("dist_mult", 1.75)), float(shot.get("lens", 52.0)))
    scene.render.filepath = shot["out"]
    bpy.ops.render.render(write_still=True)

# Reset to grey slicer clay for macro shots
obj.data.materials.clear()
obj.data.materials.append(slicer_mat)
for shot in cfg["macro_shots"]:
    if shot.get("underside_stl"):
        bpy.data.objects.remove(obj, do_unlink=True)
        u_obj, umin, umax = load_obj(shot["underside_stl"], slicer_mat)
        u_obj.rotation_euler = Euler((math.radians(180.0), 0.0, 0.0), "XYZ")
        bpy.context.view_layer.update()
        pts_u = [u_obj.matrix_world @ Vector(v) for v in u_obj.bound_box]
        u_obj.location.z -= min(p.z for p in pts_u)
        bpy.context.view_layer.update()
        pts_u2 = [u_obj.matrix_world @ Vector(v) for v in u_obj.bound_box]
        ux0, ux1 = min(p.x for p in pts_u2), max(p.x for p in pts_u2)
        uy0, uy1 = min(p.y for p in pts_u2), max(p.y for p in pts_u2)
        uz0, uz1 = min(p.z for p in pts_u2), max(p.z for p in pts_u2)
        uc = (0.5 * (ux0 + ux1), 0.5 * (uy0 + uy1), 0.5 * (uz0 + uz1))
        uspan = max(ux1 - ux0, uy1 - uy0)
        aim(uc, float(shot.get("az", 0.0)), float(shot.get("el", 64.0)), uspan * float(shot.get("dist_mult", 1.05)), float(shot.get("lens", 60.0)))
        scene.render.filepath = shot["out"]
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(u_obj, do_unlink=True)
        obj, bmin, bmax = load_obj(cfg["hero_stl"], slicer_mat)
        continue
    t_off = shot.get("target_frac", [0.5, 0.5, 0.5])
    tgt = (bmin.x + dx * t_off[0], bmin.y + dy * t_off[1], bmin.z + dz * t_off[2])
    aim(tgt, float(shot["az"]), float(shot["el"]), span * float(shot.get("dist_mult", 0.62)), float(shot.get("lens", 72.0)))
    scene.render.filepath = shot["out"]
    bpy.ops.render.render(write_still=True)
'''


def _load_fonts() -> Tuple[Any, Any]:
    try:
        return ImageFont.truetype("consolab.ttf", 22), ImageFont.truetype("consolab.ttf", 16)
    except Exception:
        f = ImageFont.load_default()
        return f, f


def render_terrain_audit_pair(
    hero_stl: Path,
    out_dir: Path,
    prefix: str,
    banner: str,
    *,
    underside_stl: Optional[Path] = None,
    overall_shots: Optional[List[Dict[str, Any]]] = None,
    macro_shots: Optional[List[Dict[str, Any]]] = None,
    concept_img: Optional[Path] = None,
    samples: int = 36,
    res: int = 860,
) -> Dict[str, Path]:
    """Render Overall 2x2 + 4x Macro 2x2 + optional Concept-vs-CAD comparison sheets."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ib_render_") as td:
        tdir = Path(td)
        if overall_shots is None:
            overall_shots = [
                {"label": "1. HERO 3/4 EXTERIOR (FLAT SLICER CLAY)", "az": -38.0, "el": 24.0, "dist_mult": 1.72, "lens": 50.0},
                {"label": "2. INTERIOR / PLAYABLE DECK & BACK", "az": 142.0, "el": 26.0, "dist_mult": 1.78, "lens": 50.0},
                {"label": "3. HIGH 3/4 FOOTPRINT & LAYOUT VIEW", "az": 32.0, "el": 48.0, "dist_mult": 1.85, "lens": 50.0},
                {"label": "4. OVERHANG HEATMAP (RED = >50 DEG)", "az": -32.0, "el": 8.0, "dist_mult": 1.76, "lens": 50.0, "heatmap": True},
            ]
        if macro_shots is None:
            macro_shots = [
                {"label": "M1. SURFACE CRAFT 4x MACRO (FRONT)", "az": -24.0, "el": 16.0, "target_frac": [0.45, 0.20, 0.45], "dist_mult": 0.58, "lens": 74.0},
                {"label": "M2. CORNER / SHATTERED BREACH 4x MACRO", "az": -54.0, "el": 22.0, "target_frac": [0.22, 0.25, 0.65], "dist_mult": 0.58, "lens": 74.0},
                {"label": "M3. DECK / JOINT / DETAIL 4x MACRO", "az": 136.0, "el": 28.0, "target_frac": [0.55, 0.55, 0.55], "dist_mult": 0.62, "lens": 70.0},
                {"label": "M4. DEAD-FLAT UNDERSIDE & GRIMDAD MARK", "az": 0.0, "el": 66.0, "dist_mult": 1.02, "lens": 60.0, "underside_stl": str(underside_stl or hero_stl)},
            ]

        o_cfg = []
        for i, s in enumerate(overall_shots):
            d = dict(s)
            d["out"] = str(tdir / f"ov_{i}.png")
            o_cfg.append(d)
        m_cfg = []
        for i, s in enumerate(macro_shots):
            d = dict(s)
            d["out"] = str(tdir / f"mac_{i}.png")
            m_cfg.append(d)

        cfg_path = tdir / "cfg.json"
        script_path = tdir / "worker.py"
        cfg_path.write_text(json.dumps({
            "hero_stl": str(hero_stl),
            "overall_shots": o_cfg,
            "macro_shots": m_cfg,
            "samples": samples,
            "res": res,
        }, indent=2), encoding="utf-8")
        script_path.write_text(_BLENDER_AUDIT_WORKER, encoding="utf-8")

        blender = find_blender_exe()
        with acquire_blender_gpu_lock():
            res_proc = subprocess.run(
                [str(blender), "--background", "--python", str(script_path), "--", str(cfg_path)],
                capture_output=True, text=True, check=False,
            )
        if res_proc.returncode != 0:
            raise RuntimeError(f"Blender render failed:\n{res_proc.stderr[-1500:]}")

        fh, fb = _load_fonts()
        pw, ph, pad, hdr, bar = 860, 860, 14, 54, 32

        def _make_grid(shots_list: List[Dict[str, Any]], title: str, out_jpg: Path) -> Path:
            c = Image.new("RGB", (pad * 3 + pw * 2, hdr + pad * 3 + (ph + bar) * 2), (18, 20, 26))
            d = ImageDraw.Draw(c)
            d.text((pad, 14), title, fill=(246, 220, 142), font=fh)
            for idx, s in enumerate(shots_list[:4]):
                col, row = idx % 2, idx // 2
                x0 = pad + col * (pw + pad)
                y0 = hdr + pad + row * (ph + bar + pad)
                d.rectangle([x0, y0, x0 + pw, y0 + bar], fill=(32, 36, 46))
                d.text((x0 + 10, y0 + 7), s["label"], fill=(235, 240, 250), font=fb)
                im = Image.open(s["out"]).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
                c.paste(im, (x0, y0 + bar))
            c.save(out_jpg, "JPEG", quality=92)
            return out_jpg

        s_overall = _make_grid(o_cfg, f"{prefix} OVERALL AUDIT  |  {banner}", out_dir / f"{prefix}_overall_2x2.jpg")
        s_macro = _make_grid(m_cfg, f"{prefix} 4x FLAT-SHADED MACRO AUDIT  |  {banner}", out_dir / f"{prefix}_macro_2x2.jpg")

        # Save clean single hero clay PNG for CV / blind duels
        hero_png = out_dir / f"{prefix}_hero_clay.png"
        Image.open(o_cfg[0]["out"]).convert("RGB").save(hero_png)

        out_map: Dict[str, Path] = {
            "overall_2x2": s_overall,
            "macro_2x2": s_macro,
            "hero_clay": hero_png,
        }

        if concept_img and Path(concept_img).is_file():
            # Clean blind-friendly 1x3 sheet: Concept | Hero Exterior | Hero Interior + Macro strip
            c3 = Image.new("RGB", (pad * 4 + pw * 3, pad * 2 + ph + bar), (24, 27, 32))
            d3 = ImageDraw.Draw(c3)
            triple = [
                ("TARGET CONCEPT", str(concept_img)),
                ("CAD EXTERIOR (FLAT CLAY)", o_cfg[0]["out"]),
                ("CAD INTERIOR / MACRO", o_cfg[1]["out"]),
            ]
            for i, (lbl, ip) in enumerate(triple):
                x0 = pad + i * (pw + pad)
                d3.rectangle([x0, pad, x0 + pw, pad + bar], fill=(34, 38, 48))
                d3.text((x0 + 10, pad + 7), lbl, fill=(235, 240, 250), font=fb)
                src = Image.open(ip).convert("RGB")
                # Letterbox-fit preserving aspect ratio
                src.thumbnail((pw, ph), Image.Resampling.LANCZOS)
                tile = Image.new("RGB", (pw, ph), (24, 27, 32))
                tile.paste(src, ((pw - src.width) // 2, (ph - src.height) // 2))
                c3.paste(tile, (x0, pad + bar))
            vs_path = out_dir / f"{prefix}_vs_concept_1x3.jpg"
            c3.save(vs_path, "JPEG", quality=92)
            out_map["vs_concept"] = vs_path

        return out_map
