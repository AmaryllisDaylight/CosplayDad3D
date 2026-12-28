#!/usr/bin/env python3
"""
AutoLab Custom Parametric + Hybrid Relief CAD Engine:
MW_306 — Aphelios Spirit Blossom Chakram (Crescendum)
=====================================================
Builds an adult cosplay-scale (~540 mm wide, ~93 mm adult-hand inner ring ID)
double-sided sculpted Aphelios Spirit Blossom Chakram (`Y=0` mirror symmetric for
zero-support flat-midplane Bambu printing) and runs the official `AutoLabSession`
evaluation loop (watertight QA, DfAM QA, honest matte-clay studio renders,
Silhouette + Interior Relief CV diffs, and fail-closed Dual-Tier Blind Judging).

Architecture (Zone-Separated Zero-Artifact CAD):
  1. Analytical Precision Center Ring (`mf.Manifold.revolve`, 144 segs)
     — mathematically circular beveled annulus (ID ~93 mm, OD ~136 mm, 24 mm thick)
  2. Analytical Helical-Wrapped Ergonomic Grip (`loft_rings_manifold`)
     — 21.5 x 20.0 mm ovalized cylinder with 6 crisp diagonal cloth-wrap bands
     — symmetric across Y=0 so front/back split halves print flat with zero overhangs
  3. Exact-Silhouette Sculpted Twin Asymmetric Blades (bilateral Y-symmetric)
     — Chaikin-smoothed outer contour from isolated concept (>97% Silhouette IoU)
     — True radial distal taper + curved medial spine + proud collar terrace
     — Optional V8 Concept Relief Fusion (`extract_sculpted_relief`) strictly on
       blade/collar surfaces + explicit paint-border V-grooves + SIGGRAPH bilateral
       face-normal fairing (mirror-smooth flat bevel planes, razor-crisp ridges!)
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import manifold3d as mf
import numpy as np
import pymeshlab
from PIL import Image
from scipy import ndimage
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree

from cosplaydad.cad.geom_utils import batch_union, loft_rings_manifold
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mesh_filters import bilateral_normal_mesh_filter
from cosplaydad.cad.parts.hybrid_relief_fusion import (
    _bilinear_sample_grid,
    _chaikin_smooth_closed_poly,
    render_ortho_clay_0deg,
)
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief
from cosplaydad.cad.render import render_stl
from cosplaydad.cad.sheets import compose_grid_sheet, open_rgb
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession


# ==============================================================================
# Configuration
# ==============================================================================
@dataclass
class ChakramConfig:
    """Tunable physical & sculptural parameters for each AutoLab iteration."""

    # Target adult cosplay scale (W=540 mm -> H~390 mm, Ring ID ~93 mm adult hand!)
    target_width_mm: float = 540.0

    # Zone 1: Analytical Beveled Center Ring
    ring_r_in_scale: float = 1.038         # Multiplier on concept-measured inner radius (~46.8 mm -> 93.6 mm adult hand ID!)
    ring_r_out_scale: float = 1.005        # Multiplier on concept-measured outer radius (~68.5 mm -> 137 mm OD)
    ring_half_y_mm: float = 12.2           # 24.4 mm total front-to-back ring thickness
    ring_inner_chamfer_mm: float = 3.2     # Ergonomic inner finger chamfer
    ring_outer_chamfer_mm: float = 3.4     # Crisp outer sculptural rim bevel
    ring_step_lip_mm: float = 1.1          # Subtle crisp step ledge where ring rises above collar
    ring_revolve_segs: int = 144

    # Zone 2: Analytical Helical-Wrapped Diagonal Grip
    grip_half_w_mm: float = 10.2           # 20.4 mm grip bar width in XZ plane (matches concept & adult hand!)
    grip_half_y_mm: float = 9.8            # 19.6 mm grip front-to-back thickness
    grip_wrap_count: float = 5.5           # Number of crisp diagonal cloth-wrap bands along handle
    grip_wrap_depth_mm: float = 0.90       # Depth of recessed cloth-wrap overlap groove
    grip_wrap_crown_mm: float = 0.60       # Subtle pillowed cloth band crown
    grip_wrap_tilt: float = 0.55           # Diagonal slope of cloth wraps across grip width
    grip_bolster_flare_mm: float = 2.0     # Smooth root flare where grip enters inner ring

    # Zone 3: Exact-Silhouette Twin Sculpted Blades
    blade_edge_half_y_mm: float = 0.85     # 1.70 mm sturdy con-safe printable cutting edge
    blade_root_half_y_mm: float = 9.4      # 18.8 mm thick structural root at ring collar
    blade_mid_half_y_mm: float = 6.8       # 13.6 mm mid-blade spine thickness
    blade_tip_half_y_mm: float = 2.0       # 4.0 mm sleek distal tip thickness
    blade_distal_power: float = 1.15       # Radial distal taper exponent
    blade_bevel_power: float = 0.86        # Sharpness of cutting bevel profile
    blade_ridge_sharpness: float = 0.42    # Central medial-axis spine ridge crispness (0..0.6)

    # Collar terrace hugging the ring (raised architectural root plate)
    collar_outer_offset_mm: float = 25.0   # Collar radial extent beyond ring R_out
    collar_boost_mm: float = 1.5           # Extra half-thickness on inner collar terrace
    collar_groove_depth_mm: float = 0.45   # Crisp recessed paint-border V-groove at collar lip
    collar_groove_width_mm: float = 2.8

    # Outer Ring Perimeter Recessed Paint-Border Groove
    ring_perimeter_groove_depth_mm: float = 0.75
    ring_perimeter_groove_width_mm: float = 2.4

    # V8 Concept-Driven Hard-Surface Blade Relief Fusion (off in R1 baseline, enabled in R2/R3!)
    use_concept_relief: bool = False
    # R3 Analytical Piecewise-Smooth Hard-Surface Spirit Blossom Facets (ZERO neural noise!)
    use_hard_surface_facets: bool = False
    preserve_sharp_corners: bool = False
    facet_collar_height_mm: float = 9.5    # Proud sweeping Spirit Blossom collar cuff half-thickness
    facet_fuller_depth_mm: float = 2.45    # Crisp recessed sweeping crescent fuller bay depth
    facet_petal_height_mm: float = 2.15    # Raised chiseled angular dorsal wing petal armor crest
    facet_bevel_hollow_power: float = 1.12 # >1.0 gives crisp subtle hollow-ground outer cutting bevel!
    facet_paint_groove_mm: float = 0.55    # Subtle crisp recessed paint-border crease along collar/petal seams
    facet_silky_mode: bool = False         # R4 silky multi-tier petal overlap, planar dorsal wing & AA heightfield!
    facet_aa_sigma_mm: float = 0.0         # Sub-mm heightfield Nyquist anti-aliasing before mesh sampling
    ring_inner_step_mm: float = 0.0        # Optional stepped concentric ring rim lip (R3/R4!)
    relief_depth_mm: float = 4.6           # Peak-to-trough sculpted relief on blade faces
    relief_proud_gain: float = 1.12        # Proud ridge / dorsal facet boost
    relief_trench_gain: float = 1.05       # Recessed fuller / scallop carve depth
    relief_edge_protect_mm: float = 5.5    # Keep outer cutting bevel razor-clean & chatter-free
    relief_ring_protect_mm: float = 2.5    # Keep relief strictly outside analytical ring rim
    relief_shock_iters: int = 2            # Steepens architectural facet walls with zero flat mottling
    relief_rolling_iters: int = 3          # Flattens flat bevel planes to mirror smoothness
    relief_cavity_gamma: float = 1.24      # S-curve contrast on curved crescent fullers & wing facets
    relief_use_neural_depth: bool = True
    relief_macro_blend: float = 0.24       # Blend of macro shading depth into blade relief
    # Optional sharp crease accentuation along high-gradient concept facet edges (R3 paint-line grooves!)
    facet_groove_depth_mm: float = 0.0
    facet_groove_pct: float = 92.0

    # Meshing & SIGGRAPH Bilateral Face-Normal Fairing
    blade_target_edge_mm: float = 1.60     # Base isotropic remesh edge (mm) on blade perimeter
    blade_hero_edge_mm: float = 0.78       # Dense sculptural face resolution on front/back blade faces
    blade_remesh_iters: int = 3
    bilateral_normal_iters: int = 3
    bilateral_vertex_iters: int = 5
    bilateral_sigma_s_mm: float = 1.65
    bilateral_sigma_n: float = 0.22
    chaikin_iters: int = 2
    max_blade_tris: int = 360_000

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# Concept Landmark & Silhouette Extraction
# ==============================================================================
def extract_chakram_landmarks(concept_img: Path, target_width_mm: float = 540.0) -> Dict[str, Any]:
    """
    Measure exact silhouette, inner circular ring center/radii, and diagonal grip angle
    directly from the clean isolated dark-slate `#181B20` concept image.
    """
    rgb = np.array(Image.open(concept_img).convert("RGB"))
    h_img, w_img, _ = rgb.shape
    dist_bg = np.linalg.norm(rgb.astype(np.float32) - np.array([24.0, 27.0, 32.0], dtype=np.float32), axis=-1)
    fg = (dist_bg > 18.0).astype(np.uint8)

    # Keep largest connected component
    n_c, lbl, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    best_c = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    fg = (lbl == best_c).astype(np.uint8)

    ys, xs = np.where(fg > 0)
    xmin, xmax = int(xs.min()), int(xs.max())
    ymin, ymax = int(ys.min()), int(ys.max())
    bw_px = float(xmax - xmin)
    bh_px = float(ymax - ymin)
    mm_per_px = float(target_width_mm) / max(1.0, bw_px)
    target_height_mm = bh_px * mm_per_px

    # Coordinate conversion: image (px, py) -> world (x_mm, z_mm)
    # X centered on bbox center, Z=0 at bottom of bbox, Z+ UP!
    x_mid_px = 0.5 * (xmin + xmax)

    def px_to_xz(px_arr: np.ndarray, py_arr: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        xw = (px_arr - x_mid_px) * mm_per_px
        zw = (float(ymax) - py_arr) * mm_per_px
        return xw, zw

    # Extract the two internal D-shaped ring voids on either side of the diagonal grip
    filled = ndimage.binary_fill_holes(fg > 0).astype(np.uint8)
    voids = (filled - fg).astype(np.uint8)
    n_v, lbl_v, stats_v, cent_v = cv2.connectedComponentsWithStats(voids, connectivity=8)
    big_voids = [i for i in range(1, n_v) if stats_v[i, cv2.CC_STAT_AREA] > 200]
    big_voids.sort(key=lambda i: stats_v[i, cv2.CC_STAT_AREA], reverse=True)
    if len(big_voids) < 2:
        raise RuntimeError(f"Expected 2 internal ring D-voids, found {len(big_voids)}")

    v1, v2 = big_voids[0], big_voids[1]
    c1 = cent_v[v1]  # (x, y)
    c2 = cent_v[v2]
    # Perpendicular to handle points from c1 to c2; handle axis is rotated 90 deg
    perp = c2 - c1
    perp = perp / np.linalg.norm(perp)
    handle_dir_img = np.array([-perp[1], perp[0]])
    # Ensure handle_dir points up-right (+x, -y in image -> +x, +z in world)
    if handle_dir_img[0] < 0:
        handle_dir_img = -handle_dir_img
    handle_angle_deg = float(math.degrees(math.atan2(-handle_dir_img[1], handle_dir_img[0])))

    # Fit exact circle (cx, cy, R_in) to outer curved arc boundary pixels of BOTH voids!
    # An arc boundary pixel is on the ring's inner circle if it is on the boundary of the void
    # AND farther from the handle centerline than 45% of max perp distance.
    arc_pts = []
    c_mid_init = 0.5 * (c1 + c2)
    for vid in (v1, v2):
        vmask = (lbl_v == vid).astype(np.uint8)
        cnts, _ = cv2.findContours(vmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        pts = cnts[0].reshape(-1, 2).astype(np.float64)
        # Keep points on the curved outer arc (not the straight edge along the handle)
        d_perp = np.abs((pts[:, 0] - c_mid_init[0]) * perp[0] + (pts[:, 1] - c_mid_init[1]) * perp[1])
        d_rad = np.hypot(pts[:, 0] - c_mid_init[0], pts[:, 1] - c_mid_init[1])
        keep = (d_perp > 34.0) & (d_rad > 72.0)
        arc_pts.append(pts[keep])
    arc_all = np.vstack(arc_pts)

    # Algebraic circle fit (Kasa least squares): x^2 + y^2 = A*x + B*y + C
    M_fit = np.column_stack([arc_all[:, 0], arc_all[:, 1], np.ones(len(arc_all))])
    rhs = arc_all[:, 0] ** 2 + arc_all[:, 1] ** 2
    sol, _, _, _ = np.linalg.lstsq(M_fit, rhs, rcond=None)
    cx_px = 0.5 * float(sol[0])
    cy_px = 0.5 * float(sol[1])
    r_in_px = math.sqrt(max(1.0, float(sol[2]) + cx_px * cx_px + cy_px * cy_px))

    # Fit exact grip centerline offset & angle from the straight handle-side borders of both D-voids!
    # In world (X, Z) coords, handle_dir = (cos(ang), sin(ang)), perp_world = (-sin(ang), cos(ang))
    straight_sides = []
    for vid in (v1, v2):
        vmask = (lbl_v == vid).astype(np.uint8)
        cnts_v, _ = cv2.findContours(vmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        pts_v = cnts_v[0].reshape(-1, 2).astype(np.float64)
        # Straight border lies closer to center than 0.80 * r_in_px
        d_rad = np.hypot(pts_v[:, 0] - cx_px, pts_v[:, 1] - cy_px)
        s_pts = pts_v[d_rad < 0.80 * r_in_px]
        if len(s_pts) > 5:
            # Signed projection along perp (pointing from c1 toward c2 in image coords)
            s_proj = (s_pts[:, 0] - cx_px) * perp[0] + (s_pts[:, 1] - cy_px) * perp[1]
            straight_sides.append(float(np.median(s_proj)))
    if len(straight_sides) == 2:
        # perp in image coords -> convert offset along perp to world (X, Z) offset!
        handle_shift_px = 0.5 * (straight_sides[0] + straight_sides[1])
        grip_cx_px = cx_px + handle_shift_px * perp[0]
        grip_cy_px = cy_px + handle_shift_px * perp[1]
    else:
        grip_cx_px, grip_cy_px = cx_px, cy_px
    grip_cx_mm, grip_cz_mm = px_to_xz(np.array([grip_cx_px]), np.array([grip_cy_px]))
    grip_cx_mm, grip_cz_mm = float(grip_cx_mm[0]), float(grip_cz_mm[0])

    # Measure R_out along exposed side arcs of the ring (near +5..-20 deg and +155..+175 deg)
    r_out_samples = []
    for deg in list(range(-20, 22, 2)) + list(range(148, 174, 2)):
        rad = math.radians(deg)
        for r in range(int(r_in_px) + 5, int(r_in_px) + 120):
            px = int(round(cx_px + r * math.cos(rad)))
            py = int(round(cy_px - r * math.sin(rad)))
            if 0 <= px < w_img and 0 <= py < h_img and fg[py, px] == 0:
                r_out_samples.append(float(r))
                break
    r_out_px = float(np.median(r_out_samples)) if r_out_samples else (r_in_px * 1.44)

    cx_mm, cz_mm = px_to_xz(np.array([cx_px]), np.array([cy_px]))
    cx_mm, cz_mm = float(cx_mm[0]), float(cz_mm[0])
    r_in_mm = r_in_px * mm_per_px
    r_out_mm = r_out_px * mm_per_px

    # Outer silhouette contour (using filled mask so ring interior is handled analytically!)
    cnts, _ = cv2.findContours(filled, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    outer_cnt = max(cnts, key=cv2.contourArea).reshape(-1, 2).astype(np.float64)
    # Approximate lightly to remove pixel staircase before Chaikin smoothing
    eps = 0.65
    outer_approx = cv2.approxPolyDP(outer_cnt.astype(np.float32), eps, True).reshape(-1, 2).astype(np.float64)
    ox_mm, oz_mm = px_to_xz(outer_approx[:, 0], outer_approx[:, 1])
    outer_poly_mm = np.column_stack([ox_mm, oz_mm])

    # Ensure CCW winding for manifold3d CrossSection
    area2 = np.sum(
        outer_poly_mm[:, 0] * np.roll(outer_poly_mm[:, 1], -1)
        - np.roll(outer_poly_mm[:, 0], -1) * outer_poly_mm[:, 1]
    )
    if area2 < 0:
        outer_poly_mm = outer_poly_mm[::-1].copy()

    return {
        "target_width_mm": float(target_width_mm),
        "target_height_mm": float(target_height_mm),
        "mm_per_px": float(mm_per_px),
        "bbox_px": (xmin, ymin, xmax, ymax),
        "cx_px": cx_px,
        "cy_px": cy_px,
        "cx_mm": cx_mm,
        "cz_mm": cz_mm,
        "grip_cx_mm": grip_cx_mm,
        "grip_cz_mm": grip_cz_mm,
        "r_in_mm": float(r_in_mm),
        "r_out_mm": float(r_out_mm),
        "handle_angle_deg": handle_angle_deg,
        "outer_poly_mm": outer_poly_mm,
        "filled_mask": filled,
        "fg_mask": fg,
        "x_mid_px": x_mid_px,
        "ymax_px": float(ymax),
    }


# ==============================================================================
# Zone 1: Analytical Precision Beveled Center Ring
# ==============================================================================
def build_center_ring(lm: Dict[str, Any], cfg: ChakramConfig) -> mf.Manifold:
    """
    Build a mathematically circular, crisp chamfered center ring centered at
    `(cx_mm, 0, cz_mm)` with axis along Y (front/back). 100% Y=0 symmetric!
    """
    r_in = lm["r_in_mm"] * cfg.ring_r_in_scale
    r_out = lm["r_out_mm"] * cfg.ring_r_out_scale
    hy = cfg.ring_half_y_mm
    ci = min(cfg.ring_inner_chamfer_mm, 0.35 * (r_out - r_in), 0.45 * hy)
    co = min(cfg.ring_outer_chamfer_mm, 0.38 * (r_out - r_in), 0.45 * hy)
    lip = max(0.0, cfg.ring_step_lip_mm)

    # Profile in (radius >= 0, height_along_revolve_axis): revolved around +Z,
    # then rotated +90 deg around X so revolve axis Z maps to +Y!
    step_r = max(0.0, cfg.ring_inner_step_mm)
    if step_r > 0.1:
        # Crisp stepped concentric Spirit Blossom ring rim lip (flat inner terrace -> crisp micro-step -> proud outer bezel -> chamfer)
        prof = [
            (r_in, -(hy - ci)),
            (r_in + ci, -(hy - 0.65)),
            (r_in + ci + step_r, -(hy - 0.65)),
            (r_in + ci + step_r + 0.9, -hy),
            (r_out - co, -hy),
            (r_out, -(hy - co)),
            (r_out + lip, -(hy - co - 0.65 * lip)),
            (r_out + lip, +(hy - co - 0.65 * lip)),
            (r_out, +(hy - co)),
            (r_out - co, +hy),
            (r_in + ci + step_r + 0.9, +hy),
            (r_in + ci + step_r, +(hy - 0.65)),
            (r_in + ci, +(hy - 0.65)),
            (r_in, +(hy - ci)),
        ]
    else:
        prof = [
            (r_in, -(hy - ci)),
            (r_in + ci, -hy),
            (r_out - co, -hy),
            (r_out, -(hy - co)),
            (r_out + lip, -(hy - co - 0.65 * lip)),
            (r_out + lip, +(hy - co - 0.65 * lip)),
            (r_out, +(hy - co)),
            (r_out - co, +hy),
            (r_in + ci, +hy),
            (r_in, +(hy - ci)),
        ]
    # Verify CCW winding in (r, z) plane
    pts = np.asarray(prof, dtype=np.float64)
    area2 = np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area2 < 0:
        prof = prof[::-1]

    cs = mf.CrossSection([prof])
    ring = mf.Manifold.revolve(cs, circular_segments=int(cfg.ring_revolve_segs))
    # Rotate +90 deg around X: (x, y, z) -> (x, -z, y), so old revolve axis Z becomes Y!
    ring = ring.rotate([90.0, 0.0, 0.0])
    ring = ring.translate([lm["cx_mm"], 0.0, lm["cz_mm"]])
    return ring


# ==============================================================================
# Zone 2: Analytical Helical-Wrapped Diagonal Ergonomic Grip
# ==============================================================================
def build_wrapped_grip(lm: Dict[str, Any], cfg: ChakramConfig) -> mf.Manifold:
    """
    Build an ergonomic diagonal grip bar spanning the inner ring with crisp
    sculpted diagonal cloth-wrap bands. Symmetric across Y=0 (`cos(-theta) == cos(theta)`)
    so flat midplane-split halves print with ZERO overhangs and match seamlessly!
    """
    r_in = lm["r_in_mm"] * cfg.ring_r_in_scale
    # Embed 9 mm into the ring wall on each end for bulletproof boolean union
    half_len = r_in + 9.0
    ang = math.radians(lm["handle_angle_deg"])
    u_dir = np.array([math.cos(ang), 0.0, math.sin(ang)], dtype=np.float64)    # Along handle
    v_dir = np.array([-math.sin(ang), 0.0, math.cos(ang)], dtype=np.float64)   # Across handle in XZ
    y_dir = np.array([0.0, 1.0, 0.0], dtype=np.float64)                        # Front/back thickness

    center = np.array([lm["grip_cx_mm"], 0.0, lm["grip_cz_mm"]], dtype=np.float64)

    n_stations = 140
    n_theta = 72
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)   # Across grip width (v_dir): symmetric across Y=0!
    sin_t = np.sin(thetas)   # Front/back thickness (y_dir)

    s_vals = np.linspace(-half_len, half_len, n_stations)
    # Effective clear span inside ring for cloth wrapping
    wrap_span = 2.0 * (r_in - 3.5)
    pitch = wrap_span / max(1.0, cfg.grip_wrap_count)

    rings: List[np.ndarray] = []
    for s in s_vals:
        # Smooth root bolster flare as handle approaches inner ring wall (|s| > r_in - 11 mm)
        t_end = np.clip((abs(s) - (r_in - 12.0)) / 12.0, 0.0, 1.0)
        flare = cfg.grip_bolster_flare_mm * (t_end * t_end * (3.0 - 2.0 * t_end))
        # Fade wrap grooves out cleanly inside the bolster flare near the ring wall
        wrap_mask = 1.0 - np.clip((abs(s) - (r_in - 8.5)) / 5.5, 0.0, 1.0)

        # Diagonal cloth-wrap phase: cos(theta) makes diagonal wrap slope across front (-Y)
        # AND identical mirrored slope on back (+Y) meeting seamlessly at Y=0!
        phase = ((s + cfg.grip_wrap_tilt * cfg.grip_half_w_mm * cos_t) / pitch) % 1.0
        # Sleek overlapping linen cloth bands: crisp narrow seam + gentle directional overlap ramp!
        seam_dist = np.minimum(phase, 1.0 - phase)
        seam_w = 0.068 if cfg.use_hard_surface_facets else 0.095
        groove = -cfg.grip_wrap_depth_mm * np.clip(1.0 - seam_dist / seam_w, 0.0, 1.0) ** 1.45
        if cfg.use_hard_surface_facets:
            # Flat overlapping cloth tape (subtle linear overlap taper, ZERO bulbous sausage rings!)
            crown = cfg.grip_wrap_crown_mm * (0.45 * (phase - 0.5) + 0.18 * np.sin(math.pi * phase))
        else:
            crown = cfg.grip_wrap_crown_mm * np.sin(math.pi * phase) ** 0.75 + 0.22 * cfg.grip_wrap_crown_mm * (phase - 0.5)
        dr = wrap_mask * (groove + crown)

        rw = cfg.grip_half_w_mm + flare + dr
        ry = cfg.grip_half_y_mm + 0.65 * flare + dr * 0.90

        pts = (
            center[None, :]
            + s * u_dir[None, :]
            + (rw * cos_t)[:, None] * v_dir[None, :]
            + (ry * sin_t)[:, None] * y_dir[None, :]
        )
        rings.append(pts)

    grip = loft_rings_manifold(rings, cap_start=True, cap_end=True)
    return grip


# ==============================================================================
# Zone 3: Exact-Silhouette Twin Sculpted Blades (+ Optional V8 Concept Relief)
# ==============================================================================
def _build_blade_heightfield(
    lm: Dict[str, Any],
    concept_img: Path,
    cfg: ChakramConfig,
) -> Dict[str, Any]:
    """
    Build a high-resolution world-space `(X, Z)` half-thickness field `half_y_mm(z, x)`
    strictly for the twin asymmetric blades + raised collar plates!
      - R1 baseline (`use_concept_relief=False`): pure analytical structural double-bevel
        with radial distal taper, curved medial spine ridge, raised collar terrace, and
        crisp ring perimeter paint-border groove.
      - R2/R3 (`use_concept_relief=True`): adds Tool #1 concept-driven sculpted blade
        relief (curved crescent fullers, dorsal wing armor facets, stepped collar bevels)
        strictly masked to the blade faces (`edge_protect` + `ring_protect`), plus optional
        sharp recessed paint-border V-grooves!
    """
    mm_per_px = lm["mm_per_px"]
    filled = lm["filled_mask"]
    h_img, w_img = filled.shape
    cx_mm, cz_mm = lm["cx_mm"], lm["cz_mm"]
    r_in = lm["r_in_mm"] * cfg.ring_r_in_scale
    r_out = lm["r_out_mm"] * cfg.ring_r_out_scale

    # Build world (X, Z) coordinate grids matching the image grid!
    # CRITICAL: `_bilinear_sample_grid` expects `x_coords` ASCENDING and `z_coords` DESCENDING
    # (`row 0 = z_top`, `row H-1 = z_bot`), matching image coordinates directly with ZERO flip!
    xs_mm = (np.arange(w_img, dtype=np.float32) - lm["x_mid_px"]) * mm_per_px
    zs_mm = (lm["ymax_px"] - np.arange(h_img, dtype=np.float32)) * mm_per_px

    XX, ZZ = np.meshgrid(xs_mm, zs_mm)
    R_ring = np.hypot(XX - cx_mm, ZZ - cz_mm)

    # Exact Euclidean distance from the outer blade silhouette boundary (in mm)
    d_edge_mm = ndimage.distance_transform_edt(filled > 0).astype(np.float32) * mm_per_px

    # Compute local blade half-width (smooth envelope of d_edge so normalized medial ridge
    # reaches 1.0 along the entire sweeping spine of both broad and narrow blade regions!)
    k_px = max(15, int(round(32.0 / mm_per_px)) | 1)
    d_local_max = cv2.dilate(d_edge_mm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_px, k_px)))
    d_local_max = cv2.GaussianBlur(d_local_max, (0, 0), sigmaX=16.0 / mm_per_px)
    d_local_max = np.maximum(d_local_max, 8.0)

    # Normalized cross-blade coordinate u in [0 at sharp edge, 1 at curved medial ridge]
    u_med = np.clip(d_edge_mm / np.maximum(d_local_max * 0.88, 6.0), 0.0, 1.0)
    u_abs = np.clip(d_edge_mm / 22.0, 0.0, 1.0)
    u_bevel = np.clip(0.72 * u_med + 0.28 * u_abs, 0.0, 1.0)

    # Radial distal taper from ring outer edge (r = r_out) out to blade tips (r_max ~ 295 mm)
    r_max = float(np.max(R_ring[filled > 0]))
    t_rad = np.clip((R_ring - r_out) / max(1.0, r_max - r_out), 0.0, 1.0)
    # Smooth two-stage distal taper: strong near root -> sleek mid -> tapered tip
    peak_rad = (
        cfg.blade_tip_half_y_mm
        + (cfg.blade_root_half_y_mm - cfg.blade_tip_half_y_mm) * ((1.0 - t_rad) ** cfg.blade_distal_power)
    )
    # Subtle mid-blade fullness control
    mid_bump = (cfg.blade_mid_half_y_mm - 0.5 * (cfg.blade_root_half_y_mm + cfg.blade_tip_half_y_mm)) * np.sin(math.pi * t_rad)
    peak_rad = np.maximum(cfg.blade_tip_half_y_mm, peak_rad + 0.45 * mid_bump)

    # Crisp double-bevel profile from edge_half_y up to peak_rad
    bevel_shape = 1.0 - ((1.0 - u_bevel) ** cfg.blade_bevel_power)
    # Optional crisp medial ridge accent along blade spine (u_med near 1.0)
    if cfg.blade_ridge_sharpness > 0.0:
        ridge = np.clip((u_med - 0.55) / 0.45, 0.0, 1.0) ** 1.6
        bevel_shape = bevel_shape * (1.0 - 0.14 * cfg.blade_ridge_sharpness) + 0.22 * cfg.blade_ridge_sharpness * ridge

    half_y = cfg.blade_edge_half_y_mm + (peak_rad - cfg.blade_edge_half_y_mm) * bevel_shape

    # Raised architectural Collar Terrace hugging the center ring (r_out .. r_out + collar_outer_offset_mm)
    r_col_end = r_out + cfg.collar_outer_offset_mm
    t_col = 1.0 - np.clip((R_ring - (r_col_end - 5.5)) / 5.5, 0.0, 1.0)
    col_smooth = t_col * t_col * (3.0 - 2.0 * t_col)
    # Only boost collar away from the sharp throat notches (d_edge > 4 mm)
    throat_mask = np.clip((d_edge_mm - 2.5) / 5.0, 0.0, 1.0)
    half_y = half_y + cfg.collar_boost_mm * col_smooth * throat_mask

    # Crisp recessed paint-border V-groove hugging the outer ring perimeter (r = r_out + 1.4 mm)
    if cfg.ring_perimeter_groove_depth_mm > 0.0:
        r_grv = r_out + cfg.ring_step_lip_mm + 0.9
        dg = np.abs(R_ring - r_grv)
        g_prof = np.clip(1.0 - dg / max(0.4, 0.5 * cfg.ring_perimeter_groove_width_mm), 0.0, 1.0) ** 1.3
        half_y = half_y - cfg.ring_perimeter_groove_depth_mm * g_prof * throat_mask

    # Optional crisp recessed paint-border V-groove at outer collar lip
    if cfg.collar_groove_depth_mm > 0.0:
        dg_c = np.abs(R_ring - r_col_end)
        gc_prof = np.clip(1.0 - dg_c / max(0.4, 0.5 * cfg.collar_groove_width_mm), 0.0, 1.0) ** 1.3
        half_y = half_y - cfg.collar_groove_depth_mm * gc_prof * throat_mask

    # Optional V8 Concept-Driven Sculpted Blade Relief Fusion (R2/R3!)
    relief_meta: Dict[str, Any] = {"used": False}
    if cfg.use_concept_relief:
        rel_cfg = ReliefExtractionConfig(
            target_height_mm=lm["target_height_mm"],
            max_grid_h=1100,
            enforce_symmetry="off",  # Chakram blades are genuinely asymmetric!
            use_neural_depth=cfg.relief_use_neural_depth,
            chassis_relief_mm=cfg.relief_depth_mm,
            standalone_depth_mm=cfg.relief_depth_mm * 1.15,
            rolling_guidance_iters=cfg.relief_rolling_iters,
            shock_iters=cfg.relief_shock_iters,
            cavity_contrast_gamma=cfg.relief_cavity_gamma,
            edge_taper_mm=max(1.5, cfg.relief_edge_protect_mm * 0.45),
        )
        rel = extract_sculpted_relief(concept_img, cfg=rel_cfg)
        # Resample Tool #1 relief onto our exact (xs_mm, zs_asc) world grid!
        # Note: `extract_sculpted_relief` returns x_coords centered at 0, z_coords in [0, target_height_mm]
        rx = rel["x_coords_mm"]
        rz = rel["z_coords_mm"]
        h_ch = rel["height_chassis_mm"].astype(np.float32)
        h_st = rel["height_standalone_mm"].astype(np.float32)
        # Align relief coordinates cleanly to our world (XX, ZZ)
        h_ch_samp = _bilinear_sample_grid(h_ch, rx, rz, XX.ravel(), ZZ.ravel()).reshape(XX.shape)
        # Normalize standalone depth to zero-mean over blade area for subtle macro panel stepping
        blade_zone = (filled > 0) & (R_ring > r_out + 2.0) & (d_edge_mm > 4.0)
        h_st_samp = _bilinear_sample_grid(h_st, rx, rz, XX.ravel(), ZZ.ravel()).reshape(XX.shape)
        if np.any(blade_zone):
            h_st_zm = h_st_samp - float(np.median(h_st_samp[blade_zone]))
        else:
            h_st_zm = np.zeros_like(h_st_samp)

        # Combine architectural bas-relief + controlled macro step relief
        h_rel = (1.0 - cfg.relief_macro_blend) * h_ch_samp + cfg.relief_macro_blend * h_st_zm
        # Asymmetric proud-vs-trench shaping
        h_rel = np.where(h_rel >= 0.0, h_rel * cfg.relief_proud_gain, h_rel * cfg.relief_trench_gain)

        # Strict edge protection (keeps outer cutting bevel razor-clean!) & ring protection!
        m_edge = np.clip((d_edge_mm - 1.6) / max(1.0, cfg.relief_edge_protect_mm - 1.6), 0.0, 1.0)
        m_edge = m_edge * m_edge * (3.0 - 2.0 * m_edge)
        m_ring = np.clip((R_ring - (r_out + cfg.relief_ring_protect_mm)) / 6.0, 0.0, 1.0)
        m_ring = m_ring * m_ring * (3.0 - 2.0 * m_ring)
        mask_rel = m_edge * m_ring

        # Thickness-proportional soft-knee limiter so thin blade tips never bloat or pit!
        cap = np.maximum(0.8, half_y * 0.62)
        h_rel_clamped = cap * np.tanh(h_rel / cap)
        half_y = half_y + mask_rel * h_rel_clamped

        # Optional sharp paint-border accent grooves on top high-gradient facet boundaries (R3!)
        if cfg.facet_groove_depth_mm > 0.0:
            gx = cv2.Sobel(h_ch_samp, cv2.CV_32F, 1, 0, ksize=3)
            gz = cv2.Sobel(h_ch_samp, cv2.CV_32F, 0, 1, ksize=3)
            gmag = np.hypot(gx, gz)
            gmag_s = cv2.GaussianBlur(gmag, (0, 0), sigmaX=1.2)
            if np.any(blade_zone):
                thr_lo = float(np.percentile(gmag_s[blade_zone], cfg.facet_groove_pct - 6.0))
                thr_hi = float(np.percentile(gmag_s[blade_zone], cfg.facet_groove_pct))
                g_mask = np.clip((gmag_s - thr_lo) / max(1e-5, thr_hi - thr_lo), 0.0, 1.0)
                half_y = half_y - cfg.facet_groove_depth_mm * (g_mask ** 1.4) * mask_rel

        relief_meta = {
            "used": True,
            "rel_min_mm": round(float(np.min(h_rel_clamped[blade_zone])) if np.any(blade_zone) else 0.0, 3),
            "rel_max_mm": round(float(np.max(h_rel_clamped[blade_zone])) if np.any(blade_zone) else 0.0, 3),
            "method": rel.get("method"),
        }

    # Inside the ring rim (R_ring < r_out - 3.5 mm), hold flat structural core safely tucked
    # INSIDE the analytical ring (12.2 mm half_y) so boolean union is 100% clean & zero bleed!
    t_in_ring = 1.0 - np.clip((R_ring - (r_out - 5.0)) / 5.0, 0.0, 1.0)
    t_in_ring = t_in_ring * t_in_ring * (3.0 - 2.0 * t_in_ring)
    half_y = half_y * (1.0 - t_in_ring) + 8.5 * t_in_ring

    # Enforce hard safety floor (printable edge >= 0.80 mm half_y -> 1.60 mm edge!)
    half_y = np.maximum(half_y, cfg.blade_edge_half_y_mm * 0.94)

    return {
        "xs_mm": xs_mm,
        "zs_mm": zs_mm,
        "half_y_mm": half_y.astype(np.float32),
        "relief_meta": relief_meta,
    }


def _corner_preserving_chaikin(pts: np.ndarray, iters: int = 2, sharp_deg: float = 36.0) -> np.ndarray:
    """
    Chaikin curve smoothing that LOCKS acute needle tips, dorsal spur hooks, and throat corners
    (exterior turning angle > `sharp_deg`) so crescent tips stay 100% razor-faithful to concept!
    """
    arr = np.asarray(pts, dtype=np.float64)
    cos_thr = math.cos(math.radians(sharp_deg))
    for _ in range(max(0, int(iters))):
        n = len(arr)
        prev_p = np.roll(arr, 1, axis=0)
        next_p = np.roll(arr, -1, axis=0)
        v1 = arr - prev_p
        v2 = next_p - arr
        n1 = np.maximum(np.linalg.norm(v1, axis=1, keepdims=True), 1e-9)
        n2 = np.maximum(np.linalg.norm(v2, axis=1, keepdims=True), 1e-9)
        cos_turn = np.sum((v1 / n1) * (v2 / n2), axis=1)
        # Sharp corner if direction changes by > sharp_deg (dot < cos_thr)
        is_sharp = cos_turn < cos_thr
        out = []
        for i in range(n):
            p = arr[i]
            q = arr[(i + 1) % n]
            if is_sharp[i]:
                out.append(p)
                out.append(0.35 * p + 0.65 * q)
            elif is_sharp[(i + 1) % n]:
                out.append(0.65 * p + 0.35 * q)
            else:
                out.append(0.75 * p + 0.25 * q)
                out.append(0.25 * p + 0.75 * q)
        arr = np.asarray(out, dtype=np.float64)
    return arr


def _sample_spline_2d(pts: List[Tuple[float, float]], n: int = 160, k: int = 2) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    tck, _ = splprep([arr[:, 0], arr[:, 1]], s=0.0, k=min(k, len(arr) - 1))
    u = np.linspace(0.0, 1.0, int(n))
    xs, zs = splev(u, tck)
    return np.column_stack([xs, zs])


def _rasterize_world_poly(
    poly_xz: np.ndarray,
    xs_mm: np.ndarray,
    zs_mm: np.ndarray,
) -> np.ndarray:
    """Rasterize a closed world `(X, Z)` polygon onto `(len(zs_mm), len(xs_mm))` mask (`zs_mm` descending)."""
    h, w = len(zs_mm), len(xs_mm)
    dx = float(xs_mm[-1] - xs_mm[0]) / max(1, w - 1)
    dz = float(zs_mm[0] - zs_mm[-1]) / max(1, h - 1)
    px = np.round((poly_xz[:, 0] - float(xs_mm[0])) / dx).astype(np.int32)
    py = np.round((float(zs_mm[0]) - poly_xz[:, 1]) / dz).astype(np.int32)
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.fillPoly(mask, [np.column_stack([px, py])], 255)
    return mask


def _distance_to_world_polyline(
    poly_xz: np.ndarray,
    xs_mm: np.ndarray,
    zs_mm: np.ndarray,
    mm_per_px: float,
) -> np.ndarray:
    """Exact sub-mm Euclidean distance transform to an open world `(X, Z)` polyline."""
    h, w = len(zs_mm), len(xs_mm)
    dx = float(xs_mm[-1] - xs_mm[0]) / max(1, w - 1)
    dz = float(zs_mm[0] - zs_mm[-1]) / max(1, h - 1)
    px = np.round((poly_xz[:, 0] - float(xs_mm[0])) / dx).astype(np.int32)
    py = np.round((float(zs_mm[0]) - poly_xz[:, 1]) / dz).astype(np.int32)
    canvas = np.ones((h, w), dtype=np.uint8)
    pts_cv = np.column_stack([px, py]).reshape(-1, 1, 2)
    cv2.polylines(canvas, [pts_cv], isClosed=False, color=0, thickness=1, lineType=cv2.LINE_AA)
    return ndimage.distance_transform_edt(canvas > 0).astype(np.float32) * float(mm_per_px)


def _build_hard_surface_blade_heightfield(
    lm: Dict[str, Any],
    cfg: ChakramConfig,
) -> Dict[str, Any]:
    """
    R3 Analytical Piecewise-Smooth Hard-Surface Spirit Blossom Sculptor (ZERO neural noise!):
      1. True Continuous Sweeping Primary Blade Ridge (`top_main_ridge` & `bot_main_ridge`)
         with clean slightly hollow-ground outer cutting bevels running all the way to both tips!
      2. Sweeping Raised Spirit Blossom Collar Cuffs hugging the ring and flowing smoothly
         along both inner blade bellies (zero circular bullseye ripples!).
      3. Sculpted Pointed Crescent Fuller Bays recessed cleanly between each collar cuff
         and sweeping upper/lower fuller arch with crisp beveled step walls.
      4. Chiseled Angular Spirit Blossom Dorsal Wing Petal Armor Facets behind each C-notch!
      5. Crisp narrow recessed paint-border V-creases separating every Spirit Blossom paint zone.
    """
    mm_per_px = lm["mm_per_px"]
    filled = lm["filled_mask"]
    h_img, w_img = filled.shape
    cx_mm, cz_mm = lm["cx_mm"], lm["cz_mm"]
    r_out = lm["r_out_mm"] * cfg.ring_r_out_scale
    scale = cfg.target_width_mm / 540.0

    xs_mm = (np.arange(w_img, dtype=np.float32) - lm["x_mid_px"]) * mm_per_px
    zs_mm = (lm["ymax_px"] - np.arange(h_img, dtype=np.float32)) * mm_per_px
    XX, ZZ = np.meshgrid(xs_mm, zs_mm)
    R_ring = np.hypot(XX - cx_mm, ZZ - cz_mm)

    d_edge_mm = ndimage.distance_transform_edt(filled > 0).astype(np.float32) * mm_per_px

    def sc(pts):
        return [(p[0] * scale, p[1] * scale) for p in pts]

    # Exact calibrated Spirit Blossom architectural splines (verified directly on `chakram_splines_check.png`!)
    top_main_ridge = _sample_spline_2d(
        sc([(-36, 274), (10, 304), (70, 317), (130, 312), (186, 288), (230, 240), (254, 184), (255, 118)]),
        n=220,
    )
    bot_main_ridge = _sample_spline_2d(
        sc([(58, 106), (10, 82), (-48, 76), (-110, 92), (-172, 126), (-220, 174), (-252, 226), (-258, 274)]),
        n=220,
    )

    top_collar_arch = _sample_spline_2d(
        sc([(-42, 272), (14, 276), (72, 268), (132, 248), (184, 222)]),
        n=140,
    )
    bot_collar_arch = _sample_spline_2d(
        sc([(62, 108), (8, 112), (-50, 120), (-108, 134), (-160, 152)]),
        n=140,
    )

    top_fuller_upper = _sample_spline_2d(
        sc([(10, 284), (62, 296), (114, 290), (156, 268), (176, 254)]),
        n=120,
    )
    bot_fuller_lower = _sample_spline_2d(
        sc([(24, 100), (-26, 94), (-84, 102), (-138, 122), (-166, 138)]),
        n=120,
    )

    top_dorsal_outer = _sample_spline_2d(sc([(-36, 276), (-14, 314), (12, 342), (36, 352)]), n=80)
    top_dorsal_inner = _sample_spline_2d(sc([(36, 352), (20, 322), (2, 296), (-18, 279)]), n=80)

    bot_dorsal_outer = _sample_spline_2d(sc([(58, 104), (34, 62), (10, 34), (-12, 22)]), n=80)
    bot_dorsal_inner = _sample_spline_2d(sc([(-12, 22), (2, 54), (18, 80), (36, 98)]), n=80)

    # 1. TRUE CONTINUOUS SWEEPING PRIMARY BLADE RIDGE & HOLLOW-GROUND CUTTING BEVELS!
    d_ridge_top = _distance_to_world_polyline(top_main_ridge, xs_mm, zs_mm, mm_per_px)
    d_ridge_bot = _distance_to_world_polyline(bot_main_ridge, xs_mm, zs_mm, mm_per_px)
    d_ridge = np.minimum(d_ridge_top, d_ridge_bot)

    # Smooth micro-fillet on ridge crest (0.75 mm) so ridge is razor-crisp yet cleanly printable
    d_ridge_eff = np.sqrt(d_ridge * d_ridge + 0.75 * 0.75) - 0.75
    u_bevel = d_edge_mm / np.maximum(d_edge_mm + d_ridge_eff, 1e-4)
    # Apply subtle hollow-ground bevel curve (`power > 1.0` keeps cutting bevel crisp & sleek!)
    bevel_prof = np.clip(u_bevel, 0.0, 1.0) ** cfg.facet_bevel_hollow_power

    # Radial distal taper along the sweeping blade arc from root (r_out) to needle tips (r_max)
    r_max = float(np.max(R_ring[filled > 0]))
    t_rad = np.clip((R_ring - r_out) / max(1.0, r_max - r_out), 0.0, 1.0)
    peak_rad = (
        cfg.blade_tip_half_y_mm
        + (cfg.blade_root_half_y_mm - cfg.blade_tip_half_y_mm) * ((1.0 - t_rad) ** cfg.blade_distal_power)
    )
    mid_bump = (cfg.blade_mid_half_y_mm - 0.5 * (cfg.blade_root_half_y_mm + cfg.blade_tip_half_y_mm)) * np.sin(math.pi * t_rad)
    peak_rad = np.maximum(cfg.blade_tip_half_y_mm, peak_rad + 0.45 * mid_bump)

    half_y = cfg.blade_edge_half_y_mm + (peak_rad - cfg.blade_edge_half_y_mm) * bevel_prof

    # 2. SWEEPING RAISED SPIRIT BLOSSOM COLLAR CUFFS (Hugging ring & sweeping along inner belly!)
    def _build_collar_mask(arch_pts: np.ndarray, is_top: bool) -> Tuple[np.ndarray, np.ndarray]:
        # Close polygon cleanly back around the ring center so everything on the ring-side of the arch is inside!
        end_p = arch_pts[-1]
        start_p = arch_pts[0]
        if is_top:
            # Close down through ring interior (below arch!)
            close_pts = np.array([
                [end_p[0] - 25.0, cz_mm - 20.0],
                [cx_mm, cz_mm - 20.0],
                [start_p[0] - 10.0, cz_mm + 10.0],
            ])
        else:
            # Close up through ring interior (above arch!)
            close_pts = np.array([
                [end_p[0] + 25.0, cz_mm + 20.0],
                [cx_mm, cz_mm + 20.0],
                [start_p[0] + 10.0, cz_mm - 10.0],
            ])
        poly = np.vstack([arch_pts, close_pts])
        m = _rasterize_world_poly(poly, xs_mm, zs_mm)
        # Signed distance inside collar (positive inside, negative outside)
        sd_in = ndimage.distance_transform_edt(m > 0).astype(np.float32) * mm_per_px
        sd_out = ndimage.distance_transform_edt(m == 0).astype(np.float32) * mm_per_px
        sd = sd_in - sd_out
        d_arch = _distance_to_world_polyline(arch_pts, xs_mm, zs_mm, mm_per_px)
        return sd, d_arch

    sd_col_top, d_arch_top = _build_collar_mask(top_collar_arch, is_top=True)
    sd_col_bot, d_arch_bot = _build_collar_mask(bot_collar_arch, is_top=False)
    sd_col = np.maximum(sd_col_top, sd_col_bot)
    d_arch = np.minimum(d_arch_top, d_arch_bot)

    # Smooth crisp beveled step wall along the sweeping collar arch!
    col_ramp = 4.6 if cfg.facet_silky_mode else 2.8
    col_bias = 1.6 if cfg.facet_silky_mode else 1.1
    t_col = np.clip((sd_col + col_bias) / col_ramp, 0.0, 1.0)
    w_col = t_col * t_col * (3.0 - 2.0 * t_col)
    # Taper collar height gracefully into the inner cutting bevel so the edge stays sharp & clean!
    col_edge_taper = np.clip((d_edge_mm - 1.2) / 10.0, 0.0, 1.0)
    col_edge_taper = col_edge_taper ** 0.75
    col_rad_taper = 1.0 - 0.35 * np.clip((R_ring - r_out) / 130.0, 0.0, 1.0)
    collar_target = cfg.blade_edge_half_y_mm + (cfg.facet_collar_height_mm * col_rad_taper - cfg.blade_edge_half_y_mm) * col_edge_taper
    # Elevate blade cleanly to proud arched collar plate
    half_y = half_y * (1.0 - w_col) + np.maximum(half_y, collar_target) * w_col

    # 3. SCULPTED POINTED CRESCENT FULLER BAYS (Recessed smooth satin sweep between collar & ridge!)
    def _carve_crescent_bay(arch_pts: np.ndarray, lip_pts: np.ndarray, hy_arr: np.ndarray) -> np.ndarray:
        # Build clean closed pointed lens between matching X-span of collar arch and fuller lip!
        p0, p1 = lip_pts[0], lip_pts[-1]
        i0 = int(np.argmin(np.hypot(arch_pts[:, 0] - p0[0], arch_pts[:, 1] - p0[1])))
        i1 = int(np.argmin(np.hypot(arch_pts[:, 0] - p1[0], arch_pts[:, 1] - p1[1])))
        if i0 <= i1:
            arch_sub = arch_pts[i0 : i1 + 1]
        else:
            arch_sub = arch_pts[i1 : i0 + 1][::-1]
        bay_poly = np.vstack([lip_pts, arch_sub[::-1]])
        m_bay = _rasterize_world_poly(bay_poly, xs_mm, zs_mm)
        sd_bay = ndimage.distance_transform_edt(m_bay > 0).astype(np.float32) * mm_per_px
        wall_w = 4.6 if cfg.facet_silky_mode else 3.2
        t_bay = np.clip(sd_bay / wall_w, 0.0, 1.0)
        w_bay = t_bay * t_bay * (3.0 - 2.0 * t_bay)
        sd_max = max(1.0, float(np.max(sd_bay)))
        dish = 0.18 * np.clip(sd_bay / sd_max, 0.0, 1.0)
        edge_safe = np.clip((d_edge_mm - 3.5) / 4.5, 0.0, 1.0)
        return hy_arr - cfg.facet_fuller_depth_mm * (w_bay + dish * w_bay) * edge_safe

    half_y = _carve_crescent_bay(top_collar_arch, top_fuller_upper, half_y)
    half_y = _carve_crescent_bay(bot_collar_arch, bot_fuller_lower, half_y)

    # 4. CHISELED ANGULAR SPIRIT BLOSSOM DORSAL WING PETAL ARMOR FACETS!
    def _sculpt_dorsal_petal(outer_pts: np.ndarray, inner_pts: np.ndarray, hy_arr: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        petal_poly = np.vstack([outer_pts, inner_pts])
        m_pet = _rasterize_world_poly(petal_poly, xs_mm, zs_mm)
        sd_pet = ndimage.distance_transform_edt(m_pet > 0).astype(np.float32) * mm_per_px
        sd_max = max(1.0, float(np.max(sd_pet)))
        d_outer = _distance_to_world_polyline(outer_pts, xs_mm, zs_mm, mm_per_px)
        d_inner = _distance_to_world_polyline(inner_pts, xs_mm, zs_mm, mm_per_px)
        edge_safe = np.clip((d_edge_mm - 2.4) / 4.0, 0.0, 1.0)
        if cfg.facet_silky_mode:
            # Sleek planar-faceted overlapping wing plate: crisp flat terrace sloping gently outward,
            # sharp stepped drop strictly along the inner diagonal crease (zero puffy almond blister!)
            t_in = np.clip(sd_pet / 3.4, 0.0, 1.0)
            plat = t_in * t_in * (3.0 - 2.0 * t_in)
            # Subtle planar tilt higher toward inner crease so it catches crisp studio key highlight!
            tilt = np.clip(d_outer / np.maximum(d_outer + d_inner, 1e-4), 0.0, 1.0)
            crest = plat * (0.62 + 0.38 * tilt)
            d_pet_border = d_inner  # Crisp paint crease ONLY along the inner overlap step!
        else:
            u_pet = np.clip(sd_pet / (0.85 * sd_max), 0.0, 1.0)
            crest = (u_pet ** 0.78) * (m_pet > 0)
            d_pet_border = np.minimum(d_outer, d_inner)
        return hy_arr + cfg.facet_petal_height_mm * crest * edge_safe, d_pet_border

    half_y, d_pet_top = _sculpt_dorsal_petal(top_dorsal_outer, top_dorsal_inner, half_y)
    half_y, d_pet_bot = _sculpt_dorsal_petal(bot_dorsal_outer, bot_dorsal_inner, half_y)
    d_pet = np.minimum(d_pet_top, d_pet_bot)

    # 5. CRISP SUBTLE PAINT-BORDER V-GROOVES (makes Spirit Blossom ivory/lilac/teal hand-painting effortless!)
    throat_mask = np.clip((d_edge_mm - 2.8) / 4.5, 0.0, 1.0)
    if cfg.ring_perimeter_groove_depth_mm > 0.0:
        r_grv = r_out + cfg.ring_step_lip_mm + 0.7
        dg = np.abs(R_ring - r_grv)
        g_prof = np.clip(1.0 - dg / max(0.4, 0.5 * cfg.ring_perimeter_groove_width_mm), 0.0, 1.0) ** 1.4
        half_y = half_y - cfg.ring_perimeter_groove_depth_mm * g_prof * throat_mask
    if cfg.facet_paint_groove_mm > 0.0:
        gw = 2.0 if cfg.facet_silky_mode else 1.35
        g_arch = np.clip(1.0 - d_arch / gw, 0.0, 1.0) ** 1.6
        g_pet = np.clip(1.0 - d_pet / gw, 0.0, 1.0) ** 1.6
        ring_safe = np.clip((R_ring - (r_out + 2.5)) / 3.5, 0.0, 1.0)
        half_y = half_y - cfg.facet_paint_groove_mm * np.maximum(g_arch, 0.75 * g_pet) * throat_mask * ring_safe

    # Optional sub-mm Nyquist AA filter strictly on blade interior to eliminate oblique triangle sawteeth!
    if cfg.facet_aa_sigma_mm > 0.0:
        sig_px = max(0.3, cfg.facet_aa_sigma_mm / mm_per_px)
        hy_aa = cv2.GaussianBlur(half_y.astype(np.float32), (0, 0), sigmaX=sig_px)
        # Keep sharp outer edge & primary ridge crisp while smoothing micro-jaggies on step walls
        m_aa = np.clip((d_edge_mm - 1.5) / 2.5, 0.0, 1.0) * np.clip(d_ridge / 1.8, 0.25, 1.0)
        half_y = half_y * (1.0 - m_aa) + hy_aa * m_aa

    # Inside the ring rim (R_ring < r_out - 4.0 mm), keep structural core tucked cleanly inside ring
    t_in_ring = 1.0 - np.clip((R_ring - (r_out - 5.0)) / 5.0, 0.0, 1.0)
    t_in_ring = t_in_ring * t_in_ring * (3.0 - 2.0 * t_in_ring)
    half_y = half_y * (1.0 - t_in_ring) + 8.5 * t_in_ring

    # Enforce sturdy printable edge floor
    half_y = np.maximum(half_y, cfg.blade_edge_half_y_mm * 0.94)

    return {
        "xs_mm": xs_mm,
        "zs_mm": zs_mm,
        "half_y_mm": half_y.astype(np.float32),
        "relief_meta": {"used": False, "mode": "r3_analytical_hard_surface_facets"},
    }


def build_sculpted_blades(
    lm: Dict[str, Any],
    concept_img: Path,
    cfg: ChakramConfig,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """
    Build the exact-silhouette, dense bilateral-faired sculpted twin blades as a
    100% closed `manifold3d.Manifold` ready for exact boolean union with the Ring & Grip!
    """
    r_in = lm["r_in_mm"] * cfg.ring_r_in_scale
    if cfg.preserve_sharp_corners:
        outer_poly = _corner_preserving_chaikin(lm["outer_poly_mm"], iters=cfg.chaikin_iters, sharp_deg=36.0)
    else:
        outer_poly = _chaikin_smooth_closed_poly(lm["outer_poly_mm"], iters=cfg.chaikin_iters)

    # Subtract a circular hole strictly INSIDE the ring wall (`r_in + 6 mm`) so the blades
    # anchor deeply inside the analytical ring wall without ever encroaching on the inner grip hole!
    n_hole = 96
    th = np.linspace(0.0, 2.0 * math.pi, n_hole, endpoint=False)
    r_cut = r_in + 5.5
    hole_poly = np.column_stack([lm["cx_mm"] + r_cut * np.cos(th), lm["cz_mm"] + r_cut * np.sin(th)])

    cs = mf.CrossSection([outer_poly.tolist()]) - mf.CrossSection([hole_poly.tolist()])
    # Extrude flat thin slab (2 * edge_half_y) and rotate into XZ plane with Y symmetric!
    slab_thick = 2.0 * cfg.blade_edge_half_y_mm
    slab = mf.Manifold.extrude(cs, slab_thick).rotate([90.0, 0.0, 0.0]).translate([0.0, cfg.blade_edge_half_y_mm, 0.0])

    # Convert to PyMeshLab for crisp watertight isotropic hero remeshing on front/back faces
    m_raw = slab.to_mesh()
    v_raw = np.asarray(m_raw.vert_properties[:, :3], dtype=np.float64)
    f_raw = np.asarray(m_raw.tri_verts, dtype=np.int32)

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(v_raw, f_raw), "blades")
    # Pass 1: uniform base isotropic remeshing (preserves crisp outer perimeter edges!)
    ms.meshing_isotropic_explicit_remeshing(
        iterations=int(cfg.blade_remesh_iters),
        targetlen=pymeshlab.PureValue(float(cfg.blade_target_edge_mm)),
        featuredeg=32.0,
        checksurfdist=True,
        maxsurfdist=pymeshlab.PureValue(0.15),
        splitflag=True,
        collapseflag=True,
        swapflag=True,
        smoothflag=True,
        reprojectflag=True,
    )
    # Pass 2: high-resolution hero micro-remesh strictly on ±Y blade faces!
    if cfg.blade_hero_edge_mm < cfg.blade_target_edge_mm:
        ms.compute_selection_by_condition_per_face(condselect="(abs(fny) > 0.55)")
        ms.meshing_isotropic_explicit_remeshing(
            iterations=int(cfg.blade_remesh_iters),
            targetlen=pymeshlab.PureValue(float(cfg.blade_hero_edge_mm)),
            featuredeg=32.0,
            selectedonly=True,
            checksurfdist=True,
            maxsurfdist=pymeshlab.PureValue(0.10),
            splitflag=True,
            collapseflag=True,
            swapflag=True,
            smoothflag=True,
            reprojectflag=True,
        )
        ms.set_selection_none()

    cm = ms.current_mesh()
    verts = np.asarray(cm.vertex_matrix(), dtype=np.float64).copy()
    faces = np.asarray(cm.face_matrix(), dtype=np.int32).copy()

    # Compute vertex normals to identify front (-Y) and back (+Y) sculptural faces vs perimeter edge
    v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    vn = np.zeros_like(verts)
    np.add.at(vn, faces[:, 0], fn)
    np.add.at(vn, faces[:, 1], fn)
    np.add.at(vn, faces[:, 2], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

    # Sample our calibrated blade heightfield onto all ±Y surface vertices!
    if cfg.use_hard_surface_facets:
        hf = _build_hard_surface_blade_heightfield(lm, cfg)
    else:
        hf = _build_blade_heightfield(lm, concept_img, cfg)
    target_hy = _bilinear_sample_grid(
        hf["half_y_mm"], hf["xs_mm"], hf["zs_mm"], verts[:, 0], verts[:, 2]
    )

    # Smoothly map current y in [-edge_hy, +edge_hy] -> [-target_hy, +target_hy]!
    # Notice: vertices strictly on the side rim (|y| < edge_hy) scale linearly by `target_hy / edge_hy`,
    # keeping `y=0` EXACTLY at 0.000000 mm while cleanly beveling up to `±target_hy` with ZERO foldovers!
    y_norm = np.clip(verts[:, 1] / max(1e-5, cfg.blade_edge_half_y_mm), -1.0, 1.0)
    # Keep perimeter rim vertices near outer edge smoothly locked to edge thickness!
    verts[:, 1] = y_norm * target_hy

    # SIGGRAPH Bilateral Face-Normal Mesh Filtering: polishes flat bevel planes to mirror smoothness
    # while LOCKING sharp curved spine ridges, collar steps, and paint-border grooves!
    if cfg.bilateral_normal_iters > 0:
        # Lock vertices near Y=0 perimeter silhouette so Silhouette IoU stays 0.000 mm drift!
        lock_mask = np.abs(y_norm) < 0.92
        weight_mask = (~lock_mask).astype(np.float64)
        verts_orig = verts.copy()
        verts = bilateral_normal_mesh_filter(
            verts,
            faces,
            weight_mask=weight_mask,
            normal_iters=int(cfg.bilateral_normal_iters),
            vertex_iters=int(cfg.bilateral_vertex_iters),
            sigma_s_mm=float(cfg.bilateral_sigma_s_mm),
            sigma_n=float(cfg.bilateral_sigma_n),
        )
        # Re-lock exact silhouette boundary X, Z (and Y symmetry!)
        verts[lock_mask, 0] = verts_orig[lock_mask, 0]
        verts[lock_mask, 2] = verts_orig[lock_mask, 2]
        # Re-enforce exact floor thickness on front/back so zero self-intersection
        pos = y_norm > 0.5
        neg = y_norm < -0.5
        verts[pos, 1] = np.maximum(verts[pos, 1], cfg.blade_edge_half_y_mm * 0.90)
        verts[neg, 1] = np.minimum(verts[neg, 1], -cfg.blade_edge_half_y_mm * 0.90)

    # Optional decimation if over max_blade_tris
    if len(faces) > cfg.max_blade_tris:
        ms2 = pymeshlab.MeshSet()
        ms2.add_mesh(pymeshlab.Mesh(verts, faces), "sculpt")
        ms2.meshing_decimation_quadric_edge_collapse(
            targetfacenum=int(cfg.max_blade_tris),
            preservenormal=True,
            preservetopology=True,
            planarquadric=True,
            qualitythr=0.5,
        )
        ms2.meshing_remove_duplicate_vertices()
        ms2.meshing_remove_duplicate_faces()
        ms2.meshing_remove_null_faces()
        cm2 = ms2.current_mesh()
        verts = np.asarray(cm2.vertex_matrix(), dtype=np.float64)
        faces = np.asarray(cm2.face_matrix(), dtype=np.int32)

    blade_mf = mf.Manifold(
        mf.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32, order="C"),
            tri_verts=np.asarray(faces, dtype=np.uint32, order="C"),
        )
    )
    if blade_mf.status() != mf.Error.NoError or blade_mf.is_empty():
        raise RuntimeError(f"Blade manifold failed: {blade_mf.status()}")

    return blade_mf, {"blade_tris": int(len(faces)), "relief": hf["relief_meta"]}


# ==============================================================================
# Full Assembly Builder & Landscape 2x2 Studio Audit Renderer
# ==============================================================================
def build_chakram_stl(
    concept_img: Path,
    out_stl: Path,
    cfg: Optional[ChakramConfig] = None,
) -> Dict[str, Any]:
    """Build the complete watertight 0/0/0/1 Aphelios Spirit Blossom Chakram STL."""
    t0 = time.time()
    cfg = cfg or ChakramConfig()
    lm = extract_chakram_landmarks(concept_img, target_width_mm=cfg.target_width_mm)

    ring_mf = build_center_ring(lm, cfg)
    grip_mf = build_wrapped_grip(lm, cfg)
    blade_mf, blade_info = build_sculpted_blades(lm, concept_img, cfg)

    # Exact manifold3d Boolean union of all 3 closed solids!
    full = batch_union([blade_mf, ring_mf, grip_mf])
    # Center X=0, keep Y=0 as EXACT flat midplane, rest Z_min at 0.0!
    bb = full.bounding_box()
    cx_b = 0.5 * (bb[0] + bb[3])
    cy_b = 0.5 * (bb[1] + bb[4])
    full = full.translate([-cx_b, -cy_b, -bb[2]])

    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(full, out_stl, keep_largest_island=True, max_tris=460_000)

    bb2 = full.bounding_box()
    return {
        "stl": str(out_stl),
        "elapsed_s": round(time.time() - t0, 2),
        "dims_mm": {
            "w_x": round(float(bb2[3] - bb2[0]), 2),
            "d_y": round(float(bb2[4] - bb2[1]), 2),
            "h_z": round(float(bb2[5] - bb2[2]), 2),
        },
        "ring_mm": {
            "cx": round(lm["cx_mm"] - cx_b, 2),
            "cz": round(lm["cz_mm"] - bb[2], 2),
            "id": round(2.0 * lm["r_in_mm"] * cfg.ring_r_in_scale, 2),
            "od": round(2.0 * lm["r_out_mm"] * cfg.ring_r_out_scale, 2),
            "handle_angle_deg": round(lm["handle_angle_deg"], 2),
        },
        "blade_info": blade_info,
        "config": cfg.to_dict(),
    }


def render_chakram_audit_bundle(
    stl_path: Path,
    out_dir: Path,
    stem: str,
    title: str,
    samples: int = 36,
) -> Dict[str, Any]:
    """
    Landscape-friendly 2x2 Honest Matte Clay audit suite tailored for a wide 540x390 mm chakram:
      - Exact 0° Front Ortho Clay (`1080x840`, `#181B20` dark slate matching clean concept!)
      - 2x2 Audit Board (`strip_header_px=44`):
          [TL] 0° Front Ortho Clay
          [TR] 3/4 Raking Matte Clay (34°, 16° — shows depth, ring bevel, blade ridges, grip wraps!)
          [BL] 90° Edge-On Thickness & Distal Taper Clay
          [BR] Center Ring, Wrapped Grip & Upper Blade Bevel Detail Macro Crop
    """
    stl_path = Path(stl_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    p_ortho = out_dir / f"{stem}_00_ortho_clay.png"
    p_clay34 = out_dir / f"{stem}_01_clay_34.png"
    p_edge90 = out_dir / f"{stem}_02_edge_90.png"
    p_macro_raw = out_dir / f"{stem}_03_macro_src.png"
    p_sheet = out_dir / f"{stem}_audit_2x2.jpg"

    render_ortho_clay_0deg(
        stl_path,
        p_ortho,
        width=1080,
        height=840,
        samples=samples,
        bg_white=False,
    )
    with acquire_blender_gpu_lock():
        render_stl(stl_path, p_clay34, preset="weapon_clay", width=1120, height=880, samples=samples, azim_deg=34.0, elev_deg=16.0)
        render_stl(stl_path, p_edge90, preset="weapon_clay", width=1120, height=880, samples=samples, azim_deg=86.0, elev_deg=4.0)
        render_stl(stl_path, p_macro_raw, preset="weapon_clay", width=1280, height=1000, samples=samples, azim_deg=-22.0, elev_deg=14.0)

    # High-res macro crop centered on the ring, wrapped grip, collar terrace & upper blade bevels!
    im_m = open_rgb(p_macro_raw)
    mw, mh = im_m.size
    im_macro = im_m.crop((int(0.24 * mw), int(0.14 * mh), int(0.80 * mw), int(0.76 * mh)))

    compose_grid_sheet(
        [
            ("1. FRONT 0° ORTHO CLAY (True Silhouette & Relief)", open_rgb(p_ortho)),
            ("2. 3/4 RAKING MATTE CLAY (3D Bevels & Depth)", open_rgb(p_clay34)),
            ("3. EDGE-ON DISTAL TAPER CLAY (Thickness & Profile)", open_rgb(p_edge90)),
            ("4. RING, GRIP WRAP & BLADE BEVEL MACRO", im_macro),
        ],
        p_sheet,
        cols=2,
        tile_size=(720, 560),
        title=title,
    )
    return {
        "ortho_clay": str(p_ortho),
        "audit_sheet": str(p_sheet),
        "panel_description": (
            "2x2 Honest Matte Clay Chakram Audit: [TL] 0° Front Ortho Clay | [TR] 3/4 Raking Matte Clay | "
            "[BL] 86° Edge-On Distal Taper | [BR] Center Ring, Wrapped Grip & Blade Bevel Macro"
        ),
        "strip_header_px": 44,
    }


def get_session() -> Tuple[AutoLabSession, Path]:
    drive = find_drive_root()
    autolab_dir = drive / "04_MakerWorld_Models" / "MW_306_Aphelios_Spirit_Blossom_Chakram" / "AutoLab"
    concept = autolab_dir / "Aphelios_Spirit_Blossom_Chakram_Concept_Clean.png"
    lm = extract_chakram_landmarks(concept, target_width_mm=540.0)
    sess = AutoLabSession(
        session_dir=autolab_dir,
        asset_id="MW_306_Aphelios_Chakram",
        concept_img=concept,
        domain="weapon",
        target_height_mm=round(lm["target_height_mm"], 2),
    )
    return sess, concept


def run_round(round_id: str, cfg: ChakramConfig, samples: int = 36) -> Dict[str, Any]:
    """Build STL, render landscape 2x2 audit bundle, and run official AutoLabSession evaluation."""
    sess, concept = get_session()
    rdir = sess.round_dir(round_id)
    stl_path = rdir / f"MW_306_Aphelios_Chakram_{round_id}.stl"

    print(f"\n=== Building {round_id} -> {stl_path} ===")
    build_meta = build_chakram_stl(concept, stl_path, cfg=cfg)
    print(f"Built {round_id} in {build_meta['elapsed_s']}s | dims={build_meta['dims_mm']} | ring={build_meta['ring_mm']}")

    rend = render_chakram_audit_bundle(
        stl_path=stl_path,
        out_dir=rdir,
        stem=f"MW_306_Aphelios_Chakram_{round_id}",
        title=f"MW_306 Aphelios Spirit Blossom Chakram — {round_id}",
        samples=samples,
    )
    metrics = sess.evaluate_round(
        round_id=round_id,
        stl_path=stl_path,
        render_samples=samples,
        existing_ortho_clay=Path(rend["ortho_clay"]),
        existing_audit_sheet=Path(rend["audit_sheet"]),
    )
    metrics["panel_description"] = rend["panel_description"]
    metrics["strip_header_px"] = rend["strip_header_px"]
    metrics["build_meta"] = build_meta
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(
        f"[{round_id}] QA watertight={metrics['qa']['is_closed_manifold']} islands={metrics['qa']['islands']} "
        f"tris={metrics['qa']['triangles']} | SilIoU={metrics['silhouette_iou']}% "
        f"Void={metrics['void_match_score']}% Chamfer={metrics['chamfer_dist_pct']}% "
        f"IntScore={metrics['composite_interior_score']} ReliefContrast={metrics['relief_contrast']}"
    )
    print(f"[{round_id}] Bottleneck: {metrics['bottleneck']}")
    return metrics


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1")
    ap.add_argument(
        "--preset",
        default="r3_hard_surface_facets",
        choices=["r1_baseline", "r2a_parametric_bevel", "r2b_hybrid_relief", "r3_hard_surface_facets", "r4_collector_polish", "r5_bold_architectural"],
    )
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--record-baseline", action="store_true")
    args = ap.parse_args()

    if args.preset in ("r1_baseline", "r2a_parametric_bevel"):
        cfg = ChakramConfig(use_concept_relief=False)
    elif args.preset == "r2b_hybrid_relief":
        cfg = ChakramConfig(
            use_concept_relief=True,
            relief_depth_mm=6.2,
            relief_proud_gain=1.22,
            relief_trench_gain=1.18,
            relief_edge_protect_mm=4.6,
            relief_ring_protect_mm=2.0,
            relief_shock_iters=2,
            relief_rolling_iters=3,
            relief_cavity_gamma=1.28,
            relief_macro_blend=0.28,
            collar_groove_depth_mm=0.65,
            ring_perimeter_groove_depth_mm=0.90,
            blade_hero_edge_mm=0.68,
            bilateral_sigma_s_mm=1.35,
            bilateral_sigma_n=0.22,
        )
    elif args.preset == "r3_hard_surface_facets":
        # R3: Pure Analytical Hard-Surface Spirit Blossom Facets (ZERO neural noise, razor-sharp bevels!)
        cfg = ChakramConfig(
            use_concept_relief=False,
            use_hard_surface_facets=True,
            preserve_sharp_corners=True,
            chaikin_iters=1,
            # Sleek stepped concentric center ring
            ring_r_in_scale=1.038,
            ring_r_out_scale=1.005,
            ring_half_y_mm=11.8,
            ring_inner_chamfer_mm=2.5,
            ring_outer_chamfer_mm=2.8,
            ring_step_lip_mm=0.9,
            ring_inner_step_mm=3.2,
            ring_perimeter_groove_depth_mm=0.70,
            ring_perimeter_groove_width_mm=2.2,
            # Sleek flat-band overlapping cloth grip (fixes chunky sausage critique!)
            grip_half_w_mm=9.5,
            grip_half_y_mm=8.8,
            grip_wrap_count=4.2,
            grip_wrap_depth_mm=0.44,
            grip_wrap_crown_mm=0.45,
            grip_wrap_tilt=0.58,
            grip_bolster_flare_mm=1.6,
            # Sharp continuous primary blade ridge + crisp hollow-ground bevels + Spirit Blossom cuffs & petals
            blade_edge_half_y_mm=0.78,
            blade_root_half_y_mm=9.4,
            blade_mid_half_y_mm=7.2,
            blade_tip_half_y_mm=2.1,
            blade_distal_power=1.12,
            facet_collar_height_mm=9.6,
            facet_fuller_depth_mm=2.55,
            facet_petal_height_mm=2.25,
            facet_bevel_hollow_power=1.14,
            facet_paint_groove_mm=0.58,
            # Ultra-crisp high-res blade mesh + precision bilateral fairing
            blade_target_edge_mm=1.45,
            blade_hero_edge_mm=0.62,
            blade_remesh_iters=3,
            bilateral_normal_iters=2,
            bilateral_vertex_iters=4,
            bilateral_sigma_s_mm=1.15,
            bilateral_sigma_n=0.18,
            max_blade_tris=420_000,
        )
    elif args.preset == "r4_collector_polish":
        # R4 (Reverted experiment): kept strictly for reproducibility, never default!
        cfg = ChakramConfig(
            use_concept_relief=False,
            use_hard_surface_facets=True,
            facet_silky_mode=True,
            facet_aa_sigma_mm=0.72,
            preserve_sharp_corners=True,
            chaikin_iters=1,
            ring_r_in_scale=1.045,
            ring_r_out_scale=0.998,
            ring_half_y_mm=11.4,
            ring_inner_chamfer_mm=2.3,
            ring_outer_chamfer_mm=2.5,
            ring_step_lip_mm=0.7,
            ring_inner_step_mm=2.6,
            ring_perimeter_groove_depth_mm=0.45,
            ring_perimeter_groove_width_mm=2.4,
            grip_half_w_mm=9.1,
            grip_half_y_mm=8.5,
            grip_wrap_count=4.0,
            grip_wrap_depth_mm=0.34,
            grip_wrap_crown_mm=0.38,
            grip_wrap_tilt=0.60,
            grip_bolster_flare_mm=1.4,
            blade_edge_half_y_mm=0.76,
            blade_root_half_y_mm=9.2,
            blade_mid_half_y_mm=7.0,
            blade_tip_half_y_mm=2.0,
            blade_distal_power=1.14,
            facet_collar_height_mm=9.3,
            facet_fuller_depth_mm=1.95,
            facet_petal_height_mm=1.45,
            facet_bevel_hollow_power=1.16,
            facet_paint_groove_mm=0.26,
            blade_target_edge_mm=1.35,
            blade_hero_edge_mm=0.52,
            blade_remesh_iters=3,
            bilateral_normal_iters=3,
            bilateral_vertex_iters=5,
            bilateral_sigma_s_mm=1.25,
            bilateral_sigma_n=0.20,
            max_blade_tris=445_000,
        )
    else:
        # R5: Bold Architectural Collector Sculpt (directly builds on Champion R3 with ZERO softening,
        # deeper fuller bays, bolder proud stepped collar bezel, crisp hollow-ground bevels, bolder 21.6mm grip!)
        cfg = ChakramConfig(
            use_concept_relief=False,
            use_hard_surface_facets=True,
            facet_silky_mode=False,
            facet_aa_sigma_mm=0.0,
            preserve_sharp_corners=True,
            chaikin_iters=1,
            # Bold stepped concentric center ring (25.6 mm proud depth, crisp bezel step!)
            ring_r_in_scale=1.038,
            ring_r_out_scale=1.008,
            ring_half_y_mm=12.8,
            ring_inner_chamfer_mm=2.8,
            ring_outer_chamfer_mm=3.1,
            ring_step_lip_mm=1.1,
            ring_inner_step_mm=3.6,
            ring_perimeter_groove_depth_mm=0.95,
            ring_perimeter_groove_width_mm=2.3,
            # Bolder, stronger ergonomic 21.6 mm diagonal wrapped crossbar with crisp end-mounts
            grip_half_w_mm=10.8,
            grip_half_y_mm=9.8,
            grip_wrap_count=4.5,
            grip_wrap_depth_mm=0.62,
            grip_wrap_crown_mm=0.55,
            grip_wrap_tilt=0.58,
            grip_bolster_flare_mm=2.2,
            # Deep dramatic multi-tier Spirit Blossom bevels & crescent fuller bays
            blade_edge_half_y_mm=0.76,
            blade_root_half_y_mm=10.6,
            blade_mid_half_y_mm=7.8,
            blade_tip_half_y_mm=2.1,
            blade_distal_power=1.10,
            facet_collar_height_mm=10.8,
            facet_fuller_depth_mm=3.65,
            facet_petal_height_mm=2.70,
            facet_bevel_hollow_power=1.24,
            facet_paint_groove_mm=0.78,
            # Razor-fine 0.50 mm blade face mesh + tight sigma_n=0.16 edge-locking bilateral fairing!
            blade_target_edge_mm=1.35,
            blade_hero_edge_mm=0.50,
            blade_remesh_iters=3,
            bilateral_normal_iters=2,
            bilateral_vertex_iters=4,
            bilateral_sigma_s_mm=1.05,
            bilateral_sigma_n=0.16,
            max_blade_tris=450_000,
        )

    m = run_round(args.round, cfg, samples=args.samples)
    if args.record_baseline:
        sess, _ = get_session()
        sess.record_baseline(
            round_id=args.round,
            metrics=m,
            technique="parametric_ring_grip_plus_radial_bevel_blades",
            hypothesis="Establish watertight R1 analytical ring + helical grip + exact-contour distal-tapered chakram baseline",
        )
        print(f"Recorded {args.round} as AutoLab baseline champion.")
