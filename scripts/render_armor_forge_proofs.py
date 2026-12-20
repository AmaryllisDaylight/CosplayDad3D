#!/usr/bin/env python3
"""
Headless Blender 5.2 Studio Proof Renderer for All 6 EmberCore Armor Forge Tools
================================================================================
Renders 6 high-clarity diagnostic & hero shots from the real watertight proof STLs:
  1. Proof_01_Lancet_Shield.png        (Tools 1+2: Custom Gothic Lancet + 5-Pt Scallop + Coons Filigree)
  2. Proof_02_Bubble_Cutaway.png       (Tool 3: Y=14mm Cutaway exposing 2-Layer Blown-Bubble Air Gaps!)
  3. Proof_03_Forearm_Cone_2Layer.png  (Tool 4: Tapered Forearm Cone — Armor + Radial-Matched Diffuser)
  4. Proof_04A_Pauldron_Front34.png    (Tool 5: 2-Tier Shingled Curved Pauldron Dome + 3D Beak)
  5. Proof_04B_Pauldron_SideProfile.png(Tool 5: Side Silhouette — Double Curve + Shingle Step + Beak)
  6. Proof_04C_Pauldron_BackRig.png    (Tool 6: Underside Rig — Divider-Locked M3 Bosses + 1" Bridges)
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--stl-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--samples", type=int, default=40)
    return p.parse_args(argv)


def reset_scene(samples: int = 40, res_x: int = 720, res_y: int = 720) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.014, 0.015, 0.019, 1.0)
        bg.inputs["Strength"].default_value = 0.25


def import_stl_mm(filepath: str, split_angle_deg: float = 26.0):
    bpy.ops.wm.stl_import(filepath=filepath)
    obj = bpy.context.active_object
    obj.scale = (0.001, 0.001, 0.001)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_angle = True
    return obj


def bounds_center(objs: list) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return 0.5 * (mn + mx), mx - mn


def make_forged_bronze():
    mat = bpy.data.materials.new("ForgedBronze")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.32
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.012
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.016, 0.010, 0.009, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (0.14, 0.092, 0.072, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_glowing_bubble_petg():
    """Frosted translucent amber-orange PETG shader so bubble domes & trapped air walls pop clearly!"""
    mat = bpy.data.materials.new("BubblePETG")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.42, 0.06, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.32, 0.02, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.65
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_cutaway_petg_contrast():
    """
    Textbook engineering cutaway shader for the 2-layer Blown-Bubble PETG diffuser:
    Uses tight 3.5 mm Ambient Occlusion so the sliced solid cut-walls gleam bright cyan
    while the trapped hollow air caverns inside drop into deep dark cavity contrast!
    """
    mat = bpy.data.materials.new("CutawayCyanPETG")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.24
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.0038
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.008, 0.04, 0.07, 1.0)    # Pitch-deep shadow inside hollow air chambers!
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.28, 0.88, 1.00, 1.0)     # Crisp bright cyan on sliced 0.84mm PETG walls!
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_honest_clay():
    mat = bpy.data.materials.new("HonestClay")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.50, 0.52, 0.55, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    return mat


def make_ember_plane_mat():
    mat = bpy.data.materials.new("EmberGlow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.24, 0.01, 1.0)
    em.inputs["Strength"].default_value = 3.2
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def look_at(obj, target: Vector, up_axis: str = "Y") -> None:
    """Orient camera `-Z` toward `target` with local `+Y` pointing toward world `+Z`."""
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_studio_lights(target: Vector, scale: float = 0.22, key_e: float = 12.0, rim_e: float = 8.0):
    specs = [
        ("Key", target + Vector((-scale, -scale * 0.8, scale * 1.15)), key_e, (1.0, 0.96, 0.90)),
        ("Rim", target + Vector((scale * 1.1, scale * 0.6, scale * 0.75)), rim_e, (0.78, 0.88, 1.0)),
        ("Fill", target + Vector((0.0, -scale * 1.2, -scale * 0.35)), key_e * 0.35, (1.0, 0.90, 0.82)),
    ]
    for nm, loc, en, col in specs:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.size = scale * 0.9
        ld.energy = en
        ld.color = col
        ob = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        look_at(ob, target)


def setup_cam(loc: Vector, target: Vector, lens: float = 65.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.clip_start = 0.001   # CRITICAL for macro close-ups in meters (`1 mm` instead of Blender's `100 mm` default!)
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(cam)
    cam.location = loc
    look_at(cam, target)
    bpy.context.scene.camera = cam
    return cam


def main() -> int:
    args = parse_args()
    sd = Path(args.stl_dir)
    od = Path(args.out_dir)
    od.mkdir(parents=True, exist_ok=True)

    # ---- SHOT 1: Proof 1 — Pointed Gothic Lancet + 5-Point Scalloped Shield (Clipped Inset Glow!) ----
    reset_scene(samples=args.samples, res_x=720, res_y=760)
    sh = import_stl_mm(str(sd / "Proof_01_Gothic_Lancet_Scalloped_Shield_mm.stl"))
    gp = import_stl_mm(str(sd / "Proof_01B_Lancet_GlowBackplate_mm.stl"))
    sh.data.materials.append(make_forged_bronze())
    gp.data.materials.append(make_ember_plane_mat())
    ctr, sz = bounds_center([sh])
    add_studio_lights(ctr, scale=0.22, key_e=12.0, rim_e=8.0)
    setup_cam(ctr + Vector((0.0, -0.025, 0.285)), ctr, lens=62.0)
    bpy.context.scene.render.filepath = str(od / "Proof_01_Lancet_Shield.png")
    bpy.ops.render.render(write_still=True)

    # ---- SHOT 2: Proof 2 — Textbook Macro Cross-Section (`Y = 53.5 mm`, 6 Trapped Hollow Air Caverns!) ----
    reset_scene(samples=args.samples, res_x=720, res_y=760)
    ac = import_stl_mm(str(sd / "Proof_02C_Cutaway_Armor_mm.stl"), split_angle_deg=24.0)
    dc = import_stl_mm(str(sd / "Proof_02D_Cutaway_BubbleDiffuser_mm.stl"), split_angle_deg=28.0)

    # Rich burnished warm bronze (calibrated for close macro lighting — zero white blowout!)
    mat_cut_bronze = bpy.data.materials.new("CutawayBronze")
    mat_cut_bronze.use_nodes = True
    bsdf_b = mat_cut_bronze.node_tree.nodes.get("Principled BSDF")
    bsdf_b.inputs["Base Color"].default_value = (0.34, 0.19, 0.11, 1.0)
    bsdf_b.inputs["Metallic"].default_value = 0.82
    bsdf_b.inputs["Roughness"].default_value = 0.34
    ac.data.materials.append(mat_cut_bronze)
    dc.data.materials.append(make_cutaway_petg_contrast())

    # Glowing warm-orange LED strip bar cleanly visible right beneath the flat back PETG sheet (`Z = -3.4..-2.2 mm`)!
    # Flush with `Y = 53.5 mm` cut face so the full 5-layer cross-section reads like an engineering textbook diagram!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.018, 0.044, -0.0029))
    led_bar = bpy.context.active_object
    led_bar.scale = (0.088, 0.019, 0.0012)
    mat_led = bpy.data.materials.new("CutawayLED")
    mat_led.use_nodes = True
    nt_l = mat_led.node_tree
    nt_l.nodes.clear()
    out_l = nt_l.nodes.new("ShaderNodeOutputMaterial")
    em_l = nt_l.nodes.new("ShaderNodeEmission")
    em_l.inputs["Color"].default_value = (1.0, 0.28, 0.01, 1.0)
    em_l.inputs["Strength"].default_value = 2.6
    nt_l.links.new(em_l.outputs["Emission"], out_l.inputs["Surface"])
    led_bar.data.materials.append(mat_led)

    # Dead-center macro cross-section looking squarely along `-Y` (`up_axis='Z'`!) across `X in [-2 .. +44 mm]`!
    # Exposes the full 5-layer stack dead-center in frame:
    #   [Orange LED Bar] -> [0.84mm Cyan Back Wall] -> [DARK HOLLOW AIR POCKET] -> [0.84mm Cyan Bubble Dome] -> [Bronze Filigree]!
    cut_target = Vector((0.021, 0.0535, 0.0018))
    for nm, loc, en, col, sz_l in [
        ("CutFrontKey", Vector((0.018, 0.145, 0.014)), 1.35, (1.0, 0.98, 0.96), 0.10),
        ("CutTopRake",  Vector((-0.025, 0.085, 0.075)), 1.15, (1.0, 0.93, 0.85), 0.12),
        ("CutRightRim", Vector((0.085, 0.105, 0.022)), 0.75, (0.85, 0.93, 1.0), 0.10),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.size = sz_l
        ld.energy = en
        ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        look_at(lo, cut_target, up_axis="Z")

    # Camera 72 mm in front of `Y = 53.5 mm` cut face (`clip_start = 0.001 m`!), gentle 8-deg elevation ->
    # frames X=[+3 .. +42 mm] (the GIANT 10mm wide x 2.5mm tall Spiral Eye air pocket + 2 adjacent pockets + bronze spine!)
    cut_target = Vector((0.022, 0.0535, 0.0022))
    cam_cut = setup_cam(Vector((0.022, 0.126, 0.0125)), cut_target, lens=86.0)
    bpy.context.scene.render.filepath = str(od / "Proof_02_Bubble_Cutaway.png")
    bpy.ops.render.render(write_still=True)

    # ---- SHOT 3: Proof 3 — Curved Forearm Half-Cone (FULL UNCROPPED TOP-TO-BOTTOM + Left Rim Light!) ----
    reset_scene(samples=args.samples, res_x=720, res_y=760)
    ca = import_stl_mm(str(sd / "Proof_03A_Curved_ForearmCone_Armor_mm.stl"))
    cd = import_stl_mm(str(sd / "Proof_03B_Curved_ForearmCone_Diffuser_mm.stl"), split_angle_deg=40.0)
    ca.data.materials.append(make_forged_bronze())
    cd.data.materials.append(make_glowing_bubble_petg())
    ctr, sz = bounds_center([ca, cd])
    add_studio_lights(ctr, scale=0.30, key_e=16.0, rim_e=12.0)
    # Warm left-side rim light so dark left curved border edge is crisp top-to-bottom!
    ld_l = bpy.data.lights.new("LeftEdgeRim", type="AREA")
    ld_l.size = 0.18
    ld_l.energy = 14.0
    ld_l.color = (1.0, 0.88, 0.72)
    lo_l = bpy.data.objects.new("LeftEdgeRim", ld_l)
    bpy.context.collection.objects.link(lo_l)
    lo_l.location = ctr + Vector((-0.26, 0.12, 0.02))
    look_at(lo_l, ctr)
    # Pulled back 28% so ENTIRE top & bottom edges of tapered forearm bracer sit cleanly inside frame!
    setup_cam(ctr + Vector((0.18, 0.31, 0.06)), ctr, lens=54.0)
    bpy.context.scene.render.filepath = str(od / "Proof_03_Forearm_Cone_2Layer.png")
    bpy.ops.render.render(write_still=True)

    # ---- SHOT 4, 5, 6: Proof 4 — 2-Tier Shingled Curved Pauldron Dome Composite + Hardware Rig ----
    reset_scene(samples=args.samples, res_x=720, res_y=760)
    p4 = import_stl_mm(str(sd / "Proof_04_Shingled_Curved_Pauldron_Composite_mm.stl"))
    p4g = import_stl_mm(str(sd / "Proof_04B_Pauldron_Conformal_GlowDome_mm.stl"))
    mat_b = make_forged_bronze()
    mat_c = make_honest_clay()
    p4.data.materials.append(mat_b)
    p4g.data.materials.append(make_glowing_bubble_petg())
    ctr, sz = bounds_center([p4])
    add_studio_lights(ctr, scale=0.28, key_e=18.0, rim_e=14.0)
    # Dedicated lower-right warm fill so ZERO bronze scrolls get crushed in shadow!
    ld_lr = bpy.data.lights.new("LowerRightFill", type="AREA")
    ld_lr.size = 0.22
    ld_lr.energy = 14.0
    ld_lr.color = (1.0, 0.90, 0.78)
    lo_lr = bpy.data.objects.new("LowerRightFill", ld_lr)
    bpy.context.collection.objects.link(lo_lr)
    lo_lr.location = ctr + Vector((0.20, 0.18, -0.10))
    look_at(lo_lr, ctr)

    # Shot 4A: Front 3/4 Hero (Shingled Tiers + Conformal Curved Glow Dome + 3D Gothic Beak!)
    cam = setup_cam(ctr + Vector((0.11, 0.27, 0.05)), ctr, lens=58.0)
    bpy.context.scene.render.filepath = str(od / "Proof_04A_Pauldron_Front34.png")
    bpy.ops.render.render(write_still=True)

    # Shot 4B: Crisp Side Profile Silhouette (True ~20mm C-Curve Shoulder Camber + Shingle Step + Proud Beak + Sleek Bridge!)
    p4g.hide_render = True
    p4.data.materials.clear()
    p4.data.materials.append(mat_c)
    cam.location = ctr + Vector((0.28, 0.02, 0.00))
    look_at(cam, ctr)
    bpy.context.scene.render.filepath = str(od / "Proof_04B_Pauldron_SideProfile.png")
    bpy.ops.render.render(write_still=True)

    # Shot 4C: Underside / Back Hardware Rig — Balanced Clay Exposure + Infinite Slate-Cyan Sky (ZERO black edge strip, ZERO white blowout!)
    # First lower the front studio lights so matte clay shows crisp dark bores on all 3 M3 bosses & 45-deg bridge chamfers!
    for l_nm in ("Key", "Rim", "Fill", "LowerRightFill"):
        if l_nm in bpy.data.objects:
            bpy.data.objects[l_nm].data.energy *= 0.25

    # Set INFINITE World Sky to clean slate-cyan so EVERY open strap tunnel gleams unmistakably across 100% of frame!
    bg_node = bpy.context.scene.world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs["Color"].default_value = (0.09, 0.34, 0.52, 1.0)
        bg_node.inputs["Strength"].default_value = 0.85

    # Clean directional underside key light giving crisp sculptural clay shading (zero blowout!)
    ld_b = bpy.data.lights.new("BackRigLight", type="AREA")
    ld_b.size = 0.22
    ld_b.energy = 5.5
    lb = bpy.data.objects.new("BackRigLight", ld_b)
    bpy.context.collection.objects.link(lb)
    lb.location = ctr + Vector((-0.14, -0.24, 0.14))
    look_at(lb, ctr, up_axis="Z")

    # Balanced 48-deg underside oblique angle showing ALL 3 M3 bosses + open slate-cyan daylight through Left & Top 1" bridges!
    cam.location = ctr + Vector((0.20, -0.18, -0.02))
    look_at(cam, ctr + Vector((-0.005, 0.0, 0.005)), up_axis="Z")
    bpy.context.scene.render.filepath = str(od / "Proof_04C_Pauldron_BackRig.png")
    bpy.ops.render.render(write_still=True)

    # Also render a mirrored -48-deg grazing inset of the Right-Side 1" Bridge so ALL 3 open tunnels are 100% proven!
    cam.location = ctr + Vector((-0.20, -0.18, -0.02))
    look_at(cam, ctr + Vector((0.005, 0.0, 0.005)), up_axis="Z")
    bpy.context.scene.render.filepath = str(od / "Proof_04D_Pauldron_BackRig_Right.png")
    bpy.ops.render.render(write_still=True)

    print("Rendered all 6 Armor Forge tool proof views ->", od)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
