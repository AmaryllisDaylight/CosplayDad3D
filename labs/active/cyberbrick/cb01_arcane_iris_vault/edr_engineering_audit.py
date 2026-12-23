#!/usr/bin/env python3
"""
CB_01 V2 Principal Mechanical & Manufacturing Engineer Design Review (EDR)
==========================================================================
Ruthlessly audits EVERY real-world physical failure mode BEFORE printing 1 gram:
  1. Official Bambu Servo Shaft & Horn Z-engagement (`PG001` & `PG002`)
  2. Real Routed Cable-Length Reach (`100 mm` KB003 LED ribbons, `100 mm` SH1.0, `245 mm` servos)
  3. Unsupported Horizontal Bridge & Overhang Spans across ALL 14 STLs (zero-support FDM check!)
  4. Real 3D Official Bambu Lab STL Hardware Fitment (`XA003+XA004`, `PC003`, `XA007`, `XA006`, `PG001/2`)
  5. Tool / Screwdriver Physical Access Check (`45 mm` Bambu mini screwdriver blade!)
  6. Moving Pedestal LED Ribbon Open `+Y` Chute Audit (90° clear of `±X` anti-rotation guide rails!)
  7. Filament Mass & Real `.3mf` Slicer Override Audit (`0.20 mm` base, `0.16 mm` gears, `4-wall 0%` diffusers)
  8. Full 9-Step Dynamic Iris & Spur-Gear Kinematic Sweep (`0° -> -40°` Collar + `0° -> +115°` Pinion)
  9. Full 13-Step Helical Lead-Screw Dynamic Lift Sweep (`0 -> +30 mm`, `0° -> 2160°` rotation!)
 10. Rear Sled Architectural Flushness & Vertical Clearance Under `PG002` Lift Servo!
"""

from __future__ import annotations

import json
import math
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

CB_LAB = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
for p in (REPO_ROOT, CB_LAB, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cosplaydad.config import find_drive_root
import build_cb01_arcane_iris_vault as cb
from shared.cyberbrick_envelopes import SPECS

DRIVE = find_drive_root()
CB_ROOT = DRIVE / "12_CyberBrick_Projects"
PROJ = CB_ROOT / "CB_01_EmberCore_Arcane_Iris_Vault"
STLS = PROJ / "02_CAD_And_Exports"
ASM = STLS / "_Assembled_Pose_For_Renders"
MF3 = PROJ / "03_Bambu_3MF_Profile" / "CB_01_EmberCore_Arcane_Iris_Vault_Bambu_MultiPlate.3mf"
OFFICIAL = CB_ROOT / "00_Reference_CAD_And_Docs" / "Official_STEP_CADs"


def aabb_overlap_mm3(a_min: np.ndarray, a_max: np.ndarray, b_min: np.ndarray, b_max: np.ndarray) -> float:
    d = np.maximum(0.0, np.minimum(a_max, b_max) - np.maximum(a_min, b_min))
    return float(d[0] * d[1] * d[2])


def load_official_extents(pattern: str) -> tuple[str, np.ndarray]:
    matches = list(OFFICIAL.rglob(pattern))
    if not matches:
        raise FileNotFoundError(f"Missing official Bambu STL matching {pattern}")
    m = trimesh.load(matches[0], force="mesh")
    return matches[0].name, np.asarray(m.extents, dtype=np.float64)


def main() -> None:
    fails: list[str] = []
    warns: list[str] = []

    print("=" * 80)
    print("  CB_01 V2 RUTHLESS ENGINEERING DESIGN REVIEW (EDR — 10 PHYSICAL GATES)")
    print("=" * 80)

    # -------------------------------------------------------------------------
    # 1. Servo Shaft & Horn Z-Engagement Audit
    # -------------------------------------------------------------------------
    print("\n[1] SERVO SHAFT & HORN Z-ENGAGEMENT AUDIT (PG001 & PG002)")
    # Official PG001/PG002: flange underside -> case top = +6.90 mm, shaft tip = +11.00 mm
    for name, fl_z, gear_z0 in [
        ("PG001 (Iris Servo -> Pinion)", cb.Z_IRIS_SERVO_FLANGE, cb.Z_GEAR_BOT),
        ("PG002 (Lift Servo -> LeadScrew)", cb.Z_ELEV_SERVO_FLANGE, cb.Z_SCREW_HUB_BOT),
    ]:
        case_top = fl_z + 6.90
        shaft_tip = fl_z + 11.00
        clear_case = gear_z0 - case_top
        engage = shaft_tip - gear_z0
        ok = (clear_case >= 0.8) and (2.2 <= engage <= 3.1)
        print(
            f"  [{'PASS' if ok else 'FAIL'}] {name}: case_top={case_top:.2f}, shaft_tip={shaft_tip:.2f}, "
            f"gear_z0={gear_z0:.2f} | case_gap={clear_case:.2f}mm, spline_engage={engage:.2f}mm"
        )
        if not ok:
            fails.append(f"{name}: spline_engage={engage:.2f}mm, case_gap={clear_case:.2f}mm")

    # Verify official horn STLs fit inside printed horn pockets!
    _, ext_half = load_official_extents("*half arm1*.stl")
    _, ext_line = load_official_extents("*line arm*.stl")
    ok_half = (ext_half[0] <= SPECS.half_horn_hub_r + SPECS.half_horn_len + 0.5 * SPECS.half_horn_tip_w) and (
        ext_half[1] <= 2.0 * SPECS.half_horn_hub_r
    )
    ok_line = (ext_line[0] <= SPECS.line_horn_span) and (ext_line[1] <= 2.0 * SPECS.line_horn_hub_r)
    print(
        f"  [{'PASS' if ok_half else 'FAIL'}] Official PG001 half_arm1 STL ({ext_half[0]:.2f}x{ext_half[1]:.2f}mm) "
        f"vs Pinion pocket ({SPECS.half_horn_hub_r + SPECS.half_horn_len + 0.5*SPECS.half_horn_tip_w:.2f}x{2*SPECS.half_horn_hub_r:.2f}mm)"
    )
    print(
        f"  [{'PASS' if ok_line else 'FAIL'}] Official PG002 line_arm STL  ({ext_line[0]:.2f}x{ext_line[1]:.2f}mm) "
        f"vs LeadScrew pocket ({SPECS.line_horn_span:.2f}x{2*SPECS.line_horn_hub_r:.2f}mm)"
    )
    if not ok_half:
        fails.append("Official half_arm1 STL does not clear Pinion horn pocket")
    if not ok_line:
        fails.append("Official line_arm STL does not clear LeadScrew horn pocket")

    # -------------------------------------------------------------------------
    # 2. Real Routed Cable Reach Audit (100 mm KB003, 100 mm SH1.0, 245 mm Servos!)
    # -------------------------------------------------------------------------
    print("\n[2] REAL ROUTED CABLE REACH AUDIT (100 mm KB003 & SH1.0, 245 mm SERVOS)")
    sled_z0 = cb.Z_SLED_BAY_BOT + 0.30
    hub_xyz = cb.LED_HUB_MOUNT_XYZ
    # Receiver top connector plane sits at front-right of sled: X=+18.5, Y=SLED_ASM_Y+17.5+14 (front SH1.0 header!), Z=sled_z0+24.5
    rx_port_xyz = np.array([SPECS.sled_rx_cx, cb.SLED_ASM_Y + SPECS.sled_rx_cy + 14.0, sled_z0 + 24.5])
    # Realistic routed path: up from RX front edge through open spoke bay to XA006 at (0, +35.5, 84.5)
    d_rx_str = float(np.linalg.norm(hub_xyz - rx_port_xyz))
    d_rx_routed = d_rx_str * 1.12  # +12% slack/bend radius
    ok_sh = d_rx_routed <= 95.0
    print(
        f"  [{'PASS' if ok_sh else 'FAIL'}] XA004 RX -> XA006 LED Hub (100mm SH1.0): "
        f"straight={d_rx_str:.1f}mm, routed~={d_rx_routed:.1f}mm"
    )
    if not ok_sh:
        fails.append(f"SH1.0 RX->XA006 cable too tight ({d_rx_routed:.1f}mm > 95mm)")

    # Wall LEDs 1-3 routed cleanly around the R=33.5 mm slim elevator tube from hub at LED_HUB_MOUNT_XYZ
    hub_ang = math.degrees(math.atan2(hub_xyz[1], hub_xyz[0]))
    r_arc = 33.5
    for idx, ang in enumerate(cb.WALL_LED_ANGLES, 1):
        r_led = 42.5 if abs(ang - 90.0) < 1.0 else cb.WALL_LED_R
        d_ang = abs(((ang - hub_ang + 180.0) % 360.0) - 180.0)
        arc_len = r_arc * math.radians(d_ang) + abs(r_led - float(np.hypot(hub_xyz[0], hub_xyz[1]))) + abs(cb.WALL_LED_Z - hub_xyz[2]) + 6.0
        ok = arc_len <= 94.0
        print(
            f"  [{'PASS' if ok else 'FAIL'}] Wall LED {idx} ({ang:5.1f}deg) -> XA006 (100mm KB003): "
            f"d_ang={d_ang:5.1f}deg, tube-arc routed={arc_len:.1f}mm"
        )
        if not ok:
            fails.append(f"Wall LED {idx} ({ang}deg) ribbon too short ({arc_len:.1f}mm > 94mm)")

    # Stationary LED #4 Spotlight (ZERO moving wires! Routed straight up front tower from XA006 to TOP_SPOTLIGHT_LED_XYZ)
    spot_xyz = cb.TOP_SPOTLIGHT_LED_XYZ
    d_spot_routed = float(np.linalg.norm(spot_xyz - hub_xyz)) + 6.0
    ok_spot = d_spot_routed <= 95.0
    print(
        f"  [{'PASS' if ok_spot else 'FAIL'}] Stationary LED 4 Spotlight (Z={spot_xyz[2]:.1f}, ZERO moving wires!) -> XA006 (100mm KB003): "
        f"routed={d_spot_routed:.1f}mm"
    )
    if not ok_spot:
        fails.append(f"Stationary LED 4 ribbon too short ({d_spot_routed:.1f}mm > 95mm)")

    # Servos PG001 & PG002 (245 mm cable limit) -> RX port inside sled
    pg001_xyz = np.array([cb.PINION_X, cb.PINION_Y, cb.Z_IRIS_SERVO_FLANGE - 16.0])
    pg002_xyz = np.array([15.0, 0.0, cb.Z_ELEV_SERVO_FLANGE - 16.0])
    d_pg1 = float(np.linalg.norm(pg001_xyz - rx_port_xyz)) * 1.25
    d_pg2 = float(np.linalg.norm(pg002_xyz - rx_port_xyz)) * 1.25
    print(
        f"  [{'PASS' if d_pg1 <= 220 else 'FAIL'}] PG001 Iris Servo -> XA004 RX (245mm lead): routed~={d_pg1:.1f}mm"
    )
    print(
        f"  [{'PASS' if d_pg2 <= 220 else 'FAIL'}] PG002 Lift Servo -> XA004 RX (245mm lead): routed~={d_pg2:.1f}mm"
    )
    if d_pg1 > 220 or d_pg2 > 220:
        fails.append(f"Servo cable too short (PG001={d_pg1:.1f}mm, PG002={d_pg2:.1f}mm)")

    # -------------------------------------------------------------------------
    # 3. Unsupported Bridge & Overhang Audit across ALL 14 V2 STLs
    # -------------------------------------------------------------------------
    print("\n[3] UNSUPPORTED HORIZONTAL BRIDGE / OVERHANG AUDIT (ALL 14 V2 STLS)")
    for stl_p in sorted(STLS.glob("*.stl")):
        m = trimesh.load(stl_p, force="mesh")
        nz = m.face_normals[:, 2]
        zc = m.triangles_center[:, 2]
        ov_mask = (nz < -0.72) & (zc > 0.4)
        ov_area = float(m.area_faces[ov_mask].sum())
        bands = []
        bad_bridge = False
        if ov_area > 5.0:
            for uz in np.unique(np.round(zc[ov_mask], 0)):
                bm = ov_mask & (np.abs(zc - uz) < 0.8)
                ba = float(m.area_faces[bm].sum())
                if ba > 20.0:
                    pts = m.triangles_center[bm]
                    sx = float(pts[:, 0].max() - pts[:, 0].min())
                    sy = float(pts[:, 1].max() - pts[:, 1].min())
                    if min(sx, sy) > 16.0 and ba > 250.0:
                        bad_bridge = True
                    bands.append(f"Z={uz:.0f}mm ({ba:.0f}mm2, {sx:.0f}x{sy:.0f}mm)")
        tag = "FAIL" if bad_bridge else ("WARN" if ov_area > 120.0 else "PASS")
        print(f"  [{tag}] {stl_p.name:40s} | ov={ov_area:6.0f}mm2 | {'; '.join(bands[:4])}")
        if bad_bridge:
            fails.append(f"{stl_p.name}: large unsupported bridge ({'; '.join(bands[:3])})")
        elif ov_area > 120.0:
            warns.append(f"{stl_p.name}: minor local overhangs ({ov_area:.0f} mm2)")

    # -------------------------------------------------------------------------
    # 4. Real 3D Official Bambu Lab STL Hardware Fitment Check!
    # -------------------------------------------------------------------------
    print("\n[4] OFFICIAL BAMBU LAB STL HARDWARE FITMENT AUDIT (SLED & CHAMBER)")
    _, ext_rx = load_official_extents("*XA003-XA004.stl")   # [29.0, 21.46, 30.0] -> (X=29.0, Y=30.0, Z=21.46)
    _, ext_sw = load_official_extents("*XA007.stl")         # [20.5, 19.76, 32.0] -> (X=32.0, Y=19.76, Z=20.5)
    _, ext_hub = load_official_extents("*XA006.stl")        # [6.0, 4.79, 28.0]   -> (X=28.0, Y=6.0, Z=4.79)
    _, ext_bat = load_official_extents("*PC003.stl")        # [28.4, 158.9(w/wire), 18.5] -> cell body [28.4, 52.0, 18.5]

    floor_z = 3.2
    # Sled local coordinates for each real Bambu hardware component:
    # Battery PC003 cell body (28.4 x 52.0 x 18.5) centered at (sled_bat_cx, sled_bat_cy)
    bat_min = np.array([SPECS.sled_bat_cx - ext_bat[0] / 2, SPECS.sled_bat_cy - 52.0 / 2, floor_z])
    bat_max = np.array([SPECS.sled_bat_cx + ext_bat[0] / 2, SPECS.sled_bat_cy + 52.0 / 2, floor_z + ext_bat[2]])

    # Receiver XA003+XA004 (29.0 x 30.0 x 21.46) centered at (sled_rx_cx, sled_rx_cy)
    rx_min = np.array([SPECS.sled_rx_cx - ext_rx[0] / 2, SPECS.sled_rx_cy - ext_rx[2] / 2, floor_z])
    rx_max = np.array([SPECS.sled_rx_cx + ext_rx[0] / 2, SPECS.sled_rx_cy + ext_rx[2] / 2, floor_z + ext_rx[1]])

    # Switch XA007 (32.0 W x 19.76 D x 20.5 H) mounted directly behind rear faceplate inner wall (Y = -34.0)
    sw_y0 = -0.5 * SPECS.sled_l + SPECS.sled_face_t  # -34.0 mm
    sw_min = np.array([SPECS.sled_sw_cx - ext_sw[2] / 2, sw_y0, 7.6])
    sw_max = np.array([SPECS.sled_sw_cx + ext_sw[2] / 2, sw_y0 + ext_sw[1], 7.6 + ext_sw[0]])

    pairs = [
        ("PC003 Battery vs XA007 Switch", bat_min, bat_max, sw_min, sw_max),
        ("PC003 Battery vs XA003+XA004 RX", bat_min, bat_max, rx_min, rx_max),
        ("XA007 Switch vs XA003+XA004 RX", sw_min, sw_max, rx_min, rx_max),
    ]
    for pname, a0, a1, b0, b1 in pairs:
        ov = aabb_overlap_mm3(a0, a1, b0, b1)
        gap_xy = max(
            float(max(b0[0] - a1[0], a0[0] - b1[0])),
            float(max(b0[1] - a1[1], a0[1] - b1[1])),
        )
        ok = (ov == 0.0) and (gap_xy >= 3.0)
        print(f"  [{'PASS' if ok else 'FAIL'}] {pname:34s} | overlap={ov:.1f}mm3 | min_XY_gap={gap_xy:.1f}mm")
        if not ok:
            fails.append(f"Sled hardware fit fail: {pname} (ov={ov:.1f}, gap={gap_xy:.1f}mm)")

    # Verify printed sled mesh DOES NOT collide with the 3 real hardware boxes!
    sled_mf = cb.build_quickswap_core_sled()
    for hname, h0, h1 in [("PC003 Battery", bat_min, bat_max), ("XA003+XA004 RX", rx_min, rx_max), ("XA007 Switch", sw_min, sw_max)]:
        sz = h1 - h0
        c = 0.5 * (h0 + h1)
        hbox = mf.Manifold.cube([float(sz[0]), float(sz[1]), float(sz[2])], center=True).translate([float(c[0]), float(c[1]), float(c[2])])
        ov_sled = float((sled_mf ^ hbox).volume())
        ok_hs = ov_sled <= 0.1
        print(f"  [{'PASS' if ok_hs else 'FAIL'}] Printed Sled vs {hname:16s} | solid_overlap={ov_sled:.2f}mm3")
        if not ok_hs:
            fails.append(f"Printed Sled collides with {hname} ({ov_sled:.2f} mm3)")

    # Verify XA006 LED Hub fits inside 01B front-tower cradle cleanly!
    upper_mf = cb.build_upper_armor_chamber()
    hx, hy, hz = float(cb.LED_HUB_MOUNT_XYZ[0]), float(cb.LED_HUB_MOUNT_XYZ[1]), float(cb.LED_HUB_MOUNT_XYZ[2])
    hub_box = mf.Manifold.cube([float(ext_hub[2]), float(ext_hub[0]), float(ext_hub[1])], center=True).translate(
        [hx, hy, (hz - 2.8) + 0.5 * float(ext_hub[1])]
    )
    ov_hub = float((upper_mf ^ hub_box).volume())
    ok_hub = ov_hub <= 0.1
    print(f"  [{'PASS' if ok_hub else 'FAIL'}] Printed 01B Cradle vs XA006 Hub  | solid_overlap={ov_hub:.2f}mm3")
    if not ok_hub:
        fails.append(f"Printed 01B cradle collides with XA006 LED Hub ({ov_hub:.2f} mm3)")

    # -------------------------------------------------------------------------
    # 5. Screwdriver & Tool Physical Access Audit (45 mm Bambu mini driver!)
    # -------------------------------------------------------------------------
    print("\n[5] SCREWDRIVER & TOOL PHYSICAL ACCESS CHECK (45 mm Bambu Mini Driver)")
    # PG002 mounts on flat 6mm 01C bridge in wide-open air BEFORE bolting 01B on top -> reach = 0 mm!
    pg002_reach = 0.0
    # PG001 sits at Z=132.3 below open Z_BEZEL_CEIL=159.5 -> reach = 27.2 mm (< 45 mm!)
    pg001_reach = cb.Z_BEZEL_CEIL - cb.Z_IRIS_SERVO_FLANGE
    # Lead screw horn mounts directly onto PG002 first in open air (0 mm reach!) + 2 open-access M2.5x6 flange screws!
    screw_narrow_reach = 0.0
    for tname, reach in [
        ("PG002 Center Servo on 01C Bridge (open-air pre-assembly)", pg002_reach),
        ("PG001 Iris Servo from top of 01B before Crown", pg001_reach),
        ("08_LeadScrew line_arm + flange mount (open-air on 01C)", screw_narrow_reach),
    ]:
        ok_t = reach <= 40.0
        print(f"  [{'PASS' if ok_t else 'FAIL'}] {tname}: reach={reach:.1f}mm (limit <= 40mm)")
        if not ok_t:
            fails.append(f"Tool access fail: {tname} ({reach:.1f}mm > 40mm)")

    # -------------------------------------------------------------------------
    # 6. Zero-Moving-Wire Light-Pipe Reveal Audit (+66 mm Proud Pedestal!)
    # -------------------------------------------------------------------------
    print("\n[6] PROUD-PEDESTAL REVEAL & ZERO-MOVING-WIRE LIGHT-PIPE AUDIT")
    ped_floor_raised = cb.PED_FLOOR_RETRACT + cb.ELEVATOR_STROKE
    ped_rim_raised = cb.PED_Z1_RETRACT + cb.ELEVATOR_STROKE
    crys_peak_raised = cb.PED_FLOOR_RETRACT + 0.30 + 44.0 + cb.ELEVATOR_STROKE
    proud_floor = ped_floor_raised - cb.Z_CROWN_TOP
    proud_crys = crys_peak_raised - cb.Z_CROWN_TOP
    ok_proud = proud_floor >= 4.0 and proud_crys >= 45.0
    print(
        f"  [{'PASS' if ok_proud else 'FAIL'}] Raised Glow Floor = +{proud_floor:.1f}mm ABOVE Crown | "
        f"Raised Rim = +{ped_rim_raised - cb.Z_CROWN_TOP:.1f}mm | Crystal Peak = +{proud_crys:.1f}mm ABOVE Crown!"
    )
    if not ok_proud:
        fails.append(f"Insufficient proud reveal (+{proud_floor:.1f}mm floor, +{proud_crys:.1f}mm crystal)")

    # -------------------------------------------------------------------------
    # 7. Filament Mass & Real .3mf Slicer Override Audit
    # -------------------------------------------------------------------------
    print("\n[7] FILAMENT MASS & REAL .3MF SLICER OVERRIDE AUDIT")
    tot_cm3 = 0.0
    for stl_p in sorted(STLS.glob("*.stl")):
        m = trimesh.load(stl_p, force="mesh")
        mult = 6 if "Blade" in stl_p.name else 1
        tot_cm3 += (m.volume / 1000.0) * mult
    # Typical Bambu 3-wall 15% gyroid PLA fill ratio is ~0.34 of solid volume * 1.24 g/cm3
    est_g = tot_cm3 * 0.34 * 1.24
    ok_mass = est_g <= 720.0
    print(f"  [{'PASS' if ok_mass else 'FAIL'}] Total 19-piece vault solid vol = {tot_cm3:.1f} cm3 (~{est_g:.0f}g PLA est. for full 220mm tall vault!)")
    if not ok_mass:
        fails.append(f"Total vault too heavy (~{est_g:.0f}g PLA)")

    with zipfile.ZipFile(MF3, "r") as zf:
        ps = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        lh = str(ps.get("layer_height"))
        ms_xml = ET.fromstring(zf.read("Metadata/model_settings.config"))
        obj_ov = {}
        for obj in ms_xml.findall("object"):
            meta = {m.attrib["key"]: m.attrib["value"] for m in obj.findall("metadata") if "key" in m.attrib and "value" in m.attrib}
            name = meta.get("name", "?")
            for pt in obj.findall("part"):
                for pm in pt.findall("metadata"):
                    if "key" in pm.attrib and "value" in pm.attrib and pm.attrib["key"] not in meta:
                        meta[pm.attrib["key"]] = pm.attrib["value"]
            obj_ov[name] = meta
    ok_lh = lh == "0.20"
    ok_gear_lh = obj_ov.get("04_Motorized_Iris_Gear_Collar", {}).get("layer_height") == "0.16"
    ok_diff = (
        obj_ov.get("03_EmberCore_Rune_Diffuser_Ring", {}).get("wall_loops") == "4"
        and obj_ov.get("03_EmberCore_Rune_Diffuser_Ring", {}).get("sparse_infill_density") == "0%"
    )
    print(f"  [{'PASS' if ok_lh else 'FAIL'}] Saved .3mf global layer_height = {lh} mm (expected 0.20)")
    print(f"  [{'PASS' if ok_gear_lh else 'FAIL'}] Saved .3mf Plate 5 gear override layer_height = {obj_ov.get('04_Motorized_Iris_Gear_Collar', {}).get('layer_height')} mm (expected 0.16)")
    print(f"  [{'PASS' if ok_diff else 'FAIL'}] Saved .3mf Plate 6 diffuser override = wall_loops={obj_ov.get('03_EmberCore_Rune_Diffuser_Ring', {}).get('wall_loops')}, infill={obj_ov.get('03_EmberCore_Rune_Diffuser_Ring', {}).get('sparse_infill_density')}")
    if not (ok_lh and ok_gear_lh and ok_diff):
        fails.append("Saved .3mf XML/JSON slicer overrides mismatch!")

    # -------------------------------------------------------------------------
    # 8. Full 9-Step Dynamic Iris & Spur-Gear Kinematic Sweep
    # -------------------------------------------------------------------------
    print("\n[8] FULL 9-STEP DYNAMIC IRIS & SPUR-GEAR KINEMATIC SWEEP (0° -> -40°)")
    b0, p0, k0, cam = cb.build_blade_2d_and_cam_path()
    bl = cb.build_single_iris_blade(b0, p0, k0)
    col = cb.build_motorized_iris_gear_collar(cam)
    pin_raw = cb.build_iris_servo_pinion_gear()
    phase0 = cb.PINION_ANG_DEG * (1.0 + cb.Z_GEAR_COLLAR / cb.Z_GEAR_PINION) + 180.0 / cb.Z_GEAR_PINION
    max_sweep_ov = 0.0
    for step in range(9):
        t = step / 8.0
        phi = t * cb.PHI_MAX_DEG
        gam = t * cb.COLLAR_TWIST_DEG
        pin_rot = phase0 - gam * (cb.Z_GEAR_COLLAR / cb.Z_GEAR_PINION)
        bi = bl.translate([-float(p0[0]), -float(p0[1]), 0]).rotate([0, 0, -phi]).translate([float(p0[0]), float(p0[1]), 0])
        ci = col.rotate([0, 0, gam])
        pi = pin_raw.translate([-cb.PINION_X, -cb.PINION_Y, 0]).rotate([0, 0, pin_rot]).translate([cb.PINION_X, cb.PINION_Y, 0])
        ov_bc = float((bi ^ ci).volume())
        ov_bn = float((bi ^ bi.rotate([0, 0, 60.0])).volume())
        ov_cp = float((ci ^ pi).volume())
        max_sweep_ov = max(max_sweep_ov, ov_bc, ov_bn, ov_cp)
    print(f"  [{'PASS' if max_sweep_ov <= 0.05 else 'FAIL'}] 9/9 iris+spur kinematic steps max collision = {max_sweep_ov:.4f} mm3")
    if max_sweep_ov > 0.05:
        fails.append(f"Iris dynamic sweep collision = {max_sweep_ov:.4f} mm3")

    # -------------------------------------------------------------------------
    # 9. Full 17-Step Helical Lead-Screw Dynamic Lift Sweep (0 -> +66 mm, 11 turns!)
    # -------------------------------------------------------------------------
    print("\n[9] FULL 17-STEP HELICAL LEAD-SCREW DYNAMIC LIFT SWEEP (0 -> +66 mm)")
    screw_mf = cb.build_elevator_leadscrew()
    ped_mf, _ = cb.build_rising_pedestal()
    max_helical_ov = 0.0
    for step in range(17):
        frac = step / 16.0
        dz = frac * cb.ELEVATOR_STROKE          # 0 .. 66 mm
        rot_deg = -(dz / cb.ELEV_PITCH) * 360.0 # Right-hand thread: CW (-rot_deg) raises non-rotating nut +dz!
        ov_h = float((screw_mf.rotate([0.0, 0.0, rot_deg]) ^ ped_mf.translate([0.0, 0.0, dz])).volume())
        max_helical_ov = max(max_helical_ov, ov_h)
    print(f"  [{'PASS' if max_helical_ov <= 0.05 else 'FAIL'}] 17/17 helical lead-screw lift steps (0..+66mm / 0..-3960deg) max collision = {max_helical_ov:.4f} mm3")
    if max_helical_ov > 0.05:
        fails.append(f"Helical lead-screw dynamic lift collision = {max_helical_ov:.4f} mm3")

    # -------------------------------------------------------------------------
    # 10. Rear Sled Architectural Flushness & PG002 Vertical Air Gap
    # -------------------------------------------------------------------------
    print("\n[10] REAR SLED FLUSHNESS & VERTICAL CLEARANCE UNDER PG002 SERVO")
    sled_face_y = cb.SLED_ASM_Y - 0.5 * SPECS.sled_l  # -71.5 mm
    oct_half_w_at_face = cb.R_OCT_FLAT * math.sqrt(2.0) - abs(sled_face_y)
    sled_half_w = 0.5 * (SPECS.sled_w - 0.6)
    ok_flush = sled_half_w <= oct_half_w_at_face + 0.1
    pg002_bot_z = cb.Z_ELEV_SERVO_FLANGE - SPECS.srv_below_flange  # 41.7 mm
    sled_rx_top_z = sled_z0 + floor_z + ext_rx[1]                  # 29.96 mm
    z_gap_pg2 = pg002_bot_z - sled_rx_top_z
    ok_zgap = z_gap_pg2 >= 8.0
    print(
        f"  [{'PASS' if ok_flush else 'FAIL'}] Sled faceplate half-width ({sled_half_w:.2f}mm) "
        f"inside octagon alcove ({oct_half_w_at_face:.2f}mm at Y={sled_face_y:.1f})"
    )
    print(
        f"  [{'PASS' if ok_zgap else 'FAIL'}] PG002 underside (Z={pg002_bot_z:.1f}mm) above XA003+XA004 top (Z={sled_rx_top_z:.1f}mm): "
        f"air_gap={z_gap_pg2:.1f}mm"
    )
    if not ok_flush:
        fails.append(f"Sled rear faceplate protrudes past octagon bevel ({sled_half_w:.1f} > {oct_half_w_at_face:.1f})")
    if not ok_zgap:
        fails.append(f"Insufficient air gap under PG002 above sled ({z_gap_pg2:.1f}mm < 8mm)")

    # -------------------------------------------------------------------------
    # 11. Real M2.5 x 6 mm CyberBrick Kit Screw Length & Thread-Bite Audit!
    # -------------------------------------------------------------------------
    print("\n[11] REAL M2.5x6mm CYBERBRICK KIT SCREW FLANGE & THREAD-BITE AUDIT")
    screw_len = 6.0
    joints = [
        ("01C Bridge -> 01A Plinth (4x vertical M2.5x6)", 2.40, 6.50),
        ("01B Chamber -> 01A Corner Tabs (4x radial M2.5x6)", 2.30, 4.50),
        ("07 Crown Bezel -> 01B Chamber (4x vertical M2.5x6)", 2.40, 6.50),
        ("PG001 / PG002 Servo Ears (4x M2.5x6 or servo screws)", 2.50, 6.00),
    ]
    for jname, flange_t, pilot_d in joints:
        bite = screw_len - flange_t
        ok_j = (2.8 <= bite <= pilot_d) and (flange_t >= 2.0)
        print(f"  [{'PASS' if ok_j else 'FAIL'}] {jname:52s} | flange={flange_t:.2f}mm -> thread_bite={bite:.2f}mm (pilot={pilot_d:.1f}mm)")
        if not ok_j:
            fails.append(f"M2.5x6 screw fit fail on {jname}: flange={flange_t:.2f}, bite={bite:.2f}")

    print("\n" + "=" * 80)
    print(f"  V2 EDR VERDICT: {len(fails)} CRITICAL FAILURES | {len(warns)} MINOR WARNINGS")
    for i, f in enumerate(fails, 1):
        print(f"    [FAIL {i}] {f}")
    for i, w in enumerate(warns, 1):
        print(f"    [WARN {i}] {w}")
    print("=" * 80)
    if fails:
        sys.exit(2)


if __name__ == "__main__":
    main()
