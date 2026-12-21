#!/usr/bin/env python3
"""
AutoLab V4 Organic Studio Cycles/OPTIX Renderer (`organic_studio_render.py`)
=============================================================================
Dedicated isolated studio renderer (never modifies `cosplaydad/cad/render.py`!)
tuned specifically for organic & figurative collector props:
  - Always <= 44 Cycles samples (respects parallel multi-chat GPU budgets!).
  - Supports 3 material aesthetics: `forged_bronze` (Dagger), `forged_steel` (Wolf Hammer),
    `aged_bone_bronze` (Druid Staff Head — warm museum ivory-bone with crevice AO patina!).
  - Outputs:
      1. `*_Hero.png` (portrait 720x960 hero render)
      2. `*_Audit3P.png` (1680x900 3-panel: Hero | Honest Matte Clay | Tight Anatomical Macro)
      3. `*_StandalonePlate.png` (2080x960 apples-to-apples Weta Jury confirmation plate:
         Target Concept | Metallic Hero | 3-Angle Matte Clay Audit — matching AutoLab V3!)
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break


def _make_material(bpy, kind: str):
    mat = bpy.data.materials.new(name=f"V4Organic_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 16.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    if kind == "forged_bronze":
        mix.inputs["A"].default_value = (0.12, 0.09, 0.065, 1.0)
        mix.inputs["B"].default_value = (0.63, 0.52, 0.37, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.87
        bsdf.inputs["Roughness"].default_value = 0.25
    elif kind == "forged_steel":
        mix.inputs["A"].default_value = (0.13, 0.145, 0.175, 1.0)
        mix.inputs["B"].default_value = (0.76, 0.78, 0.82, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.28
    elif kind == "aged_bone":
        mix.inputs["A"].default_value = (0.18, 0.13, 0.09, 1.0)
        mix.inputs["B"].default_value = (0.76, 0.70, 0.59, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.08
        bsdf.inputs["Roughness"].default_value = 0.44
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.08
    else:  # honest matte neutral studio clay exposing every ridge, seam, and fillet!
        mix.inputs["A"].default_value = (0.13, 0.14, 0.16, 1.0)
        mix.inputs["B"].default_value = (0.48, 0.49, 0.52, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.58
    return mat


def _apply_shading(bpy, obj, split_angle_deg: float = 38.0) -> None:
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new(name="CrispEdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = False


def _run_job_inside_blender(bpy, mathutils, job: Dict[str, object]) -> None:
    stl_path = Path(str(job["stl"]))
    out_prefix = Path(str(job["out_prefix"]))
    hero_mat_kind = str(job.get("hero_material", "forged_bronze"))
    macro_z_lo = float(job.get("macro_z_lo", 0.20))
    macro_z_hi = float(job.get("macro_z_hi", 0.55))
    macro_az = float(job.get("macro_az", -14.0))
    macro_el = float(job.get("macro_el", 10.0))
    samples = min(44, max(8, int(job.get("samples", 36))))
    render_standalone = bool(job.get("render_standalone", False))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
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
    obj = objs[0]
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
    _apply_shading(bpy, obj, split_angle_deg=38.0)

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.16

    world = bpy.data.worlds.new("V4OrganicWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    target_pt = mathutils.Vector((0.0, 0.0, h_span * 0.50))

    def _add_area(name, loc, energy, sx, sy, color=(1.0, 1.0, 1.0)):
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

    d = span * 1.9
    base_e = d * d * 4.4
    key_ld = _add_area("Key", (-d * 0.92, -d * 0.92, h_span * 0.58), base_e * 2.6, span * 0.48, span * 1.35, (1.0, 0.96, 0.90))
    fill_ld = _add_area("Fill", (d * 1.15, -d * 0.65, h_span * 0.44), base_e * 0.72, span * 0.80, span * 1.25, (0.82, 0.90, 1.0))
    rim_ld = _add_area("Rim", (d * 0.58, d * 1.12, h_span * 0.54), base_e * 2.25, span * 0.52, span * 1.35, (1.0, 0.90, 0.78))
    top_ld = _add_area("Top", (0.0, -d * 0.35, h_span + d * 0.85), base_e * 0.58, span * 0.85, span * 0.85, (0.96, 0.98, 1.0))

    cam_data = bpy.data.cameras.new("OrgCam")
    cam_data.lens = 82.0
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.1, span * 0.002)
    cam_data.clip_end = max(12000.0, span * 25.0)
    cam_obj = bpy.data.objects.new("OrgCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    def _aim(az_deg, el_deg, box_h, box_w, z_center, rw, rh, margin=1.13):
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(rw) / max(float(rh), 1.0)
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        dist = max((0.5 * box_h * margin) / tan_v, (0.5 * box_w * margin) / tan_h) + 0.38 * xy_span
        look = mathutils.Vector((0.0, 0.0, z_center))
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            look.z + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    mat_hero = _make_material(bpy, hero_mat_kind)
    mat_clay = _make_material(bpy, "clay")

    def _render_one(fname_suffix, mat, az, el, bh, bw, zc, rw, rh, margin, bg_c, bg_s, ke, fe, re, te):
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        key_ld.energy = base_e * ke
        fill_ld.energy = base_e * fe
        rim_ld.energy = base_e * re
        top_ld.energy = base_e * te
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        _aim(az, el, bh, bw, zc, rw, rh, margin=margin)
        scene.render.filepath = str(out_prefix.with_name(f"{out_prefix.name}{fname_suffix}.png"))
        bpy.ops.render.render(write_still=True)

    mz_c = h_span * 0.5 * (macro_z_lo + macro_z_hi)
    mz_h = max(h_span * (macro_z_hi - macro_z_lo), h_span * 0.24)
    # 1. Portrait Hero (used for Evolution Strips & Galleries!)
    _render_one("_Hero", mat_hero, -14.0, 6.0, h_span, x_span * 1.06, h_span * 0.50, 720, 960, 1.13,
                (0.025, 0.029, 0.036, 1.0), 0.36, 2.55, 0.72, 2.25, 0.58)
    # 2. 3-Panel Audit Raw Tiles (Hero | Honest Matte Clay | Tight Macro!)
    _render_one("_p0", mat_hero, -15.0, 6.0, h_span, x_span * 1.06, h_span * 0.50, 560, 900, 1.13,
                (0.026, 0.030, 0.038, 1.0), 0.36, 2.55, 0.72, 2.25, 0.58)
    _render_one("_p1", mat_clay, 32.0, 8.0, h_span, xy_span * 1.08, h_span * 0.50, 560, 900, 1.13,
                (0.86, 0.88, 0.90, 1.0), 0.48, 2.15, 0.34, 1.35, 0.36)
    _render_one("_p2", mat_hero, macro_az, macro_el, mz_h, x_span * 1.04, mz_c, 560, 900, 1.08,
                (0.028, 0.032, 0.042, 1.0), 0.38, 2.75, 0.92, 2.35, 0.68)
    if render_standalone:
        # Extra 3-angle matte clay shots for the apples-to-apples Weta Standalone Jury plate!
        _render_one("_c_front", mat_clay, 0.0, 4.0, h_span, x_span * 1.04, h_span * 0.50, 420, 820, 1.12,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.0, 0.36, 1.25, 0.35)
        _render_one("_c_side", mat_clay, 74.0, 8.0, h_span, max(y_span, x_span * 0.65), h_span * 0.50, 420, 820, 1.12,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.0, 0.36, 1.25, 0.35)
        _render_one("_c_macro", mat_clay, macro_az, macro_el, mz_h, x_span * 1.02, mz_c, 480, 820, 1.06,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.25, 0.38, 1.45, 0.40)


def _fit(im, tw: int, th: int, bg=(18, 21, 28)):
    from PIL import Image

    im = im.convert("RGB")
    sc = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    t = Image.new("RGB", (tw, th), bg)
    t.paste(r, ((tw - nw) // 2, (th - nh) // 2))
    return t


def _font(sz: int = 16):
    from PIL import ImageFont

    for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        if Path(fp).is_file():
            return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()


def render_organic_batch(jobs: Sequence[Dict[str, object]], samples: int = 36) -> List[Path]:
    """Render one or more organic STLs in a single headless Blender OPTIX process."""
    from PIL import Image, ImageDraw
    from cosplaydad.config import find_blender_exe

    norm_jobs = []
    for j in jobs:
        op = Path(str(j["out_prefix"])).resolve()
        op.parent.mkdir(parents=True, exist_ok=True)
        norm_jobs.append({**j, "stl": str(Path(str(j["stl"])).resolve()), "out_prefix": str(op), "samples": min(44, samples)})

    payload = {"batch": norm_jobs}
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
        raise RuntimeError(f"Blender organic batch render failed:\n{res.stderr[-1600:]}\n{res.stdout[-800:]}")

    out_audits: List[Path] = []
    for j in norm_jobs:
        op = Path(str(j["out_prefix"]))
        p_files = [op.with_name(f"{op.name}_p{i}.png") for i in range(3)]
        if all(p.is_file() for p in p_files):
            imgs = [Image.open(p).convert("RGB") for p in p_files]
            pw, ph = imgs[0].size
            hdr_h = 34
            sheet = Image.new("RGB", (pw * 3, ph + hdr_h), (16, 19, 24))
            draw = ImageDraw.Draw(sheet)
            labels = [
                f"1. HERO {str(j.get('hero_material', 'BRONZE')).upper()} (3/4)",
                "2. HONEST MATTE CLAY (OBLIQUE 32 DEG)",
                "3. ANATOMICAL & RELIEF MACRO",
            ]
            f = _font(15)
            for idx, (im, lbl, tp) in enumerate(zip(imgs, labels, p_files)):
                sheet.paste(im, (idx * pw, hdr_h))
                draw.text((idx * pw + 12, 9), lbl, fill=(235, 240, 248), font=f)
                if idx > 0:
                    draw.line([(idx * pw, 0), (idx * pw, ph + hdr_h)], fill=(52, 60, 74), width=2)
                tp.unlink(missing_ok=True)
            aud_p = op.with_name(f"{op.name}_Audit3P.png")
            sheet.save(aud_p)
            out_audits.append(aud_p)

        # Compose 2080x960 apples-to-apples Standalone Jury Plate if requested!
        if j.get("render_standalone") and j.get("concept_img"):
            cf = op.with_name(f"{op.name}_c_front.png")
            cs = op.with_name(f"{op.name}_c_side.png")
            cm = op.with_name(f"{op.name}_c_macro.png")
            hp = op.with_name(f"{op.name}_Hero.png")
            if all(p.is_file() for p in (cf, cs, cm, hp)):
                plate = Image.new("RGB", (2080, 960), (14, 17, 23))
                d = ImageDraw.Draw(plate)
                fh = _font(20)
                fs = _font(14)
                d.text((20, 12), "TARGET CONCEPT REFERENCE", fill=(246, 222, 150), font=fh)
                d.text((540, 12), "METALLIC / BONE HERO RENDER", fill=(120, 210, 255), font=fh)
                d.text((1060, 12), "3-ANGLE HONEST MATTE CLAY AUDIT (FRONT | SIDE 74 DEG | MACRO)", fill=(220, 226, 236), font=fh)
                plate.paste(_fit(Image.open(str(j["concept_img"])), 500, 890, (18, 21, 28)), (16, 48))
                plate.paste(_fit(Image.open(hp), 500, 890, (18, 21, 28)), (532, 48))
                # Right 3-angle clay audit strip (exact matching aspect ratio -> zero ugly letterbox bars!)
                plate.paste(_fit(Image.open(cf), 330, 870, (206, 210, 216)), (1052, 58))
                plate.paste(_fit(Image.open(cs), 330, 870, (206, 210, 216)), (1390, 58))
                plate.paste(_fit(Image.open(cm), 336, 870, (206, 210, 216)), (1728, 58))
                d.text((1062, 932), "FRONT CLAY", fill=(178, 188, 204), font=fs)
                d.text((1400, 932), "SIDE PROFILE CLAY", fill=(178, 188, 204), font=fs)
                d.text((1738, 932), "ANATOMY MACRO CLAY", fill=(178, 188, 204), font=fs)
                st_p = op.with_name(f"{op.name}_StandalonePlate.png")
                plate.save(st_p)
                for tp in (cf, cs, cm):
                    tp.unlink(missing_ok=True)
    return out_audits


if __name__ == "__main__" and "--" in sys.argv:
    import bpy  # type: ignore
    import mathutils  # type: ignore

    payload = json.loads(sys.argv[sys.argv.index("--") + 1])
    for job in payload["batch"]:
        _run_job_inside_blender(bpy, mathutils, job)
