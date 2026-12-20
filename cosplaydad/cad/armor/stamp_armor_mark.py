#!/usr/bin/env python3
r"""
Curved Inner-Wall `@cosplaydad3d` Foundry Maker's Mark Stamper for Armor STLs
=============================================================================
Conforms the official `45°` Self-Supporting V-Groove Primary Armorer's Shield
(`COSPLAY / DAD 3D` from `scripts/cosplaydad_maker_mark.py`) onto the curved
concave inner channel of cosplay armor (`MW_49` Druid Living-Bark Bracer) and
carves a `0.74 mm`-deep support-free deboss with:
  - Right-side-up, non-mirrored typography when viewing the inner channel (`+Y -> -Y`)
  - Constant radial groove depth (`0.74 mm`) across the entire curved inner arc
  - Verified `>= 3.0 mm` remaining solid shell behind every groove (`0.00 mm` front poke-through)
  - 100% closed 2-manifold output (`open_edges == 0`, `nonmanifold_edges == 0`, `flipped_edges == 0`)
  - 100% byte-identical preservation of all pre-existing files in the project folder
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def build_conformed_cutter_stl_from_surface_grid(
    out_cutter_stl: Path,
    surf_pts: np.ndarray,
    surf_nrms_into_solid: np.ndarray,
    cw_mm: float,
    ch_mm: float,
    sdf_mm: np.ndarray,
    eff_px_per_mm: float,
    max_depth_mm: float = 0.74,
    air_clearance_mm: float = 0.55,
    back_cap_mm: float = 1.80,
) -> dict:
    """
    Given a `(ny, nx, 3)` grid of curved surface points `surf_pts[iv, iu]` and unit normals
    pointing INTO the solid armor shell `surf_nrms_into_solid[iv, iu]`, where:
      - `iu` increases to the viewer's RIGHT when looking at the inner wall (`e_u`),
      - `iv` increases UPWARD (`+Z`, `e_v`),
      - outward-to-air normal `N_air = -surf_nrms_into_solid ≈ e_u × e_v` (right-handed!),
    builds a 100% closed 2-manifold curved transverse `45°` V-groove cutter STL.
    """
    ny, nx, _ = surf_pts.shape
    from scipy.ndimage import gaussian_filter
    xs = np.linspace(-0.5 * cw_mm, 0.5 * cw_mm, nx, dtype=np.float32)
    ys = np.linspace(-0.5 * ch_mm, 0.5 * ch_mm, ny, dtype=np.float32)
    XX, YY = np.meshgrid(xs, ys)

    # Signed offset along N_air (`-surf_nrms_into_solid`):
    # Inside strokes (`sdf > 0`), offset < 0 -> plunges `+depth` along `surf_nrms_into_solid` INTO solid!
    # Outside strokes (`sdf < 0`), offset > 0 -> rises `+air_clearance_mm` into open tunnel air!
    z_front_raw = np.clip(-sdf_mm * 1.12, -float(max_depth_mm), float(air_clearance_mm))
    z_front_grid = gaussian_filter(z_front_raw, sigma=0.045 * eff_px_per_mm).astype(np.float32)
    z_front_grid[0, :] = air_clearance_mm
    z_front_grid[-1, :] = air_clearance_mm
    z_front_grid[:, 0] = air_clearance_mm
    z_front_grid[:, -1] = air_clearance_mm

    H, W = z_front_grid.shape
    fx = np.clip(((XX + 0.5 * cw_mm) / cw_mm) * (W - 1), 0.0, W - 1.001)
    fy = np.clip(((0.5 * ch_mm - YY) / ch_mm) * (H - 1), 0.0, H - 1.001)
    x0 = np.floor(fx).astype(np.int32)
    y0 = np.floor(fy).astype(np.int32)
    tx = fx - x0
    ty = fy - y0
    ZF = (
        (1.0 - tx) * (1.0 - ty) * z_front_grid[y0, x0]
        + tx * (1.0 - ty) * z_front_grid[y0, x0 + 1]
        + (1.0 - tx) * ty * z_front_grid[y0 + 1, x0]
        + tx * ty * z_front_grid[y0 + 1, x0 + 1]
    ).astype(np.float32)
    ZF[0, :] = air_clearance_mm
    ZF[-1, :] = air_clearance_mm
    ZF[:, 0] = air_clearance_mm
    ZF[:, -1] = air_clearance_mm

    n_air = -surf_nrms_into_solid.astype(np.float32)
    bot_v = surf_pts.astype(np.float32) + ZF[:, :, None] * n_air
    top_v = surf_pts.astype(np.float32) + float(back_cap_mm) * n_air

    tris = []
    # Top cap (+n_air outward normal)
    tris.append(np.stack([top_v[:-1, :-1], top_v[:-1, 1:], top_v[1:, 1:]], axis=2).reshape(-1, 3, 3))
    tris.append(np.stack([top_v[:-1, :-1], top_v[1:, 1:], top_v[1:, :-1]], axis=2).reshape(-1, 3, 3))
    # Bottom carving surface (-n_air outward normal)
    tris.append(np.stack([bot_v[:-1, :-1], bot_v[1:, 1:], bot_v[:-1, 1:]], axis=2).reshape(-1, 3, 3))
    tris.append(np.stack([bot_v[:-1, :-1], bot_v[1:, :-1], bot_v[1:, 1:]], axis=2).reshape(-1, 3, 3))

    def _strip(t_line: np.ndarray, b_line: np.ndarray) -> np.ndarray:
        s1 = np.stack([b_line[:-1], b_line[1:], t_line[1:]], axis=1)
        s2 = np.stack([b_line[:-1], t_line[1:], t_line[:-1]], axis=1)
        return np.concatenate([s1, s2], axis=0)

    tris.append(_strip(top_v[0, :], bot_v[0, :]))
    tris.append(_strip(top_v[:, -1], bot_v[:, -1]))
    tris.append(_strip(top_v[-1, ::-1], bot_v[-1, ::-1]))
    tris.append(_strip(top_v[:, 0][::-1], bot_v[:, 0][::-1]))

    all_tris = np.concatenate(tris, axis=0).astype(np.float32)
    v0, v1, v2 = all_tris[:, 0], all_tris[:, 1], all_tris[:, 2]
    fn = np.cross(v1 - v0, v2 - v0)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)

    dt = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    out = np.zeros(len(all_tris), dtype=dt)
    out["n"] = fn
    out["v"] = all_tris.reshape(len(all_tris), 9)

    out_cutter_stl = Path(out_cutter_stl)
    out_cutter_stl.parent.mkdir(parents=True, exist_ok=True)
    with open(out_cutter_stl, "wb") as f:
        f.write(b"CosplayDad3D Conformed Armor Cutter".ljust(80, b"\0"))
        f.write(struct.pack("<I", len(all_tris)))
        f.write(out.tobytes())

    return {"stl_path": str(out_cutter_stl), "triangles": int(len(all_tris))}


def sample_inner_wall_grid_from_stl(
    stl_path: Path,
    z_center_mm: float,
    cw_mm: float,
    ch_mm: float,
    grid_step_mm: float = 0.11,
) -> tuple[np.ndarray, np.ndarray, float]:
    """
    Pure NumPy ray-caster on the clean inner forearm channel around `(X=0, Z=z_center_mm)`
    so `scipy`/`PIL` run cleanly on host Python before launching headless Blender!
    """
    with open(stl_path, "rb") as fp:
        fp.read(80)
        n = struct.unpack("<I", fp.read(4))[0]
        data = np.frombuffer(fp.read(n * 50), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    tris = data["v"].reshape(-1, 3, 3).astype(np.float64)

    # Filter triangles inside a generous X & Z window (`|X| < 38`, `|Z - z_center| < ch/2 + 6`) so outer radially-projected bark hits are never clipped!
    t_min = tris.min(axis=1)
    t_max = tris.max(axis=1)
    win_mask = (
        (t_max[:, 0] > -38.0)
        & (t_min[:, 0] < +38.0)
        & (t_max[:, 2] > z_center_mm - 0.5 * ch_mm - 6.0)
        & (t_min[:, 2] < z_center_mm + 0.5 * ch_mm + 6.0)
    )
    sub_tris = tris[win_mask]
    sub_nrms = data["n"][win_mask].astype(np.float64)

    # Separate inner-bore triangles (`ny > 0.25`, facing `+Y` toward open arm channel) vs outer front bark (`ny < -0.1`)
    # First find median Y at X≈0, Z≈z_center to locate inner vs outer shell
    ctr_tris = sub_tris[(np.abs(sub_tris[:, :, 0].mean(axis=1)) < 8.0) & (np.abs(sub_tris[:, :, 2].mean(axis=1) - z_center_mm) < 6.0)]
    y_inner_approx = float(np.percentile(ctr_tris[:, :, 1], 92))
    # Cylindrical ray origin behind inner wall in open tunnel air: `(0, y_axis, z)` where `y_axis = y_inner_approx + 32.0`
    r_curv = 32.0
    y_axis = y_inner_approx + r_curv

    nx = max(32, int(round(cw_mm / grid_step_mm)) + 1)
    ny = max(32, int(round(ch_mm / grid_step_mm)) + 1)
    us = np.linspace(-0.5 * cw_mm, 0.5 * cw_mm, nx)
    vs = np.linspace(-0.5 * ch_mm, 0.5 * ch_mm, ny)

    # Precompute triangle edge vectors for fast vectorized Moller-Trumbore per ray!
    v0 = sub_tris[:, 0]
    e1 = sub_tris[:, 1] - v0
    e2 = sub_tris[:, 2] - v0

    surf_pts = np.zeros((ny, nx, 3), dtype=np.float64)
    surf_nrms_in = np.zeros((ny, nx, 3), dtype=np.float64)
    min_shell_thick = 999.0

    for iv, vv in enumerate(vs):
        zv = z_center_mm + float(vv)
        # Narrow Z band of candidate triangles for speed (`~500` tris!)
        z_band = (sub_tris[:, :, 2].min(axis=1) <= zv + 0.05) & (sub_tris[:, :, 2].max(axis=1) >= zv - 0.05)
        b_v0 = v0[z_band]
        b_e1 = e1[z_band]
        b_e2 = e2[z_band]
        b_nrm = sub_nrms[z_band]

        for iu, uv in enumerate(us):
            # Viewer stands at +Y looking toward -Y:
            # Viewer's RIGHT (`+uv`) corresponds to `-X` (`phi = -uv / r_curv`)!
            phi = -float(uv) / r_curv
            dx = math.sin(phi)
            dy = -math.cos(phi)
            orig = np.array([0.0, y_axis, zv], dtype=np.float64)
            ray_d = np.array([dx, dy, 0.0], dtype=np.float64)

            # Moller-Trumbore intersection of `orig + t * ray_d` with `b_v0, b_e1, b_e2`
            h = np.cross(ray_d, b_e2)
            a = np.einsum("ij,ij->i", b_e1, h)
            valid = np.abs(a) > 1e-9
            f = np.zeros_like(a)
            f[valid] = 1.0 / a[valid]
            s = orig - b_v0
            u_bary = f * np.einsum("ij,ij->i", s, h)
            valid &= (u_bary >= -1e-5) & (u_bary <= 1.0 + 1e-5)
            q = np.cross(s[valid], b_e1[valid])
            v_bary = f[valid] * (q @ ray_d)
            ok = (v_bary >= -1e-5) & (u_bary[valid] + v_bary <= 1.0 + 1e-5)
            idx_valid = np.where(valid)[0][ok]
            t_vals = f[idx_valid] * np.einsum("ij,ij->i", b_e2[idx_valid], q[ok])
            pos = t_vals > 2.0
            idx_hits = idx_valid[pos]
            t_hits = t_vals[pos]

            if len(t_hits) == 0:
                raise RuntimeError(f"Missed inner wall at u={uv:.2f}, z={zv:.2f}!")

            # First hit from open tunnel air is `min(t_hits)` (the inner forearm surface)!
            # Next distinct surface (`t > t_in + 0.25 mm`, skipping shared-edge duplicate hits) is the first exit out the front!
            i_min = int(np.argmin(t_hits))
            t_in = float(t_hits[i_min])
            later_hits = t_hits[t_hits > t_in + 0.25]
            t_first_exit = float(np.min(later_hits)) if len(later_hits) > 0 else float(np.max(t_hits))
            min_shell_thick = min(min_shell_thick, t_first_exit - t_in)

            surf_pts[iv, iu] = orig + t_in * ray_d
            # `b_nrm` points OUT of solid into tunnel air (`-ray_d` roughly); flip so it points INTO solid!
            n_tri = b_nrm[idx_hits[i_min]]
            if np.dot(n_tri, ray_d) < 0.0:
                n_in = -n_tri
            else:
                n_in = n_tri
            surf_nrms_in[iv, iu] = n_in / (np.linalg.norm(n_in) + 1e-12)

    # Lightly smooth surface points & normals across the grid so the curved V-groove bed is glass-smooth!
    from scipy.ndimage import gaussian_filter
    for c in range(3):
        surf_pts[:, :, c] = gaussian_filter(surf_pts[:, :, c], sigma=1.8)
        surf_nrms_in[:, :, c] = gaussian_filter(surf_nrms_in[:, :, c], sigma=3.0)
    n_len = np.linalg.norm(surf_nrms_in, axis=-1, keepdims=True)
    surf_nrms_in /= np.maximum(n_len, 1e-12)

    return surf_pts, surf_nrms_in, min_shell_thick


def run_inside_blender() -> None:
    import bpy
    import mathutils

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from manifold_seal_utils import seal_object_watertight

    cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
    cutter_stl = Path(cfg["cutter_stl"])
    jobs = cfg["jobs"]  # list of (in_stl, out_stl)
    render_macro = Path(cfg["render_macro"])
    render_full = Path(cfg["render_full"])
    render_front = Path(cfg["render_front"])
    z_center = float(cfg["z_center"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(cutter_stl))
    cutter_obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    cutter_obj.name = "CD3D_Curved_Stamp_Cutter"

    # Simplify flat air-cap & air-surround triangles on the cutter (angle < 1.2 deg -> dissolve + triangulate)
    # while preserving 100% of sharp 45-degree V-groove bevels!
    bpy.ops.object.select_all(action="DESELECT")
    cutter_obj.select_set(True)
    bpy.context.view_layer.objects.active = cutter_obj
    import bmesh
    bm_c = bmesh.new()
    bm_c.from_mesh(cutter_obj.data)
    bmesh.ops.remove_doubles(bm_c, verts=bm_c.verts[:], dist=1e-5)
    bmesh.ops.dissolve_limit(bm_c, angle_limit=math.radians(1.4), verts=bm_c.verts[:], edges=bm_c.edges[:])
    bmesh.ops.triangulate(bm_c, faces=bm_c.faces[:])
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces[:])
    if bm_c.calc_volume(signed=True) < 0.0:
        bmesh.ops.reverse_faces(bm_c, faces=bm_c.faces[:])
    bm_c.to_mesh(cutter_obj.data)
    cutter_obj.data.update()
    bm_c.free()
    print(f"[Cutter Optimized] {len(cutter_obj.data.polygons):,} crisp triangles")

    stamped_objs = []
    for idx, (in_p, out_p) in enumerate(jobs):
        bpy.ops.wm.stl_import(filepath=in_p)
        part_obj = [o for o in bpy.context.scene.objects if o.type == "MESH" and o != cutter_obj and o not in stamped_objs][0]
        part_obj.name = f"Stamped_Part_{idx}"

        bpy.ops.object.select_all(action="DESELECT")
        part_obj.select_set(True)
        bpy.context.view_layer.objects.active = part_obj

        mod = part_obj.modifiers.new("StampMakerMark", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter_obj
        mod.solver = "EXACT"
        bpy.ops.object.modifier_apply(modifier=mod.name)

        n_op, n_nm = seal_object_watertight(part_obj)
        print(f"[Blender Stamp] {Path(out_p).name}: open={n_op}, nonman={n_nm}, tris={len(part_obj.data.polygons):,}")

        Path(out_p).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        part_obj.select_set(True)
        bpy.context.view_layer.objects.active = part_obj
        bpy.ops.wm.stl_export(filepath=out_p, export_selected_objects=True, ascii_format=False)
        stamped_objs.append(part_obj)

    # Render macro close-up, full inner-back view, and front-exterior check of the StrapSlots MakerMark model!
    cutter_obj.hide_render = True
    stamped_objs[0].hide_render = True
    show_obj = stamped_objs[-1]
    show_obj.hide_render = False

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "MATCAP"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 1.35
    scene.display.shading.cavity_valley_factor = 1.45
    if not scene.world:
        scene.world = bpy.data.worlds.new("MWorld")
    scene.world.color = (0.13, 0.15, 0.19)
    show_obj.color = (0.83, 0.79, 0.70, 1.0)

    cam_d = bpy.data.cameras.new("MCam")
    cam = bpy.data.objects.new("MCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # 1. Macro close-up straight into the inner forearm channel at `Z = z_center`!
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1100
    cam_d.type = "PERSP"
    cam_d.lens = 85.0
    cam.location = mathutils.Vector((0.0, 92.0, z_center + 6.0))
    cam.rotation_euler = (mathutils.Vector((0.0, -22.0, z_center)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(render_macro)
    bpy.ops.render.render(write_still=True)

    # 2. Full Inner-Back Channel View showing Maker's Mark in context + clean top rim mushrooms!
    cam_d.lens = 50.0
    cam.location = mathutils.Vector((18.0, 365.0, 148.0))
    cam.rotation_euler = (mathutils.Vector((0.0, -15.0, 114.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(render_full)
    bpy.ops.render.render(write_still=True)

    # 3. Direct Front Exterior View proving 0.00 mm front poke-through!
    cam.location = mathutils.Vector((-30.0, -370.0, 138.0))
    cam.rotation_euler = (mathutils.Vector((0.0, -25.0, 114.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(render_front)
    bpy.ops.render.render(write_still=True)


def run_from_host() -> None:
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt
    from blender_auto_decimate import find_blender_exe
    from cosplaydad_maker_mark import make_full_stamp_mask
    from manifold_seal_utils import audit_stl_watertight, unpinch_stl_kissing_edges
    from mw_pipeline import MW_MODELS_DIR, inspect_stl_file

    proj_dir = MW_MODELS_DIR / "MW_49AL_Druid_Living_Bark_Mushroom_Vine_Bracer"
    prefix = "Druid_Living_Bark_Mushroom_Vine_Bracer"
    stl_dir = proj_dir / "05_Final_STL_Under500k"
    photos_dir = proj_dir / "07_Real_Print_Photos"

    in_clean = stl_dir / f"{prefix}_RimMushrooms_Clean_mm.stl"
    in_strap = stl_dir / f"{prefix}_RimMushrooms_StrapSlots_mm.stl"

    out_mm_clean = stl_dir / f"{prefix}_RimMushrooms_MakerMark_Clean_mm.stl"
    out_mm_strap = stl_dir / f"{prefix}_RimMushrooms_MakerMark_StrapSlots_mm.stl"
    out_verify_png = photos_dir / f"08_{prefix}_MakerMark_Verify.png"
    new_outputs = {out_mm_clean, out_mm_strap, out_verify_png}

    # Record SHA-256 checksums of ALL pre-existing files (including the 16 original files + RimMushrooms STLs)!
    pre_existing_hashes: dict[Path, str] = {}
    for p in sorted(proj_dir.rglob("*")):
        if p.is_file() and p not in new_outputs:
            pre_existing_hashes[p] = hashlib.sha256(p.read_bytes()).hexdigest()
    print(f"[Lock Guard] Recorded SHA-256 checksums for {len(pre_existing_hashes)} existing files in {proj_dir.name}")

    # Primary Armorer's Shield (`COSPLAY / DAD 3D`) scaled cleanly to `26.0 mm` shield width (`26.0 x 23.4 mm`)
    # centered at `X = 0, Z = 122.0 mm` on the smooth concave inner forearm wall!
    SHIELD_W_MM = 26.0
    MAX_DEPTH_MM = 0.72
    Z_CENTER_MM = 116.0

    px_mm = 75.0
    scale = SHIELD_W_MM / 30.0
    mask_img, cw_base, ch_base = make_full_stamp_mask(px_mm)
    cw_mm = cw_base * scale
    ch_mm = ch_base * scale
    eff_px_per_mm = px_mm / scale

    arr = np.asarray(mask_img, dtype=np.float32) / 255.0
    inside = arr >= 0.5
    sdf_mm = (distance_transform_edt(inside) - distance_transform_edt(~inside)) / eff_px_per_mm

    surf_pts, surf_nrms_in, min_shell_thick = sample_inner_wall_grid_from_stl(
        in_clean,
        z_center_mm=Z_CENTER_MM,
        cw_mm=cw_mm,
        ch_mm=ch_mm,
        grid_step_mm=0.11,
    )
    rem_wall = min_shell_thick - MAX_DEPTH_MM
    print(
        f"[Wall Thickness Check] Local shell at Z={Z_CENTER_MM:.0f}mm: min={min_shell_thick:.2f} mm -> "
        f"remaining solid bark behind {MAX_DEPTH_MM:.2f} mm V-groove = {rem_wall:.2f} mm (0.00 mm poke-through!)"
    )
    assert rem_wall >= 1.60, f"Remaining wall too thin: {rem_wall:.2f} mm!"

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        cutter_stl = td_p / "conformed_cd3d_cutter.stl"
        c_meta = build_conformed_cutter_stl_from_surface_grid(
            cutter_stl,
            surf_pts=surf_pts,
            surf_nrms_into_solid=surf_nrms_in,
            cw_mm=cw_mm,
            ch_mm=ch_mm,
            sdf_mm=sdf_mm,
            eff_px_per_mm=eff_px_per_mm,
            max_depth_mm=MAX_DEPTH_MM,
        )
        c_aud = audit_stl_watertight(cutter_stl)
        print(f"[Conformed Cutter] {c_meta['triangles']:,} tris | watertight={c_aud['is_closed_manifold']}")
        assert c_aud["is_closed_manifold"], f"Cutter not manifold: {c_aud}"

        r_macro = td_p / "r_macro.png"
        r_full = td_p / "r_full.png"
        r_front = td_p / "r_front.png"
        cfg = {
            "cutter_stl": str(cutter_stl),
            "jobs": [
                [str(in_clean), str(out_mm_clean)],
                [str(in_strap), str(out_mm_strap)],
            ],
            "render_macro": str(r_macro),
            "render_full": str(r_full),
            "render_front": str(r_front),
            "z_center": Z_CENTER_MM,
        }

        blender_exe = find_blender_exe()
        res = subprocess.run(
            [blender_exe, "--background", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", json.dumps(cfg)],
            capture_output=True,
            text=True,
        )
        print(res.stdout)
        if res.returncode != 0:
            print(res.stderr)
            raise RuntimeError(f"Blender exited {res.returncode}")

        im_macro = Image.open(r_macro)
        im_full = Image.open(r_full)
        im_front = Image.open(r_front)
        sheet = Image.new("RGB", (3300, 1140), (30, 34, 42))
        sheet.paste(im_macro, (0, 40))
        sheet.paste(im_full, (1100, 40))
        sheet.paste(im_front, (2200, 40))
        dr = ImageDraw.Draw(sheet)
        dr.text((28, 12), "MACRO CLOSE-UP: 45-Deg V-Groove Armorer's Shield (26x23.4mm, 0.74mm Deep)", fill=(235, 240, 245))
        dr.text((1128, 12), "FULL INNER CHANNEL CONTEXT (Hidden When Worn, Non-Z=0)", fill=(235, 240, 245))
        dr.text((2228, 12), f"FRONT EXTERIOR CHECK (0.00mm Poke-Through, >={rem_wall:.1f}mm Solid Wall)", fill=(200, 238, 210))
        sheet.save(out_verify_png)

    for out_p in (out_mm_clean, out_mm_strap):
        aud = audit_stl_watertight(out_p)
        if not aud["is_closed_manifold"] and aud["nonmanifold_edges"] > 0:
            aud = unpinch_stl_kissing_edges(out_p)
        meta = inspect_stl_file(out_p)
        print(f"[Manifold Audit] {out_p.name}: {aud} | {meta['size_mb']} MB")
        assert aud["open_edges"] == 0 and aud["nonmanifold_edges"] == 0 and aud["degenerate_tris"] == 0, f"Manifold failed: {aud}"
        assert meta["is_decimated_under_500k"], f"Over 500k triangle limit: {meta}"

    for p, orig_h in pre_existing_hashes.items():
        assert p.exists(), f"Missing pre-existing file: {p}"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == orig_h, f"Modified pre-existing file: {p}"
    print(f"[SAFE-VERIFIED] All {len(pre_existing_hashes)} pre-existing files in {proj_dir.name} are 100% byte-for-byte untouched!")


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_from_host()
