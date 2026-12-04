#!/usr/bin/env python3
r"""
Renders a Studio Showcase of the new 2-Color "CHAMP" Inner-Accent Ring Mode
across all 3 styles (`v4` Forest Green + White "CHAMP", `v2` Crimson + Gold
"GAME DAY", and `v1` Warriors Navy + Neon Lime "WARRIORS") using the exact
same inner-liner boolean geometry built into `HypeChain_All_Styles_Customizer.scad`!
"""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

BAIL_DIR = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\Hype_Chain_Bail")


def run_blender() -> None:
    import bpy
    from batch_generate_hype_chain_words import clone_obj, make_parallel_stadium_loft
    from build_hustle_link_v2 import apply_bool, make_oct_loft
    from render_mvp_and_v1_showcase import build_two_color_pair

    bpy.ops.wm.read_factory_settings(use_empty=True)
    font_obj = bpy.data.fonts.load(r"C:\Windows\Fonts\impact.ttf")

    w_band = 1.30

    # 1. `v4` Octagon Flush — "CHAMP" (Forest Green + Crisp White inner liner & letters, just like reference!)
    v4_body, v4_let = build_two_color_pair("v4", "CHAMP", font_obj)
    v4_liner_zone = make_oct_loft(
        "Z_v4",
        27.5,
        16.2,
        6.3,
        [(-1.0, 7.9 - w_band - 2.25 - 1.0), (2.25, 7.9 - w_band), (9.5 - 2.25, 7.9 - w_band), (10.5, 7.9 - w_band - 2.25 - 1.0)],
    )
    v4_inner = clone_obj(v4_body, "v4_Inner")
    apply_bool(v4_inner, v4_liner_zone, "INTERSECT", keep_tool=True)
    apply_bool(v4_body, v4_liner_zone, "DIFFERENCE")

    # 2. `v2` Octagon Curved Bay — "GAME DAY" (Crimson Red + Athletic Gold inner liner & letters)
    v2_body, v2_let = build_two_color_pair("v2", "GAME DAY", font_obj)
    v2_liner_zone = make_oct_loft(
        "Z_v2",
        27.5,
        16.2,
        6.3,
        [(-1.0, 7.9 - w_band - 2.25 - 1.0), (2.25, 7.9 - w_band), (9.4 - 2.25, 7.9 - w_band), (10.4, 7.9 - w_band - 2.25 - 1.0)],
    )
    v2_inner = clone_obj(v2_body, "v2_Inner")
    apply_bool(v2_inner, v2_liner_zone, "INTERSECT", keep_tool=True)
    apply_bool(v2_body, v2_liner_zone, "DIFFERENCE")

    # 3. `v1` Smooth Curved Stadium — "WARRIORS" (Warriors Navy + Neon Lime inner liner & letters)
    v1_body, v1_let = build_two_color_pair("v1", "WARRIORS", font_obj)
    v1_liner_zone = make_parallel_stadium_loft(
        "Z_v1",
        19.1,
        8.2,
        4.0,
        [(-1.0, 2.35 + 1.0 + w_band), (2.35, w_band), (9.5 - 2.35, w_band), (10.5, 2.35 + 1.0 + w_band)],
    )
    v1_inner = clone_obj(v1_body, "v1_Inner")
    apply_bool(v1_inner, v1_liner_zone, "INTERSECT", keep_tool=True)
    apply_bool(v1_body, v1_liner_zone, "DIFFERENCE")

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 2000
    scene.render.resolution_y = 1350
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("ChampW")
    scene.world = world
    if world.node_tree and world.node_tree.nodes.get("Background"):
        world.node_tree.nodes["Background"].inputs[0].default_value = (0.085, 0.10, 0.132, 1.0)
        world.node_tree.nodes["Background"].inputs[1].default_value = 0.85

    bpy.ops.mesh.primitive_plane_add(size=800.0, location=(0.0, 0.0, -0.02))
    fl = bpy.context.active_object

    def make_m(nm, rgba, rough=0.30):
        m = bpy.data.materials.new(nm)
        if m.node_tree and m.node_tree.nodes.get("Principled BSDF"):
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgba
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
        return m

    fl.data.materials.append(make_m("Floor", (0.095, 0.11, 0.145, 1.0), 0.58))

    m_fgreen = make_m("ForestGreen", (0.018, 0.23, 0.055, 1.0), 0.30)
    m_white  = make_m("CrispWhite",  (0.92, 0.94, 0.97, 1.0), 0.28)
    m_red    = make_m("CrimsonRed",  (0.52, 0.025, 0.032, 1.0), 0.30)
    m_gold   = make_m("AthGold",     (0.84, 0.53, 0.08, 1.0), 0.28)
    m_navy   = make_m("WarNavy",     (0.022, 0.058, 0.21, 1.0), 0.30)
    m_lime   = make_m("NeonLime",    (0.22, 0.82, 0.05, 1.0), 0.28)

    groups = [
        ((v1_body, m_navy),   (v1_inner, m_lime),  (v1_let, m_lime),  (-42.0,  18.0, 0.0), 52.0),
        ((v2_body, m_red),    (v2_inner, m_gold),  (v2_let, m_gold),  (  0.0,   0.0, 0.0), 52.0),
        ((v4_body, m_fgreen), (v4_inner, m_white), (v4_let, m_white), ( 42.0, -18.0, 0.0), 52.0),
    ]

    for (ob_b, mb), (ob_i, mi), (ob_l, ml), loc, rz in groups:
        for ob, mt in ((ob_b, mb), (ob_i, mi), (ob_l, ml)):
            ob.data.materials.clear()
            ob.data.materials.append(mt)
            for p in ob.data.polygons:
                p.material_index = 0
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.shade_smooth()
            if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
                bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28.0))
            ob.location = loc
            ob.rotation_euler = (0.0, 0.0, math.radians(rz))

    for nm, en, rot in [("K", 2.6, (45, -28, 28)), ("F", 1.05, (60, 30, -42)), ("R", 1.35, (-40, 0, 170))]:
        ld = bpy.data.lights.new(nm, "SUN")
        ld.energy = en
        if hasattr(ld, "angle"):
            ld.angle = math.radians(9.0)
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot)

    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 148.0
    cm = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(cm)
    cm.location = (6.0, -118.0, 74.0)
    cm.rotation_euler = (math.radians(59.0), 0.0, math.radians(3.0))
    scene.camera = cm

    out_png = BAIL_DIR / "MakerWorld_Renders" / "09_TwoTone_CHAMP_InnerAccent_Showcase.png"
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print(f"[ChampRender] Saved: {out_png}")


if __name__ == "__main__":
    if "--in-blender" in sys.argv:
        run_blender()
    else:
        from blender_auto_decimate import find_blender_exe

        cmd = [
            find_blender_exe(),
            "-b",
            "--factory-startup",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            "--in-blender",
        ]
        sys.exit(subprocess.run(cmd, check=True).returncode)
