#!/usr/bin/env python3
"""
Renders the new MW_71 Wood-Ribbing & Slim-Top (#14 Arch) Satin Swallowtail Bow bookshelves
using Headless Blender Cycles OPTIX GPU:
1. `MW71_Bookshelves_WoodRibbing_And_SlimTopBow_Render.jpg` (2000x1500 showcase in `07_Real_Print_Photos/`)
2. `scratch/slim_bow_and_wood_macro.jpg` (close-up comparing #14 slim arch, #28/#29 slim-top bow, and #27 wood ribbing)
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
import render_mw71_blender_showcase as rmod

SCRATCH_DIR = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\6b724afc-0089-40ea-b836-7a99bb7bdf4f\scratch")


def main() -> None:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    dev = rmod.configure_cycles(scene)
    print(f"[WOOD & SLIM BOW RENDER] Cycles device: {dev}")

    stl14 = rmod.STL_DIR / "14_Arched_3Tier_Mini_Bookshelf_CleanArch.stl"
    stl26 = rmod.STL_DIR / "26_Arched_3Tier_Bookshelf_CleanArch_WoodRibbing.stl"
    stl27 = rmod.STL_DIR / "27_Arched_4Tier_Bookshelf_CleanArch_WoodRibbing.stl"
    stl28 = rmod.STL_DIR / "28_Arched_3Tier_Bookshelf_SlimTop_SatinBow_SmoothBack.stl"
    stl29 = rmod.STL_DIR / "29_Arched_3Tier_Bookshelf_SlimTop_SatinBow_WoodRibbing.stl"
    stl30 = rmod.STL_DIR / "30_Arched_4Tier_Bookshelf_SlimTop_SatinBow_WoodRibbing.stl"

    # 1. Hero Showcase Render (4 bookshelves in Warm Oak Wood PLA, Terracotta Matte, Ivory Matte, and Champagne Gold)
    rmod.clear_all()
    rmod.set_world(scene, "#F4F1EC", strength=0.46)

    floor_mat = rmod.make_matte_pla("Tabletop", "#E6E0D6", roughness=0.86, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=3500.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(floor_mat)

    m_oak        = rmod.make_matte_pla("WarmOakPLA", "#D7AD80", roughness=0.46, metallic=0.0)
    m_terracotta = rmod.make_matte_pla("TerracottaMatte", "#9D5549", roughness=0.48, metallic=0.0)
    m_ivory      = rmod.make_matte_pla("WarmIvory", "#F2EAE0", roughness=0.42, metallic=0.0)
    m_champagne  = rmod.make_matte_pla("ChampagneSatin", "#DFB368", roughness=0.33, metallic=0.14)

    objs = [
        # Left: #26 3-Tier Clean Arch + Wood Ribbing (Terracotta Matte)
        rmod.import_and_place(stl26, (-138.0, 8.0), m_terracotta, (90, 0, 12)),
        # Center-Left: #27 4-Tier Clean Arch + Wood Ribbing (Warm Oak Wood PLA — matches reference photo!)
        rmod.import_and_place(stl27, (-46.0, -4.0), m_oak, (90, 0, 4)),
        # Center-Right: #29 3-Tier Slim-Top Satin Bow + Wood Ribbing (Champagne Satin PLA)
        rmod.import_and_place(stl29, (46.0, -4.0), m_champagne, (90, 0, -5)),
        # Right: #28 3-Tier Slim-Top Satin Bow + Smooth Back (Warm Ivory Matte PLA)
        rmod.import_and_place(stl28, (138.0, 8.0), m_ivory, (90, 0, -12)),
    ]

    rmod.frame_camera_on_objects(scene, objs, azimuth_deg=5.0, elevation_deg=14.0, frame_fill=0.88, lens_mm=58.0)
    out_showcase = rmod.OUT_DIR / "MW71_Bookshelves_WoodRibbing_And_SlimTopBow_Render.jpg"
    scene.render.filepath = str(out_showcase)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Saved hero showcase -> {out_showcase}")

    # 2. Upper-Arch Comparison Close-Up (#14 Clean Arch vs #29 Slim-Top Satin Bow + Wood Ribbing vs #26 Wood Ribbing)
    rmod.clear_all()
    rmod.set_world(scene, "#F2EFEA", strength=0.45)
    floor2 = rmod.make_matte_pla("Tabletop2", "#E5DFD5", roughness=0.86)
    bpy.ops.mesh.primitive_plane_add(size=3000.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(floor2)

    m_ivory2     = rmod.make_matte_pla("WarmIvory2", "#F2EAE0", roughness=0.42, metallic=0.0)
    m_champagne2 = rmod.make_matte_pla("ChampagneSatin2", "#DFB368", roughness=0.33, metallic=0.14)
    m_oak2       = rmod.make_matte_pla("WarmOakPLA2", "#D7AD80", roughness=0.46, metallic=0.0)

    c1 = rmod.import_and_place(stl14, (-96.0, 0.0), m_ivory2, (90, 0, 4))
    c2 = rmod.import_and_place(stl29, (0.0, -4.0), m_champagne2, (90, 0, 0))
    c3 = rmod.import_and_place(stl26, (96.0, 0.0), m_oak2, (90, 0, -4))

    cam_target = Vector((0.0, -10.0, 118.0))
    cam_loc = Vector((6.0, -340.0, 142.0))
    cd = bpy.data.cameras.new("CompareMacroCam")
    cd.lens = 68.0
    cd.sensor_width = 36.0
    co = bpy.data.objects.new("CompareMacroCam", cd)
    bpy.context.collection.objects.link(co)
    co.location = cam_loc
    co.rotation_euler = (cam_target - cam_loc).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co

    R = 260.0
    kp = 2.7 * ((R * 1.15) ** 2)
    # Raking side key light so vertical wood-paneling grooves cast crisp, unmistakable shadows!
    rmod.add_area_light("Key", cam_target + Vector((-0.82 * R, -0.58 * R, 0.65 * R)), cam_target, R * 0.62, kp, "#FFFBF2")
    rmod.add_area_light("Fill", cam_target + Vector((0.80 * R, -0.55 * R, 0.38 * R)), cam_target, R * 0.90, kp * 0.36, "#F5F8FF")
    rmod.add_area_light("Rim", cam_target + Vector((0.10 * R, 0.72 * R, 0.80 * R)), cam_target, R * 0.55, kp * 0.72, "#FFFFFF")

    out_macro = SCRATCH_DIR / "slim_bow_and_wood_macro.jpg"
    scene.render.filepath = str(out_macro)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Saved comparison macro -> {out_macro}")


if __name__ == "__main__":
    main()
