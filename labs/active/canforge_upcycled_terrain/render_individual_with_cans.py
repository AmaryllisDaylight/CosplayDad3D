#!/usr/bin/env python3
"""
CanForge Individual Item-By-Item "With Can In Place" Studio Renderer
(`labs/active/canforge_upcycled_terrain/render_individual_with_cans.py`)
========================================================================
Renders ALL 10 converged Round 4 CanForge pieces (`CF01`–`CF10`) INDIVIDUALLY with exact
real-world-dimension cans clearly seated in place (distinct dark crimson soda can, emerald-black
16oz tallboy energy can, and warm crimson-silver Pringles tube contrasting against crisp matte-gray
3D-printed PLA), so the user can click through every single piece one by one and immediately see
exactly how the household object fits!
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List

import manifold3d as mf

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe, find_drive_root

from cosplaydad.cad.parts.canforge_primitives import stepped_cylinder_hull


def build_coke_can(out_path: Path, height_mm: float = 122.68) -> Path:
    """Exact 211-body / 202-end beverage can (Ø66.04 mm body, Ø54.10 mm chime). 122.7mm=12oz Coke, 157.0mm=16oz Monster."""
    body_top = height_mm - 15.68
    neck_z = height_mm - 2.68
    can = stepped_cylinder_hull([
        (26.5, 0.0),
        (33.02, 7.5),
        (33.02, body_top),
        (26.2, neck_z),
        (27.05, height_mm - 1.68),
        (27.05, height_mm),
        (24.5, height_mm),
    ], segs=64)
    dimple = mf.Manifold.cylinder(4.0, 24.0, 24.0, 48).translate([0.0, 0.0, height_mm - 2.3])
    export_watertight_stl(can - dimple, out_path, keep_largest_island=True, ground_z=True)
    return out_path


def build_pringles_tube(out_path: Path, height_mm: float = 165.0) -> Path:
    """Exact Ø76.00 mm Pringles tube (with subtle metallic bottom seam & top rolled lip)."""
    tube = stepped_cylinder_hull([
        (38.0, 0.0),
        (38.0, height_mm - 2.0),
        (38.5, height_mm - 0.8),
        (38.2, height_mm),
        (36.0, height_mm),
    ], segs=64)
    export_watertight_stl(tube, out_path, keep_largest_island=True, ground_z=True)
    return out_path


BLENDER_INDIVIDUAL_SCRIPT = r'''
import bpy, json, math, sys
from mathutils import Vector, Euler

cfg = json.loads(open(sys.argv[-1], "r", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    scene.cycles.device = "CPU"

scene.cycles.samples = int(cfg.get("samples", 36))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(cfg.get("width", 960))
scene.render.resolution_y = int(cfg.get("height", 960))
scene.render.image_settings.file_format = "PNG"

try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

world = bpy.data.worlds.new("CanForgeVisual")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.052, 0.060, 0.074, 1.0)
    bg.inputs["Strength"].default_value = 0.72

def make_mat(name, rgba, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m

MATS = {
    "print":       make_mat("PrintedPLA",    (0.62, 0.61, 0.58, 1.0), 0.56, 0.02),
    "print_ghost": make_mat("GhostPrint",    (0.32, 0.34, 0.38, 1.0), 0.64, 0.04),
    "coke":        make_mat("CokeRedAlum",   (0.52, 0.045, 0.055, 1.0), 0.24, 0.82),
    "monster":     make_mat("MonsterDark",   (0.05, 0.14, 0.06, 1.0), 0.26, 0.78),
    "pringles":    make_mat("PringlesTube",  (0.11, 0.16, 0.34, 1.0), 0.44, 0.18),
    "floor":       make_mat("StudioFloor",   (0.042, 0.048, 0.058, 1.0), 0.74, 0.05),
}

def import_stl(path, loc, rot_deg, mat_key):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    if mat_key in ("coke", "monster", "pringles"):
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.object.shade_flat()
    obj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
    obj.location = Vector(loc)
    obj.data.materials.clear()
    obj.data.materials.append(MATS[mat_key])
    return obj

for job in cfg["shots"]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    imported = []
    for part in job["parts"]:
        obj = import_stl(part["stl"], part["loc"], part.get("rot_deg", [0, 0, 0]), part["mat"])
        imported.append(obj)

    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    for o in imported:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            xs.append(wc.x); ys.append(wc.y); zs.append(wc.z)
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=span * 2.5, depth=2.0, location=(cx, cy, min(zs) - 1.05))
    fl = bpy.context.active_object
    fl.data.materials.append(MATS["floor"])

    target = Vector((cx, cy, cz))
    d = span * 2.15
    base_e = d * d * 4.6

    def add_light(name, loc, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    add_light("KeyWarm",  (cx - d * 1.15, cy - d * 0.90, cz + d * 0.80), base_e * 2.6, span * 0.9, (1.0, 0.95, 0.88))
    add_light("FillCool", (cx + d * 1.25, cy - d * 0.65, cz + d * 0.40), base_e * 0.85, span * 1.3, (0.82, 0.90, 1.0))
    add_light("RimEdge",  (cx + d * 0.65, cy + d * 1.20, cz + d * 0.65), base_e * 2.1, span * 0.8, (1.0, 0.91, 0.78))
    add_light("TopSoft",  (cx,            cy - d * 0.25, cz + d * 1.50), base_e * 0.65, span * 1.2, (0.96, 0.98, 1.0))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 68.0
    cam_d.clip_start = 0.5
    cam_d.clip_end = span * 30.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    az = math.radians(float(job.get("azim_deg", -32.0)))
    el = math.radians(float(job.get("elev_deg", 25.0)))
    dist = span * float(job.get("dist_mult", 2.20))
    cam_o.location = (
        cx + dist * math.cos(el) * math.sin(az),
        cy - dist * math.cos(el) * math.cos(az),
        cz + dist * math.sin(el),
    )
    cam_o.rotation_euler = (target - cam_o.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = job["out"]
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", job["out"])
'''


def main() -> None:
    suite_root = find_drive_root() / "Grim Dark" / "19_CanForge_Upcycled_Terrain_Suite"
    stl_dir = suite_root / "04_Print_Ready_Final" / "STLs"
    out_dir = suite_root / "04_Print_Ready_Final" / "Individual_With_Can_Renders"
    out_dir.mkdir(parents=True, exist_ok=True)

    stls: Dict[str, str] = {}
    for i in range(1, 11):
        cid = f"CF{i:02d}"
        m = sorted(stl_dir.glob(f"{cid}_*.stl"))
        assert m, f"Missing {cid}"
        stls[cid] = str(m[0])

    coke_12oz = str(build_coke_can(out_dir / "_can_12oz_coke.stl", height_mm=122.68))
    monster_16oz = str(build_coke_can(out_dir / "_can_16oz_tallboy.stl", height_mm=157.0))
    pringles_med = str(build_pringles_tube(out_dir / "_can_pringles_165mm.stl", height_mm=165.0))
    pringles_short = str(build_pringles_tube(out_dir / "_can_pringles_115mm.stl", height_mm=115.0))

    shots: List[Dict] = [
        # CF01: Bottom plinth with a real crimson 12oz Coke can dropped right inside!
        {
            "id": "CF01",
            "out": str(out_dir / "CF01_with_CokeCan.png"),
            "azim_deg": -32.0, "elev_deg": 24.0, "dist_mult": 2.15,
            "parts": [
                {"mat": "print", "stl": stls["CF01"], "loc": [0, 0, 0]},
                {"mat": "coke",  "stl": coke_12oz,    "loc": [0, 0, 12.0]},
            ],
        },
        # CF02: Top Bastion Crown capping a crimson 12oz Coke can (completely swallowing the chime!)
        {
            "id": "CF02",
            "out": str(out_dir / "CF02_with_CokeCan.png"),
            "azim_deg": -34.0, "elev_deg": 27.0, "dist_mult": 2.20,
            "parts": [
                {"mat": "coke",  "stl": coke_12oz,    "loc": [0, 0, 0.0]},
                {"mat": "print", "stl": stls["CF02"], "loc": [0, 0, 105.4]},
            ],
        },
        # CF03: Pringles Megatower Gatehouse Plinth with a blue Pringles tube seated in its well!
        {
            "id": "CF03",
            "out": str(out_dir / "CF03_with_PringlesCan.png"),
            "azim_deg": -30.0, "elev_deg": 23.0, "dist_mult": 2.25,
            "parts": [
                {"mat": "print",    "stl": stls["CF03"], "loc": [0, 0, 0]},
                {"mat": "pringles", "stl": pringles_med, "loc": [0, 0, 12.0]},
            ],
        },
        # CF04: Pringles Flak-Sponson Bastion Crown capping a Pringles tube!
        {
            "id": "CF04",
            "out": str(out_dir / "CF04_with_PringlesCan.png"),
            "azim_deg": -36.0, "elev_deg": 27.0, "dist_mult": 2.20,
            "parts": [
                {"mat": "pringles", "stl": pringles_short, "loc": [0, 0, 0.0]},
                {"mat": "print",    "stl": stls["CF04"],   "loc": [0, 0, 99.5]},
            ],
        },
        # CF05: Mid-Body Sniper Balcony slid halfway up a tall 16oz Monster/Tallboy (Ø66mm) can!
        {
            "id": "CF05",
            "out": str(out_dir / "CF05_with_16ozTallboyCan.png"),
            "azim_deg": -34.0, "elev_deg": 25.0, "dist_mult": 2.20,
            "parts": [
                {"mat": "monster", "stl": monster_16oz, "loc": [0, 0, 0.0]},
                {"mat": "print",   "stl": stls["CF05"], "loc": [0, 0, 45.2]},
            ],
        },
        # CF06: Pringles Exo-Truss Walk-Ring Sleeve slid over the middle of a Pringles tube!
        {
            "id": "CF06",
            "out": str(out_dir / "CF06_with_PringlesCan.png"),
            "azim_deg": -38.0, "elev_deg": 23.0, "dist_mult": 2.20,
            "parts": [
                {"mat": "pringles", "stl": pringles_med, "loc": [0, 0, 0.0]},
                {"mat": "print",    "stl": stls["CF06"], "loc": [0, 0, 44.0]},
            ],
        },
        # CF07: Twin-Can Horizontal Boiler Cradle holding TWO horizontal red Coke cans!
        {
            "id": "CF07",
            "out": str(out_dir / "CF07_with_TwoCokeCans.png"),
            "azim_deg": -34.0, "elev_deg": 28.0, "dist_mult": 2.15,
            "parts": [
                {"mat": "print", "stl": stls["CF07"], "loc": [0, 0, 0.0]},
                {"mat": "coke",  "stl": coke_12oz,    "loc": [-43.5, -61.3, 43.2], "rot_deg": [-90, 0, 0]},
                {"mat": "coke",  "stl": coke_12oz,    "loc": [ 43.5, -61.3, 43.2], "rot_deg": [-90, 0, 0]},
            ],
        },
        # CF08: Universal Spanned Truss Bridge spanning between TWO capped cans (Coke left, Pringles right!)
        {
            "id": "CF08",
            "out": str(out_dir / "CF08_bridging_Coke_to_Pringles.png"),
            "azim_deg": -26.0, "elev_deg": 28.0, "dist_mult": 2.15,
            "parts": [
                {"mat": "coke",        "stl": coke_12oz,      "loc": [-146, 0, 0.0]},
                {"mat": "print_ghost", "stl": stls["CF02"],   "loc": [-146, 0, 105.4]},
                {"mat": "pringles",    "stl": pringles_short, "loc": [ 150, 0, 0.0]},
                {"mat": "print_ghost", "stl": stls["CF04"],   "loc": [ 150, 0, 102.4]},
                {"mat": "print",       "stl": stls["CF08"],   "loc": [   0, 0, 132.0]},
            ],
        },
        # CF09: Curved-Saddle Airlock & Ladder Rig glued flush onto the curved belly of a red 12oz Coke can!
        {
            "id": "CF09",
            "out": str(out_dir / "CF09_glued_onto_CokeCan.png"),
            "azim_deg": -32.0, "elev_deg": 21.0, "dist_mult": 2.15,
            "parts": [
                {"mat": "coke",  "stl": coke_12oz,    "loc": [0, 0, 0.0]},
                {"mat": "print", "stl": stls["CF09"], "loc": [0, -33.25 - 10.5, 18.0]},
            ],
        },
        # CF10: Top-Glue Reactor Pressure Dome & Turret Cupola glued straight onto a Pringles can top!
        {
            "id": "CF10",
            "out": str(out_dir / "CF10_glued_onto_PringlesTop.png"),
            "azim_deg": -34.0, "elev_deg": 26.0, "dist_mult": 2.20,
            "parts": [
                {"mat": "pringles", "stl": pringles_short, "loc": [0, 0, 0.0]},
                {"mat": "print",    "stl": stls["CF10"],   "loc": [0, 0, 114.5]},
            ],
        },
    ]

    cfg = {"samples": 36, "width": 960, "height": 960, "shots": shots}
    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        sc_p = Path(td) / "render_ind.py"
        cf_p = Path(td) / "shots.json"
        sc_p.write_text(BLENDER_INDIVIDUAL_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        with acquire_blender_gpu_lock():
            subprocess.run([str(blender_exe), "--background", "--python", str(sc_p), "--", str(cf_p)], check=True)

    # Copy all 10 individual with-can renders + 3 full assembled dioramas into the conversation artifact dir
    # so our user-facing Artifact Walkthrough carousel embeds them cleanly!
    art_dir = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\351a1d39-2bb6-4cb9-8a6c-875580f8be4a") / "canforge_gallery"
    art_dir.mkdir(parents=True, exist_ok=True)
    for sh in shots:
        src = Path(sh["out"])
        shutil.copy2(src, art_dir / src.name)
    diorama_dir = suite_root / "04_Print_Ready_Final" / "Assembled_On_Can_Dioramas"
    for dname in [
        "DIORAMA_01_Coke_Can_Silo_Tower.png",
        "DIORAMA_02_Pringles_Megatower_Fortress.png",
        "DIORAMA_03_Full_Bridged_Refinery_Complex.png",
    ]:
        src = diorama_dir / dname
        if src.exists():
            shutil.copy2(src, art_dir / dname)
    print(f"DONE! Rendered 10 individual with-can images + copied all 13 gallery images to:\n  {art_dir}")


if __name__ == "__main__":
    main()
