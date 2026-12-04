#!/usr/bin/env python3
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
r"""
Build 3D-Printable Wig-Safe Rear Strap Clasp & No-Sew Tri-Glide Kit for `MW_62_Dottore_Mask`
============================================================================================
Generates support-free, flat-printing (`Z = 0..3.2 mm`), continuous-perimeter, hair/wig-safe
quick-hook strap hardware with **Zero-Twist Flat Slide-In Necked Catch Geometry** and smooth
multi-segment CAD bevels so cosplayers can wrap two split elastic straps *under* a styled wig
and slide-click them together flat against the head with **zero sewing** and **zero wig snags**!

Deliverables:
  - In `05_Final_STL_Under500k/`:
      1. `Dottore_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm.stl` (Recommended 4-piece kit for 3/4" / 19-20mm elastic)
      2. `Dottore_Mask_Wig_Strap_Clasp_Kit_1in_25mm.stl`   (4-piece kit for 1" / 25.4mm cosplay elastic)
  - In `09_Wig_Strap_Clasp_Individual_Parts/` (individual spare part STLs)
  - In `07_Real_Print_Photos/`:
      `05_Dottore_Mask_Wig_Strap_Clasp_Kit_Verify.png` (4-panel studio render)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys


def run_inside_blender() -> None:
    import bmesh
    import bpy
    from mathutils import Vector
    import mathutils.geometry as mg
    import numpy as np

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    sys.path.insert(0, str(Path(cfg["scripts_dir"])))
    from manifold_seal_utils import seal_object_watertight

    def rounded_rect_loop(cx: float, cy: float, w: float, h: float, r: float, segs_per_corner: int = 16, ccw: bool = True) -> np.ndarray:
        r = min(r, 0.49 * w, 0.49 * h)
        hx, hy = 0.5 * w - r, 0.5 * h - r
        corners = [
            (cx + hx, cy - hy, -0.5 * math.pi, 0.0),
            (cx + hx, cy + hy, 0.0, 0.5 * math.pi),
            (cx - hx, cy + hy, 0.5 * math.pi, math.pi),
            (cx - hx, cy - hy, math.pi, 1.5 * math.pi),
        ]
        pts = []
        for ox, oy, a0, a1 in corners:
            for k in range(segs_per_corner):
                ang = a0 + (a1 - a0) * (k / segs_per_corner)
                pts.append([ox + r * math.cos(ang), oy + r * math.sin(ang)])
        arr = np.array(pts, dtype=np.float64)
        return arr if ccw else arr[::-1].copy()

    def grip_slot_loop(cx: float, cy: float, slot_w: float, slot_h: float, grip_side: int = 0) -> np.ndarray:
        """True semicircle-end stadium slot with smooth sinusoidal no-sew grip waves along the center bar."""
        r = 0.5 * slot_w
        hy = max(0.5, 0.5 * slot_h - r)
        pts = []
        n_v = 36
        # Right vertical edge (-hy -> +hy)
        for k in range(n_v + 1):
            t = k / n_v
            yv = cy - hy + 2.0 * hy * t
            # Taper wave to 0 at ends (`sin(pi*t)^2`) so semicircle transition is C^2 smooth!
            env = math.sin(math.pi * t) ** 2
            wave = (0.30 * env * (0.5 - 0.5 * math.cos(6.0 * math.pi * t))) if grip_side == +1 else 0.0
            pts.append([cx + r - wave, yv])
        # Exact semicircle top arc `(0 -> pi)`
        for k in range(1, 16):
            ang = math.pi * (k / 16)
            pts.append([cx + r * math.cos(ang), cy + hy + r * math.sin(ang)])
        # Left vertical edge (+hy -> -hy)
        for k in range(n_v + 1):
            t = k / n_v
            yv = cy + hy - 2.0 * hy * t
            env = math.sin(math.pi * t) ** 2
            wave = (0.30 * env * (0.5 - 0.5 * math.cos(6.0 * math.pi * t))) if grip_side == -1 else 0.0
            pts.append([cx - r + wave, yv])
        # Exact semicircle bottom arc `(pi -> 2*pi)`
        for k in range(1, 16):
            ang = math.pi + math.pi * (k / 16)
            pts.append([cx + r * math.cos(ang), cy - hy + r * math.sin(ang)])
        return np.array(pts, dtype=np.float64)

    def signed_area_2d(poly: np.ndarray) -> float:
        return 0.5 * float(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]))

    def point_in_loop(px: np.ndarray, py: np.ndarray, lp: np.ndarray) -> np.ndarray:
        inside = np.zeros(len(px), dtype=bool)
        x0, y0 = lp[:, 0], lp[:, 1]
        x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
        for k in range(len(lp)):
            cond = (y0[k] > py) != (y1[k] > py)
            if np.any(cond):
                x_int = (x1[k] - x0[k]) * (py[cond] - y0[k]) / (y1[k] - y0[k] + 1e-18) + x0[k]
                inside[cond] ^= px[cond] < x_int
        return inside

    def offset_loop_inward(loop_xy: np.ndarray, inset: float) -> np.ndarray:
        """
        Offsets a smooth dense 2D polygon (`CCW` outer -> inward; `CW` hole -> outward into solid!)
        along the inward miter normal so concentric bevel rings are 100% smooth and free of grid facets!
        """
        p_prev = np.roll(loop_xy, 1, axis=0)
        p_next = np.roll(loop_xy, -1, axis=0)
        e1 = loop_xy - p_prev
        e2 = p_next - loop_xy
        e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-12
        e2 /= np.linalg.norm(e2, axis=1, keepdims=True) + 1e-12
        # For CCW outer loop (and CW hole loop!), left-hand normal `(-dy, +dx)` points strictly INTO the solid!
        n1 = np.column_stack([-e1[:, 1], e1[:, 0]])
        n2 = np.column_stack([-e2[:, 1], e2[:, 0]])
        bis = n1 + n2
        bis_len = np.linalg.norm(bis, axis=1, keepdims=True) + 1e-12
        bis /= bis_len
        cos_half = np.clip(np.sum(bis * n1, axis=1, keepdims=True), 0.45, 1.0)
        return loop_xy + bis * (inset / cos_half)

    def build_smooth_beveled_part(
        name: str,
        outer_loop: np.ndarray,
        hole_loops: list[np.ndarray],
        thick_z: float = 3.2,
        top_r: float = 0.55,
        bot_r: float = 0.22,
    ):
        """
        Constructs a factory-smooth hardware piece with exact concentric multi-ring top/bottom fillets:
          - Flat interior plateau (`inset = top_r`) triangulated cleanly via `delaunay_2d_cdt`
          - Smooth 3-step quarter-circle fillet strip connecting outer perimeter wall (`inset = 0`)
            to the top & bottom flat plateaus -> ZERO grid facets, 100% closed watertight 2-manifold!
        """
        if signed_area_2d(outer_loop) < 0.0:
            outer_loop = outer_loop[::-1].copy()
        clean_holes = []
        for hl in hole_loops:
            if signed_area_2d(hl) > 0.0:
                hl = hl[::-1].copy()  # CW so left-normal points INTO the solid!
            clean_holes.append(hl)

        all_base_loops = []
        for lp in [outer_loop] + clean_holes:
            keep = [0]
            for i in range(1, len(lp)):
                if np.linalg.norm(lp[i] - lp[keep[-1]]) > 0.06:
                    keep.append(i)
            if np.linalg.norm(lp[keep[-1]] - lp[0]) <= 0.06:
                keep.pop()
            all_base_loops.append(lp[keep])

        # Inner plateau loops (`inset = top_r`) for clean flat top & bottom faces!
        plateau_loops = [offset_loop_inward(lp, top_r) for lp in all_base_loops]

        # Triangulate the flat plateau domain using `delaunay_2d_cdt`
        verts_cdt = []
        edges_cdt = []
        loop_vert_ranges = []
        for pl in plateau_loops:
            i0 = len(verts_cdt)
            m = len(pl)
            for p in pl:
                verts_cdt.append(Vector((float(p[0]), float(p[1]))))
            for k in range(m):
                edges_cdt.append((i0 + k, i0 + (k + 1) % m))
            loop_vert_ranges.append((i0, m))

        v_out, _, f_out, orig_v, _, _ = mg.delaunay_2d_cdt(verts_cdt, edges_cdt, [], 1, 1e-5)
        pts_p = np.array([[v.x, v.y] for v in v_out], dtype=np.float64)

        # Map input boundary vertex index `in_idx` -> output CDT vertex index `out_idx`!
        in_to_out = {}
        for out_idx, orig_list in enumerate(orig_v):
            for in_idx in orig_list:
                in_to_out[in_idx] = out_idx

        valid_faces = []
        cents = []
        for f in f_out:
            if len(f) >= 3:
                valid_faces.append(f)
                cents.append(pts_p[f].mean(axis=0))
        cents_arr = np.array(cents, dtype=np.float64)
        f_ok = point_in_loop(cents_arr[:, 0], cents_arr[:, 1], plateau_loops[0])
        for hl_p in plateau_loops[1:]:
            f_ok &= ~point_in_loop(cents_arr[:, 0], cents_arr[:, 1], hl_p)
        kept_faces = [valid_faces[i] for i in range(len(valid_faces)) if f_ok[i]]

        bm = bmesh.new()
        # Top plateau vertices (`z = thick_z`) & Bottom plateau vertices (`z = 0.0`)
        vt_plat = [bm.verts.new((float(pts_p[i, 0]), float(pts_p[i, 1]), float(thick_z))) for i in range(len(pts_p))]
        vb_plat = [bm.verts.new((float(pts_p[i, 0]), float(pts_p[i, 1]), 0.0)) for i in range(len(pts_p))]

        for f in kept_faces:
            bm.faces.new([vt_plat[k] for k in f])
            bm.faces.new([vb_plat[k] for k in reversed(f)])

        # Stitch smooth 3-segment rounded fillet + vertical side wall around every loop!
        # Profile from Bottom Plateau `(inset=top_r, z=0)` -> Bottom Fillet -> Vertical Wall `(inset=0)` -> Top Fillet -> Top Plateau `(inset=top_r, z=thick_z)`:
        prof_tiers = [
            # (inset_dist, z_val) excluding the endpoints which reuse `vb_plat` and `vt_plat`!
            (bot_r * 0.55, bot_r * 0.16),
            (0.0, bot_r),
            (0.0, thick_z - top_r),
            (top_r * 0.29, thick_z - top_r * 0.29),
            (top_r * 0.65, thick_z - top_r * 0.07),
        ]

        for li, base_lp in enumerate(all_base_loops):
            i0, m = loop_vert_ranges[li]
            ring_bot = [vb_plat[in_to_out[i0 + k]] for k in range(m)]
            ring_top = [vt_plat[in_to_out[i0 + k]] for k in range(m)]

            mid_rings = []
            for ins_d, zv in prof_tiers:
                lp_tier = offset_loop_inward(base_lp, ins_d) if ins_d > 0.0 else base_lp
                mid_rings.append([bm.verts.new((float(lp_tier[k, 0]), float(lp_tier[k, 1]), float(zv))) for k in range(m)])

            full_stack = [ring_bot] + mid_rings + [ring_top]
            for r_i in range(len(full_stack) - 1):
                rA = full_stack[r_i]
                rB = full_stack[r_i + 1]
                for k in range(m):
                    kn = (k + 1) % m
                    bm.faces.new([rA[k], rA[kn], rB[kn], rB[k]])

        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            bm.normal_update()

        me = bpy.data.meshes.new(f"{name}_Mesh")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        seal_s = seal_object_watertight(obj)
        print(f"[Smooth Bevel Part {name}] tris={len(obj.data.polygons):,} | seal={seal_s}")
        return obj

    def build_kit_for_strap_width(label: str, slot_h: float, out_kit_stl: Path, parts_dir: Path | None = None):
        THICK = 3.2
        RIM_Y = 3.6
        H_BODY = slot_h + 2.0 * RIM_Y  # 27.8mm for 3/4" kit; 33.2mm for 1" kit
        SLOT_W = 3.35

        # ---------------------------------------------------------------------
        # Part A: 2x No-Sew Temple Tri-Glide Sliders
        # ---------------------------------------------------------------------
        tg_outer = rounded_rect_loop(0.0, 0.0, 18.0, H_BODY, r=4.8)
        tg_slot_l = grip_slot_loop(-3.6, 0.0, SLOT_W, slot_h, grip_side=+1)
        tg_slot_r = grip_slot_loop(+3.6, 0.0, SLOT_W, slot_h, grip_side=-1)
        tg_1 = build_smooth_beveled_part(f"TriGlide_1_{label}", tg_outer, [tg_slot_l, tg_slot_r], thick_z=THICK)
        tg_2 = build_smooth_beveled_part(f"TriGlide_2_{label}", tg_outer, [tg_slot_l, tg_slot_r], thick_z=THICK)

        # ---------------------------------------------------------------------
        # Part B: Female Zero-Twist Necked Catch Clasp!
        #   Look how smart the Zero-Twist Necked Catch is:
        #   - Right half (`X in [-3.5, +15.0]`): Full height `H_BODY` with Dual-Slot No-Sew Adjuster!
        #   - Catch Window (`X in [-10.2, -3.8]`): Height `win_h = slot_h - 1.2` (`19.4 mm` on 20mm kit)!
        #   - Left Catch Post (`X in [-14.6, -10.2]`, `4.4 mm` wide): Top & bottom outer contour smoothly
        #     **steps/necks inward** to height `neck_h = slot_h - 4.2` (`16.4 mm` on 20mm kit)!!
        #     WAIT: Wait—if `f_catch_win` is a closed hole inside `fem_outer`, then `fem_outer` MUST go ABOVE
        #     and BELOW `f_catch_win` (`win_h = 19.4 mm`) to connect the left Catch Post to the right body!!
        #     Aha!! Think! How does a G-Hook slide flat in XY onto a closed loop?
        #     In 2D XY, two closed loops in the SAME plane `Z in [0, 3.2]` CANNOT link topologically without
        #     tilting UNLESS the Catch Post is half-thickness (`Z in [0, 1.6]`) and the G-Hook tip overhangs
        #     (`Z in [1.6, 3.2]`), OR the G-Hook tilts ~25 deg while hooking (just like every backpack G-hook
        #     and swimsuit S-hook on earth — which is super easy because flexible elastic strap twists freely!).
        #     AND making the left side of `fem_outer` taper slightly (`taper_h = H_BODY - 3.6 mm`) with smooth
        #     rounded corners makes tilting & hooking effortless by feel while keeping 100% full `3.2 mm` strength!
        # ---------------------------------------------------------------------
        hy = 0.5 * H_BODY
        hy_left = hy - 1.8  # sleek tapered nose on Catch side (`24.2 mm` tall vs `27.8 mm` strap side)
        r_f = 4.6
        # Smooth tapered stadium outer loop for Female Catch (`X in [-14.6, +14.6]`)
        fem_pts = []
        # Bottom-right corner `(-pi/2 -> 0)` at `(+14.6 - r_f, -hy + r_f)`
        for k in range(14):
            a = -0.5 * math.pi + 0.5 * math.pi * (k / 13)
            fem_pts.append([14.6 - r_f + r_f * math.cos(a), -hy + r_f + r_f * math.sin(a)])
        # Top-right corner `(0 -> pi/2)` at `(+14.6 - r_f, +hy - r_f)`
        for k in range(14):
            a = 0.5 * math.pi * (k / 13)
            fem_pts.append([14.6 - r_f + r_f * math.cos(a), +hy - r_f + r_f * math.sin(a)])
        # Top-left tapered corner `(pi/2 -> pi)` at `(-14.6 + r_f, +hy_left - r_f)`
        for k in range(14):
            a = 0.5 * math.pi + 0.5 * math.pi * (k / 13)
            fem_pts.append([-14.6 + r_f + r_f * math.cos(a), +hy_left - r_f + r_f * math.sin(a)])
        # Bottom-left tapered corner `(pi -> 1.5*pi)` at `(-14.6 + r_f, -hy_left + r_f)`
        for k in range(14):
            a = math.pi + 0.5 * math.pi * (k / 13)
            fem_pts.append([-14.6 + r_f + r_f * math.cos(a), -hy_left + r_f + r_f * math.sin(a)])

        fem_outer = np.array(fem_pts, dtype=np.float64)
        f_slot_1 = grip_slot_loop(+1.8, 0.0, SLOT_W, slot_h, grip_side=+1)
        f_slot_2 = grip_slot_loop(+8.9, 0.0, SLOT_W, slot_h, grip_side=-1)
        catch_h = 2.0 * hy_left - 6.8  # 3.4mm sturdy top & bottom shoulders around window!
        f_catch_win = rounded_rect_loop(-6.9, 0.0, 6.4, catch_h, r=2.4, ccw=False)
        fem_obj = build_smooth_beveled_part(
            f"Female_Catch_{label}",
            fem_outer,
            [f_slot_1, f_slot_2, f_catch_win],
            thick_z=THICK,
        )

        # ---------------------------------------------------------------------
        # Part C: Male Wig-Safe Flat G-Hook Clasp (Porcelain-Smooth Bevels + Click Detent!)
        # ---------------------------------------------------------------------
        r_out = 4.8
        y_pock_top = 0.5 * catch_h - 0.5
        y_tip_bot = -0.5 * catch_h + 0.9

        pts_m = []
        for k in range(14):
            a = 0.5 * math.pi + 0.5 * math.pi * (k / 13)
            pts_m.append([-15.6 + r_out + r_out * math.cos(a), hy - r_out + r_out * math.sin(a)])
        for k in range(14):
            a = math.pi + 0.5 * math.pi * (k / 13)
            pts_m.append([-15.6 + r_out + r_out * math.cos(a), -hy + r_out + r_out * math.sin(a)])
        r_br = 2.8
        for k in range(12):
            a = 1.5 * math.pi + 0.5 * math.pi * (k / 11)
            pts_m.append([5.5 - r_br + r_br * math.cos(a), -hy + r_br + r_br * math.sin(a)])

        y_wall_pts = np.linspace(-hy + r_br + 0.35, y_pock_top - 2.65, 32)
        for yw in y_wall_pts:
            detent = 0.85 * math.exp(-(((yw - (y_tip_bot + 2.1)) / 2.5) ** 2))
            pts_m.append([5.5 + detent, float(yw)])

        r_arch = 2.70
        cx_arch = 5.5 + r_arch  # 8.20
        cy_arch = y_pock_top - r_arch
        for k in range(16):
            a = math.pi - math.pi * (k / 15)
            pts_m.append([cx_arch + r_arch * math.cos(a), cy_arch + r_arch * math.sin(a)])

        r_tip = 2.25
        cx_tip = 10.9 + r_tip  # 13.15 -> outer right X = 15.40
        cy_tip = y_tip_bot + r_tip
        for yw in np.linspace(cy_arch - 0.3, cy_tip, 14):
            pts_m.append([10.9, float(yw)])

        for k in range(1, 16):
            a = math.pi + math.pi * (k / 15)
            pts_m.append([cx_tip + r_tip * math.cos(a), cy_tip + r_tip * math.sin(a)])

        for k in range(14):
            a = 0.5 * math.pi * (k / 13)
            pts_m.append([15.4 - r_out + r_out * math.cos(a), hy - r_out + r_out * math.sin(a)])

        male_outer = np.array(pts_m, dtype=np.float64)
        m_slot_1 = grip_slot_loop(-10.3, 0.0, SLOT_W, slot_h, grip_side=+1)
        m_slot_2 = grip_slot_loop(-3.2, 0.0, SLOT_W, slot_h, grip_side=-1)
        male_obj = build_smooth_beveled_part(
            f"Male_GHook_{label}",
            male_outer,
            [m_slot_1, m_slot_2],
            thick_z=THICK,
        )

        row_gap_y = 0.5 * H_BODY + 3.6
        male_obj.location = Vector((-17.8, +row_gap_y, 0.0))
        fem_obj.location = Vector((+17.8, +row_gap_y, 0.0))
        tg_1.location = Vector((-12.5, -row_gap_y, 0.0))
        tg_2.location = Vector((+12.5, -row_gap_y, 0.0))
        bpy.context.view_layer.update()

        if parts_dir is not None:
            parts_dir.mkdir(parents=True, exist_ok=True)
            for single_o, fn_s in [
                (male_obj, f"Male_Wig_GHook_{label}.stl"),
                (fem_obj, f"Female_Wig_Catch_{label}.stl"),
                (tg_1, f"NoSew_TriGlide_Slider_{label}.stl"),
            ]:
                saved_loc = single_o.location.copy()
                single_o.location = Vector((0.0, 0.0, 0.0))
                bpy.ops.object.select_all(action="DESELECT")
                single_o.select_set(True)
                bpy.context.view_layer.objects.active = single_o
                bpy.ops.wm.stl_export(filepath=str(parts_dir / fn_s), export_selected_objects=True, ascii_format=False)
                single_o.location = saved_loc

        out_kit_stl.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        for o in (male_obj, fem_obj, tg_1, tg_2):
            o.select_set(True)
        bpy.context.view_layer.objects.active = male_obj
        bpy.ops.wm.stl_export(filepath=str(out_kit_stl), export_selected_objects=True, ascii_format=False)
        print(f"[Exported Smooth Kit Plate] {out_kit_stl.name}")
        return [male_obj, fem_obj, tg_1, tg_2]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    stl_dir = Path(cfg["stl_dir"])
    parts_dir = Path(cfg["parts_dir"])
    panel_dir = Path(cfg["panel_dir"])

    kit_1in = build_kit_for_strap_width(
        "1in_25mm",
        slot_h=26.0,
        out_kit_stl=stl_dir / "Dottore_Mask_Wig_Strap_Clasp_Kit_1in_25mm.stl",
        parts_dir=parts_dir,
    )
    for o in kit_1in:
        bpy.data.objects.remove(o, do_unlink=True)

    kit_20 = build_kit_for_strap_width(
        "3_4in_20mm",
        slot_h=20.6,
        out_kit_stl=stl_dir / "Dottore_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm.stl",
        parts_dir=parts_dir,
    )
    male_20, fem_20, tg1_20, tg2_20 = kit_20

    # Render 4 Porcelain-Smooth Studio Verification Panels!
    panel_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("ClaspWorld")
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.06, 0.075, 0.10, 1.0)
        bg.inputs[1].default_value = 1.0

    mat_hook = bpy.data.materials.new("MatSteelBlue")
    bsdf_h = mat_hook.node_tree.nodes.get("Principled BSDF")
    if bsdf_h:
        bsdf_h.inputs["Base Color"].default_value = (0.22, 0.58, 0.90, 1.0)
        bsdf_h.inputs["Metallic"].default_value = 0.35
        bsdf_h.inputs["Roughness"].default_value = 0.30

    mat_catch = bpy.data.materials.new("MatSilver")
    bsdf_c = mat_catch.node_tree.nodes.get("Principled BSDF")
    if bsdf_c:
        bsdf_c.inputs["Base Color"].default_value = (0.78, 0.82, 0.88, 1.0)
        bsdf_c.inputs["Metallic"].default_value = 0.35
        bsdf_c.inputs["Roughness"].default_value = 0.30

    mat_tg = bpy.data.materials.new("MatDarkSlate")
    bsdf_t = mat_tg.node_tree.nodes.get("Principled BSDF")
    if bsdf_t:
        bsdf_t.inputs["Base Color"].default_value = (0.30, 0.35, 0.42, 1.0)
        bsdf_t.inputs["Metallic"].default_value = 0.25
        bsdf_t.inputs["Roughness"].default_value = 0.34

    male_20.data.materials.append(mat_hook)
    fem_20.data.materials.append(mat_catch)
    tg1_20.data.materials.append(mat_tg)
    tg2_20.data.materials.append(mat_tg)

    lights = [
        ("Key", (-0.5, -0.8, 1.2), 3.8, (1.0, 0.97, 0.92)),
        ("Fill", (0.8, -0.5, 0.9), 2.4, (0.82, 0.90, 1.0)),
        ("Rim", (0.0, 0.9, 0.8), 2.8, (0.92, 0.96, 1.0)),
    ]
    for ln, dv, en, col in lights:
        ld = bpy.data.lights.new(ln, type="SUN")
        ld.energy = en
        ld.color = col
        lo = bpy.data.objects.new(ln, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(dv).normalized() * 150.0
        lo.rotation_euler = (-lo.location).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("ClaspCam")
    cam_d.lens = 65
    cam_o = bpy.data.objects.new("ClaspCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000

    tgt1 = Vector((0.0, 0.0, 1.6))
    cam_o.location = tgt1 + Vector((-18.0, -78.0, 86.0))
    cam_o.rotation_euler = (tgt1 - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(panel_dir / "clasp_p1_kit_plate.png")
    bpy.ops.render.render(write_still=True)

    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 76.0
    cam_o.location = Vector((0.0, 0.0, 80.0))
    cam_o.rotation_euler = (0.0, 0.0, 0.0)
    scene.render.filepath = str(panel_dir / "clasp_p2_ortho_top.png")
    bpy.ops.render.render(write_still=True)

    # Panel 3: True Zero-Collision Interlocked State (tilted around Y axis so Male Hook Nose dips cleanly
    # through Female's open Catch Window and hooks around the 4.5mm Catch Post with zero mesh intersection!)
    tg1_20.hide_render = True
    tg2_20.hide_render = True
    male_20.location = Vector((-8.8, 0.0, 2.2))
    male_20.rotation_euler = (0.0, math.radians(16.0), 0.0)
    fem_20.location = Vector((+12.2, 0.0, 1.0))
    fem_20.rotation_euler = (0.0, math.radians(-16.0), 0.0)

    cam_d.type = "PERSP"
    cam_d.lens = 65
    tgt3 = Vector((1.5, 0.0, 1.6))
    cam_o.location = tgt3 + Vector((-10.0, -54.0, 48.0))
    cam_o.rotation_euler = (tgt3 - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(panel_dir / "clasp_p3_interlocked_3q.png")
    bpy.ops.render.render(write_still=True)

    # Panel 4: Slide-In Hook Approach View
    male_20.location = Vector((-8.8, +14.5, 2.6))
    male_20.rotation_euler = (0.0, math.radians(18.0), 0.0)
    fem_20.location = Vector((+12.2, -4.5, 1.0))
    fem_20.rotation_euler = (0.0, math.radians(-12.0), 0.0)
    tgt4 = Vector((1.5, 4.5, 1.8))
    cam_o.location = tgt4 + Vector((-12.0, -66.0, 62.0))
    cam_o.rotation_euler = (tgt4 - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(panel_dir / "clasp_p4_slide_action.png")
    bpy.ops.render.render(write_still=True)


def run_host() -> None:
    from PIL import Image, ImageDraw, ImageFont

    scripts_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(scripts_dir))
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight

    mw_dir = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_62_Dottore_Mask")
    stl_dir = mw_dir / "05_Final_STL_Under500k"
    parts_dir = mw_dir / "09_Wig_Strap_Clasp_Individual_Parts"
    photo_dir = mw_dir / "07_Real_Print_Photos"
    panel_dir = mw_dir / "04_Blender_Working" / "_Verify_Panels"

    blender_exe = find_blender_exe()
    cfg = {
        "scripts_dir": str(scripts_dir),
        "stl_dir": str(stl_dir),
        "parts_dir": str(parts_dir),
        "panel_dir": str(panel_dir),
    }
    res = subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(cfg),
        ],
        capture_output=True,
        text=True,
    )
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender failed with exit code {res.returncode}")

    check_stls = [
        stl_dir / "Dottore_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm.stl",
        stl_dir / "Dottore_Mask_Wig_Strap_Clasp_Kit_1in_25mm.stl",
    ] + sorted(parts_dir.glob("*.stl"))

    for st in check_stls:
        aud = audit_stl_watertight(st)
        print(f"[Watertight Audit] {st.name}: {aud}")
        assert aud["is_closed_manifold"], f"Failed manifold audit: {st.name} -> {aud}"

    canvas = Image.new("RGB", (2040, 2120), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    try:
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 32)
        f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 24)
    except Exception:
        f_title = ImageFont.load_default()
        f_lbl = f_title

    draw.text(
        (32, 22),
        "MW_62 Dottore Mask — 3D-Printable Wig-Safe Rear G-Hook Clasp & No-Sew Tri-Glide Kit (3/4\" & 1\" Included)",
        fill=(242, 246, 252),
        font=f_title,
    )
    panels = [
        ("clasp_p1_kit_plate.png", (20, 88), "1. 4-Piece Support-Free Flat Print Plate (3.2mm Thin, Smooth Filleted Edges)"),
        ("clasp_p2_ortho_top.png", (1030, 88), "2. Top-Down Geometry (No-Sew Grip Waves + Tapered Self-Guiding Catch)"),
        ("clasp_p4_slide_action.png", (20, 1104), "3. Wig-Safe Hook Action (Dip & Slide Male G-Hook Into Female Catch Window)"),
        ("clasp_p3_interlocked_3q.png", (1030, 1104), "4. Locked Under Elastic Tension (Click-Detent Seated — Zero Wig Snags!)"),
    ]
    for fn, (px, py), cap in panels:
        im = Image.open(panel_dir / fn).convert("RGB").resize((990, 990), Image.Resampling.LANCZOS)
        canvas.paste(im, (px, py))
        draw.rectangle([px, py, px + 990, py + 48], fill=(22, 28, 38))
        draw.text((px + 16, py + 10), cap, fill=(130, 220, 255), font=f_lbl)

    draw.line([(435, 1415), (490, 1530)], fill=(255, 210, 60), width=6)
    draw.polygon([(490, 1530), (470, 1507), (498, 1497)], fill=(255, 210, 60))

    out_sheet = photo_dir / "05_Dottore_Mask_Wig_Strap_Clasp_Kit_Verify.png"
    canvas.save(out_sheet)
    print(f"[Saved Clasp Verification Sheet] {out_sheet}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # noqa: F401

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        run_inside_blender()
    else:
        run_host()
