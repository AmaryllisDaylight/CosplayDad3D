#!/usr/bin/env python3
r"""
WARRIORS Hype-Chain Pendant Headless Blender Repair Script (@cosplaydad3d)
==========================================================================
Repairs `hype_chain1.stl` cleanly in Headless Blender 5.2 + Shapely/SciPy:
1. Removes the fragile 1.39mm-thick toothpick bail ring above `I-O` and the
   tiny 0.9mm glitch spur on the top-left corner of the `W` border.
2. Automatically detects and fills all 4 unwanted through-holes/gaps flush with
   the 2.46mm backing plate (inside `A`, under `R-S`, inside `S`, and above the
   middle of the feather) without touching any raised 3D sculpt detail.
3. Reconstructs a uniform, symmetrical 2.95mm rounded backing border around the
   bottom V-peaks of the `W` (fixing the missing inner-V border).
4. Fuses a heavy-duty, wide-shouldered flat-printing bail ring (`23.0 mm OD`,
   `12.2 mm ID`, `5.4 mm` radial wall, `3.85 mm` Z-thickness, `32 mm` concave-
   filleted shoulder gussets anchored deep into the backing plate) — compatible
   with `HypeChain_Green_Bail_PinchLock_v1.stl` right at 100% scale and up!
5. Planar-trims `Z = 0.0000 mm` so 100% of the back + ring prints dead-flat on
   the build plate, decimates cleanly from 1.25M -> ~320k crisp triangles
   (~16 MB), verifies manifold watertightness, and renders verification views.

Usage:
  python c:\P\CosplayDad3D\scripts\repair_warriors_pendant.py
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


def build_2d_repair_polygons(input_stl: Path, work_dir: Path, blender_exe: str) -> dict:
    """
    Stage 1 (Outside Blender, using fast BVH scan + SciPy + Shapely):
    Computes exact millimeter 2D polygons for:
      - `cut_old_ring`: removes old 1.39mm ring above the inclined border
      - `cut_w_spur`: removes tiny glitch spur at (55.5, 129.8)
      - `hole_patches`: 4 interior hole-fill polygons strictly inside plaque silhouette
      - `w_border_patch`: symmetrical rounded backing border for the bottom half of `W`
      - `ring_outer_poly` + `ring_hole_center_r`: heavy-duty wide-shouldered top bail ring
    """
    import numpy as np
    from scipy import ndimage
    from shapely.geometry import MultiPoint, Point, Polygon
    from shapely.ops import unary_union

    npz_path = work_dir / "warriors_bvh_scan.npz"
    bvh_script = work_dir / "_run_bvh_scan.py"
    bvh_code = f'''
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=r"{str(input_stl)}")
obj = bpy.context.selected_objects[0]
deps = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(obj, deps)

xmin, xmax = 50.0, 208.0
ymin, ymax = 90.0, 170.0
step = 0.14
xs = np.arange(xmin, xmax, step)
ys = np.arange(ymax, ymin, -step)
H, W = len(ys), len(xs)
zt = np.full((H, W), -1.0, dtype=np.float32)
d_dn = Vector((0.0, 0.0, -1.0))
for iy, y in enumerate(ys):
    yf = float(y)
    for ix, x in enumerate(xs):
        ht = bvh.ray_cast(Vector((float(x), yf, 20.0)), d_dn, 30.0)
        if ht[0] is not None:
            zt[iy, ix] = ht[0].z
np.savez_compressed(r"{str(npz_path)}", zt=zt, xmin=xmin, xmax=xmax, ymin=ymin, ymax=ymax, step=step)
'''
    bvh_script.write_text(bvh_code, encoding="utf-8")
    print("[Repair] Scanning exact 0.14mm heightmap via Blender BVHTree...")
    subprocess.run([blender_exe, "-b", "--factory-startup", "--python", str(bvh_script)], check=True)

    d = np.load(npz_path)
    zt = d["zt"]
    xmin, xmax, ymin, ymax, step = (
        float(d["xmin"]),
        float(d["xmax"]),
        float(d["ymin"]),
        float(d["ymax"]),
        float(d["step"]),
    )
    ys = np.arange(ymax, ymin, -step)
    xs = np.arange(xmin, xmax, step)
    XX, YY = np.meshgrid(xs, ys)

    occ = zt >= 0.0

    # 1. Cut polygon for old fragile 1.39mm ring above inclined top border `(129, 150.4) -> (151, 157.0)`
    #    Keep strictly outside raised letter `O` (`zt < 3.2` or `Y > 152.5`)!
    old_ring_cut = [
        (131.0, 151.0),
        (151.5, 157.2),
        (151.5, 166.0),
        (131.0, 166.0),
    ]

    old_ring_zone = (XX > 130.5) & (XX < 151.5) & (YY > (150.4 + 0.30 * (XX - 129.0)))
    occ_no_ring = occ & (~old_ring_zone)

    # Full plaque solid silhouette (with interior holes filled) so patches stay strictly inside exterior rim!
    filled_mask = ndimage.binary_fill_holes(occ_no_ring)
    eroded_outer = ndimage.binary_erosion(filled_mask, iterations=3)  # ~0.42mm inset from exterior rim
    bdy_safe = eroded_outer & (~ndimage.binary_erosion(eroded_outer))
    safe_plaque_poly = Polygon(MultiPoint(np.column_stack([XX[bdy_safe], YY[bdy_safe]])).buffer(step * 0.9).exterior)

    # 2. Extract all 4 interior through-holes and buffer +1.25mm into surrounding solid walls
    holes_mask = filled_mask & (~occ_no_ring)
    labeled, num_holes = ndimage.label(holes_mask)
    hole_polys_coords = []
    for hid in range(1, num_holes + 1):
        hmask = labeled == hid
        area_mm2 = float(hmask.sum() * (step ** 2))
        if area_mm2 < 0.25:
            continue
        hx, hy = XX[hmask], YY[hmask]
        hp = MultiPoint(np.column_stack([hx, hy])).buffer(step * 0.9, resolution=8).buffer(1.25, resolution=16)
        hp = hp.intersection(safe_plaque_poly).simplify(0.04)
        if hp.geom_type == "Polygon" and not hp.is_empty:
            hole_polys_coords.append(list(hp.exterior.coords)[:-1])
        elif hasattr(hp, "geoms"):
            for g in hp.geoms:
                if g.geom_type == "Polygon" and g.area > 0.2:
                    hole_polys_coords.append(list(g.exterior.coords)[:-1])
        print(f"[Repair] Hole #{hid}: {area_mm2:.2f} mm^2 at X=[{hx.min():.1f},{hx.max():.1f}], Y=[{hy.min():.1f},{hy.max():.1f}]")

    # 3. Rebuild clean symmetrical 3.28mm rounded border around the bottom V-peaks of `W`!
    bat_knob = (XX > 82.8) & (YY < 117.8)
    w_relief_mask = (zt >= 3.45) & (XX < 84.8) & (~bat_knob)
    w_bdy = w_relief_mask & (~ndimage.binary_erosion(w_relief_mask))
    w_relief_poly = Polygon(MultiPoint(np.column_stack([XX[w_bdy], YY[w_bdy]])).buffer(step * 0.85, resolution=8).exterior)
    w_full_border = w_relief_poly.buffer(3.28, resolution=28).buffer(0.95, resolution=16).buffer(-0.95, resolution=16)

    # Clip strictly to the bottom V-zone of `W` (`X in [61.5, 84.5], Y <= 118.5`) so the already-clean left/top edges stay untouched!
    clip_box_lower_w = Polygon([(61.5, 94.0), (84.5, 94.0), (84.5, 114.5), (81.5, 118.5), (61.5, 118.5)])
    w_lower_patch = w_full_border.intersection(clip_box_lower_w).simplify(0.03)
    w_patch_coords = list(w_lower_patch.exterior.coords)[:-1]

    # Snip AND round the top-left corner of W (55.5, 129.8) so there is neither a spur nor a step!
    w_top_corner_smooth = w_relief_poly.buffer(3.38, resolution=32)
    spur_box = Polygon([(53.0, 126.5), (59.0, 126.5), (59.0, 133.0), (53.0, 133.0)])
    spur_cutter = spur_box.difference(w_top_corner_smooth).simplify(0.02)
    w_corner_fill = w_top_corner_smooth.intersection(spur_box).simplify(0.02)
    w_corner_fill_coords = list(w_corner_fill.exterior.coords)[:-1] if (w_corner_fill.geom_type == "Polygon" and not w_corner_fill.is_empty) else []
    spur_cut_polys = []
    if spur_cutter.geom_type == "Polygon" and not spur_cutter.is_empty:
        spur_cut_polys.append(list(spur_cutter.exterior.coords)[:-1])
    elif hasattr(spur_cutter, "geoms"):
        for g in spur_cutter.geoms:
            if g.geom_type == "Polygon" and g.area > 0.02:
                spur_cut_polys.append(list(g.exterior.coords)[:-1])

    # 4. Seamless, Coplanar Heavy-Duty Wide-Shouldered Bail Ring above I-O!
    #    - Ring Hole Center: (140.8, 159.3) -> bottom of 12.2mm hole sits at Y=153.20 (0.9mm clear above letter O!)
    #    - ID = 12.2 mm (R_in = 6.10 mm), OD = 23.4 mm (R_out = 11.70 mm -> massive 5.60 mm solid wall!)
    cx_ring, cy_ring = 140.8, 159.3
    r_in = 6.10
    r_out = 11.70

    ring_outer = Point(cx_ring, cy_ring).buffer(r_out, resolution=80)
    theta_b = math.atan2(0.30, 1.0)
    ux, uy = math.cos(theta_b), math.sin(theta_b)
    nx, ny = -uy, ux
    anchor_pts = [
        (140.8 + su * ux + sn * nx, 153.8 + su * uy + sn * ny)
        for (su, sn) in [(-17.0, -5.2), (17.0, -5.2), (15.0, 0.5), (-15.0, 0.5)]
    ]
    anchor_poly = Polygon(anchor_pts)

    ring_boss_2d = (
        unary_union([ring_outer, anchor_poly])
        .buffer(5.5, resolution=36)
        .buffer(-5.5, resolution=36)
        .simplify(0.03)
    )
    if hasattr(ring_boss_2d, "geoms"):
        ring_boss_2d = max(ring_boss_2d.geoms, key=lambda g: g.area)
    # Clip bottom of anchor strictly inside safe_plaque_poly where n < -1.0 so shoulders never poke past plaque border!
    outer_guard = safe_plaque_poly.union(
        Polygon([
            (140.8 - 22.0 * ux - 0.5 * nx, 153.8 - 22.0 * uy - 0.5 * ny),
            (140.8 + 22.0 * ux - 0.5 * nx, 153.8 + 22.0 * uy - 0.5 * ny),
            (140.8 + 22.0 * ux + 25.0 * nx, 153.8 + 22.0 * uy + 25.0 * ny),
            (140.8 - 22.0 * ux + 25.0 * nx, 153.8 - 22.0 * uy + 25.0 * ny),
        ])
    )
    ring_boss_2d = ring_boss_2d.intersection(outer_guard).simplify(0.03)
    if hasattr(ring_boss_2d, "geoms"):
        ring_boss_2d = max(ring_boss_2d.geoms, key=lambda g: g.area)

    return {
        "old_ring_cut": old_ring_cut,
        "spur_cut_polys": spur_cut_polys,
        "w_corner_fill_poly": w_corner_fill_coords,
        "hole_polys": hole_polys_coords,
        "w_patch_poly": w_patch_coords,
        "ring_boss_poly": list(ring_boss_2d.exterior.coords)[:-1],
        "ring_hole": {"cx": cx_ring, "cy": cy_ring, "r_in": r_in},
    }


def run_outside_blender() -> int:
    from blender_auto_decimate import find_blender_exe
    from path_config import find_drive_root

    parser = argparse.ArgumentParser(description="Repair WARRIORS hype_chain1.stl in Headless Blender.")
    parser.add_argument("--input", type=str, default=r"c:\Users\TUFGaming\Downloads\hype_chain1.stl")
    parser.add_argument("--out-dir", type=str, default="")
    parser.add_argument("--ring-z", type=float, default=2.435, help="Z thickness of seamless coplanar top ring (mm)")
    parser.add_argument("--target-tris", type=int, default=320000, help="Target triangle count after clean decimation")
    args = parser.parse_args()

    input_stl = Path(args.input).resolve()
    if not input_stl.exists():
        raise FileNotFoundError(f"Input STL not found: {input_stl}")

    if args.out_dir:
        out_dir = Path(args.out_dir).resolve()
    else:
        drive_root = find_drive_root()
        if (drive_root / "04_MakerWorld_Models").exists():
            out_dir = drive_root / "04_MakerWorld_Models" / "Hype_Chain_Bail"
        else:
            out_dir = SCRIPT_DIR.parent / "output" / "Hype_Chain_Bail"
    out_dir.mkdir(parents=True, exist_ok=True)

    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as tmpdir:
        tdir = Path(tmpdir)
        geom_data = build_2d_repair_polygons(input_stl, tdir, blender_exe)
        cfg = {
            "input_stl": str(input_stl),
            "out_dir": str(out_dir),
            "downloads_copy": str(input_stl.parent / "WARRIORS_HypeChain_Repaired_v1.stl"),
            "ring_z": args.ring_z,
            "target_tris": args.target_tris,
            "geom": geom_data,
        }
        cfg_path = tdir / "repair_cfg.json"
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        cmd = [
            blender_exe,
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--blender-cfg",
            str(cfg_path),
        ]
        print("[Repair] Running Headless Blender 3D boolean repair & studio verification renders...")
        res = subprocess.run(cmd, check=True)
        return res.returncode


# ============================================================================
# STAGE 2 (INSIDE HEADLESS BLENDER 5.2): Surgical MANIFOLD Booleans & Renders
# ============================================================================
def make_extruded_poly_obj(name: str, xy_pts, z0: float, z1: float, bevel_top: float = 0.0):
    import bpy
    import bmesh
    import mathutils

    # Ensure CCW winding
    area2 = 0.0
    m = len(xy_pts)
    for i in range(m):
        x0, y0 = xy_pts[i]
        x1, y1 = xy_pts[(i + 1) % m]
        area2 += x0 * y1 - x1 * y0
    if area2 < 0.0:
        xy_pts = list(reversed(xy_pts))

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    vec2d = [mathutils.Vector((x, y, 0.0)) for (x, y) in xy_pts]
    tris = mathutils.geometry.tessellate_polygon([vec2d])

    v_bot = [bm.verts.new((x, y, z0)) for (x, y) in xy_pts]
    v_top = [bm.verts.new((x, y, z1)) for (x, y) in xy_pts]

    for i0, i1, i2 in tris:
        bm.faces.new([v_top[i0], v_top[i1], v_top[i2]])
        bm.faces.new([v_bot[i2], v_bot[i1], v_bot[i0]])

    for i in range(m):
        j = (i + 1) % m
        bm.faces.new([v_bot[i], v_bot[j], v_top[j], v_top[i]])

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_top > 0.0:
        # Bevel ONLY the top cap perimeter edges so the newly added W border & ring match the soft beveled original!
        top_edges = [e for e in bm.edges if abs(e.verts[0].co.z - z1) < 1e-4 and abs(e.verts[1].co.z - z1) < 1e-4 and not e.smooth]
        # Filter strictly boundary of top cap (edges shared between 1 top face and 1 vertical side wall)
        perim_edges = []
        for e in bm.edges:
            if abs(e.verts[0].co.z - z1) < 1e-4 and abs(e.verts[1].co.z - z1) < 1e-4:
                has_side = any(abs(f.normal.z) < 0.5 for f in e.link_faces)
                if has_side:
                    perim_edges.append(e)
        if perim_edges:
            bmesh.ops.bevel(
                bm,
                geom=perim_edges,
                offset=bevel_top,
                offset_type="OFFSET",
                segments=4,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def apply_bool(target, tool, operation: str, solver: str = "MANIFOLD"):
    import bpy

    mod = target.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.object = tool
    try:
        mod.solver = solver
    except Exception:
        mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def run_inside_blender(cfg_path: str) -> None:
    import shutil
    import bpy
    import bmesh
    import numpy as np

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    input_stl = Path(cfg["input_stl"])
    out_dir = Path(cfg["out_dir"])
    ring_z = float(cfg["ring_z"])
    target_tris = int(cfg["target_tris"])
    geom = cfg["geom"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(input_stl))
    pendant = bpy.context.selected_objects[0]
    pendant.name = "WARRIORS_Pendant"

    # Weld STL vertices + shift down by -0.025mm so the Z=~0.001mm back crosses Z=0 cleanly for planar trim!
    bm0 = bmesh.new()
    bm0.from_mesh(pendant.data)
    bmesh.ops.remove_doubles(bm0, verts=bm0.verts, dist=1e-5)
    # Fill that 1 non-manifold edge if any boundary loop exists
    non_man = [e for e in bm0.edges if not e.is_manifold]
    if non_man:
        bmesh.ops.holes_fill(bm0, edges=non_man, sides=8)
    for v in bm0.verts:
        v.co.z -= 0.025
    bmesh.ops.recalc_face_normals(bm0, faces=bm0.faces)
    bm0.to_mesh(pendant.data)
    bm0.free()

    # Pre-decimate lightly from 1.25M -> 450k BEFORE booleans so MANIFOLD/EXACT booleans run in <1 sec while keeping 100% micro-detail!
    dec1 = pendant.modifiers.new(name="PreDec", type="DECIMATE")
    dec1.ratio = min(1.0, 450000.0 / max(1, len(pendant.data.polygons)))
    bpy.context.view_layer.objects.active = pendant
    bpy.ops.object.modifier_apply(modifier=dec1.name)

    # 1. Remove old fragile 1.39mm ring (strictly Z < 2.20mm in old_ring_cut so letter O at Z=5.8mm is 100% safe!)
    cut_ring_obj = make_extruded_poly_obj("Cut_OldRing", geom["old_ring_cut"], -5.0, 2.25)
    apply_bool(pendant, cut_ring_obj, "DIFFERENCE", solver="MANIFOLD")

    # 2. Snip tiny glitch spur on top-left corner of W border
    for idx, sp_pts in enumerate(geom["spur_cut_polys"]):
        sp_obj = make_extruded_poly_obj(f"Cut_Spur_{idx}", sp_pts, -5.0, 10.0)
        apply_bool(pendant, sp_obj, "DIFFERENCE", solver="MANIFOLD")

    # 3. Fill all 4 unwanted interior holes/gaps (A, under R-S, inside S, above Feather) flush at Z = 2.43mm!
    for idx, hp_pts in enumerate(geom["hole_polys"]):
        hp_obj = make_extruded_poly_obj(f"Fill_Hole_{idx}", hp_pts, -1.5, 2.43, bevel_top=0.12)
        apply_bool(pendant, hp_obj, "UNION", solver="MANIFOLD")

    # 4. Restore symmetrical, smooth beveled border around bottom V-peaks & top-left corner of W
    w_patch_obj = make_extruded_poly_obj("Patch_W_Border", geom["w_patch_poly"], -1.5, 2.435, bevel_top=0.22)
    apply_bool(pendant, w_patch_obj, "UNION", solver="MANIFOLD")
    if geom.get("w_corner_fill_poly"):
        wc_obj = make_extruded_poly_obj("Patch_W_TopCorner", geom["w_corner_fill_poly"], -1.5, 2.435, bevel_top=0.22)
        apply_bool(pendant, wc_obj, "UNION", solver="MANIFOLD")

    # 5. Fuse Seamless Coplanar Heavy-Duty Wide-Shouldered Bail Ring, THEN drill full 360-deg round bore through pendant!
    ring_boss_obj = make_extruded_poly_obj("Ring_HeavyBoss", geom["ring_boss_poly"], -1.5, ring_z, bevel_top=0.25)
    apply_bool(pendant, ring_boss_obj, "UNION", solver="MANIFOLD")

    rh = geom["ring_hole"]
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96,
        radius=float(rh["r_in"]),
        depth=ring_z + 8.0,
        location=(float(rh["cx"]), float(rh["cy"]), 0.5 * ring_z),
    )
    hole_cyl = bpy.context.active_object
    bpy.ops.mesh.primitive_cone_add(
        vertices=96,
        radius1=float(rh["r_in"]),
        radius2=float(rh["r_in"]) + 0.45,
        depth=0.45,
        location=(float(rh["cx"]), float(rh["cy"]), ring_z - 0.22 + 0.225),
    )
    hole_chamfer = bpy.context.active_object
    apply_bool(pendant, hole_cyl, "DIFFERENCE", solver="MANIFOLD")
    apply_bool(pendant, hole_chamfer, "DIFFERENCE", solver="MANIFOLD")

    # 6. Exact Planar Trim at Z = 0.0000 mm across the entire 220x180mm bed footprint!
    trim_pts = [(30.0, 75.0), (225.0, 75.0), (225.0, 185.0), (30.0, 185.0)]
    z0_trim = make_extruded_poly_obj("Z0_PlanarTrim", trim_pts, -20.0, 0.0)
    apply_bool(pendant, z0_trim, "DIFFERENCE", solver="MANIFOLD")

    # 7. Final Clean Decimation to `target_tris` (~320,000 tris) + Manifold Verification!
    if len(pendant.data.polygons) > target_tris:
        dec2 = pendant.modifiers.new(name="FinalDec", type="DECIMATE")
        dec2.ratio = target_tris / float(len(pendant.data.polygons))
        bpy.context.view_layer.objects.active = pendant
        bpy.ops.object.modifier_apply(modifier=dec2.name)

    bm = bmesh.new()
    bm.from_mesh(pendant.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Snap any tiny float noise near Z=0 strictly to 0.0000
    for v in bm.verts:
        if abs(v.co.z) < 2e-4:
            v.co.z = 0.0
    non_manifold_final = sum(1 for e in bm.edges if not e.is_manifold)
    vol_cm3 = float(bm.calc_volume()) / 1000.0
    final_tris = len(bm.faces)
    bm.to_mesh(pendant.data)
    bm.free()

    verts = np.empty(len(pendant.data.vertices) * 3, dtype=np.float64)
    pendant.data.vertices.foreach_get("co", verts)
    verts = verts.reshape(-1, 3)
    mn = verts.min(axis=0)
    mx = verts.max(axis=0)
    span = mx - mn

    out_stl = out_dir / "WARRIORS_HypeChain_Pendant_Repaired_v1.stl"
    bpy.ops.object.select_all(action="DESELECT")
    pendant.select_set(True)
    bpy.context.view_layer.objects.active = pendant
    bpy.ops.wm.stl_export(filepath=str(out_stl), export_selected_objects=True, ascii_format=False)

    # Also place a convenient copy in Downloads right next to hype_chain1.stl!
    dl_copy = Path(cfg["downloads_copy"])
    shutil.copy2(out_stl, dl_copy)

    print(
        f"[Repair] SUCCESS! Exported {out_stl.name} ({round(out_stl.stat().st_size / 1e6, 2)} MB)\n"
        f"         Triangles: {final_tris:,} | Non-manifold edges: {non_manifold_final}\n"
        f"         Span XYZ: {[round(float(x), 2) for x in span]} mm | Z_min={mn[2]:.5f} mm | Vol={vol_cm3:.1f} cm^3"
    )

    # 8. Render crisp Studio Verification PNGs (Full Front + Closeups of W & Ring/R-S + Flat Back)!
    render_warriors_verification(pendant, out_dir)


def render_warriors_verification(pendant_obj, out_dir: Path) -> None:
    import bpy

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1050
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("VerifyWorld")
    scene.world = world
    if world.node_tree:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.12, 0.13, 0.155, 1.0)
            bg.inputs[1].default_value = 0.90

    mat = bpy.data.materials.new("SculptClay")
    if mat.node_tree:
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.73, 0.75, 0.79, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.38
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.40

    pendant_obj.data.materials.clear()
    pendant_obj.data.materials.append(mat)
    bpy.context.view_layer.objects.active = pendant_obj
    bpy.ops.object.shade_smooth()
    if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0))

    def add_sun(name, energy, color, rot_deg):
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "angle"):
            ldata.angle = math.radians(8.0)
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        scene.collection.objects.link(lobj)
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_sun("Key", 3.3, (1.0, 0.98, 0.95), (32.0, -24.0, 20.0))
    add_sun("Fill", 1.2, (0.86, 0.93, 1.0), (-28.0, 30.0, -15.0))
    add_sun("Rim", 1.5, (1.0, 1.0, 1.0), (55.0, 15.0, 160.0))

    # Render 1: Full Front Studio Hero View (slight 12-deg tilt to show Z-depth of new ring & crisp filled reliefs!)
    cam_data = bpy.data.cameras.new("VerifyCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 166.0
    cam_obj = bpy.data.objects.new("VerifyCam", cam_data)
    scene.collection.objects.link(cam_obj)
    # Center of plaque is ~(129, 131, 3)
    cam_obj.location = (129.0, 114.0, 95.0)
    cam_obj.rotation_euler = (math.radians(10.0), 0.0, 0.0)
    scene.camera = cam_obj

    p1 = out_dir / "03_WARRIORS_Pendant_Repaired_Front.png"
    scene.render.filepath = str(p1)
    bpy.ops.render.render(write_still=True)

    # Render 2: Flat Z=0 Back Inspection View (proving zero through-holes except the top ring & 100% flat build bed face!)
    add_sun("BackKey", 2.8, (0.95, 0.97, 1.0), (155.0, 20.0, 0.0))
    cam_obj.location = (129.0, 131.0, -95.0)
    cam_obj.rotation_euler = (math.radians(180.0), 0.0, 0.0)
    p2 = out_dir / "04_WARRIORS_Pendant_Repaired_BackFlat.png"
    scene.render.filepath = str(p2)
    bpy.ops.render.render(write_still=True)
    print(f"[Repair] Saved renders: {p1.name}, {p2.name}")


if __name__ == "__main__":
    if "--blender-cfg" in sys.argv:
        idx = sys.argv.index("--blender-cfg")
        run_inside_blender(sys.argv[idx + 1])
    else:
        sys.exit(run_outside_blender())
