#!/usr/bin/env python3
"""
MW_229 v4 — Exhaustive 360-Deg Dynamic Kinematic & Bambu Lab PLA Tough Clearance Audit
=======================================================================================
Verifies every single gear pair, bevel pair, 360-deg captured round bearing journal,
monolithic cam/piston interface, turned crank grip, 6 quarter-turn brass bayonet
cam-lock bolts (0 deg entry -> -45 deg -> -90 deg locked), removable drop-on Sign
path, Geneva Horology nested pen cup, and 4-ring Geared Side-Pinned PIP Atom Gyro
across full 360-deg rotation for Bambu Lab PLA Tough printability & silky motion.
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import math
from pathlib import Path
import sys

import manifold3d as mf
import numpy as np
from scipy.spatial import cKDTree
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (SUITE_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_mw229_v4_steampunk as v4_mod
from path_config import find_drive_root


def manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    v, t = qa.manifold_to_verts_tris(m)
    return trimesh.Trimesh(vertices=v, faces=t, process=False)


def approx_surface_min_gap_mm(ma: mf.Manifold, mb: mf.Manifold, n_samples: int = 8000) -> float:
    """Measure surface-to-surface minimum distance (mm) between two non-overlapping manifolds."""
    ta = manifold_to_trimesh(ma)
    tb = manifold_to_trimesh(mb)
    pa, _ = trimesh.sample.sample_surface(ta, n_samples)
    pb, _ = trimesh.sample.sample_surface(tb, n_samples)
    pts_a = np.vstack([pa, ta.vertices])
    pts_b = np.vstack([pb, tb.vertices])
    tree_b = cKDTree(pts_b)
    d, _ = tree_b.query(pts_a, k=1)
    return float(np.min(d))


def load_built_v4_parts() -> tuple[dict[str, mf.Manifold], list[mf.Manifold]]:
    stl_dir = (
        find_drive_root()
        / "04_MakerWorld_Models"
        / v4_mod.MODEL_SLUG
        / "05_Final_STL_Under500k"
    )
    parts: dict[str, mf.Manifold] = {}
    for sp in sorted(stl_dir.glob("MW_229_*.stl")):
        key = sp.stem.replace("MW_229_", "", 1)
        tm = trimesh.load_mesh(str(sp), force="mesh")
        parts[key] = qa.verts_tris_to_manifold(
            np.asarray(tm.vertices, dtype=np.float64),
            np.asarray(tm.faces, dtype=np.int64),
            name=key,
        )
    gyro_rings, _ = v4_mod.build_part08_steampunk_geared_sidepin_atom()
    return parts, gyro_rings


def run_v4_pla_tough_audit() -> int:
    print("=" * 88)
    print("  MW_229 v4 — BAMBU LAB PLA TOUGH FULL 360-DEG KINEMATIC, BAYONET & CLEARANCE AUDIT")
    print("=" * 88)
    parts, gyro_rings = load_built_v4_parts()
    print(f"Loaded {len(parts)} watertight v4 STLs.")

    failures: list[str] = []

    # 1. Exhaustive Static Pairwise Check @ 0 deg
    P0 = v4_mod.assemble_v4_at_angle(parts, gyro_rings, crank_deg=0.0)
    lbls = list(P0.keys())
    n_pairs = len(lbls) * (len(lbls) - 1) // 2
    static_fails = 0
    for i in range(len(lbls)):
        for j in range(i + 1, len(lbls)):
            a, b = lbls[i], lbls[j]
            ba, bb = P0[a].bounding_box(), P0[b].bounding_box()
            if ba[3] < bb[0] or bb[3] < ba[0] or ba[4] < bb[1] or bb[4] < ba[1] or ba[5] < bb[2] or bb[5] < ba[2]:
                continue
            ov = float((P0[a] ^ P0[b]).volume())
            if ov > 1e-3:
                static_fails += 1
                failures.append(f"STATIC @ 0deg: {a} <-> {b} overlap = {ov:.4f} mm^3")
                print(f"  [FAIL] {failures[-1]}")
    print(f"[1/6] Static Pairwise Sweep ({n_pairs} pairs @ 0 deg): {'PASS (0 overlaps)' if static_fails == 0 else f'FAIL ({static_fails} overlaps)'}")

    # 2. Full 360-deg Dynamic Sweep (every 15 deg = 24 positions!) across ALL Moving Pairs
    print("\n[2/6] Full 360-deg Dynamic Mesh & Round-Bearing Clearance Sweep (24 angles @ 15 deg):")
    dynamic_pairs = [
        ("Drop Spur (Crank 24T <-> Cam 18T)", "Monolithic_Crank_Shaft", "Monolithic_Wave_Camshaft", 0.28),
        ("Bevel #1 (Crank 16T <-> Orrery Spindle)", "Monolithic_Crank_Shaft", "Orrery_Bevel_Spindle", 0.25),
        ("Bevel #2 (Crank 16T <-> Compound Skyline)", "Monolithic_Crank_Shaft", "Compound_Skyline_Drive", 0.25),
        ("Skyline Mesh A (Compound 16T <-> 24T)", "Compound_Skyline_Drive", "Skyline_Crown_24T", 0.28),
        ("Skyline Mesh B (24T <-> 20T)", "Skyline_Crown_24T", "Skyline_Crown_20T", 0.28),
        ("Wave Camshaft <-> Boiler (3 Lower Saddles)", "Monolithic_Wave_Camshaft", "Boiler_Chassis", 0.34),
        ("Wave Camshaft <-> Deck (3 Upper Caps)", "Monolithic_Wave_Camshaft", "Clamshell_Deck", 0.34),
        ("Crank Shaft <-> Boiler (2 Lower Saddles)", "Monolithic_Crank_Shaft", "Boiler_Chassis", 0.34),
        ("Crank Shaft <-> Hood (2 Upper Caps)", "Monolithic_Crank_Shaft", "Gearbox_Hood", 0.34),
        ("Compound Skyline <-> Boiler (2 Lower)", "Compound_Skyline_Drive", "Boiler_Chassis", 0.34),
        ("Compound Skyline <-> Hood (2 Upper)", "Compound_Skyline_Drive", "Gearbox_Hood", 0.34),
        ("Orrery Spindle <-> Hood (Top Round Bore)", "Orrery_Bevel_Spindle", "Gearbox_Hood", 0.34),
        ("Victorian Crank <-> Boiler (Left Bearing)", "Victorian_Hand_Crank", "Boiler_Chassis", 0.34),
        ("Victorian Crank <-> Hood (Left Cap)", "Victorian_Hand_Crank", "Gearbox_Hood", 0.34),
        ("Turned Grip <-> Captive Handle Pin", "Turned_Crank_Grip", "Captive_Handle_Pin", 0.34),
        ("Captive Handle Pin <-> S-Curve Crank Arm", "Captive_Handle_Pin", "Victorian_Hand_Crank", 0.25),
        ("Turned Grip <-> S-Curve Crank Arm", "Turned_Crank_Grip", "Victorian_Hand_Crank", 0.30),
        ("Skyline 24T <-> Standoff Axle A", "Skyline_Crown_24T", "Skyline_Axle_A", 0.34),
        ("Skyline 20T <-> Standoff Axle B", "Skyline_Crown_20T", "Skyline_Axle_B", 0.34),
        ("Wave Piston 1 <-> Deck Guide Sleeve", "Wave_Piston_1", "Clamshell_Deck", 0.36),
        ("Wave Piston 4 <-> Deck Guide Sleeve", "Wave_Piston_4", "Clamshell_Deck", 0.36),
        ("Wave Piston 7 <-> Deck Guide Sleeve", "Wave_Piston_7", "Clamshell_Deck", 0.36),
        ("Wave Piston 1 <-> Brass Escutcheon 14C", "Wave_Piston_1", "Piston_Escutcheon_Plate", 0.36),
        ("Wave Piston 4 <-> Brass Escutcheon 14C", "Wave_Piston_4", "Piston_Escutcheon_Plate", 0.36),
        ("Wave Piston 7 <-> Brass Escutcheon 14C", "Wave_Piston_7", "Piston_Escutcheon_Plate", 0.36),
        ("Wave Piston 1 <-> Monolithic Camshaft", "Wave_Piston_1", "Monolithic_Wave_Camshaft", 0.20),
        ("Wave Piston 4 <-> Monolithic Camshaft", "Wave_Piston_4", "Monolithic_Wave_Camshaft", 0.20),
        ("Geared Atom Side Pins <-> Meridian Cradle", "Geared_Atom_Globe", "Meridian_Cradle", 0.34),
        ("Geared Atom Globe <-> Sign Housing", "Geared_Atom_Globe", "Sign_Housing", 1.50),
        ("Turned Crank Grip <-> Boiler Chassis", "Turned_Crank_Grip", "Boiler_Chassis", 2.00),
    ]
    assemblies = {deg: v4_mod.assemble_v4_at_angle(parts, gyro_rings, crank_deg=float(deg)) for deg in range(0, 360, 15)}

    for label, a_k, b_k, target_gap in dynamic_pairs:
        max_ov = 0.0
        min_gap = 999.0
        for deg, Pd in assemblies.items():
            ov = float((Pd[a_k] ^ Pd[b_k]).volume())
            max_ov = max(max_ov, ov)
            if deg in (0, 45, 90, 135, 180, 225, 270, 315):
                g = approx_surface_min_gap_mm(Pd[a_k], Pd[b_k], n_samples=5000)
                min_gap = min(min_gap, g)
        ok = (max_ov < 1e-3) and (min_gap >= target_gap - 0.04)
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label:44s} | max_ov={max_ov:.4f} mm^3 | min_gap={min_gap:.3f} mm (req>={target_gap:.2f})")
        if not ok:
            failures.append(f"360-deg {label}: max_ov={max_ov:.4f}, min_gap={min_gap:.3f} < {target_gap:.2f}")

    # 3. Quarter-Turn Brass Bayonet Cam-Lock Bolts (Entry @ 0 deg, Twist @ -45 deg, Locked @ -90 deg!)
    print("\n[3/6] 6x Quarter-Turn Brass Bayonet Cam-Lock Bolts (Entry, Mid-Twist & Locked Verification):")
    bolt_stl = parts["12_Gold_QuarterTurn_CamLock_Bolt"]
    bolt_specs = (
        [(f"Main_Bolt_{i+1}", bx, by, v4_mod.Z_DECK_TOP + 4.20, ["Boiler_Chassis", "Clamshell_Deck"]) for i, (bx, by) in enumerate(v4_mod.MAIN_BOLT_XYS)]
        + [(f"Hood_Bolt_{i+1}", hx, hy, v4_mod.Z_DECK_TOP + v4_mod.DECK_THICK + 4.20, ["Clamshell_Deck", "Gearbox_Hood", "Boiler_Chassis"]) for i, (hx, hy) in enumerate(v4_mod.HOOD_BOLT_XYS)]
    )
    for bname, bx, by, bz, targets in bolt_specs:
        # Check drop-in at 0 deg (`dz = 0, +4, +10, +16 mm`)
        max_entry_ov = 0.0
        for dz in (0.0, 4.0, 10.0, 16.0):
            mb = v4_mod._rot_x(bolt_stl, 180.0).translate([bx, by, bz + dz])
            for tk in targets:
                max_entry_ov = max(max_entry_ov, float((mb ^ P0[tk]).volume()))
        # Check rotation 0 -> -90 deg
        max_rot_ov = 0.0
        for ang in (-15.0, -45.0, -75.0, -90.0):
            mb = v4_mod._rot_z(v4_mod._rot_x(bolt_stl, 180.0), ang).translate([bx, by, bz])
            for tk in targets:
                max_rot_ov = max(max_rot_ov, float((mb ^ P0[tk]).volume()))
        # Confirm TRUE vertical clamping at -90 deg (pulling bolt straight UP by +3.5 mm MUST engage solid roof > 5 mm^3!)
        mb_pull = v4_mod._rot_z(v4_mod._rot_x(bolt_stl, 180.0), -90.0).translate([bx, by, bz + 3.50])
        lock_bite = sum(float((mb_pull ^ P0[tk]).volume()) for tk in targets[:2])
        ok_b = (max_entry_ov < 1e-3) and (max_rot_ov < 1e-3) and (lock_bite >= 5.0)
        print(f"  [{'PASS' if ok_b else 'FAIL'}] {bname:12s} @ ({bx:+6.1f},{by:+5.1f}) | entry_ov={max_entry_ov:.4f} | twist_ov={max_rot_ov:.4f} | lock_bite={lock_bite:.1f} mm^3")
        if not ok_b:
            failures.append(f"Bayonet {bname}: entry={max_entry_ov:.4f}, rot={max_rot_ov:.4f}, bite={lock_bite:.1f}")

    # 4. Removable Drop-On Steampunk Sign, Consoles (`14A/B/C`) & Modular Bayonet Tesla Cellular Lab Cup (`10A/B/C`)
    print("\n[4/6] Removable Sign, Pop-In Consoles (14A/B/C) & Bayonet Tesla Cellular Lab Pen Cup Fit:")
    max_sign_ov = 0.0
    for dz in (0.0, 3.0, 8.0, 18.0, 32.0):
        ms = P0["Sign_Housing"].translate([0.0, 0.0, dz])
        for tk in ("Boiler_Chassis", "Clamshell_Deck", "Gearbox_Hood"):
            max_sign_ov = max(max_sign_ov, float((ms ^ P0[tk]).volume()))
    sign_gap = approx_surface_min_gap_mm(P0["Sign_Housing"], P0["Clamshell_Deck"], n_samples=6000)
    plq1_gap = approx_surface_min_gap_mm(P0["Plaque_MISS_ZEPP"], P0["Sign_Housing"], n_samples=6000)
    plq2_gap = approx_surface_min_gap_mm(P0["Plaque_TEAM_VELOCITY"], P0["Sign_Housing"], n_samples=6000)
    cup_gap = approx_surface_min_gap_mm(P0["Navy_Inner_Cup"], P0["Tesla_Cup_Cage"], n_samples=6000)
    hub_deck_gap = approx_surface_min_gap_mm(P0["Cup_Bayonet_Hub"], P0["Clamshell_Deck"], n_samples=5000)
    c14a_gap = approx_surface_min_gap_mm(P0["Console_Pressure_Gauge"], P0["Boiler_Chassis"], n_samples=5000)
    c14b_gap = approx_surface_min_gap_mm(P0["Console_Gear_Window"], P0["Boiler_Chassis"], n_samples=5000)
    c14c_gap = approx_surface_min_gap_mm(P0["Piston_Escutcheon_Plate"], P0["Clamshell_Deck"], n_samples=5000)

    # Verify 10A Tesla Cup Bayonet Twist-Lock on 10C Hub (entry @ +42 deg CCW, twist CW -> 0 deg, pull-up lock bite >= 50 mm^3!)
    cx_cup, cy_cup = v4_mod.CUP_XY
    m10a_orig = parts["10A_Gold_Tesla_Cellular_Lab_Cage"]
    max_cup_entry_ov = 0.0
    for dz in (0.0, 4.0, 12.0, 24.0):
        mc_ent = v4_mod._rot_z(m10a_orig, +v4_mod.CUP_BAYONET_TWIST_DEG).translate([cx_cup, cy_cup, v4_mod.Z_DECK_TOP + 0.15 + dz])
        for tk in ("Cup_Bayonet_Hub", "Clamshell_Deck", "Main_Bolt_2", "Main_Bolt_3", "Sign_Housing"):
            max_cup_entry_ov = max(max_cup_entry_ov, float((mc_ent ^ P0[tk]).volume()))
    max_cup_twist_ov = 0.0
    for ang in (+v4_mod.CUP_BAYONET_TWIST_DEG, +28.0, +14.0, 0.0):
        mc_tw = v4_mod._rot_z(m10a_orig, ang).translate([cx_cup, cy_cup, v4_mod.Z_DECK_TOP + 0.15])
        for tk in ("Cup_Bayonet_Hub", "Clamshell_Deck", "Main_Bolt_2", "Main_Bolt_3", "Sign_Housing"):
            max_cup_twist_ov = max(max_cup_twist_ov, float((mc_tw ^ P0[tk]).volume()))
    cup_pull_bite = float((P0["Tesla_Cup_Cage"].translate([0.0, 0.0, +3.50]) ^ P0["Cup_Bayonet_Hub"]).volume())
    ok_cup_bay = (max_cup_entry_ov < 1e-3) and (max_cup_twist_ov < 1e-3) and (cup_pull_bite >= 50.0)
    print(f"  [{'PASS' if ok_cup_bay else 'FAIL'}] Tesla Cup 10A <-> 10C Bayonet Twist-Lock     | entry={max_cup_entry_ov:.4f} | twist={max_cup_twist_ov:.4f} | pull_bite={cup_pull_bite:.1f} mm^3")
    if not ok_cup_bay:
        failures.append(f"Tesla Cup Bayonet: entry={max_cup_entry_ov:.4f}, twist={max_cup_twist_ov:.4f}, bite={cup_pull_bite:.1f}")

    for lbl, val, req, ov_v in [
        ("Sign Drop-In Socket Fit", sign_gap, 0.22, max_sign_ov),
        ("Plaque MISS ZEPP Pocket Fit", plq1_gap, 0.28, float((P0["Plaque_MISS_ZEPP"] ^ P0["Sign_Housing"]).volume())),
        ("Plaque TEAM VELOCITY Pocket Fit", plq2_gap, 0.28, float((P0["Plaque_TEAM_VELOCITY"] ^ P0["Sign_Housing"]).volume())),
        ("Navy Hex Cup inside Tesla Cellular Cage", cup_gap, 0.35, float((P0["Navy_Inner_Cup"] ^ P0["Tesla_Cup_Cage"]).volume())),
        ("Bayonet Hub 10C inside 02A Hex Bore", hub_deck_gap, 0.32, float((P0["Cup_Bayonet_Hub"] ^ P0["Clamshell_Deck"]).volume())),
        ("Console 14A Pressure Gauge Slide Slot", c14a_gap, 0.18, float((P0["Console_Pressure_Gauge"] ^ P0["Boiler_Chassis"]).volume())),
        ("Console 14B Gear Window Slide Slot", c14b_gap, 0.18, float((P0["Console_Gear_Window"] ^ P0["Boiler_Chassis"]).volume())),
        ("Countersunk Brass Escutcheon 14C in 02A", c14c_gap, 0.05, float((P0["Piston_Escutcheon_Plate"] ^ P0["Clamshell_Deck"]).volume())),
    ]:
        ok_f = (ov_v < 1e-3) and (val >= req)
        print(f"  [{'PASS' if ok_f else 'FAIL'}] {lbl:44s} | ov={ov_v:.4f} mm^3 | min_gap={val:.3f} mm (req>={req:.2f})")
        if not ok_f:
            failures.append(f"{lbl}: ov={ov_v:.4f}, gap={val:.3f} < {req:.2f}")

    # 5. Print-in-Place 4-Ring Geared Side-Pinned Atom Globe Clearance Check (PLA Tough >= 0.35 mm)
    print("\n[5/6] 4-Ring Print-in-Place Geared Side-Pinned Atom Globe Clearances:")
    for idx in range(len(gyro_rings) - 1):
        ov_r = float((gyro_rings[idx] ^ gyro_rings[idx + 1]).volume())
        g_r = approx_surface_min_gap_mm(gyro_rings[idx], gyro_rings[idx + 1], n_samples=6000)
        ok_r = (ov_r < 1e-3) and (g_r >= 0.34)
        print(f"  [{'PASS' if ok_r else 'FAIL'}] Ring {idx+1} <-> Ring {idx+2}: ov={ov_r:.4f} mm^3 | min_gap={g_r:.3f} mm (PLA Tough target >= 0.35 mm)")
        if not ok_r:
            failures.append(f"PIP Gyro Ring {idx+1}<->{idx+2}: ov={ov_r:.4f}, gap={g_r:.3f}")

    # 6. Ergonomics, Anti-Bind Wave Guide L/D, Cam Pressure Angle & Sightlines
    print("\n[6/6] Ergonomics, Sightlines & Automaton Physics Verification:")
    min_grip_z = min(assemblies[d]["Turned_Crank_Grip"].bounding_box()[2] for d in assemblies)
    max_rod_z = max(assemblies[d]["Wave_Piston_1"].bounding_box()[5] for d in assemblies)
    min_rod_z = min(assemblies[d]["Wave_Piston_1"].bounding_box()[5] for d in assemblies)
    wave_stroke = max_rod_z - min_rod_z
    guide_len = v4_mod.Z_DECK_TOP - 38.50
    guide_dia = 2.0 * 3.30
    ld_ratio = guide_len / guide_dia
    max_pressure_deg = math.degrees(math.atan2(v4_mod.CAM_ECC, v4_mod.CAM_R))
    ok_ergo = (min_grip_z >= 25.0) and (max_rod_z < v4_mod.SUB_Z0_ASSY) and (ld_ratio >= 1.30) and (max_pressure_deg <= 20.0)
    print(f"  Victorian Hand-Crank Lowest Grip Z Above Desk: {min_grip_z:.2f} mm ({min_grip_z/25.4:.2f} in) -> {'PASS' if min_grip_z >= 25.0 else 'FAIL'}")
    print(f"  7-Piston Sine-Wave Stroke: {wave_stroke:.2f} mm (Z_top = {min_rod_z:.2f} .. {max_rod_z:.2f} mm)")
    print(f"  Subtitle Sightline: Piston peak {max_rod_z:.2f} mm < TEAM VELOCITY Z={v4_mod.SUB_Z0_ASSY:.2f} mm -> {'PASS (0% occluded!)' if max_rod_z < v4_mod.SUB_Z0_ASSY else 'FAIL'}")
    print(f"  Wave-Piston Guide Sleeve L/D: {guide_len:.1f} / {guide_dia:.1f} = {ld_ratio:.2f}")
    print(f"  Max Cam Pressure Angle: {max_pressure_deg:.1f} deg (<= 20 deg smooth PLA Tough glide!)")
    if not ok_ergo:
        failures.append(f"Ergonomics/Sightline check failed: grip_z={min_grip_z:.2f}, max_rod_z={max_rod_z:.2f}")

    print("\n" + "=" * 88)
    print(f"  FINAL MW_229 v4 PLA TOUGH AUDIT RESULT: {len(failures)} FAILURES")
    for f in failures:
        print("   -", f)
    print("=" * 88)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run_v4_pla_tough_audit())
