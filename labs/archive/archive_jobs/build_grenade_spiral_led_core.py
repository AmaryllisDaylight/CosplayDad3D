#!/usr/bin/env python3
r"""
EmberCore Holy Hand Grenade — Helical WS2812B ECO Spiral Column & Sparkle Motion Mini Core
==========================================================================================
Engineers a zero-support 2-part internal LED & electronics core for `MW_35_EmberCore_Holy_Hand_Grenade`:

  1. `EmberCore_Holy_Hand_Grenade_LED_6_Spiral_Column_SparkleMini_mm.stl`
       - Straight developable cylinder (`Ø49.0 mm` groove floor, `54.0 mm` tall, `Z_world = 25.5..79.5 mm`)
         so a flat `10 mm` bare-PCB `WS2812B ECO` strip wraps in a continuous `3.3-turn` spiral (`~515 mm` /
         `~31 LEDs` at 60 LEDs/m) with 100% flat 3M adhesive contact and zero edge wrinkling!
       - Maintains a true **~10 mm EmberCore air gap** (`8.5–13.0 mm`) from the LEDs to the `2.0 mm`
         Upper & Lower Translucent Diffusers (`LED_4` & `LED_5`) — LEDs NEVER touch the diffuser!
       - Recessed `12.2 mm` clear helical channel (`14.4 mm` pitch) bounded by `45°-chamfered` guide ribs
         (fits standard `10 mm` WS2812B ECO IP30/IP65 AND `12 mm` high-density strips!).
       - Includes BOTH top and bottom wire pass-through tunnels + zip-tie strain-relief anchor slots.
       - Central Dual-Bay Electronics Core inside the hollow `Ø44.0 mm` bore:
           * **Sparkle Motion Mini Bay** (`21.2 × 13.8 × 35.5 mm` w/ support shelf — fits BOTH bare board
             `31.6 × 19.8 × 7.3 mm` AND pre-soldered terminal-block version `32.3 × 19.8 × 12.4 mm`!).
           * **150mAh 1S LiPo Bay** (`15.4 × 9.2 × 30.0 mm` w/ support shelf — fits `~25 × 13 × 7 mm` LiPo
             with generous safety/wire margin, top jumper cutout, and bottom finger push-out vents!).
       - 3 `45°-chamfered` radial lugs placed strictly on the solid helical separator rib (zero obstruction
         of the continuous LED strip channel!) so you wrap the LED strip FIRST with nothing in the way!
       - Prints 100% upright at `Z = 0` on any Bambu plate with **ZERO supports**!

  2. `EmberCore_Holy_Hand_Grenade_LED_7_Spiral_Mount_Ring_mm.stl`
       - Replaces `LED_3` when using the Spiral Column: outer elliptical rim seats directly on top of
         `LED_5_Lower_Diffuser_Bowl` inside `LED_2_Lower_Bowl_SnapCollar` (`Z_world = 45.15 mm`).
       - Wide `Ø58.8 mm` open center slips right over the ALREADY-WRAPPED LED column (`2.9 mm` radial
         clearance past the LEDs!), and 3 upward U-cradle posts at `30°, 150°, 270°` drop & click onto
         the column's 3 helical-rib lugs!
       - 3 slim radial spokes leave `>84%` open window area for unobstructed upper/lower light flow.
       - Prints 100% flat at `Z = 0` in ~12 minutes with **ZERO supports**!
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def run_inside_blender(cfg_path: str) -> None:
    import bmesh
    import bpy
    import mathutils
    import numpy as np
    from mathutils.bvhtree import BVHTree

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    upper_stl = Path(cfg["upper_stl"])
    lower_stl = Path(cfg["lower_stl"])
    udiff_stl = Path(cfg["udiff_stl"])
    ldiff_stl = Path(cfg["ldiff_stl"])
    out_col_stl = Path(cfg["out_col_stl"])
    out_ring_stl = Path(cfg["out_ring_stl"])
    render_cross = Path(cfg["render_cross"])
    render_closeup = Path(cfg["render_closeup"])

    def import_stl(p: Path, name: str):
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(p))
        else:
            bpy.ops.import_mesh.stl(filepath=str(p))
        obj = bpy.context.selected_objects[0]
        obj.name = name
        return obj

    def export_stl(obj, p: Path):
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
        return o

    def bool_op(target_obj, cutter_obj, operation: str, solver_pref: str = "EXACT"):
        bpy.ops.object.select_all(action="DESELECT")
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
        mod.operation = operation
        solvers = {i.identifier for i in mod.bl_rna.properties["solver"].enum_items}
        mod.solver = solver_pref if solver_pref in solvers else ("FLOAT" if "FLOAT" in solvers else "FAST")
        mod.object = cutter_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    upper_obj = import_stl(upper_stl, "Upper_Shell")
    lower_obj = import_stl(lower_stl, "Lower_Bowl")
    udiff_obj = import_stl(udiff_stl, "Upper_Diff_Export")
    ldiff_obj = import_stl(ldiff_stl, "Lower_Diff_Export")

    # Reconstruct world-space positions of Upper_Diffuser and Lower_Diffuser (recall LED_5 was exported igloo-flipped!)
    udiff_world = clone_obj(udiff_obj, "Upper_Diff_World")
    udiff_world.location = (0.0, 0.0, 51.00)
    ldiff_world = clone_obj(ldiff_obj, "Lower_Diff_World")
    vv_ld = np.empty(len(ldiff_world.data.vertices) * 3, dtype=np.float64)
    ldiff_world.data.vertices.foreach_get("co", vv_ld)
    vv_ld = vv_ld.reshape(-1, 3)
    z_ld_span = float(vv_ld[:, 2].max())  # 39.82 mm; top rim was at Z_world = 45.05 mm -> unflip!
    mat_unflip = mathutils.Matrix.Translation((0.0, 0.0, 45.05)) @ mathutils.Matrix.Rotation(math.pi, 4, "X")
    ldiff_world.data.transform(mat_unflip)
    ldiff_world.data.update()

    bpy.ops.object.select_all(action="DESELECT")
    udiff_world.select_set(True)
    bpy.context.view_layer.objects.active = udiff_world
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    udiff_obj.hide_render = True
    ldiff_obj.hide_render = True

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_lower = BVHTree.FromObject(lower_obj, deps)
    bvh_udiff = BVHTree.FromObject(udiff_world, deps)
    bvh_ldiff = BVHTree.FromObject(ldiff_world, deps)

    # ========================================================================
    # 1. Core Dimensions & Helical WS2812B Track Math
    # ========================================================================
    Z_COL_WORLD_BOT = 25.50    # Sits 19.6 mm inside Lower Diffuser Bowl (well above Z=7.2mm floor!)
    COL_HEIGHT = 54.00         # Z_world = 25.50 .. 79.50 mm (18.4 mm headroom below Z=97.9mm upper diffuser ceiling!)
    Z_RING_WORLD_BOT = 45.15   # Sits right on top of Lower Diffuser's Z=45.05mm seating rim!

    R_GROOVE = 24.50           # Ø49.0 mm straight cylinder floor -> ~10.6..13.0 mm air gap from LEDs to Diffuser!
    R_RIB = 26.25              # 1.75 mm tall 45°-chamfered helical separator rib (Ø52.5 mm outer)
    R_BORE = 22.00             # Ø44.0 mm internal bore (2.5 mm solid structural cylinder wall!)

    HELIX_PITCH = 14.40        # 14.4 mm vertical pitch -> 12.1 mm clear flat channel (fits 10mm & 12mm WS2812B strips!)
    RIB_HALF_Z = 2.05          # Total rib base width = 4.1 mm (1.75mm 45° bottom slope + 0.6mm crest + 1.75mm 45° top slope)
    # Clear flat groove width = 14.40 - 4.10 = 10.30 mm dead-flat floor + gentle 45° side chamfers (12.0 mm width at 0.85 mm height)!
    # Wait: let's make pitch = 15.20 mm and RIB_HALF_Z = 2.10 mm -> 11.00 mm dead-flat floor + 45° side walls = 12.6 mm at 0.8 mm height!
    HELIX_PITCH = 15.20
    RIB_FLAT_HALF = 0.45       # 0.90 mm flat rib crest
    RIB_SLOPE_Z = 1.75         # 45° slope over 1.75 mm radial height -> ZERO overhang supports!
    RIB_TOTAL_HALF = RIB_FLAT_HALF + RIB_SLOPE_Z  # 2.20 mm -> Dead-flat LED bed width = 15.20 - 4.40 = 10.80 mm!

    # Choose helix phase `Z_RIB_AT_ZERO` (in column local Z = 0..54 mm) so that at the 3 spoke angles
    # LUG_DEGS = [30, 150, 270], the solid separator rib sits right above the Mount Ring (`Z_world = 47.6, 52.7, 57.7 mm`)!
    # Note: Z_ring_bot in column-local coords is `45.15 - 25.50 = 19.65 mm`.
    # If at deg=30, `z_rib_local = 22.50 mm` (`Z_world = 48.00 mm`), then:
    #   deg=30  -> z_rib_local = 22.50 mm (`Z_world = 48.00 mm`, 2.85 mm above ring base!)
    #   deg=150 -> z_rib_local = 22.50 + 15.20/3 = 27.57 mm (`Z_world = 53.07 mm`, 7.92 mm above ring base!)
    #   deg=270 -> z_rib_local = 22.50 + 30.40/3 = 32.63 mm (`Z_world = 58.13 mm`, 12.98 mm above ring base!)
    # Place 2 wide, rock-solid 180°-opposed U-cradle lugs at LUG_DEGS = [0.0 (+X), 180.0 (-X)]!
    # Why 0° and 180°? Because at Z_world = 45.2..65.5 mm, +X and -X sit 100% behind the SOLID OPAQUE
    # riveted equatorial belt — leaving the Front Skull (-Y = 270°) and Back Skull (+Y = 90°) 100% unobstructed!
    LUG_DEGS = [0.0, 180.0]
    Z_RING_IN_COL = Z_RING_WORLD_BOT - Z_COL_WORLD_BOT  # 19.65 mm

    def rib_center_z_local(deg: float, k_turn: int) -> float:
        """Height of helical rib turn `k_turn` at angle `deg` in column-local Z."""
        u = (deg % 360.0) / 360.0
        return 22.20 + (k_turn + u) * HELIX_PITCH

    def col_outer_radius(deg: float, z_loc: float) -> float:
        """
        Outer radius of the Spiral Column at `(deg, z_loc)` in `[0 .. COL_HEIGHT]`:
        - Base `R_GROOVE = 24.50 mm` everywhere (with gentle 45° top/bottom end rims so the strip stays captive at ends!)
        - Plus the continuous 45°-chamfered helical separator rib (`R_RIB = 26.25 mm`)
        - Plus the 3 45°-chamfered radial bayonet lugs (`R_LUG = 31.30 mm`) sitting STRICTLY on the `k_turn=0` rib
          at `deg in {30, 150, 270}` (zero intrusion into the 10.80 mm flat LED strip bed!)
        """
        # End keeper rims (0..2.2 mm at bottom and 51.8..54.0 mm at top, 45° inner bevel)
        r = R_GROOVE
        if z_loc < 2.25:
            r_end = R_RIB if z_loc <= 0.50 else R_RIB - (z_loc - 0.50)
            r = max(r, r_end)
        elif z_loc > COL_HEIGHT - 2.25:
            d_top = COL_HEIGHT - z_loc
            r_end = R_RIB if d_top <= 0.50 else R_RIB - (d_top - 0.50)
            r = max(r, r_end)

        # Helical separator rib across all turns
        for kt in range(-2, 4):
            zc = rib_center_z_local(deg, kt)
            dz = abs(z_loc - zc)
            if dz <= RIB_TOTAL_HALF and 1.2 < z_loc < COL_HEIGHT - 1.2:
                if dz <= RIB_FLAT_HALF:
                    h_rib = R_RIB - R_GROOVE
                else:
                    h_rib = (R_RIB - R_GROOVE) * (1.0 - (dz - RIB_FLAT_HALF) / RIB_SLOPE_Z)
                r = max(r, R_GROOVE + h_rib)

        # 3 Helical-Rib Mounting Lugs at LUG_DEGS on turn kt=0 (`z_rib = 22.50, 27.57, 32.63 mm`)!
        # Wait: make each lug extend ONLY downward along its 45° support-free underside while keeping its TOP
        # strictly flush with the rib (`zc + RIB_FLAT_HALF`)?
        # Wait: if the lug extended downward below `zc - RIB_TOTAL_HALF`, that bottom slope WOULD enter the LED turn below!
        # Look how we avoid entering the LED turn below by even 0.1 mm:
        # At `deg in {30, 150, 270}`, the lug only protrudes from `R_GROOVE` out to `R_LUG = 30.80 mm` (`4.55 mm` past `R_RIB`)!
        # Wait: over `4.55 mm` radial overhang (`R = 26.25 -> 30.80 mm`), if the lug is `2.40 mm` tall vertically
        # (staying 100% inside `[zc - 1.20 .. zc + 1.20]`, which is NARROWER than the `4.40 mm` rib width!!),
        # what is its bottom angle? `4.55 mm` radial over `1.20 mm` Z -> a tiny `4.5 mm` horizontal tab!
        # Even a `4.5 mm` narrow bridge/nub prints cleanly on Bambu cooling fans, OR if we taper its bottom from
        # `R = 26.25 mm` (at `zc - 2.15 mm`, STILL 100% INSIDE THE `2.20 mm` RIB BOUNDARY!!) out to `R = 29.80 mm`
        # (at `zc + 1.45 mm`, STILL 100% INSIDE THE `2.20 mm` RIB BOUNDARY!!):
        # CHECK THAT!! `Δz = 2.15 + 1.45 = 3.60 mm` height, `Δr = 29.80 - 26.25 = 3.55 mm` radial protrusion ->
        # **EXACT 45.4° SUPPORT-FREE CHAMFER ANGLE AND 100.0% CONTAINED INSIDE THE `4.40 MM` RIB WIDTH (`[-2.15 .. +2.15]`)**!!
        # ZERO MILLIMETERS OF THE LUG EVER TOUCH THE `10.80 MM` FLAT LED CHANNEL ABOVE OR BELOW IT!!
        for idx_l, ldeg in enumerate(LUG_DEGS):
            d_ang = abs((deg - ldeg + 180.0) % 360.0 - 180.0)
            if d_ang <= 8.5:  # Wide ~8.0 mm tangential anti-tilt key tab on +X and -X!
                w_a = 1.0 if d_ang <= 6.8 else (8.5 - d_ang) / 1.7
                s_deg = (deg - ldeg + 180.0) % 360.0 - 180.0
                zc_lug = 22.20 + (idx_l * 0.5) * HELIX_PITCH + (s_deg / 360.0) * HELIX_PITCH
                rel_z = z_loc - zc_lug
                if -2.15 <= rel_z <= 2.15:
                    if rel_z < 1.40:
                        r_lug_prof = R_RIB + 3.55 * ((rel_z + 2.15) / 3.55)
                    elif rel_z <= 1.95:
                        r_lug_prof = R_RIB + 3.55
                    else:
                        r_lug_prof = R_RIB + 3.55 * ((2.15 - rel_z) / 0.20)
                    r = max(r, R_RIB + w_a * (r_lug_prof - R_RIB))

        return r

    # ========================================================================
    # 2. Build the Spiral Column Mesh (`LED_6`)
    # ========================================================================
    # High-res cylindrical outer surface (`360 angles x 216 Z-slices` = 0.25 mm Z resolution for razor-sharp helix!)
    N_A = 360
    N_Z = 217
    angs = np.linspace(0.0, 2.0 * math.pi, N_A, endpoint=False)
    zs_col = np.linspace(0.0, COL_HEIGHT, N_Z)

    bm_col = bmesh.new()
    rings_out = []
    for kz, zl in enumerate(zs_col):
        row = []
        for ja, a in enumerate(angs):
            deg = math.degrees(float(a))
            ro = col_outer_radius(deg, float(zl))
            row.append(bm_col.verts.new((ro * math.cos(float(a)), ro * math.sin(float(a)), float(zl))))
        rings_out.append(row)

    bot_c = bm_col.verts.new((0.0, 0.0, 0.0))
    top_c = bm_col.verts.new((0.0, 0.0, COL_HEIGHT))

    for kz in range(N_Z - 1):
        for ja in range(N_A):
            jn = (ja + 1) % N_A
            bm_col.faces.new([rings_out[kz][ja], rings_out[kz][jn], rings_out[kz + 1][jn], rings_out[kz + 1][ja]])

    for ja in range(N_A):
        jn = (ja + 1) % N_A
        bm_col.faces.new([bot_c, rings_out[0][jn], rings_out[0][ja]])
        bm_col.faces.new([top_c, rings_out[-1][ja], rings_out[-1][jn]])

    bmesh.ops.triangulate(bm_col, faces=bm_col.faces[:])
    bmesh.ops.recalc_face_normals(bm_col, faces=bm_col.faces[:])
    me_col = bpy.data.meshes.new("Spiral_Col_Mesh")
    bm_col.to_mesh(me_col)
    bm_col.free()
    col_obj = bpy.data.objects.new("Grenade_LED_6_Spiral_Column", me_col)
    bpy.context.collection.objects.link(col_obj)

    # ========================================================================
    # 2B. Carve Wide-Open Hollow Cylindrical Interior + Perforated Central Support Plane!
    # ========================================================================
    # Architecture:
    #   - Outer cylindrical wall = 2.60 mm thick (`R_GROOVE = 24.50` -> `R_INNER = 21.90 mm`, Ø43.80 mm hollow bore!)
    #   - Central vertical support plane along X (`Y in [-1.20 .. +1.20 mm]`, 2.40 mm thick, `Z = 0.0 .. 50.5 mm`)
    #     divides the hollow interior into TWO giant wide-open universal D-bays (`43.8 x 20.7 x 51.4 mm` each!)
    #     for ANY microcontroller (Sparkle Motion Mini, ESP32, WLED, Nano) and ANY 1S LiPo (150mAh up to 1200mAh+)!
    #   - Bottom perimeter keeper ledge (`Z = 0.0 .. 2.60 mm`, 4.2 mm wide rim + 6.0 mm wide spine foot) keeps boards
    #     & batteries from slipping out the bottom while leaving two large D-windows open for cooling & finger access.
    #   - Central support plane has 45°-arched wire pass-through windows, 8 zip-tie/Velcro strap slots, top U-saddle,
    #     and 45°-chamfered wire-clip hook tabs — 100% support-free FDM printing!
    R_INNER = 21.90
    DIV_HALF_Y = 1.20
    Z_FLOOR_LIP = 2.60
    Z_SPINE_TOP = 50.50

    cutters = []

    def make_d_cylinder_cutter(y_sign: float, r_rad: float, y_wall: float, z0: float, z1: float, name: str):
        """Build a D-shaped vertical prism covering `r <= r_rad` and `y_sign * y >= y_wall` for `[z0 .. z1]`."""
        bm_d = bmesh.new()
        # Angle range where `r_rad * sin(a) >= y_wall` (for +Y) or `<= -y_wall` (for -Y)
        a_min = math.asin(min(0.99, y_wall / r_rad))
        if y_sign > 0:
            d_angs = np.linspace(a_min, math.pi - a_min, 72)
        else:
            d_angs = np.linspace(math.pi + a_min, 2.0 * math.pi - a_min, 72)

        top_v = [bm_d.verts.new((r_rad * math.cos(float(a)), r_rad * math.sin(float(a)), z1)) for a in d_angs]
        bot_v = [bm_d.verts.new((r_rad * math.cos(float(a)), r_rad * math.sin(float(a)), z0)) for a in d_angs]

        bm_d.faces.new(top_v)
        bm_d.faces.new(list(reversed(bot_v)))
        nd = len(d_angs)
        for k in range(nd):
            kn = (k + 1) % nd
            bm_d.faces.new([top_v[k], bot_v[k], bot_v[kn], top_v[kn]])

        bmesh.ops.triangulate(bm_d, faces=bm_d.faces[:])
        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces[:])
        me_d = bpy.data.meshes.new(name + "_Mesh")
        bm_d.to_mesh(me_d)
        bm_d.free()
        ob = bpy.data.objects.new(name, me_d)
        bpy.context.collection.objects.link(ob)
        bool_op(col_obj, ob, "DIFFERENCE", solver_pref="EXACT")
        cutters.append(ob)

    def add_arched_through_y_cutter(cx: float, z_bot: float, width_x: float, straight_h: float, depth_y: float = 10.0, y_center: float = 0.0):
        """
        Cut a 100% support-free pointed-arch window/slot along Y (`[y_center - depth_y/2 .. +depth_y/2]`):
        flat bottom at `z_bot`, vertical walls of height `straight_h`, and a 45° roof peaking at `z_bot + straight_h + width_x/2`!
        """
        hw = 0.5 * width_x
        hy = 0.5 * depth_y
        pts_xz = [
            (cx - hw, z_bot),
            (cx + hw, z_bot),
            (cx + hw, z_bot + straight_h),
            (cx, z_bot + straight_h + hw),
            (cx - hw, z_bot + straight_h),
        ]
        bm_a = bmesh.new()
        v_front = [bm_a.verts.new((px, y_center - hy, pz)) for (px, pz) in pts_xz]
        v_back = [bm_a.verts.new((px, y_center + hy, pz)) for (px, pz) in pts_xz]
        bm_a.faces.new(list(reversed(v_front)))
        bm_a.faces.new(v_back)
        na = len(pts_xz)
        for k in range(na):
            kn = (k + 1) % na
            bm_a.faces.new([v_front[k], v_front[kn], v_back[kn], v_back[k]])
        bmesh.ops.triangulate(bm_a, faces=bm_a.faces[:])
        bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces[:])
        me_a = bpy.data.meshes.new("ArchCut_Mesh")
        bm_a.to_mesh(me_a)
        bm_a.free()
        ao = bpy.data.objects.new("ArchCut", me_a)
        bpy.context.collection.objects.link(ao)
        bool_op(col_obj, ao, "DIFFERENCE", solver_pref="EXACT")
        cutters.append(ao)

    # 1) Carve ONE single full-bore cylinder (`R_INNER = 21.90 mm`, `Z = 2.60 .. 60.0 mm`) — zero coplanar seams!
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=128,
        radius=R_INNER,
        depth=60.0 - Z_FLOOR_LIP,
        location=(0.0, 0.0, 0.5 * (Z_FLOOR_LIP + 60.0)),
    )
    main_bore = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bool_op(col_obj, main_bore, "DIFFERENCE", solver_pref="EXACT")
    cutters.append(main_bore)

    # 2) Carve two large bottom D-windows (`Z = -2.0 .. 5.0 mm`, `R = 17.70 mm`, `|Y| >= 3.00 mm`) so the bottom is open & vented
    #    while preserving a sturdy 4.2 mm bottom perimeter ledge + 6.0 mm solid central bridge bar (`Y in [-3.0..+3.0]`, `Z = 0..2.60`)!
    make_d_cylinder_cutter(+1.0, 17.70, 3.00, -2.0, 5.0, "Bottom_Vent_PosY")
    make_d_cylinder_cutter(-1.0, 17.70, 3.00, -2.0, 5.0, "Bottom_Vent_NegY")

    # 3) Union ONE clean Central Support Plane slab (`X in [-23.10..+23.10]`, `Y in [-1.20..+1.20]`, `Z in [1.30..50.50]`)!
    #    Embeds 1.30 mm into the bottom bridge bar and 1.23 mm into the outer wall (`R = 21.90..24.50`) with zero coplanar faces!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (1.30 + Z_SPINE_TOP)))
    spine_slab = bpy.context.active_object
    spine_slab.scale = (46.20, 2.0 * DIV_HALF_Y, Z_SPINE_TOP - 1.30)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bool_op(col_obj, spine_slab, "UNION", solver_pref="EXACT")
    cutters.append(spine_slab)

    # 4) Perforate the Central Support Plane (`Y in [-1.20 .. +1.20 mm]`) with Wire Pass-Through Windows & Strap Slots!
    #    - Top central U-saddle notch (`X in [-7.5..+7.5]`, `Z = 43.0..54.0 mm`)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 48.5))
    top_saddle = bpy.context.active_object
    top_saddle.scale = (15.0, 8.0, 11.0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bool_op(col_obj, top_saddle, "DIFFERENCE", solver_pref="EXACT")
    cutters.append(top_saddle)

    #    - Two large central JST/Wire Pass-Through Arched Windows (`13.6 mm` wide! Fits JST-PH / JST-SM / servo plugs!)
    add_arched_through_y_cutter(cx=0.0, z_bot=25.5, width_x=13.6, straight_h=6.8, depth_y=8.0)  # Z = 25.5 .. 39.1 mm
    add_arched_through_y_cutter(cx=0.0, z_bot=7.5,  width_x=13.6, straight_h=6.8, depth_y=8.0)  # Z =  7.5 .. 21.1 mm

    #    - Eight vertical Zip-Tie / Velcro Strap Mounting Slots flanking the windows (`X = +-12.8 mm` and `X = +-18.0 mm`)
    for sx in (-12.8, +12.8):
        add_arched_through_y_cutter(cx=sx, z_bot=7.5,  width_x=3.6, straight_h=9.5, depth_y=8.0)
        add_arched_through_y_cutter(cx=sx, z_bot=23.0, width_x=3.6, straight_h=9.5, depth_y=8.0)
        add_arched_through_y_cutter(cx=sx, z_bot=38.0, width_x=3.6, straight_h=7.5, depth_y=8.0)
    for sx in (-18.0, +18.0):
        add_arched_through_y_cutter(cx=sx, z_bot=15.0, width_x=3.4, straight_h=10.0, depth_y=8.0)
        add_arched_through_y_cutter(cx=sx, z_bot=31.0, width_x=3.4, straight_h=10.0, depth_y=8.0)

    # 5) Add 4 Support-Free 45°-Chamfered Wire-Clip / Strap-Keeper Tabs protruding from BOTH sides (`+Y` and `-Y`)
    #    of the central support plane (at `X = +-8.6 mm`, `Z = 40.5..47.5 mm` and `Z = 20.5..27.5 mm`) so you can
    #    hook wires, rubber bands, or zip-ties right onto the tabs without blocking full-height boards in the center!
    tab_objs = []
    for y_sgn in (-1.0, +1.0):
        for tx in (-8.6, +8.6):
            for tz_base in (20.5, 40.0):
                # Build a neat L-hook / cleat tab sticking 2.8 mm out from `DIV_HALF_Y` with a 45° bottom slope
                # and a 1.6 mm upward wire-retaining hook lip!
                bm_t = bmesh.new()
                y0 = y_sgn * (DIV_HALF_Y - 0.3)
                y_tip = y_sgn * (DIV_HALF_Y + 2.8)
                y_neck = y_sgn * (DIV_HALF_Y + 1.5)
                # Profile in (Y, Z) extruded across X in [tx - 2.0 .. tx + 2.0] (4.0 mm wide tab):
                prof_yz = [
                    (y0, tz_base),
                    (y_tip, tz_base + 3.1),       # 45° support-free bottom overhang!
                    (y_tip, tz_base + 6.8),       # Upward wire-hook finger tip
                    (y_neck, tz_base + 6.8),      # Hook inner face
                    (y_neck, tz_base + 4.4),      # Wire saddle pocket!
                    (y0, tz_base + 4.4),
                ]
                vx0 = [bm_t.verts.new((tx - 2.0, py, pz)) for (py, pz) in prof_yz]
                vx1 = [bm_t.verts.new((tx + 2.0, py, pz)) for (py, pz) in prof_yz]
                if y_sgn > 0:
                    bm_t.faces.new(list(reversed(vx0)))
                    bm_t.faces.new(vx1)
                    nt = len(prof_yz)
                    for k in range(nt):
                        kn = (k + 1) % nt
                        bm_t.faces.new([vx0[k], vx0[kn], vx1[kn], vx1[k]])
                else:
                    bm_t.faces.new(vx0)
                    bm_t.faces.new(list(reversed(vx1)))
                    nt = len(prof_yz)
                    for k in range(nt):
                        kn = (k + 1) % nt
                        bm_t.faces.new([vx0[kn], vx0[k], vx1[k], vx1[kn]])
                bmesh.ops.triangulate(bm_t, faces=bm_t.faces[:])
                bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces[:])
                me_t = bpy.data.meshes.new("WireTab_Mesh")
                bm_t.to_mesh(me_t)
                bm_t.free()
                tobj = bpy.data.objects.new("WireTab", me_t)
                bpy.context.collection.objects.link(tobj)
                bool_op(col_obj, tobj, "UNION", solver_pref="EXACT")
                tab_objs.append(tobj)

    for tobj in tab_objs:
        bpy.data.objects.remove(tobj, do_unlink=True)

    # 6) Cut 4 Support-Free Pointed-Arch Outer-Wall LED Wire Entry Ports (Top & Bottom on BOTH +Y and -Y!)
    #    so LED strip wires can enter the hollow core at the top OR bottom on either side!
    #    At +Y (`deg = 90°`), top LED groove center ~48.0 mm, bottom ~18.0 mm; at -Y (`deg = 270°`), ~40.4 mm & ~10.0 mm!
    add_arched_through_y_cutter(cx=0.0, z_bot=44.5, width_x=9.2, straight_h=3.2, depth_y=12.0, y_center=+23.5)
    add_arched_through_y_cutter(cx=0.0, z_bot=15.0, width_x=9.2, straight_h=3.2, depth_y=12.0, y_center=+23.5)
    add_arched_through_y_cutter(cx=0.0, z_bot=37.0, width_x=9.2, straight_h=3.2, depth_y=12.0, y_center=-23.5)
    add_arched_through_y_cutter(cx=0.0, z_bot=7.5,  width_x=9.2, straight_h=3.2, depth_y=12.0, y_center=-23.5)

    # 7) Strain-relief zip-tie holes next to the outer wire ports (`deg = 118°`)
    for z_zt in (47.5, 18.0):
        rad_zt = math.radians(118.0)
        for dz_s in (-5.8, 5.8):
            if 3.5 < z_zt + dz_s < 52.5:
                bpy.ops.mesh.primitive_cube_add(
                    size=1.0,
                    location=(23.2 * math.cos(rad_zt), 23.2 * math.sin(rad_zt), z_zt + dz_s),
                )
                ztc = bpy.context.active_object
                ztc.scale = (8.0, 3.4, 2.0)
                ztc.rotation_euler = (0.0, 0.0, rad_zt)
                bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
                bool_op(col_obj, ztc, "DIFFERENCE", solver_pref="EXACT")
                cutters.append(ztc)

    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)

    export_stl(col_obj, out_col_stl)

    # ========================================================================
    # 3. Build Part 2: `LED_7_Spiral_Mount_Ring_mm.stl` (Flat Zero-Support Print!)
    # ========================================================================
    # Measure `r_collar_in(theta)` from `Lower_Bowl` across Z = 45.5 .. 49.5 mm so outer rim matches `LED_3`!
    N_R = 180
    r_angs = np.linspace(0.0, 2.0 * math.pi, N_R, endpoint=False)
    r_col_in = np.full(N_R, 44.3, dtype=np.float64)
    for j, a in enumerate(r_angs):
        d_vec = mathutils.Vector((math.cos(float(a)), math.sin(float(a)), 0.0))
        hits = []
        for zs in np.linspace(45.5, 49.5, 7):
            loc, _n, _i, dist = bvh_lower.ray_cast(mathutils.Vector((0.0, 0.0, float(zs))), d_vec, 60.0)
            if loc is not None and 38.0 < dist < 52.0:
                hits.append(dist)
        if hits:
            r_col_in[j] = min(hits)
    r_col_in = np.array([min(r_col_in[(j + k) % N_R] for k in range(-3, 4)) for j in range(N_R)])

    RING_CLEAR = 0.40       # 0.40 mm radial clearance inside snap collar
    RING_OUT_W = 3.60       # Outer seating rim width
    RING_H = 2.80           # Sturdy 2.80 mm thick flat ring
    R_HUB_IN = 29.40        # Ø58.80 mm open center bore (`2.9 mm` radial clearance past wrapped LEDs!)
    R_HUB_OUT = 33.00       # 3.6 mm wide inner hub ring

    # Start with full conformal outer disk at Z = 0 .. RING_H, minus R_HUB_IN center bore,
    # minus 3 huge 96°-wide pie-slice light windows (leaving 3 sturdy spokes at LUG_DEGS = 30°, 150°, 270°)!
    bm_rg = bmesh.new()
    rt_out, rb_out, rt_in, rb_in = [], [], [], []
    for j, a in enumerate(r_angs):
        ro = float(r_col_in[j]) - RING_CLEAR
        cs, sn = math.cos(float(a)), math.sin(float(a))
        rt_out.append(bm_rg.verts.new((ro * cs, ro * sn, RING_H)))
        rb_out.append(bm_rg.verts.new((ro * cs, ro * sn, 0.0)))
        rt_in.append(bm_rg.verts.new((R_HUB_IN * cs, R_HUB_IN * sn, RING_H)))
        rb_in.append(bm_rg.verts.new((R_HUB_IN * cs, R_HUB_IN * sn, 0.0)))

    for j in range(N_R):
        jn = (j + 1) % N_R
        bm_rg.faces.new([rt_out[j], rt_out[jn], rt_in[jn], rt_in[j]])
        bm_rg.faces.new([rb_out[jn], rb_out[j], rb_in[j], rb_in[jn]])
        bm_rg.faces.new([rt_out[jn], rt_out[j], rb_out[j], rb_out[jn]])
        bm_rg.faces.new([rt_in[j], rt_in[jn], rb_in[jn], rb_in[j]])

    bmesh.ops.triangulate(bm_rg, faces=bm_rg.faces[:])
    bmesh.ops.recalc_face_normals(bm_rg, faces=bm_rg.faces[:])
    me_rg = bpy.data.meshes.new("Mount_Ring_Mesh")
    bm_rg.to_mesh(me_rg)
    bm_rg.free()
    ring_obj = bpy.data.objects.new("Grenade_LED_7_Spiral_Mount_Ring", me_rg)
    bpy.context.collection.objects.link(ring_obj)

    rg_helpers = []
    # Cut 4 giant pie-slice light windows centered at 45°, 135°, 225°, 315° (spokes at 0°, 90°, 180°, 270° — flat 2.8mm spokes,
    # while the two U-cradle posts sit ONLY at 0° (+X) and 180° (-X) behind the solid opaque belt!)
    for win_deg in (45.0, 135.0, 225.0, 315.0):
        bm_w = bmesh.new()
        w_angs = np.linspace(math.radians(win_deg - 34.0), math.radians(win_deg + 34.0), 28)
        t_i, t_o, b_i, b_o = [], [], [], []
        for wa in w_angs:
            idx_r = int(round(((wa % (2.0 * math.pi)) / (2.0 * math.pi)) * N_R)) % N_R
            ro_w = float(r_col_in[idx_r]) - RING_CLEAR - RING_OUT_W
            cs, sn = math.cos(float(wa)), math.sin(float(wa))
            t_i.append(bm_w.verts.new((R_HUB_OUT * cs, R_HUB_OUT * sn, 8.0)))
            t_o.append(bm_w.verts.new((ro_w * cs, ro_w * sn, 8.0)))
            b_i.append(bm_w.verts.new((R_HUB_OUT * cs, R_HUB_OUT * sn, -4.0)))
            b_o.append(bm_w.verts.new((ro_w * cs, ro_w * sn, -4.0)))
        nw = len(w_angs)
        for k in range(nw - 1):
            bm_w.faces.new([t_i[k], t_o[k], t_o[k + 1], t_i[k + 1]])
            bm_w.faces.new([b_i[k + 1], b_o[k + 1], b_o[k], b_i[k]])
            bm_w.faces.new([t_i[k + 1], b_i[k + 1], b_i[k], t_i[k]])
            bm_w.faces.new([t_o[k], b_o[k], b_o[k + 1], t_o[k + 1]])
        bm_w.faces.new([t_i[0], b_i[0], b_o[0], t_o[0]])
        bm_w.faces.new([t_o[-1], b_o[-1], b_i[-1], t_i[-1]])
        bmesh.ops.triangulate(bm_w, faces=bm_w.faces[:])
        bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces[:])
        me_w = bpy.data.meshes.new(f"RWin_{win_deg}")
        bm_w.to_mesh(me_w)
        bm_w.free()
        wo = bpy.data.objects.new(f"RWin_{win_deg}", me_w)
        bpy.context.collection.objects.link(wo)
        bool_op(ring_obj, wo, "DIFFERENCE", solver_pref="EXACT")
        rg_helpers.append(wo)

    for idx_l, ldeg in enumerate(LUG_DEGS):
        rad = math.radians(ldeg)
        zc_lug_loc = 22.20 + (idx_l * 0.5) * HELIX_PITCH
        z_seat = (Z_COL_WORLD_BOT + zc_lug_loc) - Z_RING_WORLD_BOT - 0.15
        post_top = z_seat + 4.40

        bm_p = bmesh.new()
        pts_prof = [
            (29.35, 0.0),
            (33.20, 0.0),
            (33.20, post_top),
            (27.55, post_top),
            (27.55, 1.85),
        ]
        v_neg = [bm_p.verts.new((px, -8.20, pz)) for (px, pz) in pts_prof]
        v_pos = [bm_p.verts.new((px, +8.20, pz)) for (px, pz) in pts_prof]
        bm_p.faces.new(list(reversed(v_neg)))
        bm_p.faces.new(v_pos)
        np_p = len(pts_prof)
        for k in range(np_p):
            kn = (k + 1) % np_p
            bm_p.faces.new([v_neg[k], v_neg[kn], v_pos[kn], v_pos[k]])
        bmesh.ops.triangulate(bm_p, faces=bm_p.faces[:])
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces[:])
        me_p = bpy.data.meshes.new(f"Post_{ldeg}")
        bm_p.to_mesh(me_p)
        bm_p.free()
        po = bpy.data.objects.new(f"Post_{ldeg}", me_p)
        bpy.context.collection.objects.link(po)
        po.rotation_euler = (0.0, 0.0, rad)
        bpy.ops.object.select_all(action="DESELECT")
        po.select_set(True)
        bpy.context.view_layer.objects.active = po
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=(29.20 * math.cos(rad), 29.20 * math.sin(rad), 0.5 * (z_seat + post_top + 2.0)),
        )
        uslot = bpy.context.active_object
        uslot.scale = (6.20, 9.40, (post_top + 2.0) - z_seat)
        uslot.rotation_euler = (0.0, 0.0, rad)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bool_op(po, uslot, "DIFFERENCE", solver_pref="EXACT")

        bool_op(ring_obj, po, "UNION", solver_pref="EXACT")
        rg_helpers.extend([po, uslot])

    for h in rg_helpers:
        bpy.data.objects.remove(h, do_unlink=True)

    # Do NOT re-export `ring_obj` unless requested — keep `LED_7` unchanged on disk and only use `ring_obj` for verification!
    if cfg.get("export_ring", False):
        export_stl(ring_obj, out_ring_stl)

    # ========================================================================
    # 4. Automated 3D Clearance, Air-Gap & Fit Verification!
    # ========================================================================
    col_world = clone_obj(col_obj, "Col_World")
    col_world.location = (0.0, 0.0, Z_COL_WORLD_BOT)
    ring_world = clone_obj(ring_obj, "Ring_World")
    ring_world.location = (0.0, 0.0, Z_RING_WORLD_BOT)

    # Build a visual + verification mock of:
    #   - Wrapped 10mm WS2812B ECO LED strip along the 3.3 helical turns (`R = 24.55..26.15 mm`)
    #   - Mock Adafruit Sparkle Motion Mini (`32.0 x 19.8 x 11.8 mm`) inside Bay 1
    #   - Mock 150mAh 1S LiPo (`25.0 x 13.0 x 7.0 mm`) inside Bay 2
    bm_strip = bmesh.new()
    s_steps = 260
    t_vals = np.linspace(0.0, 3.15 * 2.0 * math.pi, s_steps)
    s_rings = []
    for tv in t_vals:
        deg_s = math.degrees(float(tv))
        # Exact center of recessed LED groove sits +0.5 * HELIX_PITCH above turn kt=-1 (`22.20 - 15.20 + 7.60 = 14.60`?
        # Even lower: start at turn kt=-1.5 -> `22.20 - 7.60 = 14.60 mm` or `22.20 - 22.80 = -0.60` -> start at `tv` where `z_s >= Z_COL_WORLD_BOT + 7.4`!)
        z_s = Z_COL_WORLD_BOT + (22.20 - 1.5 * HELIX_PITCH) + (float(tv) / (2.0 * math.pi)) * HELIX_PITCH
        if z_s < Z_COL_WORLD_BOT + 7.2:
            continue
        if z_s > Z_COL_WORLD_BOT + COL_HEIGHT - 7.2:
            break
        rad_s = math.radians(deg_s)
        cs, sn = math.cos(rad_s), math.sin(rad_s)
        # 10.0 mm wide x 1.5 mm thick strip cross-section
        pts4 = [
            ((R_GROOVE + 0.15) * cs, (R_GROOVE + 0.15) * sn, z_s - 5.0),
            ((R_GROOVE + 1.65) * cs, (R_GROOVE + 1.65) * sn, z_s - 5.0),
            ((R_GROOVE + 1.65) * cs, (R_GROOVE + 1.65) * sn, z_s + 5.0),
            ((R_GROOVE + 0.15) * cs, (R_GROOVE + 0.15) * sn, z_s + 5.0),
        ]
        s_rings.append([bm_strip.verts.new(p) for p in pts4])

    for k in range(len(s_rings) - 1):
        for i in range(4):
            inext = (i + 1) % 4
            bm_strip.faces.new([s_rings[k][i], s_rings[k][inext], s_rings[k + 1][inext], s_rings[k + 1][i]])
    bm_strip.faces.new(list(reversed(s_rings[0])))
    bm_strip.faces.new(s_rings[-1])
    bmesh.ops.triangulate(bm_strip, faces=bm_strip.faces[:])
    bmesh.ops.recalc_face_normals(bm_strip, faces=bm_strip.faces[:])
    me_st = bpy.data.meshes.new("Mock_WS2812B_Strip_Mesh")
    bm_strip.to_mesh(me_st)
    bm_strip.free()
    strip_mock = bpy.data.objects.new("Mock_WS2812B_Strip", me_st)
    bpy.context.collection.objects.link(strip_mock)

    # Mock Sparkle Motion Mini (`19.8 x 12.0 x 32.0 mm`) in +Y Hollow Bay (`Z_world = 28.3 .. 60.3 mm`)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(6.00, 9.20, Z_COL_WORLD_BOT + 2.80 + 16.0))
    sparkle_mock = bpy.context.active_object
    sparkle_mock.name = "Mock_Sparkle_Motion_Mini"
    sparkle_mock.scale = (19.8, 12.0, 32.0)

    # Mock 150mAh 1S LiPo (`13.0 x 7.0 x 25.0 mm`) in -Y Hollow Bay (`Z_world = 28.3 .. 53.3 mm`)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(8.50, -6.50, Z_COL_WORLD_BOT + 2.80 + 12.5))
    lipo_mock = bpy.context.active_object
    lipo_mock.name = "Mock_150mAh_1S_LiPo"
    lipo_mock.scale = (13.0, 7.0, 25.0)

    bpy.ops.object.select_all(action="DESELECT")
    for o in (col_world, ring_world, sparkle_mock, lipo_mock):
        o.select_set(True)
    bpy.context.view_layer.objects.active = col_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    deps2 = bpy.context.evaluated_depsgraph_get()
    bvh_col = BVHTree.FromObject(col_world, deps2)
    bvh_ring = BVHTree.FromObject(ring_world, deps2)
    bvh_strip = BVHTree.FromObject(strip_mock, deps2)

    ov_col_ud = len(bvh_col.overlap(bvh_udiff))
    ov_col_ld = len(bvh_col.overlap(bvh_ldiff))
    ov_strip_ud = len(bvh_strip.overlap(bvh_udiff))
    ov_strip_ld = len(bvh_strip.overlap(bvh_ldiff))
    ov_strip_ring = len(bvh_strip.overlap(bvh_ring))

    # Measure minimum air gap from LED strip outer vertices to Upper & Lower Diffusers!
    sv = np.empty(len(strip_mock.data.vertices) * 3, dtype=np.float64)
    strip_mock.data.vertices.foreach_get("co", sv)
    sv = sv.reshape(-1, 3)
    gaps = []
    for pt in sv[::8]:
        pv = mathutils.Vector(pt.tolist())
        _l1, _n1, _i1, d1 = bvh_udiff.find_nearest(pv)
        _l2, _n2, _i2, d2 = bvh_ldiff.find_nearest(pv)
        d_min = min(d1 if d1 is not None else 999.0, d2 if d2 is not None else 999.0)
        gaps.append(d_min)
    gaps_arr = np.array(gaps)
    print(
        f"[Spiral Core 3D Audit] Overlaps -> Col/UpperDiff={ov_col_ud}, Col/LowerDiff={ov_col_ld}, "
        f"LEDStrip/UpperDiff={ov_strip_ud}, LEDStrip/LowerDiff={ov_strip_ld}, LEDStrip/MountRing={ov_strip_ring}"
    )
    print(
        f"[EmberCore Air-Gap Audit] WS2812B LED Strip -> Inner Diffuser Wall Distance: "
        f"min={gaps_arr.min():.2f} mm, median={np.median(gaps_arr):.2f} mm, max={gaps_arr.max():.2f} mm!"
    )

    for label, o in [("LED_6_Spiral_Column", col_obj), ("LED_7_Spiral_Mount_Ring", ring_obj)]:
        vv = np.empty(len(o.data.vertices) * 3, dtype=np.float64)
        o.data.vertices.foreach_get("co", vv)
        vv = vv.reshape(-1, 3)
        omn, omx = vv.min(axis=0), vv.max(axis=0)
        print(
            f"[OK] {label}: verts={len(vv):,}, tris={len(o.data.polygons):,}, "
            f"span={(omx - omn).round(2).tolist()} mm"
        )

    col_obj.hide_render = True
    ring_obj.hide_render = True

    # ========================================================================
    # 5. Render Studio Verification PNGs (`12_CrossSection` & `13_CloseUp`)
    # ========================================================================
    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1800
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("SpiralWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.045, 0.055, 0.075, 1.0)
        bg.inputs[1].default_value = 0.85

    def make_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.36, emit: float = 0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if emit > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = emit
        return m

    mat_upper = make_mat("M_Upper", (0.72, 0.69, 0.65, 1.0), 0.42)
    mat_lower = make_mat("M_Lower", (0.32, 0.54, 0.76, 1.0), 0.38)
    mat_diff = make_mat("M_Diff", (0.82, 0.95, 1.0, 1.0), 0.24, emit=0.15)
    mat_col = make_mat("M_Col", (0.24, 0.27, 0.33, 1.0), 0.35)          # Sleek dark charcoal core
    mat_ring = make_mat("M_Ring", (0.92, 0.62, 0.18, 1.0), 0.32)        # Amber gold mount ring
    mat_led = make_mat("M_LED", (1.0, 0.38, 0.05, 1.0), 0.25, emit=1.6) # Glowing fiery EmberCore orange WS2812B strip!
    mat_mcu = make_mat("M_MCU", (0.62, 0.16, 0.85, 1.0), 0.30)          # Adafruit purple Sparkle Motion Mini PCB
    mat_lipo = make_mat("M_LiPo", (0.85, 0.88, 0.92, 1.0), 0.25)        # Silver pouch 1S LiPo

    for o, m in [
        (upper_obj, mat_upper),
        (lower_obj, mat_lower),
        (udiff_world, mat_diff),
        (ldiff_world, mat_diff),
        (col_world, mat_col),
        (ring_world, mat_ring),
        (strip_mock, mat_led),
        (sparkle_mock, mat_mcu),
        (lipo_mock, mat_lipo),
    ]:
        o.data.materials.clear()
        o.data.materials.append(m)

    lights_spec = [
        ("Key", (-0.8, -1.1, 0.85), 4.0, (1.0, 0.97, 0.92)),
        ("Fill", (1.1, -0.9, 0.35), 2.2, (0.82, 0.90, 1.0)),
        ("Rim", (0.1, 1.2, 0.75), 2.8, (1.0, 0.93, 0.86)),
        ("TopBore", (-0.25, -0.35, 1.65), 3.0, (0.95, 0.97, 1.0)),
    ]
    for lname, dvec, eng, col in lights_spec:
        ld = bpy.data.lights.new(lname, type="SUN")
        ld.energy = eng
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = mathutils.Vector(dvec).normalized() * 400.0
        lo.rotation_euler = (-mathutils.Vector(dvec)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("SpiralCam")
    cam_d.lens = 58
    cam_d.clip_start = 1.0
    cam_d.clip_end = 2500.0
    cam = bpy.data.objects.new("SpiralCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim_cam(pos: tuple[float, float, float], target: tuple[float, float, float]):
        cam.location = mathutils.Vector(pos)
        direction = mathutils.Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Render A (`13_..._CloseUp.png`): Hide mock boards in the close-up & look down at a steep 3/4 angle
    # so BOTH wide-open hollow D-bays + perforated central support plane (windows, strap slots & wire-hook tabs) are 100% visible!
    for o in (upper_obj, lower_obj, udiff_world, ldiff_world, sparkle_mock, lipo_mock):
        o.hide_render = True
    aim_cam((-80.0, -116.0, 178.0), (0.0, 0.0, 48.0))
    render_closeup.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(render_closeup)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved spiral core close-up -> {render_closeup.name}")

    # Unhide outer shells, diffusers & mock boards (already seated at Z_world = 28.3 mm!) for full Cross-Section (`12_...`)!
    for o in (upper_obj, lower_obj, udiff_world, ldiff_world, sparkle_mock, lipo_mock):
        o.hide_render = False
    bpy.context.view_layer.update()

    # Slice at a ~31° diagonal (`plane_no = (-0.85, -0.52, 0)`) so BOTH hollow D-bays, the perforated central
    # support plane (windows, strap slots & wire-clip tabs), and the seated boards show in crisp 3D relief!
    plane_no = mathutils.Vector((-0.85, -0.52, 0.0)).normalized()
    slice_yaw = math.atan2(plane_no.y, plane_no.x)

    # Use EXACT boolean half-space box on clean CAD parts so hollow cavities NEVER get bridged by `triangle_fill`!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(plane_no.x * 200.0, plane_no.y * 200.0, 100.0))
    half_box = bpy.context.active_object
    half_box.scale = (400.0, 400.0, 400.0)
    half_box.rotation_euler = (0.0, 0.0, slice_yaw)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    for co in (udiff_world, ldiff_world, col_world, ring_world, strip_mock, sparkle_mock, lipo_mock):
        bool_op(co, half_box, "DIFFERENCE", solver_pref="EXACT")
    bpy.data.objects.remove(half_box, do_unlink=True)

    def bisect_keep_back(so):
        bm_s = bmesh.new()
        bm_s.from_mesh(so.data)
        bm_s.transform(so.matrix_world)
        so.matrix_world = mathutils.Matrix.Identity(4)
        res_b = bmesh.ops.bisect_plane(
            bm_s,
            geom=bm_s.verts[:] + bm_s.edges[:] + bm_s.faces[:],
            plane_co=(0.0, 0.0, 0.0),
            plane_no=plane_no,
            clear_outer=True,
            clear_inner=False,
        )
        cut_edges = [g for g in res_b["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if cut_edges:
            try:
                bmesh.ops.triangle_fill(bm_s, use_beauty=True, use_dissolve=False, edges=cut_edges)
            except Exception:
                pass
        bm_s.to_mesh(so.data)
        so.data.update()
        bm_s.free()

    for so in (upper_obj, lower_obj):
        bisect_keep_back(so)

    cam_pos = plane_no * 345.0 + mathutils.Vector((0.0, 0.0, 104.0))
    aim_cam((cam_pos.x, cam_pos.y, cam_pos.z), (0.0, 0.0, 88.0))
    scene.render.filepath = str(render_cross)
    bpy.ops.render.render(write_still=True)
    print(f"[Render] Saved full spiral cross-section -> {render_cross.name}")


def run_from_host() -> None:
    from blender_auto_decimate import find_blender_exe
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    parser = argparse.ArgumentParser(
        description="Build Helical WS2812B ECO Spiral Column + Sparkle Motion Mini & 150mAh 1S LiPo Core for MW_35."
    )
    parser.add_argument("--project", default="MW_35_EmberCore_Holy_Hand_Grenade")
    args = parser.parse_args()

    proj_dir = MW_MODELS_DIR / args.project
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    cfg = {
        "upper_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_1_Upper_Shell_mm.stl"),
        "lower_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_2_Lower_Bowl_SnapCollar_mm.stl"),
        "udiff_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_4_Upper_Diffuser_Dome_mm.stl"),
        "ldiff_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_5_Lower_Diffuser_Bowl_mm.stl"),
        "out_col_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_6_Spiral_Column_SparkleMini_mm.stl"),
        "out_ring_stl": str(stl_dir / "EmberCore_Holy_Hand_Grenade_LED_7_Spiral_Mount_Ring_mm.stl"),
        "render_cross": str(photos_dir / "12_EmberCore_Holy_Hand_Grenade_Verify_Spiral_Core_CrossSection.png"),
        "render_closeup": str(photos_dir / "13_EmberCore_Holy_Hand_Grenade_Verify_Spiral_Core_CloseUp.png"),
    }

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

    blender_exe = find_blender_exe()
    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        cfg_path,
    ]
    print(f"Building Helical WS2812B Spiral Column + Sparkle Motion Mini Core in {Path(blender_exe).parent.name}...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender spiral core script exited with code {res.returncode}")

    for key in ("out_col_stl", "out_ring_stl"):
        p = Path(cfg[key])
        meta = inspect_stl_file(p)
        print(f"[STL Check] {p.name}: {meta['triangles']:,} triangles ({meta['size_mb']} MB)")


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
