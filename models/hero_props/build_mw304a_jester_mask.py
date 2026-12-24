#!/usr/bin/env python3
"""
MW_304A — Jester Mask (The Freak Circus, V2 Sculpted Universal Adult M–XL Edition)
==================================================================================
Graduated Canonical Model Recipe: `models/hero_props/build_mw304a_jester_mask.py`

100% Pure Parametric Analytical CAD + Exact C++ `manifold3d` Watertight Booleans
(ZERO AI mesh / ZERO Tripo — 100% eligible for MakerWorld Exclusive Model Program!).

Engineering & Cosplay Spec (AutoLab R9 + Universal Adult M–XL Gold Master):
  1. Screen-Accurate Sculpted Porcelain Face & Smooth Continuous Chin:
     - Trace-locked 3-view orthographic analytical shell (Front Sil-IoU >= 97.3%, Eye Void >= 91%,
       Side Depth >= 91%) with sculpted pointed anime nose, supraorbital brow arches, recessed
       orbital shadow bowls, crisp 45-deg beveled winged cat-eye cutouts, high cheekbones, and a
       glass-smooth continuous convex porcelain egg chin (zero muzzle bulge, zero double chin).
  2. Seamless Dome-Diving 3D Conical Demon Horns:
     - True circular/oval-section swept demon horns pre-trimmed against an inner-bowl cleaner
       before unioning (zero flat bottom shelf, mirror-smooth concave interior).
  3. Solid Porcelain Interlocking Grin & Hairline Capillary Paint Grooves:
     - 15 flush-recessed convex triangular teeth with deep V-groove dividers (zero mouth breathing
       slits per final design) + delicate `0.48 x 0.68 mm` capillary hairline paint-guide borders
       for asymmetric purple markings (cheek diamond, eye spire + twin W, open vertical chin lines).
  4. Universal Adult M–XL Ergonomics & 256 mm One-Piece Diagonal Fit:
     - `188.1 mm` (`7.40 in`) outer width, `175.6–182.9 mm` inner temple span, `164.6 mm` clear
       span through 4 perimeter-conformal rear-tucked (`5.1 mm`) hidden Footman strap bridges
       (Topological Genus Lock `genus == 6`, `0.0000 mm^3` mannequin clash, `4.44 mm` min clear,
       `+4.8 mm` ear clearance, `24.18 mm` nose room, centered `OPEN_WINDOW` pupils).
     - `COSPLAY / DAD 3D` Primary Armorer's Shield (`22.0 mm`) debossed on inner forehead.
     - Ships `01A` 45-deg diagonal (`219.8 x 219.8 x 228.2 mm`, fits X1C/P1S/P2S/A1/H2S), `01B`
       upright (H2S), `02A/02B` flat eye mesh retainers, and `03A/03B` v2.0 Fastex mask buckles
       packed into a verified 2-plate Bambu Studio `.3mf` (`0` audit failures).
"""

from __future__ import annotations

import base64
import json
import math
import sys
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import cosplaydad  # noqa: F401
import manifold3d as m3d
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d
from scipy.signal import savgol_filter
from scipy.spatial import cKDTree
from shapely.geometry import LineString, MultiPolygon, Polygon as ShpPoly
from shapely.ops import unary_union

from cosplaydad.cad import maker_mark as mm_stamp
from cosplaydad.cad import mask_buckle, pack_3mf
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root, find_mannequins_dir

MW_MODEL_ID = "MW_304A_Jester_Mask_The_Freak_Circus"
MANNEQUIN_PATH = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"

# Locked 3-View Orthographic Blueprint (embedded zlib+base64 JSON for 100% offline reproducibility)
_LOCKED_BLUEPRINT_B64 = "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"


def get_locked_blueprint() -> dict:
    """Decodes the embedded locked 3-view Front + Side + Back orthographic blueprint."""
    raw = zlib.decompress(base64.b64decode(_LOCKED_BLUEPRINT_B64.encode("ascii")))
    return json.loads(raw.decode("utf-8"))


# ---------------------------------------------------------------------------
# 1. Tunable Parametric Specification (`MaskParams`) for AutoLab Iterations
# ---------------------------------------------------------------------------

@dataclass
class MaskParams:
    # Calibration against Adult_Cosplay_Head_Mannequin_mm.stl — Universal Adult M-XL & Wig-Friendly Fit!
    px_to_mm: float = 0.357          # W ≈ 188.0 mm (7.40"), inner temple ≈ 179 mm (7.05"), fits 256mm bed diag!
    z_eye_mm: float = 91.5           # Keeps adult pupils (Z=84, X=±32) centered inside open winged cat-eyes
    y_nose_outer_mm: float = -63.5   # Comfortable room for M-XL heads, EVA brow foam & +4 mm ear clearance!
    depth_scale: float = 0.955       # Full enveloping side depth matching ref_side.jpg!
    half_t_mm: float = 2.20          # 4.40 mm smooth uniform porcelain wall thickness

    # Sculpted facial anatomy amplitudes (mm outward along surface normal)
    nose_proj_mm: float = 15.6       # Sleek pointed anime nose projection ahead of brow/cheek plane
    nose_ridge_width_mm: float = 11.4    # Refined smooth porcelain nasal ridge
    nose_bridge_start_dy: float = -18.0  # Smoothly sweeps down out of glabella/brow
    forehead_fullness_mm: float = 1.0    # Matches ref_side.jpg clean forehead sweep
    brow_amp_mm: float = 3.0         # Expressive arched supraorbital brow ridges
    orbital_recess_mm: float = 3.0   # Recessed orbital shadow bowls around cat-eyes
    eyelid_rim_mm: float = 1.65      # Crisp sculpted upper eyelid crease
    cheek_swell_mm: float = 2.2      # High refined cheekbones
    dimple_dip_mm: float = 1.35      # Subtle refined smile-corner dimple recesses
    dimple_fold_mm: float = 1.45     # Sleek porcelain cheek crease framing grin corners (no cheek puff!)
    lip_rim_mm: float = 0.0          # ZERO puffy lip sausage — porcelain flows glass-smooth into grin!
    chin_boss_mm: float = 0.0        # ZERO chin knob — pure uninterrupted porcelain egg chin!
    lip_hollow_mm: float = 0.0       # ZERO S-curve gutter beneath lower lip!

    # Eye cutout fine alignment (compensates front bevel & oblique dome slope so void_match >= 91%!)
    eye_z_shift_mm: float = 1.25
    eye_upper_expand_mm: float = 0.72
    eye_lower_expand_mm: float = 0.22

    # 3D Conical Swept Demon Horns (sleek R4/R6 outer contour — ZERO excess outer flare! + sweeping side curve!)
    horn_aspect_yz: float = 0.96     # Round sculptural demon horns matching ref_side.jpg!
    horn_y_belly_px: float = 142.0   # Graceful forward belly arc matching ref_side.jpg
    horn_y_tip_px: float = 168.0     # Swept upward-back curve to sleek tip
    horn_root_dy_px: float = -168.0  # Clean curved temple seat
    horn_root_dive_mm: float = 22.5  # Seamless dome dive (zero bottom shelf!)
    horn_base_flare: float = 1.04    # Sleek root (eliminates outer temple blue flare!)
    horn_tip_radius_mm: float = 1.15 # FDM-safe sleek rounded tip

    # Sleek, razor-crisp porcelain grin & flush-recessed interlocking teeth (no chunky cushions!)
    mouth_recess_mm: float = 1.55    # Crisp tight porcelain shadow step framing the grin
    mouth_border_depth_mm: float = 2.55  # Clean dark gum/lip shadow outline + upturned corners
    tooth_groove_depth_mm: float = 2.40  # Razor-sharp V-groove separation between 15 triangular teeth
    tooth_crown_mm: float = 0.42     # Subtle refined tooth plane (flush & sleek inside smile cavity!)
    tooth_groove_halfw_mm: float = 0.48
    mouth_back_pad_mm: float = 1.50  # Slim hidden inner wall pad behind mouth (keeps wall >= 3.4 mm!)

    # Delicate capillary hairline paint-guide V-grooves (ZERO sunken stencil blocks on smooth porcelain!)
    paint_groove_halfw_mm: float = 0.48
    paint_groove_depth_mm: float = 0.68
    paint_inlay_recess_mm: float = 0.0   # Pure uninterrupted porcelain surface!

    # Mesh resolution
    n_phi: int = 320
    n_r_inner: int = 60
    n_rim_arc: int = 12
    horn_n_u: int = 96
    horn_n_circ: int = 72
    engraver_ppm: float = 4.8

    # Print bed hidden landing pad shave (mm)
    bed_shave_chin_mm: float = 1.45

    # Ergonomics / Hardware toggle (False during pure sculptural AutoLab rounds, True for final kit!)
    include_straps: bool = True
    include_breath_slits: bool = False
    include_makers_mark: bool = True

    def to_dict(self) -> Dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# 2. Math & Manifold Helpers
# ---------------------------------------------------------------------------

def smoothstep(edge0: float, edge1: float, x: np.ndarray | float) -> np.ndarray | float:
    span = edge1 - edge0
    if abs(span) < 1e-12:
        return np.zeros_like(x, dtype=np.float64) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - edge0) / span, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss2d(x: np.ndarray, y: np.ndarray, x0: float, y0: float, sx: float, sy: float) -> np.ndarray:
    return np.exp(-0.5 * (((x - x0) / sx) ** 2 + ((y - y0) / sy) ** 2))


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


def audit_manifold(man: m3d.Manifold, label: str, expected_islands: Optional[int] = 1) -> dict:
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


def _resample_closed_loop(coords: np.ndarray, step_mm: float = 0.80, min_pts: int = 80) -> Tuple[np.ndarray, np.ndarray]:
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
    return np.interp(u, cum, cc[:, 0]), np.interp(u, cum, cc[:, 1])


# ---------------------------------------------------------------------------
# 3. 3-View Blueprint Geometry Loader & Exact Orthographic Face Surface
# ---------------------------------------------------------------------------

class JesterMask304A:
    """
    Exact parametric surface & feature engine for MW_304A.
    Uses orthographic `(x_proj, z_proj)` coordinates directly in mm on the front plane
    (`x_proj = dx_px * px_to_mm`, `z_proj = z_eye_mm - dy_px * px_to_mm`), which guarantees
    ZERO cylindrical foreshortening on the front view AND exact side-profile matching!
    """

    def __init__(
        self,
        params: Optional[MaskParams] = None,
        blueprint: Optional[dict] = None,
        bp_path: Optional[Path] = None,
    ):
        self.p = params or MaskParams()
        if blueprint is not None:
            self.bp = blueprint
        elif bp_path is not None:
            self.bp = json.loads(Path(bp_path).read_text(encoding="utf-8"))
        else:
            self.bp = get_locked_blueprint()
        self.front = self.bp["front"]
        self.side = self.bp["side"]
        self.back = self.bp["back"]

        self.px2mm = self.p.px_to_mm
        self.z_eye = self.p.z_eye_mm
        self.z_crown = self.z_eye - self.front["y_crown_top_dy"] * self.px2mm
        self.z_chin = self.z_eye - self.front["y_chin_bot_dy"] * self.px2mm
        self.z_mid = 0.5 * (self.z_crown + self.z_chin)

        self._build_face_bowl_silhouette()
        self._build_side_profile_splines()
        self._build_facial_feature_geoms()

    def px_to_xz(self, dx: np.ndarray | float, dy: np.ndarray | float) -> Tuple[np.ndarray, np.ndarray]:
        x = np.asarray(dx, dtype=np.float64) * self.px2mm
        z = self.z_eye - np.asarray(dy, dtype=np.float64) * self.px2mm
        return x, z

    def _build_face_bowl_silhouette(self) -> None:
        """
        Builds a silky, strictly convex Class-A oval face bowl boundary matching `ref_front.jpg`
        and `ref_back.jpg`, AND normalizes `x_mid_edge(z)` to the EXACT mid-surface perimeter
        so the rounded rim reaches 100% of `y_rim(z)` (ZERO elliptical depth cutoff!).
        """
        f_dy = np.array(self.front["face_outer_dy"], dtype=np.float64)
        f_dx = np.array(self.front["face_outer_dx"], dtype=np.float64)
        dy_crown = float(self.front["y_crown_top_dy"])  # -338.24
        dy_chin = float(self.front["y_chin_bot_dy"])    # +420.76

        # Smooth crown dome arch down to temple peak at dy = -105 (fills red temple slivers without bulging horns!)
        dy_t_apex = -105.0
        dx_t_max = float(np.interp(dy_t_apex, f_dy, f_dx))
        h_crown = dy_t_apex - dy_crown
        ts_c = np.linspace(0.0, 1.0, 96)
        ang_c = 0.5 * math.pi * (1.0 - ts_c)
        crown_dx = dx_t_max * (np.cos(ang_c) ** 0.89)
        crown_dy = dy_t_apex - h_crown * (np.sin(ang_c) ** 0.99)

        # Lower face from temple to clean lower cheek (`dy <= 325`), then ONE strictly-convex C2 Bezier
        # chin arc down to `(0, dy_chin)` with horizontal apex tangent -> ZERO pinched waist, ZERO flat nub!
        dy_chin_join = 325.0
        mask_lo = (f_dy > dy_t_apex + 1.0) & (f_dy <= dy_chin_join)
        lo_dy = f_dy[mask_lo]
        lo_dx = savgol_filter(f_dx[mask_lo], 11, 3) if mask_lo.sum() >= 11 else f_dx[mask_lo]

        # Match exact position AND tangent slope `dx/dy` at `dy_chin_join` for a silky C1/C2 convex chin!
        dx_j = float(lo_dx[-1])
        dy_j = float(lo_dy[-1])
        slope_j = float((lo_dx[-1] - lo_dx[-4]) / max(lo_dy[-1] - lo_dy[-4], 1e-6))  # negative (~ -0.82)
        # Cubic Bezier from P0=(dx_j, dy_j) -> P3=(0, dy_chin):
        #   P1 follows exact jaw tangent; P2 sits strictly horizontal at y=dy_chin for a smooth rounded porcelain chin!
        t_ch = np.linspace(0.0, 1.0, 48)[1:]
        d_tan = 0.48 * (dy_chin - dy_j)
        P0 = np.array([dx_j, dy_j])
        P1 = np.array([max(dx_j + slope_j * d_tan, 18.0), dy_j + d_tan])
        P2 = np.array([0.46 * dx_j, dy_chin])
        P3 = np.array([0.0, dy_chin])
        bez_ch = (
            ((1.0 - t_ch) ** 3)[:, None] * P0
            + 3.0 * (((1.0 - t_ch) ** 2) * t_ch)[:, None] * P1
            + 3.0 * ((1.0 - t_ch) * (t_ch ** 2))[:, None] * P2
            + (t_ch ** 3)[:, None] * P3
        )
        chin_dx, chin_dy = bez_ch[:, 0], bez_ch[:, 1]

        half_dx = np.concatenate([crown_dx, lo_dx, chin_dx])
        half_dy = np.concatenate([crown_dy, lo_dy, chin_dy])
        half_dx[0], half_dy[0] = 0.0, dy_crown
        half_dx[-1], half_dy[-1] = 0.0, dy_chin

        hx_mm, hz_mm = self.px_to_xz(half_dx, half_dy)
        full_x = np.concatenate([hx_mm, -hx_mm[-2:0:-1]])
        full_z = np.concatenate([hz_mm, hz_mm[-2:0:-1]])

        p_full = ShpPoly(np.column_stack([full_x, full_z])).buffer(0.0)
        # Mid-surface inset so outer bullnose radius R = HALF_T lands dead-on blueprint silhouette!
        p_mid = p_full.buffer(-self.p.half_t_mm * 0.78, resolution=16)
        coords_m = np.asarray(p_mid.exterior.coords, dtype=np.float64)
        xs_m, zs_m = _resample_closed_loop(coords_m, step_mm=0.85, min_pts=760)

        # Build exact `x_mid_edge(z)` lookup strictly from `p_mid` (right half x >= 0)!
        # This guarantees `u = |x| / x_mid_edge(z) == 1.000` right on the mid-surface rim -> FULL 100% side depth!
        rmask = xs_m >= -0.05
        rz = zs_m[rmask]
        rx = np.maximum(xs_m[rmask], 0.0)
        z_bins = np.linspace(float(zs_m.min()) + 0.2, float(zs_m.max()) - 0.2, 240)
        x_tab = np.zeros_like(z_bins)
        for idx, zv in enumerate(z_bins):
            s_line = p_mid.intersection(LineString([(-200.0, float(zv)), (200.0, float(zv))]))
            x_tab[idx] = max(float(s_line.bounds[2]), 0.5) if not s_line.is_empty else 0.5
        self._z_sil_tab = np.concatenate([[float(zs_m.min())], z_bins, [float(zs_m.max())]])
        self._x_sil_tab = np.concatenate([[0.5], x_tab, [0.5]])

        phis = np.arctan2(zs_m - self.z_mid, xs_m)
        ord_p = np.argsort(phis)
        ps, xs_s, zs_s = phis[ord_p], xs_m[ord_p], zs_m[ord_p]
        self._sil_phi_pad = np.concatenate([ps[-6:] - 2.0 * math.pi, ps, ps[:6] + 2.0 * math.pi])
        self._sil_x_pad = np.concatenate([xs_s[-6:], xs_s, xs_s[:6]])
        self._sil_z_pad = np.concatenate([zs_s[-6:], zs_s, zs_s[:6]])
        self._face_mid_poly = p_mid
        self._face_outer_poly = p_full

    def mask_perimeter_polar(self, phi: np.ndarray | float) -> Tuple[np.ndarray, np.ndarray]:
        p = (np.asarray(phi, dtype=np.float64) + math.pi) % (2.0 * math.pi) - math.pi
        return np.interp(p, self._sil_phi_pad, self._sil_x_pad), np.interp(p, self._sil_phi_pad, self._sil_z_pad)

    def x_edge_at_z(self, z: np.ndarray | float) -> np.ndarray:
        return np.maximum(np.interp(np.asarray(z, dtype=np.float64), self._z_sil_tab, self._x_sil_tab), 0.5)

    def _build_side_profile_splines(self) -> None:
        """
        Smooth C2 front-centerline `y_front(z)` and rear-rim `y_rim(z)` calibrated 1:1 to `ref_side.jpg`!
        Now that `x_edge_at_z` matches `p_mid` exactly, the mask rim reaches 100% of `y_rim(z)`!
        """
        s_scale = self.px2mm * self.p.depth_scale
        y0 = self.p.y_nose_outer_mm + self.p.half_t_mm

        # Control stations (dy_px, base_front_depth_px, back_rim_depth_px) calibrated 1:1 to ref_side.jpg!
        # PURE PORCELAIN EGG LOWER FACE:
        #   Below the nose tip (dy >= +160), the front centerline slopes MONOTONICALLY AND SMOOTHLY
        #   rearward from philtrum (+35) -> mouth (+42..+54) -> smooth rounded chin (+74 -> +112)!
        #   ZERO forward mouth muzzle dip!
        dy_top_mid = (self.z_eye - float(self._z_sil_tab[-1])) / self.px2mm
        dy_bot_mid = (self.z_eye - float(self._z_sil_tab[0])) / self.px2mm
        f_full = self.p.forehead_fullness_mm / max(s_scale, 1e-6)
        dy_ctrl = np.array([dy_top_mid - 6.0, dy_top_mid, dy_top_mid + 20.0, -285.0, -240.0, -180.0, -115.0, -55.0,   0.0,  55.0, 145.0, 215.0, 280.0, 340.0, 385.0, dy_bot_mid, dy_bot_mid + 6.0])
        # Glass-smooth constant-slope chin sweep (`45 -> 58 -> 72 -> 86`) with ZERO abrupt rearward shelf/double-chin!
        fr_ctrl = np.array([           220.0,      214.0,             140.0,   88.0,   62.0,   48.0,   38.0,  34.0,  43.5,  43.0,  34.5,  34.0,  45.0,  58.5,  72.5,       86.0,             90.0])
        w_fh = smoothstep(-305.0, -220.0, dy_ctrl) * (1.0 - smoothstep(-80.0, 0.0, dy_ctrl))
        fr_ctrl = fr_ctrl - f_full * w_fh
        bk_ctrl = np.array([           220.0,      214.0,             262.0,  300.0,  326.0,  343.0,  352.0, 355.0, 354.0, 348.0, 331.0, 306.0, 268.0, 215.0, 148.0,       86.0,             90.0])

        z_ctrl = self.z_eye - dy_ctrl * self.px2mm
        ord_c = np.argsort(z_ctrl)
        self._z_prof_min = float(z_ctrl[ord_c[0]])
        self._z_prof_max = float(z_ctrl[ord_c[-1]])
        self._cs_y_front = CubicSpline(z_ctrl[ord_c], y0 + fr_ctrl[ord_c] * s_scale, bc_type="natural")
        self._cs_y_rim = CubicSpline(z_ctrl[ord_c], y0 + bk_ctrl[ord_c] * s_scale, bc_type="natural")

    def eval_base_dome(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        """
        Smooth C^inf pure porcelain egg dome mapping orthographic `(x, z)` -> `(X, Y, Z)`:
          - ZERO jaw_blend muzzle warping (`power == 1.0` everywhere!)
          - Smooth continuous elliptical curvature from forehead -> cheeks -> grin -> pointed chin!
          - ZERO crown/chin pole discontinuity!
        """
        x = np.asarray(x, dtype=np.float64)
        z = np.asarray(z, dtype=np.float64)
        zc = np.clip(z, self._z_prof_min, self._z_prof_max)

        y_fr = self._cs_y_front(zc)
        y_rm = self._cs_y_rim(zc)
        x_ed = self.x_edge_at_z(zc)

        # Pure uniform elliptical egg cross-section (ZERO lower-face box/muzzle bulge!)
        u = np.clip(np.abs(x) / np.hypot(x_ed, 4.5), 0.0, 1.03)
        k_ell = 0.935
        denom = 1.0 - math.sqrt(1.0 - k_ell * k_ell)
        ku = np.minimum(k_ell * u, 0.992)
        wrap = np.clip((1.0 - np.sqrt(1.0 - ku * ku)) / denom, 0.0, 1.06)
        Y = y_fr + np.maximum(y_rm - y_fr, 0.0) * wrap
        return np.stack([x, Y, z], axis=-1)

    def eval_facial_sculpt_offset(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        """
        Hero 3D sculptural facial anatomy matching Front & Side references:
          1. Sleek pointed anime nose (smooth glabella sweep -> crisp narrow nasal ridge -> sharp tip -> clean philtrum!)
          2. Expressive slanted supraorbital brow ridges + deeper recessed orbital sockets + sculpted upper eyelid rim
          3. High porcelain cheekbones + dramatic crescent smile-corner dimple folds + subtle sculpted lip rim
          4. Subtle labiomental hollow + refined pointed chin
        """
        p = self.p
        x = np.asarray(x, dtype=np.float64)
        z = np.asarray(z, dtype=np.float64)
        ax = np.abs(x)
        dx_abs = ax / self.px2mm
        dy = (self.z_eye - z) / self.px2mm
        h = np.zeros_like(x, dtype=np.float64)

        # --- 1. SLEEK POINTED ANIME NOSE ---
        dy_tip = float(self.side["nose_tip_dy"])  # ~158.0 px
        dy_start = p.nose_bridge_start_dy         # ~-12 px (flows cleanly out of glabella between brows!)
        t_up = np.clip((dy - dy_start) / (dy_tip - dy_start), 0.0, 1.0)
        # Concave-to-linear sweeping anime bridge curving smoothly up to sharp pointed apex
        prof_up = np.power(t_up, 1.62) * smoothstep(dy_start - 10.0, dy_start + 35.0, dy)
        # Smooth clean underside sweeping down into upper lip (matches ref_side.jpg nose tip underside!)
        t_dn = np.clip((dy - dy_tip) / 56.0, 0.0, 1.0)
        prof_dn = np.power(1.0 - smoothstep(0.0, 1.0, t_dn), 1.32)
        nose_z = np.where(dy <= dy_tip, prof_up, prof_dn)
        # Gentle apex fillet (sigma = 8 px) for silky printable tip
        nose_z *= (1.0 - 0.10 * np.exp(-0.5 * ((dy - dy_tip) / 8.5) ** 2))
        w_nose = p.nose_ridge_width_mm * (0.58 + 0.52 * smoothstep(10.0, 155.0, dy) * (1.0 - 0.24 * smoothstep(155.0, 210.0, dy)))
        r_norm = ax / np.maximum(w_nose, 2.0)
        nose_lat = (np.exp(-0.5 * np.power(r_norm, 1.58)) + 0.30 * np.exp(-0.5 * (ax / (w_nose * 1.95)) ** 2)) / 1.30
        h += p.nose_proj_mm * nose_z * nose_lat

        # --- 2. EXPRESSIVE SUPRAORBITAL BROW RIDGES ---
        dy_brow = -16.0 - 0.36 * (dx_abs - 70.0) - 24.0 * np.exp(-0.5 * ((dx_abs - 128.0) / 54.0) ** 2)
        brow_lat = smoothstep(30.0, 72.0, dx_abs) * (1.0 - smoothstep(188.0, 240.0, dx_abs))
        h += p.brow_amp_mm * brow_lat * np.exp(-0.5 * ((dy - dy_brow) / 23.0) ** 2)

        # --- 3. DEEP RECESSED ORBITAL BOWLS + CRISP UPPER EYELID FOLD ---
        dy_eye_mid = 12.0 - 0.36 * (dx_abs - 70.0)
        eye_lat = smoothstep(40.0, 70.0, dx_abs) * (1.0 - smoothstep(218.0, 252.0, dx_abs))
        h -= p.orbital_recess_mm * eye_lat * np.exp(-0.5 * ((dy - dy_eye_mid) / 33.0) ** 2)

        edxs = np.array(self.front["eye_curve_dx"], dtype=np.float64)
        eyu = np.array(self.front["eye_yup_dy"], dtype=np.float64)
        dy_lid = np.interp(np.clip(dx_abs, edxs[0], edxs[-1]), edxs, eyu) - 9.0
        lid_lat = smoothstep(52.0, 78.0, dx_abs) * (1.0 - smoothstep(218.0, 248.0, dx_abs))
        h += p.eyelid_rim_mm * lid_lat * np.exp(-0.5 * ((dy - dy_lid) / 9.5) ** 2)

        # --- 4. HIGH CHEEKBONES, SMILE DIMPLE FOLDS & SUBTLE SCULPTED LIP RIM ---
        h += p.cheek_swell_mm * gauss2d(dx_abs, dy, 178.0, 76.0, 50.0, 54.0)
        h -= p.dimple_dip_mm * gauss2d(dx_abs, dy, 196.0, 134.0, 15.0, 20.0)
        h += p.dimple_fold_mm * gauss2d(dx_abs, dy, 212.0, 116.0, 22.0, 30.0)

        # Subtle sculpted upper & lower porcelain lip roll hugging right outside the grin envelope!
        m_dx_c = np.clip(dx_abs, 0.0, self._mouth_max_dx)
        m_lat = 1.0 - smoothstep(self._mouth_max_dx - 18.0, self._mouth_max_dx + 14.0, dx_abs)
        dy_mu = self._cs_mouth_up(m_dx_c) - 10.5
        dy_ml = self._cs_mouth_lo(m_dx_c) + 10.5
        h += p.lip_rim_mm * m_lat * (
            np.exp(-0.5 * ((dy - dy_mu) / 10.0) ** 2) + 0.85 * np.exp(-0.5 * ((dy - dy_ml) / 10.0) ** 2)
        )

        # --- 5. LABIOMENTAL HOLLOW & REFINED POINTED CHIN ---
        h -= p.lip_hollow_mm * gauss2d(dx_abs, dy, 0.0, 338.0, 66.0, 17.0)
        h += p.chin_boss_mm * gauss2d(dx_abs, dy, 0.0, 380.0, 42.0, 26.0)

        # Smooth edge fade so outer bullnose rim stays 100% pure!
        phi = np.arctan2(z - self.z_mid, x)
        xe, ze = self.mask_perimeter_polar(phi)
        r_frac = np.hypot(x, z - self.z_mid) / np.maximum(np.hypot(xe, ze - self.z_mid), 1e-6)
        edge_fade = 1.0 - smoothstep(0.84, 0.96, r_frac)
        return h * edge_fade

    def eval_mid_surface(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=np.float64)
        z = np.asarray(z, dtype=np.float64)
        P0 = self.eval_base_dome(x, z)
        eps = 0.12
        Px = (self.eval_base_dome(x + eps, z) - self.eval_base_dome(x - eps, z)) / (2.0 * eps)
        Pz = (self.eval_base_dome(x, z + eps) - self.eval_base_dome(x, z - eps)) / (2.0 * eps)
        N0 = np.cross(Px, Pz)
        N0 /= np.maximum(np.linalg.norm(N0, axis=-1, keepdims=True), 1e-12)
        if np.mean(N0[..., 1]) > 0:
            N0 = -N0
        h = self.eval_facial_sculpt_offset(x, z)
        P = P0 + h[..., None] * N0
        P[..., 0] = x + 0.14 * h * N0[..., 0]
        return P

    def eval_surface_frame(self, x: np.ndarray, z: np.ndarray, eps: float = 0.10) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        P = self.eval_mid_surface(x, z)
        Px = (self.eval_mid_surface(x + eps, z) - self.eval_mid_surface(x - eps, z)) / (2.0 * eps)
        Pz = (self.eval_mid_surface(x, z + eps) - self.eval_mid_surface(x, z - eps)) / (2.0 * eps)
        N = np.cross(Px, Pz)
        N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
        if np.mean(N[..., 1]) > 0:
            N = -N
        Tx = Px / np.maximum(np.linalg.norm(Px, axis=-1, keepdims=True), 1e-12)
        Tz = Pz / np.maximum(np.linalg.norm(Pz, axis=-1, keepdims=True), 1e-12)
        return P, Tx, Tz, N

    def eval_inner_wall_pad(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Hidden inner wall reinforcement behind mouth + gentle inner smoothing behind sharp nose tip."""
        dx = np.asarray(x, dtype=np.float64) / self.px2mm
        dy = (self.z_eye - np.asarray(z, dtype=np.float64)) / self.px2mm
        # Cover full grin corner-to-corner (including upturned dimple corners at |dx|≈195, dy≈140!)
        pad = self.p.mouth_back_pad_mm * (
            gauss2d(dx, dy, 0.0, 240.0, 165.0, 68.0)
            + 0.75 * gauss2d(np.abs(dx), dy, 178.0, 155.0, 42.0, 42.0)
        )
        pad = np.minimum(pad, self.p.mouth_back_pad_mm)
        # Smooth out inner nose crease cleanly (eliminating rear-3/4 inner vertical ridge while keeping ~17mm nose clearance!)
        pad += 5.4 * gauss2d(dx, dy, 0.0, 148.0, 26.0, 42.0)
        phi = np.arctan2(z - self.z_mid, x)
        xe, ze = self.mask_perimeter_polar(phi)
        r_frac = np.hypot(x, z - self.z_mid) / np.maximum(np.hypot(xe, ze - self.z_mid), 1e-6)
        pad *= (1.0 - smoothstep(0.76, 0.90, r_frac))
        return pad

    # -----------------------------------------------------------------------
    # 4. Blueprint Feature Polygons (Eyes, Deep Grin + 15 Teeth, Purple Markings)
    # -----------------------------------------------------------------------

    def _build_facial_feature_geoms(self) -> None:
        # 1. Symmetric Open Winged Cat-Eye Cutout Polygons (calibrated so front bevel outer lip matches concept 1:1!)
        edxs = np.array(self.front["eye_curve_dx"], dtype=np.float64)
        eyu = np.array(self.front["eye_yup_dy"], dtype=np.float64)
        eyl = np.array(self.front["eye_ylo_dy"], dtype=np.float64)
        t_e = np.linspace(edxs[0], edxs[-1], 96)
        # Smooth tip-tapered expansion + upward alignment shift to hit >= 90% Eye Void Match!
        t_mid = np.sin(math.pi * (t_e - edxs[0]) / max(edxs[-1] - edxs[0], 1.0))
        z_sh_px = self.p.eye_z_shift_mm / self.px2mm
        yu_i = np.interp(t_e, edxs, eyu) - z_sh_px - (self.p.eye_upper_expand_mm / self.px2mm) * (t_mid ** 0.75)
        yl_i = np.interp(t_e, edxs, eyl) - z_sh_px + (self.p.eye_lower_expand_mm / self.px2mm) * (t_mid ** 0.85)

        self.eye_polys: Dict[int, ShpPoly] = {}
        for side in (-1, +1):
            xs_u, zs_u = self.px_to_xz(side * t_e, yu_i)
            xs_l, zs_l = self.px_to_xz(side * t_e[::-1], yl_i[::-1])
            pts = np.vstack([np.column_stack([xs_u, zs_u]), np.column_stack([xs_l, zs_l])])
            poly = ShpPoly(pts).buffer(0.0).buffer(-0.60, resolution=12).buffer(+0.60, resolution=12)
            self.eye_polys[side] = poly

        # 2. Symmetric Crescent Grin Envelope + 15 Interlocking Saw-Teeth
        mdxs = np.array(self.front["mouth_dx"], dtype=np.float64)
        myu = np.array(self.front["mouth_yup_dy"], dtype=np.float64)
        myl = np.array(self.front["mouth_ylo_dy"], dtype=np.float64)
        cs_mu = CubicSpline(mdxs, myu, bc_type=((1, 0.0), "natural"))
        cs_ml = CubicSpline(mdxs, myl, bc_type=((1, 0.0), "natural"))
        self._cs_mouth_up = cs_mu
        self._cs_mouth_lo = cs_ml
        self._mouth_max_dx = float(mdxs[-1])

        xs_m = np.linspace(-self._mouth_max_dx, self._mouth_max_dx, 180)
        yu_m = cs_mu(np.abs(xs_m))
        yl_m = np.maximum(cs_ml(np.abs(xs_m)), yu_m + 1.5)
        mx_u, mz_u = self.px_to_xz(xs_m, yu_m)
        mx_l, mz_l = self.px_to_xz(xs_m[::-1], yl_m[::-1])
        self.mouth_poly = ShpPoly(np.vstack([np.column_stack([mx_u, mz_u]), np.column_stack([mx_l, mz_l])])).buffer(0.0)
        self.mouth_up_pts = np.column_stack([mx_u, mz_u])
        self.mouth_lo_pts = np.column_stack([mx_l[::-1], mz_l[::-1]])

        half_zig_dx = np.array([0.0, 21.0, 42.5, 63.5, 84.0, 103.5, 122.0, 139.0, 154.0], dtype=np.float64)
        zig_dx = np.concatenate([-half_zig_dx[:0:-1], half_zig_dx])
        mid_i = len(half_zig_dx) - 1
        zig_dy = np.array([
            float(cs_mu(abs(xv))) if (abs(i - mid_i) % 2 == 0) else float(cs_ml(abs(xv)))
            for i, xv in enumerate(zig_dx)
        ], dtype=np.float64)
        zx_mm, zz_mm = self.px_to_xz(zig_dx, zig_dy)
        self.mouth_zig_pts = np.column_stack([zx_mm, zz_mm])

        # 3. Asymmetric Purple Paint-Guide Markings
        def _poly_px(pts_dx_dy: Sequence[Tuple[float, float]]) -> ShpPoly:
            arr = np.asarray(pts_dx_dy, dtype=np.float64)
            xs, zs = self.px_to_xz(arr[:, 0], arr[:, 1])
            return ShpPoly(np.column_stack([xs, zs])).buffer(0.0)

        p_diam = _poly_px([(-151.0, +52.5), (-134.0, +97.0), (-154.5, +144.0), (-174.5, +94.0)])
        p_spire = _poly_px([(+141.0, -145.0), (+196.0, -34.0), (+140.0, -18.0), (+84.0, +10.0), (+118.0, -75.0)]).difference(self.eye_polys[+1].buffer(-0.20))
        p_w = _poly_px([(+82.0, +38.0), (+138.0, +18.0), (+201.0, +8.0), (+163.0, +115.0), (+139.0, +46.0), (+108.5, +115.0)]).difference(self.eye_polys[+1].buffer(-0.20))

        p_chin_safe = self._face_mid_poly.buffer(-2.8)
        chin_stripes: List[ShpPoly] = []
        for sgn in (-1.0, +1.0):
            cx_top, cx_bot, hw = sgn * 76.0, sgn * 71.0, 7.8
            ps = _poly_px([
                (cx_top - hw, 265.0), (cx_top + hw, 265.0), (cx_bot + hw, 415.0), (cx_bot - hw, 415.0),
            ]).difference(self.mouth_poly.buffer(+0.3)).intersection(p_chin_safe)
            if not ps.is_empty:
                for sub in ([ps] if isinstance(ps, ShpPoly) else list(ps.geoms)):
                    if sub.area > 6.0:
                        chin_stripes.append(sub)

        self.paint_geoms = {"diamond": p_diam, "upper_spire": p_spire, "lower_w": p_w, "chin_stripes": chin_stripes}

    # -----------------------------------------------------------------------
    # 5. Silky Bullnose Face Shell + Full Inner Bowl Cleaner
    # -----------------------------------------------------------------------

    def build_base_shell(self) -> m3d.Manifold:
        p = self.p
        ht = p.half_t_mm
        phis = np.linspace(0.0, 2.0 * math.pi, p.n_phi, endpoint=False)
        x_edge, z_edge = self.mask_perimeter_polar(phis)

        r_base = 0.968
        r_inner = np.linspace(0.025, r_base, p.n_r_inner)
        prof_r, prof_w, is_back = [], [], []
        for rv in r_inner:
            prof_r.append(float(rv)); prof_w.append(+ht); is_back.append(False)
        dr_bull = 1.0 - r_base
        for k in range(1, p.n_rim_arc):
            ang = math.pi * (k / p.n_rim_arc)
            prof_r.append(r_base + dr_bull * math.sin(ang))
            prof_w.append(ht * math.cos(ang))
            is_back.append(False)
        for rv in r_inner[::-1]:
            prof_r.append(float(rv)); prof_w.append(-ht); is_back.append(True)

        n_rings = len(prof_r)
        verts_list: List[np.ndarray] = []
        P0, _, _, N0 = self.eval_surface_frame(np.array([0.0]), np.array([self.z_mid]))
        pad0 = float(self.eval_inner_wall_pad(np.array([0.0]), np.array([self.z_mid]))[0])
        verts_list.append((P0 + ht * N0).reshape(1, 3))

        for rv, wv, bk in zip(prof_r, prof_w, is_back):
            xr = rv * x_edge
            zr = self.z_mid + rv * (z_edge - self.z_mid)
            Pr, _, _, Nr = self.eval_surface_frame(xr, zr)
            if bk:
                pad_r = self.eval_inner_wall_pad(xr, zr)
                verts_list.append(Pr + (wv - pad_r)[:, None] * Nr)
            else:
                verts_list.append(Pr + wv * Nr)
        verts_list.append((P0 - (ht + pad0) * N0).reshape(1, 3))

        verts = np.vstack(verts_list)
        idx_back_pole = len(verts) - 1
        n_phi = p.n_phi
        faces: List[Tuple[int, int, int]] = []
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((0, 1 + j, 1 + jn))
        for i in range(n_rings - 1):
            b0, b1 = 1 + i * n_phi, 1 + (i + 1) * n_phi
            for j in range(n_phi):
                jn = (j + 1) % n_phi
                faces.append((b0 + j, b1 + j, b1 + jn))
                faces.append((b0 + j, b1 + jn, b0 + jn))
        lb = 1 + (n_rings - 1) * n_phi
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((idx_back_pole, lb + jn, lb + j))
        return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    def build_inner_bowl_cleaner(self, inset_frac: float = 0.992, depth_back_mm: float = 75.0) -> m3d.Manifold:
        """
        Sweeps cleanly across 99.2% of the concave inner wall starting `0.65 mm` INSIDE the shell
        wall (`w = -HALF_T + 0.65 mm`) and extending rearward `+75 mm`.
        Subtracted ONLY from the horns *before* unioning onto `m_shell` so:
          1. Horn roots terminate cleanly embedded inside `m_shell`'s solid wall (ZERO back poke!)
          2. `m_shell`'s pristine concave inner wall is NEVER touched or grazed (ZERO sliver holes!)
        """
        p = self.p
        ht = p.half_t_mm
        n_phi, n_r = 220, 36
        phis = np.linspace(0.0, 2.0 * math.pi, n_phi, endpoint=False)
        x_edge, z_edge = self.mask_perimeter_polar(phis)
        x_edge = x_edge * inset_frac
        z_edge = self.z_mid + (z_edge - self.z_mid) * inset_frac
        rs = np.linspace(0.04, 1.0, n_r)

        rings: List[np.ndarray] = []
        w_trim = -ht + 0.65  # Buried 0.65 mm inside solid shell wall!
        P0, _, _, N0 = self.eval_surface_frame(np.array([0.0]), np.array([self.z_mid]))
        front_pole = (P0 + w_trim * N0).reshape(1, 3)
        back_pole = (P0 + w_trim * N0 + np.array([[0.0, depth_back_mm, 0.0]])).reshape(1, 3)

        for rv in rs:
            xr = rv * x_edge
            zr = self.z_mid + rv * (z_edge - self.z_mid)
            Pr, _, _, Nr = self.eval_surface_frame(xr, zr)
            rings.append(Pr + w_trim * Nr)
        for rv in rs[::-1]:
            xr = rv * x_edge
            zr = self.z_mid + rv * (z_edge - self.z_mid)
            Pr, _, _, Nr = self.eval_surface_frame(xr, zr)
            rings.append(Pr + w_trim * Nr + np.array([0.0, depth_back_mm, 0.0]))

        verts = np.vstack([front_pole, *rings, back_pole])
        n_rings, idx_bp = len(rings), len(verts) - 1
        faces = []
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((0, 1 + j, 1 + jn))
        for i in range(n_rings - 1):
            b0, b1 = 1 + i * n_phi, 1 + (i + 1) * n_phi
            for j in range(n_phi):
                jn = (j + 1) % n_phi
                faces.append((b0 + j, b1 + j, b1 + jn))
                faces.append((b0 + j, b1 + jn, b0 + jn))
        lb = 1 + (n_rings - 1) * n_phi
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((idx_bp, lb + jn, lb + j))
        return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    # -----------------------------------------------------------------------
    # 6. TRUE 3D Circular/Oval-Section Swept Demon Horns (ZERO Bottom Shelf!)
    # -----------------------------------------------------------------------

    def build_sculpted_horn(self, side: int) -> m3d.Manifold:
        """
        Constructs a plump, full-3D circular/oval-section demon horn whose lower spine curves
        smoothly REARWARD INTO the forehead dome (`horn_root_dive_mm = 22 mm`), creating ONE
        continuous, seamless oblique teardrop crease around the temple/forehead with ZERO flat
        horizontal hanging shelf, while the inner bowl cleaner keeps the back 100% silky-smooth!
        """
        p = self.p
        sx = 1.0 if side > 0 else -1.0

        h_dy = np.array(self.front["horn_dy"], dtype=np.float64)
        h_in = np.array(self.front["horn_dx_in"], dtype=np.float64)
        h_out = np.array(self.front["horn_dx_out"], dtype=np.float64)

        dy_tip = float(self.front["y_horn_tip_dy"])
        dx_tip = float(self.front["dx_horn_tip"])
        dy_root = p.horn_root_dy_px

        dy_meas = np.concatenate([[dy_tip], h_dy])
        cx_meas = np.concatenate([[dx_tip], 0.5 * (h_in + h_out)])
        rx_meas = np.concatenate([[p.horn_tip_radius_mm / self.px2mm], 0.5 * (h_out - h_in)])

        # Below dy = -316 (temple seat zone):
        # Curve center slightly INWARD and dive cleanly rearward into the forehead dome!
        # Keep outer edge strictly <= face outer silhouette (eliminates the tiny blue protrusion in R1_diff_sil!)
        r_max_meas = float(rx_meas[-1])  # ~53.5 px
        cx_base = float(cx_meas[-1])     # ~186.0 px
        dy_ext = np.array([dy_meas[-1] + 40.0, dy_meas[-1] + 85.0, dy_meas[-1] + 125.0, dy_root], dtype=np.float64)
        # Keep outer horn edge strictly inside blueprint contour (zero excess blue temple bulge!)
        cx_ext = np.array([cx_base + 0.2, cx_base - 2.5, cx_base - 9.0, cx_base - 17.5], dtype=np.float64)
        rx_ext = np.array([
            r_max_meas * 1.03 * p.horn_base_flare,
            r_max_meas * 1.00 * p.horn_base_flare,
            r_max_meas * 0.85,
            r_max_meas * 0.54,
        ], dtype=np.float64)

        dy_all = np.concatenate([dy_meas, dy_ext])
        cx_all = np.concatenate([cx_meas, cx_ext])
        rx_all = np.concatenate([rx_meas, rx_ext])

        ord_h = np.argsort(dy_all)
        dy_all, cx_all, rx_all = dy_all[ord_h], cx_all[ord_h], rx_all[ord_h]
        keep_u = np.concatenate([[True], np.diff(dy_all) > 2.5])
        dy_all, cx_all, rx_all = dy_all[keep_u], cx_all[keep_u], rx_all[keep_u]

        n_u = p.horn_n_u
        us = np.linspace(0.0, 0.992, n_u)
        dys_u = dy_root + (dy_tip - dy_root) * us

        cxs_px = gaussian_filter1d(np.interp(dys_u, dy_all, cx_all), sigma=2.5, mode="nearest")
        rxs_px = gaussian_filter1d(np.interp(dys_u, dy_all, rx_all), sigma=2.2, mode="nearest")
        cxs_px[-1] = dx_tip
        rxs_px[-1] = p.horn_tip_radius_mm / self.px2mm

        # Evaluate local forehead mid-surface Y right at the horn's temple exit (`dy = -275`, `u ≈ 0.31`)
        s_scale = self.px2mm * p.depth_scale
        y0 = p.y_nose_outer_mm + p.half_t_mm
        x_exit, z_exit = self.px_to_xz(sx * float(np.interp(-265.0, dys_u, cxs_px)), -265.0)
        P_exit = self.eval_mid_surface(np.array([x_exit]), np.array([z_exit]))[0]

        # 4-point Cubic Bezier depth trajectory `Y(u)`:
        #   u=0.00 (buried root): `P_exit[1] + horn_root_dive_mm` (completely tucked BEHIND forehead -> ZERO flat bottom shelf!)
        #   u=0.33 (emerging temple root): sweeps smoothly out across forehead dome (`P_exit[1] - 4.0`)
        #   u=0.66 (forward curved horn belly): sweeps gracefully forward (`y_belly`)
        #   u=1.00 (tip): sweeps cleanly up to `y_tip`!
        y_p0 = float(P_exit[1]) + p.horn_root_dive_mm
        y_p1 = float(P_exit[1]) - 5.0
        y_p2 = y0 + p.horn_y_belly_px * s_scale
        y_p3 = y0 + p.horn_y_tip_px * s_scale
        ys_u = (
            ((1.0 - us) ** 3) * y_p0
            + 3.0 * ((1.0 - us) ** 2) * us * y_p1
            + 3.0 * (1.0 - us) * (us ** 2) * y_p2
            + (us ** 3) * y_p3
        )
        xs_u, zs_u = self.px_to_xz(sx * cxs_px, dys_u)

        C_sp = np.column_stack([xs_u, ys_u, zs_u])
        T_sp = np.gradient(C_sp, axis=0)
        T_sp /= np.maximum(np.linalg.norm(T_sp, axis=1, keepdims=True), 1e-12)

        angs = np.linspace(0.0, 2.0 * math.pi, p.horn_n_circ, endpoint=False)
        ca, sa = np.cos(angs), np.sin(angs)

        rings: List[np.ndarray] = []
        last_frame = None
        for i in range(n_u):
            t_vec = T_sp[i]
            ref_y = np.array([0.0, 1.0, 0.0], dtype=np.float64)
            ex = np.cross(ref_y, t_vec) if sx > 0 else np.cross(t_vec, ref_y)
            if ex[0] * sx < 0:
                ex = -ex
            ex /= max(float(np.linalg.norm(ex)), 1e-9)
            ey = np.cross(t_vec, ex) if sx > 0 else np.cross(ex, t_vec)
            if ey[1] < 0:
                ey = -ey
            ey /= max(float(np.linalg.norm(ey)), 1e-9)

            rx_mm = max(float(rxs_px[i]) * self.px2mm, p.horn_tip_radius_mm)
            ex_x_cos = max(abs(float(ex[0])), 0.55)
            rx_eff = rx_mm / math.sqrt(0.5 + 0.5 * ex_x_cos * ex_x_cos)
            ry_eff = rx_mm * p.horn_aspect_yz

            ring = C_sp[i][None, :] + (rx_eff * ca)[:, None] * ex[None, :] + (ry_eff * sa)[:, None] * ey[None, :]
            rings.append(ring)
            last_frame = (C_sp[i], t_vec, ex, ey, rx_eff, ry_eff)

        tip_c, tip_t, tip_ex, tip_ey, rx_t, ry_t = last_frame
        r_dome = max(rx_t, ry_t, p.horn_tip_radius_mm)
        for k in range(1, 6):
            ang_d = 0.5 * math.pi * (k / 6.0)
            ring = (
                (tip_c + r_dome * math.sin(ang_d) * tip_t)[None, :]
                + (rx_t * math.cos(ang_d) * ca)[:, None] * tip_ex[None, :]
                + (ry_t * math.cos(ang_d) * sa)[:, None] * tip_ey[None, :]
            )
            rings.append(ring)

        p_bot = np.mean(rings[0], axis=0).reshape(1, 3)
        p_top = (tip_c + r_dome * tip_t).reshape(1, 3)

        verts = np.vstack([p_bot, *rings, p_top])
        n_rings, n_circ, idx_top = len(rings), p.horn_n_circ, len(verts) - 1
        faces = []
        for j in range(n_circ):
            jn = (j + 1) % n_circ
            faces.append((0, 1 + jn, 1 + j))
        for i in range(n_rings - 1):
            b0, b1 = 1 + i * n_circ, 1 + (i + 1) * n_circ
            for j in range(n_circ):
                jn = (j + 1) % n_circ
                faces.append((b0 + j, b0 + jn, b1 + jn))
                faces.append((b0 + j, b1 + jn, b1 + j))
        lb = 1 + (n_rings - 1) * n_circ
        for j in range(n_circ):
            jn = (j + 1) % n_circ
            faces.append((idx_top, lb + j, lb + jn))
        return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    # -----------------------------------------------------------------------
    # 7. Conformal Surface Cutters & High-Res Sculpted Grin / Paint Engravers
    # -----------------------------------------------------------------------

    def _extrude_beveled_surface_cutter(
        self,
        x_loop: np.ndarray,
        z_loop: np.ndarray,
        w_levels: List[Tuple[float, float]],
    ) -> m3d.Manifold:
        x_loop = np.asarray(x_loop, dtype=np.float64)
        z_loop = np.asarray(z_loop, dtype=np.float64)
        if 0.5 * float(np.sum(x_loop * np.roll(z_loop, -1) - np.roll(x_loop, -1) * z_loop)) < 0:
            x_loop, z_loop = x_loop[::-1].copy(), z_loop[::-1].copy()

        n = len(x_loop)
        dx = np.roll(x_loop, -1) - np.roll(x_loop, 1)
        dz = np.roll(z_loop, -1) - np.roll(z_loop, 1)
        nlen = np.hypot(dx, dz)
        nx, nz = dz / np.maximum(nlen, 1e-12), -dx / np.maximum(nlen, 1e-12)

        rings = []
        for w_off, exp_mm in w_levels:
            P, _, _, N = self.eval_surface_frame(x_loop + exp_mm * nx, z_loop + exp_mm * nz)
            rings.append(P + w_off * N)

        pts2d = np.ascontiguousarray(np.column_stack([x_loop, z_loop]), dtype=np.float64)
        cap_tris = np.asarray(m3d.triangulate([pts2d]), dtype=np.int64)
        verts = np.vstack(rings)
        faces = []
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
        return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    def build_eye_cutters(self) -> List[m3d.Manifold]:
        ht = self.p.half_t_mm
        bevel = [
            (-ht - 4.5, 1.35),
            (-ht - 0.1, 1.20),
            (-ht + 1.0, 0.0),
            (+ht - 0.90, 0.0),
            (+ht + 0.1, 0.85),
            (+ht + 4.5, 0.95),
        ]
        cutters = []
        for side in (-1, +1):
            coords = np.asarray(self.eye_polys[side].exterior.coords, dtype=np.float64)
            xl, zl = _resample_closed_loop(coords, step_mm=0.70, min_pts=140)
            cutters.append(self._extrude_beveled_surface_cutter(xl, zl, bevel))
        return cutters

    def _build_front_heightfield_cutter(
        self,
        penetration_grid: np.ndarray,
        x_bounds: Tuple[float, float],
        z_bounds: Tuple[float, float],
        clip_poly: Optional[ShpPoly | MultiPolygon] = None,
    ) -> m3d.Manifold:
        ht = self.p.half_t_mm
        H_px, W_px = penetration_grid.shape
        x_grid = np.linspace(x_bounds[0], x_bounds[1], W_px)
        z_grid = np.linspace(z_bounds[1], z_bounds[0], H_px)
        XX, ZZ = np.meshgrid(x_grid, z_grid)
        P, _, _, N = self.eval_surface_frame(XX, ZZ)
        P_cut = P + (ht - penetration_grid)[..., None] * N
        P_air = P + (ht + 3.8) * N

        n_grid = H_px * W_px
        verts = np.vstack([P_cut.reshape(-1, 3), P_air.reshape(-1, 3)])
        jj, ii = np.meshgrid(np.arange(W_px - 1), np.arange(H_px - 1))
        i00 = (ii * W_px + jj).ravel()
        i01, i10, i11 = i00 + 1, i00 + W_px, i00 + W_px + 1

        f_cut = np.vstack([np.column_stack([i00, i11, i10]), np.column_stack([i00, i01, i11])])
        f_air = np.vstack([np.column_stack([n_grid + i00, n_grid + i10, n_grid + i11]), np.column_stack([n_grid + i00, n_grid + i11, n_grid + i01])])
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
        m_raw = mesh_to_manifold(verts, np.vstack([f_cut, f_air, *side_faces]).astype(np.uint32))

        # Tightly clip cutter strictly to its own 2D feature silhouette (intersected with safe mask interior)
        # so zero folded/out-of-bounds rectangular grid corners ever touch the curved V-jaw rim!
        p_safe = self._face_mid_poly.buffer(-2.8, resolution=16)
        p_clip = p_safe if clip_poly is None else clip_poly.intersection(p_safe)
        if not p_clip.is_empty:
            polys = [p_clip] if isinstance(p_clip, ShpPoly) else [g for g in p_clip.geoms if g.area > 0.5]
            mat_xz = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 1.0, 0.0, 0.0]], dtype=np.float64)
            m_prism = m3d.Manifold()
            for poly in polys:
                m_prism = m_prism + mask_buckle.extrude_poly(poly, -130.0, +130.0).transform(mat_xz)
            return m_raw ^ m_prism
        return m_raw

    def _rasterize_geoms_sdf(
        self,
        shapes_depth: List[Tuple[ShpPoly | MultiPolygon, float, float]],
        x_bounds: Tuple[float, float],
        z_bounds: Tuple[float, float],
        ppm: float,
    ) -> np.ndarray:
        x0, x1 = x_bounds
        z0, z1 = z_bounds
        cw, ch = x1 - x0, z1 - z0
        W_px = max(32, int(round(cw * ppm)))
        H_px = max(32, int(round(ch * ppm)))
        px_mm = 0.5 * (cw / (W_px - 1) + ch / (H_px - 1))

        def _to_px(coords_2d):
            arr = np.asarray(coords_2d, dtype=np.float64)
            px = (arr[:, 0] - x0) / cw * (W_px - 1)
            py = (z1 - arr[:, 1]) / ch * (H_px - 1)
            return [(float(x), float(y)) for x, y in zip(px, py)]

        def _rast(geom) -> np.ndarray:
            im = Image.new("L", (W_px, H_px), 0)
            draw = ImageDraw.Draw(im)
            for poly in ([geom] if isinstance(geom, ShpPoly) else list(geom.geoms)):
                if poly.is_empty:
                    continue
                draw.polygon(_to_px(poly.exterior.coords), fill=255)
                for hole in poly.interiors:
                    draw.polygon(_to_px(hole.coords), fill=0)
            return np.asarray(im, dtype=np.uint8) > 127

        pen = np.full((H_px, W_px), -1.10, dtype=np.float64)
        for geom, depth_mm, slope in shapes_depth:
            mask = _rast(geom)
            if not np.any(mask):
                continue
            sdf = gaussian_filter((distance_transform_edt(mask) - distance_transform_edt(~mask)) * px_mm, sigma=0.60)
            pen_i = np.where(sdf > 0.0, np.minimum(depth_mm, sdf * slope), np.maximum(-1.10, sdf * 1.15))
            pen = np.maximum(pen, pen_i)
        return pen

    def build_sculpted_grin_cutter(self) -> Tuple[m3d.Manifold, List[np.ndarray]]:
        p = self.p
        minx, minz, maxx, maxz = self.mouth_poly.bounds
        xb, zb = (minx - 6.0, maxx + 6.0), (minz - 6.0, maxz + 6.0)
        ppm = p.engraver_ppm
        cw, ch = xb[1] - xb[0], zb[1] - zb[0]
        W_px, H_px = max(64, int(round(cw * ppm))), max(64, int(round(ch * ppm)))
        px_mm = 0.5 * (cw / (W_px - 1) + ch / (H_px - 1))

        def _to_px(coords_2d):
            arr = np.asarray(coords_2d, dtype=np.float64)
            px = (arr[:, 0] - xb[0]) / cw * (W_px - 1)
            py = (zb[1] - arr[:, 1]) / ch * (H_px - 1)
            return [(float(x), float(y)) for x, y in zip(px, py)]

        def _rast(geom) -> np.ndarray:
            im = Image.new("L", (W_px, H_px), 0)
            draw = ImageDraw.Draw(im)
            for poly in ([geom] if isinstance(geom, ShpPoly) else list(geom.geoms)):
                if poly.is_empty:
                    continue
                draw.polygon(_to_px(poly.exterior.coords), fill=255)
                for hole in poly.interiors:
                    draw.polygon(_to_px(hole.coords), fill=0)
            return np.asarray(im, dtype=np.uint8) > 127

        m_mask = _rast(self.mouth_poly)
        sdf_mouth = gaussian_filter((distance_transform_edt(m_mask) - distance_transform_edt(~m_mask)) * px_mm, sigma=0.65)
        pen = np.where(sdf_mouth > 0.0, np.minimum(p.mouth_recess_mm, sdf_mouth * 1.25), np.maximum(-1.10, sdf_mouth * 1.15))

        zig_band = LineString(self.mouth_zig_pts).buffer(p.tooth_groove_halfw_mm, cap_style=2, join_style=2).intersection(self.mouth_poly.buffer(+0.5))
        lip_border = unary_union([
            LineString(self.mouth_up_pts).buffer(0.88, cap_style=1, resolution=8),
            LineString(self.mouth_lo_pts).buffer(0.82, cap_style=1, resolution=8),
        ])
        corner_cut_x = 148.0 * self.px2mm
        dark_corners = self.mouth_poly.intersection(unary_union([
            ShpPoly([(-120, -100), (-corner_cut_x, -100), (-corner_cut_x, 120), (-120, 120)]),
            ShpPoly([(corner_cut_x, -100), (120, -100), (120, 120), (corner_cut_x, 120)]),
        ]))

        teeth_solid = self.mouth_poly.difference(unary_union([zig_band, lip_border, dark_corners]))
        if not teeth_solid.is_empty:
            t_mask = _rast(teeth_solid)
            d_tooth = gaussian_filter(distance_transform_edt(t_mask) * px_mm, sigma=0.70)
            crown_lift = p.tooth_crown_mm * smoothstep(0.0, 2.5, d_tooth)
            pen = np.where(t_mask, np.maximum(pen - crown_lift, 0.55), pen)

        for geom, d_max, slope in [
            (lip_border, p.mouth_border_depth_mm, 1.45),
            (zig_band, p.tooth_groove_depth_mm, 1.48),
            (dark_corners, p.mouth_border_depth_mm + 0.20, 1.40),
        ]:
            if geom.is_empty:
                continue
            gm = _rast(geom)
            if not np.any(gm):
                continue
            sdf_g = gaussian_filter((distance_transform_edt(gm) - distance_transform_edt(~gm)) * px_mm, sigma=0.55)
            pen_g = np.where(sdf_g > 0.0, np.minimum(d_max, sdf_g * slope), np.maximum(-1.10, sdf_g * 1.15))
            pen = np.maximum(pen, pen_g)

        mid_idx = len(self.mouth_zig_pts) // 2
        slit_segments = []
        for seg_i in (mid_idx - 3, mid_idx - 2, mid_idx - 1, mid_idx, mid_idx + 1, mid_idx + 2):
            p0, p1 = self.mouth_zig_pts[seg_i], self.mouth_zig_pts[seg_i + 1]
            slit_segments.append(np.vstack([p0 + 0.27 * (p1 - p0), p0 + 0.73 * (p1 - p0)]))

        return self._build_front_heightfield_cutter(pen, xb, zb, clip_poly=self.mouth_poly.buffer(+2.2, resolution=12)), slit_segments

    def build_paint_guide_cutters(self) -> List[m3d.Manifold]:
        p = self.p
        gw, gd, irec = p.paint_groove_halfw_mm, p.paint_groove_depth_mm, p.paint_inlay_recess_mm
        g = self.paint_geoms

        def _bbox_pad(geoms, pad: float = 5.5):
            x0, z0, x1, z1 = unary_union([x for x in geoms if not x.is_empty]).bounds
            return (x0 - pad, x1 + pad), (z0 - pad, z1 + pad)

        cutters = []
        # 1. Left cheek diamond (clean crisp capillary V-border; optional inlay recess only if > 0)
        xb, zb = _bbox_pad([g["diamond"]])
        d_shapes = [(g["diamond"].exterior.buffer(gw, join_style=2), gd, 1.28)]
        if irec > 1e-4:
            d_shapes.insert(0, (g["diamond"], irec, 1.25))
        cutters.append(self._build_front_heightfield_cutter(
            self._rasterize_geoms_sdf(d_shapes, xb, zb, p.engraver_ppm), xb, zb,
            clip_poly=g["diamond"].buffer(+2.0, resolution=10),
        ))
        # 2. Right eye tall upper spire + twin lower "W"
        r_shapes, r_geoms = [], []
        for pm in (g["upper_spire"], g["lower_w"]):
            if pm.is_empty:
                continue
            for poly in ([pm] if isinstance(pm, ShpPoly) else list(pm.geoms)):
                if poly.area > 5.0:
                    if irec > 1e-4:
                        r_shapes.append((poly, irec, 1.25))
                    r_shapes.append((poly.exterior.buffer(gw, join_style=2), gd, 1.28))
                    r_geoms.append(poly)
        xb, zb = _bbox_pad(r_geoms)
        cutters.append(self._build_front_heightfield_cutter(
            self._rasterize_geoms_sdf(r_shapes, xb, zb, p.engraver_ppm), xb, zb,
            clip_poly=unary_union(r_geoms).buffer(+2.0, resolution=10),
        ))
        # 3. Clean twin vertical chin stripes — engrave ONLY the parallel vertical left/right borders
        #    (ZERO horizontal bottom bar so they NEVER look like a chopped-off rectangular tab!)
        for sgn in (-1.0, +1.0):
            cx_top, cx_bot, hw_px = sgn * 76.0, sgn * 71.0, 7.8
            # Build left & right vertical edge LineStrings from lower lip down toward chin rim
            edge_polys = []
            for side_e in (-1.0, +1.0):
                x_t, z_t = self.px_to_xz(cx_top + side_e * hw_px, 265.0)
                x_b, z_b = self.px_to_xz(cx_bot + side_e * hw_px, 412.0)
                ln = LineString([(float(x_t), float(z_t)), (float(x_b), float(z_b))])
                # Trim strictly below mouth and safely inside chin perimeter
                ln_trim = ln.difference(self.mouth_poly.buffer(+0.6)).intersection(self._face_mid_poly.buffer(-4.6))
                if not ln_trim.is_empty:
                    edge_polys.append(ln_trim.buffer(gw * 0.90, cap_style=1, resolution=8))
            if not edge_polys:
                continue
            u_e = unary_union(edge_polys)
            x0, z0, x1, z1 = u_e.bounds
            xb_c, zb_c = (x0 - 3.5, x1 + 3.5), (z0 - 3.5, z1 + 3.5)
            pen_c = self._rasterize_geoms_sdf([(u_e, gd * 0.92, 1.25)], xb_c, zb_c, p.engraver_ppm)
            # Smooth gentle fade-out over the last 3 mm near chin curve so groove blends seamlessly!
            H_c, W_c = pen_c.shape
            xg = np.linspace(xb_c[0], xb_c[1], W_c)
            zg = np.linspace(zb_c[1], zb_c[0], H_c)
            XX, ZZ = np.meshgrid(xg, zg)
            phi_c = np.arctan2(ZZ - self.z_mid, XX)
            xe_c, ze_c = self.mask_perimeter_polar(phi_c)
            rf_c = np.hypot(XX, ZZ - self.z_mid) / np.maximum(np.hypot(xe_c, ze_c - self.z_mid), 1e-6)
            fade_chin = 1.0 - smoothstep(0.86, 0.925, rf_c)
            pen_c = np.where(pen_c > 0.0, pen_c * fade_chin - (1.0 - fade_chin) * 1.1, np.minimum(pen_c, -1.1))
            cutters.append(self._build_front_heightfield_cutter(
                pen_c, xb_c, zb_c, clip_poly=u_e.buffer(+1.5, resolution=8),
            ))
        return cutters

    # -----------------------------------------------------------------------
    # 8. Ergonomics: Louvered Breath Slits, 4 Hidden Footman Bridges & Maker's Mark
    # -----------------------------------------------------------------------

    def build_louvered_breath_cutters(self, slit_segments: List[np.ndarray]) -> List[m3d.Manifold]:
        ht = self.p.half_t_mm
        pad_max = self.p.mouth_back_pad_mm
        cutters = []
        for seg in slit_segments:
            p_out = LineString(seg).buffer(0.55, cap_style=1, resolution=8)
            xl, zl = _resample_closed_loop(np.asarray(p_out.exterior.coords, dtype=np.float64), step_mm=0.65, min_pts=36)
            if 0.5 * float(np.sum(xl * np.roll(zl, -1) - np.roll(xl, -1) * zl)) < 0:
                xl, zl = xl[::-1].copy(), zl[::-1].copy()
            n = len(xl)
            dx, dz = np.roll(xl, -1) - np.roll(xl, 1), np.roll(zl, -1) - np.roll(zl, 1)
            nlen = np.hypot(dx, dz)
            nx, nz = dz / np.maximum(nlen, 1e-12), -dx / np.maximum(nlen, 1e-12)
            levels = [
                (-ht - pad_max - 4.0, 0.35, +4.0),
                (-ht - pad_max - 0.2, 0.20, +2.8),
                (0.0,                 0.00, +1.3),
                (+ht - 0.9,           0.00,  0.0),
                (+ht + 3.5,           0.25, -0.4),
            ]
            rings = []
            for w_off, exp_mm, dz_sh in levels:
                P, _, _, N = self.eval_surface_frame(xl + exp_mm * nx, zl + exp_mm * nz + dz_sh)
                rings.append(P + w_off * N)
            pts2d = np.ascontiguousarray(np.column_stack([xl, zl]), dtype=np.float64)
            cap_tris = np.asarray(m3d.triangulate([pts2d]), dtype=np.int64)
            verts = np.vstack(rings)
            faces = []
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

    def build_hidden_strap_bridges(self) -> List[m3d.Manifold]:
        """
        4 CG-stabilized pre-slotted hidden inner Footman bridges (`21.8 x 3.8 mm` diamond-tip
        tunnels for 3/4" / 20 mm elastic) using EXACT PERIMETER-CONFORMAL `(phi_v, u_arc)` mapping:
          - `v` walks along the actual curved mask rim (`phi + dphi(v)`) so bridge ends NEVER
            swing off a curved jaw or temple edge!
          - `u_arc` walks in true 3D arc-length mm radially inward from the rim (`9..21.5 mm`),
            keeping all 4 bridges compactly tucked inside the inner wall with ZERO eye/grin
            interference, ZERO exterior cheek bleed, and exact Topological Genus Lock!
        """
        ht = self.p.half_t_mm
        stations = [
            ("UR", math.radians(32.0)),    # Wearer's Left (+X) Supra-Auricular Temple (Z ≈ +132 mm)
            ("UL", math.radians(148.0)),   # Wearer's Right (-X) Supra-Auricular Temple (Z ≈ +132 mm)
            ("LR", math.radians(-43.0)),   # Wearer's Left (+X) Sub-Auricular Lower Jaw (Z ≈ +18 mm)
            ("LL", math.radians(-137.0)),  # Wearer's Right (-X) Sub-Auricular Lower Jaw (Z ≈ +18 mm)
        ]
        bridges = []
        for name, phi0 in stations:
            # Build local perimeter arc-length table `phi(v_mm)` around `phi0` (`±28 mm` along rim!)
            dphis = np.linspace(-0.36, +0.36, 91)
            phis_loc = phi0 + dphis
            xp_loc, zp_loc = self.mask_perimeter_polar(phis_loc)
            P_rim_loc = self.eval_mid_surface(xp_loc, zp_loc)
            ds_rim = np.linalg.norm(np.diff(P_rim_loc, axis=0), axis=1)
            v_cum = np.concatenate([[0.0], np.cumsum(ds_rim)])
            v_tab = v_cum - v_cum[len(dphis) // 2]  # 0 at phi0!

            # Precompute radial inward 3D arc-length table at `phi0` (`dr_frac` inward from r=1.0 -> r=0.72)
            x0, z0 = float(xp_loc[len(dphis) // 2]), float(zp_loc[len(dphis) // 2])
            rf_s = np.linspace(1.0, 0.72, 121)
            P_rad = self.eval_mid_surface(rf_s * x0, self.z_mid + rf_s * (z0 - self.z_mid))
            arc_rad = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P_rad, axis=0), axis=1))])

            def _map_uv(u_arc, v_mm, w_mm):
                ua = np.asarray(u_arc, dtype=np.float64)
                vm = np.asarray(v_mm, dtype=np.float64)
                wm = np.asarray(w_mm, dtype=np.float64)
                phi_v = np.interp(vm, v_tab, phis_loc)
                rf_u = np.interp(ua, arc_rad, rf_s)
                xe, ze = self.mask_perimeter_polar(phi_v)
                xs = rf_u * xe
                zs = self.z_mid + rf_u * (ze - self.z_mid)
                P, _, _, N = self.eval_surface_frame(xs, zs)
                return P + wm[..., None] * N

            # Low-profile rear-tucked Footman bridge seated 5.5..17.5 mm inward along the widest rear rim!
            u0, u1, vh, rc = 5.5, 17.5, 14.8, 2.2
            pts = []
            for cu, cv, a0, a1 in [
                (u1 - rc, -vh + rc, -0.5 * math.pi, 0.0),
                (u1 - rc, +vh - rc, 0.0, 0.5 * math.pi),
                (u0 + rc, +vh - rc, 0.5 * math.pi, math.pi),
                (u0 + rc, -vh + rc, math.pi, 1.5 * math.pi),
            ]:
                for k in range(8):
                    a = a0 + (a1 - a0) * (k / 8)
                    pts.append([cu + rc * math.cos(a), cv + rc * math.sin(a)])
            uv = np.array(pts, dtype=np.float64)
            if 0.5 * float(np.sum(uv[:, 0] * np.roll(uv[:, 1], -1) - np.roll(uv[:, 0], -1) * uv[:, 1])) < 0:
                uv = uv[::-1].copy()
            n = len(uv)
            du, dv = np.roll(uv[:, 0], -1) - np.roll(uv[:, 0], 1), np.roll(uv[:, 1], -1) - np.roll(uv[:, 1], 1)
            nlen = np.hypot(du, dv)
            in_u, in_v = -dv / np.maximum(nlen, 1e-12), du / np.maximum(nlen, 1e-12)
            cap_tris = np.asarray(m3d.triangulate([np.ascontiguousarray(uv, dtype=np.float64)]), dtype=np.int64)

            # Low-profile 5.1 mm inward stand-off (maximizes inner temple & jaw room for XL heads/wigs!)
            w_in = -ht
            w_prof = [(w_in - 5.1, 1.8), (w_in - 4.0, 0.7), (w_in - 0.5, 0.0), (w_in + 1.45, 0.2)]
            rings = [_map_uv(uv[:, 0] + ins * in_u, uv[:, 1] + ins * in_v, np.full(n, wv)) for wv, ins in w_prof]
            verts = np.vstack(rings)
            faces = []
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

            # Pre-slot diamond-tip `21.8 x 3.2 mm` tunnel (effortless 3/4" / 20 mm elastic threading!)
            u_vals = np.linspace(2.2, 22.0, 20)
            vw_prof = np.array([
                [-10.9, w_in - 1.65], [-9.4, w_in - 3.25], [+9.4, w_in - 3.25],
                [+10.9, w_in - 1.65], [+9.4, w_in - 0.05], [-9.4, w_in - 0.05],
            ], dtype=np.float64)
            np_p = len(vw_prof)
            rings_t = [_map_uv(np.full(np_p, ui), vw_prof[:, 0], vw_prof[:, 1]) for ui in u_vals]
            verts_t = np.vstack(rings_t)
            cs = _map_uv(np.array([u_vals[0]]), np.array([0.0]), np.array([w_in - 1.95]))
            ce = _map_uv(np.array([u_vals[-1]]), np.array([0.0]), np.array([w_in - 1.95]))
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
            bridges.append(m_bridge - mesh_to_manifold(verts_t, np.array(faces_t, dtype=np.uint32)))
        return bridges

    def build_inner_makers_mark_cutter(self, z_center: float = 148.0, shield_w_mm: float = 22.0, depth_mm: float = 0.68) -> m3d.Manifold:
        ht = self.p.half_t_mm
        img, base_w, base_h = mm_stamp.make_full_stamp_mask(px_per_mm=8.5)
        scale = shield_w_mm / 30.0
        cw, ch = base_w * scale, base_h * scale
        arr = np.asarray(img, dtype=np.float32) > 127.0
        H_px, W_px = arr.shape
        px_mm = cw / W_px
        sdf = (distance_transform_edt(arr) - distance_transform_edt(~arr)) * px_mm
        pen = np.where(sdf > 0.0, np.minimum(depth_mm, sdf * 1.0), np.maximum(-0.85, sdf * 1.25))

        x_grid = np.linspace(+0.5 * cw, -0.5 * cw, W_px)
        z_grid = np.linspace(z_center + 0.5 * ch, z_center - 0.5 * ch, H_px)
        XX, ZZ = np.meshgrid(x_grid, z_grid)
        P, _, _, N = self.eval_surface_frame(XX, ZZ)
        P_front = P + (-ht + pen)[..., None] * N
        P_back = P + (-ht - 2.4) * N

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

    def build_flat_mesh_retainer(self, poly_opening: ShpPoly, ring_w: float = 4.6, ring_t: float = 1.40) -> m3d.Manifold:
        p_in = poly_opening.buffer(+1.35, resolution=20)
        p_out = poly_opening.buffer(+1.35 + ring_w, resolution=20)
        ring = p_out.difference(p_in)
        minx, miny, maxx, maxy = ring.bounds
        cx, cy = 0.5 * (minx + maxx), 0.5 * (miny + maxy)
        return mask_buckle.extrude_beveled_slab(ring, 0.0, ring_t, ch_bot=0.0, ch_top=0.25).translate([-cx, -cy, 0.0])

    # -----------------------------------------------------------------------
    # 9. Full Anatomical Assembly & Print Orientation Helpers
    # -----------------------------------------------------------------------

    def build_mask_anatomical(self) -> Tuple[m3d.Manifold, Dict]:
        p = self.p
        print("  [1/5] Building sculpted porcelain face shell (full depth, nose, brow, eyelids, cheek dimples)...", flush=True)
        m = self.build_base_shell()

        print("  [2/5] Pre-trimming seamless-root 3D conical demon horns against inner bowl & unioning...", flush=True)
        m_cleaner = self.build_inner_bowl_cleaner()
        m_horns = (self.build_sculpted_horn(-1) + self.build_sculpted_horn(+1)) - m_cleaner
        m = m + m_horns

        print("  [3/5] Sculpting deep 3D grin cavity, 15 convex interlocking teeth & paint-guide V-grooves...", flush=True)
        grin_cutter, slit_segs = self.build_sculpted_grin_cutter()
        m = m - grin_cutter
        for pc in self.build_paint_guide_cutters():
            m = m - pc

        print("  [4/5] Cutting open 45-deg beveled winged cat-eye holes...", flush=True)
        for ec in self.build_eye_cutters():
            m = m - ec

        expected_genus = 2
        if p.include_breath_slits:
            print("  [4b] Cutting 6 hidden 30-deg louvered mouth breathing slits...", flush=True)
            for sc in self.build_louvered_breath_cutters(slit_segs):
                m = m - sc
            expected_genus += len(slit_segs)

        if p.include_makers_mark:
            print("  [4c] Debossing Primary Armorer's Shield (`COSPLAY / DAD 3D`) on inner forehead...", flush=True)
            m = m - self.build_inner_makers_mark_cutter()

        aud_pre = audit_manifold(m, "Mask_Core", expected_islands=1)
        assert aud_pre["genus"] == expected_genus, f"Expected genus {expected_genus}, got {aud_pre['genus']}"

        if p.include_straps:
            print("  [5/5] Fusing 4 pre-slotted CG-stabilized hidden Footman strap bridges (Genus Lock)...", flush=True)
            bridges = self.build_hidden_strap_bridges()
            for br in bridges:
                m = m + br
            expected_genus += len(bridges)
            aud_post = audit_manifold(m, "Mask_Final_Ergonomic", expected_islands=1)
            assert aud_post["genus"] == expected_genus, f"Genus Lock failed! Expected {expected_genus}, got {aud_post['genus']}"
            return m, aud_post

        return m, aud_pre


def orient_for_upright_print(mask_3d: m3d.Manifold, recline_deg: float = 14.0, shave_chin_mm: float = 1.45) -> m3d.Manifold:
    rad = math.radians(-recline_deg)
    c, s = math.cos(rad), math.sin(rad)
    mat = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, c, -s, 0.0], [0.0, s, c, 0.0]], dtype=np.float64)
    m_rot = mask_3d.transform(mat)
    bb = m_rot.bounding_box()
    m_c = m_rot.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2] - shave_chin_mm])
    shaver = m3d.Manifold.cube([380.0, 380.0, 30.0], center=False).translate([-190.0, -190.0, -30.0])
    return m_c - shaver


def orient_for_256_diagonal(mask_3d: m3d.Manifold, recline_deg: float = 44.0, shave_chin_mm: float = 1.45) -> m3d.Manifold:
    m1 = orient_for_upright_print(mask_3d, recline_deg=recline_deg, shave_chin_mm=shave_chin_mm)
    rad45 = math.radians(45.0)
    c, s = math.cos(rad45), math.sin(rad45)
    mat = np.array([[c, -s, 0.0, 0.0], [s, c, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]], dtype=np.float64)
    m2 = m1.transform(mat)
    bb = m2.bounding_box()
    return m2.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def audit_mannequin_fit(mask_man: m3d.Manifold) -> dict:
    man_tm = trimesh.load(str(MANNEQUIN_PATH), force="mesh")
    mask_tm = manifold_to_trimesh(mask_man)
    mv = man_tm.vertices
    face_pts = mv[(mv[:, 1] < 65.0) & (mv[:, 2] >= -38.0) & (mv[:, 2] <= 185.0)]

    landmarks = {
        "Nose_Tip":      np.array([0.0,  -28.2,  50.0]),
        "Nasion_Bridge": np.array([0.0,   -8.3,  83.8]),
        "Glabella_Brow": np.array([0.0,  -10.3, 105.0]),
        "Mid_Forehead":  np.array([0.0,   -8.0, 130.0]),
        "Mouth_Center":  np.array([0.0,  -12.3,  22.0]),
        "Chin_Front":    np.array([0.0,   -8.8, -19.7]),
        "Right_Pupil":   np.array([-32.0, +2.2,  84.0]),
        "Left_Pupil":    np.array([+32.0, +2.2,  84.0]),
    }
    ray_inter = trimesh.ray.ray_triangle.RayMeshIntersector(mask_tm)
    clearances = {}
    for lname, pt in landmarks.items():
        locs, _, _ = ray_inter.intersects_location(pt[None, :], np.array([[0.0, -1.0, 0.0]]))
        clearances[lname] = round(float(np.linalg.norm(locs - pt[None, :], axis=1).min()), 2) if len(locs) else "OPEN_WINDOW"

    m_man = mesh_to_manifold(np.asarray(man_tm.vertices, dtype=np.float64), np.asarray(man_tm.faces, dtype=np.uint32))
    inter_vol = float((m_man ^ mask_man).volume())
    kd_mask = cKDTree(mask_tm.vertices)
    dists, _ = kd_mask.query(face_pts)
    min_i = int(np.argmin(dists))
    min_global = round(float(dists[min_i]), 2)
    min_pt = [round(float(v), 1) for v in face_pts[min_i]]
    cheek_verts = mask_tm.vertices[mask_tm.vertices[:, 2] < 135.0]
    cheek_max_y = float(cheek_verts[:, 1].max())
    ear_clear = round(64.1 - cheek_max_y, 2)
    report = {
        "mannequin_collision_vol_mm3": round(inter_vol, 4),
        "global_min_face_clearance_mm": min_global,
        "global_min_pt_mm": min_pt,
        "ear_front_clearance_y_mm": ear_clear,
        "cheek_max_y_mm": round(cheek_max_y, 2),
        "landmark_clearances_mm": clearances,
    }
    print(f"  [MANNEQUIN FIT] collision={inter_vol:.4f} mm3 | min_clear={min_global:.2f} mm @ {min_pt} | ear_clear={ear_clear:+.1f} mm | pupils={clearances['Right_Pupil']}/{clearances['Left_Pupil']} | nose={clearances['Nose_Tip']} mm", flush=True)
    return report


def _center_xy_z0(m: m3d.Manifold) -> m3d.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def _export_stl(man: m3d.Manifold, path: Path, label: str, expected_islands: int = 1) -> dict:
    info = audit_manifold(man, label, expected_islands=expected_islands)
    path.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(man, path)
    info["file"] = path.name
    info["size_kb"] = round(path.stat().st_size / 1024.0, 1)
    return info


def pack_mw304a_3mf(stl_dir: Path, out_3mf: Path) -> Path:
    manifest = {
        "title": "MW_304A Jester Mask V2 (The Freak Circus) - Integrated Horns Complete Kit (256mm X1C/P1S/P2S/A1/H2S)",
        "output": str(out_3mf),
        "filaments": ["#F4F4F4", "#1C1E22"],
        "audit": True,
        "plates": [
            {
                "name": "Plate 1 - Sculpted Jester Mask V2 Integrated Horns 256mm Diag (White)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "armor_tree_brim",
                "objects": [
                    {
                        "stl": str(stl_dir / "01A_Jester_Mask_V2_IntegratedHorns_256BedDiag_mm.stl"),
                        "name": "01A_Jester_Mask_V2_Integrated_256Diag",
                        "x": 128.0,
                        "y": 128.0,
                    },
                ],
            },
            {
                "name": "Plate 2 - Flat Eye Mesh Retainers & v2.0 Side-Release Buckles (Zero Support, Black)",
                "color": "#1C1E22",
                "filament_idx": 2,
                "preset": "zero_support",
                "objects": [
                    {"stl": str(stl_dir / "03A_Buckle_Male_ClickPlug_x2_mm.stl"),          "name": "03A_Buckle_Male_1",   "x": 78.0,  "y": 52.0},
                    {"stl": str(stl_dir / "03B_Buckle_Female_2Way_Socket_x2_mm.stl"),      "name": "03B_Buckle_Female_1", "x": 178.0, "y": 52.0},
                    {"stl": str(stl_dir / "02A_Inner_Mesh_EyeRight_Flat_mm.stl"),          "name": "02A_Inner_Mesh_EyeR", "x": 78.0,  "y": 128.0},
                    {"stl": str(stl_dir / "02B_Inner_Mesh_EyeLeft_Flat_mm.stl"),           "name": "02B_Inner_Mesh_EyeL", "x": 178.0, "y": 128.0},
                    {"stl": str(stl_dir / "03A_Buckle_Male_ClickPlug_x2_mm.stl"),          "name": "03A_Buckle_Male_2",   "x": 78.0,  "y": 204.0},
                    {"stl": str(stl_dir / "03B_Buckle_Female_2Way_Socket_x2_mm.stl"),      "name": "03B_Buckle_Female_2", "x": 178.0, "y": 204.0},
                ],
            },
        ],
    }
    man_path = out_3mf.parent / "mw304a_3mf_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return pack_3mf.pack_from_manifest(man_path)


def build_mw304a(out_dir: Optional[Path] = None, do_pack_3mf: bool = True) -> Path:
    out_dir = out_dir or (find_drive_root() / "04_MakerWorld_Models" / MW_MODEL_ID)
    stl_dir = out_dir / "05_Final_STL_Under500k"
    mf_dir = out_dir / "06_Bambu_3MF_Profile"
    for d in (out_dir, stl_dir, mf_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("==========================================================================", flush=True)
    print("  Building MW_304A — Jester Mask V2 [R9 Universal Adult M–XL Gold Master]", flush=True)
    print("==========================================================================", flush=True)

    params = MaskParams()
    builder = JesterMask304A(params=params)
    m_anat, aud_anat = builder.build_mask_anatomical()
    man_fit = audit_mannequin_fit(m_anat)
    assert man_fit["mannequin_collision_vol_mm3"] < 0.01, f"Mannequin collision: {man_fit}"

    m_diag = orient_for_256_diagonal(m_anat, recline_deg=44.0, shave_chin_mm=params.bed_shave_chin_mm)
    m_upright = orient_for_upright_print(m_anat, recline_deg=14.0, shave_chin_mm=params.bed_shave_chin_mm)
    b2 = mask_buckle.build_side_release_buckle(strap_w=21.4, top_strap_hub=False)

    stl_records = [
        _export_stl(m_diag,    stl_dir / "01A_Jester_Mask_V2_IntegratedHorns_256BedDiag_mm.stl", "01A_Mask_256Diag", 1),
        _export_stl(m_upright, stl_dir / "01B_Jester_Mask_V2_IntegratedHorns_Upright_mm.stl",    "01B_Mask_Upright", 1),
        _export_stl(builder.build_flat_mesh_retainer(builder.eye_polys[-1]), stl_dir / "02A_Inner_Mesh_EyeRight_Flat_mm.stl", "02A_EyeMesh_R", 1),
        _export_stl(builder.build_flat_mesh_retainer(builder.eye_polys[+1]), stl_dir / "02B_Inner_Mesh_EyeLeft_Flat_mm.stl",  "02B_EyeMesh_L", 1),
        _export_stl(_center_xy_z0(b2["male_print"]),   stl_dir / "03A_Buckle_Male_ClickPlug_x2_mm.stl",     "03A_Buckle_Male",   1),
        _export_stl(_center_xy_z0(b2["female_print"]), stl_dir / "03B_Buckle_Female_2Way_Socket_x2_mm.stl", "03B_Buckle_Female", 1),
    ]

    diag_stl = stl_dir / "01A_Jester_Mask_V2_IntegratedHorns_256BedDiag_mm.stl"
    qa_diag = audit_prop_stl(diag_stl)
    dfam_diag = audit_dfam_part(diag_stl)
    assert qa_diag["is_closed_manifold"] and qa_diag["islands"] == 1 and dfam_diag["fits_bambu_bed"]

    out_3mf = mf_dir / "MW_304A_Jester_Mask_V2_Complete_Kit_256mm.3mf"
    if do_pack_3mf:
        pack_mw304a_3mf(stl_dir, out_3mf)

    summary = {
        "model_id": MW_MODEL_ID,
        "sculptural_champion": "R9_Universal_MXL",
        "cad_source": "100% Pure Parametric Analytical CAD + manifold3d (Zero Tripo / Zero AIGC)",
        "breathable_mouth_slits": 0,
        "hidden_strap_bridges": 4,
        "makers_mark": "COSPLAY / DAD 3D Primary Armorer's Shield (22.0 mm, inner forehead)",
        "anatomical_audit": aud_anat,
        "mannequin_fit": man_fit,
        "dfam_256_diag": dfam_diag,
        "stls": stl_records,
        "bambu_3mf": str(out_3mf) if do_pack_3mf else None,
        "params": params.to_dict(),
    }
    (out_dir / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE] MW_304A built & verified -> {out_dir}", flush=True)
    return out_dir


if __name__ == "__main__":
    no_pack = "--no-pack" in sys.argv
    build_mw304a(do_pack_3mf=not no_pack)
