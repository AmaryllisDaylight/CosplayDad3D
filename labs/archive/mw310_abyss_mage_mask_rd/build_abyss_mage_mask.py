#!/usr/bin/env python3
"""
Programmatic Zero-Tripo 3D CAD Engine — Abyss Mage Mask (Genshin Impact)
========================================================================
100% hand-coded analytical parametric CAD + exact C++ `manifold3d` watertight booleans
(ZERO Tripo / ZERO AI mesh — eligible for MakerWorld Exclusive Model Program!).

Geometry Architecture:
  - Trace-locked 100% bilaterally symmetric 2-view orthographic blueprint (`concept_front_0deg` + `concept_side_90deg`)
  - Exact star-shaped polar `(r, phi)` bullnose shell with symmetric vertex alignment straight down `X = 0`
    so the iconic Abyss Mage vertical central spine has ZERO diagonal mesh triangulation artifacts!
  - Blended C^inf analytical surface:
      Y(x, z) = y_spine(z) + dY(z) * [w_ridge(z) * f_ridge(x, z) + (1 - w_ridge(z)) * f_dome(u)] + cheek_sculpt(x, z)
    producing a crisp-yet-smooth central keel from forehead crown to rounded owl beak tip + plump convex owl cheeks
    wrapping gracefully around an adult human face.
  - Smooth beveled oval eye cutouts aligned with Adult Head Mannequin pupils (`X = ±32 mm, Z = 84 mm`).
  - Optional ergonomic cosplay hardware pass (enabled once aesthetic shell champion converges):
      * 2 hidden pre-slotted supra-auricular temple Footman strap bridges (3/4" elastic, 21.8 x 3.8 mm tunnel,
        strict Topological Genus Lock `genus_after == genus_before + 2` — exterior poke mathematically impossible!)
      * Official `@CosplayDad3D` Primary Armorer's Shield (`COSPLAY / DAD 3D`, 22.0 mm wide, 0.68 mm 45-deg V-groove)
        debossed cleanly onto the hidden smooth inner upper forehead (zero front bleed!)
      * Standard `@CosplayDad3D` v2.0 Long-Lever 3-Prong Fastex Side-Release Mask Buckle (`cosplaydad.cad.mask_buckle`)
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import manifold3d as m3d
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from shapely.geometry import Polygon as ShpPoly

from cosplaydad.cad import maker_mark as mm_stamp
from cosplaydad.cad import mask_buckle
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold
from cosplaydad.config import find_drive_root, find_mannequins_dir

SESSION_DIR = (
    find_drive_root()
    / "05_Concept_Vault_And_Lookbooks"
    / "AutoLab_Abyss_Mage_Mask_Genshin_Impact"
)
BP_JSON = SESSION_DIR / "00_Blueprint" / "abyss_2view_blueprint.json"
BP_JSON_PLAGUE = SESSION_DIR / "00_Blueprint" / "abyss_2view_blueprint_plague.json"
MANNEQUIN_PATH = find_mannequins_dir() / "Adult_Cosplay_Head_Mannequin_mm.stl"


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
class MaskParams:
    # Overall scale & mannequin placement
    target_height_mm: float = 196.0
    width_scale: float = 1.00
    wall_half_t: float = 2.25          # 4.50 mm smooth solid wearable shell
    y_apex_mm: float = -59.5           # Foremost beak/nose mid-surface apex (-Y forward)
    z_eye_mannequin_mm: float = 84.5   # Aligns eye vertical center with adult pupils (Z = 84.0 mm)

    # Side-profile depth & sculptural form
    depth_scale: float = 0.86          # ~114 mm total depth -> clears adult ears cleanly (Y_max ~ +54 vs ear +64.1)
    crown_recede_scale: float = 0.90   # Forehead rearward dome sweep
    beak_forward_boost_mm: float = 0.0 # Optional extra forward beak curve adjustment
    beak_tip_tuck_mm: float = 0.0      # Optional beak tip Y tuck
    crown_arch_smooth: bool = False    # R2+: C^inf smooth crown arch
    forehead_fullness_mm: float = 0.0  # Legacy R2 experimental knob (keep 0.0 for pure porcelain!)
    side_rim_fullness_mm: float = 0.0  # Legacy R2 experimental knob
    upper_rim_ergo_taper_mm: float = 0.0  # Legacy R2 experimental knob
    pure_convex_arch: bool = False     # R3+: Pure monotonic strictly-convex crown arch & side profile (ZERO dent, ZERO crown tab, 0 mm3 skull clash!)
    smooth_horizontal_crown: bool = False  # R4+: True 180-deg horizontal-tangent rounded crown arch (`sqrt(1-u^2)*(1-c*u)`) -> zero top corner in 90-deg side view!
    crown_arch_taper_c: float = 0.54   # R4+: Forehead arch ergonomic taper coefficient (keeps 0.0000 mm3 skull clearance!)
    rear_cheek_y_mm: float = 54.0      # R3+: Rearmost cheek rim Y (mm; ears start at +64.1 -> +54 gives +10.1 mm ear clearance!)
    crown_y_mm: float = -10.0          # R3+: Crown apex Y (mm; skull front at Z=170 is +4.4 -> -10 gives +14.4 mm forehead crown clearance!)
    upper_arch_p: float = 1.50         # R3+: Convex arch exponent from cheek (zn=0.46) to crown (zn=1.0)
    beak_slim_mm: float = 0.0          # R3+: Subtle perimeter trim on lower beak S-curve (zn < 0.25) compensating normal offset bloat!
    eye_outer_locked: bool = False     # R3+: Keep outer eye edge 100% locked to concept while subtly widening only medial edge for pupil OPEN_WINDOW!
    eye_view_blend: float = 0.0        # R4+: Blend eye extrusion direction toward straight -Y sightline (0.0=local normal, 0.65=wide clean front aperture & +12 deg wearer FOV!)

    # Short Plague-Doctor / Owl Beak Mode (R6+, matching user's Genshin Electro Abyss Mage profile!)
    plague_beak_mode: bool = False     # R6+: Sculpted forward-projecting hooked short plague beak + concave nasal bridge inflection!
    beak_proj_mm: float = 62.0         # Forward (-Y) beak projection past the nasal bridge / eye dome (mm)
    beak_inflection_zn: float = 0.56   # Vertical height (z_n) where the concave nasal inflection transitions into the beak culmen
    beak_root_half_w_mm: float = 40.0  # Lateral blend half-width of the upper beak root between/below the eyes (mm)
    beak_lat_power: float = 1.75       # Cross-sectional beak arch fullness (1.4=sleek keel, 2.1=fuller tubular bird beak)
    beak_keel_blend: float = 0.42      # Crisp central culmen spine weight along top of the projecting beak
    beak_rim_sweep_scale: float = 1.00 # Scales how tightly the lower cheek/beak underside sweeps forward into the beak tip
    beak_tip_hook_mm: float = 0.0      # Optional extra downward-forward tip refinement
    use_plague_blueprint: bool = False # Load `abyss_2view_blueprint_plague.json` side curves
    plague_full_dome: bool = False     # R7+: Drive full continuous forehead dome + smooth nasal inflection + stout short plague beak directly from plague blueprint!
    plague_depth_ratio: float = 0.88   # R7+: Total side depth / height ratio (0.85=compact stout short plague mask, 0.95=full concept depth)
    plague_brow_fullness: float = 1.00 # R7+: Controls upper forehead dome forward fullness (1.0=exact blueprint curve!)

    # Central sculptural vertical ridge (forehead -> nasal bridge -> owl beak spine)
    ridge_weight_crown: float = 0.30   # Gentle central brow spine at upper forehead
    ridge_weight_eyes: float = 0.42    # Crisp smooth dihedral between the eyes
    ridge_weight_beak: float = 0.64    # Pronounced sculpted owl beak keel
    ridge_crest_r_crown: float = 7.5   # Softer crest radius at top forehead (mm)
    ridge_crest_r_eyes: float = 4.6    # Clean readable ridge between eyes (mm)
    ridge_crest_r_beak: float = 2.8    # Sleek owl beak spine radius (mm)
    dome_alpha: float = 0.88           # Transverse face-wrap convexity (0.80..0.94)

    # Plump owl cheek sculpting & subtle brow modeling
    cheek_puff_mm: float = 2.6         # Subtle forward sculptural cheek fullness below eyes
    cheek_puff_x_n: float = 0.28       # Normalized |x| center of cheek fullness
    cheek_puff_z_n: float = 0.36       # Normalized z center of cheek fullness (lower-mid cheek lobe)
    cheek_puff_sig_x: float = 0.14
    cheek_puff_sig_z: float = 0.13
    ridge_groove_flatten: float = 0.0  # Extra slight hollow under eye sockets (0 = pure smooth)

    # Eye cutouts (ergonomic + visual fidelity)
    eye_medial_shift_mm: float = 1.6   # Subtle medial shift toward nose so adult pupils (±32mm) sit cleanly inside OPEN_WINDOW!
    eye_scale_w: float = 1.02
    eye_scale_h: float = 1.00
    eye_front_bevel_mm: float = 1.10   # Smooth rounded outer eye chamfer
    eye_back_bevel_mm: float = 1.95    # Wider inner viewing flare (zero visual change from front!)

    # Mesh resolution
    n_phi_half: int = 160              # 320 total perimeter segments (exact symmetry on X=0!)
    n_r_inner: int = 48
    n_rim_arc: int = 10

    # Ergonomic hardware options (toggleable so pure sculpture rounds stay clean)
    include_bridges: bool = False
    include_makers_mark: bool = False
    bridge_z_mm: float = 112.0         # Supra-auricular temple bridge Z (cleanly above ears Z=104.6 mm!)
    bridge_inset_u_mm: float = 15.5    # Inward distance from outer rim along surface
    makers_mark_z_mm: float = 138.0    # Hidden inner center forehead Z
    makers_mark_w_mm: float = 22.0
    makers_mark_depth_mm: float = 0.68

    # Bed print orientation
    bed_recline_deg: float = 20.0
    bed_shave_mm: float = 0.85

    def to_dict(self) -> dict:
        return asdict(self)


class AbyssMageMaskBuilder:
    def __init__(self, params: MaskParams, bp_path: Path = BP_JSON):
        self.p = params
        self.bp = json.loads(Path(bp_path).read_text(encoding="utf-8"))
        f = self.bp["front"]
        s = self.bp["side"]

        self.H = float(params.target_height_mm)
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

        # Vertical placement on Adult Head Mannequin:
        # Eye center (z_n = eye_cz_n) lands at Z = params.z_eye_mannequin_mm!
        self.z_bot_mm = self.p.z_eye_mannequin_mm - self.eye_cz_n * self.H
        self.z_top_mm = self.z_bot_mm + self.H
        self.z_origin_mm = self.z_bot_mm + self.z_origin_n * self.H

        # Precompute clean y_spine(z_n) and dY_total(z_n) in mm
        # Merge y_rear smoothly into y_spine at very tips (z_n -> 0 and z_n -> 1) where x_edge -> 0
        self._build_side_curves()

    def _build_side_curves(self) -> None:
        zn = self.z_grid_s
        x_edge_mm = np.interp(zn, self.z_grid_f, self.x_edge_grid) * self.H * self.p.width_scale

        if self.p.pure_convex_arch and self.p.plague_full_dome:
            # R7+ CONTINUOUS FULL-DOME SHORT PLAGUE MASK (ZERO nasal kink, plump brow, stout hooked beak, 0 mm3 skull clash!):
            from scipy.ndimage import gaussian_filter1d

            S_mm = self.H * float(self.p.plague_depth_ratio)
            y_rear_pk = float(self.y_rear_n.max())
            # 1. Exact continuous front spine y_spine_full(zn) from crown -> plump rounded brow -> concave nasal inflection -> hooked beak tip!
            yf_raw_mm = self.p.rear_cheek_y_mm - (y_rear_pk - self.y_front_n) * S_mm
            # Smoothly blend upper forehead fullness toward crown_y_mm while preserving full plump brow arc!
            crown_w = smoothstep(0.84, 1.00, zn)
            yf_full = yf_raw_mm * (1.0 - crown_w) + (
                yf_raw_mm * 0.65 + self.p.crown_y_mm * 0.35
            ) * crown_w
            # Optional gentle brow fullness scaling above zn = 0.52
            if abs(self.p.plague_brow_fullness - 1.0) > 1e-4:
                brow_env = smoothstep(0.48, 0.72, zn) * smoothstep(1.00, 0.90, zn)
                yf_full = yf_full - (self.p.plague_brow_fullness - 1.0) * 18.0 * brow_env
            yf_full = gaussian_filter1d(yf_full, sigma=2.2, mode="nearest")

            # 2. Construct the smooth underlying face-dome spine `yf_dome(zn)` that follows the plump brow &
            #    continues smoothly down the face WITHOUT the protruding beak (so beak protrudes strictly cleanly
            #    out from the plump face dome with ZERO horizontal kink between the eyes!).
            z_inf = float(self.p.beak_inflection_zn)
            idx_inf = int(np.argmin(np.abs(zn - z_inf)))
            # Linear/quadratic gentle continuation of brow spine below z_inf (tangent-matched!)
            slope_inf = float((yf_full[min(idx_inf + 4, len(zn) - 1)] - yf_full[max(idx_inf - 2, 0)]) / max(zn[min(idx_inf + 4, len(zn) - 1)] - zn[max(idx_inf - 2, 0)], 1e-6))
            # Clamp slope gently so face dome curves mildly forward across mid-face then stops around nose/mouth plane
            y_inf = float(yf_full[idx_inf])
            t_below = np.clip((z_inf - zn) / max(z_inf, 1e-6), 0.0, 1.0)
            # Smooth continuation: drops gently forward by ~14mm then curves mildly down (zero kink at z_inf!)
            yf_dome = yf_full.copy()
            below_m = zn < z_inf
            # Hermite-smooth continuation matching y_inf and slope_inf at t_below=0
            dy_cont = -min(max(slope_inf * z_inf, 0.0), 42.0) * (t_below - 0.55 * t_below * t_below)
            yf_dome[below_m] = y_inf + dy_cont[below_m]
            # Ensure yf_dome >= yf_full everywhere (beak ALWAYS projects forward -Y from face dome!)
            yf_dome = np.maximum(yf_dome, yf_full)
            yf_dome = gaussian_filter1d(yf_dome, sigma=3.0, mode="nearest")
            yf_dome = np.maximum(yf_dome, yf_full)

            # Exact forward beak protrusion above the smooth plump face dome!
            beak_extra = np.maximum(yf_dome - yf_full, 0.0)
            # Ensure zero beak bleed above z_inf + 0.06
            beak_extra = beak_extra * smoothstep(z_inf + 0.06, z_inf - 0.08, zn)

            # 3. Rear perimeter y_rim(zn):
            #    - Lower half (zn <= 0.46): follows exact swept plague-beak underside from hooked tip to rear_cheek_y_mm!
            #    - Upper half (zn >= 0.46): PURE STRICTLY CONVEX CRANIAL ARCH up to crown (0.0000 mm3 skull clash!)
            zn_peak = 0.46
            idx_pk = int(np.argmin(np.abs(zn - zn_peak)))
            y_tip_plague = float(yf_full[0])
            y_rim = np.zeros_like(zn)

            yr_lo = self.y_rear_n[: idx_pk + 1]
            t_lo = (yr_lo - yr_lo[0]) / max(float(yr_lo[-1] - yr_lo[0]), 1e-6)
            t_lo = np.power(np.clip(t_lo, 0.0, 1.0), 1.0 / max(self.p.beak_rim_sweep_scale, 0.4))
            y_rim[: idx_pk + 1] = y_tip_plague + (self.p.rear_cheek_y_mm - y_tip_plague) * t_lo

            u_up = np.clip((zn[idx_pk:] - zn_peak) / (1.0 - zn_peak), 0.0, 1.0)
            y_crown_pt = float(yf_full[-1])
            if self.p.smooth_horizontal_crown:
                g_up = np.sqrt(np.maximum(1.0 - u_up * u_up, 0.0)) * (1.0 - self.p.crown_arch_taper_c * u_up)
                y_rim[idx_pk:] = y_crown_pt + (self.p.rear_cheek_y_mm - y_crown_pt) * g_up
            else:
                y_rim[idx_pk:] = y_crown_pt + (self.p.rear_cheek_y_mm - y_crown_pt) * (
                    1.0 - np.power(u_up, self.p.upper_arch_p)
                )

            y_rim = gaussian_filter1d(y_rim, sigma=2.8, mode="nearest")
            y_rim[0] = y_tip_plague
            y_rim[-1] = y_crown_pt

            # Base dome rim (for cheeks/upper dome) vs swept plague beak rim
            y_rim_base = y_rim.copy()
            # Keep base dome rim >= yf_dome so dy_base is clean and positive
            y_rim_base = np.maximum(y_rim_base, yf_dome)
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
            return

        if self.p.pure_convex_arch:
            # R3+ PURE MONOTONIC CONVEX ANATOMICAL CURVES (zero dents, zero crown tab, zero forehead wrinkles!):
            # 1. Front spine y_spine(zn): silky continuous convex owl arc from beak tip -> nose/beak apex -> crown!
            #    Uses smooth blueprint spine shape cleanly anchored from y_apex_mm to crown_y_mm!
            yf_raw = self.y_front_n.copy()
            # Normalize front spine cleanly: min = 0 (at apex zn ~ 0.26), crown (zn=1) = 1.0
            yf_min = float(yf_raw.min())
            yf_crown = float(yf_raw[-1]) - yf_min
            yf_norm = (yf_raw - yf_min) / max(yf_crown, 1e-6)
            # Smoothly add gentle forward beak sweep around zn ~ 0.24 if requested
            yf_mm = self.p.y_apex_mm + (self.p.crown_y_mm - self.p.y_apex_mm) * yf_norm
            if abs(self.p.beak_forward_boost_mm) > 1e-6:
                beak_env = np.exp(-0.5 * ((zn - 0.25) / 0.16) ** 2)
                yf_mm = yf_mm - self.p.beak_forward_boost_mm * beak_env
            if abs(self.p.beak_tip_tuck_mm) > 1e-6:
                tip_env = np.exp(-0.5 * (zn / 0.12) ** 2)
                yf_mm = yf_mm + self.p.beak_tip_tuck_mm * tip_env
            # Re-anchor exact crown point and apex cleanly
            yf_mm = yf_mm - float(yf_mm.min()) + self.p.y_apex_mm
            # Smoothly scale upper half so yf_mm[-1] hits crown_y_mm exactly
            idx_min = int(np.argmin(yf_mm))
            zn_apex = float(zn[idx_min])
            up_mask = zn > zn_apex
            if np.any(up_mask):
                if self.p.smooth_horizontal_crown:
                    # Smooth horizontal-tangent front crown dome: `1 - sqrt(1 - t_up^p_f)` rolls smoothly
                    # backward with infinite dy/dz right at zn = 1.0 -> silky rounded crown top in 90-deg side view!
                    t_up = np.clip((zn[up_mask] - zn_apex) / max(1.0 - zn_apex, 1e-6), 0.0, 1.0)
                    f_arch_front = 1.0 - np.sqrt(np.maximum(1.0 - np.power(t_up, 1.85), 0.0))
                    # Blend 75% blueprint spine + 25% pure elliptic crown dome so nose/brow curve stays faithful while top 15% rounds cleanly!
                    cur_span = max(float(yf_mm[-1] - self.p.y_apex_mm), 1e-6)
                    bp_norm = (yf_mm[up_mask] - self.p.y_apex_mm) / cur_span
                    w_dome = 0.35 + 0.65 * smoothstep(0.68, 1.0, zn[up_mask])
                    blend_up = (1.0 - w_dome) * bp_norm + w_dome * f_arch_front
                    yf_mm[up_mask] = self.p.y_apex_mm + (self.p.crown_y_mm - self.p.y_apex_mm) * blend_up
                else:
                    cur_span = max(float(yf_mm[-1] - self.p.y_apex_mm), 1e-6)
                    tgt_span = float(self.p.crown_y_mm - self.p.y_apex_mm)
                    yf_mm[up_mask] = self.p.y_apex_mm + (yf_mm[up_mask] - self.p.y_apex_mm) * (tgt_span / cur_span)

            # 2. Rear rim y_rim(zn):
            #    - Lower half (zn <= 0.46): follows the exact graceful owl-beak & concave lower-cheek sweep
            #      from beak tip y_spine(0) cleanly back to rear_cheek_y_mm!
            #    - Upper half (zn >= 0.46): PURE STRICTLY CONVEX SMOOTH ARCH from rear_cheek_y_mm up to crown_y_mm!
            zn_peak = 0.46
            y_rim = np.zeros_like(zn)
            idx_pk = int(np.argmin(np.abs(zn - zn_peak)))
            yr_lo_raw = self.y_rear_n[: idx_pk + 1]
            t_lo = (yr_lo_raw - yr_lo_raw[0]) / max(float(yr_lo_raw[-1] - yr_lo_raw[0]), 1e-6)
            t_lo = np.clip(t_lo, 0.0, 1.0)
            y_rim[: idx_pk + 1] = yf_mm[0] + (self.p.rear_cheek_y_mm - yf_mm[0]) * t_lo

            u_up = np.clip((zn[idx_pk:] - zn_peak) / (1.0 - zn_peak), 0.0, 1.0)
            if self.p.smooth_horizontal_crown:
                # True horizontal-tangent elliptic arch `sqrt(1 - u^2) * (1 - c * u)`!
                # Zero corner at crown (dg/du -> -inf at u=1) AND ergonomic clearance over adult skull frontal bone!
                g_up = np.sqrt(np.maximum(1.0 - u_up * u_up, 0.0)) * (1.0 - self.p.crown_arch_taper_c * u_up)
                y_rim[idx_pk:] = self.p.crown_y_mm + (self.p.rear_cheek_y_mm - self.p.crown_y_mm) * g_up
            else:
                y_rim[idx_pk:] = self.p.crown_y_mm + (self.p.rear_cheek_y_mm - self.p.crown_y_mm) * (
                    1.0 - np.power(u_up, self.p.upper_arch_p)
                )
            # Gentle Gaussian smoothing across the zn=0.46 join (excluding very top 3 pts so exact horizontal tangent stays crisp!)
            from scipy.ndimage import gaussian_filter1d
            if self.p.smooth_horizontal_crown:
                y_rim_s = gaussian_filter1d(y_rim, sigma=3.0, mode="nearest")
                w_keep_top = smoothstep(0.90, 0.99, zn)
                y_rim = y_rim_s * (1.0 - w_keep_top) + y_rim * w_keep_top
            else:
                y_rim = gaussian_filter1d(y_rim, sigma=3.5, mode="nearest")
            y_rim[0] = yf_mm[0]
            y_rim[-1] = yf_mm[-1]

            dy_mm = np.maximum(y_rim - yf_mm, 0.0)
            # Soft physical safeguard near extreme tips so shell rim never folds
            tip_cap = 1.85 * x_edge_mm
            k_s = 8.0
            h_s = np.clip(0.5 + 0.5 * (tip_cap - dy_mm) / k_s, 0.0, 1.0)
            dy_mm = dy_mm * h_s + tip_cap * (1.0 - h_s) - k_s * h_s * (1.0 - h_s)
            dy_mm = np.maximum(dy_mm, 0.0)
            dy_mm[0] = 0.0
            dy_mm[-1] = 0.0

            self._y_spine_grid = yf_mm
            self._dy_total_grid = dy_mm

            # 3. Optional Short Plague-Beak forward projection curves (R6+):
            #    Keeps upper forehead & rear cranial arch 100% locked (0.0000 mm3 skull clash!),
            #    while sweeping the central beak forward with exact concave nasal inflection &
            #    arched underside cheek-to-beak margin matching `concept_side_90deg_plague.png`!
            if self.p.plague_beak_mode:
                from scipy.ndimage import gaussian_filter1d

                z_inf = float(self.p.beak_inflection_zn)
                # Extract exact forward beak protrusion curve from plague side blueprint below z_inf!
                idx_inf = int(np.argmin(np.abs(zn - z_inf)))
                y_f_inf = float(self.y_front_n[idx_inf])
                raw_pro = np.where(zn <= z_inf, np.maximum(y_f_inf - self.y_front_n, 0.0), 0.0)
                # Normalize so peak protrusion = 1.0, smooth gently across inflection for crisp-yet-organic S-curve!
                pro_max = max(float(raw_pro.max()), 1e-6)
                pro_n = raw_pro / pro_max
                pro_n = gaussian_filter1d(pro_n, sigma=2.2, mode="nearest")
                # Guarantee zero bleed above z_inf + 0.08
                pro_n = pro_n * smoothstep(z_inf + 0.09, z_inf - 0.05, zn)
                pro_n = pro_n / max(float(pro_n.max()), 1e-6)
                self._beak_extra_grid = pro_n * float(self.p.beak_proj_mm)

                # Update lower rim (zn <= 0.46) so the underside of the hooked plague beak sweeps smoothly
                # forward from rear_cheek_y_mm -> hooked beak tip `yf_mm[0] - beak_extra[0]`!
                y_tip_plague = float(yf_mm[0] - self._beak_extra_grid[0])
                yr_lo_p = self.y_rear_n[: idx_pk + 1]
                t_lo_p = (yr_lo_p - yr_lo_p[0]) / max(float(yr_lo_p[-1] - yr_lo_p[0]), 1e-6)
                t_lo_p = np.power(np.clip(t_lo_p, 0.0, 1.0), 1.0 / max(self.p.beak_rim_sweep_scale, 0.4))
                y_rim_p = y_rim.copy()
                y_rim_p[: idx_pk + 1] = y_tip_plague + (self.p.rear_cheek_y_mm - y_tip_plague) * t_lo_p
                y_rim_p = gaussian_filter1d(y_rim_p, sigma=2.8, mode="nearest")
                y_rim_p[0] = y_tip_plague
                y_rim_p[-1] = yf_mm[-1]
                # Store the plague lower-rim adjustment so rim follows the swept beak underside cleanly!
                self._y_rim_plague_grid = y_rim_p
                self._y_rim_base_grid = y_rim
            else:
                self._beak_extra_grid = np.zeros_like(zn)
                self._y_rim_plague_grid = y_rim
                self._y_rim_base_grid = y_rim
            return

        # Front spine curve (relative to apex = 0, positive = rearward +Y)
        yf_mm = self.y_front_n * self.H * self.p.depth_scale

        # Allow tuning crown sweep separately from lower face
        crown_blend = smoothstep(0.50, 1.0, zn)
        yf_mm = yf_mm * (1.0 - crown_blend + crown_blend * self.p.crown_recede_scale)

        # Optional smooth beak forward boost around lower beak/nose (z_n ~ 0.15..0.40)
        if abs(self.p.beak_forward_boost_mm) > 1e-6:
            beak_env = np.exp(-0.5 * ((zn - 0.24) / 0.14) ** 2)
            yf_mm = yf_mm - self.p.beak_forward_boost_mm * beak_env
        if abs(self.p.beak_tip_tuck_mm) > 1e-6:
            tip_env = np.exp(-0.5 * (zn / 0.10) ** 2)
            yf_mm = yf_mm + self.p.beak_tip_tuck_mm * tip_env

        # Shift so minimum is at y_apex_mm
        yf_mm = yf_mm - float(yf_mm.min()) + self.p.y_apex_mm

        # Rear rim span dY(z_n) = (y_rear - y_front) * H * depth_scale
        raw_dy = np.maximum(self.y_rear_n - self.y_front_n, 0.0) * self.H * self.p.depth_scale

        # Optional mid-cheek rear wrap fullness (matches side-profile rear belly smoothly)
        if abs(self.p.side_rim_fullness_mm) > 1e-6:
            cheek_rear_env = np.exp(-0.5 * ((zn - 0.44) / 0.22) ** 2)
            raw_dy = raw_dy + self.p.side_rim_fullness_mm * cheek_rear_env

        # Optional ergonomic upper-forehead rim sweep (clears adult skull frontal bone Z=115..165mm cleanly!)
        if abs(self.p.upper_rim_ergo_taper_mm) > 1e-6:
            # Peaks smoothly across Z_n = 0.72..0.92 (where mask narrows across adult frontal bone)
            ergo_env = smoothstep(0.56, 0.80, zn) * smoothstep(1.00, 0.92, zn)
            raw_dy = np.maximum(raw_dy - self.p.upper_rim_ergo_taper_mm * ergo_env, 0.0)

        x_edge_mm = np.interp(zn, self.z_grid_f, self.x_edge_grid) * self.H * self.p.width_scale

        if self.p.crown_arch_smooth:
            # R2+ silky C^inf crown arch & beak tip closure:
            # Smoothly blend front spine toward a rounded crown arch near z_n -> 1 so
            # side profile has a silky smooth dome top instead of a sharp corner!
            crown_arc = smoothstep(0.80, 1.0, zn)
            yf_mm = yf_mm + (0.032 * self.H * self.p.depth_scale) * (crown_arc ** 2.0)
            yf_mm = yf_mm - float(yf_mm.min()) + self.p.y_apex_mm

            # Smooth C^inf minimum (`smin`) between raw_dy and physical tip cap `k_cap * x_edge_mm`
            # so dY -> 0 strictly smoothly as x_edge -> 0 with ZERO pinch/crease!
            k_cap = 1.45
            cap = k_cap * x_edge_mm
            k_s = 14.0  # smooth blending radius (mm)
            h_s = np.clip(0.5 + 0.5 * (cap - raw_dy) / k_s, 0.0, 1.0)
            dy_mm = raw_dy * h_s + cap * (1.0 - h_s) - k_s * h_s * (1.0 - h_s)
            dy_mm = np.maximum(dy_mm, 0.0)
            dy_mm[0] = 0.0
            dy_mm[-1] = 0.0
        else:
            # Legacy R1 closure
            tip_cap = 2.6 * x_edge_mm
            dy_mm = np.minimum(raw_dy, tip_cap)
            end_env = smoothstep(0.0, 0.035, zn) * smoothstep(1.0, 0.965, zn)
            dy_mm = dy_mm * (0.25 + 0.75 * end_env)
            dy_mm[0] = 0.0
            dy_mm[-1] = 0.0

        self._y_spine_grid = yf_mm
        self._dy_total_grid = dy_mm

    def eval_polar_edge_mm(self, phi: np.ndarray | float) -> Tuple[np.ndarray, np.ndarray]:
        """
        Evaluates exact bilaterally symmetric outer contour `(x_edge, z_edge)` in mm
        for any polar angle `phi` (0 = +X wearer-left, +pi/2 = crown, -pi/2 = beak tip).
        """
        phi_a = np.asarray(phi, dtype=np.float64)
        # Fold angle into [-pi/2, +pi/2] by exact bilateral reflection across the Y-Z symmetry plane!
        # cos(phi) carries sign of X; sin(phi) determines folded angle asin(sin(phi)) in [-pi/2, +pi/2]
        s_phi = np.sin(phi_a)
        c_phi = np.cos(phi_a)
        phi_fold = np.arcsin(np.clip(s_phi, -1.0, 1.0))
        r_n = np.interp(phi_fold, self.phis_right, self.r_right)
        r_mm = r_n * self.H
        x_mm = r_mm * c_phi * self.p.width_scale
        z_mm = self.z_origin_mm + r_mm * s_phi
        return x_mm, z_mm

    def eval_x_edge_at_z(self, z_mm: np.ndarray) -> np.ndarray:
        zn = np.clip((z_mm - self.z_bot_mm) / self.H, 0.0, 1.0)
        return np.interp(zn, self.z_grid_f, self.x_edge_grid) * self.H * self.p.width_scale

    def eval_mid_surface(self, x_mm: np.ndarray, z_mm: np.ndarray) -> np.ndarray:
        """
        Evaluates the silky-smooth 3D mid-surface `P(x, z) = (x, Y(x, z), z)` in adult mannequin coordinates.
        """
        x = np.asarray(x_mm, dtype=np.float64)
        z = np.asarray(z_mm, dtype=np.float64)
        zn = np.clip((z - self.z_bot_mm) / self.H, 0.0, 1.0)

        y_spine = np.interp(zn, self.z_grid_s, self._y_spine_grid)
        dy_total = np.interp(zn, self.z_grid_s, self._dy_total_grid)
        x_edge = np.maximum(self.eval_x_edge_at_z(z), 0.5)

        ax = np.abs(x)
        u = np.clip(ax / x_edge, 0.0, 1.05)

        # 1. Smoothly varying central ridge weight & crest radius from beak (zn=0) -> eyes (zn=0.56) -> crown (zn=1.0)
        t_eye_to_crown = smoothstep(0.55, 0.92, zn)
        t_beak_to_eye = smoothstep(0.12, 0.55, zn)

        w_ridge = (
            self.p.ridge_weight_beak * (1.0 - t_beak_to_eye)
            + self.p.ridge_weight_eyes * t_beak_to_eye * (1.0 - t_eye_to_crown)
            + self.p.ridge_weight_crown * t_eye_to_crown
        )
        # Gently soften ridge right at extreme beak tip (zn < 0.08) and extreme crown (zn > 0.93)
        r_crest = (
            self.p.ridge_crest_r_beak * (1.0 - t_beak_to_eye)
            + self.p.ridge_crest_r_eyes * t_beak_to_eye * (1.0 - t_eye_to_crown)
            + self.p.ridge_crest_r_crown * t_eye_to_crown
        )
        r_crest = r_crest + 5.0 * smoothstep(0.08, 0.0, zn) + 5.0 * smoothstep(0.90, 1.0, zn)

        # Soft-keel hyperbolic ridge basis (C^inf at x=0, analytically -> u^2 as x_edge -> 0!)
        num_r = np.sqrt(x * x + r_crest * r_crest) - r_crest
        den_r = np.sqrt(x_edge * x_edge + r_crest * r_crest) - r_crest
        f_ridge = np.where(den_r > 1e-6, num_r / np.maximum(den_r, 1e-6), u * u)

        # 2. Convex elliptical face-wrap dome basis
        a = float(np.clip(self.p.dome_alpha, 0.25, 0.965))
        u_cl = np.clip(u, 0.0, 1.0)
        den_d = 1.0 - math.sqrt(1.0 - a * a)
        f_dome = (1.0 - np.sqrt(np.maximum(1.0 - (a * u_cl) ** 2, 1e-8))) / den_d
        # Extrapolate linearly if u slightly > 1.0 (for finite-diff stencils near edge)
        slope_edge = (a * a / math.sqrt(1.0 - a * a)) / den_d
        f_dome = np.where(u > 1.0, 1.0 + slope_edge * (u - 1.0), f_dome)

        # Blended base surface
        y_val = y_spine + dy_total * (w_ridge * f_ridge + (1.0 - w_ridge) * f_dome)

        # 3. Plump owl cheek fullness (symmetric soft Gaussian cheek lobes below eye level, vanishing at x=0 and rim!)
        if abs(self.p.cheek_puff_mm) > 1e-6:
            xn = ax / self.H
            g_cheek = np.exp(
                -0.5
                * (
                    ((xn - self.p.cheek_puff_x_n) / self.p.cheek_puff_sig_x) ** 2
                    + ((zn - self.p.cheek_puff_z_n) / self.p.cheek_puff_sig_z) ** 2
                )
            )
            # Multiply by smooth zero-at-centerline and zero-at-rim envelope so ridge & rim silhouette stay razor-pure!
            env_x = smoothstep(0.04, 0.22, u_cl) * smoothstep(1.0, 0.78, u_cl)
            y_val = y_val - self.p.cheek_puff_mm * g_cheek * env_x

        # 4. Ergonomic lateral forehead dome lift (gives rounded skull-hugging brow clearance over frontal bones!)
        if abs(self.p.forehead_fullness_mm) > 1e-6:
            fh_z = smoothstep(0.56, 0.76, zn) * smoothstep(1.00, 0.88, zn)
            # Peaks across lateral brow/forehead (u ~ 0.35..0.90), vanishes cleanly at x=0 spine and u->1 rim!
            fh_u = smoothstep(0.05, 0.35, u_cl) * smoothstep(1.02, 0.84, u_cl)
            y_val = y_val - self.p.forehead_fullness_mm * fh_z * fh_u

        # 5. Short Plague-Doctor / Owl Beak Forward Sculpture (R6+):
        #    Projects the sculpted beak cleanly forward (-Y) out from between the eyes while
        #    blending smoothly into the plump owl cheeks and sweeping the lower beak rim forward!
        if self.p.plague_beak_mode:
            beak_extra = np.interp(zn, self.z_grid_s, self._beak_extra_grid)
            y_rim_p = np.interp(zn, self.z_grid_s, self._y_rim_plague_grid)
            y_rim_b = np.interp(zn, self.z_grid_s, self._y_rim_base_grid)
            rim_pull = np.maximum(y_rim_b - y_rim_p, 0.0)  # >= 0: pulls lower beak rim forward toward hooked tip!

            # Lateral envelope of the beak prow:
            #   - Below zn ~ 0.22 (pure narrow beak zone), x_edge <= beak_root_half_w -> spans the entire beak width!
            #   - Between zn = 0.22..0.56 (beak root between/below eyes), smoothly confines the beak prow to
            #     `w_eff = min(x_edge, beak_root_half_w_mm)` so plump outer cheeks & eyes stay completely un-distorted!
            w_root = float(self.p.beak_root_half_w_mm)
            # Smooth C^inf min between x_edge and w_root
            k_w = 8.0
            hw = np.clip(0.5 + 0.5 * (w_root - x_edge) / k_w, 0.0, 1.0)
            w_beak = x_edge * hw + w_root * (1.0 - hw) - k_w * hw * (1.0 - hw)
            w_beak = np.maximum(w_beak, 1.0)

            s_b = np.clip(ax / w_beak, 0.0, 1.5)
            # Combine vaulted bird-beak arch `(1 - s^p)` with crisp central culmen keel ridge!
            # Smoothly falls to 0 at s >= 1 (using quintic smoothstep on s^p so C^2 continuous at beak-cheek junction!)
            t_b = np.clip(1.0 - s_b, 0.0, 1.0)
            arch_b = np.power(t_b, self.p.beak_lat_power) * (1.0 + self.p.beak_lat_power * (1.0 - t_b) * 0.45)
            arch_b = np.clip(arch_b, 0.0, 1.0)
            # Crisp rounded central spine crest along top of beak (r_b = 2.4 mm)
            r_b = 2.4 + 3.5 * smoothstep(0.10, 0.0, zn)
            k_num = np.sqrt(x * x + r_b * r_b) - r_b
            k_den = np.sqrt(w_beak * w_beak + r_b * r_b) - r_b
            keel_b = np.clip(1.0 - np.where(k_den > 1e-6, k_num / np.maximum(k_den, 1e-6), s_b * s_b), 0.0, 1.0)
            # Smooth outer fade so keel also meets cheek with zero crease
            keel_b = keel_b * smoothstep(1.05, 0.65, s_b)

            kb = float(self.p.beak_keel_blend)
            lat_beak = (1.0 - kb) * arch_b + kb * keel_b
            # Right near outer rim of cheeks (u > 0.85 where zn > 0.25), keep rim strictly locked to y_rim_p!
            # On narrow beak (zn < 0.22), rim_pull pulls the rim forward to y_rim_p while beak_extra projects the spine!
            # Blend smoothly: at u=0 -> total pull = beak_extra; at u=1 -> total pull = rim_pull!
            # Since beak_extra >= rim_pull everywhere on beak, decompose:
            #   pull(x, z) = rim_pull * (u^1.6) + beak_extra * lat_beak * (1 - u^1.6) ... even cleaner:
            #   y_target = y_val - rim_pull - (beak_extra - rim_pull) * lat_beak  (monotone, exact at x=0 and u=1!)
            excess_spine = np.maximum(beak_extra - rim_pull, 0.0)
            # Wait: rim_pull should ONLY pull the lower beak/cheek margin forward (`u` toward rim) and the beak interior!
            # At x=0: pull = rim_pull + excess_spine * 1.0 = max(beak_extra, rim_pull) = beak_extra!
            # At u=1 on narrow beak (s_b = 1 -> lat_beak = 0): pull = rim_pull -> hits y_rim_p EXACTLY!
            # At u=1 on upper cheeks (zn > 0.46): rim_pull = 0, lat_beak = 0 -> pull = 0 -> ZERO change to cheeks/ears/forehead!
            y_val = y_val - rim_pull - excess_spine * lat_beak

        return np.stack([x, y_val, z], axis=-1)

    def eval_surface_frame(
        self, x_mm: np.ndarray, z_mm: np.ndarray, eps: float = 0.08
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Returns `(P, Tx, Tz, N_out)` where `N_out` points OUTWARD (generally `-Y` forward & `±X` outward)."""
        P = self.eval_mid_surface(x_mm, z_mm)
        Px = (self.eval_mid_surface(x_mm + eps, z_mm) - self.eval_mid_surface(x_mm - eps, z_mm)) / (2.0 * eps)
        Pz = (self.eval_mid_surface(x_mm, z_mm + eps) - self.eval_mid_surface(x_mm, z_mm - eps)) / (2.0 * eps)
        N = np.cross(Px, Pz)
        N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
        Tx = Px / np.maximum(np.linalg.norm(Px, axis=-1, keepdims=True), 1e-12)
        Tz = Pz / np.maximum(np.linalg.norm(Pz, axis=-1, keepdims=True), 1e-12)
        return P, Tx, Tz, N

    def build_base_bullnose_shell(self) -> m3d.Manifold:
        """
        Builds the silky-smooth, closed 2-manifold Abyss Mage shell with:
          - Exact bilateral symmetry on `phi` including exact spine vertices at `phi = -pi/2` and `+pi/2`!
          - Semicircular bullnose comfort rim (`R = wall_half_t`) around the entire 360-deg perimeter!
          - Mid-surface rim subtly inset so outer bullnose crest matches the 2D silhouette 1:1!
        """
        nh = self.p.n_phi_half
        # Symmetric phi grid from -pi/2 (bottom beak spine) CCW around +X to +pi/2 (crown) and around -X back to -pi/2
        phis_r = np.linspace(-0.5 * math.pi, +0.5 * math.pi, nh + 1)
        phis_l = np.linspace(+0.5 * math.pi, +1.5 * math.pi, nh + 1)[1:-1]
        phis = np.concatenate([phis_r, phis_l])
        n_phi = len(phis)

        x_edge, z_edge = self.eval_polar_edge_mm(phis)
        # Optional subtle beak S-curve trim so outer normal offset doesn't bloat the slender beak taper!
        if abs(self.p.beak_slim_mm) > 1e-6:
            zn_e = np.clip((z_edge - self.z_bot_mm) / self.H, 0.0, 1.0)
            beak_w = smoothstep(0.28, 0.14, zn_e) * smoothstep(0.0, 0.04, zn_e)
            x_edge = np.sign(x_edge) * np.maximum(np.abs(x_edge) - self.p.beak_slim_mm * beak_w, 0.0)
        dx_edge = x_edge
        dz_edge = z_edge - self.z_origin_mm
        rad_edge = np.hypot(dx_edge, dz_edge)

        # Compute exact outward rim unit vector in (x, z) so bullnose adds `HALF_T` cleanly up to the exact blueprint edge
        P_e, _, _, N_e = self.eval_surface_frame(x_edge, z_edge)
        # Projection of +HALF_T * N_e onto radial outward direction in XZ (so outer front surface doesn't bloat past silhouette!)
        ht = self.p.wall_half_t
        # Inset mid-surface perimeter slightly by `ht * 0.65` radially so bullnose apex hits the blueprint cleanly
        r_inset_frac = np.clip(1.0 - (ht * 0.72) / np.maximum(rad_edge, 12.0), 0.90, 0.985)

        r_inner = np.linspace(0.035, 1.0, self.p.n_r_inner)
        # Concentrate rings subtly near outer rim for smooth curvature
        r_inner = 0.035 + (1.0 - 0.035) * np.power(np.linspace(0.0, 1.0, self.p.n_r_inner), 0.92)

        prof_scale: List[float] = []
        prof_w: List[float] = []
        prof_rim_extra: List[float] = []  # Extra radial mm for bullnose arc

        # Front rings (inner -> edge base)
        for rv in r_inner:
            prof_scale.append(float(rv))
            prof_w.append(+ht)
            prof_rim_extra.append(0.0)

        # Semicircular bullnose rim around outer perimeter (alpha: 0 -> pi)
        n_arc = self.p.n_rim_arc
        for k in range(1, n_arc):
            ang = math.pi * (k / n_arc)
            prof_scale.append(1.0)
            prof_w.append(ht * math.cos(ang))
            prof_rim_extra.append(ht * 0.72 * math.sin(ang))

        # Back rings (edge base -> inner)
        for rv in r_inner[::-1]:
            prof_scale.append(float(rv))
            prof_w.append(-ht)
            prof_rim_extra.append(0.0)

        n_rings = len(prof_scale)
        verts_list: List[np.ndarray] = []

        # Front Center Pole at (0, z_origin_mm)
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
                # Asymptotic inner-wall X-clamp: prevents steep narrow bird-beak inner walls from crossing X=0!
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

        # Back Center Pole
        verts_list.append((P0 - ht * N0).reshape(1, 3))

        verts = np.vstack(verts_list)
        idx_back_pole = len(verts) - 1

        faces: List[Tuple[int, int, int]] = []
        # Front cap fan
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((0, 1 + j, 1 + jn))
        # Ring quads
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

    def get_eye_loop_mm(self, side: int) -> Tuple[np.ndarray, np.ndarray]:
        """
        Returns exact closed eye loop `(x_loop, z_loop)` in mm for `side = +1` (wearer's left, +X)
        or `side = -1` (wearer's right, -X), applying optional ergonomic medial expansion & scaling.
        """
        pts = self.eye_xy_n.copy()
        cx_n = float(np.mean(pts[:, 0]))
        cz_n = float(np.mean(pts[:, 1]))
        x_mm = (cx_n + (pts[:, 0] - cx_n) * self.p.eye_scale_w) * self.H * self.p.width_scale
        if self.p.eye_outer_locked:
            # Lock the outer edge 100% to the concept silhouette, expanding ONLY the medial side slightly
            # so adult pupils (X=±32mm) sit cleanly inside OPEN_WINDOW with zero outer cheek bloat!
            x_min_e = float(x_mm.min())
            x_max_e = float(x_mm.max())
            span_e = max(x_max_e - x_min_e, 1e-6)
            t_med = np.clip((x_max_e - x_mm) / span_e, 0.0, 1.0)
            x_mm = x_mm - self.p.eye_medial_shift_mm * np.power(t_med, 1.15)
        else:
            x_mm = x_mm - self.p.eye_medial_shift_mm
        z_mm = self.z_bot_mm + (cz_n + (pts[:, 1] - cz_n) * self.p.eye_scale_h) * self.H
        if side < 0:
            x_mm = -x_mm[::-1]
            z_mm = z_mm[::-1]
        return x_mm, z_mm

    def _extrude_beveled_cutter(
        self,
        x_loop: np.ndarray,
        z_loop: np.ndarray,
        w_levels: List[Tuple[float, float]],
    ) -> m3d.Manifold:
        """
        Extrudes a closed 2D `(x, z)` contour along the curved surface normal `N_out` with
        multi-ring front & back chamfers/bevels!
        """
        area = 0.5 * float(np.sum(x_loop * np.roll(z_loop, -1) - np.roll(x_loop, -1) * z_loop))
        if area < 0:
            x_loop = x_loop[::-1].copy()
            z_loop = z_loop[::-1].copy()

        n = len(x_loop)
        dx = np.roll(x_loop, -1) - np.roll(x_loop, 1)
        dz = np.roll(z_loop, -1) - np.roll(z_loop, 1)
        nlen = np.hypot(dx, dz)
        # For CCW loop in (x, z), outward normal is (dz, -dx)
        nx = dz / np.maximum(nlen, 1e-12)
        nz = -dx / np.maximum(nlen, 1e-12)

        rings = []
        v_blend = float(np.clip(self.p.eye_view_blend, 0.0, 0.85))
        front_axis = np.array([0.0, -1.0, 0.0], dtype=np.float64)
        for w_off, exp_mm in w_levels:
            xc = x_loop + exp_mm * nx
            zc = z_loop + exp_mm * nz
            P, _, _, N = self.eval_surface_frame(xc, zc)
            if v_blend > 1e-6:
                # Blend cutter extrusion direction toward straight -Y sightline!
                # Eliminates thick oblique inner-wall shadow crescent in 0-deg front view & widens wearer FOV!
                D = (1.0 - v_blend) * N + v_blend * front_axis[None, :]
                D = D / np.maximum(np.linalg.norm(D, axis=-1, keepdims=True), 1e-12)
                # Keep exact wall penetration depth along N by scaling w_off by 1 / (D . N)
                cos_dn = np.maximum(np.sum(D * N, axis=-1, keepdims=True), 0.55)
                rings.append(P + (w_off / cos_dn) * D)
            else:
                rings.append(P + w_off * N)

        pts2d = np.ascontiguousarray(np.column_stack([x_loop, z_loop]), dtype=np.float64)
        cap_tris = np.asarray(m3d.triangulate([pts2d]), dtype=np.int64)
        assert len(cap_tris) > 0, "Failed to triangulate eye cutout loop!"

        verts = np.vstack(rings)
        faces: List[Tuple[int, int, int]] = []
        m_rings = len(rings)
        for k in range(m_rings - 1):
            b0, b1 = k * n, (k + 1) * n
            for i in range(n):
                inext = (i + 1) % n
                faces.append((b0 + i, b0 + inext, b1 + inext))
                faces.append((b0 + i, b1 + inext, b1 + i))
        for t in cap_tris:
            faces.append((int(t[0]), int(t[2]), int(t[1])))
        top_b = (m_rings - 1) * n
        for t in cap_tris:
            faces.append((top_b + int(t[0]), top_b + int(t[1]), top_b + int(t[2])))

        return mesh_to_manifold(verts, np.array(faces, dtype=np.uint32))

    def build_eye_cutters(self) -> Tuple[m3d.Manifold, m3d.Manifold]:
        ht = self.p.wall_half_t
        fb = self.p.eye_front_bevel_mm
        bb = self.p.eye_back_bevel_mm
        # Smooth multi-step rounded-chamfer profile (gives silky curved eye rims matching the concept!)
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
        return (
            self._extrude_beveled_cutter(xL, zL, w_levels),
            self._extrude_beveled_cutter(xR, zR, w_levels),
        )

    def build_pre_slotted_temple_bridge(self, side: int) -> m3d.Manifold:
        """
        Pre-slotted hidden internal Footman temple strap bridge (`3/4"` / 20 mm elastic -> `21.8 x 3.8 mm` tunnel!)
        anchored cleanly above the ears (`Z ≈ bridge_z_mm = 112 mm`, mannequin ear top = `104.6 mm`).
        Built & slotted in isolation (`m_bridge - m_tunnel`) BEFORE unioning onto the mask shell so exterior
        front-face pokes are mathematically impossible (enforced by Topological Genus Lock!).
        """
        ht = self.p.wall_half_t
        w_in = -ht
        z_c = float(self.p.bridge_z_mm)
        x_rim = float(self.eval_x_edge_at_z(np.array([z_c]))[0])

        # Local tangent frame on the inner curved shell at (side * x_center, z_c):
        # `u` goes inward from the outer rim toward the eye (u = 0 at rim, increasing inward);
        # `v` runs vertically along the rim (strap width = 21.8 mm along Z/rim!)
        # Wait: check eye clearance! Eye outer edge at z=112mm is x ≈ 58..61mm; outer rim at z=112mm is x ≈ 85mm ->
        # ~24 mm solid temple cheek border! Place bridge tightly inside the rim (`u ∈ [6.5, 19.0]` -> x ≈ 66..78 mm)
        # so it is 100% hidden behind the temple AND 100% clear of the eye opening!
        u0, u1 = 6.2, 18.4
        v_half = 14.8  # 29.6 mm vertical span (accommodates 21.8 mm tunnel + 3.9 mm solid top/bottom posts)

        def map_uv(u_arr: np.ndarray, v_arr: np.ndarray, w_arr: np.ndarray) -> np.ndarray:
            z_cur = z_c + v_arr
            xr_cur = self.eval_x_edge_at_z(z_cur)
            # Step inward along the curved surface (approximate arc length along X: dx ≈ u * cos_slope)
            x_cur = side * np.maximum(xr_cur - u_arr * 0.78, 8.0)
            P, _, _, N = self.eval_surface_frame(x_cur, z_cur)
            return P + w_arr[..., None] * N

        # Rounded rectangle loop in (u, v)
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
        area = 0.5 * float(np.sum(uv_loop[:, 0] * np.roll(uv_loop[:, 1], -1) - np.roll(uv_loop[:, 0], -1) * uv_loop[:, 1]))
        if area < 0:
            uv_loop = uv_loop[::-1].copy()

        n = len(uv_loop)
        du = np.roll(uv_loop[:, 0], -1) - np.roll(uv_loop[:, 0], 1)
        dv = np.roll(uv_loop[:, 1], -1) - np.roll(uv_loop[:, 1], 1)
        nlen = np.hypot(du, dv)
        in_u = -dv / np.maximum(nlen, 1e-12)
        in_v = du / np.maximum(nlen, 1e-12)
        cap_tris = np.asarray(m3d.triangulate([np.ascontiguousarray(uv_loop, dtype=np.float64)]), dtype=np.int64)

        w_profile = [
            (w_in - 6.8, 2.0),
            (w_in - 5.2, 0.8),
            (w_in - 0.5, 0.0),
            (w_in + 1.45, 0.2),  # Embeds 1.45 mm into the 4.50 mm wall -> leaves 3.05 mm solid white front wall!
        ]
        rings = []
        for w_val, inset in w_profile:
            uc = uv_loop[:, 0] + inset * in_u
            vc = uv_loop[:, 1] + inset * in_v
            rings.append(map_uv(uc, vc, np.full(n, w_val)))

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

        # Diamond-tip gabled tunnel (`21.8 mm` wide along v x `3.8 mm` tall along w, 0 supports!)
        u_vals = np.linspace(u0 - 5.0, u1 + 5.0, 16)
        vw_prof = np.array([
            [-10.9, w_in - 1.95],
            [-9.2,  w_in - 3.85],
            [+9.2,  w_in - 3.85],
            [+10.9, w_in - 1.95],
            [+9.2,  w_in - 0.05],
            [-9.2,  w_in - 0.05],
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
        m_tunnel = mesh_to_manifold(verts_t, np.array(faces_t, dtype=np.uint32))

        return m_bridge - m_tunnel

    def build_inner_makers_mark_cutter(self) -> m3d.Manifold:
        """
        Debosses the official `@CosplayDad3D` Primary Armorer's Shield (`COSPLAY / DAD 3D`, >= 20 mm wide,
        0.68 mm 45-deg self-supporting V-groove) onto the hidden smooth inner center forehead wall!
        """
        ht = self.p.wall_half_t
        img, base_w, base_h = mm_stamp.make_full_stamp_mask(px_per_mm=9.0)
        scale = self.p.makers_mark_w_mm / 30.0
        cw = base_w * scale
        ch = base_h * scale

        arr = np.asarray(img, dtype=np.float32) > 127.0
        H_px, W_px = arr.shape
        px_mm = cw / W_px
        sdf = (distance_transform_edt(arr) - distance_transform_edt(~arr)) * px_mm
        pen = np.where(
            sdf > 0.0,
            np.minimum(self.p.makers_mark_depth_mm, sdf * 1.0),
            np.maximum(-0.85, sdf * 1.25),
        )

        # Mirror X so text reads left-to-right when looking into the inside of the mask (from +Y looking -Y)!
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

    def build_mask_anatomical(self) -> Tuple[m3d.Manifold, dict]:
        m_shell = self.build_base_bullnose_shell()
        m_eye_L, m_eye_R = self.build_eye_cutters()
        m_mask = m_shell - m_eye_L - m_eye_R

        if self.p.include_makers_mark:
            m_mask = m_mask - self.build_inner_makers_mark_cutter()

        aud_pre = audit_manifold(m_mask, "AbyssMage_BaseShell", expected_islands=1)
        assert aud_pre["genus"] == 2, f"Expected base genus=2 (2 eyes), got {aud_pre['genus']}!"

        if self.p.include_bridges:
            m_br_R = self.build_pre_slotted_temple_bridge(-1)
            m_br_L = self.build_pre_slotted_temple_bridge(+1)
            m_mask = m_mask + m_br_R + m_br_L
            aud_post = audit_manifold(m_mask, "AbyssMage_WithTempleBridges", expected_islands=1)
            assert aud_post["genus"] == aud_pre["genus"] + 2, (
                f"GENUS LOCK FAILED: expected {aud_pre['genus'] + 2}, got {aud_post['genus']}!"
            )
            print(
                f"  [GENUS LOCK OK] genus {aud_pre['genus']} -> {aud_post['genus']} "
                f"(+2 pre-slotted hidden temple bridges, 0 exterior pokes!)",
                flush=True,
            )
            return m_mask, aud_post

        return m_mask, aud_pre


def orient_for_print(mask_anat: m3d.Manifold, recline_deg: float = 20.0, shave_mm: float = 0.85) -> m3d.Manifold:
    """
    Orients the Abyss Mage Mask upright with a gentle backward recline so the bottom beak tip & lower
    cheek curves sit cleanly with a tiny flat hidden bottom landing pad at `Z = 0.0 mm` (zero stair-stepping
    on the smooth white front surface, fits any 256 x 256 x 256 mm Bambu plate with generous margin!).
    """
    rad = math.radians(-recline_deg)
    c, s = math.cos(rad), math.sin(rad)
    mat = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, c,   -s,  0.0],
        [0.0, s,    c,  0.0],
    ], dtype=np.float64)
    m_rot = mask_anat.transform(mat)
    bb = m_rot.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    zmin = bb[2]
    m_c = m_rot.translate([-cx, -cy, -zmin - shave_mm])
    shaver = m3d.Manifold.cube([360.0, 360.0, 30.0], center=False).translate([-180.0, -180.0, -30.0])
    m_out = m_c - shaver
    bb2 = m_out.bounding_box()
    return m_out.translate([0.0, 0.0, -bb2[2]])


def audit_mannequin_fit(mask_man: m3d.Manifold) -> dict:
    """Quantitative 3D fit, vision raycast, and collision audit against `Adult_Cosplay_Head_Mannequin_mm.stl`."""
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
    }

    ray_inter = trimesh.ray.ray_triangle.RayMeshIntersector(mask_tm)
    clearances = {}
    for lname, pt in landmarks.items():
        if any(k in lname for k in ("Cheek", "Temple")):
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

    ear_band = mask_tm.vertices[(mask_tm.vertices[:, 2] >= 40.0) & (mask_tm.vertices[:, 2] <= 110.0)]
    max_y_ear_band = float(ear_band[:, 1].max()) if len(ear_band) else float(mask_tm.bounds[1, 1])
    ear_clear_y = round(64.1 - max_y_ear_band, 2)

    report = {
        "mannequin_collision_vol_mm3": round(inter_vol, 4),
        "global_min_face_clearance_mm": min_global_mm,
        "ear_front_clearance_y_mm": ear_clear_y,
        "max_y_ear_band_mm": round(max_y_ear_band, 2),
        "landmark_clearances_mm": clearances,
    }
    print(
        f"  [MANNEQUIN FIT] Collision={inter_vol:.4f} mm3 | MinClear={min_global_mm:.2f} mm | "
        f"EarClear={ear_clear_y:.1f} mm | Pupils=({clearances['Right_Pupil']}, {clearances['Left_Pupil']})",
        flush=True,
    )
    return report
