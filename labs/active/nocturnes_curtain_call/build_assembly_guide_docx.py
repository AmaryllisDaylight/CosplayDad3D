#!/usr/bin/env python3
"""
Illustrated Assembly & Build Guide `.docx` Generator — Nocturne's Curtain Call
(EmberCore Illuminated 360-Degree Rotating Edition)
==============================================================================
1. Renders 6 high-resolution Blender 5.2 Cycles OPTIX step-by-step exploded &
   cutaway assembly diagrams directly from the real `01_World_Assembly_STLs/`
   with exact `world_to_camera_view` 3D-to-2D projected callout anchors!
2. Builds `Nocturnes_Curtain_Call_EmberCore_Build_Guide.docx` (and updates
   `Nocturnes_Curtain_Call_Build_Guide.docx`) with:
   - Hero glowing EmberCore render cover & specs
   - Complete Filament BOM, 8-Plate Bambu P2S Print Plan (`petg_diffuser` 4w/0%),
     4-Mode Bearing Table & Dual Lighting Carrier Specs (Sparkle Motion Mini + RGB Puck)
   - Full Exploded Parts Map (Figure 1)
   - 5 Illustrated Step-by-Step Assembly Walkthroughs (Figures 2-6)
   - In-Place Rear Twist-Off Hatch Access, Passive Moonlight Spill & Finishing Tips
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

DRIVE = find_drive_root()
KIT_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Nocturnes_Curtain_Call" / "04_PrintReady_Kit"
WDIR = KIT_DIR / "01_World_Assembly_STLs"
DIAG_DIR = KIT_DIR / "03_Build_Guide_Diagrams"
OUT_DOCX = KIT_DIR / "Nocturnes_Curtain_Call_Build_Guide.docx"


# ==============================================================================
# 1. BLENDER 5.2 CYCLES EXPLODED & CUTAWAY STEP DIAGRAM ENGINE
# ==============================================================================
BLENDER_DIAG_SCRIPT = r'''
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

cfg = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
wdir = Path(cfg["wdir"])
out_dir = Path(cfg["out_dir"])
samples = int(cfg.get("samples", 48))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type in ("OPTIX", "CUDA"))
scene.cycles.device = "GPU"
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.render.image_settings.file_format = "PNG"

# Bright technical-manual studio environment
world = bpy.data.worlds.new("ManualWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.86, 0.89, 0.94, 1.0)
bg.inputs["Strength"].default_value = 0.78
wo = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs["Background"], wo.inputs["Surface"])

def srgb_to_lin(h):
    h = h.lstrip("#")
    vals = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals) + (1.0,)

def make_mat(name, hex_col, metallic=0.10, roughness=0.32, coat=0.25, transmission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = srgb_to_lin(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if transmission > 0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.16
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

MATS = {
    "orb":      make_mat("Orb_Diffuser",   "#4B9CE8", metallic=0.06, roughness=0.26, coat=0.45, transmission=0.35),
    "hatch":    make_mat("Orb_Hatch",      "#2D72C8", metallic=0.08, roughness=0.28, coat=0.40, transmission=0.22),
    "ring":     make_mat("Bayonet_Ring",   "#F0B243", metallic=0.18, roughness=0.30, coat=0.20),
    "hub":      make_mat("SouthPole_Hub",  "#3FA6A8", metallic=0.15, roughness=0.30, coat=0.25),
    "spool":    make_mat("EmberCore_Spool","#2EC4E6", metallic=0.12, roughness=0.28, coat=0.25),
    "puck":     make_mat("Puck_Tray",      "#9A6AD8", metallic=0.15, roughness=0.30, coat=0.20),
    "core":     make_mat("Core_GoldBlue",  "#C89C74", metallic=0.62, roughness=0.28, coat=0.25),
    "core_b":   make_mat("Core_Back",      "#4A7AC2", metallic=0.28, roughness=0.32, coat=0.20),
    "wing":     make_mat("Pearl_White",    "#F4F7FC", metallic=0.06, roughness=0.30, coat=0.25),
    "blossom":  make_mat("Ice_Blossom",    "#9ED8FF", metallic=0.05, roughness=0.24, coat=0.35, transmission=0.22),
    "tiara":    make_mat("Silver_Tiara",   "#D4DCEB", metallic=0.78, roughness=0.22, coat=0.25),
    "stars":    make_mat("Rose_Gold",      "#D9A87E", metallic=0.80, roughness=0.22, coat=0.25),
    "spindle":  make_mat("Spindle_Teal",   "#1E7898", metallic=0.35, roughness=0.28, coat=0.20),
    "bearing":  make_mat("Chrome_608",     "#B8C2CE", metallic=0.95, roughness=0.14, coat=0.10),
    "cclip":    make_mat("CClip_Amber",    "#E8872B", metallic=0.20, roughness=0.32, coat=0.15),
    "spacer":   make_mat("Spacer_Purple",  "#7F64C4", metallic=0.20, roughness=0.32, coat=0.15),
    "pin":      make_mat("Pin_Coral",      "#E05252", metallic=0.12, roughness=0.34, coat=0.10),
    "stand":    make_mat("Stand_Slate",    "#2B3242", metallic=0.18, roughness=0.38, coat=0.15),
    "grip":     make_mat("Grip_Charcoal",  "#3B455C", metallic=0.18, roughness=0.36, coat=0.15),
}

def load_part(name, fname, mat_key, sharp=35.0):
    bpy.ops.wm.stl_import(filepath=str(wdir / fname), global_scale=0.001)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(MATS[mat_key])
    bpy.ops.object.shade_smooth()
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(sharp)
    return obj

def make_608_bearing(name, loc_m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.0110, depth=0.0070, location=loc_m)
    outer = bpy.context.active_object
    outer.name = name
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0040, depth=0.0080, location=loc_m)
    hole = bpy.context.active_object
    b = outer.modifiers.new("Hole", "BOOLEAN")
    b.operation = "DIFFERENCE"
    b.object = hole
    bpy.context.view_layer.objects.active = outer
    bpy.ops.object.modifier_apply(modifier="Hole")
    bpy.data.objects.remove(hole, do_unlink=True)
    outer.data.materials.append(MATS["bearing"])
    bpy.ops.object.shade_smooth()
    mod = outer.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(35.0)
    return outer

def make_hex_pin(name, loc_m, rot_deg, length_m=0.0108, r_m=0.00265, mat_key="pin"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r_m, depth=length_m, location=loc_m)
    p = bpy.context.active_object
    p.name = name
    p.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    p.data.materials.append(MATS[mat_key])
    return p

P = {
    "01A": load_part("01A", "01A_EmberCore_Orb_Main_World.stl", "orb"),
    "01B": load_part("01B", "01B_EmberCore_Orb_Hatch_World.stl", "hatch"),
    "01C": load_part("01C", "01C_Orb_Bayonet_Ring_World.stl", "ring"),
    "01E": load_part("01E", "01E_SouthPole_Bearing_Hub_World.stl", "hub"),
    "01F": load_part("01F", "01F_EmberCore_Helical_Spool_World.stl", "spool"),
    "01G": load_part("01G", "01G_RGB_Puck_Tray_World.stl", "puck"),
    "02A": load_part("02A", "02A_Core_Crescent_Filigree_Front_World.stl", "core"),
    "02B": load_part("02B", "02B_Core_Crescent_Filigree_Back_World.stl", "core_b"),
    "03A": load_part("03A", "03A_Left_Wing_And_Bow_Front_World.stl", "wing"),
    "03B": load_part("03B", "03B_Left_Wing_And_Bow_Back_World.stl", "wing"),
    "04A": load_part("04A", "04A_Right_Wing_And_Ribbon_Front_World.stl", "wing"),
    "04B": load_part("04B", "04B_Right_Wing_And_Ribbon_Back_World.stl", "wing"),
    "05A": load_part("05A", "05A_Moon_Blossoms_Front_World.stl", "blossom"),
    "05B": load_part("05B", "05B_Moon_Blossoms_Back_World.stl", "blossom"),
    "06":  load_part("06",  "06_Top_Tiara_Crown_World.stl", "tiara"),
    "06B": load_part("06B", "06B_Upper_Right_Twin_Stars_World.stl", "stars"),
    "08A": load_part("08A", "08A_Universal_Orb_Spindle_World.stl", "spindle"),
    "08B_sp": load_part("08B_sp", "08B_608_Spacer_7mm_World.stl", "spacer"),
    "08B_cc": load_part("08B_cc", "08B_Snap_C_Clip_World.stl", "cclip"),
    "08C": load_part("08C", "08C_ZeroHardware_Rotary_Bushing_World.stl", "spacer"),
    "08D": load_part("08D", "08D_Static_Lock_Bushing_World.stl", "cclip"),
    "09":  load_part("09",  "09_Celestial_Trophy_Display_Stand_World.stl", "stand"),
    "10":  load_part("10",  "10_Removable_Cosplay_Back_Grip_World.stl", "grip"),
}
ORB_CX, ORB_CZ = -0.00108, 0.1235
BRG1_Z = 0.0850 + 0.00355  # South-Pole bearing 1 center (88.55 mm)
BRG2_Z = BRG1_Z + 0.00710  # South-Pole bearing 2 center (95.65 mm)
P["608_1"] = make_608_bearing("608_1", (ORB_CX, 0.0, BRG1_Z))
P["608_2"] = make_608_bearing("608_2", (ORB_CX, 0.0, BRG2_Z))

EXTRA_PINS = []
def clear_pins():
    for o in EXTRA_PINS:
        bpy.data.objects.remove(o, do_unlink=True)
    EXTRA_PINS.clear()

def add_light(name, loc, tgt, energy, size, col=(1,1,1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return lo

add_light("Key",  (-0.45, -0.60, 0.55), (0, 0, 0.12), 85.0, 0.55, (1.0, 0.99, 0.96))
add_light("Fill", (+0.55, -0.45, 0.30), (0, 0, 0.12), 45.0, 0.65, (0.90, 0.95, 1.0))
add_light("Back", (+0.35, +0.60, 0.45), (0, 0, 0.12), 55.0, 0.55, (1.0, 1.0, 1.0))

cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

def reset_all(hide=True):
    clear_pins()
    for o in P.values():
        o.location = (0.0, 0.0, 0.0)
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.hide_render = hide
        for m in list(o.modifiers):
            if m.name == "Cutaway":
                o.modifiers.remove(m)

def show(keys):
    for k in keys:
        P[k].hide_render = False

def set_cam_persp(loc, tgt, lens=65.0, rx=1400, ry=900):
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    cam_d.type = "PERSP"
    cam_d.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

ANCHORS = {}
def proj(xyz):
    co = world_to_camera_view(scene, cam, Vector(xyz))
    return [int(round(co.x * scene.render.resolution_x)), int(round((1.0 - co.y) * scene.render.resolution_y))]

def render(fname, anchor_pts=None):
    bpy.context.view_layer.update()
    if anchor_pts:
        ANCHORS[fname] = {k: proj(v) for k, v in anchor_pts.items()}
    scene.render.filepath = str(out_dir / fname)
    bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------------------
# FIGURE 1: FULL EXPLODED MASTER VIEW (EmberCore Orb + Dual Blossoms + All Frame!)
# ------------------------------------------------------------------------------
reset_all(hide=True)
show(["01A", "01B", "01C", "01E", "01F", "02A", "02B", "03A", "03B", "04A", "04B", "05A", "05B", "06", "06B", "08A", "608_1", "09"])
P["02A"].location = (0.0, -0.095, 0.0)
P["02B"].location = (0.0, +0.095, 0.0)
P["05A"].location = (0.0, -0.155, -0.010)
P["05B"].location = (0.0, +0.155, -0.010)
P["03A"].location = (-0.068, -0.065, 0.0)
P["03B"].location = (-0.068, +0.065, 0.0)
P["04A"].location = (+0.068, -0.065, 0.0)
P["04B"].location = (+0.068, +0.065, 0.0)
P["06"].location  = (0.0, 0.0, +0.052)
P["06B"].location = (+0.105, 0.0, +0.044)
P["01A"].location = (0.0, -0.015, +0.010)
P["01E"].location = (0.0, -0.015, -0.025)
P["08A"].location = (0.0, -0.015, -0.045)
P["608_1"].location = (0.0, -0.015, -0.010)
P["01F"].location = (0.0, +0.025, +0.015)
P["01C"].location = (0.0, +0.042, +0.010)
P["01B"].location = (0.0, +0.072, +0.010)
P["09"].location  = (0.0, +0.125, -0.042)
set_cam_persp((-0.46, -0.74, 0.30), (0.0, 0.0, 0.118), lens=49.0, rx=1400, ry=1050)
render("fig01_full_exploded_raw.png", {
    "03":   (-0.135, -0.065, 0.195),
    "06":   (0.0, 0.0, 0.268),
    "06B":  (0.165, 0.0, 0.235),
    "04":   (0.145, +0.065, 0.125),
    "01A":  (ORB_CX - 0.015, -0.040, ORB_CZ + 0.030),
    "01F":  (ORB_CX, +0.025, ORB_CZ + 0.022),
    "01B":  (ORB_CX + 0.015, +0.098, ORB_CZ + 0.020),
    "01E":  (ORB_CX, -0.015, 0.068),
    "05A":  (-0.015, -0.172, 0.062),
    "02A":  (-0.048, -0.095, 0.072),
    "05B":  (+0.025, +0.172, 0.075),
    "09":   (0.0, +0.125, -0.060),
})

# ------------------------------------------------------------------------------
# FIGURE 2A: STEP 1A — EMBERCORE ORB, BAYONET HATCH & SWAPPABLE CARRIERS (EXPLODED!)
# ------------------------------------------------------------------------------
reset_all(hide=True)
show(["08A", "01E", "608_1", "08B_sp", "08B_cc", "01A", "01C", "01B", "01F", "01G"])
P["01A"].location    = (0.0, -0.018, 0.0)
P["01E"].location    = (0.0, -0.018, -0.028)
P["08A"].location    = (0.0, -0.018, -0.056)
P["608_1"].location  = (0.0, -0.018, -0.014)
P["08B_sp"].location = (0.0, -0.018, -0.002)
P["08B_cc"].location = (0.0, -0.018, +0.010)
P["01C"].location    = (0.0, +0.020, 0.0)
P["01F"].location    = (0.0, +0.064, +0.005)
P["01G"].location    = (+0.058, +0.064, -0.012)
P["01B"].location    = (0.0, +0.108, 0.0)
set_cam_persp((-0.28, +0.26, 0.195), (+0.006, +0.022, 0.102), lens=45.0, rx=760, ry=880)
render("fig02a_orb_exploded_raw.png", {
    "01A":  (ORB_CX, -0.035, ORB_CZ + 0.025),
    "01C":  (ORB_CX, +0.044, ORB_CZ + 0.028),
    "01F":  (ORB_CX, +0.064, 0.132),
    "01G":  (+0.058, +0.064, 0.100),
    "01B":  (ORB_CX, +0.140, ORB_CZ + 0.010),
    "01E":  (ORB_CX, -0.018, 0.062),
    "08A":  (ORB_CX, -0.018, 0.015),
})

# ------------------------------------------------------------------------------
# FIGURE 2B: STEP 1B — TRUE PHYSICAL CUTAWAY OF ASSEMBLED EMBERCORE ORB!
# ------------------------------------------------------------------------------
reset_all(hide=True)
show(["08A", "01E", "608_1", "608_2", "08B_cc", "01A", "01C", "01B", "01F"])
bpy.ops.mesh.primitive_cube_add(size=0.30, location=(ORB_CX - 0.15, 0.0, ORB_CZ))
cut_box = bpy.context.active_object
cut_box.hide_render = True
for k in ("01A", "01B", "01C", "01E", "608_1", "608_2"):
    mod = P[k].modifiers.new("Cutaway", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cut_box
set_cam_persp((-0.26, +0.05, 0.145), (ORB_CX, +0.005, 0.108), lens=62.0, rx=760, ry=880)
render("fig02b_orb_cutaway_raw.png", {
    "wall":   (ORB_CX, -0.030, ORB_CZ + 0.030),
    "spool":  (ORB_CX, 0.0, 0.128),
    "bayo":   (ORB_CX, +0.024, ORB_CZ + 0.032),
    "hub":    (ORB_CX, +0.012, 0.095),
    "brg":    (ORB_CX, 0.0, 0.088),
    "foot":   (ORB_CX, 0.0, 0.059),
})
bpy.data.objects.remove(cut_box, do_unlink=True)

# ------------------------------------------------------------------------------
# FIGURE 3: STEP 2 — WING CLAMSHELLS & CAPTIVE RIGHT TWIN STARS (03, 04, 06B)
# ------------------------------------------------------------------------------
reset_all(hide=True)
show(["03A", "03B", "04A", "04B", "06B"])
P["03A"].location = (-0.012, -0.036, 0.0)
P["03B"].location = (-0.012, +0.036, 0.0)
P["04A"].location = (+0.012, -0.036, 0.0)
P["04B"].location = (+0.012, +0.036, 0.0)
P["06B"].location = (+0.038, 0.0, +0.026)
for px, pz in [(-0.075, 0.165), (-0.088, 0.115), (+0.088, 0.145), (+0.095, 0.095)]:
    EXTRA_PINS.append(make_hex_pin(f"wpin_{px}", (px, 0.0, pz), (90, 0, 0), length_m=0.0108))
set_cam_persp((-0.18, -0.60, 0.26), (0.0, 0.0, 0.135), lens=52.0, rx=1400, ry=840)
render("fig03_wings_stars_raw.png", {
    "03":   (-0.082, -0.036, 0.195),
    "lpin": (-0.075, 0.0, 0.165),
    "rib":  (-0.098, -0.036, 0.048),
    "06B":  (0.096, 0.0, 0.220),
    "bar":  (0.088, 0.0, 0.200),
    "rpin": (+0.088, 0.0, 0.145),
    "04":   (+0.095, -0.036, 0.065),
})

# ------------------------------------------------------------------------------
# FIGURE 4: STEP 3 — CAPTIVE CORE CLAMSHELL SANDWICH (02B JIG + ALL CAPTIVE PARTS + 02A)
# ------------------------------------------------------------------------------
reset_all(hide=True)
show(["02A", "02B", "03A", "03B", "04A", "04B", "06", "06B", "08A", "01A", "01B", "01C", "01E", "01F"])
P["02B"].location = (0.0, +0.080, 0.0)
P["02A"].location = (0.0, -0.095, 0.0)
for k in ("03A", "03B"):
    P[k].location = (-0.052, +0.015, 0.0)
for k in ("04A", "04B", "06B"):
    P[k].location = (+0.052, +0.015, 0.0)
P["06"].location = (0.0, +0.015, +0.042)
for k in ("08A", "01A", "01B", "01C", "01E", "01F"):
    P[k].location = (0.0, +0.015, +0.014)
for px, pz in [(-0.058, 0.125), (+0.058, 0.125), (0.0, 0.182)]:
    EXTRA_PINS.append(make_hex_pin(f"cpin_{px}", (px, -0.032, pz), (90, 0, 0), length_m=0.0146, r_m=0.0031))
set_cam_persp((-0.36, -0.66, 0.27), (0.0, 0.0, 0.132), lens=50.0, rx=1400, ry=900)
render("fig04_core_clamshell_raw.png", {
    "06":   (0.0, +0.015, 0.258),
    "03":   (-0.125, +0.015, 0.175),
    "pin":  (-0.058, -0.032, 0.125),
    "02A":  (-0.050, -0.095, 0.085),
    "04":   (+0.128, +0.015, 0.175),
    "orb":  (0.010, +0.015, 0.145),
    "02B":  (+0.055, +0.080, 0.105),
    "foot": (ORB_CX, +0.015, 0.072),
})

# ------------------------------------------------------------------------------
# FIGURE 5: STEP 4 — FRONT (05A) & BACK (05B) PASSIVE-GLOW MOON BLOSSOM CLOUDS!
# ------------------------------------------------------------------------------
reset_all(hide=True)
show(["01A", "01B", "01C", "01E", "01F", "02A", "02B", "03A", "03B", "04A", "04B", "05A", "05B", "06", "06B", "08A"])
P["05A"].location = (0.0, -0.072, -0.004)
P["05B"].location = (0.0, +0.072, -0.004)
for px, pz in [(-0.031, 0.0725), (-0.0105, 0.069)]:
    EXTRA_PINS.append(make_hex_pin(f"fpin_{px}", (px, -0.044, pz), (90, 0, 0), length_m=0.0108))
for px, pz in [(-0.031, 0.0725), (+0.0215, 0.076)]:
    EXTRA_PINS.append(make_hex_pin(f"bpin_{px}", (px, +0.044, pz), (90, 0, 0), length_m=0.0108))
set_cam_persp((-0.34, -0.40, 0.175), (-0.005, 0.0, 0.095), lens=54.0, rx=1400, ry=820)
render("fig05_blossoms_raw.png", {
    "orb":  (ORB_CX, -0.020, ORB_CZ + 0.012),
    "fpin": (-0.031, -0.044, 0.0725),
    "05A":  (-0.020, -0.088, 0.068),
    "05B":  (+0.018, +0.088, 0.078),
    "stem": (ORB_CX, 0.0, 0.076),
})

# ------------------------------------------------------------------------------
# FIGURE 6: STEP 5 — REAR 3/4: IN-PLACE HATCH ACCESS + SWAPPABLE STAND (09) / GRIP (10)
# ------------------------------------------------------------------------------
reset_all(hide=True)
show(["01A", "01B", "01C", "01E", "01F", "02A", "02B", "03A", "03B", "04A", "04B", "05A", "05B", "06", "06B", "08A", "09", "10"])
# Show 01B Hatch twisted -30 deg & pulled straight OUT +Y for instant USB-C / switch access!
P["01B"].location = (0.0, +0.052, 0.0)
P["09"].location  = (0.0, 0.0, -0.044)
P["10"].location  = (-0.090, +0.020, -0.018)
set_cam_persp((+0.30, +0.58, 0.185), (-0.010, +0.025, 0.068), lens=49.0, rx=1400, ry=820)
render("fig06_rear_mount_raw.png", {
    "hatch": (ORB_CX, +0.088, ORB_CZ + 0.010),
    "05B":   (+0.022, +0.022, 0.078),
    "09":    (ORB_CX, +0.025, -0.010),
    "mark":  (ORB_CX, +0.020, -0.066),
    "10":    (-0.090, +0.045, 0.042),
    "dove":  (ORB_CX, +0.018, 0.054),
})

(out_dir / "callout_anchors.json").write_text(json.dumps(ANCHORS, indent=2), encoding="utf-8")
'''


# ==============================================================================
# 2. PIL CLEAN CALLOUT ANNOTATION ENGINE (100% Camera-Projected!)
# ==============================================================================
def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def draw_pill_callout(
    draw: ImageDraw.ImageDraw,
    box_xy: Tuple[int, int],
    target_xy: Tuple[int, int] | None,
    text: str,
    bg: Tuple[int, int, int] = (22, 36, 71),
    fg: Tuple[int, int, int] = (255, 255, 255),
    font_size: int = 19,
) -> None:
    font = _load_font(font_size, bold=True)
    bx, by = box_xy
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 11, 7
    rect = [bx, by, bx + tw + 2 * pad_x, by + th + 2 * pad_y]
    cx, cy = (rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2
    if target_xy is not None:
        tx, ty = target_xy
        draw.line([(cx, cy), (tx, ty)], fill=(255, 255, 255), width=5)
        draw.line([(cx, cy), (tx, ty)], fill=bg, width=3)
        draw.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=bg, outline=(255, 255, 255), width=2)
    draw.rounded_rectangle(rect, radius=8, fill=bg, outline=(255, 255, 255), width=2)
    draw.text((bx + pad_x, by + pad_y - 2), text, fill=fg, font=font)


def draw_banner(im: Image.Image, title: str, subtitle: str = "") -> Image.Image:
    W, H = im.size
    bar_h = 66 if subtitle else 46
    out = Image.new("RGB", (W, H + bar_h), (22, 36, 71))
    out.paste(im, (0, bar_h))
    d = ImageDraw.Draw(out)
    d.text((22, 10), title, fill=(255, 255, 255), font=_load_font(22, bold=True))
    if subtitle:
        d.text((22, 38), subtitle, fill=(195, 212, 240), font=_load_font(15, bold=False))
    return out


def annotate_diagrams(diag_dir: Path) -> Dict[str, Path]:
    out_paths: Dict[str, Path] = {}
    anchors = json.loads((diag_dir / "callout_anchors.json").read_text(encoding="utf-8"))

    # Figure 1
    im1 = Image.open(diag_dir / "fig01_full_exploded_raw.png").convert("RGB")
    d1 = ImageDraw.Draw(im1)
    a1 = anchors["fig01_full_exploded_raw.png"]
    for bxy, txy, txt, col in [
        ((24, 42),    tuple(a1["03"]),  "03A / 03B  Left Wing, Bow & Ribbons (White)", (40, 82, 130)),
        ((470, 20),   tuple(a1["06"]),  "06  Top 3-Star Tiara (Pearl White)", (40, 82, 130)),
        ((940, 46),   tuple(a1["06B"]), "06B  Upper-Right Twin Stars (Rose Gold)", (148, 92, 58)),
        ((960, 165),  tuple(a1["04"]),  "04A / 04B  Right Wing & Ribbon (White)", (40, 82, 130)),
        ((24, 210),   tuple(a1["01A"]), "01A  Seamless-Front Translucent Orb (PETG)", (30, 95, 180)),
        ((24, 295),   tuple(a1["01F"]), "01F  EmberCore Helical Spool (or 01G Puck)", (24, 128, 160)),
        ((24, 380),   tuple(a1["01E"]), "01E  South-Pole Bearing Hub + 08A Spindle", (38, 118, 120)),
        ((24, 755),   tuple(a1["02A"]), "02A  Core Crescent Front (Gold/Blue)", (148, 92, 58)),
        ((24, 855),   tuple(a1["05A"]), "05A  Front Passive-Glow Blossom Cloud", (35, 115, 175)),
        ((935, 310),  tuple(a1["01B"]), "01B  30-deg Twist-Off Rear Hatch + 01C Ring", (35, 78, 155)),
        ((945, 725),  tuple(a1["05B"]), "05B  Back Passive-Glow Blossom Cloud", (35, 115, 175)),
        ((935, 920),  tuple(a1["09"]),  "09  Zero-Support Trophy Stand (Obsidian)", (38, 46, 62)),
    ]:
        draw_pill_callout(d1, bxy, txy, txt, bg=col, font_size=17)
    im1 = draw_banner(im1, "FIGURE 1 — FULL EXPLODED PARTS MAP (EMBERCORE EDITION: 25 STLs / 38 OBJECTS)",
                      "Seamless 2.20 mm diffuser orb, clocked bayonet hatch w/ detents, 30-deg twist-lock EmberCore/Puck carriers & dual passive-glow clouds.")
    p1 = diag_dir / "fig01_full_exploded.png"
    im1.save(p1, optimize=True)
    out_paths["fig1"] = p1

    # Figure 2
    im2a = Image.open(diag_dir / "fig02a_orb_exploded_raw.png").convert("RGB")
    im2b = Image.open(diag_dir / "fig02b_orb_cutaway_raw.png").convert("RGB")
    d2a = ImageDraw.Draw(im2a)
    a2a = anchors["fig02a_orb_exploded_raw.png"]
    for bxy, txy, txt, col in [
        ((20, 32),   tuple(a2a["01B"]), "01B  30-deg Twist Hatch (detents + grip)", (35, 78, 155)),
        ((20, 118),  tuple(a2a["01F"]), "01F  Open-Top WS2812B EmberCore Spool", (24, 128, 160)),
        ((405, 32),  tuple(a2a["01A"]), "01A  Seamless-Front 2.20 mm Diffuser", (30, 95, 180)),
        ((415, 118), tuple(a2a["01C"]), "01C  12-o'clock Keyed Bayonet Ring", (175, 110, 20)),
        ((20, 565),  tuple(a2a["01G"]), "OR  01G Twist-Lock RGB Puck Tray", (115, 70, 175)),
        ((455, 510), tuple(a2a["01E"]), "01E  South-Pole Hub + Twist Spigot", (38, 118, 120)),
        ((20, 745),  tuple(a2a["08A"]), "08A  Short 49.6 mm Spindle (M3x25 bore)", (25, 95, 130)),
    ]:
        draw_pill_callout(d2a, bxy, txy, txt, bg=col, font_size=16)

    d2b = ImageDraw.Draw(im2b)
    a2b = anchors["fig02b_orb_cutaway_raw.png"]
    for bxy, txy, txt, col in [
        ((20, 32),   tuple(a2b["wall"]),  "2.20 mm pure 4-wall 0% infill diffuser", (30, 95, 180)),
        ((370, 32),  tuple(a2b["bayo"]),  "Keyed light-trap bayonet + lock detents", (175, 110, 20)),
        ((20, 145),  tuple(a2b["spool"]), "01F Open-Top Sparkle Mini + 503035 LiPo", (24, 128, 160)),
        ((380, 560), tuple(a2b["hub"]),   "01E 30-deg Twist-Lock Carrier Bayonet", (38, 118, 120)),
        ((20, 620),  tuple(a2b["brg"]),   "Dual 608 / 08C South-Pole Bearings", (60, 70, 86)),
        ((20, 750),  tuple(a2b["foot"]),  "08A Foot locks captive in 02A/02B keel", (25, 95, 130)),
    ]:
        draw_pill_callout(d2b, bxy, txy, txt, bg=col, font_size=16)

    gap = 12
    comb2 = Image.new("RGB", (im2a.width + im2b.width + gap, im2a.height), (22, 36, 71))
    comb2.paste(im2a, (0, 0))
    comb2.paste(im2b, (im2a.width + gap, 0))
    comb2 = draw_banner(comb2, "FIGURE 2 — STEP 1: EMBERCORE TRANSLUCENT ORB, SOUTH-POLE HUB & REAR BAYONET HATCH",
                        "LEFT: Exploded rear-3/4 view showing swappable 01F Spool & 01G Puck Tray.   RIGHT: True CAD cutaway of assembled spinning orb.")
    p2 = diag_dir / "fig02_step1_orb_bearing.png"
    comb2.save(p2, optimize=True)
    out_paths["fig2"] = p2

    # Figure 3
    im3 = Image.open(diag_dir / "fig03_wings_stars_raw.png").convert("RGB")
    d3 = ImageDraw.Draw(im3)
    a3 = anchors["fig03_wings_stars_raw.png"]
    for bxy, txy, txt, col in [
        ((26, 48),    tuple(a3["03"]),   "03A Front + 03B Back Left Wing", (40, 82, 130)),
        ((26, 175),   tuple(a3["lpin"]), "2x 08E Short Dowel Pins (red)", (195, 58, 58)),
        ((26, 680),   tuple(a3["rib"]),  "Twin hanging ribbons stay integral!", (45, 95, 145)),
        ((870, 36),   tuple(a3["06B"]),  "06B  Upper-Right Twin Stars (1-Piece Rose Gold)", (148, 92, 58)),
        ((870, 128),  tuple(a3["bar"]),  "Hidden crossbar locks CAPTIVE inside 04A/04B!", (148, 92, 58)),
        ((1030, 380), tuple(a3["rpin"]), "1x 08E Pin + 2x Keyed Spars", (195, 58, 58)),
        ((960, 680),  tuple(a3["04"]),   "04A Front + 04B Back Right Wing", (40, 82, 130)),
    ]:
        draw_pill_callout(d3, bxy, txy, txt, bg=col, font_size=18)
    im3 = draw_banner(im3, "FIGURE 3 — STEP 2: WING CLAMSHELLS & CAPTIVE RIGHT TWIN STARS (03, 04, 06B)",
                      "Sandwich 06B Twin Stars inside 04A + 04B BEFORE gluing the right wing — both star bottom rays blend seamlessly into the arch.")
    p3 = diag_dir / "fig03_step2_wings_stars.png"
    im3.save(p3, optimize=True)
    out_paths["fig3"] = p3

    # Figure 4
    im4 = Image.open(diag_dir / "fig04_core_clamshell_raw.png").convert("RGB")
    d4 = ImageDraw.Draw(im4)
    a4 = anchors["fig04_core_clamshell_raw.png"]
    for bxy, txy, txt, col in [
        ((26, 36),   tuple(a4["06"]),   "06  3-Star Tiara T-bar drops into top crest", (55, 70, 100)),
        ((26, 165),  tuple(a4["03"]),   "Assembled Left Wing (03) keyed spars", (40, 82, 130)),
        ((26, 330),  tuple(a4["pin"]),  "3x 08F LEGO Hex Alignment Pins (red)", (195, 58, 58)),
        ((26, 760),  tuple(a4["02A"]),  "02A  Core Front closes over the top!", (148, 92, 58)),
        ((960, 80),  tuple(a4["04"]),   "Assembled Right Wing + 06B Stars", (40, 82, 130)),
        ((920, 320), tuple(a4["orb"]),  "Assembled EmberCore Orb + 08A Spindle", (30, 95, 180)),
        ((960, 680), tuple(a4["02B"]),  "02B  Core Back = Flat Assembly Jig", (45, 85, 155)),
        ((920, 800), tuple(a4["foot"]), "Check asymmetric foot chamfer (+X/+Y)!", (25, 118, 135)),
    ]:
        draw_pill_callout(d4, bxy, txy, txt, bg=col, font_size=18)
    im4 = draw_banner(im4, "FIGURE 4 — STEP 3: CAPTIVE CORE CLAMSHELL ASSEMBLY (02B JIG -> CLOSE WITH 02A)",
                      "Drop Orb+Spindle, 06 Tiara, Wings 03 & 04, and 3x 08F Hex Pins into 02B — dry-fit 02A & test 360-deg spin before gluing!")
    p4 = diag_dir / "fig04_step3_core_clamshell.png"
    im4.save(p4, optimize=True)
    out_paths["fig4"] = p4

    # Figure 5
    im5 = Image.open(diag_dir / "fig05_blossoms_raw.png").convert("RGB")
    d5 = ImageDraw.Draw(im5)
    a5 = anchors["fig05_blossoms_raw.png"]
    for bxy, txy, txt, col in [
        ((26, 55),   tuple(a5["orb"]),  "Orb EmberCore spills moonlight downward!", (30, 95, 180)),
        ((26, 310),  tuple(a5["fpin"]), "2x 08E Pins Front + 2x 08E Pins Back", (195, 58, 58)),
        ((26, 650),  tuple(a5["05A"]),  "05A  Front Translucent Blossom Cloud", (35, 115, 175)),
        ((920, 320), tuple(a5["05B"]),  "05B  Back Cloud (notched for dovetail!)", (35, 115, 175)),
        ((910, 520), tuple(a5["stem"]), "BOTH clouds hide 08A spindle from 360 deg!", (25, 118, 135)),
    ]:
        draw_pill_callout(d5, bxy, txy, txt, bg=col, font_size=18)
    im5 = draw_banner(im5, "FIGURE 5 — STEP 4: FRONT (05A) & BACK (05B) PASSIVE-GLOW MOON BLOSSOM CLOUDS",
                      "Pin & glue translucent 05A on front and notched 05B on back — hides the spindle from every angle & catches soft moonlight glow.")
    p5 = diag_dir / "fig05_step4_blossoms.png"
    im5.save(p5, optimize=True)
    out_paths["fig5"] = p5

    # Figure 6
    im6 = Image.open(diag_dir / "fig06_rear_mount_raw.png").convert("RGB")
    d6 = ImageDraw.Draw(im6)
    a6 = anchors["fig06_rear_mount_raw.png"]
    for bxy, txy, txt, col in [
        ((26, 48),   tuple(a6["hatch"]), "01B Hatch twists -30 deg & pulls OUT in-place!", (35, 78, 155)),
        ((26, 155),  tuple(a6["05B"]),   "05B Back Cloud cleanly clears dovetail!", (35, 115, 175)),
        ((26, 560),  tuple(a6["09"]),    "09  Trophy Stand slides UP -> self-locks!", (38, 46, 62)),
        ((26, 690),  tuple(a6["mark"]),  "COSPLAY / DAD 3D shield on flat bottom", (148, 92, 58)),
        ((920, 260), tuple(a6["10"]),    "10  Cosplay Finger Grip (swap anytime!)", (55, 68, 92)),
        ((870, 610), tuple(a6["dove"]),  "DO NOT GLUE! Tool-free display <-> con swap", (195, 58, 58)),
    ]:
        draw_pill_callout(d6, bxy, txy, txt, bg=col, font_size=18)
    im6 = draw_banner(im6, "FIGURE 6 — STEP 5: IN-PLACE EMBERCORE ACCESS & SWAPPABLE STAND (09) / GRIP (10)",
                      "Rear 3/4 view: twist 01B off anytime for USB-C charging/switching; slide 09 Stand or 10 Grip UP into 02B's tapered dovetail.")
    p6 = diag_dir / "fig06_step5_stand_grip.png"
    im6.save(p6, optimize=True)
    out_paths["fig6"] = p6

    return out_paths


# ==============================================================================
# 3. WORD `.DOCX` FORMATTING HELPERS
# ==============================================================================
NAVY = RGBColor(0x16, 0x24, 0x47)
ACCENT = RGBColor(0x9E, 0x6B, 0x4B)
SLATE = RGBColor(0x3A, 0x45, 0x5C)
DARK = RGBColor(0x1F, 0x24, 0x2E)


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top=75, bottom=75, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for k, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{k}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def style_table_borders(table, color_hex: str = "C9D2E3") -> None:
    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="162447"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))


def add_section_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(13)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    p._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="3" w:color="9E6B4B"/></w:pBdr>'
    ))
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Segoe UI"
    r.font.size = Pt(13.5)
    r.font.color.rgb = NAVY


def add_step_heading(doc: Document, step_num: str, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r1 = p.add_run(f"{step_num}  |  ")
    r1.bold = True
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(12.2)
    r1.font.color.rgb = ACCENT
    r2 = p.add_run(title)
    r2.bold = True
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(12.2)
    r2.font.color.rgb = NAVY


def add_callout_box(doc: Document, label: str, body: str, fill_hex: str = "EEF3FA", border_hex: str = "162447") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.9)
    set_cell_shading(cell, fill_hex)
    set_cell_margins(cell, top=100, bottom=100, left=150, right=135)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    ))
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run(label + " ")
    r1.bold = True
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(9.5)
    r1.font.color.rgb = NAVY
    r2 = p.add_run(body)
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(9.3)
    r2.font.color.rgb = DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(doc: Document, headers: List[str], rows: List[List[str]], col_widths: List[float]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    style_table_borders(tbl)
    hdr_row = tbl.rows[0]
    hdr_row._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for j, htxt in enumerate(headers):
        c = hdr_row.cells[j]
        c.width = Inches(col_widths[j])
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(c, "162447")
        set_cell_margins(c, top=80, bottom=80, left=88, right=88)
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(htxt)
        r.bold = True
        r.font.name = "Segoe UI"
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        bg = "F7F9FC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(rdata):
            c = row.cells[j]
            c.width = Inches(col_widths[j])
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, bg)
            set_cell_margins(c, top=60, bottom=60, left=88, right=88)
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.name = "Segoe UI"
            r.font.size = Pt(8.6)
            r.bold = (j == 0)
            r.font.color.rgb = NAVY if j == 0 else DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_bullet(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(1.5)
    p.paragraph_format.space_after = Pt(2.5)
    r1 = p.add_run(lead)
    r1.bold = True
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(9.6)
    r1.font.color.rgb = NAVY
    r2 = p.add_run(text)
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(9.6)
    r2.font.color.rgb = DARK


def add_numbered(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    r1 = p.add_run(lead)
    r1.bold = True
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(9.6)
    r1.font.color.rgb = NAVY
    r2 = p.add_run(text)
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(9.6)
    r2.font.color.rgb = DARK


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.75) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(img_path), width=Inches(width_in))
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_before = Pt(0)
    pc.paragraph_format.space_after = Pt(7)
    rc = pc.add_run(caption)
    rc.italic = True
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(8.5)
    rc.font.color.rgb = SLATE


def build_docx(figs: Dict[str, Path]) -> Path:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.65)
        sec.bottom_margin = Inches(0.65)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("NOCTURNE'S CURTAIN CALL — EMBERCORE 360-DEG ROTATING EDITION  |  @CosplayDad3D")
        rh.font.name = "Segoe UI"
        rh.font.size = Pt(8.0)
        rh.font.color.rgb = SLATE
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rf = ftr.add_run("Bambu Lab P2S 256x256 mm Print & Assembly Guide  |  Sparkle Motion Mini EmberCore + RGB Puck Compatible")
        rf.font.name = "Segoe UI"
        rf.font.size = Pt(8.0)
        rf.font.color.rgb = SLATE

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Segoe UI"
    normal_style.font.size = Pt(9.8)
    normal_style.font.color.rgb = DARK

    # COVER BANNER
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.cell(0, 0)
    bc.width = Inches(7.0)
    set_cell_shading(bc, "162447")
    set_cell_margins(bc, top=155, bottom=155, left=195, right=195)
    bp1 = bc.paragraphs[0]
    bp1.paragraph_format.space_before = Pt(0)
    bp1.paragraph_format.space_after = Pt(2)
    r_kicker = bp1.add_run("@COSPLAYDAD3D STUDIO  |  EMBERCORE ILLUMINATED BUILD & ASSEMBLY GUIDE")
    r_kicker.bold = True
    r_kicker.font.name = "Segoe UI"
    r_kicker.font.size = Pt(9.0)
    r_kicker.font.color.rgb = RGBColor(0xDF, 0xC0, 0xA8)
    bp2 = bc.add_paragraph()
    bp2.paragraph_format.space_before = Pt(2)
    bp2.paragraph_format.space_after = Pt(4)
    r_title = bp2.add_run("Nocturne's Curtain Call — EmberCore Rotating Catalyst")
    r_title.bold = True
    r_title.font.name = "Segoe UI"
    r_title.font.size = Pt(19.5)
    r_title.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    bp3 = bc.add_paragraph()
    bp3.paragraph_format.space_before = Pt(0)
    bp3.paragraph_format.space_after = Pt(0)
    r_sub = bp3.add_run(
        "Assembled: 218.5 x 250.3 x 87.6 mm (275.3 mm on Stand)  |  Mass: ~314 g prop (~382 g w/ stand)  |  "
        "Seamless 2.20 mm Translucent Diffuser Orb + Twist-Lock EmberCore + Dual Passive-Glow Clouds + 8-Plate P2S .3mf"
    )
    r_sub.font.name = "Segoe UI"
    r_sub.font.size = Pt(8.9)
    r_sub.font.color.rgb = RGBColor(0xC8, 0xD8, 0xF0)

    comp_img = KIT_DIR / "Nocturnes_Curtain_Call_Ref_vs_CAD_Comparison.jpg"
    if comp_img.exists():
        add_figure(
            doc, comp_img,
            "Genshin reference vs. actual 3D-printable EmberCore Illuminated CAD (seamless glowing moon orb + dual passive-glow blossom clouds).",
            width_in=6.9,
        )

    add_callout_box(
        doc,
        "EMBERCORE ARCHITECTURE HIGHLIGHTS (HARDENED V2):",
        "1) Monolithic Seamless-Front 2.20 mm Translucent Orb (4 pure concentric walls, 0% infill, >=1.30 mm at deepest constellation groove) with internal build-plate-only tree support through the open rear mouth -> glass-smooth exterior hero face!  "
        "2) Clocked 12-o'clock Bayonet Ring (01C) + Tactile Detent Rear Hatch (01B) w/ hidden rear thumb dimples — twists -30 deg and pulls straight out IN-PLACE without disassembling the frame!  "
        "3) 30-deg Twist-Lock Spinning Carriers (01F Open-Top Helical Spool fitting Bare OR Terminal-Block Sparkle Motion Mini + 503035/502530/602030 LiPo, OR 01G Friction-Grip RGB Puck Tray) lock positively to 01E's South-Pole hub so electronics NEVER rattle upside down!  "
        "4) Matching Front (05A) & Back (05B) translucent frosted blossom clouds hide the spindle from 360 deg and catch soft passive moonlight spill.",
        fill_hex="EEF3FA", border_hex="162447",
    )

    # SECTION 1: BOM & 8-PLATE PRINT PLAN
    add_section_heading(doc, "1. Bill of Materials (BOM), Lighting Options & 8-Plate Bambu P2S Print Plan")

    add_styled_table(
        doc,
        ["Plate", "Included Parts (38 Clickable Objects)", "Recommended Filament / Color", "Est. Mass", "Slicer Profile Notes"],
        [
            ["Plate 1", "01A_Orb_Main, 01B_Orb_Hatch, 01C_Bayonet_Ring, 01E_SouthPole_Hub", "Translucent Sapphire / Ice-Blue PETG", "~87 g", "petg_diffuser (4w/0%): internal build-plate-only tree sup on 01A & 01B (>60 deg), 0 sup on 01C/01E"],
            ["Plate 2", "02A_Core_Front, 06B_Right_Twin_Stars", "Blue -> Silk Rose Gold (1-swap at 10.6 mm)*", "~56 g", "02A: Tree sup + 8 mm brim | 06B: 4w/100% solid, 0 sup, 0 brim"],
            ["Plate 3", "02B_Core_Back", "Blue -> Silk Rose Gold (1-swap at 10.6 mm)*", "~55 g", "Tree supports (auto), 8 mm brim"],
            ["Plate 4", "03A_Left_Wing_Front, 06_Top_Tiara_Crown, 03B_Left_Wing_Back", "Pearl / Matte White PLA", "~37 g", "Zero supports | 03A/B: 8 mm brim | 06 Tiara: 4w/100% solid, 0 brim"],
            ["Plate 5", "04A_Right_Wing_Front, 04B_Right_Wing_Back", "Pearl / Matte White PLA", "~24 g", "Zero supports, 8 mm brim (0.7% ovh)"],
            ["Plate 6", "05A_Blossoms_Front, 05B_Blossoms_Back", "Translucent Ice-Blue / Frosted White PETG/PLA", "~24 g", "Tree supports (auto), 8 mm brim (low/0% infill for passive glow!)"],
            ["Plate 7", "01F_EmberCore_Spool, 01G_Puck_Tray, 08A Spindle, 08B Spacer & 2x Compliant C-Clips, 08C/08D Bushings, 10x 08E Pins (3 spares), 4x 08F Hex Pins (1 spare)", "PLA Tough / Matte Grey / PETG (NO SILK!)", "~52 g", "Zero supports, zero brim | 01F/01G: 3w/15% light | 08A-08F: 5w/100% solid"],
            ["Plate 8", "09_Trophy_Stand (bottom COSPLAY/DAD 3D mark), 10_Cosplay_Back_Grip", "Matte Obsidian / Black PLA", "~67 g", "Zero supports, zero brim (0.2% ovh)"],
        ],
        [0.62, 2.38, 1.85, 0.65, 1.50],
    )

    add_styled_table(
        doc,
        ["Lighting Option", "Printed Carrier (Plate 7)", "Electronics / Hardware Needed", "Highlights"],
        [
            ["Option A: Full EmberCore (Recommended)", "01F_EmberCore_Helical_Spool (Ø42.0 x 39.1 mm, open-top Ø36 mm bay)", "Adafruit Sparkle Motion Mini ESP32 (bare 31.6x19.8x7.3 OR terminal-block 12.4 mm!) + 1S LiPo (503035 500 mAh / 502530 400 mAh / 602030 350 mAh) + ~26 cm bare 10 mm WS2812B strip", "WLED / ESP-NOW wireless sync; 30-deg twist-lock to 01E; 13-20 mm hotspot-free air gap!"],
            ["Option B: Zero-Solder RGB Puck", "01G_RGB_Puck_Tray (Ø38.4 mm ID w/ grip ribs & retention slots)", "1x standard Ø30-37 mm submersible IR remote RGB LED tea-light or Bambu Maker's Supply LED puck", "Drop-in zero soldering, 30-deg twist-lock to 01E, instant IR remote control!"],
            ["Option C: Unlit Display", "Optional (leave empty)", "NONE", "Ultra-light translucent galaxy moon display."],
        ],
        [1.35, 1.65, 2.25, 1.75],
    )

    add_styled_table(
        doc,
        ["Orb Spin Mode", "Hardware Needed", "Printed Parts Used (Plate 7)", "Feel & Best Use"],
        [
            ["Mode 1 (Recommended)", "1x 608-2RS bearing (22x8x7 mm)", "08A Spindle + 08B 7mm Spacer + 1x 08B C-Clip", "Effortless 360-deg spin; best value"],
            ["Mode 2 (Pro Dual-Race)", "2x 608-2RS bearings stacked", "08A Spindle + 1x 08B C-Clip (top groove)", "Zero radial tilt/play on South-Pole hub"],
            ["Mode 3 (Zero-Hardware)", "NONE (100% 3D-printed!)", "08A Spindle + 08C Rotary Bushing + 08B C-Clip", "Smooth manual 360-deg spin, zero metal"],
            ["Mode 4 (Static Lock)", "NONE (100% 3D-printed!)", "08A Spindle + 08D Static Lock Bushing", "Locks +Y keyway & top hex (no spin)"],
        ],
        [1.35, 1.75, 2.15, 1.75],
    )

    add_bullet(doc, "Adhesive & Optional Rod: ", "Medium gel CA superglue (clear/non-fogging CA recommended near translucent PETG), flush cutters, hobby knife, and an optional M3 x 25 mm steel core screw in 08A's bottom bore.")

    # SECTION 2: FULL EXPLODED MAP
    doc.add_page_break()
    add_section_heading(doc, "2. Full Exploded Assembly Map")
    add_figure(
        doc, figs["fig1"],
        "Figure 1: Complete exploded view of the EmberCore Rotating Edition showing all 38 printed objects (including spare pins) and assembly axes.",
        width_in=6.9,
    )
    add_callout_box(
        doc,
        "ALIGNMENT PIN QUICK-COUNT (PLATE 7 — INCLUDES SPARES!):",
        "7x Used + 3 Spares (10x Printed) Short Chamfered Dowel Pins (08E, Ø5.9 x 5.8 mm): 2x Left Wing (03A+03B), 1x Right Wing (04A+04B, plus 2x keyed wing spars & captive 06B crossbar), 2x Front Blossom Cloud (05A -> 02A), 2x Back Blossom Cloud (05B -> 02B).  "
        "3x Used + 1 Spare (4x Printed) LEGO Hex Frame Pins (08F, 11.6 mm): 3x Core Crescent Clamshell (02A+02B).  Every pin socket leaves >= 2.66 mm (13+ layers) solid outer wall!",
        fill_hex="FDF4EC", border_hex="9E6B4B",
    )

    # SECTION 3: STEP-BY-STEP WALKTHROUGH
    doc.add_page_break()
    add_section_heading(doc, "3. Step-by-Step Assembly Instructions")

    # STEP 1
    add_step_heading(doc, "STEP 1", "Build the Translucent EmberCore Orb, South-Pole Bearing Hub & Twist Hatch")
    add_figure(
        doc, figs["fig2"],
        "Figure 2: Exploded EmberCore orb sub-assembly (left) and true CAD cutaway showing the 2.20 mm diffuser wall, open-top 01F spool, 30-deg twist-lock South-Pole hub, and clocked bayonet hatch (right).",
        width_in=6.9,
    )
    add_numbered(doc, "Pop Internal Tree Supports & Glue 01C + 01E into 01A: ", "Pull the single build-plate-only internal tree support out of the open back of 01A and 01B with needle-nose pliers (zero marks on the exterior!). Key 01C_Orb_Bayonet_Ring's 12-o'clock alignment tab into 01A's matching top rabbet pocket (impossible to glue crooked!) and seat 01E_SouthPole_Bearing_Hub flush into 01A's 360-deg South-Pole port (bayonet lugs facing UP inside). Dry-fit 01B_Orb_Hatch (insert -30 deg, twist clockwise past the tactile click detent to the 0-deg stop -> constellations align cleanly!), then glue ONLY 01C and 01E permanently to 01A with clear CA.")
    add_numbered(doc, "Install 08A Spindle & Bearing Mode inside 01E: ", "Feed 08A_Orb_Spindle upward through the bottom of 01E (optional M3 x 25 mm steel screw in 08A's 28.5 mm bottom bore for extra con-proof stiffness). Working through the wide-open Ø56.4 mm rear hatch, seat your bearing mode inside 01E's Ø22.54 mm pocket (Mode 1: 1x 608 + 08B Spacer; Mode 2: 2x 608; Mode 3: 08C Rotary Bushing; Mode 4: 08D Static Lock in +Y keyway) and snap the compliant 08B C-Clip (<1% flex strain) onto 08A's groove. Test-spin 01A on 08A!")
    add_numbered(doc, "Prepare Your Lighting Carrier (01F EmberCore OR 01G RGB Puck): ", "Option A (EmberCore): Wrap ~26 cm of bare 10 mm WS2812B strip into 01F's 45-deg helical groove, feed wires through the diamond ports, and zip-tie your Adafruit Sparkle Motion Mini (bare OR terminal-block!) in the wider +X bay and 1S LiPo (503035 500 mAh / 502530 400 mAh / 602030 350 mAh) in the -X bay across the offset divider (USB-C facing up/back). Option B (No-Solder): Press your Ø30-37 mm remote RGB LED puck into 01G's friction-ribbed cup (use a tiny elastic band through the 3 slots for Ø30 mm pucks).")
    add_numbered(doc, "Twist-Lock Carrier onto 01E & Click 01B Hatch Closed: ", "Pass 01F (or 01G) straight in through the rear hatch rotated -30 deg, seat it onto 01E's 3-lug mini-bayonet spigot, and twist +30 deg clockwise to positively lock it in Z (zero rattle even upside down!). Align 01B_Orb_Hatch at -30 deg using the discreet rear thumb dimples, push flush, and twist clockwise 30 deg past the click detent to the 0-deg constellation stop.")

    # STEP 2
    doc.add_page_break()
    add_step_heading(doc, "STEP 2", "Assemble Both White Wings & Captive Upper-Right Twin Stars")
    add_figure(
        doc, figs["fig3"],
        "Figure 3: Pre-assembling Left Wing (03A+03B) and Right Wing (04A+04B) with 06B_Upper_Right_Twin_Stars locked captively inside.",
        width_in=6.85,
    )
    add_numbered(doc, "Left Wing, Bow & Hanging Ribbons (03A + 03B): ", "Insert 2x 08E short chamfered pins into 03B_Left_Wing_Back, dry-fit 03A_Left_Wing_Front for a flush Y=0 seam, then glue with gel CA and press firmly for 30 seconds.")
    add_numbered(doc, "Right Wing + Captive Twin Stars (04A + 04B + 06B): ", "Lay 04B_Right_Wing_Back face-up on your workbench, insert 1x 08E short chamfered pin, and drop 06B_Upper_Right_Twin_Stars into its sculpted upper pocket so its hidden diagonal crossbar sits inside 04B and both star bottom rays meet the arch seamlessly.")
    add_numbered(doc, "Lock 06B Captively with 04A: ", "Dry-fit 04A over 04B + 06B to verify a tight seam with zero rattle, then apply gel CA to the hidden crossbar pocket and flat Y=0 faces and clamp flush.")

    # STEP 3
    doc.add_page_break()
    add_step_heading(doc, "STEP 3", "Captive Core Clamshell Assembly (02B Jig -> Close with 02A)")
    add_figure(
        doc, figs["fig4"],
        "Figure 4: Use 02B_Core_Back as your flat assembly jig — drop in every captive sub-assembly and dry-fit 02A before gluing.",
        width_in=6.85,
    )
    add_numbered(doc, "Set Up 02B_Core_Back Flat on Your Workbench: ", "Lay 02B face-up (Y=0 mating face up, rear dovetail boss resting on the table) and insert 3x 08F large LEGO hex pins into the 3 crescent perimeter sockets.")
    add_numbered(doc, "Drop In the Pre-Assembled EmberCore Orb + 08A Spindle: ", "Seat 08A's asymmetric octagonal foot into 02B's lower keel pocket (the large +X/+Y key chamfer prevents backwards placement). Confirm the translucent orb clears the crescent frame all around.")
    add_numbered(doc, "Seat Top 3-Star Tiara (06) & Both Assembled Wings (03, 04+06B): ", "Drop 06_Top_Tiara_Crown's hidden internal T-bar into 02B's top crest slot, then slide the two keyed spar tenons of Left Wing (03) and Right Wing (04+06B) into their side sockets.")
    add_numbered(doc, "MANDATORY DRY-FIT & 360-DEG SPIN TEST: ", "Lower 02A_Core_Front straight down over the 3x 08F pins and captive tenons. Confirm flush closure AND spin the Moon Orb 360 degrees by hand (plus twist 01B rear hatch off once to verify effortless in-place access!).")
    add_numbered(doc, "Glue the Core Clamshell Shut: ", "Lift 02A off, apply gel CA to 02B's flat Y=0 mating rim, wing spar sockets, 06 tiara pocket, and the bottom of 08A's octagonal foot (keep glue strictly away from the orb!). Close 02A firmly and hold evenly for 60 seconds.")

    # STEP 4
    doc.add_page_break()
    add_step_heading(doc, "STEP 4", "Attach Both Front (05A) & Back (05B) Passive-Glow Blossom Clouds")
    add_figure(
        doc, figs["fig5"],
        "Figure 5: Mounting translucent 05A (front) and dovetail-notched 05B (back) hides the spindle from 360 deg and captures soft moonlight spill.",
        width_in=6.85,
    )
    add_numbered(doc, "Mount 05A_Moon_Blossoms_Front: ", "Insert 2x 08E short hex pins into the front keel sockets of 02A. Dry-fit 05A straight backward onto the pins, check that the orb spins freely with >= 2.2 mm clearance behind the petals, then glue flush.")
    add_numbered(doc, "Mount 05B_Moon_Blossoms_Back: ", "Insert the final 2x 08E short hex pins into the two rear keel sockets on 02B (positioned cleanly outside the rear dovetail boss at X=-30 and X=+22.5). Dry-fit 05B — verify its arched lower cutout sits neatly right above 02B's rear dovetail boss and that the orb spins cleanly — then glue flush.")
    add_numbered(doc, "Power On & Admire the Passive Glow: ", "Turn on your EmberCore (or click your IR RGB remote) and watch the translucent sapphire moon orb illuminate its lithophane star constellations while casting a soft ethereal ice-blue underglow through both front and back blossom clouds!")

    # STEP 5
    doc.add_page_break()
    add_step_heading(doc, "STEP 5", "In-Place EmberCore Charging & Swappable Stand (09) / Grip (10)")
    add_figure(
        doc, figs["fig6"],
        "Figure 6: Tool-free in-place rear hatch access (twist 01B -30 deg & pull straight out) plus tool-free tapered dovetail stand/grip swap.",
        width_in=6.85,
    )
    add_numbered(doc, "2-Second In-Place Charging / Switching (Zero Disassembly!): ", "Rotate the Moon Orb until the rear hatch (01B) faces straight back (+Y). Grip the hidden rear thumb dimples, twist 01B counter-clockwise 30 deg past the click detent, and pull it straight out through the crescent ring. Twist 01F (or 01G) counter-clockwise 30 deg off 01E's mini-bayonet, lift +4.3 mm, and slide it straight out the Ø56.4 mm opening to charge via USB-C or change puck batteries.")
    add_numbered(doc, "DO NOT GLUE THE REAR DOVETAIL: ", "Slide 09_Trophy_Stand (with the official COSPLAY / DAD 3D Foundry Shield debossed on its flat underside) UP into 02B's tapered 1.6-deg dovetail slot for museum display, OR slide 10_Cosplay_Back_Grip UP for convention floating-catalyst carry.")

    # SECTION 4: FINISHING & TROUBLESHOOTING
    add_section_heading(doc, "4. Optical Print Settings & Troubleshooting Tips")
    add_bullet(doc, "Diffuser Optical Rule (Plate 1 — CRITICAL): ", "Slice Plate 1 with the pre-packed petg_diffuser overrides (4 wall loops, 0% sparse infill, and build-plate-only internal tree supports at 30 deg threshold ONLY on 01A & 01B — zero supports on 01C & 01E). Never add sparse infill inside the 2.20 mm translucent moon shell or infill shadows will show when the EmberCore glows.")
    add_bullet(doc, "Structural Plate 7 Rule (NO SILK PLA!): ", "Because 06_Top_Tiara_Crown moved to Pearl White Plate 4, Plate 7 is 100% hidden/functional hardware — print Plate 7 strictly in PLA Tough, Matte PLA, or PETG (never Silk PLA!) so 08A's upright spindle and 08B's compliant C-clips achieve full layer-bond strength.")
    add_bullet(doc, "Passive-Glow Blossom Clouds (Plate 6): ", "Print 05A and 05B in Translucent Ice-Blue or Natural Frosted White PETG/PLA with low/0% infill (3-4 walls) so spill light from the lower orb diffuses evenly through the petals.")
    add_bullet(doc, "Plate 2 1-Swap Tip: ", "06B_Right_Twin_Stars sits as a separate clickable object on Plate 2. If doing a manual Blue-to-Rose-Gold filament pause at Z = 10.6 mm for 02A/02B, print 06B in its own 8-minute Silk Rose-Gold pass (or assign it directly to Rose Gold in AMS).")
    add_bullet(doc, "Bayonet Twist Break-In: ", "Twist 01B onto 01C 4-5 times before gluing 01C into 01A to burnish any first-layer PETG elephant's foot so the 30-deg twist lock feels silky-smooth.")

    mark_img = KIT_DIR / "Nocturnes_Curtain_Call_Stand_Bottom_Mark.png"
    if mark_img.exists():
        add_figure(
            doc, mark_img,
            "Flat underside of 09_Trophy_Stand featuring the right-reading 30 x 27 mm COSPLAY / DAD 3D Foundry Maker's Mark (0.52 mm 45-deg V-groove, zero supports).",
            width_in=3.3,
        )

    doc.save(str(OUT_DOCX))
    return OUT_DOCX


def main() -> None:
    DIAG_DIR.mkdir(parents=True, exist_ok=True)
    blender = find_blender_exe()
    print("=== Rendering 6 EmberCore Assembly Diagrams (Blender 5.2 Cycles) ===")
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        sc_p = td_p / "render_diags.py"
        cfg_p = td_p / "cfg.json"
        sc_p.write_text(BLENDER_DIAG_SCRIPT, encoding="utf-8")
        cfg_p.write_text(json.dumps({
            "wdir": str(WDIR),
            "out_dir": str(DIAG_DIR),
            "samples": 48,
        }), encoding="utf-8")
        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(blender), "--background", "--python", str(sc_p), "--", str(cfg_p)],
                check=True,
            )

    print("=== Adding 3D-Projected Callout Annotations ===")
    figs = annotate_diagrams(DIAG_DIR)
    for k, p in figs.items():
        print(f"  [{k}] {p}")

    # Clean intermediate raw files
    for raw in list(DIAG_DIR.glob("*_raw.png")) + [DIAG_DIR / "callout_anchors.json"]:
        raw.unlink(missing_ok=True)

    print("=== Generating Updated EmberCore Build Guide .docx ===")
    out = build_docx(figs)
    print(f"SAVED_BUILD_GUIDE_DOCX: {out} ({out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
