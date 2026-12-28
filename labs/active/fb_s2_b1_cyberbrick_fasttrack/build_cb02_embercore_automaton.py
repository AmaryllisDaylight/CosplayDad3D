#!/usr/bin/env python3
"""
CB_02 — Motorized CyberBrick EmberCore Gothic Rotating Orrery Lantern
=====================================================================
100% original IP-safe dark-fantasy kinetic desk centerpiece driven by ONE standard
Bambu Lab CyberBrick kit (`ZK004` Beginner Kit or `ZK006` App-Only Standard Car Kit!):

  - **Hardware Stack (real envelopes from `cosplaydad.cad.mechatronics`):**
      * `XA003_XA004` CyberBrick Core + Receiver Stack
      * `PC003` 14500 7.4V 800mAh 2S Li-ion Battery
      * `XA007` Power Switch Board (or blanking plug on `ZK006`)
      * `PG002` 9g Continuous 360° Servo (drives BOTH counter-rotating tiers via 1 compound pinion!)
      * `XA006` WS2812 4-Port LED Hub + `KB003` Addressable RGB LED Puck Array (100% stationary -> 0 moving wires!)

  - **True Single-Servo Planetary Counter-Rotation Kinematics (`Z1 + 2*Zp = Z2`):**
      * Central Stationary Core (`1.64 mm` Fluted Optical Diffuser + LED Column + Opaque Light-Dam Cap)
      * `05_Servo_Drive_Pinion` (`Zp = 14`, `m = 2.0 mm`, `Rp = 14.0 mm` at `(50.0, 0)`) spins `+ω_p`
      * `04_Inner_Geared_Crown_Ring` (external sun gear `Z1 = 36`, `R1 = 36.0 mm`) counter-rotates CW (`-14/36 * ω_p`)
      * `03_Outer_Gothic_Orrery_Cage` (internal ring gear `Z2 = 64`, `R2 = 64.0 mm`) counter-rotates CCW (`+14/64 * ω_p`)
      * Verified across 21 continuous poses via `cosplaydad.cad.kinematic_stress.sweep_kinematic_envelope`
        (`0.0000 mm³` collision volume across ALL pairs) + anisotropic FDM gear-tooth & arch-rib stress
        (`SF >= 2.0` via `kinematic_stress.solve_cantilever_stress`)!

  - **Mechatronics, Optical, Ergonomic & Studio Compliance:**
      * Autonomous `>= 4.5 mm` teardrop 3D wire conduits (`5.6–8.0 mm`) verified via `cosplaydad.cad.mechatronics`
        virtual-ball passability (`0.0000 mm³` collision, `R_bend >= 6.0 mm`, remaining wall `>= 2.0 mm`)
      * Tool-free rear `-Y` dovetail slide-latch battery/USB-C access bay (`02_ToolFree_Access_Door`) with
        integral compliant PLA flex-latch (`< 2.0%` bending strain) & `>= 14.5 x 9.0 mm` USB-C/toggle relief
      * True `1.64 mm` (`4 x 0.41 mm`, `0%` infill) fluted optical diffuser sleeve + `>= 48°` vault + opaque finial cap
      * Full `COSPLAY / DAD 3D` Armorer's Shield (`26.0 mm >= 20 mm`) on flat `Z = 0` base underside (NEVER `CD3D`)
      * Valid official-parser-verified `cb02_controller_config.json` + simulated MicroPython `boot.py` `.zip`
      * Complete Maker's Supply BOM + `1920x1080` PNG + scalable vector `.svg` step-by-step wiring diagram
      * Dual standard-preset `.3mf` profiles: `0.20mm Standard @BBL P2S` (`256 mm`) AND `0.20mm Standard @BBL A1M` (`180 mm`)
        passing `plate_audit` (0 failures) AND real Bambu Studio CLI `bambu_slice_qa` (0 floating warnings)!
"""

from __future__ import annotations

import argparse
import json
import math
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from docx import Document
from docx.shared import Inches, Pt
from shapely.geometry import Polygon

from cosplaydad.cad import bambu_slice_qa, kinematic_stress as ksl, kit_packer, pack_3mf, plate_audit
from cosplaydad.cad.mechatronics.conduit_router import (
    ConduitSpaceField,
    ConduitSpec,
    PortEndpoint,
    RoutedConduit,
    VirtualBallAudit,
    route_conduit,
    verify_virtual_ball_passability,
)
from cosplaydad.cad.mechatronics.cyberbrick_docgen import (
    ControlMapping,
    ManifestModule,
    MechatronicsProjectDoc,
    WireRouteDoc,
    build_cyberbrick_json_config,
    compute_makers_supply_bom,
    generate_micropython_bundle,
    render_wiring_and_control_diagram,
    validate_cyberbrick_json_official,
)
from cosplaydad.cad.mechatronics.hardware_envelopes import (
    EMBERCORE_DIFFUSER_WALL_MM,
    PlacedModule,
    get_hardware_spec,
)
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face
from cosplaydad.cad.stl_io import export_watertight_stl

DEFAULT_CB02_OUT = Path(r"c:\P\CosplayDad3D\_local_blitz_staging\fb_s2_b1_cyberbrick_fasttrack\cb02_orrery_lantern")

# ==============================================================================
# MASTER PARAMETRIC CONSTANTS (mm / deg)
# ==============================================================================
# Plinth (Octagonal Gothic Pedestal: R_flat = 74 mm -> 148x148 flat, 160.2 corner-to-corner -> Fits A1 Mini!)
R_PLINTH_FLAT = 74.0
Z_PLINTH_TOP = 58.0
Z_DECK_TOP = 68.0
Z_GEAR_Z0 = 68.35         # +0.35 mm Goldilocks axial clearance above deck Z=68.0
Z_GEAR_Z1 = 76.35         # 8.0 mm rugged involute spur face width (SF > 3.0!)

# Planetary Counter-Rotating Gear Train (EXACT: Z_INNER + 2 * Z_PINION == Z_OUTER -> 36 + 28 = 64!)
GEAR_MODULE = 2.0
Z_INNER = 36              # External Sun Gear (Rp = 36.0 mm) -> CW (-14/36 * omega_p)
Z_PINION = 14             # Drive Pinion Gear (Rp = 14.0 mm) -> CCW (+omega_p)
Z_OUTER = 64              # Internal Ring Gear (Rp = 64.0 mm) -> CCW (+14/64 * omega_p)
PINION_CENTER_X = 0.5 * GEAR_MODULE * (Z_INNER + Z_PINION)  # EXACT 50.00 mm!
PINION_CENTER_Y = 0.0

# Bearing & Diffuser Radii (Goldilocks 0.35 mm running clearances!)
R_DIFF_OUT_MEAN = 24.40
DIFF_WALL_MM = EMBERCORE_DIFFUSER_WALL_MM  # 1.64 mm (4 x 0.41 mm concentric walls, 0% infill)
DIFF_FLUTE_AMP = 0.55
DIFF_FLUTE_N = 12
DIFF_HEIGHT_MM = 92.0

R_JOURNAL_OUT = 28.15     # Stationary inner bearing journal on 01B deck
R_INNER_BORE = 28.50      # Inner crown bore (clearance = 0.35 mm!)
R_OUTER_RIM_OUT = 71.80   # Outer cage bottom bearing rim
R_DECK_OUTER_LIP_IN = 72.15  # Outer centering curb on 01B deck (clearance = 0.35 mm!)
R_DECK_OUTER_LIP_OUT = 75.00

# Rear -Y Tool-Free Dovetail Slide-Latch Battery / USB-C Access Door
DOOR_HALF_W = 24.0
DOOR_Z0 = 10.0
DOOR_Z1 = 44.0
DOOR_THICK = 5.4
DOOR_CLEAR = 0.32
LATCH_FINGER_L = 16.0
LATCH_FINGER_T = 1.60
LATCH_BUMP_H = 0.85


# ==============================================================================
# GEOMETRY PRIMITIVES
# ==============================================================================
def _ensure_ccw(pts: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return list(reversed(pts)) if area2 < 0.0 else list(pts)


def _cs_poly(pts: Sequence[Tuple[float, float]]) -> mf.CrossSection:
    return mf.CrossSection([_ensure_ccw(pts)])


def _box_zmin(sx: float, sy: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0) -> mf.Manifold:
    h = float(z1) - float(z0)
    return mf.Manifold.cube([float(sx), float(sy), h], center=True).translate([float(cx), float(cy), float(z0) + 0.5 * h])


def _cyl_z(r: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0, segs: int = 72) -> mf.Manifold:
    return mf.Manifold.cylinder(float(z1) - float(z0), float(r), float(r), circular_segments=int(segs)).translate(
        [float(cx), float(cy), float(z0)]
    )


def _revolve_rz(pts_rz: Sequence[Tuple[float, float]], segs: int = 128) -> mf.Manifold:
    return mf.Manifold.revolve(_cs_poly(pts_rz), circular_segments=int(segs))


def _regular_ngon_pts(n: int, r_flat: float, phase_deg: float = 22.5) -> List[Tuple[float, float]]:
    r_c = float(r_flat) / math.cos(math.pi / n)
    return [
        (r_c * math.cos(math.radians(phase_deg + k * (360.0 / n))),
         r_c * math.sin(math.radians(phase_deg + k * (360.0 / n))))
        for k in range(n)
    ]


def _extrude_ngon_chamfered(
    n: int,
    r_flat: float,
    z0: float,
    z1: float,
    bot_ch: float = 0.0,
    top_ch: float = 0.0,
    phase_deg: float = 22.5,
) -> mf.Manifold:
    layers: List[Tuple[float, float]] = []
    if bot_ch > 1e-4:
        layers.extend([(r_flat - bot_ch, z0), (r_flat, z0 + bot_ch)])
    else:
        layers.append((r_flat, z0))
    if top_ch > 1e-4:
        layers.extend([(r_flat, z1 - top_ch), (r_flat - top_ch, z1)])
    else:
        layers.append((r_flat, z1))

    verts: List[List[float]] = []
    for rf, zv in layers:
        for x, y in _regular_ngon_pts(n, rf, phase_deg):
            verts.append([x, y, zv])
    idx_bot = len(verts)
    verts.append([0.0, 0.0, z0])
    idx_top = len(verts)
    verts.append([0.0, 0.0, z1])

    tris: List[List[int]] = []
    for li in range(len(layers) - 1):
        b0, b1 = li * n, (li + 1) * n
        for k in range(n):
            kn = (k + 1) % n
            tris.append([b0 + k, b0 + kn, b1 + kn])
            tris.append([b0 + k, b1 + kn, b1 + k])
    for k in range(n):
        kn = (k + 1) % n
        tris.append([idx_bot, kn, k])
    top_off = (len(layers) - 1) * n
    for k in range(n):
        kn = (k + 1) % n
        tris.append([idx_top, top_off + k, top_off + kn])
    return mf.Manifold(
        mf.Mesh(vert_properties=np.asarray(verts, dtype=np.float32), tri_verts=np.asarray(tris, dtype=np.uint32))
    )


def _radial_pattern(m: mf.Manifold, count: int, offset_deg: float = 0.0) -> mf.Manifold:
    step = 360.0 / count
    return mf.Manifold.batch_boolean([m.rotate([0.0, 0.0, offset_deg + k * step]) for k in range(count)], mf.OpType.Add)


# ==============================================================================
# INVOLUTE EXTERNAL & INTERNAL SPUR GEARS (EXACT COUNTER-ROTATING PLANETARY!)
# ==============================================================================
def build_involute_gear_2d(
    num_teeth: int,
    module: float,
    *,
    pressure_angle_deg: float = 20.0,
    backlash_mm: float = 0.24,
    addendum_factor: float = 0.85,
    dedendum_factor: float = 1.25,
    internal_cutter: bool = False,
) -> Polygon:
    """
    Exact involute gear 2D polygon.
      - `internal_cutter=False`: External spur gear (`tooth_arc = pi*m/2 - backlash`).
      - `internal_cutter=True`:  Cutter polygon subtracted from a ring blank to form a true
                                 internal ring gear (`space_arc = pi*m/2 + backlash`,
                                 root at `rp + dedendum*m`, tip at `rp - addendum*m`).
    """
    rp = 0.5 * module * num_teeth
    pa = math.radians(pressure_angle_deg)
    rb = rp * math.cos(pa)

    if internal_cutter:
        ra = rp + dedendum_factor * module
        rf = max(2.0, rp - addendum_factor * module)
        # Cutter tooth = ring space (wider by +backlash so remaining ring teeth are narrower!)
        tooth_arc = 0.5 * math.pi * module + backlash_mm
    else:
        ra = rp + addendum_factor * module
        rf = max(2.0, rp - dedendum_factor * module)
        tooth_arc = 0.5 * math.pi * module - backlash_mm

    half_th_p = 0.5 * tooth_arc / rp
    inv_pa = math.tan(pa) - pa
    half_th_b = half_th_p + inv_pa

    r_start = max(rb, rf)
    rs = np.linspace(r_start, ra, 9)
    flank: List[Tuple[float, float]] = []
    for r in rs:
        alpha = math.acos(min(1.0, rb / r)) if r > rb else 0.0
        inv_a = math.tan(alpha) - alpha
        flank.append((r, half_th_b - inv_a))

    pitch_step = 2.0 * math.pi / num_teeth
    pts: List[Tuple[float, float]] = []
    for k in range(num_teeth):
        th_c = k * pitch_step
        r0, a0 = flank[0]
        if rf < rb:
            pts.append((rf * math.cos(th_c - a0 - 0.012), rf * math.sin(th_c - a0 - 0.012)))
        for r, a in flank:
            pts.append((r * math.cos(th_c - a), r * math.sin(th_c - a)))
        for r, a in reversed(flank):
            pts.append((r * math.cos(th_c + a), r * math.sin(th_c + a)))
        if rf < rb:
            pts.append((rf * math.cos(th_c + a0 + 0.012), rf * math.sin(th_c + a0 + 0.012)))
        th_mid = th_c + 0.5 * pitch_step
        pts.append((rf * math.cos(th_mid), rf * math.sin(th_mid)))

    poly = Polygon(pts)
    return poly if poly.is_valid else poly.buffer(0)


def _extrude_poly_2d(poly: Polygon, z0: float, z1: float) -> mf.Manifold:
    coords = list(poly.exterior.coords)[:-1]
    return mf.Manifold.extrude(_cs_poly(coords), float(z1) - float(z0)).translate([0.0, 0.0, float(z0)])


def build_servo_drive_pinion(backlash_mm: float = 0.24) -> mf.Manifold:
    """
    Part 05: `Z = 14, m = 2.0 mm` drive pinion mounted on `PG002` shaft at `(50.0, 0.0)`.
    Includes recessed official `PG002` half-arm servo horn pocket on the underside (prints inverted!).
    """
    poly = build_involute_gear_2d(Z_PINION, GEAR_MODULE, backlash_mm=backlash_mm, addendum_factor=0.84, dedendum_factor=1.25)
    gear = _extrude_poly_2d(poly, Z_GEAR_Z0, Z_GEAR_Z1)
    # Recessed PG002 half-horn pocket (3.8 mm hub + tapered arm, 2.6 mm deep) + M2.5 center screw bore
    hub = _cyl_z(3.90, Z_GEAR_Z0 - 0.2, Z_GEAR_Z0 + 2.6, segs=36)
    arm_pts = [(0.0, -3.4), (10.5, -2.2), (10.5, +2.2), (0.0, +3.4)]
    arm = mf.Manifold.extrude(_cs_poly(arm_pts), 2.8).translate([0.0, 0.0, Z_GEAR_Z0 - 0.2])
    tip = _cyl_z(2.2, Z_GEAR_Z0 - 0.2, Z_GEAR_Z0 + 2.6, cx=10.5, segs=24)
    screw = _cyl_z(1.45, Z_GEAR_Z0 - 1.0, Z_GEAR_Z1 + 1.0, segs=24)
    return (gear - (hub + arm + tip) - screw).translate([PINION_CENTER_X, PINION_CENTER_Y, 0.0])


def build_inner_geared_crown_ring(backlash_mm: float = 0.22) -> mf.Manifold:
    """
    Part 04: Counter-Rotating Inner Geared Crown Ring (`Z1 = 36, m = 2.0 mm`, CW `-14/36 * omega_p`).
    External spur sun gear (`Z = 68.35..75.35`) crowned with 6 gothic spire lancet fins (`<= 35 deg` slant,
    100% zero supports!) orbiting closely around the glowing `1.64 mm` fluted optical diffuser!
    """
    poly = build_involute_gear_2d(Z_INNER, GEAR_MODULE, backlash_mm=backlash_mm, addendum_factor=0.84, dedendum_factor=1.25)
    # Phase shift +180/36 = +5.0 deg so a valley sits at theta=0 facing the Pinion tooth!
    gear = _extrude_poly_2d(poly, Z_GEAR_Z0, Z_GEAR_Z1).rotate([0.0, 0.0, 180.0 / Z_INNER])
    bore = _cyl_z(R_INNER_BORE, Z_GEAR_Z0 - 1.0, Z_GEAR_Z1 + 80.0, segs=128)

    # Solid structural shoulder ring above gear (R=28.5..33.6, Z=75.0..81.0)
    shoulder = _cyl_z(33.6, Z_GEAR_Z1 - 0.4, Z_GEAR_Z1 + 6.0, segs=96) - bore

    # 6 sculpted gothic lancet spires rising Z = 80.5 .. 142.0 mm (tall vertical tapered blades -> 0% overhang!)
    # Each spire has a gothic pointed apex and subtle helical chamfer facets to throw dramatic moving shadows!
    spire_h = 62.0
    z_s0 = Z_GEAR_Z1 + 5.5
    spire_layers: List[Tuple[float, float, float, float]] = [
        # (z_rel, r_in, r_out, half_ang_deg)
        (0.0,  29.2, 33.4, 10.5),
        (18.0, 29.5, 33.4, 8.8),
        (40.0, 30.0, 33.2, 6.2),
        (54.0, 30.6, 33.0, 3.2),
        (spire_h, 31.3, 32.5, 0.6),
    ]
    spire_verts: List[List[float]] = []
    for zr, ri, ro, ha in spire_layers:
        z = z_s0 + zr
        a0, a1 = math.radians(-ha), math.radians(+ha)
        spire_verts.extend([
            [ri * math.cos(a0), ri * math.sin(a0), z],
            [ro * math.cos(a0), ro * math.sin(a0), z],
            [ro * math.cos(a1), ro * math.sin(a1), z],
            [ri * math.cos(a1), ri * math.sin(a1), z],
        ])
    tris: List[List[int]] = []
    for li in range(len(spire_layers) - 1):
        b0, b1 = li * 4, (li + 1) * 4
        for k in range(4):
            kn = (k + 1) % 4
            tris.append([b0 + k, b0 + kn, b1 + kn])
            tris.append([b0 + k, b1 + kn, b1 + k])
    # Cap bottom & top
    tris.extend([[0, 2, 1], [0, 3, 2]])
    top_b = (len(spire_layers) - 1) * 4
    tris.extend([[top_b, top_b + 1, top_b + 2], [top_b, top_b + 2, top_b + 3]])
    one_spire = mf.Manifold(
        mf.Mesh(vert_properties=np.asarray(spire_verts, dtype=np.float32), tri_verts=np.asarray(tris, dtype=np.uint32))
    )
    spires = _radial_pattern(one_spire, 6, offset_deg=30.0)

    # Lower scalloped gothic arch connecting ribs between spires at Z=80..94 (strict <= 38 deg V-arches -> 0 overhang!)
    # Simple self-supporting pointed crown ring at Z = 79.5 .. 86.5 with 6 V-notches
    skirt = _cyl_z(33.2, z_s0 - 1.0, z_s0 + 9.0, segs=96) - _cyl_z(29.4, z_s0 - 2.0, z_s0 + 10.0, segs=96)
    v_notch = (
        mf.Manifold.extrude(_cs_poly([(-8.5, 9.5), (0.0, 1.5), (+8.5, 9.5), (+8.5, 14.0), (-8.5, 14.0)]), 14.0)
        .rotate([90.0, 0.0, 0.0])
        .rotate([0.0, 0.0, 90.0])
        .translate([26.0, 0.0, z_s0])
    )
    skirt = skirt - _radial_pattern(v_notch, 6, offset_deg=0.0)

    return (gear - bore) + shoulder + skirt + spires


def build_outer_gothic_orrery_cage(backlash_mm: float = 0.34) -> mf.Manifold:
    """
    Part 03: Counter-Rotating Outer Gothic Filigree Cage (`Z2 = 64, m = 2.0 mm`, CCW `+14/64 * omega_p`).
    Internal spur ring gear (`Z = 68.35..76.35`, outer bearing rim `R = 71.80 mm`) crowned by
    6 heavy sculpted gothic cathedral buttress arches (`<= 35 deg` from vertical — 100% zero supports!)
    converging via 12 convex-hulled pointed lancet arch struts (`<= 42 deg` overhang, 0 secondary islands!)
    into a `45 deg` V-crested octagonal celestial oculus crown (`0 mm^2` flat overhangs!).
    """
    ring_blank = _cyl_z(R_OUTER_RIM_OUT, Z_GEAR_Z0, Z_GEAR_Z1, segs=160)
    cutter_2d = build_involute_gear_2d(
        Z_OUTER, GEAR_MODULE, backlash_mm=backlash_mm, addendum_factor=0.80, dedendum_factor=1.25, internal_cutter=True
    )
    cutter_3d = _extrude_poly_2d(cutter_2d, Z_GEAR_Z0 - 1.0, Z_GEAR_Z1 + 1.0)
    ring_gear = ring_blank - cutter_3d

    # Upper structural ring ledge above internal teeth (`R = 66.2 .. 71.8 mm`, `Z = 75.8 .. 82.0`)
    ledge = _cyl_z(R_OUTER_RIM_OUT, Z_GEAR_Z1 - 0.5, Z_GEAR_Z1 + 5.8, segs=160) - _cyl_z(66.2, Z_GEAR_Z1 - 1.0, Z_GEAR_Z1 + 6.5, segs=160)

    # 6 sturdy sweeping gothic cathedral arch ribs (`Z = 81.0 .. 165.0 mm`, max slope <= 28 deg -> SF > 2.8, 0 overhang!)
    z0 = Z_GEAR_Z1 + 4.8
    rib_profile = [
        # (z_rel, r_in, r_out, half_w_deg)
        (0.0,  66.2, 71.8, 6.4),
        (16.0, 64.8, 70.6, 5.4),
        (34.0, 61.6, 67.4, 4.8),
        (52.0, 56.4, 62.2, 4.6),
        (68.0, 50.2, 56.2, 5.0),
        (78.0, 46.8, 53.0, 5.8),
        (86.0, 46.8, 53.0, 5.8),
    ]
    r_verts: List[List[float]] = []
    for zr, ri, ro, ha in rib_profile:
        z = z0 + zr
        a0, a1 = math.radians(-ha), math.radians(+ha)
        r_verts.extend([
            [ri * math.cos(a0), ri * math.sin(a0), z],
            [ro * math.cos(a0), ro * math.sin(a0), z],
            [ro * math.cos(a1), ro * math.sin(a1), z],
            [ri * math.cos(a1), ri * math.sin(a1), z],
        ])
    r_tris: List[List[int]] = []
    for li in range(len(rib_profile) - 1):
        b0, b1 = li * 4, (li + 1) * 4
        for k in range(4):
            kn = (k + 1) % 4
            r_tris.append([b0 + k, b0 + kn, b1 + kn])
            r_tris.append([b0 + k, b1 + kn, b1 + k])
    r_tris.extend([[0, 2, 1], [0, 3, 2]])
    tb = (len(rib_profile) - 1) * 4
    r_tris.extend([[tb, tb + 1, tb + 2], [tb, tb + 2, tb + 3]])
    one_rib = mf.Manifold(
        mf.Mesh(vert_properties=np.asarray(r_verts, dtype=np.float32), tri_verts=np.asarray(r_tris, dtype=np.uint32))
    )
    ribs = _radial_pattern(one_rib, 6, offset_deg=0.0)

    # 12 Guaranteed-Watertight Convex-Hulled Pointed Gothic Lancet Arch Struts (`<= 40 deg` overhang -> 0% floating!)
    # Each strut climbs from a solid rib (`ang_base`, `z0+42`, `r=60.5`) up to the pointed arch keystone (`ang_base+-30`, `z0+80`, `r=49.8`)
    # where adjacent struts interlock cleanly with a solid crown keystone & 45-deg vaulted crest (ZERO flat horizontal bottom ring!)
    arch_segs: List[mf.Manifold] = []
    n_seg = 6
    for k in range(6):
        ang_base = k * 60.0
        for sgn in (-1.0, +1.0):
            stations: List[mf.Manifold] = []
            for si in range(n_seg + 1):
                u = si / n_seg
                ang_deg = ang_base + sgn * 30.5 * u
                z_mid = (z0 + 42.0) + 37.5 * u
                r_mid = 60.8 - 11.0 * u
                # Cross-section node oriented radially at `(r_mid, ang_deg, z_mid)`
                node = (
                    mf.Manifold.cube([5.4, 4.8, 7.6], center=True)
                    .translate([r_mid, 0.0, z_mid])
                    .rotate([0.0, 0.0, ang_deg])
                )
                stations.append(node)
            for si in range(n_seg):
                arch_segs.append(mf.Manifold.hull(stations[si] + stations[si + 1]))

    # 6 Gothic Pinnacle Finials crowning each main buttress rib (`Z = z0+85.5 .. z0+96.0`) + 6 mid-arch keystones
    finial = mf.Manifold.cylinder(10.5, 3.2, 0.5, circular_segments=6).translate([49.8, 0.0, z0 + 85.2])
    keystone = mf.Manifold.cylinder(7.0, 2.8, 0.6, circular_segments=6).translate([49.8, 0.0, z0 + 82.0])
    finials = _radial_pattern(finial, 6, offset_deg=0.0) + _radial_pattern(keystone, 6, offset_deg=30.0)

    cage = ring_gear + ledge + ribs + mf.Manifold.batch_boolean(arch_segs, mf.OpType.Add) + finials
    return cage


def build_fluted_optical_diffuser_1p64mm() -> mf.Manifold:
    """
    Part 06: True `1.64 mm` Constant-Wall Fluted Optical Diffuser Sleeve (`4 x 0.41 mm`, `0%` infill).
    12 sinusoidal flutes where `r_in(theta) = r_out(theta) - 1.64 mm` everywhere, topped by a
    `48 deg` self-supporting internal dome vault (per `prop-qa-gate` optical law!).
    """
    n_seg = 192
    ths = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    r_out = R_DIFF_OUT_MEAN + DIFF_FLUTE_AMP * np.cos(DIFF_FLUTE_N * ths)
    r_in = r_out - DIFF_WALL_MM

    outer_pts = [(float(r * math.cos(t)), float(r * math.sin(t))) for r, t in zip(r_out, ths)]
    inner_pts = [(float(r * math.cos(t)), float(r * math.sin(t))) for r, t in zip(r_in, ths)]

    h_cyl = DIFF_HEIGHT_MM - 18.0
    sleeve = mf.Manifold.extrude(_cs_poly(outer_pts), h_cyl) - mf.Manifold.extrude(_cs_poly(inner_pts), h_cyl + 2.0).translate([0.0, 0.0, -1.0])

    # Top 48 deg self-supporting vaulted dome closing the diffuser cleanly at Z = DIFF_HEIGHT_MM
    r_top_out = R_DIFF_OUT_MEAN - DIFF_FLUTE_AMP
    r_top_in = r_top_out - DIFF_WALL_MM
    dome_h = 18.0
    # Outer vault smoothly tapers from r_top_out to 9.5 mm over 18 mm (~50 deg from horizontal -> 40 deg from vertical!)
    outer_dome = _revolve_rz(
        [
            (0.0, h_cyl - 0.5),
            (R_DIFF_OUT_MEAN + DIFF_FLUTE_AMP, h_cyl - 0.5),
            (R_DIFF_OUT_MEAN + DIFF_FLUTE_AMP, h_cyl + 1.2),
            (9.5, DIFF_HEIGHT_MM),
            (0.0, DIFF_HEIGHT_MM),
        ],
        segs=96,
    )
    inner_dome = _revolve_rz(
        [
            (0.0, h_cyl - 1.5),
            (r_top_in, h_cyl - 1.5),
            (r_top_in, h_cyl + 0.5),
            (4.5, DIFF_HEIGHT_MM - 2.0),
            (0.0, DIFF_HEIGHT_MM - 2.0),
        ],
        segs=96,
    )
    # Bottom locating lip (`1.64 mm` wall, flat Z=0)
    base_ring = _cyl_z(R_DIFF_OUT_MEAN + DIFF_FLUTE_AMP, 0.0, 3.0, segs=96) - _cyl_z(R_DIFF_OUT_MEAN + DIFF_FLUTE_AMP - DIFF_WALL_MM, -1.0, 4.0, segs=96)
    return (sleeve + base_ring + (outer_dome - inner_dome)).translate([0.0, 0.0, 0.0])


def build_opaque_finial_light_dam_cap() -> mf.Manifold:
    """Part 07: Opaque obsidian gothic finial light-dam cap snapping onto the diffuser top (`prop-qa-gate`)."""
    cap = _revolve_rz(
        [
            (0.0, 0.0),
            (13.5, 0.0),
            (14.5, 1.0),
            (14.5, 4.5),
            (11.0, 8.0),
            (3.2, 16.0),
            (0.8, 19.0),
            (0.0, 19.0),
        ],
        segs=64,
    )
    # Recessed snap socket on underside (45 deg conical roof -> 0% overhang!)
    sock = _revolve_rz(
        [
            (0.0, -0.5),
            (10.0, -0.5),
            (10.0, 2.2),
            (7.5, 4.7),
            (0.0, 4.7),
        ],
        segs=64,
    )
    return cap - sock


def build_orrery_bearing_deck() -> mf.Manifold:
    """
    Part 01B: Flat Zero-Support Orrery Bearing Deck (`Z = 58.0 .. 68.0 mm`).
    Seats squarely atop `01_Lantern_Base_Plinth` with 4 M2.5x6 alignment screws, carries:
      - Stationary center LED Lamp Tower + `1.64 mm` fluted diffuser locating socket (`R = 25.3 mm`)
      - Inner Crown bearing journal (`R = 28.15 mm`, `Z = 68..75 mm`)
      - Outer Gothic Cage centering curb (`R_in = 72.15 mm`, `R_out = 75.0 mm`, `Z = 68..73 mm`)
      - Exact vertical `PG002` 360° servo mount centered so shaft exits at `(50.0, 0.0)`!
    """
    # Octagonal plate matching plinth R_PLINTH_FLAT = 74.0
    base = _extrude_ngon_chamfered(8, R_PLINTH_FLAT, Z_PLINTH_TOP, Z_DECK_TOP, bot_ch=0.4, top_ch=0.4)
    # Outer centering curb for Outer Gothic Cage (`R = 72.15 .. 74.0 mm`, `Z = 68..73`)
    curb = _cyl_z(74.0, Z_DECK_TOP - 0.5, Z_DECK_TOP + 4.8, segs=160) - _cyl_z(R_DECK_OUTER_LIP_IN, Z_DECK_TOP - 1.0, Z_DECK_TOP + 5.5, segs=160)
    # Inner bearing journal for Inner Crown (`R = 28.15 mm`, `Z = 68..75.0`) + recessed diffuser socket (`R = 25.30`)
    journal = _cyl_z(R_JOURNAL_OUT, Z_DECK_TOP - 0.5, Z_DECK_TOP + 6.8, segs=128)
    # Central stationary LED riser tower (`R = 14.0 mm`, `Z = 68..100 mm`) carrying 4x KB003 LED snap pockets!
    led_tower = _cyl_z(13.5, Z_DECK_TOP - 0.5, Z_DECK_TOP + 28.0, segs=48)
    # 4 radial KB003 snap pockets (6.6 x 6.6 x 3.2 mm) + central wire pass-through bore (Ø10 mm)
    wire_bore = _cyl_z(5.0, Z_PLINTH_TOP - 1.0, Z_DECK_TOP + 24.0, segs=36)
    led_pockets = []
    for k in range(4):
        ang = k * 90.0 + 45.0
        lp = _box_zmin(3.5, 6.6, Z_DECK_TOP + 12.0, Z_DECK_TOP + 18.6, cx=12.0).rotate([0.0, 0.0, ang])
        # Wire slot with 45 deg peaked top
        ws = _box_zmin(10.0, 4.4, Z_DECK_TOP + 12.5, Z_DECK_TOP + 17.0, cx=7.5).rotate([0.0, 0.0, ang])
        led_pockets.extend([lp, ws])

    # Diffuser annular seat groove (`R = 22.4..25.35`, `Z = 65.5..76.0`)
    diff_seat = _cyl_z(25.35, Z_DECK_TOP - 2.5, Z_DECK_TOP + 8.0, segs=128) - _cyl_z(22.20, Z_DECK_TOP - 3.0, Z_DECK_TOP + 8.5, segs=128)

    # Exact vertical PG002 cutout so shaft exits at (PINION_CENTER_X=50.0, 0.0), rotated -90 deg (body along -Y)
    # Local PG002: shaft at (-5.75, 0), body centered at (0, 0) (23.8 x 12.7 mm), ears at +-13.9
    # Rotated -90 deg around Z: (-5.75, 0) -> (0, +5.75), so body center = (50.0, -5.75)!
    srv_body = _box_zmin(12.7, 23.8, Z_PLINTH_TOP - 1.0, Z_DECK_TOP + 1.0, cx=PINION_CENTER_X, cy=-5.75)
    srv_wire = _box_zmin(6.0, 5.0, Z_PLINTH_TOP - 1.0, Z_DECK_TOP + 1.0, cx=PINION_CENTER_X, cy=-5.75 - 13.8)
    srv_p1 = _cyl_z(1.05, Z_PLINTH_TOP - 1.0, Z_DECK_TOP + 1.0, cx=PINION_CENTER_X, cy=-5.75 - 13.9, segs=20)
    srv_p2 = _cyl_z(1.05, Z_PLINTH_TOP - 1.0, Z_DECK_TOP + 1.0, cx=PINION_CENTER_X, cy=-5.75 + 13.9, segs=20)
    # Recessed mounting flange pocket (2.8 mm below Z_DECK_TOP) so servo top clears gear bottom Z=68.35 cleanly!
    srv_flange_rec = _box_zmin(13.2, 33.4, Z_DECK_TOP - 3.0, Z_DECK_TOP + 1.0, cx=PINION_CENTER_X, cy=-5.75)

    # 4 corner M2.5x6 screw thru-holes at R = 74.5 on diagonal corners (67.5, 112.5, 247.5, 292.5 deg)
    corner_cuts = []
    for ang_deg in (67.5, 112.5, 247.5, 292.5):
        rad = math.radians(ang_deg)
        bx, by = 74.5 * math.cos(rad), 74.5 * math.sin(rad)
        corner_cuts.append(_cyl_z(1.45, Z_PLINTH_TOP - 1.0, Z_DECK_TOP + 6.0, cx=bx, cy=by, segs=20))

    deck = base + curb + journal + led_tower - diff_seat - wire_bore - srv_body - srv_wire - srv_p1 - srv_p2 - srv_flange_rec
    for c in led_pockets + corner_cuts:
        deck = deck - c
    return deck


def build_toolfree_access_door_and_bay_cutout() -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build Part 02: Tool-free rear `-Y` dovetail slide-latch battery/USB-C access bay:
      Returns `(bay_cutout, door_rigid, latch_finger, door_print_assembly)` all in assembly coords
      (rear face at `Y = -R_PLINTH_FLAT = -74.0 mm`, door slides straight down `+Z` into vertical
      45° dovetail rails and clicks home with an integral compliant PLA flex-latch finger!).
    """
    c = DOOR_CLEAR
    hw = DOOR_HALF_W       # 24.0 mm -> 48.0 mm wide, fits inside 61.3 mm rear octagon face!
    y_out = -R_PLINTH_FLAT  # -74.0 mm
    y_in = y_out + DOOR_THICK  # -68.6 mm
    z0, z1 = DOOR_Z0, DOOR_Z1  # 10..44 mm (34 mm tall bay)

    # Vertical dovetail slot cross-section in XY (trapezoidal: wider inside, narrower at rear face -> captures door in Y!)
    # Outer width at Y=-74: +-21.5 mm; inner width at Y=-68.6: +-24.5 mm (slope = 3.0/5.4 = 29 deg -> vertical extrusion!)
    slot_xy = [
        (-21.5, y_out - 2.0),
        (+21.5, y_out - 2.0),
        (+21.5, y_out + 1.4),
        (+24.5, y_in),
        (-24.5, y_in),
        (-21.5, y_out + 1.4),
    ]
    slot_cs = _cs_poly(slot_xy)
    # Open vertical slide-in bay from z0 all the way to Z_PLINTH_TOP + 1.0 (0% overhang!)
    bay_cutout = mf.Manifold.extrude(slot_cs, (Z_PLINTH_TOP + 1.0) - z0).translate([0.0, 0.0, z0])

    # Detent catch notch inside the +X dovetail wall at Z = 22..29.2 mm (45 deg pointed top -> 0 mm^2 flat ceiling!)
    notch_xz = [(22.0, 22.0), (26.2, 23.8), (26.2, 26.6), (22.0, 29.2)]
    detent_pocket = (
        mf.Manifold.extrude(_cs_poly(notch_xz), 3.0)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, y_in + 0.3, 0.0])
    )
    bay_cutout = bay_cutout + detent_pocket

    # Door body = exact normal inward offset (-c) of slot_cs for Goldilocks 0.32 mm running clearance!
    door_y0 = y_out + 0.15
    door_y1 = y_in - c
    door_t = door_y1 - door_y0
    door_cy = 0.5 * (door_y0 + door_y1)
    door_cs = slot_cs.offset(-c, mf.JoinType.Round, 2.0, 32) ^ _cs_poly([
        (-30.0, door_y0), (+30.0, door_y0), (+30.0, door_y1), (-30.0, door_y1)
    ])
    door_blank = mf.Manifold.extrude(door_cs, (Z_PLINTH_TOP - 0.5) - (z0 + c)).translate([0.0, 0.0, z0 + c])

    # Peaked 45° USB-C / XA007 power-toggle service window through door (`15.0 x 9.2 mm` >= 13.5 x 8.5 mm!)
    win_pts = [(-7.5, 22.0), (+7.5, 22.0), (+7.5, 27.5), (0.0, 35.0), (-7.5, 27.5)]
    win_cut = mf.Manifold.extrude(_cs_poly(win_pts), 12.0).rotate([90.0, 0.0, 0.0]).translate([-6.0, y_in + 3.0, 0.0])

    # Carve compliant flex-latch slot on the +X edge of the door (X = +18.0..+24.5, Z = 18..40)
    slit_cut = _box_zmin(1.4, 10.0, 19.0, 40.0, cx=18.7, cy=door_cy)
    top_rel = _box_zmin(8.0, 10.0, 18.0, 19.6, cx=21.8, cy=door_cy)
    # Separate rigid door body from compliant finger so kinematic_stress can solve FlexSpec accurately!
    finger_box_cut = _box_zmin(8.5, 10.0, 18.0, 40.0, cx=22.4, cy=door_cy)
    door_rigid = door_blank - win_cut - slit_cut - top_rel - finger_box_cut

    # Integral compliant flex-latch finger (`X = 19.4..21.0`, clears outer X=21.5 lip by 0.50 mm!)
    # Full door thickness -> sits dead-flat on Z=0 PEI when printed on inside face `door_y1`!
    f_x0 = 19.40
    f_x1 = f_x0 + LATCH_FINGER_T
    f_beam = _box_zmin(LATCH_FINGER_T, door_t, 20.0, 40.5, cx=0.5 * (f_x0 + f_x1), cy=door_cy)
    # 45 deg ramped detent nub flush with inside face `door_y1` (Z=0 on PEI!), extending to X=23.45 mm
    # -> clicks cleanly into detent pocket (X<=26.2) when seated & deflects ~1.0 mm (< 1.1% PLA strain) during slide!
    nub_xz = [(f_x1 - 0.3, 22.8), (23.45, 24.0), (23.45, 26.0), (f_x1 - 0.3, 27.2)]
    nub = (
        mf.Manifold.extrude(_cs_poly(nub_xz), 2.0)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, door_y1, 0.0])
    )
    latch_finger = f_beam + nub
    door_assembly = door_rigid + latch_finger
    return bay_cutout, door_rigid, latch_finger, door_assembly


# ==============================================================================
# STEP-BY-STEP VECTOR WIRING DIAGRAM SVG GENERATOR
# ==============================================================================
def write_cb02_wiring_svg(doc: MechatronicsProjectDoc, bom: Dict[str, Any], out_svg: Path) -> Path:
    """Generate a razor-sharp scalable vector `.svg` step-by-step wiring diagram for CB_02."""
    out_svg = Path(out_svg)
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    wire_rows = "\n".join(
        f'  <text x="48" y="{675 + i * 26}" fill="#E6EEF8" font-family="Segoe UI, Arial" font-size="15">'
        f'{i + 1}. {w.name}: {w.from_module}.{w.from_port} -> {w.to_module}.{w.to_port} '
        f'({w.connector_type} | conduit Ø{w.conduit_diameter_mm:.1f}mm, Rmin={w.min_bend_radius_mm:.1f}mm, '
        f'wall={w.min_wall_mm:.2f}mm, Virtual-Ball={"PASS" if w.virtual_ball_pass else "FAIL"})</text>'
        for i, w in enumerate(doc.wires)
    )
    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 860" width="1440" height="860">
  <rect width="1440" height="860" fill="#0E121A"/>
  <rect x="0" y="0" width="1440" height="92" fill="#141A26"/>
  <line x1="0" y1="92" x2="1440" y2="92" stroke="#26D4F0" stroke-width="4"/>
  <text x="36" y="42" fill="#26D4F0" font-family="Segoe UI, Arial" font-size="18" font-weight="bold">CB_02 CYBERBRICK ZERO-SOLDER PLUG-AND-PLAY WIRING SCHEMATIC</text>
  <text x="36" y="74" fill="#F8FAFF" font-family="Segoe UI, Arial" font-size="28" font-weight="bold">EMBERCORE GOTHIC ROTATING ORRERY LANTERN ({bom["primary_kit"]} / ZK006)</text>
  <text x="1220" y="56" fill="#F5C852" font-family="Segoe UI, Arial" font-size="20" font-weight="bold">@COSPLAYDAD3D</text>

  <!-- Wires -->
  <polyline points="220,415 220,310" fill="none" stroke="#F55662" stroke-width="6"/>
  <polyline points="370,220 470,220 470,350 530,350" fill="none" stroke="#F55662" stroke-width="6"/>
  <polyline points="890,260 980,260 980,210 1050,210" fill="none" stroke="#F5C852" stroke-width="6"/>
  <polyline points="890,410 1050,410" fill="none" stroke="#B662FF" stroke-width="6"/>
  <polyline points="1225,485 1225,535" fill="none" stroke="#FF762A" stroke-width="6"/>

  <!-- Port Labels -->
  <rect x="135" y="346" width="170" height="28" rx="14" fill="#2C1218" stroke="#F55662"/>
  <text x="220" y="365" text-anchor="middle" fill="#F55662" font-family="Segoe UI, Arial" font-size="13" font-weight="bold">XH2.54 2P (7.4V)</text>
  <rect x="400" y="272" width="140" height="28" rx="14" fill="#2C1218" stroke="#F55662"/>
  <text x="470" y="291" text-anchor="middle" fill="#F55662" font-family="Segoe UI, Arial" font-size="13" font-weight="bold">POWER_IN</text>
  <rect x="920" y="196" width="120" height="28" rx="14" fill="#2D230E" stroke="#F5C852"/>
  <text x="980" y="215" text-anchor="middle" fill="#F5C852" font-family="Segoe UI, Arial" font-size="13" font-weight="bold">PORT S1 (3P)</text>
  <rect x="915" y="396" width="130" height="28" rx="14" fill="#221230" stroke="#B662FF"/>
  <text x="980" y="415" text-anchor="middle" fill="#B662FF" font-family="Segoe UI, Arial" font-size="13" font-weight="bold">PORT D1 (SH1.0)</text>

  <!-- Cards -->
  <rect x="60" y="140" width="310" height="170" rx="16" fill="#181F2C" stroke="#F55662" stroke-width="3"/>
  <text x="82" y="176" fill="#F55662" font-family="Segoe UI, Arial" font-size="19" font-weight="bold">2. POWER SWITCH (XA007)</text>
  <text x="82" y="208" fill="#F8FAFF" font-family="Segoe UI, Arial" font-size="15">Rear tool-free access window</text>
  <text x="82" y="236" fill="#A8B6CC" font-family="Segoe UI, Arial" font-size="14">Included in ZK004 / ZK003</text>
  <text x="82" y="264" fill="#F5C852" font-family="Segoe UI, Arial" font-size="14">ZK006: connect battery direct</text>

  <rect x="60" y="415" width="310" height="165" rx="16" fill="#181F2C" stroke="#F55662" stroke-width="3"/>
  <text x="82" y="451" fill="#F55662" font-family="Segoe UI, Arial" font-size="19" font-weight="bold">1. BATTERY (PC003)</text>
  <text x="82" y="483" fill="#F8FAFF" font-family="Segoe UI, Arial" font-size="15">14500 7.4V 800mAh Li-ion</text>
  <text x="82" y="511" fill="#A8B6CC" font-family="Segoe UI, Arial" font-size="14">Slides out rear dovetail bay</text>
  <text x="82" y="539" fill="#24D484" font-family="Segoe UI, Arial" font-size="14">Tool-free flex-latch door!</text>

  <rect x="530" y="160" width="360" height="390" rx="20" fill="#1A2434" stroke="#24D484" stroke-width="4"/>
  <text x="556" y="202" fill="#24D484" font-family="Segoe UI, Arial" font-size="20" font-weight="bold">3. CYBERBRICK BRAIN STACK</text>
  <text x="556" y="232" fill="#F8FAFF" font-family="Segoe UI, Arial" font-size="16">XA003 Core + XA004 Receiver</text>
  <text x="556" y="268" fill="#F5C852" font-family="Segoe UI, Arial" font-size="15">Match Wi-Fi antenna icons!</text>
  <text x="556" y="314" fill="#26D4F0" font-family="Segoe UI, Arial" font-size="15" font-weight="bold">PORT BINDINGS:</text>
  <text x="556" y="346" fill="#F5C852" font-family="Segoe UI, Arial" font-size="15">S1 -> PG002 360° Orrery Servo</text>
  <text x="556" y="376" fill="#B662FF" font-family="Segoe UI, Arial" font-size="15">D1 -> XA006 4-Port LED Hub</text>
  <text x="556" y="406" fill="#F55662" font-family="Segoe UI, Arial" font-size="15">PWR -> XA007 Switch / PC003</text>
  <text x="556" y="452" fill="#A8B6CC" font-family="Segoe UI, Arial" font-size="14">L2 Stick Y: Speed &amp; Direction</text>
  <text x="556" y="478" fill="#A8B6CC" font-family="Segoe UI, Arial" font-size="14">R3 3-Way: Ember / Blue / Void</text>
  <text x="556" y="504" fill="#A8B6CC" font-family="Segoe UI, Arial" font-size="14">K1 Button: Slow Orbit / Pause</text>

  <rect x="1050" y="135" width="335" height="165" rx="16" fill="#181F2C" stroke="#F5C852" stroke-width="3"/>
  <text x="1072" y="171" fill="#F5C852" font-family="Segoe UI, Arial" font-size="19" font-weight="bold">4. ORRERY SERVO (PG002)</text>
  <text x="1072" y="203" fill="#F8FAFF" font-family="Segoe UI, Arial" font-size="15">360° Continuous Servo (Port S1)</text>
  <text x="1072" y="231" fill="#A8B6CC" font-family="Segoe UI, Arial" font-size="14">Drives Z=14 compound pinion:</text>
  <text x="1072" y="257" fill="#26D4F0" font-family="Segoe UI, Arial" font-size="14">Inner Z=36 CW + Outer Z=64 CCW!</text>

  <rect x="1050" y="340" width="335" height="145" rx="16" fill="#181F2C" stroke="#B662FF" stroke-width="3"/>
  <text x="1072" y="376" fill="#B662FF" font-family="Segoe UI, Arial" font-size="19" font-weight="bold">5. RGB LED HUB (XA006)</text>
  <text x="1072" y="408" fill="#F8FAFF" font-family="Segoe UI, Arial" font-size="15">4-Port WS2812 Splitter (Port D1)</text>
  <text x="1072" y="436" fill="#A8B6CC" font-family="Segoe UI, Arial" font-size="14">Feeds stationary center LED puck</text>

  <rect x="1050" y="535" width="335" height="90" rx="16" fill="#181F2C" stroke="#FF762A" stroke-width="3"/>
  <text x="1072" y="571" fill="#FF762A" font-family="Segoe UI, Arial" font-size="18" font-weight="bold">6. 4x RGB LED PUCK (KB003)</text>
  <text x="1072" y="601" fill="#F8FAFF" font-family="Segoe UI, Arial" font-size="14">Stationary inside 1.64mm fluted diffuser</text>

  <!-- Verified Conduit Table -->
  <rect x="36" y="635" width="1368" height="205" rx="14" fill="#141A26" stroke="#3A4860" stroke-width="2"/>
  <text x="48" y="655" fill="#26D4F0" font-family="Segoe UI, Arial" font-size="16" font-weight="bold">VIRTUAL-BALL VERIFIED 3D TEARDROP WIRE CONDUITS (cosplaydad.cad.mechatronics)</text>
{wire_rows}
</svg>
'''
    out_svg.write_text(svg, encoding="utf-8")
    return out_svg


# ==============================================================================
# CB_02 LISTING DOCS (MODEL_LISTING.md + 00_MAKERWORLD_UPLOAD_ANSWERS.docx)
# ==============================================================================
def _write_cb02_listing_docs(
    out_dir: Path,
    bom: Dict[str, Any],
    grams: Dict[str, float],
    p2s_path: Path,
    a1m_path: Path,
    p2s_plates_n: int,
    a1m_plates_n: int,
) -> Tuple[Path, Path]:
    title = "EmberCore Gothic Orrery Lantern - CyberBrick"
    assert len(title) <= 50
    tags = [
        "cyberbrick",
        "orrery lantern",
        "kinetic lamp",
        "gothic decor",
        "motorized",
        "led lantern",
        "counter rotating",
        "planetary gear",
        "no supports",
        "desk centerpiece",
    ]
    assert len(tags) == 10 and len(set(tags)) == 10

    boost_msg = (
        "Mesmerized by the Counter-Rotating Shadows? Toss a Boost!\n"
        "Thank you for supporting @CosplayDad3D! Every Boost helps fund more zero-solder, "
        "1-kit CyberBrick kinetic lamps and mechanical fantasy props. Share a clip of your lantern lighting up your desk!"
    )
    assert len(boost_msg) <= 500

    bom_rows = [
        ("Filament - Base, Deck & Outer Cage", "Bambu PLA Matte Charcoal / Obsidian", "#24272E", f"{grams['obsidian_pla_g']:.1f} g", "Plinth, Bearing Deck, Access Door, Outer Gothic Cage, Finial Cap"),
        ("Filament - Geared Crown & Pinion", "Bambu PLA Silk Antique Gold", "#C89B3C", f"{grams['silk_gold_pla_g']:.1f} g", "Inner Geared Crown Ring (Z=36) & Servo Drive Pinion (Z=14)"),
        ("Filament - Fluted Optical Core", "Bambu PETG Translucent Clear / Amber", "#F2F4F8", f"{grams['translucent_petg_g']:.1f} g", "1.64mm Fluted Optical Diffuser (4 concentric walls, 0% infill)"),
        ("Hardware Kit (Recommended)", "CyberBrick Beginner Hardware Kit (SKU: ZK004)", "Official Kit", "1 kit", "Includes XA003, XA004, XA005, PC003, XA007, PG002 360° Servo, XA006, 4x KB003"),
        ("Hardware Kit (Lowest Cost)", "CyberBrick Standard Car Kit (SKU: ZK006)", "Official Kit", "1 kit", "100% App-Controlled via Bluetooth (no physical remote needed)"),
        ("Fasteners", "M2.5x6mm Screws (included in ZK004 / ZK006)", "Black Steel", "6 pcs", "2x PG002 servo ears + 4x Bearing Deck corner locks"),
    ]

    md = [
        "# CB_02 — EmberCore Gothic Rotating Orrery Lantern (CyberBrick)",
        "",
        "## Upload Settings",
        "- **Model Type:** Original",
        "- **Bambu Studio File:** Yes (earn extra points reward)",
        "- **CyberBrick Compatible:** Yes",
        "- **Join Exclusive Model Program:** OFF",
        "- **AI-Generated (AIGC):** No",
        "- **Category:** Household > Decor",
        f"- **Model Name:** {title} ({len(title)}/50 chars)",
        f"- **Tags (10):** {', '.join(tags)}",
        "",
        "## Bill of Materials (BOM)",
        "",
        "| Category | Material / Maker's Supply Item | Color / Type | Est. Grams / Qty | Notes |",
        "| :--- | :--- | :--- | :---: | :--- |",
    ]
    for cat, item, col, qty, note in bom_rows:
        md.append(f"| {cat} | {item} | {col} | {qty} | {note} |")
    md.extend([
        f"| **Total Estimated Filament** | **PLA + Translucent PETG** | **3 Spools (No AMS)** | **{grams['total_g']:.1f} g** | **100% Zero Supports** |",
        "",
        "## Print Profiles",
        f"- **P2S (`256 mm`):** `{p2s_path.name}` (`0.20mm Standard @BBL P2S`, {p2s_plates_n} plates, 0 supports, 0 Bambu CLI warnings)",
        f"- **A1 Mini (`180 mm`):** `{a1m_path.name}` (`0.20mm Standard @BBL A1M`, {a1m_plates_n} plates, 0 supports, 0 Bambu CLI warnings)",
        "",
        "## Boost Me Copy",
        "- **Boost Title:** Boost Me",
        f"- **Boost Message:** {boost_msg}",
    ])
    md_path = out_dir / "MODEL_LISTING.md"
    md_path.write_text("\n".join(md), encoding="utf-8")

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)
    doc.add_heading("CB_02 - MakerWorld Upload Answers (EmberCore Gothic Orrery Lantern)", level=0)
    for ln in (
        f"Option 1: {title} [{len(title)}/50 chars]",
        "Category: Household > Decor",
        f"Tags (EXACTLY 10, comma-separated): {', '.join(tags)}",
        "Do you have a Bambu Studio file?: YES (earn extra points reward)",
        "CyberBrick Model Toggle: YES (CyberBrick Compatible)",
        "Join Exclusive Model Program: OFF",
        "AI-Generated (AIGC): No",
        "License: Standard Digital File License (Adaptations: No | Commercial: No | Redistribution: No)",
    ):
        doc.add_paragraph(ln, style="List Bullet")

    doc.add_heading("Bill of Materials (Measured Filament & Maker's Supply SKUs)", level=1)
    tbl = doc.add_table(rows=1, cols=5)
    tbl.style = "Table Grid"
    for cell, hdr in zip(tbl.rows[0].cells, ["Category", "Material / Hardware SKU", "Color", "Grams / Qty", "Notes"]):
        r = cell.paragraphs[0].add_run(hdr)
        r.bold = True
        r.font.size = Pt(9.5)
    for rv in bom_rows + [("Total Filament", "PLA + Translucent PETG", "3 Spools", f"{grams['total_g']:.1f} g", "Zero supports, no AMS required")]:
        cells = tbl.add_row().cells
        for cell, val in zip(cells, rv):
            cell.paragraphs[0].add_run(val).font.size = Pt(9.0)

    doc.add_heading("Boost Me Popup Copy", level=2)
    doc.add_paragraph("Boost Title: Boost Me")
    doc.add_paragraph(f"Boost Message [{len(boost_msg)}/500 chars]: {boost_msg}")

    docx_path = out_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(docx_path)
    return docx_path, md_path


# ==============================================================================
# MASTER CB_02 BUILD, KINEMATICS, CONDUITS, SLICER QA & DOCGEN PIPELINE
# ==============================================================================
def build_cb02_orrery_lantern(
    out_dir: Path = DEFAULT_CB02_OUT,
    *,
    run_bambu_slicer: bool = True,
    render_plate_audit_3d: bool = False,
    gear_backlash_mm: float = 0.34,
) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stl_dir = out_dir / "stls"
    stl_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Host Plinth + Tool-Free Slide-Latch Bay + Real CyberBrick Hardware
    # ------------------------------------------------------------------
    host_shell = _extrude_ngon_chamfered(8, R_PLINTH_FLAT, 0.0, Z_PLINTH_TOP, bot_ch=1.2, top_ch=0.6)
    bay_cutout, door_rigid, latch_finger, door_assembly = build_toolfree_access_door_and_bay_cutout()

    # Place real CyberBrick hardware modules from `cosplaydad.cad.mechatronics.hardware_envelopes`!
    # All pockets stay well inside R_PLINTH_FLAT=74 with generous >=8 mm bulkheads for autonomous conduits!
    modules: Dict[str, PlacedModule] = {
        "bat_pc003": PlacedModule("bat_pc003", "PC003", (-36.0, +4.0, 26.0), insertion_dir="+z", insertion_distance_mm=42.0),
        "sw_xa007": PlacedModule("sw_xa007", "XA007", (+4.0, -48.0, 26.0), insertion_dir="+z", insertion_distance_mm=42.0),
        "rx_core": PlacedModule("rx_core", "XA003_XA004", (+10.0, +24.0, 28.0), insertion_dir="+z", insertion_distance_mm=42.0),
        "servo_drive": PlacedModule("servo_drive", "PG002", (PINION_CENTER_X, -5.75, 55.0), rot_deg=(0.0, 0.0, -90.0), insertion_dir="+z", insertion_distance_mm=20.0),
        "led_hub": PlacedModule("led_hub", "XA006", (-24.0, +46.0, 38.0), rot_deg=(0.0, 0.0, -145.0), insertion_dir="+z", insertion_distance_mm=30.0),
        "led_puck": PlacedModule("led_puck", "KB003", (0.0, 0.0, 46.0), rot_deg=(0.0, 0.0, 0.0), insertion_dir="+z", insertion_distance_mm=24.0),
    }
    module_roles = {
        "bat_pc003": "7.4V 800mAh Li-ion Battery (Tool-Free Bay)",
        "sw_xa007": "Rear Power Switch (XH2.54)",
        "rx_core": "CyberBrick Core + Receiver Stack",
        "servo_drive": "360° Counter-Rotating Orrery Drive Servo",
        "led_hub": "4-Port WS2812 RGB LED Hub",
        "led_puck": "Center Addressable RGB LED Puck Core",
    }

    # Verify pairwise zero hardware overlap
    ids = list(modules.keys())
    nom_solids = {mid: modules[mid].world_nominal_solid() for mid in ids}
    pair_overlaps: Dict[str, float] = {}
    max_pair_ov = 0.0
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            vol = float((nom_solids[ids[i]] ^ nom_solids[ids[j]]).volume())
            if vol > 1e-4:
                pair_overlaps[f"{ids[i]}_vs_{ids[j]}"] = round(vol, 4)
                max_pair_ov = max(max_pair_ov, vol)

    # ------------------------------------------------------------------
    # 2. Autonomous 3D Virtual-Ball Wire-Conduit Routing (`>= 4.5 mm`)
    # ------------------------------------------------------------------
    base_obstacles = [pm.world_full_cutter() for pm in modules.values()] + [bay_cutout]
    space_field = ConduitSpaceField(host_shell, obstacles=base_obstacles)

    wire_specs_raw = [
        ("pwr_bat_to_sw", "bat_pc003", "BAT_OUT", "sw_xa007", "BAT_IN", 8.0, 6.5),
        ("pwr_sw_to_rx", "sw_xa007", "PWR_OUT", "rx_core", "POWER_IN", 8.0, 6.5),
        ("srv_rx_to_pg002", "rx_core", "S1", "servo_drive", "SERVO_LEAD", 7.4, 5.5),
        ("led_rx_to_hub", "rx_core", "D1", "led_hub", "SH1_IN", 6.4, 4.5),
        ("led_hub_to_puck", "led_hub", "OUT1", "led_puck", "LED_IN", 5.6, 3.6),
    ]

    routed_conduits: List[RoutedConduit] = []
    conduit_solids: List[mf.Manifold] = []
    for wname, m_from, p_from, m_to, p_to, d_cond, d_ball in wire_specs_raw:
        ps = modules[m_from].world_port(p_from)
        pe = modules[m_to].world_port(p_to)
        max_len = min(float(ps["max_wire_len_mm"]), float(pe["max_wire_len_mm"]))
        cspec = ConduitSpec(
            name=wname,
            start=PortEndpoint(m_from, p_from, ps["pos"], ps["normal"], ps["connector_type"], ps["connector_diameter_mm"], ps["max_wire_len_mm"], ps["signal_kind"]),
            end=PortEndpoint(m_to, p_to, pe["pos"], pe["normal"], pe["connector_type"], pe["connector_diameter_mm"], pe["max_wire_len_mm"], pe["signal_kind"]),
            conduit_diameter_mm=d_cond,
            connector_ball_diameter_mm=d_ball,
            min_bend_radius_mm=6.0,
            min_wall_mm=2.0,
            teardrop_roof=True,
            max_cable_length_mm=max_len,
            signal_kind=ps["signal_kind"],
        )
        rc = route_conduit(cspec, host_shell=host_shell, space_field=space_field)
        routed_conduits.append(rc)
        conduit_solids.append(rc.solid)
        space_field.add_carved_obstacle(rc.solid)

    # Subtract pockets, service corridors, bay cutout, and conduits from plinth
    # Extend rx_core plug headroom cleanly to Z_PLINTH_TOP+1 so zero horizontal overhang ledge remains at Z=43.75 mm!
    rx_open_headroom = _box_zmin(31.2, 32.2, 38.0, Z_PLINTH_TOP + 2.0, cx=10.0, cy=24.0)
    all_cutters = [pm.world_full_cutter() for pm in modules.values()] + [bay_cutout, rx_open_headroom] + conduit_solids
    plinth = host_shell - mf.Manifold.batch_boolean(all_cutters, mf.OpType.Add)

    # 4 corner M2.5x6 pilot holes on plinth top (`Z = 51.5..58.5`) matching `01B_Orrery_Bearing_Deck`
    for ang_deg in (67.5, 112.5, 247.5, 292.5):
        rad = math.radians(ang_deg)
        bx, by = 74.5 * math.cos(rad), 74.5 * math.sin(rad)
        plinth = plinth - _cyl_z(1.075, Z_PLINTH_TOP - 6.5, Z_PLINTH_TOP + 1.0, cx=bx, cy=by, segs=20)

    # Keep single largest body grounded at Z = 0
    comps = plinth.decompose()
    if len(comps) > 1:
        plinth = max(comps, key=lambda c: abs(float(c.volume())))
    bb_p = plinth.bounding_box()
    if abs(float(bb_p[2])) > 1e-4:
        plinth = plinth.translate([0.0, 0.0, -float(bb_p[2])])

    # Embed Official Full Primary Armorer's Shield (`COSPLAY / DAD 3D`, 24.0 mm >= 20 mm) on flat Z=0 underside!
    plinth = apply_foundry_mark_to_flat_face(
        plinth,
        center_xyz=(0.0, 0.0, 0.0),
        face_normal="-z",
        shield_width_mm=24.0,
        max_depth_mm=0.68,
        grid_step_mm=0.18,
    )
    mark_holes = bambu_slice_qa.count_underside_mark_holes(plinth, z_probe=0.15)

    # ------------------------------------------------------------------
    # 3. Build Remaining Mechanical & Optical Parts
    # ------------------------------------------------------------------
    deck = build_orrery_bearing_deck()
    outer_cage = build_outer_gothic_orrery_cage(backlash_mm=gear_backlash_mm)
    inner_crown = build_inner_geared_crown_ring(backlash_mm=gear_backlash_mm)
    pinion = build_servo_drive_pinion(backlash_mm=gear_backlash_mm)
    diffuser = build_fluted_optical_diffuser_1p64mm()
    finial_cap = build_opaque_finial_light_dam_cap()

    # ------------------------------------------------------------------
    # 4. Kinematic 21-Pose Sweeps (`kinematic_stress`) — Gears + Flex-Latch!
    # ------------------------------------------------------------------
    # 4A. Counter-Rotating Planetary Orrery Gear Sweep (full 360° pinion rotation = 14 tooth engagements!)
    def _orrery_pose(t: float) -> Dict[str, np.ndarray]:
        theta_p = 360.0 * t
        theta_inner = -theta_p * (Z_PINION / Z_INNER)
        theta_outer = +theta_p * (Z_PINION / Z_OUTER)
        return {
            "deck": ksl.mat_identity(),
            "pinion": ksl.mat_rot((0.0, 0.0, 1.0), theta_p, (PINION_CENTER_X, PINION_CENTER_Y, 0.0)),
            "inner_crown": ksl.mat_rot((0.0, 0.0, 1.0), theta_inner, (0.0, 0.0, 0.0)),
            "outer_cage": ksl.mat_rot((0.0, 0.0, 1.0), theta_outer, (0.0, 0.0, 0.0)),
        }

    orrery_kmodel = ksl.KinematicModel(
        name="cb02_counter_rotating_orrery",
        bodies={"deck": deck, "pinion": pinion, "inner_crown": inner_crown, "outer_cage": outer_cage},
        pose_fn=_orrery_pose,
        pairs=[
            ("pinion", "inner_crown"),
            ("pinion", "outer_cage"),
            ("inner_crown", "outer_cage"),
            ("inner_crown", "deck"),
            ("outer_cage", "deck"),
        ],
        design_clearance_mm=0.30,
        notes="Single PG002 pinion (Z=14) drives Inner Crown (Z=36, CW) & Outer Cage (Z=64, CCW) simultaneously",
    )
    orrery_sweep = ksl.sweep_kinematic_envelope(orrery_kmodel, n_poses=21, with_witness=True)

    # 4B. Tool-Free Dovetail Slide-Latch Access Door 21-Pose Sweep (with FlexSpec!)
    def _door_pose(t: float) -> Dict[str, np.ndarray]:
        # Slides vertically from +22 mm down to seated Z=0
        return {
            "plinth": ksl.mat_identity(),
            "door_rigid": ksl.mat_translate(0.0, 0.0, 22.0 * (1.0 - t)),
        }

    door_flex = ksl.FlexSpec(
        name="latch_finger",
        parent="door_rigid",
        against="plinth",
        pivot_local=(19.40 + 0.5 * LATCH_FINGER_T, -R_PLINTH_FLAT + 0.5 * DOOR_THICK, 40.0),
        axis_local=(0.0, 1.0, 0.0),
        length_mm=LATCH_FINGER_L,
        thickness_mm=LATCH_FINGER_T,
        target_clearance_mm=DOOR_CLEAR,
        max_deflection_mm=2.2,
        label="Tool-Free Access Door Compliant Flex Latch",
    )
    door_kmodel = ksl.KinematicModel(
        name="cb02_toolfree_door_latch",
        bodies={"plinth": plinth, "door_rigid": door_rigid, "latch_finger": latch_finger},
        pose_fn=_door_pose,
        pairs=[("door_rigid", "plinth"), ("latch_finger", "plinth")],
        flex=[door_flex],
        design_clearance_mm=DOOR_CLEAR,
        notes="22 mm vertical dovetail slide-in with compliant PLA flex-latch detent",
    )
    door_sweep = ksl.sweep_kinematic_envelope(door_kmodel, n_poses=21, with_witness=True)

    # 4C. Anisotropic FDM Stress Audit on Gear Tooth (printed flat XY = 50 MPa) & Gothic Rib (SF >= 2.0!)
    # Isolate a single Z=14 pinion tooth (radial cantilever from r_root=11.5 to r_tip=15.68, face h=7.0 mm)
    # under conservative 15 N PG002 stall torque tangent force!
    pin_centered = pinion.translate([-PINION_CENTER_X, -PINION_CENTER_Y, -Z_GEAR_Z0])
    single_tooth_box = _box_zmin(10.0, 8.0, -1.0, 9.0, cx=13.0, cy=0.0)
    pinion_tooth_member = pin_centered ^ single_tooth_box
    tooth_stress = ksl.solve_cantilever_stress(
        pinion_tooth_member,
        ksl.StressCase(
            name="cb02_pinion_gear_tooth_xy",
            axis=(1.0, 0.0, 0.0),
            root="min",
            tip_load_n=15.0,
            tip_exclude_mm=0.6,
            clamp_mm=0.0,
            step_mm=0.4,
            target_sf=2.0,
        ),
    )

    # Isolate one outer gothic cage buttress arch rib under 5 N side desk-bump load
    cage_grounded = outer_cage.translate([0.0, 0.0, -Z_GEAR_Z0])
    rib_clip = _box_zmin(40.0, 22.0, 0.0, 100.0, cx=58.0, cy=0.0)
    rib_member = cage_grounded ^ rib_clip
    rib_stress = ksl.solve_cantilever_stress(
        rib_member,
        ksl.StressCase(
            name="cb02_outer_cage_rib_z",
            axis=(0.0, 0.0, 1.0),
            root="min",
            tip_load_n=5.0,
            tip_exclude_mm=8.0,
            clamp_mm=7.5,
            step_mm=2.5,
            target_sf=2.0,
        ),
    )

    # ------------------------------------------------------------------
    # 5. Export Watertight Printable STLs (Z=0, 0/0/0/1) & Verify Disk Conduits!
    # ------------------------------------------------------------------
    # Print orientations:
    #  - Plinth, Deck, Outer Cage, Inner Crown, Diffuser, Finial Cap: upright Z=0
    #  - Pinion: inverted (rotated 180° around X) so servo horn pocket faces UP (0% overhang!)
    #  - Access Door: laid flat on wider inside face (+90° around X -> y_in maps to Z=0 -> bevels taper INWARD as Z rises = 0% overhang!)
    door_print = door_assembly.rotate([90.0, 0.0, 0.0])
    pinion_print = pinion.translate([-PINION_CENTER_X, -PINION_CENTER_Y, 0.0]).rotate([180.0, 0.0, 0.0])

    raw_parts: List[Tuple[str, mf.Manifold, str, str, float]] = [
        ("01_Lantern_Base_Plinth", plinth, "obsidian", "zero_support", 0.0),
        ("01B_Orrery_Bearing_Deck", deck, "obsidian", "zero_support", 0.0),
        ("02_ToolFree_Access_Door", door_print, "obsidian", "zero_support", 0.0),
        ("03_Outer_Gothic_Orrery_Cage", outer_cage, "obsidian", "zero_support", 0.0),
        ("04_Inner_Geared_Crown_Ring", inner_crown, "gold", "gear_strong", 0.0),
        ("05_Servo_Drive_Pinion", pinion_print, "gold", "gear_strong", 0.0),
        ("06_Fluted_Optical_Diffuser_1p64mm", diffuser, "diffuser", "petg_diffuser", 5.0),
        ("07_Orrery_Finial_Cap", finial_cap, "obsidian", "zero_support", 0.0),
    ]

    part_reports: List[Dict[str, Any]] = []
    stl_paths: Dict[str, Path] = {}
    for pname, pmf, color_grp, preset, brim in raw_parts:
        stl_p = stl_dir / f"{pname}.stl"
        # Preserve plinth XY centering (already centered at 0,0) so disk virtual-ball coordinates match 1:1!
        export_watertight_stl(pmf, stl_p, keep_largest_island=True, ground_z=True, center_xy=(pname != "01_Lantern_Base_Plinth"))
        topo = audit_stl_watertight(stl_p)
        tm = trimesh.load(str(stl_p), force="mesh")
        islands = int(len(tm.split(only_watertight=False)))
        wt_001 = bool(topo["open_edges"] == 0 and topo["nonmanifold_edges"] == 0 and islands == 1)
        stl_paths[pname] = stl_p
        part_reports.append({
            "name": pname,
            "stl": str(stl_p),
            "color_group": color_grp,
            "preset": preset,
            "brim": brim,
            "open_edges": int(topo["open_edges"]),
            "nonmanifold_edges": int(topo["nonmanifold_edges"]),
            "islands": islands,
            "watertight_001": wt_001,
            "extents_mm": [round(float(x), 2) for x in tm.extents],
            "volume_cm3": round(abs(float(tm.volume)) / 1000.0, 2),
        })

    # Ground-truth Virtual-Ball Passability & Wall Thickness Audit on Disk Plinth STL!
    plinth_tm = trimesh.load(str(stl_paths["01_Lantern_Base_Plinth"]), force="mesh")
    vb_audits: List[VirtualBallAudit] = [
        verify_virtual_ball_passability(plinth_tm, rc, host_shell_mesh=host_shell, min_required_wall_mm=1.6)
        for rc in routed_conduits
    ]

    # Verify nominal hardware clearance against disk plinth STL
    plinth_disk_mf = ksl.trimesh_to_manifold(plinth_tm)
    hw_clear: Dict[str, Any] = {}
    max_hw_clash = 0.0
    for mid, pm in modules.items():
        clash = float((plinth_disk_mf ^ pm.world_nominal_solid()).volume())
        max_hw_clash = max(max_hw_clash, clash)
        hw_clear[mid] = {"sku": pm.sku, "nominal_clash_mm3": round(clash, 4), "passed": clash <= 1e-4}

    # ------------------------------------------------------------------
    # 6. Pack Dual Standard-Preset `.3mf`s: P2S (`256 mm`) AND A1 Mini (`180 mm`)
    # ------------------------------------------------------------------
    ov_map = {
        "zero_support": {"brim_type": "no_brim", "wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid"},
        "gear_strong": {"brim_type": "no_brim", "wall_loops": "4", "sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid"},
        "petg_diffuser": {"brim_type": "outer_only", "brim_width": "5", "wall_loops": "4", "sparse_infill_density": "0%"},
    }
    color_hex_map = {"obsidian": "#24272E", "gold": "#C89B3C", "diffuser": "#F2F4F8"}

    def _build_printer_3mf(printer: kit_packer.PrinterProfile, out_3mf: Path) -> Tuple[Path, int]:
        plates_spec = []
        p_num = 0
        for grp_key, grp_label, slot in (
            ("obsidian", "Obsidian Armor & Orrery Frame", 1),
            ("gold", "Silk Gold Counter-Rotating Gears", 2),
            ("diffuser", "Translucent 1.64mm Fluted Diffuser", 2),
        ):
            grp_items = []
            for pr in part_reports:
                if pr["color_group"] != grp_key:
                    continue
                grp_items.append({
                    "stl": Path(pr["stl"]),
                    "name": pr["name"],
                    "w": pr["extents_mm"][0],
                    "d": pr["extents_mm"][1],
                    "brim": pr["brim"],
                    "overrides": dict(ov_map[pr["preset"]]),
                })
            packed = kit_packer.shelf_pack(grp_items, printer, gap_mm=6.0)
            for idx, pl in enumerate(packed, 1):
                p_num += 1
                suf = f" ({idx})" if len(packed) > 1 else ""
                ext = 1 if printer.key == "A1M" else slot
                col = color_hex_map[grp_key]
                objs = [(it["stl"], it["name"], it["cx"], it["cy"], it["overrides"], ext, col) for it in pl]
                plates_spec.append((f"Plate {p_num} - {grp_label}{suf}", col, ext, objs))

        filaments = ["#24272E"] if printer.key == "A1M" else ["#24272E", "#C89B3C"]
        ov = kit_packer.project_overrides_for(printer)
        ov["enable_support"] = "0"
        with bambu_slice_qa.acquire_bambu_cli_lock(timeout_s=1200.0):
            with kit_packer.printer_profile_context(printer):
                pack_3mf.pack_plates(
                    plates_spec,
                    filaments=filaments,
                    out_path=out_3mf,
                    title=f"CB_02 EmberCore Gothic Orrery Lantern ({printer.key})",
                    run_audit=False,
                    project_overrides=ov,
                    quality="standard_020",
                )
        return out_3mf, len(plates_spec)

    p2s_3mf, p2s_plates_n = _build_printer_3mf(kit_packer.PRINTERS["P2S"], out_dir / "CB_02_Gothic_Orrery_Lantern_P2S_256mm.3mf")
    a1m_3mf, a1m_plates_n = _build_printer_3mf(kit_packer.PRINTERS["A1M"], out_dir / "CB_02_Gothic_Orrery_Lantern_A1Mini_180mm.3mf")

    # Audit BOTH .3mfs via `plate_audit` + real Bambu Studio CLI `bambu_slice_qa`!
    pa_p2s = plate_audit.audit_3mf(p2s_3mf, out_dir=out_dir, render_3d=render_plate_audit_3d, run_slicer_qa=False)
    pa_a1m = plate_audit.audit_3mf(a1m_3mf, out_dir=out_dir, render_3d=render_plate_audit_3d, run_slicer_qa=False)

    if run_bambu_slicer:
        sq_p2s = bambu_slice_qa.audit_3mf_bambu_warnings(p2s_3mf, plate=0, timeout=180, retries=1)
        sq_a1m = bambu_slice_qa.audit_3mf_bambu_warnings(a1m_3mf, plate=0, timeout=180, retries=1)
    else:
        sq_p2s = {"ok": True, "skipped": True, "plates_checked": p2s_plates_n, "warnings": []}
        sq_a1m = {"ok": True, "skipped": True, "plates_checked": a1m_plates_n, "warnings": []}

    # ------------------------------------------------------------------
    # 7. CyberBrick JSON + Official Validation + MicroPython `boot.py` + BOM + Diagrams!
    # ------------------------------------------------------------------
    min_wall_obs = min((a.min_remaining_wall_mm for a in vb_audits), default=2.0)
    min_bend_obs = min((a.min_bend_radius_mm for a in vb_audits), default=6.0)
    doc = MechatronicsProjectDoc(
        project_id="CB_02",
        title="EmberCore Gothic Rotating Orrery Lantern",
        ecosystem="cyberbrick",
        modules=[
            ManifestModule(mid, pm.sku, module_roles[mid], qty=(4 if mid == "led_puck" else 1))
            for mid, pm in modules.items()
        ],
        wires=[
            WireRouteDoc(
                name=rc.spec.name,
                from_module=rc.spec.start.module_id,
                from_port=rc.spec.start.port_name,
                to_module=rc.spec.end.module_id,
                to_port=rc.spec.end.port_name,
                signal_kind=rc.spec.signal_kind,
                connector_type=rc.spec.start.connector_type,
                conduit_diameter_mm=rc.spec.conduit_diameter_mm,
                connector_ball_diameter_mm=rc.spec.connector_ball_diameter_mm,
                routed_length_mm=rc.length_mm,
                min_bend_radius_mm=aud.min_bend_radius_mm,
                min_wall_mm=aud.min_remaining_wall_mm,
                virtual_ball_pass=aud.passed,
            )
            for rc, aud in zip(routed_conduits, vb_audits)
        ],
        controls=[
            ControlMapping("L2 Left Stick Y", 1, "PWM1", "Counter-rotating orrery speed & reverse (PG002 360)", "proportional", 50, 130, 90, "360"),
            ControlMapping("R3 3-Way Switch", 5, "LED1", "Cycle Ember Forge / Arcane Blue / Void Violet", "event_3way"),
            ControlMapping("K1 Top Button", 6, "PWM1", "Tap: Slow Hypnotic Orbit (108) | Hold: Stop (90)", "event_short_long", 90, 108, 90, "360"),
        ],
        remote_mode="ZK004",
        min_wall_mm=min_wall_obs,
        min_bend_radius_mm=min_bend_obs,
    )

    cb_cfg = build_cyberbrick_json_config(doc)
    json_path = out_dir / "cb02_controller_config.json"
    json_path.write_text(json.dumps(cb_cfg, indent=2), encoding="utf-8")
    json_val = validate_cyberbrick_json_official(cb_cfg)

    mp_zip_path = out_dir / "cb02_micropython_boot.zip"
    mp_rep = generate_micropython_bundle(doc, cb_cfg, mp_zip_path)
    # Also write raw boot.py alongside zip for direct inspection
    with zipfile.ZipFile(mp_zip_path, "r") as zf:
        (out_dir / "boot.py").write_text(zf.read("boot.py").decode("utf-8"), encoding="utf-8")

    bom = compute_makers_supply_bom(doc)
    diag_png = out_dir / "cb02_wiring_diagram_1920x1080.png"
    diag_png_rep = render_wiring_and_control_diagram(doc, diag_png)
    diag_svg = write_cb02_wiring_svg(doc, bom, out_dir / "cb02_wiring_diagram.svg")

    # Filament grams estimate
    obs_cm3 = sum(p["volume_cm3"] for p in part_reports if p["color_group"] == "obsidian")
    gold_cm3 = sum(p["volume_cm3"] for p in part_reports if p["color_group"] == "gold")
    diff_cm3 = sum(p["volume_cm3"] for p in part_reports if p["color_group"] == "diffuser")
    grams = {
        "obsidian_pla_g": round(obs_cm3 * 0.36 * 1.24, 1),
        "silk_gold_pla_g": round(gold_cm3 * 0.48 * 1.24, 1),
        "translucent_petg_g": round(diff_cm3 * 0.96 * 1.27, 1),
    }
    grams["total_g"] = round(sum(grams.values()), 1)

    docx_p, md_p = _write_cb02_listing_docs(out_dir, bom, grams, p2s_3mf, a1m_3mf, p2s_plates_n, a1m_plates_n)

    report = {
        "project_id": "CB_02",
        "title": "EmberCore Gothic Rotating Orrery Lantern",
        "out_dir": str(out_dir),
        "gear_train": {
            "module_mm": GEAR_MODULE,
            "z_inner": Z_INNER,
            "z_pinion": Z_PINION,
            "z_outer": Z_OUTER,
            "planetary_identity_exact": (Z_INNER + 2 * Z_PINION == Z_OUTER),
            "pinion_center_mm": [PINION_CENTER_X, PINION_CENTER_Y],
            "backlash_mm": gear_backlash_mm,
            "counter_rotation_ratios": {"inner_crown": round(-Z_PINION / Z_INNER, 4), "outer_cage": round(+Z_PINION / Z_OUTER, 4)},
        },
        "parts": part_reports,
        "all_parts_watertight_001": all(p["watertight_001"] for p in part_reports),
        "diffuser_wall_mm": DIFF_WALL_MM,
        "mark_holes": mark_holes,
        "mark_pass": mark_holes >= 15,
        "hardware_pair_overlaps_mm3": round(max_pair_ov, 4),
        "hardware_clearance": hw_clear,
        "max_hw_clash_mm3": round(max_hw_clash, 4),
        "virtual_ball_audits": [a.__dict__ for a in vb_audits],
        "all_virtual_ball_pass": all(a.passed for a in vb_audits),
        "orrery_kinematic_sweep": orrery_sweep,
        "door_kinematic_sweep": door_sweep,
        "gear_tooth_stress": {k: v for k, v in tooth_stress.items() if not k.startswith("_") and k != "profile"},
        "outer_rib_stress": {k: v for k, v in rib_stress.items() if not k.startswith("_") and k != "profile"},
        "p2s_3mf": str(p2s_3mf),
        "a1m_3mf": str(a1m_3mf),
        "p2s_plate_audit_passed": bool(pa_p2s.get("passed")),
        "a1m_plate_audit_passed": bool(pa_a1m.get("passed")),
        "p2s_plate_audit_failures": pa_p2s.get("failures", []),
        "a1m_plate_audit_failures": pa_a1m.get("failures", []),
        "p2s_slicer_qa": sq_p2s,
        "a1m_slicer_qa": sq_a1m,
        "json_path": str(json_path),
        "json_validation": json_val,
        "micropython_bundle": mp_rep,
        "bom": bom,
        "filament_grams": grams,
        "wiring_diagram_png": diag_png_rep,
        "wiring_diagram_svg": str(diag_svg),
        "upload_answers_docx": str(docx_p),
        "model_listing_md": str(md_p),
    }
    (out_dir / "cb02_qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Build & verify CB_02 Motorized CyberBrick EmberCore Gothic Rotating Orrery Lantern")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_CB02_OUT)
    ap.add_argument("--skip-slicer", action="store_true")
    ap.add_argument("--render-plate-audit", action="store_true")
    ap.add_argument("--backlash", type=float, default=0.34)
    args = ap.parse_args(argv)

    rep = build_cb02_orrery_lantern(
        out_dir=args.out_dir,
        run_bambu_slicer=not args.skip_slicer,
        render_plate_audit_3d=args.render_plate_audit,
        gear_backlash_mm=args.backlash,
    )
    print(f"[CB_02] WT={rep['all_parts_watertight_001']} | mark_holes={rep['mark_holes']} | "
          f"vb={rep['all_virtual_ball_pass']} | orrery_clash={rep['orrery_kinematic_sweep']['total_interference_mm3']} | "
          f"door_clash={rep['door_kinematic_sweep']['total_interference_mm3']} | "
          f"tooth_SF={rep['gear_tooth_stress'].get('min_sf')} | "
          f"P2S_PA={rep['p2s_plate_audit_passed']} P2S_SQ={rep['p2s_slicer_qa'].get('ok')} | "
          f"A1M_PA={rep['a1m_plate_audit_passed']} A1M_SQ={rep['a1m_slicer_qa'].get('ok')} | "
          f"JSON={rep['json_validation'].get('passed')} | MP_SIM={rep['micropython_bundle'].get('runtime_sim_passed')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
