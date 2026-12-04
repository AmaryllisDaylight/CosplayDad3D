#!/usr/bin/env python3
"""
Headless Blender Cycles Studio Renderer for MakerWorld Tabletop SCAD Suite
Usage:
    blender --background --factory-startup --python render_blender_studio.py
"""

import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

SUITE_DIR = Path(__file__).resolve().parent
EXAMPLES_DIR = SUITE_DIR / "examples"

RES_X = 1600
RES_Y = 1200
SAMPLES = 64

AZIMUTH_DEG = 35.0
ELEVATION_DEG = 32.0
LENS_MM = 50.0
SENSOR_WIDTH_MM = 36.0
FRAME_FILL = 0.70


def srgb_to_linear_channel(c: float) -> float:
    """Convert a single 0..1 sRGB component to linear RGB."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    """Convert #RRGGBB hex string to scene-linear RGBA tuple."""
    h = hex_str.lstrip("#")
    r = srgb_to_linear_channel(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear_channel(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear_channel(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def kelvin_to_linear_rgb(kelvin: float) -> tuple[float, float, float]:
    """Approximate blackbody color temperature (5500K-6500K studio range) in scene-linear RGB."""
    temp = kelvin / 100.0
    if temp <= 66.0:
        r = 1.0
        g = max(0.0, min(1.0, (99.4708025861 * math.log(temp) - 161.1195681661) / 255.0))
        b = 1.0 if temp >= 66.0 else max(
            0.0, min(1.0, (138.5177312231 * math.log(temp - 10.0) - 305.0447927307) / 255.0)
        )
    else:
        r = max(0.0, min(1.0, (329.698727446 * ((temp - 60.0) ** -0.1332047592)) / 255.0))
        g = max(0.0, min(1.0, (288.1221695283 * ((temp - 60.0) ** -0.0755148492)) / 255.0))
        b = 1.0
    return (
        srgb_to_linear_channel(r),
        srgb_to_linear_channel(g),
        srgb_to_linear_channel(b),
    )


def configure_cycles_gpu(scene: bpy.types.Scene) -> str:
    """Configure Cycles render settings, OpenImageDenoise, and GPU acceleration (OPTIX -> CUDA -> CPU)."""
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True

    denoiser_ids = [
        item.identifier for item in scene.cycles.bl_rna.properties["denoiser"].enum_items
    ]
    if "OPENIMAGEDENOISE" in denoiser_ids:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"

    # Configure Color Management: AgX (or Filmic fallback) + Medium High Contrast
    vt_ids = [
        item.identifier for item in scene.view_settings.bl_rna.properties["view_transform"].enum_items
    ]
    if "AgX" in vt_ids:
        scene.view_settings.view_transform = "AgX"
    elif "Filmic" in vt_ids:
        scene.view_settings.view_transform = "Filmic"

    for look_candidate in (
        "Medium High Contrast",
        "AgX - Medium High Contrast",
        "Filmic - Medium High Contrast",
    ):
        try:
            scene.view_settings.look = look_candidate
            break
        except TypeError:
            continue

    scene.view_settings.exposure = 0.0

    # Auto-detect GPU backend: OPTIX -> CUDA -> CPU
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            if hasattr(prefs, "refresh_devices"):
                prefs.refresh_devices()
            elif hasattr(prefs, "get_devices"):
                prefs.get_devices()

            gpu_devices = [d for d in prefs.devices if d.type == backend]
            if gpu_devices:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = "GPU"
                names = ", ".join(d.name for d in gpu_devices)
                return f"{backend} ({names})"
        except Exception:
            continue

    scene.cycles.device = "CPU"
    return "CPU"


def clear_scene() -> None:
    """Remove all existing objects, meshes, materials, lights, and cameras."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for block_collection in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for block in list(block_collection):
            if block.users == 0:
                block_collection.remove(block)


def build_world_environment(scene: bpy.types.Scene) -> None:
    """Create soft neutral studio world background (#F4F5F7, strength 0.45)."""
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    bg = nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_to_linear_rgba("#F4F5F7")
        bg.inputs["Strength"].default_value = 0.45


def create_floor_material() -> bpy.types.Material:
    """Create matte seamless light-grey studio floor material (#EEF0F3)."""
    mat = bpy.data.materials.new(name="StudioFloorMat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear_rgba("#EEF0F3")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    return mat


def create_matte_pla_material() -> bpy.types.Material:
    """Create dark matte tactical charcoal PLA shader (#2F353B) with ShaderNodeBevel."""
    mat = bpy.data.materials.new(name="MatteCharcoalPLA")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear_rgba("#2F353B")
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.42

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
        bsdf.inputs["Coat Roughness"].default_value = 0.32
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = 0.08
        bsdf.inputs["Clearcoat Roughness"].default_value = 0.32

    bevel_node = nodes.new(type="ShaderNodeBevel")
    bevel_node.samples = 4
    bevel_node.inputs["Radius"].default_value = 0.08
    links.new(bevel_node.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def add_area_light(
    name: str,
    location: Vector,
    target: Vector,
    size: float,
    energy: float,
    kelvin: float,
) -> bpy.types.Object:
    """Create an Area light aimed cleanly at `target`."""
    light_data = bpy.data.lights.new(name=name, type="AREA")
    light_data.shape = "RECTANGLE"
    light_data.size = size
    light_data.size_y = size * 0.85
    light_data.energy = energy
    light_data.color = kelvin_to_linear_rgb(kelvin)

    light_obj = bpy.data.objects.new(name=name, object_data=light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.location = location

    direction = target - location
    light_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light_obj


def import_stl_object(stl_path: Path) -> bpy.types.Object:
    """Import an STL mesh using Blender 4+/5+ wm.stl_import (or legacy fallback)."""
    before = set(bpy.data.objects)
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(stl_path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(stl_path))

    imported = [obj for obj in bpy.data.objects if obj not in before and obj.type == "MESH"]
    if not imported:
        raise RuntimeError(f"No mesh imported from {stl_path}")

    bpy.ops.object.select_all(action="DESELECT")
    for obj in imported:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = imported[0]
    if len(imported) > 1:
        bpy.ops.object.join()

    obj = bpy.context.view_layer.objects.active
    return obj


def orient_and_snap_to_floor(obj: bpy.types.Object, is_underside: bool) -> tuple[Vector, Vector]:
    """Flip 180 deg around X if underside, center X/Y at 0, and snap lowest Z to 0.0."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    if is_underside:
        obj.rotation_euler = Euler((math.pi, 0.0, 0.0), "XYZ")
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Compute exact mesh bounds in world space
    mw = obj.matrix_world
    verts_world = [mw @ v.co for v in obj.data.vertices]
    xs = [v.x for v in verts_world]
    ys = [v.y for v in verts_world]
    zs = [v.z for v in verts_world]

    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    zmin = min(zs)

    obj.location += Vector((-cx, -cy, -zmin))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Apply crisp 30-degree auto-smooth so curved cylinders are silky-smooth while CAD edges stay sharp
    if hasattr(bpy.ops.object, "shade_auto_smooth"):
        try:
            bpy.ops.object.shade_auto_smooth(angle=math.radians(30.0))
        except TypeError:
            bpy.ops.object.shade_auto_smooth(use_auto_smooth=True, angle=math.radians(30.0))
    else:
        bpy.ops.object.shade_smooth()

    verts_final = [v.co for v in obj.data.vertices]
    bmin = Vector((
        min(v.x for v in verts_final),
        min(v.y for v in verts_final),
        min(v.z for v in verts_final),
    ))
    bmax = Vector((
        max(v.x for v in verts_final),
        max(v.y for v in verts_final),
        max(v.z for v in verts_final),
    ))
    return bmin, bmax


def setup_camera_and_lighting(
    obj: bpy.types.Object,
    bmin: Vector,
    bmax: Vector,
) -> bpy.types.Object:
    """Position 50mm 3/4 camera (azimuth 35 deg, elevation 32 deg) for exact ~70% frame fill + 3-point lights."""
    az = math.radians(AZIMUTH_DEG)
    el = math.radians(ELEVATION_DEG)

    # Camera looks from (+X, -Y, +Z) toward origin so front (-Y) nameplates read cleanly left-to-right
    cam_back_dir = Vector((
        math.sin(az) * math.cos(el),
        -math.cos(az) * math.cos(el),
        math.sin(el),
    )).normalized()

    cam_forward = -cam_back_dir
    cam_right = Vector((math.cos(az), math.sin(az), 0.0)).normalized()
    cam_up = cam_right.cross(cam_forward).normalized()

    # Sample mesh vertices to center optical framing accurately
    verts = obj.data.vertices
    step = max(1, len(verts) // 4000)
    sampled = [verts[i].co for i in range(0, len(verts), step)]
    # Always include exact bounding box corners too
    for bx in (bmin.x, bmax.x):
        for by in (bmin.y, bmax.y):
            for bz in (bmin.z, bmax.z):
                sampled.append(Vector((bx, by, bz)))

    # Initial target at bbox center; shift in camera plane so 2D screen bounds are symmetric
    target = 0.5 * (bmin + bmax)
    us_init = [(p - target).dot(cam_right) for p in sampled]
    ws_init = [(p - target).dot(cam_up) for p in sampled]
    u_mid = 0.5 * (min(us_init) + max(us_init))
    w_mid = 0.5 * (min(ws_init) + max(ws_init))
    target = target + cam_right * u_mid + cam_up * w_mid

    tan_half_x = (SENSOR_WIDTH_MM * 0.5) / LENS_MM
    tan_half_y = tan_half_x * (RES_Y / RES_X)

    req_dist = 10.0
    for p in sampled:
        rel = p - target
        u = abs(rel.dot(cam_right))
        w = abs(rel.dot(cam_up))
        f = rel.dot(cam_forward)
        dx = (u / (FRAME_FILL * tan_half_x)) - f
        dy = (w / (FRAME_FILL * tan_half_y)) - f
        req_dist = max(req_dist, dx, dy)

    cam_loc = target + cam_back_dir * req_dist

    cam_data = bpy.data.cameras.new(name="StudioCam")
    cam_data.type = "PERSP"
    cam_data.lens = LENS_MM
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = SENSOR_WIDTH_MM
    cam_data.clip_start = max(0.1, req_dist * 0.02)
    cam_data.clip_end = req_dist * 40.0

    cam_obj = bpy.data.objects.new(name="StudioCam", object_data=cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = cam_forward.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    # Scale 3-point studio lighting with camera distance `req_dist` (constant lux across all model sizes!)
    R = req_dist
    light_target = Vector((0.0, 0.0, (bmax.z - bmin.z) * 0.35))

    # 1. Key Light: Front-left-top soft Area light (5500K)
    key_dist = R * 1.15
    key_loc = light_target + Vector((-0.62 * key_dist, -0.58 * key_dist, 0.78 * key_dist))
    key_power = 2.65 * (key_dist ** 2)
    add_area_light("KeyLight", key_loc, light_target, size=R * 0.72, energy=key_power, kelvin=5500.0)

    # 2. Fill Light: Front-right softer Area light (6500K, ~40% power)
    fill_dist = R * 1.25
    fill_loc = light_target + Vector((0.75 * fill_dist, -0.48 * fill_dist, 0.48 * fill_dist))
    fill_power = key_power * 0.40
    add_area_light("FillLight", fill_loc, light_target, size=R * 0.95, energy=fill_power, kelvin=6500.0)

    # 3. Rim Light: Back-top crisp Area light to catch bevels, lipped rims & nameplate text
    rim_dist = R * 1.05
    rim_loc = light_target + Vector((0.18 * rim_dist, 0.76 * rim_dist, 0.74 * rim_dist))
    rim_power = key_power * 0.72
    add_area_light("RimLight", rim_loc, light_target, size=R * 0.50, energy=rim_power, kelvin=6000.0)

    return cam_obj


def add_studio_floor(floor_mat: bpy.types.Material, scale_radius: float) -> bpy.types.Object:
    """Create a large seamless matte studio floor plane at Z = 0."""
    bpy.ops.mesh.primitive_plane_add(size=scale_radius * 30.0, location=(0.0, 0.0, 0.0))
    floor_obj = bpy.context.active_object
    floor_obj.name = "StudioFloor"
    floor_obj.data.materials.append(floor_mat)
    return floor_obj


def main() -> int:
    t_start = time.perf_counter()
    scene = bpy.context.scene

    clear_scene()
    device_info = configure_cycles_gpu(scene)
    build_world_environment(scene)
    floor_mat = create_floor_material()
    pla_mat = create_matte_pla_material()

    stl_files = sorted(EXAMPLES_DIR.glob("*/stls/*.stl"))
    if not stl_files:
        raise RuntimeError(f"No .stl files found in {EXAMPLES_DIR}/*/stls/")

    print(f"\n[BLENDER STUDIO] Engine: CYCLES | Device: {device_info} | Found {len(stl_files)} STLs")

    rendered_paths: list[Path] = []
    for idx, stl_path in enumerate(stl_files, start=1):
        t0 = time.perf_counter()

        # Remove previous iteration's mesh, floor, lights, and camera while keeping materials & world
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for block_col in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
            for b in list(block_col):
                if b.users == 0:
                    block_col.remove(b)

        is_underside = "underside" in stl_path.stem.lower()
        model_obj = import_stl_object(stl_path)
        bmin, bmax = orient_and_snap_to_floor(model_obj, is_underside=is_underside)
        model_obj.data.materials.clear()
        model_obj.data.materials.append(pla_mat)

        cam_obj = setup_camera_and_lighting(model_obj, bmin, bmax)
        add_studio_floor(floor_mat, scale_radius=max(100.0, cam_obj.location.length))

        img_dir = stl_path.parent.parent / "images"
        img_dir.mkdir(parents=True, exist_ok=True)
        out_png = img_dir / f"{stl_path.stem}.png"

        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

        dt = time.perf_counter() - t0
        print(
            f"  [{idx:02d}/{len(stl_files):02d}] Rendered {out_png.relative_to(SUITE_DIR)} "
            f"({'UNDERSIDE 180-deg flip' if is_underside else 'TOP 3/4'}) in {dt:.2f}s"
        )
        rendered_paths.append(out_png)

    total_dt = time.perf_counter() - t_start
    print(f"\n[BLENDER STUDIO DONE] Rendered {len(rendered_paths)} studio PNGs in {total_dt:.2f}s total.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
