"""
90-Degree Edge-On Distal Taper & Zone-PBR 4-Panel Audit Renderer
(`cosplaydad.cad.edge_audit_render`)
================================================================
Production AutoLab 4-panel geometric & tactile audit renderer:
  1. Hero 3/4 (Zone-Masked PBR when `zones_npy` is given, else Monochrome Forged Bronze)
  2. Honest Matte Clay 3/4 with directional gallery raking spot (`18 deg` azimuth)
  3. True 90-Degree Edge-On Distal Taper View in Honest Matte Clay (exposes slab thickness)
  4. Hero Macro Close-Up (Zone-Masked PBR when `zones_npy` is given, else Forged Steel)

ZERO fake normal/bump maps and ZERO image textures: every visible micro-detail is 100% real
3D mesh geometry inside the STL, shaded purely by Principled BSDF + 3D Ambient Occlusion +
geometry Pointiness. GPU Cycles renders are serialized with `acquire_blender_gpu_lock()`.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from contextlib import nullcontext
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

# Ensure repo root is on sys.path even inside Blender's bundled Python
for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break


def save_zone_ids_for_stl(
    stl_path: Path,
    zones: Sequence[Any],
    edge_tol_mm: float = 6.2,
    out_npy: Optional[Path] = None,
) -> Path:
    """
    Compute per-face material class IDs strictly from `FinishZoneSpec` instances or dicts:
      0 = cast_metal, 1 = forged_metal, 2 = wood, 3 = leather,
      4 = protect_crest, 5 = protect_edge
    """
    import trimesh

    stl_path = Path(stl_path).resolve()
    # process=False preserves exact raw STL face count & ordering matching Blender's wm.stl_import!
    m = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    fc = m.triangles_center  # (F, 3)
    z_min, z_max = float(fc[:, 2].min()), float(fc[:, 2].max())
    z_span = max(z_max - z_min, 1e-6)
    x_min, x_max = float(fc[:, 0].min()), float(fc[:, 0].max())
    x_span = max(x_max - x_min, 1e-6)

    z_id = np.full(len(fc), 0, dtype=np.uint8)
    pri = np.zeros(len(fc), dtype=np.int32)
    z_map = {
        "cast_metal": 0,
        "forged_metal": 1,
        "forged_steel": 1,
        "wood": 2,
        "leather": 3,
        "protect_crest": 4,
        "protect_edge": 5,
    }
    norm_zones = [asdict(z) if is_dataclass(z) else dict(z) for z in zones]
    for zs in sorted(norm_zones, key=lambda x: int(x.get("priority", 10))):
        zt = str(zs["zone_type"])
        if zt not in z_map:
            continue
        is_frac = bool(zs.get("is_frac", False))
        z0, z1 = float(zs["z_range"][0]), float(zs["z_range"][1])
        if is_frac:
            z0 = z_min + z0 * z_span
            z1 = z_min + z1 * z_span
        mask = (fc[:, 2] >= z0) & (fc[:, 2] <= z1)
        if zs.get("x_range") is not None:
            x0, x1 = float(zs["x_range"][0]), float(zs["x_range"][1])
            if is_frac:
                x0 = x_min + x0 * x_span
                x1 = x_min + x1 * x_span
            mask &= (fc[:, 0] >= x0) & (fc[:, 0] <= x1)
        if zs.get("y_abs_min") is not None:
            mask &= np.abs(fc[:, 1]) >= float(zs["y_abs_min"])
        if zs.get("y_abs_max") is not None:
            mask &= np.abs(fc[:, 1]) <= float(zs["y_abs_max"])
        if zs.get("polygon_xz") is not None:
            poly = zs["polygon_xz"]
            inside = np.zeros(len(fc), dtype=bool)
            n_p = len(poly)
            j = n_p - 1
            for i in range(n_p):
                xi, zi = float(poly[i][0]), float(poly[i][1])
                xj, zj = float(poly[j][0]), float(poly[j][1])
                cond = ((zi > fc[:, 2]) != (zj > fc[:, 2])) & (
                    fc[:, 0] < (xj - xi) * (fc[:, 2] - zi) / ((zj - zi) + 1e-12) + xi
                )
                inside ^= cond
                j = i
            mask &= inside
        zp = int(zs.get("priority", 10))
        hit = mask & (zp >= pri)
        z_id[hit] = z_map[zt]
        pri[hit] = zp

    target_npy = Path(out_npy).resolve() if out_npy is not None else stl_path.with_suffix(".face_zones.npy")
    target_npy.parent.mkdir(parents=True, exist_ok=True)
    np.save(target_npy, z_id)
    return target_npy


def render_zone_pbr_batch(
    jobs: Sequence[Dict[str, Any]],
    samples: int = 44,
    use_gpu_lock: bool = True,
) -> List[Path]:
    """
    Render one or more STL audit4 / hero plates inside a single headless Blender session.
    If a job omits `zones_npy` (or sets it to `None`), renders in honest monochrome metal/clay.
    """
    from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
    from cosplaydad.config import find_blender_exe

    clamped = min(44, max(16, int(samples)))
    norm = []
    for j in jobs:
        out_p = Path(j["out"]).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        z_npy = j.get("zones_npy")
        norm.append(
            {
                "stl": str(Path(j["stl"]).resolve()),
                "zones_npy": str(Path(z_npy).resolve()) if z_npy else None,
                "out": str(out_p),
                "mode": str(j.get("mode", "audit4")),
                "macro_z_frac": list(j.get("macro_z_frac", [0.06, 0.44])),
                "macro_azim": float(j.get("macro_azim", -15.0)),
                "macro_elev": float(j.get("macro_elev", 8.0)),
                "edge_azim_deg": float(j.get("edge_azim_deg", 90.0)),
                "width": int(j.get("width", 2160 if j.get("mode", "audit4") == "audit4" else 720)),
                "height": int(j.get("height", 860 if j.get("mode", "audit4") == "audit4" else 960)),
                "samples": min(44, max(16, int(j.get("samples", clamped)))),
            }
        )

    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump({"batch": norm}, tf)
        payload_file = Path(tf.name)

    cmd = [
        find_blender_exe(),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        f"@{payload_file}",
    ]
    lock_ctx = acquire_blender_gpu_lock() if use_gpu_lock else nullcontext()
    try:
        with lock_ctx:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    finally:
        payload_file.unlink(missing_ok=True)
    if res.returncode != 0:
        raise RuntimeError(f"Edge-on 4-panel audit render failed (rc={res.returncode}):\n{res.stderr[-1800:]}")

    from cosplaydad.cad.sheets import compose_horizontal_panels

    outs: List[Path] = []
    for job_idx, j in enumerate(norm):
        op = Path(j["out"])
        if j["mode"] == "audit4":
            p_files = [op.with_name(f"{op.stem}_j{job_idx}_p{i}.png") for i in range(4)]
            try:
                if not all(p.is_file() for p in p_files):
                    raise RuntimeError(f"Edge-on 4-panel audit missing panel PNGs for {op}")
                if j["zones_npy"]:
                    labels = [
                        "1. ZONE-MASKED PBR HERO (NO TEXTURES)",
                        "2. HONEST MATTE CLAY (MONOCHROME)",
                        "3. EDGE-ON DISTAL TAPER (CLAY)",
                        "4. ZONE-MASKED PBR MACRO (GEOM ONLY)",
                    ]
                else:
                    labels = [
                        "1. FORGED BRONZE 3/4 (MONOCHROME)",
                        "2. HONEST MATTE CLAY (RAKING 18 DEG)",
                        "3. EDGE-ON DISTAL TAPER (CLAY)",
                        "4. FORGED STEEL MACRO (GEOM ONLY)",
                    ]
                colors = [
                    (240, 242, 248),
                    (240, 242, 248),
                    (132, 218, 255),
                    (240, 242, 248),
                ]
                compose_horizontal_panels(
                    p_files,
                    op,
                    labels=labels,
                    label_colors=colors,
                    hdr_h=36,
                    font_size=14,
                )
            finally:
                for tp in p_files:
                    tp.unlink(missing_ok=True)
        if not op.is_file():
            raise RuntimeError(f"Edge-on audit render did not produce expected output: {op}")
        outs.append(op)
    return outs


def render_edge_on_audit4(
    stl_path: Path,
    out_path: Path,
    zones_npy: Optional[Path] = None,
    macro_z_frac: Tuple[float, float] = (0.06, 0.44),
    macro_azim: float = -15.0,
    macro_elev: float = 8.0,
    edge_azim_deg: float = 90.0,
    width: int = 2160,
    height: int = 860,
    samples: int = 44,
    use_gpu_lock: bool = True,
) -> Path:
    """Convenience single-STL wrapper for the 4-panel 90-degree Edge-On Distal Taper Audit."""
    outs = render_zone_pbr_batch(
        [
            {
                "stl": Path(stl_path),
                "zones_npy": Path(zones_npy) if zones_npy is not None else None,
                "out": Path(out_path),
                "mode": "audit4",
                "macro_z_frac": list(macro_z_frac),
                "macro_azim": float(macro_azim),
                "macro_elev": float(macro_elev),
                "edge_azim_deg": float(edge_azim_deg),
                "width": int(width),
                "height": int(height),
                "samples": int(samples),
            }
        ],
        samples=samples,
        use_gpu_lock=use_gpu_lock,
    )
    return outs[0]


def _make_pbr_mat(
    bpy,
    name: str,
    lo_rgba,
    hi_rgba,
    metallic: float,
    rough: float,
    ao_dist: float = 12.0,
    cavity_rough_boost: float = 0.16,
):
    """Pure geometry-driven Principled BSDF material (ZERO image textures, ZERO bump maps)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = ao_dist

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.46
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.56
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(geom.outputs["Pointiness"], ramp.inputs["Fac"])

    mix_f = nt.nodes.new("ShaderNodeMath")
    mix_f.operation = "MULTIPLY_ADD"
    mix_f.inputs[1].default_value = 0.25
    nt.links.new(ramp.outputs["Color"], mix_f.inputs[0])
    nt.links.new(ao.outputs["AO"], mix_f.inputs[2])
    mix_f.use_clamp = True

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = lo_rgba
    mix.inputs["B"].default_value = hi_rgba
    nt.links.new(mix_f.outputs["Value"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = min(0.95, rough + cavity_rough_boost)
    mr.inputs["To Max"].default_value = max(0.18, rough - 0.05)
    mr.clamp = True
    nt.links.new(ao.outputs["AO"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _render_job(job: Dict[str, Any], job_idx: int = 0) -> None:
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

    mesh_objs = [o for o in scene.objects if o.type == "MESH"]
    if not mesh_objs:
        raise RuntimeError(f"No mesh object imported from STL: {job['stl']}")
    obj = mesh_objs[0]
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs, ys, zs = [c.x for c in corners], [c.y for c in corners], [c.z for c in corners]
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
    mod.split_angle = math.radians(32.0)
    mod.use_edge_sharp = False

    m_bronze = _make_pbr_mat(bpy, "CastBronze", (0.052, 0.038, 0.020, 1.0), (0.33, 0.24, 0.13, 1.0), 0.86, 0.44, 14.0, 0.22)
    m_iron = _make_pbr_mat(bpy, "ForgedIron", (0.032, 0.035, 0.042, 1.0), (0.19, 0.21, 0.24, 1.0), 0.78, 0.52, 14.0, 0.22)
    m_wood = _make_pbr_mat(bpy, "OiledWalnut", (0.030, 0.017, 0.008, 1.0), (0.140, 0.080, 0.036, 1.0), 0.0, 0.80, 12.0, 0.12)
    m_lth = _make_pbr_mat(bpy, "DarkCowhide", (0.014, 0.010, 0.008, 1.0), (0.058, 0.036, 0.022, 1.0), 0.0, 0.74, 10.0, 0.14)
    m_crest = _make_pbr_mat(bpy, "BurnishBronze", (0.078, 0.055, 0.028, 1.0), (0.42, 0.31, 0.16, 1.0), 0.88, 0.37, 12.0, 0.20)
    m_edge = _make_pbr_mat(bpy, "SatinSteel", (0.18, 0.20, 0.23, 1.0), (0.60, 0.62, 0.66, 1.0), 0.90, 0.39, 12.0, 0.18)
    m_clay = _make_pbr_mat(bpy, "HonestClay", (0.12, 0.13, 0.15, 1.0), (0.45, 0.46, 0.49, 1.0), 0.0, 0.54, 14.0, 0.0)

    z_arr = np.load(job["zones_npy"]) if job.get("zones_npy") else None
    pbr_mats = [m_bronze, m_iron, m_wood, m_lth, m_crest, m_edge]

    def _assign_single(mat):
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        obj.data.polygons.foreach_set("material_index", np.zeros(len(obj.data.polygons), dtype=np.int32))

    def _assign_pbr(macro: bool = False):
        if z_arr is None or len(z_arr) == 0:
            _assign_single(m_edge if macro else m_bronze)
            return
        obj.data.materials.clear()
        for mm in pbr_mats:
            obj.data.materials.append(mm)
        if len(z_arr) == len(obj.data.polygons):
            obj.data.polygons.foreach_set("material_index", z_arr.astype(np.int32))
        else:
            for i, poly in enumerate(obj.data.polygons):
                poly.material_index = int(z_arr[min(i, len(z_arr) - 1)])

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.22

    world = bpy.data.worlds.new("PBRWorld")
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
        return ld, lo

    d = span * 1.9
    base_e = d * d * 4.5
    key_ld, key_lo = _add_area("Key", (-d * 0.95, -d * 0.90, h_span * 0.56), base_e * 2.6, span * 0.48, span * 1.35, (1.0, 0.96, 0.90))
    fill_ld, _ = _add_area("Fill", (d * 1.15, -d * 0.65, h_span * 0.46), base_e * 0.85, span * 0.78, span * 1.25, (0.84, 0.91, 1.0))
    rim_ld, rim_lo = _add_area("Rim", (d * 0.60, d * 1.10, h_span * 0.54), base_e * 2.35, span * 0.52, span * 1.35, (1.0, 0.92, 0.80))
    top_ld, _ = _add_area("Top", (0.0, -d * 0.35, h_span + d * 0.85), base_e * 0.62, span * 0.85, span * 0.85, (0.96, 0.98, 1.0))

    cam_data = bpy.data.cameras.new("PBRCam")
    cam_data.sensor_width = 36.0
    cam_data.sensor_height = 24.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.clip_start = max(0.1, span * 0.002)
    cam_data.clip_end = max(12000.0, span * 30.0)
    cam_obj = bpy.data.objects.new("PBRCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.image_settings.file_format = "PNG"

    def _aim(az_deg, el_deg, bh, bw, zc, rw, rh, mg=1.05, ln=85.0, edge=False):
        cam_data.lens = ln
        az_r, el_r = math.radians(az_deg), math.radians(el_deg)
        aspect = float(rw) / max(float(rh), 1.0)
        tan_v = (cam_data.sensor_height * 0.5) / cam_data.lens
        tan_h = tan_v * aspect
        dist = max((0.5 * bh * mg) / tan_v, (0.5 * bw * mg) / tan_h) + (
            0.35 * x_span if edge else 0.16 * xy_span
        )
        look = mathutils.Vector((0.0, 0.0, zc))
        cam_obj.location = (
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            look.z + dist * math.sin(el_r),
        )
        cam_obj.rotation_euler = (look - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    out_p = Path(job["out"])
    if job["mode"] == "hero":
        _assign_pbr(macro=False)
        if bg:
            bg.inputs["Color"].default_value = (0.025, 0.028, 0.036, 1.0)
            bg.inputs["Strength"].default_value = 0.42
        scene.render.resolution_x = job["width"]
        scene.render.resolution_y = job["height"]
        _aim(-14.0, 5.0, h_span, x_span * 1.05, h_span * 0.50, job["width"], job["height"], mg=1.05)
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        return

    w_tot, ph = int(job["width"]), int(job["height"])
    w0 = max(180, int(w_tot * 0.25))
    w1 = max(180, int(w_tot * 0.25))
    w2 = max(140, int(w_tot * 0.20))
    w3 = max(200, w_tot - w0 - w1 - w2)
    z0f, z1f = job["macro_z_frac"]
    bh_m, zc_m = h_span * max(0.18, z1f - z0f), h_span * 0.5 * (z0f + z1f)

    panels = [
        (w0, True, False, -14.0, 5.0, h_span, x_span * 1.05, h_span * 0.50, 1.05, 85.0, False, (0.026, 0.030, 0.038, 1.0), 0.42, 2.7, 0.85, 2.35, 0.62),
        (w1, False, False, 18.0, 5.5, h_span, x_span * 1.06, h_span * 0.50, 1.05, 85.0, False, (0.58, 0.61, 0.66, 1.0), 0.28, 3.45, 0.14, 1.95, 0.26),
        (w2, False, False, job["edge_azim_deg"], 1.0, h_span, max(y_span * 1.40, h_span * 0.13), h_span * 0.50, 1.05, 125.0, True, (0.58, 0.62, 0.68, 1.0), 0.40, 2.85, 0.34, 1.95, 0.44),
        (w3, True, True, job["macro_azim"], job["macro_elev"], bh_m, max(x_span * 0.92, bh_m * 0.60), zc_m, 1.05, 95.0, False, (0.028, 0.032, 0.042, 1.0), 0.44, 2.95, 0.78, 2.45, 0.60),
    ]
    for idx, (pw, use_pbr, is_macro, az, el, bh, bw, zc, mg, ln, is_edge, bg_c, bg_s, ke, fe, re, te) in enumerate(panels):
        if use_pbr:
            _assign_pbr(macro=is_macro)
        else:
            _assign_single(m_clay)
        if bg:
            bg.inputs["Color"].default_value = bg_c
            bg.inputs["Strength"].default_value = bg_s
        key_ld.energy, fill_ld.energy, rim_ld.energy, top_ld.energy = (
            base_e * ke,
            base_e * fe,
            base_e * re,
            base_e * te,
        )
        if is_edge:
            x_sign = 1.0 if math.sin(math.radians(float(az))) >= 0.0 else -1.0
            key_ld.size, key_ld.size_y = span * 0.38, span * 1.10
            key_lo.location = (x_sign * d * 1.15, -d * 0.78, h_span * 0.55)
            rim_lo.location = (-x_sign * d * 0.90, d * 0.95, h_span * 0.55)
        elif not use_pbr:
            key_ld.size, key_ld.size_y = span * 0.18, span * 0.46
            key_lo.location = (-d * 1.38, -d * 0.52, h_span * 0.62)
            rim_lo.location = (d * 0.78, d * 1.05, h_span * 0.54)
        else:
            key_ld.size, key_ld.size_y = span * 0.34, span * 0.95
            key_lo.location = (-d * 1.05, -d * 0.82, h_span * 0.56)
            rim_lo.location = (d * 0.60, d * 1.10, h_span * 0.54)
        key_lo.rotation_euler = (target_pt - key_lo.location).to_track_quat("-Z", "Y").to_euler()
        rim_lo.rotation_euler = (target_pt - rim_lo.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x, scene.render.resolution_y = pw, ph
        _aim(az, el, bh, bw, zc, pw, ph, mg=mg, ln=ln, edge=is_edge)
        scene.render.filepath = str(out_p.with_name(f"{out_p.stem}_j{job_idx}_p{idx}.png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        raw_arg = sys.argv[sys.argv.index("--") + 1]
        if raw_arg.startswith("@"):
            payload_data = json.loads(Path(raw_arg[1:]).read_text(encoding="utf-8"))
        else:
            payload_data = json.loads(raw_arg)
        for j_i, jb in enumerate(payload_data.get("batch", [])):
            _render_job(jb, job_idx=j_i)
