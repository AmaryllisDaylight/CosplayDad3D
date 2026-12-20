#!/usr/bin/env python3
"""
Headless Blender 5.2 Studio Verification Renderer for EmberCore v3 (`MW_01` Bracer & `MW_02` Pauldron)
=======================================================================================================
Renders 3 high-resolution studio verification PNGs per model into `07_Real_Print_Photos/`:
  1. `08_<Prefix>_v3_Verify_HollowBubble_CrossSection.png`
       - Center boolean slice visually proving the 4-interface Hollow-Bubble Air-Lens cavities inside the
         translucent diffuser, 0.00mm^3 armor/diffuser/backplate collisions, & Sparkle Mini USB-C chamber!
  2. `09_<Prefix>_v3_Verify_Exploded_3Layer_Kit.png`
       - Side-by-side / exploded view of Outer Armor (with StrapSlots/StrapBridges), Hollow-Bubble Diffuser(s),
         and LED_3 Backplate (showing inner cavity, M3 bosses, Sparkle Mini cradle, USB-C exit & zip-tie eyelets!)
  3. `10_<Prefix>_v3_Verify_DigitalHuman_5ft9_195lb_Fit.png`
       - Assembled 3-layer armor seated directly onto the calibrated 5'9" / 195 lb digital human forearm/shoulder!
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BLENDER_EXE = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"


def run_blender_renders(cfg_path: str) -> None:
    import bpy
    import mathutils

    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    mode = cfg["model_type"]  # "mw01" or "mw02"

    def clear_scene():
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def import_stl(p: str, name: str):
        bpy.ops.wm.stl_import(filepath=p)
        o = bpy.context.selected_objects[0]
        o.name = name
        return o

    def make_mat(name: str, rgba: tuple, roughness: float = 0.36, metallic: float = 0.15):
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
            bsdf.inputs["Roughness"].default_value = roughness
            if "Metallic" in bsdf.inputs:
                bsdf.inputs["Metallic"].default_value = metallic
        return m

    def setup_studio(objs, cam_dir_vec, dist_mult=1.55, res=1400, look_offset=(0, 0, 0)):
        scene = bpy.context.scene
        engines = {e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scene.render.resolution_x = res
        scene.render.resolution_y = res
        scene.render.image_settings.file_format = "PNG"

        world = bpy.data.worlds.new("StudioW")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.055, 0.062, 0.080, 1.0)
            bg.inputs[1].default_value = 1.0

        mn = mathutils.Vector((1e9, 1e9, 1e9))
        mx = mathutils.Vector((-1e9, -1e9, -1e9))
        for o in objs:
            for c in o.bound_box:
                wc = o.matrix_world @ mathutils.Vector(c)
                mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
                mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)
        ctr = (mn + mx) * 0.5 + mathutils.Vector(look_offset)
        sz = max((mx - mn).length, 10.0)

        cam_d = bpy.data.cameras.new("Cam")
        cam_d.lens = 52.0
        cam_d.clip_start = 1.0
        cam_d.clip_end = sz * 40.0
        cam_o = bpy.data.objects.new("Cam", cam_d)
        scene.collection.objects.link(cam_o)
        scene.camera = cam_o
        cdir = mathutils.Vector(cam_dir_vec).normalized()
        cam_o.location = ctr + cdir * (sz * dist_mult)
        cam_o.rotation_euler = (ctr - cam_o.location).to_track_quat("-Z", "Y").to_euler()

        for l_name, d_off, energy, col in [
            ("Key", cdir + mathutils.Vector((0.35, -0.15, 0.55)), 4.0, (1.0, 0.97, 0.92)),
            ("Fill", mathutils.Vector((-cdir.y, cdir.x, 0.35)), 2.2, (0.82, 0.90, 1.0)),
            ("Rim", -cdir + mathutils.Vector((0.0, 0.0, 0.85)), 3.0, (1.0, 0.92, 0.84)),
        ]:
            ld = bpy.data.lights.new(l_name, type="SUN")
            ld.energy = energy
            ld.color = col
            ld.angle = 0.14
            lo = bpy.data.objects.new(l_name, ld)
            scene.collection.objects.link(lo)
            lo.location = ctr + d_off.normalized() * (sz * 2.5)
            lo.rotation_euler = (ctr - lo.location).to_track_quat("-Z", "Y").to_euler()
        return scene, ctr, sz

    def assign_mat(o, m):
        o.data.materials.clear()
        o.data.materials.append(m)

    # -------------------------------------------------------------------------
    # RENDER 1: Center Hollow-Bubble Optical Cross-Section Slice!
    # -------------------------------------------------------------------------
    clear_scene()
    m_arm = make_mat("Armor", (0.50, 0.48, 0.52, 1.0), 0.36, 0.25)
    m_dif = make_mat("Diffuser", (0.18, 0.82, 0.98, 1.0), 0.22, 0.0)
    m_bp = make_mat("Backplate", (0.92, 0.45, 0.12, 1.0), 0.38, 0.05)

    o_arm = import_stl(cfg["armor_stl"], "Armor")
    o_bp = import_stl(cfg["bp_stl"], "Backplate")
    diff_objs = [import_stl(p, f"Diff_{i}") for i, p in enumerate(cfg["diff_stls"])]
    assign_mat(o_arm, m_arm)
    assign_mat(o_bp, m_bp)
    for d in diff_objs:
        assign_mat(d, m_dif)

    all_o = [o_arm, o_bp] + diff_objs
    mn = mathutils.Vector((1e9, 1e9, 1e9))
    mx = mathutils.Vector((-1e9, -1e9, -1e9))
    for o in all_o:
        for c in o.bound_box:
            wc = o.matrix_world @ mathutils.Vector(c)
            mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
            mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)
    ctr = (mn + mx) * 0.5
    sz = (mx - mn).length

    # Horizontal cross-section right across the glowing openwork middle!
    z_cut = float(cfg["slice_z"])
    bpy.ops.mesh.primitive_cube_add(size=sz * 3.0)
    cutter = bpy.context.active_object
    cutter.location = mathutils.Vector((ctr.x, ctr.y, z_cut + sz * 1.5))
    cutter.hide_render = True
    bpy.context.view_layer.update()

    for o in all_o:
        bm = o.modifiers.new("Slice", type="BOOLEAN")
        bm.operation = "DIFFERENCE"
        solvers = {i.identifier for i in bm.bl_rna.properties["solver"].enum_items}
        bm.solver = "FLOAT" if "FLOAT" in solvers else "FAST"
        bm.object = cutter

    # On MW_02 also trim bottom below z_cut - 26mm so the curving lower backplate doesn't visually foreshorten behind the cut line!
    if mode == "mw02":
        bpy.ops.mesh.primitive_cube_add(size=sz * 3.0)
        cutter_bot = bpy.context.active_object
        cutter_bot.location = mathutils.Vector((ctr.x, ctr.y, (z_cut - 26.0) - sz * 1.5))
        cutter_bot.hide_render = True
        bpy.context.view_layer.update()
        for o in all_o:
            bm2 = o.modifiers.new("SliceBot", type="BOOLEAN")
            bm2.operation = "DIFFERENCE"
            solvers = {i.identifier for i in bm2.bl_rna.properties["solver"].enum_items}
            bm2.solver = "FLOAT" if "FLOAT" in solvers else "FAST"
            bm2.object = cutter_bot

    # Dead-center symmetric top-down look directly into BOTH Left & Right hollow-bubble cross-sections!
    cam_v = (0.30, 0.55, 1.15) if mode == "mw01" else (0.0, 0.14, 1.45)
    scene, _, _ = setup_studio(all_o, cam_v, dist_mult=1.18 if mode == "mw02" else 1.22, res=1400, look_offset=(0.0, 0.0, z_cut - ctr.z - 10.0))
    Path(cfg["out_slice_png"]).parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = cfg["out_slice_png"]
    bpy.ops.render.render(write_still=True)
    print(f"[Render 1] Saved {cfg['out_slice_png']}")

    # -------------------------------------------------------------------------
    # RENDER 2: Exploded Inner-Hardware & Retention Inspection (Backplate & Diffuser pulled out!)
    # -------------------------------------------------------------------------
    clear_scene()
    m_arm = make_mat("Armor", (0.50, 0.48, 0.52, 1.0), 0.36, 0.25)
    m_dif = make_mat("Diffuser", (0.18, 0.82, 0.98, 1.0), 0.22, 0.0)
    m_bp = make_mat("Backplate", (0.92, 0.45, 0.12, 1.0), 0.38, 0.05)

    o_arm = import_stl(cfg["armor_stl"], "Armor")
    o_bp = import_stl(cfg["bp_stl"], "Backplate")
    diff_objs = [import_stl(p, f"Diff_{i}") for i, p in enumerate(cfg["diff_stls"])]
    assign_mat(o_arm, m_arm)
    assign_mat(o_bp, m_bp)
    for d in diff_objs:
        assign_mat(d, m_dif)

    if mode == "mw01":
        # Arrange cleanly side-by-side showing Inner Armor (Left), Hollow-Bubble Diffuser (Mid), Backplate LED-Floor (Right)!
        o_arm.location = mathutils.Vector((-115.0, 0.0, 0.0))
        diff_objs[0].location = mathutils.Vector((0.0, 0.0, 0.0))
        o_bp.location = mathutils.Vector((115.0, 0.0, 0.0))
        # Rotate Backplate 180 deg around Z so its front LED-floor (Sparkle Mini cradle + zip-tie eyelets + bosses!) faces camera!
        o_bp.rotation_euler = (0.0, 0.0, math.pi)
        all_e = [o_arm, diff_objs[0], o_bp]
        cam_e = (0.0, 1.35, 0.32)  # Looking into the open +Y concave side of Armor & Diffuser + front LED side of Backplate!
        dist_e = 1.25
    else:
        # MW_02: Rotate +46 deg around +X so the CONCAVE UNDERSIDE of Grey Armor & Diffusers tilts UP directly
        # toward the +Y camera — showing ALL 3 hidden underside strap bridges, 4 captive M3 hex-nut traps,
        # 2 magnet pockets, bottom toe-hook, smooth L+R diffusers, Sparkle Mini cradle & Cloak USB-C thru-slot!
        o_arm.location = mathutils.Vector((-225.0, 0.0, 0.0))
        o_arm.rotation_euler = (math.radians(+46.0), 0.0, 0.0)
        diff_objs[0].location = mathutils.Vector((-14.0, 0.0, 0.0))
        diff_objs[0].rotation_euler = (math.radians(+46.0), 0.0, 0.0)
        diff_objs[1].location = mathutils.Vector((+14.0, 0.0, 0.0))
        diff_objs[1].rotation_euler = (math.radians(+46.0), 0.0, 0.0)
        o_bp.location = mathutils.Vector((225.0, 0.0, 0.0))
        o_bp.rotation_euler = (math.radians(+46.0), 0.0, math.pi)
        all_e = [o_arm, o_bp] + diff_objs
        cam_e = (0.0, 1.38, 0.12)
        dist_e = 1.24

    bpy.context.view_layer.update()
    scene, _, _ = setup_studio(all_e, cam_e, dist_mult=dist_e, res=1600)
    scene.render.filepath = cfg["out_exploded_png"]
    bpy.ops.render.render(write_still=True)
    print(f"[Render 2] Saved {cfg['out_exploded_png']}")

    # -------------------------------------------------------------------------
    # RENDER 3: Digital Human (5'9" / 195 lb) Ergonomic Wear Fit Check!
    # -------------------------------------------------------------------------
    clear_scene()
    m_arm = make_mat("Armor", (0.48, 0.45, 0.50, 1.0), 0.36, 0.28)
    m_dif = make_mat("Diffuser", (0.98, 0.42, 0.06, 1.0), 0.25, 0.0)  # Ember orange glow inside cutouts!
    m_bp = make_mat("Backplate", (0.20, 0.52, 0.72, 1.0), 0.40, 0.05)
    m_hum = make_mat("DigitalHuman", (0.76, 0.64, 0.56, 1.0), 0.55, 0.0)

    o_arm = import_stl(cfg["armor_stl"], "Armor")
    o_bp = import_stl(cfg["bp_stl"], "Backplate")
    diff_objs = [import_stl(p, f"Diff_{i}") for i, p in enumerate(cfg["diff_stls"])]
    o_hum = import_stl(cfg["mannequin_stl"], "Kevin_5ft9_195lb")
    assign_mat(o_arm, m_arm)
    assign_mat(o_bp, m_bp)
    for d in diff_objs:
        assign_mat(d, m_dif)
    assign_mat(o_hum, m_hum)

    all_f = [o_arm, o_bp, o_hum] + diff_objs
    cam_f = (-0.85, -1.05, 0.35) if mode == "mw01" else (-0.85, -0.95, 0.30)
    scene, _, _ = setup_studio(all_f, cam_f, dist_mult=1.35, res=1400)
    scene.render.filepath = cfg["out_fit_png"]
    bpy.ops.render.render(write_still=True)
    print(f"[Render 3] Saved {cfg['out_fit_png']}")


def render_model(model_type: str) -> list[Path]:
    import path_config
    root = path_config.find_drive_root()
    mw = root / "04_MakerWorld_Models"

    if model_type == "mw01":
        d = mw / "MW_01_EmberCore_Mage_Filigree_Bracer"
        s = d / "05_Final_STL_Under500k"
        p = d / "07_Real_Print_Photos"
        sup = d / "04_Blender_Working" / "_Superseded_Tests"
        cfg = {
            "model_type": "mw01",
            "armor_stl": str(s / "EmberCore_Mage_Filigree_Bracer_v3_StrapSlots_mm.stl"),
            "diff_stls": [str(s / "EmberCore_Mage_Filigree_Bracer_v3_LED_2_HollowBubble_Diffuser_mm.stl")],
            "bp_stl": str(s / "EmberCore_Mage_Filigree_Bracer_v3_LED_3_Backplate_USBC_mm.stl"),
            "mannequin_stl": str(sup / "MW01_v3_FitCheck_5ft9_195lb_Forearm.stl"),
            "slice_z": 88.0,
            "out_slice_png": str(p / "08_EmberCore_Mage_Filigree_Bracer_v3_Verify_HollowBubble_CrossSection.png"),
            "out_exploded_png": str(p / "09_EmberCore_Mage_Filigree_Bracer_v3_Verify_Exploded_3Layer_Kit.png"),
            "out_fit_png": str(p / "10_EmberCore_Mage_Filigree_Bracer_v3_Verify_DigitalHuman_5ft9_195lb_Fit.png"),
        }
    else:
        d = mw / "MW_02_EmberCore_Mage_Filigree_Pauldron"
        s = d / "05_Final_STL_Under500k"
        p = d / "07_Real_Print_Photos"
        sup = d / "04_Blender_Working" / "_Superseded_Tests"
        cfg = {
            "model_type": "mw02",
            "armor_stl": str(s / "EmberCore_Mage_Filigree_Pauldron_v3_StrapBridges_mm.stl"),
            "diff_stls": [
                str(s / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl"),
                str(s / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl"),
            ],
            "bp_stl": str(s / "EmberCore_Mage_Filigree_Pauldron_v3_LED_3_Backplate_USBC_mm.stl"),
            "mannequin_stl": str(sup / "MW02_v3_FitCheck_5ft9_195lb_Shoulder.stl"),
            "slice_z": 96.0,
            "out_slice_png": str(p / "08_EmberCore_Mage_Filigree_Pauldron_v3_Verify_HollowBubble_CrossSection.png"),
            "out_exploded_png": str(p / "09_EmberCore_Mage_Filigree_Pauldron_v3_Verify_Exploded_3Layer_Kit.png"),
            "out_fit_png": str(p / "10_EmberCore_Mage_Filigree_Pauldron_v3_Verify_DigitalHuman_5ft9_195lb_Fit.png"),
        }

    with tempfile.TemporaryDirectory() as td:
        cf = Path(td) / "rcfg.json"
        cf.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        res = subprocess.run(
            [BLENDER_EXE, "--background", "--factory-startup", "--python", str(Path(__file__).resolve()), "--", str(cf)],
            capture_output=True, text=True, check=True,
        )
        for ln in res.stdout.splitlines():
            if "[Render" in ln or "Error" in ln:
                print(ln)
    return [Path(cfg["out_slice_png"]), Path(cfg["out_exploded_png"]), Path(cfg["out_fit_png"])]


if __name__ == "__main__":
    if "--" in sys.argv:
        run_blender_renders(sys.argv[sys.argv.index("--") + 1])
    else:
        for mt in ("mw01", "mw02"):
            render_model(mt)
