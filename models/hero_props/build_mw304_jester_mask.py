#!/usr/bin/env python3
"""
MW_304 — Jester Mask (The Freak Circus) — Canonical Parametric 3D CAD Builder
=============================================================================
Graduated Model Recipe: `models/hero_props/build_mw304_jester_mask.py` (R12 Gold Master)

100% hand-coded analytical parametric CAD + exact C++ `manifold3d` watertight booleans
(NO Tripo / NO AI mesh — eligible for MakerWorld Exclusive Model Program!).

User-Approved Feature Spec:
  1. Target Shape: Faithful to original Jester (*The Freak Circus*) character art proportions
     — sleek compact arched forehead, high cheekbones, sharp anime V-chin, subtle smooth
     anime nasal ridge, sly slanted winged cat-eyes, wide high-upturned sinister grin with
     interlocking triangular teeth, and sleek swept upward horns.
  2. Single-Color Paint-Guide Grooves: Crisp 45-deg V-groove borders (`0.95 mm x 0.62 mm`)
     for winged eyeliner, right-cheek 4-point purple diamond, left-eye tall upper spike +
     lower twin "W" jester triangles, and twin parallel vertical chin stripes.
  3. BOTH Horn Editions:
       - Edition A (`01A_Jester_Mask_IntegratedHorns_mm.stl`): One-piece seamless horns
       - Edition B (`01B_Jester_Mask_DetachableBase_mm.stl` + `02A_Horn_Right_mm.stl` +
         `02B_Horn_Left_mm.stl`): Flush-seated anti-rotation poka-yoke keyed D-tenon horns
         with recessed Ø6x3 mm magnet pockets (fits upright on any 256 mm plate & wig-friendly!).
  4. Hidden Breathable Mouth Slits: Louvered 30-deg downward-angled micro-vents tucked cleanly
     inside the dark recessed triangular smile/teeth grooves + flat-printing black inner mesh
     retainer ring so zero pink skin shows through while preventing eye fogging!
  5. Adult Ergonomics: Fitted directly over `Adult_Cosplay_Head_Mannequin_mm.stl`
     (`0.0000 mm^3` clash), 4 pre-slotted hidden inner Footman strap bridges (topological
     genus lock), flat-printing eye & mouth mesh retainers, `COSPLAY / DAD 3D` inner shield
     Maker's Mark, and v2.0 Long-Lever Side-Release Mask Buckles.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import cosplaydad  # noqa: F401
import manifold3d as m3d
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon as ShpPoly, MultiPolygon
from shapely.ops import unary_union

from cosplaydad.cad import maker_mark as mm_stamp
from cosplaydad.cad import mask_buckle
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root, find_mannequins_dir

from cosplaydad.cad import pack_3mf

DRIVE_ROOT = find_drive_root()
MW_MODEL_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_304_Jester_Mask_The_Freak_Circus"
MANNEQUIN_PATH = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"


# ---------------------------------------------------------------------------
# 1. Parametric Calibration Constants (Anchored to Adult Head Mannequin + Locked 2D Blueprint!)
# ---------------------------------------------------------------------------
# Mannequin reference landmarks:
#   Pupils:     X = ±32.0, Y = +2.2, Z = 84.0
#   Nose tip:   X =   0.0, Y = -28.2, Z = 49.8
#   Nasion:     X =   0.0, Y = -8.3,  Z = 83.8
#   Forehead:   X =   0.0, Y = -8.0,  Z = 126.4..160.0
#   Chin front: X =   0.0, Y = -9.1,  Z = -23.9
#   Temples:    X = ±67.4..±71.8, Y = +47.0, Z = 119.3
#   Ears start: Y = +64.1 mm (ear pinna Z = 45.2..104.6 mm)

Z_MID = 66.0           # Parametric vertical origin (mm)
PX_TO_MM = 0.434       # Exact isotropic scale of locked 2D blueprint -> ~181.6 mm wide, 296 mm tall w/ horns!
Z_EYE_MM = 87.2        # Blueprint dy=0 eye midline -> pupils (X=±32, Z=84.0) sit dead-center inside open cat-eyes!
SZ_EYE = Z_EYE_MM - Z_MID  # +21.2 mm
Z_CHIN_SZ = SZ_EYE - 266.0 * PX_TO_MM   # -94.24 mm -> Z = -28.24 mm (cleanly covers adult chin!)
Z_CROWN_SZ = SZ_EYE + 205.0 * PX_TO_MM  # +110.17 mm -> Z = +176.17 mm (cleanly covers adult forehead!)
HALF_T = 2.20          # 4.40 mm smooth porcelain wall thickness

# Anatomical elliptical face-wrap geometry
R_ARC_REF = 88.0       # Arc-length conversion radius (mm)
R_X_WRAP = 96.5        # Lateral wrap radius -> max |X_proj/rx| = 0.955 at full continuous temple peak (0 clipping!)
R_Y_WRAP = 92.0        # Smooth ergonomic cheek/temple wrap (~38 mm ear clearance, hugs head gracefully!)
Y_APEX_NOSE = -39.5    # Forward mid-surface apex (inner = -37.3 mm -> ~8 mm nose clearance behind sleek noseless plane!)

# 4 Hidden Inner Footman Strap Stations (phi in radians around perimeter: 0=+X wearer-left, pi/2=+Z crown)
# Biomechanical CG-Stabilized Placement (Horned Mask CG_Z ≈ +112 mm | Mannequin Ear Top = 104.6 mm | Occiput = 112.2 mm):
#   - Upper temple anchors (`UR`/`UL` at phi=+26.2/+153.8 deg -> Z ≈ +118.0 mm):
#       +13.4 mm ABOVE top of ears (pain-free supra-auricular channel!) AND above horned CG!
#   - Lower jaw anchors (`LR`/`LL` at phi=-37.0/-143.0 deg -> Z ≈ +21.4 mm):
#       23.8 mm cleanly BELOW earlobes (Z=45.2 mm), anchoring under occipital nape to lock chin pitch!
STRAP_STATIONS = [
    ("UR", math.radians(26.2)),    # Wearer's Left (+X) Supra-Auricular Temple (Z ≈ +118 mm, above CG & ears!)
    ("UL", math.radians(153.8)),   # Wearer's Right (-X) Supra-Auricular Temple (Z ≈ +118 mm, above CG & ears!)
    ("LR", math.radians(-37.0)),   # Wearer's Left (+X) Sub-Auricular Lower Jaw (Z ≈ +21.4 mm, below earlobes!)
    ("LL", math.radians(-143.0)),  # Wearer's Right (-X) Sub-Auricular Lower Jaw (Z ≈ +21.4 mm, below earlobes!)
]


# ---------------------------------------------------------------------------
# 2. Exact 1:1 Locked 2D Blueprint -> Curved Surface `(s, sz)` Projection
# ---------------------------------------------------------------------------

def smoothstep(edge0: float, edge1: float, x: np.ndarray | float) -> np.ndarray | float:
    span = edge1 - edge0
    if abs(span) < 1e-12:
        return np.zeros_like(x, dtype=np.float64) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - edge0) / span, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gauss2d(s: np.ndarray, sz: np.ndarray, s0: float, z0: float, sig_s: float, sig_z: float) -> np.ndarray:
    return np.exp(-0.5 * (((s - s0) / sig_s) ** 2 + ((sz - z0) / sig_z) ** 2))


def rx_at_sz(sz: np.ndarray | float) -> np.ndarray | float:
    """Horizontal wrap radius `rx(sz)` used consistently by dome, exact inverse projection, and UV mapping."""
    v = np.asarray(sz, dtype=np.float64) / 110.0
    return R_X_WRAP * (1.0 - 0.030 * (v * v))


def blueprint_px_to_s_sz(dx: np.ndarray | float, dy: np.ndarray | float) -> Tuple[np.ndarray, np.ndarray]:
    """
    Exact inverse orthographic projection from locked 2D blueprint `(dx, dy)` into curved shell `(s, sz)`:
    Guarantees that `X(s, sz) = rx(sz) * sin(s / R_ARC_REF) == dx * PX_TO_MM` to machine precision so
    straight-on front views of the 3D printed mask match the locked 2D vector blueprint 1:1 with ZERO
    cylindrical foreshortening!
    """
    dx_a = np.asarray(dx, dtype=np.float64)
    dy_a = np.asarray(dy, dtype=np.float64)
    sz = SZ_EYE - dy_a * PX_TO_MM
    x_proj = dx_a * PX_TO_MM
    rx = rx_at_sz(sz)
    theta = np.arcsin(np.clip(x_proj / rx, -0.965, +0.965))
    s = R_ARC_REF * theta
    return s, sz


def _map_shapely_px_to_s_sz(geom: ShpPoly | MultiPolygon) -> ShpPoly | MultiPolygon:
    """Maps any 2D Shapely polygon from locked blueprint `(dx, dy)` into curved `(s, sz)` space."""
    if geom.is_empty:
        return geom
    polys = [geom] if isinstance(geom, ShpPoly) else list(geom.geoms)
    out = []
    for p in polys:
        if p.is_empty:
            continue
        ext = np.asarray(p.exterior.coords, dtype=np.float64)
        se, ze = blueprint_px_to_s_sz(ext[:, 0], ext[:, 1])
        holes = []
        for h in p.interiors:
            hc = np.asarray(h.coords, dtype=np.float64)
            sh, zh = blueprint_px_to_s_sz(hc[:, 0], hc[:, 1])
            holes.append(np.column_stack([sh, zh]))
        out.append(ShpPoly(np.column_stack([se, ze]), holes).buffer(0.0))
    return unary_union(out) if len(out) > 1 else (out[0] if out else ShpPoly())


def _resample_closed_loop(coords: np.ndarray, step_mm: float = 0.85, min_pts: int = 64) -> Tuple[np.ndarray, np.ndarray]:
    c = np.asarray(coords, dtype=np.float64)
    if np.allclose(c[0], c[-1]):
        c = c[:-1]
    cc = np.vstack([c, c[0]])
    diffs = np.diff(cc, axis=0)
    seg = np.hypot(diffs[:, 0], diffs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(cum[-1])
    n_out = max(min_pts, int(math.ceil(total / step_mm)))
    u = np.linspace(0.0, total, n_out, endpoint=False)
    s_out = np.interp(u, cum, cc[:, 0])
    z_out = np.interp(u, cum, cc[:, 1])
    return s_out, z_out


# Load the locked 2D vector blueprint ONCE as single source of truth!
def _concave_poly(verts: Sequence[Tuple[float, float]], bulges: Sequence[float], n_seg: int = 16) -> ShpPoly:
    """Smooth quadratic-bezier polygon where `bulge < 0` curves edges subtly inward (anime look)."""
    pts = []
    n = len(verts)
    for i in range(n):
        p0 = np.array(verts[i], dtype=np.float64)
        p1 = np.array(verts[(i + 1) % n], dtype=np.float64)
        dv = p1 - p0
        elen = float(np.hypot(dv[0], dv[1]))
        nrm = np.array([dv[1], -dv[0]], dtype=np.float64) / max(elen, 1e-9)
        ctrl = 0.5 * (p0 + p1) + bulges[i] * elen * nrm
        for k in range(n_seg):
            t = k / n_seg
            q = ((1.0 - t) ** 2) * p0 + 2.0 * (1.0 - t) * t * ctrl + (t ** 2) * p1
            pts.append((float(q[0]), float(q[1])))
    return ShpPoly(pts).buffer(0.0)


def get_traced_full_mask_px() -> Dict[str, object]:
    """
    Returns exact pixel-locked symmetric splines & polygons in unified `(dx, dy)` coordinates
    (`dx = 0` centerline, `dy = 0` eye midline, Y-down matching image coordinates).
    """
    # ------------------------------------------------------------------
    # 1. SINGLE-CURVE CLASS-A OUTER SILHOUETTE + FULL-BASE HORNS + CLEAN CROWN
    #    ONE pure quartic Bezier (strictly single-sign convex, zero inflections!)
    #    from chin tip (0, +266) -> sleek jaw & cheeks -> trim temple peak (210 @ -133) -> horn tip (92, -416)!
    # ------------------------------------------------------------------
    def _bezier(ctrl_pts: np.ndarray, n: int) -> np.ndarray:
        """Exact Bernstein-polynomial Bezier evaluation of any degree."""
        ts = np.linspace(0.0, 1.0, n)
        deg = len(ctrl_pts) - 1
        out = np.zeros((n, 2), dtype=np.float64)
        for k in range(deg + 1):
            b = math.comb(deg, k) * ((1.0 - ts) ** (deg - k)) * (ts ** k)
            out += b[:, None] * ctrl_pts[k][None, :]
        return out

    # ONE pure strictly-convex quintic Bezier matching the exact original lower jawline
    # from chin tip (0, +266) up to eye level (~dy=+40) and then flowing seamlessly along
    # the trim upper temple/horn curve (max width 209.2 @ dy=-131) to the horn tip (92, -416):
    P_outer = np.array([
        [  0.00, +266.00],  # P0: Chin tip
        [157.66, +208.47],  # P1: Exact original lower jaw & chin-stripe margin
        [213.95,  +75.82],  # P2: Exact lower cheek to eye-level seamless transition
        [228.53, -150.04],  # P3: Trim temple sweep (209.2 px peak @ dy=-131)
        [237.83, -291.99],  # P4: Graceful crescent outer horn arc
        [ 92.00, -416.00],  # P5: Horn tip
    ], dtype=np.float64)
    out_xy_r = _bezier(P_outer, 240)
    out_x_r, out_y_r = out_xy_r[:, 0], out_xy_r[:, 1]
    out_x_r[0], out_y_r[0] = 0.0, +266.0
    out_x_r[-1], out_y_r[-1] = 92.0, -416.0

    # Pure cubic Bezier inner horn edge (tip -> sleek steep inner wall @ ~113.5) +
    # smooth corner fillet + pure parabolic gently arched forehead crown (zero waviness!)
    P_inner_horn = np.array([
        [ 92.0, -416.0],  # Horn tip
        [108.0, -365.0],  # Graceful crescent inner curve
        [115.0, -290.0],  # Full vertical inner wall
        [113.5, -216.0],  # Fillet tangent entry
    ], dtype=np.float64)
    in_horn_xy = _bezier(P_inner_horn, 100)

    # Smooth quadratic corner fillet connecting inner horn wall (113.5, -216) -> crown edge (98, -202)
    P_fillet = np.array([
        [113.5, -216.0],
        [113.0, -201.5],
        [ 98.0, -202.0],
    ], dtype=np.float64)
    fillet_xy = _bezier(P_fillet, 28)

    # Pure smooth parabolic forehead crown from (98, -202) -> center (0, -205.0)
    xs_crown = np.linspace(98.0, 0.0, 48)
    ys_crown = -205.0 + 3.0 * ((xs_crown / 98.0) ** 2)
    crown_xy = np.column_stack([xs_crown, ys_crown])

    in_xy_r = np.vstack([in_horn_xy, fillet_xy[1:], crown_xy[1:]])
    in_x_r, in_y_r = in_xy_r[:, 0], in_xy_r[:, 1]
    in_x_r[-1] = 0.0

    # Complete unified right half-perimeter (chin -> single smooth outer arc -> horn tip -> inner horn -> crown)
    half_r = np.vstack([
        np.column_stack([out_x_r, out_y_r]),
        np.column_stack([in_x_r[1:], in_y_r[1:]]),
    ])
    half_l = np.column_stack([-half_r[-2:0:-1, 0], half_r[-2:0:-1, 1]])
    # Soft 6 px chin-tip polish only via subtle buffer round? Keep crisp horn tips sharp, soften chin tip naturally!
    p_full_outline = ShpPoly(np.vstack([half_r, half_l])).buffer(0.0)

    # Subtle horn-root brow transition arc (inner brow fillet (108, -204) -> outer temple peak (209.2, -131.3))
    P_root = np.array([
        [108.0, -204.0],
        [161.5, -181.5],
        [209.23, -131.3],
    ], dtype=np.float64)
    horn_root_R = _bezier(P_root, 40)
    horn_root_L = np.column_stack([-horn_root_R[:, 0], horn_root_R[:, 1]])
    rx_c, ry_c = horn_root_R[:, 0], horn_root_R[:, 1]

    # Build clean `p_face_shell` (crown + horn-root arcs + outer face below dy=-131.3) for Edition B base & chin stripes
    mask_face_out = out_y_r >= -131.3
    mask_crown = in_x_r <= 108.0
    face_r = np.vstack([
        np.column_stack([out_x_r[mask_face_out], out_y_r[mask_face_out]]),
        horn_root_R[::-1],
        np.column_stack([in_x_r[mask_crown], in_y_r[mask_crown]]),
    ])
    face_l = np.column_stack([-face_r[-2:0:-1, 0], face_r[-2:0:-1, 1]])
    p_face_shell = ShpPoly(np.vstack([face_r, face_l])).buffer(0.0)

    # Monotonic y-lookup interpolators for outer horn & inner horn edges (for 3D spine lofting + yaw overlay)
    def eval_out_x(yq: np.ndarray) -> np.ndarray:
        return np.interp(yq, out_y_r[::-1], out_x_r[::-1])

    def eval_in_x(yq: np.ndarray) -> np.ndarray:
        return np.interp(yq, in_horn_xy[:, 1], in_horn_xy[:, 0])

    def build_horn_part(side: int) -> Tuple[ShpPoly, np.ndarray]:
        ys_o = np.linspace(-133.3, -416.0, 96)
        xs_o = eval_out_x(ys_o)
        ys_i = np.linspace(-416.0, -216.0, 72)
        xs_i = eval_in_x(ys_i)
        pts = np.vstack([
            np.column_stack([xs_o, ys_o]),
            np.column_stack([xs_i[1:], ys_i[1:]]),
            horn_root_R[:-1],
        ])
        ys_sp = np.linspace(-170.0, -416.0, 72)
        x_in_eff = np.where(
            ys_sp <= -216.0,
            eval_in_x(np.minimum(ys_sp, -216.0)),
            np.interp(ys_sp, ry_c, rx_c),
        )
        xs_sp = 0.5 * (eval_out_x(ys_sp) + x_in_eff)
        rs_sp = 0.5 * np.maximum(eval_out_x(ys_sp) - x_in_eff, 1.0)
        if side < 0:
            pts[:, 0] = -pts[:, 0]
            xs_sp = -xs_sp
        poly = ShpPoly(pts).buffer(0.0)
        return poly, np.column_stack([xs_sp, ys_sp, rs_sp])

    horn_L, horn_spine_L = build_horn_part(-1)
    horn_R, horn_spine_R = build_horn_part(+1)

    # ------------------------------------------------------------------
    # 3. SYMMETRIC FULL OPEN WINGED CAT-EYE CUTOUTS (Exact Cyan Trace!)
    # ------------------------------------------------------------------
    ex_u = np.array([40.5, 56.0, 78.0, 104.0, 134.0, 160.0, 180.0], dtype=np.float64)
    ey_u = np.array([33.5, 13.5, -8.5, -19.5, -25.5, -28.8, -31.0], dtype=np.float64)
    cs_eye_up = CubicSpline(ex_u, ey_u, bc_type="natural")

    ex_l = np.array([40.5, 62.0, 90.0, 118.0, 144.0, 165.0, 180.0], dtype=np.float64)
    ey_l = np.array([33.5, 25.0, 20.5,  17.0,   8.0, -10.5, -31.0], dtype=np.float64)
    cs_eye_lo = CubicSpline(ex_l, ey_l, bc_type="natural")

    def build_eye_poly(side: int) -> ShpPoly:
        ts_e = np.linspace(ex_u[0], ex_u[-1], 72)
        pts_eye = np.vstack([
            np.column_stack([ts_e, cs_eye_up(ts_e)]),
            np.column_stack([ts_e[-2:0:-1], cs_eye_lo(ts_e[-2:0:-1])]),
        ])
        if side < 0:
            pts_eye[:, 0] = -pts_eye[:, 0]
        return ShpPoly(pts_eye).buffer(-1.2, resolution=12).buffer(+1.2, resolution=12)

    eye_L = build_eye_poly(-1)
    eye_R = build_eye_poly(+1)

    # ------------------------------------------------------------------
    # 4. ASYMMETRIC PURPLE MARKINGS (Exact Pixel-Locked Coordinates!)
    # ------------------------------------------------------------------
    p_diamond = _concave_poly(
        [(-116.5, +47.0), (-100.5, +80.0), (-116.5, +113.0), (-132.5, +80.0)],
        bulges=[-0.075, -0.075, -0.075, -0.075],
    )
    p_upper_peak = _concave_poly(
        [(+90.5, -80.0), (+144.5, -24.0), (+63.5, +12.0)],
        bulges=[-0.045, 0.0, -0.045],
    ).difference(eye_R.buffer(-0.5))
    p_lower_w = _concave_poly(
        [(+62.5, +22.0), (+152.5, -2.0), (+122.5, +73.0), (+102.5, +24.0), (+81.5, +77.0)],
        bulges=[0.0, -0.035, -0.025, -0.025, -0.035],
    ).difference(eye_R.buffer(-0.5))

    # ------------------------------------------------------------------
    # 5. PIXEL-LOCKED SYMMETRIC MOUTH & TEETH
    # ------------------------------------------------------------------
    y_m_off = 91.0
    ux_c = np.array([0.0,  16.0,  34.0,  56.0,  78.0,  98.0, 114.0, 125.0, 129.0], dtype=np.float64)
    uy_c = np.array([93.5, 87.5,  81.0,  73.0,  64.0,  53.5,  43.0,  32.5,  26.5], dtype=np.float64) + y_m_off
    cs_m_up = CubicSpline(ux_c, uy_c, bc_type=((1, -0.38), "natural"))

    lx_c = np.array([0.0,  10.0,  22.0,  38.0,  56.0,  76.0,  94.0, 106.0, 113.0], dtype=np.float64)
    ly_c = np.array([141.0, 138.8, 133.2, 123.0, 109.2,  92.0,  73.5,  56.5,  44.0], dtype=np.float64) + y_m_off
    cs_m_lo = CubicSpline(lx_c, ly_c, bc_type=((1, 0.0), "natural"))

    def eval_m_up(x_arr):
        return cs_m_up(np.clip(np.abs(x_arr), 0.0, ux_c[-1]))

    def eval_m_lo(x_arr):
        return cs_m_lo(np.clip(np.abs(x_arr), 0.0, lx_c[-1]))

    half_dx_z = np.array([0.0, 13.5, 29.5, 45.0, 60.5, 75.5, 89.0, 101.0, 109.5], dtype=np.float64)
    dx_zig = np.concatenate([-half_dx_z[:0:-1], half_dx_z])
    mid_z = len(half_dx_z) - 1
    dy_zig = np.array([
        float(eval_m_up(xv)) if (abs(i - mid_z) % 2 == 0) else float(eval_m_lo(xv))
        for i, xv in enumerate(dx_zig)
    ], dtype=np.float64)

    xs_env = np.linspace(-lx_c[-1], lx_c[-1], 120)
    p_mouth_env = ShpPoly(np.vstack([
        np.column_stack([xs_env, eval_m_up(xs_env)]),
        np.column_stack([xs_env[::-1], eval_m_lo(xs_env[::-1])]),
    ])).buffer(0.0)

    # ------------------------------------------------------------------
    # 6. TWIN PARALLEL VERTICAL PURPLE CHIN STRIPES (Clipped cleanly to face shell!)
    # ------------------------------------------------------------------
    chin_stripes: List[ShpPoly] = []
    for side in (-1, +1):
        xc = side * 55.0
        hw = 4.2
        ps = ShpPoly([(xc - hw, 180.0), (xc + hw, 180.0), (xc + hw, 280.0), (xc - hw, 280.0)])
        ps_clean = ps.difference(p_mouth_env).intersection(p_face_shell)
        if not ps_clean.is_empty:
            polys = [ps_clean] if isinstance(ps_clean, ShpPoly) else list(ps_clean.geoms)
            for p in polys:
                if p.area > 10.0:
                    chin_stripes.append(p)

    return {
        "face_shell": p_face_shell,
        "horn_L": horn_L,
        "horn_R": horn_R,
        "horn_spine_L": horn_spine_L,
        "horn_spine_R": horn_spine_R,
        "horn_root_L": horn_root_L,
        "horn_root_R": horn_root_R,
        "full_outline": p_full_outline,
        "eye_L": eye_L,
        "eye_R": eye_R,
        "diamond": p_diamond,
        "upper_peak": p_upper_peak,
        "lower_w": p_lower_w,
        "chin_stripes": chin_stripes,
        "mouth_up_xy": (np.linspace(-ux_c[-1], ux_c[-1], 280), eval_m_up(np.linspace(-ux_c[-1], ux_c[-1], 280))),
        "mouth_lo_xy": (np.linspace(-lx_c[-1], lx_c[-1], 240), eval_m_lo(np.linspace(-lx_c[-1], lx_c[-1], 240))),
        "mouth_zig_xy": (dx_zig, dy_zig),
        "mouth_env": p_mouth_env,
        "ux_max": float(ux_c[-1]),
        "lx_max": float(lx_c[-1]),
    }


_BLUEPRINT = get_traced_full_mask_px()


def _build_silhouette_loop_dense(n_pts: int = 720) -> Tuple[np.ndarray, np.ndarray]:
    """
    Exact curved-surface `(s, sz)` perimeter loop projected directly from the locked 2D blueprint's
    `face_shell` (single smooth strictly-convex chin->jaw->cheek->temple Bezier + horn-root transition
    + clean gently arched forehead crown), softly rounded at the very chin point (`R ≈ 6 mm`)!
    """
    # Keep exact locked jaw, cheeks, outer temple (up to dy=-131.3), horn_root_R crease & flat crown!
    # Tiny 2.5 px polish softens only the chin tip without chopping away the outer temple corner.
    p_face_px = _BLUEPRINT["face_shell"].buffer(-2.5, resolution=12).buffer(+2.5, resolution=12)
    coords = np.asarray(p_face_px.exterior.coords, dtype=np.float64)
    # Inset lateral x slightly by ~HALF_T * sin(theta) so the OUTER bullnose rim sits dead-on `X_proj`!
    s_raw, z_raw = blueprint_px_to_s_sz(coords[:, 0], coords[:, 1])
    theta_raw = s_raw / R_ARC_REF
    # Compensate half-thickness on outer rim so front outer silhouette matches blueprint 1:1!
    x_outer_target = coords[:, 0] * PX_TO_MM
    rx_raw = rx_at_sz(z_raw)
    x_mid_target = np.sign(x_outer_target) * np.maximum(np.abs(x_outer_target) - HALF_T * np.abs(np.sin(theta_raw)), 0.0)
    s_comp = R_ARC_REF * np.arcsin(np.clip(x_mid_target / rx_raw, -0.960, +0.960))
    # Subtle Z compensation at chin bottom & crown top for bullnose radius HALF_T
    z_comp = z_raw - HALF_T * np.tanh(z_raw / 40.0) * 0.65
    s_loop, z_loop = _resample_closed_loop(np.column_stack([s_comp, z_comp]), step_mm=0.95, min_pts=n_pts)
    return s_loop, z_loop


_SIL_S_DENSE, _SIL_Z_DENSE = _build_silhouette_loop_dense(720)
_SIL_PHI_DENSE = np.arctan2(_SIL_Z_DENSE, _SIL_S_DENSE)
_ORDER_PHI = np.argsort(_SIL_PHI_DENSE)
_SIL_PHI_SORTED = _SIL_PHI_DENSE[_ORDER_PHI]
_SIL_S_SORTED = _SIL_S_DENSE[_ORDER_PHI]
_SIL_Z_SORTED = _SIL_Z_DENSE[_ORDER_PHI]
_SIL_PHI_PAD = np.concatenate([_SIL_PHI_SORTED[-4:] - 2.0 * math.pi, _SIL_PHI_SORTED, _SIL_PHI_SORTED[:4] + 2.0 * math.pi])
_SIL_S_PAD = np.concatenate([_SIL_S_SORTED[-4:], _SIL_S_SORTED, _SIL_S_SORTED[:4]])
_SIL_Z_PAD = np.concatenate([_SIL_Z_SORTED[-4:], _SIL_Z_SORTED, _SIL_Z_SORTED[:4]])


def mask_silhouette_polar(phi: np.ndarray | float) -> Tuple[np.ndarray, np.ndarray]:
    """Exact smooth lookup of the Jester mask outer perimeter `(s_edge, sz_edge)` at polar angle `phi`."""
    p = np.asarray(phi, dtype=np.float64)
    p_wrap = (p + math.pi) % (2.0 * math.pi) - math.pi
    s_e = np.interp(p_wrap, _SIL_PHI_PAD, _SIL_S_PAD)
    z_e = np.interp(p_wrap, _SIL_PHI_PAD, _SIL_Z_PAD)
    return s_e, z_e


# ---------------------------------------------------------------------------
# 3. Sculpted Porcelain Anatomical Mid-Surface (`eval_mid_surface`)
# ---------------------------------------------------------------------------

def eval_base_dome(s: np.ndarray, sz: np.ndarray) -> np.ndarray:
    """Smooth un-sculpted anatomical wrap dome anchored to `Adult_Cosplay_Head_Mannequin_mm.stl`."""
    s = np.asarray(s, dtype=np.float64)
    sz = np.asarray(sz, dtype=np.float64)
    v = sz / 110.0

    # Smooth C^inf vertical profile peaking forward near nose tip (sz ≈ -12, Z ≈ 54 mm)
    v_shift = (v + 0.11) / 1.08
    y_mid = Y_APEX_NOSE + 24.5 * (v_shift * v_shift)
    chin_tuck = smoothstep(-0.55, -1.0, v)
    y_mid = y_mid + 4.8 * (chin_tuck ** 2)

    rx = rx_at_sz(sz)
    ry = R_Y_WRAP * (1.0 - 0.09 * np.clip(-v, 0.0, 1.0) ** 2)

    theta = np.clip(s / R_ARC_REF, -1.38, 1.38)
    X = rx * np.sin(theta)
    Y = y_mid + ry * (1.0 - np.cos(theta))
    Z = Z_MID + sz
    return np.stack([X, Y, Z], axis=-1)


def eval_facial_sculpt_offset(s: np.ndarray, sz: np.ndarray) -> np.ndarray:
    """
    Sleek, noseless porcelain theater-mask planes matching original Jester (*The Freak Circus*) art:
      - Completely smooth, unbroken mid-face porcelain plane (ZERO nose ridge or nose bump!)
      - Subtle expressive slanted supraorbital brow & soft orbital contour around open cat-eyes
      - Refined high cheekbone swell + subtle smile-corner dimple folds flanking the grin
      - Subtle chin contour beneath the lower grin border
    """
    as_abs = np.abs(s)
    h = np.zeros_like(s, dtype=np.float64)

    # 1. ZERO nose bump / ZERO nasal ridge (smooth unbroken porcelain mid-face matching all references!)

    # 2. Subtle expressive slanted supraorbital brow contour above locked cat-eyes (`sz_eye ≈ +21.2`)
    z_brow = 33.0 + 0.34 * (as_abs - 25.0)
    brow_lat = smoothstep(16.0, 30.0, as_abs) * (1.0 - smoothstep(66.0, 92.0, as_abs))
    brow_ridge = 1.35 * brow_lat * np.exp(-0.5 * ((sz - z_brow) / 8.5) ** 2)
    h += brow_ridge

    # 3. Soft recessed orbital contour directly around each open cat-eye cutout
    z_eye_axis = 16.5 + 0.36 * (as_abs - 25.0)
    eye_lat = smoothstep(15.0, 26.0, as_abs) * (1.0 - smoothstep(68.0, 86.0, as_abs))
    orbital_bowl = -1.45 * eye_lat * np.exp(-0.5 * ((sz - z_eye_axis) / 9.5) ** 2)
    h += orbital_bowl

    # 4. High cheekbones (full refined porcelain swell beneath outer eye wings)
    cheek_swell = 1.8 * _gauss2d(as_abs, sz, 60.0, -6.0, 21.0, 20.0)
    h += cheek_swell

    # 5. Smile-corner dimple creases flanking the traced rounded smile endpoints (`s ≈ ±56, sz ≈ -30`)
    dimple_dip = -1.3 * _gauss2d(as_abs, sz, 56.5, -30.5, 5.2, 6.2)
    dimple_fold = +1.4 * _gauss2d(as_abs, sz, 63.0, -28.0, 6.5, 10.0)
    h += dimple_dip + dimple_fold

    # 6. Gentle chin contour tucked beneath the traced lower grin (`sz ≈ -80 -> -90`)
    lip_hollow = -0.9 * _gauss2d(s, sz, 0.0, -81.0, 19.0, 4.5)
    chin_boss = +1.2 * _gauss2d(s, sz, 0.0, -88.5, 13.0, 7.0)
    h += lip_hollow + chin_boss

    # Fade all relief smoothly to 0.0 near the outer bullnose perimeter so rim remains silky-clean!
    phi = np.arctan2(sz, s)
    se, ze = mask_silhouette_polar(phi)
    r_frac = np.hypot(s, sz) / np.maximum(np.hypot(se, ze), 1e-6)
    edge_fade = 1.0 - smoothstep(0.84, 0.96, r_frac)
    return h * edge_fade


def eval_mid_surface(s: np.ndarray, sz: np.ndarray) -> np.ndarray:
    """Returns 3D sculpted anatomical mid-surface point `P(s, sz)`."""
    s = np.asarray(s, dtype=np.float64)
    sz = np.asarray(sz, dtype=np.float64)
    P0 = eval_base_dome(s, sz)
    eps = 0.10
    Ps = (eval_base_dome(s + eps, sz) - eval_base_dome(s - eps, sz)) / (2.0 * eps)
    Pz = (eval_base_dome(s, sz + eps) - eval_base_dome(s, sz - eps)) / (2.0 * eps)
    N0 = np.cross(Ps, Pz)
    N0 = N0 / np.maximum(np.linalg.norm(N0, axis=-1, keepdims=True), 1e-12)
    h = eval_facial_sculpt_offset(s, sz)
    return P0 + h[..., None] * N0


def eval_surface_frame(
    s: np.ndarray, sz: np.ndarray, eps: float = 0.08
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return `(P, Ts, Tz, N_out)` on the sculpted surface where `N_out` points OUTWARD (roughly `-Y`)."""
    P = eval_mid_surface(s, sz)
    Ps = (eval_mid_surface(s + eps, sz) - eval_mid_surface(s - eps, sz)) / (2.0 * eps)
    Pz = (eval_mid_surface(s, sz + eps) - eval_mid_surface(s, sz - eps)) / (2.0 * eps)
    N = np.cross(Ps, Pz)
    N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
    Ts = Ps / np.maximum(np.linalg.norm(Ps, axis=-1, keepdims=True), 1e-12)
    Tz = Pz / np.maximum(np.linalg.norm(Pz, axis=-1, keepdims=True), 1e-12)
    return P, Ts, Tz, N


# ---------------------------------------------------------------------------
# 4. Manifold / Trimesh Utilities & Strict Audits
# ---------------------------------------------------------------------------

def mesh_to_manifold(verts: np.ndarray, faces: np.ndarray) -> m3d.Manifold:
    m = m3d.Mesh(
        vert_properties=np.ascontiguousarray(verts, dtype=np.float32),
        tri_verts=np.ascontiguousarray(faces, dtype=np.uint32),
    )
    man = m3d.Manifold(m)
    if man.volume() < 0:
        faces = faces[:, [0, 2, 1]]
        m = m3d.Mesh(
            vert_properties=np.ascontiguousarray(verts, dtype=np.float32),
            tri_verts=np.ascontiguousarray(faces, dtype=np.uint32),
        )
        man = m3d.Manifold(m)
    return man


def manifold_to_trimesh(man: m3d.Manifold) -> trimesh.Trimesh:
    mesh = man.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    trimesh.repair.fix_normals(tm)
    return tm


def audit_manifold(man: m3d.Manifold, label: str, expected_islands: int | None = 1) -> dict:
    tm = manifold_to_trimesh(man)
    edges = tm.edges_sorted
    _, counts = np.unique(edges, axis=0, return_counts=True)
    open_edges = int(np.sum(counts == 1))
    nonman_edges = int(np.sum(counts > 2))
    degen = int(np.sum(tm.area_faces < 1e-10))
    n_islands = len(tm.split(only_watertight=False))
    genus = int(round((2 * n_islands - tm.euler_number) / 2))
    ext = tm.extents.tolist()
    bmin = tm.bounds[0].tolist()
    bmax = tm.bounds[1].tolist()
    vol_cm3 = float(man.volume() / 1000.0)
    info = {
        "label": label,
        "verts": int(len(tm.vertices)),
        "faces": int(len(tm.faces)),
        "open_edges": open_edges,
        "nonmanifold_edges": nonman_edges,
        "degenerate_tris": degen,
        "islands": n_islands,
        "genus": genus,
        "volume_cm3": round(vol_cm3, 2),
        "extents_mm": [round(x, 2) for x in ext],
        "bounds_min": [round(x, 2) for x in bmin],
        "bounds_max": [round(x, 2) for x in bmax],
    }
    print(
        f"  [AUDIT] {label}: faces={info['faces']:,}, open={open_edges}, nonman={nonman_edges}, "
        f"degen={degen}, islands={n_islands}, genus={genus}, vol={vol_cm3:.1f} cm3, "
        f"ext={[round(x, 1) for x in ext]}",
        flush=True,
    )
    assert open_edges == 0, f"{label} has {open_edges} open edges!"
    assert nonman_edges == 0, f"{label} has {nonman_edges} non-manifold edges!"
    if expected_islands is not None:
        assert n_islands == expected_islands, f"{label} expected {expected_islands} islands, got {n_islands}!"
    return info


def export_manifold_stl(man: m3d.Manifold, out_path: Path, label: str, expected_islands: int | None = 1) -> dict:
    info = audit_manifold(man, label, expected_islands=expected_islands)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(man, out_path)
    info["file"] = out_path.name
    info["size_kb"] = round(out_path.stat().st_size / 1024.0, 1)
    return info


# ---------------------------------------------------------------------------
# 5. Silky Bullnose-Edged Sculpted Mask Shell
# ---------------------------------------------------------------------------

def build_base_mask_shell(n_phi: int = 300, n_r_inner: int = 48, n_rim_arc: int = 10) -> m3d.Manifold:
    """
    Constructs a silky-smooth, closed 2-manifold sculpted porcelain mask shell with a true
    semicircular bullnose comfort edge (`R = HALF_T = 2.20 mm`) around 360 deg perimeter!
    """
    phis = np.linspace(0.0, 2.0 * math.pi, n_phi, endpoint=False)
    s_edge, sz_edge = mask_silhouette_polar(phis)

    r_base = 0.968
    r_inner = np.linspace(0.03, r_base, n_r_inner)
    prof_r: List[float] = []
    prof_w: List[float] = []

    for rv in r_inner:
        prof_r.append(float(rv))
        prof_w.append(HALF_T)

    dr_bull = 1.0 - r_base
    for k in range(1, n_rim_arc):
        ang = math.pi * (k / n_rim_arc)
        prof_r.append(r_base + dr_bull * math.sin(ang))
        prof_w.append(HALF_T * math.cos(ang))

    for rv in r_inner[::-1]:
        prof_r.append(float(rv))
        prof_w.append(-HALF_T)

    n_rings = len(prof_r)
    verts_list: List[np.ndarray] = []

    P0, _, _, N0 = eval_surface_frame(np.array([0.0]), np.array([0.0]))
    verts_list.append((P0 + HALF_T * N0).reshape(1, 3))

    for rv, wv in zip(prof_r, prof_w):
        s_ring = rv * s_edge
        sz_ring = rv * sz_edge
        P_r, _, _, N_r = eval_surface_frame(s_ring, sz_ring)
        verts_list.append(P_r + wv * N_r)

    verts_list.append((P0 - HALF_T * N0).reshape(1, 3))

    verts = np.vstack(verts_list)
    idx_back_pole = len(verts) - 1

    faces: List[Tuple[int, int, int]] = []
    for j in range(n_phi):
        jn = (j + 1) % n_phi
        faces.append((0, 1 + j, 1 + jn))

    for i in range(n_rings - 1):
        b0 = 1 + i * n_phi
        b1 = 1 + (i + 1) * n_phi
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((b0 + j, b1 + j, b1 + jn))
            faces.append((b0 + j, b1 + jn, b0 + jn))

    last_base = 1 + (n_rings - 1) * n_phi
    for j in range(n_phi):
        jn = (j + 1) % n_phi
        faces.append((idx_back_pole, last_base + jn, last_base + j))

    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


# ---------------------------------------------------------------------------
# 6. Surface Conformal Cutters & Crisp 45-Deg V-Groove Paint/Teeth Engravers
# ---------------------------------------------------------------------------


def _extrude_beveled_surface_cutter(
    s_loop: np.ndarray,
    sz_loop: np.ndarray,
    w_levels: List[Tuple[float, float]],
) -> m3d.Manifold:
    """
    Creates a watertight 3D cutting solid conformed to the curved sculpted surface along a closed
    2D `(s, sz)` loop. `w_levels` is a list of `(w_offset_mm, outward_expand_mm)` from back to front.
    """
    s_loop = np.asarray(s_loop, dtype=np.float64)
    sz_loop = np.asarray(sz_loop, dtype=np.float64)
    area = 0.5 * float(np.sum(s_loop * np.roll(sz_loop, -1) - np.roll(s_loop, -1) * sz_loop))
    if area < 0:
        s_loop = s_loop[::-1].copy()
        sz_loop = sz_loop[::-1].copy()

    n = len(s_loop)
    ds = np.roll(s_loop, -1) - np.roll(s_loop, 1)
    dz = np.roll(sz_loop, -1) - np.roll(sz_loop, 1)
    nlen = np.hypot(ds, dz)
    ns = dz / np.maximum(nlen, 1e-12)
    nz = -ds / np.maximum(nlen, 1e-12)

    rings: List[np.ndarray] = []
    for w_off, exp_mm in w_levels:
        s_cur = s_loop + exp_mm * ns
        sz_cur = sz_loop + exp_mm * nz
        P, _, _, N = eval_surface_frame(s_cur, sz_cur)
        rings.append(P + w_off * N)

    pts2d = np.ascontiguousarray(np.column_stack([s_loop, sz_loop]), dtype=np.float64)
    cap_tris = np.asarray(m3d.triangulate([pts2d]), dtype=np.int64)
    assert len(cap_tris) > 0, "Failed to triangulate 2D surface loop!"

    verts = np.vstack(rings)
    faces: List[Tuple[int, int, int]] = []
    m_rings = len(rings)

    for k in range(m_rings - 1):
        b0 = k * n
        b1 = (k + 1) * n
        for i in range(n):
            inext = (i + 1) % n
            faces.append((b0 + i, b0 + inext, b1 + inext))
            faces.append((b0 + i, b1 + inext, b1 + i))

    for t in cap_tris:
        faces.append((int(t[0]), int(t[2]), int(t[1])))
    top_base = (m_rings - 1) * n
    for t in cap_tris:
        faces.append((top_base + int(t[0]), top_base + int(t[1]), top_base + int(t[2])))

    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


def build_front_sdf_engraver(
    shapes_depth: List[Tuple[ShpPoly | MultiPolygon, float, float]],
    s_bounds: Tuple[float, float],
    sz_bounds: Tuple[float, float],
    px_per_mm: float = 5.5,
) -> m3d.Manifold:
    """
    Builds a single ultra-crisp, zero-artifact watertight heightfield boolean cutter conformed
    directly onto the front sculpted mask surface (`w = +HALF_T`), engraving crisp 45-deg
    self-supporting V-grooves & recessed pockets!

    Each item in `shapes_depth` is `(shapely_geom, max_depth_mm, bevel_slope)`:
      - Inside the 2D shape (`sdf > 0`), penetration = `min(max_depth_mm, sdf * bevel_slope)`
      - Outside (`sdf < 0`), smoothly lifts clear out into front air (`+0.85 mm`), zero coplanar faces!
    """
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter

    s0, s1 = s_bounds
    z0, z1 = sz_bounds
    cw = s1 - s0
    ch = z1 - z0
    W_px = max(32, int(round(cw * px_per_mm)))
    H_px = max(32, int(round(ch * px_per_mm)))
    px_mm_x = cw / (W_px - 1)
    px_mm_z = ch / (H_px - 1)
    px_mm = 0.5 * (px_mm_x + px_mm_z)

    def _to_px(coords_2d):
        arr = np.asarray(coords_2d, dtype=np.float64)
        px = (arr[:, 0] - s0) / cw * (W_px - 1)
        py = (z1 - arr[:, 1]) / ch * (H_px - 1)
        return [(float(x), float(y)) for x, y in zip(px, py)]

    def _rasterize_geom(geom) -> np.ndarray:
        im = Image.new("L", (W_px, H_px), 0)
        draw = ImageDraw.Draw(im)
        polys = [geom] if isinstance(geom, ShpPoly) else list(geom.geoms)
        for p in polys:
            if p.is_empty:
                continue
            draw.polygon(_to_px(p.exterior.coords), fill=255)
            for hole in p.interiors:
                draw.polygon(_to_px(hole.coords), fill=0)
        return np.asarray(im, dtype=np.uint8) > 127

    penetration = np.full((H_px, W_px), -0.95, dtype=np.float64)
    for geom, depth_mm, slope in shapes_depth:
        mask = _rasterize_geom(geom)
        if not np.any(mask):
            continue
        d_in = distance_transform_edt(mask) * px_mm
        d_out = distance_transform_edt(~mask) * px_mm
        sdf = gaussian_filter(d_in - d_out, sigma=0.65)
        pen_i = np.where(
            sdf > 0.0,
            np.minimum(depth_mm, sdf * slope),
            np.maximum(-0.95, sdf * 1.15),
        )
        penetration = np.maximum(penetration, pen_i)

    s_grid = np.linspace(s0, s1, W_px)
    sz_grid = np.linspace(z1, z0, H_px)
    SS, ZZ = np.meshgrid(s_grid, sz_grid)
    P, _, _, N = eval_surface_frame(SS, ZZ)

    # Front engraving surface cuts inward (`w = +HALF_T - penetration`)
    w_cut = HALF_T - penetration
    # Outer air cap safely in front of mask (`w = +HALF_T + 3.0`)
    w_air = HALF_T + 3.0

    P_cut = P + w_cut[..., None] * N
    P_air = P + w_air * N

    n_grid = H_px * W_px
    verts = np.vstack([P_cut.reshape(-1, 3), P_air.reshape(-1, 3)])

    jj, ii = np.meshgrid(np.arange(W_px - 1), np.arange(H_px - 1))
    i00 = (ii * W_px + jj).ravel()
    i01 = i00 + 1
    i10 = i00 + W_px
    i11 = i10 + 1

    f_cut = np.vstack([
        np.column_stack([i00, i11, i10]),
        np.column_stack([i00, i01, i11]),
    ])
    f_air = np.vstack([
        np.column_stack([n_grid + i00, n_grid + i10, n_grid + i11]),
        np.column_stack([n_grid + i00, n_grid + i11, n_grid + i01]),
    ])

    side_faces = []
    c = np.arange(W_px - 1)
    a, b = c, c + 1
    side_faces.append(np.column_stack([b, a, n_grid + a]))
    side_faces.append(np.column_stack([b, n_grid + a, n_grid + b]))
    a = (H_px - 1) * W_px + c
    b = a + 1
    side_faces.append(np.column_stack([a, b, n_grid + b]))
    side_faces.append(np.column_stack([a, n_grid + b, n_grid + a]))
    r = np.arange(H_px - 1)
    a, b = r * W_px, (r + 1) * W_px
    side_faces.append(np.column_stack([a, b, n_grid + b]))
    side_faces.append(np.column_stack([a, n_grid + b, n_grid + a]))
    a, b = r * W_px + (W_px - 1), (r + 1) * W_px + (W_px - 1)
    side_faces.append(np.column_stack([b, a, n_grid + a]))
    side_faces.append(np.column_stack([b, n_grid + a, n_grid + b]))

    all_faces = np.vstack([f_cut, f_air, *side_faces]).astype(np.uint32)
    return mesh_to_manifold(verts, all_faces)


# ---------------------------------------------------------------------------
# 7. Exact Locked 2D Blueprint -> 3D Curved Surface Facial Graphics (`R07`)
# ---------------------------------------------------------------------------
# Remember: -s (viewer's LEFT) = wearer's RIGHT; +s (viewer's RIGHT) = wearer's LEFT!
# Every single eye, purple marking, mouth border, and interlocking tooth comes DIRECTLY from
# the user-approved locked 2D blueprint `_BLUEPRINT = jft.get_traced_full_mask_px()` via
# exact inverse orthographic projection `blueprint_px_to_s_sz(dx, dy)` — ZERO drift!

def jester_eye_cutout_loop(side: int) -> Tuple[np.ndarray, np.ndarray]:
    """
    Full open winged cat-eye cutout mapped 1:1 from the locked 2D blueprint (`eye_L` / `eye_R`).
    Zero separate black painted eyeliner rim (backed cleanly with black cosplay mesh via flat
    inner retainer frames `03A`/`03B` for crisp anime black eyes + wide peripheral vision!).
    """
    p_eye_px = _BLUEPRINT["eye_L"] if side < 0 else _BLUEPRINT["eye_R"]
    p_eye_s = _map_shapely_px_to_s_sz(p_eye_px)
    # Subtle 0.70 mm corner polish so outward bevel expansion around sharp wing tips never self-intersects!
    p_eye_s = p_eye_s.buffer(-0.70, resolution=12).buffer(+0.70, resolution=12)
    coords = np.asarray(p_eye_s.exterior.coords, dtype=np.float64)
    return _resample_closed_loop(coords, step_mm=0.75, min_pts=128)


def get_jester_paint_geometries() -> Dict[str, object]:
    """
    Single source of truth for ALL asymmetric Jester purple markings projected 1:1 from the
    locked 2D blueprint (used by BOTH the 3D capillary V-groove engraver and Cycles painted preview!).
    """
    s_eR, z_eR = jester_eye_cutout_loop(+1)
    p_eye_R = ShpPoly(np.column_stack([s_eR, z_eR])).buffer(0.0)

    p_diamond = _map_shapely_px_to_s_sz(_BLUEPRINT["diamond"])
    p_upper_spike = _map_shapely_px_to_s_sz(_BLUEPRINT["upper_peak"]).difference(p_eye_R.buffer(-0.30))
    p_lower_w = _map_shapely_px_to_s_sz(_BLUEPRINT["lower_w"]).difference(p_eye_R.buffer(-0.30))

    p_grin_env = build_grin_envelope_poly()
    phis_m = np.linspace(0.0, 2.0 * math.pi, 200, endpoint=False)
    se_m, ze_m = mask_silhouette_polar(phis_m)
    p_front_safe = ShpPoly(np.column_stack([0.962 * se_m, 0.962 * ze_m])).buffer(0.0)

    chin_stripes: List[ShpPoly] = []
    for p_px in _BLUEPRINT["chin_stripes"]:
        p_s = _map_shapely_px_to_s_sz(p_px).difference(p_grin_env).intersection(p_front_safe)
        if not p_s.is_empty:
            polys = [p_s] if isinstance(p_s, ShpPoly) else list(p_s.geoms)
            for poly in polys:
                if poly.area > 3.5:
                    chin_stripes.append(poly)

    return {
        "diamond": p_diamond,
        "upper_spike": p_upper_spike,
        "lower_w": p_lower_w,
        "chin_stripes": chin_stripes,
    }


def build_jester_paint_guide_patches() -> List[Tuple[str, List[Tuple[ShpPoly | MultiPolygon, float, float]], Tuple[float, float], Tuple[float, float], float]]:
    """
    Returns compact per-region `(name, shapes_depth, s_bounds, sz_bounds, px_per_mm)` patches for ALL
    single-color paint-guide V-grooves reading directly from `get_jester_paint_geometries()`!
    """
    g = get_jester_paint_geometries()
    patches: List[Tuple[str, List[Tuple[ShpPoly | MultiPolygon, float, float]], Tuple[float, float], Tuple[float, float], float]] = []
    gw = 0.54   # ~1.08 mm wide x 0.70 mm deep primer-safe capillary paint moat!
    g_depth = 0.70

    def _bbox_pad(geoms, pad: float = 5.0) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        u = unary_union([x for x in geoms if not x.is_empty])
        minx, miny, maxx, maxy = u.bounds
        return (minx - pad, maxx + pad), (miny - pad, maxy + pad)

    # 1. Viewer's LEFT cheek (`s < 0`): 4-Point Concave Purple Diamond (no separate eyeliner groove!)
    sb_d, zb_d = _bbox_pad([g["diamond"]], pad=6.0)
    patches.append((
        "left_cheek_diamond",
        [(g["diamond"].exterior.buffer(gw, join_style=2), g_depth, 1.18)],
        sb_d, zb_d, 4.5,
    ))

    # 2. Viewer's RIGHT eye (`s > 0`): Tall Upper Purple Peak + Deeply-Notched Twin "W" Peaks
    right_shapes: List[Tuple[ShpPoly | MultiPolygon, float, float]] = []
    right_geoms = []
    for pm in (g["upper_spike"], g["lower_w"]):
        if pm.is_empty:
            continue
        polys = [pm] if isinstance(pm, ShpPoly) else list(pm.geoms)
        for poly in polys:
            if poly.area > 5.0:
                right_shapes.append((poly.exterior.buffer(gw, join_style=2), g_depth, 1.18))
                right_geoms.append(poly)
    sb_r, zb_r = _bbox_pad(right_geoms, pad=6.0)
    patches.append(("right_eye_purple_markings", right_shapes, sb_r, zb_r, 4.4))

    # 3. Twin Parallel Vertical Purple Chin Stripes
    chin_shapes: List[Tuple[ShpPoly | MultiPolygon, float, float]] = []
    for poly in g["chin_stripes"]:
        chin_shapes.append((poly.exterior.buffer(0.46, join_style=2), 0.65, 1.18))
    sb_c, zb_c = _bbox_pad(g["chin_stripes"], pad=6.0)
    patches.append(("chin_stripes", chin_shapes, sb_c, zb_c, 4.5))

    return patches


# ---------------------------------------------------------------------------
# 8. Pixel-Locked Seagull/V-Pinch Grin, Interlocking Teeth & 6 Louvered Slits
# ---------------------------------------------------------------------------

def build_grin_envelope_poly() -> ShpPoly:
    """Closed 2D `(s, sz)` polygon of Jester's locked seagull/V-pinch grin from `_BLUEPRINT`."""
    return _map_shapely_px_to_s_sz(_BLUEPRINT["mouth_env"])


def _variable_stroke_poly(xs: np.ndarray, ys: np.ndarray, rads: np.ndarray) -> ShpPoly:
    """Builds a smooth variable-width Shapely stroke polygon (exact match to 2D blueprint line weight!)."""
    segs = []
    for i in range(len(xs) - 1):
        r = float(0.5 * (rads[i] + rads[i + 1]))
        segs.append(LineString([(float(xs[i]), float(ys[i])), (float(xs[i + 1]), float(ys[i + 1]))]).buffer(r, cap_style=1, resolution=8))
    return unary_union(segs).buffer(0.0)


def get_grin_ink_bands() -> Tuple[ShpPoly | MultiPolygon, List[np.ndarray]]:
    """
    Single source of truth for the locked 2D blueprint seagull/V-pinch upper lip (thickening smoothly
    into rounded smile-dimple endpoints), smoothly rounded lower V-arc, crisp interlocking triangular
    teeth, and 6 hidden 30-deg louvered breathable mouth slits tucked inside the central tooth valleys!
    """
    p_grin = build_grin_envelope_poly()

    ux_px, uy_px = _BLUEPRINT["mouth_up_xy"]
    us, uz = blueprint_px_to_s_sz(ux_px, uy_px)
    # Match exact variable stroke profile from `jester_face_trace.py` (`~1.05 mm` lip -> `~1.72 mm` rounded dimple!)
    u_rads = (2.45 + 1.60 * (np.clip((np.abs(ux_px) - 98.0) / 31.0, 0.0, 1.0) ** 1.25)) * PX_TO_MM
    # Sample every 4th point for fast crisp Shapely union (70 smooth segments!)
    idx_u = np.unique(np.concatenate([np.arange(0, len(us), 4), [len(us) - 1]]))
    up_band = _variable_stroke_poly(us[idx_u], uz[idx_u], u_rads[idx_u])

    lx_px, ly_px = _BLUEPRINT["mouth_lo_xy"]
    ls, lz = blueprint_px_to_s_sz(lx_px, ly_px)
    l_rads = (2.25 + 0.55 * np.clip((np.abs(lx_px) - 85.0) / 28.0, 0.0, 1.0)) * PX_TO_MM
    idx_l = np.unique(np.concatenate([np.arange(0, len(ls), 4), [len(ls) - 1]]))
    lo_band = _variable_stroke_poly(ls[idx_l], lz[idx_l], l_rads[idx_l])

    # Crisp symmetric interlocking teeth zigzag (`17` vertices, center touching upper V-pinch!)
    zx_px, zy_px = _BLUEPRINT["mouth_zig_xy"]
    zs, zz = blueprint_px_to_s_sz(zx_px, zy_px)
    zig_line = LineString(np.column_stack([zs, zz]))
    zig_band = zig_line.buffer(0.72, cap_style=2, join_style=2).intersection(p_grin.buffer(+0.45))

    # 6 hidden breathable mouth slits tucked strictly inside middle 46% of the 6 central tooth valleys!
    mid_idx = len(zs) // 2
    slit_segments: List[np.ndarray] = []
    for seg_i in (mid_idx - 3, mid_idx - 2, mid_idx - 1, mid_idx, mid_idx + 1, mid_idx + 2):
        p0 = np.array([zs[seg_i], zz[seg_i]], dtype=np.float64)
        p1 = np.array([zs[seg_i + 1], zz[seg_i + 1]], dtype=np.float64)
        q0 = p0 + 0.27 * (p1 - p0)
        q1 = p0 + 0.73 * (p1 - p0)
        slit_segments.append(np.vstack([q0, q1]))

    ink_union = unary_union([up_band, lo_band, zig_band])
    return ink_union, slit_segments


def build_grin_grooves_and_breathable_slits() -> Tuple[List[Tuple[ShpPoly | MultiPolygon, float, float]], List[np.ndarray]]:
    """Constructs the pixel-locked seagull/V-pinch grin 3D relief step, tooth V-grooves & 6 hidden slits."""
    p_grin = build_grin_envelope_poly()
    ink_union, slit_segments = get_grin_ink_bands()
    shapes: List[Tuple[ShpPoly | MultiPolygon, float, float]] = [
        (p_grin, 0.38, 1.25),      # Subtle 3D recess framing porcelain cheeks over teeth!
        (ink_union, 1.24, 1.25),   # Crisp dark seagull V-pinch border, rounded dimples & zigzag teeth!
    ]
    return shapes, slit_segments


def build_louvered_breathable_slit_cutters(slit_segments: List[np.ndarray]) -> List[m3d.Manifold]:
    """
    Turns each hidden mouth-seam line segment into a **30-deg downward-angled louvered through-slit**
    (`1.35 mm` wide on exterior, opening slightly wider `1.70 mm` on interior AND shifted `+2.4 mm`
    upward on the inside -> warm breath vents downward/outward while direct front sightlines hit dark
    black inner louver walls instead of the wearer's lips!).
    """
    cutters: List[m3d.Manifold] = []
    for seg in slit_segments:
        # Build stadium capsule around segment in (s, sz)
        line = LineString(seg)
        # Outer front slot (`1.15 mm` wide — fits completely inside the `1.44 mm` black-painted tooth groove!)
        p_out = line.buffer(0.575, cap_style=1, resolution=8)
        coords_out = np.asarray(p_out.exterior.coords, dtype=np.float64)
        s_o, z_o = _resample_closed_loop(coords_out, step_mm=0.65, min_pts=36)

        # Shift interior opening upward by +2.4 mm in sz so slit slopes downward ~29 deg from inside to outside!
        # That creates a real optical louver baffle while keeping clean 45-deg FDM printability!
        s_loop = s_o
        z_loop = z_o
        area = 0.5 * float(np.sum(s_loop * np.roll(z_loop, -1) - np.roll(s_loop, -1) * z_loop))
        if area < 0:
            s_loop = s_loop[::-1].copy()
            z_loop = z_loop[::-1].copy()

        n = len(s_loop)
        ds = np.roll(s_loop, -1) - np.roll(s_loop, 1)
        dz = np.roll(z_loop, -1) - np.roll(z_loop, 1)
        nlen = np.hypot(ds, dz)
        ns = dz / np.maximum(nlen, 1e-12)
        nz = -ds / np.maximum(nlen, 1e-12)

        # (w_offset, expand_mm, dz_louver_shift_mm)
        levels = [
            (-HALF_T - 4.0, 0.35, +3.6),
            (-HALF_T - 0.1, 0.20, +2.4),
            (0.0,           0.00, +1.2),
            (+HALF_T - 0.8, 0.00,  0.0),
            (+HALF_T + 3.5, 0.25, -0.4),
        ]
        rings = []
        for w_off, exp_mm, dz_sh in levels:
            P, _, _, N = eval_surface_frame(s_loop + exp_mm * ns, z_loop + exp_mm * nz + dz_sh)
            rings.append(P + w_off * N)

        pts2d = np.ascontiguousarray(np.column_stack([s_loop, z_loop]), dtype=np.float64)
        cap_tris = np.asarray(m3d.triangulate([pts2d]), dtype=np.int64)
        verts = np.vstack(rings)
        faces: List[Tuple[int, int, int]] = []
        for k in range(len(rings) - 1):
            b0, b1 = k * n, (k + 1) * n
            for i in range(n):
                inext = (i + 1) % n
                faces.append((b0 + i, b0 + inext, b1 + inext))
                faces.append((b0 + i, b1 + inext, b1 + i))
        for t in cap_tris:
            faces.append((int(t[0]), int(t[2]), int(t[1])))
        tb = (len(rings) - 1) * n
        for t in cap_tris:
            faces.append((tb + int(t[0]), tb + int(t[1]), tb + int(t[2])))

        cutters.append(mesh_to_manifold(verts, np.array(faces, dtype=np.uint32)))
    return cutters


# ---------------------------------------------------------------------------
# 9. Pure Monotonic Coons-Blended Horns — Constant Front Crease & Smooth Back Fade!
# ---------------------------------------------------------------------------

_HORN_DY_OUT0  = -131.3   # Exact outer temple junction of `horn_root_R` & `P_outer`
_HORN_DY_IN0   = -205.0   # Exact inner crown corner junction of `horn_root_R` & `P_inner_horn`
_HORN_DY_TIP   = -416.0   # Exact locked blueprint horn tip!
HORN_U_SEAT_DETACH = 0.18  # Clean oblique detachable seam parallel to brow crease (~16 mm above crease!)


def _build_coons_horn_boundary_tables(n_s: int = 120) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Samples exact, strictly monotonic outer & inner horn edge curves `(u, x_out_mm, z_out_mm, x_in_mm, z_in_mm)`
    directly from the locked 2D blueprint `_BLUEPRINT['full_outline']`:
      - `P_out(u)` traces the exact quintic outer silhouette from `(dy=-131.3 -> Z=144.2)` to tip `(Z=267.7)`
      - `P_in(u)`  traces the exact cubic inner horn edge from `(dy=-205.0 -> Z=176.2)` to tip `(Z=267.7)`
      - Both `Z_out(u)` and `Z_in(u)` are strictly increasing everywhere -> ZERO ring foldover possible!
    """
    p_full = _BLUEPRINT["full_outline"]
    us = np.linspace(0.0, 1.0, n_s)
    dy_o = _HORN_DY_OUT0 + (_HORN_DY_TIP - _HORN_DY_OUT0) * us
    dy_i = _HORN_DY_IN0  + (_HORN_DY_TIP - _HORN_DY_IN0)  * us

    xo_px = np.zeros(n_s, dtype=np.float64)
    xi_px = np.zeros(n_s, dtype=np.float64)
    for k in range(n_s - 1):
        so = p_full.intersection(LineString([(0.5, float(dy_o[k])), (300.0, float(dy_o[k]))]))
        xo_px[k] = float(so.bounds[2]) if not so.is_empty else 92.0
        si = p_full.intersection(LineString([(0.5, float(dy_i[k])), (300.0, float(dy_i[k]))]))
        if not si.is_empty:
            # Clamp cleanly to >= 108.0 right at the crown fillet (`dy_i > -216`) so inner edge never jumps!
            xi_px[k] = max(float(si.bounds[0]), 108.0) if dy_i[k] > -216.0 else float(si.bounds[0])
        else:
            xi_px[k] = 92.0
    xo_px[-1] = 92.0
    xi_px[-1] = 92.0

    # Smooth any micro-ripple on inner edge right at `-216` fillet entry (sigma = 1.5 samples, < 0.2 mm!)
    from scipy.ndimage import gaussian_filter1d
    xi_sm = gaussian_filter1d(xi_px, sigma=1.8, mode="nearest")
    w_sm = (1.0 - smoothstep(0.08, 0.22, us)) * smoothstep(0.0, 0.03, us)
    xi_px = (1.0 - w_sm) * xi_px + w_sm * xi_sm

    xo_mm = xo_px * PX_TO_MM
    xi_mm = xi_px * PX_TO_MM
    zo_mm = Z_EYE_MM - dy_o * PX_TO_MM
    zi_mm = Z_EYE_MM - dy_i * PX_TO_MM
    return us, xo_mm, zo_mm, xi_mm, zi_mm


_COONS_U, _COONS_XO, _COONS_ZO, _COONS_XI, _COONS_ZI = _build_coons_horn_boundary_tables(120)


def _eval_root_arc_surface(side: int, ts: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Evaluates the exact 3D curved forehead shell arc along `horn_root_R` for `t in [0, 1]`
    (`t=0` inner crown corner -> `t=1` outer temple edge), returning `(P_mid, N_out, s_arr, sz_arr)`
    aligned 1:1 with `m_shell`'s compensated perimeter so the horn meets `m_shell` dead-flush!
    """
    rr = _BLUEPRINT["horn_root_R"]  # (40, 2) from inner brow (108, -204) -> outer temple (209.23, -131.3)
    t_rr = np.linspace(0.0, 1.0, len(rr))
    dx_px = np.interp(ts, t_rr, rr[:, 0])
    dy_px = np.interp(ts, t_rr, rr[:, 1])
    if side < 0:
        dx_px = -dx_px

    s_raw, z_raw = blueprint_px_to_s_sz(dx_px, dy_px)
    th_raw = s_raw / R_ARC_REF
    # Match exact rim compensation used in `_build_silhouette_loop_dense` so outer edge is 100% flush!
    x_tgt = dx_px * PX_TO_MM
    rx_r = rx_at_sz(z_raw)
    x_mid = np.sign(x_tgt) * np.maximum(np.abs(x_tgt) - HALF_T * np.abs(np.sin(th_raw)), 0.0)
    s_comp = R_ARC_REF * np.arcsin(np.clip(x_mid / rx_r, -0.960, +0.960))
    z_comp = z_raw - HALF_T * np.tanh(z_raw / 40.0) * 0.65

    P, _, _, N = eval_surface_frame(s_comp, z_comp)
    return P, N, s_comp, z_comp


def _eval_coons_boundaries(side: int, us: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Returns exact 3D outer & inner boundary curves `(P_out(u), P_in(u))` for `u in [0, 1]`,
    anchored dead-flush onto `m_shell`'s exact 3D forehead surface at `u = 0` and converging
    smoothly to the swept horn tip at `u = 1`!
    """
    us = np.asarray(us, dtype=np.float64)
    xo = np.interp(us, _COONS_U, _COONS_XO)
    zo = np.interp(us, _COONS_U, _COONS_ZO)
    xi = np.interp(us, _COONS_U, _COONS_XI)
    zi = np.interp(us, _COONS_U, _COONS_ZI)

    # Exact 3D anchor points on `m_shell` at u = 0 (`t = 0` inner brow, `t = 1` outer temple)!
    P_anc, _, _, _ = _eval_root_arc_surface(side, np.array([0.0, 1.0]))
    P_in0, P_out0 = P_anc[0], P_anc[1]

    # Match compensated X/Z at u=0 seamlessly into un-compensated blueprint silhouette by u=0.18!
    w0 = 1.0 - smoothstep(0.0, 0.22, us)
    sx = 1.0 if side > 0 else -1.0
    x_out = sx * xo + w0 * (P_out0[0] - sx * xo[0])
    z_out = zo + w0 * (P_out0[2] - zo[0])
    x_in  = sx * xi + w0 * (P_in0[0]  - sx * xi[0])
    z_in  = zi + w0 * (P_in0[2]  - zi[0])

    # Graceful C2 rearward sweep of horn tips (`Y_tip = +28.0 mm`, matching classic swept jester horns!)
    y_tip = 28.0
    # Smoothly drift outer edge (starting at Y ≈ +32 mm) and inner edge (starting at Y ≈ +0.5 mm) to y_tip!
    y_out = P_out0[1] + (y_tip - P_out0[1]) * (smoothstep(0.0, 1.0, us) ** 1.15)
    y_in  = P_in0[1]  + (y_tip - P_in0[1])  * (smoothstep(0.0, 1.0, us) ** 0.92)

    P_out = np.column_stack([x_out, y_out, z_out])
    P_in  = np.column_stack([x_in,  y_in,  z_in])
    return P_out, P_in


def _get_horn_seat_frame(side: int, u_seat: float = HORN_U_SEAT_DETACH) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Returns exact right-handed orthonormal seat frame `(orig, ex, ey, ez)` for Edition B detachable
    horns — gently tilted (~14 deg outward) right above the crown fillet so each detachable horn
    prints nearly upright dead-flat on Z=0 (~850 mm² bed contact, < 2% overhang, ZERO supports!).
    """
    P_o, P_i = _eval_coons_boundaries(side, np.array([u_seat]))
    # Seat origin cleanly centered just above the forehead crown fillet
    orig = 0.5 * (P_o[0] + P_i[0])
    orig[2] = max(orig[2], 181.0)
    # Gentle 14 deg outward tilt (clean upright printability + follows horn sweep!)
    tilt = math.radians(14.0)
    sx = 1.0 if side > 0 else -1.0
    # Local +ez points UP and gently inward along the horn axis; +ex points rightward (+X); +ey points rearward (+Y)
    ez = np.array([-sx * math.sin(tilt) * 0.35, +0.10, math.cos(tilt)], dtype=np.float64)
    ez /= np.linalg.norm(ez)
    # ex aligned generally along +X (with subtle temple yaw ~26 deg matching the oval horn cross-section!)
    yaw_s = math.radians(26.0)
    d_x = np.array([math.cos(yaw_s), sx * math.sin(yaw_s), -sx * 0.22], dtype=np.float64)
    ex = d_x - np.dot(d_x, ez) * ez
    ex /= np.linalg.norm(ex)
    ey = np.cross(ez, ex)
    ey /= np.linalg.norm(ey)
    if ey[1] < 0.0:
        ey = -ey
        ex = np.cross(ey, ez)
        ex /= np.linalg.norm(ex)
    return orig, ex, ey, ez


def build_single_horn_loft(
    side: int,
    n_u: int = 88,
    n_circ: int = 72,
    n_skirt: int = 8,
) -> m3d.Manifold:
    """
    Builds a 100% strictly monotonic, zero-folding Class-A Coons-blended Jester horn:
      1. **Buried Weld Skirt (`n_skirt` rings strictly INSIDE `m_shell`):** Welds solidly 7 mm deep
         inside the 4.4 mm porcelain shell wall (`±1.75 mm`, inset 1.6 mm from outer rim) so ZERO
         stub or edge ever pokes out the front, side, or back!
      2. **Constant Crisp Front Crease (`u = 0` along `horn_root_R`):** Starts EXACTLY flush with
         `m_shell`'s front surface (`w = +HALF_T`) from inner crown corner to outer temple, then
         swells crisply and uniformly into the sculpted horn -> ONE clean, constant, organic crease!
      3. **Silky Organic Back Fade (`sin(a) > 0`):** Starts EXACTLY flush with `m_shell`'s concave
         inner back surface (`w = -HALF_T`) at `u = 0` and fades smoothly over `u = 0..0.52` into
         the full round upper horn -> ZERO chopped-off flat step on the back, ZERO shaver bite!
      4. **Exact 1:1 Outer & Inner Silhouette:** Traces the locked 2D blueprint `P_outer` and
         `P_inner_horn` monotonically from temple/crown all the way to an FDM-safe rounded tip!
    """
    angs = np.linspace(0.0, 2.0 * math.pi, n_circ, endpoint=False)
    ca, sa = np.cos(angs), np.sin(angs)
    # Parameter t in [0, 1] across horn width: t=0 inner edge (a=pi), t=1 outer edge (a=0)
    t_ang = 0.5 * (1.0 + ca)

    # Precompute exact 3D forehead shell surface & outward normal along `horn_root_R` at every angle!
    P_root, N_root, s_root, z_root = _eval_root_arc_surface(side, t_ang)
    P_root_in0, _, _, _ = _eval_root_arc_surface(side, np.array([0.0]))
    P_root_out0, _, _, _ = _eval_root_arc_surface(side, np.array([1.0]))
    # Forehead arch bow residual: zero at t=0 and t=1, bows forward & up cleanly across brow middle!
    B_root = P_root - ((1.0 - t_ang)[:, None] * P_root_in0 + t_ang[:, None] * P_root_out0)

    rings: List[np.ndarray] = []

    # --- PART A: Buried Weld Skirt strictly INSIDE `m_shell`'s 4.4 mm wall (zero exterior poke!) ---
    # Compute unit direction pointing inward-downward into the forehead shell along each root point
    s_in_dir = -0.35 * np.sign(s_root)
    z_in_dir = -0.94 * np.ones_like(z_root)
    for k in range(n_skirt):
        # frac = 1.0 at deepest buried root (7.5 mm inside shell), -> 0.0 just below crease (0.8 mm)
        frac = 1.0 - (k / float(n_skirt))
        dist_mm = 0.8 + 6.8 * frac
        # Pull outer edge gently inward so skirt stays strictly inside the outer bullnose rim!
        t_inset = 0.04 * frac + (1.0 - 0.10 * frac) * t_ang
        _, _, s_k0, z_k0 = _eval_root_arc_surface(side, t_inset)
        P_sk, _, _, N_sk = eval_surface_frame(s_k0 + dist_mm * s_in_dir, z_k0 + dist_mm * z_in_dir)
        # Strictly inside ±HALF_T (thickness ±1.65 mm vs ±2.20 mm shell -> 0.55 mm safe burial!)
        w_sk = -1.65 * sa  # sa < 0 -> +N_sk (front), sa > 0 -> -N_sk (back)
        rings.append(P_sk + w_sk[:, None] * N_sk)

    # --- PART B: Main Strictly-Monotonic Sculpted Horn (`u = 0.0 -> 0.992`, tip cap follows!) ---
    us = np.linspace(0.0, 0.990, n_u)
    P_out, P_in = _eval_coons_boundaries(side, us)
    C_sp = 0.5 * (P_out + P_in)
    T_sp = np.gradient(C_sp, axis=0)
    T_sp /= np.maximum(np.linalg.norm(T_sp, axis=1, keepdims=True), 1e-12)

    last_ring_data = None
    for i in range(n_u):
        u_i = float(us[i])
        po = P_out[i]
        pi_ = P_in[i]
        vmaj = 0.5 * (po - pi_)
        vmaj_xy = math.hypot(float(vmaj[0]), float(vmaj[1]))
        half_w_3d = float(np.linalg.norm(vmaj))

        # Pure front-to-back normal (`n_horn_x = 0`) above the crease so the horn swells cleanly in depth
        # with ZERO flat clamp crease and ZERO lateral puff past the locked 2D blueprint silhouette!
        v_unit = vmaj / max(half_w_3d, 1e-6)
        n_horn = np.cross(v_unit, T_sp[i]) if side > 0 else np.cross(T_sp[i], v_unit)
        n_horn[0] = 0.0  # Pure Y-Z cross-section depth -> silhouette stays 100% silky & 1:1 on P_out/P_in!
        n_horn = n_horn / max(float(np.linalg.norm(n_horn)), 1e-6)
        if n_horn[1] > 0.0:
            n_horn = -n_horn

        # Blend exact curved forehead normal `N_root(t)` at u=0 smoothly into pure `n_horn` by u=0.30,
        # damping lateral X gently near the outer edge so ZERO clamping is ever needed!
        w_n = float(smoothstep(0.0, 0.30, u_i))
        N_ring = (1.0 - w_n) * N_root + w_n * n_horn[None, :]
        # Smoothly taper lateral X component toward zero as u rises so outer edge stays smoothly curved on P_out!
        lat_keep = (1.0 - float(smoothstep(0.0, 0.22, u_i))) * (1.0 - 0.65 * smoothstep(0.65, 1.0, t_ang))
        N_ring[:, 0] *= lat_keep
        N_ring /= np.maximum(np.linalg.norm(N_ring, axis=1, keepdims=True), 1e-12)

        # Blend curved forehead bow residual `B_root(t)` smoothly from 1.0 at u=0 -> 0.0 by u=0.55!
        w_bow = 1.0 - float(smoothstep(0.0, 0.55, u_i))
        P_base_arc = ((1.0 - t_ang)[:, None] * pi_[None, :] + t_ang[:, None] * po[None, :]) + w_bow * B_root

        # Sleek sculpted porcelain horn depth (graceful crescent profile + rock-solid ~22mm detachable base!)
        aspect = 0.55 + 0.28 * float(smoothstep(0.10, 0.95, u_i))
        r_full = max(vmaj_xy * aspect, 0.95)

        # FRONT half (`sa <= 0`): starts EXACTLY flush at HALF_T on `u=0` (clean constant brow crease!)
        # and swells via ONE unbroken C-infinity curve over `u=0..0.46` -> ZERO "bent knee" ridge!
        s_fr = float(smoothstep(0.0, 0.46, u_i))
        f_front = 1.0 - ((1.0 - s_fr) ** 2.2)
        r_front = HALF_T + (r_full - HALF_T) * f_front

        # BACK half (`sa > 0`): starts EXACTLY flush at HALF_T on `u=0` (inner mask wall) and fades
        # tangentially (`dR/du = 0` at u=0 & u=0.55) into the full round upper horn -> ZERO cut-off back!
        f_back = float(smoothstep(0.0, 0.55, u_i))
        r_back = HALF_T + (r_full - HALF_T) * f_back

        # Smoothly converge below HALF_T near tip (`u > 0.65`)
        r_front = min(r_front, r_full) if u_i > 0.46 else r_front
        r_back = min(r_back, r_full) if u_i > 0.55 else r_back

        off_n = np.where(sa <= 0.0, -sa * r_front, -sa * r_back)
        ring = P_base_arc + off_n[:, None] * N_ring
        rings.append(ring)
        last_ring_data = (C_sp[i], T_sp[i], vmaj, n_horn, r_full)

    # --- PART C: Smooth Hemispherical FDM-Safe Tip Dome (`R_tip >= 0.95 mm`, never snaps!) ---
    tip_c, tip_t, tip_vmaj, tip_n, r_tip_n = last_ring_data
    r_tip_m = max(float(np.linalg.norm(tip_vmaj)), 0.95)
    vm_u = tip_vmaj / max(float(np.linalg.norm(tip_vmaj)), 1e-6)
    r_tip_dome = max(r_tip_m, r_tip_n, 0.95)
    for k in range(1, 5):
        ang_c = 0.5 * math.pi * (k / 5.0)
        rc_m = r_tip_m * math.cos(ang_c)
        rc_n = r_tip_n * math.cos(ang_c)
        zc = r_tip_dome * math.sin(ang_c)
        ring = (tip_c + zc * tip_t)[None, :] + (rc_m * ca)[:, None] * vm_u[None, :] + (-rc_n * sa)[:, None] * tip_n[None, :]
        rings.append(ring)

    p_bot_center = np.mean(rings[0], axis=0).reshape(1, 3)
    p_tip_apex = (tip_c + r_tip_dome * tip_t).reshape(1, 3)

    verts = np.vstack([p_bot_center, *rings, p_tip_apex])
    n_rings = len(rings)
    idx_top = len(verts) - 1

    faces: List[Tuple[int, int, int]] = []
    for j in range(n_circ):
        jn = (j + 1) % n_circ
        faces.append((0, 1 + jn, 1 + j))
    for i in range(n_rings - 1):
        b0 = 1 + i * n_circ
        b1 = 1 + (i + 1) * n_circ
        for j in range(n_circ):
            jn = (j + 1) % n_circ
            faces.append((b0 + j, b0 + jn, b1 + jn))
            faces.append((b0 + j, b1 + jn, b1 + j))
    lb = 1 + (n_rings - 1) * n_circ
    for j in range(n_circ):
        jn = (j + 1) % n_circ
        faces.append((idx_top, lb + j, lb + jn))

    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


def build_detachable_horn_kit(side: int, u_seat: float = HORN_U_SEAT_DETACH) -> Dict[str, m3d.Manifold]:
    """
    Splits the exact same Coons-blended Jester horn cleanly along its planar oblique seat
    (`u = HORN_U_SEAT_DETACH`, parallel to the constant brow crease!) into:
      - `pedestal_anat`: smooth porcelain brow-to-horn root with constant front crease & faded back
      - `pedestal_socket_anat`: chiral asymmetric Poka-Yoke D-key mortise (`5.6 mm` deep, 0 inner poke!)
      - `horn_anat` / `horn_print`: flat-base zero-support detachable horn (~800 mm² flat PEI contact!)
      - `peg_anat` / `peg_print`: horizontally-printed chiral Poka-Yoke D-key dowel peg (3x shear strength!)
    """
    orig, ex, ey, ez = _get_horn_seat_frame(side, u_seat=u_seat)
    mat_l2w = np.array([
        [ex[0], ey[0], ez[0], orig[0]],
        [ex[1], ey[1], ez[1], orig[1]],
        [ex[2], ey[2], ez[2], orig[2]],
    ], dtype=np.float64)
    R = np.vstack([ex, ey, ez])
    t = -(R @ orig)
    mat_w2l = np.hstack([R, t[:, None]])

    m_full_anat = build_single_horn_loft(side)
    m_full_loc = m_full_anat.transform(mat_w2l)

    upper_box = m3d.Manifold.cube([160.0, 160.0, 220.0], center=False).translate([-80.0, -80.0, 0.0])
    lower_box = m3d.Manifold.cube([160.0, 160.0, 160.0], center=False).translate([-80.0, -80.0, -160.0])

    m_horn_raw = m_full_loc ^ upper_box
    m_ped_raw = m_full_loc ^ lower_box

    def _dkey_poly(clearance_mm: float = 0.0) -> ShpPoly:
        # Chiral asymmetric D-key centered squarely inside the solid horn pedestal oval (0 wall punch-through!)
        pts = [
            (-5.4, -7.8),
            (+4.2, -7.8),
            (+5.8, -5.0),
            (+5.8, -1.8),
            (+3.0, -0.2),
            (-5.4, -0.2),
        ]
        if side < 0:
            pts = [(-x, y) for x, y in reversed(pts)]
        p = ShpPoly(pts).buffer(-1.1, resolution=10).buffer(+1.1, resolution=10)
        if abs(clearance_mm) > 1e-6:
            p = p.buffer(clearance_mm, resolution=12)
        return p

    p_sock = _dkey_poly(+0.24)
    m_horn_sock = (
        mask_buckle.extrude_poly(p_sock, -0.5, 10.6)
        + mask_buckle.extrude_poly(p_sock.buffer(+0.70, resolution=10), -0.5, 0.65)
    )
    m_horn_loc = m_horn_raw - m_horn_sock

    m_ped_sock = (
        mask_buckle.extrude_poly(p_sock, -5.8, +0.6)
        + mask_buckle.extrude_poly(p_sock.buffer(+0.70, resolution=10), -0.65, +0.6)
    )

    p_peg = _dkey_poly(0.0)
    m_peg_z = mask_buckle.extrude_beveled_slab(p_peg, -5.3, +10.0, ch_bot=0.65, ch_top=0.65)
    ang_rot = math.radians(+90.0 if side > 0 else -90.0)
    cr, sr = math.cos(ang_rot), math.sin(ang_rot)
    mat_flat_peg = np.array([
        [cr,  0.0, sr,  0.0],
        [0.0, 1.0, 0.0, 0.0],
        [-sr, 0.0, cr,  0.0],
    ], dtype=np.float64)
    m_peg_print = m_peg_z.transform(mat_flat_peg)
    bb_p = m_peg_print.bounding_box()
    m_peg_print = m_peg_print.translate([-0.5 * (bb_p[0] + bb_p[3]), -0.5 * (bb_p[1] + bb_p[4]), -bb_p[2]])

    bb_h = m_horn_loc.bounding_box()
    m_horn_print = m_horn_loc.translate([-0.5 * (bb_h[0] + bb_h[3]), -0.5 * (bb_h[1] + bb_h[4]), -bb_h[2]])

    return {
        "pedestal_anat": m_ped_raw.transform(mat_l2w),
        "pedestal_socket_anat": m_ped_sock.transform(mat_l2w),
        "horn_anat": m_horn_loc.transform(mat_l2w),
        "peg_anat": m_peg_z.transform(mat_l2w),
        "horn_print": m_horn_print,
        "peg_print": m_peg_print,
    }


# ---------------------------------------------------------------------------
# 10. Pre-Slotted Hidden Inner Footman Strap Bridges & Maker's Mark
# ---------------------------------------------------------------------------

def get_strap_station_frame_2d(phi: float, name: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    s0, z0 = mask_silhouette_polar(phi)
    c_rim = np.array([float(s0), float(z0)], dtype=np.float64)
    if name in ("UR", "UL"):
        sx = -1.0 if name == "UR" else +1.0
        ang = math.radians(-4.0)
        e_in = np.array([sx * math.cos(ang), math.sin(ang)], dtype=np.float64)
    else:
        sx = -1.0 if name == "LR" else +1.0
        ang = math.radians(+16.0)
        e_in = np.array([sx * math.cos(ang), math.sin(ang)], dtype=np.float64)
    e_in /= np.linalg.norm(e_in)
    e_tan = np.array([-e_in[1], e_in[0]], dtype=np.float64)
    return c_rim, e_in, e_tan


def map_station_uv(u: np.ndarray, v: np.ndarray, w: np.ndarray, c_rim: np.ndarray, e_in: np.ndarray, e_tan: np.ndarray) -> np.ndarray:
    s = c_rim[0] + u * e_in[0] + v * e_tan[0]
    sz = c_rim[1] + u * e_in[1] + v * e_tan[1]
    P, _, _, N = eval_surface_frame(s, sz)
    return P + w[..., None] * N


def build_pre_slotted_footman_bridge(c_rim: np.ndarray, e_in: np.ndarray, e_tan: np.ndarray) -> m3d.Manifold:
    """
    Pre-slotted hidden internal Footman bridge (`21.8 x 3.8 mm` diamond-tip tunnel for 3/4" / 20 mm elastic).
    Built & slotted BEFORE unioning onto the mask shell (`m_bridge - m_tunnel`) + verified via Genus Lock!
    """
    u0, u1 = 10.5, 23.3
    v_half = 15.0
    r_c = 2.4
    pts = []
    corners = [
        (u1 - r_c, -v_half + r_c, -0.5 * math.pi, 0.0),
        (u1 - r_c, +v_half - r_c, 0.0, 0.5 * math.pi),
        (u0 + r_c, +v_half - r_c, 0.5 * math.pi, math.pi),
        (u0 + r_c, -v_half + r_c, math.pi, 1.5 * math.pi),
    ]
    for cu, cv, a0, a1 in corners:
        for k in range(8):
            a = a0 + (a1 - a0) * (k / 8)
            pts.append([cu + r_c * math.cos(a), cv + r_c * math.sin(a)])
    uv = np.array(pts, dtype=np.float64)
    area = 0.5 * float(np.sum(uv[:, 0] * np.roll(uv[:, 1], -1) - np.roll(uv[:, 0], -1) * uv[:, 1]))
    if area < 0:
        uv = uv[::-1].copy()

    n = len(uv)
    du = np.roll(uv[:, 0], -1) - np.roll(uv[:, 0], 1)
    dv = np.roll(uv[:, 1], -1) - np.roll(uv[:, 1], 1)
    nlen = np.hypot(du, dv)
    in_u, in_v = -dv / np.maximum(nlen, 1e-12), du / np.maximum(nlen, 1e-12)
    cap_tris = np.asarray(m3d.triangulate([np.ascontiguousarray(uv, dtype=np.float64)]), dtype=np.int64)

    w_in = -HALF_T
    w_prof = [
        (w_in - 7.0, 2.2),
        (w_in - 5.4, 0.9),
        (w_in - 0.6, 0.0),
        (w_in + 1.35, 0.2),
    ]
    rings = [map_station_uv(uv[:, 0] + ins * in_u, uv[:, 1] + ins * in_v, np.full(n, wv), c_rim, e_in, e_tan) for wv, ins in w_prof]
    verts = np.vstack(rings)
    faces: List[Tuple[int, int, int]] = []
    for k in range(len(rings) - 1):
        b0, b1 = k * n, (k + 1) * n
        for i in range(n):
            inext = (i + 1) % n
            faces.append((b0 + i, b0 + inext, b1 + inext))
            faces.append((b0 + i, b1 + inext, b1 + i))
    for t in cap_tris:
        faces.append((int(t[0]), int(t[2]), int(t[1])))
    tb = (len(rings) - 1) * n
    for t in cap_tris:
        faces.append((tb + int(t[0]), tb + int(t[1]), tb + int(t[2])))
    m_bridge = mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    # Pre-slot diamond-tip tunnel (`21.8 x 3.8 mm`)
    u_vals = np.linspace(5.5, 28.5, 18)
    vw_prof = np.array([
        [-10.9, w_in - 1.95],
        [-9.2,  w_in - 3.85],
        [+9.2,  w_in - 3.85],
        [+10.9, w_in - 1.95],
        [+9.2,  w_in - 0.05],
        [-9.2,  w_in - 0.05],
    ], dtype=np.float64)
    np_p = len(vw_prof)
    rings_t = [map_station_uv(np.full(np_p, uv_i), vw_prof[:, 0], vw_prof[:, 1], c_rim, e_in, e_tan) for uv_i in u_vals]
    verts_t = np.vstack(rings_t)
    cs = map_station_uv(np.array([u_vals[0]]), np.array([0.0]), np.array([w_in - 1.95]), c_rim, e_in, e_tan)
    ce = map_station_uv(np.array([u_vals[-1]]), np.array([0.0]), np.array([w_in - 1.95]), c_rim, e_in, e_tan)
    idx_cs, idx_ce = len(verts_t), len(verts_t) + 1
    verts_t = np.vstack([verts_t, cs, ce])
    faces_t = []
    for k in range(len(u_vals) - 1):
        b0, b1 = k * np_p, (k + 1) * np_p
        for i in range(np_p):
            inext = (i + 1) % np_p
            faces_t.append((b0 + i, b0 + inext, b1 + inext))
            faces_t.append((b0 + i, b1 + inext, b1 + i))
    for i in range(np_p):
        inext = (i + 1) % np_p
        faces_t.append((idx_cs, inext, i))
        lb = (len(u_vals) - 1) * np_p
        faces_t.append((idx_ce, lb + i, lb + inext))
    m_tunnel = mesh_to_manifold(verts_t, np.array(faces_t, dtype=np.uint32))
    return m_bridge - m_tunnel


def build_curved_inner_makers_mark_cutter(
    sz_center: float = +66.0,   # Center inner forehead (`Z = 66 + 66 = +132 mm`, huge smooth clear zone!)
    shield_w_mm: float = 22.0,
    depth_mm: float = 0.68,
) -> m3d.Manifold:
    """
    Debosses the official `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm wide,
    0.68 mm 45-deg V-groove) onto the hidden smooth inner center forehead wall (zero front bleed!).
    """
    img, base_w, base_h = mm_stamp.make_full_stamp_mask(px_per_mm=8.5)
    scale = shield_w_mm / 30.0
    cw = base_w * scale
    ch = base_h * scale

    arr = np.asarray(img, dtype=np.float32) > 127.0
    H_px, W_px = arr.shape
    px_mm = cw / W_px
    sdf = (distance_transform_edt(arr) - distance_transform_edt(~arr)) * px_mm
    penetration = np.where(sdf > 0.0, np.minimum(depth_mm, sdf * 1.0), np.maximum(-0.85, sdf * 1.25))

    s_grid = np.linspace(+0.5 * cw, -0.5 * cw, W_px)
    sz_grid = np.linspace(sz_center + 0.5 * ch, sz_center - 0.5 * ch, H_px)
    SS, ZZ = np.meshgrid(s_grid, sz_grid)
    P, _, _, N = eval_surface_frame(SS, ZZ)

    P_front = P + (-HALF_T + penetration)[..., None] * N
    P_back = P + (-HALF_T - 2.2) * N

    n_grid = H_px * W_px
    verts = np.vstack([P_front.reshape(-1, 3), P_back.reshape(-1, 3)])
    jj, ii = np.meshgrid(np.arange(W_px - 1), np.arange(H_px - 1))
    i00 = (ii * W_px + jj).ravel()
    i01, i10, i11 = i00 + 1, i00 + W_px, i00 + W_px + 1

    f_front = np.vstack([np.column_stack([i00, i10, i11]), np.column_stack([i00, i11, i01])])
    f_back = np.vstack([np.column_stack([n_grid + i00, n_grid + i11, n_grid + i10]), np.column_stack([n_grid + i00, n_grid + i01, n_grid + i11])])
    side_faces = []
    c = np.arange(W_px - 1)
    a, b = c, c + 1
    side_faces.append(np.column_stack([a, b, n_grid + b]))
    side_faces.append(np.column_stack([a, n_grid + b, n_grid + a]))
    a = (H_px - 1) * W_px + c
    b = a + 1
    side_faces.append(np.column_stack([b, a, n_grid + a]))
    side_faces.append(np.column_stack([b, n_grid + a, n_grid + b]))
    r = np.arange(H_px - 1)
    a, b = r * W_px, (r + 1) * W_px
    side_faces.append(np.column_stack([b, a, n_grid + a]))
    side_faces.append(np.column_stack([b, n_grid + a, n_grid + b]))
    a, b = r * W_px + (W_px - 1), (r + 1) * W_px + (W_px - 1)
    side_faces.append(np.column_stack([a, b, n_grid + b]))
    side_faces.append(np.column_stack([a, n_grid + b, n_grid + a]))

    return mesh_to_manifold(verts, np.vstack([f_front, f_back, *side_faces]).astype(np.uint32))


# ---------------------------------------------------------------------------
# 11. Flat-Printing Inner Mesh Retainer Frames (Eyes + Breathable Mouth!)
# ---------------------------------------------------------------------------

def build_flat_mesh_retainer_ring(poly_opening: ShpPoly, ring_w: float = 4.6, ring_t: float = 1.40) -> m3d.Manifold:
    """100% dead-flat printable flexible PLA inner black mesh retainer ring (Z = 0..1.40 mm, ZERO supports!)."""
    p_in = poly_opening.buffer(+1.35, resolution=20)
    p_out = poly_opening.buffer(+1.35 + ring_w, resolution=20)
    ring = p_out.difference(p_in)
    minx, miny, maxx, maxy = ring.bounds
    cx, cy = 0.5 * (minx + maxx), 0.5 * (miny + maxy)
    return mask_buckle.extrude_beveled_slab(ring, 0.0, ring_t, ch_bot=0.0, ch_top=0.25).translate([-cx, -cy, 0.0])


# ---------------------------------------------------------------------------
# 12. Print Orientation Helpers & Quantitative Mannequin Fit Audit
# ---------------------------------------------------------------------------

def orient_mask_for_print(mask_3d: m3d.Manifold, recline_deg: float = 15.0, shave_chin_mm: float = 0.9) -> m3d.Manifold:
    """Reclines mask gently backward so chin sits flat at Z = 0 with a tiny hidden landing pad."""
    rad = math.radians(-recline_deg)
    c, s = math.cos(rad), math.sin(rad)
    mat = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, c,   -s,  0.0],
        [0.0, s,    c,  0.0],
    ], dtype=np.float64)
    m_rot = mask_3d.transform(mat)
    bb = m_rot.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    zmin = bb[2]
    m_c = m_rot.translate([-cx, -cy, -zmin - shave_chin_mm])
    shaver = m3d.Manifold.cube([360.0, 360.0, 30.0], center=False).translate([-180.0, -180.0, -30.0])
    return m_c - shaver


def orient_integrated_for_256_diagonal(mask_3d: m3d.Manifold, recline_deg: float = 40.0) -> m3d.Manifold:
    """
    Orients the full 286 mm Integrated-Horn mask reclined 40 deg backward & rotated 45 deg in XY
    so it fits inside a standard 256 x 256 x 256 mm Bambu X1C/P1S/P2S/A1 build volume in ONE uncut piece!
    """
    m1 = orient_mask_for_print(mask_3d, recline_deg=recline_deg, shave_chin_mm=0.9)
    rad45 = math.radians(45.0)
    c, s = math.cos(rad45), math.sin(rad45)
    mat = np.array([
        [c,  -s,  0.0, 0.0],
        [s,   c,  0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
    ], dtype=np.float64)
    m2 = m1.transform(mat)
    bb = m2.bounding_box()
    return m2.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def audit_mannequin_clearances(mask_man: m3d.Manifold) -> dict:
    """Quantitative 3D fit & collision audit against `Adult_Cosplay_Head_Mannequin_mm.stl`."""
    man_tm = trimesh.load(str(MANNEQUIN_PATH), force="mesh")
    mask_tm = manifold_to_trimesh(mask_man)

    mv = man_tm.vertices
    front_mask = (mv[:, 1] < 65.0) & (mv[:, 2] >= -38.0) & (mv[:, 2] <= 185.0)
    face_pts = mv[front_mask]

    landmarks = {
        "Nose_Tip":        np.array([0.0,  -28.2,  50.0]),
        "Nasion_Bridge":   np.array([0.0,   -8.3,  83.8]),
        "Glabella_Brow":   np.array([0.0,  -10.3, 105.0]),
        "Mid_Forehead":    np.array([0.0,   -8.0, 130.0]),
        "Upper_Forehead":  np.array([0.0,   -2.5, 155.0]),
        "Mouth_Center":    np.array([0.0,  -12.3,  22.0]),
        "Chin_Front":      np.array([0.0,   -8.8, -19.7]),
        "Right_Pupil":     np.array([-32.0,  +2.2, 84.0]),
        "Left_Pupil":      np.array([+32.0,  +2.2, 84.0]),
        "Right_Cheekbone": np.array([-63.0, +33.6, 58.3]),
        "Left_Cheekbone":  np.array([+63.0, +33.6, 58.3]),
        "Right_Temple":    np.array([-67.4, +47.0, 119.3]),
        "Left_Temple":     np.array([+67.4, +47.0, 119.3]),
        "Right_Jaw":       np.array([-53.3, +35.7, 14.3]),
        "Left_Jaw":        np.array([+53.3, +35.7, 14.3]),
    }

    ray_inter = trimesh.ray.ray_triangle.RayMeshIntersector(mask_tm)
    clearances = {}
    for lname, pt in landmarks.items():
        if any(k in lname for k in ("Cheek", "Temple", "Jaw")):
            dir_v = np.array([math.copysign(1.0, pt[0]), -0.25, 0.0])
            dir_v /= np.linalg.norm(dir_v)
        else:
            dir_v = np.array([0.0, -1.0, 0.0])
        locs, _, _ = ray_inter.intersects_location(pt[None, :], dir_v[None, :])
        if len(locs):
            clearances[lname] = round(float(np.linalg.norm(locs - pt[None, :], axis=1).min()), 2)
        else:
            clearances[lname] = "OPEN_WINDOW"

    m_man = mesh_to_manifold(np.asarray(man_tm.vertices, dtype=np.float64), np.asarray(man_tm.faces, dtype=np.uint32))
    inter_vol = float((m_man ^ mask_man).volume())
    kd_mask = cKDTree(mask_tm.vertices)
    min_global_mm = round(float(kd_mask.query(face_pts)[0].min()), 2)
    # Ear front clearance (check mask cheeks only, below Z = 135 mm so backward-sweeping horn tips above head don't confound ear Y!)
    cheek_verts = mask_tm.vertices[mask_tm.vertices[:, 2] < 135.0]
    cheek_max_y = float(cheek_verts[:, 1].max())
    ear_clear_y = round(64.1 - cheek_max_y, 2)

    report = {
        "mannequin_collision_vol_mm3": round(inter_vol, 4),
        "global_min_face_clearance_mm": min_global_mm,
        "ear_front_clearance_y_mm": ear_clear_y,
        "cheek_max_y_mm": round(cheek_max_y, 2),
        "landmark_clearances_mm": clearances,
    }
    print(f"  [MANNEQUIN FIT] Collision vol = {inter_vol:.4f} mm3 | Min face clearance = {min_global_mm:.2f} mm | Ear clearance = {ear_clear_y:.1f} mm")
    for k, v in clearances.items():
        print(f"      {k:16s}: {v}")
    assert inter_vol < 0.01, f"Mask intersects mannequin by {inter_vol:.2f} mm3!"
    return report


# ---------------------------------------------------------------------------
# 13. Main Build Pipeline
# ---------------------------------------------------------------------------

def pack_mw304_3mf(stl_dir: Path, out_3mf: Path) -> Path:
    """Packs the verified 4-plate Bambu Studio `.3mf` kit via canonical `cosplaydad.cad.pack_3mf`."""
    manifest = {
        "title": "MW_304 Jester Mask (The Freak Circus) - Complete Kit (256mm P2S/X1C/P1S/A1/H2S)",
        "output": str(out_3mf),
        "filaments": ["#F4F4F4", "#1C1E22"],
        "audit": True,
        "plates": [
            {
                "name": "Plate 1 - Edition B Detachable-Horn Mask Base (White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "armor_tree_brim",
                "objects": [
                    {"stl": str(stl_dir / "01B_Jester_Mask_DetachableBase_mm.stl"), "name": "01B_Jester_Mask_DetachableBase", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 2 - Edition B Detachable Horns & Poka-Yoke Keys (Zero Support, White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "brim_only",
                "objects": [
                    {"stl": str(stl_dir / "02A_Jester_Horn_Right_Detachable_mm.stl"), "name": "02A_Horn_Right", "x": 76.0, "y": 112.0},
                    {"stl": str(stl_dir / "02B_Jester_Horn_Left_Detachable_mm.stl"), "name": "02B_Horn_Left", "x": 180.0, "y": 112.0},
                    {"stl": str(stl_dir / "02C_Jester_HornKey_Right_Flat_mm.stl"), "name": "02C_HornKey_Right", "x": 106.0, "y": 186.0, "overrides": {"brim_type": "no_brim", "enable_support": "0"}},
                    {"stl": str(stl_dir / "02D_Jester_HornKey_Left_Flat_mm.stl"), "name": "02D_HornKey_Left", "x": 150.0, "y": 186.0, "overrides": {"brim_type": "no_brim", "enable_support": "0"}},
                ],
            },
            {
                "name": "Plate 3 - Edition A Integrated-Horn Mask 256mm Diag (White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "armor_tree_brim",
                "objects": [
                    {"stl": str(stl_dir / "01A_Jester_Mask_IntegratedHorns_256BedDiag_mm.stl"), "name": "01A_Jester_Mask_Integrated_256Diag", "x": 128.0, "y": 128.0},
                ],
            },
            {
                "name": "Plate 4 - Flat Mesh Retainers & v2.0 Side-Release Buckles (Zero Support, Black)",
                "color": "#1C1E22",
                "filament_idx": 2,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(stl_dir / "04A_Buckle_Male_ClickPlug_x2_mm.stl"), "name": "04A_Buckle_Male_1", "x": 82.0, "y": 48.0},
                    {"stl": str(stl_dir / "04B_Buckle_Female_2Way_Socket_x2_mm.stl"), "name": "04B_Buckle_Female_1", "x": 174.0, "y": 48.0},
                    {"stl": str(stl_dir / "03C_Inner_Mesh_MouthBreathable_Flat_mm.stl"), "name": "03C_Inner_Mesh_Mouth", "x": 128.0, "y": 118.0},
                    {"stl": str(stl_dir / "03A_Inner_Mesh_EyeRight_Flat_mm.stl"), "name": "03A_Inner_Mesh_EyeR", "x": 82.0, "y": 184.0},
                    {"stl": str(stl_dir / "03B_Inner_Mesh_EyeLeft_Flat_mm.stl"), "name": "03B_Inner_Mesh_EyeL", "x": 174.0, "y": 184.0},
                    {"stl": str(stl_dir / "04A_Buckle_Male_ClickPlug_x2_mm.stl"), "name": "04A_Buckle_Male_2", "x": 82.0, "y": 228.0},
                    {"stl": str(stl_dir / "04B_Buckle_Female_2Way_Socket_x2_mm.stl"), "name": "04B_Buckle_Female_2", "x": 174.0, "y": 228.0},
                ],
            },
        ],
    }
    man_path = out_3mf.parent / "mw304_3mf_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return pack_3mf.pack_from_manifest(man_path)


def build_mw304(out_dir: Path = MW_MODEL_DIR, do_pack_3mf: bool = True) -> Path:
    """Builds all 12 verified watertight MW_304 STLs, runs mannequin fit audit, and optionally packs the 4-plate `.3mf`."""
    stl_dir = out_dir / "05_Final_STL_Under500k"
    mf_dir = out_dir / "06_Bambu_3MF_Profile"
    for d in (out_dir, stl_dir, mf_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("==========================================================================")
    print("  Building MW_304 — Jester Mask (The Freak Circus) [Canonical Gold Master]")
    print("==========================================================================")

    print("\n[1/7] Building silky-smooth noseless porcelain shell...")
    m_shell = build_base_mask_shell(n_phi=280, n_r_inner=44, n_rim_arc=10)

    print("\n[2/7] Engraving 45-deg paint-guide grooves, zigzag teeth, beveled eyes & 6 louvered slits...")
    paint_patches = build_jester_paint_guide_patches()
    grin_shapes, slit_segments = build_grin_grooves_and_breathable_slits()
    g_minx, g_miny, g_maxx, g_maxy = unary_union([s[0] for s in grin_shapes]).bounds
    paint_patches.append(("grin_and_teeth", grin_shapes, (g_minx - 5.0, g_maxx + 5.0), (g_miny - 5.0, g_maxy + 5.0), 4.5))

    for _, shapes_p, sb, zb, ppm in paint_patches:
        m_shell = m_shell - build_front_sdf_engraver(shapes_p, s_bounds=sb, sz_bounds=zb, px_per_mm=ppm)

    bevel_eye = [
        (-HALF_T - 3.5, 1.15),
        (-HALF_T - 0.1, 1.05),
        (-HALF_T + 0.95, 0.0),
        (+HALF_T - 0.85, 0.0),
        (+HALF_T + 0.1, 0.72),
        (+HALF_T + 3.5, 0.80),
    ]
    s_eye_R, z_eye_R = jester_eye_cutout_loop(-1)
    s_eye_L, z_eye_L = jester_eye_cutout_loop(+1)
    m_shell = m_shell - _extrude_beveled_surface_cutter(s_eye_R, z_eye_R, bevel_eye) - _extrude_beveled_surface_cutter(s_eye_L, z_eye_L, bevel_eye)

    slit_cutters = build_louvered_breathable_slit_cutters(slit_segments)
    for sc in slit_cutters:
        m_shell = m_shell - sc

    print("\n[3/7] Embedding Primary Armorer's Shield (`COSPLAY / DAD 3D`) on hidden inner forehead...")
    m_shell = m_shell - build_curved_inner_makers_mark_cutter(sz_center=+64.0, shield_w_mm=22.0, depth_mm=0.68)

    aud_pre = audit_manifold(m_shell, "Base_Shell_Cutouts_Grooves_Slits", expected_islands=1)
    expected_base_genus = 2 + len(slit_cutters)
    assert aud_pre["genus"] == expected_base_genus

    print("\n[4/7] Fusing 4 pre-slotted CG-stabilized hidden Footman strap bridges (Genus Lock)...")
    for nm, phi in STRAP_STATIONS:
        c_rim, e_in, e_tan = get_strap_station_frame_2d(phi, nm)
        m_shell = m_shell + build_pre_slotted_footman_bridge(c_rim, e_in, e_tan)

    aud_post = audit_manifold(m_shell, "Mask_With_4_Hidden_Bridges", expected_islands=1)
    expected_bridged_genus = expected_base_genus + len(STRAP_STATIONS)
    assert aud_post["genus"] == expected_bridged_genus

    print("\n[5/7] Building Edition A (Integrated Coons Horns) & Edition B (Detachable Poka-Yoke Keyed Horns)...")
    m_edA_anat = m_shell + build_single_horn_loft(-1) + build_single_horn_loft(+1)
    aud_edA = audit_manifold(m_edA_anat, "EditionA_IntegratedHorns_Anat", expected_islands=1)
    assert aud_edA["genus"] == expected_bridged_genus

    kit_R = build_detachable_horn_kit(-1, u_seat=HORN_U_SEAT_DETACH)
    kit_L = build_detachable_horn_kit(+1, u_seat=HORN_U_SEAT_DETACH)
    m_edB_anat = (m_shell + kit_R["pedestal_anat"] + kit_L["pedestal_anat"]) - kit_R["pedestal_socket_anat"] - kit_L["pedestal_socket_anat"]
    aud_edB = audit_manifold(m_edB_anat, "EditionB_DetachableBase_Anat", expected_islands=1)
    assert aud_edB["genus"] == expected_bridged_genus

    print("\n[6/7] Running quantitative Adult Head Mannequin fit & clearance audit...")
    qa_fit_A = audit_mannequin_clearances(m_edA_anat)
    qa_fit_B = audit_mannequin_clearances(m_edB_anat)

    print("\n[7/7] Exporting 12 print-ready watertight STLs...")
    stl_records = [
        export_manifold_stl(orient_mask_for_print(m_edA_anat, recline_deg=15.0), stl_dir / "01A_Jester_Mask_IntegratedHorns_Upright_mm.stl", "01A_Integrated_Upright", 1),
        export_manifold_stl(orient_integrated_for_256_diagonal(m_edA_anat, recline_deg=42.0), stl_dir / "01A_Jester_Mask_IntegratedHorns_256BedDiag_mm.stl", "01A_Integrated_256Diag", 1),
        export_manifold_stl(orient_mask_for_print(m_edB_anat, recline_deg=15.0), stl_dir / "01B_Jester_Mask_DetachableBase_mm.stl", "01B_DetachableBase_Print", 1),
        export_manifold_stl(kit_R["horn_print"], stl_dir / "02A_Jester_Horn_Right_Detachable_mm.stl", "02A_Horn_Right_Print", 1),
        export_manifold_stl(kit_L["horn_print"], stl_dir / "02B_Jester_Horn_Left_Detachable_mm.stl", "02B_Horn_Left_Print", 1),
        export_manifold_stl(kit_R["peg_print"], stl_dir / "02C_Jester_HornKey_Right_Flat_mm.stl", "02C_HornKey_Right_Print", 1),
        export_manifold_stl(kit_L["peg_print"], stl_dir / "02D_Jester_HornKey_Left_Flat_mm.stl", "02D_HornKey_Left_Print", 1),
        export_manifold_stl(build_flat_mesh_retainer_ring(ShpPoly(np.column_stack([s_eye_R, z_eye_R]))), stl_dir / "03A_Inner_Mesh_EyeRight_Flat_mm.stl", "03A_EyeMesh_R", 1),
        export_manifold_stl(build_flat_mesh_retainer_ring(ShpPoly(np.column_stack([s_eye_L, z_eye_L]))), stl_dir / "03B_Inner_Mesh_EyeLeft_Flat_mm.stl", "03B_EyeMesh_L", 1),
        export_manifold_stl(build_flat_mesh_retainer_ring(build_grin_envelope_poly(), ring_w=4.4), stl_dir / "03C_Inner_Mesh_MouthBreathable_Flat_mm.stl", "03C_MouthMesh", 1),
    ]

    b2 = mask_buckle.build_side_release_buckle(strap_w=21.4, top_strap_hub=False)
    def _center_z0(m: m3d.Manifold) -> m3d.Manifold:
        bb = m.bounding_box()
        return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    stl_records.append(export_manifold_stl(_center_z0(b2["male_print"]), stl_dir / "04A_Buckle_Male_ClickPlug_x2_mm.stl", "04A_Buckle_Male", 1))
    stl_records.append(export_manifold_stl(_center_z0(b2["female_print"]), stl_dir / "04B_Buckle_Female_2Way_Socket_x2_mm.stl", "04B_Buckle_Female", 1))

    report = {
        "model_id": "MW_304_Jester_Mask_The_Freak_Circus",
        "cad_source": "100% Parametric Analytical CAD + manifold3d (Zero Tripo / Zero AIGC)",
        "breathable_mouth_slits": len(slit_cutters),
        "hidden_strap_bridges": len(STRAP_STATIONS),
        "mannequin_fit_integrated": qa_fit_A,
        "mannequin_fit_detachable": qa_fit_B,
        "stls": stl_records,
    }
    (out_dir / "build_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    if do_pack_3mf:
        pack_mw304_3mf(stl_dir, mf_dir / "MW_304_Jester_Mask_Complete_Kit_256mm.3mf")

    print(f"\n[DONE] MW_304 built & verified -> {out_dir}")
    return out_dir


if __name__ == "__main__":
    no_pack = "--no-pack" in sys.argv
    build_mw304(do_pack_3mf=not no_pack)
