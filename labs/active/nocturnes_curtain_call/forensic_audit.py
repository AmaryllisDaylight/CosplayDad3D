#!/usr/bin/env python3
"""
Forensic Mechanical, Structural, Bearing & CoG Audit — Nocturne's Curtain Call
==============================================================================
Ruthlessly inspects the real exported STLs before printing to catch EVERY weak spot:
  1. 4-Mode 608 / 08C / 08D Bearing Fit & Rigid-Body Insertion Trajectory Sweeps
  2. Real Center of Gravity (CoG) & Forward/Back/Side Tip-Over Angles on Trophy Stand
  3. Critical Thin Walls, Spindle Groove Wall Thickness, Pendant Chain Thickness,
     Crown Stems, Orbital Halo Socket Depth, Rear Dovetail Shear & Lean Physics
  4. Print-Bed Overhang Map & Unsupported Feature Diagnostic
"""

from __future__ import annotations

import math
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.parts.print_assembly import load_manifold_stl
from cosplaydad.config import find_drive_root

DRIVE = find_drive_root()
KIT = DRIVE / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Nocturnes_Curtain_Call" / "04_PrintReady_Kit"
WDIR = KIT / "01_World_Assembly_STLs"
BDIR = KIT / "02_PrintBed_Oriented_STLs"

NAMES = {
    "01A": "01A_EmberCore_Orb_Main",
    "01B": "01B_EmberCore_Orb_Hatch",
    "01C": "01C_Orb_Bayonet_Ring",
    "01E": "01E_SouthPole_Bearing_Hub",
    "01F": "01F_EmberCore_Helical_Spool",
    "01G": "01G_RGB_Puck_Tray",
    "02A": "02A_Core_Crescent_Filigree_Front",
    "02B": "02B_Core_Crescent_Filigree_Back",
    "03A": "03A_Left_Wing_And_Bow_Front",
    "03B": "03B_Left_Wing_And_Bow_Back",
    "04A": "04A_Right_Wing_And_Ribbon_Front",
    "04B": "04B_Right_Wing_And_Ribbon_Back",
    "05A": "05A_Moon_Blossoms_Front",
    "05B": "05B_Moon_Blossoms_Back",
    "06": "06_Top_Tiara_Crown",
    "06B": "06B_Upper_Right_Twin_Stars",
    "08A": "08A_Universal_Orb_Spindle",
    "08B_sp": "08B_608_Spacer_7mm",
    "08B_cc": "08B_Snap_C_Clip",
    "08C": "08C_ZeroHardware_Rotary_Bushing",
    "08D": "08D_Static_Lock_Bushing",
    "09": "09_Celestial_Trophy_Display_Stand",
    "10": "10_Removable_Cosplay_Back_Grip",
}


def load_w(k: str) -> mf.Manifold:
    return load_manifold_stl(WDIR / f"{NAMES[k]}_World.stl")


def load_tm(p: Path) -> trimesh.Trimesh:
    return trimesh.load_mesh(str(p), force="mesh", process=True)


def main() -> None:
    parts = {k: load_w(k) for k in NAMES}
    bb_b = parts["01B"].bounding_box()
    orb_cx = 0.5 * (bb_b[0] + bb_b[3])
    orb_cz = 0.5 * (bb_b[2] + bb_b[5])
    bb_hub = parts["01E"].bounding_box()
    z_brg_bot = bb_hub[2] + 4.80     # Z_HUB_BOT = 80.2 -> Z_BRG_BOT = 85.0!
    z_brg_top = z_brg_bot + 15.00    # Z_BRG_TOP = 100.0!

    print(f"=== 1. SOUTH-POLE BEARING, BAYONET HATCH & EMBERCORE INSERTION AUDIT (Orb=({orb_cx:.2f}, 0, {orb_cz:.2f})) ===")

    def make_608(z0: float) -> mf.Manifold:
        return (
            mf.Manifold.cylinder(7.00, 11.00, 11.00, 72)
            - mf.Manifold.cylinder(7.40, 4.00, 4.00, 72).translate([0, 0, -0.2])
        ).translate([orb_cx, 0.0, z0])

    brg1 = make_608(z_brg_bot + 0.05)
    brg2 = make_608(z_brg_bot + 7.15)
    cc_mid = parts["08B_cc"].translate([0.0, 0.0, (z_brg_bot + 7.35) - parts["08B_cc"].bounding_box()[2]])

    print(
        "  Mode 1 (1x608 + Spacer + Mid C-Clip): "
        f"brg1^01E={float((brg1 ^ parts['01E']).volume()):.5f}, "
        f"brg1^08A={float((brg1 ^ parts['08A']).volume()):.5f}, "
        f"sp^01E={float((parts['08B_sp'] ^ parts['01E']).volume()):.5f}, "
        f"cc^sp={float((cc_mid ^ parts['08B_sp']).volume()):.5f}, "
        f"cc^08A={float((cc_mid ^ parts['08A']).volume()):.5f}"
    )
    print(
        "  Mode 2 (2x608 + Top C-Clip):          "
        f"brg2^01E={float((brg2 ^ parts['01E']).volume()):.5f}, "
        f"brg2^08A={float((brg2 ^ parts['08A']).volume()):.5f}, "
        f"cc^01F={float((parts['08B_cc'] ^ parts['01F']).volume()):.5f}, "
        f"cc^08A={float((parts['08B_cc'] ^ parts['08A']).volume()):.5f}"
    )
    print(
        "  Mode 3 (08C Rotary Bushing):          "
        f"08C^01E={float((parts['08C'] ^ parts['01E']).volume()):.5f}, "
        f"08C^08A={float((parts['08C'] ^ parts['08A']).volume()):.5f}"
    )
    print(
        "  Mode 4 (08D Static Lock):             "
        f"08D^01E={float((parts['08D'] ^ parts['01E']).volume()):.5f}, "
        f"08D^08A={float((parts['08D'] ^ parts['08A']).volume()):.5f}"
    )

    max_sp_up = max(float((parts["08A"].translate([0, 0, dz]) ^ parts["01E"]).volume()) for dz in np.linspace(-45, 0, 20))
    max_brg_dn = max(float((brg1.translate([0, 0, dz]) ^ (parts["01E"] + parts["08A"])).volume()) for dz in np.linspace(0, 45, 20))
    spool_unlk = parts["01F"].translate([-orb_cx, 0, 0]).rotate([0, 0, -30.0]).translate([orb_cx, 0, 0])
    max_spool_dn = max(float((spool_unlk.translate([0, 0, dz]) ^ (parts["01E"] + parts["08A"] + brg1 + brg2 + parts["08B_cc"])).volume()) for dz in np.linspace(0, 20, 10))
    # Verify 01F EmberCore Spool unlocks -30 deg, lifts +4.3 mm off 01E bayonet & slides straight OUT through open rear hatch (+Y)!
    spool_lifted = spool_unlk.translate([0, 0, 4.3])
    max_spool_out = max(float((spool_lifted.translate([0, dy, 0]) ^ (parts["01A"] + parts["01C"] + parts["01E"])).volume()) for dy in np.linspace(0, 65, 16))
    # Verify 01B Twist-Off Hatch unlocks at -30 deg & pulls straight OUT (+Y) inside assembled frame + 05A/05B clouds!
    static_all = parts["02A"] + parts["02B"] + parts["03A"] + parts["03B"] + parts["04A"] + parts["04B"] + parts["05A"] + parts["05B"]
    hatch_unlk = parts["01B"].translate([-orb_cx, 0, -orb_cz]).rotate([0, -30.0, 0]).translate([orb_cx, 0, orb_cz])
    max_hatch_out = max(float((hatch_unlk.translate([0, dy, 0]) ^ (static_all + parts["01A"] + parts["01C"])).volume()) for dy in np.linspace(0, 55, 16))
    max_stand_up = max(float((parts["09"].translate([0, 0, dz]) ^ (parts["02A"] + parts["02B"] + parts["05B"])).volume()) for dz in np.linspace(-25, 0, 15))
    max_grip_up = max(float((parts["10"].translate([0, 0, dz]) ^ (parts["02A"] + parts["02B"] + parts["05B"])).volume()) for dz in np.linspace(-25, 0, 15))
    print(f"  Insertion Sweep 08A UP into 01E Hub:  {max_sp_up:.5f} mm^3")
    print(f"  Insertion Sweep 608 DN onto 08A/01E:  {max_brg_dn:.5f} mm^3")
    print(f"  Insertion Sweep 01F Spool DN on 01E:  {max_spool_dn:.5f} mm^3")
    print(f"  Extraction Sweep 01F OUT Rear Hatch:  {max_spool_out:.5f} mm^3")
    print(f"  Extraction Sweep 01B Hatch OUT (+Y):  {max_hatch_out:.5f} mm^3")
    print(f"  Insertion Sweep 09 Stand UP (w/ 05B): {max_stand_up:.5f} mm^3")
    print(f"  Insertion Sweep 10 Grip UP  (w/ 05B): {max_grip_up:.5f} mm^3")

    print("\n=== 2. MASS, CENTER OF GRAVITY & TIP-OVER STABILITY ===")
    dens = {
        "01A": 1.25, "01B": 1.25, "01C": 1.25, "01E": 1.25, "01F": 1.05,
        "02A": 0.65, "02B": 0.65,
        "03A": 0.80, "03B": 0.80, "04A": 0.80, "04B": 0.80,
        "05A": 0.70, "05B": 0.70, "06": 1.22, "06B": 1.22, "08A": 1.22,
        "08B_sp": 1.22, "08C": 1.22, "09": 0.45,
    }
    tot_m, cog = 0.0, np.zeros(3)
    cat_m, cat_cog = 0.0, np.zeros(3)
    for k, rho in dens.items():
        tm = load_tm(WDIR / f"{NAMES[k]}_World.stl")
        m_g = abs(tm.volume) / 1000.0 * rho
        c = tm.center_mass
        tot_m += m_g
        cog += m_g * c
        if k != "09":
            cat_m += m_g
            cat_cog += m_g * c
    brg_m, brg_c = 12.0, np.array([orb_cx, 0.0, z_brg_bot + 3.5])
    tot_m += brg_m
    cog += brg_m * brg_c
    cat_m += brg_m
    cat_cog += brg_m * brg_c
    cog /= tot_m
    cat_cog /= cat_m

    tm_09 = load_tm(WDIR / f"{NAMES['09']}_World.stl")
    bb_st = tm_09.bounds
    z_base = bb_st[0, 2]
    h_cog = cog[2] - z_base
    print(f"  Catalyst Only Mass: ~{cat_m:.0f} g | CoG = ({cat_cog[0]:.1f}, {cat_cog[1]:.1f}, {cat_cog[2]:.1f}) mm")
    print(f"  With Stand Mass:    ~{tot_m:.0f} g | CoG = ({cog[0]:.1f}, {cog[1]:.1f}, {cog[2]:.1f}) mm")
    print(f"  Stand Footprint:    X=[{bb_st[0,0]:.1f}, {bb_st[1,0]:.1f}], Y=[{bb_st[0,1]:.1f}, {bb_st[1,1]:.1f}], Z_table={z_base:.1f}")
    print(
        f"  Tip-Over Angles:    "
        f"Front(-Y)={math.degrees(math.atan2(cog[1] - bb_st[0, 1], h_cog)):.1f} deg | "
        f"Back(+Y)={math.degrees(math.atan2(bb_st[1, 1] - cog[1], h_cog)):.1f} deg | "
        f"Left(-X)={math.degrees(math.atan2(cog[0] - bb_st[0, 0], h_cog)):.1f} deg | "
        f"Right(+X)={math.degrees(math.atan2(bb_st[1, 0] - cog[0], h_cog)):.1f} deg"
    )

    print("\n=== 3. CRITICAL WEAK-SPOT & WALL THICKNESS AUDIT ===")
    tm_sp = load_tm(WDIR / f"{NAMES['08A']}_World.stl")
    for z_chk, lbl in [
        (59.0, "Keel foot"), (72.0, "Neck stem"), (88.0, "Lower 608 journal"),
        (93.2, "Mid C-clip groove"), (101.0, "Top C-clip groove"), (104.0, "Top hex lock"),
    ]:
        sec = tm_sp.section(plane_origin=[0, 0, z_chk], plane_normal=[0, 0, 1])
        if sec:
            p2d, _ = sec.to_2D()
            bb_s = sec.bounds
            print(f"  08A Spindle @ Z={z_chk:5.1f} ({lbl:18s}): X={bb_s[1,0]-bb_s[0,0]:5.2f}, Y={bb_s[1,1]-bb_s[0,1]:5.2f} mm, area={p2d.area:5.1f} mm^2")

    for k in ("02A", "02B"):
        tm = load_tm(WDIR / f"{NAMES[k]}_World.stl")
        print(f"  --- {NAMES[k]} horizontal cross-sections (X x Y mm, area mm^2) ---")
        for z_chk, lbl in [
            (17.5, "Moon top link"), (26.8, "Pendant diamond"), (36.8, "Upper pendant chain"),
            (55.0, "Flank star stem"), (60.0, "Keel spindle+dove"), (123.5, "Mid crescent flanks"),
            (187.0, "Top arch crown sock"),
        ]:
            sec = tm.section(plane_origin=[0, 0, z_chk], plane_normal=[0, 0, 1])
            if sec:
                p2d, _ = sec.to_2D()
                bbs = []
                for ent in p2d.split():
                    b = ent.bounds
                    bbs.append((round(float(b[1, 0] - b[0, 0]), 2), round(float(b[1, 1] - b[0, 1]), 2), round(float(ent.area), 1)))
                print(f"    Z={z_chk:5.1f} ({lbl:19s}): {len(bbs)} sec -> {bbs[:4]}")

    # Check exact front/back keel wall thickness around spindle foot & rear dovetail at X = orb_cx, Z = 59.5!
    print("  --- Keel Y-Wall Profile @ X=orb_cx, Z=59.5 mm ---")
    for k in ("02A", "02B"):
        tm = load_tm(WDIR / f"{NAMES[k]}_World.stl")
        sec = tm.section(plane_origin=[orb_cx, 0.0, 0.0], plane_normal=[1, 0, 0])
        if sec:
            # Intersect with horizontal line Z = 59.5 in YZ plane!
            pts = sec.vertices
            edges = sec.entities
            ys_hit = []
            for ent in edges:
                idx = ent.points
                for i in range(len(idx) - 1):
                    p0, p1 = pts[idx[i]], pts[idx[i + 1]]
                    if (p0[2] - 59.5) * (p1[2] - 59.5) <= 0 and abs(p1[2] - p0[2]) > 1e-6:
                        t = (59.5 - p0[2]) / (p1[2] - p0[2])
                        ys_hit.append(float(p0[1] + t * (p1[1] - p0[1])))
            ys_hit.sort()
            print(f"    {k} solid Y-crossings @ Z=59.5: {[round(y, 2) for y in ys_hit]}")

    # Check 06 Top 3-Star Tiara center star bottom-point root (Z=199 & Z=196) & side-ray ties (X=-9, +10)
    tm_06 = load_tm(WDIR / f"{NAMES['06']}_World.stl")
    for z_chk, lbl in [(201.0, "center root waist"), (196.8, "arch flare base")]:
        sec06 = tm_06.section(plane_origin=[0, 0, z_chk], plane_normal=[0, 0, 1])
        if sec06:
            p2d, _ = sec06.to_2D()
            print(f"  06 3-Star Tiara {lbl} @ Z={z_chk:.1f} (X x Y, area):", [(round(float(e.bounds[1, 0] - e.bounds[0, 0]), 2), round(float(e.bounds[1, 1] - e.bounds[0, 1]), 2), round(float(e.area), 1)) for e in p2d.split()])
    for x_tie in (-9.0, +10.0):
        st = tm_06.section(plane_origin=[x_tie, 0, 0], plane_normal=[1, 0, 0])
        if st:
            p2d, _ = st.to_2D()
            print(f"  06 3-Star Tiara side-ray tie @ X={x_tie:+.1f} (Y x Z, area):", [(round(float(e.bounds[1, 0] - e.bounds[0, 0]), 2), round(float(e.bounds[1, 1] - e.bounds[0, 1]), 2), round(float(e.area), 1)) for e in p2d.split()])

    # Check 06B Upper-Right Twin Stars BOTH bottom-point roots & side-point tie!
    tm_06b = load_tm(WDIR / f"{NAMES['06B']}_World.stl")
    # Normal to twin star arch roots (~(-0.60, 0, -0.80)): slice perpendicular to big root at (49, 0, 189.5) and small root at (62.5, 0, 179.0)
    for pt_o, norm_v, lbl in [
        ([49.2, 0.0, 189.8], [-0.56, 0.0, -0.83], "Big star root waist"),
        ([46.6, 0.0, 185.6], [-0.56, 0.0, -0.83], "Big star arch flare"),
        ([62.5, 0.0, 179.2], [-0.67, 0.0, -0.74], "Small star root waist"),
        ([59.6, 0.0, 175.4], [-0.67, 0.0, -0.74], "Small star arch flare"),
        ([60.0, 0.0, 190.3], [0.76, 0.0, -0.65],  "Twin stars side-point tie"),
    ]:
        sec_s = tm_06b.section(plane_origin=pt_o, plane_normal=norm_v)
        if sec_s:
            p2d, _ = sec_s.to_2D()
            # Keep closest section to pt_o
            secs = [(round(float(e.bounds[1, 0] - e.bounds[0, 0]), 2), round(float(e.bounds[1, 1] - e.bounds[0, 1]), 2), round(float(e.area), 1)) for e in p2d.split()]
            print(f"  06B Right Twin Stars {lbl:25s}: {secs[:3]}")

    # Check 09 Stand pylon sections & dovetail height
    bb_dove = (parts["09"] ^ mf.Manifold.cube([40, 10, 40], False).translate([orb_cx - 20, 10, 45])).bounding_box()
    print(f"  09 Stand dovetail tongue bbox: X=[{bb_dove[0]:.1f},{bb_dove[3]:.1f}], Y=[{bb_dove[1]:.1f},{bb_dove[4]:.1f}], Z=[{bb_dove[2]:.1f},{bb_dove[5]:.1f}] (H={bb_dove[5]-bb_dove[2]:.1f} mm, depth={bb_dove[4]-bb_dove[1]:.1f} mm)")
    for z_chk, lbl in [(-10.0, "Pylon base"), (20.0, "Pylon mid"), (50.0, "Pylon neck"), (60.0, "Dovetail tongue")]:
        sec = tm_09.section(plane_origin=[0, 0, z_chk], plane_normal=[0, 0, 1])
        if sec:
            p2d, _ = sec.to_2D()
            print(f"  09 Stand @ Z={z_chk:5.1f} ({lbl:16s}):", [(round(float(e.bounds[1, 0] - e.bounds[0, 0]), 2), round(float(e.bounds[1, 1] - e.bounds[0, 1]), 2), round(float(e.area), 1)) for e in p2d.split()])

    print("\n=== 4. PRINT-BED OVERHANG & SUPPORT DIAGNOSTIC ===")
    for k in ("01A", "01B", "01C", "01E", "01F", "01G", "02A", "02B", "03A", "04A", "05A", "05B", "06", "06B", "08A", "09", "10"):
        tm = load_tm(BDIR / f"{NAMES[k]}.stl")
        nz = tm.face_normals[:, 2]
        ctrs = tm.triangles_center
        ovh = (ctrs[:, 2] > 0.4) & (nz < -math.sin(math.radians(52.0)))
        if ovh.any():
            ovh_z = ctrs[ovh, 2]
            ovh_area = float(tm.area_faces[ovh].sum())
            tot_area = float(tm.area_faces.sum())
            # Also report XY bbox of overhang region!
            ox, oy = ctrs[ovh, 0], ctrs[ovh, 1]
            print(f"  {NAMES[k]:36s}: ovh>52deg={ovh_area:6.1f} mm^2 ({100*ovh_area/tot_area:4.1f}%), Z_bed=[{ovh_z.min():.1f},{ovh_z.max():.1f}], X=[{ox.min():.0f},{ox.max():.0f}], Y=[{oy.min():.0f},{oy.max():.0f}]")
        else:
            print(f"  {NAMES[k]:36s}: ZERO overhangs > 52 deg!")


if __name__ == "__main__":
    main()
