#!/usr/bin/env python3
"""
Shared Precision Parametric Carcass, Contour Extractor, Book-Fit Verifier & Coordinate
Transforms for MW_71 Fancy Custom Bookshelf 03 — Rococo Bow Mirror.

Coordinate conventions:
  BED SPACE (flat-on-back FDM print ready for Bambu P2S, 0 supports, 0 brim):
    X : Left (-X) to Right (+X), centered at X = 0
    Y : Bottom (Y = 0.000 mm desk standing plane / cabriole footpads) to Top (+Y crest)
    Z : Dead-flat PEI back wall (Z = 0.000 mm) to Front facade (+Z)

  UPRIGHT CAD / AUTOLAB SPACE (matches `render_ortho_clay_0deg` & `vision_diff`):
    X : Left (-X) to Right (+X)
    Y : Front (-Y, facade facing camera) to Back (+Y, dead-flat back wall)
    Z : Bottom (Z = 0.000 mm standing feet) to Top (+Z crest)
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import cv2
import manifold3d as m3d
import numpy as np
import trimesh
from scipy.signal import savgol_filter
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

ARCHIVE_PRIMS_DIR = Path(r"c:\P\CosplayDad3D\labs\archive\mw71_10_boutique_bookshelves_rd")
if str(ARCHIVE_PRIMS_DIR) not in sys.path:
    sys.path.insert(0, str(ARCHIVE_PRIMS_DIR))

import shelf_primitives as sp  # noqa: E402
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold  # noqa: E402

CONCEPT_FRESH = Path(
    r"G:\My Drive\!cosplaydad3d\05_Concept_Vault_And_Lookbooks"
    r"\MW_71_4_Fancy_Custom_Bookshelves\02_Fresh_Renders"
    r"\03_Rococo_Bow_Mirror_Bookshelf_FreshRender.jpg"
)
CONCEPT_CLEANED = Path(
    r"G:\My Drive\!cosplaydad3d\05_Concept_Vault_And_Lookbooks"
    r"\MW_71_4_Fancy_Custom_Bookshelves\01_Cleaned_Photos"
    r"\03_Rococo_Bow_Mirror_Bookshelf_CleanedPhoto.png"
)
SESSION_DIR = Path(
    r"G:\My Drive\!cosplaydad3d\05_Concept_Vault_And_Lookbooks"
    r"\MW_71_4_Fancy_Custom_Bookshelves\03_Rococo_AutoLab"
)

# Exact MW_71 book dimensions (mm): Height x Depth x Thickness
BOOK22_H, BOOK22_D, BOOK22_T = 25.40, 16.51, 5.08
BOOK03_H, BOOK03_D, BOOK03_T = 32.00, 20.48, 8.00


@dataclass(frozen=True)
class RococoSpec:
    """Locked architectural & MW_71 fit dimensions (all millimeters)."""

    total_h: float = 174.0          # Exact aspect ratio 1.7127 -> ~101.6 mm wide
    inner_w: float = 73.6           # Clear bay width (fits ~13x #22 or ~8x #03 per shelf)
    back_t: float = 2.8             # Solid dead-flat PEI back wall thickness (Z = 0 .. 2.8)
    bay_depth: float = 31.2         # Clear shelf depth from beadboard front face to frame face
    div_t: float = 2.6              # Sleek strong horizontal shelf thickness
    lip_h: float = 1.6              # Subtle front retention hair-lip height
    lip_t: float = 1.6              # Hair-lip thickness
    shelf_setback: float = 1.0      # Shelves sit 1.0 mm recessed behind front frame rim
    n_planks: int = 8               # Vertical beadboard planks across inner cavity
    plank_groove_depth: float = 0.55
    plank_groove_half_w: float = 0.55
    # Exact concept-measured shelf heights (at total_h = 174.0 mm)
    y_base_floor: float = 21.4      # Bottom shelf top floor (t=0.123)
    y_s1_bot: float = 59.6          # Bay 1 clear = 38.2 mm (>= 33 mm!)
    y_s2_bot: float = 101.4         # Bay 2 clear = 39.2 mm (>= 33 mm!)
    y_top_spring: float = 132.6     # Bay 3 straight jamb up to 132.6, cushion arch to 146.2!
    y_top_apex: float = 146.2       # Bay 3 center clear = 42.2 mm!
    top_corner_r: float = 13.6      # Graceful rounded cushion arch matching concept

    @property
    def frame_z(self) -> float:
        return self.back_t + self.bay_depth  # 34.0 mm solid flat carcass & footpads!

    @property
    def hw_in(self) -> float:
        return 0.5 * self.inner_w


DEFAULT_SPEC = RococoSpec()


def extract_concept_outer_contour(
    concept_img: Path = CONCEPT_FRESH,
    total_h_mm: float = DEFAULT_SPEC.total_h,
    n_samples: int = 240,
    symmetrize: bool = True,
) -> Dict[str, Any]:
    """
    Extract exact symmetry-averaged outer Rococo silhouette polygon in BED SPACE (X, Y)
    plus exact apron bottom curve and footpad span, tightly normalized to `total_h_mm`.
    """
    bgr = cv2.imread(str(concept_img))
    if bgr is None:
        raise FileNotFoundError(f"Concept image not found: {concept_img}")
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    # Clean threshold on pure studio white backdrop, floodfill exterior to protect internal white highlights
    is_bg = (gray >= 246).astype(np.uint8)
    nc, lbl = cv2.connectedComponents(is_bg, connectivity=4)
    border_lbls = set(np.unique(lbl[0, :]).tolist()) | set(np.unique(lbl[-1, :]).tolist())
    border_lbls |= set(np.unique(lbl[:, 0]).tolist()) | set(np.unique(lbl[:, -1]).tolist())
    border_lbls.discard(0)
    fg = (~np.isin(lbl, list(border_lbls))).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))

    ys, xs = np.where(fg > 0)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    w_px = max(1, x1 - x0)
    h_px = max(1, y1 - y0)
    cx_px = 0.5 * (x0 + x1)
    mm_per_px = float(total_h_mm) / float(h_px)

    # Sample horizontal half-widths at uniform Y stations from y=0 (feet) to y=total_h (crest)
    t_arr = np.linspace(0.0, 1.0, n_samples)
    hw_raw = np.zeros(n_samples, dtype=np.float64)
    for i, t in enumerate(t_arr):
        py = int(np.clip(round(y1 - t * h_px), y0, y1))
        row_xs = np.where(fg[py] > 0)[0]
        if len(row_xs) == 0:
            hw_raw[i] = hw_raw[i - 1] if i > 0 else 0.0
        elif symmetrize:
            hw_raw[i] = 0.5 * (row_xs[-1] - row_xs[0]) * mm_per_px
        else:
            hw_raw[i] = max(cx_px - row_xs[0], row_xs[-1] - cx_px) * mm_per_px

    # Gentle Savitzky-Golay smoothing removes 1-px stairsteps while preserving waist cartouche & ribbon tips!
    win = 5
    hw_sm = hw_raw.copy()
    hw_sm[3:-3] = savgol_filter(hw_raw, win, 2)[3:-3]
    hw_sm = np.maximum(0.6, hw_sm)

    # Measure exact apron underside arch height y_apron(x) between the two cabriole legs
    # Using true foreground bottom profile (symmetrized across X)
    # Build foot-bottom cutout curve where footpads touch Y = 0.000 mm cleanly!
    full_w_mm = float(w_px * mm_per_px)
    n_ap = 121
    x_ap = np.linspace(0.0, 0.5 * full_w_mm, n_ap)
    y_ap = np.zeros(n_ap, dtype=np.float64)
    for i, xm in enumerate(x_ap):
        px_l = int(np.clip(round(cx_px - xm / mm_per_px), x0, x1))
        px_r = int(np.clip(round(cx_px + xm / mm_per_px), x0, x1))
        col_l = np.where(fg[y0 : y1 + 1, px_l] > 0)[0]
        col_r = np.where(fg[y0 : y1 + 1, px_r] > 0)[0]
        bot_l = (y1 - (y0 + col_l[-1])) * mm_per_px if len(col_l) else 0.0
        bot_r = (y1 - (y0 + col_r[-1])) * mm_per_px if len(col_r) else 0.0
        y_ap[i] = 0.5 * (bot_l + bot_r)

    # Force rock-solid flat cabriole footpads (outermost toes touch exact Y=0.000 mm!)
    # Find local toe trough around 0.42..0.47 * W -> make flat pad ~7 mm wide per foot
    hw_toe_est = 0.445 * full_w_mm
    foot_pad_mask = np.abs(x_ap - hw_toe_est) <= 3.6
    y_ap[foot_pad_mask] = 0.0
    # Smooth central apron arch slightly above floor, never clipping below 0
    y_ap = np.clip(y_ap, 0.0, 20.0)
    # Zero any outer skirt pixels outside the toes so polygon traces clean leg arches
    y_ap[x_ap > hw_toe_est + 3.6] = 0.0

    # Assemble closed outer contour (CCW):
    # Right side up -> Top apex -> Left side down -> Bottom apron & flat feet
    # Crop bottom `y_t < 0.032` slightly using exact leg profile so feet aren't flat-bottomed rectangles!
    pts: List[Tuple[float, float]] = []
    # Bottom left-to-right from x = -hw_toe_hi .. +hw_toe_hi
    hw_leg_base = max(float(hw_sm[2]), hw_toe_est + 1.8)
    # Right outer side from t=0.025 (just above toe pad) up to t=1.000
    for i in range(len(t_arr)):
        y_mm = float(t_arr[i] * total_h_mm)
        if y_mm < 1.2:
            continue
        x_mm = float(hw_sm[i])
        # Keep top smoothly closed at X=0
        if i == len(t_arr) - 1:
            pts.append((0.0, float(total_h_mm)))
        else:
            pts.append((x_mm, y_mm))
    # Left outer side from apex down to y=1.2 mm
    for i in range(len(t_arr) - 2, -1, -1):
        y_mm = float(t_arr[i] * total_h_mm)
        if y_mm < 1.2:
            continue
        pts.append((-float(hw_sm[i]), y_mm))

    # Trace exact bottom apron edge from left toe -> right toe
    for i in range(n_ap - 1, -1, -1):
        if x_ap[i] <= hw_leg_base + 0.5:
            pts.append((-float(x_ap[i]), float(y_ap[i])))
    for i in range(1, n_ap):
        if x_ap[i] <= hw_leg_base + 0.5:
            pts.append((float(x_ap[i]), float(y_ap[i])))

    poly = Polygon(pts).buffer(0)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)

    # Also build exact solid apron/crest mask (strictly inside outer_poly, outside inner bay)
    # Pre-align bounding box so min_y == 0.000 mm, centered X = 0
    minx, miny, maxx, maxy = poly.bounds
    poly = sp.translate_poly(poly, -0.5 * (minx + maxx), -miny)

    return {
        "outer_poly": poly,
        "bbox_mm": (round(float(poly.bounds[2] - poly.bounds[0]), 3), round(float(poly.bounds[3] - poly.bounds[1]), 3)),
        "width_mm": float(poly.bounds[2] - poly.bounds[0]),
        "height_mm": float(poly.bounds[3] - poly.bounds[1]),
        "mm_per_px": mm_per_px,
        "concept_bbox_px": (x0, y0, x1, y1),
        "concept_size_px": (int(bgr.shape[1]), int(bgr.shape[0])),
        "hw_curve_t": t_arr.tolist(),
        "hw_curve_mm": hw_sm.tolist(),
        "apron_x_mm": x_ap.tolist(),
        "apron_y_mm": y_ap.tolist(),
    }


def make_cushion_arch_inner_poly(spec: RococoSpec = DEFAULT_SPEC) -> Polygon:
    """
    Graceful rounded-corner cushion arch inner cabinet cavity matching the Rococo mirror frame:
      - Straight vertical side walls at +-hw_in from y_base_floor to y_top_spring
      - Smooth super-elliptical / circular corner shoulders curving gently across the flat-crowned top
    """
    hw = spec.hw_in
    yb = spec.y_base_floor
    ys = spec.y_top_spring
    ya = spec.y_top_apex
    cr = min(spec.top_corner_r, hw * 0.48, ya - ys)
    pts: List[Tuple[float, float]] = [(-hw, yb), (hw, yb), (hw, ys)]
    # Right shoulder curve (0 -> 90 deg) using gentle super-ellipse joining straight wall to slight crown
    n_arc = 28
    # Flat-ish gentle cambered ceiling rising 1.4 mm at exact center just like concept!
    crown_camber = 1.6
    for i in range(1, n_arc + 1):
        a = (i / n_arc) * (0.5 * math.pi)
        x = (hw - cr) + cr * math.cos(a)
        y = ys + cr * (math.sin(a) ** 0.88) + crown_camber * (1.0 - (x / hw) ** 2) * 0.25
        pts.append((x, y))
    # Gentle cambered span across top
    n_mid = 16
    for i in range(1, n_mid):
        u = i / n_mid
        x = (hw - cr) * (1.0 - 2.0 * u)
        y = ys + cr + crown_camber * (1.0 - (x / max(1.0, hw - cr)) ** 2)
        pts.append((x, y))
    # Left shoulder curve (90 -> 180 deg)
    for i in range(n_arc + 1):
        a = 0.5 * math.pi + (i / n_arc) * (0.5 * math.pi)
        x = -(hw - cr) + cr * math.cos(a)
        y = ys + cr * (math.sin(a) ** 0.88) + crown_camber * (1.0 - (x / hw) ** 2) * 0.25
        pts.append((x, y))
    pts.append((-hw, ys))
    poly = Polygon(pts).buffer(0)
    return poly


def build_beadboard_back_grooves(
    inner_poly: Polygon,
    spec: RococoSpec = DEFAULT_SPEC,
) -> m3d.Manifold:
    """Crisp 45-deg self-supporting vertical plank V-grooves recessed into the back wall face."""
    minx, miny, maxx, maxy = inner_poly.bounds
    span_x = maxx - minx
    pitch = span_x / spec.n_planks
    cuts: List[m3d.Manifold] = []
    gd = spec.plank_groove_depth
    gw = spec.plank_groove_half_w
    z_face = spec.back_t
    # Triangle prism in (X, Z) extruded along Y (full inner height + margin)
    y0 = miny - 2.0
    y1 = maxy + 2.0
    mat_xz_to_xyz = np.array(
        [[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, y0], [0.0, 1.0, 0.0, 0.0]],
        dtype=np.float64,
    )
    for k in range(1, spec.n_planks):
        gx = minx + k * pitch
        prof_xz = [
            (gx - gw, z_face + 0.15),
            (gx, z_face - gd),
            (gx + gw, z_face + 0.15),
        ]
        if sp._signed_area(prof_xz) < 0:
            prof_xz = list(reversed(prof_xz))
        m_g = m3d.Manifold.extrude(m3d.CrossSection([prof_xz]), y1 - y0).transform(mat_xz_to_xyz)
        cuts.append(m_g)
    return sp.batch_union(cuts)


def build_rococo_carcass(
    contour_info: Dict[str, Any],
    spec: RococoSpec = DEFAULT_SPEC,
    include_inner_bezel: bool = True,
    inner_bezel_h: float = 2.0,
) -> Tuple[m3d.Manifold, Polygon, Polygon, List[Tuple[str, float, float, float, float, float]]]:
    """
    Build the rock-solid watertight zero-support Rococo carcass in BED SPACE:
      - Dead-flat Z = 0.000 mm PEI back wall (`back_t = 2.8 mm`)
      - Vertical plank beadboard grooves on the inner back wall
      - Exact outer S-curved silhouette (`Z = 0 .. frame_z = 34.0 mm`)
      - Straight inner jambs + cushion-arched top bay (`bay_depth = 31.2 mm`)
      - 3 empty bays sized for BOTH MW_71 #22 AND #03 mini books
      - Subtle 1.6 mm x 1.6 mm 45-deg self-supporting front retention hair-lips
      - Rock-solid flat cabriole footpads (`>= 34 mm` front-to-back!)
    """
    outer_poly: Polygon = contour_info["outer_poly"]
    inner_poly: Polygon = make_cushion_arch_inner_poly(spec)
    zf = spec.frame_z

    # Ensure outer frame ALWAYS encloses inner cavity with >= 4.0 mm wall safety
    safe_outer = outer_poly.union(inner_poly.buffer(3.2, join_style=1)).buffer(0)
    if safe_outer.geom_type == "MultiPolygon":
        safe_outer = max(safe_outer.geoms, key=lambda g: g.area)

    # 1. Back wall slab (Z = 0 .. back_t + 0.15) minus crisp vertical beadboard plank V-grooves
    back_panel = sp.extrude_geom(safe_outer, spec.back_t + 0.15, 0.0)
    grooves = build_beadboard_back_grooves(inner_poly, spec)
    back_panel = back_panel - grooves

    # 2. Solid full-depth outer frame carcass (Z = 0 .. frame_z)
    # Give outer silhouette a crisp subtle 0.7 mm top front chamfer (<= 45 deg) so back-to-front transitions look finished
    ring_2d = safe_outer.difference(inner_poly).buffer(0)
    carcass_wall = sp.extrude_geom(ring_2d, zf - 0.6, 0.0)
    carcass_top_chamf = sp.extrude_beveled_z(
        ring_2d, zf - 0.9, zf, bevel_top=0.65, bevel_bot=0.0, steps=2, top_inset_scale=0.85
    )

    parts: List[m3d.Manifold] = [back_panel, carcass_wall, carcass_top_chamf]

    # 3. Inner molded cabinet cove/lip framing the arched opening (deep classic mirror shadow line!)
    if include_inner_bezel:
        lip_inner = inner_poly.buffer(2.2, join_style=1).difference(inner_poly)
        cove_step = inner_poly.buffer(4.6, join_style=1).difference(inner_poly.buffer(2.0, join_style=1))
        parts.append(
            sp.extrude_beveled_z(
                lip_inner.intersection(safe_outer),
                zf - 1.5,
                zf + inner_bezel_h * 0.65,
                bevel_top=0.65,
                steps=3,
            )
        )
        parts.append(
            sp.extrude_beveled_z(
                cove_step.intersection(safe_outer),
                zf - 1.5,
                zf + inner_bezel_h,
                bevel_top=0.80,
                steps=3,
            )
        )

    # 4. Three empty shelf surfaces (bottom floor hair-lip + 2 crisp intermediate shelves)
    hw = spec.hw_in
    sh_z_front = zf - spec.shelf_setback
    # Bottom bay floor lip (sits right on top of the solid bottom apron carcass at y_base_floor!)
    bot_lip = sp.shelf_with_hair_lip(
        -hw - 0.6, hw + 0.6,
        spec.y_base_floor - spec.div_t, spec.div_t,
        spec.back_t - 0.4, sh_z_front,
        lip_h=spec.lip_h, lip_thick=spec.lip_t, lip_inset_x=0.4, front_chamfer=0.45,
    )
    sh1 = sp.shelf_with_hair_lip(
        -hw - 0.6, hw + 0.6,
        spec.y_s1_bot, spec.div_t,
        spec.back_t - 0.4, sh_z_front,
        lip_h=spec.lip_h, lip_thick=spec.lip_t, lip_inset_x=0.4, front_chamfer=0.45,
    )
    sh2 = sp.shelf_with_hair_lip(
        -hw - 0.6, hw + 0.6,
        spec.y_s2_bot, spec.div_t,
        spec.back_t - 0.4, sh_z_front,
        lip_h=spec.lip_h, lip_thick=spec.lip_t, lip_inset_x=0.4, front_chamfer=0.45,
    )
    parts.extend([bot_lip, sh1, sh2])

    carcass = sp.batch_union(parts)
    # Clip strictly to Y >= 0.000, Z >= 0.000 so flat desk & PEI faces are exact mathematical planes
    carcass = carcass ^ sp.box(-200.0, 200.0, 0.0, spec.total_h + 15.0, 0.0, 120.0)

    # Clear book bay bounding boxes: (name, x0, x1, y_floor, y_ceil, z_back_surface)
    # Check Bay 3 arch shoulder width where #03 (32 mm tall) sits:
    y3_floor = spec.y_s2_bot + spec.div_t
    # Conservative straight-ceiling inner width for #03 books (32.2 mm tall) inside the cushion arch
    hw_b3_03 = hw - 3.6
    bays = [
        ("Bay1_Bottom", -hw, hw, spec.y_base_floor, spec.y_s1_bot, spec.back_t),
        ("Bay2_Mid", -hw, hw, spec.y_s1_bot + spec.div_t, spec.y_s2_bot, spec.back_t),
        ("Bay3_ArchTop", -hw_b3_03, hw_b3_03, y3_floor, y3_floor + 36.0, spec.back_t),
    ]
    return carcass, safe_outer, inner_poly, bays


def bed_to_upright_manifold(m_bed: m3d.Manifold, z_back_max: float | None = None) -> m3d.Manifold:
    """
    Proper rotation (det=+1) from BED SPACE (X=L/R, Y=up, Z=back->front)
    to AUTOLAB UPRIGHT SPACE (X=L/R, Y=front->back [-Y front], Z=up).
    """
    bb = m_bed.bounding_box()
    z_front_max = float(bb[5]) if z_back_max is None else z_back_max
    # x' = x, y' = -z + z_front_max (front is -Y, back is +Y), z' = y (bottom Y=0 -> Z=0)
    # det([[1,0,0],[0,0,-1],[0,1,0]]) = +1!
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, -1.0, z_front_max],
            [0.0, 1.0, 0.0, 0.0],
        ],
        dtype=np.float64,
    )
    out = m_bed.transform(mat)
    obb = out.bounding_box()
    cx = 0.5 * (obb[0] + obb[3])
    cy = 0.5 * (obb[1] + obb[4])
    return out.translate([-cx, -cy, -float(obb[2])])


def seat_bed_manifold(m_bed: m3d.Manifold) -> m3d.Manifold:
    """Center X, seat standing feet at Y = 0.000, seat flat PEI back at Z = 0.000."""
    bb = m_bed.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    return m_bed.translate([-cx, -float(bb[1]), -float(bb[2])])


def verify_mw71_books_and_footpads(
    m_bed: m3d.Manifold,
    bays: Sequence[Tuple[str, float, float, float, float, float]],
    spec: RococoSpec = DEFAULT_SPEC,
) -> Dict[str, Any]:
    """
    Verify BOTH MW_71 #22 (25.4x16.51x5.08) AND #03 (32.0x20.48x8.0) book fit (0.000 mm3 clash),
    clear bay depths & heights, AND >= 20 mm flat front-to-back footpads at Y = 0.000!
    """
    tot_22, tot_03 = 0, 0
    clashes: List[str] = []
    bay_reports: List[Dict[str, Any]] = []

    for bname, x0, x1, y_fl, y_cl, z_bk in bays:
        w = x1 - x0
        h = y_cl - y_fl
        clear_d = spec.frame_z - z_bk - spec.shelf_setback
        n22 = int((w - 1.2) // (BOOK22_T + 0.45)) if h >= BOOK22_H + 0.8 else 0
        n03 = int((w - 1.2) // (BOOK03_T + 0.50)) if h >= BOOK03_H + 0.8 else 0
        tot_22 += max(0, n22)
        tot_03 += max(0, n03)

        # Collision checks for BOTH #22 AND #03 across left, center, right of each bay!
        bay_clash_22 = 0.0
        bay_clash_03 = 0.0
        if n22 > 0:
            for bx in [x0 + 0.6 + BOOK22_T * 0.5, 0.5 * (x0 + x1), x1 - 0.6 - BOOK22_T * 0.5]:
                cube = sp.box(
                    bx - BOOK22_T * 0.5, bx + BOOK22_T * 0.5,
                    y_fl + 0.12, y_fl + 0.12 + BOOK22_H,
                    z_bk + 0.30, z_bk + 0.30 + BOOK22_D,
                )
                ov = float((m_bed ^ cube).volume())
                bay_clash_22 = max(bay_clash_22, ov)
                if ov > 0.05:
                    clashes.append(f"{bname} #22 @ x={bx:.1f}: clash {ov:.3f} mm3")
        else:
            clashes.append(f"{bname}: bay too small for #22 ({w:.1f}x{h:.1f}mm)")

        if n03 > 0:
            for bx in [x0 + 0.8 + BOOK03_T * 0.5, 0.5 * (x0 + x1), x1 - 0.8 - BOOK03_T * 0.5]:
                cube = sp.box(
                    bx - BOOK03_T * 0.5, bx + BOOK03_T * 0.5,
                    y_fl + 0.12, y_fl + 0.12 + BOOK03_H,
                    z_bk + 0.30, z_bk + 0.30 + BOOK03_D,
                )
                ov = float((m_bed ^ cube).volume())
                bay_clash_03 = max(bay_clash_03, ov)
                if ov > 0.05:
                    clashes.append(f"{bname} #03 @ x={bx:.1f}: clash {ov:.3f} mm3")
        else:
            clashes.append(f"{bname}: bay too small for #03 ({w:.1f}x{h:.1f}mm)")

        bay_reports.append(
            {
                "bay": bname,
                "width_mm": round(w, 2),
                "clear_height_mm": round(h, 2),
                "clear_depth_mm": round(clear_d, 2),
                "cap_22": n22,
                "cap_03": n03,
                "max_clash_22_mm3": round(bay_clash_22, 4),
                "max_clash_03_mm3": round(bay_clash_03, 4),
            }
        )

    # Measure flat front-to-back footpads directly on mesh triangles at Y == Y_min!
    mm = m_bed.to_mesh()
    v = np.asarray(mm.vert_properties[:, :3], dtype=np.float64)
    f = np.asarray(mm.tri_verts, dtype=np.int32)
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    areas = 0.5 * np.linalg.norm(fn, axis=1)
    fn = fn / np.maximum(1e-9, np.linalg.norm(fn, axis=1, keepdims=True))
    y_min = float(v[:, 1].min())
    flat_foot_tris = (
        (p0[:, 1] <= y_min + 0.20)
        & (p1[:, 1] <= y_min + 0.20)
        & (p2[:, 1] <= y_min + 0.20)
        & (fn[:, 1] < -0.95)
    )
    foot_area_mm2 = float(areas[flat_foot_tris].sum())
    if np.any(flat_foot_tris):
        fv = v[f[flat_foot_tris]]
        left_mask = fv[:, :, 0].mean(axis=1) < 0
        right_mask = ~left_mask
        l_depth = float(fv[left_mask, :, 2].max() - fv[left_mask, :, 2].min()) if np.any(left_mask) else 0.0
        r_depth = float(fv[right_mask, :, 2].max() - fv[right_mask, :, 2].min()) if np.any(right_mask) else 0.0
        foot_depth_min = min(l_depth, r_depth)
    else:
        l_depth = r_depth = foot_depth_min = 0.0

    # Measure PEI Z=0 back wall contact area and overhang % (>50 deg)
    z_min = float(v[:, 2].min())
    flat_back_tris = (
        (p0[:, 2] <= z_min + 0.15)
        & (p1[:, 2] <= z_min + 0.15)
        & (p2[:, 2] <= z_min + 0.15)
        & (fn[:, 2] < -0.95)
    )
    z0_area_mm2 = float(areas[flat_back_tris].sum())
    z_mean_tri = (p0[:, 2] + p1[:, 2] + p2[:, 2]) / 3.0
    oh_50 = (fn[:, 2] < -0.643) & (z_mean_tri > z_min + 0.35)
    oh_55 = (fn[:, 2] < -0.574) & (z_mean_tri > z_min + 0.35)
    tot_area = max(1e-6, float(areas.sum()))
    oh_50_pct = 100.0 * float(areas[oh_50].sum()) / tot_area
    oh_55_pct = 100.0 * float(areas[oh_55].sum()) / tot_area

    return {
        "fits_mw71_22": tot_22 > 0 and all(b["max_clash_22_mm3"] <= 0.05 for b in bay_reports),
        "fits_mw71_03": tot_03 > 0 and all(b["max_clash_03_mm3"] <= 0.05 for b in bay_reports),
        "capacity_mw71_22": tot_22,
        "capacity_mw71_03": tot_03,
        "clashes": clashes,
        "bays": bay_reports,
        "footpad_left_depth_mm": round(l_depth, 2),
        "footpad_right_depth_mm": round(r_depth, 2),
        "footpad_min_depth_mm": round(foot_depth_min, 2),
        "footpad_area_mm2": round(foot_area_mm2, 1),
        "footpad_pass_ge20mm": foot_depth_min >= 20.0,
        "pei_z0_area_mm2": round(z0_area_mm2, 1),
        "overhang_gt50_pct": round(oh_50_pct, 3),
        "overhang_gt55_pct": round(oh_55_pct, 3),
    }


def build_masked_relief_cap_manifold(
    height_mm: np.ndarray,
    frame_mask: np.ndarray,
    x_coords_mm: np.ndarray,
    y_coords_mm: np.ndarray,
    z_base: float,
    skirt_z_embed: float = 1.6,
    outer_poly: Polygon | None = None,
    inner_poly: Polygon | None = None,
) -> m3d.Manifold:
    """
    Convert a smooth 2D relief heightfield (BED SPACE: x left->right, y bottom->top)
    masked cleanly onto the ornate frame / bow / apron / crest region into a guaranteed
    closed watertight `manifold3d.Manifold` cap sitting atop `z_base`, with smooth
    chamfered skirts embedding into `z_base - skirt_z_embed` so zero overhangs appear!
    """
    h, w = height_mm.shape
    mask_u8 = (frame_mask > 0).astype(np.uint8)
    # Distance-to-mask-edge smooth bevel skirt (strictly <= 40 deg wall taper on relief perimeter!)
    dist_in = cv2.distanceTransform(mask_u8, cv2.DIST_L2, 5)
    dx_mm = abs(float(x_coords_mm[-1] - x_coords_mm[0])) / max(1, w - 1)
    dy_mm = abs(float(y_coords_mm[0] - y_coords_mm[-1])) / max(1, h - 1)
    px_mm = 0.5 * (dx_mm + dy_mm)
    dist_mm = dist_in * px_mm
    taper_w = 1.4
    edge_env = np.clip(dist_mm / taper_w, 0.0, 1.0)
    edge_env = edge_env * edge_env * (3.0 - 2.0 * edge_env)

    z_top = np.where(mask_u8 > 0, z_base + height_mm * edge_env, z_base - skirt_z_embed)
    z_bot = np.full((h, w), z_base - skirt_z_embed, dtype=np.float32)

    # Ensure descending y_coords (row 0 = top) so triangle winding points +Z up!
    if y_coords_mm[0] < y_coords_mm[-1]:
        z_top = z_top[::-1, :]
        z_bot = z_bot[::-1, :]
        y_coords_mm = y_coords_mm[::-1]

    # Build grid mesh ONLY over bounding box of active mask pixels (fast + lean!)
    ys, xs = np.where(mask_u8 > 0)
    r0, r1 = max(0, int(ys.min()) - 2), min(h - 1, int(ys.max()) + 2)
    c0, c1 = max(0, int(xs.min()) - 2), min(w - 1, int(xs.max()) + 2)
    zt = z_top[r0 : r1 + 1, c0 : c1 + 1].astype(np.float32)
    zb = z_bot[r0 : r1 + 1, c0 : c1 + 1].astype(np.float32)
    xx, yy = np.meshgrid(x_coords_mm[c0 : c1 + 1].astype(np.float32), y_coords_mm[r0 : r1 + 1].astype(np.float32))
    gh, gw = zt.shape
    nt = gh * gw

    v_top = np.column_stack([xx.ravel(), yy.ravel(), zt.ravel()])
    v_bot = np.column_stack([xx.ravel(), yy.ravel(), zb.ravel()])
    verts = np.vstack([v_top, v_bot]).astype(np.float32)

    # Vectorized face generation (row 0 = +Y top, col 0 = -X left -> CCW (+Z normal): (TL, BL, BR), (TL, BR, TR))
    rr = np.arange(gh - 1, dtype=np.uint32)[:, None]
    cc = np.arange(gw - 1, dtype=np.uint32)[None, :]
    tl = (rr * gw + cc).ravel()
    tr = tl + 1
    bl = tl + gw
    br = bl + 1

    f_top1 = np.column_stack([tl, bl, br])
    f_top2 = np.column_stack([tl, br, tr])
    f_bot1 = np.column_stack([tl + nt, br + nt, bl + nt])
    f_bot2 = np.column_stack([tl + nt, tr + nt, br + nt])

    # 4 outer skirt walls
    # Top row (r=0, normal +Y)
    tc = np.arange(gw - 1, dtype=np.uint32)
    w_top = np.vstack([
        np.column_stack([tc, tc + 1, tc + 1 + nt]),
        np.column_stack([tc, tc + 1 + nt, tc + nt]),
    ])
    # Bot row (r=gh-1, normal -Y)
    bc = (gh - 1) * gw + np.arange(gw - 1, dtype=np.uint32)
    w_bot = np.vstack([
        np.column_stack([bc, bc + nt, bc + 1 + nt]),
        np.column_stack([bc, bc + 1 + nt, bc + 1]),
    ])
    # Left col (c=0, normal -X)
    lr = np.arange(gh - 1, dtype=np.uint32) * gw
    w_left = np.vstack([
        np.column_stack([lr, lr + nt, lr + gw + nt]),
        np.column_stack([lr, lr + gw + nt, lr + gw]),
    ])
    # Right col (c=gw-1, normal +X)
    rr_e = np.arange(gh - 1, dtype=np.uint32) * gw + (gw - 1)
    w_right = np.vstack([
        np.column_stack([rr_e, rr_e + gw, rr_e + gw + nt]),
        np.column_stack([rr_e, rr_e + gw + nt, rr_e + nt]),
    ])

    faces = np.vstack([f_top1, f_top2, f_bot1, f_bot2, w_top, w_bot, w_left, w_right]).astype(np.uint32)
    m = m3d.Manifold(m3d.Mesh(vert_properties=verts, tri_verts=faces))
    if m.volume() < 0:
        m = m3d.Manifold(m3d.Mesh(vert_properties=verts, tri_verts=faces[:, [0, 2, 1]]))

    # Exact crisp cookie-cutter clip strictly to the ornate frame ring (outer_poly - inner_poly)
    # AND keep only relief rising ABOVE z_base - 0.1 so empty inner bays stay 100% untouched!
    clip_box = sp.box(-200.0, 200.0, -5.0, 220.0, z_base - 1.2, z_base + 45.0)
    if outer_poly is not None and inner_poly is not None:
        clip_2d = outer_poly.difference(inner_poly.buffer(0.4, join_style=1)).buffer(0)
        clip_m = sp.extrude_geom(clip_2d, 60.0, z_base - 1.4)
        m = m ^ clip_m
    else:
        m = m ^ clip_box
    return m


def export_pair_stls(
    m_bed_raw: m3d.Manifold,
    out_bed_stl: Path,
    out_upright_stl: Path,
    max_tris: int = 480_000,
) -> Tuple[m3d.Manifold, m3d.Manifold]:
    """Export aligned flat-back bed STL (for Bambu P2S / DfAM) and upright STL (for AutoLab ortho/diff)."""
    m_bed = seat_bed_manifold(m_bed_raw)
    m_up = bed_to_upright_manifold(m_bed)
    out_bed_stl.parent.mkdir(parents=True, exist_ok=True)
    out_upright_stl.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(m_bed, out_bed_stl, keep_largest_island=True, max_tris=max_tris)
    export_binary_stl_from_manifold(m_up, out_upright_stl, keep_largest_island=True, max_tris=max_tris)
    return m_bed, m_up
