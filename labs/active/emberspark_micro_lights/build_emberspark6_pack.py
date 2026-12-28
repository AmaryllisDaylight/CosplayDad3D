#!/usr/bin/env python3
"""
EmberSpark 6 — Cherry-Picked Grimdark Tactical Objective Pack (Triple-Mode!)
=============================================================================
Curates ONLY our 6 highest-scoring dual-tier SHIP micro-lights (8.25 Flash / 8.23 Pro avg,
ZERO weak fillers, 100% support-free FDM) into ONE tight 4-plate Bambu `.3mf` kit that
works in THREE modes using the EXACT SAME `Ø 32.0 mm` twist-lock bay:

  - Mode A (Zero-Solder MakerWorld Mass Appeal):
      `OBJ00_BambuKC_MagneticAdapter_Marked.stl`
      Accepts official Bambu Lab Maker's Supply Magnetic Control LEDs with ZERO soldering:
        * Ring / Y-Shape Magnetic LEDs: KC002, KC003, KC004, KC011, KC012, KC013, KC014 (`Ø 18.0 × 6.6 mm`, CR1632)
        * Single Coin Magnetic LEDs:    KC001, KC005, KC006, KC015, KC016 (`Ø 7.5 × 6.0 mm`, LR621)
      Wave a magnetized wargaming miniature over the objective to toggle / pulse it!

  - Mode B (Pro Wireless Table-Wide Sync — Phone / ESP-NOW `< 5 ms`):
      `ES00_Pod_Body_32mm.stl` + `ES00_BaseCap_Marked_20mmShield.stl`
      Seeed Studio XIAO ESP32-C3 + 401520 1S LiPo + WS2812B mini-PCB + SS12D00G3 switch.
      Change all 6 objectives (and big EC01-EC03 ruins) at once from one phone tap!

  - Mode C (Zero-Electronics Pure Tabletop Objectives):
      `OBJ00_SolidCap_MagnetReady_Marked.stl`
      Flush twist-lock base cap with press-fit `Ø 6×2 mm` transport-tray magnet pocket!

All three bottom cartridges carry the official `20.0 mm` `COSPLAY / DAD 3D` Armorer's Shield.
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[2]
for p in (str(REPO_ROOT), str(LAB_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from cosplaydad.cad import pack_3mf
from cosplaydad.cad.geom_utils import batch_diff, batch_union
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face
from cosplaydad.cad.parts.terrain_forge import box_xyz, clamp_z0_flat
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_watertight_stl
from cosplaydad.config import find_blender_exe, find_drive_root

import emberspark_pod as ep

FLEET_ROOT = find_drive_root() / "Grim Dark" / "15_Cycle5D_EmberSpark32_MicroLights"
PACK_ROOT = FLEET_ROOT / "EmberSpark6_Tactical_Objective_Pack"

# Cherry-picked Top 6 Dual-Tier SHIP Winners (Avg: 8.25 Flash / 8.23 Pro — ZERO fillers!)
CHERRY_6 = [
    {
        "slot": "OBJ1",
        "id": "ES19",
        "squad_dir": "SquadD_Objectives_ES16_ES20",
        "housing_stl": "ES19_Tactical_Objective_Capture_Pad_Housing_Black.stl",
        "diffuser_stl": "ES19_Tactical_Objective_Capture_Pad_Diffuser_1p64mm.stl",
        "name": "Tactical Objective Capture Pad",
        "color": "cyan",
        "diff_world_pos": (0.0, 0.0, 11.4),
        "blind_score": "8.1 Flash / 8.2 Pro",
        "role": "Flat 45mm capture pad — miniatures stand right on top!",
    },
    {
        "slot": "OBJ2",
        "id": "ES06",
        "squad_dir": "SquadB_Industrial_ES06_ES10",
        "housing_stl": "ES06_Armored_Hazard_Strobe_Beacon_Housing_Black.stl",
        "diffuser_stl": "ES06_Armored_Hazard_Strobe_Beacon_Diffuser_1p64mm.stl",
        "name": "Armored Hazard Strobe Beacon",
        "color": "orange",
        "diff_world_pos": (0.0, 0.0, 13.6),
        "blind_score": "8.5 Flash / 8.3 Pro",
        "role": "Industrial drop-zone / perimeter hazard beacon (#1 overall!)",
    },
    {
        "slot": "OBJ3",
        "id": "ES08",
        "squad_dir": "SquadB_Industrial_ES06_ES10",
        "housing_stl": "ES08_Field_Tactical_Radar_Console_Housing_Black.stl",
        "diffuser_stl": "ES08_Field_Tactical_Radar_Console_Diffuser_1p64mm.stl",
        "name": "Field Tactical Radar Console",
        "color": "cyan",
        "diff_world_pos": (0.0, -8.8, 37.1),
        "diff_world_rot": (30.0, 0.0, 0.0),
        "blind_score": "8.2 Flash / 7.9 Pro",
        "role": "Battlefield comms & intel terminal objective",
    },
    {
        "slot": "OBJ4",
        "id": "ES18",
        "squad_dir": "SquadD_Objectives_ES16_ES20",
        "housing_stl": "ES18_Cryo_Containment_Specimen_Cell_Housing_Black.stl",
        "diffuser_stl": "ES18_Cryo_Containment_Specimen_Cell_Diffuser_1p64mm.stl",
        "name": "Cryo-Containment Specimen Cell",
        "color": "violet",
        "diff_world_pos": (0.0, 0.0, 14.6),
        "blind_score": "8.4 Flash / 8.3 Pro",
        "role": "Secure-the-relic stasis containment vat",
    },
    {
        "slot": "OBJ5",
        "id": "ES14",
        "squad_dir": "SquadC_ToxicMagma_ES11_ES15",
        "housing_stl": "ES14_Arcane_Plasma_Crystal_Cluster_Housing_Black.stl",
        "diffuser_stl": "ES14_Arcane_Plasma_Crystal_Cluster_Diffuser_1p64mm.stl",
        "name": "Arcane Plasma Crystal Cluster",
        "color": "cyan",
        "diff_world_pos": (0.0, 0.0, 11.8),
        "blind_score": "8.0 Flash / 8.5 Pro",
        "role": "Warp / arcane power crystal node (#1 Pro score!)",
    },
    {
        "slot": "OBJ6",
        "id": "ES01",
        "squad_dir": "SquadA_Gothic_ES01_ES05",
        "housing_stl": "ES01_Wrought_Iron_Standing_Brazier_Housing_Black.stl",
        "diffuser_stl": "ES01_Wrought_Iron_Standing_Brazier_Diffuser_1p64mm.stl",
        "name": "Wrought-Iron Standing Brazier",
        "color": "flame",
        "diff_world_pos": (0.0, 0.0, 14.6),
        "blind_score": "8.3 Flash / 8.2 Pro",
        "role": "Gothic sanctuary flame / consecrated brazier objective",
    },
]


def _bayonet_lugs(r_out: float) -> List[mf.Manifold]:
    lugs: List[mf.Manifold] = []
    for i in range(ep.BAYONET_COUNT):
        base_a = i * (360.0 / ep.BAYONET_COUNT) + 30.0
        a0 = base_a - ep.BAYONET_TAB_ARC_DEG * 0.5
        a1 = base_a + ep.BAYONET_TAB_ARC_DEG * 0.5
        lug = ep._ring_sector_prism(r_out - 0.6, r_out + ep.BAYONET_TAB_RADIAL, a0, a1, ep.BAYONET_Z0, ep.BAYONET_Z1, n_arc=6)
        lead = ep._ring_sector_prism(r_out - 0.6, r_out + ep.BAYONET_TAB_RADIAL * 0.65, a0, a1, ep.BAYONET_Z0 - 0.9, ep.BAYONET_Z0, n_arc=6)
        lugs.extend([lug, lead])
    return lugs


def build_bambu_kc_magnetic_adapter() -> mf.Manifold:
    """
    Mode A (ZERO-SOLDER!) Twist-Lock Cartridge for official Bambu Lab Maker's Supply Magnetic LEDs:
      - Outer envelope: `Ø 31.6 × 11.2 mm` w/ 3 bayonet lugs (twists into all 6 objectives!)
      - Upper pocket: `Ø 18.45 × 6.8 mm` (`Z = 4.4..11.2 mm`) for KC002/003/004/011/012/013/014 (`Ø 18.0 × 6.6 mm`)
      - Nested center micro-pocket: `Ø 7.90 × 6.2 mm` (`Z = 5.0..11.2 mm`) for KC001/005/006/015/016 (`Ø 7.5 × 6.0 mm`)
      - Twin side pry notches (`4.4 mm` wide) for effortless CR1632 battery swaps
      - Underside (`-Z`): Official `20.0 mm` `COSPLAY / DAD 3D` Armorer's Shield deboss + thumb twist grips!
    """
    r_out = ep.POD_OD * 0.5
    h_tot = 11.20
    body = ep._cyl_z(r_out, 0.0, h_tot, segs=64)
    chamf_top = batch_diff(
        ep._cyl_z(r_out + 0.5, h_tot - 0.7, h_tot + 0.2, segs=64),
        [ep._cone_z(r_out, r_out - 0.7, h_tot - 0.7, h_tot + 0.2, segs=64)],
    )
    solid = batch_union([batch_diff(body, [chamf_top]), *_bayonet_lugs(r_out)])

    # Dual-size zero-solder LED cradle (top-open, 0 overhangs!)
    pocket_18mm = ep._cyl_z(9.225, 4.40, h_tot + 0.5, segs=48)       # Ø 18.45 mm (+0.225/side slip for Ø 18.0 × 6.6 mm Ring/Y LED)
    pocket_7p5mm = ep._cyl_z(3.95, 2.20, 4.60, segs=32)             # Ø 7.90 mm (+0.20/side slip for Ø 7.5 × 6.0 mm Coin LED)
    # Recessed pry-slot channels so a fingernail or tweezers easily lifts the LED puck out!
    pry_slots = [
        box_xyz(-2.2, 2.2, 8.2, 12.6, 5.2, h_tot + 0.5),
        box_xyz(-2.2, 2.2, -12.6, -8.2, 5.2, h_tot + 0.5),
    ]
    # Light-weight radial relief pockets on the top annulus (saves PLA & looks engineered!)
    weight_pockets = [
        ep._ring_sector_prism(10.8, 14.0, k * 90.0 + 18.0, k * 90.0 + 72.0, 3.6, h_tot + 0.5, n_arc=10)
        for k in range(4)
    ]
    # Subtle perimeter coin/thumb grip indents on underside outer edge (keeps center Ø 24mm dead-flat for 20mm Shield!)
    grip_cuts = [
        ep._ring_sector_prism(12.2, 14.8, a - 14.0, a + 14.0, -0.2, 1.0, n_arc=8)
        for a in (0.0, 180.0)
    ]
    shell = clamp_z0_flat(batch_diff(solid, [pocket_18mm, pocket_7p5mm, *pry_slots, *weight_pockets, *grip_cuts]))
    return clamp_z0_flat(
        apply_foundry_mark_to_flat_face(
            shell, center_xyz=(0.0, 0.0, 0.0), face_normal="-z", shield_width_mm=20.0, max_depth_mm=0.68, grid_step_mm=0.16,
        )
    )


def build_solid_magnet_cap() -> mf.Manifold:
    """
    Mode C (ZERO-ELECTRONICS!) Flush Twist-Lock Base Plug:
      - Closes the `Ø 32.0 mm` bay completely for pure non-LED tabletop play (`H = 6.2 mm` stub)
      - Includes an internal `Ø 6.35 × 2.35 mm` press-fit pocket on top for a `6×2 mm` magnet
        (magnetizes objective onto metal transport trays!)
      - Official `20.0 mm` `COSPLAY / DAD 3D` Armorer's Shield debossed on flat `-Z` face!
    """
    r_out = ep.POD_OD * 0.5
    h_tot = 6.20
    body = ep._cyl_z(r_out, 0.0, h_tot, segs=64)
    solid = batch_union([body, *_bayonet_lugs(r_out)])
    # Center `6×2 mm` neodymium magnet pocket (`Ø 6.35 × 2.35 mm`) + lightweighting pocket ring
    mag_pocket = ep._cyl_z(3.175, h_tot - 2.35, h_tot + 0.4, segs=32)
    weight_pockets = [
        ep._ring_sector_prism(6.2, 13.4, k * 90.0 + 12.0, k * 90.0 + 78.0, 2.2, h_tot + 0.4, n_arc=12)
        for k in range(4)
    ]
    shell = clamp_z0_flat(batch_diff(solid, [mag_pocket, *weight_pockets]))
    return clamp_z0_flat(
        apply_foundry_mark_to_flat_face(
            shell, center_xyz=(0.0, 0.0, 0.0), face_normal="-z", shield_width_mm=20.0, max_depth_mm=0.68, grid_step_mm=0.16,
        )
    )


def verify_kc_adapter_clearance(adapter: mf.Manifold) -> Dict:
    """Verify `0.0000 mm^3` 3D interference with real Bambu KC002-KC014 (`Ø18×6.6`) & KC001 (`Ø7.5×6.0`)."""
    kc18_env = ep._cyl_z(9.0, 4.45, 4.45 + 6.60, segs=48)
    kc75_env = ep._cyl_z(3.75, 2.25, 2.25 + 6.00, segs=32)
    c18 = round(abs(float((adapter ^ kc18_env).volume())), 4)
    c75 = round(abs(float((adapter ^ kc75_env).volume())), 4)
    return {
        "bambu_kc_18mm_ring_clash_mm3": c18,
        "bambu_kc_7p5mm_coin_clash_mm3": c75,
        "zero_clash": (c18 == 0.0 and c75 == 0.0),
    }


def _audit_stl(path: Path, is_diffuser: bool = False) -> Dict:
    qa = audit_prop_stl(path, height_range_mm=(0.4, 250.0), max_width_mm=200.0, min_depth_mm=0.4, check_surface_spikes=False)
    dfam = audit_dfam_part(path)
    tm = trimesh.load(str(path), force="mesh")
    vol_cm3 = round(abs(float(tm.volume)) / 1000.0, 2) if tm.is_watertight else 0.0
    return {
        "file": path.name,
        "tris": int(len(tm.faces)),
        "open_edges": int(qa.get("open_edges", -1)),
        "nonmanifold_edges": int(qa.get("nonmanifold_edges", -1)),
        "islands": int(qa.get("islands", -1)),
        "bbox_mm": [round(float(v), 2) for v in tm.extents],
        "est_pla_g": round(vol_cm3 * (1.05 if is_diffuser else 0.45), 1),
        "overhang_gt55_pct": round(float(dfam.get("overhang_gt55_pct", dfam.get("overhang_gt52_pct", 0.0))), 2),
        "qa_pass": bool(qa.get("open_edges", 1) == 0 and qa.get("nonmanifold_edges", 1) == 0 and qa.get("islands", 0) == 1),
    }


def _render_hero_strip(items: List[Dict], out_clay: Path, out_glow: Path) -> None:
    """Render both Honest Matte Clay AND Glowing Cycles 6-piece lineup side-by-side."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="es6_ren_"))
    try:
        # 2x3 or 1x6? 1x6 crisp panoramic showcase row (64mm pitch -> 320mm span) shows EVERY piece unobstructed!
        xs = [-155.0, -93.0, -31.0, 31.0, 93.0, 155.0]
        color_rgb = {
            "flame": (1.0, 0.34, 0.06),
            "amber": (1.0, 0.48, 0.09),
            "orange": (1.0, 0.28, 0.05),
            "cyan": (0.14, 0.76, 1.0),
            "violet": (0.48, 0.28, 1.0),
        }

        for mode, out_img in (("clay", out_clay), ("glow", out_glow)):
            scene_items = []
            for idx, it in enumerate(items):
                ox = xs[idx]
                dx, dy, dz = it["diff_world_pos"]
                rx, ry, rz = it.get("diff_world_rot", (0.0, 0.0, 0.0))
                scene_items.append({
                    "h_path": str(it["h_local"]),
                    "d_path": str(it["d_local"]),
                    "ox": ox,
                    "d_pos": [ox + dx, dy, dz],
                    "d_rot": [rx, ry, rz],
                    "rgb": color_rgb[it["color"]],
                })
            cfg_path = tmp_dir / f"cfg_{mode}.json"
            cfg_path.write_text(json.dumps({
                "mode": mode, "out": str(out_img), "items": scene_items,
            }), encoding="utf-8")

            py_script = tmp_dir / f"ren_{mode}.py"
            py_script.write_text(r'''
import bpy, json, math, sys
from mathutils import Vector

cfg = json.loads(open(sys.argv[-1], "r", encoding="utf-8").read())
mode = cfg["mode"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.refresh_devices()
for dt in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = dt
        for d in prefs.devices:
            d.use = (d.type != "CPU")
        scene.cycles.device = "GPU"
        break
    except Exception:
        pass
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 640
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
if mode == "clay":
    bg.inputs[0].default_value = (0.48, 0.50, 0.53, 1.0)
    bg.inputs[1].default_value = 1.05
else:
    bg.inputs[0].default_value = (0.012, 0.014, 0.018, 1.0)
    bg.inputs[1].default_value = 0.25

bpy.ops.mesh.primitive_plane_add(size=1200.0, location=(0.0, 0.0, 0.0))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("Floor")
fmat.use_nodes = True
fb = fmat.node_tree.nodes.get("Principled BSDF")
fb.inputs["Base Color"].default_value = (0.42, 0.44, 0.47, 1.0) if mode == "clay" else (0.016, 0.018, 0.022, 1.0)
fb.inputs["Roughness"].default_value = 0.85 if mode == "clay" else 0.72
floor.data.materials.append(fmat)

def make_mat(name, base_rgba, rough=0.68, emit_rgb=None, emit_s=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = rough
    if emit_rgb and emit_s > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 2.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.15
        ramp.color_ramp.elements[0].color = (0.48, 0.48, 0.48, 1.0)
        ramp.color_ramp.elements[1].position = 0.90
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.30
        mix_f = nt.nodes.new("ShaderNodeMix")
        mix_f.data_type = "RGBA"
        mix_f.blend_type = "MULTIPLY"
        mix_f.inputs["Factor"].default_value = 0.26
        mix_f.inputs[6].default_value = (emit_rgb[0], emit_rgb[1], emit_rgb[2], 1.0)
        mix_f.inputs[7].default_value = (0.36, 0.36, 0.36, 1.0)
        mul_ao = nt.nodes.new("ShaderNodeMix")
        mul_ao.data_type = "RGBA"
        mul_ao.blend_type = "MULTIPLY"
        mul_ao.inputs["Factor"].default_value = 1.0
        nt.links.new(lw.outputs["Facing"], mix_f.inputs["Factor"])
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(mix_f.outputs[2], mul_ao.inputs[6])
        nt.links.new(ramp.outputs["Color"], mul_ao.inputs[7])
        nt.links.new(mul_ao.outputs[2], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_s
    return m

clay_mat = make_mat("Clay", (0.56, 0.57, 0.59, 1.0), rough=0.72)
black_mat = make_mat("MatteBlack", (0.042, 0.045, 0.052, 1.0), rough=0.58)

for i, it in enumerate(cfg["items"]):
    bpy.ops.wm.stl_import(filepath=it["h_path"])
    ho = bpy.context.active_object
    ho.location = (it["ox"], 0.0, 0.0)
    ho.data.materials.append(clay_mat if mode == "clay" else black_mat)

    bpy.ops.wm.stl_import(filepath=it["d_path"])
    do = bpy.context.active_object
    do.location = tuple(it["d_pos"])
    rx, ry, rz = it["d_rot"]
    do.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    if mode == "clay":
        do.data.materials.append(clay_mat)
    else:
        r, g, b = it["rgb"]
        do.data.materials.append(make_mat(f"Glow_{i}", (r * 0.5, g * 0.5, b * 0.5, 1.0), rough=0.35, emit_rgb=(r, g, b), emit_s=2.45))

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 46.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = (0.0, -560.0, 178.0)
direction = Vector((0.0, 0.0, 26.0)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def add_area(name, loc, target, energy, sz, color=(1.0, 0.98, 0.95)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = sz
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

if mode == "clay":
    add_area("Key", (-210, -280, 290), (0, 0, 24), 48000, 190)
    add_area("Fill", (240, -210, 200), (0, 0, 24), 22000, 230, (0.90, 0.94, 1.0))
    add_area("Rim", (0, 280, 230), (0, 0, 24), 26000, 210)
else:
    add_area("CoolRim", (-180, 260, 250), (0, 0, 26), 28000, 210, (0.76, 0.84, 1.0))
    add_area("FrontKey", (140, -320, 220), (0, 0, 24), 16500, 220, (0.86, 0.90, 0.96))

scene.render.filepath = cfg["out"]
bpy.ops.render.render(write_still=True)
''', encoding="utf-8")

            with acquire_blender_gpu_lock():
                subprocess.run([str(find_blender_exe()), "--background", "--python", str(py_script), "--", str(cfg_path)], check=True)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def compose_showcase_board(clay_png: Path, glow_png: Path, out_jpg: Path) -> None:
    im_c = Image.open(clay_png).convert("RGB")
    im_g = Image.open(glow_png).convert("RGB")
    w, h = im_c.size
    hdr_h = 74
    bar_h = 38
    ftr_h = 56
    canvas = Image.new("RGB", (w, hdr_h + bar_h + h + bar_h + h + ftr_h), (16, 19, 24))
    draw = ImageDraw.Draw(canvas)
    try:
        f_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 28)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
        f_lbl = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 17)
    except Exception:
        f_title = f_sub = f_lbl = ImageFont.load_default()

    draw.text((24, 10), "EMBERSPARK 6 — CHERRY-PICKED GRIMDARK TACTICAL OBJECTIVE PACK (8.25 Flash / 8.23 Pro)", fill=(242, 245, 250), font=f_title)
    draw.text((24, 45), "TRIPLE-MODE Ø32mm BAY:  [A] Zero-Solder Bambu KC002–KC016 Magnetic LEDs   |   [B] Wireless ESP32-C3 Sync Pod (ES00)   |   [C] Solid Magnet-Ready Base Plug", fill=(160, 198, 232), font=f_sub)

    y = hdr_h
    draw.rectangle((0, y, w, y + bar_h), fill=(26, 31, 39))
    draw.text((24, y + 8), "HONEST MATTE CLAY CAD — 6 SUPPORT-FREE OBJECTIVES (~92 g PLA TOTAL · 2 PLATES)", fill=(224, 230, 240), font=f_lbl)
    y += bar_h
    canvas.paste(im_c, (0, y))
    y += h

    draw.rectangle((0, y, w, y + bar_h), fill=(26, 31, 39))
    draw.text((24, y + 8), "ILLUMINATED EMBERSPARK RENDER — ZERO-SOLDER BAMBU MAGNETIC LED OR WIRELESS ESP-NOW SYNC", fill=(255, 188, 98), font=f_lbl)
    y += bar_h
    canvas.paste(im_g, (0, y))
    y += h

    # Crisp bottom callout strip aligning under each of the 6 pieces!
    draw.rectangle((0, y, w, y + ftr_h), fill=(20, 24, 31))
    col_w = w // 6
    labels = [
        ("OBJ 1 · Capture Pad", "ES19 · 8.1 / 8.2 · 11.5g"),
        ("OBJ 2 · Hazard Beacon", "ES06 · 8.5 / 8.3 · 11.6g"),
        ("OBJ 3 · Radar Console", "ES08 · 8.2 / 7.9 · 17.7g"),
        ("OBJ 4 · Cryo Specimen", "ES18 · 8.4 / 8.3 · 18.9g"),
        ("OBJ 5 · Plasma Crystals", "ES14 · 8.0 / 8.5 · 10.0g"),
        ("OBJ 6 · Iron Brazier", "ES01 · 8.3 / 8.2 · 22.3g"),
    ]
    for i, (t1, t2) in enumerate(labels):
        cx = int((i + 0.5) * col_w)
        draw.text((cx - 92, y + 8), t1, fill=(238, 242, 248), font=f_lbl)
        draw.text((cx - 92, y + 30), t2, fill=(148, 174, 200), font=f_sub)

    canvas.save(out_jpg, quality=93)


def main() -> None:
    PACK_ROOT.mkdir(parents=True, exist_ok=True)
    stl_dir = PACK_ROOT / "STLs"
    stl_dir.mkdir(parents=True, exist_ok=True)

    # 1. Build & audit Mode A (Bambu KC Magnetic Adapter) and Mode C (Solid Magnet-Ready Base Plug)
    kc_adapter = build_bambu_kc_magnetic_adapter()
    kc_fit = verify_kc_adapter_clearance(kc_adapter)
    if not kc_fit["zero_clash"]:
        raise RuntimeError(f"Bambu KC adapter clash: {kc_fit}")
    f_kc = stl_dir / "OBJ00_BambuKC_MagneticAdapter_Marked_20mmShield.stl"
    export_watertight_stl(kc_adapter, f_kc, keep_largest_island=True)
    kc_stat = _audit_stl(f_kc)

    solid_cap = build_solid_magnet_cap()
    f_solid = stl_dir / "OBJ00_SolidCap_MagnetReady_Marked_20mmShield.stl"
    export_watertight_stl(solid_cap, f_solid, keep_largest_island=True)
    solid_stat = _audit_stl(f_solid)

    # Copy Mode B (verified ES00 ESP32 Pod Body + Marked Cap) straight into STLs/
    es00_src = FLEET_ROOT / "ES00_EmberSpark32_Pod_Kit"
    f_es00_body = stl_dir / "ES00_Pod_Body_32mm.stl"
    f_es00_cap = stl_dir / "ES00_BaseCap_Marked_20mmShield.stl"
    shutil.copy2(es00_src / "ES00_Pod_Body_32mm.stl", f_es00_body)
    shutil.copy2(es00_src / "ES00_BaseCap_Marked_20mmShield.stl", f_es00_cap)
    es00_body_stat = _audit_stl(f_es00_body)
    es00_cap_stat = _audit_stl(f_es00_cap)

    # 2. Copy & audit all 6 Cherry-Picked Champion Housings + Diffusers!
    items_out: List[Dict] = []
    for it in CHERRY_6:
        src_dir = FLEET_ROOT / it["squad_dir"]
        h_dst = stl_dir / f"{it['slot']}_{it['housing_stl']}"
        d_dst = stl_dir / f"{it['slot']}_{it['diffuser_stl']}"
        shutil.copy2(src_dir / it["housing_stl"], h_dst)
        shutil.copy2(src_dir / it["diffuser_stl"], d_dst)
        h_stat = _audit_stl(h_dst, is_diffuser=False)
        d_stat = _audit_stl(d_dst, is_diffuser=True)
        if not (h_stat["qa_pass"] and d_stat["qa_pass"]):
            raise RuntimeError(f"QA fail on {it['slot']}: {h_stat}, {d_stat}")
        items_out.append({**it, "h_local": h_dst, "d_local": d_dst, "housing": h_stat, "diffuser": d_stat})

    # 3. Pack ONE Ultra-Clean 4-Plate Bambu Studio `.3mf` (`EmberSpark6_Tactical_Objective_Pack.3mf`)
    #    Generous 3x2 grid (76mm X pitch x 92mm Y pitch) fits all 6 pieces including Ø70mm OBJ1 with ZERO collisions!
    grid6 = [(52.0, 82.0), (128.0, 82.0), (204.0, 82.0), (52.0, 174.0), (128.0, 174.0), (204.0, 174.0)]
    p1_housings = [
        (it["h_local"], f"{it['slot']}_{it['id']}_Housing_Black", gx, gy, {}, 1, "terrain_scatter_fine")
        for it, (gx, gy) in zip(items_out, grid6)
    ]
    p2_diffusers = [
        (it["d_local"], f"{it['slot']}_{it['id']}_Diffuser_1p64mm", gx, gy, {}, 2, "petg_diffuser_nobrim")
        for it, (gx, gy) in zip(items_out, grid6)
    ]

    # Plate 3: 6x Zero-Solder Bambu KC Magnetic Adapters (top 2 rows) + 6x Solid Magnet-Ready Base Caps (bottom 2 rows)
    p3_coords_kc = [(64.0, 56.0), (128.0, 56.0), (192.0, 56.0), (64.0, 108.0), (128.0, 108.0), (192.0, 108.0)]
    p3_coords_solid = [(64.0, 160.0), (128.0, 160.0), (192.0, 160.0), (64.0, 212.0), (128.0, 212.0), (192.0, 212.0)]
    p3_zero_solder = [
        (f_kc, f"OBJ00_BambuKC_Adapter_{i + 1:02d}", px, py, {}, 1, "terrain_scatter_fine")
        for i, (px, py) in enumerate(p3_coords_kc)
    ] + [
        (f_solid, f"OBJ00_SolidCap_Magnet_{i + 1:02d}", px, py, {}, 1, "terrain_scatter_fine")
        for i, (px, py) in enumerate(p3_coords_solid)
    ]

    # Plate 4: 6x Pro Wireless ES00 ESP32-C3 Pod Bodies + 6x Marked Base Caps
    p4_esp32 = [
        (f_es00_body, f"ES00_ESP32_Pod_{i + 1:02d}", px, py, {}, 1, "terrain_scatter_fine")
        for i, (px, py) in enumerate(p3_coords_kc)
    ] + [
        (f_es00_cap, f"ES00_Marked_Cap_{i + 1:02d}", px, py, {}, 1, "terrain_scatter_fine")
        for i, (px, py) in enumerate(p3_coords_solid)
    ]

    out_3mf = PACK_ROOT / "EmberSpark6_Tactical_Objective_Pack.3mf"
    pack_3mf.pack_plates(
        plates=[
            ("Plate 1 - All 6 Objective Housings (Matte Black, 0 Supports)", "#1E2228", 1, p1_housings),
            ("Plate 2 - All 6 Optical Diffusers (Translucent 4w 0%)", "#FF9A2E", 2, p2_diffusers),
            ("Plate 3 - Zero-Solder Kit (6x Bambu KC Adapters + 6x Solid Caps)", "#1E2228", 1, p3_zero_solder),
            ("Plate 4 - Pro Wireless Kit (6x ES00 ESP32-C3 Pods + 6x Caps)", "#1E2228", 1, p4_esp32),
        ],
        filaments=["#1E2228", "#FF9A2E"],
        out_path=out_3mf,
        title="EmberSpark 6 — Grimdark Tactical Objective Pack (Triple-Mode)",
        run_audit=True,
        quality="standard_020",
    )

    # 4. Render 6-Piece Studio Showcase Board!
    tmp_clay = PACK_ROOT / "_tmp_es6_clay.png"
    tmp_glow = PACK_ROOT / "_tmp_es6_glow.png"
    hero_jpg = PACK_ROOT / "EmberSpark6_HERO_SHOWCASE.jpg"
    _render_hero_strip(items_out, tmp_clay, tmp_glow)
    compose_showcase_board(tmp_clay, tmp_glow, hero_jpg)
    for f in (tmp_clay, tmp_glow):
        if f.exists():
            f.unlink()

    # 5. Write exact telemetry JSON
    total_obj_pla = round(sum(it["housing"]["est_pla_g"] + it["diffuser"]["est_pla_g"] for it in items_out), 1)
    telemetry = {
        "pack": "EmberSpark 6 Tactical Objective Pack",
        "threemf": str(out_3mf),
        "hero_image": str(hero_jpg),
        "bambu_kc_fit_audit": kc_fit,
        "cartridges": {
            "mode_a_bambu_kc_adapter": kc_stat,
            "mode_b_es00_pod_body": es00_body_stat,
            "mode_b_es00_base_cap": es00_cap_stat,
            "mode_c_solid_magnet_cap": solid_stat,
        },
        "objectives": [
            {k: v for k, v in it.items() if k not in ("h_local", "d_local")}
            for it in items_out
        ],
        "objectives_total_pla_g": total_obj_pla,
        "plate3_zero_solder_pla_g": round(6.0 * (kc_stat["est_pla_g"] + solid_stat["est_pla_g"]), 1),
        "plate4_esp32_pla_g": round(6.0 * (es00_body_stat["est_pla_g"] + es00_cap_stat["est_pla_g"]), 1),
    }
    (PACK_ROOT / "emberspark6_telemetry.json").write_text(json.dumps(telemetry, indent=2), encoding="utf-8")
    print(json.dumps(telemetry, indent=2))


if __name__ == "__main__":
    main()
