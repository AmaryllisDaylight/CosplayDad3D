#!/usr/bin/env python3
"""
Headless Blender 5.2 Cycles Studio Renderer for MW_50AL Cyberpunk Circuit Conduit Bracer (v3)
=============================================================================================
Renders READ-ONLY (never modifies any locked MW_50AL STL!) high-res studio visuals:
  - Seamless voxel-remeshed + smoothed warm-sandstone anatomical forearm + articulated hand mannequin
  - TWO drum-tight 1-inch (25.4 mm) matte jet-black ribbed nylon webbing straps with brushed chrome-gunmetal
    tri-glide buckles physically threaded through all 4 built-in rear strap slots!
  - Shot 1: Hero Top-Side 3/4 Worn View (2400x1800 4:3) — bracer proudly on top of forearm, 1" straps underneath!
  - Shot 2: Rear-Side 3/4 Strap-Threading & Buckles Detail (2400x1800 4:3) — clear view of both 1" straps & buckles!
  - Shot 3: Native Vertical Instagram 4:5 (1440x1800 4:5) — upright side-3/4 showing BOTH face & 1" straps!
  - (Preserves already-verified 04_Variants_StrapSlots_Vs_Clean_4x3.jpg if present unless --all is passed.)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])

    stl_slots = Path(cfg["stl_slots"])
    stl_clean = Path(cfg["stl_clean"])
    out_dir = Path(cfg["out_dir"])
    render_v4 = bool(cfg.get("render_v4", False))
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(cfg.get("samples", 64))
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0

    # Deep obsidian-slate camera background with subtle ambient bounce for lighting
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt_w = world.node_tree
    bg = nt_w.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.075, 1.0)
        bg.inputs[1].default_value = 0.42
    lp = nt_w.nodes.new("ShaderNodeLightPath")
    bg_cam = nt_w.nodes.new("ShaderNodeBackground")
    bg_cam.inputs[0].default_value = (0.012, 0.016, 0.024, 1.0)
    bg_cam.inputs[1].default_value = 1.0
    mix_sh = nt_w.nodes.new("ShaderNodeMixShader")
    out_w = nt_w.nodes.get("World Output")
    nt_w.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt_w.links.new(bg.outputs["Background"], mix_sh.inputs[1])
    nt_w.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt_w.links.new(mix_sh.outputs["Shader"], out_w.inputs["Surface"])

    # ------------------------------------------------------------------
    # Materials
    # ------------------------------------------------------------------
    def make_titanium_pla_mat(name: str = "Titanium_PLA", tint=(0.48, 0.52, 0.60, 1.0)) -> bpy.types.Material:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Metallic"].default_value = 0.55
        bsdf.inputs["Roughness"].default_value = 0.32
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.58
        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 8.0
        gamma_ao = nodes.new("ShaderNodeGamma")
        gamma_ao.inputs["Gamma"].default_value = 1.75
        links.new(ao.outputs["AO"], gamma_ao.inputs["Color"])
        mix_ao = nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.74
        mix_ao.inputs["A"].default_value = tint
        links.new(gamma_ao.outputs["Color"], mix_ao.inputs["B"])
        links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.55
        noise.inputs["Detail"].default_value = 5.0
        links.new(tc.outputs["Object"], noise.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.035
        bump.inputs["Distance"].default_value = 0.12
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    def make_arm_mannequin_mat() -> bpy.types.Material:
        """Warm matte museum sculptor's clay mannequin — crisp contrast against jet-black straps & titanium armor."""
        mat = bpy.data.materials.new("Arm_Mannequin_WarmClay")
        mat.use_nodes = True
        nt = mat.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.64
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.10
        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 16.0
        mix_ao = nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.50
        mix_ao.inputs["A"].default_value = (0.60, 0.50, 0.43, 1.0)
        links.new(ao.outputs["AO"], mix_ao.inputs["B"])
        links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        return mat

    def make_nylon_webbing_mat() -> bpy.types.Material:
        """Rich matte JET-BLACK 1-inch (25.4 mm) ribbed ballistic nylon strap (ZERO white sheen washout!)."""
        mat = bpy.data.materials.new("Nylon_1Inch_JetBlack")
        mat.use_nodes = True
        nt = mat.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.012, 0.014, 0.018, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.68
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.22
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.0

        tc = nodes.new("ShaderNodeTexCoord")
        wave1 = nodes.new("ShaderNodeTexWave")
        wave1.wave_type = "BANDS"
        wave1.bands_direction = "Z"
        wave1.inputs["Scale"].default_value = 7.5
        wave1.inputs["Detail"].default_value = 2.0
        links.new(tc.outputs["Object"], wave1.inputs["Vector"])

        wave2 = nodes.new("ShaderNodeTexWave")
        wave2.wave_type = "BANDS"
        wave2.bands_direction = "X"
        wave2.inputs["Scale"].default_value = 3.5
        links.new(tc.outputs["Object"], wave2.inputs["Vector"])

        math_add = nodes.new("ShaderNodeMath")
        math_add.operation = "MULTIPLY_ADD"
        math_add.inputs[1].default_value = 0.65
        links.new(wave1.outputs["Fac"], math_add.inputs[0])
        links.new(wave2.outputs["Fac"], math_add.inputs[2])

        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.32
        bump.inputs["Distance"].default_value = 0.26
        links.new(math_add.outputs["Value"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    def make_buckle_mat() -> bpy.types.Material:
        mat = bpy.data.materials.new("Tactical_Buckle_ChromeGunmetal")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.58, 0.62, 0.68, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.92
        bsdf.inputs["Roughness"].default_value = 0.20
        return mat

    mat_bracer = make_titanium_pla_mat("Titanium_PLA", (0.48, 0.52, 0.60, 1.0))
    mat_clean = make_titanium_pla_mat("Clean_PLA", (0.44, 0.48, 0.55, 1.0))
    mat_arm = make_arm_mannequin_mat()
    mat_strap = make_nylon_webbing_mat()
    mat_buckle = make_buckle_mat()

    # ------------------------------------------------------------------
    # Import Locked StrapSlots Bracer (READ-ONLY!)
    # ------------------------------------------------------------------
    bpy.ops.wm.stl_import(filepath=str(stl_slots))
    bracer_obj = [o for o in scene.objects if o.type == "MESH"][0]
    bracer_obj.name = "MW50_Bracer_StrapSlots"
    bracer_obj.data.materials.append(mat_bracer)
    for p in bracer_obj.data.polygons:
        p.use_smooth = True

    # ------------------------------------------------------------------
    # Seamless Voxel-Remeshed Anatomical Forearm + Sculpted Hand Mannequin
    # ------------------------------------------------------------------
    def arm_profile(z: float) -> tuple[float, float, float, float]:
        zs = [-52.0, -32.0, -14.0, 0.0, 15.0, 47.0, 90.0, 137.0, 185.0, 225.0, 260.0]
        cys = [2.0, 1.5, 1.0, 0.8, 1.0, 2.0, 2.5, 3.0, 3.0, 3.5, 4.0]
        rxs = [35.0, 32.0, 27.5, 28.5, 30.8, 35.8, 39.8, 43.2, 44.2, 45.0, 45.5]
        rys = [14.5, 16.5, 20.5, 25.5, 29.8, 34.5, 38.0, 41.0, 42.2, 42.8, 43.2]
        return 0.0, float(np.interp(z, zs, cys)), float(np.interp(z, zs, rxs)), float(np.interp(z, zs, rys))

    def build_tube(name: str, pts_rad: list[tuple[float, float, float, float, float]], n_seg: int = 20) -> bpy.types.Object:
        bm = bmesh.new()
        rings = []
        for idx, (x, y, z, r1, r2) in enumerate(pts_rad):
            p = mathutils.Vector((x, y, z))
            if idx == 0:
                t = (mathutils.Vector(pts_rad[1][:3]) - p).normalized()
            elif idx == len(pts_rad) - 1:
                t = (p - mathutils.Vector(pts_rad[-2][:3])).normalized()
            else:
                t = (mathutils.Vector(pts_rad[idx + 1][:3]) - mathutils.Vector(pts_rad[idx - 1][:3])).normalized()
            ref = mathutils.Vector((0.0, 1.0, 0.0))
            if abs(t.dot(ref)) > 0.92:
                ref = mathutils.Vector((1.0, 0.0, 0.0))
            b1 = t.cross(ref).normalized()
            b2 = t.cross(b1).normalized()
            ring = [bm.verts.new(p + b1 * (r1 * math.cos(2 * math.pi * k / n_seg)) + b2 * (r2 * math.sin(2 * math.pi * k / n_seg))) for k in range(n_seg)]
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
        p_end = mathutils.Vector(pts_rad[-1][:3])
        t_end = (p_end - mathutils.Vector(pts_rad[-2][:3])).normalized()
        tip = bm.verts.new(p_end + t_end * (pts_rad[-1][3] * 0.65))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((rings[-1][k], rings[-1][k2], tip))
        p_st = mathutils.Vector(pts_rad[0][:3])
        t_st = (mathutils.Vector(pts_rad[1][:3]) - p_st).normalized()
        base = bm.verts.new(p_st - t_st * (pts_rad[0][3] * 0.55))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((base, rings[0][k2], rings[0][k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        scene.collection.objects.link(obj)
        return obj

    def build_seamless_arm_mannequin() -> bpy.types.Object:
        parts: list[bpy.types.Object] = []
        bm = bmesh.new()
        n_seg = 64
        z_levels = np.linspace(-58.0, 256.0, 66)
        rings = []
        for z in z_levels:
            cx, cy, rx, ry = arm_profile(float(z))
            ring = []
            for k in range(n_seg):
                ang = 2.0 * math.pi * k / n_seg
                ca, sa = math.cos(ang), math.sin(ang)
                if z < -6.0:
                    flat = np.clip((-6.0 - z) / 38.0, 0.0, 1.0)
                    sx = math.copysign(abs(ca) ** (1.0 - 0.30 * flat), ca)
                    sy = math.copysign(abs(sa) ** (1.0 - 0.24 * flat), sa)
                    x, y = cx + rx * sx, cy + ry * sy
                else:
                    muscle = 1.0 + 0.03 * math.sin(2.0 * ang) * np.clip((z - 35.0) / 140.0, 0.0, 1.0)
                    x = cx + rx * ca * muscle
                    y = cy + ry * sa * (1.0 - 0.04 * (sa < 0))
                ring.append(bm.verts.new((x, y, float(z))))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))

        # Clean domed mannequin bust cut at top (Z=256 -> 266) — NO jagged grey sleeve cuff!
        cx_t, cy_t, rx_t, ry_t = arm_profile(256.0)
        prev_r = rings[-1]
        for dz, sc in [(4.0, 0.90), (8.0, 0.65), (10.5, 0.30)]:
            rn = [bm.verts.new((cx_t + rx_t * sc * math.cos(2 * math.pi * k / n_seg), cy_t + ry_t * sc * math.sin(2 * math.pi * k / n_seg), 256.0 + dz)) for k in range(n_seg)]
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm.faces.new((prev_r[k], prev_r[k2], rn[k2], rn[k]))
            prev_r = rn
        top_c = bm.verts.new((cx_t, cy_t, 267.5))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((prev_r[k], prev_r[k2], top_c))

        # Palm knuckle cap
        r_kn = [bm.verts.new((32.5 * math.copysign(abs(math.cos(2 * math.pi * k / n_seg)) ** 0.72, math.cos(2 * math.pi * k / n_seg)), 3.0 + 11.5 * math.sin(2 * math.pi * k / n_seg), -64.0)) for k in range(n_seg)]
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((r_kn[k], r_kn[k2], rings[0][k2], rings[0][k]))
        kn_c = bm.verts.new((0.0, 3.0, -66.5))
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm.faces.new((kn_c, r_kn[k2], r_kn[k]))

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new("Forearm_Base_Mesh")
        bm.to_mesh(me)
        bm.free()
        arm_o = bpy.data.objects.new("Forearm_Mannequin", me)
        scene.collection.objects.link(arm_o)
        parts.append(arm_o)

        # 4 sculpted fingers + naturally blended thumb web
        fingers_spec = [
            ("Finger_Index",  24.5, 60.0, 7.6),
            ("Finger_Middle",  8.0, 66.0, 7.9),
            ("Finger_Ring",   -9.0, 61.0, 7.4),
            ("Finger_Pinky", -24.5, 48.0, 6.4),
        ]
        for fname, fx, flen, frad in fingers_spec:
            pts = [
                (fx, 1.5, -52.0, frad * 1.12, frad * 1.05),
                (fx * 1.01, 4.0, -58.0 - flen * 0.34, frad * 0.94, frad * 0.90),
                (fx * 0.99, 10.5, -58.0 - flen * 0.68, frad * 0.84, frad * 0.80),
                (fx * 0.96, 18.5, -58.0 - flen * 0.96, frad * 0.72, frad * 0.68),
            ]
            parts.append(build_tube(fname, pts, n_seg=18))

        thumb_pts = [
            (16.0, 3.5, -18.0, 14.0, 12.5),
            (28.0, 7.5, -34.0, 12.2, 11.2),
            (37.5, 13.5, -52.0, 9.8, 9.2),
            (40.0, 20.5, -69.0, 8.2, 7.6),
            (37.5, 25.0, -79.0, 7.0, 6.6),
        ]
        parts.append(build_tube("Mannequin_Thumb", thumb_pts, n_seg=20))

        # Join all arm + fingers + thumb into ONE single object and Voxel Remesh + Smooth -> ZERO seams!
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = arm_o
        bpy.ops.object.join()

        rem = arm_o.modifiers.new(name="SeamlessFuse", type="REMESH")
        rem.mode = "VOXEL"
        rem.voxel_size = 1.4
        rem.use_smooth_shade = True
        bpy.ops.object.modifier_apply(modifier=rem.name)

        sm = arm_o.modifiers.new(name="SmoothSculpt", type="SMOOTH")
        sm.factor = 0.55
        sm.iterations = 8
        bpy.ops.object.modifier_apply(modifier=sm.name)

        arm_o.data.materials.append(mat_arm)
        for p in arm_o.data.polygons:
            p.use_smooth = True
        return arm_o

    arm_obj = build_seamless_arm_mannequin()

    # ------------------------------------------------------------------
    # TWO Drum-Tight Jet-Black 1-Inch (25.4 mm) Woven Straps + Chrome-Gunmetal Buckles
    # (Zero Catmull-Rom overshoot waves — taut smooth polyline with rounded corners!)
    # ------------------------------------------------------------------
    strap_objs: list[bpy.types.Object] = []

    def chaikin_smooth(pts_xy: list[tuple[float, float]], iters: int = 3) -> np.ndarray:
        """Corner-cutting Chaikin smoothing — GUARANTEED convex-hull preserving (NEVER overshoots or waves!)."""
        p = np.array(pts_xy, dtype=np.float64)
        for _ in range(iters):
            nxt = [p[0]]
            for i in range(len(p) - 1):
                nxt.append(0.75 * p[i] + 0.25 * p[i + 1])
                nxt.append(0.25 * p[i] + 0.75 * p[i + 1])
            nxt.append(p[-1])
            p = np.array(nxt)
        return p

    def build_taut_ribbon(name: str, pts_xy: list[tuple[float, float]], z_center: float, width_z: float = 25.4, thick: float = 2.2, mat=None) -> bpy.types.Object:
        dense = chaikin_smooth(pts_xy, iters=3)
        normals = []
        for i in range(len(dense)):
            tang = dense[1] - dense[0] if i == 0 else (dense[-1] - dense[-2] if i == len(dense) - 1 else dense[i + 1] - dense[i - 1])
            ln = float(np.hypot(tang[0], tang[1])) + 1e-9
            normals.append((-tang[1] / ln, tang[0] / ln))

        ht, hz = thick * 0.5, width_z * 0.5
        prof = [
            (-ht, -hz * 0.90), (-ht * 0.72, -hz), (ht * 0.72, -hz), (ht, -hz * 0.90),
            (ht, hz * 0.90), (ht * 0.72, hz), (-ht * 0.72, hz), (-ht, hz * 0.90),
        ]
        bm = bmesh.new()
        rings = [[bm.verts.new((px + nx * dn, py + ny * dn, z_center + dz)) for dn, dz in prof] for (px, py), (nx, ny) in zip(dense, normals)]
        np_p = len(prof)
        for i in range(len(rings) - 1):
            for k in range(np_p):
                k2 = (k + 1) % np_p
                bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        scene.collection.objects.link(obj)
        if mat:
            obj.data.materials.append(mat)
        for p in obj.data.polygons:
            p.use_smooth = True
        return obj

    def build_buckle(name: str, cx: float, cy: float, cz: float, width_z: float = 32.0, len_x: float = 25.0, thick_y: float = 4.6) -> bpy.types.Object:
        bm = bmesh.new()
        hx, hz, bar = len_x * 0.5, width_z * 0.5, 3.3
        parts = [
            ((0.0, 0.0, hz - bar * 0.5), (len_x, thick_y, bar)),
            ((0.0, 0.0, -(hz - bar * 0.5)), (len_x, thick_y, bar)),
            ((-(hx - bar * 0.5), 0.0, 0.0), (bar, thick_y, width_z)),
            ((0.0, 0.4, 0.0), (bar * 1.05, thick_y * 0.85, width_z - bar * 1.4)),
            ((hx - bar * 0.5, 0.0, 0.0), (bar, thick_y, width_z)),
        ]
        for (px, py, pz), (sx, sy, sz) in parts:
            m = mathutils.Matrix.Translation((cx + px, cy + py, cz + pz)) @ mathutils.Matrix.Diagonal((sx, sy, sz, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.55, segments=2, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        scene.collection.objects.link(obj)
        obj.data.materials.append(mat_buckle)
        for p in obj.data.polygons:
            p.use_smooth = True
        return obj

    def add_taut_1inch_strap(label: str, z_center: float, x_bar: float, y_bar_in: float, y_bar_out: float) -> None:
        _, cy, rx, ry = arm_profile(z_center)
        y_gap = y_bar_in - 1.7
        # Compute smooth taut convex wrap around the rear of the forearm!
        # Tangent from left slot outer corner (-x_bar-1.5, y_bar_out+1.5) onto rear ellipse (cx=0, cy, rx+1.4, ry+1.4)
        y_top_arm = cy + ry + 1.5
        arc_pts = [
            (-(x_bar + 1.5), y_bar_out + 1.5),
            (-(rx * 0.72), max(y_bar_out + 3.2, cy + (ry + 1.5) * math.sin(math.radians(136.0)))),
            (-(rx * 0.36), cy + (ry + 1.5) * math.sin(math.radians(111.0))),
            (0.0, y_top_arm),
            ((rx * 0.36), cy + (ry + 1.5) * math.sin(math.radians(69.0))),
            ((rx * 0.72), max(y_bar_out + 3.2, cy + (ry + 1.5) * math.sin(math.radians(44.0)))),
            ((x_bar + 1.5), y_bar_out + 1.5),
        ]

        pts_main = [
            (-(x_bar - 4.0), y_gap - 4.5),
            (-(x_bar - 2.1), y_gap - 0.6),
            (-(x_bar + 1.9), y_gap + 0.8),
            (-(x_bar + 2.7), 0.5 * (y_bar_in + y_bar_out) + 0.4),
        ] + arc_pts + [
            ((x_bar + 2.7), 0.5 * (y_bar_in + y_bar_out) + 0.4),
            ((x_bar + 1.9), y_gap + 0.8),
            ((x_bar - 2.1), y_gap - 0.6),
            ((x_bar - 4.0), y_gap - 4.5),
        ]
        strap_objs.append(build_taut_ribbon(f"Strap_1Inch_{label}", pts_main, z_center=z_center, width_z=25.4, thick=2.2, mat=mat_strap))
        strap_objs.append(build_buckle(f"Buckle_1Inch_{label}", cx=0.0, cy=y_top_arm + 1.6, cz=z_center))

    add_taut_1inch_strap("Lower_Wrist", z_center=47.0, x_bar=46.7, y_bar_in=32.0, y_bar_out=36.3)
    add_taut_1inch_strap("Upper_Forearm", z_center=137.0, x_bar=54.7, y_bar_in=33.7, y_bar_out=38.0)

    # ------------------------------------------------------------------
    # Studio SUN Lighting Rig
    # ------------------------------------------------------------------
    def add_sun(name: str, dir_from, energy: float, color=(1.0, 1.0, 1.0), angle_deg: float = 20.0):
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = energy
        ldata.color = color
        ldata.angle = math.radians(angle_deg)
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        scene.collection.objects.link(lobj)
        lobj.location = mathutils.Vector(dir_from)
        lobj.rotation_euler = (-mathutils.Vector(dir_from)).to_track_quat("-Z", "Y").to_euler()
        return lobj

    add_sun("KeySun",     (0.9, -1.2, 1.1),  energy=3.8, color=(1.00, 0.97, 0.93), angle_deg=18.0)
    add_sun("CyanRimSun", (-1.1, 0.3, 0.8),  energy=2.5, color=(0.52, 0.88, 1.00), angle_deg=24.0)
    add_sun("RearFill",   (-0.5, 1.4, 0.7),  energy=3.1, color=(1.00, 0.93, 0.84), angle_deg=28.0)
    add_sun("LowBounce",  (0.4, -0.5, -1.0), energy=1.0, color=(0.82, 0.88, 1.00), angle_deg=40.0)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 75.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 8000.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    def fit_camera_to_objects(objs: list[bpy.types.Object], view_dir_vec, res_x: int, res_y: int, fill_frac: float = 0.80, lens: float = 78.0, shift_xy=(0.0, 0.0)):
        bpy.context.view_layer.update()
        corners = []
        for o in objs:
            if o.hide_render:
                continue
            for c in o.bound_box:
                corners.append(o.matrix_world @ mathutils.Vector(c))
        pts = np.array([[v.x, v.y, v.z] for v in corners], dtype=np.float64)
        center = mathutils.Vector(0.5 * (pts.min(axis=0) + pts.max(axis=0)))

        vdir = mathutils.Vector(view_dir_vec).normalized()
        quat = (-vdir).to_track_quat("-Z", "Y")
        rot_m = quat.to_matrix()
        right = rot_m @ mathutils.Vector((1, 0, 0))
        up = rot_m @ mathutils.Vector((0, 1, 0))
        fwd = rot_m @ mathutils.Vector((0, 0, -1))

        rel = pts - np.array([center.x, center.y, center.z])
        half_w = float(np.max(np.abs(rel @ np.array([right.x, right.y, right.z]))))
        half_h = float(np.max(np.abs(rel @ np.array([up.x, up.y, up.z]))))
        depth_pad = float(np.max(np.abs(rel @ np.array([fwd.x, fwd.y, fwd.z])))) * 0.45

        sensor_w = 36.0
        aspect = res_x / float(res_y)
        fov_x = 2.0 * math.atan(sensor_w / (2.0 * lens))
        fov_y = 2.0 * math.atan((sensor_w / aspect) / (2.0 * lens))

        dist = max(half_w / (math.tan(fov_x * 0.5) * fill_frac), half_h / (math.tan(fov_y * 0.5) * fill_frac)) + depth_pad
        cam_data.lens = lens
        cam_data.shift_x = shift_xy[0]
        cam_data.shift_y = shift_xy[1]
        cam_obj.location = center + vdir * dist
        cam_obj.rotation_euler = quat.to_euler()
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 95

    def render_out(path: Path) -> None:
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print(f"[RENDERED] {path.name} ({scene.render.resolution_x}x{scene.render.resolution_y})", flush=True)

    worn_all = [bracer_obj, arm_obj] + strap_objs
    pivot = bpy.data.objects.new("WornPivot", None)
    scene.collection.objects.link(pivot)
    pivot.location = (0.0, 0.0, 95.0)
    for o in worn_all:
        o.parent = pivot
        o.matrix_parent_inverse = pivot.matrix_world.inverted()

    # Shot 1: Heroic Top-Side 3/4 Worn Pose (4:3 2400x1800)
    # Bracer sits PROUDLY ON TOP of the horizontal-diagonal forearm (wrist/hand extending right-downward,
    # sculpted cyberpunk face angled toward viewer, BOTH jet-black 1-inch straps & chrome buckles clearly visible underneath!)
    # Rotate forearm axis (+Z -> upper-left to lower-right, bracer front -Y -> pointing UP +Z & slightly toward camera -Y!)
    pivot.rotation_euler = (math.radians(-68.0), math.radians(18.0), math.radians(24.0))
    fit_camera_to_objects(worn_all, view_dir_vec=(0.78, -0.76, 0.36), res_x=2400, res_y=1800, fill_frac=0.80, lens=78.0)
    render_out(out_dir / "01_Worn_Hero_FrontSide_1Inch_Straps_4x3.jpg")

    # Shot 2: Rear-Underside 3/4 Strap Threading & Buckles Detail (4:3 2400x1800)
    # Clean diagonal rear-underside view showing BOTH jet-black 1-inch straps threading straight through all 4 slots + chrome buckles!
    pivot.rotation_euler = (math.radians(52.0), math.radians(14.0), math.radians(18.0))
    fit_camera_to_objects(worn_all, view_dir_vec=(-0.62, 0.96, 0.28), res_x=2400, res_y=1800, fill_frac=0.80, lens=78.0)
    render_out(out_dir / "02_Worn_RearSide_StrapSlots_Buckles_4x3.jpg")

    # Shot 3: Native Vertical Instagram 4:5 (1440x1800) — Upright Side-3/4 showing BOTH sculpted face AND jet-black 1" straps + buckles!
    pivot.rotation_euler = (math.radians(6.0), math.radians(-4.0), math.radians(0.0))
    fit_camera_to_objects(worn_all, view_dir_vec=(0.94, 0.22, 0.16), res_x=1440, res_y=1800, fill_frac=0.76, lens=75.0, shift_xy=(0.0, 0.03))
    render_out(out_dir / "03_Worn_IG_Vertical_1Inch_Straps_4x5.jpg")

    if render_v4:
        for o in [arm_obj] + strap_objs:
            o.hide_render = True
        bracer_obj.parent = None
        bracer_obj.matrix_world = mathutils.Matrix.Identity(4)
        before = set(scene.objects)
        bpy.ops.wm.stl_import(filepath=str(stl_clean))
        clean_obj = [o for o in scene.objects if o not in before and o.type == "MESH"][0]
        clean_obj.name = "MW50_Bracer_Clean"
        clean_obj.data.materials.append(mat_clean)
        for p in clean_obj.data.polygons:
            p.use_smooth = True
        bracer_obj.location = (-84.0, 0.0, 0.0)
        bracer_obj.rotation_euler = (0.0, 0.0, math.radians(-124.0))
        clean_obj.location = (84.0, 0.0, 0.0)
        clean_obj.rotation_euler = (0.0, 0.0, math.radians(-58.0))
        fit_camera_to_objects([bracer_obj, clean_obj], view_dir_vec=(0.0, -1.0, 0.22), res_x=2400, res_y=1800, fill_frac=0.74, lens=78.0, shift_xy=(0.0, 0.05))
        render_out(out_dir / "04_Variants_StrapSlots_Vs_Clean_4x3.jpg")


def run_from_host() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from path_config import find_drive_root

    mw50 = find_drive_root() / "04_MakerWorld_Models" / "MW_50AL_Cyberpunk_SciFi_Circuit_Conduit_Bracer"
    out_dir = mw50 / "04_Blender_Working" / "_mw50_mwr_renders"
    cfg = {
        "stl_slots": str(mw50 / "05_Final_STL_Under500k" / "Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_StrapSlots_mm.stl"),
        "stl_clean": str(mw50 / "05_Final_STL_Under500k" / "Cyberpunk_SciFi_Circuit_Conduit_Bracer_Slim2p5mm_Clean_mm.stl"),
        "out_dir": str(out_dir),
        "samples": 64,
        "render_v4": not (out_dir / "04_Variants_StrapSlots_Vs_Clean_4x3.jpg").exists(),
    }
    cmd = [
        str(BLENDER_EXE),
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(cfg),
    ]
    print("Launching Blender 5.2 Cycles renderer (v3 seamless mannequin + jet-black taut 1-inch straps)...")
    res = subprocess.run(cmd, text=True, capture_output=True)
    for ln in res.stdout.splitlines():
        if "[RENDERED]" in ln or "Error" in ln or "Traceback" in ln:
            print(ln)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender failed: {res.returncode}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore
        in_blender = True
    except ImportError:
        in_blender = False
    if in_blender:
        run_inside_blender()
    else:
        run_from_host()
