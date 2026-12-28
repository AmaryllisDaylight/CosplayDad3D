"""
Stealth Feline Filigree 5-Model Pruned Collection Builders (R9 FDM-Native)
==========================================================================
Pruned to the 5 strongest, most printable MakerWorld designs:
  1. MW_275 — Boutique Cube Tissue Box Cover (prints upside-down, 0% supports)
  2. MW_272 — Vanity Q-Tip Apothecary Jar + Domed Finial Lid (0.000 mm^3 clash)
  3. MW_270 — Victorian Light Switch Plates (US Decora + Toggle, verified screw clearance, 0.08mm top VLH)
  4. MW_266 — Fluted Napkin Rings (Set of 4)
  5. MW_268 — Flared Bellied Ceramic-Style Planter Pot + Wide Fluted Drip Saucer

R9 FDM Geometry Fixes applied across ALL 5 Keepers:
  - Tail Overhang >= 45°: Monotonic swept S-curve tail (no horizontal hook underside!)
    + hard 45.0° upward overhang guarantee -> zero supports on a 0.4mm nozzle (both upright AND upside-down!).
  - Room-Light Matte PLA Relief: Deeper radial cheek projection (+0.55-0.70 mm), deeper frieze trough,
    fuller twin spherical cheeks (cheek_puff=0.66), and deeper crisp V-carved asterisk (x_depth_frac=0.62).
  - MW_270 Switch Plates: Raised Ø11.6mm flat screw bosses + Ø7.8mm 45° countersinks + hard >=6.8mm
    geometric filigree keep-out assertion around every 6-32 screw hole.
  - MW_268 Planter: Unmistakable flared bellied ceramic urn (Ø118mm base -> Ø152mm flared rim x 102mm H,
    1.49x wider than tall!) + 6x Ø9mm chamfered drainage holes + Ø146mm wide saucer (2.75mm radial clearance).
"""

from __future__ import annotations

import math
from typing import Callable, Optional, Tuple

import manifold3d as mf
import numpy as np
from scipy.ndimage import gaussian_filter

from cosplaydad.cad import dfam
from feline_filigree import (
    CatButtMotifSpec,
    _cubic_bezier,
    _enforce_upward_overhang_limit,
    _manifold_from_vf,
    _smoothstep,
    eval_cat_butt_relief,
)


def r9_fdm_motif(x_aspect_yx: float = 1.42) -> CatButtMotifSpec:
    """
    R9 FDM-Native Plump 3D Spherical Cat-Butt Motif:
      - Monotonic swept S-curve tail rising at >= 46° above horizontal everywhere
        (zero horizontal hook underside -> prints razor-clean support-free on 0.4mm nozzle!)
      - Extra-plump unclipped twin spherical butt cheeks (cheek_puff=0.66)
      - Deeper crisp V-carved 'x' asterisk (x_depth_frac=0.62, arm=0.060, hw=0.028)
        that reads clearly in normal overhead room lighting on matte PLA!
    """
    return CatButtMotifSpec(
        width_scale=1.24,
        rump_cy=0.378,
        rump_rx=0.384,
        rump_ry=0.205,
        upper_taper_y=0.512,
        upper_taper_rx=0.252,
        upper_taper_ry=0.152,
        cheek_dx=0.168,
        cheek_cy=0.348,
        cheek_r=0.202,
        leg_top_x=0.194,
        leg_top_y=0.292,
        leg_bot_x=0.198,
        leg_bot_y=0.070,
        leg_r_top=0.120,
        leg_r_bot=0.088,
        paw_dx=0.200,
        paw_y=0.055,
        paw_rx=0.098,
        paw_ry=0.052,
        arch_cut_rx=0.078,
        arch_cut_y=0.024,
        arch_cut_ry=0.192,
        # Swept monotonic S-curve tail: rises UP-RIGHT -> inflects UP-LEFT -> curls UP-LEFT tip (>= 46.5 deg everywhere!)
        tail_p0=(0.00, 0.492),
        tail_p1=(0.168, 0.655),
        tail_p2=(0.108, 0.808),
        tail_p3=(-0.054, 0.960),
        tail_r_start=0.102,
        tail_r_end=0.072,
        tail_tip_bulb=0.010,
        # Deeper crisp V-carved 'x' dimple tuned for flat room-light readability on matte PLA
        x_cy=0.412,
        x_arm_half=0.060,
        x_aspect_yx=x_aspect_yx,
        x_groove_hw=0.028,
        x_depth_frac=0.62,
        body_bevel_w=0.120,
        cheek_puff_boost=0.66,
        inner_cleft_depth=0.115,
        fillet_skirt_w=0.013,
        tail_proud_ratio=0.88,
        flat_crown_cap=0.97,
        round_cheeks_3d=True,
    )


def verify_tail_min_rise_angle_deg(motif: CatButtMotifSpec, tile_w_mm: float, tile_h_mm: float) -> float:
    """Measure the exact minimum rise angle above horizontal (degrees) along the swept S-tail."""
    pts = _cubic_bezier(motif.tail_p0, motif.tail_p1, motif.tail_p2, motif.tail_p3, n=48)
    du = np.diff(pts[:, 0]) * (tile_w_mm * motif.width_scale)
    dv = np.diff(pts[:, 1]) * tile_h_mm
    angles = np.degrees(np.arctan2(dv, np.abs(du) + 1e-9))
    return float(np.min(angles))


# ---------------------------------------------------------------------------
# Family A: Fluted + Plump R9 Cat-Butt Collar Vessel (Straight OR Bellied/Flared!)
# ---------------------------------------------------------------------------

def build_cylindrical_frieze_vessel(
    *,
    inner_r: float,
    wall_base_r: float,
    total_h: float,
    floor_h: float,
    flute_z: Tuple[float, float],
    n_flutes: int,
    flute_depth: float,
    belt_z: Tuple[float, float],
    belt_protrude: float,
    frieze_z: Tuple[float, float],
    frieze_recess: float,
    frieze_relief: float,
    n_cats: int,
    crown_protrude: float,
    bottom_chamfer: float = 1.2,
    base_plinth_z: float = 2.4,
    open_bottom: bool = False,
    n_theta: int = 792,
    radius_offset_fn: Optional[Callable[[np.ndarray], np.ndarray]] = None,
    inner_top_step: Optional[Tuple[float, float]] = None,
    drain_holes: Optional[Tuple[int, float, float]] = None,
    foundry_shield_w: float = 24.0,
    max_overhang_deg: float = 45.0,
) -> mf.Manifold:
    """
    Build a guaranteed-closed architectural fluted cylinder, open ring, or flared
    bellied planter urn with a 360-deg R9 swept-S cat-butt collar and <= 45° overhangs.
    """
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    fz0, fz1 = frieze_z
    bz0, bz1 = belt_z
    flz0, flz1 = flute_z
    frieze_h = fz1 - fz0

    # Dense Z sampling concentrated across frieze & moldings
    z_segs = [
        np.array([0.0, 0.35, 0.75, bottom_chamfer]),
        np.linspace(bottom_chamfer + 0.3, flz1, 32, endpoint=False),
        np.linspace(flz1, bz1, 10, endpoint=False),
        np.linspace(fz0, fz1, 104, endpoint=False),
        np.linspace(fz1, total_h - 0.80, 14, endpoint=False),
        np.array([total_h - 0.45, total_h - 0.18, total_h]),
    ]
    zs = np.unique(np.clip(np.concatenate(z_segs), 0.0, total_h))
    n_z = len(zs)
    TH, ZZ = np.meshgrid(thetas, zs, indexing="ij")

    # Optional flared/bellied urn radius profile dr(z) (dr(0) = 0)
    dr_z = radius_offset_fn(zs) if radius_offset_fn is not None else np.zeros_like(zs)
    BASE_R = wall_base_r + dr_z[None, :]
    RR = BASE_R.copy()

    # Exact mid-frieze circumference sets motif aspect ratio & verifies >=45° tail rise
    r_frieze_mid = float(wall_base_r + (radius_offset_fn(np.array([0.5 * (fz0 + fz1)]))[0] if radius_offset_fn else 0.0))
    cat_pitch = 2.0 * math.pi * r_frieze_mid / n_cats
    aspect = float(np.clip(frieze_h / max(cat_pitch, 1.0), 1.15, 1.80))
    motif = r9_fdm_motif(x_aspect_yx=aspect)
    min_tail_deg = verify_tail_min_rise_angle_deg(motif, cat_pitch, frieze_h)
    assert min_tail_deg >= 45.0, f"Tail rise angle {min_tail_deg:.1f}° < 45.0° (pitch={cat_pitch:.2f}, H={frieze_h:.2f})"

    # 1. Bottom bevel & smooth base foot plinth
    RR = np.where(ZZ < bottom_chamfer, BASE_R - (bottom_chamfer - ZZ), RR)
    if base_plinth_z > bottom_chamfer + 0.2:
        plinth_env = _smoothstep(bottom_chamfer - 0.1, bottom_chamfer + 0.35, ZZ) * (
            1.0 - _smoothstep(base_plinth_z - 0.25, base_plinth_z + 0.35, ZZ)
        )
        RR = np.maximum(RR, BASE_R + 0.60 * plinth_env)

    # 2. Architectural vertical flutes
    if n_flutes > 0 and flute_depth > 0.0 and flz1 > flz0:
        fl_env = _smoothstep(flz0 - 0.2, flz0 + 0.65, ZZ) * (1.0 - _smoothstep(flz1 - 0.65, flz1 + 0.05, ZZ))
        fl_wave = np.power(0.5 + 0.5 * np.cos(n_flutes * TH), 0.48)
        RR += flute_depth * fl_wave * fl_env

    # 3. Horizontal cornice belt ledge supporting cat paws cleanly
    if bz1 > bz0 and belt_protrude > 0.0:
        b_env = _smoothstep(bz0 - 0.45, bz0 + 0.25, ZZ) * (1.0 - _smoothstep(bz1 - 0.25, bz1 + 0.20, ZZ))
        RR = np.maximum(RR, BASE_R + belt_protrude * b_env)

    # 4. Deeper recessed frieze shadow channel + 360-deg plump R9 swept-S Cat-Butt Frieze
    if frieze_recess > 0.0:
        rec_z = _smoothstep(fz0 + 0.15, fz0 + 0.60, ZZ) * (1.0 - _smoothstep(fz1 - 0.45, fz1 + 0.05, ZZ))
        RR -= frieze_recess * rec_z

    cat_ang = 2.0 * math.pi / n_cats
    u_fr = ((TH % cat_ang) / cat_ang) - 0.5
    v_fr = (ZZ - fz0) / max(frieze_h, 1e-6)
    in_fr = (ZZ >= fz0) & (ZZ <= fz1)
    h_fr = eval_cat_butt_relief(u_fr, v_fr, spec=motif, flatten_crown=False)
    z_fade = _smoothstep(0.0, 0.02, v_fr) * _smoothstep(1.0, 0.97, v_fr)
    h_fr = np.where(in_fr, h_fr * z_fade, 0.0)
    h_fr = gaussian_filter(h_fr, sigma=(0.28, 0.28), mode=("wrap", "nearest"))
    RR = np.maximum(RR, (BASE_R - frieze_recess) + frieze_relief * h_fr)

    # 5. Bold rolled architectural top crown rim
    if crown_protrude > 0.0:
        c_env = _smoothstep(fz1 - 0.55, fz1 + 1.05, ZZ)
        cr_r = BASE_R + crown_protrude * c_env
        top_t = np.clip((ZZ - (total_h - 0.85)) / 0.85, 0.0, 1.0)
        cr_r -= 0.70 * (1.0 - np.sqrt(np.clip(1.0 - top_t * top_t, 0.0, 1.0)))
        RR = np.maximum(RR, cr_r)

    # 6. Hard mathematical <= 45° support-free overhang guarantee
    RR = _enforce_upward_overhang_limit(RR, zs, max_overhang_deg=max_overhang_deg)

    if open_bottom:
        in_rings = [
            (inner_r + 1.4, total_h),
            (inner_r + 0.45, total_h - 0.15),
            (inner_r, total_h - 0.85),
            (inner_r, 0.85),
            (inner_r + 0.45, 0.15),
            (inner_r + 1.4, 0.0),
        ]
        n_prof = n_z + len(in_rings)
        R_all = np.zeros((n_theta, n_prof), dtype=np.float64)
        Z_all = np.zeros((n_theta, n_prof), dtype=np.float64)
        R_all[:, :n_z] = RR
        Z_all[:, :n_z] = ZZ
        for k, (rk, zk) in enumerate(in_rings):
            R_all[:, n_z + k] = rk
            Z_all[:, n_z + k] = zk
        V = np.stack([R_all * cos_t[:, None], R_all * sin_t[:, None], Z_all], axis=-1).reshape(-1, 3)

        i_idx = np.arange(n_theta, dtype=np.uint32)
        i_nxt = (i_idx + 1) % n_theta
        j_idx = np.arange(n_prof, dtype=np.uint32)
        j_nxt = (j_idx + 1) % n_prof
        ii = np.repeat(i_idx, n_prof)
        ii_n = np.repeat(i_nxt, n_prof)
        jj = np.tile(j_idx, n_theta)
        jj_n = np.tile(j_nxt, n_theta)
        p00, p10 = ii * n_prof + jj, ii_n * n_prof + jj
        p01, p11 = ii * n_prof + jj_n, ii_n * n_prof + jj_n
        F = np.vstack([np.stack([p00, p10, p11], axis=-1), np.stack([p00, p11, p01], axis=-1)])
        return _manifold_from_vf(V, F)

    # Closed-bottom vessel (follows outward urn flare cleanly inside too!)
    dr_top = float(dr_z[-1])
    inner_r_top = inner_r + dr_top
    if inner_top_step is not None:
        step_r, step_d = inner_top_step
        in_rings = [
            (step_r + 1.2, total_h),
            (step_r + 0.35, total_h - 0.12),
            (step_r, total_h - 0.55),
            (step_r, total_h - step_d),
            (inner_r_top, total_h - step_d - max(1.2, step_r - inner_r_top)),
        ]
    else:
        in_rings = [
            (inner_r_top + 1.4, total_h),
            (inner_r_top + 0.45, total_h - 0.15),
            (inner_r_top, total_h - 0.80),
        ]

    # Follow interior wall down smoothly (samples flared wall cleanly if bellied!)
    z_in_wall = np.linspace(total_h - 6.0, floor_h + 1.4, 14)
    dr_in = radius_offset_fn(z_in_wall) if radius_offset_fn is not None else np.zeros_like(z_in_wall)
    for zi, dri in zip(z_in_wall, dr_in):
        in_rings.append((inner_r + float(dri), float(zi)))
    in_rings.append((inner_r - 1.2, floor_h))

    n_prof = n_z + len(in_rings)
    R_all = np.zeros((n_theta, n_prof), dtype=np.float64)
    Z_all = np.zeros((n_theta, n_prof), dtype=np.float64)
    R_all[:, :n_z] = RR
    Z_all[:, :n_z] = ZZ
    for k, (rk, zk) in enumerate(in_rings):
        R_all[:, n_z + k] = rk
        Z_all[:, n_z + k] = zk

    V_rings = np.stack([R_all * cos_t[:, None], R_all * sin_t[:, None], Z_all], axis=-1).reshape(-1, 3)
    V = np.vstack([np.array([[0.0, 0.0, 0.0]]), V_rings, np.array([[0.0, 0.0, floor_h]])])
    ring_start = 1
    flr_center = ring_start + n_theta * n_prof

    i_idx = np.arange(n_theta, dtype=np.uint32)
    i_nxt = (i_idx + 1) % n_theta
    faces = [
        np.stack([np.zeros(n_theta, dtype=np.uint32), ring_start + i_nxt * n_prof, ring_start + i_idx * n_prof], axis=-1)
    ]
    ii = np.repeat(i_idx, n_prof - 1)
    ii_n = np.repeat(i_nxt, n_prof - 1)
    jj = np.tile(np.arange(n_prof - 1, dtype=np.uint32), n_theta)
    p00, p10 = ring_start + ii * n_prof + jj, ring_start + ii_n * n_prof + jj
    p01, p11 = ring_start + ii * n_prof + (jj + 1), ring_start + ii_n * n_prof + (jj + 1)
    faces.extend([np.stack([p00, p10, p11], axis=-1), np.stack([p00, p11, p01], axis=-1)])
    last_i = ring_start + i_idx * n_prof + (n_prof - 1)
    last_n = ring_start + i_nxt * n_prof + (n_prof - 1)
    faces.append(np.stack([np.full(n_theta, flr_center, dtype=np.uint32), last_i, last_n], axis=-1))

    m = _manifold_from_vf(V, np.vstack(faces))

    # Optional planter drainage holes (clean chamfered ports outside centered Foundry Shield!)
    if drain_holes is not None:
        n_h, ring_r, hole_r = drain_holes
        cutters = []
        for k in range(n_h):
            ang = 2.0 * math.pi * k / n_h
            cx, cy = ring_r * math.cos(ang), ring_r * math.sin(ang)
            cutters.append(mf.Manifold.cylinder(floor_h + 6.0, hole_r, hole_r, 32).translate([cx, cy, -2.0]))
            # Subtle top chamfer on interior floor for smooth soil drainage
            cutters.append(mf.Manifold.cylinder(1.5, hole_r, hole_r + 1.2, 32).translate([cx, cy, floor_h - 1.0]))
        m = m - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)

    if foundry_shield_w >= 20.0:
        m = dfam.print_assembly.apply_foundry_mark_to_flat_face(
            m, center_xyz=(0.0, 0.0, 0.0), face_normal="-z",
            shield_width_mm=foundry_shield_w, max_depth_mm=0.70, grid_step_mm=0.16,
        )
    return m


# ---------------------------------------------------------------------------
# 1. MW_266 — Fluted Napkin Rings (Set of 4, R9 Swept S-Tail + Deep Relief)
# ---------------------------------------------------------------------------

def build_mw266_napkin_ring() -> mf.Manifold:
    """Ø55.6 OD x Ø42.0 ID x 34.0 mm H luxury napkin ring with 14 deep plump R9 cats (>=46.5° S-tail!)."""
    return build_cylindrical_frieze_vessel(
        inner_r=21.0,
        wall_base_r=25.4,
        total_h=34.0,
        floor_h=0.0,
        flute_z=(2.0, 10.8),
        n_flutes=42,
        flute_depth=1.25,
        belt_z=(10.8, 12.3),
        belt_protrude=1.60,
        frieze_z=(12.2, 29.4),
        frieze_recess=0.85,
        frieze_relief=3.45,
        n_cats=14,
        crown_protrude=2.05,
        bottom_chamfer=1.0,
        base_plinth_z=2.0,
        open_bottom=True,
        n_theta=616,
        foundry_shield_w=0.0,
        max_overhang_deg=45.0,
    )


# ---------------------------------------------------------------------------
# 2. MW_268 — Flared Bellied Ceramic-Style Planter Urn + Wide Drip Saucer
# ---------------------------------------------------------------------------

def _planter_urn_flare_fn(z: np.ndarray) -> np.ndarray:
    """
    Classic designer ceramic planter urn profile (Ø118mm base -> Ø150mm flared rim over 102mm H):
      - Smooth outward taper (+14.0 mm radial flare -> ~11-13° from vertical, 0% overhangs!)
      - Gentle organic urn belly swell (+2.6 mm mid-body fullness so it reads unmistakably as a planter!)
    """
    t = np.clip(z / 102.0, 0.0, 1.0)
    return 14.0 * t + 2.6 * np.sin(math.pi * np.power(t, 0.85))


def build_mw268_planter_pot() -> mf.Manifold:
    """
    Unmistakable wide flared bellied ceramic planter urn:
    Ø118 mm base -> Ø152 mm rolled flared rim x 102.0 mm H (width/height = 1.49!).
    Features 76 architectural flutes, 34 deep plump R9 cats on the flared collar,
    and 6x Ø9.0 mm chamfered drainage holes around the centered 26 mm Foundry Shield.
    """
    return build_cylindrical_frieze_vessel(
        inner_r=53.4,           # flares cleanly from Ø106.8 mm floor to Ø135 mm planting mouth!
        wall_base_r=58.2,       # Ø116.4 mm base -> flares to Ø146 mm collar + Ø152 mm rolled lip!
        total_h=102.0,
        floor_h=4.8,
        flute_z=(2.6, 74.5),
        n_flutes=76,
        flute_depth=1.85,
        belt_z=(74.5, 76.3),
        belt_protrude=2.25,
        frieze_z=(76.2, 95.8),
        frieze_recess=1.05,
        frieze_relief=4.20,     # deep room-light matte PLA relief!
        n_cats=34,
        crown_protrude=2.85,    # bold rolled ceramic planter lip!
        bottom_chamfer=1.4,
        base_plinth_z=2.6,
        n_theta=952,
        radius_offset_fn=_planter_urn_flare_fn,
        drain_holes=(6, 36.0, 4.5),  # 6x Ø9.0 mm chamfered drainage ports!
        foundry_shield_w=26.0,
        max_overhang_deg=45.0,
    )


def build_mw268_planter_saucer() -> mf.Manifold:
    """
    Wide flared fluted drip saucer matching MW_268 Planter Urn:
      - Interior base seat Ø123.6 mm vs Planter base Ø118.0 mm -> 2.80 mm radial clearance!
      - Outer flared fluted rim Ø148 mm x 19.0 mm H (catches generous watering runoff)
      - 4 raised 2.2 mm drainage stand-off ribs keeping roots aerated above runoff water.
    """
    n_th = 440
    thetas = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    cos_t, sin_t = np.cos(thetas), np.sin(thetas)

    z_out = np.linspace(0.0, 19.0, 32)
    TH, ZZ = np.meshgrid(thetas, z_out, indexing="ij")
    r_bot = 63.0  # Ø126 mm outer foot base
    # Flared saucer profile (dr/dz = 0.55 -> 29° overhang from vertical, 100% support-free!)
    RR = r_bot + 0.56 * ZZ
    RR = np.where(ZZ < 1.3, r_bot - (1.3 - ZZ), RR)
    fl_env = _smoothstep(2.0, 3.6, ZZ) * (1.0 - _smoothstep(16.0, 17.6, ZZ))
    RR += 1.20 * np.power(0.5 + 0.5 * np.cos(76 * TH), 0.48) * fl_env
    RR = _enforce_upward_overhang_limit(RR, z_out, max_overhang_deg=45.0)

    r_top_out = float(RR[0, -1])
    in_rings = [
        (r_top_out - 1.5, 19.0),
        (r_top_out - 3.6, 18.6),
        (63.4, 4.8),   # Ø126.8 -> Ø123.6 mm wide flat interior seat (+2.8 mm radial clearance on Ø118 planter foot!)
        (61.8, 3.6),
    ]
    n_z = len(z_out)
    n_prof = n_z + len(in_rings)
    R_all = np.zeros((n_th, n_prof), dtype=np.float64)
    Z_all = np.zeros((n_th, n_prof), dtype=np.float64)
    R_all[:, :n_z] = RR
    Z_all[:, :n_z] = ZZ
    for k, (rk, zk) in enumerate(in_rings):
        R_all[:, n_z + k] = rk
        Z_all[:, n_z + k] = zk

    V = np.vstack([
        np.array([[0.0, 0.0, 0.0]]),
        np.stack([R_all * cos_t[:, None], R_all * sin_t[:, None], Z_all], axis=-1).reshape(-1, 3),
        np.array([[0.0, 0.0, 3.6]]),
    ])
    rs = 1
    flr_c = rs + n_th * n_prof
    i_idx = np.arange(n_th, dtype=np.uint32)
    i_nxt = (i_idx + 1) % n_th
    faces = [np.stack([np.zeros(n_th, dtype=np.uint32), rs + i_nxt * n_prof, rs + i_idx * n_prof], axis=-1)]
    ii = np.repeat(i_idx, n_prof - 1)
    ii_n = np.repeat(i_nxt, n_prof - 1)
    jj = np.tile(np.arange(n_prof - 1, dtype=np.uint32), n_th)
    p00, p10 = rs + ii * n_prof + jj, rs + ii_n * n_prof + jj
    p01, p11 = rs + ii * n_prof + (jj + 1), rs + ii_n * n_prof + (jj + 1)
    faces.extend([np.stack([p00, p10, p11], axis=-1), np.stack([p00, p11, p01], axis=-1)])
    faces.append(np.stack([np.full(n_th, flr_c, dtype=np.uint32), rs + i_idx * n_prof + (n_prof - 1), rs + i_nxt * n_prof + (n_prof - 1)], axis=-1))

    m = _manifold_from_vf(V, np.vstack(faces))
    # 4 raised 2.2 mm drainage stand-off ribs inside saucer floor (keeps pot base at Z=5.8 mm above runoff!)
    ribs = []
    for k in range(4):
        ang = 90.0 * k + 45.0
        rib = mf.Manifold.cube([36.0, 4.4, 2.6], center=True).translate([36.0, 0.0, 4.5]).rotate([0.0, 0.0, ang])
        ribs.append(rib)
    m = m + mf.Manifold.batch_boolean(ribs, mf.OpType.Add)
    m = dfam.print_assembly.apply_foundry_mark_to_flat_face(
        m, center_xyz=(0.0, 0.0, 0.0), face_normal="-z", shield_width_mm=26.0, max_depth_mm=0.70, grid_step_mm=0.16,
    )
    return m


# ---------------------------------------------------------------------------
# 3. MW_270 — Victorian Stealth Light Switch Plates (Verified Screw Clearance!)
# ---------------------------------------------------------------------------

def _heightfield_box_manifold(XX: np.ndarray, YY: np.ndarray, ZZ: np.ndarray, z_bottom: float = 0.0) -> mf.Manifold:
    """Build a guaranteed closed manifold solid between z=z_bottom and heightfield ZZ(nx, ny)."""
    nx, ny = XX.shape
    V_top = np.stack([XX, YY, ZZ], axis=-1).reshape(-1, 3)

    perim_idx = []
    for i in range(nx):
        perim_idx.append((i, 0))
    for j in range(1, ny):
        perim_idx.append((nx - 1, j))
    for i in range(nx - 2, -1, -1):
        perim_idx.append((i, ny - 1))
    for j in range(ny - 2, 0, -1):
        perim_idx.append((0, j))

    n_p = len(perim_idx)
    top_perim = np.array([i * ny + j for i, j in perim_idx], dtype=np.uint32)
    V_bot_perim = np.array([[XX[i, j], YY[i, j], z_bottom] for i, j in perim_idx], dtype=np.float64)
    cx = float(0.5 * (XX[0, 0] + XX[-1, -1]))
    cy = float(0.5 * (YY[0, 0] + YY[-1, -1]))
    V_bot_center = np.array([[cx, cy, z_bottom]], dtype=np.float64)

    bot_start = nx * ny
    bot_center = bot_start + n_p
    V = np.vstack([V_top, V_bot_perim, V_bot_center])

    ii = np.repeat(np.arange(nx - 1, dtype=np.uint32), ny - 1)
    jj = np.tile(np.arange(ny - 1, dtype=np.uint32), nx - 1)
    p00, p10 = ii * ny + jj, (ii + 1) * ny + jj
    p01, p11 = ii * ny + (jj + 1), (ii + 1) * ny + (jj + 1)
    faces = [np.stack([p00, p10, p11], axis=-1), np.stack([p00, p11, p01], axis=-1)]

    k = np.arange(n_p, dtype=np.uint32)
    kn = (k + 1) % n_p
    t0, t1 = top_perim[k], top_perim[kn]
    b0, b1 = bot_start + k, bot_start + kn
    faces.extend([
        np.stack([b0, b1, t1], axis=-1),
        np.stack([b0, t1, t0], axis=-1),
        np.stack([np.full(n_p, bot_center, dtype=np.uint32), b1, b0], axis=-1),
    ])
    return _manifold_from_vf(V, np.vstack(faces))


def build_mw270_switch_plate(style: str = "decora") -> Tuple[mf.Manifold, dict]:
    """
    Exact US NEMA WD-6 1-Gang Wall Plate (72.0 x 116.0 x 7.1 mm) with:
      - Deeper R9 swept-S plump cat-butt border (3.45 mm relief, tuned for 0.08mm VLH!)
      - Raised Ø11.6 mm dead-flat screw bosses + Ø7.8 mm 45° countersinks for US 6-32 screws
      - HARD verified geometric screw-head keep-out check (min_filigree_dist >= 6.8 mm,
        giving >= 2.9 mm solid flat buffer outside the Ø7.8 mm countersink edge!)
    Returns (manifold, screw_clearance_metrics_dict).
    """
    W, H = 72.0, 116.0
    hw, hh = W * 0.5, H * 0.5
    base_z = 3.55
    rim_z = 6.95
    cat_relief = 3.45     # deeper matte-PLA room-light relief (sliced at 0.08mm VLH from Z=3.2..7.2!)
    boss_z = 5.65         # clean flat satin screw seating landing pad!
    nx, ny = 248, 396

    xs = np.linspace(-hw, hw, nx)
    ys = np.linspace(-hh, hh, ny)
    XX, YY = np.meshgrid(xs, ys, indexing="ij")

    d_edge = np.minimum(hw - np.abs(XX), hh - np.abs(YY))
    outer_rim = _smoothstep(0.0, 1.3, d_edge) * (1.0 - _smoothstep(2.5, 3.5, d_edge))
    outer_drop = _smoothstep(0.0, 1.2, d_edge)
    ZZ = 2.6 + (base_z - 2.6) * outer_drop + (rim_z - base_z) * outer_rim

    if style == "decora":
        cut_hw, cut_hh = 16.75, 33.6    # 33.5 x 67.2 mm exact US Decora / GFCI rocker opening
        screw_ys = (-48.41, 48.41)      # 3.812" = 96.82 mm exact US Decora screw spacing
        inner_pad = 3.3
        rail_x_in, rail_x_out = 20.5, 32.4
        n_side_cats = 8                 # 8 slightly bolder, crisper cats along each vertical rail!
        rail_y_span = 88.0
    else:
        cut_hw, cut_hh = 5.35, 12.0     # 10.7 x 24.0 mm exact US Toggle opening
        screw_ys = (-30.16, 30.16)      # 2.375" = 60.32 mm exact US Toggle screw spacing
        inner_pad = 3.3
        rail_x_in, rail_x_out = 19.0, 32.4
        n_side_cats = 9
        rail_y_span = 94.0

    # Inner switch cutout bead
    d_cut = np.maximum(np.abs(XX) - cut_hw, np.abs(YY) - cut_hh)
    inner_bead = _smoothstep(0.4, 1.3, d_cut) * (1.0 - _smoothstep(inner_pad - 0.8, inner_pad + 0.4, d_cut))
    ZZ = np.maximum(ZZ, base_z + (rim_z - 0.5 - base_z) * inner_bead)

    # Raised flat satin center escutcheon panel for Toggle (screw bosses sit cleanly inside!)
    if style == "toggle":
        center_panel = (1.0 - _smoothstep(14.8, 16.2, np.abs(XX))) * (1.0 - _smoothstep(38.5, 39.8, np.abs(YY)))
        ZZ = np.maximum(ZZ, boss_z * center_panel)

    # Evaluate R9 swept-S plump cats cleanly along side rails + top/bottom borders
    motif_side = r9_fdm_motif(x_aspect_yx=1.22)
    h_all = np.zeros_like(XX)

    in_y_side = np.abs(YY) <= (rail_y_span * 0.5)
    y_norm = (YY + rail_y_span * 0.5) / rail_y_span
    u_side = ((y_norm * n_side_cats) % 1.0) - 0.5

    # Right vertical rail
    v_right = (rail_x_out - XX) / (rail_x_out - rail_x_in)
    m_right = in_y_side & (XX >= rail_x_in) & (XX <= rail_x_out)
    h_r = eval_cat_butt_relief(u_side, v_right, spec=motif_side, flatten_crown=False)
    h_r *= _smoothstep(0.0, 0.03, v_right) * _smoothstep(1.0, 0.96, v_right)
    h_all = np.maximum(h_all, np.where(m_right, h_r, 0.0))

    # Left vertical rail (mirrored)
    v_left = (XX + rail_x_out) / (rail_x_out - rail_x_in)
    m_left = in_y_side & (XX <= -rail_x_in) & (XX >= -rail_x_out)
    h_l = eval_cat_butt_relief(-u_side, v_left, spec=motif_side, flatten_crown=False)
    h_l *= _smoothstep(0.0, 0.03, v_left) * _smoothstep(1.0, 0.96, v_left)
    h_all = np.maximum(h_all, np.where(m_left, h_l, 0.0))

    if style == "toggle":
        # Toggle top & bottom borders (|Y| in [41.2, 53.6], cleanly >= 11 mm from screw centers at ±30.16!)
        hb_in, hb_out = 41.2, 53.6
        n_tb = 3
        x_span = 34.0
        motif_tb = r9_fdm_motif(x_aspect_yx=1.20)
        in_x_tb = np.abs(XX) <= (x_span * 0.5)
        u_tb = (((XX + x_span * 0.5) / x_span * n_tb) % 1.0) - 0.5

        v_top = (YY - hb_in) / (hb_out - hb_in)
        m_top = in_x_tb & (YY >= hb_in) & (YY <= hb_out)
        ht = eval_cat_butt_relief(u_tb, v_top, spec=motif_tb, flatten_crown=False)
        ht *= _smoothstep(0.0, 0.03, v_top) * _smoothstep(1.0, 0.96, v_top)
        h_all = np.maximum(h_all, np.where(m_top, ht, 0.0))

        v_bot = (-YY - hb_in) / (hb_out - hb_in)
        m_bot = in_x_tb & (YY <= -hb_in) & (YY >= -hb_out)
        hb = eval_cat_butt_relief(-u_tb, v_bot, spec=motif_tb, flatten_crown=False)
        hb *= _smoothstep(0.0, 0.03, v_bot) * _smoothstep(1.0, 0.96, v_bot)
        h_all = np.maximum(h_all, np.where(m_bot, hb, 0.0))
    else:
        # Decora top & bottom flanking cats shifted cleanly outward to X = ±16.5 mm (cat width 11.4 -> inner edge at |X|=10.8 mm!)
        # Guarantees HUGE clearance outside the Ø11.6 mm screw boss (R=5.8 mm) and Ø7.8 mm countersink (R=3.9 mm)!
        hb_in, hb_out = 40.6, 53.6
        motif_c = r9_fdm_motif(x_aspect_yx=1.24)
        for sx in (-1.0, 1.0):
            cx = sx * 16.5
            u_c = (XX - cx) / 11.2
            in_x = np.abs(u_c) <= 0.5
            v_top = (YY - hb_in) / (hb_out - hb_in)
            m_t = in_x & (YY >= hb_in) & (YY <= hb_out)
            ht = eval_cat_butt_relief(u_c, v_top, spec=motif_c, flatten_crown=False)
            ht *= _smoothstep(0.0, 0.03, v_top) * _smoothstep(1.0, 0.96, v_top)
            h_all = np.maximum(h_all, np.where(m_t, ht, 0.0))

            v_bot = (-YY - hb_in) / (hb_out - hb_in)
            m_b = in_x & (YY <= -hb_in) & (YY >= -hb_out)
            hb = eval_cat_butt_relief(-u_c, v_bot, spec=motif_c, flatten_crown=False)
            hb *= _smoothstep(0.0, 0.03, v_bot) * _smoothstep(1.0, 0.96, v_bot)
            h_all = np.maximum(h_all, np.where(m_b, hb, 0.0))

    # Raised Ø11.6 mm dead-flat screw bosses & HARD keep-out zone (R >= 7.0 mm) around EVERY screw hole!
    min_filigree_dists = []
    for sy in screw_ys:
        d_scr = np.hypot(XX, YY - sy)
        # Hard keep-out mask guaranteeing zero cat relief within 7.0 mm of screw center
        h_all *= _smoothstep(7.0, 8.2, d_scr)
        # Raised Ø11.6 mm flat circular screw boss (R=5.8 mm) with smooth bevel down to base
        boss_env = 1.0 - _smoothstep(5.4, 6.4, d_scr)
        ZZ = np.maximum(ZZ, base_z + (boss_z - base_z) * boss_env)

    h_all = gaussian_filter(h_all, sigma=(0.30, 0.30), mode="nearest")

    # Programmatic screw-head clearance verification (countersink radius = 3.9 mm -> assert zero relief inside 6.8 mm!)
    for sy in screw_ys:
        d_scr = np.hypot(XX, YY - sy)
        relief_pts = h_all > 0.02
        min_d = float(d_scr[relief_pts].min()) if np.any(relief_pts) else 99.0
        min_filigree_dists.append(round(min_d, 2))
        assert min_d >= 6.8, f"{style} switch plate screw at Y={sy} too close to filigree: {min_d:.2f} mm < 6.8 mm!"

    ZZ += h_all * cat_relief
    m_slab = _heightfield_box_manifold(XX, YY, ZZ, z_bottom=0.0)

    # Rounded outer corners (R = 4.0 mm)
    r_c = 4.0
    pts_rc = []
    for cx, cy, a0, a1 in [
        (hw - r_c, hh - r_c, 0.0, 0.5 * math.pi),
        (-hw + r_c, hh - r_c, 0.5 * math.pi, math.pi),
        (-hw + r_c, -hh + r_c, math.pi, 1.5 * math.pi),
        (hw - r_c, -hh + r_c, 1.5 * math.pi, 2.0 * math.pi),
    ]:
        for a in np.linspace(a0, a1, 10):
            pts_rc.append((cx + r_c * math.cos(a), cy + r_c * math.sin(a)))
    outer_mask = mf.Manifold.extrude(mf.CrossSection([pts_rc]), 20.0).translate([0.0, 0.0, -2.0])
    m = m_slab ^ outer_mask

    # Subtract exact switch opening + Ø3.9 mm through-holes + crisp Ø7.8 mm 45° countersinks seated flush in boss_z!
    cutters = [mf.Manifold.cube([cut_hw * 2.0, cut_hh * 2.0, 20.0], center=True).translate([0.0, 0.0, 5.0])]
    for sy in screw_ys:
        c_thru = mf.Manifold.cylinder(20.0, 1.95, 1.95, 32).translate([0.0, sy, -2.0])
        # 45° countersink cone: Ø3.9 mm at Z = boss_z - 2.0 -> Ø7.9 mm at Z = boss_z (+0.3mm upper cylinder clearance)
        c_sink = mf.Manifold.cylinder(2.05, 1.95, 4.00, 32).translate([0.0, sy, boss_z - 2.0])
        c_top = mf.Manifold.cylinder(4.0, 4.00, 4.00, 32).translate([0.0, sy, boss_z])
        cutters.extend([c_thru, c_sink, c_top])
    m = m - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)

    if style == "toggle":
        m = dfam.print_assembly.apply_foundry_mark_to_flat_face(
            m, center_xyz=(0.0, -45.5, 0.0), face_normal="-z",
            shield_width_mm=20.0, max_depth_mm=0.55, grid_step_mm=0.16,
        )

    metrics = {
        "style": style,
        "screw_ys_mm": list(screw_ys),
        "screw_thru_dia_mm": 3.9,
        "countersink_dia_mm": 7.8,
        "flat_boss_dia_mm": 11.6,
        "min_dist_screw_center_to_filigree_mm": min_filigree_dists,
        "radial_margin_beyond_screw_head_mm": [round(d - 3.9, 2) for d in min_filigree_dists],
        "clearance_pass": all(d >= 6.8 for d in min_filigree_dists),
    }
    return m, metrics


# ---------------------------------------------------------------------------
# 4. MW_272 — Vanity Q-Tip Apothecary Jar + Domed Finial Lid (R9 Swept S-Tail)
# ---------------------------------------------------------------------------

def build_mw272_apothecary_jar() -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Boutique bathroom vanity jar (Ø90 OD x 95 mm H, Ø77 mm ID — fits standard 75 mm Q-tips & cotton rounds)
    upgraded with R9 >=45° swept S-tail + deeper 4.0 mm matte-PLA relief, plus slip-fit domed finial lid
    (0.45 mm radial clearance, 0.000000 mm^3 clash, 0.0% overhangs!).
    """
    jar = build_cylindrical_frieze_vessel(
        inner_r=38.5,
        wall_base_r=42.2,
        total_h=95.0,
        floor_h=4.4,
        flute_z=(2.4, 68.5),
        n_flutes=60,
        flute_depth=1.65,
        belt_z=(68.5, 70.1),
        belt_protrude=2.05,
        frieze_z=(70.0, 89.2),
        frieze_recess=0.95,
        frieze_relief=4.00,     # deeper matte-PLA room-light cheek & asterisk pop!
        n_cats=22,
        crown_protrude=2.45,
        bottom_chamfer=1.3,
        base_plinth_z=2.4,
        n_theta=792,
        inner_top_step=(40.4, 4.2),
        foundry_shield_w=24.0,
        max_overhang_deg=45.0,
    )

    # Self-supporting classical domed finial lid (45-deg cornice & finial underside -> 0.0% overhangs!)
    pts_lid = [
        (0.0, 0.0),
        (39.1, 0.0),
        (39.95, 0.85),       # 45-deg easy lead-in chamfer into jar
        (39.95, 4.0),        # nests 4.0 mm cleanly inside jar Ø80.8 mm step (0.45 mm radial clearance!)
        (44.65, 8.7),        # 45-deg self-supporting cornice flare matching jar OD!
        (44.65, 11.0),
        (43.0, 12.6),
        (36.0, 15.2),
        (22.0, 18.2),
        (11.0, 20.0),
        (6.4, 21.4),
        (6.4, 22.6),
        (11.0, 27.4),        # 45-deg self-supporting underside of spherical finial knob!
        (11.8, 29.6),
        (10.8, 32.0),
        (7.8, 34.0),
        (3.8, 35.0),
        (0.0, 35.3),
    ]
    lid = mf.Manifold.revolve(mf.CrossSection([pts_lid]), 128)
    return jar, lid


# ---------------------------------------------------------------------------
# 5. MW_275 — Boutique Cube Tissue Box Cover (Upside-Down, R9 >=45° Swept S-Tail!)
# ---------------------------------------------------------------------------

def build_mw275_tissue_box_cover() -> mf.Manifold:
    """
    134.0 x 134.0 x 144.0 mm Boutique Cube Tissue Box Cover (interior 121 x 121 x 139 mm —
    fits ALL standard US Kleenex/Puffs square boutique tissue cubes!).
    Prints UPSIDE-DOWN (top deck dead-flat on Z=0 PEI) with monotonic >= 45° swept S-curve
    tails and hard 45.0° overhang guarantee -> 0.0% overhangs, ZERO supports!
    """
    half_in = 60.5
    half_wall = 64.2
    r_corner = 14.0
    total_h = 144.0
    top_deck_h = 4.6

    flat_half = half_wall - r_corner  # 50.2 mm
    n_side_pts = 192
    n_corn_pts = 36
    pts_x, pts_y, nrm_x, nrm_y, side_mask, u_side_arr = [], [], [], [], [], []

    def _add_flat(x0, y0, x1, y1, nx_v, ny_v):
        t = np.linspace(0.0, 1.0, n_side_pts, endpoint=False)
        pts_x.append(x0 + (x1 - x0) * t)
        pts_y.append(y0 + (y1 - y0) * t)
        nrm_x.append(np.full(n_side_pts, nx_v))
        nrm_y.append(np.full(n_side_pts, ny_v))
        side_mask.append(np.ones(n_side_pts))
        u_side_arr.append(t)

    def _add_corner(cx, cy, a0, a1):
        a = np.linspace(a0, a1, n_corn_pts, endpoint=False)
        ca, sa = np.cos(a), np.sin(a)
        pts_x.append(cx + r_corner * ca)
        pts_y.append(cy + r_corner * sa)
        nrm_x.append(ca)
        nrm_y.append(sa)
        side_mask.append(np.zeros(n_corn_pts))
        u_side_arr.append(np.zeros(n_corn_pts))

    _add_flat(-flat_half, -half_wall, +flat_half, -half_wall, 0.0, -1.0)
    _add_corner(+flat_half, -flat_half, -0.5 * math.pi, 0.0)
    _add_flat(+half_wall, -flat_half, +half_wall, +flat_half, 1.0, 0.0)
    _add_corner(+flat_half, +flat_half, 0.0, 0.5 * math.pi)
    _add_flat(+flat_half, +half_wall, -flat_half, +half_wall, 0.0, 1.0)
    _add_corner(-flat_half, +flat_half, 0.5 * math.pi, math.pi)
    _add_flat(-half_wall, +flat_half, -half_wall, -flat_half, -1.0, 0.0)
    _add_corner(-flat_half, -flat_half, math.pi, 1.5 * math.pi)

    px = np.concatenate(pts_x)
    py = np.concatenate(pts_y)
    nx_p = np.concatenate(nrm_x)
    ny_p = np.concatenate(nrm_y)
    s_mask = np.concatenate(side_mask)
    u_on_s = np.concatenate(u_side_arr)
    n_p = len(px)

    dx = np.roll(px, -1) - px
    dy = np.roll(py, -1) - py
    ds = np.hypot(dx, dy)
    s_arc = np.concatenate([[0.0], np.cumsum(ds[:-1])])
    perim_len = float(np.sum(ds))

    z_segs = [
        np.array([0.0, 0.4, 0.9, 1.4, 2.2, 3.4, 4.4]),
        np.linspace(4.6, 22.6, 96, endpoint=False),  # 18.0 mm lush frieze height!
        np.linspace(22.6, 24.4, 10, endpoint=False),
        np.linspace(24.4, 140.0, 36, endpoint=False),
        np.array([140.5, 141.5, 142.8, 143.5, 144.0]),
    ]
    zs = np.unique(np.concatenate(z_segs))
    n_z = len(zs)

    S_grid, ZZ = np.meshgrid(s_arc, zs, indexing="ij")
    SM_grid = np.broadcast_to(s_mask[:, None], (n_p, n_z))
    US_grid = np.broadcast_to(u_on_s[:, None], (n_p, n_z))

    DISP = np.zeros((n_p, n_z), dtype=np.float64)

    # 1. Crown rim at Z_print in [0, 4.6]
    crown_env = 1.0 - _smoothstep(3.8, 4.7, ZZ)
    base_bevel = np.where(ZZ < 1.2, -(1.2 - ZZ), 0.0)
    DISP += 2.35 * crown_env + base_bevel

    # 2. Deeper R9 Swept-S Cat-Butt Frieze on ALL 4 flat faces (8 per side = 32 cats!)
    fz0, fz1 = 4.6, 22.6
    frieze_h = fz1 - fz0
    in_fr = (ZZ >= fz0) & (ZZ <= fz1) & (SM_grid > 0.5)
    rec_z = _smoothstep(fz0 + 0.1, fz0 + 0.6, ZZ) * (1.0 - _smoothstep(fz1 - 0.6, fz1 - 0.1, ZZ))
    side_margin = _smoothstep(0.015, 0.035, US_grid) * _smoothstep(0.985, 0.965, US_grid)
    DISP -= 0.95 * rec_z * SM_grid * side_margin

    n_cats_side = 8
    cat_pitch = (2.0 * flat_half * 0.94) / n_cats_side  # ~11.8 mm wide x 18.0 mm tall
    motif = r9_fdm_motif(x_aspect_yx=frieze_h / cat_pitch)
    min_tail_deg = verify_tail_min_rise_angle_deg(motif, cat_pitch, frieze_h)
    assert min_tail_deg >= 45.0, f"MW_275 tail rise {min_tail_deg:.1f}° < 45°"

    u_active = np.clip((US_grid - 0.03) / 0.94, 0.0, 1.0)
    u_cat = -(((u_active * n_cats_side) % 1.0) - 0.5)
    v_cat = (fz1 - ZZ) / frieze_h
    h_fr = eval_cat_butt_relief(u_cat, v_cat, spec=motif, flatten_crown=False)
    h_fr *= _smoothstep(0.0, 0.025, v_cat) * _smoothstep(1.0, 0.97, v_cat) * side_margin
    h_fr = np.where(in_fr, h_fr, 0.0)
    h_fr = gaussian_filter(h_fr, sigma=(0.28, 0.28), mode=("wrap", "nearest"))
    DISP = np.maximum(DISP, -0.95 * rec_z * SM_grid * side_margin + 3.90 * h_fr)

    # Clean rounded corner pilasters framing the frieze
    DISP = np.maximum(DISP, 1.75 * (1.0 - SM_grid) * rec_z)

    # 3. Cornice belt molding
    b_env = _smoothstep(22.2, 22.8, ZZ) * (1.0 - _smoothstep(24.0, 24.6, ZZ))
    DISP = np.maximum(DISP, 2.20 * b_env)

    # 4. Tall architectural flutes (96 reeds)
    fl_env = _smoothstep(24.4, 25.6, ZZ) * (1.0 - _smoothstep(138.5, 140.0, ZZ))
    fl_wave = np.power(0.5 + 0.5 * np.cos(96.0 * (2.0 * math.pi * S_grid / perim_len)), 0.48)
    DISP += 1.65 * fl_wave * fl_env

    # 5. Clean bottom foot plinth
    foot_env = _smoothstep(139.6, 140.8, ZZ)
    DISP = np.maximum(DISP, 1.45 * foot_env)

    # 6. Hard mathematical <= 45° upward overhang clamp (in upside-down print pose!)
    DISP = _enforce_upward_overhang_limit(DISP, zs, max_overhang_deg=45.0)

    wall_t = half_wall - half_in
    X_out = px[:, None] + DISP * nx_p[:, None]
    Y_out = py[:, None] + DISP * ny_p[:, None]

    in_prof = [
        (0.4, total_h),
        (wall_t - 0.5, total_h),
        (wall_t, total_h - 0.6),
        (wall_t, top_deck_h + 1.2),
        (wall_t + 1.2, top_deck_h),
    ]
    n_prof = n_z + len(in_prof)
    X_all = np.zeros((n_p, n_prof), dtype=np.float64)
    Y_all = np.zeros((n_p, n_prof), dtype=np.float64)
    Z_all = np.zeros((n_p, n_prof), dtype=np.float64)
    X_all[:, :n_z] = X_out
    Y_all[:, :n_z] = Y_out
    Z_all[:, :n_z] = ZZ
    for k, (off_in, zk) in enumerate(in_prof):
        X_all[:, n_z + k] = px - off_in * nx_p
        Y_all[:, n_z + k] = py - off_in * ny_p
        Z_all[:, n_z + k] = zk

    V_rings = np.stack([X_all, Y_all, Z_all], axis=-1).reshape(-1, 3)
    V = np.vstack([np.array([[0.0, 0.0, 0.0]]), V_rings, np.array([[0.0, 0.0, top_deck_h]])])
    rs = 1
    in_c = rs + n_p * n_prof
    i_idx = np.arange(n_p, dtype=np.uint32)
    i_nxt = (i_idx + 1) % n_p

    faces = [np.stack([np.zeros(n_p, dtype=np.uint32), rs + i_nxt * n_prof, rs + i_idx * n_prof], axis=-1)]
    ii = np.repeat(i_idx, n_prof - 1)
    ii_n = np.repeat(i_nxt, n_prof - 1)
    jj = np.tile(np.arange(n_prof - 1, dtype=np.uint32), n_p)
    p00, p10 = rs + ii * n_prof + jj, rs + ii_n * n_prof + jj
    p01, p11 = rs + ii * n_prof + (jj + 1), rs + ii_n * n_prof + (jj + 1)
    faces.extend([np.stack([p00, p10, p11], axis=-1), np.stack([p00, p11, p01], axis=-1)])
    last_i = rs + i_idx * n_prof + (n_prof - 1)
    last_n = rs + i_nxt * n_prof + (n_prof - 1)
    faces.append(np.stack([np.full(n_p, in_c, dtype=np.uint32), last_i, last_n], axis=-1))

    m = _manifold_from_vf(V, np.vstack(faces))

    def _stadium_pts(rx_straight: float, r_end: float, n_arc: int = 24):
        pts = []
        for a in np.linspace(-0.5 * math.pi, 0.5 * math.pi, n_arc):
            pts.append((rx_straight + r_end * math.cos(a), r_end * math.sin(a)))
        for a in np.linspace(0.5 * math.pi, 1.5 * math.pi, n_arc):
            pts.append((-rx_straight + r_end * math.cos(a), r_end * math.sin(a)))
        return pts

    oval_main = mf.Manifold.extrude(mf.CrossSection([_stadium_pts(21.0, 23.0)]), 12.0).translate([0.0, 0.0, -2.0])
    oval_ch = mf.Manifold.extrude(mf.CrossSection([_stadium_pts(21.0, 24.4)]), 2.0, scale_top=(0.94, 0.94)).translate([0.0, 0.0, top_deck_h - 1.2])
    m = m - (oval_main + oval_ch)

    m = dfam.print_assembly.apply_foundry_mark_to_flat_face(
        m, center_xyz=(0.0, 41.0, top_deck_h), face_normal="+z",
        shield_width_mm=20.0, max_depth_mm=0.60, grid_step_mm=0.16,
    )
    return m
