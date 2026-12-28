#!/usr/bin/env python3
"""
Cycle 5B FoldForge v2 — Shared BattleForge v5 Sculpt, Snap-In Shutter & Kinematic Toolkit
=========================================================================================
100% isolated inside `labs/active/grimdark_foldforge_v2/`.
Does NOT modify `terrain_forge.py`, `battle_sculpt.py`, `terrain_promote.py`, or MW_500-MW_503.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold
from cosplaydad.cad.parts.battle_sculpt import (
    AutocannonBurstSpec,
    BattleSculptConfig,
    CrackSpec,
    MissingStoneSpec,
    ShellCraterSpec,
    apply_macro_battle_damage,
    apply_zbrush_battle_sculpt,
)
from cosplaydad.cad.parts.terrain_forge import (
    box_xyz,
    chamfered_z_prism,
    clamp_z0_flat,
    embed_underside_foundry_shield,
    ensure_ccw,
    extrude_xz_profile,
    extrude_yz_profile,
    keep_main_island,
    slice_above_z,
)
from cosplaydad.cad.parts.terrain_primitives import beveled_y_plate, support_free_hex_bolt


@dataclass
class SnapShutterSpec:
    """
    Defines one removable print-flat armored shutter AND its exact seated transform
    inside a ground-floor window bay or firing embrasure!
    """

    name: str
    style: str                  # "gothic_lancet" | "rect_industrial" | "rect_urban" | "flak_slit"
    plug_width_mm: float        # Clear opening width (shutter plug = width - 2 * clearance)
    plug_height_mm: float       # Clear opening height (straight wall / arch apex height)
    plug_depth_mm: float        # Thickness inserted into window recess (>= 3.2 mm for rigidity)
    flange_pad_mm: float = 1.6  # Subtle armored perimeter flange seating flush against stop rim
    flange_thick_mm: float = 1.3
    clearance_mm: float = 0.42  # PLA Tough+ 245 C slip-fit clearance per side (0.000 mm^3 CAD clash!)
    spring_z_deg: float = 0.0   # Optional Gothic lancet spring-fraction (0..1)
    n_slats: int = 4
    seed: int = 1


def _lancet_2d_pts(half_w: float, spring_h: float, apex_h: float, n_arc: int = 12) -> List[Tuple[float, float]]:
    """2D XY pointed Gothic lancet silhouette (bottom at Y=0, centered X=0, apex at Y=apex_h)."""
    t0 = math.radians(10.0)
    t1 = math.radians(38.0)
    R = float(half_w) / max(1e-5, math.cos(t0) - math.cos(t1))
    xc_off = R * math.cos(t1)
    zc_abs = float(spring_h) - R * math.sin(t0)
    nat_rise = R * (math.sin(t1) - math.sin(t0))
    z_scale = max(1.0, (float(apex_h) - float(spring_h)) / max(1.0, nat_rise))

    def _pt(side: float, u: float) -> Tuple[float, float]:
        th = t0 + (t1 - t0) * float(u)
        x = side * max(0.0, -xc_off + R * math.cos(th))
        y = float(spring_h) + ((zc_abs + R * math.sin(th)) - float(spring_h)) * z_scale
        return (float(x), float(y))

    pts: List[Tuple[float, float]] = [(-half_w, 0.0), (+half_w, 0.0), _pt(+1.0, 0.0)]
    for i in range(1, n_arc):
        pts.append(_pt(+1.0, i / float(n_arc)))
    pts.append(_pt(+1.0, 1.0))
    for i in range(n_arc - 1, 0, -1):
        pts.append(_pt(-1.0, i / float(n_arc)))
    pts.append(_pt(-1.0, 0.0))
    return ensure_ccw(pts)


def build_armored_snap_shutter(spec: SnapShutterSpec) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Build one removable **Print-Flat Snap-In Ground-Floor Armored Storm Shutter**:
      - Returns `(flat_bed_manifold, local_upright_manifold)` where:
        * `flat_bed_manifold` rests dead-flat on `Z = 0` PEI (armored slats & rivets facing UP,
          `ov52 = 0.0%`, `islands = 1`, zero supports!), centered in XY around `(0, 0)`.
        * `local_upright_manifold` sits upright in local wall coordinates:
          width along `X` (centered at `0`), height along `Z` (`0 .. H`), plug extends along
          `+Y` (`0 .. plug_depth`), proud armored faceplate faces `-Y` (`-flange_thick .. 0`).
      - Features:
        * Compliant side friction-flex kerf slots on both flanks so PLA presses in with a crisp
          tactile grip and pops right back out without snapping!
        * Crisp horizontal beveled storm slats, vertical stiffening bar, perimeter hex bolts,
          and a subtle central finger pull-tab notch for tool-free removal between skirmish rounds!
    """
    clr = float(spec.clearance_mm)
    pw = max(6.0, float(spec.plug_width_mm) - 2.0 * clr)
    ph = max(2.4, float(spec.plug_height_mm) - 2.0 * clr)
    pd = max(2.8, float(spec.plug_depth_mm))
    ft = max(1.0, float(spec.flange_thick_mm))
    fp = max(0.0, float(spec.flange_pad_mm))

    is_lancet = spec.style == "gothic_lancet"
    if is_lancet:
        spr_h = ph * max(0.45, min(0.70, spec.spring_z_deg if spec.spring_z_deg > 0.1 else 0.56))
        plug_poly = _lancet_2d_pts(pw * 0.5, spr_h, ph, n_arc=12)
        face_poly = _lancet_2d_pts(pw * 0.5 + fp, spr_h + fp * 0.25, ph + fp * 0.95, n_arc=12) if fp > 0.1 else plug_poly
        plug_2d_h = ph
        face_2d_h = ph + (fp * 0.95 if fp > 0.1 else 0.0)
    else:
        ch = min(0.9, pw * 0.08, ph * 0.22)
        def _rpoly(w: float, h: float, c: float, y0: float = 0.0) -> List[Tuple[float, float]]:
            hw = w * 0.5
            return ensure_ccw([
                (-hw + c, y0), (hw - c, y0), (hw, y0 + c), (hw, y0 + h - c),
                (hw - c, y0 + h), (-hw + c, y0 + h), (-hw, y0 + h - c), (-hw, y0 + c),
            ])
        plug_poly = _rpoly(pw, ph, ch, y0=0.0)
        face_poly = _rpoly(pw + 2.0 * fp, ph + 2.0 * fp, ch + fp * 0.35, y0=-fp) if fp > 0.1 else plug_poly
        plug_2d_h = ph
        face_2d_h = ph + (2.0 * fp if fp > 0.1 else 0.0)

    # Build in PRINT-FLAT coordinates: Z=0 is dead-flat rear plug face; Z=pd is plug/faceplate junction;
    # Z=pd+ft is outer armored faceplate top (all slats & hex bolts point straight +Z -> 0.0% overhang!)
    plug_m = mf.Manifold.extrude(mf.CrossSection([plug_poly]), pd)
    if fp > 0.1:
        # Crisp 45-deg stepped flange chamfer (no overhanging flat lip when printing flat? Wait:
        # when printing flat, Z=0 is the smaller plug and Z=pd steps outward by fp! To keep 0% overhang
        # when printing flat, flip print orientation so FACEPLATE sits FLAT on Z=0? NO — slats/bolts on top
        # OR print plug-UP with flat face DOWN? Actually: armored plate AT Z=0..ft+pd with slats recessed
        # cleanly, OR plug-stepped beveled upward at 40 deg!).
        # Let's place the WIDER faceplate at Z=0..ft (dead-flat back on PEI!) and the slightly NARROWER
        # plug rising UPWARD from Z=ft..ft+pd! Then slats/bolts are on the plug TOP (+Z) OR recessed cleanly
        # into the plug face AND visible from both exterior & interior!
        # Wait: for closed bay visibility from EXTERIOR, outer face should be detailed! So put the
        # outer slats & hex bolts cleanly ON TOP (+Z) and taper the plug base smoothly from face_poly
        # downward to plug_poly over a 1.0 mm 45-deg bevel? No, plug inserts INWARD toward wall core,
        # so printing FACEPLATE DOWN? Wait: we want exterior slats visible! Best solution:
        # `plug_m` = full thickness `pd` sitting on Z=0 with a crisp `0.6 mm` chamfered top lip (NO outward lip > 0.6 mm),
        # i.e. FLUSH-INSERT plug shutter (fp=0 on plug edge, OR slight 0.6 mm 45-deg bevel lip on TOP)!
        # Let's make the bottom `Z=0` dead-flat `plug_poly` and cap the top with a crisp `1.2 mm` armor
        # faceplate that tapers outward `min(fp, 0.9 mm)` over `1.1 mm` Z (`39 deg` -> 0.0% overhang!)!
        eff_fp = min(fp, 0.95)
        if is_lancet:
            f_top_poly = _lancet_2d_pts(pw * 0.5 + eff_fp, spr_h + eff_fp * 0.25, ph + eff_fp * 0.95, n_arc=12)
        else:
            f_top_poly = ensure_ccw([
                (-(pw * 0.5 + eff_fp) + ch, -eff_fp),
                ((pw * 0.5 + eff_fp) - ch, -eff_fp),
                (pw * 0.5 + eff_fp, -eff_fp + ch),
                (pw * 0.5 + eff_fp, ph + eff_fp - ch),
                ((pw * 0.5 + eff_fp) - ch, ph + eff_fp),
                (-(pw * 0.5 + eff_fp) + ch, ph + eff_fp),
                (-(pw * 0.5 + eff_fp), ph + eff_fp - ch),
                (-(pw * 0.5 + eff_fp), -eff_fp + ch),
            ])
        # Build beveled collar rising at ~39 deg from plug_poly (at Z=pd-1.2) -> f_top_poly (at Z=pd) -> +ft
        cs_diff = mf.Manifold.extrude(mf.CrossSection([f_top_poly]), ft).translate([0.0, 0.0, pd])
        cs_bot = mf.Manifold.extrude(mf.CrossSection([plug_poly]), 0.15).translate([0.0, 0.0, pd - 1.25])
        # Simple 4-step 39 deg flared collar (zero overhang, watertight, works for any concave/pointed polygon!)
        flares = [plug_m, cs_diff]
        for st_i in range(1, 4):
            u = st_i / 4.0
            off = eff_fp * u
            fl_s = mf.CrossSection([plug_poly]).offset(off)
            flares.append(mf.Manifold.extrude(fl_s, 0.42).translate([0.0, 0.0, pd - 1.20 + st_i * 0.30]))
        body = batch_union(flares)
    else:
        body = plug_m

    z_top = pd + (ft if fp > 0.1 else 0.0)
    adds: List[mf.Manifold] = []
    groove_cuts: List[mf.Manifold] = []
    thru_cuts: List[mf.Manifold] = []

    # Armored storm-shutter / boarded Z-brace relief details strictly facing +Z on top of flat shutter!
    is_zbrace = (spec.style == "urban_zbrace")
    if is_zbrace and ph >= 14.0 and pw >= 12.0:
        # Authentic shattered-city timber boarding: horizontal planks + top/bottom ledgers + bold diagonal Z-brace + nail bolts!
        n_pl = max(4, int(spec.n_slats))
        step_p = ph / float(n_pl)
        for p_i in range(1, n_pl):
            groove_cuts.append(extrude_yz_profile([(-0.46, 0.50), (0.0, -0.62), (0.46, 0.50)], -pw * 0.5 - 0.5, pw * 0.5 + 0.5).translate([0.0, p_i * step_p, z_top]))
        # Top & bottom heavy crossbars
        bar_w = pw * 0.84
        bar_h = max(3.2, ph * 0.11)
        y_bot_b = max(3.0, ph * 0.15)
        y_top_b = min(ph - 3.0, ph * 0.85)
        adds.append(chamfered_z_prism(bar_w, bar_h, 1.55, ch_xy=0.35, ch_top=0.35).translate([0.0, y_bot_b, z_top - 0.65]))
        adds.append(chamfered_z_prism(bar_w, bar_h, 1.55, ch_xy=0.35, ch_top=0.35).translate([0.0, y_top_b, z_top - 0.65]))
        # Bold diagonal Z-brace timber running cleanly from bottom-left crossbar to top-right crossbar!
        dy_z = y_top_b - y_bot_b
        dx_z = bar_w * 0.72
        diag_len = math.hypot(dx_z, dy_z)
        ang_z = math.degrees(math.atan2(dx_z, dy_z))
        adds.append(
            chamfered_z_prism(max(2.9, bar_h * 0.88), diag_len, 1.52, ch_xy=0.30, ch_top=0.32)
            .rotate([0.0, 0.0, -ang_z])
            .translate([0.0, 0.5 * (y_bot_b + y_top_b), z_top - 0.65])
        )
        # Subtle opposing half-brace tick marks / hex nail bolts at corners & center
        for by_n in (y_bot_b, y_top_b):
            for bx_n in (-bar_w * 0.34, 0.0, bar_w * 0.34):
                adds.append(support_free_hex_bolt(r_base=0.78, proud_mm=0.45, axis="+Z", anchor_mm=0.90).translate([bx_n, by_n, z_top + 0.85]))
    else:
        # 1. Beveled horizontal armor louver slats (carved into base FIRST so ZERO tunnel overhang on vertical ribs!)
        y_lo = 1.4 if ph > 10.0 else 0.8
        y_hi = ph - (2.6 if is_lancet else (1.4 if ph > 10.0 else 0.8))
        if spec.n_slats > 0 and (y_hi - y_lo) >= 2.2:
            step = (y_hi - y_lo) / float(spec.n_slats)
            for s_i in range(spec.n_slats):
                yc = y_lo + (s_i + 0.5) * step
                sl_w = pw * (0.76 if not is_lancet else max(0.32, 0.82 * (1.0 - max(0.0, (yc - ph * 0.52) / (ph * 0.55)))))
                if sl_w < 3.5:
                    continue
                v_bar = extrude_yz_profile([(-0.48, 0.50), (0.0, -0.58), (0.48, 0.50)], -sl_w * 0.5, sl_w * 0.5)
                groove_cuts.append(v_bar.translate([0.0, yc - step * 0.32, z_top]))
                sl_h = max(1.0, step * 0.58)
                adds.append(chamfered_z_prism(sl_w, sl_h, 1.28, ch_xy=0.25, ch_top=0.30).translate([0.0, yc + 0.12, z_top - 0.68]))

        # 2. Central vertical armored spine rib (for taller shutters) + locking crossbar
        if ph >= 14.0 and pw >= 12.0:
            adds.append(chamfered_z_prism(2.8, ph * 0.76, 1.48, ch_xy=0.4, ch_top=0.35).translate([0.0, ph * 0.42, z_top - 0.65]))
            adds.append(chamfered_z_prism(pw * 0.74, 3.0, 1.58, ch_xy=0.45, ch_top=0.38).translate([0.0, ph * 0.36, z_top - 0.65]))
            for bx in (-pw * 0.28, 0.0, pw * 0.28):
                adds.append(support_free_hex_bolt(r_base=0.88, proud_mm=0.48, axis="+Z", anchor_mm=0.95).translate([bx, ph * 0.36, z_top + 0.85]))
        elif pw >= 18.0:
            for sx in (-pw * 0.28, 0.0, +pw * 0.28):
                adds.append(chamfered_z_prism(2.6, ph * 0.78, 1.38, ch_xy=0.35, ch_top=0.30).translate([sx, ph * 0.50, z_top - 0.65]))
            for bx in (-pw * 0.38, +pw * 0.38):
                adds.append(support_free_hex_bolt(r_base=0.72, proud_mm=0.42, axis="+Z", anchor_mm=0.85).translate([bx, ph * 0.50, z_top - 0.05]))

    # 3. Subtle recessed fingernail pull-tab pocket on bottom center lip (open top -> 0.00% overhang!)
    if pw >= 10.0 and ph >= 4.0:
        pull_w = min(6.2, pw * 0.34)
        pull_h = min(2.2, ph * 0.26)
        thru_cuts.append(box_xyz(-pull_w * 0.5, pull_w * 0.5, -0.8, pull_h, z_top - 0.70, z_top + 2.5))

    # 4. Compliant PLA side friction-flex kerf slots (OPEN through full Z -> 0.00% overhang!)
    if ph >= 12.0 and pw >= 14.0:
        slot_h = min(14.0, ph * 0.42)
        slot_y0 = 2.6
        for sx in (-1.0, +1.0):
            kx = sx * (pw * 0.5 - 1.55)
            thru_cuts.append(box_xyz(kx - 0.45, kx + 0.45, slot_y0, slot_y0 + slot_h, -0.5, z_top + 2.5))

    # Carve V-grooves into base FIRST, then union slats/ribs/bolts, then cut open-top pull/flex slots!
    top_clip_poly = f_top_poly if fp > 0.1 else plug_poly
    relief_clip = mf.Manifold.extrude(mf.CrossSection([top_clip_poly]), z_top + 4.0).translate([0.0, 0.0, -0.5])
    body_g = batch_diff(body, groove_cuts) if groove_cuts else body
    flat_m = batch_union([body_g, batch_union(adds) ^ relief_clip]) if adds else body_g
    flat_m = batch_diff(flat_m, thru_cuts) if thru_cuts else flat_m
    flat_m = keep_main_island(clamp_z0_flat(flat_m))

    # Center flat print-bed copy cleanly in XY around (0, 0)
    fbb = flat_m.bounding_box()
    cx_f = 0.5 * (fbb[0] + fbb[3])
    cy_f = 0.5 * (fbb[1] + fbb[4])
    flat_centered = clamp_z0_flat(flat_m.translate([-cx_f, -cy_f, 0.0]))

    # Build upright local copy: X = width (centered 0), Z = height (0..ph),
    # Y = 0 is faceplate/plug junction, +Y = plug depth inward (0..pd), -Y = proud armor top face!
    # Map flat (x, y, z) -> rotate X by +90 deg: (x, -z, y), then translate +Y by pd!
    upright_m = flat_m.rotate([90.0, 0.0, 0.0]).translate([0.0, pd, 0.0])
    return flat_centered, upright_m


def verify_vertical_extraction_sweep(
    balcony_seated: mf.Manifold,
    walls_deployed: mf.Manifold,
    *,
    max_dz_mm: float = 160.0,
    n_steps: int = 25,
) -> Tuple[bool, float, Dict[str, float]]:
    """
    MANDATORY ANTI-DEADLOCK C-SPACE GATE:
    Continuously translate `balcony_seated` straight upward `+Z` from `dz = 0.0 -> max_dz_mm`
    and verify `0.000000 mm^3` boolean intersection clash at EVERY SINGLE STEP (zero Burr Trap!).
    Also includes fine `0.25..4.0 mm` low-lift samples to catch tiny `0.5 mm` ceiling lips!
    """
    fine_dzs = [0.0, 0.25, 0.50, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0, 10.0, 14.0, 20.0, 30.0, 45.0, 65.0, 90.0, 115.0, 140.0, float(max_dz_mm)]
    if n_steps > len(fine_dzs):
        extra = list(np.linspace(0.0, float(max_dz_mm), int(n_steps)))
        dzs = sorted({round(float(x), 3) for x in fine_dzs + extra})
    else:
        dzs = fine_dzs

    clash_map: Dict[str, float] = {}
    max_clash = 0.0
    for dz in dzs:
        b_up = balcony_seated.translate([0.0, 0.0, float(dz)]) if dz > 1e-6 else balcony_seated
        inter = b_up ^ walls_deployed
        vol = 0.0 if inter.is_empty() else abs(float(inter.volume()))
        clash_map[f"dz={dz:g}mm"] = round(vol, 6)
        max_clash = max(max_clash, vol)
    return bool(max_clash == 0.0), round(max_clash, 6), clash_map


def build_drop_lock_v2_boss(
    *,
    base_len_mm: float = 9.0,
    base_wid_mm: float = 3.4,
    top_len_mm: float = 6.8,
    top_wid_mm: float = 1.6,
    height_mm: float = 3.1,
    embed_mm: float = 0.75,
) -> mf.Manifold:
    """
    DROP-LOCK v2 (Bambu PLA Tough+ 245 C Safe!):
    Stout FULL-HEIGHT DRAFTED (~16-20 deg continuous taper on all 4 walls!) gravity boss
    rising from `z = -embed_mm` -> `z = +height_mm`. Zero straight-walled vertical jamming!
    """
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
    """
    DROP-LOCK v2 Matching Full-Height Drafted Socket Cutter (`z = 0` bottom PEI opening):
      - `0.48 mm` per-side XY clearance for 245 C PLA Tough+
      - `1.00 mm x 45 deg` PEI bottom lead-in bevel (anti-elephant's-foot)
      - `+extra_top_mm` blind apex clearance above boss tip (`<= 42 deg` roof peak!)
    """
    c = float(clearance_mm)
    bl, bw = base_len_mm * 0.5 + c, base_wid_mm * 0.5 + c
    tl, tw = top_len_mm * 0.5 + c, top_wid_mm * 0.5 + c
    fl = float(lead_in_mm)
    z_top = float(height_mm) + float(extra_top_mm)
    # Extrapolate slope slightly for extra top headroom
    slope_l = (bl - tl) / max(0.5, float(height_mm))
    slope_w = (bw - tw) / max(0.5, float(height_mm))
    apl = max(0.8, tl - slope_l * float(extra_top_mm))
    apw = max(0.6, tw - slope_w * float(extra_top_mm))
    z_peak = z_top + apw * 1.15  # <= 41 deg self-supporting gabled roof!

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
    """
    Disguised `~40 deg` support-free underside finger-lift cove centered on a balcony's front rim
    (`+Y` faces outward into room, `z=0` is deck bottom, `height_z_mm <= 0.50 * deck_thick`).
    Lets users lift the deck straight up `+Z` evenly with two fingertips!
    """
    hw = width_mm * 0.5
    # YZ cross-section slopes cleanly upward-outward (`dy = depth_y`, `dz = height_z` -> ~38-42 deg!)
    # When deck is flipped flat on Z=0 PEI, roof is a crisp ~38 deg ramp -> 0.0% overhang!
    r_out = np.asarray([[-hw, 0.8, -0.4], [hw, 0.8, -0.4], [hw, 0.8, height_z_mm], [-hw, 0.8, height_z_mm]], dtype=np.float64)
    r_in = np.asarray([[-hw * 0.78, -depth_y_mm, -0.4], [hw * 0.78, -depth_y_mm, -0.4], [hw * 0.78, -depth_y_mm, 0.15], [-hw * 0.78, -depth_y_mm, 0.15]], dtype=np.float64)
    return loft_rings_manifold([r_in, r_out], cap_start=True, cap_end=True)


def compute_hinge_knuckle_wall_mm(
    r_shaft_mm: float,
    flute_depth_mm: float,
    r_pin_base_mm: float,
    r_pin_tip_mm: float,
    cone_h_mm: float,
    radial_clear_mm: float,
) -> Tuple[float, float, float]:
    """Return `(min_knuckle_wall_mm, r_sock_base_mm, cone_angle_deg)` for strict `>= 1.45 mm` QA!"""
    slope_k = (float(r_pin_base_mm) - float(r_pin_tip_mm)) / max(0.5, float(cone_h_mm))
    cone_deg = math.degrees(math.atan(slope_k))
    dr_sock = float(radial_clear_mm) * math.sqrt(1.0 + slope_k * slope_k)
    r_sock_base = float(r_pin_base_mm) + dr_sock
    min_wall = (float(r_shaft_mm) - float(flute_depth_mm)) - r_sock_base
    return round(min_wall, 3), round(r_sock_base, 3), round(cone_deg, 1)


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


def pack_single_plate_256(
    part_dims: Sequence[Tuple[str, float, float, float]],
    bed_min: float = 6.0,
    bed_max: float = 250.0,
    gap: float = 4.5,
) -> Dict[str, Any]:
    """
    Deterministic 2D shelf bin-packer allowing 0/90 deg Z rotations per part,
    centered cleanly around `(128, 128)` inside `[bed_min..bed_max]`.
    """
    ordered = sorted(part_dims, key=lambda r: max(r[1], r[2]), reverse=True)
    placed: List[Tuple[str, float, float, float, float, float]] = []  # name, dx, dy, cx, cy, rot_deg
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


def run_battleforge_panel(
    panel_m: mf.Manifold,
    *,
    preset: str,
    craters: Sequence[ShellCraterSpec] = (),
    bursts: Sequence[AutocannonBurstSpec] = (),
    missing_stones: Sequence[MissingStoneSpec] = (),
    breach_cuts: Sequence[mf.Manifold] = (),
    rubble_adds: Sequence[mf.Manifold] = (),
    explicit_cracks: Sequence[CrackSpec] = (),
    exclude_cylinders: Sequence[Tuple[float, float, float]] = (),
    exclude_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    protect_z_planes: Sequence[float] = (),
    y_ext_limit: Optional[float] = None,
    y_int_limit: Optional[float] = None,
    x_ext_limit: Optional[float] = None,
    x_int_limit: Optional[float] = None,
    edge_chip_depth_mm: float = 2.15,
    edge_chip_cell_mm: float = 11.2,
    surface_relief_mm: float = 0.16,
    exposed_brick_strength: float = 0.35,
    sculpt_edge_mm: float = 0.96,
    max_pre_sculpt_tris: int = 580_000,
    target_tris: int = 160_000,
    intensity: float = 1.0,
    z_bed_protect_mm: float = 1.6,
    top_face_damp: float = 0.90,
    seed: int = 5101,
) -> Tuple[mf.Manifold, Dict[str, Any]]:
    """Canonical BattleForge v5 wrapper preserving strict PIP hinge / balcony / shutter exclusions."""
    scarred, auto_cracks = apply_macro_battle_damage(
        panel_m,
        craters=craters,
        bursts=bursts,
        missing_stones=missing_stones,
        breach_cuts=breach_cuts,
        rubble_adds=rubble_adds,
    )
    all_cracks = list(explicit_cracks) + list(auto_cracks)

    bcfg = BattleSculptConfig(
        preset=preset,
        intensity=intensity,
        sculpt_edge_mm=sculpt_edge_mm,
        max_pre_sculpt_tris=max_pre_sculpt_tris,
        target_output_tris=target_tris,
        edge_chip_depth_mm=edge_chip_depth_mm,
        edge_chip_cell_mm=edge_chip_cell_mm,
        edge_band_hops=4,
        surface_relief_mm=surface_relief_mm,
        voronoi_cell_mm=13.5,
        micro_cell_mm=6.6,
        exposed_brick_strength=exposed_brick_strength,
        z_bed_protect_mm=z_bed_protect_mm,
        protect_z_planes=tuple(protect_z_planes),
        z_plane_half_band_mm=1.2,
        overhang_nz_cutoff=-0.20,
        top_face_damp=top_face_damp,
        exclude_cylinders=tuple(exclude_cylinders),
        exclude_boxes=tuple(exclude_boxes),
        exclude_fade_mm=2.0,
        y_ext_limit=y_ext_limit,
        y_int_limit=y_int_limit,
        x_ext_limit=x_ext_limit,
        x_int_limit=x_int_limit,
        use_openvdb_dynamesh=False,
        seed=seed,
    )
    out, tel = apply_zbrush_battle_sculpt(scarred, bcfg, cracks=all_cracks, craters=craters)
    return out, tel


def clip_halfplane_2d(
    m: mf.Manifold,
    px: float,
    py: float,
    nx: float,
    ny: float,
    z_lo: float = -4.0,
    z_hi: float = 180.0,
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


def build_hidden_interior_pip_hinge(
    hx: float,
    hy: float,
    *,
    total_h_mm: float,
    n_knuckles: int = 7,
    r_shaft_mm: float = 4.95,
    r_band_mm: float = 5.25,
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
    style: str = "industrial",
    top_cap: bool = True,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Universal PLA Tough+ Hidden Interior Captive PIP Hinge Builder:
      - Returns `(even_knuckles_manifold, odd_knuckles_manifold)` with `>= 1.48 mm` knuckle wall,
        `<= 39 deg` upward-cone self-supporting pins, `Z=0` elephant's-foot chamfer on k=0,
        and 45-deg underside-relieved bridge arms strictly clipped to each body's halfplanes!
      - Keeps hinge cylinder tucked cleanly on the INTERIOR of walls so exterior corners stay
        100% seamless stone/brick/ferrocrete!
    """
    kh = float(total_h_mm) / float(n_knuckles)
    slope_k = (float(r_pin_base_mm) - float(r_pin_tip_mm)) / max(0.5, float(cone_h_mm))
    dr_sock = float(radial_clear_mm) * math.sqrt(1.0 + slope_k * slope_k)
    r_sb = float(r_pin_base_mm) + dr_sock
    h_sock_apex = r_sb / slope_k

    even_parts: List[mf.Manifold] = []
    odd_parts: List[mf.Manifold] = []

    def _make_barrel(zb: float, zt: float, is_upper: bool, is_z0: bool) -> mf.Manifold:
        h = zt - zb
        if style == "gothic":
            segs = 16
            cyl = mf.Manifold.cylinder(h, r_shaft_mm, r_shaft_mm, segs).translate([0.0, 0.0, zb])
            parts = [cyl]
            if h >= 6.5 and r_band_mm > r_shaft_mm + 0.08:
                mz = 0.5 * (zb + zt)
                ch_h = (r_band_mm - r_shaft_mm) * 1.25
                parts.append(mf.Manifold.cylinder(ch_h, r_shaft_mm - 0.08, r_band_mm, 8).rotate([0, 0, 22.5]).translate([0.0, 0.0, mz - 0.70 - ch_h]))
                parts.append(mf.Manifold.cylinder(1.40, r_band_mm, r_band_mm, 8).rotate([0, 0, 22.5]).translate([0.0, 0.0, mz - 0.70]))
                parts.append(mf.Manifold.cylinder(ch_h * 0.85, r_band_mm, r_shaft_mm - 0.08, 8).rotate([0, 0, 22.5]).translate([0.0, 0.0, mz + 0.70]))
            res = batch_union(parts)
        else:
            cyl = mf.Manifold.cylinder(h, r_shaft_mm, r_shaft_mm, 28).translate([0.0, 0.0, zb])
            parts = [cyl]
            if h >= 6.5 and r_band_mm > r_shaft_mm + 0.08:
                mz = 0.5 * (zb + zt)
                ch_h = (r_band_mm - r_shaft_mm) * 1.25
                parts.append(mf.Manifold.cylinder(ch_h, r_shaft_mm - 0.08, r_band_mm, 28).translate([0.0, 0.0, mz - 0.90 - ch_h]))
                parts.append(mf.Manifold.cylinder(1.80, r_band_mm, r_band_mm, 28).translate([0.0, 0.0, mz - 0.90]))
                parts.append(mf.Manifold.cylinder(ch_h * 0.85, r_band_mm, r_shaft_mm - 0.08, 28).translate([0.0, 0.0, mz + 0.90]))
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
            # 40-deg underside bevel ramp from outer arm base to shaft edge -> 0% overhang!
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
            kn = batch_union([barrel, arm])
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


def ensure_shield_upright(
    m: mf.Manifold,
    cx: float,
    cy: float,
    shield_width_mm: float = 22.0,
    depth_mm: float = 0.88,
) -> mf.Manifold:
    """Embed upright `COSPLAY / DAD 3D` Armorer's Shield on flat Z=0 PEI underside."""
    m_rot = m.translate([-cx, -cy, 0.0]).rotate([0.0, 0.0, 180.0]).translate([cx, cy, 0.0])
    m_rot = embed_underside_foundry_shield(m_rot, cx=cx, cy=cy, shield_width_mm=shield_width_mm, depth_mm=depth_mm)
    return m_rot.translate([-cx, -cy, 0.0]).rotate([0.0, 0.0, 180.0]).translate([cx, cy, 0.0])


__all__ = [
    "SnapShutterSpec",
    "build_armored_snap_shutter",
    "build_drop_lock_v2_boss",
    "build_drop_lock_v2_socket_cutter",
    "build_finger_lift_cove_cutter",
    "build_hidden_interior_pip_hinge",
    "clip_halfplane_2d",
    "compute_hinge_knuckle_wall_mm",
    "ensure_shield_upright",
    "pack_single_plate_256",
    "rotate_around_z",
    "run_battleforge_panel",
    "verify_multi_part_sweep",
    "verify_vertical_extraction_sweep",
]
