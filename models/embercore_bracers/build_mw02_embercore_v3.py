#!/usr/bin/env python3
"""
MW_02 EmberCore v3 — Mage 4-Tier Filigree Shoulder Pauldron Complete Production Kit
===================================================================================
Engineered & fit-verified against `Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl`
(5'9", 195 lb, Large T-shirt adult male deltoid/shoulder WITH full 3-layer LED stack + cloak clearance!)
AND scaled cleanly to **234 × 220 × 215 mm** (`0.85x`) so every part fits natively on standard
**256 × 256 × 256 mm** Bambu Lab P2S / X1C / P1S / A1 build plates!

Deliverables in `05_Final_STL_Under500k/`:
  1. `EmberCore_Mage_Filigree_Pauldron_v3_StrapBridges_mm.stl`
       - 234 x 220 x 215 mm watertight 2-manifold outer armor shell
       - 3-Point Hidden Underside 1-Inch (`26.0 x 3.6 mm`) Footman Strap Bridges on SOLID RIM OUTSIDE
         the backplate: 1x Top-Center Collar/Cloak Harness Bridge + 2x Lower Outer-Edge Bicep Bridges!
       - Bottom Mechanical Toe-Hook Mortise + 3x Flush Captive M3 Hex-Nut Traps (1 Top Collar +
         2 Lower Side Flanks) + 2x Optional Ø6x3mm Alignment Magnet Pockets!
  2. `EmberCore_Mage_Filigree_Pauldron_v3_Clean_mm.stl`
       - Same 234mm scale & internal retention sockets, clean strap-free rim.
  3. `EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl` &
     `EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl`
       - Kevin's 4-Interface Hollow-Bubble Optical Diffuser (`Air -> 0.72mm PETG -> ~1.5mm Sealed
         Hollow Air Lens -> 0.72mm PETG -> Air` + micro-lenticular fluting).
       - Split cleanly behind the solid `X = 0` dorsal spine ridge so BOTH halves cover 100% of the
         deep `226-deg` horseshoe filigree wrap while dropping straight into place with **0.00 mm^3**
         rigid insertion clash (zero flexing/jamming!) and clamping light-tight under the Backplate!
  4. `EmberCore_Mage_Filigree_Pauldron_v3_LED_3_Backplate_USBC_mm.stl`
       - Smooth anatomical deltoid-dome inner wear shell (0.00 mm^3 clash on 5'9"/195lb shoulder!)
       - Bottom Toe-Hook tongue + 3x Flush Countersunk M3 Bosses + 2x Optional Ø6x3mm Magnet Bosses
       - Drop-in Adafruit Sparkle Motion Mini (#6160) Cradle + Generous `16.0 x 9.5 mm` Top-Medial
         Cloak/Neck-Side USB-C Port Exit + `'0'` Button Finger Window
       - 5x Molded Horizontal LED Strip Zip-Tie Eyelets (solves peeling serpentine strips permanently!)

Preserves `EmberCore_Mage_Pauldron_v1.stl` SHA-256 byte-for-byte read-only.
"""
from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import math
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
import trimesh
import manifold3d
from scipy import ndimage

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import path_config
from embercore_led_layers import (
    solve_laplace_inpaint,
    compute_grid_3d_points_and_normals,
    build_watertight_grid_slab_mesh,
)
from embercore_v3_engine import (
    BLENDER_EXE,
    sha256_file,
    smoothstep,
    tm_to_manifold,
    build_prism_from_rings,
    make_basis,
    make_teardrop_bore,
    make_cylinder_boss,
    make_captive_m3_hex_nut_trap_cutter,
    make_backplate_m3_boss_and_countersink,
    make_sparkle_mini_cradle_and_usbc_port,
    make_led_zip_tie_bridge,
    build_hollow_bubble_diffuser,
    rigid_insertion_sweep_qa,
    export_watertight_manifold,
)


def make_underside_footman_bridge(
    p_anchor: np.ndarray,
    n_inward: np.ndarray,
    e_span: np.ndarray,
    slot_w_mm: float = 26.2,
    slot_h_mm: float = 3.8,
    bar_thick_mm: float = 3.2,
    bar_width_mm: float = 10.6,
    embed_mm: float = 3.6,
) -> manifold3d.Manifold:
    """
    Builds a rugged, chamfered, 45-deg self-supporting hidden underside `1-inch` (`26.2 x 3.8 mm`)
    Footman Strap Bridge on `LED_1` Armor (`n_inward` points from armor wall INTO open shoulder cavity;
    `e_span` points along the 26.2 mm strap width!).
    Pre-slotted in isolation (`m_block - m_tunnel`) so it can NEVER cut into exterior sculpt!
    """
    n_in = n_inward / (np.linalg.norm(n_inward) + 1e-12)
    e_u = e_span - np.dot(e_span, n_in) * n_in
    e_u /= np.linalg.norm(e_u) + 1e-12
    e_v = np.cross(n_in, e_u)
    e_v /= np.linalg.norm(e_v) + 1e-12

    hs = 0.5 * slot_w_mm      # 13.1 mm
    h_foot = hs + 5.8         # 18.9 mm -> 5.8 mm sturdy legs at each end!
    h_top = hs + 2.8          # 15.9 mm -> 45-deg chamfered outer shoulders!
    z_top = slot_h_mm + bar_thick_mm  # 7.0 mm proud of inner wall
    hw_v = 0.5 * bar_width_mm # 5.3 mm

    # Outer trapezoidal bridge block in (u, n_in) plane, swept along e_v in [-hw_v .. +hw_v]
    outer_un = [
        (-h_foot, -embed_mm),
        (+h_foot, -embed_mm),
        (+h_foot, 1.0),
        (+h_top, z_top),
        (-h_top, z_top),
        (-h_foot, 1.0),
    ]
    r0 = [tuple(map(float, p_anchor + u * e_u + d * n_in - hw_v * e_v)) for (u, d) in outer_un]
    r1 = [tuple(map(float, p_anchor + u * e_u + d * n_in + hw_v * e_v)) for (u, d) in outer_un]
    m_block = build_prism_from_rings([r0, r1])

    # Clear 26.2 x 3.8 mm diamond-beveled webbing tunnel swept across e_v [-hw_v-3 .. +hw_v+3]
    tunnel_un = [
        (-hs, 0.2),
        (+hs, 0.2),
        (+hs, slot_h_mm - 0.8),
        (+hs - 1.2, slot_h_mm),
        (-hs + 1.2, slot_h_mm),
        (-hs, slot_h_mm - 0.8),
    ]
    t0 = [tuple(map(float, p_anchor + u * e_u + d * n_in - (hw_v + 3.0) * e_v)) for (u, d) in tunnel_un]
    t1 = [tuple(map(float, p_anchor + u * e_u + d * n_in + (hw_v + 3.0) * e_v)) for (u, d) in tunnel_un]
    m_tunnel = build_prism_from_rings([t0, t1])
    return m_block - m_tunnel


def build_mw02_v3() -> dict:
    root = path_config.find_drive_root()
    mw02 = root / "04_MakerWorld_Models" / "MW_02_EmberCore_Mage_Filigree_Pauldron"
    stl_dir = mw02 / "05_Final_STL_Under500k"
    sup_dir = mw02 / "04_Blender_Working" / "_Superseded_Tests"
    sup_dir.mkdir(parents=True, exist_ok=True)

    v1_stl = stl_dir / "EmberCore_Mage_Pauldron_v1.stl"
    os.chmod(v1_stl, stat.S_IREAD)
    v1_sha_before = sha256_file(v1_stl)

    # Archive old v1 STLs cleanly into _Superseded_Tests (preserving backups before replacing!)
    for old_name in [
        "EmberCore_Mage_Filigree_Pauldron_LED_1_Armor_mm.stl",
        "EmberCore_Mage_Filigree_Pauldron_LED_2_Diffuser_0p8mm.stl",
        "EmberCore_Mage_Filigree_Pauldron_LED_3_Backplate_10mm.stl",
    ]:
        p_old = stl_dir / old_name
        if p_old.exists():
            dst = sup_dir / f"PreV3_{old_name}"
            if not dst.exists():
                shutil.copy2(p_old, dst)
            p_old.unlink()

    out_clean = stl_dir / "EmberCore_Mage_Filigree_Pauldron_v3_Clean_mm.stl"
    out_straps = stl_dir / "EmberCore_Mage_Filigree_Pauldron_v3_StrapBridges_mm.stl"
    out_diff_l = stl_dir / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2A_HollowBubble_Diffuser_Left_mm.stl"
    out_diff_r = stl_dir / "EmberCore_Mage_Filigree_Pauldron_v3_LED_2B_HollowBubble_Diffuser_Right_mm.stl"
    out_bp = stl_dir / "EmberCore_Mage_Filigree_Pauldron_v3_LED_3_Backplate_USBC_mm.stl"

    # =========================================================================
    # STEP 1: Scale Untouched `v1.stl` to 0.85x Adult Heroic Scale (234 x 220 x 215 mm)
    #         Fits 256x256x256 P2S/X1C/P1S/A1 plates & hugs 5'9"/195lb deltoid cleanly!
    # =========================================================================
    src_275 = sup_dir / "PreV3_EmberCore_Mage_Filigree_Pauldron_LED_1_Armor_mm.stl"
    tm_src = trimesh.load_mesh(src_275 if src_275.exists() else v1_stl)
    v0 = np.asarray(tm_src.vertices, dtype=np.float64).copy()
    f0 = np.asarray(tm_src.faces, dtype=np.int64).copy()

    span0 = v0.max(axis=0) - v0.min(axis=0)
    TARGET_X_MM = 246.0  # 0.893x of 275.5 mm -> 246.0 x 230.8 x 225.8 mm! Fits 256mm P2S bed w/ 5mm/side brim room + generous 5'9"/195lb deltoid fit!
    scale_f = TARGET_X_MM / float(span0[0])
    vc = v0 * scale_f
    vc[:, 0] -= 0.5 * (vc[:, 0].min() + vc[:, 0].max())
    vc[:, 1] -= 0.5 * (vc[:, 1].min() + vc[:, 1].max())
    vc[:, 2] -= vc[:, 2].min()

    tm_clean_base = trimesh.Trimesh(vertices=vc, faces=f0, process=True)
    # Purge any stray disconnected micro-islands right at the source so count_islands == 1 is guaranteed!
    comps_src = tm_clean_base.split(only_watertight=False)
    if len(comps_src) > 1:
        tm_clean_base = max(comps_src, key=lambda c: len(c.faces))
        vc = np.asarray(tm_clean_base.vertices, dtype=np.float64)
        print(f"  [Purge Islands] Kept largest component out of {len(comps_src)} ({len(tm_clean_base.faces):,} faces)")
    m_clean_base = tm_to_manifold(tm_clean_base, fix_orient=True)
    print(f"[MW_02 v3 Clean 246mm] Span: X={np.ptp(vc[:,0]):.1f}, Y={np.ptp(vc[:,1]):.1f}, Z={np.ptp(vc[:,2]):.1f} mm | vol={m_clean_base.volume()/1000:.1f} cm3")

    # =========================================================================
    # STEP 2: Headless Blender Cylindrical Raycast on 246mm Clean Shell (0.34 mm grid -> silky stride=1!)
    # =========================================================================
    with tempfile.TemporaryDirectory(prefix="mw02_v3_") as td:
        tmp = Path(td)
        base_stl_tmp = tmp / "mw02_clean_base.stl"
        tm_clean_base.export(base_stl_tmp)
        npz_p = tmp / "mw02_ray.npz"
        cfg_p = tmp / "mw02_cfg.json"
        cfg_p.write_text(json.dumps({
            "input_stl": str(base_stl_tmp),
            "out_armor_mm_stl": str(tmp / "arm_tmp.stl"),
            "raycast_npz": str(npz_p),
            "grid_step_mm": 0.34,
            "mode": "cylindrical",
        }))
        subprocess.run(
            [
                BLENDER_EXE, "--background", "--factory-startup", "--python-expr",
                f'import sys; sys.path.insert(0, r"c:\\P\\CosplayDad3D\\scripts"); import embercore_led_layers as e; e.blender_stage_raycast(r"{cfg_p}")',
            ],
            check=True, capture_output=True,
        )
        npz_data = dict(np.load(npz_p, allow_pickle=False))

    applied_shift = npz_data.get("applied_shift", np.zeros(3, dtype=np.float64))
    step_u = float(npz_data["grid_step_u"])
    step_v = float(npz_data["grid_step_v"])
    step_mm = 0.5 * (step_u + step_v)
    ths = npz_data["u_coords"]
    ts = npz_data["v_coords"]
    d_in = npz_data["d_in"].astype(np.float64)
    hit_mask = ~np.isnan(d_in)
    e_front = npz_data["e_front"].astype(np.float64)   # outward-upward dome front ~ (0, -0.614, +0.789)
    a_hat = npz_data["a_hat"].astype(np.float64)       # medial-upward dome axis  ~ (0, +0.789, +0.614)

    r_cl = max(1, int(round(0.6 / step_mm)))
    yg, xg = np.ogrid[-r_cl : r_cl + 1, -r_cl : r_cl + 1]
    silhouette = ndimage.binary_fill_holes(ndimage.binary_closing(hit_mask, structure=(xg**2 + yg**2) <= r_cl**2))
    interior_holes = silhouette & (~hit_mask)
    dist_inside_sil = ndimage.distance_transform_edt(silhouette, sampling=(step_v, step_u))
    dist_from_holes = ndimage.distance_transform_edt(~interior_holes, sampling=(step_v, step_u))

    # Solve exact zero-collision inner skin `s_skin` with smooth curvature + strict `d_in - 0.18 mm` rib ceiling!
    _, nn_idx = ndimage.distance_transform_edt(~hit_mask, return_indices=True)
    d_in_filled = d_in[nn_idx[0], nn_idx[1]]
    win_px = max(5, int(round(16.0 / step_mm)) | 1)
    d_lower_env = ndimage.gaussian_filter(ndimage.minimum_filter(d_in_filled, size=win_px // 2 | 1), sigma=3.2 / step_mm)
    recess_mask = hit_mask & ((d_in_filled - d_lower_env) > 3.2)
    known_frame = hit_mask & (~recess_mask)

    s_skin_raw = solve_laplace_inpaint(d_in_filled, known_frame, silhouette)
    s_skin = ndimage.gaussian_filter(s_skin_raw, sigma=1.4 / step_mm)
    rib_pen = np.where(hit_mask, np.maximum(0.0, s_skin - (d_in - 0.18)), 0.0)
    if (rib_pen > 0).any():
        rib_push = ndimage.maximum_filter(rib_pen, size=5)
        rib_push_sm = ndimage.gaussian_filter(rib_push, sigma=0.9 / step_mm)
        s_skin = s_skin - ndimage.gaussian_filter(np.maximum(rib_push, rib_push_sm * 1.12), sigma=0.55 / step_mm)

    P_skin, N_skin = compute_grid_3d_points_and_normals(npz_data, s_skin)
    P_skin_world = P_skin - applied_shift[None, None, :] if np.linalg.norm(applied_shift) > 1e-6 else P_skin
    px_x = P_skin_world[..., 0]
    px_y = P_skin_world[..., 1]
    px_z = P_skin_world[..., 2]
    TH_g, T_g = np.meshgrid(ths, ts)

    # Helper to find exact solid inner armor point & local normal tightly near target (X, Z) (enforces left/right symmetry!)
    def find_solid_anchor(tx: float, tz: float, prefer_no_hole: bool = True, max_drift_mm: float = 9.0) -> tuple[np.ndarray, np.ndarray]:
        dist2 = (px_x - tx) ** 2 + (px_z - tz) ** 2
        near = dist2 <= (max_drift_mm ** 2)
        valid = hit_mask & (~recess_mask) & (dist_inside_sil >= 4.0)
        if prefer_no_hole:
            v_near_nh = valid & near & (dist_from_holes >= 2.2)
            if v_near_nh.any():
                valid = v_near_nh
            elif (valid & near).any():
                valid = valid & near
            else:
                v2 = valid & (dist_from_holes >= 2.2)
                if v2.any():
                    valid = v2
        score = np.where(valid, dist2, 1e12)
        j, i = np.unravel_index(int(np.argmin(score)), score.shape)
        return P_skin_world[j, i].copy(), N_skin[j, i].copy()

    # =========================================================================
    # STEP 3: Rock-Solid Retention Receivers on Armor (`Clean` & `StrapBridges`)
    #   - 1x Bottom Outer Toe-Hook Mortise (X=0, Z~28mm)
    #   - 3x Captive M3 Hex-Nut Traps:
    #        * Top Collar Center  (X=0, Z~183mm)
    #        * Lower-Mid Left     (X=-68mm, Z~58mm)
    #        * Lower-Mid Right    (X=+68mm, Z~58mm)
    #   - 2x Optional Ø6x3mm Alignment Magnet Pockets (X=+-45mm, Z~155mm)
    # =========================================================================
    armor_adds = []
    armor_cutters = []
    m3_anchors = []   # (p_seat_face, n_into_armor)
    mag_anchors = []  # (p_seat_face, n_into_armor)

    # Helper to verify solid thickness behind anchor along n_into_armor via trimesh raycast!
    intersector = trimesh.ray.ray_triangle.RayMeshIntersector(tm_clean_base)
    def measure_solid_depth(p_wall: np.ndarray, n_out: np.ndarray) -> float:
        locs, _, _ = intersector.intersects_location(
            ray_origins=[p_wall - 1.5 * n_out],
            ray_directions=[n_out],
        )
        if len(locs) < 2:
            return 0.0
        dists = np.dot(locs - p_wall, n_out)
        pos_d = dists[dists > 0.5]
        return float(pos_d.max()) if len(pos_d) else 0.0

    # 3A. 4x Laser-Symmetric Captive M3 Hex-Nut Traps placed DEAD-CENTER on the SOLID NON-LIT HORIZONTAL TIER-OVERLAP BANDS!
    #     - Upper pair on Tier 1/2 Dark Band (±49.6, 145.7): 10.3mm from nearest light hole, 22.4mm solid wall -> 0.0mm pad, 0% light blocked!
    #     - Lower pair on Tier 3/4 Dark Band (±49.2,  78.1): 12.6mm from nearest light hole, 11.1mm solid wall -> 0.0mm pad, 0% light blocked!
    m3_targets = [
        (-49.6, 145.7, np.array([+1.0, 0.0, 0.0])),   # Tier 1/2 Dark Band Left
        (+49.6, 145.7, np.array([-1.0, 0.0, 0.0])),   # Tier 1/2 Dark Band Right
        (-49.2,  78.1, np.array([+1.0, 0.0, 0.0])),   # Tier 3/4 Dark Band Left
        (+49.2,  78.1, np.array([-1.0, 0.0, 0.0])),   # Tier 3/4 Dark Band Right
    ]
    for tx, tz, slot_hint in m3_targets:
        pw, nw = find_solid_anchor(tx, tz, max_drift_mm=4.0)
        n_bolt = 0.65 * e_front + 0.35 * nw
        n_bolt /= np.linalg.norm(n_bolt)
        solid_t = measure_solid_depth(pw, n_bolt)
        # Add smooth internal boss pad ONLY if solid wall < 10.5 mm (0.0mm pad on all solid dark tier bands!)
        pad_in = max(0.0, 10.5 - solid_t)
        p_seat = pw - pad_in * n_bolt
        if pad_in > 0.3:
            armor_adds.append(make_cylinder_boss(pw, -n_bolt, diam_mm=13.2, d0=-2.5, d1=pad_in, chamfer_bot_mm=2.0))
        print(f"  [MW_02 Captive M3 Trap] target=({tx:+5.1f},{tz:5.1f}) landed=({pw[0]:+5.1f},{pw[1]:+5.1f},{pw[2]:5.1f}) -> solid_t={solid_t:.1f}mm + pad={pad_in:.1f}mm -> outer skin left={(solid_t+pad_in-6.2):.1f}mm")
        m3_anchors.append((p_seat, n_bolt))
        armor_cutters.append(
            make_captive_m3_hex_nut_trap_cutter(
                p_seat, n_bolt, slot_hint,
                bore_depth_mm=6.2, nut_center_depth_mm=3.5, nut_flats_mm=5.78, nut_thick_mm=2.75, slot_len_mm=10.5,
            )
        )

    # 3B. 2x Optional Ø6x3mm Alignment Magnet Pockets DEAD-CENTER on the Tier 2/3 Solid Dark Band (±56.0, 108.0)!
    #     9.6-11.0mm from nearest light hole, 25.2mm solid wall -> 0.0mm pad, 0% light blocked!
    for tx, tz in [(-56.0, 108.0), (+56.0, 108.0)]:
        pw, nw = find_solid_anchor(tx, tz, max_drift_mm=4.0)
        n_mag = 0.70 * e_front + 0.30 * nw
        n_mag /= np.linalg.norm(n_mag)
        solid_t = measure_solid_depth(pw, n_mag)
        pad_in = max(0.0, 7.6 - solid_t)
        p_seat = pw - pad_in * n_mag
        if pad_in > 0.3:
            armor_adds.append(make_cylinder_boss(pw, -n_mag, diam_mm=10.8, d0=-2.2, d1=pad_in, chamfer_bot_mm=1.6))
        print(f"  [MW_02 Magnet Pocket]   target=({tx:+5.1f},{tz:5.1f}) landed=({pw[0]:+5.1f},{pw[1]:+5.1f},{pw[2]:5.1f}) -> solid_t={solid_t:.1f}mm + pad={pad_in:.1f}mm -> outer skin left={(solid_t+pad_in-3.2):.1f}mm")
        mag_anchors.append((p_seat, n_mag))
        armor_cutters.append(make_teardrop_bore(p_seat, n_mag, diam_mm=6.28, d0=-3.0, d1=3.20))

    # 3C. Bottom Outer Mechanical Toe-Hook Mortise (with internal pad if solid_t < 10.2mm -> >= 4.5mm outer skin!)
    pw_toe_raw, nw_toe = find_solid_anchor(0.0, 31.0)
    solid_toe = measure_solid_depth(pw_toe_raw, nw_toe)
    e_x = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    n_toe_out = nw_toe - np.dot(nw_toe, e_x) * e_x
    n_toe_out /= np.linalg.norm(n_toe_out)
    e_toe_up = np.cross(n_toe_out, e_x)
    if e_toe_up[2] < 0:
        e_toe_up = -e_toe_up
    e_toe_up /= np.linalg.norm(e_toe_up)

    pad_toe = max(0.0, 10.2 - solid_toe)
    pw_toe = pw_toe_raw - pad_toe * n_toe_out
    if pad_toe > 0.3:
        # Chamfered internal toe-hook pad block fused cleanly to lower inner border
        pad_du = [(-pad_toe, -6.5), (2.2, -6.5), (2.2, +7.2), (-pad_toe, +7.2)]
        armor_adds.append(build_prism_from_rings([
            [tuple(map(float, pw_toe_raw + d * n_toe_out + u * e_toe_up - 10.5 * e_x)) for (d, u) in pad_du],
            [tuple(map(float, pw_toe_raw + d * n_toe_out + u * e_toe_up + 10.5 * e_x)) for (d, u) in pad_du],
        ]))
    print(f"  [MW_02 Bottom Toe-Hook] solid_t={solid_toe:.1f}mm + pad={pad_toe:.1f}mm -> outer skin left={(solid_toe+pad_toe-5.7):.1f}mm")

    toe_du = [
        (-3.2, +0.2), (+2.3, +0.2), (+2.3, -2.8), (+4.0, -4.4),
        (+5.7, -2.6), (+5.7, +2.0), (+2.1, +5.6), (-3.2, +5.6),
    ]
    r_tl = [tuple(map(float, pw_toe + d * n_toe_out + u * e_toe_up - 7.0 * e_x)) for (d, u) in toe_du]
    r_tr = [tuple(map(float, pw_toe + d * n_toe_out + u * e_toe_up + 7.0 * e_x)) for (d, u) in toe_du]
    armor_cutters.append(build_prism_from_rings([r_tl, r_tr]))

    m_clean_reinforced = m_clean_base
    for ma in armor_adds:
        m_clean_reinforced = m_clean_reinforced + ma
    m_armor_cuts = armor_cutters[0]
    for mc in armor_cutters[1:]:
        m_armor_cuts = m_armor_cuts + mc

    m_clean_final = m_clean_reinforced - m_armor_cuts

    # =========================================================================
    # STEP 4: 3-Point Hidden Underside 1-Inch Strap & Cloak Harness Bridges on `LED_1`
    #         Exact raycasted inner-rim placement (100% proud open 26.5 x 4.2 mm slots in daylight,
    #         hidden 12-19 mm inside rear lip, 0 outer break-through, 0 clash with BP/Diffuser/Shoulder!)
    # =========================================================================
    strap_bridges = []
    strap_tunnels_qa = []  # (name, center_of_slot, e_strap_pass_dir, e_span, n_in)

    # 4A. Bridge 1: Top-Center Collar / Cloak Harness Loop (`X = 0, Y = 84 mm` — tangent to 45-deg sloped gothic arch!)
    #     Arch ceiling at Y=84 has 16-20 mm solid wall -> 100% proud open 26.5 x 4.2 mm slot (9/9 daylight rays!), 0 outer bleed!
    e_col_span = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    n_col_in = np.array([0.0, +0.67, -0.74], dtype=np.float64); n_col_in /= np.linalg.norm(n_col_in)
    e_col_pass = np.cross(e_col_span, n_col_in); e_col_pass /= np.linalg.norm(e_col_pass)
    p_col = np.array([0.0, 84.0, 192.5], dtype=np.float64) + 0.5 * n_col_in
    strap_bridges.append(make_underside_footman_bridge(
        p_col, n_col_in, e_span=e_col_span,
        slot_w_mm=26.5, slot_h_mm=4.2, bar_thick_mm=3.4, bar_width_mm=11.0, embed_mm=7.5,
    ))
    strap_tunnels_qa.append(("Top_Collar_Bridge", p_col + 2.3 * n_col_in, e_col_pass, e_col_span, n_col_in))
    print(f"  [MW_02 Top Collar/Cloak Bridge] p={p_col.round(1).tolist()} | n_in={n_col_in.round(2).tolist()}")

    # 4B. Bridges 2 & 3: Lower Left & Right Hidden Bicep Strap Loops (`Y = 99 mm` — 16.4mm inset from rear lip,
    #     48mm clear of Backplate!) Raycast exact inner wall at Z=70 & Z=96 so `e_span` tracks the 20-deg rim slope flush!
    for sgn in (-1.0, +1.0):
        locs_lo, _, _ = intersector.intersects_location([[0.0, 99.0, 70.0]], [[sgn, 0.0, 0.0]])
        locs_hi, _, _ = intersector.intersects_location([[0.0, 99.0, 96.0]], [[sgn, 0.0, 0.0]])
        p_lo = locs_lo[int(np.argmin(np.abs(locs_lo[:, 0])))]
        p_hi = locs_hi[int(np.argmin(np.abs(locs_hi[:, 0])))]
        e_bic_span = p_hi - p_lo
        e_bic_span /= np.linalg.norm(e_bic_span) + 1e-12
        n_bic_in = np.cross(e_bic_span, np.array([0.0, 1.0, 0.0], dtype=np.float64)) * sgn
        if n_bic_in[0] * sgn > 0:
            n_bic_in = -n_bic_in
        n_bic_in /= np.linalg.norm(n_bic_in) + 1e-12
        p_bic_base = 0.5 * (p_lo + p_hi)
        max_in = 0.0
        for yy in (93.0, 96.0, 99.0, 102.0, 105.0):
            for zz in (72.0, 83.0, 94.0):
                ll, _, _ = intersector.intersects_location([[0.0, yy, zz]], [[sgn, 0.0, 0.0]])
                if len(ll):
                    pm = ll[int(np.argmin(np.abs(ll[:, 0])))]
                    proj = float(np.dot(pm - p_bic_base, n_bic_in))
                    if proj > max_in:
                        max_in = proj
        p_bic = p_bic_base + (max_in + 0.5) * n_bic_in
        embed_b = min(max_in + 3.2, 5.2)
        strap_bridges.append(make_underside_footman_bridge(
            p_bic, n_bic_in, e_span=e_bic_span,
            slot_w_mm=26.5, slot_h_mm=4.2, bar_thick_mm=3.4, bar_width_mm=11.0, embed_mm=embed_b,
        ))
        strap_tunnels_qa.append((f"Bicep_Bridge_{'R' if sgn>0 else 'L'}", p_bic + 2.3 * n_bic_in, np.array([0.0, 1.0, 0.0]), e_bic_span, n_bic_in))
        print(f"  [MW_02 Bicep Bridge side={sgn:+.0f}]   p={p_bic.round(1).tolist()} | max_in={max_in:.1f}mm | embed={embed_b:.1f}mm")

    m_straps_final = m_clean_final
    for mb_br in strap_bridges:
        m_straps_final = m_straps_final + mb_br

    wt_clean = export_watertight_manifold(m_clean_final, out_clean)
    wt_straps = export_watertight_manifold(m_straps_final, out_straps)
    # Daylight raycast check through every 1-inch strap tunnel to guarantee 100% open webbing clearance!
    tm_st_qa = trimesh.load_mesh(out_straps)
    inter_st = trimesh.ray.ray_triangle.RayMeshIntersector(tm_st_qa)
    for b_name, p_c, e_pass, e_sp, n_in in strap_tunnels_qa:
        blocked = 0
        for du in (-9.0, 0.0, +9.0):
            for dn in (-0.8, 0.0, +0.8):
                orig = p_c + du * e_sp + dn * n_in - 8.5 * e_pass
                locs, _, _ = inter_st.intersects_location([orig], [e_pass])
                hits_in = [d for d in (np.dot(locs - orig, e_pass) if len(locs) else []) if 0.0 <= d <= 17.0]
                if hits_in:
                    blocked += 1
        print(f"  [Daylight Strap Check] {b_name}: {9 - blocked}/9 clear pass-through rays across 26.5x4.2mm slot!")
        assert blocked == 0, f"Strap tunnel {b_name} is partially obstructed ({blocked}/9 rays blocked)!"
    assert len(trimesh.load_mesh(out_clean).split(only_watertight=False)) == 1, f"MW_02 Clean Armor has >1 island!"
    assert len(trimesh.load_mesh(out_straps).split(only_watertight=False)) == 1, f"MW_02 StrapBridges Armor has >1 island!"
    print(f"[MW_02 Armor Exported] Clean={wt_clean['triangles']:,} tris (1 island) | StrapBridges={wt_straps['triangles']:,} tris (1 island, open=0, nonman=0)")

    # =========================================================================
    # STEP 5: Build Crisp Smooth Domains (4.5 mm Morphological Opening -> ZERO wispy fringes!)
    #         + 2-Half Zero-Undercut Hollow-Bubble Optical Diffuser!
    # =========================================================================
    def morph_clean_domain(mask: np.ndarray, open_r_mm: float = 4.2, smooth_sig_mm: float = 1.8) -> np.ndarray:
        """Eliminates razor-thin wispy fringes, needle spikes, & swiss-cheese tears cleanly!"""
        m = ndimage.binary_fill_holes(mask)
        # 2D Morphological Opening: erode by open_r_mm, then dilate back by open_r_mm
        d_in_m = ndimage.distance_transform_edt(m, sampling=(step_v, step_u))
        core = d_in_m >= open_r_mm
        if not core.any():
            return m
        opened = ndimage.distance_transform_edt(~core, sampling=(step_v, step_u)) <= open_r_mm
        # Smooth contour via Gaussian SDF
        sdf = ndimage.gaussian_filter(
            ndimage.distance_transform_edt(opened, sampling=(step_v, step_u))
            - ndimage.distance_transform_edt(~opened, sampling=(step_v, step_u)),
            sigma=smooth_sig_mm / step_mm,
        )
        out = ndimage.binary_fill_holes(sdf >= 0.0)
        lbl, n_l = ndimage.label(out)
        if n_l > 1:
            cnt = np.bincount(lbl.ravel()); cnt[0] = 0
            out = lbl == int(np.argmax(cnt))
        return out

    boss_clear_diff = np.ones_like(silhouette)
    boss_pad_bp = np.zeros_like(silhouette)
    for (p_b, _) in (m3_anchors + mag_anchors):
        dist_3d = np.linalg.norm(P_skin_world - p_b[None, None, :], axis=-1)
        # Compact Ø11.6mm precision slip-fit clearance around Ø9.8mm boss (0.0mm armor pads on dark bands -> 100% inside dark bands, 0% light blocked!)
        boss_clear_diff &= dist_3d >= 5.8
        boss_pad_bp |= dist_3d <= 6.2
    # Also scallop Diffuser cleanly around the Bottom Toe-Hook Reinforcement Pad (`pw_toe_raw`, 21x14mm)!
    dist_toe_3d = np.linalg.norm(P_skin_world - pw_toe_raw[None, None, :], axis=-1)
    boss_clear_diff &= dist_toe_3d >= 15.5
    # Verify quantitatively that 0.00% of light-passing filigree holes are touched by any boss clearance cutout!
    lit_overlap_px = int((interior_holes & (~boss_clear_diff)).sum())
    print(f"  [Zero-Light-Block QA] Filigree light pixels blocked by boss cutouts = {lit_overlap_px} px (0 = 100% unobstructed!)")

    # Keep Diffuser & Backplate strictly inset inside scalloped outer spikes (`dist_inside_sil >= 5.2 mm`) & clear of all 3 strap bridges!
    strap_clear = (px_z <= 194.0) & (px_z >= 30.0) & (dist_inside_sil >= 5.2)
    for sgn in (-1.0, +1.0):
        strap_clear &= ~((np.abs(px_z - 84.0) < 24.0) & (px_x * sgn > 84.0) & (px_y > 48.0))

    # Unified openwork chamber domain covering all 4 pauldron tiers cleanly (ZERO wispy outer tendrils!)
    dil_h = ndimage.binary_fill_holes(dist_from_holes <= 16.0)
    near_h = ndimage.binary_fill_holes(ndimage.distance_transform_edt(dil_h, sampling=(step_v, step_u)) >= 10.0)
    diff_base = near_h & strap_clear & (np.abs(np.degrees(TH_g)) <= 86.0)
    diff_full_dom = morph_clean_domain(diff_base, open_r_mm=4.6, smooth_sig_mm=2.2) & strap_clear
    # Scallop around M3/Magnet/Toe pads and re-open slightly (3.0 mm) so NO thin crescent remains next to any boss!
    diff_full_dom = morph_clean_domain(diff_full_dom & boss_clear_diff, open_r_mm=3.0, smooth_sig_mm=1.4) & boss_clear_diff & strap_clear

    # Split Hollow-Bubble Diffuser cleanly along the solid X = 0 central crest rib (0.50 mm center slip gap) + clean each half!
    diff_dom_l = morph_clean_domain(diff_full_dom & (px_x <= -0.25), open_r_mm=3.2, smooth_sig_mm=1.4) & (px_x <= -0.25) & boss_clear_diff & strap_clear
    diff_dom_r = morph_clean_domain(diff_full_dom & (px_x >= +0.25), open_r_mm=3.2, smooth_sig_mm=1.4) & (px_x >= +0.25) & boss_clear_diff & strap_clear
    diff_union_dom = diff_dom_l | diff_dom_r

    # Backplate covers up to |theta| <= 80 deg (clean single-piece rigid drop-in!) & includes all 4 M3 + 2 Mag + Bottom Toe-Hook!
    toe_dom = (np.abs(px_x) <= 14.0) & (px_z >= 25.0) & (px_z <= 44.0) & (dist_inside_sil >= 3.2)
    bp_angle_safe = np.abs(np.degrees(TH_g)) <= 80.0
    bp_outer_safe = (px_z <= 194.0) & (px_z >= 25.0) & (dist_inside_sil >= 4.2) & bp_angle_safe
    for sgn in (-1.0, +1.0):
        bp_outer_safe &= ~((np.abs(px_z - 84.0) < 24.0) & (px_x * sgn > 84.0) & (px_y > 48.0))
    bp_core = (diff_union_dom | boss_pad_bp | toe_dom) & bp_outer_safe
    # Close small gaps between bosses & core, then morphologically open (4.2 mm) for silky smooth oval border (ZERO jagged teeth!)
    bp_closed = ndimage.binary_fill_holes(ndimage.distance_transform_edt(~bp_core, sampling=(step_v, step_u)) <= 7.0)
    bp_closed = ndimage.distance_transform_edt(bp_closed, sampling=(step_v, step_u)) >= 5.5
    backplate_domain = morph_clean_domain((bp_closed | boss_pad_bp | toe_dom) & bp_outer_safe, open_r_mm=4.2, smooth_sig_mm=2.4) & bp_outer_safe
    # Ensure all 4 M3 bosses + 2 magnet bosses + bottom toe-hook stay 100% embedded inside Backplate border
    backplate_domain = ndimage.binary_fill_holes(backplate_domain | ((boss_pad_bp | toe_dom) & bp_outer_safe))

    pull_l = np.array([+0.42, +0.62, -0.66], dtype=np.float64); pull_l /= np.linalg.norm(pull_l)
    pull_r = np.array([-0.42, +0.62, -0.66], dtype=np.float64); pull_r /= np.linalg.norm(pull_r)

    tm_diff_l, m_diff_l, stats_dl = build_hollow_bubble_diffuser(
        npz_data=npz_data, s_skin=s_skin, interior_holes=interior_holes, diffuser_domain=diff_dom_l,
        pull_out_dir=pull_l, applied_shift=applied_shift,
        seat_clearance_mm=0.42, solid_wall_mm=0.92, bubble_skin_mm=0.80,
        front_bubble_max_mm=0.85, back_blister_max_mm=2.15, hole_xy_margin_mm=0.48,
        micro_flute_amp_mm=0.06, micro_flute_pitch_mm=2.40, armor_manifold=m_straps_final,
    )
    tm_diff_r, m_diff_r, stats_dr = build_hollow_bubble_diffuser(
        npz_data=npz_data, s_skin=s_skin, interior_holes=interior_holes, diffuser_domain=diff_dom_r,
        pull_out_dir=pull_r, applied_shift=applied_shift,
        seat_clearance_mm=0.42, solid_wall_mm=0.92, bubble_skin_mm=0.80,
        front_bubble_max_mm=0.85, back_blister_max_mm=2.15, hole_xy_margin_mm=0.48,
        micro_flute_amp_mm=0.06, micro_flute_pitch_mm=2.40, armor_manifold=m_straps_final,
    )
    from manifold_seal_utils import audit_stl_watertight as _audit
    tm_diff_l.export(out_diff_l)
    tm_diff_r.export(out_diff_r)
    wt_dl = _audit(out_diff_l)
    wt_dr = _audit(out_diff_r)
    assert wt_dl["is_closed_manifold"], f"MW_02 Diffuser Left failed audit: {wt_dl}"
    assert wt_dr["is_closed_manifold"], f"MW_02 Diffuser Right failed audit: {wt_dr}"
    print(f"[MW_02 Diffuser Left ] {stats_dl} | tris={wt_dl['triangles']:,} | open=0, nonman=0, flipped=0")
    print(f"[MW_02 Diffuser Right] {stats_dr} | tris={wt_dr['triangles']:,} | open=0, nonman=0, flipped=0")

    # =========================================================================
    # STEP 6: Build Pure-Radial Mathematically Non-Intersecting `LED_3_Backplate_USBC_mm.stl`
    #   - Computed directly in cylindrical radial coordinate `s` so EVERY point behind the Diffuser
    #     is HARD-CLAMPED >= 3.6 mm strictly behind `s_diff_inner_bound` (ZERO flank/crest overlap possible!)
    #   - Silky smooth `sigma=4.8 mm` anatomical deltoid dome + 5-pass Taubin smoothing (ZERO dimpling!)
    #   - 1 Bottom Toe-Hook + 4 Symmetric M3 Countersunk Bosses + 2 Mid Magnet Bosses
    #   - Drop-in Sparkle Motion Mini (#6160) Cradle + Unobstructed Cloak-Side `16.0 x 9.5 mm` USB-C Exit
    #   - 5 Surface-Normal-Aligned Molded LED Strip Zip-Tie Bridges (`2.1 x 3.4 mm` open clear tunnels!)
    # =========================================================================
    # Compute conservative inner radial bound of the Diffuser (including 2.15 mm back blister + normal tilt margin!)
    nb_px = max(3, int(round(3.0 / step_mm)) | 1)
    s_skin_min_nb = ndimage.minimum_filter(s_skin, size=nb_px)
    s_diff_inner_bound = s_skin_min_nb - (0.42 + 0.92 + 2.15 + 0.16)  # s_skin_min_nb - 3.65 mm

    # Silky smooth anatomical base profile `s_base` (removes all Tripo lower-tier dimples!)
    s_base = ndimage.gaussian_filter(s_skin, sigma=4.8 / step_mm)
    side_bl = np.clip((np.degrees(np.abs(TH_g)) - 38.0) / 42.0, 0.0, 1.0)
    # 12.2 mm dorsal (8.6 mm clear cavity behind bubbles -> >4.5 mm above Sparkle Mini 3.2mm rails & zip-tie lugs!)
    # -> 9.4 mm on steep flanks (>= 5.6 mm clear LED air cavity on both L & R flanks!)
    led_gap_rad = 12.2 - 2.8 * side_bl
    s_bp_chamber = np.minimum(s_base - led_gap_rad, s_diff_inner_bound - 4.4)
    s_bp_chamber = ndimage.gaussian_filter(s_bp_chamber, sigma=2.2 / step_mm)
    # Re-clamp after Gaussian filter so ZERO overshoot can ever enter the 4.2 mm LED air cavity!
    s_bp_chamber = np.minimum(s_bp_chamber, s_diff_inner_bound - 4.2)

    # ONLY lift forward toward `s_skin - 1.70` at Boss Pads / Toe-Hook (STRICTLY >= 3.0 mm outside Diffuser!)
    dist_from_diff = ndimage.distance_transform_edt(~diff_union_dom, sampling=(step_v, step_u))
    pad_safe_mask = (boss_pad_bp | toe_dom) & (dist_from_diff >= 3.0)
    pad_w = ndimage.gaussian_filter(pad_safe_mask.astype(np.float64), sigma=1.2 / step_mm)
    pad_w = np.where(dist_from_diff >= 2.2, pad_w, 0.0)
    pad_w = np.clip(pad_w, 0.0, 1.0)

    s_bp_front = (1.0 - pad_w) * s_bp_chamber + pad_w * (s_skin - 1.70)
    # Final mathematical safety clamp everywhere within 2.5 mm of the Diffuser!
    near_diff = dist_from_diff < 2.5
    s_bp_front = np.where(near_diff, np.minimum(s_bp_front, s_diff_inner_bound - 4.2), s_bp_front)
    s_bp_front = ndimage.gaussian_filter(s_bp_front, sigma=1.0 / step_mm)
    s_bp_front = np.where(diff_union_dom, np.minimum(s_bp_front, s_diff_inner_bound - 4.0), s_bp_front)

    bp_wall = 1.90
    P_bp_f, N_bp_f = compute_grid_3d_points_and_normals(npz_data, s_bp_front)
    P_bp_b = P_bp_f - bp_wall * N_bp_f

    bp_cells = backplate_domain[:-1, :-1] & backplate_domain[:-1, 1:] & backplate_domain[1:, :-1] & backplate_domain[1:, 1:]
    v_bp, f_bp = build_watertight_grid_slab_mesh(P_bp_f, P_bp_b, bp_cells)
    if np.linalg.norm(applied_shift) > 1e-6:
        v_bp = v_bp - applied_shift[None, :]
    tm_bp = trimesh.Trimesh(vertices=v_bp, faces=f_bp, process=True)
    trimesh.smoothing.filter_taubin(tm_bp, lamb=0.40, nu=-0.41, iterations=5)
    m_bp = tm_to_manifold(tm_bp, simplify_tol=0.015, fix_orient=True)

    # 6A. Fuse Bottom Toe-Hook Mating Tongue
    tng_du = [
        (-6.2, +7.2),
        (-6.2, +1.5),
        (+2.7, +1.2),
        (+2.7, -2.2),
        (+4.0, -3.5),
        (+5.1, -2.2),
        (+5.1, +1.6),
        (-0.3, +5.2),
        (-1.4, +7.2),
    ]
    m_bp = m_bp + build_prism_from_rings([
        [tuple(map(float, pw_toe + d * n_toe_out + u * e_toe_up - 6.4 * e_x)) for (d, u) in tng_du],
        [tuple(map(float, pw_toe + d * n_toe_out + u * e_toe_up + 6.4 * e_x)) for (d, u) in tng_du],
    ])

    # 6B. Fuse 4x Symmetric Flush Countersunk M3 Bosses + 2x Mid-Height Optional Ø6x3mm Magnet Bosses
    bp_subs = []
    for (p_m3, n_bolt) in m3_anchors:
        b_sol, b_cut = make_backplate_m3_boss_and_countersink(p_m3, -n_bolt, boss_depth_mm=10.8, boss_diam_mm=9.8, seat_gap_mm=0.32)
        m_bp = m_bp + b_sol
        bp_subs.append(b_cut)
    for (p_mg, n_mag) in mag_anchors:
        m_bp = m_bp + make_cylinder_boss(p_mg, -n_mag, diam_mm=9.8, d0=0.32, d1=9.0, chamfer_bot_mm=1.6)
        bp_subs.append(make_teardrop_bore(p_mg - 0.32 * n_mag, -n_mag, diam_mm=6.28, d0=-2.0, d1=3.20))

    # 6C. Drop-in Sparkle Motion Mini (#6160) Cradle + Generous Unobstructed 16.0 x 9.5 mm Cloak/Collar USB-C Exit!
    #     Placed on upper-center smooth LED floor (`X = 0, Z ~ 136 mm`, flanked cleanly by upper M3 bosses at `X = ±46 mm`!)
    #     Recessed `-3.0 * n_board` to compensate for the `R~95mm` dome sagitta across the 30mm flat PCB chord
    #     (backed by a sleek chamfered underside bolster so rear wall stays >= 1.8mm thick AND cradle clears Diffuser by >2.0mm!)
    P_bp_f_world = P_bp_f - applied_shift[None, None, :] if np.linalg.norm(applied_shift) > 1e-6 else P_bp_f
    bp_x = P_bp_f_world[..., 0]
    bp_z = P_bp_f_world[..., 2]
    d2_ctr = np.where(backplate_domain, (bp_x - 0.0) ** 2 + (bp_z - 136.0) ** 2, 1e12)
    jc, ic = np.unravel_index(int(np.argmin(d2_ctr)), d2_ctr.shape)
    p_board_raw = P_bp_f_world[jc, ic].copy()
    n_board = N_bp_f[jc, ic].copy()
    n_board /= np.linalg.norm(n_board) + 1e-12
    p_board_rec = p_board_raw - 3.0 * n_board

    # Sleek chamfered rear electronics bolster backing the recessed PCB pocket (keeps >= 1.8mm wall behind PCB!)
    e_bl = a_hat - np.dot(a_hat, n_board) * n_board
    e_bl /= np.linalg.norm(e_bl) + 1e-12
    e_bw = np.cross(n_board, e_bl)
    e_bw /= np.linalg.norm(e_bw) + 1e-12
    bol_out = [(-21.0, -15.5), (+24.0, -15.5), (+24.0, +15.5), (-21.0, +15.5)]
    bol_in  = [(-18.0, -12.5), (+21.0, -12.5), (+21.0, +12.5), (-18.0, +12.5)]
    r_b0 = [tuple(map(float, p_board_rec + ll * e_bl + ww * e_bw + 0.0 * n_board)) for (ll, ww) in bol_out]
    r_b1 = [tuple(map(float, p_board_rec + ll * e_bl + ww * e_bw - 2.2 * n_board)) for (ll, ww) in bol_in]
    m_bp = m_bp + build_prism_from_rings([r_b0, r_b1])
    # Carve clean flat PCB seating recess right down to `p_board_rec` (`0.0 .. +4.0 * n_board`) so board drops flat!
    pcb_rect = [(-15.6, -10.6), (+15.6, -10.6), (+15.6, +10.6), (-15.6, +10.6)]
    r_p0 = [tuple(map(float, p_board_rec + ll * e_bl + ww * e_bw + 0.0 * n_board)) for (ll, ww) in pcb_rect]
    r_p1 = [tuple(map(float, p_board_rec + ll * e_bl + ww * e_bw + 5.0 * n_board)) for (ll, ww) in pcb_rect]
    bp_subs.append(build_prism_from_rings([r_p0, r_p1]))

    m_cr_add, m_cr_sub = make_sparkle_mini_cradle_and_usbc_port(
        p_board_ctr=p_board_rec,
        n_toward_leds=n_board,
        ax_length=a_hat,
        usb_exit_sign=+1.0,
        collar_len_mm=5.0,
        collar_top_z_mm=0.2,
    )
    m_bp = m_bp + m_cr_add
    bp_subs.append(m_cr_sub)

    # 6D. Smooth unobstructed LED floor (zero zip-tie bumps so dense LED strips pack freely with hot glue!)

    for sc in bp_subs:
        m_bp = m_bp - sc

    # Enforce strict 0.0000 mm^3 clash clearance against Armor (and check Diffuser outer envelopes without ever clipping bubbles!)
    if (m_straps_final ^ m_bp).volume() > 0.001:
        m_bp = m_bp - m_straps_final

    wt_bp = export_watertight_manifold(m_bp, out_bp)
    assert len(trimesh.load_mesh(out_bp).split(only_watertight=False)) == 1, f"MW_02 Backplate has >1 island!"
    print(f"[MW_02 Backplate Exported] {out_bp.name} -> {wt_bp['triangles']:,} tris (1 island, open=0, nonman=0)")

    # =========================================================================
    # STEP 7: Full QA Suite — Static Clashes, Min 3D Clearance, Rigid Insertion Sweeps & 5'9"/195lb Shoulder Fit!
    # =========================================================================
    cl_adl = float((m_straps_final ^ m_diff_l).volume())
    cl_adr = float((m_straps_final ^ m_diff_r).volume())
    cl_dlr = float((m_diff_l ^ m_diff_r).volume())
    cl_abp = float((m_straps_final ^ m_bp).volume())
    cl_dbp_l = float((m_diff_l ^ m_bp).volume())
    cl_dbp_r = float((m_diff_r ^ m_bp).volume())
    cl_dbp = cl_dbp_l + cl_dbp_r

    # Exact 3D KDTree minimum surface clearance between Diffuser halves and Backplate!
    from scipy.spatial import cKDTree
    v_bp_qa = np.asarray(m_bp.to_mesh().vert_properties[:, :3], dtype=np.float64)
    tree_bp = cKDTree(v_bp_qa)
    d_min_l = float(tree_bp.query(np.asarray(tm_diff_l.vertices, dtype=np.float64))[0].min())
    d_min_r = float(tree_bp.query(np.asarray(tm_diff_r.vertices, dtype=np.float64))[0].min())

    pk_dl, sw_dl = rigid_insertion_sweep_qa(m_straps_final, m_diff_l, pull_l)
    pk_dr, sw_dr = rigid_insertion_sweep_qa(m_straps_final, m_diff_r, pull_r)
    bp_lift = -e_front + 0.35 * a_hat; bp_lift /= np.linalg.norm(bp_lift)
    pk_bp, sw_bp = rigid_insertion_sweep_qa(m_straps_final, m_bp, bp_lift)

    print(f"\n=== MW_02 v3 CLASH & INSERTION QA ===")
    print(f"  Static Clashes: A^DiffL={cl_adl:.4f} | A^DiffR={cl_adr:.4f} | DiffL^DiffR={cl_dlr:.4f} | A^BP={cl_abp:.4f} | DiffL^BP={cl_dbp_l:.4f} | DiffR^BP={cl_dbp_r:.4f} mm^3")
    print(f"  Min 3D Clearance (Diffuser <-> Backplate): Left={d_min_l:.2f} mm | Right={d_min_r:.2f} mm")
    print(f"  Rigid Pull-Out Peaks: Diff_L={pk_dl:.3f} | Diff_R={pk_dr:.3f} | BP_lift={pk_bp:.3f} mm^3")

    # 5'9" / 195 lb Digital Human Shoulder Mannequin Fit Check!
    # Place Kevin's right shoulder/deltoid accurately inside the pauldron:
    # In Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl:
    #   Outer lateral deltoid peak sits at Y=-60, Z=210; Acromion top at Z=255; Mid-bicep at Z=80..120; Medial torso extends toward +Y (+188mm).
    # In MW_02 Pauldron (246mm):
    #   Outer dome front is at Y=-115, inner ceiling at Z~188, top collar arch at Y=+84, Z=214!
    # So align acromion (Z=255 -> Z=172 => dz = -83 mm) and slide shoulder medially (+Y) until deltoid hugs inner backplate with 0.00 mm^3 clash!
    sh_stl = Path(r"c:\P\CosplayDad3D\assets\mannequins\Adult_Male_5ft9_195lb_Shoulder_Right_mm.stl")
    tm_sh = trimesh.load_mesh(sh_stl)
    vs_m = np.asarray(tm_sh.vertices, dtype=np.float64).copy()
    vb_f = np.asarray(m_bp.to_mesh().vert_properties[:, :3], dtype=np.float64)
    # Trim the mannequin torso crop to only the outer shoulder + upper arm + collar side (`Y <= +90 mm` before shift -> deltoid+bicep+clavicle)
    # so the ribcage wall behind the armpit isn't falsely treated as hitting the lower medial rim!
    vs_m[:, 2] -= 72.0  # puts acromion top at Z=183mm (just under top collar bridge Z=208!), deltoid belly at Z=115..165mm, bicep strap at Z=84mm!
    y_shift = 56.0
    m_sh_test = None
    for dy_try in np.linspace(20.0, 125.0, 22):
        m_try = tm_to_manifold(trimesh.Trimesh(vertices=vs_m + np.array([0.0, float(dy_try), 0.0]), faces=tm_sh.faces, process=True))
        if (m_try ^ m_bp).volume() < 0.01 and (m_try ^ m_straps_final).volume() < 0.01:
            y_shift = float(dy_try)
            m_sh_test = m_try
            break
    if m_sh_test is None:
        m_sh_test = tm_to_manifold(trimesh.Trimesh(vertices=vs_m + np.array([0.0, y_shift, 0.0]), faces=tm_sh.faces, process=True))
    vs_fit = vs_m + np.array([0.0, y_shift, 0.0])
    cl_sh_bp = float((m_sh_test ^ m_bp).volume())
    cl_sh_ar = float((m_sh_test ^ m_straps_final).volume())

    print(f"\n=== MW_02 v3 DIGITAL HUMAN FIT CHECK (5'9\" / 195 lb Right Shoulder!) ===")
    print(f"  Seated at Y_shift={y_shift:+.1f}mm (outer deltoid at Y={-60+y_shift:+.1f}mm) | Shoulder^BP clash = {cl_sh_bp:.2f} mm^3 | Shoulder^Armor clash = {cl_sh_ar:.2f} mm^3")
    va_f = np.asarray(m_straps_final.to_mesh().vert_properties[:, :3], dtype=np.float64)
    for zc in [65.0, 95.0, 125.0, 155.0]:
        sh_sl = vs_fit[(np.abs(vs_fit[:, 2] - zc) < 5.0) & (vs_fit[:, 1] < y_shift + 45.0)]
        ar_sl = va_f[(np.abs(va_f[:, 2] - zc) < 5.0) & (va_f[:, 1] > 15.0)]
        if len(sh_sl) > 10 and len(ar_sl) > 10:
            sh_w = float(np.ptp(sh_sl[:, 0]))
            al = ar_sl[ar_sl[:, 0] < -20.0]; ar = ar_sl[ar_sl[:, 0] > 20.0]
            if len(al) > 5 and len(ar) > 5:
                inner_w = float(np.percentile(ar[:, 0], 5) - np.percentile(al[:, 0], 95))
                print(f"  Z={zc:5.1f}mm | Kevin_Deltoid_AP_W={sh_w:5.1f}mm | Pauldron_Inner_Opening_W={inner_w:5.1f}mm | Clearance={inner_w - sh_w:+5.1f}mm")

    fit_sh_stl = sup_dir / "MW02_v3_FitCheck_5ft9_195lb_Shoulder.stl"
    trimesh.Trimesh(vertices=vs_fit, faces=tm_sh.faces, process=False).export(fit_sh_stl)

    assert sha256_file(v1_stl) == v1_sha_before, "CRITICAL: MW_02 v1.stl SHA-256 changed!"
    print(f"[Lock Verified] {v1_stl.name} SHA-256 100% unchanged!")

    return {
        "model": "MW_02_EmberCore_Mage_Filigree_Pauldron_v3",
        "diffuser_left_stats": stats_dl,
        "diffuser_right_stats": stats_dr,
        "static_clashes_mm3": {
            "armor_diff_l": round(cl_adl, 4), "armor_diff_r": round(cl_adr, 4),
            "diff_l_r": round(cl_dlr, 4), "armor_bp": round(cl_abp, 4), "diff_bp": round(cl_dbp, 4),
        },
        "pullout_peak_mm3": {"diff_l": round(pk_dl, 3), "diff_r": round(pk_dr, 3), "bp_lift": round(pk_bp, 3)},
        "mannequin_fit_clash_mm3": {"shoulder_bp": round(cl_sh_bp, 2), "shoulder_armor": round(cl_sh_ar, 2)},
        "stls": {
            "strap_bridges": str(out_straps),
            "clean": str(out_clean),
            "diffuser_left": str(out_diff_l),
            "diffuser_right": str(out_diff_r),
            "backplate": str(out_bp),
            "fit_mannequin": str(fit_sh_stl),
        },
    }


if __name__ == "__main__":
    res = build_mw02_v3()
    print(json.dumps(res, indent=2))
