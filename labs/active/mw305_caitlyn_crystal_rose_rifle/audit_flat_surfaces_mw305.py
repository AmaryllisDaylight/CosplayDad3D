#!/usr/bin/env python3
"""
Honest FLAT-SHADED (`use_smooth = False`) Close-Up Surface Quality Audit for MW_305
===================================================================================
Mimics Bambu Studio's brutal flat-triangle viewport shading on the ACTUAL final exported STLs
in `05_Final_STL_Under500k/` across 8 zoomed-in close-up panels — ZERO fake Blender smooth normals!
Also computes exact mesh dihedral-angle smoothness telemetry on every curved part.
"""

from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import trimesh

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_blender_exe, find_drive_root


def curved_facet_stats(stl_path: Path) -> str:
    """Measure median & 90th-percentile dihedral angles on non-planar/non-crease curved edges."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    ang_deg = np.degrees(tm.face_adjacency_angles)
    # Exclude exact planar faces (< 0.15 deg) and intentional sharp part cut edges (> 38 deg)
    curved = ang_deg[(ang_deg >= 0.15) & (ang_deg <= 38.0)]
    if len(curved) == 0:
        return f"{len(tm.faces):,} tris | planar/faceted"
    med = float(np.median(curved))
    p90 = float(np.percentile(curved, 90))
    return f"{len(tm.faces):,} tris | curved med={med:.1f}° p90={p90:.1f}°"


def main() -> None:
    t0 = time.time()
    drive = Path(find_drive_root())
    mw_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle"
    stl_dir = mw_dir / "05_Final_STL_Under500k"
    out_sheet = mw_dir / "08_Build_Guide" / "MW_305_V2_FlatShaded_Surface_Audit_8Panel.jpg"
    out_sheet.parent.mkdir(parents=True, exist_ok=True)

    targets = [
        ("05B_FeatherWing_FrontRoot_Pastel.stl", "1. 05B FEATHER WING FRONT ROOT (Bambu Flat-Shaded Macro)"),
        ("05A_FeatherWing_RearPlumes_Pastel.stl", "2. 05A FEATHER WING REAR PLUMES (Flat-Shaded Macro)"),
        ("01A_Stock_PorcelainBody_PearlWhite.stl", "3. 01A PORCELAIN STOCK BODY (Flat-Shaded Macro)"),
        ("01B_Forend_DorsalCowl_PearlWhite.stl", "4. 01B FOREND DORSAL COWL (Flat-Shaded Macro)"),
        ("01D_Muzzle_LilyCrown_PearlWhite.stl", "5. 01D MUZZLE LILY CROWN (Flat-Shaded Macro)"),
        ("02A_Receiver_GoldHalo_Frame.stl", "6. 02A RECEIVER GOLD HALO FRAME (Flat-Shaded Macro)"),
        ("03A_Grip_ErgonomicCore_Indigo.stl", "7. 03A INDIGO GRIP & TRIGGER SPUR (Flat-Shaded Macro)"),
        ("07A_Buttplate_SapphireCrystal.stl", "8. 07A SAPPHIRE BUTTPLATE CRYSTAL (Flat-Shaded Macro)"),
    ]

    print("=== HONEST FLAT-SHADED SURFACE SMOOTHNESS TELEMETRY ===")
    stats = {}
    for fname, label in targets:
        p = stl_dir / fname
        st = curved_facet_stats(p)
        stats[fname] = st
        print(f"  {fname:44s} -> {st}")

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        jobs = []
        for idx, (fname, label) in enumerate(targets):
            out_png = td_p / f"p{idx}.png"
            jobs.append({"stl": str(stl_dir / fname), "out": str(out_png), "fname": fname})

        bpy_script = td_p / "render_flat.py"
        bpy_script.write_text(
            f"""
import bpy, math
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type != 'CPU')
except Exception:
    scene.cycles.device = 'CPU'
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 700
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'
scene.view_settings.exposure = 0.2

world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.86, 0.87, 0.89, 1.0)
bg.inputs[1].default_value = 0.72

mat = bpy.data.materials.new('BambuFlatGray')
mat.use_nodes = True
bsdf = mat.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (0.36, 0.37, 0.39, 1.0)
bsdf.inputs['Metallic'].default_value = 0.05
bsdf.inputs['Roughness'].default_value = 0.36

def add_light(name, loc, tgt, e, sz):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = e; ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat('-Z', 'Y').to_euler()

# Raking grazing studio lights designed specifically to EXPOSE any flat polygon facets!
add_light('KeyRake', (-360, -280, 320), (0, 0, 80), 85000, 180)
add_light('Fill', (320, -240, 120), (0, 0, 80), 22000, 260)
add_light('Rim', (60, 340, 260), (0, 0, 80), 42000, 220)

cam_d = bpy.data.cameras.new('Cam')
cam_d.lens = 75.0
cam_d.clip_start = 1.0
cam_d.clip_end = 5000.0
cam = bpy.data.objects.new('Cam', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

jobs = {jobs!r}
for j in jobs:
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.stl_import(filepath=j['stl'])
    obj = bpy.context.active_object
    # BRUTALLY HONEST FLAT SHADING — ZERO FAKE SMOOTH NORMALS (IDENTICAL TO BAMBU STUDIO!)
    for p in obj.data.polygons:
        p.use_smooth = False
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    ctr = sum(bb, Vector((0, 0, 0))) / 8.0
    span = max(
        max(v.x for v in bb) - min(v.x for v in bb),
        max(v.y for v in bb) - min(v.y for v in bb),
        max(v.z for v in bb) - min(v.z for v in bb),
    )
    # Close-up hero zoom angled slightly off-side so raking light hits curved surfaces!
    dist = span * 1.48
    if '05B_' in j['fname']:
        # Zoom even tighter onto the upper shoulder root matching the user's exact screenshot!
        tgt = Vector((ctr.x, ctr.y, ctr.z + span * 0.14))
        cam.location = tgt + Vector((-dist * 0.58, -dist * 0.68, dist * 0.22))
    else:
        tgt = ctr
        cam.location = tgt + Vector((-dist * 0.55, -dist * 0.78, dist * 0.25))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = j['out']
    bpy.ops.render.render(write_still=True)
""",
            encoding="utf-8",
        )

        print("=== Rendering 8-Panel Honest Flat-Shaded Macro Surface Audit ===")
        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(find_blender_exe()), "--background", "--python", str(bpy_script)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        tiles = []
        for idx, (fname, label) in enumerate(targets):
            tiles.append((f"{label}  [{stats[fname]}]", open_rgb(td_p / f"p{idx}.png")))

        compose_grid_sheet(
            tiles,
            out_sheet,
            cols=2,
            tile_size=(900, 700),
            title="MW_305 V2 — HONEST FLAT-SHADED CLOSE-UP SURFACE AUDIT (Zero Fake Smooth Normals — Exact Bambu Studio Geometry)",
        )
        print(f"Saved Flat-Shaded Surface Audit in {time.time() - t0:.1f}s -> {out_sheet}")


if __name__ == "__main__":
    main()
