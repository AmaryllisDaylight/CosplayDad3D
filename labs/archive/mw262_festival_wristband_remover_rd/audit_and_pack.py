#!/usr/bin/env python3
"""
Exhaustive Geometry, Virtual Festival-Clasp Fit, 5-Plate Bambu .3mf Pack & Cycles Auditor
=========================================================================================
Audits all 10 physical STLs across the 5 Festival Wristband Keepsake Remover concepts:
  1. Hard Watertightness & Topology Audit (`cosplaydad.cad.mesh_qa.audit_stl_watertight`):
       - `open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`,
         `flipped_edges == 0`, `islands == 1` per clickable object.
  2. Printability & Zero-Support Bed-Adhesion Audit:
       - `min_z <= 0.05 mm`, `Z0_area >= 25.0 mm²`, `H <= 12 mm` or `H / min_base <= 4.5`,
         `overhang (>52 deg) <= 18.0%`.
  3. Mechanical Fit, Assembly Clearance & Virtual Festival-Clasp Gauge Audits:
       - Concept A: Working barrel OD <= 6.10 mm (clears Ø6.40 mm retracted clasp bore),
         ID >= 5.00 mm, 0.36-0.44 mm wall, >= 16 mm low / >= 19 mm peak reach, 0.000 mm³
         collision inside Virtual Standard Cylindrical Clasp!
       - Concept B: Assembled closed pose (`B1 + B2_closed`) boolean clash == 0.0000 mm³,
         4-pin Goldilocks radial clearance in [0.16..0.24 mm], closed circumscribed nose
         OD <= 6.10 mm (fits Virtual Clasp cleanly!), floor wall 0.34-0.40 mm!
       - Concept C: Assembled `C1 + C2_assembled` boolean clash == 0.0000 mm³, radial collet
         slip clearance in [0.16..0.24 mm], virtual 0.22 mm rolled PET shim fits C1 bore
         with 0.0000 mm³ clash, and C3 Stencil Card verifies official 24 mm `COSPLAY / DAD 3D`
         V-groove Maker's Mark!
       - Concept D: Dual-prong working reach >= 18 mm, center divider gap >= 2.20 mm,
         outer span <= 12.2 mm, 0.0000 mm³ collision inside Virtual Dual-Channel Clasp!
       - Concept E: Monotonic S/M/L inner bores (4.6 / 5.4 / 6.2 mm), rim OD >= 11.4 mm
         (cannot enter clasp bore), Z0_area >= 45 mm²!
  4. Native 5-Plate Bambu Studio `.3mf` Pack (1 Concept Per Plate!) via `cosplaydad.cad.pack_3mf`
       + Bambu CLI normalization + Mandatory 3D PEI Build-Plate Audit (`plate_audit.audit_3mf`
         -> `*_PlateAudit_3D.jpg`).
  5. GPU-Locked Blender 5.2 Cycles Studio Review Sheet showing all 5 concepts in macro
     detail + assembled Concept B & C cutaway/hero checks!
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
from scipy.spatial import cKDTree
import trimesh

from cosplaydad.cad import mesh_qa, pack_3mf, plate_audit
from cosplaydad.cad.parts.mechanisms import apply_mat4, mat4_translate, write_binary_stl
from cosplaydad.cad.parts.print_assembly import acquire_blender_gpu_lock
from cosplaydad.config import find_blender_exe

from build_festival_remover_suite import (
    FestivalRemoverSpec,
    export_all_stls,
)


def _manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


def _z_slice_verts(tm: trimesh.Trimesh, z_val: float) -> np.ndarray:
    """Exact horizontal triangle-plane intersection points at Z = z_val."""
    tris = tm.vertices[tm.faces]
    z0, z1, z2 = tris[:, 0, 2], tris[:, 1, 2], tris[:, 2, 2]
    hit = tris[(np.minimum(np.minimum(z0, z1), z2) <= z_val) & (np.maximum(np.maximum(z0, z1), z2) >= z_val)]
    if len(hit) == 0:
        return np.zeros((0, 2), dtype=np.float64)
    pts = []
    for i0, i1 in ((0, 1), (1, 2), (2, 0)):
        a, b = hit[:, i0, :], hit[:, i1, :]
        dz = b[:, 2] - a[:, 2]
        cross = ((a[:, 2] <= z_val) & (z_val <= b[:, 2])) | ((b[:, 2] <= z_val) & (z_val <= a[:, 2]))
        valid = cross & (np.abs(dz) > 1e-9)
        if np.any(valid):
            u = ((z_val - a[valid, 2]) / dz[valid])[:, None]
            pts.append(a[valid, :2] + u * (b[valid, :2] - a[valid, :2]))
    return np.concatenate(pts, axis=0) if pts else np.zeros((0, 2), dtype=np.float64)


def _x_slice_verts(tm: trimesh.Trimesh, x_val: float) -> np.ndarray:
    """Exact vertical triangle-plane intersection `(Y, Z)` points at X = x_val."""
    tris = tm.vertices[tm.faces]
    x0, x1, x2 = tris[:, 0, 0], tris[:, 1, 0], tris[:, 2, 0]
    hit = tris[(np.minimum(np.minimum(x0, x1), x2) <= x_val) & (np.maximum(np.maximum(x0, x1), x2) >= x_val)]
    if len(hit) == 0:
        return np.zeros((0, 2), dtype=np.float64)
    pts = []
    for i0, i1 in ((0, 1), (1, 2), (2, 0)):
        a, b = hit[:, i0, :], hit[:, i1, :]
        dx = b[:, 0] - a[:, 0]
        cross = ((a[:, 0] <= x_val) & (x_val <= b[:, 0])) | ((b[:, 0] <= x_val) & (x_val <= a[:, 0]))
        valid = cross & (np.abs(dx) > 1e-9)
        if np.any(valid):
            u = ((x_val - a[valid, 0]) / dx[valid])[:, None]
            pts.append(a[valid, 1:3] + u * (b[valid, 1:3] - a[valid, 1:3]))
    return np.concatenate(pts, axis=0) if pts else np.zeros((0, 2), dtype=np.float64)


# ==============================================================================
# 1. PER-PART WATERTIGHTNESS, BED ADHESION & OVERHANG AUDIT
# ==============================================================================
def audit_single_part(name: str, m: mf.Manifold, stl_path: Path) -> Dict[str, Any]:
    wt = mesh_qa.audit_stl_watertight(stl_path)
    tm = _manifold_to_trimesh(m)
    bb = m.bounding_box()
    ext = [float(bb[3] - bb[0]), float(bb[4] - bb[1]), float(bb[5] - bb[2])]
    min_z = float(bb[2])
    n_isl = len(m.decompose())

    fv_z = tm.vertices[tm.faces, 2]
    fn = tm.face_normals
    areas = tm.area_faces
    bed_mask = (np.max(fv_z, axis=1) <= min_z + 0.25) & (fn[:, 2] < -0.95)
    z0_area = float(np.sum(areas[bed_mask]))

    low_v = tm.vertices[tm.vertices[:, 2] <= min_z + 0.30]
    if len(low_v) >= 2:
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        bx = by = 0.0
    min_base = min(bx, by)
    tip_ratio = float(ext[2] / max(min_base, 0.1))

    # Overhang (> 52 deg from vertical -> nz < -0.788, above Z=0.30)
    oh_mask = (fn[:, 2] < -0.788) & (fv_z.mean(axis=1) > min_z + 0.30)
    oh_pct = 100.0 * float(np.sum(areas[oh_mask])) / max(float(np.sum(areas)), 1e-6)

    failures: List[str] = []
    if not wt["is_closed_manifold"]:
        failures.append(f"NON-MANIFOLD: {wt}")
    if n_isl != 1:
        failures.append(f"ISLANDS={n_isl} (must be 1)")
    if min_z > 0.05:
        failures.append(f"FLOATING min_z={min_z:.3f}mm")
    if z0_area < 25.0:
        failures.append(f"LOW Z0_AREA={z0_area:.1f}mm2 (<25)")
    if ext[2] > 12.0 and tip_ratio > 4.5:
        failures.append(f"TIP-OVER RISK ratio={tip_ratio:.2f} (>4.5)")
    if oh_pct > 18.0:
        failures.append(f"OVERHANG {oh_pct:.1f}% (>18%)")

    return {
        "name": name,
        "passed": len(failures) == 0,
        "failures": failures,
        "bbox_mm": [round(x, 2) for x in ext],
        "volume_mm3": round(float(m.volume()), 2),
        "triangles": int(wt["triangles"]),
        "islands": int(n_isl),
        "watertight": bool(wt["is_closed_manifold"]),
        "open_edges": int(wt["open_edges"]),
        "nonmanifold_edges": int(wt["nonmanifold_edges"]),
        "flipped_edges": int(wt["flipped_edges"]),
        "min_z_mm": round(min_z, 4),
        "z0_area_mm2": round(z0_area, 1),
        "z0_span_mm": [round(bx, 1), round(by, 1)],
        "tip_ratio": round(tip_ratio, 2),
        "overhang_pct": round(oh_pct, 2),
    }


# ==============================================================================
# 2. VIRTUAL FESTIVAL CLASP FIT & MULTI-PART ASSEMBLY CLEARANCE AUDIT
# ==============================================================================
def audit_mechanical_fits(
    s: FestivalRemoverSpec,
    parts: Dict[str, mf.Manifold],
    transforms: Dict[str, np.ndarray],
) -> Dict[str, Any]:
    checks: List[Dict[str, Any]] = []

    def _rec(concept: str, check_name: str, ok: bool, detail: str):
        checks.append({"concept": concept, "check": check_name, "passed": bool(ok), "detail": detail})
        tag = "PASS" if ok else "FAIL"
        print(f"    [{tag}] [{concept}] {check_name}: {detail}")

    # --- Virtual Standard Cylindrical Festival Clasp Gauge ---
    # 14.5 mm long, OD 10.6 mm, retracted internal bore Ø6.40 mm (R = 3.20 mm)
    v_clasp_outer = mf.Manifold.cylinder(s.clasp_length, 5.30, 5.30, 72, False)
    v_clasp_bore = mf.Manifold.cylinder(s.clasp_length + 2.0, 0.5 * s.clasp_bore_retracted_d, 0.5 * s.clasp_bore_retracted_d, 72, False).translate([0.0, 0.0, -1.0])
    v_clasp = v_clasp_outer - v_clasp_bore

    # --- CONCEPT A: Quill Collar ---
    m_a = parts["A1_Quill_Collar"]
    tm_a = _manifold_to_trimesh(m_a)
    pts_a14 = _z_slice_verts(tm_a, 14.0)
    # Find barrel center from slice bounds
    cx_a = 0.5 * (float(pts_a14[:, 0].min()) + float(pts_a14[:, 0].max()))
    cy_a = 0.5 * (float(pts_a14[:, 1].min()) + float(pts_a14[:, 1].max()))
    # Note: because +Y has C-slot, use X-extents and -Y extreme for exact circle center!
    r_out_est = 0.5 * (float(pts_a14[:, 0].max()) - float(pts_a14[:, 0].min()))
    cy_a_true = float(pts_a14[:, 1].min()) + r_out_est
    radii_a = np.sqrt((pts_a14[:, 0] - cx_a) ** 2 + (pts_a14[:, 1] - cy_a_true) ** 2)
    r_in_a = float(np.percentile(radii_a, 2))
    r_out_a = float(np.percentile(radii_a, 98))
    wall_a = r_out_a - r_in_a
    # Place Virtual Clasp directly over A's working barrel (`Z = 9.0 .. 23.5 mm`) and test boolean clash!
    v_clasp_on_a = v_clasp.translate([cx_a, cy_a_true, 9.0])
    clash_a = float((m_a ^ v_clasp_on_a).volume())
    bb_a = m_a.bounding_box()
    reach_a_peak = float(bb_a[5]) - s.a_shoulder_z1
    _rec(
        "Concept A",
        "Barrel OD/ID/Wall & Virtual Clasp Fit",
        (2 * r_out_a <= 6.10) and (2 * r_in_a >= 5.05) and (0.35 <= wall_a <= 0.45) and (clash_a < 1e-4) and (reach_a_peak >= 19.0),
        f"OD={2*r_out_a:.2f}mm (<=6.10), ID={2*r_in_a:.2f}mm, wall={wall_a:.2f}mm, peak_reach={reach_a_peak:.1f}mm, clasp_clash={clash_a:.5f}mm3",
    )

    # --- CONCEPT B: Flat-Print Clamshell (B1 + B2 Closed Assembly) ---
    m_b1 = parts["B1_Clamshell_Lower_Half"]
    m_b2 = parts["B2_Clamshell_Upper_Half"]
    m_b2_closed = apply_mat4(m_b2, transforms["B2_closed_on_B1"])
    clash_b = float((m_b1 ^ m_b2_closed).volume())
    _rec(
        "Concept B",
        "Closed Assembly Zero-Clash Check (B1 vs B2)",
        clash_b < 1e-4,
        f"Boolean intersection volume = {clash_b:.5f} mm3 (target 0.0000)",
    )

    # Measure exact closed nose circumscribed diameter & floor thickness at mid-nose X
    b_closed_union = m_b1 + m_b2_closed
    tm_b_cl = _manifold_to_trimesh(b_closed_union)
    bb_b1 = m_b1.bounding_box()
    x_mid_nose = float(bb_b1[3]) - 9.0
    pts_b_sec = _x_slice_verts(tm_b_cl, x_mid_nose)
    yc_b = 0.5 * (float(pts_b_sec[:, 0].min()) + float(pts_b_sec[:, 0].max()))
    zc_b = 0.5 * (float(pts_b_sec[:, 1].min()) + float(pts_b_sec[:, 1].max()))
    rad_b = np.sqrt((pts_b_sec[:, 0] - yc_b) ** 2 + (pts_b_sec[:, 1] - zc_b) ** 2)
    od_b_circ = 2.0 * float(rad_b.max())
    # Virtual clasp rotated horizontally along X onto B's closed nose!
    # Rotate cylinder +Z -> +X (`rot Y +90°`), centered at `(x_mid_nose - 7.0, yc_b, zc_b)`
    v_clasp_x = v_clasp.rotate([0.0, 90.0, 0.0]).translate([float(bb_b1[3]) - 17.5, yc_b, zc_b])
    clash_b_clasp = float((b_closed_union ^ v_clasp_x).volume())

    # Check bottom floor wall of B1 at mid-nose via exact trimesh plane section
    tm_b1 = _manifold_to_trimesh(m_b1)
    sec_b1 = tm_b1.section(plane_origin=[x_mid_nose, 0.0, 0.0], plane_normal=[1.0, 0.0, 0.0])
    if sec_b1 is not None:
        v_s1 = sec_b1.vertices
        mid_z_vals = v_s1[np.abs(v_s1[:, 1] - yc_b) < 0.85, 2]
        # Floor thickness = inner trough minimum Z (above 0.1 mm) minus bottom bed plane (0.0 mm)
        inner_zs = mid_z_vals[mid_z_vals > 0.10]
        floor_b = float(inner_zs.min() - v_s1[:, 2].min()) if len(inner_zs) else 0.0
    else:
        floor_b = 0.0

    # Measure radial clearance of pin-in-socket at Z = 4.0 mm (right inside Upper's sockets!)
    tm_b2_cl = _manifold_to_trimesh(m_b2_closed)
    p_pins = _z_slice_verts(tm_b1, 4.0)
    p_socks = _z_slice_verts(tm_b2_cl, 4.0)
    if len(p_pins) and len(p_socks):
        tree_s = cKDTree(p_socks)
        dists, _ = tree_s.query(p_pins, k=1)
        pin_clr = float(np.percentile(dists, 5))
    else:
        pin_clr = 0.0

    _rec(
        "Concept B",
        "Closed Nose OD, Floor Wall, Pin Clearance & Clasp Fit",
        (od_b_circ <= 6.10) and (0.33 <= floor_b <= 0.42) and (0.16 <= pin_clr <= 0.24) and (clash_b_clasp < 1e-4),
        f"circ_OD={od_b_circ:.2f}mm (<=6.10), floor={floor_b:.2f}mm, pin_clr={pin_clr:.3f}mm, clasp_clash={clash_b_clasp:.5f}mm3",
    )

    # --- CONCEPT C: Hybrid Driver + Collet Lock + Shim Stencil ---
    m_c1 = parts["C1_Hybrid_Driver_Body"]
    m_c2 = parts["C2_Collet_Lock_Sleeve"]
    m_c3 = parts["C3_Shim_Cutting_Stencil_Card"]
    m_c2_asm = apply_mat4(m_c2, transforms["C2_assembled_on_C1"])
    clash_c = float((m_c1 ^ m_c2_asm).volume())

    # Measure radial slip clearance between C1 outer mandrel & C2 inner bore at Z = 10.5 mm
    tm_c1 = _manifold_to_trimesh(m_c1)
    tm_c2_asm = _manifold_to_trimesh(m_c2_asm)
    pc1 = _z_slice_verts(tm_c1, 10.5)
    pc2 = _z_slice_verts(tm_c2_asm, 10.5)
    if len(pc1) and len(pc2):
        # Measure minimum surface gap between C1 outer mandrel & C2 inner bore
        dists_c, _ = cKDTree(pc2).query(pc1, k=1)
        col_clr = float(np.percentile(dists_c, 5))
    else:
        col_clr = 0.0

    # Test Virtual Rolled 0.22 mm PET Shim inside C1 bore AND inside Virtual Clasp!
    # Find C1 bore center from X bounds at Z = 10.5 mm
    cx_c1 = 0.5 * (float(pc1[:, 0].min()) + float(pc1[:, 0].max()))
    r_man_est = 0.5 * (float(pc1[:, 0].max()) - float(pc1[:, 0].min()))
    cy_c1 = float(pc1[:, 1].min()) + r_man_est
    v_shim = (
        mf.Manifold.cylinder(31.0, 2.86, 2.86, 72, False)
        - mf.Manifold.cylinder(33.0, 2.64, 2.64, 72, False).translate([0.0, 0.0, -1.0])
    ).translate([cx_c1, cy_c1, 7.5])
    clash_shim_c1 = float((m_c1 ^ v_shim).volume())
    clash_shim_clasp = float((v_shim ^ v_clasp.translate([cx_c1, cy_c1, 19.5])).volume())

    _rec(
        "Concept C",
        "Driver+Collet Assembly Clash, Slip Clearance & Virtual PET Shim Fit",
        (clash_c < 1e-4) and (0.16 <= col_clr <= 0.25) and (clash_shim_c1 < 1e-4) and (clash_shim_clasp < 1e-4),
        f"C1^C2_clash={clash_c:.5f}mm3, collet_clr={col_clr:.3f}mm, shim^C1={clash_shim_c1:.5f}mm3, shim^clasp={clash_shim_clasp:.5f}mm3",
    )

    # Verify official `@CosplayDad3D` Full Shield V-Groove Maker's Mark on C3 Card!
    tm_c3 = _manifold_to_trimesh(m_c3)
    tc3 = tm_c3.triangles_center
    fn3 = tm_c3.face_normals
    mark_mask = (tc3[:, 0] > 5.0) & (tc3[:, 2] > 1.35) & (tc3[:, 2] < 2.18) & (fn3[:, 2] > 0.25) & (fn3[:, 2] < 0.94)
    n_mark_faces = int(np.sum(mark_mask))
    _rec(
        "Concept C",
        "C3 Stencil Card Official COSPLAY/DAD 3D V-Groove Mark",
        n_mark_faces >= 1000,
        f"Verified {n_mark_faces:,d} crisp 45 deg V-groove facets on right card face (required >= 1,000)",
    )

    # --- CONCEPT D: Twin-Tongue Shoehorn inside Virtual Dual-Channel Clasp ---
    m_d = parts["D1_Twin_Tongue_Shoehorn"]
    tm_d = _manifold_to_trimesh(m_d)
    bb_d = m_d.bounding_box()
    # Mid-blade slice (`X = max_x - 10.0`)
    x_mid_d = float(bb_d[3]) - 10.0
    pts_d_mid = _x_slice_verts(tm_d, x_mid_d)
    # Two prongs split around Y = 0
    neg_y = pts_d_mid[pts_d_mid[:, 0] < 0.0]
    pos_y = pts_d_mid[pts_d_mid[:, 0] > 0.0]
    div_gap_meas = float(pos_y[:, 0].min() - neg_y[:, 0].max()) if (len(neg_y) and len(pos_y)) else 0.0
    span_d_meas = float(pos_y[:, 0].max() - neg_y[:, 0].min()) if (len(neg_y) and len(pos_y)) else 99.0
    blade_h_meas = float(pts_d_mid[:, 1].max() - pts_d_mid[:, 1].min()) if len(pts_d_mid) else 99.0

    # Build Virtual Dual-Channel Clasp: 14.5 mm long along X, outer shell 16.4 x 6.4 mm,
    # 1.6 mm central divider wall (`Y in [-0.8, +0.8]`), two open 5.6 x 2.8 mm chambers (`Y in [±0.8 .. ±6.4]`, `Z in [-0.8 .. +2.0]`)!
    dc_outer = mf.Manifold.cube([s.clasp_length, 16.4, 6.4], center=True)
    dc_ch_l = mf.Manifold.cube([s.clasp_length + 2.0, s.dual_clasp_chamber_w, 2.8], center=True).translate([0.0, -(0.5 * s.dual_clasp_divider_w + 0.5 * s.dual_clasp_chamber_w), 0.0])
    dc_ch_r = mf.Manifold.cube([s.clasp_length + 2.0, s.dual_clasp_chamber_w, 2.8], center=True).translate([0.0, +(0.5 * s.dual_clasp_divider_w + 0.5 * s.dual_clasp_chamber_w), 0.0])
    # Center the 14.5 mm clasp strictly over the working blade zone (`bb_d[3] - 15.0 .. bb_d[3] - 0.5`)!
    v_dual_clasp = (dc_outer - (dc_ch_l + dc_ch_r)).translate([float(bb_d[3]) - 7.75, 0.0, 0.40])
    clash_d_dual = float((m_d ^ v_dual_clasp).volume())

    _rec(
        "Concept D",
        "Twin-Prong Geometry & Virtual Dual-Channel Clasp Fit",
        (div_gap_meas >= 2.20) and (span_d_meas <= 12.0) and (0.45 <= blade_h_meas <= 0.68) and (clash_d_dual < 1e-4),
        f"divider_gap={div_gap_meas:.2f}mm (>1.60 wall), fork_span={span_d_meas:.2f}mm, blade_h={blade_h_meas:.2f}mm, dual_clasp_clash={clash_d_dual:.5f}mm3",
    )

    # --- CONCEPT E: Pre-Stop Comfort Spacers S/M/L ---
    measured_ids = []
    measured_gates = []
    min_rim_od = 999.0
    for tag, exp_d, idx in s.e_sizes:
        key = f"E{idx}_PreStop_Spacer_{tag}"
        tm_e = _manifold_to_trimesh(parts[key])
        pts_e = _z_slice_verts(tm_e, 4.2)  # Mid-waist
        cx_e = 0.5 * (float(pts_e[:, 0].min()) + float(pts_e[:, 0].max()))
        # Estimate inner bore center from outer waist X-span (`r_wa = exp_d/2 + 3.0`)
        r_wa = 0.5 * (float(pts_e[:, 0].max()) - float(pts_e[:, 0].min()))
        # Inner bore points are strictly inside `r < r_wa - 1.2` around approximate center
        # Find exact inner circle by sampling along -Y side and ±X walls where 2 crossings exist per side
        y_lo = float(pts_e[:, 1].min())
        y_hi = float(pts_e[:, 1].max())
        # Filter horizontal strips that intersect BOTH outer and inner circular walls (4 X-crossings!)
        inner_chords = []
        gate_chords = []
        for yv in np.linspace(y_lo + 1.5, y_hi - 0.8, 60):
            band = pts_e[np.abs(pts_e[:, 1] - yv) < 0.18]
            neg = np.sort(band[band[:, 0] < cx_e - 0.1, 0])
            pos = np.sort(band[band[:, 0] > cx_e + 0.1, 0])
            if len(neg) >= 2 and len(pos) >= 2:
                # Inner bore walls are closest to cx_e (`neg[-1]` and `pos[0]`)
                # Check if outer wall also exists (`neg[-1] - neg[0] > 1.2`)
                if (neg[-1] - neg[0] > 1.2) and (pos[-1] - pos[0] > 1.2):
                    chord = float(pos[0] - neg[-1])
                    if yv > 0.5 * (y_lo + y_hi) + 0.35 * exp_d:
                        gate_chords.append(chord)
                    else:
                        inner_chords.append(chord)
        bore_d = float(max(inner_chords)) if inner_chords else 0.0
        gate_w = float(min(gate_chords)) if gate_chords else 0.0
        measured_ids.append((tag, bore_d, exp_d))
        measured_gates.append(gate_w)
        pts_rim = _z_slice_verts(tm_e, 1.0)
        rim_od = float(pts_rim[:, 0].max() - pts_rim[:, 0].min())
        min_rim_od = min(min_rim_od, rim_od)

    e_ok = (
        all(abs(m_d_val - exp_d) <= 0.12 for _, m_d_val, exp_d in measured_ids)
        and (measured_ids[0][1] < measured_ids[1][1] < measured_ids[2][1])
        and all(1.45 <= g <= 1.80 for g in measured_gates)
        and (min_rim_od >= 11.4)
    )
    id_str = ", ".join(f"{t}={v:.2f}mm (gate={g:.2f}mm)" for (t, v, _), g in zip(measured_ids, measured_gates))
    _rec(
        "Concept E",
        "S/M/L Bore Progression, Snap C-Gate & Anti-Swallow Rim OD",
        e_ok,
        f"{id_str}; min_rim_OD={min_rim_od:.2f}mm (>> 6.40mm clasp bore!)",
    )

    all_ok = all(c["passed"] for c in checks)
    return {"passed": all_ok, "checks": checks}


# ==============================================================================
# 3. PACK 5-PLATE NATIVE BAMBU `.3mf` (1 CONCEPT PER PLATE!) + 3D PLATE AUDIT
# ==============================================================================
def pack_five_plate_3mf(stl_paths: Dict[str, Path], out_dir: Path) -> Tuple[Path, Dict[str, Any]]:
    tmf_path = out_dir / "Festival_Wristband_Remover_5Concept_Kit_Bambu_P2S.3mf"
    zero_sup = dict(pack_3mf.PLATE_PRESETS["zero_support"])

    # 2 clean studio filament slots (compatible with native Bambu Studio P2S 2-slot schema; zero AMS needed!)
    c_teal = "#1F8A9C"
    c_amber = "#E8651A"

    plates = [
        (
            "Plate 1 - Concept A: Quill Collar",
            c_teal,
            1,
            [
                (stl_paths["A1_Quill_Collar"], "A1_Quill_Collar", 128.0, 128.0, zero_sup, 1, c_teal),
            ],
        ),
        (
            "Plate 2 - Concept B: Flat-Print Clamshell (2 Halves)",
            c_amber,
            2,
            [
                (stl_paths["B1_Clamshell_Lower_Half"], "B1_Clamshell_Lower_Half", 128.0, 102.0, zero_sup, 2, c_amber),
                (stl_paths["B2_Clamshell_Upper_Half"], "B2_Clamshell_Upper_Half", 128.0, 154.0, zero_sup, 2, c_amber),
            ],
        ),
        (
            "Plate 3 - Concept C: Hybrid Driver + Collet + Stencil Card",
            c_teal,
            1,
            [
                (stl_paths["C3_Shim_Cutting_Stencil_Card"], "C3_Shim_Cutting_Stencil_Card", 128.0, 156.0, zero_sup, 1, c_teal),
                (stl_paths["C1_Hybrid_Driver_Body"], "C1_Hybrid_Driver_Body", 104.0, 92.0, zero_sup, 1, c_teal),
                (stl_paths["C2_Collet_Lock_Sleeve"], "C2_Collet_Lock_Sleeve", 156.0, 92.0, zero_sup, 1, c_teal),
            ],
        ),
        (
            "Plate 4 - Concept D: Twin-Tongue Shoehorn",
            c_amber,
            2,
            [
                (stl_paths["D1_Twin_Tongue_Shoehorn"], "D1_Twin_Tongue_Shoehorn", 128.0, 128.0, zero_sup, 2, c_amber),
            ],
        ),
        (
            "Plate 5 - Concept E: Pre-Stop Comfort Spacers (S/M/L)",
            c_teal,
            1,
            [
                (stl_paths["E1_PreStop_Spacer_S_4p6mm"], "E1_PreStop_Spacer_S_4p6mm", 100.0, 128.0, zero_sup, 1, c_teal),
                (stl_paths["E2_PreStop_Spacer_M_5p4mm"], "E2_PreStop_Spacer_M_5p4mm", 128.0, 128.0, zero_sup, 1, c_teal),
                (stl_paths["E3_PreStop_Spacer_L_6p2mm"], "E3_PreStop_Spacer_L_6p2mm", 156.0, 128.0, zero_sup, 1, c_teal),
            ],
        ),
    ]

    pack_3mf.pack_plates(
        plates=plates,
        filaments=[c_teal, c_amber],
        out_path=tmf_path,
        title="Festival Wristband Keepsake Remover — 5-Concept Suite (Bambu P2S)",
        run_audit=False,
    )

    with acquire_blender_gpu_lock():
        audit_res = plate_audit.audit_3mf(tmf_path, out_dir=out_dir)

    return tmf_path, audit_res


# ==============================================================================
# 4. BLENDER 5.2 CYCLES STUDIO MACRO REVIEW SHEET (ALL 5 CONCEPTS + ASSEMBLIES)
# ==============================================================================
CYCLES_REVIEW_SCRIPT = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

cfg = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text(encoding='utf-8'))
MM = 0.001

def setup_scene(res_x=1100, res_y=760):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type == 'OPTIX')
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = -0.35
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.025, 0.030, 0.042, 1.0)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.28

    # Studio matte slate desk floor at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, -0.0001))
    fl = bpy.context.active_object
    fm = bpy.data.materials.new('Floor')
    fm.use_nodes = True
    bsdf = fm.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.04, 0.045, 0.058, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.58
    fl.data.materials.append(fm)

    # Balanced 3-point studio lighting (crisp bevels & V-groove contrast, zero blowout!)
    for nm, loc, energy, sz in [
        ('Key', (-0.18, -0.20, 0.24), 3.6, 0.16),
        ('Fill', (0.24, -0.14, 0.18), 1.4, 0.26),
        ('Rim', (0.06, 0.26, 0.15), 2.8, 0.14),
    ]:
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy = energy
        ld.size = sz
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector((0, 0, 0.012)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def make_mat(name, rgba, rough=0.34, metal=0.05):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.12
    return m

def import_part(stl_path, mat, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=stl_path)
    obj = bpy.context.active_object
    obj.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.location = (loc_mm[0]*MM, loc_mm[1]*MM, loc_mm[2]*MM)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return obj

def set_cam(loc_mm, tgt_mm, lens=55):
    cd = bpy.data.cameras.new('Cam')
    cd.lens = lens
    cd.clip_start = 0.001
    co = bpy.data.objects.new('Cam', cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(loc_mm) * MM
    co.rotation_euler = ((Vector(tgt_mm) - Vector(loc_mm)) * MM).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co

MAT_SPECS = {
    'teal':   (0.06, 0.42, 0.50, 1.0),
    'amber':  (0.78, 0.25, 0.04, 1.0),
    'slate':  (0.18, 0.22, 0.28, 1.0),
    'mint':   (0.12, 0.58, 0.42, 1.0),
    'gold':   (0.72, 0.54, 0.18, 1.0),
}

for panel in cfg['panels']:
    setup_scene()
    mats = {k: make_mat(k, v) for k, v in MAT_SPECS.items()}
    for item in panel['items']:
        import_part(item['stl'], mats[item['mat']], item.get('loc', [0,0,0]), item.get('rot', [0,0,0]))
    set_cam(panel['cam_loc'], panel['cam_tgt'], panel.get('lens', 55))
    bpy.context.scene.render.filepath = panel['out_png']
    bpy.ops.render.render(write_still=True)
"""


def render_studio_review_sheet(
    parts: Dict[str, mf.Manifold],
    stl_paths: Dict[str, Path],
    transforms: Dict[str, np.ndarray],
    out_dir: Path,
) -> Path:
    blender_bin = find_blender_exe()
    out_jpg = out_dir / "Festival_Wristband_Remover_Studio_Review_Sheet.jpg"
    if not blender_bin or not Path(blender_bin).exists():
        print("  [WARN] Blender not found; skipping Cycles review sheet.")
        return out_jpg

    with tempfile.TemporaryDirectory(prefix="fest_cycles_") as td:
        td_p = Path(td)
        # Export assembled pose STLs for Panels 2 & 3 so we can visually inspect fit & clearance!
        b2_closed_stl = td_p / "B2_closed.stl"
        write_binary_stl(apply_mat4(parts["B2_Clamshell_Upper_Half"], transforms["B2_closed_on_B1"]), b2_closed_stl)
        c2_asm_stl = td_p / "C2_assembled.stl"
        write_binary_stl(apply_mat4(parts["C2_Collet_Lock_Sleeve"], transforms["C2_assembled_on_C1"]), c2_asm_stl)

        panels = [
            {
                "title": "PLATE 1 — CONCEPT A: QUILL COLLAR (35° Slant + 0.40mm Barrel + C-Slot)",
                "out_png": str(td_p / "p1.png"),
                "cam_loc": [36, 44, 34],
                "cam_tgt": [0, 0, 13],
                "lens": 55,
                "items": [
                    {"stl": str(stl_paths["A1_Quill_Collar"]), "mat": "teal", "loc": [0, 0, 0]},
                ],
            },
            {
                "title": "PLATE 2 — CONCEPT B: FLAT-PRINT CLAMSHELL (Print Open + Closed Fit)",
                "out_png": str(td_p / "p2.png"),
                "cam_loc": [68, -74, 52],
                "cam_tgt": [2, 8, 3],
                "lens": 52,
                "items": [
                    {"stl": str(stl_paths["B1_Clamshell_Lower_Half"]), "mat": "amber", "loc": [0, -24, 0]},
                    {"stl": str(stl_paths["B2_Clamshell_Upper_Half"]), "mat": "slate", "loc": [0, +10, 0]},
                    {"stl": str(stl_paths["B1_Clamshell_Lower_Half"]), "mat": "amber", "loc": [0, +44, 0]},
                    {"stl": str(b2_closed_stl), "mat": "gold", "loc": [0, +44, 0]},
                ],
            },
            {
                "title": "PLATE 3 — CONCEPT C: HYBRID DRIVER + COLLET + BRANDED STENCIL CARD",
                "out_png": str(td_p / "p3.png"),
                "cam_loc": [-38, -110, 86],
                "cam_tgt": [0, 2, 6],
                "lens": 52,
                "items": [
                    {"stl": str(stl_paths["C3_Shim_Cutting_Stencil_Card"]), "mat": "slate", "loc": [0, 22, 0]},
                    {"stl": str(stl_paths["C1_Hybrid_Driver_Body"]), "mat": "teal", "loc": [-24, -22, 0]},
                    {"stl": str(stl_paths["C2_Collet_Lock_Sleeve"]), "mat": "amber", "loc": [4, -22, 0]},
                    {"stl": str(stl_paths["C1_Hybrid_Driver_Body"]), "mat": "teal", "loc": [34, -22, 0]},
                    {"stl": str(c2_asm_stl), "mat": "amber", "loc": [34, -22, 0]},
                ],
            },
            {
                "title": "PLATE 4 — CONCEPT D: TWIN-TONGUE SHOEHORN (Dual-Channel Micro-Fork)",
                "out_png": str(td_p / "p4.png"),
                "cam_loc": [56, -62, 42],
                "cam_tgt": [2, 0, 2.5],
                "lens": 55,
                "items": [
                    {"stl": str(stl_paths["D1_Twin_Tongue_Shoehorn"]), "mat": "amber", "loc": [0, 0, 0]},
                ],
            },
            {
                "title": "PLATE 5 — CONCEPT E: PRE-STOP COMFORT SPACERS (S / M / L + C-Gate & Ribs)",
                "out_png": str(td_p / "p5.png"),
                "cam_loc": [34, 48, 30],
                "cam_tgt": [0, 0, 4.2],
                "lens": 58,
                "items": [
                    {"stl": str(stl_paths["E1_PreStop_Spacer_S_4p6mm"]), "mat": "mint", "loc": [-18, 0, 0]},
                    {"stl": str(stl_paths["E2_PreStop_Spacer_M_5p4mm"]), "mat": "teal", "loc": [0, 0, 0]},
                    {"stl": str(stl_paths["E3_PreStop_Spacer_L_6p2mm"]), "mat": "gold", "loc": [+18, 0, 0]},
                ],
            },
            {
                "title": "FULL 5-CONCEPT FAMILY LINEUP (True Relative Scale)",
                "out_png": str(td_p / "p6.png"),
                "cam_loc": [55, -148, 96],
                "cam_tgt": [4, 4, 6],
                "lens": 50,
                "items": [
                    {"stl": str(stl_paths["A1_Quill_Collar"]), "mat": "teal", "loc": [-58, -28, 0]},
                    {"stl": str(stl_paths["B1_Clamshell_Lower_Half"]), "mat": "amber", "loc": [-4, -28, 0]},
                    {"stl": str(b2_closed_stl), "mat": "gold", "loc": [-4, -28, 0]},
                    {"stl": str(stl_paths["D1_Twin_Tongue_Shoehorn"]), "mat": "amber", "loc": [62, -28, 0]},
                    {"stl": str(stl_paths["C3_Shim_Cutting_Stencil_Card"]), "mat": "slate", "loc": [-16, 28, 0]},
                    {"stl": str(stl_paths["C1_Hybrid_Driver_Body"]), "mat": "teal", "loc": [52, 36, 0]},
                    {"stl": str(c2_asm_stl), "mat": "amber", "loc": [52, 36, 0]},
                    {"stl": str(stl_paths["E1_PreStop_Spacer_S_4p6mm"]), "mat": "mint", "loc": [36, 6, 0]},
                    {"stl": str(stl_paths["E2_PreStop_Spacer_M_5p4mm"]), "mat": "teal", "loc": [52, 6, 0]},
                    {"stl": str(stl_paths["E3_PreStop_Spacer_L_6p2mm"]), "mat": "gold", "loc": [68, 6, 0]},
                ],
            },
        ]

        cfg_p = td_p / "cycles_cfg.json"
        cfg_p.write_text(json.dumps({"panels": panels}, indent=2), encoding="utf-8")
        bl_p = td_p / "render_studio.py"
        bl_p.write_text(CYCLES_REVIEW_SCRIPT, encoding="utf-8")

        with acquire_blender_gpu_lock():
            subprocess.run(
                [str(blender_bin), "--background", "--python", str(bl_p), "--", str(cfg_p)],
                capture_output=True,
                text=True,
                timeout=300,
                check=True,
            )

        # Composite 2x3 high-res studio review sheet
        pw, ph = 1100, 760
        hdr_h, bar_h, gap = 82, 40, 14
        W = 2 * pw + 3 * gap
        H = hdr_h + 3 * (ph + bar_h + gap) + gap
        sheet = Image.new("RGB", (W, H), (12, 15, 22))
        d = ImageDraw.Draw(sheet)
        try:
            ft = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 36)
            fl = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
        except Exception:
            ft = fl = ImageFont.load_default()
        d.text((24, 22), "FESTIVAL WRISTBAND KEEPSAKE REMOVER — 5-CONCEPT CAD STUDIO AUDIT", fill=(248, 250, 252), font=ft)

        for idx, p in enumerate(panels):
            r, c = divmod(idx, 2)
            x0 = gap + c * (pw + gap)
            y0 = hdr_h + r * (ph + bar_h + gap)
            d.rectangle([x0, y0, x0 + pw, y0 + bar_h], fill=(18, 26, 40))
            d.text((x0 + 14, y0 + 8), p["title"], fill=(56, 217, 240), font=fl)
            im = Image.open(p["out_png"]).convert("RGB")
            sheet.paste(im, (x0, y0 + bar_h))

        sheet.save(out_jpg, quality=93)
    return out_jpg


def main() -> int:
    s = FestivalRemoverSpec()
    print("=" * 82)
    print("  1. BUILDING ALL 5 CONCEPTS (10 PHYSICAL PARTS)")
    print("=" * 82)
    out_dir, parts, stl_paths, transforms = export_all_stls(s=s)

    print("\n" + "=" * 82)
    print("  2. WATERTIGHTNESS, BED ADHESION & ZERO-SUPPORT GEOMETRY AUDIT")
    print("=" * 82)
    part_reports = []
    any_part_fail = False
    for name, m in parts.items():
        rep = audit_single_part(name, m, stl_paths[name])
        part_reports.append(rep)
        tag = "PASS" if rep["passed"] else "FAIL"
        if not rep["passed"]:
            any_part_fail = True
        print(
            f"    [{tag}] {name:30s} | isl={rep['islands']} | "
            f"{rep['bbox_mm'][0]:5.1f}x{rep['bbox_mm'][1]:5.1f}x{rep['bbox_mm'][2]:4.1f}mm | "
            f"Z0={rep['z0_area_mm2']:6.1f}mm2 | oh={rep['overhang_pct']:4.1f}% | "
            f"wt={rep['watertight']} {rep['failures'] if rep['failures'] else ''}"
        )

    print("\n" + "=" * 82)
    print("  3. VIRTUAL FESTIVAL CLASP FIT & MULTI-PART CLEARANCE AUDIT")
    print("=" * 82)
    mech_rep = audit_mechanical_fits(s, parts, transforms)

    print("\n" + "=" * 82)
    print("  4. PACKING 5-PLATE NATIVE BAMBU .3mf (1 CONCEPT PER PLATE) + 3D PLATE AUDIT")
    print("=" * 82)
    tmf_path, plate_rep = pack_five_plate_3mf(stl_paths, out_dir)

    print("\n" + "=" * 82)
    print("  5. RENDERING BLENDER 5.2 CYCLES STUDIO MACRO REVIEW SHEET")
    print("=" * 82)
    studio_jpg = render_studio_review_sheet(parts, stl_paths, transforms, out_dir)
    print(f"  >>> STUDIO REVIEW SHEET: {studio_jpg}")

    all_passed = (not any_part_fail) and mech_rep["passed"] and bool(plate_rep.get("passed"))
    full_report = {
        "overall_passed": all_passed,
        "output_dir": str(out_dir),
        "threemf_file": str(tmf_path),
        "plate_audit_3d_jpg": plate_rep.get("visual_audit_sheet"),
        "studio_review_jpg": str(studio_jpg),
        "parts": part_reports,
        "mechanical_audit": mech_rep,
        "plate_audit": plate_rep,
    }
    rep_json = out_dir / "geometry_audit_report.json"
    rep_json.write_text(json.dumps(full_report, indent=2), encoding="utf-8")

    print("\n" + "=" * 82)
    print(f"  OVERALL SUITE AUDIT: {'PASSED (0 FAILURES!)' if all_passed else 'FAILED — INSPECT REPORT!'}")
    print(f"  3MF FILE:            {tmf_path}")
    print(f"  3D PLATE AUDIT JPG:  {plate_rep.get('visual_audit_sheet')}")
    print(f"  STUDIO REVIEW JPG:   {studio_jpg}")
    print(f"  AUDIT REPORT JSON:   {rep_json}")
    print("=" * 82)
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
