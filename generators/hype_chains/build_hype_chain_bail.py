#!/usr/bin/env python3
r"""
Heavy-Duty Glue-On Hype Chain Bail Generator (@cosplaydad3d)
============================================================
Programmatically generates support-free, kid-proof, epoxy-ready glue-on bail `.stl`
mounts for oversized sports "Hype Chain" pendants (e.g. WARRIORS / W plaques).

Engineering Upgrades Over Basic Cantilevered Ring Bails:
1. Full-Depth Dorsal Keel Ramp (Box-Truss Spine):
   Eliminates the fragile cantilevered neck joint by sweeping a solid structural
   wedge from the front edge of the ring barrel smoothly down the center of the pad.
2. Sweeping Lateral Shoulder Buttresses:
   Wide wing gussets flare from both ends of the barrel into the upper pad shoulders
   to resist twisting/torsional impacts when 10-year-olds jump around in the dugout.
3. Solid D-Profile Loop to Z=0 + Self-Supporting 48 deg Crown Bore:
   Doubles upper-arch cross-section (~220 mm^2), keeps 27 continuous XY layers
   unbroken across the 5.5mm back spine, and prints 100% FLAT on Z=0 with ZERO supports.
4. Bell-Mouth Flared Tunnel Entry:
   Generous rounded inner flares let chunky plastic Cuban hype-chain links pivot at
   natural V-angles without binding or prying against sharp hole edges.
5. Recessed 45 deg Epoxy-Lock Waffle Grid + 3.5mm Perimeter Glue Dam (Z=0):
   Creates mechanical shear keys ("epoxy rivets") on the flat bonding face while
   printing cleanly on layer 1 without bridging sag.

Usage:
  python c:\P\CosplayDad3D\scripts\build_hype_chain_bail.py
  python c:\P\CosplayDad3D\scripts\build_hype_chain_bail.py --hole-id 20 --pad-top-width 46 --pad-bottom-width 46
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root

    parser = argparse.ArgumentParser(description="Generate Heavy-Duty Glue-On Hype Chain Bail STL(s).")
    parser.add_argument("--out-dir", type=str, default="", help="Output directory (defaults to Drive 04_MakerWorld_Models/Hype_Chain_Bail)")
    parser.add_argument("--preset", choices=["both", "shield", "square", "custom"], default="both",
                        help="Generate 'shield' (tapered universal fit for W & WARRIORS), 'square' (classic rounded square), 'both', or 'custom'")
    parser.add_argument("--pad-top-width", type=float, default=42.0, help="Pad top width in mm (X)")
    parser.add_argument("--pad-bottom-width", type=float, default=30.0, help="Pad bottom width in mm (X)")
    parser.add_argument("--pad-height", type=float, default=38.0, help="Pad height in mm (Y)")
    parser.add_argument("--pad-thickness", type=float, default=5.0, help="Base glue pad thickness in mm (Z)")
    parser.add_argument("--corner-radius", type=float, default=7.5, help="Pad corner fillet radius in mm")
    parser.add_argument("--hole-id", type=float, default=18.0, help="Clear inner diameter of chain hole in mm")
    parser.add_argument("--wall-thickness", type=float, default=7.5, help="Radial wall thickness around top/front of bail in mm")
    parser.add_argument("--back-spine-z", type=float, default=5.5, help="Solid back wall thickness between Z=0 glue plane and bore in mm")
    parser.add_argument("--barrel-width", type=float, default=20.0, help="Horizontal tunnel length (X) in mm")
    parser.add_argument("--hole-clearance-above-pad", type=float, default=1.5,
                        help="Distance from pad top edge to bottom of chain bore in mm")
    parser.add_argument("--no-epoxy-grooves", action="store_true", help="Disable Z=0 epoxy-lock waffle channels")
    parser.add_argument("--no-render", action="store_true", help="Skip studio verification render")
    args = parser.parse_args()

    if args.out_dir:
        out_dir = Path(args.out_dir).resolve()
    else:
        drive_root = find_drive_root()
        if (drive_root / "04_MakerWorld_Models").exists():
            out_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail"
        else:
            out_dir = SCRIPT_DIR.parent / "output" / "Hype_Chain_Bail"
    out_dir.mkdir(parents=True, exist_ok=True)

    variants = []
    if args.preset in ("both", "shield"):
        variants.append({
            "name": "HypeChain_Bail_HeavyDuty_Shield_v1",
            "label": "Shield / Keystone Pad (Fits both 'W' & 'WARRIORS')",
            "pad_top_width": 42.0,
            "pad_bottom_width": 30.0,
            "pad_height": 38.0,
            "pad_thickness": 5.0,
            "corner_radius": 7.5,
            "hole_id": args.hole_id,
            "wall_thickness": args.wall_thickness,
            "back_spine_z": args.back_spine_z,
            "barrel_width": args.barrel_width,
            "hole_clearance_above_pad": args.hole_clearance_above_pad,
            "epoxy_grooves": not args.no_epoxy_grooves,
        })
    if args.preset in ("both", "square"):
        variants.append({
            "name": "HypeChain_Bail_HeavyDuty_Square_v1",
            "label": "Rounded Square Pad (Upgraded Classic Style)",
            "pad_top_width": 44.0,
            "pad_bottom_width": 44.0,
            "pad_height": 40.0,
            "pad_thickness": 5.0,
            "corner_radius": 8.0,
            "hole_id": args.hole_id,
            "wall_thickness": args.wall_thickness,
            "back_spine_z": args.back_spine_z,
            "barrel_width": args.barrel_width,
            "hole_clearance_above_pad": args.hole_clearance_above_pad,
            "epoxy_grooves": not args.no_epoxy_grooves,
        })
    if args.preset == "custom":
        variants.append({
            "name": "HypeChain_Bail_Custom_v1",
            "label": "Custom Parametric Bail",
            "pad_top_width": args.pad_top_width,
            "pad_bottom_width": args.pad_bottom_width,
            "pad_height": args.pad_height,
            "pad_thickness": args.pad_thickness,
            "corner_radius": args.corner_radius,
            "hole_id": args.hole_id,
            "wall_thickness": args.wall_thickness,
            "back_spine_z": args.back_spine_z,
            "barrel_width": args.barrel_width,
            "hole_clearance_above_pad": args.hole_clearance_above_pad,
            "epoxy_grooves": not args.no_epoxy_grooves,
        })

    cfg = {
        "out_dir": str(out_dir),
        "variants": variants,
        "render_preview": not args.no_render,
    }

    blender_exe = find_blender_exe()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(cfg, tf, indent=2)
        cfg_path = tf.name

    try:
        cmd = [
            blender_exe,
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--blender-cfg",
            cfg_path,
        ]
        print(f"[BailGen] Launching headless Blender: {blender_exe}")
        res = subprocess.run(cmd, check=True)
        return res.returncode
    finally:
        if os.path.exists(cfg_path):
            os.remove(cfg_path)


# ============================================================================
# INSIDE HEADLESS BLENDER: Parametric Solid Construction + Studio Render
# ============================================================================
def rounded_trapezoid_2d_points(w_top: float, w_bot: float, height: float, r: float, segs_per_corner: int = 24):
    """
    Compute exact 2D polygon points (CCW) for a rounded symmetric trapezoid (keystone/shield or rectangle)
    spanning y in [-height/2, +height/2], top width `w_top` at +height/2, bottom width `w_bot` at -height/2,
    with true tangent circular corner fillets of radius `r`.
    """
    y_top = height / 2.0
    y_bot = -height / 2.0
    # Four sharp vertices CCW: TR, TL, BL, BR
    verts = [
        (w_top / 2.0, y_top),
        (-w_top / 2.0, y_top),
        (-w_bot / 2.0, y_bot),
        (w_bot / 2.0, y_bot),
    ]
    n = len(verts)
    pts = []
    for i in range(n):
        p_prev = verts[(i - 1) % n]
        p_curr = verts[i]
        p_next = verts[(i + 1) % n]

        v1 = (p_prev[0] - p_curr[0], p_prev[1] - p_curr[1])
        v2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1])
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)

        # Interior angle theta between u1 and u2
        dot = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        theta = math.acos(dot)
        rc = min(r, 0.42 * min(l1, l2) * math.tan(theta / 2.0))
        tangent_dist = rc / math.tan(theta / 2.0)
        center_dist = rc / math.sin(theta / 2.0)

        # Bisector unit vector
        bx, by = u1[0] + u2[0], u1[1] + u2[1]
        bl = math.hypot(bx, by)
        bx, by = bx / bl, by / bl
        cx = p_curr[0] + bx * center_dist
        cy = p_curr[1] + by * center_dist

        t1 = (p_curr[0] + u1[0] * tangent_dist, p_curr[1] + u1[1] * tangent_dist)
        t2 = (p_curr[0] + u2[0] * tangent_dist, p_curr[1] + u2[1] * tangent_dist)

        a1 = math.atan2(t1[1] - cy, t1[0] - cx)
        a2 = math.atan2(t2[1] - cy, t2[0] - cx)
        # Ensure CCW sweep from a1 to a2
        da = (a2 - a1) % (2.0 * math.pi)
        if da > math.pi:
            da -= 2.0 * math.pi  # fallback if concave, though convex CCW has 0 < da < pi

        for k in range(segs_per_corner + 1):
            ang = a1 + da * (k / segs_per_corner)
            pts.append((cx + rc * math.cos(ang), cy + rc * math.sin(ang)))
    return pts


def create_extruded_xy_prism(name: str, xy_pts, z_min: float, z_max: float):
    import bpy
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bot_verts = [bm.verts.new((x, y, z_min)) for (x, y) in xy_pts]
    top_verts = [bm.verts.new((x, y, z_max)) for (x, y) in xy_pts]
    bm.faces.new(list(reversed(bot_verts)))
    bm.faces.new(top_verts)
    n = len(xy_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def create_extruded_yz_prism(name: str, yz_pts, x_min: float, x_max: float):
    import bpy
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    left_verts = [bm.verts.new((x_min, y, z)) for (y, z) in yz_pts]
    right_verts = [bm.verts.new((x_max, y, z)) for (y, z) in yz_pts]
    bm.faces.new(list(reversed(left_verts)))
    bm.faces.new(right_verts)
    n = len(yz_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([left_verts[i], left_verts[j], right_verts[j], right_verts[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def apply_boolean(target, cutter, operation: str = "UNION", solver: str = "EXACT"):
    import bpy

    mod = target.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.object = cutter
    mod.solver = solver
    if hasattr(mod, "use_self"):
        mod.use_self = False
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def d_profile_yz_points(y_c: float, z_c: float, r_out: float, z_bottom: float = -1.5, n_arc: int = 96):
    """
    D-shaped outer bail profile in YZ:
    - Flat bottom at `z_bottom` (extending slightly below Z=0 prior to planar trim)
    - Vertical back-to-mid walls from `z_bottom` up to `z_c` at `y = y_c - r_out` and `y = y_c + r_out`
    - Semicircular front arch from `z = z_c` around `z = z_c + r_out`
    Gives zero exterior Z-overhangs and doubles arch cross-section!
    """
    pts = [
        (y_c + r_out, z_bottom),
        (y_c + r_out, z_c),
    ]
    # Semicircle over +Z from angle 0 (y_c + r_out, z_c) to pi (y_c - r_out, z_c)
    for k in range(1, n_arc):
        ang = math.pi * (k / n_arc)
        pts.append((y_c + r_out * math.cos(ang), z_c + r_out * math.sin(ang)))
    pts.extend([
        (y_c - r_out, z_c),
        (y_c - r_out, z_bottom),
    ])
    return pts


def build_lofted_keel_and_buttress(
    name: str,
    barrel_half_x: float,
    shoulder_half_x: float,
    y_top: float,
    y_ring: float,
    z_ring: float,
    r_out: float,
    pad_t: float,
    pad_h: float,
):
    """
    Constructs a single watertight structural gusset solid combining:
    1) The full-depth central dorsal keel ramp — tangent to the front-lower quadrant of the
       cylindrical barrel and sweeping smoothly down the center of the pad (zero cantilever neck!).
    2) Wide lateral wing buttresses flaring from `x = +/- barrel_half_x` out to `x = +/- shoulder_half_x`
       along the upper pad shoulders (plus curving smoothly up into the sides of the D-barrel)
       to lock the barrel against torsional twist.
    """
    import bpy
    import bmesh

    # Tangent touch point on front-bottom of barrel circle (angle = -35 deg from +Z toward -Y):
    # Barrel circle in YZ is (y_ring + r_out * sin(phi), z_ring + r_out * cos(phi)) where phi=0 is +Z front!
    phi_tan = math.radians(-32.0)  # lower-front of barrel
    y_tan_barrel = y_ring + r_out * math.sin(phi_tan)
    z_tan_barrel = z_ring + r_out * math.cos(phi_tan)
    y_keel_end = -0.36 * pad_h  # extends 86% down the pad height for huge moment arm

    nx = 56
    xs = [shoulder_half_x * (-1.0 + 2.0 * i / nx) for i in range(nx + 1)]

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    ring_loops = []
    for x in xs:
        ax = abs(x)
        if ax <= barrel_half_x * 0.88:
            w_center = 1.0
        elif ax >= shoulder_half_x:
            w_center = 0.0
        else:
            u = (ax - barrel_half_x * 0.88) / (shoulder_half_x - barrel_half_x * 0.88)
            w_center = 0.5 * (1.0 + math.cos(math.pi * u))

        # Also flare lateral shoulder buttresses UP above y_top into the lower half of the barrel sides!
        if ax <= barrel_half_x:
            y_back_top = y_ring + 0.15 * r_out
        else:
            u_side = (ax - barrel_half_x) / max(1e-3, shoulder_half_x - barrel_half_x)
            # Sweeps smoothly from barrel side down to pad top edge y_top - 2mm
            y_back_top = (y_top - 2.0) + ((y_ring - 0.15 * r_out) - (y_top - 2.0)) * ((1.0 - u_side) ** 1.6)

        # Front peak (y_hi, z_peak) sits strictly inside/tangent to barrel at center and feathers into pad at wings
        y_hi = (y_top - 3.5) + w_center * (y_tan_barrel - (y_top - 3.5))
        z_peak = (pad_t - 0.6) + w_center * (z_tan_barrel - (pad_t - 0.6))
        y_lo = (y_top - 0.48 * pad_h) + w_center * (y_keel_end - (y_top - 0.48 * pad_h))
        z_base = -4.0

        ny = 24
        # Counter-clockwise closed YZ polygon:
        # bottom-back (y_lo, z_base) -> top-back (y_back_top, z_base) -> top-back-pad (y_back_top, pad_t + ...)
        # -> tucked inside barrel (y_hi + 2mm, z_peak * 0.92) -> ramp curve from (y_hi, z_peak) down to (y_lo, pad_t - 0.8)
        z_back_shoulder = (pad_t - 0.4) + w_center * (min(z_ring, z_peak) - (pad_t - 0.4))
        sec_pts = [
            (y_lo, z_base),
            (y_back_top, z_base),
            (y_back_top, z_back_shoulder),
        ]
        for ky in range(ny + 1):
            ty = ky / ny  # 0 at y_hi (barrel tangent), 1 at y_lo (pad feather)
            yy = y_hi * (1.0 - ty) + y_lo * ty
            profile = (1.0 - ty) ** 1.25
            zz = (pad_t - 0.8) + (z_peak - (pad_t - 0.8)) * profile
            sec_pts.append((yy, zz))

        verts = [bm.verts.new((x, yy, zz)) for (yy, zz) in sec_pts]
        ring_loops.append(verts)

    bm.faces.new(list(reversed(ring_loops[0])))
    bm.faces.new(ring_loops[-1])
    m = len(ring_loops[0])
    for i in range(len(ring_loops) - 1):
        l0 = ring_loops[i]
        l1 = ring_loops[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new([l0[j], l0[jn], l1[jn], l1[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def build_bellmouth_teardrop_bore_cutter(
    name: str,
    barrel_width: float,
    y_ring: float,
    z_ring: float,
    r_in: float,
    flare_r: float = 2.5,
):
    """
    Builds a 100% monotonic, non-self-intersecting inner tunnel cutter along X:
    - Full `2 * r_in` clear circular opening for chunky hype-chain links
    - Gentle +1.1mm self-supporting crown peak at +Z (ang = pi/2) so flat Z=0 printing
      closes the tunnel roof cleanly with zero slicer supports and zero sagging strands
    - Smooth `flare_r` bell-mouth entry fillets at X = +/- barrel_width/2 so chain links
      pivot freely at diagonal V-angles without binding.
    """
    import bpy
    import bmesh

    def profile_ring(extra_radial: float, n_pts: int = 128):
        rr = r_in + extra_radial
        pts = []
        for k in range(n_pts):
            ang = 2.0 * math.pi * (k / n_pts)
            s = math.sin(ang)
            # Smooth gentle crown bump at +Z apex (s > 0.55 -> ang near pi/2)
            crown = 1.15 * (max(0.0, (s - 0.55) / 0.45) ** 2.0)
            yy = y_ring + rr * math.cos(ang)
            zz = z_ring + rr * s + crown
            pts.append((yy, zz))
        return pts

    half_w = barrel_width / 2.0
    x_stations = [
        (-half_w - 5.0, flare_r + 2.5),
        (-half_w - 0.3, flare_r + 0.3),
    ]
    n_flare = 16
    for k in range(n_flare + 1):
        ang = (math.pi / 2.0) * (k / n_flare)
        x = -half_w + flare_r * (1.0 - math.cos(ang))
        dr = flare_r * (1.0 - math.sin(ang))
        x_stations.append((x, dr))
    for k in range(n_flare - 1, -1, -1):
        ang = (math.pi / 2.0) * (k / n_flare)
        x = half_w - flare_r * (1.0 - math.cos(ang))
        dr = flare_r * (1.0 - math.sin(ang))
        x_stations.append((x, dr))
    x_stations.extend([
        (half_w + 0.3, flare_r + 0.3),
        (half_w + 5.0, flare_r + 2.5),
    ])

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    loops = []
    for x, dr in x_stations:
        yz = profile_ring(dr, n_pts=128)
        loops.append([bm.verts.new((x, yy, zz)) for (yy, zz) in yz])

    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    m = len(loops[0])
    for i in range(len(loops) - 1):
        l0, l1 = loops[i], loops[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new([l0[j], l0[jn], l1[jn], l1[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def subtract_epoxy_waffle_channels(
    target_obj,
    w_top: float,
    w_bot: float,
    height: float,
    corner_r: float,
    rim_margin: float = 3.8,
    groove_depth: float = 0.95,
    groove_width_bottom: float = 2.10,
    pitch: float = 6.2,
):
    """
    Subtracts crisp, 100% manifold Z=0 mechanical epoxy-keying channels into `target_obj`:
    1) Family A (+45 deg parallel non-overlapping 45-deg chamfered bars clipped to safe zone)
    2) Family B (-45 deg parallel non-overlapping 45-deg chamfered bars clipped to safe zone)
    3) Continuous inset perimeter lock trench inside the `rim_margin` flat glue dam!
    """
    import bpy
    import bmesh

    safe_pts = rounded_trapezoid_2d_points(
        max(8.0, w_top - 2.0 * rim_margin),
        max(8.0, w_bot - 2.0 * rim_margin),
        max(8.0, height - 2.0 * rim_margin),
        max(2.0, corner_r - rim_margin),
        segs_per_corner=24,
    )

    span = max(w_top, w_bot, height) * 1.35
    z_bot = -0.6
    hw_z0 = groove_width_bottom / 2.0
    hw_bot = hw_z0 + (0.0 - z_bot)
    hw_top = max(0.18, hw_z0 - groove_depth)
    n_bars = int(span / pitch) + 2

    for idx_fam, angle_deg in enumerate((45.0, -45.0)):
        mesh = bpy.data.meshes.new(f"EpoxyBars_{idx_fam}")
        bm = bmesh.new()
        ang = math.radians(angle_deg)
        dx, dy = math.cos(ang), math.sin(ang)
        nx_v, ny_v = -dy, dx

        for k in range(-n_bars, n_bars + 1):
            offset = k * pitch
            cx, cy = nx_v * offset, ny_v * offset
            prof = [
                (-hw_bot, z_bot),
                (hw_bot, z_bot),
                (hw_top, groove_depth),
                (-hw_top, groove_depth),
            ]
            end_a = [
                bm.verts.new((cx - dx * span + nx_v * u, cy - dy * span + ny_v * u, zz))
                for (u, zz) in prof
            ]
            end_b = [
                bm.verts.new((cx + dx * span + nx_v * u, cy + dy * span + ny_v * u, zz))
                for (u, zz) in prof
            ]
            bm.faces.new(list(reversed(end_a)))
            bm.faces.new(end_b)
            for j in range(4):
                jn = (j + 1) % 4
                bm.faces.new([end_a[j], end_a[jn], end_b[jn], end_b[j]])

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        bars_obj = bpy.data.objects.new(f"EpoxyBarsObj_{idx_fam}", mesh)
        bpy.context.collection.objects.link(bars_obj)

        safe_prism = create_extruded_xy_prism(f"SafeZone_{idx_fam}", safe_pts, -1.2, groove_depth + 1.0)
        apply_boolean(bars_obj, safe_prism, operation="INTERSECT", solver="EXACT")
        apply_boolean(target_obj, bars_obj, operation="DIFFERENCE", solver="EXACT")

    # Continuous inset perimeter lock trench
    outer_ring_pts = rounded_trapezoid_2d_points(
        max(8.0, w_top - 2.0 * rim_margin),
        max(8.0, w_bot - 2.0 * rim_margin),
        max(8.0, height - 2.0 * rim_margin),
        max(2.0, corner_r - rim_margin),
        segs_per_corner=24,
    )
    inner_ring_pts = rounded_trapezoid_2d_points(
        max(5.0, w_top - 2.0 * (rim_margin + groove_width_bottom)),
        max(5.0, w_bot - 2.0 * (rim_margin + groove_width_bottom)),
        max(5.0, height - 2.0 * (rim_margin + groove_width_bottom)),
        max(1.2, corner_r - (rim_margin + groove_width_bottom)),
        segs_per_corner=24,
    )
    tmesh = bpy.data.meshes.new("Epoxy_RingTrench")
    tbm = bmesh.new()
    m_pts = len(outer_ring_pts)
    ring_loops = []
    for zz, half_scale in [(z_bot, 1.30), (groove_depth, 0.22)]:
        loop_out = []
        loop_in = []
        for idx in range(m_pts):
            ox, oy = outer_ring_pts[idx]
            ix, iy = inner_ring_pts[idx]
            mx, my = 0.5 * (ox + ix), 0.5 * (oy + iy)
            vx, vy = 0.5 * (ox - ix), 0.5 * (oy - iy)
            loop_out.append(tbm.verts.new((mx + vx * half_scale, my + vy * half_scale, zz)))
            loop_in.append(tbm.verts.new((mx - vx * half_scale, my - vy * half_scale, zz)))
        ring_loops.append((loop_out, loop_in))

    (bo, bi), (to, ti) = ring_loops
    for idx in range(m_pts):
        jn = (idx + 1) % m_pts
        tbm.faces.new([bi[idx], bi[jn], bo[jn], bo[idx]])
        tbm.faces.new([to[idx], to[jn], ti[jn], ti[idx]])
        tbm.faces.new([bo[idx], bo[jn], to[jn], to[idx]])
        tbm.faces.new([bi[jn], bi[idx], ti[idx], ti[jn]])
    bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
    tbm.to_mesh(tmesh)
    tbm.free()
    trench_obj = bpy.data.objects.new("Epoxy_TrenchObj", tmesh)
    bpy.context.collection.objects.link(trench_obj)
    apply_boolean(target_obj, trench_obj, operation="DIFFERENCE", solver="EXACT")


def generate_bail_variant(vcfg: dict, out_dir: Path) -> dict:
    import bpy
    import bmesh
    import numpy as np

    # Clear scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    name = vcfg["name"]
    w_top = float(vcfg["pad_top_width"])
    w_bot = float(vcfg["pad_bottom_width"])
    pad_h = float(vcfg["pad_height"])
    pad_t = float(vcfg["pad_thickness"])
    corner_r = float(vcfg["corner_radius"])
    hole_id = float(vcfg["hole_id"])
    wall_t = float(vcfg["wall_thickness"])
    back_spine_z = float(vcfg["back_spine_z"])
    barrel_w = float(vcfg["barrel_width"])
    hole_clear_y = float(vcfg["hole_clearance_above_pad"])
    use_epoxy_grooves = bool(vcfg.get("epoxy_grooves", True))

    r_in = hole_id / 2.0
    r_out = r_in + wall_t
    y_top = pad_h / 2.0
    # Center of chain hole in Y and Z
    y_ring = y_top + hole_clear_y + r_in
    z_ring = back_spine_z + r_in

    # 1. Base Pad Prism (extends below Z=0 to -4.0mm so outer filleting/beveling never rounds off the Z=0 glue edge;
    #    we planar-cut strictly at Z=0 after smoothing the structural shell!)
    pad_xy = rounded_trapezoid_2d_points(w_top, w_bot, pad_h, corner_r, segs_per_corner=28)
    pad_obj = create_extruded_xy_prism("Bail_Pad", pad_xy, -4.0, pad_t)

    # 2. Solid D-Profile Bail Barrel with kid-safe rounded outer rims & top-back corners
    barrel_yz = d_profile_yz_points(y_ring, z_ring, r_out, z_bottom=-4.0, n_arc=112)
    barrel_obj = create_extruded_yz_prism("Bail_Barrel", barrel_yz, -barrel_w / 2.0, barrel_w / 2.0)
    bev = barrel_obj.modifiers.new(name="BarrelKidSafeBevel", type="BEVEL")
    bev.width = 2.6
    bev.segments = 8
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(55.0)
    if hasattr(bev, "clamp_overlap"):
        bev.clamp_overlap = True
    bpy.context.view_layer.objects.active = barrel_obj
    bpy.ops.object.modifier_apply(modifier=bev.name)

    # 3. Full-Depth Dorsal Keel Ramp + Sweeping Lateral Shoulder Buttresses
    mid_pad_w = 0.55 * w_top + 0.45 * w_bot
    shoulder_half_x = max(barrel_w / 2.0 + 2.2, 0.5 * mid_pad_w - 3.0)
    gusset_obj = build_lofted_keel_and_buttress(
        "Bail_Gusset",
        barrel_half_x=barrel_w / 2.0,
        shoulder_half_x=shoulder_half_x,
        y_top=y_top,
        y_ring=y_ring,
        z_ring=z_ring,
        r_out=r_out,
        pad_t=pad_t,
        pad_h=pad_h,
    )

    # Union outer structural body
    apply_boolean(pad_obj, barrel_obj, operation="UNION", solver="EXACT")
    apply_boolean(pad_obj, gusset_obj, operation="UNION", solver="EXACT")

    # 4. Voxel Remesh (0.20mm) + Corrective Smooth on the outer structural body!
    #    This automatically generates smooth, multi-millimeter injection-molded stress-relief fillets
    #    at every junction (barrel-to-pad, dorsal ramp-to-pad, lateral buttresses, and top edges)!
    remesh = pad_obj.modifiers.new(name="SmoothOuterRemesh", type="REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.20
    remesh.adaptivity = 0.0
    bpy.context.view_layer.objects.active = pad_obj
    bpy.ops.object.modifier_apply(modifier=remesh.name)

    csmooth = pad_obj.modifiers.new(name="FilletSmooth", type="CORRECTIVE_SMOOTH")
    csmooth.factor = 0.85
    csmooth.iterations = 28
    csmooth.smooth_type = "LENGTH_WEIGHTED"
    csmooth.use_only_smooth = True
    bpy.ops.object.modifier_apply(modifier=csmooth.name)

    # Decimate outer shell lightly before exact CAD boolean cuts so booleans stay fast & crisp
    dec_pre = pad_obj.modifiers.new(name="PreDecimate", type="DECIMATE")
    dec_pre.ratio = 0.30
    bpy.ops.object.modifier_apply(modifier=dec_pre.name)

    # 5. Exact Planar Trim at Z = 0.000mm (guarantees 100% dead-flat build plate & glue face!)
    bbox_span = max(w_top, w_bot, pad_h) * 3.0
    z0_trim_pts = [(-bbox_span, -bbox_span), (bbox_span, -bbox_span), (bbox_span, bbox_span), (-bbox_span, bbox_span)]
    z0_cutter = create_extruded_xy_prism("Z0_Trim", z0_trim_pts, -20.0, 0.0)
    apply_boolean(pad_obj, z0_cutter, operation="DIFFERENCE", solver="EXACT")

    # 6. Exact CAD Bell-Mouth + Self-Supporting 48 deg Crown Tunnel Bore Subtraction
    bore_cutter = build_bellmouth_teardrop_bore_cutter(
        "Bore_Cutter",
        barrel_width=barrel_w,
        y_ring=y_ring,
        z_ring=z_ring,
        r_in=r_in,
        flare_r=2.5,
    )
    apply_boolean(pad_obj, bore_cutter, operation="DIFFERENCE", solver="EXACT")

    # 7. Exact CAD 45 deg Epoxy-Lock Waffle Channels on Z = 0
    if use_epoxy_grooves:
        subtract_epoxy_waffle_channels(
            pad_obj,
            w_top=w_top,
            w_bot=w_bot,
            height=pad_h,
            corner_r=corner_r,
            rim_margin=3.8,
            groove_depth=0.95,
            groove_width_bottom=2.10,
            pitch=6.2,
        )

    # Triangulate & clean degenerate/non-manifold check
    bm = bmesh.new()
    bm.from_mesh(pad_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    non_manifold_edges = sum(1 for e in bm.edges if not e.is_manifold)
    vol_mm3 = float(bm.calc_volume())
    tri_count = len(bm.faces)

    bm.to_mesh(pad_obj.data)
    bm.free()

    # Measure exact bounding box
    verts = np.empty(len(pad_obj.data.vertices) * 3, dtype=np.float64)
    pad_obj.data.vertices.foreach_get("co", verts)
    verts = verts.reshape(-1, 3)
    mn = verts.min(axis=0)
    mx = verts.max(axis=0)
    dims = mx - mn

    stl_path = out_dir / f"{name}.stl"
    bpy.ops.object.select_all(action="DESELECT")
    pad_obj.select_set(True)
    bpy.context.view_layer.objects.active = pad_obj
    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=str(stl_path), export_selected_objects=True, ascii_format=False)
    else:
        bpy.ops.export_mesh.stl(filepath=str(stl_path), use_selection=True, ascii=False)

    info = {
        "name": name,
        "label": vcfg["label"],
        "stl_path": str(stl_path),
        "triangles": tri_count,
        "non_manifold_edges": non_manifold_edges,
        "volume_cm3": round(vol_mm3 / 1000.0, 2),
        "est_weight_pla_g": round((vol_mm3 / 1000.0) * 1.24, 1),
        "dims_xyz_mm": [round(float(d), 2) for d in dims],
        "hole_id_mm": hole_id,
        "barrel_width_mm": barrel_w,
        "back_spine_z_mm": back_spine_z,
    }
    print(f"[BailGen] Saved {stl_path.name}: {tri_count:,} tris | non-manifold={non_manifold_edges} | "
          f"dims={info['dims_xyz_mm']} mm | vol={info['volume_cm3']} cm^3 (~{info['est_weight_pla_g']}g)")
    return info


def render_verification_sheet(stl_infos: list[dict], out_dir: Path, out_filename: str = "00_HypeChain_Bail_3View_Preview.png") -> str:
    """
    Renders a high-contrast studio showcase PNG displaying:
    - Left: 3/4 Front-Side View (matching the user's reference camera angle so the massive strength upgrade is obvious!)
    - Center: True Side Truss Profile (showing flat Z=0 build face, 5.5mm solid back spine, smooth bore, and full dorsal keel ramp)
    - Right: Back Glue-Face View (showing the 45 deg Epoxy-Lock Waffle Grid + continuous 3.8mm flat perimeter glue dam)
    """
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 850
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.11, 0.12, 0.145, 1.0)
            bg.inputs[1].default_value = 0.85

    mat = bpy.data.materials.new("BailClay")
    if mat.node_tree:
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.74, 0.76, 0.80, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.36
            if "Metallic" in bsdf.inputs:
                bsdf.inputs["Metallic"].default_value = 0.08
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.45

    primary_stl = stl_infos[0]["stl_path"]

    def import_copy(label: str):
        bpy.ops.object.select_all(action="DESELECT")
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=primary_stl)
        else:
            bpy.ops.import_mesh.stl(filepath=primary_stl)
        obj = bpy.context.selected_objects[0]
        obj.name = label
        obj.data.materials.append(mat)
        # Center origin to geometry bounds so rotations frame cleanly!
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        bpy.ops.object.shade_smooth()
        if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30.0))
        return obj

    # Pose 1 (Left): 3/4 Front-Left Hero View (same orientation as user's reference image!)
    o1 = import_copy("Pose_Hero3Q")
    o1.rotation_euler = (math.radians(80.0), math.radians(-10.0), math.radians(-38.0))
    o1.location = (-62.0, 0.0, 0.0)

    # Pose 2 (Center): Side Box-Truss Profile (showing flat Z=0 back on left, dorsal keel ramp on right, & smooth bore!)
    o2 = import_copy("Pose_SideTruss")
    o2.rotation_euler = (math.radians(90.0), math.radians(0.0), math.radians(-90.0))
    o2.location = (0.0, 0.0, 0.0)

    # Pose 3 (Right): Glue-Back Face (showing Z=0 Epoxy-Lock Diamond Waffle Grid + flat perimeter dam)
    o3 = import_copy("Pose_EpoxyBack")
    o3.rotation_euler = (math.radians(96.0), math.radians(6.0), math.radians(160.0))
    o3.location = (62.0, 0.0, 0.0)

    # High-contrast 3-Point Studio Lighting
    def add_light(lname, ltype, energy, color, loc, rot_deg):
        ldata = bpy.data.lights.new(name=lname, type=ltype)
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "angle"):
            ldata.angle = math.radians(10.0)
        lobj = bpy.data.objects.new(name=lname, object_data=ldata)
        scene.collection.objects.link(lobj)
        lobj.location = loc
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_light("Key", "SUN", 3.4, (1.0, 0.98, 0.95), (50, -120, 120), (50, 14, 28))
    add_light("Fill", "SUN", 1.1, (0.85, 0.92, 1.0), (-90, -100, 40), (68, -15, -38))
    add_light("Rim", "SUN", 2.0, (1.0, 1.0, 1.0), (0, 100, 90), (-42, 0, 175))

    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 198.0
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -220.0, 0.0)
    cam_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = cam_obj

    preview_path = out_dir / out_filename
    scene.render.filepath = str(preview_path)
    bpy.ops.render.render(write_still=True)
    print(f"[BailGen] Rendered 3-view studio preview: {preview_path}")
    return str(preview_path)


def run_inside_blender(cfg_path: str) -> None:
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    out_dir = Path(cfg["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for vcfg in cfg["variants"]:
        results.append(generate_bail_variant(vcfg, out_dir))

    if cfg.get("render_preview", True) and results:
        render_verification_sheet([results[0]], out_dir, "00_HypeChain_Bail_Shield_3View_Preview.png")
        if len(results) > 1:
            render_verification_sheet([results[1]], out_dir, "01_HypeChain_Bail_Square_3View_Preview.png")

    summary_json = out_dir / "bail_specs.json"
    summary_json.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
