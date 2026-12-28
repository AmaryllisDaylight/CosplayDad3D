#!/usr/bin/env python3
"""
AutoLab Round Driver for 04 — Birdcage Conservatory Miniature Bookshelf
========================================================================
Runs the complete honest AutoLab evaluation pipeline for one round:
  1. Calls `build_birdcage_shelf.py` (0 Tripo credits, 100% parametric CAD)
  2. Renders honest matte-clay Blender 5.2 Cycles suite under `acquire_blender_gpu_lock()`:
       - `00_ortho_clay.png`     (dead-on 0° orthographic front clay — exact CV silhouette/interior input)
       - `01_hero_34_fl.png`     (front-left 3/4 matte clay — checks dome volume, shelves, lips, ivy!)
       - `02_hero_34_fr.png`     (front-right 3/4 matte clay — checks spandrel rose & right vine!)
       - `03_grazing_dome.png`   (close-up raking crop of birdcage dome ribs, cresting, finial & ring!)
       - `04_34_with_books.png`  (loaded with REAL MW_71 #22 AND #03 mini books — proves fit!)
       - `*_audit_2x2.jpg`       (standardized 2x2 AutoLab blind-judging audit sheet!)
  3. Runs `AutoLabSession.evaluate_round(...)`:
       - `audit_prop_stl` + `audit_surface_spikes` (`0/0/0/1` watertight + cliff spike check)
       - `audit_dfam_part` on the ACTUAL flat-back-down `*_bed.stl`
       - `compare_stl_to_concept` (`allow_mirror_x=False`!) vs FreshRender master
       - `compare_interior_relief` vs FreshRender master
       - `route_next_bottleneck`
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.config import find_blender_exe, find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE_ROOT = find_drive_root()
CONCEPT_FRESH = (
    DRIVE_ROOT
    / "05_Concept_Vault_And_Lookbooks"
    / "MW_71_4_Fancy_Custom_Bookshelves"
    / "02_Fresh_Renders"
    / "04_Birdcage_Conservatory_Bookshelf_FreshRender.jpg"
)
CONCEPT_CLEANED = (
    DRIVE_ROOT
    / "05_Concept_Vault_And_Lookbooks"
    / "MW_71_4_Fancy_Custom_Bookshelves"
    / "01_Cleaned_Photos"
    / "04_Birdcage_Conservatory_Bookshelf_CleanedPhoto.png"
)
SESSION_DIR = (
    DRIVE_ROOT
    / "05_Concept_Vault_And_Lookbooks"
    / "MW_71_4_Fancy_Custom_Bookshelves"
    / "04_Birdcage_AutoLab"
)
BOOK22_STL = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
    / "05_Final_STL_Under500k"
    / "22_StickerWrap_Mini_Book_Plain_Paged_1x0.65x0.2in.stl"
)
BOOK03_STL = (
    DRIVE_ROOT
    / "04_MakerWorld_Models"
    / "MW_71_Parametric_Mini_Book_Keychain_And_Shelf_Suite"
    / "05_Final_STL_Under500k"
    / "03_Plain_Mini_Book_ShelfSize.stl"
)

BLENDER_RENDER_PY = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

man = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
out_dir = Path(man["out_dir"])
upright_stl = man["upright_stl"]
book22_stl = man["book22_stl"]
book03_stl = man["book03_stl"]
poses_22 = man["poses_22"]
poses_03 = man["poses_03"]
samples = int(man["samples"])
stem = man["stem"]
MM = 0.001

def srgb_lin(hx):
    h = hx.lstrip("#")
    cs = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in cs)

def make_mat(name, hx, rough=0.52):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*srgb_lin(hx), 1.0)
    bs.inputs["Roughness"].default_value = rough
    return m

def setup_scene(bg_hex="#181B20", bg_strength=0.44, res_x=864, res_y=1080):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.image_settings.file_format = "PNG"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt; prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices: d.use = (d.type == dt)
                sc.cycles.device = "GPU"
                break
        except Exception:
            continue
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -0.18

    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*srgb_lin(bg_hex), 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = bg_strength

    # Honest raking 3-point neutral clay studio rig (highlights ribs, scrolls, ivy veins & plank grooves!)
    for nm, loc, en, sz, col in [
        ("Key", (-0.38, -0.32, 0.36), 19.5, 0.24, "#FFFDF9"),
        ("Fill", (0.36, -0.26, 0.16), 5.2, 0.38, "#EBF1FA"),
        ("Rim", (0.14, 0.30, 0.32), 11.0, 0.28, "#FFFFFF"),
    ]:
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy = en; ld.size = sz; ld.color = srgb_lin(col)
        lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector((0.0, 0.0, 0.11)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

setup_scene("#181B20", 0.44, 864, 1080)
sc = bpy.context.scene
mat_clay = make_mat("HonestMatteClay", "#9FA4AA", 0.56)

bpy.ops.wm.stl_import(filepath=upright_stl)
ob = bpy.context.active_object
ob.scale = (MM, MM, MM)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
ob.data.materials.append(mat_clay)

vs = [v.co for v in ob.data.vertices]
xmin, xmax = min(v.x for v in vs), max(v.x for v in vs)
ymin, ymax = min(v.y for v in vs), max(v.y for v in vs)
zmin, zmax = min(v.z for v in vs), max(v.z for v in vs)
cx, cy, cz = 0.5*(xmin+xmax), 0.5*(ymin+ymax), 0.5*(zmin+zmax)
h_m = zmax - zmin
w_m = xmax - xmin

# 1. Dead-on 0° Orthographic Front Clay (864x1080, dark slate bg for CV diff + crisp silhouette!)
cd = bpy.data.cameras.new("Ortho")
cd.type = "ORTHO"
cd.ortho_scale = max(h_m * 1.12, w_m * 1.25 * (1080.0 / 864.0))
cd.clip_start = 0.005
co = bpy.data.objects.new("Ortho", cd); sc.collection.objects.link(co)
co.location = Vector((cx, ymin - 0.65, cz))
co.rotation_euler = (Vector((cx, cy, cz)) - co.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = co
sc.render.filepath = str(out_dir / f"{stem}_00_ortho_clay.png")
bpy.ops.render.render(write_still=True)

# Subtle matte floor for 3/4 views
bpy.ops.mesh.primitive_plane_add(size=1.4, location=(cx, cy, zmin - 0.0001))
fl = bpy.context.active_object
fl.data.materials.append(make_mat("Floor", "#1D2026", 0.78))

def shoot_persp(name, az_deg, el_deg, dist_mult, target_z, res_x=900, res_y=900, lens=55.0):
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    cd2 = bpy.data.cameras.new(name); cd2.lens = lens; cd2.clip_start = 0.005
    co2 = bpy.data.objects.new(name, cd2); sc.collection.objects.link(co2)
    az = math.radians(az_deg); el = math.radians(el_deg)
    dist = h_m * dist_mult
    tgt = Vector((cx, cy, target_z))
    co2.location = Vector((
        tgt.x + dist * math.sin(az) * math.cos(el),
        tgt.y - dist * math.cos(az) * math.cos(el),
        tgt.z + dist * math.sin(el),
    ))
    co2.rotation_euler = (tgt - co2.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co2
    sc.render.filepath = str(out_dir / f"{stem}_{name}.png")
    bpy.ops.render.render(write_still=True)

# 2. Front-Left 3/4 Hero Clay (shows dome bulge, cresting, shelves, lips, side wall, ivy!)
shoot_persp("01_hero_34_fl", -30.0, 12.0, 2.05, cz, 900, 1020, 58.0)

# 3. Front-Right 3/4 Hero Clay (shows right spandrel rose, opposite vine, side profile!)
shoot_persp("02_hero_34_fr", 30.0, 12.0, 2.05, cz, 900, 1020, 58.0)

# 4. Dome + Cresting + Finial + Ring + Spandrels Grazing Close-Up!
shoot_persp("03_grazing_dome", -18.0, 14.0, 0.98, zmin + h_m * 0.78, 900, 900, 62.0)

# 5. Low-Angle Side/Grazing Arch & Ivy Check (checks zero underside gaps & crisp reliefs!)
shoot_persp("05_side_68", -68.0, 8.0, 1.95, cz, 760, 920, 55.0)

# 6. Populated with REAL MW_71 #22 (Bay 2 & Bay 3) + #03 Classic (Bay 1!) mini books!
BOOK_COLORS = ["#8C3B48", "#355748", "#354B6B", "#C88A7C", "#9E7843", "#5D4B6E", "#4A7078", "#B35D4C"]
b_mats = [make_mat(f"BM_{i}", hx, 0.44) for i, hx in enumerate(BOOK_COLORS)]

def _place_books(book_stl_path, poses_list, is_03=False, tag="B"):
    if not poses_list or not Path(book_stl_path).exists():
        return
    bpy.ops.wm.stl_import(filepath=book_stl_path)
    bp = bpy.context.active_object
    bp.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(scale=True)
    # Normalize bounding box cleanly so spine faces -Y front, height is +Z, centered in X
    bvs = [v.co for v in bp.data.vertices]
    bxmin, bxmax = min(v.x for v in bvs), max(v.x for v in bvs)
    bymin, bymax = min(v.y for v in bvs), max(v.y for v in bvs)
    bzmin, bzmax = min(v.z for v in bvs), max(v.z for v in bvs)
    dx, dy, dz = bxmax - bxmin, bymax - bymin, bzmax - bzmin
    # Map book dims: shortest = thickness (X), tallest = height (Z), mid = depth (Y)
    axes = sorted([(dx, 0), (dy, 1), (dz, 2)])
    ax_t, ax_d, ax_h = axes[0][1], axes[1][1], axes[2][1]
    mins = [bxmin, bymin, bzmin]
    maxs = [bxmax, bymax, bzmax]
    for v in bp.data.vertices:
        raw = [v.co.x, v.co.y, v.co.z]
        vt = raw[ax_t] - 0.5 * (mins[ax_t] + maxs[ax_t])
        vd = raw[ax_d] - maxs[ax_d]    # fore-edge at y=0 (back wall), spine toward -Y (front)!
        vh = raw[ax_h] - mins[ax_h]
        v.co.x, v.co.y, v.co.z = vt, vd, vh
    bp.data.update()
    bm = bp.data
    bpy.data.objects.remove(bp, do_unlink=True)
    for idx, (bx, by, bz) in enumerate(poses_list):
        bo = bpy.data.objects.new(f"{tag}_{idx}", bm.copy())
        bo.data.materials.append(b_mats[(idx + (3 if is_03 else 0)) % len(b_mats)])
        bo.location = Vector((bx * MM, -bz * MM, by * MM))
        sc.collection.objects.link(bo)

# Put #03 Classic books on Bay 1 (bottom) and #22 books on Bay 2 & Bay 3 (arch top)!
p03_b1 = [p for p in poses_03 if p[1] < 30.0]
p22_b23 = [p for p in poses_22 if p[1] >= 30.0]
_place_books(book03_stl, p03_b1, is_03=True, tag="B03")
_place_books(book22_stl, p22_b23, is_03=False, tag="B22")
shoot_persp("04_34_books", -28.0, 12.0, 2.05, cz, 900, 1020, 58.0)
print("[BLENDER_DONE]", stem)
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1")
    ap.add_argument("--cfg-json", default=None)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--hypothesis", default="Initial parametric CAD baseline with solid curved dome, 9 ribs, fleur-de-lis cresting, finial+ring, planked bays, and climbing 5-lobed ivy + spiral rosebuds")
    ap.add_argument("--technique", default="parametric_manifold3d_botanical")
    args = ap.parse_args()

    sess = AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id="MW71_Fancy04_Birdcage",
        concept_img=CONCEPT_FRESH,
        domain="bookshelf",
        target_height_mm=216.0,
    )
    sess.extract_blueprint()
    rdir = sess.round_dir(args.round)
    stem = f"04_Birdcage_Conservatory_{args.round}"

    if not args.skip_build:
        cmd = [sys.executable, str(SCRIPT_DIR / "build_birdcage_shelf.py"), "--round", args.round, "--out-dir", str(rdir)]
        if args.cfg_json:
            cmd += ["--cfg-json", args.cfg_json]
        res = subprocess.run(cmd, check=True)

    stats = json.loads((rdir / "build_stats.json").read_text(encoding="utf-8"))
    bed_stl = Path(stats["export"]["bed_stl"])
    up_stl = Path(stats["export"]["upright_stl"])

    # Render custom studio suite via GPU-locked Blender 5.2 Cycles
    with tempfile.TemporaryDirectory(prefix="birdcage_ren_") as td:
        td_p = Path(td)
        man_p = td_p / "man.json"
        man_p.write_text(json.dumps({
            "out_dir": str(rdir),
            "upright_stl": str(up_stl),
            "book22_stl": str(BOOK22_STL),
            "book03_stl": str(BOOK03_STL),
            "poses_22": stats["book_fit"]["sample_poses_22_aligned"],
            "poses_03": stats["book_fit"]["sample_poses_03_aligned"],
            "samples": args.samples,
            "stem": stem,
        }), encoding="utf-8")
        bl_py = td_p / "render.py"
        bl_py.write_text(BLENDER_RENDER_PY, encoding="utf-8")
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
                    str(man_p),
                ],
                capture_output=True,
                text=True,
                timeout=360,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender failed:\n{res.stderr[-2500:]}")

    p_ortho = rdir / f"{stem}_00_ortho_clay.png"
    p_fl = rdir / f"{stem}_01_hero_34_fl.png"
    p_fr = rdir / f"{stem}_02_hero_34_fr.png"
    p_dome = rdir / f"{stem}_03_grazing_dome.png"
    p_books = rdir / f"{stem}_04_34_books.png"
    p_side = rdir / f"{stem}_05_side_68.png"
    p_sheet = rdir / f"{stem}_audit_2x2.jpg"
    p_full = rdir / f"{stem}_full_review_3x2.jpg"

    # Standardized 2x2 blind-judge sheet (header stripped by 44px inside compose_blind_tournament!)
    compose_grid_sheet(
        [
            ("1. FRONT 0° ORTHO CLAY", open_rgb(p_ortho)),
            ("2. FRONT-LEFT 3/4 CLAY (Depth & Shelves)", open_rgb(p_fl)),
            ("3. FRONT-RIGHT 3/4 CLAY (Ivy & Spandrel)", open_rgb(p_fr)),
            ("4. DOME, CRESTING, FINIAL & RING CLOSE-UP", open_rgb(p_dome)),
        ],
        p_sheet,
        cols=2,
        tile_size=(640, 720),
        title=f"MW71_Fancy04_Birdcage — {args.round}",
    )

    # Full 3x2 engineering review sheet (includes side overhang check + real MW_71 #22/#03 books!)
    compose_grid_sheet(
        [
            ("1. TARGET CONCEPT (FRESH RENDER)", open_rgb(CONCEPT_FRESH)),
            ("2. FRONT 0° ORTHO CLAY", open_rgb(p_ortho)),
            ("3. FRONT-LEFT 3/4 CLAY", open_rgb(p_fl)),
            ("4. DOME / CRESTING / FINIAL CLOSE-UP", open_rgb(p_dome)),
            ("5. 68° SIDE PROFILE (Zero Overhangs!)", open_rgb(p_side)),
            ("6. REAL MW_71 #03 (Bot) + #22 (Mid/Top)", open_rgb(p_books)),
        ],
        p_full,
        cols=3,
        tile_size=(540, 620),
        title=(
            f"04 Birdcage Conservatory ({args.round}) | {stats['export']['bed_size_mm']} mm | "
            f"OH>52°={stats['export']['overhang_gt52_pct']}% | #22={stats['book_fit']['capacity_mw71_22']} / #03={stats['book_fit']['capacity_mw71_03']}"
        ),
    )

    # Evaluate via official AutoLabSession (allow_mirror_x=False because vines & roses are asymmetric!)
    metrics = sess.evaluate_round(
        round_id=args.round,
        stl_path=up_stl,
        bed_stl_path=bed_stl,
        skip_render=True,
        existing_ortho_clay=p_ortho,
        existing_audit_sheet=p_sheet,
        allow_mirror_x=False,
    )
    metrics["panel_description"] = (
        "2x2 bookshelf clay audit: [TL] 0° Front Ortho Clay | [TR] Front-Left 3/4 Clay | "
        "[BL] Front-Right 3/4 Clay | [BR] Dome, Cresting, Finial & Hanging Ring Grazing Close-Up"
    )
    metrics["strip_header_px"] = 44
    metrics["full_review_sheet"] = str(p_full)
    metrics["build_stats"] = {
        "bed_size_mm": stats["export"]["bed_size_mm"],
        "z0_area_mm2": stats["export"]["z0_area_mm2"],
        "overhang_gt52_pct": stats["export"]["overhang_gt52_pct"],
        "overhang_gt55_pct": stats["export"]["overhang_gt55_pct"],
        "capacity_22": stats["book_fit"]["capacity_mw71_22"],
        "capacity_03": stats["book_fit"]["capacity_mw71_03"],
        "fits_both": stats["book_fit"]["fits_both"],
        "clashes": stats["book_fit"]["clashes"],
    }
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    if args.baseline:
        sess.record_baseline(
            round_id=args.round,
            metrics=metrics,
            technique=args.technique,
            hypothesis=args.hypothesis,
        )

    print(json.dumps({
        "round": args.round,
        "qa_pass": metrics["qa"].get("is_closed_manifold") and metrics["qa"].get("islands") == 1 and metrics["qa"].get("surface_clean", True),
        "islands": metrics["qa"].get("islands"),
        "open_edges": metrics["qa"].get("open_edges"),
        "nonmanifold_edges": metrics["qa"].get("nonmanifold_edges"),
        "cliff_area_pct": metrics["qa"].get("cliff_area_pct"),
        "surface_clean": metrics["qa"].get("surface_clean"),
        "dfam_pass": metrics["dfam"].get("qa_pass"),
        "dfam_notes": metrics["dfam"].get("issues") or metrics["dfam"].get("warnings"),
        "silhouette_iou": metrics["silhouette_iou"],
        "outer_envelope_iou": metrics["outer_envelope_iou"],
        "void_match_score": metrics["void_match_score"],
        "chamfer_dist_pct": metrics["chamfer_dist_pct"],
        "width_profile_mae": metrics["width_profile_mae"],
        "relief_contrast": metrics["relief_contrast"],
        "composite_interior_score": metrics["composite_interior_score"],
        "bottleneck": metrics["bottleneck"],
        "full_review_sheet": str(p_full),
        "audit_sheet": str(p_sheet),
        "diff_sil": str(metrics["diff_sil"]),
        "diff_interior": str(metrics["diff_interior"]),
    }, indent=2))


if __name__ == "__main__":
    main()
