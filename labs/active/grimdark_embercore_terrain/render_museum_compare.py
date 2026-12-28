#!/usr/bin/env python3
"""
Cycle 5C Museum Comparison & Blind-Grading Sheet Renderer (Headless Blender Cycles/OPTIX)
=========================================================================================
Generates:
  1. 3-Panel Audit Boards (`EC01_Compare_R{n}.jpg`, `EC02_Compare_R{n}.jpg`, `EC03_Compare_R{n}.jpg`):
       [Left: Concept Target] | [Center: Honest Matte Clay CAD] | [Right: Glowing EmberCore CAD]
     Designed for ruthless fail-closed dual-tier blind judging (Flash + Pro)!
  2. Updated `CYCLE5C_TRIO_GLOWING_HERO.jpg` & `CYCLE5C_OPTICAL_CUTAWAY_BOARD.jpg`!
"""

from __future__ import annotations

import argparse
import json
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
CONCEPT_DIR = OUT_ROOT / "00_Concepts"
AUDIT_DIR = OUT_ROOT / "01_Blind_Audit"


def _run_blender(scene_cfg: dict) -> None:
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
scene.cycles.samples = int(cfg.get("samples", 44))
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

bpy.ops.mesh.primitive_plane_add(size=2200, location=(0, 0, -0.05))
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
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = tuple(spec["color"])
    b.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
    b.inputs["Roughness"].default_value = float(spec.get("roughness", 0.56))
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

for lt in cfg["lights"]:
    bpy.ops.object.light_add(type="AREA", location=tuple(lt["loc"]))
    lo = bpy.context.active_object
    lo.data.energy = float(lt["energy"])
    lo.data.size = float(lt["size"])
    lo.data.color = tuple(lt["color"])
    direction = mathutils.Vector(lt["target"]) - mathutils.Vector(lt["loc"])
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = float(cfg.get("lens", 45.0))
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
    with tempfile.TemporaryDirectory(prefix="c5cm_ren_") as td:
        sc = Path(td) / "scene.py"
        cf = Path(td) / "cfg.json"
        sc.write_text(worker, encoding="utf-8")
        cf.write_text(json.dumps(scene_cfg), encoding="utf-8")
        with acquire_blender_gpu_lock(timeout_s=240.0):
            subprocess.run([str(blender_exe), "--background", "--python", str(sc), "--", str(cf)], check=True)


def _compose_3panel(concept_path: Path, clay_png: Path, glow_png: Path, title: str, out_jpg: Path) -> None:
    size = 640
    c_im = Image.open(concept_path).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    m_im = Image.open(clay_png).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    g_im = Image.open(glow_png).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)

    board = Image.new("RGB", (size * 3, size + 48), (16, 19, 24))
    dr = ImageDraw.Draw(board)
    try:
        ft = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 18)
    except Exception:
        ft = ImageFont.load_default()
    labels = [f"{title} — CONCEPT TARGET", "HONEST MATTE CLAY CAD", "EMBERCORE GLOWING CAD"]
    for i, (lbl, im) in enumerate(zip(labels, (c_im, m_im, g_im))):
        board.paste(im, (i * size, 48))
        dr.text((i * size + 16, 14), lbl, fill=(232, 242, 255), font=ft)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_jpg, quality=92)


def render_all(round_tag: str = "R1", only: str = "") -> None:
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    clay_body = {"name": "ClayBody", "color": [0.46, 0.47, 0.49, 1.0], "roughness": 0.56}
    clay_accent = {"name": "ClayAcc", "color": [0.36, 0.38, 0.41, 1.0], "roughness": 0.52}
    clay_diff = {"name": "ClayDiff", "color": [0.64, 0.66, 0.69, 1.0], "roughness": 0.44}

    iron_dark = {"name": "IronDark", "color": [0.09, 0.098, 0.11, 1.0], "metallic": 0.30, "roughness": 0.52}
    stone_dark = {"name": "StoneDark", "color": [0.14, 0.138, 0.132, 1.0], "metallic": 0.04, "roughness": 0.72}
    hard_black = {"name": "HardBlack", "color": [0.032, 0.036, 0.044, 1.0], "metallic": 0.25, "roughness": 0.50}
    hub_mat = {"name": "HubMat", "color": [0.12, 0.13, 0.16, 1.0], "roughness": 0.62}
    pod_mat = {"name": "PodMat", "color": [0.24, 0.27, 0.32, 1.0], "metallic": 0.2, "roughness": 0.45}

    glow_cyan = {"name": "GlowCyan", "color": [0.02, 0.72, 1.0, 1.0], "emission": 5.4, "emission_color": [0.01, 0.65, 1.0, 1.0], "roughness": 0.25}
    glow_orange = {"name": "GlowOrange", "color": [1.0, 0.20, 0.01, 1.0], "emission": 5.8, "emission_color": [1.0, 0.18, 0.005, 1.0], "roughness": 0.26}
    glow_amber = {"name": "GlowAmber", "color": [1.0, 0.30, 0.02, 1.0], "emission": 5.2, "emission_color": [1.0, 0.26, 0.01, 1.0], "roughness": 0.26}
    glow_pipe = {"name": "GlowPipe", "color": [0.15, 0.95, 0.80, 1.0], "emission": 7.5, "emission_color": [0.10, 0.95, 0.75, 1.0], "roughness": 0.18}

    kit_cfgs = [
        (
            "EC01",
            CONCEPT_DIR / "EC01_Concept_Hero.jpg",
            [-145, -185, 145], [0, 0, 16], 42.0,
            [
                ("EC01_World_Chassis.stl", clay_body, iron_dark),
                ("EC01_World_DarkHardware.stl", clay_accent, hard_black),
                ("EC01_World_CyanGlow.stl", clay_diff, glow_cyan),
                ("EC01_World_OrangeGlow.stl", clay_diff, glow_orange),
            ],
        ),
        (
            "EC02",
            CONCEPT_DIR / "EC02_Concept_Hero.jpg",
            [-162, -278, 165], [0, 4, 60], 42.0,
            [
                ("EC02_World_Chassis.stl", clay_body, iron_dark),
                ("EC02_World_DarkHardware.stl", clay_accent, hard_black),
                ("EC02_World_CyanGlow.stl", clay_diff, glow_cyan),
            ],
        ),
        (
            "EC03",
            CONCEPT_DIR / "EC03_Concept_Hero.jpg",
            [-152, -285, 145], [0, 8, 64], 42.0,
            [
                ("EC03_World_Chassis.stl", clay_body, stone_dark),
                ("EC03_World_DarkHardware.stl", clay_accent, hard_black),
                ("EC03_World_AmberGlow.stl", clay_diff, glow_amber),
                ("EC03_World_FlameGlow.stl", clay_diff, glow_orange),
            ],
        ),
    ]

    for tag, concept_p, cam_loc, cam_tgt, lens, items in kit_cfgs:
        if only and tag != only:
            continue
        clay_p = PREV_DIR / f"_tmp_{tag}_clay.png"
        glow_p = PREV_DIR / f"_tmp_{tag}_glow.png"

        # Honest Monochrome Clay Render
        _run_blender({
            "w": 720, "h": 720, "samples": 40, "lens": lens,
            "bg_rgba": [0.88, 0.90, 0.92, 1.0], "bg_strength": 1.0,
            "floor_rgba": [0.92, 0.93, 0.95, 1.0],
            "cam_loc": cam_loc, "cam_target": cam_tgt,
            "lights": [
                {"loc": [-240, -220, 290], "target": cam_tgt, "energy": 360000, "size": 200, "color": [1.0, 0.98, 0.96]},
                {"loc": [240, 120, 220], "target": cam_tgt, "energy": 180000, "size": 170, "color": [0.85, 0.92, 1.0]},
            ],
            "meshes": [{"stl": str(PREV_DIR / fn), "mat": m_clay} for fn, m_clay, _ in items],
            "out": str(clay_p),
        })

        # EmberStage Glowing Hero Render
        _run_blender({
            "w": 720, "h": 720, "samples": 44, "lens": lens,
            "bg_rgba": [0.025, 0.030, 0.038, 1.0], "bg_strength": 1.0,
            "floor_rgba": [0.042, 0.046, 0.055, 1.0],
            "cam_loc": cam_loc, "cam_target": cam_tgt,
            "lights": [
                {"loc": [-240, -240, 280], "target": cam_tgt, "energy": 340000, "size": 210, "color": [0.76, 0.86, 1.0]},
                {"loc": [240, 140, 220], "target": cam_tgt, "energy": 220000, "size": 180, "color": [1.0, 0.88, 0.75]},
                {"loc": [0, 260, 190], "target": cam_tgt, "energy": 160000, "size": 170, "color": [0.65, 0.80, 1.0]},
            ],
            "meshes": [{"stl": str(PREV_DIR / fn), "mat": m_glow} for fn, _, m_glow in items],
            "out": str(glow_p),
        })

        _compose_3panel(concept_p, clay_p, glow_p, tag, AUDIT_DIR / f"{tag}_Compare_{round_tag}.jpg")

    if only:
        return

    # Combined Glowing Trio Hero Shot
    hero_png = PREV_DIR / "_tmp_trio_hero.png"
    _run_blender({
        "w": 1680, "h": 920, "samples": 48, "lens": 38.0,
        "bg_rgba": [0.020, 0.024, 0.032, 1.0], "bg_strength": 1.0,
        "floor_rgba": [0.036, 0.040, 0.048, 1.0],
        "cam_loc": [-35, -565, 275], "cam_target": [0, 4, 58],
        "lights": [
            {"loc": [-300, -300, 340], "target": [0, 0, 50], "energy": 440000, "size": 260, "color": [0.78, 0.88, 1.0]},
            {"loc": [320, 180, 280], "target": [0, 0, 60], "energy": 280000, "size": 210, "color": [1.0, 0.86, 0.70]},
            {"loc": [0, 280, 200], "target": [0, 0, 70], "energy": 200000, "size": 200, "color": [0.60, 0.78, 1.0]},
        ],
        "meshes": [
            # EC01 Left (rotated -25 deg so both chevron ramp & blast crater show!)
            {"stl": str(PREV_DIR / "EC01_World_Chassis.stl"), "translate": [-192, 0, 0], "rotate_deg": [0, 0, 25], "mat": iron_dark},
            {"stl": str(PREV_DIR / "EC01_World_DarkHardware.stl"), "translate": [-192, 0, 0], "rotate_deg": [0, 0, 25], "mat": hard_black},
            {"stl": str(PREV_DIR / "EC01_World_CyanGlow.stl"), "translate": [-192, 0, 0], "rotate_deg": [0, 0, 25], "mat": glow_cyan},
            {"stl": str(PREV_DIR / "EC01_World_OrangeGlow.stl"), "translate": [-192, 0, 0], "rotate_deg": [0, 0, 25], "mat": glow_orange},
            # EC02 Center
            {"stl": str(PREV_DIR / "EC02_World_Chassis.stl"), "translate": [0, 0, 0], "rotate_deg": [0, 0, 14], "mat": iron_dark},
            {"stl": str(PREV_DIR / "EC02_World_DarkHardware.stl"), "translate": [0, 0, 0], "rotate_deg": [0, 0, 14], "mat": hard_black},
            {"stl": str(PREV_DIR / "EC02_World_CyanGlow.stl"), "translate": [0, 0, 0], "rotate_deg": [0, 0, 14], "mat": glow_cyan},
            # EC03 Right
            {"stl": str(PREV_DIR / "EC03_World_Chassis.stl"), "translate": [192, 0, 0], "rotate_deg": [0, 0, -14], "mat": stone_dark},
            {"stl": str(PREV_DIR / "EC03_World_DarkHardware.stl"), "translate": [192, 0, 0], "rotate_deg": [0, 0, -14], "mat": hard_black},
            {"stl": str(PREV_DIR / "EC03_World_AmberGlow.stl"), "translate": [192, 0, 0], "rotate_deg": [0, 0, -14], "mat": glow_amber},
            {"stl": str(PREV_DIR / "EC03_World_FlameGlow.stl"), "translate": [192, 0, 0], "rotate_deg": [0, 0, -14], "mat": glow_orange},
        ],
        "out": str(hero_png),
    })
    im = Image.open(hero_png).convert("RGB")
    bar = Image.new("RGB", (im.width, 64), (16, 19, 24))
    dr = ImageDraw.Draw(bar)
    try:
        f1 = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 24)
        f2 = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 15)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    dr.text((22, 10), f"CYCLE 5C MUSEUM EDITION ({round_tag}) · EMBERCORE SYNCHRONIZED GRIMDARK TERRAIN", fill=(242, 246, 250), font=f1)
    dr.text((22, 39), "EC01 Orbital Landing Pad  |  EC02 Twin Plasma Reactor  |  EC03 Ruined Sanctuary Arch — 3.5mm Feathered Battle-Mat Bases · Shared Ø43.6mm Pod · ESP-NOW", fill=(130, 210, 245), font=f2)
    out = Image.new("RGB", (im.width, im.height + 64), (16, 19, 24))
    out.paste(bar, (0, 0))
    out.paste(im, (0, 64))
    out.save(OUT_ROOT / "CYCLE5C_TRIO_GLOWING_HERO.jpg", quality=92)

    # 3-Panel Optical Cutaway Board
    cut_specs = [
        ("EC01", "EC01 Cutaway · Pod, 12-Sector Hub & Ramp Pipes", [0, -235, 118], [0, 0, 20],
         [("EC01_Cutaway_Chassis.stl", iron_dark), ("EC01_World_Hub.stl", hub_mat), ("EC01_World_Pod.stl", pod_mat), ("EC01_World_Pipes.stl", glow_pipe), ("EC01_World_OrangeGlow.stl", glow_orange)]),
        ("EC02", "EC02 Cutaway · Generator-Core Pod & Ribbed Coils", [0, -270, 118], [0, 4, 52],
         [("EC02_Cutaway_Chassis.stl", iron_dark), ("EC02_World_Hub.stl", hub_mat), ("EC02_World_Pod.stl", pod_mat), ("EC02_World_Pipes.stl", glow_pipe), ("EC02_World_CyanGlow.stl", glow_cyan), ("EC02_World_DarkHardware.stl", hard_black)]),
        ("EC03", "EC03 Cutaway · Altar-Crypt Pod & Rose Pipes", [0, -270, 118], [0, 8, 56],
         [("EC03_Cutaway_Chassis.stl", stone_dark), ("EC03_World_Hub.stl", hub_mat), ("EC03_World_Pod.stl", pod_mat), ("EC03_World_Pipes.stl", glow_pipe), ("EC03_World_AmberGlow.stl", glow_amber), ("EC03_World_FlameGlow.stl", glow_orange), ("EC03_World_DarkHardware.stl", hard_black)]),
    ]
    panels = []
    for tag, lbl, cloc, ctgt, mlist in cut_specs:
        pp = PREV_DIR / f"_tmp_cut_{tag}.png"
        _run_blender({
            "w": 640, "h": 560, "samples": 36, "lens": 44.0,
            "bg_rgba": [0.03, 0.035, 0.045, 1.0], "bg_strength": 1.0,
            "floor_rgba": [0.055, 0.06, 0.072, 1.0],
            "cam_loc": cloc, "cam_target": ctgt,
            "lights": [
                {"loc": [-160, -200, 260], "target": ctgt, "energy": 280000, "size": 160, "color": [1.0, 1.0, 1.0]},
                {"loc": [200, -80, 180], "target": ctgt, "energy": 160000, "size": 130, "color": [0.8, 0.9, 1.0]},
            ],
            "meshes": [{"stl": str(PREV_DIR / fn), "mat": mat} for fn, mat in mlist],
            "out": str(pp),
        })
        panels.append((lbl, Image.open(pp).convert("RGB")))
    cboard = Image.new("RGB", (640 * 3, 560 + 44), (16, 19, 24))
    cdr = ImageDraw.Draw(cboard)
    try:
        ft = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 18)
    except Exception:
        ft = ImageFont.load_default()
    for i, (lbl, pim) in enumerate(panels):
        cboard.paste(pim, (i * 640, 44))
        cdr.text((i * 640 + 18, 12), lbl, fill=(220, 240, 255), font=ft)
    cboard.save(OUT_ROOT / "CYCLE5C_OPTICAL_CUTAWAY_BOARD.jpg", quality=92)
    print(f"Rendered {round_tag} comparison sheets + trio hero + cutaway board -> {OUT_ROOT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    render_all(round_tag=args.round, only=args.only)
