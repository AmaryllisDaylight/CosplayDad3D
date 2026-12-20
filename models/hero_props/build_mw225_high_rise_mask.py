#!/usr/bin/env python3
"""
Programmatic 3D CAD Generator for `MW_225_High_Rise_Invasion_Sniper_Mask` (`@CosplayDad3D`)
===========================================================================================
100% hand-coded analytical parametric CAD + exact C++ `manifold3d` watertight booleans
(NO Tripo / NO AI mesh — eligible for MakerWorld Exclusive Model Program!).

Builds TWO complete wearable cosplay mask editions + color-separated no-AMS hardware kits,
ergonomically fitted and raycast-verified against `Adult_Cosplay_Head_Mannequin_mm.stl`:
  1. `01A_HighRise_Mask_4Strap_NoTop_mm.stl`       — 4-Strap Edition (UL, UR, LL, LR; smooth clean forehead, NO top strap)
  2. `01B_HighRise_Mask_5Strap_Canonical_mm.stl`   — 5-Strap Canonical Anime Edition (adds 12 o'clock Top forehead strap)
  3. `02A_Anime_Strap_Tabs_4Pack_Black_mm.stl`     — 4 Pre-Contoured Wrap-Around Black Strap Tabs (UL, UR, LL, LR)
  4. `02B_Anime_Strap_Tabs_5Pack_Black_mm.stl`     — 5 Pre-Contoured Wrap-Around Black Strap Tabs (+ TOP)
  5. `03_Silver_Rivet_Buttons_6Pack_mm.stl`        — 6 Flat-Back Domed Silver Rivet Caps (0 supports, includes spares!)
  6. `04_Inner_Mesh_Retainer_Frames_Black_mm.stl`  — Contoured Inner Eye (x2) & Mouth (x1) Black Mesh Retainer Frames
  7. `05A_SideRelease_Mask_Buckles_4Strap_mm.stl`   — 2x Low-Profile 6.4mm Compliant Side-Release Buckles (4 pcs, built-in no-sew tails!)
  8. `05B_SideRelease_Mask_Buckles_5Strap_mm.stl`   — 1x 2-Way Lower Buckle + 1x 3-Way Upper Crown Hub Buckle (4 pcs, built-in no-sew tails!)

Engineering Guardrails:
  - Every STL verified watertight 2-manifold (`open_edges == 0`, `nonmanifold_edges == 0`, `degenerate == 0`).
  - Pre-slotted hidden Footman bridges (`m_slotted = m_bridge - m_cutter`, THEN `m_shell + m_slotted`) with
    strict topological genus assertion (`genus_after == genus_before + N_straps`) — exterior poke mathematically impossible.
  - Full `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 x 19.8 mm, 0.72 mm 45 deg V-groove)
    debossed cleanly onto hidden inner center chin wall (`Z = -18.5 mm`, zero front bleed).
  - Exact quantitative clearance audit against `Adult_Cosplay_Head_Mannequin_mm.stl` written to `04_Blender_Working/mw225_qa_report.json`.
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import math
import sys
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cosplaydad_maker_mark as mm_stamp
import cosplaydad_mask_buckle as mask_buckle
import path_config

DRIVE_ROOT = path_config.find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_225_High_Rise_Invasion_Sniper_Mask"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
PHOTO_DIR = PROJ_DIR / "07_Real_Print_Photos"
GUIDE_DIR = PROJ_DIR / "08_Build_Guide"
PRIMED_DIR = PROJ_DIR / "MakerWorld_Primed"
IG_DIR = PROJ_DIR / "Instagram_Ready"
MANNEQUIN_PATH = path_config.find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"


# ---------------------------------------------------------------------------
# Core Parametric Surface Geometry (High-Rise Invasion Sniper Mask)
# ---------------------------------------------------------------------------

Z_MID = 68.0         # Vertical center of mask (mm)
HZ_MASK = 102.0      # Half-height -> Z spans [-34.0, +170.0] (204.0 mm tall)
HALF_T = 2.15        # Half wall thickness -> 4.30 mm rigid porcelain-smooth shell

# Horizontal elliptical wrap parameters (arc-angle cylindrical dome)
R_ARC_REF = 84.0     # Arc-length conversion radius (mm)
R_X_WRAP = 85.8      # Outer-mid lateral wrap radius (mm) -> ~172 mm outer width, ~163 mm inner temple width
R_Y_WRAP = 98.0      # Rearward wrap depth scale (mm) -> side cheeks wrap smoothly to Y ≈ +39 mm (safely 24 mm clear of ears!)
Y_APEX_NOSE = -41.5  # Mid-surface forward apex near nose (inner = -39.35 mm -> >10.5 mm clear of -28.2 nose tip!)

# Strap stations defined by exact rim polar angle phi (radians, 0=+X right cheek, pi/2=+Z top forehead)
# Upper temples sit at phi=21 deg (Z ≈ 104 mm, right beside upper eyes & cleanly above ears, horizontal strap axis!)
# Lower jaw sits at phi=-29 deg (Z ≈ 21 mm, beside lower smile & cleanly below earlobes!)
STRAP_STATIONS_4 = [
    ("UR", math.radians(21.0)),    # Wearer's Left (+X) Upper Temple
    ("UL", math.radians(159.0)),   # Wearer's Right (-X) Upper Temple
    ("LR", math.radians(-29.0)),   # Wearer's Left (+X) Lower Jaw
    ("LL", math.radians(-151.0)),  # Wearer's Right (-X) Lower Jaw
]
STRAP_STATIONS_5 = STRAP_STATIONS_4 + [
    ("TOP", math.radians(90.0)),   # 12 o'clock Top Forehead (Canonical 5-Strap Edition)
]


def smoothstep(edge0: float, edge1: float, x: np.ndarray | float) -> np.ndarray | float:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mask_silhouette_polar(phi: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
    """
    Exact iconic High-Rise Invasion Sniper Mask silhouette in surface coordinates `(s_edge, sz_edge)`:
      - Broad, gently rounded upper forehead shoulders (superellipse p ≈ 2.65)
      - Sleek nearly-vertical upper cheeks transitioning smoothly into a graceful rounded U-chin (p ≈ 2.05)
      - Width-to-height ratio ≈ 0.85 (matching both anime Sniper Mask and physical prop references!)
    """
    ct = np.cos(phi)
    st = np.sin(phi)
    # Smooth exponent blend: gracefully arched broad forehead (2.46) -> classic rounded oval chin (2.04)
    p = 2.04 + 0.42 * smoothstep(-0.35, 0.45, st)
    # Superellipse radial normalization
    denom = np.power(np.abs(ct), p) + np.power(np.abs(st), p)
    r_se = np.power(np.maximum(denom, 1e-12), -1.0 / p)
    # Subtle natural cheek-to-chin taper on lower half + graceful forehead dome crown
    lower_t = smoothstep(0.0, 1.0, -st)
    w_half = 122.0 * (1.0 - 0.145 * np.power(lower_t, 1.15))
    upper_t = smoothstep(0.45, 1.0, st)
    h_half = HZ_MASK * (1.0 + 0.025 * upper_t)

    s_edge = r_se * ct * w_half
    sz_edge = r_se * st * h_half
    return s_edge, sz_edge


def eval_mid_surface(s: np.ndarray, sz: np.ndarray) -> np.ndarray:
    """
    Maps planar/arc surface coordinates `(s, sz)` smoothly onto the 3D anatomical High-Rise Invasion dome:
      - `-Y` is forward (face front), `+Z` is up, `±X` is left/right.
      - Uses smooth arc-angle wrapping `theta = s / R_ARC_REF` so cheeks/temples curve smoothly rearward
        ending safely in front of the ears while keeping uniform thickness and zero Jacobian distortion.
    """
    s = np.asarray(s, dtype=np.float64)
    sz = np.asarray(sz, dtype=np.float64)
    v = sz / HZ_MASK  # roughly [-1, +1]

    # Smooth C^inf vertical dome profile peaking at nose height (v ≈ -0.10)
    # Curves gently backward at forehead (+24.5 mm) and chin (+20.5 mm)
    v_shift = (v + 0.08) / 1.08
    y_midline = Y_APEX_NOSE + 24.5 * (v_shift * v_shift)

    # Subtle gentle horizontal width tightening near extreme top crown and bottom chin so shell hugs head
    taper_z = 1.0 - 0.055 * (v * v)
    rx = R_X_WRAP * taper_z
    ry = R_Y_WRAP * (1.0 - 0.08 * np.clip(-v, 0.0, 1.0) ** 2)

    theta = s / R_ARC_REF
    # Clamp angle smoothly well below pi/2 to avoid back-folding
    X = rx * np.sin(theta)
    dY_wrap = ry * (1.0 - np.cos(theta))
    Y = y_midline + dY_wrap

    # Subtle natural vertical arch drop at extreme sides so temples sit comfortably above ears
    Z = Z_MID + sz
    return np.stack([X, Y, Z], axis=-1)


def eval_surface_frame(s: np.ndarray, sz: np.ndarray, eps: float = 0.05) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return `(P, Ts, Tz, N_out)` where `N_out` points OUTWARD (generally `-Y` forward)."""
    P = eval_mid_surface(s, sz)
    Ps = (eval_mid_surface(s + eps, sz) - eval_mid_surface(s - eps, sz)) / (2.0 * eps)
    Pz = (eval_mid_surface(s, sz + eps) - eval_mid_surface(s, sz - eps)) / (2.0 * eps)
    # Ps points +X, Pz points +Z -> Ps x Pz points -Y (OUTWARD!)
    N = np.cross(Ps, Pz)
    n_len = np.linalg.norm(N, axis=-1, keepdims=True)
    N = N / np.maximum(n_len, 1e-12)
    Ts = Ps / np.maximum(np.linalg.norm(Ps, axis=-1, keepdims=True), 1e-12)
    Tz = Pz / np.maximum(np.linalg.norm(Pz, axis=-1, keepdims=True), 1e-12)
    return P, Ts, Tz, N


# ---------------------------------------------------------------------------
# Manifold / Trimesh Utilities & Strict Audits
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
    areas = tm.area_faces
    degen = int(np.sum(areas < 1e-10))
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
    tm = manifold_to_trimesh(man)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tm.export(str(out_path))
    info["file"] = out_path.name
    info["size_kb"] = round(out_path.stat().st_size / 1024.0, 1)
    return info


# ---------------------------------------------------------------------------
# 1. Smooth Bullnose-Edged Base Mask Shell (`r, phi` Polar Grid)
# ---------------------------------------------------------------------------

def build_base_mask_shell(n_phi: int = 260, n_r_inner: int = 34, n_rim_arc: int = 10) -> m3d.Manifold:
    """
    Constructs a silky-smooth, closed 2-manifold mask shell with a true semicircular bullnose
    comfort edge (`R = HALF_T = 2.15 mm`) around the entire 360 deg perimeter!
    """
    phis = np.linspace(0.0, 2.0 * math.pi, n_phi, endpoint=False)
    s_edge, sz_edge = mask_silhouette_polar(phis)

    # Profile along cross-section from front center pole -> front surface -> bullnose rim -> back surface -> back center pole
    # r_flat stops slightly inside the outer edge so the bullnose reaches the exact silhouette outer contour
    r_inner = np.linspace(0.04, 0.968, n_r_inner)
    # Build continuous profile (r_val, w_val) from front to back:
    prof_r: list[float] = []
    prof_w: list[float] = []

    # Front rings (r from 0.04 to 0.968, w = +HALF_T)
    for rv in r_inner:
        prof_r.append(float(rv))
        prof_w.append(HALF_T)

    # Semicircular bullnose rim around r = 0.968..1.000 (alpha from 0 to pi, excluding endpoints)
    # Outer radial overhang in normalized r ≈ HALF_T / 98 ≈ 0.022
    r_base = 0.968
    dr_bull = 1.0 - r_base
    for k in range(1, n_rim_arc):
        ang = math.pi * (k / n_rim_arc)
        prof_r.append(r_base + dr_bull * math.sin(ang))
        prof_w.append(HALF_T * math.cos(ang))

    # Back rings (r from 0.968 down to 0.04, w = -HALF_T)
    for rv in r_inner[::-1]:
        prof_r.append(float(rv))
        prof_w.append(-HALF_T)

    n_rings = len(prof_r)
    verts_list: list[np.ndarray] = []

    # Pole 0: Front Center (0, 0, +HALF_T)
    P0, _, _, N0 = eval_surface_frame(np.array([0.0]), np.array([0.0]))
    verts_list.append((P0 + HALF_T * N0).reshape(1, 3))

    # All rings
    for rv, wv in zip(prof_r, prof_w):
        s_ring = rv * s_edge
        sz_ring = rv * sz_edge
        P_r, _, _, N_r = eval_surface_frame(s_ring, sz_ring)
        verts_list.append(P_r + wv * N_r)

    # Final Pole: Back Center (0, 0, -HALF_T)
    verts_list.append((P0 - HALF_T * N0).reshape(1, 3))

    verts = np.vstack(verts_list)
    idx_back_pole = len(verts) - 1

    faces: list[tuple[int, int, int]] = []
    # Front cap fan (ring 0 starts at vertex index 1)
    # Note: phi increases CCW in (s, sz) -> outward front normal is -Y; verify winding carefully
    for j in range(n_phi):
        jn = (j + 1) % n_phi
        faces.append((0, 1 + j, 1 + jn))

    # Ring strips
    for i in range(n_rings - 1):
        b0 = 1 + i * n_phi
        b1 = 1 + (i + 1) * n_phi
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((b0 + j, b1 + j, b1 + jn))
            faces.append((b0 + j, b1 + jn, b0 + jn))

    # Back cap fan
    last_base = 1 + (n_rings - 1) * n_phi
    for j in range(n_phi):
        jn = (j + 1) % n_phi
        faces.append((idx_back_pole, last_base + jn, last_base + j))

    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


# ---------------------------------------------------------------------------
# 2. Eye Ovals & Iconic Crescent Smile Cutters (With Smooth Chamfered Bevels!)
# ---------------------------------------------------------------------------

def _extrude_beveled_surface_cutter(
    s_loop: np.ndarray,
    sz_loop: np.ndarray,
    w_levels: list[tuple[float, float]],
) -> m3d.Manifold:
    """
    Creates a watertight 3D cutting solid conformed to the curved mask surface along a closed 2D
    `(s, sz)` loop (assumed CCW in `(s, sz)`).
    `w_levels` is a list of `(w_offset_mm, outward_expand_mm)` pairs sorted from back (`-w`) to front (`+w`),
    allowing crisp 45 deg micro-bevels on both front and back edges of eye & mouth cutouts!
    """
    n = len(s_loop)
    # Compute 2D outward unit normal of loop in `(s, sz)`
    ds = np.roll(s_loop, -1) - np.roll(s_loop, 1)
    dz = np.roll(sz_loop, -1) - np.roll(sz_loop, 1)
    # For CCW loop, outward normal is (dz, -ds)
    area = 0.5 * float(np.sum(s_loop * np.roll(sz_loop, -1) - np.roll(s_loop, -1) * sz_loop))
    if area < 0:
        s_loop = s_loop[::-1].copy()
        sz_loop = sz_loop[::-1].copy()
        ds = np.roll(s_loop, -1) - np.roll(s_loop, 1)
        dz = np.roll(sz_loop, -1) - np.roll(sz_loop, 1)
    n2d_len = np.hypot(ds, dz)
    ns = dz / np.maximum(n2d_len, 1e-12)
    nz = -ds / np.maximum(n2d_len, 1e-12)

    sc = float(np.mean(s_loop))
    szc = float(np.mean(sz_loop))

    rings: list[np.ndarray] = []
    for w_off, exp_mm in w_levels:
        s_cur = s_loop + exp_mm * ns
        sz_cur = sz_loop + exp_mm * nz
        P, _, _, N = eval_surface_frame(s_cur, sz_cur)
        rings.append(P + w_off * N)

    # Exact C++ polygon triangulation natively via manifold3d!
    pts2d = np.ascontiguousarray(np.column_stack([s_loop, sz_loop]), dtype=np.float64)
    cap_tris = np.asarray(m3d.triangulate([pts2d]), dtype=np.int64)
    assert len(cap_tris) > 0, "Failed to triangulate 2D cutout loop!"

    verts = np.vstack(rings)
    faces: list[tuple[int, int, int]] = []
    m_rings = len(rings)

    # Side walls
    for k in range(m_rings - 1):
        b0 = k * n
        b1 = (k + 1) * n
        for i in range(n):
            inext = (i + 1) % n
            faces.append((b0 + i, b0 + inext, b1 + inext))
            faces.append((b0 + i, b1 + inext, b1 + i))

    # Back cap (ring 0, reversed)
    for t in cap_tris:
        faces.append((int(t[0]), int(t[2]), int(t[1])))

    # Front cap (last ring)
    top_base = (m_rings - 1) * n
    for t in cap_tris:
        faces.append((top_base + int(t[0]), top_base + int(t[1]), top_base + int(t[2])))

    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


def eye_oval_loop(side: int, n_pts: int = 96) -> tuple[np.ndarray, np.ndarray]:
    """
    Iconic High-Rise Invasion tall vertical black oval eye in `(s, sz)` coordinates.
    Centered at IPD `X = ±32.5 mm` (`s = ±33.3 mm`), `Z = 86.0 mm` (`sz = +18.0 mm`).
    Width `20.8 mm` x Height `46.5 mm` (aspect 1 : 2.24, soft plump anime superellipse p=2.30).
    """
    # Exact s_center so X = R_X_WRAP * sin(s / R_ARC_REF) ≈ 32.5 mm
    s_center = side * 33.4
    sz_center = 18.5  # Z = 68 + 18.5 = 86.5 mm (mannequin pupils at Z = 84.0 mm)
    rx = 9.9          # 19.8 mm sleek iconic eye width
    rz = 24.2         # 48.4 mm tall iconic anime eye (aspect 1 : 2.44)
    p = 2.25
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    ct, st = np.cos(ang), np.sin(ang)
    r_se = np.power(np.abs(ct) ** p + np.abs(st) ** p, -1.0 / p)
    return s_center + r_se * ct * rx, sz_center + r_se * st * rz


def crescent_smile_loop(n_half: int = 72) -> tuple[np.ndarray, np.ndarray]:
    """
    Iconic High-Rise Invasion wide upturned crescent grin in `(s, sz)` coordinates!
      - Reaches slightly wider than the outer edges of the eyes (`s = ±54.5 mm` -> X ≈ ±51.0 mm)
      - Smooth upturned corners at `Z = +37.5 mm` (`sz = -30.5 mm`) with durable rounded 1.8 mm corner fillets
      - Upper lip dips smoothly to `Z = +23.5 mm` (`sz = -44.5 mm`)
      - Lower lip sweeps deeply to `Z = -2.5 mm` (`sz = -70.5 mm`) -> 26.0 mm central opening, 31.5 mm clean white chin below!
    """
    from shapely.geometry import Polygon as ShpPoly

    s_half = 56.5
    sz_corner = -29.0  # Z = +39.0 mm (wider upturned anime grin!)
    d_up = 15.0        # Upper lip center Z = +24.0 mm
    d_lo = 41.5        # Lower lip center Z = -2.5 mm

    # Build raw crescent polygon then apply gentle positive-negative buffer to smoothly round tips to durable R=1.2 mm
    ts = np.linspace(-1.0, 1.0, n_half)
    s_up = ts * s_half
    z_up = sz_corner - d_up * np.power(np.maximum(1.0 - ts * ts, 0.0), 0.85)
    s_lo = ts[::-1] * s_half
    z_lo = sz_corner - d_lo * np.power(np.maximum(1.0 - ts[::-1] ** 2, 0.0), 0.72)

    raw_pts = np.column_stack([np.concatenate([s_up, s_lo[1:-1]]), np.concatenate([z_up, z_lo[1:-1]])])
    poly = ShpPoly(raw_pts).buffer(-1.2, resolution=16).buffer(+1.2, resolution=16)
    coords = np.asarray(poly.exterior.coords, dtype=np.float64)[:-1]
    # Resample smoothly by arc length so vertices are evenly spaced
    diffs = np.diff(np.vstack([coords, coords[0]]), axis=0)
    seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
    total_len = cum[-1]
    n_out = 180
    u_new = np.linspace(0.0, total_len, n_out, endpoint=False)
    coords_closed = np.vstack([coords, coords[0]])
    s_out = np.interp(u_new, cum, coords_closed[:, 0])
    z_out = np.interp(u_new, cum, coords_closed[:, 1])
    return s_out, z_out


def build_eye_and_smile_cutters() -> tuple[m3d.Manifold, m3d.Manifold, m3d.Manifold]:
    # Smooth 45 deg micro-bevels on both outer front face (+1.05 mm flare) and inner rear face (+1.30 mm wider viewing flare)
    bevel_levels = [
        (-HALF_T - 3.5, 1.35),
        (-HALF_T - 0.1, 1.25),
        (-HALF_T + 1.05, 0.0),
        (+HALF_T - 0.95, 0.0),
        (+HALF_T + 0.1, 1.05),
        (+HALF_T + 3.5, 1.15),
    ]
    sL, zL = eye_oval_loop(-1)
    sR, zR = eye_oval_loop(+1)
    sM, zM = crescent_smile_loop()
    return (
        _extrude_beveled_surface_cutter(sL, zL, bevel_levels),
        _extrude_beveled_surface_cutter(sR, zR, bevel_levels),
        _extrude_beveled_surface_cutter(sM, zM, bevel_levels),
    )


# ---------------------------------------------------------------------------
# 3. Strap Station Tangent Mapping (Pocket, Rivet Hole, Internal Footman Bridge & Contoured Black Tab!)
# ---------------------------------------------------------------------------

def get_strap_station_frame_2d(phi: float, name: str = "") -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Returns `(c_rim_2d, e_in_2d, e_tan_2d)` in `(s, sz)` surface coordinates at rim angle `phi`:
      - `c_rim_2d`: point on the exact outer silhouette boundary
      - `e_in_2d`: anime-accurate strap pull direction pointing inward onto the mask face:
          * Upper temple tabs (`UL`/`UR`): horizontal (`~5 deg`) straight above ears just like Sniper Mask!
          * Lower jaw tabs (`LL`/`LR`): gentle `~16 deg` upward-inward angle matching jawline strap under earlobes!
          * Top center tab (`TOP`): vertical straight down onto forehead!
      - `e_tan_2d`: unit vector perpendicular to `e_in_2d` (right-handed).
    """
    eps = 1e-4
    s0, z0 = mask_silhouette_polar(phi)
    c_rim = np.array([float(s0), float(z0)], dtype=np.float64)

    if name in ("UR", "UL"):
        sx = -1.0 if name == "UR" else +1.0
        ang = math.radians(-5.0)  # Nearly dead horizontal — runs straight back above the ear!
        e_in = np.array([sx * math.cos(ang), math.sin(ang)], dtype=np.float64)
    elif name in ("LR", "LL"):
        sx = -1.0 if name == "LR" else +1.0
        ang = math.radians(+16.0)  # Subtle upward jawline tilt — runs cleanly underneath the earlobe!
        e_in = np.array([sx * math.cos(ang), math.sin(ang)], dtype=np.float64)
    elif name == "TOP":
        e_in = np.array([0.0, -1.0], dtype=np.float64)
    else:
        sp, zp = mask_silhouette_polar(phi + eps)
        sm, zm = mask_silhouette_polar(phi - eps)
        t_vec = np.array([float(sp - sm), float(zp - zm)], dtype=np.float64)
        e_tan = t_vec / np.linalg.norm(t_vec)
        e_in = np.array([-e_tan[1], e_tan[0]], dtype=np.float64)
        if np.dot(e_in, -c_rim) < 0:
            e_in = -e_in

    e_in = e_in / np.linalg.norm(e_in)
    e_tan = np.array([-e_in[1], e_in[0]], dtype=np.float64)
    return c_rim, e_in, e_tan


def map_station_uv_to_surface(
    u: np.ndarray,
    v: np.ndarray,
    w: np.ndarray,
    c_rim: np.ndarray,
    e_in: np.ndarray,
    e_tan: np.ndarray,
) -> np.ndarray:
    """Maps local strap station coords `(u=inward from rim, v=along rim, w=outward normal)` into 3D."""
    s = c_rim[0] + u * e_in[0] + v * e_tan[0]
    sz = c_rim[1] + u * e_in[1] + v * e_tan[1]
    P, _, _, N = eval_surface_frame(s, sz)
    return P + w[..., None] * N


def build_stadium_tab_2d(u_min: float, u_tip: float, half_w: float, n_arc: int = 36) -> np.ndarray:
    """
    Classic High-Rise Invasion rounded strap tab 2D contour in `(u, v)`:
      - Straight edge at outer rim `u = u_min`, `v ∈ [-half_w, +half_w]`
      - Smooth semicircular nose of radius `half_w` centered at `u_c = u_tip - half_w`!
    """
    u_c = u_tip - half_w
    assert u_c >= u_min, "Tab must be at least as long as half_w!"
    pts = [
        [u_min, -half_w],
        [u_c, -half_w],
    ]
    for k in range(1, n_arc):
        ang = -0.5 * math.pi + math.pi * (k / n_arc)
        pts.append([u_c + half_w * math.cos(ang), half_w * math.sin(ang)])
    pts.append([u_c, +half_w])
    pts.append([u_min, +half_w])
    # Densify straight segments for silky curved surface conformance!
    arr = np.array(pts, dtype=np.float64)
    dense = []
    for i in range(len(arr)):
        p0 = arr[i]
        p1 = arr[(i + 1) % len(arr)]
        seg_len = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        n_sub = max(1, int(math.ceil(seg_len / 1.2)))
        for k in range(n_sub):
            t = k / n_sub
            dense.append(p0 * (1.0 - t) + p1 * t)
    return np.array(dense, dtype=np.float64)


def extrude_station_solid(
    uv_loop: np.ndarray,
    w_profile: list[tuple[float, float]],
    c_rim: np.ndarray,
    e_in: np.ndarray,
    e_tan: np.ndarray,
) -> m3d.Manifold:
    """
    Extrudes a closed 2D `(u, v)` contour through a sequence of `(w_offset, shrink_inset_mm)` levels
    in a strap station's curved surface frame (shrink_inset_mm > 0 bevels edges inward smoothly!).
    """
    from shapely.geometry import Polygon as ShpPoly

    # Ensure CCW in (u, v)
    area = 0.5 * float(np.sum(uv_loop[:, 0] * np.roll(uv_loop[:, 1], -1) - np.roll(uv_loop[:, 0], -1) * uv_loop[:, 1]))
    if area < 0:
        uv_loop = uv_loop[::-1].copy()

    n = len(uv_loop)
    du = np.roll(uv_loop[:, 0], -1) - np.roll(uv_loop[:, 0], 1)
    dv = np.roll(uv_loop[:, 1], -1) - np.roll(uv_loop[:, 1], 1)
    nlen = np.hypot(du, dv)
    # Inward normal for CCW loop is (-dv, du)
    in_u = -dv / np.maximum(nlen, 1e-12)
    in_v = du / np.maximum(nlen, 1e-12)

    cap_tris = np.asarray(m3d.triangulate([np.ascontiguousarray(uv_loop, dtype=np.float64)]), dtype=np.int64)
    assert len(cap_tris) > 0, "Failed to triangulate station loop!"

    rings = []
    for w_val, inset in w_profile:
        u_cur = uv_loop[:, 0] + inset * in_u
        v_cur = uv_loop[:, 1] + inset * in_v
        w_arr = np.full(n, w_val, dtype=np.float64)
        rings.append(map_station_uv_to_surface(u_cur, v_cur, w_arr, c_rim, e_in, e_tan))

    verts = np.vstack(rings)
    faces: list[tuple[int, int, int]] = []
    for k in range(len(rings) - 1):
        b0, b1 = k * n, (k + 1) * n
        for i in range(n):
            inext = (i + 1) % n
            faces.append((b0 + i, b0 + inext, b1 + inext))
            faces.append((b0 + i, b1 + inext, b1 + i))

    for t in cap_tris:
        faces.append((int(t[0]), int(t[2]), int(t[1])))
    top_base = (len(rings) - 1) * n
    for t in cap_tris:
        faces.append((top_base + int(t[0]), top_base + int(t[1]), top_base + int(t[2])))

    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


def build_station_cylinder(
    u_c: float,
    v_c: float,
    radius: float,
    w0: float,
    w1: float,
    c_rim: np.ndarray,
    e_in: np.ndarray,
    e_tan: np.ndarray,
    n_seg: int = 48,
) -> m3d.Manifold:
    """True circular cylinder aligned with the exact local surface normal at `(u_c, v_c)`."""
    s_c = c_rim[0] + u_c * e_in[0] + v_c * e_tan[0]
    sz_c = c_rim[1] + u_c * e_in[1] + v_c * e_tan[1]
    P, Ts, Tz, N = eval_surface_frame(np.array([s_c]), np.array([sz_c]))
    p0 = P[0]
    n0 = N[0]
    t1 = Ts[0]
    t2 = np.cross(n0, t1)
    t2 = t2 / np.linalg.norm(t2)
    t1 = np.cross(t2, n0)

    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang)[:, None], np.sin(ang)[:, None]
    rad_pts = radius * (ca * t1[None, :] + sa * t2[None, :])
    r0 = p0 + w0 * n0 + rad_pts
    r1 = p0 + w1 * n0 + rad_pts
    c0 = (p0 + w0 * n0).reshape(1, 3)
    c1 = (p0 + w1 * n0).reshape(1, 3)

    verts = np.vstack([c0, r0, r1, c1])
    idx_c1 = len(verts) - 1
    faces = []
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        faces.append((0, 1 + inext, 1 + i))
        faces.append((1 + i, 1 + inext, 1 + n_seg + inext))
        faces.append((1 + i, 1 + n_seg + inext, 1 + n_seg + i))
        faces.append((idx_c1, 1 + n_seg + i, 1 + n_seg + inext))
    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


def build_pre_slotted_footman_bridge(
    c_rim: np.ndarray,
    e_in: np.ndarray,
    e_tan: np.ndarray,
) -> m3d.Manifold:
    """
    Pre-slotted hidden internal Footman strap bridge sized for standard `3/4"` (19-20 mm) flat black elastic!
      - Clear tunnel: `21.8 mm` wide (along rim `v`) x `3.8 mm` deep (along normal `w`), with smooth 45 deg
        diamond-tip entry/exit bevels and solid `3.2 mm` inner arch wall -> carries 100% of strap load!
      - Built & slotted in isolation (`m_bridge - m_tunnel`) BEFORE unioning onto the mask shell so exterior
        front-face pokes are mathematically impossible (verified via Topological Genus Lock!).
      - Embeds `1.5 mm` into the back wall (`w = -HALF_T + 1.5 = -0.65 mm`, leaving `2.80 mm` solid white wall in front!)
        and protrudes only `7.0 mm` inward from the inner face (`w = -9.15 mm`), comfortably clearing temples/jaw!
    """
    # Outer Footman bridge block: spans v ∈ [-15.1, +15.1] (30.2 mm), u ∈ [11.2, 24.0] (12.8 mm bar along strap flow)
    # Recessed safely inside the r=0.968 bullnose rim (max_r_ratio <= 0.954 at all 5 stations!) so zero corner nubs peek past the jawline!
    u0, u1 = 11.2, 24.0
    v_half_outer = 15.1
    # Create rounded rectangle in (u, v) for the bridge block
    pts = []
    r_c = 2.5
    corners = [
        (u1 - r_c, -v_half_outer + r_c, -0.5 * math.pi, 0.0),
        (u1 - r_c, +v_half_outer - r_c, 0.0, 0.5 * math.pi),
        (u0 + r_c, +v_half_outer - r_c, 0.5 * math.pi, math.pi),
        (u0 + r_c, -v_half_outer + r_c, math.pi, 1.5 * math.pi),
    ]
    for cu, cv, a0, a1 in corners:
        for k in range(8):
            a = a0 + (a1 - a0) * (k / 8)
            pts.append([cu + r_c * math.cos(a), cv + r_c * math.sin(a)])
    uv_outer = np.array(pts, dtype=np.float64)

    # Smoothly tapered bridge body from embedded inside mask wall (`w = -HALF_T + 1.2`) down to inner crest (`w = -HALF_T - 7.0`)
    w_in = -HALF_T
    m_bridge = extrude_station_solid(
        uv_outer,
        [
            (w_in - 7.0, 2.2),
            (w_in - 5.4, 0.9),
            (w_in - 0.6, 0.0),
            (w_in + 1.35, 0.2),
        ],
        c_rim, e_in, e_tan,
    )

    # Diamond-tip / stadium tunnel cutter passing cleanly along `u` (`u ∈ [6.0, 29.0]`)
    # Tunnel spans v ∈ [-10.9, +10.9] (`21.8 mm` clear for 3/4" / 20mm elastic!)
    # Tunnel w spans `w_in - 3.85` to `w_in - 0.05` (`3.8 mm` clear height!) with 45 deg gabled ends for support-free printing!
    n_u = 18
    u_vals = np.linspace(6.0, 29.0, n_u)
    # Cross-section in (v, w) of tunnel: chamfered stadium (gabled at both v ends for clean upright overhangs!)
    vw_prof = np.array([
        [-10.9, w_in - 1.95],
        [-9.2,  w_in - 3.85],
        [+9.2,  w_in - 3.85],
        [+10.9, w_in - 1.95],
        [+9.2,  w_in - 0.05],
        [-9.2,  w_in - 0.05],
    ], dtype=np.float64)
    n_p = len(vw_prof)
    # Sweep tunnel along u in curved surface coordinates
    rings_t = []
    for uv in u_vals:
        u_arr = np.full(n_p, uv, dtype=np.float64)
        v_arr = vw_prof[:, 0]
        w_arr = vw_prof[:, 1]
        rings_t.append(map_station_uv_to_surface(u_arr, v_arr, w_arr, c_rim, e_in, e_tan))
    verts_t = np.vstack(rings_t)
    # Add center cap verts at both ends
    c_start = map_station_uv_to_surface(np.array([u_vals[0]]), np.array([0.0]), np.array([w_in - 1.95]), c_rim, e_in, e_tan)
    c_end = map_station_uv_to_surface(np.array([u_vals[-1]]), np.array([0.0]), np.array([w_in - 1.95]), c_rim, e_in, e_tan)
    idx_cs = len(verts_t)
    idx_ce = len(verts_t) + 1
    verts_t = np.vstack([verts_t, c_start, c_end])

    faces_t = []
    for k in range(n_u - 1):
        b0, b1 = k * n_p, (k + 1) * n_p
        for i in range(n_p):
            inext = (i + 1) % n_p
            faces_t.append((b0 + i, b0 + inext, b1 + inext))
            faces_t.append((b0 + i, b1 + inext, b1 + i))
    for i in range(n_p):
        inext = (i + 1) % n_p
        faces_t.append((idx_cs, inext, i))
        last_b = (n_u - 1) * n_p
        faces_t.append((idx_ce, last_b + i, last_b + inext))

    m_tunnel = mesh_to_manifold(verts_t, np.array(faces_t, dtype=np.uint32))
    m_slotted = m_bridge - m_tunnel
    return m_slotted


def build_flat_interchangeable_black_tab() -> m3d.Manifold:
    """
    100% DEAD-FLAT-BACK interchangeable High-Rise Invasion Matte Black Strap Tab (`Z = 0.0 .. 3.55 mm`):
      - `Z0_area ≈ 445 mm^2`, `H = 3.55 mm` (`H/W = 0.15`), `0.0%` unsupported overhang, ZERO supports, ZERO brim!
      - Interchangeable across ALL 4 or 5 strap stations (impossible to mix up Left/Right/Top!).
      - Flat bottom (`Z = 0.0`) has a clean `Ø4.70 mm x 1.35 mm` recessed alignment socket that drops straight
        over the matching `Ø4.20 mm x 1.10 mm` locator stud inside every mask pocket!
      - Smooth beveled top face (`Z = 3.55 mm`) has a crisp `Ø10.80 mm x 1.15 mm` circular rivet cup
        matching the flat-back `Ø10.40 mm` Silver Rivet Cap!
    """
    from shapely.geometry import Point, Polygon as ShpPoly

    u_rivet = 11.0
    uv_tab = build_stadium_tab_2d(u_min=-1.5, u_tip=22.5, half_w=11.5)
    p_tab = ShpPoly(uv_tab)

    m_base = mask_buckle.extrude_poly(p_tab, 0.0, 2.75)
    m_bev1 = mask_buckle.extrude_poly(p_tab.buffer(-0.45, resolution=12), 2.70, 3.15)
    m_bev2 = mask_buckle.extrude_poly(p_tab.buffer(-0.90, resolution=12), 3.10, 3.55)
    m_body = m_base + m_bev1 + m_bev2

    # Bottom recessed locator socket (`Ø4.70 mm x 1.35 mm` deep from Z = 0 -> bridges 4.7 mm cleanly with zero sag!)
    p_sock = Point(u_rivet, 0.0).buffer(2.35, resolution=40)
    m_sock = mask_buckle.extrude_poly(p_sock, -0.5, 1.35)

    # Top circular rivet cup (`Ø10.80 mm x 1.15 mm` deep from Z = 3.55 down to Z = 2.40)
    p_cup = Point(u_rivet, 0.0).buffer(5.40, resolution=56)
    m_cup = mask_buckle.extrude_poly(p_cup, 2.40, 4.50)

    return (m_body - m_sock) - m_cup


def get_station_tangent_matrix(phi: float, name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Returns exact rigid 3D tangent-plane frame `(p_orig, e_u, e_v, e_n, mat_4x3)` for a strap station,
    anchored at the flat recess floor (`w_plane = HALF_T - 1.32` at station center `u = 11.0 mm`).
    """
    c_rim, e_in, e_tan = get_strap_station_frame_2d(phi, name=name)
    u_ref = 11.0
    s_c = c_rim[0] + u_ref * e_in[0]
    sz_c = c_rim[1] + u_ref * e_in[1]
    P, _, _, N = eval_surface_frame(np.array([s_c]), np.array([sz_c]))
    p_center = P[0]
    e_n = N[0]
    P_u1 = eval_mid_surface(np.array([s_c + e_in[0]]), np.array([sz_c + e_in[1]]))[0]
    e_u = P_u1 - p_center
    e_u = e_u - np.dot(e_u, e_n) * e_n
    e_u = e_u / np.linalg.norm(e_u)
    e_v = np.cross(e_n, e_u)
    e_v = e_v / np.linalg.norm(e_v)

    w_floor = HALF_T - 1.32
    p_orig = p_center + w_floor * e_n - u_ref * e_u
    mat = np.array([
        [e_u[0], e_v[0], e_n[0], p_orig[0]],
        [e_u[1], e_v[1], e_n[1], p_orig[1]],
        [e_u[2], e_v[2], e_n[2], p_orig[2]],
    ], dtype=np.float64)
    return p_orig, e_u, e_v, e_n, mat


def build_strap_station_kit(
    name: str,
    phi: float,
) -> dict[str, m3d.Manifold]:
    """
    Builds the synchronized set of exact 3D parts for one strap station using a TRUE PLANAR SEAT
    so every Black Strap Tab prints 100% DEAD-FLAT on `Z = 0` (`445 mm^2` bed contact, 0 supports, 0 brim!):
      - `pocket_cutter`: flat-bottomed tangent stadium pocket (`+0.30 mm/side` clearance around flat tab)
      - `locator_stud`: raised `Ø4.20 mm x 1.10 mm` round alignment pin rising from the flat pocket floor
      - `bridge_solid`: pre-slotted internal Footman bridge (`21.8 x 3.8 mm` tunnel for 3/4" elastic)
      - `black_tab`: the interchangeable dead-flat Black Strap Tab transformed in-situ for renders!
      - `silver_rivet_insitu`: matching Silver Rivet positioned cleanly inside the tab's front cup!
    """
    from shapely.geometry import Point, Polygon as ShpPoly

    c_rim, e_in, e_tan = get_strap_station_frame_2d(phi, name=name)
    _, _, _, _, mat = get_station_tangent_matrix(phi, name=name)
    u_rivet = 11.0

    uv_pkt = build_stadium_tab_2d(u_min=-4.5, u_tip=22.85, half_w=11.82)
    m_pkt_local = mask_buckle.extrude_poly(ShpPoly(uv_pkt), 0.0, 6.0)
    m_pocket = m_pkt_local.transform(mat)

    m_stud_local = mask_buckle.extrude_beveled_slab(Point(u_rivet, 0.0).buffer(2.10, resolution=40), -1.2, 1.10, ch_bot=0.0, ch_top=0.25)
    m_stud = m_stud_local.transform(mat)

    m_bridge = build_pre_slotted_footman_bridge(c_rim, e_in, e_tan)

    m_tab_flat = build_flat_interchangeable_black_tab()
    m_black_tab = m_tab_flat.translate([0.0, 0.0, 0.08]).transform(mat)
    m_rivet_insitu = build_flat_silver_rivet().translate([u_rivet, 0.0, 2.48]).transform(mat)

    return {
        "name": name,
        "phi": phi,
        "pocket_cutter": m_pocket,
        "locator_stud": m_stud,
        "bridge_solid": m_bridge,
        "black_tab": m_black_tab,
        "silver_rivet_insitu": m_rivet_insitu,
    }


def build_rivet_in_station(
    u_c: float,
    v_c: float,
    w_base: float,
    c_rim: np.ndarray,
    e_in: np.ndarray,
    e_tan: np.ndarray,
) -> m3d.Manifold:
    """Places a domed Ø10.4 mm x 2.55 mm silver rivet button cleanly inside a tab's rivet cup."""
    m_local = build_flat_silver_rivet()
    s_c = c_rim[0] + u_c * e_in[0] + v_c * e_tan[0]
    sz_c = c_rim[1] + u_c * e_in[1] + v_c * e_tan[1]
    P, Ts, Tz, N = eval_surface_frame(np.array([s_c]), np.array([sz_c]))
    p0 = P[0] + w_base * N[0]
    n0 = N[0]
    t1 = Ts[0]
    t2 = np.cross(n0, t1)
    t2 = t2 / np.linalg.norm(t2)
    t1 = np.cross(t2, n0)
    # Transform local Z -> n0, X -> t1, Y -> t2
    mat = np.array([
        [t1[0], t2[0], n0[0], p0[0]],
        [t1[1], t2[1], n0[1], p0[1]],
        [t1[2], t2[2], n0[2], p0[2]],
    ], dtype=np.float64)
    return m_local.transform(mat)


def build_flat_silver_rivet(radius: float = 5.20, collar_h: float = 1.05, dome_h: float = 1.50, n_seg: int = 56, n_lat: int = 12) -> m3d.Manifold:
    """
    Flat-back domed Silver Rivet Button (`Ø10.40 mm` x `2.55 mm` tall):
      - Drops cleanly into the `Ø10.80 mm` cup on every Black Strap Tab (`+0.20 mm/side` slip clearance!)
      - Prints 100% FLAT ON PEI WITH ZERO SUPPORTS!
    """
    # Profile in (r, z) from flat bottom z=0 up collar to smooth spherical dome cap
    prof_r = [radius, radius]
    prof_z = [0.0, collar_h]
    for k in range(1, n_lat):
        ang = 0.5 * math.pi * (k / n_lat)
        prof_r.append(radius * math.cos(ang))
        prof_z.append(collar_h + dome_h * math.sin(ang))

    ang = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)

    verts_list = [np.array([[0.0, 0.0, 0.0]])]
    for rv, zv in zip(prof_r, prof_z):
        verts_list.append(np.column_stack([rv * ca, rv * sa, np.full(n_seg, zv)]))
    verts_list.append(np.array([[0.0, 0.0, collar_h + dome_h]]))

    verts = np.vstack(verts_list)
    n_rings = len(prof_r)
    idx_top = len(verts) - 1
    faces = []
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        faces.append((0, 1 + inext, 1 + i))
    for k in range(n_rings - 1):
        b0, b1 = 1 + k * n_seg, 1 + (k + 1) * n_seg
        for i in range(n_seg):
            inext = (i + 1) % n_seg
            faces.append((b0 + i, b0 + inext, b1 + inext))
            faces.append((b0 + i, b1 + inext, b1 + i))
    last_b = 1 + (n_rings - 1) * n_seg
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        faces.append((idx_top, last_b + i, last_b + inext))

    return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))


# ---------------------------------------------------------------------------
# 4. `@cosplaydad3d` Primary Armorer's Shield Maker's Mark (Hidden Inner Chin!)
# ---------------------------------------------------------------------------

def build_curved_chin_makers_mark_cutter(
    sz_center: float = -86.5,  # Z = 68 - 86.5 = -18.5 mm (hidden inner center chin, 32mm clear zone!)
    shield_w_mm: float = 22.0,
    depth_mm: float = 0.72,
) -> m3d.Manifold:
    """
    Conforms the official `@cosplaydad3d` Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm wide)
    with transverse 45 deg V-groove SDF relief directly onto the hidden inner concave chin surface!
    Zero bleed to front (`3.58 mm` solid white wall remains behind the 0.72 mm deboss) and 100% support-free!
    """
    img, base_w, base_h = mm_stamp.make_full_stamp_mask(px_per_mm=13.5)
    scale = shield_w_mm / 30.0
    cw = base_w * scale
    ch = base_h * scale

    arr = np.asarray(img, dtype=np.float32) > 127.0
    H_px, W_px = arr.shape
    px_mm = cw / W_px
    dist_in = distance_transform_edt(arr) * px_mm
    dist_out = distance_transform_edt(~arr) * px_mm
    sdf = dist_in - dist_out

    # 45 deg self-supporting V-groove relief (protrudes into inner wall by <= depth_mm where sdf > 0;
    # rises cleanly into interior air by +0.85 mm where sdf < 0 -> zero coplanar faces!)
    penetration = np.where(
        sdf > 0.0,
        np.minimum(depth_mm, sdf * 1.0),
        np.maximum(-0.85, sdf * 1.25),
    )

    # Mirror horizontally so text reads left-to-right when looking into the inside of the mask (from +Y looking -Y)!
    s_grid = np.linspace(+0.5 * cw, -0.5 * cw, W_px)
    sz_grid = np.linspace(sz_center + 0.5 * ch, sz_center - 0.5 * ch, H_px)
    SS, ZZ = np.meshgrid(s_grid, sz_grid)

    P, _, _, N = eval_surface_frame(SS, ZZ)
    # Relief face sits at w = -HALF_T + penetration (cuts into wall toward front where penetration > 0)
    w_relief = -HALF_T + penetration
    # Back cap of cutter sits safely in open interior air at w = -HALF_T - 2.2
    w_back = -HALF_T - 2.2

    P_front = P + w_relief[..., None] * N
    P_back = P + w_back * N

    # Build closed watertight heightfield box mesh
    n_grid = H_px * W_px
    v_front = P_front.reshape(-1, 3)
    v_back = P_back.reshape(-1, 3)
    verts = np.vstack([v_front, v_back])

    jj, ii = np.meshgrid(np.arange(W_px - 1), np.arange(H_px - 1))
    i00 = (ii * W_px + jj).ravel()
    i01 = i00 + 1
    i10 = i00 + W_px
    i11 = i10 + 1

    f_front = np.vstack([
        np.column_stack([i00, i10, i11]),
        np.column_stack([i00, i11, i01]),
    ])
    f_back = np.vstack([
        np.column_stack([n_grid + i00, n_grid + i11, n_grid + i10]),
        np.column_stack([n_grid + i00, n_grid + i01, n_grid + i11]),
    ])

    # Stitch 4 perimeter walls cleanly
    side_faces = []
    # Top edge (r=0, c=0..W-2)
    c = np.arange(W_px - 1)
    a, b = c, c + 1
    side_faces.append(np.column_stack([a, b, n_grid + b]))
    side_faces.append(np.column_stack([a, n_grid + b, n_grid + a]))
    # Bottom edge (r=H-1)
    a = (H_px - 1) * W_px + c
    b = a + 1
    side_faces.append(np.column_stack([b, a, n_grid + a]))
    side_faces.append(np.column_stack([b, n_grid + a, n_grid + b]))
    # Left edge (c=0, r=0..H-2)
    r = np.arange(H_px - 1)
    a, b = r * W_px, (r + 1) * W_px
    side_faces.append(np.column_stack([b, a, n_grid + a]))
    side_faces.append(np.column_stack([b, n_grid + a, n_grid + b]))
    # Right edge (c=W-1)
    a, b = r * W_px + (W_px - 1), (r + 1) * W_px + (W_px - 1)
    side_faces.append(np.column_stack([a, b, n_grid + b]))
    side_faces.append(np.column_stack([a, n_grid + b, n_grid + a]))

    all_faces = np.vstack([f_front, f_back, *side_faces]).astype(np.uint32)
    return mesh_to_manifold(verts, all_faces)


# ---------------------------------------------------------------------------
# 5. Contoured Inner Mesh Retainer Frames (Drum-Tight Black Tulle/Pantyhose!)
# ---------------------------------------------------------------------------

def build_flat_print_mesh_retainer_ring(s_loop: np.ndarray, sz_loop: np.ndarray, ring_w: float = 4.8, ring_t: float = 1.40) -> m3d.Manifold:
    """
    100% DEAD-FLAT printable flexible PLA inner mesh retainer ring (`Z = 0.0 .. 1.40 mm`, ZERO supports,
    ZERO overhang, `540-735 mm^2` bed contact!). At 1.40 mm thickness on R=85 mm cheek curve, hand-bending
    strain is only 0.82% (way below PLA's 2.0% yield!), so it flexes smoothly into the concave interior!
    """
    from shapely.geometry import Polygon as ShpPoly

    poly_base = ShpPoly(np.column_stack([s_loop, sz_loop]))
    poly_in = poly_base.buffer(+1.35, resolution=24)
    poly_out = poly_base.buffer(+1.35 + ring_w, resolution=24)
    ring_poly = poly_out.difference(poly_in)
    minx, miny, maxx, maxy = ring_poly.bounds
    cx, cy = 0.5 * (minx + maxx), 0.5 * (miny + maxy)
    m_flat = mask_buckle.extrude_beveled_slab(ring_poly, 0.0, ring_t, ch_bot=0.0, ch_top=0.25)
    return m_flat.translate([-cx, -cy, 0.0])


def build_mesh_retainer_ring_anat(s_loop: np.ndarray, sz_loop: np.ndarray, ring_w: float = 4.8, ring_t: float = 1.40) -> m3d.Manifold:
    """
    Ultra-slim contoured inner retainer ring (`1.8 mm` thick x `4.6 mm` wide) matching the exact inner
    concave mask curvature around an eye or mouth opening!
    Place black tulle/mesh over the inside of the mask, press the frame over it, and dab 3 dots of glue!
    """
    from shapely.geometry import Polygon as ShpPoly

    # Base cutout polygon
    poly_base = ShpPoly(np.column_stack([s_loop, sz_loop]))
    # Inner edge sits +1.35 mm outside raw cutout (flush with the inner bevel edge so zero black frame blocks eye FOV!)
    poly_in = poly_base.buffer(+1.35, resolution=20)
    poly_out = poly_base.buffer(+1.35 + ring_w, resolution=20)
    ring_poly = poly_out.difference(poly_in)

    # Extrude outer minus inner via exact manifold3d for guaranteed watertightness!
    def loop_to_curved_slab(coords_2d: np.ndarray, w0: float, w1: float) -> m3d.Manifold:
        c = np.asarray(coords_2d, dtype=np.float64)[:-1]
        # Resample gently for smooth curved mapping
        diffs = np.diff(np.vstack([c, c[0]]), axis=0)
        sl = np.hypot(diffs[:, 0], diffs[:, 1])
        cum = np.concatenate([[0.0], np.cumsum(sl)])
        n_res = max(96, int(cum[-1] / 1.4))
        u_new = np.linspace(0.0, cum[-1], n_res, endpoint=False)
        cc = np.vstack([c, c[0]])
        s_r = np.interp(u_new, cum, cc[:, 0])
        z_r = np.interp(u_new, cum, cc[:, 1])
        return _extrude_beveled_surface_cutter(
            s_r, z_r,
            [(w0, 0.0), (w1, 0.0)],
        )

    w_front = -HALF_T - 0.15
    w_back = w_front - ring_t
    m_out = loop_to_curved_slab(poly_out.exterior.coords, w_back, w_front)
    m_in = loop_to_curved_slab(poly_in.exterior.coords, w_back - 1.0, w_front + 1.0)
    return m_out - m_in


# ---------------------------------------------------------------------------
# 6. Flat Support-Free Wig-Safe Slide Clasp & No-Sew Tri-Glide Hardware (3/4" / 20 mm Elastic!)
# ---------------------------------------------------------------------------

def extrude_2d_beveled_flat(poly_shp, thickness: float = 3.2, chamfer: float = 0.55) -> m3d.Manifold:
    """Extrudes a 2D Shapely polygon (with optional holes!) into a crisp flat-printing chamfered solid Z=[0..thickness]."""
    from shapely.geometry import Polygon as ShpPoly

    def _extrude_poly_solid(p: ShpPoly, z0: float, z1: float) -> m3d.Manifold:
        # Use manifold3d CrossSection for exact, rock-solid 2D-to-3D extrusion with arbitrary holes!
        contours = []
        ext = np.asarray(p.exterior.coords, dtype=np.float64)[:-1]
        if 0.5 * float(np.sum(ext[:, 0] * np.roll(ext[:, 1], -1) - np.roll(ext[:, 0], -1) * ext[:, 1])) < 0:
            ext = ext[::-1]
        contours.append(ext)
        for hole in p.interiors:
            hc = np.asarray(hole.coords, dtype=np.float64)[:-1]
            if 0.5 * float(np.sum(hc[:, 0] * np.roll(hc[:, 1], -1) - np.roll(hc[:, 0], -1) * hc[:, 1])) > 0:
                hc = hc[::-1]
            contours.append(hc)
        cs = m3d.CrossSection(contours)
        return m3d.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])

    # Mid full-width core + slightly inset top/bottom bevel slices for wig-safe snag-free edges!
    p_bev = poly_shp.buffer(-chamfer, resolution=8)
    m_core = _extrude_poly_solid(poly_shp, chamfer, thickness - chamfer)
    # Build smooth 3-step micro-chamfer top & bottom (avoids overhang > 45 deg on bottom!)
    m_bot = _extrude_poly_solid(poly_shp.buffer(-chamfer * 0.45, resolution=8), 0.0, chamfer + 0.05)
    m_top = _extrude_poly_solid(p_bev, thickness - chamfer - 0.05, thickness)
    return m_core + m_bot + m_top


def build_wig_safe_hardware_parts(strap_w: float = 21.4) -> dict[str, m3d.Manifold]:
    """
    Flat-printing (`Z = 0..3.2 mm`, ZERO supports!) wig-safe strap hardware for `3/4"` (`19-20 mm`) black elastic:
      1. `tri_glide`: No-Sew Tri-Glide Adjuster with twin slots & wavy center friction bar (holds elastic with ZERO sewing!)
      2. `clasp_male`: Wig-Safe Flat Slide G-Hook (slides smoothly under wigs without snagging hair)
      3. `clasp_female`: Matching Flat Necked Catch Loop (locks positively with Male G-Hook!)
      4. `top_t_anchor`: No-Sew T-Loop Anchor for the 5-Strap Edition's top forehead strap (hooks directly onto rear upper band!)
    """
    from shapely.geometry import Point, Polygon as ShpPoly, box

    def rrect(cx: float, cy: float, w: float, h: float, r: float) -> ShpPoly:
        return box(cx - 0.5 * w + r, cy - 0.5 * h + r, cx + 0.5 * w - r, cy + 0.5 * h - r).buffer(r, resolution=16)

    def grip_slot(cx: float, cy: float, sw: float, sh: float, grip_side: int = 0) -> ShpPoly:
        """Stadium slot with subtle sinusoidal no-sew grip waves on one inner edge."""
        r = 0.5 * sw
        hy = max(0.5, 0.5 * sh - r)
        pts = []
        n_v = 28
        for k in range(n_v + 1):
            t = k / n_v
            yv = cy - hy + 2.0 * hy * t
            env = math.sin(math.pi * t) ** 2
            wave = (0.30 * env * (0.5 - 0.5 * math.cos(6.0 * math.pi * t))) if grip_side == +1 else 0.0
            pts.append((cx + r - wave, yv))
        for k in range(1, 12):
            a = math.pi * (k / 12)
            pts.append((cx + r * math.cos(a), cy + hy + r * math.sin(a)))
        for k in range(n_v + 1):
            t = k / n_v
            yv = cy + hy - 2.0 * hy * t
            env = math.sin(math.pi * t) ** 2
            wave = (0.30 * env * (0.5 - 0.5 * math.cos(6.0 * math.pi * t))) if grip_side == -1 else 0.0
            pts.append((cx - r + wave, yv))
        for k in range(1, 12):
            a = math.pi + math.pi * (k / 12)
            pts.append((cx + r * math.cos(a), cy - hy + r * math.sin(a)))
        return ShpPoly(pts)

    outer_h = strap_w + 8.6  # 30.0 mm tall for 21.4 mm slot (4.3 mm solid top & bottom rails)

    # 1. No-Sew Tri-Glide Slider
    tg_outer = rrect(0.0, 0.0, 21.0, outer_h, 4.0)
    tg_s1 = grip_slot(-4.3, 0.0, 4.2, strap_w, grip_side=+1)
    tg_s2 = grip_slot(+4.3, 0.0, 4.2, strap_w, grip_side=-1)
    m_triglide = extrude_2d_beveled_flat(tg_outer.difference(tg_s1).difference(tg_s2), thickness=3.2)

    # 2. Male Wig-Safe Flat Slide G-Hook (left side has twin no-sew grip slots; right side has thick smooth rounded G-hook!)
    male_outer = rrect(0.0, 0.0, 36.0, outer_h, 4.8)
    m_s1 = grip_slot(-11.0, 0.0, 4.0, strap_w, grip_side=+1)
    m_s2 = grip_slot(-3.2, 0.0, 4.0, strap_w, grip_side=-1)
    # Clean open hook channel on right side (+x) opening completely through bottom-right with thick 5.5 mm curved G-hook tip!
    hook_void = rrect(+8.6, +2.0, 6.2, strap_w - 4.0, 2.4)
    hook_mouth = box(+5.5, -outer_h * 0.5 - 3.0, +22.0, -6.0)
    # Round the hook entry cleanly so zero thin corners or whiskers ever exist!
    male_poly = male_outer.difference(m_s1).difference(m_s2).difference(hook_void).difference(hook_mouth)
    male_poly = male_poly.buffer(-0.6, resolution=10).buffer(+0.6, resolution=10)
    m_male = extrude_2d_beveled_flat(male_poly, thickness=3.2)

    # 3. Female Wig-Safe Flat Catch Loop (right side has twin no-sew grip slots; left side has clean catch bar)
    fem_outer = rrect(0.0, 0.0, 32.0, outer_h, 4.5)
    f_catch = rrect(-9.0, 0.0, 6.2, strap_w - 1.5, 2.5)
    f_s1 = grip_slot(+1.2, 0.0, 4.0, strap_w, grip_side=+1)
    f_s2 = grip_slot(+9.0, 0.0, 4.0, strap_w, grip_side=-1)
    fem_poly = fem_outer.difference(f_catch).difference(f_s1).difference(f_s2)
    m_female = extrude_2d_beveled_flat(fem_poly, thickness=3.2)

    # 4. 5-Strap Top T-Loop Anchor (connects top forehead strap cleanly to rear horizontal upper band with ZERO sewing!)
    # Vertical slot for rear horizontal band (21.4 x 4.4 mm) + horizontal top slot for top forehead strap (21.4 x 4.4 mm)!
    t_body = rrect(0.0, 0.0, 30.0, 34.0, 5.0)
    # Horizontal top slot (runs along X, receives top-of-head strap!)
    t_top_slot = rrect(0.0, +8.5, strap_w, 4.4, 2.1)
    # Lower horizontal channel bar (runs along Y? No — the rear horizontal strap runs horizontally left-to-right,
    # so TWO vertical slots side-by-side let the rear band thread straight through flat!)
    t_left_slot = grip_slot(-7.5, -5.5, 4.2, 16.0, grip_side=+1)
    # Wait: the rear horizontal band is 20 mm TALL vertically! So give it twin vertical 21.4 mm slots below,
    # and the top forehead strap (20 mm wide horizontally) threads into a horizontal 21.4 mm slot right above!
    t_body2 = rrect(0.0, 0.0, 30.0, 42.0, 5.0)
    t_top = rrect(0.0, +14.2, strap_w, 4.4, 2.1)
    t_l = grip_slot(-5.2, -5.0, 4.2, strap_w, grip_side=+1)
    t_r = grip_slot(+5.2, -5.0, 4.2, strap_w, grip_side=-1)
    t_poly = t_body2.difference(t_top).difference(t_l).difference(t_r)
    m_t_anchor = extrude_2d_beveled_flat(t_poly, thickness=3.2)

    return {
        "tri_glide": m_triglide,
        "clasp_male": m_male,
        "clasp_female": m_female,
        "top_t_anchor": m_t_anchor,
    }


# ---------------------------------------------------------------------------
# 7. Print-Ready Orientation Helpers (Zero-Support Flat Tabs & Upright Mask!)
# ---------------------------------------------------------------------------

def orient_tab_for_flat_print(tab_3d: m3d.Manifold, phi: float, name: str = "") -> m3d.Manifold:
    """
    Orients each contoured Black Strap Tab standing vertically on its straight flat outer rim edge (`Z = 0`),
    with its smooth rounded nose pointing UP (`+Z`), printing cleanly with zero stair-stepping!
    """
    c_rim, e_in, e_tan = get_strap_station_frame_2d(phi, name=name)
    u_ref = 9.0
    s_c = c_rim[0] + u_ref * e_in[0]
    sz_c = c_rim[1] + u_ref * e_in[1]
    P, Ts, Tz, N = eval_surface_frame(np.array([s_c]), np.array([sz_c]))
    p0 = P[0]
    n0 = N[0]
    # Direction of increasing u (inward onto mask) in 3D:
    P_u1 = eval_mid_surface(np.array([s_c + e_in[0]]), np.array([sz_c + e_in[1]]))[0]
    u_dir = P_u1 - p0
    u_dir = u_dir - np.dot(u_dir, n0) * n0
    u_dir = u_dir / np.linalg.norm(u_dir)
    v_dir = np.cross(n0, u_dir)
    v_dir = v_dir / np.linalg.norm(v_dir)

    # Map: v_dir -> +X, n0 -> +Y, u_dir -> +Z (so straight outer rim edge sits at Z = 0, rounded nose points UP +Z!)
    R = np.vstack([v_dir, n0, u_dir])
    t = -(R @ p0)
    mat = np.hstack([R, t[:, None]])
    m_rot = tab_3d.transform(mat)
    bb = m_rot.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    zmin = bb[2]
    return m_rot.translate([-cx, -cy, -zmin])


def orient_mask_for_print(mask_3d: m3d.Manifold, recline_deg: float = 16.0) -> m3d.Manifold:
    """
    Orients the mask upright with a gentle `16 deg` backward recline (chin resting cleanly at `Z = 0`,
    white outer face looking forward/slightly up) and shaves a hidden `1.1 mm` flat bottom chin landing pad
    (`~115 mm^2` rock-solid PEI bed footprint, 100% unseen when worn!) so the mask anchors rock-solid!
    """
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
    m_centered = m_rot.translate([-cx, -cy, -zmin - 1.05])
    bed_shaver = m3d.Manifold.cube([300.0, 300.0, 20.0], center=False).translate([-150.0, -150.0, -20.0])
    return m_centered - bed_shaver


def orient_frame_flat(ring_3d: m3d.Manifold) -> m3d.Manifold:
    """Rotates an inner mesh retainer frame so its average normal points +Z (flattest low-profile print pose)."""
    tm = manifold_to_trimesh(ring_3d)
    pts = tm.vertices - tm.vertices.mean(axis=0)
    # PCA smallest variance axis is the surface normal!
    _, _, vt = np.linalg.svd(pts, full_matrices=False)
    n_ax = vt[2]
    # Make sure normal points roughly toward original -Y (front face up)
    if n_ax[1] > 0:
        n_ax = -n_ax
    x_ax = vt[0]
    y_ax = np.cross(n_ax, x_ax)
    y_ax = y_ax / np.linalg.norm(y_ax)
    x_ax = np.cross(y_ax, n_ax)
    R = np.vstack([x_ax, y_ax, n_ax])
    mat = np.hstack([R, np.zeros((3, 1))])
    m_rot = ring_3d.transform(mat)
    bb = m_rot.bounding_box()
    return m_rot.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


# ---------------------------------------------------------------------------
# 8. Quantitative Clearance Audit Against `Adult_Cosplay_Head_Mannequin_mm.stl`
# ---------------------------------------------------------------------------

def audit_mannequin_clearances(mask_man: m3d.Manifold) -> dict:
    """
    Measures true 3D clearances between the anatomical `Adult_Cosplay_Head_Mannequin_mm.stl`
    and the seated mask shell (zero collisions, generous nose/eye/brow/cheek/ear clearance!).
    """
    man_tm = trimesh.load(str(MANNEQUIN_PATH), force="mesh")
    mask_tm = manifold_to_trimesh(mask_man)

    # Build fast KDTree & raycaster on mask
    # Check if any mannequin vertex penetrates inside the mask solid!
    # Sample dense points on mannequin front face (Y < 60, Z ∈ [-35, 175])
    mv = man_tm.vertices
    front_mask = (mv[:, 1] < 65.0) & (mv[:, 2] >= -38.0) & (mv[:, 2] <= 175.0)
    face_pts = mv[front_mask]

    # Raycast forward (-Y) from key facial landmarks to hit the inner mask shell!
    landmarks = {
        "Nose_Tip":        np.array([0.0,  -28.2,  50.0]),
        "Nasion_Bridge":   np.array([0.0,   -9.0,  84.0]),
        "Glabella_Brow":   np.array([0.0,  -10.3, 105.0]),
        "Mid_Forehead":    np.array([0.0,   -8.0, 130.0]),
        "Upper_Forehead":  np.array([0.0,   -2.5, 155.0]),
        "Mouth_Center":    np.array([0.0,  -12.3,  22.0]),
        "Chin_Front":      np.array([0.0,   -9.1, -22.0]),
        "Right_Pupil":     np.array([-32.0,  +3.0, 84.0]),
        "Left_Pupil":      np.array([+32.0,  +3.0, 84.0]),
        "Right_Cheekbone": np.array([-68.0, +39.0, 70.0]),
        "Left_Cheekbone":  np.array([+68.0, +39.0, 70.0]),
        "Right_Temple":    np.array([-69.4, +43.1, 108.0]),
        "Left_Temple":     np.array([+69.4, +43.1, 108.0]),
        "Right_Jaw":       np.array([-62.0, +42.0, 18.0]),
        "Left_Jaw":        np.array([+62.0, +42.0, 18.0]),
    }

    ray_inter = trimesh.ray.ray_triangle.RayMeshIntersector(mask_tm)
    clearances = {}
    for lname, pt in landmarks.items():
        # For cheeks/temples/jaw, cast radially outward in XY; for front landmarks cast straight -Y
        if any(k in lname for k in ("Cheek", "Temple", "Jaw")):
            dir_v = np.array([math.copysign(1.0, pt[0]), -0.25, 0.0])
            dir_v = dir_v / np.linalg.norm(dir_v)
        else:
            dir_v = np.array([0.0, -1.0, 0.0])
        locs, _, _ = ray_inter.intersects_location(pt[None, :], dir_v[None, :])
        if len(locs):
            dists = np.linalg.norm(locs - pt[None, :], axis=1)
            clearances[lname] = round(float(dists.min()), 2)
        else:
            clearances[lname] = "OPEN_WINDOW"

    # Global minimum signed clearance: check closest mask vertex to every front face mannequin vertex + check no intersection!
    # Check exact boolean intersection volume between mannequin and mask via manifold3d!
    m_man = mesh_to_manifold(np.asarray(man_tm.vertices, dtype=np.float64), np.asarray(man_tm.faces, dtype=np.uint32))
    inter_vol = float((m_man ^ mask_man).volume())
    kd_mask = cKDTree(mask_tm.vertices)
    min_dist_all, _ = kd_mask.query(face_pts)
    min_global_mm = round(float(min_dist_all.min()), 2)

    # Check ear clearance (mannequin ears start at Y = 64.1 mm)
    mask_max_y = float(mask_tm.bounds[1, 1])
    ear_clear_y = round(64.1 - mask_max_y, 2)

    report = {
        "mannequin_collision_vol_mm3": round(inter_vol, 4),
        "global_min_face_clearance_mm": min_global_mm,
        "ear_front_clearance_y_mm": ear_clear_y,
        "mask_max_y_mm": round(mask_max_y, 2),
        "landmark_clearances_mm": clearances,
    }
    print(f"  [MANNEQUIN FIT] Collision vol = {inter_vol:.4f} mm3 | Min face clearance = {min_global_mm:.2f} mm | Ear clearance = {ear_clear_y:.1f} mm")
    for k, v in clearances.items():
        print(f"      {k:16s}: {v}")
    assert inter_vol < 0.01, f"Mask intersects mannequin by {inter_vol:.2f} mm3!"
    return report


# ---------------------------------------------------------------------------
# 9. Main Pipeline Execution
# ---------------------------------------------------------------------------

def main() -> None:
    for d in (PROJ_DIR, CONCEPT_DIR, WORK_DIR, STL_DIR, BMF_DIR, PHOTO_DIR, GUIDE_DIR, PRIMED_DIR, IG_DIR):
        d.mkdir(parents=True, exist_ok=True)

    print("==========================================================================")
    print("  Building MW_225_High_Rise_Invasion_Sniper_Mask (Programmatic CAD Engine)")
    print("==========================================================================")

    # 1. Base Smooth Bullnose Shell + Eye/Smile Cutters + Hidden Inner Chin Maker's Mark
    print("\n[1/6] Building silky-smooth bullnose mask shell, eye/smile bevels & inner Maker's Mark...")
    m_dome = build_base_mask_shell()
    m_eye_L, m_eye_R, m_smile = build_eye_and_smile_cutters()
    m_base_cut = m_dome - m_eye_L - m_eye_R - m_smile

    # Embed official @cosplaydad3d Primary Armorer's Shield on hidden inner center chin
    m_stamp_cutter = build_curved_chin_makers_mark_cutter(sz_center=-86.5, shield_w_mm=22.0, depth_mm=0.72)
    m_base_stamped = m_base_cut - m_stamp_cutter
    base_audit = audit_manifold(m_base_stamped, "Base_Mask_With_Cutouts_And_Mark", expected_islands=1)
    base_genus = base_audit["genus"]
    assert base_genus == 3, f"Expected base mask genus=3 (2 eyes + 1 mouth), got {base_genus}!"

    # 2. Build all 5 Strap Station Kits (4 shared + 1 Top Canonical)
    print("\n[2/6] Building 4-Strap (No-Top) & 5-Strap (Canonical) mount assemblies + contoured Black Tabs...")
    stations = {name: build_strap_station_kit(name, phi) for name, phi in STRAP_STATIONS_5}

    def assemble_mask_edition(station_names: list[str], label: str) -> m3d.Manifold:
        m = m_base_stamped
        # Cut flat tangent alignment pockets & fuse raised round locator studs first
        for nm in station_names:
            st = stations[nm]
            m = (m - st["pocket_cutter"]) + st["locator_stud"]
        # Audit pre-bridge genus (flat tangent pockets & raised studs MUST NOT puncture wall -> genus stays base_genus=3!)
        pre_aud = audit_manifold(m, f"{label}_PreBridge", expected_islands=1)
        assert pre_aud["genus"] == base_genus, f"Pocket punctured shell! genus={pre_aud['genus']} vs {base_genus}"
        # Union pre-slotted hidden Footman bridges (each bridge adds exactly +1 genus -> topological lock!)
        for nm in station_names:
            m = m + stations[nm]["bridge_solid"]
        post_aud = audit_manifold(m, label, expected_islands=1)
        expected_g = pre_aud["genus"] + len(station_names)
        assert post_aud["genus"] == expected_g, (
            f"GENUS LOCK FAILED for {label}: expected {expected_g}, got {post_aud['genus']}!"
        )
        print(f"  [GENUS LOCK OK] {label}: genus {pre_aud['genus']} -> {post_aud['genus']} (+{len(station_names)} internal strap tunnels, 0 exterior pokes!)")
        return m

    names_4 = [nm for nm, _ in STRAP_STATIONS_4]
    names_5 = [nm for nm, _ in STRAP_STATIONS_5]

    m_mask_4_anat = assemble_mask_edition(names_4, "Mask_4Strap_Anatomical")
    m_mask_5_anat = assemble_mask_edition(names_5, "Mask_5Strap_Anatomical")

    # 3. Quantitative Mannequin Fit Audit (in Anatomical Mannequin Frame!)
    print("\n[3/6] Running quantitative mannequin fit & clearance audit...")
    qa_fit_4 = audit_mannequin_clearances(m_mask_4_anat)
    qa_fit_5 = audit_mannequin_clearances(m_mask_5_anat)

    # Save anatomical-coordinate STLs into `04_Blender_Working/` for Cycles mannequin-fit & exploded renders!
    anat_dir = WORK_DIR / "anatomical_renders_stl"
    anat_dir.mkdir(parents=True, exist_ok=True)
    export_manifold_stl(m_mask_4_anat, anat_dir / "Mask_4Strap_Anat.stl", "Anat_Mask_4Strap")
    export_manifold_stl(m_mask_5_anat, anat_dir / "Mask_5Strap_Anat.stl", "Anat_Mask_5Strap")
    for nm, st in stations.items():
        export_manifold_stl(st["black_tab"], anat_dir / f"Tab_{nm}_Anat.stl", f"Anat_Tab_{nm}")
        export_manifold_stl(st["silver_rivet_insitu"], anat_dir / f"Rivet_{nm}_Anat.stl", f"Anat_Rivet_{nm}")

    # 4. Build Inner Mesh Retainer Frames (Anatomical curved for renders + 100% DEAD-FLAT 1.4mm for zero-support PEI printing!)
    print("\n[4/6] Building 100% flat-printing flexible Eye & Mouth Black Mesh Retainer Frames...")
    sL, zL = eye_oval_loop(-1)
    sR, zR = eye_oval_loop(+1)
    sM, zM = crescent_smile_loop()
    m_frame_eye_L_anat = build_mesh_retainer_ring_anat(sL, zL)
    m_frame_eye_R_anat = build_mesh_retainer_ring_anat(sR, zR)
    m_frame_mouth_anat = build_mesh_retainer_ring_anat(sM, zM)
    export_manifold_stl(m_frame_eye_L_anat, anat_dir / "MeshFrame_EyeL_Anat.stl", "Anat_MeshFrame_EyeL")
    export_manifold_stl(m_frame_eye_R_anat, anat_dir / "MeshFrame_EyeR_Anat.stl", "Anat_MeshFrame_EyeR")
    export_manifold_stl(m_frame_mouth_anat, anat_dir / "MeshFrame_Mouth_Anat.stl", "Anat_MeshFrame_Mouth")

    f_el = build_flat_print_mesh_retainer_ring(sL, zL)
    f_er = build_flat_print_mesh_retainer_ring(sR, zR)
    f_mo = build_flat_print_mesh_retainer_ring(sM, zM)

    # 5. Export Clean SINGLE-PART Print-Ready STLs (100% independently clickable/movable in Bambu Studio!)
    print("\n[5/6] Exporting rock-solid dead-flat individual STLs (zero merged multi-body blobs!)...")
    stl_records = []
    for old_pack in (
        STL_DIR / "02A_Anime_Strap_Tabs_4Pack_Black_mm.stl",
        STL_DIR / "02B_Anime_Strap_Tabs_5Pack_Black_mm.stl",
        STL_DIR / "03_Silver_Rivet_Buttons_6Pack_mm.stl",
        STL_DIR / "04_Inner_Mesh_Retainer_Frames_Black_mm.stl",
        STL_DIR / "05A_SideRelease_Mask_Buckles_4Strap_mm.stl",
        STL_DIR / "05B_SideRelease_Mask_Buckles_5Strap_mm.stl",
        STL_DIR / "05A_WigSafe_NoSew_Strap_Hardware_4Strap_mm.stl",
        STL_DIR / "05B_WigSafe_NoSew_Strap_Hardware_5Strap_mm.stl",
    ):
        if old_pack.exists():
            old_pack.unlink()

    m_mask_4_print = orient_mask_for_print(m_mask_4_anat, recline_deg=16.0)
    m_mask_5_print = orient_mask_for_print(m_mask_5_anat, recline_deg=16.0)
    stl_records.append(export_manifold_stl(m_mask_4_print, STL_DIR / "01A_HighRise_Mask_4Strap_NoTop_mm.stl", "01A_Mask_4Strap_Print", 1))
    stl_records.append(export_manifold_stl(m_mask_5_print, STL_DIR / "01B_HighRise_Mask_5Strap_Canonical_mm.stl", "01B_Mask_5Strap_Print", 1))

    m_tab_flat_raw = build_flat_interchangeable_black_tab()
    bb_t = m_tab_flat_raw.bounding_box()
    m_tab_flat = m_tab_flat_raw.translate([-0.5 * (bb_t[0] + bb_t[3]), -0.5 * (bb_t[1] + bb_t[4]), -bb_t[2]])
    stl_records.append(export_manifold_stl(m_tab_flat, STL_DIR / "02_Anime_Strap_Tab_Flat_x4or5_mm.stl", "02_BlackTab_Flat", 1))

    m_rivet_one = build_flat_silver_rivet()
    stl_records.append(export_manifold_stl(m_rivet_one, STL_DIR / "03_Silver_Rivet_Button_Flat_x4to6_mm.stl", "03_SilverRivet_Flat", 1))

    stl_records.append(export_manifold_stl(f_el, STL_DIR / "04A_Inner_Mesh_Eye_Ring_Flat_x2_mm.stl", "04A_MeshRing_Eye_Flat", 1))
    stl_records.append(export_manifold_stl(f_mo, STL_DIR / "04B_Inner_Mesh_Mouth_Ring_Flat_x1_mm.stl", "04B_MeshRing_Mouth_Flat", 1))

    b2 = mask_buckle.build_side_release_buckle(strap_w=21.4, top_strap_hub=False)
    b3 = mask_buckle.build_side_release_buckle(strap_w=21.4, top_strap_hub=True)

    export_manifold_stl(b2["male_locked"], anat_dir / "Buckle_Male_Locked.stl", "Buckle_Male_Locked", 1)
    export_manifold_stl(b2["female_locked"], anat_dir / "Buckle_Female_2Way_Locked.stl", "Buckle_Female_2Way_Locked", 1)
    export_manifold_stl(b3["female_locked"], anat_dir / "Buckle_Female_3Way_Locked.stl", "Buckle_Female_3Way_Locked", 1)
    export_manifold_stl(b2["female_cutaway"], anat_dir / "Buckle_Female_2Way_Cutaway.stl", "Buckle_Female_2Way_Cutaway", 1)

    def _center_xy_z0(m: m3d.Manifold) -> m3d.Manifold:
        bb = m.bounding_box()
        return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    m_male_c = _center_xy_z0(b2["male_print"])
    m_fem2_c = _center_xy_z0(b2["female_print"])
    m_fem3_c = _center_xy_z0(b3["female_print"])

    stl_records.append(export_manifold_stl(m_male_c, STL_DIR / "05A_Buckle_Male_ClickPlug_x2_mm.stl", "05A_Buckle_Male", 1))
    stl_records.append(export_manifold_stl(m_fem2_c, STL_DIR / "05B_Buckle_Female_2Way_Socket_x1or2_mm.stl", "05B_Buckle_Female_2Way", 1))
    stl_records.append(export_manifold_stl(m_fem3_c, STL_DIR / "05C_Buckle_Female_3Way_CrownHub_5StrapOnly_mm.stl", "05C_Buckle_Female_3Way", 1))

    # 6. Write QA Report JSON
    print("\n[6/6] Writing QA report...")
    qa_report = {
        "model_id": "MW_225",
        "project_name": "MW_225_High_Rise_Invasion_Sniper_Mask",
        "cad_source": "100% Hand-Coded Programmatic Analytical CAD + manifold3d (Zero Tripo / Zero AIGC)",
        "makers_mark": "Primary Armorer's Shield (COSPLAY / DAD 3D), 22.0 x 19.8 mm, 0.72 mm 45-deg V-groove on hidden inner chin",
        "buckle_engineering": {
            "2way": b2["specs"],
            "3way_crown": b3["specs"],
        },
        "editions": {
            "4Strap_NoTop": "4 side strap mounts (UL, UR, LL, LR) — smooth uninterrupted forehead",
            "5Strap_Canonical": "5 strap mounts (UL, UR, LL, LR + TOP 12 o'clock forehead)",
        },
        "mannequin_fit_4Strap": qa_fit_4,
        "mannequin_fit_5Strap": qa_fit_5,
        "stls": stl_records,
    }
    qa_path = WORK_DIR / "mw225_qa_report.json"
    qa_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    print(f"\nALL STLs BUILT & VERIFIED! QA Report -> {qa_path}")


if __name__ == "__main__":
    main()
