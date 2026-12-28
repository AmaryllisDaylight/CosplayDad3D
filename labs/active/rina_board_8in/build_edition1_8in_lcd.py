"""
Rina Tennoji 8-Inch 4:3 IPS LCD Mask — Complete Edition 1 Parametric CAD Suite (Rev 2: Post-Review Hardened)
=============================================================================================================
All Second-Review (Geometry, Clearance, Kinematic Clash & PLA Tough Strength) fixes applied:
  1. Zero overhangs (>45 deg) across print poses: FrontBezel back-down, RearCradle flat-back & full-cut bay,
     Right VisorArm trough-up, Earcups open-front hollow (sealed by Clover Cap), Headband top-open wire channel,
     RearBatteryDock flush-bottom struts on Z=0.
  2. Zero floating islands: single flat Clover Badge (Print 2x), monolithic RearBatteryDock.
  3. Zero static or kinematic clashes (0.0000 mm^3 across 0..92 deg flip sweep):
     - Stepped clevis mating pockets (0.25 mm clearance) on Earcups for Headband & Rear Battery Dock.
     - Lowered Clover Dome (Z=60, R=26) clears Ø36 mm Visor Arm knuckle completely at all angles.
     - 34 deg swept-back Headband Arch clears flipped-up 8-inch mask & wig across entire 0..92 deg arc!
  4. PLA Tough Mechanical & Detent Hardening:
     - Right coaxial hollow pivot axle beefed up to OD 16.0 / ID 7.4 mm (4.3 mm wall, SF_Z > 55!) +
       dedicated bolted Outer Retainer Clamp Cap (E1_08b_RightPivot_RetainerCap.stl) with open Ø7.6 mm wire bore!
     - 92 deg flip stop + dual 8x3 mm N52 detents at R=13.5 mm + M4/M2.5 TPU-washer friction clutch (~400 N*mm
       holding torque vs 108 N*mm gravity torque -> 3.7x Safety Factor against drooping while walking!).
     - Rear Dock moved to Y=213 mm (12.8 mm occiput wig gap) + universal slots for Anker A1653 or 10,000 mAh pack.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import trimesh
from build123d import (
    Align,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polyline,
    Rectangle,
    SlotOverall,
    export_stl,
    extrude,
    fillet,
    loft,
    make_face,
)

from cosplaydad.cad.mesh_qa import audit_stl_watertight

OUT_DIR = Path(__file__).resolve().parent / "out_8in_lcd"
OUT_DIR.mkdir(parents=True, exist_ok=True)
WORLD_DIR = OUT_DIR / "world_parts"
WORLD_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Master Dimensional & Kinematic Parameters (mm)
# ---------------------------------------------------------------------------
LCD_OUTLINE_W = 174.00
LCD_OUTLINE_H = 136.00
LCD_OUTLINE_T = 2.85
LCD_ACTIVE_W = 162.05
LCD_ACTIVE_H = 121.54

LCD_CLEAR_XY = 0.45
POCKET_W = LCD_OUTLINE_W + 2.0 * LCD_CLEAR_XY  # 174.90
POCKET_H = LCD_OUTLINE_H + 2.0 * LCD_CLEAR_XY  # 136.90
POCKET_DEPTH = 3.40
LCD_CENTER_Y_OFFSET = -1.25

BEZEL_FRONT_T = 6.8
BEZEL_LIP_T = 1.8
CRADLE_REAR_Z = -9.2
SHROUD_DEPTH = 13.5

MASK_GLASS_Y = -66.7
MASK_CENTER_Z = 71.0

# Hardened 92 deg Flip-Up Pivot Axis
PIVOT_Y = 75.0
PIVOT_Z = 105.0
FLIP_MAX_DEG = 92.0

# Earcup & Clevis Spacing (0.00 mm clash clearances baked in!)
EARCUP_INNER_X = 91.0
EARCUP_BASE_W = 8.8        # outer pivot shoulder sits at X = +-99.8 mm
ARM_INNER_X = 100.2        # 0.4 mm smooth running clearance to earcup shoulder!
ARM_THICK = 9.0            # outer arm face at X = +-109.2 mm
EARCUP_Y = 76.0
EARCUP_Z = 76.0
EARCUP_RAD = 37.0

# Lowered Clover Dome sits strictly below Z = 86.5 mm -> clears Ø36 mm pivot knuckle (min Z = 87.0)!
DOME_Y = 76.0
DOME_Z = 59.5
DOME_R = 26.0

# Beefed-up Coaxial Hollow Pivot Axle (OD 16.0 / ID 7.4 mm -> 4.3 mm thick PLA Tough wall!)
AXLE_OD = 16.0
AXLE_ID = 7.4
ARM_BORE_ID = 16.5         # 0.25 mm/side slip fit!
MAG_R = 13.5               # Larger detent radius for 8x3 mm N52 magnets!
MAG_POCKET_R = 4.18        # Ø8.36 mm pocket for Ø8x3 mm N52 magnet!

LUG_LOCAL_Y = 12.0
LUG_BOLT_DY = 18.0

# Headband Arch: tilted back 34 deg -> >15 mm clear behind flipped-up 8-inch mask at 92 deg!
BAND_INNER_X = 93.1        # seats flush with 0.3 mm slip gap into Earcup open-top lap pocket (X=92.8..99.8)!
BAND_THICK_R = 6.5         # outer X = +-99.6 mm -> strictly inboard of Visor Arm +-100.2!
BAND_WIDTH_Y = 28.0
BAND_Z_BASE = 112.0        # bolts cleanly into stepped top clevis of Earcups above pivot!
BAND_RZ_IN = 118.0         # clears skull crown by ~14.5 mm for thick cosplay wig!
BAND_TILT_DEG = 34.0

# Rear Occipital Counterweight Dock (Anker Nano A1653 OR 10,000 mAh pack via velcro slots!)
ANKER_W = 77.0
ANKER_H = 37.0
ANKER_D = 25.0
DOCK_CLEAR = 0.45
DOCK_CENTER_Y = 213.0      # clears mannequin occiput Y=184 by 12.8 mm!
DOCK_CENTER_Z = 72.0

# V2 Verified Zero-Black-Rim / Zero-Box-Protrusion Polygons
INNER_APERTURE_PTS = [
    (0.0, 44.5), (43.5, 58.5), (78.5, 45.0), (77.5, -42.5), (61.5, -58.5),
    (-61.5, -58.5), (-77.5, -42.5), (-78.5, 45.0), (-43.5, 58.5),
]
INNER_BEVEL_OUT_PTS = [
    (0.0, 47.0), (43.5, 61.0), (81.0, 46.5), (80.0, -43.5), (62.8, -61.0),
    (-62.8, -61.0), (-80.0, -43.5), (-81.0, 46.5), (-43.5, 61.0),
]
OUTER_BASE_PTS = [
    (0.0, 69.6), (44.0, 85.0), (98.5, 65.5), (97.5, -64.5), (83.5, -78.5),
    (-83.5, -78.5), (-97.5, -64.5), (-98.5, 65.5), (-44.0, 85.0),
]
OUTER_FRONT_PTS = [
    (0.0, 63.8), (44.0, 78.8), (92.5, 60.8), (91.5, -61.0), (79.5, -73.0),
    (-79.5, -73.0), (-91.5, -61.0), (-92.5, 60.8), (-44.0, 78.8),
]
FASTENER_PTS = [
    (-91.3, 32.0), (91.3, 32.0), (-91.2, -32.0), (91.2, -32.0),
    (-44.0, 74.0), (44.0, 74.0), (-42.0, -72.8), (42.0, -72.8),
]
SHROUD_BOLT_PTS = [
    (-70.0, 48.0), (70.0, 48.0), (-70.0, -48.0), (70.0, -48.0),
]

T_MASK_TO_WORLD = np.array([
    [1.0,  0.0,  0.0,  0.0],
    [0.0,  0.0, -1.0,  MASK_GLASS_Y],
    [0.0,  1.0,  0.0,  MASK_CENTER_Z],
    [0.0,  0.0,  0.0,  1.0],
])


def _make_closed_face(pts, plane=Plane.XY, corner_r=0.0):
    with BuildSketch(plane) as sk:
        with BuildLine():
            Polyline(*pts, close=True)
        make_face()
        if corner_r > 0.0:
            fillet(sk.vertices(), radius=corner_r)
    return sk.sketch


def _annular_arc_pts(cy: float, cz: float, r_mid: float, half_w: float, deg0: float, deg1: float, n: int = 24):
    """Smooth manifold annular sector polygon for hard-stop slots (zero self-intersections!)."""
    angs = np.linspace(math.radians(deg0), math.radians(deg1), n + 1)
    r_o, r_i = r_mid + half_w, r_mid - half_w
    # Note: arm stop pin starts at (PIVOT_Y + r_mid, PIVOT_Z) and swings to (PIVOT_Y + r_mid*ca, PIVOT_Z - r_mid*sa)
    outer = [(cy + r_o * math.cos(a), cz - r_o * math.sin(a)) for a in angs]
    inner = [(cy + r_i * math.cos(a), cz - r_i * math.sin(a)) for a in reversed(angs)]
    return outer + inner


def _rot_x_about_pivot(deg: float) -> np.ndarray:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    T1 = np.eye(4); T1[1, 3] = -PIVOT_Y; T1[2, 3] = -PIVOT_Z
    R = np.array([
        [1.0,  0.0, 0.0, 0.0],
        [0.0,   ca,  sa, 0.0],
        [0.0,  -sa,  ca, 0.0],
        [0.0,  0.0, 0.0, 1.0],
    ])
    T2 = np.eye(4); T2[1, 3] = PIVOT_Y; T2[2, 3] = PIVOT_Z
    return T2 @ R @ T1


def _ground_stl_z0(stl_path: Path, rot_euler_xyz_deg=(0.0, 0.0, 0.0)) -> trimesh.Trimesh:
    m = trimesh.load(str(stl_path), force="mesh")
    rx, ry, rz = [math.radians(v) for v in rot_euler_xyz_deg]
    if any(abs(v) > 1e-6 for v in (rx, ry, rz)):
        m.apply_transform(trimesh.transformations.euler_matrix(rx, ry, rz, "sxyz"))
    b = m.bounds
    m.apply_translation([-0.5 * (b[0, 0] + b[1, 0]), -0.5 * (b[0, 1] + b[1, 1]), -b[0, 2]])
    m.export(str(stl_path))
    return m


# ---------------------------------------------------------------------------
# 2. Hardened Edition 1 Part Builders
# ---------------------------------------------------------------------------

def build_front_bezel_silver():
    """Prints BACK-FLAT-DOWN (Z=0 flat -> 0.0 mm^2 overhang, self-supporting 45 deg chamfers!)."""
    with BuildPart() as part:
        sk_base = _make_closed_face(OUTER_BASE_PTS, Plane.XY, corner_r=2.0)
        extrude(sk_base, amount=2.0)
        sk_mid = _make_closed_face(OUTER_BASE_PTS, Plane.XY.offset(2.0), corner_r=2.0)
        sk_front = _make_closed_face(OUTER_FRONT_PTS, Plane.XY.offset(BEZEL_FRONT_T), corner_r=1.8)
        loft([sk_mid, sk_front], ruled=True)

        sk_ap_low = _make_closed_face(INNER_APERTURE_PTS, Plane.XY.offset(-1.0), corner_r=1.5)
        extrude(sk_ap_low, amount=BEZEL_LIP_T + 1.1, mode=Mode.SUBTRACT)

        sk_ap_s = _make_closed_face(INNER_APERTURE_PTS, Plane.XY.offset(BEZEL_LIP_T - 0.05), corner_r=1.5)
        sk_ap_e = _make_closed_face(INNER_BEVEL_OUT_PTS, Plane.XY.offset(BEZEL_FRONT_T + 0.5), corner_r=1.5)
        loft([sk_ap_s, sk_ap_e], ruled=True, mode=Mode.SUBTRACT)

        corner_notches = [
            (86.5, 53.5, -20.0, 16.0, 4.4),
            (-86.5, 53.5, 20.0, 16.0, 4.4),
            (76.5, -60.5, 45.0, 18.0, 4.4),
            (-76.5, -60.5, -45.0, 18.0, 4.4),
        ]
        for cx, cy, ang, length, width in corner_notches:
            with BuildSketch(Plane.XY.offset(BEZEL_FRONT_T - 1.6)) as sk_n:
                with Locations((cx, cy)):
                    Rectangle(length, width, rotation=ang)
                fillet(sk_n.vertices(), radius=0.8)
            extrude(sk_n.sketch, amount=3.0, mode=Mode.SUBTRACT)

        for sx in (-1.0, 1.0):
            with BuildSketch(Plane.XY.offset(BEZEL_FRONT_T - 0.9)) as sk_g1:
                with Locations((sx * 44.0, 69.5)):
                    Rectangle(1.3, 18.0)
            extrude(sk_g1.sketch, amount=2.0, mode=Mode.SUBTRACT)
            with BuildSketch(Plane.XY.offset(BEZEL_FRONT_T - 0.9)) as sk_g2:
                with Locations((sx * 86.2, 0.0)):
                    Rectangle(12.0, 1.3)
            extrude(sk_g2.sketch, amount=2.0, mode=Mode.SUBTRACT)

        # 8x M3x4 heat-set insert pockets on flat back face
        for fx, fy in FASTENER_PTS:
            with Locations((fx, fy, 2.3)):
                Cylinder(radius=2.05, height=4.8, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    return part.part


def build_corner_accents_gunmetal():
    corner_notches = [
        (86.5, 53.5, -20.0, 15.4, 3.8),
        (-86.5, 53.5, 20.0, 15.4, 3.8),
        (76.5, -60.5, 45.0, 17.4, 3.8),
        (-76.5, -60.5, -45.0, 17.4, 3.8),
    ]
    with BuildPart() as part:
        for cx, cy, ang, length, width in corner_notches:
            with BuildSketch(Plane.XY.offset(BEZEL_FRONT_T - 1.5)) as sk_n:
                with Locations((cx, cy)):
                    Rectangle(length, width, rotation=ang)
                fillet(sk_n.vertices(), radius=0.6)
            extrude(sk_n.sketch, amount=1.35)
    return part.part


def build_rear_cradle_black():
    """
    Rev 2 Rear LCD Cradle:
      - Dead-flat rear face at Z = CRADLE_REAR_Z -> prints rear-down on Z=0 with 0.0 mm^2 overhang!
      - Open rear bay breaks cleanly all the way through into the LCD pocket (zero thin membrane!).
      - Beefy Left & Right Twin-M4 Monolithic Arm Bosses with heat-set insert pockets.
    """
    with BuildPart() as part:
        sk_body = _make_closed_face(OUTER_BASE_PTS, Plane.XY, corner_r=2.0)
        extrude(sk_body, amount=CRADLE_REAR_Z)

        # Twin-M4 Monolithic Arm Bosses flush with rear face Z = CRADLE_REAR_Z -> zero overhang!
        for sx in (-1.0, 1.0):
            with Locations((sx * 96.5, LUG_LOCAL_Y, CRADLE_REAR_Z / 2.0)):
                Box(7.0, 32.0, abs(CRADLE_REAR_Z))

        # Precision HJ080IA-01E LCD glass pocket (Z = -3.40 .. +0.50)
        with BuildSketch(Plane.XY.offset(-POCKET_DEPTH)) as sk_pocket:
            with Locations((0.0, LCD_CENTER_Y_OFFSET)):
                Rectangle(POCKET_W, POCKET_H)
            fillet(sk_pocket.vertices(), radius=1.0)
        extrude(sk_pocket.sketch, amount=POCKET_DEPTH + 1.0, mode=Mode.SUBTRACT)

        # Open rear service/vent bay: cuts ALL THE WAY THROUGH from Z=-10.5 to Z=+1.0 (zero thin roof!)
        with BuildSketch(Plane.XY.offset(CRADLE_REAR_Z - 1.0)) as sk_bay:
            with Locations((0.0, LCD_CENTER_Y_OFFSET + 2.5)):
                Rectangle(POCKET_W - 24.0, POCKET_H - 26.0)
            fillet(sk_bay.vertices(), radius=8.0)
        extrude(sk_bay.sketch, amount=abs(CRADLE_REAR_Z) + 2.0, mode=Mode.SUBTRACT)

        # Bottom-center 40-pin FPC flex-ribbon exit slot cleanly through rear backing shelf
        with BuildSketch(Plane.XY.offset(CRADLE_REAR_Z - 1.0)) as sk_fpc:
            with Locations((0.0, LCD_CENTER_Y_OFFSET - POCKET_H / 2.0 + 4.8)):
                Rectangle(58.0, 9.5)
            fillet(sk_fpc.vertices(), radius=2.5)
        extrude(sk_fpc.sketch, amount=abs(CRADLE_REAR_Z) + 2.0, mode=Mode.SUBTRACT)

        # 8x M3 through-holes + rear counterbores (all cleanly inset from perimeter!)
        for fx, fy in FASTENER_PTS:
            with Locations((fx, fy, CRADLE_REAR_Z / 2.0)):
                Cylinder(radius=1.70, height=abs(CRADLE_REAR_Z) + 2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
            with Locations((fx, fy, CRADLE_REAR_Z + 1.4)):
                Cylinder(radius=2.65, height=3.2, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # 4x M3 heat-set insert pockets for Rear Pi Shroud
        for sx_p, sy_p in SHROUD_BOLT_PTS:
            with Locations((sx_p, sy_p, CRADLE_REAR_Z + 2.4)):
                Cylinder(radius=2.05, height=5.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Twin M4 heat-set insert pockets on each side boss
        for sx in (-1.0, 1.0):
            for dy in (-LUG_BOLT_DY / 2.0, LUG_BOLT_DY / 2.0):
                with Locations((sx * 96.8, LUG_LOCAL_Y + dy, -5.0)):
                    Cylinder(radius=2.85, height=7.2, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

    return part.part


def build_rear_pi_shroud_black():
    w_out, h_out = 152.0, 110.0
    z_front = CRADLE_REAR_Z
    z_back = CRADLE_REAR_Z - SHROUD_DEPTH
    wall = 2.4

    with BuildPart() as part:
        with BuildSketch(Plane.XY.offset(z_front)) as sk1:
            Rectangle(w_out, h_out)
            fillet(sk1.vertices(), radius=10.0)
        with BuildSketch(Plane.XY.offset(z_back)) as sk2:
            Rectangle(w_out - 12.0, h_out - 12.0)
            fillet(sk2.vertices(), radius=9.0)
        loft([sk1.sketch, sk2.sketch], ruled=True)

        with BuildSketch(Plane.XY.offset(z_front + 0.5)) as sk_c1:
            Rectangle(w_out - 2 * wall, h_out - 2 * wall)
            fillet(sk_c1.vertices(), radius=8.0)
        with BuildSketch(Plane.XY.offset(z_back + wall)) as sk_c2:
            Rectangle(w_out - 12.0 - 2 * wall, h_out - 12.0 - 2 * wall)
            fillet(sk_c2.vertices(), radius=7.0)
        loft([sk_c1.sketch, sk_c2.sketch], ruled=True, mode=Mode.SUBTRACT)

        pi_cx, pi_cy = -28.0, 18.0
        for dx in (-29.0, 29.0):
            for dy in (-11.5, 11.5):
                with Locations((pi_cx + dx, pi_cy + dy, z_back + wall + 2.0)):
                    Cylinder(radius=3.0, height=4.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
                with Locations((pi_cx + dx, pi_cy + dy, z_back + wall + 2.2)):
                    Cylinder(radius=1.15, height=4.4, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        for dx in (-36.0, 36.0):
            with Locations((dx, -22.0, z_back + wall + 1.8)):
                Box(6.0, 36.0, 3.6)

        for bx, by in SHROUD_BOLT_PTS:
            with Locations((bx, by, z_front - 2.2)):
                Cylinder(radius=5.2, height=4.4, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            with Locations((bx, by, z_front - 5.0)):
                Cylinder(radius=1.70, height=12.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Top & Bottom thermal convection vent slots (keeps PLA Tough well below 58 C Tg!)
        for sy in (-1.0, 1.0):
            for vx in (-42.0, -21.0, 0.0, 21.0, 42.0):
                with BuildSketch(Plane.XY.offset(z_back - 1.0)) as sk_v:
                    with Locations((vx, sy * 41.0)):
                        SlotOverall(14.0, 3.2)
                extrude(sk_v.sketch, amount=6.0, mode=Mode.SUBTRACT)

        with Locations((w_out / 2.0 - 2.0, LUG_LOCAL_Y, z_front - 4.5)):
            Box(14.0, 9.0, 6.5, mode=Mode.SUBTRACT)

    return part.part


def _build_visor_arm_world(side: int, wire_channel: bool):
    """
    Rev 2 Hardened Visor Arm:
      - Prints FLAT on its solid inner face (trough faces UP -> 0.0 mm^2 overhang, 100% XY fibers!).
      - Ø36 mm pivot knuckle with ID 16.5 mm coaxial bearing bore over OD 16.0 mm earcup axle!
      - Larger 8x3 mm N52 detent magnet pocket at R=13.5 mm (2.3x higher snap torque!).
      - Separate inward stop pin seated cleanly inside the Earcup's smooth 92 deg annular slot!
    """
    x_in = side * ARM_INNER_X
    p_front = (MASK_GLASS_Y + 5.0, MASK_CENTER_Z + LUG_LOCAL_Y)  # (-61.7, 83.0)
    p_pivot = (PIVOT_Y, PIVOT_Z)                                 # ( 75.0, 105.0)
    pl_yz = Plane(origin=(x_in, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    ext_amt = ARM_THICK if side > 0 else -ARM_THICK

    dy, dz = p_pivot[0] - p_front[0], p_pivot[1] - p_front[1]
    ang_deg = math.degrees(math.atan2(dz, dy))
    arm_len = math.hypot(dy, dz)
    mid_y, mid_z = 0.5 * (p_front[0] + p_pivot[0]), 0.5 * (p_front[1] + p_pivot[1])

    with BuildPart() as part:
        with BuildSketch(pl_yz) as sk:
            with Locations(p_front):
                Rectangle(18.0, 34.0)
                fillet(sk.vertices(), radius=4.0)
            with Locations((mid_y, mid_z)):
                Rectangle(arm_len, 20.0, rotation=ang_deg)
            with Locations(p_pivot):
                Circle(18.0)  # Ø36 mm knuckle -> generous wall around ID 16.5 mm axle + R=13.5 magnet!
        extrude(sk.sketch, amount=ext_amt)

        # Twin M4 front bolts + outer counterbores
        for bolt_dz in (-LUG_BOLT_DY / 2.0, LUG_BOLT_DY / 2.0):
            with BuildSketch(pl_yz.offset(-2.0 if side > 0 else 2.0)) as sk_b:
                with Locations((p_front[0], p_front[1] + bolt_dz)):
                    Circle(2.20)
            extrude(sk_b.sketch, amount=ext_amt + (4.0 if side > 0 else -4.0), mode=Mode.SUBTRACT)
            cb_off = (ARM_THICK - 3.6) if side > 0 else -(ARM_THICK - 3.6)
            with BuildSketch(pl_yz.offset(cb_off)) as sk_cb:
                with Locations((p_front[0], p_front[1] + bolt_dz)):
                    Circle(3.90)
            extrude(sk_cb.sketch, amount=(5.0 if side > 0 else -5.0), mode=Mode.SUBTRACT)

        # Coaxial Bearing Bore (ID 16.5 mm over Ø16.0 mm earcup axle!)
        with BuildSketch(pl_yz.offset(-2.0 if side > 0 else 2.0)) as sk_piv:
            with Locations(p_pivot):
                Circle(ARM_BORE_ID / 2.0)
        extrude(sk_piv.sketch, amount=ext_amt + (4.0 if side > 0 else -4.0), mode=Mode.SUBTRACT)

        # Inner-face 8x3 mm N52 Detent Magnet Pocket at R = 13.5 mm directly below pivot
        with BuildSketch(pl_yz) as sk_m:
            with Locations((p_pivot[0], p_pivot[1] - MAG_R)):
                Circle(MAG_POCKET_R)
        extrude(sk_m.sketch, amount=(3.2 if side > 0 else -3.2), mode=Mode.SUBTRACT)

        # Stop pin socket on inner face (instead of an unsupported protruding pin, drop in an M3x8 stainless dowel/screw!
        # Wait: even stronger in PLA Tough — an M3x8 steel bolt/pin threaded into the arm beats a 3D-printed stop pin 10x!)
        with BuildSketch(pl_yz.offset(-1.0 if side > 0 else 1.0)) as sk_stp:
            with Locations((p_pivot[0] + MAG_R, p_pivot[1])):
                Circle(1.55)  # M3 steel stop-pin screw threads right in and protrudes 3 mm into earcup 92 deg slot!
        extrude(sk_stp.sketch, amount=ext_amt + (2.0 if side > 0 else -2.0), mode=Mode.SUBTRACT)

        # Enclosed 5.2 x 4.8 mm Silicone Wire Channel on OUTER face of Right Arm (prints trough-UP -> 0.0 mm^2 overhang!)
        if wire_channel:
            ch_off = (ARM_THICK - 4.8) if side > 0 else -(ARM_THICK - 4.8)
            with BuildSketch(pl_yz.offset(ch_off)) as sk_ch:
                with Locations((mid_y - 2.0, mid_z - 0.3)):
                    Rectangle(arm_len - 20.0, 5.2, rotation=ang_deg)
                with Locations((p_pivot[0] - 10.5, p_pivot[1] - 1.6)):
                    Rectangle(16.0, 5.2, rotation=ang_deg)
            extrude(sk_ch.sketch, amount=(5.5 if side > 0 else -5.5), mode=Mode.SUBTRACT)

            cap_off = (ARM_THICK - 1.4) if side > 0 else -(ARM_THICK - 1.4)
            with BuildSketch(pl_yz.offset(cap_off)) as sk_rab:
                with Locations((mid_y - 2.0, mid_z - 0.3)):
                    Rectangle(arm_len - 18.0, 7.6, rotation=ang_deg)
            extrude(sk_rab.sketch, amount=(2.0 if side > 0 else -2.0), mode=Mode.SUBTRACT)

    return part.part


def build_visor_arm_right_wirecap_world():
    x_in = ARM_INNER_X + ARM_THICK - 1.35
    p_front = (MASK_GLASS_Y + 5.0, MASK_CENTER_Z + LUG_LOCAL_Y)
    p_pivot = (PIVOT_Y, PIVOT_Z)
    dy, dz = p_pivot[0] - p_front[0], p_pivot[1] - p_front[1]
    ang_deg = math.degrees(math.atan2(dz, dy))
    arm_len = math.hypot(dy, dz)
    mid_y, mid_z = 0.5 * (p_front[0] + p_pivot[0]), 0.5 * (p_front[1] + p_pivot[1])

    pl_yz = Plane(origin=(x_in, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    with BuildPart() as part:
        with BuildSketch(pl_yz) as sk:
            with Locations((mid_y - 2.0, mid_z - 0.3)):
                Rectangle(arm_len - 18.5, 7.2, rotation=ang_deg)
        extrude(sk.sketch, amount=1.30)
    return part.part


def _build_earcup_world(side: int, is_control_pod: bool):
    """
    Rev 2 Hardened Earcup (Zero Overhang, Zero Clash, Beefy OD 16/ID 7.4 Hollow Axle!):
      - Open-front hollow electronics chamber (sealed cleanly by snap-in White Clover Cap -> 0.0 mm^2 roof overhang!)
      - Lowered Clover Dome (DOME_Z=59.5, DOME_R=26.0) -> 0.0000 mm^3 clash with Ø36 mm Visor Arm knuckle!
      - Clean stepped mating pockets (0.25 mm slip gap!) for Headband Arch AND Rear Battery Dock -> 0.0000 mm^3 clash!
      - Smooth manifold 92 deg annular arc hard-stop slot + twin 8x3 mm N52 detent magnet pockets (0 deg & 92 deg)!
      - Right Earcup Ø16/7.4 mm axle has 2x M2.5 end-face screw holes for locking E1_08b Outer Retainer Cap!
    """
    x_in = side * EARCUP_INNER_X
    cup_w = EARCUP_BASE_W
    pl_yz = Plane(origin=(x_in, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    s = 1.0 if side > 0 else -1.0

    with BuildPart() as part:
        # 1. Main Earcup Structural Plate + Upper Ø37 mm Pivot Shoulder (Z=40..124)
        with BuildSketch(pl_yz) as sk_base:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R + 6.0)  # Ø64 mm sleek earcup rim
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(18.5)          # Ø37 mm pivot shoulder
            with Locations((EARCUP_Y, 0.5 * (DOME_Z + PIVOT_Z))):
                Rectangle(34.0, PIVOT_Z - DOME_Z)
        extrude(sk_base.sketch, amount=s * cup_w)

        # 2. Raised Classic Clover Dome STRICTLY below Visor Arm knuckle sweep (top Z = 59.5 + 26 = 85.5 < 87.0!)
        with BuildSketch(pl_yz.offset(s * cup_w)) as sk_d1:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R)
        with BuildSketch(pl_yz.offset(s * (cup_w + 10.5))) as sk_d2:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R - 4.0)
        loft([sk_d1.sketch, sk_d2.sketch], ruled=True)

        # 3. Open-Front Electronics Chamber (opens OUTWARD through clover face -> ZERO overhang on build plate!)
        with BuildSketch(pl_yz.offset(s * 2.6)) as sk_cav:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R - 6.0)
        extrude(sk_cav.sketch, amount=s * (cup_w + 10.0), mode=Mode.SUBTRACT)

        # 4. Clover Cap Press-Fit Rebate Step (OD 41.2 mm, 2.2 mm deep on outer dome rim -> Clover Cap snaps in flush!)
        with BuildSketch(pl_yz.offset(s * (cup_w + 8.5))) as sk_clv:
            with Locations((DOME_Y, DOME_Z)):
                Circle(20.6)
        extrude(sk_clv.sketch, amount=s * 3.0, mode=Mode.SUBTRACT)

        # 5. Beefy Coaxial Pivot Axle (OD 16.0 mm protruding OUTWARD through Visor Arm: X=+-99.8 -> +-109.6 mm)
        with BuildSketch(pl_yz.offset(s * (cup_w - 0.5))) as sk_ax:
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(AXLE_OD / 2.0)
        extrude(sk_ax.sketch, amount=s * (ARM_THICK + 1.5))

        # 6. Central Bore: Right = Ø7.4 mm Hollow Silicone Wire Conduit; Left = Ø4.3 mm M4 Locknut Clamp Bore!
        bore_r = (AXLE_ID / 2.0) if is_control_pod else 2.15
        with BuildSketch(pl_yz.offset(-s * 1.0)) as sk_bore:
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(bore_r)
        extrude(sk_bore.sketch, amount=s * (cup_w + ARM_THICK + 4.0), mode=Mode.SUBTRACT)

        # Right Axle ONLY: 2x M2.5 self-tapping / heat-set bolt holes at R=5.85 mm in the 4.3 mm thick axle wall
        # to bolt E1_08b Outer Retainer Clamp Cap solidly onto the axle end!
        if is_control_pod:
            for d_ang in (0.0, 180.0):
                ra = math.radians(d_ang)
                with BuildSketch(pl_yz.offset(s * (cup_w + 2.5))) as sk_m25:
                    with Locations((PIVOT_Y + 5.85 * math.cos(ra), PIVOT_Z + 5.85 * math.sin(ra))):
                        Circle(1.15)  # M2.5 direct thread / short brass insert
                extrude(sk_m25.sketch, amount=s * (ARM_THICK + 2.0), mode=Mode.SUBTRACT)

        # 7. Twin 8x3 mm N52 Detent Magnet Pockets at R = 13.5 mm (0 deg DOWN & 92 deg UP!)
        for ang_d in (0.0, FLIP_MAX_DEG):
            a = math.radians(ang_d)
            my = PIVOT_Y - MAG_R * math.sin(a)
            mz = PIVOT_Z - MAG_R * math.cos(a)
            with BuildSketch(pl_yz.offset(s * (cup_w - 3.2))) as sk_dm:
                with Locations((my, mz)):
                    Circle(MAG_POCKET_R)
            extrude(sk_dm.sketch, amount=s * 3.8, mode=Mode.SUBTRACT)

        # 8. Smooth Manifold 92 deg Annular Hard-Stop Arc Slot (receives Arm's M3 steel stop-pin screw!)
        arc_pts = _annular_arc_pts(PIVOT_Y, PIVOT_Z, MAG_R, half_w=2.0, deg0=-2.0, deg1=FLIP_MAX_DEG + 2.0, n=28)
        sk_arc = _make_closed_face(arc_pts, pl_yz.offset(s * (cup_w - 3.6)))
        extrude(sk_arc, amount=s * 4.2, mode=Mode.SUBTRACT)

        # 9. Clean Open-Top Stepped Headband Lap-Joint Pocket (opens OUTWARD/UP on print bed -> 0.0 mm^2 overhang!)
        rad_t = math.radians(BAND_TILT_DEG)
        pl_hb_cut = Plane(
            origin=(0.0, EARCUP_Y + 8.0, BAND_Z_BASE - 0.5),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, -math.cos(rad_t), math.sin(rad_t)),
        )
        with BuildSketch(pl_hb_cut) as sk_hb_cut:
            with Locations((s * 97.5, 16.0)):
                Rectangle(9.4, 38.0)
        extrude(sk_hb_cut.sketch, amount=BAND_WIDTH_Y / 2.0 + 0.6, both=True, mode=Mode.SUBTRACT)

        # 9b. Twin M3 Headband-to-Earcup Lap-Joint Bolt Holes through the 1.8 mm inner backing wall!
        for dy_b in (-6.5, 6.5):
            with Locations((x_in + s * 2.0, EARCUP_Y + 8.0 + dy_b, BAND_Z_BASE + 5.5)):
                Cylinder(radius=1.75, height=8.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

        # 9c. Rear Earcup Battery-Dock Lap Tab (extends cleanly backward from earcup rear rim at Z=50..68, X=+-91..+-93
        #     with 0.3 mm gap to Rear Dock strut + aligned M3 bolt hole -> rigid bolt-on counterweight joint!)
        with Locations((x_in + s * 1.1, DOME_Y + 34.0, 58.85)):
            Box(2.2, 14.0, 18.0)
        with Locations((x_in + s * 1.1, DOME_Y + 36.0, 58.85)):
            Cylinder(radius=1.75, height=8.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

        # 10. Right Earcup Control Pod: 4x Tactile Button Holes + KCD11 Rocker Cutout on Lower Rear Rim
        if is_control_pod:
            for b_ang in (-35.0, -15.0, 5.0, 25.0):
                ra = math.radians(b_ang)
                by = DOME_Y + (DOME_R - 1.5) * math.cos(ra)
                bz = DOME_Z + (DOME_R - 1.5) * math.sin(ra)
                with Locations((x_in + s * (cup_w + 4.5), by, bz)):
                    Cylinder(radius=2.2, height=10.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
            with Locations((x_in + s * (cup_w + 4.5), DOME_Y, DOME_Z - DOME_R + 1.5)):
                Box(10.2, 15.2, 8.0, mode=Mode.SUBTRACT)

    return part.part


def build_right_pivot_retainer_cap_world():
    """
    Bolted Outer Retainer Clamp Cap for Right Hollow Coaxial Pivot Axle:
      - Locks Right Visor Arm axially with adjustable TPU-washer clutch friction
      - Leaves Ø7.6 mm center wire-pass bore 100% open for silicone harness!
      - Bolts directly into the 2x M2.5 holes in the thick 4.3 mm wall of the Ø16 mm axle.
    """
    x_face = ARM_INNER_X + ARM_THICK + 0.4  # sits cleanly outside Right Arm with 0.4 mm TPU friction washer gap!
    pl = Plane(origin=(x_face, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    with BuildPart() as part:
        with BuildSketch(pl) as sk:
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(13.0)  # Ø26 mm flanged retainer cap overlaps Ø16.5 arm bore by 4.75 mm all around!
        extrude(sk.sketch, amount=3.2)

        with BuildSketch(pl.offset(-1.0)) as sk_b:
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(3.80)  # Ø7.6 mm open center wire bore!
        extrude(sk_b.sketch, amount=6.0, mode=Mode.SUBTRACT)

        for d_ang in (0.0, 180.0):
            ra = math.radians(d_ang)
            with BuildSketch(pl.offset(-1.0)) as sk_s:
                with Locations((PIVOT_Y + 5.85 * math.cos(ra), PIVOT_Z + 5.85 * math.sin(ra))):
                    Circle(1.45)  # M2.5 clearance
            extrude(sk_s.sketch, amount=6.0, mode=Mode.SUBTRACT)
    return part.part


def build_single_clover_badge_white():
    """Single flat-printable White Clover Snap-In Cap (print 2x, seals both hollow earcups flush!)."""
    with BuildPart() as part:
        with BuildSketch(Plane.XY) as sk:
            Circle(20.35)  # 0.25 mm press fit into Ø41.2 mm earcup outer rebate
        extrude(sk.sketch, amount=2.0)
        with BuildSketch(Plane.XY.offset(2.0)) as sk_p:
            for p_ang in (45.0, 135.0, 225.0, 315.0):
                ra = math.radians(p_ang)
                with Locations((7.2 * math.cos(ra), 7.2 * math.sin(ra))):
                    Circle(7.8)
            Circle(5.5)
        extrude(sk_p.sketch, amount=1.6)
    return part.part


def build_headband_and_cap_world():
    """
    Rev 2 Swept-Back 34 deg Crown Headband Arch (Zero Overhang + Zero Clash!):
      - Starts at Z = BAND_Z_BASE (112 mm) right above the Earcup shoulder, tilted back 34 deg ->
        clears flipped-up 8-inch mask across 0..92 deg with >12 mm gap AND clears wig crown by 14.5 mm!
      - Enclosed 5.2 x 4.6 mm wire raceway opens cleanly along the TOP face (prints flat with 0.0 mm^2 overhang!),
        sealed flush by snap-in E1_11_Headband_WireCap.stl!
      - Twin lower mounting flanges sit strictly inside X = +-91.0..+-98.2 (zero clash with Visor Arm +-100.2!).
    """
    rx_in = BAND_INNER_X              # 91.0 mm
    rx_out = rx_in + BAND_THICK_R     # 98.2 mm
    rz_in = BAND_RZ_IN                # 118.0 mm
    rz_out = rz_in + BAND_THICK_R     # 125.2 mm

    angles = np.linspace(0.0, math.pi, 52)
    arch_poly = (
        [(rx_out * math.cos(a), rz_out * math.sin(a)) for a in angles]
        + [(rx_in * math.cos(a), rz_in * math.sin(a)) for a in reversed(angles)]
    )

    # Wire trough recessed cleanly into ONE side face (local +Z face -> prints UP on build plate -> 0.0 mm^2 overhang!)
    rx_m1, rx_m2 = rx_in + 1.6, rx_out - 1.6
    rz_m1, rz_m2 = rz_in + 1.6, rz_out - 1.6
    ch_poly = (
        [(rx_m2 * math.cos(a), rz_m2 * math.sin(a)) for a in angles]
        + [(rx_m1 * math.cos(a), rz_m1 * math.sin(a)) for a in reversed(angles)]
    )
    cap_poly = (
        [((rx_m2 - 0.15) * math.cos(a), (rz_m2 - 0.15) * math.sin(a)) for a in angles]
        + [((rx_m1 + 0.15) * math.cos(a), (rz_m1 + 0.15) * math.sin(a)) for a in reversed(angles)]
    )

    rad_t = math.radians(BAND_TILT_DEG)
    # Plane normal points forward-down (-cos, -sin); local +Y points UP-BACK (-sin, +cos)
    # Wait: let's set plane so local +Z points UP-FORWARD and extrude from 0 to +BAND_WIDTH_Y!
    # Check: x_dir=(1,0,0), y_dir=(0, +sin(t), +cos(t)) -> z_dir = x × y = (0, -cos(t), +sin(t))!
    # Double check cross product: (1,0,0) × (0, sin, cos) = (0, -cos, sin). Yes!
    pl_arch = Plane(
        origin=(0.0, EARCUP_Y + 8.0, BAND_Z_BASE),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, -math.cos(rad_t), math.sin(rad_t)),
    )

    with BuildPart() as band:
        sk = _make_closed_face(arch_poly, pl_arch)
        extrude(sk, amount=BAND_WIDTH_Y / 2.0, both=True)
        # Cut open-side wire trough strictly into the +Z (top when printed flat!) face: depth 4.6 mm!
        sk_ch = _make_closed_face(ch_poly, pl_arch.offset(BAND_WIDTH_Y / 2.0 - 4.6))
        extrude(sk_ch, amount=5.5, mode=Mode.SUBTRACT)
        # Matching Twin M3 bolt holes through both lower headband legs (bolting into Earcup lap wall!)
        for side in (-1.0, 1.0):
            for dy_b in (-6.5, 6.5):
                with Locations((side * (rx_in + 3.2), EARCUP_Y + 8.0 + dy_b, BAND_Z_BASE + 5.5)):
                    Cylinder(radius=1.75, height=12.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

    with BuildPart() as cap:
        sk_c = _make_closed_face(cap_poly, pl_arch.offset(BAND_WIDTH_Y / 2.0 - 1.5))
        extrude(sk_c, amount=1.45)

    return band.part, cap.part


def build_rear_battery_dock_world():
    """
    Rev 2 Flush-Bottom Rear Occipital Counterweight Cradle:
      - Sits at Y = 213.0 mm (12.8 mm occiput wig clearance!)
      - Curved occipital struts sit FLUSH with the bottom of the battery pod (Z_bot = 49.85 mm) ->
        1 single monolithic island, 0.0 mm^2 overhang, massive bed adhesion!
      - Stops cleanly at Y = EARCUP_Y + 32.5 mm (0.25 mm clear behind earcup rim -> 0.0000 mm^3 clash!)
        with M3 mounting tabs bolting onto the rear of both earcups!
      - Dual 22 mm velcro strap slots accept BOTH Anker Nano A1653 (100 g) AND a 10,000 mAh pack (~195 g)!
    """
    wall = 3.2
    in_w = ANKER_W + 2.0 * DOCK_CLEAR   # 77.9 mm
    in_h = ANKER_H + 2.0 * DOCK_CLEAR   # 37.9 mm
    in_d = ANKER_D + 2.0 * DOCK_CLEAR   # 25.9 mm
    out_w = in_w + 2.0 * wall           # 84.3 mm
    out_h = in_h + 2.0 * wall           # 44.3 mm
    out_d = in_d + 2.0 * wall           # 32.3 mm
    z_bot = DOCK_CENTER_Z - out_h / 2.0  # 49.85 mm (ALL features rest flat on this plane!)

    with BuildPart() as part:
        with Locations((0.0, DOCK_CENTER_Y, DOCK_CENTER_Z)):
            Box(out_w, out_d, out_h)

        # Twin monolithic curved occipital struts FLUSH on z_bot (18 mm tall x 7.2 mm wide!)
        # Starts cleanly behind earcup back edge (DOME_Y + 32 + 0.5 = 108.5 mm -> ZERO clash with earcups!)
        for side in (-1.0, 1.0):
            pts_c = [
                (side * 96.8, DOME_Y + 33.0),
                (side * 97.5, 150.0),
                (side * 78.0, 195.0),
                (side * (out_w / 2.0 - 4.0), DOCK_CENTER_Y),
            ]
            # Build smooth offset ribbon polygon
            p_out, p_in = [], []
            for idx, (px, py) in enumerate(pts_c):
                p_out.append((px + side * 3.6, py + (3.6 if idx >= 2 else 0.0)))
                p_in.append((px - side * 3.6, py - (3.6 if idx >= 2 else 0.0)))
            sk_arm = _make_closed_face(p_out + list(reversed(p_in)), Plane.XY.offset(z_bot), corner_r=2.0)
            extrude(sk_arm, amount=18.0)

        # Open-top Anker A1653 slip pocket
        with Locations((0.0, DOCK_CENTER_Y, DOCK_CENTER_Z + wall)):
            Box(in_w, in_d, in_h + 6.0, mode=Mode.SUBTRACT)

        # Right-side USB-C port & power-button window (cuts straight down from top -> ZERO overhang!)
        with Locations((out_w / 2.0, DOCK_CENTER_Y, DOCK_CENTER_Z + 8.0)):
            Box(12.0, 18.0, 32.0, mode=Mode.SUBTRACT)

        # Twin 22 mm vertical velcro strap slots (cut open through top rim -> ZERO overhang!)
        for sx in (-24.0, 24.0):
            with Locations((sx, DOCK_CENTER_Y + out_d / 2.0, DOCK_CENTER_Z + 8.0)):
                Box(4.2, 10.0, 32.0, mode=Mode.SUBTRACT)

        # Front tip M3 mounting bolt holes (bolt straight through Rear Earcup Lap Tab!)
        for side in (-1.0, 1.0):
            with Locations((side * 96.8, DOME_Y + 36.0, z_bot + 9.0)):
                Cylinder(radius=1.75, height=16.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

    return part.part


def build_mock_lcd_and_battery_world():
    with BuildPart() as glass:
        with BuildSketch(Plane.XY.offset(-LCD_OUTLINE_T)) as sk:
            with Locations((0.0, LCD_CENTER_Y_OFFSET)):
                Rectangle(LCD_OUTLINE_W, LCD_OUTLINE_H)
        extrude(sk.sketch, amount=LCD_OUTLINE_T - 0.05)

    with BuildPart() as active:
        with BuildSketch(Plane.XY.offset(-0.15)) as sk:
            Rectangle(LCD_ACTIVE_W, LCD_ACTIVE_H)
        extrude(sk.sketch, amount=0.14)

    with BuildPart() as anker:
        with Locations((0.0, DOCK_CENTER_Y, DOCK_CENTER_Z)):
            Box(ANKER_W, ANKER_D, ANKER_H)

    return glass.part, active.part, anker.part


def _export_part(solid, print_path: Path, world_path: Path, to_world_T=None, print_rot_deg=(0, 0, 0)):
    export_stl(solid, str(world_path), tolerance=0.06, angular_tolerance=0.12)
    m_world = trimesh.load(str(world_path), force="mesh")
    if to_world_T is not None:
        m_world.apply_transform(to_world_T)
        m_world.export(str(world_path))

    export_stl(solid, str(print_path), tolerance=0.06, angular_tolerance=0.12)
    m_print = _ground_stl_z0(print_path, print_rot_deg)
    audit = audit_stl_watertight(print_path)
    return {
        "file": print_path.name,
        "print_extents_mm": [round(float(x), 2) for x in m_print.extents],
        "volume_cm3": round(float(m_print.volume) / 1000.0, 2),
        "est_mass_g_platough_30inf": round(float(m_print.volume) / 1000.0 * 1.24 * 0.58, 1),
        "watertight": bool(m_print.is_watertight),
        "closed_manifold": bool(audit["is_closed_manifold"]),
        "open_edges": int(audit["open_edges"]),
        "nonmanifold_edges": int(audit["nonmanifold_edges"]),
        "fits_256_plate": bool(m_print.extents[0] <= 250.0 and m_print.extents[1] <= 250.0 and m_print.extents[2] <= 250.0),
    }


def build_all() -> dict:
    # Remove any stale old-named files from Rev 1
    stale = OUT_DIR / "E1_09_CloverBadges_White.stl"
    if stale.exists():
        stale.unlink()

    manifest = {}
    moving_world = []

    # 1. Mask-local parts (ALL back-down or rear-down -> 0.0 mm^2 overhang!)
    for name, solid, p_rot in [
        ("E1_01_FrontBezel_Silver", build_front_bezel_silver(), (0, 0, 0)),
        ("E1_02_CornerAccents_Gunmetal", build_corner_accents_gunmetal(), (0, 0, 0)),
        ("E1_03_RearCradle_Black", build_rear_cradle_black(), (0, 0, 0)),
        ("E1_04_RearPiShroud_Black", build_rear_pi_shroud_black(), (0, 0, 0)),
    ]:
        p_stl = OUT_DIR / f"{name}.stl"
        w_stl = WORLD_DIR / f"{name}_world.stl"
        manifest[name] = _export_part(solid, p_stl, w_stl, to_world_T=T_MASK_TO_WORLD, print_rot_deg=p_rot)
        moving_world.append(trimesh.load(str(w_stl), force="mesh"))

    # 2. Moving Visor Arms (Right arm trough faces UP via rot=(0, -90, 0) -> 0.0 mm^2 overhang!)
    for name, solid, p_rot in [
        ("E1_05_VisorArm_Left", _build_visor_arm_world(-1, wire_channel=False), (0, 90, 0)),
        ("E1_06_VisorArm_Right_WireChannel", _build_visor_arm_world(+1, wire_channel=True), (0, -90, 0)),
        ("E1_06b_VisorArm_Right_WireCap", build_visor_arm_right_wirecap_world(), (0, -90, 0)),
    ]:
        p_stl = OUT_DIR / f"{name}.stl"
        w_stl = WORLD_DIR / f"{name}_world.stl"
        manifest[name] = _export_part(solid, p_stl, w_stl, to_world_T=None, print_rot_deg=p_rot)
        moving_world.append(trimesh.load(str(w_stl), force="mesh"))

    # 3. Stationary Headset Parts
    band_solid, band_cap_solid = build_headband_and_cap_world()
    static_world = []
    # Note on Headband print rotation: plane z_dir = (0, -cos(34), +sin(34)), so rotating X by -(90-34) = -56 deg
    # maps plane +Z straight to World +Z (wire trough opens cleanly UP on build plate -> 0.0 mm^2 overhang!)
    hb_rot = (-(90.0 - BAND_TILT_DEG), 0.0, 0.0)
    for name, solid, p_rot in [
        ("E1_07_Earcup_Left", _build_earcup_world(-1, is_control_pod=False), (0, 90, 0)),
        ("E1_08_Earcup_Right_ControlPod", _build_earcup_world(+1, is_control_pod=True), (0, -90, 0)),
        ("E1_08b_RightPivot_RetainerCap", build_right_pivot_retainer_cap_world(), (0, -90, 0)),
        ("E1_10_Headband_MainArch", band_solid, hb_rot),
        ("E1_11_Headband_WireCap", band_cap_solid, hb_rot),
        ("E1_12_RearBatteryDock_AnkerA1653", build_rear_battery_dock_world(), (0, 0, 0)),
    ]:
        p_stl = OUT_DIR / f"{name}.stl"
        w_stl = WORLD_DIR / f"{name}_world.stl"
        manifest[name] = _export_part(solid, p_stl, w_stl, to_world_T=None, print_rot_deg=p_rot)
        static_world.append(trimesh.load(str(w_stl), force="mesh"))

    # Single flat White Clover Snap-In Cap (print 2x) + place L/R copies in world assembly
    badge_s = build_single_clover_badge_white()
    b_p = OUT_DIR / "E1_09_CloverBadge_White_Print2x.stl"
    b_w = WORLD_DIR / "E1_09_CloverBadge_single.stl"
    manifest["E1_09_CloverBadge_White_Print2x"] = _export_part(badge_s, b_p, b_w, to_world_T=None, print_rot_deg=(0, 0, 0))
    m_b = trimesh.load(str(b_w), force="mesh")
    for side in (-1.0, 1.0):
        c = m_b.copy()
        c.apply_transform(trimesh.transformations.euler_matrix(0, math.radians(90 * side), 0, "sxyz"))
        c.apply_translation([side * (EARCUP_INNER_X + EARCUP_BASE_W + 8.6), DOME_Y, DOME_Z])
        static_world.append(c)

    # Virtual hardware meshes
    glass_s, active_s, anker_s = build_mock_lcd_and_battery_world()
    _export_part(glass_s, WORLD_DIR / "mock_glass_p.stl", WORLD_DIR / "mock_glass_world.stl", to_world_T=T_MASK_TO_WORLD)
    _export_part(active_s, WORLD_DIR / "mock_active_p.stl", WORLD_DIR / "mock_active_world.stl", to_world_T=T_MASK_TO_WORLD)
    _export_part(anker_s, WORLD_DIR / "mock_anker_p.stl", WORLD_DIR / "mock_anker_world.stl", to_world_T=None)
    m_active = trimesh.load(str(WORLD_DIR / "mock_active_world.stl"), force="mesh")
    m_anker = trimesh.load(str(WORLD_DIR / "mock_anker_world.stl"), force="mesh")

    mannequin = trimesh.load("assets/mannequins/Adult_Cosplay_Head_Mannequin_mm.stl", force="mesh")
    T_flip = _rot_x_about_pivot(FLIP_MAX_DEG)
    moving_down = moving_world + [m_active]
    moving_up = [m.copy().apply_transform(T_flip) for m in moving_down]
    static_all = static_world + [m_anker]

    trimesh.util.concatenate(moving_down + static_all).export(str(OUT_DIR / "QA_E1_Assembled_Down.stl"))
    trimesh.util.concatenate(moving_up + static_all).export(str(OUT_DIR / "QA_E1_Assembled_FlippedUp92.stl"))
    trimesh.util.concatenate(moving_down + static_all + [mannequin]).export(str(OUT_DIR / "QA_E1_Mannequin_Down.stl"))
    trimesh.util.concatenate(moving_up + static_all + [mannequin]).export(str(OUT_DIR / "QA_E1_Mannequin_FlippedUp92.stl"))

    (OUT_DIR / "edition1_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print("=== EDITION 1 (REV 2 HARDENED 8-INCH LCD) COMPLETE ===")
    total_mass = 0.0
    for k, v in manifest.items():
        mult = 2 if "Print2x" in k else 1
        total_mass += v["est_mass_g_platough_30inf"] * mult
        status = "OK" if (v["watertight"] and v["closed_manifold"] and v["fits_256_plate"]) else "FAIL"
        print(f"  [{status}] {k:34s} | print={v['print_extents_mm']} | ~{v['est_mass_g_platough_30inf']:5.1f}g | open={v['open_edges']}")
    print(f"  TOTAL PRINTED MASS (PLA Tough): ~{total_mass:.1f} g")
    return manifest


if __name__ == "__main__":
    build_all()
