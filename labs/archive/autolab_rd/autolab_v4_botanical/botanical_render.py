#!/usr/bin/env python3
"""
AutoLab V4 Arcane Botanical & EmberCore Lighting Studio Renderer (`botanical_render.py`)
========================================================================================
Isolated headless Blender Cycles/OPTIX renderer enforcing ALL GPU & parallel safety rules:
  - Wraps EVERY Blender OPTIX call in a strict Windows file lock around
    `os.path.join(tempfile.gettempdir(), "cd3d_blender_gpu.lock")` with wait/retry
    and guaranteed release in `finally:` (zero VRAM OOM across parallel chats!).
  - Caps samples <= 44 (dev renders 32-36, finals <= 44).
  - Never modifies `cosplaydad/cad/render.py`!
  - Multi-part rendering for translucent backlit crystal cores:
      1. `*_Hero.png`           : Dramatic backlit Weta museum hero (body material + glowing refractive crystal!)
      2. `*_Audit3P.png`        : 3-Panel Studio Audit (Hero Backlit 3/4 | Honest Matte Clay 3/4 | Macro Detail)
      3. `*_Clay4View.png`      : 2x2 Honest Matte Clay Turnaround (Front | 3/4 | Side | Top-Oblique)
      4. `*_StandalonePlate.png`: 2080x960 apples-to-apples Weta Jury Confirmation Plate:
                                  [Target Concept | Backlit Hero | 3-Angle Matte Clay Audit (Front | Side | Top/Macro)]
"""

from __future__ import annotations

import contextlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = ImageDraw = ImageFont = None  # type: ignore[assignment]

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break


LOCK_PATH = os.path.join(tempfile.gettempdir(), "cd3d_blender_gpu.lock")


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            res = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=4,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return str(pid) in (res.stdout or "")
        except Exception:
            return True
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


@contextlib.contextmanager
def acquire_gpu_lock(timeout_s: float = 900.0, stale_s: float = 360.0):
    """Exclusive cross-process Windows file lock on `%TEMP%/cd3d_blender_gpu.lock`."""
    t0 = time.time()
    acquired = False
    fd = None
    while not acquired:
        try:
            fd = os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()}|{time.time():.2f}|autolab_v4_botanical\n".encode("utf-8"))
            os.close(fd)
            fd = None
            acquired = True
            break
        except (FileExistsError, PermissionError):
            # Recover stale lock only if owner PID is dead or file is extremely old
            try:
                age = time.time() - os.path.getmtime(LOCK_PATH)
                if age > stale_s:
                    txt = Path(LOCK_PATH).read_text(encoding="utf-8", errors="ignore").strip()
                    pid_s = txt.split("|")[0] if txt else ""
                    if not (pid_s.isdigit() and _pid_alive(int(pid_s))):
                        os.remove(LOCK_PATH)
                        continue
            except OSError:
                pass
            if time.time() - t0 > timeout_s:
                raise TimeoutError(f"Timed out waiting for GPU lock: {LOCK_PATH}")
            time.sleep(1.5)
    try:
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if acquired:
            try:
                os.remove(LOCK_PATH)
            except OSError:
                pass


def _make_body_material(bpy, kind: str):
    mat = bpy.data.materials.new(name=f"ArcaneBody_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 18.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Procedural subtle micro-grain roughness variation (breaks sterile smooth CAD plastic!)
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.22 if kind == "bogwood_bronze" else 0.35
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex_c.outputs["Object"], noise.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Subtle procedural patina/grain micro-bump ONLY on hero materials (NEVER on honest matte clay!)
    if kind != "clay":
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.14 if kind == "bogwood_bronze" else 0.06
        bump.inputs["Distance"].default_value = 0.8
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if kind == "dark_gunmetal":
        # Warm burnished oil-rubbed museum bronze-gunmetal (NEVER crushed near-black -> catches violet/gold bounce!)
        mix.inputs["A"].default_value = (0.068, 0.056, 0.044, 1.0)
        mix.inputs["B"].default_value = (0.38, 0.30, 0.22, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        mr.inputs["To Min"].default_value = 0.22
        mr.inputs["To Max"].default_value = 0.36
    elif kind == "antique_gold_bronze":
        # Rich hand-rubbed Weta heirloom aged museum gold-bronze w/ warm rim sheen & umber rune AO!
        mix.inputs["A"].default_value = (0.042, 0.032, 0.018, 1.0)
        mix.inputs["B"].default_value = (0.84, 0.68, 0.44, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        mr.inputs["To Min"].default_value = 0.22
        mr.inputs["To Max"].default_value = 0.38
    elif kind == "antique_pewter_bronze":
        # Rich oil-rubbed Weta museum antique pewter-bronze w/ deep oxidized recesses & warm satin highlights (NO bright CG yellow brass!)
        mix.inputs["A"].default_value = (0.022, 0.018, 0.014, 1.0)
        mix.inputs["B"].default_value = (0.58, 0.48, 0.34, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        mr.inputs["To Min"].default_value = 0.26
        mr.inputs["To Max"].default_value = 0.44
    elif kind == "dark_patinated_bronze":
        # Deep dark antiqued patinated museum bronze w/ warm rubbed edge highlights (P1 ferrule master-smith look!)
        mix.inputs["A"].default_value = (0.016, 0.012, 0.008, 1.0)
        mix.inputs["B"].default_value = (0.42, 0.31, 0.19, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        mr.inputs["To Min"].default_value = 0.24
        mr.inputs["To Max"].default_value = 0.44
    elif kind == "bogwood_bronze":
        # Deep dark charred ancient bog-oak (rich wet charcoal crevices + warm dark-walnut highlights — NEVER milk-chocolate tan!)
        mix.inputs["A"].default_value = (0.005, 0.004, 0.003, 1.0)
        mix.inputs["B"].default_value = (0.155, 0.098, 0.056, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.05
        mr.inputs["To Min"].default_value = 0.40
        mr.inputs["To Max"].default_value = 0.70
    elif kind == "elven_champagne":
        # Hand-rubbed satin antique Lothlorien champagne-brass w/ greenish-umber crevice patina (zero dark mirror-chrome!)
        mix.inputs["A"].default_value = (0.055, 0.052, 0.036, 1.0)
        mix.inputs["B"].default_value = (0.82, 0.72, 0.55, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.84
        mr.inputs["To Min"].default_value = 0.28
        mr.inputs["To Max"].default_value = 0.46
    elif kind == "astral_gold_gunmetal":
        # Rich oxidized antique museum bronze w/ blackened rune crevices & satin bevels (zero yellow toy brass!)
        mix.inputs["A"].default_value = (0.045, 0.042, 0.040, 1.0)
        mix.inputs["B"].default_value = (0.64, 0.50, 0.31, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.86
        mr.inputs["To Min"].default_value = 0.24
        mr.inputs["To Max"].default_value = 0.40
    else:  # honest matte neutral studio clay exposing every fissure, bevel & flaw!
        mix.inputs["A"].default_value = (0.12, 0.13, 0.15, 1.0)
        mix.inputs["B"].default_value = (0.50, 0.51, 0.54, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        mr.inputs["To Min"].default_value = 0.56
        mr.inputs["To Max"].default_value = 0.60
    return mat


def _make_crystal_material(bpy, kind: str):
    """Translucent backlit EmberCore LED crystal shader with crisp internal glow."""
    mat = bpy.data.materials.new(name=f"ArcaneCrystal_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if kind == "clay_crystal":
        bsdf.inputs["Base Color"].default_value = (0.64, 0.66, 0.70, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.42
        return mat

    palettes = {
        # V6_R19 HIGH-CONTRAST MUSEUM GEMSTONE OPTICS: Deep dark sapphire/emerald rim absorption + crisp ice-bright
        # Fresnel speculars + razor internal cleavage veils (ZERO milky/pastel haze, ZERO opaque flat plastic!)
        "emerald": ((0.001, 0.08, 0.10, 1.0), (0.04, 0.88, 0.80, 1.0), (0.02, 0.56, 0.50, 1.0), 0.11, 0.046),
        "moon_blue": ((0.18, 0.42, 0.78, 1.0), (0.86, 0.96, 1.00, 1.0), (0.54, 0.80, 0.98, 1.0), 0.22, 0.020),
        "sapphire_violet": ((0.025, 0.008, 0.24, 1.0), (0.34, 0.16, 0.92, 1.0), (0.18, 0.06, 0.74, 1.0), 0.10, 0.052),
    }
    deep_c, core_c, vol_c, em_s, vol_d = palettes.get(kind, palettes["emerald"])
    # High-contrast optical Fresnel facet depth gradient — every dihedral plane catches distinct value steps!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.0
    col_ramp.color_ramp.elements[0].color = core_c
    col_ramp.color_ramp.elements[1].position = 0.68
    col_ramp.color_ramp.elements[1].color = deep_c
    nt.links.new(lw.outputs["Facing"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Subtle deeply saturated core luminance ONLY on direct-facing inner facets (ZERO milky pastel blowout!)
    em_ramp = nt.nodes.new("ShaderNodeValToRGB")
    em_ramp.color_ramp.elements[0].position = 0.0
    em_ramp.color_ramp.elements[0].color = core_c
    em_ramp.color_ramp.elements[1].position = 0.44
    em_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(lw.outputs["Facing"], em_ramp.inputs["Fac"])

    bsdf.inputs["Roughness"].default_value = 0.028
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.96
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.66
    if "Emission Color" in bsdf.inputs:
        nt.links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = em_s
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.00
        bsdf.inputs["Coat Roughness"].default_value = 0.015

    # Rich internal volumetric gemstone absorption for deep velvety jewel facets!
    out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_node is not None:
        va = nt.nodes.new("ShaderNodeVolumeAbsorption")
        va.inputs["Color"].default_value = vol_c
        va.inputs["Density"].default_value = vol_d
        nt.links.new(va.outputs["Volume"], out_node.inputs["Volume"])
        # V5 PIXAR/WETA ARCHITECTURAL CAUSTIC SHADOW TRICK:
        # Let internal EmberCoreLED light pass 100% freely through the refractive crystal on shadow rays
        # so real colored emerald/ice-blue/royal-violet bounce light glazes inner bark, bronze ribs, & gimbals!!
        lp = nt.nodes.new("ShaderNodeLightPath")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (
            min(1.0, core_c[0] * 0.65 + 0.35),
            min(1.0, core_c[1] * 0.65 + 0.35),
            min(1.0, core_c[2] * 0.65 + 0.35),
            1.0,
        )
        mxs = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mxs.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mxs.inputs[2])
        nt.links.new(mxs.outputs["Shader"], out_node.inputs["Surface"])
    return mat


def _make_inner_core_material(bpy, kind: str):
    """Luminous faceted internal EmberCore heart refracting inside the outer beveled crystal shell!"""
    mat = bpy.data.materials.new(name=f"ArcaneInnerCore_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    core_cols = {
        # Tight `0.30x` pinpoint luminous jewel heart (vivid electric center contrasting against deep dark crystal rims!)
        "emerald": ((0.14, 1.00, 0.92, 1.0), 2.10),
        "moon_blue": ((0.92, 0.98, 1.00, 1.0), 2.55),
        "sapphire_violet": ((0.56, 0.34, 1.00, 1.0), 1.65),
    }
    col, strength = core_cols.get(kind, core_cols["emerald"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = col
    em.inputs["Strength"].default_value = strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mxs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mxs.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mxs.inputs[2])
    if out_node is not None:
        nt.links.new(mxs.outputs["Shader"], out_node.inputs["Surface"])
    return mat


def _make_internal_veils_material(bpy, kind: str):
    """High-IOR sparkling internal mineral fracture/cleavage planes catching fiery refraction glints inside crystals!"""
    mat = bpy.data.materials.new(name=f"ArcaneVeils_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    veil_cols = {
        "emerald": (0.28, 1.00, 0.92, 1.0),
        "moon_blue": (0.82, 0.96, 1.00, 1.0),
        "sapphire_violet": (0.76, 0.56, 1.00, 1.0),
    }
    vc = veil_cols.get(kind, (0.8, 0.95, 1.0, 1.0))
    # Glossy Fresnel glint + transparent transmission + 100% shadow-ray pass-through!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = vc
    gl.inputs["Roughness"].default_value = 0.04
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = vc
    em.inputs["Strength"].default_value = 0.85
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gl.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    mix_f = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mix_f.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_f.inputs[1])
    nt.links.new(add_s.outputs["Shader"], mix_f.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_f.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    if out_node is not None:
        nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])
    return mat


def _apply_body_shading(bpy, obj, split_angle_deg: float = 38.0) -> None:
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new(name="CrispEdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = False


def _apply_flat_crystal_shading(obj) -> None:
    for p in obj.data.polygons:
        p.use_smooth = False


def _import_stl(bpy, path: Path):
    before = set(bpy.context.scene.objects)
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(path))
    added = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    return added[0]


def _run_job_inside_blender(bpy, mathutils, job: Dict[str, object]) -> None:
    body_stl = Path(str(job["body_stl"]))
    collar_stl = Path(str(job["collar_stl"])) if job.get("collar_stl") else None
    crystal_stl = Path(str(job["crystal_stl"])) if job.get("crystal_stl") else None
    inner_core_stl = Path(str(job["inner_core_stl"])) if job.get("inner_core_stl") else None
    internal_veils_stl = Path(str(job["internal_veils_stl"])) if job.get("internal_veils_stl") else None
    out_prefix = Path(str(job["out_prefix"]))
    hero_mat_kind = str(job.get("hero_material", "bogwood_bronze"))
    crystal_mat_kind = str(job.get("crystal_material", "emerald"))
    macro_z_lo = float(job.get("macro_z_lo", 0.30))
    macro_z_hi = float(job.get("macro_z_hi", 0.85))
    macro_az = float(job.get("macro_az", -16.0))
    macro_el = float(job.get("macro_el", 14.0))
    samples = min(44, max(8, int(job.get("samples", 36))))
    render_standalone = bool(job.get("render_standalone", False))
    render_clay4 = bool(job.get("render_clay4", True))
    split_deg = float(job.get("split_angle_deg", 38.0))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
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

    body_obj = _import_stl(bpy, body_stl)
    collar_obj = _import_stl(bpy, collar_stl) if collar_stl and collar_stl.is_file() else None
    crystal_obj = _import_stl(bpy, crystal_stl) if crystal_stl and crystal_stl.is_file() else None
    core_obj = _import_stl(bpy, inner_core_stl) if inner_core_stl and inner_core_stl.is_file() else None
    veils_obj = _import_stl(bpy, internal_veils_stl) if internal_veils_stl and internal_veils_stl.is_file() else None
    bpy.context.view_layer.update()

    all_objs = (
        [body_obj]
        + ([collar_obj] if collar_obj else [])
        + ([crystal_obj] if crystal_obj else [])
        + ([core_obj] if core_obj else [])
        + ([veils_obj] if veils_obj else [])
    )
    xs, ys, zs = [], [], []
    for o in all_objs:
        for c in o.bound_box:
            wc = o.matrix_world @ mathutils.Vector(c)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
    zmin, zmax = min(zs), max(zs)
    h_span = max(zmax - zmin, 10.0)
    x_span = max(max(xs) - min(xs), 10.0)
    y_span = max(max(ys) - min(ys), 10.0)
    xy_span = max(x_span, y_span)
    span = max(h_span, xy_span)

    for o in all_objs:
        o.location = (o.location.x - cx, o.location.y - cy, o.location.z - zmin)
    _apply_body_shading(bpy, body_obj, split_angle_deg=split_deg)
    if collar_obj:
        _apply_body_shading(bpy, collar_obj, split_angle_deg=36.0)
    if crystal_obj:
        _apply_flat_crystal_shading(crystal_obj)
    if core_obj:
        _apply_flat_crystal_shading(core_obj)
    if veils_obj:
        _apply_flat_crystal_shading(veils_obj)

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.14

    world = bpy.data.worlds.new("BotanicalWorld")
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
    key_ld = _add_area("Key", (-d * 0.90, -d * 0.92, h_span * 0.62), base_e * 2.5, span * 0.52, span * 1.35, (1.0, 0.95, 0.88))
    fill_ld = _add_area("Fill", (d * 1.15, -d * 0.62, h_span * 0.45), base_e * 0.72, span * 0.82, span * 1.25, (0.82, 0.90, 1.0))
    rim_ld = _add_area("Rim", (d * 0.58, d * 1.15, h_span * 0.56), base_e * 2.35, span * 0.56, span * 1.35, (1.0, 0.90, 0.78))
    top_ld = _add_area("Top", (0.0, -d * 0.35, h_span + d * 0.88), base_e * 0.62, span * 0.85, span * 0.85, (0.96, 0.98, 1.0))

    # 3-Point Axial Internal EmberCore LED Caustic Array (spreads realistic colored bounce along full crystal height!)
    c_cols = {
        "emerald": (0.06, 0.96, 0.84),
        "moon_blue": (0.44, 0.86, 1.00),
        "sapphire_violet": (0.54, 0.28, 1.00),
    }
    c_col = c_cols.get(crystal_mat_kind, (0.4, 0.95, 0.85))
    c_pt_lds = []
    if crystal_obj:
        bpy.context.view_layer.update()
        cbc = [crystal_obj.matrix_world @ mathutils.Vector(c) for c in crystal_obj.bound_box]
        c_center = sum(cbc, mathutils.Vector((0, 0, 0))) / 8.0
        c_hz = 0.5 * (max(p.z for p in cbc) - min(p.z for p in cbc))
        # 3 targeted axial caustic lights: core heart + upper vault/crown projector + lower diamond-portal blaze!
        led_locs = [
            (c_center.x, c_center.y, c_center.z, 0.42),
            (c_center.x, c_center.y, c_center.z + 0.62 * c_hz, 0.30),
            (c_center.x, c_center.y, c_center.z - 0.62 * c_hz, 0.28),
        ]
    else:
        led_locs = [(target_pt.x, target_pt.y, target_pt.z, 1.0)]
    for li, (lx, ly, lz, w_c) in enumerate(led_locs):
        ld = bpy.data.lights.new(name=f"EmberCoreLED_{li}", type="POINT")
        ld.shadow_soft_size = span * 0.012  # Crisp physical shadow occlusion -> ZERO outer-groove light leak!
        ld.color = c_col
        lo = bpy.data.objects.new(f"EmberCoreLED_{li}", ld)
        try:
            lo.visible_glossy = False
            lo.visible_transmission = False
        except Exception:
            pass
        scene.collection.objects.link(lo)
        lo.location = (lx, ly, lz)
        c_pt_lds.append((ld, w_c))

    cam_data = bpy.data.cameras.new("BotCam")
    cam_data.lens = 82.0
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.1, span * 0.002)
    cam_data.clip_end = max(12000.0, span * 25.0)
    cam_obj = bpy.data.objects.new("BotCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    def _aim(az_deg, el_deg, box_h, box_w, z_center, rw, rh, margin=1.14):
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(rw) / max(float(rh), 1.0)
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        dist = max((0.5 * box_h * margin) / tan_v, (0.5 * box_w * margin) / tan_h) + 0.42 * xy_span
        look = mathutils.Vector((0.0, 0.0, z_center))
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            look.z + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    mat_hero_b = _make_body_material(bpy, hero_mat_kind)
    collar_mat_kind = str(job.get("collar_material", "antique_gold_bronze"))
    mat_collar_b = _make_body_material(bpy, collar_mat_kind)
    mat_clay_b = _make_body_material(bpy, "clay")
    mat_hero_c = _make_crystal_material(bpy, crystal_mat_kind)
    mat_clay_c = _make_crystal_material(bpy, "clay_crystal")
    mat_core_c = _make_inner_core_material(bpy, crystal_mat_kind)
    mat_veils_c = _make_internal_veils_material(bpy, crystal_mat_kind)

    def _render_one(suffix, is_clay, az, el, bh, bw, zc, rw, rh, margin, bg_c, bg_s, ke, fe, re, te, led_mult):
        body_obj.data.materials.clear()
        body_obj.data.materials.append(mat_clay_b if is_clay else mat_hero_b)
        if collar_obj:
            collar_obj.data.materials.clear()
            collar_obj.data.materials.append(mat_clay_b if is_clay else mat_collar_b)
        if crystal_obj:
            crystal_obj.data.materials.clear()
            crystal_obj.data.materials.append(mat_clay_c if is_clay else mat_hero_c)
        if core_obj:
            core_obj.hide_render = bool(is_clay)
            core_obj.data.materials.clear()
            core_obj.data.materials.append(mat_core_c)
        if veils_obj:
            veils_obj.hide_render = bool(is_clay)
            veils_obj.data.materials.clear()
            veils_obj.data.materials.append(mat_veils_c)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        key_ld.energy = base_e * ke
        fill_ld.energy = base_e * fe
        rim_ld.energy = base_e * re
        top_ld.energy = base_e * te
        for ld_c, w_c in c_pt_lds:
            ld_c.energy = base_e * led_mult * w_c if (not is_clay and led_mult > 0) else 0.0
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        _aim(az, el, bh, bw, zc, rw, rh, margin=margin)
        scene.render.filepath = str(out_prefix.with_name(f"{out_prefix.name}{suffix}.png"))
        bpy.ops.render.render(write_still=True)

    mz_c = h_span * 0.5 * (macro_z_lo + macro_z_hi)
    mz_h = max(h_span * (macro_z_hi - macro_z_lo), h_span * 0.30)

    # 1. Portrait Backlit Hero (rich warm bronze midtone lift + calibrated crystal bounce glow!)
    hero_az = float(job.get("hero_az", -10.0))
    led_val = float(job.get("led_mult", 0.022))
    _render_one("_Hero", False, hero_az, 5.0, h_span, x_span * 1.06, h_span * 0.50, 720, 960, 1.14,
                (0.024, 0.028, 0.038, 1.0), 0.40, 2.35, 1.15, 2.75, 0.72, led_val)
    # 2. 3-Panel Audit Raw Tiles: Backlit Hero | Honest Matte Clay 3/4 | Backlit Macro
    _render_one("_p0", False, hero_az, 5.0, h_span, x_span * 1.06, h_span * 0.50, 560, 880, 1.14,
                (0.024, 0.028, 0.038, 1.0), 0.40, 2.35, 1.15, 2.75, 0.72, led_val)
    _render_one("_p1", True, 30.0, 10.0, h_span, xy_span * 1.08, h_span * 0.50, 560, 880, 1.14,
                (0.86, 0.88, 0.90, 1.0), 0.48, 2.15, 0.34, 1.40, 0.36, 0.0)
    _render_one("_p2", False, macro_az, macro_el, mz_h, x_span * 1.04, mz_c, 560, 880, 1.08,
                (0.026, 0.030, 0.040, 1.0), 0.40, 2.45, 1.18, 2.85, 0.75, led_val * 1.12)

    if render_clay4:
        _render_one("_q_front", True, 0.0, 4.0, h_span, x_span * 1.06, h_span * 0.50, 500, 620, 1.14,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.05, 0.38, 1.25, 0.35, 0.0)
        _render_one("_q_34", True, -34.0, 14.0, h_span, xy_span * 1.08, h_span * 0.50, 500, 620, 1.14,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.05, 0.38, 1.25, 0.35, 0.0)
        _render_one("_q_side", True, 86.0, 6.0, h_span, max(y_span, x_span * 0.75), h_span * 0.50, 500, 620, 1.14,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.05, 0.38, 1.25, 0.35, 0.0)
        _render_one("_q_top", True, -20.0, 52.0, h_span * 0.85, xy_span * 1.10, h_span * 0.52, 500, 620, 1.16,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.05, 0.38, 1.35, 0.42, 0.0)

    if render_standalone:
        _render_one("_c_front", True, 0.0, 4.0, h_span, x_span * 1.04, h_span * 0.50, 460, 500, 1.12,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.05, 0.38, 1.25, 0.35, 0.0)
        _render_one("_c_side", True, 76.0, 8.0, h_span, max(y_span, x_span * 0.68), h_span * 0.50, 460, 500, 1.12,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.05, 0.38, 1.25, 0.35, 0.0)
        _render_one("_c_top", True, -18.0, 46.0, h_span * 0.88, xy_span * 1.06, h_span * 0.52, 460, 500, 1.12,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.15, 0.38, 1.40, 0.42, 0.0)
        _render_one("_c_macro", True, macro_az, macro_el, mz_h * 0.96, x_span * 0.92, mz_c, 460, 500, 1.06,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.25, 0.34, 1.45, 0.38, 0.0)
        _render_one("_c_oblique30", True, 30.0, 10.0, h_span, xy_span * 1.06, h_span * 0.50, 460, 920, 1.14,
                    (0.86, 0.88, 0.90, 1.0), 0.48, 2.15, 0.34, 1.40, 0.36, 0.0)


def _fit(im: Image.Image, tw: int, th: int, bg=(18, 21, 28)) -> Image.Image:
    im = im.convert("RGB")
    sc = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    t = Image.new("RGB", (tw, th), bg)
    t.paste(r, ((tw - nw) // 2, (th - nh) // 2))
    return t


def _font(sz: int = 16):
    for fp in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        if Path(fp).is_file():
            return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()


def render_botanical_batch(jobs: Sequence[Dict[str, object]], samples: int = 36) -> List[Path]:
    """Render one or more botanical/arcane props in ONE locked Blender OPTIX process."""
    from cosplaydad.config import find_blender_exe

    norm_jobs = []
    for j in jobs:
        op = Path(str(j["out_prefix"])).resolve()
        op.parent.mkdir(parents=True, exist_ok=True)
        norm_jobs.append({
            **j,
            "body_stl": str(Path(str(j["body_stl"])).resolve()),
            "collar_stl": str(Path(str(j["collar_stl"])).resolve()) if j.get("collar_stl") else None,
            "crystal_stl": str(Path(str(j["crystal_stl"])).resolve()) if j.get("crystal_stl") else None,
            "inner_core_stl": str(Path(str(j["inner_core_stl"])).resolve()) if j.get("inner_core_stl") else None,
            "internal_veils_stl": str(Path(str(j["internal_veils_stl"])).resolve()) if j.get("internal_veils_stl") else None,
            "out_prefix": str(op),
            "samples": min(44, samples),
        })

    payload = {"batch": norm_jobs}
    cmd = [
        find_blender_exe(),
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(payload),
    ]
    with acquire_gpu_lock():
        res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Blender botanical batch render failed:\n{res.stderr[-1600:]}\n{res.stdout[-800:]}")
    if "RENDERED_OK:" not in (res.stdout or ""):
        raise RuntimeError(f"Blender did not execute render jobs!\nSTDOUT:\n{(res.stdout or '')[-1200:]}\nSTDERR:\n{(res.stderr or '')[-1200:]}")

    from PIL import Image, ImageDraw, ImageFont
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
                f"1. BACKLIT HERO ({str(j.get('hero_material', 'ARCANE')).upper()})",
                "2. HONEST MATTE CLAY (OBLIQUE 30 DEG)",
                "3. BACKLIT DETAIL MACRO",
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

        q_files = [op.with_name(f"{op.name}_q_{k}.png") for k in ("front", "34", "side", "top")]
        if all(p.is_file() for p in q_files):
            sheet = Image.new("RGB", (1024, 1300), (20, 24, 32))
            draw = ImageDraw.Draw(sheet)
            fh = _font(16)
            lbls = ["FRONT (0 DEG)", "3/4 OBLIQUE (-34 DEG)", "SIDE PROFILE (86 DEG)", "TOP OBLIQUE (52 DEG)"]
            coords = [(8, 36), (516, 36), (8, 672), (516, 672)]
            for tp, (ox, oy), lbl in zip(q_files, coords, lbls):
                sheet.paste(_fit(Image.open(tp), 500, 620, (220, 224, 230)), (ox, oy))
                draw.text((ox + 8, oy - 22), lbl, fill=(235, 240, 248), font=fh)
                tp.unlink(missing_ok=True)
            sheet.save(op.with_name(f"{op.name}_Clay4View.png"))

        if j.get("render_standalone") and j.get("concept_img"):
            cf = op.with_name(f"{op.name}_c_front.png")
            cs = op.with_name(f"{op.name}_c_side.png")
            ct = op.with_name(f"{op.name}_c_top.png")
            cm = op.with_name(f"{op.name}_c_macro.png")
            co = op.with_name(f"{op.name}_c_oblique30.png")
            hp = op.with_name(f"{op.name}_Hero.png")
            if all(p.is_file() for p in (cf, cs, ct, cm, co, hp)):
                plate = Image.new("RGB", (2360, 1020), (14, 17, 23))
                d = ImageDraw.Draw(plate)
                fh = _font(18)
                fs = _font(13)
                d.text((16, 12), "TARGET CONCEPT", fill=(246, 222, 150), font=fh)
                d.text((482, 12), "BACKLIT EMBERCORE HERO", fill=(120, 210, 255), font=fh)
                d.text((948, 12), "HONEST MATTE CLAY (30 DEG)", fill=(220, 226, 236), font=fh)
                d.text((1416, 12), "4-VIEW MATTE CLAY & MACRO DETAIL AUDIT (ZERO BLIND SPOTS)", fill=(220, 226, 236), font=fh)
                plate.paste(_fit(Image.open(str(j["concept_img"])), 454, 948, (18, 21, 28)), (14, 48))
                plate.paste(_fit(Image.open(hp), 454, 948, (18, 21, 28)), (480, 48))
                plate.paste(_fit(Image.open(co), 454, 948, (220, 224, 230)), (946, 48))
                # 2x2 crisp clay diagnostic grid on right!
                plate.paste(_fit(Image.open(cf), 456, 456, (220, 224, 230)), (1414, 48))
                plate.paste(_fit(Image.open(cs), 456, 456, (220, 224, 230)), (1882, 48))
                plate.paste(_fit(Image.open(ct), 456, 456, (220, 224, 230)), (1414, 532))
                plate.paste(_fit(Image.open(cm), 456, 456, (220, 224, 230)), (1882, 532))
                d.text((1422, 508), "FRONT CLAY (0 DEG)", fill=(178, 188, 204), font=fs)
                d.text((1890, 508), "SIDE PROFILE CLAY (76 DEG)", fill=(178, 188, 204), font=fs)
                d.text((1422, 992), "TOP OBLIQUE CLAY (46 DEG)", fill=(178, 188, 204), font=fs)
                d.text((1890, 992), "MATTE CLAY DETAIL MACRO", fill=(246, 222, 150), font=fs)
                plate.save(op.with_name(f"{op.name}_StandalonePlate.png"))
                for tp in (cf, cs, ct, cm, co):
                    tp.unlink(missing_ok=True)
    return out_audits


if __name__ == "__main__" and "--" in sys.argv:
    _in_blender = False
    try:
        import bpy  # type: ignore
        import mathutils  # type: ignore
        _in_blender = True
    except ImportError:
        _in_blender = False
    if _in_blender:
        payload = json.loads(sys.argv[sys.argv.index("--") + 1])
        for job in payload["batch"]:
            _run_job_inside_blender(bpy, mathutils, job)
            print("RENDERED_OK:", job["out_prefix"], flush=True)
