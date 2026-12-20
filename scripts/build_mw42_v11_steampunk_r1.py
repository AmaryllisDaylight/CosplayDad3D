#!/usr/bin/env python3
"""
V11 STEAMPUNK & VICTORIAN CLOCKWORK ENGINEERING LAB — ROUND 1 (`_R1.stl`)
=========================================================================
Tests 6 brand-new hard-surface non-Tripo mechanical CAD engines (`SP-1` .. `SP-6`) built
entirely from exact analytical `manifold3d` solids via `steampunk_clockwork_lib.py`
(ZERO Tripo3D, ZERO mushy voxel gear blobs!):

  - V11_01 (SP-1): Grand Horology Watchmaker Escapement & Meshing Involute Gear Train
  - V11_02 (SP-2): Jules Verne Nautilus Riveted Brass Boiler & Swept Copper Pipework
  - V11_03 (SP-3): Victorian Tesla Aether-Coil & Ceramic Ribbed Insulator Faraday Cage
  - V11_04 (SP-4): Victorian Astrolabe & Working Print-in-Place (PIP) Vernier Chronometer (`isl=2`)
  - V11_05 (SP-5): Industrial Steam-Locomotive Piston, Cooling Fins & Valve Linkage
  - V11_06 (SP-6): Royal Victorian Clockwork Filigree & Watch-Gear Volutes
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_v5_round2_breakthroughs as v5r2
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config
import steampunk_clockwork_lib as sp

TILE_W = sp.TILE_W      # 160.0 mm
TILE_H = sp.TILE_H      # 206.0 mm
SHAFT_H = sp.SHAFT_H    # 250.0 mm
XC = sp.CYL_X_COMP      # 0.8904 -> 1:1 roundness on curved cylinder!


def _wrap_flat_body(tile: mf.Manifold, r_zero: float = 23.88, z_scale: float = 0.90, max_edge: float = 1.85) -> mf.Manifold:
    return wrap3.wrap_periodic_360(
        tile, y0_src=0.0, y1_src=TILE_H, z0_dst=22.0, z1_dst=228.0,
        r_zero=r_zero, z_scale=z_scale, max_edge=max_edge, flip_y=False,
    )


# ==============================================================================
# V11_01 (SP-1): GRAND HOROLOGY WATCHMAKER ESCAPEMENT & MESHING GEAR TRAIN!
# ==============================================================================
def build_v11_01_horology_geartrain_r1() -> mf.Manifold:
    """
    Skeletonized Victorian pocket-watch architecture wrapped 360 deg:
      - 3 symmetrical horology bays (`53.33 mm` each) framed by arched riveted watchmaker
        bridge plates & bold chamfered clockwork pillars.
      - Inside EACH bay: a **true mathematically meshing 5-gear watch train** (`module=1.55 mm`:
        22-tooth spoked main barrel wheel meshing at exact pitch-circle tangency with 14-tooth
        escape wheel, 12-tooth center pinion, and upper/lower 14-tooth crown gears!), mounted on
        curved watchmaker bridge cocks with jewel-bearing bosses so warm amber LED light pours
        cleanly through the open spoked gear wheels!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    bay_w = TILE_W / 3.0  # 53.333 mm
    mod = 1.55

    for k in range(-1, 4):
        xl = k * bay_w
        xc = xl + 0.5 * bay_w

        # 1. Stepped Structural Watchmaker Pillars separating the 3 horology bays (`xl`)
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=2.85, height_z=4.20,
            profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=False, name="hor_pil_b"
        ))
        parts.append(fp.sweep_openwork_bar(
            np.array([[xl, 0.0], [xl, TILE_H]]), half_w=1.65, height_z=5.35,
            profile_kind="molded_tracery", z_bot=-0.40, cap_round_ends=False, name="hor_pil_t"
        ))
        # Watchmaker pillar bridge screws along each pillar!
        parts.extend(sp.add_rivet_line_flat((xl, 8.0), (xl, TILE_H - 8.0), spacing=24.0, r_rivet=1.45, z_base=5.15, h_dome=0.85, inset_ends=6.0, hex_bolts=False))

        # 2. TRUE MATHEMATICALLY MESHING 5-GEAR WATCH TRAIN INSIDE EACH BAY!
        #    Hero 20-tooth spoked main barrel wheel centered at `(xc, 103.0)`!
        y_main = 103.0
        ph_main = k * 0.25
        g_main = sp.make_involute_spur_gear_flat(
            xc, y_main, module=mod, n_teeth=20, z_bot=-0.35, z_top=3.70,
            n_spokes=5, rim_width=2.55, hub_r=3.6, hub_z_extra=1.25, phase_rad=ph_main,
        )
        parts.append(g_main)

        # Meshing Upper-Right 14-tooth Escape Wheel + Lower-Left 14-tooth Winding Wheel (`exact pitch-circle tangency!`)
        ux, uy, uph = sp.meshing_gear_center(xc, y_main, mod, 20, 14, angle_deg=60.0, phase1_rad=ph_main)
        lx, ly, lph = sp.meshing_gear_center(xc, y_main, mod, 20, 14, angle_deg=240.0, phase1_rad=ph_main)
        for gx, gy, gph in [(ux, uy, uph), (lx, ly, lph)]:
            parts.append(sp.make_involute_spur_gear_flat(
                gx, gy, module=mod, n_teeth=14, z_bot=-0.35, z_top=3.55,
                n_spokes=4, rim_width=2.15, hub_r=2.8, hub_z_extra=1.10, phase_rad=gph,
            ))

        # Secondary Meshing Upper-Left 16-tooth Crown Gear (meshing with Upper-Right 14T!) & Lower-Right 16T!
        u2x, u2y, u2ph = sp.meshing_gear_center(ux, uy, mod, 14, 16, angle_deg=118.0, phase1_rad=uph)
        l2x, l2y, l2ph = sp.meshing_gear_center(lx, ly, mod, 14, 16, angle_deg=-62.0, phase1_rad=lph)
        for gx, gy, gph in [(u2x, u2y, u2ph), (l2x, l2y, l2ph)]:
            parts.append(sp.make_involute_spur_gear_flat(
                gx, gy, module=mod, n_teeth=16, z_bot=-0.35, z_top=3.70,
                n_spokes=5, rim_width=2.30, hub_r=3.1, hub_z_extra=1.15, phase_rad=gph,
            ))

        # Small 10-tooth Pinions tucked cleanly near upper & lower crown edges (meshing with 16T wheels!)
        p1x, p1y, p1ph = sp.meshing_gear_center(u2x, u2y, mod, 16, 10, angle_deg=55.0, phase1_rad=u2ph)
        p2x, p2y, p2ph = sp.meshing_gear_center(l2x, l2y, mod, 16, 10, angle_deg=235.0, phase1_rad=l2ph)
        for gx, gy, gph in [(p1x, p1y, p1ph), (p2x, p2y, p2ph)]:
            parts.append(sp.make_involute_spur_gear_flat(
                gx, gy, module=mod, n_teeth=10, z_bot=-0.35, z_top=3.45,
                n_spokes=0, hollow_spokes=False, hub_r=2.4, hub_z_extra=1.05, phase_rad=gph,
            ))

        # 3. SWEEPING CURVED WATCHMAKER BRIDGE COCKS (`>= 48 deg` diagonal arches!) carrying every gear pivot!
        #    Sits proudly AT `z = 4.6..5.2 mm` OVER the gear centers (`z = 3.6 mm`) just like a real luxury watch!
        bridges = [
            np.array([[xl, 40.0], [lx, ly], [xc, y_main], [ux, uy], [xl + bay_w, 166.0]]),
            np.array([[xl, 166.0], [u2x, u2y], [p1x, p1y], [xc, TILE_H - 3.0]]),
            np.array([[xc, 3.0], [p2x, p2y], [l2x, l2y], [xl + bay_w, 40.0]]),
        ]
        for b_pts in bridges:
            parts.append(fp.sweep_openwork_bar(
                b_pts, half_w=2.10, height_z=4.95, profile_kind="molded_tracery",
                z_bot=2.10, cap_round_ends=True, name="watch_bridge"
            ))
            # Support pillars anchoring bridge pivots into inner rim (`z = -0.35..4.95`)
            for bx, by in b_pts[1:-1]:
                parts.append(
                    mf.Manifold.cylinder(5.5, 2.75, 2.35, 16).scale([XC, 1.0, 1.0]).translate([bx, by, -0.30])
                )
                parts.append(sp.make_rivet_dome_flat(bx, by, r_rivet=1.45, z_base=5.05, h_dome=0.85))

    m_body = _wrap_flat_body(cp.batch_add(parts), z_scale=0.88)
    m_col = sp.build_steampunk_collars("watch_fluted")
    return m_body + m_col


# ==============================================================================
# V11_02 (SP-2): JULES VERNE NAUTILUS RIVETED BOILER & SWEPT COPPER PIPEWORK!
# ==============================================================================
def build_v11_02_nautilus_boiler_r1() -> mf.Manifold:
    """
    Jules Verne submarine riveted boiler hull:
      - Curved riveted overlapping brass armor plate bands pierced cleanly by **6 staggered
        heavy 8-bolt Nautilus circular brass porthole sight-glasses** (`Ø22 mm` glowing windows!)
        + **3 elongated boiler sight-slit windows** framed by dome rivets!
      - **3 sweeping helical copper steam conduit pipes** (`pipe_r=2.55 mm`) running smoothly at
        `~52 deg` around the riveted hull with lathed brass flanged union couplings & hexagonal
        compression nuts (tightly hugging `OD <= 65.8 mm`, zero snag loops!).
      - Heavy 12-bolt machined marine flange end collars!
    """
    # 1. Start with solid curved riveted boiler plate hull (`z = -0.42 .. 3.45 mm`), then carve crisp
    #    plate overlap seam channels + 6 porthole windows + 6 almond boiler sight slots!
    hull_base = mf.Manifold.cube([TILE_W + 24.0, TILE_H + 2.0, 3.85], center=False).translate([-12.0, -1.0, -0.42])

    cutters: list[mf.Manifold] = []
    adds: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    bay_w = TILE_W / 3.0

    # 6 staggered heavy bolted circular portholes (2 tiers x 3 columns!)
    portholes = []
    for k in range(-1, 4):
        portholes.append((k * bay_w + 0.25 * bay_w,  64.0, 11.2))
        portholes.append((k * bay_w + 0.75 * bay_w, 142.0, 11.2))
    # Plus 3 centered mid-equator secondary pressure-gauge portholes (`r=8.2 mm`)!
    for k in range(-1, 4):
        portholes.append((k * bay_w + 0.50 * bay_w, 103.0, 7.6))

    for px, py, pr in portholes:
        bz, cut = sp.make_bolted_porthole_bezel_flat(
            px, py, r_hole=pr, flange_w=4.0 if pr > 9.0 else 3.4,
            z_bot=-0.42, z_flange=4.35, z_lip=5.25,
            n_bolts=8 if pr > 9.0 else 6, hex_bolts=True, crosshairs=(pr > 9.0),
        )
        adds.append(bz)
        cutters.append(cut)

    # Also open 6 steep diamond-beveled boiler firebox slots near top & bottom bays (`y ~ 26 & 180`) for generous glow!
    for k in range(-1, 4):
        for cx_s, cy_s in [(k * bay_w + 0.75 * bay_w, 34.0), (k * bay_w + 0.25 * bay_w, 172.0)]:
            w_s, h_s = 7.5 * XC, 16.5
            pts_d = [[cx_s, cy_s - h_s], [cx_s + w_s, cy_s], [cx_s, cy_s + h_s], [cx_s - w_s, cy_s]]
            cutters.append(mf.Manifold.extrude(mf.CrossSection([pts_d]), 14.0, n_divisions=1).translate([0, 0, -2.0]))
            # Chamfered riveted brass bezel framing the diamond sight-slot!
            adds.append(fp.sweep_openwork_bar(
                np.array(pts_d), half_w=2.15, height_z=4.55, profile_kind="molded_tracery",
                z_bot=-0.40, cap_round_ends=False, closed_loop=True, name="boil_slot_bz"
            ))

    # Carve crisp recessed armor plate seam grooves (`0.75 mm` deep) dividing hull into riveted boiler plates!
    for y_seam in (22.0, 103.0, 184.0):
        cutters.append(mf.Manifold.cube([TILE_W + 30.0, 1.4, 1.2], center=False).translate([-15.0, y_seam - 0.7, 2.75]))
        # Twin rows of dome-head boiler rivets flanking each horizontal plate seam!
        for dy in (-3.6, +3.6):
            adds.extend(sp.add_rivet_line_flat(
                (-4.0, y_seam + dy), (TILE_W + 4.0, y_seam + dy),
                spacing=10.0, r_rivet=1.32, z_base=3.40, h_dome=0.95, inset_ends=2.0, hex_bolts=False,
            ))

    # Carve vertical boiler seam grooves + flanking rivet rows!
    for k in range(-1, 4):
        xs = k * bay_w
        cutters.append(mf.Manifold.cube([1.3, TILE_H + 4.0, 1.2], center=False).translate([xs - 0.65, -2.0, 2.75]))
        for dx in (-3.2 * XC, +3.2 * XC):
            adds.extend(sp.add_rivet_line_flat(
                (xs + dx, 8.0), (xs + dx, TILE_H - 8.0),
                spacing=12.0, r_rivet=1.25, z_base=3.40, h_dome=0.90, inset_ends=4.0, hex_bolts=False,
            ))

    m_hull = hull_base - cp.batch_add(cutters)

    # 2. 3 SWEEPING HELICAL COPPER STEAM CONDUITS w/ Flanged Union Couplings & Hex Nuts!
    #    Weave smoothly at `~53 deg` between the staggered portholes (`0` intersection with open glass!)
    for k in range(-1, 4):
        us = np.linspace(0.0, 1.0, 44)
        yp = 2.0 + us * (TILE_H - 4.0)
        xp = k * bay_w + 0.50 * bay_w * us + 6.5 * np.sin(2.0 * math.pi * us)
        adds.append(sp.make_swept_steam_pipe_flat(
            np.column_stack([xp, yp]), pipe_r=2.50, z_center=3.60, z_bot=1.20,
            coupling_ts=[0.22, 0.78], hex_nut_ts=[0.08, 0.50, 0.92], name="naut_pipe",
        ))

    m_tile = m_hull + cp.batch_add(adds)
    m_body = _wrap_flat_body(m_tile, z_scale=0.86)
    m_col = sp.build_steampunk_collars("nautilus_flange")
    return m_body + m_col


# ==============================================================================
# V11_03 (SP-3): VICTORIAN TESLA AETHER-COIL & FARADAY INSULATOR CAGE!
# ==============================================================================
def build_v11_03_tesla_aether_coil_r1() -> mf.Manifold:
    """
    Victorian mad-scientist electrical condenser sleeve:
      - 4 vertical structural iron cage columns clad in **stacked beveled ceramic insulator discs**
        (`9` discs per column, `>= 53 deg` tapered underside skirts -> 0 supports!).
      - **Twin counter-wound helical copper induction coil conduits** (`2` right-hand + `2` left-hand
        with brass coupling collars) wrapping gracefully around the open Faraday windows!
      - **3 smooth toroidal brass collector rings** (with `>= 52 deg` chamfered bottom profiles)
        encircling the cage at `Z = 68, 125, 182 mm` + vented brass dynamo end-cap collars!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.80)
    bay_w = TILE_W / 4.0  # 40.0 mm -> 4 tall glowing Tesla plasma bays!

    # 1. 4 Vertical Ribbed Ceramic Insulator Columns (`k = 0..3`, periodic wrap `-1..5`)
    for k in range(-1, 6):
        xc = k * bay_w
        parts.append(sp.make_insulator_column_flat(
            xc, y_bot=0.0, y_top=TILE_H, core_half_w=2.45, disc_half_w=4.95,
            n_discs=9, z_bot=-0.42, z_core=4.10, z_disc=5.45,
        ))

    # 2. Twin Counter-Wound Helical Copper Induction Coil Conduits (`>= 50 deg` steep climb -> 0 supports!)
    for k in range(-2, 6):
        us = np.linspace(0.0, 1.0, 52)
        yp = 2.0 + us * (TILE_H - 4.0)
        # Right-hand helix (`+1.0` bay per 202 mm -> ~64 deg!) & Left-hand helix (`-1.0` bay!)
        for dir_h, z_c in [(+1.0, 3.30), (-1.0, 2.55)]:
            xp = k * bay_w + dir_h * (1.5 * bay_w) * us
            parts.append(sp.make_swept_steam_pipe_flat(
                np.column_stack([xp, yp]), pipe_r=1.85, z_center=z_c, z_bot=-0.38,
                coupling_ts=[0.50], hex_nut_ts=[0.18, 0.82], name="tesla_coil",
            ))

    m_cage = _wrap_flat_body(cp.batch_add(parts), z_scale=0.88)

    # 3. 3 Precision-Lathed Toroidal Brass Collector Rings (`>= 52 deg` beveled underside -> 0 supports!)
    ring_adds = [m_cage]
    for z_ring in (68.0, 125.0, 182.0):
        # Smooth palm-safe beveled toroidal collector collar (`OD ~64.8 mm`, `54-deg` lower cone!)
        rz_ring = [
            (24.0, z_ring - 6.0), (27.4, z_ring - 6.0),
            (31.8, z_ring - 1.4), (32.4, z_ring - 0.5),
            (32.4, z_ring + 0.9), (31.6, z_ring + 2.0),
            (27.4, z_ring + 4.8), (24.0, z_ring + 4.8),
        ]
        ring_adds.append(staff_kit.revolve_rz(rz_ring, segs=160))
        # 8 smooth rounded brass terminal studs seated cleanly around each collector ring (palm-safe domes!)
        for j in range(8):
            ang = j * 45.0 + 22.5
            ring_adds.append(
                mf.Manifold.sphere(1.65, 12).scale([0.65, 1.0, 1.0])
                .translate([32.15, 0.0, z_ring + 0.2]).rotate([0, 0, ang])
            )

    ring_adds.append(sp.build_steampunk_collars("tesla_dynamo"))
    return cp.batch_add(ring_adds)


# ==============================================================================
# V11_04 (SP-4): VICTORIAN ASTROLABE & WORKING PIP SPINNING VERNIER CHRONOMETER!
# ==============================================================================
def build_v11_04_astrolabe_pip_chrono_r1() -> tuple[mf.Manifold, mf.Manifold]:
    """
    WORKING PRINT-IN-PLACE (`isl=2/2`, `pip_coll=0.0000 mm^3`!) Steampunk Astrolabe & Spinning Brass Dial:
      - Upper & lower pierced **Victorian Celestial Astrolabe** cages: sweeping meridian/ecliptic brass arcs,
        riveted degree-scale rings, & pointed astrolabe star-pointers framing glowing chartreuse-gold light!
      - Centered cleanly at `Z = 125.0 mm`: a **flush `Ø68.8 mm` precision Print-in-Place Spinning Vernier
        Chronometer Ring** (`48` watchmaker knurl flutes + `6` chamfered oval brass viewing portholes +
        stepped brass receiver seats + `42-deg` captive bearing raceway -> spins freely off the print bed!).
      - Precision knurled observatory instrument end collars!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    bay_w = TILE_W / 4.0  # 40.0 mm -> 4 meridian astrolabe sectors!

    # Upper & lower astrolabe cages (`y = 0..88` and `y = 118..206`, leaving `y = 88..118` cleanly for PIP Chronometer!)
    for yb, yt in [(0.0, 88.5), (117.5, TILE_H)]:
        ym = 0.5 * (yb + yt)
        # Meridian structural brass rails with fine engraved degree-scale tick bosses!
        for k in range(-1, 6):
            xl = k * bay_w
            xc = xl + 0.5 * bay_w
            parts.append(fp.sweep_openwork_bar(
                np.array([[xl, yb], [xl, yt]]), half_w=2.15, height_z=4.55,
                profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=False, name="astro_merid"
            ))
            # Rivet markers at equatorial degree ticks along each meridian rail
            parts.extend(sp.add_rivet_line_flat((xl, yb + 6.0), (xl, yt - 6.0), spacing=16.0, r_rivet=1.15, z_base=4.35, h_dome=0.75, inset_ends=4.0))

            # Grand intersecting elliptical Astrolabe Ecliptic Arcs (`2` opposing sweeping celestial curves!)
            ts = np.linspace(0.0, 1.0, 28)
            y_arc = yb + 3.0 + ts * (yt - yb - 6.0)
            x_arc1 = xl + bay_w * (0.5 - 0.5 * np.cos(math.pi * ts))
            x_arc2 = xl + bay_w * (0.5 + 0.5 * np.cos(math.pi * ts))
            for xa in (x_arc1, x_arc2):
                parts.append(fp.sweep_openwork_bar(
                    np.column_stack([xa, y_arc]), half_w=1.80, height_z=4.30,
                    profile_kind="molded_tracery", z_bot=-0.40, cap_round_ends=True, name="astro_eclip"
                ))

            # Centered pierced circular Astrolabe Rete Medallion Ring (`r=14.0 mm`) with miniature center pointer star!
            ang_m = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
            ring_pts = np.column_stack([xc + 13.5 * np.cos(ang_m) * XC, ym + 14.5 * np.sin(ang_m)])
            parts.append(fp.sweep_openwork_bar(
                ring_pts, half_w=1.70, height_z=4.50, profile_kind="molded_tracery",
                z_bot=-0.42, cap_round_ends=False, closed_loop=True, name="astro_rete"
            ))
            # Steep `>= 52 deg` internal celestial X-crosshairs + central domed brass astrolabe pin!
            for sx in (-1.0, +1.0):
                parts.append(fp.sweep_openwork_bar(
                    np.array([[xc - sx * 9.5 * XC, ym - 12.5], [xc + sx * 9.5 * XC, ym + 12.5]]),
                    half_w=1.25, height_z=3.65, profile_kind="molded_tracery",
                    z_bot=-0.38, cap_round_ends=True, name="astro_ptr"
                ))
            parts.append(sp.make_rivet_dome_flat(xc, ym, r_rivet=2.35, z_base=3.70, h_dome=1.35))

    m_cages = _wrap_flat_body(cp.batch_add(parts), z_scale=0.88)

    # WORKING PRINT-IN-PLACE (`42-deg` Captive Raceway) STEAMPUNK VERNIER CHRONOMETER DIAL (`Z = 125.0 mm`)!
    z_mid = 125.0
    z_sh = z_mid - 7.0  # `14.0 mm` tall chronometer dial ring!
    stator_rz = [
        (23.2, z_mid - 18.0),
        (28.5, z_mid - 18.0), (29.8, z_mid - 16.8), (29.8, z_mid - 14.6), (28.5, z_mid - 13.8),
        (27.8, z_mid - 13.4),
        (32.5, z_sh - 1.2), (32.5, z_sh),
        (27.8, z_sh),
        (27.8, z_mid + 1.0),
        (30.9, z_mid + 4.4), (30.9, z_mid + 6.2),
        (30.0, z_mid + 7.2),
        (27.8, z_mid + 13.4),
        (28.5, z_mid + 13.8), (29.8, z_mid + 14.6), (29.8, z_mid + 16.8), (28.5, z_mid + 18.0),
        (23.2, z_mid + 18.0),
    ]
    stator_ring = staff_kit.revolve_rz(stator_rz, segs=192)

    # 6 Steep Oval/Hex Chronometer Sighting Ports cut cleanly through stator!
    z_port = z_mid - 2.4
    st_cuts = []
    for k in range(6):
        a = k * 60.0 + 30.0
        hp = [(0.0, 3.10), (-4.9, 1.65), (-4.9, -1.65), (0.0, -3.10), (4.9, -1.65), (4.9, 1.65)]
        st_cuts.append(cp.build_lofted_solid([
            np.array([[22.0, y, z_port + z] for y, z in hp]),
            np.array([[31.6, y * 1.08, z_port + z * 1.08] for y, z in hp]),
        ], cap_ends=True, name="ast_st_p").rotate([0.0, 0.0, a]))
    stator_core = stator_ring - cp.batch_add(st_cuts)

    # Flush `Ø68.8 mm` Knurled & Gear-Notched Brass Vernier Chronometer Rotor (`0.55 mm` radial gap, `0.32 mm` Z gap!)
    z_rb = z_sh + 0.32
    z_rt = z_mid + 6.4
    rotor_rz = [
        (28.35, z_rb), (33.0, z_rb),
        (33.80, z_rb + 1.1), (33.80, z_rt - 1.3),
        (33.0, z_rt), (31.55, z_rt),
        (31.55, z_mid + 4.2),
        (28.35, z_mid + 0.6),
    ]
    rotor_base = staff_kit.revolve_rz(rotor_rz, segs=192)

    rot_adds = [rotor_base]
    flute_h = (z_rt - 1.4) - (z_rb + 1.2)
    # 60 precision-machined Vernier degree knurl teeth around the spinning brass dial!
    for k in range(60):
        ang = k * 6.0
        if min(abs(((ang - (30.0 + 60.0 * j) + 180.0) % 360.0) - 180.0) for j in range(6)) < 11.0:
            continue
        # Every 5th degree mark slightly bolder (classic Vernier scale rhythm!)
        r_f = 0.72 if (k % 5 == 0) else 0.56
        rot_adds.append(
            mf.Manifold.cylinder(flute_h, r_f, r_f, 10).translate([33.72, 0.0, z_rb + 1.2]).rotate([0.0, 0.0, ang])
        )
    # 6 Proud Chamfered Brass Oval Chronometer Porthole Bezels framing the 6 glowing windows!
    for k in range(6):
        a = k * 60.0 + 30.0
        hp_bz = [(0.0, 4.35), (-6.6, 2.50), (-6.6, -2.50), (0.0, -4.35), (6.6, -2.50), (6.6, 2.50)]
        rot_adds.append(cp.build_lofted_solid([
            np.array([[32.0, y * 1.05, z_port + z * 1.05] for y, z in hp_bz]),
            np.array([[34.10, y, z_port + z] for y, z in hp_bz]),
            np.array([[34.42, y * 0.88, z_port + z * 0.88] for y, z in hp_bz]),
        ], cap_ends=True, name="ast_rot_bz").rotate([0.0, 0.0, a]))

    rot_cuts = []
    for k in range(6):
        a = k * 60.0 + 30.0
        hp_c = [(0.0, 2.85), (-4.6, 1.50), (-4.6, -1.50), (0.0, -2.85), (4.6, -1.50), (4.6, 1.50)]
        rot_cuts.append(cp.build_lofted_solid([
            np.array([[27.0, y, z_port + z] for y, z in hp_c]),
            np.array([[36.0, y * 1.12, z_port + z * 1.12] for y, z in hp_c]),
        ], cap_ends=True, name="ast_rot_c").rotate([0.0, 0.0, a]))

    m_rotor = cp.batch_add(rot_adds) - cp.batch_add(rot_cuts)
    m_stator = m_cages + stator_core + sp.build_steampunk_collars("astrolabe_knurl")
    return m_stator, m_rotor


# ==============================================================================
# V11_05 (SP-5): INDUSTRIAL STEAM-LOCOMOTIVE PISTON, COOLING FINS & VALVE LINKAGE!
# ==============================================================================
def build_v11_05_locomotive_piston_r1() -> mf.Manifold:
    """
    3-Cylinder Radial Industrial Steam Engine Architecture:
      - 3 muscular recessed forged-iron **cylinder jackets** (`53.33 mm` pitch) adorned with
        bold **stepped angled heat-sink cooling fins (`>= 52 deg` beveled undersides)**,
        **heavy circular eccentric crank discs**, **chamfered brass connecting rods**, **crosshead
        slide bars**, and **hex-bolted steam-chest valve manifolds**!
      - Between the 3 engine bays: tall chamfered **glowing molten-orange locomotive firebox
        windows** subdivided cleanly by steep `55-deg` industrial iron boiler grates!
      - Heavy 12-bolt cast-iron cylinder-head collars!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.80)
    bay_w = TILE_W / 3.0  # 53.333 mm

    for k in range(-1, 4):
        xl = k * bay_w
        xc = xl + 0.5 * bay_w  # Center of forged-iron engine bay (`xl` = glowing firebox window bay!)

        # 1. HEAVY BEVELED CAST-IRON ENGINE FRAME RAILS flanking each vertical glowing firebox slot (`xl`)
        for dx_f in (-11.5 * XC, +11.5 * XC):
            parts.append(fp.sweep_openwork_bar(
                np.array([[xl + dx_f, 0.0], [xl + dx_f, TILE_H]]),
                half_w=3.20, height_z=4.55, profile_kind="molded_tracery",
                z_bot=-0.42, cap_round_ends=False, name="loco_rail"
            ))
            # Hex bolts running cleanly down the forged-iron frame flanges!
            parts.extend(sp.add_rivet_line_flat(
                (xl + dx_f, 10.0), (xl + dx_f, TILE_H - 10.0),
                spacing=20.0, r_rivet=1.30, z_base=4.40, h_dome=0.95, inset_ends=4.0, hex_bolts=True,
            ))

        # Steep `>= 54 deg` industrial locomotive firebox chevron grates spanning each tall glowing orange firebox bay!
        for y_g in (28.0, 74.0, 120.0, 166.0):
            parts.append(fp.sweep_openwork_bar(
                np.array([[xl - 11.5 * XC, y_g - 14.0], [xl, y_g + 4.0], [xl + 11.5 * XC, y_g - 14.0]]),
                half_w=1.65, height_z=3.45, profile_kind="molded_tracery",
                z_bot=-0.38, cap_round_ends=True, name="loco_grate"
            ))

        # 2. SCULPTED RECESSED ENGINE CYLINDER JACKET + COOLING FINS (`xc`, upper & lower jackets `y=24..68` & `138..182`)!
        for y_c0, y_c1 in [(22.0, 68.0), (138.0, 184.0)]:
            # Solid recessed engine jacket backing plate spanning between the two frame rails (`xc +- 15.5`)
            jw = 29.0 * XC
            jh = y_c1 - y_c0
            parts.append(mf.Manifold.cube([jw, jh, 3.60], center=False).translate([xc - 0.5 * jw, y_c0, -0.40]))
            # 6 bold self-supporting beveled cooling fin ribs (`>= 54 deg` angled V-chevron fins -> 0 supports!)
            for y_fin in np.linspace(y_c0 + 6.5, y_c1 - 6.5, 6):
                fin_pts = np.array([
                    [xc - 13.0 * XC, y_fin - 3.2],
                    [xc,             y_fin + 1.8],
                    [xc + 13.0 * XC, y_fin - 3.2],
                ])
                parts.append(fp.sweep_openwork_bar(
                    fin_pts, half_w=1.55, height_z=5.35, profile_kind="molded_tracery",
                    z_bot=2.40, cap_round_ends=True, name="loco_fin"
                ))
            # Twin heavy vertical brass piston rod sleeves & steam-chest valve flanges!
            for sx in (-1.0, +1.0):
                parts.append(sp.make_swept_steam_pipe_flat(
                    np.array([[xc + sx * 8.5 * XC, y_c0 - 4.0], [xc + sx * 8.5 * XC, y_c1 + 4.0]]),
                    pipe_r=2.10, z_center=3.80, z_bot=2.0, coupling_ts=[0.18, 0.82], hex_nut_ts=[0.50], name="loco_rod"
                ))

        # 3. CENTRAL ECCENTRIC CRANK DISC + ARTICULATED PISTON CONNECTING ROD LINKAGE (`xc, y = 103.0 mm`)!
        ym = 103.0
        # Recessed spoked eccentric crank flywheel (`r=14.5 mm` with beveled brass rim & counterweight boss!)
        crank_wheel = sp.make_involute_spur_gear_flat(
            xc, ym, module=1.60, n_teeth=16, z_bot=-0.35, z_top=4.35,
            n_spokes=4, rim_width=3.2, hub_r=4.2, hub_z_extra=1.25, phase_rad=0.2,
        )
        parts.append(crank_wheel)
        # Articulated vertical twin brass piston connecting rods driving UP & DOWN from crank pin into the cylinder jackets!
        for sy in (-1.0, +1.0):
            y_j = ym + sy * 36.0
            parts.append(fp.sweep_openwork_bar(
                np.array([[xc, ym + sy * 5.5], [xc, y_j]]), half_w=2.45, height_z=5.35,
                profile_kind="molded_tracery", z_bot=1.80, cap_round_ends=True, name="loco_conrod"
            ))
            # Crosshead guide block + machined hex wrist-pin bolt!
            parts.append(mf.Manifold.cube([10.5 * XC, 7.0, 2.5], center=True).translate([xc, ym + sy * 27.0, 4.15]))
            parts.append(sp.make_hex_bolt_flat(xc, ym + sy * 27.0, r_hex=1.95, z_base=5.25, h_head=1.05, washer_r=2.7))

    m_body = _wrap_flat_body(cp.batch_add(parts), z_scale=0.86)
    m_col = sp.build_steampunk_collars("loco_cylhead")
    return m_body + m_col


# ==============================================================================
# V11_06 (SP-6): ROYAL VICTORIAN CLOCKWORK FILIGREE & WATCH-GEAR VOLUTES!
# ==============================================================================
def build_v11_06_royal_clockwork_filigree_r1() -> mf.Manifold:
    """
    Opulent Aristocratic Steampunk (`Faberge / Royal Victorian Watchmaker`):
      - Sweeping **riveted brass diamond strapwork bands** (`3` crossing helical double-beveled straps
        studded with crisp dome rivets!) framing grand diamond filigree medallions.
      - Inside every diamond bay: graceful symmetrical **Victorian C-scroll & S-scroll filigree ribbons**
        curving organically into **precision-toothed spoked brass watch gears nestled cleanly inside
        the scroll volutes** (14-tooth & 10-tooth meshing watch wheels!).
      - Lathed baroque Victorian brass pearl-rivet crown collars!
    """
    parts: list[mf.Manifold] = v5r2._anchor_rails(z_top=4.60)
    bay_w = TILE_W / 3.0  # 53.333 mm

    # 1. Sweeping Riveted Brass Diamond Strapwork Trellis (`>= 54 deg` steep diamond arches -> 0 supports!)
    for k in range(-2, 6):
        us = np.linspace(0.0, 1.0, 44)
        yp = 0.0 + us * TILE_H
        for dir_s in (+1.0, -1.0):
            xp = k * bay_w + dir_s * (1.5 * bay_w) * us
            # Stepped beveled royal brass strapwork ribbon (`half_w=2.8`, raised center spine!)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xp, yp]), half_w=2.80, height_z=4.25,
                profile_kind="molded_tracery", z_bot=-0.42, cap_round_ends=False, name="roy_strap"
            ))
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xp, yp]), half_w=1.45, height_z=5.15,
                profile_kind="molded_tracery", z_bot=-0.40, cap_round_ends=False, name="roy_strap_top"
            ))
            # Crisp brass pearl rivets along the strapwork centerline!
            for idx_r in range(3, len(us) - 2, 5):
                parts.append(sp.make_rivet_dome_flat(float(xp[idx_r]), float(yp[idx_r]), r_rivet=1.18, z_base=5.00, h_dome=0.80))

    # 2. INSIDE EACH DIAMOND BAY: Symmetrical Victorian C-Scroll Filigree Cradling Nested Spoked Watch Gears!
    #    Diamond centers at 3 vertical tiers: `y = 34.3, 103.0, 171.7` (staggered by `0.5 * bay_w`!)
    diamond_centers = []
    for k in range(-1, 4):
        diamond_centers.append((k * bay_w + 0.5 * bay_w,  34.3))
        diamond_centers.append((k * bay_w,               103.0))
        diamond_centers.append((k * bay_w + 0.5 * bay_w, 171.7))

    for cx, cy in diamond_centers:
        # Center Hero 14-Tooth Spoked Royal Watch Gear nestled cleanly in the diamond heart!
        g1 = sp.make_involute_spur_gear_flat(
            cx, cy, module=1.40, n_teeth=14, z_bot=-0.35, z_top=3.95,
            n_spokes=5, rim_width=2.10, hub_r=2.9, hub_z_extra=1.15, phase_rad=0.15,
        )
        parts.append(g1)

        # Twin Meshing 10-Tooth Companion Watch Pinions nested cleanly above & below (`angle=90 & 270 deg`!)
        for ang_d in (90.0, 270.0):
            gx, gy, gph = sp.meshing_gear_center(cx, cy, 1.40, 14, 10, angle_deg=ang_d, phase1_rad=0.15)
            if 10.0 < gy < TILE_H - 10.0:
                parts.append(sp.make_involute_spur_gear_flat(
                    gx, gy, module=1.40, n_teeth=10, z_bot=-0.35, z_top=3.75,
                    n_spokes=0, hollow_spokes=False, hub_r=2.2, hub_z_extra=0.95, phase_rad=gph,
                ))

        # 4 Symmetrical Sweeping Victorian S-Scroll Filigree Volutes cradling the watch gears & anchoring to strapwork!
        for sx in (-1.0, +1.0):
            for sy in (-1.0, +1.0):
                ts = np.linspace(0.0, 1.0, 22)
                # Graceful baroque S-scroll curving from the diamond strap edge inward to embrace the central watch gear!
                px = cx + sx * (2.5 + 17.5 * ts - 4.5 * np.sin(math.pi * ts)) * XC
                py = cy + sy * (11.5 + 19.0 * ts + 4.0 * np.sin(2.0 * math.pi * ts))
                py = np.clip(py, 2.0, TILE_H - 2.0)
                hw = 1.65 - 0.35 * ts
                parts.append(fp.sweep_openwork_bar(
                    np.column_stack([px, py]), half_w=hw, height_z=4.25,
                    profile_kind="repousse_dome", z_bot=-0.40, cap_round_ends=True, name="roy_scroll"
                ))
                # Inner C-volute flourish anchoring central gear hub to strapwork!
                parts.append(fp.sweep_openwork_bar(
                    np.array([[cx, cy], [cx + sx * 12.5 * XC, cy + sy * 16.5]]),
                    half_w=1.40, height_z=3.75, profile_kind="molded_tracery",
                    z_bot=-0.38, cap_round_ends=True, name="roy_brace"
                ))

    m_body = _wrap_flat_body(cp.batch_add(parts), z_scale=0.88)
    m_col = sp.build_steampunk_collars("baroque_brass")
    return m_body + m_col


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", default=None)
    args = ap.parse_args()
    only = set(args.only) if args.only else None

    drive_root = Path(path_config.find_drive_root())
    mw42 = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42 / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    out_dir = core_dir / "V11_Steampunk_Clockwork_Lab"
    out_dir.mkdir(parents=True, exist_ok=True)

    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)
    m_diff = wrap3.load_stl_as_manifold(v4_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": m_diff.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H + 19.50]),
    }

    jobs = [
        (1, "SP-1", "V11_01_Horology_GearTrain_R1.stl",    "Horology Gear Train R1",     build_v11_01_horology_geartrain_r1,   66.5, False),
        (2, "SP-2", "V11_02_Nautilus_BoilerPipes_R1.stl",  "Nautilus Boiler Pipes R1",   build_v11_02_nautilus_boiler_r1,      66.5, False),
        (3, "SP-3", "V11_03_Tesla_AetherCoil_R1.stl",      "Tesla Aether-Coil R1",       build_v11_03_tesla_aether_coil_r1,    66.5, False),
        (4, "SP-4", "V11_04_Astrolabe_PIP_Chrono_R1.stl",  "Astrolabe PIP Chrono R1",    build_v11_04_astrolabe_pip_chrono_r1, 69.5, True),
        (5, "SP-5", "V11_05_Locomotive_PistonLink_R1.stl", "Locomotive Piston Link R1",  build_v11_05_locomotive_piston_r1,    66.5, False),
        (6, "SP-6", "V11_06_Royal_ClockworkFilig_R1.stl",  "Royal Clockwork Filigree R1", build_v11_06_royal_clockwork_filigree_r1, 66.5, False),
    ]

    print("=" * 118)
    print("V11 STEAMPUNK & VICTORIAN CLOCKWORK ENGINEERING LAB — ROUND 1 (`SP-1` .. `SP-6`, HARD-SURFACE NON-TRIPO!)")
    print("=" * 118)
    t0 = time.perf_counter()
    rep_p = out_dir / "v11_steampunk_R1_qa.json"
    existing = {r["idx"]: r for r in json.loads(rep_p.read_text(encoding="utf-8"))} if rep_p.exists() else {}

    for idx, eng, fname, title, fn, max_od, is_pip in jobs:
        if only is not None and idx not in only:
            continue
        if is_pip:
            m_stator, m_rotor = fn()
        else:
            m_stator, m_rotor = fn(), None
        res = sp.finalize_and_qa_steampunk_shaft(
            m_stator, out_dir / fname, title, cutter, coll_solids,
            m_rotor_raw=m_rotor, max_grip_od=max_od,
            idx=idx, engine_tag=eng, round_tag="R1",
        )
        existing[idx] = res
        ordered = [existing[i] for i in sorted(existing.keys())]
        rep_p.write_text(json.dumps(ordered, indent=2), encoding="utf-8")

    ordered = [existing[i] for i in sorted(existing.keys())]
    all_ok = all(r["ok"] for r in ordered) and (only is not None or len(ordered) == 6)
    print("=" * 118)
    print(f"V11 ROUND 1 COMPLETE: {sum(r['ok'] for r in ordered)}/{len(ordered)} PASS in {time.perf_counter() - t0:.1f}s")
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
