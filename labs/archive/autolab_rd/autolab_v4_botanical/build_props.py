#!/usr/bin/env python3
"""
AutoLab V4 Arcane Botanical & Celestial Prop Foundry (`build_props.py`)
=======================================================================
Supports clean versioned variants (`R1`, `R2`, `R3`, ...) for unbiased blind A/B
Showdowns against preserved Champions while evolving zero-Tripo museum CAD!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as mf
import numpy as np

for _anc in Path(__file__).resolve().parents:
    if (_anc / "pyproject.toml").exists():
        if str(_anc) not in sys.path:
            sys.path.insert(0, str(_anc))
        break

from cosplaydad.cad.parts.arcane_botanical import (
    batch_diff,
    batch_union,
    build_bark_fissured_tube,
    build_branching_root_cluster,
    build_elven_leaf_dome_canopy,
    build_embercore_socket_collar,
    build_engraved_astral_ring,
    build_faceted_arcane_crystal,
    build_flat_beveled_collar_knotwork,
    build_lotus_cup_cradle,
    build_pierced_filigree_band,
    build_revolved_profile,
    build_sculpted_elven_leaf,
    build_suspension_bail_ring,
    build_trunnion_pin,
    build_veined_elven_dome_canopy,
    build_vine_keel_tube,
    build_wide_beveled_crescent_arm,
    closest_point_on_ring,
    loft_closed_rings,
    loft_closed_torus_rings,
    make_hollow_diffuser_shell,
    place_leaf_along_tangent,
    transform_manifold,
)


def _build_collar_knotwork_ring_r1(r_base=21.8, z0=16.0, z1=48.0, n_lobes=5, ribbon_r=1.55, amp_out=1.65) -> mf.Manifold:
    zc = 0.5 * (z0 + z1)
    zh = 0.44 * (z1 - z0)
    parts: List[mf.Manifold] = []
    ths = np.linspace(0.0, 2.0 * math.pi, 120, endpoint=False)
    phis = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
    for strand in range(2):
        phase = strand * math.pi
        rings = []
        for th in ths:
            ang = n_lobes * th + phase
            z_cur = zc + zh * math.sin(ang)
            r_cur = r_base + amp_out * (0.55 + 0.45 * math.cos(ang))
            rc = r_cur + ribbon_r * np.cos(phis) * 0.92
            zc_r = z_cur + ribbon_r * np.sin(phis) * 1.15
            rings.append(np.column_stack([rc * np.cos(th), rc * np.sin(th), zc_r]))
        parts.append(loft_closed_torus_rings(rings))
    return batch_union(parts)


# ==============================================================================
# PROP 1: GNARLED ROOT-CLAW ARCANE CRYSTAL STAFF HEAD (EMBERCORE 32/38MM!)
# ==============================================================================
def build_p1_staff_head(variant: str = "R2") -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    is_r2 = variant != "R1"
    is_r3 = variant in ("R3", "R4")

    # 1. Stepped Ornate Antique-Bronze EmberCore Socket Collar (Z = 0..66 mm)
    outer_prof = [
        (26.5 if is_r3 else 27.0, 0.0), (28.6 if is_r3 else 29.2, 3.0), (27.6 if is_r3 else 28.2, 6.8), (24.0 if is_r3 else 24.4, 11.2),
        (20.6 if is_r3 else (21.4 if is_r2 else 22.6), 16.5), (20.2 if is_r3 else (20.8 if is_r2 else 22.0), 32.0),
        (21.0 if is_r3 else (21.6 if is_r2 else 22.8), 47.0), (25.8 if is_r3 else 26.4, 53.5),
        (28.8 if is_r3 else 29.8, 56.8), (28.8 if is_r3 else 29.8, 62.5), (26.8 if is_r3 else 27.6, 65.5), (20.8, 65.5),
    ]
    collar = build_embercore_socket_collar(
        outer_profile_rz=outer_prof,
        bore_d_bottom_mm=38.30,
        bore_d_upper_mm=32.30,
        wire_bore_d_mm=16.0,
        step_z=24.0,
        add_rivets=[(26.8 if is_r3 else 27.6, 7.6, 1.85, 10), (27.2 if is_r3 else 27.8, 52.0, 1.85, 10)],
        n_seg=128,
    )
    if is_r3:
        # Tighter interlocking triple-weave Celtic bronze band inside deeply recessed waist pocket!
        knot_band = batch_union([
            build_flat_beveled_collar_knotwork(r_base=20.6, z0=13.0, z1=49.5, n_lobes=4, strap_h=4.0, strap_thick=3.0, amp_out=2.1),
            build_flat_beveled_collar_knotwork(r_base=20.3, z0=17.5, z1=45.0, n_lobes=8, strap_h=2.4, strap_thick=1.8, amp_out=1.2),
        ])
    elif is_r2:
        knot_band = build_flat_beveled_collar_knotwork(
            r_base=21.2, z0=13.5, z1=49.5, n_lobes=5, strap_h=4.6, strap_thick=2.9, amp_out=2.1,
        )
    else:
        knot_band = _build_collar_knotwork_ring_r1(r_base=22.1, z0=16.0, z1=46.0, n_lobes=5)
    collar = batch_union([collar, knot_band])

    # 2. Faceted Emerald-Teal Arcane Quartz Crystal Core
    c_h = 178.0 if is_r3 else (166.0 if is_r2 else 162.0)
    c_r = 26.8 if is_r3 else (25.0 if is_r2 else 25.5)
    c_z = 104.0 if is_r3 else (112.0 if is_r2 else 106.0)
    crystal_raw = build_faceted_arcane_crystal(
        style="hex_prism_spire", radius=c_r, height=c_h, n_sides=6, seed=4.2,
        asymmetry=0.12, bottom_taper_frac=0.22, top_taper_frac=0.29,
    )
    crystal = transform_manifold(crystal_raw, rz_deg=22.0, translate=(0.0, 0.0, c_z))
    diffuser = make_hollow_diffuser_shell(crystal_raw, wall_mm=1.64, led_entry_bore_r=10.5, bottom_cut_z=12.0)
    diffuser = transform_manifold(diffuser, rz_deg=22.0, translate=(0.0, 0.0, c_z))

    # 3. High-Res Deeply Fissured Ancient Bog-Wood Root Cluster
    nt = 40 if is_r3 else (38 if is_r2 else 26)
    ns = 76 if is_r3 else (72 if is_r2 else 56)
    fd = 0.46 if is_r3 else (0.42 if is_r2 else 0.27)
    rs = 2.45 if is_r3 else (2.25 if is_r2 else 1.45)

    if is_r3:
        # R3 FUSION: Tight R1 winning silhouette + inward-curling concept spires + R2 razor bark fissures + open teardrop void + unobstructed emerald face!
        root_strands = [
            # Primary LEFT sweeping antler root (elbow -55@156 -> arch inward -38@236 -> tip -21@294!)
            {"ctrl_pts": [(-12,-5,57),(-20,-8,86),(-37,-4,120),(-55,-1,156),(-46,2,198),(-39,2,236),(-36,0,268),(-21,-1,294)],
             "ctrl_radii": [10.4,9.2,8.8,9.8,7.2,5.4,3.8,1.5], "n_samples": ns, "n_theta": nt, "twist_deg": 245, "n_ribs": 9, "fissure_depth": fd, "rib_sharpness": rs, "seed": 1.1, "burl_stations": [(0.42,0.08,0.34),(0.71,0.06,0.22)], "end_cap": "talon"},
            # Left outer antler fork tine (-57@254!)
            {"ctrl_pts": [(-40,2,226),(-50,-1,242),(-57,-3,256),(-50,-5,272)], "ctrl_radii": [4.8,3.6,2.4,1.1], "n_samples": 34, "n_theta": 28, "twist_deg": 145, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 2.3, "end_cap": "talon"},
            # Primary RIGHT taller hero antler spire (elbow +57@158 -> arch inward +40@238 -> tip +22@315!)
            {"ctrl_pts": [(12,-4,57),(21,-7,88),(38,-3,122),(57,-1,158),(48,2,202),(41,2,238),(38,0,276),(22,-2,315)],
             "ctrl_radii": [10.6,9.4,9.0,10.0,7.5,5.6,4.0,1.5], "n_samples": ns, "n_theta": nt, "twist_deg": -255, "n_ribs": 9, "fissure_depth": fd, "rib_sharpness": rs, "seed": 3.7, "burl_stations": [(0.43,0.08,0.36),(0.69,0.06,0.24)], "end_cap": "talon"},
            # Right outer antler fork tine (+59@260!)
            {"ctrl_pts": [(42,2,230),(52,-1,246),(59,-3,260),(53,-5,276)], "ctrl_radii": [5.0,3.8,2.5,1.0], "n_samples": 34, "n_theta": 28, "twist_deg": -140, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 4.9, "end_cap": "talon"},
            # Lower front X-basket (crossing LOW @ Z=136 so UPPER 65% of emerald quartz gleams completely unobstructed!)
            {"ctrl_pts": [(-12,-13,58),(-19,-18,86),(-12,-28,118),(10,-33,142),(27,-25,172),(25,-12,202)],
             "ctrl_radii": [7.8,6.8,6.2,5.2,3.9,1.6], "n_samples": 56, "n_theta": 34, "twist_deg": 215, "n_ribs": 8, "fissure_depth": fd, "rib_sharpness": rs, "seed": 5.5, "burl_stations": [(0.52,0.08,0.28)], "end_cap": "talon"},
            {"ctrl_pts": [(12,-13,58),(19,-18,88),(13,-27,118),(-9,-35,144),(-26,-25,176),(-22,-12,208)],
             "ctrl_radii": [7.6,6.6,6.1,5.0,3.8,1.5], "n_samples": 56, "n_theta": 34, "twist_deg": -210, "n_ribs": 8, "fissure_depth": fd, "rib_sharpness": rs, "seed": 6.8, "burl_stations": [(0.50,0.08,0.26)], "end_cap": "talon"},
            # Rear embracing bog-wood claws hugging crystal from behind
            {"ctrl_pts": [(-11,13,58),(-21,21,98),(-34,24,148),(-31,22,194),(-18,16,234)],
             "ctrl_radii": [8.4,7.6,6.6,4.8,1.9], "n_samples": 48, "n_theta": 30, "twist_deg": -190, "n_ribs": 8, "fissure_depth": fd, "rib_sharpness": rs, "seed": 7.4, "end_cap": "talon"},
            {"ctrl_pts": [(11,13,58),(22,21,98),(35,23,148),(31,21,196),(19,16,238)],
             "ctrl_radii": [8.4,7.6,6.6,4.8,1.9], "n_samples": 48, "n_theta": 30, "twist_deg": 185, "n_ribs": 8, "fissure_depth": fd, "rib_sharpness": rs, "seed": 8.2, "end_cap": "talon"},
            # Tight outer shoulder buttresses (leaves lower teardrop void completely open!)
            {"ctrl_pts": [(-22,-10,116),(-35,-7,138),(-48,-3,156)], "ctrl_radii": [6.2,5.4,4.8], "n_samples": 28, "n_theta": 24, "twist_deg": 145, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 9.1, "end_cap": "blunt"},
            {"ctrl_pts": [(22,8,116),(36,5,138),(50,2,158)], "ctrl_radii": [6.2,5.4,4.8], "n_samples": 28, "n_theta": 24, "twist_deg": -150, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 10.4, "end_cap": "blunt"},
            # Rear crystal seat cradle arc
            {"ctrl_pts": [(-24,-6,124),(-17,12,126),(0,18,128),(17,12,126),(24,-6,124)], "ctrl_radii": [5.0,4.6,5.2,4.6,5.0], "n_samples": 32, "n_theta": 24, "twist_deg": 95, "n_ribs": 6, "fissure_depth": fd * 0.85, "rib_sharpness": rs, "seed": 11.7, "end_cap": "blunt"},
            # Mid-height inner grasping talon spurs curling gracefully toward crystal shoulders
            {"ctrl_pts": [(-45,-2,166),(-33,-11,196),(-25,-14,224)], "ctrl_radii": [5.0,3.4,1.5], "n_samples": 30, "n_theta": 24, "twist_deg": 140, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 12.6, "end_cap": "talon"},
            {"ctrl_pts": [(47,-2,168),(34,-11,198),(26,-14,228)], "ctrl_radii": [5.0,3.4,1.5], "n_samples": 30, "n_theta": 24, "twist_deg": -140, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 13.9, "end_cap": "talon"},
            # Lower sculpted trunk roots erupting cleanly out of collar lip (hides smooth dome!)
            {"ctrl_pts": [(-5,-14,56),(-14,-18,74),(-22,-16,98)], "ctrl_radii": [7.6,6.2,4.8], "n_samples": 26, "n_theta": 24, "twist_deg": 130, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 14.2, "end_cap": "blunt"},
            {"ctrl_pts": [(5,-14,56),(14,-18,74),(22,-16,98)], "ctrl_radii": [7.6,6.2,4.8], "n_samples": 26, "n_theta": 24, "twist_deg": -130, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 15.6, "end_cap": "blunt"},
            {"ctrl_pts": [(0,-16,56),(-6,-17,70),(-10,-14,82)], "ctrl_radii": [6.8,5.4,4.2], "n_samples": 20, "n_theta": 22, "twist_deg": 110, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 17.8, "end_cap": "blunt"},
        ]
    elif not is_r2:
        # Original R1 geometry
        root_strands: List[Dict[str, object]] = [
            {"ctrl_pts": [(-11,-5,56),(-19,-9,86),(-36,-6,120),(-56,-2,156),(-49,2,198),(-42,3,232),(-46,2,262),(-26,0,292)],
             "ctrl_radii": [10.5,9.5,9.0,10.2,7.6,5.8,4.4,2.0], "n_samples": ns, "n_theta": nt, "twist_deg": 190, "n_ribs": 7, "fissure_depth": fd, "seed": 1.1, "burl_stations": [(0.42,0.09,0.26),(0.72,0.07,0.18)], "end_cap": "talon"},
            {"ctrl_pts": [(-43,2,224),(-54,0,240),(-62,-3,256),(-55,-4,272)], "ctrl_radii": [5.2,4.0,2.8,1.3], "n_samples": 28, "n_theta": 20, "twist_deg": 120, "n_ribs": 5, "fissure_depth": fd, "seed": 2.3, "end_cap": "talon"},
            {"ctrl_pts": [(11,-4,56),(20,-8,88),(39,-5,122),(58,-1,160),(52,3,200),(45,3,238),(44,1,274),(27,-2,312)],
             "ctrl_radii": [10.8,9.8,9.2,10.6,8.0,6.2,4.5,1.9], "n_samples": ns, "n_theta": nt, "twist_deg": -205, "n_ribs": 7, "fissure_depth": fd, "seed": 3.7, "burl_stations": [(0.44,0.08,0.28),(0.68,0.06,0.20)], "end_cap": "talon"},
            {"ctrl_pts": [(46,2,228),(57,-1,244),(64,-3,260),(59,-4,276)], "ctrl_radii": [5.4,4.0,2.8,1.2], "n_samples": 28, "n_theta": 20, "twist_deg": -115, "n_ribs": 5, "fissure_depth": fd, "seed": 4.9, "end_cap": "talon"},
            {"ctrl_pts": [(-12,-13,58),(-14,-20,92),(-4,-28,128),(14,-31,158),(29,-23,188),(26,-11,214)], "ctrl_radii": [8.6,8.0,7.6,6.2,4.6,2.1], "n_samples": 44, "n_theta": 22, "twist_deg": 175, "n_ribs": 6, "fissure_depth": fd, "seed": 5.5, "burl_stations": [(0.45,0.10,0.24)], "end_cap": "talon"},
            {"ctrl_pts": [(12,-13,58),(16,-19,94),(6,-27,126),(-12,-33,160),(-25,-24,194),(-19,-12,224)], "ctrl_radii": [8.4,7.8,7.5,6.0,4.5,1.9], "n_samples": 44, "n_theta": 22, "twist_deg": -170, "n_ribs": 6, "fissure_depth": fd, "seed": 6.8, "burl_stations": [(0.48,0.09,0.22)], "end_cap": "talon"},
            {"ctrl_pts": [(-10,14,58),(-20,22,98),(-34,24,144),(-31,22,190),(-18,16,232)], "ctrl_radii": [8.8,8.2,7.2,5.2,2.2], "n_samples": 40, "n_theta": 22, "twist_deg": -160, "n_ribs": 6, "fissure_depth": fd, "seed": 7.4, "end_cap": "talon"},
            {"ctrl_pts": [(10,14,58),(22,21,98),(35,23,146),(30,21,196),(19,15,236)], "ctrl_radii": [8.8,8.2,7.2,5.2,2.2], "n_samples": 40, "n_theta": 22, "twist_deg": 155, "n_ribs": 6, "fissure_depth": fd, "seed": 8.2, "end_cap": "talon"},
            {"ctrl_pts": [(-2,-14,56),(-18,-12,82),(-32,-5,114),(-44,2,148)], "ctrl_radii": [8.4,7.4,6.2,5.0], "n_samples": 30, "n_theta": 20, "twist_deg": 130, "n_ribs": 6, "fissure_depth": fd, "seed": 9.1, "end_cap": "blunt"},
            {"ctrl_pts": [(2,12,56),(17,10,84),(34,4,118),(48,0,152)], "ctrl_radii": [8.4,7.4,6.2,5.0], "n_samples": 30, "n_theta": 20, "twist_deg": -135, "n_ribs": 6, "fissure_depth": fd, "seed": 10.4, "end_cap": "blunt"},
            {"ctrl_pts": [(-24,-8,118),(-16,10,122),(0,16,124),(16,10,122),(24,-8,118)], "ctrl_radii": [5.4,5.0,5.8,5.0,5.4], "n_samples": 30, "n_theta": 18, "twist_deg": 90, "n_ribs": 5, "fissure_depth": fd, "seed": 11.7, "end_cap": "blunt"},
            {"ctrl_pts": [(-50,-1,166),(-36,-10,194),(-29,-14,218)], "ctrl_radii": [5.6,3.8,1.8], "n_samples": 24, "n_theta": 18, "twist_deg": 110, "n_ribs": 5, "fissure_depth": fd, "seed": 12.6, "end_cap": "talon"},
            {"ctrl_pts": [(52,-1,168),(37,-11,196),(30,-15,222)], "ctrl_radii": [5.6,3.8,1.8], "n_samples": 24, "n_theta": 18, "twist_deg": -110, "n_ribs": 5, "fissure_depth": fd, "seed": 13.9, "end_cap": "talon"},
        ]
    else:
        # R2 MUSEUM UPGRADE: Exact concept flare curves, open lower teardrop void, razor bark fissures!
        root_strands = [
            # Primary LEFT sweeping outer antler root (crooked elbow @ -62, Z=160 -> curls inward @ -24, Z=294!)
            {"ctrl_pts": [(-13,-5,57),(-23,-8,86),(-44,-4,122),(-62,-1,158),(-52,2,202),(-44,2,238),(-42,0,268),(-24,-1,294)],
             "ctrl_radii": [10.8,9.8,9.6,10.8,7.8,5.8,4.2,1.6], "n_samples": ns, "n_theta": nt, "twist_deg": 235, "n_ribs": 8, "fissure_depth": fd, "rib_sharpness": rs, "seed": 1.1, "burl_stations": [(0.42,0.08,0.34),(0.71,0.06,0.22)], "end_cap": "talon"},
            # Left dramatic outer antler fork tine (reaches X = -64 mm!)
            {"ctrl_pts": [(-45,2,226),(-56,-1,244),(-63,-3,260),(-56,-5,277)], "ctrl_radii": [5.4,4.0,2.7,1.2], "n_samples": 34, "n_theta": 28, "twist_deg": 140, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 2.3, "end_cap": "talon"},
            # Primary RIGHT taller hero antler spire (crooked elbow @ +65, Z=160 -> curls inward @ +28, Z=315!)
            {"ctrl_pts": [(13,-4,57),(24,-7,88),(45,-3,124),(64,-1,160),(54,2,204),(46,2,240),(43,0,276),(28,-2,315)],
             "ctrl_radii": [11.0,10.0,9.8,11.2,8.2,6.2,4.4,1.6], "n_samples": ns, "n_theta": nt, "twist_deg": -245, "n_ribs": 8, "fissure_depth": fd, "rib_sharpness": rs, "seed": 3.7, "burl_stations": [(0.43,0.08,0.36),(0.69,0.06,0.24)], "end_cap": "talon"},
            # Right dramatic outer antler fork tine (reaches X = +66 mm!)
            {"ctrl_pts": [(48,2,232),(59,-1,248),(66,-3,265),(60,-5,282)], "ctrl_radii": [5.6,4.2,2.8,1.1], "n_samples": 34, "n_theta": 28, "twist_deg": -135, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 4.9, "end_cap": "talon"},
            # Front criss-cross gnarled X-lattice wrapping AROUND lower waist — KEEPS LOWER TEARDROP VOID OPEN (Z=84..122)!
            {"ctrl_pts": [(-14,-13,58),(-22,-18,90),(-14,-28,128),(8,-33,158),(26,-25,188),(23,-14,218)],
             "ctrl_radii": [8.4,7.6,7.0,5.8,4.4,1.8], "n_samples": 54, "n_theta": 32, "twist_deg": 200, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 5.5, "burl_stations": [(0.52,0.08,0.28)], "end_cap": "talon"},
            {"ctrl_pts": [(14,-13,58),(22,-18,92),(15,-27,126),(-7,-35,160),(-24,-25,194),(-18,-14,226)],
             "ctrl_radii": [8.2,7.5,6.9,5.6,4.3,1.7], "n_samples": 54, "n_theta": 32, "twist_deg": -195, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 6.8, "burl_stations": [(0.50,0.08,0.26)], "end_cap": "talon"},
            # Rear embracing bog-wood claws hugging crystal from behind
            {"ctrl_pts": [(-12,13,58),(-23,21,98),(-36,24,148),(-33,22,194),(-20,16,236)],
             "ctrl_radii": [8.8,8.0,7.0,5.0,2.0], "n_samples": 48, "n_theta": 28, "twist_deg": -185, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 7.4, "end_cap": "talon"},
            {"ctrl_pts": [(12,13,58),(24,21,98),(38,23,148),(33,21,198),(21,16,240)],
             "ctrl_radii": [8.8,8.0,7.0,5.0,2.0], "n_samples": 48, "n_theta": 28, "twist_deg": 180, "n_ribs": 7, "fissure_depth": fd, "rib_sharpness": rs, "seed": 8.2, "end_cap": "talon"},
            # High outer shoulder buttresses (leaves lower teardrop void completely open!)
            {"ctrl_pts": [(-24,-10,114),(-38,-8,136),(-52,-3,156)], "ctrl_radii": [6.8,5.8,5.4], "n_samples": 28, "n_theta": 24, "twist_deg": 140, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 9.1, "end_cap": "blunt"},
            {"ctrl_pts": [(24,8,114),(39,6,136),(54,2,158)], "ctrl_radii": [6.8,5.8,5.4], "n_samples": 28, "n_theta": 24, "twist_deg": -145, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 10.4, "end_cap": "blunt"},
            # Rear crystal seat cradle arc
            {"ctrl_pts": [(-26,-6,124),(-18,12,126),(0,18,128),(18,12,126),(26,-6,124)], "ctrl_radii": [5.2,4.8,5.5,4.8,5.2], "n_samples": 32, "n_theta": 24, "twist_deg": 95, "n_ribs": 6, "fissure_depth": fd * 0.85, "rib_sharpness": rs, "seed": 11.7, "end_cap": "blunt"},
            # Mid-height inner grasping talon spurs curling back toward crystal facets!
            {"ctrl_pts": [(-51,-2,166),(-36,-11,196),(-28,-14,222)], "ctrl_radii": [5.6,3.8,1.7], "n_samples": 30, "n_theta": 24, "twist_deg": 135, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 12.6, "end_cap": "talon"},
            {"ctrl_pts": [(53,-2,168),(38,-11,198),(29,-14,226)], "ctrl_radii": [5.6,3.8,1.7], "n_samples": 30, "n_theta": 24, "twist_deg": -135, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 13.9, "end_cap": "talon"},
            # Dramatic lower-center twisted root trunk tying collar lip -> fork (split cleanly around Z=84..122!)
            {"ctrl_pts": [(-4,-15,56),(-14,-18,74),(-26,-16,102)], "ctrl_radii": [8.0,6.6,5.2], "n_samples": 26, "n_theta": 24, "twist_deg": 120, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 14.2, "end_cap": "blunt"},
            {"ctrl_pts": [(4,-15,56),(15,-18,74),(26,-16,102)], "ctrl_radii": [8.0,6.6,5.2], "n_samples": 26, "n_theta": 24, "twist_deg": -120, "n_ribs": 6, "fissure_depth": fd, "rib_sharpness": rs, "seed": 15.6, "end_cap": "blunt"},
        ]

    # Central flared root neck stump tying collar rim cleanly into base roots
    neck = build_revolved_profile([(20.0, 56.0), (24.5, 62.5), (19.0, 72.0), (12.0, 78.0), (0.5, 78.0)], n_seg=48)
    parts_r = []
    for idx, st in enumerate(root_strands):
        parts_r.append(build_bark_fissured_tube(
            ctrl_pts=st["ctrl_pts"], ctrl_radii=st["ctrl_radii"],  # type: ignore[arg-type]
            n_samples=int(st.get("n_samples", 44)), n_theta=int(st.get("n_theta", 24)),
            twist_deg=float(st.get("twist_deg", 165.0)), n_ribs=int(st.get("n_ribs", 6)),
            fissure_depth=float(st.get("fissure_depth", fd)), aspect_xy=float(st.get("aspect_xy", 0.90)),
            seed=float(st.get("seed", 1.37 * (idx + 1))),
            burl_stations=st.get("burl_stations", ()),  # type: ignore[arg-type]
            end_cap=str(st.get("end_cap", "talon")),
            rib_sharpness=float(st.get("rib_sharpness", rs)),
        ))
    body = batch_union([collar, neck, *parts_r])
    if is_r3 and False:
        # Replaced cleanly inside root_strands above for R3!
        pass
    wire_cut = mf.Manifold.cylinder(82.0, 8.0, 8.0, 32).translate([0.0, 0.0, -2.0])
    body = batch_diff(body, [wire_cut])
    return body, crystal, diffuser


# ==============================================================================
# PROP 2: ELVEN TWISTING-VINE & MOON-CRYSTAL HANGING LANTERN
# ==============================================================================
def build_p2_elven_lantern(variant: str = "R3") -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    is_r2 = variant != "R1"
    is_r3 = variant in ("R3", "R4")
    parts: List[mf.Manifold] = []
    n_sides = 6
    # R3 resets rot_phase_deg=0.0 -> FULL 156 mm pagoda eaves facing camera AND wide unobstructed front bay framing moon crystal!
    phase_deg = 0.0 if is_r3 else (30.0 if is_r2 else 0.0)
    phase_r = math.radians(phase_deg)

    # 1. Bottom Faceted Spear-Finial Drop (Z = 0..42 mm)
    finial_bot = build_revolved_profile([
        (0.4, 0.0), (6.8, 22.0), (9.6, 27.0), (6.4, 30.5),
        (5.4, 35.5), (11.8, 40.5), (13.0, 43.0), (0.5, 43.0),
    ], n_seg=6)
    parts.append(finial_bot)

    # 2. Turned Waist Collar + Bolder Sculpted Lotus-Petal Cup Cradle (Z = 38..74 mm)
    lotus_cup = build_lotus_cup_cradle(
        z_base=39.0, z_rim=76.0 if is_r3 else (74.0 if is_r2 else 70.0), r_base=11.0, r_rim=35.0 if is_r2 else 33.0,
        n_petals=6, petal_thickness=4.0 if is_r2 else 3.6, petal_flare_deg=18.0 if is_r3 else (20.0 if is_r2 else 18.0), add_inner_tier=True,
    )
    lotus_core = build_revolved_profile([
        (9.5, 38.0), (23.0, 49.0), (30.5, 63.0), (28.0, 69.5), (14.0, 69.5),
    ], n_seg=72)
    parts.extend([lotus_cup, lotus_core])

    # 3. 6-Sided Graceful Curled S-Scroll Vine Tendril Feet (tightened inward in R3 to hug lotus!)
    for k in range(n_sides):
        ang = (2.0 * math.pi * k / n_sides) + phase_r + math.pi / n_sides
        ca, sa = math.cos(ang), math.sin(ang)
        r_hi = 39.0 if is_r3 else 44.0
        r_lo = 20.5 if is_r3 else 25.0
        pts_u = [(22*ca,22*sa,46),(32*ca,32*sa,48),(r_hi*ca,r_hi*sa,59),((r_hi-3)*ca,(r_hi-3)*sa,66),(33*ca,33*sa,63)]
        parts.append(build_vine_keel_tube(pts_u, [2.7,2.2,1.8,1.45,1.15], n_samples=26, n_theta=14, twist_deg=140.0))
        pts_l = [(10*ca,10*sa,39),(17.5*ca,17.5*sa,34),(r_lo*ca,r_lo*sa,24),(17.5*ca,17.5*sa,19)]
        parts.append(build_vine_keel_tube(pts_l, [2.1,1.65,1.3,1.0], n_samples=20, n_theta=12, twist_deg=90.0))

    # 4. Tapered 6-Sided Open Filigree Light Cage (Z = 64..188 mm)
    parts.append(build_revolved_profile([(25.0,62.0),(31.8,62.0),(34.0,66.0),(32.4,71.5),(26.0,71.5)], n_seg=72))
    leaf_small = build_sculpted_elven_leaf(
        length=16.0 if is_r3 else (16.5 if is_r2 else 14.0), width=8.2 if is_r3 else (8.6 if is_r2 else 7.2),
        thickness=2.0 if is_r2 else 1.8, arch_drop=2.2, cup_depth=1.15, n_u=14, n_v=10,
    )

    for k in range(n_sides):
        ang = (2.0 * math.pi * k / n_sides) + phase_r
        ang_next = (2.0 * math.pi * (k + 1) / n_sides) + phase_r
        ang_mid = 0.5 * (ang + ang_next)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca
        rib_pts = [(28*ca,28*sa,64),(37.5*ca,37.5*sa,96),(47*ca,47*sa,134),(56*ca,56*sa,168),(62*ca,62*sa,188)]
        parts.append(build_vine_keel_tube(rib_pts, [3.8,3.4,3.1,3.3,4.0], n_samples=32, n_theta=16, twist_deg=0.0, keel_amp=0.35))

        for st_sign in ((1.0, -1.0) if is_r2 else (1.0,)):
            vine_pts = []
            swirl_amp = 2.8 if is_r3 else 4.2
            for s in np.linspace(0.0, 1.0, 20):
                r_c = 28.0 + (59.5 - 28.0) * (s ** 0.88)
                z_c = 64.0 + (184.0 - 64.0) * s
                swirl = swirl_amp * st_sign * math.sin(s * math.pi * 4.5)
                rad_off = 2.5 * math.cos(s * math.pi * 4.5)
                vine_pts.append(((r_c + rad_off) * ca + swirl * ta, (r_c + rad_off) * sa + swirl * tb, z_c))
            parts.append(build_vine_keel_tube(vine_pts, [2.0] * 20, n_samples=38, n_theta=14, twist_deg=260.0 * st_sign))

        for l_s, side_s in ((0.26, 1.0), (0.48, -1.0), (0.66, 1.0)):
            r_c = 28.0 + (59.5 - 28.0) * (l_s ** 0.88)
            z_c = 64.0 + (184.0 - 64.0) * l_s
            # Angle leaves slightly tangential/upward so central crystal stays wide open!
            dir_l = (-0.25 * ca + side_s * 0.90 * ta, -0.25 * sa + side_s * 0.90 * tb, 0.42)
            parts.append(place_leaf_along_tangent(leaf_small, (r_c * ca, r_c * sa, z_c), dir_l, roll_deg=18.0 * side_s))

        # Pointed Gothic lancet arch window spandrel framing top of each bay
        for a_end in (ang, ang_next):
            a_q = a_end + (ang_mid - a_end) * 0.56
            arch_pts = [
                (50.0 * math.cos(a_end), 50.0 * math.sin(a_end), 146.0),
                (54.5 * math.cos(a_q), 54.5 * math.sin(a_q), 169.0),
                (51.5 * math.cos(ang_mid), 51.5 * math.sin(ang_mid), 182.0),
            ]
            parts.append(build_vine_keel_tube(arch_pts, [2.7, 2.4, 2.6], n_samples=18, n_theta=12, twist_deg=0.0, keel_amp=0.28))

        if is_r3:
            # Tuck tiny crisp trefoil medallions right INSIDE the upper lancet spandrel corners!
            for frac_a in (0.16, 0.84):
                aa = ang + (ang_next - ang) * frac_a
                cm, sm = math.cos(aa), math.sin(aa)
                oculus = transform_manifold(
                    build_engraved_astral_ring(r_mid=4.8, width_rad=1.9, thickness_y=2.6, bevel_mm=0.4, n_seg=24, engrave_runes=False, cardinal_bosses=0, outer_groove=False),
                    rz_deg=math.degrees(aa) + 90.0,
                    translate=(52.8 * cm, 52.8 * sm, 174.5),
                )
                parts.append(oculus)
        elif is_r2:
            for aa in (ang + (ang_next - ang) * 0.22, ang + (ang_next - ang) * 0.78):
                cm, sm = math.cos(aa), math.sin(aa)
                oculus = transform_manifold(
                    build_engraved_astral_ring(r_mid=6.8, width_rad=2.4, thickness_y=3.0, bevel_mm=0.5, n_seg=28, engrave_runes=False, cardinal_bosses=0, outer_groove=False),
                    rz_deg=math.degrees(aa) + 90.0,
                    translate=(52.5 * cm, 52.5 * sm, 173.5),
                )
                parts.append(oculus)

        low_arch = [
            (29.0 * math.cos(ang), 29.0 * math.sin(ang), 68.0),
            (37.0 * math.cos(ang_mid), 37.0 * math.sin(ang_mid), 96.0),
            (29.0 * math.cos(ang_next), 29.0 * math.sin(ang_next), 68.0),
        ]
        parts.append(build_vine_keel_tube(low_arch, [2.3, 1.9, 2.3], n_samples=20, n_theta=12, twist_deg=120.0))

    # 5. Upper Flared Hexagonal Pagoda Cornice + Smooth-Ribbed Veined Leaf Ogee Dome Canopy!
    cornice = build_pierced_filigree_band(
        r_inner=49.0, r_outer=60.5 if is_r2 else 63.0,
        z0=176.0, z1=188.0, n_windows=12, window_style="quatrefoil", n_seg=72,
    )
    parts.append(cornice)
    eaves_brim = build_revolved_profile([
        (52.0, 184.0), (78.0 if is_r3 else (77.0 if is_r2 else 74.5), 186.5),
        (78.8 if is_r3 else (77.8 if is_r2 else 75.2), 189.2),
        (72.0, 193.0), (58.0, 195.8), (49.0, 189.0), (49.0, 184.0),
    ], n_seg=6)
    parts.append(transform_manifold(eaves_brim, rz_deg=phase_deg))

    if is_r2:
        dome = build_veined_elven_dome_canopy(
            z_rim=190.0, z_apex=243.0, r_rim=64.0, r_apex=10.5,
            wall_mm=4.6, n_ribs=6, scallop_drop=9.0, rot_phase_deg=phase_deg,
            smooth_ribs_mode=is_r3,
        )
    else:
        dome = build_elven_leaf_dome_canopy(
            z_rim=190.0, z_apex=242.0, r_rim=62.0, r_apex=11.0,
            wall_mm=4.2, n_ribs=6, scallop_drop=7.5, pierce_crescents=True,
        )
    parts.append(dome)

    # 6. Top Sculpted Lotus-Bud Finial + Forged Suspension Bail Ring
    bud_collar = build_revolved_profile([
        (14.0, 238.0), (15.0, 241.0), (9.0, 245.5), (10.8, 248.5), (7.5, 252.0), (0.5, 252.0),
    ], n_seg=48)
    bud_petals = build_lotus_cup_cradle(
        z_base=246.0, z_rim=268.0, r_base=5.5, r_rim=11.5,
        n_petals=6, petal_thickness=2.5, petal_flare_deg=-8.0, add_inner_tier=True,
    )
    bud_tip = build_revolved_profile([(6.8, 263.0), (3.5, 270.0), (4.6, 272.5), (0.5, 272.5)], n_seg=24)
    bail = build_suspension_bail_ring(r_major=10.8 if is_r3 else 10.5, r_minor=2.5 if is_r3 else 2.4, z_center=280.5 if is_r3 else 280.0, n_major=42, n_minor=12)
    parts.extend([bud_collar, bud_petals, bud_tip, bail])

    # 7. Moon-Crystal Briolette Teardrop Core + Hanging Rod & Socket Cap!
    c_raw = build_faceted_arcane_crystal("moon_briolette", radius=23.0 if is_r3 else (22.0 if is_r2 else 21.5), height=76.0 if is_r3 else (68.0 if is_r2 else 66.0), n_sides=10, seed=3.1)
    cz0 = 96.0 if is_r2 else 98.0
    crystal = c_raw.translate([0.0, 0.0, cz0])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=8.2, bottom_cut_z=6.0).translate([0.0, 0.0, cz0])
    parts.append(build_trunnion_pin((0.0, 0.0, 242.0), (0.0, 0.0, cz0 + (71.0 if is_r3 else 63.0)), r_start=2.2, r_end=1.4, add_collar=True))
    parts.append(mf.Manifold.cylinder(8.0, 12.0, 8.0, 32).translate([0.0, 0.0, 236.0]))

    body = batch_union(parts)
    return body, crystal, diffuser


# ==============================================================================
# PROP 3: RUNIC FLOATING-RING ASTRAL SCEPTER (EMBERCORE 32/38MM!)
# ==============================================================================
def build_p3_astral_scepter(variant: str = "R3") -> Tuple[mf.Manifold, mf.Manifold, mf.Manifold]:
    is_r2 = variant != "R1"
    is_r3 = variant in ("R3", "R4")
    z_c = 186.0

    # 1. Stepped Octagonal Chamfered Ferrule Socket (wider authoritative plinth in R3!)
    ferrule_prof = [
        (26.5 if is_r3 else 24.5, 0.0), (29.2 if is_r3 else 27.0, 3.0), (27.2 if is_r3 else 25.2, 7.2), (21.5 if is_r3 else 20.2, 13.5),
        (21.0 if is_r3 else 19.8, 23.5), (25.8 if is_r3 else 24.5, 29.0), (30.6 if is_r3 else 29.4, 34.0), (31.2 if is_r3 else 29.8, 37.5),
        (29.2 if is_r3 else 28.0, 40.5), (29.0 if is_r3 else 27.8, 56.0), (31.4 if is_r3 else 30.2, 59.0), (30.8 if is_r3 else 29.8, 62.5),
        (26.0 if is_r3 else 25.0, 66.0), (17.5 if is_r3 else 16.5, 66.0),
    ]
    ferrule = build_embercore_socket_collar(
        outer_profile_rz=ferrule_prof,
        bore_d_bottom_mm=38.30, bore_d_upper_mm=32.30, wire_bore_d_mm=15.0,
        step_z=24.0, n_seg=8,
    )
    drum_smooth = build_embercore_socket_collar(
        outer_profile_rz=[
            (26.0 if is_r3 else 25.0, 32.0), (31.4 if is_r3 else 30.2, 35.5), (29.2 if is_r3 else 28.0, 39.0), (29.0 if is_r3 else 27.8, 57.0),
            (31.6 if is_r3 else 30.4, 60.0), (27.0 if is_r3 else 26.0, 65.5), (18.0 if is_r3 else 17.0, 65.5),
        ],
        bore_d_bottom_mm=0.0, bore_d_upper_mm=32.30, wire_bore_d_mm=15.0, step_z=0.0,
        add_beaded_rings=[(30.2 if is_r3 else 29.2, 36.5, 1.65, 34), (30.4 if is_r3 else 29.4, 59.8, 1.65, 34)],
        engrave_rune_band=(48.5, 12.2 if is_r3 else 11.8, 14),
        n_seg=128,
    )
    neck = build_revolved_profile([
        (19.0 if is_r3 else 17.5, 62.0), (15.5 if is_r3 else 14.5, 72.0), (12.2 if is_r3 else 11.2, 86.0), (14.0 if is_r3 else 13.0, 92.0), (11.5 if is_r3 else 10.8, 96.0), (0.5, 96.0),
    ], n_seg=64)
    parts: List[mf.Manifold] = [ferrule, drum_smooth, neck]

    # 2. Sweeping Double-Beveled Crescent Cradle Yoke Arms (bolder forged ribbon blades in R3!)
    for sx in (-1.0, 1.0):
        arm_pts = [
            (sx * 10.0, 0.0, 74.0), (sx * 36.0, 0.0, 84.0), (sx * 68.0, 0.0, 108.0),
            (sx * 88.0, 0.0, 138.0), (sx * 95.0, 0.0, 154.0), (sx * 101.0, 0.0, 158.0),
        ]
        if is_r2:
            parts.append(build_wide_beveled_crescent_arm(
                arm_pts,
                widths_xz=[14.5, 13.0, 11.8, 9.8, 7.2, 4.2] if is_r3 else [12.0, 10.6, 9.6, 8.2, 6.2, 3.6],
                thicknesses_y=[9.8, 8.6, 7.6, 6.4, 5.0, 3.6] if is_r3 else [8.8, 7.6, 6.8, 5.8, 4.6, 3.2],
                bevel_frac=0.28,
            ))
        else:
            parts.append(build_bark_fissured_tube(arm_pts, [6.8,6.2,5.6,4.8,3.6,2.2], n_samples=32, n_theta=16, twist_deg=0.0, n_ribs=4, fissure_depth=0.14, aspect_xy=0.72, end_cap="blunt", rib_sharpness=2.2))
        th_b = math.radians(-135.0 if sx < 0 else -45.0)
        ro_b = 77.5 if is_r3 else 74.0
        parts.append(build_trunnion_pin((sx * 68.0, 0.0, 108.0), (ro_b * math.cos(th_b), 0.0, z_c + ro_b * math.sin(th_b)), r_start=4.0 if is_r3 else 3.6, r_end=3.4 if is_r3 else 3.2, add_collar=True))
        parts.append(build_trunnion_pin((sx * 12.0, 0.0, 88.0), (sx * 45.0, 0.0, 88.0), r_start=3.3 if is_r3 else 3.0, r_end=3.0 if is_r3 else 2.8, add_collar=False))

    # 3. Ring 1 — Bold Outer Meridian Runic Halo Ring (`r_mid = 77.5` in R3 w/ crisp bold runes + raised edge trims!)
    r_outer_mid = 77.5 if is_r3 else 74.0
    ring_outer = build_engraved_astral_ring(
        r_mid=r_outer_mid, width_rad=16.4 if is_r3 else (15.0 if is_r2 else 12.6),
        thickness_y=12.4 if is_r3 else (11.4 if is_r2 else 10.5),
        bevel_mm=2.2 if is_r3 else (2.1 if is_r2 else 1.8), n_seg=180 if is_r3 else (176 if is_r2 else 160),
        engrave_runes=True, n_runes=24, rune_depth=2.05 if is_r3 else (1.80 if is_r2 else 1.55),
        rune_width=1.85 if is_r3 else (1.65 if is_r2 else 1.45),
        cardinal_bosses=4, boss_scale=1.35 if is_r3 else (1.28 if is_r2 else 1.18), outer_groove=True,
    )
    for k in range(4):
        th = math.radians(45.0 + 90.0 * k)
        deg = math.degrees(th)
        strap = mf.Manifold.cube([19.2 if is_r3 else (17.6 if is_r2 else 15.8), 14.4 if is_r3 else (13.4 if is_r2 else 12.6), 10.4 if is_r3 else (9.6 if is_r2 else 8.8)], center=True)
        r1 = mf.Manifold.sphere(2.0 if is_r3 else 1.85, 14).translate([0.0, -7.2 if is_r3 else -6.7, 0.0])
        r2 = mf.Manifold.sphere(2.0 if is_r3 else 1.85, 14).translate([0.0, 7.2 if is_r3 else 6.7, 0.0])
        ring_outer = batch_union([ring_outer, transform_manifold(batch_union([strap, r1, r2]), ry_deg=-deg, translate=(r_outer_mid * math.cos(th), 0.0, r_outer_mid * math.sin(th)))])
    if is_r3:
        # 4 bold pointed triangular cardinal chevron shield tips pointing inward!
        for k in range(4):
            th = math.radians(90.0 * k)
            deg = math.degrees(th)
            tip = loft_closed_rings([
                np.array([(-4.0, -6.4, -7.0), (-4.0, 6.4, -7.0), (-4.0, 6.4, 7.0), (-4.0, -6.4, 7.0)]),
                np.array([(-16.5, -2.6, 0.0), (-16.5, 2.6, 0.0), (-16.5, 2.6, 0.4), (-16.5, -2.6, 0.4)]),
            ], cap_start=True, cap_end=True)
            ring_outer = batch_union([ring_outer, transform_manifold(tip, ry_deg=-deg, translate=(r_outer_mid * math.cos(th), 0.0, r_outer_mid * math.sin(th)))])
    parts.append(ring_outer.translate([0.0, 0.0, z_c]))
    parts.append(build_trunnion_pin((0.0, 0.0, 86.0), (0.0, 0.0, z_c - r_outer_mid + 3.0), r_start=6.4 if is_r3 else 5.8, r_end=5.0 if is_r3 else 4.6, add_collar=True))

    # 4. Ring 2 — Upright Tilted Meridian Ring (cleanly frames sapphire crystal!)
    r_mid2 = 48.0 if is_r3 else 46.5
    r2_rot = (0.0, 0.0, 56.0) if is_r3 else ((0.0, 0.0, 38.0) if is_r2 else (12.0, 0.0, 42.0))
    ring_mid = build_engraved_astral_ring(
        r_mid=r_mid2, width_rad=10.2 if is_r3 else (9.4 if is_r2 else 8.4),
        thickness_y=8.4 if is_r3 else (8.0 if is_r2 else 7.2), bevel_mm=1.45,
        n_seg=144, engrave_runes=True, n_runes=16, rune_depth=1.60 if is_r3 else 1.45, rune_width=1.50 if is_r3 else 1.40,
        cardinal_bosses=4, boss_scale=0.92, outer_groove=True,
    )
    parts.append(transform_manifold(ring_mid, rx_deg=r2_rot[0], ry_deg=r2_rot[1], rz_deg=r2_rot[2], translate=(0.0, 0.0, z_c)))

    # 5. Ring 3 — Tilted Ecliptic Band (sweeps cleanly across crystal girdle leaving BOTH sharp poles gleaming!)
    r_in3 = 46.5 if is_r3 else 42.5
    r3_rot = (68.0, -24.0, 0.0) if is_r3 else (66.0, -24.0, 12.0)
    ring_in = build_engraved_astral_ring(
        r_mid=r_in3, width_rad=9.4 if is_r3 else (8.4 if is_r2 else 7.8),
        thickness_y=7.6 if is_r3 else (7.2 if is_r2 else 6.6), bevel_mm=1.30,
        n_seg=128, engrave_runes=True, n_runes=16, rune_depth=1.45 if is_r3 else 1.30, rune_width=1.40 if is_r3 else 1.30,
        cardinal_bosses=0, outer_groove=True,
    )
    parts.append(transform_manifold(ring_in, rx_deg=r3_rot[0], ry_deg=r3_rot[1], rz_deg=r3_rot[2], translate=(0.0, 0.0, z_c)))

    # 6. EXACT Watertight Trunnion Bridges (`closest_point_on_ring` guarantees ZERO floating rings!)
    if is_r2:
        for k in range(8):
            th = math.radians(45.0 * k)
            p_out = (r_outer_mid * math.cos(th), 0.0, z_c + r_outer_mid * math.sin(th))
            p2, d2 = closest_point_on_ring(p_out, r_mid2, r2_rot[0], r2_rot[1], r2_rot[2], center=(0.0, 0.0, z_c))
            p3, d3 = closest_point_on_ring(p_out, r_in3, r3_rot[0], r3_rot[1], r3_rot[2], center=(0.0, 0.0, z_c))
            target = (p2 if d2 <= d3 else p3) if k in (0, 2, 4, 6) else (p3 if k in (1, 5) else p2)
            parts.append(build_trunnion_pin(p_out, target, r_start=3.1 if is_r3 else 2.9, r_end=2.5 if is_r3 else 2.4, add_collar=True))
        for th_s in (0.0, math.pi):
            p_probe = (r_mid2 * math.cos(th_s) * math.cos(math.radians(r2_rot[2])),
                       r_mid2 * math.cos(th_s) * math.sin(math.radians(r2_rot[2])),
                       z_c + r_mid2 * math.sin(th_s))
            p_on3, _ = closest_point_on_ring(p_probe, r_in3, r3_rot[0], r3_rot[1], r3_rot[2], center=(0.0, 0.0, z_c))
            parts.append(build_trunnion_pin(p_probe, p_on3, r_start=2.8, r_end=2.5, add_collar=True))
    else:
        for k in range(8):
            th = math.radians(45.0 * k)
            ux, uz = math.cos(th), math.sin(th)
            parts.append(build_trunnion_pin((r_outer_mid*ux, 0.0, z_c+r_outer_mid*uz), ((42.5 if k%2==0 else 39.5)*ux, 0.0, z_c+(42.5 if k%2==0 else 39.5)*uz), r_start=2.7, r_end=2.1, add_collar=True))

    # 7. Dual-Pyramid Sapphire-Violet Octahedral Crystal Core (BIG, DEAD-CENTER @ z_c!)
    ch3 = 68.0 if is_r3 else (58.0 if is_r2 else 56.0)
    cr3 = 21.5 if is_r3 else (19.0 if is_r2 else 17.5)
    c_raw = build_faceted_arcane_crystal("astral_octahedron", radius=cr3, height=ch3, n_sides=8, seed=9.0)
    crystal = c_raw.translate([0.0, 0.0, z_c - 0.5 * ch3])
    diffuser = make_hollow_diffuser_shell(c_raw, wall_mm=1.64, led_entry_bore_r=7.2, bottom_cut_z=5.0).translate([0.0, 0.0, z_c - 0.5 * ch3])
    parts.append(build_trunnion_pin((0.0, 0.0, z_c - r_outer_mid), (0.0, 0.0, z_c - 22.0), r_start=2.6, r_end=1.5, add_collar=True))
    parts.append(build_trunnion_pin((0.0, 0.0, z_c + r_outer_mid), (0.0, 0.0, z_c + 22.0), r_start=2.6, r_end=1.5, add_collar=True))

    # 8. Top Four-Pointed Beveled Compass Starburst Spire Finial (wider ±26 mm cross!)
    z_top = z_c + r_outer_mid + 5.0
    s_rings = [
        np.array([(-9.8,0.0,z_top-4.0),(0.0,-5.8,z_top-4.0),(9.8,0.0,z_top-4.0),(0.0,5.8,z_top-4.0)]),
        np.array([(-6.8,0.0,z_top+10.0),(0.0,-4.4,z_top+10.0),(6.8,0.0,z_top+10.0),(0.0,4.4,z_top+10.0)]),
        np.array([(-3.5,0.0,z_top+26.0),(0.0,-2.4,z_top+26.0),(3.5,0.0,z_top+26.0),(0.0,2.4,z_top+26.0)]),
    ]
    main_spire = loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, 315.0]))
    wx = 26.0 if is_r3 else 24.0
    wing_l = loft_closed_rings([
        np.array([(0,-4.8,z_top+9),(0,0,z_top+17.5),(0,4.8,z_top+9),(0,0,z_top+1.5)]),
        np.array([(-(wx-3),-1.8,z_top+9),(-(wx-3),0,z_top+12.2),(-(wx-3),1.8,z_top+9),(-(wx-3),0,z_top+6.8)]),
    ], cap_start=True, cap_end=True, end_center=np.array([-wx, 0.0, z_top + 9.0]))
    wing_r = loft_closed_rings([
        np.array([(0,-4.8,z_top+9),(0,0,z_top+17.5),(0,4.8,z_top+9),(0,0,z_top+1.5)]),
        np.array([(wx-3,-1.8,z_top+9),(wx-3,0,z_top+12.2),(wx-3,1.8,z_top+9),(wx-3,0,z_top+6.8)]),
    ], cap_start=True, cap_end=True, end_center=np.array([wx, 0.0, z_top + 9.0]))
    parts.extend([main_spire, wing_l, wing_r])

    body = batch_union(parts)
    wire_cut = mf.Manifold.cylinder(72.0, 7.5, 7.5, 32).translate([0.0, 0.0, -2.0])
    body = batch_diff(body, [wire_cut])
    return body, crystal, diffuser


BUILDERS = {
    "P1_StaffHead": {
        "fn": build_p1_staff_head,
        "hero_material": "bogwood_bronze",
        "crystal_material": "emerald",
        "macro_z_lo": 0.28,
        "macro_z_hi": 0.80,
        "macro_az": -18.0,
        "macro_el": 10.0,
        "split_angle_deg": 40.0,
    },
    "P2_ElvenLantern": {
        "fn": build_p2_elven_lantern,
        "hero_material": "elven_champagne",
        "crystal_material": "moon_blue",
        "macro_z_lo": 0.24,
        "macro_z_hi": 0.84,
        "macro_az": -20.0,
        "macro_el": 14.0,
        "split_angle_deg": 36.0,
    },
    "P3_AstralScepter": {
        "fn": build_p3_astral_scepter,
        "hero_material": "astral_gold_gunmetal",
        "crystal_material": "sapphire_violet",
        "macro_z_lo": 0.34,
        "macro_z_hi": 0.88,
        "macro_az": -24.0,
        "macro_el": 14.0,
        "split_angle_deg": 34.0,
    },
}
