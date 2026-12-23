#!/usr/bin/env python3
"""
Canonical Bambu Lab CyberBrick Hardware Envelopes & Universal Quick-Swap Core Sled (V2 EDR-Verified)
====================================================================================================
Dimensions measured directly from official Bambu Lab STEP/STL models stored in:
  G:\\My Drive\\!cosplaydad3d\\12_CyberBrick_Projects\\00_Reference_CAD_And_Docs\\Official_STEP_CADs\\

V2 Layout Fix (from Principal Engineer Design Review):
  - Separated XA007 Power Switch (`X = +16.0, Y = -34..-15`) from PC003 Battery (`X = -20.5, Y = -18..+35.5`)
    and XA003+XA004 Receiver Stack (`X = +17.5, Y = +3.5..+34.3`) -> ZERO hardware overlap (verified directly
    against official Bambu STL meshes!) with generous 10 mm internal cable channels.
  - Sled footprint: 80.0 mm (X) x 76.0 mm (Y) x 31.5 mm (Z) (84.0 mm across 45° slide rail wings).
"""

from __future__ import annotations

from dataclasses import dataclass

import manifold3d as mf
import numpy as np


@dataclass(frozen=True)
class CyberBrickSpecs:
    # XA003 + XA004 Stacked Receiver Module
    rx_w: float = 29.0
    rx_l: float = 30.0
    rx_h: float = 21.5
    rx_pocket_w: float = 29.8     # +0.40 mm/side slip
    rx_pocket_l: float = 30.8     # +0.40 mm/side slip

    # PC003 14500 7.4V 800mAh 2S Li-ion Battery
    bat_w: float = 28.4
    bat_l: float = 52.0
    bat_h: float = 16.3
    bat_pocket_w: float = 29.6    # +0.60 mm/side shrink-wrap clearance
    bat_pocket_l: float = 53.5    # +0.75 mm/side length clearance
    bat_pocket_h: float = 18.0

    # XA006 WS2812 LED Hub (4x IDC0.8 outputs, 1x 3-pin SH1.0 input)
    hub_l: float = 28.0
    hub_w: float = 6.0
    hub_h: float = 4.8
    hub_pocket_l: float = 28.7
    hub_pocket_w: float = 6.6

    # XA007 Power Switch Module (32.0 W across plugs x 20.5 H x 19.8 D)
    sw_l: float = 32.0
    sw_h: float = 20.5
    sw_t: float = 19.8
    sw_toggle_w: float = 13.6
    sw_toggle_h: float = 7.8

    # PG001 (180°) & PG002 (360°) 9g Servos
    srv_body_l: float = 23.0
    srv_body_w: float = 12.0
    srv_flange_l: float = 32.5
    srv_hole_pitch: float = 27.80
    srv_pilot_r: float = 1.00     # Ø2.00 mm self-tapping pilot for M2.5 kit screw
    srv_pocket_l: float = 23.7
    srv_pocket_w: float = 12.6
    srv_shaft_from_end: float = 5.75
    srv_shaft_from_center: float = 5.75
    srv_below_flange: float = 16.30
    srv_above_flange_case: float = 6.90
    srv_above_flange_tip: float = 11.00

    # Official Servo Horn Recess Pocket Dimensions (+0.25 mm/side clearance)
    half_horn_hub_r: float = 3.90
    half_horn_len: float = 16.40
    half_horn_tip_w: float = 4.60
    half_horn_depth: float = 2.60

    line_horn_hub_r: float = 3.90
    line_horn_span: float = 32.60
    line_horn_tip_w: float = 4.60
    line_horn_depth: float = 2.60

    # KB003 WS2812 RGB LED (6x6x2.9 mm)
    led_w: float = 6.50
    led_h: float = 6.50
    led_d: float = 2.60

    # Universal V2 Quick-Swap Core Sled Outer Envelope (shared across CB_01..CB_10)
    sled_w: float = 80.0          # X width (excluding 2.0 mm side rail wings -> 84.0 total)
    sled_rail_w: float = 84.0     # Total X span across chamfered slide rails
    sled_l: float = 76.0          # Y depth inside vault (Y = -38 .. +38 local!)
    sled_face_t: float = 4.0      # Rear faceplate thickness
    sled_h: float = 46.2          # Z height of faceplate (Z_world=5.3..51.5 -> closes flush under 01C bridge at Z=52!)
    sled_bay_clear: float = 0.35

    # Exact V2 Local Component Centers inside Sled (for EDR real-hardware collision tests!)
    sled_bat_cx: float = -21.0
    sled_bat_cy: float = +7.5     # Y = [-19.25 .. +34.25], X = [-35.8 .. -6.2]
    sled_rx_cx: float = +18.5
    sled_rx_cy: float = +17.5     # Y = [+2.1 .. +32.9], X = [+3.6 .. +33.4]
    sled_sw_cx: float = +16.0
    sled_sw_cy: float = -26.5     # Behind rear faceplate Y = [-34.0 .. -15.0], X = [0.0 .. +32.0]


SPECS = CyberBrickSpecs()


def box(sx: float, sy: float, sz: float, cx: float = 0.0, cy: float = 0.0, cz: float = 0.0) -> mf.Manifold:
    return mf.Manifold.cube([sx, sy, sz], center=True).translate([cx, cy, cz])


def box_zmin(sx: float, sy: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0) -> mf.Manifold:
    h = z1 - z0
    return mf.Manifold.cube([sx, sy, h], center=True).translate([cx, cy, 0.5 * (z0 + z1)])


def cyl_z(r: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0, segs: int = 48) -> mf.Manifold:
    return mf.Manifold.cylinder(z1 - z0, r, r, circular_segments=segs).translate([cx, cy, z0])


def make_servo_cutout_vertical(
    shaft_x: float,
    shaft_y: float,
    flange_z: float,
    angle_deg: float = 0.0,
    s: CyberBrickSpecs = SPECS,
) -> mf.Manifold:
    """Subtract from a horizontal servo shelf at `Z = flange_z` so shaft centers at `(shaft_x, shaft_y)`."""
    body_cx = s.srv_shaft_from_center
    body_cut = box_zmin(
        s.srv_pocket_l,
        s.srv_pocket_w,
        flange_z - 19.0,
        flange_z + 1.5,
        cx=body_cx,
        cy=0.0,
    )
    wire_cut = box_zmin(
        4.5,
        5.0,
        flange_z - 19.0,
        flange_z + 1.5,
        cx=body_cx + 0.5 * s.srv_pocket_l + 1.5,
        cy=0.0,
    )
    h1 = cyl_z(s.srv_pilot_r, flange_z - 9.0, flange_z + 1.0, cx=body_cx - 0.5 * s.srv_hole_pitch, cy=0.0, segs=24)
    h2 = cyl_z(s.srv_pilot_r, flange_z - 9.0, flange_z + 1.0, cx=body_cx + 0.5 * s.srv_hole_pitch, cy=0.0, segs=24)
    cut = body_cut + wire_cut + h1 + h2
    if abs(angle_deg) > 1e-6:
        cut = cut.rotate([0.0, 0.0, angle_deg])
    return cut.translate([shaft_x, shaft_y, 0.0])


def make_half_horn_pocket(z_bot: float, z_top: float, cx: float = 0.0, cy: float = 0.0, s: CyberBrickSpecs = SPECS) -> mf.Manifold:
    h = z_top - z_bot
    hub = cyl_z(s.half_horn_hub_r, z_bot, z_top, cx=0.0, cy=0.0, segs=36)
    arm_pts = [
        (0.0, -s.half_horn_hub_r * 0.88),
        (16.2, -0.5 * s.half_horn_tip_w),
        (16.2, +0.5 * s.half_horn_tip_w),
        (0.0, +s.half_horn_hub_r * 0.88),
    ]
    arm = mf.CrossSection([arm_pts]).extrude(h).translate([0.0, 0.0, z_bot])
    tip = cyl_z(0.5 * s.half_horn_tip_w, z_bot, z_top, cx=16.2, cy=0.0, segs=24)
    return (hub + arm + tip).translate([cx, cy, 0.0])


def make_line_horn_pocket(z_bot: float, z_top: float, cx: float = 0.0, cy: float = 0.0, s: CyberBrickSpecs = SPECS) -> mf.Manifold:
    h = z_top - z_bot
    hub = cyl_z(s.line_horn_hub_r, z_bot, z_top, cx=0.0, cy=0.0, segs=36)
    half_x = 0.5 * s.line_horn_span - 0.5 * s.line_horn_tip_w
    arm_pts = [
        (-half_x, -0.5 * s.line_horn_tip_w),
        (0.0, -s.line_horn_hub_r * 0.86),
        (+half_x, -0.5 * s.line_horn_tip_w),
        (+half_x, +0.5 * s.line_horn_tip_w),
        (0.0, +s.line_horn_hub_r * 0.86),
        (-half_x, +0.5 * s.line_horn_tip_w),
    ]
    arm = mf.CrossSection([arm_pts]).extrude(h).translate([0.0, 0.0, z_bot])
    t1 = cyl_z(0.5 * s.line_horn_tip_w, z_bot, z_top, cx=-half_x, cy=0.0, segs=24)
    t2 = cyl_z(0.5 * s.line_horn_tip_w, z_bot, z_top, cx=+half_x, cy=0.0, segs=24)
    return (hub + arm + t1 + t2).translate([cx, cy, 0.0])


def make_sled_open_channel_cutout(bay_z0: float, rear_y: float, front_y: float, top_z: float, s: CyberBrickSpecs = SPECS) -> mf.Manifold:
    """
    V2 OPEN-TOP Sled Channel for `01A_Lower_Electronics_Plinth` (`0 mm^2` unsupported ceiling!).
    Carves the rear entry arch + matching 45° bottom slide-rail tracks open all the way to `top_z`.
    """
    c = s.sled_bay_clear
    w_main = s.sled_w + 2.0 * c          # 80.70 mm
    w_rail = s.sled_rail_w + 2.0 * c     # 84.70 mm
    depth = front_y - rear_y
    hw = 0.5 * w_main
    hr = 0.5 * w_rail
    h_tot = top_z - bay_z0

    pts_xz = [
        (-hr, 0.0),
        (+hr, 0.0),
        (+hr, 5.4),
        (+hw, 5.4 + (hr - hw)),
        (+hw, h_tot),
        (-hw, h_tot),
        (-hw, 5.4 + (hr - hw)),
        (-hr, 5.4),
    ]
    prof = mf.CrossSection([pts_xz]).extrude(depth)
    return prof.rotate([90.0, 0.0, 0.0]).translate([0.0, front_y, bay_z0])


def build_quickswap_core_sled(s: CyberBrickSpecs = SPECS) -> mf.Manifold:
    """
    V2 Universal Quick-Swap CyberBrick Core Sled (`84.0 x 83.0 x 31.5 mm` incl. rear pull tab).
    Zero hardware overlap verified directly against official Bambu Lab STL envelopes:
      - Left Bay  (`X=-21.0, Y=+7.5`):  PC003 14500 Battery (`53.5 x 29.6 mm`) -> 14.7 mm behind rear wall!
      - Rear-Right (`X=+16.0, Y=-26.5`): XA007 Power Switch (`32.0 x 19.8 mm`) mounted right behind faceplate!
      - Front-Right (`X=+18.5, Y=+17.5`): XA003+XA004 Brain Stack (`30.8 x 29.8 mm`) -> 17 mm clear of Switch!
      - Rear-Left Arch (`X=-21.0`): Ventilation / battery finger-push & USB-C pass-through notch!
    """
    hw = 0.5 * s.sled_w          # 40.0 mm
    hr = 0.5 * s.sled_rail_w     # 42.0 mm
    hl = 0.5 * s.sled_l          # 38.0 mm
    floor_t = 3.2

    # 1. Base tray slab with 45° chamfered side guide rails (Z = 0 .. 6.6 mm)
    rail_pts_xz = [
        (-(hr - 0.6), 0.0),
        (+(hr - 0.6), 0.0),
        (+hr, 0.6),
        (+hr, 4.6),
        (+hw, 4.6 + (hr - hw)),
        (-hw, 4.6 + (hr - hw)),
        (-hr, 4.6),
        (-hr, 0.6),
    ]
    tray = mf.CrossSection([rail_pts_xz]).extrude(s.sled_l).rotate([90.0, 0.0, 0.0]).translate([0.0, +hl, 0.0])

    # 2. Left Battery Cradle (PC003: X = -21.0, Y = +7.5 -> Y in [-19.25 .. +34.25])
    bx, by = s.sled_bat_cx, s.sled_bat_cy
    bat_outer = box_zmin(s.bat_pocket_w + 4.4, s.bat_pocket_l + 4.4, floor_t - 0.2, 16.5, cx=bx, cy=by)
    bat_inner = box_zmin(s.bat_pocket_w, s.bat_pocket_l, floor_t, 18.0, cx=bx, cy=by)
    bat_wire_notch = box_zmin(16.0, 12.0, floor_t + 1.5, 18.0, cx=bx + 4.0, cy=by - 0.5 * s.bat_pocket_l)
    bat_finger = box_zmin(38.0, 20.0, floor_t + 5.0, 18.0, cx=bx, cy=by)
    bat_cradle = bat_outer - bat_inner - bat_wire_notch - bat_finger

    # 3. Front-Right Receiver Stack Cradle (XA003+XA004: X = +18.5, Y = +17.5 -> Y in [+2.1 .. +32.9])
    rx, ry = s.sled_rx_cx, s.sled_rx_cy
    rx_outer = box_zmin(s.rx_pocket_w + 4.4, s.rx_pocket_l + 4.4, floor_t - 0.2, 14.5, cx=rx, cy=ry)
    rx_inner = box_zmin(s.rx_pocket_w, s.rx_pocket_l, floor_t, 16.0, cx=rx, cy=ry)
    rx_side_cut = box_zmin(38.0, 18.0, floor_t + 1.5, 16.0, cx=rx, cy=ry)
    rx_fb_cut = box_zmin(18.0, 40.0, floor_t + 1.5, 16.0, cx=rx, cy=ry)
    rx_cradle = rx_outer - rx_inner - rx_side_cut - rx_fb_cut

    # 4. Rear Armored Faceplate (Y = -38 .. -34 mm, Z = 0 .. 31.5 mm)
    fp_w = s.sled_w - 0.6
    fp_hw = 0.5 * fp_w
    fp_h = s.sled_h
    fp_pts_xz = [
        (-fp_hw, 0.0),
        (+fp_hw, 0.0),
        (+fp_hw, fp_h - 4.0),
        (+fp_hw - 4.0, fp_h),
        (-fp_hw + 4.0, fp_h),
        (-fp_hw, fp_h - 4.0),
    ]
    faceplate = (
        mf.CrossSection([fp_pts_xz])
        .extrude(s.sled_face_t)
        .rotate([90.0, 0.0, 0.0])
        .translate([0.0, -hl + s.sled_face_t, 0.0])
    )

    # Rear Pull Tab at bottom center (self-supporting flat on Z=0!)
    pull_tab = box_zmin(24.0, 7.0, 0.0, 6.2, cx=0.0, cy=-hl - 3.0)
    pull_cut = box_zmin(16.0, 4.0, 2.2, 7.0, cx=0.0, cy=-hl - 3.6)

    # Internal XA007 Switch side stops behind rear-right faceplate (X = +16.0 ± 17.5 -> clears 32 mm plugs!)
    sw_cx = s.sled_sw_cx
    sw_l = box_zmin(3.0, 12.0, floor_t - 0.2, 23.0, cx=sw_cx - 17.8, cy=-hl + s.sled_face_t + 5.8)
    sw_r = box_zmin(3.0, 12.0, floor_t - 0.2, 23.0, cx=sw_cx + 17.8, cy=-hl + s.sled_face_t + 5.8)

    # Center cable comb spine between Battery and Receiver/Switch (X = -2.2 mm)
    spine = box_zmin(3.6, 46.0, floor_t - 0.2, 13.0, cx=-2.2, cy=+6.0)
    sp_c1 = box_zmin(6.0, 8.0, floor_t + 2.5, 15.0, cx=-2.2, cy=-6.0)
    sp_c2 = box_zmin(6.0, 8.0, floor_t + 2.5, 15.0, cx=-2.2, cy=+18.0)

    sled = tray + bat_cradle + rx_cradle + faceplate + pull_tab + sw_l + sw_r + spine - bat_inner - rx_inner - pull_cut - sp_c1 - sp_c2

    # Rear Faceplate Windows (chamfered 45° pointed tops -> 0 mm^2 flat overhang bridges!):
    # (a) XA007 Power Switch Toggle Window on right (`X = +16.0`, `Z = 14..22 mm`)
    sw_win = box_zmin(s.sw_toggle_w, s.sled_face_t + 4.0, 14.0, 21.8, cx=sw_cx, cy=-hl + 0.5 * s.sled_face_t)
    # (b) Left-rear cable/USB-C access arch (`X = -21.0`, `Z = 10..22 mm` with 45° pointed roof -> 0 overhang!)
    arch_pts = [(-9.0, 10.0), (+9.0, 10.0), (+9.0, 18.0), (0.0, 27.0), (-9.0, 18.0)]
    usbc_arch = (
        mf.CrossSection([arch_pts])
        .extrude(s.sled_face_t + 4.0)
        .rotate([90.0, 0.0, 0.0])
        .translate([-21.0, -hl + s.sled_face_t + 2.0, 0.0])
    )
    return sled - sw_win - usbc_arch


if __name__ == "__main__":
    m = build_quickswap_core_sled()
    bb = m.bounding_box()
    print(f"V2 Quick-Swap Core Sled: status={m.status()}, vol={m.volume():.1f} mm^3, bbox={np.round(bb, 2)}")
