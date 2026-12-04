#!/usr/bin/env python3
r"""
High-Speed Batch STL Generator for Customizable Hype Chain Links (`v1`, `v2`, `v4`)
===================================================================================
Generates all categorized pre-made MakerWorld `.stl` packs (`50` STLs per version =
`150` STLs total across `v1`, `v2`, and `v4`) inside a single headless Blender session
per version, using exact 2D Euclidean morphological closing (`< 15 ms` per word) +
Blender 5.2 C++ `MANIFOLD` booleans (`~0.35 s` per STL, `0` non-manifold edges!).

Categories generated inside `<version_dir>/PreMade_STLs/`:
  - `00_Plain_Matching_Link/` (`HypeChain_<ver>_PLAIN_NoText.stl`)
  - `01_Sports_Hype_And_Dugout/` (16 words)
  - `02_Youth_And_Pro_Mascots/` (14 words)
  - `03_Pro_Fanbase_Favorites/` (10 words)
  - `04_Family_Coaches_And_Kids/` (10 words)

Usage:
  python c:\P\CosplayDad3D\scripts\batch_generate_hype_chain_words.py --version v1
  python c:\P\CosplayDad3D\scripts\batch_generate_hype_chain_words.py --version v2
  python c:\P\CosplayDad3D\scripts\batch_generate_hype_chain_words.py --version v4
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


# Complete Curated Word Catalog (`(category_folder, file_slug, display_text)`)
WORD_CATALOG: list[tuple[str, str, str]] = [
    # 00: Plain Matching No-Text Link (matches exact thickness/profile of each version!)
    ("00_Plain_Matching_Link", "PLAIN_NoText", ""),

    # 01: Dugout / Sideline Award Chain Words (16)
    ("01_Sports_Hype_And_Dugout", "MVP",       "MVP"),
    ("01_Sports_Hype_And_Dugout", "GOAT",      "GOAT"),
    ("01_Sports_Hype_And_Dugout", "HUSTLE",    "HUSTLE"),
    ("01_Sports_Hype_And_Dugout", "CHAMPS",    "CHAMPS"),
    ("01_Sports_Hype_And_Dugout", "CHAMP",     "CHAMP"),
    ("01_Sports_Hype_And_Dugout", "CLUTCH",    "CLUTCH"),
    ("01_Sports_Hype_And_Dugout", "DINGER",    "DINGER"),
    ("01_Sports_Hype_And_Dugout", "DINGERS",   "DINGERS"),
    ("01_Sports_Hype_And_Dugout", "HOME_RUN",  "HOME RUN"),
    ("01_Sports_Hype_And_Dugout", "BALLER",    "BALLER"),
    ("01_Sports_Hype_And_Dugout", "BEAST",     "BEAST"),
    ("01_Sports_Hype_And_Dugout", "LOCKDOWN",  "LOCKDOWN"),
    ("01_Sports_Hype_And_Dugout", "ALL_STAR",  "ALL STAR"),
    ("01_Sports_Hype_And_Dugout", "LEGEND",    "LEGEND"),
    ("01_Sports_Hype_And_Dugout", "WINNER",    "WINNER"),
    ("01_Sports_Hype_And_Dugout", "NUMBER_1",  "#1"),

    # 02: Double-Duty Youth League + Pro Mascots (14)
    ("02_Youth_And_Pro_Mascots", "EAGLES",   "EAGLES"),
    ("02_Youth_And_Pro_Mascots", "WARRIORS", "WARRIORS"),
    ("02_Youth_And_Pro_Mascots", "LIONS",    "LIONS"),
    ("02_Youth_And_Pro_Mascots", "TIGERS",   "TIGERS"),
    ("02_Youth_And_Pro_Mascots", "BEARS",    "BEARS"),
    ("02_Youth_And_Pro_Mascots", "PANTHERS", "PANTHERS"),
    ("02_Youth_And_Pro_Mascots", "HAWKS",    "HAWKS"),
    ("02_Youth_And_Pro_Mascots", "RAVENS",   "RAVENS"),
    ("02_Youth_And_Pro_Mascots", "BRONCOS",  "BRONCOS"),
    ("02_Youth_And_Pro_Mascots", "VIKINGS",  "VIKINGS"),
    ("02_Youth_And_Pro_Mascots", "RAIDERS",  "RAIDERS"),
    ("02_Youth_And_Pro_Mascots", "GIANTS",   "GIANTS"),
    ("02_Youth_And_Pro_Mascots", "FALCONS",  "FALCONS"),
    ("02_Youth_And_Pro_Mascots", "BULLS",    "BULLS"),

    # 03: Heavy-Hitter Pro Tailgate Fanbases (10)
    ("03_Pro_Fanbase_Favorites", "CHIEFS",   "CHIEFS"),
    ("03_Pro_Fanbase_Favorites", "BILLS",    "BILLS"),
    ("03_Pro_Fanbase_Favorites", "PACKERS",  "PACKERS"),
    ("03_Pro_Fanbase_Favorites", "STEELERS", "STEELERS"),
    ("03_Pro_Fanbase_Favorites", "COWBOYS",  "COWBOYS"),
    ("03_Pro_Fanbase_Favorites", "49ERS",    "49ERS"),
    ("03_Pro_Fanbase_Favorites", "DODGERS",  "DODGERS"),
    ("03_Pro_Fanbase_Favorites", "YANKEES",  "YANKEES"),
    ("03_Pro_Fanbase_Favorites", "PHILLIES", "PHILLIES"),
    ("03_Pro_Fanbase_Favorites", "BRAVES",   "BRAVES"),

    # 04: Coaches, Family & Kid/Party Favorites (10)
    ("04_Family_Coaches_And_Kids", "COACH",     "COACH"),
    ("04_Family_Coaches_And_Kids", "DAD",       "DAD"),
    ("04_Family_Coaches_And_Kids", "KING",      "KING"),
    ("04_Family_Coaches_And_Kids", "QUEEN",     "QUEEN"),
    ("04_Family_Coaches_And_Kids", "BOSS",      "BOSS"),
    ("04_Family_Coaches_And_Kids", "2026",      "2026"),
    ("04_Family_Coaches_And_Kids", "SIX_SEVEN", "SIX SEVEN"),
    ("04_Family_Coaches_And_Kids", "67",        "67"),
    ("04_Family_Coaches_And_Kids", "BRUH",      "BRUH"),
    ("04_Family_Coaches_And_Kids", "RIZZ",      "RIZZ"),
]

VERSION_FOLDER_MAP = {
    "v1": "v1_Curved_Stadium_Link",
    "v2": "v2_Octagon_Curved_Text_Section",
    "v4": "v4_Octagon_Flush_Chamfered_Text",
}


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root

    parser = argparse.ArgumentParser(description="Batch-generate Hype Chain word STLs inside headless Blender.")
    parser.add_argument("--version", choices=["v1", "v2", "v4"], required=True)
    parser.add_argument("--only-word", type=str, default="", help="Optional single word smoke test")
    args = parser.parse_args()

    drive_root = find_drive_root()
    ver_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail" / VERSION_FOLDER_MAP[args.version]
    premade_root = ver_dir / "PreMade_STLs"
    premade_root.mkdir(parents=True, exist_ok=True)

    items = WORD_CATALOG
    if args.only_word:
        items = [it for it in WORD_CATALOG if it[1].upper() == args.only_word.upper() or it[2].upper() == args.only_word.upper()]
        if not items:
            slug = "".join(c if c.isalnum() else "_" for c in args.only_word.strip()).upper()
            items = [("99_Custom", slug, args.only_word.strip())]

    cfg = {
        "version": args.version,
        "premade_root": str(premade_root),
        "items": items,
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
        res = subprocess.run(cmd, check=True)
        return res.returncode
    finally:
        Path(cfg_path).unlink(missing_ok=True)


# ============================================================================
# ULTRA-FAST 2D EUCLIDEAN MORPHOLOGICAL CLOSING + POLYGON CONTOUR TRACER
# ============================================================================
def dilate_disk_exact(mask, radius_px: float):
    """Exact 2D Euclidean disk dilation in pure vectorized NumPy (~6 ms on 240x850)."""
    import numpy as np

    h, w = mask.shape
    inf = 10_000_000
    dx = np.where(mask, 0, inf).astype(np.int32)
    for x in range(1, w):
        dx[:, x] = np.minimum(dx[:, x], dx[:, x - 1] + 1)
    for x in range(w - 2, -1, -1):
        dx[:, x] = np.minimum(dx[:, x], dx[:, x + 1] + 1)

    d2 = dx * dx
    best = d2.copy()
    r_int = int(math.ceil(radius_px))
    for dz in range(1, r_int + 1):
        dz2 = dz * dz
        best[dz:, :] = np.minimum(best[dz:, :], d2[:-dz, :] + dz2)
        best[:-dz, :] = np.minimum(best[:-dz, :], d2[dz:, :] + dz2)
    return best <= (radius_px * radius_px)


def erode_disk_exact(mask, radius_px: float):
    """Exact 2D Euclidean disk erosion via complement dilation."""
    return ~dilate_disk_exact(~mask, radius_px)


def rasterize_2d_tris(verts_xz, tris, x0: float, z0: float, px: float, w: int, h: int):
    import numpy as np

    mask = np.zeros((h, w), dtype=bool)
    for i0, i1, i2 in tris:
        ax, az = verts_xz[i0]
        bx, bz = verts_xz[i1]
        cx, cz = verts_xz[i2]

        ix0 = max(2, int(math.floor((min(ax, bx, cx) - x0) / px)))
        ix1 = min(w - 3, int(math.ceil((max(ax, bx, cx) - x0) / px)))
        iz0 = max(2, int(math.floor((min(az, bz, cz) - z0) / px)))
        iz1 = min(h - 3, int(math.ceil((max(az, bz, cz) - z0) / px)))
        if ix1 < ix0 or iz1 < iz0:
            continue

        xs = x0 + (np.arange(ix0, ix1 + 1, dtype=np.float64) + 0.5) * px
        zs = z0 + (np.arange(iz0, iz1 + 1, dtype=np.float64) + 0.5) * px
        gx, gz = np.meshgrid(xs, zs)

        e0 = (bx - ax) * (gz - az) - (bz - az) * (gx - ax)
        e1 = (cx - bx) * (gz - bz) - (cz - bz) * (gx - bx)
        e2 = (ax - cx) * (gz - cz) - (az - cz) * (gx - cx)
        inside = ((e0 >= -1e-9) & (e1 >= -1e-9) & (e2 >= -1e-9)) | (
            (e0 <= 1e-9) & (e1 <= 1e-9) & (e2 <= 1e-9)
        )
        mask[iz0 : iz1 + 1, ix0 : ix1 + 1] |= inside
    return mask


def trace_and_smooth_loops(mask, x0: float, z0: float, px: float) -> list[list[tuple[float, float]]]:
    """
    Extracts exact directed boundary loops of `mask` (CCW outer loops, CW hole loops),
    applies Taubin area-preserving curve smoothing, and returns clean 2D `(x, z)` polylines.
    """
    import numpy as np

    # Vectorized extraction of all 4 CCW grid boundary edge types
    m = mask
    bot_z, bot_x = np.where(m[1:-1, 1:-1] & (~m[:-2, 1:-1]))
    rig_z, rig_x = np.where(m[1:-1, 1:-1] & (~m[1:-1, 2:]))
    top_z, top_x = np.where(m[1:-1, 1:-1] & (~m[2:, 1:-1]))
    lef_z, lef_x = np.where(m[1:-1, 1:-1] & (~m[1:-1, :-2]))

    adj: dict[tuple[int, int], list[tuple[int, int]]] = {}

    def add_edges(xs, zs, dx0, dz0, dx1, dz1):
        for x, z in zip(xs.tolist(), zs.tolist()):
            ix, iz = x + 1, z + 1
            u = (ix + dx0, iz + dz0)
            v = (ix + dx1, iz + dz1)
            adj.setdefault(u, []).append(v)

    add_edges(bot_x, bot_z, 0, 0, 1, 0)
    add_edges(rig_x, rig_z, 1, 0, 1, 1)
    add_edges(top_x, top_z, 1, 1, 0, 1)
    add_edges(lef_x, lef_z, 0, 1, 0, 0)

    loops_mm: list[list[tuple[float, float]]] = []
    while adj:
        start = next(iter(adj))
        nxt_list = adj[start]
        curr = nxt_list.pop()
        if not nxt_list:
            del adj[start]

        ring = [start]
        prev = start
        while curr != start:
            ring.append(curr)
            c_list = adj[curr]
            if len(c_list) == 1:
                nxt = c_list.pop()
                del adj[curr]
            else:
                # Saddle corner: pick rightmost turn relative to incoming `(curr - prev)`
                dx_in = curr[0] - prev[0]
                dz_in = curr[1] - prev[1]
                # Right-turn vector in `(x, z)` is `(+dz_in, -dx_in)`
                best_idx = 0
                for idx_cand, cand in enumerate(c_list):
                    if (cand[0] - curr[0], cand[1] - curr[1]) == (dz_in, -dx_in):
                        best_idx = idx_cand
                        break
                nxt = c_list.pop(best_idx)
                if not c_list:
                    del adj[curr]
            prev, curr = curr, nxt

        if len(ring) < 8:
            continue

        arr = np.array([[x0 + vx * px, z0 + vz * px] for (vx, vz) in ring], dtype=np.float64)
        # 8 passes of Taubin (+0.45 / -0.47) zero-shrinkage smoothing
        for _ in range(8):
            arr = arr + 0.45 * (0.5 * (np.roll(arr, 1, axis=0) + np.roll(arr, -1, axis=0)) - arr)
            arr = arr - 0.47 * (0.5 * (np.roll(arr, 1, axis=0) + np.roll(arr, -1, axis=0)) - arr)

        if len(arr) >= 24:
            arr = arr[::2]
        loops_mm.append([(float(p[0]), float(p[1])) for p in arr])

    return loops_mm


def fill_interior_holes_2d(mask):
    """Flood-fills exterior False pixels from border so zero interior pinholes can exist."""
    import numpy as np
    from collections import deque

    h, w = mask.shape
    ext = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if not mask[0, x]:
            ext[0, x] = True
            q.append((0, x))
        if not mask[h - 1, x]:
            ext[h - 1, x] = True
            q.append((h - 1, x))
    for z in range(1, h - 1):
        if not mask[z, 0]:
            ext[z, 0] = True
            q.append((z, 0))
        if not mask[z, w - 1]:
            ext[z, w - 1] = True
            q.append((z, w - 1))

    # Fast row-run flood fill
    while q:
        cz, cx = q.popleft()
        for nz, nx in ((cz - 1, cx), (cz + 1, cx), (cz, cx - 1), (cz, cx + 1)):
            if 0 <= nz < h and 0 <= nx < w and not ext[nz, nx] and not mask[nz, nx]:
                ext[nz, nx] = True
                q.append((nz, nx))
    return ~ext


def build_extruded_xz_solid_from_loops(
    name: str,
    loops_xz: list[list[tuple[float, float]]],
    y_in: float,
    y_out: float,
):
    """
    Tessellates EACH outer loop independently so multi-word phrases (if disjoint)
    become clean separate manifold prisms rather than inverted holes!
    """
    import bpy
    import bmesh
    import mathutils

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    for lp in loops_xz:
        # Ensure strict CCW signed area in (x, z)
        area2 = 0.0
        m = len(lp)
        for j in range(m):
            x1, z1 = lp[j]
            x2, z2 = lp[(j + 1) % m]
            area2 += x1 * z2 - x2 * z1
        if area2 < 0.0:
            lp = list(reversed(lp))

        poly = [mathutils.Vector((x, z, 0.0)) for (x, z) in lp]
        tri_indices = mathutils.geometry.tessellate_polygon([poly])

        v_in = [bm.verts.new((x, y_in, z)) for (x, z) in lp]
        v_out = [bm.verts.new((x, y_out, z)) for (x, z) in lp]

        for i0, i1, i2 in tri_indices:
            if i0 != i1 and i1 != i2 and i2 != i0:
                try:
                    bm.faces.new([v_in[i0], v_in[i1], v_in[i2]])
                except ValueError:
                    pass
                try:
                    bm.faces.new([v_out[i2], v_out[i1], v_out[i0]])
                except ValueError:
                    pass

        for j in range(m):
            jn = (j + 1) % m
            try:
                bm.faces.new([v_in[j], v_in[jn], v_out[jn], v_out[j]])
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_word_and_bridged_halo_fast(
    word: str,
    font_obj,
    max_span_x: float,
    target_h: float,
    z_center: float,
    y_in_let: float,
    y_out_let: float,
    y_in_halo: float,
    y_out_halo: float,
    halo_margin: float,
    need_halo: bool = True,
    both_sides: bool = True,
):
    """
    Builds `(halo_solid_or_None, letters_solid, actual_word_width_mm)` in ~20 ms!
    """
    import bpy
    import bmesh
    import mathutils

    cu = bpy.data.curves.new(name="CuBatch", type="FONT")
    cu.body = word
    if font_obj:
        cu.font = font_obj
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = 8.0
    cu.space_character = 1.05
    cu.resolution_u = 18

    ob = bpy.data.objects.new("WordBatch", cu)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    mob = bpy.context.active_object
    bpy.data.curves.remove(cu, do_unlink=True)

    tbm = bmesh.new()
    tbm.from_mesh(mob.data)
    bmesh.ops.remove_doubles(tbm, verts=tbm.verts, dist=1e-4)
    bmesh.ops.triangulate(tbm, faces=tbm.faces)

    xs0 = [v.co.x for v in tbm.verts]
    ys0 = [v.co.y for v in tbm.verts]
    cx0 = 0.5 * (min(xs0) + max(xs0))
    cy0 = 0.5 * (min(ys0) + max(ys0))
    sx0 = max(1e-3, max(xs0) - min(xs0))
    sy0 = max(1e-3, max(ys0) - min(ys0))

    scale_y = target_h / sy0
    scale_x = min(scale_y, max_span_x / sx0)
    actual_w = sx0 * scale_x
    eff_h = sy0 * scale_y

    tbm.verts.ensure_lookup_table()
    verts_xz = [((v.co.x - cx0) * scale_x, z_center + (v.co.y - cy0) * scale_y) for v in tbm.verts]
    tris_2d = [(f.verts[0].index, f.verts[1].index, f.verts[2].index) for f in tbm.faces]

    for idx_v, v in enumerate(tbm.verts):
        xx, zz = verts_xz[idx_v]
        v.co = (xx, y_in_let, zz)
    ret = bmesh.ops.extrude_face_region(tbm, geom=list(tbm.faces))
    for ele in ret["geom"]:
        if isinstance(ele, bmesh.types.BMVert):
            ele.co.y = y_out_let
    bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
    bmesh.ops.triangulate(tbm, faces=tbm.faces)
    tbm.to_mesh(mob.data)
    tbm.free()

    halo_obj = None
    if need_halo:
        px = 0.05
        bridge_r = eff_h * 0.72
        pad = bridge_r + halo_margin + 1.2
        x_min = min(p[0] for p in verts_xz) - pad
        x_max = max(p[0] for p in verts_xz) + pad
        z_min = min(p[1] for p in verts_xz) - pad
        z_max = max(p[1] for p in verts_xz) + pad
        gw = int(math.ceil((x_max - x_min) / px)) + 4
        gh = int(math.ceil((z_max - z_min) / px)) + 4

        raw_mask = rasterize_2d_tris(verts_xz, tris_2d, x_min, z_min, px, gw, gh)
        expanded = fill_interior_holes_2d(dilate_disk_exact(raw_mask, (bridge_r + halo_margin) / px))
        closed_m = fill_interior_holes_2d(erode_disk_exact(expanded, bridge_r / px))
        loops_xz = trace_and_smooth_loops(closed_m, x_min, z_min, px)
        halo_obj = build_extruded_xz_solid_from_loops("HaloFast", loops_xz, y_in_halo, y_out_halo)

    if both_sides:
        from build_hustle_link_v2 import apply_bool
        rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")

        l_back = mob.copy()
        l_back.data = mob.data.copy()
        l_back.data.transform(rot180)
        bpy.context.collection.objects.link(l_back)
        apply_bool(mob, l_back, "UNION")

        if halo_obj is not None:
            h_back = halo_obj.copy()
            h_back.data = halo_obj.data.copy()
            h_back.data.transform(rot180)
            bpy.context.collection.objects.link(h_back)
            apply_bool(halo_obj, h_back, "UNION")

    return halo_obj, mob, actual_w


def clone_obj(src, name: str):
    import bpy

    c = src.copy()
    c.data = src.data.copy()
    c.name = name
    bpy.context.collection.objects.link(c)
    return c


def delete_obj(ob):
    import bpy

    m = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if m and m.users == 0:
        bpy.data.meshes.remove(m)


def finalize_and_export_stl(obj, out_path: Path) -> tuple[int, int]:
    import bpy
    import bmesh

    # Preserve exact C++ MANIFOLD boolean topology (do NOT run remove_doubles after MANIFOLD!)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    non_man = sum(1 for e in bm.edges if not e.is_manifold)
    tris = len(bm.faces)
    bm.to_mesh(obj.data)
    bm.free()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=str(out_path), export_selected_objects=True, ascii_format=False)
    return tris, non_man


def rounded_rect_pts_2d(x_half: float, y_half: float, r_corner: float, extra_r: float = 0.0, n_arc: int = 20) -> list[tuple[float, float]]:
    """Exact 2D `offset(r = r_corner + extra_r)` of a rectangle `(x_half - r_corner) x (y_half - r_corner)`."""
    xc = max(1.0, x_half - r_corner)
    yc = max(1.0, y_half - r_corner)
    rr = max(0.5, r_corner + extra_r)
    pts: list[tuple[float, float]] = []
    corners = [
        (+xc, -yc, -0.5 * math.pi, 0.0),
        (+xc, +yc, 0.0, +0.5 * math.pi),
        (-xc, +yc, +0.5 * math.pi, math.pi),
        (-xc, -yc, math.pi, 1.5 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(n_arc):
            a = a0 + (a1 - a0) * (i / n_arc)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def make_parallel_stadium_loft(name: str, x_crotch: float, y_half: float, r_corner: float, z_extras: list[tuple[float, float]]):
    import bpy
    import bmesh

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    loops = []
    for zz, ex in z_extras:
        pts = rounded_rect_pts_2d(x_crotch, y_half, r_corner, ex)
        loops.append([bm.verts.new((x, y, zz)) for (x, y) in pts])

    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    m = len(loops[0])
    for i in range(len(loops) - 1):
        l0, l1 = loops[i], loops[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new([l0[j], l0[jn], l1[jn], l1[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def run_inside_blender(cfg_path: str) -> None:
    import bpy
    import mathutils
    from build_hype_chain_link import build_wedge_slit_cutter
    from build_hustle_link_v1 import build_outer_envelope
    from build_hustle_link_v2 import apply_bool, make_oct_loft, make_yz_loft_along_x, sample_outer_yz_profile

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    ver = cfg["version"]
    premade_root = Path(cfg["premade_root"])
    items = cfg["items"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    t_start = time.time()

    font_obj = None
    for fp in [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]:
        if os.path.exists(fp):
            font_obj = bpy.data.fonts.load(fp)
            break

    # Pre-build reusable FULL-SEATING base geometry templates ONCE per version!
    if ver == "v1":
        length, width, end_bar_w, inner_slot_w, height, ch, ch_in = 54.0, 33.0, 7.9, 16.4, 9.5, 1.80, 2.35
        side_curve, barrel_bulge, text_depth, halo_margin = 1.35, 0.38, 1.15, 0.75
        hx, hy = 0.5 * length, 0.5 * width
        r_hole = 0.5 * inner_slot_w
        x_crotch = hx - end_bar_w
        bar_w = hy - r_hole
        max_span_x = 2.0 * hx - 20.0
        target_h = min(5.8, height - 2.0 * ch - 2.0 * halo_margin + 0.3)

        tpl_base = build_outer_envelope("TplV1Base", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=0.0)
        in_cut = make_parallel_stadium_loft(
            "InCutV1",
            x_crotch,
            r_hole,
            4.0,
            [(-1.0, ch_in + 1.0), (ch_in, 0.0), (height - ch_in, 0.0), (height + 1.0, ch_in + 1.0)],
        )
        apply_bool(tpl_base, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, end_bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(tpl_base, slit, "DIFFERENCE")

        tpl_pocket_shell = build_outer_envelope("TplPocketShell", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=-0.25)
        fl_pocket = build_outer_envelope("FlPocket", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth)
        apply_bool(tpl_pocket_shell, fl_pocket, "DIFFERENCE")

        tpl_letter_shell = clone_obj(tpl_base, "TplLetShell")
        fl_let = build_outer_envelope("FlLet", hx, hy, side_curve, height, ch, barrel_bulge, inset_d=text_depth + 0.05)
        apply_bool(tpl_letter_shell, fl_let, "DIFFERENCE")

    elif ver == "v2":
        length, width, bar_w, height, ch, corner_c = 55.0, 32.4, 7.9, 9.4, 2.25, 7.2
        inner_cc = corner_c - 0.9
        text_depth, curve_recess, blend_w = 0.95, 0.95, 2.2
        hx, hy = 0.5 * length, 0.5 * width
        straight_half = hx - corner_c
        max_span_x = 2.0 * (straight_half - blend_w - 1.6)
        target_h = 6.5

        tpl_base = make_oct_loft("TplV2Base", hx, hy, corner_c, [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)])
        in_cut = make_oct_loft(
            "InCutV2", hx, hy, inner_cc, [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)]
        )
        apply_bool(tpl_base, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(tpl_base, slit, "DIFFERENCE")

    elif ver == "v4":
        length, width, bar_w, height, ch, corner_c = 55.0, 32.4, 7.9, 9.5, 2.25, 7.2
        inner_cc = corner_c - 0.9
        recess_depth, halo_margin = 1.25, 0.80
        hx, hy = 0.5 * length, 0.5 * width
        max_span_x = 2.0 * (hx - corner_c) - 3.6
        target_h = 7.0

        tpl_base = make_oct_loft("TplV4Base", hx, hy, corner_c, [(0.0, ch), (ch, 0.0), (height - ch, 0.0), (height, ch)])
        in_cut = make_oct_loft(
            "InCutV4", hx, hy, inner_cc, [(-1.0, bar_w - ch - 1.0), (ch, bar_w), (height - ch, bar_w), (height + 1.0, bar_w - ch - 1.0)]
        )
        apply_bool(tpl_base, in_cut, "DIFFERENCE")
        slit = build_wedge_slit_cutter(length, bar_w, height, 1.72, 1.08, z_chamfer=0.75)
        apply_bool(tpl_base, slit, "DIFFERENCE")

    total_nm_errors = 0
    for idx, (cat_folder, slug, word_txt) in enumerate(items, 1):
        out_stl = premade_root / cat_folder / f"HypeChain_{ver}_{slug}.stl"
        work_link = clone_obj(tpl_base, f"Work_{ver}_{slug}")

        if word_txt:
            if ver == "v1":
                halo_ray, let_ray, _ = make_word_and_bridged_halo_fast(
                    word_txt,
                    font_obj,
                    max_span_x,
                    target_h,
                    0.5 * height,
                    y_in_let=-hy + bar_w + 1.5,
                    y_out_let=-hy - 5.0,
                    y_in_halo=-hy + bar_w + 1.5,
                    y_out_halo=-hy - 5.0,
                    halo_margin=halo_margin,
                    need_halo=True,
                    both_sides=True,
                )
                apply_bool(halo_ray, tpl_pocket_shell, "INTERSECT", keep_tool=True)
                apply_bool(work_link, halo_ray, "DIFFERENCE")
                apply_bool(let_ray, tpl_letter_shell, "INTERSECT", keep_tool=True)
                apply_bool(work_link, let_ray, "UNION")

            elif ver == "v2":
                _, let_ray, actual_w = make_word_and_bridged_halo_fast(
                    word_txt,
                    font_obj,
                    max_span_x,
                    target_h,
                    0.5 * height,
                    y_in_let=-hy + ch + 2.0,
                    y_out_let=-hy - text_depth - 3.0,
                    y_in_halo=0.0,
                    y_out_halo=-1.0,
                    halo_margin=0.0,
                    need_halo=False,
                    both_sides=False,
                )
                bay_half = min(straight_half - blend_w - 0.3, 0.5 * actual_w + 1.8)
                x_far = hx + 6.0
                x_b0 = bay_half
                x_b1 = bay_half + blend_w

                env_stations = [
                    (-x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
                    (-x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)),
                ]
                for k in range(1, 8):
                    t = k / 8.0
                    ss = 0.5 - 0.5 * math.cos(math.pi * t)
                    env_stations.append((-x_b1 + t * blend_w, sample_outer_yz_profile(hy, height, ch, ss, 0.0, curve_recess)))
                env_stations.append((-x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))
                env_stations.append((+x_b0, sample_outer_yz_profile(hy, height, ch, 1.0, 0.0, curve_recess)))
                for k in range(1, 8):
                    t = k / 8.0
                    ss = 0.5 + 0.5 * math.cos(math.pi * t)
                    env_stations.append((x_b0 + t * blend_w, sample_outer_yz_profile(hy, height, ch, ss, 0.0, curve_recess)))
                env_stations.append((+x_b1,  sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))
                env_stations.append((+x_far, sample_outer_yz_profile(hy, height, ch, 0.0, 0.0, curve_recess)))

                bay_f = make_yz_loft_along_x("BayF", env_stations)
                rot180 = mathutils.Matrix.Rotation(math.radians(180.0), 4, "Z")
                bay_b = clone_obj(bay_f, "BayB")
                bay_b.data.transform(rot180)
                apply_bool(work_link, bay_f, "INTERSECT")
                apply_bool(work_link, bay_b, "INTERSECT")

                sh_out = make_yz_loft_along_x(
                    "ShOut",
                    [
                        (-bay_half - 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
                        (+bay_half + 1.5, sample_outer_yz_profile(hy, height, ch, 1.0, -text_depth, curve_recess)),
                    ],
                )
                sh_in = make_yz_loft_along_x(
                    "ShIn",
                    [
                        (-bay_half - 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.25, curve_recess)),
                        (+bay_half + 2.0, sample_outer_yz_profile(hy, height, ch, 1.0, +0.25, curve_recess)),
                    ],
                )
                apply_bool(sh_out, sh_in, "DIFFERENCE")
                apply_bool(let_ray, sh_out, "INTERSECT")

                let_b = clone_obj(let_ray, "LetB")
                let_b.data.transform(rot180)
                apply_bool(let_ray, let_b, "UNION")
                apply_bool(work_link, let_ray, "UNION")

            elif ver == "v4":
                halo_pocket, let_ray, _ = make_word_and_bridged_halo_fast(
                    word_txt,
                    font_obj,
                    max_span_x,
                    target_h,
                    0.5 * height,
                    y_in_let=-hy + recess_depth + 0.05,
                    y_out_let=-hy - 4.0,
                    y_in_halo=-hy + recess_depth,
                    y_out_halo=-hy - 4.0,
                    halo_margin=halo_margin,
                    need_halo=True,
                    both_sides=True,
                )
                apply_bool(work_link, halo_pocket, "DIFFERENCE")
                apply_bool(let_ray, tpl_base, "INTERSECT", keep_tool=True)
                apply_bool(work_link, let_ray, "UNION")

        tris, non_man = finalize_and_export_stl(work_link, out_stl)
        total_nm_errors += non_man
        delete_obj(work_link)
        print(f"[{ver} {idx:02d}/{len(items):02d}] {out_stl.name:34s} | {tris:6,d} tris | non-manifold={non_man}")

    dt = time.time() - t_start
    print(f"\n[{ver} COMPLETE] Generated {len(items)} STLs in {dt:.1f}s | total non-manifold edges = {total_nm_errors}")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
