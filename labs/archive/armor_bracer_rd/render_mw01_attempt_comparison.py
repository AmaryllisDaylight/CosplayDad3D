#!/usr/bin/env python3
"""
Matched-Angle 1-to-1 Side-by-Side Studio Comparison Renderer (`render_mw01_attempt_comparison.py`)
=================================================================================================
Renders our programmatic MW_01 STL in:
  1. EXACT matched 3/4 pose + neutral matte grey studio clay on pure white (1-to-1 vs Kevin's reference!)
  2. Dead-on Front Matte Grey Clay (on pure white)
  3. Ember-Backlit Forged Dark-Bronze 3/4 Hero (showing clean open LED light pass-through!)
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
    p.add_argument("--stl", required=True)
    p.add_argument("--glow-stl", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--tag", default="v1")
    p.add_argument("--samples", type=int, default=44)
    return p.parse_args(argv)


def setup_scene(samples: int = 44, white_bg: bool = True):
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
    sc.render.resolution_x = 680
    sc.render.resolution_y = 1020
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass

    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_env = nt.nodes.new("ShaderNodeBackground")
    if white_bg:
        bg_cam.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg_cam.inputs["Strength"].default_value = 3.2   # True pure #FFFFFF white under AgX!
        bg_env.inputs["Color"].default_value = (0.72, 0.74, 0.78, 1.0)
        bg_env.inputs["Strength"].default_value = 0.50
    else:
        bg_cam.inputs["Color"].default_value = (0.015, 0.015, 0.020, 1.0)
        bg_cam.inputs["Strength"].default_value = 1.0
        bg_env.inputs["Color"].default_value = (0.04, 0.04, 0.05, 1.0)
        bg_env.inputs["Strength"].default_value = 0.25
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def import_stl(path: str, split_deg: float = 32.0):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.scale = (0.001, 0.001, 0.001)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(split_deg)
    mod.use_edge_angle = True
    return obj


def bounds_center(obj):
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return 0.5 * (mn + mx)


def make_honest_clay():
    mat = bpy.data.materials.new("NeutralMatteClay")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.44
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.014
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.14, 0.145, 0.155, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.48, 0.49, 0.51, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_forged_bronze():
    mat = bpy.data.materials.new("ForgedBronze")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.86
    bsdf.inputs["Roughness"].default_value = 0.34
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.014
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.025, 0.012, 0.014, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (0.16, 0.088, 0.085, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ember_mat():
    mat = bpy.data.materials.new("EmberGlow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.26, 0.01, 1.0)
    em.inputs["Strength"].default_value = 4.2
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def look_at(obj, target: Vector):
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_lights(ctr: Vector, key_e: float = 18.0, rim_e: float = 10.0):
    for nm, loc, en, col in [
        ("Key", ctr + Vector((-0.26, 0.30, 0.22)), key_e, (1.0, 0.98, 0.95)),
        ("Rim", ctr + Vector((0.30, 0.16, 0.10)), rim_e, (0.88, 0.93, 1.0)),
        ("Fill", ctr + Vector((0.05, 0.34, -0.18)), key_e * 0.38, (1.0, 0.96, 0.92)),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.size = 0.26
        ld.energy = en
        ld.color = col
        ob = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        look_at(ob, ctr)


def setup_cam(loc: Vector, target: Vector, lens: float = 68.0, roll_deg: float = 0.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.clip_start = 0.001
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(cam)
    cam.location = loc
    look_at(cam, target)
    if abs(roll_deg) > 1e-4:
        cam.rotation_euler.rotate_axis("Z", math.radians(roll_deg))
    bpy.context.scene.camera = cam
    return cam


def main() -> int:
    args = parse_args()
    od = Path(args.out_dir)
    od.mkdir(parents=True, exist_ok=True)

    # ---- SHOT 1 & 2: Honest Matte Grey Clay on Pure White (Exact Match to Reference!) ----
    setup_scene(samples=args.samples, white_bg=True)
    br = import_stl(args.stl)
    br.data.materials.append(make_honest_clay())
    ctr = bounds_center(br)
    add_lights(ctr, key_e=16.0, rim_e=9.0)

    # Shot 1: Matched Reference 3/4 Pose (uncropped full elbow spire -> wrist cuff!)
    cam = setup_cam(ctr + Vector((0.20, 0.56, 0.04)), ctr, lens=68.0)
    br.rotation_euler = (0.0, math.radians(-12.0), 0.0)
    bpy.context.view_layer.update()
    ctr_t = bounds_center(br)
    cam.location = ctr_t + Vector((0.22, 0.56, 0.03))
    look_at(cam, ctr_t)
    bpy.context.scene.render.filepath = str(od / f"MW01_Prog_Matched34_{args.tag}.png")
    bpy.ops.render.render(write_still=True)

    # Shot 2: Dead-On Front Matte Clay (un-tilted, full uncropped top-to-bottom!)
    br.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    ctr_f = bounds_center(br)
    cam.location = ctr_f + Vector((0.0, 0.59, 0.01))
    look_at(cam, ctr_f)
    bpy.context.scene.render.filepath = str(od / f"MW01_Prog_FrontClay_{args.tag}.png")
    bpy.ops.render.render(write_still=True)

    # ---- SHOT 3: Ember-Backlit Forged Plum-Bronze 3/4 Hero ----
    setup_scene(samples=args.samples, white_bg=False)
    br2 = import_stl(args.stl)
    gl2 = import_stl(args.glow_stl, split_deg=45.0)
    br2.data.materials.append(make_forged_bronze())
    gl2.data.materials.append(make_ember_mat())
    br2.rotation_euler = (0.0, math.radians(-12.0), 0.0)
    gl2.rotation_euler = (0.0, math.radians(-12.0), 0.0)
    bpy.context.view_layer.update()
    ctr_e = bounds_center(br2)
    add_lights(ctr_e, key_e=22.0, rim_e=14.0)
    setup_cam(ctr_e + Vector((0.22, 0.56, 0.03)), ctr_e, lens=68.0)
    bpy.context.scene.render.filepath = str(od / f"MW01_Prog_EmberHero_{args.tag}.png")
    bpy.ops.render.render(write_still=True)

    print("Rendered MW_01 programmatic comparison shots ->", od)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
