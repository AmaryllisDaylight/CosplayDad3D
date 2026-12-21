#!/usr/bin/env python3
"""
GPU-Locked Headless Blender Cycles OPTIX Renderer (R3 Weta Workshop Upgrade)
============================================================================
Upgrades from R2 blind-jury feedback:
  - Deep studio reflection dome (`bg_gloss=0.32` instead of washed-out `1.35`!)
  - Real Weta Workshop two-tone forged metal shaders using BOTH `AmbientOcclusion`
    AND `Geometry.Pointiness` + fine micro-roughness noise:
      * `forged_bronze`: dark oiled gunmetal-iron recesses + burnished antique bronze bevels!
      * `forged_steel`:  dark oiled medieval iron recesses + gleaming silver-steel arrises!
      * `elven_gold`:    deep antique bronze-umber crevices + warm luminous champagne-gold crests!
  - Raking dramatic softbox lighting (zero flat plastic front wash!).
  - Optional `cutaway_mannequin_stl` so `P1` shoulder cutaway slices BOTH mannequin
    and armor cleanly on the exact same plane `Y = 4.0` to expose the true air gap!
"""

from __future__ import annotations

import contextlib
import json
import math
import msvcrt
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = ImageDraw = ImageFont = None  # type: ignore

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.config import find_blender_exe

LOCK_PATH = os.path.join(tempfile.gettempdir(), "cd3d_blender_gpu.lock")


@contextlib.contextmanager
def blender_gpu_lock(timeout_s: float = 900.0, poll_s: float = 1.5):
    t0 = time.time()
    fd = os.open(LOCK_PATH, os.O_CREAT | os.O_RDWR)
    locked = False
    try:
        waited_msg = False
        while True:
            try:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                locked = True
                break
            except OSError:
                if not waited_msg:
                    print(f"[GPU_LOCK] Waiting for {LOCK_PATH}...", flush=True)
                    waited_msg = True
                if time.time() - t0 > timeout_s:
                    raise TimeoutError(f"Timed out waiting for Blender GPU lock after {timeout_s}s")
                time.sleep(poll_s)
        yield
    finally:
        if locked:
            try:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        os.close(fd)


def _load_font(size: int = 18):
    for fp in (
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_wearable_jobs(jobs: List[Dict[str, Any]], samples: int = 36) -> None:
    samples = min(44, max(16, int(samples)))
    payload = {"jobs": jobs, "samples": samples}
    with tempfile.TemporaryDirectory() as td:
        p_json = Path(td) / "jobs.json"
        p_json.write_text(json.dumps(payload), encoding="utf-8")
        blender_exe = find_blender_exe()
        cmd = [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            str(p_json),
        ]
        with blender_gpu_lock():
            t0 = time.time()
            res = subprocess.run(cmd, capture_output=True, text=True)
            dt = time.time() - t0
            if res.returncode != 0:
                print("BLENDER STDOUT:\n", res.stdout[-2500:])
                print("BLENDER STDERR:\n", res.stderr[-2500:])
                raise RuntimeError(f"Blender render failed (rc={res.returncode})")
            print(f"[GPU_RENDER] Rendered {len(jobs)} wearable job(s) @ {samples} spp in {dt:.1f}s", flush=True)


def compose_wearable_audit_plate(
    out_prefix: Path,
    plate_out: Path,
    title: str = "",
    target_concept_img: Optional[Path] = None,
    qa_json: Optional[Dict[str, Any]] = None,
) -> Path:
    tw, th = 520, 520
    pad = 10
    hdr = 42 if title else 8
    ftr = 36 if qa_json else 8
    W = 4 * tw + 5 * pad
    H = hdr + 2 * th + 3 * pad + ftr
    sheet = Image.new("RGB", (W, H), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    f_hdr, f_lbl, f_sm = _load_font(20), _load_font(15), _load_font(14)

    if title:
        draw.text((16, 10), title, fill=(244, 218, 146), font=f_hdr)

    def _paste_tile(col: int, row: int, img_path: Optional[Path], label: str, border=(68, 80, 102)):
        x = pad + col * (tw + pad)
        y = hdr + pad + row * (th + pad)
        draw.rectangle([x, y, x + tw, y + th], fill=(18, 22, 30), outline=border, width=2)
        if img_path and Path(img_path).is_file():
            im = Image.open(img_path).convert("RGB")
            sc = min((tw - 6) / im.width, (th - 30) / im.height)
            nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
            sheet.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), (x + (tw - nw) // 2, y + 26 + (th - 28 - nh) // 2))
        draw.rectangle([x + 1, y + 1, x + tw - 1, y + 24], fill=(24, 29, 39))
        draw.text((x + 10, y + 4), label, fill=(212, 222, 238), font=f_lbl)

    p = Path(out_prefix)
    _paste_tile(0, 0, Path(f"{p}_hero_front.png"), "HERO FRONT (METAL)")
    _paste_tile(1, 0, Path(f"{p}_hero_34.png"), "HERO 3/4 (METAL)")
    _paste_tile(2, 0, Path(f"{p}_clay_side.png"), "SIDE AUDIT (MATTE CLAY)")
    _paste_tile(3, 0, Path(f"{p}_clay_rear.png"), "REAR AUDIT (MATTE CLAY)")

    _paste_tile(0, 1, target_concept_img, "TARGET CONCEPT", border=(216, 174, 88))
    _paste_tile(1, 1, Path(f"{p}_fit_front.png"), "SEATED MANNEQUIN FIT", border=(74, 178, 128))
    _paste_tile(2, 1, Path(f"{p}_fit_cutaway.png"), "CUTAWAY CLEARANCE", border=(74, 178, 128))
    _paste_tile(3, 1, Path(f"{p}_fit_inner.png"), "INNER BORE / BLIND STRAPS", border=(92, 152, 222))

    if qa_json:
        wt = qa_json.get("wall_thickness", {})
        status = "PASS" if qa_json.get("ergonomics_pass") else f"FAIL ({'; '.join(qa_json.get('issues', []))})"
        col_st = (98, 228, 152) if qa_json.get("ergonomics_pass") else (255, 118, 118)
        line = (
            f"QA: {status}   |   Tris: {qa_json.get('triangles', 0):,}   |   "
            f"Open/NM/Isl: {qa_json.get('open_edges',0)}/{qa_json.get('nonmanifold_edges',0)}/{qa_json.get('islands',0)}   |   "
            f"Clash: {qa_json.get('intersection_mm3',0):.4f} mm3   |   "
            f"MinClr: {qa_json.get('min_covered_clearance_mm',0):.1f} mm   |   "
            f"ShellWall p05/med: {wt.get('shell_p05_mm',wt.get('p05_mm',0)):.2f}/{wt.get('median_mm',0):.2f} mm"
        )
        draw.text((16, H - 28), line, fill=col_st, font=f_sm)

    plate_out = Path(plate_out)
    plate_out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(plate_out, quality=92)
    return plate_out


def compose_blind_wearable_jury_plate(
    out_prefix: Path,
    plate_out: Path,
    target_concept_img: Optional[Path] = None,
) -> Path:
    tw, th = 440, 440
    pad, hdr = 10, 38
    p = Path(out_prefix)
    items: List[Tuple[Optional[Path], str]] = []
    if target_concept_img:
        items.append((target_concept_img, "TARGET CONCEPT"))
    items.extend([
        (Path(f"{p}_hero_34.png"), "3D HERO 3/4"),
        (Path(f"{p}_hero_front.png"), "3D HERO FRONT"),
        (Path(f"{p}_clay_side.png"), "MATTE CLAY SIDE"),
        (Path(f"{p}_clay_rear.png"), "MATTE CLAY REAR"),
        (Path(f"{p}_fit_front.png"), "SEATED MANNEQUIN FIT"),
        (Path(f"{p}_fit_cutaway.png"), "MANNEQUIN FIT CUTAWAY"),
        (Path(f"{p}_fit_inner.png"), "INNER BORE / STRAP BRIDGES"),
    ])
    cols = 4
    rows = (len(items) + cols - 1) // cols
    W = cols * tw + (cols + 1) * pad
    H = hdr + rows * th + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 10), "BLIND STANDALONE ARMOR AUDIT  (NO VERSION / NO PRIOR SCORES)", fill=(244, 218, 146), font=_load_font(17))
    f_lbl = _load_font(14)
    for i, (ip, lbl) in enumerate(items):
        c, r = i % cols, i // cols
        x = pad + c * (tw + pad)
        y = hdr + pad + r * (th + pad)
        draw.rectangle([x, y, x + tw, y + th], fill=(18, 22, 30), outline=(72, 84, 104), width=2)
        if ip and Path(ip).is_file():
            im = Image.open(ip).convert("RGB")
            sc = min((tw - 6) / im.width, (th - 28) / im.height)
            nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
            sheet.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), (x + (tw - nw) // 2, y + 24 + (th - 26 - nh) // 2))
        draw.text((x + 10, y + 4), lbl, fill=(208, 220, 236), font=f_lbl)
    plate_out = Path(plate_out)
    plate_out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(plate_out, quality=92)
    return plate_out


def compose_blind_wearable_ab(
    prefix_prev: Path,
    prefix_curr: Path,
    target_concept_img: Optional[Path],
    out_path: Path,
    key_out_path: Path,
    seed: int = 101,
) -> Dict[str, Any]:
    import random

    rng = random.Random(seed)
    cands = [("prev", Path(prefix_prev)), ("curr", Path(prefix_curr))]
    rng.shuffle(cands)
    mapping = {"A": cands[0][0], "B": cands[1][0]}

    tw, th, pad, hdr, concept_w = 390, 410, 10, 42, 390
    W = concept_w + pad + 4 * tw + 5 * pad
    H = hdr + 2 * (th + 28 + pad) + pad
    sheet = Image.new("RGB", (W, H), (12, 15, 21))
    draw = ImageDraw.Draw(sheet)
    f_hdr, f_lbl = _load_font(19), _load_font(16)
    draw.text((16, 10), "BLIND SHUFFLED COMPARISON — WHICH OPTION IS SUPERIOR WETA MUSEUM ARMOR?", fill=(246, 222, 150), font=f_hdr)

    if target_concept_img and Path(target_concept_img).is_file():
        draw.rectangle([pad, hdr, pad + concept_w, H - pad], outline=(218, 178, 92), width=2)
        draw.text((pad + 12, hdr + 8), "TARGET CONCEPT", fill=(246, 222, 150), font=f_lbl)
        ci = Image.open(target_concept_img).convert("RGB")
        sc = min((concept_w - 14) / ci.width, (H - hdr - pad * 2 - 40) / ci.height)
        nw, nh = max(1, int(ci.width * sc)), max(1, int(ci.height * sc))
        sheet.paste(ci.resize((nw, nh), Image.Resampling.LANCZOS), (pad + (concept_w - nw) // 2, hdr + 34 + (H - hdr - pad * 2 - 40 - nh) // 2))

    for row, (ltr, (_, pref)) in enumerate(zip(["A", "B"], cands)):
        ry = hdr + row * (th + 28 + pad)
        rx = pad + concept_w + pad
        bcol = (80, 185, 255) if ltr == "A" else (255, 165, 80)
        draw.rectangle([rx, ry, rx + 120, ry + 26], fill=bcol)
        draw.text((rx + 14, ry + 4), f"OPTION {ltr}", fill=(12, 15, 21), font=f_lbl)
        draw.text((rx + 135, ry + 6), "Hero 3/4  |  Hero Front  |  Matte Clay Side  |  Cutaway Fit", fill=(182, 194, 214), font=_load_font(13))
        for col, suf in enumerate(["_hero_34.png", "_hero_front.png", "_clay_side.png", "_fit_cutaway.png"]):
            x = rx + col * (tw + pad)
            y = ry + 28
            draw.rectangle([x, y, x + tw, y + th], fill=(18, 22, 30), outline=(72, 84, 106), width=2)
            fp = Path(f"{pref}{suf}")
            if fp.is_file():
                im = Image.open(fp).convert("RGB")
                sc = min((tw - 4) / im.width, (th - 4) / im.height)
                nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
                sheet.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), (x + (tw - nw) // 2, y + (th - nh) // 2))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    key = {"sheet_path": str(out_path), "seed": seed, "options": mapping, "reverse": {v: k for k, v in mapping.items()}}
    Path(key_out_path).write_text(json.dumps(key, indent=2), encoding="utf-8")
    return key


# ==============================================================================
# BLENDER INNER SCRIPT — WETA WORKSHOP SHADERS & RAKING MUSEUM LIGHTING
# ==============================================================================
def _make_forged_metal_shader(bpy, col_crevice, col_mid, col_edge, rough_min, rough_max, metallic=0.92, ao_dist=18.0, noise_scale=0.14):
    mat = bpy.data.materials.new(name="CD3D_Forged")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ramp_p = nt.nodes.new("ShaderNodeValToRGB")
    ramp_p.color_ramp.elements[0].position = 0.48
    ramp_p.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_p.color_ramp.elements[1].position = 0.56
    ramp_p.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs["Pointiness"], ramp_p.inputs["Fac"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62

    # Base AO mix: oxidized crevice patina <-> rich burnished mid metal
    mix1 = nt.nodes.new("ShaderNodeMix")
    mix1.data_type = "RGBA"
    mix1.inputs["A"].default_value = col_crevice
    mix1.inputs["B"].default_value = col_mid
    ao_pow = nt.nodes.new("ShaderNodeMath")
    ao_pow.operation = "POWER"
    ao_pow.inputs[1].default_value = 1.25
    nt.links.new(ao.outputs["AO"], ao_pow.inputs[0])
    nt.links.new(ao_pow.outputs["Value"], mix1.inputs["Factor"])

    # Edge wear / forged bevel highlights driven by true 3D Pointiness!
    mix2 = nt.nodes.new("ShaderNodeMix")
    mix2.data_type = "RGBA"
    mix2.inputs["B"].default_value = col_edge
    nt.links.new(ramp_p.outputs["Color"], mix2.inputs["Factor"])
    nt.links.new(mix1.outputs["Result"], mix2.inputs["A"])
    nt.links.new(mix2.outputs["Result"], bsdf.inputs["Base Color"])

    # Subtle forged surface micro-roughness breakup (kills plastic uniform sheen!)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    # Tiny micro-bump for authentic hand-forged metallic surface breakup!
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.35
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_material(bpy, kind: str):
    if kind == "forged_bronze":
        # Rich Weta Dwarven iron-steel panels w/ warm burnished antiqued bronze ridges & sharp AO!
        return _make_forged_metal_shader(
            bpy,
            col_crevice=(0.055, 0.048, 0.044, 1.0),
            col_mid=(0.40, 0.36, 0.31, 1.0),
            col_edge=(0.86, 0.65, 0.39, 1.0),
            rough_min=0.20, rough_max=0.40, metallic=0.92, ao_dist=12.0, noise_scale=0.14,
        )
    elif kind == "forged_steel":
        # Gleaming antique Gothic cathedral silver-steel (bright crisp lancets & rose window!)
        return _make_forged_metal_shader(
            bpy,
            col_crevice=(0.14, 0.15, 0.175, 1.0),
            col_mid=(0.64, 0.66, 0.70, 1.0),
            col_edge=(0.94, 0.96, 0.99, 1.0),
            rough_min=0.18, rough_max=0.34, metallic=0.90, ao_dist=8.5, noise_scale=0.15,
        )
    elif kind == "elven_gold":
        # Luminous Rivendell champagne-bronze / pale brushed gold!
        return _make_forged_metal_shader(
            bpy,
            col_crevice=(0.16, 0.11, 0.055, 1.0),
            col_mid=(0.74, 0.61, 0.38, 1.0),
            col_edge=(0.98, 0.88, 0.64, 1.0),
            rough_min=0.16, rough_max=0.32, metallic=0.91, ao_dist=10.5, noise_scale=0.17,
        )

    mat = bpy.data.materials.new(name=f"CD3D_Wearable_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if kind == "mannequin":
        bsdf.inputs["Base Color"].default_value = (0.72, 0.41, 0.33, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.66
    elif kind == "cutaway_armor":
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 12.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (0.16, 0.38, 0.48, 1.0)
        mix.inputs["B"].default_value = (0.58, 0.88, 0.98, 1.0)
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.18
        bsdf.inputs["Roughness"].default_value = 0.42
    else:  # clay
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 15.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (0.13, 0.14, 0.16, 1.0)
        mix.inputs["B"].default_value = (0.50, 0.51, 0.54, 1.0)
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.58
    return mat


def _apply_smooth_crease(obj, angle_deg: float = 34.0):
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(angle_deg)
    mod.use_edge_sharp = False


def _run_blender(payload_path: str) -> None:
    import bpy
    import mathutils

    data = json.loads(Path(payload_path).read_text(encoding="utf-8"))
    samples = int(data["samples"])

    for job in data["jobs"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.025
        scene.cycles.max_bounces = 6
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 3
        scene.view_settings.view_transform = "AgX"
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass

        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = (d.type == dev_type or d.type == "CPU")
                if any(d.type == dev_type for d in prefs.devices):
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                pass

        vw, vh = job.get("view_size", [640, 640])
        scene.render.resolution_x = int(vw)
        scene.render.resolution_y = int(vh)
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"

        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        world.use_nodes = True
        nt_w = world.node_tree
        nt_w.nodes.clear()
        lp = nt_w.nodes.new("ShaderNodeLightPath")
        bg_cam = nt_w.nodes.new("ShaderNodeBackground")
        bg_gloss = nt_w.nodes.new("ShaderNodeBackground")
        bg_gloss.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
        bg_gloss.inputs["Strength"].default_value = 0.34
        mix_w = nt_w.nodes.new("ShaderNodeMixShader")
        out_w = nt_w.nodes.new("ShaderNodeOutputWorld")
        nt_w.links.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
        nt_w.links.new(bg_gloss.outputs["Background"], mix_w.inputs[1])
        nt_w.links.new(bg_cam.outputs["Background"], mix_w.inputs[2])
        nt_w.links.new(mix_w.outputs["Shader"], out_w.inputs["Surface"])

        def _imp(path_s: str, name: str):
            bpy.ops.wm.stl_import(filepath=path_s)
            o = bpy.context.selected_objects[0]
            o.name = name
            return o

        armor = _imp(job["armor_stl"], "Armor")
        _apply_smooth_crease(armor, 34.0)
        cutaway = _imp(job["cutaway_stl"], "Cutaway") if job.get("cutaway_stl") and Path(job["cutaway_stl"]).is_file() else None
        if cutaway:
            _apply_smooth_crease(cutaway, 32.0)
        mann = _imp(job["mannequin_stl"], "Mannequin") if job.get("mannequin_stl") and Path(job["mannequin_stl"]).is_file() else None
        if mann:
            _apply_smooth_crease(mann, 48.0)
        mann_cut = _imp(job["cutaway_mannequin_stl"], "MannequinCut") if job.get("cutaway_mannequin_stl") and Path(job["cutaway_mannequin_stl"]).is_file() else None
        if mann_cut:
            _apply_smooth_crease(mann_cut, 48.0)

        mat_hero = _make_material(bpy, job.get("material", "forged_bronze"))
        mat_clay = _make_material(bpy, "clay")
        mat_mann = _make_material(bpy, "mannequin")
        mat_cut = _make_material(bpy, "cutaway_armor")
        if mann:
            mann.data.materials.clear(); mann.data.materials.append(mat_mann)
        if mann_cut:
            mann_cut.data.materials.clear(); mann_cut.data.materials.append(mat_mann)
        if cutaway:
            cutaway.data.materials.clear(); cutaway.data.materials.append(mat_cut)

        cx, cy, cz = job["center"]
        extent = float(job["extent"])
        center_v = mathutils.Vector((cx, cy, cz))

        def _add_light(name: str, off, energy: float, size: float, col=(1.0, 1.0, 1.0)):
            ld = bpy.data.lights.new(name=name, type="AREA")
            ld.energy = energy * ((extent / 280.0) ** 2)
            ld.size = size * (extent / 280.0)
            ld.color = col
            lo = bpy.data.objects.new(name, ld)
            bpy.context.collection.objects.link(lo)
            lo.location = center_v + mathutils.Vector(off) * (extent / 280.0)
            lo.rotation_euler = (center_v - lo.location).to_track_quat("-Z", "Y").to_euler()

        # Dramatic raking museum studio rig (high highlight-to-shadow ratio so metallic bevels SPARKLE!)
        _add_light("KeyWarm", (-360, -480, 390), 340000, 290, (1.0, 0.94, 0.85))
        _add_light("FillCool", (460, -340, 160), 78000, 420, (0.78, 0.88, 1.0))
        _add_light("SideRakeR", (540, 80, 240), 160000, 280, (0.86, 0.92, 1.0))
        _add_light("SideRakeL", (-520, 60, 200), 120000, 320, (1.0, 0.92, 0.82))
        _add_light("TopSpot", (0, -80, 620), 95000, 420, (1.0, 0.98, 0.95))
        _add_light("RimL", (-360, 460, 320), 260000, 240, (1.0, 0.90, 0.76))
        _add_light("RimR", (360, 460, 240), 220000, 240, (0.74, 0.86, 1.0))

        cam_d = bpy.data.cameras.new("Cam")
        cam_d.lens = 72.0
        cam_d.clip_start = 1.0
        cam_d.clip_end = 10000.0
        cam = bpy.data.objects.new("Cam", cam_d)
        bpy.context.collection.objects.link(cam)
        scene.camera = cam

        def _aim(az_deg: float, el_deg: float, dist_mult: float = 2.60):
            az, el = math.radians(az_deg), math.radians(el_deg)
            d = extent * dist_mult
            cam.location = center_v + mathutils.Vector((d * math.cos(el) * math.sin(az), -d * math.cos(el) * math.cos(az), d * math.sin(el)))
            cam.rotation_euler = (center_v - cam.location).to_track_quat("-Z", "Y").to_euler()

        pref = job["out_prefix"]
        f_az = float(job.get("front_az", 0.0))
        h34_az = float(job.get("hero_34_az", -34.0))
        c_az = float(job.get("cutaway_cam_az", -90.0))
        c_el = float(job.get("cutaway_cam_el", 5.0))
        i_az = float(job.get("fit_inner_az", 180.0))
        i_el = float(job.get("fit_inner_el", -24.0))
        d_m = float(job.get("dist_mult", 2.55))

        def _shot(suffix: str, az: float, el: float, mat, show_armor: bool, show_cut: bool, show_mann: bool, show_mann_cut: bool, bg_col, gloss_s: float, dm=None):
            armor.hide_render = not show_armor
            if cutaway:
                cutaway.hide_render = not show_cut
            if mann:
                mann.hide_render = not show_mann
            if mann_cut:
                mann_cut.hide_render = not show_mann_cut
            if show_armor:
                armor.data.materials.clear(); armor.data.materials.append(mat)
            bg_cam.inputs["Color"].default_value = bg_col
            bg_cam.inputs["Strength"].default_value = 1.0
            bg_gloss.inputs["Strength"].default_value = gloss_s
            _aim(az, el, dist_mult=(d_m if dm is None else dm))
            scene.render.filepath = f"{pref}{suffix}"
            bpy.ops.render.render(write_still=True)

        dark_bg = (0.020, 0.024, 0.032, 1.0)
        light_bg = (0.86, 0.87, 0.89, 1.0)
        fit_bg = (0.055, 0.068, 0.088, 1.0)

        _shot("_hero_front.png", f_az, 5.0, mat_hero, True, False, False, False, dark_bg, 0.34)
        _shot("_hero_34.png", h34_az, 11.0, mat_hero, True, False, False, False, dark_bg, 0.34)
        _shot("_clay_side.png", f_az - 90.0, 6.0, mat_clay, True, False, False, False, light_bg, 0.85)
        _shot("_clay_rear.png", f_az + 180.0, 9.0, mat_clay, True, False, False, False, light_bg, 0.85)
        if mann:
            _shot("_fit_front.png", h34_az, 10.0, mat_hero, True, False, True, False, fit_bg, 0.36, dm=d_m * 1.12)
        if cutaway and (mann_cut or mann):
            use_mc = mann_cut is not None
            _shot("_fit_cutaway.png", c_az, c_el, mat_cut, False, True, (not use_mc), use_mc, fit_bg, 0.55, dm=d_m * 1.06)
        _shot("_fit_inner.png", i_az, i_el, mat_clay, True, False, False, False, light_bg, 0.85, dm=d_m * 0.96)


if __name__ == "__main__":
    if "--" in sys.argv:
        _run_blender(sys.argv[sys.argv.index("--") + 1])
