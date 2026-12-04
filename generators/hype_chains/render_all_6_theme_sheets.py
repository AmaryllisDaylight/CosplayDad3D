#!/usr/bin/env python3
r"""
Renders ALL 6 Pendant-Only `2x2` Showcase Sheets (`2000 x 1500` `4:3`, Cycles Raytraced)
staying 100% true to the 6 concept themes (`24` distinct multi-layered medallions),
with ONLY the single standardized round O-ring eyelet at top center and ZERO connectors:
  1. `19_MW_Sheet1_Office_Humor_2x2.png`
  2. `20_MW_Sheet2_Workplace_Awards_2x2.png`
  3. `21_MW_Sheet3_STEM_Baking_Gaming_2x2.png`
  4. `22_MW_Sheet4_Band_And_Theater_2x2.png`
  5. `23_MW_Sheet5_Bride_Camp_Rockstar_2x2.png`
  6. `24_MW_Sheet6_Athletic_Sports_2x2.png`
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

SHEET_FILES = [
    "19_MW_Sheet1_Office_Humor_2x2.png",
    "20_MW_Sheet2_Workplace_Awards_2x2.png",
    "21_MW_Sheet3_STEM_Baking_Gaming_2x2.png",
    "22_MW_Sheet4_Band_And_Theater_2x2.png",
    "23_MW_Sheet5_Bride_Camp_Rockstar_2x2.png",
    "24_MW_Sheet6_Athletic_Sports_2x2.png",
    "26_MW_Sheet7_Major_Sports_Field_2x2.png",
    "27_MW_Sheet8_Major_Sports_Court_Ice_2x2.png",
    "28_MW_Sheet9_Major_Sports_Mat_Track_Softball_2x2.png",
    "29_MW_Sheet10_Fan_And_Tailgating_2x2.png",
]


def run_blender() -> None:
    import bpy
    import bmesh
    from build_pendant_connectors import make_loop_loft
    from build_hustle_link_v2 import apply_bool
    from medallion_3d_emblems import build_emblem_geometry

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
        layer_bump: float = 0.050,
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
        wave_z.inputs["Scale"].default_value = 42.0
        wave_z.inputs["Distortion"].default_value = 0.18

        wave_xy = nodes.new("ShaderNodeTexWave")
        wave_xy.wave_type = "BANDS"
        wave_xy.bands_direction = "DIAGONAL"
        wave_xy.inputs["Scale"].default_value = 56.0
        wave_xy.inputs["Distortion"].default_value = 0.12

        mix_val = nodes.new("ShaderNodeMath")
        mix_val.operation = "ADD"

        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = layer_bump
        bump.inputs["Distance"].default_value = 0.10

        bevel = nodes.new("ShaderNodeBevel")
        bevel.samples = 4
        bevel.inputs["Radius"].default_value = 0.22

        links.new(tex_coord.outputs["Object"], wave_z.inputs["Vector"])
        links.new(tex_coord.outputs["Object"], wave_xy.inputs["Vector"])
        links.new(wave_z.outputs["Fac"], mix_val.inputs[0])
        links.new(wave_xy.outputs["Fac"], mix_val.inputs[1])
        links.new(mix_val.outputs["Value"], bump.inputs["Height"])
        links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    # -------------------------------------------------------------------------
    # Exact Analytic 2D Polygon Builders (7 Shapes + Ribbons + Plaques)
    # -------------------------------------------------------------------------
    def ensure_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        area = 0.0
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            area += x0 * y1 - x1 * y0
        return pts if area > 0.0 else list(reversed(pts))

    def round_poly_corners(raw_pts: list[tuple[float, float]], r_c: float, sub_steps: int = 4) -> list[tuple[float, float]]:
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
                sc = min(1.40, 1.0 / max(0.5, nx * n1x + ny * n1y))
            out.append((p_curr[0] + nx * d_in * sc, p_curr[1] + ny * d_in * sc))
        return out

    def medallion_shape_pts(shape: str, pw: float, ph: float, inset_d: float = 0.0, n_pts: int = 144) -> list[tuple[float, float]]:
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
            ch_base = min(0.5 * pw, 0.5 * ph) * 0.48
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
        elif shape == "Scalloped Heart":
            # Smooth scalloped parametric heart (`BRIDE`) — smoothed bottom tip so insets never V-pinch!
            pts = []
            lobes = 18
            amp = max(0.0, 2.2 - 0.14 * inset_d)
            for k in range(n_pts):
                t = 2.0 * math.pi * (k / n_pts)
                st = math.sin(t)
                # Blend `0.86 * sin^3 + 0.14 * sin` to widen the bottom V-point cleanly!
                xh = 0.86 * (st ** 3) + 0.14 * st
                yh = (13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t)) / 16.0
                sc_r = 1.0 + (amp / max(30.0, 0.5 * w)) * abs(math.cos(0.5 * lobes * t))
                pts.append((0.485 * w * xh * sc_r, (0.495 * h * yh * sc_r) + 0.06 * h))
            return resample_closed_poly(round_poly_corners(ensure_ccw(pts), 1.4, 3), n_pts)
        elif shape == "Starburst Rosette":
            # 12-Point Scalloped Starburst Award Medallion (`BRIDESMAID`)!
            r_base = 0.465 * min(w, h)
            amp = max(1.0, 4.4 - 0.10 * inset_d)
            pts = []
            for k in range(n_pts):
                a = 2.0 * math.pi * (k / n_pts)
                rr = r_base + amp * abs(math.cos(6.0 * a))
                pts.append((rr * math.cos(a), rr * math.sin(a)))
            return ensure_ccw(pts)
        elif shape == "Oval":
            return [(hw * math.cos(2.0 * math.pi * k / n_pts), hh * math.sin(2.0 * math.pi * k / n_pts)) for k in range(n_pts)]
        elif shape == "Round":
            r = 0.5 * min(w, h)
            return [(r * math.cos(2.0 * math.pi * k / n_pts), r * math.sin(2.0 * math.pi * k / n_pts)) for k in range(n_pts)]
        else:  # "Banner"
            rc = max(2.2, min(11.0, 0.16 * min(pw, ph)) - inset_d * 0.55)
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

    def shield_crest_poly(cx: float, cy: float, sw: float, sh: float, inset_d: float = 0.0, n_pts: int = 84) -> list[tuple[float, float]]:
        w = max(6.0, sw - 2.0 * inset_d)
        h = max(6.0, sh - 2.0 * inset_d)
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
        return resample_closed_poly(round_poly_corners(raw, 1.3, 4), n_pts)

    def dogtag_poly(cx: float, cy: float, hw_base: float, hh_base: float, ch_base: float, inset_d: float = 0.0, n_pts: int = 64) -> list[tuple[float, float]]:
        hw = max(4.0, hw_base - inset_d)
        hh = max(2.5, hh_base - inset_d)
        ch = max(1.0, ch_base - inset_d * 0.5858)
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
        return resample_closed_poly(round_poly_corners(raw, 0.7, 3), n_pts)

    def arched_plaque_poly(y_mid: float, r_arc: float, half_ang_deg: float, half_thick: float, inset_d: float = 0.0, arch_down: bool = True, n_pts: int = 96) -> list[tuple[float, float]]:
        ang_pad_deg = math.degrees(inset_d / max(20.0, r_arc))
        ha = max(4.0, half_ang_deg - ang_pad_deg)
        r_in = r_arc - half_thick + inset_d
        r_out = r_arc + half_thick - inset_d
        raw = []
        if arch_down:
            cy_arc = y_mid - r_arc
            for k in range(28):
                a = math.radians(90.0 + ha - 2.0 * ha * (k / 27.0))
                raw.append((r_out * math.cos(a), cy_arc + r_out * math.sin(a)))
            for k in range(28):
                a = math.radians(90.0 - ha + 2.0 * ha * (k / 27.0))
                raw.append((r_in * math.cos(a), cy_arc + r_in * math.sin(a)))
        else:
            cy_arc = y_mid + r_arc
            for k in range(28):
                a = math.radians(-90.0 - ha + 2.0 * ha * (k / 27.0))
                raw.append((r_out * math.cos(a), cy_arc + r_out * math.sin(a)))
            for k in range(28):
                a = math.radians(-90.0 + ha - 2.0 * ha * (k / 27.0))
                raw.append((r_in * math.cos(a), cy_arc + r_in * math.sin(a)))
        return resample_closed_poly(raw, n_pts)

    def scroll_banner_poly(bot_y: float, scroll_hw_base: float, bh_base: float, arch_rise: float, inset_d: float = 0.0, n_pts: int = 80) -> list[tuple[float, float]]:
        hw = max(8.0, scroll_hw_base - inset_d)
        hh = max(2.8, 0.5 * bh_base - inset_d)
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
            pts_in = offset_small(pts_2d, min(0.80, bevel_top))
            return make_loop_loft(name, [(z0, pts_2d), (z1 - bevel_top, pts_2d), (z1, pts_in)])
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

    def extrude_ring_2d(name: str, outer_pts: list[tuple[float, float]], inner_pts: list[tuple[float, float]], z0: float, z1: float, top_chamfer: float = 0.28):
        outer_pts = ensure_ccw(outer_pts)
        inner_pts = ensure_ccw(inner_pts)
        n = len(outer_pts)
        assert len(inner_pts) == n
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        tc = min(0.50, top_chamfer)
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
    # Spike-Free 3D Text (Supports Both Downward & Upward Smile Arcs!)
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
        arch_down: bool = True,
        expand_2d: float = 0.0,
        char_space: float = 1.04,
    ):
        objs = []
        pad_z = expand_2d if expand_2d > 0.05 else 0.0
        zz0, zz1 = z0 - pad_z, z1 + pad_z

        if arced and len(txt) > 2:
            step_deg = math.degrees((sz * 0.55 * char_space) / r_arc)
            span_deg = (len(txt) - 1) * step_deg
            cy_a = (loc_xy[1] - r_arc) if arch_down else (loc_xy[1] + r_arc)
            for idx, ch in enumerate(txt):
                if ch == " ":
                    continue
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
                if arch_down:
                    ang = 0.5 * span_deg - idx * step_deg
                    ar = math.radians(ang)
                    tob.location = (loc_xy[0] - r_arc * math.sin(ar), cy_a + r_arc * math.cos(ar), 0.5 * (zz0 + zz1))
                    tob.rotation_euler = (0.0, 0.0, ar)
                else:
                    ang = -0.5 * span_deg + idx * step_deg
                    ar = math.radians(ang)
                    tob.location = (loc_xy[0] + r_arc * math.sin(ar), cy_a - r_arc * math.cos(ar), 0.5 * (zz0 + zz1))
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
            bpy.ops.object.select_all(action="DESELECT")
            res.select_set(True)
            bpy.context.view_layer.objects.active = res
            rm1 = res.modifiers.new("VoxBase", "REMESH")
            rm1.mode = "VOXEL"
            rm1.voxel_size = 0.42
            bpy.ops.object.modifier_apply(modifier=rm1.name)

            sm = res.modifiers.new("SmNorm", "SMOOTH")
            sm.factor = 0.5
            sm.iterations = 3
            bpy.ops.object.modifier_apply(modifier=sm.name)

            me = res.data
            for v in me.vertices:
                nx, ny = v.normal.x, v.normal.y
                nl = math.hypot(nx, ny)
                if nl > 0.15:
                    v.co.x += (nx / nl) * expand_2d
                    v.co.y += (ny / nl) * expand_2d
                v.co.z = z1 if v.co.z > 0.5 * (z0 + z1) else z0
            me.update()

            rm2 = res.modifiers.new("VoxFinal", "REMESH")
            rm2.mode = "VOXEL"
            rm2.voxel_size = 0.38
            bpy.ops.object.modifier_apply(modifier=rm2.name)

        return res

    # -------------------------------------------------------------------------
    # Special 3D Sports Emblem Helpers (Passed to `medallion_3d_emblems.py`)
    # -------------------------------------------------------------------------
    def make_faceted_3d_star(name: str, cx: float, cy: float, r_out: float, r_in: float, z_base: float, z_edge: float, z_peak: float):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        pts = [(cx + (r_out if i % 2 == 0 else r_in) * math.cos(math.radians(90.0 + i * 36.0)), cy + (r_out if i % 2 == 0 else r_in) * math.sin(math.radians(90.0 + i * 36.0))) for i in range(10)]
        vb = [bm.verts.new((x, y, z_base)) for (x, y) in pts]
        ve = [bm.verts.new((x, y, z_edge)) for (x, y) in pts]
        v_cb = bm.verts.new((cx, cy, z_base))
        v_pk = bm.verts.new((cx, cy, z_peak))
        for i in range(10):
            j = (i + 1) % 10
            bm.faces.new([v_cb, vb[j], vb[i]])
            bm.faces.new([vb[i], vb[j], ve[j], ve[i]])
            bm.faces.new([ve[i], ve[j], v_pk])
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
        rings, segs = 8, 64
        r_inner = rad - 2.4
        grid = []
        for ir in range(1, rings + 1):
            fr = ir / rings
            rr = fr * r_inner
            zz = 5.35 + 0.85 * math.cos(0.5 * math.pi * fr)
            grid.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * k / segs), cy + rr * math.sin(2 * math.pi * k / segs), zz)) for k in range(segs)])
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
                px, py = scx + r_seam * math.cos(ang), cy + r_seam * math.sin(ang)
                if math.hypot(px - cx, py - cy) < r_inner - 1.5:
                    nx, ny = math.cos(ang), math.sin(ang)
                    for vs in (-1.0, 1.0):
                        ang_v = math.atan2(ny, nx) + vs * 0.55
                        dx, dy = math.cos(ang_v), math.sin(ang_v)
                        wx, wy = -dy * 0.70, dx * 0.70
                        L = 3.1
                        c2_parts.append(extrude_poly_2d(f"St_{tag}", [(px - wx, py - wy), (px + dx * L - wx, py + dy * L - wy), (px + dx * L + wx, py + dy * L + wy), (px + wx, py + wy)], 5.20, 6.55, bevel_top=0.16))
        return dome_ob, join_objs_zero_origin(f"BallC2_{tag}", c2_parts)

    emblem_helpers = {
        "extrude_poly": extrude_poly_2d,
        "extrude_ring": extrude_ring_2d,
        "round_poly": round_poly_corners,
        "resample_poly": resample_closed_poly,
        "shield_poly": shield_crest_poly,
        "make_domed_baseball": make_domed_baseball,
        "make_faceted_star": make_faceted_3d_star,
        "apply_bool": apply_bool,
        "join_zero": join_objs_zero_origin,
    }

    # -------------------------------------------------------------------------
    # Master Multi-Theme Medallion Builder (Single Top Center O-Ring ONLY!)
    # -------------------------------------------------------------------------
    def build_themed_medallion(
        font_obj,
        tag: str,
        shape: str,        # Shield, Octagon, Oval, Banner, Scalloped Heart, Starburst Rosette
        layout: str,       # Classic Varsity, Icon Showcase, Circular Seal, Dual Ribbon Frame, Wedding Rosette
        border_style: str, # Double Beveled, Studded, Gear Cog, Tech Clamps, Industrial Gussets, Floral Vine
        arena_tex: str,    # Diamond Mesh, Diamond Plate, PCB Circuit, Woodgrain, Pixel Matrix, Stage Curtains, Vertical Pinstripes, Concentric Steps, Smooth
        emblem: str,
        t_top: str = "",
        t_main: str = "",
        t_bot: str = "",
        t_sub: str = "",
        pw: float = 142.0,
        two_color_mode: bool = False,
    ):
        ph_map = {
            "Shield": 1.02,
            "Scalloped Heart": 1.00,
            "Starburst Rosette": 1.00,
            "Round": 1.00,
            "Octagon": 0.82,
            "Oval": 0.73,
            "Banner": 0.72,
        }
        ph = pw * ph_map[shape]
        c1_objs, c2_objs, c3_objs, c4_objs = [], [], [], []

        z_floor = 3.00
        z_arena = 3.60
        z_knurl = 4.40
        z_inner_rail = 6.20
        z_outer_wall = 7.40
        z_pinstripe = 8.40

        outer_pts = medallion_shape_pts(shape, pw, ph, 0.0, 144)
        bez_w = max(8.5, pw * 0.074)
        arena_in = bez_w + 4.8

        # SINGLE Standardized Round O-Ring Eyelet at Top Center (ZERO side chain rings!)
        if shape == "Scalloped Heart":
            top_y = 0.375 * ph
        elif shape == "Shield":
            top_y = 0.49 * ph
        else:
            top_y = 0.49 * ph
        eye_cy = top_y + 7.2
        eye_ro = 10.6
        eye_ri = 5.35

        base_ob = make_loop_loft(
            f"Base_{tag}",
            [
                (0.0, outer_pts),
                (z_floor - 1.0, outer_pts),
                (z_floor, medallion_shape_pts(shape, pw, ph, 0.9, 144)),
            ],
        )

        eye_pts = []
        for k in range(64):
            a = 2.0 * math.pi * k / 64
            x = (eye_ro + (3.2 if math.sin(a) < -0.15 else 0.0)) * math.cos(a)
            y = eye_cy + eye_ro * math.sin(a)
            if y < top_y - 6.5:
                y = top_y - 6.5
            eye_pts.append((x, y))
        eye_pts = resample_closed_poly(eye_pts, 64)
        eye_tab = make_loop_loft(f"EyeTab_{tag}", [(0.0, eye_pts), (3.30, eye_pts), (4.25, offset_small(eye_pts, 0.75))])
        eye_ring_o = [(eye_ro * 0.88 * math.cos(2 * math.pi * k / 48), eye_cy + eye_ro * 0.88 * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        eye_ring_i = [((eye_ri + 1.8) * math.cos(2 * math.pi * k / 48), eye_cy + (eye_ri + 1.8) * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        eye_rim = extrude_ring_2d(f"EyeRim_{tag}", eye_ring_o, eye_ring_i, 3.00, 5.15, top_chamfer=0.32)

        bore_pts = [(eye_ri * math.cos(2 * math.pi * k / 48), eye_cy + eye_ri * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        apply_bool(base_ob, extrude_poly_2d(f"Bore1_{tag}", bore_pts, -2.0, 14.0), "DIFFERENCE")
        apply_bool(eye_tab, extrude_poly_2d(f"Bore2_{tag}", bore_pts, -2.0, 14.0), "DIFFERENCE")
        # Keep top O-ring eyelet & stepped bevel rim 100% in `c1_objs` across all color modes!
        c1_objs.extend([base_ob, eye_tab, eye_rim])

        # 1B. Outer Border Styles (6 Rich Styles!)
        p_wall_o = medallion_shape_pts(shape, pw, ph, 0.8, 144)
        p_wall_i = medallion_shape_pts(shape, pw, ph, bez_w, 144)

        if border_style == "Double Beveled":
            p_pin_o = medallion_shape_pts(shape, pw, ph, bez_w * 0.30, 144)
            p_pin_i = medallion_shape_pts(shape, pw, ph, bez_w * 0.64, 144)
            c1_objs.append(extrude_ring_2d(f"WallOut_{tag}", p_wall_o, p_pin_o, z_floor - 0.1, z_outer_wall, top_chamfer=0.38))
            c1_objs.append(extrude_ring_2d(f"WallIn_{tag}", p_pin_i, p_wall_i, z_floor - 0.1, z_outer_wall - 0.25, top_chamfer=0.30))
            c2_objs.append(extrude_ring_2d(f"PinRing_{tag}", p_pin_o, p_pin_i, z_floor - 0.1, z_pinstripe, top_chamfer=0.30))

        elif border_style == "Gear Cog":
            # Copper/bronze toothed outer gear rim (`c2`) + emerald green inner frame (`c1`)!
            c2_objs.append(extrude_ring_2d(f"GearBase_{tag}", p_wall_o, medallion_shape_pts(shape, pw, ph, bez_w * 0.46, 144), z_floor - 0.1, z_outer_wall, top_chamfer=0.32))
            c1_objs.append(extrude_ring_2d(f"GearIn_{tag}", medallion_shape_pts(shape, pw, ph, bez_w * 0.48, 144), p_wall_i, z_floor - 0.1, z_outer_wall + 0.35, top_chamfer=0.32))
            n_teeth = 38
            for ti in range(n_teeth):
                a = 2.0 * math.pi * ti / n_teeth
                tx = (0.5 * pw - 1.2) * math.cos(a)
                ty = (0.5 * ph - 1.2) * math.sin(a)
                if math.hypot(tx, ty - eye_cy) < eye_ro + 4.2:
                    continue
                ca, sa = math.cos(a), math.sin(a)
                hw_t, hh_t = 2.4, 2.2
                t_pts = [(tx + x * ca - y * sa, ty + x * sa + y * ca) for (x, y) in [(-hw_t, -hh_t), (hw_t, -hh_t), (hw_t, hh_t), (-hw_t, hh_t)]]
                c2_objs.append(extrude_poly_2d(f"GTooth_{tag}_{ti}", t_pts, 0.5, z_outer_wall - 0.15, bevel_top=0.22))

        elif border_style in ("Studded", "Tech Clamps"):
            c1_objs.append(extrude_ring_2d(f"StudTrack_{tag}", p_wall_o, p_wall_i, z_floor - 0.1, z_outer_wall, top_chamfer=0.40))
            if border_style == "Studded":
                p_lip_o = medallion_shape_pts(shape, pw, ph, 0.2, 144)
                p_lip_i = medallion_shape_pts(shape, pw, ph, 2.2, 144)
                (c2_objs if two_color_mode else c3_objs).append(extrude_ring_2d(f"PerimLip_{tag}", p_lip_o, p_lip_i, z_floor - 0.1, z_outer_wall + 0.30, top_chamfer=0.25))
            mid_track = medallion_shape_pts(shape, pw, ph, bez_w * 0.52, 144)
            dists = [0.0]
            for i in range(len(mid_track)):
                p0, p1 = mid_track[i], mid_track[(i + 1) % len(mid_track)]
                dists.append(dists[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
            tot_p = dists[-1]
            n_riv = 28 if shape == "Starburst Rosette" else 24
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
                if border_style == "Tech Clamps":
                    cw_k, ch_k = pw * 0.068 + 3.6, bez_w * 1.28 + 3.6
                    hit_tb = (abs(abs(rx) - 0.34 * pw) < 0.5 * cw_k) and (abs(abs(ry) - (0.5 * ph - 0.44 * (bez_w * 1.28))) < 0.5 * ch_k)
                    hit_lr = (abs(abs(rx) - (0.5 * pw - 0.44 * (bez_w * 1.28))) < 0.5 * ch_k) and (abs(abs(ry) - 0.19 * ph) < 0.5 * cw_k)
                    hit_vt = (not t_sub) and (abs(rx) < 0.13 * pw) and (ry < (-0.5 * ph + ch_k))
                    if hit_tb or hit_lr or hit_vt:
                        continue
                r_stud = 1.90
                s_pts = [(rx + r_stud * math.cos(2 * math.pi * q / 16), ry + r_stud * math.sin(2 * math.pi * q / 16)) for q in range(16)]
                s_top = [(rx + r_stud * 0.45 * math.cos(2 * math.pi * q / 16), ry + r_stud * 0.45 * math.sin(2 * math.pi * q / 16)) for q in range(16)]
                c2_objs.append(make_loop_loft(f"Riv_{tag}_{r_i}", [(z_outer_wall - 0.2, s_pts), (z_outer_wall + 0.60, s_pts), (z_outer_wall + 1.15, s_top)]))

            if border_style == "Tech Clamps":
                # 8 Bolted Safety-Orange/Accent Edge Clamps + Bottom Tech Vent Tab!
                cw, ch = pw * 0.068, bez_w * 1.28
                for sx in (-1.0, 1.0):
                    for sy in (-1.0, 1.0):
                        # Top/bottom clamps
                        cx_c, cy_c = sx * 0.34 * pw, sy * (0.5 * ph - 0.44 * ch)
                        cl_p = resample_closed_poly(round_poly_corners([(cx_c - 0.5 * cw, cy_c - 0.5 * ch), (cx_c + 0.5 * cw, cy_c - 0.5 * ch), (cx_c + 0.5 * cw, cy_c + 0.5 * ch), (cx_c - 0.5 * cw, cy_c + 0.5 * ch)], 1.2, 4), 28)
                        c3_objs.append(extrude_poly_2d(f"ClTB_{tag}_{sx}_{sy}", cl_p, z_floor, z_pinstripe + 0.45, bevel_top=0.28))
                        b_p = [(cx_c + 1.4 * math.cos(2 * math.pi * q / 12), cy_c + 1.4 * math.sin(2 * math.pi * q / 12)) for q in range(12)]
                        c1_objs.append(extrude_poly_2d(f"ClBt1_{tag}_{sx}_{sy}", b_p, z_pinstripe + 0.3, z_pinstripe + 0.85, bevel_top=0.15))
                        # Left/right clamps
                        sx_c, sy_c = sx * (0.5 * pw - 0.44 * ch), sy * 0.19 * ph
                        cl_s = resample_closed_poly(round_poly_corners([(sx_c - 0.5 * ch, sy_c - 0.5 * cw), (sx_c + 0.5 * ch, sy_c - 0.5 * cw), (sx_c + 0.5 * ch, sy_c + 0.5 * cw), (sx_c - 0.5 * ch, sy_c + 0.5 * cw)], 1.2, 4), 28)
                        c3_objs.append(extrude_poly_2d(f"ClLR_{tag}_{sx}_{sy}", cl_s, z_floor, z_pinstripe + 0.45, bevel_top=0.28))
                        b_p2 = [(sx_c + 1.4 * math.cos(2 * math.pi * q / 12), sy_c + 1.4 * math.sin(2 * math.pi * q / 12)) for q in range(12)]
                        c1_objs.append(extrude_poly_2d(f"ClBt2_{tag}_{sx}_{sy}", b_p2, z_pinstripe + 0.3, z_pinstripe + 0.85, bevel_top=0.15))
                if not t_sub:
                    # Bottom trapezoidal tech vent badge (`ADULTED TODAY`, `IT SUPPORT`, `GAMING CLUB`)!
                    bw_t, bh_t = pw * 0.22, bez_w * 1.15
                    vy = -0.5 * ph + 0.52 * bh_t + 1.2
                    vt_raw = [(-0.50 * bw_t, vy + 0.5 * bh_t), (0.50 * bw_t, vy + 0.5 * bh_t), (0.38 * bw_t, vy - 0.5 * bh_t), (-0.38 * bw_t, vy - 0.5 * bh_t)]
                    c3_objs.append(extrude_poly_2d(f"TechVent_{tag}", resample_closed_poly(round_poly_corners(vt_raw, 1.4, 4), 32), z_floor, z_pinstripe + 0.40, bevel_top=0.25))

        elif border_style == "Floral Vine":
            c1_objs.append(extrude_ring_2d(f"VineWall_{tag}", p_wall_o, p_wall_i, z_floor - 0.1, z_outer_wall, top_chamfer=0.35))
            p_vo = medallion_shape_pts(shape, pw, ph, bez_w * 0.42, 144)
            p_vi = medallion_shape_pts(shape, pw, ph, bez_w * 0.58, 144)
            c2_objs.append(extrude_ring_2d(f"VineStem_{tag}", p_vo, p_vi, z_floor, z_pinstripe, top_chamfer=0.22))
            mid_v = medallion_shape_pts(shape, pw, ph, bez_w * 0.50, 72)
            for li in range(0, len(mid_v), 3):
                lx, ly = mid_v[li]
                if math.hypot(lx, ly - eye_cy) < eye_ro + 4.5:
                    continue
                ang = math.atan2(ly, lx) + 0.6
                ca, sa = math.cos(ang), math.sin(ang)
                leaf_p = [(lx + (2.6 * math.cos(2 * math.pi * q / 16)) * ca - (1.1 * math.sin(2 * math.pi * q / 16)) * sa, ly + (2.6 * math.cos(2 * math.pi * q / 16)) * sa + (1.1 * math.sin(2 * math.pi * q / 16)) * ca) for q in range(16)]
                c2_objs.append(extrude_poly_2d(f"Leaf_{tag}_{li}", leaf_p, z_outer_wall - 0.2, z_pinstripe + 0.15, bevel_top=0.18))

        else:  # "Industrial Gussets"
            c3_objs.append(extrude_ring_2d(f"IndWall_{tag}", p_wall_o, p_wall_i, z_floor - 0.1, z_outer_wall, top_chamfer=0.40))
            hw, hh = 0.5 * pw, 0.5 * ph
            gw, gh = pw * 0.225, ph * 0.275
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    gcx, gcy = sx * (hw - 0.5 * gw - 2.2), sy * (hh - 0.5 * gh - 2.2)
                    g_pts = resample_closed_poly(round_poly_corners([(gcx - 0.5 * gw, gcy - 0.5 * gh), (gcx + 0.5 * gw, gcy - 0.5 * gh), (gcx + 0.5 * gw, gcy + 0.5 * gh), (gcx - 0.5 * gw, gcy + 0.5 * gh)], 2.2, 4), 40)
                    g_in = resample_closed_poly(round_poly_corners([(gcx - 0.5 * gw + 2.4, gcy - 0.5 * gh + 2.4), (gcx + 0.5 * gw - 2.4, gcy - 0.5 * gh + 2.4), (gcx + 0.5 * gw - 2.4, gcy + 0.5 * gh - 2.4), (gcx - 0.5 * gw + 2.4, gcy + 0.5 * gh - 2.4)], 1.4, 4), 40)
                    c3_objs.append(extrude_ring_2d(f"GusRim_{tag}_{sx}_{sy}", g_pts, g_in, z_floor, z_pinstripe + 0.35, top_chamfer=0.35))
                    (c1_objs if arena_tex == "Diamond Mesh" else c2_objs).append(extrude_poly_2d(f"GusIn_{tag}_{sx}_{sy}", g_in, z_floor, z_pinstripe + 0.05, bevel_top=0.20))
                    bx, by = gcx - sx * 0.20 * gw, gcy - sy * 0.18 * gh
                    c1_objs.append(extrude_poly_2d(f"GBolt_{tag}_{sx}_{sy}", [(bx + 1.7 * math.cos(2 * math.pi * q / 12), by + 1.7 * math.sin(2 * math.pi * q / 12)) for q in range(12)], z_pinstripe, z_pinstripe + 0.80, bevel_top=0.18))
                vx = sx * (hw - 0.52 * bez_w)
                vw, vh = bez_w * 0.82, ph * 0.32
                c1_objs.append(extrude_poly_2d(f"VentBox_{tag}_{sx}", [(vx - 0.5 * vw, -0.5 * vh), (vx + 0.5 * vw, -0.5 * vh), (vx + 0.5 * vw, 0.5 * vh), (vx - 0.5 * vw, 0.5 * vh)], z_floor, z_outer_wall + 0.20, bevel_top=0.20))
                for k_l in range(-4, 5):
                    ly = k_l * (vh / 10.0)
                    c2_objs.append(extrude_poly_2d(f"Slat_{tag}_{sx}_{k_l}", [(vx - 0.40 * vw, ly - 0.9), (vx + 0.40 * vw, ly - 0.9), (vx + 0.40 * vw, ly + 0.9), (vx - 0.40 * vw, ly + 0.9)], z_outer_wall + 0.05, z_outer_wall + 0.65, bevel_top=0.15))

        # Inner Concentric Frame Rail
        p_rail_o = medallion_shape_pts(shape, pw, ph, bez_w + 1.4, 144)
        p_rail_i = medallion_shape_pts(shape, pw, ph, arena_in, 144)
        c2_objs.append(extrude_ring_2d(f"InnerRail_{tag}", p_rail_o, p_rail_i, z_floor - 0.1, z_inner_rail + 0.25, top_chamfer=0.30))

        # 2. Sunken Arena Floor + 9 Distinct Arena Textures!
        arena_ob = extrude_poly_2d(f"ArenaFill_{tag}", p_rail_i, z_floor - 0.1, z_arena)
        (c1_objs if arena_tex in ("PCB Circuit", "Pixel Matrix", "Vertical Pinstripes", "Stage Curtains") else c3_objs).append(arena_ob)

        tex_parts = []
        tex_target = c1_objs
        if arena_tex == "Diamond Mesh":
            pitch, diag = 5.4, pw * 0.85
            for sign_a in (-45.0, 45.0):
                ar = math.radians(sign_a)
                ca, sa = math.cos(ar), math.sin(ar)
                for k in range(-18, 19):
                    off, hw_r = k * pitch, 0.50
                    tex_parts.append(extrude_poly_2d(f"Rib_{tag}", [(-diag * ca - (off - hw_r) * sa, -diag * sa + (off - hw_r) * ca), (diag * ca - (off - hw_r) * sa, diag * sa + (off - hw_r) * ca), (diag * ca - (off + hw_r) * sa, diag * sa + (off + hw_r) * ca), (-diag * ca - (off + hw_r) * sa, -diag * sa + (off + hw_r) * ca)], z_arena - 0.05, z_knurl))
        elif arena_tex == "Diamond Plate":
            tex_target = c2_objs
            px, py = 11.2, 11.2
            for ix in range(-7, 8):
                for iy in range(-6, 7):
                    ox = ix * px + (0.5 * px if abs(iy) % 2 == 1 else 0.0)
                    oy = iy * py
                    ar = math.radians(38.0 if (ix + iy) % 2 == 0 else -52.0)
                    ca, sa = math.cos(ar), math.sin(ar)
                    lp = [(ox + (3.6 * math.cos(2 * math.pi * q / 12)) * ca - (1.15 * math.sin(2 * math.pi * q / 12)) * sa, oy + (3.6 * math.cos(2 * math.pi * q / 12)) * sa + (1.15 * math.sin(2 * math.pi * q / 12)) * ca) for q in range(12)]
                    tex_parts.append(extrude_poly_2d(f"DP_{tag}_{ix}_{iy}", lp, z_arena - 0.05, z_knurl + 0.15, bevel_top=0.15))
        elif arena_tex == "PCB Circuit":
            tex_target = c2_objs
            for sx in (-1.0, 1.0):
                for k in range(-5, 6):
                    y0 = k * (ph * 0.075)
                    x0 = sx * (pw * 0.44)
                    x1 = sx * (pw * (0.21 + 0.03 * (abs(k) % 3)))
                    tex_parts.append(extrude_poly_2d(f"PCB1_{tag}_{sx}_{k}", [(min(x0, x1), y0 - 0.55), (max(x0, x1), y0 - 0.55), (max(x0, x1), y0 + 0.55), (min(x0, x1), y0 + 0.55)], z_arena - 0.05, z_knurl + 0.10))
                    px_s, py_s = x1 - sx * 4.5, y0 + (3.5 if k >= 0 else -3.5)
                    tex_parts.append(extrude_poly_2d(f"PCBPad_{tag}_{sx}_{k}", [(px_s + 1.8 * math.cos(2 * math.pi * q / 14), py_s + 1.8 * math.sin(2 * math.pi * q / 14)) for q in range(14)], z_arena - 0.05, z_knurl + 0.20))
        elif arena_tex == "Woodgrain":
            tex_target = c1_objs
            for ix in range(-8, 9):
                wx = ix * 9.5
                tex_parts.append(extrude_poly_2d(f"Wd_{tag}_{ix}", [(wx - 0.55, -ph), (wx + 0.55, -ph), (wx + 0.55, ph), (wx - 0.55, ph)], z_arena - 0.05, z_knurl))
        elif arena_tex == "Pixel Matrix":
            tex_target = c3_objs
            ps = 5.4
            for ix in range(-13, 14):
                for iy in range(-10, 11):
                    if ((ix * 7 + iy * 13) % 3) == 0:
                        ox, oy = ix * ps, iy * ps
                        tex_parts.append(extrude_poly_2d(f"Px_{tag}_{ix}_{iy}", [(ox - 2.0, oy - 2.0), (ox + 2.0, oy - 2.0), (ox + 2.0, oy + 2.0), (ox - 2.0, oy + 2.0)], z_arena - 0.05, z_knurl + 0.15))
        elif arena_tex == "Vertical Pinstripes":
            tex_target = c1_objs
            for ix in range(-16, 17):
                wx = ix * 4.4
                tex_parts.append(extrude_poly_2d(f"VP_{tag}_{ix}", [(wx - 0.65, -ph), (wx + 0.65, -ph), (wx + 0.65, ph), (wx - 0.65, ph)], z_arena - 0.05, z_knurl + 0.15))
        elif arena_tex == "Stage Curtains":
            tex_target = c3_objs
            for sx in (-1.0, 1.0):
                for f in range(4):
                    cx_c = sx * (0.37 * pw - f * 4.2)
                    ar = math.radians(sx * (4.0 + f * 2.5))
                    ca, sa = math.cos(ar), math.sin(ar)
                    pts_c = [(cx_c + x * ca - y * sa, 0.03 * ph + x * sa + y * ca) for (x, y) in [(-1.8, -0.42 * ph), (1.8, -0.42 * ph), (1.8, 0.42 * ph), (-1.8, 0.42 * ph)]]
                    tex_parts.append(extrude_poly_2d(f"Curt_{tag}_{sx}_{f}", pts_c, z_arena - 0.05, 5.85, bevel_top=0.25))
        elif arena_tex == "Concentric Steps":
            s1_o = medallion_shape_pts(shape, pw, ph, arena_in + 1.8, 144)
            s1_i = medallion_shape_pts(shape, pw, ph, arena_in + 6.0, 144)
            s2_o = medallion_shape_pts(shape, pw, ph, arena_in + 7.4, 144)
            s2_i = medallion_shape_pts(shape, pw, ph, arena_in + 11.4, 144)
            c3_objs.append(extrude_ring_2d(f"Step1_{tag}", s1_o, s1_i, z_arena - 0.1, 5.15, top_chamfer=0.26))
            c1_objs.append(extrude_ring_2d(f"Step2_{tag}", s2_o, s2_i, z_arena - 0.1, 5.95, top_chamfer=0.26))
            for sx in (-1.0, 1.0):
                bx = sx * (0.312 * pw)
                for ky in (-2, -1, 0, 1, 2):
                    by = ky * 4.6 - 2.0
                    c2_objs.append(extrude_poly_2d(f"FlankBar_{tag}_{sx}_{ky}", [(bx - 3.2, by - 1.25), (bx + 3.2, by - 1.25), (bx + 3.2, by + 1.25), (bx - 3.2, by + 1.25)], 4.40, 7.15, bevel_top=0.20))

        if tex_parts:
            grid_ob = join_objs_zero_origin(f"TexGrid_{tag}", tex_parts)
            clip_ob = extrude_poly_2d(f"TexClip_{tag}", medallion_shape_pts(shape, pw, ph, arena_in + 0.4, 144), z_floor - 1.0, 7.5)
            apply_bool(grid_ob, clip_ob, "INTERSECT")
            tex_target.append(grid_ob)

        # 3. Build Sculptural 3D Centerpiece Emblem (`12.0 mm` Z-stack + clean vertical separation)!
        usable_w = pw - 2.0 * bez_w - 6.0
        usable_h = ph - 2.0 * bez_w - 6.0

        emblem_cy = (
            0.122 * ph if layout == "Circular Seal" else
            (0.075 * ph if (shape == "Banner" and t_sub) else (0.055 * ph if shape == "Banner" else (0.038 * ph if shape == "Octagon" else 0.048 * ph))) if layout == "Icon Showcase" else
            0.000 * ph if layout == "Dual Ribbon Frame" else
            -0.058 * ph if (layout == "Wedding Rosette" and shape == "Scalloped Heart") else
            0.025 * ph if layout == "Wedding Rosette" else
            -1.0
        )
        scale_u = (pw / 142.0) * (
            1.24 if (layout == "Icon Showcase" and shape == "Shield") else
            0.92 if (layout == "Icon Showcase" and shape == "Banner" and t_sub) else
            1.06 if (layout == "Icon Showcase" and shape == "Octagon") else
            1.12 if layout == "Icon Showcase" else
            (1.04 if emblem in ("Soccer", "Hockey", "Gymnastics", "Tailgate Cheers Mugs") else 1.28) if layout == "Dual Ribbon Frame" else
            1.04 if layout == "Circular Seal" else
            0.94 if (layout == "Wedding Rosette" and shape == "Scalloped Heart") else
            0.94 if layout == "Wedding Rosette" else
            1.02
        )
        ec1, ec2, ec3, ec4 = build_emblem_geometry(emblem, tag, 0.0, emblem_cy, scale_u, z_arena, emblem_helpers)
        c1_objs.extend(ec1)
        c2_objs.extend(ec2)
        c3_objs.extend(ec3)
        c4_objs.extend(ec4)

        # 4. Chunky `12.0 mm` Plaques & Ribbons (`fill = 8.60`, `drop-shadow = 9.65`, `rim = 10.00`, `sub-text = 11.10`)!
        def add_swallowtail_ribbon(
            nm: str,
            txt_s: str,
            ry: float,
            max_hw: float,
            sz_r: float,
            arch_s: float,
            z_off: float,
            fill_bucket,
            txt_bucket,
            tight_h: bool = False,
            min_hw: float = 22.0,
        ):
            scroll_hw = min(max_hw, max(min_hw, 0.5 * len(txt_s) * sz_r * 0.57 + 5.8))
            bh = sz_r * (1.05 if tight_h else 1.20) + (2.4 if tight_h else 3.0)
            tail_w = max(8.2, pw * 0.072)
            z_fill = 8.60 + z_off
            z_rim  = 10.00 + z_off
            z_sh   = 9.65 + z_off
            z_txt  = 11.10 + z_off
            # Swallowtail ends start flush at `scroll_hw - 0.3` and step physically BELOW `z_fill` (`z_fill - 0.35`) so NO vertical bar ever pokes through the ribbon face!
            for sx in (-1.0, 1.0):
                t_raw = [
                    (sx * (scroll_hw - 0.3), ry + 0.38 * bh),
                    (sx * (scroll_hw + tail_w), ry + 0.30 * bh),
                    (sx * (scroll_hw + tail_w - 4.0), ry - 0.08 * bh),
                    (sx * (scroll_hw + tail_w + 1.0), ry - 0.50 * bh),
                    (sx * (scroll_hw - 0.3), ry - 0.40 * bh),
                ]
                t_in_raw = [
                    (sx * (scroll_hw + 0.2), ry + 0.38 * bh - 1.65),
                    (sx * (scroll_hw + tail_w - 1.8), ry + 0.30 * bh - 1.55),
                    (sx * (scroll_hw + tail_w - 5.6), ry - 0.08 * bh),
                    (sx * (scroll_hw + tail_w - 1.1), ry - 0.50 * bh + 1.65),
                    (sx * (scroll_hw + 0.2), ry - 0.40 * bh + 1.65),
                ]
                t_pts = resample_closed_poly(t_raw, 36)
                t_in = resample_closed_poly(t_in_raw, 36)
                c1_objs.append(extrude_ring_2d(f"{nm}_TSh_{sx}", offset_small(t_pts, -1.50), t_pts, z_arena, z_fill - 0.50, top_chamfer=0.20))
                fill_bucket.append(extrude_poly_2d(f"{nm}_TFill_{sx}", t_in, z_arena + 0.2, z_fill - 0.80, bevel_top=0.10))
                c2_objs.append(extrude_ring_2d(f"{nm}_TRim_{sx}", t_pts, t_in, z_arena + 0.2, z_fill - 0.35, top_chamfer=0.20))

            s_sh = scroll_banner_poly(ry, scroll_hw, bh, arch_s, -1.65, 76)
            s_pts = scroll_banner_poly(ry, scroll_hw, bh, arch_s, 0.0, 76)
            s_in = scroll_banner_poly(ry, scroll_hw, bh, arch_s, 1.85, 76)
            c1_objs.append(extrude_ring_2d(f"{nm}_Base", s_sh, s_pts, z_arena, z_sh, top_chamfer=0.26))
            fill_bucket.append(extrude_poly_2d(f"{nm}_Fill", s_in, z_arena + 0.2, z_fill, bevel_top=0.12))
            c2_objs.append(extrude_ring_2d(f"{nm}_Rim", s_pts, s_in, z_arena + 0.2, z_rim, top_chamfer=0.28))
            r_a = (scroll_hw * scroll_hw) / max(1.0, 2.0 * abs(arch_s)) if abs(arch_s) > 0.2 else (pw * 4.0)
            y_txt = ry + arch_s
            txt_bucket.append(
                make_text_mesh(
                    f"{nm}_Txt",
                    font_obj,
                    txt_s,
                    sz_r,
                    (0.0, y_txt),
                    z_fill - 0.2,
                    z_txt,
                    arced=(len(txt_s) > 3 and abs(arch_s) > 0.4),
                    r_arc=r_a,
                    arch_down=(arch_s >= 0),
                    char_space=0.96,
                )
            )

        def add_arched_plaque(nm: str, txt_s: str, y_mid: float, r_arc: float, sz_t: float, arch_down: bool, z_off: float, fill_bucket, txt_bucket, tight_h: bool = False):
            step_deg = math.degrees((sz_t * 0.55 * 0.96) / r_arc)
            half_ang = 0.5 * (len(txt_s) - 1) * step_deg + 4.8
            half_thick = (0.54 if tight_h else 0.62) * sz_t + (1.8 if tight_h else 2.1)
            z_fill = 8.60 + z_off
            z_rim  = 10.00 + z_off
            z_sh   = 9.65 + z_off
            z_txt  = 11.10 + z_off
            p_sh = arched_plaque_poly(y_mid, r_arc, half_ang, half_thick, -1.65, arch_down, 92)
            p_out = arched_plaque_poly(y_mid, r_arc, half_ang, half_thick, 0.0, arch_down, 92)
            p_in = arched_plaque_poly(y_mid, r_arc, half_ang, half_thick, 1.85, arch_down, 92)
            c1_objs.append(extrude_ring_2d(f"{nm}_Sh", p_sh, p_out, z_arena, z_sh, top_chamfer=0.26))
            fill_bucket.append(extrude_poly_2d(f"{nm}_Fill", p_in, z_arena + 0.2, z_fill, bevel_top=0.12))
            c2_objs.append(extrude_ring_2d(f"{nm}_Rim", p_out, p_in, z_arena + 0.2, z_rim, top_chamfer=0.28))
            txt_bucket.append(make_text_mesh(f"{nm}_Txt", font_obj, txt_s, sz_t, (0.0, y_mid), z_fill - 0.2, z_txt, arced=True, r_arc=r_arc, arch_down=arch_down, char_space=0.96))

        def add_dogtag_plate(
            nm: str,
            txt_s: str,
            by: float,
            sz_b: float,
            max_hw: float,
            z_off: float,
            fill_bucket,
            txt_bucket,
            tight_h: bool = False,
            min_hw: float = 15.0,
        ):
            tw = min(max_hw, max(min_hw, 0.5 * len(txt_s) * sz_b * 0.57 + 4.8))
            th = (0.46 if tight_h else 0.53) * sz_b + (1.65 if tight_h else 2.05)
            ch = 2.3
            z_fill = 8.60 + z_off
            z_rim  = 10.00 + z_off
            z_sh   = 9.65 + z_off
            z_txt  = 11.10 + z_off
            d_sh = dogtag_poly(0.0, by, tw, th, ch, -1.65, 64)
            d_pts = dogtag_poly(0.0, by, tw, th, ch, 0.0, 64)
            d_in = dogtag_poly(0.0, by, tw, th, ch, 1.75, 64)
            c1_objs.append(extrude_ring_2d(f"{nm}_Sh", d_sh, d_pts, z_arena, z_sh, top_chamfer=0.24))
            fill_bucket.append(extrude_poly_2d(f"{nm}_Fill", d_in, z_arena + 0.2, z_fill, bevel_top=0.12))
            c2_objs.append(extrude_ring_2d(f"{nm}_Rim", d_pts, d_in, z_arena + 0.2, z_rim, top_chamfer=0.26))
            txt_bucket.append(make_text_mesh(f"{nm}_Txt", font_obj, txt_s, sz_b, (0.0, by), z_fill - 0.2, z_txt, arced=False, char_space=0.96))

        fill_b = c1_objs if two_color_mode else c3_objs
        txt_b = c2_objs if two_color_mode else c4_objs

        if layout == "Icon Showcase":
            if t_top:
                top_y_m = usable_h * (0.365 if (shape == "Banner" and t_sub) else (0.355 if shape == "Shield" else 0.340))
                sz_t = min(usable_h * (0.165 if t_sub else 0.172), (usable_w * 0.85) / max(1.0, len(t_top) * 0.55))
                add_arched_plaque(f"TopPlq_{tag}", t_top, top_y_m, pw * 0.72, sz_t, True, 0.0, c1_objs if shape == "Banner" else fill_b, c2_objs if shape == "Banner" else txt_b, tight_h=bool(t_sub))
            if t_main:
                ry_m = (
                    (-0.125 * ph if t_sub else -0.162 * ph) if shape == "Banner" else
                    (-0.155 * ph if shape == "Octagon" else -0.192 * ph)
                )
                max_hw_m = 0.355 * pw if shape == "Shield" else (0.35 * pw if shape == "Octagon" else 0.40 * pw)
                min_hw_m = 29.0 if shape == "Octagon" else 23.0
                sz_m = min(
                    usable_h * (0.136 if t_sub else (0.145 if shape == "Octagon" else 0.156)),
                    (max_hw_m * 1.86) / max(1.0, len(t_main) * 0.56),
                )
                # Horizontal (`arch_s = 0.0`) championship ribbon when stacked above `BotTag` so the two banners sit parallel with a crisp clean gap!
                add_swallowtail_ribbon(f"MidRib_{tag}", t_main, ry_m, max_hw_m, sz_m, 0.0 if t_bot else 2.0, 0.20, fill_b, txt_b, tight_h=True, min_hw=min_hw_m)
            if t_bot:
                by_b = (
                    (-0.268 * ph if t_sub else -0.328 * ph) if shape == "Banner" else
                    (-0.292 * ph if shape == "Octagon" else -0.348 * ph)
                )
                max_hw_b = 0.25 * pw if shape == "Shield" else (0.31 * pw if shape == "Octagon" else 0.34 * pw)
                sz_b = min(
                    usable_h * (0.114 if t_sub else (0.120 if shape == "Octagon" else 0.132)),
                    (max_hw_b * 1.85) / max(1.0, len(t_bot) * 0.56),
                )
                add_dogtag_plate(f"BotTag_{tag}", t_bot, by_b, sz_b, max_hw_b, -0.10, c1_objs if shape == "Banner" else fill_b, txt_b, tight_h=True)
            if t_sub:
                sz_s = min(usable_h * 0.102, (usable_w * 0.42) / max(1.0, len(t_sub) * 0.58))
                add_dogtag_plate(f"SubTag_{tag}", t_sub, -0.398 * ph, sz_s, 0.20 * pw, -0.20, fill_b, txt_b, tight_h=True)

        elif layout == "Circular Seal":
            if t_top:
                r_seal_mid = (27.5 * scale_u) * 0.835
                sz_t = min(6.2 * scale_u, (r_seal_mid * 2.02) / max(1.0, len(t_top) * 0.56))
                txt_b.append(make_text_mesh(f"SealTop_{tag}", font_obj, t_top, sz_t, (0.0, emblem_cy + r_seal_mid), 7.00, 8.00, arced=True, r_arc=r_seal_mid, arch_down=True, char_space=0.96))
            if t_main:
                sz_m = min(usable_h * 0.145, (usable_w * 0.60) / max(1.0, len(t_main) * 0.57))
                # Clean horizontal swallowtail ribbon (`arch_s = 0.0`, `min_hw = 31.0`) centered at `-0.158 * ph`
                add_swallowtail_ribbon(f"SealRib_{tag}", t_main, -0.158 * ph, 0.33 * pw, sz_m, 0.0, 0.25, fill_b, txt_b, tight_h=True, min_hw=31.0)
            if t_bot:
                sz_b = min(usable_h * 0.118, (usable_w * 0.64) / max(1.0, len(t_bot) * 0.56))
                # Parallel horizontal chamfered sub-plate (`add_dogtag_plate`) centered at `-0.294 * ph` — zero smile-arc crash into `SealRib`!
                add_dogtag_plate(f"SealBot_{tag}", t_bot, -0.294 * ph, sz_b, 0.33 * pw, -0.10, c1_objs, txt_b, tight_h=True, min_hw=24.0)

        elif layout == "Dual Ribbon Frame":
            if t_top:
                sz_t = min(usable_h * 0.180, (usable_w * 0.80) / max(1.0, len(t_top) * 0.56))
                add_swallowtail_ribbon(f"DualTop_{tag}", t_top, 0.258 * ph, 0.37 * pw, sz_t, 5.0, 0.0, c1_objs, c2_objs)
            if t_bot:
                sz_b = min(usable_h * 0.175, (usable_w * 0.78) / max(1.0, len(t_bot) * 0.56))
                add_swallowtail_ribbon(f"DualBot_{tag}", t_bot, -0.268 * ph, 0.36 * pw, sz_b, -4.8, 0.0, c1_objs, c2_objs)

        elif layout == "Wedding Rosette":
            if t_main:
                sz_m = min(usable_h * (0.195 if shape == "Scalloped Heart" else 0.158), (usable_w * 0.76) / max(1.0, len(t_main) * 0.57))
                ry_w = 0.135 * ph if shape == "Scalloped Heart" else 0.108 * ph
                hw_w = 0.35 * pw if shape == "Scalloped Heart" else 0.37 * pw
                add_swallowtail_ribbon(f"WedMain_{tag}", t_main, ry_w, hw_w, sz_m, 2.2, 0.25, c1_objs, c2_objs if two_color_mode else c4_objs, tight_h=True)
            if t_top:
                sz_s1 = min(usable_h * 0.112, (usable_w * 0.40) / max(1.0, len(t_top) * 0.58))
                add_dogtag_plate(f"WedS1_{tag}", t_top, -0.055 * ph, sz_s1, 0.19 * pw, 0.0, c1_objs, c2_objs, tight_h=True)
            if t_bot:
                by_w = -0.188 * ph if shape == "Starburst Rosette" else -0.200 * ph
                sz_b = min(usable_h * 0.108, (usable_w * 0.50) / max(1.0, len(t_bot) * 0.57))
                if shape == "Starburst Rosette":
                    add_swallowtail_ribbon(f"WedBot_{tag}", t_bot, by_w, 0.285 * pw, sz_b, 0.0, 0.05, c3_objs, c4_objs, tight_h=True, min_hw=25.0)
                else:
                    add_dogtag_plate(f"WedBot_{tag}", t_bot, by_w, sz_b, 0.22 * pw, 0.05, c1_objs, c2_objs, tight_h=True)
            if t_sub:
                by_s = -0.314 * ph if shape == "Starburst Rosette" else -0.318 * ph
                sz_sub = min(usable_h * 0.096, (usable_w * 0.40) / max(1.0, len(t_sub) * 0.58))
                add_dogtag_plate(f"WedSub_{tag}", t_sub, by_s, sz_sub, 0.17 * pw if shape == "Scalloped Heart" else 0.22 * pw, -0.12, c1_objs, c2_objs if two_color_mode else c4_objs, tight_h=True)

        else:  # "Classic Varsity"
            if t_top:
                if shape == "Banner":
                    top_yf = usable_h * 0.29
                    sz_t = min(usable_h * 0.165, (usable_w * 0.56) / max(1.0, len(t_top) * 0.58))
                    c1_objs.append(make_text_mesh(f"VFBack_{tag}", font_obj, t_top, sz_t, (0.0, top_yf), 7.20, 9.20, expand_2d=1.25, char_space=0.96))
                    txt_b.append(make_text_mesh(f"VFTxt_{tag}", font_obj, t_top, sz_t, (0.0, top_yf), 8.80, 10.60, char_space=0.96))
                else:
                    top_ym = usable_h * (0.36 if shape == "Shield" else 0.35)
                    sz_t = min(usable_h * 0.175, (usable_w * 0.78) / max(1.0, len(t_top) * 0.56))
                    add_arched_plaque(f"VTop_{tag}", t_top, top_ym, pw * 0.66, sz_t, True, 0.0, fill_b, txt_b)

            if t_bot:
                is_scr = (shape == "Banner")
                if t_sub and not is_scr:
                    sz_f = usable_h * 0.140
                    c1_objs.append(make_text_mesh(f"VFBotB_{tag}", font_obj, t_bot, sz_f, (0.0, -0.225 * ph), 6.80, 8.80, expand_2d=1.1, char_space=0.96))
                    c2_objs.append(make_text_mesh(f"VFBotT_{tag}", font_obj, t_bot, sz_f, (0.0, -0.225 * ph), 8.50, 10.10, char_space=0.96))
                else:
                    by_v = -0.245 * ph if (is_scr and t_sub) else (-0.265 * ph if is_scr else (-0.315 * ph if shape == "Shield" else -0.335 * ph))
                    sz_b = min(usable_h * 0.168, (pw * (0.42 if is_scr else 0.38)) / max(1.0, len(t_bot) * 0.57))
                    if is_scr:
                        add_swallowtail_ribbon(f"VBot_{tag}", t_bot, by_v, 0.235 * pw, sz_b, 2.2, 0.15, fill_b, txt_b, tight_h=bool(t_sub))
                    else:
                        add_dogtag_plate(f"VBot_{tag}", t_bot, by_v, sz_b, 0.27 * pw, 0.0, fill_b, txt_b)

            if t_sub:
                by_vs = -0.375 * ph if shape == "Oval" else -0.395 * ph
                sz_s = min(usable_h * 0.115, (usable_w * 0.40) / max(1.0, len(t_sub) * 0.58))
                add_dogtag_plate(f"VSub_{tag}", t_sub, by_vs, sz_s, 0.21 * pw, -0.10, c1_objs, txt_b, tight_h=True)

            if t_main:
                cy_v = (-2.0 if shape == "Oval" and t_sub else (1.5 if t_sub else 0.5))
                sz_v = min(usable_h * 0.37, (pw * 0.85) / max(1.0, len(t_main) * 0.54))
                c1_objs.append(make_text_mesh(f"VMainSh_{tag}", font_obj, t_main, sz_v, (0.0, cy_v), 7.00, 10.20, expand_2d=2.45, char_space=1.05))
                if two_color_mode:
                    c2_objs.append(make_text_mesh(f"VMainFc_{tag}", font_obj, t_main, sz_v, (0.0, cy_v), 9.90, 12.00, expand_2d=0.40, char_space=1.05))
                else:
                    c2_objs.append(make_text_mesh(f"VMainTr_{tag}", font_obj, t_main, sz_v, (0.0, cy_v), 9.85, 11.20, expand_2d=1.05, char_space=1.05))
                    txt_b.append(make_text_mesh(f"VMainFc_{tag}", font_obj, t_main, sz_v, (0.0, cy_v), 10.90, 12.00, expand_2d=0.0, char_space=1.05))

        return (
            join_objs_zero_origin(f"MedC1_{tag}", c1_objs),
            join_objs_zero_origin(f"MedC2_{tag}", c2_objs),
            join_objs_zero_origin(f"MedC3_{tag}", c3_objs),
            join_objs_zero_origin(f"MedC4_{tag}", c4_objs),
        )

    def place_medallion(med_tup, m1, m2, m3, m4, cx: float, cy: float):
        for ob, mat in zip(med_tup, (m1, m2, m3, m4)):
            if ob is None:
                continue
            ob.data.materials.clear()
            ob.data.materials.append(mat)
            ob.location = (cx, cy, 0.0)

    def setup_pendant_only_studio(font_obj, samples: int = 48):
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
        scene.view_settings.exposure = 0.52

        bpy.ops.mesh.primitive_plane_add(size=2400.0, location=(0.0, 0.0, -0.15))
        bg = bpy.context.active_object
        m_bg = bpy.data.materials.new("DarkSlateBG")
        bs = m_bg.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (0.018, 0.022, 0.029, 1.0)
        bs.inputs["Roughness"].default_value = 0.90
        bg.data.materials.append(m_bg)

        import mathutils

        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        bg_node = world.node_tree.nodes.get("Background")
        if bg_node:
            bg_node.inputs[0].default_value = (0.045, 0.055, 0.072, 1.0)
            bg_node.inputs[1].default_value = 0.55

        # 1. Strong Raking Directional Key Light from Upper-Left at ~35° Elevation!
        #    Ray direction `( +0.58, -0.58, -0.573 )` = 35° above XY plane from upper-left (`-X, +Y`)!
        sun_d = bpy.data.lights.new("RakingKeySun", "SUN")
        sun_d.energy = 3.15
        sun_d.angle = math.radians(6.2)
        sun_d.color = (1.0, 0.96, 0.90)
        sun_o = bpy.data.objects.new("RakingKeySun", sun_d)
        scene.collection.objects.link(sun_o)
        sun_o.location = (-260.0, 260.0, 260.0)
        sun_o.rotation_euler = mathutils.Vector((0.58, -0.58, -0.573)).to_track_quat("-Z", "Y").to_euler()

        def add_aimed_area(nm: str, loc: tuple[float, float, float], target: tuple[float, float, float], energy: float, sz: float, col):
            ld = bpy.data.lights.new(nm, "AREA")
            ld.energy = energy
            ld.size = sz
            ld.color = col
            lo = bpy.data.objects.new(nm, ld)
            scene.collection.objects.link(lo)
            lo.location = loc
            direction = mathutils.Vector(target) - mathutils.Vector(loc)
            lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

        # 2. Cool Opposite Rim Light (Lower-Right at low elevation to highlight 12mm vertical sidewalls!)
        add_aimed_area("CoolRimRight", (340.0, -250.0, 145.0), (0.0, 0.0, 6.0), 135000.0, 180.0, (0.72, 0.86, 1.0))
        # 3. Gentle Overhead Studio Fill so dark recesses stay legible without washing out step shadows!
        add_aimed_area("SoftTopFill", (-40.0, -40.0, 460.0), (0.0, 0.0, 4.0), 68000.0, 380.0, (0.96, 0.97, 1.0))

        for lbl, lx in (("2-COLOR", -168.0), ("4-COLOR", 38.0)):
            cu = bpy.data.curves.new(f"Lbl_{lbl}", "FONT")
            cu.body = lbl
            cu.font = font_obj
            cu.size = 15.0
            cu.align_x = "CENTER"
            cu.align_y = "CENTER"
            cu.extrude = 1.2
            ob = bpy.data.objects.new(f"Lbl_{lbl}", cu)
            bpy.context.collection.objects.link(ob)
            ob.location = (lx, 146.0, 2.5)
            ml = bpy.data.materials.new(f"ML_{lbl}")
            ml.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.95, 0.96, 0.99, 1.0)
            ob.data.materials.append(ml)

        # 4. 27.5° 3/4 Perspective Hero Camera (Shows 12.0 mm Vertical Sidewalls & Tier Relief!)
        cd = bpy.data.cameras.new("Cam")
        cd.type = "PERSP"
        cd.lens = 72.0
        cm = bpy.data.objects.new("Cam", cd)
        scene.collection.objects.link(cm)
        tilt_rad = math.radians(27.5)
        dist_cam = 855.0
        target_y, target_z = -2.0, 5.0
        cm.location = (0.0, target_y - dist_cam * math.sin(tilt_rad), target_z + dist_cam * math.cos(tilt_rad))
        cm.rotation_euler = (tilt_rad, 0.0, 0.0)
        scene.camera = cm
        return scene

    def build_palette():
        return {
            "royal":      make_pla_mat("Royal",     (0.038, 0.115, 0.44,  1.0), rough=0.33, metal=0.05),
            "navy":       make_pla_mat("Navy",      (0.032, 0.055, 0.145, 1.0), rough=0.34, metal=0.06),
            "slate":      make_pla_mat("Slate",     (0.052, 0.072, 0.115, 1.0), rough=0.34, metal=0.08),
            "charcoal":   make_pla_mat("Charcoal",  (0.045, 0.048, 0.056, 1.0), rough=0.34, metal=0.12),
            "gold":       make_pla_mat("Gold",      (0.80,  0.58,  0.19,  1.0), rough=0.26, metal=0.28),
            "crimson":    make_pla_mat("Crimson",   (0.46,  0.055, 0.075, 1.0), rough=0.32, metal=0.05),
            "cream":      make_pla_mat("Cream",     (0.95,  0.91,  0.82,  1.0), rough=0.28, metal=0.02),
            "fgreen":     make_pla_mat("FGreen",    (0.026, 0.165, 0.095, 1.0), rough=0.34, metal=0.05),
            "emerald":    make_pla_mat("Emerald",   (0.022, 0.185, 0.088, 1.0), rough=0.33, metal=0.05),
            "copper":     make_pla_mat("Copper",    (0.68,  0.38,  0.22,  1.0), rough=0.27, metal=0.30),
            "cedar":      make_pla_mat("Cedar",     (0.36,  0.18,  0.085, 1.0), rough=0.36, metal=0.04),
            "orange":     make_pla_mat("Orange",    (0.78,  0.25,  0.065, 1.0), rough=0.30, metal=0.08),
            "rose_dk":    make_pla_mat("RoseDk",    (0.46,  0.11,  0.20,  1.0), rough=0.32, metal=0.05),
            "blush":      make_pla_mat("Blush",     (0.86,  0.56,  0.62,  1.0), rough=0.29, metal=0.04),
            "white":      make_pla_mat("White",     (0.95,  0.96,  0.98,  1.0), rough=0.27, metal=0.02),
        }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    POS_TL, POS_TR, POS_BL, POS_BR = (-98.0, 68.0), (98.0, 70.0), (-98.0, -76.0), (98.0, -76.0)
    only_sports = ("--only-sports" in sys.argv)
    only_tailgate = ("--only-tailgate" in sys.argv)

    if not only_sports and not only_tailgate:
        # =========================================================================
        # SHEET 1: `19_MW_Sheet1_Office_Humor_2x2.png`
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s1_tl = build_themed_medallion(fnt, "S1TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",        "Coffee & Calendar", "SURVIVED THAT MEETING", "COULD HAVE BEEN", "AN EMAIL", pw=134.0, two_color_mode=True)
        s1_tr = build_themed_medallion(fnt, "S1TR", "Octagon", "Circular Seal",     "Studded",        "Vertical Pinstripes", "Thumbs Up Seal",    "PARTICIPATION",         "AWARD",           "I WAS PHYSICALLY THERE", pw=152.0)
        s1_bl = build_themed_medallion(fnt, "S1BL", "Oval",    "Dual Ribbon Frame", "Gear Cog",       "Diamond Plate",       "Skeptical Mask",    "SOCIALLY ACCEPTABLE",   "",                "FOR A FEW HOURS", pw=152.0)
        s1_br = build_themed_medallion(fnt, "S1BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "PCB Circuit",         "Chores Trio",       "ADULTED TODAY",         "I DID THE BARE MINIMUM", "WANT A MEDAL", pw=152.0)

        place_medallion(s1_tl, P["royal"],    P["gold"],   P["royal"],  P["gold"],  *POS_TL)
        place_medallion(s1_tr, P["slate"],    P["gold"],   P["crimson"],P["cream"], *POS_TR)
        place_medallion(s1_bl, P["fgreen"],   P["copper"], P["cedar"],  P["copper"],*POS_BL)
        place_medallion(s1_br, P["charcoal"], P["gold"],   P["orange"], P["cream"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[0])
        bpy.ops.render.render(write_still=True)

        # =========================================================================
        # SHEET 2: `20_MW_Sheet2_Workplace_Awards_2x2.png`
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s2_tl = build_themed_medallion(fnt, "S2TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",        "Trophy & Laurels",   "EMPLOYEE OF THE MONTH", "TOP PERFORMER", "#01", pw=134.0, two_color_mode=True)
        s2_tr = build_themed_medallion(fnt, "S2TR", "Octagon", "Circular Seal",     "Studded",        "Vertical Pinstripes", "Sales Growth Chart", "SALES MVP",             "TOP CLOSER",    "Q4 CHAMP", pw=152.0)
        s2_bl = build_themed_medallion(fnt, "S2BL", "Oval",    "Dual Ribbon Frame", "Gear Cog",       "Diamond Plate",       "Safety Hard Hat",    "SAFETY CHAMP",          "",              "ZERO INCIDENTS", pw=152.0)
        s2_br = build_themed_medallion(fnt, "S2BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "PCB Circuit",         "IT Tools Trio",      "IT SUPPORT",            "TECH WIZARD",   "FIXED IT", pw=152.0)

        place_medallion(s2_tl, P["royal"],    P["gold"],   P["royal"],  P["gold"],  *POS_TL)
        place_medallion(s2_tr, P["slate"],    P["gold"],   P["crimson"],P["cream"], *POS_TR)
        place_medallion(s2_bl, P["fgreen"],   P["copper"], P["cedar"],  P["copper"],*POS_BL)
        place_medallion(s2_br, P["charcoal"], P["gold"],   P["orange"], P["cream"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[1])
        bpy.ops.render.render(write_still=True)

        # =========================================================================
        # SHEET 3: `21_MW_Sheet3_STEM_Baking_Gaming_2x2.png`
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s3_tl = build_themed_medallion(fnt, "S3TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",        "Atom & DNA",             "SCIENCE OLYMPIAD", "PHYSICS",        "#01", pw=134.0, two_color_mode=True)
        s3_tr = build_themed_medallion(fnt, "S3TR", "Octagon", "Circular Seal",     "Studded",        "Vertical Pinstripes", "Chef Hat & Rolling Pin", "BAKING CHAMP",     "BREAD & PASTRY", "BEST IN SHOW", pw=152.0)
        s3_bl = build_themed_medallion(fnt, "S3BL", "Oval",    "Dual Ribbon Frame", "Gear Cog",       "Diamond Mesh",        "Robotic Arm & Gears",    "ROBOTICS TEAM",    "",               "COACH / #305", pw=152.0)
        s3_br = build_themed_medallion(fnt, "S3BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "Pixel Matrix",        "Gamer Controls",         "GAMING CLUB",      "MVP / LEVEL 99", "LAN PARTY", pw=152.0)

        place_medallion(s3_tl, P["royal"],  P["gold"],   P["royal"],  P["gold"],  *POS_TL)
        place_medallion(s3_tr, P["slate"],  P["gold"],   P["crimson"],P["cream"], *POS_TR)
        place_medallion(s3_bl, P["fgreen"], P["copper"], P["cedar"],  P["copper"],*POS_BL)
        place_medallion(s3_br, P["navy"],   P["gold"],   P["orange"], P["white"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[2])
        bpy.ops.render.render(write_still=True)

        # =========================================================================
        # SHEET 4: `22_MW_Sheet4_Band_And_Theater_2x2.png`
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s4_tl = build_themed_medallion(fnt, "S4TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",   "Trumpet & Sticks",     "MARCHING BAND", "TRUMPET",  "#01", pw=134.0, two_color_mode=True)
        s4_tr = build_themed_medallion(fnt, "S4TR", "Octagon", "Icon Showcase",     "Studded",        "Stage Curtains", "Comedy Tragedy Masks", "THE MUSICAL",   "CAST",     "STAGE CREW", pw=152.0)
        s4_bl = build_themed_medallion(fnt, "S4BL", "Oval",    "Dual Ribbon Frame", "Gear Cog",       "Woodgrain",      "Comedy Tragedy Masks", "SPRING PLAY",   "",         "LEAD", pw=152.0)
        s4_br = build_themed_medallion(fnt, "S4BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "Stage Curtains", "Music Staff & Notes",  "FALL MUSICAL",  "DIRECTOR", "STARRING ROLE", t_sub="CREW", pw=152.0)

        place_medallion(s4_tl, P["crimson"],  P["gold"],   P["crimson"], P["gold"],  *POS_TL)
        place_medallion(s4_tr, P["slate"],    P["gold"],   P["crimson"], P["cream"], *POS_TR)
        place_medallion(s4_bl, P["fgreen"],   P["copper"], P["cedar"],   P["copper"],*POS_BL)
        place_medallion(s4_br, P["charcoal"], P["gold"],   P["crimson"], P["cream"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[3])
        bpy.ops.render.render(write_still=True)

        # =========================================================================
        # SHEET 5: `23_MW_Sheet5_Bride_Camp_Rockstar_2x2.png`
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s5_tl = build_themed_medallion(fnt, "S5TL", "Scalloped Heart",   "Wedding Rosette", "Floral Vine",        "Diamond Mesh", "Wedding Rings & Florals", "",            "BRIDE",       "MRS. DAVIS",     t_sub="EST. 2026",  pw=136.0, two_color_mode=True)
        s5_tr = build_themed_medallion(fnt, "S5TR", "Starburst Rosette", "Wedding Rosette", "Studded",            "Diamond Mesh", "Floral Stars",            "SARA",        "BRIDESMAID",  "MAID OF HONOR",  t_sub="TEAM BRIDE", pw=138.0)
        s5_bl = build_themed_medallion(fnt, "S5BL", "Oval",              "Classic Varsity", "Double Beveled",     "Woodgrain",    "Pine Trees & Mountains",  "EXPLORE",     "CAMP COOPER", "#01",            t_sub="OUTDOORS",   pw=152.0)
        s5_br = build_themed_medallion(fnt, "S5BR", "Banner",            "Classic Varsity", "Industrial Gussets", "Diamond Mesh", "Guitar & Music Notes",    "BAND MEMBER", "ROCKSTAR",    "GUITAR",         t_sub="STAFF",      pw=150.0)

        place_medallion(s5_tl, P["rose_dk"],  P["gold"],     P["rose_dk"], P["gold"],  *POS_TL)
        place_medallion(s5_tr, P["slate"],    P["gold"],     P["blush"],   P["white"], *POS_TR)
        place_medallion(s5_bl, P["fgreen"],   P["copper"],   P["cedar"],   P["cream"], *POS_BL)
        place_medallion(s5_br, P["charcoal"], P["gold"],     P["crimson"], P["cream"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[4])
        bpy.ops.render.render(write_still=True)

        # =========================================================================
        # SHEET 6: `24_MW_Sheet6_Athletic_Sports_2x2.png` (Pendant-Only, Trademark-Clean!)
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s6_tl = build_themed_medallion(fnt, "S6TL", "Shield",  "Classic Varsity", "Double Beveled",     "Diamond Mesh",     "Baseball",           "ALL-STAR",   "SLUGGER", "#07",   pw=134.0, two_color_mode=True)
        s6_tr = build_themed_medallion(fnt, "S6TR", "Octagon", "Classic Varsity", "Studded",            "Concentric Steps", "Faceted Star",       "TOURNAMENT", "MVP",     "2026",  pw=146.0)
        s6_bl = build_themed_medallion(fnt, "S6BL", "Oval",    "Classic Varsity", "Double Beveled",     "Diamond Mesh",     "Crest Shield",       "GAME DAY",   "CAPTAIN", "#24",   pw=152.0)
        s6_br = build_themed_medallion(fnt, "S6BR", "Banner",  "Classic Varsity", "Industrial Gussets", "Smooth",           "Crest Shield Plain", "VARSITY",    "CHAMPS",  "COACH", pw=150.0)

        place_medallion(s6_tl, P["emerald"],  P["gold"],   P["emerald"], P["gold"],  *POS_TL)
        place_medallion(s6_tr, P["charcoal"], P["gold"],   P["crimson"], P["cream"], *POS_TR)
        place_medallion(s6_bl, P["navy"],     P["gold"],   P["royal"],   P["gold"],  *POS_BL)
        place_medallion(s6_br, P["charcoal"], P["orange"], P["crimson"], P["cream"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[5])
        bpy.ops.render.render(write_still=True)

    if not only_tailgate:
        # =========================================================================
        # SHEET 7: `26_MW_Sheet7_Major_Sports_Field_2x2.png` (Baseball, Football, Soccer, Lacrosse)
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s7_tl = build_themed_medallion(fnt, "S7TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",        "Baseball Showcase", "ALL-STAR BASEBALL", "HOME RUN",   "SLUGGER",     pw=134.0, two_color_mode=True)
        s7_tr = build_themed_medallion(fnt, "S7TR", "Octagon", "Icon Showcase",     "Studded",        "Vertical Pinstripes", "Football",          "FRIDAY NIGHT",      "TOUCHDOWN",  "GRIDIRON #1", pw=152.0)
        s7_bl = build_themed_medallion(fnt, "S7BL", "Oval",    "Dual Ribbon Frame", "Double Beveled", "Diamond Mesh",        "Soccer",            "CLUB SOCCER",       "",           "STRIKER #10", pw=152.0)
        s7_br = build_themed_medallion(fnt, "S7BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "Diamond Plate",       "Lacrosse",          "VARSITY LACROSSE",  "LAX CHAMPS", "MIDFIELD",    pw=152.0)

        place_medallion(s7_tl, P["royal"],    P["gold"], P["royal"],   P["gold"],  *POS_TL)
        place_medallion(s7_tr, P["charcoal"], P["gold"], P["cedar"],   P["white"], *POS_TR)
        place_medallion(s7_bl, P["fgreen"],   P["gold"], P["emerald"], P["white"], *POS_BL)
        place_medallion(s7_br, P["navy"],     P["gold"], P["orange"],  P["white"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[6])
        bpy.ops.render.render(write_still=True)

        # =========================================================================
        # SHEET 8: `27_MW_Sheet8_Major_Sports_Court_Ice_2x2.png` (Cheer, Basketball, Ice Hockey, Volleyball)
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s8_tl = build_themed_medallion(fnt, "S8TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",  "Cheer",      "VARSITY CHEER",    "HIT ZERO",   "SPIRIT CHAMP", pw=134.0, two_color_mode=True)
        s8_tr = build_themed_medallion(fnt, "S8TR", "Octagon", "Icon Showcase",     "Studded",        "Diamond Mesh",  "Basketball", "HOOPS TOURNAMENT", "BUCKETS",    "COURT MVP",    pw=152.0)
        s8_bl = build_themed_medallion(fnt, "S8BL", "Oval",    "Dual Ribbon Frame", "Gear Cog",       "Diamond Plate", "Hockey",     "VARSITY HOCKEY",   "",           "HAT TRICK",    pw=152.0)
        s8_br = build_themed_medallion(fnt, "S8BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "Diamond Mesh",  "Volleyball", "CLUB VOLLEYBALL",  "ACE LEADER", "CHAMPS",       pw=152.0)

        place_medallion(s8_tl, P["crimson"],  P["gold"], P["crimson"], P["gold"],  *POS_TL)
        place_medallion(s8_tr, P["navy"],     P["gold"], P["orange"],  P["white"], *POS_TR)
        place_medallion(s8_bl, P["slate"],    P["gold"], P["royal"],   P["white"], *POS_BL)
        place_medallion(s8_br, P["charcoal"], P["gold"], P["royal"],   P["white"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[7])
        bpy.ops.render.render(write_still=True)

        # =========================================================================
        # SHEET 9: `28_MW_Sheet9_Major_Sports_Mat_Track_Softball_2x2.png` (Softball, Wrestling, Gymnastics, Track)
        # =========================================================================
        fnt = clear_scene()
        P = build_palette()
        s9_tl = build_themed_medallion(fnt, "S9TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",        "Softball",   "FASTPITCH SOFTBALL", "GRAND SLAM", "#14",       pw=134.0, two_color_mode=True)
        s9_tr = build_themed_medallion(fnt, "S9TR", "Octagon", "Circular Seal",     "Studded",        "Vertical Pinstripes", "Wrestling",  "STATE WRESTLING",    "PIN LEADER", "MAT CHAMP", pw=152.0)
        s9_bl = build_themed_medallion(fnt, "S9BL", "Oval",    "Dual Ribbon Frame", "Floral Vine",    "Diamond Mesh",        "Gymnastics", "ALL-AROUND",         "",           "10.0 CHAMP",pw=152.0)
        s9_br = build_themed_medallion(fnt, "S9BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "Vertical Pinstripes", "Track",      "TRACK & FIELD",      "NEW PR",     "VARSITY",   pw=152.0)

        place_medallion(s9_tl, P["fgreen"],  P["gold"], P["fgreen"],  P["gold"],  *POS_TL)
        place_medallion(s9_tr, P["slate"],   P["gold"], P["crimson"], P["cream"], *POS_TR)
        place_medallion(s9_bl, P["rose_dk"], P["gold"], P["blush"],   P["white"], *POS_BL)
        place_medallion(s9_br, P["navy"],    P["gold"], P["crimson"], P["white"], *POS_BR)

        sc = setup_pendant_only_studio(fnt)
        sc.render.filepath = str(OUT_DIR / SHEET_FILES[8])
        bpy.ops.render.render(write_still=True)

    # =========================================================================
    # SHEET 10: `29_MW_Sheet10_Fan_And_Tailgating_2x2.png` (#1 Foam Finger, Grill Master, Cheers Mugs, Cornhole)
    # =========================================================================
    fnt = clear_scene()
    P = build_palette()
    s10_tl = build_themed_medallion(fnt, "S10TL", "Shield",  "Icon Showcase",     "Double Beveled", "Diamond Mesh",        "Foam Finger #1",         "GAME DAY SUPERFAN",   "#1 FAN",         "LOUD & PROUD",    pw=134.0, two_color_mode=True)
    s10_tr = build_themed_medallion(fnt, "S10TR", "Octagon", "Circular Seal",     "Studded",        "Vertical Pinstripes", "Tailgate Kettle Grill",  "TAILGATE CAPTAIN",    "GRILL MASTER",   "PARKING LOT MVP", pw=152.0)
    s10_bl = build_themed_medallion(fnt, "S10BL", "Oval",    "Dual Ribbon Frame", "Gear Cog",       "Diamond Mesh",        "Tailgate Cheers Mugs",   "TAILGATE CREW",       "",               "PRE-GAME LEGEND", pw=152.0)
    s10_br = build_themed_medallion(fnt, "S10BR", "Banner",  "Icon Showcase",     "Tech Clamps",    "Vertical Pinstripes", "Cornhole Boards & Bags", "TAILGATE TOURNAMENT", "CORNHOLE CHAMP", "AIR MAIL",        pw=152.0)

    place_medallion(s10_tl, P["royal"],    P["gold"], P["royal"],   P["gold"],  *POS_TL)
    place_medallion(s10_tr, P["charcoal"], P["gold"], P["crimson"], P["cream"], *POS_TR)
    place_medallion(s10_bl, P["fgreen"],   P["gold"], P["cedar"],   P["cream"], *POS_BL)
    place_medallion(s10_br, P["navy"],     P["gold"], P["orange"],  P["white"], *POS_BR)

    sc = setup_pendant_only_studio(fnt)
    sc.render.filepath = str(OUT_DIR / SHEET_FILES[9])
    bpy.ops.render.render(write_still=True)

    print("[AllThemes] Completed Showcase Sheets!")


if __name__ == "__main__":
    if "--in-blender" in sys.argv:
        run_blender()
    else:
        from blender_auto_decimate import find_blender_exe

        extra = [fl for fl in ("--only-sports", "--only-tailgate") if fl in sys.argv]
        cmd = [
            find_blender_exe(),
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--in-blender",
            *extra,
        ]
        rc = subprocess.run(cmd, check=True).returncode
        dl_r = Path.home() / "Downloads" / "HypeChain_Renders"
        dl_r.mkdir(parents=True, exist_ok=True)
        target_files = (
            [SHEET_FILES[9]] if "--only-tailgate" in sys.argv else
            SHEET_FILES[6:] if "--only-sports" in sys.argv else
            SHEET_FILES
        )
        for fn in target_files:
            shutil.copy2(OUT_DIR / fn, BAIL_DIR / fn)
            shutil.copy2(OUT_DIR / fn, dl_r / fn)
        sys.exit(rc)
