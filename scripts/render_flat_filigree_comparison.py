#!/usr/bin/env python3
"""
Headless Blender 5.2 Studio Comparison Renderer for Flat Openwork Filigree STLs
===============================================================================
Usage:
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --python \
      c:/P/CosplayDad3D/scripts/render_flat_filigree_comparison.py -- \
      --stl <path.stl> --concept <concept.jpg> --out-dir <dir> --tag v1
"""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--stl", required=True)
    p.add_argument("--concept", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--tag", default="v1")
    p.add_argument("--samples", type=int, default=48)
    return p.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles(samples: int = 48, res_x: int = 800, res_y: int = 1200) -> None:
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
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0

    # Dark obsidian-slate studio world
    world = bpy.data.worlds.new("StudioWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.008, 0.008, 0.010, 1.0)
        bg.inputs["Strength"].default_value = 0.15


def import_stl(stl_path: str):
    # Blender 5.2 native STL importer (`wm.stl_import`)
    bpy.ops.wm.stl_import(filepath=stl_path)
    obj = bpy.context.active_object
    # Scale mm -> meters cleanly (0.001) so Blender light falloff & camera depth are natural!
    obj.scale = (0.001, 0.001, 0.001)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # Center XY, put bottom on Z=0
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    cx = 0.5 * (min(v.x for v in corners) + max(v.x for v in corners))
    cy = 0.5 * (min(v.y for v in corners) + max(v.y for v in corners))
    zmin = min(v.z for v in corners)
    obj.location = Vector((-cx, -cy, -zmin))
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # Crisp auto-smooth look via weighted/flat-angle edge split or shade_flat?
    # Pure analytical gothic bevels look RAZOR-SHARP with sharp edges above 28 degrees!
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    try:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.split_angle = math.radians(26.0)
        mod.use_edge_angle = True
    except Exception:
        pass
    return obj


def make_forged_bronze_material():
    """Dark hammered plum-bronze forged EmberCore metalwork shader with crisp edge-catch sheen."""
    mat = bpy.data.materials.new("EmberCore_ForgedBronze")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.088, 0.072, 1.0)  # Dark blackened plum-bronze
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    # Subtle forged hammer micro-texture + cavity wear via AO/Pointiness
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 420.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.55

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.00025

    # Dark blackened plum-bronze forged EmberCore metalwork (true Concept #03 dark-forge tone!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.012
    ramp_ao = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ao.color_ramp.elements[0].position = 0.30
    ramp_ao.color_ramp.elements[0].color = (0.009, 0.006, 0.006, 1.0)   # Deep forge-soot shadow
    ramp_ao.color_ramp.elements[1].position = 0.90
    ramp_ao.color_ramp.elements[1].color = (0.068, 0.044, 0.036, 1.0)   # Dark forged iron-bronze arris crests

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.2
    rough_map.inputs["From Max"].default_value = 0.8
    rough_map.inputs["To Min"].default_value = 0.28
    rough_map.inputs["To Max"].default_value = 0.48

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])
    nt.links.new(ramp_ao.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_matte_clay_material():
    """Honest neutral matte resin/clay shader exposing EVERY surface crease and bevel."""
    mat = bpy.data.materials.new("Honest_MatteClay")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.46, 0.47, 0.49, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ember_glow_material():
    """Radiant orange-amber molten ember diffuser glow behind the openwork filigree."""
    mat = bpy.data.materials.new("EmberGlow_Backplate")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 4.8

    # Rich fiery orange-amber radial molten glow concentrated along the vertical Dragon Spine corridor!
    # NOTE: Plane object coords span X=[-0.045..+0.045] m, Y=[-0.070..+0.070] m -> scale by (22, 14) so
    # QUADRATIC_SPHERE maps 1.0 at the center spine -> 0.0 at the outer frame bezel!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (21.0, 12.5, 1.0)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.04, 0.002, 0.000, 1.0)     # Deep dark-forge outer shadow
    e_mid = ramp.color_ramp.elements.new(0.42)
    e_mid.color = (0.85, 0.10, 0.002, 1.0)                             # Deep glowing ember orange
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (1.0, 0.38, 0.015, 1.0)        # Hot furnace amber core along spine!

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_dark_backdrop_material():
    mat = bpy.data.materials.new("DarkSlate_Backdrop")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.002, 0.002, 0.003, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
    return mat


def add_area_light(name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
                   energy: float, size_x: float, size_y: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return ob


def look_at(obj, target: Vector) -> None:
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_comparison_sheet(concept_path: str, img_ember: str, img_clay: str, img_macro: str, out_sheet: str, tag: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    panels = [
        ("2D CONCEPT WINNER (#03)", concept_path),
        (f"3D STL — EMBER BACKLIT ({tag})", img_ember),
        (f"3D STL — HONEST MATTE CLAY ({tag})", img_clay),
        (f"3D STL — 35° RAKING MACRO ({tag})", img_macro),
    ]
    tw, th, pad, bar, hdr = 440, 660, 18, 42, 62
    W = pad + 4 * (tw + pad)
    H = hdr + pad + th + bar + pad
    sheet = Image.new("RGB", (W, H), (16, 16, 20))
    draw = ImageDraw.Draw(sheet)

    try:
        f_hdr = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 26)
        f_lbl = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 18)
    except Exception:
        f_hdr = f_lbl = ImageFont.load_default()

    draw.text((pad, 16), f"EmberCore Programmatic 3D Filigree Verification — #03 Dragon Spine ({tag})", fill=(255, 195, 95), font=f_hdr)

    for idx, (label, path) in enumerate(panels):
        x0 = pad + idx * (tw + pad)
        y0 = hdr + pad
        im = Image.open(path).convert("RGB")
        im.thumbnail((tw, th), Image.Resampling.LANCZOS)
        ox = x0 + (tw - im.width) // 2
        oy = y0 + (th - im.height) // 2
        draw.rectangle([x0 - 2, y0 - 2, x0 + tw + 2, y0 + th + bar + 2], fill=(26, 26, 32), outline=(85, 70, 58), width=2)
        sheet.paste(im, (ox, oy))
        draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + bar], fill=(32, 26, 28))
        draw.text((x0 + 10, y0 + th + 10), label, fill=(255, 215, 135), font=f_lbl)

    sheet.save(out_sheet, quality=93)


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()
    setup_cycles(samples=args.samples, res_x=760, res_y=1140)

    panel = import_stl(args.stl)
    mat_bronze = make_forged_bronze_material()
    mat_clay = make_matte_clay_material()
    mat_ember = make_ember_glow_material()
    mat_dark = make_dark_backdrop_material()

    # Large dark studio backdrop sitting at Z = -0.008 m
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0.0, 0.0, -0.009))
    backdrop = bpy.context.active_object
    backdrop.name = "StudioBackdrop"
    backdrop.data.materials.append(mat_dark)

    # Ember glowing diffuser plane tucked cleanly behind aperture (91 x 141 mm at Z = -0.0035 m)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, -0.0035))
    ember_plane = bpy.context.active_object
    ember_plane.name = "EmberBackplate"
    ember_plane.scale = (0.090, 0.140, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ember_plane.data.materials.append(mat_ember)

    # Crisp 3-point raking studio lighting (tuned for rich dark-forge contrast on forged bronze!)
    add_area_light("Key_RakingTopLeft", (-0.18, 0.16, 0.22), (0, 0, 0), energy=6.5, size_x=0.14, size_y=0.14, color=(1.0, 0.96, 0.90))
    look_at(bpy.data.objects["Key_RakingTopLeft"], Vector((0.0, 0.0, 0.004)))

    add_area_light("Rim_CoolRight", (0.22, -0.10, 0.14), (0, 0, 0), energy=4.5, size_x=0.12, size_y=0.22, color=(0.82, 0.90, 1.0))
    look_at(bpy.data.objects["Rim_CoolRight"], Vector((0.0, 0.0, 0.004)))

    add_area_light("Fill_LowFront", (0.0, -0.24, 0.18), (0, 0, 0), energy=1.2, size_x=0.25, size_y=0.12, color=(1.0, 0.92, 0.85))
    look_at(bpy.data.objects["Fill_LowFront"], Vector((0.0, 0.0, 0.004)))

    # Camera setup
    cam_data = bpy.data.cameras.new("StudioCam")
    cam = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # ---- SHOT 1: Ember-Backlit Forged Dark Bronze (Front Orthographic, matching Concept #03!) ----
    panel.data.materials.clear()
    panel.data.materials.append(mat_bronze)
    ember_plane.hide_render = False
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 0.172
    cam.location = Vector((0.0, 0.0, 0.35))
    cam.rotation_euler = (0.0, 0.0, 0.0)
    out_ember = str(out_dir / f"STL_03_EmberBacklit_{args.tag}.png")
    bpy.context.scene.render.filepath = out_ember
    bpy.ops.render.render(write_still=True)

    # ---- SHOT 2: Honest Matte Grey Clay (Front Orthographic, Ember OFF!) ----
    panel.data.materials.clear()
    panel.data.materials.append(mat_clay)
    ember_plane.hide_render = True
    bpy.data.objects["Key_RakingTopLeft"].data.energy = 10.0
    bpy.data.objects["Rim_CoolRight"].data.energy = 5.0
    bpy.data.objects["Fill_LowFront"].data.energy = 2.0
    out_clay = str(out_dir / f"STL_03_MatteClay_{args.tag}.png")
    bpy.context.scene.render.filepath = out_clay
    bpy.ops.render.render(write_still=True)

    # ---- SHOT 3: Dramatic 38-deg Raking Macro Perspective Close-Up (Forged Bronze + Ember Glow!) ----
    panel.data.materials.clear()
    panel.data.materials.append(mat_bronze)
    ember_plane.hide_render = False
    bpy.data.objects["Key_RakingTopLeft"].data.energy = 8.0
    bpy.data.objects["Rim_CoolRight"].data.energy = 5.0
    bpy.data.objects["Fill_LowFront"].data.energy = 1.5
    cam_data.type = "PERSP"
    cam_data.lens = 75.0
    cam.location = Vector((-0.072, -0.095, 0.118))
    look_at(cam, Vector((0.008, 0.012, 0.003)))
    out_macro = str(out_dir / f"STL_03_RakingMacro_{args.tag}.png")
    bpy.context.scene.render.filepath = out_macro
    bpy.ops.render.render(write_still=True)

    print(f"Rendered 3 studio views ({args.tag}) -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
