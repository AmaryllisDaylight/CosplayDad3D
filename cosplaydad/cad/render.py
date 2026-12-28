#!/usr/bin/env python3
"""
Unified Headless Blender Cycles/OPTIX Studio Renderer (`cosplaydad.cad.render`)
===============================================================================
Replaces 23+ copy-pasted `render_*.py` lab scripts with ONE parameterized studio
renderer supporting `@CosplayDad3D` standard inspection presets:
  - `clay`       : Matte neutral grey studio clay on pure `#FFFFFF` (honest 3D sculpt audit)
  - `bronze`     : Antiqued living-bronze metallic hero render on dark museum backdrop
  - `turnaround` : 2x2 4-view sheet (Front, 3/4 Left, Side, Rear)
  - `floating`   : Dynamic wearable angle (no flat floor) for armor bracers/pauldrons

Usage (CLI or Python):
    cd3d render path/to/model.stl --preset clay --out preview.png
    python -m cosplaydad.cad.render model.stl --preset turnaround --size 1600x1200
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional, Sequence

# Ensure repo root is on sys.path even inside Blender's bundled Python
for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.cad.edge_audit_render import (
    render_edge_on_audit4,
    render_zone_pbr_batch,
    save_zone_ids_for_stl,
)
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

PRESETS: Dict[str, Dict[str, object]] = {
    "clay": {
        "bg_rgba": (1.0, 1.0, 1.0, 1.0),
        "base_color": (0.46, 0.46, 0.47, 1.0),
        "metallic": 0.0,
        "roughness": 0.56,
        "angles": [(0.0, 14.0)],
        "floating": False,
    },
    "terrain_clay": {
        "bg_rgba": (0.86, 0.88, 0.90, 1.0),
        "base_color": (0.42, 0.43, 0.45, 1.0),
        "metallic": 0.0,
        "roughness": 0.62,
        "angles": [(-38.0, 22.0)],
        "floating": False,
        "fit_3d_diagonal": True,
    },
    "bronze": {
        "bg_rgba": (0.04, 0.04, 0.05, 1.0),
        "base_color": (0.58, 0.43, 0.24, 1.0),
        "metallic": 0.88,
        "roughness": 0.30,
        "angles": [(-28.0, 16.0)],
        "floating": False,
    },
    "floating": {
        "bg_rgba": (1.0, 1.0, 1.0, 1.0),
        "base_color": (0.46, 0.46, 0.47, 1.0),
        "metallic": 0.0,
        "roughness": 0.54,
        "angles": [(-24.0, 18.0)],
        "floating": True,
    },
    "turnaround": {
        "bg_rgba": (1.0, 1.0, 1.0, 1.0),
        "base_color": (0.46, 0.46, 0.47, 1.0),
        "metallic": 0.0,
        "roughness": 0.56,
        "angles": [(0.0, 12.0), (-38.0, 14.0), (90.0, 12.0), (180.0, 12.0)],
        "floating": False,
    },
    "vase_hero_ceramic": {
        "mode": "vase_single",
        "material": "ceramic",
        "bg_rgba": (0.028, 0.030, 0.036, 1.0),
        "angles": [(-28.0, 13.0)],
        "floating": False,
    },
    "vase_hero_bronze": {
        "mode": "vase_single",
        "material": "bronze",
        "bg_rgba": (0.022, 0.024, 0.030, 1.0),
        "angles": [(-28.0, 13.0)],
        "floating": False,
    },
    "vase_hero_silk": {
        "mode": "vase_single",
        "material": "dual_silk",
        "bg_rgba": (0.020, 0.022, 0.028, 1.0),
        "angles": [(-28.0, 13.0)],
        "floating": False,
    },
    "vase_audit": {
        "mode": "vase_audit_3panel",
        "bg_rgba": (0.028, 0.030, 0.036, 1.0),
        "angles": [(-28.0, 13.0), (36.0, 11.0), (-18.0, 44.0)],
        "floating": False,
    },
    "weapon_hero": {
        "mode": "weapon_single",
        "material": "forged_bronze",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-18.0, 7.0)],
        "floating": False,
    },
    "weapon_steel": {
        "mode": "weapon_single",
        "material": "forged_steel",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-18.0, 7.0)],
        "floating": False,
    },
    "weapon_clay": {
        "mode": "weapon_single",
        "material": "clay",
        "bg_rgba": (0.93, 0.94, 0.96, 1.0),
        "angles": [(28.0, 9.0)],
        "floating": False,
    },
    "weapon_audit": {
        "mode": "weapon_audit_3panel",
        "macro_zone": "hilt",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-18.0, 7.0), (38.0, 9.0), (-15.0, 11.0)],
        "floating": False,
    },
    "axe_hero": {
        "mode": "weapon_single",
        "material": "forged_bronze",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-16.0, 6.0)],
        "floating": False,
    },
    "axe_steel": {
        "mode": "weapon_single",
        "material": "forged_steel",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-16.0, 6.0)],
        "floating": False,
    },
    "axe_audit": {
        "mode": "weapon_audit_3panel",
        "macro_zone": "head",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-16.0, 6.0), (36.0, 8.0), (-14.0, 9.0)],
        "floating": False,
    },
    "sword_hero": {
        "mode": "weapon_single",
        "material": "forged_bronze",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-16.0, 5.0)],
        "floating": False,
    },
    "sword_steel": {
        "mode": "weapon_single",
        "material": "forged_steel",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-16.0, 5.0)],
        "floating": False,
    },
    "sword_audit": {
        "mode": "weapon_audit_3panel",
        "macro_zone": "sword_hilt",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-16.0, 5.0), (36.0, 7.0), (-15.0, 10.0)],
        "floating": False,
    },
    "shield_hero": {
        "mode": "shield_single",
        "material": "forged_bronze",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-22.0, 8.0)],
        "floating": False,
    },
    "shield_steel": {
        "mode": "shield_single",
        "material": "forged_steel",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-22.0, 8.0)],
        "floating": False,
    },
    "shield_clay": {
        "mode": "shield_single",
        "material": "clay",
        "bg_rgba": (0.93, 0.94, 0.96, 1.0),
        "angles": [(38.0, 10.0)],
        "floating": False,
    },
    "shield_audit": {
        "mode": "shield_audit_4panel",
        "bg_rgba": (0.024, 0.027, 0.034, 1.0),
        "angles": [(-22.0, 8.0), (42.0, 10.0), (-14.0, 8.0), (154.0, 14.0)],
        "floating": False,
    },
    "edge_audit4": {
        "mode": "edge_audit_4panel",
        "bg_rgba": (0.026, 0.030, 0.038, 1.0),
        "angles": [(-14.0, 5.0), (18.0, 5.5), (90.0, 1.0), (-15.0, 8.0)],
        "floating": False,
    },
    "ortho_clay": {
        "mode": "ortho_clay_0deg",
        "bg_rgba": (0.98, 0.98, 0.99, 1.0),
        "angles": [(0.0, 0.0)],
        "floating": False,
    },
}


def _compose_preset_audit_sheet(preset: str, out_path: Path) -> None:
    """Host-side PIL composition for multi-panel and 2x2 turnaround sheets."""
    from cosplaydad.cad.sheets import compose_grid_sheet, compose_horizontal_panels

    if preset == "turnaround":
        tiles = [out_path.with_name(f"{out_path.stem}_tile{i}.png") for i in range(4)]
        try:
            missing = [t.name for t in tiles if not t.is_file()]
            if missing:
                raise RuntimeError(f"Turnaround render missing tiles for {out_path.name}: {missing}")
            labels = ["1. FRONT (0 DEG)", "2. 3/4 LEFT (-38 DEG)", "3. SIDE (90 DEG)", "4. REAR (180 DEG)"]
            from PIL import Image

            with Image.open(tiles[0]) as t0:
                tw, th = t0.size
            compose_grid_sheet(
                list(zip(labels, tiles)),
                out_path,
                cols=2,
                tile_size=(tw, th),
                pad=6,
                lbl_h=28,
            )
        finally:
            for tp in tiles:
                tp.unlink(missing_ok=True)
        return

    if preset not in ("vase_audit", "weapon_audit", "axe_audit", "sword_audit", "shield_audit"):
        return

    n_panels = 4 if preset == "shield_audit" else 3
    p_files = [out_path.with_name(f"{out_path.stem}_p{i}.png") for i in range(n_panels)]
    try:
        missing = [p.name for p in p_files if not p.is_file()]
        if missing:
            raise RuntimeError(f"Preset {preset!r} missing rendered panels for {out_path.name}: {missing}")

        if preset == "shield_audit":
            labels = [
                "1. HERO FORGED BRONZE (FRONT 3/4)",
                "2. HONEST MATTE CLAY (OBLIQUE 42 DEG)",
                "3. CENTER BOSS & RELIEF MACRO (STEEL)",
                "4. REAR CONCAVE & STRAP ERGONOMICS",
            ]
        elif preset == "axe_audit":
            labels = [
                "1. HERO FORGED BRONZE (3/4)",
                "2. HONEST MATTE CLAY (EDGE/OPP 3/4)",
                "3. AXE HEAD, CHEEK & SOCKET MACRO",
            ]
        elif preset in ("weapon_audit", "sword_audit"):
            labels = [
                "1. HERO FORGED BRONZE (3/4)",
                "2. HONEST MATTE CLAY (EDGE/OPP 3/4)",
                "3. HILT, GUARD & RICASSO MACRO",
            ]
        else:
            labels = [
                "1. HERO RAKING BRONZE (3/4)",
                "2. HONEST MATTE CLAY (OPP 3/4)",
                "3. ALABASTER RIM & CAVITY (44 DEG)",
            ]
        compose_horizontal_panels(p_files, out_path, labels=labels, hdr_h=34, font_size=16)
    finally:
        for tp in p_files:
            tp.unlink(missing_ok=True)


def render_stl(
    stl_path: Path,
    out_path: Path,
    preset: str = "clay",
    width: int = 1200,
    height: int = 1200,
    samples: int = 48,
    azim_deg: Optional[float] = None,
    elev_deg: Optional[float] = None,
) -> Path:
    """Launch headless Blender to render `stl_path` using a standardized studio preset."""
    stl_path = Path(stl_path).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not stl_path.exists():
        raise FileNotFoundError(f"STL not found: {stl_path}")

    if preset == "edge_audit4":
        return render_edge_on_audit4(
            stl_path=stl_path,
            out_path=out_path,
            edge_azim_deg=90.0 if azim_deg is None else float(azim_deg),
            width=max(int(width), 1600) if int(width) == 1200 else int(width),
            height=860 if int(height) == 1200 else int(height),
            samples=min(44, int(samples)),
        )

    payload = {
        "stl": str(stl_path),
        "out": str(out_path),
        "preset": preset,
        "width": int(width),
        "height": int(height),
        "samples": int(samples),
        "azim_deg": azim_deg,
        "elev_deg": elev_deg,
    }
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
        json.dumps(payload),
    ]
    with acquire_blender_gpu_lock():
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        raise RuntimeError(
            f"Blender studio render failed (exit {res.returncode}):\n{res.stderr[-1200:]}"
        )

    # Host-side PIL composition for multi-panel audit sheets & 2x2 turnaround (Blender's Python often lacks Pillow)
    _compose_preset_audit_sheet(preset, out_path)
    if not out_path.is_file():
        raise RuntimeError(f"Blender studio render completed without creating expected output: {out_path}")
    return out_path


def render_weapon_batch(
    jobs: Sequence[Dict[str, object]],
    samples: int = 40,
) -> list[Path]:
    """
    Render multiple weapon STLs in ONE headless Blender OPTIX process (eliminating
    repeated Blender startup overhead!). Each job dict has:
      `stl`, `out`, `preset` (`weapon_audit` | `weapon_hero` | `weapon_steel` | `weapon_clay`),
      `width`, `height`, optional `azim_deg`, `elev_deg`.
    """
    import tempfile

    std_jobs = []
    edge_jobs = []
    ordered_outs: list[Path] = []
    for j in jobs:
        sp = Path(str(j["stl"])).resolve()
        op = Path(str(j["out"])).resolve()
        op.parent.mkdir(parents=True, exist_ok=True)
        if not sp.exists():
            raise FileNotFoundError(f"STL not found: {sp}")
        ordered_outs.append(op)
        preset = str(j.get("preset", "weapon_audit"))
        if preset == "edge_audit4":
            edge_jobs.append({
                "stl": sp,
                "out": op,
                "zones_npy": j.get("zones_npy"),
                "mode": "audit4",
                "width": int(j.get("width", 2160)),
                "height": int(j.get("height", 860)),
                "samples": int(j.get("samples", samples)),
                "edge_azim_deg": float(j["azim_deg"]) if j.get("azim_deg") is not None else 90.0,
            })
        else:
            std_jobs.append({
                "stl": str(sp),
                "out": str(op),
                "preset": preset,
                "width": int(j.get("width", 1800)),
                "height": int(j.get("height", 900)),
                "samples": int(j.get("samples", samples)),
                "azim_deg": j.get("azim_deg"),
                "elev_deg": j.get("elev_deg"),
            })

    if edge_jobs:
        render_zone_pbr_batch(edge_jobs, samples=min(44, int(samples)))

    if std_jobs:
        payload = {"batch": std_jobs, "samples": int(samples)}
        blender_exe = find_blender_exe()
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(payload, tf)
            payload_file = Path(tf.name)
        cmd = [
            blender_exe,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            f"@{payload_file}",
        ]
        try:
            with acquire_blender_gpu_lock():
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        finally:
            payload_file.unlink(missing_ok=True)
        if res.returncode != 0:
            raise RuntimeError(
                f"Blender batch render failed (exit {res.returncode}):\n{res.stderr[-1600:]}"
            )
        for j in std_jobs:
            op = Path(str(j["out"]))
            _compose_preset_audit_sheet(str(j["preset"]), op)
            if not op.is_file():
                raise RuntimeError(f"Blender batch render completed without creating expected output: {op}")

    return ordered_outs


def _build_vase_material(bpy, kind: str):
    mat = bpy.data.materials.new(name=f"CosplayDad_Vase_{kind}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat
    if kind == "ceramic":
        # Warm museum alabaster-ivory matte ceramic PLA with subtle satin sheen
        bsdf.inputs["Base Color"].default_value = (0.76, 0.72, 0.66, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.38
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.14
            bsdf.inputs["Coat Roughness"].default_value = 0.26
    elif kind == "bronze":
        # Luminous antiqued satin gunmetal-bronze with crisp specular catchlights
        bsdf.inputs["Base Color"].default_value = (0.58, 0.46, 0.32, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.82
        bsdf.inputs["Roughness"].default_value = 0.28
    elif kind == "forged_bronze":
        # Forged museum pewter-bronze with subtle cavity AO darkening (Weta / collector prop look)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 14.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (0.14, 0.11, 0.085, 1.0)   # Recessed oxidized crevice patina
        mix.inputs["B"].default_value = (0.60, 0.51, 0.39, 1.0)    # Burnished pewter-bronze crest
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.86
        bsdf.inputs["Roughness"].default_value = 0.26
    elif kind == "forged_steel":
        # Brushed forged dark silver-steel with subtle crevice patina
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 12.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (0.12, 0.13, 0.16, 1.0)
        mix.inputs["B"].default_value = (0.68, 0.70, 0.74, 1.0)
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.88
        bsdf.inputs["Roughness"].default_value = 0.23
    elif kind == "dual_silk":
        # Realistic Bambu Dual-Color Co-Extrusion Silk PLA (Obsidian Blue-Black <-> Champagne Gold)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "EASE"
        e0 = ramp.color_ramp.elements[0]
        e0.position = 0.36
        e0.color = (0.07, 0.09, 0.14, 1.0)
        e1 = ramp.color_ramp.elements[1]
        e1.position = 0.64
        e1.color = (0.82, 0.64, 0.34, 1.0)
        # Map normal X from [-1, 1] to [0, 1]
        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["From Min"].default_value = -0.85
        map_r.inputs["From Max"].default_value = 0.85
        map_r.inputs["To Min"].default_value = 0.0
        map_r.inputs["To Max"].default_value = 1.0
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["X"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.72
        bsdf.inputs["Roughness"].default_value = 0.22
    else:
        # Honest matte neutral studio clay with subtle crevice AO (exposes every bevel & micro-defect!)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 14.0
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (0.14, 0.15, 0.17, 1.0)
        mix.inputs["B"].default_value = (0.42, 0.43, 0.46, 1.0)
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.58
    return mat


def _apply_smooth_with_crisp_creases(bpy, obj, split_angle_deg: float = 38.0) -> None:
    """Apply smooth shading + EdgeSplit(38 deg) so curved surfaces look silky while sharp ridges stay razor-crisp."""
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new(name="CrispEdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = False


def _run_vase_studio_inside_blender(bpy, mathutils, scene, obj, cfg, payload, out_path: Path, width: int, height: int) -> None:
    """High-craft museum studio rendering for sculptural vases (single hero OR 3-panel audit sheet)."""
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
    zmin, zmax = min(zs), max(zs)
    h_span = max(zmax - zmin, 1.0)
    xy_span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    span = max(h_span, xy_span)

    # Sit vase cleanly on Z = 0 plinth, centered in XY
    obj.location = (-cx, -cy, -zmin)
    _apply_smooth_with_crisp_creases(bpy, obj, split_angle_deg=38.0)

    # Architectural dark slate plinth disc at Z <= 0
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=span * 1.45, depth=span * 0.14, location=(0.0, 0.0, -span * 0.07))
    plinth = bpy.context.active_object
    plinth.name = "StudioPlinth"
    p_mat = bpy.data.materials.new("PlinthMat")
    p_mat.use_nodes = True
    p_bsdf = p_mat.node_tree.nodes.get("Principled BSDF")
    if p_bsdf:
        p_bsdf.inputs["Base Color"].default_value = (0.045, 0.048, 0.056, 1.0)
        p_bsdf.inputs["Roughness"].default_value = 0.42
        p_bsdf.inputs["Metallic"].default_value = 0.05
    plinth.data.materials.append(p_mat)

    # Color management for museum contrast
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15

    # World
    world = bpy.data.worlds.new("VaseStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = cfg["bg_rgba"]
        bg.inputs["Strength"].default_value = 0.30

    # Dramatic museum 4-point raking light rig targeting vase mid-height
    # (Scaled accurately for Blender meter-scale coordinates where 228 mm STL = 228 m!)
    target_z = h_span * 0.50
    target_pt = mathutils.Vector((0.0, 0.0, target_z))

    def _add_area(name: str, loc, energy: float, size: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        direction = target_pt - mathutils.Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return ld

    d = span * 2.2
    base_e = d * d * 4.2
    key_ld = _add_area("KeyWarm", (-d * 1.10, -d * 0.85, target_z + d * 0.60), energy=base_e * 2.4, size=span * 0.85, color=(1.0, 0.94, 0.86))
    fill_ld = _add_area("FillCool", (d * 1.25, -d * 0.60, target_z + d * 0.25), energy=base_e * 0.65, size=span * 1.35, color=(0.82, 0.90, 1.0))
    rim_ld = _add_area("RimEdge", (d * 0.65, d * 1.15, target_z + d * 0.55), energy=base_e * 1.95, size=span * 0.75, color=(1.0, 0.90, 0.76))
    top_ld = _add_area("TopSoft", (0.0, -d * 0.35, target_z + d * 1.35), energy=base_e * 0.55, size=span * 1.20, color=(0.96, 0.97, 1.0))

    cam_data = bpy.data.cameras.new("VaseCam")
    cam_data.lens = 78.0
    cam_data.clip_start = max(0.1, span * 0.005)
    cam_data.clip_end = max(10000.0, span * 25.0)
    cam_obj = bpy.data.objects.new("VaseCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    def _aim_cam(az_deg: float, el_deg: float, dist_mult: float = 2.65, z_bias: float = 0.50):
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        dist = span * dist_mult
        look = mathutils.Vector((0.0, 0.0, h_span * z_bias))
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            look.z + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    mode = str(cfg.get("mode", "vase_single"))
    if mode == "vase_single":
        mat = _build_vase_material(bpy, str(cfg.get("material", "ceramic")))
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        az = float(payload.get("azim_deg")) if payload.get("azim_deg") is not None else float(cfg["angles"][0][0])
        el = float(payload.get("elev_deg")) if payload.get("elev_deg") is not None else float(cfg["angles"][0][1])
        _aim_cam(az, el, dist_mult=2.55, z_bias=0.49)
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        return

    # 3-panel horizontal studio audit sheet:
    # Panel 1: Dark Museum Satin Bronze-Ceramic Hero (3/4 raking light)
    # Panel 2: Honest Bright Matte Clay (opposite 3/4, hides zero flaws)
    # Panel 3: Elevated 44-deg Rim, Cavity & Parallax Gap Inspection (ceramic on dark slate)
    panel_w = max(width // 3, 480)
    panel_h = height
    scene.render.resolution_x = panel_w
    scene.render.resolution_y = panel_h

    mat_ceramic = _build_vase_material(bpy, "ceramic")
    mat_clay = _build_vase_material(bpy, "clay")
    mat_bronze = _build_vase_material(bpy, "bronze")

    panels_spec = [
        ("HERO_BRONZE", mat_bronze, -28.0, 12.0, 2.55, 0.49, (0.045, 0.048, 0.058, 1.0), 0.45, (0.060, 0.065, 0.075, 1.0), 2.8, 0.85, 2.2, 0.65),
        ("HONEST_CLAY", mat_clay, 36.0, 11.0, 2.55, 0.49, (0.93, 0.94, 0.96, 1.0), 0.72, (0.88, 0.89, 0.92, 1.0), 1.4, 0.55, 0.85, 0.35),
        ("RIM_MACRO_44", mat_ceramic, -18.0, 44.0, 2.38, 0.56, (0.050, 0.054, 0.064, 1.0), 0.48, (0.065, 0.070, 0.080, 1.0), 2.3, 0.75, 1.75, 0.65),
    ]
    for idx, (tag, mat, az, el, dm, zb, bg_c, bg_s, pl_c, ke, fe, re, te) in enumerate(panels_spec):
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        if p_bsdf:
            p_bsdf.inputs["Base Color"].default_value = pl_c
        key_ld.energy = base_e * ke
        fill_ld.energy = base_e * fe
        rim_ld.energy = base_e * re
        top_ld.energy = base_e * te
        _aim_cam(az, el, dist_mult=dm, z_bias=zb)
        tp = out_path.with_name(f"{out_path.stem}_p{idx}.png")
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)


def _run_weapon_studio_inside_blender(bpy, mathutils, scene, obj, cfg, payload, out_path: Path, width: int, height: int) -> None:
    """
    Museum-grade studio Cycles renderer for tall sculptural cosplay weapons (daggers, swords, staffs).
    Auto-fits vertical & horizontal FOV to exact weapon dimensions (never clipping blade tip or wide crossguard!).
    Supports `weapon_single` (portrait hero/clay/steel) and `weapon_audit_3panel` (Hero + Honest Clay + Hilt Macro).
    """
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

    # Center weapon vertically from Z=0 to Z=h_span
    obj.location = (-cx, -cy, -zmin)
    _apply_smooth_with_crisp_creases(bpy, obj, split_angle_deg=35.0)

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.18

    world = bpy.data.worlds.new("WeaponStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = cfg["bg_rgba"]
        bg.inputs["Strength"].default_value = 0.34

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
        return ld

    d = span * 1.9
    base_e = d * d * 4.5
    # Tall vertical strip softboxes — classic studio blade photography lighting!
    key_ld = _add_area("KeyBladeStrip", (-d * 0.95, -d * 0.90, h_span * 0.56), base_e * 2.5, span * 0.45, span * 1.35, (1.0, 0.96, 0.90))
    fill_ld = _add_area("FillCoolStrip", (d * 1.15, -d * 0.65, h_span * 0.46), base_e * 0.72, span * 0.75, span * 1.25, (0.82, 0.90, 1.0))
    rim_ld = _add_area("RimEdgeStrip", (d * 0.60, d * 1.10, h_span * 0.54), base_e * 2.25, span * 0.50, span * 1.35, (1.0, 0.90, 0.78))
    top_ld = _add_area("TopAccent", (0.0, -d * 0.35, h_span + d * 0.85), base_e * 0.55, span * 0.85, span * 0.85, (0.96, 0.98, 1.0))

    cam_data = bpy.data.cameras.new("WeaponCam")
    cam_data.lens = 85.0
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.1, span * 0.002)
    cam_data.clip_end = max(10000.0, span * 25.0)
    cam_obj = bpy.data.objects.new("WeaponCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    def _aim_weapon_cam(az_deg: float, el_deg: float, box_h: float, box_w: float, z_center: float, res_w: int, res_h: int, margin: float = 1.14):
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(res_w) / max(float(res_h), 1.0)
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        dist_v = (0.5 * box_h * margin) / tan_v
        dist_h = (0.5 * box_w * margin) / tan_h
        dist = max(dist_v, dist_h) + 0.35 * xy_span
        look = mathutils.Vector((0.0, 0.0, z_center))
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            look.z + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    mode = str(cfg.get("mode", "weapon_single"))
    if mode == "weapon_single":
        mat_kind = str(cfg.get("material", "forged_bronze"))
        mat = _build_vase_material(bpy, mat_kind)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if mat_kind == "clay":
            if bg:
                bg.inputs["Strength"].default_value = 0.78
            key_ld.energy = base_e * 1.35
            fill_ld.energy = base_e * 0.55
            rim_ld.energy = base_e * 0.80
        az = float(payload.get("azim_deg")) if payload.get("azim_deg") is not None else float(cfg["angles"][0][0])
        el = float(payload.get("elev_deg")) if payload.get("elev_deg") is not None else float(cfg["angles"][0][1])
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        _aim_weapon_cam(az, el, h_span, xy_span * 1.05, h_span * 0.50, width, height, margin=1.14)
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        return

    # 3-panel weapon audit sheet:
    # Panel 1: Dark Museum Forged Bronze Hero (full dagger, -18 deg 3/4)
    # Panel 2: Honest Bright Matte Clay (full dagger, +38 deg showing thickness, distal taper & bevels)
    # Panel 3: Hilt, Guard & Ricasso Macro (brushed forged steel, zoomed tight on Z = 0..0.56 * h_span!)
    panel_w = max(width // 3, 460)
    panel_h = height
    scene.render.resolution_x = panel_w
    scene.render.resolution_y = panel_h

    mat_bronze = _build_vase_material(bpy, "forged_bronze")
    mat_clay = _build_vase_material(bpy, "clay")
    mat_steel = _build_vase_material(bpy, "forged_steel")

    macro_zone = str(cfg.get("macro_zone", "hilt"))
    if macro_zone == "head":
        macro_spec = (mat_steel, -14.0, 9.0, h_span * 0.46, xy_span * 1.12, h_span * 0.78, 1.10, (0.030, 0.034, 0.044, 1.0), 0.40, 2.4, 0.78, 2.15, 0.65)
    elif macro_zone == "sword_hilt":
        macro_spec = (mat_steel, -16.0, 10.0, h_span * 0.37, xy_span * 1.10, h_span * 0.21, 1.10, (0.030, 0.034, 0.044, 1.0), 0.40, 2.45, 0.80, 2.15, 0.65)
    else:
        macro_spec = (mat_steel, -15.0, 11.0, h_span * 0.56, xy_span * 1.10, h_span * 0.30, 1.12, (0.030, 0.034, 0.044, 1.0), 0.40, 2.4, 0.78, 2.10, 0.65)

    full_mg = 1.09 if macro_zone == "sword_hilt" else 1.14
    panels_spec = [
        (mat_bronze, -16.0, 6.0, h_span, xy_span * 1.06, h_span * 0.50, full_mg, (0.028, 0.032, 0.040, 1.0), 0.36, 2.5, 0.72, 2.25, 0.55),
        (mat_clay, 36.0, 8.0, h_span, xy_span * 1.08, h_span * 0.50, full_mg, (0.86, 0.88, 0.90, 1.0), 0.48, 2.10, 0.32, 1.35, 0.35),
        macro_spec,
    ]
    for idx, (mat, az, el, bh, bw, zc, mg, bg_c, bg_s, ke, fe, re, te) in enumerate(panels_spec):
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        key_ld.energy = base_e * ke
        fill_ld.energy = base_e * fe
        rim_ld.energy = base_e * re
        top_ld.energy = base_e * te
        _aim_weapon_cam(az, el, bh, bw, zc, panel_w, panel_h, margin=mg)
        tp = out_path.with_name(f"{out_path.stem}_p{idx}.png")
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)


def _run_shield_studio_inside_blender(bpy, mathutils, scene, obj, cfg, payload, out_path: Path, width: int, height: int) -> None:
    """
    Museum-grade studio Cycles renderer for sculptural 3D cosplay shields (`-Y` front, `+Y` rear, `Z` height).
    Auto-fits exact width & height FOV for round bucklers, tall tower pavises, and wide winged shields.
    Supports `shield_single` (Hero Bronze / Steel / Clay) and `shield_audit_4panel`:
      1. Front 3/4 Hero Forged Bronze (raking museum light exposing relief depth & dome curvature)
      2. Oblique 42 deg Honest Matte Clay (bright neutral clay exposing thickness, dome profile & flaws)
      3. Center Boss & Relief Macro (brushed forged steel, tight zoom on hero umbo & surface craft)
      4. Rear Concave Cavity & Strap Ergonomics (honest matte clay from rear 3/4 showing handles/straps)
    """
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
    span = max(h_span, x_span, y_span)

    obj.location = (-cx, -cy, -zmin)
    _apply_smooth_with_crisp_creases(bpy, obj, split_angle_deg=35.0)

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.20

    world = bpy.data.worlds.new("ShieldStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = cfg["bg_rgba"]
        bg.inputs["Strength"].default_value = 0.34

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
        return ld

    d = span * 2.0
    base_e = d * d * 4.4
    key_ld = _add_area("KeyRakingFront", (-d * 1.15, -d * 0.68, h_span * 0.62), base_e * 2.7, span * 0.60, span * 1.25, (1.0, 0.95, 0.88))
    fill_ld = _add_area("FillCoolFront", (d * 1.15, -d * 0.80, h_span * 0.44), base_e * 0.72, span * 0.90, span * 1.20, (0.82, 0.90, 1.0))
    rim_ld = _add_area("RimRearWarm", (d * 0.75, d * 1.15, h_span * 0.58), base_e * 2.1, span * 0.75, span * 1.25, (1.0, 0.92, 0.80))
    rear_key = _add_area("RearFillSoft", (-d * 0.85, d * 1.20, h_span * 0.46), base_e * 0.35, span * 0.95, span * 1.15, (0.94, 0.96, 1.0))

    cam_data = bpy.data.cameras.new("ShieldCam")
    cam_data.lens = 82.0
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.2, span * 0.002)
    cam_data.clip_end = max(12000.0, span * 25.0)
    cam_obj = bpy.data.objects.new("ShieldCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    def _aim_shield_cam(az_deg: float, el_deg: float, box_h: float, box_w: float, z_center: float, res_w: int, res_h: int, margin: float = 1.15):
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(res_w) / max(float(res_h), 1.0)
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        eff_w = abs(box_w * math.cos(az_r)) + abs(y_span * math.sin(az_r))
        dist_v = (0.5 * box_h * margin) / tan_v
        dist_h = (0.5 * max(eff_w, box_w * 0.72) * margin) / tan_h
        dist = max(dist_v, dist_h) + 0.45 * y_span
        look = mathutils.Vector((0.0, 0.0, z_center))
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            look.z + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    mode = str(cfg.get("mode", "shield_single"))
    if mode == "shield_single":
        mat_kind = str(cfg.get("material", "forged_bronze"))
        mat = _build_vase_material(bpy, mat_kind)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if mat_kind == "clay":
            if bg:
                bg.inputs["Strength"].default_value = 0.78
            key_ld.energy = base_e * 1.45
            fill_ld.energy = base_e * 0.55
            rim_ld.energy = base_e * 0.85
        az = float(payload.get("azim_deg")) if payload.get("azim_deg") is not None else float(cfg["angles"][0][0])
        el = float(payload.get("elev_deg")) if payload.get("elev_deg") is not None else float(cfg["angles"][0][1])
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        _aim_shield_cam(az, el, h_span, x_span, h_span * 0.50, width, height, margin=1.14)
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        return

    panel_w = max(width // 4, 420)
    panel_h = height
    scene.render.resolution_x = panel_w
    scene.render.resolution_y = panel_h

    mat_bronze = _build_vase_material(bpy, "forged_bronze")
    mat_clay = _build_vase_material(bpy, "clay")
    mat_steel = _build_vase_material(bpy, "forged_steel")

    panels_spec = [
        (mat_bronze, -22.0, 8.0, h_span, x_span, h_span * 0.50, 1.14, (0.026, 0.030, 0.038, 1.0), 0.36, 2.8, 0.72, 2.2, 0.25),
        (mat_clay, 42.0, 10.0, h_span, x_span, h_span * 0.50, 1.15, (0.93, 0.94, 0.96, 1.0), 0.76, 1.45, 0.58, 0.85, 0.35),
        (mat_steel, -14.0, 9.0, h_span * 0.52, x_span * 0.52, h_span * 0.52, 1.05, (0.028, 0.032, 0.042, 1.0), 0.38, 2.7, 0.80, 2.0, 0.25),
        (mat_clay, 152.0, 14.0, h_span, x_span, h_span * 0.50, 1.15, (0.14, 0.16, 0.21, 1.0), 0.42, 0.30, 0.30, 2.55, 0.95),
    ]
    for idx, (mat, az, el, bh, bw, zc, mg, bg_c, bg_s, ke, fe, re, rke) in enumerate(panels_spec):
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        key_ld.energy = base_e * ke
        fill_ld.energy = base_e * fe
        rim_ld.energy = base_e * re
        rear_key.energy = base_e * rke
        _aim_shield_cam(az, el, bh, bw, zc, panel_w, panel_h, margin=mg)
        tp = out_path.with_name(f"{out_path.stem}_p{idx}.png")
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)


def _run_inside_blender(payload: Dict[str, object]) -> None:
    import bpy  # type: ignore
    import mathutils  # type: ignore

    stl_path = Path(str(payload["stl"]))
    out_path = Path(str(payload["out"]))
    preset_name = str(payload.get("preset", "clay"))
    cfg = PRESETS.get(preset_name, PRESETS["clay"])
    width = int(payload.get("width", 1200))
    height = int(payload.get("height", 1200))
    samples = int(payload.get("samples", 48))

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

    # Import STL
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(stl_path))

    objs = [o for o in scene.objects if o.type == "MESH"]
    if not objs:
        raise RuntimeError(f"No mesh objects imported from {stl_path}")
    obj = objs[0]

    if str(cfg.get("mode", "")).startswith("vase_"):
        _run_vase_studio_inside_blender(bpy, mathutils, scene, obj, cfg, payload, out_path, width, height)
        return
    if str(cfg.get("mode", "")).startswith("weapon_"):
        _run_weapon_studio_inside_blender(bpy, mathutils, scene, obj, cfg, payload, out_path, width, height)
        return
    if str(cfg.get("mode", "")).startswith("shield_"):
        _run_shield_studio_inside_blender(bpy, mathutils, scene, obj, cfg, payload, out_path, width, height)
        return
    if str(cfg.get("mode", "")) == "ortho_clay_0deg":
        bpy.context.view_layer.update()
        cs = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
        xs, ys, zs = [c.x for c in cs], [c.y for c in cs], [c.z for c in cs]
        cx, cy, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
        sx, sy, sz = max(1.0, max(xs) - min(xs)), max(1.0, max(ys) - min(ys)), max(1.0, max(zs) - min(zs))
        obj.location = (-cx, -cy, -cz)
        _apply_smooth_with_crisp_creases(bpy, obj, split_angle_deg=35.0)
        mat = bpy.data.materials.new("HonestOrthoClay")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.50, 0.52, 0.55, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.62
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        try:
            scene.view_settings.view_transform = "AgX"
            scene.view_settings.look = "AgX - Medium Contrast"
        except Exception:
            pass
        scene.view_settings.exposure = 0.10
        world = bpy.data.worlds.new("OrthoClayWorld")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = cfg["bg_rgba"]
        bg.inputs["Strength"].default_value = 0.72
        span = max(sx, sy, sz)
        d = span * 2.1
        base_e = d * d * 2.8
        for lname, loc, energy, sz_l, col in (
            ("KeyUpperLeft", (-d * 0.95, -d * 1.05, d * 0.65), base_e * 2.05, span * 0.95, (1.0, 0.99, 0.97)),
            ("FillRight", (d * 1.15, -d * 0.95, d * 0.20), base_e * 0.75, span * 1.30, (0.92, 0.95, 1.0)),
            ("TopSoft", (0.0, -d * 0.55, d * 1.35), base_e * 0.55, span * 1.10, (1.0, 1.0, 1.0)),
        ):
            ld = bpy.data.lights.new(lname, "AREA")
            ld.energy = energy
            ld.size = sz_l
            ld.color = col
            lo = bpy.data.objects.new(lname, ld)
            scene.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = (mathutils.Vector((0, 0, 0)) - lo.location).to_track_quat("-Z", "Y").to_euler()
        cam_d = bpy.data.cameras.new("OrthoCam")
        cam_d.type = "ORTHO"
        cam_d.sensor_fit = "VERTICAL"
        aspect = float(width) / max(1.0, float(height))
        cam_d.ortho_scale = max(sz * 1.12, (sx * 1.12) / max(0.1, aspect))
        cam_d.clip_start = 0.5
        cam_d.clip_end = span * 25.0
        cam_o = bpy.data.objects.new("OrthoCam", cam_d)
        scene.collection.objects.link(cam_o)
        cam_o.location = (0.0, -d * 1.6, 0.0)
        cam_o.rotation_euler = (mathutils.Vector((0, 0, 0)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam_o
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        return

    # Center bounding box at origin
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    cx, cy, cz = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
    dx_b = max(xs) - min(xs)
    dy_b = max(ys) - min(ys)
    dz_b = max(zs) - min(zs)
    span = max(dx_b, dy_b, dz_b, 1.0)
    diag_3d = max(math.sqrt(dx_b * dx_b + dy_b * dy_b + dz_b * dz_b), 1.0)
    obj.location = (-cx, -cy, -cz)
    if cfg.get("floating"):
        obj.rotation_euler = (math.radians(14.0), math.radians(-18.0), math.radians(10.0))

    # Material
    mat = bpy.data.materials.new(name=f"CosplayDad_{preset_name}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = cfg["base_color"]
        bsdf.inputs["Metallic"].default_value = cfg["metallic"]
        bsdf.inputs["Roughness"].default_value = cfg["roughness"]
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    # World lighting
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = cfg["bg_rgba"]
        bg.inputs["Strength"].default_value = 0.85 if preset_name != "bronze" else 0.35

    # 3-point raking studio lights
    def _add_area(name: str, loc, energy: float, size: float):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        direction = mathutils.Vector((0.0, 0.0, 0.0)) - mathutils.Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    d = span * 2.1
    _add_area("Key", (d * 0.9, -d * 1.1, d * 0.8), energy=span * span * 0.9, size=span * 0.9)
    _add_area("Fill", (-d * 1.1, -d * 0.6, d * 0.4), energy=span * span * 0.35, size=span * 1.2)
    _add_area("Rim", (0.0, d * 1.2, d * 0.7), energy=span * span * 0.55, size=span * 0.8)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 65.0
    cam_data.clip_start = max(0.1, span * 0.005)
    cam_data.clip_end = max(10000.0, span * 20.0)
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    angles = list(cfg["angles"])  # type: ignore[arg-type]
    if payload.get("azim_deg") is not None or payload.get("elev_deg") is not None:
        az_val = float(payload["azim_deg"]) if payload.get("azim_deg") is not None else 0.0
        el_val = float(payload["elev_deg"]) if payload.get("elev_deg") is not None else 14.0
        angles = [(az_val, el_val)]

    scene.render.image_settings.file_format = "PNG"
    if cfg.get("fit_3d_diagonal"):
        # True 3D bounding-sphere diagonal framing: crisp ~65-75% hero fill with zero clipped corners!
        cam_data.lens = 58.0
        dist = diag_3d * 1.62
        if bg:
            bg.inputs["Strength"].default_value = 0.56
    else:
        dist = span * 2.25

    if len(angles) == 1:
        az, el = angles[0]
        az_r, el_r = math.radians(az), math.radians(el)
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (
            (mathutils.Vector((0, 0, 0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        )
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        return

    # Multi-view 2x2 turnaround sheet
    tile_w, tile_h = max(width // 2, 320), max(height // 2, 320)
    scene.render.resolution_x = tile_w
    scene.render.resolution_y = tile_h
    tiles = []
    for idx, (az, el) in enumerate(angles[:4]):
        az_r, el_r = math.radians(az), math.radians(el)
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (
            (mathutils.Vector((0, 0, 0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        )
        tile_p = out_path.with_name(f"{out_path.stem}_tile{idx}.png")
        scene.render.filepath = str(tile_p)
        bpy.ops.render.render(write_still=True)
        tiles.append(tile_p)
    # 2x2 contact sheet is stitched host-side in `_compose_preset_audit_sheet` (Blender Python often lacks Pillow)


def main(argv: Optional[Sequence[str]] = None) -> int:
    # Detect headless Blender invocation (`blender -b --python render.py -- <json|@file>`)
    if "--" in sys.argv and "bpy" in sys.modules:
        raw_arg = sys.argv[sys.argv.index("--") + 1]
        if raw_arg.startswith("@"):
            payload = json.loads(Path(raw_arg[1:]).read_text(encoding="utf-8"))
        else:
            payload = json.loads(raw_arg)
        if isinstance(payload, dict) and "batch" in payload:
            for item in payload["batch"]:
                _run_inside_blender(item)
            return 0
        _run_inside_blender(payload)
        return 0

    ap = argparse.ArgumentParser(description="Unified @CosplayDad3D headless Blender studio renderer")
    ap.add_argument("stl", help="Path to input .stl file")
    ap.add_argument("-o", "--out", help="Output .png path (defaults beside STL)")
    ap.add_argument("--preset", choices=sorted(PRESETS.keys()), default="clay")
    ap.add_argument("--size", default="1200x1200", help="WxH resolution (e.g. 1600x1200)")
    ap.add_argument("--samples", type=int, default=48, help="Cycles render samples")
    ap.add_argument("--azim", type=float, default=None, help="Override camera azimuth degrees")
    ap.add_argument("--elev", type=float, default=None, help="Override camera elevation degrees")
    args = ap.parse_args(argv)

    w_str, h_str = args.size.lower().split("x", 1)
    stl_p = Path(args.stl)
    out_p = Path(args.out) if args.out else stl_p.with_name(f"{stl_p.stem}_{args.preset}.png")
    res = render_stl(
        stl_p,
        out_p,
        preset=args.preset,
        width=int(w_str),
        height=int(h_str),
        samples=args.samples,
        azim_deg=args.azim,
        elev_deg=args.elev,
    )
    print(f"[render] Rendered {args.preset} studio image -> {res}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
