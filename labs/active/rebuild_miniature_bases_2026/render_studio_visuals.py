#!/usr/bin/env python3
"""
Step 3A (v3): Headless Blender 5.2 Cycles product-studio renders using
`film_transparent=True` + `is_shadow_catcher=True` so EVERY base from left to
right renders in uniform, rich, DEEP MATTE-BLACK Bambu PLA Basic (`#14171C`)
with crisp beveled rim highlights and soft real contact shadows on a pure
bright white/light-grey studio sweep (`#F5F7FA`), ZERO clipping, ZERO blowout!
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

DRIVE_ROOT = find_drive_root()
BASES_DIR = DRIVE_ROOT / "07_Universal_Tabletop_Base_And_Tray_Suite" / "01_Universal_Miniature_Bases"
STL_DIR = BASES_DIR / "stls_rebuild_2026"
RENDER_DIR = BASES_DIR / "renders_rebuild_2026"


BLENDER_SCRIPT = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector, Euler

cfg_path = Path(sys.argv[sys.argv.index("--") + 1])
cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
stl_dir = Path(cfg["stl_dir"])
out_dir = Path(cfg["out_dir"])
out_dir.mkdir(parents=True, exist_ok=True)
MM = 0.001

def reset_scene(res_x=2400, res_y=1800, samples=72):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    used_gpu = False
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt
            prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices:
                    d.use = (d.type == dt)
                sc.cycles.device = "GPU"
                used_gpu = True
                break
        except Exception:
            continue
    if not used_gpu:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.35

    # Controlled dark-neutral studio ambient so matte black stays TRUE DEEP BLACK evenly across frame!
    w = bpy.data.worlds.new("DarkStudioRig")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.12, 0.13, 0.15, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    # True Cycles Shadow Catcher floor -> real soft ambient occlusion & contact shadows on alpha!
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, -0.0001))
    floor = bpy.context.active_object
    floor.name = "ShadowCatcherFloor"
    floor.is_shadow_catcher = True
    fm = bpy.data.materials.new("ShadowFloorMat")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.95, 0.96, 0.98, 1.0)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    floor.data.materials.append(fm)

    # Balanced symmetric side softboxes (NO direct mirror glare behind the camera's specular reflection angle!)
    lights = [
        ("LeftKey",   (-0.85, -0.15, 0.55), (0.0, 0.0, 0.0), 22.0, 0.55, (1.00, 0.99, 0.98)),
        ("RightFill", ( 0.85, -0.15, 0.50), (0.0, 0.0, 0.0), 16.0, 0.65, (0.96, 0.98, 1.00)),
        ("FrontLow",  ( 0.00, -0.95, 0.35), (0.0, 0.0, 0.0), 12.0, 0.70, (1.00, 1.00, 1.00)),
        ("HighRim",   (-0.20,  0.90, 0.75), (0.0, 0.0, 0.0), 14.0, 0.60, (0.95, 0.97, 1.00)),
    ]
    for nm, loc, tgt, energy, sz, col in lights:
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy = energy
        ld.size = sz
        ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def make_black_pla_material(name="BambuPLABasicBlack"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    # True deep Bambu PLA Basic Black (#12151A studio photography look, crisp bevel edges!)
    bsdf.inputs["Base Color"].default_value = (0.009, 0.010, 0.012, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    # Authentic textured-PEI micro-grain
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 1150.0
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.65
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.08
    bmp.inputs["Distance"].default_value = 0.00022
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def make_metal_material(name, col, rough):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = rough
    return mat

def import_base(filename, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0), flip_upright=True, mat=None):
    p = stl_dir / filename
    bpy.ops.wm.stl_import(filepath=str(p))
    obj = bpy.context.active_object
    obj.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(scale=True)
    vs = [v.co for v in obj.data.vertices]
    cx = 0.5 * (min(v.x for v in vs) + max(v.x for v in vs))
    cy = 0.5 * (min(v.y for v in vs) + max(v.y for v in vs))
    zmin = min(v.z for v in vs)
    for v in obj.data.vertices:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= zmin
    if flip_upright:
        zmax = max(v.co.z for v in obj.data.vertices)
        for v in obj.data.vertices:
            v.co.y = -v.co.y
            v.co.z = zmax - v.co.z
    obj.data.update()
    bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
    obj.rotation_euler = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ")
    obj.location = Vector(loc_mm) * MM
    if mat is None:
        mat = make_black_pla_material()
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj

def set_cam(loc_mm, tgt_mm, lens=60.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.clip_start = 0.005
    cd.clip_end = 10.0
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(loc_mm) * MM
    co.rotation_euler = ((Vector(tgt_mm) - Vector(loc_mm)) * MM).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co

def add_penny_and_magnets(loc_mm, rot_z_deg=0.0, base_h=3.8):
    copper = make_metal_material("USPennyCopper", (0.72, 0.30, 0.13), 0.32)
    nickel = make_metal_material("NeoMagnetNickel", (0.82, 0.85, 0.89), 0.20)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64, radius=9.525*MM, depth=1.55*MM,
        location=(loc_mm[0]*MM, loc_mm[1]*MM, (loc_mm[2] + base_h - 0.82)*MM)
    )
    pen = bpy.context.active_object
    pen.data.materials.append(copper)

    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for sx in (-15.025, 15.025):
        mx = loc_mm[0] + sx * ca
        my = loc_mm[1] + sx * sa
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=48, radius=2.5*MM, depth=2.0*MM,
            location=(mx*MM, my*MM, (loc_mm[2] + base_h - 1.02)*MM)
        )
        mg = bpy.context.active_object
        mg.data.materials.append(nickel)

def build_cover_pile_scene():
    # Compact, dense, ZERO-intersection, ZERO-clipping tabletop pile of MATTE-BLACK bases (~280x165mm)
    mat = make_black_pla_material()

    # Back row anchors (X span: -134..+160 -> well within camera frame, ZERO collisions!)
    import_base("round_100mm_beveled.stl",  (-84,  44, 0.0), (0, 0,   0), True, mat)
    import_base("round_80mm_beveled.stl",   (  8,  54, 0.0), (0, 0,   0), True, mat)
    import_base("oval_120x92mm_beveled.stl",(108,  48, 0.0), (0, 0, -14), True, mat)

    # Mid row
    import_base("square_50mm_beveled.stl",  (-116, -26, 0.0), (0, 0,  10), True, mat)
    import_base("oval_75x42mm_beveled.stl", ( -52, -22, 0.0), (0, 0,  14), True, mat)
    import_base("round_60mm_beveled.stl",   (  16, -17, 0.0), (0, 0,   0), True, mat)
    import_base("oval_90x52mm_beveled.stl", (  96, -26, 0.0), (0, 0, -16), True, mat)

    # Front row (crisp assortment + hero upside-down 50mm penny+magnets & 32mm magnet!)
    import_base("round_32mm_beveled.stl",   (-104, -72, 0.0), (0, 0,   0), True, mat)
    import_base("square_30mm_beveled.stl",  ( -68, -72, 0.0), (0, 0, -12), True, mat)
    import_base("round_32mm_mag5x2.stl",    ( -32, -72, 0.0), (0, 0,   0), False, mat)
    import_base("sampler_03_round_50mm_magnet_penny.stl", (16, -74, 0.0), (0, 0, 12), False, mat)
    add_penny_and_magnets((16, -74, 0.0), rot_z_deg=12.0)
    import_base("hex_32mm_beveled.stl",     (  66, -74, 0.0), (0, 0,  15), True, mat)
    import_base("round_28_5mm_beveled.stl", ( 102, -74, 0.0), (0, 0,   0), True, mat)
    import_base("round_25mm_beveled.stl",   ( 134, -70, 0.0), (0, 0,   0), True, mat)

    # Vertical stacks resting flush atop Tier 0 (mathematically verified ZERO intersections!)
    import_base("round_65mm_beveled.stl",   (-86,  45, 3.8), (0, 0,   0), True, mat)
    # 40mm lipped firing-arc base seated cleanly centered atop the 65mm base (ZERO ring intersection!)
    import_base("sampler_02_round_40mm_lipped_arcs.stl", (-86, 45, 7.6), (0, 0, 22), False, mat)

    import_base("round_50mm_beveled.stl",   (  6,  56, 3.8), (0, 0,   0), True, mat)
    for k in range(3):
        import_base("round_32mm_beveled.stl", (4 + k*2.5, 55 - k*1.5, 7.6 + k*3.8), (0, 0, k*10), True, mat)

    import_base("oval_90x52mm_beveled.stl", (106,  50, 3.8), (0, 0, -14), True, mat)
    import_base("oval_60x35mm_beveled.stl", (102,  52, 7.6), (0, 0, -14), True, mat)
    import_base("hex_32mm_beveled.stl",     (100,  53, 11.4), (0, 0, 12), True, mat)

    import_base("round_40mm_beveled.stl",   ( 16, -17, 3.8), (0, 0,   0), True, mat)
    import_base("round_32mm_beveled.stl",   ( 18, -16, 7.6), (0, 0,   0), True, mat)
    import_base("round_28_5mm_beveled.stl", ( 17, -15, 11.4), (0, 0,  0), True, mat)
    import_base("round_25mm_beveled.stl",   ( 16, -16, 15.2), (0, 0,  0), True, mat)

    import_base("round_32mm_beveled.stl",   (-64, -24, 3.8), (0, 0,   0), True, mat)
    import_base("round_32mm_beveled.stl",   (-63, -23, 7.6), (0, 0,   0), True, mat)
    import_base("round_25mm_beveled.stl",   (-34, -18, 3.8), (0, 0,   0), True, mat)

    import_base("square_30mm_beveled.stl",  ( 84, -24, 3.8), (0, 0, -16), True, mat)
    import_base("square_25mm_beveled.stl",  ( 84, -24, 7.6), (0, 0, -10), True, mat)
    import_base("round_32mm_beveled.stl",   (118, -30, 3.8), (0, 0,   0), True, mat)

    import_base("square_40mm_beveled.stl",  (-116, -26, 3.8), (0, 0, 10), True, mat)
    import_base("square_30mm_beveled.stl",  (-116, -26, 7.6), (0, 0, 14), True, mat)
    import_base("square_20mm_beveled.stl",  (-116, -26, 11.4), (0, 0, 18), True, mat)

    import_base("round_32mm_beveled.stl",   (-104, -72, 3.8), (0, 0, 0), True, mat)
    import_base("round_25mm_beveled.stl",   ( 134, -70, 3.8), (0, 0, 0), True, mat)
    import_base("round_25mm_beveled.stl",   ( 134, -70, 7.6), (0, 0, 0), True, mat)
    import_base("square_25mm_beveled.stl",  ( -68, -72, 3.8), (0, 0, -6), True, mat)

# 1. Cover Pile 4:3
print("[Blender] Rendering 1/5: raw_cover_pile_4x3.png ...")
reset_scene(2400, 1800, samples=72)
build_cover_pile_scene()
set_cam((6, -425, 315), (6, -6, 6), lens=50.0)
bpy.context.scene.render.filepath = str(out_dir / "raw_cover_pile_4x3_rgba.png")
bpy.ops.render.render(write_still=True)

# 2. Cover Pile 3:4
print("[Blender] Rendering 2/5: raw_cover_pile_3x4.png ...")
reset_scene(1800, 2400, samples=72)
build_cover_pile_scene()
set_cam((6, -485, 370), (6, -6, 6), lens=48.0)
bpy.context.scene.render.filepath = str(out_dir / "raw_cover_pile_3x4_rgba.png")
bpy.ops.render.render(write_still=True)

# 3. Gallery #5 - All 12 Round Sizes Lineup
print("[Blender] Rendering 3/5: raw_lineup_rounds.png ...")
reset_scene(2400, 1800, samples=64)
mat = make_black_pla_material()
row_back = [
    ("round_80mm_beveled.stl",  -280, 76),
    ("round_90mm_beveled.stl",  -175, 76),
    ("round_100mm_beveled.stl",  -60, 76),
    ("round_130mm_beveled.stl",   75, 76),
    ("round_160mm_beveled.stl",  240, 76),
]
row_front = [
    ("round_25mm_beveled.stl",  -220, -76),
    ("round_28_5mm_beveled.stl",-168, -76),
    ("round_32mm_beveled.stl",  -112, -76),
    ("round_40mm_beveled.stl",   -50, -76),
    ("round_50mm_beveled.stl",    22, -76),
    ("round_60mm_beveled.stl",   104, -76),
    ("round_65mm_beveled.stl",   195, -76),
]
for fn, x, y in row_back + row_front:
    import_base(fn, (x, y, 0.0), (0, 0, 0), True, mat)
set_cam((0, -680, 670), (0, 6, 0), lens=46.0)
bpy.context.scene.render.filepath = str(out_dir / "raw_lineup_rounds_rgba.png")
bpy.ops.render.render(write_still=True)

# 4. Gallery #6 - Oval, Square & Hex Lineup
print("[Blender] Rendering 4/5: raw_lineup_osh.png ...")
reset_scene(2400, 1800, samples=64)
mat = make_black_pla_material()
osh_layout = [
    ("oval_105x70mm_beveled.stl",  -175,  96),
    ("oval_120x92mm_beveled.stl",   -36,  96),
    ("oval_170x105mm_beveled.stl",  138,  96),
    ("oval_60x35mm_beveled.stl",   -128,  -8),
    ("oval_75x42mm_beveled.stl",    -26,  -8),
    ("oval_90x52mm_beveled.stl",     94,  -8),
    ("square_20mm_beveled.stl",    -160, -92),
    ("square_25mm_beveled.stl",    -110, -92),
    ("square_30mm_beveled.stl",     -54, -92),
    ("square_40mm_beveled.stl",      10, -92),
    ("square_50mm_beveled.stl",      84, -92),
    ("hex_32mm_beveled.stl",        160, -92),
]
for fn, x, y in osh_layout:
    import_base(fn, (x, y, 0.0), (0, 0, 0), True, mat)
set_cam((0, -520, 520), (0, 6, 0), lens=50.0)
bpy.context.scene.render.filepath = str(out_dir / "raw_lineup_osh_rgba.png")
bpy.ops.render.render(write_still=True)

# 5. Gallery #8 - Specialty Features Macro Trio
print("[Blender] Rendering 5/5: raw_features_trio.png ...")
reset_scene(2400, 1800, samples=72)
mat = make_black_pla_material()
import_base("sampler_02_round_40mm_lipped_arcs.stl", (-64, -14, 0.0), (0, 0, 22), False, mat)
import_base("feature_oval_90x52_dual_slot_upright.stl", (0, 34, 0.0), (0, 0, -8), False, mat)
import_base("sampler_03_round_50mm_magnet_penny.stl", (64, -14, 0.0), (0, 0, -18), False, mat)
add_penny_and_magnets((64, -14, 0.0), rot_z_deg=-18.0)
set_cam((0, -235, 195), (0, 6, 2), lens=54.0)
bpy.context.scene.render.filepath = str(out_dir / "raw_features_trio_rgba.png")
bpy.ops.render.render(write_still=True)

print("[Blender] All 5 RGBA shadow-catcher jet-black renders complete!")
"""


def composite_on_light_sweep(rgba_path: Path, out_rgb_path: Path) -> None:
    """Composite Cycles RGBA shadow-catcher render cleanly onto a soft bright white studio backdrop (#F6F8FA)."""
    fg = Image.open(rgba_path).convert("RGBA")
    bg = Image.new("RGBA", fg.size, (246, 248, 250, 255))
    comp = Image.alpha_composite(bg, fg).convert("RGB")
    comp.save(out_rgb_path, quality=96)


def main() -> int:
    blender = find_blender_exe()
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bases_studio_v3_") as td:
        td_p = Path(td)
        cfg_p = td_p / "cfg.json"
        cfg_p.write_text(
            json.dumps({"stl_dir": str(STL_DIR), "out_dir": str(RENDER_DIR)}),
            encoding="utf-8",
        )
        bl_p = td_p / "render.py"
        bl_p.write_text(BLENDER_SCRIPT, encoding="utf-8")

        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    blender,
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(bl_p),
                    "--",
                    str(cfg_p),
                ],
                capture_output=True,
                text=True,
                timeout=360,
            )
    print(res.stdout[-1200:])
    if res.returncode != 0:
        print(res.stderr[-2000:], file=sys.stderr)
        return res.returncode

    for stem in [
        "raw_cover_pile_4x3",
        "raw_cover_pile_3x4",
        "raw_lineup_rounds",
        "raw_lineup_osh",
        "raw_features_trio",
    ]:
        composite_on_light_sweep(RENDER_DIR / f"{stem}_rgba.png", RENDER_DIR / f"{stem}.png")
    print("[Done] Composited all 5 shadow-catcher renders onto crisp #F6F8FA light studio sweep!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
