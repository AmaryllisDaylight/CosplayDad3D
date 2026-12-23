#!/usr/bin/env python3
"""
Headless Blender 5.2 Cycles/OPTIX Multi-Material Collector Studio Renderer
for `Shogun's Moonlit Torii Sakura Bonsai` (`render_bonsai_studio.py`).

Generates:
  1. `Studio_Audit_Sheet.jpg` (2x2):
       - Front 0° Full-Color NO-AMS Hero (exact framing comparable to Target Concept!)
       - Front-3/4 Perspective Hero (reveals cliff depth, stairs, moon backdrop & 3D canopy!)
       - Honest Monochrome Matte Clay Front-3/4 (zero color camouflage — exposes all geometry!)
       - Rear-3/4 Full-Color View (360° sculptural completeness & crescent mounting!)
  2. `Snap_And_Macro_Audit.jpg` (2x2):
       - Torii Shrine, Carved Stairs, Lantern & Cliff-Gripping Roots Macro
       - Botanical Macro (Heart-Notched Sakura Petals, Magenta Buds & Serrated Veined Leaves)
       - Exploded 3-Layer Snap-On Foliage Pod Assembly (Branch Stud -> Leaf C-Clip -> Bud Ring -> Sakura C-Clip)
       - True XZ Boolean Cross-Section Cutaway of Seated Snap-On Pod (proves internal snap engagement!)

Always runs under `acquire_blender_gpu_lock()` from `build_round.py`.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def _inside_blender_main(payload: Dict) -> None:
    import bpy
    import mathutils

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(payload.get("samples", 40))
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3

    # Activate RTX 3090 OPTIX/CUDA cleanly
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                gpu_devs = [d for d in prefs.devices if d.type != "CPU"]
                if gpu_devs:
                    for d in prefs.devices:
                        d.use = (d.type != "CPU")
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        scene.cycles.device = "CPU"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.20

    # ------------------------------------------------------------------
    # Authentic Physical Matte/Satin PLA Filament Materials (ZERO fake bump maps!)
    # ------------------------------------------------------------------
    def _make_mat(name: str, rgba: Tuple[float, float, float, float], metallic: float = 0.0,
                  roughness: float = 0.50, ao_dark: float = 0.55, ao_dist: float = 8.0,
                  subsurf: float = 0.0, emission_strength: float = 0.0,
                  emission_col: Tuple[float, float, float, float] = (1.0, 0.72, 0.30, 1.0),
                  ao_rgba: Optional[Tuple[float, float, float, float]] = None):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if not bsdf:
            return mat
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = ao_rgba if ao_rgba is not None else (rgba[0] * ao_dark, rgba[1] * ao_dark, rgba[2] * ao_dark, 1.0)
        mix.inputs["B"].default_value = rgba
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if subsurf > 0.0 and "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = subsurf
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.9
        if emission_strength > 0.0 and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_col
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        return mat

    MATS = {
        "pot":       _make_mat("Mat_Pot_Obsidian",   (0.115, 0.130, 0.165, 1.0), metallic=0.14, roughness=0.32, ao_dark=0.10, ao_dist=4.5),
        "cliff":     _make_mat("Mat_Cliff_Slate",    (0.32,  0.34,  0.39,  1.0), metallic=0.0,  roughness=0.56, ao_dark=0.25, ao_dist=7.0),
        "moon":      _make_mat("Mat_Moon_Gold",      (0.85,  0.63,  0.27,  1.0), metallic=0.86, roughness=0.24, ao_dark=0.36, ao_dist=10.0),
        "torii_red": _make_mat("Mat_Torii_Red",      (0.82,  0.058, 0.036, 1.0), metallic=0.0,  roughness=0.34, ao_dark=0.44, ao_dist=6.0),
        "torii_blk": _make_mat("Mat_Torii_Black",    (0.052, 0.052, 0.062, 1.0), metallic=0.08, roughness=0.34, ao_dark=0.40, ao_dist=5.0),
        "lantern":   _make_mat("Mat_Lantern_Stone",  (0.54,  0.52,  0.50,  1.0), metallic=0.0,  roughness=0.62, ao_dark=0.40, ao_dist=5.0),
        "trunk":     _make_mat("Mat_Trunk_Espresso", (0.185, 0.104, 0.054, 1.0), metallic=0.0,  roughness=0.50, ao_dark=0.22, ao_dist=7.5),
        "leaf":      _make_mat("Mat_Leaf_Sage",      (0.24,  0.50,  0.31,  1.0), metallic=0.0,  roughness=0.38, ao_dark=0.36, ao_dist=5.5),
        "bud":       _make_mat("Mat_Bud_Magenta",    (0.84,  0.14,  0.36,  1.0), metallic=0.0,  roughness=0.30, ao_dark=0.40, ao_dist=4.5),
        # Luminous warm cherry-blossom pink with rich warm rose-pink subsurface petal heart (ZERO muddy grey!)
        "sakura":    _make_mat("Mat_Sakura_Pink",    (1.00,  0.72,  0.82,  1.0), metallic=0.0,  roughness=0.34, ao_dist=4.2, subsurf=0.18,
                               ao_rgba=(0.74, 0.20, 0.36, 1.0)),
        "clay":      _make_mat("Mat_Honest_Clay",    (0.46,  0.47,  0.49,  1.0), metallic=0.0,  roughness=0.54, ao_dark=0.26, ao_dist=8.0),
        "glow":      _make_mat("Mat_Lantern_Glow",   (1.0,   0.78,  0.34,  1.0), metallic=0.0,  roughness=0.25, emission_strength=24.0),
    }

    def _import_stl(path_str: str, name: str, mat_key: str, smooth_deg: float = 38.0, loc=(0.0, 0.0, 0.0)):
        bpy.ops.wm.stl_import(filepath=path_str)
        obj = bpy.context.active_object
        obj.name = name
        obj.location = loc
        for p in obj.data.polygons:
            p.use_smooth = True
        mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(smooth_deg)
        mod.use_edge_sharp = False
        obj.data.materials.clear()
        obj.data.materials.append(MATS[mat_key])
        return obj

    def _clear_mesh_objs(objs: List):
        for o in objs:
            try:
                bpy.data.objects.remove(o, do_unlink=True)
            except Exception:
                pass

    # World backdrop matching Riff D (`#181B20` dark slate studio)
    world = bpy.data.worlds.new("BonsaiWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.022, 0.025, 0.032, 1.0)
    bg.inputs["Strength"].default_value = 0.48

    # Camera setup
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 75.0
    cam_data.clip_start = 0.5
    cam_data.clip_end = 10000.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    # Studio 4-point raking light rig
    lights: Dict[str, Tuple] = {}
    def _add_area(name: str, loc, target, energy: float, sx: float, sy: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.energy = energy
        ld.size = sx
        ld.size_y = sy
        ld.color = color
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (mathutils.Vector(target) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lights[name] = (lo, ld)

    def _set_rig_for_target(center, span: float, light_mult: float = 1.0):
        # Remove old lights
        for lo, _ in list(lights.values()):
            bpy.data.objects.remove(lo, do_unlink=True)
        lights.clear()
        cx, cy, cz = center
        d = span * 2.15
        be = d * d * 3.8 * light_mult
        _add_area("Key",  (cx - d * 0.95, cy - d * 1.05, cz + d * 0.65), center, be * 2.55, span * 0.95, span * 0.95, (1.00, 0.96, 0.91))
        _add_area("Fill", (cx + d * 1.25, cy - d * 0.75, cz + d * 0.25), center, be * 0.85, span * 1.30, span * 1.10, (0.86, 0.92, 1.00))
        _add_area("Rim",  (cx + d * 0.40, cy + d * 1.20, cz + d * 0.70), center, be * 2.15, span * 0.90, span * 0.90, (1.00, 0.91, 0.78))
        _add_area("Top",  (cx,            cy - d * 0.25, cz + d * 1.35), center, be * 0.70, span * 1.15, span * 1.15, (0.97, 0.98, 1.00))

    def _aim_cam(target, az_deg: float, el_deg: float, dist: float, lens: float = 75.0):
        cam_data.lens = lens
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        tx, ty, tz = target
        cam_obj.location = (
            tx + dist * math.cos(el_r) * math.sin(az_r),
            ty - dist * math.cos(el_r) * math.cos(az_r),
            tz + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (mathutils.Vector(target) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    # ==================================================================
    # SCENE A: FULL ASSEMBLED DIORAMA (Studio Audit 4-Panel + 2 Macros!)
    # ==================================================================
    scene_objs = []
    # Subtle matte dark slate tabletop plane at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=1800.0, location=(0.0, 0.0, -0.05))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fl_mat = _make_mat("Mat_Floor", (0.032, 0.036, 0.044, 1.0), metallic=0.02, roughness=0.55, ao_dark=0.5)
    floor.data.materials.append(fl_mat)
    scene_objs.append(floor)

    part_entries: List[Tuple[str, str, str, float]] = payload["assembled_parts"]
    orig_mats = {}
    for p_path, p_name, m_key, s_deg in part_entries:
        o = _import_stl(p_path, p_name, m_key, smooth_deg=s_deg)
        scene_objs.append(o)
        orig_mats[o] = MATS[m_key]

    # Tiny warm glowing ember bead inside the Stone Toro Lantern firebox!
    lx, ly, lz = payload["lantern_glow_pos"]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.35, location=(lx, ly, lz))
    glow_orb = bpy.context.active_object
    glow_orb.name = "LanternEmber"
    glow_orb.data.materials.append(MATS["glow"])
    scene_objs.append(glow_orb)
    orig_mats[glow_orb] = MATS["glow"]

    # Warm point light right inside lantern firebox for authentic warm shrine glow!
    pt_ld = bpy.data.lights.new("LanternWarmPt", type="POINT")
    pt_ld.energy = 1600.0
    pt_ld.color = (1.0, 0.65, 0.22)
    pt_ld.shadow_soft_size = 2.0
    pt_obj = bpy.data.objects.new("LanternWarmPt", pt_ld)
    scene.collection.objects.link(pt_obj)
    pt_obj.location = (lx, ly, lz)

    pw = int(payload.get("panel_w", 900))
    ph = int(payload.get("panel_h", 720))
    scene.render.resolution_x = pw
    scene.render.resolution_y = ph

    diorama_center = (0.0, 0.0, 110.0)
    _set_rig_for_target(diorama_center, span=245.0, light_mult=1.08)
    # Subtle low-front kicker light so dark carved Seigaiha wave panels gleam crisply!
    _add_area("PotFrontKicker", (0.0, -320.0, 38.0), (0.0, -55.0, 24.0), 140000.0, 220.0, 65.0, (0.94, 0.96, 1.0))

    out_dir = Path(payload["out_dir"])

    # Panel A0: Front 0° Full-Color Hero (soaring golden moon + full pot framed cleanly!)
    _aim_cam((0.0, 0.0, 112.0), az_deg=0.0, el_deg=8.0, dist=618.0, lens=78.0)
    scene.render.filepath = str(out_dir / "_s_front_color.png")
    bpy.ops.render.render(write_still=True)

    # Panel A1: Dynamic 3/4 Perspective Full-Color Hero
    _aim_cam((-2.0, 0.0, 110.0), az_deg=-25.0, el_deg=13.5, dist=618.0, lens=72.0)
    scene.render.filepath = str(out_dir / "_s_3q_color.png")
    bpy.ops.render.render(write_still=True)

    # Panel A3: Rear 3/4 Full-Color View (360° completeness + crescent mounting)
    _aim_cam((0.0, 0.0, 110.0), az_deg=152.0, el_deg=14.5, dist=620.0, lens=72.0)
    scene.render.filepath = str(out_dir / "_s_rear_color.png")
    bpy.ops.render.render(write_still=True)

    # Macro M0: Torii Shrine, Carved Stairs, Lantern & Cliff-Gripping Roots Macro
    _aim_cam((-34.0, -6.0, 86.0), az_deg=-15.0, el_deg=12.0, dist=248.0, lens=80.0)
    scene.render.filepath = str(out_dir / "_m_shrine_macro.png")
    bpy.ops.render.render(write_still=True)

    # Macro M1: Botanical Blossom, Nested Magenta Bud & Serrated Veined Leaf Macro
    _aim_cam((18.0, -4.0, 171.0), az_deg=-15.0, el_deg=26.0, dist=162.0, lens=86.0)
    scene.render.filepath = str(out_dir / "_m_botanical_macro.png")
    bpy.ops.render.render(write_still=True)

    # Panel A2: Honest Monochrome Matte Clay Front-3/4 (ZERO color camouflage!)
    pt_ld.energy = 0.0
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.91, 1.0)
    bg.inputs["Strength"].default_value = 0.62
    fl_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.82, 0.84, 0.87, 1.0)
    for o in orig_mats:
        o.data.materials.clear()
        o.data.materials.append(MATS["clay"])
    _set_rig_for_target(diorama_center, span=245.0, light_mult=0.72)
    _aim_cam((0.0, 0.0, 112.0), az_deg=-18.0, el_deg=10.5, dist=618.0, lens=76.0)
    scene.render.filepath = str(out_dir / "_s_clay.png")
    bpy.ops.render.render(write_still=True)

    # Clean up Scene A before rendering Snap-On Mechanics & Cutaway Scene B!
    _clear_mesh_objs(scene_objs)
    bpy.data.objects.remove(pt_obj, do_unlink=True)

    # ==================================================================
    # SCENE B: EXPLODED 3-LAYER SNAP-ON POD & TRUE BOOLEAN CUTAWAY PROOF
    # ==================================================================
    bg.inputs["Color"].default_value = (0.025, 0.029, 0.038, 1.0)
    bg.inputs["Strength"].default_value = 0.52

    # B1: Exploded 3-Layer Snap-On Foliage Assembly (Branch Stud -> Leaf C-Clip & Top Stud -> Hidden-Truss Bud Crown -> Sakura Bouquet)
    # Plus tilted underside socket showcase copy right alongside so viewer sees the Open-Moat Snap Collet in 3D!
    exp_objs = []
    exp_spec = payload["exploded_parts"]
    for p_path, p_name, m_key, z_off in exp_spec:
        exp_objs.append(_import_stl(p_path, p_name, m_key, smooth_deg=64.0 if m_key in ("sakura", "bud", "leaf") else 36.0, loc=(-14.0, 0.0, z_off)))
    # Add tilted UNDERSIDE-PEEK copies of Leaf Rosette & Sakura Cloud so the Open-Moat Snap Collets face the camera!
    for p_path, p_name, m_key, z_off in exp_spec:
        if m_key == "sakura":
            o_under = _import_stl(p_path, "SakuraUndersidePeek", m_key, smooth_deg=64.0, loc=(35.0, -4.0, 27.0))
            o_under.rotation_euler = (math.radians(-116.0), math.radians(8.0), math.radians(-18.0))
            exp_objs.append(o_under)
        elif m_key == "leaf":
            o_l_under = _import_stl(p_path, "LeafUndersidePeek", m_key, smooth_deg=62.0, loc=(35.0, -4.0, -2.0))
            o_l_under.rotation_euler = (math.radians(-112.0), math.radians(8.0), math.radians(-16.0))
            exp_objs.append(o_l_under)

    _set_rig_for_target((9.0, 0.0, 18.0), span=116.0, light_mult=1.08)
    _aim_cam((9.0, 0.0, 18.0), az_deg=-18.0, el_deg=14.0, dist=248.0, lens=78.0)
    scene.render.filepath = str(out_dir / "_m_snap_exploded.png")
    bpy.ops.render.render(write_still=True)
    _clear_mesh_objs(exp_objs)

    # B2: True XZ Boolean Cross-Section Cutaway (level 0° view straight into BOTH Flush-Bed 45°-Gothic Snap-Hooks!)
    cut_objs = []
    for p_path, p_name, m_key in payload["cutaway_parts"]:
        cut_objs.append(_import_stl(p_path, p_name, m_key, smooth_deg=22.0, loc=(0.0, 0.0, 0.0)))

    _set_rig_for_target((0.0, 0.0, 9.5), span=76.0, light_mult=1.12)
    _aim_cam((0.0, 0.0, 9.5), az_deg=0.0, el_deg=0.5, dist=144.0, lens=90.0)
    scene.render.filepath = str(out_dir / "_m_snap_cutaway.png")
    bpy.ops.render.render(write_still=True)
    _clear_mesh_objs(cut_objs)


if __name__ == "__main__":
    argv = sys.argv
    if "--" in argv:
        cfg_json = argv[argv.index("--") + 1]
        _inside_blender_main(json.loads(cfg_json))
