#!/usr/bin/env python3
"""
AutoLab V5 — GPU-Locked Targeted Blender Multires Sculpt, `.glb` Export & Weta Studio Render
============================================================================================
Wraps EVERY Blender 5.2 OPTIX process in our Windows kernel-enforced `msvcrt.locking`
lock on `%TEMP%\cd3d_blender_gpu.lock` so concurrent chats never contend for VRAM!

Key V5 Capabilities:
  1. **Targeted Local Sculpting (NEVER Global Voxel Remesh!):**
     - `dwarven_planish`: Local `bmesh.ops.subdivide_edges` strictly on exterior recessed
       cheek & temple pockets (`inner bore 100% FROZEN -> 0.0000 mm³ clash preserved!`),
       sculpts TRUE flat-bottomed Voronoi blacksmith hammer facets bounded by razor-sharp
       marked-sharp polygonal peen ridges (`use_edge_sharp=True`)!
     - `gothic_fair`: Smooth Catmull-Clark tangent fairing strictly on exterior shoulder
       dome & batwing plate faces (eliminates wavy foil ripples under brushed silver steel!).
     - `elven_satin`: Silky exterior cheekbone & nose-bridge fairing (`inner bore & eye
       rims FROZEN!`) for luminous Rivendell champagne-gold surfaces!
  2. **Multi-Material PBR `.glb` Export** (`bpy.ops.export_scene.gltf(export_format='GLB')`):
     Exports real multi-material assemblies (`steel + bronze` on H1, `steel + silver + dark`
     on P1, `satin_gold + antique_filigree` on M1) straight from Blender!
  3. **Weta Workshop Dual-Metal Hero + Honest Uniform Matte Clay + High-Contrast Cutaway Renders!**
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

_LAB = Path(__file__).resolve().parent
if str(_LAB) not in sys.path:
    sys.path.insert(0, str(_LAB))

from cosplaydad.config import find_blender_exe
from gpu_render import blender_gpu_lock


def run_v5_blender_batch(jobs: List[Dict[str, Any]], samples: int = 40) -> None:
    """Execute targeted Multires sculpt + multi-material `.glb` export + OPTIX renders in ONE locked session."""
    samples = min(44, max(20, int(samples)))
    payload = {"jobs": jobs, "samples": samples}
    with tempfile.TemporaryDirectory() as td:
        p_json = Path(td) / "v5_jobs.json"
        p_json.write_text(json.dumps(payload), encoding="utf-8")
        cmd = [
            find_blender_exe(),
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            str(p_json),
        ]
        with blender_gpu_lock():
            t0 = time.time()
            res = subprocess.run(cmd, capture_output=True, text=True)
            dt = time.time() - t0
            if res.returncode != 0:
                print("BLENDER STDOUT:\n", res.stdout[-3000:])
                print("BLENDER STDERR:\n", res.stderr[-3000:])
                raise RuntimeError(f"V5 Blender batch failed (rc={res.returncode})")
            print(f"[V5_GPU_SCULPT+RENDER] Completed {len(jobs)} job(s) @ {samples} spp in {dt:.1f}s", flush=True)


# ==============================================================================
# BLENDER INNER PIPELINE (TARGETED SCULPT + MULTI-MAT SHADERS + GLB + OPTIX)
# ==============================================================================
def _make_pbr_metal(
    bpy,
    name: str,
    col_crevice,
    col_mid,
    col_edge,
    rough_min: float,
    rough_max: float,
    metallic: float = 0.92,
    ao_dist: float = 12.0,
    ao_pow: float = 1.35,
    noise_scale: float = 0.14,
    bump_str: float = 0.05,
    edge_min: float = 0.49,
    edge_max: float = 0.56,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ramp_p = nt.nodes.new("ShaderNodeValToRGB")
    ramp_p.color_ramp.elements[0].position = edge_min
    ramp_p.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_p.color_ramp.elements[1].position = edge_max
    ramp_p.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs["Pointiness"], ramp_p.inputs["Fac"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.68

    # Directional brushed metal micro-grain (kills flat CGI resin/plastic look!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 7.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    brush = nt.nodes.new("ShaderNodeTexNoise")
    brush.inputs["Scale"].default_value = noise_scale * 2.2
    brush.inputs["Detail"].default_value = 8.0
    brush.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], brush.inputs["Vector"])

    # Combine isotropic hammer grain + directional brushed streaks
    mix_tex = nt.nodes.new("ShaderNodeMix")
    mix_tex.data_type = "FLOAT"
    mix_tex.inputs["Factor"].default_value = 0.45
    nt.links.new(noise.outputs["Fac"], mix_tex.inputs["A"])
    nt.links.new(brush.outputs["Fac"], mix_tex.inputs["B"])

    ao_p = nt.nodes.new("ShaderNodeMath")
    ao_p.operation = "POWER"
    ao_p.inputs[1].default_value = ao_pow
    nt.links.new(ao.outputs["AO"], ao_p.inputs[0])

    mix1 = nt.nodes.new("ShaderNodeMix")
    mix1.data_type = "RGBA"
    mix1.inputs["A"].default_value = col_crevice
    mix1.inputs["B"].default_value = col_mid
    nt.links.new(ao_p.outputs["Value"], mix1.inputs["Factor"])

    mix2 = nt.nodes.new("ShaderNodeMix")
    mix2.data_type = "RGBA"
    mix2.inputs["B"].default_value = col_edge
    nt.links.new(ramp_p.outputs["Color"], mix2.inputs["Factor"])
    nt.links.new(mix1.outputs["Result"], mix2.inputs["A"])
    nt.links.new(mix2.outputs["Result"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.24
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(mix_tex.outputs["Result"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if bump_str > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.35
        nt.links.new(mix_tex.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_material_library(bpy) -> Dict[str, Any]:
    lib: Dict[str, Any] = {}
    # H1 Dual-Metal: Warm Soot-Aged Brushed Forged Iron + Rich Oil-Rubbed Antique Copper-Bronze!
    lib["dwarven_iron"] = _make_pbr_metal(
        bpy, "V5_Dwarven_Forged_Iron",
        col_crevice=(0.032, 0.028, 0.026, 1.0),
        col_mid=(0.25, 0.235, 0.22, 1.0),
        col_edge=(0.70, 0.67, 0.62, 1.0),
        rough_min=0.24, rough_max=0.50, metallic=0.92, ao_dist=13.5, ao_pow=1.40, noise_scale=0.22, bump_str=0.095,
    )
    lib["dwarven_bronze"] = _make_pbr_metal(
        bpy, "V5_Dwarven_Antique_Bronze",
        col_crevice=(0.048, 0.032, 0.018, 1.0),
        col_mid=(0.44, 0.29, 0.16, 1.0),
        col_edge=(0.82, 0.61, 0.35, 1.0),
        rough_min=0.22, rough_max=0.45, metallic=0.91, ao_dist=12.0, ao_pow=1.38, noise_scale=0.22, bump_str=0.085,
    )
    # P1 Cathedral Dual-Metal: Dark Oil-Blackened Forged Cathedral Steel + Warm Pewter-Silver Aged Tracery!
    lib["gothic_plate"] = _make_pbr_metal(
        bpy, "V5_Gothic_Plate_Steel",
        col_crevice=(0.045, 0.046, 0.052, 1.0),
        col_mid=(0.34, 0.35, 0.37, 1.0),
        col_edge=(0.82, 0.83, 0.86, 1.0),
        rough_min=0.24, rough_max=0.48, metallic=0.91, ao_dist=11.0, ao_pow=1.38, noise_scale=0.20, bump_str=0.085,
    )
    lib["gothic_silver_trim"] = _make_pbr_metal(
        bpy, "V5_Gothic_Burnished_Silver",
        col_crevice=(0.085, 0.080, 0.074, 1.0),
        col_mid=(0.68, 0.66, 0.62, 1.0),
        col_edge=(0.98, 0.96, 0.92, 1.0),
        rough_min=0.16, rough_max=0.34, metallic=0.93, ao_dist=8.5, ao_pow=1.25, noise_scale=0.22, bump_str=0.05,
    )
    # M1 Rivendell Dual-Gold: Radiant Brushed Champagne-Gold Face + Rich Oxidized Antique Bronze-Gold Filigree!
    lib["elven_satin_gold"] = _make_pbr_metal(
        bpy, "V5_Elven_Satin_Champagne",
        col_crevice=(0.18, 0.13, 0.07, 1.0),
        col_mid=(0.88, 0.77, 0.54, 1.0),
        col_edge=(1.0, 0.96, 0.82, 1.0),
        rough_min=0.18, rough_max=0.34, metallic=0.89, ao_dist=9.5, ao_pow=1.22, noise_scale=0.24, bump_str=0.045,
    )
    lib["elven_filigree_gold"] = _make_pbr_metal(
        bpy, "V5_Elven_Burnished_Gold",
        col_crevice=(0.10, 0.065, 0.028, 1.0),
        col_mid=(0.74, 0.56, 0.30, 1.0),
        col_edge=(1.0, 0.89, 0.60, 1.0),
        rough_min=0.16, rough_max=0.34, metallic=0.92, ao_dist=9.0, ao_pow=1.32, noise_scale=0.22, bump_str=0.055,
    )

    # Honest Uniform Neutral Matte Grey Studio Clay (exposes EVERY geometric bevel!)
    m_clay = bpy.data.materials.new(name="V5_Matte_Clay")
    m_clay.use_nodes = True
    nt = m_clay.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 14.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.14, 0.15, 0.17, 1.0)
    mix.inputs["B"].default_value = (0.52, 0.53, 0.56, 1.0)
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.58
    lib["clay"] = m_clay

    # Warm Terracotta Studio Mannequin
    m_mann = bpy.data.materials.new(name="V5_Mannequin")
    m_mann.use_nodes = True
    bsdf_m = m_mann.node_tree.nodes.get("Principled BSDF")
    bsdf_m.inputs["Base Color"].default_value = (0.72, 0.41, 0.33, 1.0)
    bsdf_m.inputs["Metallic"].default_value = 0.0
    bsdf_m.inputs["Roughness"].default_value = 0.65
    lib["mannequin"] = m_mann

    # Crisp Cutaway Ice-Cyan Armor Section (bright clear wall vs dark air-gap contrast!)
    m_cut = bpy.data.materials.new(name="V5_Cutaway")
    m_cut.use_nodes = True
    nt_c = m_cut.node_tree
    bsdf_c = nt_c.nodes.get("Principled BSDF")
    ao_c = nt_c.nodes.new("ShaderNodeAmbientOcclusion")
    ao_c.samples = 8
    ao_c.inputs["Distance"].default_value = 12.0
    mix_c = nt_c.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs["A"].default_value = (0.16, 0.40, 0.50, 1.0)
    mix_c.inputs["B"].default_value = (0.64, 0.90, 0.98, 1.0)
    nt_c.links.new(ao_c.outputs["AO"], mix_c.inputs["Factor"])
    nt_c.links.new(mix_c.outputs["Result"], bsdf_c.inputs["Base Color"])
    bsdf_c.inputs["Metallic"].default_value = 0.16
    bsdf_c.inputs["Roughness"].default_value = 0.38
    lib["cutaway_armor"] = m_cut
    return lib


def _apply_targeted_sculpt(bpy, obj, sculpt_cfg: Dict[str, Any]) -> None:
    """
    Surgical Local Blender `bmesh` Multires/Subdiv Sculpting strictly on EXTERIOR
    target regions (NEVER modifies concave inner bore, so `0.0000 mm³` mannequin clash
    is mathematically invariant!).
    """
    import bmesh
    import mathutils
    import numpy as np

    mode = str(sculpt_cfg.get("mode", "none"))
    if mode == "none":
        return

    origin = np.asarray(sculpt_cfg.get("origin", [0.0, 82.0, 82.0]), dtype=np.float64)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    if mode == "dwarven_planish":
        # Select STRICTLY exterior lower cheek plates (upper dome stays 100% SMOOTH brushed steel matching Concept!)
        # Inner bore 100% frozen for `0.0000 mm³` mannequin clash!
        target_faces = []
        for f in bm.faces:
            c = np.array([f.calc_center_median().x, f.calc_center_median().y, f.calc_center_median().z])
            rel = c - origin
            r = max(1e-6, float(np.linalg.norm(rel)))
            n_rad = rel / r
            fn = np.array([f.normal.x, f.normal.y, f.normal.z])
            if float(np.dot(fn, n_rad)) < 0.48:
                continue  # NEVER touch inner bore or cut borders!
            th = abs(math.atan2(rel[0], -rel[1]))
            ph_d = math.degrees(math.atan2(rel[2], max(1e-6, math.hypot(rel[0], rel[1]))))
            in_cheek = (0.42 <= th <= 1.50) and (-42.0 <= ph_d <= -1.0)
            if in_cheek:
                target_faces.append(f)

        if target_faces:
            # Local targeted edge subdivision STRICTLY inside hammered cheek plates (~0.90 mm crisp facet resolution!)
            edges_to_sub = list({e for f in target_faces for e in f.edges if e.calc_length() > 1.5})
            if edges_to_sub:
                bmesh.ops.subdivide_edges(bm, edges=edges_to_sub, cuts=2, use_grid_fill=True)
            bm.verts.ensure_lookup_table()
            bm.edges.ensure_lookup_table()
            bm.faces.ensure_lookup_table()
            bm.normal_update()

            # Fine crisp overlapping hand-planished facets smoothly feathered to cheek bronze borders (ZERO horizontal gash!)
            rng = np.random.default_rng(777)
            n_sites = 1480
            z_s = rng.uniform(-0.88, 0.45, size=n_sites)
            a_s = rng.uniform(-math.pi, math.pi, size=n_sites)
            r_xy = np.sqrt(np.maximum(0.0, 1.0 - z_s * z_s))
            sites_dir = np.column_stack([r_xy * np.sin(a_s), -r_xy * np.cos(a_s), z_s])
            site_amp = rng.uniform(0.84, 1.18, size=n_sites)

            v_cell_id = {}
            for v in bm.verts:
                p = np.array([v.co.x, v.co.y, v.co.z])
                rel = p - origin
                r = max(1e-6, float(np.linalg.norm(rel)))
                u = rel / r
                vn = np.array([v.normal.x, v.normal.y, v.normal.z])
                if float(np.dot(vn, u)) < 0.48:
                    continue
                th = abs(math.atan2(rel[0], -rel[1]))
                ph_d = math.degrees(math.atan2(rel[2], max(1e-6, math.hypot(rel[0], rel[1]))))
                # Wide smooth feathering (`8°` ramp below brow/under-eye) prevents any horizontal crease/gash!
                w_cheek = (
                    min(1.0, max(0.0, (th - 0.44) / 0.10))
                    * min(1.0, max(0.0, (1.48 - th) / 0.12))
                    * min(1.0, max(0.0, (-3.0 - ph_d) / 8.0))
                    * min(1.0, max(0.0, (ph_d + 40.0) / 6.0))
                )
                if w_cheek <= 0.01:
                    continue
                dots = sites_dir @ u
                i0 = int(np.argmax(dots))
                cos_a = max(0.90, float(dots[i0]))
                v_cell_id[v.index] = i0
                d_flat = (1.0 / cos_a) - 1.0
                facet_h = min(1.0, d_flat / 0.0014)
                disp = w_cheek * site_amp[i0] * (1.05 * facet_h - 0.68)
                v.co += mathutils.Vector((u[0] * disp, u[1] * disp, u[2] * disp))

            for e in bm.edges:
                c0 = v_cell_id.get(e.verts[0].index)
                c1 = v_cell_id.get(e.verts[1].index)
                if c0 is not None and c1 is not None and c0 != c1:
                    e.smooth = False

    elif mode in ("gothic_fair", "elven_satin"):
        # Smooth tangent-fairing ONLY on exterior smooth plate skin (inner bore, sharp rims, & micro-boolean edges 100% frozen!)
        smooth_verts = []
        for v in bm.verts:
            p = np.array([v.co.x, v.co.y, v.co.z])
            rel = p - origin
            r = max(1e-6, float(np.linalg.norm(rel)))
            u = rel / r
            vn = np.array([v.normal.x, v.normal.y, v.normal.z])
            if float(np.dot(vn, u)) < 0.62:
                continue
            # Keep sharp borders AND short boolean-seam edges untouched (prevents degenerate foldovers!)
            if any(e.calc_face_angle(0.0) > math.radians(26.0) or e.calc_length() < 0.65 for e in v.link_edges):
                continue
            smooth_verts.append(v)
        if smooth_verts:
            iters = 3 if mode == "gothic_fair" else 2
            for _ in range(iters):
                bmesh.ops.smooth_vert(bm, verts=smooth_verts, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    # Triangulate any n-gons from local edge subdivision so exported STL stays 100% pure-tri 2-manifold!
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _apply_smooth_crease(obj, angle_deg: float = 34.0, use_sharp: bool = True):
    # Preserve `use_edge_sharp` marks created by Voronoi planishing!
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(angle_deg)
    mod.use_edge_sharp = use_sharp


def _run_blender_v5(payload_path: str) -> None:
    import bpy
    import mathutils

    data = json.loads(Path(payload_path).read_text(encoding="utf-8"))
    samples = int(data["samples"])

    for job in data["jobs"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.022
        scene.cycles.max_bounces = 6
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 3
        scene.view_settings.view_transform = "AgX"
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass

        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = (d.type == dev_type or d.type == "CPU")
                if any(d.type == dev_type for d in prefs.devices):
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                pass

        vw, vh = job.get("view_size", [640, 640])
        scene.render.resolution_x = int(vw)
        scene.render.resolution_y = int(vh)
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"

        # Studio world: rich dark charcoal backdrop + controlled glossy softbox bounce
        world = bpy.data.worlds.new("V5StudioWorld")
        scene.world = world
        world.use_nodes = True
        nt_w = world.node_tree
        nt_w.nodes.clear()
        lp = nt_w.nodes.new("ShaderNodeLightPath")
        bg_cam = nt_w.nodes.new("ShaderNodeBackground")
        bg_gloss = nt_w.nodes.new("ShaderNodeBackground")
        bg_gloss.inputs["Color"].default_value = (0.18, 0.20, 0.24, 1.0)
        bg_gloss.inputs["Strength"].default_value = 0.36
        mix_w = nt_w.nodes.new("ShaderNodeMixShader")
        out_w = nt_w.nodes.new("ShaderNodeOutputWorld")
        nt_w.links.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
        nt_w.links.new(bg_gloss.outputs["Background"], mix_w.inputs[1])
        nt_w.links.new(bg_cam.outputs["Background"], mix_w.inputs[2])
        nt_w.links.new(mix_w.outputs["Shader"], out_w.inputs["Surface"])

        mat_lib = _build_material_library(bpy)

        def _imp(path_s: str, name: str):
            bpy.ops.wm.stl_import(filepath=path_s)
            o = bpy.context.selected_objects[0]
            o.name = name
            return o

        # Import multi-material armor parts!
        armor_objs = []
        hero_mats = {}
        for part in job["parts"]:
            o = _imp(part["stl"], part["name"])
            if part.get("sculpt"):
                _apply_targeted_sculpt(bpy, o, part["sculpt"])
                if part.get("sculpt_out_stl"):
                    bpy.ops.object.select_all(action="DESELECT")
                    o.select_set(True)
                    bpy.context.view_layer.objects.active = o
                    bpy.ops.wm.stl_export(filepath=part["sculpt_out_stl"], export_selected_objects=True)
            _apply_smooth_crease(o, float(part.get("crease_deg", 34.0)), use_sharp=True)
            m_hero = mat_lib[part["material"]]
            o.data.materials.clear()
            o.data.materials.append(m_hero)
            armor_objs.append(o)
            hero_mats[o.name] = m_hero

        # Export Multi-Material `.glb` cleanly with GLTF-native PBR materials before loading mannequins!
        if job.get("glb_out"):
            glb_presets = {
                "dwarven_iron": ((0.24, 0.26, 0.29, 1.0), 0.90, 0.34),
                "dwarven_bronze": ((0.60, 0.43, 0.24, 1.0), 0.92, 0.28),
                "gothic_plate": ((0.50, 0.52, 0.56, 1.0), 0.92, 0.28),
                "gothic_silver_trim": ((0.74, 0.76, 0.80, 1.0), 0.95, 0.20),
                "elven_satin_gold": ((0.82, 0.72, 0.50, 1.0), 0.91, 0.22),
                "elven_filigree_gold": ((0.68, 0.52, 0.28, 1.0), 0.93, 0.24),
            }
            for o, part in zip(armor_objs, job["parts"]):
                m_glb = bpy.data.materials.new(name=f"GLB_{part['material']}")
                m_glb.use_nodes = True
                bs = m_glb.node_tree.nodes.get("Principled BSDF")
                col, met, rgh = glb_presets.get(part["material"], ((0.6, 0.6, 0.6, 1.0), 0.9, 0.3))
                bs.inputs["Base Color"].default_value = col
                bs.inputs["Metallic"].default_value = met
                bs.inputs["Roughness"].default_value = rgh
                o.data.materials.clear()
                o.data.materials.append(m_glb)
            bpy.ops.object.select_all(action="DESELECT")
            for o in armor_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = armor_objs[0]
            Path(job["glb_out"]).parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.export_scene.gltf(
                filepath=job["glb_out"],
                export_format="GLB",
                use_selection=True,
                export_apply=True,
            )
            for o in armor_objs:
                o.data.materials.clear()
                o.data.materials.append(hero_mats[o.name])

        cutaway = _imp(job["cutaway_stl"], "Cutaway") if job.get("cutaway_stl") and Path(job["cutaway_stl"]).is_file() else None
        if cutaway:
            _apply_smooth_crease(cutaway, 32.0, use_sharp=False)
            cutaway.data.materials.clear()
            cutaway.data.materials.append(mat_lib["cutaway_armor"])

        mann = _imp(job["mannequin_stl"], "Mannequin") if job.get("mannequin_stl") and Path(job["mannequin_stl"]).is_file() else None
        if mann:
            _apply_smooth_crease(mann, 48.0, use_sharp=False)
            mann.data.materials.clear()
            mann.data.materials.append(mat_lib["mannequin"])

        mann_cut = _imp(job["cutaway_mannequin_stl"], "MannequinCut") if job.get("cutaway_mannequin_stl") and Path(job["cutaway_mannequin_stl"]).is_file() else None
        if mann_cut:
            _apply_smooth_crease(mann_cut, 48.0, use_sharp=False)
            mann_cut.data.materials.clear()
            mann_cut.data.materials.append(mat_lib["mannequin"])

        cx, cy, cz = job["center"]
        extent = float(job["extent"])
        center_v = mathutils.Vector((cx, cy, cz))

        def _add_light(name: str, off, energy: float, size: float, col=(1.0, 1.0, 1.0)):
            ld = bpy.data.lights.new(name=name, type="AREA")
            ld.energy = energy * ((extent / 280.0) ** 2)
            ld.size = size * (extent / 280.0)
            ld.color = col
            lo = bpy.data.objects.new(name, ld)
            bpy.context.collection.objects.link(lo)
            lo.location = center_v + mathutils.Vector(off) * (extent / 280.0)
            lo.rotation_euler = (center_v - lo.location).to_track_quat("-Z", "Y").to_euler()

        # Weta Workshop dramatic raking museum studio lighting + broad beauty-dish reflection softboxes!
        # Rotate rig with piece `front_az` so P1 (front_az=+90°) gets the EXACT same museum key/beauty lighting as H1/M1!
        f_az_rad = math.radians(float(job.get("front_az", 0.0)))
        ca_r, sa_r = math.cos(f_az_rad), math.sin(f_az_rad)
        def _rot_off(off):
            ox, oy, oz = off
            return (ox * ca_r - oy * sa_r, ox * sa_r + oy * ca_r, oz)

        _add_light("KeyWarm", _rot_off((-310, -490, 380)), 395000, 320, (1.0, 0.95, 0.87))
        _add_light("BeautyFront", _rot_off((40, -560, 150)), 210000, 480, (1.0, 0.96, 0.89))
        _add_light("FillCool", _rot_off((470, -340, 190)), 125000, 420, (0.84, 0.91, 1.0))
        _add_light("SideRakeR", _rot_off((540, 80, 240)), 185000, 280, (0.90, 0.94, 1.0))
        _add_light("SideRakeL", _rot_off((-520, 60, 200)), 145000, 310, (1.0, 0.93, 0.84))
        _add_light("TopSpot", _rot_off((0, -90, 620)), 135000, 440, (1.0, 0.98, 0.95))
        _add_light("RimL", _rot_off((-360, 460, 320)), 280000, 240, (1.0, 0.92, 0.80))
        _add_light("RimR", _rot_off((360, 460, 240)), 250000, 240, (0.78, 0.88, 1.0))

        cam_d = bpy.data.cameras.new("Cam")
        cam_d.lens = 74.0
        cam_d.clip_start = 1.0
        cam_d.clip_end = 10000.0
        cam = bpy.data.objects.new("Cam", cam_d)
        bpy.context.collection.objects.link(cam)
        scene.camera = cam

        def _aim(az_deg: float, el_deg: float, dist_mult: float = 2.58):
            az, el = math.radians(az_deg), math.radians(el_deg)
            d = extent * dist_mult
            cam.location = center_v + mathutils.Vector((d * math.cos(el) * math.sin(az), -d * math.cos(el) * math.cos(az), d * math.sin(el)))
            cam.rotation_euler = (center_v - cam.location).to_track_quat("-Z", "Y").to_euler()

        pref = job["out_prefix"]
        f_az = float(job.get("front_az", 0.0))
        h34_az = float(job.get("hero_34_az", -34.0))
        c_az = float(job.get("cutaway_cam_az", -90.0))
        c_el = float(job.get("cutaway_cam_el", 5.0))
        i_az = float(job.get("fit_inner_az", 180.0))
        i_el = float(job.get("fit_inner_el", -24.0))
        d_m = float(job.get("dist_mult", 2.55))

        def _shot(suffix: str, az: float, el: float, use_clay: bool, show_armor: bool, show_cut: bool, show_mann: bool, show_mann_cut: bool, bg_col, gloss_s: float, dm=None):
            for o in armor_objs:
                o.hide_render = not show_armor
                if show_armor:
                    o.data.materials.clear()
                    o.data.materials.append(mat_lib["clay"] if use_clay else hero_mats[o.name])
            if cutaway:
                cutaway.hide_render = not show_cut
            if mann:
                mann.hide_render = not show_mann
            if mann_cut:
                mann_cut.hide_render = not show_mann_cut
            bg_cam.inputs["Color"].default_value = bg_col
            bg_cam.inputs["Strength"].default_value = 1.0
            bg_gloss.inputs["Strength"].default_value = gloss_s
            _aim(az, el, dist_mult=(d_m if dm is None else dm))
            scene.render.filepath = f"{pref}{suffix}"
            bpy.ops.render.render(write_still=True)

        dark_bg = (0.020, 0.024, 0.032, 1.0)
        light_bg = (0.86, 0.87, 0.89, 1.0)
        fit_bg = (0.055, 0.068, 0.088, 1.0)

        _shot("_hero_front.png", f_az, 5.0, False, True, False, False, False, dark_bg, 0.36)
        _shot("_hero_34.png", h34_az, 11.0, False, True, False, False, False, dark_bg, 0.36)
        _shot("_clay_side.png", f_az - 90.0, 6.0, True, True, False, False, False, light_bg, 0.85)
        _shot("_clay_rear.png", f_az + 180.0, 9.0, True, True, False, False, False, light_bg, 0.85)
        if mann:
            _shot("_fit_front.png", h34_az, 10.0, False, True, False, True, False, fit_bg, 0.38, dm=d_m * 1.12)
        if cutaway and (mann_cut or mann):
            use_mc = mann_cut is not None
            _shot("_fit_cutaway.png", c_az, c_el, False, False, True, (not use_mc), use_mc, fit_bg, 0.55, dm=d_m * 1.06)
        _shot("_fit_inner.png", i_az, i_el, True, True, False, False, False, light_bg, 0.85, dm=d_m * 0.96)


if __name__ == "__main__":
    if "--" in sys.argv:
        _run_blender_v5(sys.argv[sys.argv.index("--") + 1])
