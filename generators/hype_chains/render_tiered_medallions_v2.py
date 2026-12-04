#!/usr/bin/env python3
r"""
Renders 4 high-detail `4:3` (`2000 x 1500`) MakerWorld Showcase PNGs in Cycles
for the upgraded 6-Layer Rugged Tournament Medallion Customizer
(`HypeChain_All_Styles_Customizer.scad`), 100% trademark-clean:
  1. `15_MW_Medallions_2x2_2Color_vs_4Color.png`          — 2x2 Signature Grid (Shield, Octagon, Oval, Industrial Banner)
  2. `16_MW_Medallions_Trio_Crest_Monogram_And_Sports.png`— Trio w/ Round Monogram Swallowtail Crest ("V / VIPERS")
  3. `17_MW_Medallions_Trio_Full_Kit_With_2Tone_Chains.png`— Trio Hanging From Two-Tone Inner-Accent Chain Links!
  4. `18_MW_Medallions_Angled_3D_Layer_CloseUp.png`       — Angled Close-Up Highlighting 6-Tier PLA Relief & Layer Lines
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")
OUT_DIR = BAIL_DIR / "MakerWorld_Renders"


def run_blender() -> None:
    import bpy
    import bmesh
    from build_pendant_connectors import make_loop_loft
    from build_hustle_link_v2 import apply_bool, make_oct_loft
    from batch_generate_hype_chain_words import clone_obj, make_parallel_stadium_loft
    from render_mvp_and_v1_showcase import build_two_color_pair

    font_path = r"C:\Windows\Fonts\impact.ttf"

    def clear_scene():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return bpy.data.fonts.load(font_path)

    # -------------------------------------------------------------------------
    # Realistic 3D-Printed Matte/Silk PLA Material w/ Micro Layer Lines & Bevel
    # -------------------------------------------------------------------------
    def make_pla_mat(
        nm: str,
        rgba: tuple[float, float, float, float],
        rough: float = 0.31,
        metal: float = 0.08,
        layer_bump: float = 0.055,
    ):
        m = bpy.data.materials.new(nm)
        nt = m.node_tree
        nodes = nt.nodes
        links = nt.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metal
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.52

        tex_coord = nodes.new("ShaderNodeTexCoord")
        wave_z = nodes.new("ShaderNodeTexWave")
        wave_z.wave_type = "BANDS"
        wave_z.bands_direction = "Z"
        wave_z.inputs["Scale"].default_value = 40.0
        wave_z.inputs["Distortion"].default_value = 0.20

        wave_xy = nodes.new("ShaderNodeTexWave")
        wave_xy.wave_type = "BANDS"
        wave_xy.bands_direction = "DIAGONAL"
        wave_xy.inputs["Scale"].default_value = 55.0
        wave_xy.inputs["Distortion"].default_value = 0.12

        mix_val = nodes.new("ShaderNodeMath")
        mix_val.operation = "ADD"

        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = layer_bump
        bump.inputs["Distance"].default_value = 0.10

        bevel = nodes.new("ShaderNodeBevel")
        bevel.samples = 4
        bevel.inputs["Radius"].default_value = 0.24

        links.new(tex_coord.outputs["Object"], wave_z.inputs["Vector"])
        links.new(tex_coord.outputs["Object"], wave_xy.inputs["Vector"])
        links.new(wave_z.outputs["Fac"], mix_val.inputs[0])
        links.new(wave_xy.outputs["Fac"], mix_val.inputs[1])
        links.new(mix_val.outputs["Value"], bump.inputs["Height"])
        links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    # -------------------------------------------------------------------------
    # Exact Analytic 2D Polygon Builders (Zero Self-Intersections at Any Inset!)
    # -------------------------------------------------------------------------
    def ensure_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        area = 0.0
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            area += x0 * y1 - x1 * y0
        return pts if area > 0.0 else list(reversed(pts))

    def round_poly_corners(raw_pts: list[tuple[float, float]], r_c: float, sub_steps: int = 5) -> list[tuple[float, float]]:
        raw = ensure_ccw(raw_pts)
        if r_c <= 0.05:
            return raw
        out = []
        m = len(raw)
        for i in range(m):
            p0, p1, p2 = raw[(i - 1) % m], raw[i], raw[(i + 1) % m]
            v1 = (p0[0] - p1[0], p0[1] - p1[1])
            v2 = (p2[0] - p1[0], p2[1] - p1[1])
            l1, l2 = max(1e-6, math.hypot(*v1)), max(1e-6, math.hypot(*v2))
            rc_eff = min(r_c, 0.35 * l1, 0.35 * l2)
            a = (p1[0] + v1[0] / l1 * rc_eff, p1[1] + v1[1] / l1 * rc_eff)
            b = (p1[0] + v2[0] / l2 * rc_eff, p1[1] + v2[1] / l2 * rc_eff)
            for s in range(sub_steps):
                t = s / max(1, sub_steps - 1)
                u = 1.0 - t
                out.append((u * u * a[0] + 2 * u * t * p1[0] + t * t * b[0], u * u * a[1] + 2 * u * t * p1[1] + t * t * b[1]))
        return out

    def resample_closed_poly(pts: list[tuple[float, float]], n_out: int = 128) -> list[tuple[float, float]]:
        pts = ensure_ccw(pts)
        m = len(pts)
        segs = []
        tot = 0.0
        for i in range(m):
            p0 = pts[i]
            p1 = pts[(i + 1) % m]
            d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            segs.append((tot, d, p0, p1))
            tot += d
        out = []
        for k in range(n_out):
            target = (k / n_out) * tot
            for s0, d, p0, p1 in segs:
                if target <= s0 + d + 1e-9:
                    t = 0.0 if d < 1e-9 else max(0.0, min(1.0, (target - s0) / d))
                    out.append((p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])))
                    break
        return out

    def offset_small(pts: list[tuple[float, float]], d_in: float) -> list[tuple[float, float]]:
        """Safe micro-chamfer offset (`|d_in| <= 1.2 mm` only) toward polygon centroid/normals."""
        if abs(d_in) < 1e-5:
            return list(pts)
        pts = ensure_ccw(pts)
        n = len(pts)
        out = []
        for i in range(n):
            p_prev = pts[(i - 1) % n]
            p_curr = pts[i]
            p_next = pts[(i + 1) % n]
            v1x, v1y = p_curr[0] - p_prev[0], p_curr[1] - p_prev[1]
            v2x, v2y = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
            l1 = max(1e-6, math.hypot(v1x, v1y))
            l2 = max(1e-6, math.hypot(v2x, v2y))
            n1x, n1y = -v1y / l1, v1x / l1
            n2x, n2y = -v2y / l2, v2x / l2
            bx, by = n1x + n2x, n1y + n2y
            bl = math.hypot(bx, by)
            if bl < 1e-5:
                nx, ny, sc = n1x, n1y, 1.0
            else:
                nx, ny = bx / bl, by / bl
                sc = min(1.45, 1.0 / max(0.5, nx * n1x + ny * n1y))
            out.append((p_curr[0] + nx * d_in * sc, p_curr[1] + ny * d_in * sc))
        return out

    def medallion_shape_pts(shape: str, pw: float, ph: float, inset_d: float = 0.0, n_pts: int = 144) -> list[tuple[float, float]]:
        """Analytically parameterized inset (`inset_d >= 0`) so nested rings NEVER twist or cross!"""
        w = max(12.0, pw - 2.0 * inset_d)
        h = max(12.0, ph - 2.0 * inset_d)
        hw, hh = 0.5 * w, 0.5 * h
        if shape == "Shield":
            raw = [
                (0.0, 0.49 * h),
                (-0.485 * w, 0.36 * h),
                (-0.455 * w, -0.10 * h),
                (-0.340 * w, -0.31 * h),
                (0.0, -0.50 * h),
                (0.340 * w, -0.31 * h),
                (0.455 * w, -0.10 * h),
                (0.485 * w, 0.36 * h),
            ]
            return resample_closed_poly(round_poly_corners(raw, max(1.0, 2.8 - 0.06 * inset_d), 5), n_pts)
        elif shape == "Octagon":
            # Exact offset of 45-degree chamfered octagon keeps `ch` shrinking by `inset_d * (2 - sqrt(2))`!
            ch_base = min(0.5 * pw, 0.5 * ph) * 0.44
            ch = max(3.0, ch_base - inset_d * 0.5858)
            raw = [
                (hw, hh - ch),
                (hw - ch, hh),
                (-hw + ch, hh),
                (-hw, hh - ch),
                (-hw, -hh + ch),
                (-hw + ch, -hh),
                (hw - ch, -hh),
                (hw, -hh + ch),
            ]
            return resample_closed_poly(round_poly_corners(raw, 1.4, 4), n_pts)
        elif shape == "Oval":
            return [(hw * math.cos(2.0 * math.pi * k / n_pts), hh * math.sin(2.0 * math.pi * k / n_pts)) for k in range(n_pts)]
        elif shape == "Round":
            r = 0.5 * min(w, h)
            return [(r * math.cos(2.0 * math.pi * k / n_pts), r * math.sin(2.0 * math.pi * k / n_pts)) for k in range(n_pts)]
        else:  # "Banner"
            rc = max(2.5, min(13.0, 0.20 * min(pw, ph)) - inset_d * 0.65)
            pts = []
            corners = [
                (hw - rc, hh - rc, 0.0, 0.5 * math.pi),
                (-hw + rc, hh - rc, 0.5 * math.pi, math.pi),
                (-hw + rc, -hh + rc, math.pi, 1.5 * math.pi),
                (hw - rc, -hh + rc, 1.5 * math.pi, 2.0 * math.pi),
            ]
            for cx, cy, a0, a1 in corners:
                for s in range(16):
                    a = a0 + (a1 - a0) * (s / 15.0)
                    pts.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
            return resample_closed_poly(pts, n_pts)

    def shield_crest_poly(cx: float, cy: float, sw: float, sh: float, inset_d: float = 0.0, n_pts: int = 96) -> list[tuple[float, float]]:
        w = max(8.0, sw - 2.0 * inset_d)
        h = max(8.0, sh - 2.0 * inset_d)
        raw = [
            (cx, cy + 0.50 * h),
            (cx - 0.50 * w, cy + 0.35 * h),
            (cx - 0.46 * w, cy - 0.12 * h),
            (cx - 0.32 * w, cy - 0.33 * h),
            (cx, cy - 0.50 * h),
            (cx + 0.32 * w, cy - 0.33 * h),
            (cx + 0.46 * w, cy - 0.12 * h),
            (cx + 0.50 * w, cy + 0.35 * h),
        ]
        return resample_closed_poly(round_poly_corners(raw, 1.4, 4), n_pts)

    def dogtag_poly(cx: float, cy: float, hw_base: float, hh_base: float, ch_base: float, inset_d: float = 0.0, n_pts: int = 64) -> list[tuple[float, float]]:
        hw = max(4.0, hw_base - inset_d)
        hh = max(3.0, hh_base - inset_d)
        ch = max(1.2, ch_base - inset_d * 0.5858)
        raw = [
            (cx + hw, cy + hh - ch),
            (cx + hw - ch, cy + hh),
            (cx - hw + ch, cy + hh),
            (cx - hw, cy + hh - ch),
            (cx - hw, cy - hh + ch),
            (cx - hw + ch, cy - hh),
            (cx + hw - ch, cy - hh),
            (cx + hw, cy - hh + ch),
        ]
        return resample_closed_poly(round_poly_corners(raw, 0.8, 3), n_pts)

    def arched_plaque_poly(top_y_mid: float, r_arc: float, half_ang_deg: float, half_thick: float, inset_d: float = 0.0, n_pts: int = 96) -> list[tuple[float, float]]:
        cy_arc = top_y_mid - r_arc
        ang_pad_deg = math.degrees(inset_d / max(20.0, r_arc))
        ha = max(4.0, half_ang_deg - ang_pad_deg)
        r_in = r_arc - half_thick + inset_d
        r_out = r_arc + half_thick - inset_d
        raw = []
        for k in range(28):
            a = math.radians(90.0 + ha - 2.0 * ha * (k / 27.0))
            raw.append((r_out * math.cos(a), cy_arc + r_out * math.sin(a)))
        for k in range(28):
            a = math.radians(90.0 - ha + 2.0 * ha * (k / 27.0))
            raw.append((r_in * math.cos(a), cy_arc + r_in * math.sin(a)))
        return resample_closed_poly(raw, n_pts)

    def scroll_banner_poly(bot_y: float, scroll_hw_base: float, bh_base: float, arch_rise: float, inset_d: float = 0.0, n_pts: int = 80) -> list[tuple[float, float]]:
        hw = max(8.0, scroll_hw_base - inset_d)
        hh = max(3.0, 0.5 * bh_base - inset_d)
        raw = []
        for k in range(18):
            u = -1.0 + 2.0 * (k / 17.0)
            raw.append((u * hw, bot_y + hh + arch_rise * (1.0 - u * u)))
        for k in range(18):
            u = 1.0 - 2.0 * (k / 17.0)
            raw.append((u * hw, bot_y - hh + arch_rise * (1.0 - u * u)))
        return resample_closed_poly(raw, n_pts)

    def extrude_poly_2d(name: str, pts_2d: list[tuple[float, float]], z0: float, z1: float, bevel_top: float = 0.0):
        pts_2d = ensure_ccw(pts_2d)
        if bevel_top > 0.01 and (z1 - z0) > bevel_top * 1.4:
            pts_in = offset_small(pts_2d, min(0.85, bevel_top))
            return make_loop_loft(
                name,
                [
                    (z0, pts_2d),
                    (z1 - bevel_top, pts_2d),
                    (z1, pts_in),
                ],
            )
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        vb = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
        vt = [bm.verts.new((x, y, z1)) for (x, y) in pts_2d]
        bm.faces.new(list(reversed(vb)))
        bm.faces.new(vt)
        m = len(pts_2d)
        for i in range(m):
            inext = (i + 1) % m
            bm.faces.new([vb[i], vb[inext], vt[inext], vt[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        return ob

    def extrude_ring_2d(name: str, outer_pts: list[tuple[float, float]], inner_pts: list[tuple[float, float]], z0: float, z1: float, top_chamfer: float = 0.30):
        outer_pts = ensure_ccw(outer_pts)
        inner_pts = ensure_ccw(inner_pts)
        n = len(outer_pts)
        assert len(inner_pts) == n
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()

        tc = min(0.55, top_chamfer)
        if tc > 0.02 and (z1 - z0) > tc * 1.6:
            out_top = offset_small(outer_pts, tc)
            in_top = offset_small(inner_pts, -tc)
            zm = z1 - tc
            vo_b = [bm.verts.new((x, y, z0)) for (x, y) in outer_pts]
            vo_m = [bm.verts.new((x, y, zm)) for (x, y) in outer_pts]
            vo_t = [bm.verts.new((x, y, z1)) for (x, y) in out_top]
            vi_b = [bm.verts.new((x, y, z0)) for (x, y) in inner_pts]
            vi_m = [bm.verts.new((x, y, zm)) for (x, y) in inner_pts]
            vi_t = [bm.verts.new((x, y, z1)) for (x, y) in in_top]
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new([vo_b[j], vo_b[i], vi_b[i], vi_b[j]])
                bm.faces.new([vo_b[i], vo_b[j], vo_m[j], vo_m[i]])
                bm.faces.new([vo_m[i], vo_m[j], vo_t[j], vo_t[i]])
                bm.faces.new([vo_t[i], vo_t[j], vi_t[j], vi_t[i]])
                bm.faces.new([vi_t[i], vi_t[j], vi_m[j], vi_m[i]])
                bm.faces.new([vi_m[i], vi_m[j], vi_b[j], vi_b[i]])
        else:
            vo_b = [bm.verts.new((x, y, z0)) for (x, y) in outer_pts]
            vo_t = [bm.verts.new((x, y, z1)) for (x, y) in outer_pts]
            vi_b = [bm.verts.new((x, y, z0)) for (x, y) in inner_pts]
            vi_t = [bm.verts.new((x, y, z1)) for (x, y) in inner_pts]
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new([vo_b[j], vo_b[i], vi_b[i], vi_b[j]])
                bm.faces.new([vo_b[i], vo_b[j], vo_t[j], vo_t[i]])
                bm.faces.new([vo_t[i], vo_t[j], vi_t[j], vi_t[i]])
                bm.faces.new([vi_t[i], vi_t[j], vi_b[j], vi_b[i]])

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        return ob

    def join_objs_zero_origin(name: str, objs: list):
        """Applies transforms on every part BEFORE joining so origin is guaranteed `(0, 0, 0)`!"""
        objs = [o for o in objs if o is not None]
        if not objs:
            return None
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(objs) > 1:
            bpy.ops.object.join()
        res = bpy.context.active_object
        res.name = name
        return res

    # -------------------------------------------------------------------------
    # Spike-Free 3D Text & Smooth Rounded Offset Shadow/Trim Builder!
    # -------------------------------------------------------------------------
    def make_text_mesh(
        name: str,
        font_obj,
        txt: str,
        sz: float,
        loc_xy: tuple[float, float],
        z0: float,
        z1: float,
        arced: bool = False,
        r_arc: float = 115.0,
        expand_2d: float = 0.0,
        char_space: float = 1.06,
    ):
        """
        Builds crisp 3D text with origin `(0,0,0)`.
        When `expand_2d > 0.05`, uses spike-free radial normal dilation + voxel remesh
        instead of `cu.offset` so Impact corners (`M`, `V`, `N`, `A`) NEVER shoot spikes!
        """
        objs = []
        pad_z = expand_2d if expand_2d > 0.05 else 0.0
        zz0 = z0 - pad_z
        zz1 = z1 + pad_z

        if arced and len(txt) > 2:
            step_deg = math.degrees((sz * 0.62 * char_space) / r_arc)
            span_deg = (len(txt) - 1) * step_deg
            cy_a = loc_xy[1] - r_arc
            for idx, ch in enumerate(txt):
                if ch == " ":
                    continue
                ang = 0.5 * span_deg - idx * step_deg
                ar = math.radians(ang)
                cu = bpy.data.curves.new(f"{name}_{idx}", "FONT")
                cu.body = ch
                cu.font = font_obj
                cu.size = sz
                cu.offset = 0.0
                cu.bevel_depth = 0.0
                cu.align_x = "CENTER"
                cu.align_y = "CENTER"
                cu.extrude = 0.5 * (zz1 - zz0)
                tob = bpy.data.objects.new(f"{name}_{idx}", cu)
                bpy.context.collection.objects.link(tob)
                tob.location = (loc_xy[0] - r_arc * math.sin(ar), cy_a + r_arc * math.cos(ar), 0.5 * (zz0 + zz1))
                tob.rotation_euler = (0.0, 0.0, ar)
                bpy.ops.object.select_all(action="DESELECT")
                tob.select_set(True)
                bpy.context.view_layer.objects.active = tob
                bpy.ops.object.convert(target="MESH")
                bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
                objs.append(bpy.context.active_object)
        else:
            cu = bpy.data.curves.new(name, "FONT")
            cu.body = txt
            cu.font = font_obj
            cu.size = sz
            cu.offset = 0.0
            cu.bevel_depth = 0.0
            cu.align_x = "CENTER"
            cu.align_y = "CENTER"
            cu.space_character = char_space
            cu.extrude = 0.5 * (zz1 - zz0)
            tob = bpy.data.objects.new(name, cu)
            bpy.context.collection.objects.link(tob)
            tob.location = (loc_xy[0], loc_xy[1], 0.5 * (zz0 + zz1))
            bpy.ops.object.select_all(action="DESELECT")
            tob.select_set(True)
            bpy.context.view_layer.objects.active = tob
            bpy.ops.object.convert(target="MESH")
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            objs.append(bpy.context.active_object)

        res = join_objs_zero_origin(name, objs)

        if expand_2d > 0.05:
            # 1. Voxel-remesh base letters into a clean uniform manifold grid
            bpy.ops.object.select_all(action="DESELECT")
            res.select_set(True)
            bpy.context.view_layer.objects.active = res
            rm1 = res.modifiers.new("VoxBase", "REMESH")
            rm1.mode = "VOXEL"
            rm1.voxel_size = 0.35
            bpy.ops.object.modifier_apply(modifier=rm1.name)

            # 2. Smooth slightly so corner normals fan around sharp tips into circular arcs
            sm = res.modifiers.new("SmNorm", "SMOOTH")
            sm.factor = 0.5
            sm.iterations = 3
            bpy.ops.object.modifier_apply(modifier=sm.name)

            # 3. Push XY outward along unit surface normal (`|n_xy| <= 1.0` => ZERO spikes!)
            me = res.data
            for v in me.vertices:
                nx, ny = v.normal.x, v.normal.y
                nl = math.hypot(nx, ny)
                if nl > 0.15:
                    v.co.x += (nx / nl) * expand_2d
                    v.co.y += (ny / nl) * expand_2d
                # Clamp flat top & bottom Z planes cleanly!
                if v.co.z > 0.5 * (z0 + z1):
                    v.co.z = z1
                else:
                    v.co.z = z0
            me.update()

            # 4. Final crisp voxel remesh so expanded outline is 100% smooth & watertight
            rm2 = res.modifiers.new("VoxFinal", "REMESH")
            rm2.mode = "VOXEL"
            rm2.voxel_size = 0.32
            bpy.ops.object.modifier_apply(modifier=rm2.name)

        return res

    # -------------------------------------------------------------------------
    # Special 3D Emblem Builders (10-Facet Star, Stitched Domed Baseball)
    # -------------------------------------------------------------------------
    def make_faceted_3d_star(name: str, cx: float, cy: float, r_out: float, r_in: float, z_base: float, z_edge: float, z_peak: float):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        pts = []
        for i in range(10):
            r = r_out if (i % 2 == 0) else r_in
            a = math.radians(90.0 + i * 36.0)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        vb = [bm.verts.new((x, y, z_base)) for (x, y) in pts]
        ve = [bm.verts.new((x, y, z_edge)) for (x, y) in pts]
        v_center_b = bm.verts.new((cx, cy, z_base))
        v_peak = bm.verts.new((cx, cy, z_peak))
        for i in range(10):
            j = (i + 1) % 10
            bm.faces.new([v_center_b, vb[j], vb[i]])
            bm.faces.new([vb[i], vb[j], ve[j], ve[i]])
            bm.faces.new([ve[i], ve[j], v_peak])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        return ob

    def make_domed_baseball(tag: str, cx: float, cy: float, rad: float, z_floor: float):
        mesh = bpy.data.meshes.new(f"BallDome_{tag}")
        bm = bmesh.new()
        rings = 8
        segs = 64
        r_inner = rad - 2.4
        grid = []
        for ir in range(1, rings + 1):
            fr = ir / rings
            rr = fr * r_inner
            zz = 5.35 + 0.85 * math.cos(0.5 * math.pi * fr)
            row = [bm.verts.new((cx + rr * math.cos(2 * math.pi * k / segs), cy + rr * math.sin(2 * math.pi * k / segs), zz)) for k in range(segs)]
            grid.append(row)
        vc_top = bm.verts.new((cx, cy, 6.20))
        vc_bot = bm.verts.new((cx, cy, z_floor))
        vb_rim = [bm.verts.new((cx + r_inner * math.cos(2 * math.pi * k / segs), cy + r_inner * math.sin(2 * math.pi * k / segs), z_floor)) for k in range(segs)]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new([vc_top, grid[0][k], grid[0][kn]])
            bm.faces.new([vc_bot, vb_rim[kn], vb_rim[k]])
            bm.faces.new([vb_rim[k], vb_rim[kn], grid[-1][kn], grid[-1][k]])
        for ir in range(rings - 1):
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new([grid[ir][k], grid[ir + 1][k], grid[ir + 1][kn], grid[ir][kn]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        dome_ob = bpy.data.objects.new(f"BallDome_{tag}", mesh)
        bpy.context.collection.objects.link(dome_ob)

        c2_parts = []
        p_o1 = [(cx + (rad + 2.2) * math.cos(2 * math.pi * k / 72), cy + (rad + 2.2) * math.sin(2 * math.pi * k / 72)) for k in range(72)]
        p_i1 = [(cx + (rad - 0.6) * math.cos(2 * math.pi * k / 72), cy + (rad - 0.6) * math.sin(2 * math.pi * k / 72)) for k in range(72)]
        c2_parts.append(extrude_ring_2d(f"BallOuterRim_{tag}", p_o1, p_i1, z_floor, 6.30, top_chamfer=0.35))

        r_seam = rad * 0.76
        for sx in (-1.0, 1.0):
            scx = cx + sx * rad * 1.06
            for deg in range(-44, 45, 9):
                ang = math.radians(180.0 - deg if sx > 0 else deg)
                px = scx + r_seam * math.cos(ang)
                py = cy + r_seam * math.sin(ang)
                if math.hypot(px - cx, py - cy) < r_inner - 1.5:
                    nx, ny = math.cos(ang), math.sin(ang)
                    for vs in (-1.0, 1.0):
                        ang_v = math.atan2(ny, nx) + vs * 0.55
                        dx, dy = math.cos(ang_v), math.sin(ang_v)
                        wx, wy = -dy * 0.72, dx * 0.72
                        L = 3.2
                        p_st = [
                            (px - wx, py - wy),
                            (px + dx * L - wx, py + dy * L - wy),
                            (px + dx * L + wx, py + dy * L + wy),
                            (px + wx, py + wy),
                        ]
                        c2_parts.append(extrude_poly_2d(f"St_{tag}", p_st, 5.20, 6.55, bevel_top=0.18))
            seam_pts = []
            for s in range(25):
                deg = -48.0 + 96.0 * (s / 24.0)
                ang = math.radians(180.0 - deg if sx > 0 else deg)
                px, py = scx + r_seam * math.cos(ang), cy + r_seam * math.sin(ang)
                if math.hypot(px - cx, py - cy) < r_inner - 0.4:
                    seam_pts.append((px, py))
            for idx_s in range(len(seam_pts) - 1):
                x0, y0 = seam_pts[idx_s]
                x1, y1 = seam_pts[idx_s + 1]
                ddx, ddy = x1 - x0, y1 - y0
                ll = max(1e-5, math.hypot(ddx, ddy))
                nx, ny = -ddy / ll * 0.65, ddx / ll * 0.65
                seg_p = [(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)]
                c2_parts.append(extrude_poly_2d(f"STh_{tag}", seg_p, 5.20, 6.38, bevel_top=0.12))

        return dome_ob, join_objs_zero_origin(f"BallC2_{tag}", c2_parts)

    # -------------------------------------------------------------------------
    # Complete 6-Layer Tournament Medallion Builder (4 Color Buckets: c1, c2, c3, c4)
    # -------------------------------------------------------------------------
    def build_tiered_medallion(
        font_obj,
        tag: str,
        shape: str,
        border_style: str,
        arena_tex: str,
        emblem: str,
        top_style: str,
        bot_style: str,
        t_top: str,
        t_main: str,
        t_bot: str,
        monogram: str = "V",
        pw: float = 148.0,
        two_color_mode: bool = False,
    ):
        ph_map = {"Shield": 1.02, "Octagon": 0.82, "Oval": 0.74, "Banner": 0.72, "Round": 1.00}
        ph = pw * ph_map[shape]
        c1_objs, c2_objs, c3_objs, c4_objs = [], [], [], []

        z_floor = 3.40
        z_arena = 3.70
        z_knurl = 4.22
        z_inner_rail = 5.45
        z_outer_wall = 5.85
        z_pinstripe = 6.38

        outer_pts = medallion_shape_pts(shape, pw, ph, 0.0, 144)
        bez_w = max(8.8, pw * 0.078)
        arena_in = bez_w + 5.2

        top_y = (0.49 * ph) if shape == "Shield" else (0.50 * ph)
        eye_cy = top_y + 7.2
        eye_ro = 10.6
        eye_ri = 5.35

        # 1A. Stepped Baseplate (`Z = 0 .. z_floor`)
        base_ob = make_loop_loft(
            f"Base_{tag}",
            [
                (0.0, outer_pts),
                (z_floor - 1.0, outer_pts),
                (z_floor, medallion_shape_pts(shape, pw, ph, 1.0, 144)),
            ],
        )

        eye_pts = []
        for k in range(64):
            a = 2.0 * math.pi * k / 64
            x = (eye_ro + (3.2 if math.sin(a) < -0.15 else 0.0)) * math.cos(a)
            y = eye_cy + eye_ro * math.sin(a)
            if y < top_y - 6.0:
                y = top_y - 6.0
            eye_pts.append((x, y))
        eye_pts = resample_closed_poly(eye_pts, 64)
        eye_tab = make_loop_loft(
            f"EyeTab_{tag}",
            [
                (0.0, eye_pts),
                (3.40, eye_pts),
                (4.30, offset_small(eye_pts, 0.75)),
            ],
        )
        eye_ring_o = [(eye_ro * 0.86 * math.cos(2 * math.pi * k / 48), eye_cy + eye_ro * 0.86 * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        eye_ring_i = [((eye_ri + 0.1) * math.cos(2 * math.pi * k / 48), eye_cy + (eye_ri + 0.1) * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        eye_rim = extrude_ring_2d(f"EyeRim_{tag}", eye_ring_o, eye_ring_i, 3.30, 5.15, top_chamfer=0.30)

        bore_pts = [(eye_ri * math.cos(2 * math.pi * k / 48), eye_cy + eye_ri * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        bore1 = extrude_poly_2d(f"Bore1_{tag}", bore_pts, -2.0, 10.0)
        bore2 = extrude_poly_2d(f"Bore2_{tag}", bore_pts, -2.0, 10.0)
        apply_bool(base_ob, bore1, "DIFFERENCE")
        apply_bool(eye_tab, bore2, "DIFFERENCE")
        c1_objs.extend([base_ob, eye_tab])
        (c2_objs if two_color_mode else c1_objs).append(eye_rim)

        # 1B. Outer Stepped Bezel Wall + Pinstripe Ring + Inner Concentric Frame Rail
        p_wall_o = medallion_shape_pts(shape, pw, ph, 0.9, 144)
        p_wall_i = medallion_shape_pts(shape, pw, ph, bez_w, 144)
        if border_style == "Double Beveled":
            p_pin_o = medallion_shape_pts(shape, pw, ph, bez_w * 0.30, 144)
            p_pin_i = medallion_shape_pts(shape, pw, ph, bez_w * 0.64, 144)
            c1_objs.append(extrude_ring_2d(f"WallOut_{tag}", p_wall_o, p_pin_o, z_floor - 0.1, z_outer_wall, top_chamfer=0.40))
            c1_objs.append(extrude_ring_2d(f"WallIn_{tag}", p_pin_i, p_wall_i, z_floor - 0.1, z_outer_wall - 0.25, top_chamfer=0.32))
            c2_objs.append(extrude_ring_2d(f"PinRing_{tag}", p_pin_o, p_pin_i, z_floor - 0.1, z_pinstripe, top_chamfer=0.32))
        elif border_style == "Studded":
            c1_objs.append(extrude_ring_2d(f"StudTrack_{tag}", p_wall_o, p_wall_i, z_floor - 0.1, z_outer_wall, top_chamfer=0.45))
            p_lip_o = medallion_shape_pts(shape, pw, ph, 0.2, 144)
            p_lip_i = medallion_shape_pts(shape, pw, ph, 2.3, 144)
            (c2_objs if two_color_mode else c3_objs).append(extrude_ring_2d(f"PerimLip_{tag}", p_lip_o, p_lip_i, z_floor - 0.1, z_outer_wall + 0.35, top_chamfer=0.28))
            mid_track = medallion_shape_pts(shape, pw, ph, bez_w * 0.52, 144)
            dists = [0.0]
            for i in range(len(mid_track)):
                p0, p1 = mid_track[i], mid_track[(i + 1) % len(mid_track)]
                dists.append(dists[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
            tot_p = dists[-1]
            n_riv = 26
            for r_i in range(n_riv):
                td = (r_i + 0.5) / n_riv * tot_p
                for k_s in range(len(mid_track)):
                    if td <= dists[k_s + 1] + 1e-6:
                        seg_l = max(1e-6, dists[k_s + 1] - dists[k_s])
                        u = (td - dists[k_s]) / seg_l
                        rx = mid_track[k_s][0] + u * (mid_track[(k_s + 1) % len(mid_track)][0] - mid_track[k_s][0])
                        ry = mid_track[k_s][1] + u * (mid_track[(k_s + 1) % len(mid_track)][1] - mid_track[k_s][1])
                        break
                if math.hypot(rx, ry - eye_cy) < eye_ro + 4.5:
                    continue
                if abs(rx) < 15.0 and ry > top_y - bez_w:
                    continue
                r_stud = 2.05
                s_pts = [(rx + r_stud * math.cos(2 * math.pi * q / 16), ry + r_stud * math.sin(2 * math.pi * q / 16)) for q in range(16)]
                s_top = [(rx + r_stud * 0.45 * math.cos(2 * math.pi * q / 16), ry + r_stud * 0.45 * math.sin(2 * math.pi * q / 16)) for q in range(16)]
                c2_objs.append(make_loop_loft(f"Riv_{tag}_{r_i}", [(z_outer_wall - 0.2, s_pts), (z_outer_wall + 0.65, s_pts), (z_outer_wall + 1.25, s_top)]))
        else:  # "Industrial Gussets"
            c3_objs.append(extrude_ring_2d(f"IndWall_{tag}", p_wall_o, p_wall_i, z_floor - 0.1, z_outer_wall, top_chamfer=0.40))
            hw, hh = 0.5 * pw, 0.5 * ph
            gw, gh = pw * 0.24, ph * 0.29
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    gcx = sx * (hw - 0.5 * gw - 2.2)
                    gcy = sy * (hh - 0.5 * gh - 2.2)
                    g_raw = [
                        (gcx - 0.5 * gw, gcy - 0.5 * gh),
                        (gcx + 0.5 * gw, gcy - 0.5 * gh),
                        (gcx + 0.5 * gw, gcy + 0.5 * gh),
                        (gcx - 0.5 * gw, gcy + 0.5 * gh),
                    ]
                    g_pts = resample_closed_poly(round_poly_corners(g_raw, 2.2, 4), 40)
                    c2_objs.append(extrude_poly_2d(f"Gus_{tag}_{sx}_{sy}", g_pts, z_floor, z_pinstripe + 0.35, bevel_top=0.45))
                    bx, by = gcx - sx * 0.22 * gw, gcy - sy * 0.20 * gh
                    b_pts = [(bx + 1.9 * math.cos(2 * math.pi * q / 12), by + 1.9 * math.sin(2 * math.pi * q / 12)) for q in range(12)]
                    c1_objs.append(extrude_poly_2d(f"GBolt_{tag}_{sx}_{sy}", b_pts, z_pinstripe, z_pinstripe + 0.85, bevel_top=0.22))
                vx = sx * (hw - 0.52 * bez_w)
                vw, vh = bez_w * 0.82, ph * 0.32
                v_box = [(vx - 0.5 * vw, -0.5 * vh), (vx + 0.5 * vw, -0.5 * vh), (vx + 0.5 * vw, 0.5 * vh), (vx - 0.5 * vw, 0.5 * vh)]
                c1_objs.append(extrude_poly_2d(f"VentBox_{tag}_{sx}", v_box, z_floor, z_outer_wall + 0.20, bevel_top=0.22))
                for k_l in range(-4, 5):
                    ly = k_l * (vh / 10.0)
                    slat = [(vx - 0.40 * vw, ly - 0.9), (vx + 0.40 * vw, ly - 0.9), (vx + 0.40 * vw, ly + 0.9), (vx - 0.40 * vw, ly + 0.9)]
                    c2_objs.append(extrude_poly_2d(f"Slat_{tag}_{sx}_{k_l}", slat, z_outer_wall + 0.05, z_outer_wall + 0.65, bevel_top=0.16))

        # Inner Concentric Frame Rail
        p_rail_o = medallion_shape_pts(shape, pw, ph, bez_w + 1.6, 144)
        p_rail_i = medallion_shape_pts(shape, pw, ph, arena_in, 144)
        c2_objs.append(extrude_ring_2d(f"InnerRail_{tag}", p_rail_o, p_rail_i, z_floor - 0.1, z_inner_rail + 0.25, top_chamfer=0.32))

        # 2. Sunken Arena Floor + Clean Analytic Texture
        arena_ob = extrude_poly_2d(f"ArenaFill_{tag}", p_rail_i, z_floor - 0.1, z_arena)
        c3_objs.append(arena_ob)

        if arena_tex == "Diamond Mesh":
            rib_parts = []
            pitch = 5.4
            diag = pw * 0.85
            for sign_a in (-45.0, 45.0):
                ar = math.radians(sign_a)
                ca, sa = math.cos(ar), math.sin(ar)
                for k in range(-18, 19):
                    off = k * pitch
                    hw_r = 0.52
                    pts_r = [
                        (-diag * ca - (off - hw_r) * sa, -diag * sa + (off - hw_r) * ca),
                        (diag * ca - (off - hw_r) * sa, diag * sa + (off - hw_r) * ca),
                        (diag * ca - (off + hw_r) * sa, diag * sa + (off + hw_r) * ca),
                        (-diag * ca - (off + hw_r) * sa, -diag * sa + (off + hw_r) * ca),
                    ]
                    rib_parts.append(extrude_poly_2d(f"Rib_{tag}", pts_r, z_arena - 0.05, z_knurl))
            grid_ob = join_objs_zero_origin(f"Grid_{tag}", rib_parts)
            clip_ob = extrude_poly_2d(f"GridClip_{tag}", medallion_shape_pts(shape, pw, ph, arena_in + 0.4, 144), z_floor - 1.0, z_knurl + 1.0)
            apply_bool(grid_ob, clip_ob, "INTERSECT")
            c1_objs.append(grid_ob)
        elif arena_tex == "Concentric Steps":
            s1_o = medallion_shape_pts(shape, pw, ph, arena_in + 1.8, 144)
            s1_i = medallion_shape_pts(shape, pw, ph, arena_in + 6.0, 144)
            s2_o = medallion_shape_pts(shape, pw, ph, arena_in + 7.4, 144)
            s2_i = medallion_shape_pts(shape, pw, ph, arena_in + 11.4, 144)
            c3_objs.append(extrude_ring_2d(f"Step1_{tag}", s1_o, s1_i, z_arena - 0.1, 4.75, top_chamfer=0.28))
            c1_objs.append(extrude_ring_2d(f"Step2_{tag}", s2_o, s2_i, z_arena - 0.1, 5.15, top_chamfer=0.28))
            for sx in (-1.0, 1.0):
                bx = sx * (0.312 * pw)
                for ky in (-2, -1, 0, 1, 2):
                    by = ky * 4.6 - 2.0
                    bar_p = [(bx - 3.2, by - 1.25), (bx + 3.2, by - 1.25), (bx + 3.2, by + 1.25), (bx - 3.2, by + 1.25)]
                    c2_objs.append(extrude_poly_2d(f"FlankBar_{tag}_{sx}_{ky}", bar_p, 4.40, 5.65, bevel_top=0.20))

        # 3. Center Dimensional 3D Emblem
        emblem_cy = 3.5 if emblem == "Monogram Shield" else (-1.5 if top_style == "Arched Plaque" else 1.0)
        if emblem == "Baseball":
            rad_b = min(pw, ph) * 0.255
            dome_ob, stitches_ob = make_domed_baseball(tag, 0.0, emblem_cy, rad_b, z_arena)
            c3_objs.append(dome_ob)
            c2_objs.append(stitches_ob)
        elif emblem == "Faceted Star":
            r_st = min(pw, ph) * 0.34
            st_collar_pts = []
            for i in range(10):
                rr = (r_st * 1.15) if (i % 2 == 0) else (r_st * 0.50)
                a = math.radians(90.0 + i * 36.0)
                st_collar_pts.append((rr * math.cos(a), emblem_cy + rr * math.sin(a)))
            st_collar_pts = resample_closed_poly(st_collar_pts, 80)
            c1_objs.append(extrude_poly_2d(f"StarBack_{tag}", st_collar_pts, z_arena, 5.45, bevel_top=0.30))
            star_3d = make_faceted_3d_star(f"Star3D_{tag}", 0.0, emblem_cy, r_st, r_st * 0.42, 5.10, 5.85, 7.25)
            c2_objs.append(star_3d)
        elif emblem in ("Crest Shield", "Monogram Shield"):
            is_mono = (emblem == "Monogram Shield")
            sw = pw * (0.60 if is_mono else (0.50 if shape == "Banner" else 0.52))
            sh = ph * (0.68 if is_mono else (0.76 if shape == "Banner" else 0.68))
            scy = 3.0 if is_mono else (0.0 if shape == "Banner" else -2.0)
            sh_shadow = shield_crest_poly(0.0, scy, sw, sh, -2.0, 96)
            sh_out = shield_crest_poly(0.0, scy, sw, sh, 0.0, 96)
            sh_mid = shield_crest_poly(0.0, scy, sw, sh, 3.2, 96)
            sh_in = shield_crest_poly(0.0, scy, sw, sh, 6.0, 96)
            c1_objs.append(extrude_poly_2d(f"ShShadow_{tag}", sh_shadow, z_arena, 5.20, bevel_top=0.30))
            c2_objs.append(extrude_ring_2d(f"ShRim_{tag}", sh_out, sh_mid, 5.00, 6.25, top_chamfer=0.32))
            (c1_objs if is_mono else c3_objs).append(extrude_poly_2d(f"ShFill_{tag}", sh_mid, 4.90, 5.65, bevel_top=0.18))
            if not is_mono and shape == "Oval":
                stripes = []
                for kx in (-1, 0, 1):
                    sx_p = kx * (sw * 0.165)
                    st_p = [(sx_p - sw * 0.048, scy - 0.48 * sh), (sx_p + sw * 0.048, scy - 0.48 * sh), (sx_p + sw * 0.048, scy - 0.02 * sh), (sx_p - sw * 0.048, scy - 0.02 * sh)]
                    stripes.append(extrude_poly_2d(f"VSt_{tag}_{kx}", st_p, 5.55, 6.00, bevel_top=0.12))
                st_join = join_objs_zero_origin(f"VStripes_{tag}", stripes)
                sh_clip = extrude_poly_2d(f"ShClip_{tag}", sh_in, 4.0, 7.0)
                apply_bool(st_join, sh_clip, "INTERSECT")
                c2_objs.append(st_join)

        # 4. Overlapping Raised Top Arched Ribbon Plaque (or Floating Shield Text)!
        usable_w = pw - 2.0 * bez_w - 6.0
        usable_h = ph - 2.0 * bez_w - 6.0
        if t_top and top_style == "Arched Plaque":
            top_y_mid = usable_h * (0.36 if shape == "Shield" else 0.35)
            r_arc = pw * 0.66
            sz_top = min(usable_h * 0.148, (usable_w * 0.78) / max(1.0, len(t_top) * 0.64))
            step_deg = math.degrees((sz_top * 0.62 * 1.04) / r_arc)
            half_ang = 0.5 * (len(t_top) - 1) * step_deg + 7.8
            half_thick = 0.76 * sz_top + 3.2
            pts_plq_sh = arched_plaque_poly(top_y_mid, r_arc, half_ang, half_thick, -1.2, 96)
            pts_plq = arched_plaque_poly(top_y_mid, r_arc, half_ang, half_thick, 0.0, 96)
            pts_plq_in = arched_plaque_poly(top_y_mid, r_arc, half_ang, half_thick, 2.2, 96)

            c1_objs.append(extrude_poly_2d(f"TopPlqBase_{tag}", pts_plq_sh, 5.00, 6.60, bevel_top=0.30))
            (c1_objs if two_color_mode else c3_objs).append(extrude_poly_2d(f"TopPlqFill_{tag}", pts_plq_in, 6.45, 6.95, bevel_top=0.15))
            c2_objs.append(extrude_ring_2d(f"TopPlqRim_{tag}", pts_plq, pts_plq_in, 6.45, 7.55, top_chamfer=0.30))
            c4_objs.append(make_text_mesh(f"TopTxt_{tag}", font_obj, t_top, sz_top, (0.0, top_y_mid), 6.80, 8.15, arced=True, r_arc=r_arc, char_space=1.04))
        elif t_top and top_style == "Floating Text":
            top_y_f = usable_h * 0.295
            sz_top = min(usable_h * 0.165, (usable_w * 0.56) / max(1.0, len(t_top) * 0.66))
            c1_objs.append(make_text_mesh(f"TopFBack_{tag}", font_obj, t_top, sz_top, (0.0, top_y_f), 5.50, 6.60, expand_2d=1.25, char_space=1.05))
            c4_objs.append(make_text_mesh(f"TopFTxt_{tag}", font_obj, t_top, sz_top, (0.0, top_y_f), 6.30, 7.45, expand_2d=0.0, char_space=1.05))

        # 5. Bottom Dimensional Dog-Tag Sub-Plate OR Sweeping Swallowtail Scroll Ribbon!
        use_mono_scroll = (emblem == "Monogram Shield")
        bot_txt = t_main if use_mono_scroll else t_bot
        if bot_txt and bot_style != "None":
            is_scroll = use_mono_scroll or (bot_style == "Swallowtail Ribbon")
            bot_y = -0.275 * ph if use_mono_scroll else (-0.265 * ph if (is_scroll and shape == "Banner") else (-0.30 * ph if is_scroll else (-0.315 * ph if shape == "Shield" else -0.340 * ph)))
            sz_bot = min(usable_h * (0.225 if use_mono_scroll else 0.155), (pw * (0.58 if is_scroll else 0.36)) / max(1.0, len(bot_txt) * 0.66))

            if is_scroll:
                max_hw_scr = (0.235 * pw) if (border_style == "Industrial Gussets") else (0.39 * pw)
                scroll_hw = min(max_hw_scr, max(24.0, 0.5 * len(bot_txt) * sz_bot * 0.68 + 9.0))
                bh = sz_bot * 1.32 + 5.0
                tail_w = max(9.5, pw * (0.072 if border_style == "Industrial Gussets" else 0.098))
                for sx in (-1.0, 1.0):
                    t_raw = [
                        (sx * (scroll_hw - 5.0), bot_y + 0.38 * bh),
                        (sx * (scroll_hw + tail_w), bot_y + 0.30 * bh),
                        (sx * (scroll_hw + tail_w - 4.4), bot_y - 0.08 * bh),
                        (sx * (scroll_hw + tail_w + 1.0), bot_y - 0.50 * bh),
                        (sx * (scroll_hw - 5.0), bot_y - 0.40 * bh),
                    ]
                    t_in_raw = [
                        (sx * (scroll_hw - 5.0), bot_y + 0.38 * bh - 1.9),
                        (sx * (scroll_hw + tail_w - 2.0), bot_y + 0.30 * bh - 1.8),
                        (sx * (scroll_hw + tail_w - 6.2), bot_y - 0.08 * bh),
                        (sx * (scroll_hw + tail_w - 1.3), bot_y - 0.50 * bh + 1.9),
                        (sx * (scroll_hw - 5.0), bot_y - 0.40 * bh + 1.9),
                    ]
                    t_pts = resample_closed_poly(t_raw, 40)
                    t_in = resample_closed_poly(t_in_raw, 40)
                    c1_objs.append(extrude_poly_2d(f"TailSh_{tag}_{sx}", offset_small(t_pts, -0.85), 5.35, 6.45, bevel_top=0.22))
                    (c1_objs if two_color_mode else c3_objs).append(extrude_poly_2d(f"TailFill_{tag}_{sx}", t_in, 6.30, 6.80, bevel_top=0.12))
                    c2_objs.append(extrude_ring_2d(f"TailRim_{tag}_{sx}", t_pts, t_in, 6.30, 7.25, top_chamfer=0.22))

                arch_rise = 2.8
                s_sh = scroll_banner_poly(bot_y, scroll_hw, bh, arch_rise, -1.2, 80)
                s_pts = scroll_banner_poly(bot_y, scroll_hw, bh, arch_rise, 0.0, 80)
                s_in = scroll_banner_poly(bot_y, scroll_hw, bh, arch_rise, 2.2, 80)
                c1_objs.append(extrude_poly_2d(f"ScrBase_{tag}", s_sh, 5.60, 7.05, bevel_top=0.30))
                (c1_objs if two_color_mode else c3_objs).append(extrude_poly_2d(f"ScrFill_{tag}", s_in, 6.90, 7.35, bevel_top=0.14))
                c2_objs.append(extrude_ring_2d(f"ScrRim_{tag}", s_pts, s_in, 6.90, 7.95, top_chamfer=0.30))
                c4_objs.append(
                    make_text_mesh(
                        f"ScrTxt_{tag}",
                        font_obj,
                        bot_txt,
                        sz_bot,
                        (0.0, bot_y + 2.0),
                        7.20,
                        8.55,
                        arced=True,
                        r_arc=pw * 1.15,
                        char_space=1.04,
                    )
                )
            else:
                tw = max(18.5, 0.5 * len(bot_txt) * sz_bot * 0.68 + 7.5)
                th = 0.62 * sz_bot + 3.2
                ch = 3.2
                d_sh = dogtag_poly(0.0, bot_y, tw, th, ch, -1.1, 64)
                d_pts = dogtag_poly(0.0, bot_y, tw, th, ch, 0.0, 64)
                d_in = dogtag_poly(0.0, bot_y, tw, th, ch, 2.1, 64)
                c1_objs.append(extrude_poly_2d(f"DogBase_{tag}", d_sh, 5.00, 6.65, bevel_top=0.28))
                (c1_objs if two_color_mode else c3_objs).append(extrude_poly_2d(f"DogFill_{tag}", d_in, 6.50, 7.00, bevel_top=0.14))
                c2_objs.append(extrude_ring_2d(f"DogRim_{tag}", d_pts, d_in, 6.50, 7.60, top_chamfer=0.28))
                c4_objs.append(make_text_mesh(f"DogTxt_{tag}", font_obj, bot_txt, sz_bot, (0.0, bot_y), 6.85, 8.20, char_space=1.05))

        # 6. Heavy 3-Tier Varsity Block Letters (or Giant Shield Monogram!)
        center_str = monogram if use_mono_scroll else t_main
        if center_str:
            cy_main = (emblem_cy + 6.5) if use_mono_scroll else (0.5 if top_style == "Arched Plaque" else 0.0)
            if use_mono_scroll:
                sz_main = usable_h * 0.62
            else:
                sz_main = min(usable_h * 0.38, (pw * 0.84) / max(1.0, len(center_str) * 0.56))

            sh_ob = make_text_mesh(
                f"MainShadow_{tag}",
                font_obj,
                center_str,
                sz_main,
                (0.0, cy_main),
                5.10,
                7.85,
                expand_2d=2.65,
                char_space=1.07,
            )
            c1_objs.append(sh_ob)

            if two_color_mode:
                face_ob = make_text_mesh(
                    f"MainFace_{tag}",
                    font_obj,
                    center_str,
                    sz_main,
                    (0.0, cy_main),
                    7.55,
                    9.40,
                    expand_2d=0.45,
                    char_space=1.07,
                )
                c2_objs.append(face_ob)
            else:
                trim_ob = make_text_mesh(
                    f"MainTrim_{tag}",
                    font_obj,
                    center_str,
                    sz_main,
                    (0.0, cy_main),
                    7.45,
                    8.55,
                    expand_2d=1.15,
                    char_space=1.07,
                )
                face_ob = make_text_mesh(
                    f"MainFace_{tag}",
                    font_obj,
                    center_str,
                    sz_main,
                    (0.0, cy_main),
                    8.25,
                    9.50,
                    expand_2d=0.0,
                    char_space=1.07,
                )
                c2_objs.append(trim_ob)
                c4_objs.append(face_ob)

        g_c1 = join_objs_zero_origin(f"MedC1_{tag}", c1_objs)
        g_c2 = join_objs_zero_origin(f"MedC2_{tag}", c2_objs)
        g_c3 = join_objs_zero_origin(f"MedC3_{tag}", c3_objs)
        g_c4 = join_objs_zero_origin(f"MedC4_{tag}", c4_objs)
        return g_c1, g_c2, g_c3, g_c4, eye_cy

    def place_medallion(med_tup, m1, m2, m3, m4, cx: float, cy: float, rz_deg: float = 0.0, scale_f: float = 1.0):
        g1, g2, g3, g4, eye_cy = med_tup
        rz = math.radians(rz_deg)
        for ob, mat in ((g1, m1), (g2, m2), (g3, m3), (g4, m4)):
            if ob is None:
                continue
            ob.data.materials.clear()
            ob.data.materials.append(mat)
            ob.scale = (scale_f, scale_f, scale_f)
            ob.rotation_euler = (0.0, 0.0, rz)
            ob.location = (cx, cy, 0.0)
        ex = cx - (eye_cy * scale_f) * math.sin(rz)
        ey = cy + (eye_cy * scale_f) * math.cos(rz)
        return ex, ey

    def attach_connector(ver: str, ex: float, ey: float, mat_conn, rz_deg: float = 0.0, scale_f: float = 1.0):
        stl_r = BAIL_DIR / f"HypeChain_{ver}_3Ring_Connector.stl"
        stl_m = BAIL_DIR / f"HypeChain_{ver}_Mini_Pendant_Link.stl"
        bpy.ops.wm.stl_import(filepath=str(stl_r))
        r_ob = bpy.context.active_object
        bpy.ops.wm.stl_import(filepath=str(stl_m))
        m_ob = bpy.context.active_object

        for o in (r_ob, m_ob):
            o.data.materials.clear()
            o.data.materials.append(mat_conn)

        rz = math.radians(rz_deg)
        ux, uy = -math.sin(rz), math.cos(rz)

        m_ob.scale = (scale_f, scale_f, scale_f)
        m_ob.rotation_euler = (0.0, math.pi * 0.5, math.pi * 0.5 + rz)
        mx = ex + ux * (9.5 * scale_f)
        my = ey + uy * (9.5 * scale_f)
        m_ob.location = (mx, my, 5.2 * scale_f)

        r_ob.scale = (scale_f, scale_f, scale_f)
        r_ob.rotation_euler = (0.0, 0.0, rz)
        rx = ex + ux * (33.5 * scale_f)
        ry = ey + uy * (33.5 * scale_f)
        r_ob.location = (rx, ry, 2.2 * scale_f)
        return rx, ry

    # -------------------------------------------------------------------------
    # Bright Crisp Studio Dark-Slate Backdrop & Cycles Raytraced Softboxes
    # -------------------------------------------------------------------------
    def setup_cycles_studio(
        cam_loc: tuple[float, float, float],
        cam_rot_deg: tuple[float, float, float],
        ortho_sc: float,
        samples: int = 56,
    ):
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.refresh_devices()
            for dev_type in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
                try:
                    prefs.compute_device_type = dev_type
                    for d in prefs.devices:
                        d.use = True
                    if any(d.type == dev_type for d in prefs.devices):
                        scene.cycles.device = "GPU"
                        break
                except Exception:
                    pass
        except Exception:
            pass

        scene.render.resolution_x = 2000
        scene.render.resolution_y = 1500
        scene.render.resolution_percentage = 100
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.view_settings.exposure = 0.95

        bpy.ops.mesh.primitive_plane_add(size=2400.0, location=(0.0, 0.0, -0.15))
        bg = bpy.context.active_object
        m_bg = bpy.data.materials.new("DarkSlateBG")
        bs = m_bg.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (0.042, 0.050, 0.062, 1.0)
        bs.inputs["Roughness"].default_value = 0.80
        bg.data.materials.append(m_bg)

        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        bg_node = world.node_tree.nodes.get("Background")
        if bg_node:
            bg_node.inputs[0].default_value = (0.085, 0.10, 0.12, 1.0)
            bg_node.inputs[1].default_value = 0.85

        def add_area(nm: str, loc, rot_deg, energy: float, sz: float, col=(1.0, 0.98, 0.95)):
            ld = bpy.data.lights.new(nm, "AREA")
            ld.energy = energy
            ld.size = sz
            ld.color = col
            lo = bpy.data.objects.new(nm, ld)
            scene.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

        add_area("KeySoft", (-215.0, 195.0, 330.0), (-27.0, -31.0, 0.0), 185000.0, 260.0, (1.0, 0.98, 0.94))
        add_area("FillSoft", (235.0, -170.0, 350.0), (22.0, 28.0, 0.0), 92000.0, 340.0, (0.92, 0.96, 1.0))
        add_area("TopRim", (0.0, 265.0, 235.0), (-46.0, 0.0, 0.0), 105000.0, 280.0, (1.0, 0.98, 0.95))

        cd = bpy.data.cameras.new("Cam")
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_sc
        cm = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cm)
        cm.location = cam_loc
        cm.rotation_euler = tuple(math.radians(a) for a in cam_rot_deg)
        scene.camera = cm
        return scene

    def add_header_label(font_obj, txt: str, loc_xyz: tuple[float, float, float], sz: float = 15.0):
        cu = bpy.data.curves.new(f"Lbl_{txt}", "FONT")
        cu.body = txt
        cu.font = font_obj
        cu.size = sz
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.extrude = 0.6
        ob = bpy.data.objects.new(f"Lbl_{txt}", cu)
        bpy.context.collection.objects.link(ob)
        ob.location = loc_xyz
        m_lbl = bpy.data.materials.new(f"MatLbl_{txt}")
        bs = m_lbl.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (0.95, 0.96, 0.99, 1.0)
        bs.inputs["Roughness"].default_value = 0.30
        ob.data.materials.append(m_lbl)
        return ob

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # RENDER 1: `15_MW_Medallions_2x2_2Color_vs_4Color.png`
    # 2x2 Signature Showcase (2-Color Shield + 4-Color Octagon, Oval & Banner!)
    # =========================================================================
    fnt = clear_scene()
    m_dk_emerald = make_pla_mat("DkEmerald", (0.022, 0.165, 0.080, 1.0), rough=0.34, metal=0.04)
    m_ant_gold   = make_pla_mat("AntGold",   (0.76,  0.56,  0.19,  1.0), rough=0.26, metal=0.28)
    m_charcoal   = make_pla_mat("Charcoal",  (0.050, 0.062, 0.078, 1.0), rough=0.34, metal=0.08)
    m_crimson    = make_pla_mat("Crimson",   (0.46,  0.035, 0.048, 1.0), rough=0.32, metal=0.05)
    m_cream      = make_pla_mat("Cream",     (0.94,  0.90,  0.80,  1.0), rough=0.28, metal=0.02)
    m_navy       = make_pla_mat("Navy",      (0.026, 0.058, 0.165, 1.0), rough=0.34, metal=0.06)
    m_royal      = make_pla_mat("Royal",     (0.055, 0.21,  0.58,  1.0), rough=0.31, metal=0.05)
    m_var_gold   = make_pla_mat("VarGold",   (0.86,  0.63,  0.17,  1.0), rough=0.26, metal=0.22)
    m_gunmetal   = make_pla_mat("Gunmetal",  (0.045, 0.042, 0.046, 1.0), rough=0.33, metal=0.14)
    m_burnt_org  = make_pla_mat("BurntOrg",  (0.76,  0.25,  0.065, 1.0), rough=0.30, metal=0.08)
    m_brick_red  = make_pla_mat("BrickRed",  (0.48,  0.065, 0.055, 1.0), rough=0.33, metal=0.05)

    med_tl = build_tiered_medallion(
        fnt, "TL", "Shield", "Double Beveled", "Diamond Mesh", "Baseball",
        "Arched Plaque", "Chamfered Plate", "ALL-STAR", "SLUGGER", "#07",
        pw=126.0, two_color_mode=True,
    )
    med_tr = build_tiered_medallion(
        fnt, "TR", "Octagon", "Studded", "Concentric Steps", "Faceted Star",
        "Arched Plaque", "Chamfered Plate", "TOURNAMENT", "MVP", "2026",
        pw=132.0, two_color_mode=False,
    )
    med_bl = build_tiered_medallion(
        fnt, "BL", "Oval", "Double Beveled", "Diamond Mesh", "Crest Shield",
        "Arched Plaque", "Chamfered Plate", "GAME DAY", "CAPTAIN", "#24",
        pw=138.0, two_color_mode=False,
    )
    med_br = build_tiered_medallion(
        fnt, "BR", "Banner", "Industrial Gussets", "Smooth", "Crest Shield",
        "Floating Text", "Swallowtail Ribbon", "VARSITY", "CHAMPS", "COACH",
        pw=138.0, two_color_mode=False,
    )

    ex_tl, ey_tl = place_medallion(med_tl, m_dk_emerald, m_ant_gold,  m_dk_emerald, m_ant_gold, -102.0,  86.0)
    ex_tr, ey_tr = place_medallion(med_tr, m_charcoal,   m_ant_gold,  m_crimson,    m_cream,     102.0,  88.0)
    ex_bl, ey_bl = place_medallion(med_bl, m_navy,       m_var_gold,  m_royal,      m_var_gold, -102.0, -88.0)
    ex_br, ey_br = place_medallion(med_br, m_gunmetal,   m_burnt_org, m_brick_red,  m_cream,     102.0, -88.0)

    attach_connector("v1", ex_tl, ey_tl, m_ant_gold)
    attach_connector("v4", ex_tr, ey_tr, m_ant_gold)
    attach_connector("v2", ex_bl, ey_bl, m_navy)
    attach_connector("v4", ex_br, ey_br, m_brick_red)

    add_header_label(fnt, "2-COLOR", (-168.0, 162.0, 2.0), sz=16.0)
    add_header_label(fnt, "4-COLOR", (  34.0, 162.0, 2.0), sz=16.0)

    sc = setup_cycles_studio((0.0, -50.0, 330.0), (11.5, 0.0, 0.0), 472.0, samples=56)
    p_out15 = OUT_DIR / "15_MW_Medallions_2x2_2Color_vs_4Color.png"
    sc.render.filepath = str(p_out15)
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # RENDER 2: `16_MW_Medallions_Trio_Crest_Monogram_And_Sports.png`
    # Trio featuring the Round Monogram + Swallowtail Scroll Crest ("V / VIPERS" in Royal Blue + Metallic Red!)
    # =========================================================================
    fnt = clear_scene()
    m_gator_blue = make_pla_mat("GatorBlue", (0.025, 0.155, 0.66,  1.0), rough=0.30, metal=0.05, layer_bump=0.065)
    m_met_red    = make_pla_mat("MetRed",    (0.72,  0.075, 0.085, 1.0), rough=0.26, metal=0.22, layer_bump=0.065)
    m_dk_emerald = make_pla_mat("DkEmerald", (0.022, 0.165, 0.078, 1.0), rough=0.34, metal=0.04)
    m_ant_gold   = make_pla_mat("AntGold",   (0.78,  0.57,  0.18,  1.0), rough=0.25, metal=0.28)
    m_charcoal   = make_pla_mat("Charcoal",  (0.050, 0.060, 0.075, 1.0), rough=0.33, metal=0.08)
    m_crimson    = make_pla_mat("Crimson",   (0.48,  0.035, 0.048, 1.0), rough=0.32, metal=0.06)
    m_cream      = make_pla_mat("Cream",     (0.95,  0.92,  0.84,  1.0), rough=0.28)

    m2_left = build_tiered_medallion(
        fnt, "T2L", "Shield", "Double Beveled", "Diamond Mesh", "Baseball",
        "Arched Plaque", "Chamfered Plate", "ALL-STAR", "HOME RUN", "#07",
        pw=142.0, two_color_mode=False,
    )
    m2_mid = build_tiered_medallion(
        fnt, "T2M", "Round", "Double Beveled", "Diamond Mesh", "Monogram Shield",
        "None", "Swallowtail Ribbon", "", "VIPERS", "", monogram="V",
        pw=148.0, two_color_mode=True,
    )
    m2_right = build_tiered_medallion(
        fnt, "T2R", "Octagon", "Studded", "Concentric Steps", "Faceted Star",
        "Arched Plaque", "Chamfered Plate", "TOURNAMENT", "MVP", "2026",
        pw=144.0, two_color_mode=False,
    )

    ex1, ey1 = place_medallion(m2_left,  m_dk_emerald, m_ant_gold, m_dk_emerald, m_cream,   -160.0,  22.0, rz_deg=5.0)
    ex2, ey2 = place_medallion(m2_mid,   m_gator_blue, m_met_red,  m_met_red,    m_met_red,    0.0, -24.0, rz_deg=0.0)
    ex3, ey3 = place_medallion(m2_right, m_charcoal,   m_ant_gold, m_crimson,    m_cream,    160.0,  22.0, rz_deg=-5.0)

    attach_connector("v1", ex1, ey1, m_ant_gold, rz_deg=5.0)
    attach_connector("v4", ex2, ey2, m_met_red,  rz_deg=0.0)
    attach_connector("v2", ex3, ey3, m_ant_gold, rz_deg=-5.0)

    sc = setup_cycles_studio((0.0, -82.0, 310.0), (15.0, 0.0, 0.0), 468.0, samples=56)
    p_out16 = OUT_DIR / "16_MW_Medallions_Trio_Crest_Monogram_And_Sports.png"
    sc.render.filepath = str(p_out16)
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # RENDER 3: `17_MW_Medallions_Trio_Full_Kit_With_2Tone_Chains.png`
    # Full One-Stop-Shop System: 3 Tiered Medallions + Connectors + Two-Tone Chain Links!
    # =========================================================================
    fnt = clear_scene()
    m_navy       = make_pla_mat("Navy",      (0.026, 0.058, 0.17,  1.0), rough=0.33)
    m_lime       = make_pla_mat("Lime",      (0.22,  0.80,  0.06,  1.0), rough=0.29)
    m_charcoal   = make_pla_mat("Charcoal",  (0.048, 0.056, 0.070, 1.0), rough=0.33)
    m_gold       = make_pla_mat("Gold",      (0.84,  0.59,  0.15,  1.0), rough=0.25, metal=0.25)
    m_crimson    = make_pla_mat("Crimson",   (0.48,  0.035, 0.048, 1.0), rough=0.32)
    m_gunmetal   = make_pla_mat("Gunmetal",  (0.052, 0.050, 0.055, 1.0), rough=0.33, metal=0.14)
    m_burnt_org  = make_pla_mat("BurntOrg",  (0.76,  0.25,  0.065, 1.0), rough=0.30)
    m_white      = make_pla_mat("White",     (0.95,  0.96,  0.98,  1.0), rough=0.28)

    k_left = build_tiered_medallion(
        fnt, "KL", "Shield", "Double Beveled", "Diamond Mesh", "Baseball",
        "Arched Plaque", "Chamfered Plate", "ALL-STAR", "CHAMPS", "#07",
        pw=136.0, two_color_mode=False,
    )
    k_mid = build_tiered_medallion(
        fnt, "KM", "Octagon", "Studded", "Concentric Steps", "Faceted Star",
        "Arched Plaque", "Chamfered Plate", "PLAYOFF", "BEAST", "MVP",
        pw=138.0, two_color_mode=False,
    )
    k_right = build_tiered_medallion(
        fnt, "KR", "Banner", "Industrial Gussets", "Smooth", "Crest Shield",
        "Floating Text", "Swallowtail Ribbon", "VARSITY", "CLUTCH", "COACH",
        pw=142.0, two_color_mode=False,
    )

    kit_cols = [
        ("v1", k_left,  m_navy,     m_lime,      m_navy,    m_white, -162.0, -52.0, "MVP",    "GOAT"),
        ("v4", k_mid,   m_charcoal, m_gold,      m_crimson, m_white,    0.0, -52.0, "HUSTLE", "LEGEND"),
        ("v2", k_right, m_gunmetal, m_burnt_org, m_crimson, m_white,  162.0, -52.0, "CHAMP",  "GRIND"),
    ]

    for ver, p_tup, m1, m2, m3, m4, cx, cy, w_l, w_r in kit_cols:
        ex, ey = place_medallion(p_tup, m1, m2, m3, m4, cx, cy)
        attach_connector(ver, ex, ey, m2)
        r3_y = ey + 34.0
        for side_sgn, w_str in [(-1.0, w_l), (+1.0, w_r)]:
            lk_b, lk_l = build_two_color_pair(ver, w_str, fnt)
            w_band = 1.30
            if ver == "v1":
                lz = make_parallel_stadium_loft("Z1", 19.1, 8.2, 4.0, [(-1.0, 3.35 + w_band), (2.35, w_band), (7.15, w_band), (10.5, 3.35 + w_band)])
            else:
                zh = 9.4 if ver == "v2" else 9.5
                lz = make_oct_loft("ZO", 27.5, 16.2, 6.3, [(-1.0, 7.9 - w_band - 3.25), (2.25, 7.9 - w_band), (zh - 2.25, 7.9 - w_band), (zh + 1.0, 7.9 - w_band - 3.25)])
            lk_in = clone_obj(lk_b, f"In_{ver}_{w_str}")
            apply_bool(lk_in, lz, "INTERSECT", keep_tool=True)
            apply_bool(lk_b, lz, "DIFFERENCE")

            # Slight 3D bank (`ry`) so BOTH the Two-Tone Inner Accent Ring AND the outer side-wall word pop toward camera!
            ang_z = math.radians(90.0 - side_sgn * 24.0)
            lx = ex + side_sgn * 21.5
            ly = r3_y + 34.0
            for ob_part, mat_p in ((lk_b, m1), (lk_in, m2), (lk_l, m4)):
                ob_part.data.materials.clear()
                ob_part.data.materials.append(mat_p)
                ob_part.rotation_euler = (math.radians(-22.0), math.radians(-side_sgn * 22.0), ang_z)
                ob_part.location = (lx, ly, 4.5)

    sc = setup_cycles_studio((0.0, -76.0, 310.0), (14.0, 0.0, 0.0), 468.0, samples=52)
    p_out17 = OUT_DIR / "17_MW_Medallions_Trio_Full_Kit_With_2Tone_Chains.png"
    sc.render.filepath = str(p_out17)
    bpy.ops.render.render(write_still=True)

    # =========================================================================
    # RENDER 4: `18_MW_Medallions_Angled_3D_Layer_CloseUp.png`
    # Dramatic Flat-Angled Perspective Highlighting 6-Tier Elevation & Layer Relief!
    # =========================================================================
    fnt = clear_scene()
    m_dk_emerald = make_pla_mat("DkEmerald", (0.022, 0.165, 0.078, 1.0), rough=0.33, metal=0.05, layer_bump=0.070)
    m_ant_gold   = make_pla_mat("AntGold",   (0.80,  0.58,  0.18,  1.0), rough=0.25, metal=0.28, layer_bump=0.070)
    m_charcoal   = make_pla_mat("Charcoal",  (0.048, 0.058, 0.072, 1.0), rough=0.32, metal=0.08, layer_bump=0.070)
    m_crimson    = make_pla_mat("Crimson",   (0.48,  0.035, 0.048, 1.0), rough=0.31, metal=0.06, layer_bump=0.070)
    m_navy       = make_pla_mat("Navy",      (0.026, 0.058, 0.165, 1.0), rough=0.33, metal=0.06, layer_bump=0.070)
    m_royal      = make_pla_mat("Royal",     (0.055, 0.21,  0.58,  1.0), rough=0.31, metal=0.05, layer_bump=0.070)
    m_cream      = make_pla_mat("Cream",     (0.95,  0.91,  0.83,  1.0), rough=0.27, layer_bump=0.070)

    c_left = build_tiered_medallion(
        fnt, "CL", "Shield", "Double Beveled", "Diamond Mesh", "Baseball",
        "Arched Plaque", "Chamfered Plate", "ALL-STAR", "SLUGGER", "#07",
        pw=150.0, two_color_mode=True,
    )
    c_mid = build_tiered_medallion(
        fnt, "CM", "Octagon", "Studded", "Concentric Steps", "Faceted Star",
        "Arched Plaque", "Chamfered Plate", "TOURNAMENT", "MVP", "2026",
        pw=154.0, two_color_mode=False,
    )
    c_right = build_tiered_medallion(
        fnt, "CR", "Oval", "Double Beveled", "Diamond Mesh", "Crest Shield",
        "Arched Plaque", "Chamfered Plate", "GAME DAY", "CAPTAIN", "#24",
        pw=156.0, two_color_mode=False,
    )

    ex1, ey1 = place_medallion(c_left,  m_dk_emerald, m_ant_gold, m_dk_emerald, m_ant_gold, -156.0,  26.0, rz_deg=9.0)
    ex2, ey2 = place_medallion(c_mid,   m_charcoal,   m_ant_gold, m_crimson,    m_cream,       0.0, -18.0, rz_deg=0.0)
    ex3, ey3 = place_medallion(c_right, m_navy,       m_ant_gold, m_royal,      m_ant_gold,  158.0,  26.0, rz_deg=-9.0)

    attach_connector("v1", ex1, ey1, m_ant_gold, rz_deg=9.0)
    attach_connector("v4", ex2, ey2, m_ant_gold, rz_deg=0.0)
    attach_connector("v2", ex3, ey3, m_ant_gold, rz_deg=-9.0)

    sc = setup_cycles_studio((0.0, -212.0, 248.0), (41.0, 0.0, 0.0), 432.0, samples=60)
    p_out18 = OUT_DIR / "18_MW_Medallions_Angled_3D_Layer_CloseUp.png"
    sc.render.filepath = str(p_out18)
    bpy.ops.render.render(write_still=True)

    print("[MedallionRendersV2] All 4 Multi-Tier Tournament Medallion Renders completed!")


if __name__ == "__main__":
    if "--in-blender" in sys.argv:
        run_blender()
    else:
        from blender_auto_decimate import find_blender_exe

        cmd = [
            find_blender_exe(),
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--in-blender",
        ]
        rc = subprocess.run(cmd, check=True).returncode
        dl_r = Path.home() / "Downloads" / "HypeChain_Renders"
        dl_r.mkdir(parents=True, exist_ok=True)
        for fn in [
            "15_MW_Medallions_2x2_2Color_vs_4Color.png",
            "16_MW_Medallions_Trio_Crest_Monogram_And_Sports.png",
            "17_MW_Medallions_Trio_Full_Kit_With_2Tone_Chains.png",
            "18_MW_Medallions_Angled_3D_Layer_CloseUp.png",
        ]:
            shutil.copy2(OUT_DIR / fn, BAIL_DIR / fn)
            shutil.copy2(OUT_DIR / fn, dl_r / fn)
        sys.exit(rc)
