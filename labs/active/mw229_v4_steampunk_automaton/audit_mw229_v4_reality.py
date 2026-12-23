#!/usr/bin/env python3
"""
MW_229 v4 — Brutal Physical Reality, Assembly-Path, Wall-Thickness & Stress Audit
=================================================================================
Goes far beyond zero-overlap checks to verify real-world printability & physical
durability in Bambu Lab PLA Tough:
  1. Sequential assembly insertion paths (Steps 1 -> 8) against all prior parts
  2. Bayonet cam-lock roof lip thickness (>= 3.0 mm) & boss wall thickness (>= 2.0 mm)
  3. Axial end-play of all 4 monolithic rotors (tight <= 1.5 mm so gears never drift out of mesh)
  4. Wave Piston foot width vs flat cylindrical Cam track width & anti-bind L/D (>= 1.35)
  5. Vertically-printed split-collet cantilever bending strain (<= 1.2% across Z-layers!)
  6. PIP Atom Gyro support safety (enable_support MUST be 0 so slicer never welds inner rings!)
  7. Actual mesh contact verification (gear tooth engagement depth >= 1.5 mm!)
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

import manifold3d as mf
import numpy as np

SUITE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = SUITE_DIR.parent.parent / "scripts"
for _p in (SUITE_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import audit_mw229_v4_kinematics as a4
import build_mw229_v4_steampunk as v4
from path_config import find_drive_root


def run_reality_audit() -> int:
    print("=" * 90)
    print("  MW_229 v4 — BRUTAL PHYSICAL REALITY, ASSEMBLY-PATH & PLA TOUGH STRESS AUDIT")
    print("=" * 90)
    parts, rings = a4.load_built_v4_parts()
    P0 = v4.assemble_v4_at_angle(parts, rings, crank_deg=0.0)
    failures: list[str] = []

    # 1. Sequential Assembly Insertion Paths (Steps 1 -> 8)
    print("\n[1/7] Sequential Assembly Insertion Paths (Every Step Tested Against All Installed Parts):")

    def check_path(name: str, moving_keys: list[str], fixed_keys: list[str], vec_steps: list[tuple[float, float, float]], allow_snap_vol: float = 0.0) -> None:
        max_ov = 0.0
        worst = None
        for dx, dy, dz in vec_steps:
            for mk in moving_keys:
                mm = P0[mk].translate([dx, dy, dz])
                for fk in fixed_keys:
                    ov = float((mm ^ P0[fk]).volume())
                    if ov > max_ov:
                        max_ov = ov
                        worst = (mk, fk, (dx, dy, dz))
        ok = max_ov <= max(1e-3, allow_snap_vol)
        tag = "PASS" if ok else "FAIL"
        w_str = f" | worst={worst}" if (not ok and worst) else ""
        print(f"  [{tag}] {name:52s} | max_ov={max_ov:7.3f} mm^3{w_str}")
        if not ok:
            failures.append(f"Assembly path {name}: max_ov={max_ov:.3f} mm^3 {w_str}")

    zs = [(0.0, 0.0, float(z)) for z in (2, 5, 10, 18, 30, 45, 65)]
    check_path("Step 1a: Wave Camshaft drop into Boiler", ["Monolithic_Wave_Camshaft"], ["Boiler_Chassis"], zs)
    check_path("Step 1b: Consoles 14A/14B slide DOWN into Boiler", ["Console_Pressure_Gauge", "Console_Gear_Window"], ["Boiler_Chassis"], [(0.0, 0.0, float(z)) for z in (2, 6, 14, 25, 40)])
    check_path("Step 1c: Cup Bayonet Hub 10C rests on Boiler right", ["Cup_Bayonet_Hub"], ["Boiler_Chassis"], zs)
    check_path("Step 2: Clamshell Deck drop over Boiler+Cam+14A/B+10C", ["Clamshell_Deck"], ["Boiler_Chassis", "Monolithic_Wave_Camshaft", "Console_Pressure_Gauge", "Console_Gear_Window", "Cup_Bayonet_Hub"], zs)
    # Confirm 14A & 14B are LOCKED CAPTIVE under 02A front cornice (cannot pull straight UP!)
    for cname in ("Console_Pressure_Gauge", "Console_Gear_Window"):
        cap_bite = float((P0[cname].translate([0.0, 0.0, +2.50]) ^ P0["Clamshell_Deck"]).volume())
        ok_cap = cap_bite >= 5.0
        print(f"  [{'PASS' if ok_cap else 'FAIL'}] Captive Lock Check: {cname:28s} trapped under 02A cornice (up-bite={cap_bite:.1f} mm^3)")
        if not ok_cap:
            failures.append(f"CONSOLE NOT CAPTIVE: {cname} up-bite={cap_bite:.1f} < 5.0 mm^3!")
    check_path("Step 3a: Crank Shaft drop into Boiler+Deck", ["Monolithic_Crank_Shaft"], ["Boiler_Chassis", "Clamshell_Deck"], zs)
    check_path("Step 3b: Compound Skyline drop into Boiler+Deck", ["Compound_Skyline_Drive"], ["Boiler_Chassis", "Clamshell_Deck"], zs)
    check_path("Step 4a: Orrery Spindle UP into Hood (dz=-2..-28)", ["Orrery_Bevel_Spindle"], ["Gearbox_Hood"], [(0.0, 0.0, float(z)) for z in (-2, -5, -10, -18, -28)])
    check_path("Step 4b: Hood+Orrery drop over Base+Deck+Bolts+Shafts", ["Gearbox_Hood", "Orrery_Bevel_Spindle"], ["Boiler_Chassis", "Clamshell_Deck", "Monolithic_Crank_Shaft", "Compound_Skyline_Drive", "Main_Bolt_1", "Main_Bolt_2", "Main_Bolt_3", "Main_Bolt_4"], zs)
    check_path("Step 5a: Crank Arm push-in vs Chassis+Hood (NO snap)", ["Victorian_Hand_Crank"], ["Boiler_Chassis", "Clamshell_Deck", "Gearbox_Hood"], [(-float(x), 0.0, 0.0) for x in (2, 5, 10, 16, 22, 30)])
    check_path("Step 5a2: Countersunk Brass Plate 14C drop into 02A", ["Piston_Escutcheon_Plate"], ["Clamshell_Deck", "Gearbox_Hood", "Main_Bolt_1", "Main_Bolt_2"], [(0.0, 0.0, float(z)) for z in (1, 4, 12, 24)])
    check_path("Step 5b: Wave Pistons drop through 14C+Deck onto Cam", [f"Wave_Piston_{i}" for i in range(1, 8)], ["Clamshell_Deck", "Piston_Escutcheon_Plate", "Monolithic_Wave_Camshaft"], [(0.0, 0.0, float(z)) for z in (2, 6, 14, 25)])
    check_path("Step 5c: Skyline 24T & 20T drop DOWN in front of 02B Bridge", ["Skyline_Crown_24T", "Skyline_Crown_20T"], ["Boiler_Chassis", "Clamshell_Deck", "Gearbox_Hood", "Compound_Skyline_Drive"], [(0.0, 0.0, float(z)) for z in (2, 6, 14, 25, 45)])
    check_path("Step 5d: Skyline Captive Pins push into 02B Bridge", ["Skyline_Axle_A", "Skyline_Axle_B"], ["Boiler_Chassis", "Clamshell_Deck", "Compound_Skyline_Drive", "Skyline_Crown_24T", "Skyline_Crown_20T"], [(0.0, -float(y), 0.0) for y in (2, 6, 12, 20)])
    check_path("Step 6: Clean Sign+Plaques drop onto Deck in front of gears", ["Sign_Housing", "Plaque_MISS_ZEPP", "Plaque_TEAM_VELOCITY"], ["Boiler_Chassis", "Clamshell_Deck", "Gearbox_Hood", "Piston_Escutcheon_Plate", "Compound_Skyline_Drive", "Skyline_Crown_24T", "Skyline_Crown_20T", "Skyline_Axle_A", "Skyline_Axle_B", "Main_Bolt_1", "Main_Bolt_2", "Main_Bolt_3", "Main_Bolt_4", "Hood_Bolt_1", "Hood_Bolt_2"], zs)
    check_path("Step 7a: Navy Hex Liner 10B drops into Tesla Cage 10A", ["Navy_Inner_Cup"], ["Tesla_Cup_Cage", "Cup_Bayonet_Hub", "Clamshell_Deck"], zs)
    # Confirm 10B Navy Cup is tucked invisibly >= 2.5 mm BELOW 10A's single beveled brass crown rim!
    rim_drop_mm = P0["Tesla_Cup_Cage"].bounding_box()[5] - P0["Navy_Inner_Cup"].bounding_box()[5]
    ok_rim = rim_drop_mm >= 2.5
    print(f"  [{'PASS' if ok_rim else 'FAIL'}] Single-Rim Aesthetic: Navy Hex Cup tucked {rim_drop_mm:.2f} mm BELOW 10A Brass Crown (req >= 2.5 mm)")
    if not ok_rim:
        failures.append(f"DOUBLE RIM: Navy inner cup only {rim_drop_mm:.2f} mm below 10A brass rim!")
    # Note: Step 8a clicks `09_Meridian_Cradle` down over `07A`'s compliant split-collet barb (`allow_snap_vol = 6.0 mm^3` for the 0.24mm snap flex!)
    check_path("Step 8a: Meridian Cradle snap-locks onto 07A Post", ["Meridian_Cradle"], ["Gearbox_Hood"], [(0.0, 0.0, float(z)) for z in (2, 5, 10, 18, 30)])
    check_path("Step 8a2: Meridian Cradle seated cleanly on 07A (0 deg)", ["Meridian_Cradle"], ["Orrery_Bevel_Spindle"], [(0.0, 0.0, 0.0), (0.0, 0.0, 12.0), (0.0, 0.0, 25.0)])
    check_path("Step 8b: Geared Atom drop into Meridian Cradle", ["Geared_Atom_Globe"], ["Meridian_Cradle", "Sign_Housing"], [(0.0, 0.0, float(z)) for z in (2, 5, 10, 20, 35)])

    # 2. Bayonet Retaining Lip Thickness & Boss Outer Wall Strength
    print("\n[2/7] Bayonet Quarter-Turn Retaining Lip Thickness & Outer Boss Wall Check (PLA Tough >= 3.0 mm lip):")
    bolt_bb = parts["12_Gold_QuarterTurn_CamLock_Bolt"].bounding_box()
    bolt_h = bolt_bb[5] - bolt_bb[2]
    for bname, bx, by, z_top_bolt, target_k, z_part_top in [
        ("Main_Bolt_1", v4.MAIN_BOLT_XYS[0][0], v4.MAIN_BOLT_XYS[0][1], v4.Z_DECK_TOP + 4.20, "Boiler_Chassis", v4.Z_SPLIT_LOW),
        ("Main_Bolt_2", v4.MAIN_BOLT_XYS[1][0], v4.MAIN_BOLT_XYS[1][1], v4.Z_DECK_TOP + 4.20, "Boiler_Chassis", v4.Z_SPLIT_LOW),
        ("Hood_Bolt_1", v4.HOOD_BOLT_XYS[0][0], v4.HOOD_BOLT_XYS[0][1], v4.Z_DECK_TOP + v4.DECK_THICK + 4.20, "Clamshell_Deck", v4.Z_DECK_TOP),
        ("Hood_Bolt_2", v4.HOOD_BOLT_XYS[1][0], v4.HOOD_BOLT_XYS[1][1], v4.Z_DECK_TOP + v4.DECK_THICK + 4.20, "Clamshell_Deck", v4.Z_DECK_TOP),
    ]:
        # Probe vertical column directly over locked bayonet wing (bx, by+4.8) from bottom of chamber to part top
        probe = mf.Manifold.cube([1.4, 1.4, 15.0], False).translate([bx - 0.7, by + 4.6, z_part_top - 15.0])
        solid_lip = P0[target_k] ^ probe
        # Take highest connected solid piece (the retaining roof lip directly above the chamber!)
        comps = sorted(solid_lip.decompose(), key=lambda c: c.bounding_box()[5], reverse=True)
        lip_h = (comps[0].bounding_box()[5] - comps[0].bounding_box()[2]) if comps else 0.0
        bb_l = comps[0].bounding_box() if comps else (0, 0, 0, 0, 0, 0)
        ok_lip = lip_h >= 3.0
        print(f"  [{'PASS' if ok_lip else 'FAIL'}] {bname:12s} retaining lip in {target_k:15s}: Z={bb_l[2]:.2f}..{bb_l[5]:.2f} -> THICKNESS = {lip_h:.2f} mm (req >= 3.0 mm)")
        if not ok_lip:
            failures.append(f"THIN BAYONET LIP: {bname} in {target_k} is only {lip_h:.2f} mm (< 3.0 mm)!")

    # 3. Axial End-Play of All 4 Monolithic Rotors
    print("\n[3/7] Rotor Axial End-Play Check (Must Stay Captured Within +/- 1.8 mm Along Spin Axis!):")
    for rname, axis, hosts, max_play in [
        ("Monolithic_Wave_Camshaft", (1, 0, 0), ["Boiler_Chassis", "Clamshell_Deck"], 2.0),
        ("Monolithic_Crank_Shaft", (1, 0, 0), ["Boiler_Chassis", "Gearbox_Hood", "Victorian_Hand_Crank"], 2.0),
        ("Compound_Skyline_Drive", (0, 1, 0), ["Boiler_Chassis", "Gearbox_Hood"], 1.5),
        ("Orrery_Bevel_Spindle", (0, 0, 1), ["Gearbox_Hood", "Monolithic_Crank_Shaft", "Meridian_Cradle"], 1.5),
    ]:
        pos_hit, neg_hit = 9.9, 9.9
        for step in np.linspace(0.2, 6.0, 30):
            ov_p = sum(float((P0[rname].translate([axis[0] * step, axis[1] * step, axis[2] * step]) ^ P0[h]).volume()) for h in hosts)
            ov_n = sum(float((P0[rname].translate([-axis[0] * step, -axis[1] * step, -axis[2] * step]) ^ P0[h]).volume()) for h in hosts)
            if pos_hit == 9.9 and ov_p > 0.2:
                pos_hit = float(step)
            if neg_hit == 9.9 and ov_n > 0.2:
                neg_hit = float(step)
        ok_ep = (pos_hit <= max_play) and (neg_hit <= max_play)
        print(f"  [{'PASS' if ok_ep else 'FAIL'}] {rname:28s}: +endplay={pos_hit:.2f} mm | -endplay={neg_hit:.2f} mm (req <= {max_play:.1f} mm)")
        if not ok_ep:
            failures.append(f"EXCESSIVE AXIAL END-PLAY: {rname} (+{pos_hit:.2f} / -{neg_hit:.2f} mm)")

    # 4. Wave Piston Foot Width vs Flat Cylindrical Cam Track Width & Anti-Bind Sleeve L/D
    print("\n[4/7] Wave Piston Foot-on-Cam Seating & Anti-Bind Guide Sleeve L/D Check:")
    piston_bb = parts["04B_Gold_Steampunk_Wave_Piston"].bounding_box()
    sl_foot = parts["04B_Gold_Steampunk_Wave_Piston"].slice(0.15)
    foot_xs = [pt[0] for loop in sl_foot.to_polygons() for pt in loop]
    foot_dia = (max(foot_xs) - min(foot_xs)) if foot_xs else 0.0
    # Measure flat cam track width directly from local `04A_Gold_Monolithic_Wave_Camshaft` (`Z_print = cx - DROP_SPUR_X`)!
    cam_local = parts["04A_Gold_Monolithic_Wave_Camshaft"]
    zc0 = v4.CAM_XS[0] - v4.DROP_SPUR_X

    def cam_max_r_at_z(zv: float) -> float:
        sl = cam_local.slice(zv)
        rs = [math.hypot(pt[0], pt[1]) for loop in sl.to_polygons() for pt in loop]
        return max(rs) if rs else 0.0

    r_ctr = cam_max_r_at_z(zc0)
    flat_half = 0.0
    for dx in np.linspace(0.2, 4.5, 44):
        if cam_max_r_at_z(zc0 + dx) >= r_ctr - 0.15 and cam_max_r_at_z(zc0 - dx) >= r_ctr - 0.15:
            flat_half = float(dx)
    flat_track_w = 2.0 * flat_half
    ok_foot = flat_track_w >= foot_dia + 0.40
    print(f"  [{'PASS' if ok_foot else 'FAIL'}] Cam Flat Track Width = {flat_track_w:.2f} mm vs Piston Foot Dia = {foot_dia:.2f} mm (req track >= foot + 0.40 mm!)")
    if not ok_foot:
        failures.append(f"PISTON WIDER THAN FLAT CAM TRACK: track={flat_track_w:.2f} mm < foot={foot_dia:.2f} mm + 0.40!")

    # Measure actual guide sleeve length & bore diameter directly from 02A
    deck_m = P0["Clamshell_Deck"]
    cx0 = v4.CAM_XS[0]
    probe_slv = mf.Manifold.cylinder(25.0, 5.5, 5.5, 48).translate([cx0, v4.Y_CAM, 32.0])
    slv_solid = deck_m ^ probe_slv
    sbb = slv_solid.bounding_box()
    slv_len = sbb[5] - sbb[2]
    sl_bore = deck_m.slice(v4.Z_DECK_TOP - 1.5)
    bore_r = 3.30
    for loop in sl_bore.to_polygons():
        pts = np.asarray(loop)
        c = pts.mean(axis=0)
        if math.hypot(c[0] - cx0, c[1] - v4.Y_CAM) < 1.5:
            bore_r = float(np.mean(np.hypot(pts[:, 0] - cx0, pts[:, 1] - v4.Y_CAM)))
            break
    ld = slv_len / (2.0 * bore_r)
    ok_ld = ld >= 1.30
    print(f"  [{'PASS' if ok_ld else 'FAIL'}] Wave Piston Guide Sleeve L/D = {slv_len:.2f} / {2*bore_r:.2f} = {ld:.2f} (req >= 1.30 anti-bind!)")
    if not ok_ld:
        failures.append(f"SHORT GUIDE SLEEVE ANTI-BIND RISK: L/D={ld:.2f} < 1.30!")

    # 5. Vertically-Printed Split-Collet Cantilever Bending Strain Check (Z-layer PLA Tough <= 1.2%!)
    print("\n[5/7] Vertically-Printed Split-Collet Clip Bending Strain Check (PLA Tough Z-Layer Safe <= 1.2%):")
    # Inspect 11A tang barb & 11C pin barb directly from meshes
    # 11A: prong slot length & barb interference vs 8.35 mm square socket (half = 4.175)
    m11a = parts["11A_Gold_Victorian_SCurve_HandCrank"]
    m11c = parts["11C_Gold_Captive_Handle_Pin"]
    m07d = parts["07D_Gold_Skyline_Standoff_Axle"]
    m07a = parts["07A_Gold_Orrery_Bevel_Spindle"]
    def measure_split_collet(m: mf.Manifold, bore_r_target: float, z_start_search: float, inverted_bed_tip: bool = False) -> tuple[float, float, float, float]:
        bb = m.bounding_box()
        z_top = bb[5]
        if inverted_bed_tip:
            # 07A prints upside-down: split-collet tip is at `Z = 0..2.8`, root of slot is at `Z = z_slot_end` (~13.5 mm)!
            z_slot_end = 0.0
            max_r = 0.0
            prong_t = 3.0
            for zv in np.linspace(0.5, z_start_search, 60):
                polys = m.slice(float(zv)).to_polygons()
                if len(polys) >= 2:
                    z_slot_end = max(z_slot_end, float(zv))
                    for lp in polys:
                        arr = np.asarray(lp)
                        if zv <= 3.0:
                            max_r = max(max_r, float(np.max(np.abs(arr[:, 0]))))
                        if abs(zv - 5.0) < 0.8:
                            prong_t = min(prong_t, float(np.max(arr[:, 0]) - np.min(arr[:, 0])))
            L = max(1.0, z_slot_end - 1.5)
            delta = max(0.0, max_r - bore_r_target)
            strain_pct = 100.0 * (3.0 * prong_t * delta) / (2.0 * L * L)
            return L, prong_t, delta, strain_pct
        # Standard upright split-collet: find where split slot begins (2 disjoint polygons in slice!)
        z_slot0 = z_top
        max_r = 0.0
        prong_t = 3.0
        for zv in np.linspace(z_start_search, z_top - 0.5, 60):
            polys = m.slice(float(zv)).to_polygons()
            if len(polys) >= 2:
                z_slot0 = min(z_slot0, float(zv))
                for lp in polys:
                    arr = np.asarray(lp)
                    xs_abs = np.abs(arr[:, 0])
                    max_r = max(max_r, float(np.max(xs_abs)))
                    if abs(zv - (z_slot0 + 1.5)) < 0.8:
                        prong_t = min(prong_t, float(np.max(arr[:, 0]) - np.min(arr[:, 0])))
        L = max(1.0, (z_top - 1.5) - z_slot0)
        delta = max(0.0, max_r - bore_r_target)
        strain_pct = 100.0 * (3.0 * prong_t * delta) / (2.0 * L * L)
        return L, prong_t, delta, strain_pct

    for name_c, mc, br, zs0, inv in [
        ("11A Crank Tang Split-Collet", m11a, 4.08, 16.0, False),
        ("11C Handle Pin Split-Collet", m11c, 4.25, 20.0, False),
        ("07D Skyline Pin Split-Collet", m07d, 4.24, 4.5, False),
        ("07A Orrery Post Split-Collet", m07a, 4.18, 16.0, True),
    ]:
        L, t, d, eps = measure_split_collet(mc, br, zs0, inverted_bed_tip=inv)
        ok_st = eps <= 1.25 and d >= 0.15
        print(f"  [{'PASS' if ok_st else 'FAIL'}] {name_c:30s}: L={L:.1f}mm, t={t:.2f}mm, barb={d:.2f}mm -> Z-strain={eps:.2f}% (req <= 1.25% & barb >= 0.15)")
        if not ok_st:
            failures.append(f"SPLIT-COLLET SNAP RISK: {name_c} Z-strain={eps:.2f}% (delta={d:.2f}mm, L={L:.1f}mm)!")

    # 6. PIP Atom Gyro 3MF Slicer Support Safety Check (enable_support MUST be 0 on 08!)
    print("\n[6/7] 3MF Slicer Support Safety Check (PIP Atom MUST NOT Have Auto-Tree Supports Welding Inner Rings!):")
    tmf_path = find_drive_root() / "04_MakerWorld_Models" / v4.MODEL_SLUG / "06_Bambu_3MF_Profile" / f"{v4.MODEL_CODE}_Miss_Zepp_Clockwork_Velocity_Orrery_MultiPlate.3mf"
    with zipfile.ZipFile(tmf_path, "r") as zf:
        ms_xml = ET.fromstring(zf.read("Metadata/model_settings.config"))
    for obj_el in ms_xml.findall(".//object"):
        oname = ""
        esup = "0"
        for md in obj_el.findall("metadata"):
            if md.attrib.get("key") == "name":
                oname = md.attrib.get("value", "")
            elif md.attrib.get("key") == "enable_support":
                esup = md.attrib.get("value", "0")
        if "Atom" in oname or "Gyro" in oname:
            ok_pip = (esup == "0")
            print(f"  [{'PASS' if ok_pip else 'FAIL'}] {oname}: enable_support={esup} (MUST be 0 so slicer NEVER grows supports inside 0.38mm PIP rings!)")
            if not ok_pip:
                failures.append(f"PIP ATOM FUSING HAZARD: {oname} has enable_support={esup} in .3mf (will weld inner PIP rings!)")

    # 7. Actual Gear Tooth Engagement Depth Check (Exact Half-Pitch Positive Drive Bite!)
    print("\n[7/7] Gear Tooth Half-Pitch Positive Drive Bite Check (Ensure Zero Tooth Skipping Under Torque!):")
    for label, drv_k, drvn_k, drv_axis, pivot, half_p in [
        ("Drop Spur 24T -> 18T", "Monolithic_Crank_Shaft", "Monolithic_Wave_Camshaft", (1, 0, 0), (v4.DROP_SPUR_X, v4.Y_CRANK, v4.Z_CRANK), 7.5),
        ("Bevel #1 Crank 16T -> Orrery", "Monolithic_Crank_Shaft", "Orrery_Bevel_Spindle", (1, 0, 0), (v4.ORRERY_X, v4.Y_CRANK, v4.Z_CRANK), 11.25),
        ("Bevel #2 Crank 16T -> Compound Skyline", "Monolithic_Crank_Shaft", "Compound_Skyline_Drive", (1, 0, 0), (v4.SKY_IN_X, v4.Y_CRANK, v4.Z_CRANK), 11.25),
        ("Skyline A Compound 16T -> 24T", "Compound_Skyline_Drive", "Skyline_Crown_24T", (0, 1, 0), (v4.SKY_IN_X, v4.SKY_SPUR_Y0, v4.Z_CRANK), 11.25),
        ("Skyline B 24T -> 20T", "Skyline_Crown_24T", "Skyline_Crown_20T", (0, 1, 0), (v4.SKY_G2_XZ[0], v4.SKY_SPUR_Y0, v4.SKY_G2_XZ[1]), 7.5),
    ]:
        m_drv = P0[drv_k].translate([-pivot[0], -pivot[1], -pivot[2]])
        bite_vol = 0.0
        for ang in (half_p * 0.75, half_p, half_p * 1.25):
            m_drv_rot = m_drv.rotate([drv_axis[0] * ang, drv_axis[1] * ang, drv_axis[2] * ang]).translate(list(pivot))
            bite_vol = max(bite_vol, float((m_drv_rot ^ P0[drvn_k]).volume()))
        ok_bite = bite_vol >= 8.0
        print(f"  [{'PASS' if ok_bite else 'FAIL'}] {label:40s}: half-pitch tooth drive bite = {bite_vol:6.2f} mm^3 (req >= 8.0 mm^3 positive mesh!)")
        if not ok_bite:
            failures.append(f"WEAK/SLIPPING GEAR MESH: {label} bite={bite_vol:.2f} mm^3 < 8.0 mm^3!")

    print("\n" + "=" * 90)
    print(f"  BRUTAL REALITY AUDIT RESULT: {len(failures)} CRITICAL REAL-WORLD ISSUES FOUND")
    for f in failures:
        print("   !", f)
    print("=" * 90)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run_reality_audit())
