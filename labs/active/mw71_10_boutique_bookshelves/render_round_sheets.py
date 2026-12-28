#!/usr/bin/env python3
"""
Honest GPU-Locked Blender 5.2 Cycles Renderer for MW_71 10 Boutique Bookshelves
===============================================================================
For each bookshelf in a round (`R1`..`R4`), renders THREE standing-upright views
matching our 3 AI target angles (rotating the print-bed flat STL upright by +90 deg X!):
  1. `cad_front_0deg.png`    — Dead-on orthographic Front 0 deg (matte neutral studio clay)
  2. `cad_34_hero.png`       — Front-Left 3/4 Hero studio clay (exposes depth, moldings & hair-lips!)
  3. `cad_34_with_books.png` — Front-Left 3/4 populated with REAL MW_71 #22 Plain Paged Mini Books!

Then composes:
  - Per-shelf 6-panel Target-vs-CAD comparison card (`<name>_<round>_review.jpg`)
  - Two 5-row master overview review sheets (`<round>_review_01_to_05.jpg`, `<round>_review_06_to_10.jpg`)
  - Computes objective Silhouette IoU (`cad_front_0deg` vs `01_front_0deg` target) for every shelf!
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

DRIVE_ROOT = find_drive_root()
VAULT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "MW_71_10_Boutique_Bookshelves"
TARGET_DIR = VAULT_DIR / "02_targets"
BOOK22_STL = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
    / "05_Final_STL_Under500k"
    / "22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl"
)


BLENDER_SCRIPT = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

man_path = Path(sys.argv[sys.argv.index("--") + 1])
data = json.loads(man_path.read_text(encoding="utf-8"))
out_dir = Path(data["out_dir"])
book_stl = data["book_stl"]
MM = 0.001

def srgb_lin(hx):
    h = hx.lstrip("#")
    cs = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in cs)

def make_mat(name, hx, rough=0.46):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*srgb_lin(hx), 1.0)
    bs.inputs["Roughness"].default_value = rough
    return m

def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.image_settings.file_format = "PNG"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt; prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices: d.use = (d.type == dt)
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 720
    sc.render.resolution_y = 720
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -0.22

    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*srgb_lin("#181B20"), 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.42

    # Honest mid-grey raking 3-point clay lighting (exposes every bevel, flute, scroll & masonry groove!)
    for nm, loc, en, sz in [
        ("Key", (-0.36, -0.26, 0.30), 14.5, 0.24),
        ("Fill", (0.34, -0.24, 0.14), 4.2, 0.34),
        ("Rim", (0.08, 0.32, 0.28), 8.5, 0.26),
    ]:
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = en; ld.size = sz
        lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector((0.0, 0.0, 0.085)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

BOOK_COLORS = ["#8C3B48", "#355748", "#354B6B", "#C88A7C", "#9E7843", "#5D4B6E", "#4A7078", "#B35D4C"]

for entry in data["shelves"]:
    name = entry["name"]
    stl_p = entry["stl_path"]
    poses = entry.get("sample_book_poses", [])

    setup_scene()
    sc = bpy.context.scene
    mat_clay = make_mat("StudioClay", "#90979F", 0.48)

    # Import bookshelf STL (Print-bed space: X=width, Y=height_up, Z=back->front)
    # Stand UPRIGHT for review: rotate +90 deg X -> (X, Y, Z) becomes (X, -Z, Y)!
    # So front (+Z_bed) now faces -Y_world (toward camera!), and height (+Y_bed) now points +Z_world!
    bpy.ops.wm.stl_import(filepath=stl_p)
    ob = bpy.context.active_object
    ob.scale = (MM, MM, MM)
    ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(34))
    ob.data.materials.append(mat_clay)

    # Compute upright world bounds
    vs = [v.co for v in ob.data.vertices]
    xmin, xmax = min(v.x for v in vs), max(v.x for v in vs)
    ymin, ymax = min(v.y for v in vs), max(v.y for v in vs)
    zmin, zmax = min(v.z for v in vs), max(v.z for v in vs)
    cx, cy, cz = 0.5*(xmin+xmax), 0.5*(ymin+ymax), 0.5*(zmin+zmax)
    span = max(xmax - xmin, zmax - zmin)

    # 1. Dead-on 0 deg Orthographic Front Clay!
    cd = bpy.data.cameras.new("OrthoC")
    cd.type = "ORTHO"
    cd.ortho_scale = span * 1.18
    cd.clip_start = 0.005
    co = bpy.data.objects.new("OrthoC", cd); sc.collection.objects.link(co)
    co.location = Vector((cx, ymin - 0.55, cz))
    co.rotation_euler = (Vector((cx, cy, cz)) - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sc.render.filepath = str(out_dir / f"{name}_front_0deg.png")
    bpy.ops.render.render(write_still=True)

    # Add subtle dark studio tabletop for 3/4 Hero & Book-Loaded renders
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(cx, cy, zmin - 0.0002))
    fl = bpy.context.active_object
    fl.data.materials.append(make_mat("Floor", "#1D2026", 0.72))

    # 2. Front-Left 3/4 Hero Studio Clay!
    cd2 = bpy.data.cameras.new("PerspC"); cd2.lens = 58; cd2.clip_start = 0.005
    co2 = bpy.data.objects.new("PerspC", cd2); sc.collection.objects.link(co2)
    dist = span * 2.45
    az = math.radians(-30.0)
    el = math.radians(14.0)
    co2.location = Vector((cx + dist * math.sin(az) * math.cos(el),
                           cy - dist * math.cos(az) * math.cos(el),
                           cz + dist * math.sin(el)))
    co2.rotation_euler = (Vector((cx, cy, cz)) - co2.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co2
    sc.render.filepath = str(out_dir / f"{name}_34_hero.png")
    bpy.ops.render.render(write_still=True)

    # 3. Front-Left 3/4 Loaded with REAL MW_71 #22 Plain Mini Books!
    # Load #22 book once and instance cleanly across `sample_book_poses`
    # Book #22 raw STL coords: X=[0,16.51] (depth spine->fore), Y=[0,25.40] (height), Z=[0,5.08] (thickness)
    # To stand upright on shelf with spine facing FRONT (-Y_world) and pages facing back (+Y_world):
    #   Map book_X (0..16.51, spine at 0) -> world +Y (0 at front -> 16.51 toward back, OR spine out at -Y!)
    #   Map book_Y (0..25.40 height)     -> world +Z
    #   Map book_Z (0..5.08 thick)       -> world X (centered)
    if poses and Path(book_stl).exists():
        bpy.ops.wm.stl_import(filepath=book_stl)
        b_proto = bpy.context.active_object
        b_proto.scale = (MM, MM, MM)
        bpy.ops.object.transform_apply(scale=True)
        # Re-orient book prototype vertices into standing book coordinates:
        # local_x = (z - 2.54mm), local_y = -(x - 16.51mm) [so spine x=0 faces -Y front, fore-edge x=16.51 at y=0 back!], local_z = y
        for v in b_proto.data.vertices:
            ox, oy, oz = v.co.x, v.co.y, v.co.z
            v.co.x = oz - 0.00254
            v.co.y = ox - 0.01651   # fore-edge (ox=16.51) at y=0 (back), spine (ox=0) at y=-0.01651 (front)!
            v.co.z = oy
        b_proto.data.update()
        b_mats = [make_mat(f"BM_{i}", hx, 0.42) for i, hx in enumerate(BOOK_COLORS)]
        b_mesh = b_proto.data
        bpy.data.objects.remove(b_proto, do_unlink=True)

        for idx, (bx, by, bz) in enumerate(poses):
            # Convert print-bed pose (bx, by=height, bz=back_z) to standing world coords (bx, -bz, by):
            # In standing world: back of bay is at y = -bz*MM, front of book sits toward -Y!
            bo = bpy.data.objects.new(f"Book_{idx}", b_mesh.copy())
            bo.data.materials.append(b_mats[idx % len(b_mats)])
            bo.location = Vector((bx * MM, -bz * MM, by * MM))
            sc.collection.objects.link(bo)

    sc.render.filepath = str(out_dir / f"{name}_34_books.png")
    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {name}")
"""


def compute_silhouette_iou(cad_png: Path, target_jpg: Path) -> float:
    """Compute foreground silhouette IoU between CAD front 0-deg render and AI target front 0-deg."""
    def _mask(p: Path) -> np.ndarray:
        im = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
        # Background is dark slate (~#181B20 -> gray ~28); clay object is bright (> 55)
        bg = float(np.median(np.concatenate([im[:12, :].ravel(), im[-12:, :].ravel(), im[:, :12].ravel(), im[:, -12:].ravel()])))
        m = (im > bg + 22).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        ys, xs = np.where(m > 0)
        if len(xs) < 50:
            return np.zeros((256, 256), dtype=bool)
        crop = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        # Pad into aspect-preserving square then resize to 256x256
        h, w = crop.shape
        side = max(h, w)
        sq = np.zeros((side, side), dtype=np.uint8)
        sq[(side - h) // 2 : (side - h) // 2 + h, (side - w) // 2 : (side - w) // 2 + w] = crop
        return cv2.resize(sq, (256, 256), interpolation=cv2.INTER_NEAREST) > 0

    m1 = _mask(cad_png)
    m2 = _mask(target_jpg)
    inter = np.logical_and(m1, m2).sum()
    union = np.logical_or(m1, m2).sum()
    return round(float(inter) / max(float(union), 1.0), 4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1")
    ap.add_argument("--only", nargs="*", default=[])
    args = ap.parse_args()

    rdir = VAULT_DIR / "03_rounds" / args.round
    man_p = rdir / "round_manifest.json"
    manifest = json.loads(man_p.read_text(encoding="utf-8"))

    render_dir = rdir / "renders"
    render_dir.mkdir(parents=True, exist_ok=True)

    shelves_to_render = []
    for name, info in sorted(manifest.items()):
        if args.only and not any(name.startswith(p) for p in args.only):
            continue
        shelves_to_render.append({
            "name": name,
            "stl_path": info["stl_path"],
            "sample_book_poses": info.get("sample_book_poses", []),
        })

    with tempfile.TemporaryDirectory(prefix="mw71_shelf_ren_") as td:
        td_p = Path(td)
        bl_man = td_p / "bl_manifest.json"
        bl_man.write_text(json.dumps({
            "out_dir": str(render_dir),
            "book_stl": str(BOOK22_STL),
            "shelves": shelves_to_render,
        }), encoding="utf-8")
        bl_py = td_p / "render_all.py"
        bl_py.write_text(BLENDER_SCRIPT, encoding="utf-8")

        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    str(find_blender_exe()),
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(bl_py),
                    "--",
                    str(bl_man),
                ],
                capture_output=True,
                text=True,
                timeout=360,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender failed (rc={res.returncode}):\n{res.stderr[-2500:]}")

    # Compute Silhouette IoU + build 5-panel per-shelf comparison strips + 2 master 5-row review sheets!
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
        font_sm = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 18)
    except Exception:
        font = font_sm = ImageFont.load_default()

    all_names = sorted(manifest.keys())
    for name in all_names:
        cf = render_dir / f"{name}_front_0deg.png"
        tf = TARGET_DIR / name / "01_front_0deg.jpg"
        if cf.exists() and tf.exists():
            iou = compute_silhouette_iou(cf, tf)
            manifest[name]["front_silhouette_iou"] = iou
            print(
                f"[CV] {name:30s} | front_IoU={iou:.3f} | oh={manifest[name]['overhang_pct']:.1f}% | "
                f"MW71#22={manifest[name]['book_fit']['capacity_mw71_22']}"
            )
    man_p.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Build 2 crisp 5-row review sheets: [Target Front | CAD Front 0deg | Target 3/4 | CAD 3/4 | CAD w/ Real MW_71 Books]
    def make_review_sheet(subset: list[str], out_jpg: Path) -> None:
        cell = 360
        hdr = 34
        W = 5 * cell
        H = len(subset) * (cell + hdr)
        sheet = Image.new("RGB", (W, H), (16, 19, 25))
        d = ImageDraw.Draw(sheet)
        for ri, name in enumerate(subset):
            info = manifest[name]
            y0 = ri * (cell + hdr)
            iou = info.get("front_silhouette_iou", 0.0)
            sz = info["size_mm"]
            bf = info["book_fit"]
            hdr_txt = (
                f"{name} ({args.round})  |  IoU={iou:.2f}  |  {sz[0]:.0f}x{sz[1]:.0f}x{sz[2]:.0f}mm  |  "
                f"OH={info['overhang_pct']:.1f}%  |  Fits {bf['capacity_mw71_22']} #22 books ({bf['capacity_mw71_03']} #03)"
            )
            d.rectangle([0, y0, W, y0 + hdr], fill=(24, 30, 42))
            d.text((10, y0 + 6), hdr_txt, fill=(85, 225, 245), font=font)
            panels = [
                ("TARGET FRONT", TARGET_DIR / name / "01_front_0deg.jpg"),
                (f"CAD {args.round} FRONT", render_dir / f"{name}_front_0deg.png"),
                ("TARGET 3/4", TARGET_DIR / name / "02_three_quarter_hero.jpg"),
                (f"CAD {args.round} 3/4", render_dir / f"{name}_34_hero.png"),
                (f"CAD {args.round} + MW71 BOOKS", render_dir / f"{name}_34_books.png"),
            ]
            for ci, (lbl, p) in enumerate(panels):
                if p.exists():
                    im = Image.open(p).convert("RGB").resize((cell - 6, cell - 6), Image.LANCZOS)
                    sheet.paste(im, (ci * cell + 3, y0 + hdr + 3))
                    d.rectangle([ci * cell + 6, y0 + hdr + 6, ci * cell + 235, y0 + hdr + 28], fill=(15, 18, 24))
                    d.text((ci * cell + 10, y0 + hdr + 8), lbl, fill=(240, 244, 248), font=font_sm)
        sheet.save(out_jpg, quality=92)
        print("Saved review sheet:", out_jpg)

    make_review_sheet(all_names[:5], rdir / f"{args.round}_review_01_to_05.jpg")
    make_review_sheet(all_names[5:], rdir / f"{args.round}_review_06_to_10.jpg")


if __name__ == "__main__":
    main()
