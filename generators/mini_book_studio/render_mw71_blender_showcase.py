#!/usr/bin/env python3
"""
Headless Blender Cycles GPU Studio Renderer for MW_71 (All 30 Unique STLs!)
Generates two 2000x1500 (4:3 MakerWorld Cover Ratio) renders in `07_Real_Print_Photos/`:
  1. `MW71_All_30_STLs_Studio_Showcase.jpg` — Boutique multi-color Matte PLA tabletop showcase
     (Bookshelves standing upright in back, titled spines angled toward camera, all 30 STLs displayed!)
  2. `MW71_Bambu_P2S_BuildPlate_All_30_STLs.jpg` — Exact 256x256mm Textured PEI `.3mf` build-plate render!

Run via:
  "C:\Program Files\Blender Foundation\Blender 4.0\blender.exe" --background --factory-startup --python render_mw71_blender_showcase.py
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Vector

RES_X = 2000
RES_Y = 1500
SAMPLES = 96

MW71_DIR = Path(
    r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
)
STL_DIR = MW71_DIR / "05_Final_STL_Under500k"
BEAD_STL_DIR = STL_DIR / "Focal_And_Spacer_Beads"
OUT_DIR = MW71_DIR / "07_Real_Print_Photos"
SCRATCH_DIR = Path(
    r"C:\Users\TUFGaming\.gemini\antigravity\brain\6b724afc-0089-40ea-b836-7a99bb7bdf4f\scratch"
)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    return (
        srgb_to_linear(int(h[0:2], 16) / 255.0),
        srgb_to_linear(int(h[2:4], 16) / 255.0),
        srgb_to_linear(int(h[4:6], 16) / 255.0),
        alpha,
    )


def configure_cycles(scene: bpy.types.Scene) -> str:
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95

    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.use_denoising = True

    denoiser_ids = [i.identifier for i in scene.cycles.bl_rna.properties["denoiser"].enum_items]
    if "OPENIMAGEDENOISE" in denoiser_ids:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"

    vt_ids = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in vt_ids:
        scene.view_settings.view_transform = "AgX"
    elif "Filmic" in vt_ids:
        scene.view_settings.view_transform = "Filmic"

    for lk in ("Medium High Contrast", "AgX - Medium High Contrast", "Filmic - Medium High Contrast"):
        try:
            scene.view_settings.look = lk
            break
        except TypeError:
            continue

    scene.view_settings.exposure = 0.12

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            if hasattr(prefs, "refresh_devices"):
                prefs.refresh_devices()
            elif hasattr(prefs, "get_devices"):
                prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                return f"{backend} ({', '.join(d.name for d in gpus)})"
        except Exception:
            continue

    scene.cycles.device = "CPU"
    return "CPU"


def clear_all() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
        for b in list(col):
            if b.users == 0:
                col.remove(b)


def make_matte_pla(name: str, hex_col: str, roughness: float = 0.44, metallic: float = 0.02) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_col)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bevel = nodes.new(type="ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.06
    links.new(bevel.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def set_world(scene: bpy.types.Scene, bg_hex: str, strength: float = 0.55) -> None:
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_rgba(bg_hex)
        bg.inputs["Strength"].default_value = strength


def add_area_light(name: str, loc: Vector, target: Vector, size: float, energy: float, hex_tint: str = "#FFFDF9") -> None:
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size * 0.8
    ld.energy = energy
    c = hex_rgba(hex_tint)
    ld.color = (c[0], c[1], c[2])
    lo = bpy.data.objects.new(name=name, object_data=ld)
    bpy.context.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()


def import_and_place(
    stl_path: Path,
    target_xy: tuple[float, float],
    mat: bpy.types.Material,
    rot_xyz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    before = set(bpy.data.objects)
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(stl_path))

    imported = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in imported:
        o.select_set(True)
    bpy.context.view_layer.objects.active = imported[0]
    if len(imported) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    if obj.data.users > 1:
        obj.data = obj.data.copy()

    if any(abs(a) > 1e-4 for a in rot_xyz_deg):
        rot_m = Euler(tuple(math.radians(a) for a in rot_xyz_deg), "XYZ").to_matrix().to_4x4()
        obj.data.transform(rot_m)
        obj.data.update()

    verts = [v.co for v in obj.data.vertices]
    cx = 0.5 * (min(v.x for v in verts) + max(v.x for v in verts))
    cy = 0.5 * (min(v.y for v in verts) + max(v.y for v in verts))
    zmin = min(v.z for v in verts)

    from mathutils import Matrix
    obj.data.transform(Matrix.Translation(Vector((target_xy[0] - cx, target_xy[1] - cy, -zmin))))
    obj.data.update()

    for poly in obj.data.polygons:
        poly.use_smooth = True
    if hasattr(obj.data, "use_auto_smooth"):
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(32.0)

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def frame_camera_on_objects(
    scene: bpy.types.Scene,
    objs: list[bpy.types.Object],
    azimuth_deg: float,
    elevation_deg: float,
    frame_fill: float = 0.84,
    lens_mm: float = 52.0,
) -> None:
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    cam_back = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
    cam_fwd = -cam_back
    cam_right = Vector((math.cos(az), math.sin(az), 0.0)).normalized()
    cam_up = cam_right.cross(cam_fwd).normalized()

    pts: list[Vector] = []
    for o in objs:
        verts = o.data.vertices
        step = max(1, len(verts) // 600)
        for i in range(0, len(verts), step):
            pts.append(o.matrix_world @ verts[i].co)

    min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    target = 0.5 * (min_v + max_v)

    us = [(p - target).dot(cam_right) for p in pts]
    ws = [(p - target).dot(cam_up) for p in pts]
    target = target + cam_right * (0.5 * (min(us) + max(us))) + cam_up * (0.5 * (min(ws) + max(ws)))

    tan_hx = 18.0 / lens_mm
    tan_hy = tan_hx * (RES_Y / RES_X)
    req_dist = 50.0
    for p in pts:
        rel = p - target
        u = abs(rel.dot(cam_right))
        w = abs(rel.dot(cam_up))
        f = rel.dot(cam_fwd)
        req_dist = max(req_dist, (u / (frame_fill * tan_hx)) - f, (w / (frame_fill * tan_hy)) - f)

    cam_loc = target + cam_back * req_dist
    cd = bpy.data.cameras.new("HeroCam")
    cd.lens = lens_mm
    cd.sensor_width = 36.0
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 1.0
    cd.clip_end = req_dist * 30.0
    co = bpy.data.objects.new("HeroCam", cd)
    bpy.context.collection.objects.link(co)
    co.location = cam_loc
    co.rotation_euler = cam_fwd.to_track_quat("-Z", "Y").to_euler()
    scene.camera = co

    R = req_dist
    lt = Vector((target.x, target.y, (max_v.z - min_v.z) * 0.30))
    kp = 2.55 * ((R * 1.15) ** 2)
    add_area_light("Key", lt + Vector((-0.65 * R, -0.65 * R, 0.88 * R)), lt, R * 0.78, kp, "#FFFBF4")
    add_area_light("Fill", lt + Vector((0.78 * R, -0.52 * R, 0.55 * R)), lt, R * 0.95, kp * 0.44, "#F4F8FF")
    add_area_light("Rim", lt + Vector((0.15 * R, 0.80 * R, 0.78 * R)), lt, R * 0.58, kp * 0.68, "#FFFFFF")


def render_boutique_showcase(scene: bpy.types.Scene, out_jpg: Path) -> None:
    clear_all()
    set_world(scene, "#F5F2ED", strength=0.52)

    # Studio tabletop surface
    floor_mat = make_matte_pla("Tabletop", "#EAE4DC", roughness=0.86, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=4000.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(floor_mat)

    # Curated BookTok & Pastel Matte PLA Filament Palette
    m_ivory     = make_matte_pla("Ivory",     "#F4EFE6")
    m_sage      = make_matte_pla("Sage",      "#8FA895")
    m_rose      = make_matte_pla("DustyRose", "#D98A96")
    m_plum      = make_matte_pla("Plum",      "#724E6E")
    m_navy      = make_matte_pla("NavyTeal",  "#3B5E72")
    m_cream     = make_matte_pla("CreamPage", "#F6EBD4")
    m_terra     = make_matte_pla("Terracotta","#CE765A")
    m_butter    = make_matte_pla("Butter",    "#F0D185")
    m_lavender  = make_matte_pla("Lavender",  "#A997C4")
    m_sky       = make_matte_pla("SkyBlue",   "#86B1C9")
    m_mint      = make_matte_pla("Mint",      "#92C4B1")
    m_blush     = make_matte_pla("Blush",     "#EAB4BD")
    m_charcoal  = make_matte_pla("DarkSlate", "#3C3F47")

    objs: list[bpy.types.Object] = []

    # Back Row (Y = +74): Stand the 2 Arched 3-Tier Bookshelves UPRIGHT + Classic & Sticker Books flanking!
    objs.append(import_and_place(STL_DIR / "13_Arched_3Tier_Mini_Bookshelf_With_Bow.stl", (-48.0, 74.0), m_ivory, (90, 0, 8)))
    objs.append(import_and_place(STL_DIR / "14_Arched_3Tier_Mini_Bookshelf_CleanArch.stl", ( 48.0, 74.0), m_sage,  (90, 0, -8)))

    #Back/Row 2A (Y = +32): Classic Hardcover Books, Modular Covers, Page Insert & Stacks
    objs.append(import_and_place(STL_DIR / "01_Book_Keychain_TopBail.stl",         (-130.0, 32.0), m_rose,     (0, 0, 6)))
    objs.append(import_and_place(STL_DIR / "02_Book_Keychain_SpineBail.stl",       (-104.0, 32.0), m_navy,     (0, 0, -4)))
    objs.append(import_and_place(STL_DIR / "18_Classic_Book_Keychain_SlimTopLoop_32x20x8mm.stl", (-78.0, 32.0), m_mint, (0, 0, 4)))
    objs.append(import_and_place(STL_DIR / "20_Classic_Book_Keychain_CenterPageLoop_32x20x8mm.stl", (-52.0, 32.0), m_ivory, (0, 0, 180)))
    objs.append(import_and_place(STL_DIR / "03_Plain_Mini_Book_ShelfSize.stl",     ( -26.0, 32.0), m_sage,     (0, 0, 5)))
    objs.append(import_and_place(STL_DIR / "05_Modular_Cover_3.5mm_Plain.stl",     (  -2.0, 33.0), m_terra,    (0, 0, 55)))
    objs.append(import_and_place(STL_DIR / "06_Modular_Cover_3.5mm_Romance.stl",   (  20.0, 33.0), m_rose,     (0, 0, 55)))
    objs.append(import_and_place(STL_DIR / "07_Modular_Cover_3.5mm_Fantasy.stl",   (  42.0, 33.0), m_lavender, (0, 0, 55)))
    objs.append(import_and_place(STL_DIR / "08_Modular_Cover_3.5mm_Dark.stl",      (  64.0, 33.0), m_charcoal, (0, 0, 55)))
    objs.append(import_and_place(STL_DIR / "09_Modular_Pages_Insert_3.5mm.stl",    (  86.0, 32.0), m_cream,    (0, 0, 0)))
    objs.append(import_and_place(STL_DIR / "10_Book_Stack_3Pile_BeadRod_3.5mm.stl",( 112.0, 32.0), m_plum,     (0, 0, -12)))
    objs.append(import_and_place(STL_DIR / "11_Book_Stack_2Pile_Ornament_Loop.stl",( 140.0, 32.0), m_sky,      (0, 0, 10)))

    # Row 3 (Y = -8): NEW Smooth Sticker-Wrap 1x0.65x0.2in Books (including Center-of-Pages Loop!) + Focal Beads
    objs.append(import_and_place(STL_DIR / "19_StickerWrap_Book_Keychain_CenterPageLoop_1x0.65x0.2in.stl",(-134.0, -8.0), m_ivory, (0, 0, 180)))
    objs.append(import_and_place(STL_DIR / "15_StickerWrap_Mini_Book_Plain_1x0.65x0.2in.stl",             (-113.0, -8.0), m_cream, (0, 0, 8)))
    objs.append(import_and_place(STL_DIR / "16_StickerWrap_Book_Keychain_SlimTopLoop_1x0.65x0.2in.stl",   ( -92.0, -8.0), m_blush, (0, 0, -5)))
    objs.append(import_and_place(STL_DIR / "17_StickerWrap_Book_Keychain_SlimSpineLoop_1x0.65x0.2in.stl", ( -71.0, -8.0), m_sky,   (0, 0, 6)))

    focal_row = [
        ("01_Focal_House_With_Chimney_3.5mm.stl",    -44.0, m_terra),
        ("02_Focal_House_Cottage_NoChimney_3.5mm.stl",-18.0, m_ivory),
        ("03_Focal_Star_Recessed_3.5mm.stl",            9.0, m_butter),
        ("04_Focal_Star_OpenCutout_3.5mm.stl",         36.0, m_butter),
        ("05_Focal_Smiley_Coin_3.5mm.stl",             61.0, m_butter),
        ("08_Focal_Heart_Vertical_3.5mm.stl",          86.0, m_rose),
        ("09_Focal_Heart_JauntyTilt_3.5mm.stl",       112.0, m_blush),
        ("10_Focal_Boho_Rainbow_3.5mm.stl",           138.0, m_terra),
    ]
    for fname, fx, fmat in focal_row:
        objs.append(import_and_place(BEAD_STL_DIR / fname, (fx, -8.0), fmat))

    # Row 4 (Front, Y = -44): Paw Print, Moon, Cubes, Stopper Finial & 5 Spacer Beads
    front_row = [
        (BEAD_STL_DIR / "11_Focal_Paw_Print_3.5mm.stl",        -108.0, m_lavender),
        (BEAD_STL_DIR / "12_Focal_Crescent_Moon_3.5mm.stl",     -82.0, m_butter),
        (BEAD_STL_DIR / "06_Focal_Rounded_Cube_Plain_3.5mm.stl",-58.0, m_ivory),
        (BEAD_STL_DIR / "07_Focal_Rounded_Cube_Letter_R_3.5mm.stl",-36.0, m_rose),
        (STL_DIR / "12_Stopper_Finial_Bead_3.5mm.stl",          -14.0, m_plum),
        (BEAD_STL_DIR / "13_Spacer_Round_Smooth_3.5mm.stl",       9.0, m_ivory),
        (BEAD_STL_DIR / "14_Spacer_Vertical_Fluted_3.5mm.stl",   33.0, m_mint),
        (BEAD_STL_DIR / "15_Spacer_Spiral_Swirl_3.5mm.stl",      57.0, m_sky),
        (BEAD_STL_DIR / "16_Spacer_Daisy_Gear_3.5mm.stl",        81.0, m_blush),
        (BEAD_STL_DIR / "17_Spacer_Smooth_Rondelle_3.5mm.stl",  105.0, m_sage),
    ]
    for fpath, fx, fmat in front_row:
        objs.append(import_and_place(fpath, (fx, -44.0), fmat))

    assert len(objs) == 36, f"Expected 36 objects in showcase, got {len(objs)}"
    frame_camera_on_objects(scene, objs, azimuth_deg=12.0, elevation_deg=35.0, frame_fill=0.86, lens_mm=52.0)

    scene.render.filepath = str(out_jpg)
    bpy.ops.render.render(write_still=True)


def render_sticker_books_closeup(scene: bpy.types.Scene, out_jpg: Path) -> None:
    """Renders the exact low front-edge camera angle of her photo showing the Center-of-Pages U-Loop!"""
    clear_all()
    set_world(scene, "#EAE6DF", strength=0.48)

    # Darker warm taupe-slate tabletop so white & pastel books have crisp contrast!
    floor_mat = make_matte_pla("TabletopDark", "#8B8379", roughness=0.72, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=2000.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.data.materials.append(floor_mat)

    m_white = make_matte_pla("PureWhite", "#F8F6F2")
    m_blush = make_matte_pla("S_Blush",   "#E6A5B0")
    m_sage  = make_matte_pla("S_Sage",    "#93B09C")

    objs: list[bpy.types.Object] = [
        # Center Hero: Pure White 1x0.65x0.2in book rotated 180 deg around Z so the top recessed page block
        # and Center-of-Pages U-Loop point straight toward the camera — matching her photo 1:1!
        import_and_place(STL_DIR / "19_StickerWrap_Book_Keychain_CenterPageLoop_1x0.65x0.2in.stl", (0.0, -4.0), m_white, (0, 0, 182)),
        # Left: Blush Pink Center-Page-Loop book angled so smooth ridge-free rounded spine + center U-loop both show!
        import_and_place(STL_DIR / "19_StickerWrap_Book_Keychain_CenterPageLoop_1x0.65x0.2in.stl", (-23.0, 4.0), m_blush, (0, 0, 145)),
        # Right: Plain Smooth Sticker-Wrap Book (no loop)
        import_and_place(STL_DIR / "15_StickerWrap_Mini_Book_Plain_1x0.65x0.2in.stl", (23.0, 4.0), m_sage, (0, 0, 20)),
    ]
    # Low 22-deg elevation looking straight into the recessed page cavity & floating middle U-loop!
    frame_camera_on_objects(scene, objs, azimuth_deg=8.0, elevation_deg=22.0, frame_fill=0.76, lens_mm=65.0)
    scene.render.filepath = str(out_jpg)
    bpy.ops.render.render(write_still=True)


def render_bambu_plate_overview(scene: bpy.types.Scene, out_jpg: Path) -> None:
    """Renders the exact 256x256mm Bambu Lab P2S Textured PEI build plate with all 36 STLs."""
    plate_layout = [
        (STL_DIR / "13_Arched_3Tier_Mini_Bookshelf_With_Bow.stl", 50.0, 161.0),
        (STL_DIR / "14_Arched_3Tier_Mini_Bookshelf_CleanArch.stl", 137.5, 161.0),
        (STL_DIR / "01_Book_Keychain_TopBail.stl", 193.0, 224.0),
        (STL_DIR / "02_Book_Keychain_SpineBail.stl", 216.5, 224.0),
        (STL_DIR / "18_Classic_Book_Keychain_SlimTopLoop_32x20x8mm.stl", 239.5, 224.0),
        (STL_DIR / "20_Classic_Book_Keychain_CenterPageLoop_32x20x8mm.stl", 193.0, 183.0),
        (STL_DIR / "03_Plain_Mini_Book_ShelfSize.stl", 216.5, 183.0),
        (STL_DIR / "09_Modular_Pages_Insert_3.5mm.stl", 239.5, 183.0),
        (STL_DIR / "05_Modular_Cover_3.5mm_Plain.stl", 193.0, 157.0),
        (STL_DIR / "06_Modular_Cover_3.5mm_Romance.stl", 216.5, 157.0),
        (STL_DIR / "07_Modular_Cover_3.5mm_Fantasy.stl", 239.5, 157.0),
        (STL_DIR / "08_Modular_Cover_3.5mm_Dark.stl", 193.0, 143.0),
        (STL_DIR / "15_StickerWrap_Mini_Book_Plain_1x0.65x0.2in.stl", 216.5, 136.0),
        (STL_DIR / "19_StickerWrap_Book_Keychain_CenterPageLoop_1x0.65x0.2in.stl", 239.5, 136.0),
        (STL_DIR / "10_Book_Stack_3Pile_BeadRod_3.5mm.stl", 201.0, 99.0),
        (STL_DIR / "11_Book_Stack_2Pile_Ornament_Loop.stl", 234.0, 99.0),
        (STL_DIR / "16_StickerWrap_Book_Keychain_SlimTopLoop_1x0.65x0.2in.stl", 201.0, 56.0),
        (STL_DIR / "17_StickerWrap_Book_Keychain_SlimSpineLoop_1x0.65x0.2in.stl", 234.0, 56.0),
        (BEAD_STL_DIR / "01_Focal_House_With_Chimney_3.5mm.stl", 20.0, 68.0),
        (BEAD_STL_DIR / "02_Focal_House_Cottage_NoChimney_3.5mm.stl", 45.5, 68.0),
        (BEAD_STL_DIR / "03_Focal_Star_Recessed_3.5mm.stl", 72.5, 68.0),
        (BEAD_STL_DIR / "04_Focal_Star_OpenCutout_3.5mm.stl", 100.0, 68.0),
        (BEAD_STL_DIR / "08_Focal_Heart_Vertical_3.5mm.stl", 125.5, 68.0),
        (BEAD_STL_DIR / "09_Focal_Heart_JauntyTilt_3.5mm.stl", 150.0, 68.0),
        (BEAD_STL_DIR / "11_Focal_Paw_Print_3.5mm.stl", 174.0, 68.0),
        (BEAD_STL_DIR / "05_Focal_Smiley_Coin_3.5mm.stl", 24.0, 41.0),
        (BEAD_STL_DIR / "10_Focal_Boho_Rainbow_3.5mm.stl", 48.0, 41.0),
        (BEAD_STL_DIR / "12_Focal_Crescent_Moon_3.5mm.stl", 72.5, 41.0),
        (BEAD_STL_DIR / "06_Focal_Rounded_Cube_Plain_3.5mm.stl", 95.0, 41.0),
        (BEAD_STL_DIR / "07_Focal_Rounded_Cube_Letter_R_3.5mm.stl", 114.0, 41.0),
        (STL_DIR / "12_Stopper_Finial_Bead_3.5mm.stl", 132.0, 41.0),
        (BEAD_STL_DIR / "13_Spacer_Round_Smooth_3.5mm.stl", 151.0, 41.0),
        (BEAD_STL_DIR / "14_Spacer_Vertical_Fluted_3.5mm.stl", 171.0, 41.0),
        (BEAD_STL_DIR / "15_Spacer_Spiral_Swirl_3.5mm.stl", 126.0, 20.0),
        (BEAD_STL_DIR / "16_Spacer_Daisy_Gear_3.5mm.stl", 148.0, 20.0),
        (BEAD_STL_DIR / "17_Spacer_Smooth_Rondelle_3.5mm.stl", 170.0, 20.0),
    ]

    clear_all()
    set_world(scene, "#EAECEF", strength=0.55)

    # Studio backdrop floor
    bg_floor = make_matte_pla("DeskBg", "#DFE3E8", roughness=0.88, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=4000.0, location=(128.0, 128.0, -2.2))
    bpy.context.active_object.data.materials.append(bg_floor)

    # 256x256mm Textured Charcoal PEI Spring-Steel Build Plate centered at (128, 128, -1..0)
    pei_mat = make_matte_pla("TexturedPEI", "#282B30", roughness=0.52, metallic=0.32)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(128.0, 128.0, -0.9))
    plate = bpy.context.active_object
    plate.scale = (256.0, 256.0, 1.8)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    plate.data.materials.append(pei_mat)

    # Front Bambu PEI grip tab
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(128.0, -5.0, -0.9))
    tab = bpy.context.active_object
    tab.scale = (68.0, 10.0, 1.8)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    tab.data.materials.append(pei_mat)

    m_book_shelf = make_matte_pla("PlateIvory", "#F3EDE2")
    m_book_part  = make_matte_pla("PlateRose",  "#DF949F")
    m_focal_bead = make_matte_pla("PlateMint",  "#9AC8B7")
    m_spacer     = make_matte_pla("PlateGold",  "#EECFA0")

    objs: list[bpy.types.Object] = [plate, tab]
    for idx, (stl_path, tx, ty) in enumerate(plate_layout):
        mat = (
            m_book_shelf if idx < 2
            else m_book_part if idx < 18
            else m_focal_bead if idx < 30
            else m_spacer
        )
        objs.append(import_and_place(stl_path, (tx, ty), mat))

    frame_camera_on_objects(scene, objs, azimuth_deg=18.0, elevation_deg=48.0, frame_fill=0.86, lens_mm=50.0)
    scene.render.filepath = str(out_jpg)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    dev = configure_cycles(scene)
    print(f"[MW_71 BLENDER] Cycles device: {dev}")

    # Clean up old 30-STL filenames
    for old_f in (
        "MW71_All_30_STLs_Studio_Showcase.jpg",
        "MW71_Bambu_P2S_BuildPlate_All_30_STLs.jpg",
        "MW71_All_34_STLs_Studio_Showcase.jpg",
        "MW71_Bambu_P2S_BuildPlate_All_34_STLs.jpg",
    ):
        p_old = OUT_DIR / old_f
        if p_old.exists():
            p_old.unlink()

    hero_jpg = OUT_DIR / "MW71_All_36_STLs_Studio_Showcase.jpg"
    plate_jpg = OUT_DIR / "MW71_Bambu_P2S_BuildPlate_All_36_STLs.jpg"
    closeup_jpg = OUT_DIR / "MW71_StickerWrap_CenterPageLoop_Closeup_Render.jpg"

    render_boutique_showcase(scene, hero_jpg)
    print(f"[OK] Rendered hero showcase -> {hero_jpg} ({time.perf_counter() - t0:.1f}s)")

    t1 = time.perf_counter()
    render_bambu_plate_overview(scene, plate_jpg)
    print(f"[OK] Rendered Bambu 256x256 build plate -> {plate_jpg} ({time.perf_counter() - t1:.1f}s)")

    t2 = time.perf_counter()
    render_sticker_books_closeup(scene, closeup_jpg)
    print(f"[OK] Rendered StickerWrap close-up -> {closeup_jpg} ({time.perf_counter() - t2:.1f}s)")


if __name__ == "__main__":
    main()
