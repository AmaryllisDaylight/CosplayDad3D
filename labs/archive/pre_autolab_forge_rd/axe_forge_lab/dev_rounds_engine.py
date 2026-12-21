#!/usr/bin/env python3
"""
7-Round Programmatic Cosplay Axe Development Engine (`dev_rounds_engine.py`)
============================================================================
Iteratively pushes zero-Tripo programmatic axe sculpting across 7 visually-audited
rounds (`R01 -> R07`), benchmarking 4 maximally contrasting concept archetypes:
  - B1 vs C01: Gothic Cathedral Reliquary Halberd-Axe (pierced rose tracery / flying buttresses / spire)
  - B2 vs C03: Norse Runic Bearded War Axe (curved S-haft / hollow-ground hammered cheek / runes & weave)
  - B3 vs C05: Clockwork Astrolabe Double-Bit Labrys (symmetric twin crescents / meshing gears / armillary)
  - B4 vs C07: Abyssal Ossuary & Coral Bone-Cleaver (volumetric SDF level_set + Taubin / chipped cleaver)

Every round builds cleanly on the ruthless visual critique of the previous round, promoting
breakthroughs directly into our programmatic Axe Forge SDK for the final 10-Axe Forge!
"""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Tuple

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import clockwork_horology as ck
from cosplaydad.cad.libs import filigree_primitives as fp
from cosplaydad.cad.libs import gothic_cathedral as gc
from cosplaydad.cad.libs import norse_knotwork as nk
from cosplaydad.cad.libs import organic_morphogenesis as om
from cosplaydad.cad.libs import steampunk_clockwork as sp
import axe_archetypes_sdk as sdk
import axe_geometry as ag


# ==============================================================================
# ROUND 01 (BASELINE FOUNDATION): Clean Multi-Zone Axe Silhouettes & Lofts
# ==============================================================================
def build_b1_cathedral_r01() -> mf.Manifold:
    """R01 Baseline for C01 Gothic Cathedral Reliquary Halberd-Axe."""
    # Straight octagonal shaft Z=48..575, simple spire pommel, basic bearded blade & rear spike
    pom = ag.revolve_profile_rz([(0.0, 0.0), (4.5, 10.0), (16.5, 34.0), (15.0, 52.0), (0.0, 52.0)], segs=8)
    haft = ag.AxeHaftCarrier(48.0, 578.0, rx_mid=15.0, ry_mid=13.5).build_haft_manifold(facets=8, n_z=48)
    socket = ag.revolve_profile_rz(
        [(0.0, 448.0), (22.0, 448.0), (24.0, 510.0), (22.0, 565.0), (0.0, 565.0)], segs=8, scale_x=1.15, scale_y=0.95
    )
    crown = ag.build_crown_finial(0.0, 562.0, height=74.0, base_r=14.0, style="gothic_spire")

    # Basic flat-tapered tall cathedral axe blade (`+X`)
    def root_fn(v: float):
        return (12.0, 456.0 + 98.0 * v)

    def edge_fn(v: float):
        ang = -0.68 + 1.36 * v
        return (96.0 + 52.0 * math.cos(ang), 500.0 + 132.0 * math.sin(ang))

    blade, _ = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="lenticular_convex",
        root_ht=14.0, cheek_min_ht=8.0, bevel_shoulder_u=0.82, bevel_shoulder_ht=6.0,
        edge_ht=1.0, nu=24, nv=44,
    )
    # Simple rear poll spike (`-X`)
    poll = ag.revolve_profile_rz([(0.0, 0.0), (12.0, 0.0), (7.5, 44.0), (1.4, 86.0), (0.0, 86.0)], segs=8)
    poll = poll.rotate([0.0, -90.0, 0.0]).translate([-14.0, 0.0, 512.0])
    return ag.batch_union([pom, haft, socket, crown, blade, poll])


def build_b2_norse_bearded_r01() -> mf.Manifold:
    """R01 Baseline for C03 Norse Runic Bearded War Axe."""
    pom = ag.revolve_profile_rz([(0.0, 0.0), (20.0, 12.0), (22.0, 26.0), (17.0, 38.0), (0.0, 38.0)], segs=32, scale_x=1.22, scale_y=0.82)
    haft = ag.AxeHaftCarrier(34.0, 588.0, rx_mid=17.5, ry_mid=12.8).build_haft_manifold(n_theta=48, n_z=48)
    socket = ag.revolve_profile_rz(
        [(0.0, 488.0), (24.0, 488.0), (26.0, 535.0), (24.0, 582.0), (0.0, 582.0)], segs=32, scale_x=1.18, scale_y=0.88
    )

    def root_fn(v: float):
        return (16.0, 498.0 + 76.0 * v)

    def edge_fn(v: float):
        # Asymmetric bearded curve: sweeps well below socket (`Z~392`) up to horn (`Z~612`)
        x = 132.0 + 26.0 * math.sin(math.pi * v)
        z = 394.0 + 216.0 * v
        return (x, z)

    blade, _ = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="lenticular_convex",
        root_ht=15.0, cheek_min_ht=8.5, bevel_shoulder_u=0.80, bevel_shoulder_ht=6.5,
        edge_ht=1.0, nu=24, nv=44,
    )
    poll = ag.revolve_profile_rz([(0.0, 0.0), (14.0, 0.0), (18.0, 36.0), (15.0, 44.0), (0.0, 44.0)], segs=8)
    poll = poll.rotate([0.0, -90.0, 0.0]).translate([-18.0, 0.0, 536.0])
    return ag.batch_union([pom, haft, socket, blade, poll])


def build_b3_clockwork_labrys_r01() -> mf.Manifold:
    """R01 Baseline for C05 Clockwork Astrolabe Double-Bit Labrys."""
    pom = ag.revolve_profile_rz([(0.0, 0.0), (18.0, 20.0), (18.0, 36.0), (14.0, 48.0), (0.0, 48.0)], segs=40)
    haft = ag.AxeHaftCarrier(44.0, 570.0, rx_mid=15.0, ry_mid=15.0).build_haft_manifold(n_theta=48, n_z=48)
    # Central circular clockwork hub drum
    hub = mf.Manifold.cylinder(34.0, 42.0, 42.0, circular_segments=48).rotate([90.0, 0.0, 0.0]).translate([0.0, 17.0, 514.0])
    crown = ag.build_crown_finial(0.0, 554.0, height=62.0, base_r=13.5, style="clockwork_needle")

    def root_fn(v: float):
        return (28.0, 482.0 + 64.0 * v)

    def edge_fn(v: float):
        ang = -0.82 + 1.64 * v
        return (104.0 + 42.0 * math.cos(ang), 514.0 + 116.0 * math.sin(ang))

    blade_r, _ = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="stepped_bevel",
        root_ht=15.0, cheek_min_ht=8.5, bevel_shoulder_u=0.78, bevel_shoulder_ht=7.5,
        edge_ht=1.0, nu=24, nv=44,
    )
    return ag.batch_union([pom, haft, hub, crown, blade_r, ag.mirror_x(blade_r)])


def build_b4_abyssal_bone_r01() -> mf.Manifold:
    """R01 Baseline for C07 Abyssal Ossuary & Coral Bone-Cleaver."""
    # Simple curved bone shaft + basic cleaver blade + hooked bone rear claw
    def curve_x(s):
        return -14.0 * np.sin(math.pi * s) + 6.0 * (s ** 2)

    haft_c = ag.AxeHaftCarrier(30.0, 580.0, rx_mid=16.5, ry_mid=14.0, curve_x_fn=curve_x)
    haft = haft_c.build_haft_manifold(n_theta=48, n_z=52, grip_rib_count=12, grip_rib_depth=1.8)
    pom = mf.Manifold.sphere(22.0, circular_segments=24).scale([1.1, 0.9, 1.35]).translate([0.0, 0.0, 26.0])
    cx_h = float(curve_x(0.88))
    socket = mf.Manifold.sphere(34.0, circular_segments=28).scale([1.25, 0.92, 1.55]).translate([cx_h, 0.0, 520.0])

    def root_fn(v: float):
        return (cx_h + 14.0, 444.0 + 146.0 * v)

    def edge_fn(v: float):
        x = cx_h + 124.0 + 28.0 * math.sin(math.pi * (0.15 + 0.85 * v))
        z = 408.0 + 204.0 * v
        return (x, z)

    blade, _ = ag.build_sculpted_axe_blade(
        root_fn, edge_fn, profile_kind="cleaver_chisel",
        root_ht=15.5, cheek_min_ht=8.0, bevel_shoulder_u=0.76, bevel_shoulder_ht=7.2,
        edge_ht=1.0, nu=24, nv=44,
    )
    claw = ag.build_beak_spike_poll(cx_h - 14.0, 535.0, length_x=78.0, drop_z=-36.0, base_hw=13.0, base_hh=10.5, profile="bone_rib")
    return ag.batch_union([pom, haft, socket, blade, claw])


# ==============================================================================
# SHARED PARAMETRIC GEOMETRY RECIPES (REFINED ACROSS R02 -> R07)
# ==============================================================================
def _b1_cathedral_blade(
    z_eye: float = 528.0,
    nu: int = 40,
    nv: int = 68,
) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """Sweeping deep-waisted Gothic Cathedral crescent halberd blade facing -X (matching C01!)."""
    def root_fn(v: float):
        # Compact forged socket neck (`Z = z_eye - 36 .. z_eye + 36`)
        return (-12.0, (z_eye - 36.0) + 72.0 * v)

    def edge_fn(v: float):
        # Tall heroic sweeping crescent cutting edge (`Z = z_eye - 128 .. z_eye + 124`, span `-152 mm`!)
        ang = -0.76 + 1.52 * v
        x = -92.0 - 58.0 * math.cos(ang)
        z = z_eye - 2.0 + 178.0 * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        # Dramatic concave Gothic waist pinching upper & lower profiles inward around u=0.35!
        waist = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -34.0 * waist)

    return ag.build_sculpted_axe_blade(
        root_fn, edge_fn,
        profile_kind="stepped_bevel",
        root_ht=15.5, cheek_min_ht=6.0,
        bevel_shoulder_u=0.73, bevel_shoulder_ht=8.2,
        edge_ht=1.0, bow_fn=bow_fn, nu=nu, nv=nv, spine_bevel_drop=0.30,
        name="b1_cathedral_blade",
    )


def _b2_norse_haft_carrier() -> ag.AxeHaftCarrier:
    """Authentic ergonomic Nordic S-curved ash battle-axe haft (sweeping forward at eye & grip, matching C03!)."""
    def curve_x(s):
        # S-curve matching C03: lower pommel sweeps slightly -X (under blade), mid belly curves +X, top neck curves -X into eye!
        return -14.0 * np.sin(2.0 * math.pi * (s - 0.08)) + 8.0 * np.sin(math.pi * s) - 6.0 * (1.0 - s) ** 2

    def rx_fn(s):
        # Slightly thicker grip belly near bottom (`s~0.18`), sleek slender upper waist (`s~0.68`), flared eye seat (`s>0.86`)
        return 17.5 + 3.2 * np.exp(-((s - 0.16) / 0.14) ** 2) - 2.2 * np.exp(-((s - 0.66) / 0.16) ** 2) + 3.5 * np.clip((s - 0.84) / 0.16, 0.0, 1.0)

    def ry_fn(s):
        return 12.6 + 2.0 * np.exp(-((s - 0.16) / 0.14) ** 2) - 1.4 * np.exp(-((s - 0.66) / 0.16) ** 2) + 2.4 * np.clip((s - 0.84) / 0.16, 0.0, 1.0)

    return ag.AxeHaftCarrier(38.0, 594.0, rx_fn=rx_fn, ry_fn=ry_fn, curve_x_fn=curve_x)


def _b2_norse_blade(
    cx_eye: float,
    z_eye: float = 548.0,
    nu: int = 42,
    nv: int = 72,
) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """Authentic sweeping Viking Skeggox bearded blade facing -X with concave throat & hardened-bit lip!"""
    def root_fn(v: float):
        return (cx_eye - 16.0, (z_eye - 28.0) + 56.0 * v)

    def edge_fn(v: float):
        # Deep sweeping lower beard (`Z ~ z_eye - 142`) curving up to proud upper horn (`Z ~ z_eye + 54`)!
        ang = -0.82 + 1.40 * v
        x = cx_eye - 104.0 - 52.0 * math.cos(ang)
        z = (z_eye - 44.0) + 132.0 * math.sin(ang) + 8.0 * (v ** 2)
        return (x, z)

    def bow_fn(u: float, v: float):
        # Iconic Viking concave lower throat hooking cleanly under the socket (strong at v=0, gentle at v=1)!
        throat = (1.0 - v) ** 2.2 * math.sin(math.pi * (u ** 0.85))
        upper_scoop = (v ** 2.2) * math.sin(math.pi * u)
        return (10.0 * throat, 46.0 * throat - 10.0 * upper_scoop)

    return ag.build_sculpted_axe_blade(
        root_fn, edge_fn,
        profile_kind="hollow_forged",
        root_ht=16.5, cheek_min_ht=5.6,
        bevel_shoulder_u=0.72, bevel_shoulder_ht=8.8,
        edge_ht=1.0, bow_fn=bow_fn, nu=nu, nv=nv, spine_bevel_drop=0.34,
        name="b2_norse_blade",
    )


def _b3_labrys_blade_half(
    z_eye: float = 520.0,
    nu: int = 40,
    nv: int = 68,
) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """Half (+X) of symmetric deep-horned Clockwork Astrolabe Labrys crescent blade (matching C05!)."""
    def root_fn(v: float):
        return (34.0, (z_eye - 32.0) + 64.0 * v)

    def edge_fn(v: float):
        ang = -0.86 + 1.72 * v
        x = 92.0 + 64.0 * math.cos(ang)
        z = z_eye + 148.0 * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        # Deep symmetrical crescent horn pinch above & below the circular astrolabe!
        waist = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -34.0 * waist)

    return ag.build_sculpted_axe_blade(
        root_fn, edge_fn,
        profile_kind="stepped_bevel",
        root_ht=15.0, cheek_min_ht=5.8,
        bevel_shoulder_u=0.71, bevel_shoulder_ht=8.6,
        edge_ht=1.0, bow_fn=bow_fn, nu=nu, nv=nv, spine_bevel_drop=0.32,
        name="b3_labrys_half",
    )


def _b4_abyssal_haft_carrier() -> ag.AxeHaftCarrier:
    """Organic curved spinal-column bone haft for C07 Abyssal Ossuary Bone-Cleaver."""
    def curve_x(s):
        return 10.0 * np.sin(math.pi * s) - 9.0 * np.sin(2.0 * math.pi * s) * (1.0 - 0.5 * s)

    def rx_fn(s):
        # Flared bulbous lumbar base -> sinuous mid-spine -> broad thoracic socket swell!
        return 15.8 + 4.5 * np.exp(-((s - 0.05) / 0.10) ** 2) + 6.5 * (np.clip((s - 0.72) / 0.28, 0.0, 1.0) ** 1.4)

    def ry_fn(s):
        return 13.5 + 3.2 * np.exp(-((s - 0.05) / 0.10) ** 2) + 4.8 * (np.clip((s - 0.72) / 0.28, 0.0, 1.0) ** 1.4)

    return ag.AxeHaftCarrier(42.0, 578.0, rx_fn=rx_fn, ry_fn=ry_fn, curve_x_fn=curve_x)


def _b4_abyssal_cleaver_blade(
    cx_eye: float,
    z_eye: float = 524.0,
    nu: int = 40,
    nv: int = 72,
) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """Brutal chipped-edge forged bone-cleaver blade facing -X with serrated battle notches!"""
    def root_fn(v: float):
        return (cx_eye - 14.0, (z_eye - 62.0) + 122.0 * v)

    def edge_fn(v: float):
        ang = -0.82 + 1.56 * v
        # Authentic wicked battle-chipped serrated notch bumps along the cleaver cutting arc!
        chip = (
            -5.5 * math.exp(-((v - 0.24) / 0.032) ** 2)
            - 6.5 * math.exp(-((v - 0.56) / 0.035) ** 2)
            - 4.5 * math.exp(-((v - 0.82) / 0.028) ** 2)
            + 4.0 * math.exp(-((v - 0.06) / 0.05) ** 2)
        )
        x = cx_eye - 92.0 - (54.0 + chip) * math.cos(ang)
        z = (z_eye - 10.0) + 154.0 * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        waist = math.sin(math.pi * u) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -24.0 * waist)

    return ag.build_sculpted_axe_blade(
        root_fn, edge_fn,
        profile_kind="cleaver_chisel",
        root_ht=15.0, cheek_min_ht=5.6,
        bevel_shoulder_u=0.73, bevel_shoulder_ht=8.5,
        edge_ht=1.05, bow_fn=bow_fn, nu=nu, nv=nv, spine_bevel_drop=0.35,
        name="b4_abyssal_blade",
    )


# ==============================================================================
# ROUND 02: TRUE 3D HOLLOW-GROUND BLADES, CONCAVE NECKS & CURVED S-HAFTS
# ==============================================================================
def build_b1_cathedral_r02() -> mf.Manifold:
    """R02: Sweeping deep-waisted Gothic crescent blade (-X), cruciform steeple poll (+X), stepped socket."""
    haft_c = ag.AxeHaftCarrier(58.0, 578.0, rx_mid=15.0, ry_mid=13.5)
    haft = haft_c.build_haft_manifold(facets=8, n_z=56)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (2.2, 6.0), (12.0, 26.0), (19.0, 44.0), (16.0, 62.0), (0.0, 62.0)], segs=8)
    socket = ag.build_forged_axe_eye(haft_c, 480.0, 576.0, pad_x=9.0, pad_y=8.5, lugs_height=18.0, style="gothic_octagonal")
    crown = ag.build_crown_finial(0.0, 574.0, height=64.0, base_r=16.5, style="gothic_spire")
    blade, _ = _b1_cathedral_blade(z_eye=528.0)

    # Flanged cruciform Gothic rear steeple spike (+X)
    poll = ag.revolve_profile_rz(
        [(0.0, 0.0), (16.5, 0.0), (18.0, 12.0), (13.0, 24.0), (15.5, 34.0), (9.5, 68.0), (1.4, 114.0), (0.0, 114.0)],
        segs=8, scale_x=1.0, scale_y=0.88,
    ).rotate([0.0, 90.0, 0.0]).translate([18.0, 0.0, 528.0])
    return ag.batch_union([pom, haft, socket, crown, blade, poll])


def build_b2_norse_bearded_r02() -> mf.Manifold:
    """R02: Sweeping Skeggox bearded hollow-ground blade (-X), ergonomic S-curved ash haft, warhammer poll (+X)."""
    haft_c = _b2_norse_haft_carrier()
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=84, grip_z_range=(55.0, 235.0), grip_rib_count=16, grip_rib_depth=1.15)
    cx_p, tilt_p = haft_c.center_and_tilt_deg(42.0)
    pom = ag.revolve_profile_rz(
        [(0.0, 0.0), (18.0, 8.0), (24.0, 24.0), (21.0, 42.0), (0.0, 42.0)], segs=32, scale_x=1.22, scale_y=0.82
    ).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(548.0)
    socket = ag.build_forged_axe_eye(haft_c, 506.0, 588.0, pad_x=10.5, pad_y=9.0, lugs_height=18.0, style="forged_faceted")
    blade, _ = _b2_norse_blade(cx_eye=cx_eye, z_eye=548.0)
    poll = ag.build_warhammer_poll(cx_eye + 18.0, 550.0, length_x=48.0, neck_r=14.0, face_r=21.5, segs=8, add_impact_bosses=False, direction_x=+1.0)
    return ag.batch_union([pom, haft, socket, blade, poll])


def build_b3_clockwork_labrys_r02() -> mf.Manifold:
    """R02: Sweeping deep-horned twin crescent Labrys blades, stepped brass hub, machined haft."""
    haft_c = ag.AxeHaftCarrier(58.0, 560.0, rx_mid=15.5, ry_mid=15.5)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=64, flute_count=12, flute_depth=0.95)
    pom = ag.revolve_profile_rz(
        [(0.0, 0.0), (4.5, 8.0), (22.0, 26.0), (22.0, 42.0), (16.0, 60.0), (0.0, 60.0)], segs=48
    )
    hub = ag.revolve_profile_rz(
        [(0.0, -18.5), (42.0, -18.5), (46.5, -13.0), (46.5, 13.0), (42.0, 18.5), (0.0, 18.5)], segs=64
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 520.0])
    crown = ag.build_crown_finial(0.0, 562.0, height=70.0, base_r=15.0, style="clockwork_needle")
    blade_r, _ = _b3_labrys_blade_half(z_eye=520.0)
    return ag.batch_union([pom, haft, hub, crown, blade_r, ag.mirror_x(blade_r)])


def build_b4_abyssal_bone_r02() -> mf.Manifold:
    """R02: Brutal chipped-edge cleaver (-X), articulated bone-rib spine haft, curved rear bone-talon (+X)."""
    haft_c = _b4_abyssal_haft_carrier()
    haft = haft_c.build_haft_manifold(n_theta=56, n_z=96, grip_z_range=(55.0, 440.0), grip_rib_count=22, grip_rib_depth=2.4)
    cx_p, _ = haft_c.center_and_tilt_deg(44.0)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (14.0, 10.0), (24.0, 24.0), (19.0, 46.0), (0.0, 46.0)], segs=24).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(524.0)
    # Sculpted bone-socket ribs replacing the R01 billiard-ball sphere!
    socket = ag.build_forged_axe_eye(haft_c, 462.0, 578.0, pad_x=11.0, pad_y=10.5, lugs_height=20.0, style="forged_faceted")
    blade, _ = _b4_abyssal_cleaver_blade(cx_eye=cx_eye, z_eye=524.0)
    claw = ag.build_beak_spike_poll(cx_eye + 14.0, 542.0, length_x=96.0, drop_z=-44.0, base_hw=15.0, base_hh=11.5, direction_x=+1.0, profile="bone_rib")
    return ag.batch_union([pom, haft, socket, blade, claw])


# ==============================================================================
# REFINED SHARED HELPERS FOR R03+ (SHARPER SILHOUETTES & STRUCTURAL HARDWARE)
# ==============================================================================
def _b1_cathedral_blade_v2(
    z_eye: float = 528.0,
    nu: int = 44,
    nv: int = 76,
) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """R03+ Sharper sweeping Gothic Cathedral crescent blade (-X) with flared cusped tips & recessed tracery bay."""
    def root_fn(v: float):
        return (-12.0, (z_eye - 34.0) + 68.0 * v)

    def edge_fn(v: float):
        # Taller sweeping crescent arc (`Z = z_eye - 134 .. z_eye + 132`) with crisp recurved horn tips!
        ang = -0.82 + 1.64 * v
        tip_pull = 14.0 * ((2.0 * v - 1.0) ** 4)
        x = -96.0 - 58.0 * math.cos(ang) + tip_pull
        z = z_eye - 2.0 + 182.0 * math.sin(ang)
        return (x, z)

    def bow_fn(u: float, v: float):
        # Deep concave Gothic waist sweeping smoothly into sharp pointed horns!
        waist = math.sin(math.pi * (u ** 0.88)) * ((2.0 * v - 1.0) ** 3)
        return (0.0, -40.0 * waist)

    return ag.build_sculpted_axe_blade(
        root_fn, edge_fn,
        profile_kind="stepped_bevel",
        root_ht=15.5, cheek_min_ht=5.8,
        bevel_shoulder_u=0.75, bevel_shoulder_ht=8.6,
        edge_ht=1.0, bow_fn=bow_fn, nu=nu, nv=nv, spine_bevel_drop=0.28,
        name="b1_cathedral_blade_v2",
    )


def _b1_crocketed_steeple_poll(x_root: float = 16.0, z_eye: float = 528.0, length: float = 122.0) -> mf.Manifold:
    """Architectural Gothic Steeple Rear Poll Spike (+X) with flanged keel ribs & paired crocket barbs!"""
    parts: list[mf.Manifold] = []
    # Main stepped octagonal steeple spike
    core = ag.revolve_profile_rz(
        [
            (0.0, 0.0), (17.5, 0.0), (19.5, 10.0), (14.5, 18.0),
            (17.5, 28.0), (14.0, 38.0), (11.5, 62.0), (7.0, 92.0),
            (1.4, length), (0.0, length),
        ],
        segs=8, scale_x=1.05, scale_y=0.86,
    ).rotate([0.0, 0.0, 22.5]).rotate([0.0, 90.0, 0.0]).translate([x_root, 0.0, z_eye])
    parts.append(core)

    # 4 proud cruciform gothic keel fins along top, bottom, front & back of the steeple!
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang_d)
        sy, sz = math.sin(rad), math.cos(rad)
        pts = np.column_stack([
            x_root + np.linspace(12.0, length * 0.90, 20),
            sy * np.linspace(12.5, 2.2, 20),
            z_eye + sz * np.linspace(14.0, 2.5, 20),
        ])
        parts.append(ag.sweep_3d_sculpted_arm(pts, np.linspace(4.2, 1.2, 20), np.linspace(2.6, 0.9, 20), profile="gothic_keel"))

    # Crisp Gothic crocket barbs bristling along top & bottom ridges (`+Z` and `-Z`)!
    for x_off, z_r, barb_h in ((32.0, 14.5, 11.5), (56.0, 11.5, 9.5), (78.0, 8.5, 7.5)):
        for sgn_z in (+1.0, -1.0):
            barb = mf.Manifold.cylinder(barb_h, 3.6, 0.6, circular_segments=6)
            # Tilt slightly forward/outward like medieval gothic spire crockets
            barb = barb.rotate([0.0, 48.0 if sgn_z > 0 else 132.0, 0.0]).translate([x_root + x_off, 0.0, z_eye + sgn_z * z_r])
            parts.append(barb)
    return ag.batch_union(parts)


def _b2_norse_haft_carrier_v2() -> ag.AxeHaftCarrier:
    """Refined Viking ergonomic S-haft matching C03's taut forward-back-forward posture."""
    def curve_x(s):
        # Sleeker S-curve: slight forward toe at pommel (-5), gentle aft belly (+8.5 at mid), forward lean (-4) at socket!
        return -7.5 * np.sin(2.0 * math.pi * (s - 0.12)) + 3.5 * np.sin(math.pi * s) - 4.0 * ((1.0 - s) ** 2)

    def rx_fn(s):
        return 17.5 + 3.6 * np.exp(-((s - 0.16) / 0.14) ** 2) - 2.4 * np.exp(-((s - 0.68) / 0.16) ** 2) + 4.0 * np.clip((s - 0.85) / 0.15, 0.0, 1.0)

    def ry_fn(s):
        return 12.6 + 2.2 * np.exp(-((s - 0.16) / 0.14) ** 2) - 1.5 * np.exp(-((s - 0.68) / 0.16) ** 2) + 2.8 * np.clip((s - 0.85) / 0.15, 0.0, 1.0)

    return ag.AxeHaftCarrier(40.0, 594.0, rx_fn=rx_fn, ry_fn=ry_fn, curve_x_fn=curve_x)


def _b2_norse_blade_v2(
    cx_eye: float,
    z_eye: float = 550.0,
    nu: int = 44,
    nv: int = 76,
) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """Authentic tightened Viking Skeggox bearded blade (-X) with narrow forged neck & sweeping beard chin!"""
    def root_fn(v: float):
        # Tight narrow Viking neck (`Z = z_eye - 22 .. z_eye + 28`) so the beard flares dramatically!
        return (cx_eye - 15.0, (z_eye - 22.0) + 50.0 * v)

    def edge_fn(v: float):
        ang = -0.84 + 1.38 * v
        # Pointed bearded chin at v=0, proud swept upper horn at v=1!
        x = cx_eye - 108.0 - 54.0 * math.cos(ang)
        z = (z_eye - 48.0) + 134.0 * math.sin(ang) + 12.0 * (v ** 1.8)
        return (x, z)

    def bow_fn(u: float, v: float):
        # Deep iconic concave lower throat hooking cleanly under the eye!
        throat = ((1.0 - v) ** 1.9) * math.sin(math.pi * (u ** 0.78))
        upper_scoop = (v ** 2.2) * math.sin(math.pi * u)
        return (14.0 * throat, 58.0 * throat - 12.0 * upper_scoop)

    return ag.build_sculpted_axe_blade(
        root_fn, edge_fn,
        profile_kind="hollow_forged",
        root_ht=16.5, cheek_min_ht=5.5,
        bevel_shoulder_u=0.73, bevel_shoulder_ht=9.2,
        edge_ht=1.0, bow_fn=bow_fn, nu=nu, nv=nv, spine_bevel_drop=0.34,
        name="b2_norse_blade_v2",
    )


def _b4_ossuary_sdf_socket(
    cx_eye: float,
    z_eye: float = 524.0,
    with_cheek_ribs: bool = True,
) -> mf.Manifold:
    """
    True Volumetric BCC `level_set` + Taubin-faired Abyssal Ossuary Rib-Cage Socket & Hooked
    Bone-Talon Rear Beak! Replaces any smooth metal drum with fused organic anatomy (`C07`!).
    """
    capsules = []
    # Central thoracic vertebral column core gripping the upper haft (`Z = 450..582`)
    capsules.append(((cx_eye, 0.0, 444.0), (cx_eye, 0.0, 578.0), 18.0, 21.0))
    # Dorsal skull-ridge crest arching up over the socket
    crest_pts = ag.sample_bezier_3d([cx_eye - 12.0, 0.0, 566.0], [cx_eye + 4.0, 0.0, 594.0], [cx_eye + 28.0, 0.0, 586.0], [cx_eye + 46.0, 0.0, 562.0], 8)
    for a, b, r0, r1 in zip(crest_pts[:-1], crest_pts[1:], np.linspace(14.0, 10.0, 7), np.linspace(13.0, 8.5, 7)):
        capsules.append((tuple(a), tuple(b), float(r0), float(r1)))

    # Wicked downward-hooking articulated bone-talon beak (`+X` rear poll!)
    beak_pts = ag.sample_bezier_3d([cx_eye + 12.0, 0.0, 558.0], [cx_eye + 58.0, 0.0, 566.0], [cx_eye + 94.0, 0.0, 540.0], [cx_eye + 114.0, 0.0, 488.0], 10)
    r_bk = np.linspace(15.5, 2.8, 10)
    for i in range(9):
        capsules.append((tuple(beak_pts[i]), tuple(beak_pts[i + 1]), float(r_bk[i]), float(r_bk[i + 1])))
    # Twin hooked lower talon sub-barbs under the main beak
    sub_pts = ag.sample_bezier_3d([cx_eye + 16.0, 0.0, 520.0], [cx_eye + 44.0, 0.0, 514.0], [cx_eye + 62.0, 0.0, 494.0], [cx_eye + 70.0, 0.0, 468.0], 6)
    for i in range(5):
        capsules.append((tuple(sub_pts[i]), tuple(sub_pts[i + 1]), float(9.5 - 1.3 * i), float(8.2 - 1.3 * i)))

    # Sweeping bilateral anatomical RIB-ARCHES fanning out of the thoracic spine onto BOTH ±Y cheeks!
    if with_cheek_ribs:
        rib_specs = [
            (564.0, -76.0, 616.0, 16.5, 10.5, 5.2),
            (544.0, -96.0, 576.0, 19.0, 12.0, 5.8),
            (522.0, -104.0, 526.0, 20.5, 12.5, 6.2),
            (498.0, -98.0, 474.0, 19.5, 11.5, 5.8),
            (474.0, -82.0, 424.0, 16.5, 10.0, 5.0),
        ]
        for z0, dx_end, z_end, y_bow, r_root, r_tip in rib_specs:
            for sgn_y in (+1.0, -1.0):
                p0 = [cx_eye + 2.0, sgn_y * 12.0, z0]
                p1 = [cx_eye + 0.34 * dx_end, sgn_y * y_bow, z0 + 0.30 * (z_end - z0) + 6.0]
                p2 = [cx_eye + 0.72 * dx_end, sgn_y * (y_bow * 0.62), z0 + 0.70 * (z_end - z0) + 3.0]
                p3 = [cx_eye + dx_end, sgn_y * 7.2, z_end]
                r_pts = ag.sample_bezier_3d(p0, p1, p2, p3, 6)
                rs = np.linspace(r_root, r_tip, 6)
                for i in range(5):
                    capsules.append((tuple(r_pts[i]), tuple(r_pts[i + 1]), float(rs[i]), float(rs[i + 1])))

    # Sweeping lower tendon collar roots gripping down the upper spine shaft (`Z = 390..470`)!
    for sgn_y in (+1.0, -1.0):
        t_pts = ag.sample_bezier_3d([cx_eye - 6.0, sgn_y * 16.0, 472.0], [cx_eye - 16.0, sgn_y * 19.0, 438.0], [cx_eye - 4.0, sgn_y * 15.0, 404.0], [cx_eye + 4.0, sgn_y * 11.0, 372.0], 6)
        for i in range(5):
            capsules.append((tuple(t_pts[i]), tuple(t_pts[i + 1]), float(8.0 - 0.9 * i), float(7.1 - 0.9 * i)))

    # Deep concave ossuary eye-hollow carvings for dramatic bone shadow contrast
    neg_spheres = [
        ((cx_eye + 26.0, +16.0, 548.0), 10.5),
        ((cx_eye + 26.0, -16.0, 548.0), 10.5),
    ]
    return ag.build_smax_organic_skeleton(
        capsules=capsules,
        neg_spheres=neg_spheres,
        k_blend=6.2,
        edge_length=1.85,
        taubin_steps=12,
        max_tris=120_000,
        ridge_amp=0.85,
        ridge_freq=0.22,
    )


# ==============================================================================
# ROUND 03: SOCKET ARCHITECTURE, LANGETS, FLYING BUTTRESSES, CONDUITS & SDF BONE
# ==============================================================================
def build_b1_cathedral_r03() -> mf.Manifold:
    """R03: Battlement crown, crocketed steeple poll, flying-buttress langets, sharper crescent blade!"""
    haft_c = ag.AxeHaftCarrier(64.0, 576.0, rx_mid=15.0, ry_mid=13.5)
    haft = haft_c.build_haft_manifold(facets=8, n_z=56)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (2.2, 6.0), (14.0, 28.0), (20.5, 48.0), (16.5, 66.0), (0.0, 66.0)], segs=8)
    socket = ag.build_forged_axe_eye(haft_c, 482.0, 574.0, pad_x=10.5, pad_y=9.5, lugs_height=22.0, style="gothic_octagonal")
    crown = sdk.build_cathedral_battlement_crown(0.0, 568.0, rx=25.0, ry=20.0, spire_h=62.0)
    blade, cheek = _b1_cathedral_blade_v2(z_eye=528.0)
    poll = _b1_crocketed_steeple_poll(x_root=18.0, z_eye=528.0, length=122.0)

    # Riveted gothic langets hugging the upper haft + twin detached Gothic flying buttresses!
    langets = ag.build_riveted_langets(haft_c, 360.0, 510.0, strap_half_w=6.8, strap_thick=3.4, n_rivets=4, on_xy_faces="BOTH", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 470.0, height=18.0, radial_pad=4.0, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 355.0, height=16.0, radial_pad=3.6, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 210.0, height=16.0, radial_pad=3.4, style="gothic_octagonal"),
    ])
    # Detached arched flying buttresses bracing lower beard & rear poll down into the Z=422 collar!
    fb_blade = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([-14.0, 0.0, 412.0], [-42.0, 0.0, 434.0], [-56.0, 0.0, 456.0], [-58.0, 0.0, 482.0], 24),
        half_w=np.linspace(4.5, 3.6, 24), half_h=np.linspace(5.2, 4.2, 24), profile="gothic_keel",
    )
    fb_poll = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([14.0, 0.0, 422.0], [38.0, 0.0, 444.0], [48.0, 0.0, 474.0], [48.0, 0.0, 516.0], 24),
        half_w=np.linspace(4.2, 3.4, 24), half_h=np.linspace(4.8, 3.8, 24), profile="gothic_keel",
    )
    return ag.batch_union([pom, haft, socket, crown, blade, poll, langets, collars, fb_blade, fb_poll])


def build_b2_norse_bearded_r03() -> mf.Manifold:
    """R03: Tightened Viking Skeggox throat, forged riveted langets, collared warhammer poll, refined S-haft!"""
    haft_c = _b2_norse_haft_carrier_v2()
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=84, grip_z_range=(55.0, 238.0), grip_rib_count=16, grip_rib_depth=1.2)
    cx_p, tilt_p = haft_c.center_and_tilt_deg(44.0)
    pom = ag.revolve_profile_rz(
        [(0.0, 0.0), (19.0, 8.0), (25.0, 24.0), (22.0, 44.0), (0.0, 44.0)], segs=32, scale_x=1.22, scale_y=0.82
    ).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(550.0)
    socket = ag.build_forged_axe_eye(haft_c, 508.0, 590.0, pad_x=11.5, pad_y=9.5, lugs_height=22.0, style="forged_faceted")
    blade, cheek = _b2_norse_blade_v2(cx_eye=cx_eye, z_eye=550.0)
    poll = ag.build_warhammer_poll(cx_eye + 18.0, 550.0, length_x=48.0, neck_r=14.5, face_r=22.5, segs=8, add_impact_bosses=True, direction_x=+1.0)

    # Forged protective cheek langets running down the curved upper neck + leather-grip boundary collars!
    langets = ag.build_riveted_langets(haft_c, 378.0, 526.0, strap_half_w=7.6, strap_thick=3.4, n_rivets=4, on_xy_faces="Y", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 502.0, height=14.0, radial_pad=3.8, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 242.0, height=14.0, radial_pad=3.2, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 54.0, height=13.0, radial_pad=3.0, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, socket, blade, poll, langets, collars])


def build_b3_clockwork_labrys_r03() -> mf.Manifold:
    """R03: Conformal brass perimeter border ribs on twin crescents, riveted hub ring, external copper conduits!"""
    haft_c = ag.AxeHaftCarrier(64.0, 556.0, rx_mid=15.5, ry_mid=15.5)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=64, flute_count=12, flute_depth=1.05)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (5.0, 9.0), (24.0, 28.0), (24.0, 44.0), (17.0, 66.0), (0.0, 66.0)], segs=48)

    # Stepped circular riveted astrolabe drum (to be pierced open in R04!)
    hub = ag.revolve_profile_rz(
        [(0.0, -19.5), (41.0, -19.5), (47.5, -14.0), (47.5, 14.0), (41.0, 19.5), (0.0, 19.5)], segs=72
    ).rotate([90.0, 0.0, 0.0]).translate([0.0, 0.0, 520.0])
    rivs = []
    for k in range(16):
        a = 2.0 * math.pi * k / 16
        rv = mf.Manifold.sphere(2.5, circular_segments=12).translate([40.0 * math.cos(a), 19.6, 520.0 + 40.0 * math.sin(a)])
        rivs.extend([rv, ag.mirror_y(rv)])

    crown = ag.build_crown_finial(0.0, 566.0, height=74.0, base_r=15.5, style="clockwork_needle")
    blade_r, cheek_r = _b3_labrys_blade_half(z_eye=520.0)

    # Conformal brass shoulder border rib tracing the hardened-bit transition arc on BOTH twin crescents!
    vs_arc = np.linspace(0.04, 0.96, 36)
    arc_pts = np.array([cheek_r.eval_uv_xyz(0.70, float(v))[[0, 2]] for v in vs_arc])
    rib_r = ag.sweep_conformal_cheek_rib(arc_pts, cheek_r, half_w=3.2, half_h=2.5, y_embed=0.35, profile="forged_octagonal", bilateral=True)
    # Upper & lower conformal edge trim moldings framing the recessed cheek panel
    u_edge = np.linspace(0.10, 0.70, 20)
    top_trim = np.array([cheek_r.eval_uv_xyz(float(u), 0.94)[[0, 2]] for u in u_edge])
    bot_trim = np.array([cheek_r.eval_uv_xyz(float(u), 0.06)[[0, 2]] for u in u_edge])
    rib_top = ag.sweep_conformal_cheek_rib(top_trim, cheek_r, half_w=2.8, half_h=2.2, y_embed=0.30, profile="forged_octagonal", bilateral=True)
    rib_bot = ag.sweep_conformal_cheek_rib(bot_trim, cheek_r, half_w=2.8, half_h=2.2, y_embed=0.30, profile="forged_octagonal", bilateral=True)
    side_r = ag.batch_union([blade_r, rib_r, rib_top, rib_bot])

    # Sweeping brass yoke brackets bracing hub down into haft + twin external copper conduits!
    yoke_r = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([16.0, 0.0, 444.0], [34.0, 0.0, 456.0], [42.0, 0.0, 476.0], [42.0, 0.0, 502.0], 22),
        half_w=5.0, half_h=6.5, profile="forged_octagonal",
    )
    conduits = sdk.build_external_conduit_pipes(haft_c, 92.0, 466.0, pipe_r=3.8, radial_off=5.5, clamp_zs=(138.0, 244.0, 350.0, 446.0))
    return ag.batch_union([pom, haft, hub, *rivs, crown, side_r, ag.mirror_x(side_r), yoke_r, ag.mirror_x(yoke_r), conduits])


def build_b4_abyssal_bone_r03() -> mf.Manifold:
    """R03: Volumetric BCC SDF + Taubin Ossuary Rib-Cage Socket & Bone Talon fused to razor-crisp cleaver!"""
    haft_c = _b4_abyssal_haft_carrier()
    haft = haft_c.build_haft_manifold(n_theta=56, n_z=96, grip_z_range=(55.0, 440.0), grip_rib_count=22, grip_rib_depth=2.5)
    cx_p, _ = haft_c.center_and_tilt_deg(44.0)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (15.0, 10.0), (26.0, 26.0), (20.0, 46.0), (0.0, 46.0)], segs=24).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(524.0)

    # Pre-Taubin volumetric organic ossuary rib-cage + hooked rear bone-talon!
    ossuary_socket = _b4_ossuary_sdf_socket(cx_eye=cx_eye, z_eye=524.0, with_cheek_ribs=True)
    # Post-Taubin razor-crisp metallic chipped cleaver blade (zero blurring of cutting bevels!)
    blade, _ = _b4_abyssal_cleaver_blade(cx_eye=cx_eye, z_eye=524.0)
    return ag.batch_union([pom, haft, ossuary_socket, blade])


# ==============================================================================
# ROUND 04: PIERCED OPENWORK WINDOWS, GOTHIC ROSE TRACERY, CLOCKWORK GEAR HUB & RIB VOIDS
# ==============================================================================
def _b1_rose_pierced_blade(z_eye: float = 528.0) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """B1 Cathedral blade pierced with V4 8-petal trefoil Gothic Rose Window + twin lancets + conformal border!"""
    blade, cheek = _b1_cathedral_blade_v2(z_eye=z_eye)
    cx_r, cz_r, r_rose = -78.0, z_eye - 1.0, 31.5

    # Circular beveled rose aperture + flanking pointed-lancet openings
    ths = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
    rose_poly = [(cx_r + (r_rose - 1.5) * math.cos(a), cz_r + (r_rose - 1.5) * math.sin(a)) for a in ths]
    cut_rose, frame_rose = ag.build_pierced_cheek_window(
        rose_poly, cheek, bevel_out=1.6, bevel_y=2.8,
        add_rim_frame=True, rim_hw=3.4, rim_hh=2.8, rim_profile="gothic_keel",
    )

    cutters = [cut_rose]
    frames = [frame_rose]

    # True EmberCore V4 High-Gothic 8-Petal Trefoil Rose Window seated cleanly through BOTH ±Y planes!
    rose_flat = fp.build_cusped_8petal_rose_window(
        0.0, 0.0, outer_r=r_rose * 0.99, z_t1=7.2, z_t2=5.8, z_t3=4.8,
    )
    # Orient flat rose to span Y = -7.2 .. +7.2 cleanly inside the pierced opening (zero float!)
    rose_3d = ag.orient_xy_relief_to_xz_bilateral(rose_flat, cx_r, cz_r, y_offset=-0.25, mirror_both_sides=True)
    frames.append(rose_3d)

    # Twin pointed Gothic lancet windows flanking above & below the rose inside the blade horns!
    for sgn_z in (-1.0, +1.0):
        lx = cx_r - 22.0
        lz = cz_r + sgn_z * 62.0
        rx_l, rz_l = 10.5, 19.5
        t_v = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
        # Tilt lancet slightly to follow the horn flare angle!
        tilt = math.radians(sgn_z * 26.0)
        ct, st = math.cos(tilt), math.sin(tilt)
        poly_l = []
        for a in t_v:
            ux = rx_l * math.sin(a) * (1.0 - 0.24 * abs(math.cos(a)))
            uz = rz_l * math.cos(a)
            poly_l.append((lx + ux * ct - uz * st, lz + ux * st + uz * ct))
        c_l, f_l = ag.build_pierced_cheek_window(
            poly_l, cheek, bevel_out=1.2, bevel_y=2.2,
            add_rim_frame=True, rim_hw=2.4, rim_hh=2.2, rim_profile="gothic_keel",
        )
        cutters.append(c_l)
        frames.append(f_l)

    # Conformal raised gothic border rib framing the outer cutting bevel shoulder (`u = 0.74`)!
    vs_arc = np.linspace(0.03, 0.97, 44)
    sh_pts = np.array([cheek.eval_uv_xyz(0.74, float(v))[[0, 2]] for v in vs_arc])
    frames.append(ag.sweep_conformal_cheek_rib(sh_pts, cheek, half_w=3.2, half_h=2.4, y_embed=0.35, profile="gothic_keel", bilateral=True))

    blade_open = ag.batch_diff(blade, cutters)
    return ag.batch_union([blade_open, *frames]), cheek


def build_b1_cathedral_r04() -> mf.Manifold:
    """R04: Pierced High-Gothic 8-Petal Rose Window + Twin Lancet Windows + Battlement Crown + Buttresses!"""
    haft_c = ag.AxeHaftCarrier(64.0, 576.0, rx_mid=15.0, ry_mid=13.5)
    haft = haft_c.build_haft_manifold(facets=8, n_z=56)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (2.2, 6.0), (14.0, 28.0), (20.5, 48.0), (16.5, 66.0), (0.0, 66.0)], segs=8)
    socket = ag.build_forged_axe_eye(haft_c, 482.0, 574.0, pad_x=10.5, pad_y=9.5, lugs_height=18.0, style="gothic_octagonal")
    crown = sdk.build_cathedral_battlement_crown(0.0, 568.0, rx=25.0, ry=20.0, spire_h=62.0)
    blade_rose, _ = _b1_rose_pierced_blade(z_eye=528.0)
    poll = _b1_crocketed_steeple_poll(x_root=18.0, z_eye=528.0, length=122.0)
    langets = ag.build_riveted_langets(haft_c, 360.0, 510.0, strap_half_w=6.8, strap_thick=3.4, n_rivets=4, on_xy_faces="BOTH", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 470.0, height=18.0, radial_pad=4.0, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 355.0, height=16.0, radial_pad=3.6, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 210.0, height=16.0, radial_pad=3.4, style="gothic_octagonal"),
    ])
    fb_blade = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([-14.0, 0.0, 412.0], [-42.0, 0.0, 434.0], [-56.0, 0.0, 456.0], [-58.0, 0.0, 482.0], 24),
        half_w=np.linspace(4.5, 3.6, 24), half_h=np.linspace(5.2, 4.2, 24), profile="gothic_keel",
    )
    fb_poll = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([14.0, 0.0, 422.0], [38.0, 0.0, 444.0], [48.0, 0.0, 474.0], [48.0, 0.0, 516.0], 24),
        half_w=np.linspace(4.2, 3.4, 24), half_h=np.linspace(4.8, 3.8, 24), profile="gothic_keel",
    )
    return ag.batch_union([pom, haft, socket, crown, blade_rose, poll, langets, collars, fb_blade, fb_poll])


def _b2_norse_forged_eye_clean(haft_c: ag.AxeHaftCarrier, z_bot: float = 510.0, z_top: float = 588.0) -> mf.Manifold:
    """Clean flat-crowned Viking forged iron eye (NO cat-ear top stubs!) w/ flared lower cheek lugs & top wedge boss!"""
    eye = ag.build_forged_axe_eye(haft_c, z_bot, z_top, pad_x=11.5, pad_y=9.8, lugs_height=0.0, style="forged_faceted")
    rx_b, ry_b, cx_b = haft_c.radii_and_cx(np.array([z_bot]))
    cx0 = float(cx_b[0])
    ry0 = float(ry_b[0]) + 8.6
    # Authentic downward-pointing Viking cheek ear-lugs ONLY at the bottom of the eye (matching C03!)
    lug_pts = ag.sample_bezier_3d([cx0, ry0, z_bot + 10.0], [cx0, ry0 + 1.0, z_bot - 8.0], [cx0, ry0 - 1.0, z_bot - 20.0], [cx0, ry0 - 3.2, z_bot - 26.0], 16)
    lug = ag.sweep_3d_sculpted_arm(lug_pts, np.linspace(12.5, 2.4, 16), np.linspace(4.6, 1.5, 16), profile="forged_octagonal", taper_tip=True)
    # Clean flat beveled top eye crown cap (`z_top..z_top+8`)
    rx_t, ry_t, cx_t = haft_c.radii_and_cx(np.array([z_top]))
    cap = ag.revolve_profile_rz(
        [(0.0, z_top - 2.0), (1.02, z_top - 2.0), (1.06, z_top + 2.5), (0.86, z_top + 7.0), (0.0, z_top + 7.0)],
        segs=12, scale_x=float(rx_t[0]) + 10.5, scale_y=float(ry_t[0]) + 8.8,
    ).translate([float(cx_t[0]), 0.0, 0.0])
    return ag.batch_union([eye, lug, ag.mirror_y(lug), cap])


def build_b2_norse_bearded_r04() -> mf.Manifold:
    """R04: Clean flat-crowned Viking eye, framed rune-band cheek border, pierced Nordic teardrop throat accent!"""
    haft_c = _b2_norse_haft_carrier_v2()
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=84, grip_z_range=(55.0, 238.0), grip_rib_count=16, grip_rib_depth=1.25)
    cx_p, _ = haft_c.center_and_tilt_deg(44.0)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (19.0, 8.0), (25.0, 24.0), (22.0, 44.0), (0.0, 44.0)], segs=32, scale_x=1.22, scale_y=0.82).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(550.0)
    socket = _b2_norse_forged_eye_clean(haft_c, 510.0, 588.0)
    blade, cheek = _b2_norse_blade_v2(cx_eye=cx_eye, z_eye=550.0)

    # Conformal raised forged molding ribs bordering the curved Viking rune-band channel (`u = 0.56` & `u = 0.74`)!
    vs_r = np.linspace(0.06, 0.94, 42)
    rib_out = ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.74, float(v))[[0, 2]] for v in vs_r]),
        cheek, half_w=2.4, half_h=1.9, y_embed=0.25, profile="forged_octagonal", bilateral=True,
    )
    rib_in = ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.50, float(v))[[0, 2]] for v in vs_r]),
        cheek, half_w=2.1, half_h=1.65, y_embed=0.22, profile="forged_octagonal", bilateral=True,
    )
    # Pierced authentic historical Danish-style beveled circular-teardrop beard cutout near lower neck!
    p_cut = cheek.eval_uv_xyz(0.30, 0.24)
    ths = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
    cut_poly = [(float(p_cut[0]) + 9.5 * math.cos(a), float(p_cut[2]) + 12.5 * math.sin(a)) for a in ths]
    c_bd, f_bd = ag.build_pierced_cheek_window(cut_poly, cheek, bevel_out=1.3, bevel_y=2.4, add_rim_frame=True, rim_hw=2.5, rim_hh=2.1, rim_profile="forged_octagonal")
    blade = ag.batch_union([ag.batch_diff(blade, [c_bd]), f_bd, rib_out, rib_in])

    poll = ag.build_warhammer_poll(cx_eye + 18.0, 550.0, length_x=48.0, neck_r=14.5, face_r=22.5, segs=8, add_impact_bosses=True, direction_x=+1.0)
    langets = ag.build_riveted_langets(haft_c, 378.0, 526.0, strap_half_w=7.6, strap_thick=3.4, n_rivets=4, on_xy_faces="Y", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 502.0, height=14.0, radial_pad=3.8, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 242.0, height=14.0, radial_pad=3.2, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 54.0, height=13.0, radial_pad=3.0, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, socket, blade, poll, langets, collars])


def _b3_open_astrolabe_labrys_head(z_eye: float = 520.0) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """Pierced central astrolabe horology gear-train + twin pierced crescent Labrys blades!"""
    blade_r, cheek_r = _b3_labrys_blade_half(z_eye=z_eye)

    # Conformal raised brass shoulder & edge trim moldings on blade_r
    vs_arc = np.linspace(0.04, 0.96, 36)
    rib_sh = ag.sweep_conformal_cheek_rib(np.array([cheek_r.eval_uv_xyz(0.70, float(v))[[0, 2]] for v in vs_arc]), cheek_r, 3.2, 2.5, 0.35, "forged_octagonal")
    u_e = np.linspace(0.08, 0.70, 20)
    rib_top = ag.sweep_conformal_cheek_rib(np.array([cheek_r.eval_uv_xyz(float(u), 0.94)[[0, 2]] for u in u_e]), cheek_r, 2.8, 2.2, 0.30, "forged_octagonal")
    rib_bot = ag.sweep_conformal_cheek_rib(np.array([cheek_r.eval_uv_xyz(float(u), 0.06)[[0, 2]] for u in u_e]), cheek_r, 2.8, 2.2, 0.30, "forged_octagonal")

    # Pierced symmetric curved keyhole/crescent window inside the recessed cheek panel (`u in 0.25..0.58`)!
    cut_pts = []
    for v_s in np.linspace(0.28, 0.72, 12):
        p = cheek_r.eval_uv_xyz(0.56, float(v_s))
        cut_pts.append((float(p[0]), float(p[2])))
    for v_s in np.linspace(0.72, 0.28, 12):
        p = cheek_r.eval_uv_xyz(0.28, float(v_s))
        cut_pts.append((float(p[0]), float(p[2])))
    c_win, f_win = ag.build_pierced_cheek_window(cut_pts, cheek_r, bevel_out=1.3, bevel_y=2.4, add_rim_frame=True, rim_hw=2.8, rim_hh=2.3, rim_profile="forged_octagonal")

    # Mount a crisp meshing brass cheek gear peeking inside each pierced blade window!
    p_mid = cheek_r.eval_uv_xyz(0.42, 0.50)
    g_cheek = ag.build_involute_gear_xz(float(p_mid[0]), float(p_mid[2]), 0.0, n_teeth=14, module_mm=1.45, thickness_y=9.0, n_spokes=5, bore_r=2.8)
    axle_c = mf.Manifold.cylinder(13.0, 3.6, 3.6, circular_segments=16).rotate([90.0, 0.0, 0.0]).translate([float(p_mid[0]), 6.5, float(p_mid[2])])
    # Bridge strut anchoring the cheek gear cleanly across the pierced window!
    p_b0 = cheek_r.eval_uv_xyz(0.18, 0.50)
    p_b1 = cheek_r.eval_uv_xyz(0.68, 0.50)
    bridge = ag.sweep_3d_sculpted_arm(np.array([[p_b0[0], 0.0, p_b0[2]], [p_mid[0], 0.0, p_mid[2]], [p_b1[0], 0.0, p_b1[2]]]), 3.0, 3.8, profile="forged_octagonal")

    side_r = ag.batch_union([ag.batch_diff(blade_r, [c_win]), f_win, rib_sh, rib_top, rib_bot, g_cheek, axle_c, bridge])
    twin_blades = ag.batch_union([side_r, ag.mirror_x(side_r)])

    # Pierced central Astrolabe Hub (`cutter` punches cleanly through blades & shaft top, then mounts full gear train!)
    hub_cut, hub_asm = sdk.build_clockwork_astrolabe_hub(0.0, z_eye, outer_r=47.0, inner_r=34.0, half_thick_y=18.0, n_rivets=16)
    head = ag.batch_union([ag.batch_diff(twin_blades, [hub_cut]), hub_asm])
    return head, cheek_r


def build_b3_clockwork_labrys_r04() -> mf.Manifold:
    """R04: Pierced Openwork Clockwork Astrolabe Hub + Twin Cheek Gear Windows + Copper Conduits!"""
    haft_c = ag.AxeHaftCarrier(64.0, 484.0, rx_mid=15.5, ry_mid=15.5)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=64, flute_count=12, flute_depth=1.05)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (5.0, 9.0), (24.0, 28.0), (24.0, 44.0), (17.0, 66.0), (0.0, 66.0)], segs=48)
    head, _ = _b3_open_astrolabe_labrys_head(z_eye=520.0)
    crown = ag.build_crown_finial(0.0, 565.0, height=74.0, base_r=15.5, style="clockwork_needle")
    # Sweeping brass yoke arms & collar connecting haft top (`Z=476`) seamlessly into outer astrolabe bezel!
    yoke_r = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([15.0, 0.0, 442.0], [34.0, 0.0, 454.0], [43.0, 0.0, 476.0], [43.0, 0.0, 502.0], 22),
        half_w=5.2, half_h=6.8, profile="forged_octagonal",
    )
    neck_ring = ag.build_haft_collar(haft_c, 474.0, height=18.0, radial_pad=5.5, style="beaded_molding")
    conduits = sdk.build_external_conduit_pipes(haft_c, 92.0, 466.0, pipe_r=3.8, radial_off=5.5, clamp_zs=(138.0, 244.0, 350.0, 446.0))
    return ag.batch_union([pom, haft, neck_ring, head, crown, yoke_r, ag.mirror_x(yoke_r), conduits])


def _b4_ossuary_sdf_socket_v2(cx_eye: float, z_eye: float = 524.0) -> mf.Manifold:
    """R04+ Smooth fossilized-bone Ossuary Rib-Cage Socket + Raptor-Skull Crest (kills caterpillar bumps!)."""
    capsules = []
    capsules.append(((cx_eye, 0.0, 444.0), (cx_eye, 0.0, 578.0), 17.5, 21.5))
    # Sculpted raptor-skull brow crest arching powerfully over the socket into the hooked rear beak!
    crest_pts = ag.sample_bezier_3d([cx_eye - 16.0, 0.0, 564.0], [cx_eye + 8.0, 0.0, 598.0], [cx_eye + 34.0, 0.0, 588.0], [cx_eye + 54.0, 0.0, 560.0], 8)
    for a, b, r0, r1 in zip(crest_pts[:-1], crest_pts[1:], np.linspace(15.5, 11.5, 7), np.linspace(14.5, 10.0, 7)):
        capsules.append((tuple(a), tuple(b), float(r0), float(r1)))

    beak_pts = ag.sample_bezier_3d([cx_eye + 14.0, 0.0, 560.0], [cx_eye + 62.0, 0.0, 568.0], [cx_eye + 100.0, 0.0, 536.0], [cx_eye + 116.0, 0.0, 480.0], 10)
    r_bk = np.linspace(16.5, 2.6, 10)
    for i in range(9):
        capsules.append((tuple(beak_pts[i]), tuple(beak_pts[i + 1]), float(r_bk[i]), float(r_bk[i + 1])))
    sub_pts = ag.sample_bezier_3d([cx_eye + 16.0, 0.0, 520.0], [cx_eye + 46.0, 0.0, 512.0], [cx_eye + 64.0, 0.0, 490.0], [cx_eye + 72.0, 0.0, 462.0], 6)
    for i in range(5):
        capsules.append((tuple(sub_pts[i]), tuple(sub_pts[i + 1]), float(9.2 - 1.3 * i), float(7.9 - 1.3 * i)))

    # 5 Taut anatomical rib-arches framing the 4 pierced cheek fenestration voids!
    rib_specs = [
        (566.0, -82.0, 622.0, 15.5, 9.8, 5.2),
        (544.0, -104.0, 578.0, 18.0, 11.2, 5.8),
        (522.0, -110.0, 526.0, 19.2, 11.8, 6.2),
        (498.0, -104.0, 472.0, 18.0, 11.0, 5.8),
        (472.0, -86.0, 420.0, 15.5, 9.6, 5.0),
    ]
    for z0, dx_end, z_end, y_bow, r_root, r_tip in rib_specs:
        for sgn_y in (+1.0, -1.0):
            p0 = [cx_eye + 2.0, sgn_y * 12.0, z0]
            p1 = [cx_eye + 0.34 * dx_end, sgn_y * y_bow, z0 + 0.30 * (z_end - z0) + 5.0]
            p2 = [cx_eye + 0.72 * dx_end, sgn_y * (y_bow * 0.62), z0 + 0.70 * (z_end - z0) + 2.5]
            p3 = [cx_eye + dx_end, sgn_y * 7.2, z_end]
            r_pts = ag.sample_bezier_3d(p0, p1, p2, p3, 6)
            rs = np.linspace(r_root, r_tip, 6)
            for i in range(5):
                capsules.append((tuple(r_pts[i]), tuple(r_pts[i + 1]), float(rs[i]), float(rs[i + 1])))

    for sgn_y in (+1.0, -1.0):
        t_pts = ag.sample_bezier_3d([cx_eye - 6.0, sgn_y * 16.0, 472.0], [cx_eye - 16.0, sgn_y * 19.0, 438.0], [cx_eye - 4.0, sgn_y * 15.0, 404.0], [cx_eye + 4.0, sgn_y * 11.0, 372.0], 6)
        for i in range(5):
            capsules.append((tuple(t_pts[i]), tuple(t_pts[i + 1]), float(7.8 - 0.9 * i), float(6.9 - 0.9 * i)))

    neg_spheres = [
        ((cx_eye + 28.0, +16.0, 550.0), 11.2),
        ((cx_eye + 28.0, -16.0, 550.0), 11.2),
    ]
    return ag.build_smax_organic_skeleton(
        capsules=capsules,
        neg_spheres=neg_spheres,
        k_blend=6.0,
        edge_length=1.75,
        taubin_steps=16,
        max_tris=120_000,
        ridge_amp=0.22,
        ridge_freq=0.14,
    )


def _b4_fenestrated_cleaver_blade(cx_eye: float, z_eye: float = 524.0) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """Chipped forged cleaver blade pierced with 4 organic rib-fenestration voids between the bone ribs!"""
    blade, cheek = _b4_abyssal_cleaver_blade(cx_eye=cx_eye, z_eye=z_eye)
    cutters = []
    # 4 elongated organic bone-slit voids tucked cleanly between the 5 rib-arches (`v = 0.16, 0.38, 0.62, 0.84`)!
    for v_c in (0.17, 0.39, 0.61, 0.83):
        p_in = cheek.eval_uv_xyz(0.24, v_c)
        p_out = cheek.eval_uv_xyz(0.60, v_c)
        # Elongated almond fenestration polygon aligned with the radial ray `p_in -> p_out`!
        mid_x, mid_z = 0.5 * (p_in[0] + p_out[0]), 0.5 * (p_in[2] + p_out[2])
        dx, dz = p_out[0] - p_in[0], p_out[2] - p_in[2]
        ln = max(math.hypot(dx, dz), 1.0)
        ux, uz = dx / ln, dz / ln
        px, pz = -uz, ux
        rx_a, rz_a = 0.44 * ln, 8.2
        ths = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
        poly = [
            (mid_x + rx_a * math.cos(a) * ux + rz_a * math.sin(a) * px,
             mid_z + rx_a * math.cos(a) * uz + rz_a * math.sin(a) * pz)
            for a in ths
        ]
        cutters.append(ag.make_beveled_xz_cutter(poly, half_depth_y=36.0, bevel_out=1.6, bevel_y=2.8))
    return ag.batch_diff(blade, cutters), cheek


def build_b4_abyssal_bone_r04() -> mf.Manifold:
    """R04: Smooth fossilized Ossuary SDF rib-cage + 4 pierced bone-rib fenestration voids in cleaver cheek!"""
    haft_c = _b4_abyssal_haft_carrier()
    haft = haft_c.build_haft_manifold(n_theta=56, n_z=96, grip_z_range=(55.0, 440.0), grip_rib_count=22, grip_rib_depth=2.5)
    cx_p, _ = haft_c.center_and_tilt_deg(44.0)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (15.0, 10.0), (26.0, 26.0), (20.0, 46.0), (0.0, 46.0)], segs=24).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(524.0)
    ossuary = _b4_ossuary_sdf_socket_v2(cx_eye=cx_eye, z_eye=524.0)
    blade_fen, _ = _b4_fenestrated_cleaver_blade(cx_eye=cx_eye, z_eye=524.0)
    return ag.batch_union([pom, haft, ossuary, blade_fen])


# ==============================================================================
# ROUND 05: EMBERCORE SDK CONFORMAL CHEEK RELIEF, RUNES, KNOTWORK & CORAL WEBBING
# ==============================================================================
def _b1_crocketed_steeple_poll_v2(x_root: float = 18.0, z_eye: float = 528.0, length: float = 126.0) -> mf.Manifold:
    """R05+ Architectural Gothic Steeple Poll w/ sculpted diamond-faceted Gothic crocket gables & quatrefoil collar!"""
    parts: list[mf.Manifold] = []
    core = ag.revolve_profile_rz(
        [
            (0.0, 0.0), (18.0, 0.0), (20.5, 11.0), (15.0, 19.0),
            (18.5, 29.0), (14.8, 39.0), (12.2, 64.0), (7.4, 96.0),
            (1.4, length), (0.0, length),
        ],
        segs=8, scale_x=1.06, scale_y=0.88,
    ).rotate([0.0, 0.0, 22.5]).rotate([0.0, 90.0, 0.0]).translate([x_root, 0.0, z_eye])
    parts.append(core)

    for ang_d in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang_d)
        sy, sz = math.sin(rad), math.cos(rad)
        pts = np.column_stack([
            x_root + np.linspace(14.0, length * 0.92, 22),
            sy * np.linspace(13.5, 2.2, 22),
            z_eye + sz * np.linspace(15.0, 2.5, 22),
        ])
        parts.append(ag.sweep_3d_sculpted_arm(pts, np.linspace(4.6, 1.2, 22), np.linspace(3.0, 1.0, 22), profile="gothic_keel"))

    # Bold diamond-faceted Gothic crocket gables (replaces thin needle pins!)
    for x_off, z_r, c_len in ((30.0, 14.2, 13.5), (54.0, 11.4, 11.5), (76.0, 8.6, 9.2)):
        for sgn_z in (+1.0, -1.0):
            pts_c = ag.sample_bezier_3d(
                [x_root + x_off - 7.0, 0.0, z_eye + sgn_z * (z_r - 2.0)],
                [x_root + x_off, 0.0, z_eye + sgn_z * (z_r + 0.55 * c_len)],
                [x_root + x_off + 4.5, 0.0, z_eye + sgn_z * (z_r + c_len)],
                [x_root + x_off + 7.5, 0.0, z_eye + sgn_z * (z_r + c_len * 0.92)],
                10,
            )
            parts.append(ag.sweep_3d_sculpted_arm(pts_c, np.linspace(4.5, 1.4, 10), np.linspace(3.6, 1.2, 10), profile="gothic_keel", taper_tip=True))
    return ag.batch_union(parts)


def _b1_rose_pierced_blade_v2(z_eye: float = 528.0) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """R05+ Larger R=35mm High-Gothic 8-Petal Rose + Twin Lancets + Double-Track Gothic Cheek Molding + Spandrel Scrolls!"""
    blade, cheek = _b1_cathedral_blade_v2(z_eye=z_eye)
    cx_r, cz_r, r_rose = -80.0, z_eye - 1.0, 35.0

    ths = np.linspace(0.0, 2.0 * math.pi, 52, endpoint=False)
    rose_poly = [(cx_r + (r_rose - 1.5) * math.cos(a), cz_r + (r_rose - 1.5) * math.sin(a)) for a in ths]
    cut_rose, frame_rose = ag.build_pierced_cheek_window(
        rose_poly, cheek, bevel_out=1.7, bevel_y=3.0,
        add_rim_frame=True, rim_hw=3.8, rim_hh=3.0, rim_profile="gothic_keel",
    )

    cutters = [cut_rose]
    frames = [frame_rose]

    rose_flat = fp.build_cusped_8petal_rose_window(
        0.0, 0.0, outer_r=r_rose * 0.99, z_t1=7.6, z_t2=6.1, z_t3=5.0,
    )
    frames.append(ag.orient_xy_relief_to_xz_bilateral(rose_flat, cx_r, cz_r, y_offset=-0.25, mirror_both_sides=True))

    # Flanking pointed Gothic lancet windows + inner gothic trefoil cusps inside the horns!
    for sgn_z in (-1.0, +1.0):
        lx, lz = cx_r - 24.0, cz_r + sgn_z * 67.0
        rx_l, rz_l = 11.2, 21.0
        t_v = np.linspace(0.0, 2.0 * math.pi, 28, endpoint=False)
        tilt = math.radians(sgn_z * 26.0)
        ct, st = math.cos(tilt), math.sin(tilt)
        poly_l = [(lx + (rx_l * math.sin(a) * (1.0 - 0.24 * abs(math.cos(a)))) * ct - (rz_l * math.cos(a)) * st,
                   lz + (rx_l * math.sin(a) * (1.0 - 0.24 * abs(math.cos(a)))) * st + (rz_l * math.cos(a)) * ct)
                  for a in t_v]
        c_l, f_l = ag.build_pierced_cheek_window(poly_l, cheek, bevel_out=1.2, bevel_y=2.2, add_rim_frame=True, rim_hw=2.6, rim_hh=2.3, rim_profile="gothic_keel")
        cutters.append(c_l)
        frames.append(f_l)

    # Double-track conformal Gothic border moldings framing the gleaming outer cutting bevel!
    vs_arc = np.linspace(0.03, 0.97, 48)
    frames.append(ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.75, float(v))[[0, 2]] for v in vs_arc]),
        cheek, half_w=3.4, half_h=2.5, y_embed=0.35, profile="gothic_keel", bilateral=True,
    ))
    frames.append(ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.67, float(v))[[0, 2]] for v in np.linspace(0.06, 0.94, 42)]),
        cheek, half_w=2.0, half_h=1.6, y_embed=0.25, profile="gothic_keel", bilateral=True,
    ))
    # Conformal pearl milgrain studs nestled between the double-track bevel borders!
    mil_pts = np.array([cheek.eval_uv_xyz(0.71, float(v))[[0, 2]] for v in np.linspace(0.08, 0.92, 24)])
    frames.append(sdk.build_conformal_milgrain_arc(cheek, mil_pts, bead_r=1.8, y_embed=0.20, bilateral=True))

    # Sweeping Gothic spandrel arches hugging the upper & lower concave blade necks into the socket!
    for v_n in (0.08, 0.92):
        neck_pts = np.array([cheek.eval_uv_xyz(float(u), v_n)[[0, 2]] for u in np.linspace(0.04, 0.75, 22)])
        frames.append(ag.sweep_conformal_cheek_rib(neck_pts, cheek, half_w=2.8, half_h=2.3, y_embed=0.30, profile="gothic_keel", bilateral=True))

    blade_open = ag.batch_diff(blade, cutters)
    return ag.batch_union([blade_open, *frames]), cheek


def build_b1_cathedral_r05() -> mf.Manifold:
    """R05: Larger R=35 Rose, Double-Track Milgrain Cheek Molding, Faceted Crocket Steeple, Socket Quatrefoils!"""
    haft_c = ag.AxeHaftCarrier(64.0, 576.0, rx_mid=15.0, ry_mid=13.5)
    haft = haft_c.build_haft_manifold(facets=8, n_z=56)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (2.2, 6.0), (14.0, 28.0), (20.5, 48.0), (16.5, 66.0), (0.0, 66.0)], segs=8)
    socket = ag.build_forged_axe_eye(haft_c, 482.0, 574.0, pad_x=10.5, pad_y=9.5, lugs_height=18.0, style="gothic_octagonal")
    # Embossed Gothic pierced quatrefoil medallion boss proudly on BOTH ±Y socket cheeks!
    q_sock = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=15.0, z_outer=3.6, z_foils=2.8)
    sock_med = ag.orient_xy_relief_to_xz_bilateral(q_sock, 0.0, 528.0, y_offset=22.5, mirror_both_sides=True)

    crown = sdk.build_cathedral_battlement_crown(0.0, 568.0, rx=25.0, ry=20.0, spire_h=64.0)
    blade_rose, _ = _b1_rose_pierced_blade_v2(z_eye=528.0)
    poll = _b1_crocketed_steeple_poll_v2(x_root=18.0, z_eye=528.0, length=126.0)
    langets = ag.build_riveted_langets(haft_c, 360.0, 510.0, strap_half_w=6.8, strap_thick=3.4, n_rivets=4, on_xy_faces="BOTH", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 470.0, height=18.0, radial_pad=4.0, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 355.0, height=16.0, radial_pad=3.6, style="gothic_octagonal"),
        ag.build_haft_collar(haft_c, 210.0, height=16.0, radial_pad=3.4, style="gothic_octagonal"),
    ])
    fb_blade = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([-14.0, 0.0, 412.0], [-42.0, 0.0, 434.0], [-56.0, 0.0, 456.0], [-58.0, 0.0, 482.0], 24),
        half_w=np.linspace(4.5, 3.6, 24), half_h=np.linspace(5.2, 4.2, 24), profile="gothic_keel",
    )
    fb_poll = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([14.0, 0.0, 422.0], [38.0, 0.0, 444.0], [48.0, 0.0, 474.0], [48.0, 0.0, 516.0], 24),
        half_w=np.linspace(4.2, 3.4, 24), half_h=np.linspace(4.8, 3.8, 24), profile="gothic_keel",
    )
    return ag.batch_union([pom, haft, socket, sock_med, crown, blade_rose, poll, langets, collars, fb_blade, fb_poll])


def _b2_norse_embossed_blade(cx_eye: float, z_eye: float = 550.0) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """
    R05+ Authentic Museum Norse Bearded Axe Blade (`C03`!):
      - SOLID powerful forged cheek (ZERO misplaced drill-holes!)
      - Organic Voronoi hammered iron peen dimples inside the concave hollow-ground cheek
      - 8 deep-chiseled Elder Futhark runes arcing cleanly inside the bordered bit-band!
      - True 3D over-under Norse braided cheek borders along top & bottom edges +
        conformal 3D over-under Viking Triquetra embossed onto the flared neck bolster!
    """
    blade, cheek = _b2_norse_blade_v2(cx_eye=cx_eye, z_eye=z_eye)

    # 1. Hammered forge-peen dimple cutters confined cleanly inside the recessed mid-cheek hollow!
    def peen_mask(x: float, z: float) -> bool:
        return (cx_eye - 110.0 < x < cx_eye - 48.0) and (z_eye - 80.0 < z < z_eye + 42.0)

    peen_cut = ag.build_conformal_hammered_dimples(
        cheek, x_range=(cx_eye - 115.0, cx_eye - 44.0), z_range=(z_eye - 85.0, z_eye + 46.0),
        mask_fn=peen_mask, pitch_mm=9.2, dimple_r=3.9, depth_mm=0.95, seed=77,
    )

    # 2. 8 Authentic Chiseled Elder Futhark Runes arcing cleanly inside the curved bit-band (`u = 0.62`)!
    rune_names = list(nk.RUNE_ORDER_12[:8])
    rune_cuts = []
    vs_runes = np.linspace(0.14, 0.86, len(rune_names))
    for rname, vr in zip(rune_names, vs_runes):
        p0 = cheek.eval_uv_xyz(0.62, max(0.02, vr - 0.02))
        p1 = cheek.eval_uv_xyz(0.62, min(0.98, vr + 0.02))
        pm = cheek.eval_uv_xyz(0.62, vr)
        tang_deg = math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0])) - 90.0
        r_flat = nk.make_elder_futhark_rune_flat(
            rname, cx=0.0, cy=0.0, height=13.5, width=8.2, half_w=1.15, z_bot=0.0, z_top=3.2,
        )
        rune_cuts.append(ag.conform_xy_relief_to_cheek(
            r_flat, cheek, float(pm[0]), float(pm[2]),
            rot_xz_deg=tang_deg, y_embed=-1.45, bilateral=True,
        ))

    blade_carved = ag.batch_diff(blade, [peen_cut, *rune_cuts])

    # 3. Conformal forged border rails framing the curved runic arc (`u = 0.51` & `u = 0.73`)!
    vs_r = np.linspace(0.05, 0.95, 44)
    rib_out = ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.73, float(v))[[0, 2]] for v in vs_r]),
        cheek, half_w=2.4, half_h=1.9, y_embed=0.25, profile="forged_octagonal", bilateral=True,
    )
    rib_in = ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.50, float(v))[[0, 2]] for v in vs_r]),
        cheek, half_w=2.1, half_h=1.65, y_embed=0.22, profile="forged_octagonal", bilateral=True,
    )

    # 4. True 3D over-under interwoven Norse braid borders sweeping along upper spine & lower beard throat!
    u_br = np.linspace(0.06, 0.68, 48)
    braid_top = sdk.build_norse_braided_cheek_border(
        cheek, np.array([cheek.eval_uv_xyz(float(u), 0.87)[[0, 2]] for u in u_br]),
        amp_perp=3.2, n_waves=4.5, ribbon_hw=1.7, ribbon_hh=1.55, over_under_dy=0.65,
    )
    braid_bot = sdk.build_norse_braided_cheek_border(
        cheek, np.array([cheek.eval_uv_xyz(float(u), 0.14)[[0, 2]] for u in u_br]),
        amp_perp=3.2, n_waves=4.5, ribbon_hw=1.7, ribbon_hh=1.55, over_under_dy=0.65,
    )

    # 5. Conformal 3D over-under Viking Pointed Vesica Triquetra embossed on the flared socket neck cheek!
    p_tr = cheek.eval_uv_xyz(0.24, 0.52)
    tri_flat = nk.make_pointed_vesica_triquetra_flat(
        0.0, 0.0, radius=18.5, z_mid=2.6, z_amp=1.1, half_w=2.0, half_thick=1.6, include_ring=True, rot_deg=180.0,
    ).scale([1.0 / nk.XC, 1.0, 1.0])
    tri_conf = ag.conform_xy_relief_to_cheek(tri_flat, cheek, float(p_tr[0]), float(p_tr[2]), y_embed=-0.95, bilateral=True)

    return ag.batch_union([blade_carved, rib_out, rib_in, braid_top, braid_bot, tri_conf]), cheek


def build_b2_norse_bearded_r05() -> mf.Manifold:
    """R05: Hammered Cheek, 8 Chiseled Elder Futhark Runes, 3D Over-Under Norse Braids & Triquetra Bolster!"""
    haft_c = _b2_norse_haft_carrier_v2()
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=84, grip_z_range=(55.0, 238.0), grip_rib_count=16, grip_rib_depth=1.25)
    cx_p, _ = haft_c.center_and_tilt_deg(44.0)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (19.0, 8.0), (25.0, 24.0), (22.0, 44.0), (0.0, 44.0)], segs=32, scale_x=1.22, scale_y=0.82).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(550.0)
    socket = _b2_norse_forged_eye_clean(haft_c, 510.0, 588.0)
    blade_norse, _ = _b2_norse_embossed_blade(cx_eye=cx_eye, z_eye=550.0)
    poll = ag.build_warhammer_poll(cx_eye + 18.0, 550.0, length_x=48.0, neck_r=14.5, face_r=22.5, segs=8, add_impact_bosses=True, direction_x=+1.0)
    langets = ag.build_riveted_langets(haft_c, 378.0, 526.0, strap_half_w=7.6, strap_thick=3.4, n_rivets=4, on_xy_faces="Y", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 502.0, height=14.0, radial_pad=3.8, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 242.0, height=14.0, radial_pad=3.2, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 54.0, height=13.0, radial_pad=3.0, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, socket, blade_norse, poll, langets, collars])


def _b3_enriched_labrys_head(z_eye: float = 520.0) -> mf.Manifold:
    """R05+ Clockwork Labrys Head w/ 36 conformal cheek rivets, horology balance-cock bridge & compass dial ticks!"""
    head, cheek_r = _b3_open_astrolabe_labrys_head(z_eye=z_eye)
    extras: list[mf.Manifold] = []

    # 1. Conformal brass rivet rows marching along the curved shoulder frame of BOTH twin blades!
    rv_pts = np.array([cheek_r.eval_uv_xyz(0.70, float(v))[[0, 2]] for v in np.linspace(0.08, 0.92, 14)])
    rv_r = sdk.build_conformal_milgrain_arc(cheek_r, rv_pts, bead_r=2.1, y_embed=1.45, bilateral=True)
    # Curved baroque filigree C-scroll ribs hugging the upper & lower horn cheeks!
    for v_h in (0.14, 0.86):
        h_pts = np.array([cheek_r.eval_uv_xyz(float(u), v_h)[[0, 2]] for u in np.linspace(0.18, 0.66, 18)])
        extras.append(ag.sweep_conformal_cheek_rib(h_pts, cheek_r, half_w=2.2, half_h=1.8, y_embed=0.35, profile="gothic_keel", taper_both=True))
    extras.append(rv_r)
    side_extras = ag.batch_union(extras)

    # 2. Asymmetric Watchmaker Balance-Cock Arch Bridge & Engraved Compass Bezel Notches on Central Astrolabe!
    bc_pts = ag.sample_bezier_3d([-36.0, 14.5, z_eye - 18.0], [-14.0, 17.0, z_eye + 10.0], [14.0, 17.0, z_eye + 10.0], [36.0, 14.5, z_eye - 18.0], 28)
    bc_r = ag.sweep_3d_sculpted_arm(bc_pts, np.linspace(3.0, 3.0, 28) * (1.0 + 0.35 * np.sin(np.linspace(0, math.pi, 28))), 2.6, profile="forged_octagonal")
    # 24 radial vernier compass degree notches around the outer brass astrolabe rim!
    ticks = []
    for k in range(24):
        ang = 2.0 * math.pi * k / 24
        tx, tz = 46.8 * math.cos(ang), z_eye + 46.8 * math.sin(ang)
        t_bar = mf.Manifold.cube([3.2, 24.0, 1.8], center=True).rotate([0.0, math.degrees(ang), 0.0]).translate([tx, 0.0, tz])
        ticks.append(t_bar)

    return ag.batch_union([head, side_extras, ag.mirror_x(side_extras), bc_r, ag.mirror_y(bc_r), *ticks])


def build_b3_clockwork_labrys_r05() -> mf.Manifold:
    """R05: Riveted Labrys Cheek Borders, Horn Filigree Scrolls, Watchmaker Balance-Cock & Vernier Ticks!"""
    haft_c = ag.AxeHaftCarrier(64.0, 484.0, rx_mid=15.5, ry_mid=15.5)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=64, flute_count=12, flute_depth=1.05)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (5.0, 9.0), (24.0, 28.0), (24.0, 44.0), (17.0, 66.0), (0.0, 66.0)], segs=48)
    head = _b3_enriched_labrys_head(z_eye=520.0)
    crown = ag.build_crown_finial(0.0, 565.0, height=74.0, base_r=15.5, style="clockwork_needle")
    yoke_r = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([15.0, 0.0, 442.0], [34.0, 0.0, 454.0], [43.0, 0.0, 476.0], [43.0, 0.0, 502.0], 22),
        half_w=5.2, half_h=6.8, profile="forged_octagonal",
    )
    neck_ring = ag.build_haft_collar(haft_c, 474.0, height=18.0, radial_pad=5.5, style="beaded_molding")
    conduits = sdk.build_external_conduit_pipes(haft_c, 92.0, 466.0, pipe_r=3.8, radial_off=5.5, clamp_zs=(138.0, 244.0, 350.0, 446.0))
    return ag.batch_union([pom, haft, neck_ring, head, crown, yoke_r, ag.mirror_x(yoke_r), conduits])


def _b4_ossuary_sdf_socket_v3(cx_eye: float, z_eye: float = 524.0) -> mf.Manifold:
    """
    R05+ Ossuary Rib-Cage & Abyssal Raptor-Skull Socket w/ Transverse Coral Trabecular Webbing!
      - Interlocking transverse bone struts bridging adjacent rib-arches near the blade cheek
      - Sculpted skull brow crest, orbital hollows, jaw-fang beak, & thorny dorsal spines (`C07`!)
    """
    capsules = []
    capsules.append(((cx_eye, 0.0, 440.0), (cx_eye, 0.0, 580.0), 17.5, 22.0))
    # Heavy raptor-skull brow crest + dorsal osteo-spines arching into hooked rear talon
    crest_pts = ag.sample_bezier_3d([cx_eye - 18.0, 0.0, 564.0], [cx_eye + 8.0, 0.0, 602.0], [cx_eye + 36.0, 0.0, 592.0], [cx_eye + 56.0, 0.0, 562.0], 8)
    for a, b, r0, r1 in zip(crest_pts[:-1], crest_pts[1:], np.linspace(16.0, 12.0, 7), np.linspace(15.0, 10.5, 7)):
        capsules.append((tuple(a), tuple(b), float(r0), float(r1)))
    # 3 sharp ossified crown spines flaring off the dorsal skull crest!
    for idx_s in (2, 4, 5):
        ps = crest_pts[idx_s]
        capsules.append((tuple(ps), (float(ps[0] + 10.0), 0.0, float(ps[2] + 22.0)), 6.2, 1.8))

    beak_pts = ag.sample_bezier_3d([cx_eye + 14.0, 0.0, 560.0], [cx_eye + 62.0, 0.0, 568.0], [cx_eye + 102.0, 0.0, 536.0], [cx_eye + 118.0, 0.0, 476.0], 10)
    r_bk = np.linspace(17.5, 2.5, 10)
    for i in range(9):
        capsules.append((tuple(beak_pts[i]), tuple(beak_pts[i + 1]), float(r_bk[i]), float(r_bk[i + 1])))
    # Lower jaw bone spur uniting smoothly into a skull-jaws profile!
    jaw_pts = ag.sample_bezier_3d([cx_eye + 14.0, 0.0, 524.0], [cx_eye + 42.0, 0.0, 518.0], [cx_eye + 66.0, 0.0, 496.0], [cx_eye + 76.0, 0.0, 466.0], 6)
    for i in range(5):
        capsules.append((tuple(jaw_pts[i]), tuple(jaw_pts[i + 1]), float(10.5 - 1.4 * i), float(9.1 - 1.4 * i)))
    # Cheek zygomatic arch connecting brow to jaw cleanly around the orbital eye hollow!
    for sy in (+1.0, -1.0):
        capsules.append(((cx_eye + 12.0, sy * 15.0, 540.0), (cx_eye + 44.0, sy * 12.0, 528.0), 6.2, 5.2))

    # 5 Sweeping anatomical rib-arches + transverse coral/trabecular cross-web struts!
    rib_specs = [
        (566.0, -84.0, 622.0, 15.5, 9.8, 5.2),
        (544.0, -106.0, 578.0, 18.0, 11.2, 5.8),
        (522.0, -112.0, 526.0, 19.2, 11.8, 6.2),
        (498.0, -106.0, 472.0, 18.0, 11.0, 5.8),
        (472.0, -88.0, 420.0, 15.5, 9.6, 5.0),
    ]
    rib_mids = []
    for z0, dx_end, z_end, y_bow, r_root, r_tip in rib_specs:
        mids_lr = {}
        for sgn_y in (+1.0, -1.0):
            p0 = [cx_eye + 2.0, sgn_y * 12.0, z0]
            p1 = [cx_eye + 0.34 * dx_end, sgn_y * y_bow, z0 + 0.30 * (z_end - z0) + 5.0]
            p2 = [cx_eye + 0.72 * dx_end, sgn_y * (y_bow * 0.62), z0 + 0.70 * (z_end - z0) + 2.5]
            p3 = [cx_eye + dx_end, sgn_y * 7.2, z_end]
            r_pts = ag.sample_bezier_3d(p0, p1, p2, p3, 6)
            rs = np.linspace(r_root, r_tip, 6)
            for i in range(5):
                capsules.append((tuple(r_pts[i]), tuple(r_pts[i + 1]), float(rs[i]), float(rs[i + 1])))
            mids_lr[sgn_y] = (tuple(r_pts[2]), tuple(r_pts[4]))
        rib_mids.append(mids_lr)

    # Transverse calcified coral/tendon trabecular bridges lacing adjacent ribs together near the blade seam!
    for idx in range(len(rib_mids) - 1):
        for sgn_y in (+1.0, -1.0):
            a_out, b_out = rib_mids[idx][sgn_y][1], rib_mids[idx + 1][sgn_y][1]
            capsules.append((a_out, b_out, 4.6, 4.6))

    for sgn_y in (+1.0, -1.0):
        t_pts = ag.sample_bezier_3d([cx_eye - 6.0, sgn_y * 16.0, 472.0], [cx_eye - 16.0, sgn_y * 19.0, 438.0], [cx_eye - 4.0, sgn_y * 15.0, 404.0], [cx_eye + 4.0, sgn_y * 11.0, 372.0], 6)
        for i in range(5):
            capsules.append((tuple(t_pts[i]), tuple(t_pts[i + 1]), float(7.8 - 0.9 * i), float(6.9 - 0.9 * i)))

    neg_spheres = [
        ((cx_eye + 28.0, +16.0, 552.0), 11.5),
        ((cx_eye + 28.0, -16.0, 552.0), 11.5),
    ]
    return ag.build_smax_organic_skeleton(
        capsules=capsules,
        neg_spheres=neg_spheres,
        k_blend=6.0,
        edge_length=1.70,
        taubin_steps=16,
        max_tris=125_000,
        ridge_amp=0.22,
        ridge_freq=0.14,
    )


def build_b4_abyssal_bone_r05() -> mf.Manifold:
    """R05: Trabecular Coral Webbed Ossuary Skull-Socket + Forged Battle-Scarred Fenestrated Cleaver!"""
    haft_c = _b4_abyssal_haft_carrier()
    haft = haft_c.build_haft_manifold(n_theta=56, n_z=96, grip_z_range=(55.0, 440.0), grip_rib_count=22, grip_rib_depth=2.5)
    cx_p, _ = haft_c.center_and_tilt_deg(44.0)
    pom = ag.revolve_profile_rz([(0.0, 0.0), (15.0, 10.0), (26.0, 26.0), (20.0, 46.0), (0.0, 46.0)], segs=24).translate([cx_p, 0.0, 0.0])
    cx_eye, _ = haft_c.center_and_tilt_deg(524.0)
    ossuary = _b4_ossuary_sdf_socket_v3(cx_eye=cx_eye, z_eye=524.0)
    blade_fen, cheek = _b4_fenestrated_cleaver_blade(cx_eye=cx_eye, z_eye=524.0)
    # Battle-forged hammer scars across the metallic cleaver band behind the cutting edge!
    scars = ag.build_conformal_hammered_dimples(
        cheek, x_range=(cx_eye - 140.0, cx_eye - 80.0), z_range=(420.0, 620.0),
        pitch_mm=10.5, dimple_r=4.4, depth_mm=1.05, seed=99,
    )
    return ag.batch_union([pom, haft, ossuary, ag.batch_diff(blade_fen, [scars])])


# ==============================================================================
# ROUND 06: HAFT & POMMEL MASTERY (COLONNETTES, DARBOUX WRAPS, ARMILLARY & SPINES!)
# ==============================================================================
def build_b1_cathedral_r06() -> mf.Manifold:
    """R06: Full Clustered Cathedral Colonnette Haft + Monumental Openwork Reliquary Spire Pommel!"""
    haft_c = ag.AxeHaftCarrier(78.0, 576.0, rx_mid=15.5, ry_mid=14.0)
    # Architectural clustered 4-column cathedral pier shaft divided into 3 Gothic bays (`Z = 78..572`)!
    col_haft = sdk.build_clustered_colonnette_haft(
        78.0, 572.0, core_rx=12.4, core_ry=11.4, col_r=5.6, bay_zs=(165.0, 295.0, 422.0),
    )
    # Monumental Openwork 4-Rib Flying-Buttress Gothic Cathedral Lantern Spire Pommel (`Z = 0..84`)!
    pom = ag.build_cathedral_spire_pommel(x_center=0.0, z_top=84.0, base_rx=22.5, base_ry=18.5, openwork=True)
    socket = ag.build_forged_axe_eye(haft_c, 482.0, 574.0, pad_x=11.5, pad_y=10.5, lugs_height=18.0, style="gothic_octagonal")
    q_sock = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=15.5, z_outer=3.8, z_foils=2.8)
    sock_med = ag.orient_xy_relief_to_xz_bilateral(q_sock, 0.0, 528.0, y_offset=23.6, mirror_both_sides=True)
    crown = sdk.build_cathedral_battlement_crown(0.0, 568.0, rx=26.0, ry=21.0, spire_h=64.0)
    blade_rose, _ = _b1_rose_pierced_blade_v2(z_eye=528.0)
    poll = _b1_crocketed_steeple_poll_v2(x_root=18.0, z_eye=528.0, length=126.0)

    # Upper bay gothic cornice + detached flying buttresses tying blade & poll cleanly into Z=422 cornice!
    collar_top = ag.build_haft_collar(haft_c, 474.0, height=18.0, radial_pad=5.8, style="gothic_octagonal")
    fb_blade = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([-16.0, 0.0, 422.0], [-44.0, 0.0, 440.0], [-58.0, 0.0, 460.0], [-60.0, 0.0, 484.0], 24),
        half_w=np.linspace(4.8, 3.8, 24), half_h=np.linspace(5.4, 4.4, 24), profile="gothic_keel",
    )
    fb_poll = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([16.0, 0.0, 424.0], [40.0, 0.0, 446.0], [50.0, 0.0, 476.0], [50.0, 0.0, 516.0], 24),
        half_w=np.linspace(4.4, 3.6, 24), half_h=np.linspace(5.0, 4.0, 24), profile="gothic_keel",
    )
    return ag.batch_union([pom, col_haft, socket, sock_med, crown, blade_rose, poll, collar_top, fb_blade, fb_poll])


def _b2_norse_embossed_blade_v2(cx_eye: float, z_eye: float = 550.0) -> Tuple[mf.Manifold, ag.BladeCheekSurface]:
    """R06+ Refined Norse blade: zero Triquetra/braid overlap + crisp deep-chiseled Elder Futhark runes!"""
    blade, cheek = _b2_norse_blade_v2(cx_eye=cx_eye, z_eye=z_eye)

    def peen_mask(x: float, z: float) -> bool:
        return (cx_eye - 110.0 < x < cx_eye - 52.0) and (z_eye - 78.0 < z < z_eye + 40.0)

    peen_cut = ag.build_conformal_hammered_dimples(
        cheek, x_range=(cx_eye - 115.0, cx_eye - 48.0), z_range=(z_eye - 84.0, z_eye + 46.0),
        mask_fn=peen_mask, pitch_mm=9.2, dimple_r=3.8, depth_mm=0.92, seed=77,
    )

    rune_names = list(nk.RUNE_ORDER_12[:8])
    rune_cuts = []
    vs_runes = np.linspace(0.14, 0.86, len(rune_names))
    for rname, vr in zip(rune_names, vs_runes):
        p0 = cheek.eval_uv_xyz(0.62, max(0.02, vr - 0.02))
        p1 = cheek.eval_uv_xyz(0.62, min(0.98, vr + 0.02))
        pm = cheek.eval_uv_xyz(0.62, vr)
        tang_deg = math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0])) - 90.0
        r_flat = nk.make_elder_futhark_rune_flat(
            rname, cx=0.0, cy=0.0, height=13.5, width=8.2, half_w=1.18, z_bot=0.0, z_top=3.2,
        )
        rune_cuts.append(ag.conform_xy_relief_to_cheek(
            r_flat, cheek, float(pm[0]), float(pm[2]),
            rot_xz_deg=tang_deg, y_embed=-1.55, bilateral=True,
        ))

    blade_carved = ag.batch_diff(blade, [peen_cut, *rune_cuts])

    vs_r = np.linspace(0.05, 0.95, 44)
    rib_out = ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.73, float(v))[[0, 2]] for v in vs_r]),
        cheek, half_w=2.4, half_h=1.9, y_embed=0.25, profile="forged_octagonal", bilateral=True,
    )
    rib_in = ag.sweep_conformal_cheek_rib(
        np.array([cheek.eval_uv_xyz(0.50, float(v))[[0, 2]] for v in vs_r]),
        cheek, half_w=2.1, half_h=1.65, y_embed=0.22, profile="forged_octagonal", bilateral=True,
    )

    u_br = np.linspace(0.08, 0.68, 48)
    braid_top = sdk.build_norse_braided_cheek_border(
        cheek, np.array([cheek.eval_uv_xyz(float(u), 0.90)[[0, 2]] for u in u_br]),
        amp_perp=2.9, n_waves=4.5, ribbon_hw=1.6, ribbon_hh=1.45, over_under_dy=0.60,
    )
    braid_bot = sdk.build_norse_braided_cheek_border(
        cheek, np.array([cheek.eval_uv_xyz(float(u), 0.11)[[0, 2]] for u in u_br]),
        amp_perp=2.9, n_waves=4.5, ribbon_hw=1.6, ribbon_hh=1.45, over_under_dy=0.60,
    )

    # Cleanly centered Triquetra inside the flared socket-neck quiet zone (`u=0.26, v=0.54`, ZERO braid collision!)
    p_tr = cheek.eval_uv_xyz(0.26, 0.54)
    tri_flat = nk.make_pointed_vesica_triquetra_flat(
        0.0, 0.0, radius=14.8, z_mid=2.5, z_amp=1.05, half_w=1.8, half_thick=1.5, include_ring=True, rot_deg=180.0,
    ).scale([1.0 / nk.XC, 1.0, 1.0])
    tri_conf = ag.conform_xy_relief_to_cheek(tri_flat, cheek, float(p_tr[0]), float(p_tr[2]), y_embed=-0.90, bilateral=True)

    return ag.batch_union([blade_carved, rib_out, rib_in, braid_top, braid_bot, tri_conf]), cheek


def build_b2_norse_bearded_r06() -> mf.Manifold:
    """R06: Darboux Over-Under Cross-Laced Leather Grip + Faceted 5-Lobe Petersen Viking Pommel!"""
    haft_c = _b2_norse_haft_carrier_v2()
    # Sleek slightly faceted ash shaft (clean wood contrast!) wrapped in Darboux cross-laced grip on Z=58..244!
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=84, flute_count=0, grip_z_range=(58.0, 244.0), grip_rib_count=14, grip_rib_depth=0.65)
    darboux_grip = ag.build_darboux_haft_wrap(
        haft_c, z0=58.0, z1=242.0, n_strands=4, turns=1.75, ribbon_w=5.2, ribbon_h=1.85, over_under_amp=0.80, y_embed=0.30,
    )
    cx_p, tilt_p = haft_c.center_and_tilt_deg(46.0)
    pom = ag.build_trilobe_viking_pommel(x_center=cx_p, z_top=48.0, width_x=66.0, thick_y=28.0, tilt_deg=tilt_p)
    cx_eye, _ = haft_c.center_and_tilt_deg(550.0)
    socket = _b2_norse_forged_eye_clean(haft_c, 510.0, 588.0)
    blade_norse, _ = _b2_norse_embossed_blade_v2(cx_eye=cx_eye, z_eye=550.0)
    poll = ag.build_warhammer_poll(cx_eye + 18.0, 550.0, length_x=48.0, neck_r=14.5, face_r=22.5, segs=8, add_impact_bosses=True, direction_x=+1.0)
    langets = ag.build_riveted_langets(haft_c, 378.0, 526.0, strap_half_w=7.6, strap_thick=3.4, n_rivets=4, on_xy_faces="Y", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 502.0, height=14.0, radial_pad=3.8, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 244.0, height=14.0, radial_pad=3.8, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 56.0, height=13.0, radial_pad=3.6, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, darboux_grip, socket, blade_norse, poll, langets, collars])


def build_b3_clockwork_labrys_r06() -> mf.Manifold:
    """R06: Openwork 3D Armillary Sphere Pommel + Diamond-Knurled Brass Grip Sleeve + External Copper Conduits!"""
    haft_c = ag.AxeHaftCarrier(72.0, 484.0, rx_mid=15.5, ry_mid=15.5)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=64, flute_count=12, flute_depth=1.05)
    # True 3D Openwork Gyroscope Armillary Sphere Pommel (`Z = 0..76`, matching C05!)
    pom = ag.build_armillary_sphere_pommel(x_center=0.0, z_center=34.0, outer_r=26.5, z_neck_top=76.0)
    # Helical brass cross-knurl mechanical grip sleeve on lower grip bay (`Z = 98..236`)!
    grip_knurl = ag.build_darboux_haft_wrap(
        haft_c, z0=102.0, z1=236.0, n_strands=6, turns=1.35, ribbon_w=3.2, ribbon_h=1.4, over_under_amp=0.45, y_embed=0.25,
    )
    head = _b3_enriched_labrys_head(z_eye=520.0)
    crown = ag.build_crown_finial(0.0, 565.0, height=74.0, base_r=15.5, style="clockwork_needle")
    yoke_r = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([15.0, 0.0, 442.0], [34.0, 0.0, 454.0], [43.0, 0.0, 476.0], [43.0, 0.0, 502.0], 22),
        half_w=5.2, half_h=6.8, profile="forged_octagonal",
    )
    neck_ring = ag.build_haft_collar(haft_c, 474.0, height=18.0, radial_pad=5.5, style="beaded_molding")
    conduits = sdk.build_external_conduit_pipes(haft_c, 92.0, 466.0, pipe_r=3.8, radial_off=5.5, clamp_zs=(100.0, 238.0, 350.0, 446.0))
    return ag.batch_union([pom, haft, grip_knurl, neck_ring, head, crown, yoke_r, ag.mirror_x(yoke_r), conduits])


def build_b4_abyssal_bone_r06() -> mf.Manifold:
    """R06: Articulated 3D Vertebral Column Haft + Coiled Ammonite/Coral Root Pommel + Crisp Cleaver Bevel!"""
    haft_c = _b4_abyssal_haft_carrier()
    # Slim internal structural spinal cord connecting all 19 articulated vertebrae solidly!
    core_haft = haft_c.build_haft_manifold(n_theta=32, n_z=64)
    spine_haft = sdk.build_vertebral_spine_haft(haft_c, z0=56.0, z1=458.0, n_vertebrae=19, spinous_dir_x=+1.0)
    cx_p, _ = haft_c.center_and_tilt_deg(54.0)
    # Coiled Fossilized Ammonite & Clasping Coral-Tendon Pommel (matching C07!)
    pom = sdk.build_ammonite_coral_pommel(x_center=cx_p, z_top=60.0, curl_dir_x=-1.0)
    cx_eye, _ = haft_c.center_and_tilt_deg(524.0)
    ossuary = _b4_ossuary_sdf_socket_v3(cx_eye=cx_eye, z_eye=524.0)
    blade_fen, cheek = _b4_fenestrated_cleaver_blade(cx_eye=cx_eye, z_eye=524.0)
    # Subtler hammer scars kept strictly behind the gleaming outer cleaver edge (`x > cx_eye - 122`)!
    def scar_mask(x: float, z: float) -> bool:
        return (cx_eye - 120.0 < x < cx_eye - 80.0) and (428.0 < z < 612.0)
    scars = ag.build_conformal_hammered_dimples(
        cheek, x_range=(cx_eye - 124.0, cx_eye - 78.0), z_range=(424.0, 616.0),
        mask_fn=scar_mask, pitch_mm=10.5, dimple_r=3.8, depth_mm=0.65, seed=99,
    )
    return ag.batch_union([pom, core_haft, spine_haft, ossuary, ag.batch_diff(blade_fen, [scars])])


# ==============================================================================
# ROUND 07 (FINAL HERO COLLECTORS' POLISH): MUSEUM-LOCK PROPORTIONS & MICRO-CRAFT
# ==============================================================================
def build_b1_cathedral_r07() -> mf.Manifold:
    """R07 Hero Lock: Extended gothic crescent tips, tall 94mm openwork spire pommel, crenellated crown & trefoil bays!"""
    haft_c = ag.AxeHaftCarrier(90.0, 576.0, rx_mid=15.5, ry_mid=14.0)
    col_haft = sdk.build_clustered_colonnette_haft(
        90.0, 572.0, core_rx=12.4, core_ry=11.4, col_r=5.6, bay_zs=(176.0, 300.0, 424.0),
    )
    # Taller monumental 96 mm Openwork Cathedral Lantern Spire Pommel matching C01's silhouette!
    pom = ag.build_cathedral_spire_pommel(x_center=0.0, z_top=96.0, base_rx=23.5, base_ry=19.0, openwork=True)
    socket = ag.build_forged_axe_eye(haft_c, 482.0, 574.0, pad_x=11.8, pad_y=10.8, lugs_height=18.0, style="gothic_octagonal")
    q_sock = fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=16.0, z_outer=3.8, z_foils=2.8)
    sock_med = ag.orient_xy_relief_to_xz_bilateral(q_sock, 0.0, 528.0, y_offset=24.0, mirror_both_sides=True)

    # Enhanced Cathedral Battlement Crown w/ 8 crenellated parapet merlons + 4 corner spires + central steeple!
    crown = sdk.build_cathedral_battlement_crown(0.0, 568.0, rx=27.0, ry=21.5, spire_h=66.0)
    merlons = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        mx, my = 25.0 * math.cos(ang), 20.0 * math.sin(ang)
        merlons.append(mf.Manifold.cube([6.5, 5.5, 11.0], center=True).rotate([0.0, 0.0, k * 45.0 + 22.5]).translate([mx, my, 591.0]))

    # Sharper extended crescent horn tips (`+14 mm` vertical drama!) + R=35.5 High-Gothic Rose!
    blade_rose, _ = _b1_rose_pierced_blade_v2(z_eye=528.0)
    # Crisp forged Gothic finial cusps extending upper & lower crescent horn tips cleanly
    horn_top = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([-112.0, 0.0, 646.0], [-102.0, 0.0, 662.0], [-92.0, 0.0, 672.0], [-84.0, 0.0, 678.0], 14),
        np.linspace(5.2, 1.2, 14), np.linspace(3.2, 1.0, 14), profile="gothic_keel", taper_tip=True,
    )
    horn_bot = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([-112.0, 0.0, 404.0], [-102.0, 0.0, 388.0], [-92.0, 0.0, 378.0], [-84.0, 0.0, 372.0], 14),
        np.linspace(5.2, 1.2, 14), np.linspace(3.2, 1.0, 14), profile="gothic_keel", taper_tip=True,
    )

    poll = _b1_crocketed_steeple_poll_v2(x_root=18.0, z_eye=528.0, length=128.0)
    collar_top = ag.build_haft_collar(haft_c, 474.0, height=18.0, radial_pad=5.8, style="gothic_octagonal")
    fb_blade = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([-16.0, 0.0, 424.0], [-44.0, 0.0, 442.0], [-58.0, 0.0, 462.0], [-60.0, 0.0, 486.0], 24),
        half_w=np.linspace(4.8, 3.8, 24), half_h=np.linspace(5.4, 4.4, 24), profile="gothic_keel",
    )
    fb_poll = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([16.0, 0.0, 426.0], [40.0, 0.0, 448.0], [50.0, 0.0, 478.0], [50.0, 0.0, 516.0], 24),
        half_w=np.linspace(4.4, 3.6, 24), half_h=np.linspace(5.0, 4.0, 24), profile="gothic_keel",
    )
    # Quatrefoil bosses pinned at the flying buttress ankle nodes (`Z=424`)
    fb_boss = ag.orient_xy_relief_to_xz_bilateral(
        fp.build_pierced_quatrefoil_medallion(0.0, 0.0, outer_r=8.5, z_outer=3.2, z_foils=2.4),
        0.0, 424.0, y_offset=20.0, mirror_both_sides=True,
    )
    return ag.batch_union([pom, col_haft, socket, sock_med, crown, *merlons, blade_rose, horn_top, horn_bot, poll, collar_top, fb_blade, fb_poll, fb_boss])


def build_b2_norse_bearded_r07() -> mf.Manifold:
    """R07 Hero Lock: Stepped forged Viking hammer face (kills LEGO studs!), denser Darboux grip & knotwork eye!"""
    haft_c = _b2_norse_haft_carrier_v2()
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=84, flute_count=0, grip_z_range=(58.0, 246.0), grip_rib_count=16, grip_rib_depth=0.65)
    # Denser 5-strand Darboux stitched-leather over-under grip (`Z=58..244`, authentic C03 tight wrap!)
    darboux_grip = ag.build_darboux_haft_wrap(
        haft_c, z0=58.0, z1=244.0, n_strands=5, turns=1.95, ribbon_w=4.6, ribbon_h=1.80, over_under_amp=0.78, y_embed=0.30,
    )
    cx_p, tilt_p = haft_c.center_and_tilt_deg(46.0)
    pom = ag.build_trilobe_viking_pommel(x_center=cx_p, z_top=48.0, width_x=68.0, thick_y=28.5, tilt_deg=tilt_p)
    cx_eye, _ = haft_c.center_and_tilt_deg(550.0)
    socket = _b2_norse_forged_eye_clean(haft_c, 510.0, 588.0)

    # Raised Norse eye cheek knotwork shield embossing wrapping BOTH ±Y eye faces!
    eye_knot = nk.make_pointed_vesica_triquetra_flat(0.0, 0.0, radius=13.5, z_mid=2.4, z_amp=0.95, half_w=1.75, half_thick=1.45, include_ring=False, rot_deg=90.0).scale([1.0 / nk.XC, 1.0, 1.0])
    eye_emb = ag.orient_xy_relief_to_xz_bilateral(eye_knot, cx_eye, 550.0, y_offset=23.2, mirror_both_sides=True)

    blade_norse, _ = _b2_norse_embossed_blade_v2(cx_eye=cx_eye, z_eye=550.0)
    # Clean forged chamfered octagonal Viking warhammer poll with stepped flat-crown face & collar band (ZERO LEGO studs!)
    poll = ag.build_warhammer_poll(cx_eye + 18.0, 550.0, length_x=50.0, neck_r=15.0, face_r=22.5, segs=8, add_impact_bosses=False, direction_x=+1.0)
    # Crisp forged Viking collar ring & cross-facet boss on the hammer impact face!
    poll_band = mf.Manifold.cylinder(8.0, 23.8, 23.8, circular_segments=8).rotate([0.0, 0.0, 22.5]).rotate([0.0, 90.0, 0.0]).translate([cx_eye + 52.0, 0.0, 550.0])
    poll_face_boss = ag.revolve_profile_rz([(0.0, 0.0), (15.0, 0.0), (12.0, 4.5), (0.0, 4.5)], segs=8).rotate([0.0, 0.0, 22.5]).rotate([0.0, 90.0, 0.0]).translate([cx_eye + 66.5, 0.0, 550.0])

    langets = ag.build_riveted_langets(haft_c, 376.0, 526.0, strap_half_w=7.8, strap_thick=3.4, n_rivets=4, on_xy_faces="Y", rivet_style="pyramidal")
    collars = ag.batch_union([
        ag.build_haft_collar(haft_c, 502.0, height=14.0, radial_pad=4.0, style="beaded_molding"),
        ag.build_haft_collar(haft_c, 246.0, height=15.0, radial_pad=4.0, style="twisted_rope"),
        ag.build_haft_collar(haft_c, 56.0, height=14.0, radial_pad=3.8, style="twisted_rope"),
    ])
    return ag.batch_union([pom, haft, darboux_grip, socket, eye_emb, blade_norse, poll, poll_band, poll_face_boss, langets, collars])


def build_b3_clockwork_labrys_r07() -> mf.Manifold:
    """R07 Hero Lock: Tiered gear-ring crown finial, twin brass steam-valve wheels, openwork armillary pommel!"""
    haft_c = ag.AxeHaftCarrier(72.0, 484.0, rx_mid=15.5, ry_mid=15.5)
    haft = haft_c.build_haft_manifold(n_theta=64, n_z=64, flute_count=12, flute_depth=1.05)
    pom = ag.build_armillary_sphere_pommel(x_center=0.0, z_center=34.0, outer_r=27.5, z_neck_top=76.0)
    grip_knurl = ag.build_darboux_haft_wrap(
        haft_c, z0=102.0, z1=236.0, n_strands=6, turns=1.40, ribbon_w=3.2, ribbon_h=1.4, over_under_amp=0.45, y_embed=0.25, profile="beveled_bar",
    )
    head = _b3_enriched_labrys_head(z_eye=520.0)
    # Upgraded Tiered Architectural Horology Crown Finial w/ miniature horizontal brass crown-gear collar!
    crown = ag.build_crown_finial(0.0, 565.0, height=82.0, base_r=17.5, style="clockwork_needle")
    crown_gear = sp.make_involute_spur_gear_flat(
        cx=0.0, cy=0.0, module=1.65, n_teeth=18, z_bot=572.0, z_top=581.0, n_spokes=6, hub_r=10.0, chamfer=0.4, x_comp=1.0,
    )
    yoke_r = ag.sweep_3d_sculpted_arm(
        ag.sample_bezier_3d([15.0, 0.0, 442.0], [34.0, 0.0, 454.0], [43.0, 0.0, 476.0], [43.0, 0.0, 502.0], 22),
        half_w=5.4, half_h=7.0, profile="forged_octagonal",
    )
    neck_ring = ag.build_haft_collar(haft_c, 474.0, height=18.0, radial_pad=5.8, style="beaded_molding")
    conduits = sdk.build_external_conduit_pipes(haft_c, 92.0, 466.0, pipe_r=3.8, radial_off=5.5, clamp_zs=(100.0, 238.0, 350.0, 446.0))
    # Twin miniature brass pressure-gauge valve handwheels flanking the Z=350 clamp collar!
    valve_r = ag.build_involute_gear_xz(24.5, 350.0, 0.0, n_teeth=12, module_mm=1.15, thickness_y=5.5, n_spokes=4, bore_r=2.0)
    valve_pin = mf.Manifold.cylinder(14.0, 2.8, 2.8, circular_segments=14).rotate([0.0, 90.0, 0.0]).translate([14.0, 0.0, 350.0])
    valves = ag.batch_union([valve_r, valve_pin, ag.mirror_x(valve_r), ag.mirror_x(valve_pin)])
    return ag.batch_union([pom, haft, grip_knurl, neck_ring, head, crown, crown_gear, yoke_r, ag.mirror_x(yoke_r), conduits, valves])


def build_b4_abyssal_bone_r07() -> mf.Manifold:
    """R07 Hero Lock: Enlarged ribbed ammonite-scroll pommel, wider dragon-skull brow crest & crisp cleaver bevel!"""
    haft_c = _b4_abyssal_haft_carrier()
    core_haft = haft_c.build_haft_manifold(n_theta=32, n_z=64)
    spine_haft = sdk.build_vertebral_spine_haft(haft_c, z0=62.0, z1=458.0, n_vertebrae=19, spinous_dir_x=+1.0)
    cx_p, _ = haft_c.center_and_tilt_deg(58.0)

    # Enlarged bold Coiled Ammonite / Sea-Coral Scroll Pommel (`1.22x` dramatic spiral matching C07!)
    pom_raw = sdk.build_ammonite_coral_pommel(x_center=0.0, z_top=60.0, curl_dir_x=-1.0)
    pom = pom_raw.scale([1.22, 1.15, 1.12]).translate([cx_p, 0.0, 0.0])

    cx_eye, _ = haft_c.center_and_tilt_deg(524.0)
    ossuary = _b4_ossuary_sdf_socket_v3(cx_eye=cx_eye, z_eye=524.0)
    blade_fen, cheek = _b4_fenestrated_cleaver_blade(cx_eye=cx_eye, z_eye=524.0)

    # Crisp raised forged spine bolster along the cleaver bevel shoulder separating bone-web from razor edge!
    sh_pts = np.array([cheek.eval_uv_xyz(0.73, float(v))[[0, 2]] for v in np.linspace(0.05, 0.95, 42)])
    sh_rib = ag.sweep_conformal_cheek_rib(sh_pts, cheek, half_w=2.3, half_h=1.7, y_embed=0.20, profile="bone_rib", bilateral=True)

    def scar_mask(x: float, z: float) -> bool:
        return (cx_eye - 120.0 < x < cx_eye - 80.0) and (428.0 < z < 612.0)
    scars = ag.build_conformal_hammered_dimples(
        cheek, x_range=(cx_eye - 124.0, cx_eye - 78.0), z_range=(424.0, 616.0),
        mask_fn=scar_mask, pitch_mm=10.5, dimple_r=3.8, depth_mm=0.60, seed=99,
    )
    return ag.batch_union([pom, core_haft, spine_haft, ossuary, ag.batch_diff(blade_fen, [scars]), sh_rib])


ROUND_BUILDERS: Dict[str, Dict[str, Callable[[], mf.Manifold]]] = {
    "R01": {
        "B1_Cathedral": build_b1_cathedral_r01,
        "B2_NorseBearded": build_b2_norse_bearded_r01,
        "B3_ClockworkLabrys": build_b3_clockwork_labrys_r01,
        "B4_AbyssalBone": build_b4_abyssal_bone_r01,
    },
    "R02": {
        "B1_Cathedral": build_b1_cathedral_r02,
        "B2_NorseBearded": build_b2_norse_bearded_r02,
        "B3_ClockworkLabrys": build_b3_clockwork_labrys_r02,
        "B4_AbyssalBone": build_b4_abyssal_bone_r02,
    },
    "R03": {
        "B1_Cathedral": build_b1_cathedral_r03,
        "B2_NorseBearded": build_b2_norse_bearded_r03,
        "B3_ClockworkLabrys": build_b3_clockwork_labrys_r03,
        "B4_AbyssalBone": build_b4_abyssal_bone_r03,
    },
    "R04": {
        "B1_Cathedral": build_b1_cathedral_r04,
        "B2_NorseBearded": build_b2_norse_bearded_r04,
        "B3_ClockworkLabrys": build_b3_clockwork_labrys_r04,
        "B4_AbyssalBone": build_b4_abyssal_bone_r04,
    },
    "R05": {
        "B1_Cathedral": build_b1_cathedral_r05,
        "B2_NorseBearded": build_b2_norse_bearded_r05,
        "B3_ClockworkLabrys": build_b3_clockwork_labrys_r05,
        "B4_AbyssalBone": build_b4_abyssal_bone_r05,
    },
    "R06": {
        "B1_Cathedral": build_b1_cathedral_r06,
        "B2_NorseBearded": build_b2_norse_bearded_r06,
        "B3_ClockworkLabrys": build_b3_clockwork_labrys_r06,
        "B4_AbyssalBone": build_b4_abyssal_bone_r06,
    },
    "R07": {
        "B1_Cathedral": build_b1_cathedral_r07,
        "B2_NorseBearded": build_b2_norse_bearded_r07,
        "B3_ClockworkLabrys": build_b3_clockwork_labrys_r07,
        "B4_AbyssalBone": build_b4_abyssal_bone_r07,
    },
}
