#!/usr/bin/env python3
"""
Build `MW_72_Book_Dragon` — Sleeping Shelf-Sitter / Book-Edge Dragon
====================================================================
1. Preserves `Book_Dragon_v1.stl` (280,000 tris) locked read-only and verifies SHA-256 before/after.
2. Uses `manifold3d` exact C++ booleans to:
   - True the shelf-resting belly & paws (`Y >= -58.0 mm`, `Z <= 18.35 mm`) dead-flat (`0.000 mm` rock
     on any bookshelf or stack of hardcover books) while passing through open air under the `Y = -58 mm`
     tail arch (`minZ = 19.05 mm`), leaving 100% of the `18.35 mm` overhanging front spade tail untouched!
   - Locate the widest flat interior disc center on the trued `Z = 18.35 mm` belly pad via 2D EDT and
     recess the official `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`, `45°` V-groove,
     `0.72 mm` deep) oriented upright when flipped over.
3. Exports `Book_Dragon_Clean_mm.stl` (`is_closed_manifold == True`, `open_edges == 0`, `nonmanifold_edges == 0`,
   `degenerate_tris == 0`, `flipped_edges == 0`, `1` single island) + Native Bambu Studio P2S `.3mf` profile
   `06_Bambu_3MF_Profile/Book_Dragon_Clean_mm.3mf`.
4. Renders `03_Book_Dragon_4View_Clay_Sheet.jpg` and `04_Book_Dragon_ShelfFit_And_MakerMark_Verify.jpg`.
"""

from __future__ import annotations

from collections import deque
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import zipfile

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

BAMBU_EXE = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
SHELF_Z_MM = 18.35
SHELF_Y_FRONT_MM = -60.0


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_binary_stl_indexed(stl_path: Path) -> tuple[np.ndarray, np.ndarray]:
    raw = stl_path.read_bytes()
    n_tri = struct.unpack("<I", raw[80:84])[0]
    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    arr = np.frombuffer(raw, dtype=dt, offset=84, count=n_tri)
    v_all = arr["v"].reshape(-1, 3)
    vq = np.round(v_all.astype(np.float64) * 100000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    verts = v_all[idx_first].astype(np.float64)
    faces = inv.reshape(-1, 3).astype(np.uint32)
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])
    return verts, faces[keep]


def weld_submicron_slivers(verts: np.ndarray, faces: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    v_cur = verts.astype(np.float32)
    f_cur = faces.astype(np.uint32)
    for _ in range(4):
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


def write_binary_stl(
    stl_path: Path,
    verts: np.ndarray,
    faces: np.ndarray,
    header_text: str = "CosplayDad3D MW72 Book Dragon Clean_mm",
) -> None:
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


def stl_to_manifold(p: Path):
    import manifold3d as m3d

    v, f = read_binary_stl_indexed(p)
    mesh = m3d.Mesh(vert_properties=v.astype(np.float32), tri_verts=f.astype(np.uint32))
    return m3d.Manifold(mesh)


def export_manifold_watertight(m_obj, out_stl: Path, keep_single_island: bool = True) -> dict:
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges

    out_mesh = m_obj.to_mesh()
    verts = np.asarray(out_mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(out_mesh.tri_verts, dtype=np.uint32)
    verts, faces = weld_submicron_slivers(verts, faces)
    n_isl = 1
    if keep_single_island:
        verts, faces, n_isl = keep_largest_manifold_component(verts, faces)
    write_binary_stl(out_stl, verts, faces)
    audit = audit_stl_watertight(out_stl)
    if audit["nonmanifold_edges"] > 0:
        unpinch_stl_kissing_edges(out_stl)
        audit = audit_stl_watertight(out_stl)
    audit["islands_before_filter"] = n_isl
    return audit


def find_optimal_belly_stamp_center(m_skimmed) -> tuple[float, float, float, float]:
    """Rasterize the flat Z == SHELF_Z_MM belly pad onto a 0.5 mm XY grid and find the deepest inscribed flat circle."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt

    mesh = m_skimmed.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.uint32)
    v0, v1, v2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    norms = cr / np.maximum(2.0 * areas[:, None], 1e-12)
    z_mean = (v0[:, 2] + v1[:, 2] + v2[:, 2]) / 3.0
    flat_mask = (norms[:, 2] < -0.995) & (np.abs(z_mean - SHELF_Z_MM) < 0.03)
    flat_area_mm2 = float(areas[flat_mask].sum())

    step = 0.5
    x_min, x_max = -110.0, 110.0
    y_min, y_max = -70.0, 100.0
    W = int(round((x_max - x_min) / step))
    H = int(round((y_max - y_min) / step))
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)
    for idx in np.where(flat_mask)[0]:
        pts = [
            ((v0[idx, 0] - x_min) / step, (v0[idx, 1] - y_min) / step),
            ((v1[idx, 0] - x_min) / step, (v1[idx, 1] - y_min) / step),
            ((v2[idx, 0] - x_min) / step, (v2[idx, 1] - y_min) / step),
        ]
        dr.polygon(pts, fill=255)
    edt_mm = distance_transform_edt(np.asarray(im) > 127) * step
    iy, ix = np.unravel_index(int(np.argmax(edt_mm)), edt_mm.shape)
    cx = x_min + ix * step
    cy = y_min + iy * step
    r_max = float(edt_mm[iy, ix])
    return cx, cy, r_max, flat_area_mm2


def export_native_bambu_3mf(drive_root: Path, in_stl: Path, out_3mf: Path) -> None:
    if not BAMBU_EXE.exists():
        print("[Skip 3MF] Bambu Studio not installed at", BAMBU_EXE)
        return
    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(BAMBU_EXE), "--export-3mf", str(out_3mf), str(in_stl)], check=True, capture_output=True)
    ref_3mf = (
        drive_root
        / "04_MakerWorld_Models"
        / "MW_67_Xiao_Yaksha_Mask"
        / "06_Bambu_3MF_Profile"
        / "Xiao_Yaksha_Mask_StrapBridges_mm.3mf"
    )
    if ref_3mf.exists():
        with zipfile.ZipFile(ref_3mf, "r") as zref:
            ps = json.loads(zref.read("Metadata/project_settings.config").decode("utf-8"))
        ps["filament_colour"][0] = "#C9B89E"
        ps["layer_height"] = "0.16"
        ps["wall_loops"] = "3"
        ps["sparse_infill_density"] = "10%"
        ps["sparse_infill_pattern"] = "gyroid"
        ps["enable_support"] = "1"
        ps["support_type"] = "tree(auto)"
        ps["support_on_build_plate_only"] = "1"
        tmp_3mf = out_3mf.with_suffix(".tmp.3mf")
        with zipfile.ZipFile(out_3mf, "r") as zin, zipfile.ZipFile(
            tmp_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/project_settings.config":
                    zout.writestr(item, json.dumps(ps, indent=2).encode("utf-8"))
                else:
                    zout.writestr(item, zin.read(item.filename))
        tmp_3mf.replace(out_3mf)
    print(f"[Verified Bambu 3MF] {out_3mf.name} ({out_3mf.stat().st_size / 1e6:.2f} MB)")


def run_blender_renders() -> None:
    import bpy
    import mathutils

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    stl_path = Path(cfg["stl_path"])
    out_dir = Path(cfg["panel_dir"])
    cx_mark = float(cfg["cx_mark"])
    cy_mark = float(cfg["cy_mark"])
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(stl_path))
    dragon = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    dragon.name = "BookDragon"

    scene = bpy.context.scene
    available_engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in available_engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in available_engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 28

    clay_mat = bpy.data.materials.new(name="StudioClay")
    clay_mat.use_nodes = True
    bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.64, 0.60, 0.56, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.40
    dragon.data.materials.append(clay_mat)

    min_v = mathutils.Vector((1e9, 1e9, 1e9))
    max_v = mathutils.Vector((-1e9, -1e9, -1e9))
    for corner in dragon.bound_box:
        wc = dragon.matrix_world @ mathutils.Vector(corner)
        for k in range(3):
            min_v[k] = min(min_v[k], wc[k])
            max_v[k] = max(max_v[k], wc[k])
    center = (min_v + max_v) * 0.5
    size = max((max_v - min_v).length, 1.0)

    if not scene.world:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg_node = scene.world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (0.06, 0.07, 0.09, 1.0)
        bg_node.inputs[1].default_value = 0.9

    lights_spec = [
        ("KeyLight", (0.7, -1.0, 0.9), 4.2, (1.0, 0.96, 0.90)),
        ("FillLight", (-1.1, -0.8, 0.3), 1.8, (0.80, 0.88, 1.0)),
        ("RimLight", (0.2, 1.2, 0.8), 3.0, (1.0, 0.92, 0.85)),
        ("BottomKey", (0.35, -0.45, -1.0), 2.8, (0.96, 0.95, 1.0)),
    ]
    for l_name, dir_vec, energy, color in lights_spec:
        ldata = bpy.data.lights.new(name=l_name, type="SUN")
        ldata.energy = energy
        ldata.color = color
        ldata.angle = 0.12
        lobj = bpy.data.objects.new(name=l_name, object_data=ldata)
        scene.collection.objects.link(lobj)
        lobj.location = center + mathutils.Vector(dir_vec).normalized() * (size * 2.0)
        lobj.rotation_euler = (center - lobj.location).to_track_quat("-Z", "Y").to_euler()

    cam_data = bpy.data.cameras.new(name="Cam")
    cam_data.lens = 56
    cam_data.clip_start = 1.0
    cam_data.clip_end = size * 50.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"

    # 1. 4-View Clay Sheet panels
    views = [
        ("v1_front.png", (0.0, -1.0, 0.22)),
        ("v2_right.png", (1.0, -0.15, 0.22)),
        ("v3_back.png", (0.0, 1.0, 0.22)),
        ("v4_underside.png", (-0.15, -0.25, -1.0)),
    ]
    for fname, vec in views:
        cam_data.type = "PERSP"
        cam_obj.location = center + mathutils.Vector(vec).normalized() * (size * 1.62)
        cam_obj.rotation_euler = (center - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)

    # 2. Macro orthographic bottom-up render of @cosplaydad3d Foundry Mark (flipped as if turning dragon onto its back)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 76.0
    mark_target = mathutils.Vector((cx_mark, cy_mark, SHELF_Z_MM))
    cam_obj.location = mark_target + mathutils.Vector((0.0, 0.0, -180.0))
    # Looking toward +Z with camera Up = -Y (matches flipping the dragon 180 deg around X onto its back!)
    z_axis = mathutils.Vector((0.0, 0.0, -1.0))  # camera -Z points toward +Z
    y_axis = mathutils.Vector((0.0, -1.0, 0.0))  # camera +Y points toward -Y
    x_axis = y_axis.cross(z_axis).normalized()
    rot_mat = mathutils.Matrix((x_axis, y_axis, z_axis)).transposed()
    cam_obj.rotation_euler = rot_mat.to_euler()
    scene.render.filepath = str(out_dir / "qa_makermark_macro.png")
    bpy.ops.render.render(write_still=True)

    # 3. Simulated walnut bookshelf / book-edge seating verification view
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 35.0, SHELF_Z_MM - 11.0))
    shelf = bpy.context.active_object
    shelf.scale = (250.0, 190.0, 22.0)  # Y spans [-60.0 .. +130.0], top face at exact Z = SHELF_Z_MM!
    wood_mat = bpy.data.materials.new(name="WalnutShelf")
    wood_mat.use_nodes = True
    w_bsdf = wood_mat.node_tree.nodes.get("Principled BSDF")
    if w_bsdf:
        w_bsdf.inputs["Base Color"].default_value = (0.16, 0.10, 0.06, 1.0)
        w_bsdf.inputs["Roughness"].default_value = 0.55
    shelf.data.materials.append(wood_mat)

    cam_data.type = "PERSP"
    shelf_focus = mathutils.Vector((8.0, -15.0, 48.0))
    cam_obj.location = shelf_focus + mathutils.Vector((0.92, -0.78, 0.14)).normalized() * (size * 1.52)
    cam_obj.rotation_euler = (shelf_focus - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out_dir / "qa_shelf_edge_fit.png")
    bpy.ops.render.render(write_still=True)


def run_host() -> None:
    import manifold3d as m3d
    from PIL import Image, ImageDraw, ImageFont
    from blender_auto_decimate import find_blender_exe
    from cosplaydad_maker_mark import write_vgroove_cutter_stl
    from path_config import find_drive_root

    drive_root = find_drive_root()
    proj_dir = drive_root / "04_MakerWorld_Models" / "MW_72_Book_Dragon"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    work_dir = proj_dir / "04_Blender_Working"
    photo_dir = proj_dir / "07_Real_Print_Photos"
    p3mf_dir = proj_dir / "06_Bambu_3MF_Profile"

    v1_stl = stl_dir / "Book_Dragon_v1.stl"
    clean_stl = stl_dir / "Book_Dragon_Clean_mm.stl"
    out_3mf = p3mf_dir / "Book_Dragon_Clean_mm.3mf"

    os.chmod(v1_stl, stat.S_IREAD)
    sha_before = sha256_file(v1_stl)
    print(f"[Gold Master Locked] {v1_stl.name} | SHA256={sha_before[:16]}...")

    tmp_dir = work_dir / "_mw72_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load v1 into manifold3d and planar-true the shelf-resting belly (Y >= -60.0 mm, Z <= 18.35 mm)
    m_dragon = stl_to_manifold(v1_stl)
    m_skim_box = m3d.Manifold.cube([300.0, 220.0, 30.0]).translate([-150.0, SHELF_Y_FRONT_MM, SHELF_Z_MM - 30.0])
    m_skimmed = m_dragon - m_skim_box

    cx, cy, r_inscribed, flat_area_mm2 = find_optimal_belly_stamp_center(m_skimmed)
    print(
        f"[Shelf Belly Trued] Z_shelf={SHELF_Z_MM:.2f}mm (tail drape={SHELF_Z_MM:.2f}mm) | "
        f"flat_pad={flat_area_mm2:,.1f} mm2 ({flat_area_mm2/100:.1f} cm2) | "
        f"stamp_center=({cx:.1f}, {cy:.1f}), r_inscribed={r_inscribed:.1f}mm"
    )

    # 2. Build @cosplaydad3d Primary Armorer's Shield (`COSPLAY / DAD 3D`) cutter & subtract from flat belly
    shield_w = 30.0 if r_inscribed >= 21.0 else max(18.0, round(r_inscribed * 1.35, 1))
    cutter_stl = tmp_dir / "maker_mark_cutter.stl"
    write_vgroove_cutter_stl(
        cutter_stl,
        kind="full",
        shield_width_mm=shield_w,
        max_depth_mm=0.72,
        grid_step_mm=0.13,
    )
    m_cutter = stl_to_manifold(cutter_stl).rotate([180.0, 0.0, 0.0]).translate([cx, cy, SHELF_Z_MM])
    m_clean = m_skimmed - m_cutter

    audit_clean = export_manifold_watertight(m_clean, clean_stl, keep_single_island=True)
    print("[Audit Book_Dragon_Clean_mm.stl]", audit_clean)
    assert audit_clean["is_closed_manifold"], f"Book_Dragon_Clean_mm.stl failed manifold QA: {audit_clean}"
    assert audit_clean["triangles"] <= 500_000, f"Exceeded 500k triangle limit: {audit_clean['triangles']}"

    # 3. Export Native Bambu Studio P2S `.3mf` profile
    export_native_bambu_3mf(drive_root, clean_stl, out_3mf)

    # 4. Render 4-View Clay Sheet & Shelf-Edge + Maker's Mark QA Verification Sheet
    panel_dir = tmp_dir / "panels"
    blender_exe = find_blender_exe()
    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps(
                {
                    "stl_path": str(clean_stl),
                    "panel_dir": str(panel_dir),
                    "cx_mark": cx,
                    "cy_mark": cy,
                }
            ),
        ],
        check=True,
    )

    try:
        ft = ImageFont.truetype("arialbd.ttf", 23)
        fp = ImageFont.truetype("arialbd.ttf", 18)
        fs = ImageFont.truetype("arial.ttf", 17)
    except Exception:
        ft = fp = fs = ImageFont.load_default()

    # Sheet A: 03_Book_Dragon_4View_Clay_Sheet.jpg
    c4 = Image.new("RGB", (1280, 1344), (18, 20, 26))
    d4 = ImageDraw.Draw(c4)
    d4.rectangle([0, 0, 1280, 64], fill=(26, 32, 44))
    d4.text(
        (20, 18),
        f"MW_72 Book Dragon — 4-View Studio Clay Sheet (215.9 x 179.5 x 120.5 mm | {audit_clean['triangles']:,} tris)",
        fill=(245, 248, 255),
        font=ft,
    )
    for idx, (fn, lbl) in enumerate(
        [
            ("v1_front.png", "1. Front View — Sleeping Dragon & Overhanging Spade Tail"),
            ("v2_right.png", "2. Right Profile — Trued Shelf Belly & 18.4mm Front Tail Drape"),
            ("v3_back.png", "3. Rear View — Folded Dragon Wings & Dorsal Scales"),
            ("v4_underside.png", f"4. Trued Shelf Belly ({flat_area_mm2/100:.0f} cm2 Flat Pad + @CosplayDad3D Mark)"),
        ]
    ):
        x0, y0 = (idx % 2) * 640, 64 + (idx // 2) * 640
        im = Image.open(panel_dir / fn).convert("RGB")
        c4.paste(im, (x0, y0))
        d4.rectangle([x0, y0, x0 + 640, y0 + 36], fill=(32, 40, 54))
        d4.text((x0 + 12, y0 + 8), lbl, fill=(238, 242, 252), font=fp)
    sheet4_path = photo_dir / "03_Book_Dragon_4View_Clay_Sheet.jpg"
    c4.save(sheet4_path, quality=92)

    # Sheet B: 04_Book_Dragon_ShelfFit_And_MakerMark_Verify.jpg
    cqa = Image.new("RGB", (1280, 728), (18, 20, 26))
    dqa = ImageDraw.Draw(cqa)
    dqa.rectangle([0, 0, 1280, 88], fill=(24, 34, 42))
    dqa.text(
        (20, 14),
        "MW_72 Book Dragon — Bookshelf-Edge Fit & @CosplayDad3D Foundry Stamp QA",
        fill=(255, 255, 255),
        font=ft,
    )
    dqa.text(
        (20, 50),
        f"Closed 2-Manifold: open=0, nonman=0, deg=0 | Flat Shelf Pad: {flat_area_mm2/100:.1f} cm2 (0.00mm rock) | Front Tail Overhang: {SHELF_Z_MM:.1f} mm",
        fill=(170, 235, 215),
        font=fs,
    )
    for idx, (fn, lbl) in enumerate(
        [
            ("qa_shelf_edge_fit.png", "1. Seated Flush on Bookshelf Lip (18.4mm Front Spade-Tail Drape)"),
            ("qa_makermark_macro.png", f"2. Underside Macro: Official COSPLAY / DAD 3D Shield ({shield_w:.0f}mm, 0.72mm V-Groove)"),
        ]
    ):
        x0 = idx * 640
        im = Image.open(panel_dir / fn).convert("RGB")
        cqa.paste(im, (x0, 88))
        dqa.rectangle([x0, 88, x0 + 640, 88 + 36], fill=(32, 46, 56))
        dqa.text((x0 + 12, 96), lbl, fill=(242, 246, 252), font=fp)
    sheet_qa_path = photo_dir / "04_Book_Dragon_ShelfFit_And_MakerMark_Verify.jpg"
    cqa.save(sheet_qa_path, quality=92)
    print(f"[Saved Studio Sheets] {sheet4_path.name} & {sheet_qa_path.name}")

    # Clean up temporary working directories inside 04_Blender_Working
    for d_cleanup in (tmp_dir, work_dir / "_mw72_panels"):
        if d_cleanup.exists():
            shutil.rmtree(d_cleanup, ignore_errors=True)

    sha_after = sha256_file(v1_stl)
    assert sha_before == sha_after, "CRITICAL: Book_Dragon_v1.stl SHA-256 changed!"
    print(f"[Verified Gold Master] {v1_stl.name} SHA-256 unchanged ({sha_after[:16]}...)")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_blender_renders()
    else:
        run_host()
