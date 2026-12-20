#!/usr/bin/env python3
"""
Fast Headless Blender 5.2 Studio Proof Renderer for MW_99 Bespoke Hero STLs.
Usage:
  blender -b -P render_mw99_heroes_board.py -- <char_dir> <hex_color> [series_prefix]
Renders every Bespoke Hero STL in `<char_dir>/05_Final_STL_Under500k/` (Front Metallic + 3/4 Raking Clay)
from `ACCESSORY_MANIFEST.json` (`mw99_bespoke_hero == True` or `id` starting with `H`), falling back to
`MW*_C*_H*.stl`, and writes a render manifest for proof-board composition.
"""

import bpy, json, math, sys, tempfile
from pathlib import Path
from mathutils import Vector

argv = sys.argv
if "--" in argv:
    user_args = argv[argv.index("--") + 1 :]
else:
    user_args = argv[-2:]

char_dir = Path(user_args[0])
hex_col = (user_args[1] if len(user_args) >= 2 else "D8B154").lstrip("#")
if len(hex_col) < 6:
    hex_col = "D8B154"
series_prefix = user_args[2] if len(user_args) >= 3 else None

r_c = int(hex_col[0:2], 16) / 255.0
g_c = int(hex_col[2:4], 16) / 255.0
b_c = int(hex_col[4:6], 16) / 255.0

stl_dir = char_dir / "05_Final_STL_Under500k"
hero_stls = []
man_path = char_dir / "ACCESSORY_MANIFEST.json"
if man_path.exists():
    try:
        man = json.loads(man_path.read_text(encoding="utf-8"))
        seen_paths = set()
        for p in man.get("pieces", []):
            is_hero = bool(p.get("mw99_bespoke_hero")) or str(p.get("id", "")).startswith("H")
            if not is_hero:
                continue
            cand = None
            raw_p = p.get("path")
            if raw_p and Path(raw_p).exists():
                cand = Path(raw_p)
            elif p.get("file"):
                cand = stl_dir / p["file"]
            if cand is not None and cand.exists():
                key = str(cand.resolve())
                if key not in seen_paths:
                    seen_paths.add(key)
                    hero_stls.append(cand)
    except Exception as exc:
        print(f"[WARN] Manifest hero discovery failed ({man_path}): {exc}")

if not hero_stls:
    if series_prefix:
        hero_stls = sorted(stl_dir.glob(f"{series_prefix}_C*_H*.stl"))
    if not hero_stls:
        hero_stls = sorted(stl_dir.glob("MW*_C*_H*.stl"))

if not hero_stls:
    print("No Hero STLs found in", stl_dir)
    sys.exit(0)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 560
scene.render.resolution_y = 560
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = 0.30

world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.36, 0.40, 0.48, 1.0)
bg.inputs[1].default_value = 1.15

bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, -60))
plane = bpy.context.active_object
m_bg = bpy.data.materials.new("VelvetBG")
m_bg.use_nodes = True
m_bg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.018, 0.028, 0.068, 1.0)
m_bg.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
plane.data.materials.append(m_bg)

def add_light(name, loc, rot_deg, energy, size, col=(1.0, 0.98, 0.92)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, col
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

add_light("Key", (-150, -120, 200), (42, -32, -25), 250000, 170, (1.0, 0.96, 0.88))
add_light("Top", (0, -35, 260), (8, 0, 0), 170000, 230, (1.0, 0.99, 0.96))
add_light("Rim", (170, 130, 140), (-45, 38, 135), 140000, 130, (0.80, 0.88, 1.0))

def make_mat(name, col, metallic, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    return m

mat_metal = make_mat("HeroMetal", (min(1.0, r_c * 1.08), min(1.0, g_c * 1.08), min(1.0, b_c * 1.08)), 0.78, 0.25)
mat_clay = make_mat("HeroClay", (0.80, 0.82, 0.86), 0.08, 0.34)

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 75
cam_d.clip_start = 0.5
cam_d.clip_end = 50000.0
cam_o = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim(loc, target):
    cam_o.location = Vector(loc)
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat("-Z", "Y").to_euler()

tmp_dir = Path(tempfile.mkdtemp(prefix="mw99_hero_"))
rendered = []

for stl_p in hero_stls:
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name != "Plane":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.stl_import(filepath=str(stl_p))
    obj = bpy.context.active_object
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs, ys, zs = [v.x for v in bb], [v.y for v in bb], [v.z for v in bb]
    dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    obj.location = (-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), -min(zs))
    bpy.context.view_layer.update()

    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    mod = obj.modifiers.new("Crease", "EDGE_SPLIT")
    mod.split_angle = math.radians(36.0)
    mod.use_edge_angle = True

    span = max(dx, dy, dz * 1.4, 34.0)
    dist = span * 2.25

    # Front Metallic (+Z)
    obj.data.materials.clear()
    obj.data.materials.append(mat_metal)
    aim((0.0, -0.14 * dist, dist), (0.0, 0.0, 0.45 * dz))
    p_front = tmp_dir / f"{stl_p.stem}_front.png"
    scene.render.filepath = str(p_front)
    bpy.ops.render.render(write_still=True)

    # 3/4 Raking Studio Clay
    obj.data.materials.clear()
    obj.data.materials.append(mat_clay)
    aim((0.52 * dist, -0.68 * dist, 0.72 * dist), (0.0, 0.0, 0.45 * dz))
    p_34 = tmp_dir / f"{stl_p.stem}_34.png"
    scene.render.filepath = str(p_34)
    bpy.ops.render.render(write_still=True)

    rendered.append((stl_p.name, f"{dx:.0f}x{dy:.0f}x{dz:.0f}mm", p_front, p_34))

# Save render manifest for Python proof-sheet composition
(tmp_dir / "manifest.json").write_text(json.dumps([(n, d, str(pf), str(p3)) for (n, d, pf, p3) in rendered]), encoding="utf-8")
print(f"HERO_RENDER_TMP={tmp_dir}")
