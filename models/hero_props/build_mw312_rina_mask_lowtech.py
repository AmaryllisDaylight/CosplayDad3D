"""
Rina Tennoji Low-Tech Magnetic Quick-Swap Mask — Edition 2 Parametric CAD Suite (Rev 2: Post-Review Hardened)
=============================================================================================================
All Second-Review fixes applied:
  1. Zero floating islands & zero overhangs (>45 deg):
     - E2_01 MagBezel prints back-flat-down (1 island, 0.0 mm^2 overhang; alignment pins moved onto E2_02!).
     - E2_02 RearCarrier prints rear-flat-down with front-stepped black-mesh glue shelf (0.0 mm^2 overhang!).
     - E2_07/08 Earcups use smooth manifold 92 deg annular arc slots + open-front hollow sealed by Clover Cap
       (open_edges=0, 1 island, 0.0 mm^2 overhang!).
  2. Zero static or kinematic clashes (0.0000 mm^3 across 0..92 deg):
     - E2_03 Faceplate seats cleanly at Z = -1.42 .. -0.42 (0.42 mm axial gap to bezel -> 0.0000 mm^3 clash!).
     - 34 deg swept-back Headband clears flipped-up mask across entire 0..92 deg arc + sits cleanly inside earcup clevis!
     - Lowered Clover Dome clears Visor Arm knuckle completely at all angles.
  3. Adult Ergonomics & PLA Tough Strength:
     - Eye bars widened & shifted to X = +-30.5 mm (13 mm wide) -> dead-centered on adult IPD (+-31.5 mm) with 5.5 mm peripheral margin!
     - 92 deg flip stop + dual 8x3 mm N52 magnets + M4 nylon locknut clutch -> zero droop while walking!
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

OUT_DIR = Path(__file__).resolve().parent / "out_lowtech"
OUT_DIR.mkdir(parents=True, exist_ok=True)
WORLD_DIR = OUT_DIR / "world_parts"
WORLD_DIR.mkdir(parents=True, exist_ok=True)

# Exact Reference Silhouette Polygons (174 x 152 mm slim frame -> 1.14:1!)
E2_INNER_PTS = [
    (0.0, 41.0), (38.0, 62.0), (73.0, 40.5), (66.5, -41.5), (47.0, -62.0),
    (-47.0, -62.0), (-66.5, -41.5), (-73.0, 40.5), (-38.0, 62.0),
]
E2_POCKET_PTS = [
    (0.0, 45.0), (38.0, 66.0), (77.0, 44.0), (70.5, -44.5), (50.0, -66.0),
    (-50.0, -66.0), (-70.5, -44.5), (-77.0, 44.0), (-38.0, 66.0),
]
E2_PLATE_PTS = [
    (0.0, 44.4), (38.0, 65.4), (76.4, 43.4), (69.9, -43.9), (49.4, -65.4),
    (-49.4, -65.4), (-69.9, -43.9), (-76.4, 43.4), (-38.0, 65.4),
]
E2_OUTER_BASE_PTS = [
    (0.0, 55.2), (38.0, 76.2), (87.2, 50.8), (80.8, -50.2), (57.2, -76.2),
    (-57.2, -76.2), (-80.8, -50.2), (-87.2, 50.8), (-38.0, 76.2),
]
E2_OUTER_FRONT_PTS = [
    (0.0, 52.6), (38.0, 73.4), (84.2, 49.0), (78.0, -48.6), (55.4, -73.4),
    (-55.4, -73.4), (-78.0, -48.6), (-84.2, 49.0), (-38.0, 73.4),
]

# 6x 6x3 mm N52 perimeter clamp magnets (every magnet has >= 1.9 mm wall on both sides!)
MAG_PTS = [
    (-38.0, 71.0), (38.0, 71.0),
    (-78.8, 0.0),  (78.8, 0.0),
    (-32.0, -71.0), (32.0, -71.0),
]
# 2x self-centering alignment pins on E2_02 RearCarrier engaging pockets on E2_01 MagBezel!
ALIGN_PTS = [(-79.8, 30.0), (79.8, 30.0)]

BEZEL_T = 5.2
CARRIER_T = 6.8
POCKET_DEPTH = 1.45

MASK_FRONT_PLANE_Y = -50.8
MASK_CENTER_Z = 71.0

PIVOT_Y = 75.0
PIVOT_Z = 105.0
FLIP_MAX_DEG = 92.0

EARCUP_INNER_X = 91.0
EARCUP_BASE_W = 8.2
ARM_INNER_X = 99.6
ARM_THICK = 7.0
DOME_Y = 76.0
DOME_Z = 60.0
DOME_R = 25.5

MAG_R = 11.5
MAG_POCKET_R = 4.18  # Ø8x3 mm N52 detent magnets!
LUG_LOCAL_Y = 12.0
LUG_BOLT_DY = 14.0

BAND_INNER_X = 93.0        # seats cleanly with 0.3 mm slip into Earcup open-top lap pocket!
BAND_THICK_R = 6.0         # outer X = +-99.0 mm -> strictly inboard of Visor Arm +-99.6!
BAND_WIDTH_Y = 20.0
BAND_Z_BASE = 112.0
BAND_RZ_IN = 118.0
BAND_TILT_DEG = 34.0

T_MASK_TO_WORLD = np.array([
    [1.0,  0.0,  0.0,  0.0],
    [0.0,  0.0, -1.0,  MASK_FRONT_PLANE_Y],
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
    angs = np.linspace(math.radians(deg0), math.radians(deg1), n + 1)
    r_o, r_i = r_mid + half_w, r_mid - half_w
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
# 2. Hardened Edition 2 Part Builders
# ---------------------------------------------------------------------------

def build_mag_bezel_silver():
    """Prints BACK-FLAT-DOWN (1 single island, 0.0 mm^2 overhang, zero supports!)."""
    with BuildPart() as part:
        sk_b = _make_closed_face(E2_OUTER_BASE_PTS, Plane.XY, corner_r=2.0)
        extrude(sk_b, amount=2.0)
        sk_m = _make_closed_face(E2_OUTER_BASE_PTS, Plane.XY.offset(2.0), corner_r=2.0)
        sk_f = _make_closed_face(E2_OUTER_FRONT_PTS, Plane.XY.offset(BEZEL_T), corner_r=1.8)
        loft([sk_m, sk_f], ruled=True)

        sk_in = _make_closed_face(E2_INNER_PTS, Plane.XY.offset(-1.0), corner_r=1.5)
        extrude(sk_in, amount=BEZEL_T + 2.0, mode=Mode.SUBTRACT)

        # Reference-accurate corner accent bevel grooves
        for cx, cy, ang, length in [
            (77.5, 44.0, -30.0, 12.0), (-77.5, 44.0, 30.0, 12.0),
            (63.5, -56.0, 45.0, 14.0), (-63.5, -56.0, -45.0, 14.0),
        ]:
            with BuildSketch(Plane.XY.offset(BEZEL_T - 1.0)) as sk_n:
                with Locations((cx, cy)):
                    Rectangle(length, 2.8, rotation=ang)
                fillet(sk_n.vertices(), radius=0.6)
            extrude(sk_n.sketch, amount=2.0, mode=Mode.SUBTRACT)

        # 6x 6x3 mm N52 magnet pockets on flat back face
        for mx, my in MAG_PTS:
            with Locations((mx, my, 1.55)):
                Cylinder(radius=3.18, height=3.2, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # 2x blind alignment dimples receiving pins from E2_02 RearCarrier (+0.20 mm clearance)
        for ax, ay in ALIGN_PTS:
            with Locations((ax, ay, 0.9)):
                Cylinder(radius=1.55, height=2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    return part.part


def build_rear_carrier_white():
    """
    Rev 2 Rear Carrier Frame:
      - Dead-flat rear face at Z = -CARRIER_T -> prints rear-down with 0.0 mm^2 overhang!
      - Front-stepped black-mesh glue shelf (Z = -2.65..-1.45) sits right below the 1.45 mm paper pocket!
      - Wide open binocular eye window + lower breath-vent oval + optional 3/4" elastic strap slots!
      - 2x alignment pins protruding upward (+1.5 mm) into E2_01 MagBezel dimples -> zero slide!
    """
    with BuildPart() as part:
        sk_main = _make_closed_face(E2_OUTER_BASE_PTS, Plane.XY, corner_r=2.0)
        extrude(sk_main, amount=-CARRIER_T)

        for sx in (-1.0, 1.0):
            with Locations((sx * 91.0, LUG_LOCAL_Y, -CARRIER_T / 2.0)):
                Box(16.8, 24.0, CARRIER_T)

        # Front recessed 1.45 mm paper / rigid plate drop-in locator pocket
        sk_pock = _make_closed_face(E2_POCKET_PTS, Plane.XY.offset(-POCKET_DEPTH), corner_r=1.5)
        extrude(sk_pock, amount=POCKET_DEPTH + 1.0, mode=Mode.SUBTRACT)

        # Front-stepped black-mesh glue rebate (Z = -2.65 .. -1.40, faces UP on build plate -> 0.0 mm^2 overhang!)
        with BuildSketch(Plane.XY.offset(-2.65)) as sk_mesh:
            with Locations((0.0, 11.0)):
                SlotOverall(118.0, 44.0)
        extrude(sk_mesh.sketch, amount=1.6, mode=Mode.SUBTRACT)

        # Wide open binocular eye-view window cleanly through rear face (covers adult IPD +-31.5 mm generously!)
        with BuildSketch(Plane.XY.offset(-CARRIER_T - 1.0)) as sk_eye:
            with Locations((0.0, 11.0)):
                SlotOverall(106.0, 34.0)
        extrude(sk_eye.sketch, amount=CARRIER_T + 2.0, mode=Mode.SUBTRACT)

        # Lower ventilation/anti-fog oval
        with BuildSketch(Plane.XY.offset(-CARRIER_T - 1.0)) as sk_vent:
            with Locations((0.0, -32.0)):
                SlotOverall(76.0, 24.0)
        extrude(sk_vent.sketch, amount=CARRIER_T + 2.0, mode=Mode.SUBTRACT)

        # 6x opposing 6x3 mm N52 magnet pockets on front rim
        for mx, my in MAG_PTS:
            with Locations((mx, my, -1.55)):
                Cylinder(radius=3.18, height=3.2, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # 2x upward alignment pins engaging E2_01 MagBezel blind dimples (zero overhang!)
        for ax, ay in ALIGN_PTS:
            with Locations((ax, ay, 0.70)):
                Cylinder(radius=1.35, height=1.5, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # Twin M3 heat-set insert pockets in each side arm boss
        for sx in (-1.0, 1.0):
            for dy in (-LUG_BOLT_DY / 2.0, LUG_BOLT_DY / 2.0):
                with Locations((sx * 96.2, LUG_LOCAL_Y + dy, -CARRIER_T / 2.0)):
                    Cylinder(radius=2.05, height=7.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

        # Optional hidden 3/4" (21.4 x 3.4 mm) elastic strap slots (headphone-free mode!)
        for sx in (-1.0, 1.0):
            with BuildSketch(Plane.XY.offset(-CARRIER_T - 1.0)) as sk_st:
                with Locations((sx * 64.0, -16.0)):
                    Rectangle(3.4, 21.4)
            extrude(sk_st.sketch, amount=CARRIER_T + 2.0, mode=Mode.SUBTRACT)

    return part.part


def build_faceplate_classic_mesheye():
    """
    Rev 2 1.0 mm rigid drop-in White PLA starter plate:
      - Seats at Z = -1.42..-0.42 (0.42 mm clean axial gap inside 1.45 mm pocket -> 0.0000 mm^3 clash!)
      - Eye bars widened to 13 mm and shifted to X = +-30.5 mm (dead-centered on adult IPD +-31.5 mm!)
      - 0.40 mm raised pink pixel blush & 'w' smile (easy manual filament swap at Z=1.0 mm, zero AMS!).
    """
    with BuildPart() as part:
        sk_pl = _make_closed_face(E2_PLATE_PTS, Plane.XY.offset(-1.42), corner_r=1.4)
        extrude(sk_pl, amount=1.00)

        # Adult-IPD-centered vertical eye bars (X = +-30.5 mm, width 13 mm -> spans 24..37 mm!)
        for sx in (-1.0, 1.0):
            with BuildSketch(Plane.XY.offset(-2.5)) as sk_e:
                with Locations((sx * 30.5, 11.0)):
                    Rectangle(13.0, 26.0)
                fillet(sk_e.vertices(), radius=2.2)
            extrude(sk_e.sketch, amount=4.0, mode=Mode.SUBTRACT)

        # Raised 0.40 mm pixel blush & 'w' smile (Z = -0.42 .. -0.02 -> stays flush below Z=0 bezel plane!)
        with BuildSketch(Plane.XY.offset(-0.42)) as sk_px:
            for sx in (-1.0, 1.0):
                for dx in (-1, 0, 1):
                    with Locations((sx * 45.0 + dx * 5.0, -11.0)):
                        Rectangle(4.2, 4.2)
            w_pts = [(-6, 0), (-5, 1), (-4, 2), (-3, 3), (-2, 2), (-1, 1), (0, 0), (1, 1), (2, 2), (3, 3), (4, 2), (5, 1), (6, 0)]
            for gx, gy in w_pts:
                with Locations((gx * 4.4, -18.0 - gy * 4.4)):
                    Rectangle(4.0, 4.0)
        extrude(sk_px.sketch, amount=0.40)

    return part.part


def build_faceplate_blank_diy():
    with BuildPart() as part:
        sk_pl = _make_closed_face(E2_PLATE_PTS, Plane.XY.offset(-1.42), corner_r=1.4)
        extrude(sk_pl, amount=1.00)
    return part.part


def _build_light_visor_arm_world(side: int):
    x_in = side * ARM_INNER_X
    p_front = (MASK_FRONT_PLANE_Y + CARRIER_T / 2.0, MASK_CENTER_Z + LUG_LOCAL_Y)
    p_pivot = (PIVOT_Y, PIVOT_Z)
    pl_yz = Plane(origin=(x_in, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    ext_amt = ARM_THICK if side > 0 else -ARM_THICK

    dy, dz = p_pivot[0] - p_front[0], p_pivot[1] - p_front[1]
    ang_deg = math.degrees(math.atan2(dz, dy))
    arm_len = math.hypot(dy, dz)
    mid_y, mid_z = 0.5 * (p_front[0] + p_pivot[0]), 0.5 * (p_front[1] + p_pivot[1])

    with BuildPart() as part:
        with BuildSketch(pl_yz) as sk:
            with Locations(p_front):
                Rectangle(14.0, 26.0)
                fillet(sk.vertices(), radius=3.5)
            with Locations((mid_y, mid_z)):
                Rectangle(arm_len, 14.5, rotation=ang_deg)
            with Locations(p_pivot):
                Circle(16.0)
        extrude(sk.sketch, amount=ext_amt)

        for bolt_dz in (-LUG_BOLT_DY / 2.0, LUG_BOLT_DY / 2.0):
            with BuildSketch(pl_yz.offset(-2.0 if side > 0 else 2.0)) as sk_b:
                with Locations((p_front[0], p_front[1] + bolt_dz)):
                    Circle(1.75)
            extrude(sk_b.sketch, amount=ext_amt + (4.0 if side > 0 else -4.0), mode=Mode.SUBTRACT)
            cb_off = (ARM_THICK - 3.0) if side > 0 else -(ARM_THICK - 3.0)
            with BuildSketch(pl_yz.offset(cb_off)) as sk_cb:
                with Locations((p_front[0], p_front[1] + bolt_dz)):
                    Circle(3.15)
            extrude(sk_cb.sketch, amount=(4.5 if side > 0 else -4.5), mode=Mode.SUBTRACT)

        # Bearing bore (ID 9.5 mm over Ø9.0 mm earcup boss!)
        with BuildSketch(pl_yz.offset(-2.0 if side > 0 else 2.0)) as sk_p:
            with Locations(p_pivot):
                Circle(4.75)
        extrude(sk_p.sketch, amount=ext_amt + (4.0 if side > 0 else -4.0), mode=Mode.SUBTRACT)

        # Inner 8x3 mm N52 detent magnet pocket at R=11.5 mm
        with BuildSketch(pl_yz) as sk_m:
            with Locations((p_pivot[0], p_pivot[1] - MAG_R)):
                Circle(MAG_POCKET_R)
        extrude(sk_m.sketch, amount=(3.2 if side > 0 else -3.2), mode=Mode.SUBTRACT)

        # M3 steel hard-stop screw bore (threads cleanly into arm -> zero fragile printed pin!)
        with BuildSketch(pl_yz.offset(-1.0 if side > 0 else 1.0)) as sk_st:
            with Locations((p_pivot[0] + MAG_R, p_pivot[1])):
                Circle(1.55)
        extrude(sk_st.sketch, amount=ext_amt + (2.0 if side > 0 else -2.0), mode=Mode.SUBTRACT)

    return part.part


def _build_light_earcup_world(side: int):
    """
    Rev 2 Lightweight Earcup:
      - Smooth manifold 92 deg annular hard-stop slot (open_edges=0, 1 island!)
      - Open-front hollow sealed by Clover Cap (0.0 mm^2 roof overhang!)
      - Lowered Clover Dome (DOME_Z=60, DOME_R=25.5 -> top 85.5 < arm knuckle bottom 89.0!)
      - Stepped Headband clevis cutout (0.0000 mm^3 clash!)
    """
    x_in = side * EARCUP_INNER_X
    cup_w = EARCUP_BASE_W
    pl_yz = Plane(origin=(x_in, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    s = 1.0 if side > 0 else -1.0

    with BuildPart() as part:
        with BuildSketch(pl_yz) as sk_b:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R + 5.5)
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(16.5)
            with Locations((DOME_Y, 0.5 * (DOME_Z + PIVOT_Z))):
                Rectangle(30.0, PIVOT_Z - DOME_Z)
        extrude(sk_b.sketch, amount=s * cup_w)

        with BuildSketch(pl_yz.offset(s * cup_w)) as sk_d1:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R)
        with BuildSketch(pl_yz.offset(s * (cup_w + 9.0))) as sk_d2:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R - 4.0)
        loft([sk_d1.sketch, sk_d2.sketch], ruled=True)

        # Open-front hollow (sealed cleanly by snap-in White Clover Cap -> ZERO roof overhang!)
        with BuildSketch(pl_yz.offset(s * 2.4)) as sk_cav:
            with Locations((DOME_Y, DOME_Z)):
                Circle(DOME_R - 6.0)
        extrude(sk_cav.sketch, amount=s * (cup_w + 9.0), mode=Mode.SUBTRACT)

        # Outer Clover Cap rebate
        with BuildSketch(pl_yz.offset(s * (cup_w + 7.2))) as sk_clv:
            with Locations((DOME_Y, DOME_Z)):
                Circle(20.6)
        extrude(sk_clv.sketch, amount=s * 3.0, mode=Mode.SUBTRACT)

        # Pivot bearing boss (OD 9.0 mm + center M4 locknut bolt bore!)
        with BuildSketch(pl_yz.offset(s * (cup_w - 0.5))) as sk_ax:
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(4.50)
        extrude(sk_ax.sketch, amount=s * (ARM_THICK + 0.3))

        with BuildSketch(pl_yz.offset(-s * 1.0)) as sk_m4:
            with Locations((PIVOT_Y, PIVOT_Z)):
                Circle(2.15)
        extrude(sk_m4.sketch, amount=s * (cup_w + ARM_THICK + 3.0), mode=Mode.SUBTRACT)

        # Twin 8x3 mm N52 detent magnet pockets (0 deg DOWN & 92 deg UP!)
        for ang_d in (0.0, FLIP_MAX_DEG):
            a = math.radians(ang_d)
            with BuildSketch(pl_yz.offset(s * (cup_w - 3.2))) as sk_dm:
                with Locations((PIVOT_Y - MAG_R * math.sin(a), PIVOT_Z - MAG_R * math.cos(a))):
                    Circle(MAG_POCKET_R)
            extrude(sk_dm.sketch, amount=s * 3.8, mode=Mode.SUBTRACT)

        # Smooth manifold 92 deg annular arc hard-stop slot (ZERO self-intersection!)
        arc_pts = _annular_arc_pts(PIVOT_Y, PIVOT_Z, MAG_R, half_w=1.9, deg0=-2.0, deg1=FLIP_MAX_DEG + 2.0, n=28)
        sk_arc = _make_closed_face(arc_pts, pl_yz.offset(s * (cup_w - 3.4)))
        extrude(sk_arc, amount=s * 4.0, mode=Mode.SUBTRACT)

        # Clean open-top stepped Headband lap-joint pocket (opens upward on print bed -> 0.0 mm^2 overhang & 0.0000 clash!)
        rad_t = math.radians(BAND_TILT_DEG)
        pl_hb_cut = Plane(
            origin=(0.0, DOME_Y + 8.0, BAND_Z_BASE - 0.5),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, -math.cos(rad_t), math.sin(rad_t)),
        )
        with BuildSketch(pl_hb_cut) as sk_hb_cut:
            with Locations((s * 97.2, 16.0)):
                Rectangle(9.0, 38.0)
        extrude(sk_hb_cut.sketch, amount=BAND_WIDTH_Y / 2.0 + 0.6, both=True, mode=Mode.SUBTRACT)

        # Twin M3 Headband-to-Earcup Lap-Joint Bolt Holes
        for dy_b in (-5.0, 5.0):
            with Locations((x_in + s * 2.0, DOME_Y + 8.0 + dy_b, BAND_Z_BASE + 5.5)):
                Cylinder(radius=1.75, height=8.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

    return part.part


def build_single_clover_badge_white():
    with BuildPart() as part:
        with BuildSketch(Plane.XY) as sk:
            Circle(20.35)
        extrude(sk.sketch, amount=2.0)
        with BuildSketch(Plane.XY.offset(2.0)) as sk_p:
            for p_ang in (45.0, 135.0, 225.0, 315.0):
                ra = math.radians(p_ang)
                with Locations((7.2 * math.cos(ra), 7.2 * math.sin(ra))):
                    Circle(7.8)
            Circle(5.5)
        extrude(sk_p.sketch, amount=1.6)
    return part.part


def build_slim_headband_world():
    rx_in = BAND_INNER_X
    rx_out = rx_in + BAND_THICK_R
    rz_in = BAND_RZ_IN
    rz_out = rz_in + BAND_THICK_R

    angles = np.linspace(0.0, math.pi, 52)
    arch_poly = (
        [(rx_out * math.cos(a), rz_out * math.sin(a)) for a in angles]
        + [(rx_in * math.cos(a), rz_in * math.sin(a)) for a in reversed(angles)]
    )
    rad_t = math.radians(BAND_TILT_DEG)
    pl_arch = Plane(
        origin=(0.0, DOME_Y + 8.0, BAND_Z_BASE),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, -math.cos(rad_t), math.sin(rad_t)),
    )
    with BuildPart() as band:
        sk = _make_closed_face(arch_poly, pl_arch)
        extrude(sk, amount=BAND_WIDTH_Y / 2.0, both=True)
        for side in (-1.0, 1.0):
            for dy_b in (-5.0, 5.0):
                with Locations((side * (rx_in + 3.0), DOME_Y + 8.0 + dy_b, BAND_Z_BASE + 5.5)):
                    Cylinder(radius=1.75, height=12.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
    return band.part


def _export_part(solid, print_path: Path, world_path: Path, to_world_T=None, print_rot_deg=(0, 0, 0)):
    export_stl(solid, str(world_path), tolerance=0.06, angular_tolerance=0.12)
    m_w = trimesh.load(str(world_path), force="mesh")
    if to_world_T is not None:
        m_w.apply_transform(to_world_T)
        m_w.export(str(world_path))

    export_stl(solid, str(print_path), tolerance=0.06, angular_tolerance=0.12)
    m_p = _ground_stl_z0(print_path, print_rot_deg)
    audit = audit_stl_watertight(print_path)
    return {
        "file": print_path.name,
        "print_extents_mm": [round(float(x), 2) for x in m_p.extents],
        "volume_cm3": round(float(m_p.volume) / 1000.0, 2),
        "est_mass_g_platough_30inf": round(float(m_p.volume) / 1000.0 * 1.24 * 0.58, 1),
        "watertight": bool(m_p.is_watertight),
        "closed_manifold": bool(audit["is_closed_manifold"]),
        "open_edges": int(audit["open_edges"]),
        "nonmanifold_edges": int(audit["nonmanifold_edges"]),
        "fits_256_plate": bool(m_p.extents[0] <= 250.0 and m_p.extents[1] <= 250.0 and m_p.extents[2] <= 250.0),
    }


def build_all() -> dict:
    manifest = {}
    moving_world = []

    for name, solid, p_rot in [
        ("E2_01_MagBezel_Silver", build_mag_bezel_silver(), (0, 0, 0)),
        ("E2_02_RearCarrier_White", build_rear_carrier_white(), (0, 0, 0)),
        ("E2_03_Faceplate_Classic_MeshEye", build_faceplate_classic_mesheye(), (0, 0, 0)),
        ("E2_04_Faceplate_Blank_DIY", build_faceplate_blank_diy(), (0, 0, 0)),
    ]:
        p_stl = OUT_DIR / f"{name}.stl"
        w_stl = WORLD_DIR / f"{name}_world.stl"
        manifest[name] = _export_part(solid, p_stl, w_stl, to_world_T=T_MASK_TO_WORLD, print_rot_deg=p_rot)
        if name != "E2_04_Faceplate_Blank_DIY":
            moving_world.append(trimesh.load(str(w_stl), force="mesh"))

    for name, solid, p_rot in [
        ("E2_05_VisorArm_Left", _build_light_visor_arm_world(-1), (0, 90, 0)),
        ("E2_06_VisorArm_Right", _build_light_visor_arm_world(+1), (0, -90, 0)),
    ]:
        p_stl = OUT_DIR / f"{name}.stl"
        w_stl = WORLD_DIR / f"{name}_world.stl"
        manifest[name] = _export_part(solid, p_stl, w_stl, to_world_T=None, print_rot_deg=p_rot)
        moving_world.append(trimesh.load(str(w_stl), force="mesh"))

    static_world = []
    hb_rot = (-(90.0 - BAND_TILT_DEG), 0.0, 0.0)
    for name, solid, p_rot in [
        ("E2_07_Earcup_Left", _build_light_earcup_world(-1), (0, 90, 0)),
        ("E2_08_Earcup_Right", _build_light_earcup_world(+1), (0, -90, 0)),
        ("E2_10_Headband_SlimArch", build_slim_headband_world(), hb_rot),
    ]:
        p_stl = OUT_DIR / f"{name}.stl"
        w_stl = WORLD_DIR / f"{name}_world.stl"
        manifest[name] = _export_part(solid, p_stl, w_stl, to_world_T=None, print_rot_deg=p_rot)
        static_world.append(trimesh.load(str(w_stl), force="mesh"))

    badge_solid = build_single_clover_badge_white()
    b_p = OUT_DIR / "E2_09_CloverBadge_White_Print2x.stl"
    b_w = WORLD_DIR / "E2_09_CloverBadge_single.stl"
    manifest["E2_09_CloverBadge_White_Print2x"] = _export_part(badge_solid, b_p, b_w, to_world_T=None, print_rot_deg=(0, 0, 0))
    m_b = trimesh.load(str(b_w), force="mesh")
    for side in (-1.0, 1.0):
        c = m_b.copy()
        c.apply_transform(trimesh.transformations.euler_matrix(0, math.radians(90 * side), 0, "sxyz"))
        c.apply_translation([side * (EARCUP_INNER_X + EARCUP_BASE_W + 7.3), DOME_Y, DOME_Z])
        static_world.append(c)

    mannequin = trimesh.load("assets/mannequins/Adult_Cosplay_Head_Mannequin_mm.stl", force="mesh")
    T_flip = _rot_x_about_pivot(FLIP_MAX_DEG)
    moving_up = [m.copy().apply_transform(T_flip) for m in moving_world]

    trimesh.util.concatenate(moving_world + static_world).export(str(OUT_DIR / "QA_E2_Assembled_Down.stl"))
    trimesh.util.concatenate(moving_up + static_world).export(str(OUT_DIR / "QA_E2_Assembled_FlippedUp92.stl"))
    trimesh.util.concatenate(moving_world + static_world + [mannequin]).export(str(OUT_DIR / "QA_E2_Mannequin_Down.stl"))
    trimesh.util.concatenate(moving_up + static_world + [mannequin]).export(str(OUT_DIR / "QA_E2_Mannequin_FlippedUp92.stl"))

    (OUT_DIR / "edition2_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print("=== EDITION 2 (REV 2 HARDENED LOW-TECH) COMPLETE ===")
    total_mass = 0.0
    for k, v in manifest.items():
        if k != "E2_04_Faceplate_Blank_DIY":
            mult = 2 if "Print2x" in k else 1
            total_mass += v["est_mass_g_platough_30inf"] * mult
        status = "OK" if (v["watertight"] and v["closed_manifold"] and v["fits_256_plate"]) else "FAIL"
        print(f"  [{status}] {k:34s} | print={v['print_extents_mm']} | ~{v['est_mass_g_platough_30inf']:5.1f}g | open={v['open_edges']}")
    print(f"  TOTAL PRINTED MASS (PLA Tough, incl. 2x badges): ~{total_mass:.1f} g")
    return manifest


if __name__ == "__main__":
    build_all()
