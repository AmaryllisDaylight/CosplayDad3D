#!/usr/bin/env python3
"""
Targeted surgical refinement for MW_77, MW_78, and MW_79 based on visual QA inspection:
1. MW_77_Climbing_Book_Baby_Dragon:
   - Finds the exact widest flat circle on the vertical inner book-rest plane `X == -29.8 mm` via 2D EDT
     so the Mini `CD3D` Touchmark lands dead-center on the inner hook/forearm rest pad.
2. MW_78_Laying_On_Back_Book_Baby_Dragon:
   - Combines `+10.8 deg` roll around X with `-4.2 deg` pitch around Y so ALL FOUR raised paws sit at the
     exact same top Z plane (true 4-paw book cradle!) AND widens the supine dorsal + dual-wing flat shelf
     contact base to ~13-16 cm2 (`0.00 mm` rock).
3. MW_79_Sliding_Down_Books_Baby_Dragon:
   - Increases smooth C-infinity downward tail-hook curl (`-78 deg` arc around `(Y=22, Z=30)`) so the scaly
     spade-tipped dragon tail genuinely plunges `15-19 mm` BELOW the flat sliding belly plane and hooks
     securely over the top edge of tilted leaning books! Also excludes front reaching fingers (`Y < -44`)
     from the belly skim so front hands stay 100% unclipped while the chest-to-pelvis belly is dead-flat.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys

import numpy as np

WORKSPACE = Path(r"c:\P\CosplayDad3D")
sys.path.insert(0, str(WORKSPACE / "scripts"))
sys.path.insert(0, str(WORKSPACE / "scripts" / "archive_jobs"))

from build_mw73_to_mw79_baby_book_dragons import (
    SCRATCH_DIR,
    export_manifold_watertight,
    export_native_bambu_3mf,
    sha256_file,
    smoothstep,
    stamp_bottom_plane,
    stl_to_manifold,
)


def run_inside_blender() -> None:
    import bpy
    import mathutils

    argv = sys.argv
    cfg = json.loads(argv[argv.index("--") + 1])
    mode = cfg["mode"]
    sys.path.insert(0, str(WORKSPACE / "scripts"))
    from manifold_seal_utils import seal_object_watertight

    if mode == "prep_77_79":
        # Seal MW_77
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=cfg["mw77_in"])
        obj77 = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
        seal_object_watertight(obj77)
        bpy.ops.object.select_all(action="DESELECT")
        obj77.select_set(True)
        bpy.context.view_layer.objects.active = obj77
        bpy.ops.wm.stl_export(filepath=cfg["mw77_sealed"], export_selected_objects=True, ascii_format=False)

        # Deform MW_79 with deep -82 deg C-infinity tail-hook curl!
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.stl_import(filepath=cfg["mw79_in"])
        obj79 = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
        me = obj79.data
        n_v = len(me.vertices)
        coords = np.empty(n_v * 3, dtype=np.float64)
        me.vertices.foreach_get("co", coords)
        p = coords.reshape(-1, 3)

        rx, ry = math.radians(-14.0), math.radians(-4.0)
        x1 = p[:, 0] * math.cos(ry) + p[:, 2] * math.sin(ry)
        zt = -p[:, 0] * math.sin(ry) + p[:, 2] * math.cos(ry)
        y1 = p[:, 1] * math.cos(rx) - zt * math.sin(rx)
        z1 = p[:, 1] * math.sin(rx) + zt * math.cos(rx)

        # Pivot at rear pelvis (y_piv=22.0, z_piv=26.0); curl rear tail & hind legs -84 deg downward so tail hooks ~17mm below flat belly!
        y_piv = 22.0
        z_piv = 26.0
        u_tail = smoothstep((y1 - y_piv) / 34.0)
        wing_protect = 1.0 - smoothstep((z1 - 54.0) / 12.0) * (1.0 - smoothstep((y1 - 27.0) / 10.0))
        theta = np.radians(-84.0) * u_tail * wing_protect

        dy = y1 - y_piv
        dz = z1 - z_piv
        y2 = y_piv + dy * np.cos(theta) - dz * np.sin(theta)
        z2 = z_piv + dy * np.sin(theta) + dz * np.cos(theta)

        p_out = np.column_stack([x1, y2, z2]).astype(np.float32)
        me.vertices.foreach_set("co", p_out.ravel())
        me.update()
        op79, nm79 = seal_object_watertight(obj79)
        print(f"  [MW_79 Deep Tail-Hook Deformed] open={op79}, nonman={nm79}")
        bpy.ops.object.select_all(action="DESELECT")
        obj79.select_set(True)
        bpy.context.view_layer.objects.active = obj79
        bpy.ops.wm.stl_export(filepath=cfg["mw79_deformed"], export_selected_objects=True, ascii_format=False)
        return

    if mode == "render_subset":
        from build_mw73_to_mw79_baby_book_dragons import run_inside_blender as _orig_blender
        # Delegate directly to render_all_qa logic, with tilted book visualization for MW_79!
        for item in cfg["items"]:
            stl_p = Path(item["clean_stl"])
            out_dir = Path(item["panel_dir"])
            out_dir.mkdir(parents=True, exist_ok=True)
            tag = item["code"]

            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.stl_import(filepath=str(stl_p))
            dragon = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]

            scene = bpy.context.scene
            available = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
            scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available else "BLENDER_EEVEE"

            clay = bpy.data.materials.new(name="Clay")
            clay.use_nodes = True
            bsdf = clay.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = (0.64, 0.60, 0.56, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.40
            dragon.data.materials.append(clay)

            min_v = mathutils.Vector((1e9, 1e9, 1e9))
            max_v = mathutils.Vector((-1e9, -1e9, -1e9))
            for c in dragon.bound_box:
                wc = dragon.matrix_world @ mathutils.Vector(c)
                for k in range(3):
                    min_v[k] = min(min_v[k], wc[k])
                    max_v[k] = max(max_v[k], wc[k])
            center = (min_v + max_v) * 0.5
            size = max((max_v - min_v).length, 1.0)

            if not scene.world:
                scene.world = bpy.data.worlds.new("World")
            scene.world.use_nodes = True
            bg = scene.world.node_tree.nodes.get("Background")
            if bg:
                bg.inputs[0].default_value = (0.06, 0.07, 0.09, 1.0)
                bg.inputs[1].default_value = 0.9

            for ln, dv, en, col in [
                ("Key", (0.7, -1.0, 0.9), 4.2, (1.0, 0.96, 0.90)),
                ("Fill", (-1.1, -0.8, 0.3), 1.8, (0.80, 0.88, 1.0)),
                ("Rim", (0.2, 1.2, 0.8), 3.0, (1.0, 0.92, 0.85)),
                ("Bot", (0.3, -0.4, -1.0), 2.8, (0.95, 0.95, 1.0)),
            ]:
                ld = bpy.data.lights.new(name=ln, type="SUN")
                ld.energy = en
                ld.color = col
                ld.angle = 0.12
                lo = bpy.data.objects.new(name=ln, object_data=ld)
                scene.collection.objects.link(lo)
                lo.location = center + mathutils.Vector(dv).normalized() * (size * 2.0)
                lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

            cam_d = bpy.data.cameras.new("Cam")
            cam_d.lens = 56
            cam_d.clip_start = 1.0
            cam_d.clip_end = size * 50.0
            cam = bpy.data.objects.new("Cam", cam_d)
            scene.collection.objects.link(cam)
            scene.camera = cam

            # Hero MatCap Clay Render
            scene.render.resolution_x = 1440
            scene.render.resolution_y = 1800
            scene.render.image_settings.file_format = "JPEG"
            scene.render.image_settings.quality = 93
            hero_vec = (-0.85, -1.15, 0.32) if tag != "MW_79" else (0.95, -0.90, 0.35)
            cam_d.type = "PERSP"
            cam.location = center + mathutils.Vector(hero_vec).normalized() * (size * 1.76)
            cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = item["hero_clay_jpg"]
            bpy.ops.render.render(write_still=True)

            # 4-View panels
            scene.render.resolution_x = 640
            scene.render.resolution_y = 640
            scene.render.image_settings.file_format = "PNG"
            for fn, vec in [
                ("v1_front.png", (0.0, -1.0, 0.18)),
                ("v2_right.png", (1.0, -0.15, 0.18)),
                ("v3_back.png", (0.0, 1.0, 0.18)),
                ("v4_bottom.png", (-0.15, -0.25, -1.0)),
            ]:
                cam_d.type = "PERSP"
                cam.location = center + mathutils.Vector(vec).normalized() * (size * 1.62)
                cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
                scene.render.filepath = str(out_dir / fn)
                bpy.ops.render.render(write_still=True)

            # Maker's Mark macro
            st = item["stamp"]
            cam_d.type = "ORTHO"
            cam_d.ortho_scale = 42.0 if st["kind"] == "mini" else 72.0
            if st.get("axis", "Z") == "Z":
                mt = mathutils.Vector((st["cx"], st["cy"], st["z_plane"]))
                cam.location = mt + mathutils.Vector((0.0, 0.0, -160.0))
                z_ax = mathutils.Vector((0.0, 0.0, -1.0))
                y_ax = mathutils.Vector((0.0, -1.0, 0.0))
                x_ax = y_ax.cross(z_ax).normalized()
                cam.rotation_euler = mathutils.Matrix((x_ax, y_ax, z_ax)).transposed().to_euler()
            else:
                mt = mathutils.Vector((st["x_plane"], st["cy"], st["cz"]))
                cam.location = mt + mathutils.Vector((-3.8, 0.0, 0.0))
                cam_d.clip_start = 1.0
                z_ax = mathutils.Vector((-1.0, 0.0, 0.0))
                y_ax = mathutils.Vector((0.0, 0.0, 1.0))
                x_ax = y_ax.cross(z_ax).normalized()
                cam.rotation_euler = mathutils.Matrix((x_ax, y_ax, z_ax)).transposed().to_euler()
            scene.render.filepath = str(out_dir / "qa_makermark.png")
            bpy.ops.render.render(write_still=True)

            # Simulated Book/Shelf Interaction Render!
            wood = bpy.data.materials.new("Walnut")
            wood.use_nodes = True
            wood.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.10, 0.06, 1.0)
            book_mat = bpy.data.materials.new("LeatherBook")
            book_mat.use_nodes = True
            book_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.24, 0.20, 1.0)

            z_sh = float(item.get("z_shelf", 0.0))
            if tag == "MW_77":
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-32.0, 48.0, 49.0))
                cov = bpy.context.active_object
                cov.scale = (3.8, 133.6, 158.0)
                cov.data.materials.append(book_mat)
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-51.6, 46.6, 47.0))
                pg = bpy.context.active_object
                pg.scale = (32.8, 130.8, 154.0)
                pg.data.materials.append(wood)
                f_pt = mathutils.Vector((-22.0, -8.0, 88.0))
                cam_d.type = "PERSP"
                cam.location = f_pt + mathutils.Vector((-0.45, -1.0, 0.24)).normalized() * 235.0
                cam.rotation_euler = (f_pt - cam.location).to_track_quat("-Z", "Y").to_euler()

            elif tag == "MW_78":
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-38.0, 5.0, z_sh - 9.0))
                sh = bpy.context.active_object
                sh.scale = (164.0, 150.0, 18.0)
                sh.data.materials.append(wood)
                z_paws = float(item["z_paws_top"])
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(4.0, 8.0, z_paws + 10.0))
                bk = bpy.context.active_object
                bk.scale = (118.0, 80.0, 20.0)
                bk.data.materials.append(book_mat)
                f_pt = mathutils.Vector((0.0, 5.0, 54.0))
                cam_d.type = "PERSP"
                cam.location = f_pt + mathutils.Vector((-0.22, -1.0, 0.12)).normalized() * 260.0
                cam.rotation_euler = (f_pt - cam.location).to_track_quat("-Z", "Y").to_euler()

            elif tag == "MW_79":
                # Create dragon + book parented together and pitched 36 deg forward so we see him actually surfing DOWN a 36-deg leaning row of books with his tail hooked over the top corner!
                y_hk = float(item["y_hook_edge"])
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-10.0, y_hk - 68.0, z_sh - 15.0))
                bk1 = bpy.context.active_object
                bk1.scale = (122.0, 136.0, 30.0)
                bk1.data.materials.append(book_mat)
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-10.0, y_hk - 74.0, z_sh - 46.0))
                bk2 = bpy.context.active_object
                bk2.scale = (124.0, 136.0, 30.0)
                bk2.data.materials.append(wood)

                piv = bpy.data.objects.new("TiltPivot", None)
                scene.collection.objects.link(piv)
                dragon.parent = piv
                bk1.parent = piv
                bk2.parent = piv
                piv.rotation_euler.x = math.radians(36.0)
                bpy.context.view_layer.update()

                f_pt = mathutils.Vector((-8.0, -4.0, 14.0))
                cam_d.type = "PERSP"
                cam.location = f_pt + mathutils.Vector((0.96, -0.52, 0.18)).normalized() * 265.0
                cam.rotation_euler = (f_pt - cam.location).to_track_quat("-Z", "Y").to_euler()

            scene.render.filepath = str(out_dir / "qa_functional_fit.png")
            bpy.ops.render.render(write_still=True)


def find_vertical_x_stamp_center(m_obj, x_plane: float) -> tuple[float, float, float]:
    """Find largest flat circle on outward `-X` vertical face `X == x_plane` via 2D EDT in `(Y, Z)`."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt

    mesh = m_obj.to_mesh()
    v = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mesh.tri_verts, dtype=np.uint32)
    v0, v1, v2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    norms = cr / np.maximum(2.0 * areas[:, None], 1e-12)
    x_mean = (v0[:, 0] + v1[:, 0] + v2[:, 0]) / 3.0
    flat_mask = (norms[:, 0] < -0.992) & (np.abs(x_mean - x_plane) < 0.04)

    step = 0.35
    y_min, y_max = -25.0, 50.0
    z_min, z_max = 25.0, 132.0
    W = int(round((y_max - y_min) / step))
    H = int(round((z_max - z_min) / step))
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)
    for idx in np.where(flat_mask)[0]:
        pts = [
            ((v0[idx, 1] - y_min) / step, (v0[idx, 2] - z_min) / step),
            ((v1[idx, 1] - y_min) / step, (v1[idx, 2] - z_min) / step),
            ((v2[idx, 1] - y_min) / step, (v2[idx, 2] - z_min) / step),
        ]
        dr.polygon(pts, fill=255)
    edt_mm = distance_transform_edt(np.asarray(im) > 127) * step
    iz, iy = np.unravel_index(int(np.argmax(edt_mm)), edt_mm.shape)
    return y_min + iy * step, z_min + iz * step, float(edt_mm[iz, iy])


def run_host() -> None:
    import manifold3d as m3d
    from PIL import Image, ImageDraw, ImageFont
    from blender_auto_decimate import find_blender_exe
    from cosplaydad_maker_mark import write_vgroove_cutter_stl
    from path_config import find_drive_root

    drive_root = find_drive_root()
    mw_root = drive_root / "04_MakerWorld_Models"
    blender_exe = find_blender_exe()
    tmp_root = SCRATCH_DIR / "refine_77_79_tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)

    mw77_sealed = tmp_root / "mw77_sealed.stl"
    mw79_deformed = tmp_root / "mw79_deformed.stl"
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
                    "mode": "prep_77_79",
                    "mw77_in": str(mw_root / "MW_77_Climbing_Book_Baby_Dragon/05_Final_STL_Under500k/Climbing_Book_Baby_Dragon_v1.stl"),
                    "mw77_sealed": str(mw77_sealed),
                    "mw79_in": str(mw_root / "MW_79_Sliding_Down_Books_Baby_Dragon/05_Final_STL_Under500k/Sliding_Down_Books_Baby_Dragon_v1.stl"),
                    "mw79_deformed": str(mw79_deformed),
                }
            ),
        ],
        check=True,
    )

    items = []

    # 1. MW_77: Exact EDT-centered inner vertical stamp on X == -29.8 mm
    p77 = mw_root / "MW_77_Climbing_Book_Baby_Dragon"
    m77 = stl_to_manifold(mw77_sealed)
    hook_pts = [[-36.3 + 2.3 * math.cos(2 * math.pi * k / 48), 1.0 + 4.6 * math.sin(2 * math.pi * k / 48)] for k in range(48)]
    m_hook_pad = m3d.Manifold.extrude(m3d.CrossSection([hook_pts]), 9.25).translate([0.0, 0.0, 119.5])
    m_hook_tip = m3d.Manifold.sphere(2.25, 32).scale([1.0, 2.0, 0.9]).translate([-36.3, 1.0, 119.6])
    # Subtle inner forearm rest boss at X in [-30.0, -24.5], Y in [+2.0, +13.5], Z in [114.0, 126.2]
    rest_pts = [[-27.2 + 3.4 * math.cos(2 * math.pi * k / 40), 7.8 + 5.8 * math.sin(2 * math.pi * k / 40)] for k in range(40)]
    m_forearm_pad = m3d.Manifold.extrude(m3d.CrossSection([rest_pts]), 12.0).translate([0.0, 0.0, 114.2])
    m77 = m77 + m_hook_pad + m_hook_tip + m_forearm_pad
    m77 = m77 - m3d.Manifold.cube([4.5, 108.8, 133.2]).translate([-34.3, -18.8, -5.0]) - m3d.Manifold.cube(
        [12.0, 108.8, 123.2]
    ).translate([-46.3, -18.8, -5.0])

    cy77, cz77, r77 = find_vertical_x_stamp_center(m77, -29.8)
    sw77 = min(13.0, max(8.5, round(r77 * 1.48, 1)))
    print(f"  [MW_77 Inner Vertical Pad] cy={cy77:.1f}, cz={cz77:.1f}, r_inscribed={r77:.2f}mm -> shield_w={sw77}mm")
    cut77 = tmp_root / "cut77.stl"
    write_vgroove_cutter_stl(cut77, kind="mini", shield_width_mm=sw77, max_depth_mm=0.65, grid_step_mm=0.10)
    m77 = m77 - stl_to_manifold(cut77).rotate([90.0, 0.0, -90.0]).translate([-29.8, cy77, cz77])
    clean77 = p77 / "05_Final_STL_Under500k/Climbing_Book_Baby_Dragon_Clean_mm.stl"
    aud77 = export_manifold_watertight(m77, clean77)
    print("  [Audit MW_77]", aud77)
    assert aud77["is_closed_manifold"]
    export_native_bambu_3mf(drive_root, clean77, p77 / "06_Bambu_3MF_Profile/Climbing_Book_Baby_Dragon_Clean_mm.3mf")
    st77 = {"axis": "X", "x_plane": -29.8, "cy": cy77, "cz": cz77, "kind": "mini", "shield_w": sw77}
    items.append(
        {
            "code": "MW_77",
            "folder": p77.name,
            "prefix": "Climbing_Book_Baby_Dragon",
            "clean_stl": str(clean77),
            "hero_clay_jpg": str(p77 / "07_Real_Print_Photos/02_Climbing_Book_Baby_Dragon_MatCap_Clay_Render.jpg"),
            "panel_dir": str(tmp_root / "panels_mw77"),
            "z_shelf": 0.0,
            "stamp": st77,
            "qa_subtitle": "Removed AI Fin + 4.5mm x 9.4mm Top-Hand Book-Cover Hang Hook (+ Paperback Shim STL)",
        }
    )

    # 2. MW_78: Roll +11.8 deg around X AND Pitch -4.8 deg around Y so ALL 4 raised paws are coplanar & dorsal+wings base is super wide!
    p78 = mw_root / "MW_78_Laying_On_Back_Book_Baby_Dragon"
    m78_raw = stl_to_manifold(p78 / "05_Final_STL_Under500k/Laying_On_Back_Book_Baby_Dragon_v1.stl").rotate([11.8, -4.8, 0.0])
    bb78 = m78_raw.bounding_box()
    m78 = m78_raw.translate([0.0, 0.0, -bb78[2]])
    v78 = np.asarray(m78.to_mesh().vert_properties[:, :3], dtype=np.float64)
    back_sub = v78[(v78[:, 0] >= -48.0) & (v78[:, 0] <= 36.0)]
    z_wf = float(back_sub[back_sub[:, 1] < -8.0, 2].min())
    z_sp = float(back_sub[(back_sub[:, 1] >= -8.0) & (back_sub[:, 1] <= 18.0), 2].min())
    z_wr = float(back_sub[back_sub[:, 1] > 18.0, 2].min())
    z78 = max(z_wf, z_sp, z_wr) + 1.85
    skim78 = m3d.Manifold.cube([240.0, 200.0, 40.0]).translate([-120.0, -100.0, z78 - 40.0]) - m3d.Manifold.cube(
        [75.0, 90.0, 50.0]
    ).translate([43.0, -108.0, z78 - 45.0])
    m78 = m78 - skim78

    # Check both front (X<0) and rear (X>=0) paw peaks so z_paws_flat touches ALL 4 PAWS!
    v78_a = np.asarray(m78.to_mesh().vert_properties[:, :3], dtype=np.float64)
    front_paw_max = float(v78_a[(v78_a[:, 0] >= -35.0) & (v78_a[:, 0] < 4.0), 2].max())
    rear_paw_max = float(v78_a[(v78_a[:, 0] >= 4.0) & (v78_a[:, 0] <= 44.0), 2].max())
    z_paws_flat = min(front_paw_max, rear_paw_max) - 1.35
    print(f"  [MW_78 4-Paw Level] front_paw={front_paw_max:.2f}, rear_paw={rear_paw_max:.2f} -> z_paws_flat={z_paws_flat:.2f}mm")
    m78 = m78 - m3d.Manifold.cube([90.0, 140.0, 20.0]).translate([-38.0, -60.0, z_paws_flat])
    m78, st78 = stamp_bottom_plane(m78, z78, tmp_root, "mw78")
    clean78 = p78 / "05_Final_STL_Under500k/Laying_On_Back_Book_Baby_Dragon_Clean_mm.stl"
    aud78 = export_manifold_watertight(m78, clean78)
    print("  [Audit MW_78]", aud78, st78)
    assert aud78["is_closed_manifold"]
    export_native_bambu_3mf(drive_root, clean78, p78 / "06_Bambu_3MF_Profile/Laying_On_Back_Book_Baby_Dragon_Clean_mm.3mf")
    items.append(
        {
            "code": "MW_78",
            "folder": p78.name,
            "prefix": "Laying_On_Back_Book_Baby_Dragon",
            "clean_stl": str(clean78),
            "hero_clay_jpg": str(p78 / "07_Real_Print_Photos/02_Laying_On_Back_Book_Baby_Dragon_MatCap_Clay_Render.jpg"),
            "panel_dir": str(tmp_root / "panels_mw78"),
            "z_shelf": z78,
            "z_paws_top": z_paws_flat,
            "stamp": st78,
            "qa_subtitle": f"Tri-Zone Anti-Rock Supine Dorsal+Wing Base ({st78['flat_area_mm2']/100:.1f} cm2) + Coplanar 4-Paw Book Cradle + {z78:.1f}mm Tail Drape",
        }
    )

    # 3. MW_79: Deep -84 deg curled tail hook plunging 15-20mm BELOW the flat sliding belly!
    p79 = mw_root / "MW_79_Sliding_Down_Books_Baby_Dragon"
    m79_raw = stl_to_manifold(mw79_deformed)
    bb79 = m79_raw.bounding_box()
    m79 = m79_raw.translate([0.0, 0.0, -bb79[2]])
    v79 = np.asarray(m79.to_mesh().vert_properties[:, :3], dtype=np.float64)
    belly_min_z = float(v79[(v79[:, 1] >= -34.0) & (v79[:, 1] <= 12.0) & (v79[:, 0] > -42.0), 2].min())
    tail_only_min_z = float(v79[v79[:, 1] > 25.0, 2].min())
    z79_belly = belly_min_z + 6.5
    below_rear = v79[(v79[:, 1] > 18.0) & (v79[:, 2] < z79_belly - 1.5)]
    y_hook_front = float(below_rear[:, 1].min())
    y_skim_end = y_hook_front - 0.5
    hook_drop = z79_belly - tail_only_min_z
    print(f"  [MW_79 Deep Tail Hook] z_flat_belly={z79_belly:.2f}mm, tail_only_minZ={tail_only_min_z:.2f}mm -> TRUE TAIL HOOK DROP = {hook_drop:.1f}mm! y_hook_edge={y_skim_end:.1f}mm")
    assert hook_drop >= 12.0, f"Tail hook drop too shallow: {hook_drop:.1f}mm"

    # Skim flat chest-to-pelvis belly for Y in [-44.0, y_skim_end] (leaving reaching front hands Y < -44 and rear tail hook Y > y_skim_end intact!)
    skim79 = m3d.Manifold.cube([240.0, y_skim_end - (-44.0), 40.0]).translate([-120.0, -44.0, z79_belly - 40.0])
    m79 = m79 - skim79
    m79, st79 = stamp_bottom_plane(m79, z79_belly, tmp_root, "mw79")
    clean79 = p79 / "05_Final_STL_Under500k/Sliding_Down_Books_Baby_Dragon_Clean_mm.stl"
    aud79 = export_manifold_watertight(m79, clean79)
    print("  [Audit MW_79]", aud79, st79)
    assert aud79["is_closed_manifold"]
    export_native_bambu_3mf(drive_root, clean79, p79 / "06_Bambu_3MF_Profile/Sliding_Down_Books_Baby_Dragon_Clean_mm.3mf")
    items.append(
        {
            "code": "MW_79",
            "folder": p79.name,
            "prefix": "Sliding_Down_Books_Baby_Dragon",
            "clean_stl": str(clean79),
            "hero_clay_jpg": str(p79 / "07_Real_Print_Photos/02_Sliding_Down_Books_Baby_Dragon_MatCap_Clay_Render.jpg"),
            "panel_dir": str(tmp_root / "panels_mw79"),
            "z_shelf": z79_belly,
            "y_hook_edge": y_skim_end,
            "stamp": st79,
            "qa_subtitle": f"Trued Sliding Belly ({st79['flat_area_mm2']/100:.1f} cm2) + {hook_drop:.1f}mm Deep Curled Dragon-Tail Book Hook",
        }
    )

    subprocess.run(
        [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            json.dumps({"mode": "render_subset", "items": items}),
        ],
        check=True,
    )

    try:
        ft = ImageFont.truetype("arialbd.ttf", 22)
        fp = ImageFont.truetype("arialbd.ttf", 17)
        fs = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        ft = fp = fs = ImageFont.load_default()

    cards = []
    for item in items:
        pdir = mw_root / item["folder"] / "07_Real_Print_Photos"
        pnd = Path(item["panel_dir"])
        pref = item["prefix"]
        code = item["code"]

        c4 = Image.new("RGB", (1280, 1344), (18, 20, 26))
        d4 = ImageDraw.Draw(c4)
        d4.rectangle([0, 0, 1280, 64], fill=(26, 32, 44))
        d4.text((20, 18), f"{item['folder']} — 4-View Studio Clay Sheet (Watertight Clean_mm.stl)", fill=(245, 248, 255), font=ft)
        for idx, (fn, lbl) in enumerate(
            [
                ("v1_front.png", "1. Front View (-Y)"),
                ("v2_right.png", "2. Right Profile (+X)"),
                ("v3_back.png", "3. Rear View (+Y)"),
                ("v4_bottom.png", "4. Trued Contact Base & @CosplayDad3D Foundry Mark"),
            ]
        ):
            x0, y0 = (idx % 2) * 640, 64 + (idx // 2) * 640
            c4.paste(Image.open(pnd / fn).convert("RGB"), (x0, y0))
            d4.rectangle([x0, y0, x0 + 640, y0 + 34], fill=(32, 40, 54))
            d4.text((x0 + 12, y0 + 7), lbl, fill=(238, 242, 252), font=fp)
        c4.save(pdir / f"03_{pref}_4View_Clay_Sheet.jpg", quality=92)

        cqa = Image.new("RGB", (1280, 728), (18, 20, 26))
        dqa = ImageDraw.Draw(cqa)
        dqa.rectangle([0, 0, 1280, 88], fill=(24, 34, 42))
        dqa.text((20, 14), f"{item['folder']} — Functional Book/Shelf Fit & Foundry Stamp QA", fill=(255, 255, 255), font=ft)
        dqa.text((20, 50), f"Closed 2-Manifold (open=0, nonman=0, deg=0) | {item['qa_subtitle']}", fill=(170, 235, 215), font=fs)
        cqa.paste(Image.open(pnd / "qa_functional_fit.png").convert("RGB"), (0, 88))
        dqa.rectangle([0, 88, 640, 122], fill=(32, 46, 56))
        dqa.text((12, 95), f"1. {code} Simulated Book / Shelf Interaction Fit", fill=(242, 246, 252), font=fp)
        cqa.paste(Image.open(pnd / "qa_makermark.png").convert("RGB"), (640, 88))
        dqa.rectangle([640, 88, 1280, 122], fill=(32, 46, 56))
        dqa.text((652, 95), f"2. Official @CosplayDad3D Mark ({item['stamp']['kind'].upper()} {item['stamp']['shield_w']}mm)", fill=(242, 246, 252), font=fp)
        cqa.save(pdir / f"04_{pref}_BookFit_And_MakerMark_Verify.jpg", quality=92)
        cards.append(cqa.resize((960, 546), Image.Resampling.LANCZOS))

    ov = Image.new("RGB", (960, 546 * 3), (14, 16, 20))
    for i, c in enumerate(cards):
        ov.paste(c, (0, i * 546))
    ov_p = SCRATCH_DIR / "refined_77_78_79_qa.jpg"
    ov.save(ov_p, quality=90)
    print("[Saved Refined MW_77..MW_79 QA Sheet]", ov_p)


if __name__ == "__main__":
    if "--" in sys.argv:
        run_inside_blender()
    else:
        run_host()
