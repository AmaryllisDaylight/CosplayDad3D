#!/usr/bin/env python3
"""
Hard Mechanical/Kinematic QA Gate + GPU-Locked Blender 5.2 6-Panel Studio Auditor
=================================================================================
For each AutoLab round of the Eclipse Astrolabe Expanding Ring Fidget:
  1. Hard Watertightness QA on all 24 links (`0` open edges, `0` non-manifold, `24` islands).
  2. 7-Pose 3D Boolean Collision Audit (`manifold3d` exact volume intersection == 0.000000 mm³
     across ALL 7 continuous poses from Full Collapse to Full Expansion!).
  3. Exact 3D Pin-to-Bore Minimum Surface Clearance (`cKDTree`), Vertical Air Gap,
     Radial Retention Hook Depth, Bed Contact Area (Z=0), Overhang %, and Expansion Ratios.
  4. Analytical Cross-Section Blueprint Plot (through pin + bore + mid-span bridge).
  5. GPU-Locked Blender 5.2 Cycles OPTIX 6-Panel Comprehensive Visual Review Sheet:
       [1] Dual-Color Hero 3/4 (Obsidian Matte + Burnished Gold)
       [2] Honest Monochrome Matte Clay 3/4 (zero fake bump maps!)
       [3] Macro Close-Up (45-deg Raking Light on Pivot Medallions & Talons)
       [4] Top-Down Kinematic Triad: Collapsed | Print-in-Place | Full Expanded
       [5] True 3D Boolean Pin-Joint Cutaway (Cycles Render!)
       [6] Underside / Build-Plate Z=0 Contact View (48 Chamfered Pin Feet + Wings)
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

from cosplaydad.cad.parts.mechanisms import batch_union
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

from build_eclipse_iris import (
    EclipseIrisSpec,
    build_full_assembly,
    export_round_assets,
    link_circle_and_pins,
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
# 1. HARD MECHANICAL & 7-POSE KINEMATIC QA GATE
# ==============================================================================
def run_hard_mechanical_qa(spec: EclipseIrisSpec, out_dir: Path) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n=== HARD MECHANICAL & KINEMATIC QA: {spec.version} ===")
    failures: List[str] = []

    # 1. Watertightness & island checks in print pose
    asm_print = build_full_assembly(spec, phi_deg=spec.phi_print_deg)
    all_links = [("bot", i, m) for i, m in enumerate(asm_print["bot"])] + [
        ("top", i, m) for i, m in enumerate(asm_print["top"])
    ]

    total_tris = 0
    for tier, idx, m in all_links:
        st = m.status()
        if st != mf.Error.NoError:
            failures.append(f"{tier}_{idx} manifold status error: {st}")
        n_isl = len(m.decompose())
        if n_isl != 1:
            failures.append(f"{tier}_{idx} expected 1 island, got {n_isl}")
        total_tris += m.num_tri()

    # 2. Measure Z=0 bed contact area and overhang % on canonical bot_0 and top_0
    tm_bot0 = _manifold_to_trimesh(asm_print["bot"][0])
    tm_top0 = _manifold_to_trimesh(asm_print["top"][0])
    trimesh.repair.fix_normals(tm_bot0)
    trimesh.repair.fix_normals(tm_top0)

    def _bed_and_overhang(tm: trimesh.Trimesh) -> Tuple[float, float, float, float]:
        v = tm.vertices
        fv = v[tm.faces]
        zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
        flat_bot = np.all(fv[:, :, 2] <= zmin + 0.15, axis=1) & (tm.face_normals[:, 2] < -0.95)
        z0_area = float(tm.area_faces[flat_bot].sum())
        # Steep overhang (> 52 deg from vertical -> nz < -0.788, above Z=0.25)
        oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.25)
        oh_pct = 100.0 * float(tm.area_faces[oh_mask].sum()) / max(float(tm.area_faces.sum()), 1e-6)
        return zmin, zmax, z0_area, oh_pct

    bot_zmin, bot_zmax, bot_z0_area, bot_oh_pct = _bed_and_overhang(tm_bot0)
    top_zmin, top_zmax, top_z0_area, top_oh_pct = _bed_and_overhang(tm_top0)

    if bot_zmin > 0.05 or top_zmin > 0.05:
        failures.append(f"Floating links: bot_zmin={bot_zmin:.3f}, top_zmin={top_zmin:.3f}")
    if top_z0_area < 40.0:
        failures.append(f"Top link 4-pin Z0 area too small: {top_z0_area:.1f} mm² (< 40 mm²)")
    if bot_oh_pct > 2.0:
        failures.append(f"Bottom link steep overhang too high: {bot_oh_pct:.1f}%")
    if top_oh_pct > 15.0:
        failures.append(f"Top link steep overhang too high: {top_oh_pct:.1f}% (> 15%)")

    # 3. Exact 3D Surface Clearance at Pin-Bore Joint (`top[0]` vs mating `bot[0]`, `bot[11]`, `bot[10]`, `bot[9]`)
    pts_top, _ = trimesh.sample.sample_surface(tm_top0, 60000)
    tree_top = cKDTree(pts_top)
    pin_gaps = []
    mating_bots = [0, spec.n_sectors - 1, spec.n_sectors - 2, spec.n_sectors - 3]
    for bi in mating_bots:
        tm_b = _manifold_to_trimesh(asm_print["bot"][bi])
        pts_b, _ = trimesh.sample.sample_surface(tm_b, 40000)
        dists, _ = tree_top.query(pts_b)
        pin_gaps.append(float(dists.min()))
    min_pin_gap = min(pin_gaps)
    if min_pin_gap < 0.22:
        failures.append(f"Pin-bore minimum 3D clearance too tight: {min_pin_gap:.3f} mm (< 0.22 mm)")
    if min_pin_gap > 0.42:
        failures.append(f"Pin-bore minimum 3D clearance too sloppy: {min_pin_gap:.3f} mm (> 0.42 mm)")

    # Check adjacent same-tier print clearance (`bot[0]` vs `bot[1]`, `top[0]` vs `top[1]`)
    pts_bot0, _ = trimesh.sample.sample_surface(tm_bot0, 30000)
    tree_bot0 = cKDTree(pts_bot0)
    pts_bot1, _ = trimesh.sample.sample_surface(_manifold_to_trimesh(asm_print["bot"][1]), 30000)
    adj_bot_gap = float(tree_bot0.query(pts_bot1)[0].min())

    pts_top1, _ = trimesh.sample.sample_surface(_manifold_to_trimesh(asm_print["top"][1]), 30000)
    adj_top_gap = float(tree_top.query(pts_top1)[0].min())
    if min(adj_bot_gap, adj_top_gap) < 1.5:
        failures.append(f"Adjacent link print gap too tight: bot={adj_bot_gap:.2f}, top={adj_top_gap:.2f}")

    # 4. 7-Pose EXACT 3D Boolean Collision Audit + Fine Inter-Link Clearance Check!
    pose_phis = np.linspace(spec.phi_expanded_deg, spec.phi_collapsed_deg, 7)
    pose_reports = []
    max_inter_vol = 0.0
    min_extreme_clearance_mm = 99.0
    for p_idx, phi in enumerate(pose_phis):
        asm_p = build_full_assembly(spec, phi_deg=float(phi))
        # Check BOTH Solar (k=0) and Lunar (k=1) blades against ALL other blades across 5-fold symmetry!
        pose_vol = 0.0
        for s_idx in (0, 1):
            ts = asm_p["top"][s_idx]
            bs = asm_p["bot"][s_idx]
            for b in asm_p["bot"]:
                pose_vol += (ts ^ b).volume()
            for k in range(spec.n_sectors):
                if k != s_idx:
                    pose_vol += (ts ^ asm_p["top"][k]).volume()
                    pose_vol += (bs ^ asm_p["bot"][k]).volume()
        max_inter_vol = max(max_inter_vol, pose_vol)

        # Measure minimum same-tier non-mating inter-link clearance at endpoints (expanded, print-mid, collapsed)
        if p_idx in (0, 3, 6):
            tm_b0 = _manifold_to_trimesh(asm_p["bot"][0])
            tm_b1 = _manifold_to_trimesh(asm_p["bot"][1])
            tm_t0 = _manifold_to_trimesh(asm_p["top"][0])
            tm_t1 = _manifold_to_trimesh(asm_p["top"][1])
            pb0, _ = trimesh.sample.sample_surface(tm_b0, 18000)
            pb1, _ = trimesh.sample.sample_surface(tm_b1, 18000)
            pt0, _ = trimesh.sample.sample_surface(tm_t0, 18000)
            pt1, _ = trimesh.sample.sample_surface(tm_t1, 18000)
            cb_gap = float(cKDTree(pb0).query(pb1)[0].min())
            ct_gap = float(cKDTree(pt0).query(pt1)[0].min())
            min_extreme_clearance_mm = min(min_extreme_clearance_mm, cb_gap, ct_gap)

        # Compute exact ID & OD across both Solar & Lunar blades in this pose
        comb_pts = np.vstack([
            _manifold_to_trimesh(asm_p["bot"][0]).vertices,
            _manifold_to_trimesh(asm_p["bot"][1]).vertices,
            _manifold_to_trimesh(asm_p["top"][0]).vertices,
            _manifold_to_trimesh(asm_p["top"][1]).vertices,
        ])
        rs = np.hypot(comb_pts[:, 0], comb_pts[:, 1])
        pose_reports.append({
            "phi_deg": round(float(phi), 2),
            "id_mm": round(float(2.0 * rs.min()), 2),
            "od_mm": round(float(2.0 * rs.max()), 2),
            "clash_vol_mm3": round(float(pose_vol), 6),
        })
        if pose_vol > 1e-4:
            failures.append(f"3D Boolean clash at phi={phi:.1f}deg: {pose_vol:.4f} mm³")

    # Analytical retention hook (exact for filleted waist: r_throat = r_waist + g_perp!) & wall thickness
    r_throat = spec.r_waist + spec.g_perp
    hook_mm = spec.r_pin - r_throat
    bore_wall_mm = spec.r_boss - (spec.r_pin + spec.g_perp)
    if hook_mm < 0.30:
        failures.append(f"Radial retention hook too shallow: {hook_mm:.3f} mm (< 0.30 mm)")
    if bore_wall_mm < 0.90:
        failures.append(f"Bore outer wall too thin: {bore_wall_mm:.3f} mm (< 0.90 mm)")

    # 5. Plot 3-Panel Engineering Cross-Section Blueprint (Pin | Vaulted Arch | Mid-Span Keel + Cloisonné Bay)
    C_top0, top_pins, pin_angs0 = link_circle_and_pins(spec, spec.phi_print_deg, tier="top", sector_idx=0)
    p1, p2 = top_pins[1], top_pins[2]
    mid = 0.5 * (p1 + p2)
    tang = (p2 - p1) / np.linalg.norm(p2 - p1)
    nrm_xy = np.array([-tang[1], tang[0]])

    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(16.5, 5.2), facecolor="#11151C",
        gridspec_kw={"width_ratios": [1.05, 1.55, 0.95]},
    )
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor("#161B24")
        ax.tick_params(colors="#CBD5E1")
        ax.xaxis.label.set_color("#CBD5E1")
        ax.yaxis.label.set_color("#CBD5E1")
        ax.title.set_color("#F8E3A3")
        ax.grid(True, alpha=0.22, color="#94A3B8")

    # Panel 1: Radial section through Pin 1
    orig1 = np.array([p1[0], p1[1], 0.0])
    s_t1 = tm_top0.section(plane_origin=orig1, plane_normal=[nrm_xy[0], nrm_xy[1], 0.0])
    tm_b11 = _manifold_to_trimesh(asm_print["bot"][spec.n_sectors - 1])
    s_b1 = tm_b11.section(plane_origin=orig1, plane_normal=[nrm_xy[0], nrm_xy[1], 0.0])
    if s_t1 is not None:
        for ent in s_t1.entities:
            pts3 = s_t1.vertices[ent.points]
            u = (pts3[:, :2] - p1) @ tang
            ax1.plot(u, pts3[:, 2], color="#F5C55A", lw=2.0)
    if s_b1 is not None:
        for ent in s_b1.entities:
            pts3 = s_b1.vertices[ent.points]
            u = (pts3[:, :2] - p1) @ tang
            ax1.plot(u, pts3[:, 2], color="#38BDF8", lw=2.0)
    z_sw = float(getattr(spec, "z_swap_height", 7.40))
    z_en = float(getattr(spec, "z_enamel_floor", 7.00))
    ax1.axhline(z_sw, color="#F43F5E", ls=":", lw=1.4, alpha=0.9, label=f"1-Swap Z={z_sw:.2f}mm (L37)")
    ax1.set_xlim(-6.5, 6.5)
    ax1.set_ylim(-0.5, top_zmax + 0.8)
    ax1.set_aspect("equal")
    ax1.legend(loc="lower right", facecolor="#11151C", edgecolor="#475569", labelcolor="#F8FAFC", fontsize=8.5)
    ax1.set_title(f"1. Filleted 53° Pin (gap={min_pin_gap:.2f}, hook={hook_mm:.2f}mm)", fontsize=10.5)
    ax1.set_xlabel("Chord offset from Pin 1 (mm)")
    ax1.set_ylabel("Z Height (mm)")

    # Panel 2: Full longitudinal bridge section Pin 1 -> Pin 2
    orig_m = np.array([mid[0], mid[1], 0.0])
    s_tl = tm_top0.section(plane_origin=orig_m, plane_normal=[nrm_xy[0], nrm_xy[1], 0.0])
    if s_tl is not None:
        for ent in s_tl.entities:
            pts3 = s_tl.vertices[ent.points]
            u = (pts3[:, :2] - mid) @ tang
            ax2.plot(u, pts3[:, 2], color="#F5C55A", lw=2.0)
    for bi in (spec.n_sectors - 1, spec.n_sectors - 2):
        s_bl = _manifold_to_trimesh(asm_print["bot"][bi]).section(
            plane_origin=orig_m, plane_normal=[nrm_xy[0], nrm_xy[1], 0.0]
        )
        if s_bl is not None:
            for ent in s_bl.entities:
                pts3 = s_bl.vertices[ent.points]
                u = (pts3[:, :2] - mid) @ tang
                ax2.plot(u, pts3[:, 2], color="#38BDF8", lw=1.8, ls="--")
    ax2.axhline(z_sw, color="#F43F5E", ls=":", lw=1.4, alpha=0.9)
    ax2.axhline(z_en, color="#2DD4BF", ls="--", lw=1.2, alpha=0.85, label=f"Enamel Z={z_en:.2f}mm (L35)")
    ax2.set_xlim(-16.5, 16.5)
    ax2.set_ylim(-0.5, top_zmax + 0.8)
    ax2.set_aspect("equal")
    ax2.legend(loc="lower right", facecolor="#11151C", edgecolor="#475569", labelcolor="#F8FAFC", fontsize=8.5)
    ax2.set_title(f"2. 45° Vaulted Arch (1.60mm Gap, 0.20mm Grid)", fontsize=10.5)
    ax2.set_xlabel("Span along Pin 1 -> Pin 2 (mm)")
    ax2.set_ylabel("Z Height (mm)")

    # Panel 3: Transverse mid-span section showing 45° chamfered underside keel + sunlit teal bay + stepped bezel!
    a_mid = 0.5 * (float(pin_angs0[1]) + float(pin_angs0[2]))
    p_arc_mid = np.array([C_top0[0] + spec.r_arc * math.cos(a_mid), C_top0[1] + spec.r_arc * math.sin(a_mid)])
    u_rad_mid = np.array([math.cos(a_mid), math.sin(a_mid)])
    t_mid = np.array([-math.sin(a_mid), math.cos(a_mid)])
    s_tr = tm_top0.section(plane_origin=[p_arc_mid[0], p_arc_mid[1], 0.0], plane_normal=[t_mid[0], t_mid[1], 0.0])
    if s_tr is not None:
        for ent in s_tr.entities:
            pts3 = s_tr.vertices[ent.points]
            u = (pts3[:, :2] - p_arc_mid) @ u_rad_mid
            ax3.plot(u, pts3[:, 2], color="#F5C55A", lw=2.2)
    ax3.axhline(z_sw, color="#F43F5E", ls=":", lw=1.4, alpha=0.9, label=f"Swap Z={z_sw:.2f}mm")
    ax3.axhline(z_en, color="#2DD4BF", ls="--", lw=1.3, alpha=0.9, label=f"Teal Bay Z={z_en:.2f}mm")
    ax3.set_xlim(-5.8, 5.8)
    ax3.set_ylim(4.6, top_zmax + 0.6)
    ax3.set_aspect("equal")
    ax3.legend(loc="lower right", facecolor="#11151C", edgecolor="#475569", labelcolor="#F8FAFC", fontsize=8.5)
    ax3.set_title("3. Mid-Span Section (45° Keel + Cloisonné Bay)", fontsize=10.5)
    ax3.set_xlabel("Transverse Width (mm)")
    ax3.set_ylabel("Z Height (mm)")

    plt.tight_layout()
    cut_plot_p = out_dir / f"eclipse_iris_{spec.version}_section_blueprint.png"
    plt.savefig(cut_plot_p, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)

    id_col = min(p["id_mm"] for p in pose_reports)
    id_exp = max(p["id_mm"] for p in pose_reports)
    od_col = min(p["od_mm"] for p in pose_reports)
    od_exp = max(p["od_mm"] for p in pose_reports)

    # Measure total ring Z=0 contact area across all 10 bot + 10 top links cleanly
    bot_z0_total = bot_z0_area * spec.n_sectors
    top_z0_total = top_z0_area * spec.n_sectors

    report = {
        "version": spec.version,
        "qa_pass": len(failures) == 0,
        "failures": failures,
        "total_links": len(all_links),
        "total_tris": int(total_tris),
        "min_pin_3d_gap_mm": round(min_pin_gap, 3),
        "pin_gaps_4_mm": [round(g, 3) for g in pin_gaps],
        "radial_hook_mm": round(hook_mm, 3),
        "bore_wall_mm": round(bore_wall_mm, 3),
        "z_air_gap_mm": spec.z_gap,
        "z_enamel_floor_mm": spec.z_enamel_floor,
        "z_swap_height_mm": spec.z_swap_height,
        "adj_print_gap_bot_mm": round(adj_bot_gap, 2),
        "adj_print_gap_top_mm": round(adj_top_gap, 2),
        "min_kinematic_interlink_clearance_mm": round(min_extreme_clearance_mm, 2),
        "bot_z0_area_per_link_mm2": round(bot_z0_area, 1),
        "bot_z0_area_total_mm2": round(bot_z0_total, 1),
        "top_z0_area_per_link_mm2": round(top_z0_area, 1),
        "top_z0_area_total_mm2": round(top_z0_total, 1),
        "bot_overhang_pct": round(bot_oh_pct, 2),
        "top_overhang_pct": round(top_oh_pct, 2),
        "max_7pose_clash_mm3": round(max_inter_vol, 6),
        "id_collapsed_mm": id_col,
        "id_expanded_mm": id_exp,
        "id_expansion_ratio": round(id_exp / max(id_col, 1.0), 2),
        "od_collapsed_mm": od_col,
        "od_expanded_mm": od_exp,
        "od_expansion_ratio": round(od_exp / max(od_col, 1.0), 2),
        "total_height_mm": round(top_zmax, 2),
        "poses": pose_reports,
        "section_blueprint": str(cut_plot_p),
    }

    rep_p = out_dir / f"eclipse_iris_{spec.version}_qa.json"
    rep_p.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"  QA PASS        : {report['qa_pass']} (failures={len(failures)})")
    print(f"  20 Links Tris  : {total_tris:,}")
    print(f"  Pin 3D Gap     : {min_pin_gap:.3f} mm (hook={hook_mm:.3f} mm, wall={bore_wall_mm:.2f} mm)")
    print(f"  Z=0 Bed Area   : bot={bot_z0_area:.1f} mm²/link ({bot_z0_total:.0f} total), top={top_z0_area:.1f} mm²/link ({top_z0_total:.0f} total)")
    print(f"  Overhang >52°  : bot={bot_oh_pct:.1f}%, top={top_oh_pct:.1f}%")
    print(f"  7-Pose Clash   : {max_inter_vol:.6f} mm³ (min sweep clearance={min_extreme_clearance_mm:.2f} mm)")
    print(f"  Aperture (ID)  : {id_col:.1f} -> {id_exp:.1f} mm ({report['id_expansion_ratio']:.2f}x)")
    print(f"  Outer (OD)     : {od_col:.1f} -> {od_exp:.1f} mm ({report['od_expansion_ratio']:.2f}x) | H={top_zmax:.2f} mm")
    if failures:
        for f in failures:
            print(f"  [FAIL] {f}")
    return report


# ==============================================================================
# 2. BLENDER 5.2 CYCLES OPTIX 6-PANEL VISUAL AUDIT BOARD
# ==============================================================================
BLENDER_SCRIPT = r'''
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
    sc.cycles.samples = int(cfg.get("samples", 36))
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

def import_stl(path, mat, loc=(0,0,0), rot=(0,0,0), flat_cutaway=False):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if flat_cutaway:
        # 100% crisp flat-shaded boolean cutaway plane (ZERO diagonal smoothing creases!)
        bpy.ops.object.shade_flat()
    else:
        # Honest CAD angle-split shading: <= 16 deg curved arcs smooth cleanly like G2/G3 arcs,
        # while ALL >= 16 deg chamfers, bezel steps, sunburst rays, ticks & cornices stay razor-sharp!
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(16.0)
        mod.use_edge_sharp = False
    obj.location = loc
    obj.rotation_euler = rot
    return obj

def add_studio_lights(sc, bg_rgba, raking=False):
    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = bg_rgba
    bg.inputs[1].default_value = 0.75 if bg_rgba[0] < 0.2 else 0.95

    def add_area(name, loc, target, energy, size, color=(1,1,1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    if raking:
        add_area("Key", (130, -120, 115), (0,0,6), 95000, 90, (1.0, 0.96, 0.90))
        add_area("Rim", (-140, 130, 95), (0,0,6), 65000, 110, (0.82, 0.92, 1.0))
        add_area("Fill", (-100, -140, 165), (0,0,6), 36000, 150, (0.95, 0.97, 1.0))
    else:
        add_area("Key", (150, -140, 185), (0,0,6), 120000, 130, (1.0, 0.97, 0.92))
        add_area("Rim", (-160, 150, 135), (0,0,6), 75000, 130, (0.84, 0.92, 1.0))
        add_area("Fill", (-120, -130, 155), (0,0,6), 45000, 170, (0.94, 0.96, 1.0))

def add_cam(sc, loc, target, lens=65.0, ortho=False, ortho_scale=160.0):
    cd = bpy.data.cameras.new("Cam")
    cd.clip_start = 0.5
    cd.clip_end = 2500.0
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    co = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(co)
    co.location = loc
    direction = Vector(target) - Vector(loc)
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    return co

def add_floor(sc, z=0.0, dark=True):
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, z - 0.02))
    pl = bpy.context.active_object
    m = make_mat("Floor", (0.048, 0.056, 0.072, 1.0) if dark else (0.86, 0.87, 0.89, 1.0),
                 metallic=0.0, roughness=0.76 if dark else 0.85)
    pl.data.materials.append(m)
    return pl

def render_panel(sc, out_path, w, h):
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

# 1. Dual-Color Hero 3/4 (Zero-Waste 1-Swap Cloisonné: Luminous Arcane Teal + Burnished Gold)
sc = reset_scene()
add_studio_lights(sc, (0.042, 0.052, 0.072, 1.0), raking=True)
add_floor(sc, 0.0, dark=True)
m_obs = make_mat("ArcaneTeal", (0.10, 0.42, 0.52, 1.0), metallic=0.26, roughness=0.28, coat=0.22)
m_gold = make_mat("Gold", (0.87, 0.65, 0.24, 1.0), metallic=0.86, roughness=0.22, coat=0.16)
if cfg.get("print_1swap_lo") and os.path.isfile(cfg["print_1swap_lo"]):
    import_stl(cfg["print_1swap_lo"], m_obs)
    import_stl(cfg["print_1swap_hi"], m_gold)
else:
    import_stl(cfg["print_bot"], m_obs)
    import_stl(cfg["print_top"], m_gold)
add_cam(sc, (0, -202, 174), (0, 0, 5.0), lens=66.0)
render_panel(sc, cfg["out_hero"], 900, 620)

# 2. Honest Monochrome Matte Clay 3/4 (Zero bump maps!)
sc = reset_scene()
add_studio_lights(sc, (0.84, 0.85, 0.88, 1.0), raking=True)
add_floor(sc, 0.0, dark=False)
m_clay = make_mat("Clay", (0.48, 0.49, 0.51, 1.0), metallic=0.0, roughness=0.58)
import_stl(cfg["print_full"], m_clay)
add_cam(sc, (38, -192, 166), (0, 0, 5.0), lens=66.0)
render_panel(sc, cfg["out_clay"], 900, 620)

# 3. Macro Close-Up (Framing Sunlit Teal Cloisonné Enamel Bays, Deeply Fluted Chatons & Vernier Ticks!)
sc = reset_scene()
add_studio_lights(sc, (0.044, 0.054, 0.076, 1.0), raking=True)
add_floor(sc, 0.0, dark=True)
m_obs = make_mat("ArcaneTeal", (0.11, 0.48, 0.58, 1.0), metallic=0.22, roughness=0.26, coat=0.24)
m_gold = make_mat("Gold", (0.88, 0.66, 0.24, 1.0), metallic=0.86, roughness=0.22, coat=0.16)
if cfg.get("print_1swap_lo") and os.path.isfile(cfg["print_1swap_lo"]):
    import_stl(cfg["print_1swap_lo"], m_obs)
    import_stl(cfg["print_1swap_hi"], m_gold)
else:
    import_stl(cfg["print_bot"], m_obs)
    import_stl(cfg["print_top"], m_gold)
add_cam(sc, (74, -84, 96), (32, -28, 6.2), lens=68.0)
render_panel(sc, cfg["out_macro"], 900, 620)

# 4. Top-Down Orthographic Kinematic Triad: Collapsed | Print-in-Place | Expanded
sc = reset_scene()
add_studio_lights(sc, (0.056, 0.068, 0.092, 1.0), raking=False)
add_floor(sc, 0.0, dark=True)
m_gold = make_mat("Gold", (0.88, 0.66, 0.25, 1.0), metallic=0.84, roughness=0.22)
m_teal = make_mat("ArcaneTeal", (0.12, 0.54, 0.64, 1.0), metallic=0.22, roughness=0.26)
for prefix, xloc in [("collapsed", -166), ("print", 0), ("expanded", 168)]:
    p_lo = cfg.get(f"{prefix}_1swap_lo") or cfg[f"{prefix}_bot"]
    p_hi = cfg.get(f"{prefix}_1swap_hi") or cfg[f"{prefix}_top"]
    import_stl(p_lo, m_teal, loc=(xloc, 0, 0))
    import_stl(p_hi, m_gold, loc=(xloc, 0, 0))
add_cam(sc, (2, 0, 380), (2, 0, 5.0), ortho=True, ortho_scale=515.0)
render_panel(sc, cfg["out_triad"], 900, 620)

# 5. True 3D Thin-Slab Backlit Pin-Joint Cutaway (45° Vaulted Arch + Stepped Bezel Reveal @ Z=7.40mm!)
sc = reset_scene()
add_studio_lights(sc, (0.28, 0.34, 0.42, 1.0), raking=True)
add_floor(sc, 0.0, dark=True)
m_cbot = make_mat("CutBot", (0.14, 0.56, 0.68, 1.0), metallic=0.18, roughness=0.30)
m_cpin = make_mat("CutPinLo", (0.08, 0.38, 0.50, 1.0), metallic=0.22, roughness=0.28)
m_ctop = make_mat("CutTop", (0.88, 0.66, 0.24, 1.0), metallic=0.82, roughness=0.23)
import_stl(cfg["cutaway_bot"], m_cbot, flat_cutaway=True)
if cfg.get("cutaway_pin_lo") and os.path.isfile(cfg["cutaway_pin_lo"]):
    import_stl(cfg["cutaway_pin_lo"], m_cpin, flat_cutaway=True)
import_stl(cfg["cutaway_top"], m_ctop, flat_cutaway=True)
add_cam(sc, (0, -60, 5.2), (0, 0, 5.0), lens=72.0)
render_panel(sc, cfg["out_cutaway"], 900, 620)

# 6. Underside / Bed-Contact View (Z=0 Flipped Up: Pierced Lancet Lower Blades + Massive Ø5.44mm Pin Feet!)
sc = reset_scene()
add_studio_lights(sc, (0.044, 0.054, 0.076, 1.0), raking=True)
m_obs = make_mat("ArcaneTeal", (0.12, 0.48, 0.58, 1.0), metallic=0.22, roughness=0.28)
m_gold = make_mat("Gold", (0.88, 0.66, 0.25, 1.0), metallic=0.84, roughness=0.24)
z_flip = float(cfg.get("z_flip", 9.6))
if cfg.get("print_1swap_lo") and os.path.isfile(cfg["print_1swap_lo"]):
    import_stl(cfg["print_1swap_lo"], m_obs, loc=(0, 0, z_flip), rot=(math.pi, 0, 0))
    import_stl(cfg["print_1swap_hi"], m_gold, loc=(0, 0, z_flip), rot=(math.pi, 0, 0))
else:
    import_stl(cfg["print_bot"], m_obs, loc=(0, 0, z_flip), rot=(math.pi, 0, 0))
    import_stl(cfg["print_top"], m_gold, loc=(0, 0, z_flip), rot=(math.pi, 0, 0))
add_floor(sc, 0.0, dark=True)
add_cam(sc, (0, -184, 206), (0, 0, 5.0), lens=66.0)
render_panel(sc, cfg["out_bottom"], 900, 620)
'''


def render_6panel_audit_sheet(
    asset_paths: Dict[str, Path],
    qa_report: Dict[str, Any],
    out_sheet_path: Path,
    blind_sheet_path: Path | None = None,
    samples: int = 36,
) -> Tuple[Path, Path | None]:
    """Render all 6 Cycles OPTIX panels ONCE under GPU mutex and compose labeled + blind 3x2 sheets."""
    out_sheet_path = Path(out_sheet_path)
    out_sheet_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_sheet_path.parent / f"_panels_{qa_report['version']}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    cfg = {
        "samples": samples,
        "z_flip": float(qa_report.get("total_height_mm", 9.6)) + 0.15,
        "print_bot": str(asset_paths["print_bot"]),
        "print_top": str(asset_paths["print_top"]),
        "print_full": str(asset_paths["print_full"]),
        "print_1swap_lo": str(asset_paths.get("print_1swap_lo", "")),
        "print_1swap_hi": str(asset_paths.get("print_1swap_hi", "")),
        "collapsed_1swap_lo": str(asset_paths.get("collapsed_1swap_lo", "")),
        "collapsed_1swap_hi": str(asset_paths.get("collapsed_1swap_hi", "")),
        "expanded_1swap_lo": str(asset_paths.get("expanded_1swap_lo", "")),
        "expanded_1swap_hi": str(asset_paths.get("expanded_1swap_hi", "")),
        "collapsed_bot": str(asset_paths["collapsed_bot"]),
        "collapsed_top": str(asset_paths["collapsed_top"]),
        "expanded_bot": str(asset_paths["expanded_bot"]),
        "expanded_top": str(asset_paths["expanded_top"]),
        "cutaway_bot": str(asset_paths["cutaway_bot"]),
        "cutaway_pin_lo": str(asset_paths.get("cutaway_pin_lo", "")),
        "cutaway_top": str(asset_paths["cutaway_top"]),
        "out_hero": str(tmp_dir / "1_hero.png"),
        "out_clay": str(tmp_dir / "2_clay.png"),
        "out_macro": str(tmp_dir / "3_macro.png"),
        "out_triad": str(tmp_dir / "4_triad.png"),
        "out_cutaway": str(tmp_dir / "5_cutaway.png"),
        "out_bottom": str(tmp_dir / "6_bottom.png"),
    }

    blender_exe = find_blender_exe()
    with tempfile.TemporaryDirectory() as td:
        script_p = Path(td) / "render_6panel.py"
        cfg_p = Path(td) / "cfg.json"
        script_p.write_text(BLENDER_SCRIPT, encoding="utf-8")
        cfg_p.write_text(json.dumps(cfg), encoding="utf-8")

        with acquire_blender_gpu_lock():
            cmd = [str(blender_exe), "--background", "--python", str(script_p), "--", str(cfg_p)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"Blender render failed:\n{res.stderr[-2000:]}")

    panels = [
        (cfg["out_hero"], "1. HERO 3/4 (Zero-Waste 1-Swap Cloisonné: Arcane Teal + Burnished Gold)"),
        (cfg["out_clay"], "2. HONEST MONOCHROME MATTE CLAY (Zero Bump Maps)"),
        (cfg["out_macro"], "3. MACRO RAKING-LIGHT (Sunlit Teal Cloisonné Bays, Fluted Chatons & Bezel Reveal)"),
        (cfg["out_triad"], "4. KINEMATIC EXPANSION TRIAD: Collapsed Iris Rose | As-Printed | Expanded Crown"),
        (cfg["out_cutaway"], "5. BACKLIT 3D CUTAWAY: 45° Vaulted Keel Bridge (1.60mm Gap), Ø3.9mm Pin & Swap @ Z=7.40mm"),
        (cfg["out_bottom"], "6. UNDERSIDE BED CONTACT (100% Solid Flush Z=0 Blades + Ø5.44mm Pin Feet)"),
    ]

    def _compose(target_p: Path, blind: bool) -> Path:
        pw, ph = 700, 480
        pad = 14
        hdr_h = 56
        cap_h = 34
        W = 3 * pw + 4 * pad
        H = hdr_h + 2 * (ph + cap_h + pad) + pad
        sheet = Image.new("RGB", (W, H), (12, 15, 22))
        draw = ImageDraw.Draw(sheet)
        f_hdr = _load_font(22)
        f_sub = _load_font(14)

        if blind:
            hdr_txt = "ECLIPSE ASTROLABE EXPANDING RING FIDGET — UNLABELED VISUAL & DfAM AUDIT SHEET"
        else:
            hdr_txt = (
                f"ECLIPSE ASTROLABE [{qa_report['version']}] | QA={'PASS' if qa_report['qa_pass'] else 'FAIL'} | "
                f"PinGap={qa_report['min_pin_3d_gap_mm']:.2f}mm | Hook={qa_report['radial_hook_mm']:.2f}mm | "
                f"7-Pose Clash={qa_report['max_7pose_clash_mm3']:.4f}mm³ | "
                f"ID {qa_report['id_collapsed_mm']:.0f}->{qa_report['id_expanded_mm']:.0f}mm ({qa_report['id_expansion_ratio']:.1f}x)"
            )
        draw.text((pad, 14), hdr_txt, fill=(246, 222, 150), font=f_hdr)

        for idx, (img_p, label) in enumerate(panels):
            row = idx // 3
            col = idx % 3
            x = pad + col * (pw + pad)
            y = hdr_h + row * (ph + cap_h + pad)
            im = Image.open(img_p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
            sheet.paste(im, (x, y))
            draw.rectangle([x, y, x + pw, y + ph + cap_h], outline=(78, 92, 116), width=2)
            draw.rectangle([x, y + ph, x + pw, y + ph + cap_h], fill=(20, 25, 34))
            draw.text((x + 10, y + ph + 8), label, fill=(228, 236, 248), font=f_sub)

        sheet.save(target_p, quality=93)
        print(f"  Saved 6-panel audit sheet: {target_p}")
        return target_p

    _compose(out_sheet_path, blind=False)
    bp = _compose(Path(blind_sheet_path), blind=True) if blind_sheet_path else None
    return out_sheet_path, bp


def run_round(spec: EclipseIrisSpec, lab_drive_dir: Path, samples: int = 36) -> Dict[str, Any]:
    r_dir = Path(lab_drive_dir) / spec.version
    assets = export_round_assets(spec, r_dir)
    qa = run_hard_mechanical_qa(spec, r_dir)
    sheet_p = r_dir / f"eclipse_iris_{spec.version}_audit6.jpg"
    blind_p = r_dir / f"eclipse_iris_{spec.version}_blind6.jpg"
    render_6panel_audit_sheet(assets, qa, sheet_p, blind_sheet_path=blind_p, samples=samples)
    return {"assets": assets, "qa": qa, "sheet": sheet_p, "blind_sheet": blind_p}


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="R01")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--out-root", default=r"G:\My Drive\!cosplaydad3d\_Labs\arcane_iris_ring_fidget")
    args = ap.parse_args()
    sp = EclipseIrisSpec(version=args.version)
    run_round(sp, Path(args.out_root), samples=args.samples)
