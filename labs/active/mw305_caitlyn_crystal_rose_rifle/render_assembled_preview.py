#!/usr/bin/env python3
"""Render an honest full-color assembled 3D preview of the current MW_305 R03 kit (side + 3/4 + macro)."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import trimesh

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_blender_exe, find_drive_root

# Re-assemble exact world coordinates from build_mw305_cosplay_kit.py (in horizontal X=0..1319, Z=up!)
from build_mw305_cosplay_kit import (
    X_BARREL,
    X_STAR,
    Z_STAR,
    batch_diff,
    batch_union,
    box_z_slab,
    build_faceted_star_solid,
    extrude_xz_poly,
    keep_main_island,
    load_stl_manifold,
)
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
import manifold3d as mf


def vert_to_horiz(m: mf.Manifold) -> mf.Manifold:
    """Map vertical eval (x, y, z) -> horizontal showcase (x_h=z-660, y_h=y, z_h=-x)."""
    return m.rotate([0.0, 90.0, 0.0]).translate([-660.0, 0.0, 0.0])


def main() -> None:
    drive = Path(find_drive_root())
    champ_stl = (
        drive
        / "05_Concept_Vault_And_Lookbooks"
        / "MW_305_Caitlyn_Rifle_AutoLab"
        / "03_Champion"
        / "MW_305_Caitlyn_Crystal_Rose_Rifle_CHAMPION.stl"
    )
    out_dir = drive / "04_MakerWorld_Models" / "MW_305_Prestige_Crystal_Rose_Caitlyn_Rifle" / "01_4Pose_Turnarounds"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_img = out_dir / "MW_305_Current_R03_Assembled_Color_Preview.jpg"

    master = load_stl_manifold(champ_stl)
    wing_poly_xz = [
        (30.0, 250.0), (52.0, 340.0), (58.0, 405.0), (38.0, 470.0),
        (16.0, 540.0), (6.0, 615.0), (20.0, 705.0), (170.0, 705.0), (170.0, 250.0),
    ]
    wing_mask = extrude_xz_poly(wing_poly_xz, y_half=75.0)
    wing_m = keep_main_island(master ^ wing_mask)
    no_wing = master - wing_mask

    star_cut = (
        mf.Manifold.cylinder(110.0, 54.0, 54.0, circular_segments=48)
        .rotate([90.0, 0.0, 0.0])
        .translate([X_STAR, 55.0, Z_STAR])
    ) ^ mf.Manifold.cube([116.0, 120.0, 108.0], center=False).translate([-75.0, -60.0, Z_STAR - 54.0])
    core = no_wing - star_cut

    # Assembled color groups in horizontal showcase coords
    star_solid = build_faceted_star_solid(scale_xy=1.0, peak_y=27.5, rim_y=2.4)
    top_sp = mf.Manifold.cylinder(42.0, 3.2, 3.0, circular_segments=16).rotate([0.0, -90.0, 0.0]).translate([-55.0, 0.0, 0.0])
    bot_sp = mf.Manifold.cylinder(34.0, 3.2, 3.3, circular_segments=16).rotate([0.0, 90.0, 0.0]).translate([48.0, 0.0, 0.0])
    star_placed = batch_union([star_solid, top_sp, bot_sp]).translate([X_STAR, 0.0, Z_STAR])

    groups = {
        "pearl_white": batch_union([
            core ^ box_z_slab(95.0, 298.0),
            core ^ box_z_slab(515.0, 856.0),
            core ^ box_z_slab(1100.0, 1340.0),
        ]),
        "silk_gold": core ^ box_z_slab(298.0, 515.0),
        "ice_blue": core ^ box_z_slab(856.0, 1100.0),
        "pastel_wing": wing_m,
        "trans_cyan": star_placed,
        "sapphire": core ^ box_z_slab(-5.0, 95.0),
    }

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        stl_paths = {}
        for name, man in groups.items():
            p = td_p / f"{name}.stl"
            export_binary_stl_from_manifold(vert_to_horiz(man), p, keep_largest_island=False, max_tris=220_000)
            stl_paths[name] = str(p)

        p1 = td_p / "side.png"
        p2 = td_p / "hero34.png"
        p3 = td_p / "macro.png"

        bpy_script = td_p / "render_assembled.py"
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
scene.render.image_settings.file_format = 'PNG'

world = bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.045, 0.052, 0.070, 1.0)
bg.inputs[1].default_value = 0.85

mats = {{
    'pearl_white': ((0.90, 0.92, 0.96, 1.0), 0.12, 0.25),
    'silk_gold':   ((0.83, 0.66, 0.36, 1.0), 0.82, 0.22),
    'ice_blue':    ((0.28, 0.66, 0.95, 1.0), 0.30, 0.20),
    'pastel_wing': ((0.92, 0.78, 0.89, 1.0), 0.18, 0.26),
    'trans_cyan':  ((0.22, 0.88, 1.00, 1.0), 0.15, 0.10),
    'sapphire':    ((0.14, 0.34, 0.88, 1.0), 0.25, 0.14),
}}

stl_map = {stl_paths!r}
objs = []
for name, fp in stl_map.items():
    bpy.ops.wm.stl_import(filepath=fp)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = (name not in ('trans_cyan',))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    col, met, rough = mats[name]
    bsdf.inputs['Base Color'].default_value = col
    bsdf.inputs['Metallic'].default_value = met
    bsdf.inputs['Roughness'].default_value = rough
    if name == 'trans_cyan':
        bsdf.inputs['Emission Color'].default_value = (0.20, 0.85, 1.0, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 0.45
    o.data.materials.append(m)
    objs.append(o)

# Lights
def add_area(name, loc, rot_deg, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

add_area('Key', (-250, -900, 750), (55, 0, -14), 85000, 500)
add_area('Fill', (650, -850, 250), (75, 0, 32), 38000, 600)
add_area('Rim', (0, 800, 650), (125, 0, 180), 65000, 650)

cam_d = bpy.data.cameras.new('Cam')
cam_d.clip_start = 1.0
cam_d.clip_end = 10000.0
cam = bpy.data.objects.new('Cam', cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

# Boost studio lighting so assembled colors read cleanly
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        o.data.energy *= 4.0

def look_at(cam_obj, target, loc):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

# 1. Orthographic side view
scene.render.resolution_x = 1800
scene.render.resolution_y = 620
cam_d.type = 'ORTHO'
cam_d.ortho_scale = 1420.0
look_at(cam, (0, 0, 0), (0, -1800, 0))
scene.render.filepath = {str(p1)!r}
bpy.ops.render.render(write_still=True)

# 2. Perspective 3/4 hero
cam_d.type = 'PERSP'
cam_d.lens = 65.0
look_at(cam, (-10, 0, -5), (-520, -1550, 280))
scene.render.filepath = {str(p2)!r}
bpy.ops.render.render(write_still=True)

# 3. Tight close-up macro on Stock + Gold Halo + Cyan Star + Pastel Wing
scene.render.resolution_x = 1400
scene.render.resolution_y = 780
cam_d.lens = 80.0
look_at(cam, (-240, 0, -10), (-360, -760, 110))
scene.render.filepath = {str(p3)!r}
bpy.ops.render.render(write_still=True)
""",
            encoding="utf-8",
        )

        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(find_blender_exe()), "--background", "--python", str(bpy_script)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        compose_grid_sheet(
            [
                ("1. FULL ASSEMBLED SIDE ELEVATION (Current R03 Kit)", open_rgb(p1)),
                ("2. 3/4 ASSEMBLED HERO (Current R03 Kit)", open_rgb(p2)),
                ("3. RECEIVER / STAR / WING CLOSE-UP (Shows V8 Relief Flaws Clearly!)", open_rgb(p3)),
            ],
            out_img,
            cols=1,
            tile_size=(1440, 520),
            title="MW_305 CURRENT R03 ASSEMBLED PREVIEW (HONEST INSPECTION)",
        )
    print("Saved assembled preview:", out_img)


if __name__ == "__main__":
    main()
