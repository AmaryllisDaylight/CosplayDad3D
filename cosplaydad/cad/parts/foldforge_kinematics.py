"""
FoldForge Hidden-Interior PIP Hinge, Drop-Lock v2 & Kinematic Verification SDK
(`cosplaydad.cad.parts.foldforge_kinematics`)
==============================================================================
Graduated permanent kinematics toolkit for @CosplayDad3D foldable tournament terrain:
  - `build_hidden_interior_pip_hinge`: Captive print-in-place hidden-interior hinges
    (`>= 1.48 mm` knuckle wall, `<= 39 deg` upward self-supporting cones, `0.48-0.50 mm`
    PLA Tough+ clearance, `Z=0` elephant's-foot chamfer).
  - `build_drop_lock_v2_boss` & `build_drop_lock_v2_socket_cutter`: Full-height drafted
    (`16-20 deg`) gravity drop-in balcony locks with `0.48 mm` clearance + `Z=0` lead-in.
  - `build_finger_lift_cove_cutter`: Support-free `<= 40 deg` underside lift cove.
  - `verify_multi_part_sweep` & `verify_vertical_extraction_sweep`: Exact 3D boolean
    clash verification (`0.000000 mm^3` required across 10 fold angles + 25 lift heights).
  - `pack_single_plate_256`: Deterministic 2D bed bin-packer for Bambu Lab P2S/X1C.
  - `ensure_shield_upright`: Upright `>= 20 mm` `COSPLAY / DAD 3D` Armorer's Shield.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_union, loft_rings_manifold
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    embed_underside_foundry_shield,
    ensure_ccw,
    extrude_xz_profile,
)


def clip_halfplane_2d(
    m: mf.Manifold,
    px: float,
    py: float,
    nx: float,
    ny: float,
    z_lo: float = -4.0,
    z_hi: float = 190.0,
    span: float = 450.0,
) -> mf.Manifold:
    """Keep the half-space `(x - px)*nx + (y - py)*ny >= 0`."""
    L = math.hypot(nx, ny)
    if L < 1e-9 or m.is_empty():
        return m
    nx, ny = nx / L, ny / L
    tx, ty = -ny, nx
    p0 = (px - tx * span, py - ty * span)
    p1 = (px + tx * span, py + ty * span)
    p2 = (p1[0] + nx * span, p1[1] + ny * span)
    p3 = (p0[0] + nx * span, p0[1] + ny * span)
    hs = mf.Manifold.extrude(mf.CrossSection([ensure_ccw([p0, p1, p2, p3])]), z_hi - z_lo).translate([0.0, 0.0, z_lo])
    return m ^ hs


def rotate_around_z(m: mf.Manifold, cx: float, cy: float, angle_deg: float) -> mf.Manifold:
    if abs(angle_deg) <= 1e-7 or m.is_empty():
        return m
    return m.translate([-cx, -cy, 0.0]).rotate([0.0, 0.0, angle_deg]).translate([cx, cy, 0.0])


def compute_hinge_knuckle_wall_mm(
    r_shaft_mm: float,
    flute_depth_mm: float,
    r_pin_base_mm: float,
    r_pin_tip_mm: float,
    cone_h_mm: float,
    radial_clear_mm: float,
) -> Tuple[float, float, float]:
    """Return `(min_knuckle_wall_mm, r_sock_base_mm, cone_angle_deg)` for strict `>= 1.45 mm` QA."""
    slope_k = (float(r_pin_base_mm) - float(r_pin_tip_mm)) / max(0.5, float(cone_h_mm))
    cone_deg = math.degrees(math.atan(slope_k))
    dr_sock = float(radial_clear_mm) * math.sqrt(1.0 + slope_k * slope_k)
    r_sock_base = float(r_pin_base_mm) + dr_sock
    min_wall = (float(r_shaft_mm) - float(flute_depth_mm)) - r_sock_base
    return round(min_wall, 3), round(r_sock_base, 3), round(cone_deg, 1)


def build_hidden_interior_pip_hinge(
    hx: float,
    hy: float,
    *,
    total_h_mm: float,
    n_knuckles: int = 7,
    r_shaft_mm: float = 4.95,
    r_band_mm: float = 5.32,
    r_pin_base_mm: float = 2.65,
    r_pin_tip_mm: float = 0.55,
    cone_h_mm: float = 3.00,
    radial_clear_mm: float = 0.50,
    axial_clear_mm: float = 0.48,
    even_arm_angle_deg: float = 0.0,
    even_arm_len_mm: float = 13.0,
    even_arm_half_w_mm: float = 3.8,
    even_clip_planes: Sequence[Tuple[float, float, float, float]] = (),
    odd_arm_angle_deg: float = 90.0,
    odd_arm_len_mm: float = 13.0,
    odd_arm_half_w_mm: float = 3.8,
    odd_clip_planes: Sequence[Tuple[float, float, float, float]] = (),
    style: str = "gothic",
    top_cap: bool = True,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """Build captive PLA-Tough+ hidden-interior PIP hinge returning `(even_knuckles, odd_knuckles)`."""
    kh = float(total_h_mm) / float(n_knuckles)
    slope_k = (float(r_pin_base_mm) - float(r_pin_tip_mm)) / max(0.5, float(cone_h_mm))
    dr_sock = float(radial_clear_mm) * math.sqrt(1.0 + slope_k * slope_k)
    r_sb = float(r_pin_base_mm) + dr_sock
    h_sock_apex = r_sb / slope_k

    even_parts: List[mf.Manifold] = []
    odd_parts: List[mf.Manifold] = []

    def _make_barrel(zb: float, zt: float, is_upper: bool, is_z0: bool) -> mf.Manifold:
        h = zt - zb
        segs = 16 if style == "gothic" else 28
        cyl = mf.Manifold.cylinder(h, r_shaft_mm, r_shaft_mm, segs).translate([0.0, 0.0, zb])
        parts = [cyl]
        if h >= 6.5 and r_band_mm > r_shaft_mm + 0.08:
            mz = 0.5 * (zb + zt)
            ch_h = (r_band_mm - r_shaft_mm) * 1.25
            b_segs = 8 if style == "gothic" else 28
            rot_b = 22.5 if style == "gothic" else 0.0
            bh = 1.40 if style == "gothic" else 1.80
            parts.append(mf.Manifold.cylinder(ch_h, r_shaft_mm - 0.08, r_band_mm, b_segs).rotate([0, 0, rot_b]).translate([0.0, 0.0, mz - 0.5 * bh - ch_h]))
            parts.append(mf.Manifold.cylinder(bh, r_band_mm, r_band_mm, b_segs).rotate([0, 0, rot_b]).translate([0.0, 0.0, mz - 0.5 * bh]))
            parts.append(mf.Manifold.cylinder(ch_h * 0.85, r_band_mm, r_shaft_mm - 0.08, b_segs).rotate([0, 0, rot_b]).translate([0.0, 0.0, mz + 0.5 * bh]))
        res = batch_union(parts)

        if is_upper:
            bv = 0.85
            clip = batch_union([
                mf.Manifold.cylinder(bv + 0.05, r_shaft_mm - 0.78, r_band_mm + 0.4, 28).translate([0.0, 0.0, zb]),
                mf.Manifold.cylinder(h - bv + 0.5, r_band_mm + 0.6, r_band_mm + 0.6, 28).translate([0.0, 0.0, zb + bv]),
            ])
            res = res ^ clip
        elif is_z0:
            ef = 0.45
            clip = batch_union([
                mf.Manifold.cylinder(ef + 0.04, r_shaft_mm - 0.42, r_band_mm + 0.4, 28).translate([0.0, 0.0, zb]),
                mf.Manifold.cylinder(h - ef + 0.5, r_band_mm + 0.6, r_band_mm + 0.6, 28).translate([0.0, 0.0, zb + ef]),
            ])
            res = res ^ clip
        return res.translate([hx, hy, 0.0])

    def _make_arm(ang_deg: float, arm_len: float, hw: float, planes: Sequence[Tuple[float, float, float, float]], zb: float, zt: float, is_upper: bool) -> mf.Manifold:
        arm_z0 = zb + (0.70 if is_upper else 0.0)
        arm_z1 = zt - (0.18 if zt < total_h_mm - 0.1 else 0.0)
        raw = box_xyz(0.0, arm_len, -hw, hw, arm_z0, arm_z1)
        if is_upper:
            xz_bv = [(r_shaft_mm * 0.55, arm_z0), (arm_len, zb), (arm_len, arm_z0 + 0.5), (r_shaft_mm * 0.55, arm_z0 + 0.5)]
            raw = batch_union([raw, extrude_xz_profile(xz_bv, -hw, hw)])
        arm_w = raw.rotate([0.0, 0.0, ang_deg]).translate([hx, hy, 0.0])
        arm_outer = arm_w - mf.Manifold.cylinder(zt - zb + 4.0, r_shaft_mm - 0.40, r_shaft_mm - 0.40, 28).translate([hx, hy, zb - 2.0])
        for px, py, nx, ny in planes:
            arm_outer = clip_halfplane_2d(arm_outer, px, py, nx, ny, z_lo=zb - 2.0, z_hi=zt + 2.0)
        return arm_outer

    for k in range(n_knuckles):
        zb = 0.0 if k == 0 else k * kh
        zt = (k + 1) * kh - (axial_clear_mm if k < n_knuckles - 1 else 0.0)
        barrel = _make_barrel(zb, zt, is_upper=(k > 0), is_z0=(k == 0))
        if k < n_knuckles - 1:
            pin_base = mf.Manifold.cylinder(0.85, r_pin_base_mm, r_pin_base_mm, 28).translate([hx, hy, zt - 0.85])
            pin_cone = mf.Manifold.cylinder(cone_h_mm, r_pin_base_mm, r_pin_tip_mm, 28).translate([hx, hy, zt - 0.05])
            barrel = batch_union([barrel, pin_base, pin_cone])

        if k % 2 == 0:
            arm = _make_arm(even_arm_angle_deg, even_arm_len_mm, even_arm_half_w_mm, even_clip_planes, zb, zt, is_upper=(k > 0))
        else:
            arm = _make_arm(odd_arm_angle_deg, odd_arm_len_mm, odd_arm_half_w_mm, odd_clip_planes, zb, zt, is_upper=(k > 0))
        kn = batch_union([barrel, arm])

        if k > 0:
            sock = mf.Manifold.cylinder(h_sock_apex + 0.35, r_sb + 0.25 * slope_k, 0.02, 28).translate([hx, hy, zb - 0.25])
            kn = kn - sock

        if k % 2 == 0:
            even_parts.append(kn)
        else:
            odd_parts.append(kn)

    if top_cap:
        cap = mf.Manifold.cylinder(1.4, r_shaft_mm, max(1.5, r_shaft_mm - 1.3), 24).translate([hx, hy, total_h_mm - 0.15])
        if (n_knuckles - 1) % 2 == 0:
            even_parts.append(cap)
        else:
            odd_parts.append(cap)

    return batch_union(even_parts), batch_union(odd_parts)


def build_drop_lock_v2_boss(
    *,
    base_len_mm: float = 9.0,
    base_wid_mm: float = 3.4,
    top_len_mm: float = 6.8,
    top_wid_mm: float = 1.6,
    height_mm: float = 3.1,
    embed_mm: float = 0.75,
) -> mf.Manifold:
    """Full-height drafted (`16-20 deg`) Drop-Lock v2 gravity boss."""
    bl, bw = base_len_mm * 0.5, base_wid_mm * 0.5
    tl, tw = top_len_mm * 0.5, top_wid_mm * 0.5
    r_emb = np.asarray([[-bl, -bw, -embed_mm], [bl, -bw, -embed_mm], [bl, bw, -embed_mm], [-bl, bw, -embed_mm]], dtype=np.float64)
    r_base = np.asarray([[-bl, -bw, 0.0], [bl, -bw, 0.0], [bl, bw, 0.0], [-bl, bw, 0.0]], dtype=np.float64)
    r_top = np.asarray([[-tl, -tw, height_mm], [tl, -tw, height_mm], [tl, tw, height_mm], [-tl, tw, height_mm]], dtype=np.float64)
    return loft_rings_manifold([r_emb, r_base, r_top], cap_start=True, cap_end=True)


def build_drop_lock_v2_socket_cutter(
    *,
    base_len_mm: float = 9.0,
    base_wid_mm: float = 3.4,
    top_len_mm: float = 6.8,
    top_wid_mm: float = 1.6,
    height_mm: float = 3.1,
    clearance_mm: float = 0.48,
    lead_in_mm: float = 1.00,
    extra_top_mm: float = 0.55,
) -> mf.Manifold:
    """Matching full-height drafted Drop-Lock v2 socket cutter with anti-elephant's-foot bevel."""
    c = float(clearance_mm)
    bl, bw = base_len_mm * 0.5 + c, base_wid_mm * 0.5 + c
    tl, tw = top_len_mm * 0.5 + c, top_wid_mm * 0.5 + c
    fl = float(lead_in_mm)
    z_top = float(height_mm) + float(extra_top_mm)
    slope_l = (bl - tl) / max(0.5, float(height_mm))
    slope_w = (bw - tw) / max(0.5, float(height_mm))
    apl = max(0.8, tl - slope_l * float(extra_top_mm))
    apw = max(0.6, tw - slope_w * float(extra_top_mm))
    z_peak = z_top + apw * 1.15

    r_sub = np.asarray([[-(bl + fl), -(bw + fl), -0.45], [bl + fl, -(bw + fl), -0.45], [bl + fl, bw + fl, -0.45], [-(bl + fl), bw + fl, -0.45]], dtype=np.float64)
    r_z0 = np.asarray([[-(bl + fl), -(bw + fl), 0.02], [bl + fl, -(bw + fl), 0.02], [bl + fl, bw + fl, 0.02], [-(bl + fl), bw + fl, 0.02]], dtype=np.float64)
    r_fl = np.asarray([[-bl, -bw, fl], [bl, -bw, fl], [bl, bw, fl], [-bl, bw, fl]], dtype=np.float64)
    r_t = np.asarray([[-apl, -apw, z_top], [apl, -apw, z_top], [apl, apw, z_top], [-apl, apw, z_top]], dtype=np.float64)
    r_pk = np.asarray([[-max(0.4, apl - 0.5), -0.15, z_peak], [max(0.4, apl - 0.5), -0.15, z_peak], [max(0.4, apl - 0.5), 0.15, z_peak], [-max(0.4, apl - 0.5), 0.15, z_peak]], dtype=np.float64)
    return loft_rings_manifold([r_sub, r_z0, r_fl, r_t, r_pk], cap_start=True, cap_end=True)


def build_finger_lift_cove_cutter(
    width_mm: float = 24.0,
    depth_y_mm: float = 4.6,
    height_z_mm: float = 3.6,
) -> mf.Manifold:
    """Disguised `~40 deg` support-free underside finger-lift cove."""
    hw = width_mm * 0.5
    r_out = np.asarray([[-hw, 0.8, -0.4], [hw, 0.8, -0.4], [hw, 0.8, height_z_mm], [-hw, 0.8, height_z_mm]], dtype=np.float64)
    r_in = np.asarray([[-hw * 0.78, -depth_y_mm, -0.4], [hw * 0.78, -depth_y_mm, -0.4], [hw * 0.78, -depth_y_mm, 0.15], [-hw * 0.78, -depth_y_mm, 0.15]], dtype=np.float64)
    return loft_rings_manifold([r_in, r_out], cap_start=True, cap_end=True)


def verify_multi_part_sweep(
    parts_fn: Callable[[float], List[mf.Manifold]],
    angles_deg: Sequence[float],
    label_prefix: str = "deg",
) -> Tuple[float, Dict[str, float]]:
    """Compute exact 3D boolean intersection volumes across ALL pairs at EVERY angle."""
    sweep_clash: Dict[str, float] = {}
    max_clash = 0.0
    for ang in angles_deg:
        plist = parts_fn(float(ang))
        tot = 0.0
        for i in range(len(plist)):
            for j in range(i + 1, len(plist)):
                inter = plist[i] ^ plist[j]
                if not inter.is_empty():
                    tot += abs(float(inter.volume()))
        key = f"{int(round(ang))}{label_prefix}"
        sweep_clash[key] = round(tot, 6)
        max_clash = max(max_clash, tot)
    return round(max_clash, 6), sweep_clash


def verify_vertical_extraction_sweep(
    balcony_seated: mf.Manifold,
    walls_deployed: mf.Manifold,
    *,
    max_dz_mm: float = 160.0,
) -> Tuple[bool, float, Dict[str, float]]:
    """Verify `0.000000 mm^3` intersection lifting a drop-in balcony straight up `+Z`."""
    dzs = [0.0, 0.25, 0.50, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0, 20.0, 40.0, 75.0, 115.0, float(max_dz_mm)]
    clash_map: Dict[str, float] = {}
    max_clash = 0.0
    for dz in dzs:
        b_up = balcony_seated.translate([0.0, 0.0, float(dz)]) if dz > 1e-6 else balcony_seated
        inter = b_up ^ walls_deployed
        vol = 0.0 if inter.is_empty() else abs(float(inter.volume()))
        clash_map[f"dz={dz:g}mm"] = round(vol, 6)
        max_clash = max(max_clash, vol)
    return bool(max_clash == 0.0), round(max_clash, 6), clash_map


def pack_single_plate_256(
    part_dims: Sequence[Tuple[str, float, float, float]],
    bed_min: float = 6.0,
    bed_max: float = 250.0,
    gap: float = 5.0,
) -> Dict[str, Any]:
    """Deterministic 2D shelf bin-packer allowing 0/90 deg Z rotations per part."""
    ordered = sorted(part_dims, key=lambda r: max(r[1], r[2]), reverse=True)
    placed: List[Tuple[str, float, float, float, float, float]] = []
    ok = True
    for name, dx0, dy0, dz0 in ordered:
        if dz0 > (bed_max - bed_min):
            ok = False
            break
        found = False
        for rot_deg, (dx, dy) in ((0.0, (dx0, dy0)), (90.0, (dy0, dx0))):
            cand_ys = sorted({bed_min} | {oy + ody * 0.5 + gap for _, _, ody, _, oy, _ in placed})
            for y0 in cand_ys:
                cy = y0 + dy * 0.5
                if cy + dy * 0.5 > bed_max:
                    continue
                cand_xs = sorted({bed_min} | {ox + odx * 0.5 + gap for _, odx, _, ox, _, _ in placed})
                for x0 in cand_xs:
                    cx = x0 + dx * 0.5
                    if cx + dx * 0.5 > bed_max:
                        continue
                    overlap = any(
                        abs(cx - ox) < 0.5 * (dx + odx) + gap - 0.1 and abs(cy - oy) < 0.5 * (dy + ody) + gap - 0.1
                        for _, odx, ody, ox, oy, _ in placed
                    )
                    if not overlap:
                        placed.append((name, dx, dy, cx, cy, rot_deg))
                        found = True
                        break
                if found:
                    break
            if found:
                break
        if not found:
            ok = False
            break

    layout = []
    if ok and placed:
        min_x = min(cx - dx * 0.5 for _, dx, _, cx, _, _ in placed)
        max_x = max(cx + dx * 0.5 for _, dx, _, cx, _, _ in placed)
        min_y = min(cy - dy * 0.5 for _, dy, _, _, cy, _ in placed)
        max_y = max(cy + dy * 0.5 for _, dy, _, _, cy, _ in placed)
        sx = 0.5 * (bed_min + bed_max) - 0.5 * (min_x + max_x)
        sy = 0.5 * (bed_min + bed_max) - 0.5 * (min_y + max_y)
        for n, dx, dy, cx, cy, rot in placed:
            layout.append({"name": n, "dx": round(dx, 2), "dy": round(dy, 2), "cx": round(cx + sx, 2), "cy": round(cy + sy, 2), "rot_z": rot})
    return {"fits_plate": ok, "bed_span_mm": round(bed_max - bed_min, 1), "part_count": len(part_dims), "layout": layout}


def ensure_shield_upright(
    m: mf.Manifold,
    cx: float,
    cy: float,
    shield_width_mm: float = 24.0,
    depth_mm: float = 0.88,
) -> mf.Manifold:
    """Embed upright `COSPLAY / DAD 3D` Armorer's Shield on flat Z=0 PEI underside."""
    m_rot = m.translate([-cx, -cy, 0.0]).rotate([0.0, 0.0, 180.0]).translate([cx, cy, 0.0])
    m_rot = embed_underside_foundry_shield(m_rot, cx=cx, cy=cy, shield_width_mm=shield_width_mm, depth_mm=depth_mm)
    return m_rot.translate([-cx, -cy, 0.0]).rotate([0.0, 0.0, 180.0]).translate([cx, cy, 0.0])


__all__ = [
    "build_drop_lock_v2_boss",
    "build_drop_lock_v2_socket_cutter",
    "build_finger_lift_cove_cutter",
    "build_hidden_interior_pip_hinge",
    "clip_halfplane_2d",
    "compute_hinge_knuckle_wall_mm",
    "ensure_shield_upright",
    "pack_single_plate_256",
    "rotate_around_z",
    "verify_multi_part_sweep",
    "verify_vertical_extraction_sweep",
]
