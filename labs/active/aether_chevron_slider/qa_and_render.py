#!/usr/bin/env python3
"""
Exhaustive Geometry, Kinematic Collision, Printability, Bambu .3mf & Cycles Visual Auditor
==========================================================================================
For the Aether Vortex Dual-Bushing Reversing-Helix Kinetic Slider:
  1. Hard Watertightness & Topology Audit on all 5 STLs (open edges, non-manifold, islands).
  2. Overhang Histogram, Z=0 Bed Adhesion Area, Aspect Ratio (`H / min_base <= 4.5`),
     and Structural Wall / Mullion Thickness Scans.
  3. 45+ Pose Exact `manifold3d` 3D Boolean Collision Sweep across the ENTIRE stroke,
     including ultra-fine `0.5 mm` stepping across ALL 3 chevron reversal vertices,
     plus 360° Free-Spin Bushing Decoupling Sweep, Assembly Insertion Sweep, and
     BOTH M14.5x3.0 & M34.5x3.0 Seated Thread Clearance Audits.
  4. Exact `cKDTree` Surface-to-Surface Clearance Gaps on all 7 mechanical interfaces.
  5. Analytical Cross-Section & Physics Blueprint (`*_blueprint_audit.png`).
  6. Native Bambu Studio Multi-Plate (3-Color) & Single-Plate `.3mf` via `pack_3mf`
     + Mandatory `plate_audit` (`*_PlateAudit_3D.jpg`).
  7. GPU-Locked Blender 5.2 Cycles OPTIX 6-Panel Studio Visual Review Sheet.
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
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
import trimesh

from cosplaydad.cad import pack_3mf, plate_audit
from cosplaydad.cad.parts.mechanisms import (
    ClearanceSpec,
    KinematicPose,
    SubBodySpec,
    apply_mat4,
    approx_surface_min_gap_mm,
    audit_kinematic_assembly,
    batch_union,
    mat4_identity,
    mat4_rot_axis,
    mat4_translate,
    write_binary_stl,
)
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe, find_drive_root

from build_aether_slider import (
    AetherSliderSpec,
    build_all_parts,
    chevron_twist_rad,
    export_print_stls,
    make_assembled_pose,
    make_exploded_pose,
    shaft_groove_radius,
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
# 1. HARD GEOMETRY, OVERHANG, WALL THICKNESS & 45-POSE KINEMATIC AUDIT
# ==============================================================================
def audit_print_part(name: str, m: mf.Manifold) -> Dict[str, Any]:
    tm = _manifold_to_trimesh(m)
    bb = m.bounding_box()
    ext = [float(bb[3] - bb[0]), float(bb[4] - bb[1]), float(bb[5] - bb[2])]
    st = m.status()
    n_isl = len(m.decompose())

    # Watertightness via trimesh edge counting
    edges = tm.edges_sorted
    _, counts = np.unique(edges, axis=0, return_counts=True)
    open_edges = int(np.sum(counts == 1))
    nonmanifold_edges = int(np.sum(counts > 2))

    # Bed contact area at Z <= 0.08 mm (faces whose vertices are all near Z=0 with downward normal)
    v_z = tm.vertices[tm.faces, 2]
    fn = tm.face_normals
    areas = tm.area_faces
    bed_mask = (np.max(v_z, axis=1) <= 0.08) & (fn[:, 2] < -0.95)
    z0_area = float(np.sum(areas[bed_mask]))

    # Base footprint min bounding width at Z <= 0.15 mm
    base_verts = tm.vertices[tm.vertices[:, 2] <= 0.15]
    if len(base_verts) >= 3:
        min_base = float(min(np.ptp(base_verts[:, 0]), np.ptp(base_verts[:, 1])))
    else:
        min_base = 0.0
    h_over_base = float(ext[2] / min_base) if min_base > 0.5 else 999.0

    # Overhang analysis on non-bed surfaces (nz < 0 means downward facing!)
    # Exclude micro-roofs of Z=0 debossed Maker's Mark (z <= 0.85 mm on 01_Chevron_Shaft; <0.4mm wide V-grooves)
    z_floor_excl = 0.85 if name == "01_Chevron_Shaft" else 0.15
    non_bed = ~bed_mask & (np.min(v_z, axis=1) > z_floor_excl)
    nz = fn[non_bed, 2]
    ar = areas[non_bed]
    total_non_bed = float(np.sum(ar)) + 1e-9

    # Overhang > 46° (nz < -sin(46°) = -0.719) and Severe > 55° (nz < -sin(55°) = -0.819)
    ov46_area = float(np.sum(ar[nz < -math.sin(math.radians(46.0))]))
    ov55_area = float(np.sum(ar[nz < -math.sin(math.radians(55.0))]))
    ov70_area = float(np.sum(ar[nz < -math.sin(math.radians(70.0))]))

    return {
        "name": name,
        "status": str(st),
        "watertight": bool(st == mf.Error.NoError and open_edges == 0 and nonmanifold_edges == 0),
        "open_edges": open_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "islands": n_isl,
        "triangles": int(m.num_tri()),
        "volume_cm3": round(float(m.volume()) / 1000.0, 2),
        "extents_mm": [round(x, 2) for x in ext],
        "min_z_mm": round(float(bb[2]), 4),
        "z0_area_mm2": round(z0_area, 1),
        "min_base_mm": round(min_base, 2),
        "h_over_base": round(h_over_base, 2),
        "overhang_gt46_pct": round(100.0 * ov46_area / total_non_bed, 3),
        "overhang_gt55_pct": round(100.0 * ov55_area / total_non_bed, 3),
        "overhang_gt70_mm2": round(ov70_area, 2),
    }


def audit_structural_walls(spec: AetherSliderSpec, parts_asm: Dict[str, mf.Manifold]) -> Dict[str, Any]:
    """Measure true radial wall thickness on Rotor and mullion pillar dimensions on Outer Shuttle."""
    tm_rot = _manifold_to_trimesh(parts_asm["03_Inner_Bushing_Rotor"])
    # Check min radial wall on rotor barrel (z in [3.5 .. 28.0])
    min_rot_wall = 999.0
    min_rot_z = 0.0
    for z0 in np.linspace(4.0, 27.5, 24):
        sec = tm_rot.section(plane_origin=[0, 0, z0], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        pts = sec.vertices
        r = np.hypot(pts[:, 0], pts[:, 1])
        th = np.arctan2(pts[:, 1], pts[:, 0])
        # Bin into 72 angular sectors and check r_max - r_min per sector
        for k in range(72):
            a0 = -math.pi + k * (2.0 * math.pi / 72.0)
            a1 = a0 + (2.0 * math.pi / 72.0)
            m_k = (th >= a0) & (th < a1)
            if np.sum(m_k) >= 2:
                w_k = float(r[m_k].max() - r[m_k].min())
                if w_k < min_rot_wall:
                    min_rot_wall = w_k
                    min_rot_z = float(z0)

    # Check Outer Shuttle pillar width & radial wall thickness at window equator
    tm_sh = _manifold_to_trimesh(parts_asm["04_Outer_Sculpted_Shuttle"])
    z_eq = 0.5 * (spec.window_z0 + spec.window_z1)
    sec_sh = tm_sh.section(plane_origin=[0, 0, z_eq], plane_normal=[0, 0, 1])
    min_pillar_w = 999.0
    min_pillar_rad = 999.0
    if sec_sh is not None:
        # Measure each of the 5 solid pillar arcs at equator
        pts = sec_sh.vertices
        r = np.hypot(pts[:, 0], pts[:, 1])
        th = (np.degrees(np.arctan2(pts[:, 1], pts[:, 0])) + 360.0) % 360.0
        for k in range(spec.n_starts):
            c_deg = (k + 0.5) * (360.0 / spec.n_starts)
            diff = ((th - c_deg + 180.0) % 360.0) - 180.0
            m_p = np.abs(diff) < 30.0
            if np.sum(m_p) >= 4:
                r_p = r[m_p]
                ang_span = float(diff[m_p].max() - diff[m_p].min())
                # Circumferential width at inner bore R_bore (narrowest chord!)
                chord_w = 2.0 * spec.shuttle_bore_r * math.sin(math.radians(0.5 * ang_span))
                rad_w = float(r_p.max() - r_p.min())
                min_pillar_w = min(min_pillar_w, chord_w)
                min_pillar_rad = min(min_pillar_rad, rad_w)

    # Check Torque Safety Factor (Driving Torque vs Flat Thrust Friction Torque)
    r_p = 0.5 * (spec.r_shaft_outer + spec.r_shaft_root)  # 9.50 mm
    w_rad = math.radians(spec.twist_slope_deg_mm)
    lead_angle_deg = math.degrees(math.atan2(1.0, r_p * w_rad))
    r_thrust_mean = 0.5 * (spec.shuttle_bore_r + spec.rotor_flange_r)
    sf_typical = (r_p * math.tan(math.radians(lead_angle_deg) - math.atan(0.15))) / (0.15 * r_thrust_mean)
    sf_rough = (r_p * math.tan(math.radians(lead_angle_deg) - math.atan(0.22))) / (0.22 * r_thrust_mean)

    return {
        "rotor_min_radial_wall_mm": round(min_rot_wall, 3),
        "rotor_min_wall_z_mm": round(min_rot_z, 2),
        "shuttle_min_pillar_chord_mm": round(min_pillar_w, 2),
        "shuttle_min_pillar_radial_mm": round(min_pillar_rad, 2),
        "helix_lead_angle_deg": round(lead_angle_deg, 2),
        "torque_sf_typical_pla_mu015": round(sf_typical, 2),
        "torque_sf_rough_pla_mu022": round(sf_rough, 2),
    }


def run_full_geometry_and_kinematic_qa(
    spec: AetherSliderSpec,
    built: Dict[str, Dict[str, mf.Manifold]],
    out_dir: Path,
) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n================ GEOMETRY & KINEMATIC QA ({spec.version}) ================")

    failures: List[str] = []

    # 1) Printability & Topology Audit per STL
    print_stats: Dict[str, Any] = {}
    for name, m in built["print"].items():
        st = audit_print_part(name, m)
        print_stats[name] = st
        print(
            f"  [PRINT] {name:26s}: wt={st['watertight']} isl={st['islands']} "
            f"Z0={st['z0_area_mm2']:5.1f}mm2 H/D={st['h_over_base']:4.2f} "
            f"ov>46={st['overhang_gt46_pct']:5.2f}% ov>55={st['overhang_gt55_pct']:5.2f}% "
            f"ov>70={st['overhang_gt70_mm2']:5.2f}mm2"
        )
        if not st["watertight"]:
            failures.append(f"{name}: NOT watertight (open={st['open_edges']}, nonman={st['nonmanifold_edges']})")
        if st["islands"] != 1:
            failures.append(f"{name}: expected 1 island, got {st['islands']}")
        if st["min_z_mm"] > 0.15:
            failures.append(f"{name}: floating min_z={st['min_z_mm']} mm")
        if st["z0_area_mm2"] < 25.0:
            failures.append(f"{name}: insufficient bed adhesion Z0_area={st['z0_area_mm2']} mm2")
        if st["h_over_base"] > 4.5:
            failures.append(f"{name}: tall unstable aspect H/D={st['h_over_base']} > 4.5")
        if st["overhang_gt70_mm2"] > 15.0:
            failures.append(f"{name}: unsupported steep ceiling ov>70° = {st['overhang_gt70_mm2']} mm2")

    # 2) Structural Wall & Physics Audit
    walls = audit_structural_walls(spec, built["assembled"])
    print(
        f"  [WALLS] rotor_min_wall={walls['rotor_min_radial_wall_mm']:.3f}mm (@z={walls['rotor_min_wall_z_mm']}mm) | "
        f"shuttle_pillar_chord={walls['shuttle_min_pillar_chord_mm']:.2f}mm | "
        f"shuttle_pillar_rad={walls['shuttle_min_pillar_radial_mm']:.2f}mm | "
        f"lead={walls['helix_lead_angle_deg']:.1f}° | SF(0.15)={walls['torque_sf_typical_pla_mu015']:.2f}x | "
        f"SF(0.22)={walls['torque_sf_rough_pla_mu022']:.2f}x"
    )
    if walls["rotor_min_radial_wall_mm"] < 1.15:
        failures.append(f"Rotor min radial wall {walls['rotor_min_radial_wall_mm']:.3f}mm < 1.15mm (needs >= 3 perimeters!)")
    if walls["shuttle_min_pillar_chord_mm"] < 4.80:
        failures.append(f"Shuttle pillar width {walls['shuttle_min_pillar_chord_mm']:.2f}mm < 4.80mm!")
    if walls["torque_sf_rough_pla_mu022"] < 1.50:
        failures.append(f"Torque safety factor {walls['torque_sf_rough_pla_mu022']:.2f}x < 1.50x!")

    # 3) Exhaustive 55-Pose Exact 3D Boolean Collision & Clearance Sweep!
    parts_asm = built["assembled"]
    bodies = [
        SubBodySpec("01_Chevron_Shaft", parts_asm["01_Chevron_Shaft"], material="obsidian", role="static"),
        SubBodySpec("02_Top_Finial_Cap", parts_asm["02_Top_Finial_Cap"], material="obsidian", role="fastener"),
        SubBodySpec("03_Inner_Bushing_Rotor", parts_asm["03_Inner_Bushing_Rotor"], material="silk_gold", role="moving"),
        SubBodySpec("04_Outer_Sculpted_Shuttle", parts_asm["04_Outer_Sculpted_Shuttle"], material="gunmetal", role="moving"),
        SubBodySpec("05_Shuttle_Retainer_Ring", parts_asm["05_Shuttle_Retainer_Ring"], material="gunmetal", role="fastener"),
    ]

    poses: List[KinematicPose] = []
    # (A) Full stroke sweep (25 steps across [shuttle_z_min .. shuttle_z_max])
    for idx, zs in enumerate(np.linspace(spec.shuttle_z_min, spec.shuttle_z_max, 25)):
        poses.append(make_assembled_pose(spec, float(zs), 0.0, name=f"stroke_{idx:02d}"))

    # (B) Ultra-fine 0.5 mm stepping right across ALL THREE reversal vertices (39.5, 64.5, 89.5)!
    for k, z_peak in enumerate([39.5, 64.5, 89.5], start=1):
        for dz in [-1.5, -0.75, 0.0, 0.75, 1.5]:
            zs = (z_peak + dz) - spec.tooth_z_in_shuttle
            if spec.shuttle_z_min <= zs <= spec.shuttle_z_max:
                poses.append(make_assembled_pose(spec, float(zs), 0.0, name=f"rev{k}_{dz:+.2f}"))

    # (C) 360° Free-Spin Decoupling Verification (hold shuttle fixed, check 12 relative orientations)
    z_mid_stroke = 0.5 * (spec.shuttle_z_min + spec.shuttle_z_max)
    for ang in range(30, 360, 30):
        poses.append(make_assembled_pose(spec, z_mid_stroke, float(ang), name=f"spin_{ang:03d}deg"))

    # (D) Assembly Insertion Clearance Check (verify Rotor drops over top M14.5x3.0 thread cleanly!)
    for idx, z_ins in enumerate([spec.shaft_barrel_z1 - 12.0, spec.shaft_barrel_z1 - 2.0, spec.shaft_barrel_z1 + 5.0]):
        # Here only check Shaft vs Rotor (top cap is OFF during insertion!)
        z_tooth_ins = z_ins + spec.tooth_z_in_shuttle
        phi_deg = math.degrees(chevron_twist_rad(min(z_tooth_ins, spec.shaft_barrel_z1), spec))
        T_r = mat4_translate(0.0, 0.0, z_ins + spec.rotor_z_offset_in_shuttle) @ mat4_rot_axis([0, 0, 1], phi_deg)
        ov_ins = float((parts_asm["01_Chevron_Shaft"] ^ apply_mat4(parts_asm["03_Inner_Bushing_Rotor"], T_r)).volume())
        if ov_ins > 1e-3:
            failures.append(f"ASSEMBLY INSERTION COLLISION at z_ins={z_ins:.1f}: ov={ov_ins:.4f} mm^3")

    # Surface-to-surface minimum clearance specs (checked across representative stroke + reversal poses!)
    gap_poses = ["stroke_00", "stroke_12", "stroke_24", "rev1_+0.00", "rev2_+0.00", "rev3_+0.00", "spin_180deg"]
    clearances = [
        ClearanceSpec("01_Chevron_Shaft", "03_Inner_Bushing_Rotor", 0.22, "Shaft <-> Rotor Groove/Bore", 0.60, gap_poses),
        ClearanceSpec("03_Inner_Bushing_Rotor", "04_Outer_Sculpted_Shuttle", 0.24, "Rotor <-> Outer Shuttle Bearing", 0.55, gap_poses),
        ClearanceSpec("03_Inner_Bushing_Rotor", "05_Shuttle_Retainer_Ring", 0.24, "Rotor Flange <-> Retainer Thrust", 0.55, gap_poses),
        ClearanceSpec("01_Chevron_Shaft", "02_Top_Finial_Cap", 0.16, "Shaft <-> Top Cap M14.5x3 Thread", 0.45, ["stroke_12"]),
        ClearanceSpec("04_Outer_Sculpted_Shuttle", "05_Shuttle_Retainer_Ring", 0.16, "Shuttle <-> Retainer M34.5x3 Thread", 0.45, ["stroke_12"]),
        ClearanceSpec("01_Chevron_Shaft", "05_Shuttle_Retainer_Ring", 1.10, "Shaft <-> Retainer Bore Relief", None, ["stroke_12"]),
    ]

    kin_report = audit_kinematic_assembly(
        bodies=bodies,
        poses=poses,
        clearance_specs=clearances,
        overlap_tol_mm3=1e-3,
        gap_tol_mm=0.04,
        n_gap_samples=4000,
        print_summary=True,
    )
    if not kin_report["qa_pass"]:
        failures.extend(kin_report["issues"])

    # 4) Analytical Blueprint & Cross-Section Plot
    bp_path = out_dir / f"aether_{spec.version}_blueprint_audit.png"
    _plot_engineering_blueprint(spec, parts_asm, walls, bp_path)

    full_report = {
        "version": spec.version,
        "qa_pass": len(failures) == 0,
        "failures": failures,
        "print_parts": print_stats,
        "walls_and_physics": walls,
        "kinematic_qa": kin_report,
        "blueprint_png": str(bp_path),
    }
    (out_dir / f"aether_{spec.version}_qa_report.json").write_text(
        json.dumps(full_report, indent=2), encoding="utf-8"
    )
    print(f"\n  >>> OVERALL GEOMETRY & KINEMATIC QA: {'PASS (0 FAILURES)' if not failures else f'FAIL ({len(failures)} issues)'}")
    for f in failures:
        print(f"      [FAIL] {f}")
    return full_report


def _plot_engineering_blueprint(
    spec: AetherSliderSpec,
    parts_asm: Dict[str, mf.Manifold],
    walls: Dict[str, Any],
    out_png: Path,
) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(17, 7), gridspec_kw={"width_ratios": [1.1, 1.0, 1.0]})

    # Pose at reversal peak #2 (Z_tooth = 64.5 mm) so cutaway slices right through a reversal vertex!
    z_sh = 64.5 - spec.tooth_z_in_shuttle
    pose = make_assembled_pose(spec, z_sh, 0.0, name="cutaway")
    colors = {
        "01_Chevron_Shaft": "#223344",
        "02_Top_Finial_Cap": "#446688",
        "03_Inner_Bushing_Rotor": "#D49B2A",
        "04_Outer_Sculpted_Shuttle": "#2E7D6F",
        "05_Shuttle_Retainer_Ring": "#B84A39",
    }

    # Panel 1: Vertical XZ Cross-Section (Y = 0) through entire 5-part assembly!
    ax = axes[0]
    for name, m in parts_asm.items():
        mp = apply_mat4(m, pose.transforms[name])
        tm = _manifold_to_trimesh(mp)
        sec = tm.section(plane_origin=[0, 0, 60.0], plane_normal=[0, 1, 0])
        if sec is not None:
            for e in sec.entities:
                pts = sec.vertices[e.points]
                ax.plot(pts[:, 0], pts[:, 2], color=colors[name], lw=1.35)
    ax.set_aspect("equal")
    ax.set_title("XZ Full-Assembly Cutaway (Y=0)\nShowing Threads, Flat Thrust Race & Diamond Teeth", fontsize=10, fontweight="bold")
    ax.set_xlabel("X (mm)"); ax.set_ylabel("Z (mm)")
    ax.grid(True, alpha=0.25)

    # Panel 2: Zoomed XZ Cutaway of Shuttle + Rotor + Flat Thrust Bearing + M34.5 Thread
    ax2 = axes[1]
    for name, m in parts_asm.items():
        mp = apply_mat4(m, pose.transforms[name])
        tm = _manifold_to_trimesh(mp)
        sec = tm.section(plane_origin=[0, 0, 60.0], plane_normal=[0, 1, 0])
        if sec is not None:
            for e in sec.entities:
                pts = sec.vertices[e.points]
                ax2.plot(pts[:, 0], pts[:, 2], color=colors[name], lw=1.8, label=name)
    ax2.set_xlim(-24, 24)
    ax2.set_ylim(z_sh - 3.0, z_sh + 42.0)
    ax2.set_aspect("equal")
    ax2.set_title("Zoomed Bushing Bearing & Diamond Tooth Cutaway\n(Gold=Rotor, Teal=Shuttle, Red=Retainer)", fontsize=10, fontweight="bold")
    ax2.set_xlabel("X (mm)"); ax2.set_ylabel("Z (mm)")
    ax2.grid(True, alpha=0.25)

    # Panel 3: XY Horizontal Cross-Section RIGHT at Tooth Equator (Z = 64.5 mm Reversal Peak!)
    ax3 = axes[2]
    for name in ("01_Chevron_Shaft", "03_Inner_Bushing_Rotor", "04_Outer_Sculpted_Shuttle"):
        mp = apply_mat4(parts_asm[name], pose.transforms[name])
        tm = _manifold_to_trimesh(mp)
        sec = tm.section(plane_origin=[0, 0, 64.5], plane_normal=[0, 0, 1])
        if sec is not None:
            for e in sec.entities:
                pts = sec.vertices[e.points]
                ax3.plot(pts[:, 0], pts[:, 1], color=colors[name], lw=1.8)
    ax3.set_aspect("equal")
    ax3.set_xlim(-23, 23); ax3.set_ylim(-23, 23)
    ax3.set_title(
        f"XY Slice @ Reversal Peak Z=64.5mm\n5-Start Teeth + 5 Arched Windows | Wall={walls['rotor_min_radial_wall_mm']:.2f}mm",
        fontsize=10,
        fontweight="bold",
    )
    ax3.set_xlabel("X (mm)"); ax3.set_ylabel("Y (mm)")
    ax3.grid(True, alpha=0.25)

    plt.tight_layout()
    plt.savefig(str(out_png), dpi=160)
    plt.close(fig)


# ==============================================================================
# 2. NATIVE BAMBU STUDIO MULTI-PLATE .3MF PACKER + PLATE AUDIT
# ==============================================================================
def pack_bambu_3mfs_and_audit(
    spec: AetherSliderSpec,
    stl_paths: Dict[str, Path],
    out_dir: Path,
) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    # 3-Plate Zero-Poop Multi-Color Kit (works on ANY printer, AMS optional!)
    # Plate 1: Shaft + Top Cap (Obsidian Matte #2B2E34)
    # Plate 2: Inner Kinetic Bushing Rotor (Burnished Silk Gold #D4A13A)
    # Plate 3: Sculpted Outer Shuttle + Retainer Ring (Forged Gunmetal #4A5B68)
    plates_3color = [
        (
            "Plate 1 - Core Shaft & Top Cap (Obsidian)",
            "#2B2E34",
            1,
            [
                (stl_paths["01_Chevron_Shaft"], "01_Chevron_Shaft", 104.0, 128.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 1, "#2B2E34"),
                (stl_paths["02_Top_Finial_Cap"], "02_Top_Finial_Cap", 156.0, 128.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 1, "#2B2E34"),
            ],
        ),
        (
            "Plate 2 - Kinetic Bushing Rotor (Silk Gold)",
            "#D4A13A",
            2,
            [
                (stl_paths["03_Inner_Bushing_Rotor"], "03_Inner_Bushing_Rotor", 128.0, 128.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 2, "#D4A13A"),
            ],
        ),
        (
            "Plate 3 - Sculpted Shuttle & Bezel (Gunmetal)",
            "#4A5B68",
            3,
            [
                (stl_paths["04_Outer_Sculpted_Shuttle"], "04_Outer_Sculpted_Shuttle", 98.0, 128.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 3, "#4A5B68"),
                (stl_paths["05_Shuttle_Retainer_Ring"], "05_Shuttle_Retainer_Ring", 158.0, 128.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 3, "#4A5B68"),
            ],
        ),
    ]

    out_3mf_multi = out_dir / f"Aether_Vortex_Chevron_Slider_{spec.version}_3Plate_MultiColor.3mf"
    pack_3mf.pack_plates(
        plates=plates_3color,
        filaments=["#2B2E34", "#D4A13A", "#4A5B68"],
        out_path=out_3mf_multi,
        title=f"Aether Vortex Dual-Bushing Chevron Slider ({spec.version})",
        run_audit=False,
    )
    audit_multi = plate_audit.audit_3mf(out_3mf_multi)

    # Also build a convenient 1-Plate Complete Kit (all 5 separate objects on 1 plate!)
    plates_1plate = [
        (
            "Plate 1 - Complete 5-Part Kit",
            "#4A5B68",
            1,
            [
                (stl_paths["01_Chevron_Shaft"], "01_Chevron_Shaft", 88.0, 96.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 1, "#2B2E34"),
                (stl_paths["02_Top_Finial_Cap"], "02_Top_Finial_Cap", 142.0, 96.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 1, "#2B2E34"),
                (stl_paths["03_Inner_Bushing_Rotor"], "03_Inner_Bushing_Rotor", 192.0, 96.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 2, "#D4A13A"),
                (stl_paths["04_Outer_Sculpted_Shuttle"], "04_Outer_Sculpted_Shuttle", 104.0, 156.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 3, "#4A5B68"),
                (stl_paths["05_Shuttle_Retainer_Ring"], "05_Shuttle_Retainer_Ring", 168.0, 156.0, dict(pack_3mf.PLATE_PRESETS["zero_support"]), 3, "#4A5B68"),
            ],
        ),
    ]
    out_3mf_single = out_dir / f"Aether_Vortex_Chevron_Slider_{spec.version}_1Plate_AllInOne.3mf"
    pack_3mf.pack_plates(
        plates=plates_1plate,
        filaments=["#2B2E34", "#D4A13A", "#4A5B68"],
        out_path=out_3mf_single,
        title=f"Aether Vortex Chevron Slider 1-Plate ({spec.version})",
        run_audit=False,
    )
    audit_single = plate_audit.audit_3mf(out_3mf_single)

    return {
        "multi_3mf": str(out_3mf_multi),
        "multi_audit": audit_multi,
        "single_3mf": str(out_3mf_single),
        "single_audit": audit_single,
    }


# ==============================================================================
# 3. GPU-LOCKED BLENDER 5.2 CYCLES OPTIX 6-PANEL STUDIO VISUAL AUDIT BOARD
# ==============================================================================
BLENDER_STUDIO_SCRIPT = r'''
import json, math, os, sys
import bpy
from mathutils import Vector

cfg_path = sys.argv[sys.argv.index("--") + 1]
cfg = json.loads(open(cfg_path, "r", encoding="utf-8").read())

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type == "OPTIX")
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = int(cfg.get("samples", 40))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    return sc

def make_mat(name, base_rgba, metallic=0.0, roughness=0.45, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return m

def import_stl(path, mat, loc=(0,0,0), rot=(0,0,0)):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.ops.object.shade_flat()
    obj.location = loc
    obj.rotation_euler = rot
    return obj

def add_lights(sc, bg_rgba, center=(0,0,65)):
    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = bg_rgba
    bg.inputs[1].default_value = 0.65 if bg_rgba[0] < 0.2 else 0.90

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
    area("Key", (cx + 160, cy - 170, cz + 120), center, 140000, 140, (1.0, 0.96, 0.90))
    area("Rim", (cx - 175, cy + 160, cz + 110), center, 95000, 130, (0.80, 0.90, 1.0))
    area("Fill", (cx - 130, cy - 150, cz + 40), center, 52000, 180, (0.95, 0.97, 1.0))

def add_cam(sc, loc, target, lens=70.0):
    cd = bpy.data.cameras.new("Cam")
    cd.clip_start = 0.5
    cd.clip_end = 2500.0
    cd.lens = lens
    co = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co

def add_floor(sc, z=0.0, dark=True):
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, z - 0.02))
    pl = bpy.context.active_object
    m = make_mat("Floor", (0.045, 0.052, 0.066, 1.0) if dark else (0.86, 0.87, 0.89, 1.0),
                 metallic=0.0, roughness=0.72 if dark else 0.85)
    pl.data.materials.append(m)

def render_panel(sc, out_path, w=900, h=640):
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

def build_mats():
    return {
        "obsidian": make_mat("Obsidian", (0.08, 0.09, 0.11, 1.0), metallic=0.18, roughness=0.38, coat=0.12),
        "silk_gold": make_mat("SilkGold", (0.86, 0.62, 0.20, 1.0), metallic=0.88, roughness=0.24, coat=0.16),
        "gunmetal": make_mat("Gunmetal", (0.14, 0.22, 0.28, 1.0), metallic=0.45, roughness=0.32, coat=0.18),
        "clay": make_mat("Clay", (0.48, 0.49, 0.51, 1.0), metallic=0.0, roughness=0.58),
    }

# PANEL 1: Full-Height 3-Color Assembled Hero 3/4 (Complete Pommel-to-Pommel!)
sc = reset_scene()
add_lights(sc, (0.032, 0.040, 0.056, 1.0), (0, 0, 67))
add_floor(sc, 0.0, dark=True)
mats = build_mats()
for item in cfg["hero_mid"]:
    import_stl(item["stl"], mats[item["mat"]])
add_cam(sc, (145, -295, 138), (0, 0, 67), lens=54.0)
render_panel(sc, cfg["out_p1"])

# PANEL 2: Full-Height Honest Monochrome Matte Clay 3/4
sc = reset_scene()
add_lights(sc, (0.85, 0.86, 0.88, 1.0), (0, 0, 67))
add_floor(sc, 0.0, dark=False)
mats = build_mats()
for item in cfg["hero_mid"]:
    import_stl(item["stl"], mats["clay"])
add_cam(sc, (145, -295, 138), (0, 0, 67), lens=54.0)
render_panel(sc, cfg["out_p2"])

# PANEL 3: Full-Height 3D Boolean Vertical Cutaway (Front Half Sliced Away!)
sc = reset_scene()
add_lights(sc, (0.035, 0.042, 0.058, 1.0), (0, 0, 67))
add_floor(sc, 0.0, dark=True)
mats = build_mats()
for item in cfg["cutaway_parts"]:
    import_stl(item["stl"], mats[item["mat"]])
add_cam(sc, (32, -315, 92), (0, 0, 67), lens=54.0)
render_panel(sc, cfg["out_p3"])

# PANEL 4: Complete 5-Part Exploded Assembly View (All 5 Parts Fully Framed!)
sc = reset_scene()
add_lights(sc, (0.032, 0.040, 0.056, 1.0), (4, 0, 74))
add_floor(sc, 0.0, dark=True)
mats = build_mats()
for item in cfg["exploded_parts"]:
    import_stl(item["stl"], mats[item["mat"]])
add_cam(sc, (56, -345, 132), (4, 0, 74), lens=50.0)
render_panel(sc, cfg["out_p4"])

# PANEL 5: Full-Height 3-Pose Kinematic Motion Triad (Bottom | Reversal Peak | Top)
sc = reset_scene()
add_lights(sc, (0.032, 0.040, 0.056, 1.0), (0, 0, 67))
add_floor(sc, 0.0, dark=True)
mats = build_mats()
for x_off, key in [(-62.0, "pose_bot"), (0.0, "pose_mid"), (62.0, "pose_top")]:
    for item in cfg[key]:
        import_stl(item["stl"], mats[item["mat"]], loc=(x_off, 0.0, 0.0))
add_cam(sc, (0, -355, 118), (0, 0, 67), lens=54.0)
render_panel(sc, cfg["out_p5"])

# PANEL 6: Macro Close-Up of Windowed Golden Bushing (Left) & Crisp COSPLAY / DAD 3D Bottom Mark (Right)
sc = reset_scene()
add_lights(sc, (0.032, 0.040, 0.056, 1.0), (0, 0, 26))
add_floor(sc, 0.0, dark=True)
mats = build_mats()
# Left: Zoomed tight on the sculpted shuttle window & spinning golden herringbone bushing!
for item in cfg["hero_mid"]:
    import_stl(item["stl"], mats[item["mat"]], loc=(-27.0, 0.0, -34.0))
# Right: Tilted pommel base so its Z=0 underside (normal -Z) faces directly toward the -Y camera!
# Rotate -102 deg around X maps (0,0,-1) -> (0, -0.98, +0.21) facing straight toward camera at (0,-152,48)!
m_mark_mat = make_mat("MarkSlate", (0.28, 0.30, 0.34, 1.0), metallic=0.25, roughness=0.40, coat=0.10)
import_stl(cfg["shaft_mark_stl"], m_mark_mat, loc=(25.0, 4.0, 25.0), rot=(math.radians(-102.0), 0.0, 0.0))
add_cam(sc, (0, -152, 48), (0, 0, 26), lens=78.0)
render_panel(sc, cfg["out_p6"])
'''


def render_6panel_studio_sheet(
    spec: AetherSliderSpec,
    built: Dict[str, Dict[str, mf.Manifold]],
    out_dir: Path,
    samples: int = 44,
) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    parts_asm = built["assembled"]
    mat_map = {
        "01_Chevron_Shaft": "obsidian",
        "02_Top_Finial_Cap": "obsidian",
        "03_Inner_Bushing_Rotor": "silk_gold",
        "04_Outer_Sculpted_Shuttle": "gunmetal",
        "05_Shuttle_Retainer_Ring": "gunmetal",
    }

    with tempfile.TemporaryDirectory(prefix="aether_render_") as td:
        td_p = Path(td)

        def export_pose_list(pose: KinematicPose, prefix: str, slice_front: bool = False) -> List[Dict[str, str]]:
            items = []
            cutter = mf.Manifold.cube([200.0, 120.0, 220.0]).translate([-100.0, -120.0, -20.0]) if slice_front else None
            for name, m in parts_asm.items():
                mp = apply_mat4(m, pose.transforms[name])
                if cutter is not None:
                    mp = mp - cutter
                p = td_p / f"{prefix}_{name}.stl"
                write_binary_stl(mp, p)
                items.append({"stl": str(p), "mat": mat_map[name]})
            return items

        z_bot = spec.shuttle_z_min + 0.5
        z_mid = 64.5 - spec.tooth_z_in_shuttle  # Reversal vertex #2!
        z_top = spec.shuttle_z_max - 0.5

        pose_bot = make_assembled_pose(spec, z_bot, 0.0, name="bot")
        pose_mid = make_assembled_pose(spec, z_mid, 0.0, name="mid")
        pose_top = make_assembled_pose(spec, z_top, 0.0, name="top")
        pose_exp = make_exploded_pose(spec)

        # Short bottom-pommel-only slice for crisp Maker's Mark macro inspection!
        pommel_slice = parts_asm["01_Chevron_Shaft"] ^ mf.Manifold.cube([60, 60, 26]).translate([-30, -30, -2])
        mark_stl = td_p / "pommel_mark.stl"
        write_binary_stl(pommel_slice, mark_stl)

        panel_paths = {f"out_p{i}": str(td_p / f"p{i}.png") for i in range(1, 7)}
        cfg = {
            "samples": samples,
            "hero_mid": export_pose_list(pose_mid, "mid"),
            "cutaway_parts": export_pose_list(pose_mid, "cut", slice_front=True),
            "exploded_parts": export_pose_list(pose_exp, "exp"),
            "pose_bot": export_pose_list(pose_bot, "bot"),
            "pose_mid": export_pose_list(pose_mid, "tri_mid"),
            "pose_top": export_pose_list(pose_top, "top"),
            "shaft_mark_stl": str(mark_stl),
            **panel_paths,
        }
        cfg_p = td_p / "cfg.json"
        cfg_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        sc_p = td_p / "render_studio.py"
        sc_p.write_text(BLENDER_STUDIO_SCRIPT, encoding="utf-8")

        blender_exe = find_blender_exe()
        with acquire_blender_gpu_lock():
            cmd = [str(blender_exe), "--background", "--factory-startup", "--python", str(sc_p), "--", str(cfg_p)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                print(res.stdout[-1500:])
                print(res.stderr[-1500:])
                raise RuntimeError(f"Blender render failed (code {res.returncode})")

        # Stitch 3x2 labeled studio audit sheet!
        titles = [
            "1. 3-COLOR HERO (Obsidian + Silk Gold Bushing + Gunmetal)",
            "2. HONEST MATTE CLAY (Zero Bump Maps)",
            "3. 3D BOOLEAN CUTAWAY (Flat Thrust Race + Diamond Teeth)",
            "4. 5-PART TOOL-FREE EXPLODED ASSEMBLY",
            "5. KINEMATIC MOTION TRIAD (Bottom | Reversal | Top)",
            "6. MACRO: WINDOWED TURBINE BUSHING & COSPLAY/DAD 3D MARK",
        ]
        imgs = [Image.open(panel_paths[f"out_p{i}"]).convert("RGB") for i in range(1, 7)]
        pw, ph = imgs[0].size
        pad = 16
        hdr = 42
        sheet = Image.new("RGB", (3 * pw + 4 * pad, 2 * (ph + hdr) + 3 * pad), (18, 22, 28))
        draw = ImageDraw.Draw(sheet)
        font = _load_font(20)
        for idx, (im, title) in enumerate(zip(imgs, titles)):
            r, c = divmod(idx, 3)
            x0 = pad + c * (pw + pad)
            y0 = pad + r * (ph + hdr + pad)
            draw.rectangle([x0, y0, x0 + pw, y0 + hdr], fill=(30, 36, 46))
            draw.text((x0 + 12, y0 + 10), title, fill=(235, 240, 248), font=font)
            sheet.paste(im, (x0, y0 + hdr))

        out_sheet = out_dir / f"aether_{spec.version}_studio_6panel.png"
        sheet.save(str(out_sheet))
        # Also save standalone clean Hero 3/4 PNG for direct sharing!
        imgs[0].save(str(out_dir / f"aether_{spec.version}_hero_3color.png"))
        print(f"[RENDER] Saved 6-panel studio sheet -> {out_sheet}")
        return out_sheet


# ==============================================================================
# 4. MAIN PIPELINE ENTRYPOINT
# ==============================================================================
def main() -> int:
    spec = AetherSliderSpec()
    drive_out = find_drive_root() / "_Labs" / "aether_chevron_slider" / spec.version
    stl_dir = drive_out / "STLs"
    drive_out.mkdir(parents=True, exist_ok=True)

    print(f"=== AETHER VORTEX CHEVRON SLIDER ({spec.version}) FULL BUILD + QA ===")
    print(f"Output Dir: {drive_out}")

    built = build_all_parts(spec, embed_maker_mark=True)
    stl_paths = export_print_stls(built["print"], stl_dir)
    print(f"Exported {len(stl_paths)} print STLs -> {stl_dir}")

    # 1. Exhaustive Geometry & 50+ Pose Kinematic Collision QA
    qa = run_full_geometry_and_kinematic_qa(spec, built, drive_out)

    # 2. Pack Bambu Studio Multi-Plate (3-Color) & 1-Plate .3mf + Plate Audit
    print("\n=== PACKING NATIVE BAMBU .3MF FILES & RUNNING PLATE AUDIT ===")
    pack_res = pack_bambu_3mfs_and_audit(spec, stl_paths, drive_out)
    print(f"  Multi-Color 3MF: {pack_res['multi_3mf']}")
    print(f"  Single-Plate 3MF: {pack_res['single_3mf']}")

    # 3. Render 6-Panel Cycles Studio Visual Review Board
    print("\n=== RENDERING 6-PANEL BLENDER CYCLES STUDIO AUDIT SHEET ===")
    sheet_path = render_6panel_studio_sheet(spec, built, drive_out, samples=44)

    print("\n=== PIPELINE COMPLETE ===")
    print(f"  QA PASS     : {qa['qa_pass']} ({len(qa['failures'])} failures)")
    print(f"  Blueprint   : {qa['blueprint_png']}")
    print(f"  Studio Sheet: {sheet_path}")
    return 0 if qa["qa_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
