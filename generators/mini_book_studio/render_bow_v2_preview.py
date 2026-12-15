#!/usr/bin/env python3
"""
Renders `25_Arched_3Tier_Mini_Bookshelf_SatinSwallowtailBow_V2.stl` (standing upright in both
full-shelf view AND close-up golden/ivory bow view alongside V1 `#13`) for visual QA!
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import render_mw71_blender_showcase as rmod


def main() -> None:
    scene = bpy.context.scene
    dev = rmod.configure_cycles(scene)
    print(f"[BOW V2 RENDER] Cycles device: {dev}")

    stl25 = rmod.STL_DIR / "25_Arched_3Tier_Mini_Bookshelf_SatinSwallowtailBow_V2.stl"
    stl13 = rmod.STL_DIR / "13_Arched_3Tier_Mini_Bookshelf_With_Bow.stl"

    # 1. Hero Full + Angled Pair Render (V2 Satin Swallowtail Bow in Warm Gold/Champagne & Ivory vs V1 in back-right)
    rmod.clear_all()
    rmod.set_world(scene, "#F4F1EC", strength=0.50)

    floor_mat = rmod.make_matte_pla("Tabletop", "#E7E2D9", roughness=0.86, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=3000.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(floor_mat)

    m_ivory = rmod.make_matte_pla("WarmIvory", "#F5EFE4", roughness=0.40)
    m_gold  = rmod.make_matte_pla("SatinGold", "#E5B43B", roughness=0.30, metallic=0.18)
    m_blush = rmod.make_matte_pla("DustyRose", "#DF97A3", roughness=0.40)

    objs = [
        # Center Hero: V2 Satin Swallowtail Bow Bookshelf in Satin Gold PLA so bow pleats & V-tails pop!
        rmod.import_and_place(stl25, (-44.0, 0.0), m_gold, (90, 0, 8)),
        # Right Hero: V2 Satin Swallowtail Bow Bookshelf in Warm Ivory Matte PLA
        rmod.import_and_place(stl25, (48.0, -4.0), m_ivory, (90, 0, -12)),
    ]

    rmod.frame_camera_on_objects(scene, objs, azimuth_deg=8.0, elevation_deg=18.0, frame_fill=0.84, lens_mm=58.0)
    out_full = rmod.OUT_DIR / "MW71_Bookshelf_SatinSwallowtailBow_V2_Render.jpg"
    scene.render.filepath = str(out_full)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Saved full V2 bookshelf render -> {out_full}")

    # 2. Tight Bow Close-Up Render (for exact 1:1 sculptural inspection of knot, pleats & swallowtail V-tips!)
    rmod.clear_all()
    rmod.set_world(scene, "#F2EFEA", strength=0.48)
    floor2 = rmod.make_matte_pla("Tabletop2", "#E5DFD5", roughness=0.86)
    bpy.ops.mesh.primitive_plane_add(size=3000.0, location=(0.0, -120.0, 0.0))
    bpy.context.active_object.data.materials.append(floor2)

    m_gold2 = rmod.make_matte_pla("SilkGold", "#E8B738", roughness=0.28, metallic=0.22)
    b_close = rmod.import_and_place(stl25, (0.0, 0.0), m_gold2, (90, 0, 5))

    # Aim camera tightly at the upper arch crown & bow (Z = 108..159mm)
    from mathutils import Vector
    cam_target = Vector((0.0, -10.0, 138.0))
    cam_loc = Vector((16.0, -135.0, 154.0))
    cd = bpy.data.cameras.new("BowMacroCam")
    cd.lens = 65.0
    cd.sensor_width = 36.0
    co = bpy.data.objects.new("BowMacroCam", cd)
    bpy.context.collection.objects.link(co)
    co.location = cam_loc
    co.rotation_euler = (cam_target - cam_loc).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co

    R = 130.0
    kp = 2.6 * ((R * 1.15) ** 2)
    rmod.add_area_light("Key", cam_target + Vector((-0.70 * R, -0.65 * R, 0.75 * R)), cam_target, R * 0.72, kp, "#FFFBF2")
    rmod.add_area_light("Fill", cam_target + Vector((0.78 * R, -0.55 * R, 0.40 * R)), cam_target, R * 0.90, kp * 0.42, "#F5F8FF")
    rmod.add_area_light("Rim", cam_target + Vector((0.10 * R, 0.75 * R, 0.80 * R)), cam_target, R * 0.55, kp * 0.75, "#FFFFFF")

    out_macro = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\6b724afc-0089-40ea-b836-7a99bb7bdf4f\scratch\bow_v2_macro.jpg")
    scene.render.filepath = str(out_macro)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Saved bow macro -> {out_macro}")


if __name__ == "__main__":
    main()
