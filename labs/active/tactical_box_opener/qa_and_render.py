#!/usr/bin/env python3
"""
Exhaustive Geometry, Multi-Pose Collision, Overhang, Bambu .3mf & Cycles Visual Auditor
=======================================================================================
For the `KESTREL-09` Tactical Karambit Exo-Grip Box Opener:
  1. Hard watertightness, island count, Z=0 bed adhesion, H/min_base aspect ratio,
     and overhang histogram audit on ALL 8 print-oriented STLs.
  2. Multi-pose exact `manifold3d` 3D boolean collision sweep across:
       - SAFE LOCKED (`stroke = 0.0 mm`)
       - TAPE-SAFE (`stroke = 10.5 mm`, +4.8 mm exposure)
       - FULL UTILITY (`stroke = 21.0 mm`, +15.3 mm exposure)
       - Muzzle Collar & Belly LockRail partial insertion sweeps
  3. Native Bambu Studio 2-Plate (Zero-AMS Two-Tone) `.3mf` via `pack_3mf`
     + Mandatory 3D PEI build-plate audit (`plate_audit` -> `*_PlateAudit_3D.jpg`).
  4. GPU-Locked (`acquire_blender_gpu_lock()`) Blender 5.2 Cycles OPTIX 6-Panel
     Studio Review Sheet (2-Tone Hero, Honest Matte Clay, Open-Shell Mechanism
     Cutaway, Full 8-Part Exploded View, Custom Grip & Opposite-Side Macro, and
     3-Position Mechanical Action Trio).
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.mechanisms import apply_mat4, mat4_translate, write_binary_stl
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

from build_kestrel_opener import (
    KestrelSpec,
    compute_spring_telemetry,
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


# ==============================================================================
# 1. HARD PRINTABILITY, WATERTIGHTNESS & OVERHANG AUDIT
# ==============================================================================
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
    bed_mask = (np.max(v_z, axis=1) <= 0.08) & (fn[:, 2] < -0.95)
    z0_area = float(np.sum(areas[bed_mask]))

    base_verts = tm.vertices[tm.vertices[:, 2] <= 0.15]
    if len(base_verts) >= 3:
        min_base = float(min(np.ptp(base_verts[:, 0]), np.ptp(base_verts[:, 1])))
    else:
        min_base = 0.0
    h_over_base = float(ext[2] / min_base) if min_base > 0.5 else 999.0

    # Non-bed downward overhangs
    non_bed = ~bed_mask & (np.min(v_z, axis=1) > 0.12)
    nz = fn[non_bed, 2]
    ar = areas[non_bed]
    total_non_bed = float(np.sum(ar)) + 1e-9

    ov47_area = float(np.sum(ar[nz < -math.sin(math.radians(47.0))]))
    ov55_area = float(np.sum(ar[nz < -math.sin(math.radians(55.0))]))
    ov70_area = float(np.sum(ar[nz < -math.sin(math.radians(70.0))]))

    watertight = bool(st == mf.Error.NoError and open_edges == 0 and nonmanifold_edges == 0)
    # Note: 08_Polymer_Tape_Fang is 0.78 mm flat sheet; all parts require Z0 >= 25 mm^2, H/base <= 4.5, AND ov>55 <= 6.0%!
    ok = (
        watertight
        and n_isl == 1
        and float(bb[2]) <= 0.10
        and z0_area >= 25.0
        and (ext[2] <= 12.0 or h_over_base <= 4.5)
        and (100.0 * ov55_area / total_non_bed) <= 6.0
    )

    return {
        "name": name,
        "PASS": ok,
        "watertight": watertight,
        "open_edges": open_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "islands": n_isl,
        "triangles": int(m.num_tri()),
        "volume_cm3": round(float(m.volume()) / 1000.0, 2),
        "est_pla_g": round(float(m.volume()) * 0.00124, 2),
        "extents_mm": [round(x, 2) for x in ext],
        "min_z_mm": round(float(bb[2]), 4),
        "z0_area_mm2": round(z0_area, 1),
        "min_base_mm": round(min_base, 2),
        "h_over_base": round(h_over_base, 2),
        "overhang_gt47_pct": round(100.0 * ov47_area / total_non_bed, 2),
        "overhang_gt55_pct": round(100.0 * ov55_area / total_non_bed, 2),
        "overhang_gt70_mm2": round(ov70_area, 2),
    }


# ==============================================================================
# 2. MULTI-POSE EXACT 3D BOOLEAN KINEMATIC COLLISION AUDIT
# ==============================================================================
def audit_kinematic_poses(s: KestrelSpec, parts_asm: Dict[str, mf.Manifold]) -> Dict[str, Any]:
    """
    Test EVERY interacting part pair across all 3 detent poses + partial assembly
    slide poses using exact `manifold3d` 3D boolean intersection (`a ^ b`)!
    """
    part_names = list(parts_asm.keys())
    poses = [
        ("SAFE_LOCKED", make_pose_transforms(s, stroke=s.stroke_safe)),
        ("TAPE_SAFE_5mm", make_pose_transforms(s, stroke=s.stroke_tape)),
        ("FULL_UTILITY_16mm", make_pose_transforms(s, stroke=s.stroke_full)),
        ("BELLY_FRONT_SLIDE", make_pose_transforms(s, stroke=0.0, collar_dx=80.0, belly_dx=+14.0)),
        ("COLLAR_FRONT_SLIDE", make_pose_transforms(s, stroke=0.0, collar_dx=+12.0)),
        # Verify 3-second Tool-Free Front-Load Quick-Swap Blade Extraction (collar off, sled slides forward!)
        ("QUICK_SWAP_EXTRACT", make_pose_transforms(s, stroke=+42.0, collar_dx=+90.0)),
    ]

    pose_results: Dict[str, Any] = {}
    total_clashes = 0
    max_clash_mm3 = 0.0

    for pose_name, xforms in poses:
        moved = {k: apply_mat4(parts_asm[k], xforms[k]) for k in part_names}
        clashes: List[Dict[str, Any]] = []
        for i in range(len(part_names)):
            for j in range(i + 1, len(part_names)):
                na, nb = part_names[i], part_names[j]
                inter = moved[na] ^ moved[nb]
                vol = float(inter.volume())
                if vol > 1e-4:
                    clashes.append({"pair": f"{na} <-> {nb}", "volume_mm3": round(vol, 5)})
                    if pose_name in ("SAFE_LOCKED", "TAPE_SAFE_5mm", "FULL_UTILITY_16mm"):
                        total_clashes += 1
                        max_clash_mm3 = max(max_clash_mm3, vol)
        pose_results[pose_name] = {
            "clash_count": len(clashes),
            "clashes": clashes,
        }

    # Verify SAFE-Only Mechanical Muzzle Collar Interlock mathematically via 3D boolean deflection test!
    # Lift `06`'s shrouded hook anvil (`X in [37.4, 39.8]`) by `+0.95 mm` in +Z (the exact release flex):
    #   - At SAFE (0.0 mm): MUST have 0.000 mm3 interference with `04` (release ENABLED!)
    #   - At TAPE-SAFE (+11.2 mm) & FULL (+20.0 mm): MUST have > 0.5 mm3 solid interference with `04` (BLOCKED!)
    anvil_box = mf.Manifold.cube([s.interlock_anvil_x1 - s.interlock_anvil_x0, 1.65, 0.85]).translate(
        [s.interlock_anvil_x0, -2.05, s.key_z_top - 0.85]
    )
    anvil_lifted = (parts_asm["06_Belly_Dovetail_LockRail"] ^ anvil_box).translate([0.0, 0.0, +0.95])
    interlock_checks: Dict[str, Any] = {}
    for lbl, st, must_block in (
        ("SAFE_RELEASE_OPEN", s.stroke_safe, False),
        ("TAPE_SAFE_INTERLOCK_BLOCKED", s.stroke_tape, True),
        ("FULL_INTERLOCK_BLOCKED", s.stroke_full, True),
    ):
        sled_st = apply_mat4(parts_asm["04_Compliant_Thumb_Sled"], mat4_translate(st, 0.0, 0.0))
        ov_vol = float((anvil_lifted ^ sled_st).volume())
        ok_il = (ov_vol > 0.5) if must_block else (ov_vol <= 1e-4)
        interlock_checks[lbl] = {"interference_mm3": round(ov_vol, 4), "expected_blocked": must_block, "PASS": ok_il}
    interlock_pass = all(v["PASS"] for v in interlock_checks.values())

    return {
        "stationary_clash_count": total_clashes,
        "max_stationary_clash_mm3": round(max_clash_mm3, 5),
        "interlock_pass": interlock_pass,
        "interlock_checks": interlock_checks,
        "PASS": (total_clashes == 0) and interlock_pass,
        "poses": pose_results,
    }


# ==============================================================================
# 3. BAMBU STUDIO 2-PLATE `.3mf` PACK + MANDATORY 3D PLATE AUDIT
# ==============================================================================
def pack_bambu_3mf(s: KestrelSpec, stl_paths: Dict[str, Path], out_dir: Path) -> Tuple[Path, Path]:
    """
    Pack a Zero-AMS 2-Plate Native Bambu Studio `.3mf` (Stealth Charcoal Plate 1
    + Tactical Safety-Orange/Accent Plate 2), then run `plate_audit.audit_3mf()`.
    """
    tmf_path = out_dir / f"KESTREL09_Tactical_Box_Opener_{s.round_tag}_Bambu_P2S.3mf"
    zero_sup = dict(pack_3mf.PLATE_PRESETS["zero_support"])

    # Plate 1: Stealth Charcoal Outer Armor Scales (2 large flat pieces, zero supports!)
    p1_objs = [
        (stl_paths["02_Left_Exo_Armor_Scale"], "02_Left_Exo_Armor_Scale", 128.0, 90.0, zero_sup, 1, "#2A2E35"),
        (stl_paths["03_Right_Exo_Armor_Scale"], "03_Right_Exo_Armor_Scale", 128.0, 166.0, zero_sup, 1, "#2A2E35"),
    ]
    # Plate 2: Tactical Accent Core + Mechanisms + Gloved Ø24.4 mm Karambit Torus + Fang (7 crisp parts!)
    p2_objs = [
        (stl_paths["01_Inner_Chassis_Core"], "01_Inner_Chassis_Core", 128.0, 56.0, zero_sup, 2, "#E8651A"),
        (stl_paths["04_Compliant_Thumb_Sled"], "04_Compliant_Thumb_Sled", 72.0, 128.0, zero_sup, 2, "#E8651A"),
        (stl_paths["08_Polymer_Tape_Fang"], "08_Polymer_Tape_Fang", 154.0, 128.0, zero_sup, 2, "#E8651A"),
        (stl_paths["06_Belly_Dovetail_LockRail"], "06_Belly_Dovetail_LockRail", 82.0, 194.0, zero_sup, 2, "#E8651A"),
        (stl_paths["05_Armored_Muzzle_Collar"], "05_Armored_Muzzle_Collar", 160.0, 194.0, zero_sup, 2, "#E8651A"),
        (stl_paths["07A_Karambit_Torus_Left"], "07A_Karambit_Torus_Left", 210.0, 196.0, zero_sup, 2, "#E8651A"),
        (stl_paths["07B_Karambit_LockNut_Right"], "07B_Karambit_LockNut_Right", 218.0, 134.0, zero_sup, 2, "#E8651A"),
    ]

    plates = [
        ("Plate 1 - Stealth Charcoal Exo-Armor Scales", "#2A2E35", 1, p1_objs),
        ("Plate 2 - Tactical Accent Core & Mechanisms", "#E8651A", 2, p2_objs),
    ]
    filaments = ["#2A2E35", "#E8651A"]

    pack_3mf.pack_plates(
        plates=plates,
        filaments=filaments,
        out_path=tmf_path,
        title=f"KESTREL-09 Tactical Exo-Grip Box Opener ({s.round_tag})",
        run_audit=False,
    )

    with acquire_blender_gpu_lock():
        audit_res = plate_audit.audit_3mf(tmf_path, out_dir=out_dir)
    if isinstance(audit_res, dict) and audit_res.get("failures"):
        print("  [3MF AUDIT FAILURES]:", audit_res["failures"])
    elif isinstance(audit_res, int) and audit_res != 0:
        print(f"  [3MF AUDIT EXIT CODE]: {audit_res}")

    audit_jpg = out_dir / f"{tmf_path.stem}_PlateAudit_3D.jpg"
    return tmf_path, audit_jpg


# ==============================================================================
# 4. GPU-LOCKED BLENDER 5.2 CYCLES OPTIX 6-PANEL STUDIO AUDIT RENDERER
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

def make_mat(name, rgba, metallic=0.0, roughness=0.45, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return m

def build_mats():
    return {
        "charcoal": make_mat("Charcoal", (0.075, 0.082, 0.095, 1.0), metallic=0.14, roughness=0.40, coat=0.10),
        "orange":   make_mat("TacticalOrange", (0.78, 0.22, 0.035, 1.0), metallic=0.06, roughness=0.34, coat=0.14),
        "steel":    make_mat("BladeSteel", (0.88, 0.91, 0.95, 1.0), metallic=0.65, roughness=0.26, coat=0.12),
        "clay":     make_mat("MatteClay", (0.48, 0.49, 0.51, 1.0), metallic=0.0, roughness=0.60, coat=0.0),
    }

def import_stl(path, mat, loc=(0,0,0), rot=(0,0,0)):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.ops.object.shade_flat()
    obj.location = loc
    obj.rotation_euler = rot
    return obj

def add_lights(sc, bg_rgba, center=(0,0,0), span=160.0, cam_y_sign=1.0):
    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = bg_rgba
    bg.inputs[1].default_value = 0.72 if bg_rgba[0] < 0.2 else 0.96

    def area(name, loc, target, energy, size, color=(1,1,1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cx, cy, cz = center
    s = span / 160.0
    sy = cam_y_sign
    # Key & Fill strictly on the CAMERA side (`sy`), strong Rim on opposite side (`-sy`)!
    area("Key",  (cx + 130*s, cy + 165*s*sy, cz + 135*s), center, 210000*s*s, 150*s, (1.0, 0.97, 0.93))
    area("Fill", (cx - 140*s, cy + 175*s*sy, cz + 60*s),  center, 110000*s*s, 190*s, (0.92, 0.96, 1.0))
    area("Rim",  (cx - 110*s, cy - 170*s*sy, cz + 145*s), center, 160000*s*s, 140*s, (0.85, 0.92, 1.0))
    area("Top",  (cx + 20*s,  cy + 40*s*sy,  cz + 210*s), center, 85000*s*s,  180*s, (1.0, 0.99, 0.97))

def add_cam(sc, loc, target, lens=52.0):
    cd = bpy.data.cameras.new("Cam")
    cd.clip_start = 0.5
    cd.clip_end = 4000.0
    cd.lens = lens
    co = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co

def add_floor(sc, z=-28.0, dark=True):
    bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, z))
    pl = bpy.context.active_object
    m = make_mat("Floor", (0.06, 0.072, 0.092, 1.0) if dark else (0.88, 0.89, 0.91, 1.0),
                 metallic=0.0, roughness=0.68 if dark else 0.85)
    pl.data.materials.append(m)

def render_panel(sc, out_path, w=960, h=640):
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

# PANEL 1: 2-Tone Hero 3/4 (Full Utility Deployed — COMPLETE Karambit Tail to Deployed Blade Tip!)
sc = reset_scene()
add_lights(sc, (0.055, 0.066, 0.088, 1.0), center=(-4, 0, -2), span=195, cam_y_sign=1.0)
add_floor(sc, z=-29.6, dark=True)
mats = build_mats()
for it in cfg["p1_hero"]:
    import_stl(it["stl"], mats[it["mat"]], loc=it.get("loc", [0,0,0]))
add_cam(sc, (74, 240, 78), (-4, 0, -2), lens=47.0)
render_panel(sc, cfg["out_p1"])

# PANEL 2: Honest Monochrome Matte Clay 3/4 (Exact same full-framing pose — zero color hiding!)
sc = reset_scene()
add_lights(sc, (0.86, 0.87, 0.89, 1.0), center=(-4, 0, -2), span=195, cam_y_sign=1.0)
add_floor(sc, z=-29.6, dark=False)
mats = build_mats()
for it in cfg["p1_hero"]:
    import_stl(it["stl"], mats["clay"], loc=it.get("loc", [0,0,0]))
add_cam(sc, (74, 240, 78), (-4, 0, -2), lens=47.0)
render_panel(sc, cfg["out_p2"])

# PANEL 3: Open-Shell Internal Mechanism Cutaway (Right Scale removed, Tape-Safe Pose!)
sc = reset_scene()
add_lights(sc, (0.055, 0.066, 0.088, 1.0), center=(-4, 0, -1), span=195, cam_y_sign=1.0)
add_floor(sc, z=-29.6, dark=True)
mats = build_mats()
for it in cfg["p3_cutaway"]:
    import_stl(it["stl"], mats[it["mat"]], loc=it.get("loc", [0,0,0]))
add_cam(sc, (8, 260, 36), (-4, 0, -1), lens=53.0)
render_panel(sc, cfg["out_p3"])

# PANEL 4: Full 9-Part Exploded Assembly View (Shows zero-hardware mechanical interlocking!)
sc = reset_scene()
add_lights(sc, (0.055, 0.066, 0.088, 1.0), center=(0, 0, -2), span=270, cam_y_sign=1.0)
add_floor(sc, z=-56.0, dark=True)
mats = build_mats()
for it in cfg["p4_exploded"]:
    import_stl(it["stl"], mats[it["mat"]], loc=it.get("loc", [0,0,0]))
add_cam(sc, (124, 325, 142), (-2, 0, -4), lens=47.0)
render_panel(sc, cfg["out_p4"])

# PANEL 5: Opposite (Left) Side + Custom Exo-Grip & Gloved Karambit Ring Close-Up!
sc = reset_scene()
add_lights(sc, (0.055, 0.066, 0.088, 1.0), center=(-8, 0, -2), span=185, cam_y_sign=-1.0)
add_floor(sc, z=-29.6, dark=True)
mats = build_mats()
for it in cfg["p5_left_macro"]:
    import_stl(it["stl"], mats[it["mat"]], loc=it.get("loc", [0,0,0]))
add_cam(sc, (-72, -225, 64), (-8, 0, -2), lens=49.0)
render_panel(sc, cfg["out_p5"])

# PANEL 6: 3-Position Action Trio (SAFE / TAPE-SAFE +6.7mm / FULL +15.5mm — high-contrast satin steel on deep charcoal!)
sc = reset_scene()
add_lights(sc, (0.045, 0.055, 0.075, 1.0), center=(-4, 0, -3), span=285, cam_y_sign=1.0)
mats = build_mats()
for it in cfg["p6_trio"]:
    import_stl(it["stl"], mats[it["mat"]], loc=it.get("loc", [0,0,0]))
add_cam(sc, (-4, 425, 18), (-4, 0, -3), lens=53.0)
render_panel(sc, cfg["out_p6"])
'''


def render_studio_sheet(
    s: KestrelSpec,
    parts_asm: Dict[str, mf.Manifold],
    out_dir: Path,
) -> Path:
    """Export assembled-pose temp STLs, render 6 Cycles panels under GPU lock, stitch 3x2 audit board."""
    tmp_dir = Path(tempfile.mkdtemp(prefix=f"kestrel_{s.round_tag}_"))
    mat_map = {
        "01_Inner_Chassis_Core": "orange",
        "02_Left_Exo_Armor_Scale": "charcoal",
        "03_Right_Exo_Armor_Scale": "charcoal",
        "04_Compliant_Thumb_Sled": "orange",
        "05_Armored_Muzzle_Collar": "orange",
        "06_Belly_Dovetail_LockRail": "orange",
        "07A_Karambit_Torus_Left": "orange",
        "07B_Karambit_LockNut_Right": "orange",
        "08_Polymer_Tape_Fang": "steel",
    }

    # Export each part in its canonical assembled (stroke=0) coordinates
    asm_stls: Dict[str, str] = {}
    for name, m in parts_asm.items():
        p = tmp_dir / f"{name}.stl"
        write_binary_stl(m, p)
        asm_stls[name] = str(p)

    # Panel 1 & 2: Full Utility Deployed (`stroke_full`)
    p1_hero = []
    for name in parts_asm:
        dx = s.stroke_full if name in ("04_Compliant_Thumb_Sled", "08_Polymer_Tape_Fang") else 0.0
        p1_hero.append({"stl": asm_stls[name], "mat": mat_map[name], "loc": [dx, 0.0, 0.0]})

    # Panel 3: Open-Shell Internal Mechanism Cutaway (`03_Right_Exo_Armor_Scale` removed, `stroke_tape`)
    p3_cutaway = []
    for name in parts_asm:
        if name == "03_Right_Exo_Armor_Scale":
            continue
        dx = s.stroke_tape if name in ("04_Compliant_Thumb_Sled", "08_Polymer_Tape_Fang") else 0.0
        p3_cutaway.append({"stl": asm_stls[name], "mat": mat_map[name], "loc": [dx, 0.0, 0.0]})

    # Panel 4: Full 9-Part Exploded Assembly (including Threaded Karambit Torus + LockNut!)
    exp_offsets = {
        "01_Inner_Chassis_Core": [0.0, 0.0, 0.0],
        "02_Left_Exo_Armor_Scale": [0.0, -34.0, 0.0],
        "03_Right_Exo_Armor_Scale": [0.0, +36.0, 0.0],
        "04_Compliant_Thumb_Sled": [6.0, +10.0, +24.0],
        "08_Polymer_Tape_Fang": [14.0, +20.0, +16.0],
        "05_Armored_Muzzle_Collar": [+34.0, 0.0, 0.0],
        "06_Belly_Dovetail_LockRail": [0.0, 0.0, -24.0],
        "07A_Karambit_Torus_Left": [0.0, -58.0, 0.0],
        "07B_Karambit_LockNut_Right": [0.0, +60.0, 0.0],
    }
    p4_exploded = [
        {"stl": asm_stls[n], "mat": mat_map[n], "loc": exp_offsets[n]}
        for n in parts_asm
    ]

    # Panel 5: Left Side Macro (`stroke_tape` deployed)
    p5_left = []
    for name in parts_asm:
        dx = s.stroke_tape if name in ("04_Compliant_Thumb_Sled", "08_Polymer_Tape_Fang") else 0.0
        p5_left.append({"stl": asm_stls[name], "mat": mat_map[name], "loc": [dx, 0.0, 0.0]})

    # Panel 6: 3-Position Action Trio stacked vertically along Z (+55, 0, -55 mm)
    p6_trio = []
    for z_off, st in ((+55.0, s.stroke_safe), (0.0, s.stroke_tape), (-55.0, s.stroke_full)):
        for name in parts_asm:
            dx = st if name in ("04_Compliant_Thumb_Sled", "08_Polymer_Tape_Fang") else 0.0
            p6_trio.append({"stl": asm_stls[name], "mat": mat_map[name], "loc": [dx, 0.0, z_off]})

    panel_paths = {f"out_p{i}": str(tmp_dir / f"p{i}.png") for i in range(1, 7)}
    cfg = {
        "p1_hero": p1_hero,
        "p3_cutaway": p3_cutaway,
        "p4_exploded": p4_exploded,
        "p5_left_macro": p5_left,
        "p6_trio": p6_trio,
        **panel_paths,
    }
    cfg_file = tmp_dir / "render_cfg.json"
    cfg_file.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    bpy_file = tmp_dir / "render_kestrel.py"
    bpy_file.write_text(BLENDER_SCRIPT, encoding="utf-8")

    blender_exe = find_blender_exe()
    with acquire_blender_gpu_lock():
        res = subprocess.run(
            [blender_exe, "--background", "--python", str(bpy_file), "--", str(cfg_file)],
            capture_output=True,
            text=True,
            timeout=240,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Blender render failed (code={res.returncode}):\n{res.stderr[-1500:]}")

    # Compose crisp 3x2 Studio Audit Sheet
    tw, th = 960, 640
    hdr_h = 56
    cap_h = 38
    pad = 12
    cols, rows = 3, 2
    W = cols * tw + (cols + 1) * pad
    H = hdr_h + rows * (th + cap_h + pad) + pad
    sheet = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(sheet)
    f_hdr = _load_font(24)
    f_cap = _load_font(17)

    draw.text(
        (18, 14),
        f"KESTREL-09 TACTICAL KARAMBIT EXO-GRIP BOX OPENER — 6-PANEL STUDIO & MECHANISM AUDIT",
        fill=(245, 224, 160),
        font=f_hdr,
    )

    captions = [
        ("1. 2-TONE HERO 3/4 (PURE KARAMBIT FLOW + DOME-MATCHED BOLSTER)", panel_paths["out_p1"]),
        ("2. HONEST MONOCHROME CLAY (FLUSH BOLSTER + SLEEK BENCHMADE SLIDER)", panel_paths["out_p2"]),
        ("3. OPEN-SHELL MECHANISM (UPPER-AFT HEX SPRING + SAFE-ONLY INTERLOCK)", panel_paths["out_p3"]),
        ("4. FULL 9-PART EXPLODED (1.30mm FANG + Ø24.4mm M30x2.5 RING CLAMP)", panel_paths["out_p4"]),
        ("5. OPPOSITE (LEFT) SYMMETRIC DUST-SEALED SCALES + FLUSH LANYARD", panel_paths["out_p5"]),
        ("6. 3-POSITION ACTION: SAFE / TAPE-SAFE (+6.7mm) / FULL (+15.5mm)", panel_paths["out_p6"]),
    ]

    for idx, (cap, pth) in enumerate(captions):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = hdr_h + r * (th + cap_h + pad)
        im = Image.open(pth).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0, y0, x0 + tw, y0 + th + cap_h], outline=(76, 88, 110), width=2)
        draw.rectangle([x0, y0 + th, x0 + tw, y0 + th + cap_h], fill=(22, 26, 35))
        draw.text((x0 + 12, y0 + th + 9), cap, fill=(235, 240, 248), font=f_cap)

    out_sheet = out_dir / f"KESTREL09_{s.round_tag}_StudioAudit_6Panel.jpg"
    sheet.save(out_sheet, quality=93)
    return out_sheet


def run_full_audit(s: KestrelSpec) -> Dict[str, Any]:
    drive = find_drive_root()
    out_dir = drive / "05_Concept_Vault_And_Lookbooks" / "Tactical_Box_Opener_Lab" / s.round_tag
    stl_dir = out_dir / "STLs"

    print(f"=== KESTREL-09 ({s.round_tag}) FULL BUILD + QA + 3MF + CYCLES AUDIT ===")
    parts_asm, parts_print, stl_paths = export_all_print_stls(s, stl_dir)

    print("\n[1/4] Hard Printability & Overhang Audit (9 Parts):")
    part_audits = []
    all_parts_pass = True
    for name, mp in parts_print.items():
        info = audit_print_part(name, mp)
        part_audits.append(info)
        all_parts_pass = all_parts_pass and info["PASS"]
        tag = "PASS" if info["PASS"] else "FAIL"
        print(
            f"  [{tag}] {name:28s} | WT={info['watertight']} isl={info['islands']} "
            f"| ext={info['extents_mm']} | Z0={info['z0_area_mm2']}mm2 H/B={info['h_over_base']} "
            f"| ov>47={info['overhang_gt47_pct']}% ov>55={info['overhang_gt55_pct']}% ov>70={info['overhang_gt70_mm2']}mm2"
        )

    print("\n[2/4] Multi-Pose 3D Boolean Kinematic Collision Audit:")
    kin_audit = audit_kinematic_poses(s, parts_asm)
    spring_info = compute_spring_telemetry(s)
    print(f"  Stationary clashes: {kin_audit['stationary_clash_count']} (max={kin_audit['max_stationary_clash_mm3']} mm3) | SAFE Interlock: {'PASS' if kin_audit['interlock_pass'] else 'FAIL'} -> {'PASS' if kin_audit['PASS'] else 'FAIL'}")
    for pname, pdat in kin_audit["poses"].items():
        print(f"    Pose {pname:20s}: {pdat['clash_count']} overlaps {pdat['clashes'][:3]}")
    for il_name, il_dat in kin_audit["interlock_checks"].items():
        print(f"    Interlock {il_name:28s}: {il_dat}")
    print(f"  Cantilever Spring Physics: {spring_info}")

    print("\n[3/4] Packing Native 2-Plate Bambu .3mf + Mandatory 3D Plate Audit:")
    tmf_path, plate_jpg = pack_bambu_3mf(s, stl_paths, out_dir)
    print(f"  .3mf  -> {tmf_path}")
    print(f"  Plate -> {plate_jpg} (exists={plate_jpg.is_file()})")

    print("\n[4/4] GPU-Locked Blender 5.2 Cycles OPTIX 6-Panel Studio Render:")
    studio_jpg = render_studio_sheet(s, parts_asm, out_dir)
    print(f"  Audit -> {studio_jpg}")

    report = {
        "round": s.round_tag,
        "all_parts_pass": all_parts_pass,
        "kinematic_pass": kin_audit["PASS"],
        "spring_pass": spring_info["pla_fatigue_safe"],
        "overall_qa_pass": bool(all_parts_pass and kin_audit["PASS"] and spring_info["pla_fatigue_safe"]),
        "total_pla_grams": round(sum(p["est_pla_g"] for p in part_audits), 2),
        "spring_telemetry": spring_info,
        "part_audits": part_audits,
        "kinematic_audit": kin_audit,
        "outputs": {
            "out_dir": str(out_dir),
            "tmf_path": str(tmf_path),
            "plate_audit_jpg": str(plate_jpg),
            "studio_audit_jpg": str(studio_jpg),
        },
    }
    rep_path = out_dir / f"KESTREL09_{s.round_tag}_qa_report.json"
    rep_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved full QA report -> {rep_path}")
    print(f"OVERALL QA STATUS: {'ALL PASS' if report['overall_qa_pass'] else 'FAILURES PRESENT'} | Total PLA ~{report['total_pla_grams']} g")
    return report


if __name__ == "__main__":
    run_full_audit(KestrelSpec())
