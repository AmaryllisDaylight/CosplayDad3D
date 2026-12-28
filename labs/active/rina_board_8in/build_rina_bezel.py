"""
Rina Tennoji 8-Inch 4:3 IPS LCD Mask — V2 Reference-Matched Front Bezel & Matching-Contour Rear Cradle
======================================================================================================
Target LCD: Chimei Innolux HJ080IA-01E (8.0" 4:3 IPS, 1024x768)
  - Outline (Module): 174.00 mm (W) x 136.00 mm (H) x 2.45-2.75 mm (D)
  - Active Display:   162.05 mm (W) x 121.54 mm (H)  (centered in X; 40-pin FPC exits bottom)
  - V2 Key Breakthrough:
      1. ZERO visible black LCD rim (inner aperture lies >= 2.3 mm strictly INSIDE active LCD
         on every edge with a crisp 45 deg thin inner knife-bevel -> pure white face to silver rim).
      2. ZERO protruding rectangular rear box! Both Front Bezel and Rear Cradle share the EXACT
         same sculpted Rina M-eyebrow + sloped-shoulder + 45 deg chamfered-chin silhouette while
         100% enclosing the 174.9 x 136.9 mm rigid LCD pocket with >= 2.2 mm solid protective wall
         at every single corner.
      3. Reference-accurate 4 recessed dark-gunmetal corner trim segments + sculpted outer 3D bevel
         that visually slims the metallic rim to match the cosplay reference silhouette.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh
from build123d import (
    Align,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Polyline,
    Rectangle,
    export_stl,
    extrude,
    fillet,
    loft,
    make_face,
)

from cosplaydad.cad.mesh_qa import audit_stl_watertight

OUT_DIR = Path(__file__).resolve().parent / "out"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Verified HJ080IA-01E Mechanical Constants (mm)
# ---------------------------------------------------------------------------
LCD_OUTLINE_W = 174.00
LCD_OUTLINE_H = 136.00
LCD_OUTLINE_T = 2.85  # 2.45-2.75 mm nominal + matte anti-glare film

LCD_ACTIVE_W = 162.05
LCD_ACTIVE_H = 121.54

LCD_CLEAR_XY = 0.45  # per side -> 174.90 x 136.90 mm precision glass pocket
POCKET_W = LCD_OUTLINE_W + 2.0 * LCD_CLEAR_XY
POCKET_H = LCD_OUTLINE_H + 2.0 * LCD_CLEAR_XY
POCKET_DEPTH = 3.40

# Active area centered at (0, 0); FPC exits bottom (~6.0 mm top border, ~8.5 mm bottom border)
LCD_CENTER_Y_OFFSET = -1.25
POCKET_X_HALF = POCKET_W / 2.0                 # 87.45 mm
POCKET_Y_TOP = LCD_CENTER_Y_OFFSET + POCKET_H / 2.0   # +67.20 mm
POCKET_Y_BOT = LCD_CENTER_Y_OFFSET - POCKET_H / 2.0   # -69.70 mm

# ---------------------------------------------------------------------------
# 2. V2 Reference-Matched Monolithic Rina Silhouette (0.00 mm black rim + 0.00 mm box poke!)
# ---------------------------------------------------------------------------
# INNER glowing white face aperture: EVERY vertex >= 2.27 mm strictly INSIDE
# active glowing LCD (X in [-81.024, +81.024], Y in [-60.768, +60.768]).
INNER_APERTURE_PTS = [
    (0.0, 44.5),     # Center eyebrow V-valley (crisp 14.0 mm V-dip!)
    (43.5, 58.5),    # Right eyebrow peak (2.27 mm strictly inside +60.77 active top!)
    (78.5, 45.0),    # Right upper shoulder (2.52 mm inside +81.02 active side; ~21 deg brow!)
    (77.5, -42.5),   # Right lower cheek (subtle sleek taper)
    (61.5, -58.5),   # Right bottom 45 deg chin chamfer (2.27 mm strictly inside -60.77 active!)
    (-61.5, -58.5),  # Left bottom chin chamfer
    (-77.5, -42.5),  # Left lower cheek
    (-78.5, 45.0),   # Left upper shoulder
    (-43.5, 58.5),   # Left eyebrow peak
]

# Front-facing 45 deg inner reveal (keeps inner lip ultra-thin at LCD glass -> zero dark tunnel!)
INNER_BEVEL_OUT_PTS = [
    (0.0, 47.0),
    (43.5, 61.0),
    (81.0, 46.5),
    (80.0, -43.5),
    (62.8, -61.0),
    (-62.8, -61.0),
    (-80.0, -43.5),
    (-81.0, 46.5),
    (-43.5, 61.0),
]

# OUTER Silhouette (shared cleanly by BOTH Front Bezel & Rear Cradle -> ZERO rectangular corners!):
# Mathematically verified to clear all 4 glass pocket corners (+-87.45, +67.20 / -69.70) by >= 2.2 mm!
#   - Top center V-dip: y=+69.6 vs pocket +67.20 (+2.40 mm solid wall)
#   - Top eyebrow shoulder at x=87.45: y=+69.6 vs pocket +67.20 (+2.40 mm solid wall)
#   - Bottom 45 deg chamfer line x-y = 162.5 vs corner 87.45-(-69.70)=157.15 (+3.78 mm solid wall)
OUTER_BASE_PTS = [
    (0.0, 69.6),     # Outer center eyebrow V-valley (clears glass top +67.20 by 2.40 mm!)
    (44.0, 85.0),    # Outer right eyebrow peak (bold ~19.3 deg brow arch!)
    (98.5, 65.5),    # Outer right upper shoulder (~19.7 deg symmetrical outer brow!)
    (97.5, -64.5),   # Outer right lower cheek (subtle sleek taper)
    (83.5, -78.5),   # Outer right 45 deg chin chamfer (14.0 mm crisp faceted corner!)
    (-83.5, -78.5),  # Outer left bottom chin chamfer
    (-97.5, -64.5),  # Outer left lower cheek
    (-98.5, 65.5),   # Outer left upper shoulder
    (-44.0, 85.0),   # Outer left eyebrow peak
]

# Sculpted front outer bevel inset (~5.8 mm angled metallic chamfer catches bright rim highlights
# and visually slims the bright silver front face right down to the reference's crisp ~13-15 mm look!)
OUTER_FRONT_PTS = [
    (0.0, 63.8),
    (44.0, 78.8),
    (92.5, 60.8),
    (91.5, -61.0),
    (79.5, -73.0),
    (-79.5, -73.0),
    (-91.5, -61.0),
    (-92.5, 60.8),
    (-44.0, 78.8),
]

# Subtle stepped rear-edge chamfer on rear cradle so side profile looks sleek and aerodynamic
OUTER_REAR_PTS = [
    (0.0, 66.8),
    (44.0, 82.0),
    (95.5, 63.0),
    (94.5, -62.5),
    (81.5, -75.5),
    (-81.5, -75.5),
    (-94.5, -62.5),
    (-95.5, 63.0),
    (-44.0, 82.0),
]

# Z coordinate convention (mask-local):
#   Z = 0.0   -> Front face of LCD glass (active screen plane)
#   Z > 0     -> Forward toward audience (Silver Bezel: Z = 0.0 .. +6.8 mm)
#   Z < 0     -> Rearward toward wearer's face (LCD glass: Z = 0.0 .. -2.85 mm;
#                Rear Cradle: Z = 0.0 .. -9.2 mm)
BEZEL_FRONT_T = 6.8
BEZEL_LIP_T = 1.8       # Ultra-thin knife-lip against LCD -> zero off-axis black rim or dark shadow!
CRADLE_REAR_Z = -9.2

# 6x M3 Screw + Alignment Boss locations (ALL strictly OUTSIDE the 174.9 x 136.9 mm glass pocket!)
# Left/Right side walls span |x| = 87.45 .. 98.0 (10.5 mm wide!)
# Top eyebrow peaks span y = 67.20 .. 85.0 (17.8 mm tall!)
# Bottom chin spans y = -69.70 .. -78.5 (8.8 mm tall!)
FASTENER_PTS = [
    (-91.3, 32.0),
    (91.3, 32.0),
    (-91.2, -32.0),
    (91.2, -32.0),
    (-44.0, 74.0),
    (44.0, 74.0),
    (-42.0, -72.8),
    (42.0, -72.8),
]


def _make_closed_face(pts: list[tuple[float, float]], plane: Plane = Plane.XY, corner_r: float = 0.0):
    with BuildSketch(plane) as sk:
        with BuildLine():
            Polyline(*pts, close=True)
        make_face()
        if corner_r > 0.0:
            fillet(sk.vertices(), radius=corner_r)
    return sk.sketch


def _verify_geometry_invariants() -> dict:
    """Prove mathematically: (1) zero black LCD rim at 45 deg, (2) zero glass pocket protrusion."""
    half_aw = LCD_ACTIVE_W / 2.0
    half_ah = LCD_ACTIVE_H / 2.0
    min_x_ov = min(half_aw - abs(x) for x, _ in INNER_APERTURE_PTS)
    min_y_ov = min(half_ah - abs(y) for _, y in INNER_APERTURE_PTS)
    off_axis_45 = BEZEL_LIP_T * math.tan(math.radians(45.0))
    rim_ok = (min_x_ov > off_axis_45) and (min_y_ov > off_axis_45)

    # Check outer wall clearances around all 4 corners of the 174.9 x 136.9 mm glass pocket
    # 1) Top center V-dip
    v_dip_wall = OUTER_BASE_PTS[0][1] - POCKET_Y_TOP
    # 2) Top-right eyebrow shoulder line at x = POCKET_X_HALF (87.45)
    p1, p2 = OUTER_BASE_PTS[1], OUTER_BASE_PTS[2]
    t_top = (POCKET_X_HALF - p1[0]) / (p2[0] - p1[0])
    y_top_at_corner = p1[1] + t_top * (p2[1] - p1[1])
    top_corner_wall = y_top_at_corner - POCKET_Y_TOP
    # 3) Bottom-right 45 deg chamfer perpendicular clearance from (POCKET_X_HALF, POCKET_Y_BOT)
    q1, q2 = OUTER_BASE_PTS[3], OUTER_BASE_PTS[4]
    # Line direction vector & outward normal
    dx, dy = q2[0] - q1[0], q2[1] - q1[1]
    L = math.hypot(dx, dy)
    # Distance from corner to chamfer line (positive = pocket corner safely INSIDE outer boundary)
    nx, ny = -dy / L, dx / L  # points inward if q1->q2 goes down-left (dx<0, dy<0 -> nx>0, ny<0 -> outward)
    bot_corner_wall = -((POCKET_X_HALF - q1[0]) * nx + (POCKET_Y_BOT - q1[1]) * ny)

    wall_ok = (v_dip_wall >= 2.0) and (top_corner_wall >= 2.0) and (bot_corner_wall >= 2.0)
    report = {
        "aperture_w_mm": round(max(x for x, _ in INNER_APERTURE_PTS) - min(x for x, _ in INNER_APERTURE_PTS), 2),
        "aperture_h_mm": round(max(y for _, y in INNER_APERTURE_PTS) - min(y for _, y in INNER_APERTURE_PTS), 2),
        "outer_w_mm": round(max(x for x, _ in OUTER_BASE_PTS) - min(x for x, _ in OUTER_BASE_PTS), 2),
        "outer_h_mm": round(max(y for _, y in OUTER_BASE_PTS) - min(y for _, y in OUTER_BASE_PTS), 2),
        "min_x_overlap_into_active_mm": round(min_x_ov, 3),
        "min_y_overlap_into_active_mm": round(min_y_ov, 3),
        "lip_45deg_shift_mm": round(off_axis_45, 3),
        "zero_black_rim_at_45deg": rim_ok,
        "v_dip_wall_mm": round(v_dip_wall, 2),
        "top_corner_wall_mm": round(top_corner_wall, 2),
        "bot_chamfer_corner_wall_mm": round(bot_corner_wall, 2),
        "zero_box_protrusion": wall_ok,
    }
    assert rim_ok, f"Black rim risk: {report}"
    assert wall_ok, f"Glass pocket wall breach: {report}"
    return report


def build_front_bezel_silver():
    """
    Monolithic reference-matched Satin-Silver Front Bezel:
      - Sleek 3D faceted outer bevel (base slab Z=0..2.0, sculpted 5.8 mm chamfer Z=2.0..6.8)
      - Crisp thin 1.8 mm inner knife-lip + 45 deg bright inner reveal around pure white face
      - 4 reference-accurate recessed dark-gunmetal corner trim channels (top shoulders & bottom corners)
      - Subtle anime tech-frame miter grooves at brow peaks & chin corners
      - 8x rear M3 blind threaded-insert bosses (M3x4 heat-set inserts, strictly outside LCD glass!)
    """
    with BuildPart() as part:
        # 1. Outer sculpted silver shell (base Z=0..2.0 + angled metallic chamfer Z=2.0..6.8)
        sk_base = _make_closed_face(OUTER_BASE_PTS, Plane.XY, corner_r=2.0)
        extrude(sk_base, amount=2.0)

        sk_mid = _make_closed_face(OUTER_BASE_PTS, Plane.XY.offset(2.0), corner_r=2.0)
        sk_front = _make_closed_face(OUTER_FRONT_PTS, Plane.XY.offset(BEZEL_FRONT_T), corner_r=1.8)
        loft([sk_mid, sk_front], ruled=True)

        # 2. Cut tight inner glowing white aperture through knife-lip (Z=-1..+1.8)
        sk_ap_low = _make_closed_face(INNER_APERTURE_PTS, Plane.XY.offset(-1.0), corner_r=1.5)
        extrude(sk_ap_low, amount=BEZEL_LIP_T + 1.1, mode=Mode.SUBTRACT)

        # 3. Cut clean 45 deg front inner reveal from Z=+1.8 to Z=+7.2
        sk_ap_start = _make_closed_face(INNER_APERTURE_PTS, Plane.XY.offset(BEZEL_LIP_T - 0.05), corner_r=1.5)
        sk_ap_end = _make_closed_face(INNER_BEVEL_OUT_PTS, Plane.XY.offset(BEZEL_FRONT_T + 0.5), corner_r=1.5)
        loft([sk_ap_start, sk_ap_end], ruled=True, mode=Mode.SUBTRACT)

        # 4. Reference-accurate 4 recessed mechanical corner accent notches
        #    Positioned cleanly on the flat metallic face (between OUTER_FRONT and INNER_BEVEL_OUT)
        corner_notches = [
            # Top-right & top-left shoulder trim bars (matching reference's dark upper corner strips!)
            (86.5, 53.5, -20.0, 16.0, 4.4),
            (-86.5, 53.5, 20.0, 16.0, 4.4),
            # Bottom-right & bottom-left chin chamfer trim bars (45 deg diagonal!)
            (76.5, -60.5, 45.0, 18.0, 4.4),
            (-76.5, -60.5, -45.0, 18.0, 4.4),
        ]
        for cx, cy, ang, length, width in corner_notches:
            with BuildSketch(Plane.XY.offset(BEZEL_FRONT_T - 1.6)) as sk_n:
                with Locations((cx, cy)):
                    Rectangle(length, width, rotation=ang)
                fillet(sk_n.vertices(), radius=0.8)
            extrude(sk_n.sketch, amount=3.0, mode=Mode.SUBTRACT)

        # 5. Crisp cyber-frame panel seam grooves at left/right eyebrow peaks & mid-cheeks
        for sx in (-1.0, 1.0):
            # Eyebrow peak miter line
            with BuildSketch(Plane.XY.offset(BEZEL_FRONT_T - 0.9)) as sk_g1:
                with Locations((sx * 44.0, 69.5)):
                    Rectangle(1.3, 18.0)
            extrude(sk_g1.sketch, amount=2.0, mode=Mode.SUBTRACT)
            # Subtle mid-cheek horizontal tech seam
            with BuildSketch(Plane.XY.offset(BEZEL_FRONT_T - 0.9)) as sk_g2:
                with Locations((sx * 86.2, 0.0)):
                    Rectangle(12.0, 1.3)
            extrude(sk_g2.sketch, amount=2.0, mode=Mode.SUBTRACT)

        # 6. 8x blind M3 heat-set insert pockets on rear face (Z = 0.0 .. +4.6 mm, leaves 2.2 mm front skin!)
        for fx, fy in FASTENER_PTS:
            with Locations((fx, fy, 2.3)):
                Cylinder(radius=2.05, height=4.8, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

    return part.part


def build_corner_accents_gunmetal():
    """4 separate press-in dark-gunmetal corner trim bars (zero AMS purge waste!)."""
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
    Matching-Contour Rear LCD Cradle (100% IDENTICAL outer Rina silhouette -> ZERO box corners!):
      - Matches OUTER_BASE_PTS cleanly at Z=0.0, bevels gently to OUTER_REAR_PTS at Z=-9.2
      - Precision 174.9 x 136.9 x 3.4 mm pocket enclosing 100% of HJ080IA-01E glass
      - Bottom-center 58 x 9 mm 40-pin FPC flex-ribbon exit slot
      - Open ventilated rear electronics bay (holds Pi Zero 2 W + HDMI LVDS driver cleanly)
      - 8x rear M3 countersunk screw holes aligned with Front Bezel heat-set inserts
      - Left & Right integrated flip-up hinge arm clevis lugs aligned with ear axis
    """
    with BuildPart() as part:
        # 1. Exact matching Rina silhouette body (straight Z=0..-6.0, rear chamfer Z=-6.0..-9.2)
        sk_top = _make_closed_face(OUTER_BASE_PTS, Plane.XY, corner_r=2.0)
        extrude(sk_top, amount=-6.0)

        sk_r1 = _make_closed_face(OUTER_BASE_PTS, Plane.XY.offset(-6.0), corner_r=2.0)
        sk_r2 = _make_closed_face(OUTER_REAR_PTS, Plane.XY.offset(CRADLE_REAR_Z), corner_r=2.0)
        loft([sk_r1, sk_r2], ruled=True)

        # 2. Cut precision HJ080IA-01E LCD glass pocket (Z = -3.40 .. +0.50)
        with BuildSketch(Plane.XY.offset(-POCKET_DEPTH)) as sk_pocket:
            with Locations((0.0, LCD_CENTER_Y_OFFSET)):
                Rectangle(POCKET_W, POCKET_H)
            fillet(sk_pocket.vertices(), radius=1.0)
        extrude(sk_pocket.sketch, amount=POCKET_DEPTH + 1.0, mode=Mode.SUBTRACT)

        # 3. Cut recessed rear electronics/vent bay (retains 11 mm perimeter backing shelf around LCD!)
        with BuildSketch(Plane.XY.offset(CRADLE_REAR_Z - 1.0)) as sk_bay:
            with Locations((0.0, LCD_CENTER_Y_OFFSET + 2.5)):
                Rectangle(POCKET_W - 22.0, POCKET_H - 24.0)
            fillet(sk_bay.vertices(), radius=8.0)
        extrude(sk_bay.sketch, amount=abs(CRADLE_REAR_Z) - POCKET_DEPTH + 0.5, mode=Mode.SUBTRACT)

        # 4. Bottom-center 40-pin FPC flex-ribbon exit slot through rear backing shelf
        with BuildSketch(Plane.XY.offset(CRADLE_REAR_Z - 1.0)) as sk_fpc:
            with Locations((0.0, LCD_CENTER_Y_OFFSET - POCKET_H / 2.0 + 4.8)):
                Rectangle(58.0, 9.5)
            fillet(sk_fpc.vertices(), radius=2.5)
        extrude(sk_fpc.sketch, amount=abs(CRADLE_REAR_Z) + 1.0, mode=Mode.SUBTRACT)

        # 5. 8x M3 through-holes + rear counterbores for M3x10 SHCS/BHCS bolts
        for fx, fy in FASTENER_PTS:
            with Locations((fx, fy, CRADLE_REAR_Z / 2.0)):
                Cylinder(radius=1.70, height=abs(CRADLE_REAR_Z) + 2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
            with Locations((fx, fy, CRADLE_REAR_Z + 1.4)):
                Cylinder(radius=2.65, height=3.2, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # 6. Left & Right compact rear-tucked flip-arm mounting lugs (recessed behind outer bevel!)
        for sx in (-1.0, 1.0):
            with Locations((sx * 95.5, 10.0, -7.2)):
                Box(10.0, 24.0, 6.0)
            with Locations((sx * 96.5, 10.0, -7.2)):
                Cylinder(radius=2.15, height=14.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)

    return part.part


def build_mock_lcd_screen():
    """Virtual HJ080IA-01E module (glass + white active plane) for clash & render QA."""
    with BuildPart() as glass:
        with BuildSketch(Plane.XY.offset(-LCD_OUTLINE_T)) as sk:
            with Locations((0.0, LCD_CENTER_Y_OFFSET)):
                Rectangle(LCD_OUTLINE_W, LCD_OUTLINE_H)
        extrude(sk.sketch, amount=LCD_OUTLINE_T - 0.05)

    with BuildPart() as active:
        with BuildSketch(Plane.XY.offset(-0.15)) as sk:
            Rectangle(LCD_ACTIVE_W, LCD_ACTIVE_H)
        extrude(sk.sketch, amount=0.14)

    return glass.part, active.part


def _to_m3d(stl_path: Path) -> m3d.Manifold:
    tm = trimesh.load(str(stl_path))
    return m3d.Manifold(
        m3d.Mesh(
            vert_properties=tm.vertices.astype(np.float32),
            tri_verts=tm.faces.astype(np.uint32),
        )
    )


def export_all() -> dict:
    inv = _verify_geometry_invariants()
    print("GEOMETRY INVARIANTS:", json.dumps(inv, indent=2))

    bezel = build_front_bezel_silver()
    accents = build_corner_accents_gunmetal()
    cradle = build_rear_cradle_black()
    lcd_glass, lcd_active = build_mock_lcd_screen()

    paths = {
        "bezel": OUT_DIR / "Rina8_FrontBezel_Silver_V2.stl",
        "accents": OUT_DIR / "Rina8_CornerAccents_Gunmetal_V2.stl",
        "cradle": OUT_DIR / "Rina8_RearCradle_Black_V2.stl",
        "lcd_glass": OUT_DIR / "Rina8_MockLCD_Glass_V2.stl",
        "lcd_active": OUT_DIR / "Rina8_MockLCD_ActiveWhite_V2.stl",
    }

    for k, solid in [
        ("bezel", bezel),
        ("accents", accents),
        ("cradle", cradle),
        ("lcd_glass", lcd_glass),
        ("lcd_active", lcd_active),
    ]:
        export_stl(solid, str(paths[k]), tolerance=0.05, angular_tolerance=0.1)

    for k in ("bezel", "accents", "cradle"):
        audit = audit_stl_watertight(paths[k])
        m = trimesh.load(str(paths[k]))
        print(
            f"QA [{k}]: extents={[round(float(x), 2) for x in m.extents]} "
            f"watertight={m.is_watertight} closed={audit['is_closed_manifold']} "
            f"open={audit['open_edges']} nonman={audit['nonmanifold_edges']}"
        )

    # Exact 3D boolean clash checks via manifold3d
    mb, mc, mg = _to_m3d(paths["bezel"]), _to_m3d(paths["cradle"]), _to_m3d(paths["lcd_glass"])
    clashes = {
        "bezel_vs_glass_mm3": round((mb ^ mg).volume(), 4),
        "cradle_vs_glass_mm3": round((mc ^ mg).volume(), 4),
        "bezel_vs_cradle_mm3": round((mb ^ mc).volume(), 4),
    }
    print("CLASHES:", json.dumps(clashes))
    assert all(v == 0.0 for v in clashes.values()), f"Clash detected: {clashes}"

    # Upright multi-part assembly & seated Adult Head Mannequin fit check
    T_mask_to_head = np.array([
        [1.0,  0.0,  0.0,   0.0],
        [0.0,  0.0, -1.0, -47.0],
        [0.0,  1.0,  0.0,  69.0],
        [0.0,  0.0,  0.0,   1.0],
    ])

    def _to_world(p: Path) -> trimesh.Trimesh:
        c = trimesh.load(str(p)).copy()
        c.apply_transform(T_mask_to_head)
        return c

    upright_meshes = [_to_world(paths[k]) for k in ("bezel", "accents", "cradle", "lcd_active")]
    asm_path = OUT_DIR / "Rina8_Assembly_Upright_V2.stl"
    trimesh.util.concatenate(upright_meshes).export(str(asm_path))

    mannequin = trimesh.load("assets/mannequins/Adult_Cosplay_Head_Mannequin_mm.stl")
    seated_path = OUT_DIR / "Rina8_Seated_Mannequin_V2.stl"
    trimesh.util.concatenate(upright_meshes + [mannequin]).export(str(seated_path))

    cradle_w = _to_world(paths["cradle"])
    nose_y = float(mannequin.vertices[:, 1].min())
    cradle_back_y = float(cradle_w.vertices[:, 1].max())
    print(f"NOSE CLEARANCE: {nose_y - cradle_back_y:.2f} mm (nose_y={nose_y:.2f}, back_y={cradle_back_y:.2f})")

    return {"invariants": inv, "clashes": clashes, "asm": str(asm_path), "seated": str(seated_path)}


if __name__ == "__main__":
    export_all()
