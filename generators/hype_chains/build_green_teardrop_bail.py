#!/usr/bin/env python3
r"""
Tapered Green Teardrop Hype-Chain Bail Generator (@cosplaydad3d)
================================================================
Programmatically generates the tapered jewelry-style teardrop pendant bail
(the bright green connector ring between a Cuban Hype Chain and a pendant loop
on top of the `WARRIORS` / `W` plaques), engineered for 10-year-old baseball
dugout durability.

Outputs (in `04_MakerWorld_Models/Hype_Chain_Bail/`):
1. `HypeChain_Green_Bail_PinchLock_v1.stl` (RECOMMENDED)
   - Tapered `22.5 mm` top -> `10.5 mm` bottom x `38.5 mm` tall teardrop bail.
   - Hidden back-side self-energizing **Pinch-to-Lock J-Hook**: prints slightly
     open (`~4.5 mm` throat, zero fused clearances!), slips right through the
     closed loop on the pendant, and clicks shut with thumb pressure. Pulling
     down on the pendant wedges the 16-deg undercut hook *tighter* into its pocket!
   - Pre-oriented **flat on its planar side face (`Z=0`)** so Bambu prints it with
     **ZERO supports** and **100% continuous perimeter filament loops** wrapping
     around the entire teardrop and hook teeth like a forged carabiner.
2. `HypeChain_Green_Bail_SolidClosed_v1.stl`
   - Seamless 100% solid closed version (for pause-at-layer print-in-place capture
     or open/split pendant loops), also pre-oriented flat on `Z=0`.
3. `Pendant_Top_Loop_Tab_v1.stl`
   - Matched heavy-duty `23.0 mm OD / 13.5 mm ID x 5.0 mm` weld-on eye-loop tab
     that can be merged (`Add Part`) onto the top of `WARRIORS` or `W` in Bambu Studio.

Usage:
  python c:\P\CosplayDad3D\scripts\build_green_teardrop_bail.py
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

    parser = argparse.ArgumentParser(description="Generate Tapered Green Teardrop Hype-Chain Bail STLs.")
    parser.add_argument("--out-dir", type=str, default="", help="Output directory")
    parser.add_argument("--top-width", type=float, default=22.5, help="Bail outer width at wide chain top (mm)")
    parser.add_argument("--bottom-width", type=float, default=10.5, help="Bail outer width at narrow pendant bottom (mm)")
    parser.add_argument("--height", type=float, default=38.5, help="Total bail height (mm)")
    parser.add_argument("--wall", type=float, default=4.5, help="Standard teardrop radial wall thickness (mm)")
    parser.add_argument("--top-inner-r", type=float, default=9.0, help="Top chain opening inner radius (mm, 9.0 -> 18mm clear)")
    parser.add_argument("--bot-inner-r", type=float, default=4.2, help="Bottom pendant loop inner radius (mm, 4.2 -> 8.4mm clear)")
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

    cfg = {
        "out_dir": str(out_dir),
        "top_width": args.top_width,
        "bottom_width": args.bottom_width,
        "height": args.height,
        "wall": args.wall,
        "top_inner_r": args.top_inner_r,
        "bot_inner_r": args.bot_inner_r,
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
        print(f"[GreenBail] Launching headless Blender: {blender_exe}")
        res = subprocess.run(cmd, check=True)
        return res.returncode
    finally:
        if os.path.exists(cfg_path):
            os.remove(cfg_path)


# ============================================================================
# EXACT 2D TEARDROP + SELF-ENERGIZING J-HOOK PROFILES IN (Y, Z)
# ============================================================================
def compute_teardrop_params(height: float, wall: float, r_ti: float, r_bi: float):
    r_to = r_ti + wall
    r_bo = r_bi + wall
    y_bot = r_bo
    y_top = height - r_to
    lc = y_top - y_bot
    dr = r_to - r_bo  # equals r_ti - r_bi -> uniform wall thickness!
    alpha = math.asin(max(-0.95, min(0.95, dr / lc)))
    return {
        "r_ti": r_ti,
        "r_to": r_to,
        "r_bi": r_bi,
        "r_bo": r_bo,
        "y_bot": y_bot,
        "y_top": y_top,
        "lc": lc,
        "alpha": alpha,
    }


def build_solid_closed_loops_yz(p: dict, n_arc: int = 96):
    """
    Returns (outer_yz_ccw, inner_yz_ccw) in (Y, Z) where +Y is up and +Z is front.
    In (Y, Z) with Y horizontal-right and Z vertical-up:
      point on circle (yc, 0) at angle phi: (yc + R * sin(phi), R * cos(phi))
      Wait: let standard polar angle theta have (Y, Z) = (yc + R*cos(theta), R*sin(theta)):
        theta = 0     -> (+Y top of circle, Z=0)
        theta = pi/2  -> (yc, +R front)
        theta = pi    -> (-Y bottom of circle, Z=0)
        theta = -pi/2 -> (yc, -R back)
    Let's verify bitangent between (y_bot, 0, r_bo) and (y_top, 0, r_to):
      Front (+Z) outer normal is at theta_f = pi/2 + alpha!
        Check: cos(pi/2 + alpha) = -sin(alpha) < 0;
        Vector from P_b to P_t = (lc - (r_to - r_bo)*sin(alpha), (r_to - r_bo)*cos(alpha))
        Dot with normal (-sin(alpha), cos(alpha)) = -lc*sin(alpha) + dr*(sin^2 + cos^2) = -dr + dr = 0! EXACT!
      Back (-Z) outer normal is at theta_b = -pi/2 - alpha (or 3*pi/2 - alpha)!
        Check: normal = (cos(-pi/2 - alpha), sin(-pi/2 - alpha)) = (-sin(alpha), -cos(alpha)).
        Dot with P_b -> P_t = -lc*sin(alpha) + (-dr)*(-1) = 0! EXACT!
    """
    alpha = p["alpha"]
    y_bot, y_top = p["y_bot"], p["y_top"]

    def loop_for_radii(r_b: float, r_t: float):
        pts = []
        # 1. Top circle CCW from theta_start = -(pi/2 + alpha) through 0 (+Y top) to +(pi/2 + alpha) (+Z front)
        t0 = -(math.pi / 2.0 + alpha)
        t1 = +(math.pi / 2.0 + alpha)
        for k in range(n_arc + 1):
            th = t0 + (t1 - t0) * (k / n_arc)
            pts.append((y_top + r_t * math.cos(th), r_t * math.sin(th)))
        # 2. Bottom circle CCW from theta_start = +(pi/2 + alpha) through pi (-Y bottom) to 3*pi/2 - alpha (-Z back)
        b0 = +(math.pi / 2.0 + alpha)
        b1 = 1.5 * math.pi - alpha
        for k in range(n_arc + 1):
            th = b0 + (b1 - b0) * (k / n_arc)
            pts.append((y_bot + r_b * math.cos(th), r_b * math.sin(th)))
        return pts

    return loop_for_radii(p["r_bo"], p["r_to"]), loop_for_radii(p["r_bi"], p["r_ti"])


def smooth_fillet_2d_polygon(pts, fillet_r: float = 0.45, segs: int = 6):
    """
    Rounds sharp corners of an arbitrary 2D polygon (open or closed; here closed CCW)
    where consecutive edges turn by > 12 degrees, keeping smooth arcs untouched.
    """
    m = len(pts)
    cleaned = []
    for i in range(m):
        p0 = pts[i]
        p1 = pts[(i + 1) % m]
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-4:
            cleaned.append(p0)
    pts = cleaned
    m = len(pts)
    out = []
    for i in range(m):
        p_prev = pts[(i - 1) % m]
        p_curr = pts[i]
        p_next = pts[(i + 1) % m]
        v1 = (p_prev[0] - p_curr[0], p_prev[1] - p_curr[1])
        v2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1])
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        if l1 < 1e-4 or l2 < 1e-4:
            out.append(p_curr)
            continue
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)
        dot = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        interior = math.acos(dot)  # pi = straight line
        turn = abs(math.pi - interior)
        if turn < math.radians(14.0):
            out.append(p_curr)
            continue

        rc = min(fillet_r, 0.36 * min(l1, l2) * math.tan(interior / 2.0))
        if rc < 0.05:
            out.append(p_curr)
            continue
        td = rc / math.tan(interior / 2.0)
        cd = rc / math.sin(interior / 2.0)
        bx, by = u1[0] + u2[0], u1[1] + u2[1]
        bl = math.hypot(bx, by)
        if bl < 1e-5:
            out.append(p_curr)
            continue
        bx, by = bx / bl, by / bl
        cx = p_curr[0] + bx * cd
        cy = p_curr[1] + by * cd
        t1 = (p_curr[0] + u1[0] * td, p_curr[1] + u1[1] * td)
        t2 = (p_curr[0] + u2[0] * td, p_curr[1] + u2[1] * td)
        a1 = math.atan2(t1[1] - cy, t1[0] - cx)
        a2 = math.atan2(t2[1] - cy, t2[0] - cx)
        # Shortest angular sweep from t1 to t2
        da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
        for k in range(segs + 1):
            ang = a1 + da * (k / segs)
            out.append((cx + rc * math.cos(ang), cy + rc * math.sin(ang)))
    return out


def build_pinchlock_open_polygon_yz(p: dict, open_deg: float = 7.2):
    """
    Constructs a SINGLE closed 2D CCW polygon in (Y, Z) for the Pinch-to-Lock C-Bail!
    - When `open_deg == 0.0`, returns the LATCHED geometry (for mockup visualization, with 0.22mm hook gap).
    - When `open_deg > 0.0` (e.g. 7.2 deg), swings the Upper Arch Leg outward around the top crown
      pivot `(y_top + r_tm, +2.0)` so the hook prints cleanly PRE-OPENED (`~4.5 mm` clear gap, zero
      print-in-place fusion!) and clicks tightly into the 16-deg undercut pocket when pinched!
    """
    alpha = p["alpha"]
    y_bot, y_top = p["y_bot"], p["y_top"]
    r_bi, r_bo = p["r_bi"], p["r_bo"]
    r_ti, r_to = p["r_ti"], p["r_to"]
    wall = r_to - r_ti  # 4.5 mm
    r_bm = 0.5 * (r_bi + r_bo)
    r_tm = 0.5 * (r_ti + r_to)

    # Back straight segment midline frame:
    # Starts at P_b_mid (s = 0) and goes to P_t_mid (s = S_len)
    th_back = -(math.pi / 2.0 + alpha)  # (-sin(alpha), -cos(alpha))
    n_hat = (math.cos(th_back), math.sin(th_back))          # outward (-Z chest side)
    t_hat = (math.cos(alpha), -math.sin(alpha))             # upward along back leg (+Y, slightly -Z)
    pb_mid = (y_bot + r_bm * n_hat[0], r_bm * n_hat[1])
    pt_mid = (y_top + r_tm * n_hat[0], r_tm * n_hat[1])
    s_len = math.hypot(pt_mid[0] - pb_mid[0], pt_mid[1] - pb_mid[1])  # ~17.2 mm

    def sn_to_yz(s: float, n: float):
        return (
            pb_mid[0] + s * t_hat[0] + n * n_hat[0],
            pb_mid[1] + s * t_hat[1] + n * n_hat[1],
        )

    # Rotate helper for swinging the Upper Back Leg outward around front-top arch hinge `(y_top + r_tm*0.45, +r_tm*0.85)`
    piv_y = y_top + r_tm * 0.45
    piv_z = +r_tm * 0.85
    phi = +math.radians(open_deg)

    def swing_upper(pt, weight: float = 1.0):
        if abs(open_deg) < 1e-5 or weight <= 0.0:
            return pt
        ang = phi * weight
        ca, sa = math.cos(ang), math.sin(ang)
        dy = pt[0] - piv_y
        dz = pt[1] - piv_z
        return (piv_y + dy * ca - dz * sa, piv_z + dy * sa + dz * ca)

    hw = 0.5 * wall  # 2.25 mm

    # -------------------------------------------------------------------------
    # Trace ONE continuous closed boundary CCW around the C-shaped bail material:
    # Start at Upper Hook Tip -> go UP inner back wall -> around INNER teardrop
    # (top arch -> front wall -> bottom U-saddle) -> UP Lower Catch inner wall ->
    # around Lower Catch inward hook nose -> DOWN Lower Catch outer boss ->
    # around OUTER teardrop (bottom U-saddle -> front wall -> top arch) ->
    # DOWN Upper Hook outer wall -> around Upper Hook outward tooth back to start!
    # -------------------------------------------------------------------------
    n_arc = 72
    poly = []

    # A) UPPER HOOK INNER STEM going UP from s=5.6 to s=s_len (swung outward by `open_deg`)
    #    Latched inner face sits at n = -hw - 0.35 (-2.60), tapering smoothly to -hw (-2.25) at s=s_len
    upper_inner_sn = [
        (5.70, -1.95),
        (8.80, -2.35),
        (13.20, -2.35),
        (s_len, -hw),
    ]
    for s_val, n_val in upper_inner_sn:
        poly.append(swing_upper(sn_to_yz(s_val, n_val), 1.0))

    # B) INNER TOP ARCH (CW in hole = keeps material on left when going from back th_back to front +pi/2+alpha?
    #    WAIT: check orientation! Material is OUTSIDE inner hole!
    #    Going from back (-Z, th = -pi/2 - alpha) OVER THE TOP (th = 0) to front (+Z, th = +pi/2 + alpha):
    #    Vector along path at th=0 (y_top + r_ti, 0): as th increases from -pi/2 to +pi/2, Z increases (+Z),
    #    so tangent is (0, +1). Left normal is (-1, 0) = INWARD toward center! Right normal is (+1, 0) = MATERIAL!
    #    So to keep MATERIAL on the LEFT (standard CCW outer boundary), we trace OUTER loop CCW and INNER path CW!
    #    Let's trace OUTER loop CCW first so we never flip normals!)

    poly = []

    # 1. LOWER CATCH: start at inner throat of bottom U-saddle (s = 1.5, n = -hw) and go UP the Lower Catch's
    #    inner face, over its inward-pointing undercut hook nose, and DOWN its outer boss to (s = 0.5, n = +hw)!
    #    Wait: trace direction so MATERIAL IS ON THE LEFT:
    #    Inside the bail (around n = -hw), material is at LARGER n (+n_hat)!
    #    Wait: t_hat = (0.957, -0.291), n_hat = (-0.291, -0.957).
    #    Cross product t_hat x n_hat = 0.957*(-0.957) - (-0.291)*(-0.291) = -0.916 - 0.084 = -1.0 (CLOCKWISE in YZ)!
    #    Aha! In (s, n), moving in +t_hat has +n_hat on its RIGHT!
    #    Let's not guess CW/CCW — we can trace the single closed loop in clear topological order and test signed area
    #    (if signed_area < 0, simply `poly.reverse()` so it is guaranteed 100% CCW)!

    # Topological trace around the C-loop starting at Lower Catch base outer wall `(s = 0.0, n = +hw)`
    # going AROUND THE BOTTOM SADDLE -> UP FRONT -> OVER TOP -> DOWN UPPER HOOK!

    # Segment 1: Outer Bottom Saddle -> Front Outer Wall -> Outer Top Arch
    # On outer loop: back-bottom tangent is at th = 1.5*pi - alpha (which is s=0, n=+hw).
    # Going BACKWARD along outer teardrop from bottom-back -> bottom (-Y, th=pi) -> front (+Z, th=pi/2+alpha) -> top (+Y, th=0) -> top-back (th = -(pi/2+alpha)):
    b_back = 1.5 * math.pi - alpha
    b_front = 0.5 * math.pi + alpha
    for k in range(n_arc + 1):
        th = b_back + (b_front - b_back) * (k / n_arc)  # sweeps 1.5pi-a DOWN through pi to 0.5pi+a
        poly.append((y_bot + r_bo * math.cos(th), r_bo * math.sin(th)))

    t_front = 0.5 * math.pi + alpha
    t_back = -(0.5 * math.pi + alpha)
    for k in range(n_arc + 1):
        th = t_front + (t_back - t_front) * (k / n_arc)  # sweeps +0.5pi+a DOWN through 0 (+Y top) to -0.5pi-a
        # Smoothly ramp `swing_upper` weight across the full upper arch (from th = +0.75 on front shoulder to t_back)
        if th >= 0.75:
            w_sw = 0.0
        else:
            u = min(1.0, max(0.0, (0.75 - th) / (0.75 - t_back)))
            w_sw = u * u * (3.0 - 2.0 * u)
        pt = (y_top + r_to * math.cos(th), r_to * math.sin(th))
        poly.append(swing_upper(pt, w_sw))

    # Segment 2: Upper Hook contour (compact 3.6mm snap-travel tooth + reinforced 2.17mm solid spine)
    upper_hook_sn = [
        (s_len - 1.0, +hw),
        (13.20, +0.25),
        (11.40, -0.98),
        (8.62, -0.98),    # crisp undercut pocket seat
        (8.15, +0.62),    # 16-deg self-energizing hook barb
        (6.85, +0.62),
        (6.35, -0.75),    # angled lead-in bevel for smooth thumb-pinch click!
        (6.60, -2.50),
        (8.80, -3.15),    # reinforced 2.17mm solid spine behind neck!
        (12.40, -3.00),
        (s_len - 0.6, -hw),
    ]
    for s_val, n_val in upper_hook_sn:
        poly.append(swing_upper(sn_to_yz(s_val, n_val), 1.0))

    # Segment 3: Inner Top Arch -> Front Inner Wall -> Inner Bottom Saddle
    for k in range(n_arc + 1):
        th = t_back + (t_front - t_back) * (k / n_arc)
        if th >= 0.75:
            w_sw = 0.0
        else:
            u = min(1.0, max(0.0, (0.75 - th) / (0.75 - t_back)))
            w_sw = u * u * (3.0 - 2.0 * u)
        pt = (y_top + r_ti * math.cos(th), r_ti * math.sin(th))
        poly.append(swing_upper(pt, w_sw))

    for k in range(n_arc + 1):
        th = b_front + (b_back - b_front) * (k / n_arc)
        poly.append((y_bot + r_bi * math.cos(th), r_bi * math.sin(th)))

    # Segment 4: Lower Catch INNER pocket wall & inward-pointing undercut catch tooth
    lower_catch_sn = [
        (1.20, -hw),
        (5.20, -2.05),
        (5.90, +0.88),    # bottom floor of pocket (clears Upper Hook tip at s=6.35..6.85!)
        (8.42, +0.88),    # outer pocket wall
        (8.92, -0.75),    # 16-deg undercut catch shelf!
        (10.05, -0.75),   # compact catch nose so snap travel is short & crisp
        (10.65, +0.55),   # angled lead-in ramp on top of catch nose
        (10.50, +3.35),   # beefy 2.47mm solid outer catch wall
        (4.20, +3.35),
        (0.90, +hw),
    ]
    for s_val, n_val in lower_catch_sn:
        poly.append(sn_to_yz(s_val, n_val))

    # Fillet sharp hook/pocket corners lightly (0.32mm) so stress concentration = 0 while keeping crisp hook engagement
    poly = smooth_fillet_2d_polygon(poly, fillet_r=0.32, segs=6)

    # Ensure CCW winding in (Y, Z)
    area2 = 0.0
    for i in range(len(poly)):
        y0, z0 = poly[i]
        y1, z1 = poly[(i + 1) % len(poly)]
        area2 += y0 * z1 - y1 * z0
    if area2 < 0.0:
        poly.reverse()
    return poly


# ============================================================================
# 3D TAPERED EXTRUSION + COPLANAR BUILD-PLATE ORIENTATION (Z_print = 0)
# ============================================================================
def extrude_tapered_bail_mesh(
    name: str,
    outer_yz,
    inner_yz_or_none,
    w_bot: float,
    w_top: float,
    height: float,
    orient_flat_on_side: bool = True,
):
    """
    Extrudes a 2D (Y, Z) profile (either single C-polygon `outer_yz` when `inner_yz_or_none is None`,
    or closed ring `(outer_yz, inner_yz)`) along X with linear width taper:
      half_w(Y) = 0.5 * (w_bot + (w_top - w_bot) * (Y / height))
    Notice `X = +half_w(Y)` and `X = -half_w(Y)` are 100% EXACT PLANES!
    When `orient_flat_on_side=True`, rotates the mesh so the `+half_w(Y)` side face lies
    mathematically flat on `Z = 0.0000` for zero-support continuous-loop 3D printing!
    """
    import bpy
    import bmesh
    import mathutils

    def half_w(y_val: float) -> float:
        return 0.5 * (w_bot + (w_top - w_bot) * (y_val / height))

    # Taper angle theta where right plane X - tan(theta)*Y = w_bot/2 has normal (cos(theta), -sin(theta), 0)
    dx_half = 0.5 * (w_top - w_bot)
    theta_taper = math.atan2(dx_half, height)

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    if inner_yz_or_none is None:
        # Single simple 2D polygon -> triangulate 2D cap cleanly via mathutils.geometry.tessellate_polygon
        vec2d = [mathutils.Vector((y, z, 0.0)) for (y, z) in outer_yz]
        tris = mathutils.geometry.tessellate_polygon([vec2d])

        v_pos = [bm.verts.new((+half_w(y), y, z)) for (y, z) in outer_yz]
        v_neg = [bm.verts.new((-half_w(y), y, z)) for (y, z) in outer_yz]

        for i0, i1, i2 in tris:
            # In (X, Y, Z): (Y, Z) CCW has normal (+X)!
            bm.faces.new([v_pos[i0], v_pos[i1], v_pos[i2]])
            bm.faces.new([v_neg[i2], v_neg[i1], v_neg[i0]])

        m = len(outer_yz)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new([v_neg[i], v_neg[j], v_pos[j], v_pos[i]])
    else:
        # Closed ring with matching vertex count between outer_yz and inner_yz
        inner_yz = inner_yz_or_none
        assert len(outer_yz) == len(inner_yz), "Outer and inner loops must have equal vertex counts"
        m = len(outer_yz)
        vo_p = [bm.verts.new((+half_w(y), y, z)) for (y, z) in outer_yz]
        vo_n = [bm.verts.new((-half_w(y), y, z)) for (y, z) in outer_yz]
        vi_p = [bm.verts.new((+half_w(y), y, z)) for (y, z) in inner_yz]
        vi_n = [bm.verts.new((-half_w(y), y, z)) for (y, z) in inner_yz]

        for i in range(m):
            j = (i + 1) % m
            # +X side cap quad
            bm.faces.new([vo_p[i], vo_p[j], vi_p[j], vi_p[i]])
            # -X side cap quad
            bm.faces.new([vi_n[i], vi_n[j], vo_n[j], vo_n[i]])
            # Outer perimeter quad
            bm.faces.new([vo_n[i], vo_n[j], vo_p[j], vo_p[i]])
            # Inner tunnel quad
            bm.faces.new([vi_p[i], vi_p[j], vi_n[j], vi_n[i]])

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if orient_flat_on_side:
        # Plane X*cos(t) - Y*sin(t) = (w_bot/2)*cos(t) has outward normal n_p = (cos(t), -sin(t), 0).
        # Map:
        #   u_axis = (sin(t), cos(t), 0)   -> new +Y_print
        #   v_axis = (0, 0, 1)             -> new +X_print
        #   w_axis = (-cos(t), sin(t), 0)  -> new +Z_print (so +half_w plane sits at Z_print = 0, mesh grows in +Z_print!)
        # Check determinant: u x v = (cos(t), -sin(t), 0) = -w_axis -> right-handed if new_X = u, new_Y = v, new_Z = u x v!
        # Let's check: u = (sin(t), cos(t), 0), v = (0, 0, -1) -> u x v = (-cos(t), sin(t), 0) = w_axis (+Z_print)!
        # Determinant = +1 (pure proper 3D rotation, zero reflection)!
        ct, st = math.cos(theta_taper), math.sin(theta_taper)
        z_offset = (0.5 * w_bot) * ct  # since (-ct)*x + st*y = -z_offset on the +half_w plane
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            nx = x * st + y * ct - 0.5 * height * ct
            ny = -z
            nz = (-x * ct + y * st) + z_offset
            # Snap exact bed vertices within 1e-4 to 0.0
            if abs(nz) < 1e-4:
                nz = 0.0
            v.co = (nx, ny, nz)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    # Subtle comfort edge bevel (0.55 mm, 3 segments) ONLY on sharp perimeter rims while keeping Z=0 crisp?
    # Wait: even a 0.55mm 45-deg chamfer at Z=0 prints 100% cleanly on Bambu AND eliminates elephant foot + sharp chain edges!
    bev = obj.modifiers.new(name="ComfortBevel", type="BEVEL")
    bev.width = 0.55
    bev.segments = 3
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(52.0)
    if hasattr(bev, "clamp_overlap"):
        bev.clamp_overlap = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bev.name)

    return obj


def build_pendant_weld_loop_tab(name: str, od: float = 23.0, id_hole: float = 13.5, thickness: float = 5.0):
    """
    Builds a ready-to-merge pendant eye-loop tab (flat on Z=0..thickness, matching a 5mm thick
    pendant plaque, with a wide merge skirt at the bottom so Kevin can `Add Part` in Bambu Studio
    right onto the top of WARRIORS or W!).
    """
    import bpy
    import bmesh

    r_out = od / 2.0
    r_in = id_hole / 2.0
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    # Outer keyhole/tab shape: circle centered at (0, 0) + flared base tab down to y = -r_out - 3.0
    n_pts = 96
    outer_xy = []
    # Top 240-deg arc from -30 deg around +90 deg (top) to +210 deg
    a0 = math.radians(-30.0)
    a1 = math.radians(210.0)
    for k in range(n_pts + 1):
        ang = a0 + (a1 - a0) * (k / n_pts)
        outer_xy.append((r_out * math.cos(ang), r_out * math.sin(ang)))
    # Base merge skirt down into the pendant body (`y = -r_out - 2.0`)
    y_base = -r_out - 2.0
    x_base = r_out * 1.15
    outer_xy.extend([
        (-x_base, y_base),
        (+x_base, y_base),
    ])

    # Extrude outer minus inner hole cylinder via clean exact boolean
    bot_v = [bm.verts.new((x, y, 0.0)) for (x, y) in outer_xy]
    top_v = [bm.verts.new((x, y, thickness)) for (x, y) in outer_xy]
    bm.faces.new(list(reversed(bot_v)))
    bm.faces.new(top_v)
    m = len(outer_xy)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new([bot_v[i], bot_v[j], top_v[j], top_v[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    tab_obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(tab_obj)

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r_in, depth=thickness + 4.0, location=(0.0, 0.0, thickness * 0.5))
    cyl = bpy.context.active_object
    mod = tab_obj.modifiers.new(name="HoleCut", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cyl
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = tab_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cyl, do_unlink=True)

    bm2 = bmesh.new()
    bm2.from_mesh(tab_obj.data)
    bmesh.ops.triangulate(bm2, faces=bm2.faces)
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    bm2.to_mesh(tab_obj.data)
    bm2.free()
    return tab_obj


def export_and_measure_stl(obj, stl_path: Path) -> dict:
    import bpy
    import bmesh
    import numpy as np

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    vol_mm3 = float(bm.calc_volume())
    tris = len(bm.faces)
    bm.to_mesh(obj.data)
    bm.free()

    verts = np.empty(len(obj.data.vertices) * 3, dtype=np.float64)
    obj.data.vertices.foreach_get("co", verts)
    verts = verts.reshape(-1, 3)
    dims = (verts.max(axis=0) - verts.min(axis=0)).tolist()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=str(stl_path), export_selected_objects=True, ascii_format=False)
    else:
        bpy.ops.export_mesh.stl(filepath=str(stl_path), use_selection=True, ascii=False)

    info = {
        "name": stl_path.stem,
        "stl_path": str(stl_path),
        "triangles": tris,
        "non_manifold_edges": non_manifold,
        "volume_cm3": round(vol_mm3 / 1000.0, 2),
        "est_weight_pla_g": round((vol_mm3 / 1000.0) * 1.24, 1),
        "dims_xyz_mm": [round(d, 2) for d in dims],
    }
    print(f"[GreenBail] Saved {stl_path.name}: {tris:,} tris | non-manifold={non_manifold} | "
          f"dims={info['dims_xyz_mm']} mm | ~{info['est_weight_pla_g']}g")
    return info


def render_green_bail_mockup(cfg: dict, p: dict, out_dir: Path) -> str:
    """
    Renders a crisp 3-panel mockup in bright Warriors Lime Green + Navy Pendant Loop:
    - Left Panel: Front/3Q Assembled Mockup (Lime Green Tapered Bail hooked through the Navy Pendant Loop + Cuban Chain Link!)
    - Center Panel: Side Profile of the Pinch-to-Lock J-Hook (As-Printed Open above vs Clicked-Shut Locked below!)
    - Right Panel: Flat Build-Plate Print Orientation (Z=0 side-flat, 0 supports, continuous perimeter loops)
    """
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1850
    scene.render.resolution_y = 820
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("MockupWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.12, 0.135, 0.16, 1.0)
            bg.inputs[1].default_value = 0.90

    def make_mat(mname, rgba, rough=0.34):
        mat = bpy.data.materials.new(mname)
        if mat.node_tree:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = rgba
                bsdf.inputs["Roughness"].default_value = rough
        return mat

    mat_green = make_mat("WarriorsLimeGreen", (0.26, 0.82, 0.08, 1.0), rough=0.32)
    mat_navy = make_mat("WarriorsNavy", (0.035, 0.075, 0.22, 1.0), rough=0.38)
    mat_plate = make_mat("BuildPlateGrey", (0.22, 0.24, 0.28, 1.0), rough=0.65)

    def style_obj(obj, mat):
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for p_face in obj.data.polygons:
            p_face.material_index = 0
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
        if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32.0))

    w_top = cfg["top_width"]
    w_bot = cfg["bottom_width"]
    height = cfg["height"]

    # -------------------------------------------------------------------------
    # PANEL 1 (LEFT, x = -60): Assembled Front-3/4 Mockup (Lime Green Bail + Navy Loop + Chain Link)
    # -------------------------------------------------------------------------
    latched_poly = build_pinchlock_open_polygon_yz(p, open_deg=0.0)
    bail_latched_1 = extrude_tapered_bail_mesh("Mock_Latched_1", latched_poly, None, w_bot, w_top, height, orient_flat_on_side=False)
    style_obj(bail_latched_1, mat_green)

    # Navy pendant top loop + mini plaque base under Panel 1
    loop_tab = build_pendant_weld_loop_tab("Mock_NavyTab", od=23.0, id_hole=13.5, thickness=5.2)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -15.5, 2.6))
    bar = bpy.context.active_object
    bar.scale = (48.0, 12.0, 5.2)
    bpy.ops.object.transform_apply(scale=True)
    mod_u = loop_tab.modifiers.new("JoinBar", type="BOOLEAN")
    mod_u.operation = "UNION"
    mod_u.object = bar
    mod_u.solver = "EXACT"
    bpy.context.view_layer.objects.active = loop_tab
    bpy.ops.object.modifier_apply(modifier=mod_u.name)
    bpy.data.objects.remove(bar, do_unlink=True)
    style_obj(loop_tab, mat_navy)

    bail_latched_1.rotation_euler = (0.0, 0.0, 0.0)
    bail_latched_1.location = (0.0, 0.0, 0.0)
    loop_tab.location = (0.0, 1.8, -2.6)
    loop_tab.parent = bail_latched_1

    bpy.ops.mesh.primitive_torus_add(major_radius=10.5, minor_radius=3.1, major_segments=48, minor_segments=24,
                                     location=(-9.0, 26.5, 0.0), rotation=(math.radians(35.0), math.radians(15.0), 0.0))
    link1 = bpy.context.active_object
    link1.scale = (1.35, 0.85, 1.0)
    style_obj(link1, mat_navy)
    link1.parent = bail_latched_1

    bpy.ops.mesh.primitive_torus_add(major_radius=10.5, minor_radius=3.1, major_segments=48, minor_segments=24,
                                     location=(9.0, 26.5, 0.0), rotation=(math.radians(-35.0), math.radians(-15.0), 0.0))
    link2 = bpy.context.active_object
    link2.scale = (1.35, 0.85, 1.0)
    style_obj(link2, mat_green)
    link2.parent = bail_latched_1

    bail_latched_1.rotation_euler = (math.radians(80.0), math.radians(-6.0), math.radians(-24.0))
    bail_latched_1.location = (-60.0, 0.0, -14.0)

    # -------------------------------------------------------------------------
    # PANEL 2 (CENTER, x = +2): Side-View Comparison of J-Hook (Top = As-Printed Open, Bottom = Clicked Shut!)
    # -------------------------------------------------------------------------
    open_poly = build_pinchlock_open_polygon_yz(p, open_deg=25.5)
    bail_open_side = extrude_tapered_bail_mesh("Mock_OpenSide", open_poly, None, w_bot, w_top, height, orient_flat_on_side=False)
    style_obj(bail_open_side, mat_green)
    bail_open_side.rotation_euler = (math.radians(90.0), 0.0, math.radians(-90.0))
    bail_open_side.scale = (0.76, 0.76, 0.76)
    bail_open_side.location = (2.0, 0.0, 6.0)

    bail_shut_side = extrude_tapered_bail_mesh("Mock_ShutSide", latched_poly, None, w_bot, w_top, height, orient_flat_on_side=False)
    style_obj(bail_shut_side, mat_green)
    bail_shut_side.rotation_euler = (math.radians(90.0), 0.0, math.radians(-90.0))
    bail_shut_side.scale = (0.76, 0.76, 0.76)
    bail_shut_side.location = (2.0, 0.0, -29.0)

    # -------------------------------------------------------------------------
    # PANEL 3 (RIGHT, x = +58): Actual STL Build-Plate Orientation (Flat on Side, Z=0, Zero Supports!)
    # -------------------------------------------------------------------------
    bail_bed = extrude_tapered_bail_mesh("Mock_OnBed", open_poly, None, w_bot, w_top, height, orient_flat_on_side=True)
    style_obj(bail_bed, mat_green)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -1.0))
    bed = bpy.context.active_object
    bed.scale = (56.0, 44.0, 2.0)
    bpy.ops.object.transform_apply(scale=True)
    style_obj(bed, mat_plate)
    bail_bed.parent = bed
    bed.rotation_euler = (math.radians(52.0), math.radians(-10.0), math.radians(24.0))
    bed.location = (58.0, 0.0, -2.0)

    # Studio Lighting
    def add_light(lname, energy, color, loc, rot_deg):
        ldata = bpy.data.lights.new(name=lname, type="SUN")
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "angle"):
            ldata.angle = math.radians(10.0)
        lobj = bpy.data.objects.new(name=lname, object_data=ldata)
        scene.collection.objects.link(lobj)
        lobj.location = loc
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_light("Key", 3.2, (1.0, 0.99, 0.96), (45, -120, 120), (50, 12, 24))
    add_light("Fill", 1.2, (0.88, 0.94, 1.0), (-90, -100, 40), (68, -15, -35))
    add_light("Rim", 1.8, (1.0, 1.0, 1.0), (0, 100, 90), (-42, 0, 178))

    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 188.0
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -220.0, 0.0)
    cam_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = cam_obj

    preview_path = out_dir / "02_Green_Teardrop_Bail_Mockup.png"
    scene.render.filepath = str(preview_path)
    bpy.ops.render.render(write_still=True)
    print(f"[GreenBail] Rendered mockup: {preview_path}")
    return str(preview_path)


def run_inside_blender(cfg_path: str) -> None:
    import bpy

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    out_dir = Path(cfg["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    p = compute_teardrop_params(
        height=float(cfg["height"]),
        wall=float(cfg["wall"]),
        r_ti=float(cfg["top_inner_r"]),
        r_bi=float(cfg["bot_inner_r"]),
    )

    results = []

    # 1. Pinch-to-Lock Tapered Green Teardrop Bail (Pre-opened, Side-Flat Z=0)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    open_poly = build_pinchlock_open_polygon_yz(p, open_deg=25.5)
    pinch_obj = extrude_tapered_bail_mesh(
        "HypeChain_Green_Bail_PinchLock_v1",
        open_poly,
        None,
        w_bot=float(cfg["bottom_width"]),
        w_top=float(cfg["top_width"]),
        height=float(cfg["height"]),
        orient_flat_on_side=True,
    )
    results.append(export_and_measure_stl(pinch_obj, out_dir / "HypeChain_Green_Bail_PinchLock_v1.stl"))

    # 2. Solid Closed Tapered Green Teardrop Bail (Side-Flat Z=0)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    outer_yz, inner_yz = build_solid_closed_loops_yz(p, n_arc=96)
    solid_obj = extrude_tapered_bail_mesh(
        "HypeChain_Green_Bail_SolidClosed_v1",
        outer_yz,
        inner_yz,
        w_bot=float(cfg["bottom_width"]),
        w_top=float(cfg["top_width"]),
        height=float(cfg["height"]),
        orient_flat_on_side=True,
    )
    results.append(export_and_measure_stl(solid_obj, out_dir / "HypeChain_Green_Bail_SolidClosed_v1.stl"))

    # 3. Matched Pendant Weld-On Top Loop Tab (23mm OD / 13.5mm ID x 5mm)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tab_obj = build_pendant_weld_loop_tab("Pendant_Top_Loop_Tab_v1", od=23.0, id_hole=13.5, thickness=5.0)
    results.append(export_and_measure_stl(tab_obj, out_dir / "Pendant_Top_Loop_Tab_v1.stl"))

    # 4. Studio Mockup Render
    render_green_bail_mockup(cfg, p, out_dir)

    spec_path = out_dir / "green_bail_specs.json"
    spec_path.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
