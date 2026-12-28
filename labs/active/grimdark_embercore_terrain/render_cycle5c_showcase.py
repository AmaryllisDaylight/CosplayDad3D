#!/usr/bin/env python3
"""
Cycle 5C Glowing Hero & Optical-Cutaway Studio Renderer (Headless Blender Cycles/OPTIX)
========================================================================================
Renders 3 compact verification boards strictly to Google Drive:
  1. CYCLE5C_TRIO_GLOWING_HERO.jpg     (EC01 + EC02 + EC03 glowing multi-location hero shot!)
  2. CYCLE5C_OPTICAL_CUTAWAY_BOARD.jpg (3-panel cutaway revealing Ø43.6mm pod + 12-sector hub + light pipes!)
  3. CYCLE5C_EC00_POD_KIT.jpg          (Clean studio clay sheet of EC00 hardware kit + marked base cap!)

Uses `@CosplayDad3D` GPU lock (`acquire_blender_gpu_lock`) & auto-detected Blender exe.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

OUT_ROOT = find_drive_root() / "Grim Dark" / "14_Cycle5_EmberCore_LED_Terrain"
PREV_DIR = OUT_ROOT / "_preview_world"


def _run_blender_scene(scene_cfg: dict) -> None:
    blender_exe = find_blender_exe()
    worker = r'''
import json, math, sys, bpy, mathutils
cfg = json.loads(open(sys.argv[-1], "r", encoding="utf-8").read())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type in ("OPTIX", "CUDA"))
except Exception:
    scene.cycles.device = "CPU"
scene.cycles.samples = int(cfg.get("samples", 48))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(cfg["w"])
scene.render.resolution_y = int(cfg["h"])
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = tuple(cfg["bg_rgba"])
bg.inputs["Strength"].default_value = float(cfg.get("bg_strength", 1.0))

# Floor plane
bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, -0.05))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Floor")
fmat.use_nodes = True
bsdf = fmat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = tuple(cfg["floor_rgba"])
bsdf.inputs["Roughness"].default_value = 0.72
floor.data.materials.append(fmat)

def make_mat(spec):
    m = bpy.data.materials.new(spec.get("name", "M"))
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = tuple(spec["color"])
    b.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
    b.inputs["Roughness"].default_value = float(spec.get("roughness", 0.55))
    em = float(spec.get("emission", 0.0))
    if em > 0:
        b.inputs["Emission Color"].default_value = tuple(spec.get("emission_color", spec["color"]))
        b.inputs["Emission Strength"].default_value = em
    return m

for item in cfg["meshes"]:
    bpy.ops.wm.stl_import(filepath=item["stl"])
    obj = bpy.context.active_object
    tx, ty, tz = item.get("translate", [0, 0, 0])
    rx, ry, rz = item.get("rotate_deg", [0, 0, 0])
    obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    obj.location = (tx, ty, tz)
    obj.data.materials.append(make_mat(item["mat"]))

# Studio 3-point lighting
for lt in cfg["lights"]:
    bpy.ops.object.light_add(type="AREA", location=tuple(lt["loc"]))
    lo = bpy.context.active_object
    lo.data.energy = float(lt["energy"])
    lo.data.size = float(lt["size"])
    lo.data.color = tuple(lt["color"])
    direction = mathutils.Vector(lt["target"]) - mathutils.Vector(lt["loc"])
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = float(cfg.get("lens", 46.0))
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = tuple(cfg["cam_loc"])
cdir = mathutils.Vector(cfg["cam_target"]) - cam.location
cam.rotation_euler = cdir.to_track_quat("-Z", "Y").to_euler()
cam_data.clip_end = 5000.0

scene.render.filepath = cfg["out"]
bpy.ops.render.render(write_still=True)
'''
    with tempfile.TemporaryDirectory(prefix="c5c_ren_") as td:
        sc = Path(td) / "scene.py"
        cf = Path(td) / "cfg.json"
        sc.write_text(worker, encoding="utf-8")
        cf.write_text(json.dumps(scene_cfg), encoding="utf-8")
        with acquire_blender_gpu_lock(timeout_s=180.0):
            subprocess.run([str(blender_exe), "--background", "--python", str(sc), "--", str(cf)], check=True)


def _label_image(img_path: Path, title: str, subtitle: str, out_jpg: Path) -> None:
    im = Image.open(img_path).convert("RGB")
    bar = Image.new("RGB", (im.width, 64), (16, 19, 24))
    dr = ImageDraw.Draw(bar)
    try:
        f1 = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 24)
        f2 = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 15)
    except Exception:
        f1 = ImageFont.load_default()
        f2 = f1
    dr.text((22, 10), title, fill=(242, 246, 250), font=f1)
    dr.text((22, 39), subtitle, fill=(130, 210, 245), font=f2)
    out = Image.new("RGB", (im.width, im.height + 64), (16, 19, 24))
    out.paste(bar, (0, 0))
    out.paste(im, (0, 64))
    out.save(out_jpg, quality=92)


def main() -> None:
    dark_charcoal = {"name": "ArmorBlack", "color": [0.06, 0.068, 0.08, 1.0], "metallic": 0.18, "roughness": 0.56}
    slate_gobo = {"name": "GoboBlack", "color": [0.025, 0.028, 0.032, 1.0], "metallic": 0.05, "roughness": 0.72}
    hub_mat = {"name": "HubMat", "color": [0.11, 0.12, 0.14, 1.0], "metallic": 0.0, "roughness": 0.65}
    pod_mat = {"name": "PodMat", "color": [0.22, 0.25, 0.30, 1.0], "metallic": 0.2, "roughness": 0.45}
    glow_cyan = {"name": "GlowCyan", "color": [0.1, 0.88, 1.0, 1.0], "emission": 18.0, "emission_color": [0.0, 0.85, 1.0, 1.0], "roughness": 0.22}
    glow_orange = {"name": "GlowOrange", "color": [1.0, 0.44, 0.06, 1.0], "emission": 18.0, "emission_color": [1.0, 0.36, 0.02, 1.0], "roughness": 0.25}
    glow_amber = {"name": "GlowAmber", "color": [1.0, 0.55, 0.10, 1.0], "emission": 19.0, "emission_color": [1.0, 0.46, 0.05, 1.0], "roughness": 0.24}
    glow_pipe = {"name": "GlowPipe", "color": [0.2, 1.0, 0.85, 1.0], "emission": 14.0, "emission_color": [0.15, 1.0, 0.75, 1.0], "roughness": 0.15}

    # 1. TRIO GLOWING HERO SHOT (Moody EmberStage Tabletop — full unclipped trio framing!)
    hero_png = PREV_DIR / "_tmp_hero.png"
    _run_blender_scene({
        "w": 1600, "h": 920, "samples": 48, "lens": 38.0,
        "bg_rgba": [0.014, 0.018, 0.026, 1.0], "bg_strength": 1.0,
        "floor_rgba": [0.025, 0.028, 0.036, 1.0],
        "cam_loc": [0, -560, 265], "cam_target": [0, 0, 56],
        "lights": [
            {"loc": [-260, -280, 320], "target": [0, 0, 40], "energy": 360000, "size": 240, "color": [0.78, 0.88, 1.0]},
            {"loc": [290, 180, 260], "target": [0, 0, 60], "energy": 240000, "size": 190, "color": [1.0, 0.85, 0.68]},
            {"loc": [0, 260, 190], "target": [0, 0, 70], "energy": 180000, "size": 180, "color": [0.55, 0.75, 1.0]},
        ],
        "meshes": [
            # EC01 Landing Pad (LEFT)
            {"stl": str(PREV_DIR / "EC01_World_Chassis.stl"), "translate": [-185, 0, 0], "mat": dark_charcoal},
            {"stl": str(PREV_DIR / "EC01_World_Diffuser.stl"), "translate": [-185, 0, 0], "mat": glow_cyan},
            {"stl": str(PREV_DIR / "EC01_World_Gobo.stl"), "translate": [-185, 0, 0], "mat": slate_gobo},
            {"stl": str(PREV_DIR / "EC01_World_Beacons.stl"), "translate": [-185, 0, 0], "mat": glow_orange},
            # EC02 Twin Plasma Reactor (CENTER)
            {"stl": str(PREV_DIR / "EC02_World_Chassis.stl"), "translate": [0, 0, 0], "mat": dark_charcoal},
            {"stl": str(PREV_DIR / "EC02_World_CoolantGlow.stl"), "translate": [0, 0, 0], "mat": glow_cyan},
            {"stl": str(PREV_DIR / "EC02_World_ConsoleGobo.stl"), "translate": [0, 0, 0], "mat": slate_gobo},
            {"stl": str(PREV_DIR / "EC02_World_Dome.stl"), "translate": [0, 0, 0], "mat": glow_cyan},
            # EC03 Ruined Sanctuary Arch (RIGHT)
            {"stl": str(PREV_DIR / "EC03_World_Chassis.stl"), "translate": [185, 0, 0], "mat": dark_charcoal},
            {"stl": str(PREV_DIR / "EC03_World_RoseDiff.stl"), "translate": [185, 0, 0], "mat": glow_amber},
            {"stl": str(PREV_DIR / "EC03_World_RoseGobo.stl"), "translate": [185, 0, 0], "mat": slate_gobo},
            {"stl": str(PREV_DIR / "EC03_World_Flame.stl"), "translate": [185, 0, 0], "mat": glow_orange},
            {"stl": str(PREV_DIR / "EC03_World_LancetGlow.stl"), "translate": [185, 0, 0], "mat": glow_amber},
        ],
        "out": str(hero_png),
    })
    _label_image(
        hero_png,
        "CYCLE 5C · EMBERCORE SYNCHRONIZED ILLUMINATED GRIMDARK TERRAIN (PHASE 1 TRIO)",
        "EC01 Orbital Landing Pad  |  EC02 Twin Plasma Reactor  |  EC03 Ruined Sanctuary Arch — Shared Ø43.6mm Pod · ESP-NOW 0xEC32/0xEC33 · 1.64mm Diffusers",
        OUT_ROOT / "CYCLE5C_TRIO_GLOWING_HERO.jpg",
    )

    # 2. OPTICAL CUTAWAY BOARD (3-panel showing Pod + 12-Sector Hub + 1.75mm PETG Light Pipes!)
    panels = []
    specs = [
        ("EC01", "EC01 Cutaway · 12-Pipe Runway Hub", [0, -230, 118], [0, 0, 18],
         [("EC01_Cutaway_Chassis.stl", dark_charcoal), ("EC01_World_Hub.stl", hub_mat), ("EC01_World_Pod.stl", pod_mat), ("EC01_World_Pipes.stl", glow_pipe), ("EC01_Cutaway_Diffuser.stl", glow_cyan), ("EC01_Cutaway_Gobo.stl", slate_gobo), ("EC01_World_Beacons.stl", glow_orange)]),
        ("EC02", "EC02 Cutaway · Vertical Shaft & Coolant Pipes", [0, -275, 130], [0, 0, 58],
         [("EC02_Cutaway_Chassis.stl", dark_charcoal), ("EC02_World_Hub.stl", hub_mat), ("EC02_World_Pod.stl", pod_mat), ("EC02_World_Pipes.stl", glow_pipe), ("EC02_World_CoolantGlow.stl", glow_cyan), ("EC02_World_Dome.stl", glow_cyan)]),
        ("EC03", "EC03 Cutaway · Altar Shaft & Rose-Window Pipes", [0, -265, 125], [0, 5, 62],
         [("EC03_Cutaway_Chassis.stl", dark_charcoal), ("EC03_World_Hub.stl", hub_mat), ("EC03_World_Pod.stl", pod_mat), ("EC03_World_Pipes.stl", glow_pipe), ("EC03_World_RoseDiff.stl", glow_amber), ("EC03_World_RoseGobo.stl", slate_gobo), ("EC03_World_Flame.stl", glow_orange)]),
    ]
    for tag, label, cloc, ctgt, mesh_list in specs:
        pp = PREV_DIR / f"_tmp_cut_{tag}.png"
        _run_blender_scene({
            "w": 640, "h": 560, "samples": 36, "lens": 44.0,
            "bg_rgba": [0.03, 0.035, 0.045, 1.0], "bg_strength": 1.0,
            "floor_rgba": [0.055, 0.06, 0.072, 1.0],
            "cam_loc": cloc, "cam_target": ctgt,
            "lights": [
                {"loc": [-160, -200, 260], "target": ctgt, "energy": 250000, "size": 160, "color": [1.0, 1.0, 1.0]},
                {"loc": [200, -80, 180], "target": ctgt, "energy": 140000, "size": 130, "color": [0.8, 0.9, 1.0]},
            ],
            "meshes": [{"stl": str(PREV_DIR / fn), "mat": mat} for fn, mat in mesh_list],
            "out": str(pp),
        })
        panels.append((label, Image.open(pp).convert("RGB")))

    board = Image.new("RGB", (640 * 3, 560 + 44), (16, 19, 24))
    dr = ImageDraw.Draw(board)
    try:
        ft = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 18)
    except Exception:
        ft = ImageFont.load_default()
    for i, (lbl, im) in enumerate(panels):
        board.paste(im, (i * 640, 44))
        dr.text((i * 640 + 18, 12), lbl, fill=(220, 240, 255), font=ft)
    board.save(OUT_ROOT / "CYCLE5C_OPTICAL_CUTAWAY_BOARD.jpg", quality=92)

    # 3. EC00 UNIVERSAL POD HARDWARE KIT SHEET (Shows marked COSPLAY/DAD 3D Base Cap!)
    ec00_png = PREV_DIR / "_tmp_ec00.png"
    ec00_dir = OUT_ROOT / "EC00_Universal_Pod_Kit"
    clay = {"name": "Clay", "color": [0.44, 0.46, 0.49, 1.0], "roughness": 0.52}
    _run_blender_scene({
        "w": 1280, "h": 720, "samples": 40, "lens": 42.0,
        "bg_rgba": [0.90, 0.92, 0.94, 1.0], "bg_strength": 1.0,
        "floor_rgba": [0.94, 0.95, 0.96, 1.0],
        "cam_loc": [10, -225, 140], "cam_target": [10, 8, 8],
        "lights": [
            {"loc": [-160, -150, 220], "target": [0, 0, 0], "energy": 260000, "size": 180, "color": [1.0, 0.98, 0.95]},
            {"loc": [180, 100, 180], "target": [0, 0, 0], "energy": 140000, "size": 150, "color": [0.85, 0.92, 1.0]},
        ],
        "meshes": [
            {"stl": str(ec00_dir / "EC00_Pod_Tier2_ESP32_Body.stl"), "translate": [-78, 10, 0], "mat": clay},
            {"stl": str(ec00_dir / "EC00_Pod_Tier2_BaseCap_Marked.stl"), "translate": [-20, 10, 4.0], "rotate_deg": [180, 0, 0], "mat": clay},
            {"stl": str(ec00_dir / "EC00_Pod_Tier1_IRPuck_Sleeve.stl"), "translate": [36, 10, 0], "mat": clay},
            {"stl": str(ec00_dir / "EC00_LightPipe_Bending_Jig.stl"), "translate": [102, 10, 0], "mat": clay},
        ],
        "out": str(ec00_png),
    })
    _label_image(
        ec00_png,
        "EC00 · UNIVERSAL DUAL-COMPATIBLE EMBERCORE POD & LIGHT-PIPE JIG",
        "Tier 2 ESP32 Pod (Ø43.2mm)  |  COSPLAY/DAD 3D Marked Cap  |  Tier 1 Ø30mm IR Puck Sleeve  |  R=25mm + 45° PETG Filament Jig",
        OUT_ROOT / "CYCLE5C_EC00_POD_KIT.jpg",
    )
    print("Rendered all 3 Cycle 5C studio boards ->", OUT_ROOT)


if __name__ == "__main__":
    main()
