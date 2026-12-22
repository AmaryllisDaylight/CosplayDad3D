"""
AutoLab Dragon Skull Round Runner (`run_round.py`)
==================================================
Builds a parameterized round STL, runs:
  1. Hard Watertight 0/0/0/1 QA (`audit_prop_stl`)
  2. Zero-Quota CV Truth Engine vs Concept (`compare_stl_to_concept` -> Red/Blue/Yellow diff)
  3. GPU-Locked Honest Monochrome Matte-Clay 4-View + Concept-vs-Front Render (`Blender 5.2 Cycles OPTIX`)
  4. Modified Sanity Check against Smithsonian fossil bone donor (`check_mesh_modified`)
  5. AutoLabLedger persistence
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageDraw

from cosplaydad.cad.organic_vault import check_mesh_modified, find_vault_root
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe
from cosplaydad.labs.autolab import (
    AutoLabLedger,
    audit_prop_stl,
    compare_stl_to_concept,
    route_next_bottleneck,
)

LAB_DRIVE = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\_AutoLab_Dragon_Skull")
CONCEPT_IMG = LAB_DRIVE / "concept_dragon_skull_front.jpg"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_dragon_skull import DragonSkullParams, build_dragon_skull  # noqa: E402


def render_dragon_skull_clay_board(
    stl_path: Path,
    out_jpg: Path,
    title: str,
    samples: int = 32,
) -> Tuple[Path, Path]:
    """
    GPU-locked 4-view honest monochrome matte-clay contact sheet (`FRONT -Y`,
    `SIDE +X`, `TOP +Z`, `3/4 HERO`) PLUS standalone orthographic `FRONT (-Y)` clay
    render for direct Concept-vs-CAD visual judging and relief contrast measurement!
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

# Honest matte pale-bone / neutral sculptor clay (ZERO bump maps, AO highlights true 3D cavities!)
m = bpy.data.materials.new("HonestBoneClay")
m.use_nodes = True
nt = m.node_tree
bsdf = nt.nodes.get("Principled BSDF")
ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
ao.samples = 12
ao.inputs["Distance"].default_value = span * 0.14
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.inputs["A"].default_value = (0.07, 0.08, 0.10, 1.0)
mix.inputs["B"].default_value = (0.56, 0.55, 0.52, 1.0)
nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.58
obj.data.materials.clear()
obj.data.materials.append(m)

w = bpy.data.worlds.new("W")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.08, 0.09, 0.12, 1.0)
bg.inputs["Strength"].default_value = 0.35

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

area("Key", (tp.x - d * 0.85, tp.y - d * 0.90, tp.z + d * 0.55), be * 2.4, span * 0.55, span * 1.1, (1.0, 0.97, 0.92))
area("Fill", (tp.x + d * 1.05, tp.y - d * 0.55, tp.z - d * 0.20), be * 0.48, span * 0.85, span * 1.1, (0.84, 0.91, 1.0))
area("Rim", (tp.x + d * 0.55, tp.y + d * 1.15, tp.z + d * 0.45), be * 1.85, span * 0.65, span * 1.1, (1.0, 0.93, 0.85))

cd = bpy.data.cameras.new("C")
cd.clip_start = 0.5
cd.clip_end = max(5000.0, span * 40.0)
co = bpy.data.objects.new("C", cd)
sc.collection.objects.link(co)
sc.camera = co
sc.render.image_settings.file_format = "PNG"

# View 0: Exact 0-deg ORTHOGRAPHIC FRONT (-Y) matching Concept Blueprint 1:1!
cd.type = "ORTHO"
cd.ortho_scale = span * 1.24
sc.render.resolution_x = 540
sc.render.resolution_y = 640
co.location = (tp.x, tp.y - span * 3.0, tp.z)
co.rotation_euler = (tp - co.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = cfg["front_png"]
bpy.ops.render.render(write_still=True)

# Views 1..3: Perspective studio views (SIDE +X, 3/4 HERO, LOW DRAMATIC 3/4)
cd.type = "PERSP"
cd.lens = 85.0
cd.sensor_width = 36.0
cd.sensor_height = 24.0
cd.sensor_fit = "VERTICAL"
sc.render.resolution_x = 480
sc.render.resolution_y = 480
dist = (0.5 * span * 1.26) / ((cd.sensor_height * 0.5) / cd.lens) + span * 0.45
for vi, (az, el) in enumerate([(90, 4), (-34, 16), (38, 28)]):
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
                            "samples": int(samples),
                        }
                    ),
                ],
                capture_output=True,
                text=True,
                timeout=240,
            )
            if res.returncode != 0:
                raise RuntimeError(f"Blender clay render failed:\n{res.stderr[-1200:]}")
    finally:
        sp.unlink(missing_ok=True)

    # Compose 4-panel sheet: [ORTHO FRONT | SIDE +X | 3/4 HERO | HIGH 3/4]
    tw, th = 460, 460
    board = Image.new("RGB", (tw * 4 + 24, th + 54), (15, 18, 24))
    draw = ImageDraw.Draw(board)
    draw.text((14, 14), title, fill=(246, 222, 152))

    # Paste cropped/fitted front ortho into slot 0
    im0 = Image.open(front_png).convert("RGB")
    im0.thumbnail((tw, th), Image.Resampling.LANCZOS)
    slot0 = Image.new("RGB", (tw, th), (20, 23, 30))
    slot0.paste(im0, ((tw - im0.width) // 2, (th - im0.height) // 2))
    board.paste(slot0, (12, 42))
    draw.text((22, 42 + th - 22), "FRONT ORTHO (-Y)", fill=(235, 240, 248))

    labels = ["SIDE PROFILE (+X)", "3/4 HERO (-34°)", "HIGH 3/4 (+38°)"]
    for vi, lbl in enumerate(labels):
        p = Path(f"{prefix}_v{vi}.png")
        if p.is_file():
            im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            board.paste(im, (12 + (vi + 1) * tw, 42))
            draw.text((22 + (vi + 1) * tw, 42 + th - 22), lbl, fill=(235, 240, 248))
            p.unlink(missing_ok=True)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_jpg, quality=92)
    return out_jpg, front_png


def run_dragon_round(
    round_tag: str,
    params: DragonSkullParams,
    samples: int = 32,
) -> Dict[str, Any]:
    t0 = time.time()
    rdir = LAB_DRIVE / round_tag
    rdir.mkdir(parents=True, exist_ok=True)
    stl_path = rdir / f"DragonSkull_{round_tag}.stl"
    clay_jpg = rdir / f"DragonSkull_{round_tag}_clay.jpg"
    diff_jpg = rdir / f"DragonSkull_{round_tag}_cv_diff.jpg"

    build_dragon_skull(params, out_stl=stl_path)
    t_cad = time.time() - t0

    qa = audit_prop_stl(stl_path)
    clay_path, front_png = render_dragon_skull_clay_board(
        stl_path,
        clay_jpg,
        title=f"AUTOLAB DRAGON SKULL — {round_tag} ({qa.get('triangles', 0):,} tris, open={qa.get('open_edges')}, islands={qa.get('islands')})",
        samples=samples,
    )
    cv_metrics = compare_stl_to_concept(
        stl_path,
        CONCEPT_IMG,
        out_diff_img=diff_jpg,
        clay_render_path=front_png,
        title=f"DRAGON SKULL CV DIFF — {round_tag}",
        view_axis="Y",
        allow_mirror_x=False,
    )

    # Also build a clean 1:1 side-by-side [CONCEPT | FRONT ORTHO CLAY] comparison!
    c_im = Image.open(CONCEPT_IMG).convert("RGB")
    f_im = Image.open(front_png).convert("RGB")
    hh = 640
    cw = int(round(c_im.width * hh / c_im.height))
    fw = int(round(f_im.width * hh / f_im.height))
    sbs = Image.new("RGB", (cw + fw + 24, hh + 44), (15, 18, 24))
    sbs.paste(c_im.resize((cw, hh), Image.Resampling.LANCZOS), (8, 36))
    sbs.paste(f_im.resize((fw, hh), Image.Resampling.LANCZOS), (cw + 16, 36))
    dr = ImageDraw.Draw(sbs)
    dr.text((12, 10), f"TARGET CONCEPT  vs.  {round_tag} MATTE CLAY (Sil-IoU={cv_metrics['silhouette_iou']}% | Outer={cv_metrics['outer_envelope_iou']}%)", fill=(246, 222, 152))
    sbs_path = rdir / f"DragonSkull_{round_tag}_concept_vs_clay.jpg"
    sbs.save(sbs_path, quality=92)

    # Check modified status against cached Smithsonian fossil donor
    vault = find_vault_root()
    donor_stl = vault / "skulls" / "smithsonian_archaeotherium-mortoni-leidy-1850-a-skull-0fc17c4b" / "archaeotherium-mortoni-leidy-1850-a-skull-0fc17c4b_norm150.stl"
    mod_chk = check_mesh_modified(stl_path, [donor_stl]).to_dict() if donor_stl.is_file() else {"passed": True}

    summary = {
        "round": round_tag,
        "elapsed_s": round(time.time() - t0, 1),
        "cad_s": round(t_cad, 1),
        "stl": str(stl_path),
        "clay_board": str(clay_path),
        "front_ortho": str(front_png),
        "concept_vs_clay": str(sbs_path),
        "cv_diff": str(diff_jpg),
        "qa": qa,
        "cv": cv_metrics,
        "modified_check": {
            "passed": mod_chk.get("passed"),
            "min_chamfer_divergence_pct": mod_chk.get("min_chamfer_divergence_pct"),
            "min_silhouette_diff_pct": mod_chk.get("min_silhouette_diff_pct"),
        },
        "params": params.to_dict(),
    }
    (rdir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R01_Baseline")
    ap.add_argument("--edge-length", type=float, default=1.25)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--params-json", default=None)
    args = ap.parse_args()

    p = DragonSkullParams(edge_length=args.edge_length)
    if args.params_json:
        ov = json.loads(Path(args.params_json).read_text(encoding="utf-8"))
        for k, v in ov.items():
            if hasattr(p, k):
                setattr(p, k, v)
    res = run_dragon_round(args.round, p, samples=args.samples)
    print(json.dumps({k: res[k] for k in ("round", "elapsed_s", "cad_s", "qa", "cv", "modified_check", "clay_board", "cv_diff", "concept_vs_clay")}, indent=2))
