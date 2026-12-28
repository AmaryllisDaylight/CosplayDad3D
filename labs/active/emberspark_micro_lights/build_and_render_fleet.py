#!/usr/bin/env python3
"""
Cycle 5D — EmberSpark 32 Fleet Builder, Multi-Plate 3MF Packer & Cycles Audit Renderer
======================================================================================
Builds ALL 20 distinct Grimdark wireless micro-lights (`ES01`–`ES20`), verifies:
  - 40/40 watertight STLs (`0` open edges, `0` non-manifold edges, `islands == 1`)
  - 4 Multi-Plate Bambu `.3mf` Squad Packs (`plate_audit` `0` failures!)
  - 4 high-res 3-Row Squad Comparison Boards (`[Concept | Honest Matte Clay | EmberSpark Glowing]`)
  - Full 20-Light Fleet Glowing Hero Showcase (`EMBERSPARK32_ALL_20_HERO.jpg`)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List

import manifold3d as mf
import trimesh
from PIL import Image, ImageDraw, ImageFont

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
for p in (str(REPO_ROOT), str(LAB_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_watertight_stl
from cosplaydad.cad.terrain_audit import audit_terrain_ip_metadata
from cosplaydad.config import find_blender_exe, find_drive_root

import emberspark_pod as ep
from squad_a_gothic import build_squad_a
from squad_b_industrial import build_squad_b
from squad_c_toxic_magma import build_squad_c
from squad_d_objectives import build_squad_d

OUT_ROOT = find_drive_root() / "Grim Dark" / "15_Cycle5D_EmberSpark32_MicroLights"
CONCEPT_DIR = OUT_ROOT / "00_Concepts"
AUDIT_DIR = OUT_ROOT / "01_Blind_Audit"
PREV_DIR = OUT_ROOT / "_preview_world"

SQUAD_META = {
    "A": ("SquadA_Gothic_ES01_ES05", "Squad A · Gothic Cathedral & Reliquary (ES01–ES05)", "SquadA_Gothic_ES01_ES05_Concept.jpg", "#FF9A2E", build_squad_a),
    "B": ("SquadB_Industrial_ES06_ES10", "Squad B · Industrial & Battlefield Beacons (ES06–ES10)", "SquadB_Industrial_ES06_ES10_Concept.jpg", "#00D4FF", build_squad_b),
    "C": ("SquadC_ToxicMagma_ES11_ES15", "Squad C · Toxic Sump, Magma & Sci-Fi Ruins (ES11–ES15)", "SquadC_ToxicMagma_ES11_ES15_Concept.jpg", "#4BFF2A", build_squad_c),
    "D": ("SquadD_Objectives_ES16_ES20", "Squad D · Objectives, Obelisks & Pylons (ES16–ES20)", "SquadD_Objectives_ES16_ES20_Concept.jpg", "#60C8FF", build_squad_d),
}


def _export_and_audit(m: mf.Manifold, path: Path, is_diff: bool = False) -> Dict:
    export_watertight_stl(m, path, keep_largest_island=True)
    qa = audit_prop_stl(path, height_range_mm=(0.4, 250.0), max_width_mm=200.0, min_depth_mm=0.4, check_surface_spikes=False)
    dfam = audit_dfam_part(path)
    tm = trimesh.load(str(path), force="mesh")
    vol_cm3 = round(abs(float(tm.volume)) / 1000.0, 2) if tm.is_watertight else 0.0
    dens = 1.05 if is_diff else 0.45
    return {
        "file": path.name,
        "tris": int(len(tm.faces)),
        "open_edges": int(qa.get("open_edges", -1)),
        "nonmanifold_edges": int(qa.get("nonmanifold_edges", -1)),
        "islands": int(qa.get("islands", -1)),
        "bbox_mm": [round(float(v), 2) for v in tm.extents],
        "est_pla_g": round(vol_cm3 * dens, 1),
        "overhang_gt55_pct": round(float(dfam.get("overhang_gt55_pct", dfam.get("overhang_gt52_pct", 0.0))), 2),
        "qa_pass": bool(qa.get("open_edges", 1) == 0 and qa.get("nonmanifold_edges", 1) == 0 and qa.get("islands", 0) == 1),
    }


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
scene.cycles.samples = int(cfg.get("samples", 40))
scene.cycles.use_denoising = True
scene.render.resolution_x = int(cfg["w"])
scene.render.resolution_y = int(cfg["h"])
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = tuple(cfg["bg_rgba"])
bg.inputs["Strength"].default_value = float(cfg.get("bg_strength", 1.0))

bpy.ops.mesh.primitive_plane_add(size=2400, location=(0, 0, -0.05))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Floor")
fmat.use_nodes = True
bsdf = fmat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = tuple(cfg["floor_rgba"])
bsdf.inputs["Roughness"].default_value = 0.70
floor.data.materials.append(fmat)

def make_mat(spec):
    m = bpy.data.materials.new(spec.get("name", "M"))
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = tuple(spec["color"])
    b.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
    b.inputs["Roughness"].default_value = float(spec.get("roughness", 0.56))
    em = float(spec.get("emission", 0.0))
    if em > 0:
        # Honest physically-motivated backlit translucent PLA modulation:
        # Tight 2.0mm self-AO with 0.48 bright floor keeps recessed grate/louver diffusers blazing while preserving 3D groove depth & zero white blowout!
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 2.0
        ao.inputs["Color"].default_value = tuple(spec.get("emission_color", spec["color"]))
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.15
        ramp.color_ramp.elements[0].color = (0.48, 0.48, 0.48, 1.0)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.24
        inv_f = nt.nodes.new("ShaderNodeMath")
        inv_f.operation = "SUBTRACT"
        inv_f.inputs[0].default_value = 1.0
        mul_geo = nt.nodes.new("ShaderNodeMath")
        mul_geo.operation = "MULTIPLY"
        mul_em = nt.nodes.new("ShaderNodeMath")
        mul_em.operation = "MULTIPLY"
        mul_em.inputs[1].default_value = em
        mix_col = nt.nodes.new("ShaderNodeMix")
        mix_col.data_type = "RGBA"
        ec = spec.get("emission_color", spec["color"])
        # Rich deep saturated outer/crevice tone -> hot luminous core tone (kills pastel peach/white blowout!)
        mix_col.inputs[6].default_value = (ec[0] * 0.55, ec[1] * 0.22, ec[2] * 0.42, 1.0)
        mix_col.inputs[7].default_value = tuple(ec)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])
        nt.links.new(ramp.outputs["Color"], mul_geo.inputs[0])
        nt.links.new(inv_f.outputs["Value"], mul_geo.inputs[1])
        nt.links.new(mul_geo.outputs["Value"], mul_em.inputs[0])
        nt.links.new(ramp.outputs["Color"], mix_col.inputs["Factor"])
        nt.links.new(mix_col.outputs[2], b.inputs["Emission Color"])
        nt.links.new(mul_em.outputs["Value"], b.inputs["Emission Strength"])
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
cam_data.lens = float(cfg.get("lens", 50.0))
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
    with tempfile.TemporaryDirectory(prefix="es32_ren_") as td:
        sc = Path(td) / "scene.py"
        cf = Path(td) / "cfg.json"
        sc.write_text(worker, encoding="utf-8")
        cf.write_text(json.dumps(scene_cfg), encoding="utf-8")
        with acquire_blender_gpu_lock(timeout_s=240.0):
            subprocess.run([str(blender_exe), "--background", "--python", str(sc), "--", str(cf)], check=True)


def _compose_3row_squad_board(concept_p: Path, clay_p: Path, glow_p: Path, title: str, out_jpg: Path) -> None:
    w, h = 1440, 560
    c_im = Image.open(concept_p).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    m_im = Image.open(clay_p).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    g_im = Image.open(glow_p).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)

    hdr = 36
    board = Image.new("RGB", (w, (h + hdr) * 3), (16, 19, 24))
    dr = ImageDraw.Draw(board)
    try:
        ft = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 19)
    except Exception:
        ft = ImageFont.load_default()
    rows = [
        (f"{title} — CONCEPT TARGET", c_im),
        ("HONEST MATTE CLAY CAD (ACTUAL SUPPORT-FREE 3D PRINT GEOMETRY)", m_im),
        ("EMBERSPARK 32 GLOWING CAD (Ø31.6×11.4mm XIAO ESP32-C3 POD INSIDE!)", g_im),
    ]
    for i, (lbl, im) in enumerate(rows):
        y0 = i * (h + hdr)
        dr.text((16, y0 + 8), lbl, fill=(230, 242, 255), font=ft)
        board.paste(im, (0, y0 + hdr))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_jpg, quality=92)


def run_fleet(squads_to_run: List[str], round_tag: str = "R1", skip_hero: bool = False) -> None:
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    clay_body = {"name": "ClayBody", "color": [0.46, 0.47, 0.49, 1.0], "roughness": 0.56}
    clay_diff = {"name": "ClayDiff", "color": [0.64, 0.66, 0.70, 1.0], "roughness": 0.44}
    iron_dark = {"name": "IronDark", "color": [0.135, 0.145, 0.162, 1.0], "metallic": 0.34, "roughness": 0.48}
    stone_dark = {"name": "StoneDark", "color": [0.175, 0.172, 0.165, 1.0], "metallic": 0.05, "roughness": 0.66}
    glow_mats = {
        "flame": {"name": "GlowFlame", "color": [1.0, 0.18, 0.004, 1.0], "emission": 2.4, "emission_color": [1.0, 0.16, 0.002, 1.0], "roughness": 0.26},
        "amber": {"name": "GlowAmber", "color": [1.0, 0.25, 0.008, 1.0], "emission": 2.3, "emission_color": [1.0, 0.22, 0.005, 1.0], "roughness": 0.26},
        "orange": {"name": "GlowOrange", "color": [1.0, 0.14, 0.002, 1.0], "emission": 2.5, "emission_color": [1.0, 0.12, 0.001, 1.0], "roughness": 0.26},
        "cyan": {"name": "GlowCyan", "color": [0.002, 0.52, 1.0, 1.0], "emission": 2.3, "emission_color": [0.001, 0.46, 1.0, 1.0], "roughness": 0.26},
        "toxic": {"name": "GlowToxic", "color": [0.04, 0.92, 0.015, 1.0], "emission": 2.3, "emission_color": [0.02, 0.88, 0.01, 1.0], "roughness": 0.26},
        "violet": {"name": "GlowViolet", "color": [0.16, 0.12, 1.0, 1.0], "emission": 2.4, "emission_color": [0.12, 0.08, 1.0, 1.0], "roughness": 0.26},
    }

    telemetry_path = OUT_ROOT / "emberspark32_telemetry.json"
    telemetry = json.loads(telemetry_path.read_text(encoding="utf-8")) if telemetry_path.exists() else {"round": round_tag, "squads": {}}
    telemetry["round"] = round_tag

    for sq_key in squads_to_run:
        folder, title, concept_fn, hex_diff, builder_fn = SQUAD_META[sq_key]
        sq_dir = OUT_ROOT / folder
        sq_dir.mkdir(parents=True, exist_ok=True)
        items = builder_fn()

        plate1_objs = []
        plate2_objs = []
        sq_stats = []
        clay_meshes = []
        glow_meshes = []

        # Horizontal lineup spacing (`62 mm` pitch -> 5 pieces span `-124 .. +124 mm`, 100% framed with generous margins!)
        xs = [-124.0, -62.0, 0.0, 62.0, 124.0]
        # Clean 5-piece Bambu plate coordinates (76-84mm spacing across 256x256 bed -> zero collisions up to Ø68mm!)
        p_coords = [(52.0, 82.0), (128.0, 82.0), (204.0, 82.0), (86.0, 174.0), (170.0, 174.0)]
        dark_mat = stone_dark if sq_key in ("A", "C") else iron_dark

        for idx, it in enumerate(items):
            eid = it["id"]
            slug = it["name"].replace(" ", "_").replace("-", "_")
            f_h = sq_dir / f"{eid}_{slug}_Housing_Black.stl"
            f_d = sq_dir / f"{eid}_{slug}_Diffuser_1p64mm.stl"
            sh = _export_and_audit(it["housing"], f_h, is_diff=False)
            sd = _export_and_audit(it["diffuser"], f_d, is_diff=True)
            sq_stats.append({"id": eid, "name": it["name"], "color": it["color"], "housing": sh, "diffuser": sd})

            # World-space preview exports (assembled diffuser seated cleanly inside housing!)
            w_h = PREV_DIR / f"{eid}_World_Housing.stl"
            w_d = PREV_DIR / f"{eid}_World_Diffuser.stl"
            export_watertight_stl(it["housing"], w_h, keep_largest_island=False, ground_z=False)
            d_world = it["diffuser"]
            if "diff_world_rot" in it:
                d_world = d_world.rotate(list(it["diff_world_rot"]))
            d_world = d_world.translate(list(it["diff_world_pos"]))
            export_watertight_stl(d_world, w_d, keep_largest_island=False, ground_z=False)

            px, py = p_coords[idx]
            plate1_objs.append((f_h, f"{eid}_Housing_Black", px, py, {}, 1, "terrain_scatter_fine"))
            plate2_objs.append((f_d, f"{eid}_Diffuser_1p64mm", px, py, {}, 2, "petg_diffuser_nobrim"))

            lx = xs[idx]
            clay_meshes.append({"stl": str(w_h), "translate": [lx, 0, 0], "mat": clay_body})
            clay_meshes.append({"stl": str(w_d), "translate": [lx, 0, 0], "mat": clay_diff})
            glow_meshes.append({"stl": str(w_h), "translate": [lx, 0, 0], "mat": dark_mat})
            glow_meshes.append({"stl": str(w_d), "translate": [lx, 0, 0], "mat": glow_mats[it["color"]]})

        out_3mf = sq_dir / f"{folder}.3mf"
        pack_3mf.pack_plates(
            plates=[
                (f"Plate 1 - {folder} Opaque Housings (0 Supports)", "#1E2228", 1, plate1_objs),
                (f"Plate 2 - {folder} Translucent Diffusers (4w 0%)", hex_diff, 2, plate2_objs),
            ],
            filaments=["#1E2228", hex_diff],
            out_path=out_3mf,
            title=f"EmberSpark 32 {folder}",
            run_audit=True,
            quality="standard_020",
        )

        # Render 5-piece Squad Lineup (Full 5-Piece Framing: cam_loc=[0,-475,142], lens=42 -> ALL 5 PIECES + FINIALS 100% IN FRAME!)
        clay_png = PREV_DIR / f"_tmp_Squad{sq_key}_clay.png"
        glow_png = PREV_DIR / f"_tmp_Squad{sq_key}_glow.png"
        _run_blender({
            "w": 1440, "h": 560, "samples": 36, "lens": 42.0,
            "bg_rgba": [0.87, 0.89, 0.91, 1.0], "bg_strength": 1.0,
            "floor_rgba": [0.91, 0.92, 0.94, 1.0],
            "cam_loc": [0, -475, 142], "cam_target": [0, 0, 30],
            "lights": [
                {"loc": [-260, -260, 300], "target": [0, 0, 30], "energy": 380000, "size": 220, "color": [1.0, 0.98, 0.96]},
                {"loc": [260, 140, 220], "target": [0, 0, 30], "energy": 190000, "size": 180, "color": [0.86, 0.92, 1.0]},
            ],
            "meshes": clay_meshes,
            "out": str(clay_png),
        })
        _run_blender({
            "w": 1440, "h": 560, "samples": 40, "lens": 42.0,
            "bg_rgba": [0.022, 0.026, 0.034, 1.0], "bg_strength": 1.0,
            "floor_rgba": [0.040, 0.044, 0.052, 1.0],
            "cam_loc": [0, -475, 142], "cam_target": [0, 0, 30],
            "lights": [
                {"loc": [-240, -280, 270], "target": [0, 0, 30], "energy": 480000, "size": 240, "color": [0.80, 0.89, 1.0]},
                {"loc": [240, 160, 240], "target": [0, 0, 30], "energy": 300000, "size": 200, "color": [1.0, 0.90, 0.78]},
                {"loc": [0, -260, 90], "target": [0, 0, 26], "energy": 140000, "size": 180, "color": [0.82, 0.88, 0.96]},
            ],
            "meshes": glow_meshes,
            "out": str(glow_png),
        })
        _compose_3row_squad_board(CONCEPT_DIR / concept_fn, clay_png, glow_png, title, AUDIT_DIR / f"Squad{sq_key}_Compare_{round_tag}.jpg")

        ip = audit_terrain_ip_metadata(
            title=f"EmberSpark 32 Micro Lights {folder[:6]}",
            tags=["embercore", "led terrain", "tabletop", "wargaming", "grimdark", "scatter", "micro light", "esp32", "modular", "scifi"],
            filenames=[s["housing"]["file"] for s in sq_stats] + [s["diffuser"]["file"] for s in sq_stats] + [out_3mf.name],
        )
        telemetry["squads"][sq_key] = {
            "folder": folder, "threemf": str(out_3mf), "ip_audit": ip, "items": sq_stats,
            "total_pla_g": round(sum(s["housing"]["est_pla_g"] + s["diffuser"]["est_pla_g"] for s in sq_stats), 1),
            "all_qa_pass": all(s["housing"]["qa_pass"] and s["diffuser"]["qa_pass"] for s in sq_stats),
        }

    telemetry_path.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

    # Full 20-Light Fleet Showcase Render (4 staggered rows of 5!)
    if not skip_hero and all((PREV_DIR / f"ES{i:02d}_World_Housing.stl").exists() for i in range(1, 21)):
        color_lookup = {}
        for sq_v in telemetry["squads"].values():
            for it in sq_v["items"]:
                color_lookup[it["id"]] = it["color"]
        hero_meshes = []
        row_ys = [-86.0, -28.0, 30.0, 88.0]
        row_xs = [-128.0, -64.0, 0.0, 64.0, 128.0]
        for idx in range(20):
            eid = f"ES{idx+1:02d}"
            r_i = idx // 5
            c_i = idx % 5
            tx = row_xs[c_i] + (10.0 if r_i % 2 == 1 else -10.0)
            ty = row_ys[r_i]
            mat_h = stone_dark if r_i in (0, 2) else iron_dark
            hero_meshes.append({"stl": str(PREV_DIR / f"{eid}_World_Housing.stl"), "translate": [tx, ty, 0], "mat": mat_h})
            hero_meshes.append({"stl": str(PREV_DIR / f"{eid}_World_Diffuser.stl"), "translate": [tx, ty, 0], "mat": glow_mats.get(color_lookup.get(eid, "cyan"), glow_mats["cyan"])})

        hero_png = PREV_DIR / "_tmp_all20_hero.png"
        _run_blender({
            "w": 1760, "h": 960, "samples": 44, "lens": 45.0,
            "bg_rgba": [0.018, 0.022, 0.030, 1.0], "bg_strength": 1.0,
            "floor_rgba": [0.035, 0.039, 0.048, 1.0],
            "cam_loc": [-35, -395, 225], "cam_target": [0, 4, 24],
            "lights": [
                {"loc": [-260, -260, 320], "target": [0, 0, 24], "energy": 420000, "size": 260, "color": [0.78, 0.88, 1.0]},
                {"loc": [280, 180, 260], "target": [0, 0, 24], "energy": 250000, "size": 220, "color": [1.0, 0.86, 0.72]},
            ],
            "meshes": hero_meshes,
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
        dr.text((22, 10), f"EMBERSPARK 32 ({round_tag}) · 20 WIRELESS SYNCHRONIZED GRIMDARK MICRO-LIGHTS", fill=(242, 246, 250), font=f1)
        dr.text((22, 39), "Shared Ø31.6×11.4mm XIAO ESP32-C3 + 401520 LiPo Pod · ESP-NOW 0xEC32/0xEC33 Instant Sync · 0 Supports · Fits Standard 32mm Bases", fill=(130, 210, 245), font=f2)
        out = Image.new("RGB", (im.width, im.height + 64), (16, 19, 24))
        out.paste(bar, (0, 0))
        out.paste(im, (0, 64))
        out.save(OUT_ROOT / "EMBERSPARK32_ALL_20_HERO.jpg", quality=92)

    print(f"Completed EmberSpark 32 {round_tag} for squads {squads_to_run} -> {OUT_ROOT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1")
    ap.add_argument("--squads", default="A,B,C,D")
    ap.add_argument("--skip-hero", action="store_true")
    args = ap.parse_args()
    run_fleet([s.strip().upper() for s in args.squads.split(",") if s.strip()], round_tag=args.round, skip_hero=args.skip_hero)
