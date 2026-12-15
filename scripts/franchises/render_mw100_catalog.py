#!/usr/bin/env python3
"""
Headless Blender 5.2 Complete Catalog Proof Sheet Renderer.
Works generically on ANY MW_100-Cxxx character folder (`ACCESSORY_MANIFEST.json`)!
Renders a Front+3/4 Show-Face Catalog AND Rear Mount Rig check for every unique STL.
"""

import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

# Read target char_dir from CLI after '--'
argv = sys.argv
if "--" in argv:
    idx = argv.index("--")
    CHAR_DIR = Path(argv[idx + 1])
    OUT_DIR = Path(argv[idx + 2])
else:
    raise SystemExit("Usage: blender --background --python render_mw100_catalog.py -- <char_dir> <out_dir>")

OUT_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST = json.loads((CHAR_DIR / "ACCESSORY_MANIFEST.json").read_text(encoding="utf-8"))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(res_x=420, res_y=420, color=(0.76, 0.78, 0.85)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "studio.sl"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = color
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 1.65
    scene.display.shading.cavity_valley_factor = 1.85
    scene.display.shading.show_specular_highlight = True

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.color = (0.10, 0.11, 0.15)


def import_stl(path: Path, loc=(0, 0, 0), rot_deg=(0, 0, 0), smooth_curved=False):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.location = Vector(loc)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    for p in obj.data.polygons:
        p.use_smooth = smooth_curved
    return obj


def frame_camera(cam, objs, elev_deg, azim_deg, pad=1.22):
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        for corner in o.bound_box:
            pts.append(o.matrix_world @ Vector(corner))
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = 0.5 * (mn + mx)
    ext = mx - mn
    span = max(ext.x, ext.y, ext.z, 10.0)

    el = math.radians(elev_deg)
    az = math.radians(azim_deg)
    dist = span * 3.0
    cam_pos = center + Vector((
        dist * math.cos(el) * math.sin(az),
        -dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cam.location = cam_pos
    direction = center - cam_pos
    up = "Y" if abs(elev_deg) > 85 else "Z"
    cam.rotation_euler = direction.to_track_quat("-Z", up).to_euler()
    cam.data.type = "ORTHO"
    cam.data.clip_start = 0.5
    cam.data.clip_end = max(10000.0, dist * 10.0)
    mat = cam.matrix_world.inverted()
    proj = [mat @ p for p in pts]
    px = max(p.x for p in proj) - min(p.x for p in proj)
    py = max(p.y for p in proj) - min(p.y for p in proj)
    scene = bpy.context.scene
    aspect = float(scene.render.resolution_x) / max(1.0, float(scene.render.resolution_y))
    cam.data.ortho_scale = max(px, py * aspect) * pad


def _resolve_stl_path(p: dict) -> Path:
    raw_path = p.get("path")
    if raw_path:
        cand = Path(raw_path)
        if cand.exists():
            return cand
    return CHAR_DIR / "05_Final_STL_Under500k" / p["file"]


def main():
    pieces = MANIFEST["pieces"]
    if not pieces:
        print(f"No pieces in manifest for {MANIFEST.get('project_id', CHAR_DIR.name)}")
        return

    for p in pieces:
        uid = p["id"]
        stl_path = _resolve_stl_path(p)
        curved = bool(p.get("curved_mw99_style", False))
        # Render 3/4 Hero Front + Flipped Rear Mount
        views = [
            ("hero", 48.0 if not curved else 32.0, 22.0 if not curved else 32.0, False),
            ("back", 62.0 if not curved else 34.0, 18.0 if not curved else 25.0, True),
        ]
        for vname, el, az, flip in views:
            clear_scene()
            setup_render(360, 360)
            rot = (0.0, 180.0, 0.0) if flip else (0.0, 0.0, 0.0)
            obj = import_stl(stl_path, rot_deg=rot, smooth_curved=False)
            cam_d = bpy.data.cameras.new("Cam")
            cam = bpy.data.objects.new("Cam", cam_d)
            bpy.context.collection.objects.link(cam)
            bpy.context.scene.camera = cam
            frame_camera(cam, [obj], el, az, pad=1.20)
            bpy.context.scene.render.filepath = str(OUT_DIR / f"{uid}_{vname}.png")
            bpy.ops.render.render(write_still=True)

    # Also render a Hero Flat-Lay Group Shot of ALL unique STLs neatly arrayed on a dark velvet studio plate!
    clear_scene()
    setup_render(1600, 1000, color=(0.80, 0.82, 0.88))
    cols = 7 if len(pieces) > 15 else 5
    max_dx = max((float(p["dims_mm"][0]) for p in pieces if p.get("dims_mm")), default=50.0)
    max_dy = max((float(p["dims_mm"][1]) for p in pieces if p.get("dims_mm")), default=68.0)
    spacing_x = max(68.0, max_dx + 18.0)
    spacing_y = max(88.0, max_dy + 20.0)
    objs = []
    for i, p in enumerate(pieces):
        r, c = divmod(i, cols)
        obj = import_stl(_resolve_stl_path(p), loc=(c * spacing_x, -r * spacing_y, 0.0))
        objs.append(obj)
    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    frame_camera(cam, objs, 62.0, 0.0, pad=1.12)
    bpy.context.scene.render.filepath = str(OUT_DIR / "_GROUP_HERO.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {len(pieces)} PIECES + GROUP HERO FOR {MANIFEST['project_id']}")


if __name__ == "__main__":
    main()
