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
}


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
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(payload),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"Blender studio render failed (exit {res.returncode}):\n{res.stderr[-1200:]}"
        )
    return out_path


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

    # Center bounding box at origin
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    cx, cy, cz = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1.0)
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
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    angles = list(cfg["angles"])  # type: ignore[arg-type]
    if payload.get("azim_deg") is not None or payload.get("elev_deg") is not None:
        angles = [(float(payload.get("azim_deg") or 0.0), float(payload.get("elev_deg") or 14.0))]

    scene.render.image_settings.file_format = "PNG"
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

    # Stitch 2x2 contact sheet using Blender's image buffer or PIL if available
    try:
        from PIL import Image

        sheet = Image.new("RGBA", (tile_w * 2, tile_h * 2), (255, 255, 255, 255))
        for idx, tp in enumerate(tiles):
            im = Image.open(tp).convert("RGBA")
            sheet.paste(im, ((idx % 2) * tile_w, (idx // 2) * tile_h))
            tp.unlink(missing_ok=True)
        sheet.save(out_path)
    except Exception:
        # Fallback: copy first tile if Pillow isn't inside Blender's bundled Python
        tiles[0].replace(out_path)


def main(argv: Optional[Sequence[str]] = None) -> int:
    # Detect headless Blender invocation (`blender -b --python render.py -- <json>`)
    if "--" in sys.argv and "bpy" in sys.modules:
        payload = json.loads(sys.argv[sys.argv.index("--") + 1])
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
