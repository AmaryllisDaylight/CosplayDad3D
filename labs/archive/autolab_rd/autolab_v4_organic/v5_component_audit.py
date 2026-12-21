#!/usr/bin/env python3
"""
AutoLab V5 Component 3-Angle Neutral Matte Clay Audit Renderer
==============================================================
Renders all standalone V5 Blender Multires anatomical sub-meshes from 3 revealing
neutral matte clay angles (`Front / 3-4 Oblique / 74° Profile`) in ONE fast Cycles
OPTIX pass (28 samples) and composes a single compact proof board for visual inspection
BEFORE weapon assembly.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break


def _blender_audit_source() -> str:
    return r'''
import json, math, sys, bpy, mathutils
from pathlib import Path

def make_clay():
    m = bpy.data.materials.new("V5Clay")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 12.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.11, 0.12, 0.14, 1.0)
    mix.inputs["B"].default_value = (0.50, 0.51, 0.54, 1.0)
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.56
    return m

def setup_scene(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(samples)
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dt)
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                pass
    except Exception:
        sc.cycles.device = "CPU"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.16
    return sc

cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
samples = min(36, int(cfg.get("samples", 28)))
for item in cfg["items"]:
    stl_p = item["stl"]
    if not Path(stl_p).is_file():
        continue
    sc = setup_scene(samples)
    bpy.ops.wm.stl_import(filepath=stl_p)
    obj = [o for o in sc.objects if o.type == "MESH"][0]
    for p in obj.data.polygons:
        p.use_smooth = True
    es = obj.modifiers.new("ES", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(42.0)
    obj.data.materials.clear()
    obj.data.materials.append(make_clay())
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
    cx, cy, cz = 0.5*(min(xs)+max(xs)), 0.5*(min(ys)+max(ys)), 0.5*(min(zs)+max(zs))
    obj.location = (-cx, -cy, -cz)
    dx, dy, dz = max(10.0, max(xs)-min(xs)), max(10.0, max(ys)-min(ys)), max(10.0, max(zs)-min(zs))
    span = max(dx, dy, dz)

    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bg.inputs["Strength"].default_value = 0.45

    d = span * 2.1
    be = d * d * 4.5
    tp = mathutils.Vector((0, 0, 0))
    def area(n, loc, e, sx, sy, col):
        ld = bpy.data.lights.new(n, "AREA")
        ld.shape = "RECTANGLE"; ld.energy = e; ld.size = sx; ld.size_y = sy; ld.color = col
        lo = bpy.data.objects.new(n, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    # Dramatic raking key + subtle fill + rim so every micro-scale/fur-strand/suture pops!
    area("Key", (-d*0.95, -d*0.85, d*0.42), be*2.3, span*0.50, span*1.2, (1.0, 0.97, 0.92))
    area("Fill", (d*1.10, -d*0.60, -d*0.15), be*0.45, span*0.90, span*1.2, (0.84, 0.91, 1.0))
    area("Rim", (d*0.55, d*1.15, d*0.35), be*1.65, span*0.55, span*1.2, (1.0, 0.93, 0.84))
    area("BackKey", (d*0.75, d*0.95, d*0.40), be*1.15, span*0.55, span*1.2, (0.95, 0.97, 1.0))

    cd = bpy.data.cameras.new("C")
    cd.lens = 85.0; cd.sensor_width = 36.0; cd.sensor_height = 24.0; cd.sensor_fit = "VERTICAL"
    cd.clip_start = max(0.1, span*0.002); cd.clip_end = max(12000.0, span*25.0)
    co = bpy.data.objects.new("C", cd); sc.collection.objects.link(co); sc.camera = co
    sc.render.image_settings.file_format = "PNG"
    sc.render.resolution_x = 480; sc.render.resolution_y = 480
    tan_v = (cd.sensor_height * 0.5) / cd.lens
    dist = (0.5 * span * 1.18) / tan_v + 0.42 * span

    for idx, (az, el) in enumerate(item["views"]):
        ar, er = math.radians(az), math.radians(el)
        co.location = (
            dist * math.cos(er) * math.sin(ar),
            -dist * math.cos(er) * math.cos(ar),
            dist * math.sin(er),
        )
        co.rotation_euler = (tp - co.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = item["out_prefix"] + f"_v{idx}.png"
        bpy.ops.render.render(write_still=True)
'''


def render_v5_component_sheet(comp_dir: Path, tag: str = "R0", samples: int = 28, prefix: str = "v5") -> Path:
    from PIL import Image, ImageDraw, ImageFont
    from cosplaydad.config import find_blender_exe

    comp_dir = Path(comp_dir).resolve()
    specs = [
        ("DRAGON HEAD (O1)", f"{prefix}_dragon_head_right.stl", [(0.0, 4.0), (42.0, 12.0), (84.0, 6.0)], ["SIDE PROFILE", "3/4 ROARING MAW", "FRONT MAW & HORNS"]),
        ("DRAGON CLAW POMMEL (O1)", f"{prefix}_dragon_claw_pommel.stl", [(0.0, 8.0), (-36.0, 14.0), (45.0, -14.0)], ["FRONT CLAWS", "3/4 KNUCKLES", "UNDERSIDE TALONS"]),
        ("FENRIR WOLF POMMEL (O2)", f"{prefix}_fenrir_wolf_pommel.stl", [(0.0, 4.0), (-34.0, 10.0), (76.0, 6.0)], ["FRONT FACE", "3/4 OBLIQUE", "76° PROFILE"]),
        ("WOLF CHEEK MEDALLION (O2)", f"{prefix}_wolf_cheek_medallion.stl", [(180.0, 4.0), (146.0, 12.0), (108.0, 6.0)], ["FRONT RELIEF", "3/4 RELIEF", "OBLIQUE DEPTH"]),
        ("HOLLOW STAG SKULL (O3)", f"{prefix}_stag_skull.stl", [(0.0, 5.0), (-38.0, 12.0), (78.0, 6.0)], ["FRONT OSTEOLOGY", "3/4 ORBIT & SEPTUM", "78° PROFILE"]),
        ("FLUTED LYRE ANTLERS (O3)", f"{prefix}_stag_antlers.stl", [(0.0, 6.0), (-34.0, 12.0), (76.0, 6.0)], ["FRONT LYRE", "3/4 BURRS & TINES", "76° PROFILE"]),
        ("DRUID LEAF-VINE ARCH (O3)", f"{prefix}_druid_vines.stl", [(0.0, 6.0), (-36.0, 14.0), (76.0, 6.0)], ["FRONT VINES", "3/4 LEAVES & CLASP", "76° PROFILE"]),
    ]
    items = []
    for title, fname, views, vlabels in specs:
        stl_p = comp_dir / fname
        if stl_p.is_file():
            items.append({
                "title": title,
                "stl": str(stl_p),
                "views": views,
                "vlabels": vlabels,
                "out_prefix": str(comp_dir / f"_clay_{stl_p.stem}_{tag}"),
            })

    bscript = comp_dir / "_v5_comp_clay_render.py"
    bscript.write_text(_blender_audit_source(), encoding="utf-8")
    t0 = time.perf_counter()
    res = subprocess.run(
        [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(bscript), "--", json.dumps({"samples": samples, "items": items})],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Component clay audit render failed:\n{res.stderr[-1600:]}")
    print(f"[V5_COMP_AUDIT] Rendered {len(items)} components x 3 angles in {time.perf_counter()-t0:.1f}s")

    # Stitch into a crisp single inspection sheet (`1460 x (340*N + 56)`)
    tw, th = 460, 340
    hdr_h = 54
    row_hdr = 28
    W = tw * 3 + 28
    H = hdr_h + len(items) * (th + row_hdr + 8) + 12
    board = Image.new("RGB", (W, H), (16, 19, 24))
    draw = ImageDraw.Draw(board)
    f_big = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)
    f_med = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 15)
    f_sm = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 13)
    draw.text((16, 14), f"AUTOLAB V5 RAW BLENDER MULTIRES ANATOMY — 3-ANGLE MATTE CLAY AUDIT ({tag})", fill=(246, 222, 150), font=f_big)

    y = hdr_h
    for it in items:
        draw.rectangle([10, y, W - 10, y + row_hdr], fill=(28, 34, 44))
        draw.text((18, y + 6), it["title"], fill=(120, 215, 255), font=f_med)
        y += row_hdr
        for vi, vl in enumerate(it["vlabels"]):
            p = Path(it["out_prefix"] + f"_v{vi}.png")
            if p.is_file():
                im = Image.open(p).convert("RGB")
                sc = min(tw / im.width, th / im.height)
                nw, nh = int(im.width * sc), int(im.height * sc)
                im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
                tile = Image.new("RGB", (tw, th), (210, 214, 220))
                tile.paste(im_r, ((tw - nw) // 2, (th - nh) // 2))
                x0 = 10 + vi * (tw + 4)
                board.paste(tile, (x0, y))
                draw.rectangle([x0, y + th - 22, x0 + 210, y + th], fill=(18, 22, 28))
                draw.text((x0 + 8, y + th - 19), vl, fill=(226, 232, 242), font=f_sm)
                p.unlink(missing_ok=True)
        y += th + 8

    out_jpg = comp_dir / f"v5_components_clay_sheet_{tag}.jpg"
    board.save(out_jpg, quality=92)
    print(f"[V5_COMP_AUDIT] Saved {out_jpg}")
    return out_jpg


if __name__ == "__main__":
    from cosplaydad.config import find_drive_root

    comp_d = find_drive_root() / "06_Parametric_Suites" / "13_AutoLab_V4_Organic_Sculpt" / "03_V5_Anatomical_Multires" / "00_Components"
    tag = sys.argv[1] if len(sys.argv) > 1 else "R0"
    prefix = sys.argv[2] if len(sys.argv) > 2 else "v5"
    render_v5_component_sheet(comp_d, tag=tag, samples=28, prefix=prefix)
