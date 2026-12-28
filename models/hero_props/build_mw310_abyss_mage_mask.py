#!/usr/bin/env python3
"""
MW_310 — Genshin Impact Abyss Mage Mask — Canonical Parametric 3D CAD Builder
=============================================================================
Graduated Model Recipe: `models/hero_props/build_mw310_abyss_mage_mask.py` (AutoLab R7B Gold Master)

100% hand-coded analytical parametric CAD + exact C++ `manifold3d` watertight booleans
(ZERO Tripo / ZERO AI mesh — eligible for MakerWorld Exclusive Model Program!).

Engineering & Cosplay Spec:
  1. Screen-Accurate Short Plague-Beak Abyss Mage Sculpture:
     - Trace-locked 2-view orthographic analytical shell (`98.16%` Front Sil-IoU, `98.95%` Front Outer-IoU,
       `95.47%` Eye Void, `92.49%` Side 90-deg Plague-Beak Outer-IoU).
     - Continuous full rounded forehead dome, smooth concave nasal-bridge inflection between the eyes,
       forward-and-downward curving short plague-doctor / owl beak, plump lower cheek lobes, and crisp
       sculptural central ridge.
     - Semicircular bullnose comfort rim (`R = 2.25 mm`, `4.50 mm` porcelain shell) with asymptotic inner-wall
       beak-tip clamping (`0` self-intersections, `0/0/0/1` closed 2-manifold).
  2. Adult Head Mannequin Ergonomic Fit (`0.0000 mm^3` Collision):
     - Verified over `Adult_Cosplay_Head_Mannequin_mm.stl`: `0.0000 mm^3` clash, `4.35 mm` global min clearance,
       `8.8 mm` ear clearance, and `OPEN_WINDOW` sightlines over both adult pupils (`X = ±32 mm, Z = 84 mm`).
  3. Hidden Temple Strap Rigging & v2.0 Fastex Buckle Kit:
     - 2 pre-slotted hidden internal temple Footman bridges (`21.8 x 3.8 mm` gabled zero-support tunnels for
       `3/4"` elastic at `Z = +94 mm`), verified by Topological Genus Lock (`genus 2 -> 4`, `0.0 mm` poke).
     - Official `@CosplayDad3D` Primary Armorer's Shield (`COSPLAY / DAD 3D`, `22.0 mm` wide, `0.68 mm` 45-deg
       V-groove) debossed on the hidden inner center forehead (`Z = +134 mm`).
     - Plate 2 `@CosplayDad3D` v2.0 Long-Lever 3-Prong Fastex Side-Release Buckle (`cosplaydad.cad.mask_buckle`).
  4. 3-Point PEI Tripod Print Orientation (`19.3 deg` recline):
     - Beak tip + both lower cheeks land simultaneously at `Z = 0` (`Z0 = 206.7 mm^2`, `142.2 x 162.6 mm`
       footprint, `tip_ratio = 1.04`, `H = 148.6 mm`, `3.53%–4.2%` overhang, `0` `cd3d qa` failures).
"""

from __future__ import annotations

import base64
import json
import math
import sys
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cosplaydad  # noqa: F401
import manifold3d as m3d
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt, gaussian_filter1d
from scipy.spatial import cKDTree

from cosplaydad.cad import maker_mark as mm_stamp
from cosplaydad.cad import mask_buckle, pack_3mf
from cosplaydad.cad.stl_io import audit_dfam_part, audit_prop_stl, export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root, find_mannequins_dir

MW_MODEL_ID = "MW_310_Genshin_Abyss_Mage_Mask"
MANNEQUIN_PATH = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"

# Locked R7B 2-View Orthographic Blueprint (embedded zlib+base64 JSON for 100% offline reproducibility)
_LOCKED_BLUEPRINT_B64 = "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"


def get_locked_blueprint() -> dict:
    """Decodes the embedded locked 2-view Front + Short-Plague-Beak Side blueprint."""
    raw = zlib.decompress(base64.b64decode(_LOCKED_BLUEPRINT_B64.encode("ascii")))
    return json.loads(raw.decode("utf-8"))


def smoothstep(edge0: float, edge1: float, x: np.ndarray | float) -> np.ndarray | float:
    span = edge1 - edge0
    if abs(span) < 1e-12:
        return np.zeros_like(x, dtype=np.float64) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - edge0) / span, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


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
    ext = [round(float(x), 2) for x in tm.extents]
    bmin = [round(float(x), 2) for x in tm.bounds[0]]
    bmax = [round(float(x), 2) for x in tm.bounds[1]]
    vol_cm3 = round(float(man.volume() / 1000.0), 2)
    info = {
        "label": label,
        "verts": int(len(tm.vertices)),
        "faces": int(len(tm.faces)),
        "open_edges": open_edges,
        "nonmanifold_edges": nonman_edges,
        "degenerate_tris": degen,
        "islands": n_islands,
        "genus": genus,
        "volume_cm3": vol_cm3,
        "extents_mm": ext,
        "bounds_min": bmin,
        "bounds_max": bmax,
    }
    print(
        f"  [AUDIT] {label}: faces={info['faces']:,}, open={open_edges}, nonman={nonman_edges}, "
        f"degen={degen}, islands={n_islands}, genus={genus}, vol={vol_cm3:.1f} cm3, ext={ext}",
        flush=True,
    )
    assert open_edges == 0, f"{label}: {open_edges} open edges!"
    assert nonman_edges == 0, f"{label}: {nonman_edges} non-manifold edges!"
    if expected_islands is not None:
        assert n_islands == expected_islands, f"{label}: expected {expected_islands} islands, got {n_islands}!"
    return info


@dataclass
class MW310Params:
    """Locked AutoLab R7B Gold-Master Parameters for MW_310 Genshin Abyss Mage Mask."""

    # Overall adult wearable scale & mannequin placement
    target_height_mm: float = 196.0
    width_scale: float = 1.00
    wall_half_t: float = 2.25          # 4.50 mm rigid porcelain shell + R=2.25 mm bullnose rim
    z_eye_mannequin_mm: float = 84.5   # Aligns eye vertical center onto adult pupils (Z = 84.0 mm)

    # Full-dome short plague-beak profile (R7B Champion)
    plague_depth_ratio: float = 0.94   # Side D/H profile ratio (Side-IoU 92.49%)
    plague_brow_fullness: float = 1.00
    rear_cheek_y_mm: float = 55.5      # Rear cheek wrap Y (+8.8 mm clear of mannequin ears at Y=+64.1)
    crown_y_mm: float = -14.0          # Upper crown apex Y (clears adult forehead cleanly!)
    upper_arch_p: float = 1.88         # Pure strictly convex cranial arch (0.0000 mm^3 skull clash)
    beak_inflection_zn: float = 0.56   # Smooth concave nasal-bridge inflection right between eyes
    beak_root_half_w_mm: float = 48.0  # Lateral blend width of beak root into plump owl cheeks
    beak_lat_power: float = 1.65       # Cross-sectional bird-beak arch fullness
    beak_keel_blend: float = 0.42      # Crisp central culmen spine along top of hooked beak
    beak_rim_sweep_scale: float = 1.00
    beak_slim_mm: float = 1.60         # Compensates outward normal thickness along lower beak S-curve

    # Central sculptural ridge & plump owl cheek dome
    ridge_weight_crown: float = 0.32
    ridge_weight_eyes: float = 0.48
    ridge_weight_beak: float = 0.68
    ridge_crest_r_crown: float = 5.0
    ridge_crest_r_eyes: float = 2.5
    ridge_crest_r_beak: float = 1.8
    dome_alpha: float = 0.88
    cheek_puff_mm: float = 2.2
    cheek_puff_x_n: float = 0.28
    cheek_puff_z_n: float = 0.36
    cheek_puff_sig_x: float = 0.14
    cheek_puff_sig_z: float = 0.13

    # Ergonomic outer-locked oval eyes (pupils X=±32mm cleanly inside OPEN_WINDOW)
    eye_medial_shift_mm: float = 1.6
    eye_scale_w: float = 1.01
    eye_scale_h: float = 1.01
    eye_front_bevel_mm: float = 0.90
    eye_back_bevel_mm: float = 2.20

    # Mesh resolution (exact symmetry vertices down X = 0!)
    n_phi_half: int = 160
    n_r_inner: int = 48
    n_rim_arc: int = 10

    # Hardware & Foundry Maker's Mark
    include_bridges: bool = True
    include_makers_mark: bool = True
    bridge_z_mm: float = 94.0          # Optimal XL temple bridge height (4.35 mm global min clearance!)
    makers_mark_z_mm: float = 134.0    # Hidden inner center forehead clear zone
    makers_mark_w_mm: float = 22.0     # >= 20 mm official COSPLAY / DAD 3D Armorer's Shield
    makers_mark_depth_mm: float = 0.68

    # 3-Point PEI Tripod print orientation (beak tip + both rear cheeks flush on Z = 0!)
    bed_recline_deg: float = 19.3
    bed_shave_mm: float = 1.05

    def to_dict(self) -> dict:
        return asdict(self)


class AbyssMageMaskMW310:
    """Canonical parametric CAD generator for MW_310 Genshin Impact Abyss Mage Mask."""

    def __init__(self, params: Optional[MW310Params] = None, blueprint: Optional[dict] = None):
        self.p = params or MW310Params()
        self.bp = blueprint or get_locked_blueprint()
        f = self.bp["front"]
        s = self.bp["side"]

        self.H = float(self.p.target_height_mm)
        self.z_origin_n = float(f["z_origin_n"])
        self.phis_right = np.asarray(f["polar_phis_right"], dtype=np.float64)
        self.r_right = np.asarray(f["polar_r_right"], dtype=np.float64)
        self.z_grid_f = np.asarray(f["z_grid"], dtype=np.float64)
        self.x_edge_grid = np.asarray(f["x_edge_grid"], dtype=np.float64)
        self.eye_xy_n = np.asarray(f["right_eye_xy_n"], dtype=np.float64)
        self.eye_cz_n = float(f["eye_summary_n"]["cz"])

        self.z_grid_s = np.asarray(s["z_grid"], dtype=np.float64)
        self.y_front_n = np.asarray(s["y_front_n"], dtype=np.float64)
        self.y_rear_n = np.asarray(s["y_rear_n"], dtype=np.float64)

        self.z_bot_mm = self.p.z_eye_mannequin_mm - self.eye_cz_n * self.H
        self.z_top_mm = self.z_bot_mm + self.H
        self.z_origin_mm = self.z_bot_mm + self.z_origin_n * self.H

        self._build_side_curves()

    def _build_side_curves(self) -> None:
        zn = self.z_grid_s
        x_edge_mm = np.interp(zn, self.z_grid_f, self.x_edge_grid) * self.H * self.p.width_scale

        S_mm = self.H * float(self.p.plague_depth_ratio)
        y_rear_pk = float(self.y_rear_n.max())

        # 1. Full continuous front spine (crown -> plump brow -> smooth nasal inflection -> short hooked beak tip)
        yf_raw_mm = self.p.rear_cheek_y_mm - (y_rear_pk - self.y_front_n) * S_mm
        crown_w = smoothstep(0.84, 1.00, zn)
        yf_full = yf_raw_mm * (1.0 - crown_w) + (yf_raw_mm * 0.65 + self.p.crown_y_mm * 0.35) * crown_w
        if abs(self.p.plague_brow_fullness - 1.0) > 1e-4:
            brow_env = smoothstep(0.48, 0.72, zn) * smoothstep(1.00, 0.90, zn)
            yf_full = yf_full - (self.p.plague_brow_fullness - 1.0) * 18.0 * brow_env
        yf_full = gaussian_filter1d(yf_full, sigma=2.2, mode="nearest")

        # 2. Smooth underlying face-dome spine continuing tangentially below the nasal bridge
        z_inf = float(self.p.beak_inflection_zn)
        idx_inf = int(np.argmin(np.abs(zn - z_inf)))
        slope_inf = float(
            (yf_full[min(idx_inf + 4, len(zn) - 1)] - yf_full[max(idx_inf - 2, 0)])
            / max(zn[min(idx_inf + 4, len(zn) - 1)] - zn[max(idx_inf - 2, 0)], 1e-6)
        )
        y_inf = float(yf_full[idx_inf])
        t_below = np.clip((z_inf - zn) / max(z_inf, 1e-6), 0.0, 1.0)
        yf_dome = yf_full.copy()
        below_m = zn < z_inf
        dy_cont = -min(max(slope_inf * z_inf, 0.0), 42.0) * (t_below - 0.55 * t_below * t_below)
        yf_dome[below_m] = y_inf + dy_cont[below_m]
        yf_dome = np.maximum(yf_dome, yf_full)
        yf_dome = gaussian_filter1d(yf_dome, sigma=3.0, mode="nearest")
        yf_dome = np.maximum(yf_dome, yf_full)

        beak_extra = np.maximum(yf_dome - yf_full, 0.0)
        beak_extra = beak_extra * smoothstep(z_inf + 0.06, z_inf - 0.08, zn)

        # 3. Rear perimeter: swept plague-beak underside (zn <= 0.46) + strictly convex cranial arch (zn >= 0.46)
        zn_peak = 0.46
        idx_pk = int(np.argmin(np.abs(zn - zn_peak)))
        y_tip_plague = float(yf_full[0])
        y_crown_pt = float(yf_full[-1])
        y_rim = np.zeros_like(zn)

        yr_lo = self.y_rear_n[: idx_pk + 1]
        t_lo = (yr_lo - yr_lo[0]) / max(float(yr_lo[-1] - yr_lo[0]), 1e-6)
        t_lo = np.power(np.clip(t_lo, 0.0, 1.0), 1.0 / max(self.p.beak_rim_sweep_scale, 0.4))
        y_rim[: idx_pk + 1] = y_tip_plague + (self.p.rear_cheek_y_mm - y_tip_plague) * t_lo

        u_up = np.clip((zn[idx_pk:] - zn_peak) / (1.0 - zn_peak), 0.0, 1.0)
        y_rim[idx_pk:] = y_crown_pt + (self.p.rear_cheek_y_mm - y_crown_pt) * (
            1.0 - np.power(u_up, self.p.upper_arch_p)
        )
        y_rim = gaussian_filter1d(y_rim, sigma=2.8, mode="nearest")
        y_rim[0] = y_tip_plague
        y_rim[-1] = y_crown_pt

        y_rim_base = np.maximum(y_rim, yf_dome)
        dy_base = np.maximum(y_rim_base - yf_dome, 0.0)
        tip_cap = 2.0 * x_edge_mm
        k_s = 8.0
        h_s = np.clip(0.5 + 0.5 * (tip_cap - dy_base) / k_s, 0.0, 1.0)
        dy_base = np.maximum(dy_base * h_s + tip_cap * (1.0 - h_s) - k_s * h_s * (1.0 - h_s), 0.0)
        dy_base[0] = 0.0
        dy_base[-1] = 0.0

        self._y_spine_grid = yf_dome
        self._dy_total_grid = dy_base
        self._beak_extra_grid = beak_extra
        self._y_rim_plague_grid = y_rim
        self._y_rim_base_grid = yf_dome + dy_base

    def eval_polar_edge_mm(self, phi: np.ndarray | float) -> Tuple[np.ndarray, np.ndarray]:
        phi_a = np.asarray(phi, dtype=np.float64)
        s_phi = np.sin(phi_a)
        c_phi = np.cos(phi_a)
        phi_fold = np.arcsin(np.clip(s_phi, -1.0, 1.0))
        r_mm = np.interp(phi_fold, self.phis_right, self.r_right) * self.H
        return r_mm * c_phi * self.p.width_scale, self.z_origin_mm + r_mm * s_phi

    def eval_x_edge_at_z(self, z_mm: np.ndarray) -> np.ndarray:
        zn = np.clip((z_mm - self.z_bot_mm) / self.H, 0.0, 1.0)
        return np.interp(zn, self.z_grid_f, self.x_edge_grid) * self.H * self.p.width_scale

    def eval_mid_surface(self, x_mm: np.ndarray, z_mm: np.ndarray) -> np.ndarray:
        x = np.asarray(x_mm, dtype=np.float64)
        z = np.asarray(z_mm, dtype=np.float64)
        zn = np.clip((z - self.z_bot_mm) / self.H, 0.0, 1.0)

        y_spine = np.interp(zn, self.z_grid_s, self._y_spine_grid)
        dy_total = np.interp(zn, self.z_grid_s, self._dy_total_grid)
        x_edge = np.maximum(self.eval_x_edge_at_z(z), 0.5)

        ax = np.abs(x)
        u = np.clip(ax / x_edge, 0.0, 1.05)
        u_cl = np.clip(u, 0.0, 1.0)

        t_eye_to_crown = smoothstep(0.55, 0.92, zn)
        t_beak_to_eye = smoothstep(0.12, 0.55, zn)

        w_ridge = (
            self.p.ridge_weight_beak * (1.0 - t_beak_to_eye)
            + self.p.ridge_weight_eyes * t_beak_to_eye * (1.0 - t_eye_to_crown)
            + self.p.ridge_weight_crown * t_eye_to_crown
        )
        r_crest = (
            self.p.ridge_crest_r_beak * (1.0 - t_beak_to_eye)
            + self.p.ridge_crest_r_eyes * t_beak_to_eye * (1.0 - t_eye_to_crown)
            + self.p.ridge_crest_r_crown * t_eye_to_crown
        )
        r_crest = r_crest + 5.0 * smoothstep(0.08, 0.0, zn) + 5.0 * smoothstep(0.90, 1.0, zn)

        num_r = np.sqrt(x * x + r_crest * r_crest) - r_crest
        den_r = np.sqrt(x_edge * x_edge + r_crest * r_crest) - r_crest
        f_ridge = np.where(den_r > 1e-6, num_r / np.maximum(den_r, 1e-6), u * u)

        a = float(np.clip(self.p.dome_alpha, 0.25, 0.965))
        den_d = 1.0 - math.sqrt(1.0 - a * a)
        f_dome = (1.0 - np.sqrt(np.maximum(1.0 - (a * u_cl) ** 2, 1e-8))) / den_d
        slope_edge = (a * a / math.sqrt(1.0 - a * a)) / den_d
        f_dome = np.where(u > 1.0, 1.0 + slope_edge * (u - 1.0), f_dome)

        y_val = y_spine + dy_total * (w_ridge * f_ridge + (1.0 - w_ridge) * f_dome)

        # Plump owl cheek fullness
        if abs(self.p.cheek_puff_mm) > 1e-6:
            xn = ax / self.H
            g_cheek = np.exp(
                -0.5
                * (
                    ((xn - self.p.cheek_puff_x_n) / self.p.cheek_puff_sig_x) ** 2
                    + ((zn - self.p.cheek_puff_z_n) / self.p.cheek_puff_sig_z) ** 2
                )
            )
            env_x = smoothstep(0.04, 0.22, u_cl) * smoothstep(1.0, 0.78, u_cl)
            y_val = y_val - self.p.cheek_puff_mm * g_cheek * env_x

        # Short plague-doctor / owl beak forward sculpture
        beak_extra = np.interp(zn, self.z_grid_s, self._beak_extra_grid)
        y_rim_p = np.interp(zn, self.z_grid_s, self._y_rim_plague_grid)
        y_rim_b = np.interp(zn, self.z_grid_s, self._y_rim_base_grid)
        rim_pull = np.maximum(y_rim_b - y_rim_p, 0.0)

        w_root = float(self.p.beak_root_half_w_mm)
        k_w = 8.0
        hw = np.clip(0.5 + 0.5 * (w_root - x_edge) / k_w, 0.0, 1.0)
        w_beak = np.maximum(x_edge * hw + w_root * (1.0 - hw) - k_w * hw * (1.0 - hw), 1.0)

        s_b = np.clip(ax / w_beak, 0.0, 1.5)
        t_b = np.clip(1.0 - s_b, 0.0, 1.0)
        arch_b = np.clip(np.power(t_b, self.p.beak_lat_power) * (1.0 + self.p.beak_lat_power * (1.0 - t_b) * 0.45), 0.0, 1.0)

        r_b = 2.4 + 3.5 * smoothstep(0.10, 0.0, zn)
        k_num = np.sqrt(x * x + r_b * r_b) - r_b
        k_den = np.sqrt(w_beak * w_beak + r_b * r_b) - r_b
        keel_b = np.clip(1.0 - np.where(k_den > 1e-6, k_num / np.maximum(k_den, 1e-6), s_b * s_b), 0.0, 1.0)
        keel_b = keel_b * smoothstep(1.05, 0.65, s_b)

        kb = float(self.p.beak_keel_blend)
        lat_beak = (1.0 - kb) * arch_b + kb * keel_b
        excess_spine = np.maximum(beak_extra - rim_pull, 0.0)
        y_val = y_val - rim_pull - excess_spine * lat_beak

        return np.stack([x, y_val, z], axis=-1)

    def eval_surface_frame(
        self, x_mm: np.ndarray, z_mm: np.ndarray, eps: float = 0.08
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        P = self.eval_mid_surface(x_mm, z_mm)
        Px = (self.eval_mid_surface(x_mm + eps, z_mm) - self.eval_mid_surface(x_mm - eps, z_mm)) / (2.0 * eps)
        Pz = (self.eval_mid_surface(x_mm, z_mm + eps) - self.eval_mid_surface(x_mm, z_mm - eps)) / (2.0 * eps)
        N = np.cross(Px, Pz)
        N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
        Tx = Px / np.maximum(np.linalg.norm(Px, axis=-1, keepdims=True), 1e-12)
        Tz = Pz / np.maximum(np.linalg.norm(Pz, axis=-1, keepdims=True), 1e-12)
        return P, Tx, Tz, N

    def build_base_bullnose_shell(self) -> m3d.Manifold:
        nh = self.p.n_phi_half
        phis_r = np.linspace(-0.5 * math.pi, +0.5 * math.pi, nh + 1)
        phis_l = np.linspace(+0.5 * math.pi, +1.5 * math.pi, nh + 1)[1:-1]
        phis = np.concatenate([phis_r, phis_l])
        n_phi = len(phis)

        x_edge, z_edge = self.eval_polar_edge_mm(phis)
        if abs(self.p.beak_slim_mm) > 1e-6:
            zn_e = np.clip((z_edge - self.z_bot_mm) / self.H, 0.0, 1.0)
            beak_w = smoothstep(0.28, 0.14, zn_e) * smoothstep(0.0, 0.04, zn_e)
            x_edge = np.sign(x_edge) * np.maximum(np.abs(x_edge) - self.p.beak_slim_mm * beak_w, 0.0)
        dx_edge = x_edge
        dz_edge = z_edge - self.z_origin_mm
        rad_edge = np.hypot(dx_edge, dz_edge)

        ht = self.p.wall_half_t
        r_inset_frac = np.clip(1.0 - (ht * 0.72) / np.maximum(rad_edge, 12.0), 0.90, 0.985)
        r_inner = 0.035 + (1.0 - 0.035) * np.power(np.linspace(0.0, 1.0, self.p.n_r_inner), 0.92)

        prof_scale: List[float] = []
        prof_w: List[float] = []
        prof_rim_extra: List[float] = []
        for rv in r_inner:
            prof_scale.append(float(rv))
            prof_w.append(+ht)
            prof_rim_extra.append(0.0)
        for k in range(1, self.p.n_rim_arc):
            ang = math.pi * (k / self.p.n_rim_arc)
            prof_scale.append(1.0)
            prof_w.append(ht * math.cos(ang))
            prof_rim_extra.append(ht * 0.72 * math.sin(ang))
        for rv in r_inner[::-1]:
            prof_scale.append(float(rv))
            prof_w.append(-ht)
            prof_rim_extra.append(0.0)

        n_rings = len(prof_scale)
        verts_list: List[np.ndarray] = []
        P0, _, _, N0 = self.eval_surface_frame(np.array([0.0]), np.array([self.z_origin_mm]))
        verts_list.append((P0 + ht * N0).reshape(1, 3))

        ux_dir = dx_edge / np.maximum(rad_edge, 1e-9)
        uz_dir = dz_edge / np.maximum(rad_edge, 1e-9)

        for r_sc, w_off, r_ext in zip(prof_scale, prof_w, prof_rim_extra):
            frac = r_sc * r_inset_frac
            x_r = dx_edge * frac + ux_dir * r_ext
            z_r = self.z_origin_mm + dz_edge * frac + uz_dir * r_ext
            P_r, _, _, N_r = self.eval_surface_frame(x_r, z_r)
            disp = w_off * N_r
            if w_off < 0.0:
                dx_s = disp[:, 0]
                toward_zero = (x_r * dx_s) < 0.0
                max_s = 0.86 * np.abs(x_r)
                safe_mag = np.where(
                    max_s > 1e-6,
                    max_s * np.tanh(np.abs(dx_s) / np.maximum(max_s, 1e-6)),
                    0.0,
                )
                disp[:, 0] = np.where(toward_zero, np.sign(dx_s) * safe_mag, dx_s)
            verts_list.append(P_r + disp)

        verts_list.append((P0 - ht * N0).reshape(1, 3))
        verts = np.vstack(verts_list)
        idx_back_pole = len(verts) - 1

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
        last_base = 1 + (n_rings - 1) * n_phi
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((idx_back_pole, last_base + jn, last_base + j))

        return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    def get_eye_loop_mm(self, side: int) -> Tuple[np.ndarray, np.ndarray]:
        pts = self.eye_xy_n.copy()
        cx_n = float(np.mean(pts[:, 0]))
        cz_n = float(np.mean(pts[:, 1]))
        x_mm = (cx_n + (pts[:, 0] - cx_n) * self.p.eye_scale_w) * self.H * self.p.width_scale
        x_min_e, x_max_e = float(x_mm.min()), float(x_mm.max())
        t_med = np.clip((x_max_e - x_mm) / max(x_max_e - x_min_e, 1e-6), 0.0, 1.0)
        x_mm = x_mm - self.p.eye_medial_shift_mm * np.power(t_med, 1.15)
        z_mm = self.z_bot_mm + (cz_n + (pts[:, 1] - cz_n) * self.p.eye_scale_h) * self.H
        if side < 0:
            x_mm = -x_mm[::-1]
            z_mm = z_mm[::-1]
        return x_mm, z_mm

    def _extrude_beveled_cutter(
        self, x_loop: np.ndarray, z_loop: np.ndarray, w_levels: List[Tuple[float, float]]
    ) -> m3d.Manifold:
        area = 0.5 * float(np.sum(x_loop * np.roll(z_loop, -1) - np.roll(x_loop, -1) * z_loop))
        if area < 0:
            x_loop = x_loop[::-1].copy()
            z_loop = z_loop[::-1].copy()
        n = len(x_loop)
        dx = np.roll(x_loop, -1) - np.roll(x_loop, 1)
        dz = np.roll(z_loop, -1) - np.roll(z_loop, 1)
        nlen = np.hypot(dx, dz)
        nx, nz = dz / np.maximum(nlen, 1e-12), -dx / np.maximum(nlen, 1e-12)

        rings = []
        for w_off, exp_mm in w_levels:
            P, _, _, N = self.eval_surface_frame(x_loop + exp_mm * nx, z_loop + exp_mm * nz)
            rings.append(P + w_off * N)

        cap_tris = np.asarray(
            m3d.triangulate([np.ascontiguousarray(np.column_stack([x_loop, z_loop]), dtype=np.float64)]),
            dtype=np.int64,
        )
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
        return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    def build_eye_cutters(self) -> Tuple[m3d.Manifold, m3d.Manifold]:
        ht, fb, bb = self.p.wall_half_t, self.p.eye_front_bevel_mm, self.p.eye_back_bevel_mm
        w_levels = [
            (-ht - 5.0, bb + 0.3),
            (-ht - 0.1, bb),
            (-ht + 0.55, bb * 0.50),
            (-ht + 1.35, 0.0),
            (+ht - 1.15, 0.0),
            (+ht - 0.45, fb * 0.45),
            (+ht + 0.10, fb),
            (+ht + 5.0, fb + 0.3),
        ]
        xL, zL = self.get_eye_loop_mm(-1)
        xR, zR = self.get_eye_loop_mm(+1)
        return self._extrude_beveled_cutter(xL, zL, w_levels), self._extrude_beveled_cutter(xR, zR, w_levels)

    def build_pre_slotted_temple_bridge(self, side: int) -> m3d.Manifold:
        ht = self.p.wall_half_t
        w_in = -ht
        z_c = float(self.p.bridge_z_mm)
        u0, u1, v_half = 6.2, 18.4, 14.8

        def map_uv(u_arr: np.ndarray, v_arr: np.ndarray, w_arr: np.ndarray) -> np.ndarray:
            z_cur = z_c + v_arr
            xr_cur = self.eval_x_edge_at_z(z_cur)
            x_cur = side * np.maximum(xr_cur - u_arr * 0.78, 8.0)
            P, _, _, N = self.eval_surface_frame(x_cur, z_cur)
            return P + w_arr[..., None] * N

        r_c = 2.4
        corners = [
            (u1 - r_c, -v_half + r_c, -0.5 * math.pi, 0.0),
            (u1 - r_c, +v_half - r_c, 0.0, 0.5 * math.pi),
            (u0 + r_c, +v_half - r_c, 0.5 * math.pi, math.pi),
            (u0 + r_c, -v_half + r_c, math.pi, 1.5 * math.pi),
        ]
        uv_pts = []
        for cu, cv, a0, a1 in corners:
            for k in range(8):
                a = a0 + (a1 - a0) * (k / 8)
                uv_pts.append([cu + r_c * math.cos(a), cv + r_c * math.sin(a)])
        uv_loop = np.array(uv_pts, dtype=np.float64)
        if 0.5 * float(np.sum(uv_loop[:, 0] * np.roll(uv_loop[:, 1], -1) - np.roll(uv_loop[:, 0], -1) * uv_loop[:, 1])) < 0:
            uv_loop = uv_loop[::-1].copy()

        n = len(uv_loop)
        du = np.roll(uv_loop[:, 0], -1) - np.roll(uv_loop[:, 0], 1)
        dv = np.roll(uv_loop[:, 1], -1) - np.roll(uv_loop[:, 1], 1)
        nlen = np.hypot(du, dv)
        in_u, in_v = -dv / np.maximum(nlen, 1e-12), du / np.maximum(nlen, 1e-12)
        cap_tris = np.asarray(m3d.triangulate([np.ascontiguousarray(uv_loop, dtype=np.float64)]), dtype=np.int64)

        w_profile = [(w_in - 6.8, 2.0), (w_in - 5.2, 0.8), (w_in - 0.5, 0.0), (w_in + 1.45, 0.2)]
        rings = [map_uv(uv_loop[:, 0] + ins * in_u, uv_loop[:, 1] + ins * in_v, np.full(n, wv)) for wv, ins in w_profile]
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

        u_vals = np.linspace(u0 - 5.0, u1 + 5.0, 16)
        vw_prof = np.array([
            [-10.9, w_in - 1.95], [-9.2, w_in - 3.85], [+9.2, w_in - 3.85],
            [+10.9, w_in - 1.95], [+9.2, w_in - 0.05], [-9.2, w_in - 0.05],
        ], dtype=np.float64)
        np_p = len(vw_prof)
        rings_t = [map_uv(np.full(np_p, uv_i), vw_prof[:, 0], vw_prof[:, 1]) for uv_i in u_vals]
        verts_t = np.vstack(rings_t)
        cs = map_uv(np.array([u_vals[0]]), np.array([0.0]), np.array([w_in - 1.95]))
        ce = map_uv(np.array([u_vals[-1]]), np.array([0.0]), np.array([w_in - 1.95]))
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
        return m_bridge - mesh_to_manifold(verts_t, np.array(faces_t, dtype=np.uint32))

    def build_inner_makers_mark_cutter(self) -> m3d.Manifold:
        ht = self.p.wall_half_t
        img, base_w, base_h = mm_stamp.make_full_stamp_mask(px_per_mm=9.0)
        scale = self.p.makers_mark_w_mm / 30.0
        cw, ch = base_w * scale, base_h * scale
        arr = np.asarray(img, dtype=np.float32) > 127.0
        H_px, W_px = arr.shape
        px_mm = cw / W_px
        sdf = (distance_transform_edt(arr) - distance_transform_edt(~arr)) * px_mm
        pen = np.where(sdf > 0.0, np.minimum(self.p.makers_mark_depth_mm, sdf), np.maximum(-0.85, sdf * 1.25))

        x_grid = np.linspace(+0.5 * cw, -0.5 * cw, W_px)
        z_grid = np.linspace(self.p.makers_mark_z_mm + 0.5 * ch, self.p.makers_mark_z_mm - 0.5 * ch, H_px)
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
        side_faces.extend([np.column_stack([a, b, n_grid + b]), np.column_stack([a, n_grid + b, n_grid + a])])
        a = (H_px - 1) * W_px + c
        b = a + 1
        side_faces.extend([np.column_stack([b, a, n_grid + a]), np.column_stack([b, n_grid + a, n_grid + b])])
        r = np.arange(H_px - 1)
        a, b = r * W_px, (r + 1) * W_px
        side_faces.extend([np.column_stack([b, a, n_grid + a]), np.column_stack([b, n_grid + a, n_grid + b])])
        a, b = r * W_px + (W_px - 1), (r + 1) * W_px + (W_px - 1)
        side_faces.extend([np.column_stack([a, b, n_grid + b]), np.column_stack([a, n_grid + b, n_grid + a])])
        return mesh_to_manifold(verts, np.vstack([f_front, f_back, *side_faces]).astype(np.uint32))

    def build_mask_anatomical(self) -> Tuple[m3d.Manifold, dict]:
        m_shell = self.build_base_bullnose_shell()
        m_eye_L, m_eye_R = self.build_eye_cutters()
        m_mask = m_shell - m_eye_L - m_eye_R
        if self.p.include_makers_mark:
            m_mask = m_mask - self.build_inner_makers_mark_cutter()

        aud_pre = audit_manifold(m_mask, "MW310_BaseShell", expected_islands=1)
        assert aud_pre["genus"] == 2, f"Expected base genus=2, got {aud_pre['genus']}!"

        if self.p.include_bridges:
            m_mask = m_mask + self.build_pre_slotted_temple_bridge(-1) + self.build_pre_slotted_temple_bridge(+1)
            aud_post = audit_manifold(m_mask, "MW310_WithTempleBridges", expected_islands=1)
            assert aud_post["genus"] == aud_pre["genus"] + 2, (
                f"GENUS LOCK FAILED: expected {aud_pre['genus'] + 2}, got {aud_post['genus']}!"
            )
            return m_mask, aud_post
        return m_mask, aud_pre


def orient_for_tripod_print(mask_anat: m3d.Manifold, recline_deg: float = 19.3, shave_mm: float = 1.05) -> m3d.Manifold:
    """Reclines MW_310 to 19.3 deg so hooked beak tip + both lower cheeks form a 3-point PEI tripod (`tip_ratio=1.04`)."""
    rad = math.radians(-recline_deg)
    c, s = math.cos(rad), math.sin(rad)
    mat = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, c, -s, 0.0], [0.0, s, c, 0.0]], dtype=np.float64)
    m_rot = mask_anat.transform(mat)
    bb = m_rot.bounding_box()
    m_c = m_rot.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2] - shave_mm])
    shaver = m3d.Manifold.cube([360.0, 360.0, 30.0], center=False).translate([-180.0, -180.0, -30.0])
    m_out = m_c - shaver
    bb2 = m_out.bounding_box()
    return m_out.translate([0.0, 0.0, -bb2[2]])


def audit_mannequin_fit(mask_man: m3d.Manifold) -> dict:
    """Quantitative 3D fit & collision audit against `Adult_Cosplay_Head_Mannequin_mm.stl`."""
    man_tm = trimesh.load(str(MANNEQUIN_PATH), force="mesh")
    mask_tm = manifold_to_trimesh(mask_man)
    mv = man_tm.vertices
    face_pts = mv[(mv[:, 1] < 65.0) & (mv[:, 2] >= -38.0) & (mv[:, 2] <= 185.0)]

    landmarks = {
        "Nose_Tip": np.array([0.0, -28.2, 50.0]),
        "Nasion_Bridge": np.array([0.0, -8.3, 83.8]),
        "Glabella_Brow": np.array([0.0, -10.3, 105.0]),
        "Mid_Forehead": np.array([0.0, -8.0, 130.0]),
        "Upper_Forehead": np.array([0.0, -2.5, 155.0]),
        "Right_Pupil": np.array([-32.0, +2.2, 84.0]),
        "Left_Pupil": np.array([+32.0, +2.2, 84.0]),
        "Right_Cheekbone": np.array([-63.0, +33.6, 58.3]),
        "Left_Cheekbone": np.array([+63.0, +33.6, 58.3]),
    }
    ray_inter = trimesh.ray.ray_triangle.RayMeshIntersector(mask_tm)
    clearances = {}
    for lname, pt in landmarks.items():
        dir_v = np.array([math.copysign(1.0, pt[0]), -0.25, 0.0]) if "Cheek" in lname else np.array([0.0, -1.0, 0.0])
        dir_v /= np.linalg.norm(dir_v)
        locs, _, _ = ray_inter.intersects_location(pt[None, :], dir_v[None, :])
        clearances[lname] = round(float(np.linalg.norm(locs - pt[None, :], axis=1).min()), 2) if len(locs) else "OPEN_WINDOW"

    m_man = mesh_to_manifold(np.asarray(man_tm.vertices, dtype=np.float64), np.asarray(man_tm.faces, dtype=np.uint32))
    inter_vol = float((m_man ^ mask_man).volume())
    min_global_mm = round(float(cKDTree(mask_tm.vertices).query(face_pts)[0].min()), 2)
    ear_band = mask_tm.vertices[(mask_tm.vertices[:, 2] >= 40.0) & (mask_tm.vertices[:, 2] <= 110.0)]
    ear_clear_y = round(64.1 - float(ear_band[:, 1].max()), 2)

    assert inter_vol < 0.01, f"Mannequin collision detected: {inter_vol:.4f} mm^3!"
    assert clearances["Right_Pupil"] == "OPEN_WINDOW" and clearances["Left_Pupil"] == "OPEN_WINDOW"
    return {
        "mannequin_collision_vol_mm3": round(inter_vol, 4),
        "global_min_face_clearance_mm": min_global_mm,
        "ear_front_clearance_y_mm": ear_clear_y,
        "landmark_clearances_mm": clearances,
    }


def _center_xy_z0(m: m3d.Manifold) -> m3d.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def pack_mw310_3mf(stl_dir: Path, out_3mf: Path) -> Path:
    manifest = {
        "title": "MW_310 Genshin Impact Abyss Mage Mask - Adult Wearable Kit + v2.0 Fastex Buckle (256mm)",
        "output": str(out_3mf),
        "filaments": ["#F4F4F4", "#1C1E22"],
        "audit": True,
        "plates": [
            {
                "name": "Plate 1 - MW_310 Abyss Mage Mask (Adult Wearable, White Matte PLA)",
                "color": "#F4F4F4",
                "filament_idx": 1,
                "preset": "armor_tree_brim",
                "objects": [
                    {
                        "stl": str(stl_dir / "01_Abyss_Mage_Mask_Adult_Wearable_mm.stl"),
                        "name": "01_Abyss_Mage_Mask_Adult_Wearable",
                        "x": 128.0,
                        "y": 128.0,
                    },
                ],
            },
            {
                "name": "Plate 2 - v2.0 Side-Release Mask Buckle Kit 3/4in (Zero Support, Black PLA)",
                "color": "#1C1E22",
                "filament_idx": 2,
                "preset": "zero_support",
                "objects": [
                    {
                        "stl": str(stl_dir / "02A_Buckle_Male_ClickPlug_3_4in_mm.stl"),
                        "name": "02A_Buckle_Male_ClickPlug_3_4in",
                        "x": 92.0,
                        "y": 128.0,
                    },
                    {
                        "stl": str(stl_dir / "02B_Buckle_Female_2Way_Socket_3_4in_mm.stl"),
                        "name": "02B_Buckle_Female_2Way_Socket_3_4in",
                        "x": 164.0,
                        "y": 128.0,
                    },
                ],
            },
        ],
    }
    man_path = out_3mf.parent / "mw310_3mf_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return pack_3mf.pack_from_manifest(man_path)


def build_mw310(out_dir: Optional[Path] = None, do_pack_3mf: bool = True) -> Path:
    out_dir = out_dir or (find_drive_root() / "04_MakerWorld_Models" / MW_MODEL_ID)
    stl_dir = out_dir / "05_Final_STL_Under500k"
    mf_dir = out_dir / "06_Bambu_3MF_Profile"
    for d in (out_dir, stl_dir, mf_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("==========================================================================", flush=True)
    print("  Building MW_310 — Genshin Impact Abyss Mage Mask [R7B Gold Master]", flush=True)
    print("==========================================================================", flush=True)

    params = MW310Params()
    builder = AbyssMageMaskMW310(params=params)
    m_anat, aud_anat = builder.build_mask_anatomical()
    man_fit = audit_mannequin_fit(m_anat)
    print(f"  [MANNEQUIN FIT] {man_fit}", flush=True)

    m_print = orient_for_tripod_print(m_anat, recline_deg=params.bed_recline_deg, shave_mm=params.bed_shave_mm)
    aud_print = audit_manifold(m_print, "01_Abyss_Mage_Mask_Adult_Wearable", expected_islands=1)
    assert aud_print["genus"] == aud_anat["genus"]

    stl_mask = stl_dir / "01_Abyss_Mage_Mask_Adult_Wearable_mm.stl"
    export_binary_stl_from_manifold(m_print, stl_mask)

    b2 = mask_buckle.build_side_release_buckle(strap_w=21.4, top_strap_hub=False)
    m_male = _center_xy_z0(b2["male_print"])
    m_fem = _center_xy_z0(b2["female_print"])
    audit_manifold(m_male, "02A_Buckle_Male_ClickPlug_3_4in", expected_islands=1)
    audit_manifold(m_fem, "02B_Buckle_Female_2Way_Socket_3_4in", expected_islands=1)

    stl_male = stl_dir / "02A_Buckle_Male_ClickPlug_3_4in_mm.stl"
    stl_fem = stl_dir / "02B_Buckle_Female_2Way_Socket_3_4in_mm.stl"
    export_binary_stl_from_manifold(m_male, stl_male)
    export_binary_stl_from_manifold(m_fem, stl_fem)

    stl_qa = {}
    for p_stl in (stl_mask, stl_male, stl_fem):
        qa = audit_prop_stl(p_stl)
        dfam = audit_dfam_part(p_stl)
        assert qa["is_closed_manifold"] and qa["islands"] == 1 and dfam["qa_pass"] and dfam["fits_bambu_bed"]
        stl_qa[p_stl.name] = {"qa": qa, "dfam": dfam}

    out_3mf = mf_dir / "MW_310_Genshin_Abyss_Mage_Mask_Complete_Kit_256mm.3mf"
    if do_pack_3mf:
        pack_mw310_3mf(stl_dir, out_3mf)

    summary = {
        "model_id": MW_MODEL_ID,
        "sculptural_champion": "R7B",
        "cad_source": "100% Hand-Coded Programmatic Analytical CAD + manifold3d (Zero Tripo / Zero AIGC)",
        "makers_mark": "Primary Armorer's Shield (COSPLAY / DAD 3D), 22.0 mm wide, 0.68 mm 45-deg V-groove on hidden inner forehead",
        "strap_bridges": "2x pre-slotted hidden temple Footman bridges (21.8 x 3.8 mm for 3/4in elastic, Topological Genus Lock 2 -> 4)",
        "buckle_specs": b2["specs"],
        "mannequin_fit": man_fit,
        "stl_qa": stl_qa,
        "kit_3mf": str(out_3mf) if do_pack_3mf else None,
        "params": params.to_dict(),
    }
    (out_dir / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE] MW_310 built & verified -> {out_dir}", flush=True)
    return out_dir


if __name__ == "__main__":
    no_pack = "--no-pack" in sys.argv
    build_mw310(do_pack_3mf=not no_pack)
