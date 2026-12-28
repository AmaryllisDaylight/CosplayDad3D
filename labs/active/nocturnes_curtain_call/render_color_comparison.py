#!/usr/bin/env python3
"""
Reference-Matched Color Studio Render & Side-by-Side Comparison Sheet
=====================================================================
Renders our ACTUAL 3D-printable modular STLs (`01_World_Assembly_STLs/`) in
Blender 5.2 Cycles OPTIX using real single-filament Color-By-Part materials
(including the 1-swap Blue -> Champagne Rose-Gold height layer on 02A/02B!),
producing:
  1. `Nocturnes_Curtain_Call_Color_Front_Ortho.png`  (0-deg match to Genshin ref!)
  2. `Nocturnes_Curtain_Call_Color_OnStand_3Q.png`   (3/4 museum trophy stand hero!)
  3. `Nocturnes_Curtain_Call_Ref_vs_CAD_Comparison.jpg` (Reference | Front CAD | 3/4 Stand)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

DRIVE = find_drive_root()
SESS_DIR = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Nocturnes_Curtain_Call"
BP_DIR = SESS_DIR / "00_Blueprint"
KIT_DIR = SESS_DIR / "04_PrintReady_Kit"
WDIR = KIT_DIR / "01_World_Assembly_STLs"

BLENDER_SCRIPT = r'''
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector

cfg = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
wdir = Path(cfg["wdir"])
out_front = Path(cfg["out_front"])
out_stand = Path(cfg["out_stand"])
out_stars = Path(cfg["out_stars"])
out_mark  = Path(cfg["out_mark"])

# Fresh scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type in ("OPTIX", "CUDA"))
scene.cycles.device = "GPU"
scene.cycles.samples = int(cfg.get("samples", 64))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
scene.render.image_settings.file_format = "PNG"

# World backdrop (clean soft dark twilight gradient)
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.045, 0.055, 0.085, 1.0)
bg.inputs["Strength"].default_value = 0.55
wo = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs["Background"], wo.inputs["Surface"])

def srgb_to_lin(h):
    h = h.lstrip("#")
    vals = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals) + (1.0,)

def make_pbr_mat(name, hex_col, metallic=0.0, roughness=0.35, coat=0.25, emission_hex=None, emission_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = srgb_to_lin(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    if emission_hex and emission_str > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = srgb_to_lin(emission_hex)
            bsdf.inputs["Emission Strength"].default_value = emission_str
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

# Special 2-tone filament height-swap material for 02A/02B Core Crescent & Filigree!
# Matches the real Bambu 1-swap print: |Y| <= 10.6 mm (Crescent bed) = Cobalt/Sky Blue,
# |Y| > 10.6 mm (proud Baroque Filigree, Pendant & Twin Stars) = Silk Champagne Rose Gold!
def make_core_2tone_mat():
    m = bpy.data.materials.new("Core_Blue_RoseGold")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # |Y| check (height above Y=0 print plane!)
    abs_y = nt.nodes.new("ShaderNodeMath")
    abs_y.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Y"], abs_y.inputs[0])

    # Also treat bottom pendant (Z < 54) and upper-right stars (X > 36 & Z > 170) as Rose Gold!
    z_low = nt.nodes.new("ShaderNodeMath")
    z_low.operation = "LESS_THAN"
    z_low.inputs[1].default_value = 0.054  # meters! (54 mm)
    nt.links.new(sep.outputs["Z"], z_low.inputs[0])

    x_hi = nt.nodes.new("ShaderNodeMath")
    x_hi.operation = "GREATER_THAN"
    x_hi.inputs[1].default_value = 0.036
    nt.links.new(sep.outputs["X"], x_hi.inputs[0])
    z_hi = nt.nodes.new("ShaderNodeMath")
    z_hi.operation = "GREATER_THAN"
    z_hi.inputs[1].default_value = 0.172
    nt.links.new(sep.outputs["Z"], z_hi.inputs[0])
    star_mask = nt.nodes.new("ShaderNodeMath")
    star_mask.operation = "MULTIPLY"
    nt.links.new(x_hi.outputs["Value"], star_mask.inputs[0])
    nt.links.new(z_hi.outputs["Value"], star_mask.inputs[1])

    # Proud filigree relief threshold (|Y| > 10.5 mm -> 0.0105 m)
    y_hi = nt.nodes.new("ShaderNodeMapRange")
    y_hi.inputs["From Min"].default_value = 0.0101
    y_hi.inputs["From Max"].default_value = 0.0112
    nt.links.new(abs_y.outputs["Value"], y_hi.inputs["Value"])

    # Combine masks: max(y_hi, z_low, star_mask)
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MAXIMUM"
    nt.links.new(y_hi.outputs["Result"], m1.inputs[0])
    nt.links.new(z_low.outputs["Value"], m1.inputs[1])
    m_gold = nt.nodes.new("ShaderNodeMath"); m_gold.operation = "MAXIMUM"
    nt.links.new(m1.outputs["Value"], m_gold.inputs[0])
    nt.links.new(star_mask.outputs["Value"], m_gold.inputs[1])

    # Subtle vertical blue gradient on crescent (deep cobalt bottom -> sky blue top!)
    z_grad = nt.nodes.new("ShaderNodeMapRange")
    z_grad.inputs["From Min"].default_value = 0.075
    z_grad.inputs["From Max"].default_value = 0.185
    nt.links.new(sep.outputs["Z"], z_grad.inputs["Value"])
    mix_blue = nt.nodes.new("ShaderNodeMix")
    mix_blue.data_type = "RGBA"
    mix_blue.inputs["A"].default_value = srgb_to_lin("#1C46A8")  # Deep royal cobalt
    mix_blue.inputs["B"].default_value = srgb_to_lin("#7EC8F2")  # Sky ice blue
    nt.links.new(z_grad.outputs["Result"], mix_blue.inputs["Factor"])

    # Mix Blue vs Champagne Rose Gold
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["B"].default_value = srgb_to_lin("#DFC0A8")  # Silk Champagne Rose Gold
    nt.links.new(m_gold.outputs["Value"], mix_col.inputs["Factor"])
    nt.links.new(mix_blue.outputs["Result"], mix_col.inputs["A"])

    mix_met = nt.nodes.new("ShaderNodeMapRange")
    mix_met.inputs["From Min"].default_value = 0.0
    mix_met.inputs["From Max"].default_value = 1.0
    mix_met.inputs["To Min"].default_value = 0.25
    mix_met.inputs["To Max"].default_value = 0.85
    nt.links.new(m_gold.outputs["Value"], mix_met.inputs["Value"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(mix_met.outputs["Result"], bsdf.inputs["Metallic"])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

# Starry Moon Orb material — Rich Deep Starry Midnight-Indigo / Galaxy Blue (matches Reference 2!)
# Makes the white/ice-blue moon blossoms POP dramatically and eliminates pale baby-blue washout!
def make_orb_mat():
    m = bpy.data.materials.new("Starry_Moon_Orb")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (-0.00108, 0.0, 0.1235)
    nt.links.new(geom.outputs["Position"], sub.inputs[0])
    vlen = nt.nodes.new("ShaderNodeVectorMath"); vlen.operation = "LENGTH"
    nt.links.new(sub.outputs["Vector"], vlen.inputs[0])
    # Engraved orbital groove mask (outer orb R = 43.80 mm; inner shell R = 41.75 mm -> only highlight outer grooves!)
    g_outer = nt.nodes.new("ShaderNodeMapRange")
    g_outer.inputs["From Min"].default_value = 0.04365
    g_outer.inputs["From Max"].default_value = 0.04328
    nt.links.new(vlen.outputs["Value"], g_outer.inputs["Value"])
    g_inner = nt.nodes.new("ShaderNodeMapRange")
    g_inner.inputs["From Min"].default_value = 0.04220
    g_inner.inputs["From Max"].default_value = 0.04280
    nt.links.new(vlen.outputs["Value"], g_inner.inputs["Value"])
    g_mask = nt.nodes.new("ShaderNodeMath"); g_mask.operation = "MULTIPLY"
    nt.links.new(g_outer.outputs["Result"], g_mask.inputs[0])
    nt.links.new(g_inner.outputs["Result"], g_mask.inputs[1])

    # Vertical deep midnight-indigo (top/mid) -> luminous icy moon-blue lower rim (exact Genshin ref!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(sub.outputs["Vector"], sep.inputs["Vector"])
    z_g = nt.nodes.new("ShaderNodeMapRange")
    z_g.inputs["From Min"].default_value = -0.043
    z_g.inputs["From Max"].default_value = +0.025
    nt.links.new(sep.outputs["Z"], z_g.inputs["Value"])

    # Galaxy nebula swirl + sparkling star flecks (simulates Bambu Galaxy Blue / Starlight Twilight PLA!)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 48.0
    noise.inputs["Detail"].default_value = 10.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
    neb = nt.nodes.new("ShaderNodeMix"); neb.data_type = "RGBA"
    neb.inputs["A"].default_value = srgb_to_lin("#13224A")  # Deep Nocturne midnight navy
    neb.inputs["B"].default_value = srgb_to_lin("#2E559B")  # Starry sapphire nebula
    nt.links.new(noise.outputs["Fac"], neb.inputs["Factor"])

    # Star flecks (Voronoi fine bright pinpoint stars!)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 180.0
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])
    star_fleck = nt.nodes.new("ShaderNodeMapRange")
    star_fleck.inputs["From Min"].default_value = 0.08
    star_fleck.inputs["From Max"].default_value = 0.02
    nt.links.new(vor.outputs["Distance"], star_fleck.inputs["Value"])

    # Luminous ice-blue glow near lower hemisphere (matching ref!)
    col_orb = nt.nodes.new("ShaderNodeMix"); col_orb.data_type = "RGBA"
    col_orb.inputs["A"].default_value = srgb_to_lin("#7EC2F2")
    nt.links.new(z_g.outputs["Result"], col_orb.inputs["Factor"])
    nt.links.new(neb.outputs["Result"], col_orb.inputs["B"])

    # Add star flecks + silvery constellation lines
    glint = nt.nodes.new("ShaderNodeMath"); glint.operation = "MAXIMUM"
    nt.links.new(g_mask.outputs["Value"], glint.inputs[0])
    nt.links.new(star_fleck.outputs["Result"], glint.inputs[1])

    final_col = nt.nodes.new("ShaderNodeMix"); final_col.data_type = "RGBA"
    final_col.inputs["B"].default_value = srgb_to_lin("#D8F0FF")
    nt.links.new(glint.outputs["Value"], final_col.inputs["Factor"])
    nt.links.new(col_orb.outputs["Result"], final_col.inputs["A"])

    # Glowing lithophane starlight & internal EmberCore translucency on the 2.05 mm diffuser shell!
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.35
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.18
    nt.links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        em_col = nt.nodes.new("ShaderNodeMix"); em_col.data_type = "RGBA"
        em_col.inputs["A"].default_value = srgb_to_lin("#3888E8")  # Luminous sapphire-cyan internal EmberCore moon glow
        em_col.inputs["B"].default_value = srgb_to_lin("#E4F6FF")  # Bright lithophane constellation lines & stars!
        nt.links.new(glint.outputs["Value"], em_col.inputs["Factor"])
        nt.links.new(em_col.outputs["Result"], bsdf.inputs["Emission Color"])
        em_str = nt.nodes.new("ShaderNodeMapRange")
        em_str.inputs["From Min"].default_value = 0.0
        em_str.inputs["From Max"].default_value = 1.0
        em_str.inputs["To Min"].default_value = 0.55   # Smooth internal EmberCore ambient luminescence
        em_str.inputs["To Max"].default_value = 2.60   # Bright glowing lithophane constellations!
        nt.links.new(glint.outputs["Value"], em_str.inputs["Value"])
        nt.links.new(em_str.outputs["Result"], bsdf.inputs["Emission Strength"])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

mat_orb = make_orb_mat()
mat_core = make_core_2tone_mat()
mat_white = make_pbr_mat("Pearl_White", "#EEF2FA", metallic=0.08, roughness=0.28, coat=0.35)
# Translucent Frosted Ice-Blue Blossom Clouds catching soft passive moonlight spill from the EmberCore orb!
mat_blossom = make_pbr_mat("Ice_Blossom_Glow", "#B8E4FF", metallic=0.02, roughness=0.24, coat=0.45, emission_hex="#86D4FF", emission_str=0.42)
mat_silver = make_pbr_mat("Silk_Silver", "#E2E8F5", metallic=0.88, roughness=0.22, coat=0.30)
mat_rosegold = make_pbr_mat("Silk_Rose_Gold", "#DFC0A8", metallic=0.85, roughness=0.24, coat=0.32)
mat_stand = make_pbr_mat("Matte_Obsidian", "#1E222B", metallic=0.15, roughness=0.42, coat=0.15)
mat_ember = make_pbr_mat("EmberCore_LED_Spool", "#4AD8FF", metallic=0.0, roughness=0.20, coat=0.0, emission_hex="#6CE0FF", emission_str=4.5)

def load_stl(fname, mat, sharp_angle=35.0):
    p = wdir / fname
    bpy.ops.wm.stl_import(filepath=str(p), global_scale=0.001)
    obj = bpy.context.active_object
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    # EdgeSplit preserves crisp flush equatorial/Y=0 joints without artificial dark smooth-shading bands!
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(sharp_angle)
    return obj

objs_prop = [
    load_stl("01A_EmberCore_Orb_Main_World.stl", mat_orb),
    load_stl("01B_EmberCore_Orb_Hatch_World.stl", mat_orb),
    load_stl("01C_Orb_Bayonet_Ring_World.stl", mat_orb),
    load_stl("01E_SouthPole_Bearing_Hub_World.stl", mat_orb),
    load_stl("01F_EmberCore_Helical_Spool_World.stl", mat_ember),
    load_stl("02A_Core_Crescent_Filigree_Front_World.stl", mat_core),
    load_stl("02B_Core_Crescent_Filigree_Back_World.stl", mat_core),
    load_stl("03A_Left_Wing_And_Bow_Front_World.stl", mat_white),
    load_stl("03B_Left_Wing_And_Bow_Back_World.stl", mat_white),
    load_stl("04A_Right_Wing_And_Ribbon_Front_World.stl", mat_white),
    load_stl("04B_Right_Wing_And_Ribbon_Back_World.stl", mat_white),
    load_stl("05A_Moon_Blossoms_Front_World.stl", mat_blossom),
    load_stl("05B_Moon_Blossoms_Back_World.stl", mat_blossom),
    load_stl("06_Top_Tiara_Crown_World.stl", mat_white),
    load_stl("06B_Upper_Right_Twin_Stars_World.stl", mat_rosegold),
    load_stl("08A_Universal_Orb_Spindle_World.stl", mat_silver),
]
# Add twin front/back EmberCore internal glow lights inside the Moon Orb (outside 01F central divider!)
for lname, ly in (("EmberCore_Glow_F", -0.026), ("EmberCore_Glow_B", +0.026)):
    pl_d = bpy.data.lights.new(lname, type="POINT")
    pl_d.energy = 8.0
    pl_d.shadow_soft_size = 0.022
    pl_d.color = (0.45, 0.84, 1.0)
    pl_o = bpy.data.objects.new(lname, pl_d)
    scene.collection.objects.link(pl_o)
    pl_o.location = (-0.00108, ly, 0.1235)
obj_stand = load_stl("09_Celestial_Trophy_Display_Stand_World.stl", mat_stand)

# Studio Softbox 3-Point Lighting
def add_area_light(name, loc, target, energy, size, color=(1,1,1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    direction = Vector(target) - Vector(loc)
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lo

center = (0.0, 0.0, 0.125)
add_area_light("Key",  (-0.38, -0.55, 0.44), center, energy=62.0, size=0.45, color=(1.0, 0.98, 0.95))
add_area_light("Fill", (+0.62, -0.35, 0.26), center, energy=32.0, size=0.60, color=(0.86, 0.93, 1.0))
add_area_light("Rim",  (+0.05, +0.55, 0.48), center, energy=55.0, size=0.45, color=(0.90, 0.96, 1.0))

# Camera 1: Dead-on 0-deg Front Orthographic (Stand Hidden -> pure match to Genshin art!)
obj_stand.hide_render = True
cam_d = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

cam_d.type = "ORTHO"
cam_d.ortho_scale = 0.285
cam.location = (0.0, -0.70, 0.125)
cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
scene.render.filepath = str(out_front)
bpy.ops.render.render(write_still=True)

# Camera 1B: Macro Close-Up of Top 3-Star Tiara & Right Twin Stars (matches user's crop!)
scene.render.resolution_x = 1200
scene.render.resolution_y = 760
cam_d.type = "ORTHO"
cam_d.ortho_scale = 0.135
cam.location = (0.025, -0.70, 0.205)
cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
scene.render.filepath = str(out_stars)
bpy.ops.render.render(write_still=True)

# Camera 2: 3/4 Museum Hero Photograph ON Trophy Stand (with subtle studio tabletop!)
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
obj_stand.hide_render = False
bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0.0, 0.0, -0.025))
floor = bpy.context.active_object
floor.data.materials.append(make_pbr_mat("Studio_Table", "#181C24", metallic=0.05, roughness=0.48, coat=0.1))

cam_d.type = "PERSP"
cam_d.lens = 75.0
cam.location = (-0.20, -0.56, 0.22)
direction = Vector((0.0, 0.0, 0.105)) - Vector(cam.location)
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = str(out_stand)
bpy.ops.render.render(write_still=True)

# Camera 3: Bottom Face of Trophy Stand showing debossed COSPLAY / DAD 3D Maker's Mark!
floor.hide_render = True
for o in objs_prop:
    o.hide_render = True
add_area_light("BotKey",  (-0.18, -0.18, -0.22), (0.0, 0.0, -0.025), energy=22.0, size=0.15, color=(1.0, 0.98, 0.95))
add_area_light("BotFill", (+0.22, +0.12, -0.28), (0.0, 0.0, -0.025), energy=12.0, size=0.22, color=(0.86, 0.93, 1.0))
scene.render.resolution_x = 800
scene.render.resolution_y = 600
cam_d.type = "ORTHO"
cam_d.ortho_scale = 0.155
cam.location = (0.001, 0.0, -0.35)
cam.rotation_euler = (math.radians(180.0), 0.0, 0.0)
scene.render.filepath = str(out_mark)
bpy.ops.render.render(write_still=True)
'''


def main() -> None:
    out_front = KIT_DIR / "Nocturnes_Curtain_Call_Color_Front_Ortho.png"
    out_stand = KIT_DIR / "Nocturnes_Curtain_Call_Color_OnStand_3Q.png"
    out_stars = KIT_DIR / "Nocturnes_Curtain_Call_Stars_Closeup.png"
    out_mark  = KIT_DIR / "Nocturnes_Curtain_Call_Stand_Bottom_Mark.png"
    out_comp  = KIT_DIR / "Nocturnes_Curtain_Call_Ref_vs_CAD_Comparison.jpg"

    blender = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        sc_p = td_p / "render_color.py"
        cfg_p = td_p / "cfg.json"
        sc_p.write_text(BLENDER_SCRIPT, encoding="utf-8")
        cfg_p.write_text(json.dumps({
            "wdir": str(WDIR),
            "out_front": str(out_front),
            "out_stand": str(out_stand),
            "out_stars": str(out_stars),
            "out_mark": str(out_mark),
            "samples": 64,
        }), encoding="utf-8")

        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(blender), "--background", "--python", str(sc_p), "--", str(cfg_p)],
                check=True,
            )

    # Compose crisp 3-panel comparison sheet: [1] Genshin Ref | [2] Actual 3D-Printable Color CAD (0-deg) | [3] On Trophy Stand (3/4)
    ref_p = BP_DIR / "user_ref_2.jpg"
    im_ref = Image.open(ref_p).convert("RGB")
    im_front = Image.open(out_front).convert("RGB")
    im_stand = Image.open(out_stand).convert("RGB")

    tile_h = 900
    def fit_square(im: Image.Image, size: int, bg=(22, 26, 36)) -> Image.Image:
        im_c = im.copy()
        im_c.thumbnail((size, size), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (size, size), bg)
        canvas.paste(im_c, ((size - im_c.width) // 2, (size - im_c.height) // 2))
        return canvas

    t1 = fit_square(im_ref, tile_h, bg=(22, 26, 36))
    t2 = fit_square(im_front, tile_h, bg=(22, 26, 36))
    t3 = fit_square(im_stand, tile_h, bg=(22, 26, 36))

    header_h = 54
    gap = 14
    sheet = Image.new("RGB", (tile_h * 3 + gap * 4, tile_h + header_h + gap * 2), (16, 19, 26))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
    except Exception:
        font = ImageFont.load_default()

    labels = [
        "1. GENSHIN IMPACT REFERENCE (Nocturne's Curtain Call)",
        "2. EMBERCORE GLOW CAD EDITION (0-deg Front)",
        "3. EMBERCORE ON TROPHY STAND (3/4 Studio Hero)",
    ]
    for i, (tile, lbl) in enumerate(zip((t1, t2, t3), labels)):
        x0 = gap + i * (tile_h + gap)
        draw.text((x0 + 12, 14), lbl, fill=(235, 240, 250), font=font)
        sheet.paste(tile, (x0, header_h + gap))

    sheet.save(out_comp, quality=94)
    print("RENDERED_FRONT:", out_front)
    print("RENDERED_STAND:", out_stand)
    print("COMPARISON_SHEET:", out_comp)


if __name__ == "__main__":
    main()
