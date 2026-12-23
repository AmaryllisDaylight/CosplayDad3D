#!/usr/bin/env python3
"""
Comprehensive Mechanical, Kinematic, Structural & DfAM Geometry Audit
=====================================================================
For `labs/active/monitor_top_shelf/`.
Runs deterministic, zero-mercy checks on every revision (R1, R2, R3...):
  1. Watertight 2-manifold topology (`0/0/0/1`) on all printable STLs
  2. Exact Manifold3D boolean clash (`0.0000 mm^3`) across all assembled mates
  3. 9-pose Hirth Rosette kinematic clearance + half-tooth positive interlock verification
  4. 3D drop-in & slide Insertion-Path Obstruction Sweep (`Front_Bezel_Lip` & `Leg_Bracket`)
  5. Printability / DfAM gate (bed bounds, Z0 contact area, tip ratio, >52 deg overhang %, wall checks)
  6. Real-monitor (8-56 mm thick) kinematic leveling & 13 lb (57.8 N) static load safety audit
  7. GPU-locked Blender 5.2 Cycles OPTIX 6-panel Matte-Clay + True Cutaway + Underside + Macro Audit Sheet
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
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock, trimesh_from_manifold
from cosplaydad.config import find_blender_exe, find_drive_root

from build_monitor_shelf import (
    ShelfSpec,
    build_all,
    export_revision,
    place_foot_pad,
    place_support_leg,
)


def _clash_vol(a: mf.Manifold, b: mf.Manifold) -> float:
    inter = a ^ b
    return float(inter.volume()) if inter.num_tri() > 0 else 0.0


def _dfam_metrics(tm: trimesh.Trimesh) -> Dict[str, Any]:
    v = np.asarray(tm.vertices, dtype=np.float64)
    fv = v[tm.faces]
    fn = np.asarray(tm.face_normals, dtype=np.float64)
    areas = np.asarray(tm.area_faces, dtype=np.float64)
    zmin = float(v[:, 2].min())
    ext = [float(x) for x in tm.extents]

    # Flat Z=0 bed contact area
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (fn[:, 2] < -0.95)
    z0_area = float(areas[flat_bot].sum())

    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        cbx = float(low_v[:, 0].max() - low_v[:, 0].min())
        cby = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        cbx = cby = 0.0
    tip_ratio = ext[2] / max(min(cbx, cby), 0.1)

    # Overhang > 52 deg from vertical => nz < -sin(52 deg) = -0.7880 (Wait: angle from horizontal < 38 deg -> nz < -cos(38 deg) = -0.7880! Matches plate_audit.py line 983!)
    oh_mask = (fn[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_area = float(areas[oh_mask].sum())
    oh_pct = 100.0 * oh_area / max(float(areas.sum()), 1e-6)

    # Steep overhangs > 60 deg (nz < -0.866)
    steep_mask = (fn[:, 2] < -0.866) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    steep_pct = 100.0 * float(areas[steep_mask].sum()) / max(float(areas.sum()), 1e-6)

    fits_bed = (ext[0] <= 246.0) and (ext[1] <= 246.0) and (ext[2] <= 246.0)
    stable = (z0_area >= 25.0) and (ext[2] <= 12.0 or tip_ratio <= 4.5)
    zero_sup_ok = fits_bed and stable and (oh_pct <= 18.0) and (zmin <= 0.15)
    return {
        "ext_mm": [round(x, 2) for x in ext],
        "min_z_mm": round(zmin, 3),
        "z0_area_mm2": round(z0_area, 1),
        "base_span_mm": [round(cbx, 1), round(cby, 1)],
        "tip_ratio": round(tip_ratio, 2),
        "overhang_gt52_pct": round(oh_pct, 2),
        "overhang_gt52_mm2": round(oh_area, 1),
        "overhang_gt60_pct": round(steep_pct, 2),
        "fits_bambu_256": bool(fits_bed),
        "zero_support_PASS": bool(zero_sup_ok),
    }


def run_kinematic_monitor_fit_audit(spec: ShelfSpec) -> Dict[str, Any]:
    """
    Analytically verify fit, clearance, leveling precision, and 13 lb (57.8 N) static load safety
    across real flat/slim/curved/bulky monitors from 8 mm to 56 mm thick!
    """
    bezel_y = spec.bezel_y          # -51.5 mm
    clevis_front_y = min(spec.brk_base_y0, spec.pivot_y - spec.leg_hub_r)  # +6.5 mm
    clear_landing_mm = clevis_front_y - bezel_y  # 58.0 mm

    step_deg = 360.0 / spec.rosette_teeth  # 9.0 deg
    # Effective leg radius from pivot to monitor contact point:
    # Center of rounded tip is at L = spec.leg_len; pad thickness adds r_tip + wall_t along normal!
    L = spec.leg_len
    z_mon_top = -spec.lip_saddle_h  # -2.8 mm
    dz_piv = z_mon_top - spec.pivot_z  # +14.7 mm below monitor top

    cases = []
    max_abs_tilt = 0.0
    all_fit = True
    for t_mon in range(8, 57, 4):
        y_back = bezel_y + t_mon
        clevis_clear = clevis_front_y - y_back
        dy_needed = spec.pivot_y - y_back

    # Evaluate all discrete Hirth teeth x 2 reversible foot pad sides
        best_tilt = 999.0
        best_cfg = None
        for pad_name, pad_wall in ((f"thin_{spec.foot_thin_wall:.1f}mm", spec.foot_thin_wall), (f"thick_{spec.foot_thick_wall:.1f}mm", spec.foot_thick_wall)):
            # Contact offset along leg-tip forward normal: r_tip + pad_wall
            r_eff_pad = spec.leg_tip_r + pad_wall
            for k in range(3, 13):  # 27 deg to 108 deg
                alpha = k * step_deg
                rad = math.radians(alpha)
                # Leg tip center relative to pivot: (-L cos a, -L sin a)
                # Forward-most point on rounded foot pad touching vertical monitor back:
                # y_foot_front = pivot_y - L cos(a) - r_eff_pad
                reach_y = L * math.cos(rad) + r_eff_pad
                z_contact = dz_piv + L * math.sin(rad)
                err_y = reach_y - dy_needed
                # Small-angle shelf pitch around front monitor top edge (z_contact down):
                tilt_deg = math.degrees(math.atan2(err_y, max(z_contact, 20.0)))
                if abs(tilt_deg) < abs(best_tilt):
                    best_tilt = tilt_deg
                    best_cfg = {
                        "monitor_thick_mm": t_mon,
                        "clevis_clear_mm": round(clevis_clear, 1),
                        "best_alpha_deg": alpha,
                        "foot_mode": pad_name,
                        "contact_depth_mm": round(z_contact, 1),
                        "residual_tilt_deg": round(tilt_deg, 2),
                    }
        assert best_cfg is not None
        ok_here = (clevis_clear >= 1.5) and (abs(best_tilt) <= 2.2)
        best_cfg["PASS"] = bool(ok_here)
        if not ok_here:
            all_fit = False
        max_abs_tilt = max(max_abs_tilt, abs(best_tilt))
        cases.append(best_cfg)

    # Static 13 lb (5.90 kg = 57.86 N) Load Structural Safety Analysis
    W_load = 57.86  # N (13 lbs)
    lever_y = 0.5 * spec.deck_d - (spec.lip_wall_y + 1.5)  # ~51.5 mm center-of-load behind front bezel
    M_total = W_load * (lever_y / 1000.0)  # N*m total pitching torque (~2.98 N*m)
    M_per_leg = 0.5 * M_total              # ~1.49 N*m per leg

    # Hirth rosette torque capacity under comfortable hand-tight clamp force F_clamp = 120 N
    # Tooth flank angle calculation from rosette geometry:
    r_mean = 0.5 * (spec.rosette_r_in + spec.rosette_r_out)
    pitch_mean = (2.0 * math.pi * r_mean) / spec.rosette_teeth
    # Active flank width = 0.5 * pitch * (1 - flat_frac)
    flank_run = 0.5 * pitch_mean * (1.0 - 0.18)
    flank_rise = 2.0 * spec.rosette_amp
    flank_angle_deg = math.degrees(math.atan2(flank_rise, flank_run))
    mu_pla = 0.25  # PLA-on-PLA static friction coeff (~14 deg friction angle)
    phi_fric_deg = math.degrees(math.atan(mu_pla))
    F_clamp = 120.0  # N (very modest hand tightening on 28.4 mm 6-lobe knob w/ M10x2.5 thread)
    T_lock_per_leg = F_clamp * (r_mean / 1000.0) * math.tan(math.radians(min(82.0, flank_angle_deg + phi_fric_deg)))
    sf_hirth = T_lock_per_leg / max(M_per_leg, 1e-6)

    # Shelf Deck Bending Stress between brackets (span = 2 * rail_x = 144 mm, worst-case center point load 57.86 N)
    # Effective rectangular section = deck_d x deck_slab_h (ignoring extra rim stiffness -> conservative!)
    span_mm = 2.0 * spec.rail_x
    M_bend_Nmm = W_load * span_mm / 4.0  # Simply-supported center point load (conservative!)
    # Section modulus S = b * h^2 / 6 (using slab thickness above dovetail? Actually dovetail is at supports X=+-72,
    # at midspan X=0 full deck_slab_h = 7.6 mm minus 0.72 mm Maker's Mark -> h_eff = 6.88 mm!)
    h_eff = spec.deck_slab_h - spec.mark_depth_mm
    S_mm3 = spec.deck_d * (h_eff ** 2) / 6.0
    sigma_bend_mpa = M_bend_Nmm / S_mm3  # PLA yield ~45-55 MPa
    sf_deck_bend = 45.0 / max(sigma_bend_mpa, 1e-6)

    # Dovetail pull-out shear area per bracket
    dt_len = spec.brk_foot_y1 - spec.brk_foot_y0
    dt_shear_area_mm2 = 2.0 * dt_len * spec.dt_flare_h
    tau_dt_mpa = (0.5 * W_load * 2.0) / dt_shear_area_mm2
    sf_dovetail = 25.0 / max(tau_dt_mpa, 1e-6)  # conservative 25 MPa FDM shear

    return {
        "clear_monitor_top_landing_mm": round(clear_landing_mm, 1),
        "max_residual_tilt_deg_8_to_56mm": round(max_abs_tilt, 2),
        "all_monitors_8_to_56mm_PASS": bool(all_fit),
        "hirth_flank_angle_deg": round(flank_angle_deg, 1),
        "hirth_lock_torque_per_leg_Nm": round(T_lock_per_leg, 2),
        "required_torque_per_leg_13lb_Nm": round(M_per_leg, 2),
        "hirth_safety_factor_13lb": round(sf_hirth, 2),
        "deck_midspan_bending_MPa": round(sigma_bend_mpa, 2),
        "deck_bending_safety_factor_13lb": round(sf_deck_bend, 1),
        "dovetail_shear_safety_factor_13lb": round(sf_dovetail, 1),
        "structural_13lb_PASS": bool((sf_hirth >= 1.8) and (sf_deck_bend >= 4.0) and (sf_dovetail >= 10.0)),
        "monitor_sweep": cases,
    }


def render_audit_sheet_blender(rev_dir: Path, spec: ShelfSpec, out_png: Path) -> Path:
    """
    GPU-locked Blender 5.2 Cycles OPTIX 6-panel honest matte-clay + true cross-section cutaway
    visual audit board:
      Panel 1: Rear-Right 3/4 Hero View (matching Pixio Amazon Photo #1 & #2 angle!)
      Panel 2: Front-Right 3/4 View (showing raised rim, anti-slip mat, stepped front bezel lip!)
      Panel 3: Underside 3/4 View (showing dual dovetails, snap-lock keys, X-truss legs, COSPLAY/DAD 3D Mark!)
      Panel 4: Side Profile + Virtual 18 mm Monitor Silhouette (verifying hook, clevis clear, leg triangulation!)
      Panel 5: TRUE Boolean Cross-Section Cutaway through X = +rail_x (dovetail + clevis + bolt + knob interior!)
      Panel 6: Hinge & Hirth Rosette + X-Truss Close-Up Macro!
    """
    blender_exe = find_blender_exe()
    asm_dir = rev_dir / "STLs_Assembled"
    script = f'''
import math
import os
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type in ("OPTIX", "CUDA"))
scene.cycles.device = "GPU"
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 675
scene.render.image_settings.file_format = "PNG"

# Clean bright studio world
world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wn["Background"].inputs["Color"].default_value = (0.92, 0.93, 0.95, 1.0)
wn["Background"].inputs["Strength"].default_value = 0.85

def make_mat(name, rgba, rough=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    return m

# Honest matte studio clay tints by functional group so mating seams & cutaways are crystal clear!
mat_deck    = make_mat("Deck_Clay",    (0.76, 0.77, 0.79, 1.0), 0.48)
mat_lip     = make_mat("Lip_Clay",     (0.58, 0.62, 0.68, 1.0), 0.46)
mat_brk     = make_mat("Brk_Clay",     (0.46, 0.53, 0.62, 1.0), 0.44)
mat_leg     = make_mat("Leg_Clay",     (0.68, 0.66, 0.63, 1.0), 0.48)
mat_bolt    = make_mat("Bolt_Clay",    (0.32, 0.36, 0.42, 1.0), 0.38)
mat_knob    = make_mat("Knob_Clay",    (0.84, 0.80, 0.72, 1.0), 0.42)
mat_key     = make_mat("Key_Clay",     (0.72, 0.42, 0.34, 1.0), 0.45)
mat_tpu     = make_mat("TPU_Clay",     (0.42, 0.45, 0.48, 1.0), 0.62)
mat_mon     = make_mat("Virtual_Mon",  (0.18, 0.22, 0.28, 1.0), 0.35)

part_mats = {{
    "Shelf_Deck": mat_deck,
    "Front_Bezel_Lip": mat_lip,
    "Leg_Bracket_L": mat_brk,
    "Leg_Bracket_R": mat_brk,
    "Support_Leg_L": mat_leg,
    "Support_Leg_R": mat_leg,
    "Hinge_Bolt_L": mat_bolt,
    "Hinge_Bolt_R": mat_bolt,
    "Star_Thumb_Knob_L": mat_knob,
    "Star_Thumb_Knob_R": mat_knob,
    "Lock_Key_L": mat_key,
    "Lock_Key_R": mat_key,
    "Anti_Slip_Mat": mat_tpu,
    "Foot_Pad_L": mat_tpu,
    "Foot_Pad_R": mat_tpu,
}}

def import_stl(path, mat, col):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj

col_asm = bpy.data.collections.new("Assembled")
scene.collection.children.link(col_asm)
col_cut = bpy.data.collections.new("Cutaway")
scene.collection.children.link(col_cut)
col_hcut = bpy.data.collections.new("HingeCut")
scene.collection.children.link(col_hcut)
col_mon = bpy.data.collections.new("VirtualMonitor")
scene.collection.children.link(col_mon)

asm_dir = r"{str(asm_dir)}"
rev_dir = r"{str(rev_dir)}"
for k, m in part_mats.items():
    import_stl(asm_dir + "/" + k + ".stl", m, col_asm)

for k in ("Shelf_Deck", "Front_Bezel_Lip", "Leg_Bracket_R", "Support_Leg_R", "Hinge_Bolt_R", "Star_Thumb_Knob_R", "Lock_Key_R", "Anti_Slip_Mat"):
    cp = rev_dir + "/Cutaway_" + k + ".stl"
    if os.path.exists(cp):
        import_stl(cp, part_mats[k], col_cut)

for k in ("Shelf_Deck", "Leg_Bracket_R", "Support_Leg_R", "Hinge_Bolt_R", "Star_Thumb_Knob_R"):
    hp = rev_dir + "/HingeCut_" + k + ".stl"
    if os.path.exists(hp):
        import_stl(hp, part_mats[k], col_hcut)

# Create virtual 18 mm thick slim monitor slab (Y in [-51.3, -33.3], Z in [-220, -2.8], X in [-170, +170])
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -42.3, -111.4))
mon = bpy.context.active_object
mon.scale = (340.0, 18.0, 217.2)
mon.data.materials.append(mat_mon)
for c in list(mon.users_collection):
    c.objects.unlink(mon)
col_mon.objects.link(mon)

# 3-Point Studio Lighting
def add_area(name, loc, rot_deg, energy, size):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    scene.collection.objects.link(lo)

add_area("Key",  (220, 240, 260), (48, 0, 138), 18000, 180)
add_area("Fill", (-260, -180, 160), (62, 0, -52), 9500, 220)
add_area("Rim",  (0, -260, -220), (145, 0, 0), 8000, 200)

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 65
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

def aim_cam(loc, target, lens=65):
    cam_d.lens = lens
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

def set_vis(asm=True, cut=False, hcut=False, mon=False):
    col_asm.hide_render = not asm
    col_cut.hide_render = not cut
    col_hcut.hide_render = not hcut
    col_mon.hide_render = not mon

panels = [
    ("1. Rear 3/4 Hero (Pixio View)",           (235,  265,  112), (0,  -5, -34),   60, True,  False, False, False),
    ("2. Front 3/4 Tray & Stepped Lip",         (235, -245,  125), (0,   0, -18),   60, True,  False, False, False),
    ("3. Underside Dovetails & Mark",           (170,  165, -255), (0,   5, -16),   56, True,  False, False, False),
    ("4. Full Side Profile + 18mm Monitor",     (410,   -5,  -48), (0,  -8, -48),   62, True,  False, False, True),
    ("5. Cutaway X=+72mm (Rail & Lock Key)",    (250,    5,  -12), (72, -2, -12),   82, False, True,  False, False),
    ("6. Cutaway Y=+22mm (Hirth & M10 Thread)", ( 76,  -85,  -20), (76, 22, -18),   90, False, False, True,  False),
]

for idx, (lbl, loc, tgt, lens, v_asm, v_cut, v_hcut, v_mon) in enumerate(panels):
    set_vis(v_asm, v_cut, v_hcut, v_mon)
    aim_cam(loc, tgt, lens)
    p = rev_dir + f"/_panel_{{idx}}.png"
    scene.render.filepath = p
    bpy.ops.render.render(write_still=True)
print("BLENDER_PANELS_DONE")
'''
    panel_labels = [
        "1. Rear 3/4 Hero (Pixio View)",
        "2. Front 3/4 Tray & Stepped Lip",
        "3. Underside Dovetails & Mark",
        "4. Full Side Profile + 18mm Monitor",
        "5. Cutaway X=+72mm (Rail & Lock Key)",
        "6. Cutaway Y=+22mm (Hirth & M10 Thread)",
    ]
    with tempfile.TemporaryDirectory(prefix="cd3d_aud_bl_") as td:
        py_p = Path(td) / "render_audit.py"
        py_p.write_text(script, encoding="utf-8")
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [str(blender_exe), "--background", "--python", str(py_p)],
                capture_output=True,
                text=True,
                timeout=300,
            )
        if res.returncode != 0 or not (rev_dir / "_panel_5.png").exists():
            raise RuntimeError(f"Blender audit render failed:\n{res.stdout[-800:]}\n{res.stderr[-800:]}")

    # Stitch 3x2 audit contact board in host Python with Pillow
    from PIL import Image, ImageDraw, ImageFont

    W, H = 900, 675
    board = Image.new("RGB", (3 * W, 2 * H), (242, 244, 248))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 24)
    except Exception:
        font = ImageFont.load_default()

    for idx, lbl in enumerate(panel_labels):
        p = rev_dir / f"_panel_{idx}.png"
        im = Image.open(p).convert("RGB")
        gx = (idx % 3) * W
        gy = (idx // 3) * H
        board.paste(im, (gx, gy))
        draw.rectangle([gx, gy, gx + W, gy + 38], fill=(24, 28, 36))
        draw.text((gx + 14, gy + 7), f"[{spec.revision}] " + lbl, fill=(245, 247, 250), font=font)
        p.unlink(missing_ok=True)

    board.save(str(out_png), quality=94)
    return out_png


def run_full_audit(spec: ShelfSpec, out_root: Path, render_sheet: bool = True) -> Dict[str, Any]:
    rev_dir = out_root / spec.revision
    stl_dir = rev_dir / "STLs_Print"
    print(f"\n================ GEOMETRY & KINEMATIC AUDIT [{spec.revision}] ================")

    # Rebuild manifolds in memory for exact boolean checks
    step_deg = 360.0 / spec.rosette_teeth
    default_pose = round(60.0 / step_deg) * step_deg
    world, printable = build_all(spec, pose_alpha_deg=default_pose)
    failures: List[str] = []

    # 1. Watertight + DfAM Printability Audit on all 15 printable STLs
    print("\n[1] Watertightness & DfAM Printability Audit (15 Printable STLs):")
    part_dfam: Dict[str, Any] = {}
    for name in sorted(printable.keys()):
        p = stl_dir / f"{name}.stl"
        qa = audit_stl_watertight(p)
        tm = trimesh.load(str(p), force="mesh")
        df = _dfam_metrics(tm)
        n_islands = len(tm.split(only_watertight=False))
        wt_ok = bool(qa.get("is_closed_manifold", False)) and (n_islands == 1)
        df["watertight"] = wt_ok
        df["open_edges"] = int(qa.get("open_edges", -1))
        df["nonmanifold_edges"] = int(qa.get("nonmanifold_edges", -1))
        df["degenerate_tris"] = int(qa.get("degenerate_tris", -1))
        df["islands"] = int(n_islands)
        part_dfam[name] = df
        ok_all = wt_ok and df["zero_support_PASS"]
        tag = "PASS" if ok_all else "FAIL"
        if not ok_all:
            failures.append(f"DFAM/WT FAIL on {name}: wt={wt_ok}, df={df}")
        print(
            f"  [{tag}] {name:26s} | ext={df['ext_mm']} | Z0={df['z0_area_mm2']:6.1f} mm^2 | "
            f"tip={df['tip_ratio']:4.2f} | OH>52={df['overhang_gt52_pct']:5.2f}% | WT={wt_ok}"
        )

    # 2. Exact Assembled Mating Clash Checks (0.0000 mm^3 required!)
    print("\n[2] Exact Assembled Boolean Clash Audit (0.0000 mm^3 target):")
    mate_pairs = [
        ("Shelf_Deck", "Front_Bezel_Lip"),
        ("Shelf_Deck", "Leg_Bracket_L"),
        ("Shelf_Deck", "Leg_Bracket_R"),
        ("Shelf_Deck", "Lock_Key_L"),
        ("Shelf_Deck", "Lock_Key_R"),
        ("Front_Bezel_Lip", "Lock_Key_L"),
        ("Front_Bezel_Lip", "Lock_Key_R"),
        ("Leg_Bracket_L", "Lock_Key_L"),
        ("Leg_Bracket_R", "Lock_Key_R"),
        ("Leg_Bracket_R", "Support_Leg_R"),
        ("Leg_Bracket_L", "Support_Leg_L"),
        ("Leg_Bracket_R", "Hinge_Bolt_R"),
        ("Support_Leg_R", "Hinge_Bolt_R"),
        ("Hinge_Bolt_R", "Star_Thumb_Knob_R"),
        ("Leg_Bracket_R", "Star_Thumb_Knob_R"),
        ("Shelf_Deck", "Anti_Slip_Mat"),
        ("Support_Leg_R", "Foot_Pad_R"),
    ]
    clash_results = {}
    for a_k, b_k in mate_pairs:
        vol = _clash_vol(world[a_k], world[b_k])
        ok = vol < 1e-4
        clash_results[f"{a_k}_vs_{b_k}"] = {"clash_mm3": round(vol, 5), "PASS": ok}
        if not ok:
            failures.append(f"CLASH FAIL: {a_k} vs {b_k} = {vol:.4f} mm^3")
        print(f"  [{'PASS' if ok else 'FAIL'}] {a_k:18s} <-> {b_k:18s} | clash = {vol:.5f} mm^3")

    # 3. 9-Pose Hirth Rosette Kinematic Sweep + Positive Half-Tooth Interlock Verification
    print("\n[3] 9-Pose Hirth Rosette Kinematic Sweep & Half-Tooth Lock Verification:")
    pose_steps = [4, 5, 6, 7, 8, 9, 10, 12, 15]
    poses = [k * step_deg for k in pose_steps]
    pose_results = {}
    for ang in poses:
        leg_p = place_support_leg(world["Support_Leg_R_local"], spec, "R", alpha_deg=ang)
        foot_p = place_foot_pad(world["Foot_Pad_local"], spec, "R", alpha_deg=ang)
        c_brk = _clash_vol(world["Leg_Bracket_R"], leg_p)
        c_deck = _clash_vol(world["Shelf_Deck"], leg_p)
        c_bolt = _clash_vol(world["Hinge_Bolt_R"], leg_p)
        c_foot = _clash_vol(leg_p, foot_p)
        tot = c_brk + c_deck + c_bolt + c_foot
        ok = tot < 1e-4
        pose_results[f"{ang:.2f}deg"] = {
            "brk_mm3": round(c_brk, 5),
            "deck_mm3": round(c_deck, 5),
            "bolt_mm3": round(c_bolt, 5),
            "foot_mm3": round(c_foot, 5),
            "PASS": ok,
        }
        if not ok:
            failures.append(f"POSE CLASH FAIL at {ang:.2f} deg: {pose_results[f'{ang:.2f}deg']}")
        print(f"  [{'PASS' if ok else 'FAIL'}] Pose {ang:6.2f} deg | brk={c_brk:.5f}, deck={c_deck:.5f}, bolt={c_bolt:.5f}, foot={c_foot:.5f} mm^3")

    # Positive interlock check: shift leg axially into clamped contact AND rotate half-tooth -> MUST engage!
    half_step = 0.5 * step_deg
    leg_half = place_support_leg(world["Support_Leg_R_local"], spec, "R", alpha_deg=default_pose + half_step).translate([-0.32, 0.0, 0.0])
    interlock_vol = _clash_vol(world["Leg_Bracket_R"], leg_half)
    interlock_ok = interlock_vol > 15.0  # strong positive Hirth shear engagement!
    if not interlock_ok:
        failures.append(f"HIRTH INTERLOCK WEAK: half-tooth clamped overlap only {interlock_vol:.2f} mm^3 (< 15 mm^3)")
    print(f"  [{'PASS' if interlock_ok else 'FAIL'}] Positive Hirth Shear Interlock (+{half_step:.2f} deg clamped): {interlock_vol:.2f} mm^3")

    # 4. 3D Drop-In & Slide Insertion-Path Obstruction Sweep
    print("\n[4] 3D Insertion-Path Obstruction Sweep:")
    deck = world["Shelf_Deck"]
    win_mid_y = 0.5 * (spec.rail_y_win_front + spec.rail_y_win_rear)
    lip_y0 = (spec.rail_y_front + 0.45) - spec.lip_ramp_len
    lip_y1 = (spec.rail_y_front + 0.45) + spec.lip_tongue_len
    lip_mid_y = 0.5 * (lip_y0 + lip_y1)
    lip_shift_y = win_mid_y - lip_mid_y
    brk_mid_y = 0.5 * (spec.brk_foot_y0 + spec.brk_foot_y1)
    brk_shift_y = win_mid_y - brk_mid_y

    lip_drop_max = 0.0
    for dz in np.linspace(-8.0, 0.0, 5):
        v = _clash_vol(deck, world["Front_Bezel_Lip"].translate([0.0, lip_shift_y, float(dz)]))
        lip_drop_max = max(lip_drop_max, v)
    lip_slide_max = 0.0
    for dy in np.linspace(lip_shift_y, 0.0, 11):
        v = _clash_vol(deck, world["Front_Bezel_Lip"].translate([0.0, float(dy), 0.0]))
        lip_slide_max = max(lip_slide_max, v)
    lip_path_ok = (lip_drop_max < 1e-4) and (lip_slide_max < 1e-4)
    if not lip_path_ok:
        failures.append(f"INSERTION PATH FAIL Front_Bezel_Lip: drop={lip_drop_max:.4f}, slide={lip_slide_max:.4f} mm^3")
    print(f"  [{'PASS' if lip_path_ok else 'FAIL'}] Front_Bezel_Lip drop ({lip_shift_y:+.1f}Y) max={lip_drop_max:.5f}, slide max={lip_slide_max:.5f} mm^3")

    brk_drop_max = 0.0
    for dz in np.linspace(-8.0, 0.0, 5):
        v = _clash_vol(deck, world["Leg_Bracket_R"].translate([0.0, brk_shift_y, float(dz)]))
        brk_drop_max = max(brk_drop_max, v)
    brk_slide_max = 0.0
    for dy in np.linspace(brk_shift_y, 0.0, 11):
        v = _clash_vol(deck, world["Leg_Bracket_R"].translate([0.0, float(dy), 0.0]))
        brk_slide_max = max(brk_slide_max, v)
    brk_path_ok = (brk_drop_max < 1e-4) and (brk_slide_max < 1e-4)
    if not brk_path_ok:
        failures.append(f"INSERTION PATH FAIL Leg_Bracket_R: drop={brk_drop_max:.4f}, slide={brk_slide_max:.4f} mm^3")
    print(f"  [{'PASS' if brk_path_ok else 'FAIL'}] Leg_Bracket_R   drop ({brk_shift_y:+.1f}Y) max={brk_drop_max:.5f}, slide max={brk_slide_max:.5f} mm^3")

    # 5. Real-Monitor Kinematic Leveling & 13 lb Static Structural Safety Audit
    print("\n[5] Real-Monitor Fit (8-56 mm) & 13 lb Structural Safety Audit:")
    kin = run_kinematic_monitor_fit_audit(spec)
    print(
        f"  Clear monitor landing = {kin['clear_monitor_top_landing_mm']} mm | "
        f"Max tilt (8-56 mm) = +-{kin['max_residual_tilt_deg_8_to_56mm']} deg (PASS={kin['all_monitors_8_to_56mm_PASS']})"
    )
    print(
        f"  Hirth flank = {kin['hirth_flank_angle_deg']} deg | "
        f"Lock torque/leg = {kin['hirth_lock_torque_per_leg_Nm']} N*m vs {kin['required_torque_per_leg_13lb_Nm']} N*m "
        f"(SF = {kin['hirth_safety_factor_13lb']}x) | Deck bend SF = {kin['deck_bending_safety_factor_13lb']}x | "
        f"Dovetail shear SF = {kin['dovetail_shear_safety_factor_13lb']}x (PASS={kin['structural_13lb_PASS']})"
    )
    if not kin["all_monitors_8_to_56mm_PASS"]:
        failures.append(f"MONITOR FIT FAIL: max tilt {kin['max_residual_tilt_deg_8_to_56mm']} deg")
    if not kin["structural_13lb_PASS"]:
        failures.append(f"STRUCTURAL 13LB FAIL: Hirth SF={kin['hirth_safety_factor_13lb']}")

    # 5b. Minimum Structural Wall-Thickness & Foundry Maker's Mark Gate
    print("\n[5b] Minimum Structural Wall-Thickness & Foundry Maker's Mark Gate:")
    deck_roof_above_dt = spec.deck_slab_h - spec.dt_total_h  # 3.30 mm
    ear_radial_wall_bore = spec.leg_hub_r - spec.leg_bore_r  # 8.30 mm
    ear_radial_wall_hex = spec.leg_hub_r - (0.5 * spec.bolt_head_d + 0.40)  # 5.20 mm
    ear_axial_behind_pock = spec.ear_thick - (spec.bolt_head_h + 0.35)      # 3.45 mm
    leg_radial_wall_hub = spec.leg_hub_r - spec.leg_bore_r   # 8.30 mm
    mark_ok = spec.mark_width_mm >= 20.0
    walls_ok = (
        deck_roof_above_dt >= 3.0
        and ear_radial_wall_bore >= 4.5
        and ear_radial_wall_hex >= 4.5
        and ear_axial_behind_pock >= 3.0
        and leg_radial_wall_hub >= 6.0
        and mark_ok
    )
    wall_metrics = {
        "deck_roof_above_dovetail_mm": round(deck_roof_above_dt, 2),
        "clevis_ear_radial_wall_bore_mm": round(ear_radial_wall_bore, 2),
        "clevis_ear_radial_wall_hex_pocket_mm": round(ear_radial_wall_hex, 2),
        "clevis_ear_axial_wall_behind_hex_mm": round(ear_axial_behind_pock, 2),
        "support_leg_hub_radial_wall_mm": round(leg_radial_wall_hub, 2),
        "foundry_mark_width_mm": spec.mark_width_mm,
        "foundry_mark_PASS": mark_ok,
        "all_walls_PASS": walls_ok,
    }
    if not walls_ok:
        failures.append(f"WALL/MARK FAIL: {wall_metrics}")
    print(
        f"  [{'PASS' if walls_ok else 'FAIL'}] Deck roof={deck_roof_above_dt:.2f} mm | "
        f"Ear radial (bore/hex)={ear_radial_wall_bore:.2f}/{ear_radial_wall_hex:.2f} mm | "
        f"Ear axial={ear_axial_behind_pock:.2f} mm | Leg hub={leg_radial_wall_hub:.2f} mm | "
        f"COSPLAY/DAD 3D Shield={spec.mark_width_mm:.1f} mm"
    )

    # 6. Render 6-Panel Visual Audit Sheet (GPU-locked Blender Cycles)
    sheet_png = rev_dir / f"Geometry_Audit_6Panel_{spec.revision}.png"
    if render_sheet:
        print(f"\n[6] Rendering 6-Panel Blender Cycles Matte-Clay & Cutaway Audit Sheet -> {sheet_png.name} ...")
        render_audit_sheet_blender(rev_dir, spec, sheet_png)

    report = {
        "revision": spec.revision,
        "overall_PASS": len(failures) == 0,
        "failure_count": len(failures),
        "failures": failures,
        "dfam_parts": part_dfam,
        "assembled_clashes": clash_results,
        "kinematic_9pose": pose_results,
        "hirth_half_tooth_interlock_mm3": round(interlock_vol, 2),
        "insertion_sweep": {
            "front_lip_drop_max_mm3": round(lip_drop_max, 5),
            "front_lip_slide_max_mm3": round(lip_slide_max, 5),
            "front_lip_PASS": lip_path_ok,
            "leg_bracket_drop_max_mm3": round(brk_drop_max, 5),
            "leg_bracket_slide_max_mm3": round(brk_slide_max, 5),
            "leg_bracket_PASS": brk_path_ok,
        },
        "monitor_and_load_physics": kin,
        "structural_walls_and_mark": wall_metrics,
        "audit_sheet_png": str(sheet_png) if render_sheet else None,
    }
    (rev_dir / f"geometry_audit_{spec.revision}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"\n>>> [{spec.revision}] AUDIT SUMMARY: {'PASS (0 FAILURES)' if not failures else f'FAIL ({len(failures)} failures)'}")
    for f in failures:
        print(f"    !! {f}")
    return report


if __name__ == "__main__":
    rev = sys.argv[1] if len(sys.argv) > 1 else "R2"
    out_root = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "Monitor_Top_Shelf_Lab"
    spec = ShelfSpec(revision=rev)
    export_revision(spec, out_root, pose_alpha_deg=60.0)
    run_full_audit(spec, out_root, render_sheet=True)
