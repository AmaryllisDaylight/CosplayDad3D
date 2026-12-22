"""
AutoLab Dragon Skull — Branch E: Parametric 3D Anatomical Skull Forge + 3-Tier Shingled Horn Forge
==================================================================================================
Runs `cosplaydad.cad.parts.skull_forge.build_dragon_skull_forge` and performs FULL DUAL-VIEW QA:
  1. Hard Watertight 0/0/0/1 QA (`audit_prop_stl`)
  2. Honest GPU-Locked Cycles OPTIX Matte-Clay Rendering:
     - Exact 0-deg ORTHO FRONT (`-Y`)
     - Exact 90-deg ORTHO RIGHT SIDE (`+X`, snout facing LEFT matching `concept_dragon_skull_side.jpg`!)
     - Studio 3/4 HERO (`-34°`) & HIGH 3/4 (`+38°`)
  3. Dual-View Zero-Quota CV Silhouette Audit (`Front Sil-IoU` AND `Side Sil-IoU`!)
  4. Side-by-Side Dual Concept-vs-Clay comparison + Single Compact Inspect Sheet (`<= 1100px`)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageDraw

from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.cad.parts.skull_forge import DragonSkullForgeSpec, build_dragon_skull_forge
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.config import find_blender_exe
from cosplaydad.labs.autolab import audit_prop_stl, compare_stl_to_concept

LAB_DRIVE = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\_AutoLab_Dragon_Skull")
CONCEPT_FRONT = LAB_DRIVE / "concept_dragon_skull_front.jpg"
CONCEPT_SIDE = LAB_DRIVE / "concept_dragon_skull_side.jpg"


def render_dual_ortho_clay_board(
    stl_path: Path,
    out_jpg: Path,
    title: str,
    samples: int = 40,
) -> Tuple[Path, Path, Path]:
    """
    GPU-locked 4-view honest monochrome matte-clay contact sheet (`ORTHO FRONT -Y`,
    `ORTHO SIDE +X` facing LEFT, `3/4 HERO -34°`, `HIGH 3/4 +38°`) PLUS standalone
    orthographic `front_png` and `side_png` for Dual Front + Side Concept-vs-Clay QA!
    """
    script = r'''
import json, math, sys, bpy, mathutils
cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(cfg["samples"])
sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dt in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dt
            prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices:
                    d.use = (d.type == dt)
                sc.cycles.device = "GPU"
                break
        except Exception:
            pass
except Exception:
    sc.cycles.device = "CPU"

bpy.ops.wm.stl_import(filepath=cfg["stl"])
obj = [o for o in sc.objects if o.type == "MESH"][0]
for poly in obj.data.polygons:
    poly.use_smooth = True

pts = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
xs, ys, zs = [v.x for v in pts], [v.y for v in pts], [v.z for v in pts]
tp = mathutils.Vector((0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))))
span = max(1e-3, max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

# Honest matte pale-bone / neutral sculptor clay (ZERO bump maps, soft AO reveals real 3D cavities!)
m = bpy.data.materials.new("HonestBoneClay")
m.use_nodes = True
nt = m.node_tree
bsdf = nt.nodes.get("Principled BSDF")
ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
ao.samples = 12
ao.inputs["Distance"].default_value = span * 0.14
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.inputs["A"].default_value = (0.09, 0.10, 0.12, 1.0)
mix.inputs["B"].default_value = (0.58, 0.56, 0.52, 1.0)
nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.56
obj.data.materials.clear()
obj.data.materials.append(m)

w = bpy.data.worlds.new("W")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.08, 0.09, 0.12, 1.0)
bg.inputs["Strength"].default_value = 0.38

d = span * 2.2
be = d * d * 4.8
def area(n, loc, e, sx, sy, col):
    ld = bpy.data.lights.new(n, "AREA")
    ld.shape = "RECTANGLE"
    ld.energy = e
    ld.size = sx
    ld.size_y = sy
    ld.color = col
    lo = bpy.data.objects.new(n, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (tp - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()

area("Key", (tp.x - d * 0.85, tp.y - d * 0.90, tp.z + d * 0.55), be * 2.3, span * 0.60, span * 1.1, (1.0, 0.97, 0.92))
area("Fill", (tp.x + d * 1.15, tp.y - d * 0.55, tp.z + d * 0.15), be * 0.85, span * 0.95, span * 1.1, (0.88, 0.93, 1.0))
area("Rim", (tp.x + d * 0.55, tp.y + d * 1.15, tp.z + d * 0.45), be * 1.75, span * 0.65, span * 1.1, (1.0, 0.93, 0.85))

cd = bpy.data.cameras.new("C")
cd.clip_start = 0.5
cd.clip_end = max(5000.0, span * 40.0)
co = bpy.data.objects.new("C", cd)
sc.collection.objects.link(co)
sc.camera = co
sc.render.image_settings.file_format = "PNG"

# View 0: Exact 0-deg ORTHOGRAPHIC FRONT (-Y) matching Front Concept 1:1!
cd.type = "ORTHO"
cd.ortho_scale = span * 1.24
sc.render.resolution_x = 540
sc.render.resolution_y = 640
co.location = (tp.x, tp.y - span * 3.0, tp.z)
co.rotation_euler = (tp - co.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = cfg["front_png"]
bpy.ops.render.render(write_still=True)

# View 1: Exact 90-deg ORTHOGRAPHIC RIGHT SIDE (+X, snout pointing LEFT!) matching Side Concept 1:1!
cd.type = "ORTHO"
cd.ortho_scale = span * 1.26
sc.render.resolution_x = 540
sc.render.resolution_y = 640
co.location = (tp.x + span * 3.0, tp.y, tp.z)
co.rotation_euler = (tp - co.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = cfg["side_png"]
bpy.ops.render.render(write_still=True)

# Views 2..3: Perspective Hero Studio Views (3/4 HERO -34 deg, HIGH 3/4 +38 deg)
cd.type = "PERSP"
cd.lens = 85.0
cd.sensor_width = 36.0
cd.sensor_height = 24.0
cd.sensor_fit = "VERTICAL"
sc.render.resolution_x = 480
sc.render.resolution_y = 480
dist = (0.5 * span * 1.26) / ((cd.sensor_height * 0.5) / cd.lens) + span * 0.45
for vi, (az, el) in enumerate([(-34, 16), (38, 28)]):
    ar, er = math.radians(az), math.radians(el)
    co.location = (
        tp.x + dist * math.cos(er) * math.sin(ar),
        tp.y - dist * math.cos(er) * math.cos(ar),
        tp.z + dist * math.sin(er),
    )
    co.rotation_euler = (tp - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = cfg["prefix"] + f"_v{vi}.png"
    bpy.ops.render.render(write_still=True)
'''
    prefix = str(out_jpg.parent / f"_tmp_{out_jpg.stem}")
    front_png = out_jpg.parent / f"{out_jpg.stem}_front_ortho.png"
    side_png = out_jpg.parent / f"{out_jpg.stem}_side_ortho.png"
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(script)
        sp = Path(tf.name)
    try:
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    find_blender_exe(),
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(sp),
                    "--",
                    json.dumps(
                        {
                            "stl": str(stl_path),
                            "prefix": prefix,
                            "front_png": str(front_png),
                            "side_png": str(side_png),
                            "samples": int(samples),
                        }
                    ),
                ],
                capture_output=True,
                text=True,
                timeout=240,
            )
            if res.returncode != 0:
                raise RuntimeError(f"Blender dual-ortho clay render failed:\n{res.stderr[-1200:]}")
    finally:
        sp.unlink(missing_ok=True)

    # Compose 4-panel sheet: [ORTHO FRONT | ORTHO SIDE +X | 3/4 HERO | HIGH 3/4]
    tw, th = 460, 460
    board = Image.new("RGB", (tw * 4 + 24, th + 54), (15, 18, 24))
    draw = ImageDraw.Draw(board)
    draw.text((14, 14), title, fill=(246, 222, 152))

    def _fit_panel(img_path: Path) -> Image.Image:
        im = Image.open(img_path).convert("RGB")
        im.thumbnail((tw, th), Image.Resampling.LANCZOS)
        slot = Image.new("RGB", (tw, th), (20, 23, 30))
        slot.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
        return slot

    board.paste(_fit_panel(front_png), (12, 42))
    draw.text((22, 42 + th - 22), "FRONT ORTHO (-Y)", fill=(235, 240, 248))

    board.paste(_fit_panel(side_png), (12 + tw, 42))
    draw.text((22 + tw, 42 + th - 22), "SIDE ORTHO (+X)", fill=(235, 240, 248))

    for vi, lbl in enumerate(["3/4 HERO (-34°)", "HIGH 3/4 (+38°)"]):
        p = Path(f"{prefix}_v{vi}.png")
        if p.is_file():
            im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            board.paste(im, (12 + (vi + 2) * tw, 42))
            draw.text((22 + (vi + 2) * tw, 42 + th - 22), lbl, fill=(235, 240, 248))
            p.unlink(missing_ok=True)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_jpg, quality=92)
    return out_jpg, front_png, side_png


def build_and_audit_skull_forge_round(
    round_tag: str = "R13_SkullForge",
    spec: Optional[DragonSkullForgeSpec] = None,
    samples: int = 40,
) -> Dict[str, Any]:
    t0 = time.time()
    p = spec or DragonSkullForgeSpec()
    rdir = LAB_DRIVE / round_tag
    rdir.mkdir(parents=True, exist_ok=True)
    stl_path = rdir / f"DragonSkull_{round_tag}.stl"
    clay_jpg = rdir / f"DragonSkull_{round_tag}_clay.jpg"
    diff_front_jpg = rdir / f"DragonSkull_{round_tag}_cv_diff_front.jpg"
    diff_side_jpg = rdir / f"DragonSkull_{round_tag}_cv_diff_side.jpg"

    fused, meta = build_dragon_skull_forge(p)
    export_binary_stl_from_manifold(fused, stl_path, keep_largest_island=True, max_tris=p.final_max_tris)
    stl_path.with_suffix(".params.json").write_text(json.dumps(p.to_dict(), indent=2), encoding="utf-8")
    t_cad = time.time() - t0

    qa = audit_prop_stl(stl_path)
    clay_path, front_png, side_png = render_dual_ortho_clay_board(
        stl_path,
        clay_jpg,
        title=f"SKULL FORGE + 3-TIER HORN FORGE — {round_tag} ({qa.get('triangles', 0):,} tris, open={qa.get('open_edges')}, islands={qa.get('islands')})",
        samples=samples,
    )
    cv_front = compare_stl_to_concept(
        stl_path,
        CONCEPT_FRONT,
        out_diff_img=diff_front_jpg,
        clay_render_path=front_png,
        title=f"FRONT CV DIFF — {round_tag}",
        view_axis="Y",
        allow_mirror_x=False,
    )
    cv_side = compare_stl_to_concept(
        stl_path,
        CONCEPT_SIDE,
        out_diff_img=diff_side_jpg,
        clay_render_path=side_png,
        title=f"SIDE CV DIFF — {round_tag}",
        view_axis="X",
        allow_mirror_x=True,
    )

    # 4-up Dual Concept-vs-Clay board: [FRONT CONCEPT | FRONT CLAY | SIDE CONCEPT | SIDE CLAY]
    hh = 560
    panels = [
        (Image.open(CONCEPT_FRONT).convert("RGB"), "TARGET FRONT"),
        (Image.open(front_png).convert("RGB"), f"CAD FRONT ({cv_front['silhouette_iou']}%)"),
        (Image.open(CONCEPT_SIDE).convert("RGB"), "TARGET SIDE"),
        (Image.open(side_png).convert("RGB"), f"CAD SIDE ({cv_side['silhouette_iou']}%)"),
    ]
    resized = [(im.resize((int(round(im.width * hh / im.height)), hh), Image.Resampling.LANCZOS), lbl) for im, lbl in panels]
    total_w = sum(im.width for im, _ in resized) + 12 * (len(resized) + 1)
    sbs = Image.new("RGB", (total_w, hh + 50), (15, 18, 24))
    dr = ImageDraw.Draw(sbs)
    dr.text(
        (14, 10),
        f"DUAL CONCEPT vs. {round_tag}  |  Front IoU={cv_front['silhouette_iou']}% (Outer {cv_front['outer_envelope_iou']}%)  |  Side IoU={cv_side['silhouette_iou']}% (Outer {cv_side['outer_envelope_iou']}%)",
        fill=(246, 222, 152),
    )
    x_cur = 12
    for im, lbl in resized:
        sbs.paste(im, (x_cur, 38))
        dr.text((x_cur + 8, 38 + hh - 22), lbl, fill=(235, 240, 248))
        x_cur += im.width + 12
    sbs_path = rdir / f"DragonSkull_{round_tag}_concept_vs_clay.jpg"
    sbs.save(sbs_path, quality=92)

    # Compact single-image inspect proof sheet (<= 1120px wide) stacking Dual SBS + 4-View Clay Board!
    cb_im = Image.open(clay_path).convert("RGB")
    tw = 1120
    sbs_r = sbs.resize((tw, int(round(sbs.height * tw / sbs.width))), Image.Resampling.LANCZOS)
    cb_r = cb_im.resize((tw, int(round(cb_im.height * tw / cb_im.width))), Image.Resampling.LANCZOS)
    comp = Image.new("RGB", (tw, sbs_r.height + cb_r.height + 8), (15, 18, 24))
    comp.paste(sbs_r, (0, 0))
    comp.paste(cb_r, (0, sbs_r.height + 8))
    comp_path = rdir / f"{round_tag}_compact_inspect.jpg"
    comp.save(comp_path, quality=86)

    summary = {
        "round": round_tag,
        "elapsed_s": round(time.time() - t0, 1),
        "cad_s": round(t_cad, 1),
        "stl": str(stl_path),
        "clay_board": str(clay_path),
        "front_ortho": str(front_png),
        "side_ortho": str(side_png),
        "concept_vs_clay": str(sbs_path),
        "compact_inspect": str(comp_path),
        "qa": qa,
        "cv_front": cv_front,
        "cv_side": cv_side,
        "meta": meta,
        "params": p.to_dict(),
    }
    (rdir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R13_SkullForge")
    ap.add_argument("--samples", type=int, default=40)
    args = ap.parse_args()
    res = build_and_audit_skull_forge_round(args.round, samples=args.samples)
    print(
        json.dumps(
            {
                k: res[k]
                for k in (
                    "round",
                    "elapsed_s",
                    "cad_s",
                    "qa",
                    "cv_front",
                    "cv_side",
                    "clay_board",
                    "concept_vs_clay",
                    "compact_inspect",
                )
            },
            indent=2,
        )
    )
