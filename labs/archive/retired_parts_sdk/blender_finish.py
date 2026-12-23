"""
Deterministic Headless Blender 5.2 Cast-Metal Fillet & Sculpt Finish Bridge (`blender_finish.py`)
=================================================================================================
Zero-Tripo, 100% programmatic post-CAD finishing pass using headless Blender 5.2:
  - `cast_metal_fillet`: Subtle voxel-remesh + crease-preserving corrective smooth + quadric
    decimation that turns harsh 90-degree CAD boolean junctions into authentic lost-wax cast
    bronze fillets while keeping razor blade edges & deep bas-relief crisp!
  - `organic_bone_sculpt`: Adds procedural 3D bone porosity / Voronoi trabecular micro-pitting
    + organic crease smoothing for skeletal/coral props!
Always validated via AutoLab Blind Shuffled A/B against the raw CAD STL — kept ONLY if it wins!
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Optional


def apply_blender_finish(
    stl_in: Path,
    stl_out: Path,
    mode: str = "cast_metal_fillet",
    voxel_size_mm: float = 0.55,
    smooth_iters: int = 4,
    smooth_factor: float = 0.45,
    target_tris: int = 240_000,
    displace_strength_mm: float = 0.0,
    displace_scale: float = 6.0,
) -> Path:
    """Run headless Blender 5.2 deterministic finishing pass on `stl_in` -> `stl_out`."""
    from cosplaydad.config import find_blender_exe

    stl_in = Path(stl_in).resolve()
    stl_out = Path(stl_out).resolve()
    stl_out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "stl_in": str(stl_in),
        "stl_out": str(stl_out),
        "mode": mode,
        "voxel_size_mm": float(voxel_size_mm),
        "smooth_iters": int(smooth_iters),
        "smooth_factor": float(smooth_factor),
        "target_tris": int(target_tris),
        "displace_strength_mm": float(displace_strength_mm),
        "displace_scale": float(displace_scale),
    }
    cmd = [
        find_blender_exe(),
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        json.dumps(payload),
    ]
    from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock

    with acquire_blender_gpu_lock():
        res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not stl_out.is_file():
        raise RuntimeError(f"Blender finish failed (rc={res.returncode}):\n{res.stderr[-1200:]}\n{res.stdout[-800:]}")
    return stl_out


def _run_inside_blender(payload: dict) -> None:
    import bpy  # type: ignore

    bpy.ops.wm.read_factory_settings(use_empty=True)
    stl_in = payload["stl_in"]
    stl_out = payload["stl_out"]
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=stl_in)
    else:
        bpy.ops.import_mesh.stl(filepath=stl_in)

    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not objs:
        raise RuntimeError(f"No mesh imported from {stl_in}")
    obj = objs[0]
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    mode = str(payload.get("mode", "cast_metal_fillet"))
    vox = float(payload.get("voxel_size_mm", 0.55))
    s_it = int(payload.get("smooth_iters", 4))
    s_fac = float(payload.get("smooth_factor", 0.45))
    target_tris = int(payload.get("target_tris", 240_000))
    disp_str = float(payload.get("displace_strength_mm", 0.0))
    disp_sc = float(payload.get("displace_scale", 6.0))

    if mode in ("cast_metal_fillet", "organic_bone_sculpt"):
        # 1. Exact Voxel Remesh welds all intersecting boolean seams cleanly into 1 organic/cast shell
        rem = obj.modifiers.new("AutoRemesh", "REMESH")
        rem.mode = "VOXEL"
        rem.voxel_size = vox
        rem.adaptivity = 0.0
        rem.use_smooth_shade = False
        bpy.ops.object.modifier_apply(modifier=rem.name)

        # 2. Optional procedural 3D surface texture (subtle hammered bronze OR organic bone pitting!)
        if disp_str > 0.0:
            tex = bpy.data.textures.new("AutoFinishTex", type="VORONOI" if mode == "organic_bone_sculpt" else "MUSGRAVE")
            tex.noise_scale = disp_sc
            disp = obj.modifiers.new("AutoDisp", "DISPLACE")
            disp.texture = tex
            disp.texture_coords = "OBJECT"
            disp.strength = disp_str
            disp.mid_level = 0.5
            bpy.ops.object.modifier_apply(modifier=disp.name)

        # 3. Corrective Smooth (preserves volume & crisp high-relief while adding silky cast fillets!)
        if s_it > 0:
            sm = obj.modifiers.new("AutoSmooth", "CORRECTIVE_SMOOTH")
            sm.factor = s_fac
            sm.iterations = s_it
            sm.smooth_type = "LENGTH_WEIGHTED"
            bpy.ops.object.modifier_apply(modifier=sm.name)

    # 4. Triangulate & collapse cleanly to target_tris budget while keeping sharp bevels crisp
    tri = obj.modifiers.new("AutoTri", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)

    cur_polys = len(obj.data.polygons)
    if cur_polys > target_tris:
        dec = obj.modifiers.new("AutoDec", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = max(0.05, float(target_tris) / float(cur_polys))
        bpy.ops.object.modifier_apply(modifier=dec.name)

    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=stl_out, export_selected_objects=True, ascii_format=False)
    else:
        bpy.ops.export_mesh.stl(filepath=stl_out, use_selection=True, ascii=False)


if __name__ == "__main__":
    if "--" in sys.argv:
        _run_inside_blender(json.loads(sys.argv[sys.argv.index("--") + 1]))
