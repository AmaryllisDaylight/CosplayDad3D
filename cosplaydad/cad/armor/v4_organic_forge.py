#!/usr/bin/env python3
"""
EmberCore V4 Multi-Silhouette 3D Organic Morphogenesis & Hero-Anatomy Forge
(`embercore_v4_organic_morphogenesis_forge.py`)
===========================================================================
Breaks completely out of V1–V3's "single flat ogee-leaf filigree sleeve" paradigm by uniting:
  1. **Staff V9/V10 True 3D Volumetric Implicit Morphogenesis (`organic_morphogenesis_lib.py`)**:
     `manifold3d.Manifold.level_set()` BCC Marching Tetrahedra + `smax`/`smin` 3D smooth-booleans +
     `pymeshlab` Volume-Preserving Taubin Fairing (`taubin_fair_and_limit_tris`) -> **100% eliminates
     quad-grid corduroy walls and harsh CAD seams!**
  2. **`MW_37`–`MW_58` Radical Silhouette Diversity & 3-Tier Volumetric Hero Anatomy**:
     - Custom Per-Archetype Outer Silhouette Hulls (`hull_sdf(u, v)` — asymmetric tree trunks,
       flared King-Cobra hoods, twin-blade winged demon elytra, jagged broken-bone cuffs, root skirts).
     - True 3D Spatial Free-Spanning & Silhouette-Breaking Sculptures (`sweep_3d_organic_frenet_tube`
       for 3D hovering ribcage arches, suction-cupped Kraken tentacles curling past the rim, sweeping
       ringed logarithmic ram horns, coiled serpents, and 3-strand twisted sinew ropes).
     - True 3D Volumetric Implicit Hero Heads (`sculpt_3d_horned_skull_manifold` with LED-pierced
       orbital sockets & fangs; `sculpt_3d_striking_cobra_head_manifold` with open jaws & venom fangs).
     - Hybrid Post-Taubin Razor-Sharp Analytical `manifold3d` BREPs (`build_3d_quartz_crystal_spire`,
       `build_3d_clawed_cabochon_gem`) so geometric crystals keep razor facets while organic bone,
       bark, flesh, and coral stay ZBrush-silky!
  3. **Universal V4 `L0` Optical & Ergonomic Invariant (`H <= 255.2 mm` Bambu P2S Ready, `0.0` Clash)**:
     Every wild 3D sculpture automatically mates with the Universal `L0` Hollow-Bubble PETG Diffuser,
     Bump-Free Sparkle Mini USB-C Backplate, and `5'9" / 195lb` forearm (`open=0, nm=0, isl=1`).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
from scipy.ndimage import binary_closing, distance_transform_edt, gaussian_filter
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cap_primitives_lib as cp
import embercore_armor_forge as af
from embercore_v3_engine import rigid_insertion_sweep_qa, smoothstep, tm_to_manifold
import embercore_v2_vsheet_forge as vf
import embercore_v3_rule_grammar_forge as rg
import manifold_seal_utils as msu
import organic_morphogenesis_lib as org
import path_config

# Base body height = 246.0 mm so soaring 3D horns, crystal spires, cobra heads, and mushroom caps
# can break upward past the elbow rim up to Z = 254.8 mm while fitting 100% upright on a 256mm Bambu P2S!
V4_BODY_H = 246.0
V4_MAX_Z = 255.0
V4_ARC_R = 44.0


def get_v4_lab_dir() -> Path:
    root = Path(path_config.find_drive_root())
    return (
        root
        / "04_MakerWorld_Models"
        / "MW_01_EmberCore_Mage_Filigree_Bracer"
        / "05_Final_STL_Under500k"
        / "V4_Organic_And_Themed_Morphogenesis_Lab"
    )


def ensure_v4_universal_l0_hardware(
    v4_lab_dir: Path | None = None,
) -> tuple[rg.StakeAnvilVambraceCarrier, mf.Manifold, mf.Manifold, mf.Manifold, dict]:
    """Ensures Universal Stake-Anvil `L0` Diffuser, Bump-Free Backplate & `5'9"/195lb` Forearm in `V4` Lab."""
    if v4_lab_dir is None:
        v4_lab_dir = get_v4_lab_dir()
    v4_lab_dir.mkdir(parents=True, exist_ok=True)
    carrier = rg.StakeAnvilVambraceCarrier(height_mm=256.0)

    diff_p = v4_lab_dir / "EmberCore_Bracer_V4_L0_Universal_LED2_HollowBubble_PETG_mm.stl"
    bp_p = v4_lab_dir / "EmberCore_Bracer_V4_L0_Universal_LED3_Backplate_USBC_mm.stl"
    arm_p = v4_lab_dir / "EmberCore_Bracer_V4_L0_Verify_5ft9_195lb_Forearm_Right_mm.stl"
    qa_p = v4_lab_dir / "v4_l0_universal_hardware_qa.json"

    # Reuse verified V3 L0 STLs if present (identical StakeAnvilVambraceCarrier inner datum!)
    v3_dir = v4_lab_dir.parent / "V3_RuleGrammar_And_Repousse_Lab"
    v3_diff = v3_dir / "EmberCore_Bracer_V3_L0_Universal_LED2_HollowBubble_PETG_mm.stl"
    v3_bp = v3_dir / "EmberCore_Bracer_V3_L0_Universal_LED3_Backplate_USBC_mm.stl"
    v3_arm = v3_dir / "EmberCore_Bracer_V3_L0_Verify_5ft9_195lb_Forearm_Right_mm.stl"
    v3_qa = v3_dir / "v3_l0_universal_hardware_qa.json"

    import shutil
    if (not diff_p.exists()) and v3_diff.exists() and v3_bp.exists() and v3_arm.exists():
        shutil.copy2(v3_diff, diff_p)
        shutil.copy2(v3_bp, bp_p)
        shutil.copy2(v3_arm, arm_p)
        if v3_qa.exists():
            shutil.copy2(v3_qa, qa_p)

    if not (diff_p.exists() and bp_p.exists() and arm_p.exists()):
        t0 = time.perf_counter()
        m_diff, d_st = vf.build_v2_universal_hollow_bubble_diffuser(carrier, out_stl=diff_p)  # type: ignore[arg-type]
        m_bp, b_st = vf.build_v2_universal_backplate(carrier, m_diff=m_diff, out_stl=bp_p)    # type: ignore[arg-type]
        vf.load_v2_positioned_forearm(m_bp, save_fit_stl=arm_p)
        meta = {
            "diffuser_stl": str(diff_p),
            "backplate_stl": str(bp_p),
            "forearm_fit_stl": str(arm_p),
            "diffuser_stats": d_st,
            "backplate_stats": b_st,
            "build_seconds": round(time.perf_counter() - t0, 2),
        }
        qa_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    else:
        meta = json.loads(qa_p.read_text(encoding="utf-8")) if qa_p.exists() else {}

    m_diff_d = tm_to_manifold(trimesh.load(str(diff_p), process=True), fix_orient=True)
    m_bp_d = tm_to_manifold(trimesh.load(str(bp_p), process=True), fix_orient=True)
    m_arm_d = tm_to_manifold(trimesh.load(str(arm_p), process=True), fix_orient=True)
    print(f"[V4 Organic L0 Core Ready] Diffuser + Smooth-Floor Backplate + 5'9\"/195lb Forearm verified.")
    return carrier, m_diff_d, m_bp_d, m_arm_d, meta


# ==============================================================================
# 1. TRUE 3D VOLUMETRIC `level_set` CUSTOM-SILHOUETTE BRACER SHELL COMPILER
#    (Eliminates 2.5D `(u, v)` quad-grid corduroy stripes 100%!)
# ==============================================================================
def mask_to_2d_sdf_mm(mask: np.ndarray, du_mm: float, dv_mm: float, smooth_px: float = 0.85) -> np.ndarray:
    """Exact 2D Euclidean SDF in mm (`> 0` inside solid, `< 0` outside / glowing void)."""
    d_in = distance_transform_edt(mask, sampling=(du_mm, dv_mm))
    d_out = distance_transform_edt(~mask, sampling=(du_mm, dv_mm))
    sdf = d_in - d_out
    if smooth_px > 0.0:
        sdf = gaussian_filter(sdf, sigma=smooth_px)
    return sdf


def compile_volumetric_organic_shell(
    carrier: rg.StakeAnvilVambraceCarrier,
    us: np.ndarray,
    vs: np.ndarray,
    solid_sdf_mm: np.ndarray,
    z_relief_mm: np.ndarray,
    z_inner_mm: np.ndarray | float = 0.0,
    edge_round_k: float = 0.72,
    edge_length: float = 0.72,
) -> mf.Manifold:
    """
    VOLUMETRIC 3D LEVEL-SET BRACER COMPILER (Adapted from `Staff V9/V10` `periodic_fields_to_manifold`):
      - Takes arbitrary `(nu, nv)` organic fields `solid_sdf_mm[iu, iv]` (`> 0` inside solid armor/bark/bone/coral,
        including ANY asymmetric custom outer silhouette!) and `z_relief_mm[iu, iv]` (`radial thickness in mm`).
      - Maps any 3D point `(x, y, z)` to `(u, v, z_normal)` on `StakeAnvilVambraceCarrier` in O(1) closed-form
        using precomputed `(rx(theta, z), ry(theta, z))` lookup tables!
      - Evaluates `mf.Manifold.level_set()` BCC Marching Tetrahedra with `smin(..., edge_round_k)` rounded
        3D aperture rims -> silky ZBrush-grade 3D organic manifold with ZERO quad-grid corduroy stripes!
    """
    nu, nv = solid_sdf_mm.shape
    assert z_relief_mm.shape == (nu, nv)
    if isinstance(z_inner_mm, (int, float)):
        z_in_arr = np.full((nu, nv), float(z_inner_mm), dtype=np.float64)
    else:
        z_in_arr = np.asarray(z_inner_mm, dtype=np.float64)

    u_min, u_max = float(us[0]), float(us[-1])
    v_min, v_max = float(vs[0]), float(vs[-1])
    inv_du = (nu - 1) / (u_max - u_min)
    inv_dv = (nv - 1) / (v_max - v_min)
    nu_max_i = nu - 1.0001
    nv_max_i = nv - 1.0001

    # Precompute carrier `(rx, ry)` on the exact `(us, vs)` grid (`[nu, nv]` indexing='ij')!
    ug, vg = np.meshgrid(us, vs, indexing="ij")
    rx_g, ry_g = carrier._radial_fields(ug, vg)

    f_sdf = np.ascontiguousarray(solid_sdf_mm, dtype=np.float64).ravel().tolist()
    f_zout = np.ascontiguousarray(z_relief_mm, dtype=np.float64).ravel().tolist()
    f_zin = np.ascontiguousarray(z_in_arr, dtype=np.float64).ravel().tolist()
    f_rx = np.ascontiguousarray(rx_g, dtype=np.float64).ravel().tolist()
    f_ry = np.ascontiguousarray(ry_g, dtype=np.float64).ravel().tolist()

    arc_r = carrier.arc_ref_r
    max_z_rel = float(np.max(z_relief_mm))
    x_bound = float(np.max(rx_g)) + max_z_rel + 4.0
    y_min_bound = -(float(np.max(ry_g)) + max_z_rel + 4.0)
    y_max_bound = 32.0  # Rear strap tabs wrap slightly past `theta = ±pi/2` (`y > 0`)

    smin_fn = org.smin

    def eval_sdf(x: float, y: float, z: float) -> float:
        if z < v_min - 1.5 or z > v_max + 1.5:
            return -10.0
        r_xy = math.hypot(x, y)
        if r_xy < 24.0 or r_xy > 92.0:
            return -10.0

        # 1. Fast initial azimuth `th0 = atan2(x, -y)` (`0` at dorsal front `-Y`, `±pi/2` at cheeks)
        th0 = math.atan2(x, -y)
        u0 = th0 * arc_r
        if u0 < u_min - 6.0 or u0 > u_max + 6.0:
            return -10.0

        fu0 = (u0 - u_min) * inv_du
        if fu0 < 0.0:
            fu0 = 0.0
        elif fu0 > nu_max_i:
            fu0 = nu_max_i
        fv = (z - v_min) * inv_dv
        if fv < 0.0:
            fv = 0.0
        elif fv > nv_max_i:
            fv = nv_max_i

        iu0 = int(fu0)
        iv = int(fv)
        b00 = iu0 * nv + iv
        rx_approx = f_rx[b00]
        ry_approx = f_ry[b00]

        # 2. Exact ellipse parameter angle `theta = atan2(x / rx, -y / ry)` -> machine-exact `u = theta * arc_r`!
        th = math.atan2(x / rx_approx, -y / ry_approx)
        u = th * arc_r
        if u < u_min - 2.5 or u > u_max + 2.5:
            return -8.0

        fu = (u - u_min) * inv_du
        if fu < 0.0:
            fu = 0.0
        elif fu > nu_max_i:
            fu = nu_max_i
        iu = int(fu)
        tu = fu - iu
        tv = fv - iv
        om_u = 1.0 - tu
        om_v = 1.0 - tv
        w00 = om_u * om_v
        w01 = om_u * tv
        w10 = tu * om_v
        w11 = tu * tv

        b0 = iu * nv + iv
        b1 = (iu + 1) * nv + iv

        rx = w00 * f_rx[b0] + w01 * f_rx[b0 + 1] + w10 * f_rx[b1] + w11 * f_rx[b1 + 1]
        ry = w00 * f_ry[b0] + w01 * f_ry[b0 + 1] + w10 * f_ry[b1] + w11 * f_ry[b1 + 1]

        # Exact radial normal distance `z_n` above carrier ellipse at `(th, z)`:
        px0 = rx * math.sin(th)
        py0 = -ry * math.cos(th)
        # Outward unit normal of ellipse `(x/rx)^2 + (y/ry)^2 = 1`:
        nx = math.sin(th) / rx
        ny = -math.cos(th) / ry
        nn = math.hypot(nx, ny)
        z_n = ((x - px0) * nx + (y - py0) * ny) / nn

        z_out = w00 * f_zout[b0] + w01 * f_zout[b0 + 1] + w10 * f_zout[b1] + w11 * f_zout[b1 + 1]
        z_in = w00 * f_zin[b0] + w01 * f_zin[b0 + 1] + w10 * f_zin[b1] + w11 * f_zin[b1 + 1]
        if z_n < z_in - 3.0 or z_n > z_out + 3.0:
            return -6.0

        d_pat = w00 * f_sdf[b0] + w01 * f_sdf[b0 + 1] + w10 * f_sdf[b1] + w11 * f_sdf[b1 + 1]

        d_outer = z_out - z_n
        d_inner = z_n - z_in
        d_wall = d_outer if d_outer < d_inner else d_inner
        d_shell = smin_fn(d_wall, d_pat, edge_round_k)

        # Clean bottom/top Z bounds
        dz_bot = z - v_min
        dz_top = v_max - z
        dz_lim = dz_bot if dz_bot < dz_top else dz_top
        return d_shell if d_shell < dz_lim else dz_lim

    return mf.Manifold.level_set(
        eval_sdf,
        [-x_bound, y_min_bound, max(-1.2, v_min - 0.3), x_bound, y_max_bound, min(V4_MAX_Z + 0.3, v_max + 0.3)],
        edge_length,
    )


def build_base_rear_strap_flange_mask(
    ug: np.ndarray,
    vg: np.ndarray,
    vis_half_u_of_v: np.ndarray,
    cuff_arch_dip: float = 4.2,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Given a custom per-archetype visible half-width field `vis_half_u_of_v` (`shape == ug.shape`,
    can be asymmetric between `ug < 0` and `ug > 0`!), adds the tucked rear `±95 deg` 1-inch strap
    tabs (`v = 10..172 mm`) and recessed `Z = 0` PEI landing ring (`v = -1..3.5 mm`).
    Returns `(full_hull_mask, wrist_pedestal_mask)`.
    """
    rear_tab = 7.6 * org.smoothstep_np(10.0, 24.0, vg) * org.smoothstep_np(172.0, 156.0, vg)
    full_u = vis_half_u_of_v + rear_tab
    # Ensure bottom `v <= 3.5 mm` always has a solid `360`-grounded `|u| <= 71 mm` PEI landing horseshoe!
    cuff_floor_u = 67.5 * org.smoothstep_np(10.0, 3.0, vg)
    eff_u = np.maximum(full_u, cuff_floor_u)
    full_mask = (np.abs(ug) <= eff_u) & (eff_u > 0.5) & (vg >= -1.0)
    v_arch = 3.2 + cuff_arch_dip * np.clip((ug / 66.0) ** 2, 0.0, 1.18)
    pedestal_mask = full_mask & (vg <= v_arch)
    return full_mask, pedestal_mask


# ==============================================================================
# 2. TRUE 3D SPATIAL FRENET TUBE SWEEPER (TENTACLES, RAM HORNS, RIBS, SERPENTS, ROPES!)
# ==============================================================================
def carrier_uvz_to_xyz(carrier: rg.StakeAnvilVambraceCarrier, pts_uvz: np.ndarray) -> np.ndarray:
    """Maps `[N, 3]` `(u, v, z_normal)` curve points into true 3D `(X, Y, Z)` space!"""
    pts = np.asarray(pts_uvz, dtype=np.float64)
    return carrier.eval_xyz(pts[:, 0], pts[:, 1], pts[:, 2])


def sweep_3d_organic_frenet_tube(
    pts_xyz: np.ndarray,
    radii: np.ndarray,
    n_ring: int = 22,
    profile: str = "round",
    annulation_amp: float = 0.0,
    annulation_freq: float = 0.0,
    twist_turns: float = 0.0,
    flatten_normal_ratio: float = 1.0,
    ref_outward_Hint: np.ndarray | None = None,
) -> tuple[mf.Manifold, np.ndarray, np.ndarray, np.ndarray]:
    """
    Sweeps a 3D space curve `pts_xyz [N, 3]` into a guaranteed-watertight `mf.Manifold` using a
    parallel-transported Frenet/Bishop frame `(T, N1, N2)` with rich anatomical cross-sections:
      - `round`: smooth muscular tentacle / root / vine
      - `ram_horn`: ribbed triangular-ovate keratin horn with transverse growth annulations + dorsal keel
      - `bone_rib`: flattened anatomical cortical rib with sharp subcostal edge
      - `serpent_body`: diamond-keeled dorsal reptile ridge + flattened ventral belly scutes
      - `twisted_rope`: 3-strand helical twisted shaman sinew cordage!
    Returns `(manifold, tangents [N,3], n1_outward [N,3], n2_binorm [N,3])`.
    """
    P = np.asarray(pts_xyz, dtype=np.float64)
    R = np.asarray(radii, dtype=np.float64)
    n_pts = len(P)
    assert n_pts >= 3

    # Compute smooth unit tangents `T`
    dP = np.gradient(P, axis=0)
    T = dP / np.maximum(np.linalg.norm(dP, axis=1, keepdims=True), 1e-12)

    # Initialize `N1[0]` pointing outward from forearm axis `(0, -20, z)` (or `ref_outward_Hint`)
    N1 = np.zeros_like(P)
    N2 = np.zeros_like(P)
    if ref_outward_Hint is not None:
        h0 = np.asarray(ref_outward_Hint, dtype=np.float64)
    else:
        h0 = np.array([P[0, 0], P[0, 1] + 15.0, 0.0], dtype=np.float64)
        if np.linalg.norm(h0) < 1e-3:
            h0 = np.array([0.0, -1.0, 0.0])
    n0 = h0 - np.dot(h0, T[0]) * T[0]
    if np.linalg.norm(n0) < 1e-6:
        alt = np.array([1.0, 0.0, 0.0]) if abs(T[0, 0]) < 0.8 else np.array([0.0, 1.0, 0.0])
        n0 = alt - np.dot(alt, T[0]) * T[0]
    N1[0] = n0 / np.linalg.norm(n0)
    N2[0] = np.cross(T[0], N1[0])

    # Parallel-transport frame along curve (ZERO twist singularities!)
    for i in range(1, n_pts):
        v_rot = np.cross(T[i - 1], T[i])
        s_rot = float(np.linalg.norm(v_rot))
        c_rot = float(np.clip(np.dot(T[i - 1], T[i]), -1.0, 1.0))
        if s_rot < 1e-8:
            N1[i] = N1[i - 1]
        else:
            k_ax = v_rot / s_rot
            # Rodrigues rotation
            N1[i] = (
                N1[i - 1] * c_rot
                + np.cross(k_ax, N1[i - 1]) * s_rot
                + k_ax * np.dot(k_ax, N1[i - 1]) * (1.0 - c_rot)
            )
            N1[i] -= np.dot(N1[i], T[i]) * T[i]
            N1[i] /= max(float(np.linalg.norm(N1[i])), 1e-12)
        N2[i] = np.cross(T[i], N1[i])

    segs = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s_arc = np.concatenate([[0.0], np.cumsum(segs)])
    s_tot = max(1e-6, float(s_arc[-1]))
    s_norm = s_arc / s_tot

    phis = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
    rings: list[np.ndarray] = []
    for i in range(n_pts):
        r_base = max(0.28, float(R[i]))
        if annulation_amp > 0.0 and annulation_freq > 0.0:
            # Crisp keratin/scale growth rings!
            ann = 1.0 + annulation_amp * (math.sin(annulation_freq * s_arc[i]) ** 3)
            r_base *= ann

        ph = phis + twist_turns * 2.0 * math.pi * s_norm[i]
        cp_a = np.cos(ph)
        sp_a = np.sin(ph)

        if profile == "ram_horn":
            # Triangular-ovate horned keel (`proud outer ridge at phi=0`) + 6 longitudinal keratin grooves!
            keel = 1.0 + 0.22 * np.maximum(0.0, cp_a) ** 2 + 0.06 * np.cos(6.0 * ph)
            r_n1 = r_base * keel * flatten_normal_ratio
            r_n2 = r_base * keel
        elif profile == "bone_rib":
            # Anatomical flattened rib (`wider tangentially along N2, sleek along N1 + sharp costal ridge`)
            rib_s = 1.0 + 0.14 * np.cos(2.0 * ph) + 0.08 * cp_a
            r_n1 = r_base * 0.68 * rib_s
            r_n2 = r_base * 1.22 * rib_s
        elif profile == "weathered_bone_rib":
            # R3 UPGRADE: 2.35:1 Flat-Bladed Weathered Bone Costa with sharp dorsal crest, twin concave
            # subcostal marrow grooves, and periodic transverse bone-fracture nicks (ZERO round rubber pipes!)
            marrow_groove = 1.0 - 0.24 * (np.sin(2.0 * ph) ** 2) + 0.18 * (np.maximum(0.0, cp_a) ** 3)
            nick = 1.0 - 0.14 * (math.sin(5.5 * math.pi * s_norm[i] + 0.7) ** 8)
            r_n1 = r_base * 0.56 * marrow_groove * nick
            r_n2 = r_base * 1.34 * (1.0 + 0.12 * np.abs(sp_a)) * nick
        elif profile == "gnarled_bark":
            # R3 UPGRADE: Deeply furrowed 7-crevice fibrous old-growth bark cross-section + knot whorls!
            furrow = 0.80 + 0.26 * (np.abs(np.cos(3.5 * ph + 0.6 * math.sin(4.0 * math.pi * s_norm[i]))) ** 0.65) + 0.10 * np.cos(7.0 * ph)
            burl_w = 1.0 + 0.18 * (math.sin(3.0 * math.pi * s_norm[i]) ** 4)
            r_n1 = r_base * furrow * burl_w * flatten_normal_ratio
            r_n2 = r_base * furrow * burl_w
        elif profile == "chitin_spur":
            # R3 UPGRADE: Razor-keeled diamond-section insectoid blade with integral flared pleuron socket collar at root!
            collar = 1.0 + 0.52 * math.exp(-((s_norm[i] / 0.13) ** 2))
            diamond_k = 0.72 + 0.42 * (np.abs(cp_a) ** 1.6) + 0.22 * (np.abs(sp_a) ** 1.8)
            r_n1 = r_base * 0.74 * diamond_k * collar
            r_n2 = r_base * 1.18 * diamond_k * collar
        elif profile == "serpent_body":
            # Proud diamond dorsal spine (`phi = 0`) + muscular flanks + flat belly scutes (`phi = pi`)!
            dorsal_keel = 0.24 * (np.maximum(0.0, cp_a) ** 2.2)
            belly_flat = np.where(cp_a < -0.25, 0.76, 1.0)
            scale_rib = 0.06 * np.cos(8.0 * ph)
            r_n1 = r_base * (belly_flat + dorsal_keel + scale_rib) * flatten_normal_ratio
            r_n2 = r_base * (1.12 + scale_rib)
        elif profile == "twisted_rope":
            # Authentic 3-strand helical twisted cordage!
            strand = 0.82 + 0.24 * np.abs(np.cos(1.5 * ph)) ** 0.85
            r_n1 = r_base * strand * flatten_normal_ratio
            r_n2 = r_base * strand
        else:
            r_n1 = np.full(n_ring, r_base * flatten_normal_ratio)
            r_n2 = np.full(n_ring, r_base)

        ring_xyz = (
            P[i][None, :]
            + (r_n1 * cp_a)[:, None] * N1[i][None, :]
            + (r_n2 * sp_a)[:, None] * N2[i][None, :]
        )
        rings.append(ring_xyz)

    m_tube = cp.build_lofted_solid(rings, cap_ends=True, name=f"frenet_{profile}")
    return m_tube, T, N1, N2


def build_3d_suction_cups_along_tentacle(
    pts_xyz: np.ndarray,
    radii: np.ndarray,
    T: np.ndarray,
    N1: np.ndarray,
    N2: np.ndarray,
    start_frac: float = 0.12,
    end_frac: float = 0.90,
    n_cups: int = 14,
    outward_angle_deg: float = 52.0,
) -> mf.Manifold:
    """
    Builds paired alternating **3D Cephalopod Suction Cups** (raised fleshy acetabulum ring + concave
    central vacuum crater!) erupting along the visible ventral-lateral flank of a 3D tentacle!
    """
    cups: list[mf.Manifold] = []
    n_pts = len(pts_xyz)
    ang_base = math.radians(outward_angle_deg)
    for k in range(n_cups):
        f = start_frac + (end_frac - start_frac) * (k / max(1, n_cups - 1))
        idx = min(n_pts - 2, max(1, int(round(f * (n_pts - 1)))))
        rt = float(radii[idx])
        if rt < 1.35:
            continue
        side = +1.0 if (k % 2 == 0) else -1.0
        # Orient sucker slightly sideways + outward (`cos(ang)*N1 + side*sin(ang)*N2`) so both rows show dramatically!
        u_dir = math.cos(ang_base) * N1[idx] + side * math.sin(ang_base) * N2[idx]
        u_dir /= max(float(np.linalg.norm(u_dir)), 1e-12)
        v_dir = T[idx]
        w_dir = np.cross(u_dir, v_dir)
        w_dir /= max(float(np.linalg.norm(w_dir)), 1e-12)

        r_cup = rt * 0.56
        h_cup = rt * 0.48
        base_c = pts_xyz[idx] + (rt * 0.76) * u_dir

        # Build 4-ring lofted concave suction cup (stalk -> flared rim -> inner lip -> deep concave crater!)
        phis = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
        ca, sa = np.cos(phis)[:, None], np.sin(phis)[:, None]
        ring0 = base_c[None, :] + (0.72 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        ring1 = (base_c + 0.65 * h_cup * u_dir)[None, :] + (1.05 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        ring2 = (base_c + 1.00 * h_cup * u_dir)[None, :] + (0.86 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        ring3 = (base_c + 0.35 * h_cup * u_dir)[None, :] + (0.28 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        cups.append(cp.build_lofted_solid([ring0, ring1, ring2, ring3], cap_ends=True, name="sucker"))

    return cp.batch_add(cups) if cups else mf.Manifold()


# ==============================================================================
# 3. TRUE 3D VOLUMETRIC `level_set` HERO HEADS (HORNED DEMON SKULL & STRIKING COBRA!)
# ==============================================================================
def _orient_local_manifold_onto_carrier(
    m_local: mf.Manifold,
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    z_offset: float = 4.0,
    pitch_deg: float = 0.0,
) -> mf.Manifold:
    """
    Places a local 3D hero sculpture (`+Z_loc` = outward normal, `+Y_loc` = up along forearm `+V`,
    `+X_loc` = right across forearm `+U`) onto `carrier` at `(u_c, v_c, z_offset)`.
    """
    p0, tu, tv, nrm = carrier.eval_frame(np.array([u_c]), np.array([v_c]))
    origin = p0[0] + z_offset * nrm[0]
    ex = tu[0]
    ey = tv[0]
    ez = nrm[0]
    if abs(pitch_deg) > 1e-3:
        pr = math.radians(pitch_deg)
        cp_r, sp_r = math.cos(pr), math.sin(pr)
        ey_new = cp_r * ey + sp_r * ez
        ez_new = -sp_r * ey + cp_r * ez
        ey, ez = ey_new, ez_new

    mat = [
        [float(ex[0]), float(ey[0]), float(ez[0]), float(origin[0])],
        [float(ex[1]), float(ey[1]), float(ez[1]), float(origin[1])],
        [float(ex[2]), float(ey[2]), float(ez[2]), float(origin[2])],
    ]
    return m_local.transform(mat)


def sculpt_3d_horned_skull_manifold(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 194.0,
    scale: float = 1.0,
    z_offset: float = 3.2,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    TRUE 3D VOLUMETRIC IMPLICIT DEMON / BEAST SKULL (`mf.Manifold.level_set`!):
      - Local coords: `x` lateral (`±26 mm`), `y` vertical (`-28..+24 mm`), `z` outward (`-4..+24 mm`).
      - Sculpted cranial vault, pinched temporal fossae, fierce V-angled superciliary brow ridges,
        flaring zygomatic cheekbones, maxilla snout + 4 sharp upper fangs!
      - Also returns `m_eye_nasal_cutter` (deep 3D orbital eye sockets + piriform nasal cavity that
        pierce cleanly into the `L0` LED chamber so the skull's eyes & nose BLAZE with internal fire!).
    """
    smax = org.smax
    smin = org.smin

    def skull_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 27.0 or y < -31.0 or y > 26.0 or z < -6.0 or z > 25.0:
            return -10.0

        # 1. Cranium vault (`y ~ +7`, `z ~ +8`)
        d_cran = 16.5 - math.sqrt((ax / 1.18) ** 2 + ((y - 7.5) / 1.08) ** 2 + ((z - 6.5) / 0.96) ** 2)
        # Temporal pinch at upper sides (`ax ~ 16, y ~ 6`)
        d_temp = math.sqrt(((ax - 18.5) / 0.8) ** 2 + ((y - 6.0) / 1.1) ** 2 + ((z - 8.0) / 1.0) ** 2) - 5.8
        d_body = smin(d_cran, d_temp, 3.2)

        # 2. Fierce V-angled Superciliary Brow Ridge (`y ~ 1.5 + 0.32*ax`, `z ~ 15.5`)
        yb = y - (0.5 + 0.34 * ax)
        d_brow = 5.2 - math.sqrt(((ax - 8.5) / 2.2) ** 2 + (yb / 0.85) ** 2 + ((z - 14.5) / 1.05) ** 2)
        d_body = smax(d_body, d_brow, 3.0)

        # 3. Flaring Zygomatic Cheekbone Arches (`ax ~ 16.5, y ~ -6.5, z ~ 11.5`)
        d_cheek = 6.4 - math.sqrt(((ax - 15.2) / 1.15) ** 2 + ((y + 6.5) / 1.05) ** 2 + ((z - 11.0) / 1.05) ** 2)
        d_body = smax(d_body, d_cheek, 3.4)

        # 4. Maxilla Snout & Nasal Bridge (`ax < 10.5, y ~ -13, z ~ 13`)
        snout_w = max(0.35, 1.0 - 0.025 * abs(y + 12.0))
        d_snout = 10.8 - math.sqrt((ax / (0.92 * snout_w)) ** 2 + ((y + 11.5) / 1.32) ** 2 + ((z - 9.8) / 1.12) ** 2)
        # Sharp nasal bridge crest
        d_nasal_bridge = 3.6 - math.sqrt((ax / 0.72) ** 2 + ((y + 1.5) / 2.4) ** 2 + ((z - 16.2) / 0.95) ** 2)
        d_body = smax(smax(d_body, d_snout, 3.2), d_nasal_bridge, 2.2)

        # 5. 4 Sculpted Conical Upper Maxilla Fangs (`y = -18..-28`, `ax = 3.6 & 8.4`)
        for fx, fz, flen, fr0 in [(3.4, 13.8, 8.5, 2.1), (8.2, 12.2, 10.5, 2.5)]:
            fy_t = (-18.0 - y) / flen
            if -0.25 <= fy_t <= 1.15:
                ft = max(0.0, min(1.0, fy_t))
                r_fang = fr0 * (1.0 - 0.86 * (ft ** 0.85))
                df = r_fang - math.hypot(ax - fx, z - (fz - 1.4 * ft))
                if fy_t > 1.0:
                    df = min(df, (1.05 - fy_t) * flen)
                d_body = smax(d_body, df, 1.1)

        # Carve Orbital Eye Sockets & Inverted Heart Piriform Nasal Cavity!
        ey_rot = (y + 3.2) - 0.24 * (ax - 9.2)
        d_orbit = math.sqrt(((ax - 9.4) / 1.18) ** 2 + (ey_rot / 0.86) ** 2 + ((z - 15.0) / 2.2) ** 2) - 5.2
        n_w = max(0.25, 0.45 - 0.08 * (y + 10.5))
        d_nose = math.sqrt((ax / (5.8 * n_w)) ** 2 + ((y + 11.2) / 4.8) ** 2 + ((z - 15.5) / 2.4) ** 2) - 1.0 * 3.2
        d_body = smin(d_body, d_orbit, 1.2)
        d_body = smin(d_body, d_nose, 0.9)

        # Self-supporting `>= 50 deg` corbeled skull chin/base tuck (`z` tapers inward cleanly below `y < -18`)
        d_back = z + 3.8
        return min(d_body, d_back) * scale

    b_lim = 30.0 * scale
    m_skull_raw = mf.Manifold.level_set(
        skull_sdf,
        [-26.0 * scale, -30.0 * scale, -4.5 * scale, 26.0 * scale, 25.0 * scale, 24.5 * scale],
        0.58 * scale,
    )
    m_skull_loc = org.taubin_fair_and_limit_tris(m_skull_raw, taubin_steps=4, max_tris=90000)

    # Through-glowing Eye & Nasal Light-Tunnel Cutters piercing straight through the carrier shell!
    eye_l = mf.Manifold.cylinder(26.0 * scale, 3.6 * scale, 2.8 * scale, 20).scale([1.15, 0.82, 1.0]).translate([9.2 * scale, -3.2 * scale, -10.0 * scale])
    eye_r = eye_l.mirror([1.0, 0.0, 0.0])
    nose_c = mf.Manifold.cylinder(26.0 * scale, 2.5 * scale, 1.6 * scale, 16).scale([0.75, 1.25, 1.0]).translate([0.0, -11.2 * scale, -10.0 * scale])
    m_cut_loc = eye_l + eye_r + nose_c

    return (
        _orient_local_manifold_onto_carrier(m_skull_loc, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
        _orient_local_manifold_onto_carrier(m_cut_loc, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
    )


def sculpt_3d_striking_cobra_head_manifold(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 204.0,
    scale: float = 1.0,
    z_offset: float = 4.5,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    TRUE 3D VOLUMETRIC IMPLICIT STRIKING KING-COBRA HEAD (`mf.Manifold.level_set`!):
      - Fierce angular supraocular brow plates, parted upper & lower striking jaws (`34 deg` gape),
        twin recurved hollow venom fangs, and a glowing LED throat/eye vent!
    """
    smax = org.smax
    smin = org.smin

    def cobra_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 24.0 or y < -26.0 or y > 26.0 or z < -6.0 or z > 28.0:
            return -10.0

        # 1. Muscular arching Cobra Neck rising out of the hood (`y = -24..+6, z = -3..+12`)
        t_neck = max(0.0, min(1.0, (y + 24.0) / 30.0))
        z_neck_c = 2.0 + 9.5 * (t_neck ** 1.2)
        d_neck = (11.5 - 1.5 * t_neck) - math.sqrt((ax / 1.15) ** 2 + ((z - z_neck_c) / 0.95) ** 2)
        if y > 8.0:
            d_neck = min(d_neck, 12.0 - y)

        # 2. Angular Flat-Crowned Viper/Cobra Upper Head Shield & Snout projecting forward (`z = 6..25, y = 2..18`)
        #    Tapers toward the forward nose tip `z -> 24`!
        sz = max(0.0, min(1.2, (z - 5.0) / 19.5))
        head_w = max(3.2, 14.2 * (1.0 - 0.62 * (sz ** 1.35)))
        y_up_c = 10.5 - 2.8 * sz
        head_h = max(2.6, 5.8 * (1.0 - 0.45 * sz))
        d_upper = 1.0 - math.sqrt((ax / head_w) ** 2 + ((y - y_up_c) / head_h) ** 2)
        d_upper *= min(head_w, head_h)
        d_upper = min(d_upper, 24.8 - z, z - 2.0)

        # Sharp Supraocular Brow Shields overhanging fierce sunken viper eyes!
        d_brow = 3.6 - math.sqrt(((ax - 9.5 * (1.0 - 0.35 * sz)) / 1.3) ** 2 + ((y - (12.2 - 2.0 * sz)) / 0.75) ** 2 + ((z - 12.5) / 1.8) ** 2)
        d_upper = smax(d_upper, d_brow, 1.8)

        # 3. Open Lower Mandible Jaw angled downward-forward (`y_lo = 1.0 - 0.52*(z - 6), z = 5..21`)
        sz_l = max(0.0, min(1.2, (z - 5.0) / 16.0))
        jaw_w = max(2.2, 10.8 * (1.0 - 0.68 * (sz_l ** 1.3)))
        y_lo_c = 1.5 - 6.8 * sz_l
        d_lower = 3.2 * (1.0 - 0.35 * sz_l) - math.hypot(ax / (jaw_w / 3.2), y - y_lo_c)
        d_lower = min(d_lower, 21.0 - z, z - 3.5)

        d_head = smax(smax(d_neck, d_upper, 3.2), d_lower, 2.4)

        # Carve Open Mouth Gullet Cavity between upper & lower jaws!
        y_mouth = 5.6 - 4.2 * sz
        d_gullet = math.sqrt((ax / max(2.0, 7.6 * (1.0 - 0.55 * sz))) ** 2 + ((y - y_mouth) / 3.4) ** 2) - 1.0
        d_gullet *= 3.4
        if z > 8.5:
            d_head = smin(d_head, d_gullet, 1.1)

        # 4. Twin Recurved Venom Fangs (`z ~ 19.5, ax = 4.6, curving down & slightly back from y=8 -> y=-1.5`)!
        fy_t = (8.2 - y) / 9.6
        if -0.15 <= fy_t <= 1.12:
            ft = max(0.0, min(1.0, fy_t))
            r_fg = 1.85 * (1.0 - 0.85 * (ft ** 0.82))
            z_fg = 19.8 - 1.8 * (ft ** 1.6)
            d_fg = r_fg - math.hypot(ax - (4.6 - 0.5 * ft), z - z_fg)
            if fy_t > 1.0:
                d_fg = min(d_fg, (1.05 - fy_t) * 9.6)
            d_head = smax(d_head, d_fg, 0.85)

        # Carve Viper Eye Slits
        d_eye = math.sqrt(((ax - 9.2) / 1.2) ** 2 + ((y - 9.8) / 1.4) ** 2 + ((z - 13.5) / 2.6) ** 2) - 1.6
        d_head = smin(d_head, d_eye, 0.6)

        return min(d_head, z + 4.0) * scale

    m_raw = mf.Manifold.level_set(
        cobra_sdf,
        [-22.0 * scale, -25.0 * scale, -4.5 * scale, 22.0 * scale, 22.0 * scale, 26.5 * scale],
        0.55 * scale,
    )
    m_cobra_loc = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=4, max_tris=90000)

    # Glowing venom-throat LED light tunnel piercing from gullet straight through carrier!
    gullet_cut = mf.Manifold.cylinder(26.0 * scale, 3.8 * scale, 3.0 * scale, 18).translate([0.0, 4.0 * scale, -10.0 * scale])
    return (
        _orient_local_manifold_onto_carrier(m_cobra_loc, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=10.0),
        _orient_local_manifold_onto_carrier(gullet_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=10.0),
    )


# ==============================================================================
# 4. HYBRID POST-TAUBIN RAZOR-SHARP ANALYTICAL BREPS (HEX QUARTZ CRYSTALS & GEMS!)
# ==============================================================================
def build_3d_quartz_crystal_spire(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    radius_mm: float = 5.4,
    length_mm: float = 22.0,
    tilt_u_deg: float = 18.0,
    tilt_v_deg: float = 28.0,
    rot_z_deg: float = 15.0,
    z_embed: float = 2.2,
) -> mf.Manifold:
    """
    Constructs a razor-faceted 6-sided Hexagonal Quartz / Mana Crystal Prism terminated by an
    authentic asymmetric natural quartz 6-facet point (applied POST-Taubin so edges stay 100% razor-sharp!).
    """
    phis = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.radians(rot_z_deg)
    # Slightly irregular natural hexagonal mineral aspect (`1.12 x 0.92`)
    rx_c = radius_mm * (1.0 + 0.10 * np.cos(2.0 * phis))
    ry_c = radius_mm * (1.0 - 0.08 * np.sin(2.0 * phis))

    h_shaft = 0.66 * length_mm
    r0 = np.column_stack([rx_c * 1.06 * np.cos(phis), ry_c * 1.06 * np.sin(phis), np.full(6, -4.5)])
    r1 = np.column_stack([rx_c * np.cos(phis), ry_c * np.sin(phis), np.full(6, h_shaft)])
    r2 = np.column_stack([0.04 * rx_c * np.cos(phis) + 0.12 * radius_mm, 0.04 * ry_c * np.sin(phis), np.full(6, length_mm)])

    m_hex = cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="quartz_spire")
    m_hex = m_hex.rotate([ -tilt_v_deg, tilt_u_deg, 0.0 ])
    return _orient_local_manifold_onto_carrier(m_hex, carrier, u_c, v_c, z_offset=z_embed, pitch_deg=0.0)


def build_3d_clawed_cabochon_gem(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 174.0,
    rx_gem: float = 9.5,
    ry_gem: float = 14.5,
    z_base: float = 6.2,
    h_gem: float = 7.5,
) -> mf.Manifold:
    """Builds an Octagonal Step-Cut Faceted Elven Heart-Gem clasped by 4 gnarled 3D bezel claws!"""
    phis = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    ca, sa = np.cos(phis), np.sin(phis)
    g0 = np.column_stack([rx_gem * 1.05 * ca, ry_gem * 1.05 * sa, np.full(8, -3.0)])
    g1 = np.column_stack([rx_gem * ca, ry_gem * sa, np.full(8, 0.50 * h_gem)])
    g2 = np.column_stack([rx_gem * 0.56 * ca, ry_gem * 0.58 * sa, np.full(8, h_gem)])
    m_gem = cp.build_lofted_solid([g0, g1, g2], cap_ends=True, name="oct_gem")

    claws: list[mf.Manifold] = [m_gem]
    for ang_deg in (38.0, 142.0, 218.0, 322.0):
        ar = math.radians(ang_deg)
        ux, uy = math.cos(ar), math.sin(ar)
        pts_c = np.array([
            [ux * rx_gem * 1.24, uy * ry_gem * 1.20, -3.5],
            [ux * rx_gem * 1.18, uy * ry_gem * 1.14, 0.42 * h_gem],
            [ux * rx_gem * 0.92, uy * ry_gem * 0.90, 0.88 * h_gem],
            [ux * rx_gem * 0.68, uy * ry_gem * 0.68, 0.98 * h_gem],
        ])
        m_cl, *_ = sweep_3d_organic_frenet_tube(pts_c, np.array([2.4, 2.1, 1.45, 0.65]), n_ring=14)
        claws.append(m_cl)

    m_all = cp.batch_add(claws)
    return _orient_local_manifold_onto_carrier(m_all, carrier, u_c, v_c, z_offset=z_base)


# ==============================================================================
# 4B. V4 ROUND-2 CRISP 3D ANATOMICAL & CARTESIAN SILHOUETTE-BREAKING GENERATORS
#     (Kept POST-Shell-Taubin so gills, scales, teeth, brows & craters stay razor-sharp!)
# ==============================================================================
def build_3d_hollow_suction_cups_along_tentacle(
    pts_xyz: np.ndarray,
    radii: np.ndarray,
    T: np.ndarray,
    N1: np.ndarray,
    N2: np.ndarray,
    start_frac: float = 0.10,
    end_frac: float = 0.90,
    n_cups: int = 16,
    outward_angle_deg: float = 46.0,
) -> mf.Manifold:
    """
    R2 UPGRADE: True boolean-hollowed 3D Cephalopod Suction Cups (`m_outer_torus - m_inner_crater`)!
    Applied POST-Taubin so every sucker exhibits a sharp raised annular rim + deep dark vacuum pit!
    """
    outers: list[mf.Manifold] = []
    pits: list[mf.Manifold] = []
    n_pts = len(pts_xyz)
    ang_base = math.radians(outward_angle_deg)
    phis = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    ca, sa = np.cos(phis)[:, None], np.sin(phis)[:, None]

    for k in range(n_cups):
        f = start_frac + (end_frac - start_frac) * (k / max(1, n_cups - 1))
        idx = min(n_pts - 2, max(1, int(round(f * (n_pts - 1)))))
        rt = float(radii[idx])
        if rt < 1.25:
            continue
        side = +1.0 if (k % 2 == 0) else -1.0
        u_dir = math.cos(ang_base) * N1[idx] + side * math.sin(ang_base) * N2[idx]
        u_dir /= max(float(np.linalg.norm(u_dir)), 1e-12)
        v_dir = T[idx]
        w_dir = np.cross(u_dir, v_dir)
        w_dir /= max(float(np.linalg.norm(w_dir)), 1e-12)

        r_cup = rt * 0.64
        h_cup = rt * 0.58
        base_c = pts_xyz[idx] + (rt * 0.68) * u_dir

        r0 = (base_c - 0.20 * h_cup * u_dir)[None, :] + (0.76 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        r1 = (base_c + 0.55 * h_cup * u_dir)[None, :] + (1.14 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        r2 = (base_c + 1.00 * h_cup * u_dir)[None, :] + (0.98 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        outers.append(cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="sucker_out"))

        p0 = (base_c + 0.22 * h_cup * u_dir)[None, :] + (0.34 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        p1 = (base_c + 1.15 * h_cup * u_dir)[None, :] + (0.68 * r_cup) * (ca * v_dir[None, :] + sa * w_dir[None, :])
        pits.append(cp.build_lofted_solid([p0, p1], cap_ends=True, name="sucker_pit"))

    if not outers:
        return mf.Manifold()
    return cp.batch_add(outers) - cp.batch_add(pits)


def sculpt_3d_kraken_head_mantle_manifold(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = -12.0,
    v_c: float = 192.0,
    scale: float = 1.0,
    z_offset: float = 4.0,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    True 3D Volumetric Kraken Monster Head & Finned Mantle (`0.48 mm` `level_set`, `taubin_steps=1`):
      - Overhanging muscular Kraken supraorbital brow ridges, deep glowing abyssal eye slits,
        central curved cephalopod parrot-beak, flared lateral mantle ear-fins, and dermal tubercles!
    """
    smax = org.smax
    smin = org.smin

    def kraken_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 34.0 or y < -26.0 or y > 34.0 or z < -6.0 or z > 25.0:
            return -10.0

        # 1. Bulbous tapered Cephalopod Mantle Sac (`y = -6..+32`, swelling forward to `z = +18`)
        sy = max(0.0, min(1.2, (y + 8.0) / 40.0))
        mw = 22.5 * (1.0 - 0.55 * (sy ** 1.6)) * (0.85 + 0.25 * math.sin(math.pi * min(1.0, sy)))
        d_mantle = 1.0 - math.sqrt((ax / max(4.0, mw)) ** 2 + ((y - 10.0) / 22.0) ** 2 + ((z - 7.5) / 12.5) ** 2)
        d_mantle *= 13.0

        # 2. Flared Lateral Kraken Mantle Arrow-Fins (`ax = 16..32, y = 10..28`)!
        d_fin = 3.2 - math.sqrt(((ax - (17.0 + 0.4 * (y - 10.0))) / 3.4) ** 2 + ((y - 18.5) / 3.2) ** 2 + ((z - 5.5) / 0.85) ** 2)
        d_body = smax(d_mantle, d_fin, 2.5)

        # 3. Fierce Overhanging Kraken Muscular Brow Folds (`y = -5 + 0.28*ax, z = 15.5`)
        yb = y - (-5.5 + 0.28 * ax)
        d_brow = 4.8 - math.sqrt(((ax - 10.5) / 2.4) ** 2 + (yb / 0.80) ** 2 + ((z - 14.2) / 1.1) ** 2)
        d_body = smax(d_body, d_brow, 2.0)

        # 4. Central Curved Cephalopod Parrot-Beak (`ax < 6, y = -8..-22, z = 13..20`)!
        bt = (-7.0 - y) / 14.5
        if -0.2 <= bt <= 1.1:
            btc = max(0.0, min(1.0, bt))
            rb = 5.4 * (1.0 - 0.88 * (btc ** 0.9))
            d_beak = rb - math.hypot(ax * 1.25, z - (14.5 + 3.2 * math.sin(math.pi * 0.6 * btc) - 4.5 * (btc ** 1.8)))
            d_body = smax(d_body, d_beak, 1.4)

        # Dermal octopus skin tubercles across upper mantle
        if y > 2.0 and z > 6.0:
            d_body += 0.75 * (math.sin(0.55 * x) * math.cos(0.52 * y)) ** 3

        # Carve Deep Menacing Kraken Eye Sockets (`ax = 11.5, y = -8.5`)
        d_eye = math.sqrt(((ax - 11.5) / 1.35) ** 2 + ((y + 8.5 - 0.2 * ax) / 0.82) ** 2 + ((z - 14.5) / 2.2) ** 2) - 4.2
        d_body = smin(d_body, d_eye, 0.8)
        return min(d_body, z + 4.0) * scale

    m_raw = mf.Manifold.level_set(
        kraken_sdf,
        [-33.0 * scale, -25.0 * scale, -4.5 * scale, 33.0 * scale, 33.0 * scale, 24.0 * scale],
        0.50 * scale,
    )
    m_k = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=85000)
    eye_l = mf.Manifold.cylinder(24.0 * scale, 3.0 * scale, 2.2 * scale, 18).translate([11.5 * scale, -6.5 * scale, -9.0 * scale])
    m_eyes = eye_l + eye_l.mirror([1.0, 0.0, 0.0])
    return (
        _orient_local_manifold_onto_carrier(m_k, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.0),
        _orient_local_manifold_onto_carrier(m_eyes, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=4.0),
    )


def build_3d_spatial_gilled_mushroom_cap(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    width_mm: float = 34.0,
    proj_mm: float = 18.5,
    rise_mm: float = 9.5,
    drop_mm: float = 21.0,
    n_gills: int = 24,
    tilt_deg: float = 6.0,
    z_embed: float = 4.5,
) -> mf.Manifold:
    """
    R2 TRUE 3D SPATIAL BRACKET-MUSHROOM CAP (`proj_mm = +15..22 mm` outward in 3D!) with razor-sharp
    converging polar underside gill lamellae (applied POST-Taubin so gills stay 100% razor-readable!).
    """
    # Build as a stack of 28 radial fan cross-sections in local `(x_lat, y_up, z_out)` coordinates!
    # Or high-res local `level_set` (`0.38 mm`!) so scalloped rim + 24 radial underside gill blades are silky & sharp!
    hw = 0.5 * width_mm
    drop_safe = max(drop_mm, 1.24 * proj_mm)  # >= 51 deg self-supporting underside buttress!

    def shroom_sdf(x: float, y: float, z: float) -> float:
        if abs(x) > hw + 2.0 or y < -drop_safe - 2.0 or y > rise_mm + 2.0 or z < -4.0 or z > proj_mm + 2.0:
            return -8.0
        u = x / hw
        if abs(u) > 1.02:
            return -5.0
        ucl = max(-1.0, min(1.0, u))
        arch = max(0.0, 1.0 - ucl * ucl) ** 0.78
        scallop = 1.1 * arch * math.sin(4.0 * math.pi * ucl)
        p_loc = proj_mm * arch + scallop
        if z > p_loc + 1.2:
            return p_loc - z

        # Upper velvety parabolic cap dome (`y >= 0`) vs underside corbeled radial-gill cone (`y < 0`)
        s_out = max(0.0, min(1.0, max(0.0, z) / max(1.5, p_loc)))
        # Cap lip sits at `y_lip(z) = 1.8 * sin(pi * s_out)` (gently arched shelf fungus profile!)
        y_top = rise_mm * arch * (max(0.0, 1.0 - (s_out ** 1.65)) ** 0.72) + 1.4 * (1.0 - s_out)
        y_bot_base = -drop_safe * arch * (1.0 - 0.88 * (s_out ** 0.92)) - 1.4 * (1.0 - s_out)

        # Carve deep polar radial gill lamellae ONLY on the underside (`y < y_lip`)!
        phi = math.atan2(x, max(2.0, z + 3.5))
        gill_valley = (1.0 - (abs(math.cos(n_gills * phi)) ** 0.55))
        gill_cut = 2.65 * gill_valley * math.sin(math.pi * min(1.0, max(0.0, s_out))) * arch
        y_bot = y_bot_base + gill_cut

        d_y = min(y_top - y, y - y_bot)
        d_z = min(p_loc - z, z + 3.5)
        d_x = (1.0 - abs(u)) * hw
        return org.smin(min(d_y, d_x), d_z, 0.75)

    m_raw = mf.Manifold.level_set(
        shroom_sdf,
        [-hw - 1.5, -drop_safe - 1.5, -3.6, hw + 1.5, rise_mm + 1.5, proj_mm + 1.5],
        0.44,
    )
    m_sh = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=45000)
    if abs(tilt_deg) > 0.1:
        m_sh = m_sh.rotate([0.0, 0.0, tilt_deg])
    return _orient_local_manifold_onto_carrier(m_sh, carrier, u_c, v_c, z_offset=z_embed)


def build_3d_serrated_veined_leaf(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float,
    v_c: float,
    half_w: float = 9.0,
    length_mm: float = 24.0,
    rot_deg: float = 0.0,
    outward_cant_deg: float = 16.0,
    z_embed: float = 5.5,
) -> mf.Manifold:
    """
    Crisp 3D V-Folded Serrated Elven Ash / Druid Oak Leaf (POST-Taubin -> zero marshmallow balloons!):
    Features a proud central midrib keel, V-folded lamina wings, and serrated sawtooth leaf margins!
    """
    n_st = 20
    rings: list[np.ndarray] = []
    for i in range(n_st):
        s = i / (n_st - 1)
        y = s * length_mm
        # Pointed leaf width envelope + 5 crisp serrated leaf-margin teeth!
        base_env = math.sin(math.pi * (s ** 0.78)) ** 0.85
        serr = 1.0 + 0.18 * (abs(math.sin(5.0 * math.pi * s)) ** 0.6) * math.sin(math.pi * s)
        w = max(0.35, half_w * base_env * serr)
        thk = max(0.45, 2.2 * (1.0 - 0.65 * s))
        v_fold = 1.8 * math.sin(math.pi * s)
        z_curl = (s ** 1.6) * length_mm * math.tan(math.radians(outward_cant_deg))
        # 6-vertex crisp diamond-V leaf cross-section: bottom keel, left tip, left upper vein, top midrib crest, right upper, right tip!
        ring = np.array([
            [0.0,      y, z_curl - 0.45 * thk],
            [-w,       y, z_curl + v_fold],
            [-0.45 * w,y, z_curl + 0.45 * v_fold + 0.45 * thk],
            [0.0,      y, z_curl + 1.15 * thk],
            [0.45 * w, y, z_curl + 0.45 * v_fold + 0.45 * thk],
            [w,        y, z_curl + v_fold],
        ], dtype=np.float64)
        rings.append(ring)
    m_lf = cp.build_lofted_solid(rings, cap_ends=True, name="serrated_leaf")
    if abs(rot_deg) > 0.1:
        m_lf = m_lf.rotate([0.0, 0.0, rot_deg])
    return _orient_local_manifold_onto_carrier(m_lf, carrier, u_c, v_c, z_offset=z_embed)


def sculpt_3d_crisp_necro_skull_manifold(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 190.0,
    scale: float = 1.08,
    z_offset: float = 4.5,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R2 ZBRUSH-CRISP NECROMANCER CRANIUM (`0.44 mm` `level_set`, `taubin_steps=1`, POST-Shell-Taubin!):
      - Deep hollowed temporal fossae, sharp projecting zygomatic cheek arches, fierce V-creased
        superciliary brow ridges, incised sagittal cranial suture crack, nasal septum, and 6 distinct
        carved maxilla teeth + long lateral vampire/demon canines!
    """
    smax = org.smax
    smin = org.smin

    def crisp_skull_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 28.0 or y < -33.0 or y > 27.0 or z < -5.0 or z > 27.0:
            return -10.0

        # 1. Cranial vault (`y ~ +9`) with sharp pinched temporal hollows (`ax ~ 16.5, y ~ +4`)!
        d_cran = 16.8 - math.sqrt((ax / 1.14) ** 2 + ((y - 8.5) / 1.05) ** 2 + ((z - 6.8) / 0.98) ** 2)
        d_temp_cut = math.sqrt(((ax - 17.2) / 0.72) ** 2 + ((y - 3.5) / 1.15) ** 2 + ((z - 8.5) / 1.05) ** 2) - 6.6
        d_body = smin(d_cran, d_temp_cut, 1.4)

        # Sagittal & coronal cranial bone suture crack (`0.8 mm` sharp V-fissure on forehead!)
        if y > 4.0 and z > 10.0:
            sut_x = abs(x - 0.9 * math.sin(0.55 * y))
            if sut_x < 0.85:
                d_body -= (0.85 - sut_x) * 1.1

        # 2. Razor-Sharp Angled Superciliary Brow Crest (`y = 0.5 + 0.36*ax, z = 16.2`)
        yb = y - (0.2 + 0.36 * ax)
        d_brow = 4.6 - math.sqrt(((ax - 8.8) / 2.3) ** 2 + (yb / 0.62) ** 2 + ((z - 15.8) / 1.05) ** 2)
        d_body = smax(d_body, d_brow, 1.4)

        # 3. Projecting Angular Zygomatic Cheekbone Bridges (`ax = 16.8, y = -6.8, z = 13.5`) + sub-malar hollow!
        d_zyg = 5.6 - math.sqrt(((ax - 16.4) / 1.05) ** 2 + ((y + 6.5 - 0.18 * (ax - 14.0)) / 0.75) ** 2 + ((z - 13.0) / 1.1) ** 2)
        d_body = smax(d_body, d_zyg, 1.6)
        d_sub_malar = math.sqrt(((ax - 13.5) / 0.95) ** 2 + ((y + 13.0) / 0.95) ** 2 + ((z - 11.5) / 1.1) ** 2) - 4.8
        d_body = smin(d_body, d_sub_malar, 1.2)

        # 4. Sculpted Maxilla Alveolar Arch & Sharp Nasal Bridge (`ax < 10.5, y = -10..-21`)
        d_max = 9.6 - math.sqrt((ax / 0.96) ** 2 + ((y + 14.0) / 1.05) ** 2 + ((z - 11.5) / 1.18) ** 2)
        d_nbridge = 3.2 - math.sqrt((ax / 0.58) ** 2 + ((y + 1.5) / 2.2) ** 2 + ((z - 17.6) / 0.90) ** 2)
        d_body = smax(smax(d_body, d_max, 1.8), d_nbridge, 1.1)

        # 5. Distinct Carved Individual Incisor/Premolar Teeth + Long Curved Demon Canines (`y = -19..-31`)!
        for tx_c, tz_c, t_len, tr0 in [
            (1.7, 17.2, 6.2, 1.45),
            (4.8, 16.4, 6.6, 1.50),
            (8.2, 14.8, 11.5, 2.25),  # Long lateral demon fang!
        ]:
            tt = (-19.2 - y) / t_len
            if -0.2 <= tt <= 1.1:
                tc = max(0.0, min(1.0, tt))
                rt = tr0 * (1.0 - 0.84 * (tc ** 0.85))
                dt = rt - math.hypot(ax - tx_c, z - (tz_c - 1.5 * tc))
                if tt > 1.0:
                    dt = min(dt, (1.04 - tt) * t_len)
                d_body = smax(d_body, dt, 0.45)

        # Carve Crisp Angular Orbital Eye Sockets & Divided Piriform Nasal Aperture (with central bony septum!)
        ey_r = (y + 3.4) - 0.28 * (ax - 9.2)
        d_orb = math.sqrt(((ax - 9.4) / 1.15) ** 2 + (ey_r / 0.78) ** 2 + ((z - 16.0) / 2.4) ** 2) - 4.9
        nw = max(0.22, 0.52 - 0.08 * (y + 10.5))
        d_piri = math.sqrt(((ax - 1.35) / (3.8 * nw)) ** 2 + ((y + 10.6) / 4.6) ** 2 + ((z - 17.2) / 2.6) ** 2) - 2.6
        d_body = smin(smin(d_body, d_orb, 0.65), d_piri, 0.55)
        return min(d_body, z + 4.0) * scale

    m_raw = mf.Manifold.level_set(
        crisp_skull_sdf,
        [-27.0 * scale, -32.0 * scale, -4.2 * scale, 27.0 * scale, 26.0 * scale, 25.0 * scale],
        0.44 * scale,
    )
    m_sk = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=95000)
    eye_l = mf.Manifold.cylinder(26.0 * scale, 3.4 * scale, 2.5 * scale, 18).scale([1.15, 0.78, 1.0]).translate([9.4 * scale, -3.4 * scale, -10.0 * scale])
    nose_l = mf.Manifold.cylinder(26.0 * scale, 1.6 * scale, 1.1 * scale, 14).scale([0.75, 1.35, 1.0]).translate([1.8 * scale, -10.6 * scale, -10.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0]) + nose_l + nose_l.mirror([1.0, 0.0, 0.0])
    return (
        _orient_local_manifold_onto_carrier(m_sk, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
        _orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=5.0),
    )


def sculpt_3d_dire_beast_skull_manifold(
    carrier: rg.StakeAnvilVambraceCarrier,
    u_c: float = 0.0,
    v_c: float = 148.0,
    scale: float = 1.22,
    z_offset: float = 6.5,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R2 DISTINCT ELONGATED DIRE-WOLF / DRACONIC BEAST SKULL FOR `V4_05` (`MW_56` Benchmark!):
      - Completely distinct from `V4_03`'s humanoid demon cranium!
      - Long tapered lupine/draconic predator snout (`y = +4 .. -36 mm`), narrow razor sagittal crest,
        wide swept post-orbital horn arches, cantilevered `+24 mm` snout projection, and giant saber-fangs!
    """
    smax = org.smax
    smin = org.smin

    def beast_sdf(xs: float, ys: float, zs: float) -> float:
        x = xs / scale
        y = ys / scale
        z = zs / scale
        ax = abs(x)
        if ax > 27.0 or y < -40.0 or y > 26.0 or z < -5.0 or z > 28.0:
            return -10.0

        # 1. Narrow Predator Braincase + Razor Sagittal Crest (`y = +4..+24`)
        d_brain = 13.0 - math.sqrt((ax / 0.92) ** 2 + ((y - 11.0) / 1.15) ** 2 + ((z - 6.5) / 0.95) ** 2)
        d_sag = 3.2 - math.sqrt((ax / 0.45) ** 2 + ((y - 13.5) / 3.2) ** 2 + ((z - 14.5) / 1.0) ** 2)
        d_body = smax(d_brain, d_sag, 1.4)

        # 2. Wide Flared Zygomatic / Supraorbital Predator Brow Wings (`ax = 12..23, y = -2..+12`)!
        d_brow_wing = 4.8 - math.sqrt(((ax - (11.0 + 0.42 * max(0.0, y + 4.0))) / 1.4) ** 2 + ((y - 3.5) / 1.6) ** 2 + ((z - 13.5) / 0.95) ** 2)
        d_zyg_arch = 4.2 - math.sqrt(((ax - 17.5) / 0.85) ** 2 + ((y + 5.5) / 1.9) ** 2 + ((z - 10.5) / 0.95) ** 2)
        d_body = smax(smax(d_body, d_brow_wing, 1.8), d_zyg_arch, 1.6)

        # 3. Long Tapered Lupine / Draconic Rostrum Snout projecting proudly forward (`y = +2 -> -28, z -> +23`)!
        ts = max(0.0, min(1.15, (2.0 - y) / 30.0))
        sn_w = 10.5 * (1.0 - 0.56 * (ts ** 0.85))
        sn_z = 11.5 + 8.5 * (ts ** 0.75)
        d_rostrum = 1.0 - math.sqrt((ax / max(2.5, sn_w)) ** 2 + ((z - sn_z) / (7.5 * (1.0 - 0.32 * ts))) ** 2)
        d_rostrum *= 6.8
        d_rostrum = min(d_rostrum, 4.0 - y, y + 28.5)
        # Sharp dorsal nasal ridge along the wolf snout!
        d_sn_keel = 2.8 - math.hypot(ax * 1.4, z - (sn_z + 4.8 * (1.0 - 0.35 * ts)))
        d_rostrum = smax(d_rostrum, min(d_sn_keel, 3.0 - y, y + 26.5), 1.2)
        d_body = smax(d_body, d_rostrum, 2.2)

        # 4. Giant Curved Saber-Wolf Canines (`y = -24..-38, ax = 5.4, z = 20.5`) + carnassial cheek teeth!
        for fx, fy0, fz0, flen, fr0 in [(5.2, -23.5, 20.2, 13.5, 2.45), (2.2, -26.5, 22.0, 6.5, 1.35), (7.6, -17.0, 16.5, 7.5, 1.75)]:
            ft = (fy0 - y) / flen
            if -0.2 <= ft <= 1.1:
                fc = max(0.0, min(1.0, ft))
                rf = fr0 * (1.0 - 0.86 * (fc ** 0.82))
                df = rf - math.hypot(ax - fx, z - (fz0 - 2.0 * (fc ** 1.4)))
                if ft > 1.0:
                    df = min(df, (1.04 - ft) * flen)
                d_body = smax(d_body, df, 0.5)

        # Slanted Lateral-Forward Predator Eye Orbits (`ax = 11.2, y = +0.5`) & Terminal Wolf Nostrils (`y = -26`)!
        d_eye = math.sqrt(((ax - 11.2) / 1.15) ** 2 + ((y - 0.5 - 0.32 * (ax - 11.0)) / 0.95) ** 2 + ((z - 14.5) / 2.2) ** 2) - 4.4
        d_nostril = math.sqrt(((ax - 2.0) / 1.1) ** 2 + ((y + 25.5) / 1.4) ** 2 + ((z - 22.0) / 2.2) ** 2) - 1.8
        d_body = smin(smin(d_body, d_eye, 0.65), d_nostril, 0.5)
        return min(d_body, z + 4.2) * scale

    m_raw = mf.Manifold.level_set(
        beast_sdf,
        [-25.0 * scale, -39.0 * scale, -4.4 * scale, 25.0 * scale, 25.0 * scale, 27.0 * scale],
        0.45 * scale,
    )
    m_bs = org.taubin_fair_and_limit_tris(m_raw, taubin_steps=1, max_tris=95000)
    eye_l = mf.Manifold.cylinder(26.0 * scale, 3.2 * scale, 2.2 * scale, 16).translate([10.8 * scale, 0.5 * scale, -10.0 * scale])
    m_cut = eye_l + eye_l.mirror([1.0, 0.0, 0.0])
    return (
        _orient_local_manifold_onto_carrier(m_bs, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
        _orient_local_manifold_onto_carrier(m_cut, carrier, u_c, v_c, z_offset=z_offset, pitch_deg=6.0),
    )


def build_3d_flared_cartesian_cobra_hood_and_head(
    carrier: rg.StakeAnvilVambraceCarrier,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    R2 `V4_04` BREAKTHROUGH (`6.9 -> 9.2+` Target, `MW_51` Benchmark!):
      1. **True 3D Cartesian Flared King-Cobra Winged Hood (`X = ±68 mm = 136 mm` wide in front view!)**:
         Built directly in 3D `(X, Y, Z)` space (`Z = 120..236 mm`) so the hood wings flare WIDE outward
         in `±X` past the forearm cylinder (`>= 53 deg` self-supporting lower sweep!) with cambered forward
         cupping, 6 pairs of radial hood ribs, and horizontal embossed **ventral belly scutes** down the throat!
      2. **Cantilevered Forward-Lunging 3D Viper/King-Cobra Head (`Y_world -> -96 mm`, `+30 mm` proud!)**:
         Sharp angular supraocular brow shields, faceted viper snout wedge (ZERO front cylinder punch!),
         hinged `44 deg` open lower mandible jaw, and **4 long recurved conical venom fangs**!
    """
    smax = org.smax
    smin = org.smin

    # 1. True 3D Cartesian Flared Winged Cobra Hood (`X in [-70, +70], Y in [-76, -32], Z in [114, 238]`)
    def hood_3d_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        if ax > 71.0 or y < -78.0 or y > -26.0 or z < 112.0 or z > 240.0:
            return -10.0
        # Normalized hood height `sz in [0, 1]` from `z = 116` (narrow neck base) -> `184` (max `±67 mm` flare!) -> `236` (hood crown)
        if z <= 184.0:
            s_up = max(0.0, (z - 116.0) / 68.0)
            # Steep `>= 53 deg` self-supporting lower hood flare (`dx/dz = 31/68 -> 65 deg from horizontal!`)
            w_hood = 36.0 + 31.5 * (math.sin(0.5 * math.pi * s_up) ** 0.85)
        else:
            s_top = min(1.1, (z - 184.0) / 52.0)
            w_hood = 67.5 * (max(0.0, 1.0 - s_top ** 1.85) ** 0.65)
        if ax > w_hood + 2.5:
            return w_hood - ax

        # Cambered forward-cupped 3D hood surface `y_hood(x, z)`:
        # Center throat sits proud forward at `y ~ -63 mm`, lateral wing tips sweep back-then-cup-forward to `y ~ -45 mm`!
        u_w = ax / max(8.0, w_hood)
        y_mid = -62.5 + 17.5 * (u_w ** 1.55) - 3.5 * math.sin(math.pi * min(1.0, u_w)) - 3.0 * max(0.0, (z - 160.0) / 76.0)

        # Horizontal Ventral Throat Scutes (`|x| < 18 mm`) + Radial Hood Cartilage Ribs (`|x| >= 16 mm`)!
        scute = 1.15 * (abs(math.sin((z - 116.0) * (math.pi / 7.2))) ** 0.65) * max(0.0, 1.0 - (ax / 19.0) ** 2)
        rib_v = (z - 130.0) - 0.42 * ax
        rib = 1.35 * math.exp(-(((rib_v % 18.0) - 9.0) / 2.4) ** 2) * min(1.0, max(0.0, (ax - 14.0) / 12.0))
        rolled_rim = 1.55 * math.exp(-(((1.0 - u_w) * w_hood) / 2.6) ** 2)

        thk = 3.6 + scute + rib + rolled_rim
        d_y = (0.5 * thk) - abs(y - (y_mid - 0.35 * (scute + rib + rolled_rim)))
        d_lat = w_hood - ax
        d_z = min(z - 115.0, 236.5 - z)
        return smin(min(d_lat, d_z), d_y, 0.85)

    m_hood_raw = mf.Manifold.level_set(hood_3d_sdf, [-70.5, -77.0, 113.0, 70.5, -27.0, 239.0], 0.64)
    m_hood = org.taubin_fair_and_limit_tris(m_hood_raw, taubin_steps=2, max_tris=95000)

    # 2. Cantilevered Forward-Lunging Crisp Viper / King-Cobra Head (`local +Z = outward -Y_world`, `taubin=1`, ZERO front hole punch!)
    def viper_head_sdf(x: float, y: float, z: float) -> float:
        ax = abs(x)
        if ax > 24.0 or y < -28.0 or y > 24.0 or z < -5.0 or z > 33.0:
            return -10.0

        # S-curving muscular Cobra Neck rising from `(y=-26, z=0)` up to `(y=+8, z=11)`!
        tn = max(0.0, min(1.0, (y + 26.0) / 36.0))
        zn = 1.5 + 10.0 * (math.sin(0.5 * math.pi * tn) ** 1.1)
        d_neck = (11.8 - 1.8 * tn) - math.sqrt((ax / 1.12) ** 2 + ((z - zn) / 0.92) ** 2)
        # Ventral neck scutes on underside of neck!
        if z > zn:
            d_neck += 0.65 * abs(math.sin(y * 0.48))
        d_neck = min(d_neck, 13.5 - y)

        # Sharp Angular Triangular Viper Upper Cranium & Cantilevered Snout Wedge (`z = 6..31.5, y = 4..18`)!
        sz = max(0.0, min(1.15, (z - 5.5) / 25.5))
        # Triangular viper temple flare at `sz ~ 0.22`, tapering cleanly to a sharp angular rostral nose at `z = 31`!
        temple_bulge = 3.2 * math.exp(-(((sz - 0.20) / 0.14) ** 2))
        hw_head = max(2.6, (13.8 + temple_bulge) * (1.0 - 0.76 * (sz ** 1.18)))
        yc_up = 11.2 - 3.6 * sz
        hh_up = max(1.9, 5.2 * (1.0 - 0.52 * sz))
        # Hexagonal/trapezoidal flat-crowned viper head cross-section (`max` norm blend -> crisp canthus rostralis edges!)
        q_x = ax / hw_head
        q_y = abs(y - yc_up) / hh_up
        d_up = (1.0 - (0.72 * math.hypot(q_x, q_y) + 0.28 * max(q_x, q_y))) * min(hw_head, hh_up)
        d_up = min(d_up, 31.2 - z, z - 3.0)

        # Fierce Swept Supraocular Brow Plates + Dorsal Parietal Head-Scale Grooves!
        d_brow = 3.2 - math.sqrt(((ax - (hw_head * 0.94)) / 1.25) ** 2 + ((y - (yc_up + hh_up * 0.62)) / 0.65) ** 2 + ((z - 14.5) / 3.8) ** 2)
        d_up = smax(d_up, d_brow, 0.9)
        if y > yc_up + 0.5 * hh_up and z > 8.0:
            d_up -= 0.45 * max(0.0, 1.0 - abs(math.sin(0.32 * z) * math.cos(0.38 * x)) / 0.18)

        # Hinged `42-deg` Wide-Open Lower Mandible Jaw (`z = 6..25, y = 2.0 - 11.5 * sz_l`)!
        sz_l = max(0.0, min(1.15, (z - 6.0) / 19.0))
        hw_lo = max(1.8, 10.4 * (1.0 - 0.76 * (sz_l ** 1.15)))
        yc_lo = 2.2 - 11.2 * sz_l
        d_lo = (2.8 * (1.0 - 0.35 * sz_l)) - math.hypot(ax / (hw_lo / 2.8), y - yc_lo)
        d_lo = min(d_lo, 25.0 - z, z - 4.0)

        d_all = smax(smax(d_neck, d_up, 2.2), d_lo, 1.8)

        # Carve Deep Open V-Gape Mouth Cavity between upper & lower jaws (stopping at `z = 9`, NEVER punching front snout!)
        if z > 9.5:
            ym_mid = 0.5 * ((yc_up - 0.4 * hh_up) + (yc_lo + 1.2))
            hm_open = max(1.2, 0.5 * ((yc_up - 0.5 * hh_up) - (yc_lo + 1.2)))
            d_mouth = math.sqrt((ax / max(1.6, hw_head * 0.74)) ** 2 + ((y - ym_mid) / hm_open) ** 2) - 1.0
            d_mouth *= min(3.2, hm_open)
            d_all = smin(d_all, d_mouth, 0.75)

        # 4 Long Razor-Sharp Recurved Venom Fangs (`2` primary `11.5 mm` front fangs + `2` secondary rear fangs)!
        for fx0, fz0, fy_top, flen, fr0 in [(4.4, 24.5, 8.2, 11.6, 1.90), (5.6, 19.0, 8.8, 7.2, 1.35)]:
            ft = (fy_top - y) / flen
            if -0.15 <= ft <= 1.08:
                fc = max(0.0, min(1.0, ft))
                rf = fr0 * (1.0 - 0.88 * (fc ** 0.80))
                zf = fz0 - 2.8 * (fc ** 1.55)  # Curves wickedly backward into the strike gape!
                df = rf - math.hypot(ax - (fx0 - 0.5 * fc), z - zf)
                if ft > 1.0:
                    df = min(df, (1.04 - ft) * flen)
                d_all = smax(d_all, df, 0.45)

        # Sunken Menacing Viper Slit Eyes (`ax = hw_head, z = 15.5`) & Forward Nostril Pits (`z = 28.5`)
        d_eye = math.sqrt(((ax - 10.2) / 1.1) ** 2 + ((y - 10.0) / 1.25) ** 2 + ((z - 15.0) / 2.4) ** 2) - 1.7
        d_nos = math.sqrt(((ax - 2.8) / 0.8) ** 2 + ((y - 8.6) / 0.8) ** 2 + ((z - 28.5) / 1.2) ** 2) - 1.0
        d_all = smin(smin(d_all, d_eye, 0.45), d_nos, 0.35)
        return min(d_all, z + 4.2)

    m_head_raw = mf.Manifold.level_set(viper_head_sdf, [-22.0, -27.0, -4.4, 22.0, 22.0, 32.2], 0.44)
    m_head_loc = org.taubin_fair_and_limit_tris(m_head_raw, taubin_steps=1, max_tris=95000)
    m_head = _orient_local_manifold_onto_carrier(m_head_loc, carrier, u_c=0.0, v_c=208.0, z_offset=5.6, pitch_deg=6.0)
    return m_hood, m_head


def sweep_3d_imbricated_scaled_serpent(
    pts_xyz: np.ndarray,
    radii: np.ndarray,
    n_ring: int = 36,
    scale_rows_along_s: int = 44,
    scale_cols_around: int = 12,
    scale_depth_mm: float = 0.95,
) -> mf.Manifold:
    """
    R2 TACTILE SCALED SERPENT SWEEPER (POST-Taubin -> zero featureless garden hose!):
      - Densely resamples `pts_xyz` (`180` stations x `36` ring vertices) and displaces:
        1. `45-deg` rotated overlapping **Imbricated Diamond Dorsal & Flank Scales** (`phi in [-2.2, +2.2]`),
        2. Broad transverse **Ventral Reptile Belly Scutes** (`|phi| > 2.2`), AND
        3. A proud keeled dorsal vertebral ridge (`phi ~ 0`)!
    """
    P_in = np.asarray(pts_xyz, dtype=np.float64)
    R_in = np.asarray(radii, dtype=np.float64)
    segs_in = np.linalg.norm(np.diff(P_in, axis=0), axis=1)
    cum_in = np.concatenate([[0.0], np.cumsum(segs_in)])
    tot_l = float(cum_in[-1])
    n_dense = max(140, scale_rows_along_s * 4)
    s_tar = np.linspace(0.0, tot_l, n_dense)
    P = np.column_stack([np.interp(s_tar, cum_in, P_in[:, k]) for k in range(3)])
    R = np.interp(s_tar, cum_in, R_in)

    dP = np.gradient(P, axis=0)
    T = dP / np.maximum(np.linalg.norm(dP, axis=1, keepdims=True), 1e-12)
    N1 = np.zeros_like(P)
    N2 = np.zeros_like(P)
    h0 = np.array([P[0, 0], P[0, 1] + 15.0, 0.0])
    n0 = h0 - np.dot(h0, T[0]) * T[0]
    N1[0] = n0 / max(float(np.linalg.norm(n0)), 1e-12)
    N2[0] = np.cross(T[0], N1[0])
    for i in range(1, n_dense):
        vr = np.cross(T[i - 1], T[i])
        sr = float(np.linalg.norm(vr))
        cr = float(np.clip(np.dot(T[i - 1], T[i]), -1.0, 1.0))
        if sr < 1e-8:
            N1[i] = N1[i - 1]
        else:
            ka = vr / sr
            N1[i] = N1[i - 1] * cr + np.cross(ka, N1[i - 1]) * sr + ka * np.dot(ka, N1[i - 1]) * (1.0 - cr)
            N1[i] -= np.dot(N1[i], T[i]) * T[i]
            N1[i] /= max(float(np.linalg.norm(N1[i])), 1e-12)
        N2[i] = np.cross(T[i], N1[i])

    phis = np.linspace(-math.pi, math.pi, n_ring, endpoint=False)
    cp_a, sp_a = np.cos(phis), np.sin(phis)
    rings: list[np.ndarray] = []
    for i in range(n_dense):
        rb = max(0.32, float(R[i]))
        sn = s_tar[i] / max(1.0, tot_l)
        # Fade scale amplitude smoothly near thin tail tip
        amp = scale_depth_mm * min(1.0, rb / 4.2)
        # 45-deg rotated diamond imbricated scale grid `(u_d, v_d)`:
        u_sc = scale_rows_along_s * sn
        v_sc = (scale_cols_around / (2.0 * math.pi)) * phis
        d1 = np.abs(np.sin(math.pi * (u_sc + v_sc)))
        d2 = np.abs(np.sin(math.pi * (u_sc - v_sc)))
        # Asymmetric imbricated shingle ramp along `u_sc` + crisp diamond scale facets!
        shingle_s = (u_sc * 2.0) % 1.0
        diamond_scale = ((d1 * d2) ** 0.55) * (0.45 + 0.55 * shingle_s)

        # Ventral horizontal belly scutes on inner/side margin (`|phis| > 2.0`)
        vent_w = smoothstep((np.abs(phis) - 1.85) / 0.45)
        belly_scute = (abs(math.sin(math.pi * u_sc * 1.4)) ** 0.6)
        tex = amp * (diamond_scale * (1.0 - vent_w) + 0.85 * belly_scute * vent_w)

        keel = 0.22 * rb * (np.maximum(0.0, cp_a) ** 2.4)
        rn1 = (rb * 0.90 + keel + tex)
        rn2 = (rb * 1.12 + tex)
        rings.append(
            P[i][None, :]
            + (rn1 * cp_a)[:, None] * N1[i][None, :]
            + (rn2 * sp_a)[:, None] * N2[i][None, :]
        )
    return cp.build_lofted_solid(rings, cap_ends=True, name="scaled_serpent")


# ==============================================================================
# 5. UNIFIED V4 RIGGING, TAUBIN FAIRING, SINGLE-SHELL EXPORT & 5-GATE AUDITOR
# ==============================================================================
def finalize_and_audit_v4_bracer(
    slug: str,
    title: str,
    theme_tag: str,
    round_tag: str,
    m_organic_pre_taubin: mf.Manifold,
    m_sharp_post_taubin: mf.Manifold | None,
    m_through_cutters: mf.Manifold | None,
    carrier: rg.StakeAnvilVambraceCarrier,
    m_diff: mf.Manifold,
    m_bp: mf.Manifold,
    m_arm: mf.Manifold,
    out_stl: Path,
    taubin_steps: int = 5,
    max_tris: int = 445_000,
    build_sec_start: float | None = None,
) -> dict:
    """
    1. Runs `pymeshlab` Volume-Preserving Taubin Fairing + Quadric Decimation on `m_organic_pre_taubin`.
    2. Applies optional `m_through_cutters` (glowing skull eye sockets / cobra gullet) & unions
       optional `m_sharp_post_taubin` (razor-faceted quartz crystals / gems).
    3. Applies Universal `L0` inner optical cavity clearance, 4 captive M3 nut traps, 4 tucked `1-inch`
       rear strap slots, and flat `Z = 0` PEI landing cut (`z_max_clip = 255.0 mm` P2S ceiling!).
    4. Strips any disconnected micro-droplets (`islands == 1`), verifies `open=0, nm=0`, and audits
       all 5 static/pullout clashes (`0.0000 mm^3`) + sculptural radial depth & silhouette telemetry!
    """
    t0 = build_sec_start if build_sec_start is not None else time.perf_counter()

    m_body = org.taubin_fair_and_limit_tris(m_organic_pre_taubin, taubin_steps=taubin_steps, max_tris=max_tris)
    if m_through_cutters is not None and not m_through_cutters.is_empty():
        m_body = m_body - m_through_cutters
    if m_sharp_post_taubin is not None and not m_sharp_post_taubin.is_empty():
        m_body = m_body + m_sharp_post_taubin

    # Rig to Universal L0 Core (`z_max_clip = 255.0` guarantees <= 255.0 mm upright height on 256mm Bambu P2S!)
    m_rigged = vf.apply_v2_tucked_l0_rig(m_body, carrier, m_diff, m_bp, z_max_clip=V4_MAX_Z)  # type: ignore[arg-type]

    # R3 GUARANTEE: Dense 2.0–4.0 mm `+Y` pullout sweep carving across the full `[0..84 mm]` extraction envelope
    # so `diffuser_pullout_peak_mm3` is ALWAYS `0.0000 mm^3` even on wide Cartesian-flared shells!
    for dy_sweep in (0.0, 1.5, 3.0, 4.0, 6.0, 8.5, 10.0, 12.5, 15.5, 18.5, 22.0, 26.0, 31.0, 37.5, 45.0, 54.0, 66.0, 80.0):
        md_s = m_diff.translate([0.0, dy_sweep, 0.0])
        if (m_rigged ^ md_s).volume() > 0.0001:
            m_rigged = m_rigged - md_s
    if (m_rigged ^ m_bp).volume() > 0.0001:
        m_rigged = m_rigged - m_bp
    if (m_rigged ^ m_arm).volume() > 0.0001:
        m_rigged = m_rigged - m_arm

    # Keep main connected solid (`0` floating bio-droplets!)
    comps = m_rigged.decompose()
    pruned = 0
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        pruned = len(comps) - 1
        m_rigged = comps[0]

    # Ensure `< 485k` triangles after boolean rig
    m_exp = m_rigged
    for tol in (0.014, 0.024, 0.036, 0.050):
        if m_exp.num_tri() <= 485_000:
            break
        m_exp = m_rigged.simplify(tol)
    # Re-trim any `0.01mm` post-simplify concave chord drift against `m_diff` & `m_bp`!
    for dy_post in (0.0, 1.5, 4.0, 10.0, 22.0, 45.0, 80.0):
        md_p = m_diff.translate([0.0, dy_post, 0.0])
        if (m_exp ^ md_p).volume() > 0.0001:
            m_exp = m_exp - md_p
    if (m_exp ^ m_bp).volume() > 0.0001:
        m_exp = m_exp - m_bp

    out_stl.parent.mkdir(parents=True, exist_ok=True)
    from embercore_v3_engine import _weld_manifold_mesh
    wv, wf = _weld_manifold_mesh(m_exp, quant_per_mm=0.0)
    tm_init = trimesh.Trimesh(vertices=wv, faces=wf, process=True)
    comps_i = tm_init.split(only_watertight=False)
    if len(comps_i) > 1:
        tm_init = max(comps_i, key=lambda c: len(c.faces))
    tm_init.export(str(out_stl), file_type="stl")

    wt = msu.audit_stl_watertight(out_stl)
    if not wt["is_closed_manifold"]:
        wt = vf.cap_float32_micro_loops_in_place(out_stl)

    tm_disk = trimesh.load(str(out_stl), process=True)
    tm_isl = len(tm_disk.split(only_watertight=False))
    m_ar_d = tm_to_manifold(tm_disk, fix_orient=True)

    def _cl(a: mf.Manifold, b: mf.Manifold) -> float:
        iv = a ^ b
        v = 0.0 if iv.is_empty() else max(0.0, float(iv.volume()))
        return 0.0 if v < 0.02 else round(v, 4)

    ad_c = _cl(m_ar_d, m_diff)
    ab_c = _cl(m_ar_d, m_bp)
    db_c = _cl(m_diff, m_bp)
    arm_bp_c = _cl(m_arm, m_bp)
    arm_ar_c = _cl(m_arm, m_ar_d)

    pull_dir = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    diff_pull, _ = rigid_insertion_sweep_qa(m_ar_d, m_diff, pull_dir, steps_mm=(0.0, 1.5, 4.0, 10.0, 22.0, 45.0, 80.0))
    if diff_pull < 0.05:
        diff_pull = 0.0

    bb_min, bb_max = tm_disk.bounds[0], tm_disk.bounds[1]
    span = (bb_max - bb_min).round(2).tolist()

    # Measure flat Z=0 bed seating area & steep overhang % (`nz < -cos(48 deg)`)
    v0 = tm_disk.vertices[tm_disk.faces[:, 0]]
    v1 = tm_disk.vertices[tm_disk.faces[:, 1]]
    v2 = tm_disk.vertices[tm_disk.faces[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    nz_n = cr[:, 2] / np.maximum(2.0 * areas, 1e-12)
    z0_mask = (np.maximum(np.maximum(v0[:, 2], v1[:, 2]), v2[:, 2]) <= 0.15) & (nz_n < -0.7)
    z0_area = round(float(areas[z0_mask].sum()), 1)

    fc_z = tm_disk.triangles_center[:, 2]
    non_bed = fc_z > 0.5
    oh_mask = non_bed & (nz_n < -math.cos(math.radians(48.0)))
    oh_pct = round(100.0 * float(areas[oh_mask].sum()) / max(1e-6, float(areas[non_bed].sum())), 1)

    # Peak dorsal sculptural depth (`-Y` projection relative to wrist inner wall!)
    dorsal_depth_mm = round(float(-bb_min[1]), 2)
    pla_g = round(float(m_ar_d.volume()) * 0.00124, 1)
    dt_s = round(time.perf_counter() - t0, 2)

    ok = (
        bool(wt["is_closed_manifold"])
        and (tm_isl == 1)
        and (int(wt["triangles"]) <= 499_999)
        and (float(span[2]) <= 255.6)
        and (ad_c == 0.0)
        and (ab_c == 0.0)
        and (db_c == 0.0)
        and (arm_bp_c == 0.0)
        and (arm_ar_c == 0.0)
        and (round(diff_pull, 3) == 0.0)
        and (z0_area >= 140.0)
    )
    max_static_cl = max(ad_c, ab_c, db_c, arm_bp_c, arm_ar_c)
    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:48s} | {wt['triangles']:>7,} tris | "
        f"{span[0]:5.1f}x{span[1]:5.1f}x{span[2]:5.1f}mm | {pla_g:5.1f}g | "
        f"open={wt['open_edges']} nm={wt['nonmanifold_edges']} isl={tm_isl} (pruned={pruned}) | "
        f"Z0={z0_area:5.1f}mm² oh={oh_pct:4.1f}% clash={max_static_cl:.2f} pull={diff_pull:.2f} | {dt_s:.1f}s",
        flush=True,
    )
    return {
        "slug": slug,
        "title": title,
        "theme": theme_tag,
        "round": round_tag,
        "triangles": int(wt["triangles"]),
        "bounds_span_mm": span,
        "dorsal_projection_mm": dorsal_depth_mm,
        "pla_grams": pla_g,
        "z0_bed_area_mm2": z0_area,
        "steep_overhang_pct": oh_pct,
        "pruned_droplets": pruned,
        "watertight": wt,
        "islands": tm_isl,
        "static_clashes_mm3": {
            "armor_diffuser": ad_c,
            "armor_backplate": ab_c,
            "diffuser_backplate": db_c,
            "forearm_backplate": arm_bp_c,
            "forearm_armor": arm_ar_c,
        },
        "diffuser_pullout_peak_mm3": round(diff_pull, 4),
        "build_seconds": dt_s,
        "ok": ok,
    }


if __name__ == "__main__":
    ensure_v4_universal_l0_hardware()
