#!/usr/bin/env python3
"""
Mandatory 6-Angle Adult Head Mannequin Visual Verification Renderer
for Abyss Mage Mask (Genshin Impact) — Headless Blender 5.2 CUDA Cycles
=======================================================================
Renders the 6 canonical ergonomic verification panels into ONE compact 3x2 sheet:
  1. Front (Porcelain Matte White Studio)
  2. Inner Back (Raking Light showing 2 Hidden Temple Bridges + COSPLAY/DAD 3D Shield!)
  3. Seated Front on Adult Head Mannequin (Pupil & Forehead Alignment)
  4. Seated 3/4 on Adult Head Mannequin (Cheek & Beak Profile)
  5. Seated 90° Side on Adult Head Mannequin (Ear & Nose Clearance)
  6. Seated Top-Down on Adult Head Mannequin (Temple, Bridge & Brow Wrap)
"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_blender_exe, find_drive_root, find_mannequins_dir

SESSION_DIR = (
    find_drive_root()
    / "05_Concept_Vault_And_Lookbooks"
    / "AutoLab_Abyss_Mage_Mask_Genshin_Impact"
)
KIT_DIR = SESSION_DIR / "04_Final_Kit"
ANAT_STL = KIT_DIR / "04_Anatomical_Working" / "Abyss_Mage_Mask_Final_Anat.stl"
MANNEQUIN_STL = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"
PANELS_DIR = KIT_DIR / "04_Anatomical_Working" / "_qa_6panel"
OUT_SHEET = KIT_DIR / "Abyss_Mage_Mask_Mannequin_6Panel_QA.jpg"

BLENDER_SCRIPT = r"""
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
mask_stl, man_stl, out_dir = Path(argv[0]), Path(argv[1]), Path(argv[2])
out_dir.mkdir(parents=True, exist_ok=True)
MM = 0.001

def reset_scene(samples=36, rx=900, ry=900):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.1
    world = bpy.data.worlds.new("Studio")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.020, 0.024, 0.032, 1.0)
    bg.inputs["Strength"].default_value = 0.28

def make_mat(name, rgb, rough=0.32, coat=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return m

def import_stl(path, name, mat):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(34.0))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj

def add_light(name, loc_mm, tgt_mm, energy, size_mm, rgb=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size_mm * MM
    ld.color = rgb
    lo = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc_mm) * MM
    d = (Vector(tgt_mm) - Vector(loc_mm)) * MM
    lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

def set_cam(loc_mm, tgt_mm, lens=68.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.clip_start = 0.005
    cd.clip_end = 10.0
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(loc_mm) * MM
    d = (Vector(tgt_mm) - Vector(loc_mm)) * MM
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co

def setup_lights(tgt=(0, 10, 72)):
    tx, ty, tz = tgt
    add_light("Key", (tx - 320, ty - 380, tz + 240), tgt, 5.4, 280, (1.0, 0.99, 0.96))
    add_light("Fill", (tx + 340, ty - 280, tz + 70), tgt, 1.7, 340, (0.84, 0.92, 1.0))
    add_light("Rim", (tx - 340, ty + 240, tz + 150), tgt, 4.2, 220, (0.25, 0.85, 1.0))
    add_light("Top", (tx + 120, ty + 240, tz + 360), tgt, 2.6, 260, (0.96, 0.98, 1.0))

def render_panel(fname):
    p = out_dir / fname
    bpy.context.scene.render.filepath = str(p)
    bpy.ops.render.render(write_still=True)
    print(f"  [RENDERED] {fname}", flush=True)

# 1. Front Porcelain White
reset_scene(samples=36)
m_white = make_mat("PorcelainWhite", (0.88, 0.89, 0.92), rough=0.28, coat=0.16)
import_stl(mask_stl, "Mask", m_white)
setup_lights((0, -25, 72))
set_cam((0, -580, 76), (0, -25, 70), lens=62)
render_panel("p1_front.png")

# 2. Inner Back (Raking light highlighting both hidden Temple Bridges & COSPLAY/DAD 3D Forehead Shield!)
reset_scene(samples=40)
m_white = make_mat("PorcelainWhite", (0.84, 0.86, 0.90), rough=0.34, coat=0.06)
import_stl(mask_stl, "Mask", m_white)
add_light("InKey", (-260, 320, 260), (0, -15, 95), 4.6, 170, (1.0, 0.99, 0.95))
add_light("InRake", (280, 240, -60), (0, -15, 110), 3.6, 150, (0.50, 0.86, 1.0))
add_light("InTop", (0, 260, 340), (0, -15, 130), 2.0, 180, (1.0, 0.96, 0.90))
set_cam((0, 480, 82), (0, -10, 76), lens=66)
render_panel("p2_inner_back.png")

# 3. Seated Front on Adult Head Mannequin
reset_scene(samples=36)
m_white = make_mat("PorcelainWhite", (0.88, 0.89, 0.92), rough=0.28, coat=0.16)
m_man = make_mat("Mannequin", (0.22, 0.25, 0.31), rough=0.52, coat=0.02)
import_stl(man_stl, "Mannequin", m_man)
import_stl(mask_stl, "Mask", m_white)
setup_lights((0, 15, 76))
set_cam((0, -520, 82), (0, 20, 76), lens=66)
render_panel("p3_seated_front.png")

# 4. Seated 3/4 on Adult Head Mannequin
reset_scene(samples=36)
m_white = make_mat("PorcelainWhite", (0.88, 0.89, 0.92), rough=0.28, coat=0.16)
m_man = make_mat("Mannequin", (0.22, 0.25, 0.31), rough=0.52, coat=0.02)
import_stl(man_stl, "Mannequin", m_man)
import_stl(mask_stl, "Mask", m_white)
setup_lights((0, 20, 76))
set_cam((-390, -350, 105), (0, 28, 74), lens=62)
render_panel("p4_seated_3q.png")

# 5. Seated 90-deg Side on Adult Head Mannequin (Ear, Nose, Beak & Forehead Clearance!)
reset_scene(samples=36)
m_white = make_mat("PorcelainWhite", (0.88, 0.89, 0.92), rough=0.28, coat=0.16)
m_man = make_mat("Mannequin", (0.22, 0.25, 0.31), rough=0.52, coat=0.02)
import_stl(man_stl, "Mannequin", m_man)
import_stl(mask_stl, "Mask", m_white)
setup_lights((0, 0, 74))
add_light("SideKey", (-460, -80, 180), (0, 0, 74), 4.8, 280, (1.0, 0.99, 0.96))
set_cam((-640, 2, 78), (0, 2, 72), lens=54)
render_panel("p5_seated_side.png")

# 6. Seated Top-Down on Adult Head Mannequin (Brow, Cheek, Temple Bridge, Beak & Ear Gap!)
reset_scene(samples=36)
m_white = make_mat("PorcelainWhite", (0.88, 0.89, 0.92), rough=0.28, coat=0.16)
m_man = make_mat("Mannequin", (0.22, 0.25, 0.31), rough=0.52, coat=0.02)
import_stl(man_stl, "Mannequin", m_man)
import_stl(mask_stl, "Mask", m_white)
add_light("TopKey", (-240, -260, 560), (0, 10, 100), 5.8, 320, (1.0, 0.99, 0.96))
add_light("TopRim", (280, 260, 440), (0, 10, 100), 3.4, 280, (0.40, 0.85, 1.0))
set_cam((0, 8, 620), (0, 8, 95), lens=56)
render_panel("p6_seated_top.png")
"""


def main() -> None:
    blender = find_blender_exe()
    PANELS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_script = PANELS_DIR / "_blender_render_6panel.py"
    tmp_script.write_text(BLENDER_SCRIPT, encoding="utf-8")

    with acquire_blender_gpu_lock():
        cmd = [
            str(blender),
            "--background",
            "--python",
            str(tmp_script),
            "--",
            str(ANAT_STL),
            str(MANNEQUIN_STL),
            str(PANELS_DIR),
        ]
        subprocess.run(cmd, check=True)

    tiles = [
        ("1. FRONT — PORCELAIN MATTE WHITE", open_rgb(PANELS_DIR / "p1_front.png")),
        ("2. INNER BACK — TEMPLE BRIDGES & COSPLAY/DAD 3D SHIELD", open_rgb(PANELS_DIR / "p2_inner_back.png")),
        ("3. SEATED FRONT — ADULT MANNEQUIN PUPIL ALIGNMENT", open_rgb(PANELS_DIR / "p3_seated_front.png")),
        ("4. SEATED 3/4 — CHEEK, BROW & OWL BEAK FIT", open_rgb(PANELS_DIR / "p4_seated_3q.png")),
        ("5. SEATED 90° SIDE — EAR, NOSE & FOREHEAD CLEARANCE", open_rgb(PANELS_DIR / "p5_seated_side.png")),
        ("6. SEATED TOP-DOWN — ZERO COLLISION WRAP AUDIT", open_rgb(PANELS_DIR / "p6_seated_top.png")),
    ]
    compose_grid_sheet(
        tiles,
        OUT_SHEET,
        cols=3,
        tile_size=(640, 640),
        title="ABYSS MAGE MASK (GENSHIN IMPACT) — 6-ANGLE ADULT MANNEQUIN ERGONOMIC QA",
    )
    print(f"[DONE] 6-Angle Mannequin QA Sheet -> {OUT_SHEET}", flush=True)


if __name__ == "__main__":
    main()
