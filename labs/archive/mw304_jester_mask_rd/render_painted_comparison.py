#!/usr/bin/env python3
"""
Honest 3D Painted Preview & Side-by-Side Reference Comparison (`render_painted_comparison.py`)
==============================================================================================
Generates a razor-sharp 2048x2048 curved-surface paint texture aligned 1:1 with the EXACT
engraved paint-guide V-grooves of `R03` (zero triangle-edge sawtooth!), UV-maps the actual
watertight `R03` STL inside Blender Cycles OPTIX with realistic satin porcelain white, vivid
Jester purple, matte black ink, and dark inner cosplay mesh, and composes a clean side-by-side
comparison directly next to the original *The Freak Circus* Jester character art!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import cosplaydad  # noqa: F401
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Polygon as ShpPoly
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_jester_mask as b  # noqa: E402

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet
from cosplaydad.config import find_blender_exe, find_drive_root

DRIVE_ROOT = find_drive_root()
LAB_OUT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Jester_Mask"
REF_ORIG = LAB_OUT_DIR / "concepts" / "ref_01_original_jester.jpg"

# Canonical (s, sz) UV domain covering entire front mask face
S_MIN, S_MAX = -125.0, +125.0
Z_MIN, Z_MAX = -115.0, +135.0


def build_highres_paint_texture(out_png: Path, tex_size: int = 2048) -> Path:
    """
    Renders a crisp 2048x2048 anti-aliased paint albedo map in exact `(s, sz)` surface space
    matching every engraved paint-guide V-groove of `build_jester_mask.py` 1:1!
    """
    # Supersample 2x then LANCZOS downscale for razor-crisp anti-aliased edges!
    W = tex_size * 2
    H = tex_size * 2
    # Base satin porcelain white
    im = Image.new("RGB", (W, H), (242, 242, 248))
    draw = ImageDraw.Draw(im)

    def _to_px(coords):
        arr = np.asarray(coords, dtype=np.float64)
        u = (arr[:, 0] - S_MIN) / (S_MAX - S_MIN) * (W - 1)
        v = (Z_MAX - arr[:, 1]) / (Z_MAX - Z_MIN) * (H - 1)
        return [(float(x), float(y)) for x, y in zip(u, v)]

    def _paint(geom, rgb):
        if geom.is_empty:
            return
        polys = [geom] if isinstance(geom, ShpPoly) else list(geom.geoms)
        for p in polys:
            if p.is_empty:
                continue
            draw.polygon(_to_px(p.exterior.coords), fill=rgb)
            for hole in p.interiors:
                draw.polygon(_to_px(hole.coords), fill=(242, 242, 248))

    # Vivid royal Jester purple matching Image 1 (#761FA8)
    PURPLE = (122, 32, 174)
    BLACK = (16, 15, 22)

    # Pull EXACT live geometries directly from build_jester_mask.py (zero drift!)
    g = b.get_jester_paint_geometries()
    ink_union, _ = b.get_grin_ink_bands()

    for poly in (g["diamond"], g["upper_spike"], g["lower_w"], *g["chin_stripes"]):
        _paint(poly, PURPLE)

    _paint(ink_union, BLACK)

    im_out = im.resize((tex_size, tex_size), Image.Resampling.LANCZOS)
    im_out.save(out_png)
    return out_png


def compute_uv_and_back_mask(stl_path: Path, uv_npy: Path, mat_npy: Path) -> None:
    """
    Computes exact per-loop UV coordinates `(u, v)` matching our `(s, sz)` texture for every front
    face, and assigns material `0` (painted UV texture) to front shell faces vs `1` (pure satin
    white PLA) to horns/rear wall and `2` (matte black) to deep mouth louver slit interiors!
    """
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    verts = np.asarray(tm.vertices, dtype=np.float64)
    faces = np.asarray(tm.faces, dtype=np.int64)

    # Compute exact (s, sz) -> (u, v) per vertex using build_jester_mask.rx_at_sz!
    vx, vy, vz = verts[:, 0], verts[:, 1], verts[:, 2]
    vsz = vz - b.Z_MID
    rx = b.rx_at_sz(vsz)
    theta = np.arcsin(np.clip(vx / np.maximum(rx, 1e-6), -0.998, 0.998))
    vs = theta * b.R_ARC_REF

    u_vert = np.clip((vs - S_MIN) / (S_MAX - S_MIN), 0.0, 1.0)
    # Blender UV origin is bottom-left (v=0 at bottom Z_MIN, v=1 at top Z_MAX!)
    v_vert = np.clip((vsz - Z_MIN) / (Z_MAX - Z_MIN), 0.0, 1.0)
    uv_vert = np.column_stack([u_vert, v_vert]).astype(np.float32)

    # Per-face classification: 0 = front UV painted, 1 = pure white horn/back, 2 = black louver/eye wall
    cent = tm.triangles_center
    cx, cy, cz = cent[:, 0], cent[:, 1], cent[:, 2]
    csz = cz - b.Z_MID
    crx = b.rx_at_sz(csz)
    cs = np.arcsin(np.clip(cx / np.maximum(crx, 1e-6), -0.998, 0.998)) * b.R_ARC_REF
    P_mid = b.eval_mid_surface(cs, csz)

    # Front shell faces (excluding upper horns z > 152 and rear back wall y > P_mid_y + 0.5)
    is_front = (cy < P_mid[:, 1] + 0.5) & (cz < 152.0) & (cz > -43.0)
    mat_ids = np.ones(len(faces), dtype=np.int32)  # default 1 = clean white porcelain
    mat_ids[is_front] = 0                          # 0 = UV-mapped front paint texture

    # Paint deep interior walls of eye cutouts & louvered mouth slits matte black (2)
    from shapely import contains_xy
    p_grin = b.build_grin_envelope_poly()
    s_eR, z_eR = b.jester_eye_cutout_loop(-1)
    s_eL, z_eL = b.jester_eye_cutout_loop(+1)
    p_eyes_rim = unary_union([
        ShpPoly(np.column_stack([s_eR, z_eR])).buffer(+1.5),
        ShpPoly(np.column_stack([s_eL, z_eL])).buffer(+1.5),
    ])
    in_slit_wall = contains_xy(p_grin.buffer(+1.2), cs, csz) & (cy > P_mid[:, 1] - 1.35) & (cy < P_mid[:, 1] + 2.8)
    in_eye_wall = contains_xy(p_eyes_rim, cs, csz) & (cy < P_mid[:, 1] + 2.8) & (cy > P_mid[:, 1] - 2.2)
    mat_ids[in_slit_wall | in_eye_wall] = 2

    # Expand UVs to per-loop (F*3, 2)
    loop_uvs = uv_vert[faces.ravel()]
    np.save(uv_npy, loop_uvs)
    np.save(mat_npy, mat_ids)


BLENDER_PAINTED_SCRIPT = r'''
import json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv
cfg = json.loads(Path(argv[argv.index("--") + 1]).read_text(encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.render.resolution_x = 800
scene.render.resolution_y = 960
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = 0.25

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.refresh_devices()
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        devs = [d for d in prefs.devices if d.type == backend]
        if devs:
            for d in prefs.devices:
                d.use = (d.type == backend)
            scene.cycles.device = "GPU"
            break
    except Exception:
        pass

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.032, 0.026, 0.048, 1.0)
bg.inputs[1].default_value = 0.65

# Material 0: UV-mapped Porcelain Paint Texture
mat_uv = bpy.data.materials.new("PaintedPorcelainUV")
mat_uv.use_nodes = True
nt = mat_uv.node_tree
bsdf = nt.nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value = 0.30
if "Coat Weight" in bsdf.inputs:
    bsdf.inputs["Coat Weight"].default_value = 0.22
if "Specular IOR Level" in bsdf.inputs:
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
tex_node = nt.nodes.new("ShaderNodeTexImage")
tex_node.image = bpy.data.images.load(cfg["tex_png"])
tex_node.extension = "EXTEND"
nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

# Material 1: Matching Satin Porcelain White (Horns & Inner Back)
mat_white = bpy.data.materials.new("PorcelainWhite")
mat_white.use_nodes = True
bw = mat_white.node_tree.nodes.get("Principled BSDF")
bw.inputs["Base Color"].default_value = (0.90, 0.90, 0.94, 1.0)
bw.inputs["Roughness"].default_value = 0.30
if "Coat Weight" in bw.inputs:
    bw.inputs["Coat Weight"].default_value = 0.22

# Material 2: Matte Black Inner Slit / Eye Wall Ink
mat_black = bpy.data.materials.new("MatteBlackInk")
mat_black.use_nodes = True
bb = mat_black.node_tree.nodes.get("Principled BSDF")
bb.inputs["Base Color"].default_value = (0.012, 0.011, 0.016, 1.0)
bb.inputs["Roughness"].default_value = 0.55

# Material 3: Inner Black Cosplay Mesh Backing
mat_mesh = bpy.data.materials.new("BlackEyeMesh")
mat_mesh.use_nodes = True
bm = mat_mesh.node_tree.nodes.get("Principled BSDF")
bm.inputs["Base Color"].default_value = (0.008, 0.008, 0.012, 1.0)
bm.inputs["Roughness"].default_value = 0.85

bpy.ops.wm.stl_import(filepath=cfg["stl_path"])
obj = bpy.context.active_object
obj.name = "JesterMask"
mesh = obj.data
mesh.materials.clear()
mesh.materials.append(mat_uv)
mesh.materials.append(mat_white)
mesh.materials.append(mat_black)

uv_layer = mesh.uv_layers.new(name="UVMap")
loop_uvs = np.load(cfg["uv_npy"]).reshape(-1)
uv_layer.data.foreach_set("uv", loop_uvs.tolist())

mat_ids = np.load(cfg["mat_npy"])
mesh.polygons.foreach_set("material_index", mat_ids.astype(np.int32).tolist())
for p in mesh.polygons:
    p.use_smooth = True

mod = obj.modifiers.new("CrispGrooves", "EDGE_SPLIT")
mod.split_angle = math.radians(32.0)
mod.use_edge_angle = True

# Dark inner cosplay mesh sphere tucked strictly inside inner eye/mouth cavity (never peeks past cheeks!)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=58.0, location=(0.0, 34.0, 62.0))
inner_bg = bpy.context.active_object
inner_bg.scale = (0.94, 0.78, 1.15)
inner_bg.data.materials.clear()
inner_bg.data.materials.append(mat_mesh)

def add_light(name, loc, rot_deg, energy, size, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return lo

# Crisp clean bright studio porcelain lighting + subtle purple theatrical rim!
add_light("Key",   (-280, -450, 290), (62, 0, -32), 620000, 280, (1.0, 0.99, 0.99))
add_light("Fill",  ( 320, -410, 140), (76, 0,  38), 320000, 320, (0.95, 0.96, 1.0))
add_light("Top",   (   0, -180, 440), (22, 0,   0), 220000, 260, (1.0, 0.99, 1.0))
add_light("RimL",  (-240,  220, 260), (112, 0, -135), 210000, 220, (0.76, 0.50, 1.0))
add_light("RimR",  ( 240,  220, 260), (112, 0,  135), 210000, 220, (0.76, 0.50, 1.0))

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def render_view(out_path, loc, target, lens=72.0):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_data.type = "PERSP"
    cam_data.lens = lens
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)

# Clean generous margin above horn tips (+268) and below chin (-28) -> center Z = 118!
target = (0.0, 0.0, 118.0)
render_view(cfg["out_front"],  (   0.0, -690.0, 118.0), target, lens=72.0)
render_view(cfg["out_hero34"], (-345.0, -575.0, 150.0), target, lens=70.0)
print("PAINTED_RENDER_DONE")
'''


def main(round_tag: str = "R03") -> None:
    base = LAB_OUT_DIR / round_tag
    stl_path = base / "anatomical_stl" / "Jester_Mask_Integrated_Anat.stl"
    out_dir = base / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/3] Building 2048x2048 anti-aliased groove-aligned paint map for {stl_path.name}...")
    tex_png = out_dir / f"JesterMask_{round_tag}_PaintTexture_2K.png"
    build_highres_paint_texture(tex_png, tex_size=2048)

    print("[2/3] Rendering painted real 3D mask (Front + 3/4 Hero) in Blender Cycles OPTIX...")
    front_png = out_dir / f"JesterMask_{round_tag}_Painted_Front.png"
    hero34_png = out_dir / f"JesterMask_{round_tag}_Painted_34Hero.png"

    with tempfile.TemporaryDirectory() as td:
        uv_p = Path(td) / "uvs.npy"
        mat_p = Path(td) / "mats.npy"
        compute_uv_and_back_mask(stl_path, uv_p, mat_p)

        cfg_p = Path(td) / "cfg.json"
        scr_p = Path(td) / "render.py"
        cfg_p.write_text(json.dumps({
            "stl_path": str(stl_path),
            "tex_png": str(tex_png),
            "uv_npy": str(uv_p),
            "mat_npy": str(mat_p),
            "out_front": str(front_png),
            "out_hero34": str(hero34_png),
        }), encoding="utf-8")
        scr_p.write_text(BLENDER_PAINTED_SCRIPT, encoding="utf-8")

        with acquire_blender_gpu_lock():
            proc = subprocess.run(
                [str(find_blender_exe()), "--background", "--python", str(scr_p), "--", str(cfg_p)],
                capture_output=True,
                text=True,
                check=False,
            )
        if proc.returncode != 0 or "PAINTED_RENDER_DONE" not in proc.stdout:
            print(proc.stdout[-2000:])
            print(proc.stderr[-2000:])
            raise RuntimeError("Painted Blender render failed!")

    print("[3/3] Composing razor-clean Side-by-Side Comparison with Original Reference...")
    ref_im = Image.open(REF_ORIG).convert("RGB")
    rw, rh = ref_im.size
    # Clean crop matching exact 5:6 portrait framing around Jester's horns & face!
    ref_crop = ref_im.crop((int(rw * 0.14), int(rh * 0.105), int(rw * 0.86), int(rh * 0.495)))
    ref_crop_path = out_dir / "ref_01_jester_portrait_crop.png"
    ref_crop.save(ref_crop_path)

    side_by_side_path = out_dir / f"JesterMask_{round_tag}_Painted_SideBySide.png"
    compose_grid_sheet(
        [
            ("ORIGINAL REFERENCE (THE FREAK CIRCUS)", ref_crop_path, (230, 175, 255)),
            (f"OUR {round_tag} 3D CAD — FRONT (PAINTED ALONG GROOVES)", front_png, (145, 240, 190)),
            (f"OUR {round_tag} 3D CAD — 3/4 HERO (REAL 3D PRINT GEOMETRY)", hero34_png, (165, 215, 255)),
        ],
        out_path=side_by_side_path,
        cols=3,
        tile_size=(700, 840),
        title=f"Jester Mask ({round_tag}) — Original Character Art vs. Our Parametric 3D CAD (Painted Preview)",
        subtitle=f"Real {round_tag} Watertight STL Rendered in Blender Cycles with Paint Strictly Inside the Engraved Paint-Guide Grooves",
    )
    print(f"[DONE] Saved side-by-side comparison -> {side_by_side_path}")


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "R03"
    main(tag)
