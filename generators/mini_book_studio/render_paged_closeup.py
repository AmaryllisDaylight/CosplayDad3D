#!/usr/bin/env python3
"""
Renders a macro close-up of `21_StickerWrap_Book_Keychain_SlimTopLoop_Paged_1x0.65x0.2in.stl`
from the exact low bottom-edge / fore-edge macro angle of the user's screenshot so the
5 crisp closed-book page grooves inside the U-spine + smooth cover + SlimTopLoop are crystal clear!
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import render_mw71_blender_showcase as rmod


def main() -> None:
    scene = bpy.context.scene
    dev = rmod.configure_cycles(scene)
    print(f"[PAGED MACRO] Cycles device: {dev}")

    rmod.clear_all()
    rmod.set_world(scene, "#F2F0EC", strength=0.52)

    floor_mat = rmod.make_matte_pla("Tabletop", "#E8E4DC", roughness=0.84, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=2000.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(floor_mat)

    m_charcoal = rmod.make_matte_pla("SlateGrey", "#52565E", roughness=0.40)
    m_blush    = rmod.make_matte_pla("DustyRose", "#DE97A2", roughness=0.42)
    m_ivory    = rmod.make_matte_pla("WarmIvory", "#F4EFE6", roughness=0.42)

    stl21 = rmod.STL_DIR / "21_StickerWrap_Book_Keychain_SlimTopLoop_Paged_1x0.65x0.2in.stl"
    stl22 = rmod.STL_DIR / "22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl"

    objs = [
        # Front-Left Hero: Exact angle of user's screenshot — looking right into the bottom U-spine throat
        # & stacked 5-groove closed-book pages while smooth flat top cover & SlimTopLoop sit cleanly on back!
        rmod.import_and_place(stl21, (-11.0, -4.0), m_charcoal, (0, 0, -8)),
        # Front-Right: Rotated 165 deg so the top page grooves + SlimTopLoop + fore-edge page grooves face front!
        rmod.import_and_place(stl21, (11.5, -2.0), m_blush, (0, 0, 162)),
        # Back-Center: Plain Paged Sticker Book (#22) angled to show fore-edge + bottom page grooves
        rmod.import_and_place(stl22, (0.5, 22.0), m_ivory, (0, 0, -22)),
    ]

    rmod.frame_camera_on_objects(scene, objs, azimuth_deg=12.0, elevation_deg=18.0, frame_fill=0.80, lens_mm=68.0)
    out_jpg = rmod.OUT_DIR / "MW71_StickerWrap_SlimTopLoop_Paged_Macro_Render.jpg"
    scene.render.filepath = str(out_jpg)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Saved macro render -> {out_jpg}")


if __name__ == "__main__":
    main()
