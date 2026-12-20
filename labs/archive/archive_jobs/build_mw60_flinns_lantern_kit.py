#!/usr/bin/env python3
r"""
MW_60 Flinn's Lantern — Full 1:1 Cosplay Scale (333 mm) Modular EmberCore Blue-Flame Kit
========================================================================================
Transforms `MW_60_Flinns_Lantern` (`Flinns_Lantern_v1.stl`) into a 6-part illuminated
cosplay prop & permanent USB-C desk lantern modeled directly on the `MW_35` EmberCore
Holy Hand Grenade architecture (`Adafruit Sparkle Motion Mini ESP32` + `5V WS2812B ECO`
helical LED strip + `Fire2012` Arcane Blue Soulfire firmware):

  0. `Flinns_Lantern_v1.stl` (Backed up at original 150 mm in `04_Blender_Working/`, updated to 333.0 mm)
       Full 1-piece uncut display prop at 1:1 handheld Genshin Impact Lightkeeper scale (`333.0 mm` / `13.1 in`).

  Plate 01 — Opaque Metal Parts (Matte Grey/Black/Silver PLA, ZERO masking tape to paint!):
  1. `Flinns_Lantern_LED_1_Main_Frame_mm.stl` (`249.4 mm` tall — fits `< 250 mm` upright on ALL Bambu printers!)
       - Monolithic load-bearing frame: Uncut Arched Top Bail Handle + Vented Chimney + Riveted Collar +
         Diamond Side Struts + Front 4-Window Beveled Cage + Flat-Base Lower Pedestal.
       - 4 embedded `Ø6.4 × 3.2 mm` Neodymium Magnet Pockets (`6×3 mm` or `6×2 mm`) + 2 tapered locator pins +
         2 integrated printed flex snap-detents on the rear collar bulkheads.
       - Internal top U-cradle & bottom drop-in cup for the Spiral LED Core, front diffuser retention grooves,
         bottom slide-lock dovetail mortise for the Finial Pendant, and a discreet `4.8 × 4.8 mm` rear-bottom
         USB-C cord channel for permanent 24/7 wired desk/wall power.
  2. `Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl` (`~124 mm` tall)
       - Removable Rear 4-Window Beveled Cage Door (`270°` rear mullion + rear equatorial arch + top/bottom
         stepped collar shelves) with matching `4 × Ø6.4 × 3.2 mm` magnet pockets, locator sockets, snap catches,
         rear diffuser retention grooves, and bottom-rear USB-C cord notch.
  3. `Flinns_Lantern_LED_3_Bottom_Finial_Pendant_mm.stl` (`~87 mm` tall, pre-laid FLAT on build plate!)
       - Open-diamond hanging finial with a precision captive dovetail tenon + click-detent that slides from
         `-Y -> +Y` into the underside of `LED_1`'s pedestal (100% mechanically locked against gravity!).
  6. `Flinns_Lantern_LED_6_Spiral_Column_ESP32_Core_mm.stl` (`~121 mm` tall, ZERO supports upright at `Z = 0`!)
       - Straight cylindrical `Ø27.6 mm` helical `WS2812B ECO` LED spool (`10.8 mm` flat bed, `14.8 mm` pitch,
         `45°` support-free ribs, `~27 LEDs` at `60 LEDs/m`) maintaining a **true `10.0–14.3 mm` EmberCore
         diffusion air gap** inside the pear-globe diffusers!
       - Hollow `Ø24.4 mm` dual-zone electronics core:
           * Lower Cradle: Holds **Adafruit Sparkle Motion Mini ESP32** (`31.6 × 19.8 × 7.3 mm`) with USB-C
             pointing straight DOWN into a rear-slotted USB-C plug bay + rear `45°`-arched finger window for
             instant access to the `'0'` Mode Button & JST battery lead when the Magnetic Rear Door pops off!
           * Upper Bay: Holds `150mAh–500mAh` **1S 3.7V LiPo** pouch batteries with `45°` wire/strap slots!

  Plate 02 — Translucent Frosted Glass Parts (Clear / Ice-Blue Translucent PLA or PETG, ZERO supports!):
  4. `Flinns_Lantern_LED_4_Front_Diffuser_Shell_mm.stl` (`1.85 mm` uniform wall, `162°` front pear shell)
  5. `Flinns_Lantern_LED_5_Rear_Diffuser_Shell_mm.stl`  (`1.85 mm` uniform wall, `162°` rear pear shell)
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


# ============================================================================
# PART A: Runs INSIDE Headless Blender 5.2 (`bpy`)
# ============================================================================
def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np

    from manifold_seal_utils import ensure_bmesh_watertight

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    src_stl = Path(cfg["src_stl"])
    out_v1 = Path(cfg["out_v1"])
    out_frame = Path(cfg["out_frame"])
    out_door = Path(cfg["out_door"])
    out_pendant = Path(cfg["out_pendant"])
    out_fdiff = Path(cfg["out_fdiff"])
    out_rdiff = Path(cfg["out_rdiff"])
    out_spiral = Path(cfg["out_spiral"])

    render_cross = Path(cfg["render_cross"])
    render_frontback = Path(cfg["render_frontback"])
    render_exploded = Path(cfg["render_exploded"])
    render_access = Path(cfg["render_access"])

    TARGET_HEIGHT_MM = float(cfg.get("target_height_mm", 333.0))  # S = 2.220x -> Main Frame = 249.4 mm (<250 mm!)

    def import_stl(p: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(p))
        else:
            bpy.ops.import_mesh.stl(filepath=str(p))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def clean_and_export_stl(obj, p: Path, min_island_verts: int = 80):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        obj.matrix_world = mathutils.Matrix.Identity(4)

        # Remove tiny boolean crumbs
        bm.verts.ensure_lookup_table()
        visited = set()
        comps = []
        for v in bm.verts:
            if v.index in visited:
                continue
            comp = []
            stack = [v]
            visited.add(v.index)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if nb.index not in visited:
                        visited.add(nb.index)
                        stack.append(nb)
            comps.append(comp)
        if len(comps) > 1:
            comps.sort(key=len, reverse=True)
            to_del = []
            for c in comps[1:]:
                to_del.extend(c)
            if to_del:
                print(f"[Island Clean] {p.name}: removed {len(comps)-1} stray island(s) ({len(to_del)} verts)")
                bmesh.ops.delete(bm, geom=to_del, context="VERTS")

        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        n_open, n_nm = ensure_bmesh_watertight(bm)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        print(f"[Watertight] {p.name}: verts={len(bm.verts):,}, faces={len(bm.faces):,}, open={n_open}, nonman={n_nm}")

        bm.to_mesh(obj.data)
        obj.data.update()
        bm.free()

        p.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if hasattr(bpy.ops.wm, "stl_export"):
            bpy.ops.wm.stl_export(filepath=str(p), export_selected_objects=True, ascii_format=False)
        else:
            bpy.ops.export_mesh.stl(filepath=str(p), use_selection=True, ascii=False)

    def clone_obj(src_obj, new_name: str):
        me = src_obj.data.copy()
        me.name = new_name + "_Mesh"
        o = bpy.data.objects.new(new_name, me)
        bpy.context.collection.objects.link(o)
        o.matrix_world = src_obj.matrix_world.copy()
        return o

    def make_obj_from_bmesh(bm, name: str):
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        me.update()
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o

    def bool_op(target_obj, cutter_obj, operation: str, solver_pref: str = "EXACT", use_self: bool = False):
        bpy.ops.object.select_all(action="DESELECT")
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
        mod.operation = operation
        solvers = {i.identifier for i in mod.bl_rna.properties["solver"].enum_items}
        mod.solver = solver_pref if solver_pref in solvers else ("FLOAT" if "FLOAT" in solvers else "FAST")
        if hasattr(mod, "use_self"):
            mod.use_self = use_self
        mod.object = cutter_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def make_box(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
        cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
        for v in bm.verts:
            v.co.x = v.co.x * sx + cx
            v.co.y = v.co.y * sy + cy
            v.co.z = v.co.z * sz + cz
        return make_obj_from_bmesh(bm, name)

    def make_cyl_z(name: str, r: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0, segs: int = 64):
        bm = bmesh.new()
        h = z1 - z0
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=True,
            segments=segs,
            radius1=r,
            radius2=r,
            depth=h,
            matrix=mathutils.Matrix.Translation((cx, cy, 0.5 * (z0 + z1))),
        )
        return make_obj_from_bmesh(bm, name)

    def make_cyl_y(name: str, r: float, y0: float, y1: float, cx: float = 0.0, cz: float = 0.0, segs: int = 48):
        """Cylinder aligned along the Y axis (for ±Y horizontal magnet pockets & alignment pins!)."""
        bm = bmesh.new()
        h = y1 - y0
        mat = mathutils.Matrix.Translation((cx, 0.5 * (y0 + y1), cz)) @ mathutils.Matrix.Rotation(math.pi * 0.5, 4, "X")
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=True,
            segments=segs,
            radius1=r,
            radius2=r,
            depth=h,
            matrix=mat,
        )
        return make_obj_from_bmesh(bm, name)

    def make_cone_y(name: str, r0: float, r1: float, y0: float, y1: float, cx: float = 0.0, cz: float = 0.0, segs: int = 48):
        """Tapered cone/frustum along +Y (`r0` at `y0` -> `r1` at `y1`, because +Z rotated +90° around X maps +Z -> -Y!)."""
        bm = bmesh.new()
        # Build explicit rings so there is zero confusion on orientation!
        angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        ring0 = [bm.verts.new((cx + r0 * math.cos(a), y0, cz + r0 * math.sin(a))) for a in angs]
        ring1 = [bm.verts.new((cx + r1 * math.cos(a), y1, cz + r1 * math.sin(a))) for a in angs]
        c0 = bm.verts.new((cx, y0, cz))
        c1 = bm.verts.new((cx, y1, cz))
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new([ring0[j], ring0[jn], c0])
            bm.faces.new([ring1[jn], ring1[j], c1])
            bm.faces.new([ring0[jn], ring0[j], ring1[j], ring1[jn]])
        return make_obj_from_bmesh(bm, name)

    def make_pointed_arch_cutter_y(name: str, half_w: float, z_bot: float, z_shoulder: float, y0: float, y1: float):
        """Box from `z_bot` to `z_shoulder` topped by a 45° support-free pointed gable roof at `z_shoulder + half_w`."""
        bm = bmesh.new()
        z_peak = z_shoulder + half_w
        pts = [
            (-half_w, z_bot),
            ( half_w, z_bot),
            ( half_w, z_shoulder),
            ( 0.0,    z_peak),
            (-half_w, z_shoulder),
        ]
        v_f = [bm.verts.new((px, y0, pz)) for px, pz in pts]
        v_b = [bm.verts.new((px, y1, pz)) for px, pz in pts]
        bm.faces.new(list(reversed(v_f)))
        bm.faces.new(v_b)
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new([v_f[k], v_f[kn], v_b[kn], v_b[k]])
        return make_obj_from_bmesh(bm, name)

    def make_revolved_solid(name: str, zs: np.ndarray, rs: np.ndarray, segs: int = 144):
        bm = bmesh.new()
        angs = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
        rings = []
        for z_val, r_val in zip(zs, rs):
            rr = max(0.05, float(r_val))
            rings.append([bm.verts.new((rr * math.cos(a), rr * math.sin(a), float(z_val))) for a in angs])
        c_bot = bm.verts.new((0.0, 0.0, float(zs[0])))
        c_top = bm.verts.new((0.0, 0.0, float(zs[-1])))
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new([rings[0][jn], rings[0][j], c_bot])
            bm.faces.new([rings[-1][j], rings[-1][jn], c_top])
        for i in range(len(zs) - 1):
            for j in range(segs):
                jn = (j + 1) % segs
                bm.faces.new([rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]])
        return make_obj_from_bmesh(bm, name)

    def make_sector_shell(
        name: str,
        zs: np.ndarray,
        r_in_arr: np.ndarray,
        r_out_arr: np.ndarray,
        deg_start: float,
        deg_end: float,
        n_ang: int = 72,
    ):
        """Watertight curved sector shell spanning `[deg_start .. deg_end]` across `zs`."""
        bm = bmesh.new()
        angs = np.linspace(math.radians(deg_start), math.radians(deg_end), n_ang)
        nz = len(zs)
        in_grid = []
        out_grid = []
        for iz in range(nz):
            z_v = float(zs[iz])
            ri = float(r_in_arr[iz])
            ro = float(r_out_arr[iz])
            in_grid.append([bm.verts.new((ri * math.cos(a), ri * math.sin(a), z_v)) for a in angs])
            out_grid.append([bm.verts.new((ro * math.cos(a), ro * math.sin(a), z_v)) for a in angs])

        for iz in range(nz - 1):
            for ja in range(n_ang - 1):
                # Outer face (+R normal)
                bm.faces.new([out_grid[iz][ja], out_grid[iz][ja + 1], out_grid[iz + 1][ja + 1], out_grid[iz + 1][ja]])
                # Inner face (-R normal)
                bm.faces.new([in_grid[iz][ja + 1], in_grid[iz][ja], in_grid[iz + 1][ja], in_grid[iz + 1][ja + 1]])
            # Start angle cap (ja = 0)
            bm.faces.new([in_grid[iz][0], out_grid[iz][0], out_grid[iz + 1][0], in_grid[iz + 1][0]])
            # End angle cap (ja = n_ang - 1)
            bm.faces.new([out_grid[iz][-1], in_grid[iz][-1], in_grid[iz + 1][-1], out_grid[iz + 1][-1]])

        # Bottom (iz = 0) & Top (iz = nz - 1) caps
        for ja in range(n_ang - 1):
            bm.faces.new([in_grid[0][ja], in_grid[0][ja + 1], out_grid[0][ja + 1], out_grid[0][ja]])
            bm.faces.new([out_grid[-1][ja], out_grid[-1][ja + 1], in_grid[-1][ja + 1], in_grid[-1][ja]])

        return make_obj_from_bmesh(bm, name)

    # ========================================================================
    # 1. Import & Scale `Flinns_Lantern_v1.stl` to 333.0 mm (S = 2.220x)
    # ========================================================================
    bpy.ops.wm.read_factory_settings(use_empty=True)
    master = import_stl(src_stl, "Lantern_Master_333mm")

    v = np.empty(len(master.data.vertices) * 3, dtype=np.float64)
    master.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)

    v[:, 2] -= v[:, 2].min()
    z_span_raw = float(v[:, 2].max() - v[:, 2].min())
    scale_factor = TARGET_HEIGHT_MM / z_span_raw
    v *= scale_factor

    # Center X, Y precisely on the axisymmetric globe/pedestal axis (`Z_1x = 40..110 mm`)
    S = TARGET_HEIGHT_MM / 150.0  # 2.2200
    axis_mask = (v[:, 2] > 40.0 * S) & (v[:, 2] < 45.0 * S)
    cx = 0.5 * float(v[axis_mask, 0].min() + v[axis_mask, 0].max())
    cy = 0.5 * float(v[axis_mask, 1].min() + v[axis_mask, 1].max())
    v[:, 0] -= cx
    v[:, 1] -= cy
    v[:, 2] -= v[:, 2].min()

    master.data.vertices.foreach_set("co", v.ravel())
    master.data.update()

    mn, mx = v.min(axis=0), v.max(axis=0)
    print(
        f"[Master] Scaled to {TARGET_HEIGHT_MM:.1f} mm (S={S:.4f}x): "
        f"X=[{mn[0]:.2f}, {mx[0]:.2f}] ({mx[0]-mn[0]:.1f}mm), "
        f"Y=[{mn[1]:.2f}, {mx[1]:.2f}] ({mx[1]-mn[1]:.1f}mm), "
        f"Z=[{mn[2]:.2f}, {mx[2]:.2f}]"
    )

    # Export full 1-piece 333.0 mm `Flinns_Lantern_v1.stl`
    v1_copy = clone_obj(master, "Export_v1")
    clean_and_export_stl(v1_copy, out_v1)
    bpy.data.objects.remove(v1_copy, do_unlink=True)

    # ========================================================================
    # 2. Sample Exact Smooth Axisymmetric Glass Profile `R_glass(z)` (World mm)
    # ========================================================================
    # Sample across Z_1x = 51.5 .. 102.8 mm (`Z_world = 114.3 .. 228.2 mm`) at quadrant centers
    # (`45, 135, 225, 315 deg`, skipping the Z_1x = 79.0..84.0 equatorial metal ring and interpolating C^2 smoothly across it!)
    Z_BOT_COLLAR = 51.6 * S   # 114.55 mm
    Z_EQ_LO      = 79.1 * S   # 175.60 mm
    Z_EQ_HI      = 83.9 * S   # 186.26 mm
    Z_TOP_COLLAR = 102.4 * S  # 227.33 mm

    N_PROF = 160
    zs_prof = np.linspace(112.0, 230.0, N_PROF)
    ang_v = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360.0
    rad_v = np.sqrt(v[:, 0] ** 2 + v[:, 1] ** 2)

    pane_center_mask = np.zeros(len(v), dtype=bool)
    for d0 in (45.0, 135.0, 225.0, 315.0):
        pane_center_mask |= np.abs((ang_v - d0 + 180.0) % 360.0 - 180.0) < 6.5

    # Gather clean glass samples outside the equatorial metal ring & outside top/bottom collars
    z_samp_pts = []
    r_samp_pts = []
    for z_test in np.linspace(52.2 * S, 101.8 * S, 85):
        if (78.6 * S) <= z_test <= (84.3 * S):
            continue  # Skip raised equatorial ring so glass profile interpolates smoothly underneath it!
        m_z = pane_center_mask & (np.abs(v[:, 2] - z_test) < 1.1)
        if np.any(m_z):
            z_samp_pts.append(float(z_test))
            r_samp_pts.append(float(np.percentile(rad_v[m_z], 92)))

    z_samp_arr = np.array(z_samp_pts, dtype=np.float64)
    r_samp_arr = np.array(r_samp_pts, dtype=np.float64)
    r_glass_raw = np.interp(zs_prof, z_samp_arr, r_samp_arr)

    # C^2 Gaussian-like smoothing so the inner cavity & translucent diffusers are silky glass-smooth!
    kern = np.array([1, 3, 6, 10, 12, 10, 6, 3, 1], dtype=np.float64)
    kern /= kern.sum()
    pad = len(kern) // 2
    r_glass_prof = np.convolve(
        np.concatenate([np.full(pad, r_glass_raw[0]), r_glass_raw, np.full(pad, r_glass_raw[-1])]),
        kern,
        mode="valid",
    )

    def eval_r_glass(z_val: float) -> float:
        return float(np.interp(z_val, zs_prof, r_glass_prof))

    print(
        f"[Glass Profile] R_glass(120mm)={eval_r_glass(120.0):.2f}mm, "
        f"R_glass(160mm)={eval_r_glass(160.0):.2f}mm, "
        f"R_glass(188mm belly)={eval_r_glass(188.0):.2f}mm, "
        f"R_glass(222mm)={eval_r_glass(222.0):.2f}mm"
    )

    # ========================================================================
    # 3. Carve Hollow Globe Chamber + All 8 Beveled Glass Window Openings
    # ========================================================================
    # Because `R_glass(z)` is a pure axisymmetric surface of revolution while the 4 vertical cage ribs
    # stand +4.2..+5.5 mm proud (`R_rib = R_glass + 4.5 mm`) and the equatorial belt ring stands +6.5 mm proud,
    # a single smooth axisymmetric revolved cutter with `R_cut(z) = R_glass(z) + 0.55 mm` inside the upper &
    # lower window bands (and dipping cleanly to `R_glass(z) - 0.45 mm` behind the equatorial belt ring!)
    # dissolves 100.0% of all 8 solid glass panes right along their sculpted rib fillets with ZERO foil remnants!
    zs_ch = np.linspace(112.5, 229.5, 240)
    rs_ch = np.zeros_like(zs_ch)
    for i, zc in enumerate(zs_ch):
        rg = eval_r_glass(float(zc))
        # Default: open out to `rg + 0.58 mm` so glass panes open 100% cleanly right up to the raised cage ribs!
        if (Z_BOT_COLLAR + 1.6) <= zc <= (Z_EQ_LO - 0.8):
            # Smooth 1.2mm fillet transition at top/bottom of lower window band
            d_edge = min(zc - (Z_BOT_COLLAR + 1.6), (Z_EQ_LO - 0.8) - zc)
            w_open = min(1.0, d_edge / 1.4)
            rc = (rg - 0.40) + w_open * 0.98
        elif (Z_EQ_HI + 0.8) <= zc <= (Z_TOP_COLLAR - 1.5):
            # Smooth 1.2mm fillet transition at top/bottom of upper window band
            d_edge = min(zc - (Z_EQ_HI + 0.8), (Z_TOP_COLLAR - 1.5) - zc)
            w_open = min(1.0, d_edge / 1.4)
            rc = (rg - 0.40) + w_open * 0.98
        else:
            # Behind the equatorial metal belt & top/bottom collar seats: stay 0.40 mm inside R_glass!
            rc = rg - 0.40

        # Gentle 45-deg end tapers at top & bottom collar seats (`Z = 112.5..116.5` and `225.5..229.5`)
        d_bot = zc - 112.5
        d_top = 229.5 - zc
        if d_bot < 4.5:
            rc = min(rc, 10.2 + d_bot)
        if d_top < 4.5:
            rc = min(rc, 10.2 + d_top)
        rs_ch[i] = max(8.5, rc)

    chamber_cutter = make_revolved_solid("Cutter_Chamber", zs_ch, rs_ch, segs=180)

    # Bottom Spiral Stem Cup (`Z = 107.2 .. 116.0 mm`, R = 8.60 mm -> Ø17.2 mm cup)
    # and Top Spiral U-Cradle (`Z = 226.0 .. 234.5 mm`, R = 8.00 mm -> Ø16.0 mm socket)!
    bot_cup_cutter = make_cyl_z("Cutter_BotCup", r=8.60, z0=107.2, z1=116.0, segs=72)
    top_cup_cutter = make_cyl_z("Cutter_TopCup", r=8.00, z0=226.0, z1=234.5, segs=72)

    # Keep a clean uncut pedestal slice (`Z = 75..95 mm`) from `master` BEFORE hollowing/deleting `master`
    # so `LED_3`'s extended dovetail tenon can be intersected with the exact curved round pedestal molding!
    pedestal_mold_ref = clone_obj(master, "Pedestal_Mold_Ref")
    box_ped_hi = make_box("Cut_PedHi", -120, 120, -120, 120, 94.0, 360.0)
    box_ped_lo = make_box("Cut_PedLo", -120, 120, -120, 120, -10.0, 76.0)
    bool_op(pedestal_mold_ref, box_ped_hi, "DIFFERENCE", solver_pref="EXACT")
    bool_op(pedestal_mold_ref, box_ped_lo, "DIFFERENCE", solver_pref="EXACT")
    bpy.data.objects.remove(box_ped_hi, do_unlink=True)
    bpy.data.objects.remove(box_ped_lo, do_unlink=True)

    # Apply hollowing & window opening to `hollow_lantern`, then remove `master` so it never photobombs renders!
    hollow_lantern = clone_obj(master, "Hollow_Lantern")
    bpy.data.objects.remove(master, do_unlink=True)

    bool_op(hollow_lantern, chamber_cutter, "DIFFERENCE", solver_pref="EXACT")
    bool_op(hollow_lantern, bot_cup_cutter, "DIFFERENCE", solver_pref="EXACT")
    bool_op(hollow_lantern, top_cup_cutter, "DIFFERENCE", solver_pref="EXACT")

    for tmp_o in (chamber_cutter, bot_cup_cutter, top_cup_cutter):
        bpy.data.objects.remove(tmp_o, do_unlink=True)

    # ========================================================================
    # 4. Separate `LED_3_Bottom_Finial_Pendant` at `Z_PEND_SPLIT = 83.58 mm`
    #    with Full-Length Flush-Molded Round Pedestal Dovetail Plug!
    # ========================================================================
    # NOTE ON V1 PRINT COMPATIBILITY:
    # The user's already-printed `LED_1_Main_Frame` has its mortise carved at:
    #   `z_mortise = [83.08 .. 89.03 mm]`, `w_bot(83.58) = 4.94 mm`, `w_top(88.73) = 7.19 mm`, `y_front = +9.22 mm`,
    #   extending all the way out the curved rear rim of the round pedestal (`Y = -16.3 .. -20.1 mm`).
    # By building `pend_tenon` at `Z = [83.58 .. 88.73 mm]` (`0.30 mm` clear Z headroom below the `89.03 mm` roof!),
    # removing the V1 blocking nub, extending the tenon back to `Y = -24.0 mm`, and intersecting it with
    # `pedestal_mold_ref`, the rear of the tenon carries the EXACT curved round pedestal contour — filling 100%
    # of the rear slot flush on BOTH the user's already-printed V1 `LED_1` AND V2 `LED_1`!
    Z_PEND_SPLIT = 37.65 * S  # 83.58 mm
    GAP_DOVE = 0.22

    def make_mortise_cutter_prism(name: str, clearance: float, y_back: float, y_front: float, z_bot: float):
        """Exact mortise cutter matching V1 `LED_1` (+0.25mm extra ceiling headroom for effortless slip)."""
        bm = bmesh.new()
        h_d = 5.60 + (0.55 if clearance > 0 else 0.0)
        z_top = z_bot + h_d
        w_bot = 4.50 + clearance
        w_top = 7.10 + clearance
        yf = y_front + (clearance if clearance > 0 else 0.0)
        pts_y0 = [(-w_bot, y_back, z_bot), (w_bot, y_back, z_bot), (w_top, y_back, z_top), (-w_top, y_back, z_top)]
        pts_y1 = [
            (-(w_bot - 1.0), yf, z_bot),
            ((w_bot - 1.0), yf, z_bot),
            ((w_top - 1.0), yf, z_top),
            (-(w_top - 1.0), yf, z_top),
        ]
        v0 = [bm.verts.new(p) for p in pts_y0]
        v1 = [bm.verts.new(p) for p in pts_y1]
        bm.faces.new([v0[0], v0[3], v0[2], v0[1]])
        bm.faces.new([v1[0], v1[1], v1[2], v1[3]])
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([v0[k], v0[kn], v1[kn], v1[k]])
        return make_obj_from_bmesh(bm, name)

    def make_flush_pedestal_tenon(name: str, z_split: float):
        """
        Full-length self-snugging dovetail tenon (`Z = z_split - 0.05 .. z_split + 5.12 mm`, i.e. `83.53 .. 88.70 mm`,
        giving `0.33 mm` vertical roof clearance inside the `89.03 mm` V1 mortise!) spanning `Y = -24.0 .. +8.85 mm`:
          - Front nose (`Y = +8.85 mm`): tapered 1.1 mm inward for effortless lead-in
          - Main body (`Y = -14.5 .. +5.0 mm`): `w_bot = 4.68 mm`, `w_top = 6.88 mm` (`0.26 mm` smooth slip clearance!)
          - Rear wedge (`Y = -24.0 .. -14.5 mm`): widens gently by `+0.16 mm` (`w_bot = 4.84`, `w_top = 7.04`) so the
            final `3 mm` of slide travel snugs cleanly with zero rattle and zero blocking nub!
        """
        bm = bmesh.new()
        zb = z_split - 0.05
        zt = z_split + 5.12  # 88.70 mm -> 100% dead-flat top for Z=0 upside-down printing & 0.33mm roof clearance!
        y_secs = [
            (-24.0, 4.84, 7.04),
            (-14.5, 4.68, 6.88),
            (  5.0, 4.68, 6.88),
            (  8.85, 3.65, 5.85),
        ]
        rings_t = []
        for yy, wb, wt in y_secs:
            rings_t.append([
                bm.verts.new((-wb, yy, zb)),
                bm.verts.new(( wb, yy, zb)),
                bm.verts.new(( wt, yy, zt)),
                bm.verts.new((-wt, yy, zt)),
            ])
        bm.faces.new([rings_t[0][0], rings_t[0][3], rings_t[0][2], rings_t[0][1]])
        bm.faces.new([rings_t[-1][0], rings_t[-1][1], rings_t[-1][2], rings_t[-1][3]])
        for iy in range(len(rings_t) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([rings_t[iy][k], rings_t[iy][kn], rings_t[iy + 1][kn], rings_t[iy + 1][k]])
        tenon_raw = make_obj_from_bmesh(bm, name)
        # Trim the rear overhang (`Y < -10 mm`) to the EXACT curved round exterior of `pedestal_mold_ref`!
        bool_op(tenon_raw, pedestal_mold_ref, "INTERSECT", solver_pref="EXACT", use_self=True)
        return tenon_raw

    # Split Pendant (`Z <= Z_PEND_SPLIT`) vs Upper Assembly (`Z >= Z_PEND_SPLIT`)
    box_below_pend = make_box("Cut_BelowPend", -120, 120, -120, 120, -10.0, Z_PEND_SPLIT)
    box_above_pend = make_box("Cut_AbovePend", -120, 120, -120, 120, Z_PEND_SPLIT, 360.0)

    pendant_world = clone_obj(hollow_lantern, "LED_3_Pendant_World")
    bool_op(pendant_world, box_above_pend, "DIFFERENCE", solver_pref="EXACT")

    upper_body = clone_obj(hollow_lantern, "Upper_Body_World")
    bool_op(upper_body, box_below_pend, "DIFFERENCE", solver_pref="EXACT")

    bpy.data.objects.remove(box_below_pend, do_unlink=True)
    bpy.data.objects.remove(box_above_pend, do_unlink=True)
    bpy.data.objects.remove(hollow_lantern, do_unlink=True)

    # Bridge the top clevis neck (`Z = 79.2 .. 83.63`, `Y = -8.2 .. +8.2`, strictly inside the sculpted clevis tab!)
    # & UNION the Flush-Molded Round Pedestal Tenon!
    pend_neck = make_box("Pend_NeckBridge", -4.35, 4.35, -8.20, 8.20, 79.20, Z_PEND_SPLIT + 0.06)
    pend_tenon = make_flush_pedestal_tenon("Pend_FlushTenon", Z_PEND_SPLIT)

    bool_op(pendant_world, pend_neck, "UNION", solver_pref="EXACT", use_self=True)
    bool_op(pendant_world, pend_tenon, "UNION", solver_pref="EXACT", use_self=True)

    # Carve the clean Dovetail Mortise into the bottom of `upper_body` (zero side notch needed!)
    mortise_cutter = make_mortise_cutter_prism("Pedestal_Mortise", clearance=GAP_DOVE, y_back=-25.0, y_front=9.00, z_bot=Z_PEND_SPLIT - 0.50)
    bool_op(upper_body, mortise_cutter, "DIFFERENCE", solver_pref="EXACT")

    for tmp_o in (pend_neck, pend_tenon, mortise_cutter, pedestal_mold_ref):
        bpy.data.objects.remove(tmp_o, do_unlink=True)

    # ========================================================================
    # 5. Split `LED_1_Main_Frame` & `LED_2_Rear_Magnetic_Cage_Door`
    #    + 4 × Ø6×2 mm Magnet Pockets + Snap-Fit Catch Beads + USB-C Cord Slot!
    # ========================================================================
    Y_DOOR_SPLIT = -6.50      # Deep behind +X/-X diamond side struts (`|Y| <= 6.5 mm` untouched!)
    Z_DOOR_BOT   = 110.40     # Right in the widest solid band of the lower pedestal collar (`R_outer = 18.5 mm`!)
    Z_DOOR_TOP   = 232.60     # Right in the solid upper collar (`R_outer = 19.1 mm`, well clear of upper strut arch!)
    DOOR_GAP     = 0.20       # Crisp 0.20 mm mating clearance so painted door clicks in cleanly

    def make_rear_door_volume(name: str, expand: float = 0.0):
        """
        Contoured rear extraction solid (`Y <= Y_DOOR_SPLIT + expand`, `Z in [Z_DOOR_BOT .. Z_DOOR_TOP]`),
        strictly bounded in `|X|` at the top & bottom collars (`<= 16.5 mm`) and around the equatorial arch
        so it NEVER touches the outer diamond side struts!
        """
        bm = bmesh.new()
        zs_d = np.linspace(Z_DOOR_BOT - expand, Z_DOOR_TOP + expand, 72)
        y_hi = Y_DOOR_SPLIT + expand
        y_lo = -46.0
        rows = []
        for zd in zs_d:
            # Taper |X| tightly inside the round collars near Z_DOOR_BOT (110..118) & Z_DOOR_TOP (223..233),
            # while widening around Z=160..205 ONLY for Y < -11.5 mm to capture the rear half of the equatorial ring!
            rg_d = eval_r_glass(float(zd))
            if zd < 118.0:
                t_c = max(0.0, (zd - 110.4) / 7.6)
                hx_near = 15.8 + t_c * 4.2 + expand
                hx_far  = 19.5 + t_c * 8.0 + expand
            elif zd > 222.0:
                t_c = max(0.0, (232.6 - zd) / 10.6)
                hx_near = 16.0 + t_c * 5.0 + expand
                hx_far  = 19.8 + t_c * 9.0 + expand
            else:
                # Middle globe & equatorial ring: keep `hx_near` at Y=-6.5 strictly inside R_glass+1.2 (`<=31.5`),
                # and `hx_far` at Y <= -12.0 out to 36.2 mm (captures rear equatorial arch cleanly behind struts!)
                hx_near = min(30.5, rg_d + 1.4) + expand
                hx_far  = min(36.8, rg_d + 7.2) + expand

            # Counter-clockwise polygon in (X, Y) so side faces naturally point OUTWARD!
            pts = [
                ( hx_near, y_hi, float(zd)),
                (-hx_near, y_hi, float(zd)),
                (-hx_far, -12.2, float(zd)),
                (-hx_far,  y_lo, float(zd)),
                ( hx_far,  y_lo, float(zd)),
                ( hx_far, -12.2, float(zd)),
            ]
            rows.append([bm.verts.new(p) for p in pts])

        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
        for iz in range(len(zs_d) - 1):
            for k in range(6):
                kn = (k + 1) % 6
                bm.faces.new([rows[iz][k], rows[iz][kn], rows[iz + 1][kn], rows[iz + 1][k]])
        return make_obj_from_bmesh(bm, name)

    # Ensure `upper_body` is 100% clean manifold before splitting Frame & Door
    bm_ub = bmesh.new()
    bm_ub.from_mesh(upper_body.data)
    ensure_bmesh_watertight(bm_ub)
    bmesh.ops.recalc_face_normals(bm_ub, faces=bm_ub.faces[:])
    bm_ub.to_mesh(upper_body.data)
    upper_body.data.update()
    bm_ub.free()

    door_keep_vol = make_rear_door_volume("Door_KeepVol", expand=0.0)
    door_cut_vol  = make_rear_door_volume("Door_CutVol", expand=DOOR_GAP)

    frame_world = clone_obj(upper_body, "LED_1_Main_Frame_World")
    bool_op(frame_world, door_cut_vol, "DIFFERENCE", solver_pref="EXACT", use_self=True)

    door_world = clone_obj(upper_body, "LED_2_Rear_Door_World")
    bool_op(door_world, door_keep_vol, "INTERSECT", solver_pref="EXACT", use_self=True)
    if len(door_world.data.vertices) < 2000:
        # Pure EXACT complement subtraction (NEVER use FLOAT intersect, which creates Mobius flipped faces!)
        print("[Door Split] Using pure EXACT complement subtraction...")
        bpy.data.objects.remove(door_world, do_unlink=True)
        door_world = clone_obj(upper_body, "LED_2_Rear_Door_World")
        outer_shell = make_box("Door_OuterComplement", -130.0, 130.0, -130.0, 130.0, -20.0, 360.0)
        bool_op(outer_shell, door_keep_vol, "DIFFERENCE", solver_pref="EXACT")
        bool_op(door_world, outer_shell, "DIFFERENCE", solver_pref="EXACT", use_self=True)
        bpy.data.objects.remove(outer_shell, do_unlink=True)
    print(f"[Door Split] Extracted Rear Door verts = {len(door_world.data.vertices):,}")

    bpy.data.objects.remove(door_keep_vol, do_unlink=True)
    bpy.data.objects.remove(door_cut_vol, do_unlink=True)
    bpy.data.objects.remove(upper_body, do_unlink=True)

    def keep_main_island_inplace(target_o):
        bm_i = bmesh.new()
        bm_i.from_mesh(target_o.data)
        bm_i.verts.ensure_lookup_table()
        vis = set()
        isl = []
        for vv_i in bm_i.verts:
            if vv_i.index in vis:
                continue
            comp = []
            stk = [vv_i]
            vis.add(vv_i.index)
            while stk:
                cur = stk.pop()
                comp.append(cur)
                for ed in cur.link_edges:
                    nb = ed.other_vert(cur)
                    if nb.index not in vis:
                        vis.add(nb.index)
                        stk.append(nb)
            isl.append(comp)
        if len(isl) > 1:
            isl.sort(key=len, reverse=True)
            rem = [vt for sub in isl[1:] for vt in sub]
            bmesh.ops.delete(bm_i, geom=rem, context="VERTS")
            bm_i.to_mesh(target_o.data)
            target_o.data.update()
        bm_i.free()

    keep_main_island_inplace(frame_world)
    keep_main_island_inplace(door_world)

    # Open the Rear Side (`Y <= 0`) of `frame_world`'s Top Cup (`Z = 226.0..232.6`) so `LED_6` can lift 3.5 mm
    # up into the upper U-cradle and slide straight out `-Y` through the open rear doorway!
    top_ucradle_slot = make_box("Top_UCradle_RearSlot", -8.10, 8.10, -25.0, 0.0, 225.5, Z_DOOR_TOP + DOOR_GAP)
    bool_op(frame_world, top_ucradle_slot, "DIFFERENCE", solver_pref="EXACT")
    bpy.data.objects.remove(top_ucradle_slot, do_unlink=True)

    # Add 4 × Ø6.2 × 2.2 mm Neodymium Magnet Pockets (`6×2 mm` standard MakerWorld magnets — `3.2+ mm` solid wall all around!)
    # facing horizontally along ±Y right at `Y_DOOR_SPLIT = -6.50 mm`:
    #   - Bottom Left & Right: `(X = ±9.30 mm, Z = 113.60 mm)` -> max R = sqrt(12.4^2 + 8.7^2) = 15.1 mm < 18.4 mm outer wall!
    #   - Top Left & Right:    `(X = ±9.50 mm, Z = 229.60 mm)` -> max R = 15.3 mm < 19.1 mm outer wall!
    MAG_R = 3.12       # Ø6.24 mm pocket -> precision press/glue fit for standard Ø6×2 mm magnets!
    MAG_DEPTH = 2.25   # 2.25 mm deep -> flush seating with >= 3.2 mm outer wall margin!
    mag_coords = [
        (-9.30, 113.60),
        ( 9.30, 113.60),
        (-9.50, 229.60),
        ( 9.50, 229.60),
    ]
    for mi, (mx_p, mz_p) in enumerate(mag_coords):
        mp_f = make_cyl_y(f"Mag_Frame_{mi}", r=MAG_R, y0=Y_DOOR_SPLIT - 0.5, y1=Y_DOOR_SPLIT + MAG_DEPTH, cx=mx_p, cz=mz_p)
        bool_op(frame_world, mp_f, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(mp_f, do_unlink=True)

        mp_d = make_cyl_y(f"Mag_Door_{mi}", r=MAG_R, y0=Y_DOOR_SPLIT - MAG_DEPTH, y1=Y_DOOR_SPLIT + 0.5, cx=mx_p, cz=mz_p)
        bool_op(door_world, mp_d, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(mp_d, do_unlink=True)

    # Add 2 Hardware-Free 45°-Tapered Horizontal Alignment Pins (on Frame) & Matching Conical Sockets (in Door)
    # placed on the vertical Y_DOOR_SPLIT bulkhead (`X = ±4.90 mm, Z = 113.60 mm` & `229.60 mm`) so the Door's
    # Z=0 bottom collar & Z_max top collar remain 100.0% DEAD FLAT on the print bed (ZERO protruding bottom beads!)
    for pi, (px_c, pz_c) in enumerate([(-4.90, 113.60), (4.90, 113.60), (-5.00, 229.60), (5.00, 229.60)]):
        pin_f = make_cone_y(f"LocPin_Frame_{pi}", r0=0.85, r1=1.75, y0=Y_DOOR_SPLIT - 1.25, y1=Y_DOOR_SPLIT + 0.60, cx=px_c, cz=pz_c, segs=32)
        bool_op(frame_world, pin_f, "UNION", solver_pref="EXACT", use_self=True)
        bpy.data.objects.remove(pin_f, do_unlink=True)

        sock_d = make_cone_y(f"LocSock_Door_{pi}", r0=1.08, r1=2.02, y0=Y_DOOR_SPLIT - 1.55, y1=Y_DOOR_SPLIT + 0.60, cx=px_c, cz=pz_c, segs=32)
        bool_op(door_world, sock_d, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(sock_d, do_unlink=True)

    # Discreet Rear-Bottom USB-C Cord Channel with 45° Support-Free Pointed Arch Roof (zero flat horizontal ceiling!)
    usbc_cord_slot = make_pointed_arch_cutter_y(
        "USBC_Cord_Slot",
        half_w=2.30,
        z_bot=Z_DOOR_BOT - 0.60,
        z_shoulder=Z_DOOR_BOT + 2.40,
        y0=-30.0,
        y1=2.0,
    )
    bool_op(frame_world, usbc_cord_slot, "DIFFERENCE", solver_pref="EXACT")
    bool_op(door_world, usbc_cord_slot, "DIFFERENCE", solver_pref="EXACT")
    bpy.data.objects.remove(usbc_cord_slot, do_unlink=True)

    # ========================================================================
    # 6. Build Plate-02 FULL 360° Zero-Gap Interlocking Shiplap Diffusers (`LED_4` & `LED_5`)
    # ========================================================================
    # Measured directly against the user's already-printed V1 `LED_1_Main_Frame` doorway `clear_halfX(z)`
    # so the FULL 180.0° `LED_4_Front_Diffuser` glides straight forward (`+Y`) into the already-printed frame
    # with `>= 0.65 mm` per side (`1.30 mm` diametral) clearance and ZERO reprint of `LED_1` needed!
    v1_door_zs = np.array([
        115.6, 118.0, 122.0, 128.0, 134.0, 140.0, 146.0, 152.0, 158.0, 164.0,
        170.0, 174.0, 176.0, 180.0, 184.0, 188.0, 190.0, 194.0, 198.0, 202.0,
        206.0, 210.0, 214.0, 218.0, 222.0, 224.0, 225.4,
    ], dtype=np.float64)
    v1_door_clear_hx = np.array([
        11.20, 13.94, 15.65, 17.43, 19.07, 20.79, 22.47, 24.11, 25.68, 27.23,
        28.59, 28.16, 28.14, 28.58, 29.01, 29.53, 31.00, 30.71, 29.88, 28.43,
        26.36, 24.00, 21.63, 19.10, 16.84, 13.56, 11.60,
    ], dtype=np.float64)

    DIFF_WALL_MM = 2.00  # 2.00 mm uniform wall (~5 concentric Bambu loops) for rich shiplap strength & bloom!
    N_ZD = 136
    zs_diff = np.linspace(115.6, 225.2, N_ZD)
    ro_raw_d = np.zeros(N_ZD, dtype=np.float64)
    for i, zd in enumerate(zs_diff):
        rg = eval_r_glass(float(zd))
        r_ch_lim = rg - 0.40
        d_bot = zd - 112.5
        d_top = 229.5 - zd
        if d_bot < 4.5:
            r_ch_lim = min(r_ch_lim, 10.2 + d_bot)
        if d_top < 4.5:
            r_ch_lim = min(r_ch_lim, 10.2 + d_top)
        door_hx = float(np.interp(zd, v1_door_zs, v1_door_clear_hx))
        ro_raw_d[i] = max(9.6, min(r_ch_lim - 0.55, door_hx - 0.65))

    # Smooth `ro_diff` gently while strictly respecting `door_hx - 0.55 mm` at every Z!
    k5 = np.array([1, 3, 5, 3, 1], dtype=np.float64)
    k5 /= k5.sum()
    ro_smooth = np.convolve(np.pad(ro_raw_d, 2, mode="edge"), k5, mode="valid")
    ro_diff = np.zeros(N_ZD, dtype=np.float64)
    ri_diff = np.zeros(N_ZD, dtype=np.float64)
    for i, zd in enumerate(zs_diff):
        door_hx = float(np.interp(zd, v1_door_zs, v1_door_clear_hx))
        ro = min(float(ro_smooth[i]), door_hx - 0.55)
        ro_diff[i] = ro
        ri_diff[i] = max(7.5, ro - DIFF_WALL_MM)

    # 1. Full 180.0° Front Half-Pear (`0.15° .. 179.85°`, <0.14mm hairline seam = ZERO visible gap!)
    fdiff_world = make_sector_shell("LED_4_Front_Diffuser_World", zs_diff, ri_diff, ro_diff, 0.15, 179.85, n_ang=120)

    # Add 45°-chamfered Self-Aligning Inner Shiplap Tongues on `LED_4` along both `0°` and `180°` edges
    # (`r in [ri_diff .. ro_diff - 1.08 mm]`, protruding `1.85 mm` across Y=0 to `-3.8°` and `183.8°`!)
    def make_shiplap_tongue_strip(name: str, is_left_180: bool):
        bm_t = bmesh.new()
        zs_t = np.linspace(116.8, 224.0, 96)
        n_at = 16
        rows_in, rows_out = [], []
        for zt in zs_t:
            ri_t = float(np.interp(zt, zs_diff, ri_diff))
            ro_base = float(np.interp(zt, zs_diff, ro_diff))
            rm_t = ro_base - 1.08  # Inner half of the 2.00 mm wall!
            # 45° angular taper at bottom (`116.8..119.0`) & top (`221.8..224.0`) -> ZERO overhang supports upright!
            d_end = min(zt - 116.8, 224.0 - zt)
            protrude_deg = min(3.8, max(0.1, (d_end / 2.2) * 3.8))
            if not is_left_180:
                a0, a1 = math.radians(-protrude_deg), math.radians(4.0)
            else:
                a0, a1 = math.radians(176.0), math.radians(180.0 + protrude_deg)
            angs_t = np.linspace(a0, a1, n_at)
            rows_in.append([bm_t.verts.new((ri_t * math.cos(a), ri_t * math.sin(a), float(zt))) for a in angs_t])
            rows_out.append([bm_t.verts.new((rm_t * math.cos(a), rm_t * math.sin(a), float(zt))) for a in angs_t])
        for iz in range(len(zs_t) - 1):
            for ja in range(n_at - 1):
                bm_t.faces.new([rows_out[iz][ja], rows_out[iz][ja + 1], rows_out[iz + 1][ja + 1], rows_out[iz + 1][ja]])
                bm_t.faces.new([rows_in[iz][ja + 1], rows_in[iz][ja], rows_in[iz + 1][ja], rows_in[iz + 1][ja + 1]])
            bm_t.faces.new([rows_in[iz][0], rows_out[iz][0], rows_out[iz + 1][0], rows_in[iz + 1][0]])
            bm_t.faces.new([rows_out[iz][-1], rows_in[iz][-1], rows_in[iz + 1][-1], rows_out[iz + 1][-1]])
        for ja in range(n_at - 1):
            bm_t.faces.new([rows_in[0][ja], rows_in[0][ja + 1], rows_out[0][ja + 1], rows_out[0][ja]])
            bm_t.faces.new([rows_out[-1][ja], rows_out[-1][ja + 1], rows_in[-1][ja + 1], rows_in[-1][ja]])
        return make_obj_from_bmesh(bm_t, name)

    tongue_r = make_shiplap_tongue_strip("Shiplap_Tongue_0", is_left_180=False)
    tongue_l = make_shiplap_tongue_strip("Shiplap_Tongue_180", is_left_180=True)
    bool_op(fdiff_world, tongue_r, "UNION", solver_pref="EXACT", use_self=True)
    bool_op(fdiff_world, tongue_l, "UNION", solver_pref="EXACT", use_self=True)
    bpy.data.objects.remove(tongue_r, do_unlink=True)
    bpy.data.objects.remove(tongue_l, do_unlink=True)

    # 2. Full 180.0° Rear Half-Pear (`180.15° .. 359.85°`) with Matching Female Shiplap Rebate Grooves
    # (`r in [0 .. ro_diff - 0.88 mm]` recessed along `180.0°..184.5°` and `355.5°..360.0°`, 45°-chamfered at top -> ZERO supports!)
    rdiff_world = make_sector_shell("LED_5_Rear_Diffuser_World", zs_diff, ri_diff, ro_diff, 180.15, 359.85, n_ang=120)

    def make_shiplap_groove_cutter(name: str, is_left_180: bool):
        bm_g = bmesh.new()
        zs_g = np.linspace(115.0, 224.6, 96)
        n_ag = 16
        rows_in, rows_out = [], []
        for zg in zs_g:
            ri_g = float(np.interp(zg, zs_diff, ri_diff)) - 1.20
            ro_base = float(np.interp(zg, zs_diff, ro_diff))
            rm_g = ro_base - 0.88  # Leaves crisp 0.88 mm outer translucent wall overlapping the tongue (`0.20mm` radial clearance!)
            # 45° roof taper at top (`222.2..224.6`) -> ZERO overhang when printed upright on Z=0!
            d_top_g = max(0.08, min(1.0, (224.6 - zg) / 2.4))
            depth_deg = 4.6 * d_top_g
            if is_left_180:
                a0, a1 = math.radians(179.5), math.radians(180.0 + depth_deg)
            else:
                a0, a1 = math.radians(360.0 - depth_deg), math.radians(360.5)
            angs_g = np.linspace(a0, a1, n_ag)
            rows_in.append([bm_g.verts.new((ri_g * math.cos(a), ri_g * math.sin(a), float(zg))) for a in angs_g])
            rows_out.append([bm_g.verts.new((rm_g * math.cos(a), rm_g * math.sin(a), float(zg))) for a in angs_g])
        for iz in range(len(zs_g) - 1):
            for ja in range(n_ag - 1):
                bm_g.faces.new([rows_out[iz][ja], rows_out[iz][ja + 1], rows_out[iz + 1][ja + 1], rows_out[iz + 1][ja]])
                bm_g.faces.new([rows_in[iz][ja + 1], rows_in[iz][ja], rows_in[iz + 1][ja], rows_in[iz + 1][ja + 1]])
            bm_g.faces.new([rows_in[iz][0], rows_out[iz][0], rows_out[iz + 1][0], rows_in[iz + 1][0]])
            bm_g.faces.new([rows_out[iz][-1], rows_in[iz][-1], rows_in[iz + 1][-1], rows_out[iz + 1][-1]])
        for ja in range(n_ag - 1):
            bm_g.faces.new([rows_in[0][ja], rows_in[0][ja + 1], rows_out[0][ja + 1], rows_out[0][ja]])
            bm_g.faces.new([rows_out[-1][ja], rows_out[-1][ja + 1], rows_in[-1][ja + 1], rows_in[-1][ja]])
        return make_obj_from_bmesh(bm_g, name)

    groove_l = make_shiplap_groove_cutter("Shiplap_Groove_180", is_left_180=True)
    groove_r = make_shiplap_groove_cutter("Shiplap_Groove_360", is_left_180=False)
    bool_op(rdiff_world, groove_l, "DIFFERENCE", solver_pref="EXACT")
    bool_op(rdiff_world, groove_r, "DIFFERENCE", solver_pref="EXACT")
    bpy.data.objects.remove(groove_l, do_unlink=True)
    bpy.data.objects.remove(groove_r, do_unlink=True)

    # ========================================================================
    # 7. Build `LED_6_Spiral_Column_ESP32_Core_mm.stl`
    #    (Helical WS2812B ECO Spool + Hollow Sparkle Motion Mini ESP32 & 1S LiPo Core!)
    # ========================================================================
    # World Z span: `Z_SPIRAL_BOT = 108.0 mm` (seats 5.8 mm down into `frame_world`'s R=8.60mm bottom cup!)
    # up to `Z_SPIRAL_TOP = 231.5 mm` (engages `frame_world`'s R=8.00mm upper U-cradle, with 3.3 mm lift clearance!).
    Z_SP_BOT = 108.00
    Z_SP_TOP = 231.50
    SP_H     = Z_SP_TOP - Z_SP_BOT  # 123.50 mm total height

    # Local Z profile (`z_loc = 0 .. 123.50 mm`):
    #   - `0.0 ..  7.5 mm` (`Z_w = 108.0..115.5`): Bottom registration stem (`R = 8.25 mm` -> Ø16.5 mm, 0.35 mm radial clearance in Ø17.2 mm cup!)
    #   - `7.5 .. 24.0 mm` (`Z_w = 115.5..132.0`): Smooth 45°-safe flare from `R = 8.25 mm` to `R_GROOVE = 13.80 mm` (Ø27.6 mm)!
    #   - `24.0 .. 104.0 mm` (`Z_w = 132.0..212.0` = `80.0 mm` tall!): Straight `Ø27.60 mm` Helical WS2812B Drum!
    #   - `104.0 .. 116.5 mm` (`Z_w = 212.0..224.5`): Smooth 45°-safe upper cone from `R_RIB = 15.35 mm` down to `R = 7.65 mm`!
    #   - `116.5 .. 123.5 mm` (`Z_w = 224.5..231.5`): Upper registration pin (`R = 7.65 mm` -> Ø15.3 mm inside Ø16.0 mm upper U-cradle!)
    R_GROOVE = 13.80   # Ø27.60 mm LED strip bed -> maintains 9.8..14.3 mm diffusion air gap across main pear belly!
    R_RIB    = 15.35   # 1.55 mm tall 45°-chamfered helical separator rib (Ø30.70 mm outer, ZERO supports!)
    R_BORE   = 12.15   # Ø24.30 mm hollow internal electronics bore (`1.65 mm` solid structural wall = 4 Bambu loops!)

    HELIX_PITCH    = 14.80  # 14.80 mm pitch -> ~5.0 turns over 76 mm = ~440 mm (~27 LEDs at 60 LEDs/m!)
    RIB_FLAT_HALF  = 0.45   # 0.90 mm flat crest
    RIB_SLOPE_Z    = 1.55   # Exact 45° support-free slope!
    RIB_TOTAL_HALF = RIB_FLAT_HALF + RIB_SLOPE_Z  # 2.00 mm -> Clear flat LED bed = 14.80 - 4.00 = 10.80 mm!

    def spiral_outer_r(deg: float, zl: float) -> float:
        if zl <= 7.50:
            return 8.25
        elif zl < 24.00:
            # Smooth linear 45°-safe cone (`ΔR = 5.55 mm` over `ΔZ = 16.5 mm` -> only 18.6° from vertical!)
            t = (zl - 7.50) / (24.00 - 7.50)
            return 8.25 + t * (R_GROOVE - 8.25)
        elif zl <= 104.00:
            r = R_GROOVE
            # Bottom & top end keeper rims on the drum (`24.0..26.0` and `102.0..104.0`)
            if zl < 26.05:
                dz_b = zl - 24.00
                r_end = R_RIB if dz_b <= 0.50 else R_RIB - (dz_b - 0.50)
                r = max(r, r_end)
            elif zl > 101.95:
                dz_t = 104.00 - zl
                r_end = R_RIB if dz_t <= 0.50 else R_RIB - (dz_t - 0.50)
                r = max(r, r_end)

            # Continuous helical rib across `25.0 .. 103.0 mm`
            u = (deg % 360.0) / 360.0
            for kt in range(-1, 7):
                zc = 26.50 + (kt + u) * HELIX_PITCH
                dz = abs(zl - zc)
                if dz <= RIB_TOTAL_HALF and 24.8 < zl < 103.2:
                    if dz <= RIB_FLAT_HALF:
                        h_rib = R_RIB - R_GROOVE
                    else:
                        h_rib = (R_RIB - R_GROOVE) * (1.0 - (dz - RIB_FLAT_HALF) / RIB_SLOPE_Z)
                    r = max(r, R_GROOVE + h_rib)
            return r
        elif zl < 116.50:
            # Upper 45°-safe cone (`ΔR = 7.70 mm` over `ΔZ = 12.50 mm` -> 31.6° from vertical, ZERO supports!)
            t = (zl - 104.00) / (116.50 - 104.00)
            return R_RIB + t * (7.65 - R_RIB)
        else:
            return 7.65

    def spiral_inner_r(zl: float) -> float:
        """
        Internal hollow electronics & wire bore (`z_loc = 0 .. 123.5 mm`, 100% open through both ends
        with 45°-safe internal transitions so ZERO internal supports are ever needed!):
          - `0.0 .. 10.0 mm`: `R_in = 5.40 mm` (`Ø10.8 mm` USB-C cord / JST wire conduit!)
          - `10.0 .. 24.0 mm`: Smooth cone `R_in = 5.40 -> 12.15 mm` (`25.7°` from vertical — ZERO supports!)
          - `24.0 .. 103.5 mm`: Full `R_BORE = 12.15 mm` (`Ø24.30 mm × 79.5 mm` tall ESP32 + 1S LiPo chamber!)
          - `103.5 .. 116.5 mm`: Smooth cone `R_in = 12.15 -> 4.80 mm` (`29.5°` from vertical — ZERO supports!)
          - `116.5 .. 123.5 mm`: `R_in = 4.80 mm` (`Ø9.6 mm` top heat-vent / finger-grip bore!)
        """
        if zl <= 10.00:
            return 5.40
        elif zl < 24.00:
            return 5.40 + ((zl - 10.00) / 14.00) * (R_BORE - 5.40)
        elif zl <= 103.50:
            return R_BORE
        elif zl < 116.50:
            return R_BORE + ((zl - 103.50) / 13.00) * (4.80 - R_BORE)
        else:
            return 4.80

    # Build crisp ~235k-triangle watertight tubular mesh (`240 angles × 280 Z-slices` = 0.44 mm Z step, right in MakerWorld sweet spot!)
    N_SA = 240
    N_SZ = 280
    s_angs = np.linspace(0.0, 2.0 * math.pi, N_SA, endpoint=False)
    s_zs = np.linspace(0.0, SP_H, N_SZ)

    bm_sp = bmesh.new()
    sp_out_rings = []
    sp_in_rings = []
    for zl in s_zs:
        zf = float(zl)
        ri = spiral_inner_r(zf)
        r_out_row = []
        r_in_row = []
        for a in s_angs:
            deg = math.degrees(float(a))
            ro = spiral_outer_r(deg, zf)
            ca, sa = math.cos(float(a)), math.sin(float(a))
            r_out_row.append(bm_sp.verts.new((ro * ca, ro * sa, Z_SP_BOT + zf)))
            r_in_row.append(bm_sp.verts.new((ri * ca, ri * sa, Z_SP_BOT + zf)))
        sp_out_rings.append(r_out_row)
        sp_in_rings.append(r_in_row)

    for kz in range(N_SZ - 1):
        for ja in range(N_SA):
            jn = (ja + 1) % N_SA
            bm_sp.faces.new([sp_out_rings[kz][ja], sp_out_rings[kz][jn], sp_out_rings[kz + 1][jn], sp_out_rings[kz + 1][ja]])
            bm_sp.faces.new([sp_in_rings[kz][jn], sp_in_rings[kz][ja], sp_in_rings[kz + 1][ja], sp_in_rings[kz + 1][jn]])

    # Annular bottom (`kz = 0`) & top (`kz = N_SZ - 1`) caps
    for ja in range(N_SA):
        jn = (ja + 1) % N_SA
        bm_sp.faces.new([sp_in_rings[0][ja], sp_in_rings[0][jn], sp_out_rings[0][jn], sp_out_rings[0][ja]])
        bm_sp.faces.new([sp_out_rings[-1][ja], sp_out_rings[-1][jn], sp_in_rings[-1][jn], sp_in_rings[-1][ja]])

    spiral_world = make_obj_from_bmesh(bm_sp, "LED_6_Spiral_World")

    # Add Internal Sparkle Motion Mini ESP32 Cradle Rails + Support Stop Shelf inside the `Ø24.3 mm` bore!
    # Sparkle Motion Mini PCB: `19.8 mm` wide × `7.3 mm` thick × `31.6 mm` tall.
    # Place board in `X ∈ [-10.3 .. +10.3 mm]`, `Y ∈ [-2.0 .. +6.2 mm]` (`z_loc = 25.0 .. 58.0 mm`, `Z_w = 133.0..166.0`),
    # with a 45°-chamfered bottom stop ledge at `z_loc = 24.5 mm` (leaving the center `X ∈ [-6.5..+6.5]` wide open
    # so a standard `12.4 × 6.6 mm` USB-C cable plug head plugs straight UP into the bottom of the ESP32!!)!
    rail_cut_usbc = make_box("USBC_Plug_Bay", -6.60, 6.60, -16.0, 5.50, Z_SP_BOT - 1.0, Z_SP_BOT + 26.5)
    # Rear `-Y` Cable & Finger Access Slot (`45°` pointed roof at top -> ZERO overhang supports!):
    #   - Narrow `5.0 mm` wide rear USB-C cord slot from `z_loc = 0 .. 26.0 mm` (`Y <= -2.0 mm`) so you plug the
    #     USB-C cable into the ESP32 OUTSIDE the column, slide the ESP32 in through the rear/bottom, and tuck the cord!
    #   - Wait: let's make a clean `13.2 mm`-wide Rear Access Window (`z_loc = 26.0 .. 94.0 mm`, `Z_w = 134..202 mm`)
    #     right at `270°` (`-Y`, directly behind the solid opaque rear metal cage mullion so 0% of the slot ever faces
    #     a glass pane!) with a `45°` pointed gothic arch top (`z_loc = 94.0 -> 100.6 mm`)!
    #     Check what that `13.2 mm` rear `-Y` window gives the builder:
    #       1. Slide BOTH the wired Sparkle Motion Mini ESP32 AND the 1S LiPo battery straight in/out from the back!
    #       2. Press the `'0'` Mode Button, unplug the JST battery lead, or plug in a USB-C cable in 1 second!
    #       3. LED strip wraps 330° on solid channel + bridges a tiny 13mm chord right behind the opaque rear rib!
    def make_pointed_arch_cutter_y(name: str, half_w: float, z_bot: float, z_shoulder: float, y0: float, y1: float):
        """Box from `z_bot` to `z_shoulder` topped by a 45° support-free pointed gable roof at `z_shoulder + half_w`."""
        bm = bmesh.new()
        z_peak = z_shoulder + half_w
        pts = [
            (-half_w, z_bot),
            ( half_w, z_bot),
            ( half_w, z_shoulder),
            ( 0.0,    z_peak),
            (-half_w, z_shoulder),
        ]
        v_f = [bm.verts.new((px, y0, pz)) for px, pz in pts]
        v_b = [bm.verts.new((px, y1, pz)) for px, pz in pts]
        bm.faces.new(list(reversed(v_f)))
        bm.faces.new(v_b)
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new([v_f[k], v_f[kn], v_b[kn], v_b[k]])
        return make_obj_from_bmesh(bm, name)

    #Wait: Sparkle Motion Mini is `19.8 mm` wide, while `Ø24.3 mm` top bore? Remember at top (`z_loc = 103.5..123.5`),
    # `spiral_inner_r` tapered down to `4.80 mm`! If the rear slot is `13.2 mm` wide, can a `19.8 × 7.3 mm` board
    # go in sideways (`7.3 mm < 13.2 mm`!!) and rotate `90°` inside the `Ø24.3 mm` (`> 21.1 mm` diagonal!!) bore?!
    # YES!! `7.3 mm` thick board slides Effortlessly through a `13.6 mm` slot (`6.3 mm` spare room!) and turns flat
    # inside the `Ø24.3 mm` bore!! AND a `1S LiPo` (`~18 × 8 mm`) ALSO slides straight in edgewise (`8 mm < 13.6 mm`)
    # and lays flat inside the upper bay!!
    rear_access_arch = make_pointed_arch_cutter_y(
        "Rear_Access_Arch",
        half_w=6.80,                    # 13.60 mm wide! Fits 7.3mm ESP32 & 9mm LiPo edgewise, bridges cleanly under 10mm LED strip!
        z_bot=Z_SP_BOT + 25.5,
        z_shoulder=Z_SP_BOT + 93.0,     # Peak at z_loc = 99.8 mm (< 102 mm top keeper rim!)
        y0=-20.0,
        y1=-4.0,
    )
    rear_cord_slot = make_pointed_arch_cutter_y(
        "Rear_USBC_Cord_Slot",
        half_w=2.50,                    # 5.00 mm wide USB-C cable slot all the way down through the bottom stem!
        z_bot=Z_SP_BOT - 1.0,
        z_shoulder=Z_SP_BOT + 27.0,
        y0=-20.0,
        y1=0.0,
    )
    # Also add two +X/-X `45°` pointed-arch LED Strip Wire Entry Tunnels (`z_loc = 25.5..32.5` at +X and `z_loc = 94.5..101.5` at +X)
    # so the soldered LED strip input wires pass straight from inside the hollow ESP32 bay out onto the helical start/end!
    def make_pointed_arch_cutter_x(name: str, half_y: float, z_bot: float, z_shoulder: float, x0: float, x1: float):
        bm = bmesh.new()
        z_peak = z_shoulder + half_y
        pts = [
            (-half_y, z_bot),
            ( half_y, z_bot),
            ( half_y, z_shoulder),
            ( 0.0,    z_peak),
            (-half_y, z_shoulder),
        ]
        v_0 = [bm.verts.new((x0, py, pz)) for py, pz in pts]
        v_1 = [bm.verts.new((x1, py, pz)) for py, pz in pts]
        bm.faces.new(v_0)
        bm.faces.new(list(reversed(v_1)))
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new([v_0[kn], v_0[k], v_1[k], v_1[kn]])
        return make_obj_from_bmesh(bm, name)

    wire_port_bot = make_pointed_arch_cutter_x("WirePort_Bot", half_y=3.20, z_bot=Z_SP_BOT + 25.5, z_shoulder=Z_SP_BOT + 30.5, x0=6.0, x1=20.0)
    wire_port_top = make_pointed_arch_cutter_x("WirePort_Top", half_y=3.20, z_bot=Z_SP_BOT + 94.0, z_shoulder=Z_SP_BOT + 98.8, x0=6.0, x1=20.0)

    for sc in (rail_cut_usbc, rear_access_arch, rear_cord_slot, wire_port_bot, wire_port_top):
        bool_op(spiral_world, sc, "DIFFERENCE", solver_pref="EXACT")
        bpy.data.objects.remove(sc, do_unlink=True)

    # ========================================================================
    # 8. Export All 6 Modular STLs in Ideal Zero-Support / Build-Plate Orientations!
    # ========================================================================
    def export_placed_z0(src_obj, out_path: Path, rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        c = clone_obj(src_obj, "Exp_" + out_path.stem)
        if any(abs(a) > 1e-6 for a in rot_euler):
            mat_r = mathutils.Euler(rot_euler, "XYZ").to_matrix().to_4x4()
            c.data.transform(mat_r)
            c.data.update()
        vv = np.empty(len(c.data.vertices) * 3, dtype=np.float64)
        c.data.vertices.foreach_get("co", vv)
        vv = vv.reshape(-1, 3)
        cx_e = 0.5 * float(vv[:, 0].min() + vv[:, 0].max())
        cy_e = 0.5 * float(vv[:, 1].min() + vv[:, 1].max())
        z_min_e = float(vv[:, 2].min())
        vv[:, 0] -= cx_e
        vv[:, 1] -= cy_e
        vv[:, 2] -= z_min_e
        c.data.vertices.foreach_set("co", vv.ravel())
        c.data.update()
        sp = vv.max(axis=0) - vv.min(axis=0)
        print(f"[Export] {out_path.name}: {sp[0]:.2f} × {sp[1]:.2f} × {sp[2]:.2f} mm (Z_min=0.00)")
        clean_and_export_stl(c, out_path)
        bpy.data.objects.remove(c, do_unlink=True)

    # 1. Main Frame: upright on its wide flat circular pedestal base (`249.4 mm` tall < `250 mm`!)
    export_placed_z0(frame_world, out_frame)
    # 2. Rear Magnetic Cage Door: upright on its flat lower collar shelf (`124.4 mm` tall)
    export_placed_z0(door_world, out_door)
    # 3. Bottom Finial Pendant: rotated +90° around X so its flat front/back face lays flat on build plate (or upright?
    #    Wait: remember at Z=34..37 the clevis + tenon sticks out in Y=[-11.5..+9.0] while the diamond blades are Y=[-3.8..+3.8]!
    #    If laid on +Y (`rot_x = -90°`), the flat front of the tenon is at Y=+9.0 while diamond is at Y=+3.8 (5mm step).
    #    Wait: standing upright on Z (`rot_x = 180°`, upside-down on its wide flat Z=83.6 neck/tenon top? No, tenon has 45° dovetail!).
    #    Check upright vs flat: if rotated `rot_x = +90°` (`-Y` back face down on build plate), `-Y = -11.5` is on the plate and
    #    only minimal tree support touches the hidden back, OR upright on a tiny brim! Let's check upright vs flat: keeping it
    #    upright (`rot=(0,0,0)`) or `rot_x = +90°` — wait: let's check the diamond pendant side profile! The diamond tip at Z=0
    #    is sharp; if flipped `180°` around X (`top flat collar at Z=83.58`? No, the tenon sticks above Z=83.58 to Z=89.18 with a
    #    100% DEAD-FLAT TOP FACE AT Z=89.18 mm (`14.2 × 20.5 mm` flat rectangle!!), and the diamond arms taper upward at ~35°!).
    #    FLIPPING `pendant_world` 180° AROUND X PUTS THAT `14.2 × 20.5 MM` DEAD-FLAT TENON TOP DIRECTLY ON `Z = 0`!!
    export_placed_z0(pendant_world, out_pendant, rot_euler=(math.pi, 0.0, 0.0))
    # 4 & 5. Front & Rear Translucent Diffusers: upright on their flat Z=113.8 bottom rim (max wall angle <23° -> ZERO supports!)
    export_placed_z0(fdiff_world, out_fdiff)
    export_placed_z0(rdiff_world, out_rdiff)
    # 6. Helical Spiral Column + ESP32 Core: upright at Z=0 (`ZERO supports`!)
    export_placed_z0(spiral_world, out_spiral)

    # ========================================================================
    # 9. Headless Blender 5.2 Multi-View Verification Renders!
    # ========================================================================
    # Build visual mockups of the Blue Flame Helical WS2812B Strip, Sparkle Motion Mini ESP32, 1S LiPo & Magnets
    bm_led = bmesh.new()
    u_vals = np.linspace(0.10, 4.95, 260)
    for k in range(len(u_vals) - 1):
        for side in (0, 1):
            uu = float(u_vals[k + side])
            ang_l = uu * 2.0 * math.pi
            zc_l = Z_SP_BOT + 26.50 + (uu + 0.5) * HELIX_PITCH
            if side == 0:
                v_lo_0 = bm_led.verts.new(((R_GROOVE + 0.35) * math.cos(ang_l), (R_GROOVE + 0.35) * math.sin(ang_l), zc_l - 4.8))
                v_hi_0 = bm_led.verts.new(((R_GROOVE + 0.35) * math.cos(ang_l), (R_GROOVE + 0.35) * math.sin(ang_l), zc_l + 4.8))
            else:
                v_lo_1 = bm_led.verts.new(((R_GROOVE + 0.35) * math.cos(ang_l), (R_GROOVE + 0.35) * math.sin(ang_l), zc_l - 4.8))
                v_hi_1 = bm_led.verts.new(((R_GROOVE + 0.35) * math.cos(ang_l), (R_GROOVE + 0.35) * math.sin(ang_l), zc_l + 4.8))
        bm_led.faces.new([v_lo_0, v_lo_1, v_hi_1, v_hi_0])
    bmesh.ops.solidify(bm_led, geom=bm_led.faces[:], thickness=1.1)
    led_mock = make_obj_from_bmesh(bm_led, "Mock_WS2812B_BlueFlame")

    esp_mock = make_box("Mock_SparkleMotionMini", -9.9, 9.9, -1.5, 5.8, Z_SP_BOT + 26.5, Z_SP_BOT + 58.1)
    lipo_mock = make_box("Mock_1SLiPo", -9.0, 9.0, -2.5, 5.5, Z_SP_BOT + 61.5, Z_SP_BOT + 96.5)

    scene = bpy.context.scene
    avail_engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail_engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1400
    scene.render.film_transparent = False

    if not scene.world:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.04, 0.05, 0.08, 1.0)
        bg.inputs[1].default_value = 0.90

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.34, metal: float = 0.0, emit: float = 0.0, alpha: float = 1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        if alpha < 1.0 and hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metal
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if emit > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = emit
        return m

    mat_metal = make_mat("M_DarkSilver", (0.46, 0.50, 0.58, 1.0), rough=0.30, metal=0.65)
    mat_door  = make_mat("M_RearDoor",   (0.36, 0.42, 0.54, 1.0), rough=0.32, metal=0.60)
    mat_pend  = make_mat("M_Pendant",    (0.50, 0.54, 0.62, 1.0), rough=0.30, metal=0.65)
    mat_glass = make_mat("M_SoulGlass",  (0.58, 0.76, 1.00, 1.0), rough=0.18, emit=0.55, alpha=0.62)
    mat_sp    = make_mat("M_SpiralCol",  (0.18, 0.20, 0.26, 1.0), rough=0.38)
    mat_flame = make_mat("M_BlueFlame",  (0.22, 0.52, 1.00, 1.0), rough=0.20, emit=3.20)
    mat_mcu   = make_mat("M_Adafruit",   (0.58, 0.16, 0.85, 1.0), rough=0.30)
    mat_lipo  = make_mat("M_LiPo",       (0.86, 0.89, 0.94, 1.0), rough=0.25, metal=0.40)

    for o, m in [
        (frame_world, mat_metal),
        (door_world, mat_door),
        (pendant_world, mat_pend),
        (fdiff_world, mat_glass),
        (rdiff_world, mat_glass),
        (spiral_world, mat_sp),
        (led_mock, mat_flame),
        (esp_mock, mat_mcu),
        (lipo_mock, mat_lipo),
    ]:
        o.data.materials.clear()
        o.data.materials.append(m)

    lights_spec = [
        ("Key",  ( 0.85,  1.15, 0.75), 4.2, (0.96, 0.97, 1.00)),
        ("Fill", (-1.10,  0.85, 0.35), 2.4, (0.78, 0.86, 1.00)),
        ("Back", (-0.65, -1.20, 0.65), 3.6, (0.88, 0.92, 1.00)),
        ("Rim",  ( 0.75, -1.05, 0.80), 2.8, (0.70, 0.80, 1.00)),
    ]
    for lname, dvec, eng, col in lights_spec:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 600.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    # Add an internal blue soulfire point light inside the globe for realistic glowing renders!
    pl_d = bpy.data.lights.new("SoulfireCore", type="POINT")
    pl_d.energy = 180.0
    pl_d.color = (0.28, 0.55, 1.0)
    pl_o = bpy.data.objects.new("SoulfireCore", pl_d)
    scene.collection.objects.link(pl_o)
    pl_o.location = (0.0, 0.0, 172.0)

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 55
    cam_d.clip_start = 1.0
    cam_d.clip_end = 3500.0
    cam = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim_cam(pos: tuple[float, float, float], target: tuple[float, float, float]):
        cam.location = mathutils.Vector(pos)
        direction = mathutils.Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # --- Render 1 (`09_..._Assembled_Hero.png`): Full-Height Front (+Y) 3/4 Illuminated Hero View ---
    render_frontback.parent.mkdir(parents=True, exist_ok=True)
    aim_cam((315.0, 620.0, 205.0), (0.0, 0.0, 166.5))
    scene.render.filepath = str(render_frontback)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved assembled hero view -> {render_frontback.name}")

    # --- Render 1B (`13_..._Flush_Pedestal_Base.png`): Exact Rear-3/4 Angle of User Photo 5 Showing 100% Flush Pedestal Plug! ---
    render_pedestal = render_frontback.parent / "13_Flinns_Lantern_Verify_Flush_Pedestal_Base.png"
    aim_cam((135.0, -235.0, 145.0), (0.0, -8.0, 80.0))
    scene.render.filepath = str(render_pedestal)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved flush pedestal base close-up -> {render_pedestal.name}")

    # --- Render 1C (`12_..._360_ZeroGap_Diffusers.png`): Exact Side Seam View of Closed Diffusers Alone (Matching User Photo 1!) ---
    render_diff360 = render_frontback.parent / "12_Flinns_Lantern_Verify_360_ZeroGap_Diffusers.png"
    for hide_o in (frame_world, door_world, pendant_world, spiral_world, led_mock, esp_mock, lipo_mock):
        hide_o.hide_render = True
    mat_diff_pearl = make_mat("M_PearlDiff", (0.90, 0.88, 0.85, 1.0), rough=0.26, metal=0.05, alpha=1.0)
    fdiff_world.data.materials[0] = mat_diff_pearl
    rdiff_world.data.materials[0] = mat_diff_pearl
    # Show closed pair on left + slightly separated (`8 mm`) clone pair on right so BOTH 0.0mm closed seam AND shiplap tongue show!
    fdiff_open = clone_obj(fdiff_world, "Diff_Open_Front")
    rdiff_open = clone_obj(rdiff_world, "Diff_Open_Rear")
    fdiff_world.location = (0.0, -38.0, 0.0)
    rdiff_world.location = (0.0, -38.0, 0.0)
    fdiff_open.location  = (0.0,  46.0, 0.0)
    rdiff_open.location  = (0.0,  34.0, 0.0)  # 12 mm separated so you can see the shiplap tongue!
    bpy.context.view_layer.update()
    aim_cam((285.0, 4.0, 178.0), (0.0, 2.0, 170.0))
    scene.render.filepath = str(render_diff360)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved 360-degree zero-gap shiplap diffuser close-up -> {render_diff360.name}")

    bpy.data.objects.remove(fdiff_open, do_unlink=True)
    bpy.data.objects.remove(rdiff_open, do_unlink=True)
    fdiff_world.location = (0.0, 0.0, 0.0)
    rdiff_world.location = (0.0, 0.0, 0.0)
    fdiff_world.data.materials[0] = mat_glass
    rdiff_world.data.materials[0] = mat_glass
    for hide_o in (frame_world, door_world, pendant_world, spiral_world, led_mock, esp_mock, lipo_mock):
        hide_o.hide_render = False

    # --- Render 2 (`11_..._RearMagneticAccess_CloseUp.png`): Rear Magnetic Door Open Close-Up ---
    door_world.location = (0.0, -105.0, 0.0)
    rdiff_world.location = (0.0, -56.0, 0.0)
    bpy.context.view_layer.update()
    aim_cam((-215.0, -345.0, 205.0), (0.0, -30.0, 170.0))
    scene.render.filepath = str(render_access)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved rear magnetic access close-up -> {render_access.name}")

    # --- Render 3 (`10_..._Exploded_6Part_Kit.png`): Full 6-Part Exploded Kit ---
    fdiff_world.location   = (0.0,  78.0,   0.0)
    frame_world.location   = (0.0, 162.0,   0.0)
    pendant_world.location = (0.0, 162.0, -48.0)
    rdiff_world.location   = (0.0, -78.0,   0.0)
    door_world.location    = (0.0, -155.0,  0.0)
    bpy.context.view_layer.update()
    aim_cam((-680.0, 30.0, 235.0), (0.0, 10.0, 152.0))
    scene.render.filepath = str(render_exploded)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved 6-part exploded kit -> {render_exploded.name}")

    # Reset all parts to assembled `(0, 0, 0)` for --- Render 4 (`08_..._CrossSection_BlueFlame.png`) ---
    for o in (frame_world, door_world, pendant_world, fdiff_world, rdiff_world, spiral_world, led_mock, esp_mock, lipo_mock):
        o.location = (0.0, 0.0, 0.0)
    mat_glass_solid = make_mat("M_GlassCutaway", (0.68, 0.90, 1.0, 1.0), rough=0.25, emit=0.15, alpha=1.0)
    fdiff_world.data.materials[0] = mat_glass_solid
    rdiff_world.data.materials[0] = mat_glass_solid
    bpy.context.view_layer.update()

    # Slice removing `X < 0` using pure `bmesh.ops.bisect_plane` so open/closed render mocks NEVER invert!
    for co in (frame_world, door_world, pendant_world, fdiff_world, rdiff_world, spiral_world, led_mock, esp_mock, lipo_mock):
        bm_c = bmesh.new()
        bm_c.from_mesh(co.data)
        res_c = bmesh.ops.bisect_plane(
            bm_c,
            geom=bm_c.verts[:] + bm_c.edges[:] + bm_c.faces[:],
            plane_co=(0.0, 0.0, 0.0),
            plane_no=(-1.0, 0.0, 0.0),  # Normal points toward -X -> clear_outer removes X < 0!
            clear_outer=True,
            clear_inner=False,
        )
        cut_ed = [g for g in res_c["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if cut_ed and co not in (spiral_world, led_mock):
            try:
                bmesh.ops.triangle_fill(bm_c, use_beauty=True, use_dissolve=False, edges=cut_ed)
            except Exception:
                pass
        bm_c.to_mesh(co.data)
        co.data.update()
        bm_c.free()

    aim_cam((-520.0, -65.0, 180.0), (0.0, 0.0, 168.0))
    scene.render.filepath = str(render_cross)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved Y-Z cutaway cross-section -> {render_cross.name}")


# ============================================================================
# PART B: Host CLI Entrypoint
# ============================================================================
def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(description="Build MW_60 Flinn's Lantern 6-Part Illuminated EmberCore Kit.")
    parser.add_argument("--project", default="MW_60_Flinns_Lantern")
    parser.add_argument("--height-mm", type=float, default=333.0)
    args = parser.parse_args()

    proj_dir = MW_MODELS_DIR / args.project
    work_dir = proj_dir / "04_Blender_Working"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    v1_path = stl_dir / "Flinns_Lantern_v1.stl"
    orig_backup = work_dir / "Flinns_Lantern_v1_Original_150mm_Backup.stl"
    work_dir.mkdir(parents=True, exist_ok=True)
    if not orig_backup.exists() and v1_path.exists():
        shutil.copy2(v1_path, orig_backup)
        print(f"[Backup] Saved original 150 mm v1 STL -> {orig_backup.name}")

    src_stl = orig_backup if orig_backup.exists() else v1_path

    cfg = {
        "src_stl": str(src_stl),
        "target_height_mm": args.height_mm,
        "out_v1": str(v1_path),
        "out_frame": str(stl_dir / "Flinns_Lantern_LED_1_Main_Frame_mm.stl"),
        "out_door": str(stl_dir / "Flinns_Lantern_LED_2_Rear_Magnetic_Cage_Door_mm.stl"),
        "out_pendant": str(stl_dir / "Flinns_Lantern_LED_3_Bottom_Finial_Pendant_mm.stl"),
        "out_fdiff": str(stl_dir / "Flinns_Lantern_LED_4_Front_Diffuser_Shell_mm.stl"),
        "out_rdiff": str(stl_dir / "Flinns_Lantern_LED_5_Rear_Diffuser_Shell_mm.stl"),
        "out_spiral": str(stl_dir / "Flinns_Lantern_LED_6_Spiral_Column_ESP32_Core_mm.stl"),
        "render_cross": str(photos_dir / "08_Flinns_Lantern_Verify_CrossSection_BlueFlame.png"),
        "render_frontback": str(photos_dir / "09_Flinns_Lantern_Verify_Assembled_Hero.png"),
        "render_exploded": str(photos_dir / "10_Flinns_Lantern_Verify_Exploded_6Part_Kit.png"),
        "render_access": str(photos_dir / "11_Flinns_Lantern_Verify_RearMagneticAccess_CloseUp.png"),
    }

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        cfg_path,
    ]
    print(f"Engineering MW_60 Flinn's Lantern 6-Part EmberCore Kit in {Path(blender_exe).parent.name}...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.stderr:
        print(res.stderr)
    if res.returncode != 0:
        raise RuntimeError(f"Blender exited with code {res.returncode}")

    print("\n=== FINAL 2-MANIFOLD & TRIANGLE AUDIT ===")
    for k in ("out_v1", "out_frame", "out_door", "out_pendant", "out_fdiff", "out_rdiff", "out_spiral"):
        p = Path(cfg[k])
        info = inspect_stl_file(p)
        wt = audit_stl_watertight(p)
        status = "PASS (100% Watertight)" if wt["is_closed_manifold"] else f"CHECK: {wt}"
        print(f"  {p.name:52s} | {info['triangles']:7,d} tris | {info['size_mb']:5.2f} MB | {status}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # type: ignore

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        argv = sys.argv
        run_inside_blender(argv[argv.index("--") + 1])
    else:
        run_from_host()
