#!/usr/bin/env python3
"""
AutoLab V4 — 5-Panel Shield Cycles OPTIX Batch Studio Renderer (`shield_render.py`)
===================================================================================
Standalone thin wrapper (NEVER modifies `cosplaydad/cad/render.py`!) rendering
ALL 5 honest studio audit panels in ONE Blender 5.2 startup at `<= 40` samples:
  1. `Hero`   — Forged bronze 3/4 (`-22° az, 8° el`) on dark museum backdrop
  2. `Clay`   — Honest matte neutral clay oblique (`+42° az, 10° el`) on bright studio
  3. `Side90` — TRUE ORTHOGRAPHIC Side 90° Dish/Boss Profile matte clay (`+90° az, 0° el`)
  4. `Macro`  — Center boss + knotwork/filigree/peen forged steel macro (`-14° az, 9° el`)
  5. `Rear`   — Concave rear forearm straps / center-grip + Foundry Mark (`+154° az, 14° el`)
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

# NOTE: keep PIL and cosplaydad imports strictly inside host-side functions so Blender's bundled Python works cleanly!


def _load_font(size: int = 16):
    from PIL import ImageFont

    for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _render_job_inside_blender(bpy, mathutils, scene, job: Dict[str, object]) -> None:
    import math

    stl_path = Path(str(job["stl"]))
    out_dir = Path(str(job["out_dir"]))
    stem = str(job["stem"])
    samples = min(44, int(job.get("samples", 36)))
    pw = int(job.get("panel_w", 520))
    ph = int(job.get("panel_h", 680))
    macro_frac = float(job.get("macro_frac", 0.50))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type == dev_type
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        scene.cycles.device = "CPU"

    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(stl_path))
    objs = [o for o in scene.objects if o.type == "MESH"]
    if not objs:
        raise RuntimeError(f"No mesh in {stl_path}")
    obj = objs[0]
    bpy.context.view_layer.update()

    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    cx, cy, zmin = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    obj.location = (-cx, -cy, -zmin)
    x_span = max(max(xs) - min(xs), 10.0)
    y_span = max(max(ys) - min(ys), 10.0)
    h_span = max(max(zs) - min(zs), 10.0)
    span = max(x_span, h_span, y_span)

    def _make_mat(kind: str):
        mat = bpy.data.materials.new(name=f"ShieldV4_{kind}")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if kind == "forged_bronze":
            bsdf.inputs["Base Color"].default_value = (0.52, 0.39, 0.22, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.88
            bsdf.inputs["Roughness"].default_value = 0.30
        elif kind == "forged_steel":
            bsdf.inputs["Base Color"].default_value = (0.50, 0.53, 0.58, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.90
            bsdf.inputs["Roughness"].default_value = 0.27
        else:
            bsdf.inputs["Base Color"].default_value = (0.50, 0.50, 0.52, 1.0)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.54
        return mat

    mat_bronze = _make_mat("forged_bronze")
    mat_steel = _make_mat("forged_steel")
    mat_clay = _make_mat("clay")

    # Color management matches @CosplayDad3D studio pipeline
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.18

    world = bpy.data.worlds.new("ShieldV4World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")

    target_pt = mathutils.Vector((0.0, 0.0, h_span * 0.50))

    def _add_area(name: str, loc, energy: float, sx: float, sy: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.energy = energy
        ld.size = sx
        ld.size_y = sy
        ld.color = color
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (target_pt - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return ld

    d = span * 2.0
    base_e = d * d * 4.4
    key_ld = _add_area("Key", (-d * 1.15, -d * 0.68, h_span * 0.62), base_e * 2.7, span * 0.60, span * 1.25, (1.0, 0.95, 0.88))
    fill_ld = _add_area("Fill", (d * 1.15, -d * 0.80, h_span * 0.44), base_e * 0.72, span * 0.90, span * 1.20, (0.82, 0.90, 1.0))
    rim_ld = _add_area("Rim", (d * 0.75, d * 1.15, h_span * 0.58), base_e * 2.1, span * 0.75, span * 1.25, (1.0, 0.92, 0.80))
    rear_ld = _add_area("Rear", (-d * 0.85, d * 1.20, h_span * 0.46), base_e * 0.35, span * 0.95, span * 1.15, (0.94, 0.96, 1.0))

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 82.0
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.2, span * 0.002)
    cam_data.clip_end = max(14000.0, span * 25.0)
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = pw
    scene.render.resolution_y = ph

    def _aim_persp(az_deg: float, el_deg: float, bh: float, bw: float, zc: float, margin: float):
        cam_data.type = "PERSP"
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(pw) / max(float(ph), 1.0)
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        eff_w = abs(bw * math.cos(az_r)) + abs(y_span * math.sin(az_r))
        dist = max((0.5 * bh * margin) / tan_v, (0.5 * max(eff_w, bw * 0.72) * margin) / tan_h) + 0.45 * y_span
        look = mathutils.Vector((0.0, 0.0, zc))
        cam_obj.location = (dist * math.cos(el_r) * math.sin(az_r), -dist * math.cos(el_r) * math.cos(az_r), look.z + dist * math.sin(el_r))
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    def _aim_ortho_side90():
        cam_data.type = "ORTHO"
        aspect = float(pw) / max(float(ph), 1.0)
        # Fit shield height cleanly (`margin=1.18`) AND full Y depth if wide
        ortho_h = max(h_span * 1.18, y_span * 1.35 / max(aspect, 0.4))
        cam_data.ortho_scale = ortho_h
        dist = span * 2.2
        look = mathutils.Vector((0.0, 0.0, h_span * 0.50))
        cam_obj.location = (dist, 0.0, h_span * 0.50)
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    out_dir.mkdir(parents=True, exist_ok=True)
    # Use forged_steel hero for gothic/norse if requested via job["hero_mat"]
    hero_mat = mat_steel if job.get("hero_mat") == "steel" else mat_bronze
    macro_mat = mat_bronze if job.get("hero_mat") == "steel" else mat_steel

    specs = [
        ("Hero", hero_mat, lambda: _aim_persp(-18.0, 7.0, h_span, x_span, h_span * 0.50, 1.14), (0.026, 0.030, 0.038, 1.0), 0.36, 2.8, 0.72, 2.2, 0.25),
        ("Clay", mat_clay, lambda: _aim_persp(40.0, 10.0, h_span, x_span, h_span * 0.50, 1.15), (0.92, 0.93, 0.96, 1.0), 0.76, 1.45, 0.58, 0.85, 0.35),
        ("Side90", mat_clay, _aim_ortho_side90, (0.06, 0.07, 0.095, 1.0), 0.42, 1.25, 1.35, 1.85, 0.55),
        ("Macro", macro_mat, lambda: _aim_persp(-14.0, 8.0, h_span * macro_frac, x_span * macro_frac, h_span * 0.53, 1.05), (0.028, 0.032, 0.042, 1.0), 0.38, 2.7, 0.82, 2.0, 0.25),
        ("Rear", mat_clay, lambda: _aim_persp(154.0, 12.0, h_span, x_span, h_span * 0.50, 1.15), (0.14, 0.16, 0.21, 1.0), 0.42, 0.30, 0.30, 2.55, 0.95),
    ]
    for tag, mat, aim_fn, bg_c, bg_s, ke, fe, re, rke in specs:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        key_ld.energy = base_e * ke
        fill_ld.energy = base_e * fe
        rim_ld.energy = base_e * re
        rear_ld.energy = base_e * rke
        aim_fn()
        scene.render.filepath = str(out_dir / f"{stem}_{tag}.png")
        bpy.ops.render.render(write_still=True)


def render_shield_batch(jobs: Sequence[Dict[str, object]], samples: int = 36) -> List[Dict[str, Path]]:
    """
    Render N shields (each producing `Hero`, `Clay`, `Side90`, `Macro`, `Rear`, plus stitched `Audit5P.png`)
    inside ONE single headless Blender OPTIX process (`<= 44` samples strictly enforced).
    """
    eff_samples = min(44, max(16, int(samples)))
    norm_jobs = []
    for j in jobs:
        norm_jobs.append({
            "stl": str(Path(str(j["stl"])).resolve()),
            "out_dir": str(Path(str(j["out_dir"])).resolve()),
            "stem": str(j["stem"]),
            "samples": min(44, int(j.get("samples", eff_samples))),
            "panel_w": int(j.get("panel_w", 500)),
            "panel_h": int(j.get("panel_h", 640)),
            "macro_frac": float(j.get("macro_frac", 0.50)),
            "hero_mat": str(j.get("hero_mat", "bronze")),
        })
    payload = {"batch": norm_jobs}
    from cosplaydad.config import find_blender_exe

    cmd = [
        find_blender_exe(),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(payload),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Blender ShieldV4 render failed (exit {res.returncode}):\n{res.stderr[-1600:]}")

    from PIL import Image, ImageDraw

    results: List[Dict[str, Path]] = []
    f_hdr = _load_font(15)
    for j in norm_jobs:
        od = Path(str(j["out_dir"]))
        st = str(j["stem"])
        tags = ["Hero", "Clay", "Side90", "Macro", "Rear"]
        paths = {t.lower(): od / f"{st}_{t}.png" for t in tags}
        imgs = [Image.open(paths[t.lower()]).convert("RGB") for t in tags]
        pw, ph = imgs[0].size
        hdr_h = 32
        sheet = Image.new("RGB", (pw * 5, ph + hdr_h), (14, 17, 23))
        draw = ImageDraw.Draw(sheet)
        labels = [
            "1. HERO METALLIC (3/4)",
            "2. HONEST MATTE CLAY (40°)",
            "3. SIDE 90° ORTHO (DOME DEPTH)",
            "4. BOSS & RELIEF MACRO",
            "5. REAR STRAPS & MARK",
        ]
        for idx, (im, lbl) in enumerate(zip(imgs, labels)):
            sheet.paste(im, (idx * pw, hdr_h))
            draw.text((idx * pw + 10, 7), lbl, fill=(242, 224, 165) if idx == 2 else (230, 236, 245), font=f_hdr)
            if idx > 0:
                draw.line([(idx * pw, 0), (idx * pw, ph + hdr_h)], fill=(52, 60, 76), width=2)
        audit_p = od / f"{st}_Audit5P.png"
        sheet.save(audit_p)
        paths["audit5p"] = audit_p
        results.append(paths)
    return results


def _fit_contain(im, tw: int, th: int, bg=(15, 18, 24)):
    from PIL import Image

    im = im.convert("RGB")
    sc = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    tile = Image.new("RGB", (tw, th), bg)
    tile.paste(r, ((tw - nw) // 2, (th - nh) // 2))
    return tile


def compose_standalone_museum_plate(
    concept_img: Path,
    render_paths: Dict[str, Path],
    out_path: Path,
    title: str = "UNLABELED SHIELD MUSEUM AUDIT",
) -> Path:
    from PIL import Image, ImageDraw

    """
    Create an un-anchored standalone confirmation plate (`2280 x 820`) for Pro + Flash judges:
      `[Target Concept | Hero Metallic 3/4 | Honest Matte Clay 40° | Side 90° Ortho | Boss Macro | Rear]`
    Zero round numbers, zero prior scores, zero code notes!
    """
    tw, th = 368, 660
    pad = 10
    hdr_h = 46
    cols = [
        ("TARGET CONCEPT", concept_img, (226, 184, 92)),
        ("HERO 3/4", render_paths["hero"], (100, 188, 255)),
        ("MATTE CLAY 40°", render_paths["clay"], (210, 218, 232)),
        ("SIDE 90° ORTHO", render_paths["side90"], (255, 186, 86)),
        ("BOSS / RELIEF MACRO", render_paths["macro"], (110, 230, 155)),
        ("REAR ERGONOMICS", render_paths["rear"], (185, 155, 255)),
    ]
    W = len(cols) * tw + (len(cols) + 1) * pad
    H = hdr_h + th + 38 + pad
    canvas = Image.new("RGB", (W, H), (12, 15, 21))
    draw = ImageDraw.Draw(canvas)
    f_h = _load_font(20)
    f_l = _load_font(15)
    draw.text((16, 12), title, fill=(246, 224, 158), font=f_h)
    for i, (lbl, p, col) in enumerate(cols):
        x = pad + i * (tw + pad)
        y = hdr_h
        im = Image.open(p).convert("RGB")
        canvas.paste(_fit_contain(im, tw - 4, th - 4), (x + 2, y + 2))
        draw.rectangle([x, y, x + tw, y + th + 30], outline=col, width=2)
        draw.text((x + 10, y + th + 6), lbl, fill=col, font=f_l)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return out_path


def main() -> int:
    if "--" in sys.argv and "bpy" in sys.modules:
        import bpy  # type: ignore
        import mathutils  # type: ignore

        payload = json.loads(sys.argv[sys.argv.index("--") + 1])
        for job in payload["batch"]:
            _render_job_inside_blender(bpy, mathutils, bpy.context.scene, job)
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
