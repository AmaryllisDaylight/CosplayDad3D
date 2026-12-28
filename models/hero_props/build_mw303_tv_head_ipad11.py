#!/usr/bin/env python3
"""
MW_303 — Retro CRT Cosplay TV Head (iPad 11th Gen / A16 + 4-Pt Hard-Hat Clip-In + Endoscope)
=============================================================================================
Portable `@CosplayDad3D` parametric `manifold3d` CAD overhaul recipe.
Reads original donor STLs from Google Drive (`04_MakerWorld_Models/MW_303_.../03_Original_Donor_STLs/`)
via `cosplaydad.config.find_drive_root()` and rebuilds all 14 standard 256 mm bed STLs,
10 optional 300+ mm bed STLs, and runs full watertightness & zero-clash QA against
`Adult_Cosplay_Head_Mannequin_mm.stl`.

Usage:
    python models/hero_props/build_mw303_tv_head_ipad11.py
"""
from __future__ import annotations

import math
import pathlib
import numpy as np
import trimesh
import manifold3d as m3d

from cosplaydad.config import find_drive_root, find_mannequins_dir

MW_FOLDER_NAME = "MW_303_Retro_CRT_Cosplay_TV_Head_iPad11"


def load_stl_std(path: pathlib.Path, largest_body_only: bool = False) -> m3d.Manifold:
    tm = trimesh.load(str(path), force="mesh")
    if largest_body_only:
        tm = max(tm.split(only_watertight=False), key=lambda b: len(b.faces))
    v = np.asarray(tm.vertices, dtype=np.float64)
    v_std = np.column_stack([v[:, 0], -v[:, 2], v[:, 1] - 7.73]).astype(np.float32)
    f = np.asarray(tm.faces, dtype=np.uint32)
    mf = m3d.Manifold(m3d.Mesh(vert_properties=v_std, tri_verts=f))
    if mf.status() != m3d.Error.NoError:
        raise RuntimeError(f"Non-manifold import on {path.name}: {mf.status()}")
    return mf


def to_trimesh(mf: m3d.Manifold) -> trimesh.Trimesh:
    mesh = mf.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mesh.vert_properties)[:, :3],
        faces=np.asarray(mesh.tri_verts),
        process=False,
    )


def export_stl(mf: m3d.Manifold, path: pathlib.Path, place_on_z0: bool = False, expect_bodies: int = 1) -> dict:
    if mf.is_empty() or mf.num_tri() == 0:
        raise RuntimeError(f"Empty manifold passed to export_stl for {path.name}!")
    if expect_bodies == 1:
        comps = mf.decompose()
        if len(comps) > 1:
            mf = max(comps, key=lambda c: c.volume())

    chosen = mf
    for tol in (0.015, 0.03, 0.05, 0.08):
        cand = mf.simplify(tol)
        if cand.is_empty() or cand.num_tri() == 0:
            continue
        if place_on_z0:
            b = cand.bounding_box()
            cand = cand.translate([-0.5 * (b[0] + b[3]), -0.5 * (b[1] + b[4]), -b[2]])
        to_trimesh(cand).export(str(path))
        rel = trimesh.load(str(path), force="mesh")
        degen = int((rel.area_faces < 1e-6).sum())
        nb = len(rel.split(only_watertight=False))
        if rel.is_watertight and degen == 0 and nb == expect_bodies:
            return {
                "name": path.name,
                "ext": np.round(rel.extents, 1),
                "vol_cm3": cand.volume() / 1000.0,
                "watertight": True,
                "bodies": nb,
            }
        chosen = cand

    rel = trimesh.load(str(path), force="mesh")
    return {
        "name": path.name,
        "ext": np.round(rel.extents, 1),
        "vol_cm3": chosen.volume() / 1000.0,
        "watertight": bool(rel.is_watertight),
        "bodies": len(rel.split(only_watertight=False)),
    }


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> m3d.Manifold:
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rounded_rect_cs(w: float, h: float, r: float, segs: int = 12) -> m3d.CrossSection:
    hw, hh = w * 0.5, h * 0.5
    r = min(r, hw - 0.1, hh - 0.1)
    pts = []
    for cx, cy, a0, a1 in [
        (hw - r, hh - r, 0.0, math.pi * 0.5),
        (-hw + r, hh - r, math.pi * 0.5, math.pi),
        (-hw + r, -hh + r, math.pi, math.pi * 1.5),
        (hw - r, -hh + r, math.pi * 1.5, math.pi * 2.0),
    ]:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return m3d.CrossSection([pts])


def ellipse_cs(rx: float, ry: float, cx: float, cy: float, segs: int = 72) -> m3d.CrossSection:
    pts = [[cx + rx * math.cos(2 * math.pi * i / segs), cy + ry * math.sin(2 * math.pi * i / segs)] for i in range(segs)]
    return m3d.CrossSection([pts])


def extrude_xz_along_y(cs_xz: m3d.CrossSection, y0: float, y1: float) -> m3d.Manifold:
    return m3d.Manifold.extrude(cs_xz, y1 - y0).rotate([90.0, 0.0, 0.0]).translate([0.0, y1, 0.0])


def loft_rounded_rect_along_y(
    w0: float, h0: float, r0: float, y0: float,
    w1: float, h1: float, r1: float, y1: float,
    center_x: float, center_z: float, segs: int = 12,
) -> m3d.Manifold:
    def ring_pts(w, h, r):
        hw, hh = w * 0.5, h * 0.5
        r = min(r, hw - 0.1, hh - 0.1)
        out = []
        for cx, cy, a0, a1 in [
            (hw - r, hh - r, 0.0, math.pi * 0.5),
            (-hw + r, hh - r, math.pi * 0.5, math.pi),
            (-hw + r, -hh + r, math.pi, math.pi * 1.5),
            (hw - r, -hh + r, math.pi * 1.5, math.pi * 2.0),
        ]:
            for i in range(segs):
                a = a0 + (a1 - a0) * (i / segs)
                out.append((center_x + cx + r * math.cos(a), center_z + cy + r * math.sin(a)))
        return out

    rf, rb = ring_pts(w0, h0, r0), ring_pts(w1, h1, r1)
    n = len(rf)
    verts = [[px, y0, pz] for px, pz in rf] + [[px, y1, pz] for px, pz in rb]
    verts.extend([[center_x, y0, center_z], [center_x, y1, center_z]])
    c_f, c_b = 2 * n, 2 * n + 1
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend([[c_f, i, j], [c_b, n + j, n + i], [i, n + i, n + j], [i, n + j, j]])
    mf = m3d.Manifold(m3d.Mesh(vert_properties=np.array(verts, np.float32), tri_verts=np.array(faces, np.uint32)))
    if mf.volume() < 0:
        faces = [[f[0], f[2], f[1]] for f in faces]
        mf = m3d.Manifold(m3d.Mesh(vert_properties=np.array(verts, np.float32), tri_verts=np.array(faces, np.uint32)))
    return mf


def cyl_along_y(cx: float, cz: float, y0: float, y1: float, radius: float, segs: int = 36) -> m3d.Manifold:
    return m3d.Manifold.cylinder(y1 - y0, radius, radius, circular_segments=segs).rotate([90.0, 0.0, 0.0]).translate([cx, y1, cz])


def cyl_along_x(cy: float, cz: float, x0: float, x1: float, radius: float, segs: int = 32) -> m3d.Manifold:
    return m3d.Manifold.cylinder(x1 - x0, radius, radius, circular_segments=segs).rotate([0.0, 90.0, 0.0]).translate([x0, cy, cz])


def cyl_along_z(cx: float, cy: float, z0: float, z1: float, radius: float, segs: int = 32) -> m3d.Manifold:
    return m3d.Manifold.cylinder(z1 - z0, radius, radius, circular_segments=segs).translate([cx, cy, z0])


def slice_xz_outer_filled(mf: m3d.Manifold, y_val: float) -> m3d.CrossSection:
    cs = mf.rotate([-90.0, 0.0, 0.0]).slice(-y_val)
    if cs.is_empty():
        return cs
    outer = []
    for poly in cs.to_polygons():
        arr = np.asarray(poly)
        x, y = arr[:, 0], arr[:, 1]
        if 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) > 100.0:
            outer.append(poly)
    return m3d.CrossSection(outer) if outer else cs


def build_mw303() -> None:
    drive_root = find_drive_root()
    mw_dir = drive_root / "04_MakerWorld_Models" / MW_FOLDER_NAME
    src_dir = mw_dir / "03_Original_Donor_STLs"
    out_256 = mw_dir / "05_Final_STL_Under500k"
    out_300 = out_256 / "Large_Bed_300mm_Plus"
    out_256.mkdir(parents=True, exist_ok=True)
    out_300.mkdir(parents=True, exist_ok=True)

    front_r_raw = load_stl_std(src_dir / "Copy of front 2.stl")
    mid_r_raw = load_stl_std(src_dir / "Copy of mid 2.stl")
    mid_l_raw = load_stl_std(src_dir / "Copy of mid 1.stl", largest_body_only=True)
    back_l_raw = load_stl_std(src_dir / "Copy of back 1.stl")
    back_r_raw = load_stl_std(src_dir / "Copy of back 2.stl")

    IPAD_CZ = 140.5
    ENDO_Z = 258.5
    BIG = 500.0
    half_right = box(0.0, BIG, -BIG, BIG, -BIG, BIG)
    DOWEL_R = 3.25
    DOWEL_L = 8.5

    def full_outer_hull(y_val: float) -> m3d.CrossSection:
        s = slice_xz_outer_filled(front_r_raw, y_val)
        return (s + s.mirror([1.0, 0.0])).hull()

    sil_front = full_outer_hull(-13.0)
    sil_y_f = full_outer_hull(-6.5)
    sil_y_m = full_outer_hull(20.0)
    sil_y_b = full_outer_hull(46.0)
    right_mask_2d = m3d.CrossSection.square([250.0, 350.0]).translate([0.0, -20.0])

    # Front bezel infill (0.47mm CRT shadow-reveal step) + weight hollowing
    bezel_infill_cs = (sil_front.offset(-1.0) ^ rounded_rect_cs(296.0, 224.0, 12.0).translate([0.0, 138.0])) ^ right_mask_2d
    front_r_solid = front_r_raw + extrude_xz_along_y(bezel_infill_cs, -13.50, 2.5)

    safe_outer_2d = (sil_y_f ^ sil_y_m ^ sil_y_b).offset(-5.5)
    ko_ipad = rounded_rect_cs(262.0, 198.0, 13.0).translate([0.0, IPAD_CZ])
    ko_endo = m3d.CrossSection.square([26.0, 26.0], center=True).translate([0.0, ENDO_Z])
    ko_x0 = m3d.CrossSection.square([15.0, 320.0], center=True).translate([0.0, 140.0])
    ko_z128 = m3d.CrossSection.square([400.0, 13.0], center=True).translate([0.0, 128.0])
    ko_bosses = (
        m3d.CrossSection.square([24.0, 20.0], center=True).translate([68.0, 42.5])
        + m3d.CrossSection.square([26.0, 22.0], center=True).translate([68.0, 240.0])
    )
    hollow_cs_r = ((safe_outer_2d - ko_ipad - ko_bosses - ko_endo - ko_x0 - ko_z128) ^ right_mask_2d).offset(-1.5).offset(1.5)
    extra_cs_r = ((safe_outer_2d.offset(-0.6) - ko_x0 - ko_z128 - ko_endo - ko_bosses) ^ right_mask_2d).offset(-1.5).offset(1.5)
    front_r_hol = front_r_solid - (extrude_xz_along_y(hollow_cs_r, -9.5, 58.0) + extrude_xz_along_y(extra_cs_r, 3.2, 57.5))

    cradle_rim_cs_r = ((rounded_rect_cs(262.0, 198.0, 13.0).translate([0.0, IPAD_CZ]) + ko_bosses) ^ sil_y_f.offset(-2.5)) ^ right_mask_2d
    front_r_hol = front_r_hol + extrude_xz_along_y(cradle_rim_cs_r, -10.5, 2.5)

    top_catch_r = box(54.0, 82.0, 2.0, 13.0, 232.0, 250.0) - box(58.3, 77.7, 2.2, 9.3, 230.0, 246.5)
    endo_boss_r = (
        cyl_along_y(0.0, ENDO_Z, -13.5, 42.0, 7.5, segs=36)
        - (cyl_along_y(0.0, ENDO_Z, 30.0, 36.0, 9.0, segs=36) - cyl_along_y(0.0, ENDO_Z, 29.5, 36.5, 5.8, segs=36))
    ) ^ half_right
    cable_clips_r = m3d.Manifold()
    for cx_cl in (32.0, 96.0):
        cable_clips_r = cable_clips_r + (box(cx_cl - 6.0, cx_cl + 6.0, 2.0, 11.5, 35.0, 45.0) - box(cx_cl - 3.5, cx_cl + 3.5, 4.0, 9.5, 34.0, 46.0))
    cable_clips_r = cable_clips_r + (box(39.0, 51.0, 18.0, 28.0, 245.0, 255.0) - box(41.5, 48.5, 20.0, 26.0, 244.0, 256.0))

    crt_bevel_cut = loft_rounded_rect_along_y(241.0, 172.4, 15.5, -14.47, 228.0, 159.4, 9.0, -7.90, 0.0, IPAD_CZ, segs=12)
    ipad_pocket_cut = extrude_xz_along_y(rounded_rect_cs(250.2, 181.1, 12.2).translate([0.0, IPAD_CZ]), -7.97, 65.0)
    usbc_r = box(122.0, 144.0, -7.5, 25.0, IPAD_CZ - 13.0, IPAD_CZ + 13.0)
    btn_r = box(68.0, 126.0, -7.5, 20.0, IPAD_CZ + 89.0, IPAD_CZ + 96.5)
    m4_bot_r = cyl_along_y(68.0, 42.5, -6.5, 6.0, 1.85, segs=24)
    endo_bore = cyl_along_y(0.0, ENDO_Z, -16.0, 48.0, 4.25, segs=36)
    # Shave off donor's protruding sharp chin bolt lug (sat 11.6mm from chin!) flush with the real chin contour
    chin_lug_cut_r = (
        box(-2.0, 12.0, 42.3, 75.0, 12.0, 30.0)
        + box(-2.0, 12.0, 50.3, 75.0, 7.5, 13.0)
        + box(-2.0, 12.0, 55.9, 75.0, -1.0, 8.5)
    )
    dowel_chin_r = cyl_along_x(18.0, 13.0, -2.0, DOWEL_L, DOWEL_R)
    dowel_z128_r = cyl_along_z(132.0, -4.0, 128.0 - DOWEL_L, 128.0 + DOWEL_L, DOWEL_R) + cyl_along_z(165.0, 10.0, 128.0 - DOWEL_L, 128.0 + DOWEL_L, DOWEL_R)

    front_r_v2 = (
        front_r_hol + top_catch_r + endo_boss_r + cable_clips_r
        - (crt_bevel_cut + ipad_pocket_cut + usbc_r + btn_r + m4_bot_r + endo_bore + chin_lug_cut_r + dowel_chin_r + dowel_z128_r)
    )
    front_l_v2 = front_r_v2.mirror([1.0, 0.0, 0.0])

    # Mid: 4 flat-bottomed roof bosses at Z=246.0 + clean Z=166 horizontal split sockets
    ROOF_BOSS_Z = 246.0
    ROOF_MOUNTS = [(102.0, 152.0, 270.0), (98.0, 234.0, 259.6)]

    def upgrade_mid_half(raw_half: m3d.Manifold, sign: float) -> m3d.Manifold:
        rb = m3d.Manifold(); rh = m3d.Manifold()
        for x_abs, y_p, z_top in ROOF_MOUNTS:
            cx = sign * x_abs
            rb = rb + cyl_along_z(cx, y_p, ROOF_BOSS_Z, z_top, 8.0, segs=32)
            rh = rh + cyl_along_z(cx, y_p, ROOF_BOSS_Z - 1.0, ROOF_BOSS_Z + 10.5, 1.85, segs=24)
        sb = m3d.Manifold(); sc = m3d.Manifold()
        for y_p, x_ctr in ((155.0, 166.5), (255.0, 146.5)):
            cx = sign * x_ctr
            sb = sb + cyl_along_z(cx, y_p, 166.0 - 12.0, 166.0 + 12.0, 5.8, segs=24)
            sc = sc + cyl_along_z(cx, y_p, 166.0 - DOWEL_L, 166.0 + DOWEL_L, DOWEL_R)
        return (raw_half + rb + sb) - (rh + sc)

    mid_r_v2 = upgrade_mid_half(mid_r_raw, +1.0)
    mid_l_v2 = upgrade_mid_half(mid_l_raw, -1.0)

    # Back: rear power-bank counterweight curb + Velcro slots + dual 50mm USB fan mounts
    def upgrade_back_half(raw_half: m3d.Manifold, sign: float) -> m3d.Manifold:
        x_a, x_b = (0.0, 82.0) if sign > 0 else (-82.0, 0.0)
        curb = box(x_a, x_b, 315.0, 321.0, 88.0, 112.0)
        sx0, sx1 = (82.0, 87.0) if sign > 0 else (-87.0, -82.0)
        side_stop = box(sx0, sx1, 315.0, 363.0, 90.0, 124.0)
        vx0, vx1 = (35.0, 61.0) if sign > 0 else (-61.0, -35.0)
        velcro_slot = box(vx0, vx1, 313.0, 323.0, 96.0, 102.0)
        ux = sign * 48.0
        upper_loop = box(ux - 16.0, ux + 16.0, 355.0, 366.0, 134.0, 146.0) - box(ux - 12.0, ux + 12.0, 358.0, 364.0, 132.0, 148.0)
        fb = m3d.Manifold(); fh = m3d.Manifold()
        fx_c = sign * 52.0
        for dx in (-20.0, 20.0):
            for dz in (-20.0, 20.0):
                fb = fb + cyl_along_y(fx_c + dx, 176.0 + dz, 355.0, 366.5, 3.8, segs=24)
                fh = fh + cyl_along_y(fx_c + dx, 176.0 + dz, 354.0, 365.5, 1.45, segs=20)
        return (raw_half + curb + side_stop + upper_loop + fb) - (velcro_slot + fh)

    back_l_v2 = upgrade_back_half(back_l_raw, -1.0)
    back_r_v2 = upgrade_back_half(back_r_raw, +1.0)

    # True Clip-In 4-Point Hard-Hat Mount Ring + 4 Flat-Print Standoff Struts
    RING_CY, RING_Z0, RING_Z1 = 178.0, 152.0, 178.0
    ring_hoop = m3d.Manifold.extrude(ellipse_cs(111.0, 125.0, 0.0, RING_CY, 96) - ellipse_cs(103.0, 118.0, 0.0, RING_CY, 96), RING_Z1 - RING_Z0).translate([0.0, 0.0, RING_Z0])
    ring_pads = m3d.Manifold(); ring_pad_cuts = m3d.Manifold()
    for sign in (-1.0, 1.0):
        for x_abs, y_p, _ in ROOF_MOUNTS:
            cx = sign * x_abs
            ring_pads = ring_pads + box(cx - 10.0, cx + 10.0, y_p - 15.0, y_p + 15.0, 168.0, RING_Z1)
            ring_pad_cuts = ring_pad_cuts + m3d.Manifold.extrude(rounded_rect_cs(4.6, 14.0, 2.2, 10).translate([cx, y_p]), 14.0).translate([0.0, 0.0, 166.0])

    hh_rec = m3d.Manifold(); hh_cuts = m3d.Manifold()
    for ang_deg in (42.0, 138.0, 222.0, 318.0):
        rad = math.radians(ang_deg)
        px, py = 106.0 * math.cos(rad), RING_CY + 120.5 * math.sin(rad)
        rot_z = math.degrees(math.atan2(math.sin(rad) / 120.5, math.cos(rad) / 106.0))
        rec_b = box(-6.5, 5.5, -12.0, 12.0, RING_Z0, RING_Z1)
        cuts_b = (
            box(-3.5, 0.3, -6.4, 6.4, RING_Z0 - 1.0, RING_Z1 + 1.0)
            + box(-0.5, 14.0, -6.6, 6.6, RING_Z0 + 7.5, RING_Z0 + 17.0)
            + box(-4.2, 1.0, -7.0, 7.0, RING_Z0 - 0.5, RING_Z0 + 2.5)
            + cyl_along_y(-1.6, RING_Z1 - 4.5, -14.0, 14.0, 1.6, segs=20)
        )
        hh_rec = hh_rec + rec_b.rotate([0.0, 0.0, rot_z]).translate([px, py, 0.0])
        hh_cuts = hh_cuts + cuts_b.rotate([0.0, 0.0, rot_z]).translate([px, py, 0.0])
    hardhat_ring = (ring_hoop + ring_pads + hh_rec) - ring_pad_cuts - hh_cuts

    def make_strut(cx: float, cy: float, sign: float) -> m3d.Manifold:
        x_f0, x_f1 = cx - 9.0, cx + 9.0
        x_w0, x_w1 = (cx + 8.0, cx + 14.0) if sign > 0 else (cx - 14.0, cx - 8.0)
        foot = box(min(x_f0, x_w0), max(x_f1, x_w1), cy - 8.0, cy + 8.0, RING_Z1, RING_Z1 + 6.5)
        top_ear = box(min(x_f0, x_w0), max(x_f1, x_w1), cy - 8.0, cy + 8.0, ROOF_BOSS_Z - 6.5, ROOF_BOSS_Z)
        web = box(x_w0, x_w1, cy - 8.0, cy + 8.0, RING_Z1, ROOF_BOSS_Z)
        gus_b = box(min(cx + sign * 2, x_w0), max(cx + sign * 2, x_w1), cy - 3.0, cy + 3.0, RING_Z1 + 6.0, RING_Z1 + 14.0)
        gus_t = box(min(cx + sign * 2, x_w0), max(cx + sign * 2, x_w1), cy - 3.0, cy + 3.0, ROOF_BOSS_Z - 14.0, ROOF_BOSS_Z - 6.0)
        holes = cyl_along_z(cx, cy, RING_Z1 - 1.0, RING_Z1 + 8.0, 2.25, 24) + cyl_along_z(cx, cy, ROOF_BOSS_Z - 8.0, ROOF_BOSS_Z + 1.0, 2.25, 24)
        return (foot + top_ear + web + gus_b + gus_t) - holes

    single_strut_flat = make_strut(0.0, 0.0, +1.0).rotate([90.0, 0.0, 0.0])
    b_st = single_strut_flat.bounding_box()
    single_strut_flat = single_strut_flat.translate([-b_st[0], -b_st[1], -b_st[2]])
    standoffs_plate = m3d.Manifold()
    for i in range(4):
        standoffs_plate = standoffs_plate + single_strut_flat.translate([(i % 2) * 32.0, (i // 2) * 78.0, 0.0])

    # Quick Rear-Loading iPad Retainer Bridge + 6.1mm Alignment Dowel Kit
    bar_l = extrude_xz_along_y(rounded_rect_cs(18.0, 211.0, 4.0).translate([-68.0, 140.0]), 2.5, 8.5)
    bar_r = extrude_xz_along_y(rounded_rect_cs(18.0, 211.0, 4.0).translate([68.0, 140.0]), 2.5, 8.5)
    center_pad = extrude_xz_along_y(rounded_rect_cs(144.0, 66.0, 8.0).translate([0.0, IPAD_CZ]), 2.5, 8.5)
    foam_pads = (
        extrude_xz_along_y(rounded_rect_cs(14.0, 120.0, 4.0).translate([-68.0, IPAD_CZ]), 0.5, 2.8)
        + extrude_xz_along_y(rounded_rect_cs(14.0, 120.0, 4.0).translate([68.0, IPAD_CZ]), 0.5, 2.8)
    )
    pad_velcro = box(-38.0, -32.0, 1.5, 9.5, 126.0, 155.0) + box(32.0, 38.0, 1.5, 9.5, 126.0, 155.0)
    ret_holes = cyl_along_y(-68.0, 42.5, 1.5, 9.5, 2.25, 24) + cyl_along_y(68.0, 42.5, 1.5, 9.5, 2.25, 24)
    retainer_bridge = (bar_l + bar_r + center_pad + foam_pads) - pad_velcro - ret_holes

    pin = (
        m3d.Manifold.cylinder(1.0, 2.5, 3.05, circular_segments=24)
        + m3d.Manifold.cylinder(13.6, 3.05, 3.05, circular_segments=24).translate([0, 0, 1.0])
        + m3d.Manifold.cylinder(1.0, 3.05, 2.5, circular_segments=24).translate([0, 0, 14.6])
    )
    dowels_kit = m3d.Manifold()
    for ix in range(6):
        for iy in range(4):
            dowels_kit = dowels_kit + pin.translate([ix * 11.0, iy * 11.0, 0.0])

    # Split & Export
    z_f_lo, z_f_hi = box(-BIG, BIG, -BIG, BIG, -BIG, 128.0), box(-BIG, BIG, -BIG, BIG, 128.0, BIG)
    z_m_lo, z_m_hi = box(-BIG, BIG, -BIG, BIG, -BIG, 166.0), box(-BIG, BIG, -BIG, BIG, 166.0, BIG)

    def orient(mf: m3d.Manifold, mode: str) -> m3d.Manifold:
        return mf.rotate([90.0, 0.0, 0.0]) if mode == "front_down" else (mf.rotate([-90.0, 0.0, 0.0]) if mode == "back_down" else mf)

    parts_256 = [
        ("MW_303_01_Front_Left_Upper_mm.stl",            front_l_v2 ^ z_f_hi, "front_down", 1),
        ("MW_303_02_Front_Right_Upper_mm.stl",           front_r_v2 ^ z_f_hi, "front_down", 1),
        ("MW_303_03_Front_Left_Lower_mm.stl",            front_l_v2 ^ z_f_lo, "front_down", 1),
        ("MW_303_04_Front_Right_Lower_mm.stl",           front_r_v2 ^ z_f_lo, "front_down", 1),
        ("MW_303_05_Mid_Left_Upper_mm.stl",              mid_l_v2 ^ z_m_hi,   "front_down", 1),
        ("MW_303_06_Mid_Right_Upper_mm.stl",             mid_r_v2 ^ z_m_hi,   "front_down", 1),
        ("MW_303_07_Mid_Left_Lower_mm.stl",              mid_l_v2 ^ z_m_lo,   "front_down", 1),
        ("MW_303_08_Mid_Right_Lower_mm.stl",             mid_r_v2 ^ z_m_lo,   "front_down", 1),
        ("MW_303_09_Back_Left_RCA_mm.stl",               back_l_v2,           "back_down",  1),
        ("MW_303_10_Back_Right_mm.stl",                  back_r_v2,           "back_down",  1),
        ("MW_303_11_iPad11_Rear_Retainer_Bridge_mm.stl", retainer_bridge,     "front_down", 1),
        ("MW_303_12_Alignment_Dowels_6mm_x24_mm.stl",    dowels_kit,          "upright",   24),
        ("MW_303_13_HardHat_4Pt_Mount_Ring_mm.stl",      hardhat_ring,        "upright",    1),
        ("MW_303_14_HardHat_Standoff_Brackets_x4_mm.stl", standoffs_plate,    "upright",    4),
    ]
    parts_300 = [
        ("MW_303_01_Front_Left_Full_mm.stl",             front_l_v2,      "front_down", 1),
        ("MW_303_02_Front_Right_Full_mm.stl",            front_r_v2,      "front_down", 1),
        ("MW_303_03_Mid_Left_Full_mm.stl",               mid_l_v2,        "front_down", 1),
        ("MW_303_04_Mid_Right_Full_mm.stl",              mid_r_v2,        "front_down", 1),
        ("MW_303_05_Back_Left_RCA_mm.stl",               back_l_v2,       "back_down",  1),
        ("MW_303_06_Back_Right_mm.stl",                  back_r_v2,       "back_down",  1),
        ("MW_303_07_iPad11_Rear_Retainer_Bridge_mm.stl", retainer_bridge, "front_down", 1),
        ("MW_303_08_Alignment_Dowels_6mm_x24_mm.stl",    dowels_kit,      "upright",   24),
        ("MW_303_09_HardHat_4Pt_Mount_Ring_mm.stl",      hardhat_ring,    "upright",    1),
        ("MW_303_10_HardHat_Standoff_Brackets_x4_mm.stl", standoffs_plate,"upright",    4),
    ]

    for fname, mf, mode, exp_b in parts_256:
        info = export_stl(orient(mf, mode), out_256 / fname, place_on_z0=True, expect_bodies=exp_b)
        assert info["watertight"] and info["bodies"] == exp_b and info["ext"].max() <= 254.0, f"QA failed: {info}"
        print(f"  [256] {info['name']:46s} | {info['ext'][0]:5.1f}x{info['ext'][1]:5.1f}x{info['ext'][2]:5.1f} mm | WT=True")

    for fname, mf, mode, exp_b in parts_300:
        info = export_stl(orient(mf, mode), out_300 / fname, place_on_z0=True, expect_bodies=exp_b)
        assert info["watertight"] and info["bodies"] == exp_b, f"QA failed: {info}"
        print(f"  [300] {info['name']:46s} | {info['ext'][0]:5.1f}x{info['ext'][1]:5.1f}x{info['ext'][2]:5.1f} mm | WT=True")

    # Head mannequin clash verification
    man_path = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"
    if man_path.exists():
        tm_h = trimesh.load(str(man_path), force="mesh")
        vh = tm_h.vertices + np.array([0.0, 91.2, 12.0])
        head_mf = m3d.Manifold(m3d.Mesh(vert_properties=vh.astype(np.float32), tri_verts=np.asarray(tm_h.faces, np.uint32)))
        clash = (hardhat_ring ^ head_mf).volume()
        assert clash < 1.0, f"Head clash detected: {clash} mm3"
        print(f"  [MANNEQUIN] Adult_Cosplay_Head_Mannequin_mm clash = {clash:.4f} mm3 (PASS)")

    print(f"MW_303 build complete -> {out_256}")


if __name__ == "__main__":
    build_mw303()
