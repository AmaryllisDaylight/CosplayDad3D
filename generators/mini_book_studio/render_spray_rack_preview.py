#!/usr/bin/env python3
"""
Renders `24_Mini_Book_Edge_Spray_Paint_Rack_30Books.stl` loaded with
`22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl` books (leaving 1 column partially open
so both the twin-leaf spring clips AND the 3 exposed page edges on loaded books are crystal clear!).
"""

from pathlib import Path
import math
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Euler, Matrix, Vector
import render_mw71_blender_showcase as rmod


def place_loaded_book(book_mesh_template: bpy.types.Mesh, cx: float, ry: float, mat: bpy.types.Material) -> bpy.types.Object:
    # Book #22 native bounds: X=[0..16.51] (spine at X=0, fore-edge at X=16.51),
    # Y=[0..25.40] (bottom to top page edge), Z=[0..5.08] (covers).
    # Rotate so:
    #   X_book (0..16.51) -> +Z_world (spine down at Z=2.50mm cradle, fore-edge pointing straight UP at Z=19.01mm!)
    #   Y_book (0..25.40) -> +X_world centered at `cx` (dx = -12.70..+12.70, overhanging ±6.2mm past 13mm clip!)
    #   Z_book (0..5.08)  -> +Y_world centered at `ry` (dy = -2.54..+2.54 inside the spring clip!)
    m_copy = book_mesh_template.copy()
    obj = bpy.data.objects.new("LoadedMiniBook", m_copy)
    bpy.context.collection.objects.link(obj)

    # Map (xb, yb, zb) -> (yb - 12.70 + cx, zb - 2.54 + ry, xb + 2.52)
    M = Matrix((
        (0.0, 1.0, 0.0, cx - 12.70),
        (0.0, 0.0, 1.0, ry - 2.54),
        (1.0, 0.0, 0.0, 2.52),
        (0.0, 0.0, 0.0, 1.0),
    ))
    m_copy.transform(M)
    m_copy.update()
    for poly in m_copy.polygons:
        poly.use_smooth = True
    if hasattr(m_copy, "use_auto_smooth"):
        m_copy.use_auto_smooth = True
        m_copy.auto_smooth_angle = math.radians(32.0)
    m_copy.materials.clear()
    m_copy.materials.append(mat)
    return obj


def main() -> None:
    scene = bpy.context.scene
    dev = rmod.configure_cycles(scene)
    print(f"[SPRAY RACK RENDER] Cycles device: {dev}")

    rmod.clear_all()
    rmod.set_world(scene, "#F2F0EC", strength=0.52)

    floor_mat = rmod.make_matte_pla("Tabletop", "#E5E0D7", roughness=0.86, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=3000.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(floor_mat)

    m_rack = rmod.make_matte_pla("CharcoalRack", "#343840", roughness=0.44)
    m_book_gold = rmod.make_matte_pla("IvoryBook", "#F6EFE2", roughness=0.40)
    m_book_rose = rmod.make_matte_pla("BlushBook", "#E6A5B0", roughness=0.40)

    rack_stl = rmod.STL_DIR / "24_Mini_Book_Edge_Spray_Paint_Rack_30Books.stl"
    book_stl = rmod.STL_DIR / "22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl"

    rack_obj = rmod.import_and_place(rack_stl, (0.0, 0.0), m_rack)

    # Import 1 template book mesh
    tmp_book = rmod.import_and_place(book_stl, (0.0, 0.0), m_book_gold)
    tmpl_mesh = tmp_book.data.copy()
    bpy.data.objects.remove(tmp_book, do_unlink=True)

    objs = [rack_obj]
    # Load 25 of the 30 slots (leave front 5 slots of right column open so empty spring-clip jaws are clearly visible too!)
    col_xs = [-48.0, 0.0, 48.0]
    row_ys = [-81.0 + r * 18.0 for r in range(10)]
    for ci, cx in enumerate(col_xs):
        for ri, ry in enumerate(row_ys):
            if ci == 2 and ri < 5:
                continue
            bmat = m_book_rose if (ci == 1 and ri % 2 == 1) else m_book_gold
            objs.append(place_loaded_book(tmpl_mesh, cx, ry, bmat))

    rmod.frame_camera_on_objects(scene, objs, azimuth_deg=28.0, elevation_deg=34.0, frame_fill=0.84, lens_mm=52.0)
    out_jpg = rmod.OUT_DIR / "MW71_30Book_Spray_Paint_Rack_Loaded_Preview.jpg"
    scene.render.filepath = str(out_jpg)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Saved loaded spray rack render -> {out_jpg}")


if __name__ == "__main__":
    main()
