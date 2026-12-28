#!/usr/bin/env python3
"""
CONCROWN-1 (R6) — 13-Inch Locked-Truss Tripod Exhaustive QA, 3MF & Cycles Auditor
=================================================================================
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.mechanisms import apply_mat4, write_binary_stl
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root, find_workspace_root

from build_concrown_wig_stand import (
    ConCrownSpec,
    compute_base_truss_kinematics,
    export_all_print_stls,
    make_pose_transforms,
)


def _load_font(size: int = 18):
    for fp in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


def audit_print_part(name: str, m: mf.Manifold) -> Dict[str, Any]:
    tm = _manifold_to_trimesh(m)
    bb = m.bounding_box()
    ext = [float(bb[3] - bb[0]), float(bb[4] - bb[1]), float(bb[5] - bb[2])]
    st = m.status()
    n_isl = len(m.decompose())

    edges = tm.edges_sorted
    _, counts = np.unique(edges, axis=0, return_counts=True)
    open_edges = int(np.sum(counts == 1))
    nonmanifold_edges = int(np.sum(counts > 2))

    v_z = tm.vertices[tm.faces, 2]
    fn = tm.face_normals
    areas = tm.area_faces
    bed_mask = (np.max(v_z, axis=1) <= 0.20) & (fn[:, 2] < -0.95)
    z0_area = float(np.sum(areas[bed_mask]))

    base_verts = tm.vertices[tm.vertices[:, 2] <= 0.30]
    min_base = float(min(np.ptp(base_verts[:, 0]), np.ptp(base_verts[:, 1]))) if len(base_verts) >= 3 else 0.0
    h_over_base = float(ext[2] / min_base) if min_base > 0.5 else 999.0

    non_bed = ~bed_mask & (np.mean(v_z, axis=1) > 0.30)
    nz = fn[non_bed, 2]
    ar = areas[non_bed]
    total_area = float(np.sum(areas)) + 1e-9

    ov47_area = float(np.sum(ar[nz < -math.sin(math.radians(47.0))]))
    ov52_area = float(np.sum(ar[nz < -math.sin(math.radians(52.0))]))
    ov60_area = float(np.sum(ar[nz < -math.sin(math.radians(60.0))]))

    watertight = bool(st == mf.Error.NoError and open_edges == 0 and nonmanifold_edges == 0)
    ov52_pct = 100.0 * ov52_area / total_area
    ok = (
        watertight
        and n_isl == 1
        and float(bb[2]) <= 0.15
        and z0_area >= 25.0
        and (ext[2] <= 12.0 or h_over_base <= 4.5)
        and ov52_pct <= 9.0
    )

    vol_cm3 = float(m.volume()) / 1000.0
    return {
        "name": name,
        "PASS": bool(ok),
        "watertight": watertight,
        "islands": int(n_isl),
        "extents_mm": [round(x, 2) for x in ext],
        "min_z_mm": round(float(bb[2]), 3),
        "z0_area_mm2": round(z0_area, 1),
        "h_over_base": round(h_over_base, 2),
        "overhang_gt47_pct": round(100.0 * ov47_area / total_area, 2),
        "overhang_gt52_pct": round(ov52_pct, 2),
        "overhang_gt60_mm2": round(ov60_area, 1),
        "vol_cm3": round(vol_cm3, 2),
        "est_pla_g": round(vol_cm3 * 0.72, 2),
    }


def _aabb_overlap(bb1, bb2, eps: float = 0.02) -> bool:
    return not (
        bb1[3] <= bb2[0] + eps or bb2[3] <= bb1[0] + eps
        or bb1[4] <= bb2[1] + eps or bb2[4] <= bb1[1] + eps
        or bb1[5] <= bb2[2] + eps or bb2[5] <= bb1[2] + eps
    )


def audit_kinematic_poses(s: ConCrownSpec, parts_asm: Dict[str, mf.Manifold]) -> Dict[str, Any]:
    poses_to_check = ["FOLDED_BATON", "MID_TRANSITION", "DEPLOYED_COMPACT", "DEPLOYED_TALL"]
    pose_reports: Dict[str, Any] = {}
    total_clashes = 0
    max_clash_mm3 = 0.0

    for pname in poses_to_check:
        tmap = make_pose_transforms(s, pname)
        posed: Dict[str, mf.Manifold] = {}
        bbs: Dict[str, Any] = {}
        all_min = np.array([1e9, 1e9, 1e9])
        all_max = np.array([-1e9, -1e9, -1e9])

        for nm, m in parts_asm.items():
            pm = apply_mat4(m, tmap[nm])
            posed[nm] = pm
            bb = pm.bounding_box()
            bbs[nm] = bb
            all_min = np.minimum(all_min, [bb[0], bb[1], bb[2]])
            all_max = np.maximum(all_max, [bb[3], bb[4], bb[5]])

        names = list(posed.keys())
        clashes = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                na, nb = names[i], names[j]
                if not _aabb_overlap(bbs[na], bbs[nb]):
                    continue
                inter = posed[na] ^ posed[nb]
                vol = float(inter.volume())
                if vol > 0.05:
                    clashes.append({"a": na, "b": nb, "vol_mm3": round(vol, 3)})
                    max_clash_mm3 = max(max_clash_mm3, vol)

        max_r = 0.0
        for pm in posed.values():
            verts = np.asarray(pm.to_mesh().vert_properties[:, :3], dtype=np.float64)
            max_r = max(max_r, float(np.max(np.hypot(verts[:, 0], verts[:, 1]))))

        rib_r_max = 0.0
        for k in range(1, 7):
            verts = np.asarray(posed[f"05_Crown_Rib_{k}"].to_mesh().vert_properties[:, :3], dtype=np.float64)
            rib_r_max = max(rib_r_max, float(np.max(np.hypot(verts[:, 0], verts[:, 1]))))

        foot_zmin = min(float(bbs[f"08_Tripod_Leg_{k}"][2]) for k in (1, 2, 3))
        dish_zmin = float(bbs["09_Base_Stash_Dish"][2])

        total_clashes += len(clashes)
        pose_reports[pname] = {
            "clash_count": len(clashes),
            "clashes": clashes,
            "total_height_mm": round(float(all_max[2] - all_min[2]), 2),
            "z_min_mm": round(float(all_min[2]), 2),
            "z_max_mm": round(float(all_max[2]), 2),
            "overall_od_mm": round(2.0 * max_r, 2),
            "crown_dome_od_mm": round(2.0 * rib_r_max, 2),
            "tripod_foot_zmin_mm": round(foot_zmin, 3),
            "stash_dish_zmin_mm": round(dish_zmin, 3),
        }

    return {
        "PASS": bool(total_clashes == 0),
        "total_clashes": int(total_clashes),
        "max_clash_mm3": round(max_clash_mm3, 4),
        "poses": pose_reports,
    }


def _verify_plate_no_overlaps(plate_name: str, objs, stl_extents: Dict[str, Tuple[float, float]]):
    boxes = []
    for stl_p, nm, x, y, *_ in objs:
        dx, dy = stl_extents[stl_p.stem]
        x0, x1 = x - 0.5 * dx, x + 0.5 * dx
        y0, y1 = y - 0.5 * dy, y + 0.5 * dy
        if x0 < 5.0 or x1 > 251.0 or y0 < 5.0 or y1 > 251.0:
            raise RuntimeError(f"[{plate_name}] {nm} out of 256mm bed margin: X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]")
        for onm, ox0, ox1, oy0, oy1 in boxes:
            if not (x1 + 2.0 < ox0 or ox1 + 2.0 < x0 or y1 + 2.0 < oy0 or oy1 + 2.0 < y0):
                raise RuntimeError(
                    f"[{plate_name}] Overlap/tight gap between {nm} ([{x0:.1f},{x1:.1f}]x[{y0:.1f},{y1:.1f}]) "
                    f"and {onm} ([{ox0:.1f},{ox1:.1f}]x[{oy0:.1f},{oy1:.1f}])"
                )
        boxes.append((nm, x0, x1, y0, y1))


def pack_bambu_3mf(s: ConCrownSpec, parts_print: Dict[str, mf.Manifold], stl_paths: Dict[str, Path], out_dir: Path) -> Tuple[Path, Path, Any]:
    tmf_path = out_dir / f"CONCROWN1_Portable_Wig_Stand_{s.round_tag}_Bambu_P2S.3mf"
    zero_sup = dict(pack_3mf.PLATE_PRESETS["zero_support"])
    zero_sup["wall_loops"] = "4"
    zero_sup["sparse_infill_density"] = "20%"
    zero_sup["sparse_infill_pattern"] = "gyroid"

    extents = {nm: (float(m.bounding_box()[3] - m.bounding_box()[0]), float(m.bounding_box()[4] - m.bounding_box()[1])) for nm, m in parts_print.items()}

    # --- Plate 1: Structural Matte Charcoal (`#2B3038`) — 37 Clickable Objects ---
    # 01_Outer_Column_Base (60x64), 09_Base_Stash_Dish (48x48), 04_Crown_Apex_Hub (49x49),
    # 02_Upper_Mast (29x232 along Y at right edge!), 6x Crown Ribs (20x81), + all 28 Pins cleanly arrayed!
    p1_objs = [
        (stl_paths["01_Outer_Column_Base"], "01_Outer_Column_Base", 46.0, 50.0, zero_sup, 1, "#2B3038"),
        (stl_paths["09_Base_Stash_Dish"], "09_Base_Stash_Dish", 114.0, 46.0, zero_sup, 1, "#2B3038"),
        (stl_paths["04_Crown_Apex_Hub"], "04_Crown_Apex_Hub", 174.0, 46.0, zero_sup, 1, "#2B3038"),
        (stl_paths["02_Upper_Mast"], "02_Upper_Mast", 228.0, 128.0, zero_sup, 1, "#2B3038"),
    ]
    for k in range(6):
        p1_objs.append((stl_paths["05_Crown_Rib"], f"05_Crown_Rib_{k + 1}", 24.0 + 30.0 * k, 134.0, zero_sup, 1, "#2B3038"))

    # All 28 Captive Snap-Lock Pins neatly arrayed in 4 rows at Y = 192..242 (X = 16..202):
    for k in range(3):
        p1_objs.append((stl_paths["11A_Pin_Base_Hub_M48"], f"11A_Pin_Base_Hub_{k + 1}", 24.0 + 34.0 * k, 194.0, zero_sup, 1, "#2B3038"))
    for k in range(6):
        p1_objs.append((stl_paths["11B_Pin_Base_Truss_M48"], f"11B_Pin_Base_Truss_{k + 1}", 22.0 + 28.0 * k, 208.0, zero_sup, 1, "#2B3038"))
    for k in range(7):
        p1_objs.append((stl_paths["12A_Pin_Crown_Hub_M40"], f"12A_Pin_Crown_Hub_{k + 1}", 22.0 + 28.0 * k, 222.0, zero_sup, 1, "#2B3038"))
    for k in range(9):
        p1_objs.append((stl_paths["12B_Pin_Crown_Link_M40"], f"12B_Pin_Crown_Link_{k + 1}", 18.0 + 22.0 * k, 236.0, zero_sup, 1, "#2B3038"))
    for k in range(3):
        p1_objs.append((stl_paths["12B_Pin_Crown_Link_M40"], f"12B_Pin_Crown_Link_{k + 10}", 134.0 + 22.0 * k, 194.0, zero_sup, 1, "#2B3038"))

    # --- Plate 2: Ember Accent Locking Tripod Truss, 13" Legs, Struts & Collars (`#D96B27`) — 17 Clickable Objects ---
    p2_objs = [
        # 3x Long 13-inch Tripod Legs (`~16 x 149 mm`) on left!
        (stl_paths["08_Tripod_Leg"], "08_Tripod_Leg_1", 24.0, 92.0, zero_sup, 2, "#D96B27"),
        (stl_paths["08_Tripod_Leg"], "08_Tripod_Leg_2", 52.0, 92.0, zero_sup, 2, "#D96B27"),
        (stl_paths["08_Tripod_Leg"], "08_Tripod_Leg_3", 80.0, 92.0, zero_sup, 2, "#D96B27"),
        # 3x Beefy Base Truss Struts (`~10 x 90 mm`) right beside legs!
        (stl_paths["08B_Base_Leg_Strut"], "08B_Base_Leg_Strut_1", 108.0, 64.0, zero_sup, 2, "#D96B27"),
        (stl_paths["08B_Base_Leg_Strut"], "08B_Base_Leg_Strut_2", 128.0, 64.0, zero_sup, 2, "#D96B27"),
        (stl_paths["08B_Base_Leg_Strut"], "08B_Base_Leg_Strut_3", 148.0, 64.0, zero_sup, 2, "#D96B27"),
        # Big Base Spider & Lock Ring (`Ø67 mm`) on upper-right!
        (stl_paths["01C_Base_Spider"], "01C_Base_Spider", 206.0, 52.0, zero_sup, 2, "#D96B27"),
        (stl_paths["01D_Base_Lock_Ring"], "01D_Base_Lock_Ring", 206.0, 128.0, zero_sup, 2, "#D96B27"),
        # 3x Upper Collars (`Ø50`, `Ø46.4`, `Ø46.4`) neatly across mid/top!
        (stl_paths["01B_Outer_Retainer_Cap"], "01B_Outer_Retainer_Cap", 136.0, 152.0, zero_sup, 2, "#D96B27"),
        (stl_paths["06_Umbrella_Runner"], "06_Umbrella_Runner", 206.0, 198.0, zero_sup, 2, "#D96B27"),
        (stl_paths["07_Crown_Lock_Ring"], "07_Crown_Lock_Ring", 144.0, 212.0, zero_sup, 2, "#D96B27"),
    ]
    # 6x Crown Stretcher Struts (`~14 x 38 mm`) neatly along top-left (`Y = 216`)
    for k in range(6):
        p2_objs.append((stl_paths["10_Stretcher_Strut"], f"10_Stretcher_Strut_{k + 1}", 18.0 + 18.0 * k, 216.0, zero_sup, 2, "#D96B27"))

    _verify_plate_no_overlaps("Plate 1", p1_objs, extents)
    _verify_plate_no_overlaps("Plate 2", p2_objs, extents)

    plates = [
        (f"Plate 1 - Charcoal Mast, Base Hub, Stash Dish, Ribs & Pins ({len(p1_objs)} Parts)", "#2B3038", 1, p1_objs),
        (f"Plate 2 - Ember Accent 13in Locked Tripod Truss & Collars ({len(p2_objs)} Parts)", "#D96B27", 2, p2_objs),
    ]
    filaments = ["#2B3038", "#D96B27"]

    pack_3mf.pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=tmf_path,
        title=f"CONCROWN-1 Portable Comic-Con Folding Wig Stand ({s.round_tag})",
        run_audit=False,
    )

    with acquire_blender_gpu_lock():
        audit_res = plate_audit.audit_3mf(tmf_path, out_dir=out_dir)

    audit_jpg = out_dir / f"{tmf_path.stem}_PlateAudit_3D.jpg"
    return tmf_path, audit_jpg, audit_res


# ==============================================================================
# 4. GPU-LOCKED BLENDER 5.2 CYCLES OPTIX 6-PANEL STUDIO ENGINEERING RENDERER
# ==============================================================================
BLENDER_SCRIPT = r'''
import json, math, sys
import bpy
from mathutils import Vector

cfg_path = sys.argv[sys.argv.index("--") + 1]
with open(cfg_path, "r", encoding="utf-8") as f:
    cfg = json.load(f)

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
    sc.cycles.device = "GPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    return sc

def make_mat(name, rgba, metallic=0.0, roughness=0.45, coat=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if alpha < 0.99 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    return m

def build_mats():
    return {
        "charcoal": make_mat("Charcoal", (0.065, 0.072, 0.086, 1.0), metallic=0.10, roughness=0.38, coat=0.10),
        "accent":   make_mat("EmberCopper", (0.72, 0.24, 0.045, 1.0), metallic=0.18, roughness=0.32, coat=0.15),
        "slate":    make_mat("SlateAlloy", (0.20, 0.24, 0.30, 1.0), metallic=0.22, roughness=0.34, coat=0.10),
        "ghost":    make_mat("GhostHead", (0.48, 0.74, 0.96, 1.0), metallic=0.0, roughness=0.14, coat=0.4, alpha=0.34),
        "floor":    make_mat("Floor", (0.86, 0.88, 0.91, 1.0), metallic=0.0, roughness=0.72),
    }

def setup_lighting(sc, bg=(0.93, 0.94, 0.96, 1.0), add_floor=True, floor_z=0.0):
    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    bg_node.inputs[0].default_value = bg
    bg_node.inputs[1].default_value = 0.72

    def add_area(nm, loc, rot_deg, energy, sx, sy, col=(1,1,1)):
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = energy
        ld.size = sx
        ld.size_y = sy
        ld.shape = "RECTANGLE"
        ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = [math.radians(a) for a in rot_deg]

    add_area("Key",  (450, -520, 560), (48, 0, 38), 115000, 420, 420, (1.0, 0.98, 0.95))
    add_area("Fill", (-520, -340, 340), (62, 0, -52), 48000, 520, 360, (0.90, 0.95, 1.0))
    add_area("Rim",  (80, 560, 440), (125, 0, 12), 68000, 460, 260, (1.0, 0.95, 0.90))

    if add_floor:
        bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, floor_z))
        fl = bpy.context.active_object
        fl.data.materials.append(build_mats()["floor"])

def import_stl(path, mat, loc=(0,0,0), rot_deg=(0,0,0), scale=1.0):
    bpy.ops.wm.stl_import(filepath=path)
    ob = bpy.context.active_object
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot_deg]
    ob.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob

def aim_camera(sc, objs, azim_deg, elev_deg, fov_deg=34.0, zoom=1.18, center_override=None, span_override=None):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for ob in objs:
        for corner in ob.bound_box:
            wc = ob.matrix_world @ Vector(corner)
            mn.x = min(mn.x, wc.x); mn.y = min(mn.y, wc.y); mn.z = min(mn.z, wc.z)
            mx.x = max(mx.x, wc.x); mx.y = max(mx.y, wc.y); mx.z = max(mx.z, wc.z)
    center = Vector(center_override) if center_override is not None else 0.5 * (mn + mx)
    span = float(span_override) if span_override is not None else max((mx - mn).length, 40.0)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens_unit = "FOV"
    cam_d.angle = math.radians(fov_deg)
    cam_d.clip_start = 1.0
    cam_d.clip_end = 10000.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    dist = (0.5 * span / math.tan(0.5 * math.radians(fov_deg))) * zoom
    pos = center + Vector((
        dist * math.cos(el) * math.sin(az),
        -dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cam.location = pos
    direction = center - pos
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

for panel in cfg["panels"]:
    sc = reset_scene()
    sc.render.resolution_x = cfg["panel_w"]
    sc.render.resolution_y = cfg["panel_h"]
    sc.render.image_settings.file_format = "PNG"
    mats = build_mats()
    setup_lighting(
        sc,
        bg=tuple(panel.get("bg", [0.93, 0.94, 0.96, 1.0])),
        add_floor=panel.get("floor", True),
        floor_z=panel.get("floor_z", 0.0),
    )
    objs = []
    for item in panel["items"]:
        ob = import_stl(
            item["stl"],
            mats[item["mat"]],
            loc=tuple(item.get("loc", [0, 0, 0])),
            rot_deg=tuple(item.get("rot", [0, 0, 0])),
            scale=item.get("scale", 1.0),
        )
        if item.get("focus", True):
            objs.append(ob)
    aim_camera(
        sc, objs,
        azim_deg=panel["azim"],
        elev_deg=panel["elev"],
        fov_deg=panel.get("fov", 32.0),
        zoom=panel.get("zoom", 1.12),
        center_override=panel.get("center"),
        span_override=panel.get("span"),
    )
    sc.render.filepath = panel["out"]
    bpy.ops.render.render(write_still=True)
'''


def _part_mat_key(name: str) -> str:
    if name.startswith(("01B_", "01C_", "01D_", "06_", "07_", "08_", "08B_", "10_")):
        return "accent"
    if name.startswith(("02_",)):
        return "slate"
    return "charcoal"


def render_studio_sheet(s: ConCrownSpec, parts_asm: Dict[str, mf.Manifold], out_dir: Path) -> Path:
    blender = find_blender_exe()
    mannequin_stl = find_workspace_root() / "assets" / "mannequins" / "Adult_Cosplay_Head_Mannequin_mm.stl"

    with tempfile.TemporaryDirectory(prefix="concrown_cycles_") as td:
        tdir = Path(td)

        def dump_pose(pose: str, prefix: str) -> List[Dict[str, Any]]:
            tmap = make_pose_transforms(s, pose)
            items = []
            for nm, m in parts_asm.items():
                pm = apply_mat4(m, tmap[nm])
                sp = tdir / f"{prefix}_{nm}.stl"
                write_binary_stl(pm, sp)
                items.append({"stl": str(sp), "mat": _part_mat_key(nm), "name": nm})
            return items

        items_folded = dump_pose("FOLDED_BATON", "fold")
        items_compact = dump_pose("DEPLOYED_COMPACT", "comp")
        items_tall = dump_pose("DEPLOYED_TALL", "tall")
        items_exploded = dump_pose("EXPLODED", "expl")

        p2_items = []
        for it in items_compact:
            p2_items.append({"stl": it["stl"], "mat": it["mat"], "loc": [-178.0, 0.0, 0.0]})
        for it in items_tall:
            p2_items.append({"stl": it["stl"], "mat": it["mat"], "loc": [178.0, 0.0, 0.0]})

        p3_items = list(items_tall)
        if mannequin_stl.is_file():
            p3_items.append({
                "stl": str(mannequin_stl),
                "mat": "ghost",
                "loc": [0.0, -86.0, 214.0],
                "rot": [0.0, 0.0, 0.0],
                "focus": True,
            })

        # Panel 4: Close-up of the 13-inch Triangulated Bayonet-Locked Tripod Truss + unscrewed Stash Dish beside it
        # showing BOTH open bobby-pin basin AND flipped underside `COSPLAY / DAD 3D` shield!
        dish_stl = next(it["stl"] for it in items_folded if it["name"] == "09_Base_Stash_Dish")
        p4_items = [dict(it) for it in items_compact if it["name"] != "09_Base_Stash_Dish"]
        # Open Stash Dish sitting on table right beside the front legs (bobby-pin bowl mode!)
        p4_items.append({"stl": dish_stl, "mat": "charcoal", "loc": [72.0, -86.0, 0.0], "rot": [0.0, 0.0, 0.0], "focus": True})
        # Second flipped Stash Dish tilted toward camera showing `COSPLAY / DAD 3D` Armorer's Shield!
        p4_items.append({"stl": dish_stl, "mat": "charcoal", "loc": [126.0, -68.0, 26.0], "rot": [-120.0, 0.0, -24.0], "focus": True})

        panels = [
            {
                "name": "p1_folded",
                "caption": "1. FOLDED BATON MODE (Ø72 × 286.5 mm — Backpack Bottle-Pocket Carry)",
                "out": str(tdir / "p1.png"),
                "items": items_folded,
                "azim": -30.0, "elev": 14.0, "zoom": 1.32, "floor": True, "floor_z": 0.0,
            },
            {
                "name": "p2_duo",
                "caption": "2. TWO-STAGE DEPLOYED DUO: Compact (357 mm) & Tall (417 mm) | Ø332 mm Stance",
                "out": str(tdir / "p2.png"),
                "items": p2_items,
                "azim": -24.0, "elev": 18.0, "zoom": 1.12, "floor": True, "floor_z": 0.0,
            },
            {
                "name": "p3_wig_fit",
                "caption": "3. ADULT HEAD ERGONOMICS CHECK (Ø162 mm Open Crown over 13-Inch Locked Base)",
                "out": str(tdir / "p3.png"),
                "items": p3_items,
                "azim": -38.0, "elev": 14.0, "zoom": 1.16, "floor": True, "floor_z": 0.0,
            },
            {
                "name": "p4_base_truss",
                "caption": "4. 13-INCH LOCK-DOWN TRIPOD TRUSS + SCREW-OFF BOBBY-PIN STASH DISH & MARK",
                "out": str(tdir / "p4.png"),
                "items": p4_items,
                "azim": -22.0, "elev": 22.0, "zoom": 1.06, "floor": True, "floor_z": 0.0,
                "center": [24.0, -18.0, 38.0], "span": 285.0,
            },
            {
                "name": "p5_crown_mech",
                "caption": "5. UMBRELLA CROWN 4-BAR LINKAGE & BAYONET TWIST-LOCK COLLAR MACRO",
                "out": str(tdir / "p5.png"),
                "items": items_tall,
                "azim": -32.0, "elev": -10.0, "zoom": 1.10, "floor": False,
                "center": [0.0, 0.0, 382.0], "span": 185.0,
            },
            {
                "name": "p6_exploded",
                "caption": "6. ZERO-HARDWARE DUAL-UMBRELLA CAPTIVE ASSEMBLY (2-Section Rigid Mast)",
                "out": str(tdir / "p6.png"),
                "items": items_exploded,
                "azim": -28.0, "elev": 16.0, "zoom": 1.36, "floor": False,
            },
        ]

        cfg_p = tdir / "render_cfg.json"
        cfg_p.write_text(json.dumps({"panel_w": 960, "panel_h": 720, "panels": panels}), encoding="utf-8")
        sc_p = tdir / "render_script.py"
        sc_p.write_text(BLENDER_SCRIPT, encoding="utf-8")

        with acquire_blender_gpu_lock():
            subprocess.run([str(blender), "--background", "--python", str(sc_p), "--", str(cfg_p)], check=True)

        cols, rows = 3, 2
        tw, th = 900, 675
        pad, cap_h, hdr_h = 18, 42, 64
        W = pad + cols * (tw + pad)
        H = hdr_h + rows * (th + cap_h + pad) + pad
        sheet = Image.new("RGB", (W, H), (16, 19, 26))
        draw = ImageDraw.Draw(sheet)
        f_hdr = _load_font(25)
        f_cap = _load_font(16)

        draw.rectangle([0, 0, W, hdr_h], fill=(24, 29, 40))
        draw.text(
            (22, 16),
            f"CONCROWN-1 ({s.round_tag}) — 13-Inch Locked-Truss Comic-Con Wig Stand  |  @CosplayDad3D",
            fill=(242, 246, 252),
            font=f_hdr,
        )

        for idx, p in enumerate(panels):
            r, c = divmod(idx, cols)
            x0 = pad + c * (tw + pad)
            y0 = hdr_h + r * (th + cap_h + pad)
            im = Image.open(p["out"]).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0, y0))
            draw.rectangle([x0, y0, x0 + tw, y0 + th + cap_h], outline=(72, 84, 106), width=2)
            draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(24, 28, 38))
            draw.text((x0 + 12, y0 + th + 10), p["caption"], fill=(235, 240, 248), font=f_cap)

        out_sheet = out_dir / f"CONCROWN1_{s.round_tag}_StudioAudit_6Panel.jpg"
        sheet.save(out_sheet, quality=93)
        return out_sheet


def run_full_audit(s: ConCrownSpec) -> Dict[str, Any]:
    drive = find_drive_root()
    out_dir = drive / "05_Concept_Vault_And_Lookbooks" / "Con_Wig_Stand_Lab" / s.round_tag
    stl_dir = out_dir / "STLs"

    print(f"=== CONCROWN-1 ({s.round_tag}) 13-INCH LOCKED-TRUSS FULL QA + 3MF + CYCLES ===")
    bk_f = compute_base_truss_kinematics(s, 0.0)
    bk_o = compute_base_truss_kinematics(s, s.leg_open_deg)
    print(f"  Base Truss: Folded z_spider={bk_f['z_spider']:.2f} | Deployed z_spider={bk_o['z_spider']:.2f} (strut angle={bk_o['strut_ang_deg']:.1f} deg)")

    parts_asm, parts_print, stl_paths = export_all_print_stls(s, stl_dir)

    print(f"\n[1/4] Hard Printability & Overhang Audit ({len(parts_print)} Unique Print STLs):")
    part_audits = []
    all_parts_pass = True
    for name, mp in parts_print.items():
        info = audit_print_part(name, mp)
        part_audits.append(info)
        all_parts_pass = all_parts_pass and info["PASS"]
        tag = "PASS" if info["PASS"] else "FAIL"
        print(
            f"  [{tag}] {name:24s} | WT={info['watertight']} isl={info['islands']} "
            f"| ext={info['extents_mm']} | Z0={info['z0_area_mm2']}mm2 H/B={info['h_over_base']} "
            f"| ov>47={info['overhang_gt47_pct']}% ov>52={info['overhang_gt52_pct']}% ov>60={info['overhang_gt60_mm2']}mm2"
        )

    print("\n[2/4] Multi-Pose 3D Boolean Kinematic Collision & Envelope Audit:")
    kin_audit = audit_kinematic_poses(s, parts_asm)
    print(f"  TOTAL CLASHES: {kin_audit['total_clashes']} (max={kin_audit['max_clash_mm3']} mm3) -> {'PASS' if kin_audit['PASS'] else 'FAIL'}")
    for pname, pdat in kin_audit["poses"].items():
        print(
            f"    Pose {pname:18s}: H={pdat['total_height_mm']:6.1f}mm | OD={pdat['overall_od_mm']:6.1f}mm "
            f"| DomeOD={pdat['crown_dome_od_mm']:5.1f}mm | FootZ={pdat['tripod_foot_zmin_mm']:5.2f}mm "
            f"| DishZ={pdat['stash_dish_zmin_mm']:5.2f}mm | clashes={pdat['clash_count']} {pdat['clashes'][:4]}"
        )

    print("\n[3/4] Packing Native 2-Plate Bambu .3mf + Mandatory 3D Build-Plate Audit:")
    tmf_path, plate_jpg, plate_res = pack_bambu_3mf(s, parts_print, stl_paths, out_dir)
    plate_fails = plate_res.get("failures", []) if isinstance(plate_res, dict) else ([] if plate_res == 0 else [str(plate_res)])
    print(f"  .3mf   -> {tmf_path}")
    print(f"  Plate  -> {plate_jpg} (exists={plate_jpg.is_file()}, failures={len(plate_fails)})")

    print("\n[4/4] GPU-Locked Blender 5.2 Cycles OPTIX 6-Panel Studio Render:")
    studio_jpg = render_studio_sheet(s, parts_asm, out_dir)
    print(f"  Studio -> {studio_jpg}")

    qty_map = {
        "01_Outer_Column_Base": 1, "01B_Outer_Retainer_Cap": 1,
        "01C_Base_Spider": 1, "01D_Base_Lock_Ring": 1, "09_Base_Stash_Dish": 1,
        "02_Upper_Mast": 1, "04_Crown_Apex_Hub": 1,
        "05_Crown_Rib": 6, "06_Umbrella_Runner": 1, "07_Crown_Lock_Ring": 1,
        "08_Tripod_Leg": 3, "08B_Base_Leg_Strut": 3, "10_Stretcher_Strut": 6,
        "11A_Pin_Base_Hub_M48": 3, "11B_Pin_Base_Truss_M48": 6,
        "12A_Pin_Crown_Hub_M40": 7, "12B_Pin_Crown_Link_M40": 12,
    }
    total_pla = sum(p["est_pla_g"] * qty_map.get(p["name"], 1) for p in part_audits)

    report = {
        "round": s.round_tag,
        "all_parts_pass": all_parts_pass,
        "kinematic_pass": kin_audit["PASS"],
        "plate_audit_pass": len(plate_fails) == 0,
        "overall_qa_pass": bool(all_parts_pass and kin_audit["PASS"] and len(plate_fails) == 0),
        "total_printed_pieces": sum(qty_map.values()),
        "total_est_pla_g": round(total_pla, 1),
        "part_audits": part_audits,
        "kinematic_audit": kin_audit,
        "plate_failures": plate_fails,
        "outputs": {
            "out_dir": str(out_dir),
            "tmf_path": str(tmf_path),
            "plate_audit_jpg": str(plate_jpg),
            "studio_audit_jpg": str(studio_jpg),
        },
    }
    rep_path = out_dir / f"CONCROWN1_{s.round_tag}_qa_report.json"
    rep_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved full QA report -> {rep_path}")
    print(f"OVERALL QA STATUS: {'ALL PASS' if report['overall_qa_pass'] else 'FAILURES PRESENT'} | Total PLA ~{report['total_est_pla_g']} g ({report['total_printed_pieces']} pieces)")
    return report


if __name__ == "__main__":
    run_full_audit(ConCrownSpec())
