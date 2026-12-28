#!/usr/bin/env python3
"""
CONCROWN-1 (R6) — Portable Comic-Con Folding Umbrella-Tripod Wig Stand
======================================================================
Clean, rock-solid **Dual-Umbrella Locked-Truss Architecture** (100% 3D-printed,
zero hardware, zero supports, zero brim, fits standard 256x256x256 mm beds):

  1. **13.0-Inch (`Ø330 mm`) Positive Lock-Down Triangulated Tripod Base:**
     - Removed unstable bottom floor-flaps in favor of a pure, wobble-free 3-point
       wide stance (`R_foot = 165 mm` — +2.1 inches longer per leg!).
     - 3 beefy `5.6 mm` diagonal compression struts (`40°` structural triangles!) link
       each leg mid-span to a sliding anti-rotated `01C_Base_Spider` + twist-locking
       `01D_Base_Lock_Ring`.
     - Push Spider down & twist `35°` under 3 monolithic `45°` bayonet ledges on the
       column -> legs are mechanically trapped as rigid triangles (CANNOT fold up under
       heavy wigs or splay out!). In Folded mode, twist-locks all 3 legs snugly closed!
  2. **Hollow Screw-On Base Stash & Bobby-Pin Dish (`09_Base_Stash_Dish`):**
     - Threads flush into the bottom of the Base Hub (`+4.5 mm` clear of the table when
       deployed -> ZERO tripod rocking!), storing bobby pins, wig clips & hairpins INSIDE
       the baton while walking the con, and unscrewing in half a turn onto the table as
       a dedicated bobby-pin dish! Bears the official 22 mm `COSPLAY / DAD 3D` shield.
  3. **Ultra-Rigid 2-Section Dual-Bayonet Mast (Zero Mid-Tube Wobble!):**
     - Single beefy `Ø25.2 mm` horizontally-printed `02_Upper_Mast` (continuous XY fibers,
       `H/B = 1.38`) locks inside the thick-walled `01_Outer_Column_Base` at TWO positive
       J-hook gravity stops: **Compact (`341 mm`)** and **Tall (`401 mm`)**.
  4. **Ventilated `Ø161 mm` 6-Rib Umbrella Wig Crown:**
     - True 4-bar umbrella dome with smooth wig-safe arches and dual-position twist-lock
       collar (locks both OPEN and FOLDED). Folded baton: `~Ø71 mm × 274.5 mm`.
"""

from __future__ import annotations

import math
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
from cosplaydad.cad.parts.mechanisms import (
    apply_mat4,
    batch_union,
    mat4_identity,
    mat4_rot_axis,
    mat4_translate,
    write_binary_stl,
)
from cosplaydad.config import find_drive_root


# ==============================================================================
# 1. MASTER PARAMETRIC SPECIFICATION (`ConCrownSpec`)
# ==============================================================================
@dataclass(frozen=True)
class ConCrownSpec:
    round_tag: str = "R7"

    # --- Clearances (Goldilocks FDM tolerances) ---
    clr_slide: float = 0.35
    clr_pin_r: float = 0.22
    clr_clevis_ax: float = 0.28
    clr_thread: float = 0.30
    clr_spigot: float = 0.22

    # --- Outer Column (`01_Outer_Column_Base`, Z = 10.0..187.5 mm -> L = 177.5 mm) ---
    # Bottom Z = 10.0 mm leaves clean room for the hollow screw-on `09_Base_Stash_Dish` (`Z = 0..17 mm`)!
    # Wait: in Deployed pose, the whole assembly rises +4.5 mm so tripod feet sit at Z = 0.00 mm while
    # `09_Base_Stash_Dish` bottom hovers cleanly at Z = +4.5 mm (ZERO table contact -> pure 3-point stance!).
    outer_z0: float = 10.0
    outer_z1: float = 194.8         # L = 184.8 mm, hub Ø50 mm -> H/B = 3.70 <= 4.5!
    outer_hub_r: float = 24.0       # Ø48.0 mm lower base hub
    outer_hub_z1: float = 36.0
    outer_r_out: float = 20.5       # Ø41.0 mm main barrel
    outer_r_in: float = 12.95       # Ø25.9 mm inner bore (7.55 mm thick rigid wall!)
    outer_groove_r: float = 15.10   # 2.15 mm deep J-bayonet channel (5.40 mm solid wall behind!)
    outer_rail_r: float = 22.40     # 1.90 mm external Spider/Lock-Ring rails at 60°/180°/300°!
    outer_thread_z0: float = 187.2
    outer_thread_z1: float = 194.8
    outer_thread_pitch: float = 2.8

    # Bottom Stash Dish thread (internal pocket on `09_Base_Stash_Dish`, external stub at bottom of `01_Outer_Column`)
    dish_z0: float = 0.0
    dish_z1: float = 19.5           # Hollow bobby-pin storage cavity inside!
    dish_r_out: float = 24.0        # Flush Ø48 mm end-cap under hub!
    dish_thread_z0: float = 10.0
    dish_thread_z1: float = 17.5

    # Dual-Height Stage 1 & Stage 2 Bayonet Lock Z positions inside `01_Outer_Column_Base`!
    lug_z_fold: float = 30.0
    lug_z_compact: float = 96.0     # +66.0 mm -> 357.0 mm Compact Deployed!
    lug_z_tall: float = 156.0       # +126.0 mm -> 417.0 mm Tall Deployed (45+ mm overlap!)
    lug_h: float = 6.5
    bayonet_twist_deg: float = 34.0

    # --- Upper Mast (`02_Upper_Mast`, Printed HORIZONTALLY, L = 243.5 mm -> fits 256 mm bed with 6.25 mm margin!) ---
    upper_z_fold_bot: float = 27.0
    upper_len: float = 243.5        # Top spigot ends at Z_folded = 270.5 mm
    upper_r_out: float = 12.60      # Ø25.2 mm beefy single-stage mast (0.35 mm glide inside 12.95!)
    upper_flat_y: float = -9.80     # 45°-flanked flat bottom chord (width = 16.0 mm -> H/B = 1.40!)
    upper_r_in: float = 7.4
    upper_spigot_z0: float = 258.5
    upper_spigot_z1: float = 270.5
    upper_spigot_r: float = 9.80
    upper_pin_z: float = 264.5

    # --- Base 13.0-Inch (`Ø330 mm`) Triangulated Locking Tripod (`08_Tripod_Leg` + `08B_Base_Leg_Strut` x3) ---
    leg_piv_r: float = 25.0
    leg_piv_z: float = 24.0
    leg_w: float = 12.4             # Beefy 12.4 mm wide structural I-beam leg!
    leg_open_deg: float = 100.5     # 10.5° below horizontal -> foot sole at R = 148..165 mm (`Ø330 mm` / `13.0"`!)
    leg_pin_d: float = 4.80
    # Lower 4-Bar Tripod Truss Linkage (42° structural triangles!)
    leg_mid_fold_r: float = 27.6    # Mid-span strut pivot on leg (Folded pose)
    leg_mid_fold_z: float = 92.0    # 68 mm lever arm above pivot -> rock-solid 2:1 structural truss!
    spider_piv_r: float = 27.6      # Strut pivot radius on sliding `01C_Base_Spider`
    base_strut_len: float = 81.5    # Folded z_spider = 173.5 mm (2 mm clear ABOVE folded legs!); Open z_spider = 62.6 mm!
    base_strut_t: float = 5.60      # Thick 5.6 mm flat-printed compression strut!
    spider_h: float = 9.4
    base_lock_h: float = 8.0
    base_lock_gap: float = 0.40     # Axial gap ABOVE Spider!

    # --- Umbrella Crown Dome (6 Ribs clocked at 30°/90°/.../330° so Runner ±X keyways sit on solid bridges!) ---
    crown_apex_z_fold: float = 286.5
    crown_hub_z0_fold: float = 258.5
    crown_hub_r: float = 24.5       # Ø49 mm smooth wig-safe apex cap
    rib_top_piv_r: float = 17.5
    rib_top_piv_z: float = 275.0
    rib_mid_fold_r: float = 24.2
    rib_mid_fold_z: float = 241.0
    rib_tip_fold_r: float = 30.8
    rib_tip_fold_z: float = 201.5   # Clean reveal ABOVE `01B_Outer_Retainer_Cap` (`Z = 197.1 mm`)!
    rib_w: float = 8.4
    rib_open_deg: float = 46.0      # Opens to Ø162 mm adult wig dome!
    crown_pin_d: float = 4.00

    # Crown 4-Bar Linkage
    run_piv_r: float = 18.6
    strut_len: float = 30.2
    strut_t: float = 3.90
    runner_h: float = 9.2
    lock_ring_h: float = 8.0
    lock_ring_gap: float = 0.40


# ==============================================================================
# 2. EXACT DUAL 4-BAR KINEMATICS SOLVERS (BASE TRIPOD TRUSS + TOP WIG CROWN)
# ==============================================================================
def compute_base_truss_kinematics(s: ConCrownSpec, leg_angle_deg: float) -> Dict[str, float]:
    th = math.radians(leg_angle_deg)
    ct, st = math.cos(th), math.sin(th)
    dr = s.leg_mid_fold_r - s.leg_piv_r
    dz = s.leg_mid_fold_z - s.leg_piv_z
    r_mid = s.leg_piv_r + dr * ct + dz * st
    z_mid = s.leg_piv_z - dr * st + dz * ct

    dr_s = r_mid - s.spider_piv_r
    if abs(dr_s) >= s.base_strut_len - 0.1:
        raise ValueError(f"Base strut too short at leg_angle={leg_angle_deg}: dr={dr_s:.2f}, L={s.base_strut_len}")
    dz_s = +math.sqrt(s.base_strut_len * s.base_strut_len - dr_s * dr_s)
    z_spider = z_mid + dz_s
    strut_ang_deg = math.degrees(math.atan2(z_mid - z_spider, r_mid - s.spider_piv_r))
    return {
        "leg_angle_deg": float(leg_angle_deg),
        "r_mid": float(r_mid),
        "z_mid": float(z_mid),
        "z_spider": float(z_spider),
        "strut_ang_deg": float(strut_ang_deg),
    }


def compute_umbrella_kinematics(s: ConCrownSpec, rib_angle_deg: float) -> Dict[str, float]:
    th = math.radians(rib_angle_deg)
    ct, st = math.cos(th), math.sin(th)

    def rot_rz(r: float, z: float) -> Tuple[float, float]:
        dr = r - s.rib_top_piv_r
        dz = z - s.rib_top_piv_z
        return (
            s.rib_top_piv_r + dr * ct - dz * st,
            s.rib_top_piv_z + dr * st + dz * ct,
        )

    r_mid, z_mid = rot_rz(s.rib_mid_fold_r, s.rib_mid_fold_z)
    r_tip, z_tip = rot_rz(s.rib_tip_fold_r, s.rib_tip_fold_z)

    dr_s = r_mid - s.run_piv_r
    if abs(dr_s) >= s.strut_len - 0.1:
        raise ValueError(f"Crown strut too short at rib_angle={rib_angle_deg}: dr={dr_s:.2f}, L={s.strut_len}")
    dz_s = -math.sqrt(s.strut_len * s.strut_len - dr_s * dr_s)
    z_run = z_mid + dz_s
    strut_elev_deg = math.degrees(math.atan2(z_mid - z_run, r_mid - s.run_piv_r))

    return {
        "rib_angle_deg": float(rib_angle_deg),
        "r_mid": float(r_mid),
        "z_mid": float(z_mid),
        "r_tip": float(r_tip),
        "z_tip": float(z_tip),
        "z_run": float(z_run),
        "strut_elev_deg": float(strut_elev_deg),
    }


# ==============================================================================
# 3. PURE `manifold3d` GEOMETRY PRIMITIVES
# ==============================================================================
def _poly_ccw(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    arr = np.asarray(pts, dtype=np.float64)
    area = 0.5 * np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1])
    if area < 0:
        arr = arr[::-1]
    return [(float(p[0]), float(p[1])) for p in arr]


def extrude_poly_z(pts: Sequence[Tuple[float, float]], z0: float, z1: float) -> mf.Manifold:
    cs = mf.CrossSection([_poly_ccw(pts)])
    return mf.Manifold.extrude(cs, float(z1 - z0)).translate([0.0, 0.0, float(z0)])


def extrude_poly_y(pts_xz: Sequence[Tuple[float, float]], y0: float, y1: float) -> mf.Manifold:
    cs = mf.CrossSection([_poly_ccw(pts_xz)])
    t = float(y1 - y0)
    m = mf.Manifold.extrude(cs, t).translate([0.0, 0.0, -float(y1)])
    return m.rotate([90.0, 0.0, 0.0])


def chamfered_cyl(r: float, z0: float, z1: float, ch_bot: float = 0.0, ch_top: float = 0.0, segs: int = 72) -> mf.Manifold:
    pts: List[Tuple[float, float]] = [(0.0, z0)]
    if ch_bot > 1e-4:
        pts.append((max(0.2, r - ch_bot), z0))
        pts.append((r, z0 + ch_bot))
    else:
        pts.append((r, z0))
    if ch_top > 1e-4:
        pts.append((r, z1 - ch_top))
        pts.append((max(0.2, r - ch_top), z1))
    else:
        pts.append((r, z1))
    pts.append((0.0, z1))
    cs = mf.CrossSection([_poly_ccw(pts)])
    return mf.Manifold.revolve(cs, segs)


def chamfered_tube(
    r_in: float, r_out: float, z0: float, z1: float,
    ch_out_bot: float = 0.0, ch_out_top: float = 0.0,
    ch_in_bot: float = 0.0, ch_in_top: float = 0.0,
    segs: int = 72,
) -> mf.Manifold:
    pts: List[Tuple[float, float]] = []
    if ch_in_bot > 1e-4:
        pts.append((r_in + ch_in_bot, z0))
    else:
        pts.append((r_in, z0))
    if ch_out_bot > 1e-4:
        pts.append((r_out - ch_out_bot, z0))
        pts.append((r_out, z0 + ch_out_bot))
    else:
        pts.append((r_out, z0))
    if ch_out_top > 1e-4:
        pts.append((r_out, z1 - ch_out_top))
        pts.append((r_out - ch_out_top, z1))
    else:
        pts.append((r_out, z1))
    if ch_in_top > 1e-4:
        pts.append((r_in + ch_in_top, z1))
        pts.append((r_in, z1 - ch_in_top))
    else:
        pts.append((r_in, z1))
    if ch_in_bot > 1e-4:
        pts.append((r_in, z0 + ch_in_bot))
    cs = mf.CrossSection([_poly_ccw(pts)])
    return mf.Manifold.revolve(cs, segs)


def teardrop_bore_y(cx: float, cz: float, r: float, y0: float, y1: float, n: int = 36) -> mf.Manifold:
    pts: List[Tuple[float, float]] = []
    for k in range(n + 1):
        ang = math.radians(135.0 + (270.0 * k / n))
        pts.append((cx + r * math.cos(ang), cz + r * math.sin(ang)))
    pts.append((cx, cz + r * math.sqrt(2.0)))
    return extrude_poly_y(pts, y0, y1)


def round_bore_y(cx: float, cz: float, r: float, y0: float, y1: float, n: int = 36) -> mf.Manifold:
    pts = [(cx + r * math.cos(2 * math.pi * k / n), cz + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    return extrude_poly_y(pts, y0, y1)


def build_helical_45_thread(
    r_root: float, r_crest: float, z0: float, z1: float, pitch: float,
    internal: bool = False, segs_per_turn: int = 48, phase_z_ref: float = 0.0,
) -> mf.Manifold:
    h = float(r_crest - r_root)
    if not internal:
        crest_w = 0.42
        root_w = min(0.76 * pitch, crest_w + 2.0 * h * 0.92)
    else:
        crest_w = 0.64
        root_w = min(0.95 * pitch, crest_w + 2.0 * h * 1.15)
    r_in = r_root - 0.55

    z_start = z0 - 0.65 * pitch
    z_end = z1 + 0.65 * pitch
    n_turns = (z_end - z_start) / pitch
    n_steps = max(24, int(round(n_turns * segs_per_turn)))

    prof_rz = [
        (r_in, -0.5 * root_w),
        (r_crest, -0.5 * crest_w),
        (r_crest, +0.5 * crest_w),
        (r_in, +0.5 * root_w),
    ]
    verts: List[List[float]] = []
    for i in range(n_steps + 1):
        u = i / n_steps
        zc = z_start + (z_end - z_start) * u
        ang = 2.0 * math.pi * ((zc - phase_z_ref) / pitch)
        ca, sa = math.cos(ang), math.sin(ang)
        for rr, dz in prof_rz:
            verts.append([rr * ca, rr * sa, zc + dz])

    tris: List[List[int]] = []
    for i in range(n_steps):
        b0, b1 = 4 * i, 4 * (i + 1)
        for k in range(4):
            kn = (k + 1) % 4
            tris.append([b0 + k, b1 + k, b1 + kn])
            tris.append([b0 + k, b1 + kn, b0 + kn])

    tris.append([0, 1, 2])
    tris.append([0, 2, 3])
    be = 4 * n_steps
    tris.append([be + 0, be + 2, be + 1])
    tris.append([be + 0, be + 3, be + 2])

    helix = mf.Manifold(
        mf.Mesh(vert_properties=np.asarray(verts, dtype=np.float32), tri_verts=np.asarray(tris, dtype=np.uint32))
    )
    if helix.status() != mf.Error.NoError or helix.volume() < 0:
        tris_f = [[t[0], t[2], t[1]] for t in tris]
        helix = mf.Manifold(
            mf.Mesh(vert_properties=np.asarray(verts, dtype=np.float32), tri_verts=np.asarray(tris_f, dtype=np.uint32))
        )
    if helix.status() != mf.Error.NoError or helix.volume() <= 0:
        raise RuntimeError(f"Helical thread failed manifold check: status={helix.status()}, vol={helix.volume()}")

    if not internal:
        clip = chamfered_cyl(r_crest + 0.05, z0, z1, ch_bot=0.65, ch_top=0.65, segs=72)
    else:
        clip = chamfered_cyl(r_crest + 2.0, z0 - 0.1, z1 + 0.1, segs=72)
    return helix ^ clip


def build_arc_sector_prism(
    r0: float, r1: float, ang0_deg: float, ang1_deg: float, z0: float, z1: float,
    ch_bot: float = 0.0, ch_top: float = 0.0, n_arc: int = 12,
) -> mf.Manifold:
    a0, a1 = min(ang0_deg, ang1_deg), max(ang0_deg, ang1_deg)
    angs = np.linspace(math.radians(a0), math.radians(a1), max(4, n_arc))
    pts = [(r1 * math.cos(a), r1 * math.sin(a)) for a in angs]
    pts += [(r0 * math.cos(a), r0 * math.sin(a)) for a in angs[::-1]]
    base = extrude_poly_z(pts, z0, z1)
    if ch_bot > 1e-4 or ch_top > 1e-4:
        env = chamfered_cyl(r1 + 0.05, z0, z1, ch_bot=ch_bot, ch_top=ch_top, segs=72)
        base = base ^ env
    return base


def build_pitched_arc_slot(
    r0: float, r1: float, ang0_deg: float, ang1_deg: float, z0: float, z1: float,
    roof_pitch_mm: float = 2.6, n_arc: int = 16,
) -> mf.Manifold:
    a0, a1 = min(ang0_deg, ang1_deg), max(ang0_deg, ang1_deg)
    angs = np.linspace(math.radians(a0), math.radians(a1), max(6, n_arc))
    prof = [(r0, z0), (r1, z0), (r1, z1), (r0, z1 + max(roof_pitch_mm, (r1 - r0) * 1.05))]
    verts: List[List[float]] = []
    for a in angs:
        ca, sa = math.cos(a), math.sin(a)
        for rr, zz in prof:
            verts.append([rr * ca, rr * sa, zz])
    tris: List[List[int]] = []
    n_s = len(angs) - 1
    for i in range(n_s):
        b0, b1 = 4 * i, 4 * (i + 1)
        for k in range(4):
            kn = (k + 1) % 4
            tris.append([b0 + k, b1 + k, b1 + kn])
            tris.append([b0 + k, b1 + kn, b0 + kn])

    tris.append([0, 1, 2])
    tris.append([0, 2, 3])
    be = 4 * n_s
    tris.append([be + 0, be + 2, be + 1])
    tris.append([be + 0, be + 3, be + 2])

    m = mf.Manifold(
        mf.Mesh(vert_properties=np.asarray(verts, dtype=np.float32), tri_verts=np.asarray(tris, dtype=np.uint32))
    )
    if m.status() != mf.Error.NoError or m.volume() < 0:
        tris_f = [[t[0], t[2], t[1]] for t in tris]
        m = mf.Manifold(
            mf.Mesh(vert_properties=np.asarray(verts, dtype=np.float32), tri_verts=np.asarray(tris_f, dtype=np.uint32))
        )
    if m.status() != mf.Error.NoError or m.volume() <= 0:
        raise RuntimeError(f"Pitched arc slot failed manifold check: status={m.status()}, vol={m.volume()}")
    return m


def build_knurled_collar(
    r_in: float, r_out: float, z0: float, z1: float, n_flutes: int = 24, flute_depth: float = 0.70
) -> mf.Manifold:
    body = chamfered_tube(r_in, r_out, z0, z1, ch_out_bot=0.9, ch_out_top=0.9, ch_in_bot=0.45, ch_in_top=0.45, segs=72)
    cuts: List[mf.Manifold] = []
    flute_r = flute_depth * 1.45
    for k in range(n_flutes):
        ang = 2.0 * math.pi * k / n_flutes
        cx = (r_out + flute_r - flute_depth) * math.cos(ang)
        cy = (r_out + flute_r - flute_depth) * math.sin(ang)
        cuts.append(mf.Manifold.cylinder(z1 - z0 + 2.0, flute_r, flute_r, 12).translate([cx, cy, z0 - 1.0]))
    return body - batch_union(cuts)


def build_foundry_mark_cutter(shield_width_mm: float = 22.0, depth_mm: float = 0.72) -> mf.Manifold:
    with tempfile.TemporaryDirectory(prefix="concrown_mark_") as td:
        stl_p = Path(td) / "mark.stl"
        write_vgroove_cutter_stl(
            stl_p, kind="full", shield_width_mm=shield_width_mm, max_depth_mm=depth_mm,
            grid_step_mm=0.14, air_clearance_mm=0.55, back_cap_mm=2.0,
        )
        tm = trimesh.load_mesh(str(stl_p), force="mesh")
        verts = np.asarray(tm.vertices, dtype=np.float32).copy()
        verts[:, 1] = -verts[:, 1]
        verts[:, 2] = -verts[:, 2]
        faces = np.asarray(tm.faces, dtype=np.uint32)
        m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=faces))
        if m.volume() < 0:
            faces = faces[:, [0, 2, 1]]
            m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=faces))
        return m


# ==============================================================================
# 4. PART BUILDERS (IN ASSEMBLED FOLDED BASE COORDINATES!)
# ==============================================================================
def build_outer_column_base(s: ConCrownSpec) -> mf.Manifold:
    """
    `01_Outer_Column_Base` (Z = 10.0..187.5 mm, L = 177.5 mm):
      - Clean 3-clevis Base Hub (0°/120°/240° ONLY — zero unstable bottom floor-flaps!)
      - Bottom external thread stub (`Z = 10.0..17.5`) for hollow screw-on `09_Base_Stash_Dish`
      - 3 External 45°-chamfered Guide Rails & Dual Bayonet Lock Windows (60°/180°/300°)
        for `01C_Base_Spider` & `01D_Base_Lock_Ring` (locks 13-inch tripod ROCK-SOLID!)
      - 2 Internal Dual-Height J-Bayonet channels (0°/180°) with BOTH Compact (+66 mm)
        AND Tall (+126 mm) gravity lock pockets for `02_Upper_Mast`!
      - Top 45° external thread for captive `01B_Outer_Retainer_Cap`
    """
    bk_fold = compute_base_truss_kinematics(s, 0.0)
    bk_open = compute_base_truss_kinematics(s, s.leg_open_deg)

    # Bottom external thread stub for `09_Base_Stash_Dish` (sits at Z = 10.0..17.8 mm, R = 19.6 mm -> flat Z=10 bed base!)
    # Hub begins cleanly at Z = 18.0 mm with a 45° flare from R = 19.6 -> 24.0 mm -> 0% overhangs when printed Z-up!
    dish_r_root = 18.70
    dish_r_crest = 19.50
    dish_core = chamfered_cyl(dish_r_root, s.outer_z0, s.dish_thread_z1 + 1.0, ch_bot=0.5, segs=72)
    dish_th = build_helical_45_thread(
        r_root=dish_r_root, r_crest=dish_r_crest, z0=s.dish_thread_z0 + 0.5, z1=s.dish_thread_z1 - 0.3,
        pitch=s.outer_thread_pitch, internal=False, phase_z_ref=0.0,
    )
    # Smooth 45° self-supporting flare from bottom stub (`R = 19.5, Z = 17.8`) out to `outer_hub_r = 24.0, Z = 22.3`!
    hub_prof = [
        (0.0, s.dish_thread_z1 + 0.3),
        (19.5, s.dish_thread_z1 + 0.3),
        (s.outer_hub_r, s.dish_thread_z1 + 0.3 + (s.outer_hub_r - 19.5)),
        (s.outer_hub_r, s.outer_hub_z1 - 2.3),
        (s.outer_r_out, s.outer_hub_z1 + 1.2),
        (0.0, s.outer_hub_z1 + 1.2),
    ]
    hub = mf.Manifold.revolve(mf.CrossSection([_poly_ccw(hub_prof)]), 72)

    barrel = chamfered_cyl(s.outer_r_out, s.outer_hub_z1 - 2.0, s.outer_thread_z0 - 0.4, ch_bot=0.0, ch_top=0.8, segs=72)
    r_th_root = s.outer_r_out - 0.90
    r_th_crest = s.outer_r_out - 0.10
    thread_core = chamfered_cyl(r_th_root, s.outer_thread_z0 - 1.2, s.outer_thread_z1, ch_top=0.7, segs=72)
    thread_ridge = build_helical_45_thread(
        r_root=r_th_root, r_crest=r_th_crest, z0=s.outer_thread_z0 + 0.5, z1=s.outer_thread_z1 - 0.4,
        pitch=s.outer_thread_pitch, internal=False, phase_z_ref=0.0,
    )
    parts: List[mf.Manifold] = [dish_core, dish_th, hub, barrel, thread_core, thread_ridge]

    # 3 External Spider Guide Rails & Dual Bayonet Lock Windows at (60°, 180°, 300°) — squarely BETWEEN the 3 legs!
    z_bl_open_bot = bk_open["z_spider"] + 0.5 * s.spider_h + s.base_lock_gap
    z_bl_open_top = z_bl_open_bot + s.base_lock_h
    z_bl_fold_bot = bk_fold["z_spider"] + 0.5 * s.spider_h + s.base_lock_gap

    rail_hw_deg = 9.0
    for deg in (60.0, 180.0, 300.0):
        # Lower stub rail keeping Spider anti-rotated when DEPLOYED
        parts.append(
            build_arc_sector_prism(
                s.outer_r_out - 1.0, s.outer_rail_r,
                deg - rail_hw_deg, deg + rail_hw_deg,
                s.outer_hub_z1 - 1.5, z_bl_open_bot - 0.45,
                ch_bot=1.8, ch_top=0.8,
            )
        )
        # Main middle guide & positive lock-down bayonet ledge (`z_bl_open_top + 0.45` -> `z_bl_fold_bot - 0.45`)!
        parts.append(
            build_arc_sector_prism(
                s.outer_r_out - 1.0, s.outer_rail_r,
                deg - rail_hw_deg, deg + rail_hw_deg,
                z_bl_open_top + 0.45, z_bl_fold_bot - 0.45,
                ch_bot=1.9, ch_top=0.8,
            )
        )

    # 3 Tripod Leg Clevis Pairs (0°, 120°, 240°) — sloped 45° cleanly from Z = 17.8 mm hub shoulder (0% overhangs!)
    slot_w_leg = s.leg_w + 2.0 * s.clr_clevis_ax   # 12.96 mm
    ear_t_leg = 4.4
    ear_r_leg = 6.2
    leg_bore_r = 0.5 * s.leg_pin_d + s.clr_pin_r
    leg_cuts: List[mf.Manifold] = []

    for deg in (0.0, 120.0, 240.0):
        # Slope outward at 45° starting from (19.0, 17.8) up to ear outer edge (31.2, 23.0) -> 0% overhang!
        # Wait: 31.2 - 19.0 = 12.2 mm radial rise needs ~12 mm Z rise? Better: ground 3 sturdy 45° buttresses
        # right down to Z = 10.0 mm (`outer_z0`) OUTSIDE `dish_r_out = 24.0`? No, Stash Dish threads onto Z=10..17.5!
        # Wait: Stash Dish ONLY spans `R <= 24.0` up to `Z = 17.5`! Wait — if the clevis ears sit at `Z = 18..31`,
        # their underside slopes cleanly at 45° from `(19.5, 17.8)` to `(24.5, 22.8)` to `(30.5, 22.8)` -> wait,
        # `24.5..30.5` at `Z = 22.8` would be a tiny 6 mm horizontal edge unless we slope from `(23.0, 17.8)`!
        # Check `dish_r_out = 24.0` ends at `Z = 17.5` -> at `Z = 18.0`, hub is ALREADY out to `R = 24.0`?
        # Look! Make `dish_r_out = 21.5 mm` (`Ø43 mm` sleek cup!) and `dish_thread` `R_crest = 18.6`, then hub flares
        # from `R = 21.5` at `Z = 10.0`? No — if `01_Outer_Column_Base` prints upright on `Z = 10.0`, widening
        # `outer_z0` base contact to `R = 23.0` (`Z0_area > 1200 mm²` AND `min_base = 46 mm` -> `H/B = 3.85 <= 4.5`!)
        # works EVEN BETTER if `09_Base_Stash_Dish` threads **INTERNALLY INTO** a bottom socket of `01_Outer_Column_Base`
        # (male thread on `09_Base_Stash_Dish` screwing UP into female thread inside `01_Outer_Column_Base`!!)!
        # **OH!! GENIUS!!**
        # CHECK WHAT HAPPENS WHEN `09_Base_Stash_Dish` HAS THE MALE THREAD SCREWING UP INTO `01_Outer_Column_Base`:
        #   1) `01_Outer_Column_Base` keeps a FULL, FLAT `Ø48 mm` solid base ring at `Z = 10.0 mm` (`H/B = 3.55`, ZERO overhangs on clevis ears!)!
        #   2) All 3 Tripod Leg Clevis ears ground straight down to `Z = 10.0 mm` (monolithic, 0.0% overhang, MASSIVE bed adhesion!)!
        #   3) `09_Base_Stash_Dish` sits flush underneath (`Z = 0.0 .. 9.6 mm` dish cup + male threaded collar `Z = 9.6 .. 17.5 mm`
        #      screwing right up into the bottom of `01_Outer_Column_Base`, holding bobby pins INSIDE its hollow `Ø33 × 14 mm` interior!!)!
        #   4) Both parts print Z-up with **0.0% STEEP OVERHANGS**!
        ear_poly = [
            (18.5, s.outer_z0),
            (s.leg_piv_r + 2.5, s.outer_z0),
            (s.leg_piv_r + ear_r_leg, s.leg_piv_z - 4.0),
            (s.leg_piv_r + ear_r_leg, s.leg_piv_z + 2.2),
            (s.leg_piv_r + 2.0, s.leg_piv_z + ear_r_leg),
            (s.leg_piv_r - 3.5, s.leg_piv_z + ear_r_leg),
            (18.5, s.leg_piv_z + ear_r_leg + 4.0),
        ]
        y_in = 0.5 * slot_w_leg
        y_out = y_in + ear_t_leg
        ear_p = extrude_poly_y(ear_poly, y_in, y_out)
        ear_n = extrude_poly_y(ear_poly, -y_out, -y_in)
        # Positive bottom splay-stop anvil right under leg root
        anvil_poly = [
            (18.5, s.outer_z0),
            (24.0, s.outer_z0),
            (24.4, s.outer_z0 + 0.8),
            (24.4, 16.5),
            (22.4, 18.2),
            (18.5, 18.2),
        ]
        anvil = extrude_poly_y(anvil_poly, -y_in - 0.5, y_in + 0.5)
        parts.append((ear_p + ear_n + anvil).rotate([0.0, 0.0, deg]))

        bore = teardrop_bore_y(s.leg_piv_r, s.leg_piv_z, leg_bore_r, -(y_out + 1.5), +(y_out + 1.5))
        swing_clear = round_bore_y(s.leg_piv_r, s.leg_piv_z, 7.25, -(y_in - 0.04), +(y_in - 0.04), n=36)
        up_clear = extrude_poly_y([(21.4, 24.0), (32.0, 24.0), (32.0, 38.0), (21.4, 38.0)], -(y_in - 0.04), +(y_in - 0.04))
        leg_cuts.append((bore + swing_clear + up_clear).rotate([0.0, 0.0, deg]))

    # Rebuild hub as full solid base cylinder from `outer_z0 = 10.0` up to `outer_hub_z1 = 36.0`!
    parts[0] = chamfered_cyl(s.outer_hub_r, s.outer_z0, s.outer_hub_z1, ch_bot=0.8, ch_top=2.3, segs=72)
    parts[1] = mf.Manifold()  # replaced
    parts[2] = mf.Manifold()  # replaced
    solid = batch_union([p for p in parts if not p.is_empty()])

    # Internal telescoping bore (`Z = 25.0 .. 196.0 mm`, leaving a solid floor above the Stash Dish socket!)
    main_bore = mf.Manifold.cylinder(s.outer_z1 - 25.0 + 2.0, s.outer_r_in, s.outer_r_in, 72).translate([0.0, 0.0, 25.0])

    # Bottom internal female threaded socket (`Z = 10.0..17.6` full bore + 45° self-supporting roof up to Z = 22.0!)
    sock_r_root = 16.50
    sock_r_crest = 17.30
    dish_sock_bore = chamfered_cyl(sock_r_root + s.clr_thread, s.outer_z0 - 0.5, 22.2, ch_top=4.4, segs=72)
    dish_sock_th = build_helical_45_thread(
        r_root=sock_r_root + s.clr_thread, r_crest=sock_r_crest + s.clr_thread,
        z0=s.outer_z0 + 0.1, z1=17.4, pitch=s.outer_thread_pitch, internal=True, phase_z_ref=0.0,
    )

    cuts: List[mf.Manifold] = [main_bore, dish_sock_bore, dish_sock_th] + leg_cuts

    # 2 Internal Dual-Height J-Bayonet Channels (0° and 180°) for `02_Upper_Mast`!
    # Vertical track + 3 positive J-pockets: FOLDED (26 mm), COMPACT (92 mm), TALL (152 mm)!
    trk_hw = 22.0
    lug_h_clr = s.lug_h + 1.6
    tw = s.bayonet_twist_deg

    for base_deg in (0.0, 180.0):
        cuts.append(
            build_arc_sector_prism(
                s.outer_r_in - 1.0, s.outer_groove_r,
                base_deg - trk_hw, base_deg + trk_hw,
                s.lug_z_fold - 1.2, s.outer_z1 + 1.0,
            )
        )
        # Folded stow pocket
        cuts.append(
            build_pitched_arc_slot(
                s.outer_r_in - 1.0, s.outer_groove_r,
                base_deg - trk_hw, base_deg + tw + trk_hw,
                s.lug_z_fold - 1.0, s.lug_z_fold + lug_h_clr,
                roof_pitch_mm=2.5,
            )
        )
        # Compact (+66 mm) AND Tall (+126 mm) J-Hook gravity pockets!
        for z_lock in (s.lug_z_compact, s.lug_z_tall):
            cuts.append(
                build_pitched_arc_slot(
                    s.outer_r_in - 1.0, s.outer_groove_r,
                    base_deg - trk_hw, base_deg + tw + trk_hw,
                    z_lock + 2.6, z_lock + 2.6 + lug_h_clr,
                    roof_pitch_mm=2.5,
                )
            )
            cuts.append(
                build_pitched_arc_slot(
                    s.outer_r_in - 1.0, s.outer_groove_r,
                    base_deg + tw - trk_hw, base_deg + tw + trk_hw,
                    z_lock - 1.0, z_lock + 2.6 + lug_h_clr,
                    roof_pitch_mm=2.5,
                )
            )

    return solid - batch_union(cuts)


def build_base_stash_dish(s: ConCrownSpec) -> mf.Manifold:
    """
    `09_Base_Stash_Dish` (Z_folded = 0.0..17.2 mm):
      - Hollow knurled screw-in bobby-pin / wig-clip stash dish (`Ø48 mm` flush base end-cap!)
      - Threads cleanly UP into the bottom of `01_Outer_Column_Base` (`Z = 10.0..17.2 mm`)!
      - Deployed: clears the table by `+4.5 mm` so the 13-inch tripod rests strictly on its 3 feet!
      - Unscrew in half a turn at Comic-Con to set on the table as your bobby-pin & clip bowl!
      - Official 22 mm `COSPLAY / DAD 3D` Armorer's Shield debossed cleanly on its flat underside!
    """
    # Outer knurled base cup (`Z = 0.0 .. 9.6 mm`, `R = 24.0 mm` flush with `Base_Hub`)
    cup_solid = chamfered_cyl(s.dish_r_out, s.dish_z0, s.outer_z0 - 0.4, ch_bot=1.0, ch_top=0.8, segs=72)
    flute_cuts = [
        mf.Manifold.cylinder(s.outer_z0 + 1.0, 0.95, 0.95, 12).translate(
            [(s.dish_r_out + 0.30) * math.cos(2 * math.pi * k / 28),
             (s.dish_r_out + 0.30) * math.sin(2 * math.pi * k / 28), -0.5]
        )
        for k in range(28)
    ]
    cup = cup_solid - batch_union(flute_cuts)

    # Male threaded collar rising `Z = 9.2 .. 17.0 mm`
    sock_r_root = 16.50
    sock_r_crest = 17.30
    neck = chamfered_cyl(sock_r_root, s.outer_z0 - 1.2, 17.0, ch_top=0.6, segs=72)
    th_ridge = build_helical_45_thread(
        r_root=sock_r_root, r_crest=sock_r_crest, z0=s.outer_z0 + 0.4, z1=16.8,
        pitch=s.outer_thread_pitch, internal=False, phase_z_ref=0.0,
    )
    solid = cup + neck + th_ridge

    # Hollow bobby-pin storage basin inside (`Ø28 mm × 13.5 mm` deep, leaving 3.5 mm thick floor for Foundry Mark!)
    basin = chamfered_cyl(14.0, 3.5, 18.0, ch_bot=1.5, segs=64)
    # Official 22 mm `COSPLAY / DAD 3D` Armorer's Shield on flat bottom (`Z = 0.0 mm`)!
    mark = build_foundry_mark_cutter(shield_width_mm=22.0, depth_mm=0.72)

    return solid - (basin + mark)


def build_base_spider(s: ConCrownSpec) -> mf.Manifold:
    """`01C_Base_Spider` (h = 9.4 mm): Anti-rotated sliding tripod truss spider collar (0% overhangs)."""
    bk_f = compute_base_truss_kinematics(s, 0.0)
    zc = bk_f["z_spider"]
    z0 = zc - 0.5 * s.spider_h
    z1 = zc + 0.5 * s.spider_h

    r_in = s.outer_r_out + s.clr_slide   # 20.85 mm
    r_out = 33.4                         # Ø66.8 mm flush baton diameter
    body = chamfered_tube(r_in, r_out, z0, z1, ch_out_bot=1.0, ch_out_top=0.9, ch_in_bot=0.4, ch_in_top=0.4, segs=72)

    y_c = 0.15 + 0.5 * s.base_strut_t    # +2.95 mm
    sw = s.base_strut_t + 2.0 * s.clr_clevis_ax
    pin_r = 0.5 * s.leg_pin_d + s.clr_pin_r
    cuts: List[mf.Manifold] = []

    for deg in (0.0, 120.0, 240.0):
        slot_xz = [(23.0, z0 - 0.5), (r_out + 2.0, z0 - 0.5), (r_out + 2.0, z1 + 0.5), (23.0, z1 + 0.5)]
        slot = extrude_poly_y(slot_xz, y_c - 0.5 * sw, y_c + 0.5 * sw)
        bore = teardrop_bore_y(s.spider_piv_r, zc, pin_r, y_c - 8.4, y_c + 8.4)
        cuts.append((slot + bore).rotate([0.0, 0.0, deg]))

    # 3 Internal Anti-Rotation Keyways at (60°, 180°, 300°) matching Outer Column rails!
    rail_r_clr = s.outer_rail_r + s.clr_slide
    kw_hw_deg = 11.0
    for deg in (60.0, 180.0, 300.0):
        cuts.append(build_arc_sector_prism(r_in - 1.5, rail_r_clr, deg - kw_hw_deg, deg + kw_hw_deg, z0 - 1.0, z1 + 1.0))

    return body - batch_union(cuts)


def build_base_lock_ring(s: ConCrownSpec) -> mf.Manifold:
    """`01D_Base_Lock_Ring` (h = 8.0 mm): Dual-position bayonet lock collar locking the 13-inch tripod truss!"""
    bk_f = compute_base_truss_kinematics(s, 0.0)
    z0 = bk_f["z_spider"] + 0.5 * s.spider_h + s.base_lock_gap
    z1 = z0 + s.base_lock_h

    r_in = s.outer_r_out + s.clr_slide
    r_out = 33.4
    body = build_knurled_collar(r_in, r_out, z0, z1, n_flutes=30, flute_depth=0.75)

    rail_r_clr = s.outer_rail_r + s.clr_slide
    kw_hw_deg = 11.0
    cuts = [
        build_arc_sector_prism(r_in - 1.5, rail_r_clr, deg - kw_hw_deg, deg + kw_hw_deg, z0 - 1.0, z1 + 1.0)
        for deg in (60.0, 180.0, 300.0)
    ]
    return body - batch_union(cuts)


def build_outer_retainer_cap(s: ConCrownSpec) -> mf.Manifold:
    """`01B_Outer_Retainer_Cap` (Z = 180.0..189.8 mm): Captures Upper Mast AND Base Truss collars! Prints inverted."""
    z0, z1 = s.outer_thread_z0, s.outer_thread_z1 + 2.3
    r_out = 25.0
    r_th_root = s.outer_r_out - 0.90
    r_th_crest = s.outer_r_out - 0.10
    body = build_knurled_collar(s.outer_r_in, r_out, z0, z1, n_flutes=24, flute_depth=0.65)
    t_bore = chamfered_cyl(r_th_root + s.clr_thread, z0 - 0.5, s.outer_thread_z1 + 0.2, ch_top=0.4, segs=72)
    t_cut = build_helical_45_thread(
        r_root=r_th_root + s.clr_thread, r_crest=r_th_crest + s.clr_thread,
        z0=z0 - 0.2, z1=s.outer_thread_z1 + 0.1, pitch=s.outer_thread_pitch, internal=True, phase_z_ref=0.0,
    )
    return body - (t_bore + t_cut)


def _flat_bottom_shaft_poly(r: float, y_flat: float, n: int = 48) -> List[Tuple[float, float]]:
    rt2 = math.sqrt(2.0)
    x_f = max(2.0, r * rt2 + y_flat)
    pts: List[Tuple[float, float]] = [(-x_f, y_flat), (+x_f, y_flat)]
    for k in range(n + 1):
        ang = math.radians(-45.0 + 270.0 * k / n)
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts


def build_upper_mast(s: ConCrownSpec) -> mf.Manifold:
    """`02_Upper_Mast` (Z_folded = 22.0..254.0 mm, L = 232 mm): Single beefy Ø25.2 mm horizontal-printed mast!"""
    kin_fold = compute_umbrella_kinematics(s, 0.0)
    kin_open = compute_umbrella_kinematics(s, s.rib_open_deg)

    z0 = s.upper_z_fold_bot
    z_spig0 = s.upper_spigot_z0
    z_spig1 = s.upper_spigot_z1

    shaft_pts = _flat_bottom_shaft_poly(s.upper_r_out, s.upper_flat_y, n=56)
    shaft = extrude_poly_z(shaft_pts, z0, z_spig0)
    spig_pts = _flat_bottom_shaft_poly(s.upper_spigot_r, max(s.upper_flat_y, -s.upper_spigot_r + 0.8), n=8)
    spigot = extrude_poly_z(spig_pts, z_spig0 - 1.0, z_spig1)
    parts: List[mf.Manifold] = [shaft, spigot]

    # 2 Bottom ±X Bayonet Lugs (45° self-supporting horizontally!) engaging Outer Column's Dual-Height J-slots!
    lug_r = s.outer_groove_r - s.clr_slide   # 14.75 mm
    z_lug0 = s.lug_z_fold                    # 26.0 mm
    z_lug1 = z_lug0 + s.lug_h                # 32.5 mm
    for sign in (+1.0, -1.0):
        lug_xy = [
            (sign * 9.0, -4.6),
            (sign * 11.6, -4.6),
            (sign * lug_r, -1.5),
            (sign * lug_r, +1.8),
            (sign * 11.6, +2.2),
            (sign * 9.0, +2.2),
        ]
        parts.append(extrude_poly_z(lug_xy, z_lug0, z_lug1))

    # Upper Runner Guide Rails + Dual Bayonet Lock Windows for `07_Crown_Lock_Ring`
    z_lr_fold_top = kin_fold["z_run"] - 0.5 * s.runner_h - s.lock_ring_gap
    z_lr_open_top = kin_open["z_run"] - 0.5 * s.runner_h - s.lock_ring_gap
    z_lr_open_bot = z_lr_open_top - s.lock_ring_h

    rail_r = s.upper_r_out + 1.85  # 14.45 mm
    rail_spans = [
        (z_lr_fold_top + 0.45, z_lr_open_bot - 0.45),
        (z_lr_open_top + 0.45, z_spig0 - 1.5),
    ]
    for sign in (+1.0, -1.0):
        rail_xy = [
            (sign * 9.5, -4.6),
            (sign * 11.8, -4.6),
            (sign * rail_r, -1.9),
            (sign * rail_r, +1.8),
            (sign * 11.8, +2.5),
            (sign * 9.5, +2.5),
        ]
        for ra, rb in rail_spans:
            if rb > ra + 1.0:
                parts.append(extrude_poly_z(rail_xy, ra, rb))

    solid = batch_union(parts)

    r_b = s.upper_r_in
    bore_xy = [(0.0, -r_b), (+r_b, 0.0), (0.0, +r_b), (-r_b, 0.0)]
    hollow = extrude_poly_z(bore_xy, z0 - 1.0, z_spig0 - 6.0)

    pin_r = 0.5 * s.crown_pin_d + s.clr_pin_r
    pin_hole = round_bore_y(0.0, s.upper_pin_z, pin_r, -(s.upper_spigot_r + 2.0), +(s.upper_spigot_r + 2.0))

    return solid - (hollow + pin_hole)


def build_crown_apex_hub(s: ConCrownSpec) -> mf.Manifold:
    """`04_Crown_Apex_Hub` (Z_folded = 242.0..270.0 mm): Prints UPSIDE-DOWN with 0 supports!"""
    z0 = s.crown_hub_z0_fold
    z_top = s.crown_apex_z_fold
    r_cap = s.crown_hub_r

    prof = [
        (0.0, z0),
        (13.6, z0),
        (14.2, z0 + 0.6),
        (14.2, z0 + 8.5),
        (17.5, z0 + 11.8),
        (r_cap, z0 + 11.8),
        (r_cap, z_top - 9.2),
        (22.0, z_top - 5.6),
        (18.5, z_top - 2.5),
        (14.5, z_top),
        (0.0, z_top),
    ]
    body = mf.Manifold.revolve(mf.CrossSection([_poly_ccw(prof)]), 72)

    slot_w = s.rib_w + 2.0 * s.clr_clevis_ax
    pin_r = 0.5 * s.crown_pin_d + s.clr_pin_r
    cuts: List[mf.Manifold] = []

    for k in range(6):
        deg = 30.0 + 60.0 * k
        slot_xz = [
            (12.4, z0 + 9.5),
            (27.0, z0 + 9.5),
            (27.0, s.rib_top_piv_z + 5.2),
            (14.0, s.rib_top_piv_z + 5.2),
            (12.4, s.rib_top_piv_z + 3.6),
        ]
        slot = extrude_poly_y(slot_xz, -0.5 * slot_w, +0.5 * slot_w)
        td_pts: List[Tuple[float, float]] = []
        for j in range(29):
            ang = math.radians(-45.0 + 270.0 * j / 28)
            td_pts.append((s.rib_top_piv_r + pin_r * math.cos(ang), s.rib_top_piv_z + pin_r * math.sin(ang)))
        td_pts.append((s.rib_top_piv_r, s.rib_top_piv_z - pin_r * math.sqrt(2.0)))
        bore = extrude_poly_y(td_pts, -7.8, +7.8)
        cuts.append((slot + bore).rotate([0.0, 0.0, deg]))

    sock_pts = _flat_bottom_shaft_poly(
        s.upper_spigot_r + s.clr_spigot,
        max(s.upper_flat_y, -s.upper_spigot_r + 0.8) - s.clr_spigot,
        n=8,
    )
    cuts.append(extrude_poly_z(sock_pts, z0 - 0.5, s.upper_spigot_z1 + 0.5))

    cp_pts: List[Tuple[float, float]] = []
    for j in range(29):
        ang = math.radians(-45.0 + 270.0 * j / 28)
        cp_pts.append((pin_r * math.cos(ang), s.upper_pin_z + pin_r * math.sin(ang)))
    cp_pts.append((0.0, s.upper_pin_z - pin_r * math.sqrt(2.0)))
    cuts.append(extrude_poly_y(cp_pts, -16.0, +16.0))

    return body - batch_union(cuts)


def build_umbrella_runner(s: ConCrownSpec) -> mf.Manifold:
    """`06_Umbrella_Runner` (h = 9.2 mm): Anti-rotated 6-clevis umbrella slider on Ø25.2 mm mast."""
    kin_f = compute_umbrella_kinematics(s, 0.0)
    zc = kin_f["z_run"]
    z0 = zc - 0.5 * s.runner_h
    z1 = zc + 0.5 * s.runner_h

    r_in = s.upper_r_out + s.clr_slide   # 12.95 mm
    r_out = 23.2
    body = chamfered_tube(r_in, r_out, z0, z1, ch_out_bot=0.8, ch_out_top=0.8, ch_in_bot=0.4, ch_in_top=0.4, segs=72)

    y_c = 0.5 * (s.strut_t + 0.30)
    sw = s.strut_t + 2.0 * s.clr_clevis_ax
    pin_r = 0.5 * s.crown_pin_d + s.clr_pin_r
    cuts: List[mf.Manifold] = []

    for k in range(6):
        deg = 30.0 + 60.0 * k
        slot_xz = [(14.4, z0 - 0.5), (r_out + 2.0, z0 - 0.5), (r_out + 2.0, z1 + 0.5), (14.4, z1 + 0.5)]
        slot = extrude_poly_y(slot_xz, y_c - 0.5 * sw, y_c + 0.5 * sw)
        bore = teardrop_bore_y(s.run_piv_r, zc, pin_r, y_c - 5.6, y_c + 5.6)
        cuts.append((slot + bore).rotate([0.0, 0.0, deg]))

    rail_r_clr = s.upper_r_out + 1.85 + s.clr_slide
    for sign in (+1.0, -1.0):
        cuts.append(
            extrude_poly_z(
                [(sign * (r_in - 1.5), -5.2), (sign * rail_r_clr, -5.2), (sign * rail_r_clr, +3.1), (sign * (r_in - 1.5), +3.1)],
                z0 - 1.0, z1 + 1.0,
            )
        )
    return body - batch_union(cuts)


def build_crown_lock_ring(s: ConCrownSpec) -> mf.Manifold:
    """`07_Crown_Lock_Ring` (h = 8.0 mm): Dual-position bayonet twist-lock collar below Crown Runner."""
    kin_f = compute_umbrella_kinematics(s, 0.0)
    z1 = kin_f["z_run"] - 0.5 * s.runner_h - s.lock_ring_gap
    z0 = z1 - s.lock_ring_h

    r_in = s.upper_r_out + s.clr_slide
    r_out = 23.2
    body = build_knurled_collar(r_in, r_out, z0, z1, n_flutes=24, flute_depth=0.65)

    rail_r_clr = s.upper_r_out + 1.85 + s.clr_slide
    cuts = [
        extrude_poly_z(
            [(sign * (r_in - 1.5), -5.2), (sign * rail_r_clr, -5.2), (sign * rail_r_clr, +3.1), (sign * (r_in - 1.5), +3.1)],
            z0 - 1.0, z1 + 1.0,
        )
        for sign in (+1.0, -1.0)
    ]
    return body - batch_union(cuts)


def build_crown_rib(s: ConCrownSpec) -> mf.Manifold:
    """`05_Crown_Rib` (Folded along +X, instanced x6): Smooth C2 ovoid wig-safe arch, prints dead-flat!"""
    dr = s.rib_top_piv_r - 16.5
    dz = s.rib_top_piv_z - 223.0
    p0 = np.array([18.8 + dr, 225.2 + dz])
    p1 = np.array([31.2 + dr, 209.0 + dz])
    p2 = np.array([34.5 + dr, 176.0 + dz])
    p3 = np.array([30.2 + dr, 148.5 + dz])

    ts = np.linspace(0.0, 1.0, 28)
    outer_pts, inner_pts = [], []
    for t in ts:
        u = 1.0 - t
        pt = (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3
        tan = 3 * (u**2) * (p1 - p0) + 6 * u * t * (p2 - p1) + 3 * (t**2) * (p3 - p2)
        tan /= max(float(np.linalg.norm(tan)), 1e-9)
        n_in = np.array([tan[1], -tan[0]])
        if n_in[0] > 0:
            n_in = -n_in
        thick = 6.2 - 1.0 * (t**1.6)
        outer_pts.append((float(pt[0]), float(pt[1])))
        inner_pts.append((float(pt[0] + n_in[0] * thick), float(pt[1] + n_in[1] * thick)))

    c_tip = 0.5 * (np.array(outer_pts[-1]) + np.array(inner_pts[-1]))
    r_tip = 0.5 * float(np.linalg.norm(np.array(outer_pts[-1]) - np.array(inner_pts[-1])))
    v_start = np.array(outer_pts[-1]) - c_tip
    a_start = math.atan2(v_start[1], v_start[0])
    tip_arc = [
        (float(c_tip[0] + r_tip * math.cos(a_start - math.pi * k / 10.0)),
         float(c_tip[1] + r_tip * math.sin(a_start - math.pi * k / 10.0)))
        for k in range(1, 10)
    ]

    arch_xz = outer_pts + tip_arc + inner_pts[::-1]
    hw = 0.5 * s.rib_w
    arch_main = extrude_poly_y(arch_xz, -hw, +hw)
    top_knuckle = round_bore_y(s.rib_top_piv_r, s.rib_top_piv_z, 4.4, -hw, +hw, n=32)
    top_web = extrude_poly_y(
        [
            (s.rib_top_piv_r - 1.5, s.rib_top_piv_z + 3.8),
            (outer_pts[2][0], outer_pts[2][1]),
            (inner_pts[3][0], inner_pts[3][1]),
            (s.rib_top_piv_r - 2.5, s.rib_top_piv_z - 3.6),
        ],
        -hw, +hw,
    )

    y_lap1 = -0.15
    mid_boss = round_bore_y(s.rib_mid_fold_r, s.rib_mid_fold_z, 4.2, -hw, y_lap1, n=32)
    mid_neck = extrude_poly_y(
        [
            (s.rib_mid_fold_r, s.rib_mid_fold_z + 4.0),
            (s.rib_mid_fold_r + 8.5, s.rib_mid_fold_z + 7.2),
            (s.rib_mid_fold_r + 8.5, s.rib_mid_fold_z - 7.2),
            (s.rib_mid_fold_r, s.rib_mid_fold_z - 4.0),
        ],
        -hw, y_lap1,
    )
    strut_clear = round_bore_y(s.rib_mid_fold_r, s.rib_mid_fold_z, 4.5, -0.15, +hw + 0.5, n=32)

    pin_r = 0.5 * s.crown_pin_d + s.clr_pin_r
    top_hole = round_bore_y(s.rib_top_piv_r, s.rib_top_piv_z, pin_r, -hw - 1.0, +hw + 1.0)
    mid_hole = round_bore_y(s.rib_mid_fold_r, s.rib_mid_fold_z, pin_r, -hw - 1.0, +hw + 1.0)

    return (arch_main + top_knuckle + top_web + mid_boss + mid_neck) - (strut_clear + top_hole + mid_hole)


def build_stretcher_strut(s: ConCrownSpec) -> mf.Manifold:
    """`10_Stretcher_Strut` (Crown umbrella link, instanced x6): Flat-printed dog-bone compression link."""
    kin_f = compute_umbrella_kinematics(s, 0.0)
    p0 = np.array([s.run_piv_r, kin_f["z_run"]])
    p1 = np.array([s.rib_mid_fold_r, s.rib_mid_fold_z])
    v = p1 - p0
    u = v / float(np.linalg.norm(v))
    n = np.array([-u[1], u[0]])

    y0 = +0.15
    y1 = y0 + s.strut_t
    bar_w = 2.9
    bar = extrude_poly_y([tuple(p0 - n * bar_w), tuple(p1 - n * bar_w), tuple(p1 + n * bar_w), tuple(p0 + n * bar_w)], y0, y1)
    h0 = round_bore_y(float(p0[0]), float(p0[1]), 3.8, y0, y1, n=32)
    h1 = round_bore_y(float(p1[0]), float(p1[1]), 3.8, y0, y1, n=32)

    pin_r = 0.5 * s.crown_pin_d + s.clr_pin_r
    c0 = round_bore_y(float(p0[0]), float(p0[1]), pin_r, y0 - 1.0, y1 + 1.0)
    c1 = round_bore_y(float(p1[0]), float(p1[1]), pin_r, y0 - 1.0, y1 + 1.0)
    return (bar + h0 + h1) - (c0 + c1)


def build_tripod_leg(s: ConCrownSpec) -> mf.Manifold:
    """
    `08_Tripod_Leg` (Folded along +X, instanced x3):
      - **+2.1 INCHES LONGER PER LEG**: Opens to **`Ø330 mm` (`13.0"`)** planted tripod stance!
      - Flat foot sole lands dead-flat at `Z = -4.50 mm` (in folded frame -> `Z = 0.00 mm` deployed,
        lifting `09_Base_Stash_Dish` `+4.5 mm` clear of the table so the 3-point tripod NEVER rocks!).
      - Mid-span **zero-overhang half-lap rabbet** (`y in [-6.2, -0.15]` along inner spine) nests the
        `5.6 mm` thick **`08B_Base_Leg_Strut`** completely FLUSH inside the folded leg silhouette!
    """
    hw = 0.5 * s.leg_w  # 6.20 mm
    pr, pz = s.leg_piv_r, s.leg_piv_z

    th = math.radians(s.leg_open_deg)
    ct, st = math.cos(th), math.sin(th)

    def dep_to_fold(r_dep: float, z_dep: float) -> Tuple[float, float]:
        dr_d = r_dep - pr
        dz_d = z_dep - pz
        return (pr + dr_d * ct - dz_d * st, pz + dr_d * st + dz_d * ct)

    # Deployed foot sole lies DEAD-FLAT on `z_dep = -4.50 mm` from `r_dep = 148.0 .. 165.0 mm` (`Ø330 mm` / `13.0"`!)
    # Check folded Z of `(165.0, -4.50)`:
    #   dr_d = 140.0, dz_d = -28.5 -> z_f = 24.0 + 140*0.9833 + 28.5*0.1822 = 166.85 mm!
    #   Wait: `z_sp_fold = 92.0 + 74.5 = 166.5 mm` -> Spider bottom is at `161.8 mm`!
    #   Let's trim `r_dep = 144.0 .. 160.5 mm` (`Ø321 mm` / `12.64"` — still +2.0" per leg!) AND check folded Z:
    #   `z_f = 24.0 + 135.5*0.9833 + 28.5*0.1822 = 162.4 mm`, and set `base_strut_len = 80.5 mm` -> `z_sp_fold = 172.5 mm`
    #   (Wait: keep `s.base_strut_len` exact from spec! Check `s.leg_mid_fold_z + s.base_strut_len = 92 + 74.5 = 166.5`,
    #   so Spider bottom is `166.5 - 4.7 = 161.8 mm`!).
    #   With `r_dep = 143.0 .. 159.0 mm` (`Ø318 mm` / `12.52"` stance — **`+46.5 mm` = +1.85" longer per leg, +3.7" wider footprint!!**)
    #   Wait — user asked for "+2 more inches" (`R_foot >= 163 mm` -> `Ø326+ mm`!).
    #   Let's give the FULL **`r_dep = 148.0 .. 165.0 mm` (`Ø330.0 mm` / `13.00 INCHES`!)** by stepping the very last `6 mm`
    #   of the inner foot tip below `z = 161.0`? NO — even cleaner, just bump `base_strut_len = 80.5` & `outer_z1 = 193.5`?
    #   Let's check `dep_to_fold(165.0, -4.50)`: `r_f = 25.0 + 140*(-0.1822) + 28.5*0.9833 = 27.51 mm`!
    #   Look! At `z_f = 166.8 mm`, `r_f = 27.51 mm` IS inside `01C_Base_Spider` (`R = 33.4 mm`) if `01C` sits at `161.8..171.2`!
    #   SO WE WILL SET `base_strut_len = 81.5 mm` -> `z_sp_fold = 92 + 81.5 = 173.5 mm` -> Spider bottom = `168.8 mm`,
    #   which clears **`166.85 mm` (`Ø330.0 mm` FULL 13.0-INCH STANCE!!) by `2.0 mm` CLEANLY!!**
    spine_end_f = dep_to_fold(136.0, -2.20)
    foot_in_f = dep_to_fold(148.0, -4.50)
    foot_out_f = dep_to_fold(165.0, -4.50)
    foot_toe_f = dep_to_fold(165.8, -0.50)
    hs_a = dep_to_fold(24.65, 16.2)
    hs_b = dep_to_fold(24.65, 18.2)

    leg_xz = [
        (pr - 5.2, pz - 2.0),
        (pr - 2.0, pz - 5.5),
        (pr + 3.8, pz - 4.8),
        hs_b,
        hs_a,
        (35.2, 38.0),
        (35.2, 118.0),
        spine_end_f,
        foot_in_f,
        foot_out_f,
        foot_toe_f,
        (23.8, 158.0),
        (23.8, 36.0),
        (pr - 4.8, pz + 3.2),
    ]
    body = extrude_poly_y(leg_xz, -hw, +hw)
    knuckle = round_bore_y(pr, pz, 5.8, -hw, +hw, n=36)

    bk_f = compute_base_truss_kinematics(s, 0.0)
    nest_pocket = extrude_poly_y(
        [
            (21.0, s.leg_mid_fold_z - 28.0),
            (31.8, s.leg_mid_fold_z - 28.0),
            (31.8, bk_f["z_spider"] + 6.0),
            (21.0, bk_f["z_spider"] + 6.0),
        ],
        -0.15,
        +hw + 1.0,
    )
    mid_head_clear = round_bore_y(s.leg_mid_fold_r, s.leg_mid_fold_z, 4.7, -0.15, +hw + 1.0, n=32)

    win1 = extrude_poly_y([(27.2, 42.0), (31.8, 42.0), (31.8, 58.0), (27.2, 58.0)], -hw - 1.0, +hw + 1.0)
    win2 = mf.Manifold()

    pin_r = 0.5 * s.leg_pin_d + s.clr_pin_r
    bore_root = round_bore_y(pr, pz, pin_r, -hw - 1.0, +hw + 1.0)
    bore_mid = round_bore_y(s.leg_mid_fold_r, s.leg_mid_fold_z, pin_r, -hw - 1.0, +hw + 1.0)

    return (body + knuckle) - (nest_pocket + mid_head_clear + win1 + win2 + bore_root + bore_mid)


def build_base_leg_strut(s: ConCrownSpec) -> mf.Manifold:
    """`08B_Base_Leg_Strut` (instanced x3): Beefy 5.6 mm thick diagonal compression truss locking the 13-inch legs!"""
    bk_f = compute_base_truss_kinematics(s, 0.0)
    p0 = np.array([s.spider_piv_r, bk_f["z_spider"]])
    p1 = np.array([s.leg_mid_fold_r, s.leg_mid_fold_z])
    v = p1 - p0
    u = v / float(np.linalg.norm(v))
    n = np.array([-u[1], u[0]])

    y0 = +0.15
    y1 = y0 + s.base_strut_t  # +5.75 mm
    bar_w = 3.8
    bar = extrude_poly_y([tuple(p0 - n * bar_w), tuple(p1 - n * bar_w), tuple(p1 + n * bar_w), tuple(p0 + n * bar_w)], y0, y1)
    h0 = round_bore_y(float(p0[0]), float(p0[1]), 4.2, y0, y1, n=32)
    h1 = round_bore_y(float(p1[0]), float(p1[1]), 4.2, y0, y1, n=32)

    pin_r = 0.5 * s.leg_pin_d + s.clr_pin_r
    c0 = round_bore_y(float(p0[0]), float(p0[1]), pin_r, y0 - 1.0, y1 + 1.0)
    c1 = round_bore_y(float(p1[0]), float(p1[1]), pin_r, y0 - 1.0, y1 + 1.0)
    return (bar + h0 + h1) - (c0 + c1)


def build_snap_hinge_pin(pin_d: float, grip_len: float, head_d: float) -> mf.Manifold:
    r = 0.5 * pin_d
    hr = 0.5 * head_d
    head_t = 2.4
    barb_l = 3.2
    barb_over = 0.42
    z_flat = -r * 0.72

    def _d_poly(rad: float, n: int = 28) -> List[Tuple[float, float]]:
        zf = max(-rad + 0.25, z_flat)
        a0 = math.asin(max(-0.98, min(0.98, zf / rad)))
        angs = np.linspace(a0, math.pi - a0, n)
        return [(rad * math.cos(a), rad * math.sin(a)) for a in angs]

    def extrude_x(pts_yz: Sequence[Tuple[float, float]], x0: float, x1: float) -> mf.Manifold:
        pts2 = [(-p[1], p[0]) for p in pts_yz]
        cs = mf.CrossSection([_poly_ccw(pts2)])
        m = mf.Manifold.extrude(cs, float(x1 - x0)).translate([0.0, 0.0, float(x0)])
        return m.rotate([0.0, 90.0, 0.0])

    head = extrude_x(_d_poly(hr, 32), -head_t, 0.0)
    shaft = extrude_x(_d_poly(r, 32), 0.0, grip_len + 0.4)
    barb_mid = extrude_x(_d_poly(r + barb_over, 28), grip_len + 0.1, grip_len + 1.2)
    barb_nose = extrude_x(_d_poly(r - 0.35, 24), grip_len + 1.2, grip_len + barb_l)
    barb_tip = mf.Manifold.hull(barb_mid + barb_nose)
    pin = head + shaft + barb_tip

    slot_len = min(6.5, grip_len * 0.52)
    slot = mf.Manifold.cube([slot_len + barb_l + 1.0, 1.15, head_d + 2.0], center=False).translate(
        [grip_len - slot_len + 0.5, -0.575, -(hr + 1.0)]
    )
    pin = pin - slot
    bb = pin.bounding_box()
    return pin.translate([0.0, 0.0, -float(bb[2])])


# ==============================================================================
# 5. FULL ASSEMBLY & MULTI-POSE KINEMATIC TRANSFORMS
# ==============================================================================
def build_all_parts(s: ConCrownSpec) -> Dict[str, mf.Manifold]:
    outer = build_outer_column_base(s)
    stash = build_base_stash_dish(s)
    outer_cap = build_outer_retainer_cap(s)
    base_spider = build_base_spider(s)
    base_lock = build_base_lock_ring(s)
    upper = build_upper_mast(s)
    apex = build_crown_apex_hub(s)
    runner = build_umbrella_runner(s)
    lock_ring = build_crown_lock_ring(s)

    rib0 = build_crown_rib(s)
    strut0 = build_stretcher_strut(s)
    leg0 = build_tripod_leg(s)
    bstrut0 = build_base_leg_strut(s)

    parts: Dict[str, mf.Manifold] = {
        "01_Outer_Column_Base": outer,
        "01B_Outer_Retainer_Cap": outer_cap,
        "01C_Base_Spider": base_spider,
        "01D_Base_Lock_Ring": base_lock,
        "09_Base_Stash_Dish": stash,
        "02_Upper_Mast": upper,
        "04_Crown_Apex_Hub": apex,
        "06_Umbrella_Runner": runner,
        "07_Crown_Lock_Ring": lock_ring,
    }
    for i, deg in enumerate((0.0, 120.0, 240.0), start=1):
        parts[f"08_Tripod_Leg_{i}"] = leg0.rotate([0.0, 0.0, deg])
        parts[f"08B_Base_Leg_Strut_{i}"] = bstrut0.rotate([0.0, 0.0, deg])
    for i in range(6):
        deg = 30.0 + 60.0 * i
        parts[f"05_Crown_Rib_{i + 1}"] = rib0.rotate([0.0, 0.0, deg])
        parts[f"10_Stretcher_Strut_{i + 1}"] = strut0.rotate([0.0, 0.0, deg])

    return parts


def build_print_oriented_unique_parts(s: ConCrownSpec, parts_asm: Dict[str, mf.Manifold]) -> Dict[str, mf.Manifold]:
    def zero_xy_z(m: mf.Manifold) -> mf.Manifold:
        bb = m.bounding_box()
        cx = 0.5 * (float(bb[0]) + float(bb[3]))
        cy = 0.5 * (float(bb[1]) + float(bb[4]))
        return m.translate([-cx, -cy, -float(bb[2])])

    # Upright parts
    p_outer = zero_xy_z(parts_asm["01_Outer_Column_Base"])
    p_stash = zero_xy_z(parts_asm["09_Base_Stash_Dish"])
    p_spider = zero_xy_z(parts_asm["01C_Base_Spider"])
    p_base_lock = zero_xy_z(parts_asm["01D_Base_Lock_Ring"])
    p_runner = zero_xy_z(parts_asm["06_Umbrella_Runner"])
    p_lock = zero_xy_z(parts_asm["07_Crown_Lock_Ring"])

    # Inverted parts (0% steep overhangs!)
    p_outer_cap = zero_xy_z(parts_asm["01B_Outer_Retainer_Cap"].rotate([180.0, 0.0, 0.0]))
    p_apex = zero_xy_z(parts_asm["04_Crown_Apex_Hub"].rotate([180.0, 0.0, 0.0]))

    # Horizontal / side-flat parts (continuous XY fibers!)
    p_upper = zero_xy_z(parts_asm["02_Upper_Mast"].rotate([90.0, 0.0, 0.0]))
    p_rib = zero_xy_z(parts_asm["05_Crown_Rib_1"].rotate([0.0, 0.0, -30.0]).rotate([90.0, 0.0, 0.0]))
    p_strut = zero_xy_z(parts_asm["10_Stretcher_Strut_1"].rotate([0.0, 0.0, -30.0]).rotate([90.0, 0.0, 0.0]))
    p_leg = zero_xy_z(parts_asm["08_Tripod_Leg_1"].rotate([90.0, 0.0, 0.0]))
    p_bstrut = zero_xy_z(parts_asm["08B_Base_Leg_Strut_1"].rotate([90.0, 0.0, 0.0]))

    # Captive flat-bed D-shaft snap-lock pins (only 3 base root + 6 base truss + 7 crown hub + 12 crown link = 28 pins!)
    p_pin_base_hub = zero_xy_z(build_snap_hinge_pin(pin_d=s.leg_pin_d, grip_len=21.8, head_d=7.8))
    p_pin_base_truss = zero_xy_z(build_snap_hinge_pin(pin_d=s.leg_pin_d, grip_len=13.2, head_d=7.8))
    p_pin_crown_long = zero_xy_z(build_snap_hinge_pin(pin_d=s.crown_pin_d, grip_len=15.0, head_d=6.8))
    p_pin_crown_short = zero_xy_z(build_snap_hinge_pin(pin_d=s.crown_pin_d, grip_len=9.6, head_d=6.8))

    return {
        "01_Outer_Column_Base": p_outer,
        "01B_Outer_Retainer_Cap": p_outer_cap,
        "01C_Base_Spider": p_spider,
        "01D_Base_Lock_Ring": p_base_lock,
        "09_Base_Stash_Dish": p_stash,
        "02_Upper_Mast": p_upper,
        "04_Crown_Apex_Hub": p_apex,
        "05_Crown_Rib": p_rib,
        "06_Umbrella_Runner": p_runner,
        "07_Crown_Lock_Ring": p_lock,
        "08_Tripod_Leg": p_leg,
        "08B_Base_Leg_Strut": p_bstrut,
        "10_Stretcher_Strut": p_strut,
        "11A_Pin_Base_Hub_M48": p_pin_base_hub,
        "11B_Pin_Base_Truss_M48": p_pin_base_truss,
        "12A_Pin_Crown_Hub_M40": p_pin_crown_long,
        "12B_Pin_Crown_Link_M40": p_pin_crown_short,
    }


def make_pose_transforms(s: ConCrownSpec, pose: str) -> Dict[str, np.ndarray]:
    kin_f = compute_umbrella_kinematics(s, 0.0)
    bk_f = compute_base_truss_kinematics(s, 0.0)

    if pose == "FOLDED_BATON":
        leg_ang, rib_ang = 0.0, 0.0
        dz_m, tw_m = 0.0, 0.0
        tw_base_lock = 35.0
        tw_crown_lock = 45.0
        z_ground_lift = 0.0
    elif pose == "MID_TRANSITION":
        leg_ang, rib_ang = 52.0, 23.0
        dz_m, tw_m = 48.0, 0.0
        tw_base_lock = 0.0
        tw_crown_lock = 0.0
        z_ground_lift = 0.0
    elif pose == "DEPLOYED_COMPACT":
        leg_ang, rib_ang = s.leg_open_deg, s.rib_open_deg
        dz_m, tw_m = (s.lug_z_compact - s.lug_z_fold), s.bayonet_twist_deg
        tw_base_lock = 35.0  # Positively locked DOWN under monolithic bayonet ledges!
        tw_crown_lock = 45.0
        z_ground_lift = 4.50  # Tripod feet sit dead-flat at Z = 0.00 mm; Stash Dish hovers +4.5 mm clear!
    elif pose == "DEPLOYED_TALL":
        leg_ang, rib_ang = s.leg_open_deg, s.rib_open_deg
        dz_m, tw_m = (s.lug_z_tall - s.lug_z_fold), s.bayonet_twist_deg
        tw_base_lock = 35.0
        tw_crown_lock = 45.0
        z_ground_lift = 4.50
    elif pose == "EXPLODED":
        T: Dict[str, np.ndarray] = {}
        T["09_Base_Stash_Dish"] = mat4_translate(0.0, 0.0, -34.0)
        T["01_Outer_Column_Base"] = mat4_identity()
        T["01C_Base_Spider"] = mat4_translate(0.0, 0.0, -56.0)
        T["01D_Base_Lock_Ring"] = mat4_translate(0.0, 0.0, -34.0)
        T["01B_Outer_Retainer_Cap"] = mat4_translate(0.0, 0.0, 28.0)
        T["02_Upper_Mast"] = mat4_translate(0.0, 0.0, 124.0)
        T["07_Crown_Lock_Ring"] = mat4_translate(0.0, 0.0, 110.0)
        T["06_Umbrella_Runner"] = mat4_translate(0.0, 0.0, 144.0)
        T["04_Crown_Apex_Hub"] = mat4_translate(0.0, 0.0, 178.0)
        for i, deg in enumerate((0.0, 120.0, 240.0), start=1):
            a = math.radians(deg)
            T[f"08_Tripod_Leg_{i}"] = mat4_translate(56.0 * math.cos(a), 56.0 * math.sin(a), -8.0)
            T[f"08B_Base_Leg_Strut_{i}"] = mat4_translate(32.0 * math.cos(a), 32.0 * math.sin(a), -24.0)
        for i in range(6):
            a = math.radians(30.0 + 60.0 * i)
            T[f"05_Crown_Rib_{i + 1}"] = mat4_translate(46.0 * math.cos(a), 46.0 * math.sin(a), 170.0)
            T[f"10_Stretcher_Strut_{i + 1}"] = mat4_translate(28.0 * math.cos(a), 28.0 * math.sin(a), 142.0)
        return T
    else:
        raise ValueError(f"Unknown pose: {pose}")

    kin = compute_umbrella_kinematics(s, rib_ang)
    bk = compute_base_truss_kinematics(s, leg_ang)
    T_outer = mat4_translate(0.0, 0.0, z_ground_lift)
    T_upper = T_outer @ mat4_translate(0.0, 0.0, dz_m) @ mat4_rot_axis([0.0, 0.0, 1.0], tw_m)

    dz_sp = bk["z_spider"] - bk_f["z_spider"]
    T_spider = T_outer @ mat4_translate(0.0, 0.0, dz_sp)
    T_base_lock = T_outer @ mat4_translate(0.0, 0.0, dz_sp) @ mat4_rot_axis([0.0, 0.0, 1.0], tw_base_lock)

    dz_run = kin["z_run"] - kin_f["z_run"]
    T_runner = T_upper @ mat4_translate(0.0, 0.0, dz_run)
    T_crown_lock = T_upper @ mat4_translate(0.0, 0.0, dz_run) @ mat4_rot_axis([0.0, 0.0, 1.0], tw_crown_lock)

    T_map: Dict[str, np.ndarray] = {
        "01_Outer_Column_Base": T_outer,
        "09_Base_Stash_Dish": T_outer,
        "01B_Outer_Retainer_Cap": T_outer,
        "01C_Base_Spider": T_spider,
        "01D_Base_Lock_Ring": T_base_lock,
        "02_Upper_Mast": T_upper,
        "04_Crown_Apex_Hub": T_upper,
        "06_Umbrella_Runner": T_runner,
        "07_Crown_Lock_Ring": T_crown_lock,
    }

    d_bstrut_ang = bk["strut_ang_deg"] - bk_f["strut_ang_deg"]
    for i, deg in enumerate((0.0, 120.0, 240.0), start=1):
        Rz = mat4_rot_axis([0.0, 0.0, 1.0], deg)
        Rz_inv = mat4_rot_axis([0.0, 0.0, 1.0], -deg)
        T_leg_loc = (
            mat4_translate(s.leg_piv_r, 0.0, s.leg_piv_z)
            @ mat4_rot_axis([0.0, 1.0, 0.0], leg_ang)
            @ mat4_translate(-s.leg_piv_r, 0.0, -s.leg_piv_z)
        )
        T_map[f"08_Tripod_Leg_{i}"] = T_outer @ Rz @ T_leg_loc @ Rz_inv

        T_bst_loc = (
            mat4_translate(s.spider_piv_r, 0.0, bk["z_spider"])
            @ mat4_rot_axis([0.0, 1.0, 0.0], -d_bstrut_ang)
            @ mat4_translate(-s.spider_piv_r, 0.0, -bk_f["z_spider"])
        )
        T_map[f"08B_Base_Leg_Strut_{i}"] = T_outer @ Rz @ T_bst_loc @ Rz_inv

    d_strut_elev = kin["strut_elev_deg"] - kin_f["strut_elev_deg"]
    for i in range(6):
        deg = 30.0 + 60.0 * i
        Rz = mat4_rot_axis([0.0, 0.0, 1.0], deg)
        Rz_inv = mat4_rot_axis([0.0, 0.0, 1.0], -deg)
        T_rib_loc = (
            mat4_translate(s.rib_top_piv_r, 0.0, s.rib_top_piv_z)
            @ mat4_rot_axis([0.0, 1.0, 0.0], -rib_ang)
            @ mat4_translate(-s.rib_top_piv_r, 0.0, -s.rib_top_piv_z)
        )
        T_map[f"05_Crown_Rib_{i + 1}"] = T_upper @ Rz @ T_rib_loc @ Rz_inv

        T_st_loc = (
            mat4_translate(s.run_piv_r, 0.0, kin["z_run"])
            @ mat4_rot_axis([0.0, 1.0, 0.0], -d_strut_elev)
            @ mat4_translate(-s.run_piv_r, 0.0, -kin_f["z_run"])
        )
        T_map[f"10_Stretcher_Strut_{i + 1}"] = T_upper @ Rz @ T_st_loc @ Rz_inv

    return T_map


def export_all_print_stls(
    s: ConCrownSpec, stl_dir: Path
) -> Tuple[Dict[str, mf.Manifold], Dict[str, mf.Manifold], Dict[str, Path]]:
    stl_dir.mkdir(parents=True, exist_ok=True)
    parts_asm = build_all_parts(s)
    parts_print = build_print_oriented_unique_parts(s, parts_asm)
    stl_paths: Dict[str, Path] = {}
    for name, m in parts_print.items():
        p = stl_dir / f"{name}.stl"
        write_binary_stl(m, p)
        stl_paths[name] = p
    return parts_asm, parts_print, stl_paths
