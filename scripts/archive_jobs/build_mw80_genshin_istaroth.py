#!/usr/bin/env python3
"""
MW_80 Genshin Impact — Istaroth (God of Time) 4-Part Keyed Resin Figure Kit Builder
===================================================================================
Converts the raw 5.0M-triangle Tripo master (`istaroth model.stl`, 249.93 MB) into
a 100% closed 2-manifold (`open_edges == 0`, `nonmanifold_edges == 0`) multi-piece
MSLA resin garage kit matching `01_Genshin_Istaroth_Resin_Breakdown_Plan.jpg`:

  - Genshin_Istaroth_v1.stl (Read-only decimated full-statue reference master)
  - Genshin_Istaroth_Part1_Character_And_Base_GreyResin_mm.stl
      * Seated Istaroth + rocky stone pedestal (`Ø144.5 × 111.6 mm`)
      * Trued `Z = 0.00 mm` base ring + recessed `Ø44.0 × 1.15 mm` collector medallion
        debossed with `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`)
      * Rear rocky-seat keyed mortise socket (`4.22 × 8.22 × 5.85 mm`, `0.11 mm/side`
        MSLA resin clearance, asymmetric front chamfer key)
  - Genshin_Istaroth_Part2_Transparent_Support_ClearResin_mm.stl
      * Isolated curved C-arc clear-resin support pillar (`0.00 mm` hair/body contact)
      * Bottom flush shoulder collar + non-rotating asymmetric keyed rectangular tenon
        (`4.00 × 8.00 × 5.50 mm`) — drops vertically `-Z` past crown with `+1.5 mm` headroom
      * Top reinforced clear saddle pad + non-rotating D-keyed tenon (`3.20 × 4.20 × 3.55 mm`)
  - Genshin_Istaroth_Part3_Halo_Ring_Assembly_mm.stl
      * Double concentric celestial Halo Ring (`118.9 × 123.3 mm`)
      * Underside Inner-Ring sculpted mounting boss + blind vertical D-keyed socket
        (`3.40 × 4.40 × 3.80 mm`, `0.10 mm/side` clearance, unbroken top show surface)
      * 5 sculpted Upper Clasp Straps ending in `Ø3.75 mm` chamfered underside jewel
        bosses with radially-oriented blind D-sockets (`1.86 × 2.08 × 2.60 mm`)
  - Genshin_Istaroth_Part4_Ornaments_All5_Set_mm.stl (+ Part4A..Part4E individual STLs)
      * All 5 hanging celestial pendants with 100% intact open-center `5.0 mm` circular
        lower eyelet rings + matching radially-oriented vertical D-keyed pins
        (`1.66 × 1.88 × 2.35 mm`, `0.10 mm/side` MSLA resin clearance)
"""

from __future__ import annotations

import hashlib
import math
import os
import shutil
import stat
import struct
import subprocess
import sys
import time
from pathlib import Path

import manifold3d
import numpy as np
import pymeshlab
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplaydad_maker_mark import write_vgroove_cutter_stl
from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
from path_config import find_drive_root

BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
EXPECTED_RAW_SHA256 = "456ad8892e1c7e41bb04cf0984a449faeb67496f83089a3d8868d668ecce2857"


def write_binary_stl(path: Path, verts: np.ndarray, faces: np.ndarray, header_str: str = "CosplayDad3D MW_80 Istaroth") -> None:
    tris = verts[faces].astype(np.float32)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    fn = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    fn /= np.maximum(ln, 1e-12)
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    out = np.zeros(len(tris), dtype=dt)
    out["n"] = fn
    out["v"] = tris.reshape(len(tris), 9)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        os.chmod(path, stat.S_IWRITE)
    with open(path, "wb") as f:
        f.write(header_str.encode("ascii", errors="ignore").ljust(80, b"\0")[:80])
        f.write(struct.pack("<I", len(tris)))
        f.write(out.tobytes())


def load_stl_to_manifold(path: Path) -> manifold3d.Manifold:
    tm = trimesh.load(path, force="mesh", process=True)
    mesh = manifold3d.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    )
    m = manifold3d.Manifold(mesh)
    if m.status() != manifold3d.Error.NoError or m.num_tri() == 0:
        raise RuntimeError(f"Manifold construction failed for {path.name}: {m.status()}")
    return m


def manifold_to_trimesh(m: manifold3d.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=True)


def keep_largest_manifold_island(m: manifold3d.Manifold) -> manifold3d.Manifold:
    tm = manifold_to_trimesh(m)
    comps = tm.split(only_watertight=False)
    if len(comps) <= 1:
        return m
    biggest = max(comps, key=lambda c: len(c.faces))
    return manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(biggest.vertices, dtype=np.float32),
            tri_verts=np.asarray(biggest.faces, dtype=np.uint32),
        )
    )


def save_clean_manifold_stl(m: manifold3d.Manifold, out_path: Path, shift_z_to_zero: bool = True) -> dict:
    """Welds any sub-micron slivers (0.0001 mm grid), shifts Z_min to 0 if requested, writes STL & audits watertightness."""
    tm = manifold_to_trimesh(m)
    verts = np.asarray(tm.vertices, dtype=np.float64)
    faces = np.asarray(tm.faces, dtype=np.int64)

    # Quantize to 0.0001 mm so audit_stl_watertight sees zero sub-micron collapsed slivers
    vq = np.round(verts * 10000.0).astype(np.int64)
    u_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    u_verts = u_vq.astype(np.float64) / 10000.0
    u_faces = inv[faces]
    deg = (u_faces[:, 0] == u_faces[:, 1]) | (u_faces[:, 1] == u_faces[:, 2]) | (u_faces[:, 2] == u_faces[:, 0])
    u_faces = u_faces[~deg]

    # Rebuild via Manifold once if any sub-micron sliver collapsed so topology stays 100% exact 2-manifold
    m2 = manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=u_verts.astype(np.float32),
            tri_verts=u_faces.astype(np.uint32),
        )
    )
    if m2.status() == manifold3d.Error.NoError and m2.num_tri() > 0:
        mesh2 = m2.to_mesh()
        u_verts = np.asarray(mesh2.vert_properties[:, :3], dtype=np.float64)
        u_faces = np.asarray(mesh2.tri_verts, dtype=np.int64)

    z_offset = 0.0
    if shift_z_to_zero:
        z_offset = -float(u_verts[:, 2].min())
        u_verts[:, 2] += z_offset

    write_binary_stl(out_path, u_verts, u_faces)
    audit = audit_stl_watertight(out_path)
    audit["z_shift_applied_mm"] = round(z_offset, 4)
    audit["bounds_min"] = np.round(u_verts.min(axis=0), 3).tolist()
    audit["bounds_max"] = np.round(u_verts.max(axis=0), 3).tolist()
    audit["extents_mm"] = np.round(u_verts.max(axis=0) - u_verts.min(axis=0), 3).tolist()
    if not audit["is_closed_manifold"]:
        raise RuntimeError(f"Watertight QA FAILED on {out_path.name}: {audit}")
    return audit


def make_extruded_polygon_prism(
    xy_poly: list[tuple[float, float]],
    z0: float,
    z1: float,
    top_chamfer: float = 0.0,
    bot_chamfer: float = 0.0,
) -> manifold3d.Manifold:
    """Builds an exact watertight vertical prism from a 2D CCW polygon with optional 45° top/bottom lead-in chamfers."""
    cs = manifold3d.CrossSection([xy_poly])
    h = float(z1 - z0)
    if h <= 0:
        raise ValueError("z1 must be > z0")
    if top_chamfer <= 0.0 and bot_chamfer <= 0.0:
        return manifold3d.Manifold.extrude(cs, h).translate((0.0, 0.0, float(z0)))

    pieces = []
    za = float(z0 + bot_chamfer)
    zb = float(z1 - top_chamfer)
    if zb > za:
        pieces.append(manifold3d.Manifold.extrude(cs, zb - za).translate((0.0, 0.0, za)))

    # Smooth multi-slice chamfer frusta using CrossSection.offset
    n_steps = 8
    if bot_chamfer > 0.0:
        dz = bot_chamfer / n_steps
        for k in range(n_steps):
            off = -bot_chamfer * (1.0 - (k + 0.5) / n_steps)
            csk = cs.offset(off, manifold3d.JoinType.Round, 2.0, 24)
            if csk.area() > 1e-4:
                pieces.append(manifold3d.Manifold.extrude(csk, dz + 0.01).translate((0.0, 0.0, float(z0) + k * dz)))
    if top_chamfer > 0.0:
        dz = top_chamfer / n_steps
        for k in range(n_steps):
            off = -top_chamfer * ((k + 0.5) / n_steps)
            csk = cs.offset(off, manifold3d.JoinType.Round, 2.0, 24)
            if csk.area() > 1e-4:
                pieces.append(manifold3d.Manifold.extrude(csk, dz + 0.01).translate((0.0, 0.0, zb + k * dz - 0.01)))

    out = pieces[0]
    for p in pieces[1:]:
        out = out + p
    return out


def asym_keyed_rect_poly(w_x: float, d_y: float, r_corner: float = 0.70, front_key_bevel: float = 1.15) -> list[tuple[float, float]]:
    """
    Centered at (0,0), width `w_x`, depth `d_y`.
    Has a pronounced 45° asymmetric key flat on the front-left (-X, -Y) corner so it CANNOT seat backwards!
    """
    hx, hy = 0.5 * w_x, 0.5 * d_y
    fk = min(front_key_bevel, 0.45 * min(w_x, d_y))
    rc = min(r_corner, 0.28 * min(w_x, d_y))
    pts = []
    # Front-left (-hx, -hy) has large flat 45-deg key chamfer `fk`
    pts.append((-hx + fk, -hy))
    # Front-right (+hx, -hy) rounded corner `rc`
    for a in np.linspace(-0.5 * math.pi, 0.0, 7):
        pts.append((hx - rc + rc * math.cos(a), -hy + rc + rc * math.sin(a)))
    # Back-right (+hx, +hy) rounded corner `rc`
    for a in np.linspace(0.0, 0.5 * math.pi, 7):
        pts.append((hx - rc + rc * math.cos(a), hy - rc + rc * math.sin(a)))
    # Back-left (-hx, +hy) rounded corner `rc`
    for a in np.linspace(0.5 * math.pi, math.pi, 7):
        pts.append((-hx + rc + rc * math.cos(a), hy - rc + rc * math.sin(a)))
    pts.append((-hx, -hy + fk))
    return pts


def d_key_oval_poly(rx: float, ry: float, flat_dir_angle_rad: float = -0.5 * math.pi, flat_fraction: float = 0.66) -> list[tuple[float, float]]:
    """
    Elliptical/circular cross-section with a strong anti-rotation D-flat facing `flat_dir_angle_rad`.
    `rx`, `ry` are half-widths along local u (toward flat) and v (perpendicular).
    """
    ca, sa = math.cos(flat_dir_angle_rad), math.sin(flat_dir_angle_rad)
    u_cut = rx * flat_fraction
    pts = []
    for th in np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False):
        u = rx * math.cos(th)
        v = ry * math.sin(th)
        if u > u_cut:
            u = u_cut
        x = u * ca - v * sa
        y = u * sa + v * ca
        pts.append((x, y))
    return pts


def circle_poly(radius: float, n: int = 48) -> list[tuple[float, float]]:
    return [(radius * math.cos(a), radius * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)]


def main() -> None:
    t_start = time.time()
    drive_root = find_drive_root()
    proj_dir = drive_root / "04_MakerWorld_Models" / "MW_80_Genshin_Istaroth"
    raw_stl = proj_dir / "03_Tripo_Raw_90MB" / "istaroth model.stl"
    work_dir = proj_dir / "04_Blender_Working"
    tmp_dir = work_dir / "_mw80_build_tmp"
    final_dir = proj_dir / "05_Final_STL_Under500k"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    final_dir.mkdir(parents=True, exist_ok=True)

    # 0. Verify raw master integrity & read-only lock
    os.chmod(raw_stl, stat.S_IREAD)
    sha_before = hashlib.sha256(raw_stl.read_bytes()).hexdigest()
    if sha_before != EXPECTED_RAW_SHA256:
        raise RuntimeError(f"Raw STL SHA-256 mismatch: {sha_before} != {EXPECTED_RAW_SHA256}")
    print(f"[0/4] Verified read-only Raw Master SHA-256: {sha_before[:16]}...")

    # 1. PyMeshLab high-detail curvature-preserving split & decimation
    c1_dec_stl = tmp_dir / "comp1_455k_raw.stl"
    c2_dec_stl = tmp_dir / "comp2_290k_raw.stl"
    c1_sealed_stl = tmp_dir / "comp1_455k_sealed.stl"
    c2_sealed_stl = tmp_dir / "comp2_290k_sealed.stl"
    v1_master_stl = final_dir / "Genshin_Istaroth_v1.stl"
    force_rebuild = "--rebuild" in sys.argv

    if not force_rebuild and c1_dec_stl.exists() and c2_dec_stl.exists() and v1_master_stl.exists():
        print("[1/4] Reusing cached high-detail PyMeshLab splits (pass --rebuild to regenerate)...")
    else:
        print("[1/4] Splitting & curvature-preserving decimating raw 5.0M-tri mesh in PyMeshLab...")
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(str(raw_stl))
        ms.meshing_remove_connected_component_by_face_number(mincomponentsize=100)
        ms.generate_splitting_by_connected_components()

        # Comp 1 -> 455k tris for Part 1 + Part 2
        ms.set_current_mesh(1)
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=455_000,
            qualitythr=0.5,
            preserveboundary=True,
            preservenormal=True,
            planarquadric=True,
        )
        ms.save_current_mesh(str(c1_dec_stl))
        print(f"  Saved Comp 1 high-detail ({ms.current_mesh().face_number():,} tris)")

        # Comp 2 -> 290k tris for Part 3 + Part 4 (x5)
        ms.set_current_mesh(2)
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=290_000,
            qualitythr=0.5,
            preserveboundary=True,
            preservenormal=True,
            planarquadric=True,
        )
        ms.save_current_mesh(str(c2_dec_stl))
        print(f"  Saved Comp 2 high-detail ({ms.current_mesh().face_number():,} tris)")

        # Also build combined 420k-tri Genshin_Istaroth_v1.stl full-statue reference master
        ms_v1 = pymeshlab.MeshSet()
        ms_v1.load_new_mesh(str(c1_dec_stl))
        ms_v1.meshing_decimation_quadric_edge_collapse(targetfacenum=300_000, preserveboundary=True, preservenormal=True)
        ms_v1.load_new_mesh(str(c2_dec_stl))
        ms_v1.meshing_decimation_quadric_edge_collapse(targetfacenum=120_000, preserveboundary=True, preservenormal=True)
        ms_v1.generate_by_merging_visible_meshes()
        if v1_master_stl.exists():
            os.chmod(v1_master_stl, stat.S_IWRITE)
        ms_v1.save_current_mesh(str(v1_master_stl))
        os.chmod(v1_master_stl, stat.S_IREAD)
        print(f"  Locked reference Genshin_Istaroth_v1.stl ({ms_v1.current_mesh().face_number():,} tris)")

    # 2. Surgical 2-Manifold Watertight Sealing in Headless Blender 5.2 + Kissing-Edge Unpinch
    blend_out = work_dir / "Genshin_Istaroth_Resin_Kit_Working.blend"
    need_blender_seal = force_rebuild or (not c1_sealed_stl.exists()) or (not c2_sealed_stl.exists())
    if not need_blender_seal:
        print("[2/4] Checking cached Blender-sealed STLs & unpinching any 4-face kissing edge...")
    else:
        blender_seal_py = tmp_dir / "_blender_seal.py"
        blender_seal_py.write_text(
            f"""import sys, bpy, bmesh
sys.path.insert(0, r"{SCRIPT_DIR}")
from manifold_seal_utils import ensure_bmesh_watertight

bpy.ops.wm.read_factory_settings(use_empty=True)

for in_p, out_p, nm in [
    (r"{c1_dec_stl}", r"{c1_sealed_stl}", "Comp1_Character_Base_Support"),
    (r"{c2_dec_stl}", r"{c2_sealed_stl}", "Comp2_Halo_And_Ornaments"),
]:
    bpy.ops.wm.stl_import(filepath=in_p)
    obj = bpy.context.selected_objects[0]
    obj.name = nm
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    n_open, n_nm = ensure_bmesh_watertight(bm)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    print(f"[Blender Seal] {{nm}}: faces={{len(bm.faces):,}}, open={{n_open}}, nonman={{n_nm}}")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=out_p, export_selected_objects=True)

bpy.ops.wm.save_as_mainfile(filepath=r"{blend_out}")
print("SAVED BLEND:", r"{blend_out}")
""",
            encoding="utf-8",
        )
        print("[2/4] Sealing Comp 1 & Comp 2 to exact 2-manifold in Headless Blender 5.2...")
        subprocess.run(
            [str(BLENDER_EXE), "--background", "--factory-startup", "--python", str(blender_seal_py)],
            check=True,
        )

    for sp in (c1_sealed_stl, c2_sealed_stl):
        aud = audit_stl_watertight(sp)
        if not aud["is_closed_manifold"] and aud["open_edges"] == 0 and aud["nonmanifold_edges"] > 0:
            aud = unpinch_stl_kissing_edges(sp)
        print(f"  Audit {sp.name}: {aud}")
        if not aud["is_closed_manifold"]:
            raise RuntimeError(f"Sealed intermediate mesh not closed 2-manifold: {sp.name} -> {aud}")

    # 3. Exact C++ manifold3d 4-Part Resin Breakdown & Precision Keyed Joints
    print("[3/4] Running C++ manifold3d 4-part resin breakdown & keyed joint assembly...")
    m_c1 = load_stl_to_manifold(c1_sealed_stl)
    m_c2 = load_stl_to_manifold(c2_sealed_stl)

    # --- 3A. Split Comp 1 into Part 1 (Character & Base) and Part 2 (Transparent Support) ---
    Z_FOOT_SPLIT = 29.40
    FOOT_CX, FOOT_CY = -0.15, 32.00
    # Thin horizontal separation wafer at the isolated I-beam foot (X in [-3.70, 3.45], Y in [25.50, 39.00])
    # Verified on Z=29.40 cross-section: C-arc loops are X=[-3.02..2.81], Y=[26.28..37.71]; hair/rock starts at X<=-5.38 & X>=+3.84!
    foot_wafer = manifold3d.Manifold.cube((7.15, 13.50, 0.16), False).translate((-3.70, 25.50, Z_FOOT_SPLIT - 0.08))
    m_c1_split = m_c1 - foot_wafer
    tm_c1_split = manifold_to_trimesh(m_c1_split)
    c1_islands = sorted([c for c in tm_c1_split.split(only_watertight=False) if len(c.faces) > 500], key=lambda c: len(c.faces), reverse=True)
    if len(c1_islands) != 2:
        raise RuntimeError(f"Expected 2 clean components after C-arc foot split, got {len(c1_islands)}")

    m_part1 = manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(c1_islands[0].vertices, dtype=np.float32),
            tri_verts=np.asarray(c1_islands[0].faces, dtype=np.uint32),
        )
    )
    m_part2 = manifold3d.Manifold(
        manifold3d.Mesh(
            vert_properties=np.asarray(c1_islands[1].vertices, dtype=np.float32),
            tri_verts=np.asarray(c1_islands[1].faces, dtype=np.uint32),
        )
    )
    print(f"  Isolated Part 1 ({m_part1.num_tri():,} tris) & Part 2 Clear Support ({m_part2.num_tri():,} tris)")

    # True Part 1 bottom at Z = 0.04 mm -> 0.00 mm + Recessed Ø44 x 1.15 mm Medallion + @cosplaydad3d Shield
    base_trim = manifold3d.Manifold.cube((200.0, 200.0, 4.0), True).translate((0.0, 0.0, -1.96))
    m_part1 = m_part1 - base_trim  # Bottom plane now sits flat at Z = +0.04 mm

    MEDALLION_Z = 1.19  # 1.15 mm recessed pocket above Z=0.04 bottom plane
    medallion_pocket = make_extruded_polygon_prism(
        circle_poly(22.5, 72),
        z0=-0.50,
        z1=MEDALLION_Z,
        top_chamfer=1.15,
    )
    m_part1 = m_part1 - medallion_pocket

    # Embed @cosplaydad3d Primary Armorer's Shield ('COSPLAY / DAD 3D') onto recessed ceiling Z = MEDALLION_Z
    # Viewed from -Z looking toward +Z (upside down under pedestal): rotate cutter 180 deg around X so +Z air cap points -Z!
    stamp_stl = tmp_dir / "cosplaydad_full_shield_cutter.stl"
    write_vgroove_cutter_stl(stamp_stl, kind="full", shield_width_mm=28.0, max_depth_mm=0.72)
    m_stamp = load_stl_to_manifold(stamp_stl)
    # Local cutter carves into Z < 0 with open air Z > 0. Rotating 180° around X flips Z -> -Z (so it carves into Z > MEDALLION_Z, air in Z < MEDALLION_Z)
    # and keeps left-to-right (+X) reading readable when flipping the statue upside-down around X!
    m_stamp_placed = m_stamp.rotate((180.0, 0.0, 180.0)).translate((0.0, 0.0, MEDALLION_Z))
    m_part1 = m_part1 - m_stamp_placed

    # Engineer Bottom Base <-> Clear Support Joint at (FOOT_CX, FOOT_CY, Z_FOOT_SPLIT)
    # 1) Smooth seat collar on Part 1 (`Z = 27.2 .. Z_FOOT_SPLIT`) + Mortise Socket (`4.22 x 8.22 mm`, `4.75 mm` deep, `0.11 mm/side` resin clearance)
    seat_pad_poly = [(FOOT_CX + x, FOOT_CY + y) for x, y in asym_keyed_rect_poly(6.20, 11.80, r_corner=1.10, front_key_bevel=1.40)]
    m_part1_collar = make_extruded_polygon_prism(seat_pad_poly, z0=27.00, z1=Z_FOOT_SPLIT, top_chamfer=0.25)
    # Trim any micro-protrusion of foot stub above Z_FOOT_SPLIT inside the isolated foot zone
    foot_leveler = manifold3d.Manifold.cube((7.15, 13.50, 1.50), False).translate((-3.70, 25.50, Z_FOOT_SPLIT))
    mortise_poly = [(FOOT_CX + x, FOOT_CY + y) for x, y in asym_keyed_rect_poly(4.22, 8.22, r_corner=0.76, front_key_bevel=1.22)]
    m_part1_mortise = make_extruded_polygon_prism(mortise_poly, z0=Z_FOOT_SPLIT - 4.75, z1=Z_FOOT_SPLIT + 0.50)
    m_part1 = keep_largest_manifold_island((m_part1 - foot_leveler + m_part1_collar) - m_part1_mortise)

    # 2) Matching Shoulder Collar + Keyed Tenon on Part 2 (`4.00 x 8.00 mm`, `4.40 mm` deep, `0.45 mm` lead-in chamfer)
    #    4.40 mm tenon clears the Z_FOOT_SPLIT rim at dz = +4.60 mm with 0.0000 mm^3 crown/hair contact!
    Z_P2_BOT_SHOULDER = Z_FOOT_SPLIT + 0.08  # 0.08 mm UV-bleed Z-shoulder relief
    p2_bot_collar_poly = [(FOOT_CX + x, FOOT_CY + y) for x, y in asym_keyed_rect_poly(5.75, 11.40, r_corner=0.95, front_key_bevel=1.30)]
    m_p2_bot_collar = make_extruded_polygon_prism(p2_bot_collar_poly, z0=Z_P2_BOT_SHOULDER, z1=Z_P2_BOT_SHOULDER + 1.15, top_chamfer=0.45)
    tenon_bot_poly = [(FOOT_CX + x, FOOT_CY + y) for x, y in asym_keyed_rect_poly(4.00, 8.00, r_corner=0.65, front_key_bevel=1.15)]
    m_p2_bot_tenon = make_extruded_polygon_prism(tenon_bot_poly, z0=Z_FOOT_SPLIT - 4.40, z1=Z_P2_BOT_SHOULDER + 0.20, bot_chamfer=0.45)
    # Clean flat underside shoulder on Part 2 at Z_P2_BOT_SHOULDER before adding tenon
    p2_under_trim = manifold3d.Manifold.cube((8.0, 14.2, 2.2), True).translate((FOOT_CX, FOOT_CY, Z_P2_BOT_SHOULDER - 1.1))
    m_part2 = (m_part2 - p2_under_trim) + m_p2_bot_collar + m_p2_bot_tenon

    # 3) Engineer Top Clear Support <-> Inner Halo Ring Joint at (TOP_CX, TOP_CY, Z_TOP_SEAT)
    TOP_CX, TOP_CY = -0.20, -33.10
    Z_TOP_SEAT = 125.75  # Clears tilted -X underside of Inner Halo Ring (125.99mm at X=-3.5mm) cleanly!
    # Trim any micro-tip of raw Part 2 above Z_TOP_SEAT inside saddle zone
    p2_top_trim = manifold3d.Manifold.cube((9.0, 10.0, 2.5), True).translate((TOP_CX, TOP_CY, Z_TOP_SEAT + 1.25))
    # Reinforced clear-resin saddle pad on Part 2 (`Z = 124.20 .. 125.75`, stiffening knife tip)
    top_pad_p2_poly = [(TOP_CX + x, TOP_CY + y) for x, y in asym_keyed_rect_poly(6.40, 7.00, r_corner=1.45, front_key_bevel=1.45)]
    m_p2_top_saddle = make_extruded_polygon_prism(top_pad_p2_poly, z0=124.20, z1=Z_TOP_SEAT, bot_chamfer=0.65)
    # Upward D-keyed tenon peg on Part 2 (`3.20 mm X x 4.20 mm Y`, flat facing -Y, `3.75 mm` tall -> Z = 129.50 mm)
    top_tenon_poly = [(TOP_CX + x, TOP_CY + y) for x, y in d_key_oval_poly(2.10, 1.60, flat_dir_angle_rad=-0.5 * math.pi, flat_fraction=0.68)]
    m_p2_top_tenon = make_extruded_polygon_prism(top_tenon_poly, z0=Z_TOP_SEAT - 0.20, z1=Z_TOP_SEAT + 3.75, top_chamfer=0.35)
    m_part2 = keep_largest_manifold_island((m_part2 - p2_top_trim) + m_p2_top_saddle + m_p2_top_tenon)

    # --- 3B. Split Comp 2 into Part 3 (Halo Ring Assembly) and Part 4 (5 Ornaments / Pendants) ---
    # Verified bullseye eyelet apex centers & split planes from raw 5.0M-tri mesh:
    HALO_CENTER_XY = (-5.04, 0.07)
    ORNAMENT_SPECS = [
        # (slug, title, apex_x, apex_y, z_eyelet_max, z_halo_min)
        ("Part4A_Ornament1_Front_Moon",      "Ornament 1 (Front Crescent Moon)",      2.78, -56.34, 129.69, 130.09),
        ("Part4B_Ornament2_FrontRight_Eye",  "Ornament 2 (Front-Right Celestial Eye)",22.97, -48.98, 133.08, 133.49),
        ("Part4C_Ornament3_Right_Spear",     "Ornament 3 (Right Time Spear)",        48.34,   8.81, 144.22, 144.68),
        ("Part4D_Ornament4_Rear_Cross",      "Ornament 4 (Rear Astral Cross)",       -7.24,  58.84, 126.59, 126.99),
        ("Part4E_Ornament5_Left_Star",       "Ornament 5 (Left Starburst Medallion)",-60.07,  4.95, 107.59, 108.00),
    ]

    halo_trim_union = None
    halo_boss_add_union = None
    halo_socket_sub_union = None
    ornament_manifolds: list[tuple[str, str, manifold3d.Manifold, tuple[float, float, float]]] = []

    for idx, (slug, title, ax, ay, z_emax, z_hmin) in enumerate(ORNAMENT_SPECS, start=1):
        # Outward radial unit vector (ux, uy) and tangential unit vector (tx, ty)
        rx, ry = ax - HALO_CENTER_XY[0], ay - HALO_CENTER_XY[1]
        rl = math.hypot(rx, ry)
        ux, uy = rx / rl, ry / rl
        tx, ty = -uy, ux
        rad_angle = math.atan2(uy, ux)

        z_seat = round(z_emax - 0.14, 3)  # Clean flat shoulder right at the top crown of the lower eyelet ring!

        def rt_rect_poly(r0: float, r1: float, t0: float, t1: float) -> list[tuple[float, float]]:
            corners_rt = [(r0, t0), (r1, t0), (r1, t1), (r0, t1)]
            return [(ax + r * ux + t * tx, ay + r * uy + t * ty) for r, t in corners_rt]

        # 1. Extract Pendant + 100% intact open-center Circular Lower Eyelet Ring:
        #    - Lower large cylinder below the eyelet ring (`Z < z_emax - 4.70`) captures the full ornament body
        #    - Tangential eyelet box (`r in [-1.55, +1.55]`, `t in [-3.15, +3.15]`, `Z in [z_emax - 4.90, z_seat]`)
        #      captures the full 5.0mm circular lower eyelet ring while excluding the Halo Ring & outer clasp legs
        #    - Subtract `clasp_uwire_box` (`r in [-3.80, +3.80]`, `t in [-1.06, +1.06]`, `Z in [z_emax - 2.65, z_emax + 1.0]`)
        #      which excises ONLY the dipping U-wire of the upper clasp passing through the eyelet's center hole!
        lower_body_cyl = make_extruded_polygon_prism([(ax + x, ay + y) for x, y in circle_poly(13.5, 48)], z0=50.0, z1=z_emax - 4.65)
        if idx == 2:
            # Orn 2's eyelet sits diagonally below a high clasp hook (no dipping U-wire inside Orn 2's hole!)
            eyelet_slab = make_extruded_polygon_prism(rt_rect_poly(-2.85, 2.85, -3.50, 3.50), z0=z_emax - 5.10, z1=z_seat)
            pendant_selector = lower_body_cyl + eyelet_slab
        else:
            eyelet_slab = make_extruded_polygon_prism(rt_rect_poly(-1.65, 1.65, -3.25, 3.25), z0=z_emax - 4.95, z1=z_seat)
            # Strictly inside the open center hole (z_emax - 3.25 .. z_emax - 1.35) so the solid top arch stays 100% unbroken!
            clasp_uwire_cutter = make_extruded_polygon_prism(rt_rect_poly(-4.20, 4.20, -1.02, 1.02), z0=z_emax - 3.25, z1=z_emax - 1.35)
            pendant_selector = (lower_body_cyl + eyelet_slab) - clasp_uwire_cutter

        m_orn = keep_largest_manifold_island(m_c2 ^ pendant_selector)

        # Add smooth root pad (`Z = z_seat - 0.55 .. z_seat`, strictly above the open eyelet hole `Z_hole_top ~ z_emax - 1.25`!)
        # + Radially-keyed D-pin (`1.66 x 1.88 mm`, `2.35 mm` tall -> `Z = z_seat .. z_seat + 2.35`, `0.25 mm` top chamfer)
        orn_root_poly = [(ax + x, ay + y) for x, y in d_key_oval_poly(1.06, 1.18, flat_dir_angle_rad=rad_angle, flat_fraction=0.74)]
        m_orn_root = make_extruded_polygon_prism(orn_root_poly, z0=z_seat - 0.58, z1=z_seat + 0.05, bot_chamfer=0.22)
        orn_pin_poly = [(ax + x, ay + y) for x, y in d_key_oval_poly(0.83, 0.94, flat_dir_angle_rad=rad_angle, flat_fraction=0.68)]
        m_orn_pin = make_extruded_polygon_prism(orn_pin_poly, z0=z_seat - 0.10, z1=z_seat + 2.35, top_chamfer=0.25)
        m_orn = keep_largest_manifold_island(m_orn + m_orn_root + m_orn_pin)

        ornament_manifolds.append((slug, title, m_orn, (ax, ay, z_seat)))
        print(f"  Isolated {slug}: {m_orn.num_tri():,} tris (pin @ ({ax:.2f}, {ay:.2f}), z_seat={z_seat:.2f})")

        # 2. Trim everything belonging to Pendant i + dipping U-wire below `z_seat + 0.08` off the Halo Ring Assembly,
        #    and add sculpted `Ø3.75 mm` chamfered clasp socket boss + `0.10 mm/side` blind D-keyed socket (`2.60 mm` deep)!
        z_halo_boss_bot = round(z_seat + 0.08, 3)  # 0.08 mm Z-shoulder clearance above pendant eyelet crown
        halo_trim_i = lower_body_cyl + make_extruded_polygon_prism(
            [(ax + x, ay + y) for x, y in circle_poly(4.25, 40)],
            z0=z_emax - 5.00,
            z1=z_halo_boss_bot,
        )
        halo_trim_i = halo_trim_i + make_extruded_polygon_prism(rt_rect_poly(-1.60, 1.60, -3.25, 3.25), z0=z_seat - 0.05, z1=z_emax + 0.08)

        boss_poly = [(ax + x, ay + y) for x, y in circle_poly(1.88, 44)]  # Ø3.76 mm sculpted jewel socket collar
        m_boss_i = make_extruded_polygon_prism(boss_poly, z0=z_halo_boss_bot, z1=z_hmin + 3.30, bot_chamfer=0.35, top_chamfer=0.45)

        # Socket: +0.10 mm/side clearance around (0.83, 0.94) pin -> (0.93, 1.04) = 1.86 x 2.08 mm, depth to z_seat + 2.65 mm
        sock_poly = [(ax + x, ay + y) for x, y in d_key_oval_poly(0.93, 1.04, flat_dir_angle_rad=rad_angle, flat_fraction=0.68)]
        m_sock_i = make_extruded_polygon_prism(sock_poly, z0=z_seat - 0.30, z1=z_seat + 2.65)

        halo_trim_union = halo_trim_i if halo_trim_union is None else (halo_trim_union + halo_trim_i)
        halo_boss_add_union = m_boss_i if halo_boss_add_union is None else (halo_boss_add_union + m_boss_i)
        halo_socket_sub_union = m_sock_i if halo_socket_sub_union is None else (halo_socket_sub_union + m_sock_i)

    # Add Inner-Halo-Ring underside mounting boss & blind D-socket for Part 2 Clear Support at (TOP_CX, TOP_CY, Z_TOP_SEAT + 0.08)
    Z_HALO_BOSS_BOT = Z_TOP_SEAT + 0.08
    halo_support_boss_poly = [(TOP_CX + x, TOP_CY + y) for x, y in asym_keyed_rect_poly(7.40, 8.20, r_corner=1.75, front_key_bevel=1.75)]
    # Top of Inner Halo Ring at (TOP_CX, TOP_CY) is Z = 131.2..131.9 mm; boss stops at Z = 130.75 mm so top show face stays 100% untouched!
    m_halo_support_boss = make_extruded_polygon_prism(
        halo_support_boss_poly,
        z0=Z_HALO_BOSS_BOT,
        z1=130.75,
        bot_chamfer=0.45,
        top_chamfer=0.40,
    )
    halo_under_leveler = manifold3d.Manifold.cube((8.4, 9.2, 2.0), True).translate((TOP_CX, TOP_CY, Z_HALO_BOSS_BOT - 1.0))
    # Socket for Part 2's (2.10, 1.60) D-peg with +0.10 mm/side MSLA resin clearance -> (2.20, 1.70) = 3.40 x 4.40 mm, ceiling Z = Z_TOP_SEAT + 4.05 mm
    halo_support_sock_poly = [(TOP_CX + x, TOP_CY + y) for x, y in d_key_oval_poly(2.20, 1.70, flat_dir_angle_rad=-0.5 * math.pi, flat_fraction=0.68)]
    m_halo_support_sock = make_extruded_polygon_prism(halo_support_sock_poly, z0=Z_TOP_SEAT - 0.30, z1=Z_TOP_SEAT + 4.05)

    m_part3 = keep_largest_manifold_island(
        (((m_c2 - halo_trim_union) - halo_under_leveler) + halo_boss_add_union + m_halo_support_boss)
        - (halo_socket_sub_union + m_halo_support_sock)
    )
    print(f"  Assembled Part 3 Halo Ring Assembly: {m_part3.num_tri():,} tris")

    # --- 3C. Quantitative Assembled Collision / Overlap Check BEFORE shifting Z_min to 0 ---
    # In exact assembled world coordinates (m_part1, m_part2, m_part3, and ornament_manifolds):
    # Every peg-to-socket joint must have ZERO solid interference (`(PartA ^ PartB).volume() == 0`)!
    print("[4/4] Running 3D Solid Interference, Vertical Insertion-Sweep & Watertightness Audits...")
    joint_pairs = [
        ("Part1_Base <-> Part2_ClearSupport", m_part1, m_part2),
        ("Part2_ClearSupport <-> Part3_Halo", m_part2, m_part3),
        ("Part1_Base <-> Part3_Halo", m_part1, m_part3),
    ]
    for slug, _, m_orn, _ in ornament_manifolds:
        joint_pairs.append((f"Part3_Halo <-> {slug}", m_part3, m_orn))
        joint_pairs.append((f"Part1_Base <-> {slug}", m_part1, m_orn))

    for label, ma, mb in joint_pairs:
        inter = ma ^ mb
        vol = manifold_to_trimesh(inter).volume if inter.num_tri() > 0 else 0.0
        print(f"  [Interference Check] {label}: overlap_tris={inter.num_tri()}, overlap_vol={vol:.5f} mm^3")
        if vol > 0.005:
            raise RuntimeError(f"3D solid interference detected on {label}: {vol:.4f} mm^3!")

    # Also verify Part 2 vertical drop-in insertion sweep (`dz = +0.2 .. +4.65 mm` along +Z clears 4.40mm tenon, then rearward `+Y` withdrawal) against Part 1!
    for dz_test in [0.5, 1.5, 3.0, 4.2, 4.65]:
        inter_z = m_part1 ^ m_part2.translate((0.0, 0.0, dz_test))
        vol_z = manifold_to_trimesh(inter_z).volume if inter_z.num_tri() > 0 else 0.0
        if vol_z > 0.005:
            raise RuntimeError(f"Part 2 vertical insertion blocked at dz=+{dz_test}mm (vol={vol_z:.4f} mm^3)!")
    for dy_test in [2.0, 6.0, 15.0, 30.0, 50.0]:
        inter_y = m_part1 ^ m_part2.translate((0.0, dy_test, 4.65))
        vol_y = manifold_to_trimesh(inter_y).volume if inter_y.num_tri() > 0 else 0.0
        if vol_y > 0.005:
            raise RuntimeError(f"Part 2 rearward withdrawal blocked at dz=+4.65, dy=+{dy_test}mm (vol={vol_y:.4f} mm^3)!")
    print("  [Kinematics PASS] Part 2 Clear Support drops straight into Part 1 with 0.000 mm hair/crown collision!")

    # Save assembled-space preview STLs in tmp_dir for our multi-angle Assembled & Exploded Studio Render verification!
    save_clean_manifold_stl(m_part1, tmp_dir / "assembled_part1.stl", shift_z_to_zero=False)
    save_clean_manifold_stl(m_part2, tmp_dir / "assembled_part2.stl", shift_z_to_zero=False)
    save_clean_manifold_stl(m_part3, tmp_dir / "assembled_part3.stl", shift_z_to_zero=False)
    for idx, (slug, _, m_orn, _) in enumerate(ornament_manifolds, start=1):
        save_clean_manifold_stl(m_orn, tmp_dir / f"assembled_orn{idx}.stl", shift_z_to_zero=False)

    # --- 3D. Export Final Watertight Print-Ready STLs (`Z_min = 0.00 mm`) into `05_Final_STL_Under500k/` ---
    exports = {}
    p1_out = final_dir / "Genshin_Istaroth_Part1_Character_And_Base_GreyResin_mm.stl"
    p2_out = final_dir / "Genshin_Istaroth_Part2_Transparent_Support_ClearResin_mm.stl"
    p3_out = final_dir / "Genshin_Istaroth_Part3_Halo_Ring_Assembly_mm.stl"
    p4_set_out = final_dir / "Genshin_Istaroth_Part4_Ornaments_All5_Set_mm.stl"

    exports[p1_out.name] = save_clean_manifold_stl(m_part1, p1_out, shift_z_to_zero=True)
    exports[p2_out.name] = save_clean_manifold_stl(m_part2, p2_out, shift_z_to_zero=True)
    exports[p3_out.name] = save_clean_manifold_stl(m_part3, p3_out, shift_z_to_zero=True)

    # Export each individual ornament centered in XY with Z_min = 0.00 mm, AND combine all 5 into Part4_Ornaments_All5_Set_mm.stl
    set_pieces = []
    spacing_x = 18.0
    for idx, (slug, title, m_orn, (ax, ay, _)) in enumerate(ornament_manifolds):
        tm_o = manifold_to_trimesh(m_orn)
        z_min_o = float(tm_o.vertices[:, 2].min())
        # Center XY around (0,0) and place Z_min at 0.00
        m_orn_centered = m_orn.translate((-ax, -ay, -z_min_o))
        indiv_out = final_dir / f"Genshin_Istaroth_{slug}_mm.stl"
        exports[indiv_out.name] = save_clean_manifold_stl(m_orn_centered, indiv_out, shift_z_to_zero=True)

        # Also place along X = (-2 .. +2) * 18 mm in Part4_Ornaments_All5_Set_mm.stl
        x_slot = (idx - 2) * spacing_x
        set_pieces.append(m_orn_centered.translate((x_slot, 0.0, 0.0)))

    m_part4_set = set_pieces[0]
    for sp in set_pieces[1:]:
        m_part4_set = m_part4_set + sp
    exports[p4_set_out.name] = save_clean_manifold_stl(m_part4_set, p4_set_out, shift_z_to_zero=True)

    # Verify Raw Master SHA-256 remained 100% untouched
    sha_after = hashlib.sha256(raw_stl.read_bytes()).hexdigest()
    if sha_after != EXPECTED_RAW_SHA256:
        raise RuntimeError("Raw master SHA-256 changed after build!")

    print("\n=== MW_80 GENSHIN ISTAROTH 4-PART RESIN KIT SUMMARY ===")
    for fn, meta in exports.items():
        print(
            f"  [PASS] {fn}: {meta['triangles']:,} tris | extents={meta['extents_mm']} mm "
            f"| open={meta['open_edges']} | nonman={meta['nonmanifold_edges']} | deg={meta['degenerate_tris']}"
        )
    print(f"Completed in {time.time() - t_start:.1f}s (Raw Master SHA-256 verified intact).")


if __name__ == "__main__":
    main()
