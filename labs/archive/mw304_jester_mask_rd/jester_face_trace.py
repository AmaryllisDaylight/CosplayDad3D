#!/usr/bin/env python3
"""
Unified Pixel-Locked Vector Trace of Complete Jester Mask + Horns (`jester_face_trace.py`)
==========================================================================================
Single source of truth tracing EVERY element of Jester (*The Freak Circus*) directly off
the de-rotated original character art (`Roll = +9.15 deg`, leveled to `0.0 deg`) in ONE
unified symmetric coordinate system `(dx, dy)` centered at the eye midpoint `(0, 0)`:

  1. Complete Outer Mask Silhouette (compact arched forehead crown, high cheekbones, sharp V-chin)
  2. Symmetric Sleek Crescent White Horns (rising organically from outer upper temples, curving
     gracefully upward & inward to crisp tips — exact match to main portrait + dead-front art!)
  3. Symmetric Full Open Winged Cat-Eye Cutouts (backed with black cosplay mesh — zero inner rim!)
  4. Asymmetric Purple Markings:
       - Viewer's LEFT cheek (`dx < 0`): 4-point concave vertical purple diamond
       - Viewer's RIGHT eye (`dx > 0`): tall upper purple peak + twin deeply-notched "W" peaks
       - Chin: twin parallel vertical purple chin stripes aligned under the teeth valleys
  5. Symmetric Seagull/V-Pinch Mouth, Softly Rounded Lower V-Arc, Rounded Smile-Dimple Corners &
     Interlocking Triangular Teeth
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from shapely.geometry import LineString, Polygon as ShpPoly
from shapely.ops import unary_union


REF_EYE_DIST_PX = 213.0
REF_FACE_WIDTH_PX = 386.0
# Origin in 540x680 `full_head_untilt_raw.png`: (dx=0 @ x=270, dy=0 @ y=380)
FULL_RAW_OX = 270.0
FULL_RAW_OY = 380.0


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


def render_full_mask_trace_sheets(out_dir: Path) -> Tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = get_traced_full_mask_px()

    # ------------------------------------------------------------------
    # Sheet 1: Complete Standalone Mask + Horns Blueprint on PURE WHITE!
    # ------------------------------------------------------------------
    W, H = 1100, 1520
    S = 2
    # Map dx in [-240..+240], dy in [-455..+300] (span = 755 px tall)
    sc = 1.84
    ox = W * 0.5
    oy = 910.0  # dy = 0 sits at y = 910 -> dy=-424 at y=130, dy=+268 at y=1403!

    def to_w(x, y):
        return (ox + x * sc, oy + y * sc)

    im_big = Image.new("RGB", (W * S, H * S), (255, 255, 255))
    dr = ImageDraw.Draw(im_big)

    def fill_poly(geom, rgb, outline=None, outline_w=0):
        if geom.is_empty:
            return
        polys = [geom] if isinstance(geom, ShpPoly) else list(geom.geoms)
        for p in polys:
            if p.is_empty:
                continue
            pts = [(to_w(x, y)[0] * S, to_w(x, y)[1] * S) for x, y in p.exterior.coords]
            dr.polygon(pts, fill=rgb)
            if outline is not None and outline_w > 0:
                dr.line(pts + [pts[0]], fill=outline, width=outline_w, joint="curve")

    def stroke_var(xs, ys, rad_fn, rgb=(15, 14, 20)):
        for i in range(len(xs) - 1):
            p0 = (to_w(xs[i], ys[i])[0] * S, to_w(xs[i], ys[i])[1] * S)
            p1 = (to_w(xs[i + 1], ys[i + 1])[0] * S, to_w(xs[i + 1], ys[i + 1])[1] * S)
            r = rad_fn(0.5 * (abs(xs[i]) + abs(xs[i + 1]))) * S
            dr.line([p0, p1], fill=rgb, width=int(round(r * 2)))
            dr.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=rgb)
        p0 = (to_w(xs[0], ys[0])[0] * S, to_w(xs[0], ys[0])[1] * S)
        r0 = rad_fn(abs(xs[0])) * S
        dr.ellipse([p0[0] - r0, p0[1] - r0, p0[0] + r0, p0[1] + r0], fill=rgb)

    PURPLE = (128, 30, 180)
    BLACK = (16, 15, 22)
    SHELL_FILL = (247, 247, 251)
    OUTLINE_DARK = (32, 30, 42)
    CREASE_GREY = (155, 152, 168)

    # 1. Outer Mask + Horns Silhouette (crisp ink outline on subtle cool-white mask fill!)
    fill_poly(tr["full_outline"], SHELL_FILL, outline=OUTLINE_DARK, outline_w=7)

    # Subtle horn root collar contour lines (shows where horns emerge from brow!)
    for r_xy in (tr["horn_root_L"], tr["horn_root_R"]):
        rpts = [(to_w(x, y)[0] * S, to_w(x, y)[1] * S) for x, y in r_xy]
        dr.line(rpts, fill=CREASE_GREY, width=4, joint="curve")

    # 2. Purple Markings
    for g in (tr["diamond"], tr["upper_peak"], tr["lower_w"], *tr["chin_stripes"]):
        fill_poly(g, PURPLE)

    # 3. Full Open Winged Cat-Eye Cutouts
    fill_poly(tr["eye_L"], BLACK)
    fill_poly(tr["eye_R"], BLACK)

    # 4. Mouth & Teeth
    zx, zy = tr["mouth_zig_xy"]
    zpts = [(to_w(x, y)[0] * S, to_w(x, y)[1] * S) for x, y in zip(zx, zy)]
    dr.line(zpts, fill=BLACK, width=int(round(2.7 * S)), joint="curve")

    lx, ly = tr["mouth_lo_xy"]
    stroke_var(lx, ly, lambda ax: 2.3 + 0.6 * np.clip((ax - 85.0) / 28.0, 0.0, 1.0), BLACK)
    ux, uy = tr["mouth_up_xy"]
    stroke_var(ux, uy, lambda ax: 2.6 + 1.8 * (np.clip((ax - 98.0) / 31.0, 0.0, 1.0) ** 1.25), BLACK)

    white_path = out_dir / "jester_full_mask_trace_white.png"
    im_white = im_big.resize((W, H), Image.Resampling.LANCZOS)
    im_white.save(white_path)

    # ------------------------------------------------------------------
    # Sheet 2: 3-Panel Pixel-Lock Verification Overlay Over Full De-Rotated Head + Horns!
    # ------------------------------------------------------------------
    # Build extended full-head de-rotated canvas including up to dy = -430 so horn tips never clip!
    im_ref = Image.open(r"G:\My Drive\!cosplaydad3d\05_Concept_Vault_And_Lookbooks\AutoLab_Jester_Mask\concepts\ref_01_original_jester.jpg").convert("RGB")
    arr = np.asarray(im_ref)
    Hr, Wr = arr.shape[:2]
    sub = arr[int(Hr * 0.07):int(Hr * 0.54), int(Wr * 0.05):int(Wr * 0.95)]
    sh, sw = sub.shape[:2]
    Rr, Gr, Br = sub[:, :, 0].astype(float), sub[:, :, 1].astype(float), sub[:, :, 2].astype(float)
    mag = (Rr > 160) & (Br > 150) & (Gr < 80)
    mag[:int(sh * 0.40), :] = False
    mag[int(sh * 0.72):, :] = False
    nl, _, st, ce = cv2.connectedComponentsWithStats(mag.astype(np.uint8))
    eyes_d = [(ce[i][0], ce[i][1], st[i, cv2.CC_STAT_AREA]) for i in range(1, nl) if st[i, cv2.CC_STAT_AREA] > 25]
    el = max([e for e in eyes_d if e[0] < sw * 0.5], key=lambda e: e[2])
    er = max([e for e in eyes_d if e[0] > sw * 0.5], key=lambda e: e[2])
    ang = math.degrees(math.atan2(er[1] - el[1], er[0] - el[0]))
    cx, cy = 0.5 * (el[0] + er[0]), 0.5 * (el[1] + er[1])
    rot = cv2.warpAffine(sub, cv2.getRotationMatrix2D((cx, cy), ang, 1.0), (sw, sh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    sym_x, sym_y = cx + 5.5, cy
    xA, xB = int(round(sym_x - 255)), int(round(sym_x + 255))
    yA, yB = int(round(sym_y - 455)), int(round(sym_y + 295))
    pt, pb, pl, pr = max(0, -yA), max(0, yB - sh), max(0, -xA), max(0, xB - sw)
    rot_p = cv2.copyMakeBorder(rot, pt, pb, pl, pr, cv2.BORDER_CONSTANT, value=(12, 8, 18))
    raw_full = rot_p[yA + pt:yB + pt, xA + pl:xB + pl]
    ocx, ocy = 255.0, 455.0

    ov = raw_full.copy()

    def to_ref(x, y):
        return (int(round(ocx + x)), int(round(ocy + y)))

    def draw_poly_cv(img, geom, color, thick=2):
        if geom.is_empty:
            return
        polys = [geom] if isinstance(geom, ShpPoly) else list(geom.geoms)
        for p in polys:
            if p.is_empty:
                continue
            pts = np.array([to_ref(x, y) for x, y in p.exterior.coords], dtype=np.int32)
            cv2.polylines(img, [pts], True, color, thick, cv2.LINE_AA)

    # Gold = Symmetric 0-deg Face & Horn Outline | Orange = Same Symmetric Horns Shifted -37px (Proves 3D Head-Yaw Parallax!)
    # Cyan = Eyes + Lower Lip | Green = Purple Markings | Red = Upper Lip + Teeth
    from shapely.affinity import translate as shp_translate
    draw_poly_cv(ov, tr["full_outline"], (255, 220, 40), 2)
    # Show the exact -37 px yaw-parallax-shifted horn pair so you can see BOTH L & R reference horns match simultaneously!
    draw_poly_cv(ov, shp_translate(tr["horn_L"], xoff=-37.0, yoff=0.0), (255, 110, 255), 2)
    draw_poly_cv(ov, shp_translate(tr["horn_R"], xoff=-37.0, yoff=0.0), (255, 110, 255), 2)
    draw_poly_cv(ov, tr["eye_L"], (20, 235, 255), 2)
    draw_poly_cv(ov, tr["eye_R"], (20, 235, 255), 2)
    for g in (tr["diamond"], tr["upper_peak"], tr["lower_w"], *tr["chin_stripes"]):
        draw_poly_cv(ov, g, (50, 255, 90), 2)
    cv2.polylines(ov, [np.array([to_ref(x, y) for x, y in zip(ux, uy)], dtype=np.int32)], False, (255, 45, 45), 2, cv2.LINE_AA)
    cv2.polylines(ov, [np.array([to_ref(x, y) for x, y in zip(lx, ly)], dtype=np.int32)], False, (20, 235, 255), 2, cv2.LINE_AA)
    for i in range(len(zx) - 1):
        cv2.line(ov, to_ref(zx[i], zy[i]), to_ref(zx[i + 1], zy[i + 1]), (255, 45, 45), 2, cv2.LINE_AA)

    tw, th = 560, 800
    # Panel 1: User's red-pen sketch overlaid directly with our new symmetric silhouette in bright cyan!
    red_sketch_path = Path(
        r"C:\Users\TUFGaming\.gemini\antigravity\brain\6afb0761-75d7-496f-b539-e20d3ba12b3a\.user_uploaded\media_1798082052856_a3f78496.png"
    )
    if red_sketch_path.exists():
        sk_rgb = np.asarray(Image.open(red_sketch_path).convert("RGB")).copy()
        # Exact eye-and-purple locked transform into user's sketch image:
        sk_ox, sk_oy, sk_sx, sk_sy = 270.50, 489.06, 1.0083, 1.0181
        pts_sk = np.array(
            [(int(round(sk_ox + x * sk_sx)), int(round(sk_oy + y * sk_sy))) for x, y in tr["full_outline"].exterior.coords],
            dtype=np.int32,
        )
        cv2.polylines(sk_rgb, [pts_sk], True, (0, 175, 255), 3, cv2.LINE_AA)
        p1 = cv2.resize(sk_rgb, (tw, th), interpolation=cv2.INTER_CUBIC)
    else:
        p1 = cv2.resize(raw_full, (tw, th), interpolation=cv2.INTER_CUBIC)

    p2 = cv2.resize(ov, (tw, th), interpolation=cv2.INTER_CUBIC)
    p3 = np.asarray(im_white.resize((tw, th), Image.Resampling.LANCZOS))

    sheet = np.hstack([p1, p2, p3])
    ov_path = out_dir / "jester_full_mask_trace_overlay.png"
    Image.fromarray(sheet).save(ov_path)
    print(f"Saved:\n  {white_path}\n  {ov_path}")
    return white_path, ov_path


if __name__ == "__main__":
    art = Path(r"C:\Users\TUFGaming\.gemini\antigravity\brain\6afb0761-75d7-496f-b539-e20d3ba12b3a")
    render_full_mask_trace_sheets(art)
