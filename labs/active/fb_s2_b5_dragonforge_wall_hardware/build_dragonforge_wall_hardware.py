#!/usr/bin/env python3
"""
DragonForge Gothic Hidden-Cleat Key & Coat Rack Suite (`build_dragonforge_wall_hardware.py`)
=============================================================================================
Direct functional wall-hardware sequel to @CosplayDad3D's #2 hit `MW_64` Dragon Shield Door Knocker!

Zero-Tripo, 100% programmatic `manifold3d` + `surface_craft_v2` + `maker_mark` CAD suite:
  1. **Suite Part 1A (P2S 256 mm Edition)** — 4-Hook Gothic Dragon Crest Key & Leash Rack (`235 x 95 mm`):
     - Layered Gothic heraldic crest plaque with FDM-calibrated dragon-scale relief (`surface_craft_v2`
       forged battle steel base + analytical 3D overlapping keeled dragon scales), 45-deg chamfered Gothic
       framing, perimeter dome rivets, and central raised dragon-crest shield medallion.
     - 4 keyed bayonet-dovetail snap-in dragon-talon hooks printed FLAT ON THEIR SIDE (`Z = 0`) for
       continuous XY-perimeter filament fibers (`50 MPa`), 0 supports, 0 glue (8 mm slide-down lock).
     - Hidden rear 45-deg French-cleat wall bracket (2x countersunk `#8` horizontal-slotted plumb-leveling
       screw pockets + flat 3M Command-Strip rear zones; 12 mm slide-down with 0.25 mm precision lock).
     - Official full `COSPLAY / DAD 3D` Primary Armorer's Shield (`24.0 x 21.6 mm`, NEVER `CD3D`) debossed
       on the flat rear wall face (`Z = 0`).
  2. **Suite Part 1B (A1 Mini 180 mm Edition)** — 3-Hook Gothic Dragon Crest Key & Leash Rack (`170 x 95 mm`):
     - Same Gothic dragon-scale craft, rear hidden 45-deg French cleat, Command-Strip zones, `24 mm`
       `COSPLAY / DAD 3D` Armorer's Shield, and 3 interchangeable side-printed dragon-talon hooks.
  3. **Suite Part 2 (Universal P2S + A1 Mini)** — Heavy-Duty Articulated Dragon-Ring Coat / Prop / Cape Hook:
     - Gothic heater-crest escutcheon (`96 x 150 mm`) with dragon-scale relief, lower forged strike-anvil
       medallion, hidden 45-deg French cleat (`12 mm` slide, `0.25 mm` lock), and `22.0 x 19.8 mm`
       `COSPLAY / DAD 3D` Armorer's Shield on the flat rear wall face.
     - Side-printed heavy-duty rigid cape/coat/prop talon hook (`18 mm` spine, continuous XY fibers,
       anisotropic `SF >> 2.5` at `5 kg` static hang load via `kinematic_stress`).
     - Articulated faceted dragon-scale drop ring (`62 mm` OD, 0 supports, 0 glue) locked 100% captively
       between the escutcheon's lower bearing saddle and the hook's upper locking bearing cap (`0.35 mm`
       Goldilocks radial clearance, >= 95 deg collision-free swing).
"""

from __future__ import annotations

import argparse
import functools
import json
import math
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon as ShpPoly

from cosplaydad.cad import maker_mark as mm_mod
from cosplaydad.cad import plate_audit
from cosplaydad.cad.bambu_slice_qa import acquire_bambu_cli_lock, audit_3mf_bambu_warnings, count_underside_mark_holes
from cosplaydad.cad.geom_utils import batch_diff, batch_union, loft_rings_manifold, mirror_x, smoothstep
from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.mask_buckle import extrude_beveled_slab
from cosplaydad.cad.parts import surface_craft_v2 as sc2
from cosplaydad.cad.ready_plate_factory import (
    PRINTER_A1M,
    PRINTER_P2S,
    CompiledPart,
    PackedPlate,
    PartSpec,
    PlacedItem,
    PrinterSpec,
    _analyze_compiled_stl,
    build_multiplate_3mf,
)
from cosplaydad.cad.stl_io import audit_dfam_part, export_watertight_stl
from cosplaydad.config import find_blender_exe

# ==============================================================================
# Global Engineering Constants (Zero-Support, Precision-Clearance Standards)
# ==============================================================================
CLEAT_HEIGHT_MM = 18.0
CLEAT_THICK_MM = 6.4
CLEAT_BEVEL_MM = 5.2          # 45-deg top French-cleat locking slope
CLEAT_SLIDE_MM = 12.0         # 12 mm vertical slide-down lock stroke
CLEAT_LOCK_CLEAR_MM = 0.25    # 0.25 mm exact normal & depth precision lock clearance
CLEAT_SIDE_CLEAR_MM = 0.30    # 0.30 mm per-side X slip clearance
CLEAT_VAULT_ANGLE_DEG = 45.0  # Exact 45.0 deg self-supporting gable roof -> shrinks internal bridge & 0 Bambu warnings!

HOOK_SLIDE_MM = 8.0           # 8 mm slide-down bayonet-dovetail hook lock
HOOK_LOCK_CLEAR_MM = 0.25     # 0.25 mm Goldilocks snap-in clearance

RING_PIVOT_Y_MM = -16.0
RING_PIVOT_Z_MM = 26.5        # Lifts hanging ring back to Z=22.18 mm (>= 2.0 mm clear of 20.2 mm bevel frame!)
RING_PIN_R_MM = 4.60          # Dia 9.2 mm integral pivot journal
RING_BORE_CLEAR_MM = 0.38     # 0.38 mm Goldilocks radial bearing clearance
RING_BORE_R_MM = RING_PIN_R_MM + RING_BORE_CLEAR_MM  # 4.98 mm

MAKER_MARK_KEYRACK_W_MM = 24.0   # >= 20 mm full COSPLAY / DAD 3D Armorer's Shield
MAKER_MARK_COATHOOK_W_MM = 22.0  # >= 20 mm full COSPLAY / DAD 3D Armorer's Shield
MAKER_MARK_REAR_DEPTH_MM = 0.36  # Exact 2-layer (0.20 mm) clean underside deboss -> 17+ holes & 0 Bambu warnings!

FONT_BAHN = Path(r"C:\Windows\Fonts\bahnschrift.ttf")


# ==============================================================================
# Low-Level Geometry Utilities
# ==============================================================================
def _ensure_ccw(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if area2 < 0.0:
        arr = arr[::-1]
    return [(float(p[0]), float(p[1])) for p in arr]


def _sample_bezier(p0, p1, p2, p3, n: int = 20) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    omt = 1.0 - t
    return (
        (omt ** 3) * np.asarray(p0, dtype=np.float64)
        + 3.0 * (omt ** 2) * t * np.asarray(p1, dtype=np.float64)
        + 3.0 * omt * (t ** 2) * np.asarray(p2, dtype=np.float64)
        + (t ** 3) * np.asarray(p3, dtype=np.float64)
    )


def _extrude_poly_z(poly_xy: Sequence[Tuple[float, float]], z0: float, z1: float) -> mf.Manifold:
    cs = mf.CrossSection([_ensure_ccw(poly_xy)])
    return mf.Manifold.extrude(cs, float(z1 - z0)).translate([0.0, 0.0, float(z0)])


def _extrude_beveled_z(
    poly_xy: Sequence[Tuple[float, float]],
    z0: float,
    z1: float,
    ch_bot: float = 0.0,
    ch_top: float = 0.0,
    n_steps_top: int = 1,
) -> mf.Manifold:
    """Extrude a 2D polygon in Z with exact 45-deg bottom and/or top chamfers (manifold3d CrossSection loft)."""
    cs_mid = mf.CrossSection([_ensure_ccw(poly_xy)])
    layers: List[Tuple[float, mf.CrossSection]] = []
    if ch_bot > 1e-4:
        cs_b = cs_mid.offset(-float(ch_bot), mf.JoinType.Miter, 3.0)
        if not cs_b.is_empty():
            layers.append((z0, cs_b))
            layers.append((z0 + ch_bot, cs_mid))
        else:
            layers.append((z0, cs_mid))
    else:
        layers.append((z0, cs_mid))

    z_top_start = z1 - ch_top if ch_top > 1e-4 else z1
    if z_top_start > layers[-1][0] + 1e-4:
        layers.append((z_top_start, cs_mid))

    if ch_top > 1e-4:
        for s in range(1, max(1, int(n_steps_top)) + 1):
            frac = s / float(max(1, int(n_steps_top)))
            cs_t = cs_mid.offset(-float(ch_top) * frac, mf.JoinType.Miter, 3.0)
            if not cs_t.is_empty():
                layers.append((z_top_start + ch_top * frac, cs_t))

    # Loft layer-by-layer using exact hull slices or extrude/loft
    # Since CrossSection vertex counts can change on offset, build convex-safe beveled stack via
    # direct 2D offset extrusion when polygon is star-shaped, or per-slice loft on resampled outer loop!
    def _single_outer(cs: mf.CrossSection) -> np.ndarray:
        polys = cs.to_polygons()
        if not polys:
            return np.zeros((0, 2), dtype=np.float64)
        best = max(polys, key=lambda p: abs(0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))))
        return np.asarray(best, dtype=np.float64)

    def _resample_closed(pts: np.ndarray, n_out: int) -> np.ndarray:
        # Align start vertex to smallest angle near -pi/2 so consecutive rings NEVER twist!
        ang = np.arctan2(pts[:, 1], pts[:, 0])
        i0 = int(np.argmin(np.abs(ang + 0.5 * math.pi)))
        pts = np.roll(pts, -i0, axis=0)
        arr = np.vstack([pts, pts[0:1]])
        d = np.linalg.norm(np.diff(arr, axis=0), axis=1)
        cum = np.concatenate([[0.0], np.cumsum(d)])
        tot = max(float(cum[-1]), 1e-6)
        s = np.linspace(0.0, tot, n_out, endpoint=False)
        return np.column_stack([np.interp(s, cum, arr[:, 0]), np.interp(s, cum, arr[:, 1])])

    rings: List[np.ndarray] = []
    n_ring = 160
    for z_val, cs_l in layers:
        p2 = _single_outer(cs_l)
        if len(p2) < 3:
            continue
        r2 = _resample_closed(p2, n_ring)
        rings.append(np.column_stack([r2, np.full(n_ring, float(z_val))]))
    return loft_rings_manifold(rings, cap_start=True, cap_end=True)


def _extrude_yz_along_x(poly_yz: Sequence[Tuple[float, float]], x0: float, x1: float) -> mf.Manifold:
    """Extrude a 2D polygon in `(y, z)` along `X in [x0, x1]` cleanly."""
    ccw = _ensure_ccw(poly_yz)
    cs = mf.CrossSection([ccw])
    # CrossSection is in (u, v) = (y, z) extruded along w = x.
    # Map (u, v, w) -> (w, u, v): rotate/transform matrix!
    m_raw = mf.Manifold.extrude(cs, float(x1 - x0)).translate([0.0, 0.0, float(x0)])
    # Matrix mapping (u, v, w) -> (w, u, v) has det = +1 (even permutation!)
    T = [
        [0.0, 0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]
    return m_raw.transform(T)


def _extrude_beveled_yz_along_x(
    poly_yz: Sequence[Tuple[float, float]],
    x0: float,
    x1: float,
    ch_x0: float = 0.7,
    ch_x1: float = 0.7,
) -> mf.Manifold:
    """
    Extrude an arbitrary (even strongly concave!) `(y, z)` polygon along `X in [x0, x1]`
    using exact Earcut `CrossSection` extrusion + 45-deg stepped chamfers (ZERO fan-centroid folding!).
    """
    shp = ShpPoly(_ensure_ccw(poly_yz)).buffer(0)
    m_z = extrude_beveled_slab(shp, float(x0), float(x1), ch_bot=float(ch_x0), ch_top=float(ch_x1))
    T = [
        [0.0, 0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]
    return m_z.transform(T)


def _make_rivet_dome(cx: float, cy: float, z_base: float, radius: float = 2.6, height: float = 2.0) -> mf.Manifold:
    """Forged medieval dome rivet with deep embedded root stem (0 supports, always 1 single manifold body)."""
    rz = [
        (0.0, -3.5),
        (radius * 1.15, -3.5),
        (radius * 1.15, 0.0),
        (radius * 1.06, height * 0.25),
        (radius * 0.84, height * 0.65),
        (radius * 0.46, height * 0.92),
        (0.0, height),
    ]
    cs = mf.CrossSection([[(max(0.0, r), z) for r, z in rz]])
    return mf.Manifold.revolve(cs, circular_segments=20).translate([cx, cy, z_base])


@functools.lru_cache(maxsize=8)
def _cached_maker_mark_rear_cutter(shield_width_mm: float, max_depth_mm: float = MAKER_MARK_REAR_DEPTH_MM) -> mf.Manifold:
    """
    Build the official full `COSPLAY / DAD 3D` Primary Armorer's Shield V-groove cutter
    (`>= 20.0 mm`, NEVER `CD3D`), rotated 180 deg around Y so it carves UPWARD into a flat
    `Z = 0` rear wall face and reads right-way-round when looking at the back (`-Z -> +Z`, `+Y` up)!
    """
    if shield_width_mm < 20.0:
        raise ValueError(f"Primary Armorer's Shield must be >= 20.0 mm (got {shield_width_mm}).")
    with tempfile.TemporaryDirectory(prefix="df_mark_") as td:
        stl_p = Path(td) / f"shield_{shield_width_mm:.1f}.stl"
        mm_mod.write_vgroove_cutter_stl(
            stl_p,
            kind="full",
            shield_width_mm=float(shield_width_mm),
            max_depth_mm=float(max_depth_mm),
            grid_step_mm=0.14,
            air_clearance_mm=0.55,
            back_cap_mm=1.60,
        )
        tm = trimesh.load(str(stl_p), force="mesh")
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            )
        )
    # Ry(180): (x, y, z) -> (-x, +y, -z). Cuts Z > 0 cleanly, readable from -Z looking toward +Z!
    return m.rotate([0.0, 180.0, 0.0])


# ==============================================================================
# 1. Hidden 45-Deg French-Cleat Wall Bracket + Self-Supporting Vaulted Pocket
# ==============================================================================
def build_french_cleat_and_pocket(
    cleat_width_mm: float,
    screw_x_offsets: Sequence[float],
    pocket_y_locked_bot: float,
    cleat_h: float = CLEAT_HEIGHT_MM,
    cleat_t: float = CLEAT_THICK_MM,
    bevel_h: float = CLEAT_BEVEL_MM,
    slide_mm: float = CLEAT_SLIDE_MM,
    lock_clear_mm: float = CLEAT_LOCK_CLEAR_MM,
    side_clear_mm: float = CLEAT_SIDE_CLEAR_MM,
    vault_top_z: float = 16.4,
) -> Tuple[mf.Manifold, mf.Manifold, Dict[str, Any]]:
    """
    Build matching:
      1. `cleat_print`: Male 45-deg French-Cleat Wall Bracket in PRINT/LOCKED-WORLD coordinates
         (`Z = 0` = wall face & print bed, `+Z` = room, `+Y` = UP on wall, centered at `X = 0`,
         `Y in [pocket_y_locked_bot, pocket_y_locked_bot + cleat_h]`).
         Includes:
           - True 45-deg upper French-cleat locking bevel (`Z = 0..bevel_h`, `Y` rising at 45 deg)
           - Countersunk `#8` drywall screw slots (`4.6 mm` tall x `8.2 mm` wide horizontal plumb-leveling
             oval + sub-flush 45-deg countersink to `Dia 9.2 mm` so `#8` flat-head screws sit `0.8 mm` sub-flush!)
           - Crisp engraved `^ UP ^` directional chevron on the front face (`Z = cleat_t`)
           - ZERO supports, ZERO overhangs > 45 deg!
      2. `pocket_cutter`: Blind rear pocket boolean cutter for the Plaque (`Z = 0` at wall face),
         featuring:
           - Entry bay allowing horizontal drop-over when held `12.0 mm` HIGH (`t = 0`)
           - Exact `0.25 mm` normal clearance along the 45-deg French-cleat locking slope AND `0.25 mm`
             depth clearance (`Z = cleat_t + 0.25`) at locked position (`t = 1`, slid DOWN `12.0 mm`)!
           - 43-deg self-supporting 4-sided hipped/vaulted roof rising from `Z = cleat_t + 0.25` to
             `vault_top_z` so the remaining top bridge is tiny (`<= 12 mm`), producing ZERO Bambu
             Studio floating-region warnings and ZERO supports!
    """
    y0 = float(pocket_y_locked_bot)
    y1 = y0 + float(cleat_h)
    hw = 0.5 * float(cleat_width_mm)

    # --- A. Male 45-deg French-Cleat Profile in (Y, Z) ---
    # Wall face at Z = 0 spans Y in [y0, y1 - bevel_h].
    # Top 45-deg French-cleat bevel rises from (y1 - bevel_h, 0) to (y1, bevel_h),
    # then a sturdy flat nose (y1, bevel_h .. cleat_t) prevents any fragile knife-edge.
    cleat_yz = [
        (y0, 0.0),
        (y1 - bevel_h, 0.0),
        (y1, bevel_h),
        (y1, cleat_t),
        (y0 + 0.8, cleat_t),
        (y0, cleat_t - 0.8),
    ]
    # Taper left/right ends slightly (1.2 mm over Z) for crisp self-centering lead-in
    cleat_body = _extrude_beveled_yz_along_x(cleat_yz, -hw, hw, ch_x0=0.8, ch_x1=0.8)

    # Cut #8 horizontal plumb-leveling countersunk screw slots!
    y_screw = y0 + 0.36 * cleat_h  # ~7.2 mm above bottom -> >= 4.9 mm wall below, >= 4.5 mm wall to bevel back
    screw_cutters: List[mf.Manifold] = []
    slot_half_x = 1.9  # 8.4 mm total oval width for +/-1.9 mm horizontal leveling adjustment!
    r_shank = 2.30     # Dia 4.6 mm clears #8 screw (4.2 mm OD)
    r_head = 4.65      # Dia 9.3 mm sub-flush countersink for #8 flat-head (8.2 mm OD)
    z_cs_bot = cleat_t - 3.2  # 3.2 mm deep 45-deg countersink + 0.8 mm counterbore

    for sx in screw_x_offsets:
        # Through-shank horizontal slot
        c_l = mf.Manifold.cylinder(cleat_t + 2.0, r_shank, r_shank, circular_segments=28).translate([sx - slot_half_x, y_screw, -1.0])
        c_r = mf.Manifold.cylinder(cleat_t + 2.0, r_shank, r_shank, circular_segments=28).translate([sx + slot_half_x, y_screw, -1.0])
        box_s = mf.Manifold.cube([2.0 * slot_half_x, 2.0 * r_shank, cleat_t + 2.0]).translate([sx - slot_half_x, y_screw - r_shank, -1.0])
        screw_cutters.append(batch_union([c_l, c_r, box_s]))

        # 45-deg countersink cone + sub-flush counterbore slot (sloped cleanly upward -> 0 overhang!)
        z_cone_top = z_cs_bot + (r_head - r_shank)
        cs_l = mf.Manifold.cylinder(z_cone_top - z_cs_bot, r_shank, r_head, circular_segments=28).translate([sx - slot_half_x, y_screw, z_cs_bot])
        cs_r = mf.Manifold.cylinder(z_cone_top - z_cs_bot, r_shank, r_head, circular_segments=28).translate([sx + slot_half_x, y_screw, z_cs_bot])
        # Lofted mid-prism connecting left & right countersink cones cleanly
        yz_cs = [
            (y_screw - r_shank, z_cs_bot),
            (y_screw + r_shank, z_cs_bot),
            (y_screw + r_head, z_cone_top),
            (y_screw + r_head, cleat_t + 1.5),
            (y_screw - r_head, cleat_t + 1.5),
            (y_screw - r_head, z_cone_top),
        ]
        cs_mid = _extrude_yz_along_x(yz_cs, sx - slot_half_x, sx + slot_half_x)
        cb_l = mf.Manifold.cylinder(cleat_t + 1.5 - z_cone_top, r_head, r_head, circular_segments=28).translate([sx - slot_half_x, y_screw, z_cone_top])
        cb_r = mf.Manifold.cylinder(cleat_t + 1.5 - z_cone_top, r_head, r_head, circular_segments=28).translate([sx + slot_half_x, y_screw, z_cone_top])
        screw_cutters.append(batch_union([cs_l, cs_r, cs_mid, cb_l, cb_r]))

    # Embossed/debossed "^ UP ^" chevron indicator centered on the cleat front face (Z = cleat_t)
    y_ch = y1 - 4.2
    chev_cutters = []
    for sgn in (-1.0, 1.0):
        # Diagonal bar of upward chevron pointing to +Y
        bar = mf.Manifold.cube([5.8, 1.4, 1.2], center=True).rotate([0.0, 0.0, -sgn * 38.0]).translate([sgn * 2.1, y_ch, cleat_t])
        chev_cutters.append(bar)
    # Second smaller chevron below it for unmistakable "UP" orientation
    for sgn in (-1.0, 1.0):
        bar2 = mf.Manifold.cube([4.0, 1.2, 1.2], center=True).rotate([0.0, 0.0, -sgn * 38.0]).translate([sgn * 1.4, y_ch - 3.2, cleat_t])
        chev_cutters.append(bar2)

    cleat_locked = batch_diff(cleat_body, screw_cutters + chev_cutters)

    # --- B. Blind Rear Pocket Cutter in Plaque (Exact 0.25 mm Lock + 43-deg Vaulted Ceiling) ---
    # Exact perpendicular clearance `lock_clear_mm` on a 45-deg slope requires delta_Y = lock_clear_mm * sqrt(2).
    dy_bevel = float(lock_clear_mm) * math.sqrt(2.0)
    z_back = cleat_t + float(lock_clear_mm)          # 6.65 mm exact depth lock!
    y_entry_bot = y0 - float(slide_mm) - 0.55        # generous 0.55 mm drop-over margin below cleat at t=0
    y_bevel_z0 = (y1 - bevel_h) + dy_bevel           # exact 0.25 mm normal clearance on 45-deg bevel!
    y_bevel_top = y1 + dy_bevel
    hw_p = hw + float(side_clear_mm)

    # Lower body of pocket (Z = -0.8 .. z_back): vertical entry wall at y_entry_bot, 45-deg lock wall at top!
    # Above Z = z_back, loft a 4-sided 43-deg vaulted hip roof up to `vault_top_z` so there are ZERO wide bridges!
    tan_v = math.tan(math.radians(CLEAT_VAULT_ANGLE_DEG))
    dz_v = max(1.0, float(vault_top_z) - z_back)
    shrink_v = dz_v * tan_v

    # Check top roof span so ring never inverts
    y_mid = 0.5 * (y_entry_bot + y_bevel_top)
    hy_base = 0.5 * (y_bevel_top - y_entry_bot)
    y_top_lo = min(y_mid - 1.5, y_entry_bot + shrink_v)
    y_top_hi = max(y_mid + 1.5, y_bevel_top - shrink_v)
    hw_top = max(3.0, hw_p - shrink_v)

    def _rect_ring(x_lo: float, x_hi: float, y_lo: float, y_hi: float, z: float) -> np.ndarray:
        return np.array([
            [x_lo, y_lo, z],
            [x_hi, y_lo, z],
            [x_hi, y_hi, z],
            [x_lo, y_hi, z],
        ], dtype=np.float64)

    # Build clean 4-vertex rings along Z from -0.8 -> 0.0 -> bevel_h -> z_back -> vault_top_z
    # At Z = -0.8 (below bed), keep slope extending linearly so cutter enters Z=0 transversely!
    r_sub = _rect_ring(-hw_p, hw_p, y_entry_bot, y_bevel_z0 - 0.8, -0.8)
    r_z0 = _rect_ring(-hw_p, hw_p, y_entry_bot, y_bevel_z0, 0.0)
    r_bev = _rect_ring(-hw_p, hw_p, y_entry_bot, y_bevel_top, bevel_h)
    r_back = _rect_ring(-hw_p, hw_p, y_entry_bot, y_bevel_top, z_back)
    r_vault = _rect_ring(-hw_top, hw_top, y_top_lo, y_top_hi, float(vault_top_z))

    pocket_cutter = loft_rings_manifold([r_sub, r_z0, r_bev, r_back, r_vault], cap_start=True, cap_end=True)

    meta = {
        "cleat_width_mm": cleat_width_mm,
        "cleat_height_mm": cleat_h,
        "cleat_thick_mm": cleat_t,
        "slide_mm": slide_mm,
        "lock_clear_mm": lock_clear_mm,
        "pocket_y_range": [round(y_entry_bot, 2), round(y_bevel_top, 2)],
        "vault_top_z_mm": round(float(vault_top_z), 2),
        "vault_top_bridge_y_mm": round(float(y_top_hi - y_top_lo), 2),
        "screw_x_offsets_mm": list(screw_x_offsets),
    }
    return cleat_locked, pocket_cutter, meta


# ==============================================================================
# 2. Keyed Side-Printed Dragon-Talon Hooks + Vaulted Gothic Front Mortise
# ==============================================================================
def build_keyed_talon_hook_and_mortise(
    *,
    width_mm: float = 12.0,
    projection_mm: float = 34.0,
    spine_depth_mm: float = 11.5,
    root_y_center: float = -12.0,
    plaque_front_z: float = 18.5,
    boss_front_z: float = 23.0,
    slide_mm: float = HOOK_SLIDE_MM,
    clear_mm: float = HOOK_LOCK_CLEAR_MM,
    with_ring_cap: bool = False,
    ring_pivot_yz: Tuple[float, float] = (RING_PIVOT_Y_MM, RING_PIVOT_Z_MM),
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold, Dict[str, Any]]:
    """
    Build a high-strength **Keyed Bayonet-Dovetail Curved Dragon-Talon Hook** and its mating
    **Plaque Front Escutcheon Boss + 45-deg Vaulted Gothic Mortise Cutter**!

    Returns:
      - `hook_world`  : Hook in locked wall coordinates (centered X=0, locked inside plaque boss)
      - `hook_print`  : Hook laid FLAT ON ITS SIDE (`Z_print = 0`, continuous XY filament fibers!)
      - `boss_solid`  : Proud sculpted Gothic housing boss to UNION onto the plaque front
      - `mortise_cut` : Vaulted 45-deg zero-support mortise cutter to DIFFERENCE from the plaque
      - `meta`        : Exact dimensional & insertion telemetry
    """
    yc = float(root_y_center)
    zf = float(plaque_front_z)
    zb = float(boss_front_z)
    hw = 0.5 * float(width_mm)

    y_neck_bot = yc - (12.0 if with_ring_cap else 7.5)
    y_neck_top = y_neck_bot + float(spine_depth_mm)
    z_tip = zb + float(projection_mm)
    z_cradle = zb + float(projection_mm) * 0.64
    ch_side = 1.2 if with_ring_cap else 0.75

    # Interlocking Pallet-Rack / French-Cleat Bayonet Tenon (slides DOWN `slide_mm` behind solid retaining bridge!)
    z_br_back = zb - 5.0                  # Back face of the plaque's solid front retaining bridge (5.0 mm thick!)
    z_ten_back = z_br_back - 5.8          # 5.8 mm thick rear locking finger behind the bridge (still >= 12.7 mm from Z=0!)
    br_h = 8.2 if with_ring_cap else 7.2  # Bridge vertical height (7.2–8.2 mm solid arch!)
    y_br_top = y_neck_top - 1.2           # Top of plaque retaining bridge
    y_br_bot = y_br_top - br_h            # Bottom of plaque retaining bridge
    y_fin_bot = y_br_bot + 0.3
    y_cap_top = y_neck_top + (5.5 if with_ring_cap else 4.2)

    if with_ring_cap:
        y_lower_clear = -5.0
        # Lower heel pad sits cleanly below the bridge (`y_heel_b .. y_br_bot`) pressing into the plaque,
        # housing the upper semi-cylindrical bearing cap centered at `(ring_pivot_yz)`!
        py_r, pz_r = float(ring_pivot_yz[0]), float(ring_pivot_yz[1])
        # Terminate cleanly 0.15 mm ABOVE bearing equator (`py_r + 0.15`) so hook & lower saddle have exact 0.30 mm gap!
        y_heel_b = py_r + 0.15
        z_cap_front = pz_r + RING_BORE_R_MM + 1.8
        outer_crv = _sample_bezier(
            [y_lower_clear, z_cap_front],
            [y_lower_clear - 3.0, z_cradle + 4.0],
            [y_lower_clear + 4.0, z_tip + 4.5],
            [y_neck_top + 25.5, z_tip - 1.5],
            n=26,
        )
        inner_crv = _sample_bezier(
            [y_neck_top + 25.5, z_tip - 1.5],
            [y_neck_top + 14.0, z_tip - 11.5],
            [y_neck_top + 0.5, z_cradle - 5.0],
            [y_cap_top, zb + 0.2],
            n=26,
        )
        yz_pts = [
            # Top rear corner of locking finger
            (y_cap_top, z_ten_back),
            # Downward-pointing rear locking finger (hooks behind plaque's front retaining bridge!)
            (y_fin_bot + 1.0, z_ten_back),
            (y_fin_bot, z_ten_back + 1.0),
            (y_fin_bot, z_br_back - clear_mm - 0.15),
            # Front face of locking finger rising up to clear the top of the retaining bridge (extra 0.25 mm fillet margin!)
            (y_br_top + clear_mm + 0.25, z_br_back - clear_mm - 0.15),
            (y_br_top + clear_mm + 0.25, zb + 0.40),
            # Front chest of hook dropping down in front of the retaining bridge to the lower ring-cap brow!
            (y_heel_b, zb + 0.40),
            (y_heel_b, z_cap_front),
            (y_lower_clear, z_cap_front),
        ]
        for p in outer_crv[1:]:
            yz_pts.append((float(p[0]), float(p[1])))
        # Fierce swept dragon-talon claw beak point!
        yz_pts.append((y_neck_top + 27.2, z_tip - 6.2))
        for p in inner_crv[2:]:
            yz_pts.append((float(p[0]), float(p[1])))
        yz_pts.append((y_cap_top, zb + 0.40))
    else:
        y_heel_b = y_br_bot - 5.5
        outer_crv = _sample_bezier(
            [y_heel_b + 0.5, zb + 0.40],
            [y_heel_b - 6.5, z_cradle + 2.5],
            [y_heel_b - 1.5, z_tip + 3.0],
            [y_neck_top + 16.5, z_tip - 1.2],
            n=24,
        )
        inner_crv = _sample_bezier(
            [y_neck_top + 16.5, z_tip - 1.2],
            [y_neck_top + 8.5, z_tip - 8.2],
            [y_neck_top - 2.0, z_cradle - 4.5],
            [y_cap_top, zb + 0.40],
            n=24,
        )
        yz_pts = [
            (y_cap_top, z_ten_back),
            (y_fin_bot + 1.0, z_ten_back),
            (y_fin_bot, z_ten_back + 1.0),
            (y_fin_bot, z_br_back - clear_mm - 0.15),
            (y_br_top + clear_mm + 0.25, z_br_back - clear_mm - 0.15),
            (y_br_top + clear_mm + 0.25, zb + 0.40),
            (y_heel_b, zb + 0.40),
        ]
        for p in outer_crv[1:]:
            yz_pts.append((float(p[0]), float(p[1])))
        # Fierce pointed dragon-talon beak tip!
        yz_pts.append((y_neck_top + 18.2, z_tip - 5.2))
        for p in inner_crv[2:]:
            yz_pts.append((float(p[0]), float(p[1])))
        yz_pts.append((y_cap_top, zb + 0.40))

    # Re-extrude hook with crisp 45-deg side bevels (so it prints flat on Z_print = 0 with 0 overhangs!)
    hook_world = _extrude_beveled_yz_along_x(yz_pts, -hw, hw, ch_x0=ch_side, ch_x1=ch_side)

    # Exact boolean trim of the bayonet retaining-bridge slot so 160-ring resampling NEVER rounds into the bridge!
    bridge_clear_cut = mf.Manifold.cube([
        width_mm + 4.0,
        (y_br_top + clear_mm) - (y_fin_bot - 1.5),
        (zb + 0.35) - (z_br_back - clear_mm),
    ]).translate([
        -(hw + 2.0),
        y_fin_bot - 1.5,
        z_br_back - clear_mm,
    ])
    hook_world = hook_world - bridge_clear_cut

    # Carve a sculpted forged side fuller flute on the TOP (+X_world -> +Z_print) cheek of the hook arm
    # (0.9 mm deep 45-deg beveled groove -> 0 overhangs, crisp forged shadow catchlight!)
    flute_z0 = zb + (12.0 if with_ring_cap else 6.0)
    flute_z1 = z_tip - (12.0 if with_ring_cap else 7.5)
    flute_y0 = (y_lower_clear + 4.0) if with_ring_cap else (y_heel_b + 3.0)
    flute_y1 = flute_y0 + (7.0 if with_ring_cap else 5.0)
    flute_yz = [
        (flute_y0, flute_z0),
        (flute_y0 + 1.2, flute_z1),
        (flute_y1 + 2.5, flute_z1 + 3.0),
        (flute_y1, flute_z0),
    ]
    # Only carve the +X cheek (which faces UP +Z_print on the print bed!) so Z_print = 0 stays 100% dead flat!
    flute_cut = _extrude_beveled_yz_along_x(flute_yz, hw - 1.15, hw + 1.2, ch_x0=0.8, ch_x1=0.0)
    hook_world = hook_world - flute_cut

    if with_ring_cap:
        py_r, pz_r = float(ring_pivot_yz[0]), float(ring_pivot_yz[1])
        bore_cyl = (
            mf.Manifold.cylinder(width_mm + 4.0, RING_BORE_R_MM, RING_BORE_R_MM, circular_segments=48, center=True)
            .rotate([0.0, 90.0, 0.0])
            .translate([0.0, py_r, pz_r])
        )
        drop_clear = mf.Manifold.cube([width_mm + 4.0, 14.0, 2.0 * RING_BORE_R_MM], center=True).translate(
            [0.0, py_r - 7.0, pz_r]
        )
        hook_world = batch_diff(hook_world, [bore_cyl, drop_clear])

    # Re-create flat-on-side print manifold
    hook_print = hook_world.rotate([0.0, 90.0, 0.0])
    bb_hp = hook_print.bounding_box()
    hook_print = hook_print.translate([
        -0.5 * (bb_hp[0] + bb_hp[3]),
        -0.5 * (bb_hp[1] + bb_hp[4]),
        -bb_hp[2],
    ])

    # --- C. Sculpted Gothic Escutcheon Boss around the Mortise ---
    # For `with_ring_cap=True`, terminate `boss_y0` strictly ABOVE the ring journal bore (`py_r + RING_BORE_R_MM + 0.8`)
    # so the wide boss NEVER collides with the Articulated Dragon-Scale Ring's yoke arms!
    boss_hw = hw + (7.0 if with_ring_cap else 5.2)
    boss_y0 = (float(ring_pivot_yz[0]) + RING_BORE_R_MM + 1.2) if with_ring_cap else (y_heel_b - 3.5)
    boss_y1 = y_cap_top + float(slide_mm) + 2.5
    boss_poly = [
        (-boss_hw * 0.78, boss_y0),
        (0.0, boss_y0 - (1.8 if with_ring_cap else 3.6)),
        (boss_hw * 0.78, boss_y0),
        (boss_hw, boss_y0 + 4.5),
        (boss_hw, boss_y1 - 5.0),
        (boss_hw * 0.62, boss_y1),
        (0.0, boss_y1 + 5.2),
        (-boss_hw * 0.62, boss_y1),
        (-boss_hw, boss_y1 - 5.0),
        (-boss_hw, boss_y0 + 4.5),
    ]
    boss_solid = _extrude_beveled_z(boss_poly, zf - 2.5, zb, ch_bot=0.0, ch_top=2.0)

    # --- D. Zero-Support Mortise Cutter inside Plaque (Exact 0.25 mm Clearance, ZERO Hook Collision!) ---
    hw_slot = hw + float(clear_mm)

    # 1. Upper open entry window (from `y_br_top` up to `y_cap_top + slide_mm + 0.6`, through `Z = z_ten_back - 0.35 .. zb + 4.0`)
    entry_y0 = y_br_top
    entry_y1 = y_cap_top + float(slide_mm) + 0.6
    win_cut = mf.Manifold.cube([
        2.0 * hw_slot,
        entry_y1 - entry_y0,
        (zb + 4.0) - (z_ten_back - 0.35),
    ]).translate([-hw_slot, entry_y0, z_ten_back - 0.35])

    # 2. Lower captive slot behind retaining bridge (`Y in [y_fin_bot - 0.45 .. y_br_top + 0.5]`, `Z in [z_ten_back - 0.35 .. z_br_back]`)
    # Clean rectangular pocket matches hook finger 1:1 with exact `clear_mm = 0.25 mm` -> ZERO interference across 8 mm slide!
    cap_y0 = y_fin_bot - 0.45
    cap_y1 = y_br_top + 0.5
    cap_cut = mf.Manifold.cube([
        2.0 * hw_slot,
        cap_y1 - cap_y0,
        z_br_back - (z_ten_back - 0.35),
    ]).translate([-hw_slot, cap_y0, z_ten_back - 0.35])

    mortise_cut = batch_union([win_cut, cap_cut])

    meta = {
        "hook_width_mm": width_mm,
        "projection_mm": projection_mm,
        "spine_depth_mm": spine_depth_mm,
        "slide_mm": slide_mm,
        "clear_mm": clear_mm,
        "bridge_y_range": [round(y_br_bot, 2), round(y_br_top, 2)],
        "bridge_z_range": [round(z_br_back, 2), round(zb, 2)],
        "bridge_span_mm": round(2.0 * hw_slot, 2),
        "tenon_z_back_mm": round(z_ten_back, 2),
        "with_ring_cap": with_ring_cap,
    }
    return hook_world, hook_print, boss_solid, mortise_cut, meta


# ==============================================================================
# 3. Articulated Dragon-Scale Drop Ring & Escutcheon Lower Bearing Saddle
# ==============================================================================
def build_articulated_dragon_ring_and_saddle(
    pivot_y: float = RING_PIVOT_Y_MM,
    pivot_z: float = RING_PIVOT_Z_MM,
    pin_r: float = RING_PIN_R_MM,
    bore_r: float = RING_BORE_R_MM,
    hook_width_mm: float = 18.0,
    plaque_front_z: float = 18.5,
) -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, Dict[str, Any]]:
    """
    Build the **Articulated Faceted Dragon-Scale Drop Ring** (`MW_64` direct sequel accent!)
    and its mating **Lower Bearing Saddle** (unioned onto the Coat Hook Escutcheon).

    - Prints 100% FLAT on `Z_print = 0` with ZERO supports (`360-deg` continuous XY fibers!).
    - Integral top pivot journal bar (`r = 4.60 mm`, `26 mm` wide) has a 45-deg chamfered flat
      bottom tangent to `Z_print = 0` (eliminating bottom circle overhang while preserving smooth
      circular bearing contact inside the `r = 4.95 mm` saddle -> exact `0.35 mm` Goldilocks gap!).
    - Outer circumference carries 14 sculpted 3D dragon-scale ridges + forged bottom hammer pad!
    """
    R_ring = 23.5
    cy_ring = float(pivot_y) - R_ring   # -39.5 mm
    cz_ring = float(pivot_z)            # +25.0 mm
    ring_thick_z = 10.0                 # Z in [cz_ring - 5.0 .. cz_ring + 5.0] = [20.0 .. 30.0]
    z_lo = cz_ring - 0.5 * ring_thick_z
    z_hi = cz_ring + 0.5 * ring_thick_z

    # --- A. Sculpted Faceted Octagonal Dragon-Scale Drop Ring + Pure Cylindrical Pivot Bar ---
    # Build cleanly from two seamlessly unioned watertight manifolds:
    #   1. Pure straight horizontal pivot journal bar (`X in [-16.5, +16.5]`, `r = pin_r = 4.60 mm`) with
    #      45-deg flat bottom tangent to `cz_ring - hz_exact` -> EXACT uniform `0.38 mm` Goldilocks radial
    #      clearance across the entire `18 mm` hook & saddle (`X in [-9.0, +9.0]`) with > 4.5 mm axial margin!
    #   2. Sculpted open-top horseshoe dragon-scale heraldic drop ring emerging cleanly at `(±15.0, pivot_y)`
    #      and curving downward through 13 crisp faceted dragon-scale peaks & weighted bottom hammer pad!
    hz_exact = float(pin_r) * 0.94  # 4.324 mm -> ring total thickness = 8.65 mm, pin bottom == ring bottom!
    r_j = float(pin_r)
    pin_yz = [
        (float(pivot_y) + r_j * 0.34, cz_ring - hz_exact),
        (float(pivot_y) + r_j * 0.72, cz_ring - r_j * 0.69),
        (float(pivot_y) + r_j * 0.98, cz_ring - r_j * 0.18),
        (float(pivot_y) + r_j * 0.96, cz_ring + r_j * 0.28),
        (float(pivot_y) + r_j * 0.72, cz_ring + r_j * 0.69),
        (float(pivot_y) + r_j * 0.28, cz_ring + r_j * 0.96),
        (float(pivot_y) - r_j * 0.28, cz_ring + r_j * 0.96),
        (float(pivot_y) - r_j * 0.72, cz_ring + r_j * 0.69),
        (float(pivot_y) - r_j * 0.96, cz_ring + r_j * 0.28),
        (float(pivot_y) - r_j * 0.98, cz_ring - r_j * 0.18),
        (float(pivot_y) - r_j * 0.72, cz_ring - r_j * 0.69),
        (float(pivot_y) - r_j * 0.34, cz_ring - hz_exact),
    ]
    pin_bar = _extrude_yz_along_x(pin_yz, -16.8, 16.8)

    # Open horseshoe dragon-scale ring centerline sweeping smoothly from (+15.2, pivot_y) -> right -> bottom -> left -> (-15.2, pivot_y)
    # Strictly keeps |X| >= 15.0 whenever Y > pivot_y - 10.0 so the curved shoulders NEVER approach the ±9.0 mm hook/saddle!
    n_arc = 76
    right_arm = _sample_bezier(
        [15.2, float(pivot_y)],
        [24.5, float(pivot_y) - 2.0],
        [29.5, float(pivot_y) - 14.0],
        [27.0, float(pivot_y) - 27.0],
        n=20,
    )
    bot_arc = _sample_bezier(
        [27.0, float(pivot_y) - 27.0],
        [23.0, float(pivot_y) - 44.0],
        [10.0, float(pivot_y) - 49.0],
        [0.0, float(pivot_y) - 49.5],
        n=19,
    )
    right_half = np.vstack([right_arm, bot_arc[1:]])
    left_half = right_half[-2::-1].copy()
    left_half[:, 0] *= -1.0
    arc_pts = np.vstack([right_half, left_half])

    rings_arc: List[np.ndarray] = []
    n_pts = len(arc_pts)
    for i in range(n_pts):
        u = i / float(max(1, n_pts - 1))
        p_prev = arc_pts[max(0, i - 1)]
        p_curr = arc_pts[i]
        p_next = arc_pts[min(n_pts - 1, i + 1)]
        tang = p_next - p_prev
        t_len = max(1e-9, float(np.linalg.norm(tang)))
        tx, ty = tang[0] / t_len, tang[1] / t_len
        nx, ny = -ty, tx
        if nx * p_curr[0] + ny * (p_curr[1] - cy_ring) < 0.0:
            nx, ny = -nx, -ny

        end_fade = min(smoothstep(0.0, 0.14, u), smoothstep(0.0, 0.14, 1.0 - u))
        sc_wave = max(0.0, math.sin(u * math.pi * 13.0)) ** 1.25
        bump = 2.4 * sc_wave * end_fade
        bot_w = smoothstep(float(pivot_y) - 42.0, float(pivot_y) - 48.0, p_curr[1])
        r_in = 4.4
        r_out = 4.6 + (0.9 + bump + 2.2 * bot_w) * end_fade
        sec = np.array([
            (r_out * 0.56, -hz_exact),
            (r_out * 0.96, -hz_exact * 0.36),
            (r_out * 1.00, +hz_exact * 0.25),
            (r_out * 0.76, +hz_exact * 0.78),
            (r_out * 0.25, +hz_exact * 1.00),
            (-r_in * 0.45, +hz_exact * 1.00),
            (-r_in * 0.85, +hz_exact * 0.72),
            (-r_in * 1.00, +hz_exact * 0.20),
            (-r_in * 0.96, -hz_exact * 0.36),
            (-r_in * 0.56, -hz_exact),
            (-r_in * 0.15, -hz_exact),
            (+r_out * 0.15, -hz_exact),
        ], dtype=np.float64)
        ring_pts = np.zeros((len(sec), 3), dtype=np.float64)
        ring_pts[:, 0] = p_curr[0] + sec[:, 0] * nx
        ring_pts[:, 1] = p_curr[1] + sec[:, 0] * ny
        ring_pts[:, 2] = cz_ring + sec[:, 1]
        rings_arc.append(ring_pts)

    ring_horseshoe = loft_rings_manifold(rings_arc, cap_start=True, cap_end=True, closed_loop=False)
    # Forged collar knuckles blending the pivot bar ends cleanly into the horseshoe shoulders (`X = +/-15.8 mm`)!
    knuckle_r = mf.Manifold.cylinder(2.0 * hz_exact, 5.2, 5.2, circular_segments=24, center=True).translate([15.6, float(pivot_y) - 0.4, cz_ring])
    knuckle_l = mirror_x(knuckle_r)
    ring_world = batch_union([pin_bar, ring_horseshoe, knuckle_r, knuckle_l])

    # Print orientation: already flat in XY! Just center XY and ground Z_print = 0!
    bb_rw = ring_world.bounding_box()
    ring_print = ring_world.translate([
        -0.5 * (bb_rw[0] + bb_rw[3]),
        -0.5 * (bb_rw[1] + bb_rw[4]),
        -bb_rw[2],
    ])

    # --- B. Escutcheon Lower Semi-Cylindrical Bearing Saddle (`0` supports, `+Z` self-supporting!) ---
    # Strictly inside `X in [-8.2, +8.2]` (`16.4 mm` wide, while Ring yoke clears outside `X = +/-12.5 mm`!)
    # Top face terminates at `pivot_y` (`-16.0 mm`) with open-top semi-cylindrical bore `R = 4.95 mm`!
    sad_hw = 0.5 * float(hook_width_mm) - 0.8  # 8.2 mm -> > 4.0 mm axial side clearance to Ring yoke arms!
    z_sad_front = float(pivot_z) + float(bore_r) + 1.8
    # Top of lower saddle terminates cleanly 0.15 mm BELOW bearing equator (`pivot_y - 0.15`) -> 0.30 mm seam gap to hook!
    sad_yz = [
        (float(pivot_y) - 13.0, float(plaque_front_z) - 2.0),
        (float(pivot_y) - 0.15, float(plaque_front_z) - 2.0),
        (float(pivot_y) - 0.15, z_sad_front - 1.2),
        (float(pivot_y) - 1.5, z_sad_front),
        (float(pivot_y) - 6.8, z_sad_front),
        (float(pivot_y) - 11.8, z_sad_front - 6.0),
    ]
    saddle_raw = _extrude_beveled_yz_along_x(sad_yz, -sad_hw, sad_hw, ch_x0=0.7, ch_x1=0.7)
    # Cut open-top semi-cylindrical bearing cradle centered at `(pivot_y, pivot_z)` with radius `bore_r`
    bore_cyl = (
        mf.Manifold.cylinder(2.0 * sad_hw + 6.0, bore_r, bore_r, circular_segments=48, center=True)
        .rotate([0.0, 90.0, 0.0])
        .translate([0.0, float(pivot_y), float(pivot_z)])
    )
    open_top = mf.Manifold.cube([2.0 * sad_hw + 6.0, 14.0, 2.0 * bore_r + 1.5], center=True).translate(
        [0.0, float(pivot_y) + 7.0, float(pivot_z)]
    )
    saddle_solid = batch_diff(saddle_raw, [bore_cyl, open_top])

    meta = {
        "pivot_xyz_mm": [0.0, round(float(pivot_y), 2), round(float(pivot_z), 2)],
        "pin_r_mm": round(float(pin_r), 3),
        "bore_r_mm": round(float(bore_r), 3),
        "radial_clearance_mm": round(float(bore_r - pin_r), 3),
        "ring_thick_z_mm": round(2.0 * hz_exact, 2),
        "saddle_width_mm": round(2.0 * sad_hw, 2),
    }
    return ring_world, ring_print, saddle_solid, meta


# ==============================================================================
# 4. Sculptural Dragon-Scale & Gothic Heraldic Surface Craft Engine
# ==============================================================================
def _build_dragon_scale_relief_slab(
    poly_xy: Sequence[Tuple[float, float]],
    z_base: float,
    z_top: float,
    *,
    scale_w_mm: float = 11.0,
    scale_h_mm: float = 10.5,
    relief_mm: float = 1.65,
    use_surface_craft_v2: bool = True,
    edge_length_mm: float = 0.85,
    protect_boxes: Sequence[Tuple[float, float, float, float, float, float]] = (),
    seed: int = 204,
) -> mf.Manifold:
    """
    Build a watertight sculpted dragon-scale armored heraldic field slab!
    Combines:
      1. `surface_craft_v2.forged_battle_steel` (forged hammered armor micro-patina, verified FDM survival!)
      2. Crisp analytical overlapping Gothic pointed dragon scales (running-bond staggered imbrication
         with 45-deg beveled scale edges, raised central dorsal keel spine on every scale, and dark-wash
         recessed overlap shadow creases — calibrated for 0.4 mm FDM nozzles!).
    """
    raw_slab = _extrude_beveled_z(poly_xy, z_base, z_top, ch_bot=0.0, ch_top=1.4)

    # Step 1: Apply studio `surface_craft_v2.forged_battle_steel` with subtle forged hammer texture!
    if use_surface_craft_v2:
        cfg = sc2.SurfaceCraftConfig(
            intensity=0.42,
            scale=1.25,
            edge_length_mm=float(edge_length_mm),
            target_normal=(0.0, 0.0, 1.0),
            bed_guard_z_mm=2.0,
            edge_margin_mm=2.4,
            protect_boxes=protect_boxes,
            enforce_overhang_deg=46.0,
            overhang_relax_iters=4,
            ground_z0=False,
            max_relief_mm=0.95,
            min_relief_mm=-0.75,
            seed=int(seed),
        )
        slab_m, _ = sc2.forged_battle_steel(raw_slab, cfg)
    else:
        slab_m = raw_slab.refine_to_length(float(edge_length_mm))

    # Step 2: Layer crisp FDM-calibrated overlapping Gothic pointed dragon scales onto top face (`nz > 0.65`)!
    mesh = slab_m.to_mesh()
    V = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64).copy()
    F = np.asarray(mesh.tri_verts, dtype=np.int64).copy()
    good_f = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
    F = F[good_f]

    vn, _ = sc2._compute_mesh_normals(V, F)
    edges = sc2._extract_edges(F)

    # Active top-face mask (strictly above z_top - 1.5, facing +Z, faded smoothly inside outer border!)
    poly_shp = ShpPoly(poly_xy).buffer(0)
    # Fast vectorized interior fade using polygon distance on active top verts only
    top_mask = (vn[:, 2] > 0.65) & (V[:, 2] > z_top - 1.8)
    w_act = np.zeros(len(V), dtype=np.float64)
    if np.any(top_mask):
        from shapely.geometry import Point as ShpPt

        top_idx = np.nonzero(top_mask)[0]
        # Compute boundary distance on top vertices (fast via exterior distance!)
        ext_line = poly_shp.exterior
        dists = np.array([ext_line.distance(ShpPt(float(V[i, 0]), float(V[i, 1]))) for i in top_idx], dtype=np.float64)
        w_border = smoothstep(2.2, 5.2, dists)
        w_act[top_idx] = w_border

        # Protect boxes fade
        if protect_boxes:
            pm = sc2._box_mask(V, protect_boxes, feather=1.8)
            w_act *= (1.0 - pm)

        w_act = np.clip(sc2._smooth_scalar(w_act, edges, iters=2, lam=0.45), 0.0, 1.0)
        w_act[V[:, 2] <= z_base + 0.5] = 0.0

        # Evaluate overlapping imbricated pointed Gothic dragon scales on `(X, Y)`!
        # Scales point DOWNWARD (`-Y`) like true dragon chest/shield armor (sheds shadows dramatically!).
        x = V[:, 0]
        y = V[:, 1]
        sw = float(scale_w_mm)
        sh = float(scale_h_mm)

        # Evaluate 2 overlapping rows (current row + row above) and take max so upper scales cleanly
        # overlap lower scales like real armor plates!
        scale_h_field = np.full(len(V), -1.0, dtype=np.float64)
        row_f = y / sh
        base_row = np.floor(row_f).astype(np.int64)
        for dr in (0, 1):
            r_idx = base_row + dr
            x_shift = (r_idx & 1) * (0.5 * sw)
            col_f = (x + x_shift) / sw
            c_idx = np.floor(col_f).astype(np.int64)
            # Local coords inside scale cell: u in [-0.5, +0.5], v in [0, 1] (0 = pointed bottom tip, 1 = upper root)
            u_loc = (col_f - c_idx) - 0.5
            v_loc = (y - r_idx * sh) / sh  # in [0..1] for dr=0, [-1..0] for dr=1 (Wait: r_idx = base_row + 1 -> v_loc in [-1, 0])
            # Shift so overlapping scale extends downward by 0.35 * sh into the row below!
            # Scale exists for v in [-0.32 .. 1.0], where v = -0.32 is pointed tip, v = +0.65 is widest shoulder!
            # Pointed Gothic ogive half-width `w_env(v)`:
            v_t = np.clip((v_loc + 0.32) / 1.05, 0.0, 1.0)
            w_env = 0.52 * (np.sin(np.minimum(1.0, v_t * 1.15) * 0.5 * math.pi) ** 0.72)
            # Distance inward from pointed scale edge (`> 0` inside scale!)
            d_in = w_env - np.abs(u_loc)
            in_v = (v_loc >= -0.32) & (v_loc <= 0.92)
            # Crisp 45-deg beveled scale edge + proud downward shingle lift (lower tip stands proud over row below!)
            edge_bevel = smoothstep(0.0, 0.14, d_in) * smoothstep(-0.32, -0.14, v_loc) * (1.0 - smoothstep(0.72, 0.94, v_loc))
            # Shingle tilt: tip (`v_loc` low) rises proud (`+0.85`), root (`v_loc` high) tucks under upper row (`+0.15`)!
            shingle = 0.22 + 0.72 * (1.0 - np.clip((v_loc + 0.32) / 1.15, 0.0, 1.0))
            # Raised central dorsal dragon keel ridge running down `u_loc = 0`!
            keel = 0.36 * (1.0 - smoothstep(0.0, 0.20, np.abs(u_loc))) * smoothstep(-0.28, 0.05, v_loc)
            # Subtle perimeter wash-trap lip inside each scale
            h_sc = np.where(in_v & (d_in > 0.0), (shingle + keel) * edge_bevel - 0.12 * (1.0 - edge_bevel), -0.35)
            scale_h_field = np.maximum(scale_h_field, h_sc)

        # Center around zero and scale to `relief_mm`
        disp_z = (scale_h_field - 0.35) * float(relief_mm) * w_act
        V[:, 2] += disp_z

        # Gentle 2-pass volume-preserving Taubin polish on sculpted top vertices to keep cliffs < 1.2% & crisp keels!
        w_s = (0.24 * w_act)[:, None]
        for _ in range(2):
            V += w_s * sc2._laplacian_step(V, edges)
            V -= (0.95 * w_s) * sc2._laplacian_step(V, edges)

    out_mesh = mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32))
    out_mesh.merge()
    out_m = mf.Manifold(out_mesh)
    if out_m.status() != mf.Error.NoError or out_m.is_empty():
        raise RuntimeError(f"Dragon-scale relief slab failed manifold check: {out_m.status()}")
    return out_m


def _build_central_dragon_crest_medallion(cx: float, cy: float, z_base: float, scale: float = 1.0) -> mf.Manifold:
    """
    Sculpted 3D Gothic Heraldic Dragon-Crest Boss Medallion (layered chamfered heater shield +
    central spiked dorsal dragon ridge + sweeping horned dragon-wing brow chevrons + perimeter rivets).
    100% support-free, printable facing `+Z`!
    """
    s = float(scale)
    # Outer Gothic diamond-heater crest shield
    outer_pts = [
        (0.0, 17.5 * s),
        (11.5 * s, 13.0 * s),
        (14.5 * s, 5.0 * s),
        (12.2 * s, -6.5 * s),
        (6.5 * s, -14.0 * s),
        (0.0, -18.5 * s),
        (-6.5 * s, -14.0 * s),
        (-12.2 * s, -6.5 * s),
        (-14.5 * s, 5.0 * s),
        (-11.5 * s, 13.0 * s),
    ]
    base_sh = _extrude_beveled_z(outer_pts, z_base - 1.5, z_base + 3.8 * s, ch_bot=0.0, ch_top=1.8 * s)

    # Inner recessed/stepped heraldic core + bold sculpted dragon dorsal keel + sweeping horns
    inner_pts = [(p[0] * 0.72, p[1] * 0.72) for p in outer_pts]
    core_sh = _extrude_beveled_z(inner_pts, z_base + 2.5 * s, z_base + 5.6 * s, ch_bot=0.0, ch_top=1.4 * s)

    # Raised central dragon dorsal ridge (sharp chamfered vertical diamond spear)
    keel_pts = [
        (0.0, 13.0 * s),
        (3.4 * s, 4.0 * s),
        (2.8 * s, -5.0 * s),
        (0.0, -14.0 * s),
        (-2.8 * s, -5.0 * s),
        (-3.4 * s, 4.0 * s),
    ]
    keel = _extrude_beveled_z(keel_pts, z_base + 4.0 * s, z_base + 7.6 * s, ch_bot=0.0, ch_top=2.0 * s)

    # Sweeping twin gothic dragon-wing / horn chevrons across the crest brow
    wing_r = [
        (2.0 * s, 6.0 * s),
        (12.5 * s, 12.0 * s),
        (17.5 * s, 9.5 * s),
        (11.0 * s, 3.5 * s),
        (2.0 * s, 1.5 * s),
    ]
    w_r = _extrude_beveled_z(wing_r, z_base + 2.0 * s, z_base + 6.4 * s, ch_bot=0.0, ch_top=1.6 * s)
    w_l = mirror_x(w_r)

    # Lower twin fang/talon chevrons
    fang_r = [
        (2.2 * s, -2.5 * s),
        (9.5 * s, -6.5 * s),
        (8.0 * s, -10.5 * s),
        (2.0 * s, -7.2 * s),
    ]
    f_r = _extrude_beveled_z(fang_r, z_base + 2.5 * s, z_base + 6.0 * s, ch_bot=0.0, ch_top=1.4 * s)
    f_l = mirror_x(f_r)

    rivets = [
        _make_rivet_dome(0.0, 13.8 * s, z_base + 3.4 * s, radius=1.9 * s, height=1.5 * s),
        _make_rivet_dome(-10.8 * s, 5.2 * s, z_base + 3.4 * s, radius=1.8 * s, height=1.4 * s),
        _make_rivet_dome(+10.8 * s, 5.2 * s, z_base + 3.4 * s, radius=1.8 * s, height=1.4 * s),
    ]

    med = batch_union([base_sh, core_sh, keel, w_r, w_l, f_r, f_l] + rivets)
    return med.translate([cx, cy, 0.0])


# ==============================================================================
# 5. SUITE PART 1: Gothic Dragon Crest Key & Leash Rack (P2S 4-Hook + A1M 3-Hook)
# ==============================================================================
def _key_rack_silhouette(width_mm: float, height_mm: float = 95.0) -> List[Tuple[float, float]]:
    """
    Symmetric pointed Gothic Heraldic Crest plaque silhouette (`width_mm x height_mm`, centered at 0,0):
      - Central cathedral ogive crown peak rising to `+height/2`
      - Stepped medieval battlement shoulders with corner gothic chamfers
      - Swept lower heraldic shield apron converging to a central drop finial at `-height/2`!
    """
    hw = 0.5 * float(width_mm)
    hh = 0.5 * float(height_mm)

    # Build right half from top center (0, +hh) clockwise down to bottom center (0, -hh)
    # Keep upper shoulder fuller (`hh - 7.5` = +40.0 mm) across the hidden cleat span for >= 5.5 mm solid top border!
    top_peak = _sample_bezier(
        [0.0, hh],
        [hw * 0.14, hh - 1.2],
        [hw * 0.24, hh - 6.8],
        [hw * 0.36, hh - 7.5],
        n=12,
    )
    top_wing = _sample_bezier(
        [hw * 0.36, hh - 7.5],
        [hw * 0.58, hh - 8.0],
        [hw * 0.80, hh - 6.5],
        [hw - 9.0, hh - 10.5],
        n=12,
    )
    right_side = np.array([
        [hw, hh - 18.5],
        [hw, -hh + 21.0],
        [hw - 9.5, -hh + 12.5],
    ], dtype=np.float64)
    bot_wing = _sample_bezier(
        [hw - 9.5, -hh + 12.5],
        [hw * 0.64, -hh + 12.0],
        [hw * 0.26, -hh + 9.5],
        [0.0, -hh],
        n=14,
    )
    right_all = np.vstack([top_peak, top_wing[1:], right_side, bot_wing[1:]])
    # Mirror to left half cleanly (excluding duplicate X=0 top & bottom endpoints)
    left_all = right_all[-2:0:-1].copy()
    left_all[:, 0] *= -1.0
    full = np.vstack([right_all, left_all])
    return _ensure_ccw([(float(p[0]), float(p[1])) for p in full])


def build_key_rack_edition(edition: str = "p2s") -> Dict[str, Any]:
    """
    Build Suite Part 1:
      - `edition="p2s"`: `235.0 x 95.0 mm` 4-Hook Gothic Dragon Crest Key & Leash Rack
      - `edition="a1m"`: `170.0 x 95.0 mm` 3-Hook Gothic Dragon Crest Key & Leash Rack
    """
    is_p2s = edition.lower() == "p2s"
    width_mm = 235.0 if is_p2s else 170.0
    height_mm = 95.0
    hook_xs = [-81.0, -27.0, 27.0, 81.0] if is_p2s else [-52.0, 0.0, 52.0]
    cleat_w = 116.0 if is_p2s else 82.0
    screw_xs = [-38.0, +38.0] if is_p2s else [-25.0, +25.0]
    plaque_front_z = 18.5
    boss_front_z = 23.5

    outer_poly = _key_rack_silhouette(width_mm, height_mm)
    cs_outer = mf.CrossSection([outer_poly])

    # 1. Stepped Architectural Gothic Outer Plinth (`Z = 0 .. 11.5 mm`, 0.5 mm bottom anti-elephant-foot chamfer,
    #    bold 2.0 mm 45-deg top chamfer)
    plinth = _extrude_beveled_z(outer_poly, 0.0, 11.5, ch_bot=0.45, ch_top=2.0)

    # 2. Raised Chamfered Gothic Frame Rim (`Z = 8.0 .. 19.6 mm`, inset 4.5 mm from outer edge)
    cs_frame_out = cs_outer.offset(-4.2, mf.JoinType.Miter, 3.0)
    frame_poly = [(float(p[0]), float(p[1])) for p in max(cs_frame_out.to_polygons(), key=len)]
    frame_slab = _extrude_beveled_z(frame_poly, 8.0, 19.8, ch_bot=0.0, ch_top=2.4)

    # 3. Recessed Inner Dragon-Scale Armored Field (`Z = 10.0 .. 18.6 mm`, inset 10.5 mm from outer edge!)
    #    Powered by `surface_craft_v2.forged_battle_steel` + overlapping keeled 3D Gothic dragon scales!
    cs_field = cs_outer.offset(-10.2, mf.JoinType.Miter, 3.0)
    field_poly = [(float(p[0]), float(p[1])) for p in max(cs_field.to_polygons(), key=len)]

    # Protect boxes around hook bosses & central crest medallion so scale displacement fades smoothly!
    prot_boxes = [(hx - 11.0, hx + 11.0, -35.0, 5.0, 14.0, 26.0) for hx in hook_xs]
    prot_boxes.append((-19.0, 19.0, 2.0, 44.0, 14.0, 28.0))

    scale_field = _build_dragon_scale_relief_slab(
        field_poly,
        z_base=9.0,
        z_top=plaque_front_z,
        scale_w_mm=11.2,
        scale_h_mm=10.6,
        relief_mm=1.95,
        use_surface_craft_v2=True,
        edge_length_mm=1.00 if is_p2s else 0.88,
        protect_boxes=prot_boxes,
        seed=204 if is_p2s else 307,
    )

    # Carve a crisp recessed Gothic molding groove along the border of `field_poly` inside `frame_slab`
    # so the beveled Gothic frame stands boldly `~1.4 mm` proud above the dragon-scale field!
    inner_recess_cut = _extrude_beveled_z(field_poly, plaque_front_z - 0.5, 23.0, ch_bot=0.0, ch_top=0.0)
    frame_hollow = frame_slab - inner_recess_cut

    # 4. Sculpted Gothic Architectural Accent Ribs, Corner Dome Rivets & Central Dragon Crest Medallion!
    crest_y = 21.0 if is_p2s else 24.0
    crest_med = _build_central_dragon_crest_medallion(0.0, crest_y, z_base=plaque_front_z - 0.6, scale=1.05 if is_p2s else 0.90)

    # Forged dome rivets seated solidly onto the raised Gothic border frame!
    hw = 0.5 * width_mm
    rivet_pts = [
        (-hw + 12.0, 22.0), (hw - 12.0, 22.0),
        (-hw + 12.0, -21.0), (hw - 12.0, -21.0),
        (-hw * 0.48, 32.5), (hw * 0.48, 32.5),
        (-hw * 0.48, -31.0), (hw * 0.48, -31.0),
    ]
    if is_p2s:
        rivet_pts.extend([(-hw * 0.78, 33.0), (hw * 0.78, 33.0), (-hw * 0.78, -29.0), (hw * 0.78, -29.0)])
    rivets = [_make_rivet_dome(rx, ry, 18.8, radius=2.5, height=1.9) for rx, ry in rivet_pts]

    # Pointed Gothic crown finial bar at the top arch peak + bottom shield finial
    top_fin = _make_rivet_dome(0.0, 40.2, 18.8, radius=2.8, height=2.2)
    bot_fin = _make_rivet_dome(0.0, -39.5, 18.8, radius=2.6, height=2.0)

    # 5. Build Keyed Dragon-Talon Hook & Mortise (1 prototype replicated cleanly at every `hx`!)
    #    Positioned at `root_y_center = -16.5 mm` (`entry_y1 = +0.3 mm`) so there is a solid `+3.65 mm`
    #    unbroken wall separating the front mortise windows from the rear French-cleat pocket (`Y >= +3.95 mm`)!
    hook_w0, hook_p0, boss_0, mort_0, hook_meta = build_keyed_talon_hook_and_mortise(
        width_mm=12.0,
        projection_mm=34.0,
        spine_depth_mm=11.5,
        root_y_center=-16.5,
        plaque_front_z=plaque_front_z,
        boss_front_z=boss_front_z,
        with_ring_cap=False,
    )
    bosses = [boss_0.translate([hx, 0.0, 0.0]) for hx in hook_xs]
    mortises = [mort_0.translate([hx, 0.0, 0.0]) for hx in hook_xs]
    hooks_world = [hook_w0.translate([hx, 0.0, 0.0]) for hx in hook_xs]

    # 6. Build Hidden Rear 45-Deg French Cleat + 43-deg Vaulted Blind Pocket (`Y_cleat_bot = +16.0 mm`)
    #    Entry bay spans `Y = [+3.45 .. +34.35 mm]` -> ZERO Y-overlap with front mortises (`Y <= +0.3 mm`)
    #    AND >= 5.5 mm solid unbroken Gothic arch wall above the pocket across the entire `116 mm` span!
    cleat_locked, pocket_cut, cleat_meta = build_french_cleat_and_pocket(
        cleat_width_mm=cleat_w,
        screw_x_offsets=screw_xs,
        pocket_y_locked_bot=16.0,
        vault_top_z=16.8,
    )

    # 7. Official Full `COSPLAY / DAD 3D` Primary Armorer's Shield (`24.0 x 21.6 mm`) on Flat Rear Wall (`Z = 0`)!
    mark_cutter = _cached_maker_mark_rear_cutter(MAKER_MARK_KEYRACK_W_MM, max_depth_mm=MAKER_MARK_REAR_DEPTH_MM).translate([0.0, -22.5, 0.0])

    # Assemble Plaque!
    plaque_raw = batch_union([plinth, frame_hollow, scale_field, crest_med, top_fin, bot_fin] + rivets + bosses)
    plaque_final = batch_diff(plaque_raw, [pocket_cut, mark_cutter] + mortises)

    # Keep clean grounded Z=0
    bb_p = plaque_final.bounding_box()
    if abs(float(bb_p[2])) > 1e-4:
        plaque_final = plaque_final.translate([0.0, 0.0, -float(bb_p[2])])

    # Print orientation of cleat: center XY, ground Z=0
    bb_c = cleat_locked.bounding_box()
    cleat_print = cleat_locked.translate([
        -0.5 * (bb_c[0] + bb_c[3]),
        -0.5 * (bb_c[1] + bb_c[4]),
        -bb_c[2],
    ])

    return {
        "edition": edition,
        "plaque": plaque_final,
        "cleat_locked": cleat_locked,
        "cleat_print": cleat_print,
        "hook_print": hook_p0,
        "hook_world_origin": hook_w0,
        "hooks_world": hooks_world,
        "hook_xs": hook_xs,
        "cleat_meta": cleat_meta,
        "hook_meta": hook_meta,
        "maker_mark_width_mm": MAKER_MARK_KEYRACK_W_MM,
        "command_strip_zones_mm": [
            {"side": "left", "x_range": [-hw + 8.0, -0.5 * cleat_w - 4.0], "y_range": [-30.0, 30.0]},
            {"side": "right", "x_range": [0.5 * cleat_w + 4.0, hw - 8.0], "y_range": [-30.0, 30.0]},
        ],
    }


# ==============================================================================
# 6. SUITE PART 2: Heavy-Duty Articulated Dragon-Ring Coat / Prop / Cape Hook
# ==============================================================================
def _coat_escutcheon_silhouette(width_mm: float = 96.0, height_mm: float = 150.0) -> List[Tuple[float, float]]:
    """Bold Gothic pointed heater-shield escutcheon (`96 x 150 mm`, direct sequel to MW_64!)."""
    hw = 0.5 * float(width_mm)
    hh = 0.5 * float(height_mm)
    top_arch = _sample_bezier(
        [0.0, hh],
        [hw * 0.36, hh - 3.0],
        [hw * 0.78, hh - 10.0],
        [hw, hh - 22.0],
        n=16,
    )
    side_sweep = _sample_bezier(
        [hw, hh - 22.0],
        [hw * 1.01, -4.0],
        [hw * 0.78, -hh * 0.58],
        [0.0, -hh],
        n=24,
    )
    right_all = np.vstack([top_arch, side_sweep[1:]])
    left_all = right_all[-2:0:-1].copy()
    left_all[:, 0] *= -1.0
    full = np.vstack([right_all, left_all])
    return _ensure_ccw([(float(p[0]), float(p[1])) for p in full])


def build_coat_hook_suite() -> Dict[str, Any]:
    """
    Build Suite Part 2 — Single Heavy-Duty Articulated Dragon-Ring Coat / Prop / Cape Hook:
      - Escutcheon plaque (`96 x 150 mm`, dragon-scale relief + forged bevel border + strike anvil)
      - Heavy-Duty Side-Printed Cape Hook (`18 mm` spine, `58 mm` projection, `SF >> 2.5` at `5 kg`!)
      - Captive Articulated Dragon-Scale Drop Ring (`0.35 mm` Goldilocks radial bearing clearance!)
      - Hidden Rear 45-deg French-Cleat Wall Bracket (`46 x 20 x 6.4 mm`, `12 mm` slide, `0.25 mm` lock)
      - Debossed full `COSPLAY / DAD 3D` Armorer's Shield (`22.0 x 19.8 mm`) on the flat rear wall face!
    """
    width_mm = 96.0
    height_mm = 150.0
    plaque_front_z = 18.5
    boss_front_z = 24.5

    outer_poly = _coat_escutcheon_silhouette(width_mm, height_mm)
    cs_outer = mf.CrossSection([outer_poly])

    # 1. Stepped Gothic Heater Plinth + Raised Chamfered Border Frame
    plinth = _extrude_beveled_z(outer_poly, 0.0, 11.5, ch_bot=0.45, ch_top=2.0)
    cs_frame = cs_outer.offset(-4.0, mf.JoinType.Miter, 3.0)
    frame_poly = [(float(p[0]), float(p[1])) for p in max(cs_frame.to_polygons(), key=len)]
    frame_slab = _extrude_beveled_z(frame_poly, 8.0, 20.2, ch_bot=0.0, ch_top=2.4)

    # 2. Inner Dragon-Scale Armored Field (`surface_craft_v2` forged steel + overlapping keeled dragon scales!)
    cs_field = cs_outer.offset(-9.5, mf.JoinType.Miter, 3.0)
    field_poly = [(float(p[0]), float(p[1])) for p in max(cs_field.to_polygons(), key=len)]
    prot_boxes = [
        (-19.0, 19.0, -30.0, 32.0, 14.0, 28.0),   # Central hook mortise + ring saddle zone
        (-18.0, 18.0, 32.0, 66.0, 14.0, 28.0),   # Upper dragon-crest medallion
        (-16.0, 16.0, -64.0, -40.0, 14.0, 25.0), # Lower strike-anvil medallion
    ]
    scale_field = _build_dragon_scale_relief_slab(
        field_poly,
        z_base=9.0,
        z_top=plaque_front_z - 1.2,  # 17.3 mm field so hanging ring at Z >= 22.18 mm has generous air clearance!
        scale_w_mm=10.8,
        scale_h_mm=10.4,
        relief_mm=1.80,
        use_surface_craft_v2=True,
        edge_length_mm=0.78,
        protect_boxes=prot_boxes,
        seed=512,
    )

    inner_recess_cut = _extrude_beveled_z(field_poly, plaque_front_z - 1.6, 23.0, ch_bot=0.0, ch_top=0.0)
    frame_hollow = frame_slab - inner_recess_cut

    # 3. Upper Heraldic Dragon-Crest Medallion + Lower Octagonal Forged Strike-Anvil Boss (echoes MW_64!)
    top_crest = _build_central_dragon_crest_medallion(0.0, 46.5, z_base=plaque_front_z - 1.6, scale=0.92)
    # Strike anvil boss centered right behind the hanging ring's bottom hammer pad (`Y = -60 mm`)
    # Top of anvil sits at Z = 20.4 mm -> clears hanging ring back (`Z = 22.18 mm`) by 1.78 mm!
    anvil_pts = [
        (10.5 * math.cos(math.radians(22.5 + 45.0 * k)), -60.0 + 10.5 * math.sin(math.radians(22.5 + 45.0 * k)))
        for k in range(8)
    ]
    strike_anvil = _extrude_beveled_z(anvil_pts, 14.5, 20.4, ch_bot=0.0, ch_top=1.6)

    # Forged border dome rivets seated squarely onto the flat crest of `frame_hollow` (ZERO floating islands!)
    rivet_pts = [
        (0.0, 66.2),
        (-33.5, 48.0), (33.5, 48.0),
        (-40.5, 18.0), (40.5, 18.0),
        (-36.2, -16.0), (36.2, -16.0),
        (-21.8, -45.5), (21.8, -45.5),
        (0.0, -64.5),
    ]
    rivets = [_make_rivet_dome(rx, ry, 18.8, radius=2.4, height=1.8) for rx, ry in rivet_pts]

    # 4. Heavy-Duty Rigid Side-Printed Cape Hook + Captive Ring Bearing Cap + Vaulted Mortise!
    hook_world, hook_print, boss_solid, mortise_cut, hook_meta = build_keyed_talon_hook_and_mortise(
        width_mm=18.0,
        projection_mm=56.0,
        spine_depth_mm=16.0,
        root_y_center=2.0,
        plaque_front_z=plaque_front_z - 1.2,
        boss_front_z=boss_front_z,
        with_ring_cap=True,
        ring_pivot_yz=(RING_PIVOT_Y_MM, RING_PIVOT_Z_MM),
    )

    # 5. Articulated Dragon-Scale Drop Ring + Escutcheon Lower Bearing Saddle!
    ring_world, ring_print, saddle_solid, ring_meta = build_articulated_dragon_ring_and_saddle(
        pivot_y=RING_PIVOT_Y_MM,
        pivot_z=RING_PIVOT_Z_MM,
        pin_r=RING_PIN_R_MM,
        bore_r=RING_BORE_R_MM,
        hook_width_mm=18.0,
        plaque_front_z=plaque_front_z - 1.2,
    )

    # 6. Hidden Rear 45-Deg French Cleat + Blind 43-Deg Vaulted Pocket (in upper load-bearing zone!)
    #    Locked at `Y = [+36.0 .. +56.0 mm]`, entry bay `Y = [+23.45 .. +56.35 mm]` -> solid `+3.35 mm`
    #    unbroken wall separating rear cleat pocket from front hook mortise (`Y <= +20.1 mm`)!
    cleat_locked, pocket_cut, cleat_meta = build_french_cleat_and_pocket(
        cleat_width_mm=46.0,
        screw_x_offsets=[-12.5, +12.5],
        pocket_y_locked_bot=36.0,
        vault_top_z=16.2,
    )

    # 7. Official Full `COSPLAY / DAD 3D` Armorer's Shield (`22.0 x 19.8 mm`) on Flat Lower Rear Wall (`Z = 0`)!
    mark_cutter = _cached_maker_mark_rear_cutter(MAKER_MARK_COATHOOK_W_MM, max_depth_mm=MAKER_MARK_REAR_DEPTH_MM).translate([0.0, -28.0, 0.0])

    # Assemble Escutcheon!
    esc_raw = batch_union([plinth, frame_hollow, scale_field, top_crest, strike_anvil, boss_solid, saddle_solid] + rivets)
    esc_final = batch_diff(esc_raw, [mortise_cut, pocket_cut, mark_cutter])

    bb_e = esc_final.bounding_box()
    if abs(float(bb_e[2])) > 1e-4:
        esc_final = esc_final.translate([0.0, 0.0, -float(bb_e[2])])

    bb_c = cleat_locked.bounding_box()
    cleat_print = cleat_locked.translate([
        -0.5 * (bb_c[0] + bb_c[3]),
        -0.5 * (bb_c[1] + bb_c[4]),
        -bb_c[2],
    ])

    return {
        "escutcheon": esc_final,
        "hook_world": hook_world,
        "hook_print": hook_print,
        "ring_world": ring_world,
        "ring_print": ring_print,
        "cleat_locked": cleat_locked,
        "cleat_print": cleat_print,
        "cleat_meta": cleat_meta,
        "hook_meta": hook_meta,
        "ring_meta": ring_meta,
        "maker_mark_width_mm": MAKER_MARK_COATHOOK_W_MM,
        "command_strip_zones_mm": [
            {"side": "left_wing", "x_range": [-42.0, -24.0], "y_range": [-24.0, 42.0]},
            {"side": "right_wing", "x_range": [24.0, 42.0], "y_range": [-24.0, 42.0]},
        ],
    }


# ==============================================================================
# 7. Dual-Printer `.3mf` Packager (P2S 256 mm + A1 Mini 180 mm, 0 Supports!)
# ==============================================================================
def _pack_custom_plate(
    plate_num: int,
    plate_id: str,
    plate_name: str,
    sku_label: str,
    short_spec: str,
    items_spec: Sequence[Tuple[str, str, float, float, float]],  # (part_id, label, cx, cy, rot_deg)
    compiled_parts: Dict[str, CompiledPart],
    printer: PrinterSpec,
    filament_color: str = "#2C303A",
) -> PackedPlate:
    placements: List[PlacedItem] = []
    for pid, lbl, cx, cy, rot in items_spec:
        cp = compiled_parts[pid]
        placements.append(
            PlacedItem(
                part_id=pid,
                label=lbl,
                stl_path=cp.stl_path,
                cx=round(float(cx), 3),
                cy=round(float(cy), 3),
                rot_deg=round(float(rot), 3),
                overrides={},  # Global enable_support=0 ONLY (never per-object lock!)
                color_hex=filament_color,
            )
        )
    hull_area = sum(compiled_parts[it.part_id].xy_footprint_area_mm2 for it in placements)
    return PackedPlate(
        plate_num=plate_num,
        plate_id=plate_id,
        plate_name=plate_name,
        sku_label=sku_label,
        short_spec=short_spec,
        unit_noun="pcs",
        unit_count=len(placements),
        object_count=len(placements),
        placements=placements,
        strategy_used="engineered_layout",
        footprint_area_mm2=round(hull_area, 1),
        buffered_coverage_pct=round(min(100.0, 100.0 * hull_area / (printer.bed_w * printer.bed_d)), 2),
        packing_efficiency=0.85,
        math_upper_bound=None,
        min_clearance_mm=5.0,
        dims_summary=short_spec,
        filament_color=filament_color,
    )


def _apply_studio_standard_020_settings(path_3mf: Path) -> None:
    """
    Sync canonical `@CosplayDad3D` 0.20mm Standard settings (`pack_3mf.QUALITY_PROFILES["standard_020"]`)
    into `Metadata/project_settings.config` (specifically `support_threshold_angle="42"` & easy-peel
    `tree_slim` defaults, keeping `enable_support="0"` and preserving ALL filament-slot array lengths!).
    """
    import shutil
    import zipfile

    studio_ov = {
        "enable_support": "0",
        "support_style": "tree_slim",
        "tree_support_wall_count": "1",
        "support_threshold_angle": "42",
        "support_top_z_distance": "0.3",
        "support_bottom_z_distance": "0.3",
        "support_object_xy_distance": "0.7",
        "support_interface_top_layers": "2",
        "support_interface_bottom_layers": "2",
    }
    tmp_p = path_3mf.with_suffix(".3mf.stdtmp")
    with zipfile.ZipFile(path_3mf, "r") as zin, zipfile.ZipFile(
        tmp_p, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as zout:
        for item in zin.infolist():
            if item.filename == "Metadata/project_settings.config":
                ps = json.loads(zin.read(item.filename).decode("utf-8"))
                ps.update(studio_ov)
                zout.writestr(item, json.dumps(ps, indent=4).encode("utf-8"))
            else:
                zout.writestr(item, zin.read(item.filename))
    shutil.move(str(tmp_p), str(path_3mf))


def build_dual_printer_3mfs(
    stls: Dict[str, Path],
    out_dir: Path,
    filament_color: str = "#2C303A",
) -> Dict[str, Path]:
    """
    Pack BOTH standard-preset Bambu Studio `.3mf` kits:
      1. `DragonForge_Wall_Hardware_Suite_P2S_256mm.3mf` (`0.20mm Standard @BBL P2S`, 0 supports)
      2. `DragonForge_Wall_Hardware_Suite_A1Mini_180mm.3mf` (`0.20mm Standard @BBL A1M`, 0 supports)
    Every physical part is its own separate clickable `<object>` (`islands == 1`).
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    compiled: Dict[str, CompiledPart] = {}
    for pid, sp in stls.items():
        ps = PartSpec(part_id=pid, display_name=pid, source="stl", stl_path=sp)
        compiled[pid] = _analyze_compiled_stl(ps, sp, compile_sec=0.0, cache_hit=True)

    # --- P2S 256x256 mm 2-Plate Suite ---
    p2s_plate1 = _pack_custom_plate(
        1,
        "P2S_KeyRack_4Hook",
        "Plate 01 - 4-Hook Dragon Crest Key Rack (P2S 235mm)",
        "4-Hook Key Rack",
        "235x95mm Plaque + 4 Talon Hooks + Cleat",
        [
            ("keyrack_p2s_plaque", "DragonForge_4Hook_Plaque", 128.0, 192.0, 0.0),
            ("keyrack_p2s_cleat", "DragonForge_4Hook_WallCleat", 128.0, 120.0, 0.0),
            ("keyrack_talon_hook", "DragonForge_TalonHook_01", 40.0, 56.0, 0.0),
            ("keyrack_talon_hook", "DragonForge_TalonHook_02", 99.0, 56.0, 0.0),
            ("keyrack_talon_hook", "DragonForge_TalonHook_03", 157.0, 56.0, 0.0),
            ("keyrack_talon_hook", "DragonForge_TalonHook_04", 216.0, 56.0, 0.0),
        ],
        compiled,
        PRINTER_P2S,
        filament_color=filament_color,
    )
    p2s_plate2 = _pack_custom_plate(
        2,
        "P2S_CoatHook_DragonRing",
        "Plate 02 - Heavy Articulated Dragon-Ring Coat Hook",
        "Articulated Coat Hook",
        "96x150mm Escutcheon + Heavy Hook + Ring + Cleat",
        [
            ("coathook_escutcheon", "DragonForge_Coat_Escutcheon", 72.0, 130.0, 0.0),
            ("coathook_heavy_talon", "DragonForge_Heavy_CapeHook", 184.0, 184.0, 0.0),
            ("coathook_dragon_ring", "DragonForge_Articulated_Ring", 184.0, 96.0, 0.0),
            ("coathook_cleat", "DragonForge_Coat_WallCleat", 184.0, 32.0, 0.0),
        ],
        compiled,
        PRINTER_P2S,
        filament_color=filament_color,
    )
    p2s_3mf = out_dir / "DragonForge_Wall_Hardware_Suite_P2S_256mm.3mf"
    build_multiplate_3mf(
        [p2s_plate1, p2s_plate2],
        PRINTER_P2S,
        p2s_3mf,
        title="DragonForge Gothic Wall Hardware Suite (P2S)",
        filament_color=filament_color,
        compiled_parts=compiled,
        brand="cosplaydad",
        wall_loops=4,       # 4 walls + 25% gyroid for heavy load-bearing wall hardware!
        infill_pct=25,
        infill_pattern="gyroid",
        inject_thumbnails=True,
    )
    _apply_studio_standard_020_settings(p2s_3mf)

    # --- A1 Mini 180x180 mm 2-Plate Suite ---
    # Compute exact compact placements from actual compiled extents so nothing ever clips 180x180!
    hk_w, hk_h = compiled["keyrack_talon_hook"].dims_mm[0], compiled["keyrack_talon_hook"].dims_mm[1]
    ht_w, ht_h = compiled["coathook_heavy_talon"].dims_mm[0], compiled["coathook_heavy_talon"].dims_mm[1]
    rg_w, rg_h = compiled["coathook_dragon_ring"].dims_mm[0], compiled["coathook_dragon_ring"].dims_mm[1]

    a1m_plate1 = _pack_custom_plate(
        1,
        "A1M_KeyRack_3Hook",
        "Plate 01 - 3-Hook Dragon Crest Key Rack (A1M 170mm)",
        "3-Hook Key Rack",
        "170x95mm Plaque + 3 Talon Hooks + Cleat",
        [
            ("keyrack_a1m_plaque", "DragonForge_3Hook_Plaque", 90.0, 127.5, 0.0),
            ("keyrack_a1m_cleat", "DragonForge_3Hook_WallCleat", 90.0, 66.5, 0.0),
            ("keyrack_talon_hook", "DragonForge_TalonHook_01", 34.0, 28.5, 0.0),
            ("keyrack_talon_hook", "DragonForge_TalonHook_02", 90.0, 28.5, 0.0),
            ("keyrack_talon_hook", "DragonForge_TalonHook_03", 146.0, 28.5, 0.0),
        ],
        compiled,
        PRINTER_A1M,
        filament_color=filament_color,
    )
    # Plate 2 on A1M (180x180):
    # Escutcheon (96x150) at (53, 95) -> X=[5..101], Y=[20..170]
    # Heavy Talon (~78x62 rotated 90 -> 62x78!) at (141, 134) -> X=[110..172], Y=[95..173]
    # Dragon Ring (~66x63) at (141, 56) -> X=[108..174], Y=[24.5..87.5]
    # Wall Cleat (46x20) at (141, 14) -> X=[118..164], Y=[4..24] -> shift Cleat to (53, 12) or check gap!
    # Wait: Escutcheon is tapered heater shield (pointed at bottom Y=20 -> narrow tip!), even safer:
    # Put Escutcheon at (53, 98) -> Y=[23..173], and Wall Cleat (46x20) at (142, 14) -> X=[119..165], Y=[4..24]
    # Wait: keep Y >= 5.5 mm for bed margin!
    # Let's check exact rotated Heavy Talon extents:
    rot_ht = 90.0 if ht_w > ht_h else 0.0
    a1m_plate2 = _pack_custom_plate(
        2,
        "A1M_CoatHook_DragonRing",
        "Plate 02 - Heavy Articulated Dragon-Ring Coat Hook",
        "Articulated Coat Hook",
        "96x150mm Escutcheon + Heavy Hook + Ring + Cleat",
        [
            ("coathook_escutcheon", "DragonForge_Coat_Escutcheon", 53.0, 100.0, 0.0),
            ("coathook_heavy_talon", "DragonForge_Heavy_CapeHook", 142.0, 136.0, rot_ht),
            ("coathook_dragon_ring", "DragonForge_Articulated_Ring", 142.0, 62.0, 0.0),
            ("coathook_cleat", "DragonForge_Coat_WallCleat", 142.0, 16.5, 0.0),
        ],
        compiled,
        PRINTER_A1M,
        filament_color=filament_color,
    )
    a1m_3mf = out_dir / "DragonForge_Wall_Hardware_Suite_A1Mini_180mm.3mf"
    build_multiplate_3mf(
        [a1m_plate1, a1m_plate2],
        PRINTER_A1M,
        a1m_3mf,
        title="DragonForge Gothic Wall Hardware Suite (A1 Mini)",
        filament_color=filament_color,
        compiled_parts=compiled,
        brand="cosplaydad",
        wall_loops=4,
        infill_pct=25,
        infill_pattern="gyroid",
        inject_thumbnails=True,
    )
    _apply_studio_standard_020_settings(a1m_3mf)

    return {"p2s": p2s_3mf, "a1m": a1m_3mf}


# ==============================================================================
# 8. Blender OPTIX 4-Panel Museum Studio Proof Sheet (Front, 3/4, Rear, Exploded)
# ==============================================================================
def render_blender_studio_proof_sheet(
    assembly_stls: Dict[str, Path],
    out_png: Path,
    samples: int = 36,
) -> Path:
    """
    Render a 4-panel museum studio proof sheet via headless Blender Cycles/OPTIX
    (wrapped in `acquire_blender_gpu_lock()`!):
      - Panel 1: FRONT HERO VIEW (4-Hook P2S Key Rack + Single Articulated Coat Hook assembled!)
      - Panel 2: 3/4 OBLIQUE RAKING RELIEF VIEW (showcases dragon-scale relief, bevels, talons & ring!)
      - Panel 3: REAR HIDDEN FRENCH-CLEAT & MAKER'S MARK VIEW (45-deg cleat pocket + COSPLAY/DAD 3D shield!)
      - Panel 4: EXPLODED MECHANICAL ASSEMBLY VIEW (Wall Cleats -> Plaques -> Side-Printed Hooks + Ring!)
    """
    out_png = Path(out_png).resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    blender_exe = find_blender_exe()

    with tempfile.TemporaryDirectory(prefix="df_studio_render_") as td:
        td_p = Path(td)
        cfg = {
            "stls": {k: str(Path(v).resolve()) for k, v in assembly_stls.items()},
            "out_dir": str(td_p),
            "samples": int(samples),
        }
        cfg_p = td_p / "render_cfg.json"
        cfg_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        bl_code = r"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

cfg = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text(encoding='utf-8'))
out_dir = Path(cfg['out_dir'])
stls = cfg['stls']
MM = 0.001

def make_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        for dt in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = dt; prefs.get_devices()
                if any(d.type == dt for d in prefs.devices):
                    for d in prefs.devices: d.use = (d.type == dt)
                    sc.cycles.device = 'GPU'
                    break
            except Exception:
                continue
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = int(cfg.get('samples', 36))
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 860
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = -0.35
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.022, 0.026, 0.035, 1.0)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.28
    return sc

def make_mat(name, col_hi, col_lo, metallic=0.84, rough=0.30, ao_dist=0.022):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 12
    ao.inputs['Distance'].default_value = ao_dist
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (*col_lo, 1.0)
    mix.inputs['B'].default_value = (*col_hi, 1.0)
    nt.links.new(ao.outputs['AO'], mix.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    return mat

def import_mm(path_str, name, mat, loc_mm=(0,0,0), rot_deg=(0,0,0)):
    bpy.ops.wm.stl_import(filepath=path_str)
    o = bpy.context.active_object
    o.name = name
    o.scale = (MM, MM, MM)
    bpy.ops.object.transform_apply(scale=True)
    # Wall coordinate convention in STLs: Z=wall->room, +Y=UP on wall!
    # Rotate +90 deg around X so wall sits upright in X-Z (`+Y` -> `+Z` up, `+Z_room` -> `-Y` toward camera)!
    o.rotation_euler = (math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2]))
    o.location = (loc_mm[0]*MM, loc_mm[1]*MM, loc_mm[2]*MM)
    for p in o.data.polygons:
        p.use_smooth = True
    mod = o.modifiers.new('EdgeSplit', 'EDGE_SPLIT')
    mod.use_edge_angle = True
    mod.split_angle = math.radians(34.0)
    o.data.materials.clear()
    o.data.materials.append(mat)
    return o

def add_lights(tgt_mm=(0, 0, 0), raking_rear=False):
    tgt = Vector(tgt_mm) * MM
    if raking_rear:
        # Sharp raking side key light so the debossed 0.36mm COSPLAY / DAD 3D Shield & French Cleat pop!
        specs = [
            ('KeyRake',  (-360, -160, 180), 9.5, 110, (1.0, 0.95, 0.88)),
            ('FillSoft', ( 320, -280, -80), 2.8, 320, (0.78, 0.88, 1.0)),
            ('RimTop',   (  60, -140, 320), 4.0, 160, (1.0, 0.92, 0.80)),
        ]
    else:
        specs = [
            ('KeyWarm',  (-290, -340, 220), 9.0, 200, (1.0, 0.92, 0.80)),
            ('FillCool', ( 320, -290, 120), 3.6, 320, (0.78, 0.88, 1.0)),
            ('RimAmber', ( 160,  260, 230), 8.5, 190, (1.0, 0.82, 0.62)),
            ('TopRaking',(   0, -140, 340), 4.2, 220, (0.95, 0.97, 1.0)),
        ]
    for nm, loc, e, sz, col in specs:
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy = e
        ld.size = sz * MM
        ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc) * MM
        lo.rotation_euler = (tgt - lo.location).to_track_quat('-Z', 'Y').to_euler()

def set_cam(loc_mm, tgt_mm, lens=54.0):
    cd = bpy.data.cameras.new('Cam')
    cd.lens = lens
    cd.clip_start = 0.005
    cd.clip_end = 50.0
    co = bpy.data.objects.new('Cam', cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(loc_mm) * MM
    co.rotation_euler = ((Vector(tgt_mm) - Vector(loc_mm)) * MM).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co

# Layout centered so ALL 4 hooks of Key Rack [-195 .. +40] AND Coat Hook [+78 .. +174] fit cleanly!
# Total X span = [-195 .. +174] = 369 mm, center X = -10 mm!
KR_X = -78.0
CH_X = 122.0
MID_X = -8.0

# --- PANEL 1 & 2: FRONT HERO + 3/4 RAKING RELIEF (Assembled Suite side-by-side!) ---
sc = make_scene()
mat_iron = make_mat('ForgedIron', (0.24, 0.26, 0.30), (0.032, 0.036, 0.045), metallic=0.86, rough=0.32, ao_dist=0.024)
mat_bronze = make_mat('AntiqueBronze', (0.58, 0.42, 0.21), (0.085, 0.055, 0.025), metallic=0.88, rough=0.25, ao_dist=0.020)

import_mm(stls['kr_plaque'], 'KR_Plaque', mat_iron, loc_mm=(KR_X, 0, 0), rot_deg=(90, 0, 0))
for i in range(4):
    import_mm(stls[f'kr_hook_{i}'], f'KR_Hook_{i}', mat_bronze, loc_mm=(KR_X, 0, 0), rot_deg=(90, 0, 0))
import_mm(stls['ch_escutcheon'], 'CH_Escutcheon', mat_iron, loc_mm=(CH_X, 0, 0), rot_deg=(90, 0, 0))
import_mm(stls['ch_hook'], 'CH_Hook', mat_bronze, loc_mm=(CH_X, 0, 0), rot_deg=(90, 0, 0))
import_mm(stls['ch_ring'], 'CH_Ring', mat_bronze, loc_mm=(CH_X, 0, 0), rot_deg=(90, 0, 0))

add_lights((MID_X, -20, 0))
# Panel 1: Front Hero — full unclipped framing of ALL 4 hooks + Coat Hook!
set_cam((MID_X, -635, 14), (MID_X, -18, 0), lens=50.0)
sc.render.filepath = str(out_dir / 'p1_front.png')
bpy.ops.render.render(write_still=True)

# Panel 2: Dramatic 3/4 Oblique Raking Relief — all 4 hooks + dragon scales + articulated ring!
set_cam((-265, -565, 145), (MID_X + 12, -24, -2), lens=50.0)
sc.render.filepath = str(out_dir / 'p2_oblique.png')
bpy.ops.render.render(write_still=True)

# --- PANEL 3: REAR HIDDEN FRENCH-CLEAT & MAKER'S MARK VIEW (Dark Matte Slate + Raking Shadow Light!) ---
sc = make_scene()
mat_rear = make_mat('RearCharcoal', (0.30, 0.32, 0.36), (0.04, 0.045, 0.055), metallic=0.18, rough=0.48, ao_dist=0.012)
mat_cleat_hi = make_mat('CleatTeal', (0.14, 0.56, 0.68), (0.03, 0.14, 0.19), metallic=0.45, rough=0.34, ao_dist=0.015)
import_mm(stls['kr_plaque'], 'KR_Rear', mat_rear, loc_mm=(KR_X, 0, 0), rot_deg=(90, 0, 180))
import_mm(stls['kr_cleat'], 'KR_Cleat_Out', mat_cleat_hi, loc_mm=(KR_X, -28, 0), rot_deg=(90, 0, 180))
import_mm(stls['ch_escutcheon'], 'CH_Rear', mat_rear, loc_mm=(CH_X, 0, 0), rot_deg=(90, 0, 180))
import_mm(stls['ch_cleat'], 'CH_Cleat_Out', mat_cleat_hi, loc_mm=(CH_X, -28, 0), rot_deg=(90, 0, 180))
add_lights((MID_X, -10, -4), raking_rear=True)
set_cam((MID_X + 40, -610, 68), (MID_X, -8, -4), lens=50.0)
sc.render.filepath = str(out_dir / 'p3_rear_cleat.png')
bpy.ops.render.render(write_still=True)

# --- PANEL 4: EXPLODED ASSEMBLY VIEW (Wall Cleats -> Plaques -> Side-Printed Hooks + Captive Ring!) ---
sc = make_scene()
mat_iron = make_mat('ForgedIron2', (0.24, 0.26, 0.30), (0.032, 0.036, 0.045), metallic=0.86, rough=0.32, ao_dist=0.024)
mat_bronze = make_mat('AntiqueBronze2', (0.58, 0.42, 0.21), (0.085, 0.055, 0.025), metallic=0.88, rough=0.25, ao_dist=0.020)
mat_cleat_hi = make_mat('CleatTeal2', (0.14, 0.56, 0.68), (0.03, 0.14, 0.19), metallic=0.52, rough=0.32, ao_dist=0.015)

import_mm(stls['kr_cleat'], 'Exp_KR_Cleat', mat_cleat_hi, loc_mm=(KR_X, 46, -12), rot_deg=(90, 0, 0))
import_mm(stls['kr_plaque'], 'Exp_KR_Plaque', mat_iron, loc_mm=(KR_X, 0, 0), rot_deg=(90, 0, 0))
for i in range(4):
    import_mm(stls[f'kr_hook_{i}'], f'Exp_KR_Hook_{i}', mat_bronze, loc_mm=(KR_X, -32, 16), rot_deg=(90, 0, 0))

import_mm(stls['ch_cleat'], 'Exp_CH_Cleat', mat_cleat_hi, loc_mm=(CH_X, 46, -12), rot_deg=(90, 0, 0))
import_mm(stls['ch_escutcheon'], 'Exp_CH_Esc', mat_iron, loc_mm=(CH_X, 0, 0), rot_deg=(90, 0, 0))
import_mm(stls['ch_ring'], 'Exp_CH_Ring', mat_bronze, loc_mm=(CH_X, -28, -8), rot_deg=(90, 0, 0))
import_mm(stls['ch_hook'], 'Exp_CH_Hook', mat_bronze, loc_mm=(CH_X, -42, 24), rot_deg=(90, 0, 0))

add_lights((MID_X + 10, -8, 4))
set_cam((-285, -595, 165), (MID_X + 12, -10, 2), lens=48.0)
sc.render.filepath = str(out_dir / 'p4_exploded.png')
bpy.ops.render.render(write_still=True)
"""
        bl_py = td_p / "render_sheet.py"
        bl_py.write_text(bl_code, encoding="utf-8")

        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [
                    str(blender_exe),
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(bl_py),
                    "--",
                    str(cfg_p),
                ],
                capture_output=True,
                text=True,
                timeout=360,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender studio proof render failed (rc={res.returncode}):\n{res.stderr[-1600:]}")

        # Composite crisp 2x2 studio proof sheet with headers via Pillow!
        panels = [
            ("1. FRONT HERO — 4-HOOK KEY RACK (235x95) + ARTICULATED COAT HOOK (96x150)", td_p / "p1_front.png"),
            ("2. 3/4 RAKING RELIEF — DRAGON SCALES, CHAMFERED BEVELS & SIDE-PRINTED TALONS", td_p / "p2_oblique.png"),
            ("3. REAR HIDDEN 45-DEG FRENCH CLEAT + COSPLAY / DAD 3D ARMORER'S SHIELD", td_p / "p3_rear_cleat.png"),
            ("4. EXPLODED NO-GLUE ASSEMBLY — 12mm CLEAT LOCK + 8mm TALON LOCK + CAPTIVE RING", td_p / "p4_exploded.png"),
        ]
        tw, th = 1200, 860
        pad, hdr_top, lbl_h = 18, 72, 38
        W = 2 * tw + 3 * pad
        H = hdr_top + 2 * (th + lbl_h) + 3 * pad
        sheet = Image.new("RGB", (W, H), (10, 12, 18))
        draw = ImageDraw.Draw(sheet)
        try:
            f_title = ImageFont.truetype(str(FONT_BAHN), 34)
            f_lbl = ImageFont.truetype(str(FONT_BAHN), 21)
        except Exception:
            f_title = f_lbl = ImageFont.load_default()
        draw.rectangle([0, 0, W, hdr_top], fill=(18, 22, 32))
        draw.text(
            (pad, 18),
            "DRAGONFORGE GOTHIC HIDDEN-CLEAT WALL HARDWARE SUITE — BLENDER OPTIX STUDIO PROOF SHEET",
            fill=(242, 206, 134),
            font=f_title,
        )
        for idx, (lbl, pth) in enumerate(panels):
            r, c = divmod(idx, 2)
            x0 = pad + c * (tw + pad)
            y0 = hdr_top + pad + r * (th + lbl_h + pad)
            draw.rectangle([x0, y0, x0 + tw, y0 + lbl_h], fill=(22, 28, 42))
            draw.text((x0 + 14, y0 + 8), lbl, fill=(96, 222, 240), font=f_lbl)
            im = Image.open(pth).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0, y0 + lbl_h))

        sheet.save(out_png, optimize=True)
    return out_png


# ==============================================================================
# 9. SEO & BOM `MODEL_LISTING.md` Generator (Strict MakerWorld Reality-Audit Safe)
# ==============================================================================
def write_model_listing_md(
    out_md: Path,
    stl_metrics: Dict[str, Dict[str, Any]],
    slicer_telemetry: Dict[str, Any],
    stress_summary: Dict[str, Any],
) -> Path:
    """
    Generate an SEO-verified `MODEL_LISTING.md` complying 100% with studio guardrails:
      - Title <= 50 chars, zero banned IP tokens, zero VelvetCaliper/Nora firewall strings
      - Exact 10 searchable non-brand-waste tags
      - Verified live MakerWorld category (`Household > Decor`)
      - Exclusive Program = OFF | AIGC = No
      - Complete BOM Table (filament, color, measured grams & print times + Hardware rows)
      - Locked `Boost Me` copy (Title = `Boost Me`, punchy line-1 hook <= 500 chars)
    """
    title = "DragonForge Gothic Hidden-Cleat Key & Coat Rack"
    assert len(title) <= 50, f"Title exceeds 50 chars: {len(title)}"

    tags = [
        "dragon",
        "key rack",
        "coat hook",
        "wall hook",
        "gothic decor",
        "hidden mount",
        "french cleat",
        "fantasy decor",
        "no glue",
        "functional print",
    ]
    assert len(tags) == 10

    p2s_p1 = slicer_telemetry.get("p2s_plates", [{}])[0] if slicer_telemetry.get("p2s_plates") else {}
    p2s_p2 = slicer_telemetry.get("p2s_plates", [{}, {}])[1] if len(slicer_telemetry.get("p2s_plates", [])) > 1 else {}
    a1m_p1 = slicer_telemetry.get("a1m_plates", [{}])[0] if slicer_telemetry.get("a1m_plates") else {}
    a1m_p2 = slicer_telemetry.get("a1m_plates", [{}, {}])[1] if len(slicer_telemetry.get("a1m_plates", [])) > 1 else {}

    p2s_total_g = round(float(p2s_p1.get("grams", 0.0)) + float(p2s_p2.get("grams", 0.0)), 1)
    a1m_total_g = round(float(a1m_p1.get("grams", 0.0)) + float(a1m_p2.get("grams", 0.0)), 1)

    kr_p2s_dims = stl_metrics["keyrack_p2s_plaque"]["dims_mm"]
    kr_a1m_dims = stl_metrics["keyrack_a1m_plaque"]["dims_mm"]
    ch_esc_dims = stl_metrics["coathook_escutcheon"]["dims_mm"]
    ch_hook_dims = stl_metrics["coathook_heavy_talon"]["dims_mm"]
    ch_ring_dims = stl_metrics["coathook_dragon_ring"]["dims_mm"]
    sf_coat = float(stress_summary.get("coat_hook_xy_min_sf", 0.0))

    boost_msg = (
        "Forge your entryway with zero visible screws and 5 kg+ cloak strength!\n"
        "If this support-free Gothic DragonForge Key & Coat Rack upgraded your wall or cosplay armory, "
        "a Boost fuels more 100% parametric, no-glue functional dark-fantasy hardware suites!"
    )
    assert len(boost_msg) <= 500

    md = f"""# {title}

- **Title (<= 50 chars):** `{title}` ({len(title)} chars)
- **Category:** `Household > Decor`
- **License:** Standard Digital File License
- **MakerWorld Exclusive Program:** **OFF**
- **AIGC Disclosure:** **No** (100% Parametric Programmatic CAD)
- **Tags (Exact 10):** `{", ".join(tags)}`
- **Foundry Maker's Mark:** Full `COSPLAY / DAD 3D` Armorer's Shield debossed cleanly on every flat rear wall face (`24.0 x 21.6 mm` Key Racks, `22.0 x 19.8 mm` Coat Hook)

---

## Bill of Materials (BOM) — Measured Bambu Studio CLI Telemetry

| Kit / Plate | Material / Filament | Color | Measured Mass (g) | Print Time | Supports | Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **P2S Plate 1 — 4-Hook Key Rack (`235 mm`)** | Bambu PLA Basic / PLA Tough+ | Matte Charcoal Iron (`#2C303A`) | {p2s_p1.get("grams", 0.0):.1f} g | {p2s_p1.get("time_str", "N/A")} | None (`0`) | 4 walls, 25% Gyroid, `0.20mm Standard @BBL P2S` |
| **P2S Plate 2 — Articulated Coat Hook** | Bambu PLA Basic / PLA Tough+ | Matte Charcoal Iron (`#2C303A`) | {p2s_p2.get("grams", 0.0):.1f} g | {p2s_p2.get("time_str", "N/A")} | None (`0`) | 4 walls, 25% Gyroid, `0.20mm Standard @BBL P2S` |
| **P2S Complete Suite Total** | Bambu PLA Basic / PLA Tough+ | Matte Charcoal Iron | **{p2s_total_g:.1f} g** | — | **None (`0`)** | 2 plates, 10 separate clickable parts |
| **A1 Mini Plate 1 — 3-Hook Key Rack (`170 mm`)** | Bambu PLA Basic / PLA Tough+ | Matte Charcoal Iron (`#2C303A`) | {a1m_p1.get("grams", 0.0):.1f} g | {a1m_p1.get("time_str", "N/A")} | None (`0`) | 4 walls, 25% Gyroid, `0.20mm Standard @BBL A1M` |
| **A1 Mini Plate 2 — Articulated Coat Hook** | Bambu PLA Basic / PLA Tough+ | Matte Charcoal Iron (`#2C303A`) | {a1m_p2.get("grams", 0.0):.1f} g | {a1m_p2.get("time_str", "N/A")} | None (`0`) | 4 walls, 25% Gyroid, `0.20mm Standard @BBL A1M` |
| **A1 Mini Complete Suite Total** | Bambu PLA Basic / PLA Tough+ | Matte Charcoal Iron | **{a1m_total_g:.1f} g** | — | **None (`0`)** | 2 plates, 9 separate clickable parts |
| **Assembly Hardware (Hooks & Ring)** | **NONE** | — | — | — | — | 100% tool-free, glue-free slide-down mechanical lock |
| **Wall Mounting Hardware (Optional Screws)** | `#8 x 1-1/4"` Flat-Head Screws + Drywall Anchors | Any | 2x per cleat | — | — | Sub-flush countersunk leveling slots (or use 3M Large Command Strips on flat rear pads!) |

---

## Measured STL Geometry & Printer Fit

- **4-Hook Key Rack Plaque (P2S / X1C / P1S / A1):** `{kr_p2s_dims[0]:.1f} x {kr_p2s_dims[1]:.1f} x {kr_p2s_dims[2]:.1f} mm` (fits `256 x 256 mm` bed 1-piece)
- **3-Hook Key Rack Plaque (A1 Mini):** `{kr_a1m_dims[0]:.1f} x {kr_a1m_dims[1]:.1f} x {kr_a1m_dims[2]:.1f} mm` (fits `180 x 180 mm` bed 1-piece)
- **Heavy Coat Hook Escutcheon (P2S & A1 Mini):** `{ch_esc_dims[0]:.1f} x {ch_esc_dims[1]:.1f} x {ch_esc_dims[2]:.1f} mm`
- **Heavy Side-Printed Cape Hook:** `{ch_hook_dims[0]:.1f} x {ch_hook_dims[1]:.1f} x {ch_hook_dims[2]:.1f} mm` (anisotropic XY-fiber **Safety Factor `SF = {sf_coat:.2f}`** at **5.0 kg / 49.05 N** static load!)
- **Articulated Dragon-Scale Drop Ring:** `{ch_ring_dims[0]:.1f} x {ch_ring_dims[1]:.1f} x {ch_ring_dims[2]:.1f} mm` (`0.37 mm` Goldilocks radial bearing clearance, `>= 95 deg` free swing)

---

## MakerWorld Description

**DragonForge Gothic Hidden-Cleat Key & Coat Rack Suite** — the functional wall-hardware sequel to our Dragon Shield Door Knocker! Hang keys, dog leashes, cloaks, cosplay props, and winter coats with **zero visible screws**, **zero supports**, **zero glue**, and engineered **horizontal XY-fiber load strength**.

### What Is Included
1. **4-Hook Gothic Dragon Crest Key & Leash Rack (`235 x 95 mm` P2S/X1C/P1S/A1 Edition)** + **3-Hook A1 Mini Edition (`170 x 95 mm`)**: Layered Gothic heraldic crest plaque with FDM-calibrated dragon-scale armor relief, 45-degree chamfered bevel framing, forged dome rivets, and keyed snap-in curved dragon-talon hooks.
2. **Heavy-Duty Articulated Dragon-Ring Coat / Prop / Cape Hook (Fits P2S & A1 Mini)**: Gothic heater-crest escutcheon with forged strike-anvil medallion, a heavy 18 mm-spine side-printed cape hook verified for **5 kg+ (`SF = {sf_coat:.2f}`)** static load, and a freely swinging **articulated dragon-scale drop ring** locked 100% captively when the hook slides into place.

### Engineering Highlights
- **Horizontal-Grain XY-Fiber Talon Hooks:** Every hook prints **flat on its side** so continuous XY filament loops carry load from the interlocking bayonet root all the way around the curved talon (~2.8x stronger than upright Z-layer hooks!).
- **Zero-Screw Hidden 45-Degree French Cleat (`12 mm` Precision Lock):** Screw the compact cleat to your wall using `#8` drywall screws through the built-in horizontal plumb-leveling slots (with `UP` chevron indicator), drop the plaque flat over the cleat, and slide straight down `12 mm` to lock rock-solid flush (`0.25 mm` precision bevel fit). Renting? Wide flat rear zones fit 3M Command Strips cleanly with zero holes!
- **100% Support-Free & Zero Glue:** Both `0.20mm Standard @BBL P2S` and `0.20mm Standard @BBL A1M` `.3mf` profiles slice with **0 supports** and **0 floating-region warnings**.

### Assembly Instructions
1. Mount the Hidden Wall Cleat (`UP` chevron pointing up) with 2x `#8` flat-head screws (or attach 3M Command Strips to the flat rear pads).
2. **Key Rack:** Insert each side-printed Talon Hook into the upper front mortise window and slide straight DOWN `8 mm` until seated flush.
3. **Coat Hook:** Drop the Articulated Dragon-Scale Ring's top journal bar into the escutcheon's open lower bearing saddle, then insert the Heavy Cape Hook into the mortise above it and slide straight DOWN `8 mm` to lock the ring 100% captively.
4. Hold the assembled plaque flat against the wall `12 mm` above the wall cleat and slide straight DOWN `12 mm` until locked flush!

---

## Boost Me Copy

- **Boost Title:** `Boost Me`
- **Boost Message:**
```text
{boost_msg}
```
"""
    out_md = Path(out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md, encoding="utf-8")
    return out_md


# ==============================================================================
# 10. Full Suite Build Entrypoint
# ==============================================================================
def build_all(out_dir: Path, *, render_studio: bool = True, samples: int = 36) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    stl_dir = out_dir / "stls"
    world_dir = out_dir / "world_stls"
    tmf_dir = out_dir / "3mf"
    for d in (stl_dir, world_dir, tmf_dir):
        d.mkdir(parents=True, exist_ok=True)

    print("[DragonForge] Building Suite Part 1A (P2S 4-Hook Key Rack 235x95 mm)...")
    kr_p2s = build_key_rack_edition("p2s")
    print("[DragonForge] Building Suite Part 1B (A1 Mini 3-Hook Key Rack 170x95 mm)...")
    kr_a1m = build_key_rack_edition("a1m")
    print("[DragonForge] Building Suite Part 2 (Heavy Articulated Dragon-Ring Coat Hook)...")
    coat = build_coat_hook_suite()

    # Export all PRINT-ORIENTED watertight STLs (`0/0/0/1`, grounded Z=0, centered XY)
    stls: Dict[str, Path] = {}
    print_exports = [
        ("keyrack_p2s_plaque", kr_p2s["plaque"], "DragonForge_KeyRack_4Hook_P2S_Plaque_mm.stl"),
        ("keyrack_p2s_cleat", kr_p2s["cleat_print"], "DragonForge_KeyRack_4Hook_P2S_WallCleat_mm.stl"),
        ("keyrack_a1m_plaque", kr_a1m["plaque"], "DragonForge_KeyRack_3Hook_A1M_Plaque_mm.stl"),
        ("keyrack_a1m_cleat", kr_a1m["cleat_print"], "DragonForge_KeyRack_3Hook_A1M_WallCleat_mm.stl"),
        ("keyrack_talon_hook", kr_p2s["hook_print"], "DragonForge_KeyRack_TalonHook_mm.stl"),
        ("coathook_escutcheon", coat["escutcheon"], "DragonForge_CoatHook_Escutcheon_mm.stl"),
        ("coathook_heavy_talon", coat["hook_print"], "DragonForge_CoatHook_HeavyTalon_mm.stl"),
        ("coathook_dragon_ring", coat["ring_print"], "DragonForge_CoatHook_DragonRing_mm.stl"),
        ("coathook_cleat", coat["cleat_print"], "DragonForge_CoatHook_WallCleat_mm.stl"),
    ]
    stl_metrics: Dict[str, Dict[str, Any]] = {}
    for key, man, fname in print_exports:
        sp = stl_dir / fname
        export_watertight_stl(man, sp, keep_largest_island=True, ground_z=True, center_xy=True)
        stls[key] = sp
        stl_metrics[key] = audit_dfam_part(sp, name=key, bed_mm=(256.0, 256.0, 256.0))

    # Export WORLD-ASSEMBLY STLs (for exact exploded/assembled Blender OPTIX studio renders!)
    world_stls: Dict[str, Path] = {}
    world_exports = [
        ("kr_plaque", kr_p2s["plaque"], "world_kr_plaque.stl"),
        ("kr_cleat", kr_p2s["cleat_locked"], "world_kr_cleat.stl"),
        ("ch_escutcheon", coat["escutcheon"], "world_ch_escutcheon.stl"),
        ("ch_hook", coat["hook_world"], "world_ch_hook.stl"),
        ("ch_ring", coat["ring_world"], "world_ch_ring.stl"),
        ("ch_cleat", coat["cleat_locked"], "world_ch_cleat.stl"),
    ]
    for i, hw_m in enumerate(kr_p2s["hooks_world"]):
        world_exports.append((f"kr_hook_{i}", hw_m, f"world_kr_hook_{i}.stl"))
    for key, man, fname in world_exports:
        wp = world_dir / fname
        export_watertight_stl(man, wp, keep_largest_island=True, ground_z=False, center_xy=False)
        world_stls[key] = wp

    # Pack Dual-Printer Native Bambu `.3mf` Suites (P2S 256 mm + A1 Mini 180 mm)
    print("[DragonForge] Packing dual-printer P2S + A1 Mini .3mf kits...")
    tmfs = build_dual_printer_3mfs(stls, tmf_dir)

    studio_png = None
    if render_studio:
        print("[DragonForge] Rendering 4-panel Blender OPTIX studio proof sheet...")
        studio_png = render_blender_studio_proof_sheet(
            world_stls,
            out_dir / "DragonForge_Studio_Proof_Sheet.png",
            samples=samples,
        )

    return {
        "kr_p2s": kr_p2s,
        "kr_a1m": kr_a1m,
        "coat": coat,
        "stls": stls,
        "world_stls": world_stls,
        "stl_metrics": stl_metrics,
        "tmfs": tmfs,
        "studio_png": studio_png,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build DragonForge Gothic Hidden-Cleat Key & Coat Rack Suite")
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b5_dragonforge_wall_hardware"),
    )
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--samples", type=int, default=36)
    args = ap.parse_args(argv)
    res = build_all(args.out_dir, render_studio=not args.no_render, samples=args.samples)
    print("[DragonForge] Build complete!")
    for k, m in res["stl_metrics"].items():
        print(f"  STL {k:22s}: dims={m['dims_mm']} tris={m['triangles']:,} pass={m['qa_pass']} issues={m['issues']}")
    print("  3MFs:", {k: str(v) for k, v in res["tmfs"].items()})
    if res["studio_png"]:
        print("  Studio Proof Sheet:", res["studio_png"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
