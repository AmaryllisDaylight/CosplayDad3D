"""
AutoLab V4 Museum Audit Plate Renderer (`v4_render.py`)
=======================================================
Isolated inside `labs/active/autolab_v4_finish/` (does NOT touch `cosplaydad/cad/render.py`!).
Upgrades AutoLab V3's 3-panel audit plate to a **4-Panel Museum Audit Plate** including a
**TRUE 90° EDGE-ON DISTAL TAPER VIEW**:
  1. Hero Forged Bronze (`-16°, +6°` 3/4) — dark museum slate + AO crevice patina
  2. Honest Matte Clay (`+34°, +8°` opposite 3/4) — zero specular hiding
  3. **True Edge-On Distal Taper View** (`+90°, +1°` ortho-like 120mm lens, honest matte clay)
     — exposes blade distal taper, edge straightness, thickness transitions, leather tension & weld fillets!
  4. High-Craft Brushed Steel Macro (tight zoom on signature metalwork!)

Strictly caps `samples <= 44` and enforces 100% IDENTICAL shaders/lighting for apples-to-apples
Before vs After Blind A/B testing!
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


def _find_blender() -> str:
    root = Path(__file__).resolve().parents[3]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from cosplaydad.config import find_blender_exe

    return find_blender_exe()


def render_v4_batch(jobs: Sequence[Dict[str, Any]], samples: int = 40) -> List[Path]:
    """
    Render one or more V4 4-panel audit plates OR hero portraits in a SINGLE headless
    Blender 5.2 Cycles/OPTIX invocation.
    Each job dict:
      - `stl`: Path
      - `out`: Path
      - `mode`: "audit4" | "hero" | "macro_steel"
      - `macro_z_frac`: (z0, z1) e.g. (0.60, 0.99) for axe head, (0.05, 0.45) for sword hilt
      - `width`, `height`: full output size (default 2160x860 for audit4, 720x960 for hero)
      - `samples`: int (clamped <= 44!)
      - `edge_azim_deg`: float (default +90.0 for true edge-on distal taper)
    """
    clamped_samples = min(44, max(16, int(samples)))
    norm_jobs = []
    for j in jobs:
        sp = Path(str(j["stl"])).resolve()
        op = Path(str(j["out"])).resolve()
        op.parent.mkdir(parents=True, exist_ok=True)
        norm_jobs.append({
            "stl": str(sp),
            "out": str(op),
            "mode": str(j.get("mode", "audit4")),
            "macro_z_frac": list(j.get("macro_z_frac", [0.06, 0.44])),
            "macro_azim": float(j.get("macro_azim", -15.0)),
            "macro_elev": float(j.get("macro_elev", 9.0)),
            "edge_azim_deg": float(j.get("edge_azim_deg", 90.0)),
            "width": int(j.get("width", 2160 if j.get("mode", "audit4") == "audit4" else 720)),
            "height": int(j.get("height", 860 if j.get("mode", "audit4") == "audit4" else 960)),
            "samples": min(44, max(16, int(j.get("samples", clamped_samples)))),
            "split_angle_deg": float(j.get("split_angle_deg", 35.0)),
        })

    payload = {"batch": norm_jobs}
    cmd = [
        _find_blender(),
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
        raise RuntimeError(f"V4 Blender render failed (rc={res.returncode}):\n{res.stderr[-1800:]}")

    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int):
        for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
            if Path(fp).is_file():
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    outs: List[Path] = []
    for j in norm_jobs:
        op = Path(j["out"])
        if j["mode"] == "audit4":
            p_files = [op.with_name(f"{op.stem}_p{i}.png") for i in range(4)]
            if all(p.is_file() for p in p_files):
                imgs = [Image.open(p).convert("RGB") for p in p_files]
                # Variable widths: hero, clay, narrow edge-on distal taper, wide macro!
                tot_w = sum(im.width for im in imgs)
                ph = imgs[0].height
                hdr_h = 36
                sheet = Image.new("RGB", (tot_w, ph + hdr_h), (15, 18, 24))
                draw = ImageDraw.Draw(sheet)
                labels = [
                    "1. FORGED BRONZE (3/4)",
                    "2. HONEST MATTE CLAY (3/4)",
                    "3. EDGE-ON DISTAL TAPER",
                    "4. FORGED STEEL MACRO",
                ]
                f = _font(15)
                x = 0
                for idx, (im, lbl, tp) in enumerate(zip(imgs, labels, p_files)):
                    sheet.paste(im, (x, hdr_h))
                    draw.text((x + 12, 9), lbl, fill=(238, 242, 248) if idx != 2 else (132, 218, 255), font=f)
                    if idx > 0:
                        draw.line([(x, 0), (x, ph + hdr_h)], fill=(58, 68, 84), width=2)
                    x += im.width
                    tp.unlink(missing_ok=True)
                sheet.save(op)
        outs.append(op)
    return outs


def _build_material(bpy, kind: str):
    mat = bpy.data.materials.new(name=f"V4_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 14.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    if kind == "forged_bronze":
        mix.inputs["A"].default_value = (0.14, 0.11, 0.085, 1.0)
        mix.inputs["B"].default_value = (0.60, 0.51, 0.39, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.86
        bsdf.inputs["Roughness"].default_value = 0.27
    elif kind == "forged_steel":
        mix.inputs["A"].default_value = (0.11, 0.12, 0.15, 1.0)
        mix.inputs["B"].default_value = (0.70, 0.72, 0.76, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.89
        bsdf.inputs["Roughness"].default_value = 0.23
    else:  # Honest matte neutral studio clay (zero specular hiding!)
        mix.inputs["A"].default_value = (0.13, 0.14, 0.16, 1.0)
        mix.inputs["B"].default_value = (0.44, 0.45, 0.48, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def _render_job(job: Dict[str, Any]) -> None:
    import bpy  # type: ignore
    import mathutils  # type: ignore

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(job["samples"])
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
        bpy.ops.wm.stl_import(filepath=job["stl"])
    else:
        bpy.ops.import_mesh.stl(filepath=job["stl"])

    obj = [o for o in scene.objects if o.type == "MESH"][0]
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
    zmin, zmax = min(zs), max(zs)
    h_span = max(zmax - zmin, 10.0)
    x_span = max(max(xs) - min(xs), 10.0)
    y_span = max(max(ys) - min(ys), 10.0)
    xy_span = max(x_span, y_span)
    span = max(h_span, xy_span)
    obj.location = (-cx, -cy, -zmin)

    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new("CrispEdgeSplit", "EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(float(job["split_angle_deg"]))
    mod.use_edge_sharp = False

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.18

    world = bpy.data.worlds.new("V4World")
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
        direction = target_pt - mathutils.Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return ld, lo

    d = span * 1.9
    base_e = d * d * 4.5
    key_ld, key_lo = _add_area("KeyStrip", (-d * 0.95, -d * 0.90, h_span * 0.56), base_e * 2.5, span * 0.45, span * 1.35, (1.0, 0.96, 0.90))
    fill_ld, fill_lo = _add_area("FillStrip", (d * 1.15, -d * 0.65, h_span * 0.46), base_e * 0.72, span * 0.75, span * 1.25, (0.82, 0.90, 1.0))
    rim_ld, rim_lo = _add_area("RimStrip", (d * 0.60, d * 1.10, h_span * 0.54), base_e * 2.25, span * 0.50, span * 1.35, (1.0, 0.90, 0.78))
    top_ld, top_lo = _add_area("TopAccent", (0.0, -d * 0.35, h_span + d * 0.85), base_e * 0.55, span * 0.85, span * 0.85, (0.96, 0.98, 1.0))

    cam_data = bpy.data.cameras.new("V4Cam")
    cam_data.lens = 85.0
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.1, span * 0.002)
    cam_data.clip_end = max(12000.0, span * 30.0)
    cam_obj = bpy.data.objects.new("V4Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    def _aim(az_deg: float, el_deg: float, box_h: float, box_w: float, z_center: float, rw: int, rh: int, margin: float = 1.13, lens: float = 85.0, raking_edge: bool = False):
        cam_data.lens = lens
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(rw) / max(float(rh), 1.0)
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        dist_v = (0.5 * box_h * margin) / tan_v
        dist_h = (0.5 * box_w * margin) / tan_h
        dist = max(dist_v, dist_h) + (0.55 * x_span if raking_edge else 0.35 * xy_span)
        look = mathutils.Vector((0.0, 0.0, z_center))
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            look.z + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    mode = job["mode"]
    out_p = Path(job["out"])
    mat_bronze = _build_material(bpy, "forged_bronze")
    mat_clay = _build_material(bpy, "clay")
    mat_steel = _build_material(bpy, "forged_steel")

    if mode == "hero":
        obj.data.materials.clear()
        obj.data.materials.append(mat_bronze)
        if bg:
            bg.inputs["Color"].default_value = (0.025, 0.028, 0.036, 1.0)
            bg.inputs["Strength"].default_value = 0.36
        scene.render.resolution_x = job["width"]
        scene.render.resolution_y = job["height"]
        _aim(-16.0, 6.0, h_span, x_span * 1.06, h_span * 0.50, job["width"], job["height"], margin=1.12)
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        return

    if mode == "macro_steel":
        z0f, z1f = job["macro_z_frac"]
        bh = h_span * max(0.18, z1f - z0f)
        zc = h_span * 0.5 * (z0f + z1f)
        obj.data.materials.clear()
        obj.data.materials.append(mat_steel)
        if bg:
            bg.inputs["Color"].default_value = (0.028, 0.032, 0.042, 1.0)
            bg.inputs["Strength"].default_value = 0.40
        key_ld.energy = base_e * 2.75
        fill_ld.energy = base_e * 0.72
        rim_ld.energy = base_e * 2.35
        scene.render.resolution_x = job["width"]
        scene.render.resolution_y = job["height"]
        _aim(job["macro_azim"], job["macro_elev"], bh, max(x_span * 0.92, bh * 0.55), zc, job["width"], job["height"], margin=1.08, lens=95.0)
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        return

    # 4-panel Museum Audit Plate:
    # P0: Hero Forged Bronze 3/4   (26% width)
    # P1: Honest Matte Clay 3/4    (26% width)
    # P2: Edge-On Distal Taper     (18% width — ortho-like 125mm lens, +90° clay!)
    # P3: High-Craft Steel Macro   (30% width — zoomed raking highlight!)
    w_tot = int(job["width"])
    ph = int(job["height"])
    w0 = max(380, int(w_tot * 0.25))
    w1 = max(380, int(w_tot * 0.25))
    w2 = max(290, int(w_tot * 0.20))
    w3 = max(440, w_tot - w0 - w1 - w2)

    z0f, z1f = job["macro_z_frac"]
    bh_m = h_span * max(0.18, z1f - z0f)
    zc_m = h_span * 0.5 * (z0f + z1f)

    # Rotate key light slightly for the edge-on distal taper view so the razor bevel + thickness curve gleams clearly!
    panels = [
        (w0, mat_bronze, -16.0, 6.0, h_span, x_span * 1.06, h_span * 0.50, 1.12, 85.0, False, (0.026, 0.030, 0.038, 1.0), 0.36, 2.55, 0.72, 2.25, 0.55),
        (w1, mat_clay, 34.0, 8.0, h_span, x_span * 1.08, h_span * 0.50, 1.12, 85.0, False, (0.64, 0.67, 0.72, 1.0), 0.48, 2.20, 0.34, 1.55, 0.38),
        (w2, mat_clay, job["edge_azim_deg"], 1.0, h_span, max(y_span * 1.45, h_span * 0.14), h_span * 0.50, 1.10, 125.0, True, (0.58, 0.62, 0.68, 1.0), 0.46, 2.75, 0.45, 1.95, 0.52),
        (w3, mat_steel, job["macro_azim"], job["macro_elev"], bh_m, max(x_span * 0.95, bh_m * 0.62), zc_m, 1.08, 95.0, False, (0.028, 0.032, 0.042, 1.0), 0.40, 2.75, 0.74, 2.35, 0.60),
    ]
    for idx, (pw, mat, az, el, bh, bw, zc, mg, ln, is_edge, bg_c, bg_s, ke, fe, re, te) in enumerate(panels):
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        key_ld.energy = base_e * ke
        fill_ld.energy = base_e * fe
        rim_ld.energy = base_e * re
        top_ld.energy = base_e * te
        # Raking side-edge illumination specifically on Panel 3 edge-on distal taper!
        if is_edge:
            key_lo.location = (d * 1.15, -d * 0.78, h_span * 0.55)
            key_lo.rotation_euler = (target_pt - key_lo.location).to_track_quat("-Z", "Y").to_euler()
            rim_lo.location = (-d * 0.90, d * 0.95, h_span * 0.55)
            rim_lo.rotation_euler = (target_pt - rim_lo.location).to_track_quat("-Z", "Y").to_euler()
        else:
            key_lo.location = (-d * 0.95, -d * 0.90, h_span * 0.56)
            key_lo.rotation_euler = (target_pt - key_lo.location).to_track_quat("-Z", "Y").to_euler()
            rim_lo.location = (d * 0.60, d * 1.10, h_span * 0.54)
            rim_lo.rotation_euler = (target_pt - rim_lo.location).to_track_quat("-Z", "Y").to_euler()

        scene.render.resolution_x = pw
        scene.render.resolution_y = ph
        _aim(az, el, bh, bw, zc, pw, ph, margin=mg, lens=ln, raking_edge=is_edge)
        tp = out_p.with_name(f"{out_p.stem}_p{idx}.png")
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        payload = json.loads(sys.argv[sys.argv.index("--") + 1])
        for jb in payload.get("batch", []):
            _render_job(jb)
