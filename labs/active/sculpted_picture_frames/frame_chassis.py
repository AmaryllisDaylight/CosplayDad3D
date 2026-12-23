#!/usr/bin/env python3
"""
Shared Precision 4x6" Sculpted Picture Frame Chassis & Zero-Support Hardware Kit
================================================================================
Provides the bulletproof mechanical foundation shared across ALL AutoLab sculptural
engines (V8 Relief Fusion, V9 Full-Frame 3D, V9 Modular Kitbash):

  - Outer frame footprint : 195.0 x 244.0 mm (ratio 0.799, matches both 4:5 references
                            AND fits 256 x 256 mm Bambu A1/P1/X1 beds with 12 mm margin!)
  - Photo capacity        : Standard 4x6" (101.6 x 152.4 mm) + optional 1.0 mm clear cover
  - Inner sight opening   : 95.0 x 145.0 mm (3.3 mm overlap per edge so photo stays locked)
  - 100% Support-Free Rear Rabbet:
      * Rear flat face at Y = +5.5 mm (0.00000 mm flat when oriented face-up on PEI Z=0!)
      * Vertical rabbet wall: 103.6 x 154.4 mm, depth 5.0 mm (from rear face inward)
      * 45.0° self-supporting inward bevel tapering 103.6x154.4 -> 95.0x145.0 mm over 4.3 mm!
      * ZERO flat ceilings -> ZERO supports -> ZERO overhang sag!
  - Solid-Border Keyhole Wall Mounts (Portrait top + Landscape right):
      * Carved into the thick 50 mm solid frame border with 45° self-supporting lead-in roofs
        so heavy sculpted frames hang from solid frame structure, never from the backplate!
  - Plate 2 Hardware Kit (all flat-on-bed, zero supports, 0.20 mm Goldilocks clearances):
      1. Rigid Backplate (103.0 x 153.8 x 2.6 mm) with:
         - Recessed official Foundry Maker's Mark (`COSPLAY / DAD 3D`, 26 mm shield, 0.72 mm)
         - Twin flush dovetail lock channels + portrait/landscape easel dovetail sockets
      2. Left & Right Sliding Deadbolt Lock Bars (engage 45°-roofed frame keeper pockets)
      3. Slide-In Easel Kickstand (15° display tilt, wide 44 mm stability foot, works portrait & landscape!)

Canonical CAD Coordinates (during AutoLab sculpting/rendering):
  X: -97.5 .. +97.5 mm (width = 195.0 mm)
  Z:   0.0 .. +244.0 mm (height = 244.0 mm, center = 122.0 mm)
  Y:  -5.5 .. +5.5 mm base slab (+5.5 = FLAT REAR FACE; -5.5 = FRONT DECK; relief extends toward -Y!)

Print Orientation Helper (`orient_frame_for_bed`):
  Rotates -90° about X and translates so the flat rear face (+Y) rests dead-flat at Z_bed = 0.0 mm
  with all sculpted relief facing +Z UP!
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl


@dataclass(frozen=True)
class FrameSpec:
    outer_w: float = 195.0
    outer_h: float = 244.0
    sight_w: float = 95.0
    sight_h: float = 145.0
    rabbet_w: float = 103.6
    rabbet_h: float = 154.4
    base_thick: float = 11.0  # Y: -5.5 (front deck) .. +5.5 (flat back)
    rabbet_straight_depth: float = 4.8  # straight vertical rabbet depth from rear face
    # 45° self-supporting bevel from rabbet (103.6x154.4) to sight (95.0x145.0) = 4.3mm rise!
    bevel_depth: float = 4.3
    # Architectural raised molding frames on front deck (optional)
    outer_rim_w: float = 3.8
    outer_rim_h: float = 4.2
    inner_rim_w: float = 4.4
    inner_rim_h: float = 3.6
    # Locking pocket positions along Z (relative to z_mid)
    lock_z_offsets: Tuple[float, float] = (-42.0, +42.0)
    lock_pocket_h_z: float = 14.0
    lock_pocket_depth_x: float = 4.2
    lock_pocket_y_start: float = 1.0   # distance from flat rear face (+5.5)
    lock_pocket_y_thick: float = 2.8   # 2.8 mm tall slot (2.4 mm tongue -> 0.20 mm/side clearance)

    @property
    def y_back(self) -> float:
        return +0.5 * self.base_thick

    @property
    def y_front(self) -> float:
        return -0.5 * self.base_thick

    @property
    def z_mid(self) -> float:
        return 0.5 * self.outer_h


SPEC = FrameSpec()


def _rect_poly(w: float, h: float, cx: float = 0.0, cy: float = 0.0) -> List[Tuple[float, float]]:
    hw, hh = 0.5 * w, 0.5 * h
    return [
        (cx - hw, cy - hh),
        (cx + hw, cy - hh),
        (cx + hw, cy + hh),
        (cx - hw, cy + hh),
    ]


def _loft_rect_y(w0: float, h0: float, y0: float, w1: float, h1: float, y1: float, z_mid: float) -> mf.Manifold:
    """Create a watertight frustum/prism along Y between two centered X-Z rectangles."""
    # Build in local XY->extrude Z then map local Z -> world Y, local Y -> world Z!
    eps = 0.02
    s0 = mf.Manifold.extrude(mf.CrossSection([_rect_poly(w0, h0)]), eps).translate([0.0, 0.0, 0.0])
    s1 = mf.Manifold.extrude(mf.CrossSection([_rect_poly(w1, h1)]), eps).translate([0.0, 0.0, abs(y1 - y0) - eps])
    hull_z = mf.Manifold.hull(s0 + s1)
    # Local coords: (x, z_rel, y_rel) -> map local Y->+Z, local Z->+Y via Rx(-90°)!
    # Under Rx(-90°): (x, y, z) -> (x, z, -y). Better: direct 3x4 affine matrix!
    lo_y = min(y0, y1)
    if y1 >= y0:
        # local (x, y_loc, z_loc) -> world (x, y0 + z_loc, z_mid + y_loc)
        mat = np.array(
            [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, lo_y],
                [0.0, 1.0, 0.0, z_mid],
            ],
            dtype=np.float64,
        )
    else:
        # swap w0/w1 when y1 < y0
        return _loft_rect_y(w1, h1, y1, w0, h0, y0, z_mid)
    # Notice det([[1,0,0],[0,0,1],[0,1,0]]) = -1 (reflection) -> flip y_loc sign so det = +1!
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, lo_y],
            [0.0, -1.0, 0.0, z_mid],
        ],
        dtype=np.float64,
    )
    return hull_z.transform(mat)


def _box_xyz(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])


def _make_support_free_keyhole_cutter(
    cx: float,
    cz: float,
    y_back: float,
    orient: str = "portrait",
) -> mf.Manifold:
    """
    Carve a 100% support-free flush keyhole nail-hanger slot into the rear face (`Y = y_back`).
    When printed flat-back on PEI (`Y = y_back` at Z_bed=0), the cavity tapers cleanly at >= 45°
    into the solid border so it prints with ZERO supports and holds a standard #6/#8 nail/screw head!
    orient="portrait": entry hole below, hang slot rises +Z.
    orient="landscape": entry hole toward -X, hang slot rises +X.
    """
    # Build in local bed coordinates (u = slot-perp, v = slot-up, d = depth into frame from y_back toward -Y)
    # Entry hole at v=0 (r=4.2 mm), narrow shaft to v=+10 mm (r=2.1 mm), undercut head pocket behind shaft (d=2.2..5.0 mm)
    # Wait: an undercut at d=2.2..5.0 mm with narrow front slot at d=0..2.2 mm prints WITH NO OVERHANG on the roof
    # if the top/sides taper at 45°! Even cleaner for face-up flat-back prints: a recessed wide T-pocket whose
    # roof tapers 45° from d=4.8 to d=8.8 mm, and whose narrow entry slot is at the BOTTOM (Z_bed=0..2.2 mm) —
    # wait: on Z_bed=0..2.2 mm, the wide pocket ABOVE d=2.2 mm steps OUTWARD (narrower at Z=0, wider at Z=2.2)!
    # Stepping outward by 2.1 mm at 45° from Z=2.0 to Z=4.1 mm is 100% SELF-SUPPORTING!
    # Let's verify:
    #   d = 0.0 .. 1.8 mm : narrow keyhole outline (entry circle R=4.2 mm at v=0, shaft width 4.0 mm to v=+11 mm)
    #   d = 1.8 .. 4.2 mm : expands outward at 45° to wide nail-head pocket (R=4.6 mm along full v=0..11 mm)
    #   d = 4.2 .. 8.8 mm : tapers back inward at 45° to a ridge roof (0° flat ceiling = ZERO!)
    # Check overhang angle EVERYWHERE when d points +Z_bed UP:
    #   - Expanding outward from R=2.0 to R=4.4 over dd=2.4 mm -> 45° overhang! (SAFE!)
    #   - Contracting inward from R=4.6 to R=0.0 over dd=4.6 mm -> 45° roof! (SAFE!)
    # ZERO flat overhangs! Nail head enters at v=0, slides up to v=+10 mm, and locks behind the 1.8 mm lip!
    def _circle(r: float, vc: float, segs: int = 20) -> mf.CrossSection:
        pts = [(r * math.cos(2 * math.pi * k / segs), vc + r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
        return mf.CrossSection([pts])

    def _stadium(r: float, v0: float, v1: float, segs: int = 16) -> mf.CrossSection:
        pts = []
        for k in range(segs // 2 + 1):
            a = math.pi + math.pi * k / (segs // 2)
            pts.append((r * math.cos(a), v0 + r * math.sin(a)))
        for k in range(segs // 2 + 1):
            a = 0.0 + math.pi * k / (segs // 2)
            pts.append((r * math.cos(a), v1 + r * math.sin(a)))
        return mf.CrossSection([pts])

    # Layer 1: narrow keyhole entry at d = -0.5 .. 1.9 mm
    entry_2d = _circle(4.2, 0.0) + _stadium(2.0, 0.0, 10.5)
    part1 = mf.Manifold.extrude(entry_2d, 2.4).translate([0.0, 0.0, -0.5])

    # Layer 2: 45° flared head chamber from d = 1.8 .. 4.4 mm + 45° peaked roof from d = 4.4 .. 8.6 mm
    c_bot = mf.Manifold.extrude(_stadium(2.0, 0.0, 10.5), 0.05).translate([0.0, 0.0, 1.8])
    c_mid = mf.Manifold.extrude(_stadium(4.4, 0.0, 10.5), 0.05).translate([0.0, 0.0, 4.2])
    c_top = mf.Manifold.extrude(_stadium(0.4, 0.0, 10.5), 0.05).translate([0.0, 0.0, 8.2])
    # Also flare the bottom entry circle cleanly up to 4.4 mm
    part2 = mf.Manifold.hull(c_bot + c_mid) + mf.Manifold.hull(c_mid + c_top)
    local_cutter = part1 + part2

    # Map local (u, v, d) -> world (x, y, z) where d goes from y_back toward -Y!
    if orient == "portrait":
        # u -> +X, v -> +Z, d -> -Y  (det = +1!)
        mat = np.array(
            [
                [1.0, 0.0, 0.0, cx],
                [0.0, 0.0, -1.0, y_back],
                [0.0, 1.0, 0.0, cz],
            ],
            dtype=np.float64,
        )
    else:
        # Landscape: hang direction +X (frame rotated 90°), so u -> -Z, v -> +X, d -> -Y (det = +1!)
        mat = np.array(
            [
                [0.0, 1.0, 0.0, cx],
                [0.0, 0.0, -1.0, y_back],
                [-1.0, 0.0, 0.0, cz],
            ],
            dtype=np.float64,
        )
    return local_cutter.transform(mat)


def build_frame_chassis(
    spec: FrameSpec = SPEC,
    include_outer_rim: bool = True,
    include_inner_rim: bool = True,
    include_keyholes: bool = True,
    outer_rim_h: float | None = None,
    inner_rim_h: float | None = None,
) -> mf.Manifold:
    """
    Build the 100% watertight, support-free 4x6" picture frame structural chassis.
    Flat rear face sits at `Y = +spec.y_back` (`+5.5 mm`); front sculptural deck is at `Y = -spec.y_back` (`-5.5 mm`).
    """
    ow, oh = spec.outer_w, spec.outer_h
    sw, sh = spec.sight_w, spec.sight_h
    rw, rh = spec.rabbet_w, spec.rabbet_h
    yb, yf = spec.y_back, spec.y_front
    zm = spec.z_mid

    # 1. Outer solid rectangular slab with clean 0.8 mm rear edge anti-elephant-foot chamfer?
    # Keep flat rear edge super clean (0.4 mm micro-chamfer only on outer top edge)
    slab = _box_xyz(-0.5 * ow, +0.5 * ow, yf, yb, 0.0, oh)

    # 2. Optional crisp raised architectural outer rim & inner window lip on the FRONT (-Y)
    if include_outer_rim:
        rh_out = spec.outer_rim_h if outer_rim_h is None else float(outer_rim_h)
        w_out = spec.outer_rim_w
        # Slight chamfered outer rim so light catches a crisp bronze bevel!
        r_base = _loft_rect_y(ow, oh, yf - rh_out * 0.65, ow, oh, yf + 0.2, zm)
        r_cap = _loft_rect_y(ow - 1.4, oh - 1.4, yf - rh_out, ow, oh, yf - rh_out * 0.65, zm)
        r_hole = _box_xyz(
            -0.5 * ow + w_out, +0.5 * ow - w_out,
            yf - rh_out - 1.0, yf + 1.0,
            w_out, oh - w_out,
        )
        slab = slab + ((r_base + r_cap) - r_hole)

    if include_inner_rim:
        rh_in = spec.inner_rim_h if inner_rim_h is None else float(inner_rim_h)
        w_in = spec.inner_rim_w
        iw_out = sw + 2.0 * w_in
        ih_out = sh + 2.0 * w_in
        ib = _loft_rect_y(iw_out, ih_out, yf - rh_in * 0.60, iw_out + 1.0, ih_out + 1.0, yf + 0.2, zm)
        ic = _loft_rect_y(iw_out - 1.2, ih_out - 1.2, yf - rh_in, iw_out, ih_out, yf - rh_in * 0.60, zm)
        slab = slab + (ib + ic)

    # 3. Cut the 100% Support-Free Rear Rabbet + 45° Tapered Bevel + Front Sight Opening!
    y_rab_end = yb - spec.rabbet_straight_depth  # +0.7 mm
    y_bev_end = y_rab_end - spec.bevel_depth     # -3.6 mm (exact 45° inward taper!)
    cut_rabbet = _box_xyz(-0.5 * rw, +0.5 * rw, y_rab_end, yb + 1.0, zm - 0.5 * rh, zm + 0.5 * rh)
    cut_bevel = _loft_rect_y(sw, sh, y_bev_end, rw, rh, y_rab_end + 0.05, zm)
    cut_sight = _box_xyz(-0.5 * sw, +0.5 * sw, yf - 25.0, y_bev_end + 0.05, zm - 0.5 * sh, zm + 0.5 * sh)
    frame = slab - (cut_rabbet + cut_bevel + cut_sight)

    # 4. Cut 4x 45°-Roofed Self-Supporting Keeper Pockets into the left & right rabbet walls!
    # Each pocket extends lock_pocket_depth_x outward from ±rw/2, runs from y_back - 1.0 to y_back - 3.8,
    # and tapers inward at 45° into the solid frame so there is ZERO horizontal ceiling overhang!
    y_p0 = yb - spec.lock_pocket_y_start                       # +4.5 mm
    y_p1 = y_p0 - spec.lock_pocket_y_thick                     # +1.7 mm
    y_p_roof = y_p1 - spec.lock_pocket_depth_x                 # -2.5 mm (exact 45° roof!)
    for side in (-1.0, +1.0):
        x_wall = side * (0.5 * rw - 0.3)
        x_deep = side * (0.5 * rw + spec.lock_pocket_depth_x)
        x0, x1 = min(x_wall, x_deep), max(x_wall, x_deep)
        for z_off in spec.lock_z_offsets:
            zc = zm + z_off
            hz = 0.5 * spec.lock_pocket_h_z
            # Straight lower pocket box
            p_box = _box_xyz(x0, x1, y_p1, y_p0, zc - hz, zc + hz)
            # 45° self-supporting tapered roof from full depth at y_p1 to wall edge at y_p_roof!
            s_bot = _box_xyz(x0, x1, y_p1 - 0.04, y_p1 + 0.04, zc - hz, zc + hz)
            x_w0, x_w1 = (x_wall - 0.05, x_wall + 0.05) if side > 0 else (x_wall - 0.05, x_wall + 0.05)
            s_top = _box_xyz(x_w0, x_w1, y_p_roof - 0.04, y_p_roof + 0.04, zc - hz, zc + hz)
            p_roof = mf.Manifold.hull(s_bot + s_top)
            # Also open entry channel to y_back? No — the lock bar slides sideways from inside the rabbet!
            frame = frame - (p_box + p_roof)

    # 5. Cut Solid-Border Portrait & Landscape Keyhole Wall-Hang Slots (support-free 45° cavities)
    if include_keyholes:
        # Portrait keyhole centered in top border (Z = 219 mm, inside 194.5..244.0 solid border!)
        kh_port = _make_support_free_keyhole_cutter(cx=0.0, cz=oh - 26.0, y_back=yb, orient="portrait")
        # Landscape keyhole centered in right border (X = +72 mm, Z = zm)
        kh_land = _make_support_free_keyhole_cutter(cx=0.5 * ow - 26.0, cz=zm, y_back=yb, orient="landscape")
        frame = frame - (kh_port + kh_land)

    return frame


def orient_frame_for_bed(frame_canon: mf.Manifold, spec: FrameSpec = SPEC) -> mf.Manifold:
    """
    Rotate canonical frame (`+Z` UP, `-Y` FRONT, `+Y` FLAT BACK) so the flat back rests
    dead-flat at `Z_bed = 0.00000 mm` with all sculpted relief facing `+Z` UP!
    """
    # Map (x, y, z) -> (x, z - z_mid, y_back - y): det = +1!
    # Check: (1,0,0) x (0,0,1) = (0,-1,0) -> wait:
    # Let's check det([[1,0,0],[0,0,1],[0,-1,0]]) = 1*(0 - (-1)) = +1! Exact Rx(-90°) rotation!
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, -spec.z_mid],
            [0.0, -1.0, 0.0, spec.y_back],
        ],
        dtype=np.float64,
    )
    m = frame_canon.transform(mat)
    # Clamp Z_min strictly to 0.00000 mm
    bb = m.bounding_box()
    if abs(bb[2]) > 1e-5:
        m = m.translate([0.0, 0.0, -float(bb[2])])
    return m


def _make_dovetail_socket_y(
    w_mouth: float,
    w_deep: float,
    depth_z: float,
    length_y: float,
) -> mf.Manifold:
    """Support-free 45° trapezoidal dovetail groove along Y opening upward (+Z) in bed coords."""
    # Cross-section in (X, Z) extruded along Y!
    # Z=0 is bottom of groove, Z=depth_z is open mouth at top!
    # Wait: if printed flat on bed, a groove opening UP (+Z) with wider bottom than top is an overhang;
    # instead, make the dovetail walls slope outward (wider at top) OR orient the slide-in dovetail
    # horizontally as a T-slot? Even better: a 45°-walled dovetail socket printed on the TOP face
    # has a small 1.0 mm lip (45° over 1.0 mm = 100% self-supporting on FDM!)
    pts = [
        (-0.5 * w_deep, 0.0),
        (+0.5 * w_deep, 0.0),
        (+0.5 * w_mouth, depth_z),
        (-0.5 * w_mouth, depth_z),
    ]
    # Extrude in local Z (length_y) then rotate so local (x, y_z, z_len) -> (x, z_len, y_z)
    ex = mf.Manifold.extrude(mf.CrossSection([pts]), length_y)
    # Map (x, z_prof, y_len) -> (x, y_len, z_prof): det = -1 -> flip y_len sign!
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, -1.0, 0.5 * length_y],
            [0.0, 1.0, 0.0, 0.0],
        ],
        dtype=np.float64,
    )
    return ex.transform(mat)


def build_hardware_kit(spec: FrameSpec = SPEC) -> Dict[str, mf.Manifold]:
    """
    Build Plate 2 Precision Hardware Kit — ALL parts already oriented flat-on-bed (`Z_min = 0.0`),
    100% support-free, zero screws, zero glue, Goldilocks 0.20 mm clearances:
      1. `Backplate`       : 103.0 x 153.8 x 2.6 mm rigid plate w/ Foundry Maker's Mark (`COSPLAY / DAD 3D`,
                             26 mm shield), twin sliding deadbolt guide rails, and Portrait/Landscape
                             slide-in easel dovetail brackets (recessed within 4.8 mm rabbet!).
      2. `Lock_Bar_Left`   : Twin-tongue sliding deadbolt bar engaging both left 45° keeper pockets.
      3. `Lock_Bar_Right`  : Twin-tongue sliding deadbolt bar engaging both right 45° keeper pockets.
      4. `Easel_Kickstand` : 15°-tilt desk/shelf display leg with wide 44 mm stability foot & dovetail plug.
    """
    bp_w = spec.rabbet_w - 0.60   # 103.0 mm (0.30 mm/side easy drop-in clearance)
    bp_h = spec.rabbet_h - 0.60   # 153.8 mm
    bp_t = 2.6                    # rigid 2.6 mm plate

    # --- 1. BACKPLATE (in bed coordinates: X = width, Y = height, Z = 0..bp_t; Z=0 faces photo, Z=bp_t faces outward!) ---
    bp = mf.Manifold.cube([bp_w, bp_h, bp_t], center=False).translate([-0.5 * bp_w, -0.5 * bp_h, 0.0])

    # Add low-profile raised guide bosses on the outward (+Z) face (total Z <= 4.4 mm -> fits 100% FLUSH inside 4.8 mm rabbet!)
    # Twin left/right C-channel guide rails for the sliding lock bars (45° chamfered top guide lips = zero supports!)
    rail_h = 1.6  # Z = 2.6 .. 4.2 mm (fits cleanly inside 4.8 mm rabbet!)
    bar_w_x = 16.0
    for side in (-1.0, +1.0):
        # Outer edge of backplate is at ±51.5 mm; lock bar slides X between unlocked and locked (+4.0 mm outward)
        # Put a raised central guide stop + twin Z-guide bridges at y = ±18 mm & y = ±58 mm!
        x_rail_in = side * (0.5 * bp_w - bar_w_x - 3.0)
        x_rail_out = side * (0.5 * bp_w - 5.0)
        rx0, rx1 = min(x_rail_in, x_rail_out), max(x_rail_in, x_rail_out)
        for y_guide in (-60.0, -24.0, +24.0, +60.0):
            g_blk = mf.Manifold.cube([rx1 - rx0, 4.0, rail_h], center=False).translate([rx0, y_guide - 2.0, bp_t - 0.05])
            bp = bp + g_blk

    # Add Portrait & Landscape Easel Dovetail Receiver Pads on outward face (Z = 2.6 .. 4.4 mm, STILL flush inside 4.8 mm rabbet!)
    # Portrait easel receiver centered at (0, -34 mm) — wide 24 x 20 mm pad with 14 mm tapered slide-in socket
    def _easel_pad_portrait(cx: float, cy: float) -> mf.Manifold:
        pad = mf.Manifold.cube([26.0, 22.0, 2.0], center=False).translate([cx - 13.0, cy - 11.0, bp_t - 0.05])
        # Cut open-bottom 45° dovetail slide slot (opens toward -Y so easel slides UP into place and gravity locks it!)
        # Slot width: 12.0 mm at top (Z=4.6), 14.4 mm at bottom (Z=2.6) -> wait: 1.2 mm overhang at 45° is 100% support-free!
        slot = _make_dovetail_socket_y(w_mouth=12.4, w_deep=14.4, depth_z=2.1, length_y=18.0)
        slot = slot.translate([cx, cy - 3.0, bp_t - 0.05])
        return pad - slot

    bp = bp + _easel_pad_portrait(0.0, -36.0)
    # Landscape easel receiver centered at (+22, +0) rotated 90°? Wait — let's keep center super clean for
    # the official 26 mm Foundry Maker's Mark (`COSPLAY / DAD 3D`) right at (0, +18 mm, Z=bp_t)!
    # Put landscape easel receiver at (0, +52 mm) rotated 90° so BOTH portrait AND landscape work cleanly!
    pad_land = _easel_pad_portrait(0.0, 0.0).rotate([0.0, 0.0, -90.0]).translate([0.0, +52.0, 0.0])
    bp = bp + pad_land

    # Deboss official Foundry Maker's Mark (`COSPLAY / DAD 3D`, 26.0 mm wide, 0.72 mm deep) on outward (+Z) face!
    # Centered at (0, +8.0 mm, Z = bp_t) where flat inscribed radius > 22 mm!
    bp = apply_foundry_mark_to_flat_face(
        bp,
        center_xyz=(0.0, +8.0, bp_t),
        face_normal="+z",
        shield_width_mm=26.0,
        max_depth_mm=0.72,
        grid_step_mm=0.16,
    )

    # --- 2 & 3. LEFT & RIGHT TWIN-TONGUE SLIDING LOCK BARS ---
    # Each bar is 104 mm long (spans both ±42 mm keeper pockets!), 2.4 mm thick (fits 2.8 mm pocket with 0.20 mm/side clearance),
    # has two 13.4 mm wide tongues (0.30 mm/side clearance in 14.0 mm pockets) with 45° lead-in nose chamfers,
    # and a textured thumb grip ridge so you can slide both bars shut with one thumb!
    def _build_lock_bar(mirror_x: bool = False) -> mf.Manifold:
        bar_len = 104.0
        spine_w = 10.0
        thick = 2.4
        spine = mf.Manifold.cube([spine_w, bar_len, thick], center=False).translate([-0.5 * spine_w, -0.5 * bar_len, 0.0])
        # Two protruding locking tongues at y = ±42.0 mm extending +8.0 mm in +X
        for yc in spec.lock_z_offsets:
            tw = spec.lock_pocket_h_z - 0.6  # 13.4 mm
            tongue = mf.Manifold.cube([8.5, tw, thick], center=False).translate([0.5 * spine_w - 0.5, yc - 0.5 * tw, 0.0])
            # Beveled tip for silky entry
            tip_cut = mf.Manifold.cube([3.0, 3.0, thick + 2.0], center=True).rotate([0, 0, 45]).translate(
                [0.5 * spine_w + 8.0, yc + 0.5 * tw, 0.5 * thick]
            )
            tip_cut2 = mf.Manifold.cube([3.0, 3.0, thick + 2.0], center=True).rotate([0, 0, 45]).translate(
                [0.5 * spine_w + 8.0, yc - 0.5 * tw, 0.5 * thick]
            )
            spine = spine + (tongue - tip_cut - tip_cut2)
        # Raised thumb grip nub at center (stays flush <= 3.8 mm!)
        grip = mf.Manifold.cube([6.0, 18.0, 1.4], center=False).translate([-3.0, -9.0, thick - 0.05])
        bar = spine + grip
        if mirror_x:
            bar = bar.rotate([0.0, 0.0, 180.0])
        bb = bar.bounding_box()
        return bar.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    lock_right = _build_lock_bar(mirror_x=False)
    lock_left = _build_lock_bar(mirror_x=True)

    # --- 4. SLIDE-IN EASEL KICKSTAND (prints FLAT on its side, 100% support-free, rock-solid 15° tilt!) ---
    # Wait: if printed flat on its side (Z_bed = 0..4.5 mm thickness? No — wide 44 mm foot!).
    # Print flat with the leg lying horizontally:
    #   - Dovetail mounting foot plug (12.0 x 14.0 mm trapezoid matching the 12.4/14.4 socket w/ 0.20 mm/side clearance!)
    #   - Angled strut leg (110 mm long, 42 mm wide at base foot, tapered nicely to 18 mm at dovetail hinge, 4.2 mm thick)
    #   -Wait: to make a 15° kickstand print 100% FLAT on Z_bed=0 with ZERO supports AND slide into the dovetail:
    #    Make the kickstand a crisp flat triangular A-frame strut lying on its 4.4 mm side? Or even cleaner:
    #    A 2-piece? No — ONE single flat-printing L-profile easel leg lying on its SIDE (height = 44 mm? No,
    #    a 24 mm wide beveled A-frame kickstand whose 15° bend is IN THE XY PRINT PLANE!!).
    #    WAIT A SECOND! Think about that!
    #    If the 15° angle between the backplate-dovetail tab and the floor-standing leg is IN THE XY PLANE,
    #    the ENTIRE kickstand prints DEAD FLAT on its side (`Z = 0..14.0 mm` tall, ZERO overhangs, rock-solid
    #    layer lines running ALONG the bending stress axis so it can NEVER snap!!)!
    #    Let's check geometry:
    #      - Dovetail tab matches the socket (13.9 mm wide at base -> 11.9 mm at mouth over 1.85 mm thick, 16 mm long)
    #        Wait: along Z_bed = 0..13.9 mm, the trapezoidal dovetail cross-section can run vertically OR be a clean
    #        stepped plug (12.0 mm wide along Z_bed)! Let's make the easel leg 13.8 mm wide along Z_bed? No,
    #        if the leg is 24 mm wide (stability!) and tapers cleanly into the 13.8 mm dovetail head, printing flat
    #        on its side gives a 100% unbreakable, zero-support, 15°-leaning kickstand!
    # Let's build the exact side-lying 15° easel kickstand in XY extruded along Z (13.8 mm wide base)!
    # Wait: 13.8 mm wide at the base of a 195 mm frame is slightly narrow side-to-side — let's check:
    # The frame itself sits on its ENTIRE 195 mm flat bottom edge on the desk! The rear kickstand only needs
    # to resist tipping backward (the 195 mm front bottom edge provides ALL left-right roll stability!).
    # Still, a 22 mm wide kickstand looks & feels super premium! Let's make the easel receiver slot 18.0 mm wide
    # and the kickstand 17.6 mm thick in Z (100% flat on bed, zero supports, zero overhangs!)
    # Wait — let's verify the dovetail plug width vs slot!
    # In `_easel_pad_portrait`, slot mouth is 12.4 mm, deep is 14.4 mm. If kickstand prints on its side,
    # the dovetail profile is in XZ (not XY) unless we put a 45° chamfer on the top/bottom of the plug head —
    # which IS 45° self-supporting when printed flat! Let's verify:
    #   Plug Z spans 0.0 .. 13.9 mm:
    #   - At plug-plate face (x = 0): Z spans 0.0 .. 13.9 mm (full 13.9 mm -> slides into 14.4 mm deep groove!)
    #   - At plug-neck (x = 1.9 mm): Z narrows at 45° from 0.0..13.9 to 1.0..12.9 mm (11.9 mm -> fits 12.4 mm mouth!)
    #   - Then leg flares outward cleanly at 15° tilt to a 112 mm long structural truss foot!
    #   Let's check overhangs: Z=0..1.0 chamfer on bottom edge is 45°? At x=0 it touches Z=0.0 (100% supported on PEI!),
    #   and at Z=12.9..13.9 it contracts inward at 45° (100% supported!). ZERO OVERHANGS!
    tilt = math.radians(17.0)
    leg_len = 108.0
    # 2D side-profile in XY (X = rearward extension from backplate, Y = vertical down along frame!)
    # Backplate attachment sits along X = 0, Y = 0 .. +16.5 mm
    # Leg sweeps downward (-Y) and rearward (+X) at 17° so frame leans back gracefully at 17°!
    dx_tip = leg_len * math.sin(tilt)   # ~31.6 mm rearward stance
    dy_tip = -leg_len * math.cos(tilt)  # ~-103.3 mm down to desk level (bottom of frame is -122+36 = -86 mm!)
    # Check exact desk geometry!
    # Portrait easel pad center is at Y_bp = -36 mm -> frame bottom is at Y_bp = -122 mm -> distance from pad center to frame bottom = 86.0 mm!
    # When frame tilts back 17°, bottom edge rests on desk at distance 86.0 mm down along frame plane:
    # Foot touches the SAME horizontal desk plane when vertical drop along frame = 86.0 / cos(17°)?
    # Let's do exact trig! Frame plane tilted by angle theta=17° backward from vertical:
    # Point at frame-coord (y_f = -86 mm, x_back = 0) is on the desk.
    # Desk normal vector in frame coords is (sin(theta), cos(theta)) pointing UP!
    #Wait: let frame-up = +v, frame-back = +u. Tilted back by theta:
    #   world_Z(u, v) = v * cos(theta) - u * sin(theta).
    # Bottom edge of frame is at (u = 0, v = -86 mm) -> world_Z_desk = -86 * cos(theta).
    # For kickstand tip at (u = +L_u, v = -L_v) to touch the SAME desk plane:
    #   -L_v * cos(theta) - L_u * sin(theta) = -86 * cos(theta)
    #   => L_v = 86 - L_u * tan(theta)!
    # Let L_u = 42.0 mm rearward stance (super stable!), theta = 16°:
    #   L_v = 86.0 - 42.0 * tan(16°) = 86.0 - 12.04 = 73.96 mm!
    # And the foot bottom bevel edge runs parallel to the desk: dv/du = -tan(16°)!
    # CHECK THAT MATH! At (u=42, v=-74.0): world_Z = -74.0*cos(16°) - 42*sin(16°) = -71.13 - 11.58 = -82.71 mm
    # Frame bottom edge (u=0, v=-86): world_Z = -86*cos(16°) = -82.67 mm! EXACT TO 0.04 mm!!
    th = math.radians(16.0)
    lu = 44.0
    lv = 86.0 - lu * math.tan(th)  # 73.38 mm
    # Flat bottom foot spans u = 30 .. 44 mm along desk plane!
    u_heel = 28.0
    v_heel = 86.0 - u_heel * math.tan(th)  # 77.97 mm -> -77.97
    # Counter-clockwise (CCW) 2D polygons for manifold3d.CrossSection!
    easel_poly = [
        (1.85, -8.5),           # neck bottom
        (u_heel, -v_heel),      # flat desk-contact foot heel (16.6 mm flat desk pad!)
        (lu, -lv),              # rear toe touching desk
        (10.0, +6.0),           # upper gusset shoulder
        (1.85, +8.5),           # neck top
    ]
    # Extrude main strut Z = 1.0 .. 12.9 mm (11.9 mm wide — passes cleanly through 12.4 mm socket mouth!)
    strut = mf.Manifold.extrude(mf.CrossSection([easel_poly]), 11.9).translate([0.0, 0.0, 1.0])
    # Dovetail head (exact 45° trapezoidal hull from u=0.0 [Z=0..13.9] to u=1.9 [Z=1.0..12.9], Y=-7.6..+7.6)
    dt_deep = mf.Manifold.cube([0.08, 15.2, 13.9], center=False).translate([0.0, -7.6, 0.0])
    dt_neck = mf.Manifold.cube([0.08, 15.2, 11.9], center=False).translate([1.85, -7.6, 1.0])
    dt_head = mf.Manifold.hull(dt_deep + dt_neck)
    # Also widen the bottom leg cleanly down to Z=0.0..13.9 so the ENTIRE kickstand sits dead-flat on Z=0.0!
    leg_flat = mf.Manifold.extrude(
        mf.CrossSection(
            [
                [
                    (6.0, -7.0),
                    (u_heel, -v_heel),
                    (lu, -lv),
                    (10.0, +4.5),
                ]
            ]
        ),
        13.9,
    )
    # Cut a crisp weight-saving architectural triangle inside the leg strut for premium foundry aesthetic
    tri_cut = mf.Manifold.extrude(
        mf.CrossSection(
            [
                [
                    (11.5, -5.0),
                    (23.5, -56.0),
                    (31.0, -52.0),
                ]
            ]
        ),
        20.0,
    ).translate([0.0, 0.0, -2.0])
    easel = (strut + dt_head + leg_flat) - tri_cut
    bb_e = easel.bounding_box()
    easel = easel.translate([-0.5 * (bb_e[0] + bb_e[3]), -0.5 * (bb_e[1] + bb_e[4]), -bb_e[2]])

    # Ground backplate cleanly at Z=0
    bb_b = bp.bounding_box()
    bp = bp.translate([-0.5 * (bb_b[0] + bb_b[3]), -0.5 * (bb_b[1] + bb_b[4]), -bb_b[2]])

    return {
        "Backplate": bp,
        "Lock_Bar_Left": lock_left,
        "Lock_Bar_Right": lock_right,
        "Easel_Kickstand": easel,
    }


def self_test(out_dir: Path) -> Dict[str, dict]:
    """Build & watertight-audit the bare frame chassis + full hardware kit."""
    out_dir.mkdir(parents=True, exist_ok=True)
    report: Dict[str, dict] = {}

    chassis_canon = build_frame_chassis()
    chassis_bed = orient_frame_for_bed(chassis_canon)
    stl_c = out_dir / "Frame_Chassis_Bare_Bed.stl"
    export_binary_stl_from_manifold(chassis_bed, stl_c)
    report["Frame_Chassis_Bare_Bed"] = audit_prop_stl(stl_c)

    kit = build_hardware_kit()
    for name, m in kit.items():
        p = out_dir / f"Hardware_{name}.stl"
        export_binary_stl_from_manifold(m, p)
        report[name] = audit_prop_stl(p)
    return report


if __name__ == "__main__":
    from cosplaydad.config import find_drive_root
    out = find_drive_root() / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sculpted_Picture_Frames" / "chassis_qa"
    res = self_test(out)
    for k, v in res.items():
        print(f"{k:26s}: {v}")
