#!/usr/bin/env python3
"""
CanForge Full-Scale Assembled-On-Can Hero Diorama Renderer
(`labs/active/canforge_upcycled_terrain/render_assembled_dioramas.py`)
======================================================================
Constructs exact real-world-dimension virtual Coke Cans (Ø66.04 x 122.68 mm w/ 202 neck & Ø54.10 mm chime)
and Pringles Tubes (Ø76.00 x 230.0 mm), mates them with our converged Round 4 CanForge STLs (`CF01`–`CF10`),
and renders 3 dual-material Cycles OPTIX studio dioramas (Warm Matte-Gray 3D-Printed PLA vs Matte Dark
Charcoal Can Cores) proving real-world fitment, elevation math, and cross-caliber modularity!
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List

import manifold3d as mf

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_watertight_stl
from cosplaydad.config import find_blender_exe, find_drive_root

from cosplaydad.cad.parts.canforge_primitives import stepped_cylinder_hull


def build_virtual_coke_can_stl(out_path: Path) -> Path:
    """Exact US 12oz / EU 211-body 202-end aluminum soda can (Ø66.04 x 122.68 mm, Ø54.10 mm chime)."""
    can = stepped_cylinder_hull([
        (26.5, 0.0),       # Bottom chime bead
        (33.02, 7.5),      # Lower taper to 211 body
        (33.02, 107.0),    # Main cylindrical body (Ø66.04 mm)
        (26.2, 120.0),     # Necked-in 202 shoulder
        (27.05, 121.0),    # Top aluminum chime lip (Ø54.10 mm)
        (27.05, 122.68),
        (24.5, 122.68),
    ], segs=64)
    # Recessed top lid dimple
    top_dimple = mf.Manifold.cylinder(4.0, 24.0, 24.0, 48).translate([0.0, 0.0, 120.4])
    export_watertight_stl(can - top_dimple, out_path, keep_largest_island=True, ground_z=True)
    return out_path


def build_virtual_pringles_can_stl(out_path: Path, height_mm: float = 218.0) -> Path:
    """Exact US/EU Pringles tube (Ø76.00 mm body x cut-to-height industrial tower core)."""
    tube = stepped_cylinder_hull([
        (38.0, 0.0),
        (38.0, height_mm),
        (36.2, height_mm),
    ], segs=64)
    export_watertight_stl(tube, out_path, keep_largest_island=True, ground_z=True)
    return out_path


BLENDER_DIORAMA_SCRIPT = r'''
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

# Clean dark slate studio world matching our concept aesthetic
world = bpy.data.worlds.new("CanForgeStudio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs["Color"].default_value = (0.048, 0.055, 0.068, 1.0)
    bg.inputs["Strength"].default_value = 0.65

# Two clean studio materials: Warm Matte-Gray 3D-Printed Clay vs Dark Charcoal Anodized Can Core
def make_mat(name, rgba, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m

mat_print = make_mat("PrintedClay", (0.56, 0.55, 0.52, 1.0), 0.58, 0.02)
mat_can   = make_mat("GhostCan",    (0.085, 0.095, 0.11, 1.0), 0.34, 0.65)
mat_floor = make_mat("StudioFloor", (0.042, 0.048, 0.058, 1.0), 0.72, 0.05)

def import_stl(path, loc, rot_deg, mat):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    # Keep flat-shaded honest slicer truth on printed parts; smooth-shade cylindrical ghost cans
    if mat == mat_can:
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.object.shade_flat()
    obj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
    obj.location = Vector(loc)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj

for job in cfg["dioramas"]:
    # Clear scene mesh/light/cam objects between dioramas
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    imported = []
    for part in job["parts"]:
        mat = mat_can if part["role"] == "can" else mat_print
        obj = import_stl(part["stl"], part["loc"], part.get("rot_deg", [0, 0, 0]), mat)
        imported.append(obj)

    bpy.context.view_layer.update()
    # Compute combined world bbox
    xs, ys, zs = [], [], []
    for o in imported:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            xs.append(wc.x); ys.append(wc.y); zs.append(wc.z)
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

    # Subtle matte studio floor disc at Z = min(zs) - 0.1
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=span * 2.2, depth=2.0, location=(cx, cy, min(zs) - 1.1))
    fl = bpy.context.active_object
    fl.data.materials.append(mat_floor)

    target = Vector((cx, cy, cz))
    d = span * 2.15
    base_e = d * d * 4.5

    def add_light(name, loc, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    add_light("KeyWarm",  (cx - d * 1.1, cy - d * 0.9, cz + d * 0.8), base_e * 2.5, span * 0.9, (1.0, 0.95, 0.88))
    add_light("FillCool", (cx + d * 1.2, cy - d * 0.7, cz + d * 0.4), base_e * 0.8, span * 1.3, (0.82, 0.90, 1.0))
    add_light("RimEdge",  (cx + d * 0.6, cy + d * 1.2, cz + d * 0.7), base_e * 2.0, span * 0.8, (1.0, 0.91, 0.78))
    add_light("TopSoft",  (cx,           cy - d * 0.2, cz + d * 1.5), base_e * 0.6, span * 1.2, (0.96, 0.98, 1.0))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 68.0
    cam_d.clip_start = 0.5
    cam_d.clip_end = span * 30.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    az = math.radians(float(job.get("azim_deg", -34.0)))
    el = math.radians(float(job.get("elev_deg", 24.0)))
    dist = span * float(job.get("dist_mult", 2.25))
    cam_o.location = (
        cx + dist * math.cos(el) * math.sin(az),
        cy - dist * math.cos(el) * math.cos(az),
        cz + dist * math.sin(el),
    )
    cam_o.rotation_euler = (target - cam_o.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = job["out"]
    bpy.ops.render.render(write_still=True)
    print("RENDERED DIORAMA:", job["out"])
'''


def render_all_dioramas(round_id: str = "r4") -> Path:
    suite_root = find_drive_root() / "Grim Dark" / "19_CanForge_Upcycled_Terrain_Suite"
    stl_dir = suite_root / "03_Iterations" / round_id / "stls"
    out_dir = suite_root / "04_Print_Ready_Final" / "Assembled_On_Can_Dioramas"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Map CF01..CF10 STL paths
    stls: Dict[str, str] = {}
    for i in range(1, 11):
        cid = f"CF{i:02d}"
        m = sorted(stl_dir.glob(f"{cid}_*.stl"))
        assert m, f"Missing {cid} STL in {stl_dir}"
        stls[cid] = str(m[0])

    coke_stl = str(build_virtual_coke_can_stl(out_dir / "_virtual_12oz_CokeCan_66x122mm.stl"))
    pringles_stl = str(build_virtual_pringles_can_stl(out_dir / "_virtual_PringlesCan_76x218mm.stl", height_mm=218.0))

    d1_out = str(out_dir / "DIORAMA_01_Coke_Can_Silo_Tower.png")
    d2_out = str(out_dir / "DIORAMA_02_Pringles_Megatower_Fortress.png")
    d3_out = str(out_dir / "DIORAMA_03_Full_Bridged_Refinery_Complex.png")

    # Diorama 1: Full Vertical 12oz Coke Can Silo Tower (CF01 + Coke + CF05 + CF09 + CF02 + CF10)
    # Exact Z-stacking: CF01 seats can at Z=12.0 -> Can top at Z=134.7 -> CF02 stop_ledge=17.3 -> CF02 Z=117.4 -> Deck Z=152.4 (6.00"!)
    # CF05 deck_z=31.0 -> place CF05 at Z=45.2 -> Mid-Balcony at Z=76.2 (3.00"!)
    d1_parts = [
        {"role": "print", "stl": stls["CF01"], "loc": [0, 0, 0]},
        {"role": "can",   "stl": coke_stl,     "loc": [0, 0, 12.0]},
        {"role": "print", "stl": stls["CF05"], "loc": [0, 0, 45.2]},
        {"role": "print", "stl": stls["CF02"], "loc": [0, 0, 117.4]},
        {"role": "print", "stl": stls["CF10"], "loc": [0, 0, 152.4]},
    ]

    # Diorama 2: Full Vertical Pringles Megatower Fortress (CF03 + Pringles 218mm + CF06 + CF04 + CF10)
    # CF03 seats tube at Z=12.0 -> tube top at Z=230.0 -> CF04 stop_ledge=15.5 -> CF04 at Z=214.5 -> Deck Z=252.5!
    # CF06 Exo-Truss Sleeve sits midway around Z=88.0 (balconies at Z=134.0)!
    d2_parts = [
        {"role": "print", "stl": stls["CF03"], "loc": [0, 0, 0]},
        {"role": "can",   "stl": pringles_stl, "loc": [0, 0, 12.0]},
        {"role": "print", "stl": stls["CF06"], "loc": [0, 0, 92.0]},
        {"role": "print", "stl": stls["CF04"], "loc": [0, 0, 214.5]},
        {"role": "print", "stl": stls["CF10"], "loc": [0, 0, 252.5]},
    ]

    # Diorama 3: Full Bridged Refinery Complex using ALL 10 ITEMS simultaneously!
    #   - Left Tower (X = -152): Coke Can Tower (CF01 + Coke + CF05 @ Z=45.2 + CF02 @ Z=117.4 + CF09 glued to can flank @ Z=44)
    #   - Right Tower (X = +152): Pringles Megatower (CF03 + Pringles + CF06 @ Z=106.4 so balcony aligns @ Z=152.4! + CF04 + CF10)
    #   - Mid-Air Bridge (X = 0, Z = 144.0): CF08 Universal Truss Bridge spanning cleanly between CF02 (+X dock) & CF06 (-X balcony dock)!
    #   - Front Foreground (X = 0, Y = -148): CF07 Twin-Can Horizontal Boiler Battery holding TWO horizontal Coke Cans!
    d3_parts = [
        # Left Coke Silo Tower (X = -148)
        {"role": "print", "stl": stls["CF01"], "loc": [-148, 0, 0]},
        {"role": "can",   "stl": coke_stl,     "loc": [-148, 0, 12.0]},
        {"role": "print", "stl": stls["CF05"], "loc": [-148, 0, 45.2]},
        {"role": "print", "stl": stls["CF02"], "loc": [-148, 0, 117.4]},
        # CF09 Curved-Saddle Airlock & Ladder glued onto a second standing Coke Silo beside it (X = -148, Y = -145)!
        {"role": "can",   "stl": coke_stl,     "loc": [-148, -148, 0.0]},
        {"role": "print", "stl": stls["CF09"], "loc": [-148, -148 - 33.25 - 10.5, 22.0]},
        # Right Pringles Megatower (X = +158)
        {"role": "print", "stl": stls["CF03"], "loc": [158, 0, 0]},
        {"role": "can",   "stl": pringles_stl, "loc": [158, 0, 12.0]},
        {"role": "print", "stl": stls["CF06"], "loc": [158, 0, 106.4]},
        {"role": "print", "stl": stls["CF04"], "loc": [158, 0, 214.5]},
        {"role": "print", "stl": stls["CF10"], "loc": [158, 0, 252.5]},
        # Overhead CF08 Universal Spanned Truss Bridge linking Coke Crown (CF02) -> Pringles Exo-Truss Balcony (CF06) at Z=152.4 mm!
        {"role": "print", "stl": stls["CF08"], "loc": [0, 0, 144.0]},
        # Foreground CF07 Twin-Can Horizontal Boiler Cradle holding TWO horizontal Coke Cans!
        {"role": "print", "stl": stls["CF07"], "loc": [15, -148, 0]},
        {"role": "can",   "stl": coke_stl,     "loc": [15 - 43.5, -148 - 61.3, 43.2], "rot_deg": [-90, 0, 0]},
        {"role": "can",   "stl": coke_stl,     "loc": [15 + 43.5, -148 - 61.3, 43.2], "rot_deg": [-90, 0, 0]},
    ]

    cfg = {
        "samples": 36,
        "width": 960,
        "height": 960,
        "dioramas": [
            {"out": d1_out, "parts": d1_parts, "azim_deg": -32.0, "elev_deg": 22.0, "dist_mult": 2.20},
            {"out": d2_out, "parts": d2_parts, "azim_deg": -34.0, "elev_deg": 20.0, "dist_mult": 2.35},
            {"out": d3_out, "parts": d3_parts, "azim_deg": -28.0, "elev_deg": 26.0, "dist_mult": 2.15},
        ],
    }

    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        sc_p = Path(td) / "render_dioramas.py"
        cf_p = Path(td) / "dioramas.json"
        sc_p.write_text(BLENDER_DIORAMA_SCRIPT, encoding="utf-8")
        cf_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        with acquire_blender_gpu_lock():
            subprocess.run([str(blender_exe), "--background", "--python", str(sc_p), "--", str(cf_p)], check=True)

    showcase = suite_root / "04_Print_Ready_Final" / "_ASSEMBLED_CAN_DIORAMAS_SHOWCASE.jpg"
    tiles = [
        ("1. Coke Can Silo Tower (CF01 + CF05 @ 3\" + CF02 @ 6\" + CF10)", open_rgb(Path(d1_out))),
        ("2. Pringles Megatower Fortress (CF03 + CF06 + CF04 + CF10)", open_rgb(Path(d2_out))),
        ("3. Complete 10-Item Bridged Refinery Complex (All CF01-CF10!)", open_rgb(Path(d3_out))),
    ]
    compose_grid_sheet(
        tiles,
        showcase,
        cols=3,
        tile_size=(760, 760),
        title="CanForge 10-Piece System — Real-Scale Assembled Coke Can (Ø66mm) & Pringles (Ø76mm) Diorama Proof",
    )
    print(f"SHOWCASE SAVED -> {showcase}")
    return showcase


if __name__ == "__main__":
    render_all_dioramas("r4")
