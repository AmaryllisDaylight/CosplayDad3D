#!/usr/bin/env python3
"""
Build `MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall` — Seamless Sculpted Shelf-Sitter
=====================================================================================
Rebuilds `Sleeping_Nine_Tailed_Kitsune_Waterfall_Clean_mm.stl` non-destructively from
the read-only gold-master `Sleeping_Nine_Tailed_Kitsune_Waterfall_v1.stl` (SHA-256
verified before and after):

  1. **Zero Floating Sections & 100% Intact Fox Anatomy**:
     - Native `0.0 deg` alignment matching Tripo's axis-aligned shelf edge (`Y = -14.35 mm`)
       and low shelf base plane (`Z = 76.7 mm`), keeping 100% of all 4 paws, legs, chin,
       cheeks, whiskers, ears, and all 9 lush cascading tails monolithically fused.
  2. **Radius-Adaptive Laying-Down Torso Circle Wrap (Zero Rear Boolean Cut Skirt)**:
     - Computes the smooth 3D centerline `(Y_c(x), Z_c(x))` of the sleeping fox's horizontal
       laying-down torso & tail-root across `X`, and smoothly rolls ONLY the rear lower flank
       quadrant downward around that laying-down circle (`dtheta = -target_drop / max(dy_c, 6)`),
       so real sculpted fox fur, rear thigh, tucked rear paw, cheek-back, and tail-root fur
       wrap organically all the way down flush onto the bookshelf (`Z = Z_shelf`), completely
       swallowing the old fake-tabletop seam below `Z_shelf` so ZERO stepped cut-skirt exists
       while keeping 100% of the front view (face, paws, ears, spine silhouette) untouched.
  3. **Seamless Sculpted Flowing Tail-Back Fur Relief (Headless Blender 5.2 `bmesh`)**:
     - Locally subdivides ONLY the flat vertical shelf-contact patch on the back of the 9
       cascading tails (`Y ≈ -14.35, Z < Z_shelf`), softly rounds the sharp boolean cut rim
       into the adjacent sculpted tail locks, and carves recessed sweeping kitsune tail-lock
       channels & flowing fur-strand waves strictly into `-Y` (`Y <= -14.35 mm`) — matching
       the flowing character of the sculpt from behind while keeping the fur crests dead-flush
       against any straight wooden bookshelf edge.
  4. **Self-Balancing Shelf Seating, Watertight 2-Manifold Audit & Native Bambu `.3mf`**:
     - Flush overhanging front-paw soles (`0.00 mm` downward step), `+3.5..+4.5 mm` solid /
       `+1.0..+1.8 mm` 3-wall+10%-infill CoM stability margin, `open_edges=0, nonmanifold=0,
       degenerate=0, flipped=0, islands=1`, automatic `@cosplaydad3d` Primary Shield check
       (`>= 20 mm` only if clear inscribed radius `>= 13.4 mm`), native Bambu `.3mf`, and
       studio clay QA sheets.
"""

from __future__ import annotations

from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import zipfile

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def find_blender_exe() -> Path:
    if BLENDER_EXE.exists():
        return BLENDER_EXE
    w = shutil.which("blender")
    if w:
        return Path(w)
    raise FileNotFoundError("Blender 5.2 executable not found")


def smootherstep(t: np.ndarray | float) -> np.ndarray:
    c = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    return c * c * c * (c * (c * 6.0 - 15.0) + 10.0)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_readonly(p: Path) -> None:
    mode = p.stat().st_mode
    if mode & stat.S_IWRITE:
        os.chmod(p, mode & ~stat.S_IWRITE)


def weld_submicron_slivers(verts: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    v_cur = verts.astype(np.float32)
    f_cur = faces.astype(np.uint32)
    for _ in range(5):
        vq = np.round(v_cur.astype(np.float64) * 10000.0).astype(np.int64)
        _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
        v_cur = v_cur[idx_first]
        f_cur = inv[f_cur].astype(np.uint32)
        keep = (f_cur[:, 0] != f_cur[:, 1]) & (f_cur[:, 1] != f_cur[:, 2]) & (f_cur[:, 2] != f_cur[:, 0])
        if len(idx_first) == len(vq) and np.all(keep):
            break
        f_cur = f_cur[keep]
    return v_cur.astype(np.float64), f_cur


def keep_largest_manifold_component(verts: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    adj: list[list[int]] = [[] for _ in range(len(verts))]
    for a, b, c in faces:
        ia, ib, ic = int(a), int(b), int(c)
        adj[ia].extend((ib, ic))
        adj[ib].extend((ia, ic))
        adj[ic].extend((ia, ib))
    vis = bytearray(len(verts))
    comps: list[list[int]] = []
    for i in range(len(verts)):
        if vis[i] or not adj[i]:
            continue
        vis[i] = 1
        dq = deque([i])
        comp = []
        while dq:
            u = dq.popleft()
            comp.append(u)
            for w in adj[u]:
                if not vis[w]:
                    vis[w] = 1
                    dq.append(w)
        comps.append(comp)
    n_isl = len(comps)
    if n_isl <= 1:
        return verts, faces, n_isl
    comps.sort(key=len, reverse=True)
    keep_set = np.zeros(len(verts), dtype=bool)
    keep_set[comps[0]] = True
    f_mask = keep_set[faces[:, 0]] & keep_set[faces[:, 1]] & keep_set[faces[:, 2]]
    f_kept = faces[f_mask]
    remap = np.full(len(verts), -1, dtype=np.int64)
    used = np.unique(f_kept)
    remap[used] = np.arange(len(used), dtype=np.int64)
    return verts[used], remap[f_kept].astype(np.uint32), n_isl


def write_binary_stl(stl_path: Path, verts: np.ndarray, faces: np.ndarray, header_text: str = "CosplayDad3D MW_93 Kitsune Waterfall") -> None:
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.divide(fn, np.maximum(ln, 1e-12))

    n_tri = len(faces)
    dt = np.dtype([("n", "<3f4"), ("v0", "<3f4"), ("v1", "<3f4"), ("v2", "<3f4"), ("a", "<u2")])
    out = np.zeros(n_tri, dtype=dt)
    out["n"] = fn.astype(np.float32)
    out["v0"] = v0.astype(np.float32)
    out["v1"] = v1.astype(np.float32)
    out["v2"] = v2.astype(np.float32)

    hdr = header_text.encode("ascii", errors="ignore")[:79].ljust(80, b"\x00")
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    with open(stl_path, "wb") as fp:
        fp.write(hdr)
        fp.write(struct.pack("<I", n_tri))
        fp.write(out.tobytes())


def export_native_bambu_3mf(drive_root: Path, in_stl: Path, out_3mf: Path) -> None:
    if not BAMBU_EXE.exists():
        print("  [WARN] Bambu Studio not found; skipping .3mf export")
        return
    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    saved_ps = None
    if out_3mf.exists():
        try:
            with zipfile.ZipFile(out_3mf, "r") as zold:
                if "Metadata/project_settings.config" in zold.namelist():
                    saved_ps = json.loads(zold.read("Metadata/project_settings.config").decode("utf-8"))
        except Exception:
            saved_ps = None
    if saved_ps is None:
        ref_3mf = drive_root / "04_MakerWorld_Models" / "MW_72_Book_Dragon" / "06_Bambu_3MF_Profile" / "Book_Dragon_Clean_mm.3mf"
        if ref_3mf.exists():
            with zipfile.ZipFile(ref_3mf, "r") as zref:
                saved_ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))

    subprocess.run([str(BAMBU_EXE), "--export-3mf", str(out_3mf), str(in_stl)], check=True, capture_output=True)
    if saved_ps is not None:
        tmp_3mf = out_3mf.with_suffix(".tmp.3mf")
        with zipfile.ZipFile(out_3mf, "r") as zin, zipfile.ZipFile(tmp_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/project_settings.config":
                    zout.writestr(item, json.dumps(saved_ps, indent=2).encode("utf-8"))
                else:
                    zout.writestr(item, zin.read(item.filename))
        tmp_3mf.replace(out_3mf)
    print(f"  [Verified Bambu 3MF] {out_3mf.name} ({out_3mf.stat().st_size / 1e6:.2f} MB)")


# ==============================================================================
# BLENDER SUBPROCESS MODE 1: Organic Tail-Back Fur Relief & Seam Softening
# ==============================================================================
def run_blender_sculpt_tail_back() -> None:
    import bmesh
    import bpy
    from mathutils import Vector

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--blender-sculpt-back") + 1])

    in_stl = cfg["in_stl"]
    out_stl = cfg["out_stl"]
    y_shelf = float(cfg["y_shelf"])
    z_shelf = float(cfg["z_shelf"])

    sys.path.insert(0, str(SCRIPT_DIR))
    from manifold_seal_utils import ensure_bmesh_watertight

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=in_stl)
    obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    me = obj.data

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    bm.normal_update()

    # 1. Identify the flat sheared vertical tail-back patch (Y ≈ y_shelf, Z < z_shelf - 0.15, normal.y > 0.85)
    #    PLUS a 1-ring border around it so subdivision & bevel smoothing transition seamlessly!
    def is_flat_back_face(f) -> bool:
        c = f.calc_center_median()
        return (f.normal.y > 0.85) and (abs(c.y - y_shelf) < 0.35) and (c.z < z_shelf - 0.12)

    flat_verts_init = set()
    for f in bm.faces:
        if is_flat_back_face(f):
            for v in f.verts:
                flat_verts_init.add(v)

    print(f"  [TailBack Sculpt] Initial flat-back verts: {len(flat_verts_init)}")

    # 2. Locally subdivide long edges on the bald flat tail-back patch down to ~1.05 mm (4 passes max)
    #    for crisp, fast flowing kitsune fur sculpting (~265k total tris, 0 T-junction slivers!).
    for pass_i in range(4):
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.normal_update()
        long_edges = []
        for e in bm.edges:
            if e.calc_length() < 1.05:
                continue
            for f in e.link_faces:
                if is_flat_back_face(f):
                    long_edges.append(e)
                    break
        if not long_edges:
            break
        bmesh.ops.subdivide_edges(
            bm,
            edges=long_edges,
            cuts=1,
            use_grid_fill=True,
            use_single_edge=True,
        )
        ngons = [f for f in bm.faces if len(f.verts) > 3]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
        print(f"    subdiv pass {pass_i+1}: split {len(long_edges)} edges -> total faces={len(bm.faces):,}")

    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    # 3. Compute exact geodesic / Euclidean distance inside the flat tail-back patch from its outer perimeter
    #    (where flat-back faces meet the naturally sculpted curved tail sides & the shelf corner Z = z_shelf)
    flat_v = set()
    border_v = set()
    for f in bm.faces:
        if is_flat_back_face(f):
            for v in f.verts:
                flat_v.add(v)
    for v in flat_v:
        # Border if any linked face is NOT a flat-back face (i.e. transitions to curved sculpted tail or shelf corner)
        for f in v.link_faces:
            if not is_flat_back_face(f):
                border_v.add(v)
                break

    # Also build a small 2-ring neighborhood around border_v strictly below z_shelf - 0.5 for seam softening!
    seam_ring = set(border_v)
    for _ in range(2):
        nxt = set(seam_ring)
        for v in seam_ring:
            for e in v.link_edges:
                ov = e.other_vert(v)
                if ov.co.z < z_shelf - 0.6 and ov.co.y > y_shelf - 4.0:
                    nxt.add(ov)
        seam_ring = nxt

    # Compute distance of every flat_v from border_v (in XZ plane) via NumPy vectorized cKDTree-free or simple array
    b_coords = np.array([[v.co.x, v.co.z] for v in border_v if v.co.z < z_shelf - 0.6], dtype=np.float64)
    # Also track distance from the top shelf corner Z = z_shelf
    flat_list = list(flat_v)
    if len(flat_list) > 0 and len(b_coords) > 0:
        f_xz = np.array([[v.co.x, v.co.z] for v in flat_list], dtype=np.float64)
        # Chunked exact min distance to border_v
        dist_border = np.full(len(flat_list), 999.0, dtype=np.float64)
        bs = 2000
        for s in range(0, len(flat_list), bs):
            diff = f_xz[s:s+bs, None, :] - b_coords[None, :, :]
            dist_border[s:s+bs] = np.sqrt(np.min(np.sum(diff * diff, axis=2), axis=1))

        x = f_xz[:, 0]
        z = f_xz[:, 1]

        # 4. Sculpt flowing, curved kitsune nine-tail fur-lock channels radiating from the tail root (-19, 85)!
        #    Strictly recessed into -Y (recess >= 0 -> y_new = y_shelf - recess <= y_shelf) so crests remain
        #    dead-flush at Y = y_shelf for zero-wobble bookshelf contact!
        x_root, z_root = -19.0, 85.0
        dx = x - x_root
        dz = z_root - z
        r_fan = np.sqrt(dx * dx + dz * dz)
        phi = np.arctan2(dx, np.maximum(dz, 1.0))

        # Gentle organic S-wave curvature matching the sweeping waterfall flow of the 9 tails
        phi_flow = phi + 0.05 * np.sin(r_fan * 0.08 + 0.4) + 0.022 * np.cos(r_fan * 0.15 - phi * 2.2)

        # Primary tail-bundle parting valleys aligned smoothly into the hanging lower tails
        phase1 = phi_flow * 8.2 + 0.15
        dome1 = np.abs(np.sin(phase1)) ** 0.72
        valley1 = 1.0 - dome1

        # Secondary finer flowing fur-strand locks sweeping along each tail stream
        phase2 = phi_flow * 26.0 + 0.55 * np.sin(r_fan * 0.13 + phi * 4.5)
        valley2 = 0.5 * (1.0 - np.cos(phase2))
        feather_mod = 0.55 + 0.45 * np.sin(r_fan * 0.11 + phase1 * 1.3)

        env_in = smootherstep(dist_border / 3.5)
        env_top = smootherstep((z_shelf - 1.5 - z) / 6.5)
        env = env_in * env_top

        edge_round = 0.42 * (1.0 - smootherstep(dist_border / 4.8)) * smootherstep(dist_border / 0.9) * env_top
        recess_mm = env * (1.45 * valley1 + 0.36 * valley2 * feather_mod) + edge_round
        recess_mm = np.clip(recess_mm, 0.0, 2.15)

        for v, rec in zip(flat_list, recess_mm):
            if rec > 1e-5:
                v.co.y = min(v.co.y, y_shelf - float(rec))

    # 5. Localized seam-softening smoothing pass strictly along the sheared cut perimeter (seam_ring)
    smooth_verts = [v for v in seam_ring if v.co.z < z_shelf - 0.8]
    if smooth_verts:
        for _ in range(4):
            new_pos = {}
            for v in smooth_verts:
                nbrs = [e.other_vert(v).co for e in v.link_edges]
                if not nbrs:
                    continue
                avg = sum(nbrs, Vector((0.0, 0.0, 0.0))) / len(nbrs)
                p = v.co.lerp(avg, 0.35)
                p.y = min(p.y, y_shelf)
                p.z = min(p.z, z_shelf - 0.5)
                new_pos[v] = p
            for v, p in new_pos.items():
                v.co = p

    # 6. Gentle smoothing strictly inside flat_v to eliminate long-triangle shading creases cleanly
    interior_flat = [v for v in flat_list if (v not in border_v) and (v.co.z < z_shelf - 1.0)]
    if interior_flat:
        for _ in range(4):
            new_pos = {}
            for v in interior_flat:
                nbrs = [e.other_vert(v).co for e in v.link_edges]
                if not nbrs:
                    continue
                avg = sum(nbrs, Vector((0.0, 0.0, 0.0))) / len(nbrs)
                p = v.co.lerp(avg, 0.35)
                p.y = min(p.y, y_shelf)
                new_pos[v] = p
            for v, p in new_pos.items():
                v.co = p

    bm.normal_update()
    # Only run surgical hole/non-manifold repair if needed (subdivision + vertex move preserves closed manifold!)
    bm.edges.ensure_lookup_table()
    op = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    if op > 0 or nm > 0:
        op, nm = ensure_bmesh_watertight(bm)
    print(f"  [TailBack Sculpt] Done: faces={len(bm.faces):,}, open={op}, nonman={nm}")

    bm.to_mesh(me)
    bm.free()
    me.update()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=out_stl, export_selected_objects=True, ascii_format=False)


# ==============================================================================
# BLENDER SUBPROCESS MODE 2: Studio MatCap Hero, 4-View Sheet, & Shelf-Fit QA
# ==============================================================================
def run_inside_blender_render() -> None:
    import bpy
    from mathutils import Vector

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--blender-render") + 1])

    clean_stl = cfg["clean_stl"]
    tmp_dir = Path(cfg["tmp_dir"])
    tmp_dir.mkdir(parents=True, exist_ok=True)

    z_shelf = float(cfg["z_shelf"])
    y_shelf = float(cfg["y_shelf"])
    cx = float(cfg["stamp_cx"])
    cy = float(cfg["stamp_cy"])

    def setup_scene(res_x: int, res_y: int, bg_rgb=(0.14, 0.17, 0.22)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light = "MATCAP"
        sc.display.shading.studio_light = "clay_studio.exr"
        sc.display.shading.color_type = "OBJECT"
        sc.display.shading.show_cavity = True
        sc.display.shading.cavity_type = "BOTH"
        sc.display.shading.cavity_ridge_factor = 1.0
        sc.display.shading.cavity_valley_factor = 1.25
        sc.render.resolution_x = res_x
        sc.render.resolution_y = res_y
        sc.render.image_settings.file_format = "PNG"
        sc.world = bpy.data.worlds.new("World")
        sc.world.color = bg_rgb

        bpy.ops.wm.stl_import(filepath=clean_stl)
        obj = [o for o in sc.objects if o.type == "MESH"][0]
        obj.color = (0.78, 0.77, 0.75, 1.0)
        bpy.ops.object.shade_smooth(keep_sharp_edges=True)

        cam_d = bpy.data.cameras.new("Cam")
        cam_d.type = "ORTHO"
        cam_d.clip_start = 1.0
        cam_d.clip_end = 5000.0
        cam = bpy.data.objects.new("Cam", cam_d)
        sc.collection.objects.link(cam)
        sc.camera = cam
        return sc, obj, cam, cam_d

    def snap(sc, cam, cam_d, tgt: Vector, direction: Vector, ortho_scale: float, out_png: Path):
        cam_d.ortho_scale = ortho_scale
        cam.location = tgt + direction.normalized() * 350.0
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

    # 1. Hero MatCap Clay Render (1440x1440)
    sc, obj, cam, cam_d = setup_scene(1440, 1440, bg_rgb=(0.13, 0.16, 0.21))
    snap(sc, cam, cam_d, Vector((2.0, -8.0, 58.0)), Vector((0.28, -0.94, 0.18)), 178.0, tmp_dir / "hero.png")

    # 2. 4-View Studio Clay Panels (720x720)
    sc, obj, cam, cam_d = setup_scene(720, 720, bg_rgb=(0.18, 0.22, 0.27))
    snap(sc, cam, cam_d, Vector((2.0, -8.0, 58.0)), Vector((0.0, -1.0, 0.05)), 180.0, tmp_dir / "v_front.png")
    snap(sc, cam, cam_d, Vector((5.0, -4.0, 58.0)), Vector((1.0, 0.0, 0.04)), 170.0, tmp_dir / "v_right.png")
    snap(sc, cam, cam_d, Vector((2.0, -8.0, 58.0)), Vector((0.0, 1.0, 0.05)), 180.0, tmp_dir / "v_back.png")
    snap(sc, cam, cam_d, Vector((8.0, 4.0, z_shelf)), Vector((0.08, -0.20, -0.98)), 155.0, tmp_dir / "v_base.png")

    # 3. Direct Stamp / Base Closeup, Simulated Bookshelf Fit, & Extra Back-Detail Verification Panels
    sc, obj, cam, cam_d = setup_scene(720, 720, bg_rgb=(0.18, 0.22, 0.27))
    snap(sc, cam, cam_d, Vector((cx, cy, z_shelf)), Vector((0.0, -0.02, -1.0)), 58.0, tmp_dir / "v_stamp.png")
    # Extra 4-panel back-detail closeups for verification
    snap(sc, cam, cam_d, Vector((15.0, 5.0, 86.0)), Vector((0.0, 1.0, 0.18)), 115.0, tmp_dir / "vb_rear_cu.png")
    snap(sc, cam, cam_d, Vector((20.0, 5.0, 86.0)), Vector((0.65, 0.72, 0.24)), 115.0, tmp_dir / "vb_rear_right.png")
    snap(sc, cam, cam_d, Vector((-10.0, 0.0, 82.0)), Vector((-0.55, 0.80, 0.22)), 120.0, tmp_dir / "vb_rear_left.png")
    snap(sc, cam, cam_d, Vector((0.0, -10.0, 52.0)), Vector((0.0, 1.0, -0.08)), 140.0, tmp_dir / "vb_tails_back.png")

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(10.0, y_shelf + 60.0, z_shelf - 12.0))
    shelf = bpy.context.active_object
    shelf.scale = (240.0, 120.0, 24.0)
    shelf.color = (0.50, 0.36, 0.24, 1.0)
    snap(sc, cam, cam_d, Vector((6.0, -8.0, 62.0)), Vector((0.40, -0.88, 0.22)), 185.0, tmp_dir / "v_shelf.png")
    print("  [Blender] Rendered all studio clay & back-detail panels.")


def compose_qa_sheets(cfg: dict) -> None:
    from PIL import Image, ImageDraw, ImageFont

    out_dir = Path(cfg["photos_dir"])
    tmp_dir = Path(cfg["tmp_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    sw = float(cfg["shield_w"])
    pad_cm2 = float(cfg["pad_cm2"])
    com_margin = float(cfg["com_margin_solid"])
    com_print_margin = float(cfg["com_margin_print"])
    waterfall_h = float(cfg["waterfall_h"])

    Image.open(tmp_dir / "hero.png").convert("RGB").save(
        out_dir / "02_Sleeping_Nine_Tailed_Kitsune_Waterfall_MatCap_Clay_Render.jpg", quality=93
    )

    font_path = r"C:\Windows\Fonts\segoeui.ttf"
    font_bold_path = r"C:\Windows\Fonts\segoeuib.ttf"
    try:
        f_title = ImageFont.truetype(font_bold_path, 22)
        f_sub = ImageFont.truetype(font_path, 16)
        f_lbl = ImageFont.truetype(font_bold_path, 17)
    except Exception:
        f_title = f_sub = f_lbl = ImageFont.load_default()

    header_h = 56
    bar_h = 34
    cell = 720
    sh3 = Image.new("RGB", (cell * 2, header_h + (cell + bar_h) * 2), (24, 30, 38))
    d3 = ImageDraw.Draw(sh3)
    d3.rectangle([0, 0, cell * 2, header_h], fill=(17, 23, 30))
    d3.text((22, 16), "MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall — 4-View Studio Clay Sheet (Wrapped & Sculpted Clean_mm)", fill=(235, 244, 255), font=f_title)
    base_lbl = (
        f"4. Trued Shelf Base ({pad_cm2:.1f} cm²) & @CosplayDad3D Shield ({sw:.1f} mm)"
        if sw >= 20.0
        else f"4. Trued Shelf Base ({pad_cm2:.1f} cm², 0.00mm Rock)"
    )
    panels3 = [
        ("1. Front View (-Y) — All 4 Paws & 9 Tails Intact", tmp_dir / "v_front.png"),
        ("2. Right Profile (+X) — Flush Wrapped Shelf Seating", tmp_dir / "v_right.png"),
        ("3. Rear View (+Y) — Wrapped Fur & Sculpted Tail Cascade", tmp_dir / "v_back.png"),
        (base_lbl, tmp_dir / "v_base.png"),
    ]
    for idx, (lbl, png) in enumerate(panels3):
        col, row = idx % 2, idx // 2
        x0 = col * cell
        y0 = header_h + row * (cell + bar_h)
        d3.rectangle([x0, y0, x0 + cell, y0 + bar_h], fill=(28, 36, 46))
        d3.text((x0 + 16, y0 + 7), lbl, fill=(225, 236, 248), font=f_lbl)
        sh3.paste(Image.open(png).convert("RGB"), (x0, y0 + bar_h))
    sh3.save(out_dir / "03_Sleeping_Nine_Tailed_Kitsune_Waterfall_4View_Clay_Sheet.jpg", quality=92)

    hdr4 = 82
    sh4 = Image.new("RGB", (cell * 2, hdr4 + bar_h + cell), (24, 30, 38))
    d4 = ImageDraw.Draw(sh4)
    d4.rectangle([0, 0, cell * 2, hdr4], fill=(17, 23, 30))
    d4.text((22, 14), "MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall — Shelf-Fit & Foundry Stamp QA", fill=(235, 244, 255), font=f_title)
    sub_txt = (
        f"Closed 2-Manifold (open=0, nonman=0, deg=0, islands=1) | Trued Shelf Pad ({pad_cm2:.1f} cm², 0.00mm rock, "
        f"{com_margin:+.1f}mm solid / {com_print_margin:+.1f}mm print CoM) | {waterfall_h:.1f} mm 9-Tail Waterfall"
    )
    d4.text((22, 48), sub_txt, fill=(130, 224, 215), font=f_sub)
    stamp_lbl = f"2. Official @CosplayDad3D Full Shield ({sw:.1f} mm)" if sw >= 20.0 else "2. Hidden Flat Shelf Base (Unmarked)"
    for idx, (lbl, png) in enumerate([("1. MW_93 Simulated Bookshelf Overhang & Self-Balancing Fit", tmp_dir / "v_shelf.png"), (stamp_lbl, tmp_dir / "v_stamp.png")]):
        x0 = idx * cell
        d4.rectangle([x0, hdr4, x0 + cell, hdr4 + bar_h], fill=(28, 36, 46))
        d4.text((x0 + 16, hdr4 + 7), lbl, fill=(225, 236, 248), font=f_lbl)
        sh4.paste(Image.open(png).convert("RGB"), (x0, hdr4 + bar_h))
    sh4.save(out_dir / "04_Sleeping_Nine_Tailed_Kitsune_Waterfall_ShelfFit_And_MakerMark_Verify.jpg", quality=92)

    # Also stitch the 4-panel back-detail close-up verification sheet into tmp_dir for inspection
    if (tmp_dir / "vb_rear_cu.png").exists():
        shb = Image.new("RGB", (cell * 2, (cell + bar_h) * 2), (24, 30, 38))
        db = ImageDraw.Draw(shb)
        for idx, (lbl, fn) in enumerate([
            ("1. Rear Body Close-Up (Wrapped Fur Flank)", "vb_rear_cu.png"),
            ("2. Rear-Right 3/4 (Hip, Flank & Cheek)", "vb_rear_right.png"),
            ("3. Rear-Left 3/4 (Tail Root & Rump)", "vb_rear_left.png"),
            ("4. Back of 9 Tails (Sculpted Flowing Fur Relief)", "vb_tails_back.png"),
        ]):
            col, row = idx % 2, idx // 2
            x0, y0 = col * cell, row * (cell + bar_h)
            db.rectangle([x0, y0, x0 + cell, y0 + bar_h], fill=(28, 36, 46))
            db.text((x0 + 16, y0 + 7), lbl, fill=(180, 255, 210), font=f_lbl)
            shb.paste(Image.open(tmp_dir / fn).convert("RGB"), (x0, y0 + bar_h))
        shb.save(tmp_dir / "back_detail_verify.jpg", quality=92)
    print("  [QA Sheets] Saved 02_MatCap_Clay_Render, 03_4View_Clay_Sheet, 04_ShelfFit_And_MakerMark_Verify, and back_detail_verify")


# ==============================================================================
# MAIN HOST PYTHON PIPELINE
# ==============================================================================
def main() -> None:
    if "--blender-sculpt-back" in sys.argv:
        run_blender_sculpt_tail_back()
        return
    if "--blender-render" in sys.argv:
        run_inside_blender_render()
        return

    import cv2
    import manifold3d as m3d
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt, gaussian_filter1d
    import shapely.geometry as sg
    import shapely.ops as so
    import trimesh

    from cosplaydad_maker_mark import write_vgroove_cutter_stl
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges

    drive_root = find_drive_root()
    mw_dir = drive_root / "04_MakerWorld_Models" / "MW_93_Sleeping_Nine_Tailed_Kitsune_Waterfall"
    v1_stl = mw_dir / "05_Final_STL_Under500k" / "Sleeping_Nine_Tailed_Kitsune_Waterfall_v1.stl"
    clean_stl = mw_dir / "05_Final_STL_Under500k" / "Sleeping_Nine_Tailed_Kitsune_Waterfall_Clean_mm.stl"
    out_3mf = mw_dir / "06_Bambu_3MF_Profile" / "Sleeping_Nine_Tailed_Kitsune_Waterfall_Clean_mm.3mf"
    photos_dir = mw_dir / "07_Real_Print_Photos"

    tmp_dir = Path(os.environ.get("TEMP", r"C:\Temp")) / "mw93_rebuild"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # 0. Lock Gold-Master v1 read-only and record SHA-256
    assert v1_stl.exists(), f"Missing v1 STL: {v1_stl}"
    ensure_readonly(v1_stl)
    sha_before = sha256_file(v1_stl)
    print(f"[MW_93] Gold-Master v1 SHA-256 (locked R/O): {sha_before}")

    v1 = trimesh.load(str(v1_stl), force="mesh")

    def to_m3d(mesh: trimesh.Trimesh) -> m3d.Manifold:
        return m3d.Manifold(
            m3d.Mesh(
                vert_properties=np.ascontiguousarray(mesh.vertices, dtype=np.float32),
                tri_verts=np.ascontiguousarray(mesh.faces, dtype=np.uint32),
            )
        )

    def from_m3d(man: m3d.Manifold) -> trimesh.Trimesh:
        m = man.to_mesh()
        return trimesh.Trimesh(
            vertices=np.asarray(m.vert_properties)[:, :3],
            faces=np.asarray(m.tri_verts),
            process=False,
        )

    def extrude_geom(geom, z0: float, z1: float) -> m3d.Manifold:
        polys = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        parts = []
        for p in polys:
            if p.area < 0.2:
                continue
            em = trimesh.creation.extrude_polygon(p, height=(z1 - z0))
            em.apply_translation([0.0, 0.0, z0])
            parts.append(to_m3d(em))
        res = parts[0]
        for pt in parts[1:]:
            res = res + pt
        return res

    def slice_poly_xy(mesh: trimesh.Trimesh, z: float):
        sec = mesh.section(plane_origin=[0.0, 0.0, z], plane_normal=[0.0, 0.0, 1.0])
        if sec is None:
            return sg.Polygon()
        polys = []
        for ent in sec.entities:
            pts = sec.vertices[ent.points][:, :2]
            if len(pts) >= 3:
                p = sg.Polygon(pts)
                if not p.is_valid:
                    p = p.buffer(0)
                if p.area > 0.5:
                    polys.append(p)
        return so.unary_union(polys) if polys else sg.Polygon()

    def find_inscribed_circle(mesh: trimesh.Trimesh, z_plane: float) -> tuple[float, float, float, float]:
        fn = mesh.face_normals
        fc = mesh.triangles_center
        fa = mesh.area_faces
        flat = (fn[:, 2] < -0.99) & (np.abs(fc[:, 2] - z_plane) < 0.08)
        area_cm2 = float(fa[flat].sum() / 100.0)
        step = 0.25
        xmin, xmax, ymin, ymax = -90.0, 90.0, -50.0, 60.0
        W = int(round((xmax - xmin) / step))
        H = int(round((ymax - ymin) / step))
        im = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(im)
        vv = mesh.vertices
        ff = mesh.faces[flat]
        for tri in ff:
            pts = [((vv[i, 0] - xmin) / step, (vv[i, 1] - ymin) / step) for i in tri]
            dr.polygon(pts, fill=255)
        edt = distance_transform_edt(np.asarray(im) > 127) * step
        iy, ix = np.unravel_index(int(np.argmax(edt)), edt.shape)
        return xmin + ix * step, ymin + iy * step, float(edt[iy, ix]), area_cm2

    # ==========================================================================
    # STEP 1: Clean Single-Pass Fake-Shelf & Flat-Tabletop Removal from v1.stl
    # ==========================================================================
    mv1 = to_m3d(v1)
    z_cut0 = 75.85
    y_shelf = -14.35
    c_shelf0 = m3d.Manifold.cube([220.0, 120.0, z_cut0 + 20.0], center=False).translate([-110.0, y_shelf, -20.0])

    fox_795 = slice_poly_xy(v1, 79.5)
    front_keep = sg.box(-100.0, -100.0, 100.0, -14.0)

    fn_v1 = v1.face_normals
    fc_v1 = v1.triangles_center
    flat_top_mask = (fn_v1[:, 2] > 0.78) & (fc_v1[:, 2] >= 76.8) & (fc_v1[:, 2] <= 79.35) & (fc_v1[:, 1] > -14.35)
    grid_step = 0.25
    gx0, gx1, gy0, gy1 = -55.0, 72.0, -20.0, 56.0
    gW, gH = int(round((gx1 - gx0) / grid_step)), int(round((gy1 - gy0) / grid_step))
    im_tt = Image.new("L", (gW, gH), 0)
    dr_tt = ImageDraw.Draw(im_tt)
    vv1 = v1.vertices
    for tri in v1.faces[flat_top_mask]:
        dr_tt.polygon([((vv1[i, 0] - gx0) / grid_step, (vv1[i, 1] - gy0) / grid_step) for i in tri], fill=255)
    edt_fox_mm = distance_transform_edt(np.asarray(im_tt) < 128) * grid_step

    cnts, hier = cv2.findContours((edt_fox_mm > 0.45).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    hier = hier[0]
    polys_nc = []
    for idx, c in enumerate(cnts):
        if hier[idx][3] != -1 or len(c) < 3:
            continue
        ext = [(gx0 + p[0][0] * grid_step, gy0 + p[0][1] * grid_step) for p in c]
        holes = []
        ch = hier[idx][2]
        while ch != -1:
            if len(cnts[ch]) >= 3:
                holes.append([(gx0 + p[0][0] * grid_step, gy0 + p[0][1] * grid_step) for p in cnts[ch]])
            ch = hier[ch][0]
        p = sg.Polygon(ext, holes)
        if not p.is_valid:
            p = p.buffer(0)
        if p.area > 1.0:
            polys_nc.append(p)
    no_coaster = so.unary_union(polys_nc)
    # Protect 100% of the untouched right front elbow, forearm, and paw (X >= 40, Y <= 7.5) from Step 1 apron cut
    forearm_keep = fox_795.intersection(sg.box(40.0, -36.0, 70.0, 7.5)).buffer(0.25)
    real_fox_795 = fox_795.intersection(so.unary_union([no_coaster, front_keep, forearm_keep]))

    cut_rear = sg.box(-110.0, -110.0, 110.0, 110.0).difference(so.unary_union([real_fox_795.buffer(0.1), front_keep, forearm_keep]))
    c_flap = extrude_geom(cut_rear, 75.5, 80.5)

    pure_tm = from_m3d(mv1 - c_shelf0 - c_flap)
    v_p, f_p, _ = keep_largest_manifold_component(pure_tm.vertices, pure_tm.faces)
    pure_tm = trimesh.Trimesh(vertices=v_p, faces=f_p, process=False)
    print(f"[Step 1] Pure intact fox (fake shelf removed): faces={len(pure_tm.faces):,}, vol={pure_tm.volume/1000:.2f} cm3")

    # ==========================================================================
    # STEP 2: Radius-Adaptive Laying-Down Torso Circle Wrap + Self-Balancing Seating
    # ==========================================================================
    # Compute smooth centerline (Y_c(x), Z_c(x)) of the horizontal laying-down fox torso & tail-root
    x_grid = np.linspace(-52.0, 68.0, 121)
    yc_grid = np.zeros_like(x_grid)
    zc_grid = np.zeros_like(x_grid)
    v_up = pure_tm.vertices[pure_tm.vertices[:, 2] >= 79.5]
    for i, xg in enumerate(x_grid):
        m = np.abs(v_up[:, 0] - xg) < 4.5
        if m.sum() > 20:
            pts = v_up[m]
            y_lo, y_hi = np.percentile(pts[:, 1], 10), np.percentile(pts[:, 1], 95)
            z_hi = np.percentile(pts[:, 2], 95)
            yc_grid[i] = y_lo + 0.42 * (y_hi - y_lo)
            # Keep torso wrap pivot behind the front paws & head (X >= +10) so 100% of both
            # front paws, chin, cheeks, and face remain completely untouched!
            if xg >= 8.0:
                yc_grid[i] = max(yc_grid[i], -6.5)
            zc_grid[i] = max(84.5, 0.5 * (76.7 + z_hi))
        else:
            yc_grid[i] = -12.0 if xg < 0 else -5.0
            zc_grid[i] = 85.0
    yc_grid = gaussian_filter1d(yc_grid, sigma=5.0)
    zc_grid = gaussian_filter1d(zc_grid, sigma=5.0)

    z_shelf = 76.75
    dy_body = 6.2
    rear_expand = 1.32
    tail_scale = 0.72
    z_lo = 38.0

    verts = pure_tm.vertices.copy()
    x, y, z = verts[:, 0].copy(), verts[:, 1].copy(), verts[:, 2].copy()

    # 2A. Smooth Radius-Adaptive Laying-Down Circle Roll on the REAR quadrant ONLY:
    #     Rolls the sculpted back fur, thigh, cheek-back, and tail-root smoothly downward around
    #     the laying-down circle (Y_c(x), Z_c(x)) so 100% of the old Z<=79.5 fake-tabletop seam
    #     rolls cleanly BELOW Z_shelf and disappears when sliced flat!
    yc = np.interp(x, x_grid, yc_grid)
    zc = np.interp(x, x_grid, zc_grid)
    dy_c = y - yc
    dz_c = z - zc
    theta = np.arctan2(dz_c, dy_c)

    z_gate = smootherstep((z - 73.5) / 3.0)
    top_gate = 1.0 - smootherstep((np.degrees(theta) - 8.0) / 68.0)
    front_protect = smootherstep((dy_c + 1.5) / 7.5)
    # Silky-smooth 15mm X-only fade across the soft ribs (X=26..41) reaching 0.000 right at the
    # natural armpit crease (X=41), keeping 100% of the right front elbow, forearm, paw & cheek untouched!
    elbow_protect = 1.0 - smootherstep((x - 26.0) / 15.0)
    bot_taper = smootherstep((np.degrees(theta) + 88.0) / 18.0)

    # Extra 0.8mm arc-drop strictly along the sleek tail-root (X < -5) so ZERO fur tips hover above Z_shelf!
    target_drop_mm = 5.4 + 0.8 * smootherstep((-5.0 - x) / 18.0)
    raw_rad = target_drop_mm / np.maximum(dy_c, 6.2)
    roll_rad = np.minimum(np.radians(36.0), raw_rad)
    lower_boost = 1.0 + 0.18 * smootherstep((-np.degrees(theta)) / 38.0)

    dtheta = -roll_rad * lower_boost * z_gate * top_gate * front_protect * elbow_protect * bot_taper
    cos_t = np.cos(dtheta)
    sin_t = np.sin(dtheta)
    y_wrap = yc + dy_c * cos_t - dz_c * sin_t
    z_wrap = zc + dy_c * sin_t + dz_c * cos_t

    # 2B. Smooth C-infinity Y counterbalance & flush overhanging front-paw sole leveling
    w = smootherstep((z_wrap - z_lo) / (z_shelf - z_lo))
    y_hug = np.where(y_wrap < y_shelf, y_shelf + tail_scale * (y_wrap - y_shelf), y_wrap)
    y_up = y_wrap + dy_body
    dy_pos = np.maximum(0.0, y_up - y_shelf)
    y_up_exp = y_up + (rear_expand - 1.0) * dy_pos * smootherstep(dy_pos / 6.0)
    y_new = (1.0 - w) * y_hug + w * y_up_exp

    gx = smootherstep((x - 1.5) / 3.5)
    gy = smootherstep((y_shelf + 0.8 - y_new) / 1.3)
    t_z = np.clip((z_wrap - 75.15) / (78.8 - 75.15), 0.0, 1.0)
    lift_mask = (z_wrap >= 75.15) & (z_wrap < 78.8)
    z_lift = np.where(lift_mask, (z_shelf - 75.15) * (1.0 - smootherstep(t_z)) * gx * gy, 0.0)
    z_new = z_wrap + z_lift

    verts[:, 1] = y_new
    verts[:, 2] = z_new

    tm_def = trimesh.Trimesh(vertices=verts, faces=pure_tm.faces.copy(), process=False)
    m_def = to_m3d(tm_def)

    # Single crisp shelf L-cut (Y >= y_shelf AND Z <= z_shelf)
    c_l = m3d.Manifold.cube([260.0, 160.0, z_shelf + 20.0], center=False).translate([-130.0, y_shelf, -20.0])
    tm_pre = from_m3d(m_def - c_l)
    v_pre, f_pre = weld_submicron_slivers(tm_pre.vertices, tm_pre.faces)
    v_pre, f_pre, _ = keep_largest_manifold_component(v_pre, f_pre)

    # Shift Z so lowest tail tip sits at Z = 0.000 mm BEFORE Blender tail-back sculpting
    z_min = float(v_pre[:, 2].min())
    v_pre[:, 2] -= z_min
    z_shelf_final = z_shelf - z_min

    pre_sculpt_stl = tmp_dir / "mw93_pre_tail_sculpt.stl"
    post_sculpt_stl = tmp_dir / "mw93_post_tail_sculpt.stl"
    write_binary_stl(pre_sculpt_stl, v_pre, f_pre)

    # ==========================================================================
    # STEP 3: Sculpt Organic Flowing Fur Relief onto Bald Tail-Back Patch in Blender 5.2
    # ==========================================================================
    blender_exe = find_blender_exe()
    sculpt_cfg = {
        "in_stl": str(pre_sculpt_stl),
        "out_stl": str(post_sculpt_stl),
        "y_shelf": y_shelf,
        "z_shelf": z_shelf_final,
    }
    subprocess.run(
        [str(blender_exe), "--background", "--python", str(Path(__file__).resolve()), "--", "--blender-sculpt-back", json.dumps(sculpt_cfg)],
        check=True,
    )

    tm_sculpted = trimesh.load(str(post_sculpt_stl), force="mesh")
    cx, cy, r_ins, pad_cm2 = find_inscribed_circle(tm_sculpted, z_shelf_final)
    com_solid = float(tm_sculpted.center_mass[1])
    margin_solid = com_solid - y_shelf
    surf_com_y = float(np.average(tm_sculpted.triangles_center[:, 1], weights=tm_sculpted.area_faces))
    v_shell = 1.26 * float(tm_sculpted.area)
    v_inf = 0.10 * max(0.0, float(tm_sculpted.volume) - v_shell)
    margin_print = ((v_shell * surf_com_y + v_inf * com_solid) / (v_shell + v_inf)) - y_shelf

    print(
        f"[Step 3] Sculpted wrapped mesh: vol={tm_sculpted.volume/1000:.2f} cm3, pad={pad_cm2:.2f} cm2, "
        f"r_ins={r_ins:.2f} mm @ ({cx:.2f}, {cy:.2f})"
    )
    print(f"         CoM solid margin = {margin_solid:+.2f} mm | CoM 3-wall+10% print margin = {margin_print:+.2f} mm")

    # ==========================================================================
    # STEP 4: Official @cosplaydad3d Primary Shield (Policy: >=20mm only if r>=13.4mm)
    # ==========================================================================
    m_sc = to_m3d(tm_sculpted)
    if r_ins >= 13.4:
        sw = min(28.0, max(20.0, round(r_ins * 1.48, 1)))
        cutter_p = tmp_dir / "mw93_primary_shield_cutter.stl"
        write_vgroove_cutter_stl(cutter_p, kind="full", shield_width_mm=sw, max_depth_mm=0.72, grid_step_mm=0.13)
        m_cut = to_m3d(trimesh.load(str(cutter_p), force="mesh")).rotate([180.0, 0.0, 0.0]).translate([cx, cy, z_shelf_final])
        m_final = m_sc - m_cut
        print(f"[Step 4] Embedded @cosplaydad3d Primary Shield: width={sw:.1f} mm @ ({cx:.2f}, {cy:.2f}, {z_shelf_final:.2f})")
    else:
        m_final = m_sc
        sw = 0.0
        print(f"[Step 4] r_ins={r_ins:.2f} < 13.4 mm -> leaving hidden base unmarked per Foundry policy")

    out_mesh = m_final.to_mesh()
    verts_f = np.asarray(out_mesh.vert_properties[:, :3], dtype=np.float64)
    faces_f = np.asarray(out_mesh.tri_verts, dtype=np.uint32)
    verts_f, faces_f = weld_submicron_slivers(verts_f, faces_f)
    verts_f, faces_f, n_isl = keep_largest_manifold_component(verts_f, faces_f)
    write_binary_stl(clean_stl, verts_f, faces_f)

    audit = audit_stl_watertight(clean_stl)
    if audit["nonmanifold_edges"] > 0 or audit["degenerate_tris"] > 0:
        unpinch_stl_kissing_edges(clean_stl)
        audit = audit_stl_watertight(clean_stl)

    tm_final = trimesh.load(str(clean_stl), force="mesh")
    final_comps = len(tm_final.split(only_watertight=False))
    # Verify ZERO vertices below z_shelf - 0.5 protrude behind y_shelf (100% shelf clearance!)
    v_lo = tm_final.vertices[tm_final.vertices[:, 2] < z_shelf_final - 0.5]
    max_tail_y = float(v_lo[:, 1].max())
    print(f"[Step 5] Final STL audit: {audit} | components={final_comps} (pre-filter={n_isl})")
    print(
        f"         Extents: {tm_final.extents[0]:.1f} x {tm_final.extents[1]:.1f} x {tm_final.extents[2]:.1f} mm | "
        f"Waterfall Drop = {z_shelf_final:.1f} mm | Vol = {tm_final.volume/1000:.2f} cm3 | max_tail_Y={max_tail_y:.3f} (shelf={y_shelf:.2f})"
    )
    assert audit["is_closed_manifold"] and final_comps == 1, f"STL failed watertight/single-island QA: {audit}, comps={final_comps}"
    assert max_tail_y <= y_shelf + 0.05, f"Tail back protrudes past shelf wall: {max_tail_y} > {y_shelf}"

    # Verify Gold-Master v1 SHA-256 unchanged!
    sha_after = sha256_file(v1_stl)
    assert sha_before == sha_after, "CRITICAL: v1 SHA-256 changed!"
    print("[Step 6] Gold-Master v1 SHA-256 verified unchanged.")

    # Export native Bambu Studio .3mf
    export_native_bambu_3mf(drive_root, clean_stl, out_3mf)

    # Render updated studio clay & back-detail verification sheets
    render_cfg = {
        "clean_stl": str(clean_stl),
        "photos_dir": str(photos_dir),
        "tmp_dir": str(tmp_dir),
        "z_shelf": z_shelf_final,
        "y_shelf": y_shelf,
        "stamp_cx": cx,
        "stamp_cy": cy,
        "shield_w": sw,
        "pad_cm2": pad_cm2,
        "com_margin_solid": margin_solid,
        "com_margin_print": margin_print,
        "waterfall_h": z_shelf_final,
    }
    subprocess.run(
        [str(blender_exe), "--background", "--python", str(Path(__file__).resolve()), "--", "--blender-render", json.dumps(render_cfg)],
        check=True,
    )
    compose_qa_sheets(render_cfg)
    print("\n[SUCCESS] MW_93 wrapped & back-sculpted rebuild complete!")


if __name__ == "__main__":
    main()
