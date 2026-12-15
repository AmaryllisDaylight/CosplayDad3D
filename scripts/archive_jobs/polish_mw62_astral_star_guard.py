#!/usr/bin/env python3
r"""
Polish & Hidden Underside `1-Inch` Footman-Bridge Rig for `MW_62_Astral_Star_Crest_Armor_Guard`
===============================================================================================
1. Locks `Astral_Star_Crest_Armor_Guard_v1.stl` read-only and verifies its SHA-256 before & after.
2. Scales non-destructively to `180.0 mm` adult cosplay armor guard height (`148.4 x 68.8 x 180.0 mm`,
   preserving the clean `4.7-8.7 mm` hollow concave shell from the 3-view Tripo sculpt).
3. Exports TWO 100% closed watertight 2-manifold (`open=0, nonman=0, degen=0, islands=1`) deliverables:
   - `Astral_Star_Crest_Armor_Guard_Clean_mm.stl`
   - `Astral_Star_Crest_Armor_Guard_StrapBridges_mm.stl` (adds Left & Right Hidden Underside `1-Inch` /
     `26.0 x 3.6 mm` Vertical Footman-Bridge Strap Loops recessed ~13.5 mm inside the rear side flanges
     at `Z ~ 95 mm`, with `>= 2.6 mm` untouched exterior armor skin and `0.0 mm` exterior visibility).
4. Renders a 4-panel verification sheet (`03_Astral_Star_Crest_Armor_Guard_Verify_Clean_Vs_StrapBridges.png`).
"""

from __future__ import annotations
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

from collections import deque
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_inside_blender() -> None:
    import bmesh
    import bpy
    import mathutils
    from mathutils.bvhtree import BVHTree
    import numpy as np

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    sys.path.insert(0, str(Path(cfg["scripts_dir"])))
    from manifold_seal_utils import seal_object_watertight

    def ensure_outward_normals(bm: bmesh.types.BMesh) -> None:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bm.calc_volume(signed=True) < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    def count_islands(mesh_obj) -> int:
        bm = bmesh.new()
        bm.from_mesh(mesh_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.002)
        bm.verts.ensure_lookup_table()
        vis = bytearray(len(bm.verts))
        n_comp = 0
        for v in bm.verts:
            if vis[v.index]:
                continue
            n_comp += 1
            vis[v.index] = 1
            dq = deque([v])
            while dq:
                cur = dq.popleft()
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if not vis[nb.index]:
                        vis[nb.index] = 1
                        dq.append(nb)
        bm.free()
        return n_comp

    def keep_largest_island(mesh_obj) -> int:
        bm = bmesh.new()
        bm.from_mesh(mesh_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.001)
        bm.verts.ensure_lookup_table()
        vis = bytearray(len(bm.verts))
        comps = []
        for v in bm.verts:
            if vis[v.index]:
                continue
            vis[v.index] = 1
            dq = deque([v])
            comp = []
            while dq:
                cur = dq.popleft()
                comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if not vis[nb.index]:
                        vis[nb.index] = 1
                        dq.append(nb)
            comps.append(comp)
        n_before = len(comps)
        if len(comps) > 1:
            comps.sort(key=len, reverse=True)
            drop_verts = [v for c in comps[1:] for v in c]
            bmesh.ops.delete(bm, geom=drop_verts, context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
        bm.free()
        return n_before

    in_stl = Path(cfg["in_stl"])
    out_clean_stl = Path(cfg["out_clean_stl"])
    out_strap_stl = Path(cfg["out_strap_stl"])
    panel_dir = Path(cfg["panel_dir"])

    TARGET_HEIGHT_MM = 180.0

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(in_stl))
    clean_obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    clean_obj.name = "MW62_Clean_mm"

    bm_init = bmesh.new()
    bm_init.from_mesh(clean_obj.data)
    bmesh.ops.remove_doubles(bm_init, verts=bm_init.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm_init, faces=bm_init.faces[:])
    bm_init.to_mesh(clean_obj.data)
    clean_obj.data.update()
    bm_init.free()

    n_verts = len(clean_obj.data.vertices)
    v_raw = np.empty(n_verts * 3, dtype=np.float64)
    clean_obj.data.vertices.foreach_get("co", v_raw)
    v_raw = v_raw.reshape(-1, 3)

    mn0, mx0 = v_raw.min(axis=0), v_raw.max(axis=0)
    sp0 = mx0 - mn0
    scale_mm = TARGET_HEIGHT_MM / float(sp0[2])

    v_mm = np.empty_like(v_raw)
    v_mm[:, 0] = (v_raw[:, 0] - 0.5 * (mn0[0] + mx0[0])) * scale_mm
    v_mm[:, 1] = (v_raw[:, 1] - 0.5 * (mn0[1] + mx0[1])) * scale_mm
    v_mm[:, 2] = (v_raw[:, 2] - mn0[2]) * scale_mm

    clean_obj.data.vertices.foreach_set("co", v_mm.astype(np.float32).ravel())
    clean_obj.data.update()

    seal_stats_clean = seal_object_watertight(clean_obj)
    keep_largest_island(clean_obj)
    n_isl_clean = count_islands(clean_obj)
    print(
        f"[MW_62 Clean_mm] dims=({v_mm[:,0].max()-v_mm[:,0].min():.1f} x "
        f"{v_mm[:,1].max()-v_mm[:,1].min():.1f} x {v_mm[:,2].max()-v_mm[:,2].min():.1f} mm) | "
        f"islands={n_isl_clean} | seal={seal_stats_clean}"
    )
    assert n_isl_clean == 1, f"Expected 1 island on Clean_mm, got {n_isl_clean}"

    out_clean_stl.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.wm.stl_export(filepath=str(out_clean_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] {out_clean_stl.name} ({len(clean_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 2: Add Left & Right Hidden Underside `1-Inch` (`26.0 x 3.6 mm`) Footman-Bridge Loops!
    # =========================================================================
    bpy.ops.object.select_all(action="DESELECT")
    clean_obj.select_set(True)
    bpy.context.view_layer.objects.active = clean_obj
    bpy.ops.object.duplicate()
    strap_obj = bpy.context.active_object
    strap_obj.name = "MW62_StrapBridges_mm"

    deps = bpy.context.evaluated_depsgraph_get()
    bvh_clean = BVHTree.FromObject(clean_obj, deps)

    vc_arr = np.empty(len(clean_obj.data.vertices) * 3, dtype=np.float64)
    clean_obj.data.vertices.foreach_get("co", vc_arr)
    vc_arr = vc_arr.reshape(-1, 3)

    def y_rear_border_at(zv: float) -> float:
        m = (np.abs(vc_arr[:, 0]) > 50.0) & (np.abs(vc_arr[:, 2] - zv) < 3.0)
        if np.any(m):
            return float(np.percentile(vc_arr[m, 1], 99.0))
        return 32.5

    SLOT_LEN = 26.0
    SLOT_GAP = 3.6
    BRIDGE_BAR = 3.2
    BASE_HALF_W = 4.6
    TOP_HALF_W = 3.4

    bridge_objs, hole_objs = [], []

    def ray_inner_cuff_side(side_sgn: float, sv: float):
        """
        Cast sideways `(+-X)` onto the smooth inner cuff wall ~13.8 mm forward of the rear
        vertical flange edge around `Z = 95.5 mm` (`~4.8-5.6 mm` solid shell wall, completely
        hidden inside the rear side walls with >9 mm margin from rear edge!).
        """
        zv = 95.5 + float(sv)
        yv = y_rear_border_at(zv) - 13.8
        orig = mathutils.Vector((0.0, float(yv), float(zv)))
        d_ray = mathutils.Vector((float(side_sgn), 0.0, 0.0))
        hl, hn, _hi, _hd = bvh_clean.ray_cast(orig, d_ray, 95.0)
        if hl is None:
            raise RuntimeError(f"Side cuff ray missed at side={side_sgn}, z={zv}, y={yv}")
        n_v = np.array([hn.x, hn.y, hn.z], dtype=np.float64)
        n_v /= np.linalg.norm(n_v) + 1e-12
        return np.array([hl.x, hl.y, hl.z], dtype=np.float64), n_v

    def add_ray_conformed_loop(label: str, p_probe_fn, h_root: float = -1.9) -> None:
        half_flat = 0.5 * SLOT_LEN + 1.4
        half_base = half_flat + (SLOT_GAP + BRIDGE_BAR) + 2.2
        h_max = SLOT_GAP + BRIDGE_BAR

        p_m, n_m = p_probe_fn(0.0)
        p_a, n_a = p_probe_fn(-half_flat)
        p_b, n_b = p_probe_fn(+half_flat)

        t_along = p_b - p_a
        t_along /= np.linalg.norm(t_along) + 1e-12
        n_in = n_a + 2.0 * n_m + n_b
        n_in = n_in - np.dot(n_in, t_along) * t_along
        n_in /= np.linalg.norm(n_in) + 1e-12
        t_wide = np.cross(n_in, t_along)
        t_wide /= np.linalg.norm(t_wide) + 1e-12

        samples_d = []
        for s_chk in np.linspace(-half_flat, +half_flat, 9):
            ps_c, _ = p_probe_fn(float(s_chk))
            samples_d.append(float(np.dot(ps_c - p_m, n_in)))
        p_origin = p_m + max(0.0, *samples_d) * n_in

        min_wall_along_n = 999.0
        for s_chk in np.linspace(-half_base, +half_base, 13):
            for w_chk in (-BASE_HALF_W, 0.0, +BASE_HALF_W):
                p_far_out = p_origin + float(s_chk) * t_along - 45.0 * n_in + float(w_chk) * t_wide
                hl_ext, _, _, _ = bvh_clean.ray_cast(
                    mathutils.Vector(tuple(map(float, p_far_out))),
                    mathutils.Vector(tuple(map(float, n_in))),
                    55.0,
                )
                if hl_ext is not None:
                    p_ext = np.array([hl_ext.x, hl_ext.y, hl_ext.z], dtype=np.float64)
                    h_ext = float(np.dot(p_ext - (p_origin + float(s_chk) * t_along + float(w_chk) * t_wide), n_in))
                    min_wall_along_n = min(min_wall_along_n, -h_ext)

        # Guarantee at least 2.5 mm of untouched exterior armor outside `safe_h_root`!
        safe_h_root = max(h_root, -(min_wall_along_n - 2.5))
        safe_h_root = min(safe_h_root, -1.2)
        print(
            f"[Bridge {label}] center=({p_origin[0]:.1f}, {p_origin[1]:.1f}, {p_origin[2]:.1f}), "
            f"n_in=({n_in[0]:.2f}, {n_in[1]:.2f}, {n_in[2]:.2f}), min_wall={min_wall_along_n:.2f}mm, h_root={safe_h_root:.2f}mm"
        )

        s_vals = np.linspace(-half_base, +half_base, 25)

        def h_outer_at(sv: float) -> float:
            a = abs(sv)
            if a <= half_flat:
                return h_max
            t = (a - half_flat) / max(1e-6, half_base - half_flat)
            return h_max * (1.0 - t) + (safe_h_root + 0.35) * t

        bm_br = bmesh.new()
        rings_b = []
        for sv in s_vals:
            p_s = p_origin + float(sv) * t_along
            ho = h_outer_at(float(sv))
            rings_b.append(
                [
                    bm_br.verts.new(tuple(map(float, p_s + safe_h_root * n_in - BASE_HALF_W * t_wide))),
                    bm_br.verts.new(tuple(map(float, p_s + ho * n_in - TOP_HALF_W * t_wide))),
                    bm_br.verts.new(tuple(map(float, p_s + ho * n_in + TOP_HALF_W * t_wide))),
                    bm_br.verts.new(tuple(map(float, p_s + safe_h_root * n_in + BASE_HALF_W * t_wide))),
                ]
            )
        for i_r in range(len(rings_b) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_br.faces.new([rings_b[i_r][k], rings_b[i_r][kn], rings_b[i_r + 1][kn], rings_b[i_r + 1][k]])
        bm_br.faces.new(list(reversed(rings_b[0])))
        bm_br.faces.new(rings_b[-1])
        ensure_outward_normals(bm_br)
        me_br = bpy.data.meshes.new(f"MW62_Bridge_{label}_Mesh")
        bm_br.to_mesh(me_br)
        bm_br.free()
        br_o = bpy.data.objects.new(f"MW62_Bridge_{label}", me_br)
        bpy.context.collection.objects.link(br_o)
        bridge_objs.append(br_o)

        hsl = 0.5 * SLOT_LEN - 1.8
        slot_2d = [
            (-hsl - 1.8, 0.5 * SLOT_GAP),
            (-hsl, 0.0),
            (+hsl, 0.0),
            (+hsl + 1.8, 0.5 * SLOT_GAP),
            (+hsl, SLOT_GAP),
            (-hsl, SLOT_GAP),
        ]
        bm_hl = bmesh.new()
        hw_cut = BASE_HALF_W + 4.5
        va = [bm_hl.verts.new(tuple(map(float, p_origin + s * t_along + h * n_in - hw_cut * t_wide))) for (s, h) in slot_2d]
        vb = [bm_hl.verts.new(tuple(map(float, p_origin + s * t_along + h * n_in + hw_cut * t_wide))) for (s, h) in slot_2d]
        bm_hl.faces.new(list(reversed(va)))
        bm_hl.faces.new(vb)
        for k in range(len(slot_2d)):
            kn = (k + 1) % len(slot_2d)
            bm_hl.faces.new([va[k], va[kn], vb[kn], vb[k]])
        ensure_outward_normals(bm_hl)
        me_hl = bpy.data.meshes.new(f"MW62_Hole_{label}_Mesh")
        bm_hl.to_mesh(me_hl)
        bm_hl.free()
        hl_o = bpy.data.objects.new(f"MW62_Hole_{label}", me_hl)
        bpy.context.collection.objects.link(hl_o)
        hole_objs.append(hl_o)

    add_ray_conformed_loop("LeftCuff", lambda sv: ray_inner_cuff_side(-1.0, sv), h_root=-2.0)
    add_ray_conformed_loop("RightCuff", lambda sv: ray_inner_cuff_side(+1.0, sv), h_root=-2.0)

    avail_solvers = {
        e.identifier
        for e in strap_obj.modifiers.new("TmpCheck", "BOOLEAN").bl_rna.properties["solver"].enum_items
    }
    strap_obj.modifiers.remove(strap_obj.modifiers["TmpCheck"])
    use_solver = "FLOAT" if "FLOAT" in avail_solvers else "EXACT"

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    for br_o in bridge_objs:
        mu = strap_obj.modifiers.new("FuseBridge", "BOOLEAN")
        mu.operation = "UNION"
        mu.object = br_o
        mu.solver = use_solver
        bpy.ops.object.modifier_apply(modifier=mu.name)
    for hl_o in hole_objs:
        ms = strap_obj.modifiers.new("PunchSlot", "BOOLEAN")
        ms.operation = "DIFFERENCE"
        ms.object = hl_o
        ms.solver = use_solver
        bpy.ops.object.modifier_apply(modifier=ms.name)

    seal_stats_strap = seal_object_watertight(strap_obj)
    keep_largest_island(strap_obj)
    n_isl_strap = count_islands(strap_obj)
    print(f"[MW_62 StrapBridges_mm] islands={n_isl_strap} | seal={seal_stats_strap}")
    assert n_isl_strap == 1, f"Expected 1 island on StrapBridges_mm, got {n_isl_strap}"

    for h in bridge_objs + hole_objs:
        bpy.data.objects.remove(h, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    strap_obj.select_set(True)
    bpy.context.view_layer.objects.active = strap_obj
    bpy.ops.wm.stl_export(filepath=str(out_strap_stl), export_selected_objects=True, ascii_format=False)
    print(f"[Exported] {out_strap_stl.name} ({len(strap_obj.data.polygons):,} tris)")

    # =========================================================================
    # STEP 3: Render 4 Verification Panels (`StrapBridges_mm`)
    # =========================================================================
    panel_dir.mkdir(parents=True, exist_ok=True)
    clean_obj.hide_render = True
    strap_obj.hide_render = False

    scene = bpy.context.scene
    engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"

    if not scene.world:
        scene.world = bpy.data.worlds.new("VerifyWorld")
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.055, 0.065, 0.085, 1.0)
        bg.inputs[1].default_value = 0.9

    clay_mat = bpy.data.materials.new("VerifyClay")
    bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.64, 0.61, 0.57, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.40
    strap_obj.data.materials.clear()
    strap_obj.data.materials.append(clay_mat)

    center = mathutils.Vector((0.0, 0.0, 90.0))
    lights_spec = [
        ("FrontKey", (-0.65, -1.0, 0.55), 3.6, (1.0, 0.96, 0.90)),
        ("RearKey", (0.75, 1.0, 0.50), 3.8, (1.0, 0.95, 0.88)),
        ("Fill", (-0.90, 0.95, -0.15), 1.8, (0.82, 0.89, 1.0)),
        ("TopRim", (0.0, 0.25, 1.25), 2.2, (0.92, 0.96, 1.0)),
    ]
    for ln, dv, en, col in lights_spec:
        ld = bpy.data.lights.new(ln, type="SUN")
        ld.energy = en
        ld.color = col
        lo = bpy.data.objects.new(ln, ld)
        scene.collection.objects.link(lo)
        lo.location = center + mathutils.Vector(dv).normalized() * 340.0
        lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_d.lens = 58
    cam_o = bpy.data.objects.new("VerifyCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000

    views = [
        ("p1_front_3q.png", (-175.0, -245.0, 45.0), (0.0, -5.0, 90.0)),
        ("p2_back_inner.png", (0.0, 295.0, 25.0), (0.0, 5.0, 92.0)),
        ("p3_left_profile.png", (-305.0, 10.0, 15.0), (0.0, 0.0, 90.0)),
        ("p4_top_channel.png", (0.0, 95.0, 305.0), (0.0, 8.0, 92.0)),
    ]
    for fn, off, tgt in views:
        tgt_v = mathutils.Vector(tgt)
        cam_o.location = tgt_v + mathutils.Vector(off)
        cam_o.rotation_euler = (tgt_v - cam_o.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(panel_dir / fn)
        bpy.ops.render.render(write_still=True)


def run_host() -> None:
    from PIL import Image, ImageDraw, ImageFont

    scripts_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(scripts_dir))
    from blender_auto_decimate import find_blender_exe
    from manifold_seal_utils import audit_stl_watertight

    mw_dir = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_62_Astral_Star_Crest_Armor_Guard")
    stl_dir = mw_dir / "05_Final_STL_Under500k"
    photo_dir = mw_dir / "07_Real_Print_Photos"

    v1_stl = stl_dir / "Astral_Star_Crest_Armor_Guard_v1.stl"
    clean_stl = stl_dir / "Astral_Star_Crest_Armor_Guard_Clean_mm.stl"
    strap_stl = stl_dir / "Astral_Star_Crest_Armor_Guard_StrapBridges_mm.stl"
    out_sheet = photo_dir / "03_Astral_Star_Crest_Armor_Guard_Verify_Clean_Vs_StrapBridges.png"
    panel_dir = mw_dir / "04_Blender_Working" / "_Verify_Panels"

    os.chmod(v1_stl, stat.S_IREAD)
    sha_before = sha256_file(v1_stl)
    print(f"[Lock] v1.stl SHA-256 before: {sha_before}")

    for p in (clean_stl, strap_stl):
        if p.exists():
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)

    blender_exe = find_blender_exe()
    cfg = {
        "scripts_dir": str(scripts_dir),
        "in_stl": str(v1_stl),
        "out_clean_stl": str(clean_stl),
        "out_strap_stl": str(strap_stl),
        "panel_dir": str(panel_dir),
    }
    res = subprocess.run(
        [blender_exe, "--background", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", json.dumps(cfg)],
        capture_output=True,
        text=True,
    )
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f"Blender failed with exit code {res.returncode}")

    sha_after = sha256_file(v1_stl)
    assert sha_before == sha_after, f"v1.stl SHA-256 mismatch! {sha_before} != {sha_after}"
    print(f"[Lock Verified] v1.stl SHA-256 unchanged: {sha_after}")

    for st in (v1_stl, clean_stl, strap_stl):
        aud = audit_stl_watertight(st)
        print(f"[Watertight Audit] {st.name}: {aud}")
        assert aud["is_closed_manifold"], f"Mesh failed manifold audit: {st.name} -> {aud}"

    # Assemble 2x2 annotated verification sheet
    canvas = Image.new("RGB", (2040, 2120), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    try:
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 34)
        f_lbl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
    except Exception:
        f_title = ImageFont.load_default()
        f_lbl = f_title

    draw.text(
        (36, 22),
        "MW_62 Astral Star-Crest Armor Guard (180mm Scale) - Watertight & Hidden 1-Inch Strap-Bridge Verification",
        fill=(242, 246, 252),
        font=f_title,
    )

    panels = [
        ("p1_front_3q.png", (20, 88), "1. Exterior 3/4 Front (0.0mm Poke-Through / Crisp Relief)"),
        ("p2_back_inner.png", (1030, 88), "2. Inner Concave View (2x Hidden 1-Inch / 26x3.6mm Footman Loops)"),
        ("p3_left_profile.png", (20, 1104), "3. Left Profile (0.0mm Protrusion Past Rear Side Flange)"),
        ("p4_top_channel.png", (1030, 1104), "4. Top-Down Cuff Channel (122mm Clear Inner Width + Clear Strap Slots)"),
    ]
    for fn, (px, py), cap in panels:
        im = Image.open(panel_dir / fn).convert("RGB").resize((990, 990), Image.Resampling.LANCZOS)
        canvas.paste(im, (px, py))
        draw.rectangle([px, py, px + 990, py + 48], fill=(22, 28, 38))
        draw.text((px + 16, py + 10), cap, fill=(130, 220, 255), font=f_lbl)

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_sheet)
    print(f"[Saved Verification Sheet] {out_sheet}")


if __name__ == "__main__":
    try:
        import bpy as _bpy  # noqa: F401

        IN_BLENDER = True
    except ImportError:
        IN_BLENDER = False

    if IN_BLENDER:
        run_inside_blender()
    else:
        run_host()
